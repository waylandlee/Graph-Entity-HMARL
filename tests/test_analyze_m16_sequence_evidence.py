import json

from scripts.analyze_m16_sequence_evidence import (
    build_group_summary,
    classify_event,
    iter_sequence_rows,
)


def _write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def _mapped(option, *, reason, action_type=None, target="host_a", overridden=False):
    selection = {"selected_evidence_reason": reason}
    if overridden:
        selection.update(
            {
                "trigger_budget_overridden": True,
                "trigger_budget_original_option": "InvestigateHost",
                "trigger_budget_original_target": target,
            }
        )
        option = "MonitorLocal"
    return {
        "option_target": {"option": option, "target_entity": target},
        "action": {"action_type": action_type or ("Monitor" if option == "MonitorLocal" else "Analyse")},
        "selection": selection,
    }


def test_classify_event_names_core_sequence_cases():
    assert (
        classify_event(
            original_option="InvestigateHost",
            selected_option="MonitorLocal",
            selected_action_type="Monitor",
            evidence_reason="no_host_alert",
            overridden=True,
        )
        == "no_alert_probe_suppressed_to_monitor"
    )
    assert (
        classify_event(
            original_option="RemoveUserCompromise",
            selected_option="RemoveUserCompromise",
            selected_action_type="Remove",
            evidence_reason="host_alert",
            overridden=False,
        )
        == "host_alert_remediation"
    )
    assert (
        classify_event(
            original_option="BlockRiskyTraffic",
            selected_option="BlockRiskyTraffic",
            selected_action_type="BlockTrafficZone",
            evidence_reason="blockable_noncritical_edge",
            overridden=False,
        )
        == "blockable_blockrisk"
    )


def test_iter_sequence_rows_marks_first_response_and_repeated_remediation(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    _write_jsonl(
        run_dir / "action_selection.jsonl",
        [
            {
                "episode": 0,
                "step": 0,
                "mapped_actions": {
                    "blue_agent_0": _mapped("RemoveUserCompromise", reason="host_alert", action_type="Remove")
                },
            },
            {
                "episode": 0,
                "step": 1,
                "mapped_actions": {
                    "blue_agent_0": _mapped("RestoreCompromisedHost", reason="host_alert", action_type="Restore")
                },
            },
        ],
    )
    _write_jsonl(
        run_dir / "episode.jsonl",
        [
            {"episode": 0, "step": 0, "rewards": {"blue_agent_0": 0.0}},
            {"episode": 0, "step": 1, "rewards": {"blue_agent_0": -5.0}},
        ],
    )

    rows = iter_sequence_rows("r", run_dir, future_windows=(1, 2), primary_window=2)

    assert [row["event_family"] for row in rows] == [
        "alert_onset_first_response",
        "repeated_host_alert_remediation",
    ]
    assert rows[0]["host_alert_seen_before"] == 0
    assert rows[1]["host_alert_seen_before"] == 1
    assert rows[0]["future2_sum"] == -5.0
    assert rows[0]["outcome_label"] == "future_bad"
    assert rows[1]["remediation_ordinal"] == 2


def test_group_summary_marks_stable_suppressed_monitor_candidate():
    rows = [
        {
            "run_label": "candidate",
            "event_family": "no_alert_probe_suppressed_to_monitor",
            "event_ordinal_bucket": "1",
            "selected_option": "MonitorLocal",
            "original_option": "InvestigateHost",
            "overridden": 1,
            "agent": f"agent_{idx % 2}",
            "target_key": f"host_{idx % 3}",
            "reward_t": 0.0,
            "future5_sum": 0.0,
            "outcome_label": "stable_zero",
            "evidence_reason": "no_host_alert",
        }
        for idx in range(20)
    ]

    groups = build_group_summary(
        rows,
        primary_window=5,
        min_group_rows=20,
        clean_rate_threshold=0.8,
        max_opposite_rate=0.1,
    )

    assert len(groups) == 1
    assert groups[0]["stable_candidate"] == 1
    assert groups[0]["suppressor_candidate"] == 0
