from scripts.analyze_m16_state_objective_inventory import (
    build_objective_rows,
    build_profiles,
    build_summary,
    evaluate_objective,
)


def _row(run, option, reason, *, host_clear=0, edge_resolved=0, future5=-1.0, episode=0):
    return {
        "diagnostic_label": run,
        "run_id": run,
        "episode": episode,
        "agent": "blue_agent_0",
        "target_key": "target",
        "target_kind": "traffic_edge" if option == "BlockRiskyTraffic" else "host",
        "selected_option": option,
        "selected_action_type": "BlockTrafficZone" if option == "BlockRiskyTraffic" else "Remove",
        "evidence_reason": reason,
        "delta_label": "desired" if host_clear or edge_resolved else "neutral",
        "reward_t": 0.0,
        "host_alert_cleared": host_clear,
        "malicious_process_alert_cleared": 0,
        "network_connection_alert_cleared": 0,
        "blockable_noncritical_edge_resolved": edge_resolved,
        "mission_repair_edge_resolved": 0,
        "future5_sum": future5,
        "future20_sum": future5,
    }


def test_evaluate_objective_supports_flags_tuples_and_thresholds():
    row = {
        "host_alert_cleared": "1",
        "malicious_process_alert_cleared": "0",
        "future5_sum": "0.0",
    }

    assert evaluate_objective(row, "host_alert_cleared")
    assert evaluate_objective(row, ("host_alert_cleared", "malicious_process_alert_cleared"))
    assert evaluate_objective(row, ("future5_sum", ">=", 0.0))


def test_non_rule_profiles_can_be_promoted_across_runs():
    rows = []
    for idx in range(10):
        rows.append(_row("run_a", "BlockRiskyTraffic", "blockable", edge_resolved=1, episode=0))
        rows.append(_row("run_b", "BlockRiskyTraffic", "blockable", edge_resolved=1, episode=1))
        rows.append(_row("run_a", "RemoveUserCompromise", "host_alert", host_clear=0, episode=0))
        rows.append(_row("run_b", "RemoveUserCompromise", "host_alert", host_clear=0, episode=1))
    objective_rows = build_objective_rows(rows)

    profiles = build_profiles(
        objective_rows,
        feature_sets={"target_kind": ("target_kind",)},
        min_rows=20,
        clean_rate_threshold=0.95,
        max_opposite_rate=0.05,
        min_runs_for_promote=2,
        min_episodes_for_promote=2,
    )
    edge_profiles = [
        row
        for row in profiles
        if row["objective"] == "blockable_noncritical_edge_resolved" and row["feature_key"] == "traffic_edge"
    ]

    assert len(edge_profiles) == 1
    assert edge_profiles[0]["candidate_type"] == "positive"
    assert edge_profiles[0]["promotable_candidate"] == 1


def test_action_option_proxy_is_not_deployable_state_candidate():
    rows = []
    for idx in range(10):
        rows.append(_row("run_a", "BlockRiskyTraffic", "blockable", edge_resolved=1, episode=0))
        rows.append(_row("run_b", "BlockRiskyTraffic", "blockable", edge_resolved=1, episode=1))
        rows.append(_row("run_a", "RemoveUserCompromise", "host_alert", host_clear=0, episode=0))
        rows.append(_row("run_b", "RemoveUserCompromise", "host_alert", host_clear=0, episode=1))
    objective_rows = build_objective_rows(rows)

    profiles = build_profiles(
        objective_rows,
        feature_sets={
            "selected_option": ("selected_option",),
            "target_kind": ("target_kind",),
        },
        min_rows=20,
        clean_rate_threshold=0.95,
        max_opposite_rate=0.05,
        min_runs_for_promote=2,
        min_episodes_for_promote=2,
    )
    args = type(
        "Args",
        (),
        {
            "label": "unit",
            "diagnostic": [("unit", "diag")],
        },
    )()

    summary = build_summary(args, rows, objective_rows, profiles, {"selected_option": (), "target_kind": ()})
    option_profile = next(
        row
        for row in profiles
        if row["objective"] == "blockable_noncritical_edge_resolved"
        and row["feature_set"] == "selected_option"
        and row["feature_key"] == "BlockRiskyTraffic"
    )
    target_profile = next(
        row
        for row in profiles
        if row["objective"] == "blockable_noncritical_edge_resolved"
        and row["feature_set"] == "target_kind"
        and row["feature_key"] == "traffic_edge"
    )

    assert option_profile["promotable_candidate"] == 1
    assert option_profile["deployable_state_candidate"] == 0
    assert "non_deployable_feature_set:action_option_coupled" in option_profile["deployable_gate_reasons"]
    assert target_profile["deployable_state_candidate"] == 1
    assert summary["deployable_state_candidates"] >= 1
