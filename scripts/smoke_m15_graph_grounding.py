from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import random
import sys
from typing import Any

from cage4_eahmarl.envs.action_catalog import ActionCatalog, StructuredAction
from cage4_eahmarl.envs.cage4_factory import (
    Cage4EnvConfig,
    blue_agents,
    empty_messages,
    make_cage4_env,
)
from cage4_eahmarl.envs.entity_interface import build_entity_observation
from cage4_eahmarl.envs.graph_builder import build_subnet_graph
from cage4_eahmarl.training.logger import RunLogger
from cage4_eahmarl.training.metrics import EpisodeAccumulator, aggregate_episode_summaries


def main() -> None:
    parser = argparse.ArgumentParser(description="M15-1 action-to-graph grounding smoke.")
    parser.add_argument("--episodes", type=int, default=1)
    parser.add_argument("--episode-steps", type=int, default=20)
    parser.add_argument("--seed", type=int, default=1502)
    parser.add_argument("--cage4-root", default="/home/waylandlee/cc4")
    parser.add_argument("--graph-mode", default="hetero_entity_v2")
    parser.add_argument("--preference-mode", default="static")
    parser.add_argument("--out-dir", default="/home/waylandlee/research-proposal/cage4-eahmarl/runs")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--no-pad-spaces", action="store_true")
    args = parser.parse_args()

    run_id = args.run_id or f"m15_graph_grounding_smoke_{args.episodes}x{args.episode_steps}_seed{args.seed}"
    logger = RunLogger(args.out_dir, run_id=run_id, overwrite=args.overwrite)
    run_config = {
        **vars(args),
        "run_type": "smoke",
        "algorithm": "m15_graph_grounding_random_valid",
        "method": "random_valid_structured_candidates_with_graph_grounding",
        "tag": "m15_graph_grounding",
        "ablation": "m15_1_graph_grounding_smoke",
        "eval_scenario": "default_eval",
        "train_seed": "",
        "eval_seed": args.seed,
        "pad_spaces": not args.no_pad_spaces,
    }
    logger.write_config(run_config)
    logger.mark_running(command=" ".join(sys.argv), config=run_config)
    logger.install_exception_hook()

    env = make_cage4_env(
        Cage4EnvConfig(
            cage4_root=Path(args.cage4_root),
            steps=args.episode_steps,
            pad_spaces=not args.no_pad_spaces,
        )
    )
    agents = blue_agents(env)
    rng = random.Random(args.seed)
    summaries: list[dict[str, Any]] = []

    for episode in range(args.episodes):
        obs, info = env.reset(seed=args.seed + episode)
        acc = EpisodeAccumulator(episode)
        selected_head_counts: Counter[str] = Counter()
        node_candidates = 0
        edge_candidates = 0
        grounded_node_candidates = 0
        grounded_edge_candidates = 0
        missing_node_candidates = 0
        missing_edge_candidates = 0

        for step in range(args.episode_steps):
            catalog = ActionCatalog.from_env(env, agents)
            masks = {agent: list(env.action_mask(agent)) for agent in agents}
            structured: dict[str, StructuredAction] = {}
            executed: dict[str, int] = {}
            grounding_by_agent: dict[str, dict[str, Any]] = {}

            for agent in agents:
                entity = build_entity_observation(
                    env,
                    agent,
                    obs[agent],
                    preference_mode=args.preference_mode,
                )
                graph = build_subnet_graph(entity, graph_mode=args.graph_mode)
                host_nodes = set(graph.agent_context.get("action_target_hints", {}).get("host_targets", []))
                traffic_hints = graph.agent_context.get("action_target_hints", {})
                traffic_targets = set(
                    traffic_hints.get("traffic_action_targets")
                    or traffic_hints.get("traffic_targets", [])
                )
                candidates = catalog.structured_candidates(agent, {"node", "edge", "global"})
                if not candidates:
                    candidates = [catalog.for_action(agent, catalog.sleep_index(agent))]

                agent_node_total = 0
                agent_edge_total = 0
                agent_node_grounded = 0
                agent_edge_grounded = 0
                agent_missing_nodes: list[str] = []
                agent_missing_edges: list[str] = []
                for candidate in candidates:
                    if candidate.head_type == "node":
                        agent_node_total += 1
                        if candidate.target_entity in host_nodes:
                            agent_node_grounded += 1
                        else:
                            agent_missing_nodes.append(str(candidate.target_entity))
                    elif candidate.head_type == "edge":
                        agent_edge_total += 1
                        if candidate.target_entity in traffic_targets:
                            agent_edge_grounded += 1
                        else:
                            agent_missing_edges.append(str(candidate.target_entity))

                node_candidates += agent_node_total
                edge_candidates += agent_edge_total
                grounded_node_candidates += agent_node_grounded
                grounded_edge_candidates += agent_edge_grounded
                missing_node_candidates += len(agent_missing_nodes)
                missing_edge_candidates += len(agent_missing_edges)
                grounding_by_agent[agent] = {
                    "graph_node_count": len(graph.node_ids),
                    "graph_edge_count": len(graph.edge_ids),
                    "node_candidates": agent_node_total,
                    "edge_candidates": agent_edge_total,
                    "grounded_node_candidates": agent_node_grounded,
                    "grounded_edge_candidates": agent_edge_grounded,
                    "missing_node_candidates": sorted(set(agent_missing_nodes))[:10],
                    "missing_edge_candidates": sorted(set(agent_missing_edges))[:10],
                }

                action = rng.choice(candidates)
                structured[agent] = action
                executed[agent] = int(action.index)
                selected_head_counts[action.head_type] += 1

            logger.log_action_selection(
                {
                    "episode": episode,
                    "step": step,
                    "policy": "random_valid_structured_candidates_with_graph_grounding",
                    "selected_actions": {
                        agent: action.to_dict()
                        for agent, action in structured.items()
                    },
                    "executed_indices": executed,
                    "grounding_by_agent": grounding_by_agent,
                }
            )
            obs, rewards, terminated, truncated, info = env.step(executed, messages=empty_messages(agents))
            acc.record_step(rewards, structured, masks, None)
            logger.log_episode(
                {
                    "episode": episode,
                    "step": step,
                    "actions": {
                        agent: action.to_dict()
                        for agent, action in structured.items()
                    },
                    "rewards": rewards,
                    "terminated": terminated,
                    "truncated": truncated,
                }
            )
            if all(terminated.get(agent, False) or truncated.get(agent, False) for agent in agents):
                break

        summary = acc.summary()
        summary.update(
            {
                "selected_head_distribution": dict(selected_head_counts),
                "node_candidate_count": node_candidates,
                "edge_candidate_count": edge_candidates,
                "grounded_node_candidate_count": grounded_node_candidates,
                "grounded_edge_candidate_count": grounded_edge_candidates,
                "missing_node_candidate_count": missing_node_candidates,
                "missing_edge_candidate_count": missing_edge_candidates,
                "node_grounding_rate": grounded_node_candidates / max(1, node_candidates),
                "edge_grounding_rate": grounded_edge_candidates / max(1, edge_candidates),
            }
        )
        summaries.append(summary)

    aggregate = aggregate_episode_summaries(summaries)
    for field in [
        "node_candidate_count",
        "edge_candidate_count",
        "grounded_node_candidate_count",
        "grounded_edge_candidate_count",
        "missing_node_candidate_count",
        "missing_edge_candidate_count",
    ]:
        aggregate[field] = sum(int(item.get(field, 0)) for item in summaries)
    aggregate["node_grounding_rate"] = aggregate["grounded_node_candidate_count"] / max(1, aggregate["node_candidate_count"])
    aggregate["edge_grounding_rate"] = aggregate["grounded_edge_candidate_count"] / max(1, aggregate["edge_candidate_count"])
    aggregate["selected_head_distribution"] = _merge_counts(summaries, "selected_head_distribution")
    logger.write_metrics(summaries)
    logger.write_summary(
        "M15 graph grounding smoke",
        aggregate,
        notes=(
            "M15-1 smoke validates that structured node/edge candidates map to operational graph objects. "
            "It does not train PPO, use heuristic priors, or enable evidence overrides."
        ),
    )
    logger.mark_completed({"checkpoint_exists": False})
    print(f"run_dir={logger.run_dir}")
    print(aggregate)


def _merge_counts(rows: list[dict[str, Any]], field: str) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for row in rows:
        counts.update(row.get(field, {}) or {})
    return dict(counts)


if __name__ == "__main__":
    main()
