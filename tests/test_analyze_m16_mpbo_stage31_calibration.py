from scripts.analyze_m16_mpbo_stage31_calibration import (
    brier_score,
    build_summary,
    expected_calibration_error,
    metric_row,
)


def _args(**overrides):
    base = {
        "label": "unit",
        "dataset": "dataset.csv",
        "max_brier": 0.24,
        "max_ece": 0.15,
        "min_auroc": 0.60,
        "min_score_gap": 0.05,
        "max_forbidden_auroc_gap": 0.15,
    }
    base.update(overrides)
    return type("Args", (), base)()


def test_brier_and_ece_are_zero_for_perfect_predictions():
    y_true = [0, 1, 1, 0]
    scores = [0.0, 1.0, 1.0, 0.0]

    assert brier_score(y_true, scores) == 0.0
    assert expected_calibration_error(y_true, scores) == 0.0


def test_metric_row_reports_positive_negative_score_gap():
    train = [{"label": 0}, {"label": 1}]
    test = [{"label": 0}, {"label": 1}]

    row = metric_row("unit", "split", "method", train, test, [0.2, 0.8], 0.5)

    assert row["auroc"] == 1.0
    assert row["brier"] < 0.1
    assert row["score_gap"] == 0.6000000000000001


def test_summary_passes_when_allowed_calibration_is_reliable():
    dataset = [{"label": 0}, {"label": 1}]
    metrics = [
        {"feature_set": "majority", "auroc": 0.5, "brier": 0.25, "ece": 0.0, "score_gap": 0.0},
        {"feature_set": "allowed_context", "auroc": 0.7, "brier": 0.2, "ece": 0.1, "score_gap": 0.1},
        {"feature_set": "forbidden_option_reason", "auroc": 0.72, "brier": 0.19, "ece": 0.1, "score_gap": 0.1},
    ]

    summary = build_summary(_args(), dataset, metrics)

    assert summary["stage31_calibration_gate"] == "pass_to_offline_calibrated_report"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"
    assert summary["large_evaluation_gate"] == "hold"


def test_summary_flags_forbidden_features_when_much_better():
    dataset = [{"label": 0}, {"label": 1}]
    metrics = [
        {"feature_set": "allowed_context", "auroc": 0.65, "brier": 0.2, "ece": 0.1, "score_gap": 0.1},
        {"feature_set": "forbidden_option_reason", "auroc": 0.95, "brier": 0.1, "ece": 0.05, "score_gap": 0.3},
    ]

    summary = build_summary(_args(), dataset, metrics)

    assert summary["stage31_calibration_gate"] == "partial_refine_features_before_calibrated_report"
    assert "forbidden_features_substantially_better" in summary["gate_reasons"]
