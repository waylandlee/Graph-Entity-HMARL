from __future__ import annotations

import argparse
import csv
from collections import defaultdict
from pathlib import Path
from typing import Any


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


def fit_transition_model(rows: list[dict[str, Any]], alpha: float = 0.5) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[_transition_key(row)].append(row)

    prior = _fit_group("__prior__", rows, alpha)
    model = {transition: _fit_group(transition, group, alpha) for transition, group in grouped.items()}
    return model, prior


def leave_one_scenario_calibration(
    rows: list[dict[str, Any]],
    *,
    risk_threshold: float = 0.10,
    cost_threshold: float = 0.0,
    alpha: float = 0.5,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    scenarios = sorted({str(row["scenario"]) for row in rows})
    scored_rows: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    for scenario in scenarios:
        train = [row for row in rows if str(row["scenario"]) != scenario]
        holdout = [row for row in rows if str(row["scenario"]) == scenario]
        model, prior = fit_transition_model(train, alpha=alpha)
        scenario_scores: list[dict[str, Any]] = []
        for row in holdout:
            transition = _transition_key(row)
            estimate = model.get(transition, prior)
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
                "transition_key": transition,
                "intent_transition": row.get("intent_transition", ""),
                "action_type_transition": row.get("action_type_transition", ""),
                "actual_safe_target": _safe_target(row),
                "actual_cost_target": _float(row.get("replacement_cost_target")),
                "predicted_safe_target": 0 if predicted_unsafe else 1,
                "predicted_unsafe": bool(predicted_unsafe),
                "predicted_unsafe_risk": float(estimate["unsafe_risk"]),
                "predicted_mean_cost": float(estimate["mean_replacement_cost_target"]),
                "train_rows_for_transition": int(estimate["rows"]),
                "used_prior": transition not in model,
            }
            scenario_scores.append(scored)
            scored_rows.append(scored)
        summary_rows.append(_calibration_summary(scenario, scenario_scores))
    return scored_rows, summary_rows


def transition_risk_rows(rows: list[dict[str, Any]], *, alpha: float = 0.5) -> list[dict[str, Any]]:
    model, _ = fit_transition_model(rows, alpha=alpha)
    return [model[key] for key in sorted(model)]


def write_outputs(
    out_dir: Path,
    scored_rows: list[dict[str, Any]],
    summary_rows: list[dict[str, Any]],
    transition_rows: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    _write_csv(out_dir / "calibration_rows.csv", scored_rows)
    _write_csv(out_dir / "calibration_summary.csv", summary_rows)
    _write_csv(out_dir / "calibrated_transition_risk.csv", transition_rows)
    _write_report(out_dir / "replacement_safety_calibration.md", summary_rows, transition_rows)


def _fit_group(transition: str, rows: list[dict[str, Any]], alpha: float) -> dict[str, Any]:
    total = len(rows)
    unsafe = sum(1 for row in rows if _safe_target(row) == 0)
    cost_values = [_float(row.get("replacement_cost_target")) for row in rows]
    unsafe_risk = (unsafe + alpha) / (total + 2.0 * alpha) if total else 0.5
    return {
        "transition_key": transition,
        "intent_transition": _first(rows, "intent_transition"),
        "action_type_transition": _first(rows, "action_type_transition"),
        "rows": total,
        "unsafe_rows": unsafe,
        "safe_rows": total - unsafe,
        "unsafe_risk": unsafe_risk,
        "mean_replacement_cost_target": _mean(cost_values),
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
        "accuracy": correct / total if total else 0.0,
        "unsafe_recall": harmful_caught / actual_unsafe if actual_unsafe else "",
        "safe_keep_rate": safe_kept / actual_safe if actual_safe else "",
        "mean_predicted_unsafe_risk": _mean(row["predicted_unsafe_risk"] for row in rows),
        "mean_actual_cost_target": _mean(row["actual_cost_target"] for row in rows),
        "reading": _summary_reading(actual_unsafe, harmful_missed, safe_suppressed),
    }


def _summary_reading(actual_unsafe: int, harmful_missed: int, safe_suppressed: int) -> str:
    if harmful_missed > 0:
        return "misses_harmful_replacements"
    if actual_unsafe == 0 and safe_suppressed > 0:
        return "over_suppresses_safe_holdout"
    if safe_suppressed > 0:
        return "catches_harmful_but_over_suppresses"
    return "calibrated_on_holdout"


def _transition_key(row: dict[str, Any]) -> str:
    return f"{row.get('intent_transition', '')}|{row.get('action_type_transition', '')}"


def _safe_target(row: dict[str, Any]) -> int:
    return int(float(row.get("replacement_safe_target", 0) or 0))


def _first(rows: list[dict[str, Any]], field: str) -> str:
    for row in rows:
        value = str(row.get(field, "") or "")
        if value:
            return value
    return ""


def _float(value: Any) -> float:
    try:
        return float(value or 0.0)
    except (TypeError, ValueError):
        return 0.0


def _mean(values) -> float:
    values = [float(value) for value in values]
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


def _write_report(path: Path, summary_rows: list[dict[str, Any]], transition_rows: list[dict[str, Any]]) -> None:
    lines = [
        "# Relation Replacement-Safety Calibration",
        "",
        "This report fits a transition-level replacement-safety table and evaluates it with leave-one-scenario-out calibration. It is diagnostic only and does not control the actor.",
        "",
        "## Leave-One-Scenario-Out",
        "",
        "| scenario | rows | unsafe | predicted unsafe | caught | missed | safe suppressed | accuracy | reading |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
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
                    f"{float(row['accuracy']):.3f}",
                    str(row["reading"]),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Transition Risk Table",
            "",
            "| transition | rows | unsafe | risk | mean cost | scenarios |",
            "| --- | ---: | ---: | ---: | ---: | --- |",
        ]
    )
    for row in transition_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["transition_key"]).replace("|", " / "),
                    str(row["rows"]),
                    str(row["unsafe_rows"]),
                    f"{float(row['unsafe_risk']):.3f}",
                    f"{float(row['mean_replacement_cost_target']):.3f}",
                    str(row["scenarios"]),
                ]
            )
            + " |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Calibrate relation replacement-safety targets by scenario.")
    parser.add_argument("--target", action="append", required=True, help="Scenario target CSV, optionally label=path.")
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--risk-threshold", type=float, default=0.10)
    parser.add_argument("--cost-threshold", type=float, default=0.0)
    parser.add_argument("--alpha", type=float, default=0.5)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise SystemExit(f"output directory exists and is not empty: {args.out_dir}")

    rows: list[dict[str, Any]] = []
    for target in args.target:
        label, path = parse_target(target)
        rows.extend(load_targets(label, path))
    scored_rows, summary_rows = leave_one_scenario_calibration(
        rows,
        risk_threshold=args.risk_threshold,
        cost_threshold=args.cost_threshold,
        alpha=args.alpha,
    )
    transition_rows = transition_risk_rows(rows, alpha=args.alpha)
    write_outputs(args.out_dir, scored_rows, summary_rows, transition_rows)
    print(f"wrote {args.out_dir}")


if __name__ == "__main__":
    main()
