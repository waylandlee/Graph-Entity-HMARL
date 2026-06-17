from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any, Callable


PROFILE_DEFINITIONS: tuple[tuple[str, tuple[str, ...], str], ...] = (
    ("exact_transition_global", ("transition",), "all"),
    ("source_exact_transition", ("source_family", "transition"), "all"),
    ("source_policy_exact_transition", ("source_policy_label", "transition"), "all"),
    ("action_type_target_role", ("action_type_transition", "candidate_target_role"), "all"),
    (
        "action_type_target_subnet",
        ("action_type_transition", "candidate_target_role", "candidate_target_subnet"),
        "all",
    ),
    (
        "ranked_target_context",
        (
            "action_type_transition",
            "candidate_target_role",
            "candidate_target_subnet",
            "candidate_rank_bucket",
            "candidate_gap_to_top_bucket",
        ),
        "all",
    ),
    (
        "relation_state_context",
        (
            "action_type_transition",
            "candidate_target_role",
            "context_host_alert_bucket",
            "context_policy_blocked_bucket",
            "context_traffic_blocked_bucket",
            "context_mission_priority_bucket",
        ),
        "all",
    ),
    (
        "entity_responsibility_context",
        (
            "action_type_transition",
            "candidate_target_role",
            "entity_mission_phase_bucket",
            "entity_responsible_host_alert_bucket",
            "candidate_target_responsible_bucket",
            "candidate_target_priority_bucket",
        ),
        "all",
    ),
    ("target_only_exact_transition", ("transition",), "target_only"),
    (
        "target_only_action_target_role",
        ("action_type_transition", "target_role_transition", "candidate_target_role"),
        "target_only",
    ),
    (
        "target_only_ranked_context",
        (
            "action_type_transition",
            "candidate_target_role",
            "candidate_target_subnet",
            "candidate_rank_bucket",
            "candidate_gap_to_top_bucket",
        ),
        "target_only",
    ),
)


