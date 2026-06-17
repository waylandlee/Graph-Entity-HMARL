from __future__ import annotations

from scripts.train_m16_bc import _observation_delta


def test_observation_delta_marks_host_alert_clearance():
    delta = _observation_delta(
        {
            "host_alert": True,
            "malicious_process_alert": True,
            "network_connection_alert": False,
        },
        {
            "host_alert": False,
            "malicious_process_alert": False,
            "network_connection_alert": False,
        },
    )

    assert delta["host_alert_cleared"] is True
    assert delta["host_alert_appeared"] is False
    assert delta["malicious_process_alert_cleared"] is True


def test_observation_delta_marks_edge_resolution():
    delta = _observation_delta(
        {
            "currently_blocked": False,
            "blockable_noncritical_edge": True,
            "mission_repair_edge": False,
        },
        {
            "currently_blocked": True,
            "blockable_noncritical_edge": False,
            "mission_repair_edge": False,
        },
    )

    assert delta["edge_block_added"] is True
    assert delta["blockable_noncritical_edge_resolved"] is True
    assert delta["mission_repair_edge_resolved"] is False
