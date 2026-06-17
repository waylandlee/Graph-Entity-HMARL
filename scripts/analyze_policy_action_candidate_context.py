from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from statistics import mean
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.analyze_target_outcome_features import (  # noqa: E402
    normalize_action_label,
    rank_bucket,
    score_delta_bucket,
    step_bucket,
    target_metadata,
)


RowKey = tuple[int, int, str]

SUMMARY_GROUPS: dict[str, tuple[str, ...]] = {
    "overall": (),
    "transition": ("transition",),
    "action_type_transition": ("action_type_transition",),
    "candidate_action_type": ("candidate_action_type",),
    "candidate_target_role": ("candidate_target_role",),
    "candidate_target_subnet": ("candidate_target_subnet",),
    "step_bucket": ("step_bucket",),
    "agent_action_step": ("agent", "action_type_transition", "step_bucket"),
    "agent_action_subnet": ("agent", "candidate_action_type", "candidate_target_subnet"),
    "intent_transition": ("intent_transition",),
    "intent_context": (
        "intent_transition",
        "intent_margin_bucket",
        "intent_tiebreak_reason",
    ),
    "candidate_score_context": (
        "candidate_action_type",
        "candidate_score_bucket",
        "candidate_gap_to_top_bucket",
        "candidate_rank_bucket",
    ),
    "tiebreak_action_context": ("intent_tiebreak_reason", "action_type_transition"),
    "relation_context_active": ("relation_context_active",),
    "relation_state_context": (
        "context_host_alert_bucket",
        "context_responsible_priority_bucket",
        "context_policy_blocked_bucket",
        "context_traffic_blocked_bucket",
    ),
    "candidate_relation_context": (
        "candidate_action_type",
        "candidate_target_subnet",
        "context_responsible_priority_bucket",
        "context_traffic_blocked_bucket",
    ),
    "agent_relation_context": (
        "agent",
        "candidate_action_type",
        "context_responsible_priority_bucket",
        "context_policy_blocked_bucket",
    ),
    "entity_phase_context": (
        "entity_mission_phase_bucket",
        "entity_preference_mission_phase_bucket",
        "intent_transition",
        "action_type_transition",
    ),
    "entity_responsibility_context": (
        "candidate_action_type",
        "candidate_target_responsible_bucket",
        "entity_responsible_priority_bucket",
        "entity_message_bucket",
    ),
}

