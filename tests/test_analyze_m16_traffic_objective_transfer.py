from scripts.analyze_m16_traffic_objective_transfer import (
    build_profiles,
    build_summary,
    build_transfer_rows,
)


def _row(agent, target, positive, *, run="run_a", episode=0):
    return {
        "diagnostic_label": run,
        "run_id": run,
        "episode": episode,
        "agent": agent,
        "target_key": target,
        "target_kind": "traffic_edge",
        "evidence_reason": "blockable_noncritical_edge" if positive else "no_blockable_noncritical_edge",
        "delta_label": "desired_block" if positive else "neutral",
        "blockable_noncritical_edge_resolved": int(positive),
        "traffic_objective": int(positive),
        "reward_t": -1.0,
        "future5_sum": -2.0,
        "future20_sum": -5.0,
    }


def test_leave_agent_out_flags_rate_gap_and_low_positive_support():
    rows = []
    for idx in range(30):
        rows.append(_row("blue_agent_0", f"edge_a_{idx}", False, run="run_a", episode=0))
        rows.append(_row("blue_agent_1", f"edge_b_{idx}", True, run="run_b", episode=1))
    transfers = build_transfer_rows(
        rows,
        split_type="leave_agent_out",
        field="agent",
        min_heldout_rows=20,
        min_heldout_positives=5,
        max_rate_gap=0.25,
    )

    heldout_zero = next(row for row in transfers if row["heldout_value"] == "blue_agent_0")
    heldout_positive = next(row for row in transfers if row["heldout_value"] == "blue_agent_1")

    assert heldout_zero["passes_rate_stability"] == 0
    assert "insufficient_heldout_positives" in heldout_zero["gate_reasons"]
    assert "rate_gap_too_large" in heldout_zero["gate_reasons"]
    assert heldout_positive["passes_rate_stability"] == 0
    assert "rate_gap_too_large" in heldout_positive["gate_reasons"]


def test_summary_requires_agent_and_target_transfer_support():
    rows = []
    for idx in range(30):
        rows.append(_row("blue_agent_0", f"edge_shared_{idx}", idx % 2 == 0, run="run_a", episode=0))
        rows.append(_row("blue_agent_1", f"edge_shared_{idx}", idx % 2 == 0, run="run_b", episode=1))
    profiles = []
    for group_field in ("agent", "target_key"):
        profiles.extend(build_profiles(rows, group_field))
    transfers = []
    transfers.extend(
        build_transfer_rows(
            rows,
            split_type="leave_agent_out",
            field="agent",
            min_heldout_rows=20,
            min_heldout_positives=5,
            max_rate_gap=0.25,
        )
    )
    transfers.extend(
        build_transfer_rows(
            rows,
            split_type="leave_target_out",
            field="target_key",
            min_heldout_rows=2,
            min_heldout_positives=1,
            max_rate_gap=0.75,
        )
    )
    args = type(
        "Args",
        (),
        {
            "label": "unit",
            "diagnostic": [("unit", "diag")],
            "objective": "blockable_noncritical_edge_resolved",
            "min_heldout_rows": 20,
            "min_heldout_positives": 5,
        },
    )()

    summary = build_summary(args, rows, rows, profiles, transfers)

    assert summary["agent_transfer_passes"] == 2
    assert summary["target_transfer_passes"] >= 2
    assert summary["traffic_objective_transfer_gate"] == "candidate_for_next_small_objective_gate"
