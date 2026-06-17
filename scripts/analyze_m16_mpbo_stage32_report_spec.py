from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any


REPORT_FIELDS = (
    "stage",
    "evidence_role",
    "primary_artifact",
    "key_result",
    "gate",
    "paper_use",
    "limitation",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage 32 manuscript report specification for the M16 MPBO residual label evidence chain."
    )
    parser.add_argument("--stage28-summary", required=True, type=Path)
    parser.add_argument("--stage28-candidates", required=True, type=Path)
    parser.add_argument("--stage29-summary", required=True, type=Path)
    parser.add_argument("--stage29-sources", required=True, type=Path)
    parser.add_argument("--stage30-summary", required=True, type=Path)
    parser.add_argument("--stage30-dataset", required=True, type=Path)
    parser.add_argument("--stage31-summary", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_stage32_mpbo_residual_report_spec")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    inputs = load_inputs(args)
    report_rows = build_report_rows(args, inputs)
    summary = build_summary(args, inputs, report_rows)
    write_outputs(args.out_dir, summary, report_rows)
    print(
        json.dumps(
            {
                "dataset_rows": summary["dataset_rows"],
                "positive_rows": summary["positive_rows"],
                "negative_rows": summary["negative_rows"],
                "stage32_report_gate": summary["stage32_report_gate"],
                "manuscript_use_gate": summary["manuscript_use_gate"],
                "runtime_integration_gate": summary["runtime_integration_gate"],
                "training_gate": summary["training_gate"],
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


def load_inputs(args: argparse.Namespace) -> dict[str, Any]:
    dataset_counts = count_dataset(args.stage30_dataset)
    return {
        "stage28_summary": load_json(args.stage28_summary),
        "stage28_candidates": load_csv(args.stage28_candidates),
        "stage29_summary": load_json(args.stage29_summary),
        "stage29_sources": load_csv(args.stage29_sources),
        "stage30_summary": load_json(args.stage30_summary),
        "stage30_dataset_counts": dataset_counts,
        "stage31_summary": load_json(args.stage31_summary),
    }


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))


def load_csv(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(path)
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def count_dataset(path: Path) -> dict[str, int]:
    rows = load_csv(path)
    positives = sum(1 for row in rows if int(float(row.get("label", 0))) == 1)
    return {
        "rows": len(rows),
        "positive_rows": positives,
        "negative_rows": len(rows) - positives,
    }


def build_report_rows(args: argparse.Namespace, inputs: dict[str, Any]) -> list[dict[str, str]]:
    stage28_candidate = find_row(
        inputs["stage28_candidates"],
        "candidate",
        "reward_neutral_future5_safe_residual",
    )
    stage29_sources = inputs["stage29_sources"]
    stage29_source_rows = source_only_rows(stage29_sources)
    stage30 = inputs["stage30_summary"]
    stage31 = inputs["stage31_summary"]
    source_with_flips = max(stage29_source_rows, key=lambda row: to_float(row.get("residual_flip_rows")), default={})

    return [
        {
            "stage": "Stage 28",
            "evidence_role": "reward-neutral residual signal",
            "primary_artifact": str(args.stage28_candidates),
            "key_result": (
                f"{int_float(stage28_candidate.get('positive_rows'))}/{int_float(stage28_candidate.get('negative_rows'))} "
                f"positive/negative rows; reward contrast {fmt(stage28_candidate.get('reward_only_contrast'))}; "
                f"best pre-action F1+ {fmt(stage28_candidate.get('best_pre_action_f1_positive'))}"
            ),
            "gate": str(stage28_candidate.get("gate", "")),
            "paper_use": "Use as evidence that a delayed safety residual remains after filtering reward_t == 0 rows.",
            "limitation": "Offline diagnostic only; not a runtime reward or policy improvement result.",
        },
        {
            "stage": "Stage 29",
            "evidence_role": "tiny counterfactual consistency",
            "primary_artifact": str(args.stage29_sources),
            "key_result": (
                f"{pooled_or_source_sum(stage29_sources, 'residual_flip_rows')} residual flips; "
                f"{pooled_or_source_sum(stage29_sources, 'positive_flip_rows')}/"
                f"{pooled_or_source_sum(stage29_sources, 'negative_flip_rows')} "
                f"positive/negative flips; strongest source {source_with_flips.get('source', '')} "
                f"with consistency {fmt(source_with_flips.get('direction_consistency_rate'))}"
            ),
            "gate": str(inputs["stage29_summary"].get("stage29_counterfactual_gate", "")),
            "paper_use": "Use as local causal-sensitivity evidence for the residual label definition.",
            "limitation": "Positive evidence is source-local; Stage 14 micro-counterfactual sources had zero residual flips.",
        },
        {
            "stage": "Stage 30",
            "evidence_role": "frozen label specification",
            "primary_artifact": str(args.stage30_dataset),
            "key_result": (
                f"dataset {int(stage30.get('dataset_rows', 0))} rows; "
                f"{int(stage30.get('positive_rows', 0))}/{int(stage30.get('negative_rows', 0))} positive/negative; "
                f"best allowed F1+ {fmt(stage30.get('best_allowed_f1_positive'))}; "
                f"best forbidden F1+ {fmt(stage30.get('best_forbidden_f1_positive'))}"
            ),
            "gate": str(stage30.get("stage30_label_spec_gate", "")),
            "paper_use": "Use as the frozen residual-label definition and reproducible dataset specification.",
            "limitation": "Label is derived from existing offline logs and must not be described as leaderboard performance.",
        },
        {
            "stage": "Stage 31",
            "evidence_role": "calibration boundary",
            "primary_artifact": str(args.stage31_summary),
            "key_result": (
                f"mean allowed AUROC/Brier/ECE {fmt(stage31.get('mean_allowed_auroc'))}/"
                f"{fmt(stage31.get('mean_allowed_brier'))}/{fmt(stage31.get('mean_allowed_ece'))}; "
                f"best allowed AUROC {fmt(stage31.get('best_allowed_auroc'))}"
            ),
            "gate": str(stage31.get("stage31_calibration_gate", "")),
            "paper_use": "Use as a negative calibration boundary explaining why no runtime head is trained from this label.",
            "limitation": "Current residual label is not reliable enough for calibrated probabilities or closed-loop integration.",
        },
    ]


def build_summary(args: argparse.Namespace, inputs: dict[str, Any], report_rows: list[dict[str, str]]) -> dict[str, Any]:
    stage28 = inputs["stage28_summary"]
    stage29 = inputs["stage29_summary"]
    stage30 = inputs["stage30_summary"]
    stage31 = inputs["stage31_summary"]
    dataset_counts = inputs["stage30_dataset_counts"]
    stage29_sources = inputs["stage29_sources"]

    reasons = []
    if stage28.get("stage28_residual_gate") != "pass_to_tiny_counterfactual_consistency_for_selected_candidates":
        reasons.append("stage28_residual_gate_not_pass")
    if stage29.get("stage29_counterfactual_gate") != "pass_to_residual_label_specification":
        reasons.append("stage29_counterfactual_gate_not_pass")
    if stage30.get("stage30_label_spec_gate") != "pass_to_residual_label_dataset_freeze":
        reasons.append("stage30_label_spec_gate_not_pass")
    if stage31.get("stage31_calibration_gate") != "hold_calibration_not_reliable":
        reasons.append("stage31_calibration_boundary_not_hold")
    if int(stage30.get("dataset_rows", 0)) != dataset_counts["rows"]:
        reasons.append("stage30_dataset_count_mismatch")
    if int(stage30.get("positive_rows", 0)) != dataset_counts["positive_rows"]:
        reasons.append("stage30_positive_count_mismatch")
    if int(stage30.get("negative_rows", 0)) != dataset_counts["negative_rows"]:
        reasons.append("stage30_negative_count_mismatch")
    if any(summary.get("runtime_integration_gate") != "hold" for summary in (stage28, stage29, stage30, stage31)):
        reasons.append("upstream_runtime_gate_not_hold")
    if any(summary.get("training_gate") != "hold" for summary in (stage28, stage29, stage30, stage31)):
        reasons.append("upstream_training_gate_not_hold")

    stage32_gate = "pass_to_manuscript_evidence_table_only" if not reasons else "hold_report_spec_inconsistent_inputs"
    manuscript_use_gate = "offline_explanatory_evidence_only" if not reasons else "hold"

    return {
        "label": args.label,
        "stage28_summary": str(args.stage28_summary),
        "stage28_candidates": str(args.stage28_candidates),
        "stage29_summary": str(args.stage29_summary),
        "stage29_sources": str(args.stage29_sources),
        "stage30_summary": str(args.stage30_summary),
        "stage30_dataset": str(args.stage30_dataset),
        "stage31_summary": str(args.stage31_summary),
        "dataset_rows": dataset_counts["rows"],
        "positive_rows": dataset_counts["positive_rows"],
        "negative_rows": dataset_counts["negative_rows"],
        "positive_rate": dataset_counts["positive_rows"] / dataset_counts["rows"] if dataset_counts["rows"] else 0.0,
        "residual_flip_rows": pooled_or_source_sum(stage29_sources, "residual_flip_rows"),
        "positive_flip_rows": pooled_or_source_sum(stage29_sources, "positive_flip_rows"),
        "negative_flip_rows": pooled_or_source_sum(stage29_sources, "negative_flip_rows"),
        "stage28_residual_gate": stage28.get("stage28_residual_gate", ""),
        "stage29_counterfactual_gate": stage29.get("stage29_counterfactual_gate", ""),
        "stage30_label_spec_gate": stage30.get("stage30_label_spec_gate", ""),
        "stage31_calibration_gate": stage31.get("stage31_calibration_gate", ""),
        "stage32_report_gate": stage32_gate,
        "manuscript_use_gate": manuscript_use_gate,
        "gate_reasons": ";".join(reasons),
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "recommended_next_action": (
            "Use the residual label as a manuscript evidence table and method-boundary artifact only; "
            "do not train runtime auxiliary heads, PPO/MAPPO, or official-style evaluations from it."
        ),
        "paper_claim_boundary": (
            "The evidence supports an offline mission-progress residual label specification, not a calibrated predictor, "
            "closed-loop policy mechanism, or leaderboard performance claim."
        ),
        "report_rows": len(report_rows),
        "command": " ".join(sys.argv),
    }


def find_row(rows: list[dict[str, Any]], field: str, value: str) -> dict[str, Any]:
    for row in rows:
        if row.get(field) == value:
            return row
    return {}


def source_only_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row for row in rows if str(row.get("source", "")).lower() != "pooled"]


def pooled_or_source_sum(rows: list[dict[str, Any]], field: str) -> int:
    pooled = find_row(rows, "source", "pooled")
    if pooled:
        return int_float(pooled.get(field))
    return sum_int(source_only_rows(rows), field)


def sum_int(rows: list[dict[str, Any]], field: str) -> int:
    return sum(int_float(row.get(field)) for row in rows)


def int_float(value: Any) -> int:
    if value in (None, ""):
        return 0
    return int(float(value))


def to_float(value: Any) -> float:
    if value in (None, ""):
        return 0.0
    return float(value)


def fmt(value: Any) -> str:
    return f"{to_float(value):.4f}"


def write_outputs(out_dir: Path, summary: dict[str, Any], report_rows: list[dict[str, str]]) -> None:
    with (out_dir / "m16_mpbo_stage32_report_table.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=REPORT_FIELDS)
        writer.writeheader()
        writer.writerows(report_rows)
    (out_dir / "m16_mpbo_stage32_report_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "m16_mpbo_stage32_report_table.json").write_text(
        json.dumps(report_rows, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary, report_rows), encoding="utf-8")


def render_summary_md(summary: dict[str, Any], report_rows: list[dict[str, str]]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- dataset_rows: {summary['dataset_rows']}",
        f"- positive_rows: {summary['positive_rows']}",
        f"- negative_rows: {summary['negative_rows']}",
        f"- residual_flip_rows: {summary['residual_flip_rows']}",
        f"- stage28_residual_gate: {summary['stage28_residual_gate']}",
        f"- stage29_counterfactual_gate: {summary['stage29_counterfactual_gate']}",
        f"- stage30_label_spec_gate: {summary['stage30_label_spec_gate']}",
        f"- stage31_calibration_gate: {summary['stage31_calibration_gate']}",
        f"- stage32_report_gate: {summary['stage32_report_gate']}",
        f"- manuscript_use_gate: {summary['manuscript_use_gate']}",
        f"- gate_reasons: {summary['gate_reasons'] or 'none'}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        f"- training_gate: {summary['training_gate']}",
        "",
        "## Manuscript Evidence Table",
        "",
        "| Stage | Evidence Role | Key Result | Gate | Paper Use | Limitation |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in report_rows:
        lines.append(
            "| {stage} | {evidence_role} | {key_result} | `{gate}` | {paper_use} | {limitation} |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(
        [
            "",
            "## Claim Boundary",
            "",
            summary["paper_claim_boundary"],
            "",
            "## Recommended Next Action",
            "",
            summary["recommended_next_action"],
            "",
        ]
    )
    return "\n".join(lines)


def escape_md(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


if __name__ == "__main__":
    raise SystemExit(main())
