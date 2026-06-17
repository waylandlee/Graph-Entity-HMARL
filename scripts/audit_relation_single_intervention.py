from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from cage4_eahmarl.envs.action_catalog import ActionCatalog
from cage4_eahmarl.envs.cage4_factory import Cage4EnvConfig, blue_agents, empty_messages, make_cage4_env
from cage4_eahmarl.envs.entity_interface import build_entity_observation
from cage4_eahmarl.experiments.perturbations import scenario_to_preference_mode
from cage4_eahmarl.training.metrics import EpisodeAccumulator


EPSILON = 1e-9


@dataclass(frozen=True)
class ReplacementTarget:
    row_id: int
    label: str
    episode: int
    step: int
    agent: str
    baseline_intent: str
    candidate_intent: str
    baseline_action_type: str
    candidate_action_type: str
    baseline_action_label: str
    candidate_action_label: str
    baseline_action_index: int | None
    candidate_action_index: int | None
    episode_return_delta: float
    replacement_cost_label: str
    attribution_confidence: str
    source_row: dict[str, str]


@dataclass(frozen=True)
class ActionChoice:
    planned_index: int
    executed_index: int
    fallback_used: bool
    target_action_valid: bool | None = None
    intervention_applied: bool = False
    invalid_target_mode: str = ""


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def load_json(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def action_rows_by_key(run_dir: Path) -> dict[tuple[int, int, str], dict[str, Any]]:
    rows: dict[tuple[int, int, str], dict[str, Any]] = {}
    for row in load_jsonl(run_dir / "action_selection.jsonl"):
        rows[(int(row["episode"]), int(row["step"]), str(row["agent"]))] = row
    return rows


def episode_action_plan(action_rows: dict[tuple[int, int, str], dict[str, Any]]) -> dict[int, dict[int, dict[str, int]]]:
    plan: dict[int, dict[int, dict[str, int]]] = defaultdict(lambda: defaultdict(dict))
    for (episode, step, agent), row in action_rows.items():
        action = _action(row)
        if "index" not in action:
            continue
        plan[episode][step][agent] = int(action["index"])
    return {episode: dict(steps) for episode, steps in plan.items()}


def load_replacement_targets(
    replacement_rows_path: Path,
    baseline_rows: dict[tuple[int, int, str], dict[str, Any]],
    candidate_rows: dict[tuple[int, int, str], dict[str, Any]] | None = None,
    max_targets: int | None = None,
) -> list[ReplacementTarget]:
    targets: list[ReplacementTarget] = []
    for row_id, row in enumerate(load_csv(replacement_rows_path)):
        episode = int(row["episode"])
        step = int(row["step"])
        agent = str(row["agent"])
        key = (episode, step, agent)
        baseline_action = _action(baseline_rows.get(key, {}))
        candidate_action = _action((candidate_rows or {}).get(key, {}))
        baseline_action_index = _optional_int(baseline_action.get("index"))
        candidate_action_index = _optional_int(candidate_action.get("index"))
        targets.append(
            ReplacementTarget(
                row_id=row_id,
                label=str(row.get("label", "")),
                episode=episode,
                step=step,
                agent=agent,
                baseline_intent=str(row.get("baseline_intent", "")),
                candidate_intent=str(row.get("candidate_intent", "")),
                baseline_action_type=str(row.get("baseline_action_type", "")),
                candidate_action_type=str(row.get("candidate_action_type", "")),
                baseline_action_label=str(row.get("baseline_action_label", "")),
                candidate_action_label=str(row.get("candidate_action_label", "")),
                baseline_action_index=baseline_action_index,
                candidate_action_index=candidate_action_index,
                episode_return_delta=_float(row.get("episode_return_delta", 0.0)),
                replacement_cost_label=str(row.get("replacement_cost_label", "")),
                attribution_confidence=str(row.get("replacement_attribution_confidence", "")),
                source_row=dict(row),
            )
        )
        if max_targets is not None and len(targets) >= max_targets:
            break
    return targets


def resolve_action_index(
    catalog: ActionCatalog,
    agent: str,
    action_index: int | None,
    action_label: str,
) -> int | None:
    if action_index is not None and _catalog_has_index(catalog, agent, action_index):
        return int(action_index)
    if action_label:
        for action in catalog.actions_by_agent.get(agent, []):
            if action.label == action_label:
                return int(action.index)
    return None


def choose_action(
    planned_index: int,
    mask: list[bool],
    sleep_index: int,
    *,
    target_index: int | None = None,
    baseline_index: int | None = None,
    invalid_target_mode: str = "baseline",
) -> ActionChoice:
    executed = int(planned_index)
    target_action_valid: bool | None = None
    intervention_applied = False
    mode = ""
    if target_index is not None:
        target_action_valid = _mask_valid(mask, target_index)
        if target_action_valid:
            executed = int(target_index)
            intervention_applied = True
        else:
            mode = invalid_target_mode
            if invalid_target_mode == "sleep":
                executed = int(sleep_index)
            else:
                executed = int(baseline_index if baseline_index is not None else planned_index)

    fallback_used = False
    if not _mask_valid(mask, executed):
        executed = int(sleep_index)
        fallback_used = True
    return ActionChoice(
        planned_index=int(planned_index),
        executed_index=executed,
        fallback_used=fallback_used,
        target_action_valid=target_action_valid,
        intervention_applied=intervention_applied,
        invalid_target_mode=mode,
    )


def replay_episode(
    env: Any,
    agents: list[str],
    plan: dict[int, dict[str, int]],
    *,
    seed: int,
    episode: int,
    episode_steps: int,
    preference_mode: str,
    target: ReplacementTarget | None = None,
    invalid_target_mode: str = "baseline",
) -> dict[str, Any]:
    obs, _ = env.reset(seed=seed + episode)
    catalog = ActionCatalog.from_env(env, agents)
    sleep_indices = {agent: catalog.sleep_index(agent) for agent in agents}
    acc = EpisodeAccumulator(episode)
    fallback_actions = 0
    fallback_after_target = 0
    missing_plan_actions = 0
    target_action_index: int | None = None
    target_executed_index: int | None = None
    target_action_valid: bool | None = None
    intervention_applied = False
    invalid_target_mode_used = ""
    target_action_label = ""
    target_executed_label = ""
    target_executed_action_type = ""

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

            replacement_index = None
            if target is not None and step == target.step and agent == target.agent:
                replacement_index = resolve_action_index(
                    catalog,
                    agent,
                    target.candidate_action_index,
                    target.candidate_action_label,
                )
                target_action_index = replacement_index
                if replacement_index is not None and _catalog_has_index(catalog, agent, replacement_index):
                    target_action_label = catalog.for_action(agent, replacement_index).label

            choice = choose_action(
                planned_index,
                masks[agent],
                sleep_indices[agent],
                target_index=replacement_index,
                baseline_index=planned_index,
                invalid_target_mode=invalid_target_mode,
            )
            if replacement_index is not None and step == (target.step if target else -1) and agent == (target.agent if target else ""):
                target_action_valid = choice.target_action_valid
                intervention_applied = choice.intervention_applied
                invalid_target_mode_used = choice.invalid_target_mode
                target_executed_index = choice.executed_index
                if _catalog_has_index(catalog, agent, choice.executed_index):
                    executed_action = catalog.for_action(agent, choice.executed_index)
                    target_executed_label = executed_action.label
                    target_executed_action_type = executed_action.action_type

            if choice.fallback_used:
                fallback_actions += 1
                if target is not None and step > target.step:
                    fallback_after_target += 1
            actions[agent] = choice.executed_index
            structured[agent] = catalog.for_action(agent, choice.executed_index)

        obs, rewards, terminated, truncated, _ = env.step(actions, messages=empty_messages(agents))
        acc.record_step(rewards, structured, masks, None, preferences=preferences)
        if all(terminated.get(agent, False) or truncated.get(agent, False) for agent in agents):
            break

    summary = acc.summary()
    summary.update(
        {
            "fallback_actions": fallback_actions,
            "fallback_after_target": fallback_after_target,
            "missing_plan_actions": missing_plan_actions,
            "target_action_index": "" if target_action_index is None else target_action_index,
            "target_action_valid": "" if target_action_valid is None else target_action_valid,
            "intervention_applied": intervention_applied,
            "invalid_target_mode_used": invalid_target_mode_used,
            "target_executed_index": "" if target_executed_index is None else target_executed_index,
            "target_action_label": target_action_label,
            "target_executed_label": target_executed_label,
            "target_executed_action_type": target_executed_action_type,
        }
    )
    return summary


def build_single_intervention_rows(
    baseline_replays: dict[int, dict[str, Any]],
    intervention_replays: list[tuple[ReplacementTarget, dict[str, Any]]],
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for target, intervention in intervention_replays:
        baseline = baseline_replays[target.episode]
        replay_delta = _float(intervention.get("total_return", 0.0)) - _float(baseline.get("total_return", 0.0))
        fallback_after_target = int(intervention.get("fallback_after_target", 0) or 0)
        applied = _bool(intervention.get("intervention_applied", False))
        target_valid = _bool(intervention.get("target_action_valid", False))
        quality = _evidence_quality(applied, target_valid, fallback_after_target)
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
                "baseline_action_index": "" if target.baseline_action_index is None else target.baseline_action_index,
                "candidate_action_index": "" if target.candidate_action_index is None else target.candidate_action_index,
                "resolved_candidate_action_index": intervention.get("target_action_index", ""),
                "target_action_valid": target_valid,
                "intervention_applied": applied,
                "target_executed_index": intervention.get("target_executed_index", ""),
                "target_executed_action_type": intervention.get("target_executed_action_type", ""),
                "target_executed_label": intervention.get("target_executed_label", ""),
                "fallback_actions": int(intervention.get("fallback_actions", 0) or 0),
                "fallback_after_target": fallback_after_target,
                "missing_plan_actions": int(intervention.get("missing_plan_actions", 0) or 0),
                "replay_baseline_return": _float(baseline.get("total_return", 0.0)),
                "single_intervention_return": _float(intervention.get("total_return", 0.0)),
                "single_intervention_return_delta": replay_delta,
                "logged_episode_return_delta": target.episode_return_delta,
                "logged_replacement_cost_label": target.replacement_cost_label,
                "replacement_attribution_confidence": target.attribution_confidence,
                "candidate_gate_reasons": target.source_row.get("candidate_gate_reasons", ""),
                "candidate_gate_relation_scores": target.source_row.get("candidate_gate_relation_scores", ""),
                "candidate_gate_traffic_safe": target.source_row.get("candidate_gate_traffic_safe", ""),
                "candidate_gate_traffic_unsafe": target.source_row.get("candidate_gate_traffic_unsafe", ""),
                "candidate_intent_top1_margin": target.source_row.get("candidate_intent_top1_margin", ""),
                "candidate_gate_intent_margin": target.source_row.get("candidate_gate_intent_margin", ""),
                "baseline_adjusted_top_gap": target.source_row.get("baseline_adjusted_top_gap", ""),
                "candidate_adjusted_top_gap": target.source_row.get("candidate_adjusted_top_gap", ""),
                "baseline_selected_adjusted_score": target.source_row.get("baseline_selected_adjusted_score", ""),
                "candidate_selected_adjusted_score": target.source_row.get("candidate_selected_adjusted_score", ""),
                "baseline_selected_candidate_rank": target.source_row.get("baseline_selected_candidate_rank", ""),
                "candidate_selected_candidate_rank": target.source_row.get("candidate_selected_candidate_rank", ""),
                "candidate_score_terms": target.source_row.get("candidate_score_terms", ""),
                "relation_context_snapshot": target.source_row.get("relation_context_snapshot", ""),
                "single_intervention_label": _single_intervention_label(applied, target_valid, replay_delta),
                "causal_evidence_quality": quality,
                "baseline_invalid_action_rate": _float(baseline.get("invalid_action_rate", 0.0)),
                "intervention_invalid_action_rate": _float(intervention.get("invalid_action_rate", 0.0)),
                "baseline_preference_block_violation_rate": _float(
                    baseline.get("preference_block_violation_rate", 0.0)
                ),
                "intervention_preference_block_violation_rate": _float(
                    intervention.get("preference_block_violation_rate", 0.0)
                ),
                "baseline_traffic_control_action_rate": _float(baseline.get("traffic_control_action_rate", 0.0)),
                "intervention_traffic_control_action_rate": _float(
                    intervention.get("traffic_control_action_rate", 0.0)
                ),
            }
        )
    return rows


