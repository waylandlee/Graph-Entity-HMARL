from scripts.analyze_m16_mpbo_stage35_paragraph_pack import (
    build_checklist_rows,
    build_paragraph_rows,
    build_summary,
    build_table_rows,
)


def _args(**overrides):
    base = {
        "label": "unit",
        "stage34_summary": "stage34.json",
        "section_pack": "sections.csv",
        "guardrails": "guardrails.csv",
    }
    base.update(overrides)
    return type("Args", (), base)()


def _summary34(**overrides):
    base = {
        "stage34_section_pack_gate": "pass_to_manuscript_section_planning_only",
        "manuscript_use_gate": "section_planning_only",
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "section_rows": 5,
        "guardrail_rows": 5,
    }
    base.update(overrides)
    return base


def _sections():
    return [
        {
            "claim_id": "M16-C1",
            "target_section": "Discussion or Appendix: Mission-aware objective boundary",
            "placement": "short method-boundary paragraph",
            "safe_sentence": "offline probe",
            "evidence_anchor": "Frozen label dataset: 1075 rows with 385/690 positive/negative labels.",
            "qualification": "offline only",
        },
        {
            "claim_id": "M16-C2",
            "target_section": "Appendix: M16 residual-label diagnostics",
            "placement": "diagnostic evidence table",
            "safe_sentence": "nontrivial support",
            "evidence_anchor": "reward contrast 0.0000; best pre-action F1+ 0.4759",
            "qualification": "offline logs only",
        },
        {
            "claim_id": "M16-C3",
            "target_section": "Appendix: M16 residual-label diagnostics",
            "placement": "counterfactual boundary paragraph",
            "safe_sentence": "source-local consistency",
            "evidence_anchor": "45 pooled residual flips with 40/5 positive/negative flips",
            "qualification": "source-local only",
        },
        {
            "claim_id": "M16-C4",
            "target_section": "Limitations",
            "placement": "negative calibration paragraph",
            "safe_sentence": "calibration hold",
            "evidence_anchor": "Stage 31 gate hold_calibration_not_reliable",
            "qualification": "no runtime head",
        },
        {
            "claim_id": "M16-C5",
            "target_section": "Discussion / Future Work",
            "placement": "future-work paragraph",
            "safe_sentence": "future work",
            "evidence_anchor": "runtime/training gates hold/hold",
            "qualification": "not a performance result",
        },
    ]


def _guardrails():
    return [
        {
            "claim_id": "M16-P1",
            "target_section": "Main Results",
            "do_not_write": "M16 residual labels improve closed-loop CAGE4 reward.",
            "safe_rewrite": "M16 residual labels provide offline objective-design evidence.",
        },
        {
            "claim_id": "M16-P2",
            "target_section": "Method / Limitations",
            "do_not_write": "The residual label can be used as a calibrated predictor.",
            "safe_rewrite": "The calibration preflight blocks runtime head training.",
        },
        {
            "claim_id": "M16-P3",
            "target_section": "Experimental Protocol",
            "do_not_write": "Stage 28-32 evidence replaces official-style 100 x 500 evaluation.",
            "safe_rewrite": "Use Stage 28-32 as offline evidence.",
        },
        {
            "claim_id": "M16-P4",
            "target_section": "Main Results",
            "do_not_write": "M16 residual labels outperform KEEP.",
            "safe_rewrite": "Compare KEEP only with approved closed-loop evaluation outputs.",
        },
        {
            "claim_id": "M16-P5",
            "target_section": "Diagnostic Results",
            "do_not_write": "Counterfactual consistency generalizes across all tested sources.",
            "safe_rewrite": "Report source-local counterfactual evidence.",
        },
    ]


def test_stage35_paragraphs_stay_out_of_main_results_and_keep_boundaries():
    rows = build_paragraph_rows(_sections())

    assert len(rows) == 5
    assert all(row["target_section"] != "Main Results" for row in rows)
    assert any(row["paragraph_id"] == "P-LIM-CAL-01" for row in rows)
    assert all("outperform" not in row["draft_text"] for row in rows)


def test_stage35_table_pack_records_required_metrics_without_performance_claims():
    tables = build_table_rows(_sections())

    assert len(tables) == 2
    assert "385/690" in tables[0]["must_include"]
    assert "45 pooled residual flips" in tables[0]["must_include"]
    assert "KEEP comparison" in tables[0]["must_exclude"]


def test_stage35_passes_only_to_paragraph_table_pack():
    paragraphs = build_paragraph_rows(_sections())
    tables = build_table_rows(_sections())
    checklist = build_checklist_rows(_guardrails())

    summary = build_summary(_args(), _summary34(), _sections(), _guardrails(), paragraphs, tables, [], checklist)

    assert summary["stage35_paragraph_pack_gate"] == "pass_to_manuscript_paragraph_table_pack_only"
    assert summary["manuscript_use_gate"] == "paragraph_table_pack_only"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"
    assert summary["large_evaluation_gate"] == "hold"


def test_stage35_holds_if_stage34_gate_not_passed():
    paragraphs = build_paragraph_rows(_sections())
    tables = build_table_rows(_sections())
    checklist = build_checklist_rows(_guardrails())

    summary = build_summary(
        _args(),
        _summary34(stage34_section_pack_gate="hold_section_pack_inconsistent_inputs"),
        _sections(),
        _guardrails(),
        paragraphs,
        tables,
        [],
        checklist,
    )

    assert summary["stage35_paragraph_pack_gate"] == "hold_paragraph_pack_inconsistent_inputs"
    assert "stage34_section_pack_gate_not_pass" in summary["gate_reasons"]
