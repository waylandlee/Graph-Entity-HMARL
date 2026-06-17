import csv

from scripts.analyze_m16_mpbo_stage32_report_spec import (
    build_report_rows,
    build_summary,
    count_dataset,
    pooled_or_source_sum,
)


def _args(**overrides):
    base = {
        "label": "unit",
        "stage28_summary": "stage28.json",
        "stage28_candidates": "stage28.csv",
        "stage29_summary": "stage29.json",
        "stage29_sources": "stage29.csv",
        "stage30_summary": "stage30.json",
        "stage30_dataset": "dataset.csv",
        "stage31_summary": "stage31.json",
    }
    base.update(overrides)
    return type("Args", (), base)()


def _inputs(stage31_gate="hold_calibration_not_reliable"):
    return {
        "stage28_summary": {
            "stage28_residual_gate": "pass_to_tiny_counterfactual_consistency_for_selected_candidates",
            "runtime_integration_gate": "hold",
            "training_gate": "hold",
        },
        "stage28_candidates": [
            {
                "candidate": "reward_neutral_future5_safe_residual",
                "positive_rows": "2",
                "negative_rows": "2",
                "reward_only_contrast": "0.0",
                "best_pre_action_f1_positive": "0.4",
                "gate": "pass_to_tiny_counterfactual_consistency_audit",
            }
        ],
        "stage29_summary": {
            "stage29_counterfactual_gate": "pass_to_residual_label_specification",
            "runtime_integration_gate": "hold",
            "training_gate": "hold",
        },
        "stage29_sources": [
            {
                "source": "source_a",
                "residual_flip_rows": "3",
                "positive_flip_rows": "2",
                "negative_flip_rows": "1",
                "direction_consistency_rate": "1.0",
                "gate": "pass_counterfactual_consistency_preflight",
            }
        ],
        "stage30_summary": {
            "dataset_rows": 4,
            "positive_rows": 2,
            "negative_rows": 2,
            "best_allowed_f1_positive": 0.6,
            "best_forbidden_f1_positive": 0.7,
            "stage30_label_spec_gate": "pass_to_residual_label_dataset_freeze",
            "runtime_integration_gate": "hold",
            "training_gate": "hold",
        },
        "stage30_dataset_counts": {
            "rows": 4,
            "positive_rows": 2,
            "negative_rows": 2,
        },
        "stage31_summary": {
            "mean_allowed_auroc": 0.59,
            "mean_allowed_brier": 0.23,
            "mean_allowed_ece": 0.14,
            "best_allowed_auroc": 0.74,
            "stage31_calibration_gate": stage31_gate,
            "runtime_integration_gate": "hold",
            "training_gate": "hold",
        },
    }


def test_count_dataset_reads_positive_and_negative_rows(tmp_path):
    path = tmp_path / "dataset.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=["label"])
        writer.writeheader()
        writer.writerows([{"label": 1}, {"label": 0}, {"label": 1}])

    counts = count_dataset(path)

    assert counts == {"rows": 3, "positive_rows": 2, "negative_rows": 1}


def test_stage32_passes_only_to_manuscript_evidence_table():
    inputs = _inputs()
    rows = build_report_rows(_args(), inputs)

    summary = build_summary(_args(), inputs, rows)

    assert len(rows) == 4
    assert summary["stage32_report_gate"] == "pass_to_manuscript_evidence_table_only"
    assert summary["manuscript_use_gate"] == "offline_explanatory_evidence_only"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"
    assert summary["large_evaluation_gate"] == "hold"


def test_stage32_holds_when_calibration_boundary_is_not_hold():
    inputs = _inputs(stage31_gate="pass_to_offline_calibrated_report")
    rows = build_report_rows(_args(), inputs)

    summary = build_summary(_args(), inputs, rows)

    assert summary["stage32_report_gate"] == "hold_report_spec_inconsistent_inputs"
    assert "stage31_calibration_boundary_not_hold" in summary["gate_reasons"]


def test_pooled_or_source_sum_uses_pooled_row_without_double_counting_sources():
    rows = [
        {"source": "source_a", "residual_flip_rows": "45"},
        {"source": "source_b", "residual_flip_rows": "0"},
        {"source": "pooled", "residual_flip_rows": "45"},
    ]

    assert pooled_or_source_sum(rows, "residual_flip_rows") == 45
