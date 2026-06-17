import csv

from scripts.analyze_m16_delta_label_quality import build_group_summary, load_delta_rows


FIELDS = [
    "run_label",
    "run_id",
    "episode",
    "step",
    "agent",
    "target_key",
    "target_kind",
    "selected_option",
    "selected_action_type",
    "evidence_reason",
    "delta_label",
    "desired_delta",
    "discovery_delta",
    "adverse_delta",
    "neutral_delta",
    "reward_t",
    "future5_sum",
    "future5_bad",
    "edge_block_added",
    "host_alert_cleared",
]


def _write_rows(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def _row(option, reason, label, *, run_id="run_a", episode=0, agent="blue_agent_0", target="target_a"):
    desired = int(label.startswith("desired"))
    neutral = int(label == "neutral")
    discovery = int(label == "discovery")
    return {
        "run_label": "base",
        "run_id": run_id,
        "episode": episode,
        "step": 0,
        "agent": agent,
        "target_key": target,
        "target_kind": "host" if option != "BlockRiskyTraffic" else "traffic_edge",
        "selected_option": option,
        "selected_action_type": "Remove" if option == "RemoveUserCompromise" else "BlockTrafficZone",
        "evidence_reason": reason,
        "delta_label": label,
        "desired_delta": desired,
        "discovery_delta": discovery,
        "adverse_delta": 0,
        "neutral_delta": neutral,
        "reward_t": 0.0,
        "future5_sum": 0.0,
        "future5_bad": 0,
        "edge_block_added": int(label == "desired_block"),
        "host_alert_cleared": int(label == "desired_remediation"),
    }


def test_single_run_clean_groups_are_local_not_promotable(tmp_path):
    diag = tmp_path / "diag"
    diag.mkdir()
    rows = [
        _row("RemoveUserCompromise", "host_alert", "desired_remediation")
        for _ in range(20)
    ] + [
        _row("BlockRiskyTraffic", "no_blockable_noncritical_edge", "neutral", target=f"edge_{idx}")
        for idx in range(20)
    ]
    _write_rows(diag / "m16_observation_delta_rows.csv", rows)

    loaded = load_delta_rows("d", diag)
    groups = build_group_summary(
        loaded,
        feature_sets=("option_reason",),
        min_group_rows=20,
        clean_rate_threshold=0.95,
        max_opposite_rate=0.05,
        min_runs_for_promote=2,
        min_episodes_for_promote=2,
    )

    candidates = [row for row in groups if row["candidate_type"] != "none"]
    assert {row["candidate_type"] for row in candidates} == {"positive", "negative"}
    assert all(row["local_candidate"] == 1 for row in candidates)
    assert all(row["promotable_candidate"] == 0 for row in candidates)
    assert all("insufficient_run_support" in row["gate_reasons"] for row in candidates)


def test_cross_run_clean_positive_and_negative_are_promotable(tmp_path):
    diag = tmp_path / "diag"
    diag.mkdir()
    rows = []
    for idx in range(10):
        rows.append(_row("RemoveUserCompromise", "host_alert", "desired_remediation", run_id="run_a", episode=0))
        rows.append(_row("RemoveUserCompromise", "host_alert", "desired_remediation", run_id="run_b", episode=1))
        rows.append(_row("BlockRiskyTraffic", "no_blockable_noncritical_edge", "neutral", run_id="run_a", episode=0))
        rows.append(_row("BlockRiskyTraffic", "no_blockable_noncritical_edge", "neutral", run_id="run_b", episode=1))
    _write_rows(diag / "m16_observation_delta_rows.csv", rows)

    loaded = load_delta_rows("d", diag)
    groups = build_group_summary(
        loaded,
        feature_sets=("option_reason",),
        min_group_rows=20,
        clean_rate_threshold=0.95,
        max_opposite_rate=0.05,
        min_runs_for_promote=2,
        min_episodes_for_promote=2,
    )

    candidates = [row for row in groups if row["candidate_type"] != "none"]
    assert {row["candidate_type"] for row in candidates} == {"positive", "negative"}
    assert all(row["promotable_candidate"] == 1 for row in candidates)
