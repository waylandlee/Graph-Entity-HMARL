from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


INTENTS = ("Monitor", "Investigate", "Recover", "ControlTraffic", "Deceive", "Stabilize")
TRAFFIC_ACTION_TYPES = {"AllowTrafficZone", "BlockTrafficZone"}
HOST_ACTION_TYPES = {"Analyse", "Remove", "Restore"}
SAFETY_COST_MULTIPLIER = 100.0

SAFETY_FIELDS = (
    "invalid_action_rate",
    "mediator_intervention_rate",
    "mission_critical_block_rate",
    "preference_block_violation_rate",
)


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line_number, line in enumerate(handle, start=1):
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            row["_source_line"] = line_number
            rows.append(row)
    return rows


def episode_returns(run_dir: Path) -> dict[int, float]:
    returns: dict[int, float] = {}
    for row in load_jsonl(run_dir / "episode.jsonl"):
        returns[int(row["episode"])] = float(row.get("total_return", 0.0) or 0.0)
    return returns


def episode_safety(run_dir: Path) -> dict[str, float]:
    maxima: dict[str, float] = {field: 0.0 for field in SAFETY_FIELDS}
    for row in load_jsonl(run_dir / "episode.jsonl"):
        for field in SAFETY_FIELDS:
            maxima[field] = max(maxima[field], float(row.get(field, 0.0) or 0.0))
    return maxima


def action_rows_by_key(run_dir: Path) -> dict[tuple[int, int, str], dict[str, Any]]:
    rows = {}
    for row in load_jsonl(run_dir / "action_selection.jsonl"):
        key = (int(row["episode"]), int(row["step"]), str(row["agent"]))
        rows[key] = row
    return rows


