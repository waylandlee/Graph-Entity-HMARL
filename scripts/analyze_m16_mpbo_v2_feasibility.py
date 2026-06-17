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
    "negative_rate",
    "distinct_agents_positive",
    "distinct_targets_positive",
    "dominant_option_positive",
    "dominant_option_positive_rate",
    "dominant_reason_positive",
    "dominant_reason_positive_rate",
    "dominant_agent_positive",
    "dominant_agent_positive_rate",
    "dominant_target_positive",
    "dominant_target_positive_rate",
    "mean_future5_positive",
    "mean_future5_negative",
    "shortcut_flags",
    "gate",
    "notes",
)


CANDIDATES = {
    "mission_safe_nonnegative_window": {
        "source": "delta",
        "notes": "Proxy for mission service stability: nonnegative future5 without mission repair/block collateral evidence.",
    },
    "threat_reduction_not_rule_locked": {
        "source": "delta",
        "notes": "Threat reduction candidate excluding the direct RemoveUserCompromise|host_alert positive shortcut.",
    },
    "traffic_control_contrast": {
        "source": "delta",
        "notes": "Traffic risk control with blockable positives and no-blockable traffic negatives.",
    },
    "information_gain_contrast": {
        "source": "state",
        "notes": "Information gain contrast between true no-alert probes and no-alert probes suppressed to Monitor.",
    },
    "coordination_diversity_proxy": {
        "source": "state",
        "notes": "Coordination proxy from repeated event/target concentration; still lacks explicit responsibility outcome.",
    },
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage 25 MPBO v2 component feasibility audit over existing M16 logs."
    )
    parser.add_argument(
        "--delta-diagnostic",
        action="append",
        required=True,
        type=_label_path,
        metavar="LABEL=DIAG_DIR",
    )
    parser.add_argument(
        "--state-diagnostic",
        action="append",
        required=True,
        type=_label_path,
        metavar="LABEL=DIAG_DIR",
    )
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_mpbo_v2_feasibility")
    parser.add_argument("--min-positive-rows", type=int, default=20)
    parser.add_argument("--min-negative-rows", type=int, default=20)
    parser.add_argument("--min-positive-agents", type=int, default=2)
    parser.add_argument("--min-positive-targets", type=int, default=2)
    parser.add_argument("--shortcut-threshold", type=float, default=0.95)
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
        analyze_candidate(name, spec, delta_rows, state_rows, args)
        for name, spec in CANDIDATES.items()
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
                "mpbo_v2_feasibility_gate": summary["mpbo_v2_feasibility_gate"],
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


def analyze_candidate(
    name: str,
    spec: dict[str, Any],
    delta_rows: list[dict[str, Any]],
    state_rows: list[dict[str, Any]],
    args: argparse.Namespace,
) -> dict[str, Any]:
    rows = delta_rows if spec["source"] == "delta" else state_rows
    positives = [row for row in rows if is_positive(name, row)]
    negatives = [row for row in rows if is_negative(name, row)]
    shortcut_flags = shortcut_flags_for(positives, args.shortcut_threshold)
    distinct_agents = len({str(row.get("agent", "")) for row in positives})
    distinct_targets = len({str(row.get("target_key", "")) for row in positives})

    if len(positives) < args.min_positive_rows or len(negatives) < args.min_negative_rows:
        gate = "hold_insufficient_v2_label_support"
    elif distinct_agents < args.min_positive_agents or distinct_targets < args.min_positive_targets:
        gate = "partial_insufficient_positive_coverage"
    elif shortcut_flags:
        gate = "partial_shortcut_risk"
    else:
        gate = "candidate_for_gate24a_v2"

    option, option_rate = dominant(positives, "selected_option")
    reason, reason_rate = dominant(positives, "evidence_reason")
    agent, agent_rate = dominant(positives, "agent")
    target, target_rate = dominant(positives, "target_key")
    return {
        "candidate": name,
        "source": spec["source"],
        "rows": len(rows),
        "positive_rows": len(positives),
        "negative_rows": len(negatives),
        "positive_rate": len(positives) / len(rows) if rows else 0.0,
        "negative_rate": len(negatives) / len(rows) if rows else 0.0,
        "distinct_agents_positive": distinct_agents,
        "distinct_targets_positive": distinct_targets,
        "dominant_option_positive": option,
        "dominant_option_positive_rate": option_rate,
        "dominant_reason_positive": reason,
        "dominant_reason_positive_rate": reason_rate,
        "dominant_agent_positive": agent,
        "dominant_agent_positive_rate": agent_rate,
        "dominant_target_positive": target,
        "dominant_target_positive_rate": target_rate,
        "mean_future5_positive": mean_field(positives, "future5_sum"),
        "mean_future5_negative": mean_field(negatives, "future5_sum"),
        "shortcut_flags": ";".join(shortcut_flags),
        "gate": gate,
        "notes": spec["notes"],
    }


