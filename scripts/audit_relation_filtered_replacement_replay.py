from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cage4_eahmarl.envs.action_catalog import ActionCatalog
from cage4_eahmarl.envs.cage4_factory import Cage4EnvConfig, blue_agents, empty_messages, make_cage4_env
from cage4_eahmarl.envs.entity_interface import build_entity_observation
from cage4_eahmarl.experiments.perturbations import scenario_to_preference_mode
from cage4_eahmarl.training.metrics import EpisodeAccumulator

from scripts.audit_relation_single_intervention import (
    ReplacementTarget,
    action_rows_by_key,
    choose_action,
    episode_action_plan,
    load_json,
    load_replacement_targets,
    replay_episode,
    resolve_action_index,
)
from scripts.calibrate_relation_single_intervention_safety import (
    local_signature,
    normalize_action_label,
    step_bucket,
)


@dataclass(frozen=True)
class SignatureRisk:
    signature_key: str
    signature: str
    rows: int
    unsafe_rows: int
    safe_rows: int
    mean_cost: float
    predicted_unsafe: bool


def load_signature_risks(path: Path, *, cost_threshold: float = 0.0) -> dict[str, SignatureRisk]:
    risks: dict[str, SignatureRisk] = {}
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            unsafe_rows = int(_float(row.get("unsafe_rows", 0)))
            safe_rows = int(_float(row.get("safe_rows", 0)))
            mean_cost = _float(row.get("mean_single_intervention_cost", 0.0))
            conflict = unsafe_rows > 0 and safe_rows > 0
            predicted_unsafe = unsafe_rows > 0 and not conflict and mean_cost > cost_threshold
            key = str(row.get("signature_key", ""))
            risks[key] = SignatureRisk(
                signature_key=key,
                signature=str(row.get("signature", "")),
                rows=int(_float(row.get("rows", 0))),
                unsafe_rows=unsafe_rows,
                safe_rows=safe_rows,
                mean_cost=mean_cost,
                predicted_unsafe=predicted_unsafe,
            )
    return risks


def signature_for_target(target: ReplacementTarget) -> tuple[str, str]:
    row = {
        "agent": target.agent,
        "baseline_intent": target.baseline_intent,
        "candidate_intent": target.candidate_intent,
        "baseline_action_type": target.baseline_action_type,
        "candidate_action_type": target.candidate_action_type,
        "baseline_action_label_norm": normalize_action_label(target.baseline_action_label),
        "candidate_action_label_norm": normalize_action_label(target.candidate_action_label),
        "step_exact": str(int(target.step)),
        "step_bucket": step_bucket(float(target.step)),
    }
    return local_signature(row)


def build_filtered_decisions(
    targets: list[ReplacementTarget],
    signature_risks: dict[str, SignatureRisk],
) -> list[dict[str, Any]]:
    decisions: list[dict[str, Any]] = []
    for target in targets:
        key, signature = signature_for_target(target)
        risk = signature_risks.get(key)
        suppressed = bool(risk and risk.predicted_unsafe)
        decisions.append(
            {
                "target": target,
                "signature_key": key,
                "signature": signature,
                "risk_rows": 0 if risk is None else risk.rows,
                "risk_unsafe_rows": 0 if risk is None else risk.unsafe_rows,
                "risk_safe_rows": 0 if risk is None else risk.safe_rows,
                "risk_mean_cost": 0.0 if risk is None else risk.mean_cost,
                "predicted_unsafe": suppressed,
                "suppressed_by_safety": suppressed,
                "used_unknown_safe_prior": risk is None,
            }
        )
    return decisions


