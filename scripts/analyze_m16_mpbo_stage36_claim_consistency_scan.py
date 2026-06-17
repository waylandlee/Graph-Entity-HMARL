from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any


DOC_SCAN_FIELDS = (
    "document_path",
    "status",
    "blocker_violations",
    "major_violations",
    "guarded_references",
    "lines_scanned",
    "notes",
)

HIT_FIELDS = (
    "document_path",
    "line_number",
    "check_id",
    "severity",
    "risk_phrase",
    "status",
    "excerpt",
    "safe_rewrite",
)

GUARD_CONTEXT_MARKERS = (
    "risk phrase",
    "safe rewrite",
    "safe alternative",
    "do not write",
    "prohibited claim",
    "writing guardrail",
    "claim checklist",
    "must exclude",
    "forbidden",
    "guardrail",
    "blocker",
    "major",
    "禁止",
    "不能",
    "不进入",
    "不建议",
    "不得",
    "不可",
    "仍然禁止",
    "当前禁止写法",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage 36 manuscript claim-consistency scan for M16 residual-label writing materials."
    )
    parser.add_argument("--stage35-summary", required=True, type=Path)
    parser.add_argument("--claim-checklist", required=True, type=Path)
    parser.add_argument("--document", action="append", type=Path, required=True)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_stage36_mpbo_claim_consistency_scan")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    summary35 = load_json(args.stage35_summary)
    checklist_rows = load_csv(args.claim_checklist)
    doc_rows, hit_rows = scan_documents(args.document, checklist_rows)
    summary = build_summary(args, summary35, checklist_rows, doc_rows, hit_rows)
    write_outputs(args.out_dir, summary, doc_rows, hit_rows)
    print(
        json.dumps(
            {
                "documents_scanned": summary["documents_scanned"],
                "blocker_violations": summary["blocker_violations"],
                "major_violations": summary["major_violations"],
                "guarded_references": summary["guarded_references"],
                "stage36_claim_scan_gate": summary["stage36_claim_scan_gate"],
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


def scan_documents(
    document_paths: list[Path],
    checklist_rows: list[dict[str, str]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    doc_rows: list[dict[str, Any]] = []
    hit_rows: list[dict[str, Any]] = []
    for path in document_paths:
        if not path.exists():
            raise FileNotFoundError(path)
        doc_row, hits = scan_document_text(str(path), path.read_text(encoding="utf-8"), checklist_rows)
        doc_rows.append(doc_row)
        hit_rows.extend(hits)
    return doc_rows, hit_rows


def scan_document_text(
    document_path: str,
    text: str,
    checklist_rows: list[dict[str, str]],
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    hits: list[dict[str, Any]] = []
    lines = text.splitlines()
    for line_number, line in enumerate(lines, start=1):
        for check in checklist_rows:
            risk_phrase = check.get("risk_phrase", "")
            if not risk_phrase or risk_phrase not in line:
                continue
            status = classify_hit(line, check)
            hits.append(
                {
                    "document_path": document_path,
                    "line_number": line_number,
                    "check_id": check.get("check_id", ""),
                    "severity": check.get("severity", ""),
                    "risk_phrase": risk_phrase,
                    "status": status,
                    "excerpt": compact_excerpt(line),
                    "safe_rewrite": check.get("safe_rewrite", ""),
                }
            )
    blocker = count_hits(hits, "blocker", "violation")
    major = count_hits(hits, "major", "violation")
    guarded = sum(1 for hit in hits if hit["status"] == "guarded_reference")
    status = "pass_no_unqualified_risky_claims" if blocker == 0 and major == 0 else "hold_claim_revision_required"
    notes = "no unqualified M16 risky claims found" if status.startswith("pass") else "revise unqualified risky claims before draft integration"
    return (
        {
            "document_path": document_path,
            "status": status,
            "blocker_violations": blocker,
            "major_violations": major,
            "guarded_references": guarded,
            "lines_scanned": len(lines),
            "notes": notes,
        },
        hits,
    )


def classify_hit(line: str, check: dict[str, str]) -> str:
    lowered = line.lower()
    check_id = check.get("check_id", "")
    if check_id and check_id in line:
        return "guarded_reference"
    if any(marker in lowered for marker in GUARD_CONTEXT_MARKERS):
        return "guarded_reference"
    if re.search(r"\bM16-P[1-5]\b", line):
        return "guarded_reference"
    return "violation"


def count_hits(hits: list[dict[str, Any]], severity: str, status: str) -> int:
    return sum(1 for hit in hits if hit.get("severity") == severity and hit.get("status") == status)


def compact_excerpt(line: str, limit: int = 220) -> str:
    excerpt = " ".join(line.strip().split())
    if len(excerpt) <= limit:
        return excerpt
    return excerpt[: limit - 3] + "..."


def build_summary(
    args: argparse.Namespace,
    summary35: dict[str, Any],
    checklist_rows: list[dict[str, str]],
    doc_rows: list[dict[str, Any]],
    hit_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    reasons = []
    if summary35.get("stage35_paragraph_pack_gate") != "pass_to_manuscript_paragraph_table_pack_only":
        reasons.append("stage35_paragraph_pack_gate_not_pass")
    if summary35.get("manuscript_use_gate") != "paragraph_table_pack_only":
        reasons.append("stage35_manuscript_gate_not_paragraph_table")
    if summary35.get("runtime_integration_gate") != "hold":
        reasons.append("runtime_gate_not_hold")
    if summary35.get("training_gate") != "hold":
        reasons.append("training_gate_not_hold")
    if summary35.get("large_evaluation_gate") != "hold":
        reasons.append("large_evaluation_gate_not_hold")
    if len(checklist_rows) != int_value(summary35.get("checklist_rows")):
        reasons.append("checklist_row_count_mismatch")
    if not doc_rows:
        reasons.append("no_documents_scanned")

    blocker = sum(int(row["blocker_violations"]) for row in doc_rows)
    major = sum(int(row["major_violations"]) for row in doc_rows)
    guarded = sum(int(row["guarded_references"]) for row in doc_rows)
    if blocker:
        reasons.append("blocker_claim_violations_found")
    if major:
        reasons.append("major_claim_violations_found")

    gate = "pass_to_manuscript_draft_integration_only" if not reasons else "hold_claim_consistency_revision_required"
    return {
        "label": args.label,
        "stage35_summary": str(args.stage35_summary),
        "claim_checklist": str(args.claim_checklist),
        "documents": [str(path) for path in args.document],
        "documents_scanned": len(doc_rows),
        "phrase_hits": len(hit_rows),
        "blocker_violations": blocker,
        "major_violations": major,
        "guarded_references": guarded,
        "stage36_claim_scan_gate": gate,
        "manuscript_use_gate": "draft_integration_only" if not reasons else "hold",
        "gate_reasons": ";".join(reasons),
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "recommended_next_action": (
            "If the scan passes, use the Stage 35 pack for manuscript draft integration and appendix table preparation only; "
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
    doc_rows: list[dict[str, Any]],
    hit_rows: list[dict[str, Any]],
) -> None:
    write_csv(out_dir / "m16_mpbo_stage36_document_scan.csv", DOC_SCAN_FIELDS, doc_rows)
    write_csv(out_dir / "m16_mpbo_stage36_phrase_hits.csv", HIT_FIELDS, hit_rows)
    (out_dir / "m16_mpbo_stage36_claim_scan_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary, doc_rows, hit_rows), encoding="utf-8")


def write_csv(path: Path, fieldnames: tuple[str, ...], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(
    summary: dict[str, Any],
    doc_rows: list[dict[str, Any]],
    hit_rows: list[dict[str, Any]],
) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- documents_scanned: {summary['documents_scanned']}",
        f"- phrase_hits: {summary['phrase_hits']}",
        f"- blocker_violations: {summary['blocker_violations']}",
        f"- major_violations: {summary['major_violations']}",
        f"- guarded_references: {summary['guarded_references']}",
        f"- stage36_claim_scan_gate: {summary['stage36_claim_scan_gate']}",
        f"- manuscript_use_gate: {summary['manuscript_use_gate']}",
        f"- gate_reasons: {summary['gate_reasons'] or 'none'}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        f"- training_gate: {summary['training_gate']}",
        f"- large_evaluation_gate: {summary['large_evaluation_gate']}",
        "",
        "## Document Scan",
        "",
        "| Document | Status | Blocker | Major | Guarded | Lines |",
        "| --- | --- | ---: | ---: | ---: | ---: |",
    ]
    for row in doc_rows:
        lines.append(
            "| {document_path} | {status} | {blocker_violations} | {major_violations} | {guarded_references} | {lines_scanned} |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(["", "## Phrase Hits", "", "| Document | Line | Check | Severity | Status | Excerpt |", "| --- | ---: | --- | --- | --- | --- |"])
    for row in hit_rows:
        lines.append(
            "| {document_path} | {line_number} | {check_id} | `{severity}` | {status} | {excerpt} |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(["", "## Recommended Next Action", "", summary["recommended_next_action"], ""])
    return "\n".join(lines)


def escape_md(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


if __name__ == "__main__":
    raise SystemExit(main())
