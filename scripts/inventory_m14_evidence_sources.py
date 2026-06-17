from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from statistics import mean
from typing import Any


SUPPORTED_FILENAMES = {
    "policy_action_candidate_context_rows.csv",
    "policy_checkpoint_outcome_rows.csv",
    "policy_candidate_outcome_rows.csv",
    "single_intervention_rows.csv",
}

OUTPUT_FIELDS = (
    "path",
    "filename",
    "source_tag",
    "rows",
    "helpful_rows",
    "harmful_rows",
    "neutral_rows",
    "unknown_label_rows",
    "mean_return_delta",
    "min_return_delta",
    "max_return_delta",
    "distinct_run_labels",
    "distinct_source_policy_labels",
    "has_context_fields",
    "has_entity_fields",
    "has_candidate_fields",
    "has_clean_quality_field",
    "quality_clean_rows",
    "gate_clean_like_rows",
    "evidence_source_class",
    "m14_action",
    "no_go_reasons",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Inventory existing CSV evidence sources that may be considered by M14."
    )
    parser.add_argument("--runs-dir", default=Path("runs"), type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m14_evidence_source_inventory")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    csv_paths = sorted(path for path in args.runs_dir.rglob("*.csv") if path.name in SUPPORTED_FILENAMES)
    rows = [summarize_source(path) for path in csv_paths]
    config = {
        "label": args.label,
        "runs_dir": str(args.runs_dir),
        "supported_filenames": sorted(SUPPORTED_FILENAMES),
        "candidate_files": len(csv_paths),
        "command": " ".join(sys.argv),
    }
    write_outputs(args.out_dir, config, rows)
    print(
        json.dumps(
            {
                "candidate_files": len(rows),
                "source_classes": dict(Counter(row["evidence_source_class"] for row in rows)),
                "m14_actions": dict(Counter(row["m14_action"] for row in rows)),
                "clean_helpful_candidate_files": sum(
                    1 for row in rows if row["evidence_source_class"] == "clean_helpful_source"
                ),
            },
            sort_keys=True,
        )
    )
    return 0


def summarize_source(path: Path) -> dict[str, Any]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        rows = list(reader)
        fields = set(reader.fieldnames or [])

    labels = Counter(normalized_label(row) for row in rows)
    deltas = [floatish(row.get("single_intervention_return_delta"), None) for row in rows]
    deltas = [value for value in deltas if value is not None]
    quality_clean_rows = sum(1 for row in rows if str(row.get("causal_evidence_quality", "")).lower() == "clean")
    gate_clean_like_rows = sum(1 for row in rows if gate_clean_like(row))
    source_class, action, reasons = classify_source(path, rows, labels)
    return {
        "path": str(path),
        "filename": path.name,
        "source_tag": path.parent.name,
        "rows": len(rows),
        "helpful_rows": labels["helpful"],
        "harmful_rows": labels["harmful"],
        "neutral_rows": labels["neutral"],
        "unknown_label_rows": len(rows) - labels["helpful"] - labels["harmful"] - labels["neutral"],
        "mean_return_delta": round(mean(deltas), 6) if deltas else "",
        "min_return_delta": round(min(deltas), 6) if deltas else "",
        "max_return_delta": round(max(deltas), 6) if deltas else "",
        "distinct_run_labels": len(value_set(rows, "run_label") | value_set(rows, "label")),
        "distinct_source_policy_labels": len(value_set(rows, "source_policy_label")),
        "has_context_fields": int(bool(fields & context_fields())),
        "has_entity_fields": int(bool(fields & entity_fields())),
        "has_candidate_fields": int(bool(fields & candidate_fields())),
        "has_clean_quality_field": int("causal_evidence_quality" in fields),
        "quality_clean_rows": quality_clean_rows,
        "gate_clean_like_rows": gate_clean_like_rows,
        "evidence_source_class": source_class,
        "m14_action": action,
        "no_go_reasons": "|".join(reasons),
    }


def classify_source(path: Path, rows: list[dict[str, str]], labels: Counter[str]) -> tuple[str, str, list[str]]:
    helpful = labels["helpful"]
    harmful = labels["harmful"]
    neutral = labels["neutral"]
    reasons: list[str] = []
    path_text = str(path)
    if len(rows) == 0:
        return "empty_source", "ignore_empty", ["empty_source"]
    if "seed703" in path_text:
        reasons.append("cross_train_seed_or_oracle_diagnostic")
    if is_current_m14_core_source(path):
        if harmful > 0:
            reasons.append("current_core_contains_harmful")
        return "current_m14_core_source", "already_audited_in_m14", reasons
    if is_likely_subset_or_raw_source(path):
        reasons.append("likely_subset_or_raw_component_of_existing_m14_source")
    if helpful == 0 and harmful == 0:
        reasons.append("no_helpful_signal")
        return "neutral_only_source", "do_not_expand_no_positive_signal", reasons
    if helpful == 0 and harmful > 0:
        reasons.append("no_helpful_signal")
        reasons.append("harmful_rows_present")
        return "harmful_or_neutral_only_source", "do_not_expand_negative_or_neutral_only", reasons
    if helpful > 0 and harmful > 0:
        reasons.append("harmful_rows_present")
        return "mixed_helpful_harmful_source", "do_not_expand_without_profile_gate", reasons
    reasons.append("needs_profile_gate_before_any_follow_up")
    return "clean_helpful_source", "candidate_for_offline_profile_gate_only", reasons


def is_current_m14_core_source(path: Path) -> bool:
    text = str(path)
    return (
        "m13_stage4_policy_checkpoint_outcome_labels_seed702_active_top10/policy_checkpoint_outcome_rows.csv" in text
        or "m13_stage5_single_intervention_default_seed702/single_intervention_rows.csv" in text
        or "m13_stage5_single_intervention_mission_seed702/single_intervention_rows.csv" in text
        or "m13_stage5_single_intervention_unseen_seed702/single_intervention_rows.csv" in text
    )


def is_likely_subset_or_raw_source(path: Path) -> bool:
    text = str(path)
    markers = (
        "policy_candidate_top10_all_outcome_profile_seed702",
        "policy_action_candidate_active_source",
        "policy_action_candidate_global",
        "policy_action_candidate_context_seed702_holdouts",
        "policy_action_candidate_entity_context",
        "policy_action_candidate_hetero_context",
        "policy_checkpoint_outcome_labels_seed702_active_only",
    )
    return any(marker in text for marker in markers)


def normalized_label(row: dict[str, str]) -> str:
    for key in ("single_intervention_label", "replacement_cost_label", "outcome_label"):
        value = row.get(key, "")
        if value:
            return value
    return ""


def gate_clean_like(row: dict[str, str]) -> bool:
    if str(row.get("causal_evidence_quality", "")).lower() not in {"", "clean"}:
        return False
    if row.get("target_action_valid", "") not in {"", "1", "1.0", "True", "true"}:
        return False
    if row.get("intervention_applied", "") not in {"", "1", "1.0", "True", "true"}:
        return False
    if floatish(row.get("fallback_after_target"), 0.0) not in (0.0, None):
        return False
    if floatish(row.get("intervention_invalid_action_rate"), 0.0) not in (0.0, None):
        return False
    if floatish(row.get("intervention_preference_block_violation_rate"), 0.0) not in (0.0, None):
        return False
    return True


def context_fields() -> set[str]:
    return {
        "relation_context_snapshot",
        "context_host_alert_bucket",
        "context_policy_blocked_bucket",
        "context_traffic_blocked_bucket",
        "context_mission_priority_bucket",
    }


def entity_fields() -> set[str]:
    return {
        "entity_state_snapshot",
        "entity_mission_phase_bucket",
        "entity_responsible_host_alert_bucket",
        "candidate_target_responsible_bucket",
    }


def candidate_fields() -> set[str]:
    return {
        "candidate_action_label",
        "candidate_selected_action_label",
        "candidate_target",
        "candidate_selected_target",
    }


def value_set(rows: list[dict[str, str]], key: str) -> set[str]:
    return {str(row.get(key, "")) for row in rows if row.get(key, "")}


def floatish(value: Any, default: float | None = 0.0) -> float | None:
    try:
        if value is None or str(value) == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def write_outputs(out_dir: Path, config: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_csv(out_dir / "m14_evidence_source_inventory.csv", rows)
    write_audit(out_dir / "m14_evidence_source_inventory_audit.md", config, rows)


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=OUTPUT_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_audit(path: Path, config: dict[str, Any], rows: list[dict[str, Any]]) -> None:
    source_classes = Counter(row["evidence_source_class"] for row in rows)
    actions = Counter(row["m14_action"] for row in rows)
    reasons = Counter()
    for row in rows:
        for reason in str(row["no_go_reasons"]).split("|"):
            if reason:
                reasons[reason] += 1
    helpful_sources = [row for row in rows if int(row["helpful_rows"]) > 0]
    clean_helpful_sources = [row for row in rows if row["evidence_source_class"] == "clean_helpful_source"]
    lines = [
        "# M14 Evidence Source Inventory Audit",
        "",
        "## Scope",
        "",
        "This is an offline-only inventory of existing CSV artifacts. It does not train, evaluate, replay, or interact with CAGE4.",
        "",
        "## Summary",
        "",
        f"- candidate files: {len(rows)}",
        f"- clean helpful candidate files: {len(clean_helpful_sources)}",
        f"- source classes: {dict(sorted(source_classes.items()))}",
        f"- M14 actions: {dict(sorted(actions.items()))}",
        "",
        "## Frequent Reasons",
        "",
    ]
    if reasons:
        for reason, count in reasons.most_common():
            lines.append(f"- {reason}: {count}")
    else:
        lines.append("- none")
    lines.extend(["", "## Helpful-Bearing Sources", ""])
    if helpful_sources:
        lines.append("| class | action | rows | helpful | harmful | neutral | mean delta | source | reasons |")
        lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |")
        for row in sorted(helpful_sources, key=lambda item: (-int(item["helpful_rows"]), int(item["harmful_rows"]), item["path"])):
            lines.append(
                "| {cls} | {action} | {rows} | {helpful} | {harmful} | {neutral} | {mean_delta} | `{source}` | {reasons} |".format(
                    cls=row["evidence_source_class"],
                    action=row["m14_action"],
                    rows=row["rows"],
                    helpful=row["helpful_rows"],
                    harmful=row["harmful_rows"],
                    neutral=row["neutral_rows"],
                    mean_delta=row["mean_return_delta"],
                    source=row["source_tag"],
                    reasons=row["no_go_reasons"] or "none",
                )
            )
    else:
        lines.append("No helpful-bearing source files were found.")
    lines.extend(["", "## M14 Inventory Decision", "", inventory_decision(clean_helpful_sources), ""])
    path.write_text("\n".join(lines), encoding="utf-8")


def inventory_decision(clean_helpful_sources: list[dict[str, Any]]) -> str:
    if clean_helpful_sources:
        return (
            "At least one file has helpful rows without harmful rows at file level. It may be considered for another offline profile-gate audit, "
            "but still does not justify environment interaction or closed-loop evaluation."
        )
    return (
        "No unused clean-helpful source file is available at file level. Existing helpful-bearing sources are either current M14 core evidence, "
        "likely raw/subset components, cross-seed diagnostics, or mixed helpful/harmful sources. Do not expand M14 into single-intervention, "
        "closed-loop, training, or leaderboard evaluation from this inventory."
    )


if __name__ == "__main__":
    raise SystemExit(main())
