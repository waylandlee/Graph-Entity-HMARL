from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any


COMPONENT_FIELDS = (
    "component",
    "computable",
    "rows",
    "positive_rows",
    "negative_rows",
    "positive_rate",
    "missing_required_fields",
    "available_required_fields",
    "dominant_option",
    "dominant_option_rate",
    "dominant_reason",
    "dominant_reason_rate",
    "dominant_agent",
    "dominant_agent_rate",
    "dominant_target",
    "dominant_target_rate",
    "shortcut_flags",
    "gate",
    "notes",
)


REQUIRED_COMPONENTS = {
    "mission_service_stability": {
        "source": "delta",
        "required_fields": {"mission_repair_edge_resolved", "edge_block_added", "target_key", "target_kind"},
        "positive_fields": ("mission_repair_edge_resolved",),
        "negative_condition": "mission_critical_block_or_missing_positive",
        "notes": "Current logs expose mission_repair_edge_resolved but not explicit mission-critical collateral metadata.",
    },
    "threat_reduction_progress": {
        "source": "delta",
        "required_fields": {
            "host_alert_cleared",
            "malicious_process_alert_cleared",
            "network_connection_alert_cleared",
            "host_alert_appeared",
        },
        "positive_fields": (
            "host_alert_cleared",
            "malicious_process_alert_cleared",
            "network_connection_alert_cleared",
        ),
        "negative_fields": ("host_alert_appeared",),
        "notes": "Threat reduction is partially computable from alert-cleared deltas.",
    },
    "traffic_risk_control": {
        "source": "delta",
        "required_fields": {
            "blockable_noncritical_edge_resolved",
            "edge_block_added",
            "edge_block_removed",
            "target_kind",
        },
        "positive_fields": ("blockable_noncritical_edge_resolved",),
        "negative_fields": ("edge_block_removed",),
        "notes": "Traffic control is computable but previously failed agent/target transfer.",
    },
    "information_gain_value": {
        "source": "state",
        "required_fields": {"true_event_family", "outcome_label", "event_ordinal", "selected_option"},
        "positive_event_families": {"true_no_alert_probe"},
        "negative_event_families": {"true_no_alert_probe_suppressed_to_monitor"},
        "notes": "Information gain is only proxy-computable from observation-state event families.",
    },
    "coordination_balance": {
        "source": "state",
        "required_fields": {"agent", "target_key", "event_ordinal", "true_event_family"},
        "positive_condition": "multi_agent_target_coverage",
        "negative_condition": "single_agent_or_repeated_target_dominance",
        "notes": "Coordination can be audited for coverage balance, but responsibility metadata is missing.",
    },
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Gate 24A MPBO schema and coverage audit over existing M16 logs."
    )
    parser.add_argument(
        "--delta-diagnostic",
        action="append",
        required=True,
        type=_label_path,
        metavar="LABEL=DIAG_DIR",
        help="Observation-delta diagnostic directory containing m16_observation_delta_rows.csv.",
    )
    parser.add_argument(
        "--state-diagnostic",
        action="append",
        type=_label_path,
        metavar="LABEL=DIAG_DIR",
        help="Observation-state diagnostic directory containing m16_observation_state_rows.csv.",
    )
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_mpbo_schema_coverage")
    parser.add_argument("--shortcut-threshold", type=float, default=0.95)
    parser.add_argument("--min-positive-rows", type=int, default=20)
    parser.add_argument("--min-negative-rows", type=int, default=20)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    delta_rows: list[dict[str, Any]] = []
    for label, path in args.delta_diagnostic:
        delta_rows.extend(load_rows(label, path / "m16_observation_delta_rows.csv"))
    state_rows: list[dict[str, Any]] = []
    for label, path in args.state_diagnostic or []:
        state_rows.extend(load_rows(label, path / "m16_observation_state_rows.csv"))

    component_rows = [
        analyze_component(name, spec, delta_rows, state_rows, args)
        for name, spec in REQUIRED_COMPONENTS.items()
    ]
    summary = build_summary(args, delta_rows, state_rows, component_rows)
    write_outputs(args.out_dir, summary, component_rows)
    print(
        json.dumps(
            {
                "delta_rows": summary["delta_rows"],
                "state_rows": summary["state_rows"],
                "components": summary["components"],
                "computable_components": summary["computable_components"],
                "pass_components": summary["pass_components"],
                "partial_components": summary["partial_components"],
                "hold_components": summary["hold_components"],
                "mpbo_schema_coverage_gate": summary["mpbo_schema_coverage_gate"],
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


def analyze_component(
    name: str,
    spec: dict[str, Any],
    delta_rows: list[dict[str, Any]],
    state_rows: list[dict[str, Any]],
    args: argparse.Namespace,
) -> dict[str, Any]:
    rows = delta_rows if spec["source"] == "delta" else state_rows
    fieldnames = set(rows[0]) if rows else set()
    missing = sorted(set(spec["required_fields"]) - fieldnames)
    available = sorted(set(spec["required_fields"]) & fieldnames)
    computable = bool(rows) and not missing

    positives = [row for row in rows if component_positive(row, spec)]
    negatives = [row for row in rows if component_negative(row, spec)]
    shortcut_flags = shortcut_audit(rows, positives, args.shortcut_threshold)
    if not computable:
        gate = "hold_missing_schema"
    elif len(positives) < args.min_positive_rows or len(negatives) < args.min_negative_rows:
        gate = "partial_insufficient_label_support"
    elif shortcut_flags:
        gate = "partial_shortcut_risk"
    else:
        gate = "pass_schema_coverage"

    return {
        "component": name,
        "computable": int(computable),
        "rows": len(rows),
        "positive_rows": len(positives),
        "negative_rows": len(negatives),
        "positive_rate": len(positives) / len(rows) if rows else 0.0,
        "missing_required_fields": ";".join(missing),
        "available_required_fields": ";".join(available),
        **dominance_fields(positives),
        "shortcut_flags": ";".join(shortcut_flags),
        "gate": gate,
        "notes": spec.get("notes", ""),
    }


def component_positive(row: dict[str, Any], spec: dict[str, Any]) -> bool:
    if "positive_fields" in spec:
        return any(to_int(row.get(field)) > 0 for field in spec["positive_fields"])
    if "positive_event_families" in spec:
        return str(row.get("true_event_family", "")) in spec["positive_event_families"] and str(
            row.get("outcome_label", "")
        ) != "future_bad"
    if spec.get("positive_condition") == "multi_agent_target_coverage":
        return False
    return False


def component_negative(row: dict[str, Any], spec: dict[str, Any]) -> bool:
    if "negative_fields" in spec:
        return any(to_int(row.get(field)) > 0 for field in spec["negative_fields"])
    if "negative_event_families" in spec:
        return str(row.get("true_event_family", "")) in spec["negative_event_families"]
    if spec.get("negative_condition") == "mission_critical_block_or_missing_positive":
        return str(row.get("target_kind", "")) == "traffic_edge" and to_int(row.get("edge_block_added")) > 0
    if spec.get("negative_condition") == "single_agent_or_repeated_target_dominance":
        return False
    return False


def dominance_fields(rows: list[dict[str, Any]]) -> dict[str, Any]:
    option, option_rate = dominant(rows, "selected_option")
    reason, reason_rate = dominant(rows, "evidence_reason")
    agent, agent_rate = dominant(rows, "agent")
    target, target_rate = dominant(rows, "target_key")
    return {
        "dominant_option": option,
        "dominant_option_rate": option_rate,
        "dominant_reason": reason,
        "dominant_reason_rate": reason_rate,
        "dominant_agent": agent,
        "dominant_agent_rate": agent_rate,
        "dominant_target": target,
        "dominant_target_rate": target_rate,
    }


def shortcut_audit(rows: list[dict[str, Any]], positives: list[dict[str, Any]], threshold: float) -> list[str]:
    if not rows or not positives:
        return []
    flags = []
    for field, label in (
        ("selected_option", "option"),
        ("selected_action_type", "action_type"),
        ("evidence_reason", "reason"),
        ("agent", "agent"),
        ("target_key", "target"),
    ):
        value, rate = dominant(positives, field)
        if value and rate >= threshold:
            flags.append(f"{label}_dominance:{value}:{rate:.4f}")
    return flags


def dominant(rows: list[dict[str, Any]], field: str) -> tuple[str, float]:
    if not rows:
        return "", 0.0
    counts = Counter(str(row.get(field, "")) for row in rows)
    value, count = counts.most_common(1)[0]
    return value, count / len(rows)


def build_summary(
    args: argparse.Namespace,
    delta_rows: list[dict[str, Any]],
    state_rows: list[dict[str, Any]],
    component_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    pass_components = [row for row in component_rows if row["gate"] == "pass_schema_coverage"]
    partial_components = [row for row in component_rows if str(row["gate"]).startswith("partial")]
    hold_components = [row for row in component_rows if str(row["gate"]).startswith("hold")]
    computable_components = [row for row in component_rows if int(row["computable"])]
    if len(pass_components) >= 2:
        gate = "pass_to_shortcut_leakage_audit"
    elif computable_components:
        gate = "partial_redesign_required_before_shortcut_audit"
    else:
        gate = "hold_missing_mpbo_schema"
    return {
        "label": args.label,
        "delta_diagnostics": [{"label": label, "diagnostic_dir": str(path)} for label, path in args.delta_diagnostic],
        "state_diagnostics": [
            {"label": label, "diagnostic_dir": str(path)} for label, path in args.state_diagnostic or []
        ],
        "delta_rows": len(delta_rows),
        "state_rows": len(state_rows),
        "components": len(component_rows),
        "computable_components": len(computable_components),
        "pass_components": len(pass_components),
        "partial_components": len(partial_components),
        "hold_components": len(hold_components),
        "component_gates": {row["component"]: row["gate"] for row in component_rows},
        "mpbo_schema_coverage_gate": gate,
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "runtime_integration_gate_reason": (
            "Gate 24A is schema/coverage only. It cannot authorize runtime integration, "
            "trigger-head training, PPO/MAPPO, or larger evaluation."
        ),
        "command": " ".join(sys.argv),
    }


def write_outputs(out_dir: Path, summary: dict[str, Any], component_rows: list[dict[str, Any]]) -> None:
    write_csv(out_dir / "m16_mpbo_component_coverage.csv", component_rows)
    (out_dir / "m16_mpbo_schema_coverage_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary, component_rows), encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=COMPONENT_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(summary: dict[str, Any], component_rows: list[dict[str, Any]]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- delta_rows: {summary['delta_rows']}",
        f"- state_rows: {summary['state_rows']}",
        f"- components: {summary['components']}",
        f"- computable_components: {summary['computable_components']}",
        f"- pass_components: {summary['pass_components']}",
        f"- partial_components: {summary['partial_components']}",
        f"- hold_components: {summary['hold_components']}",
        f"- mpbo_schema_coverage_gate: {summary['mpbo_schema_coverage_gate']}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        "",
        "## Component Coverage",
        "",
        "| Component | Gate | Rows | Positives | Negatives | Shortcut Flags | Missing Fields |",
        "| --- | --- | ---: | ---: | ---: | --- | --- |",
    ]
    for row in component_rows:
        lines.append(
            f"| `{row['component']}` | `{row['gate']}` | {row['rows']} | {row['positive_rows']} | "
            f"{row['negative_rows']} | {row['shortcut_flags'] or 'none'} | "
            f"{row['missing_required_fields'] or 'none'} |"
        )
    lines.extend(["", "## Interpretation", ""])
    lines.append(summary["runtime_integration_gate_reason"])
    lines.append("")
    return "\n".join(lines)


def to_int(value: Any, default: int = 0) -> int:
    if value in (None, ""):
        return default
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


if __name__ == "__main__":
    raise SystemExit(main())
