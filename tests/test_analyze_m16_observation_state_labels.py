import json

from scripts.analyze_m16_observation_state_labels import (
    build_group_summary,
    iter_observation_state_rows,
    proxy_consistent,
)


def _write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def _mapped(option, reason, obs_state, *, target="host_a", overridden=False, action_type=None):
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
    target_kind = obs_state.get("target_kind", "host")
    option_target = {"option": option, "target_kind": target_kind}
    if target_kind == "host":
        option_target["target_entity"] = target
    else:
        option_target["source_zone"] = obs_state.get("source_zone", "src")
        option_target["target_zone"] = obs_state.get("target_zone", "dst")
    return {
        "option_target": option_target,
        "action": {"action_type": action_type or ("Monitor" if option == "MonitorLocal" else "Analyse")},
        "selection": selection,
        "observation_state": obs_state,
    }


def test_proxy_consistency_checks_true_observation_state():
    assert proxy_consistent("host_alert", {"host_alert": True}) == 1
    assert proxy_consistent("host_alert", {"host_alert": False}) == 0
    assert proxy_consistent("no_blockable_noncritical_edge", {"blockable_noncritical_edge": False}) == 1
    assert proxy_consistent("blockable_noncritical_edge", {"blockable_noncritical_edge": False}) == 0


def test_iter_rows_uses_true_first_response_and_override_target(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    _write_jsonl(
        run_dir / "action_selection.jsonl",
        [
            {
                "episode": 0,
                "step": 0,
                "mapped_actions": {
                    "blue_agent_0": _mapped(
                        "RemoveUserCompromise",
                        "host_alert",
                        {"target_kind": "host", "target_entity": "host_a", "host_alert": True},
                        action_type="Remove",
                    )
                },
            },
            {
                "episode": 0,
                "step": 1,
                "mapped_actions": {
                    "blue_agent_0": _mapped(
                        "RestoreCompromisedHost",
                        "host_alert",
                        {"target_kind": "host", "target_entity": "host_a", "host_alert": True},
                        action_type="Restore",
                    )
                },
            },
            {
                "episode": 0,
                "step": 2,
                "mapped_actions": {
                    "blue_agent_0": _mapped(
                        "InvestigateHost",
                        "no_host_alert",
                        {"target_kind": "host", "target_entity": "host_b", "host_alert": False},
                        target="host_b",
                        overridden=True,
                        action_type="Monitor",
                    )
                },
            },
        ],
    )
    _write_jsonl(
        run_dir / "episode.jsonl",
        [
            {"episode": 0, "step": 0, "rewards": {"blue_agent_0": 0.0}},
            {"episode": 0, "step": 1, "rewards": {"blue_agent_0": -5.0}},
            {"episode": 0, "step": 2, "rewards": {"blue_agent_0": 0.0}},
        ],
    )

    rows = iter_observation_state_rows("r", run_dir, future_windows=(1, 2), primary_window=2)

    assert [row["true_event_family"] for row in rows] == [
        "true_alert_first_response",
        "true_repeated_alert_remediation",
        "true_no_alert_probe_suppressed_to_monitor",
    ]
    assert rows[2]["target_key"] == "host_b"
    assert rows[0]["proxy_consistent"] == 1


def test_group_summary_marks_stable_true_blockable_first_block():
    rows = [
        {
            "run_label": "r",
            "true_event_family": "true_blockable_blockrisk",
            "event_ordinal_bucket": "1",
            "selected_option": "BlockRiskyTraffic",
            "original_option": "BlockRiskyTraffic",
            "overridden": 0,
            "reward_t": 0.0,
            "future5_sum": 0.0,
            "outcome_label": "stable_zero",
            "evidence_reason": "blockable_noncritical_edge",
            "proxy_consistent": 1,
        }
        for _ in range(20)
    ]

    groups = build_group_summary(rows, primary_window=5, min_group_rows=20)

    assert groups[0]["stable_candidate"] == 1
    assert groups[0]["suppressor_candidate"] == 0

