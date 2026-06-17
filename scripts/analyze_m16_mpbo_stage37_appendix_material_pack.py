from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any


TABLE_DRAFT_FIELDS = (
    "table_id",
    "target_section",
    "caption",
    "draft_markdown",
    "boundary_note",
)

FIGURE_CHECKLIST_FIELDS = (
    "figure_id",
    "target_section",
    "figure_type",
    "caption",
    "required_nodes",
    "must_not_show",
    "boundary_note",
)

INSERTION_FIELDS = (
    "item_id",
    "source_id",
    "target_section",
    "insertion_type",
    "insertion_action",
    "precondition",
    "blocked_from",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage 37 appendix table draft and manuscript insertion plan for M16 residual-label materials."
    )
    parser.add_argument("--stage36-summary", required=True, type=Path)
    parser.add_argument("--paragraphs", required=True, type=Path)
    parser.add_argument("--tables", required=True, type=Path)
    parser.add_argument("--figures", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_stage37_mpbo_appendix_material_pack")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    summary36 = load_json(args.stage36_summary)
    paragraph_rows = load_csv(args.paragraphs)
    table_spec_rows = load_csv(args.tables)
    figure_spec_rows = load_csv(args.figures)
    table_drafts = build_table_drafts(table_spec_rows)
    figure_checklist = build_figure_checklist(figure_spec_rows)
    insertion_plan = build_insertion_plan(paragraph_rows, table_spec_rows, figure_spec_rows)
    summary = build_summary(
        args,
        summary36,
        paragraph_rows,
        table_spec_rows,
        figure_spec_rows,
        table_drafts,
        figure_checklist,
        insertion_plan,
    )
    write_outputs(args.out_dir, summary, table_drafts, figure_checklist, insertion_plan)
    print(
        json.dumps(
            {
                "table_draft_rows": summary["table_draft_rows"],
                "figure_checklist_rows": summary["figure_checklist_rows"],
                "insertion_plan_rows": summary["insertion_plan_rows"],
                "stage37_appendix_pack_gate": summary["stage37_appendix_pack_gate"],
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


def load_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        raise FileNotFoundError(path)
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def build_table_drafts(table_spec_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for spec in table_spec_rows:
        table_id = spec.get("table_id", "")
        if table_id == "T-APP-M16-01":
            draft = "\n".join(
                [
                    "| Stage | Diagnostic object | Key metric | Gate | Manuscript use |",
                    "| --- | --- | --- | --- | --- |",
                    "| Stage 28 | Reward-neutral residual audit | dataset rows 1075; positive/negative 385/690; reward contrast 0.0000; best pre-action F1+ 0.4759 | pass to tiny counterfactual consistency | offline diagnostic evidence only |",
                    "| Stage 29 | Tiny paired counterfactual audit | pooled residual flips 45; positive/negative flips 40/5; direction consistency 1.0000 | pass to residual label specification | source-local boundary evidence |",
                    "| Stage 30 | Frozen residual label specification | label dataset 1075 rows; positive/negative 385/690 | pass to residual label dataset freeze | offline label definition |",
                    "| Stage 31 | Calibration preflight | mean AUROC/Brier/ECE 0.5973/0.2369/0.1396 | hold calibration not reliable | negative calibration boundary |",
                    "| Stage 32-36 | Manuscript evidence and claim boundary | no blocker/major unqualified claim violations in Stage 36 scan | pass to draft integration only | discussion, limitations, appendix only |",
                ]
            )
        elif table_id == "T-LIM-M16-02":
            draft = "\n".join(
                [
                    "| Risk boundary | Blocking evidence | Safe manuscript use |",
                    "| --- | --- | --- |",
                    "| Closed-loop reward improvement | no closed-loop policy evaluation in Stage 28-36 | use as offline objective-design evidence only |",
                    "| Calibrated runtime predictor | Stage 31 calibration gate is hold | report as negative calibration boundary |",
                    "| Official-style 100 x 500 replacement | Stage 28-36 use existing/offline evidence only | keep out of official-style protocol results |",
                    "| KEEP or leaderboard comparison | no comparable external baseline metric in this branch | compare KEEP only with approved closed-loop outputs |",
                    "| Cross-source counterfactual generalization | Stage 29 evidence is source-local; Stage 14 sources have zero flips | name the source-local boundary |",
                ]
            )
        else:
            draft = "| Item | Evidence | Boundary |\n| --- | --- | --- |\n| To be filled | Use Stage 35 source rows | Appendix only |"
        rows.append(
            {
                "table_id": table_id,
                "target_section": spec.get("target_section", ""),
                "caption": spec.get("caption", ""),
                "draft_markdown": draft,
                "boundary_note": f"Must exclude: {spec.get('must_exclude', '')}",
            }
        )
    return rows


def build_figure_checklist(figure_spec_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for spec in figure_spec_rows:
        rows.append(
            {
                "figure_id": spec.get("figure_id", ""),
                "target_section": spec.get("target_section", ""),
                "figure_type": spec.get("figure_type", ""),
                "caption": spec.get("caption", ""),
                "required_nodes": "Stage 28 audit; Stage 29 counterfactual; Stage 30 freeze; Stage 31 calibration hold; Stage 32-36 manuscript-only gates",
                "must_not_show": "policy reward improvement; KEEP comparison; official leaderboard result; runtime auxiliary head",
                "boundary_note": spec.get("boundary_note", ""),
            }
        )
    return rows


def build_insertion_plan(
    paragraph_rows: list[dict[str, str]],
    table_spec_rows: list[dict[str, str]],
    figure_spec_rows: list[dict[str, str]],
) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for paragraph in paragraph_rows:
        rows.append(
            {
                "item_id": f"INS-{paragraph.get('paragraph_id', '')}",
                "source_id": paragraph.get("paragraph_id", ""),
                "target_section": paragraph.get("target_section", ""),
                "insertion_type": "paragraph",
                "insertion_action": "Insert only after main performance claims are complete and clearly separated from M16 residual-label boundary evidence.",
                "precondition": "Stage 36 claim scan passes with zero blocker and major violations.",
                "blocked_from": "Main Results; KEEP comparison; official-style evaluation protocol",
            }
        )
    for table in table_spec_rows:
        rows.append(
            {
                "item_id": f"INS-{table.get('table_id', '')}",
                "source_id": table.get("table_id", ""),
                "target_section": table.get("target_section", ""),
                "insertion_type": "table",
                "insertion_action": "Insert as appendix or limitation support with the manuscript-only gate stated in the caption or surrounding text.",
                "precondition": "Use only Stage 28-36 offline/manuscript evidence.",
                "blocked_from": "Main Results performance table; KEEP comparison table",
            }
        )
    for figure in figure_spec_rows:
        rows.append(
            {
                "item_id": f"INS-{figure.get('figure_id', '')}",
                "source_id": figure.get("figure_id", ""),
                "target_section": figure.get("target_section", ""),
                "insertion_type": "figure",
                "insertion_action": "Draw as an evidence-gate flow diagram ending at manuscript evidence only.",
                "precondition": "No arrow may imply policy performance improvement or runtime integration.",
                "blocked_from": "architecture-as-performance figure; leaderboard result figure",
            }
        )
    return rows


def build_summary(
    args: argparse.Namespace,
    summary36: dict[str, Any],
    paragraph_rows: list[dict[str, str]],
    table_spec_rows: list[dict[str, str]],
    figure_spec_rows: list[dict[str, str]],
    table_drafts: list[dict[str, str]],
    figure_checklist: list[dict[str, str]],
    insertion_plan: list[dict[str, str]],
) -> dict[str, Any]:
    reasons = []
    if summary36.get("stage36_claim_scan_gate") != "pass_to_manuscript_draft_integration_only":
        reasons.append("stage36_claim_scan_gate_not_pass")
    if summary36.get("manuscript_use_gate") != "draft_integration_only":
        reasons.append("stage36_manuscript_gate_not_draft_integration")
    if int_value(summary36.get("blocker_violations")) != 0:
        reasons.append("stage36_blocker_violations_present")
    if int_value(summary36.get("major_violations")) != 0:
        reasons.append("stage36_major_violations_present")
    if summary36.get("runtime_integration_gate") != "hold":
        reasons.append("runtime_gate_not_hold")
    if summary36.get("training_gate") != "hold":
        reasons.append("training_gate_not_hold")
    if summary36.get("large_evaluation_gate") != "hold":
        reasons.append("large_evaluation_gate_not_hold")
    if len(table_drafts) != len(table_spec_rows):
        reasons.append("table_draft_count_mismatch")
    if len(figure_checklist) != len(figure_spec_rows):
        reasons.append("figure_checklist_count_mismatch")
    if len(insertion_plan) != len(paragraph_rows) + len(table_spec_rows) + len(figure_spec_rows):
        reasons.append("insertion_plan_count_mismatch")

    gate = "pass_to_appendix_material_integration_only" if not reasons else "hold_appendix_material_pack_inconsistent_inputs"
    return {
        "label": args.label,
        "stage36_summary": str(args.stage36_summary),
        "paragraphs": str(args.paragraphs),
        "tables": str(args.tables),
        "figures": str(args.figures),
        "paragraph_rows": len(paragraph_rows),
        "table_spec_rows": len(table_spec_rows),
        "figure_spec_rows": len(figure_spec_rows),
        "table_draft_rows": len(table_drafts),
        "figure_checklist_rows": len(figure_checklist),
        "insertion_plan_rows": len(insertion_plan),
        "stage37_appendix_pack_gate": gate,
        "manuscript_use_gate": "appendix_material_only" if not reasons else "hold",
        "gate_reasons": ";".join(reasons),
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "recommended_next_action": (
            "Use this pack to draft appendix tables, a limitation table, and an evidence-gate flow figure only; "
            "do not use it as runtime, training, KEEP-comparison, or official-style evaluation evidence."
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
    table_drafts: list[dict[str, str]],
    figure_checklist: list[dict[str, str]],
    insertion_plan: list[dict[str, str]],
) -> None:
    write_csv(out_dir / "m16_mpbo_stage37_appendix_table_drafts.csv", TABLE_DRAFT_FIELDS, table_drafts)
    write_csv(out_dir / "m16_mpbo_stage37_figure_checklist.csv", FIGURE_CHECKLIST_FIELDS, figure_checklist)
    write_csv(out_dir / "m16_mpbo_stage37_insertion_plan.csv", INSERTION_FIELDS, insertion_plan)
    (out_dir / "m16_mpbo_stage37_appendix_pack_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary, table_drafts, figure_checklist, insertion_plan), encoding="utf-8")


def write_csv(path: Path, fieldnames: tuple[str, ...], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(
    summary: dict[str, Any],
    table_drafts: list[dict[str, str]],
    figure_checklist: list[dict[str, str]],
    insertion_plan: list[dict[str, str]],
) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- table_draft_rows: {summary['table_draft_rows']}",
        f"- figure_checklist_rows: {summary['figure_checklist_rows']}",
        f"- insertion_plan_rows: {summary['insertion_plan_rows']}",
        f"- stage37_appendix_pack_gate: {summary['stage37_appendix_pack_gate']}",
        f"- manuscript_use_gate: {summary['manuscript_use_gate']}",
        f"- gate_reasons: {summary['gate_reasons'] or 'none'}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        f"- training_gate: {summary['training_gate']}",
        f"- large_evaluation_gate: {summary['large_evaluation_gate']}",
        "",
        "## Appendix Table Drafts",
        "",
    ]
    for row in table_drafts:
        lines.extend([f"### {row['table_id']}", "", f"Caption: {row['caption']}", "", row["draft_markdown"], "", f"Boundary: {row['boundary_note']}", ""])
    lines.extend(["## Figure Checklist", "", "| Figure | Section | Required Nodes | Must Not Show |", "| --- | --- | --- | --- |"])
    for row in figure_checklist:
        lines.append(
            "| {figure_id} | {target_section} | {required_nodes} | {must_not_show} |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(["", "## Insertion Plan", "", "| Item | Source | Section | Type | Blocked From |", "| --- | --- | --- | --- | --- |"])
    for row in insertion_plan:
        lines.append(
            "| {item_id} | {source_id} | {target_section} | {insertion_type} | {blocked_from} |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(["", "## Recommended Next Action", "", summary["recommended_next_action"], ""])
    return "\n".join(lines)


def escape_md(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


if __name__ == "__main__":
    raise SystemExit(main())
