import torch

from cage4_eahmarl.envs.action_catalog import ActionCatalog, StructuredAction
from cage4_eahmarl.envs.scenario4_topology import (
    Scenario4FairnessPolicy,
    agent_owns_subnet,
    agent_responsibility_score,
    agent_scope,
    host_subnet,
    traffic_edge_in_scope,
)
from cage4_eahmarl.envs.topology_action_mask import scenario4_topology_mask
from cage4_eahmarl.mediators.scenario4_rule_mediator import Scenario4RuleMediator
from cage4_eahmarl.training.scenario4_role_prior import apply_scenario4_role_prior, scenario4_role_prior_bias


def _catalog():
    return ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction(
                    "blue_agent_0",
                    1,
                    "Analyse restricted_zone_a_subnet_user_host_0",
                    "Analyse",
                    "host",
                    "restricted_zone_a_subnet_user_host_0",
                ),
                StructuredAction(
                    "blue_agent_0",
                    2,
                    "Analyse office_network_subnet_user_host_0",
                    "Analyse",
                    "host",
                    "office_network_subnet_user_host_0",
                ),
                StructuredAction(
                    "blue_agent_0",
                    3,
                    "BlockTrafficZone restricted_zone_a_subnet (10.0.0.0/24) <- operational_zone_a_subnet (10.0.1.0/24)",
                    "BlockTrafficZone",
                    "traffic_edge",
                    "operational_zone_a_subnet->restricted_zone_a_subnet",
                    "operational_zone_a_subnet",
                    "restricted_zone_a_subnet",
                ),
                StructuredAction(
                    "blue_agent_0",
                    4,
                    "AllowTrafficZone restricted_zone_a_subnet (10.0.0.0/24) <- operational_zone_a_subnet (10.0.1.0/24)",
                    "AllowTrafficZone",
                    "traffic_edge",
                    "operational_zone_a_subnet->restricted_zone_a_subnet",
                    "operational_zone_a_subnet",
                    "restricted_zone_a_subnet",
                ),
            ]
        }
    )


def test_scenario4_fairness_policy_marks_no_teacher_setting():
    assert Scenario4FairnessPolicy().is_fair_no_teacher_setting
    assert not Scenario4FairnessPolicy(uses_keep_action_traces=True).is_fair_no_teacher_setting
    assert not Scenario4FairnessPolicy(uses_hidden_simulator_state=True).is_fair_no_teacher_setting


def test_agent_scope_and_host_subnet_are_public_topology_only():
    assert agent_scope("blue_agent_0") == ("restricted_zone_a_subnet",)
    assert agent_scope(4) == (
        "admin_network_subnet",
        "office_network_subnet",
        "public_access_zone_subnet",
    )
    assert host_subnet("restricted_zone_a_subnet_user_host_0") == "restricted_zone_a_subnet"
    assert agent_owns_subnet("blue_agent_0", "restricted_zone_a_subnet")
    assert not agent_owns_subnet("blue_agent_0", "office_network_subnet")
    assert agent_responsibility_score("blue_agent_1", "restricted_zone_a_subnet") == 0.5
    assert traffic_edge_in_scope("blue_agent_0", "operational_zone_a_subnet", "restricted_zone_a_subnet")


def test_topology_mask_keeps_owned_host_and_drops_out_of_scope_host_and_block():
    catalog = _catalog()
    result = scenario4_topology_mask(catalog, "blue_agent_0", [True] * 5, mode="hard")
    assert result.mask == [True, True, False, False, True]
    reasons = {d.action_index: d.reason for d in result.decisions}
    assert reasons[1] == "owned_host_subnet"
    assert reasons[2] == "out_of_scope_host_subnet"
    assert reasons[3] == "block_mission_critical_zone_guard"
    assert reasons[4] == "owned_traffic_edge"


def test_topology_mask_summary_is_compact_but_auditable():
    catalog = _catalog()
    result = scenario4_topology_mask(catalog, "blue_agent_0", [True] * 5, mode="hard")
    summary = result.to_summary(max_examples=1)

    assert summary["agent"] == "blue_agent_0"
    assert summary["mode"] == "hard"
    assert summary["total_count"] == 5
    assert summary["allowed_count"] == 3
    assert summary["blocked_count"] == 2
    assert summary["blocked_reason_counts"]["out_of_scope_host_subnet"] == 1
    assert summary["blocked_reason_counts"]["block_mission_critical_zone_guard"] == 1
    assert len(summary["blocked_examples"]) == 1
    assert "mask" not in summary
    assert len(result.to_records()) == 5


def test_scenario4_rule_mediator_projects_unsafe_actions_to_sleep():
    catalog = _catalog()
    decision = Scenario4RuleMediator(catalog).mediate({"blue_agent_0": 2})
    assert decision.mediated_actions["blue_agent_0"].action_type == "Sleep"
    assert "scenario4_host_out_of_scope" in decision.conflict_types

    decision = Scenario4RuleMediator(catalog).mediate({"blue_agent_0": 3})
    assert decision.mediated_actions["blue_agent_0"].action_type == "Sleep"
    assert "scenario4_block_mission_critical_guard" in decision.conflict_types


def test_role_prior_applies_weak_agent_specific_bias():
    details = scenario4_role_prior_bias("blue_agent_4", coef=0.2)
    assert details.active
    # DEFAULT_INTENTS index 3 is ControlTraffic, which blue_agent_4 should prefer.
    assert details.bias[3] > details.bias[2]

    logits = torch.zeros(6)
    biased, details = apply_scenario4_role_prior(logits, "blue_agent_0", coef=0.1)
    assert details.active
    # DEFAULT_INTENTS index 2 is Recover for blue_agent_0.
    assert biased[2] > biased[0]