OUTPUT_FIELDS = (
    "profile_family",
    "profile_filter",
    "profile_fields",
    "profile_key",
    "m14_gate_rating",
    "m14_gate_decision",
    "no_go_reasons",
    "eligible_for_target_only_selector",
    "total_rows",
    "helpful_rows",
    "harmful_rows",
    "neutral_rows",
    "unknown_label_rows",
    "mean_return_delta",
    "min_return_delta",
    "max_return_delta",
    "clean_rows",
    "dirty_rows",
    "gate_clean_rows",
    "gate_unclean_rows",
    "target_only_rows",
    "traffic_control_rows",
    "invalid_rows",
    "fallback_rows",
    "preference_violation_rows",
    "distinct_run_labels",
    "helpful_run_labels",
    "distinct_source_families",
    "helpful_source_families",
    "distinct_source_policy_labels",
    "distinct_agents",
    "distinct_transitions",
    "distinct_candidate_targets",
    "distinct_candidate_target_roles",
    "distinct_candidate_target_subnets",
    "example_transition",
    "example_candidate_target",
    "example_source_family",
    "example_source_policy_label",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit M14 positive gate profiles from offline evidence rows."
    )
    parser.add_argument("--evidence-rows", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m14_positive_gate_profile_audit")
    parser.add_argument("--min-helpful-rows", type=int, default=1)
    parser.add_argument("--min-helpful-run-labels", type=int, default=2)
    parser.add_argument("--min-distinct-transitions", type=int, default=2)
    parser.add_argument("--min-distinct-targets", type=int, default=2)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    rows = load_csv(args.evidence_rows)
    profile_rows = build_profiles(
        rows,
        min_helpful_rows=args.min_helpful_rows,
        min_helpful_run_labels=args.min_helpful_run_labels,
        min_distinct_transitions=args.min_distinct_transitions,
        min_distinct_targets=args.min_distinct_targets,
    )
    positive_rows = [row for row in profile_rows if int(row["helpful_rows"]) >= args.min_helpful_rows]
    promotable_rows = [row for row in positive_rows if row["m14_gate_rating"] in {"A", "B"}]
    target_selector_rows = [
        row
        for row in positive_rows
        if row["eligible_for_target_only_selector"] == "1" and row["m14_gate_rating"] in {"A", "B"}
    ]
    config = {
        "label": args.label,
        "evidence_rows": str(args.evidence_rows),
        "rows": len(rows),
        "profile_definitions": [
            {
                "profile_family": family,
                "profile_fields": list(fields),
                "profile_filter": filter_name,
            }
            for family, fields, filter_name in PROFILE_DEFINITIONS
        ],
        "min_helpful_rows": args.min_helpful_rows,
        "min_helpful_run_labels": args.min_helpful_run_labels,
        "min_distinct_transitions": args.min_distinct_transitions,
        "min_distinct_targets": args.min_distinct_targets,
        "command": " ".join(sys.argv),
    }
    write_outputs(args.out_dir, config, rows, profile_rows, positive_rows, promotable_rows, target_selector_rows)
    print(
        json.dumps(
            {
                "rows": len(rows),
                "profiles_with_helpful": len(positive_rows),
                "rating_counts": dict(Counter(row["m14_gate_rating"] for row in positive_rows)),
                "promotable_ab_profiles": len(promotable_rows),
                "target_only_ab_profiles": len(target_selector_rows),
            },
            sort_keys=True,
        )
    )
    return 0


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def build_profiles(
    rows: list[dict[str, str]],
    *,
    min_helpful_rows: int,
    min_helpful_run_labels: int,
    min_distinct_transitions: int,
    min_distinct_targets: int,
) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    filters = row_filters()
    for family, fields, filter_name in PROFILE_DEFINITIONS:
        filtered_rows = [row for row in rows if filters[filter_name](row)]
        grouped: dict[tuple[str, ...], list[dict[str, str]]] = defaultdict(list)
        for row in filtered_rows:
            key = tuple(str(row.get(field, "")) for field in fields)
            if not any(key):
                continue
            grouped[key].append(row)
        for key, group_rows in grouped.items():
            stats = profile_stats(group_rows)
            if stats["helpful_rows"] < min_helpful_rows:
                continue
            reasons = no_go_reasons(
                stats,
                min_helpful_run_labels=min_helpful_run_labels,
                min_distinct_transitions=min_distinct_transitions,
                min_distinct_targets=min_distinct_targets,
            )
            rating = gate_rating(stats, reasons)
            decision = gate_decision(rating, stats, reasons)
            output.append(
                {
                    "profile_family": family,
                    "profile_filter": filter_name,
                    "profile_fields": "|".join(fields),
                    "profile_key": "|".join(key),
                    "m14_gate_rating": rating,
                    "m14_gate_decision": decision,
                    "no_go_reasons": "|".join(reasons),
                    "eligible_for_target_only_selector": int(
                        int(stats["target_only_rows"]) == int(stats["total_rows"])
                        and int(stats["traffic_control_rows"]) == 0
                    ),
                    **stats,
                    "example_transition": first_nonempty(group_rows[0].get("transition")),
                    "example_candidate_target": first_nonempty(group_rows[0].get("candidate_target")),
                    "example_source_family": first_nonempty(group_rows[0].get("source_family")),
                    "example_source_policy_label": first_nonempty(group_rows[0].get("source_policy_label")),
                }
            )
    return sorted(output, key=profile_sort_key)


def row_filters() -> dict[str, Callable[[dict[str, str]], bool]]:
    return {
        "all": lambda row: True,
        "target_only": lambda row: int_float(row.get("target_only_candidate"), 0) == 1,
    }


def profile_stats(rows: list[dict[str, str]]) -> dict[str, Any]:
    labels = Counter(str(row.get("single_intervention_label", "")) for row in rows)
    deltas = [floatish(row.get("single_intervention_return_delta"), 0.0) for row in rows]
    helpful_rows = labels.get("helpful", 0)
    harmful_rows = labels.get("harmful", 0)
    neutral_rows = labels.get("neutral", 0)
    run_labels = value_set(rows, "run_label")
    helpful_run_labels = {
        str(row.get("run_label", ""))
        for row in rows
        if row.get("single_intervention_label") == "helpful" and row.get("run_label", "")
    }
    source_families = value_set(rows, "source_family")
    helpful_source_families = {
        str(row.get("source_family", ""))
        for row in rows
        if row.get("single_intervention_label") == "helpful" and row.get("source_family", "")
    }
    return {
        "total_rows": len(rows),
        "helpful_rows": helpful_rows,
        "harmful_rows": harmful_rows,
        "neutral_rows": neutral_rows,
        "unknown_label_rows": len(rows) - helpful_rows - harmful_rows - neutral_rows,
        "mean_return_delta": round(mean(deltas), 6) if deltas else 0.0,
        "min_return_delta": round(min(deltas), 6) if deltas else 0.0,
        "max_return_delta": round(max(deltas), 6) if deltas else 0.0,
        "clean_rows": sum(int_float(row.get("evidence_clean"), 0) for row in rows),
        "dirty_rows": sum(1 for row in rows if int_float(row.get("evidence_clean"), 0) != 1),
        "gate_clean_rows": sum(int_float(row.get("gate_clean"), 0) for row in rows),
        "gate_unclean_rows": sum(1 for row in rows if int_float(row.get("gate_clean"), 0) != 1),
        "target_only_rows": sum(int_float(row.get("target_only_candidate"), 0) for row in rows),
        "traffic_control_rows": sum(int_float(row.get("candidate_is_traffic_control"), 0) for row in rows),
        "invalid_rows": sum(1 for row in rows if floatish(row.get("intervention_invalid_action_rate"), 0.0) > 0.0),
        "fallback_rows": sum(1 for row in rows if int_float(row.get("fallback_after_target"), 0) > 0),
        "preference_violation_rows": sum(
            1 for row in rows if floatish(row.get("intervention_preference_block_violation_rate"), 0.0) > 0.0
        ),
        "distinct_run_labels": len(run_labels),
        "helpful_run_labels": len(helpful_run_labels),
        "distinct_source_families": len(source_families),
        "helpful_source_families": len(helpful_source_families),
        "distinct_source_policy_labels": len(value_set(rows, "source_policy_label")),
        "distinct_agents": len(value_set(rows, "agent")),
        "distinct_transitions": len(value_set(rows, "transition")),
        "distinct_candidate_targets": len(value_set(rows, "candidate_target")),
        "distinct_candidate_target_roles": len(value_set(rows, "candidate_target_role")),
        "distinct_candidate_target_subnets": len(value_set(rows, "candidate_target_subnet")),
    }


def no_go_reasons(
    stats: dict[str, Any],
    *,
    min_helpful_run_labels: int,
    min_distinct_transitions: int,
    min_distinct_targets: int,
) -> list[str]:
    reasons: list[str] = []
    if int(stats["harmful_rows"]) > 0:
        reasons.append("harmful_rows_present")
    if int(stats["dirty_rows"]) > 0 or int(stats["gate_unclean_rows"]) > 0:
        reasons.append("dirty_or_gate_unclean")
    if int(stats["traffic_control_rows"]) > 0:
        reasons.append("traffic_control_present")
    if int(stats["invalid_rows"]) > 0:
        reasons.append("invalid_action_present")
    if int(stats["fallback_rows"]) > 0:
        reasons.append("fallback_present")
    if int(stats["preference_violation_rows"]) > 0:
        reasons.append("preference_violation_present")
    if int(stats["helpful_run_labels"]) < min_helpful_run_labels:
        reasons.append("insufficient_helpful_run_labels")
    if (
        int(stats["distinct_transitions"]) < min_distinct_transitions
        and int(stats["distinct_candidate_targets"]) < min_distinct_targets
    ):
        reasons.append("insufficient_state_or_target_coverage")
    if int(stats["distinct_source_families"]) < 2:
        reasons.append("single_source_family")
    return reasons


def gate_rating(stats: dict[str, Any], reasons: list[str]) -> str:
    hard_blockers = {
        "harmful_rows_present",
        "dirty_or_gate_unclean",
        "traffic_control_present",
        "invalid_action_present",
        "fallback_present",
        "preference_violation_present",
    }
    if any(reason in hard_blockers for reason in reasons):
        return "D"
    if not reasons:
        return "A"
    soft_reasons = set(reasons)
    if soft_reasons <= {"single_source_family"}:
        return "B"
    return "C"


def gate_decision(rating: str, stats: dict[str, Any], reasons: list[str]) -> str:
    if rating == "A":
        return "eligible_for_manual_review_then_tiny_closed_loop_smoke"
    if rating == "B":
        return "eligible_for_single_intervention_replay_only"
    if rating == "C":
        if (
            int(stats["target_only_rows"]) == int(stats["total_rows"])
            and int(stats["harmful_rows"]) == 0
            and int(stats["dirty_rows"]) == 0
            and int(stats["gate_unclean_rows"]) == 0
        ):
            return "hold_exact_target_only_clue_no_runtime_gate"
        return "hold_source_local_or_undercovered_clue"
    if "harmful_rows_present" in reasons:
        return "no_go_mixed_or_harmful_profile"
    return "no_go_unclean_or_unsafe_profile"


def profile_sort_key(row: dict[str, Any]) -> tuple[Any, ...]:
    rank = {"A": 0, "B": 1, "C": 2, "D": 3}.get(str(row["m14_gate_rating"]), 9)
    return (
        rank,
        -int(row["helpful_rows"]),
        int(row["harmful_rows"]),
        -int(row["total_rows"]),
        str(row["profile_family"]),
        str(row["profile_key"]),
    )


def write_outputs(
    out_dir: Path,
    config: dict[str, Any],
    evidence_rows: list[dict[str, str]],
    profile_rows: list[dict[str, Any]],
    positive_rows: list[dict[str, Any]],
    promotable_rows: list[dict[str, Any]],
    target_selector_rows: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_csv(out_dir / "m14_positive_gate_profile_summary.csv", profile_rows, OUTPUT_FIELDS)
    write_csv(out_dir / "m14_positive_gate_promotable_candidates.csv", promotable_rows, OUTPUT_FIELDS)
    write_csv(out_dir / "m14_positive_gate_target_selector_candidates.csv", target_selector_rows, OUTPUT_FIELDS)
    write_audit(
        out_dir / "m14_positive_gate_audit.md",
        config,
        evidence_rows,
        positive_rows,
        promotable_rows,
        target_selector_rows,
    )


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: tuple[str, ...]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_audit(
    path: Path,
    config: dict[str, Any],
    evidence_rows: list[dict[str, str]],
    positive_rows: list[dict[str, Any]],
    promotable_rows: list[dict[str, Any]],
    target_selector_rows: list[dict[str, Any]],
) -> None:
    label_counts = Counter(row.get("single_intervention_label", "") for row in evidence_rows)
    rating_counts = Counter(row["m14_gate_rating"] for row in positive_rows)
    reason_counts = Counter()
    for row in positive_rows:
        for reason in str(row["no_go_reasons"]).split("|"):
            if reason:
                reason_counts[reason] += 1
    lines = [
        "# M14 Positive Gate Profile Audit",
        "",
        "## Scope",
        "",
        "This is an offline-only M14 positive-gate audit. It reads existing evidence rows and does not train, evaluate, or interact with CAGE4.",
        "",
        "## Inputs",
        "",
        f"- evidence rows: `{config['evidence_rows']}`",
        f"- rows: {config['rows']}",
        f"- helpful/harmful/neutral: {label_counts.get('helpful', 0)} / {label_counts.get('harmful', 0)} / {label_counts.get('neutral', 0)}",
        "",
        "## Profile Decision Summary",
        "",
        f"- profiles with helpful evidence: {len(positive_rows)}",
        f"- A/B promotable profiles: {len(promotable_rows)}",
        f"- A/B target-only selector profiles: {len(target_selector_rows)}",
        f"- rating counts: {dict(sorted(rating_counts.items()))}",
        "",
        "## Frequent No-Go Reasons",
        "",
    ]
    if reason_counts:
        for reason, count in reason_counts.most_common():
            lines.append(f"- {reason}: {count}")
    else:
        lines.append("- none")
    lines.extend(["", "## Top Helpful-Bearing Profiles", ""])
    if positive_rows:
        lines.append("| rating | decision | family | rows | helpful | harmful | neutral | runs | transitions | targets | reasons | example |")
        lines.append("| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |")
        for row in positive_rows[:20]:
            lines.append(
                "| {rating} | {decision} | {family} | {rows} | {helpful} | {harmful} | {neutral} | {runs} | {transitions} | {targets} | {reasons} | `{example}` |".format(
                    rating=row["m14_gate_rating"],
                    decision=row["m14_gate_decision"],
                    family=row["profile_family"],
                    rows=row["total_rows"],
                    helpful=row["helpful_rows"],
                    harmful=row["harmful_rows"],
                    neutral=row["neutral_rows"],
                    runs=row["helpful_run_labels"],
                    transitions=row["distinct_transitions"],
                    targets=row["distinct_candidate_targets"],
                    reasons=row["no_go_reasons"] or "none",
                    example=row["profile_key"],
                )
            )
    else:
        lines.append("No helpful-bearing positive profiles were found.")
    lines.extend(["", "## M14-3 Decision", "", decision_text(promotable_rows, target_selector_rows), ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def decision_text(promotable_rows: list[dict[str, Any]], target_selector_rows: list[dict[str, Any]]) -> str:
    if target_selector_rows:
        return (
            "At least one A/B target-only selector candidate exists. The next allowed step is manual review and single-intervention replay only."
        )
    if promotable_rows:
        return (
            "A/B positive profiles exist, but none are target-only selector candidates. Keep runtime deployment on hold and review intent-changing profiles manually."
        )
    return (
        "No A/B positive gate profile exists. M14 remains in offline diagnostic/hold state; do not run closed-loop smoke, training, or leaderboard evaluation."
    )


def value_set(rows: list[dict[str, str]], key: str) -> set[str]:
    return {str(row.get(key, "")) for row in rows if row.get(key, "")}


def first_nonempty(*values: Any) -> str:
    for value in values:
        if value is None:
            continue
        text = str(value)
        if text != "":
            return text
    return ""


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


if __name__ == "__main__":
    raise SystemExit(main())
