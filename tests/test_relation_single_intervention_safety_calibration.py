from scripts.calibrate_relation_single_intervention_safety import (
    leave_one_scenario_local_calibration,
    load_rows,
    normalize_action_label,
    step_bucket,
)


def _row(scenario, step, label="neutral", delta=0.0):
    return {
        "scenario": scenario,
        "label": "audit",
        "row_id": str(step),
        "episode": "1",
        "step": str(step),
        "step_exact": str(step),
        "step_bucket": step_bucket(step),
        "agent": "blue_agent_4",
        "baseline_intent": "Deceive",
        "candidate_intent": "Stabilize",
        "baseline_action_type": "DeployDecoy",
        "candidate_action_type": "Sleep",
        "baseline_action_label": "DeployDecoy office_network_subnet_server_host_2",
        "candidate_action_label": "Sleep",
        "baseline_action_label_norm": "DeployDecoy office_network_subnet_server_host_2",
        "candidate_action_label_norm": "Sleep",
        "single_intervention_label": label,
        "single_intervention_return_delta": str(delta),
    }


def test_normalize_action_label_removes_cidr_blocks():
    label = "AllowTrafficZone operational_zone_a_subnet (10.0.1.0/24) <- internet_subnet (10.0.2.0/24)"

    assert normalize_action_label(label) == "AllowTrafficZone operational_zone_a_subnet <- internet_subnet"


def test_local_calibration_catches_repeated_harm_and_keeps_unknown_neutral():
    rows = [
        _row("default", 2, label="harmful", delta=-50.0),
        _row("default", 8, label="neutral", delta=0.0),
        _row("mission", 2, label="harmful", delta=-50.0),
        _row("mission", 8, label="neutral", delta=0.0),
        _row("unseen", 3, label="neutral", delta=0.0),
    ]

    scored, summary, signatures = leave_one_scenario_local_calibration(rows)

    by_scenario = {row["scenario"]: row for row in summary}
    assert by_scenario["default"]["harmful_caught_rows"] == 1
    assert by_scenario["mission"]["harmful_caught_rows"] == 1
    assert by_scenario["unseen"]["safe_suppressed_rows"] == 0
    assert by_scenario["unseen"]["reading"] == "neutral_holdout_kept_by_unknown_safe_prior"
    assert any(int(row["unsafe_rows"]) == 2 for row in signatures)
    assert next(row for row in scored if row["scenario"] == "unseen")["used_unknown_safe_prior"] is True


def test_load_rows_adds_temporal_and_normalized_features(tmp_path):
    path = tmp_path / "single_intervention_rows.csv"
    path.write_text(
        "label,row_id,episode,step,agent,baseline_intent,candidate_intent,"
        "baseline_action_type,candidate_action_type,baseline_action_label,candidate_action_label,"
        "single_intervention_label,single_intervention_return_delta\n"
        "audit,0,0,14,blue_agent_1,ControlTraffic,Recover,AllowTrafficZone,Remove,"
        "AllowTrafficZone operational_zone_a_subnet (10.0.1.0/24) <- internet_subnet (10.0.2.0/24),"
        "Remove operational_zone_a_subnet_server_host_3,neutral,0.0\n",
        encoding="utf-8",
    )

    rows = load_rows("default", path)

    assert rows[0]["scenario"] == "default"
    assert rows[0]["step_exact"] == "14"
    assert rows[0]["step_bucket"] == "late_13_plus"
    assert rows[0]["baseline_action_label_norm"] == "AllowTrafficZone operational_zone_a_subnet <- internet_subnet"
