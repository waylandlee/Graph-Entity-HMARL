from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


OBJECTIVES = {
    "host_alert_cleared": "host_alert_cleared",
    "blockable_noncritical_edge_resolved": "blockable_noncritical_edge_resolved",
    "mission_repair_edge_resolved": "mission_repair_edge_resolved",
    "any_alert_cleared": (
        "host_alert_cleared",
        "malicious_process_alert_cleared",
        "network_connection_alert_cleared",
    ),
    "any_desired_state_delta": (
        "host_alert_cleared",
        "blockable_noncritical_edge_resolved",
        "mission_repair_edge_resolved",
        "malicious_process_alert_cleared",
        "network_connection_alert_cleared",
    ),
    "future5_nonnegative": ("future5_sum", ">=", 0.0),
    "future20_nonnegative": ("future20_sum", ">=", 0.0),
}

PROFILE_FIELDS = (
    "objective",
    "feature_set",
    "feature_set_class",
    "feature_key",
    "rows",
    "positive_rows",
    "negative_rows",
    "positive_rate",
    "purity",
    "mean_reward_t",
    "mean_future5_sum",
    "mean_future20_sum",
    "distinct_run_ids",
    "distinct_episode_units",
    "distinct_agents",
    "distinct_targets",
    "option_reasons",
    "delta_labels",
    "candidate_type",
    "local_candidate",
    "promotable_candidate",
    "deployable_state_candidate",
    "gate_reasons",
    "deployable_gate_reasons",
)

DEFAULT_FEATURE_SETS = {
    "target_kind": ("target_kind",),
    "selected_option": ("selected_option",),
    "selected_action_type": ("selected_action_type",),
    "agent": ("agent",),
    "option_targetkind": ("selected_option", "target_kind"),
    "action_targetkind": ("selected_action_type", "target_kind"),
    "targetkind_agent": ("target_kind", "agent"),
}

RULE_COUPLED_FEATURE_SETS = {
    "option_reason": ("selected_option", "evidence_reason"),
    "reason_only": ("evidence_reason",),
}

ACTION_OPTION_COUPLED_FEATURE_SETS = {
    "selected_option",
    "selected_action_type",
    "option_targetkind",
    "action_targetkind",
}

CONTEXT_ONLY_FEATURE_SETS = {
    "agent",
}

