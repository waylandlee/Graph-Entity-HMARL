from scripts.analyze_m16_delta_family_transfer import (
    assign_families,
    build_transfer_metrics,
)


def _row(family_group, label, *, run="run_a", agent="blue_agent_0"):
    option, reason = family_group.split("|", 1)
    return {
        "diagnostic_label": run,
        "run_id": run,
        "episode": 0,
        "step": 0,
        "agent": agent,
        "target_key": "target",
        "target_kind": "traffic_edge" if option == "BlockRiskyTraffic" else "host",
        "selected_option": option,
        "selected_action_type": "BlockTrafficZone" if option == "BlockRiskyTraffic" else "Analyse",
        "evidence_reason": reason,
        "label": label,
        "label_name": "positive" if label else "negative",
        "label_group": family_group,
    }


def test_assign_families_separates_known_and_unknown_groups():
    rows = [
        _row("RemoveUserCompromise|host_alert", 1),
        _row("InvestigateHost|no_host_alert", 0),
        _row("Other|unknown", 0),
    ]
    families, unknown = assign_families(
        rows,
        {
            "host": (
                "RemoveUserCompromise|host_alert",
                "InvestigateHost|no_host_alert",
            )
        },
    )

    assert len(families["host"]) == 2
    assert len(unknown) == 1


def test_family_transfer_audit_exposes_unseen_reason_gap():
    rows = []
    for idx in range(8):
        rows.append(_row("RemoveUserCompromise|host_alert", 1, agent=f"blue_agent_{idx % 2}"))
        rows.append(_row("InvestigateHost|no_host_alert", 0, agent=f"blue_agent_{idx % 2}"))
        rows.append(_row("BlockRiskyTraffic|blockable_noncritical_edge", 1, agent=f"blue_agent_{idx % 2}"))
        rows.append(_row("BlockRiskyTraffic|no_blockable_noncritical_edge", 0, agent=f"blue_agent_{idx % 2}"))
    families, _ = assign_families(
        rows,
        {
            "host": (
                "RemoveUserCompromise|host_alert",
                "InvestigateHost|no_host_alert",
            ),
            "traffic": (
                "BlockRiskyTraffic|blockable_noncritical_edge",
                "BlockRiskyTraffic|no_blockable_noncritical_edge",
            ),
        },
    )

    metrics = build_transfer_metrics(
        families,
        feature_sets=("reason_only",),
        epochs=200,
        lr=0.5,
        l2=0.001,
        threshold=0.5,
    )
    logistic = [row for row in metrics if row["method"] == "logistic_auxiliary_head"]

    assert len(logistic) == 2
    assert all(float(row["test_unseen_feature_value_rate"]) == 1.0 for row in logistic)
    assert all(float(row["f1_positive"]) < 1.0 for row in logistic)
