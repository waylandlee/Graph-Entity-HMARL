import pytest

from scripts.analyze_m16_delta_auxiliary_head import (
    DEFAULT_FEATURE_COLUMNS,
    build_labeled_dataset,
    run_leave_one_run_out,
    validate_feature_columns,
)


def _row(
    run_id,
    option,
    reason,
    label,
    *,
    episode=0,
    agent="blue_agent_0",
    target="target_a",
):
    desired = int(label.startswith("desired"))
    neutral = int(label == "neutral")
    discovery = int(label == "discovery")
    adverse = int(label == "adverse")
    return {
        "diagnostic_label": run_id,
        "run_id": run_id,
        "episode": episode,
        "step": 0,
        "agent": agent,
        "target_key": target,
        "target_kind": "traffic_edge" if option == "BlockRiskyTraffic" else "host",
        "selected_option": option,
        "selected_action_type": "BlockTrafficZone" if option == "BlockRiskyTraffic" else "Analyse",
        "evidence_reason": reason,
        "delta_label": label,
        "desired_delta": desired,
        "discovery_delta": discovery,
        "adverse_delta": adverse,
        "neutral_delta": neutral,
        "reward_t": 0.0,
        "future5_sum": 0.0,
        "host_alert_cleared": int(label == "desired_remediation"),
        "edge_block_added": int(label == "desired_block"),
    }


def test_labeled_dataset_uses_promoted_desired_and_neutral_rows_only():
    rows = [
        _row("run_a", "RemoveUserCompromise", "host_alert", "desired_remediation"),
        _row("run_a", "BlockRiskyTraffic", "blockable_noncritical_edge", "neutral"),
        _row("run_a", "BlockRiskyTraffic", "no_blockable_noncritical_edge", "neutral"),
        _row("run_a", "InvestigateHost", "no_host_alert", "discovery"),
        _row("run_a", "InvestigateHost", "host_alert", "neutral"),
    ]

    dataset, stats = build_labeled_dataset(
        rows,
        positive_groups=(
            ("RemoveUserCompromise", "host_alert"),
            ("BlockRiskyTraffic", "blockable_noncritical_edge"),
        ),
        negative_groups=(
            ("BlockRiskyTraffic", "no_blockable_noncritical_edge"),
            ("InvestigateHost", "no_host_alert"),
        ),
        feature_columns=DEFAULT_FEATURE_COLUMNS,
    )

    assert [row["label"] for row in dataset] == [1, 0]
    assert stats["excluded_positive_group_not_desired"] == 1
    assert stats["excluded_discovery"] == 1
    assert stats["excluded_outside_promoted_groups"] == 1


def test_forbidden_leakage_features_are_rejected():
    with pytest.raises(ValueError):
        validate_feature_columns(("selected_option", "desired_delta"))
    with pytest.raises(ValueError):
        validate_feature_columns(("selected_option", "host_alert_cleared"))
    with pytest.raises(ValueError):
        validate_feature_columns(("selected_option", "future5_sum"))


def test_leave_one_run_out_auxiliary_head_matches_rule_baseline():
    rows = []
    for run_idx in range(3):
        run_id = f"run_{run_idx}"
        for idx in range(8):
            rows.append(
                _row(
                    run_id,
                    "RemoveUserCompromise",
                    "host_alert",
                    "desired_remediation",
                    episode=idx,
                    target=f"host_pos_{idx}",
                )
            )
            rows.append(
                _row(
                    run_id,
                    "InvestigateHost",
                    "no_host_alert",
                    "neutral",
                    episode=idx,
                    target=f"host_neg_{idx}",
                )
            )

    dataset, _ = build_labeled_dataset(
        rows,
        positive_groups=(("RemoveUserCompromise", "host_alert"),),
        negative_groups=(("InvestigateHost", "no_host_alert"),),
        feature_columns=("selected_option", "evidence_reason", "target_kind"),
    )

    fold_metrics, full_model = run_leave_one_run_out(
        dataset,
        feature_columns=("selected_option", "evidence_reason", "target_kind"),
        epochs=300,
        lr=0.5,
        l2=0.001,
        threshold=0.5,
    )

    logistic = [row for row in fold_metrics if row["method"] == "logistic_auxiliary_head"]
    rule = [row for row in fold_metrics if row["method"] == "option_reason_rule_baseline"]
    assert len(logistic) == 3
    assert all(row["f1_positive"] == 1.0 for row in logistic)
    assert all(row["f1_positive"] == 1.0 for row in rule)
    assert any(row["feature"] == "selected_option=RemoveUserCompromise" for row in full_model.weight_rows())
