from scripts.analyze_m16_mpbo_stage34_section_pack import (
    build_guardrail_rows,
    build_section_rows,
    build_summary,
)


def _args(**overrides):
    base = {
        "label": "unit",
        "stage33_summary": "stage33.json",
        "claims": "claims.csv",
        "prohibited_claims": "prohibited.csv",
    }
    base.update(overrides)
    return type("Args", (), base)()


def _summary33(**overrides):
    base = {
        "stage33_claim_pack_gate": "pass_to_manuscript_claim_evidence_pack_only",
        "manuscript_use_gate": "claim_evidence_pack_only",
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "supported_claims": 2,
        "prohibited_claims": 2,
    }
    base.update(overrides)
    return base


def _claims():
    return [
        {
            "claim_id": "M16-C1",
            "claim_text": "offline definition",
            "evidence": "dataset 1075 rows",
            "required_qualification": "offline only",
        },
        {
            "claim_id": "M16-C4",
            "claim_text": "negative calibration",
            "evidence": "hold_calibration_not_reliable",
            "required_qualification": "no runtime head",
        },
    ]


def _prohibited():
    return [
        {
            "claim_id": "M16-P1",
            "prohibited_claim": "closed-loop improvement",
            "safe_alternative": "offline boundary",
            "reason": "offline only",
        },
        {
            "claim_id": "M16-P3",
            "prohibited_claim": "official replacement",
            "safe_alternative": "offline evidence only",
            "reason": "no official rollout",
        },
    ]


def test_stage34_places_supported_claims_outside_main_results():
    rows = build_section_rows(_claims())

    assert len(rows) == 2
    assert all("Main Results" not in row["target_section"] for row in rows)
    assert rows[0]["placement"] == "short method-boundary paragraph"


def test_stage34_passes_only_to_section_planning():
    section_rows = build_section_rows(_claims())
    guardrails = build_guardrail_rows(_prohibited())

    summary = build_summary(_args(), _summary33(), _claims(), _prohibited(), section_rows, guardrails)

    assert summary["stage34_section_pack_gate"] == "pass_to_manuscript_section_planning_only"
    assert summary["manuscript_use_gate"] == "section_planning_only"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"
    assert summary["large_evaluation_gate"] == "hold"


def test_stage34_holds_if_stage33_gate_not_passed():
    section_rows = build_section_rows(_claims())
    guardrails = build_guardrail_rows(_prohibited())

    summary = build_summary(
        _args(),
        _summary33(stage33_claim_pack_gate="hold_claim_pack_inconsistent_inputs"),
        _claims(),
        _prohibited(),
        section_rows,
        guardrails,
    )

    assert summary["stage34_section_pack_gate"] == "hold_section_pack_inconsistent_inputs"
    assert "stage33_claim_pack_gate_not_pass" in summary["gate_reasons"]