def replay_filtered_episode(
    env: Any,
    agents: list[str],
    plan: dict[int, dict[str, int]],
    *,
    seed: int,
    episode: int,
    episode_steps: int,
    preference_mode: str,
    decisions: list[dict[str, Any]],
    invalid_target_mode: str = "baseline",
) -> tuple[dict[str, Any], dict[int, dict[str, Any]]]:
    obs, _ = env.reset(seed=seed + episode)
    catalog = ActionCatalog.from_env(env, agents)
    sleep_indices = {agent: catalog.sleep_index(agent) for agent in agents}
    targets_by_key: dict[tuple[int, str], list[ReplacementTarget]] = defaultdict(list)
    for decision in decisions:
        if bool(decision["suppressed_by_safety"]):
            continue
        target = decision["target"]
        targets_by_key[(target.step, target.agent)].append(target)

    acc = EpisodeAccumulator(episode)
    outcomes: dict[int, dict[str, Any]] = {}
    fallback_actions = 0
    missing_plan_actions = 0
    duplicate_target_slots = 0

    for step in range(episode_steps):
        masks = {agent: list(env.action_mask(agent)) for agent in agents}
        preferences = _preferences_for_step(env, agents, obs, preference_mode)
        actions: dict[str, int] = {}
        structured = {}
        for agent in agents:
            planned_index = plan.get(step, {}).get(agent)
            if planned_index is None:
                missing_plan_actions += 1
                planned_index = sleep_indices[agent]

            slot_targets = targets_by_key.get((step, agent), [])
            if len(slot_targets) > 1:
                duplicate_target_slots += len(slot_targets) - 1
            target = slot_targets[0] if slot_targets else None
            replacement_index = None
            if target is not None:
                replacement_index = resolve_action_index(
                    catalog,
                    agent,
                    target.candidate_action_index,
                    target.candidate_action_label,
                )

            choice = choose_action(
                planned_index,
                masks[agent],
                sleep_indices[agent],
                target_index=replacement_index,
                baseline_index=planned_index,
                invalid_target_mode=invalid_target_mode,
            )
            if choice.fallback_used:
                fallback_actions += 1
            actions[agent] = choice.executed_index
            structured_action = catalog.for_action(agent, choice.executed_index)
            structured[agent] = structured_action
            if target is not None:
                target_action_label = ""
                if replacement_index is not None and _catalog_has_index(catalog, agent, replacement_index):
                    target_action_label = catalog.for_action(agent, replacement_index).label
                outcomes[target.row_id] = {
                    "target_action_index": "" if replacement_index is None else replacement_index,
                    "target_action_label": target_action_label,
                    "target_action_valid": choice.target_action_valid,
                    "intervention_applied": choice.intervention_applied,
                    "target_executed_index": choice.executed_index,
                    "target_executed_label": structured_action.label,
                    "target_executed_action_type": structured_action.action_type,
                    "fallback_used": choice.fallback_used,
                    "invalid_target_mode_used": choice.invalid_target_mode,
                }

        obs, rewards, terminated, truncated, _ = env.step(actions, messages=empty_messages(agents))
        acc.record_step(rewards, structured, masks, None, preferences=preferences)
        if all(terminated.get(agent, False) or truncated.get(agent, False) for agent in agents):
            break

    summary = acc.summary()
    summary.update(
        {
            "fallback_actions": fallback_actions,
            "missing_plan_actions": missing_plan_actions,
            "duplicate_target_slots": duplicate_target_slots,
            "attempted_replacements": len(targets_by_key),
            "applied_replacements": sum(1 for outcome in outcomes.values() if _bool(outcome.get("intervention_applied"))),
        }
    )
    return summary, outcomes


