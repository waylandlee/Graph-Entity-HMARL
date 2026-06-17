from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any


CLAIM_FIELDS = (
    "claim_id",
    "manuscript_section",
    "claim_strength",
    "claim_text",
    "evidence",
    "required_qualification",
    "primary_artifact",
)

PROHIBITED_FIELDS = (
    "claim_id",
    "prohibited_claim",
    "reason",
    "safe_alternative",
    "blocking_evidence",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage 33 writing claim-evidence pack for the M16 MPBO residual label branch."
    )
    parser.add_argument("--stage32-summary", required=True, type=Path)
    parser.add_argument("--stage32-table", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_stage33_mpbo_claim_evidence_pack")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    summary32 = load_json(args.stage32_summary)
    report_rows = load_report_table(args.stage32_table)
    claim_rows = build_claim_rows(summary32, report_rows)
    prohibited_rows = build_prohibited_rows(summary32)
    summary = build_summary(args, summary32, report_rows, claim_rows, prohibited_rows)
    write_outputs(args.out_dir, summary, claim_rows, prohibited_rows)
    print(
        json.dumps(
            {
                "supported_claims": summary["supported_claims"],
                "prohibited_claims": summary["prohibited_claims"],
                "stage33_claim_pack_gate": summary["stage33_claim_pack_gate"],
                "manuscript_use_gate": summary["manuscript_use_gate"],
                "runtime_integration_gate": summary["runtime_integration_gate"],
                "training_gate": summary["training_gate"],
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))


def load_report_table(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        raise FileNotFoundError(path)
    if path.suffix.lower() == ".json":
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, list):
            raise ValueError(f"Expected a list in {path}")
        return [dict(row) for row in data]
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def build_claim_rows(summary32: dict[str, Any], report_rows: list[dict[str, Any]]) -> list[dict[str, str]]:
    stage = {str(row.get("stage", "")): row for row in report_rows}
    stage28 = stage.get("Stage 28", {})
    stage29 = stage.get("Stage 29", {})
    stage30 = stage.get("Stage 30", {})
    stage31 = stage.get("Stage 31", {})
    dataset = f"{int_value(summary32.get('dataset_rows'))} rows with {int_value(summary32.get('positive_rows'))}/{int_value(summary32.get('negative_rows'))} positive/negative labels"
    flips = f"{int_value(summary32.get('residual_flip_rows'))} pooled residual flips with {int_value(summary32.get('positive_flip_rows'))}/{int_value(summary32.get('negative_flip_rows'))} positive/negative flips"
    calibration = (
        f"Stage 31 gate {summary32.get('stage31_calibration_gate', '')}; "
        "mean allowed AUROC/Brier/ECE 0.5973/0.2369/0.1396"
    )
    return [
        {
            "claim_id": "M16-C1",
            "manuscript_section": "Method / Objective Design",
            "claim_strength": "supported_offline_definition",
            "claim_text": "M16 defines a reward-neutral future-window residual label for studying delayed mission-safety outcomes.",
            "evidence": f"Frozen label dataset: {dataset}; Stage 30 gate {summary32.get('stage30_label_spec_gate', '')}.",
            "required_qualification": "Describe this as an offline label specification, not as a runtime reward or trained policy objective.",
            "primary_artifact": str(stage30.get("primary_artifact", summary32.get("stage30_dataset", ""))),
        },
        {
            "claim_id": "M16-C2",
            "manuscript_section": "Diagnostic Results",
            "claim_strength": "limited_positive_evidence",
            "claim_text": "The residual signal remains nontrivial after filtering to immediate-reward-neutral rows.",
            "evidence": str(stage28.get("key_result", "")),
            "required_qualification": "Limit the claim to existing offline logs and delayed residual labels.",
            "primary_artifact": str(stage28.get("primary_artifact", summary32.get("stage28_candidates", ""))),
        },
        {
            "claim_id": "M16-C3",
            "manuscript_section": "Diagnostic Results",
            "claim_strength": "source_local_counterfactual_evidence",
            "claim_text": "A tiny paired counterfactual audit finds direction-consistent residual label flips.",
            "evidence": flips,
            "required_qualification": "State that the positive evidence is source-local and concentrated in the Stage 10 cap10 paired source.",
            "primary_artifact": str(stage29.get("primary_artifact", summary32.get("stage29_sources", ""))),
        },
        {
            "claim_id": "M16-C4",
            "manuscript_section": "Limitations / Boundary Evidence",
            "claim_strength": "negative_calibration_boundary",
            "claim_text": "The frozen residual label is not reliable enough to justify a calibrated runtime head.",
            "evidence": calibration,
            "required_qualification": "Use this as a negative boundary explaining why no auxiliary-head training or closed-loop integration was run.",
            "primary_artifact": str(stage31.get("primary_artifact", summary32.get("stage31_summary", ""))),
        },
        {
            "claim_id": "M16-C5",
            "manuscript_section": "Discussion / Future Work",
            "claim_strength": "method_boundary",
            "claim_text": "M16 residual-label work currently supports a method-boundary discussion rather than a performance claim.",
            "evidence": (
                f"Stage 32 gate {summary32.get('stage32_report_gate', '')}; "
                f"manuscript gate {summary32.get('manuscript_use_gate', '')}; "
                f"runtime/training gates {summary32.get('runtime_integration_gate', '')}/{summary32.get('training_gate', '')}."
            ),
            "required_qualification": "Keep the result out of main performance tables unless a future low-cost gate authorizes closed-loop evaluation.",
            "primary_artifact": str(summary32.get("stage30_dataset", "")),
        },
    ]


def build_prohibited_rows(summary32: dict[str, Any]) -> list[dict[str, str]]:
    return [
        {
            "claim_id": "M16-P1",
            "prohibited_claim": "M16 residual labels improve closed-loop CAGE4 reward.",
            "reason": "Stages 28-33 are offline diagnostics and writing artifacts only.",
            "safe_alternative": "M16 residual labels provide offline objective-design evidence and a boundary for future closed-loop work.",
            "blocking_evidence": f"runtime/training gates {summary32.get('runtime_integration_gate', '')}/{summary32.get('training_gate', '')}.",
        },
        {
            "claim_id": "M16-P2",
            "prohibited_claim": "The residual label can be used as a calibrated predictor.",
            "reason": "Stage 31 failed the calibration gate.",
            "safe_alternative": "The calibration preflight is a negative result that blocks runtime head training.",
            "blocking_evidence": f"Stage 31 gate {summary32.get('stage31_calibration_gate', '')}.",
        },
        {
            "claim_id": "M16-P3",
            "prohibited_claim": "Stage 28-32 evidence replaces official-style 100 x 500 evaluation.",
            "reason": "The evidence chain contains no new official-style rollout and no policy comparison.",
            "safe_alternative": "Use Stage 28-32 as offline evidence, not as a leaderboard protocol result.",
            "blocking_evidence": f"large evaluation gate {summary32.get('large_evaluation_gate', '')}.",
        },
        {
            "claim_id": "M16-P4",
            "prohibited_claim": "M16 residual labels outperform KEEP or any leaderboard baseline.",
            "reason": "No KEEP comparison or leaderboard-style metric is produced in this branch.",
            "safe_alternative": "Compare KEEP only with approved closed-loop evaluation outputs, not this offline label report.",
            "blocking_evidence": "Stage 33 has no external baseline input.",
        },
        {
            "claim_id": "M16-P5",
            "prohibited_claim": "Counterfactual consistency generalizes across all tested sources.",
            "reason": "Stage 29 positive evidence is concentrated in Stage 10 cap10; Stage 14 sources have zero residual flips.",
            "safe_alternative": "Report source-local counterfactual evidence and name the zero-flip boundary.",
            "blocking_evidence": f"pooled flips {int_value(summary32.get('residual_flip_rows'))}, source-local limitation from Stage 32.",
        },
    ]


def build_summary(
    args: argparse.Namespace,
    summary32: dict[str, Any],
    report_rows: list[dict[str, Any]],
    claim_rows: list[dict[str, str]],
    prohibited_rows: list[dict[str, str]],
) -> dict[str, Any]:
    reasons = []
    if summary32.get("stage32_report_gate") != "pass_to_manuscript_evidence_table_only":
        reasons.append("stage32_report_gate_not_pass")
    if summary32.get("manuscript_use_gate") != "offline_explanatory_evidence_only":
        reasons.append("stage32_manuscript_gate_not_offline_only")
    if summary32.get("runtime_integration_gate") != "hold":
        reasons.append("runtime_gate_not_hold")
    if summary32.get("training_gate") != "hold":
        reasons.append("training_gate_not_hold")
    if summary32.get("large_evaluation_gate") != "hold":
        reasons.append("large_evaluation_gate_not_hold")
    if len(report_rows) < 4:
        reasons.append("incomplete_stage32_report_rows")
    gate = "pass_to_manuscript_claim_evidence_pack_only" if not reasons else "hold_claim_pack_inconsistent_inputs"
    return {
        "label": args.label,
        "stage32_summary": str(args.stage32_summary),
        "stage32_table": str(args.stage32_table),
        "dataset_rows": int_value(summary32.get("dataset_rows")),
        "positive_rows": int_value(summary32.get("positive_rows")),
        "negative_rows": int_value(summary32.get("negative_rows")),
        "residual_flip_rows": int_value(summary32.get("residual_flip_rows")),
        "stage33_claim_pack_gate": gate,
        "manuscript_use_gate": "claim_evidence_pack_only" if not reasons else "hold",
        "gate_reasons": ";".join(reasons),
        "supported_claims": len(claim_rows),
        "prohibited_claims": len(prohibited_rows),
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "recommended_next_action": (
            "Use the claim-evidence pack for writing method, diagnostic, limitation, and future-work sections only; "
            "do not use it as a closed-loop performance or baseline-comparison result."
        ),
        "command": " ".join(sys.argv),
    }


def int_value(value: Any) -> int:
    if value in (None, ""):
        return 0
    return int(float(value))


def write_outputs(
    out_dir: Path,
    summary: dict[str, Any],
    claim_rows: list[dict[str, str]],
    prohibited_rows: list[dict[str, str]],
) -> None:
    write_csv(out_dir / "m16_mpbo_stage33_claims.csv", CLAIM_FIELDS, claim_rows)
    write_csv(out_dir / "m16_mpbo_stage33_prohibited_claims.csv", PROHIBITED_FIELDS, prohibited_rows)
    (out_dir / "m16_mpbo_stage33_claim_pack_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary, claim_rows, prohibited_rows), encoding="utf-8")


def write_csv(path: Path, fieldnames: tuple[str, ...], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(
    summary: dict[str, Any],
    claim_rows: list[dict[str, str]],
    prohibited_rows: list[dict[str, str]],
) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- dataset_rows: {summary['dataset_rows']}",
        f"- positive_rows: {summary['positive_rows']}",
        f"- negative_rows: {summary['negative_rows']}",
        f"- residual_flip_rows: {summary['residual_flip_rows']}",
        f"- supported_claims: {summary['supported_claims']}",
        f"- prohibited_claims: {summary['prohibited_claims']}",
        f"- stage33_claim_pack_gate: {summary['stage33_claim_pack_gate']}",
        f"- manuscript_use_gate: {summary['manuscript_use_gate']}",
        f"- gate_reasons: {summary['gate_reasons'] or 'none'}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        f"- training_gate: {summary['training_gate']}",
        "",
        "## Supported Claims",
        "",
        "| ID | Section | Strength | Claim | Evidence | Required Qualification |",
        "| --- | --- | --- | --- | --- | --- |",
    ]
    for row in claim_rows:
        lines.append(
            "| {claim_id} | {manuscript_section} | `{claim_strength}` | {claim_text} | {evidence} | {required_qualification} |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(["", "## Prohibited Claims", "", "| ID | Prohibited Claim | Reason | Safe Alternative |", "| --- | --- | --- | --- |"])
    for row in prohibited_rows:
        lines.append(
            "| {claim_id} | {prohibited_claim} | {reason} | {safe_alternative} |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(["", "## Recommended Next Action", "", summary["recommended_next_action"], ""])
    return "\n".join(lines)


def escape_md(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


if __name__ == "__main__":
    raise SystemExit(main())
