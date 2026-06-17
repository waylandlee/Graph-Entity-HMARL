from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from pathlib import Path
from typing import Any


DOC_FIELDS = (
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
    "heading",
    "risk_category",
    "severity",
    "status",
    "matched_terms",
    "excerpt",
)

SUBJECT_PATTERNS = (
    re.compile(r"\bM16\b", re.IGNORECASE),
    re.compile(r"residual[- ]label", re.IGNORECASE),
    re.compile(r"reward_neutral_future5_safe_residual", re.IGNORECASE),
)

RISK_CATEGORIES = {
    "main_results": (
        "Main Results",
        "main performance",
        "performance table",
        "primary result",
        "主性能",
        "主结果",
    ),
    "keep_or_leaderboard": (
        "KEEP",
        "leaderboard",
        "baseline comparison",
        "external baseline comparison",
        "排行榜",
        "基线对比",
    ),
    "official_style_eval": (
        "official-style",
        "official style",
        "100 x 500",
        "100 × 500",
        "2/5/100 x 500",
        "evaluation result",
        "protocol result",
    ),
    "runtime_or_training": (
        "runtime integration",
        "runtime head",
        "trigger-head",
        "auxiliary-head",
        "PPO",
        "MAPPO",
        "closed-loop",
        "trained objective",
        "policy improvement",
        "training",
    ),
    "overclaim": (
        "outperform",
        "improve",
        "reward gain",
        "calibrated predictor",
        "generalizes",
        "泛化",
        "提升",
        "优于",
    ),
}

MAJOR_CATEGORIES = {"runtime_or_training"}

GUARD_LINE_MARKERS = (
    "not ",
    " no ",
    "do not",
    "cannot",
    "must exclude",
    "must include",
    "blocked from",
    "blocked",
    "hold",
    "guardrail",
    "boundary",
    "prohibited",
    "safe rewrite",
    "do not write",
    "forbidden",
    "rather than",
    "not as",
    "not a",
    "does not",
    "only",
    "禁止",
    "不能",
    "不可",
    "不得",
    "没有",
    "未",
    "不进入",
    "不用于",
    "不替代",
    "不放行",
    "不建议",
    "不是",
    "只",
    "仅",
    "排除",
    "边界",
    "限制",
    "仍然",
)

