import csv

from scripts.calibrate_relation_replacement_safety import (
    leave_one_scenario_calibration,
    load_targets,
    transition_risk_rows,
    write_outputs,
)


def _row(scenario, safe, cost=0.0):
    return {
        "scenario": scenario,
        "label": "v1",
        "episode": 0,
        "step": 1,
        "agent": "blue_agent_1",
        "intent_transition": "ControlTraffic->Stabilize",
        "action_type_transition": "AllowTrafficZone->Monitor",
        "replacement_safe_target": safe,
        "replacement_cost_target": cost,
    }


def test_leave_one_scenario_calibration_catches_harmful_and_flags_over_suppression():
    rows = [
        _row("default", 0, 25.0),
        _row("mission", 0, 25.0),
        _row("unseen", 1, 0.0),
    ]

    scored, summary = leave_one_scenario_calibration(rows, risk_threshold=0.1)

    by_scenario = {row["scenario"]: row for row in summary}
    assert by_scenario["default"]["harmful_caught_rows"] == 1
    assert by_scenario["mission"]["harmful_caught_rows"] == 1
    assert by_scenario["unseen"]["safe_suppressed_rows"] == 1
    assert by_scenario["unseen"]["reading"] == "over_suppresses_safe_holdout"
    assert all(row["predicted_unsafe"] for row in scored)


def test_transition_risk_rows_and_outputs(tmp_path):
    rows = [_row("default", 0, 25.0), _row("unseen", 1, 0.0)]
    scored, summary = leave_one_scenario_calibration(rows, risk_threshold=0.1)
    transitions = transition_risk_rows(rows)
    out_dir = tmp_path / "calibration"

    write_outputs(out_dir, scored, summary, transitions)

    assert transitions[0]["rows"] == 2
    assert transitions[0]["unsafe_rows"] == 1
    assert (out_dir / "calibration_rows.csv").exists()
    assert (out_dir / "calibration_summary.csv").exists()
    assert (out_dir / "calibrated_transition_risk.csv").exists()
    assert "Relation Replacement-Safety Calibration" in (
        out_dir / "replacement_safety_calibration.md"
    ).read_text(encoding="utf-8")


def test_load_targets_adds_scenario_label(tmp_path):
    path = tmp_path / "targets.csv"
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(_row("default", 1)))
        writer.writeheader()
        writer.writerow(_row("ignored", 1))

    rows = load_targets("default", path)

    assert rows[0]["scenario"] == "default"