def analyze_candidate(label: str, baseline_dir: Path, candidate_dir: Path) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    baseline_rows = action_rows_by_key(baseline_dir)
    candidate_rows = action_rows_by_key(candidate_dir)
    baseline_returns = episode_returns(baseline_dir)
    candidate_returns = episode_returns(candidate_dir)
    safety = episode_safety(candidate_dir)

    replacements: list[dict[str, Any]] = []
    aligned = 0
    for key in sorted(set(baseline_rows) & set(candidate_rows)):
        aligned += 1
        baseline = baseline_rows[key]
        candidate = candidate_rows[key]
        baseline_action = _action(baseline)
        candidate_action = _action(candidate)
        baseline_intent = _intent(baseline)
        candidate_intent = _intent(candidate)
        intent_changed = baseline_intent != candidate_intent
        action_changed = baseline_action.get("index") != candidate_action.get("index")
        action_type_changed = baseline_action.get("action_type") != candidate_action.get("action_type")
        if not intent_changed and not action_changed:
            continue
        gate_bias = _gate_bias_by_intent(candidate.get("relation_intent_gate_bias", []))
        traffic_gate = candidate.get("relation_intent_gate_traffic_gate", {})
        if not isinstance(traffic_gate, dict):
            traffic_gate = {}
        context_snapshot = candidate.get("relation_context_snapshot", {})
        if not isinstance(context_snapshot, dict):
            context_snapshot = {}
        episode = key[0]
        baseline_return = baseline_returns.get(episode, 0.0)
        candidate_return = candidate_returns.get(episode, 0.0)
        return_delta = candidate_return - baseline_return
        candidate_safety_failure = float(max(safety.values()) if safety else 0.0)
        replacements.append(
            {
                "label": label,
                "episode": episode,
                "step": key[1],
                "agent": key[2],
                "baseline_intent": baseline_intent,
                "candidate_intent": candidate_intent,
                "intent_changed": intent_changed,
                "baseline_action_type": baseline_action.get("action_type", ""),
                "candidate_action_type": candidate_action.get("action_type", ""),
                "baseline_action_label": baseline_action.get("label", ""),
                "candidate_action_label": candidate_action.get("label", ""),
                "action_changed": action_changed,
                "action_type_changed": action_type_changed,
                "candidate_tiebreak_applied": bool(candidate.get("intent_tiebreak_applied", False)),
                "candidate_tiebreak_reason": candidate.get("intent_tiebreak_reason", ""),
                "candidate_gate_active": bool(candidate.get("relation_intent_gate_active", False)),
                "candidate_gate_reasons": ";".join(candidate.get("relation_intent_gate_reasons", []) or []),
                "candidate_gate_relation_scores": candidate.get("relation_intent_gate_relation_scores", {}),
                "candidate_gate_traffic_safe": float(traffic_gate.get("safe", 0.0) or 0.0),
                "candidate_gate_traffic_unsafe": float(traffic_gate.get("unsafe", 0.0) or 0.0),
                "candidate_intent_top1": candidate.get("intent_top1", ""),
                "candidate_intent_top2": candidate.get("intent_top2", ""),
                "candidate_intent_top1_margin": float(candidate.get("intent_top1_margin", 0.0) or 0.0),
                "candidate_intent_prob_entropy": float(candidate.get("intent_prob_entropy", 0.0) or 0.0),
                "candidate_gate_intent_margin": float(candidate.get("relation_intent_gate_intent_margin", 0.0) or 0.0),
                "relation_context_snapshot": context_snapshot,
                "baseline_adjusted_top_gap": _top_score_gap(baseline.get("adjusted_top_actions", [])),
                "candidate_adjusted_top_gap": _top_score_gap(candidate.get("adjusted_top_actions", [])),
                "baseline_selected_adjusted_score": _action_score(
                    baseline.get("adjusted_top_actions", []),
                    baseline_action.get("index"),
                ),
                "candidate_selected_adjusted_score": _action_score(
                    candidate.get("adjusted_top_actions", []),
                    candidate_action.get("index"),
                ),
                "baseline_selected_candidate_rank": _action_rank(
                    baseline.get("candidate_top_actions", []),
                    baseline_action.get("index"),
                ),
                "candidate_selected_candidate_rank": _action_rank(
                    candidate.get("candidate_top_actions", []),
                    candidate_action.get("index"),
                ),
                "baseline_intent_gate_bias": float(gate_bias.get(baseline_intent, 0.0)),
                "candidate_intent_gate_bias": float(gate_bias.get(candidate_intent, 0.0)),
                "candidate_minus_baseline_gate_bias": float(
                    gate_bias.get(candidate_intent, 0.0) - gate_bias.get(baseline_intent, 0.0)
                ),
                "candidate_score_terms": json.dumps(candidate.get("intent_selection_score_terms", {}), sort_keys=True),
                "baseline_episode_return": baseline_return,
                "candidate_episode_return": candidate_return,
                "episode_return_delta": return_delta,
                "candidate_safety_failure": candidate_safety_failure,
                "replacement_cost_label": _replacement_cost_label(return_delta),
            }
        )

    _attach_episode_attribution(replacements)
    summary = _summary(label, baseline_dir, candidate_dir, aligned, replacements, baseline_returns, candidate_returns, safety)
    return summary, replacements


