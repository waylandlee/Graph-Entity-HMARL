from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import sys
from typing import Any

from cage4_eahmarl.agents.m15_heuristic import M15HeuristicBaseline
from cage4_eahmarl.envs.action_catalog import ActionCatalog
from cage4_eahmarl.envs.cage4_factory import Cage4EnvConfig, blue_agents, empty_messages, make_cage4_env
from cage4_eahmarl.envs.entity_interface import build_entity_observation
from cage4_eahmarl.envs.m16_options import (
    map_option_target_to_action,
    option_target_from_action,
    ranked_option_targets_from_entities,
)
from cage4_eahmarl.training.logger import RunLogger
from cage4_eahmarl.training.metrics import EpisodeAccumulator, aggregate_episode_summaries


def _merge_counts(items: list[dict[str, Any]], key: str) -> dict[str, int]:
    merged: Counter[str] = Counter()
    for item in items:
        merged.update(item.get(key, {}))
    return dict(merged)


def main() -> None:
    parser = argparse.ArgumentParser(description="M16-1 option-target pipeline smoke.")
    parser.add_argument("--episodes", type=int, default=1)
    parser.add_argument("--episode-steps", type=int, default=50)
    parser.add_argument("--seed", type=int, default=1601)
    parser.add_argument("--cage4-root", default="/home/waylandlee/cc4")
    parser.add_argument("--preference-mode", default="static")
    parser.add_argument("--out-dir", default="/home/waylandlee/research-proposal/cage4-eahmarl/runs")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--no-pad-spaces", action="store_true")
    parser.add_argument("--source", choices=["heuristic", "ranked-entity"], default="heuristic")
    args = parser.parse_args()

    run_id = args.run_id or f"m16_option_target_smoke_{args.source}_{args.episodes}x{args.episode_steps}_seed{args.seed}"
    logger = RunLogger(args.out_dir, run_id=run_id, overwrite=args.overwrite)
    config = {
        **vars(args),
        "run_type": "m16_option_target_smoke",
        "algorithm": "m16_option_target_pipeline",
        "tag": "m16_stage1_option_target",
        "ablation": f"m16_stage1_{args.source}",
        "eval_scenario": "default_eval",
        "train_seed": "",
        "eval_seed": args.seed,
        "pad_spaces": not args.no_pad_spaces,
    }
    logger.write_config(config)
    logger.mark_running(command=" ".join(sys.argv), config=config)
    logger.install_exception_hook()

    env = make_cage4_env(
        Cage4EnvConfig(
            cage4_root=Path(args.cage4_root),
            steps=args.episode_steps,
            pad_spaces=not args.no_pad_spaces,
        )
    )
    agents = blue_agents(env)
    heuristic = M15HeuristicBaseline()
    summaries: list[dict[str, Any]] = []

    for episode in range(args.episodes):
        obs, info = env.reset(seed=args.seed + episode)
        accumulator = EpisodeAccumulator(episode)
        option_counts: Counter[str] = Counter()
        action_counts: Counter[str] = Counter()
        shield_counts: Counter[str] = Counter()
        source_reason_counts: Counter[str] = Counter()

        for step in range(args.episode_steps):
            catalog = ActionCatalog.from_env(env, agents)
            masks = {agent: list(env.action_mask(agent)) for agent in agents}
            actions: dict[str, int] = {}
            mapped_by_agent: dict[str, dict[str, Any]] = {}

            for agent in agents:
                entity_obs = build_entity_observation(
                    env,
                    agent,
                    obs[agent],
                    preference_mode=args.preference_mode,
                )
                if args.source == "heuristic":
                    heuristic_idx = heuristic.act(
                        agent,
                        obs[agent],
                        env,
                        catalog,
                        masks[agent],
                        preference_mode=args.preference_mode,
                    )
                    option_target = option_target_from_action(
                        catalog.for_action(agent, heuristic_idx),
                        reason="heuristic_oracle",
                    )
                else:
                    candidates = ranked_option_targets_from_entities(entity_obs)
                    option_target = candidates[0]

                mapped = map_option_target_to_action(
                    agent,
                    option_target,
                    catalog,
                    masks[agent],
                    entity_obs=entity_obs,
                    apply_shield=True,
                )
                actions[agent] = mapped.action_index
                option_counts[mapped.option_target.option] += 1
                action_counts[mapped.action.action_type] += 1
                shield_counts[mapped.shield_reason] += 1
                source_reason_counts[mapped.option_target.reason] += 1
                mapped_by_agent[agent] = mapped.to_dict()

            logger.log_action_selection(
                {
                    "episode": episode,
                    "step": step,
                    "policy": "m16_option_target_pipeline",
                    "mapped_actions": mapped_by_agent,
                    "executed_indices": actions,
                }
            )
            structured = {agent: catalog.for_action(agent, index) for agent, index in actions.items()}
            obs, rewards, terminated, truncated, info = env.step(actions, messages=empty_messages(agents))
            accumulator.record_step(rewards, structured, masks, None)
            logger.log_episode(
                {
                    "episode": episode,
                    "step": step,
                    "actions": {agent: item.to_dict() for agent, item in structured.items()},
                    "rewards": rewards,
                    "terminated": terminated,
                    "truncated": truncated,
                }
            )
            if all(terminated.get(agent, False) or truncated.get(agent, False) for agent in agents):
                break

        summary = accumulator.summary()
        summary.update(
            {
                "option_distribution": dict(option_counts),
                "action_type_distribution": dict(action_counts),
                "shield_reason_distribution": dict(shield_counts),
                "source_reason_distribution": dict(source_reason_counts),
                "shield_intervention_count": sum(
                    count for reason, count in shield_counts.items() if reason != "allowed"
                ),
            }
        )
        summaries.append(summary)

    aggregate = aggregate_episode_summaries(summaries)
    aggregate["option_distribution"] = _merge_counts(summaries, "option_distribution")
    aggregate["action_type_distribution"] = _merge_counts(summaries, "action_type_distribution")
    aggregate["shield_reason_distribution"] = _merge_counts(summaries, "shield_reason_distribution")
    aggregate["source_reason_distribution"] = _merge_counts(summaries, "source_reason_distribution")
    aggregate["shield_intervention_count"] = sum(int(item.get("shield_intervention_count", 0)) for item in summaries)
    logger.write_metrics(summaries)
    logger.write_summary(
        "M16 option-target smoke",
        aggregate,
        notes=(
            "M16-1 validates the option-target mapper and mission-aware shield in the live CAGE4 "
            "environment. This smoke does not train BC, PPO, MAPPO, or option-credit critics."
        ),
    )
    logger.mark_completed({"checkpoint_exists": False})
    print(f"run_dir={logger.run_dir}")
    print(aggregate)


if __name__ == "__main__":
    main()