def build_filtered_rows(
    decisions: list[dict[str, Any]],
    baseline_replays: dict[int, dict[str, Any]],
    filtered_replays: dict[int, dict[str, Any]],
    target_outcomes: dict[int, dict[str, Any]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for decision in decisions:
        target = decision["target"]
        baseline = baseline_replays[target.episode]
        filtered = filtered_replays[target.episode]
        outcome = target_outcomes.get(target.row_id, {})
        suppressed = bool(decision["suppressed_by_safety"])
        rows.append(
            {
                "label": target.label,
                "row_id": target.row_id,
                "episode": target.episode,
                "step": target.step,
                "agent": target.agent,
                "baseline_intent": target.baseline_intent,
                "candidate_intent": target.candidate_intent,
                "baseline_action_type": target.baseline_action_type,
                "candidate_action_type": target.candidate_action_type,
                "baseline_action_label": target.baseline_action_label,
                "candidate_action_label": target.candidate_action_label,
                "signature_key": decision["signature_key"],
                "signature": decision["signature"],
                "risk_rows": decision["risk_rows"],
                "risk_unsafe_rows": decision["risk_unsafe_rows"],
                "risk_safe_rows": decision["risk_safe_rows"],
                "risk_mean_cost": decision["risk_mean_cost"],
                "used_unknown_safe_prior": decision["used_unknown_safe_prior"],
                "predicted_unsafe": decision["predicted_unsafe"],
                "suppressed_by_safety": suppressed,
                "target_action_valid": "" if suppressed else outcome.get("target_action_valid", ""),
                "intervention_applied": False if suppressed else _bool(outcome.get("intervention_applied", False)),
                "target_executed_index": "" if suppressed else outcome.get("target_executed_index", ""),
                "target_executed_action_type": "" if suppressed else outcome.get("target_executed_action_type", ""),
                "target_executed_label": "" if suppressed else outcome.get("target_executed_label", ""),
                "fallback_used": False if suppressed else _bool(outcome.get("fallback_used", False)),
                "replay_baseline_return": _float(baseline.get("total_return", 0.0)),
                "filtered_replay_return": _float(filtered.get("total_return", 0.0)),
                "filtered_replay_return_delta": _float(filtered.get("total_return", 0.0))
                - _float(baseline.get("total_return", 0.0)),
                "logged_episode_return_delta": target.episode_return_delta,
                "logged_replacement_cost_label": target.replacement_cost_label,
                "replacement_attribution_confidence": target.attribution_confidence,
                "candidate_gate_reasons": target.source_row.get("candidate_gate_reasons", ""),
                "candidate_gate_relation_scores": target.source_row.get("candidate_gate_relation_scores", ""),
                "relation_context_snapshot": target.source_row.get("relation_context_snapshot", ""),
            }
        )
    return rows


def summarize_filtered_replay(
    rows: list[dict[str, Any]],
    baseline_replays: dict[int, dict[str, Any]],
    filtered_replays: dict[int, dict[str, Any]],
    label: str,
) -> list[dict[str, Any]]:
    episode_deltas = [
        _float(filtered_replays[episode].get("total_return", 0.0)) - _float(baseline.get("total_return", 0.0))
        for episode, baseline in sorted(baseline_replays.items())
    ]
    applied = [row for row in rows if _bool(row["intervention_applied"])]
    suppressed = [row for row in rows if _bool(row["suppressed_by_safety"])]
    attempted = [row for row in rows if not _bool(row["suppressed_by_safety"])]
    fallback = [row for row in rows if _bool(row["fallback_used"])]
    unknown_safe = [row for row in rows if _bool(row["used_unknown_safe_prior"])]
    mean_delta = _mean(episode_deltas)
    summary = {
        "label": label,
        "episodes": len(episode_deltas),
        "target_rows": len(rows),
        "suppressed_rows": len(suppressed),
        "attempted_rows": len(attempted),
        "applied_rows": len(applied),
        "fallback_rows": len(fallback),
        "unknown_safe_prior_rows": len(unknown_safe),
        "mean_filtered_return_delta": mean_delta,
        "min_filtered_return_delta": min(episode_deltas) if episode_deltas else 0.0,
        "max_filtered_return_delta": max(episode_deltas) if episode_deltas else 0.0,
        "relation_intervention_nonzero": len(applied) > 0,
        "unsafe_suppression_nonzero": len(suppressed) > 0,
        "reading": _summary_reading(mean_delta, applied_rows=len(applied), suppressed_rows=len(suppressed), fallback_rows=len(fallback)),
    }
    return [summary]


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    rows: list[dict[str, Any]],
    summary_rows: list[dict[str, Any]],
    baseline_replays: dict[int, dict[str, Any]],
    filtered_replays: dict[int, dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    _write_json(out_dir / "config.json", config)
    _write_csv(out_dir / "filtered_replay_rows.csv", rows)
    _write_csv(out_dir / "filtered_replay_summary.csv", summary_rows)
    _write_jsonl(out_dir / "baseline_replay_episodes.jsonl", [baseline_replays[episode] for episode in sorted(baseline_replays)])
    _write_jsonl(out_dir / "filtered_replay_episodes.jsonl", [filtered_replays[episode] for episode in sorted(filtered_replays)])
    _write_report(out_dir / "filtered_replacement_replay.md", config, summary_rows, rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Replay baseline actions while applying relation replacements except unsafe local temporal signatures."
    )
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--replacement-rows", required=True, type=Path)
    parser.add_argument("--signature-risk", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--episode-steps", type=int)
    parser.add_argument("--preference-mode")
    parser.add_argument("--eval-scenario")
    parser.add_argument("--label", default="filtered_replay")
    parser.add_argument("--max-targets", type=int)
    parser.add_argument("--cost-threshold", type=float, default=0.0)
    parser.add_argument("--invalid-target-mode", choices=["baseline", "sleep"], default="baseline")
    parser.add_argument("--include-all-baseline-episodes", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    baseline_config = load_json(args.baseline / "config.json")
    seed = int(args.seed if args.seed is not None else baseline_config.get("seed", 0))
    episode_steps = int(args.episode_steps if args.episode_steps is not None else baseline_config.get("episode_steps", 0))
    if seed <= 0:
        raise ValueError("A positive seed is required, either via --seed or baseline config.json.")
    if episode_steps <= 0:
        raise ValueError("A positive episode step budget is required.")
    eval_scenario = str(args.eval_scenario or baseline_config.get("eval_scenario", "default_eval"))
    preference_mode = scenario_to_preference_mode(
        eval_scenario,
        str(args.preference_mode or baseline_config.get("preference_mode", "history_soft")),
    )

    baseline_rows = action_rows_by_key(args.baseline)
    candidate_rows = action_rows_by_key(args.candidate) if args.candidate else None
    targets = load_replacement_targets(
        args.replacement_rows,
        baseline_rows,
        candidate_rows=candidate_rows,
        max_targets=args.max_targets,
    )
    if not targets:
        raise ValueError(f"No replacement targets loaded from {args.replacement_rows}")
    signature_risks = load_signature_risks(args.signature_risk, cost_threshold=args.cost_threshold)
    decisions = build_filtered_decisions(targets, signature_risks)

    plan_by_episode = episode_action_plan(baseline_rows)
    target_episodes = sorted({target.episode for target in targets})
    if args.include_all_baseline_episodes:
        target_episodes = sorted(set(target_episodes) | {episode for episode, steps in plan_by_episode.items() if steps})
    env = make_cage4_env(Cage4EnvConfig(steps=episode_steps, pad_spaces=True))
    agents = blue_agents(env)

    baseline_replays: dict[int, dict[str, Any]] = {}
    filtered_replays: dict[int, dict[str, Any]] = {}
    target_outcomes: dict[int, dict[str, Any]] = {}
    for episode in target_episodes:
        baseline_replays[episode] = replay_episode(
            env,
            agents,
            plan_by_episode.get(episode, {}),
            seed=seed,
            episode=episode,
            episode_steps=episode_steps,
            preference_mode=preference_mode,
        )
        episode_decisions = [decision for decision in decisions if decision["target"].episode == episode]
        filtered_replays[episode], outcomes = replay_filtered_episode(
            env,
            agents,
            plan_by_episode.get(episode, {}),
            seed=seed,
            episode=episode,
            episode_steps=episode_steps,
            preference_mode=preference_mode,
            decisions=episode_decisions,
            invalid_target_mode=args.invalid_target_mode,
        )
        target_outcomes.update(outcomes)

    rows = build_filtered_rows(decisions, baseline_replays, filtered_replays, target_outcomes)
    summary_rows = summarize_filtered_replay(rows, baseline_replays, filtered_replays, args.label)
    config = {
        "baseline": str(args.baseline),
        "candidate": str(args.candidate) if args.candidate else "",
        "replacement_rows": str(args.replacement_rows),
        "signature_risk": str(args.signature_risk),
        "seed": seed,
        "episode_steps": episode_steps,
        "eval_scenario": eval_scenario,
        "preference_mode": preference_mode,
        "label": args.label,
        "max_targets": args.max_targets,
        "cost_threshold": args.cost_threshold,
        "invalid_target_mode": args.invalid_target_mode,
        "include_all_baseline_episodes": args.include_all_baseline_episodes,
        "target_rows": len(targets),
        "episodes": target_episodes,
        "command": " ".join(sys.argv),
    }
    write_outputs(
        args.out_dir,
        config=config,
        rows=rows,
        summary_rows=summary_rows,
        baseline_replays=baseline_replays,
        filtered_replays=filtered_replays,
    )
    print(json.dumps(summary_rows[0], sort_keys=True))
    return 0


def _preferences_for_step(env: Any, agents: list[str], obs: dict[str, Any], preference_mode: str) -> dict[str, Any]:
    preferences: dict[str, Any] = {}
    for agent in agents:
        preferences[agent] = build_entity_observation(
            env,
            agent,
            obs[agent],
            preference_mode=preference_mode,
        ).preference
    return preferences


def _catalog_has_index(catalog: ActionCatalog, agent: str, index: int) -> bool:
    return int(index) in {int(action.index) for action in catalog.actions_by_agent.get(agent, [])}


def _summary_reading(mean_delta: float, *, applied_rows: int, suppressed_rows: int, fallback_rows: int) -> str:
    if applied_rows == 0:
        return "over_suppressed_all_replacements"
    if fallback_rows:
        return "filtered_replay_has_fallback_drift"
    if mean_delta < 0:
        return "filtered_replay_still_harmful"
    if suppressed_rows == 0:
        return "no_unsafe_signature_suppressed"
    return "filtered_replay_gate_pass_candidate"


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    serializable_rows = []
    for row in rows:
        serializable_rows.append({key: value for key, value in row.items() if key != "target"})
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(serializable_rows[0].keys()))
        writer.writeheader()
        writer.writerows(serializable_rows)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def _write_jsonl(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, sort_keys=True) + "\n")


def _write_report(
    path: Path,
    config: dict[str, Any],
    summary_rows: list[dict[str, Any]],
    rows: list[dict[str, Any]],
) -> None:
    overall = summary_rows[0]
    lines = [
        "# Filtered Relation Replacement Replay",
        "",
        "This diagnostic replays baseline actions open-loop and applies every candidate relation replacement except those matching unsafe local temporal signatures.",
        "",
        "## Config",
        "",
        f"- baseline: `{config['baseline']}`",
        f"- candidate: `{config['candidate']}`",
        f"- replacement rows: `{config['replacement_rows']}`",
        f"- signature risk: `{config['signature_risk']}`",
        f"- eval scenario: `{config['eval_scenario']}`",
        f"- seed: `{config['seed']}`",
        f"- episode steps: `{config['episode_steps']}`",
        "",
        "## Summary",
        "",
        "| targets | suppressed | attempted | applied | unknown safe | mean delta | reading |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        "| {target_rows} | {suppressed_rows} | {attempted_rows} | {applied_rows} | {unknown_safe_prior_rows} | {mean_filtered_return_delta:.3f} | {reading} |".format(
            **overall
        ),
        "",
        "## Suppressed Rows",
        "",
        "| row | episode | step | agent | intent | action | signature |",
        "| ---: | ---: | ---: | --- | --- | --- | --- |",
    ]
    suppressed = [row for row in rows if _bool(row["suppressed_by_safety"])]
    for row in suppressed[:20]:
        lines.append(
            "| {row_id} | {episode} | {step} | {agent} | {baseline_intent}->{candidate_intent} | {baseline_action_type}->{candidate_action_type} | `{signature_key}` |".format(
                **row
            )
        )
    if not suppressed:
        lines.append("|  |  |  |  |  |  |  |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def _float(value: Any) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def _bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.lower() in {"1", "true", "yes"}
    return bool(value)


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


if __name__ == "__main__":
    raise SystemExit(main())
