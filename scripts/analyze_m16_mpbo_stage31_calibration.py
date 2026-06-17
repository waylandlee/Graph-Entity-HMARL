from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from statistics import mean
from typing import Any

from scripts.analyze_m16_delta_auxiliary_head import OneHotLogisticModel, auroc_score, binary_metrics


FEATURE_SETS: dict[str, tuple[str, ...]] = {
    "allowed_context": ("target_kind", "agent"),
    "targetkind_only": ("target_kind",),
    "agent_only": ("agent",),
    "forbidden_option_reason": ("selected_option", "evidence_reason"),
    "forbidden_full_pre_action": (
        "selected_option",
        "selected_action_type",
        "evidence_reason",
        "target_kind",
        "agent",
    ),
}

METRIC_FIELDS = (
    "feature_set",
    "split",
    "method",
    "train_rows",
    "test_rows",
    "train_positive_rate",
    "test_positive_rate",
    "accuracy",
    "f1_positive",
    "balanced_accuracy",
    "auroc",
    "brier",
    "ece",
    "mean_score_positive",
    "mean_score_negative",
    "score_gap",
    "predicted_positive_rate",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage 31 offline calibration preflight for frozen M16 residual label dataset."
    )
    parser.add_argument("--dataset", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_stage31_residual_calibration")
    parser.add_argument("--epochs", type=int, default=500)
    parser.add_argument("--lr", type=float, default=0.35)
    parser.add_argument("--l2", type=float, default=0.001)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--max-brier", type=float, default=0.24)
    parser.add_argument("--max-ece", type=float, default=0.15)
    parser.add_argument("--min-auroc", type=float, default=0.60)
    parser.add_argument("--min-score-gap", type=float, default=0.05)
    parser.add_argument("--max-forbidden-auroc-gap", type=float, default=0.15)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    dataset = load_dataset(args.dataset)
    metric_rows = build_metrics(dataset, args)
    summary = build_summary(args, dataset, metric_rows)
    write_outputs(args.out_dir, summary, metric_rows)
    print(
        json.dumps(
            {
                "dataset_rows": summary["dataset_rows"],
                "positive_rows": summary["positive_rows"],
                "best_allowed_auroc": summary["best_allowed_auroc"],
                "best_allowed_brier": summary["best_allowed_brier"],
                "best_allowed_ece": summary["best_allowed_ece"],
                "stage31_calibration_gate": summary["stage31_calibration_gate"],
                "runtime_integration_gate": summary["runtime_integration_gate"],
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


def load_dataset(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(path)
    rows = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        for raw in csv.DictReader(handle):
            row = dict(raw)
            row["label"] = int(float(row["label"]))
            rows.append(row)
    return rows


def build_metrics(dataset: list[dict[str, Any]], args: argparse.Namespace) -> list[dict[str, Any]]:
    rows = []
    for split_name, train, test in split_leave_one(dataset, "diagnostic_label"):
        majority_score = positive_rate(train)
        rows.append(metric_row("majority", "leave_seed:" + split_name, "majority_rate", train, test, [majority_score] * len(test), args.threshold))
        for feature_set, feature_columns in FEATURE_SETS.items():
            rows.append(evaluate_model(feature_set, "leave_seed:" + split_name, train, test, feature_columns, args))
    return [row for row in rows if row]


def evaluate_model(
    feature_set: str,
    split: str,
    train: list[dict[str, Any]],
    test: list[dict[str, Any]],
    feature_columns: tuple[str, ...],
    args: argparse.Namespace,
) -> dict[str, Any]:
    model = OneHotLogisticModel(feature_columns=feature_columns)
    model.fit(train, epochs=args.epochs, lr=args.lr, l2=args.l2)
    scores = model.predict_proba(test)
    return metric_row(feature_set, split, "logistic_calibrator", train, test, scores, args.threshold)


def split_leave_one(rows: list[dict[str, Any]], field: str) -> list[tuple[str, list[dict[str, Any]], list[dict[str, Any]]]]:
    output = []
    for value in sorted({str(row.get(field, "")) for row in rows}):
        test = [row for row in rows if str(row.get(field, "")) == value]
        train = [row for row in rows if str(row.get(field, "")) != value]
        if train and test and len({int(row["label"]) for row in train}) == 2 and len({int(row["label"]) for row in test}) == 2:
            output.append((value, train, test))
    return output


def metric_row(
    feature_set: str,
    split: str,
    method: str,
    train: list[dict[str, Any]],
    test: list[dict[str, Any]],
    scores: list[float],
    threshold: float,
) -> dict[str, Any]:
    y_true = [int(row["label"]) for row in test]
    y_pred = [1 if score >= threshold else 0 for score in scores]
    binary = binary_metrics(y_true, y_pred, scores)
    pos_scores = [score for y, score in zip(y_true, scores) if y == 1]
    neg_scores = [score for y, score in zip(y_true, scores) if y == 0]
    mean_pos = mean(pos_scores) if pos_scores else 0.0
    mean_neg = mean(neg_scores) if neg_scores else 0.0
    return {
        "feature_set": feature_set,
        "split": split,
        "method": method,
        "train_rows": len(train),
        "test_rows": len(test),
        "train_positive_rate": positive_rate(train),
        "test_positive_rate": positive_rate(test),
        "brier": brier_score(y_true, scores),
        "ece": expected_calibration_error(y_true, scores),
        "mean_score_positive": mean_pos,
        "mean_score_negative": mean_neg,
        "score_gap": mean_pos - mean_neg,
        **binary,
    }


def positive_rate(rows: list[dict[str, Any]]) -> float:
    return sum(int(row["label"]) for row in rows) / len(rows) if rows else 0.0


def brier_score(y_true: list[int], scores: list[float]) -> float:
    return mean([(score - label) ** 2 for label, score in zip(y_true, scores)]) if y_true else 0.0


def expected_calibration_error(y_true: list[int], scores: list[float], bins: int = 10) -> float:
    if not y_true:
        return 0.0
    total = len(y_true)
    ece = 0.0
    for idx in range(bins):
        lower = idx / bins
        upper = (idx + 1) / bins
        in_bin = [
            (label, score)
            for label, score in zip(y_true, scores)
            if (lower <= score < upper) or (idx == bins - 1 and score == 1.0)
        ]
        if not in_bin:
            continue
        acc = mean([label for label, _ in in_bin])
        conf = mean([score for _, score in in_bin])
        ece += (len(in_bin) / total) * abs(acc - conf)
    return ece


def build_summary(args: argparse.Namespace, dataset: list[dict[str, Any]], metric_rows: list[dict[str, Any]]) -> dict[str, Any]:
    allowed = [row for row in metric_rows if row["feature_set"] in {"allowed_context", "targetkind_only", "agent_only"}]
    forbidden = [row for row in metric_rows if str(row["feature_set"]).startswith("forbidden")]
    majority = [row for row in metric_rows if row["feature_set"] == "majority"]
    best_allowed = best_row(allowed, key="auroc")
    best_forbidden = best_row(forbidden, key="auroc")
    mean_allowed = mean_metrics(allowed)
    mean_majority = mean_metrics(majority)
    reasons = []
    if mean_allowed["auroc"] < args.min_auroc:
        reasons.append("weak_allowed_auroc")
    if mean_allowed["brier"] > args.max_brier:
        reasons.append("weak_brier")
    if mean_allowed["ece"] > args.max_ece:
        reasons.append("weak_calibration_ece")
    if mean_allowed["score_gap"] < args.min_score_gap:
        reasons.append("weak_positive_negative_score_gap")
    if best_forbidden and best_allowed and float(best_forbidden["auroc"]) - float(best_allowed["auroc"]) > args.max_forbidden_auroc_gap:
        reasons.append("forbidden_features_substantially_better")

    if not reasons:
        gate = "pass_to_offline_calibrated_report"
    elif "forbidden_features_substantially_better" in reasons:
        gate = "partial_refine_features_before_calibrated_report"
    else:
        gate = "hold_calibration_not_reliable"

    return {
        "label": args.label,
        "dataset": str(args.dataset),
        "dataset_rows": len(dataset),
        "positive_rows": sum(int(row["label"]) for row in dataset),
        "negative_rows": len(dataset) - sum(int(row["label"]) for row in dataset),
        "positive_rate": positive_rate(dataset),
        "metric_rows": len(metric_rows),
        "mean_majority_auroc": mean_majority["auroc"],
        "mean_majority_brier": mean_majority["brier"],
        "mean_allowed_auroc": mean_allowed["auroc"],
        "mean_allowed_brier": mean_allowed["brier"],
        "mean_allowed_ece": mean_allowed["ece"],
        "mean_allowed_score_gap": mean_allowed["score_gap"],
        "best_allowed_feature_set": best_allowed.get("feature_set", "") if best_allowed else "",
        "best_allowed_auroc": float(best_allowed.get("auroc", 0.0)) if best_allowed else 0.0,
        "best_allowed_brier": float(best_allowed.get("brier", 0.0)) if best_allowed else 0.0,
        "best_allowed_ece": float(best_allowed.get("ece", 0.0)) if best_allowed else 0.0,
        "best_forbidden_feature_set": best_forbidden.get("feature_set", "") if best_forbidden else "",
        "best_forbidden_auroc": float(best_forbidden.get("auroc", 0.0)) if best_forbidden else 0.0,
        "stage31_calibration_gate": gate,
        "gate_reasons": ";".join(reasons),
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "runtime_integration_gate_reason": (
            "Stage 31 is an offline calibration preflight over a frozen residual label dataset. "
            "It cannot authorize runtime integration, trigger-head training, PPO/MAPPO, or larger evaluation."
        ),
        "command": " ".join(sys.argv),
    }


def best_row(rows: list[dict[str, Any]], key: str) -> dict[str, Any]:
    return max(rows, key=lambda row: float(row[key]), default={})


def mean_metrics(rows: list[dict[str, Any]]) -> dict[str, float]:
    fields = ("auroc", "brier", "ece", "score_gap")
    output = {}
    for field in fields:
        values = [float(row[field]) for row in rows if row.get(field) not in (None, "")]
        output[field] = mean(values) if values else 0.0
    return output


def write_outputs(out_dir: Path, summary: dict[str, Any], metric_rows: list[dict[str, Any]]) -> None:
    with (out_dir / "m16_mpbo_stage31_calibration_metrics.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=METRIC_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(metric_rows)
    (out_dir / "m16_mpbo_stage31_calibration_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary), encoding="utf-8")


def render_summary_md(summary: dict[str, Any]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- dataset_rows: {summary['dataset_rows']}",
        f"- positive_rows: {summary['positive_rows']}",
        f"- negative_rows: {summary['negative_rows']}",
        f"- mean_majority_auroc: {float(summary['mean_majority_auroc']):.4f}",
        f"- mean_majority_brier: {float(summary['mean_majority_brier']):.4f}",
        f"- mean_allowed_auroc: {float(summary['mean_allowed_auroc']):.4f}",
        f"- mean_allowed_brier: {float(summary['mean_allowed_brier']):.4f}",
        f"- mean_allowed_ece: {float(summary['mean_allowed_ece']):.4f}",
        f"- mean_allowed_score_gap: {float(summary['mean_allowed_score_gap']):.4f}",
        f"- best_allowed_feature_set: {summary['best_allowed_feature_set']}",
        f"- best_allowed_auroc: {float(summary['best_allowed_auroc']):.4f}",
        f"- best_allowed_brier: {float(summary['best_allowed_brier']):.4f}",
        f"- best_allowed_ece: {float(summary['best_allowed_ece']):.4f}",
        f"- best_forbidden_feature_set: {summary['best_forbidden_feature_set']}",
        f"- best_forbidden_auroc: {float(summary['best_forbidden_auroc']):.4f}",
        f"- stage31_calibration_gate: {summary['stage31_calibration_gate']}",
        f"- gate_reasons: {summary['gate_reasons'] or 'none'}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        "",
        "## Interpretation",
        "",
        summary["runtime_integration_gate_reason"],
        "",
    ]
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
