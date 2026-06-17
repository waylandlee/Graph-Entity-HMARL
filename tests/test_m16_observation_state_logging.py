from __future__ import annotations

from dataclasses import dataclass

from cage4_eahmarl.envs.entity_interface import (
    AgentEntity,
    EntityObservation,
    HostEntity,
    SubnetEntity,
    TrafficEdgeEntity,
)
from cage4_eahmarl.envs.m16_options import M16OptionTarget
from scripts.train_m16_bc import _target_observation_state


@dataclass(frozen=True)
class _Preference:
    zone_priority: dict[str, float]

    def to_dict(self):
        return {"zone_priority": self.zone_priority}


def _entity_obs() -> EntityObservation:
    return EntityObservation(
        agent=AgentEntity(
            agent_id="blue_agent_0",
            responsible_subnets=["admin_network_subnet"],
            mission_phase=1,
            message_bits=[],
        ),
        subnets=[
            SubnetEntity(
                subnet_id="admin_network_subnet",
                owned_by_agent=True,
                is_blocked_vector=[],
                comms_policy_vector=[],
                mission_priority=0.9,
            )
        ],
        hosts=[
            HostEntity(
                host_id="host_alerted",
                subnet_id="admin_network_subnet",
                exists=True,
                malicious_process_alert=True,
                network_connection_alert=False,
            ),
            HostEntity(
                host_id="host_clear",
                subnet_id="admin_network_subnet",
                exists=True,
                malicious_process_alert=False,
                network_connection_alert=False,
            ),
        ],
        traffic_edges=[
            TrafficEdgeEntity(
                src_subnet="admin_network_subnet",
                dst_subnet="internet_subnet",
                intended_allowed=False,
                currently_blocked=False,
                mission_critical=False,
            )
        ],
        preference=_Preference({"admin_network_subnet": 0.9, "internet_subnet": 0.1}),
        schema=None,
    )


def test_target_observation_state_logs_host_alert_bits():
    state = _target_observation_state(
        _entity_obs(),
        M16OptionTarget(option="RemoveUserCompromise", target_kind="host", target_entity="host_alerted"),
    )

    assert state["target_known"] is True
    assert state["host_alert"] is True
    assert state["malicious_process_alert"] is True
    assert state["network_connection_alert"] is False
    assert state["alerted_host_count"] == 1


def test_target_observation_state_uses_original_override_target():
    state = _target_observation_state(
        _entity_obs(),
        M16OptionTarget(option="MonitorLocal"),
        {
            "trigger_budget_original_option": "InvestigateHost",
            "trigger_budget_original_target": "host_clear",
        },
    )

    assert state["target_kind"] == "host"
    assert state["target_entity"] == "host_clear"
    assert state["target_known"] is True
    assert state["host_alert"] is False


def test_target_observation_state_logs_traffic_edge_bits():
    state = _target_observation_state(
        _entity_obs(),
        M16OptionTarget(
            option="BlockRiskyTraffic",
            target_kind="traffic_edge",
            source_zone="internet_subnet",
            target_zone="admin_network_subnet",
        ),
    )

    assert state["edge_known"] is True
    assert state["blockable_noncritical_edge"] is True
    assert state["mission_repair_edge"] is False
