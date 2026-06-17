from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from statistics import mean
from typing import Any


FIELDS = (
    "candidate",
    "source",
    "rows",
    "positive_rows",
    "negative_rows",
    "positive_rate",
    "positive_run_labels",
    "positive_agents",
    "positive_targets",
    "positive_options",
    "positive_reasons",
    "top_positive_target_rate",
    "top_positive_agent_rate",
    "top_positive_option_rate",
    "top_positive_reason_rate",
    "leave_seed_passes",
    "leave_agent_passes",
    "mean_future5_positive",
    "mean_future5_negative",
    "future5_gap",
    "gate",
    "gate_reasons",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gate 24A v2 coverage/shortcut audit for selected MPBO v2 candidates."
    )
    parser.add_argument("--delta-diagnostic", action="append", required=True, type=_label_path)
    parser.add_argument("--state-diagnostic", action="append", required=True, type=_label_path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_mpbo_gate24a_v2")
    parser.add_argument("--min-positive-rows", type=int, default=50)
    parser.add_argument("--min-negative-rows", type=int, default=50)
    parser.add_argument("--min-positive-run-labels", type=int, default=3)
    parser.add_argument("--min-positive-agents", type=int, default=3)
    parser.add_argument("--min-positive-targets", type=int, default=10)
    parser.add_argument("--max_top_target_rate", type=float, default=0.35)
    parser.add_argument("--max_top_option_rate", type=float, default=0.8)
    parser.add_argument("--min_leave_seed_passes", type=int, default=3)
    parser.add_argument("--min_leave_agent_passes", type=int, default=3)
    parser.add_argument("--min_future5_gap", type=float, default=0.5)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    delta_rows: list[dict[str, Any]] = []
    for label, path in args.delta_diagnostic:
        delta_rows.extend(load_rows(label, path / "m16_observation_delta_rows.csv"))
    state_rows: list[dict[str, Any]] = []
    for label, path in args.state_diagnostic:
        state_rows.extend(load_rows(label, path / "m16_observation_state_rows.csv"))

    candidate_rows = [
        audit_candidate("mission_safe_nonnegative_window", "delta", delta_rows, args),
        audit_candidate("coordination_diversity_proxy", "state", state_rows, args),
    ]
    summary = build_summary(args, delta_rows, state_rows, candidate_rows)
    write_outputs(args.out_dir, summary, candidate_rows)
    print(
        json.dumps(
            {
                "delta_rows": summary["delta_rows"],
                "state_rows": summary["state_rows"],
                "candidates": summary["candidates"],
                "pass_candidates": summary["pass_candidates"],
                "partial_candidates": summary["partial_candidates"],
                "hold_candidates": summary["hold_candidates"],
                "mpbo_gate24a_v2_gate": summary["mpbo_gate24a_v2_gate"],
                "runtime_integration_gate": summary["runtime_integration_gate"],
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


def _label_path(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("Expected LABEL=DIAG_DIR")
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
            row["diagnostic_label"] = label
            rows.append(row)
    return rows


def audit_candidate(
    candidate: str,
    source: str,
    rows: list[dict[str, Any]],
    args: argparse.Namespace,
) -> dict[str, Any]:
    positives = [row for row in rows if is_positive(candidate, row)]
    negatives = [row for row in rows if is_negative(candidate, row)]
    future5_pos = mean_field(positives, "future5_sum")
    future5_neg = mean_field(negatives, "future5_sum")
    future5_gap = (future5_pos - future5_neg) if future5_pos != "" and future5_neg != "" else 0.0
    leave_seed_passes = leave_one_passes(positives, "diagnostic_label", args.min_positive_rows // 3)
    leave_agent_passes = leave_one_passes(positives, "agent", max(5, args.min_positive_rows // 10))

    top_target, top_target_rate = dominant(positives, "target_key")
    top_agent, top_agent_rate = dominant(positives, "agent")
    top_option, top_option_rate = dominant(positives, "selected_option")
    top_reason, top_reason_rate = dominant(positives, "evidence_reason")
    reasons = []
    if len(positives) < args.min_positive_rows:
        reasons.append("insufficient_positive_rows")
    if len(negatives) < args.min_negative_rows:
        reasons.append("insufficient_negative_rows")
    if distinct_count(positives, "diagnostic_label") < args.min_positive_run_labels:
        reasons.append("insufficient_positive_run_labels")
    if distinct_count(positives, "agent") < args.min_positive_agents:
        reasons.append("insufficient_positive_agents")
    if distinct_count(positives, "target_key") < args.min_positive_targets:
        reasons.append("insufficient_positive_targets")
    if top_target_rate > args.max_top_target_rate:
        reasons.append("top_target_concentration")
    if top_option_rate > args.max_top_option_rate:
        reasons.append("top_option_concentration")
    if leave_seed_passes < args.min_leave_seed_passes:
        reasons.append("insufficient_leave_seed_passes")
    if leave_agent_passes < args.min_leave_agent_passes:
        reasons.append("insufficient_leave_agent_passes")
    if abs(future5_gap) < args.min_future5_gap:
        reasons.append("weak_future5_separation")

    if not reasons:
        gate = "pass_to_gate24b_shortcut_leakage_audit"
    elif len(positives) >= args.min_positive_rows and len(negatives) >= args.min_negative_rows:
        gate = "partial_needs_v2_refinement"
    else:
        gate = "hold_insufficient_v2_support"

    return {
        "candidate": candidate,
        "source": source,
        "rows": len(rows),
        "positive_rows": len(positives),
        "negative_rows": len(negatives),
        "positive_rate": len(positives) / len(rows) if rows else 0.0,
        "positive_run_labels": distinct_count(positives, "diagnostic_label"),
        "positive_agents": distinct_count(positives, "agent"),
        "positive_targets": distinct_count(positives, "target_key"),
        "positive_options": distinct_count(positives, "selected_option"),
        "positive_reasons": distinct_count(positives, "evidence_reason"),
        "top_positive_target_rate": top_target_rate,
        "top_positive_agent_rate": top_agent_rate,
        "top_positive_option_rate": top_option_rate,
        "top_positive_reason_rate": top_reason_rate,
        "leave_seed_passes": leave_seed_passes,
        "leave_agent_passes": leave_agent_passes,
        "mean_future5_positive": future5_pos,
        "mean_future5_negative": future5_neg,
        "future5_gap": future5_gap,
        "gate": gate,
        "gate_reasons": ";".join(reasons),
    }


def is_positive(candidate: str, row: dict[str, Any]) -> bool:
    if candidate == "mission_safe_nonnegative_window":
        return to_float(row.get("future5_sum")) >= 0 and to_int(row.get("future5_bad")) == 0
    if candidate == "coordination_diversity_proxy":
        return (
            str(row.get("event_ordinal_bucket", "")) in {"1", "2-5"}
            and str(row.get("outcome_label", "")) == "stable_zero"
        )
    raise KeyError(candidate)


def is_negative(candidate: str, row: dict[str, Any]) -> bool:
    if candidate == "mission_safe_nonnegative_window":
        return to_int(row.get("future5_bad")) > 0 or to_float(row.get("future5_sum")) < 0
    if candidate == "coordination_diversity_proxy":
        return (
            str(row.get("event_ordinal_bucket", "")) not in {"1", "2-5"}
            and str(row.get("true_event_family", "")).startswith("true_no_alert_probe")
        )
    raise KeyError(candidate)


def leave_one_passes(rows: list[dict[str, Any]], field: str, min_rows: int) -> int:
    values = sorted({str(row.get(field, "")) for row in rows})
    passes = 0
    for value in values:
        heldout = [row for row in rows if str(row.get(field, "")) == value]
        train = [row for row in rows if str(row.get(field, "")) != value]
        if len(heldout) >= min_rows and len(train) >= min_rows:
            passes += 1
    return passes


def distinct_count(rows: list[dict[str, Any]], field: str) -> int:
    return len({str(row.get(field, "")) for row in rows})


def dominant(rows: list[dict[str, Any]], field: str) -> tuple[str, float]:
    if not rows:
        return "", 0.0
    value, count = Counter(str(row.get(field, "")) for row in rows).most_common(1)[0]
    return value, count / len(rows)


def mean_field(rows: list[dict[str, Any]], field: str) -> float | str:
    values = [to_float(row.get(field)) for row in rows if row.get(field) not in (None, "")]
    return mean(values) if values else ""


def build_summary(
    args: argparse.Namespace,
    delta_rows: list[dict[str, Any]],
    state_rows: list[dict[str, Any]],
    candidate_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    pass_rows = [row for row in candidate_rows if row["gate"] == "pass_to_gate24b_shortcut_leakage_audit"]
    partial_rows = [row for row in candidate_rows if str(row["gate"]).startswith("partial")]
    hold_rows = [row for row in candidate_rows if str(row["gate"]).startswith("hold")]
    if pass_rows:
        gate = "pass_to_gate24b_for_selected_candidates"
    elif partial_rows:
        gate = "partial_refine_candidates_before_gate24b"
    else:
        gate = "hold_no_candidate_for_gate24b"
    return {
        "label": args.label,
        "delta_diagnostics": [{"label": label, "diagnostic_dir": str(path)} for label, path in args.delta_diagnostic],
        "state_diagnostics": [{"label": label, "diagnostic_dir": str(path)} for label, path in args.state_diagnostic],
        "delta_rows": len(delta_rows),
        "state_rows": len(state_rows),
        "candidates": len(candidate_rows),
        "pass_candidates": len(pass_rows),
        "partial_candidates": len(partial_rows),
        "hold_candidates": len(hold_rows),
        "candidate_gates": {row["candidate"]: row["gate"] for row in candidate_rows},
        "mpbo_gate24a_v2_gate": gate,
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "runtime_integration_gate_reason": (
            "Gate 24A v2 is an offline coverage/shortcut audit. It cannot authorize runtime "
            "integration, trigger-head training, PPO/MAPPO, or larger evaluation."
        ),
        "command": " ".join(sys.argv),
    }


def write_outputs(out_dir: Path, summary: dict[str, Any], candidate_rows: list[dict[str, Any]]) -> None:
    write_csv(out_dir / "m16_mpbo_gate24a_v2_candidates.csv", candidate_rows)
    (out_dir / "m16_mpbo_gate24a_v2_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary, candidate_rows), encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(summary: dict[str, Any], candidate_rows: list[dict[str, Any]]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- delta_rows: {summary['delta_rows']}",
        f"- state_rows: {summary['state_rows']}",
        f"- candidates: {summary['candidates']}",
        f"- pass_candidates: {summary['pass_candidates']}",
        f"- partial_candidates: {summary['partial_candidates']}",
        f"- hold_candidates: {summary['hold_candidates']}",
        f"- mpbo_gate24a_v2_gate: {summary['mpbo_gate24a_v2_gate']}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        "",
        "## Candidate Gate 24A v2 Audit",
        "",
        "| Candidate | Gate | Pos | Neg | Runs+ | Agents+ | Targets+ | Future5 Gap | Reasons |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in candidate_rows:
        lines.append(
            f"| `{row['candidate']}` | `{row['gate']}` | {row['positive_rows']} | "
            f"{row['negative_rows']} | {row['positive_run_labels']} | {row['positive_agents']} | "
            f"{row['positive_targets']} | {float(row['future5_gap']):.4f} | "
            f"{row['gate_reasons'] or 'none'} |"
        )
    lines.extend(["", "## Interpretation", "", summary["runtime_integration_gate_reason"], ""])
    return "\n".join(lines)


def to_int(value: Any, default: int = 0) -> int:
    if value in (None, ""):
        return default
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def to_float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


if __name__ == "__main__":
    raise SystemExit(main())