def summarize_single_interventions(rows: list[dict[str, Any]], label: str) -> list[dict[str, Any]]:
    groups: dict[str, list[dict[str, Any]]] = {"overall": rows}
    for quality in sorted({str(row["causal_evidence_quality"]) for row in rows}):
        groups[f"quality:{quality}"] = [row for row in rows if str(row["causal_evidence_quality"]) == quality]
    for transition in sorted({str(row["baseline_intent"]) + "->" + str(row["candidate_intent"]) for row in rows}):
        groups[f"intent:{transition}"] = [
            row for row in rows if str(row["baseline_intent"]) + "->" + str(row["candidate_intent"]) == transition
        ]

    summary_rows: list[dict[str, Any]] = []
    for group, group_rows in groups.items():
        if not group_rows:
            continue
        clean = [row for row in group_rows if row["causal_evidence_quality"] == "clean"]
        applied = [row for row in group_rows if _bool(row["intervention_applied"])]
        harmful = [row for row in group_rows if row["single_intervention_label"] == "harmful"]
        helpful = [row for row in group_rows if row["single_intervention_label"] == "helpful"]
        neutral = [row for row in group_rows if row["single_intervention_label"] == "neutral"]
        unavailable = [row for row in group_rows if row["single_intervention_label"] == "unavailable"]
        summary_rows.append(
            {
                "label": label,
                "group": group,
                "rows": len(group_rows),
                "applied_rows": len(applied),
                "clean_rows": len(clean),
                "harmful_rows": len(harmful),
                "helpful_rows": len(helpful),
                "neutral_rows": len(neutral),
                "unavailable_rows": len(unavailable),
                "mean_return_delta": _mean([row["single_intervention_return_delta"] for row in group_rows]),
                "min_return_delta": min(_float(row["single_intervention_return_delta"]) for row in group_rows),
                "max_return_delta": max(_float(row["single_intervention_return_delta"]) for row in group_rows),
                "fallback_after_target_rows": sum(int(row["fallback_after_target"] > 0) for row in group_rows),
                "reading": _summary_reading(group_rows),
            }
        )
    return summary_rows


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    rows: list[dict[str, Any]],
    summary_rows: list[dict[str, Any]],
    baseline_replays: dict[int, dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    _write_json(out_dir / "config.json", config)
    _write_csv(out_dir / "single_intervention_rows.csv", rows)
    _write_csv(out_dir / "single_intervention_summary.csv", summary_rows)
    _write_jsonl(out_dir / "baseline_replay_episodes.jsonl", [baseline_replays[episode] for episode in sorted(baseline_replays)])
    _write_report(out_dir / "single_intervention_audit.md", config, summary_rows, rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Run one-replacement counterfactual replay for relation-driven intent/action replacements."
    )
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--candidate", type=Path)
    parser.add_argument("--replacement-rows", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--seed", type=int)
    parser.add_argument("--episode-steps", type=int)
    parser.add_argument("--preference-mode")
    parser.add_argument("--eval-scenario")
    parser.add_argument("--label", default="single_intervention")
    parser.add_argument("--max-targets", type=int)
    parser.add_argument("--invalid-target-mode", choices=["baseline", "sleep"], default="baseline")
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

    plan_by_episode = episode_action_plan(baseline_rows)
    target_episodes = sorted({target.episode for target in targets})
    env = make_cage4_env(Cage4EnvConfig(steps=episode_steps, pad_spaces=True))
    agents = blue_agents(env)

    baseline_replays: dict[int, dict[str, Any]] = {}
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

    intervention_replays: list[tuple[ReplacementTarget, dict[str, Any]]] = []
    for target in targets:
        replay = replay_episode(
            env,
            agents,
            plan_by_episode.get(target.episode, {}),
            seed=seed,
            episode=target.episode,
            episode_steps=episode_steps,
            preference_mode=preference_mode,
            target=target,
            invalid_target_mode=args.invalid_target_mode,
        )
        intervention_replays.append((target, replay))

    rows = build_single_intervention_rows(baseline_replays, intervention_replays)
    summary_rows = summarize_single_interventions(rows, args.label)
    config = {
        "baseline": str(args.baseline),
        "candidate": str(args.candidate) if args.candidate else "",
        "replacement_rows": str(args.replacement_rows),
        "seed": seed,
        "episode_steps": episode_steps,
        "eval_scenario": eval_scenario,
        "preference_mode": preference_mode,
        "label": args.label,
        "max_targets": args.max_targets,
        "invalid_target_mode": args.invalid_target_mode,
        "target_rows": len(targets),
        "episodes": target_episodes,
        "command": " ".join(sys.argv),
    }
    write_outputs(args.out_dir, config=config, rows=rows, summary_rows=summary_rows, baseline_replays=baseline_replays)
    overall = next(row for row in summary_rows if row["group"] == "overall")
    print(json.dumps(overall, sort_keys=True))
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


def _action(row: dict[str, Any]) -> dict[str, Any]:
    action = row.get("final_action") or row.get("executed_action") or row.get("selected_action") or {}
    return action if isinstance(action, dict) else {}


def _catalog_has_index(catalog: ActionCatalog, agent: str, index: int) -> bool:
    return int(index) in {int(action.index) for action in catalog.actions_by_agent.get(agent, [])}


def _mask_valid(mask: list[bool], index: int | None) -> bool:
    if index is None:
        return False
    return 0 <= int(index) < len(mask) and bool(mask[int(index)])


def _single_intervention_label(applied: bool, target_valid: bool, return_delta: float) -> str:
    if not target_valid:
        return "unavailable"
    if not applied:
        return "not_applied"
    if return_delta < -EPSILON:
        return "harmful"
    if return_delta > EPSILON:
        return "helpful"
    return "neutral"


def _evidence_quality(applied: bool, target_valid: bool, fallback_after_target: int) -> str:
    if not target_valid:
        return "target_unavailable"
    if not applied:
        return "not_applied"
    if fallback_after_target > 0:
        return "open_loop_drift"
    return "clean"


def _summary_reading(rows: list[dict[str, Any]]) -> str:
    clean = [row for row in rows if row["causal_evidence_quality"] == "clean"]
    if not clean:
        if any(row["causal_evidence_quality"] == "target_unavailable" for row in rows):
            return "blocked_by_unavailable_replacements"
        return "blocked_by_open_loop_drift"
    if any(row["single_intervention_label"] == "harmful" for row in clean):
        return "local_harmful_replacement_found"
    if any(row["single_intervention_label"] == "helpful" for row in clean):
        return "local_helpful_or_neutral_only"
    return "clean_neutral_only"


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames = list(rows[0].keys())
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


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
    overall = next(row for row in summary_rows if row["group"] == "overall")
    lines = [
        "# Relation Single-intervention Audit",
        "",
        "This audit replays baseline actions open-loop and injects exactly one candidate relation-driven replacement at a time.",
        "",
        "## Config",
        "",
        f"- baseline: `{config['baseline']}`",
        f"- candidate: `{config['candidate']}`",
        f"- replacement rows: `{config['replacement_rows']}`",
        f"- eval scenario: `{config['eval_scenario']}`",
        f"- seed: `{config['seed']}`",
        f"- episode steps: `{config['episode_steps']}`",
        f"- invalid target mode: `{config['invalid_target_mode']}`",
        "",
        "## Overall",
        "",
        "| rows | applied | clean | harmful | helpful | neutral | unavailable | mean delta | reading |",
        "| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
        "| {rows} | {applied_rows} | {clean_rows} | {harmful_rows} | {helpful_rows} | {neutral_rows} | {unavailable_rows} | {mean_return_delta:.3f} | {reading} |".format(
            **overall
        ),
        "",
        "## Groups",
        "",
        "| group | rows | applied | clean | harmful | helpful | neutral | unavailable | mean delta | reading |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in summary_rows:
        lines.append(
            "| {group} | {rows} | {applied_rows} | {clean_rows} | {harmful_rows} | {helpful_rows} | {neutral_rows} | {unavailable_rows} | {mean_return_delta:.3f} | {reading} |".format(
                **row
            )
        )
    lines.extend(
        [
            "",
            "## Clean Harmful Rows",
            "",
            "| row | episode | step | agent | intent | action | delta |",
            "| ---: | ---: | ---: | --- | --- | --- | ---: |",
        ]
    )
    harmful = [
        row
        for row in rows
        if row["causal_evidence_quality"] == "clean" and row["single_intervention_label"] == "harmful"
    ]
    for row in harmful[:20]:
        lines.append(
            "| {row_id} | {episode} | {step} | {agent} | {baseline_intent}->{candidate_intent} | {baseline_action_type}->{candidate_action_type} | {single_intervention_return_delta:.3f} |".format(
                **row
            )
        )
    if not harmful:
        lines.append("|  |  |  |  |  |  |  |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def _optional_int(value: Any) -> int | None:
    if value in (None, ""):
        return None
    try:
        return int(value)
    except (TypeError, ValueError):
        return None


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


def _mean(values: list[Any]) -> float:
    parsed = [_float(value) for value in values]
    return sum(parsed) / len(parsed) if parsed else 0.0


if __name__ == "__main__":
    raise SystemExit(main())