PROFILE_SEARCH_FIELDS: tuple[str, ...] = (
    "action_type_transition",
    "candidate_action_type",
    "candidate_target_role",
    "candidate_target_subnet",
    "step_bucket",
    "agent",
    "intent_transition",
    "intent_margin_bucket",
    "intent_prob_gap_bucket",
    "intent_tiebreak_reason",
    "candidate_rank_bucket",
    "candidate_score_bucket",
    "candidate_gap_to_top_bucket",
    "context_host_alert_bucket",
    "context_subnet_blocked_bucket",
    "context_policy_blocked_bucket",
    "context_mission_priority_bucket",
    "context_responsible_priority_bucket",
    "context_responsible_blocked_traffic_bucket",
    "context_traffic_blocked_bucket",
    "context_intended_allowed_blocked_bucket",
    "entity_mission_phase_bucket",
    "entity_preference_mission_phase_bucket",
    "entity_message_bucket",
    "entity_responsible_subnet_count_bucket",
    "entity_responsible_priority_bucket",
    "entity_responsible_high_priority_bucket",
    "entity_responsible_host_alert_bucket",
    "candidate_target_responsible_bucket",
    "candidate_target_priority_bucket",
    "transition",
)


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def parse_baseline_arg(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("Expected LABEL=RUN_DIR")
    label, path = value.split("=", 1)
    label = label.strip()
    if not label:
        raise argparse.ArgumentTypeError("LABEL cannot be empty")
    return label, Path(path)


def load_action_log(run_dir: Path) -> dict[RowKey, dict[str, Any]]:
    path = run_dir / "action_selection.jsonl"
    rows: dict[RowKey, dict[str, Any]] = {}
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            row = json.loads(line)
            key = (
                int(_float(row.get("episode", -1), -1)),
                int(_float(row.get("step", -1), -1)),
                str(row.get("agent", "")),
            )
            rows[key] = row
    return rows


def build_context_rows(
    outcome_rows: list[dict[str, Any]],
    baseline_logs: dict[str, dict[RowKey, dict[str, Any]]],
    *,
    top_action_field: str = "candidate_top_actions",
) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for row in outcome_rows:
        run_label = str(row.get("run_label", ""))
        key = _key_from_row(row)
        log_row = baseline_logs.get(run_label, {}).get(key, {})
        candidate_actions = _actions(log_row.get(top_action_field))
        selected_action = _selected_action(log_row)
        candidate = _matching_candidate_action(candidate_actions, row)
        top_candidate_score = _float(candidate_actions[0].get("score", "")) if candidate_actions else ""
        candidate_score = _first_float(
            candidate.get("score", ""),
            row.get("candidate_target_baseline_adjusted_score", ""),
        )
        candidate_rank = _first_nonempty(
            candidate.get("_rank", ""),
            row.get("candidate_rank", ""),
            row.get("candidate_target_baseline_adjusted_rank", ""),
        )
        candidate_gap_to_top = (
            _float(candidate_score) - _float(top_candidate_score)
            if _has_float(candidate_score) and _has_float(top_candidate_score)
            else ""
        )
        selected_vs_candidate_gap = _selected_vs_candidate_gap(log_row, row, candidate_score)
        candidate_target = str(row.get("candidate_target", ""))
        candidate_meta = target_metadata(candidate_target)
        intent_transition = f"{row.get('baseline_intent', '')}->{row.get('candidate_intent', '')}"
        action_type_transition = f"{row.get('baseline_action_type', '')}->{row.get('candidate_action_type', '')}"
        relation_context = log_row.get("relation_context_snapshot")
        context_nonzero_keys = _relation_context_nonzero_keys(relation_context)
        context_fields = _relation_context_fields(relation_context)
        entity_context = log_row.get("entity_state_snapshot")
        entity_fields = _entity_state_fields(entity_context, candidate_meta["subnet"])
        enriched = {
            **row,
            "episode": str(row.get("episode", "")),
            "step": str(row.get("step", "")),
            "step_bucket": step_bucket(row.get("step", 0)),
            "intent_transition": intent_transition,
            "action_type_transition": action_type_transition,
            "candidate_target_kind": candidate_meta["kind"],
            "candidate_target_role": candidate_meta["role"],
            "candidate_target_subnet": candidate_meta["subnet"],
            "candidate_target_index": candidate_meta["index"],
            "log_row_found": int(bool(log_row)),
            "top_action_field": top_action_field,
            "baseline_selected_action_type": selected_action.get("action_type", ""),
            "baseline_selected_action_label": normalize_action_label(str(selected_action.get("label", ""))),
            "baseline_selected_target": selected_action.get("target_entity") or "",
            "baseline_selected_is_traffic_control": int(
                str(selected_action.get("action_type", "")) in {"AllowTrafficZone", "BlockTrafficZone"}
            ),
            "candidate_is_traffic_control": int(
                str(row.get("candidate_action_type", "")) in {"AllowTrafficZone", "BlockTrafficZone"}
            ),
            "candidate_logged_rank": candidate_rank,
            "candidate_rank_bucket": rank_bucket(candidate_rank),
            "candidate_policy_score": candidate_score,
            "candidate_score_bucket": _score_bucket(candidate_score),
            "top_candidate_score": top_candidate_score,
            "candidate_gap_to_top_score": candidate_gap_to_top,
            "candidate_gap_to_top_bucket": score_delta_bucket(candidate_gap_to_top),
            "selected_vs_candidate_score_gap": selected_vs_candidate_gap,
            "selected_vs_candidate_score_gap_bucket": score_delta_bucket(selected_vs_candidate_gap),
            "candidate_is_top_policy_action": int(str(candidate_rank) == "1"),
            "candidate_in_policy_slate": int(bool(candidate)),
            "intent_argmax": log_row.get("intent_argmax", ""),
            "log_selected_intent": log_row.get("selected_intent", ""),
            "intent_top1": log_row.get("intent_top1", ""),
            "intent_top2": log_row.get("intent_top2", ""),
            "intent_top1_prob": log_row.get("intent_top1_prob", ""),
            "intent_top2_prob": log_row.get("intent_top2_prob", ""),
            "intent_prob_gap": _prob_gap(log_row),
            "intent_prob_gap_bucket": _prob_gap_bucket(_prob_gap(log_row)),
            "intent_top1_margin": log_row.get("intent_top1_margin", ""),
            "intent_margin_bucket": _intent_margin_bucket(log_row.get("intent_top1_margin", "")),
            "intent_prob_entropy": log_row.get("intent_prob_entropy", ""),
            "intent_entropy_bucket": _intent_entropy_bucket(log_row.get("intent_prob_entropy", "")),
            "intent_tiebreak_applied": int(_bool(log_row.get("intent_tiebreak_applied", False))),
            "intent_tiebreak_reason": log_row.get("intent_tiebreak_reason", ""),
            "intent_candidate_intents": ";".join(str(item) for item in log_row.get("intent_candidate_intents", [])),
            "penalized_action_count": len(_actions(log_row.get("penalized_actions"))),
            "penalized_traffic_action_count": _penalized_traffic_action_count(log_row),
            "relation_context_active": int(context_nonzero_keys > 0),
            "relation_context_nonzero_keys": context_nonzero_keys,
            "relation_intent_gate_active": int(_bool(log_row.get("relation_intent_gate_active", False))),
            "relation_intent_gate_suppressed_by_margin": int(
                _bool(log_row.get("relation_intent_gate_suppressed_by_margin", False))
            ),
            **context_fields,
            **entity_fields,
        }
        output.append(enriched)
    return output


def summarize_context_rows(
    rows: list[dict[str, Any]],
    *,
    label: str,
    groups: dict[str, tuple[str, ...]] = SUMMARY_GROUPS,
) -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []
    for group, fields in groups.items():
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        if not fields:
            grouped["overall"] = rows
        else:
            for row in rows:
                grouped[_group_value(row, fields)].append(row)
        for value, group_rows in sorted(grouped.items(), key=lambda item: (-len(item[1]), item[0])):
            summaries.append(_summary_row(label, group, value, group_rows))
    return summaries


def mine_state_conditioned_profiles(
    rows: list[dict[str, Any]],
    *,
    label: str,
    fields: tuple[str, ...] = PROFILE_SEARCH_FIELDS,
    max_fields: int = 4,
    min_rows: int = 3,
    min_helpful: int = 1,
    min_run_labels: int = 2,
    min_helpful_run_labels: int = 1,
) -> list[dict[str, Any]]:
    profiles: list[dict[str, Any]] = []
    max_size = min(max_fields, len(fields))
    for size in range(2, max_size + 1):
        for combo in combinations(fields, size):
            grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for row in rows:
                value = _profile_group_value(row, combo)
                if value:
                    grouped[value].append(row)
            for value, group_rows in grouped.items():
                if len(group_rows) < min_rows:
                    continue
                if not any(
                    row.get("single_intervention_label") in {"helpful", "harmful"} for row in group_rows
                ):
                    continue
                summary = _summary_row(label, "profile_search", value, group_rows)
                helpful = int(summary["helpful_rows"])
                harmful = int(summary["harmful_rows"])
                clean = int(summary["clean_rows"])
                row_count = int(summary["rows"])
                run_label_count = int(summary["run_label_count"])
                helpful_run_labels = sorted(
                    {
                        str(row.get("run_label", ""))
                        for row in group_rows
                        if row.get("single_intervention_label") == "helpful"
                    }
                )
                helpful_run_label_count = len(helpful_run_labels)
                contains_relation_context = any(field.startswith("context_") for field in combo)
                contains_entity_context = any(
                    field.startswith("entity_")
                    or field
                    in {
                        "candidate_target_responsible_bucket",
                        "candidate_target_priority_bucket",
                    }
                    for field in combo
                )
                contains_state_context = contains_relation_context or contains_entity_context
                contains_exact_transition = "transition" in combo
                unique_transition_count = len({str(row.get("transition", "")) for row in group_rows})
                unique_candidate_target_count = len({str(row.get("candidate_target", "")) for row in group_rows})
                summary.update(
                    {
                        "profile_fields": ";".join(combo),
                        "profile_field_count": len(combo),
                        "profile_key": _profile_key(group_rows[0], combo),
                        "contains_relation_context_field": int(contains_relation_context),
                        "contains_entity_context_field": int(contains_entity_context),
                        "contains_state_context_field": int(contains_state_context),
                        "contains_exact_transition_field": int(contains_exact_transition),
                        "contains_agent_field": int("agent" in combo),
                        "unique_transition_count": unique_transition_count,
                        "unique_candidate_target_count": unique_candidate_target_count,
                        "helpful_run_label_count": helpful_run_label_count,
                        "helpful_run_labels": ";".join(helpful_run_labels),
                        "state_conditioned_gate_candidate": int(
                            clean == row_count
                            and helpful >= min_helpful
                            and harmful == 0
                            and run_label_count >= min_run_labels
                            and helpful_run_label_count >= min_helpful_run_labels
                            and contains_state_context
                            and not contains_exact_transition
                            and unique_transition_count >= 2
                        ),
                        "gate_verdict": _profile_gate_verdict(
                            helpful=helpful,
                            harmful=harmful,
                            clean=clean,
                            rows=row_count,
                            run_label_count=run_label_count,
                            helpful_run_label_count=helpful_run_label_count,
                            min_helpful=min_helpful,
                            min_run_labels=min_run_labels,
                            min_helpful_run_labels=min_helpful_run_labels,
                            contains_state_context=contains_state_context,
                            contains_exact_transition=contains_exact_transition,
                            unique_transition_count=unique_transition_count,
                        ),
                    }
                )
                profiles.append(summary)
    return sorted(
        profiles,
        key=lambda item: (
            -int(item.get("state_conditioned_gate_candidate", 0)),
            str(item.get("gate_verdict", "")) != "state_conditioned_clean_candidate",
            -int(item.get("run_label_count", 0)),
            -int(item.get("helpful_rows", 0)),
            int(item.get("harmful_rows", 0)),
            -int(item.get("rows", 0)),
            str(item.get("profile_fields", "")),
            str(item.get("group_value", "")),
        ),
    )


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    rows: list[dict[str, Any]],
    summary: list[dict[str, Any]],
    profiles: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _write_csv(out_dir / "policy_action_candidate_context_rows.csv", rows)
    _write_csv(out_dir / "policy_action_candidate_context_summary.csv", summary)
    _write_csv(out_dir / "policy_action_candidate_context_profile_search.csv", profiles)
    _write_csv(
        out_dir / "policy_action_candidate_context_clean_positive_rows.csv",
        _clean_positive_transition_rows(rows),
    )
    _write_report(out_dir / "policy_action_candidate_context_audit.md", config, rows, summary, profiles)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Join active policy-candidate outcomes with policy context from action_selection logs."
    )
    parser.add_argument("--outcome-rows", required=True, type=Path)
    parser.add_argument("--baseline", action="append", required=True, type=parse_baseline_arg, help="LABEL=RUN_DIR")
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="policy_action_candidate_context")
    parser.add_argument("--top-action-field", default="candidate_top_actions")
    parser.add_argument("--profile-search-max-fields", type=int, default=4)
    parser.add_argument("--profile-search-min-rows", type=int, default=3)
    parser.add_argument("--profile-search-min-helpful", type=int, default=1)
    parser.add_argument("--profile-search-min-run-labels", type=int, default=2)
    parser.add_argument("--profile-search-min-helpful-run-labels", type=int, default=1)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    outcome_rows = load_csv(args.outcome_rows)
    baseline_logs = {label: load_action_log(run_dir) for label, run_dir in args.baseline}
    rows = build_context_rows(outcome_rows, baseline_logs, top_action_field=args.top_action_field)
    summary = summarize_context_rows(rows, label=args.label)
    profiles = mine_state_conditioned_profiles(
        rows,
        label=args.label,
        max_fields=args.profile_search_max_fields,
        min_rows=args.profile_search_min_rows,
        min_helpful=args.profile_search_min_helpful,
        min_run_labels=args.profile_search_min_run_labels,
        min_helpful_run_labels=args.profile_search_min_helpful_run_labels,
    )
    config = {
        "label": args.label,
        "outcome_rows": str(args.outcome_rows),
        "outcome_row_count": len(outcome_rows),
        "baseline_runs": [
            {"label": label, "run_dir": str(run_dir), "action_rows": len(baseline_logs[label])}
            for label, run_dir in args.baseline
        ],
        "top_action_field": args.top_action_field,
        "rows": len(rows),
        "profile_search_rows": len(profiles),
        "profile_search_max_fields": args.profile_search_max_fields,
        "profile_search_min_rows": args.profile_search_min_rows,
        "profile_search_min_helpful": args.profile_search_min_helpful,
        "profile_search_min_run_labels": args.profile_search_min_run_labels,
        "profile_search_min_helpful_run_labels": args.profile_search_min_helpful_run_labels,
        "command": " ".join(sys.argv),
    }
    write_outputs(args.out_dir, config=config, rows=rows, summary=summary, profiles=profiles)
    overall = next(row for row in summary if row["group"] == "overall")
    print(json.dumps(overall, sort_keys=True))
    return 0


