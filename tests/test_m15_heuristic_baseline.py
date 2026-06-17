from cage4_eahmarl.agents.m15_heuristic import M15HeuristicBaseline
from cage4_eahmarl.envs.action_catalog import ActionCatalog, StructuredAction
from cage4_eahmarl.envs.entity_interface import (
    AgentEntity,
    EntityObservation,
    HostEntity,
    SubnetEntity,
    TrafficEdgeEntity,
)
from cage4_eahmarl.envs.preferences import build_preference


def _catalog(include_low_analyse: bool = True, reversed_traffic: bool = False) -> ActionCatalog:
    actions = [
        StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
        StructuredAction("blue_agent_0", 1, "Monitor", "Monitor"),
        StructuredAction("blue_agent_0", 2, "Analyse h_high", "Analyse", "host", "h_high"),
        StructuredAction("blue_agent_0", 3, "Remove h_high", "Remove", "host", "h_high"),
        StructuredAction("blue_agent_0", 4, "Restore h_high", "Restore", "host", "h_high"),
    ]
    if include_low_analyse:
        actions.append(StructuredAction("blue_agent_0", 5, "Analyse h_low", "Analyse", "host", "h_low"))
        next_idx = 6
    else:
        next_idx = 5
    if reversed_traffic:
        actions.append(
            StructuredAction(
                "blue_agent_0",
                next_idx,
                "AllowTrafficZone source_zone <- critical_zone",
                "AllowTrafficZone",
                "traffic_edge",
                "critical_zone->source_zone",
                "critical_zone",
                "source_zone",
            )
        )
    else:
        actions.append(
            StructuredAction(
                "blue_agent_0",
                next_idx,
                "AllowTrafficZone critical_zone <- source_zone",
                "AllowTrafficZone",
                "traffic_edge",
                "source_zone->critical_zone",
                "source_zone",
                "critical_zone",
            )
        )
    return ActionCatalog({"blue_agent_0": actions})


def _entity(alert_high: bool = False, traffic_blocked: bool = False) -> EntityObservation:
    zones = ["critical_zone", "source_zone"]
    preference = build_preference("blue_agent_0", 1, zones, mode="static")
    traffic_edges = []
    if traffic_blocked:
        traffic_edges.append(
            TrafficEdgeEntity(
                src_subnet="source_zone",
                dst_subnet="critical_zone",
                intended_allowed=True,
                currently_blocked=True,
                mission_critical=True,
            )
        )
    return EntityObservation(
        agent=AgentEntity("blue_agent_0", zones, 1, []),
        subnets=[
            SubnetEntity("critical_zone", True, [], [], 1.0),
            SubnetEntity("source_zone", True, [], [], 0.35),
        ],
        hosts=[
            HostEntity("h_low", "source_zone", True, False, False),
            HostEntity("h_high", "critical_zone", True, alert_high, alert_high),
        ],
        traffic_edges=traffic_edges,
        preference=preference,
        schema=None,
    )


def test_m15_heuristic_reacts_to_alert_then_removes_and_restores():
    policy = M15HeuristicBaseline(remove_after_alerts=2)
    catalog = _catalog()
    mask = [True] * len(catalog.actions_by_agent["blue_agent_0"])

    first, first_decision = policy._choose_action("blue_agent_0", _entity(alert_high=True), catalog, mask)
    second, second_decision = policy._choose_action("blue_agent_0", _entity(alert_high=True), catalog, mask)
    third, third_decision = policy._choose_action("blue_agent_0", _entity(alert_high=False), catalog, mask)

    assert catalog.for_action("blue_agent_0", first).action_type == "Analyse"
    assert first_decision.reason == "reactive_analyse_alert"
    assert catalog.for_action("blue_agent_0", second).action_type == "Remove"
    assert second_decision.reason == "reactive_remove_alert"
    assert catalog.for_action("blue_agent_0", third).action_type == "Restore"
    assert third_decision.reason == "post_alert_restore"


def test_m15_heuristic_round_robin_analyse_uses_only_valid_grounded_hosts():
    policy = M15HeuristicBaseline()
    catalog = _catalog(include_low_analyse=True)
    mask = [True] * len(catalog.actions_by_agent["blue_agent_0"])

    first, first_decision = policy._choose_action("blue_agent_0", _entity(), catalog, mask)
    second, second_decision = policy._choose_action("blue_agent_0", _entity(), catalog, mask)

    assert catalog.for_action("blue_agent_0", first).action_type == "Analyse"
    assert catalog.for_action("blue_agent_0", first).target_entity == "h_high"
    assert first_decision.reason == "round_robin_analyse"
    assert catalog.for_action("blue_agent_0", second).target_entity == "h_low"
    assert second_decision.reason == "round_robin_analyse"


def test_m15_heuristic_skips_missing_host_action_and_falls_back_to_available_host():
    policy = M15HeuristicBaseline()
    catalog = _catalog(include_low_analyse=False)
    mask = [True] * len(catalog.actions_by_agent["blue_agent_0"])

    first, _ = policy._choose_action("blue_agent_0", _entity(), catalog, mask)
    second, _ = policy._choose_action("blue_agent_0", _entity(), catalog, mask)

    assert catalog.for_action("blue_agent_0", first).target_entity == "h_high"
    assert catalog.for_action("blue_agent_0", second).target_entity == "h_high"


def test_m15_heuristic_traffic_prior_accepts_reversed_action_orientation():
    policy = M15HeuristicBaseline()
    catalog = _catalog(reversed_traffic=True)
    mask = [True] * len(catalog.actions_by_agent["blue_agent_0"])

    index, decision = policy._choose_action("blue_agent_0", _entity(traffic_blocked=True), catalog, mask)

    action = catalog.for_action("blue_agent_0", index)
    assert action.action_type == "AllowTrafficZone"
    assert action.source_zone == "critical_zone"
    assert action.target_zone == "source_zone"
    assert decision.reason == "traffic_policy_prior"
