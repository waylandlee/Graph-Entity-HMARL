from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


DEFAULT_FEATURE_COLUMNS = (
    "selected_option",
    "selected_action_type",
    "evidence_reason",
    "target_kind",
    "agent",
)

DEFAULT_POSITIVE_GROUPS = (
    ("RemoveUserCompromise", "host_alert"),
    ("BlockRiskyTraffic", "blockable_noncritical_edge"),
)
DEFAULT_NEGATIVE_GROUPS = (
    ("BlockRiskyTraffic", "no_blockable_noncritical_edge"),
    ("InvestigateHost", "no_host_alert"),
)

FORBIDDEN_FEATURE_COLUMNS = {
    "delta_label",
    "desired_delta",
    "discovery_delta",
    "adverse_delta",
    "neutral_delta",
    "reward_t",
    "run_label",
    "run_id",
    "diagnostic_label",
    "episode",
    "step",
}
FORBIDDEN_FEATURE_PREFIXES = ("future",)
FORBIDDEN_FEATURE_SUFFIXES = (
    "_delta",
    "_cleared",
    "_appeared",
    "_added",
    "_removed",
    "_resolved",
)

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
    "label",
    "label_name",
    "label_group",
)

FOLD_METRIC_FIELDS = (
    "fold",
    "heldout_run_id",
    "method",
    "train_rows",
    "val_rows",
    "train_positive_rate",
    "val_positive_rate",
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
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Offline M16 Stage 18 auxiliary-head preflight. This script trains only a tiny "
            "one-hot logistic diagnostic head on promoted observation-delta labels and compares "
            "it against majority and option+reason rule baselines."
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
    parser.add_argument("--label", default="m16_delta_auxiliary_head_preflight")
    parser.add_argument(
        "--feature-column",
        action="append",
        default=[],
        help=(
            "Pre-action categorical feature used by the diagnostic head. Defaults to "
            "selected_option, selected_action_type, evidence_reason, target_kind, agent."
        ),
    )
    parser.add_argument(
        "--positive-group",
        action="append",
        type=_group_arg,
        default=[],
        metavar="OPTION|REASON",
        help="Promoted positive option/evidence group. Defaults to Stage 17 M16 groups.",
    )
    parser.add_argument(
        "--negative-group",
        action="append",
        type=_group_arg,
        default=[],
        metavar="OPTION|REASON",
        help="Promoted negative option/evidence group. Defaults to Stage 17 M16 groups.",
    )
    parser.add_argument("--epochs", type=int, default=600)
    parser.add_argument("--lr", type=float, default=0.35)
    parser.add_argument("--l2", type=float, default=0.001)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    feature_columns = tuple(args.feature_column or DEFAULT_FEATURE_COLUMNS)
    validate_feature_columns(feature_columns)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    raw_rows: list[dict[str, Any]] = []
    for label, path in args.diagnostic:
        raw_rows.extend(load_delta_rows(label, path))

    positive_groups = tuple(args.positive_group or DEFAULT_POSITIVE_GROUPS)
    negative_groups = tuple(args.negative_group or DEFAULT_NEGATIVE_GROUPS)
    dataset, label_stats = build_labeled_dataset(
        raw_rows,
        positive_groups=positive_groups,
        negative_groups=negative_groups,
        feature_columns=feature_columns,
    )
    fold_metrics, full_model = run_leave_one_run_out(
        dataset,
        feature_columns=feature_columns,
        epochs=args.epochs,
        lr=args.lr,
        l2=args.l2,
        threshold=args.threshold,
    )
    summary = build_summary(
        args=args,
        feature_columns=feature_columns,
        positive_groups=positive_groups,
        negative_groups=negative_groups,
        raw_rows=raw_rows,
        dataset=dataset,
        label_stats=label_stats,
        fold_metrics=fold_metrics,
        full_model=full_model,
    )
    write_outputs(args.out_dir, dataset, fold_metrics, full_model, summary, feature_columns)
    print(
        json.dumps(
            {
                "raw_rows": summary["raw_rows"],
                "dataset_rows": summary["dataset_rows"],
                "positive_rows": summary["positive_rows"],
                "negative_rows": summary["negative_rows"],
                "folds": summary["folds"],
                "offline_auxiliary_head_gate": summary["offline_auxiliary_head_gate"],
                "runtime_integration_gate": summary["runtime_integration_gate"],
                "value_added_vs_rule_baseline": summary["value_added_vs_rule_baseline"],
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


def _group_arg(value: str) -> tuple[str, str]:
    if "|" in value:
        option, reason = value.split("|", 1)
    elif "=" in value:
        option, reason = value.split("=", 1)
    else:
        raise argparse.ArgumentTypeError("Expected OPTION|REASON")
    if not option or not reason:
        raise argparse.ArgumentTypeError("OPTION and REASON cannot be empty")
    return option, reason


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


def validate_feature_columns(feature_columns: tuple[str, ...]) -> None:
    for column in feature_columns:
        if column in FORBIDDEN_FEATURE_COLUMNS:
            raise ValueError(f"Feature column leaks labels, split IDs, or outcomes: {column}")
        if column.startswith(FORBIDDEN_FEATURE_PREFIXES):
            raise ValueError(f"Feature column leaks future outcomes: {column}")
        if column.endswith(FORBIDDEN_FEATURE_SUFFIXES):
            raise ValueError(f"Feature column leaks transition outcomes: {column}")


def _int(value: Any, default: int = 0) -> int:
    if value in (None, ""):
        return default
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def build_labeled_dataset(
    rows: list[dict[str, Any]],
    *,
    positive_groups: tuple[tuple[str, str], ...],
    negative_groups: tuple[tuple[str, str], ...],
    feature_columns: tuple[str, ...],
) -> tuple[list[dict[str, Any]], dict[str, int]]:
    validate_feature_columns(feature_columns)
    positive = set(positive_groups)
    negative = set(negative_groups)
    output: list[dict[str, Any]] = []
    stats: Counter[str] = Counter()

    for idx, row in enumerate(rows):
        key = (str(row.get("selected_option", "")), str(row.get("evidence_reason", "")))
        stats["raw_rows"] += 1
        label: int | None = None
        label_name = ""

        if _int(row.get("adverse_delta")):
            stats["excluded_adverse"] += 1
        elif _int(row.get("discovery_delta")):
            stats["excluded_discovery"] += 1
        elif key in positive:
            if _int(row.get("desired_delta")):
                label = 1
                label_name = "positive_desired_delta"
                stats["positive_desired_rows"] += 1
            else:
                stats["excluded_positive_group_not_desired"] += 1
        elif key in negative:
            if _int(row.get("neutral_delta")):
                label = 0
                label_name = "negative_neutral_delta"
                stats["negative_neutral_rows"] += 1
            else:
                stats["excluded_negative_group_not_neutral"] += 1
        else:
            stats["excluded_outside_promoted_groups"] += 1

        if label is None:
            continue

        item = {field: row.get(field, "") for field in DATASET_FIELDS if field not in {"row_index", "label", "label_name", "label_group"}}
        item.update(
            {
                "row_index": idx,
                "label": label,
                "label_name": label_name,
                "label_group": f"{key[0]}|{key[1]}",
            }
        )
        for column in feature_columns:
            item[column] = row.get(column, "")
        output.append(item)

    stats["dataset_rows"] = len(output)
    stats["positive_rows"] = sum(1 for row in output if int(row["label"]) == 1)
    stats["negative_rows"] = sum(1 for row in output if int(row["label"]) == 0)
    return output, dict(stats)


class OneHotLogisticModel:
    def __init__(self, feature_columns: tuple[str, ...]) -> None:
        self.feature_columns = feature_columns
        self.categories: dict[str, list[str]] = {}
        self.feature_names: list[str] = []
        self.weights: list[float] = []
        self.bias = 0.0

    def fit_encoder(self, rows: list[dict[str, Any]]) -> None:
        self.categories = {
            column: sorted({str(row.get(column, "")) for row in rows})
            for column in self.feature_columns
        }
        self.feature_names = [
            f"{column}={value}"
            for column in self.feature_columns
            for value in self.categories[column]
        ]

    def transform(self, row: dict[str, Any]) -> list[float]:
        values = []
        for column in self.feature_columns:
            current = str(row.get(column, ""))
            values.extend(1.0 if current == value else 0.0 for value in self.categories[column])
        return values

    def fit(
        self,
        rows: list[dict[str, Any]],
        *,
        epochs: int,
        lr: float,
        l2: float,
    ) -> None:
        self.fit_encoder(rows)
        x_rows = [self.transform(row) for row in rows]
        y_rows = [int(row["label"]) for row in rows]
        dim = len(self.feature_names)
        self.weights = [0.0 for _ in range(dim)]
        self.bias = 0.0
        if not rows or len(set(y_rows)) < 2:
            return

        pos = sum(y_rows)
        neg = len(y_rows) - pos
        pos_weight = len(y_rows) / (2.0 * pos) if pos else 1.0
        neg_weight = len(y_rows) / (2.0 * neg) if neg else 1.0

        for _ in range(max(0, epochs)):
            grad_w = [l2 * weight for weight in self.weights]
            grad_b = 0.0
            for features, label in zip(x_rows, y_rows):
                pred = _sigmoid(_dot(self.weights, features) + self.bias)
                class_weight = pos_weight if label == 1 else neg_weight
                err = (pred - label) * class_weight
                grad_b += err
                for idx, value in enumerate(features):
                    if value:
                        grad_w[idx] += err * value
            scale = 1.0 / len(rows)
            self.bias -= lr * grad_b * scale
            for idx in range(dim):
                self.weights[idx] -= lr * grad_w[idx] * scale

    def predict_proba(self, rows: list[dict[str, Any]]) -> list[float]:
        return [_sigmoid(_dot(self.weights, self.transform(row)) + self.bias) for row in rows]

    def weight_rows(self) -> list[dict[str, Any]]:
        rows = [
            {"feature": "<bias>", "weight": self.bias, "abs_weight": abs(self.bias)}
        ]
        rows.extend(
            {"feature": name, "weight": weight, "abs_weight": abs(weight)}
            for name, weight in zip(self.feature_names, self.weights)
        )
        return sorted(rows, key=lambda row: (-float(row["abs_weight"]), str(row["feature"])))


def _dot(weights: list[float], values: list[float]) -> float:
    return sum(weight * value for weight, value in zip(weights, values))


def _sigmoid(value: float) -> float:
    if value >= 0:
        z = math.exp(-value)
        return 1.0 / (1.0 + z)
    z = math.exp(value)
    return z / (1.0 + z)


def run_leave_one_run_out(
    dataset: list[dict[str, Any]],
    *,
    feature_columns: tuple[str, ...],
    epochs: int,
    lr: float,
    l2: float,
    threshold: float,
) -> tuple[list[dict[str, Any]], OneHotLogisticModel]:
    if not dataset:
        raise ValueError("No labeled rows available for auxiliary-head preflight.")
    run_ids = sorted({str(row.get("run_id", "")) for row in dataset})
    if len(run_ids) < 2:
        raise ValueError("Leave-one-run-out preflight requires at least two distinct run_id values.")

    metrics: list[dict[str, Any]] = []
    for fold_idx, heldout in enumerate(run_ids):
        train = [row for row in dataset if str(row.get("run_id", "")) != heldout]
        val = [row for row in dataset if str(row.get("run_id", "")) == heldout]
        if not train or not val:
            continue

        train_labels = [int(row["label"]) for row in train]
        majority_label = _majority_label(train_labels)
        majority_scores = [float(majority_label) for _ in val]
        metrics.append(
            _metric_row(
                fold=fold_idx,
                heldout=heldout,
                method="majority_baseline",
                train=train,
                val=val,
                scores=majority_scores,
                threshold=threshold,
            )
        )

        rule_scores = [float(label) for label in predict_option_reason_rule(train, val, default_label=majority_label)]
        metrics.append(
            _metric_row(
                fold=fold_idx,
                heldout=heldout,
                method="option_reason_rule_baseline",
                train=train,
                val=val,
                scores=rule_scores,
                threshold=threshold,
            )
        )

        model = OneHotLogisticModel(feature_columns)
        model.fit(train, epochs=epochs, lr=lr, l2=l2)
        model_scores = model.predict_proba(val)
        metrics.append(
            _metric_row(
                fold=fold_idx,
                heldout=heldout,
                method="logistic_auxiliary_head",
                train=train,
                val=val,
                scores=model_scores,
                threshold=threshold,
            )
        )

    full_model = OneHotLogisticModel(feature_columns)
    full_model.fit(dataset, epochs=epochs, lr=lr, l2=l2)
    return metrics, full_model


def _majority_label(labels: list[int]) -> int:
    counts = Counter(labels)
    if counts[1] > counts[0]:
        return 1
    return 0


def predict_option_reason_rule(
    train: list[dict[str, Any]],
    val: list[dict[str, Any]],
    *,
    default_label: int,
) -> list[int]:
    grouped: dict[tuple[str, str], Counter[int]] = defaultdict(Counter)
    for row in train:
        key = (str(row.get("selected_option", "")), str(row.get("evidence_reason", "")))
        grouped[key][int(row["label"])] += 1

    predictions = []
    for row in val:
        key = (str(row.get("selected_option", "")), str(row.get("evidence_reason", "")))
        counts = grouped.get(key)
        if not counts:
            predictions.append(default_label)
        elif counts[1] > counts[0]:
            predictions.append(1)
        else:
            predictions.append(0)
    return predictions


def _metric_row(
    *,
    fold: int,
    heldout: str,
    method: str,
    train: list[dict[str, Any]],
    val: list[dict[str, Any]],
    scores: list[float],
    threshold: float,
) -> dict[str, Any]:
    y_true = [int(row["label"]) for row in val]
    y_pred = [1 if score >= threshold else 0 for score in scores]
    metrics = binary_metrics(y_true, y_pred, scores)
    metrics.update(
        {
            "fold": fold,
            "heldout_run_id": heldout,
            "method": method,
            "train_rows": len(train),
            "val_rows": len(val),
            "train_positive_rate": _rate([int(row["label"]) == 1 for row in train]),
            "val_positive_rate": _rate([int(row["label"]) == 1 for row in val]),
        }
    )
    return {field: metrics.get(field, "") for field in FOLD_METRIC_FIELDS}


def binary_metrics(y_true: list[int], y_pred: list[int], scores: list[float]) -> dict[str, Any]:
    tp = sum(1 for y, pred in zip(y_true, y_pred) if y == 1 and pred == 1)
    fp = sum(1 for y, pred in zip(y_true, y_pred) if y == 0 and pred == 1)
    tn = sum(1 for y, pred in zip(y_true, y_pred) if y == 0 and pred == 0)
    fn = sum(1 for y, pred in zip(y_true, y_pred) if y == 1 and pred == 0)
    precision_pos = _safe_div(tp, tp + fp)
    recall_pos = _safe_div(tp, tp + fn)
    precision_neg = _safe_div(tn, tn + fn)
    recall_neg = _safe_div(tn, tn + fp)
    return {
        "accuracy": _safe_div(tp + tn, len(y_true)),
        "precision_positive": precision_pos,
        "recall_positive": recall_pos,
        "f1_positive": _f1(precision_pos, recall_pos),
        "precision_negative": precision_neg,
        "recall_negative": recall_neg,
        "f1_negative": _f1(precision_neg, recall_neg),
        "balanced_accuracy": (recall_pos + recall_neg) / 2.0,
        "auroc": auroc_score(y_true, scores),
        "predicted_positive_rate": _rate([pred == 1 for pred in y_pred]),
        "tp": tp,
        "fp": fp,
        "tn": tn,
        "fn": fn,
    }


def _safe_div(numerator: float, denominator: float) -> float:
    return numerator / denominator if denominator else 0.0


def _f1(precision: float, recall: float) -> float:
    return _safe_div(2.0 * precision * recall, precision + recall)


def _rate(values: list[bool]) -> float:
    return mean([1.0 if value else 0.0 for value in values]) if values else 0.0


def auroc_score(y_true: list[int], scores: list[float]) -> float | str:
    pos_scores = [score for y, score in zip(y_true, scores) if y == 1]
    neg_scores = [score for y, score in zip(y_true, scores) if y == 0]
    if not pos_scores or not neg_scores:
        return ""
    wins = 0.0
    total = len(pos_scores) * len(neg_scores)
    for pos_score in pos_scores:
        for neg_score in neg_scores:
            if pos_score > neg_score:
                wins += 1.0
            elif pos_score == neg_score:
                wins += 0.5
    return wins / total


def build_summary(
    *,
    args: argparse.Namespace,
    feature_columns: tuple[str, ...],
    positive_groups: tuple[tuple[str, str], ...],
    negative_groups: tuple[tuple[str, str], ...],
    raw_rows: list[dict[str, Any]],
    dataset: list[dict[str, Any]],
    label_stats: dict[str, int],
    fold_metrics: list[dict[str, Any]],
    full_model: OneHotLogisticModel,
) -> dict[str, Any]:
    method_summary = summarize_methods(fold_metrics)
    logistic_f1 = float(method_summary.get("logistic_auxiliary_head", {}).get("mean_f1_positive", 0.0))
    logistic_bal_acc = float(method_summary.get("logistic_auxiliary_head", {}).get("mean_balanced_accuracy", 0.0))
    rule_f1 = float(method_summary.get("option_reason_rule_baseline", {}).get("mean_f1_positive", 0.0))
    if logistic_f1 >= 0.95 and logistic_bal_acc >= 0.95:
        offline_gate = "pass"
    else:
        offline_gate = "hold"

    if logistic_f1 > rule_f1 + 0.01:
        value_added = "exceeds_rule_baseline"
    elif abs(logistic_f1 - rule_f1) <= 0.01:
        value_added = "matches_rule_baseline_no_added_value"
    else:
        value_added = "underperforms_rule_baseline"

    return {
        "label": args.label,
        "diagnostics": [{"label": label, "diagnostic_dir": str(path)} for label, path in args.diagnostic],
        "feature_columns": list(feature_columns),
        "positive_groups": [f"{option}|{reason}" for option, reason in positive_groups],
        "negative_groups": [f"{option}|{reason}" for option, reason in negative_groups],
        "raw_rows": len(raw_rows),
        "dataset_rows": len(dataset),
        "positive_rows": sum(1 for row in dataset if int(row["label"]) == 1),
        "negative_rows": sum(1 for row in dataset if int(row["label"]) == 0),
        "distinct_run_ids": sorted({str(row.get("run_id", "")) for row in dataset}),
        "folds": len({row["fold"] for row in fold_metrics}),
        "label_stats": label_stats,
        "method_summary": method_summary,
        "offline_auxiliary_head_gate": offline_gate,
        "runtime_integration_gate": "hold",
        "runtime_integration_gate_reason": (
            "This run is an offline auxiliary-head diagnostic only; it does not justify runtime trigger-head "
            "integration, MAPPO/PPO training, or larger official-style evaluation."
        ),
        "value_added_vs_rule_baseline": value_added,
        "top_positive_weights": full_model.weight_rows()[:10],
        "top_negative_weights": sorted(full_model.weight_rows(), key=lambda row: float(row["weight"]))[:10],
        "command": " ".join(sys.argv),
    }


def summarize_methods(fold_metrics: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in fold_metrics:
        grouped[str(row["method"])].append(row)
    summary = {}
    for method, rows in sorted(grouped.items()):
        summary[method] = {
            "folds": len(rows),
            "mean_accuracy": _mean_numeric(rows, "accuracy"),
            "mean_f1_positive": _mean_numeric(rows, "f1_positive"),
            "mean_recall_positive": _mean_numeric(rows, "recall_positive"),
            "mean_f1_negative": _mean_numeric(rows, "f1_negative"),
            "mean_balanced_accuracy": _mean_numeric(rows, "balanced_accuracy"),
            "mean_auroc": _mean_numeric(rows, "auroc"),
            "mean_predicted_positive_rate": _mean_numeric(rows, "predicted_positive_rate"),
        }
    return summary


def _mean_numeric(rows: list[dict[str, Any]], field: str) -> float | str:
    values = []
    for row in rows:
        value = row.get(field, "")
        if value == "":
            continue
        values.append(float(value))
    return mean(values) if values else ""


def write_outputs(
    out_dir: Path,
    dataset: list[dict[str, Any]],
    fold_metrics: list[dict[str, Any]],
    full_model: OneHotLogisticModel,
    summary: dict[str, Any],
    feature_columns: tuple[str, ...],
) -> None:
    _write_csv(out_dir / "m16_delta_auxiliary_head_dataset.csv", dataset, DATASET_FIELDS + feature_columns)
    _write_csv(out_dir / "m16_delta_auxiliary_head_fold_metrics.csv", fold_metrics, FOLD_METRIC_FIELDS)
    _write_csv(
        out_dir / "m16_delta_auxiliary_head_feature_weights.csv",
        full_model.weight_rows(),
        ("feature", "weight", "abs_weight"),
    )
    (out_dir / "m16_delta_auxiliary_head_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary), encoding="utf-8")


def _write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: tuple[str, ...]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(summary: dict[str, Any]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- raw_rows: {summary['raw_rows']}",
        f"- dataset_rows: {summary['dataset_rows']}",
        f"- positive_rows: {summary['positive_rows']}",
        f"- negative_rows: {summary['negative_rows']}",
        f"- distinct_run_ids: `{json.dumps(summary['distinct_run_ids'], ensure_ascii=False)}`",
        f"- feature_columns: `{json.dumps(summary['feature_columns'], ensure_ascii=False)}`",
        f"- offline_auxiliary_head_gate: {summary['offline_auxiliary_head_gate']}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        f"- value_added_vs_rule_baseline: {summary['value_added_vs_rule_baseline']}",
        "",
        "## Method Summary",
        "",
        "| Method | Folds | Accuracy | F1+ | Recall+ | F1- | Balanced Acc | AUROC | Pred + Rate |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for method, row in summary["method_summary"].items():
        lines.append(
            f"| `{method}` | {row['folds']} | {_fmt(row['mean_accuracy'])} | "
            f"{_fmt(row['mean_f1_positive'])} | {_fmt(row['mean_recall_positive'])} | "
            f"{_fmt(row['mean_f1_negative'])} | {_fmt(row['mean_balanced_accuracy'])} | "
            f"{_fmt(row['mean_auroc'])} | {_fmt(row['mean_predicted_positive_rate'])} |"
        )
    lines.extend(
        [
            "",
            "## Gate Interpretation",
            "",
            "- This run only checks whether promoted observation-delta labels are learnable offline.",
            "- Passing this preflight does not authorize runtime integration, PPO/MAPPO training, or larger evaluation.",
            f"- runtime hold reason: {summary['runtime_integration_gate_reason']}",
            "",
        ]
    )
    return "\n".join(lines)


def _fmt(value: Any) -> str:
    if value == "":
        return ""
    return f"{float(value):.4f}"


if __name__ == "__main__":
    raise SystemExit(main())
