from cage4_eahmarl.agents.rule_baseline import RuleBaseline
from cage4_eahmarl.envs.action_catalog import ActionCatalog, StructuredAction
from cage4_eahmarl.envs.entity_interface import (
    AgentEntity,
    EntityObservation,
    HostEntity,
    SubnetEntity,
    TrafficEdgeEntity,
)
from cage4_eahmarl.envs.preferences import build_preference


def _catalog() -> ActionCatalog:
    return ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction("blue_agent_0", 1, "Monitor", "Monitor"),
                StructuredAction("blue_agent_0", 2, "Analyse h_low", "Analyse", "host", "h_low"),
                StructuredAction("blue_agent_0", 3, "Analyse h_high", "Analyse", "host", "h_high"),
                StructuredAction("blue_agent_0", 4, "Remove h_high", "Remove", "host", "h_high"),
                StructuredAction("blue_agent_0", 5, "Restore h_high", "Restore", "host", "h_high"),
                StructuredAction(
                    "blue_agent_0",
                    6,
                    "AllowTrafficZone restricted_zone_a_subnet <- public_access_zone_subnet",
                    "AllowTrafficZone",
                    "traffic_edge",
                    "public_access_zone_subnet->restricted_zone_a_subnet",
                    "public_access_zone_subnet",
                    "restricted_zone_a_subnet",
                ),
                StructuredAction(
                    "blue_agent_0",
                    7,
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


def _entity(alert_high: bool = False, alert_low: bool = False, traffic: str = "none") -> EntityObservation:
    zones = [
        "restricted_zone_a_subnet",
        "public_access_zone_subnet",
        "contractor_network_subnet",
    ]
    preference = build_preference("blue_agent_0", 1, zones, mode="static")
    traffic_edges = []
    if traffic == "allow_critical":
        traffic_edges.append(
            TrafficEdgeEntity(
                src_subnet="public_access_zone_subnet",
                dst_subnet="restricted_zone_a_subnet",
                intended_allowed=True,
                currently_blocked=True,
                mission_critical=True,
            )
        )
    if traffic == "block_noncritical":
        traffic_edges.append(
            TrafficEdgeEntity(
                src_subnet="contractor_network_subnet",
                dst_subnet="public_access_zone_subnet",
                intended_allowed=False,
                currently_blocked=False,
                mission_critical=False,
            )
        )
    return EntityObservation(
        agent=AgentEntity("blue_agent_0", zones, 1, []),
        subnets=[
            SubnetEntity("restricted_zone_a_subnet", True, [], [], 1.0),
            SubnetEntity("public_access_zone_subnet", True, [], [], 0.35),
        ],
        hosts=[
            HostEntity("h_low", "public_access_zone_subnet", True, alert_low, False),
            HostEntity("h_high", "restricted_zone_a_subnet", True, alert_high, True if alert_high else False),
        ],
        traffic_edges=traffic_edges,
        preference=preference,
        schema=None,
    )


def test_rule_baseline_prioritizes_critical_alert_then_removes_repeated_alert():
    baseline = RuleBaseline(remove_after_alerts=2)
    catalog = _catalog()
    mask = [True] * 8

    first = baseline._choose_action("blue_agent_0", _entity(alert_high=True, alert_low=True), catalog, mask)
    second = baseline._choose_action("blue_agent_0", _entity(alert_high=True, alert_low=True), catalog, mask)

    assert catalog.for_action("blue_agent_0", first).action_type == "Analyse"
    assert catalog.for_action("blue_agent_0", first).target_entity == "h_high"
    assert catalog.for_action("blue_agent_0", second).action_type == "Remove"
    assert catalog.for_action("blue_agent_0", second).target_entity == "h_high"


def test_rule_baseline_restores_once_after_repeated_alert_clears():
    baseline = RuleBaseline(remove_after_alerts=2)
    catalog = _catalog()
    mask = [True] * 8

    baseline._choose_action("blue_agent_0", _entity(alert_high=True), catalog, mask)
    baseline._choose_action("blue_agent_0", _entity(alert_high=True), catalog, mask)

    restore = baseline._choose_action("blue_agent_0", _entity(alert_high=False), catalog, mask)
    fallback = baseline._choose_action("blue_agent_0", _entity(alert_high=False), catalog, mask)

    assert catalog.for_action("blue_agent_0", restore).action_type == "Restore"
    assert catalog.for_action("blue_agent_0", fallback).action_type == "Monitor"


def test_rule_baseline_repairs_mission_critical_connectivity_before_blocking_noncritical_edge():
    baseline = RuleBaseline()
    catalog = _catalog()
    mask = [True] * 8

    allow = baseline._choose_action("blue_agent_0", _entity(traffic="allow_critical"), catalog, mask)
    block = baseline._choose_action("blue_agent_0", _entity(traffic="block_noncritical"), catalog, mask)

    assert catalog.for_action("blue_agent_0", allow).action_type == "AllowTrafficZone"
    assert catalog.for_action("blue_agent_0", allow).target_zone == "restricted_zone_a_subnet"
    assert catalog.for_action("blue_agent_0", block).action_type == "BlockTrafficZone"
    assert catalog.for_action("blue_agent_0", block).target_zone == "public_access_zone_subnet"
