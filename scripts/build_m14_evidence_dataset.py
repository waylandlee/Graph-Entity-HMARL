from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


CORE_FIELDS = (
    "source_family",
    "source_path",
    "source_row_index",
    "source_policy_label",
    "source_row_id",
    "run_label",
    "row_id",
    "episode",
    "step",
    "step_bucket",
    "agent",
    "baseline_intent",
    "candidate_intent",
    "intent_transition",
    "baseline_action_type",
    "candidate_action_type",
    "action_type_transition",
    "baseline_action_label",
    "candidate_action_label",
    "baseline_target",
    "candidate_target",
    "candidate_rank",
    "candidate_rank_bucket",
    "score_delta_bucket",
    "candidate_minus_baseline_adjusted_score",
    "candidate_policy_score",
    "candidate_gap_to_top_score",
    "candidate_gap_to_top_bucket",
    "candidate_target_kind",
    "candidate_target_role",
    "candidate_target_subnet",
    "target_role_transition",
    "same_target_subnet",
    "single_intervention_label",
    "single_intervention_return_delta",
    "causal_evidence_quality",
    "target_action_valid",
    "intervention_applied",
    "fallback_after_target",
    "intervention_invalid_action_rate",
    "intervention_preference_block_violation_rate",
    "intervention_traffic_control_action_rate",
    "transition",
    "evidence_clean",
    "gate_clean",
    "target_only_candidate",
    "candidate_is_traffic_control",
    "log_row_found",
    "relation_context_active",
    "relation_context_nonzero_keys",
    "context_host_alert_bucket",
    "context_subnet_blocked_bucket",
    "context_policy_blocked_bucket",
    "context_mission_priority_bucket",
    "context_responsible_priority_bucket",
    "context_responsible_blocked_traffic_bucket",
    "context_traffic_blocked_bucket",
    "context_intended_allowed_blocked_bucket",
    "entity_state_active",
    "entity_mission_phase_bucket",
    "entity_preference_mission_phase_bucket",
    "entity_message_bucket",
    "entity_responsible_priority_bucket",
    "entity_responsible_high_priority_bucket",
    "entity_responsible_host_alert_bucket",
    "candidate_target_responsible_bucket",
    "candidate_target_priority_bucket",
)


SUMMARY_GROUPS: dict[str, tuple[str, ...]] = {
    "overall": (),
    "source_family": ("source_family",),
    "source_policy_label": ("source_policy_label",),
    "source_family_run": ("source_family", "run_label"),
    "source_label_outcome": ("source_family", "single_intervention_label"),
    "candidate_action_type": ("candidate_action_type",),
    "action_type_transition": ("action_type_transition",),
    "target_role_transition": ("target_role_transition",),
    "candidate_target_role": ("candidate_target_role",),
    "candidate_target_subnet": ("candidate_target_subnet",),
    "relation_context_active": ("relation_context_active",),
}


