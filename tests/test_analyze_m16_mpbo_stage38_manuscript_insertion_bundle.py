from scripts.analyze_m16_mpbo_stage38_manuscript_insertion_bundle import (
    build_audit_rows,
    build_bundle_rows,
    build_summary,
)


def _args(**overrides):
    base = {
        "label": "unit",
        "stage37_summary": "stage37.json",
        "insertion_plan": "insertions.csv",
        "table_drafts": "tables.csv",
        "figure_checklist": "figures.csv",
    }
    base.update(overrides)
    return type("Args", (), base)()


def _summary37(**overrides):
    base = {
        "stage37_appendix_pack_gate": "pass_to_appendix_material_integration_only",
        "manuscript_use_gate": "appendix_material_only",
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "insertion_plan_rows": 3,
        "table_draft_rows": 1,
        "figure_checklist_rows": 1,
    }
    base.update(overrides)
    return base


def _insertions():
    return [
        {
            "item_id": "INS-P-DISC-OBJ-01",
            "source_id": "P-DISC-OBJ-01",
            "target_section": "Discussion",
            "insertion_type": "paragraph",
            "blocked_from": "Main Results; KEEP comparison",
        },
        {
            "item_id": "INS-T-APP-M16-01",
            "source_id": "T-APP-M16-01",
            "target_section": "Appendix: M16 residual-label diagnostics",
            "insertion_type": "table",
            "blocked_from": "Main Results performance table; KEEP comparison table",
        },
        {
            "item_id": "INS-F-DISC-M16-01",
            "source_id": "F-DISC-M16-01",
            "target_section": "Discussion or Appendix",
            "insertion_type": "figure",
            "blocked_from": "leaderboard result figure",
        },
    ]


def _tables():
    return [{"table_id": "T-APP-M16-01"}]


def _figures():
    return [{"figure_id": "F-DISC-M16-01"}]


def test_stage38_audit_passes_allowed_sections():
    rows = build_audit_rows(_insertions())

    assert len(rows) == 3
    assert all(row["status"] == "pass" for row in rows)


def test_stage38_audit_flags_forbidden_target_section():
    rows = build_audit_rows(
        [
            {
                "item_id": "INS-BAD",
                "source_id": "P",
                "target_section": "Main Results",
                "insertion_type": "paragraph",
                "blocked_from": "Appendix",
            }
        ]
    )

    assert rows[0]["status"] == "violation"
    assert rows[0]["reason"] == "target_section_is_forbidden"


def test_stage38_builds_three_section_bundles():
    bundles = build_bundle_rows(_insertions())

    assert len(bundles) == 3
    assert {row["target_section_group"] for row in bundles} == {"Discussion", "Limitations", "Appendix"}
    assert "T-APP-M16-01" in bundles[2]["items"]


def test_stage38_passes_only_to_full_manuscript_claim_audit():
    audit_rows = build_audit_rows(_insertions())
    bundles = build_bundle_rows(_insertions())

    summary = build_summary(_args(), _summary37(), _insertions(), _tables(), _figures(), audit_rows, bundles)

    assert summary["stage38_insertion_bundle_gate"] == "pass_to_full_manuscript_claim_audit_only"
    assert summary["manuscript_use_gate"] == "full_manuscript_claim_audit_only"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"
    assert summary["large_evaluation_gate"] == "hold"


def test_stage38_holds_if_stage37_gate_not_passed():
    audit_rows = build_audit_rows(_insertions())
    bundles = build_bundle_rows(_insertions())

    summary = build_summary(
        _args(),
        _summary37(stage37_appendix_pack_gate="hold_appendix_material_pack_inconsistent_inputs"),
        _insertions(),
        _tables(),
        _figures(),
        audit_rows,
        bundles,
    )

    assert summary["stage38_insertion_bundle_gate"] == "hold_insertion_bundle_inconsistent_inputs"
    assert "stage37_appendix_pack_gate_not_pass" in summary["gate_reasons"]
