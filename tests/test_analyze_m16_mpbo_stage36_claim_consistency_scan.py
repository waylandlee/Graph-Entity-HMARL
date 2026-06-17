from scripts.analyze_m16_mpbo_stage36_claim_consistency_scan import (
    build_summary,
    scan_document_text,
)


def _args(**overrides):
    base = {
        "label": "unit",
        "stage35_summary": "stage35.json",
        "claim_checklist": "checklist.csv",
        "document": ["draft.md"],
    }
    base.update(overrides)
    return type("Args", (), base)()


def _summary35(**overrides):
    base = {
        "stage35_paragraph_pack_gate": "pass_to_manuscript_paragraph_table_pack_only",
        "manuscript_use_gate": "paragraph_table_pack_only",
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "checklist_rows": 2,
    }
    base.update(overrides)
    return base


def _checklist():
    return [
        {
            "check_id": "M16-P1",
            "target_section": "Main Results",
            "risk_phrase": "M16 residual labels improve closed-loop CAGE4 reward.",
            "safe_rewrite": "M16 residual labels provide offline objective-design evidence.",
            "severity": "blocker",
        },
        {
            "check_id": "M16-P2",
            "target_section": "Method / Limitations",
            "risk_phrase": "The residual label can be used as a calibrated predictor.",
            "safe_rewrite": "The calibration preflight blocks runtime head training.",
            "severity": "major",
        },
    ]


def test_stage36_treats_checklist_rows_as_guarded_references():
    text = "| M16-P1 | Main Results | M16 residual labels improve closed-loop CAGE4 reward. | blocker |"
    doc_row, hits = scan_document_text("checklist.md", text, _checklist())

    assert doc_row["blocker_violations"] == 0
    assert doc_row["guarded_references"] == 1
    assert hits[0]["status"] == "guarded_reference"


def test_stage36_flags_unqualified_blocker_claim():
    text = "Our main results show M16 residual labels improve closed-loop CAGE4 reward."
    doc_row, hits = scan_document_text("draft.md", text, _checklist())

    assert doc_row["status"] == "hold_claim_revision_required"
    assert doc_row["blocker_violations"] == 1
    assert hits[0]["status"] == "violation"


def test_stage36_passes_only_to_draft_integration_when_clean():
    text = "The residual branch is offline boundary evidence for future work."
    doc_row, hits = scan_document_text("draft.md", text, _checklist())

    summary = build_summary(_args(), _summary35(), _checklist(), [doc_row], hits)

    assert summary["stage36_claim_scan_gate"] == "pass_to_manuscript_draft_integration_only"
    assert summary["manuscript_use_gate"] == "draft_integration_only"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"
    assert summary["large_evaluation_gate"] == "hold"


def test_stage36_holds_if_stage35_gate_not_passed():
    text = "The residual branch is offline boundary evidence for future work."
    doc_row, hits = scan_document_text("draft.md", text, _checklist())

    summary = build_summary(
        _args(),
        _summary35(stage35_paragraph_pack_gate="hold_paragraph_pack_inconsistent_inputs"),
        _checklist(),
        [doc_row],
        hits,
    )

    assert summary["stage36_claim_scan_gate"] == "hold_claim_consistency_revision_required"
    assert "stage35_paragraph_pack_gate_not_pass" in summary["gate_reasons"]
