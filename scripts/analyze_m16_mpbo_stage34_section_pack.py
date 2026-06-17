from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any


SECTION_FIELDS = (
    "claim_id",
    "target_section",
    "placement",
    "paragraph_role",
    "safe_sentence",
    "evidence_anchor",
    "qualification",
)

GUARDRAIL_FIELDS = (
    "claim_id",
    "target_section",
    "do_not_write",
    "safe_rewrite",
    "reason",
)


SECTION_MAP = {
    "M16-C1": (
        "Discussion or Appendix: Mission-aware objective boundary",
        "short method-boundary paragraph",
        "Define the residual label as an offline objective-design probe.",
    ),
    "M16-C2": (
        "Appendix: M16 residual-label diagnostics",
        "diagnostic evidence table",
        "Report reward-neutral residual support without implying closed-loop gain.",
    ),
    "M16-C3": (
        "Appendix: M16 residual-label diagnostics",
        "counterfactual boundary paragraph",
        "Report source-local paired consistency and name the Stage 14 zero-flip boundary.",
    ),
    "M16-C4": (
        "Limitations",
        "negative calibration paragraph",
        "Explain why no calibrated auxiliary head or runtime integration was run.",
    ),
    "M16-C5": (
        "Discussion / Future Work",
        "future-work paragraph",
        "Position M16 residual labels as future objective evidence, not a main result.",
    ),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage 34 manuscript section placement pack for the M16 MPBO residual-label claims."
    )
    parser.add_argument("--stage33-summary", required=True, type=Path)
    parser.add_argument("--claims", required=True, type=Path)
    parser.add_argument("--prohibited-claims", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_stage34_mpbo_manuscript_section_pack")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    summary33 = load_json(args.stage33_summary)
    claim_rows = load_csv(args.claims)
    prohibited_rows = load_csv(args.prohibited_claims)
    section_rows = build_section_rows(claim_rows)
    guardrail_rows = build_guardrail_rows(prohibited_rows)
    summary = build_summary(args, summary33, claim_rows, prohibited_rows, section_rows, guardrail_rows)
    write_outputs(args.out_dir, summary, section_rows, guardrail_rows)
    print(
        json.dumps(
            {
                "section_rows": summary["section_rows"],
                "guardrail_rows": summary["guardrail_rows"],
                "stage34_section_pack_gate": summary["stage34_section_pack_gate"],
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


def build_section_rows(claim_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    rows = []
    for claim in claim_rows:
        claim_id = claim.get("claim_id", "")
        target_section, placement, paragraph_role = SECTION_MAP.get(
            claim_id,
            ("Appendix: M16 residual-label diagnostics", "supporting note", "Use only as offline supporting evidence."),
        )
        rows.append(
            {
                "claim_id": claim_id,
                "target_section": target_section,
                "placement": placement,
                "paragraph_role": paragraph_role,
                "safe_sentence": safe_sentence(claim),
                "evidence_anchor": claim.get("evidence", ""),
                "qualification": claim.get("required_qualification", ""),
            }
        )
    return rows


def safe_sentence(claim: dict[str, str]) -> str:
    claim_id = claim.get("claim_id", "")
    evidence = claim.get("evidence", "")
    if claim_id == "M16-C1":
        return "We define a reward-neutral future-window residual label as an offline probe for delayed mission-safety evidence."
    if claim_id == "M16-C2":
        return f"In existing offline logs, the residual label retains nontrivial support after filtering to immediate-reward-neutral rows ({evidence})."
    if claim_id == "M16-C3":
        return f"A small paired audit provides source-local direction-consistency evidence ({evidence}), concentrated in the Stage 10 cap10 source."
    if claim_id == "M16-C4":
        return f"We do not train a calibrated runtime head from this label because the calibration preflight remains below reliability requirements ({evidence})."
    if claim_id == "M16-C5":
        return "Accordingly, the M16 residual-label branch is used as method-boundary evidence and future-work motivation rather than as a performance result."
    return claim.get("claim_text", "")


def build_guardrail_rows(prohibited_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    rows = []
    for prohibited in prohibited_rows:
        rows.append(
            {
                "claim_id": prohibited.get("claim_id", ""),
                "target_section": guardrail_section(prohibited.get("claim_id", "")),
                "do_not_write": prohibited.get("prohibited_claim", ""),
                "safe_rewrite": prohibited.get("safe_alternative", ""),
                "reason": prohibited.get("reason", ""),
            }
        )
    return rows


def guardrail_section(claim_id: str) -> str:
    if claim_id in {"M16-P1", "M16-P4"}:
        return "Main Results"
    if claim_id in {"M16-P2"}:
        return "Method / Limitations"
    if claim_id in {"M16-P3"}:
        return "Experimental Protocol"
    if claim_id in {"M16-P5"}:
        return "Diagnostic Results"
    return "Whole manuscript"


def build_summary(
    args: argparse.Namespace,
    summary33: dict[str, Any],
    claim_rows: list[dict[str, str]],
    prohibited_rows: list[dict[str, str]],
    section_rows: list[dict[str, str]],
    guardrail_rows: list[dict[str, str]],
) -> dict[str, Any]:
    reasons = []
    if summary33.get("stage33_claim_pack_gate") != "pass_to_manuscript_claim_evidence_pack_only":
        reasons.append("stage33_claim_pack_gate_not_pass")
    if summary33.get("manuscript_use_gate") != "claim_evidence_pack_only":
        reasons.append("stage33_manuscript_gate_not_claim_pack")
    if summary33.get("runtime_integration_gate") != "hold":
        reasons.append("runtime_gate_not_hold")
    if summary33.get("training_gate") != "hold":
        reasons.append("training_gate_not_hold")
    if summary33.get("large_evaluation_gate") != "hold":
        reasons.append("large_evaluation_gate_not_hold")
    if len(claim_rows) != int_value(summary33.get("supported_claims")):
        reasons.append("supported_claim_count_mismatch")
    if len(prohibited_rows) != int_value(summary33.get("prohibited_claims")):
        reasons.append("prohibited_claim_count_mismatch")
    if any("Main Results" in row["target_section"] for row in section_rows):
        reasons.append("supported_claim_placed_in_main_results")

    gate = "pass_to_manuscript_section_planning_only" if not reasons else "hold_section_pack_inconsistent_inputs"
    return {
        "label": args.label,
        "stage33_summary": str(args.stage33_summary),
        "claims": str(args.claims),
        "prohibited_claims": str(args.prohibited_claims),
        "section_rows": len(section_rows),
        "guardrail_rows": len(guardrail_rows),
        "stage34_section_pack_gate": gate,
        "manuscript_use_gate": "section_planning_only" if not reasons else "hold",
        "gate_reasons": ";".join(reasons),
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "recommended_next_action": (
            "Use this pack to place M16 residual-label material in discussion, limitations, or appendix sections only; "
            "do not move it into main performance tables or baseline comparisons."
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
    section_rows: list[dict[str, str]],
    guardrail_rows: list[dict[str, str]],
) -> None:
    write_csv(out_dir / "m16_mpbo_stage34_section_pack.csv", SECTION_FIELDS, section_rows)
    write_csv(out_dir / "m16_mpbo_stage34_guardrails.csv", GUARDRAIL_FIELDS, guardrail_rows)
    (out_dir / "m16_mpbo_stage34_section_pack_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary, section_rows, guardrail_rows), encoding="utf-8")


def write_csv(path: Path, fieldnames: tuple[str, ...], rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(
    summary: dict[str, Any],
    section_rows: list[dict[str, str]],
    guardrail_rows: list[dict[str, str]],
) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- section_rows: {summary['section_rows']}",
        f"- guardrail_rows: {summary['guardrail_rows']}",
        f"- stage34_section_pack_gate: {summary['stage34_section_pack_gate']}",
        f"- manuscript_use_gate: {summary['manuscript_use_gate']}",
        f"- gate_reasons: {summary['gate_reasons'] or 'none'}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        f"- training_gate: {summary['training_gate']}",
        "",
        "## Section Placement",
        "",
        "| Claim | Target Section | Placement | Safe Sentence | Qualification |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in section_rows:
        lines.append(
            "| {claim_id} | {target_section} | {placement} | {safe_sentence} | {qualification} |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(["", "## Writing Guardrails", "", "| Claim | Target Section | Do Not Write | Safe Rewrite |", "| --- | --- | --- | --- |"])
    for row in guardrail_rows:
        lines.append(
            "| {claim_id} | {target_section} | {do_not_write} | {safe_rewrite} |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(["", "## Recommended Next Action", "", summary["recommended_next_action"], ""])
    return "\n".join(lines)


def escape_md(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


if __name__ == "__main__":
    raise SystemExit(main())
