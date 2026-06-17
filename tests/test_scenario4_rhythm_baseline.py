from cage4_eahmarl.agents.scenario4_rhythm_baseline import Scenario4RhythmBaseline, Scenario4RhythmConfig
from cage4_eahmarl.envs.action_catalog import ActionCatalog, StructuredAction
from cage4_eahmarl.envs.entity_interface import AgentEntity, EntityObservation, HostEntity, SubnetEntity, TrafficEdgeEntity
from cage4_eahmarl.envs.preferences import build_preference


def _catalog() -> ActionCatalog:
    return ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction("blue_agent_0", 1, "Monitor", "Monitor"),
                StructuredAction("blue_agent_0", 2, "Analyse restricted_zone_a_subnet_server_host_0", "Analyse", "host", "restricted_zone_a_subnet_server_host_0"),
                StructuredAction("blue_agent_0", 3, "Remove restricted_zone_a_subnet_server_host_0", "Remove", "host", "restricted_zone_a_subnet_server_host_0"),
                StructuredAction("blue_agent_0", 4, "Restore restricted_zone_a_subnet_server_host_0", "Restore", "host", "restricted_zone_a_subnet_server_host_0"),
                StructuredAction(
                    "blue_agent_0",
                    5,
                    "AllowTrafficZone restricted_zone_a_subnet <- operational_zone_a_subnet",
                    "AllowTrafficZone",
                    "traffic_edge",
                    "operational_zone_a_subnet->restricted_zone_a_subnet",
                    "operational_zone_a_subnet",
                    "restricted_zone_a_subnet",
                ),
                StructuredAction(
                    "blue_agent_0",
                    6,
                    "BlockTrafficZone public_access_zone_subnet <- contractor_network_subnet",
                    "BlockTrafficZone",
                    "traffic_edge",
                    "contractor_network_subnet->public_access_zone_subnet",
                    "contractor_network_subnet",
                    "public_access_zone_subnet",
                ),
            ]
        }
    )


def _entity(alert: bool = False, traffic: str = "none") -> EntityObservation:
    zones = ["restricted_zone_a_subnet", "operational_zone_a_subnet", "public_access_zone_subnet"]
    preference = build_preference("blue_agent_0", 1, zones, mode="static")
    edges = []
    if traffic == "allow_critical":
        edges.append(
            TrafficEdgeEntity(
                src_subnet="operational_zone_a_subnet",
                dst_subnet="restricted_zone_a_subnet",
                intended_allowed=True,
                currently_blocked=True,
                mission_critical=True,
            )
        )
    if traffic == "block_noncritical":
        edges.append(
            TrafficEdgeEntity(
                src_subnet="contractor_network_subnet",
                dst_subnet="public_access_zone_subnet",
                intended_allowed=False,
                currently_blocked=False,
                mission_critical=False,
            )
        )
    return EntityObservation(
        agent=AgentEntity("blue_agent_0", ["restricted_zone_a_subnet"], 1, []),
        subnets=[SubnetEntity("restricted_zone_a_subnet", True, [], [], 1.0)],
        hosts=[HostEntity("restricted_zone_a_subnet_server_host_0", "restricted_zone_a_subnet", True, alert, alert)],
        traffic_edges=edges,
        preference=preference,
        schema=None,
    )


def test_scenario4_rhythm_removes_visible_alert_then_restores_after_clear():
    baseline = Scenario4RhythmBaseline(Scenario4RhythmConfig(restore_after_remove_steps=1, restore_cooldown_steps=0))
    catalog = _catalog()
    mask = [True] * 7

    remove = baseline.choose_action("blue_agent_0", _entity(alert=True), catalog, mask)
    restore = baseline.choose_action("blue_agent_0", _entity(alert=False), catalog, mask)

    assert catalog.for_action("blue_agent_0", remove.action_index).action_type == "Remove"
    assert remove.reason == "remove_visible_alert_host"
    assert catalog.for_action("blue_agent_0", restore.action_index).action_type == "Restore"
    assert restore.reason == "restore_after_own_remove"


def test_scenario4_rhythm_can_analyse_before_remove_when_configured():
    baseline = Scenario4RhythmBaseline(
        Scenario4RhythmConfig(prefer_remove_over_analyse=False, remove_after_alert_steps=2)
    )
    catalog = _catalog()
    mask = [True] * 7

    first = baseline.choose_action("blue_agent_0", _entity(alert=True), catalog, mask)
    second = baseline.choose_action("blue_agent_0", _entity(alert=True), catalog, mask)

    assert catalog.for_action("blue_agent_0", first.action_index).action_type == "Analyse"
    assert catalog.for_action("blue_agent_0", second.action_index).action_type == "Remove"


def test_scenario4_rhythm_repairs_critical_connectivity_before_host_response():
    baseline = Scenario4RhythmBaseline()
    catalog = _catalog()
    mask = [True] * 7

    decision = baseline.choose_action("blue_agent_0", _entity(alert=True, traffic="allow_critical"), catalog, mask)

    assert catalog.for_action("blue_agent_0", decision.action_index).action_type == "AllowTrafficZone"
    assert decision.reason == "allow_visible_mission_critical_connectivity"


def test_scenario4_rhythm_blocks_noncritical_disallowed_edge_when_idle():
    baseline = Scenario4RhythmBaseline()
    catalog = _catalog()
    mask = [True] * 7

    decision = baseline.choose_action("blue_agent_0", _entity(alert=False, traffic="block_noncritical"), catalog, mask)

    assert catalog.for_action("blue_agent_0", decision.action_index).action_type == "BlockTrafficZone"
    assert decision.reason == "block_visible_noncritical_disallowed_edge"


def test_scenario4_rhythm_sparse_maintenance_restore_is_explicit_opt_in():
    baseline = Scenario4RhythmBaseline(Scenario4RhythmConfig(maintenance_restore_interval=1, restore_cooldown_steps=0))
    catalog = _catalog()
    mask = [True] * 7

    first = baseline.choose_action("blue_agent_0", _entity(alert=False), catalog, mask)
    second = baseline.choose_action("blue_agent_0", _entity(alert=False), catalog, mask)

    assert catalog.for_action("blue_agent_0", first.action_index).action_type == "Monitor"
    assert catalog.for_action("blue_agent_0", second.action_index).action_type == "Restore"
    assert second.reason == "maintenance_restore_public_topology_schedule"
