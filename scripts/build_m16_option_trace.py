from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys
from typing import Any

from cage4_eahmarl.agents.m15_heuristic import M15HeuristicBaseline
from cage4_eahmarl.envs.action_catalog import ActionCatalog
from cage4_eahmarl.envs.cage4_factory import Cage4EnvConfig, blue_agents, empty_messages, make_cage4_env
from cage4_eahmarl.envs.entity_interface import build_entity_observation
from cage4_eahmarl.envs.m16_options import (
    M16OptionTarget,
    is_mission_safe_option_target,
    option_target_from_action,
    option_targets_from_catalog,
)
from cage4_eahmarl.models.m16_bc_policy import (
    state_features_from_entity,
    target_features_from_option_target,
)
from cage4_eahmarl.training.logger import RunLogger
from cage4_eahmarl.training.metrics import EpisodeAccumulator, aggregate_episode_summaries


def _merge_counts(items: list[dict[str, Any]], key: str) -> dict[str, int]:
    merged: Counter[str] = Counter()
    for item in items:
        merged.update(item.get(key, {}))
    return dict(merged)


def _append_jsonl(path: Path, record: dict[str, Any]) -> None:
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(record, ensure_ascii=False) + "\n")


def _same_option_target(left: M16OptionTarget, right: M16OptionTarget) -> bool:
    return (
        left.option == right.option
        and left.target_kind == right.target_kind
        and left.target_entity == right.target_entity
        and left.source_zone == right.source_zone
        and left.target_zone == right.target_zone
    )


