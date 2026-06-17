from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


SUMMARY_GROUPS = (
    "overall",
    "candidate_action_type",
    "target_role_transition",
    "candidate_rank_bucket",
    "score_delta_bucket",
    "same_target_subnet",
    "transition",
)


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def label_dirs(value: str) -> tuple[str, Path, Path]:
    if "=" not in value or ":" not in value:
        raise argparse.ArgumentTypeError("Expected LABEL=REPLACEMENT_DIR:SINGLE_REPLAY_DIR")
    label, paths = value.split("=", 1)
    replacement_dir, replay_dir = paths.split(":", 1)
    label = label.strip()
    if not label:
        raise argparse.ArgumentTypeError("LABEL cannot be empty")
    return label, Path(replacement_dir), Path(replay_dir)


def build_outcome_rows(inputs: list[tuple[str, list[dict[str, str]], list[dict[str, str]]]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for run_label, replacement_rows, single_rows in inputs:
        for single in single_rows:
            row_id = int(_float(single.get("row_id", ""), -1))
            if row_id < 0 or row_id >= len(replacement_rows):
                continue
            replacement = replacement_rows[row_id]
            rows.append(_outcome_row(run_label, row_id, replacement, single))
    return rows


def summarize_outcomes(rows: list[dict[str, Any]], *, label: str) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    grouped["overall:overall"] = rows
    for row in rows:
        for group in SUMMARY_GROUPS:
            if group == "overall":
                continue
            key = _group_value(row, group)
            grouped[f"{group}:{key}"].append(row)
    summary = []
    for group_key, group_rows in sorted(grouped.items(), key=_summary_sort_key):
        group_name, group_value = group_key.split(":", 1)
        summary.append(_summary_row(label, group_name, group_value, group_rows))
    return summary


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    rows: list[dict[str, Any]],
    summary: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _write_csv(out_dir / "policy_candidate_outcome_rows.csv", rows)
    _write_csv(out_dir / "policy_candidate_outcome_summary.csv", summary)
    _write_csv(
        out_dir / "policy_candidate_helpful_replacement_rows.csv",
        [_replacement_compatible_row(row) for row in rows if row["single_intervention_label"] == "helpful"],
    )
    _write_csv(
        out_dir / "policy_candidate_clean_positive_profile_replacement_rows.csv",
        [_replacement_compatible_row(row) for row in _clean_positive_profile_rows(rows)],
    )
    _write_report(out_dir / "policy_candidate_outcome_audit.md", config, summary, rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Summarize policy-candidate replacement outcomes by target/rank profile.")
    parser.add_argument("--input", action="append", required=True, type=label_dirs, help="LABEL=REPLACEMENT_DIR:SINGLE_REPLAY_DIR")
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="policy_candidate_outcomes")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    loaded = []
    config_inputs = []
    for run_label, replacement_dir, replay_dir in args.input:
        replacement_rows = load_csv(replacement_dir / "policy_candidate_replacement_rows.csv")
        single_rows = load_csv(replay_dir / "single_intervention_rows.csv")
        loaded.append((run_label, replacement_rows, single_rows))
        config_inputs.append(
            {
                "label": run_label,
                "replacement_dir": str(replacement_dir),
                "single_replay_dir": str(replay_dir),
                "replacement_rows": len(replacement_rows),
                "single_rows": len(single_rows),
            }
        )
    rows = build_outcome_rows(loaded)
    summary = summarize_outcomes(rows, label=args.label)
    config = {
        "label": args.label,
        "inputs": config_inputs,
        "rows": len(rows),
        "command": " ".join(sys.argv),
    }
    write_outputs(args.out_dir, config=config, rows=rows, summary=summary)
    overall = next(row for row in summary if row["group"] == "overall")
    print(json.dumps(overall, sort_keys=True))
    return 0


def _outcome_row(
    run_label: str,
    row_id: int,
    replacement: dict[str, str],
    single: dict[str, str],
) -> dict[str, Any]:
    baseline_action_type = replacement.get("baseline_action_type", single.get("baseline_action_type", ""))
    candidate_action_type = replacement.get("candidate_action_type", single.get("candidate_action_type", ""))
    baseline_action_label = replacement.get("baseline_action_label", single.get("baseline_action_label", ""))
    candidate_action_label = replacement.get("candidate_action_label", single.get("candidate_action_label", ""))
    return {
        "run_label": run_label,
        "row_id": row_id,
        "episode": replacement.get("episode", single.get("episode", "")),
        "step": replacement.get("step", single.get("step", "")),
        "agent": replacement.get("agent", single.get("agent", "")),
        "baseline_intent": replacement.get("baseline_intent", single.get("baseline_intent", "")),
        "candidate_intent": replacement.get("candidate_intent", single.get("candidate_intent", "")),
        "baseline_action_type": baseline_action_type,
        "candidate_action_type": candidate_action_type,
        "baseline_action_label": baseline_action_label,
        "candidate_action_label": candidate_action_label,
        "baseline_target": replacement.get("baseline_target", _target_from_label(baseline_action_type, baseline_action_label)),
        "candidate_target": replacement.get("candidate_target", _target_from_label(candidate_action_type, candidate_action_label)),
        "candidate_rank": replacement.get("candidate_rank", ""),
        "candidate_action_index": replacement.get("candidate_action_index", ""),
        "candidate_rank_bucket": replacement.get("candidate_rank_bucket", ""),
        "score_delta_bucket": replacement.get("score_delta_bucket", ""),
        "candidate_minus_baseline_adjusted_score": replacement.get("candidate_minus_baseline_adjusted_score", ""),
        "target_role_transition": replacement.get("target_role_transition", ""),
        "same_target_subnet": replacement.get("same_target_subnet", ""),
        "single_intervention_label": single.get("single_intervention_label", ""),
        "single_intervention_return_delta": _float(single.get("single_intervention_return_delta", 0.0)),
        "causal_evidence_quality": single.get("causal_evidence_quality", ""),
        "target_action_valid": single.get("target_action_valid", ""),
        "intervention_applied": single.get("intervention_applied", ""),
        "fallback_after_target": int(_float(single.get("fallback_after_target", 0), 0)),
        "intervention_invalid_action_rate": _float(single.get("intervention_invalid_action_rate", 0.0)),
        "intervention_preference_block_violation_rate": _float(
            single.get("intervention_preference_block_violation_rate", 0.0)
        ),
        "intervention_traffic_control_action_rate": _float(
            single.get("intervention_traffic_control_action_rate", 0.0)
        ),
        "transition": f"{baseline_action_label}->{candidate_action_label}",
    }


def _clean_positive_profile_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_transition: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        by_transition[str(row.get("transition", ""))].append(row)
    positive_transitions = {
        transition
        for transition, transition_rows in by_transition.items()
        if any(row["single_intervention_label"] == "helpful" for row in transition_rows)
        and not any(row["single_intervention_label"] == "harmful" for row in transition_rows)
        and all(row["causal_evidence_quality"] == "clean" for row in transition_rows)
    }
    return [row for row in rows if str(row.get("transition", "")) in positive_transitions]


def _replacement_compatible_row(row: dict[str, Any]) -> dict[str, Any]:
    return {
        "label": row.get("run_label", ""),
        "episode": row.get("episode", ""),
        "step": row.get("step", ""),
        "agent": row.get("agent", ""),
        "baseline_intent": row.get("baseline_intent", ""),
        "candidate_intent": row.get("candidate_intent", ""),
        "baseline_action_type": row.get("baseline_action_type", ""),
        "candidate_action_type": row.get("candidate_action_type", ""),
        "baseline_action_label": row.get("baseline_action_label", ""),
        "candidate_action_label": row.get("candidate_action_label", ""),
        "baseline_target": row.get("baseline_target", ""),
        "candidate_target": row.get("candidate_target", ""),
        "candidate_action_index": row.get("candidate_action_index", ""),
        "candidate_rank": row.get("candidate_rank", ""),
        "candidate_rank_bucket": row.get("candidate_rank_bucket", ""),
        "score_delta_bucket": row.get("score_delta_bucket", ""),
        "candidate_minus_baseline_adjusted_score": row.get("candidate_minus_baseline_adjusted_score", ""),
        "target_role_transition": row.get("target_role_transition", ""),
        "same_target_subnet": row.get("same_target_subnet", ""),
        "episode_return_delta": row.get("single_intervention_return_delta", ""),
        "replacement_cost_label": row.get("single_intervention_label", ""),
        "replacement_attribution_confidence": "policy_candidate_single_intervention",
        "candidate_source": "policy_candidate_outcome_profile",
        "source_run_label": row.get("run_label", ""),
        "source_row_id": row.get("row_id", ""),
    }


def _summary_row(label: str, group: str, group_value: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    helpful = [row for row in rows if row["single_intervention_label"] == "helpful"]
    harmful = [row for row in rows if row["single_intervention_label"] == "harmful"]
    neutral = [row for row in rows if row["single_intervention_label"] == "neutral"]
    unavailable = [row for row in rows if row["single_intervention_label"] == "unavailable"]
    clean = [row for row in rows if row["causal_evidence_quality"] == "clean"]
    deltas = [_float(row.get("single_intervention_return_delta", 0.0)) for row in rows]
    return {
        "label": label,
        "group": group,
        "group_value": group_value,
        "rows": len(rows),
        "clean_rows": len(clean),
        "helpful_rows": len(helpful),
        "harmful_rows": len(harmful),
        "neutral_rows": len(neutral),
        "unavailable_rows": len(unavailable),
        "mean_return_delta": _mean(deltas),
        "min_return_delta": min(deltas) if deltas else 0.0,
        "max_return_delta": max(deltas) if deltas else 0.0,
        "fallback_after_target_rows": sum(int(row.get("fallback_after_target", 0) > 0) for row in rows),
        "max_invalid_action_rate": max((_float(row.get("intervention_invalid_action_rate", 0.0)) for row in rows), default=0.0),
        "max_preference_block_violation_rate": max(
            (_float(row.get("intervention_preference_block_violation_rate", 0.0)) for row in rows),
            default=0.0,
        ),
        "top_helpful_transitions": _top_transitions(helpful),
        "top_harmful_transitions": _top_transitions(harmful),
        "reading": _reading(len(helpful), len(harmful), len(clean), len(rows)),
    }


def _group_value(row: dict[str, Any], group: str) -> str:
    if group == "transition":
        return str(row.get("transition", ""))
    return str(row.get(group, ""))


def _reading(helpful: int, harmful: int, clean: int, rows: int) -> str:
    if rows == 0:
        return "no_rows"
    if clean < rows:
        return "contains_unclean_rows"
    if helpful > 0 and harmful == 0:
        return "clean_positive_profile"
    if helpful > 0 and harmful > 0:
        return "mixed_helpful_harmful_profile"
    if harmful > 0:
        return "harmful_or_neutral_only"
    return "clean_neutral_only"


def _summary_sort_key(item: tuple[str, list[dict[str, Any]]]) -> tuple[int, str, int]:
    group_key, rows = item
    if group_key == "overall:overall":
        return (0, group_key, 0)
    return (1, group_key, -len(rows))


def _top_transitions(rows: list[dict[str, Any]], limit: int = 5) -> str:
    counts = Counter(str(row.get("transition", "")) for row in rows)
    return ";".join(f"{transition}:{count}" for transition, count in counts.most_common(limit))


def _target_from_label(action_type: str, label: str) -> str:
    prefix = f"{action_type} "
    return label[len(prefix) :] if action_type and label.startswith(prefix) else ""


def _float(value: Any, default: float = 0.0) -> float:
    try:
        if value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _mean(values: list[float]) -> float:
    return 0.0 if not values else sum(values) / len(values)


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
    summary: list[dict[str, Any]],
    rows: list[dict[str, Any]],
) -> None:
    overall = next((row for row in summary if row["group"] == "overall"), {})
    helpful = [row for row in rows if row["single_intervention_label"] == "helpful"]
    harmful = [row for row in rows if row["single_intervention_label"] == "harmful"]
    lines = [
        "# Policy Candidate Outcome Audit",
        "",
        "This audit joins policy-candidate replacement metadata with single-intervention replay outcomes.",
        "",
        "## Overall",
        "",
        f"- rows: `{overall.get('rows', 0)}`",
        f"- clean rows: `{overall.get('clean_rows', 0)}`",
        f"- helpful / harmful / neutral: `{overall.get('helpful_rows', 0)}` / `{overall.get('harmful_rows', 0)}` / `{overall.get('neutral_rows', 0)}`",
        f"- mean delta: `{overall.get('mean_return_delta', 0.0):.6f}`",
        f"- reading: `{overall.get('reading', '')}`",
        "",
        "## Helpful Examples",
        "",
    ]
    for row in helpful[:10]:
        lines.append(
            "- "
            f"{row['run_label']} e{row['episode']} s{row['step']} "
            f"`{row['baseline_action_label']}` -> `{row['candidate_action_label']}` "
            f"delta `{row['single_intervention_return_delta']}` rank `{row['candidate_rank']}`"
        )
    if not helpful:
        lines.append("- none")
    lines.extend(["", "## Harmful Profiles", ""])
    counts = Counter(str(row.get("transition", "")) for row in harmful)
    for transition, count in counts.most_common(10):
        lines.append(f"- `{transition}`: `{count}`")
    if not harmful:
        lines.append("- none")
    lines.extend(["", "## Inputs", ""])
    for item in config["inputs"]:
        lines.append(
            "- "
            f"{item['label']}: replacements `{item['replacement_rows']}`, single rows `{item['single_rows']}`"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