GUARD_HEADING_MARKERS = (
    "guardrail",
    "claim checklist",
    "prohibited",
    "do not",
    "must exclude",
    "blocked",
    "placement audit",
    "section bundles",
    "recommended next action",
    "insertion plan",
    "使用方式",
    "不能",
    "不建议",
    "边界",
    "限制",
    "下一步",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage 39 full-manuscript claim and placement audit for M16 residual-label materials."
    )
    parser.add_argument("--stage38-summary", required=True, type=Path)
    parser.add_argument("--section-bundles", required=True, type=Path)
    parser.add_argument("--placement-audit", required=True, type=Path)
    parser.add_argument("--document", action="append", nargs="+", type=Path, default=[])
    parser.add_argument("--document-glob", action="append", default=[])
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_stage39_mpbo_full_manuscript_claim_audit")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    summary38 = load_json(args.stage38_summary)
    bundle_rows = load_csv(args.section_bundles)
    audit_rows = load_csv(args.placement_audit)
    document_paths = resolve_document_paths(args.document, args.document_glob)
    doc_rows, hit_rows = scan_documents(document_paths)
    summary = build_summary(args, summary38, bundle_rows, audit_rows, document_paths, doc_rows, hit_rows)
    write_outputs(args.out_dir, summary, doc_rows, hit_rows)
    print(
        json.dumps(
            {
                "documents_scanned": summary["documents_scanned"],
                "risky_hits": summary["risky_hits"],
                "blocker_violations": summary["blocker_violations"],
                "major_violations": summary["major_violations"],
                "guarded_references": summary["guarded_references"],
                "stage39_claim_audit_gate": summary["stage39_claim_audit_gate"],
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


def resolve_document_paths(nested_documents: list[list[Path]], globs: list[str]) -> list[Path]:
    paths: list[Path] = []
    for group in nested_documents:
        paths.extend(group)
    for pattern in globs:
        paths.extend(Path().glob(pattern))
    unique: dict[str, Path] = {}
    for path in paths:
        if not path.exists():
            raise FileNotFoundError(path)
        unique[str(path)] = path
    return [unique[key] for key in sorted(unique)]


def scan_documents(document_paths: list[Path]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    doc_rows: list[dict[str, Any]] = []
    hit_rows: list[dict[str, Any]] = []
    for path in document_paths:
        doc_row, hits = scan_document_text(str(path), path.read_text(encoding="utf-8"))
        doc_rows.append(doc_row)
        hit_rows.extend(hits)
    return doc_rows, hit_rows


def scan_document_text(document_path: str, text: str) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    hits: list[dict[str, Any]] = []
    heading = ""
    lines = text.splitlines()
    for line_number, line in enumerate(lines, start=1):
        stripped = line.strip()
        if stripped.startswith("#"):
            heading = stripped.lstrip("#").strip()
        context = "\n".join(lines[max(0, line_number - 12) : line_number - 1])
        hit = classify_line(line, heading, context)
        if hit is None:
            continue
        hits.append(
            {
                "document_path": document_path,
                "line_number": line_number,
                "heading": heading,
                "risk_category": hit["risk_category"],
                "severity": hit["severity"],
                "status": hit["status"],
                "matched_terms": ";".join(hit["matched_terms"]),
                "excerpt": compact_excerpt(line),
            }
        )

    blocker = count_hits(hits, "blocker", "violation")
    major = count_hits(hits, "major", "violation")
    guarded = sum(1 for hit in hits if hit["status"] == "guarded_reference")
    status = "pass_no_unqualified_m16_claims" if blocker == 0 and major == 0 else "hold_claim_revision_required"
    notes = "no unqualified M16 residual-label placement or performance claims found" if status.startswith("pass") else "revise unqualified M16 claims before draft integration"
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


def classify_line(line: str, heading: str = "", context: str = "") -> dict[str, Any] | None:
    if not has_subject(line):
        return None
    categories = matched_risk_categories(line)
    if not categories:
        return None
    severity = "major" if all(category in MAJOR_CATEGORIES for category in categories) else "blocker"
    status = "guarded_reference" if is_guarded(line, heading, context) else "violation"
    return {
        "risk_category": ";".join(categories),
        "severity": severity,
        "status": status,
        "matched_terms": categories,
    }


def has_subject(line: str) -> bool:
    return any(pattern.search(line) for pattern in SUBJECT_PATTERNS)


def matched_risk_categories(line: str) -> list[str]:
    categories: list[str] = []
    for category, terms in RISK_CATEGORIES.items():
        if any(term_matches(line, term) for term in terms):
            categories.append(category)
    return categories


def term_matches(line: str, term: str) -> bool:
    lowered = line.lower()
    term_lower = term.lower()
    if re.fullmatch(r"[A-Za-z0-9_]+", term):
        return re.search(rf"(?<![A-Za-z0-9_]){re.escape(term_lower)}(?![A-Za-z0-9_])", lowered) is not None
    return term_lower in lowered


def is_guarded(line: str, heading: str, context: str = "") -> bool:
    normalized_line = f" {line.lower()} "
    normalized_heading = heading.lower()
    normalized_context = f" {context.lower()} "
    if any(marker in normalized_line for marker in GUARD_LINE_MARKERS):
        return True
    if any(marker in normalized_heading for marker in GUARD_HEADING_MARKERS):
        return True
    if any(marker in normalized_context for marker in GUARD_LINE_MARKERS):
        return True
    if any(marker in normalized_context for marker in GUARD_HEADING_MARKERS):
        return True
    if re.search(r"\bM16-P[1-5]\b", line):
        return True
    return False


def count_hits(hits: list[dict[str, Any]], severity: str, status: str) -> int:
    return sum(1 for hit in hits if hit.get("severity") == severity and hit.get("status") == status)


def compact_excerpt(line: str, limit: int = 220) -> str:
    excerpt = " ".join(line.strip().split())
    if len(excerpt) <= limit:
        return excerpt
    return excerpt[: limit - 3] + "..."


def build_summary(
    args: argparse.Namespace,
    summary38: dict[str, Any],
    bundle_rows: list[dict[str, str]],
    audit_rows: list[dict[str, str]],
    document_paths: list[Path],
    doc_rows: list[dict[str, Any]],
    hit_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    reasons: list[str] = []
    if summary38.get("stage38_insertion_bundle_gate") != "pass_to_full_manuscript_claim_audit_only":
        reasons.append("stage38_insertion_bundle_gate_not_pass")
    if summary38.get("manuscript_use_gate") != "full_manuscript_claim_audit_only":
        reasons.append("stage38_manuscript_gate_not_full_claim_audit")
    if summary38.get("runtime_integration_gate") != "hold":
        reasons.append("runtime_gate_not_hold")
    if summary38.get("training_gate") != "hold":
        reasons.append("training_gate_not_hold")
    if summary38.get("large_evaluation_gate") != "hold":
        reasons.append("large_evaluation_gate_not_hold")
    if len(bundle_rows) != int_value(summary38.get("bundle_rows")):
        reasons.append("bundle_row_count_mismatch")
    if len(audit_rows) != int_value(summary38.get("audit_rows")):
        reasons.append("placement_audit_row_count_mismatch")
    placement_violations = sum(1 for row in audit_rows if row.get("status") != "pass")
    if placement_violations:
        reasons.append("stage38_placement_audit_not_clean")
    if not document_paths:
        reasons.append("no_documents_scanned")

    blocker = sum(int(row["blocker_violations"]) for row in doc_rows)
    major = sum(int(row["major_violations"]) for row in doc_rows)
    guarded = sum(int(row["guarded_references"]) for row in doc_rows)
    if blocker:
        reasons.append("blocker_claim_violations_found")
    if major:
        reasons.append("major_claim_violations_found")

    gate = "pass_to_section_level_draft_integration_check_only" if not reasons else "hold_manuscript_claim_revision_required"
    return {
        "label": args.label,
        "stage38_summary": str(args.stage38_summary),
        "section_bundles": str(args.section_bundles),
        "placement_audit": str(args.placement_audit),
        "documents": [str(path) for path in document_paths],
        "documents_scanned": len(document_paths),
        "bundle_rows": len(bundle_rows),
        "placement_audit_rows": len(audit_rows),
        "stage38_placement_violations": placement_violations,
        "risky_hits": len(hit_rows),
        "blocker_violations": blocker,
        "major_violations": major,
        "guarded_references": guarded,
        "stage39_claim_audit_gate": gate,
        "manuscript_use_gate": "section_level_draft_integration_check_only" if not reasons else "hold",
        "gate_reasons": ";".join(reasons),
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "recommended_next_action": (
            "Use the audited M16 residual-label material only for section-level draft integration in Discussion, "
            "Limitations, or Appendix; do not use it as runtime, training, KEEP-comparison, main-results, "
            "or official-style evaluation evidence."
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
    write_csv(out_dir / "m16_mpbo_stage39_document_claim_audit.csv", DOC_FIELDS, doc_rows)
    write_csv(out_dir / "m16_mpbo_stage39_risky_placement_hits.csv", HIT_FIELDS, hit_rows)
    (out_dir / "m16_mpbo_stage39_claim_audit_summary.json").write_text(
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
        f"- bundle_rows: {summary['bundle_rows']}",
        f"- placement_audit_rows: {summary['placement_audit_rows']}",
        f"- stage38_placement_violations: {summary['stage38_placement_violations']}",
        f"- risky_hits: {summary['risky_hits']}",
        f"- blocker_violations: {summary['blocker_violations']}",
        f"- major_violations: {summary['major_violations']}",
        f"- guarded_references: {summary['guarded_references']}",
        f"- stage39_claim_audit_gate: {summary['stage39_claim_audit_gate']}",
        f"- manuscript_use_gate: {summary['manuscript_use_gate']}",
        f"- gate_reasons: {summary['gate_reasons'] or 'none'}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        f"- training_gate: {summary['training_gate']}",
        f"- large_evaluation_gate: {summary['large_evaluation_gate']}",
        "",
        "## Document Claim Audit",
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
    lines.extend(
        [
            "",
            "## Risky Placement Hits",
            "",
            "| Document | Line | Heading | Category | Severity | Status | Excerpt |",
            "| --- | ---: | --- | --- | --- | --- | --- |",
        ]
    )
    for row in hit_rows:
        lines.append(
            "| {document_path} | {line_number} | {heading} | {risk_category} | `{severity}` | {status} | {excerpt} |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(["", "## Recommended Next Action", "", summary["recommended_next_action"], ""])
    return "\n".join(lines)


def escape_md(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


if __name__ == "__main__":
    raise SystemExit(main())
