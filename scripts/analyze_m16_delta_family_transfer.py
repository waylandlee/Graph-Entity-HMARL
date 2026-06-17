from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from itertools import permutations
from pathlib import Path
from statistics import mean
from typing import Any

from scripts.analyze_m16_delta_auxiliary_head import (
    DEFAULT_FEATURE_COLUMNS,
    OneHotLogisticModel,
    binary_metrics,
    predict_option_reason_rule,
    validate_feature_columns,
)


DEFAULT_FAMILIES: dict[str, tuple[str, ...]] = {
    "host_remediation_probe": (
        "RemoveUserCompromise|host_alert",
        "InvestigateHost|no_host_alert",
    ),
    "traffic_block": (
        "BlockRiskyTraffic|blockable_noncritical_edge",
        "BlockRiskyTraffic|no_blockable_noncritical_edge",
    ),
}

FEATURE_SETS: dict[str, tuple[str, ...]] = {
    "full": DEFAULT_FEATURE_COLUMNS,
    "no_evidence": ("selected_option", "selected_action_type", "target_kind", "agent"),
    "reason_only": ("evidence_reason",),
    "option_only": ("selected_option",),
}

METRIC_FIELDS = (
    "feature_set",
    "train_family",
    "test_family",
    "method",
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
    "test_unseen_feature_value_rate",
    "test_unseen_option_reason_rate",
    "train_label_groups",
    "test_label_groups",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "M16 offline family-transfer audit for promoted delta auxiliary labels. "
            "The script trains on one label family and tests on the other to check whether "
            "the auxiliary head has any cross-family abstraction beyond option/reason rules."
        )
    )
    parser.add_argument(
        "--dataset",
        required=True,
        type=Path,
        help="Stage 18 m16_delta_auxiliary_head_dataset.csv.",
    )
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_delta_family_transfer_audit")
    parser.add_argument(
        "--feature-set",
        action="append",
        choices=sorted(FEATURE_SETS),
        default=[],
        help="Feature set to audit. Defaults to full, no_evidence, reason_only, option_only.",
    )
    parser.add_argument("--epochs", type=int, default=600)
    parser.add_argument("--lr", type=float, default=0.35)
    parser.add_argument("--l2", type=float, default=0.001)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    feature_sets = tuple(args.feature_set or FEATURE_SETS)
    for feature_set in feature_sets:
        validate_feature_columns(FEATURE_SETS[feature_set])

    rows = load_dataset(args.dataset)
    family_rows, unknown_rows = assign_families(rows, DEFAULT_FAMILIES)
    metric_rows = build_transfer_metrics(
        family_rows,
        feature_sets=feature_sets,
        epochs=args.epochs,
        lr=args.lr,
        l2=args.l2,
        threshold=args.threshold,
    )
    summary = build_summary(args, rows, family_rows, unknown_rows, metric_rows, feature_sets)
    write_outputs(args.out_dir, metric_rows, summary)
    print(
        json.dumps(
            {
                "rows": summary["rows"],
                "family_rows": summary["family_rows"],
                "unknown_rows": summary["unknown_rows"],
                "feature_sets": summary["feature_sets"],
                "best_logistic_f1_positive": summary["best_logistic_f1_positive"],
                "best_logistic_balanced_accuracy": summary["best_logistic_balanced_accuracy"],
                "family_transfer_gate": summary["family_transfer_gate"],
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


def assign_families(
    rows: list[dict[str, Any]],
    families: dict[str, tuple[str, ...]],
) -> tuple[dict[str, list[dict[str, Any]]], list[dict[str, Any]]]:
    group_to_family = {
        group: family
        for family, groups in families.items()
        for group in groups
    }
    family_rows: dict[str, list[dict[str, Any]]] = {family: [] for family in families}
    unknown = []
    for row in rows:
        label_group = str(row.get("label_group", ""))
        family = group_to_family.get(label_group)
        if family is None:
            unknown.append(row)
            continue
        item = dict(row)
        item["label_family"] = family
        family_rows[family].append(item)
    return family_rows, unknown


def build_transfer_metrics(
    family_rows: dict[str, list[dict[str, Any]]],
    *,
    feature_sets: tuple[str, ...],
    epochs: int,
    lr: float,
    l2: float,
    threshold: float,
) -> list[dict[str, Any]]:
    metric_rows = []
    for feature_set in feature_sets:
        feature_columns = FEATURE_SETS[feature_set]
        for train_family, test_family in permutations(sorted(family_rows), 2):
            train = family_rows[train_family]
            test = family_rows[test_family]
            if not train or not test:
                continue
            train_labels = [int(row["label"]) for row in train]
            majority_label = majority_label_from(train_labels)
            majority_scores = [float(majority_label) for _ in test]
            metric_rows.append(
                metric_row(
                    feature_set=feature_set,
                    train_family=train_family,
                    test_family=test_family,
                    method="majority_baseline",
                    train=train,
                    test=test,
                    scores=majority_scores,
                    threshold=threshold,
                    feature_columns=feature_columns,
                )
            )

            rule_scores = [
                float(label)
                for label in predict_option_reason_rule(train, test, default_label=majority_label)
            ]
            metric_rows.append(
                metric_row(
                    feature_set=feature_set,
                    train_family=train_family,
                    test_family=test_family,
                    method="option_reason_train_rule_baseline",
                    train=train,
                    test=test,
                    scores=rule_scores,
                    threshold=threshold,
                    feature_columns=feature_columns,
                )
            )

            model = OneHotLogisticModel(feature_columns)
            model.fit(train, epochs=epochs, lr=lr, l2=l2)
            metric_rows.append(
                metric_row(
                    feature_set=feature_set,
                    train_family=train_family,
                    test_family=test_family,
                    method="logistic_auxiliary_head",
                    train=train,
                    test=test,
                    scores=model.predict_proba(test),
                    threshold=threshold,
                    feature_columns=feature_columns,
                    model=model,
                )
            )
    return metric_rows


def majority_label_from(labels: list[int]) -> int:
    counts = Counter(labels)
    return 1 if counts[1] > counts[0] else 0


def metric_row(
    *,
    feature_set: str,
    train_family: str,
    test_family: str,
    method: str,
    train: list[dict[str, Any]],
    test: list[dict[str, Any]],
    scores: list[float],
    threshold: float,
    feature_columns: tuple[str, ...],
    model: OneHotLogisticModel | None = None,
) -> dict[str, Any]:
    y_true = [int(row["label"]) for row in test]
    y_pred = [1 if score >= threshold else 0 for score in scores]
    metrics = binary_metrics(y_true, y_pred, scores)
    train_groups = Counter(str(row.get("label_group", "")) for row in train)
    test_groups = Counter(str(row.get("label_group", "")) for row in test)
    output = {
        "feature_set": feature_set,
        "train_family": train_family,
        "test_family": test_family,
        "method": method,
        "train_rows": len(train),
        "test_rows": len(test),
        "train_positive_rate": rate([int(row["label"]) == 1 for row in train]),
        "test_positive_rate": rate([int(row["label"]) == 1 for row in test]),
        "test_unseen_feature_value_rate": unseen_feature_value_rate(model, test, feature_columns),
        "test_unseen_option_reason_rate": unseen_option_reason_rate(train, test),
        "train_label_groups": compact_counts(train_groups),
        "test_label_groups": compact_counts(test_groups),
    }
    output.update(metrics)
    return {field: output.get(field, "") for field in METRIC_FIELDS}


def unseen_feature_value_rate(
    model: OneHotLogisticModel | None,
    rows: list[dict[str, Any]],
    feature_columns: tuple[str, ...],
) -> float | str:
    if model is None or not rows or not feature_columns:
        return ""
    unseen = 0
    total = 0
    for row in rows:
        for column in feature_columns:
            total += 1
            if str(row.get(column, "")) not in model.categories.get(column, []):
                unseen += 1
    return unseen / total if total else ""


def unseen_option_reason_rate(
    train: list[dict[str, Any]],
    test: list[dict[str, Any]],
) -> float:
    train_keys = {
        (str(row.get("selected_option", "")), str(row.get("evidence_reason", "")))
        for row in train
    }
    if not test:
        return 0.0
    unseen = sum(
        1
        for row in test
        if (str(row.get("selected_option", "")), str(row.get("evidence_reason", ""))) not in train_keys
    )
    return unseen / len(test)


def rate(values: list[bool]) -> float:
    return mean([1.0 if value else 0.0 for value in values]) if values else 0.0


def compact_counts(counter: Counter[str]) -> str:
    total = sum(counter.values())
    if not total:
        return ""
    return ";".join(f"{key}:{value}/{total}" for key, value in counter.most_common())


def build_summary(
    args: argparse.Namespace,
    rows: list[dict[str, Any]],
    family_rows: dict[str, list[dict[str, Any]]],
    unknown_rows: list[dict[str, Any]],
    metric_rows: list[dict[str, Any]],
    feature_sets: tuple[str, ...],
) -> dict[str, Any]:
    logistic_rows = [row for row in metric_rows if row["method"] == "logistic_auxiliary_head"]
    best_f1 = max((float(row["f1_positive"]) for row in logistic_rows), default=0.0)
    best_balanced = max((float(row["balanced_accuracy"]) for row in logistic_rows), default=0.0)
    mean_f1 = mean([float(row["f1_positive"]) for row in logistic_rows]) if logistic_rows else 0.0
    mean_balanced = mean([float(row["balanced_accuracy"]) for row in logistic_rows]) if logistic_rows else 0.0
    transfer_gate = "pass" if mean_f1 >= 0.8 and mean_balanced >= 0.8 else "hold"
    return {
        "label": args.label,
        "dataset": str(args.dataset),
        "rows": len(rows),
        "family_rows": sum(len(items) for items in family_rows.values()),
        "unknown_rows": len(unknown_rows),
        "families": {
            family: {
                "rows": len(items),
                "positive_rows": sum(1 for row in items if int(row["label"]) == 1),
                "negative_rows": sum(1 for row in items if int(row["label"]) == 0),
                "label_groups": compact_counts(Counter(str(row.get("label_group", "")) for row in items)),
            }
            for family, items in family_rows.items()
        },
        "feature_sets": list(feature_sets),
        "method_summary": summarize_metrics(metric_rows),
        "best_logistic_f1_positive": best_f1,
        "best_logistic_balanced_accuracy": best_balanced,
        "mean_logistic_f1_positive": mean_f1,
        "mean_logistic_balanced_accuracy": mean_balanced,
        "family_transfer_gate": transfer_gate,
        "runtime_integration_gate": "hold",
        "runtime_integration_gate_reason": (
            "Family-transfer audit is offline only and cannot justify runtime trigger-head "
            "integration, PPO/MAPPO training, or larger official-style evaluation."
        ),
        "command": " ".join(sys.argv),
    }


def summarize_metrics(metric_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in metric_rows:
        grouped[(str(row["feature_set"]), str(row["method"]))].append(row)
    output = []
    for (feature_set, method), rows in sorted(grouped.items()):
        output.append(
            {
                "feature_set": feature_set,
                "method": method,
                "transfers": len(rows),
                "mean_accuracy": mean_numeric(rows, "accuracy"),
                "mean_f1_positive": mean_numeric(rows, "f1_positive"),
                "mean_recall_positive": mean_numeric(rows, "recall_positive"),
                "mean_f1_negative": mean_numeric(rows, "f1_negative"),
                "mean_balanced_accuracy": mean_numeric(rows, "balanced_accuracy"),
                "mean_auroc": mean_numeric(rows, "auroc"),
                "mean_predicted_positive_rate": mean_numeric(rows, "predicted_positive_rate"),
                "mean_unseen_feature_value_rate": mean_numeric(rows, "test_unseen_feature_value_rate"),
                "mean_unseen_option_reason_rate": mean_numeric(rows, "test_unseen_option_reason_rate"),
            }
        )
    return output


def mean_numeric(rows: list[dict[str, Any]], field: str) -> float | str:
    values = []
    for row in rows:
        value = row.get(field, "")
        if value == "":
            continue
        values.append(float(value))
    return mean(values) if values else ""


def write_outputs(out_dir: Path, metric_rows: list[dict[str, Any]], summary: dict[str, Any]) -> None:
    write_csv(out_dir / "m16_delta_family_transfer_metrics.csv", metric_rows, METRIC_FIELDS)
    (out_dir / "m16_delta_family_transfer_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary), encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: tuple[str, ...]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(summary: dict[str, Any]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- rows: {summary['rows']}",
        f"- family_rows: {summary['family_rows']}",
        f"- unknown_rows: {summary['unknown_rows']}",
        f"- family_transfer_gate: {summary['family_transfer_gate']}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        f"- best_logistic_f1_positive: {_fmt(summary['best_logistic_f1_positive'])}",
        f"- best_logistic_balanced_accuracy: {_fmt(summary['best_logistic_balanced_accuracy'])}",
        f"- mean_logistic_f1_positive: {_fmt(summary['mean_logistic_f1_positive'])}",
        f"- mean_logistic_balanced_accuracy: {_fmt(summary['mean_logistic_balanced_accuracy'])}",
        "",
        "## Families",
        "",
    ]
    for family, row in summary["families"].items():
        lines.append(
            f"- `{family}` rows={row['rows']} positive={row['positive_rows']} "
            f"negative={row['negative_rows']} groups=`{row['label_groups']}`"
        )
    lines.extend(
        [
            "",
            "## Method Summary",
            "",
            "| Feature Set | Method | Transfers | Accuracy | F1+ | Recall+ | F1- | Balanced Acc | AUROC | Unseen Feature | Unseen Option+Reason |",
            "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in summary["method_summary"]:
        lines.append(
            f"| `{row['feature_set']}` | `{row['method']}` | {row['transfers']} | "
            f"{_fmt(row['mean_accuracy'])} | {_fmt(row['mean_f1_positive'])} | "
            f"{_fmt(row['mean_recall_positive'])} | {_fmt(row['mean_f1_negative'])} | "
            f"{_fmt(row['mean_balanced_accuracy'])} | {_fmt(row['mean_auroc'])} | "
            f"{_fmt(row['mean_unseen_feature_value_rate'])} | {_fmt(row['mean_unseen_option_reason_rate'])} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- This is an offline transfer audit across label families, not a policy-training result.",
            "- Passing within-family or rule-based diagnostics does not authorize runtime integration.",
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
