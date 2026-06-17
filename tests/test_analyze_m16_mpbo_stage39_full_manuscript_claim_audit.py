from scripts.analyze_m16_mpbo_stage39_full_manuscript_claim_audit import (
    build_summary,
    classify_line,
    scan_document_text,
)


def _args():
    return type(
        "Args",
        (),
        {
            "label": "unit",
            "stage38_summary": "stage38.json",
            "section_bundles": "bundles.csv",
            "placement_audit": "audit.csv",
        },
    )()


def _summary38(**overrides):
    base = {
        "stage38_insertion_bundle_gate": "pass_to_full_manuscript_claim_audit_only",
        "manuscript_use_gate": "full_manuscript_claim_audit_only",
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "bundle_rows": 3,
        "audit_rows": 2,
    }
    base.update(overrides)
    return base


def _bundles():
    return [
        {"bundle_id": "B-DISC-M16"},
        {"bundle_id": "B-LIM-M16"},
        {"bundle_id": "B-APP-M16"},
    ]


def _audit_rows():
    return [
        {"item_id": "INS-P-DISC-OBJ-01", "status": "pass"},
        {"item_id": "INS-T-APP-M16-01", "status": "pass"},
    ]


def test_stage39_flags_unqualified_keep_or_main_results_claim():
    hit = classify_line("M16 residual labels outperform KEEP in Main Results.", "")

    assert hit is not None
    assert hit["severity"] == "blocker"
    assert hit["status"] == "violation"


def test_stage39_treats_guardrail_context_as_guarded_reference():
    hit = classify_line(
        "| M16-P4 | M16 residual labels outperform KEEP or any leaderboard baseline. | Compare only with approved outputs. |",
        "Claim Checklist",
    )

    assert hit is not None
    assert hit["status"] == "guarded_reference"


def test_stage39_ignores_keep_lines_without_m16_subject():
    hit = classify_line("KEEP reproduced 100 x 500 mean score is reported elsewhere.", "")

    assert hit is None


def test_stage39_does_not_match_training_inside_filtering():
    hit = classify_line(
        "| M16-C2 | Appendix | In existing offline logs, the residual label retains support after filtering rows. |",
        "Section Placement",
    )

    assert hit is None


def test_stage39_table_blocked_from_header_guards_following_rows():
    text = "\n".join(
        [
            "## Insertion Plan",
            "| Source | Target Section | Type | Blocked From |",
            "| --- | --- | --- | --- |",
            "| P-APP-SUP-01 | Appendix: M16 residual-label diagnostics | paragraph | Main Results; KEEP comparison; official-style evaluation protocol |",
        ]
    )

    doc_row, hits = scan_document_text("draft.md", text)

    assert len(hits) == 1
    assert doc_row["blocker_violations"] == 0
    assert doc_row["guarded_references"] == 1


def test_stage39_document_scan_counts_only_unqualified_violations():
    text = "\n".join(
        [
            "# Draft",
            "M16 residual labels improve closed-loop CAGE4 reward.",
            "## Writing Guardrails",
            "M16 residual labels improve closed-loop CAGE4 reward.",
        ]
    )

    doc_row, hits = scan_document_text("draft.md", text)

    assert len(hits) == 2
    assert doc_row["blocker_violations"] == 1
    assert doc_row["guarded_references"] == 1
    assert doc_row["status"] == "hold_claim_revision_required"


def test_stage39_summary_passes_to_section_level_only():
    doc_rows = [
        {
            "document_path": "doc.md",
            "status": "pass_no_unqualified_m16_claims",
            "blocker_violations": 0,
            "major_violations": 0,
            "guarded_references": 1,
            "lines_scanned": 3,
            "notes": "ok",
        }
    ]
    hit_rows = [{"status": "guarded_reference", "severity": "blocker"}]

    summary = build_summary(_args(), _summary38(), _bundles(), _audit_rows(), ["doc.md"], doc_rows, hit_rows)

    assert summary["stage39_claim_audit_gate"] == "pass_to_section_level_draft_integration_check_only"
    assert summary["manuscript_use_gate"] == "section_level_draft_integration_check_only"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"
    assert summary["large_evaluation_gate"] == "hold"


def test_stage39_holds_if_stage38_gate_not_passed():
    summary = build_summary(
        _args(),
        _summary38(stage38_insertion_bundle_gate="hold_insertion_bundle_inconsistent_inputs"),
        _bundles(),
        _audit_rows(),
        ["doc.md"],
        [],
        [],
    )

    assert summary["stage39_claim_audit_gate"] == "hold_manuscript_claim_revision_required"
    assert "stage38_insertion_bundle_gate_not_pass" in summary["gate_reasons"]
