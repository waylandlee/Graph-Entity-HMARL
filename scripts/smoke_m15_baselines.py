from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import random
import sys
from typing import Any

from cage4_eahmarl.agents.m15_heuristic import M15HeuristicBaseline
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
    parser = argparse.ArgumentParser(description="M15-1 random-valid / heuristic-only baseline smoke.")
    parser.add_argument("--method", choices=["random-valid", "heuristic"], default="heuristic")
    parser.add_argument("--episodes", type=int, default=1)
    parser.add_argument("--episode-steps", type=int, default=500)
    parser.add_argument("--seed", type=int, default=1503)
    parser.add_argument("--cage4-root", default="/home/waylandlee/cc4")
    parser.add_argument("--graph-mode", default="hetero_entity_v2")
    parser.add_argument("--preference-mode", default="static")
    parser.add_argument("--out-dir", default="/home/waylandlee/research-proposal/cage4-eahmarl/runs")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--no-pad-spaces", action="store_true")
    parser.add_argument("--disable-noncritical-blocks", action="store_true")
    args = parser.parse_args()

    method_slug = args.method.replace("-", "_")
    run_id = args.run_id or f"m15_{method_slug}_baseline_smoke_{args.episodes}x{args.episode_steps}_seed{args.seed}"
    logger = RunLogger(args.out_dir, run_id=run_id, overwrite=args.overwrite)
    run_config = {
        **vars(args),
        "run_type": "baseline_smoke",
        "algorithm": f"m15_structured_{method_slug}",
        "method": args.method,
        "tag": "m15_baseline_smoke",
        "ablation": f"m15_1_{method_slug}_baseline_smoke",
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
    heuristic = M15HeuristicBaseline(enable_noncritical_blocks=not args.disable_noncritical_blocks)
    summaries: list[dict[str, Any]] = []

    for episode in range(args.episodes):
        obs, info = env.reset(seed=args.seed + episode)
        acc = EpisodeAccumulator(episode)
        selected_head_counts: Counter[str] = Counter()
        candidate_head_counts: Counter[str] = Counter()
        heuristic_reason_counts: Counter[str] = Counter()
        node_candidates = 0
        edge_candidates = 0
        grounded_node_candidates = 0
        grounded_edge_candidates = 0
        missing_node_candidates = 0
        missing_edge_candidates = 0
        selected_missing_node_targets = 0
        selected_missing_edge_targets = 0

        for step in range(args.episode_steps):
            catalog = ActionCatalog.from_env(env, agents)
            masks = {agent: list(env.action_mask(agent)) for agent in agents}
            structured: dict[str, StructuredAction] = {}
            executed: dict[str, int] = {}
            grounding_by_agent: dict[str, dict[str, Any]] = {}
            heuristic_decisions: dict[str, dict[str, Any]] = {}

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

                per_agent_counts = Counter(candidate.head_type for candidate in candidates)
                candidate_head_counts.update(per_agent_counts)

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

                if args.method == "random-valid":
                    action = rng.choice(candidates)
                    decision = {"reason": "random_valid_sample", "action_type": action.action_type, "head_type": action.head_type}
                else:
                    action_index = heuristic.act(
                        agent,
                        obs[agent],
                        env,
                        catalog,
                        masks[agent],
                        preference_mode=args.preference_mode,
                    )
                    action = catalog.for_action(agent, action_index)
                    last_decision = heuristic.last_decision(agent)
                    decision = last_decision.to_dict() if last_decision is not None else {
                        "reason": "heuristic_unknown",
                        "action_type": action.action_type,
                        "head_type": action.head_type,
                    }

                structured[agent] = action
                executed[agent] = int(action.index)
                selected_head_counts[action.head_type] += 1
                heuristic_reason_counts[str(decision.get("reason", "unknown"))] += 1
                heuristic_decisions[agent] = decision
                if action.head_type == "node" and action.target_entity not in host_nodes:
                    selected_missing_node_targets += 1
                if action.head_type == "edge" and action.target_entity not in traffic_targets:
                    selected_missing_edge_targets += 1

                grounding_by_agent[agent] = {
                    "graph_node_count": len(graph.node_ids),
                    "graph_edge_count": len(graph.edge_ids),
                    "candidate_head_counts": dict(per_agent_counts),
                    "node_candidates": agent_node_total,
                    "edge_candidates": agent_edge_total,
                    "grounded_node_candidates": agent_node_grounded,
                    "grounded_edge_candidates": agent_edge_grounded,
                    "missing_node_candidates": sorted(set(agent_missing_nodes))[:10],
                    "missing_edge_candidates": sorted(set(agent_missing_edges))[:10],
                }

            logger.log_action_selection(
                {
                    "episode": episode,
                    "step": step,
                    "policy": args.method,
                    "selected_actions": {agent: action.to_dict() for agent, action in structured.items()},
                    "executed_indices": executed,
                    "heuristic_decisions": heuristic_decisions,
                    "grounding_by_agent": grounding_by_agent,
                }
            )
            obs, rewards, terminated, truncated, info = env.step(executed, messages=empty_messages(agents))
            acc.record_step(rewards, structured, masks, None)
            logger.log_episode(
                {
                    "episode": episode,
                    "step": step,
                    "actions": {agent: action.to_dict() for agent, action in structured.items()},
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
                "candidate_head_distribution": dict(candidate_head_counts),
                "heuristic_reason_distribution": dict(heuristic_reason_counts),
                "node_candidate_count": node_candidates,
                "edge_candidate_count": edge_candidates,
                "grounded_node_candidate_count": grounded_node_candidates,
                "grounded_edge_candidate_count": grounded_edge_candidates,
                "missing_node_candidate_count": missing_node_candidates,
                "missing_edge_candidate_count": missing_edge_candidates,
                "selected_missing_node_target_count": selected_missing_node_targets,
                "selected_missing_edge_target_count": selected_missing_edge_targets,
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
        "selected_missing_node_target_count",
        "selected_missing_edge_target_count",
    ]:
        aggregate[field] = sum(int(item.get(field, 0)) for item in summaries)
    aggregate["node_grounding_rate"] = aggregate["grounded_node_candidate_count"] / max(1, aggregate["node_candidate_count"])
    aggregate["edge_grounding_rate"] = aggregate["grounded_edge_candidate_count"] / max(1, aggregate["edge_candidate_count"])
    aggregate["selected_head_distribution"] = _merge_counts(summaries, "selected_head_distribution")
    aggregate["candidate_head_distribution"] = _merge_counts(summaries, "candidate_head_distribution")
    aggregate["heuristic_reason_distribution"] = _merge_counts(summaries, "heuristic_reason_distribution")
    logger.write_metrics(summaries)
    logger.write_summary(
        "M15 baseline smoke",
        aggregate,
        notes=(
            "M15-1 smoke validates random-valid and heuristic-only structured action baselines. "
            "It does not train PPO or enable M14 evidence overrides."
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