def _summary_row(label: str, group: str, group_value: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    helpful = [row for row in rows if row.get("single_intervention_label") == "helpful"]
    harmful = [row for row in rows if row.get("single_intervention_label") == "harmful"]
    neutral = [row for row in rows if row.get("single_intervention_label") == "neutral"]
    clean = [row for row in rows if row.get("causal_evidence_quality") == "clean"]
    deltas = [_float(row.get("single_intervention_return_delta", 0.0)) for row in rows]
    run_counts = Counter(str(row.get("run_label", "")) for row in rows)
    return {
        "label": label,
        "group": group,
        "group_value": group_value,
        "rows": len(rows),
        "clean_rows": len(clean),
        "helpful_rows": len(helpful),
        "harmful_rows": len(harmful),
        "neutral_rows": len(neutral),
        "mean_return_delta": _mean(deltas),
        "min_return_delta": min(deltas) if deltas else 0.0,
        "max_return_delta": max(deltas) if deltas else 0.0,
        "run_label_count": len(run_counts),
        "run_label_counts": ";".join(f"{run}:{count}" for run, count in sorted(run_counts.items())),
        "candidate_in_policy_slate_rate": _rate(
            sum(_bool(row.get("candidate_in_policy_slate", 0)) for row in rows), len(rows)
        ),
        "candidate_top_policy_action_rate": _rate(
            sum(_bool(row.get("candidate_is_top_policy_action", 0)) for row in rows), len(rows)
        ),
        "traffic_control_candidate_rows": sum(_bool(row.get("candidate_is_traffic_control", 0)) for row in rows),
        "max_invalid_action_rate": max(
            (_float(row.get("intervention_invalid_action_rate", 0.0)) for row in rows),
            default=0.0,
        ),
        "max_preference_block_violation_rate": max(
            (_float(row.get("intervention_preference_block_violation_rate", 0.0)) for row in rows),
            default=0.0,
        ),
        "max_traffic_control_action_rate": max(
            (_float(row.get("intervention_traffic_control_action_rate", 0.0)) for row in rows),
            default=0.0,
        ),
        "relation_context_active_rows": sum(_bool(row.get("relation_context_active", 0)) for row in rows),
        "reading": _reading(len(helpful), len(harmful), len(clean), len(rows), len(run_counts)),
    }


def _reading(helpful: int, harmful: int, clean: int, rows: int, run_label_count: int) -> str:
    if rows == 0:
        return "no_rows"
    if clean < rows:
        return "contains_unclean_rows"
    if helpful > 0 and harmful == 0:
        if run_label_count >= 2:
            return "cross_holdout_clean_positive_profile"
        return "single_holdout_clean_positive_profile"
    if helpful > 0 and harmful > 0:
        return "mixed_helpful_harmful_profile"
    if harmful > 0:
        return "harmful_or_neutral_only"
    return "clean_neutral_only"


def _clean_positive_transition_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_transition: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_transition[str(row.get("transition", ""))].append(row)
    positive = {
        transition
        for transition, transition_rows in by_transition.items()
        if any(row.get("single_intervention_label") == "helpful" for row in transition_rows)
        and not any(row.get("single_intervention_label") == "harmful" for row in transition_rows)
        and all(row.get("causal_evidence_quality") == "clean" for row in transition_rows)
    }
    return [row for row in rows if str(row.get("transition", "")) in positive]


def _profile_group_value(row: dict[str, Any], fields: tuple[str, ...]) -> str:
    values: list[str] = []
    for field in fields:
        value = str(row.get(field, ""))
        if not value:
            return ""
        values.append(value)
    return "|".join(values)


def _profile_key(row: dict[str, Any], fields: tuple[str, ...]) -> str:
    return ";".join(f"{field}={row.get(field, '')}" for field in fields)


def _profile_gate_verdict(
    *,
    helpful: int,
    harmful: int,
    clean: int,
    rows: int,
    run_label_count: int,
    helpful_run_label_count: int,
    min_helpful: int,
    min_run_labels: int,
    min_helpful_run_labels: int,
    contains_state_context: bool,
    contains_exact_transition: bool,
    unique_transition_count: int,
) -> str:
    if clean < rows:
        return "contains_unclean_rows"
    if helpful >= min_helpful and harmful == 0:
        if run_label_count < min_run_labels:
            return "single_holdout_clean_positive_candidate"
        if helpful_run_label_count < min_helpful_run_labels:
            return "insufficient_helpful_run_labels_candidate"
        if contains_exact_transition:
            return "exact_transition_clean_positive_candidate"
        if contains_state_context and unique_transition_count < 2:
            return "state_context_exact_alias_candidate"
        if contains_state_context:
            return "state_conditioned_clean_candidate"
        return "non_relation_clean_positive_candidate"
    if helpful > 0 and harmful > 0:
        return "mixed_reject"
    if harmful > 0:
        return "negative_evidence"
    return "neutral_only"


def _matching_candidate_action(actions: list[dict[str, Any]], row: dict[str, Any]) -> dict[str, Any]:
    candidate_type = str(row.get("candidate_action_type", ""))
    candidate_target = str(row.get("candidate_target", ""))
    candidate_label = normalize_action_label(str(row.get("candidate_action_label", "")))
    candidate_index = str(row.get("candidate_action_index", ""))
    for rank, action in enumerate(actions, start=1):
        if candidate_index and str(action.get("index", "")) == candidate_index:
            return {**action, "_rank": rank}
    for rank, action in enumerate(actions, start=1):
        if str(action.get("action_type", "")) == candidate_type and str(action.get("target_entity") or "") == candidate_target:
            return {**action, "_rank": rank}
    for rank, action in enumerate(actions, start=1):
        if normalize_action_label(str(action.get("label", ""))) == candidate_label:
            return {**action, "_rank": rank}
    return {}


def _selected_vs_candidate_gap(log_row: dict[str, Any], row: dict[str, Any], candidate_score: Any) -> float | str:
    selected_score = _score_for_action(
        _actions(log_row.get("adjusted_top_actions")),
        str(row.get("baseline_action_type", "")),
        str(row.get("baseline_target", "")),
        normalize_action_label(str(row.get("baseline_action_label", ""))),
    )
    if not _has_float(selected_score):
        selected_score = _score_for_action(
            _actions(log_row.get("raw_top_actions")),
            str(row.get("baseline_action_type", "")),
            str(row.get("baseline_target", "")),
            normalize_action_label(str(row.get("baseline_action_label", ""))),
        )
    if not _has_float(selected_score) or not _has_float(candidate_score):
        return ""
    return _float(candidate_score) - _float(selected_score)


def _score_for_action(actions: list[dict[str, Any]], action_type: str, target: str, label: str) -> float | str:
    for action in actions:
        if str(action.get("action_type", "")) == action_type and str(action.get("target_entity") or "") == target:
            return _float(action.get("score", ""))
    for action in actions:
        if normalize_action_label(str(action.get("label", ""))) == label:
            return _float(action.get("score", ""))
    return ""


def _selected_action(log_row: dict[str, Any]) -> dict[str, Any]:
    for key in ("final_action", "executed_action", "selected_action"):
        action = log_row.get(key)
        if isinstance(action, dict):
            return action
    return {}


def _actions(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    return [item for item in value if isinstance(item, dict)]


def _relation_context_nonzero_keys(value: Any) -> int:
    if not isinstance(value, dict):
        return 0
    count = 0
    for item in value.values():
        if _has_float(item) and abs(_float(item)) > 1e-9:
            count += 1
    return count


def _relation_context_fields(value: Any) -> dict[str, Any]:
    snapshot = value if isinstance(value, dict) else {}
    host_alert_sum = _float(snapshot.get("host_alert_sum", ""))
    responsible_priority = _float(snapshot.get("responsible_subnet_priority_max", ""))
    policy_blocked = _float(snapshot.get("subnet_policy_blocked_mean_max", ""))
    subnet_blocked = _float(snapshot.get("subnet_blocked_mean_max", ""))
    traffic_blocked = _float(snapshot.get("traffic_currently_blocked_count", ""))
    intended_blocked = _float(snapshot.get("traffic_intended_allowed_blocked_count", ""))
    responsible_traffic_blocked = _float(snapshot.get("responsible_blocked_traffic_count", ""))
    mission_priority = _float(snapshot.get("mission_priority_max", ""))
    return {
        "context_host_count": _first_float(snapshot.get("host_count", "")),
        "context_host_alert_sum": host_alert_sum,
        "context_host_alert_bucket": _count_bucket(host_alert_sum, "host_alert"),
        "context_subnet_count": _first_float(snapshot.get("subnet_count", "")),
        "context_subnet_blocked_mean_max": subnet_blocked,
        "context_subnet_blocked_bucket": _fraction_bucket(subnet_blocked, "subnet_blocked"),
        "context_policy_blocked_mean_max": policy_blocked,
        "context_policy_blocked_bucket": _fraction_bucket(policy_blocked, "policy_blocked"),
        "context_mission_priority_max": mission_priority,
        "context_mission_priority_bucket": _priority_bucket(mission_priority, "mission_priority"),
        "context_responsible_subnet_count": _first_float(snapshot.get("responsible_subnet_count", "")),
        "context_responsible_priority_max": responsible_priority,
        "context_responsible_priority_bucket": _priority_bucket(responsible_priority, "responsible_priority"),
        "context_responsible_subnet_alert_count_sum": _first_float(
            snapshot.get("responsible_subnet_alert_count_sum", "")
        ),
        "context_responsible_blocked_traffic_count": responsible_traffic_blocked,
        "context_responsible_blocked_traffic_bucket": _count_bucket(
            responsible_traffic_blocked, "responsible_traffic_blocked"
        ),
        "context_traffic_relation_count": _first_float(snapshot.get("traffic_relation_count", "")),
        "context_traffic_currently_blocked_count": traffic_blocked,
        "context_traffic_blocked_bucket": _count_bucket(traffic_blocked, "traffic_blocked"),
        "context_traffic_intended_allowed_blocked_count": intended_blocked,
        "context_intended_allowed_blocked_bucket": _count_bucket(intended_blocked, "intended_allowed_blocked"),
        "context_traffic_critical_blocked_count": _first_float(snapshot.get("traffic_critical_blocked_count", "")),
    }


def _entity_state_fields(value: Any, candidate_subnet: str) -> dict[str, Any]:
    snapshot = value if isinstance(value, dict) else {}
    responsible_subnets_raw = snapshot.get("responsible_subnets", [])
    responsible_subnets = (
        [str(item).lower() for item in responsible_subnets_raw]
        if isinstance(responsible_subnets_raw, list)
        else []
    )
    responsible = set(responsible_subnets)
    zone_priority_raw = snapshot.get("zone_priority_by_subnet", {})
    zone_priority = (
        {str(key).lower(): _float(priority) for key, priority in zone_priority_raw.items()}
        if isinstance(zone_priority_raw, dict)
        else {}
    )
    candidate_subnet_norm = str(candidate_subnet or "").lower()
    if not snapshot:
        candidate_responsible = ""
        candidate_responsible_bucket = "candidate_responsible_missing"
        candidate_priority = ""
    elif candidate_subnet_norm:
        candidate_responsible = int(candidate_subnet_norm in responsible)
        candidate_responsible_bucket = f"candidate_responsible_{candidate_responsible}"
        candidate_priority = zone_priority.get(candidate_subnet_norm, "")
    else:
        candidate_responsible = ""
        candidate_responsible_bucket = "candidate_responsible_missing"
        candidate_priority = ""

    message_sum = _first_float(snapshot.get("message_sum", ""))
    message_active = _first_float(snapshot.get("message_active_count", ""))
    responsible_count = _first_float(snapshot.get("responsible_subnet_count", ""))
    responsible_priority = _first_float(snapshot.get("responsible_subnet_priority_max", ""))
    responsible_high_priority = _first_float(snapshot.get("responsible_high_priority_subnet_count", ""))
    responsible_host_alerts = _first_float(snapshot.get("responsible_host_alert_sum", ""))
    return {
        "entity_state_active": int(bool(snapshot)),
        "entity_agent_id": snapshot.get("agent_id", ""),
        "entity_mission_phase": _first_float(snapshot.get("mission_phase", "")),
        "entity_mission_phase_bucket": _phase_bucket(snapshot.get("mission_phase", ""), "entity_mission_phase"),
        "entity_preference_mission_phase": _first_float(snapshot.get("preference_mission_phase", "")),
        "entity_preference_mission_phase_bucket": _phase_bucket(
            snapshot.get("preference_mission_phase", ""),
            "entity_preference_mission_phase",
        ),
        "entity_original_mission_phase": _first_float(snapshot.get("original_mission_phase", "")),
        "entity_original_mission_phase_bucket": _phase_bucket(
            snapshot.get("original_mission_phase", ""),
            "entity_original_mission_phase",
        ),
        "entity_responsible_subnet_count": responsible_count,
        "entity_responsible_subnet_count_bucket": _count_bucket(
            responsible_count,
            "entity_responsible_subnet_count",
        ),
        "entity_message_sum": message_sum,
        "entity_message_bucket": _count_bucket(message_sum, "entity_message"),
        "entity_message_active_count": message_active,
        "entity_message_active_bucket": _count_bucket(message_active, "entity_message_active"),
        "entity_responsible_priority_max": responsible_priority,
        "entity_responsible_priority_bucket": _priority_bucket(
            responsible_priority,
            "entity_responsible_priority",
        ),
        "entity_responsible_high_priority_subnet_count": responsible_high_priority,
        "entity_responsible_high_priority_bucket": _count_bucket(
            responsible_high_priority,
            "entity_responsible_high_priority",
        ),
        "entity_responsible_host_alert_sum": responsible_host_alerts,
        "entity_responsible_host_alert_bucket": _count_bucket(
            responsible_host_alerts,
            "entity_responsible_host_alert",
        ),
        "entity_responsible_blocked_traffic_count": _first_float(
            snapshot.get("responsible_blocked_traffic_count", "")
        ),
        "entity_responsible_intended_allowed_blocked_traffic_count": _first_float(
            snapshot.get("responsible_intended_allowed_blocked_traffic_count", "")
        ),
        "candidate_target_responsible": candidate_responsible,
        "candidate_target_responsible_bucket": candidate_responsible_bucket,
        "candidate_target_priority": candidate_priority,
        "candidate_target_priority_bucket": _priority_bucket(candidate_priority, "candidate_target_priority"),
    }


def _penalized_traffic_action_count(log_row: dict[str, Any]) -> int:
    return sum(
        1
        for action in _actions(log_row.get("penalized_actions"))
        if str(action.get("action_type", "")) in {"AllowTrafficZone", "BlockTrafficZone"}
    )


def _key_from_row(row: dict[str, Any]) -> RowKey:
    return (
        int(_float(row.get("episode", -1), -1)),
        int(_float(row.get("step", -1), -1)),
        str(row.get("agent", "")),
    )


def _group_value(row: dict[str, Any], fields: tuple[str, ...]) -> str:
    return "|".join(str(row.get(field, "")) for field in fields)


def _prob_gap(log_row: dict[str, Any]) -> float | str:
    if _has_float(log_row.get("intent_top1_prob")) and _has_float(log_row.get("intent_top2_prob")):
        return _float(log_row.get("intent_top1_prob")) - _float(log_row.get("intent_top2_prob"))
    return ""


def _prob_gap_bucket(value: Any) -> str:
    if not _has_float(value):
        return "prob_gap_missing"
    numeric = _float(value)
    if numeric < 0.02:
        return "prob_gap_lt_0_02"
    if numeric < 0.05:
        return "prob_gap_0_02_to_0_05"
    if numeric < 0.10:
        return "prob_gap_0_05_to_0_10"
    return "prob_gap_ge_0_10"


def _intent_margin_bucket(value: Any) -> str:
    if not _has_float(value):
        return "margin_missing"
    numeric = _float(value)
    if numeric < 0.05:
        return "margin_lt_0_05"
    if numeric < 0.12:
        return "margin_0_05_to_0_12"
    if numeric < 0.25:
        return "margin_0_12_to_0_25"
    return "margin_ge_0_25"


def _intent_entropy_bucket(value: Any) -> str:
    if not _has_float(value):
        return "entropy_missing"
    numeric = _float(value)
    if numeric >= 1.75:
        return "entropy_high"
    if numeric >= 1.50:
        return "entropy_mid"
    return "entropy_low"


def _score_bucket(value: Any) -> str:
    if not _has_float(value):
        return "score_missing"
    numeric = _float(value)
    if numeric < 0.0:
        return "score_lt_0"
    if numeric < 0.10:
        return "score_0_to_0_10"
    if numeric < 0.20:
        return "score_0_10_to_0_20"
    if numeric < 0.30:
        return "score_0_20_to_0_30"
    return "score_ge_0_30"


def _count_bucket(value: Any, prefix: str) -> str:
    if not _has_float(value):
        return f"{prefix}_missing"
    numeric = _float(value)
    if numeric <= 0.0:
        return f"{prefix}_0"
    if numeric <= 1.0:
        return f"{prefix}_1"
    if numeric <= 3.0:
        return f"{prefix}_2_3"
    return f"{prefix}_gt3"


def _fraction_bucket(value: Any, prefix: str) -> str:
    if not _has_float(value):
        return f"{prefix}_missing"
    numeric = _float(value)
    if numeric <= 0.0:
        return f"{prefix}_0"
    if numeric < 0.25:
        return f"{prefix}_lt_0_25"
    if numeric < 0.50:
        return f"{prefix}_0_25_to_0_50"
    return f"{prefix}_ge_0_50"


def _priority_bucket(value: Any, prefix: str) -> str:
    if not _has_float(value):
        return f"{prefix}_missing"
    numeric = _float(value)
    if numeric <= 0.0:
        return f"{prefix}_0"
    if numeric < 0.50:
        return f"{prefix}_lt_0_50"
    if numeric < 0.90:
        return f"{prefix}_0_50_to_0_90"
    return f"{prefix}_ge_0_90"


def _phase_bucket(value: Any, prefix: str) -> str:
    if not _has_float(value):
        return f"{prefix}_missing"
    phase = int(_float(value))
    if phase in {0, 1, 2}:
        return f"{prefix}_{phase}"
    return f"{prefix}_other"


def _first_nonempty(*values: Any) -> Any:
    for value in values:
        if value not in (None, ""):
            return value
    return ""


def _first_float(*values: Any) -> float | str:
    for value in values:
        if _has_float(value):
            return _float(value)
    return ""


def _float(value: Any, default: float = 0.0) -> float:
    try:
        if value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _has_float(value: Any) -> bool:
    try:
        if value == "":
            return False
        float(value)
        return True
    except (TypeError, ValueError):
        return False


def _bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    return str(value).strip().lower() in {"1", "true", "yes"}


def _mean(values: list[float]) -> float:
    return 0.0 if not values else mean(values)


def _rate(count: int, total: int) -> float:
    return 0.0 if total <= 0 else count / total


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_report(
    path: Path,
    config: dict[str, Any],
    rows: list[dict[str, Any]],
    summary: list[dict[str, Any]],
    profiles: list[dict[str, Any]],
) -> None:
    overall = next((row for row in summary if row["group"] == "overall"), {})
    clean_positive = [
        row
        for row in summary
        if row["group"] != "overall"
        and str(row.get("reading", "")).endswith("clean_positive_profile")
        and int(row.get("helpful_rows", 0)) > 0
    ]
    mixed = [
        row
        for row in summary
        if row["group"] != "overall" and row.get("reading") == "mixed_helpful_harmful_profile"
    ]
    harmful = [
        row
        for row in summary
        if row["group"] != "overall" and row.get("reading") == "harmful_or_neutral_only"
    ]
    relation_active_rows = sum(_bool(row.get("relation_context_active", 0)) for row in rows)
    state_conditioned_candidates = [
        row for row in profiles if _bool(row.get("state_conditioned_gate_candidate", 0))
    ]
    exact_candidates = [
        row for row in profiles if row.get("gate_verdict") == "exact_transition_clean_positive_candidate"
    ]
    mixed_rejections = [row for row in profiles if row.get("gate_verdict") == "mixed_reject"]
    negative_evidence = [row for row in profiles if row.get("gate_verdict") == "negative_evidence"]
    lines = [
        "# Policy Action Candidate Context Audit",
        "",
        "This audit joins active policy-candidate single-intervention outcomes with the original action-selection context.",
        "It is a gate diagnostic only; it does not define a deployable actor rule.",
        "",
        "## Overall",
        "",
        f"- outcome rows: `{config['outcome_row_count']}`",
        f"- joined rows: `{len(rows)}`",
        f"- helpful / harmful / neutral: `{overall.get('helpful_rows', 0)}` / `{overall.get('harmful_rows', 0)}` / `{overall.get('neutral_rows', 0)}`",
        f"- mean delta: `{overall.get('mean_return_delta', 0.0):.6f}`",
        f"- relation-context active rows: `{relation_active_rows}`",
        f"- reading: `{overall.get('reading', '')}`",
        f"- searched state-conditioned profiles: `{len(profiles)}`",
        f"- state-conditioned clean gate candidates: `{len(state_conditioned_candidates)}`",
        "",
        "## Clean Positive Context Slices",
        "",
        "| group | value | rows | helpful | harmful | mean delta | run labels | reading |",
        "|---|---|---:|---:|---:|---:|---|---|",
    ]
    for row in sorted(
        clean_positive,
        key=lambda item: (
            -int(item.get("run_label_count", 0)),
            -int(item.get("helpful_rows", 0)),
            -int(item.get("rows", 0)),
            str(item.get("group", "")),
        ),
    )[:20]:
        lines.append(_summary_markdown_row(row))
    if not clean_positive:
        lines.append("| none | none | 0 | 0 | 0 | 0 |  |  |")
    lines.extend(
        [
            "",
            "## State-Conditioned Profile Search",
            "",
            "These profiles combine policy, temporal, target, and relation-context fields. "
            "A state-conditioned gate candidate must be clean, cross-holdout, helpful, relation-conditioned, "
            "and not merely an exact transition key.",
            "",
            "| verdict | fields | value | rows | helpful | harmful | mean delta | run labels |",
            "|---|---|---|---:|---:|---:|---:|---|",
        ]
    )
    for row in state_conditioned_candidates[:20]:
        lines.append(_profile_markdown_row(row))
    if not state_conditioned_candidates:
        lines.append("| none | none | none | 0 | 0 | 0 | 0 |  |")
    lines.extend(
        [
            "",
            "## Exact Or Mixed Profile Evidence",
            "",
            "| verdict | fields | value | rows | helpful | harmful | mean delta | run labels |",
            "|---|---|---|---:|---:|---:|---:|---|",
        ]
    )
    for row in sorted(
        exact_candidates + mixed_rejections + negative_evidence,
        key=lambda item: (
            str(item.get("gate_verdict", "")) != "exact_transition_clean_positive_candidate",
            -int(item.get("helpful_rows", 0)),
            -int(item.get("harmful_rows", 0)),
            -int(item.get("rows", 0)),
        ),
    )[:25]:
        lines.append(_profile_markdown_row(row))
    if not exact_candidates and not mixed_rejections and not negative_evidence:
        lines.append("| none | none | none | 0 | 0 | 0 | 0 |  |")
    lines.extend(
        [
            "",
            "## Mixed Or Harmful Context Slices",
            "",
            "| group | value | rows | helpful | harmful | mean delta | run labels | reading |",
            "|---|---|---:|---:|---:|---:|---|---|",
        ]
    )
    for row in sorted(
        mixed + harmful,
        key=lambda item: (
            -int(item.get("harmful_rows", 0)),
            -int(item.get("helpful_rows", 0)),
            -int(item.get("rows", 0)),
            str(item.get("group", "")),
        ),
    )[:25]:
        lines.append(_summary_markdown_row(row))
    if not mixed and not harmful:
        lines.append("| none | none | 0 | 0 | 0 | 0 |  |  |")
    lines.extend(["", "## Inputs", ""])
    for item in config["baseline_runs"]:
        lines.append(f"- {item['label']}: `{item['run_dir']}` action rows `{item['action_rows']}`")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _summary_markdown_row(row: dict[str, Any]) -> str:
    return (
        "| "
        + " | ".join(
            [
                str(row.get("group", "")),
                str(row.get("group_value", "")),
                str(row.get("rows", "")),
                str(row.get("helpful_rows", "")),
                str(row.get("harmful_rows", "")),
                f"{_float(row.get('mean_return_delta', 0.0)):.6f}",
                str(row.get("run_label_counts", "")),
                str(row.get("reading", "")),
            ]
        )
        + " |"
    )


def _profile_markdown_row(row: dict[str, Any]) -> str:
    return (
        "| "
        + " | ".join(
            [
                str(row.get("gate_verdict", "")),
                str(row.get("profile_fields", "")),
                str(row.get("group_value", "")),
                str(row.get("rows", "")),
                str(row.get("helpful_rows", "")),
                str(row.get("harmful_rows", "")),
                f"{_float(row.get('mean_return_delta', 0.0)):.6f}",
                str(row.get("run_label_counts", "")),
            ]
        )
        + " |"
    )


if __name__ == "__main__":
    raise SystemExit(main())