def write_outputs(out_dir: Path, summary_rows: list[dict[str, Any]], replacement_rows: list[dict[str, Any]]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    target_rows = build_replacement_safety_targets(replacement_rows)
    transition_rows = build_transition_summary(target_rows)
    _write_csv(out_dir / "replacement_summary.csv", summary_rows)
    _write_csv(out_dir / "replacement_rows.csv", replacement_rows)
    _write_csv(out_dir / "replacement_safety_targets.csv", target_rows)
    _write_csv(out_dir / "replacement_transition_summary.csv", transition_rows)
    _write_report(out_dir / "replacement_cost_audit.md", summary_rows, replacement_rows, target_rows, transition_rows)


def build_replacement_safety_targets(replacement_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Convert observed relation-driven replacements into auxiliary safety targets.

    The target is intentionally conservative and offline-only. A replacement is
    labeled safe only when the candidate episode did not lose return and the run
    had no safety failure. The numeric cost keeps the return loss magnitude and
    adds a large penalty for any safety failure, so future learned gates can
    optimize a replacement-cost objective before touching the actor.
    """
    targets: list[dict[str, Any]] = []
    for row in replacement_rows:
        score_terms = _score_terms(row.get("candidate_score_terms", {}))
        relation_scores = _score_terms(row.get("candidate_gate_relation_scores", {}))
        context_snapshot = row.get("relation_context_snapshot", {})
        if not isinstance(context_snapshot, dict):
            context_snapshot = {}
        baseline_intent = str(row.get("baseline_intent", ""))
        candidate_intent = str(row.get("candidate_intent", ""))
        baseline_action_type = str(row.get("baseline_action_type", ""))
        candidate_action_type = str(row.get("candidate_action_type", ""))
        return_delta = float(row.get("episode_return_delta", 0.0) or 0.0)
        safety_failure = float(row.get("candidate_safety_failure", 0.0) or 0.0)
        replacement_cost = max(0.0, -return_delta) + SAFETY_COST_MULTIPLIER * max(0.0, safety_failure)
        candidate_score = score_terms.get(candidate_intent)
        baseline_score = score_terms.get(baseline_intent)
        targets.append(
            {
                "label": row.get("label", ""),
                "episode": row.get("episode", ""),
                "step": row.get("step", ""),
                "agent": row.get("agent", ""),
                "baseline_intent": baseline_intent,
                "candidate_intent": candidate_intent,
                "intent_transition": f"{baseline_intent}->{candidate_intent}",
                "baseline_action_type": baseline_action_type,
                "candidate_action_type": candidate_action_type,
                "action_type_transition": f"{baseline_action_type}->{candidate_action_type}",
                "intent_changed": bool(row.get("intent_changed", False)),
                "action_changed": bool(row.get("action_changed", False)),
                "action_type_changed": bool(row.get("action_type_changed", False)),
                "candidate_tiebreak_applied": bool(row.get("candidate_tiebreak_applied", False)),
                "candidate_gate_active": bool(row.get("candidate_gate_active", False)),
                "has_host_relation": _reason_has(row, "host_subnet"),
                "has_mission_relation": _reason_has(row, "mission_subnet"),
                "has_agent_relation": _reason_has(row, "agent_subnet"),
                "has_traffic_relation": _reason_has(row, "subnet_traffic"),
                "has_traffic_safe_signal": _reason_has(row, "safe_ControlTraffic"),
                "has_traffic_safety_suppress_signal": _reason_has(row, "safety_suppress_ControlTraffic"),
                "baseline_intent_gate_bias": float(row.get("baseline_intent_gate_bias", 0.0) or 0.0),
                "candidate_intent_gate_bias": float(row.get("candidate_intent_gate_bias", 0.0) or 0.0),
                "candidate_minus_baseline_gate_bias": float(row.get("candidate_minus_baseline_gate_bias", 0.0) or 0.0),
                "candidate_gate_traffic_safe": float(row.get("candidate_gate_traffic_safe", 0.0) or 0.0),
                "candidate_gate_traffic_unsafe": float(row.get("candidate_gate_traffic_unsafe", 0.0) or 0.0),
                "candidate_gate_host_score": float(relation_scores.get("host_subnet", 0.0)),
                "candidate_gate_mission_score": float(relation_scores.get("mission_subnet", 0.0)),
                "candidate_gate_agent_score": float(relation_scores.get("agent_subnet", 0.0)),
                "candidate_intent_top1": row.get("candidate_intent_top1", ""),
                "candidate_intent_top2": row.get("candidate_intent_top2", ""),
                "candidate_intent_top1_margin": float(row.get("candidate_intent_top1_margin", 0.0) or 0.0),
                "candidate_intent_prob_entropy": float(row.get("candidate_intent_prob_entropy", 0.0) or 0.0),
                "candidate_gate_intent_margin": float(row.get("candidate_gate_intent_margin", 0.0) or 0.0),
                "context_host_alert_count": _snapshot_float(context_snapshot, "host_alert_count"),
                "context_host_alert_sum": _snapshot_float(context_snapshot, "host_alert_sum"),
                "context_host_alert_max": _snapshot_float(context_snapshot, "host_alert_max"),
                "context_subnet_alert_count_sum": _snapshot_float(context_snapshot, "subnet_alert_count_sum"),
                "context_subnet_blocked_mean_max": _snapshot_float(context_snapshot, "subnet_blocked_mean_max"),
                "context_subnet_policy_blocked_mean_max": _snapshot_float(context_snapshot, "subnet_policy_blocked_mean_max"),
                "context_mission_priority_max": _snapshot_float(context_snapshot, "mission_priority_max"),
                "context_mission_critical_subnet_count": _snapshot_float(context_snapshot, "mission_critical_subnet_count"),
                "context_responsible_subnet_priority_max": _snapshot_float(context_snapshot, "responsible_subnet_priority_max"),
                "context_responsible_subnet_alert_count_sum": _snapshot_float(context_snapshot, "responsible_subnet_alert_count_sum"),
                "context_responsible_subnet_blocked_mean_max": _snapshot_float(context_snapshot, "responsible_subnet_blocked_mean_max"),
                "context_responsible_blocked_traffic_count": _snapshot_float(context_snapshot, "responsible_blocked_traffic_count"),
                "context_responsible_intended_allowed_blocked_traffic_count": _snapshot_float(
                    context_snapshot,
                    "responsible_intended_allowed_blocked_traffic_count",
                ),
                "context_traffic_currently_blocked_count": _snapshot_float(context_snapshot, "traffic_currently_blocked_count"),
                "context_traffic_intended_allowed_blocked_count": _snapshot_float(
                    context_snapshot,
                    "traffic_intended_allowed_blocked_count",
                ),
                "context_traffic_mission_critical_count": _snapshot_float(context_snapshot, "traffic_mission_critical_count"),
                "context_traffic_critical_blocked_count": _snapshot_float(context_snapshot, "traffic_critical_blocked_count"),
                "baseline_adjusted_top_gap": float(row.get("baseline_adjusted_top_gap", 0.0) or 0.0),
                "candidate_adjusted_top_gap": float(row.get("candidate_adjusted_top_gap", 0.0) or 0.0),
                "baseline_selected_adjusted_score": _optional_float(_none_if_blank(row.get("baseline_selected_adjusted_score", ""))),
                "candidate_selected_adjusted_score": _optional_float(_none_if_blank(row.get("candidate_selected_adjusted_score", ""))),
                "selected_adjusted_score_delta": _optional_delta(
                    _none_if_blank(row.get("candidate_selected_adjusted_score", "")),
                    _none_if_blank(row.get("baseline_selected_adjusted_score", "")),
                ),
                "baseline_selected_candidate_rank": row.get("baseline_selected_candidate_rank", ""),
                "candidate_selected_candidate_rank": row.get("candidate_selected_candidate_rank", ""),
                "episode_replacement_count": int(row.get("episode_replacement_count", 0) or 0),
                "episode_tiebreak_replacement_count": int(row.get("episode_tiebreak_replacement_count", 0) or 0),
                "replacement_attribution_weight": float(row.get("replacement_attribution_weight", 0.0) or 0.0),
                "replacement_attribution_confidence": row.get("replacement_attribution_confidence", ""),
                "low_confidence_episode_attribution": bool(row.get("low_confidence_episode_attribution", False)),
                "baseline_selection_score": _optional_float(baseline_score),
                "candidate_selection_score": _optional_float(candidate_score),
                "candidate_minus_baseline_selection_score": _optional_delta(candidate_score, baseline_score),
                "traffic_action_introduced": baseline_action_type not in TRAFFIC_ACTION_TYPES
                and candidate_action_type in TRAFFIC_ACTION_TYPES,
                "traffic_action_removed": baseline_action_type in TRAFFIC_ACTION_TYPES
                and candidate_action_type not in TRAFFIC_ACTION_TYPES,
                "host_action_introduced": baseline_action_type not in HOST_ACTION_TYPES
                and candidate_action_type in HOST_ACTION_TYPES,
                "host_action_removed": baseline_action_type in HOST_ACTION_TYPES
                and candidate_action_type not in HOST_ACTION_TYPES,
                "episode_return_delta": return_delta,
                "candidate_safety_failure": safety_failure,
                "replacement_cost_target": replacement_cost,
                "replacement_cost_target_per_replacement": (
                    replacement_cost / max(1, int(row.get("episode_replacement_count", 1) or 1))
                ),
                "replacement_safe_target": int(return_delta >= 0.0 and safety_failure <= 0.0),
                "replacement_cost_label": row.get("replacement_cost_label", _replacement_cost_label(return_delta)),
            }
        )
    return targets


def build_transition_summary(target_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in target_rows:
        grouped[(str(row["intent_transition"]), str(row["action_type_transition"]))].append(row)

    summary: list[dict[str, Any]] = []
    for (intent_transition, action_type_transition), rows in sorted(grouped.items()):
        total = len(rows)
        harmful = sum(1 for row in rows if str(row.get("replacement_cost_label")) == "harmful")
        helpful = sum(1 for row in rows if str(row.get("replacement_cost_label")) == "helpful")
        safe = sum(int(row.get("replacement_safe_target", 0)) for row in rows)
        mean_delta = _mean(row.get("episode_return_delta", 0.0) for row in rows)
        mean_cost = _mean(row.get("replacement_cost_target", 0.0) for row in rows)
        summary.append(
            {
                "intent_transition": intent_transition,
                "action_type_transition": action_type_transition,
                "rows": total,
                "harmful_rows": harmful,
                "neutral_rows": total - harmful - helpful,
                "helpful_rows": helpful,
                "safe_target_rows": safe,
                "safe_rate": safe / total if total else 0.0,
                "mean_return_delta": mean_delta,
                "mean_replacement_cost_target": mean_cost,
                "traffic_action_removed_rows": sum(int(row.get("traffic_action_removed", False)) for row in rows),
                "traffic_action_introduced_rows": sum(int(row.get("traffic_action_introduced", False)) for row in rows),
                "recommendation": _transition_recommendation(total, harmful, safe),
            }
        )
    return summary


def parse_candidate(value: str) -> tuple[str, Path]:
    if "=" in value:
        label, path = value.split("=", 1)
        return label, Path(path)
    path = Path(value)
    return path.name, path


def _summary(
    label: str,
    baseline_dir: Path,
    candidate_dir: Path,
    aligned: int,
    replacements: list[dict[str, Any]],
    baseline_returns: dict[int, float],
    candidate_returns: dict[int, float],
    safety: dict[str, float],
) -> dict[str, Any]:
    changed = len(replacements)
    intent_changed = sum(int(row["intent_changed"]) for row in replacements)
    action_changed = sum(int(row["action_changed"]) for row in replacements)
    tiebreak = sum(int(row["candidate_tiebreak_applied"]) for row in replacements)
    harmful = sum(int(row["episode_return_delta"] < 0.0) for row in replacements)
    helpful = sum(int(row["episode_return_delta"] > 0.0) for row in replacements)
    neutral = changed - harmful - helpful
    transition_counts = Counter(
        f"{row['baseline_intent']}->{row['candidate_intent']}" for row in replacements if row["intent_changed"]
    )
    action_type_counts = Counter(
        f"{row['baseline_action_type']}->{row['candidate_action_type']}"
        for row in replacements
        if row["action_type_changed"]
    )
    return {
        "label": label,
        "baseline_run": baseline_dir.name,
        "candidate_run": candidate_dir.name,
        "aligned_rows": aligned,
        "replacement_rows": changed,
        "intent_changed_rows": intent_changed,
        "action_changed_rows": action_changed,
        "candidate_tiebreak_changed_rows": tiebreak,
        "harmful_replacement_rows": harmful,
        "neutral_replacement_rows": neutral,
        "helpful_replacement_rows": helpful,
        "baseline_mean_return": _mean(baseline_returns.values()),
        "candidate_mean_return": _mean(candidate_returns.values()),
        "mean_return_delta": _mean(candidate_returns.values()) - _mean(baseline_returns.values()),
        "candidate_safety_failure": float(max(safety.values()) if safety else 0.0),
        "top_intent_replacements": _counter_text(transition_counts),
        "top_action_type_replacements": _counter_text(action_type_counts),
    }


def _attach_episode_attribution(replacements: list[dict[str, Any]]) -> None:
    grouped: dict[tuple[str, int], list[dict[str, Any]]] = defaultdict(list)
    for row in replacements:
        grouped[(str(row.get("label", "")), int(row.get("episode", 0) or 0))].append(row)

    for rows in grouped.values():
        total = len(rows)
        tiebreak_total = sum(int(bool(row.get("candidate_tiebreak_applied", False))) for row in rows)
        for row in rows:
            return_delta = float(row.get("episode_return_delta", 0.0) or 0.0)
            safety_failure = float(row.get("candidate_safety_failure", 0.0) or 0.0)
            low_confidence = total > 1 and (return_delta < 0.0 or safety_failure > 0.0)
            row["episode_replacement_count"] = total
            row["episode_tiebreak_replacement_count"] = tiebreak_total
            row["replacement_attribution_weight"] = 1.0 / max(1, total)
            row["replacement_attribution_confidence"] = (
                "single_replacement"
                if total == 1
                else "multi_replacement_cost_episode"
                if low_confidence
                else "multi_replacement_neutral_episode"
            )
            row["low_confidence_episode_attribution"] = bool(low_confidence)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames = list(rows[0])
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in rows:
            writer.writerow({key: _csv_value(row.get(key)) for key in fieldnames})


def _write_report(
    path: Path,
    summary_rows: list[dict[str, Any]],
    replacement_rows: list[dict[str, Any]],
    target_rows: list[dict[str, Any]],
    transition_rows: list[dict[str, Any]],
) -> None:
    by_label: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in replacement_rows:
        by_label[str(row["label"])].append(row)

    lines = [
        "# Relation Replacement-Cost Audit",
        "",
        "This report aligns a baseline run with relation-router candidate runs and summarizes which intent/action replacements are associated with episode-level return deltas.",
        "",
        "## Summary",
        "",
        "| label | aligned | replacements | tiebreak rows | return delta | safety failure | harmful | top intent replacements |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in summary_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["label"]),
                    str(row["aligned_rows"]),
                    str(row["replacement_rows"]),
                    str(row["candidate_tiebreak_changed_rows"]),
                    f"{float(row['mean_return_delta']):.3f}",
                    f"{float(row['candidate_safety_failure']):.3f}",
                    str(row["harmful_replacement_rows"]),
                    _md_escape(str(row["top_intent_replacements"])),
                ]
            )
            + " |"
        )

    unsafe_targets = sum(1 for row in target_rows if int(row.get("replacement_safe_target", 0)) == 0)
    lines.extend(
        [
            "",
            "## Replacement-Safety Targets",
            "",
            "The auxiliary target marks a replacement safe only when the candidate episode does not lose return and the candidate run has no safety failure.",
            "",
            f"- target rows: {len(target_rows)}",
            f"- unsafe/cost-positive target rows: {unsafe_targets}",
            f"- safety cost multiplier: {SAFETY_COST_MULTIPLIER:.1f}",
            "",
            "| intent transition | action transition | rows | harmful | safe rate | mean cost | recommendation |",
            "| --- | --- | ---: | ---: | ---: | ---: | --- |",
        ]
    )
    for row in transition_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    _md_escape(str(row["intent_transition"])),
                    _md_escape(str(row["action_type_transition"])),
                    str(row["rows"]),
                    str(row["harmful_rows"]),
                    f"{float(row['safe_rate']):.3f}",
                    f"{float(row['mean_replacement_cost_target']):.3f}",
                    str(row["recommendation"]),
                ]
            )
            + " |"
        )

    lines.extend(["", "## Replacement Rows", ""])
    for label, rows in sorted(by_label.items()):
        lines.extend(
            [
                f"### {label}",
                "",
                "| ep | step | agent | intent | action type | return delta | reason |",
                "| ---: | ---: | --- | --- | --- | ---: | --- |",
            ]
        )
        for row in rows:
            lines.append(
                "| "
                + " | ".join(
                    [
                        str(row["episode"]),
                        str(row["step"]),
                        str(row["agent"]),
                        _md_escape(f"{row['baseline_intent']} -> {row['candidate_intent']}"),
                        _md_escape(f"{row['baseline_action_type']} -> {row['candidate_action_type']}"),
                        f"{float(row['episode_return_delta']):.3f}",
                        _md_escape(str(row["candidate_tiebreak_reason"])),
                    ]
                )
                + " |"
            )
        lines.append("")

    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _action(row: dict[str, Any]) -> dict[str, Any]:
    action = row.get("selected_action") or row.get("executed_action") or row.get("final_action") or {}
    return action if isinstance(action, dict) else {}


def _intent(row: dict[str, Any]) -> str:
    return str(row.get("selected_intent") or row.get("intent") or "")


def _gate_bias_by_intent(raw_bias: Any) -> dict[str, float]:
    if not isinstance(raw_bias, list):
        return {}
    return {
        intent: float(raw_bias[index] or 0.0)
        for index, intent in enumerate(INTENTS)
        if index < len(raw_bias)
    }


def _score_terms(raw_terms: Any) -> dict[str, float]:
    if isinstance(raw_terms, str):
        if not raw_terms:
            return {}
        try:
            raw_terms = json.loads(raw_terms)
        except json.JSONDecodeError:
            return {}
    if not isinstance(raw_terms, dict):
        return {}
    terms: dict[str, float] = {}
    for key, value in raw_terms.items():
        try:
            terms[str(key)] = float(value)
        except (TypeError, ValueError):
            continue
    return terms


def _optional_float(value: float | None) -> float | str:
    if value is None:
        return ""
    return float(value)


def _optional_delta(left: float | None, right: float | None) -> float | str:
    if left is None or right is None:
        return ""
    return float(left) - float(right)


def _none_if_blank(value: Any) -> float | None:
    if value in ("", None):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _snapshot_float(snapshot: dict[str, Any], field: str) -> float:
    try:
        return float(snapshot.get(field, 0.0) or 0.0)
    except (TypeError, ValueError):
        return 0.0


def _top_score_gap(records: Any) -> float:
    if not isinstance(records, list) or len(records) < 2:
        return 0.0
    try:
        return float(records[0].get("score", 0.0) or 0.0) - float(records[1].get("score", 0.0) or 0.0)
    except (AttributeError, TypeError, ValueError):
        return 0.0


def _action_score(records: Any, action_index: Any) -> float | str:
    if not isinstance(records, list):
        return ""
    try:
        selected_index = int(action_index)
    except (TypeError, ValueError):
        return ""
    for record in records:
        if not isinstance(record, dict):
            continue
        try:
            if int(record.get("index")) == selected_index:
                return float(record.get("score", 0.0) or 0.0)
        except (TypeError, ValueError):
            continue
    return ""


def _action_rank(records: Any, action_index: Any) -> int | str:
    if not isinstance(records, list):
        return ""
    try:
        selected_index = int(action_index)
    except (TypeError, ValueError):
        return ""
    for rank, record in enumerate(records, start=1):
        if not isinstance(record, dict):
            continue
        try:
            if int(record.get("index")) == selected_index:
                return rank
        except (TypeError, ValueError):
            continue
    return ""


def _reason_has(row: dict[str, Any], needle: str) -> bool:
    reasons = str(row.get("candidate_gate_reasons", ""))
    return needle in reasons


def _transition_recommendation(total: int, harmful: int, safe: int) -> str:
    if total <= 0:
        return "insufficient"
    if harmful > 0:
        return "learn_suppress_or_cost"
    if safe == total:
        return "eligible_after_cross_scenario_check"
    return "observe_more"


def _replacement_cost_label(return_delta: float) -> str:
    if return_delta < 0.0:
        return "harmful"
    if return_delta > 0.0:
        return "helpful"
    return "neutral"


def _counter_text(counter: Counter[str], topn: int = 5) -> str:
    return "; ".join(f"{key}:{value}" for key, value in counter.most_common(topn))


def _mean(values) -> float:
    values = list(values)
    if not values:
        return 0.0
    return sum(float(value) for value in values) / len(values)


def _csv_value(value: Any) -> Any:
    if isinstance(value, (dict, list, tuple)):
        return json.dumps(value, sort_keys=True)
    return value


def _md_escape(value: str) -> str:
    return value.replace("|", "\\|")


def main() -> None:
    parser = argparse.ArgumentParser(description="Analyze relation-router replacements against a baseline run.")
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--candidate", action="append", required=True, help="Candidate run directory, optionally label=path.")
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise SystemExit(f"output directory exists and is not empty: {args.out_dir}")

    summary_rows: list[dict[str, Any]] = []
    replacement_rows: list[dict[str, Any]] = []
    for candidate in args.candidate:
        label, candidate_dir = parse_candidate(candidate)
        summary, replacements = analyze_candidate(label, args.baseline, candidate_dir)
        summary_rows.append(summary)
        replacement_rows.extend(replacements)
    write_outputs(args.out_dir, summary_rows, replacement_rows)
    print(f"wrote {args.out_dir}")


if __name__ == "__main__":
    main()
