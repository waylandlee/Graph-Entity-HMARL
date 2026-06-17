from scripts.analyze_m16_mpbo_stage33_claim_pack import (
    build_claim_rows,
    build_prohibited_rows,
    build_summary,
)


def _args(**overrides):
    base = {
        "label": "unit",
        "stage32_summary": "stage32.json",
        "stage32_table": "table.json",
    }
    base.update(overrides)
    return type("Args", (), base)()


def _summary32(**overrides):
    base = {
        "dataset_rows": 1075,
        "positive_rows": 385,
        "negative_rows": 690,
        "residual_flip_rows": 45,
        "positive_flip_rows": 40,
        "negative_flip_rows": 5,
        "stage30_label_spec_gate": "pass_to_residual_label_dataset_freeze",
        "stage31_calibration_gate": "hold_calibration_not_reliable",
        "stage32_report_gate": "pass_to_manuscript_evidence_table_only",
        "manuscript_use_gate": "offline_explanatory_evidence_only",
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "stage28_candidates": "stage28.csv",
        "stage29_sources": "stage29.csv",
        "stage30_dataset": "dataset.csv",
        "stage31_summary": "stage31.json",
    }
    base.update(overrides)
    return base


def _report_rows():
    return [
        {
            "stage": "Stage 28",
            "primary_artifact": "stage28.csv",
            "key_result": "385/690 positive/negative rows; reward contrast 0.0000",
        },
        {
            "stage": "Stage 29",
            "primary_artifact": "stage29.csv",
            "key_result": "45 residual flips; 40/5 positive/negative flips",
        },
        {
            "stage": "Stage 30",
            "primary_artifact": "dataset.csv",
            "key_result": "dataset 1075 rows",
        },
        {
            "stage": "Stage 31",
            "primary_artifact": "stage31.json",
            "key_result": "mean allowed AUROC/Brier/ECE 0.5973/0.2369/0.1396",
        },
    ]


def test_stage33_builds_supported_and_prohibited_claim_rows():
    summary32 = _summary32()

    claim_rows = build_claim_rows(summary32, _report_rows())
    prohibited_rows = build_prohibited_rows(summary32)

    assert len(claim_rows) == 5
    assert len(prohibited_rows) == 5
    assert claim_rows[0]["claim_strength"] == "supported_offline_definition"
    assert "closed-loop" in prohibited_rows[0]["prohibited_claim"]


def test_stage33_passes_only_to_claim_evidence_pack():
    summary32 = _summary32()
    claim_rows = build_claim_rows(summary32, _report_rows())
    prohibited_rows = build_prohibited_rows(summary32)

    summary = build_summary(_args(), summary32, _report_rows(), claim_rows, prohibited_rows)

    assert summary["stage33_claim_pack_gate"] == "pass_to_manuscript_claim_evidence_pack_only"
    assert summary["manuscript_use_gate"] == "claim_evidence_pack_only"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"
    assert summary["large_evaluation_gate"] == "hold"


def test_stage33_holds_if_upstream_training_gate_is_not_hold():
    summary32 = _summary32(training_gate="go")
    claim_rows = build_claim_rows(summary32, _report_rows())
    prohibited_rows = build_prohibited_rows(summary32)

    summary = build_summary(_args(), summary32, _report_rows(), claim_rows, prohibited_rows)

    assert summary["stage33_claim_pack_gate"] == "hold_claim_pack_inconsistent_inputs"
    assert "training_gate_not_hold" in summary["gate_reasons"]
