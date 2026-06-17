from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any


GROUP_FAMILIES: dict[str, tuple[str, ...]] = {
    "overall": (),
    "behavior": ("behavior_label",),
    "candidate": ("candidate",),
    "scenario": ("scenario",),
    "behavior_scenario": ("behavior_label", "scenario"),
    "scenario_step": ("scenario", "step_bucket"),
    "scenario_agent": ("scenario", "agent"),
    "scenario_target": ("scenario", "return_target_bucket"),
    "behavior_scenario_target": ("behavior_label", "scenario", "return_target_bucket"),
    "agent_target": ("agent", "return_target_bucket"),
}


def label_path(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("Expected LABEL=VALUE_PREDICTIONS_JSONL_OR_RUN_DIR")
    label, path = value.split("=", 1)
    label = label.strip()
    if not label:
        raise argparse.ArgumentTypeError("LABEL cannot be empty")
    return label, Path(path)


def load_value_predictions(inputs: list[tuple[str, Path]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for behavior_label, path in inputs:
        jsonl_path = path / "value_predictions.jsonl" if path.is_dir() else path
        with jsonl_path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                if not line.strip():
                    continue
                raw = json.loads(line)
                target = _float(raw.get("return_target", 0.0))
                step = int(_float(raw.get("step", 0), 0))
                base = {
                    "behavior_label": behavior_label,
                    "source_file": str(jsonl_path),
                    "source_line": line_number,
                    "scenario": str(raw.get("scenario", "")),
                    "episode": int(_float(raw.get("episode", 0), 0)),
                    "step": step,
                    "step_bucket": step_bucket(step),
                    "agent": str(raw.get("agent", "")),
                    "return_target": target,
                    "return_target_bucket": return_target_bucket(target),
                    "return_target_nonzero": int(abs(target) > 1e-9),
                }
                values = raw.get("values", {})
                if not isinstance(values, dict):
                    continue
                for candidate, prediction in values.items():
                    value = _float(prediction)
                    abs_error = abs(value - target)
                    rows.append(
                        {
                            **base,
                            "candidate": str(candidate),
                            "value_prediction": value,
                            "error": value - target,
                            "abs_error": abs_error,
                            "squared_error": abs_error * abs_error,
                        }
                    )
    return rows


def candidate_names(rows: list[dict[str, Any]]) -> list[str]:
    return sorted({str(row["candidate"]) for row in rows})


def build_group_summary(
    rows: list[dict[str, Any]],
    *,
    reference: str,
    families: list[str],
    min_rows: int,
    min_rmse_improvement: float,
    min_mae_improvement: float,
    min_better_rate: float,
    require_nonzero_target: bool,
) -> list[dict[str, Any]]:
    by_sample = _sample_index(rows)
    candidate_rows: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row["candidate"] == reference:
            continue
        sample_key = _sample_key(row)
        reference_row = by_sample.get((sample_key, reference))
        if not reference_row:
            continue
        enriched = dict(row)
        enriched["reference_abs_error"] = reference_row["abs_error"]
        enriched["reference_squared_error"] = reference_row["squared_error"]
        enriched["abs_error_improvement"] = float(reference_row["abs_error"]) - float(row["abs_error"])
        enriched["squared_error_improvement"] = float(reference_row["squared_error"]) - float(row["squared_error"])
        enriched["candidate_better_abs"] = int(float(enriched["abs_error_improvement"]) > 0.0)
        for family in families:
            candidate_rows[(family, group_key(enriched, family))].append(enriched)

    summary: list[dict[str, Any]] = []
    for (family, key), group_rows in sorted(candidate_rows.items()):
        by_candidate: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in group_rows:
            by_candidate[str(row["candidate"])].append(row)
        for candidate, candidate_group_rows in sorted(by_candidate.items()):
            summary.append(
                summary_row(
                    family=family,
                    group_key_value=key,
                    candidate=candidate,
                    reference=reference,
                    rows=candidate_group_rows,
                    min_rows=min_rows,
                    min_rmse_improvement=min_rmse_improvement,
                    min_mae_improvement=min_mae_improvement,
                    min_better_rate=min_better_rate,
                    require_nonzero_target=require_nonzero_target,
                )
            )
    return summary


def summary_row(
    *,
    family: str,
    group_key_value: str,
    candidate: str,
    reference: str,
    rows: list[dict[str, Any]],
    min_rows: int,
    min_rmse_improvement: float,
    min_mae_improvement: float,
    min_better_rate: float,
    require_nonzero_target: bool,
) -> dict[str, Any]:
    candidate_abs = [float(row["abs_error"]) for row in rows]
    reference_abs = [float(row["reference_abs_error"]) for row in rows]
    candidate_sq = [float(row["squared_error"]) for row in rows]
    reference_sq = [float(row["reference_squared_error"]) for row in rows]
    targets = [float(row["return_target"]) for row in rows]
    nonzero_rows = sum(1 for target in targets if abs(target) > 1e-9)
    candidate_mae = _mean(candidate_abs)
    reference_mae = _mean(reference_abs)
    candidate_rmse = math.sqrt(_mean(candidate_sq))
    reference_rmse = math.sqrt(_mean(reference_sq))
    better_rate = _mean([float(row["candidate_better_abs"]) for row in rows])
    mae_improvement = reference_mae - candidate_mae
    rmse_improvement = reference_rmse - candidate_rmse
    calibration_candidate = (
        len(rows) >= min_rows
        and rmse_improvement >= min_rmse_improvement
        and mae_improvement >= min_mae_improvement
        and better_rate >= min_better_rate
        and (not require_nonzero_target or nonzero_rows == len(rows))
    )
    rejection_reasons: list[str] = []
    if len(rows) < min_rows:
        rejection_reasons.append("insufficient_rows")
    if rmse_improvement < min_rmse_improvement:
        rejection_reasons.append("insufficient_rmse_improvement")
    if mae_improvement < min_mae_improvement:
        rejection_reasons.append("insufficient_mae_improvement")
    if better_rate < min_better_rate:
        rejection_reasons.append("insufficient_better_rate")
    if require_nonzero_target and nonzero_rows != len(rows):
        rejection_reasons.append("contains_zero_return_targets")
    return {
        "group_family": family,
        "group_key": group_key_value,
        "candidate": candidate,
        "reference": reference,
        "rows": len(rows),
        "nonzero_target_rows": nonzero_rows,
        "target_mean": _mean(targets),
        "target_min": min(targets, default=0.0),
        "target_max": max(targets, default=0.0),
        "candidate_mae": candidate_mae,
        "reference_mae": reference_mae,
        "mae_improvement": mae_improvement,
        "candidate_rmse": candidate_rmse,
        "reference_rmse": reference_rmse,
        "rmse_improvement": rmse_improvement,
        "candidate_better_abs_rate": better_rate,
        "calibration_slice_candidate": int(calibration_candidate),
        "rejection_reasons": ";".join(rejection_reasons),
        "reading": "calibration_slice_candidate" if calibration_candidate else reading(mae_improvement, rmse_improvement),
    }


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    rows: list[dict[str, Any]],
    summary: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    candidates = [row for row in summary if int(row["calibration_slice_candidate"]) == 1]
    summary_fields = _fieldnames(summary)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _write_csv(out_dir / "critic_value_calibration_rows.csv", rows)
    _write_csv(out_dir / "critic_value_calibration_summary.csv", summary, fieldnames=summary_fields)
    _write_csv(out_dir / "critic_value_calibration_candidates.csv", candidates, fieldnames=summary_fields)
    write_report(out_dir / "critic_value_calibration_audit.md", config=config, summary=summary, candidates=candidates)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit critic value calibration slices from off-policy predictions.")
    parser.add_argument("--input", action="append", required=True, type=label_path, help="LABEL=value_predictions.jsonl or run dir")
    parser.add_argument("--reference", required=True)
    parser.add_argument("--family", action="append", choices=sorted(GROUP_FAMILIES))
    parser.add_argument("--min-rows", type=int, default=20)
    parser.add_argument("--min-rmse-improvement", type=float, default=0.05)
    parser.add_argument("--min-mae-improvement", type=float, default=0.0)
    parser.add_argument("--min-better-rate", type=float, default=0.55)
    parser.add_argument("--require-nonzero-target", action="store_true")
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="critic_value_calibration")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    if args.min_rows < 1:
        raise ValueError("--min-rows must be positive")
    if args.min_rmse_improvement < 0.0:
        raise ValueError("--min-rmse-improvement cannot be negative")
    if args.min_mae_improvement < 0.0:
        raise ValueError("--min-mae-improvement cannot be negative")
    if not 0.0 <= args.min_better_rate <= 1.0:
        raise ValueError("--min-better-rate must be in [0, 1]")

    rows = load_value_predictions(args.input)
    names = candidate_names(rows)
    if args.reference not in names:
        raise ValueError(f"Reference candidate not found: {args.reference}")
    families = args.family or list(GROUP_FAMILIES)
    summary = build_group_summary(
        rows,
        reference=args.reference,
        families=families,
        min_rows=args.min_rows,
        min_rmse_improvement=args.min_rmse_improvement,
        min_mae_improvement=args.min_mae_improvement,
        min_better_rate=args.min_better_rate,
        require_nonzero_target=args.require_nonzero_target,
    )
    config = {
        "label": args.label,
        "inputs": [{"label": label, "path": str(path)} for label, path in args.input],
        "reference": args.reference,
        "candidate_names": names,
        "families": families,
        "min_rows": args.min_rows,
        "min_rmse_improvement": args.min_rmse_improvement,
        "min_mae_improvement": args.min_mae_improvement,
        "min_better_rate": args.min_better_rate,
        "require_nonzero_target": args.require_nonzero_target,
        "rows": len(rows),
        "command": " ".join(sys.argv),
    }
    write_outputs(args.out_dir, config=config, rows=rows, summary=summary)
    result = {
        "rows": len(rows),
        "summary_rows": len(summary),
        "calibration_slice_candidates": sum(1 for row in summary if int(row["calibration_slice_candidate"]) == 1),
    }
    print(json.dumps(result, sort_keys=True))
    return 0


def _sample_index(rows: list[dict[str, Any]]) -> dict[tuple[tuple[Any, ...], str], dict[str, Any]]:
    indexed: dict[tuple[tuple[Any, ...], str], dict[str, Any]] = {}
    for row in rows:
        indexed[(_sample_key(row), str(row["candidate"]))] = row
    return indexed


def _sample_key(row: dict[str, Any]) -> tuple[Any, ...]:
    return (
        row["behavior_label"],
        row["source_file"],
        row["source_line"],
        row["scenario"],
        row["episode"],
        row["step"],
        row["agent"],
    )


def group_key(row: dict[str, Any], family: str) -> str:
    fields = GROUP_FAMILIES[family]
    if not fields:
        return "overall"
    return "|".join(f"{field}={row.get(field, '')}" for field in fields)


def step_bucket(step: int) -> str:
    if step <= 2:
        return "early_0_2"
    if step <= 9:
        return "mid_3_9"
    return "late_10_plus"


def return_target_bucket(target: float) -> str:
    if abs(target) <= 1e-9:
        return "target_zero"
    if target > 0.0:
        return "target_positive"
    if target > -1.0:
        return "target_neg_lt_1"
    if target > -5.0:
        return "target_neg_1_to_5"
    return "target_neg_ge_5"


def reading(mae_improvement: float, rmse_improvement: float) -> str:
    if mae_improvement > 0.0 and rmse_improvement > 0.0:
        return "candidate_better_but_below_gate"
    if mae_improvement > 0.0 and rmse_improvement <= 0.0:
        return "mae_only_improvement"
    if rmse_improvement > 0.0 and mae_improvement <= 0.0:
        return "rmse_only_improvement"
    return "candidate_not_better"


def write_report(
    path: Path,
    *,
    config: dict[str, Any],
    summary: list[dict[str, Any]],
    candidates: list[dict[str, Any]],
) -> None:
    lines = [
        f"# {config['label']}",
        "",
        "## Inputs",
        "",
    ]
    for item in config["inputs"]:
        lines.append(f"- `{item['label']}`: `{item['path']}`")
    lines.extend(
        [
            "",
            f"- Reference: `{config['reference']}`",
            f"- Rows: {config['rows']}",
            f"- Calibration slice candidates: {len(candidates)}",
            "",
            "## Top Improvements",
            "",
            "| family | key | candidate | rows | nonzero | mae delta | rmse delta | better rate | gate |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    top = sorted(summary, key=lambda row: (float(row["rmse_improvement"]), float(row["mae_improvement"])), reverse=True)
    for row in top[:25]:
        lines.append(
            f"| {row['group_family']} | `{row['group_key']}` | {row['candidate']} | {row['rows']} | "
            f"{row['nonzero_target_rows']} | {float(row['mae_improvement']):.3f} | "
            f"{float(row['rmse_improvement']):.3f} | {float(row['candidate_better_abs_rate']):.3f} | "
            f"{row['calibration_slice_candidate']} |"
        )
    if not candidates:
        lines.extend(
            [
                "",
                "No slice met the strict calibration gate. Treat any local MAE/RMSE gains as diagnostic only.",
            ]
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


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
