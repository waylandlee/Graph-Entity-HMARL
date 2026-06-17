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
from cage4_eahmarl.training.logger import RunLogger
from cage4_eahmarl.training.metrics import EpisodeAccumulator, aggregate_episode_summaries


def main() -> None:
    parser = argparse.ArgumentParser(description="M15-1 structured action translation smoke.")
    parser.add_argument("--episodes", type=int, default=1)
    parser.add_argument("--episode-steps", type=int, default=20)
    parser.add_argument("--seed", type=int, default=1501)
    parser.add_argument("--cage4-root", default="/home/waylandlee/cc4")
    parser.add_argument("--out-dir", default="/home/waylandlee/research-proposal/cage4-eahmarl/runs")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--no-pad-spaces", action="store_true")
    args = parser.parse_args()

    run_id = args.run_id or f"m15_action_translation_smoke_{args.episodes}x{args.episode_steps}_seed{args.seed}"
    logger = RunLogger(args.out_dir, run_id=run_id, overwrite=args.overwrite)
    run_config = {
        **vars(args),
        "run_type": "smoke",
        "algorithm": "m15_structured_action_random_valid",
        "method": "random_valid_structured_candidates",
        "tag": "m15_action_translation",
        "ablation": "m15_1_action_translation_smoke",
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
        candidate_head_counts: Counter[str] = Counter()
        missing_node_targets = 0
        missing_edge_targets = 0

        for step in range(args.episode_steps):
            catalog = ActionCatalog.from_env(env, agents)
            masks = {agent: list(env.action_mask(agent)) for agent in agents}
            structured: dict[str, StructuredAction] = {}
            executed: dict[str, int] = {}
            per_agent_candidate_counts: dict[str, dict[str, int]] = {}

            for agent in agents:
                candidates = catalog.structured_candidates(agent, {"node", "edge", "global"})
                if not candidates:
                    candidates = [catalog.for_action(agent, catalog.sleep_index(agent))]
                action = rng.choice(candidates)
                structured[agent] = action
                executed[agent] = int(action.index)
                selected_head_counts[action.head_type] += 1
                per_agent_counts = Counter(candidate.head_type for candidate in candidates)
                candidate_head_counts.update(per_agent_counts)
                per_agent_candidate_counts[agent] = dict(per_agent_counts)
                if action.head_type == "node" and not action.target_entity:
                    missing_node_targets += 1
                if action.head_type == "edge" and not (action.source_zone and action.target_zone):
                    missing_edge_targets += 1

            logger.log_action_selection(
                {
                    "episode": episode,
                    "step": step,
                    "policy": "random_valid_structured_candidates",
                    "selected_actions": {
                        agent: action.to_dict()
                        for agent, action in structured.items()
                    },
                    "executed_indices": executed,
                    "per_agent_candidate_head_counts": per_agent_candidate_counts,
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
                "candidate_head_distribution": dict(candidate_head_counts),
                "missing_node_target_count": missing_node_targets,
                "missing_edge_target_count": missing_edge_targets,
            }
        )
        summaries.append(summary)

    aggregate = aggregate_episode_summaries(summaries)
    aggregate["selected_head_distribution"] = _merge_counts(summaries, "selected_head_distribution")
    aggregate["candidate_head_distribution"] = _merge_counts(summaries, "candidate_head_distribution")
    aggregate["missing_node_target_count"] = sum(int(item.get("missing_node_target_count", 0)) for item in summaries)
    aggregate["missing_edge_target_count"] = sum(int(item.get("missing_edge_target_count", 0)) for item in summaries)
    logger.write_metrics(summaries)
    logger.write_summary(
        "M15 action translation smoke",
        aggregate,
        notes=(
            "M15-1 smoke only validates structured candidate index translation. "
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
