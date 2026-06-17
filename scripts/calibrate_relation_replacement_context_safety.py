from __future__ import annotations

import argparse
import csv
import hashlib
from collections import defaultdict
from pathlib import Path
from typing import Any, Iterable


CATEGORICAL_FEATURES = (
    "intent_transition",
    "action_type_transition",
    "agent",
    "candidate_intent_top1",
    "candidate_intent_top2",
    "baseline_selected_candidate_rank",
    "candidate_selected_candidate_rank",
)

BOOLEAN_FEATURES = (
    "candidate_tiebreak_applied",
    "candidate_gate_active",
    "has_host_relation",
    "has_mission_relation",
    "has_agent_relation",
    "has_traffic_relation",
    "has_traffic_safe_signal",
    "has_traffic_safety_suppress_signal",
    "traffic_action_introduced",
    "traffic_action_removed",
    "host_action_introduced",
    "host_action_removed",
)

NUMERIC_FEATURES = (
    "candidate_minus_baseline_gate_bias",
    "candidate_gate_traffic_safe",
    "candidate_gate_traffic_unsafe",
    "candidate_gate_host_score",
    "candidate_gate_mission_score",
    "candidate_gate_agent_score",
    "candidate_intent_top1_margin",
    "candidate_intent_prob_entropy",
    "candidate_gate_intent_margin",
    "candidate_minus_baseline_selection_score",
    "context_host_alert_count",
    "context_host_alert_sum",
    "context_host_alert_max",
    "context_subnet_alert_count_sum",
    "context_subnet_blocked_mean_max",
    "context_subnet_policy_blocked_mean_max",
    "context_mission_priority_max",
    "context_mission_critical_subnet_count",
    "context_responsible_subnet_priority_max",
    "context_responsible_subnet_alert_count_sum",
    "context_responsible_subnet_blocked_mean_max",
    "context_responsible_blocked_traffic_count",
    "context_responsible_intended_allowed_blocked_traffic_count",
    "context_traffic_currently_blocked_count",
    "context_traffic_intended_allowed_blocked_count",
    "context_traffic_mission_critical_count",
    "context_traffic_critical_blocked_count",
    "baseline_adjusted_top_gap",
    "candidate_adjusted_top_gap",
    "selected_adjusted_score_delta",
)


