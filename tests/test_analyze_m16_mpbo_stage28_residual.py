from scripts.analyze_m16_mpbo_stage28_residual import (
    audit_candidate,
    build_summary,
    reward_neutral_rows,
)


def _args(**overrides):
    base = {
        "label": "unit",
        "delta_diagnostic": [("seed_a", "run_a")],
        "epochs": 200,
        "lr": 0.5,
        "l2": 0.001,
        "threshold": 0.5,
        "min_positive_rows": 4,
        "min_negative_rows": 4,
        "min_positive_run_labels": 2,
        "min_positive_agents": 2,
        "min_positive_targets": 2,
        "shortcut_f1_threshold": 0.95,
        "shortcut_balanced_accuracy_threshold": 0.95,
        "max_reward_only_contrast": 0.05,
        "max_top_positive_profile_rate": 0.8,
    }
    base.update(overrides)
    return type("Args", (), base)()


def _row(run, reward_t, future5_sum, future5_bad, *, option="InvestigateHost", reason="mixed", agent="blue_agent_0", target="host"):
    return {
        "diagnostic_label": run,
        "run_id": run,
        "episode": 0,
        "step": 0,
        "agent": agent,
        "target_key": target,
        "target_kind": "host",
        "selected_option": option,
        "selected_action_type": "Analyse",
        "evidence_reason": reason,
        "option_reason": f"{option}|{reason}",
        "reward_t": reward_t,
        "future1_sum": future5_sum,
        "future1_bad": future5_bad,
        "future5_sum": future5_sum,
        "future5_bad": future5_bad,
        "adverse_delta": 0,
    }


def test_reward_neutral_rows_filters_out_immediate_penalty_rows():
    rows = [
        _row("seed_a", 0.0, 0.0, 0),
        _row("seed_a", -1.0, 0.0, 0),
    ]

    assert len(reward_neutral_rows(rows)) == 1


def test_residual_candidate_can_pass_when_balanced_and_not_shortcut_like():
    rows = []
    for run in ("seed_a", "seed_b"):
        for idx in range(2):
            rows.append(_row(run, 0.0, 0.0, 0, agent=f"blue_agent_{idx}", target=f"pos_{run}_{idx}"))
            rows.append(_row(run, 0.0, -1.0, 1, agent=f"blue_agent_{idx}", target=f"neg_{run}_{idx}"))

    result = audit_candidate("reward_neutral_future5_safe_residual", rows, _args())

    assert result["positive_rows"] == 4
    assert result["negative_rows"] == 4
    assert result["reward_only_contrast"] == 0.0
    assert result["gate"] == "pass_to_tiny_counterfactual_consistency_audit"


def test_residual_candidate_flags_pre_action_shortcut():
    rows = []
    for run in ("seed_a", "seed_b"):
        for idx in range(4):
            rows.append(
                _row(
                    run,
                    0.0,
                    0.0,
                    0,
                    option="InvestigateHost",
                    reason="safe_reason",
                    agent=f"blue_agent_{idx % 2}",
                    target=f"pos_{run}_{idx}",
                )
            )
            rows.append(
                _row(
                    run,
                    0.0,
                    -1.0,
                    1,
                    option="MonitorLocal",
                    reason="unsafe_reason",
                    agent=f"blue_agent_{idx % 2}",
                    target=f"neg_{run}_{idx}",
                )
            )

    result = audit_candidate("reward_neutral_future5_safe_residual", rows, _args(min_positive_rows=6, min_negative_rows=6))

    assert result["gate"] == "partial_requires_residual_refinement"
    assert "pre_action_shortcut_like_classification" in result["gate_reasons"]


def test_summary_keeps_runtime_training_and_large_eval_on_hold():
    candidate_rows = [
        {"candidate": "a", "gate": "pass_to_tiny_counterfactual_consistency_audit"},
        {"candidate": "b", "gate": "partial_requires_residual_refinement"},
    ]

    summary = build_summary(_args(), [_row("seed_a", 0.0, 0.0, 0)], candidate_rows)

    assert summary["stage28_residual_gate"] == "pass_to_tiny_counterfactual_consistency_for_selected_candidates"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"
    assert summary["large_evaluation_gate"] == "hold"