def main() -> None:
    parser = argparse.ArgumentParser(description="Build M16 heuristic option/target trace.")
    parser.add_argument("--episodes", type=int, default=1)
    parser.add_argument("--episode-steps", type=int, default=500)
    parser.add_argument("--seed", type=int, default=1610)
    parser.add_argument("--cage4-root", default="/home/waylandlee/cc4")
    parser.add_argument("--preference-mode", default="static")
    parser.add_argument("--out-dir", default="/home/waylandlee/research-proposal/cage4-eahmarl/runs")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--no-pad-spaces", action="store_true")
    parser.add_argument("--disable-noncritical-blocks", action="store_true")
    args = parser.parse_args()

    run_id = args.run_id or f"m16_option_trace_heuristic_{args.episodes}x{args.episode_steps}_seed{args.seed}"
    logger = RunLogger(args.out_dir, run_id=run_id, overwrite=args.overwrite)
    config = {
        **vars(args),
        "run_type": "m16_option_trace",
        "algorithm": "m16_heuristic_option_oracle",
        "tag": "m16_stage2_option_trace",
        "ablation": "m16_stage2_heuristic_trace",
        "eval_scenario": "default_eval",
        "train_seed": "",
        "eval_seed": args.seed,
        "pad_spaces": not args.no_pad_spaces,
    }
    logger.write_config(config)
    logger.mark_running(command=" ".join(sys.argv), config=config)
    logger.install_exception_hook()

    trace_path = logger.run_dir / "m16_option_trace.jsonl"
    summary_path = logger.run_dir / "m16_option_trace_summary.json"
    env = make_cage4_env(
        Cage4EnvConfig(
            cage4_root=Path(args.cage4_root),
            steps=args.episode_steps,
            pad_spaces=not args.no_pad_spaces,
        )
    )
    agents = blue_agents(env)
    heuristic = M15HeuristicBaseline(enable_noncritical_blocks=not args.disable_noncritical_blocks)
    episode_summaries: list[dict[str, Any]] = []
    option_counts: Counter[str] = Counter()
    action_counts: Counter[str] = Counter()
    target_kind_counts: Counter[str] = Counter()
    reason_counts: Counter[str] = Counter()
    safety_counts: Counter[str] = Counter()
    missing_target_count = 0
    total_records = 0

    for episode in range(args.episodes):
        obs, info = env.reset(seed=args.seed + episode)
        accumulator = EpisodeAccumulator(episode)

        for step in range(args.episode_steps):
            catalog = ActionCatalog.from_env(env, agents)
            masks = {agent: list(env.action_mask(agent)) for agent in agents}
            actions: dict[str, int] = {}
            structured = {}

            for agent in agents:
                entity_obs = build_entity_observation(
                    env,
                    agent,
                    obs[agent],
                    preference_mode=args.preference_mode,
                )
                action_index = heuristic.act(
                    agent,
                    obs[agent],
                    env,
                    catalog,
                    masks[agent],
                    preference_mode=args.preference_mode,
                )
                action = catalog.for_action(agent, action_index)
                decision = heuristic.last_decision(agent)
                option_target = option_target_from_action(action, reason="heuristic_oracle")
                safe, safety_reason = is_mission_safe_option_target(option_target, entity_obs=entity_obs)
                state_features = state_features_from_entity(entity_obs)
                target_features = target_features_from_option_target(option_target, entity_obs)
                candidate_targets = []
                for candidate in option_targets_from_catalog(agent, catalog):
                    candidate_safe, candidate_safety_reason = is_mission_safe_option_target(candidate, entity_obs=entity_obs)
                    candidate_targets.append(
                        {
                            "option_target": candidate.to_dict(),
                            "target_features": target_features_from_option_target(candidate, entity_obs),
                            "is_selected": _same_option_target(candidate, option_target),
                            "is_same_option": candidate.option == option_target.option,
                            "safe_by_m16_shield": candidate_safe,
                            "shield_reason": candidate_safety_reason,
                        }
                    )
                record = {
                    "episode": episode,
                    "step": step,
                    "agent": agent,
                    "mission_phase": entity_obs.agent.mission_phase,
                    "option_target": option_target.to_dict(),
                    "state_features": state_features,
                    "target_features": target_features,
                    "candidate_targets": candidate_targets,
                    "action": action.to_dict(),
                    "heuristic_decision": decision.to_dict() if decision is not None else {},
                    "safe_by_m16_shield": safe,
                    "shield_reason": safety_reason,
                    "host_count": sum(1 for host in entity_obs.hosts if host.exists),
                    "alerted_host_count": sum(
                        1
                        for host in entity_obs.hosts
                        if host.exists and (host.malicious_process_alert or host.network_connection_alert)
                    ),
                    "traffic_edge_count": len(entity_obs.traffic_edges),
                    "critical_blocked_edge_count": sum(
                        1
                        for edge in entity_obs.traffic_edges
                        if edge.mission_critical and edge.intended_allowed and edge.currently_blocked
                    ),
                }
                _append_jsonl(trace_path, record)

                total_records += 1
                option_counts[option_target.option] += 1
                action_counts[action.action_type] += 1
                target_kind_counts[option_target.target_kind or "none"] += 1
                reason_counts[str((decision.to_dict() if decision is not None else {}).get("reason", "unknown"))] += 1
                safety_counts[safety_reason] += 1
                missing_target_count += int(option_target.option not in {"MonitorLocal", "StabilizeSleep"} and not option_target.target_entity)
                actions[agent] = int(action.index)
                structured[agent] = action

            logger.log_action_selection(
                {
                    "episode": episode,
                    "step": step,
                    "policy": "m16_heuristic_option_oracle",
                    "executed_indices": actions,
                }
            )
            obs, rewards, terminated, truncated, info = env.step(actions, messages=empty_messages(agents))
            accumulator.record_step(rewards, structured, masks, None)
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

        episode_summaries.append(accumulator.summary())

    aggregate = aggregate_episode_summaries(episode_summaries)
    aggregate.update(
        {
            "trace_records": total_records,
            "option_distribution": dict(option_counts),
            "action_type_distribution": dict(action_counts),
            "target_kind_distribution": dict(target_kind_counts),
            "heuristic_reason_distribution": dict(reason_counts),
            "shield_reason_distribution": dict(safety_counts),
            "missing_target_count": missing_target_count,
            "option_label_coverage": 1.0 if total_records else 0.0,
            "target_label_coverage": 1.0 - (missing_target_count / max(1, total_records)),
        }
    )
    summary_path.write_text(json.dumps(aggregate, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.write_metrics(episode_summaries)
    logger.write_summary(
        "M16 heuristic option trace",
        aggregate,
        notes=(
            "M16-2 builds an option/target trace from the strong M15 heuristic. "
            "This artifact is intended for coverage diagnostics and later BC warm-start; "
            "it is not a learned policy result."
        ),
    )
    logger.mark_completed({"checkpoint_exists": False, "m16_option_trace_exists": trace_path.exists()})
    print(f"run_dir={logger.run_dir}")
    print(json.dumps(aggregate, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
