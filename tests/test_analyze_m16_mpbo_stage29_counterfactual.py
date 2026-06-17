from scripts.analyze_m16_mpbo_stage29_counterfactual import (
    audit_source,
    build_summary,
    direction_consistent_flip,
    residual_label,
)


def _args(**overrides):
    base = {
        "label": "unit",
        "paired": [("a", "a.csv"), ("b", "b.csv")],
        "min_flip_rows": 2,
        "min_consistency_rate": 0.75,
        "max_zero_flip_sources": 2,
    }
    base.update(overrides)
    return type("Args", (), base)()


def _row(
    future_base,
    future_candidate,
    *,
    reward_base=0.0,
    reward_candidate=0.0,
    baseline_option="InvestigateHost",
    candidate_option="MonitorLocal",
):
    return {
        "baseline_option": baseline_option,
        "candidate_option": candidate_option,
        "baseline_action_type": "Analyse",
        "candidate_action_type": "Monitor",
        "baseline_target": "host_a",
        "candidate_target": "host_a",
        "reward_baseline": reward_base,
        "reward_candidate": reward_candidate,
        "future5_baseline": future_base,
        "future5_candidate": future_candidate,
        "future5_delta": future_candidate - future_base,
    }


def test_residual_label_and_direction_consistency():
    row = _row(-2.0, 1.0)

    assert residual_label(row, "baseline") == 0
    assert residual_label(row, "candidate") == 1
    assert direction_consistent_flip(row)


def test_source_passes_when_reward_neutral_flips_are_direction_consistent():
    rows = [_row(-2.0, 1.0), _row(-1.0, 2.0), _row(0.0, 0.0)]

    result = audit_source("unit", rows, _args())

    assert result["reward_neutral_changed_rows"] == 3
    assert result["residual_flip_rows"] == 2
    assert result["positive_flip_rows"] == 2
    assert result["direction_consistency_rate"] == 1.0
    assert result["gate"] == "pass_counterfactual_consistency_preflight"


def test_source_holds_when_no_residual_flip_evidence_exists():
    rows = [_row(0.0, 0.0), _row(1.0, 1.0)]

    result = audit_source("unit", rows, _args())

    assert result["residual_flip_rows"] == 0
    assert result["gate"] == "hold_no_residual_flip_evidence"


def test_summary_keeps_runtime_training_and_large_eval_on_hold():
    pass_row = {
        "source": "a",
        "gate": "pass_counterfactual_consistency_preflight",
        "residual_flip_rows": 3,
    }
    pooled_row = {
        "source": "pooled",
        "gate": "pass_counterfactual_consistency_preflight",
        "residual_flip_rows": 3,
    }

    summary = build_summary(_args(), [pass_row], pooled_row)

    assert summary["stage29_counterfactual_gate"] == "pass_to_residual_label_specification"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"
    assert summary["large_evaluation_gate"] == "hold"
