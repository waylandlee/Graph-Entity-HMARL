from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any


PROFILE_FAMILIES: dict[str, tuple[str, ...]] = {
    "exact_transition": ("transition",),
    "action_type_transition": ("baseline_action_type", "candidate_action_type"),
    "intent_action_transition": (
        "baseline_intent",
        "candidate_intent",
        "baseline_action_type",
        "candidate_action_type",
    ),
    "action_role_rank": (
        "baseline_action_type",
        "candidate_action_type",
        "target_role_transition",
        "candidate_rank_bucket",
    ),
    "action_role_score": (
        "baseline_action_type",
        "candidate_action_type",
        "target_role_transition",
        "score_delta_bucket",
    ),
    "policy_margin_context": (
        "baseline_action_type",
        "candidate_action_type",
        "candidate_rank_bucket",
        "candidate_score_bucket",
        "intent_margin_bucket",
    ),
    "relation_entity_context": (
        "baseline_action_type",
        "candidate_action_type",
        "context_mission_priority_bucket",
        "context_responsible_priority_bucket",
        "entity_responsible_priority_bucket",
        "candidate_target_responsible_bucket",
        "candidate_target_priority_bucket",
    ),
}


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def label_path(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("Expected POLICY_OR_CHECKPOINT_LABEL=CSV_PATH")
    label, path = value.split("=", 1)
    label = label.strip()
    if not label:
        raise argparse.ArgumentTypeError("POLICY_OR_CHECKPOINT_LABEL cannot be empty")
    return label, Path(path)


def normalize_rows(inputs: list[tuple[str, list[dict[str, str]]]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for policy_label, source_rows in inputs:
        for source_row_id, row in enumerate(source_rows):
            normalized = dict(row)
            normalized["source_policy_label"] = policy_label
            normalized["source_row_id"] = source_row_id
            normalized["run_label"] = str(row.get("run_label", row.get("label", "")))
            normalized["single_intervention_label"] = str(
                row.get("single_intervention_label", row.get("replacement_cost_label", ""))
            )
            normalized["single_intervention_return_delta"] = _float(
                row.get("single_intervention_return_delta", row.get("episode_return_delta", 0.0))
            )
            normalized["causal_evidence_quality"] = str(row.get("causal_evidence_quality", ""))
            normalized["transition"] = _transition(row)
            normalized["action_type_transition"] = (
                f"{row.get('baseline_action_type', '')}->{row.get('candidate_action_type', '')}"
            )
            normalized["intent_transition"] = f"{row.get('baseline_intent', '')}->{row.get('candidate_intent', '')}"
            rows.append(normalized)
    return rows


def summarize_policies(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[str(row.get("source_policy_label", ""))].append(row)
    return [_summary_row("policy", policy_label, policy_rows) for policy_label, policy_rows in sorted(grouped.items())]


def summarize_profiles(
    rows: list[dict[str, Any]],
    *,
    families: list[str],
    min_rows: int,
    min_helpful_rows: int,
    max_harmful_rows: int,
    min_helpful_policy_labels: int,
    min_helpful_run_labels: int,
    require_all_clean: bool,
) -> list[dict[str, Any]]:
    summary: list[dict[str, Any]] = []
    for family in families:
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            key = profile_key(row, family)
            if key:
                grouped[key].append(row)
        for key, profile_rows in sorted(grouped.items()):
            summary.append(
                _profile_summary_row(
                    family=family,
                    profile_key=key,
                    rows=profile_rows,
                    min_rows=min_rows,
                    min_helpful_rows=min_helpful_rows,
                    max_harmful_rows=max_harmful_rows,
                    min_helpful_policy_labels=min_helpful_policy_labels,
                    min_helpful_run_labels=min_helpful_run_labels,
                    require_all_clean=require_all_clean,
                )
            )
    return summary


def profile_key(row: dict[str, Any], family: str) -> str:
    fields = PROFILE_FAMILIES[family]
    values = [_profile_value(row, field) for field in fields]
    if not any(value and value != "missing" for value in values):
        return ""
    return "|".join(f"{field}={value}" for field, value in zip(fields, values))


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    rows: list[dict[str, Any]],
    policy_summary: list[dict[str, Any]],
    profile_summary: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    gate_candidates = [row for row in profile_summary if int(row["policy_checkpoint_gate_candidate"]) == 1]
    profile_fieldnames = _fieldnames(profile_summary)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _write_csv(out_dir / "policy_checkpoint_outcome_rows.csv", rows)
    _write_csv(out_dir / "policy_checkpoint_policy_summary.csv", policy_summary)
    _write_csv(out_dir / "policy_checkpoint_profile_summary.csv", profile_summary, fieldnames=profile_fieldnames)
    _write_csv(out_dir / "policy_checkpoint_gate_candidates.csv", gate_candidates, fieldnames=profile_fieldnames)
    _write_report(
        out_dir / "policy_checkpoint_outcome_label_audit.md",
        config=config,
        policy_summary=policy_summary,
        profile_summary=profile_summary,
        gate_candidates=gate_candidates,
    )


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build policy/checkpoint-conditioned outcome labels for Stage 4 gate audits."
    )
    parser.add_argument("--input", action="append", required=True, type=label_path, help="LABEL=outcome_or_context_csv")
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="policy_checkpoint_outcome_labels")
    parser.add_argument("--family", action="append", choices=sorted(PROFILE_FAMILIES))
    parser.add_argument("--min-rows", type=int, default=2)
    parser.add_argument("--min-helpful-rows", type=int, default=1)
    parser.add_argument("--max-harmful-rows", type=int, default=0)
    parser.add_argument("--min-helpful-policy-labels", type=int, default=2)
    parser.add_argument("--min-helpful-run-labels", type=int, default=2)
    parser.add_argument("--allow-unclean", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    if args.min_rows < 1:
        raise ValueError("--min-rows must be positive")
    if args.min_helpful_rows < 1:
        raise ValueError("--min-helpful-rows must be positive")
    if args.max_harmful_rows < 0:
        raise ValueError("--max-harmful-rows cannot be negative")
    if args.min_helpful_policy_labels < 1:
        raise ValueError("--min-helpful-policy-labels must be positive")
    if args.min_helpful_run_labels < 1:
        raise ValueError("--min-helpful-run-labels must be positive")

    loaded: list[tuple[str, list[dict[str, str]]]] = []
    config_inputs: list[dict[str, Any]] = []
    for policy_label, path in args.input:
        source_rows = load_csv(path)
        loaded.append((policy_label, source_rows))
        config_inputs.append({"policy_label": policy_label, "path": str(path), "rows": len(source_rows)})

    families = args.family or list(PROFILE_FAMILIES)
    rows = normalize_rows(loaded)
    policy_summary = summarize_policies(rows)
    profile_summary = summarize_profiles(
        rows,
        families=families,
        min_rows=args.min_rows,
        min_helpful_rows=args.min_helpful_rows,
        max_harmful_rows=args.max_harmful_rows,
        min_helpful_policy_labels=args.min_helpful_policy_labels,
        min_helpful_run_labels=args.min_helpful_run_labels,
        require_all_clean=not args.allow_unclean,
    )
    config = {
        "label": args.label,
        "inputs": config_inputs,
        "families": families,
        "min_rows": args.min_rows,
        "min_helpful_rows": args.min_helpful_rows,
        "max_harmful_rows": args.max_harmful_rows,
        "min_helpful_policy_labels": args.min_helpful_policy_labels,
        "min_helpful_run_labels": args.min_helpful_run_labels,
        "require_all_clean": not args.allow_unclean,
        "rows": len(rows),
        "command": " ".join(sys.argv),
    }
    write_outputs(
        args.out_dir,
        config=config,
        rows=rows,
        policy_summary=policy_summary,
        profile_summary=profile_summary,
    )
    result = {
        "rows": len(rows),
        "policy_labels": len(policy_summary),
        "profiles": len(profile_summary),
        "gate_candidates": sum(1 for row in profile_summary if int(row["policy_checkpoint_gate_candidate"]) == 1),
    }
    print(json.dumps(result, sort_keys=True))
    return 0


def _profile_summary_row(
    *,
    family: str,
    profile_key: str,
    rows: list[dict[str, Any]],
    min_rows: int,
    min_helpful_rows: int,
    max_harmful_rows: int,
    min_helpful_policy_labels: int,
    min_helpful_run_labels: int,
    require_all_clean: bool,
) -> dict[str, Any]:
    base = _summary_row(family, profile_key, rows)
    helpful_policy_labels = _labels_for(rows, "source_policy_label", outcome="helpful")
    harmful_policy_labels = _labels_for(rows, "source_policy_label", outcome="harmful")
    helpful_run_labels = _labels_for(rows, "run_label", outcome="helpful")
    harmful_run_labels = _labels_for(rows, "run_label", outcome="harmful")
    clean_rows = int(base["clean_rows"])
    gate_candidate = (
        int(base["rows"]) >= min_rows
        and int(base["helpful_rows"]) >= min_helpful_rows
        and int(base["harmful_rows"]) <= max_harmful_rows
        and len(helpful_policy_labels) >= min_helpful_policy_labels
        and len(helpful_run_labels) >= min_helpful_run_labels
        and (not require_all_clean or clean_rows == int(base["rows"]))
    )
    rejection_reasons: list[str] = []
    if int(base["rows"]) < min_rows:
        rejection_reasons.append("insufficient_rows")
    if int(base["helpful_rows"]) < min_helpful_rows:
        rejection_reasons.append("insufficient_helpful_rows")
    if int(base["harmful_rows"]) > max_harmful_rows:
        rejection_reasons.append("harmful_rows")
    if len(helpful_policy_labels) < min_helpful_policy_labels:
        rejection_reasons.append("insufficient_helpful_policy_labels")
    if len(helpful_run_labels) < min_helpful_run_labels:
        rejection_reasons.append("insufficient_helpful_run_labels")
    if require_all_clean and clean_rows != int(base["rows"]):
        rejection_reasons.append("unclean_rows")
    base.update(
        {
            "profile_family": family,
            "profile_key": profile_key,
            "policy_label_count": len(_labels_for(rows, "source_policy_label")),
            "policy_labels": ";".join(_labels_for(rows, "source_policy_label")),
            "helpful_policy_label_count": len(helpful_policy_labels),
            "helpful_policy_labels": ";".join(helpful_policy_labels),
            "harmful_policy_label_count": len(harmful_policy_labels),
            "harmful_policy_labels": ";".join(harmful_policy_labels),
            "run_label_count": len(_labels_for(rows, "run_label")),
            "run_labels": ";".join(_labels_for(rows, "run_label")),
            "helpful_run_label_count": len(helpful_run_labels),
            "helpful_run_labels": ";".join(helpful_run_labels),
            "harmful_run_label_count": len(harmful_run_labels),
            "harmful_run_labels": ";".join(harmful_run_labels),
            "policy_checkpoint_gate_candidate": int(gate_candidate),
            "rejection_reasons": ";".join(rejection_reasons),
            "reading": "policy_checkpoint_clean_gate_candidate" if gate_candidate else _reading(base),
        }
    )
    return base


def _summary_row(group: str, group_value: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    helpful = [row for row in rows if row.get("single_intervention_label") == "helpful"]
    harmful = [row for row in rows if row.get("single_intervention_label") == "harmful"]
    neutral = [row for row in rows if row.get("single_intervention_label") == "neutral"]
    unavailable = [row for row in rows if row.get("single_intervention_label") == "unavailable"]
    clean = [row for row in rows if row.get("causal_evidence_quality") == "clean"]
    deltas = [_float(row.get("single_intervention_return_delta", 0.0)) for row in rows]
    return {
        "group": group,
        "group_value": group_value,
        "rows": len(rows),
        "clean_rows": len(clean),
        "helpful_rows": len(helpful),
        "harmful_rows": len(harmful),
        "neutral_rows": len(neutral),
        "unavailable_rows": len(unavailable),
        "mean_return_delta": _mean(deltas),
        "min_return_delta": min(deltas, default=0.0),
        "max_return_delta": max(deltas, default=0.0),
    }


def _reading(row: dict[str, Any]) -> str:
    helpful = int(row.get("helpful_rows", 0))
    harmful = int(row.get("harmful_rows", 0))
    neutral = int(row.get("neutral_rows", 0))
    if helpful and not harmful:
        return "clean_positive_but_insufficient_policy_checkpoint_support"
    if harmful and not helpful:
        return "harmful_profile"
    if helpful and harmful:
        return "mixed_helpful_harmful_profile"
    if neutral:
        return "neutral_profile"
    return "no_signal_profile"


def _profile_value(row: dict[str, Any], field: str) -> str:
    value = row.get(field, "")
    if value is None or value == "":
        return "missing"
    return str(value)


def _labels_for(rows: list[dict[str, Any]], field: str, *, outcome: str | None = None) -> list[str]:
    labels = set()
    for row in rows:
        if outcome is not None and row.get("single_intervention_label") != outcome:
            continue
        label = str(row.get(field, ""))
        if label:
            labels.add(label)
    return sorted(labels)


def _transition(row: dict[str, Any]) -> str:
    transition = row.get("transition", "")
    if transition:
        return str(transition)
    return f"{row.get('baseline_action_label', '')}->{row.get('candidate_action_label', '')}"


def _write_csv(path: Path, rows: list[dict[str, Any]], *, fieldnames: list[str] | None = None) -> None:
    fieldnames = fieldnames or _fieldnames(rows)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _fieldnames(rows: list[dict[str, Any]]) -> list[str]:
    fieldnames: list[str] = []
    seen: set[str] = set()
    for row in rows:
        for key in row:
            if key not in seen:
                fieldnames.append(key)
                seen.add(key)
    return fieldnames


def _write_report(
    path: Path,
    *,
    config: dict[str, Any],
    policy_summary: list[dict[str, Any]],
    profile_summary: list[dict[str, Any]],
    gate_candidates: list[dict[str, Any]],
) -> None:
    lines = [
        f"# {config['label']}",
        "",
        "## Inputs",
        "",
    ]
    for item in config["inputs"]:
        lines.append(f"- `{item['policy_label']}`: `{item['path']}` ({item['rows']} rows)")
    lines.extend(
        [
            "",
            "## Policy Summary",
            "",
            "| policy/checkpoint | rows | helpful | harmful | neutral | mean delta |",
            "| --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in policy_summary:
        lines.append(
            f"| {row['group_value']} | {row['rows']} | {row['helpful_rows']} | {row['harmful_rows']} | "
            f"{row['neutral_rows']} | {float(row['mean_return_delta']):.3f} |"
        )
    lines.extend(
        [
            "",
            "## Gate Summary",
            "",
            f"- Profile rows: {len(profile_summary)}",
            f"- Policy/checkpoint gate candidates: {len(gate_candidates)}",
            "",
        ]
    )
    if gate_candidates:
        lines.extend(
            [
                "| family | profile | rows | helpful policies | helpful runs | mean delta |",
                "| --- | --- | ---: | --- | --- | ---: |",
            ]
        )
        for row in gate_candidates[:25]:
            lines.append(
                f"| {row['profile_family']} | `{row['profile_key']}` | {row['rows']} | "
                f"{row['helpful_policy_labels']} | {row['helpful_run_labels']} | "
                f"{float(row['mean_return_delta']):.3f} |"
            )
    else:
        lines.append(
            "No profile met the clean cross-policy/checkpoint gate. Keep this evidence offline; do not promote it to a learned gate or actor integration."
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _float(value: Any, default: float = 0.0) -> float:
    try:
        if value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


if __name__ == "__main__":
    raise SystemExit(main())
