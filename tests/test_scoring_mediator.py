from cage4_eahmarl.envs.action_catalog import ActionCatalog, StructuredAction
from cage4_eahmarl.envs.preferences import build_preference
from cage4_eahmarl.mediators.base import ActionCandidate
from cage4_eahmarl.mediators.scoring_mediator import ScoringMediator


def _catalog():
    return ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction(
                    "blue_agent_0",
                    1,
                    "BlockTrafficZone restricted_zone_a_subnet <- public_access_zone_subnet",
                    "BlockTrafficZone",
                    "traffic_edge",
                    "public_access_zone_subnet->restricted_zone_a_subnet",
                    "public_access_zone_subnet",
                    "restricted_zone_a_subnet",
                ),
                StructuredAction("blue_agent_0", 2, "Analyse host_a", "Analyse", "host", "host_a"),
                StructuredAction("blue_agent_0", 3, "AllowTrafficZone b <- a", "AllowTrafficZone", "traffic_edge", "a->b", "a", "b"),
                StructuredAction("blue_agent_0", 4, "BlockTrafficZone b <- a", "BlockTrafficZone", "traffic_edge", "a->b", "a", "b"),
            ],
            "blue_agent_1": [
                StructuredAction("blue_agent_1", 0, "Sleep", "Sleep"),
                StructuredAction("blue_agent_1", 1, "AllowTrafficZone b <- a", "AllowTrafficZone", "traffic_edge", "a->b", "a", "b"),
            ],
        }
    )


def _pref():
    return build_preference(
        "blue_agent_0",
        1,
        ["restricted_zone_a_subnet", "public_access_zone_subnet"],
        mode="history_legacy",
    )


def test_scoring_mediator_chooses_safe_candidate_for_critical_block():
    catalog = _catalog()
    decision = ScoringMediator(catalog).mediate_candidates(
        {"blue_agent_0": 1},
        {
            "blue_agent_0": ActionCandidate(
                "blue_agent_0",
                [
                    catalog.for_action("blue_agent_0", 1),
                    catalog.for_action("blue_agent_0", 2),
                    catalog.for_action("blue_agent_0", 0),
                ],
                [10.0, 1.0, 0.0],
                intent="ControlTraffic",
            )
        },
        preferences={"blue_agent_0": _pref()},
    )
    assert decision.mediated_actions["blue_agent_0"].action_type == "Analyse"
    assert decision.score_terms["topk_replacement_count"] == 1.0
    assert decision.score_terms["topk_selected_rank_sum"] == 1.0
    assert decision.score_terms["topk_critical_block_avoided_count"] == 1.0


def test_scoring_mediator_falls_back_to_sleep_when_no_safe_candidate():
    catalog = _catalog()
    decision = ScoringMediator(catalog).mediate_candidates(
        {"blue_agent_0": 1},
        {
            "blue_agent_0": ActionCandidate(
                "blue_agent_0",
                [catalog.for_action("blue_agent_0", 1)],
                [10.0],
                intent="ControlTraffic",
            )
        },
        preferences={"blue_agent_0": _pref()},
    )
    assert decision.mediated_actions["blue_agent_0"].action_type == "Sleep"
    assert "topk_fallback_sleep" in decision.conflict_types
    assert decision.score_terms["topk_fallback_sleep_count"] == 1.0


def test_scoring_mediator_applies_rule_backstop_after_candidate_projection():
    catalog = _catalog()
    decision = ScoringMediator(catalog).mediate_candidates(
        {"blue_agent_0": 4, "blue_agent_1": 1},
        {
            "blue_agent_0": ActionCandidate("blue_agent_0", [catalog.for_action("blue_agent_0", 4)], [1.0]),
            "blue_agent_1": ActionCandidate("blue_agent_1", [catalog.for_action("blue_agent_1", 1)], [1.0]),
        },
    )
    assert decision.mediated_actions["blue_agent_0"].action_type == "Sleep"
    assert decision.mediated_actions["blue_agent_1"].action_type == "AllowTrafficZone"
    assert "firewall_contradiction" in decision.conflict_types
