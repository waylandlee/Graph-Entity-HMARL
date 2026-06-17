from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import Counter
from itertools import combinations
from pathlib import Path
from statistics import mean
from typing import Any

from scripts.analyze_m16_delta_auxiliary_head import OneHotLogisticModel, binary_metrics


CANDIDATE = "mission_safe_nonnegative_window"

FEATURE_SETS: dict[str, tuple[str, ...]] = {
    "full_pre_action": ("selected_option", "selected_action_type", "evidence_reason", "target_kind", "agent"),
    "option_reason": ("selected_option", "evidence_reason"),
    "option_only": ("selected_option",),
    "reason_only": ("evidence_reason",),
    "agent_targetkind": ("agent", "target_kind"),
    "targetkind_only": ("target_kind",),
}

METRIC_FIELDS = (
    "feature_set",
    "method",
    "split",
    "train_rows",
    "test_rows",
    "train_positive_rate",
    "test_positive_rate",
    "accuracy",
    "precision_positive",
    "recall_positive",
    "f1_positive",
    "precision_negative",
    "recall_negative",
    "f1_negative",
    "balanced_accuracy",
    "auroc",
    "predicted_positive_rate",
    "tp",
    "fp",
    "tn",
    "fn",
    "unseen_feature_value_rate",
    "unseen_option_reason_rate",
)

