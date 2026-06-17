from __future__ import annotations

from dataclasses import dataclass, replace

from cage4_eahmarl.envs.action_catalog import ActionCatalog, parse_action_label
from cage4_eahmarl.envs.entity_interface import (
    AgentEntity,
    EntityObservation,
    HostEntity,
    SubnetEntity,
    TrafficEdgeEntity,
)
from cage4_eahmarl.envs.m16_options import (
    M16OptionTarget,
    is_evidence_supported_option_target,
    is_mission_safe_option_target,
    map_option_target_to_action,
    option_target_from_action,
    option_targets_from_catalog,
)


@dataclass(frozen=True)
class _Preference:
    zone_priority: dict[str, float]

    def to_dict(self):
        return {"zone_priority": self.zone_priority}


def _catalog() -> ActionCatalog:
    actions = [
        parse_action_label("blue_agent_0", 0, "Sleep", True),
        parse_action_label("blue_agent_0", 1, "Monitor", True),
        parse_action_label("blue_agent_0", 2, "Analyse host_a", True),
        parse_action_label("blue_agent_0", 3, "Remove host_a", True),
        parse_action_label("blue_agent_0", 4, "Restore host_a", True),
        parse_action_label("blue_agent_0", 5, "DeployDecoy host_a", True),
        parse_action_label(
            "blue_agent_0",
            6,
            "AllowTrafficZone restricted_zone_a_subnet (10.0.0.0/24) <- admin_network_subnet (10.0.1.0/24)",
            True,
        ),
        parse_action_label(
            "blue_agent_0",
            7,
            "BlockTrafficZone restricted_zone_a_subnet (10.0.0.0/24) <- admin_network_subnet (10.0.1.0/24)",
            True,
        ),
    ]
    return ActionCatalog({"blue_agent_0": actions})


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
                host_id="host_a",
                subnet_id="admin_network_subnet",
                exists=True,
                malicious_process_alert=True,
                network_connection_alert=False,
            )
        ],
        traffic_edges=[
            TrafficEdgeEntity(
                src_subnet="admin_network_subnet",
                dst_subnet="restricted_zone_a_subnet",
                intended_allowed=True,
                currently_blocked=False,
                mission_critical=True,
            )
        ],
        preference=_Preference({"admin_network_subnet": 0.9, "restricted_zone_a_subnet": 0.9}),
        schema=None,
    )


def test_m16_option_target_from_action():
    action = parse_action_label("blue_agent_0", 2, "Analyse host_a", True)
    option_target = option_target_from_action(action)

    assert option_target.option == "InvestigateHost"
    assert option_target.target_kind == "host"
    assert option_target.target_entity == "host_a"


def test_m16_map_host_option_to_action():
    catalog = _catalog()
    mapped = map_option_target_to_action(
        "blue_agent_0",
        M16OptionTarget(option="RestoreCompromisedHost", target_kind="host", target_entity="host_a"),
        catalog,
        [True] * 8,
        entity_obs=_entity_obs(),
    )

    assert mapped.action_index == 4
    assert mapped.action.action_type == "Restore"
    assert not mapped.shield_intervened


def test_m16_map_traffic_option_accepts_reversed_catalog_direction():
    catalog = _catalog()
    mapped = map_option_target_to_action(
        "blue_agent_0",
        M16OptionTarget(
            option="AllowMissionTraffic",
            target_kind="traffic_edge",
            source_zone="admin_network_subnet",
            target_zone="restricted_zone_a_subnet",
        ),
        catalog,
        [True] * 8,
        entity_obs=_entity_obs(),
    )

    assert mapped.action_index == 6
    assert mapped.action.action_type == "AllowTrafficZone"


def test_m16_shield_blocks_mission_critical_required_traffic_block():
    catalog = _catalog()
    mapped = map_option_target_to_action(
        "blue_agent_0",
        M16OptionTarget(
            option="BlockRiskyTraffic",
            target_kind="traffic_edge",
            source_zone="admin_network_subnet",
            target_zone="restricted_zone_a_subnet",
        ),
        catalog,
        [True] * 8,
        entity_obs=_entity_obs(),
    )

    assert mapped.shield_intervened
    assert mapped.shield_reason == "mission_critical_required_traffic"
    assert mapped.action.action_type == "Monitor"


