from __future__ import annotations

import argparse
import csv
import hashlib
import re
from collections import defaultdict
from pathlib import Path
from typing import Any


LOCAL_FEATURES = (
    "agent",
    "baseline_intent",
    "candidate_intent",
    "baseline_action_type",
    "candidate_action_type",
    "baseline_action_label_norm",
    "candidate_action_label_norm",
    "step_exact",
    "step_bucket",
)


def load_rows(label: str, path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        for raw in reader:
            row: dict[str, Any] = dict(raw)
            row["scenario"] = label
            row["baseline_action_label_norm"] = normalize_action_label(str(row.get("baseline_action_label", "")))
            row["candidate_action_label_norm"] = normalize_action_label(str(row.get("candidate_action_label", "")))
            row["step_exact"] = str(int(_float(row.get("step", 0))))
            row["step_bucket"] = step_bucket(_float(row.get("step", 0)))
            rows.append(row)
    return rows


def parse_input(value: str) -> tuple[str, Path]:
    if "=" in value:
        label, path = value.split("=", 1)
        return label.strip(), Path(path)
    path = Path(value)
    return path.parent.name, path


def normalize_action_label(label: str) -> str:
    label = re.sub(r"\s+\([^)]+\)", "", label)
    return " ".join(label.split())


def step_bucket(step: float) -> str:
    value = int(step)
    if value <= 2:
        return "early_0_2"
    if value <= 6:
        return "early_3_6"
    if value <= 12:
        return "mid_7_12"
    return "late_13_plus"


def local_signature(row: dict[str, Any]) -> tuple[str, str]:
    parts = [f"{feature}={row.get(feature, '')}" for feature in LOCAL_FEATURES]
    signature = "|".join(parts)
    digest = hashlib.sha1(signature.encode("utf-8")).hexdigest()[:12]
    return digest, signature


def fit_local_model(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    signatures: dict[str, str] = {}
    for row in rows:
        key, signature = local_signature(row)
        grouped[key].append(row)
        signatures[key] = signature
    return {
        key: _fit_group(key, signatures[key], group)
        for key, group in grouped.items()
    }


def leave_one_scenario_local_calibration(
    rows: list[dict[str, Any]],
    *,
    cost_threshold: float = 0.0,
    conservative_unknown_safe: bool = True,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    scenarios = sorted({str(row["scenario"]) for row in rows})
    global_model = fit_local_model(rows)
    scored_rows: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    for scenario in scenarios:
        train = [row for row in rows if str(row["scenario"]) != scenario]
        holdout = [row for row in rows if str(row["scenario"]) == scenario]
        model = fit_local_model(train)
        scenario_scores: list[dict[str, Any]] = []
        for row in holdout:
            key, signature = local_signature(row)
            estimate = model.get(key)
            if estimate is None:
                predicted_unsafe = not conservative_unknown_safe
                train_rows = 0
                unsafe_rows = 0
                safe_rows = 0
                conflict = False
                mean_delta = 0.0
                mean_cost = 0.0
            else:
                train_rows = int(estimate["rows"])
                unsafe_rows = int(estimate["unsafe_rows"])
                safe_rows = int(estimate["safe_rows"])
                conflict = unsafe_rows > 0 and safe_rows > 0
                mean_delta = float(estimate["mean_single_intervention_return_delta"])
                mean_cost = float(estimate["mean_single_intervention_cost"])
                predicted_unsafe = unsafe_rows > 0 and not conflict and mean_cost > cost_threshold
            actual_unsafe = is_harmful(row, cost_threshold=cost_threshold)
            scored = {
                "scenario": scenario,
                "label": row.get("label", ""),
                "row_id": row.get("row_id", ""),
                "episode": row.get("episode", ""),
                "step": row.get("step", ""),
                "step_bucket": row.get("step_bucket", ""),
                "agent": row.get("agent", ""),
                "signature_key": key,
                "signature": signature,
                "baseline_intent": row.get("baseline_intent", ""),
                "candidate_intent": row.get("candidate_intent", ""),
                "intent_transition": f"{row.get('baseline_intent', '')}->{row.get('candidate_intent', '')}",
                "action_type_transition": f"{row.get('baseline_action_type', '')}->{row.get('candidate_action_type', '')}",
                "baseline_action_label_norm": row.get("baseline_action_label_norm", ""),
                "candidate_action_label_norm": row.get("candidate_action_label_norm", ""),
                "actual_unsafe": actual_unsafe,
                "actual_label": row.get("single_intervention_label", ""),
                "actual_return_delta": _float(row.get("single_intervention_return_delta", 0.0)),
                "predicted_unsafe": predicted_unsafe,
                "predicted_safe_target": 0 if predicted_unsafe else 1,
                "train_rows_for_signature": train_rows,
                "train_unsafe_rows": unsafe_rows,
                "train_safe_rows": safe_rows,
                "signature_conflict": conflict,
                "used_unknown_safe_prior": estimate is None and conservative_unknown_safe,
                "predicted_mean_delta": mean_delta,
                "predicted_mean_cost": mean_cost,
                "global_rows_for_signature": int(global_model.get(key, {}).get("rows", 0)),
                "global_unsafe_rows": int(global_model.get(key, {}).get("unsafe_rows", 0)),
                "global_safe_rows": int(global_model.get(key, {}).get("safe_rows", 0)),
            }
            scenario_scores.append(scored)
            scored_rows.append(scored)
        summary_rows.append(_summary(scenario, scenario_scores))

    signature_rows = sorted(global_model.values(), key=lambda row: (-int(row["rows"]), str(row["signature_key"])))
    return scored_rows, summary_rows, signature_rows


def write_outputs(
    out_dir: Path,
    scored_rows: list[dict[str, Any]],
    summary_rows: list[dict[str, Any]],
    signature_rows: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    _write_csv(out_dir / "single_intervention_calibration_rows.csv", scored_rows)
    _write_csv(out_dir / "single_intervention_calibration_summary.csv", summary_rows)
    _write_csv(out_dir / "single_intervention_signature_risk.csv", signature_rows)
    _write_report(out_dir / "single_intervention_safety_calibration.md", summary_rows, signature_rows)


def is_harmful(row: dict[str, Any], *, cost_threshold: float = 0.0) -> bool:
    if str(row.get("single_intervention_label", "")).lower() == "harmful":
        return True
    return -_float(row.get("single_intervention_return_delta", 0.0)) > cost_threshold


def _fit_group(signature_key: str, signature: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    unsafe = sum(1 for row in rows if is_harmful(row))
    deltas = [_float(row.get("single_intervention_return_delta", 0.0)) for row in rows]
    costs = [max(0.0, -delta) for delta in deltas]
    scenarios = sorted({str(row.get("scenario", "")) for row in rows if row.get("scenario", "")})
    labels = sorted({str(row.get("single_intervention_label", "")) for row in rows})
    return {
        "signature_key": signature_key,
        "signature": signature,
        "rows": len(rows),
        "unsafe_rows": unsafe,
        "safe_rows": len(rows) - unsafe,
        "mean_single_intervention_return_delta": _mean(deltas),
        "min_single_intervention_return_delta": min(deltas) if deltas else 0.0,
        "mean_single_intervention_cost": _mean(costs),
        "scenarios": ";".join(scenarios),
        "labels": ";".join(labels),
    }


def _summary(scenario: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    total = len(rows)
    actual_unsafe = sum(1 for row in rows if bool(row["actual_unsafe"]))
    actual_safe = total - actual_unsafe
    predicted_unsafe = sum(1 for row in rows if bool(row["predicted_unsafe"]))
    harmful_caught = sum(1 for row in rows if bool(row["actual_unsafe"]) and bool(row["predicted_unsafe"]))
    harmful_missed = actual_unsafe - harmful_caught
    safe_suppressed = sum(1 for row in rows if not bool(row["actual_unsafe"]) and bool(row["predicted_unsafe"]))
    safe_kept = actual_safe - safe_suppressed
    conflict_rows = sum(1 for row in rows if bool(row["signature_conflict"]))
    unknown_safe_rows = sum(1 for row in rows if bool(row["used_unknown_safe_prior"]))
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
        "signature_conflict_rows": conflict_rows,
        "unknown_safe_prior_rows": unknown_safe_rows,
        "accuracy": correct / total if total else 0.0,
        "unsafe_recall": harmful_caught / actual_unsafe if actual_unsafe else "",
        "safe_keep_rate": safe_kept / actual_safe if actual_safe else "",
        "reading": _reading(actual_unsafe, harmful_missed, safe_suppressed, unknown_safe_rows),
    }


def _reading(actual_unsafe: int, harmful_missed: int, safe_suppressed: int, unknown_safe_rows: int) -> str:
    if harmful_missed:
        return "misses_harmful_local_replacements"
    if safe_suppressed:
        return "over_suppresses_neutral_local_replacements"
    if actual_unsafe == 0 and unknown_safe_rows:
        return "neutral_holdout_kept_by_unknown_safe_prior"
    return "local_temporal_signature_gate_pass"


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _write_report(
    path: Path,
    summary_rows: list[dict[str, Any]],
    signature_rows: list[dict[str, Any]],
) -> None:
    lines = [
        "# Single-intervention Replacement Safety Calibration",
        "",
        "This diagnostic fits local temporal signatures from clean one-replacement counterfactual rows. Unknown signatures are kept safe by default, so this is a conservative suppressor, not an actor policy.",
        "",
        "## Summary",
        "",
        "| scenario | rows | unsafe | predicted unsafe | caught | missed | safe suppressed | safe kept | accuracy | reading |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in summary_rows:
        lines.append(
            "| {scenario} | {rows} | {actual_unsafe_rows} | {predicted_unsafe_rows} | {harmful_caught_rows} | {harmful_missed_rows} | {safe_suppressed_rows} | {safe_kept_rows} | {accuracy:.3f} | {reading} |".format(
                **row
            )
        )
    lines.extend(
        [
            "",
            "## Unsafe Signatures",
            "",
            "| signature | rows | unsafe | safe | mean delta | scenarios |",
            "| --- | ---: | ---: | ---: | ---: | --- |",
        ]
    )
    unsafe = [row for row in signature_rows if int(row["unsafe_rows"]) > 0]
    for row in unsafe[:20]:
        lines.append(
            "| `{signature_key}` | {rows} | {unsafe_rows} | {safe_rows} | {mean_single_intervention_return_delta:.3f} | {scenarios} |".format(
                **row
            )
        )
    if not unsafe:
        lines.append("|  |  |  |  |  |  |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def _float(value: Any) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Calibrate local safety signatures from single-intervention replacement rows.")
    parser.add_argument("--input", action="append", required=True, help="Scenario label and CSV path, e.g. default=path.csv")
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--cost-threshold", type=float, default=0.0)
    parser.add_argument("--unknown-unsafe", action="store_true", help="Treat unseen signatures as unsafe. Default keeps them safe.")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    rows: list[dict[str, Any]] = []
    for value in args.input:
        label, path = parse_input(value)
        rows.extend(load_rows(label, path))
    if not rows:
        raise ValueError("No single-intervention rows loaded.")

    scored, summary, signatures = leave_one_scenario_local_calibration(
        rows,
        cost_threshold=args.cost_threshold,
        conservative_unknown_safe=not args.unknown_unsafe,
    )
    write_outputs(args.out_dir, scored, summary, signatures)
    overall = {
        "rows": len(scored),
        "scenarios": ";".join(row["scenario"] for row in summary),
        "harmful_caught_rows": sum(int(row["harmful_caught_rows"]) for row in summary),
        "harmful_missed_rows": sum(int(row["harmful_missed_rows"]) for row in summary),
        "safe_suppressed_rows": sum(int(row["safe_suppressed_rows"]) for row in summary),
        "safe_kept_rows": sum(int(row["safe_kept_rows"]) for row in summary),
    }
    print(overall)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
