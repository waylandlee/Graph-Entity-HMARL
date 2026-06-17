from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any


BUNDLE_FIELDS = (
    "bundle_id",
    "target_section_group",
    "items",
    "draft_instruction",
    "required_boundary_sentence",
    "blocked_from",
)

AUDIT_FIELDS = (
    "item_id",
    "source_id",
    "target_section",
    "insertion_type",
    "status",
    "reason",
)

FORBIDDEN_TARGETS = (
    "main results",
    "keep comparison",
    "official-style evaluation protocol",
    "official style evaluation protocol",
    "performance table",
    "leaderboard",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Stage 38 manuscript insertion bundle and placement audit for M16 appendix materials."
    )
    parser.add_argument("--stage37-summary", required=True, type=Path)
    parser.add_argument("--insertion-plan", required=True, type=Path)
    parser.add_argument("--table-drafts", required=True, type=Path)
    parser.add_argument("--figure-checklist", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_stage38_mpbo_manuscript_insertion_bundle")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    summary37 = load_json(args.stage37_summary)
    insertion_rows = load_csv(args.insertion_plan)
    table_rows = load_csv(args.table_drafts)
    figure_rows = load_csv(args.figure_checklist)
    audit_rows = build_audit_rows(insertion_rows)
    bundle_rows = build_bundle_rows(insertion_rows)
    summary = build_summary(args, summary37, insertion_rows, table_rows, figure_rows, audit_rows, bundle_rows)
    write_outputs(args.out_dir, summary, bundle_rows, audit_rows)
    print(
        json.dumps(
            {
                "bundle_rows": summary["bundle_rows"],
                "audit_rows": summary["audit_rows"],
                "placement_violations": summary["placement_violations"],
                "stage38_insertion_bundle_gate": summary["stage38_insertion_bundle_gate"],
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


def build_audit_rows(insertion_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    rows: list[dict[str, str]] = []
    for row in insertion_rows:
        target_section = row.get("target_section", "")
        blocked_from = row.get("blocked_from", "")
        lower_target = target_section.lower()
        if any(token in lower_target for token in FORBIDDEN_TARGETS):
            status = "violation"
            reason = "target_section_is_forbidden"
        elif not blocked_from:
            status = "hold"
            reason = "missing_blocked_from_boundary"
        else:
            status = "pass"
            reason = "placement_boundary_preserved"
        rows.append(
            {
                "item_id": row.get("item_id", ""),
                "source_id": row.get("source_id", ""),
                "target_section": target_section,
                "insertion_type": row.get("insertion_type", ""),
                "status": status,
                "reason": reason,
            }
        )
    return rows


def build_bundle_rows(insertion_rows: list[dict[str, str]]) -> list[dict[str, str]]:
    groups = {
        "Discussion": [],
        "Limitations": [],
        "Appendix": [],
    }
    for row in insertion_rows:
        target = row.get("target_section", "")
        if "Appendix" in target:
            groups["Appendix"].append(row.get("source_id", ""))
        elif "Limitation" in target:
            groups["Limitations"].append(row.get("source_id", ""))
        else:
            groups["Discussion"].append(row.get("source_id", ""))
    return [
        {
            "bundle_id": "B-DISC-M16",
            "target_section_group": "Discussion",
            "items": ";".join(groups["Discussion"]),
            "draft_instruction": "Use these items to motivate future mission-aware objective design after the main performance story is complete.",
            "required_boundary_sentence": "This material is offline method-boundary evidence, not a closed-loop performance result.",
            "blocked_from": "Main Results; KEEP comparison; official-style evaluation protocol",
        },
        {
            "bundle_id": "B-LIM-M16",
            "target_section_group": "Limitations",
            "items": ";".join(groups["Limitations"]),
            "draft_instruction": "Use these items to explain why calibration and runtime-head training remain blocked.",
            "required_boundary_sentence": "The calibration hold prevents treating the residual label as a deployable predictor.",
            "blocked_from": "Main Results; KEEP comparison; official-style evaluation protocol",
        },
        {
            "bundle_id": "B-APP-M16",
            "target_section_group": "Appendix",
            "items": ";".join(groups["Appendix"]),
            "draft_instruction": "Use these items as appendix diagnostics, guardrail tables, and an evidence-gate flow figure.",
            "required_boundary_sentence": "All values are offline/manuscript evidence and do not replace official-style evaluation.",
            "blocked_from": "Main Results performance table; KEEP comparison table; leaderboard result figure",
        },
    ]


def build_summary(
    args: argparse.Namespace,
    summary37: dict[str, Any],
    insertion_rows: list[dict[str, str]],
    table_rows: list[dict[str, str]],
    figure_rows: list[dict[str, str]],
    audit_rows: list[dict[str, str]],
    bundle_rows: list[dict[str, str]],
) -> dict[str, Any]:
    reasons = []
    if summary37.get("stage37_appendix_pack_gate") != "pass_to_appendix_material_integration_only":
        reasons.append("stage37_appendix_pack_gate_not_pass")
    if summary37.get("manuscript_use_gate") != "appendix_material_only":
        reasons.append("stage37_manuscript_gate_not_appendix_material")
    if summary37.get("runtime_integration_gate") != "hold":
        reasons.append("runtime_gate_not_hold")
    if summary37.get("training_gate") != "hold":
        reasons.append("training_gate_not_hold")
    if summary37.get("large_evaluation_gate") != "hold":
        reasons.append("large_evaluation_gate_not_hold")
    if len(insertion_rows) != int_value(summary37.get("insertion_plan_rows")):
        reasons.append("insertion_plan_count_mismatch")
    if len(table_rows) != int_value(summary37.get("table_draft_rows")):
        reasons.append("table_draft_count_mismatch")
    if len(figure_rows) != int_value(summary37.get("figure_checklist_rows")):
        reasons.append("figure_checklist_count_mismatch")
    placement_violations = sum(1 for row in audit_rows if row.get("status") != "pass")
    if placement_violations:
        reasons.append("placement_audit_not_clean")
    if len(bundle_rows) != 3:
        reasons.append("bundle_group_count_mismatch")

    gate = "pass_to_full_manuscript_claim_audit_only" if not reasons else "hold_insertion_bundle_inconsistent_inputs"
    return {
        "label": args.label,
        "stage37_summary": str(args.stage37_summary),
        "insertion_plan": str(args.insertion_plan),
        "table_drafts": str(args.table_drafts),
        "figure_checklist": str(args.figure_checklist),
        "insertion_rows": len(insertion_rows),
        "table_rows": len(table_rows),
        "figure_rows": len(figure_rows),
        "bundle_rows": len(bundle_rows),
        "audit_rows": len(audit_rows),
        "placement_violations": placement_violations,
        "stage38_insertion_bundle_gate": gate,
        "manuscript_use_gate": "full_manuscript_claim_audit_only" if not reasons else "hold",
        "gate_reasons": ";".join(reasons),
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "recommended_next_action": (
            "Use this bundle to prepare a full manuscript claim audit and section-level draft integration only; "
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
    bundle_rows: list[dict[str, str]],
    audit_rows: list[dict[str, str]],
) -> None:
    write_csv(out_dir / "m16_mpbo_stage38_section_bundles.csv", BUNDLE_FIELDS, bundle_rows)
    write_csv(out_dir / "m16_mpbo_stage38_placement_audit.csv", AUDIT_FIELDS, audit_rows)
    (out_dir / "m16_mpbo_stage38_insertion_bundle_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary, bundle_rows, audit_rows), encoding="utf-8")


def write_csv(path: Path, fieldnames: tuple[str, ...], rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(
    summary: dict[str, Any],
    bundle_rows: list[dict[str, str]],
    audit_rows: list[dict[str, str]],
) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- bundle_rows: {summary['bundle_rows']}",
        f"- audit_rows: {summary['audit_rows']}",
        f"- placement_violations: {summary['placement_violations']}",
        f"- stage38_insertion_bundle_gate: {summary['stage38_insertion_bundle_gate']}",
        f"- manuscript_use_gate: {summary['manuscript_use_gate']}",
        f"- gate_reasons: {summary['gate_reasons'] or 'none'}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        f"- training_gate: {summary['training_gate']}",
        f"- large_evaluation_gate: {summary['large_evaluation_gate']}",
        "",
        "## Section Bundles",
        "",
        "| Bundle | Section | Items | Required Boundary | Blocked From |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in bundle_rows:
        lines.append(
            "| {bundle_id} | {target_section_group} | {items} | {required_boundary_sentence} | {blocked_from} |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(["", "## Placement Audit", "", "| Item | Source | Target | Type | Status | Reason |", "| --- | --- | --- | --- | --- | --- |"])
    for row in audit_rows:
        lines.append(
            "| {item_id} | {source_id} | {target_section} | {insertion_type} | {status} | {reason} |".format(
                **{key: escape_md(str(value)) for key, value in row.items()}
            )
        )
    lines.extend(["", "## Recommended Next Action", "", summary["recommended_next_action"], ""])
    return "\n".join(lines)


def escape_md(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


if __name__ == "__main__":
    raise SystemExit(main())