def test_m16_shield_rejects_unknown_host_target():
    safe, reason = is_mission_safe_option_target(
        M16OptionTarget(option="InvestigateHost", target_kind="host", target_entity="missing_host"),
        entity_obs=_entity_obs(),
    )

    assert not safe
    assert reason == "unknown_host_target"


def test_m16_option_targets_from_catalog_covers_valid_actions():
    catalog = _catalog()
    option_targets = option_targets_from_catalog("blue_agent_0", catalog)
    options = {item.option for item in option_targets}

    assert "InvestigateHost" in options
    assert "AllowMissionTraffic" in options
    assert "BlockRiskyTraffic" in options
    assert len(option_targets) == len(catalog.valid_actions("blue_agent_0"))


def test_m16_evidence_gate_requires_host_alert_for_remediation_options():
    entity_obs = _entity_obs()
    no_alert_obs = replace(
        entity_obs,
        hosts=[
            replace(
                entity_obs.hosts[0],
                malicious_process_alert=False,
                network_connection_alert=False,
            )
        ],
    )
    remove = M16OptionTarget(
        option="RemoveUserCompromise",
        target_kind="host",
        target_entity="host_a",
    )
    restore = M16OptionTarget(
        option="RestoreCompromisedHost",
        target_kind="host",
        target_entity="host_a",
    )

    assert is_evidence_supported_option_target(remove, entity_obs=entity_obs) == (True, "host_alert")
    assert is_evidence_supported_option_target(restore, entity_obs=entity_obs) == (True, "host_alert")
    assert is_evidence_supported_option_target(remove, entity_obs=no_alert_obs) == (False, "no_host_alert")
    assert is_evidence_supported_option_target(restore, entity_obs=no_alert_obs) == (False, "no_host_alert")


def test_m16_strict_evidence_gate_can_require_alert_for_investigate():
    entity_obs = _entity_obs()
    no_alert_obs = replace(
        entity_obs,
        hosts=[
            replace(
                entity_obs.hosts[0],
                malicious_process_alert=False,
                network_connection_alert=False,
            )
        ],
    )
    investigate = M16OptionTarget(
        option="InvestigateHost",
        target_kind="host",
        target_entity="host_a",
    )

    assert is_evidence_supported_option_target(investigate, entity_obs=no_alert_obs) == (True, "known_host")
    assert is_evidence_supported_option_target(
        investigate,
        entity_obs=no_alert_obs,
        investigate_requires_alert=True,
    ) == (False, "no_host_alert")
    assert is_evidence_supported_option_target(
        investigate,
        entity_obs=entity_obs,
        investigate_requires_alert=True,
    ) == (True, "known_host")


def test_m16_evidence_gate_filters_traffic_options_by_edge_state():
    entity_obs = _entity_obs()
    allow = M16OptionTarget(
        option="AllowMissionTraffic",
        target_kind="traffic_edge",
        source_zone="admin_network_subnet",
        target_zone="restricted_zone_a_subnet",
    )
    block = M16OptionTarget(
        option="BlockRiskyTraffic",
        target_kind="traffic_edge",
        source_zone="admin_network_subnet",
        target_zone="restricted_zone_a_subnet",
    )
    blocked_critical_obs = replace(
        entity_obs,
        traffic_edges=[replace(entity_obs.traffic_edges[0], currently_blocked=True)],
    )
    blockable_obs = replace(
        entity_obs,
        traffic_edges=[
            replace(
                entity_obs.traffic_edges[0],
                intended_allowed=False,
                currently_blocked=False,
                mission_critical=False,
            )
        ],
    )

    assert is_evidence_supported_option_target(allow, entity_obs=entity_obs) == (
        False,
        "no_blocked_mission_critical_edge",
    )
    assert is_evidence_supported_option_target(allow, entity_obs=blocked_critical_obs) == (
        True,
        "mission_critical_repair",
    )
    assert is_evidence_supported_option_target(block, entity_obs=entity_obs) == (
        False,
        "no_blockable_noncritical_edge",
    )
    assert is_evidence_supported_option_target(block, entity_obs=blockable_obs) == (
        True,
        "blockable_noncritical_edge",
    )
