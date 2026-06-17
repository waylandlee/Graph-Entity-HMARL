import json

from scripts.analyze_m16_observation_delta import (
    build_group_summary,
    classify_delta,
    iter_observation_delta_rows,
)


def _write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def _mapped(option, reason, delta, *, target_kind="host", action_type=None):
    option_target = {"option": option, "target_kind": target_kind}
    if target_kind == "host":
        option_target["target_entity"] = (delta.get("pre") or {}).get("target_entity", "host_a")
    else:
        pre = delta.get("pre") or {}
        option_target["source_zone"] = pre.get("source_zone", "src")
        option_target["target_zone"] = pre.get("target_zone", "dst")
    return {
        "option_target": option_target,
        "action": {"action_type": action_type or ("BlockTrafficZone" if target_kind == "traffic_edge" else "Remove")},
        "selection": {"selected_evidence_reason": reason},
        "observation_delta": delta,
    }


def test_classify_delta_marks_desired_block_and_remediation():
    assert classify_delta(
        "BlockRiskyTraffic",
        {"edge_block_added": True, "blockable_noncritical_edge_resolved": True},
    ) == ("desired_block", 1, 0, 0, 0)
    assert classify_delta(
        "RemoveUserCompromise",
        {"host_alert_cleared": True, "malicious_process_alert_cleared": True},
    ) == ("desired_remediation", 1, 0, 0, 0)


def test_classify_delta_marks_investigate_discovery_and_adverse():
    assert classify_delta("InvestigateHost", {"host_alert_appeared": True}) == ("discovery", 0, 1, 0, 0)
    assert classify_delta("BlockRiskyTraffic", {"mission_repair_edge_resolved": True}) == ("adverse", 0, 0, 1, 0)


def test_iter_rows_and_group_summary_aggregate_delta_rates(tmp_path):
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
                        "BlockRiskyTraffic",
                        "blockable_noncritical_edge",
                        {
                            "edge_block_added": True,
                            "blockable_noncritical_edge_resolved": True,
                            "pre": {
                                "target_kind": "traffic_edge",
                                "source_zone": "src",
                                "target_zone": "dst",
                            },
                            "post": {},
                        },
                        target_kind="traffic_edge",
                    )
                },
            },
            {
                "episode": 0,
                "step": 1,
                "mapped_actions": {
                    "blue_agent_0": _mapped(
                        "RemoveUserCompromise",
                        "host_alert",
                        {
                            "host_alert_cleared": True,
                            "network_connection_alert_cleared": True,
                            "pre": {"target_kind": "host", "target_entity": "host_a"},
                            "post": {},
                        },
                    )
                },
            },
        ],
    )
    _write_jsonl(
        run_dir / "episode.jsonl",
        [
            {"episode": 0, "step": 0, "rewards": {"blue_agent_0": 0.0}},
            {"episode": 0, "step": 1, "rewards": {"blue_agent_0": -1.0}},
        ],
    )

    rows = iter_observation_delta_rows("r", run_dir, future_windows=(1, 2), primary_window=2)
    groups = build_group_summary(rows, primary_window=2)

    assert [row["delta_label"] for row in rows] == ["desired_block", "desired_remediation"]
    assert rows[0]["target_key"] == "src->dst"
    assert rows[1]["network_connection_alert_cleared"] == 1
    assert len(groups) == 2
    assert all(group["desired_delta_rate"] == 1.0 for group in groups)
