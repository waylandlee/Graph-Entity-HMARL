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


CANDIDATE_FIELDS = (
    "candidate",
    "rows",
    "positive_rows",
    "negative_rows",
    "positive_rate",
    "positive_run_labels",
    "positive_agents",
    "positive_targets",
    "positive_option_reasons",
    "top_positive_profile_rate",
    "mean_reward_positive",
    "mean_reward_negative",
    "reward_only_contrast",
    "best_pre_action_f1_positive",
    "best_pre_action_balanced_accuracy",
    "shortcut_like_feature_sets",
    "gate",
    "gate_reasons",
)

FEATURE_SETS: dict[str, tuple[str, ...]] = {
    "full_pre_action": ("selected_option", "selected_action_type", "evidence_reason", "target_kind", "agent"),
    "option_reason": ("selected_option", "evidence_reason"),
    "option_only": ("selected_option",),
    "reason_only": ("evidence_reason",),
    "agent_targetkind": ("agent", "target_kind"),
    "targetkind_only": ("target_kind",),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Stage 28 residual MPBO audit. This checks whether mission-safe labels retain "
            "non-trivial future-safety signal inside reward-neutral rows, instead of simply "
            "tracking immediate reward or future-window reward."
        )
    )
    parser.add_argument("--delta-diagnostic", action="append", required=True, type=_label_path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_stage28_mpbo_residual_audit")
    parser.add_argument("--epochs", type=int, default=500)
    parser.add_argument("--lr", type=float, default=0.35)
    parser.add_argument("--l2", type=float, default=0.001)
    parser.add_argument("--threshold", type=float, default=0.5)
    parser.add_argument("--min-positive-rows", type=int, default=50)
    parser.add_argument("--min-negative-rows", type=int, default=50)
    parser.add_argument("--min-positive-run-labels", type=int, default=3)
    parser.add_argument("--min-positive-agents", type=int, default=3)
    parser.add_argument("--min-positive-targets", type=int, default=10)
    parser.add_argument("--shortcut-f1-threshold", type=float, default=0.95)
    parser.add_argument("--shortcut-balanced-accuracy-threshold", type=float, default=0.95)
    parser.add_argument("--max-reward-only-contrast", type=float, default=0.05)
    parser.add_argument("--max-top-positive-profile-rate", type=float, default=0.35)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    for label, path in args.delta_diagnostic:
        rows.extend(load_rows(label, path / "m16_observation_delta_rows.csv"))

    candidate_rows = [
        audit_candidate("reward_neutral_future5_safe_residual", reward_neutral_rows(rows), args),
        audit_candidate("reward_neutral_future1_safe_residual", reward_neutral_rows(rows), args, horizon="future1"),
        audit_candidate("reward_neutral_no_adverse_delta_residual", reward_neutral_rows(rows), args, mode="no_adverse"),
    ]
    summary = build_summary(args, rows, candidate_rows)
    write_outputs(args.out_dir, summary, candidate_rows)
    print(
        json.dumps(
            {
                "rows": summary["rows"],
                "reward_neutral_rows": summary["reward_neutral_rows"],
                "candidates": summary["candidates"],
                "pass_candidates": summary["pass_candidates"],
                "partial_candidates": summary["partial_candidates"],
                "hold_candidates": summary["hold_candidates"],
                "stage28_residual_gate": summary["stage28_residual_gate"],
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
            row["option_reason"] = f"{row.get('selected_option', '')}|{row.get('evidence_reason', '')}"
            rows.append(row)
    return rows


def reward_neutral_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row for row in rows if to_float(row.get("reward_t")) == 0.0]


def audit_candidate(
    candidate: str,
    rows: list[dict[str, Any]],
    args: argparse.Namespace,
    *,
    horizon: str = "future5",
    mode: str = "future_safe",
) -> dict[str, Any]:
    dataset = []
    for index, row in enumerate(rows):
        item = dict(row)
        item["row_index"] = index
        item["label"] = int(candidate_positive(item, horizon=horizon, mode=mode))
        dataset.append(item)
    positives = [row for row in dataset if int(row["label"]) == 1]
    negatives = [row for row in dataset if int(row["label"]) == 0]
    best_f1, best_bal, shortcut_feature_sets = shortcut_audit(dataset, args)
    top_profile_rate = top_positive_profile_rate(positives)
    reward_pos = mean_field(positives, "reward_t")
    reward_neg = mean_field(negatives, "reward_t")
    reward_contrast = abs(float(reward_pos) - float(reward_neg)) if reward_pos != "" and reward_neg != "" else 0.0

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
    if shortcut_feature_sets:
        reasons.append("pre_action_shortcut_like_classification")
    if reward_contrast > args.max_reward_only_contrast:
        reasons.append("reward_only_contrast")
    if top_profile_rate > args.max_top_positive_profile_rate:
        reasons.append("top_positive_profile_concentration")

    if not reasons:
        gate = "pass_to_tiny_counterfactual_consistency_audit"
    elif len(positives) >= args.min_positive_rows and len(negatives) >= args.min_negative_rows:
        gate = "partial_requires_residual_refinement"
    else:
        gate = "hold_insufficient_residual_support"

    return {
        "candidate": candidate,
        "rows": len(dataset),
        "positive_rows": len(positives),
        "negative_rows": len(negatives),
        "positive_rate": len(positives) / len(dataset) if dataset else 0.0,
        "positive_run_labels": distinct_count(positives, "diagnostic_label"),
        "positive_agents": distinct_count(positives, "agent"),
        "positive_targets": distinct_count(positives, "target_key"),
        "positive_option_reasons": distinct_count(positives, "option_reason"),
        "top_positive_profile_rate": top_profile_rate,
        "mean_reward_positive": reward_pos,
        "mean_reward_negative": reward_neg,
        "reward_only_contrast": reward_contrast,
        "best_pre_action_f1_positive": best_f1,
        "best_pre_action_balanced_accuracy": best_bal,
        "shortcut_like_feature_sets": ";".join(shortcut_feature_sets),
        "gate": gate,
        "gate_reasons": ";".join(reasons),
    }


def candidate_positive(row: dict[str, Any], *, horizon: str, mode: str) -> bool:
    if mode == "no_adverse":
        return to_int(row.get("adverse_delta")) == 0 and to_int(row.get("future5_bad")) == 0
    return to_float(row.get(f"{horizon}_sum")) >= 0 and to_int(row.get(f"{horizon}_bad")) == 0


def shortcut_audit(dataset: list[dict[str, Any]], args: argparse.Namespace) -> tuple[float, float, list[str]]:
    if len({int(row["label"]) for row in dataset}) < 2:
        return 0.0, 0.0, []
    best_f1 = 0.0
    best_bal = 0.0
    shortcut_sets = []
    for feature_set, feature_columns in FEATURE_SETS.items():
        fold_metrics = []
        for value in sorted({str(row.get("diagnostic_label", "")) for row in dataset}):
            train = [row for row in dataset if str(row.get("diagnostic_label", "")) != value]
            test = [row for row in dataset if str(row.get("diagnostic_label", "")) == value]
            if len({int(row["label"]) for row in train}) < 2 or len({int(row["label"]) for row in test}) < 2:
                continue
            model = OneHotLogisticModel(feature_columns=feature_columns)
            model.fit(train, epochs=args.epochs, lr=args.lr, l2=args.l2)
            scores = model.predict_proba(test)
            y_true = [int(row["label"]) for row in test]
            y_pred = [1 if score >= args.threshold else 0 for score in scores]
            metrics = binary_metrics(y_true, y_pred, scores)
            fold_metrics.append(metrics)
        if not fold_metrics:
            continue
        mean_f1 = mean(float(row["f1_positive"]) for row in fold_metrics)
        mean_bal = mean(float(row["balanced_accuracy"]) for row in fold_metrics)
        best_f1 = max(best_f1, mean_f1)
        best_bal = max(best_bal, mean_bal)
        if mean_f1 >= args.shortcut_f1_threshold and mean_bal >= args.shortcut_balanced_accuracy_threshold:
            shortcut_sets.append(feature_set)
    return best_f1, best_bal, sorted(shortcut_sets)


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


def mean_field(rows: list[dict[str, Any]], field: str) -> float | str:
    values = [to_float(row.get(field)) for row in rows if row.get(field) not in (None, "")]
    return mean(values) if values else ""


def build_summary(
    args: argparse.Namespace,
    rows: list[dict[str, Any]],
    candidate_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    pass_rows = [row for row in candidate_rows if str(row["gate"]).startswith("pass")]
    partial_rows = [row for row in candidate_rows if str(row["gate"]).startswith("partial")]
    hold_rows = [row for row in candidate_rows if str(row["gate"]).startswith("hold")]
    if pass_rows:
        gate = "pass_to_tiny_counterfactual_consistency_for_selected_candidates"
    elif partial_rows:
        gate = "partial_refine_residual_candidates_before_counterfactual"
    else:
        gate = "hold_no_residual_candidate"
    return {
        "label": args.label,
        "delta_diagnostics": [{"label": label, "diagnostic_dir": str(path)} for label, path in args.delta_diagnostic],
        "rows": len(rows),
        "reward_neutral_rows": len(reward_neutral_rows(rows)),
        "candidates": len(candidate_rows),
        "pass_candidates": len(pass_rows),
        "partial_candidates": len(partial_rows),
        "hold_candidates": len(hold_rows),
        "candidate_gates": {row["candidate"]: row["gate"] for row in candidate_rows},
        "stage28_residual_gate": gate,
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "runtime_integration_gate_reason": (
            "Stage 28 is an offline residual-label audit. It cannot authorize runtime integration, "
            "trigger-head training, PPO/MAPPO, or larger evaluation."
        ),
        "command": " ".join(sys.argv),
    }


def write_outputs(out_dir: Path, summary: dict[str, Any], candidate_rows: list[dict[str, Any]]) -> None:
    write_csv(out_dir / "m16_mpbo_stage28_residual_candidates.csv", candidate_rows)
    (out_dir / "m16_mpbo_stage28_residual_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary, candidate_rows), encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=CANDIDATE_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(summary: dict[str, Any], candidate_rows: list[dict[str, Any]]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- rows: {summary['rows']}",
        f"- reward_neutral_rows: {summary['reward_neutral_rows']}",
        f"- candidates: {summary['candidates']}",
        f"- pass_candidates: {summary['pass_candidates']}",
        f"- partial_candidates: {summary['partial_candidates']}",
        f"- hold_candidates: {summary['hold_candidates']}",
        f"- stage28_residual_gate: {summary['stage28_residual_gate']}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        "",
        "| Candidate | Gate | Pos | Neg | Runs+ | Agents+ | Targets+ | Best F1+ | Best BalAcc | Reward Contrast | Reasons |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in candidate_rows:
        lines.append(
            f"| `{row['candidate']}` | `{row['gate']}` | {row['positive_rows']} | "
            f"{row['negative_rows']} | {row['positive_run_labels']} | {row['positive_agents']} | "
            f"{row['positive_targets']} | {float(row['best_pre_action_f1_positive']):.4f} | "
            f"{float(row['best_pre_action_balanced_accuracy']):.4f} | "
            f"{float(row['reward_only_contrast']):.4f} | {row['gate_reasons'] or 'none'} |"
        )
    lines.extend(["", "## Interpretation", "", summary["runtime_integration_gate_reason"], ""])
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
