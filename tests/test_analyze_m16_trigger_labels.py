import json

from scripts.analyze_m16_trigger_labels import build_group_summary, iter_trigger_rows, trigger_family


def _write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def _mapped(option, *, reason, target="host_a", overridden=False):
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
        "action": {"action_type": "Monitor" if option == "MonitorLocal" else "Analyse"},
        "selection": selection,
    }


def test_trigger_family_names_core_m16_cases():
    assert trigger_family("InvestigateHost", "no_host_alert") == "no_alert_investigate"
    assert trigger_family("RemoveUserCompromise", "host_alert") == "host_alert_remove"
    assert trigger_family("BlockRiskyTraffic", "no_blockable_noncritical_edge") == "no_blockable_blockrisk"


def test_iter_trigger_rows_tracks_ordinals_and_future_labels(tmp_path):
    run_dir = tmp_path / "run"
    run_dir.mkdir()
    _write_jsonl(
        run_dir / "action_selection.jsonl",
        [
            {
                "episode": 0,
                "step": 0,
                "mapped_actions": {"blue_agent_0": _mapped("InvestigateHost", reason="no_host_alert")},
            },
            {
                "episode": 0,
                "step": 1,
                "mapped_actions": {
                    "blue_agent_0": _mapped("InvestigateHost", reason="no_host_alert", overridden=True)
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

    rows = iter_trigger_rows("candidate", run_dir, future_windows=(1, 2), primary_window=2)

    assert [row["ordinal"] for row in rows] == [1, 2]
    assert rows[0]["trigger_family"] == "no_alert_investigate"
    assert rows[0]["future2_sum"] == -5.0
    assert rows[0]["suppress_label"] == 1
    assert rows[1]["overridden"] == 1
    assert rows[1]["selected_option"] == "MonitorLocal"
    assert rows[1]["original_option"] == "InvestigateHost"


def test_group_summary_marks_suppressor_candidate():
    rows = [
        {
            "run_label": "r",
            "trigger_family": "no_alert_investigate",
            "ordinal_bucket": "51-100",
            "overridden": 0,
            "agent": f"agent_{idx % 2}",
            "target_key": f"host_{idx % 3}",
            "selected_option": "InvestigateHost",
            "original_option": "InvestigateHost",
            "reward_t": -1.0,
            "future5_sum": -3.0,
        }
        for idx in range(25)
    ]

    groups = build_group_summary(rows, primary_window=5, min_group_rows=20, bad_rate_threshold=0.8)

    assert len(groups) == 1
    assert groups[0]["suppressor_candidate"] == 1
    assert groups[0]["keep_candidate"] == 0
