from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any


PARAGRAPH_FIELDS = (
    "paragraph_id",
    "source_claim_id",
    "target_section",
    "paragraph_type",
    "draft_text",
    "evidence_anchor",
    "boundary_note",
)

TABLE_FIELDS = (
    "table_id",
    "target_section",
    "caption",
    "columns",
    "source_rows",
    "must_include",
    "must_exclude",
)

FIGURE_FIELDS = (
    "figure_id",
    "target_section",
    "figure_type",
    "caption",
    "source_rows",
    "boundary_note",
)

CHECKLIST_FIELDS = (
    "check_id",
    "target_section",
    "risk_phrase",
    "safe_rewrite",
    "severity",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage 35 manuscript paragraph/table pack for M16 MPBO residual-label writing."
    )
    parser.add_argument("--stage34-summary", required=True, type=Path)
    parser.add_argument("--section-pack", required=True, type=Path)
    parser.add_argument("--guardrails", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_stage35_mpbo_paragraph_table_pack")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    summary34 = load_json(args.stage34_summary)
    section_rows = load_csv(args.section_pack)
    guardrail_rows = load_csv(args.guardrails)
    paragraph_rows = build_paragraph_rows(section_rows)
    table_rows = build_table_rows(section_rows)
    figure_rows = build_figure_rows(section_rows)
    checklist_rows = build_checklist_rows(guardrail_rows)
    summary = build_summary(
        args,
        summary34,
        section_rows,
        guardrail_rows,
        paragraph_rows,
        table_rows,
        figure_rows,
        checklist_rows,
    )
    write_outputs(args.out_dir, summary, paragraph_rows, table_rows, figure_rows, checklist_rows)
    print(
        json.dumps(
            {
                "paragraph_rows": summary["paragraph_rows"],
                "table_rows": summary["table_rows"],
                "figure_rows": summary["figure_rows"],
                "checklist_rows": summary["checklist_rows"],
                "stage35_paragraph_pack_gate": summary["stage35_paragraph_pack_gate"],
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


def build_paragraph_rows(section_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    claims = {row.get("claim_id", ""): row for row in section_rows}
    ordered_ids = ["M16-C1", "M16-C4", "M16-C2", "M16-C3", "M16-C5"]
    rows: list[dict[str, str]] = []
    for claim_id in ordered_ids:
        row = claims.get(claim_id, {})
        if not row:
            continue
        rows.append(paragraph_for_claim(row))
    return rows


def paragraph_for_claim(row: dict[str, str]) -> dict[str, str]:
    claim_id = row.get("claim_id", "")
    if claim_id == "M16-C1":
        return {
            "paragraph_id": "P-DISC-OBJ-01",
            "source_claim_id": claim_id,
            "target_section": "Discussion: Mission-aware objective boundary",
            "paragraph_type": "method-boundary paragraph",
            "draft_text": (
                "The M16 residual-label branch defines a reward-neutral future-window label to examine delayed "
                "mission-safety evidence in existing logs. This label is useful as an offline objective-design probe "
                "because it isolates cases where the immediate reward is neutral while later safety outcomes remain informative."
            ),
            "evidence_anchor": row.get("evidence_anchor", ""),
            "boundary_note": row.get("qualification", ""),
        }
    if claim_id == "M16-C4":
        return {
            "paragraph_id": "P-LIM-CAL-01",
            "source_claim_id": claim_id,
            "target_section": "Limitations",
            "paragraph_type": "negative calibration paragraph",
            "draft_text": (
                "We therefore do not promote this residual label into a runtime auxiliary head. The calibration preflight "
                "remains below the reliability threshold, so the branch is treated as negative boundary evidence rather "
                "than as a deployable predictor or closed-loop training signal."
            ),
            "evidence_anchor": row.get("evidence_anchor", ""),
            "boundary_note": row.get("qualification", ""),
        }
    if claim_id == "M16-C2":
        return {
            "paragraph_id": "P-APP-SUP-01",
            "source_claim_id": claim_id,
            "target_section": "Appendix: M16 residual-label diagnostics",
            "paragraph_type": "diagnostic evidence paragraph",
            "draft_text": (
                "After filtering to immediate-reward-neutral rows, the frozen residual dataset retains nontrivial "
                "positive and negative support. This supports reporting the label as a diagnostic object, while avoiding "
                "any claim that it improves the evaluated policy."
            ),
            "evidence_anchor": row.get("evidence_anchor", ""),
            "boundary_note": row.get("qualification", ""),
        }
    if claim_id == "M16-C3":
        return {
            "paragraph_id": "P-APP-CF-01",
            "source_claim_id": claim_id,
            "target_section": "Appendix: M16 residual-label diagnostics",
            "paragraph_type": "counterfactual boundary paragraph",
            "draft_text": (
                "The tiny paired counterfactual audit gives source-local consistency evidence, with pooled residual flips "
                "concentrated in the Stage 10 cap10 source. This is useful for explaining why the label is not arbitrary, "
                "but it should be reported together with the zero-flip boundary in other sources."
            ),
            "evidence_anchor": row.get("evidence_anchor", ""),
            "boundary_note": row.get("qualification", ""),
        }
    return {
        "paragraph_id": "P-DISC-FW-01",
        "source_claim_id": claim_id,
        "target_section": "Discussion / Future Work",
        "paragraph_type": "future-work paragraph",
        "draft_text": (
            "Overall, the residual-label branch should be read as method-boundary evidence for future mission-aware "
            "objective design. It motivates a more reliable objective and calibration pipeline, but it does not replace "
            "closed-loop evaluation or external baseline comparison."
        ),
        "evidence_anchor": row.get("evidence_anchor", ""),
        "boundary_note": row.get("qualification", ""),
    }


def build_table_rows(section_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    claim_ids = ",".join(row.get("claim_id", "") for row in section_rows if row.get("claim_id"))
    return [
        {
            "table_id": "T-APP-M16-01",
            "target_section": "Appendix: M16 residual-label diagnostics",
            "caption": "Offline residual-label diagnostics for the M16 objective-design probe.",
            "columns": "Stage, diagnostic object, key metric, gate, manuscript use",
            "source_rows": "M16-C1,M16-C2,M16-C3,M16-C4",
            "must_include": (
                "1075 dataset rows; 385/690 positive/negative labels; reward contrast 0.0000; best pre-action F1+ 0.4759; "
                "45 pooled residual flips; 40/5 positive/negative flips; Stage 31 AUROC/Brier/ECE 0.5973/0.2369/0.1396"
            ),
            "must_exclude": "closed-loop reward gain; KEEP comparison; official-style 100 x 500 claim",
        },
        {
            "table_id": "T-LIM-M16-02",
            "target_section": "Limitations or Appendix",
            "caption": "Writing guardrails for M16 residual-label evidence.",
            "columns": "Risky claim, blocking evidence, safe manuscript wording",
            "source_rows": claim_ids,
            "must_include": "runtime/training/large-evaluation gates remain hold; use only as offline explanatory evidence",
            "must_exclude": "any row that promotes the branch into Main Results or baseline comparison",
        },
    ]


def build_figure_rows(section_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    claim_ids = ",".join(row.get("claim_id", "") for row in section_rows if row.get("claim_id"))
    return [
        {
            "figure_id": "F-DISC-M16-01",
            "target_section": "Discussion or Appendix",
            "figure_type": "evidence-gate flow diagram",
            "caption": "M16 residual-label evidence flow from offline label definition to calibration hold.",
            "source_rows": claim_ids,
            "boundary_note": (
                "Draw this as an audit/gate diagram, not as a policy architecture improvement or leaderboard result. "
                "The terminal node must be manuscript evidence only."
            ),
        }
    ]


def build_checklist_rows(guardrail_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    rows = []
    for guardrail in guardrail_rows:
        rows.append(
            {
                "check_id": guardrail.get("claim_id", ""),
                "target_section": guardrail.get("target_section", ""),
                "risk_phrase": guardrail.get("do_not_write", ""),
                "safe_rewrite": guardrail.get("safe_rewrite", ""),
                "severity": severity_for_guardrail(guardrail.get("claim_id", "")),
            }
        )
    return rows


def severity_for_guardrail(claim_id: str) -> str:
    if claim_id in {"M16-P1", "M16-P3", "M16-P4"}:
        return "blocker"
    return "major"


def build_summary(
    args: argparse.Namespace,
    summary34: dict[str, Any],
    section_rows: list[dict[str, str]],
    guardrail_rows: list[dict[str, str]],
    paragraph_rows: list[dict[str, str]],
    table_rows: list[dict[str, str]],
    figure_rows: list[dict[str, str]],
    checklist_rows: list[dict[str, str]],
) -> dict[str, Any]:
    reasons = []
    if summary34.get("stage34_section_pack_gate") != "pass_to_manuscript_section_planning_only":
        reasons.append("stage34_section_pack_gate_not_pass")
    if summary34.get("manuscript_use_gate") != "section_planning_only":
        reasons.append("stage34_manuscript_gate_not_section_planning")
    if summary34.get("runtime_integration_gate") != "hold":
        reasons.append("runtime_gate_not_hold")
    if summary34.get("training_gate") != "hold":
        reasons.append("training_gate_not_hold")
    if summary34.get("large_evaluation_gate") != "hold":
        reasons.append("large_evaluation_gate_not_hold")
    if len(section_rows) != int_value(summary34.get("section_rows")):
        reasons.append("section_row_count_mismatch")
    if len(guardrail_rows) != int_value(summary34.get("guardrail_rows")):
        reasons.append("guardrail_row_count_mismatch")
    if any(row.get("target_section") == "Main Results" for row in paragraph_rows):
        reasons.append("paragraph_placed_in_main_results")
    forbidden_terms = ("outperform", "closed-loop reward improvement", "KEEP comparison", "official-style 100 x 500 result")
    for row in paragraph_rows:
        text = row.get("draft_text", "")
        if any(term in text for term in forbidden_terms):
            reasons.append("paragraph_contains_forbidden_performance_claim")
            break

    gate = "pass_to_manuscript_paragraph_table_pack_only" if not reasons else "hold_paragraph_pack_inconsistent_inputs"
    return {
        "label": args.label,
        "stage34_summary": str(args.stage34_summary),
        "section_pack": str(args.section_pack),
        "guardrails": str(args.guardrails),
        "paragraph_rows": len(paragraph_rows),
        "table_rows": len(table_rows),
        "figure_rows": len(figure_rows),
        "checklist_rows": len(checklist_rows),
        "stage35_paragraph_pack_gate": gate,
        "manuscript_use_gate": "paragraph_table_pack_only" if not reasons else "hold",
        "gate_reasons": ";".join(reasons),
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "recommended_next_action": (
            "Use this pack as draft-safe M16 discussion, limitation, and appendix material only; keep it out of main "
            "performance tables, KEEP comparison, official-style evaluation, runtime integration, and training."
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
    paragraph_rows: list[dict[str, str]],
    table_rows: list[dict[str, str]],
    figure_rows: list[dict[str, str]],
    checklist_rows: list[dict[str, str]],
) -> None:
    write_csv(out_dir / "m16_mpbo_stage35_paragraphs.csv", PARAGRAPH_FIELDS, paragraph_rows)
    write_csv(out_dir / "m16_mpbo_stage35_tables.csv", TABLE_FIELDS, table_rows)
    write_csv(out_dir / "m16_mpbo_stage35_figures.csv", FIGURE_FIELDS, figure_rows)
    write_csv(out_dir / "m16_mpbo_stage35_claim_checklist.csv", CHECKLIST_FIELDS, checklist_rows)
    (out_dir / "m16_mpbo_stage35_paragraph_pack_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(
        render_summary_md(summary, paragraph_rows, table_rows, figure_rows, checklist_rows), encoding="utf-8"
    )


def write_csv(path: Path, fieldnames: tuple[str, ...], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(
    summary: dict[str, Any],
    paragraph_rows: list[dict[str, str]],
    table_rows: list[dict[str, str]],
    figure_rows: list[dict[str, str]],
    checklist_rows: list[dict[str, str]],
) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- paragraph_rows: {summary['paragraph_rows']}",
        f"- table_rows: {summary['table_rows']}",
        f"- figure_rows: {summary['figure_rows']}",
        f"- checklist_rows: {summary['checklist_rows']}",
        f"- stage35_paragraph_pack_gate: {summary['stage35_paragraph_pack_gate']}",
        f"- manuscript_use_gate: {summary['manuscript_use_gate']}",
        f"- gate_reasons: {summary['gate_reasons'] or 'none'}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        f"- training_gate: {summary['training_gate']}",
        f"- large_evaluation_gate: {summary['large_evaluation_gate']}",
        "",
        "## Draft-Safe Paragraphs",
        "",
        "| Paragraph | Section | Type | Draft Text | Boundary |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in paragraph_rows:
        lines.append(
            "| {paragraph_id} | {target_section} | {paragraph_type} | {draft_text} | {boundary_note} |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(["", "## Appendix Table Specs", "", "| Table | Section | Caption | Must Include | Must Exclude |", "| --- | --- | --- | --- | --- |"])
    for row in table_rows:
        lines.append(
            "| {table_id} | {target_section} | {caption} | {must_include} | {must_exclude} |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(["", "## Figure Specs", "", "| Figure | Section | Type | Caption | Boundary |", "| --- | --- | --- | --- | --- |"])
    for row in figure_rows:
        lines.append(
            "| {figure_id} | {target_section} | {figure_type} | {caption} | {boundary_note} |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(["", "## Claim Checklist", "", "| Check | Section | Risk Phrase | Safe Rewrite | Severity |", "| --- | --- | --- | --- | --- |"])
    for row in checklist_rows:
        lines.append(
            "| {check_id} | {target_section} | {risk_phrase} | {safe_rewrite} | `{severity}` |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(["", "## Recommended Next Action", "", summary["recommended_next_action"], ""])
    return "\n".join(lines)


def escape_md(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


if __name__ == "__main__":
    raise SystemExit(main())
