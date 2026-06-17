from scripts.analyze_m16_mpbo_stage37_appendix_material_pack import (
    build_figure_checklist,
    build_insertion_plan,
    build_summary,
    build_table_drafts,
)


def _args(**overrides):
    base = {
        "label": "unit",
        "stage36_summary": "stage36.json",
        "paragraphs": "paragraphs.csv",
        "tables": "tables.csv",
        "figures": "figures.csv",
    }
    base.update(overrides)
    return type("Args", (), base)()


def _summary36(**overrides):
    base = {
        "stage36_claim_scan_gate": "pass_to_manuscript_draft_integration_only",
        "manuscript_use_gate": "draft_integration_only",
        "blocker_violations": 0,
        "major_violations": 0,
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
    }
    base.update(overrides)
    return base


def _paragraphs():
    return [
        {"paragraph_id": "P-DISC-OBJ-01", "target_section": "Discussion", "paragraph_type": "method-boundary"},
        {"paragraph_id": "P-LIM-CAL-01", "target_section": "Limitations", "paragraph_type": "negative calibration"},
    ]


def _tables():
    return [
        {
            "table_id": "T-APP-M16-01",
            "target_section": "Appendix",
            "caption": "Offline residual-label diagnostics.",
            "must_exclude": "closed-loop reward gain; KEEP comparison",
        },
        {
            "table_id": "T-LIM-M16-02",
            "target_section": "Limitations",
            "caption": "Writing guardrails.",
            "must_exclude": "Main Results",
        },
    ]


def _figures():
    return [
        {
            "figure_id": "F-DISC-M16-01",
            "target_section": "Discussion",
            "figure_type": "evidence-gate flow diagram",
            "caption": "Evidence flow.",
            "boundary_note": "terminal node manuscript evidence only",
        }
    ]


def test_stage37_builds_appendix_table_drafts_with_required_metrics():
    drafts = build_table_drafts(_tables())

    assert len(drafts) == 2
    assert "Stage 28" in drafts[0]["draft_markdown"]
    assert "385/690" in drafts[0]["draft_markdown"]
    assert "KEEP comparison" in drafts[0]["boundary_note"]


def test_stage37_figure_checklist_blocks_performance_implications():
    checklist = build_figure_checklist(_figures())

    assert len(checklist) == 1
    assert "runtime auxiliary head" in checklist[0]["must_not_show"]
    assert "Stage 31 calibration hold" in checklist[0]["required_nodes"]


def test_stage37_passes_only_to_appendix_material_integration():
    table_drafts = build_table_drafts(_tables())
    figure_checklist = build_figure_checklist(_figures())
    insertion_plan = build_insertion_plan(_paragraphs(), _tables(), _figures())

    summary = build_summary(_args(), _summary36(), _paragraphs(), _tables(), _figures(), table_drafts, figure_checklist, insertion_plan)

    assert summary["stage37_appendix_pack_gate"] == "pass_to_appendix_material_integration_only"
    assert summary["manuscript_use_gate"] == "appendix_material_only"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"
    assert summary["large_evaluation_gate"] == "hold"


def test_stage37_holds_if_stage36_found_blocker_violation():
    table_drafts = build_table_drafts(_tables())
    figure_checklist = build_figure_checklist(_figures())
    insertion_plan = build_insertion_plan(_paragraphs(), _tables(), _figures())

    summary = build_summary(
        _args(),
        _summary36(blocker_violations=1),
        _paragraphs(),
        _tables(),
        _figures(),
        table_drafts,
        figure_checklist,
        insertion_plan,
    )

    assert summary["stage37_appendix_pack_gate"] == "hold_appendix_material_pack_inconsistent_inputs"
    assert "stage36_blocker_violations_present" in summary["gate_reasons"]
