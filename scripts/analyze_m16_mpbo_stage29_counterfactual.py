from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


AUDIT_FIELDS = (
    "source",
    "rows",
    "changed_rows",
    "reward_neutral_rows",
    "reward_neutral_changed_rows",
    "residual_flip_rows",
    "positive_flip_rows",
    "negative_flip_rows",
    "direction_consistent_rows",
    "direction_consistency_rate",
    "mean_future5_delta_on_flips",
    "top_flip_transition",
    "gate",
    "gate_reasons",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Stage 29 tiny counterfactual consistency audit for the "
            "reward_neutral_future5_safe_residual candidate."
        )
    )
    parser.add_argument(
        "--paired",
        action="append",
        required=True,
        type=_label_path,
        metavar="LABEL=PAIRED_CSV",
        help="Paired counterfactual CSV containing m16_paired_counterfactual_rows fields.",
    )
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_stage29_residual_counterfactual")
    parser.add_argument("--min-flip-rows", type=int, default=20)
    parser.add_argument("--min-consistency-rate", type=float, default=0.75)
    parser.add_argument("--max-zero-flip-sources", type=int, default=2)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    source_rows = []
    all_rows: list[dict[str, Any]] = []
    for label, path in args.paired:
        rows = load_rows(label, path)
        source_rows.append(audit_source(label, rows, args))
        all_rows.extend(rows)
    pooled_row = audit_source("pooled", all_rows, args)
    summary = build_summary(args, source_rows, pooled_row)
    write_outputs(args.out_dir, summary, source_rows, pooled_row)
    print(
        json.dumps(
            {
                "sources": summary["sources"],
                "pooled_residual_flip_rows": pooled_row["residual_flip_rows"],
                "pooled_direction_consistency_rate": pooled_row["direction_consistency_rate"],
                "stage29_counterfactual_gate": summary["stage29_counterfactual_gate"],
                "runtime_integration_gate": summary["runtime_integration_gate"],
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


def _label_path(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("Expected LABEL=PATH")
    label, path = value.split("=", 1)
    if not label:
        raise argparse.ArgumentTypeError("LABEL cannot be empty")
    return label, Path(path)


def load_rows(label: str, path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(path)
    rows = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        for raw in csv.DictReader(handle):
            row = dict(raw)
            row["source"] = label
            rows.append(row)
    return rows


def audit_source(label: str, rows: list[dict[str, Any]], args: argparse.Namespace) -> dict[str, Any]:
    changed = [row for row in rows if changed_action(row)]
    reward_neutral = [row for row in rows if reward_neutral_pair(row)]
    reward_neutral_changed = [row for row in changed if reward_neutral_pair(row)]
    flips = [row for row in reward_neutral_changed if residual_label(row, "baseline") != residual_label(row, "candidate")]
    positive_flips = [
        row for row in flips if residual_label(row, "baseline") == 0 and residual_label(row, "candidate") == 1
    ]
    negative_flips = [
        row for row in flips if residual_label(row, "baseline") == 1 and residual_label(row, "candidate") == 0
    ]
    direction_consistent = [row for row in flips if direction_consistent_flip(row)]
    reasons = []
    if len(flips) < args.min_flip_rows:
        reasons.append("insufficient_residual_flip_rows")
    consistency_rate = len(direction_consistent) / len(flips) if flips else 0.0
    if flips and consistency_rate < args.min_consistency_rate:
        reasons.append("weak_direction_consistency")
    if not flips:
        gate = "hold_no_residual_flip_evidence"
    elif reasons:
        gate = "partial_counterfactual_consistency"
    else:
        gate = "pass_counterfactual_consistency_preflight"
    transition_counts = Counter(
        f"{row.get('baseline_option', '')}->{row.get('candidate_option', '')}" for row in flips
    )
    return {
        "source": label,
        "rows": len(rows),
        "changed_rows": len(changed),
        "reward_neutral_rows": len(reward_neutral),
        "reward_neutral_changed_rows": len(reward_neutral_changed),
        "residual_flip_rows": len(flips),
        "positive_flip_rows": len(positive_flips),
        "negative_flip_rows": len(negative_flips),
        "direction_consistent_rows": len(direction_consistent),
        "direction_consistency_rate": consistency_rate,
        "mean_future5_delta_on_flips": mean_field(flips, "future5_delta"),
        "top_flip_transition": transition_counts.most_common(1)[0][0] if transition_counts else "",
        "gate": gate,
        "gate_reasons": ";".join(reasons),
    }


def changed_action(row: dict[str, Any]) -> bool:
    return (
        str(row.get("baseline_option", "")) != str(row.get("candidate_option", ""))
        or str(row.get("baseline_target", "")) != str(row.get("candidate_target", ""))
        or str(row.get("baseline_action_type", "")) != str(row.get("candidate_action_type", ""))
    )


def reward_neutral_pair(row: dict[str, Any]) -> bool:
    return to_float(row.get("reward_baseline")) == 0.0 and to_float(row.get("reward_candidate")) == 0.0


def residual_label(row: dict[str, Any], side: str) -> int:
    return int(to_float(row.get(f"future5_{side}")) >= 0.0)


def direction_consistent_flip(row: dict[str, Any]) -> bool:
    before = residual_label(row, "baseline")
    after = residual_label(row, "candidate")
    delta = to_float(row.get("future5_delta"))
    return (before == 0 and after == 1 and delta > 0.0) or (before == 1 and after == 0 and delta < 0.0)


def mean_field(rows: list[dict[str, Any]], field: str) -> float | str:
    values = [to_float(row.get(field)) for row in rows if row.get(field) not in (None, "")]
    return mean(values) if values else ""


def build_summary(
    args: argparse.Namespace,
    source_rows: list[dict[str, Any]],
    pooled_row: dict[str, Any],
) -> dict[str, Any]:
    pass_sources = [row for row in source_rows if str(row["gate"]).startswith("pass")]
    hold_zero_sources = [row for row in source_rows if row["residual_flip_rows"] == 0]
    reasons = []
    if not str(pooled_row["gate"]).startswith("pass"):
        reasons.append("pooled_counterfactual_gate_not_pass")
    if len(hold_zero_sources) > args.max_zero_flip_sources:
        reasons.append("too_many_zero_flip_sources")
    if pass_sources and not reasons:
        gate = "pass_to_residual_label_specification"
    elif pass_sources:
        gate = "partial_counterfactual_support_requires_more_targeted_audit"
    else:
        gate = "hold_no_counterfactual_support"
    return {
        "label": args.label,
        "sources": len(source_rows),
        "paired_inputs": [{"label": label, "path": str(path)} for label, path in args.paired],
        "source_gates": {row["source"]: row["gate"] for row in source_rows},
        "pooled_gate": pooled_row["gate"],
        "stage29_counterfactual_gate": gate,
        "stage29_gate_reasons": ";".join(reasons),
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "runtime_integration_gate_reason": (
            "Stage 29 is a tiny offline counterfactual consistency audit. It cannot authorize "
            "runtime integration, trigger-head training, PPO/MAPPO, or larger evaluation."
        ),
        "command": " ".join(sys.argv),
    }


def write_outputs(
    out_dir: Path,
    summary: dict[str, Any],
    source_rows: list[dict[str, Any]],
    pooled_row: dict[str, Any],
) -> None:
    rows = source_rows + [pooled_row]
    with (out_dir / "m16_mpbo_stage29_counterfactual_sources.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=AUDIT_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
    (out_dir / "m16_mpbo_stage29_counterfactual_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary, rows), encoding="utf-8")


def render_summary_md(summary: dict[str, Any], rows: list[dict[str, Any]]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- sources: {summary['sources']}",
        f"- pooled_gate: {summary['pooled_gate']}",
        f"- stage29_counterfactual_gate: {summary['stage29_counterfactual_gate']}",
        f"- stage29_gate_reasons: {summary['stage29_gate_reasons'] or 'none'}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        "",
        "| Source | Gate | Rows | Changed | Reward-neutral changed | Flips | + flips | - flips | Consistency | Mean future5 delta | Top transition | Reasons |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for row in rows:
        mean_delta = row["mean_future5_delta_on_flips"]
        mean_delta_text = "" if mean_delta == "" else f"{float(mean_delta):.4f}"
        lines.append(
            f"| `{row['source']}` | `{row['gate']}` | {row['rows']} | {row['changed_rows']} | "
            f"{row['reward_neutral_changed_rows']} | {row['residual_flip_rows']} | "
            f"{row['positive_flip_rows']} | {row['negative_flip_rows']} | "
            f"{float(row['direction_consistency_rate']):.4f} | {mean_delta_text} | "
            f"{row['top_flip_transition'] or ''} | {row['gate_reasons'] or 'none'} |"
        )
    lines.extend(["", "## Interpretation", "", summary["runtime_integration_gate_reason"], ""])
    return "\n".join(lines)


def to_float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


if __name__ == "__main__":
    raise SystemExit(main())
