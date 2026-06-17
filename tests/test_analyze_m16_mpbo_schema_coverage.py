from scripts.analyze_m16_mpbo_schema_coverage import analyze_component, build_summary


def _args():
    return type(
        "Args",
        (),
        {
            "shortcut_threshold": 0.95,
            "min_positive_rows": 2,
            "min_negative_rows": 2,
            "label": "unit",
            "delta_diagnostic": [("delta", "delta_dir")],
            "state_diagnostic": [("state", "state_dir")],
        },
    )()


def test_component_gate_flags_shortcut_risk_when_positive_rows_are_rule_dominated():
    rows = []
    for idx in range(3):
        rows.append(
            {
                "selected_option": "RemoveUserCompromise",
                "selected_action_type": "Remove",
                "evidence_reason": "host_alert",
                "agent": "blue_agent_0",
                "target_key": f"host_{idx}",
                "host_alert_cleared": 1,
                "malicious_process_alert_cleared": 0,
                "network_connection_alert_cleared": 0,
                "host_alert_appeared": 0,
            }
        )
    for idx in range(3):
        rows.append(
            {
                "selected_option": "InvestigateHost",
                "selected_action_type": "Analyse",
                "evidence_reason": "no_host_alert",
                "agent": "blue_agent_1",
                "target_key": f"host_neg_{idx}",
                "host_alert_cleared": 0,
                "malicious_process_alert_cleared": 0,
                "network_connection_alert_cleared": 0,
                "host_alert_appeared": 1,
            }
        )
    spec = {
        "source": "delta",
        "required_fields": {
            "host_alert_cleared",
            "malicious_process_alert_cleared",
            "network_connection_alert_cleared",
            "host_alert_appeared",
        },
        "positive_fields": (
            "host_alert_cleared",
            "malicious_process_alert_cleared",
            "network_connection_alert_cleared",
        ),
        "negative_fields": ("host_alert_appeared",),
    }

    result = analyze_component("threat_reduction_progress", spec, rows, [], _args())

    assert result["computable"] == 1
    assert result["positive_rows"] == 3
    assert result["negative_rows"] == 3
    assert result["gate"] == "partial_shortcut_risk"
    assert "option_dominance:RemoveUserCompromise:1.0000" in result["shortcut_flags"]


def test_missing_schema_holds_component():
    spec = {
        "source": "delta",
        "required_fields": {"mission_repair_edge_resolved", "edge_block_added"},
        "positive_fields": ("mission_repair_edge_resolved",),
    }

    result = analyze_component("mission_service_stability", spec, [{"edge_block_added": 1}], [], _args())

    assert result["computable"] == 0
    assert result["gate"] == "hold_missing_schema"
    assert result["missing_required_fields"] == "mission_repair_edge_resolved"


def test_summary_stays_partial_when_components_are_computable_but_no_passes():
    args = _args()
    component_rows = [
        {"component": "a", "computable": 1, "gate": "partial_shortcut_risk"},
        {"component": "b", "computable": 1, "gate": "partial_insufficient_label_support"},
        {"component": "c", "computable": 0, "gate": "hold_missing_schema"},
    ]

    summary = build_summary(args, [{}], [{}], component_rows)

    assert summary["computable_components"] == 2
    assert summary["pass_components"] == 0
    assert summary["mpbo_schema_coverage_gate"] == "partial_redesign_required_before_shortcut_audit"
    assert summary["runtime_integration_gate"] == "hold"
