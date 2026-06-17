from scripts.analyze_m16_mpbo_v2_feasibility import analyze_candidate, build_summary


def _args():
    return type(
        "Args",
        (),
        {
            "min_positive_rows": 2,
            "min_negative_rows": 2,
            "min_positive_agents": 2,
            "min_positive_targets": 2,
            "shortcut_threshold": 0.95,
            "label": "unit",
            "delta_diagnostic": [("delta", "delta_dir")],
            "state_diagnostic": [("state", "state_dir")],
        },
    )()


def test_candidate_can_pass_when_support_and_shortcut_checks_are_clean():
    rows = [
        {
            "selected_option": "MonitorLocal",
            "selected_action_type": "Monitor",
            "evidence_reason": "none",
            "agent": "blue_agent_0",
            "target_key": "host_a",
            "future5_sum": 0.0,
            "future5_bad": 0,
        },
        {
            "selected_option": "InvestigateHost",
            "selected_action_type": "Analyse",
            "evidence_reason": "no_host_alert",
            "agent": "blue_agent_1",
            "target_key": "host_b",
            "future5_sum": 1.0,
            "future5_bad": 0,
        },
        {
            "selected_option": "BlockRiskyTraffic",
            "selected_action_type": "BlockTrafficZone",
            "evidence_reason": "blockable_noncritical_edge",
            "agent": "blue_agent_2",
            "target_key": "edge_a",
            "future5_sum": -1.0,
            "future5_bad": 1,
        },
        {
            "selected_option": "RemoveUserCompromise",
            "selected_action_type": "Remove",
            "evidence_reason": "host_alert",
            "agent": "blue_agent_3",
            "target_key": "host_c",
            "future5_sum": -2.0,
            "future5_bad": 1,
        },
    ]
    spec = {"source": "delta", "notes": "unit"}

    result = analyze_candidate("mission_safe_nonnegative_window", spec, rows, [], _args())

    assert result["positive_rows"] == 2
    assert result["negative_rows"] == 2
    assert result["distinct_agents_positive"] == 2
    assert result["distinct_targets_positive"] == 2
    assert result["shortcut_flags"] == ""
    assert result["gate"] == "candidate_for_gate24a_v2"


def test_candidate_flags_shortcut_risk():
    rows = []
    for idx in range(3):
        rows.append(
            {
                "selected_option": "InvestigateHost",
                "selected_action_type": "Analyse",
                "evidence_reason": "no_host_alert",
                "agent": f"blue_agent_{idx}",
                "target_key": f"host_{idx}",
                "true_event_family": "true_no_alert_probe",
                "outcome_label": "stable_zero",
            }
        )
    for idx in range(3):
        rows.append(
            {
                "selected_option": "MonitorLocal",
                "selected_action_type": "Monitor",
                "evidence_reason": "no_host_alert",
                "agent": f"blue_agent_{idx}",
                "target_key": f"host_neg_{idx}",
                "true_event_family": "true_no_alert_probe_suppressed_to_monitor",
                "outcome_label": "stable_zero",
            }
        )
    spec = {"source": "state", "notes": "unit"}

    result = analyze_candidate("information_gain_contrast", spec, [], rows, _args())

    assert result["positive_rows"] == 3
    assert result["negative_rows"] == 3
    assert result["gate"] == "partial_shortcut_risk"
    assert "option_dominance:InvestigateHost:1.0000" in result["shortcut_flags"]


def test_summary_does_not_advance_when_only_partial_candidates_exist():
    args = _args()
    candidate_rows = [
        {"candidate": "a", "gate": "partial_shortcut_risk"},
        {"candidate": "b", "gate": "hold_insufficient_v2_label_support"},
    ]

    summary = build_summary(args, [{}], [{}], candidate_rows)

    assert summary["pass_candidates"] == 0
    assert summary["partial_candidates"] == 1
    assert summary["hold_candidates"] == 1
    assert summary["mpbo_v2_feasibility_gate"] == "partial_v2_candidates_require_field_or_label_revision"
    assert summary["runtime_integration_gate"] == "hold"