def load_targets(label: str, path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for raw in reader:
            row: dict[str, Any] = dict(raw)
            row["scenario"] = label
            rows.append(row)
    return rows


def parse_target(value: str) -> tuple[str, Path]:
    if "=" in value:
        label, path = value.split("=", 1)
        return label, Path(path)
    path = Path(value)
    return path.parent.name, path


def context_signature(row: dict[str, Any], *, include_transition: bool = True) -> tuple[str, str]:
    parts: list[str] = []
    categorical = CATEGORICAL_FEATURES if include_transition else CATEGORICAL_FEATURES[2:]
    for field in categorical:
        parts.append(f"{field}={row.get(field, '')}")
    for field in BOOLEAN_FEATURES:
        parts.append(f"{field}={_bool_text(row.get(field, False))}")
    for field in NUMERIC_FEATURES:
        parts.append(f"{field}={_bin_numeric(field, _float(row.get(field)))}")
    signature = "|".join(parts)
    digest = hashlib.sha1(signature.encode("utf-8")).hexdigest()[:12]
    return digest, signature


def fit_context_model(
    rows: list[dict[str, Any]],
    *,
    alpha: float = 0.5,
    include_transition: bool = True,
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    signatures: dict[str, str] = {}
    for row in rows:
        key, signature = context_signature(row, include_transition=include_transition)
        grouped[key].append(row)
        signatures[key] = signature

    prior = _fit_group("__prior__", "prior", rows, alpha)
    model = {
        key: _fit_group(key, signatures[key], group, alpha)
        for key, group in grouped.items()
    }
    return model, prior


def leave_one_scenario_context_calibration(
    rows: list[dict[str, Any]],
    *,
    risk_threshold: float = 0.10,
    cost_threshold: float = 0.0,
    alpha: float = 0.5,
    include_transition: bool = True,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    scenarios = sorted({str(row["scenario"]) for row in rows})
    global_model, _ = fit_context_model(rows, alpha=alpha, include_transition=include_transition)
    global_conflicts = {
        key for key, value in global_model.items()
        if int(value["unsafe_rows"]) > 0 and int(value["safe_rows"]) > 0
    }

    scored_rows: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    for scenario in scenarios:
        train = [row for row in rows if str(row["scenario"]) != scenario]
        holdout = [row for row in rows if str(row["scenario"]) == scenario]
        model, prior = fit_context_model(train, alpha=alpha, include_transition=include_transition)
        scenario_scores: list[dict[str, Any]] = []
        for row in holdout:
            signature_key, signature = context_signature(row, include_transition=include_transition)
            estimate = model.get(signature_key, prior)
            predicted_unsafe = (
                float(estimate["unsafe_risk"]) >= float(risk_threshold)
                or float(estimate["mean_replacement_cost_target"]) > float(cost_threshold)
            )
            scored = {
                "scenario": scenario,
                "label": row.get("label", ""),
                "episode": row.get("episode", ""),
                "step": row.get("step", ""),
                "agent": row.get("agent", ""),
                "signature_key": signature_key,
                "signature": signature,
                "intent_transition": row.get("intent_transition", ""),
                "action_type_transition": row.get("action_type_transition", ""),
                "actual_safe_target": _safe_target(row),
                "actual_cost_target": _float(row.get("replacement_cost_target")),
                "predicted_safe_target": 0 if predicted_unsafe else 1,
                "predicted_unsafe": bool(predicted_unsafe),
                "predicted_unsafe_risk": float(estimate["unsafe_risk"]),
                "predicted_mean_cost": float(estimate["mean_replacement_cost_target"]),
                "train_rows_for_signature": int(estimate["rows"]),
                "used_prior": signature_key not in model,
                "global_signature_conflict": signature_key in global_conflicts,
            }
            scenario_scores.append(scored)
            scored_rows.append(scored)
        summary_rows.append(_calibration_summary(scenario, scenario_scores))

    signature_rows = sorted(global_model.values(), key=lambda row: (-int(row["rows"]), str(row["signature_key"])))
    conflict_rows = [row for row in signature_rows if int(row["unsafe_rows"]) > 0 and int(row["safe_rows"]) > 0]
    return scored_rows, summary_rows, signature_rows, conflict_rows


def write_outputs(
    out_dir: Path,
    scored_rows: list[dict[str, Any]],
    summary_rows: list[dict[str, Any]],
    signature_rows: list[dict[str, Any]],
    conflict_rows: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    _write_csv(out_dir / "context_calibration_rows.csv", scored_rows)
    _write_csv(out_dir / "context_calibration_summary.csv", summary_rows)
    _write_csv(out_dir / "context_signature_risk.csv", signature_rows)
    _write_csv(out_dir / "context_signature_conflicts.csv", conflict_rows)
    _write_report(out_dir / "context_replacement_safety_calibration.md", summary_rows, conflict_rows)


def _fit_group(signature_key: str, signature: str, rows: list[dict[str, Any]], alpha: float) -> dict[str, Any]:
    total = len(rows)
    unsafe = sum(1 for row in rows if _safe_target(row) == 0)
    cost_values = [_float(row.get("replacement_cost_target")) for row in rows]
    transitions = sorted({str(row.get("intent_transition", "")) for row in rows})
    action_transitions = sorted({str(row.get("action_type_transition", "")) for row in rows})
    unsafe_risk = (unsafe + alpha) / (total + 2.0 * alpha) if total else 0.5
    return {
        "signature_key": signature_key,
        "signature": signature,
        "rows": total,
        "unsafe_rows": unsafe,
        "safe_rows": total - unsafe,
        "unsafe_risk": unsafe_risk,
        "mean_replacement_cost_target": _mean(cost_values),
        "intent_transitions": ";".join(transitions),
        "action_type_transitions": ";".join(action_transitions),
        "scenarios": ";".join(sorted({str(row.get("scenario", "")) for row in rows if row.get("scenario", "")})),
    }


def _calibration_summary(scenario: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(rows)
    actual_unsafe = sum(1 for row in rows if int(row["actual_safe_target"]) == 0)
    actual_safe = total - actual_unsafe
    predicted_unsafe = sum(1 for row in rows if bool(row["predicted_unsafe"]))
    harmful_caught = sum(
        1 for row in rows if int(row["actual_safe_target"]) == 0 and bool(row["predicted_unsafe"])
    )
    harmful_missed = actual_unsafe - harmful_caught
    safe_suppressed = sum(
        1 for row in rows if int(row["actual_safe_target"]) == 1 and bool(row["predicted_unsafe"])
    )
    safe_kept = actual_safe - safe_suppressed
    correct = harmful_caught + safe_kept
    conflict_rows = sum(1 for row in rows if bool(row["global_signature_conflict"]))
    prior_rows = sum(1 for row in rows if bool(row["used_prior"]))
    return {
        "scenario": scenario,
        "rows": total,
        "actual_unsafe_rows": actual_unsafe,
        "actual_safe_rows": actual_safe,
        "predicted_unsafe_rows": predicted_unsafe,
        "predicted_safe_rows": total - predicted_unsafe,
        "harmful_caught_rows": harmful_caught,
        "harmful_missed_rows": harmful_missed,
        "safe_suppressed_rows": safe_suppressed,
        "safe_kept_rows": safe_kept,
        "signature_conflict_rows": conflict_rows,
        "prior_fallback_rows": prior_rows,
        "accuracy": correct / total if total else 0.0,
        "unsafe_recall": harmful_caught / actual_unsafe if actual_unsafe else "",
        "safe_keep_rate": safe_kept / actual_safe if actual_safe else "",
        "mean_predicted_unsafe_risk": _mean(row["predicted_unsafe_risk"] for row in rows),
        "mean_actual_cost_target": _mean(row["actual_cost_target"] for row in rows),
        "reading": _summary_reading(actual_unsafe, harmful_missed, safe_suppressed, conflict_rows),
    }


def _summary_reading(actual_unsafe: int, harmful_missed: int, safe_suppressed: int, conflict_rows: int) -> str:
    if harmful_missed > 0:
        return "misses_harmful_replacements"
    if actual_unsafe == 0 and safe_suppressed > 0:
        return "over_suppresses_safe_holdout"
    if conflict_rows > 0:
        return "blocked_by_ambiguous_context_signatures"
    if safe_suppressed > 0:
        return "catches_harmful_but_over_suppresses"
    return "calibrated_on_holdout"


def _bin_numeric(field: str, value: float) -> str:
    if field.startswith("context_") and field.endswith("_count"):
        return _threshold_bin(value, [0.0, 1.0, 3.0, 8.0])
    if "blocked_mean" in field:
        return _threshold_bin(value, [0.0, 0.05, 0.25, 0.5, 0.75])
    if "priority" in field:
        return _threshold_bin(value, [0.0, 0.5, 0.75, 0.9])
    if field in {"context_host_alert_sum", "context_host_alert_max", "context_subnet_alert_count_sum", "context_responsible_subnet_alert_count_sum"}:
        return _threshold_bin(value, [0.0, 1.0, 3.0, 8.0])
    if field == "candidate_intent_prob_entropy":
        return _threshold_bin(value, [1.70, 1.76, 1.79])
    if field in {"candidate_intent_top1_margin", "candidate_gate_intent_margin"}:
        return _threshold_bin(value, [0.005, 0.015, 0.03, 0.06])
    if "score" in field or "bias" in field:
        return _threshold_bin(value, [-0.05, -0.005, 0.0, 0.005, 0.02, 0.06])
    return _threshold_bin(value, [0.0, 0.25, 0.5, 0.75])


def _threshold_bin(value: float, thresholds: list[float]) -> str:
    for threshold in thresholds:
        if value <= threshold:
            return f"<= {threshold:g}"
    return f"> {thresholds[-1]:g}"


def _safe_target(row: dict[str, Any]) -> int:
    return int(float(row.get("replacement_safe_target", 0) or 0))


def _bool_text(value: Any) -> str:
    if isinstance(value, bool):
        return "1" if value else "0"
    return "1" if str(value).lower() in {"1", "true", "yes"} else "0"


def _float(value: Any) -> float:
    try:
        return float(value or 0.0)
    except (TypeError, ValueError):
        return 0.0


def _mean(values: Iterable[Any]) -> float:
    values = [_float(value) for value in values]
    if not values:
        return 0.0
    return sum(values) / len(values)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames = list(rows[0])
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_report(path: Path, summary_rows: list[dict[str, Any]], conflict_rows: list[dict[str, Any]]) -> None:
    lines = [
        "# Context-Aware Relation Replacement-Safety Calibration",
        "",
        "This report fits a context-signature replacement-safety table from relation evidence, gate, intent-margin, and action-transition features. It is diagnostic only and does not control the actor.",
        "",
        "## Leave-One-Scenario-Out",
        "",
        "| scenario | rows | unsafe | predicted unsafe | caught | missed | safe suppressed | conflicts | accuracy | reading |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in summary_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["scenario"]),
                    str(row["rows"]),
                    str(row["actual_unsafe_rows"]),
                    str(row["predicted_unsafe_rows"]),
                    str(row["harmful_caught_rows"]),
                    str(row["harmful_missed_rows"]),
                    str(row["safe_suppressed_rows"]),
                    str(row["signature_conflict_rows"]),
                    f"{float(row['accuracy']):.3f}",
                    str(row["reading"]),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Ambiguous Context Signatures",
            "",
            "| signature | rows | unsafe | safe | transitions | scenarios |",
            "| --- | ---: | ---: | ---: | --- | --- |",
        ]
    )
    for row in conflict_rows[:20]:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["signature_key"]),
                    str(row["rows"]),
                    str(row["unsafe_rows"]),
                    str(row["safe_rows"]),
                    str(row["intent_transitions"]),
                    str(row["scenarios"]),
                ]
            )
            + " |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Calibrate context-aware relation replacement-safety targets.")
    parser.add_argument("--target", action="append", required=True, help="Scenario target CSV, optionally label=path.")
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--risk-threshold", type=float, default=0.10)
    parser.add_argument("--cost-threshold", type=float, default=0.0)
    parser.add_argument("--alpha", type=float, default=0.5)
    parser.add_argument("--exclude-transition", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise SystemExit(f"output directory exists and is not empty: {args.out_dir}")

    rows: list[dict[str, Any]] = []
    for target in args.target:
        label, path = parse_target(target)
        rows.extend(load_targets(label, path))

    scored_rows, summary_rows, signature_rows, conflict_rows = leave_one_scenario_context_calibration(
        rows,
        risk_threshold=args.risk_threshold,
        cost_threshold=args.cost_threshold,
        alpha=args.alpha,
        include_transition=not args.exclude_transition,
    )
    write_outputs(args.out_dir, scored_rows, summary_rows, signature_rows, conflict_rows)
    print(f"wrote {args.out_dir}")


if __name__ == "__main__":
    main()
