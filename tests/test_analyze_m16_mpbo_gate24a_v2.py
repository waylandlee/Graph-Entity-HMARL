from scripts.analyze_m16_mpbo_gate24a_v2 import audit_candidate, build_summary


def _args():
    return type(
        "Args",
        (),
        {
            "label": "unit",
            "delta_diagnostic": [("seed_a", "delta_a"), ("seed_b", "delta_b"), ("seed_c", "delta_c")],
            "state_diagnostic": [("state_a", "state_a")],
            "min_positive_rows": 15,
            "min_negative_rows": 6,
            "min_positive_run_labels": 3,
            "min_positive_agents": 3,
            "min_positive_targets": 3,
            "max_top_target_rate": 0.35,
            "max_top_option_rate": 0.8,
            "min_leave_seed_passes": 3,
            "min_leave_agent_passes": 3,
            "min_future5_gap": 0.5,
        },
    )()


def test_clean_candidate_can_pass_gate24a_v2():
    positives = []
    for idx in range(15):
        positives.append(
            {
                "diagnostic_label": f"seed_{idx % 3}",
                "agent": f"blue_agent_{idx % 3}",
                "target_key": f"host_{idx % 5}",
                "selected_option": "MonitorLocal" if idx % 2 == 0 else "InvestigateHost",
                "evidence_reason": "none" if idx % 2 == 0 else "no_host_alert",
                "future5_sum": 1.0,
                "future5_bad": 0,
            }
        )
    negatives = [
        {
            "diagnostic_label": f"seed_{idx % 3}",
            "agent": f"blue_agent_{idx % 3}",
            "target_key": f"host_neg_{idx}",
            "selected_option": "RemoveUserCompromise",
            "evidence_reason": "host_alert",
            "future5_sum": -1.0,
            "future5_bad": 1,
        }
        for idx in range(6)
    ]

    result = audit_candidate("mission_safe_nonnegative_window", "delta", positives + negatives, _args())

    assert result["positive_rows"] == 15
    assert result["negative_rows"] == 6
    assert result["leave_seed_passes"] == 3
    assert result["leave_agent_passes"] == 3
    assert result["future5_gap"] == 2.0
    assert result["gate_reasons"] == ""
    assert result["gate"] == "pass_to_gate24b_shortcut_leakage_audit"


def test_coverage_and_future5_issues_make_candidate_partial_not_pass():
    rows = []
    for idx in range(15):
        rows.append(
            {
                "diagnostic_label": f"seed_{idx % 3}",
                "agent": f"blue_agent_{idx % 3}",
                "target_key": "host_concentrated",
                "selected_option": "MonitorLocal",
                "evidence_reason": "none",
                "future5_sum": 0.0,
                "future5_bad": 0,
            }
        )
    for idx in range(6):
        rows.append(
            {
                "diagnostic_label": f"seed_{idx % 3}",
                "agent": f"blue_agent_{idx % 3}",
                "target_key": f"host_neg_{idx}",
                "selected_option": "RemoveUserCompromise",
                "evidence_reason": "host_alert",
                "future5_sum": -0.1,
                "future5_bad": 1,
            }
        )

    result = audit_candidate("mission_safe_nonnegative_window", "delta", rows, _args())

    assert result["gate"] == "partial_needs_v2_refinement"
    assert "insufficient_positive_targets" in result["gate_reasons"]
    assert "top_target_concentration" in result["gate_reasons"]
    assert "top_option_concentration" in result["gate_reasons"]
    assert "weak_future5_separation" in result["gate_reasons"]


def test_summary_never_authorizes_runtime_training_or_large_eval():
    args = _args()
    candidate_rows = [
        {"candidate": "mission_safe_nonnegative_window", "gate": "pass_to_gate24b_shortcut_leakage_audit"},
        {"candidate": "coordination_diversity_proxy", "gate": "partial_needs_v2_refinement"},
    ]

    summary = build_summary(args, [{}], [{}], candidate_rows)

    assert summary["mpbo_gate24a_v2_gate"] == "pass_to_gate24b_for_selected_candidates"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"
    assert summary["large_evaluation_gate"] == "hold"
