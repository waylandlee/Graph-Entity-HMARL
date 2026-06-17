from cage4_eahmarl.envs.action_catalog import ActionCatalog, StructuredAction
from cage4_eahmarl.envs.preferences import build_preference
from cage4_eahmarl.mediators.rule_mediator import RuleMediator


def _catalog():
    return ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction("blue_agent_0", 1, "[Invalid] Analyse h", "Analyse", "host", "h", is_valid=False),
                StructuredAction("blue_agent_0", 2, "BlockTrafficZone b <- a", "BlockTrafficZone", "traffic_edge", "a->b", "a", "b"),
                StructuredAction(
                    "blue_agent_0",
                    3,
                    "BlockTrafficZone restricted_zone_a_subnet <- public_access_zone_subnet",
                    "BlockTrafficZone",
                    "traffic_edge",
                    "public_access_zone_subnet->restricted_zone_a_subnet",
                    "public_access_zone_subnet",
                    "restricted_zone_a_subnet",
                ),
            ],
            "blue_agent_1": [
                StructuredAction("blue_agent_1", 0, "Sleep", "Sleep"),
                StructuredAction("blue_agent_1", 1, "AllowTrafficZone b <- a", "AllowTrafficZone", "traffic_edge", "a->b", "a", "b"),
                StructuredAction("blue_agent_1", 2, "Analyse h", "Analyse", "host", "h"),
            ],
            "blue_agent_2": [
                StructuredAction("blue_agent_2", 0, "Sleep", "Sleep"),
                StructuredAction("blue_agent_2", 1, "Analyse h", "Analyse", "host", "h"),
            ],
        }
    )


def test_invalid_action_replaced_with_sleep():
    decision = RuleMediator(_catalog()).mediate({"blue_agent_0": 1})
    assert decision.mediated_actions["blue_agent_0"].action_type == "Sleep"
    assert "invalid_action" in decision.conflict_types


def test_firewall_contradiction_keeps_allow():
    decision = RuleMediator(_catalog()).mediate({"blue_agent_0": 2, "blue_agent_1": 1})
    assert decision.mediated_actions["blue_agent_0"].action_type == "Sleep"
    assert decision.mediated_actions["blue_agent_1"].action_type == "AllowTrafficZone"
    assert "firewall_contradiction" in decision.conflict_types


def test_redundant_analyse_replaced():
    decision = RuleMediator(_catalog()).mediate({"blue_agent_1": 2, "blue_agent_2": 1})
    assert len(decision.changed_agents) == 1
    assert "redundant_analyse" in decision.conflict_types


def test_mission_critical_block_scores_are_recorded():
    pref = build_preference(
        "blue_agent_0",
        1,
        ["restricted_zone_a_subnet", "public_access_zone_subnet"],
        mode="history",
    )
    decision = RuleMediator(_catalog()).mediate({"blue_agent_0": 3}, preferences={"blue_agent_0": pref})
    assert decision.mediated_actions["blue_agent_0"].action_type == "Sleep"
    assert "mission_critical_block" in decision.conflict_types
    assert decision.score_terms["mission_critical_block_count"] == 1.0
    assert decision.score_terms["mission_critical_block_penalty"] > 0.0


def test_firewall_contradiction_scores_are_recorded():
    decision = RuleMediator(_catalog()).mediate({"blue_agent_0": 2, "blue_agent_1": 1})
    assert decision.score_terms["traffic_conflict_penalty"] == 1.0
