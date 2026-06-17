from scripts.calibrate_relation_replacement_context_safety import (
    context_signature,
    leave_one_scenario_context_calibration,
    write_outputs,
)


def _row(scenario, safe, margin="0.02"):
    return {
        "scenario": scenario,
        "label": "v1",
        "episode": 0,
        "step": 1,
        "agent": "blue_agent_1",
        "intent_transition": "ControlTraffic->Stabilize",
        "action_type_transition": "AllowTrafficZone->Monitor",
        "candidate_intent_top1": "ControlTraffic",
        "candidate_intent_top2": "Stabilize",
        "candidate_tiebreak_applied": "True",
        "candidate_gate_active": "True",
        "has_host_relation": "False",
        "has_mission_relation": "False",
        "has_agent_relation": "False",
        "has_traffic_relation": "True",
        "has_traffic_safe_signal": "False",
        "has_traffic_safety_suppress_signal": "True",
        "candidate_minus_baseline_gate_bias": "0.05",
        "candidate_gate_traffic_safe": "0.0",
        "candidate_gate_traffic_unsafe": "1.0",
        "candidate_gate_host_score": "0.0",
        "candidate_gate_mission_score": "0.0",
        "candidate_gate_agent_score": "0.0",
        "candidate_intent_top1_margin": margin,
        "candidate_intent_prob_entropy": "1.77",
        "candidate_gate_intent_margin": "0.003",
        "candidate_minus_baseline_selection_score": "0.05",
        "traffic_action_introduced": "False",
        "traffic_action_removed": "True",
        "host_action_introduced": "False",
        "host_action_removed": "False",
        "replacement_safe_target": safe,
        "replacement_cost_target": "0.0" if safe else "25.0",
    }


def test_context_signature_bins_numeric_context():
    first_key, first_signature = context_signature(_row("default", 1, margin="0.02"))
    second_key, second_signature = context_signature(_row("default", 1, margin="0.08"))

    assert first_key != second_key
    assert "candidate_intent_top1_margin=<= 0.03" in first_signature
    assert "candidate_intent_top1_margin=> 0.06" in second_signature


def test_context_calibration_reports_ambiguous_signatures_and_over_suppression():
    rows = [
        _row("default", 0),
        _row("mission", 0),
        _row("unseen", 1),
    ]

    scored, summary, signatures, conflicts = leave_one_scenario_context_calibration(rows, risk_threshold=0.1)

    by_scenario = {row["scenario"]: row for row in summary}
    assert by_scenario["unseen"]["safe_suppressed_rows"] == 1
    assert by_scenario["unseen"]["signature_conflict_rows"] == 1
    assert conflicts[0]["unsafe_rows"] == 2
    assert conflicts[0]["safe_rows"] == 1
    assert any(row["global_signature_conflict"] for row in scored)
    assert signatures[0]["rows"] == 3


def test_context_calibration_writes_outputs(tmp_path):
    rows = [_row("default", 0), _row("unseen", 1)]
    scored, summary, signatures, conflicts = leave_one_scenario_context_calibration(rows, risk_threshold=0.1)
    out_dir = tmp_path / "context"

    write_outputs(out_dir, scored, summary, signatures, conflicts)

    assert (out_dir / "context_calibration_rows.csv").exists()
    assert (out_dir / "context_calibration_summary.csv").exists()
    assert (out_dir / "context_signature_risk.csv").exists()
    assert (out_dir / "context_signature_conflicts.csv").exists()
    assert "Context-Aware Relation Replacement-Safety Calibration" in (
        out_dir / "context_replacement_safety_calibration.md"
    ).read_text(encoding="utf-8")