def is_positive(name: str, row: dict[str, Any]) -> bool:
    if name == "mission_safe_nonnegative_window":
        return to_float(row.get("future5_sum")) >= 0 and to_int(row.get("future5_bad")) == 0
    if name == "threat_reduction_not_rule_locked":
        direct_shortcut = (
            str(row.get("selected_option", "")) == "RemoveUserCompromise"
            and str(row.get("evidence_reason", "")) == "host_alert"
        )
        threat_delta = any(
            to_int(row.get(field)) > 0
            for field in (
                "host_alert_cleared",
                "malicious_process_alert_cleared",
                "network_connection_alert_cleared",
            )
        )
        return threat_delta and not direct_shortcut
    if name == "traffic_control_contrast":
        return to_int(row.get("blockable_noncritical_edge_resolved")) > 0
    if name == "information_gain_contrast":
        return str(row.get("true_event_family", "")) == "true_no_alert_probe" and str(
            row.get("outcome_label", "")
        ) != "future_bad"
    if name == "coordination_diversity_proxy":
        return (
            str(row.get("event_ordinal_bucket", "")) in {"1", "2-5"}
            and str(row.get("outcome_label", "")) == "stable_zero"
        )
    raise KeyError(name)


def is_negative(name: str, row: dict[str, Any]) -> bool:
    if name == "mission_safe_nonnegative_window":
        return to_int(row.get("future5_bad")) > 0 or to_float(row.get("future5_sum")) < 0
    if name == "threat_reduction_not_rule_locked":
        return to_int(row.get("host_alert_appeared")) > 0 or str(row.get("delta_label", "")) == "neutral"
    if name == "traffic_control_contrast":
        return str(row.get("target_kind", "")) == "traffic_edge" and str(
            row.get("evidence_reason", "")
        ) == "no_blockable_noncritical_edge"
    if name == "information_gain_contrast":
        return str(row.get("true_event_family", "")) == "true_no_alert_probe_suppressed_to_monitor"
    if name == "coordination_diversity_proxy":
        return (
            str(row.get("event_ordinal_bucket", "")) not in {"1", "2-5"}
            and str(row.get("true_event_family", "")).startswith("true_no_alert_probe")
        )
    raise KeyError(name)


def shortcut_flags_for(rows: list[dict[str, Any]], threshold: float) -> list[str]:
    flags = []
    for field, label in (
        ("selected_option", "option"),
        ("selected_action_type", "action_type"),
        ("evidence_reason", "reason"),
        ("agent", "agent"),
        ("target_key", "target"),
    ):
        value, rate = dominant(rows, field)
        if value and rate >= threshold:
            flags.append(f"{label}_dominance:{value}:{rate:.4f}")
    return flags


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
    pass_rows = [row for row in candidate_rows if row["gate"] == "candidate_for_gate24a_v2"]
    partial_rows = [row for row in candidate_rows if str(row["gate"]).startswith("partial")]
    hold_rows = [row for row in candidate_rows if str(row["gate"]).startswith("hold")]
    if pass_rows:
        gate = "candidate_components_found_for_gate24a_v2"
    elif partial_rows:
        gate = "partial_v2_candidates_require_field_or_label_revision"
    else:
        gate = "hold_no_viable_mpbo_v2_candidate"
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
        "mpbo_v2_feasibility_gate": gate,
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "runtime_integration_gate_reason": (
            "Stage 25 is an offline v2 feasibility audit. It cannot authorize runtime integration, "
            "trigger-head training, PPO/MAPPO, or larger evaluation."
        ),
        "command": " ".join(sys.argv),
    }


def write_outputs(out_dir: Path, summary: dict[str, Any], candidate_rows: list[dict[str, Any]]) -> None:
    write_csv(out_dir / "m16_mpbo_v2_candidate_feasibility.csv", candidate_rows)
    (out_dir / "m16_mpbo_v2_feasibility_summary.json").write_text(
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
        f"- mpbo_v2_feasibility_gate: {summary['mpbo_v2_feasibility_gate']}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        "",
        "## Candidate Feasibility",
        "",
        "| Candidate | Gate | Pos | Neg | Agents+ | Targets+ | Shortcut Flags |",
        "| --- | --- | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in candidate_rows:
        lines.append(
            f"| `{row['candidate']}` | `{row['gate']}` | {row['positive_rows']} | "
            f"{row['negative_rows']} | {row['distinct_agents_positive']} | "
            f"{row['distinct_targets_positive']} | {row['shortcut_flags'] or 'none'} |"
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
