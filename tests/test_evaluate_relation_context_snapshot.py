from types import SimpleNamespace

from scripts.evaluate import _entity_state_snapshot, _relation_context_snapshot


def test_relation_context_snapshot_summarizes_entity_context():
    context = {
        "agent_responsible_subnets": ["subnet_a"],
        "node_metadata_by_id": {
            "host_0": {
                "node_type": "host",
                "local_id": "host_0",
                "alert_sum": 2.0,
            },
            "host_1": {
                "node_type": "host",
                "local_id": "host_1",
                "alert_sum": 0.0,
            },
            "subnet_a": {
                "node_type": "subnet",
                "local_id": "subnet_a",
                "alert_count": 3.0,
                "blocked_mean": 0.5,
                "comms_policy_blocked_mean": 0.25,
                "mission_priority": 0.95,
            },
            "subnet_b": {
                "node_type": "subnet",
                "local_id": "subnet_b",
                "alert_count": 1.0,
                "blocked_mean": 0.1,
                "comms_policy_blocked_mean": 0.0,
                "mission_priority": 0.4,
            },
        },
        "traffic_relations": [
            {
                "src_subnet": "subnet_a",
                "dst_subnet": "subnet_b",
                "currently_blocked": True,
                "intended_allowed": True,
                "mission_critical": True,
            },
            {
                "src_subnet": "subnet_b",
                "dst_subnet": "subnet_a",
                "currently_blocked": True,
                "intended_allowed": False,
                "mission_critical": False,
            },
            {
                "src_subnet": "subnet_a",
                "dst_subnet": "subnet_b",
                "currently_blocked": True,
                "intended_allowed": True,
                "mission_critical": True,
                "active": False,
            },
        ],
    }

    snapshot = _relation_context_snapshot(context)

    assert snapshot["host_count"] == 2
    assert snapshot["host_alert_count"] == 1
    assert snapshot["host_alert_sum"] == 2.0
    assert snapshot["subnet_alert_count_sum"] == 4.0
    assert snapshot["subnet_blocked_mean_max"] == 0.5
    assert snapshot["subnet_policy_blocked_mean_max"] == 0.25
    assert snapshot["mission_priority_max"] == 0.95
    assert snapshot["mission_critical_subnet_count"] == 1
    assert snapshot["responsible_subnet_count"] == 1
    assert snapshot["responsible_subnet_priority_max"] == 0.95
    assert snapshot["responsible_blocked_traffic_count"] == 2
    assert snapshot["responsible_intended_allowed_blocked_traffic_count"] == 1
    assert snapshot["traffic_relation_count"] == 2
    assert snapshot["traffic_currently_blocked_count"] == 2
    assert snapshot["traffic_intended_allowed_blocked_count"] == 1
    assert snapshot["traffic_mission_critical_count"] == 1
    assert snapshot["traffic_critical_blocked_count"] == 1


def test_entity_state_snapshot_summarizes_phase_responsibility_and_alerts():
    entity = SimpleNamespace(
        agent=SimpleNamespace(
            agent_id="blue_agent_2",
            mission_phase=1,
            responsible_subnets=["restricted_zone_b_subnet"],
            message_bits=[1, 0, 1],
        ),
        preference=SimpleNamespace(
            mission_phase=2,
            original_mission_phase=1,
            zone_priority={"restricted_zone_b_subnet": 1.0, "public_access_zone_subnet": 0.35},
        ),
        subnets=[
            SimpleNamespace(
                subnet_id="restricted_zone_b_subnet",
                owned_by_agent=True,
                mission_priority=1.0,
            ),
            SimpleNamespace(
                subnet_id="public_access_zone_subnet",
                owned_by_agent=False,
                mission_priority=0.35,
            ),
        ],
        hosts=[
            SimpleNamespace(
                subnet_id="restricted_zone_b_subnet",
                malicious_process_alert=True,
                network_connection_alert=False,
            ),
            SimpleNamespace(
                subnet_id="public_access_zone_subnet",
                malicious_process_alert=True,
                network_connection_alert=True,
            ),
        ],
        traffic_edges=[
            SimpleNamespace(
                src_subnet="restricted_zone_b_subnet",
                dst_subnet="public_access_zone_subnet",
                intended_allowed=True,
                currently_blocked=True,
                mission_critical=True,
            ),
            SimpleNamespace(
                src_subnet="public_access_zone_subnet",
                dst_subnet="restricted_zone_b_subnet",
                intended_allowed=False,
                currently_blocked=True,
                mission_critical=False,
            ),
        ],
    )

    snapshot = _entity_state_snapshot(entity)

    assert snapshot["agent_id"] == "blue_agent_2"
    assert snapshot["mission_phase"] == 1
    assert snapshot["preference_mission_phase"] == 2
    assert snapshot["original_mission_phase"] == 1
    assert snapshot["message_sum"] == 2
    assert snapshot["responsible_subnet_count"] == 1
    assert snapshot["responsible_subnet_priority_max"] == 1.0
    assert snapshot["responsible_high_priority_subnet_count"] == 1
    assert snapshot["host_alert_count"] == 2
    assert snapshot["host_alert_sum"] == 3
    assert snapshot["responsible_host_alert_sum"] == 1
    assert snapshot["traffic_currently_blocked_count"] == 2
    assert snapshot["responsible_blocked_traffic_count"] == 2
    assert snapshot["responsible_intended_allowed_blocked_traffic_count"] == 1