PROFILE_GROUPS: dict[str, tuple[str, ...]] = {
    "exact_transition_source": ("source_family", "transition"),
    "exact_transition_global": ("transition",),
    "action_type_target_role": ("action_type_transition", "candidate_target_role"),
    "action_type_target_subnet": (
        "action_type_transition",
        "candidate_target_role",
        "candidate_target_subnet",
    ),
    "agent_action_step": ("agent", "action_type_transition", "step_bucket"),
    "ranked_target_context": (
        "action_type_transition",
        "candidate_target_role",
        "candidate_target_subnet",
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
    "policy_margin_context": (
        "action_type_transition",
        "candidate_target_role",
        "intent_margin_bucket",
        "intent_tiebreak_reason",
        "candidate_rank_bucket",
    ),
    "relation_state_context": (
        "action_type_transition",
        "candidate_target_role",
        "context_host_alert_bucket",
        "context_responsible_priority_bucket",
        "context_policy_blocked_bucket",
        "context_traffic_blocked_bucket",
    ),
    "entity_responsibility_context": (
        "action_type_transition",
        "candidate_target_role",
        "entity_responsible_priority_bucket",
        "entity_responsible_host_alert_bucket",
        "candidate_target_responsible_bucket",
    ),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build the M14 offline evidence dataset from existing M13 outcome/context CSVs."
    )
    parser.add_argument(
        "--input",
        action="append",
        required=True,
        type=parse_input,
        help="SOURCE_FAMILY=CSV_OR_RUN_DIR. Directories auto-pick context rows before outcome rows.",
    )
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m14_evidence_dataset")
    parser.add_argument("--min-helpful-rows", type=int, default=1)
    parser.add_argument("--min-helpful-run-labels", type=int, default=2)
    parser.add_argument("--min-distinct-transitions", type=int, default=2)
    parser.add_argument("--min-distinct-targets", type=int, default=2)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    rows: list[dict[str, Any]] = []
    input_config = []
    for source_family, input_path in args.input:
        csv_path = resolve_input_path(input_path)
        loaded = load_csv(csv_path)
        input_config.append(
            {
                "source_family": source_family,
                "input_path": str(input_path),
                "csv_path": str(csv_path),
                "rows": len(loaded),
            }
        )
        for row_index, row in enumerate(loaded):
            rows.append(evidence_row(source_family, csv_path, row_index, row))

    summary = summarize_rows(rows)
    gate_candidates = build_gate_candidates(
        rows,
        min_helpful_rows=args.min_helpful_rows,
        min_helpful_run_labels=args.min_helpful_run_labels,
        min_distinct_transitions=args.min_distinct_transitions,
        min_distinct_targets=args.min_distinct_targets,
    )
    config = {
        "label": args.label,
        "inputs": input_config,
        "rows": len(rows),
        "min_helpful_rows": args.min_helpful_rows,
        "min_helpful_run_labels": args.min_helpful_run_labels,
        "min_distinct_transitions": args.min_distinct_transitions,
        "min_distinct_targets": args.min_distinct_targets,
        "command": " ".join(sys.argv),
    }
    write_outputs(args.out_dir, config, rows, summary, gate_candidates)
    print(
        json.dumps(
            {
                "rows": len(rows),
                "summary_rows": len(summary),
                "gate_candidates": len(gate_candidates),
                "gate_ratings": dict(Counter(row["evidence_rating"] for row in gate_candidates)),
            },
            sort_keys=True,
        )
    )
    return 0


def parse_input(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("Expected SOURCE_FAMILY=CSV_OR_RUN_DIR")
    source_family, path = value.split("=", 1)
    source_family = source_family.strip()
    if not source_family:
        raise argparse.ArgumentTypeError("SOURCE_FAMILY cannot be empty")
    return source_family, Path(path)


def resolve_input_path(path: Path) -> Path:
    if path.is_file():
        return path
    if not path.is_dir():
        raise FileNotFoundError(path)
    candidates = (
        "policy_action_candidate_context_rows.csv",
        "policy_checkpoint_outcome_rows.csv",
        "policy_candidate_outcome_rows.csv",
        "single_intervention_rows.csv",
    )
    for name in candidates:
        candidate = path / name
        if candidate.exists():
            return candidate
    raise FileNotFoundError(f"No supported evidence CSV found under {path}")


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def evidence_row(source_family: str, source_path: Path, row_index: int, row: dict[str, str]) -> dict[str, Any]:
    baseline_intent = first_nonempty(row.get("baseline_intent"), row.get("baseline_selected_intent"))
    candidate_intent = first_nonempty(row.get("candidate_intent"), row.get("selected_intent"))
    baseline_action_type = first_nonempty(row.get("baseline_action_type"), row.get("baseline_selected_action_type"))
    candidate_action_type = first_nonempty(row.get("candidate_action_type"), row.get("candidate_selected_action_type"))
    baseline_action_label = first_nonempty(row.get("baseline_action_label"), row.get("baseline_selected_action_label"))
    candidate_action_label = first_nonempty(row.get("candidate_action_label"), row.get("candidate_selected_action_label"))
    baseline_target = first_nonempty(
        row.get("baseline_target"),
        row.get("baseline_selected_target"),
        target_from_action_label(baseline_action_type, baseline_action_label),
    )
    candidate_target = first_nonempty(
        row.get("candidate_target"),
        row.get("candidate_selected_target"),
        target_from_action_label(candidate_action_type, candidate_action_label),
    )
    baseline_meta = target_metadata(baseline_target)
    candidate_meta = target_metadata(candidate_target)
    intent_transition = first_nonempty(row.get("intent_transition"), f"{baseline_intent}->{candidate_intent}")
    action_type_transition = first_nonempty(
        row.get("action_type_transition"),
        f"{baseline_action_type}->{candidate_action_type}",
    )
    transition = first_nonempty(row.get("transition"), f"{baseline_action_label}->{candidate_action_label}")
    label = first_nonempty(row.get("single_intervention_label"), row.get("replacement_cost_label"))
    run_label = first_nonempty(row.get("run_label"), row.get("label"))
    if run_label in {"", "audit"}:
        run_label = source_family
    evidence_clean = int(str(row.get("causal_evidence_quality", "")).lower() == "clean")
    target_action_valid = boolish(row.get("target_action_valid"))
    intervention_applied = boolish(row.get("intervention_applied"))
    fallback = int_float(row.get("fallback_after_target"), 0)
    invalid_rate = floatish(row.get("intervention_invalid_action_rate"), 0.0)
    pref_rate = floatish(row.get("intervention_preference_block_violation_rate"), 0.0)
    traffic_rate = floatish(row.get("intervention_traffic_control_action_rate"), 0.0)
    candidate_is_traffic = int(
        str(first_nonempty(row.get("candidate_is_traffic_control"), "")).lower() in {"1", "true", "yes"}
        or candidate_action_type in {"AllowTrafficZone", "BlockTrafficZone"}
    )
    gate_clean = int(
        evidence_clean
        and target_action_valid
        and intervention_applied
        and fallback == 0
        and invalid_rate == 0.0
        and pref_rate == 0.0
    )
    target_only_candidate = int(
        baseline_intent == candidate_intent
        and baseline_action_type == candidate_action_type
        and baseline_target
        and candidate_target
        and baseline_target != candidate_target
    )
    output: dict[str, Any] = {field: row.get(field, "") for field in CORE_FIELDS}
    output.update(
        {
            "source_family": source_family,
            "source_path": str(source_path),
            "source_row_index": row_index,
            "source_policy_label": row.get("source_policy_label", ""),
            "source_row_id": first_nonempty(row.get("source_row_id"), row.get("row_id")),
            "run_label": run_label,
            "row_id": row.get("row_id", ""),
            "episode": row.get("episode", ""),
            "step": row.get("step", ""),
            "step_bucket": first_nonempty(row.get("step_bucket"), local_step_bucket(row.get("step"))),
            "agent": row.get("agent", ""),
            "baseline_intent": baseline_intent,
            "candidate_intent": candidate_intent,
            "intent_transition": intent_transition,
            "baseline_action_type": baseline_action_type,
            "candidate_action_type": candidate_action_type,
            "action_type_transition": action_type_transition,
            "baseline_action_label": baseline_action_label,
            "candidate_action_label": candidate_action_label,
            "baseline_target": baseline_target,
            "candidate_target": candidate_target,
            "candidate_rank": first_nonempty(row.get("candidate_rank"), row.get("candidate_selected_candidate_rank")),
            "candidate_rank_bucket": row.get("candidate_rank_bucket", ""),
            "score_delta_bucket": row.get("score_delta_bucket", ""),
            "candidate_minus_baseline_adjusted_score": row.get("candidate_minus_baseline_adjusted_score", ""),
            "candidate_policy_score": row.get("candidate_policy_score", ""),
            "candidate_gap_to_top_score": row.get("candidate_gap_to_top_score", ""),
            "candidate_gap_to_top_bucket": row.get("candidate_gap_to_top_bucket", ""),
            "candidate_target_kind": first_nonempty(row.get("candidate_target_kind"), candidate_meta["kind"]),
            "candidate_target_role": first_nonempty(row.get("candidate_target_role"), candidate_meta["role"]),
            "candidate_target_subnet": first_nonempty(row.get("candidate_target_subnet"), candidate_meta["subnet"]),
            "target_role_transition": first_nonempty(
                row.get("target_role_transition"),
                inferred_role_transition(baseline_meta["role"], candidate_meta["role"]),
            ),
            "same_target_subnet": first_nonempty(
                row.get("same_target_subnet"),
                inferred_same_subnet(baseline_meta["subnet"], candidate_meta["subnet"]),
            ),
            "single_intervention_label": label,
            "single_intervention_return_delta": floatish(row.get("single_intervention_return_delta"), 0.0),
            "causal_evidence_quality": row.get("causal_evidence_quality", ""),
            "target_action_valid": int(target_action_valid),
            "intervention_applied": int(intervention_applied),
            "fallback_after_target": fallback,
            "intervention_invalid_action_rate": invalid_rate,
            "intervention_preference_block_violation_rate": pref_rate,
            "intervention_traffic_control_action_rate": traffic_rate,
            "transition": transition,
            "evidence_clean": evidence_clean,
            "gate_clean": gate_clean,
            "target_only_candidate": target_only_candidate,
            "candidate_is_traffic_control": candidate_is_traffic,
        }
    )
    for key in (
        "intent_margin_bucket",
        "intent_prob_gap_bucket",
        "intent_tiebreak_reason",
        "candidate_score_bucket",
        "candidate_target_priority_bucket",
        "candidate_target_responsible_bucket",
    ):
        output[key] = row.get(key, "")
    return output


def summarize_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    summary = []
    for group_name, fields in SUMMARY_GROUPS.items():
        grouped: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            key = tuple(str(row.get(field, "")) for field in fields) if fields else ("overall",)
            grouped[key].append(row)
        for key, group_rows in sorted(grouped.items()):
            summary.append(summary_row(group_name, "|".join(key), group_rows))
    return summary


def build_gate_candidates(
    rows: list[dict[str, Any]],
    *,
    min_helpful_rows: int,
    min_helpful_run_labels: int,
    min_distinct_transitions: int,
    min_distinct_targets: int,
) -> list[dict[str, Any]]:
    candidates: list[dict[str, Any]] = []
    for profile_family, fields in PROFILE_GROUPS.items():
        grouped: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            key = tuple(str(row.get(field, "")) for field in fields)
            if not any(key):
                continue
            grouped[key].append(row)
        for key, group_rows in grouped.items():
            stats = profile_stats(group_rows)
            if stats["helpful_rows"] < min_helpful_rows or stats["harmful_rows"] > 0:
                continue
            if stats["dirty_rows"] > 0 or stats["gate_unclean_rows"] > 0:
                continue
            rating = evidence_rating(
                stats,
                min_helpful_run_labels=min_helpful_run_labels,
                min_distinct_transitions=min_distinct_transitions,
                min_distinct_targets=min_distinct_targets,
            )
            if rating == "D":
                continue
            candidates.append(
                {
                    "profile_family": profile_family,
                    "profile_fields": "|".join(fields),
                    "profile_key": "|".join(key),
                    "evidence_rating": rating,
                    "deployment_recommendation": deployment_recommendation(rating, stats),
                    **stats,
                    "example_transition": first_nonempty(group_rows[0].get("transition")),
                    "example_candidate_target": first_nonempty(group_rows[0].get("candidate_target")),
                }
            )
    return sorted(
        candidates,
        key=lambda row: (
            {"A": 0, "B": 1, "C": 2}.get(str(row["evidence_rating"]), 9),
            -int(row["helpful_rows"]),
            -int(row["total_rows"]),
            str(row["profile_family"]),
            str(row["profile_key"]),
        ),
    )


def summary_row(group: str, value: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    stats = profile_stats(rows)
    return {
        "group": group,
        "value": value,
        **stats,
    }


def profile_stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    labels = Counter(str(row.get("single_intervention_label", "")) for row in rows)
    deltas = [floatish(row.get("single_intervention_return_delta"), 0.0) for row in rows]
    helpful_rows = labels.get("helpful", 0)
    harmful_rows = labels.get("harmful", 0)
    neutral_rows = labels.get("neutral", 0)
    run_labels = {str(row.get("run_label", "")) for row in rows if row.get("run_label", "") != ""}
    helpful_run_labels = {
        str(row.get("run_label", ""))
        for row in rows
        if row.get("single_intervention_label") == "helpful" and row.get("run_label", "") != ""
    }
    source_families = {str(row.get("source_family", "")) for row in rows if row.get("source_family", "") != ""}
    transitions = {str(row.get("transition", "")) for row in rows if row.get("transition", "") != ""}
    candidate_targets = {str(row.get("candidate_target", "")) for row in rows if row.get("candidate_target", "") != ""}
    agents = {str(row.get("agent", "")) for row in rows if row.get("agent", "") != ""}
    return {
        "total_rows": len(rows),
        "clean_rows": sum(int_float(row.get("evidence_clean"), 0) for row in rows),
        "dirty_rows": sum(1 for row in rows if int_float(row.get("evidence_clean"), 0) != 1),
        "gate_clean_rows": sum(int_float(row.get("gate_clean"), 0) for row in rows),
        "gate_unclean_rows": sum(1 for row in rows if int_float(row.get("gate_clean"), 0) != 1),
        "helpful_rows": helpful_rows,
        "harmful_rows": harmful_rows,
        "neutral_rows": neutral_rows,
        "unknown_label_rows": len(rows) - helpful_rows - harmful_rows - neutral_rows,
        "mean_return_delta": round(mean(deltas), 6) if deltas else 0.0,
        "min_return_delta": round(min(deltas), 6) if deltas else 0.0,
        "max_return_delta": round(max(deltas), 6) if deltas else 0.0,
        "invalid_rows": sum(1 for row in rows if floatish(row.get("intervention_invalid_action_rate"), 0.0) > 0.0),
        "preference_violation_rows": sum(
            1 for row in rows if floatish(row.get("intervention_preference_block_violation_rate"), 0.0) > 0.0
        ),
        "traffic_control_rows": sum(int_float(row.get("candidate_is_traffic_control"), 0) for row in rows),
        "fallback_rows": sum(1 for row in rows if int_float(row.get("fallback_after_target"), 0) > 0),
        "target_only_rows": sum(int_float(row.get("target_only_candidate"), 0) for row in rows),
        "distinct_run_labels": len(run_labels),
        "helpful_run_labels": len(helpful_run_labels),
        "distinct_source_families": len(source_families),
        "distinct_transitions": len(transitions),
        "distinct_candidate_targets": len(candidate_targets),
        "distinct_agents": len(agents),
    }


def evidence_rating(
    stats: dict[str, Any],
    *,
    min_helpful_run_labels: int,
    min_distinct_transitions: int,
    min_distinct_targets: int,
) -> str:
    broad_state_support = (
        int(stats["distinct_transitions"]) >= min_distinct_transitions
        or int(stats["distinct_candidate_targets"]) >= min_distinct_targets
    )
    cross_run_support = int(stats["helpful_run_labels"]) >= min_helpful_run_labels
    cross_family_support = int(stats["distinct_source_families"]) >= 2
    if cross_run_support and cross_family_support and broad_state_support:
        return "A"
    if cross_run_support and broad_state_support:
        return "B"
    if int(stats["helpful_rows"]) > 0 and int(stats["harmful_rows"]) == 0:
        return "C"
    return "D"


def deployment_recommendation(rating: str, stats: dict[str, Any]) -> str:
    if rating == "A" and int(stats["traffic_control_rows"]) == 0:
        return "eligible_for_tiny_closed_loop_smoke_after_manual_review"
    if rating in {"A", "B"}:
        return "eligible_for_single_intervention_only"
    return "source_local_exact_clue_hold"


def write_outputs(
    out_dir: Path,
    config: dict[str, Any],
    rows: list[dict[str, Any]],
    summary: list[dict[str, Any]],
    gate_candidates: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_csv(out_dir / "m14_evidence_rows.csv", rows)
    write_csv(out_dir / "m14_evidence_summary.csv", summary)
    write_csv(out_dir / "m14_evidence_gate_candidates.csv", gate_candidates)
    write_audit(out_dir / "m14_evidence_audit.md", config, summary, gate_candidates)


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_audit(
    path: Path,
    config: dict[str, Any],
    summary: list[dict[str, Any]],
    gate_candidates: list[dict[str, Any]],
) -> None:
    overall = next((row for row in summary if row["group"] == "overall"), {})
    rating_counts = Counter(row["evidence_rating"] for row in gate_candidates)
    lines = [
        "# M14 Evidence Dataset Audit",
        "",
        "## Scope",
        "",
        "This is an offline-only M14 evidence aggregation. It reads existing CSV artifacts and does not train, evaluate, or interact with CAGE4.",
        "",
        "## Inputs",
        "",
    ]
    for item in config["inputs"]:
        lines.append(f"- `{item['source_family']}`: `{item['csv_path']}` ({item['rows']} rows)")
    lines.extend(
        [
            "",
            "## Overall Evidence",
            "",
            f"- rows: {overall.get('total_rows', 0)}",
            f"- clean/gate-clean rows: {overall.get('clean_rows', 0)} / {overall.get('gate_clean_rows', 0)}",
            f"- helpful/harmful/neutral: {overall.get('helpful_rows', 0)} / {overall.get('harmful_rows', 0)} / {overall.get('neutral_rows', 0)}",
            f"- mean return delta: {overall.get('mean_return_delta', 0.0)}",
            f"- distinct run labels/source families: {overall.get('distinct_run_labels', 0)} / {overall.get('distinct_source_families', 0)}",
            "",
            "## Gate Candidate Ratings",
            "",
            f"- A: {rating_counts.get('A', 0)}",
            f"- B: {rating_counts.get('B', 0)}",
            f"- C: {rating_counts.get('C', 0)}",
            "",
            "A/B candidates are the only ones that may justify single-intervention or tiny closed-loop follow-up. C candidates remain source-local clues and must not be deployed as actor/action-head evidence.",
            "",
            "## Top Candidates",
            "",
        ]
    )
    if gate_candidates:
        lines.append("| rating | profile_family | rows | helpful | neutral | transitions | targets | recommendation | example |")
        lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |")
        for row in gate_candidates[:20]:
            lines.append(
                "| {rating} | {family} | {rows} | {helpful} | {neutral} | {transitions} | {targets} | {recommendation} | `{example}` |".format(
                    rating=row["evidence_rating"],
                    family=row["profile_family"],
                    rows=row["total_rows"],
                    helpful=row["helpful_rows"],
                    neutral=row["neutral_rows"],
                    transitions=row["distinct_transitions"],
                    targets=row["distinct_candidate_targets"],
                    recommendation=row["deployment_recommendation"],
                    example=row["profile_key"],
                )
            )
    else:
        lines.append("No clean positive gate candidates were found.")
    lines.extend(
        [
            "",
            "## M14 Evidence Decision",
            "",
            decision_text(gate_candidates),
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def decision_text(gate_candidates: list[dict[str, Any]]) -> str:
    if any(row["evidence_rating"] in {"A", "B"} for row in gate_candidates):
        return (
            "The M14 offline evidence audit found at least one A/B candidate. The next allowed step is a manual profile audit "
            "followed by single-intervention replay only; no training or leaderboard evaluation is justified yet."
        )
    if gate_candidates:
        return (
            "The M14 offline evidence audit found only C-rated source-local clues. They are useful for diagnosis but do not justify "
            "closed-loop deployment, actor integration, or large-scale evaluation."
        )
    return (
        "The M14 offline evidence audit found no clean positive gate candidates. Continue with harmful-risk suppressor analysis or stop "
        "the positive evidence-gate branch."
    )


def first_nonempty(*values: Any) -> str:
    for value in values:
        if value is None:
            continue
        text = str(value)
        if text != "":
            return text
    return ""


def boolish(value: Any) -> bool:
    text = str(value).strip().lower()
    return text in {"1", "1.0", "true", "yes", "y"}


def floatish(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or str(value) == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def int_float(value: Any, default: int = 0) -> int:
    try:
        if value is None or str(value) == "":
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def target_from_action_label(action_type: str, action_label: str) -> str:
    if not action_label or action_type in {"Monitor", "Sleep"}:
        return ""
    prefix = f"{action_type} "
    if action_label.startswith(prefix):
        return action_label[len(prefix) :].strip()
    parts = action_label.split(maxsplit=1)
    if len(parts) == 2 and parts[0] == action_type:
        return parts[1].strip()
    return ""


def target_metadata(target: str) -> dict[str, str]:
    if not target:
        return {"kind": "", "role": "", "subnet": "", "index": ""}
    if target.endswith("_subnet"):
        return {"kind": "subnet", "role": "subnet", "subnet": target, "index": ""}
    role_markers = (
        ("server_host", "_server_host_"),
        ("user_host", "_user_host_"),
        ("router", "_router_"),
        ("host", "_host_"),
    )
    for role, marker in role_markers:
        if marker not in target:
            continue
        subnet, index = target.split(marker, 1)
        if not subnet.endswith("_subnet"):
            subnet = f"{subnet}_subnet"
        return {"kind": "host", "role": role, "subnet": subnet, "index": index}
    return {"kind": "entity", "role": "", "subnet": "", "index": ""}


def inferred_role_transition(baseline_role: str, candidate_role: str) -> str:
    if not baseline_role and not candidate_role:
        return ""
    return f"{baseline_role}->{candidate_role}"


def inferred_same_subnet(baseline_subnet: str, candidate_subnet: str) -> str:
    if not baseline_subnet or not candidate_subnet:
        return ""
    return int(baseline_subnet == candidate_subnet)


def local_step_bucket(value: Any) -> str:
    step = int_float(value, -1)
    if step < 0:
        return ""
    if step < 20:
        return "000_019"
    if step < 50:
        return "020_049"
    if step < 100:
        return "050_099"
    if step < 250:
        return "100_249"
    return "250_plus"


if __name__ == "__main__":
    raise SystemExit(main())