PROFILE_FIELDS = (
    "profile",
    "rows",
    "positive_rows",
    "positive_rate",
    "target_count",
    "agent_count",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Gate 24B shortcut/leakage audit for the M16 MPBO "
            "mission_safe_nonnegative_window candidate."
        )
    )
    parser.add_argument("--delta-diagnostic", action="append", required=True, type=_label_path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_mpbo_gate24b_shortcut")
    parser.add_argument("--epochs", type=int, default=600)
    parser.add_argument("--lr", type=float, default=0.35)
    parser.add_argument("--l2", type=float, default=0.001)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--shortcut-f1-threshold", type=float, default=0.95)
    parser.add_argument("--shortcut-balanced-accuracy-threshold", type=float, default=0.95)
    parser.add_argument("--max-top-profile-rate", type=float, default=0.35)
    parser.add_argument("--min-leave-agent-passes", type=int, default=3)
    parser.add_argument("--min-leave-targetkind-passes", type=int, default=2)
    parser.add_argument("--min-reward-only-contrast", type=float, default=0.05)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    for label, path in args.delta_diagnostic:
        rows.extend(load_rows(label, path / "m16_observation_delta_rows.csv"))
    dataset = build_dataset(rows)
    metric_rows = build_metric_rows(dataset, args)
    profile_rows = build_profile_rows(dataset)
    summary = build_summary(args, rows, dataset, metric_rows, profile_rows)
    write_outputs(args.out_dir, metric_rows, profile_rows, summary)
    print(
        json.dumps(
            {
                "rows": summary["rows"],
                "positive_rows": summary["positive_rows"],
                "negative_rows": summary["negative_rows"],
                "best_pre_action_f1_positive": summary["best_pre_action_f1_positive"],
                "best_pre_action_balanced_accuracy": summary["best_pre_action_balanced_accuracy"],
                "shortcut_like_feature_sets": summary["shortcut_like_feature_sets"],
                "gate24b_shortcut_gate": summary["gate24b_shortcut_gate"],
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
    dataset = []
    for index, row in enumerate(rows):
        item = dict(row)
        item["row_index"] = index
        item["label"] = int(is_positive(row))
        item["option_reason"] = f"{row.get('selected_option', '')}|{row.get('evidence_reason', '')}"
        dataset.append(item)
    return dataset


def is_positive(row: dict[str, Any]) -> bool:
    return to_float(row.get("future5_sum")) >= 0 and to_int(row.get("future5_bad")) == 0


def build_metric_rows(dataset: list[dict[str, Any]], args: argparse.Namespace) -> list[dict[str, Any]]:
    metric_rows = []
    for feature_set, feature_columns in FEATURE_SETS.items():
        for split_name, train, test in split_leave_one(dataset, "diagnostic_label"):
            metric_rows.extend(
                evaluate_split(
                    feature_set,
                    feature_columns,
                    "leave_seed:" + split_name,
                    train,
                    test,
                    args,
                )
            )
        for split_name, train, test in split_leave_one(dataset, "agent"):
            metric_rows.extend(
                evaluate_split(
                    feature_set,
                    feature_columns,
                    "leave_agent:" + split_name,
                    train,
                    test,
                    args,
                )
            )
        for split_name, train, test in split_leave_one(dataset, "target_kind"):
            metric_rows.extend(
                evaluate_split(
                    feature_set,
                    feature_columns,
                    "leave_targetkind:" + split_name,
                    train,
                    test,
                    args,
                )
            )
        for group_a, group_b in combinations(sorted({str(row["option_reason"]) for row in dataset}), 2):
            heldout = {group_a, group_b}
            test = [row for row in dataset if str(row["option_reason"]) in heldout]
            train = [row for row in dataset if str(row["option_reason"]) not in heldout]
            if viable_split(train, test):
                metric_rows.extend(
                    evaluate_split(
                        feature_set,
                        feature_columns,
                        "leave_option_reason_pair:" + "+".join(sorted(heldout)),
                        train,
                        test,
                        args,
                    )
                )
    return metric_rows


def evaluate_split(
    feature_set: str,
    feature_columns: tuple[str, ...],
    split: str,
    train: list[dict[str, Any]],
    test: list[dict[str, Any]],
    args: argparse.Namespace,
) -> list[dict[str, Any]]:
    if not viable_split(train, test):
        return []
    train_labels = [int(row["label"]) for row in train]
    majority = 1 if sum(train_labels) >= len(train_labels) / 2 else 0
    majority_scores = [float(majority) for _ in test]
    rule_scores = [float(option_reason_rule(train, row, majority)) for row in test]
    model = OneHotLogisticModel(feature_columns=feature_columns)
    model.fit(train, epochs=args.epochs, lr=args.lr, l2=args.l2)
    logistic_scores = model.predict_proba(test)
    return [
        metric_row(feature_set, "majority_baseline", split, train, test, majority_scores, feature_columns, args.threshold),
        metric_row(feature_set, "option_reason_train_rule_baseline", split, train, test, rule_scores, feature_columns, args.threshold),
        metric_row(feature_set, "logistic_pre_action_head", split, train, test, logistic_scores, feature_columns, args.threshold),
    ]


def viable_split(train: list[dict[str, Any]], test: list[dict[str, Any]]) -> bool:
    if not train or not test:
        return False
    return len({int(row["label"]) for row in train}) == 2 and len({int(row["label"]) for row in test}) == 2


def split_leave_one(rows: list[dict[str, Any]], field: str) -> list[tuple[str, list[dict[str, Any]], list[dict[str, Any]]]]:
    splits = []
    for value in sorted({str(row.get(field, "")) for row in rows}):
        test = [row for row in rows if str(row.get(field, "")) == value]
        train = [row for row in rows if str(row.get(field, "")) != value]
        if viable_split(train, test):
            splits.append((value, train, test))
    return splits


def option_reason_rule(train: list[dict[str, Any]], row: dict[str, Any], default_label: int) -> int:
    labels = [
        int(item["label"])
        for item in train
        if item.get("selected_option") == row.get("selected_option")
        and item.get("evidence_reason") == row.get("evidence_reason")
    ]
    if not labels:
        return default_label
    return 1 if sum(labels) >= len(labels) / 2 else 0


def metric_row(
    feature_set: str,
    method: str,
    split: str,
    train: list[dict[str, Any]],
    test: list[dict[str, Any]],
    scores: list[float],
    feature_columns: tuple[str, ...],
    threshold: float,
) -> dict[str, Any]:
    y_true = [int(row["label"]) for row in test]
    y_pred = [1 if score >= threshold else 0 for score in scores]
    metrics = binary_metrics(y_true, y_pred, scores)
    train_feature_values = {
        feature_value(row, column)
        for row in train
        for column in feature_columns
    }
    unseen_feature_values = sum(
        1
        for row in test
        if any(feature_value(row, column) not in train_feature_values for column in feature_columns)
    )
    train_option_reason = {str(row.get("option_reason", "")) for row in train}
    unseen_option_reason = sum(1 for row in test if str(row.get("option_reason", "")) not in train_option_reason)
    return {
        "feature_set": feature_set,
        "method": method,
        "split": split,
        "train_rows": len(train),
        "test_rows": len(test),
        "train_positive_rate": sum(int(row["label"]) for row in train) / len(train),
        "test_positive_rate": sum(int(row["label"]) for row in test) / len(test),
        "unseen_feature_value_rate": unseen_feature_values / len(test) if test else 0.0,
        "unseen_option_reason_rate": unseen_option_reason / len(test) if test else 0.0,
        **metrics,
    }


def feature_value(row: dict[str, Any], column: str) -> str:
    return f"{column}={row.get(column, '')}"


def build_profile_rows(dataset: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counter: dict[str, list[dict[str, Any]]] = {}
    for row in dataset:
        key = f"{row.get('selected_option', '')}|{row.get('evidence_reason', '')}|{row.get('target_kind', '')}|{row.get('agent', '')}"
        counter.setdefault(key, []).append(row)
    profiles = []
    for profile, rows in sorted(counter.items()):
        positive = sum(int(row["label"]) for row in rows)
        profiles.append(
            {
                "profile": profile,
                "rows": len(rows),
                "positive_rows": positive,
                "positive_rate": positive / len(rows),
                "target_count": len({str(row.get("target_key", "")) for row in rows}),
                "agent_count": len({str(row.get("agent", "")) for row in rows}),
            }
        )
    profiles.sort(key=lambda row: (-int(row["rows"]), str(row["profile"])))
    return profiles


def build_summary(
    args: argparse.Namespace,
    raw_rows: list[dict[str, Any]],
    dataset: list[dict[str, Any]],
    metric_rows: list[dict[str, Any]],
    profile_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    logistic_rows = [row for row in metric_rows if row["method"] == "logistic_pre_action_head"]
    shortcut_rows = [
        row
        for row in logistic_rows
        if float(row["f1_positive"]) >= args.shortcut_f1_threshold
        and float(row["balanced_accuracy"]) >= args.shortcut_balanced_accuracy_threshold
    ]
    shortcut_feature_sets = sorted({str(row["feature_set"]) for row in shortcut_rows})
    leave_agent_passes = count_pass_splits(shortcut_rows, "leave_agent:")
    leave_targetkind_passes = count_pass_splits(shortcut_rows, "leave_targetkind:")
    top_profile_rate = max((int(row["rows"]) / len(dataset) for row in profile_rows), default=0.0)
    top_positive_profile_rate = max(
        (int(row["positive_rows"]) / positive_count(dataset) for row in profile_rows if positive_count(dataset)),
        default=0.0,
    )
    reward_pos = mean([to_float(row.get("reward_t")) for row in dataset if int(row["label"]) == 1])
    reward_neg = mean([to_float(row.get("reward_t")) for row in dataset if int(row["label"]) == 0])
    reward_only_contrast = abs(reward_pos - reward_neg)

    reasons = []
    if shortcut_feature_sets:
        reasons.append("pre_action_shortcut_like_classification")
    if "option_reason" in shortcut_feature_sets or "reason_only" in shortcut_feature_sets:
        reasons.append("option_or_reason_shortcut")
    if shortcut_feature_sets and leave_agent_passes < args.min_leave_agent_passes:
        reasons.append("shortcut_not_stable_under_leave_agent")
    if shortcut_feature_sets and leave_targetkind_passes < args.min_leave_targetkind_passes:
        reasons.append("shortcut_not_stable_under_leave_targetkind")
    if top_profile_rate > args.max_top_profile_rate or top_positive_profile_rate > args.max_top_profile_rate:
        reasons.append("profile_concentration_risk")
    if reward_only_contrast >= args.min_reward_only_contrast:
        reasons.append("reward_t_leakage_or_reward_only_contrast")

    if "pre_action_shortcut_like_classification" in reasons or "option_or_reason_shortcut" in reasons:
        gate = "hold_shortcut_like_pre_action_proxy_detected"
    elif reasons:
        gate = "partial_requires_refinement_before_runtime"
    else:
        gate = "pass_to_gate24c_tiny_counterfactual_consistency"

    return {
        "label": args.label,
        "candidate": CANDIDATE,
        "delta_diagnostics": [{"label": label, "diagnostic_dir": str(path)} for label, path in args.delta_diagnostic],
        "rows": len(dataset),
        "raw_rows": len(raw_rows),
        "positive_rows": positive_count(dataset),
        "negative_rows": len(dataset) - positive_count(dataset),
        "positive_rate": positive_count(dataset) / len(dataset) if dataset else 0.0,
        "feature_sets": sorted(FEATURE_SETS),
        "metric_rows": len(metric_rows),
        "best_pre_action_f1_positive": max((float(row["f1_positive"]) for row in logistic_rows), default=0.0),
        "best_pre_action_balanced_accuracy": max((float(row["balanced_accuracy"]) for row in logistic_rows), default=0.0),
        "shortcut_like_feature_sets": shortcut_feature_sets,
        "shortcut_like_splits": len(shortcut_rows),
        "leave_agent_shortcut_passes": leave_agent_passes,
        "leave_targetkind_shortcut_passes": leave_targetkind_passes,
        "top_profile_rate": top_profile_rate,
        "top_positive_profile_rate": top_positive_profile_rate,
        "mean_reward_positive": reward_pos,
        "mean_reward_negative": reward_neg,
        "reward_only_contrast": reward_only_contrast,
        "gate24b_shortcut_gate": gate,
        "gate_reasons": ";".join(reasons),
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "runtime_integration_gate_reason": (
            "Gate 24B is an offline shortcut/leakage audit. It cannot authorize runtime "
            "integration, trigger-head training, PPO/MAPPO, or larger evaluation."
        ),
        "command": " ".join(sys.argv),
    }


def count_pass_splits(rows: list[dict[str, Any]], prefix: str) -> int:
    return len({str(row["split"]) for row in rows if str(row["split"]).startswith(prefix)})


def positive_count(rows: list[dict[str, Any]]) -> int:
    return sum(int(row["label"]) for row in rows)


def write_outputs(
    out_dir: Path,
    metric_rows: list[dict[str, Any]],
    profile_rows: list[dict[str, Any]],
    summary: dict[str, Any],
) -> None:
    write_csv(out_dir / "m16_mpbo_gate24b_shortcut_metrics.csv", METRIC_FIELDS, metric_rows)
    write_csv(out_dir / "m16_mpbo_gate24b_shortcut_profiles.csv", PROFILE_FIELDS, profile_rows)
    (out_dir / "m16_mpbo_gate24b_shortcut_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary), encoding="utf-8")


def write_csv(path: Path, fields: tuple[str, ...], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(summary: dict[str, Any]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- candidate: `{summary['candidate']}`",
        f"- rows: {summary['rows']}",
        f"- positive_rows: {summary['positive_rows']}",
        f"- negative_rows: {summary['negative_rows']}",
        f"- best_pre_action_f1_positive: {float(summary['best_pre_action_f1_positive']):.4f}",
        f"- best_pre_action_balanced_accuracy: {float(summary['best_pre_action_balanced_accuracy']):.4f}",
        f"- shortcut_like_feature_sets: {', '.join(summary['shortcut_like_feature_sets']) or 'none'}",
        f"- leave_agent_shortcut_passes: {summary['leave_agent_shortcut_passes']}",
        f"- leave_targetkind_shortcut_passes: {summary['leave_targetkind_shortcut_passes']}",
        f"- top_profile_rate: {float(summary['top_profile_rate']):.4f}",
        f"- top_positive_profile_rate: {float(summary['top_positive_profile_rate']):.4f}",
        f"- reward_only_contrast: {float(summary['reward_only_contrast']):.4f}",
        f"- gate24b_shortcut_gate: {summary['gate24b_shortcut_gate']}",
        f"- gate_reasons: {summary['gate_reasons'] or 'none'}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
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