DEPLOYABLE_STATE_FEATURE_SETS = {
    "target_kind",
    "targetkind_agent",
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Inventory state-derived M16 observation-delta objectives before designing any new "
            "auxiliary or trigger head. The audit intentionally separates non-rule feature sets "
            "from option/reason-coupled diagnostics."
        )
    )
    parser.add_argument(
        "--diagnostic",
        action="append",
        required=True,
        type=_label_path,
        metavar="LABEL=DIAG_DIR",
        help="Observation-delta diagnostic directory containing m16_observation_delta_rows.csv.",
    )
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_state_objective_inventory")
    parser.add_argument("--min-rows", type=int, default=20)
    parser.add_argument("--clean-rate-threshold", type=float, default=0.95)
    parser.add_argument("--max-opposite-rate", type=float, default=0.05)
    parser.add_argument("--min-runs-for-promote", type=int, default=2)
    parser.add_argument("--min-episodes-for-promote", type=int, default=2)
    parser.add_argument("--include-rule-coupled", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    for label, path in args.diagnostic:
        rows.extend(load_delta_rows(label, path))
    feature_sets = dict(DEFAULT_FEATURE_SETS)
    if args.include_rule_coupled:
        feature_sets.update(RULE_COUPLED_FEATURE_SETS)

    objective_rows = build_objective_rows(rows)
    profile_rows = build_profiles(
        objective_rows,
        feature_sets=feature_sets,
        min_rows=args.min_rows,
        clean_rate_threshold=args.clean_rate_threshold,
        max_opposite_rate=args.max_opposite_rate,
        min_runs_for_promote=args.min_runs_for_promote,
        min_episodes_for_promote=args.min_episodes_for_promote,
    )
    summary = build_summary(args, rows, objective_rows, profile_rows, feature_sets)
    write_outputs(args.out_dir, summary, profile_rows)
    print(
        json.dumps(
            {
                "rows": summary["rows"],
                "objectives": summary["objectives"],
                "profiles": summary["profiles"],
                "local_candidates": summary["local_candidates"],
                "promotable_candidates": summary["promotable_candidates"],
                "non_rule_promotable_candidates": summary["non_rule_promotable_candidates"],
                "state_only_promotable_candidates": summary["state_only_promotable_candidates"],
                "deployable_state_candidates": summary["deployable_state_candidates"],
                "state_objective_gate": summary["state_objective_gate"],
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


def load_delta_rows(label: str, diagnostic_dir: Path) -> list[dict[str, Any]]:
    path = diagnostic_dir / "m16_observation_delta_rows.csv"
    if not path.exists():
        raise FileNotFoundError(path)
    rows = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        for raw in csv.DictReader(handle):
            row = dict(raw)
            row["diagnostic_label"] = label
            rows.append(row)
    return rows


def build_objective_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    output = []
    for row in rows:
        item = dict(row)
        for objective, spec in OBJECTIVES.items():
            item[f"objective::{objective}"] = int(evaluate_objective(row, spec))
        output.append(item)
    return output


def evaluate_objective(row: dict[str, Any], spec: Any) -> bool:
    if isinstance(spec, str):
        return bool(to_int(row.get(spec)))
    if isinstance(spec, tuple) and len(spec) == 3 and spec[1] == ">=":
        return to_float(row.get(spec[0])) >= float(spec[2])
    if isinstance(spec, tuple):
        return any(bool(to_int(row.get(field))) for field in spec)
    raise TypeError(spec)


def build_profiles(
    rows: list[dict[str, Any]],
    *,
    feature_sets: dict[str, tuple[str, ...]],
    min_rows: int,
    clean_rate_threshold: float,
    max_opposite_rate: float,
    min_runs_for_promote: int,
    min_episodes_for_promote: int,
) -> list[dict[str, Any]]:
    profiles = []
    for objective in OBJECTIVES:
        for feature_set, fields in feature_sets.items():
            buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
            for row in rows:
                buckets[feature_key(row, fields)].append(row)
            for key, group in sorted(buckets.items()):
                profiles.append(
                    summarize_profile(
                        objective,
                        feature_set,
                        key,
                        group,
                        min_rows=min_rows,
                        clean_rate_threshold=clean_rate_threshold,
                        max_opposite_rate=max_opposite_rate,
                        min_runs_for_promote=min_runs_for_promote,
                        min_episodes_for_promote=min_episodes_for_promote,
                    )
                )
    return profiles


def summarize_profile(
    objective: str,
    feature_set: str,
    feature_key_value: str,
    rows: list[dict[str, Any]],
    *,
    min_rows: int,
    clean_rate_threshold: float,
    max_opposite_rate: float,
    min_runs_for_promote: int,
    min_episodes_for_promote: int,
) -> dict[str, Any]:
    labels = [to_int(row.get(f"objective::{objective}")) for row in rows]
    positive_rows = sum(labels)
    negative_rows = len(labels) - positive_rows
    positive_rate = positive_rows / len(labels) if labels else 0.0
    negative_rate = negative_rows / len(labels) if labels else 0.0
    purity = max(positive_rate, negative_rate)

    candidate_type = "none"
    if len(rows) >= min_rows and positive_rate >= clean_rate_threshold and negative_rate <= max_opposite_rate:
        candidate_type = "positive"
    elif len(rows) >= min_rows and negative_rate >= clean_rate_threshold and positive_rate <= max_opposite_rate:
        candidate_type = "negative"

    run_ids = {str(row.get("run_id", "")) for row in rows}
    episode_units = {
        (str(row.get("diagnostic_label", "")), str(row.get("run_id", "")), str(row.get("episode", "")))
        for row in rows
    }
    reasons = []
    if len(rows) < min_rows:
        reasons.append("insufficient_rows")
    if len(rows) >= min_rows and candidate_type == "none":
        reasons.append("label_not_clean")
    if candidate_type != "none" and len(run_ids) < min_runs_for_promote:
        reasons.append("insufficient_run_support")
    if candidate_type != "none" and len(episode_units) < min_episodes_for_promote:
        reasons.append("insufficient_episode_support")
    if feature_set in RULE_COUPLED_FEATURE_SETS:
        reasons.append("rule_coupled_feature_set")
    local_candidate = candidate_type != "none"
    promotable = local_candidate and not reasons

    return {
        "objective": objective,
        "feature_set": feature_set,
        "feature_set_class": classify_feature_set(feature_set),
        "feature_key": feature_key_value,
        "rows": len(rows),
        "positive_rows": positive_rows,
        "negative_rows": negative_rows,
        "positive_rate": positive_rate,
        "purity": purity,
        "mean_reward_t": mean_float(rows, "reward_t"),
        "mean_future5_sum": mean_float(rows, "future5_sum"),
        "mean_future20_sum": mean_float(rows, "future20_sum"),
        "distinct_run_ids": len(run_ids),
        "distinct_episode_units": len(episode_units),
        "distinct_agents": len({str(row.get("agent", "")) for row in rows}),
        "distinct_targets": len({str(row.get("target_key", "")) for row in rows}),
        "option_reasons": compact_counts(Counter(option_reason(row) for row in rows), len(rows)),
        "delta_labels": compact_counts(Counter(str(row.get("delta_label", "")) for row in rows), len(rows)),
        "candidate_type": candidate_type,
        "local_candidate": int(local_candidate),
        "promotable_candidate": int(promotable),
        "deployable_state_candidate": 0,
        "gate_reasons": ";".join(reasons),
        "deployable_gate_reasons": "not_assessed",
    }


def build_summary(
    args: argparse.Namespace,
    raw_rows: list[dict[str, Any]],
    objective_rows: list[dict[str, Any]],
    profile_rows: list[dict[str, Any]],
    feature_sets: dict[str, tuple[str, ...]],
) -> dict[str, Any]:
    objective_summaries = summarize_objectives(objective_rows)
    annotate_deployability(profile_rows, objective_summaries)
    local_candidates = [row for row in profile_rows if int(row["local_candidate"])]
    promotable = [row for row in profile_rows if int(row["promotable_candidate"])]
    non_rule_promotable = [
        row for row in promotable if row["feature_set"] not in RULE_COUPLED_FEATURE_SETS
    ]
    state_only_promotable = [
        row for row in promotable if row["feature_set"] in DEPLOYABLE_STATE_FEATURE_SETS
    ]
    action_or_rule_coupled_promotable = [
        row
        for row in promotable
        if row["feature_set"] in ACTION_OPTION_COUPLED_FEATURE_SETS
        or row["feature_set"] in RULE_COUPLED_FEATURE_SETS
    ]
    context_only_promotable = [
        row for row in promotable if row["feature_set"] in CONTEXT_ONLY_FEATURE_SETS
    ]
    deployable_state_candidates = [
        row for row in profile_rows if int(row["deployable_state_candidate"])
    ]
    if deployable_state_candidates:
        state_gate = "candidate_found_hold_for_manual_review"
    else:
        state_gate = "hold_no_deployable_state_objective"
    return {
        "label": args.label,
        "diagnostics": [{"label": label, "diagnostic_dir": str(path)} for label, path in args.diagnostic],
        "rows": len(raw_rows),
        "objectives": objective_summaries,
        "feature_sets": {key: list(value) for key, value in feature_sets.items()},
        "profiles": len(profile_rows),
        "local_candidates": len(local_candidates),
        "promotable_candidates": len(promotable),
        "non_rule_promotable_candidates": len(non_rule_promotable),
        "state_only_promotable_candidates": len(state_only_promotable),
        "action_or_rule_coupled_promotable_candidates": len(action_or_rule_coupled_promotable),
        "context_only_promotable_candidates": len(context_only_promotable),
        "deployable_state_candidates": len(deployable_state_candidates),
        "local_candidate_examples": sorted(
            local_candidates,
            key=lambda row: (-int(row["promotable_candidate"]), str(row["objective"]), -float(row["purity"]), -int(row["rows"])),
        )[:20],
        "promotable_candidate_examples": non_rule_promotable[:20],
        "deployable_state_candidate_examples": sorted(
            deployable_state_candidates,
            key=lambda row: (str(row["objective"]), -float(row["positive_rate"]), -int(row["rows"])),
        )[:20],
        "non_deployable_promotable_examples": sorted(
            [
                row
                for row in promotable
                if not int(row["deployable_state_candidate"])
            ],
            key=lambda row: (
                str(row["feature_set_class"]),
                str(row["objective"]),
                -float(row["purity"]),
                -int(row["rows"]),
            ),
        )[:20],
        "state_objective_gate": state_gate,
        "runtime_integration_gate": "hold",
        "runtime_integration_gate_reason": (
            "Objective inventory is offline only and cannot justify runtime trigger-head "
            "integration, PPO/MAPPO training, or larger official-style evaluation."
        ),
        "command": " ".join(sys.argv),
    }


def summarize_objectives(objective_rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    objective_summaries = {}
    for objective in OBJECTIVES:
        values = [to_int(row.get(f"objective::{objective}")) for row in objective_rows]
        objective_summaries[objective] = {
            "positive_rows": sum(values),
            "negative_rows": len(values) - sum(values),
            "positive_rate": mean([float(value) for value in values]) if values else 0.0,
        }
    return objective_summaries


def annotate_deployability(
    profile_rows: list[dict[str, Any]],
    objective_summaries: dict[str, dict[str, Any]],
) -> None:
    for row in profile_rows:
        reasons = []
        objective_summary = objective_summaries.get(str(row["objective"]), {})
        if not int(row["promotable_candidate"]):
            reasons.append("not_promotable")
        if row["feature_set"] not in DEPLOYABLE_STATE_FEATURE_SETS:
            reasons.append(f"non_deployable_feature_set:{row['feature_set_class']}")
        if row["candidate_type"] != "positive":
            reasons.append("not_positive_candidate")
        if int(objective_summary.get("positive_rows", 0)) <= 0:
            reasons.append("objective_has_no_global_positives")
        if int(row.get("positive_rows", 0)) <= 0:
            reasons.append("profile_has_no_positive_rows")
        row["deployable_state_candidate"] = int(not reasons)
        row["deployable_gate_reasons"] = ";".join(reasons) if reasons else "none"


def write_outputs(out_dir: Path, summary: dict[str, Any], profile_rows: list[dict[str, Any]]) -> None:
    write_csv(out_dir / "m16_state_objective_profiles.csv", profile_rows)
    (out_dir / "m16_state_objective_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary), encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=PROFILE_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(summary: dict[str, Any]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- rows: {summary['rows']}",
        f"- profiles: {summary['profiles']}",
        f"- local_candidates: {summary['local_candidates']}",
        f"- promotable_candidates: {summary['promotable_candidates']}",
        f"- non_rule_promotable_candidates: {summary['non_rule_promotable_candidates']}",
        f"- state_only_promotable_candidates: {summary['state_only_promotable_candidates']}",
        f"- action_or_rule_coupled_promotable_candidates: {summary['action_or_rule_coupled_promotable_candidates']}",
        f"- context_only_promotable_candidates: {summary['context_only_promotable_candidates']}",
        f"- deployable_state_candidates: {summary['deployable_state_candidates']}",
        f"- state_objective_gate: {summary['state_objective_gate']}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        "",
        "## Objective Rates",
        "",
        "| Objective | Positive Rows | Negative Rows | Positive Rate |",
        "| --- | ---: | ---: | ---: |",
    ]
    for objective, row in summary["objectives"].items():
        lines.append(
            f"| `{objective}` | {row['positive_rows']} | {row['negative_rows']} | {row['positive_rate']:.4f} |"
        )
    lines.extend(["", "## Local Candidate Examples", ""])
    for row in summary["local_candidate_examples"]:
        lines.append(
            f"- `{row['candidate_type']}` `{row['objective']}` `{row['feature_set']}` `{row['feature_key']}` "
            f"rows={row['rows']} positive_rate={row['positive_rate']:.4f} purity={row['purity']:.4f} "
            f"promotable={row['promotable_candidate']} reasons={row['gate_reasons'] or 'none'}"
        )
    if not summary["local_candidate_examples"]:
        lines.append("- none")
    lines.extend(["", "## Deployable State Candidate Examples", ""])
    for row in summary["deployable_state_candidate_examples"]:
        lines.append(
            f"- `{row['candidate_type']}` `{row['objective']}` `{row['feature_set']}` `{row['feature_key']}` "
            f"rows={row['rows']} positive_rate={row['positive_rate']:.4f} purity={row['purity']:.4f} "
            f"deployable_reasons={row['deployable_gate_reasons']}"
        )
    if not summary["deployable_state_candidate_examples"]:
        lines.append("- none")
    lines.extend(["", "## Non-Deployable Promotable Examples", ""])
    for row in summary["non_deployable_promotable_examples"]:
        lines.append(
            f"- `{row['feature_set_class']}` `{row['candidate_type']}` `{row['objective']}` "
            f"`{row['feature_set']}` `{row['feature_key']}` rows={row['rows']} "
            f"positive_rate={row['positive_rate']:.4f} purity={row['purity']:.4f} "
            f"deployable_reasons={row['deployable_gate_reasons']}"
        )
    if not summary["non_deployable_promotable_examples"]:
        lines.append("- none")
    lines.extend(["", "## Interpretation", ""])
    lines.append(f"- runtime hold reason: {summary['runtime_integration_gate_reason']}")
    if summary["deployable_state_candidates"]:
        lines.append("- Deployable state-only objective candidates exist, but they still require manual review before any training.")
    else:
        lines.append("- No deployable state-derived objective passed the tightened promotion gate.")
    lines.append("")
    return "\n".join(lines)


def classify_feature_set(feature_set: str) -> str:
    if feature_set in DEPLOYABLE_STATE_FEATURE_SETS:
        return "state_only"
    if feature_set in ACTION_OPTION_COUPLED_FEATURE_SETS:
        return "action_option_coupled"
    if feature_set in RULE_COUPLED_FEATURE_SETS:
        return "rule_coupled"
    if feature_set in CONTEXT_ONLY_FEATURE_SETS:
        return "context_only"
    return "unknown"


def feature_key(row: dict[str, Any], fields: tuple[str, ...]) -> str:
    return "|".join(str(row.get(field, "")) for field in fields)


def option_reason(row: dict[str, Any]) -> str:
    return f"{row.get('selected_option', '')}|{row.get('evidence_reason', '')}"


def compact_counts(counter: Counter[str], total: int | None = None, limit: int = 8) -> str:
    denom = total if total is not None else sum(counter.values())
    if not denom:
        return ""
    return ";".join(f"{key}:{value}/{denom}" for key, value in counter.most_common(limit))


def mean_float(rows: list[dict[str, Any]], field: str) -> float | str:
    values = [to_float(row.get(field)) for row in rows if row.get(field) not in (None, "")]
    return mean(values) if values else ""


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
