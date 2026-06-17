"""Scenario4 topology-aware rule mediator for fair KEEP-chasing experiments."""

from __future__ import annotations

from typing import Any

from cage4_eahmarl.envs.action_catalog import ActionCatalog, StructuredAction
from cage4_eahmarl.envs.scenario4_topology import (
    agent_responsibility_score,
    host_subnet,
    mission_critical_zone,
    traffic_edge_in_scope,
)
from cage4_eahmarl.mediators.base import MediationDecision
from cage4_eahmarl.mediators.rule_mediator import RuleMediator


class Scenario4RuleMediator(RuleMediator):
    """Rule mediator that uses only public Scenario4 topology and observations/preferences.

    The mediator does not use hidden state, future red actions, KEEP teacher actions,
    or reward/evaluator modifications. It projects clearly out-of-scope or unsafe
    actions to Sleep, then delegates existing conflict handling to RuleMediator.
    """

    def __init__(
        self,
        catalog: ActionCatalog,
        *,
        allow_block_mission_critical: bool = False,
        min_host_responsibility: float = 0.5,
    ):
        super().__init__(catalog)
        self.allow_block_mission_critical = allow_block_mission_critical
        self.min_host_responsibility = float(min_host_responsibility)

    def mediate(self, actions: dict[str, int], preferences: dict[str, Any] | None = None) -> MediationDecision:
        projected: dict[str, StructuredAction] = {}
        reasons: dict[str, str] = {}
        conflicts: list[str] = []
        for agent, action_index in actions.items():
            action = self.catalog.for_action(agent, action_index)
            safe, reason = self._scenario4_safe(agent, action)
            if safe:
                projected[agent] = action
            else:
                projected[agent] = self.catalog.for_action(agent, self.catalog.sleep_index(agent))
                reasons[agent] = reason
                conflicts.append(reason)

        backstop = super().mediate({agent: action.index for agent, action in projected.items()}, preferences=preferences)
        final_reasons = dict(reasons)
        for agent, reason in backstop.reasons.items():
            final_reasons[agent] = reason if agent not in final_reasons else f"{final_reasons[agent]};{reason}"
        changed_agents = sorted(
            agent
            for agent, original_index in actions.items()
            if backstop.mediated_actions.get(agent, self.catalog.for_action(agent, original_index)).index != original_index
        )
        return MediationDecision(
            original_actions={agent: self.catalog.for_action(agent, idx) for agent, idx in actions.items()},
            mediated_actions=backstop.mediated_actions,
            changed_agents=changed_agents,
            reasons=final_reasons,
            conflict_types=sorted(set(conflicts + backstop.conflict_types)),
            score_terms={
                **backstop.score_terms,
                "scenario4_projection_count": float(len(reasons)),
                "scenario4_allow_block_mission_critical": float(self.allow_block_mission_critical),
                "scenario4_min_host_responsibility": self.min_host_responsibility,
            },
        )

    def _scenario4_safe(self, agent: str, action: StructuredAction) -> tuple[bool, str]:
        if not action.is_valid or action.is_padding:
            return False, "scenario4_invalid_or_padding"
        if action.action_type in {"Sleep", "Monitor"}:
            return True, "scenario4_global_action"
        if action.target_kind == "host":
            subnet = host_subnet(action.target_entity)
            score = agent_responsibility_score(agent, subnet)
            if score >= self.min_host_responsibility:
                return True, "scenario4_host_in_scope"
            return False, "scenario4_host_out_of_scope"
        if action.target_kind == "traffic_edge":
            if action.action_type == "BlockTrafficZone" and not self.allow_block_mission_critical:
                if mission_critical_zone(action.source_zone) or mission_critical_zone(action.target_zone):
                    return False, "scenario4_block_mission_critical_guard"
            if traffic_edge_in_scope(agent, action.source_zone, action.target_zone):
                return True, "scenario4_traffic_in_scope"
            return False, "scenario4_traffic_out_of_scope"
        return True, "scenario4_unknown_soft_keep"
