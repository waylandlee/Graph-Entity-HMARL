from scripts.analyze_m16_mpbo_stage30_label_spec_audit import build_dataset, build_summary


def _args(**overrides):
    base = {
        "label": "unit",
        "delta_diagnostic": [("seed_a", "run_a")],
        "epochs": 100,
        "lr": 0.5,
        "l2": 0.001,
        "threshold": 0.5,
        "max_allowed_f1": 0.8,
        "max_allowed_balacc": 0.8,
        "max_forbidden_f1": 0.95,
        "max_forbidden_balacc": 0.95,
        "min_positive_rows": 2,
        "min_negative_rows": 2,
        "min_positive_run_labels": 1,
        "min_positive_agents": 1,
        "min_positive_targets": 1,
        "max_top_positive_profile_rate": 1.0,
    }
    base.update(overrides)
    return type("Args", (), base)()


def _row(reward_t, future5_sum, future5_bad, *, run="seed_a", agent="blue_agent_0", target="host_a"):
    return {
        "diagnostic_label": run,
        "run_id": run,
        "episode": 0,
        "step": 0,
        "agent": agent,
        "target_key": target,
        "target_kind": "host",
        "selected_option": "InvestigateHost",
        "selected_action_type": "Analyse",
        "evidence_reason": "mixed",
        "reward_t": reward_t,
        "future5_sum": future5_sum,
        "future5_bad": future5_bad,
    }


def test_build_dataset_filters_reward_neutral_and_labels_future5_safe():
    rows = [
        _row(0.0, 0.0, 0),
        _row(0.0, -1.0, 1),
        _row(-1.0, 0.0, 0),
    ]

    dataset = build_dataset(rows)

    assert len(dataset) == 2
    assert [row["label"] for row in dataset] == [1, 0]
    assert dataset[0]["label_name"] == "residual_future5_safe"


def test_summary_passes_clean_label_spec_and_keeps_runtime_hold():
    dataset = [
        {**_row(0.0, 0.0, 0, run="seed_a", target="pos_a"), "label": 1},
        {**_row(0.0, 0.0, 0, run="seed_b", target="pos_b"), "label": 1},
        {**_row(0.0, -1.0, 1, run="seed_a", target="neg_a"), "label": 0},
        {**_row(0.0, -1.0, 1, run="seed_b", target="neg_b"), "label": 0},
    ]

    summary = build_summary(_args(), dataset, dataset, [])

    assert summary["stage30_label_spec_gate"] == "pass_to_residual_label_dataset_freeze"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"
    assert summary["large_evaluation_gate"] == "hold"


def test_summary_flags_forbidden_action_reason_shortcut():
    dataset = [
        {**_row(0.0, 0.0, 0, target="pos_a"), "label": 1},
        {**_row(0.0, 0.0, 0, target="pos_b"), "label": 1},
        {**_row(0.0, -1.0, 1, target="neg_a"), "label": 0},
        {**_row(0.0, -1.0, 1, target="neg_b"), "label": 0},
    ]
    metrics = [
        {
            "feature_set": "forbidden_option_reason",
            "f1_positive": 1.0,
            "balanced_accuracy": 1.0,
        }
    ]

    summary = build_summary(_args(), dataset, dataset, metrics)

    assert summary["stage30_label_spec_gate"] == "partial_refine_label_spec_before_dataset_freeze"
    assert "forbidden_action_reason_shortcut" in summary["gate_reasons"]
