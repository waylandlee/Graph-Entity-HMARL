from scripts.analyze_m16_mpbo_gate24b_shortcut import (
    build_dataset,
    build_metric_rows,
    build_profile_rows,
    build_summary,
)


def _args(**overrides):
    base = {
        "label": "unit",
        "delta_diagnostic": [("seed_a", "run_a"), ("seed_b", "run_b"), ("seed_c", "run_c")],
        "epochs": 250,
        "lr": 0.5,
        "l2": 0.001,
        "threshold": 0.5,
        "shortcut_f1_threshold": 0.95,
        "shortcut_balanced_accuracy_threshold": 0.95,
        "max_top_profile_rate": 0.8,
        "min_leave_agent_passes": 1,
        "min_leave_targetkind_passes": 0,
        "min_reward_only_contrast": 0.05,
    }
    base.update(overrides)
    return type("Args", (), base)()


def _row(
    run,
    option,
    reason,
    future5_sum,
    future5_bad,
    *,
    agent="blue_agent_0",
    target_kind="host",
    target_key="host_a",
    reward_t=0.0,
):
    return {
        "diagnostic_label": run,
        "run_id": run,
        "episode": 0,
        "step": 0,
        "agent": agent,
        "target_key": target_key,
        "target_kind": target_kind,
        "selected_option": option,
        "selected_action_type": "Analyse" if option == "InvestigateHost" else "Monitor",
        "evidence_reason": reason,
        "future5_sum": future5_sum,
        "future5_bad": future5_bad,
        "reward_t": reward_t,
    }


def test_build_dataset_labels_mission_safe_window():
    rows = [
        _row("seed_a", "InvestigateHost", "no_host_alert", 0.0, 0),
        _row("seed_a", "MonitorLocal", "none", -1.0, 1),
    ]

    dataset = build_dataset(rows)

    assert [row["label"] for row in dataset] == [1, 0]
    assert dataset[0]["option_reason"] == "InvestigateHost|no_host_alert"


def test_gate24b_detects_pre_action_shortcut_like_candidate():
    rows = []
    for seed_idx in range(3):
        run = f"seed_{seed_idx}"
        for idx in range(8):
            rows.append(
                _row(
                    run,
                    "InvestigateHost",
                    "no_host_alert",
                    0.0,
                    0,
                    agent=f"blue_agent_{idx % 2}",
                    target_key=f"host_pos_{idx}",
                )
            )
            rows.append(
                _row(
                    run,
                    "MonitorLocal",
                    "none",
                    -1.0,
                    1,
                    agent=f"blue_agent_{idx % 2}",
                    target_key=f"host_neg_{idx}",
                )
            )
    dataset = build_dataset(rows)
    metrics = build_metric_rows(dataset, _args())
    profiles = build_profile_rows(dataset)

    summary = build_summary(_args(), rows, dataset, metrics, profiles)

    assert summary["best_pre_action_f1_positive"] == 1.0
    assert "option_reason" in summary["shortcut_like_feature_sets"]
    assert summary["gate24b_shortcut_gate"] == "hold_shortcut_like_pre_action_proxy_detected"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"


def test_summary_can_pass_only_to_gate24c_while_runtime_remains_hold():
    rows = []
    for idx in range(12):
        rows.append(_row("seed_a", "InvestigateHost", "mixed", 0.0, 0, target_key=f"pos_{idx}"))
        rows.append(_row("seed_b", "InvestigateHost", "mixed", -1.0, 1, target_key=f"neg_{idx}"))
    dataset = build_dataset(rows)
    profiles = build_profile_rows(dataset)
    args = _args(
        max_top_profile_rate=1.0,
        min_leave_agent_passes=0,
        min_leave_targetkind_passes=0,
        min_reward_only_contrast=1.0,
    )

    summary = build_summary(args, rows, dataset, [], profiles)

    assert summary["gate24b_shortcut_gate"] == "pass_to_gate24c_tiny_counterfactual_consistency"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"
    assert summary["large_evaluation_gate"] == "hold"
