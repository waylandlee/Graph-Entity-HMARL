from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from statistics import mean
from typing import Any

from scripts.analyze_m16_delta_auxiliary_head import OneHotLogisticModel, binary_metrics


DATASET_FIELDS = (
    "row_index",
    "diagnostic_label",
    "run_id",
    "episode",
    "step",
    "agent",
    "target_key",
    "target_kind",
    "selected_option",
    "selected_action_type",
    "evidence_reason",
    "reward_t",
    "future5_sum",
    "future5_bad",
    "label",
    "label_name",
)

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
    "predicted_positive_rate",
    "unseen_target_rate",
    "unseen_agent_rate",
)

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

FORBIDDEN_LABEL_INPUTS = (
    "selected_option",
    "selected_action_type",
    "evidence_reason",
    "future1_sum",
    "future1_bad",
    "future20_sum",
    "future20_bad",
    "delta_label",
    "desired_delta",
    "neutral_delta",
    "adverse_delta",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Stage 30 label specification and leakage/heldout audit for "
            "reward_neutral_future5_safe_residual."
        )
    )
    parser.add_argument("--delta-diagnostic", action="append", required=True, type=_label_path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_stage30_residual_label_spec_audit")
    parser.add_argument("--epochs", type=int, default=500)
    parser.add_argument("--lr", type=float, default=0.35)
    parser.add_argument("--l2", type=float, default=0.001)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--max-allowed-f1", type=float, default=0.80)
    parser.add_argument("--max-allowed-balacc", type=float, default=0.80)
    parser.add_argument("--max-forbidden-f1", type=float, default=0.95)
    parser.add_argument("--max-forbidden-balacc", type=float, default=0.95)
    parser.add_argument("--min-positive-rows", type=int, default=50)
    parser.add_argument("--min-negative-rows", type=int, default=50)
    parser.add_argument("--min-positive-run-labels", type=int, default=3)
    parser.add_argument("--min-positive-agents", type=int, default=3)
    parser.add_argument("--min-positive-targets", type=int, default=10)
    parser.add_argument("--max-top-positive_profile_rate", type=float, default=0.35)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    raw_rows: list[dict[str, Any]] = []
    for label, path in args.delta_diagnostic:
        raw_rows.extend(load_rows(label, path / "m16_observation_delta_rows.csv"))
    dataset = build_dataset(raw_rows)
    metric_rows = build_metrics(dataset, args)
    summary = build_summary(args, raw_rows, dataset, metric_rows)
    write_outputs(args.out_dir, dataset, metric_rows, summary)
    print(
        json.dumps(
            {
                "raw_rows": summary["raw_rows"],
                "dataset_rows": summary["dataset_rows"],
                "positive_rows": summary["positive_rows"],
                "negative_rows": summary["negative_rows"],
                "best_allowed_f1_positive": summary["best_allowed_f1_positive"],
                "best_forbidden_f1_positive": summary["best_forbidden_f1_positive"],
                "stage30_label_spec_gate": summary["stage30_label_spec_gate"],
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


def build_dataset(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    output = []
    for index, row in enumerate(rows):
        if to_float(row.get("reward_t")) != 0.0:
            continue
        item = dict(row)
        item["row_index"] = index
        item["label"] = int(to_float(row.get("future5_sum")) >= 0.0 and to_int(row.get("future5_bad")) == 0)
        item["label_name"] = "residual_future5_safe" if item["label"] else "residual_future5_unsafe"
        output.append(item)
    return output


def build_metrics(dataset: list[dict[str, Any]], args: argparse.Namespace) -> list[dict[str, Any]]:
    metrics = []
    for feature_set, feature_columns in FEATURE_SETS.items():
        for split_name, train, test in split_leave_one(dataset, "diagnostic_label"):
            metrics.append(evaluate(feature_set, "leave_seed:" + split_name, train, test, feature_columns, args))
        for split_name, train, test in split_leave_one(dataset, "agent"):
            metrics.append(evaluate(feature_set, "leave_agent:" + split_name, train, test, feature_columns, args))
        for split_name, train, test in split_leave_one(dataset, "target_kind"):
            metrics.append(evaluate(feature_set, "leave_targetkind:" + split_name, train, test, feature_columns, args))
    return [row for row in metrics if row]


def split_leave_one(rows: list[dict[str, Any]], field: str) -> list[tuple[str, list[dict[str, Any]], list[dict[str, Any]]]]:
    output = []
    for value in sorted({str(row.get(field, "")) for row in rows}):
        test = [row for row in rows if str(row.get(field, "")) == value]
        train = [row for row in rows if str(row.get(field, "")) != value]
        if viable(train, test):
            output.append((value, train, test))
    return output


def viable(train: list[dict[str, Any]], test: list[dict[str, Any]]) -> bool:
    return bool(train and test and len({int(row["label"]) for row in train}) == 2 and len({int(row["label"]) for row in test}) == 2)


def evaluate(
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
    y_true = [int(row["label"]) for row in test]
    y_pred = [1 if score >= args.threshold else 0 for score in scores]
    metric = binary_metrics(y_true, y_pred, scores)
    return {
        "feature_set": feature_set,
        "split": split,
        "method": "logistic_pre_action_head",
        "train_rows": len(train),
        "test_rows": len(test),
        "train_positive_rate": positive_rate(train),
        "test_positive_rate": positive_rate(test),
        "unseen_target_rate": unseen_rate(train, test, "target_key"),
        "unseen_agent_rate": unseen_rate(train, test, "agent"),
        **metric,
    }


def positive_rate(rows: list[dict[str, Any]]) -> float:
    return sum(int(row["label"]) for row in rows) / len(rows) if rows else 0.0


def unseen_rate(train: list[dict[str, Any]], test: list[dict[str, Any]], field: str) -> float:
    train_values = {str(row.get(field, "")) for row in train}
    return sum(1 for row in test if str(row.get(field, "")) not in train_values) / len(test) if test else 0.0


def build_summary(
    args: argparse.Namespace,
    raw_rows: list[dict[str, Any]],
    dataset: list[dict[str, Any]],
    metric_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    positives = [row for row in dataset if int(row["label"]) == 1]
    negatives = [row for row in dataset if int(row["label"]) == 0]
    allowed_rows = [row for row in metric_rows if not str(row["feature_set"]).startswith("forbidden")]
    forbidden_rows = [row for row in metric_rows if str(row["feature_set"]).startswith("forbidden")]
    best_allowed_f1 = max((float(row["f1_positive"]) for row in allowed_rows), default=0.0)
    best_allowed_bal = max((float(row["balanced_accuracy"]) for row in allowed_rows), default=0.0)
    best_forbidden_f1 = max((float(row["f1_positive"]) for row in forbidden_rows), default=0.0)
    best_forbidden_bal = max((float(row["balanced_accuracy"]) for row in forbidden_rows), default=0.0)
    top_profile_rate = top_positive_profile_rate(positives)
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
    if top_profile_rate > args.max_top_positive_profile_rate:
        reasons.append("top_positive_profile_concentration")
    if best_allowed_f1 > args.max_allowed_f1 or best_allowed_bal > args.max_allowed_balacc:
        reasons.append("allowed_context_too_predictive")
    if best_forbidden_f1 > args.max_forbidden_f1 and best_forbidden_bal > args.max_forbidden_balacc:
        reasons.append("forbidden_action_reason_shortcut")

    if not reasons:
        gate = "pass_to_residual_label_dataset_freeze"
    elif "forbidden_action_reason_shortcut" in reasons or "allowed_context_too_predictive" in reasons:
        gate = "partial_refine_label_spec_before_dataset_freeze"
    else:
        gate = "hold_label_spec_insufficient_coverage"

    return {
        "label": args.label,
        "raw_rows": len(raw_rows),
        "dataset_rows": len(dataset),
        "positive_rows": len(positives),
        "negative_rows": len(negatives),
        "positive_rate": positive_rate(dataset),
        "positive_run_labels": distinct_count(positives, "diagnostic_label"),
        "positive_agents": distinct_count(positives, "agent"),
        "positive_targets": distinct_count(positives, "target_key"),
        "top_positive_profile_rate": top_profile_rate,
        "forbidden_label_inputs": list(FORBIDDEN_LABEL_INPUTS),
        "label_definition": (
            "Use rows with reward_t == 0. Label positive iff future5_sum >= 0 and future5_bad == 0; "
            "label negative otherwise. Do not use selected_option, selected_action_type, evidence_reason, "
            "delta labels, future1, or future20 fields as label inputs."
        ),
        "metric_rows": len(metric_rows),
        "best_allowed_f1_positive": best_allowed_f1,
        "best_allowed_balanced_accuracy": best_allowed_bal,
        "best_forbidden_f1_positive": best_forbidden_f1,
        "best_forbidden_balanced_accuracy": best_forbidden_bal,
        "stage30_label_spec_gate": gate,
        "gate_reasons": ";".join(reasons),
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "runtime_integration_gate_reason": (
            "Stage 30 is an offline label-specification leakage/coverage/heldout audit. It cannot authorize "
            "runtime integration, trigger-head training, PPO/MAPPO, or larger evaluation."
        ),
        "command": " ".join(sys.argv),
    }


def top_positive_profile_rate(positives: list[dict[str, Any]]) -> float:
    if not positives:
        return 0.0
    profiles = Counter(
        (
            str(row.get("selected_option", "")),
            str(row.get("evidence_reason", "")),
            str(row.get("target_kind", "")),
            str(row.get("agent", "")),
        )
        for row in positives
    )
    return profiles.most_common(1)[0][1] / len(positives)


def distinct_count(rows: list[dict[str, Any]], field: str) -> int:
    return len({str(row.get(field, "")) for row in rows})


def write_outputs(
    out_dir: Path,
    dataset: list[dict[str, Any]],
    metric_rows: list[dict[str, Any]],
    summary: dict[str, Any],
) -> None:
    with (out_dir / "m16_mpbo_stage30_residual_label_dataset.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=DATASET_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(dataset)
    with (out_dir / "m16_mpbo_stage30_label_spec_metrics.csv").open(
        "w", encoding="utf-8", newline=""
    ) as handle:
        writer = csv.DictWriter(handle, fieldnames=METRIC_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(metric_rows)
    (out_dir / "m16_mpbo_stage30_label_spec_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary), encoding="utf-8")


def render_summary_md(summary: dict[str, Any]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- raw_rows: {summary['raw_rows']}",
        f"- dataset_rows: {summary['dataset_rows']}",
        f"- positive_rows: {summary['positive_rows']}",
        f"- negative_rows: {summary['negative_rows']}",
        f"- positive_run_labels: {summary['positive_run_labels']}",
        f"- positive_agents: {summary['positive_agents']}",
        f"- positive_targets: {summary['positive_targets']}",
        f"- top_positive_profile_rate: {float(summary['top_positive_profile_rate']):.4f}",
        f"- best_allowed_f1_positive: {float(summary['best_allowed_f1_positive']):.4f}",
        f"- best_allowed_balanced_accuracy: {float(summary['best_allowed_balanced_accuracy']):.4f}",
        f"- best_forbidden_f1_positive: {float(summary['best_forbidden_f1_positive']):.4f}",
        f"- best_forbidden_balanced_accuracy: {float(summary['best_forbidden_balanced_accuracy']):.4f}",
        f"- stage30_label_spec_gate: {summary['stage30_label_spec_gate']}",
        f"- gate_reasons: {summary['gate_reasons'] or 'none'}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        "",
        "## Label Definition",
        "",
        summary["label_definition"],
        "",
        "## Interpretation",
        "",
        summary["runtime_integration_gate_reason"],
        "",
    ]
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
