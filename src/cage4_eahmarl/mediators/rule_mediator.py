from __future__ import annotations

from collections import defaultdict

from cage4_eahmarl.envs.action_catalog import ActionCatalog, StructuredAction
from cage4_eahmarl.mediators.base import MediationDecision


class RuleMediator:
    def __init__(self, catalog: ActionCatalog, max_restores_per_subnet: int = 1):
        self.catalog = catalog
        self.max_restores_per_subnet = max_restores_per_subnet

    def mediate(self, actions: dict[str, int], preferences: dict[str, object] | None = None) -> MediationDecision:
        original = {
            agent: self.catalog.for_action(agent, index)
            for agent, index in actions.items()
        }
        mediated = dict(original)
        reasons: dict[str, str] = {}
        conflict_types: list[str] = []

        for agent, action in list(mediated.items()):
            if not action.is_valid or action.is_padding:
                mediated[agent] = self._sleep(agent)
                reasons[agent] = "invalid_or_padding_action"
                conflict_types.append("invalid_action")

        self._resolve_firewall_contradictions(mediated, reasons, conflict_types)
        self._resolve_duplicate_host_actions(
            mediated, reasons, conflict_types, action_type="Analyse", conflict_type="redundant_analyse"
        )
        self._resolve_restore_overload(mediated, reasons, conflict_types)
        self._penalize_mission_critical_blocks(mediated, reasons, conflict_types)

        changed_agents = sorted(
            agent
            for agent in original
            if original[agent].index != mediated[agent].index
        )
        preference_terms = self._preference_score_terms(original, preferences or {})
        return MediationDecision(
            original_actions=original,
            mediated_actions=mediated,
            changed_agents=changed_agents,
            reasons=reasons,
            conflict_types=sorted(set(conflict_types)),
            score_terms={
                "intervention_count": float(len(changed_agents)),
                "conflict_type_count": float(len(set(conflict_types))),
                **preference_terms,
            },
        )

    def _sleep(self, agent: str) -> StructuredAction:
        return self.catalog.for_action(agent, self.catalog.sleep_index(agent))

    def _resolve_firewall_contradictions(
        self,
        actions: dict[str, StructuredAction],
        reasons: dict[str, str],
        conflict_types: list[str],
    ) -> None:
        by_edge: dict[str, list[tuple[str, StructuredAction]]] = defaultdict(list)
        for agent, action in actions.items():
            if action.action_type in {"BlockTrafficZone", "AllowTrafficZone"} and action.target_entity:
                by_edge[action.target_entity].append((agent, action))
        for edge_actions in by_edge.values():
            types = {action.action_type for _, action in edge_actions}
            if not {"BlockTrafficZone", "AllowTrafficZone"}.issubset(types):
                continue
            conflict_types.append("firewall_contradiction")
            keep_agent, _ = next(
                item
                for item in edge_actions
                if item[1].action_type == "AllowTrafficZone"
            )
            for agent, action in edge_actions:
                if agent == keep_agent:
                    continue
                actions[agent] = self._sleep(agent)
                reasons[agent] = f"firewall_contradiction_on_{action.target_entity}"

    def _resolve_duplicate_host_actions(
        self,
        actions: dict[str, StructuredAction],
        reasons: dict[str, str],
        conflict_types: list[str],
        action_type: str,
        conflict_type: str,
    ) -> None:
        by_target: dict[str, list[tuple[str, StructuredAction]]] = defaultdict(list)
        for agent, action in actions.items():
            if action.action_type == action_type and action.target_entity:
                by_target[action.target_entity].append((agent, action))
        for target, items in by_target.items():
            if len(items) <= 1:
                continue
            conflict_types.append(conflict_type)
            for agent, _ in sorted(items)[1:]:
                actions[agent] = self._sleep(agent)
                reasons[agent] = f"{conflict_type}_on_{target}"

    def _resolve_restore_overload(
        self,
        actions: dict[str, StructuredAction],
        reasons: dict[str, str],
        conflict_types: list[str],
    ) -> None:
        by_subnet: dict[str, list[tuple[str, StructuredAction]]] = defaultdict(list)
        for agent, action in actions.items():
            if action.action_type != "Restore" or not action.target_entity:
                continue
            subnet = action.target_entity.split("_user_host_")[0].split("_server_host_")[0]
            by_subnet[subnet].append((agent, action))
        for subnet, items in by_subnet.items():
            if len(items) <= self.max_restores_per_subnet:
                continue
            conflict_types.append("restore_overload")
            for agent, _ in sorted(items)[self.max_restores_per_subnet :]:
                actions[agent] = self._sleep(agent)
                reasons[agent] = f"restore_overload_on_{subnet}"

    def _penalize_mission_critical_blocks(
        self,
        actions: dict[str, StructuredAction],
        reasons: dict[str, str],
        conflict_types: list[str],
    ) -> None:
        for agent, action in list(actions.items()):
            if action.action_type != "BlockTrafficZone":
                continue
            target = action.target_zone or ""
            if self._looks_mission_critical(action):
                actions[agent] = self._sleep(agent)
                reasons[agent] = f"mission_critical_block_guard_on_{target}"
                conflict_types.append("mission_critical_block")

    def _preference_score_terms(
        self,
        actions: dict[str, StructuredAction],
        preferences: dict[str, object],
    ) -> dict[str, float]:
        authority_violation_penalty = 0.0
        mission_critical_block_count = 0.0
        mission_critical_block_penalty = 0.0
        business_penalty = 0.0
        recent_traffic_penalty = 0.0
        restore_overload_penalty = 0.0
        for agent, action in actions.items():
            preference = preferences.get(agent)
            if preference is None:
                continue
            authority = getattr(preference, "action_authority", {})
            tolerance = float(getattr(preference, "business_disruption_tolerance", 0.5))
            traffic_tolerance = float(getattr(preference, "traffic_control_tolerance", 0.5))
            critical_block_tolerance = float(getattr(preference, "critical_block_tolerance", 0.5))
            recent_traffic_conflicts = float(getattr(preference, "recent_traffic_conflict_count", 0))
            recent_restore_overload = float(getattr(preference, "recent_restore_overload_count", 0))
            if not authority.get(action.action_type, True):
                authority_violation_penalty += 1.0
            if action.action_type in {"BlockTrafficZone", "AllowTrafficZone", "Restore"}:
                business_penalty += max(0.0, 1.0 - tolerance)
            if action.action_type in {"BlockTrafficZone", "AllowTrafficZone"}:
                recent_traffic_penalty += min(recent_traffic_conflicts / 10.0, 1.0)
                business_penalty += max(0.0, 1.0 - traffic_tolerance)
            if action.action_type == "BlockTrafficZone":
                priorities = getattr(preference, "zone_priority", {})
                source_priority = priorities.get(action.source_zone or "", 0.0)
                target_priority = priorities.get(action.target_zone or "", 0.0)
                if max(source_priority, target_priority) >= 0.9 or self._looks_mission_critical(action):
                    mission_critical_block_count += 1.0
                    mission_critical_block_penalty += max(0.0, 1.0 - critical_block_tolerance)
            if action.action_type == "Restore":
                restore_overload_penalty += min(recent_restore_overload / 10.0, 1.0)
        traffic_conflict_penalty = float(self._firewall_contradiction_count(actions))
        return {
            "authority_violation": authority_violation_penalty,
            "authority_violation_penalty": authority_violation_penalty,
            "mission_preference_violation": mission_critical_block_count,
            "mission_critical_block_count": mission_critical_block_count,
            "mission_critical_block_penalty": mission_critical_block_penalty,
            "traffic_conflict_penalty": traffic_conflict_penalty,
            "business_disruption_penalty": business_penalty,
            "recent_conflict_penalty": recent_traffic_penalty + restore_overload_penalty,
            "recent_traffic_conflict_penalty": recent_traffic_penalty,
            "restore_overload_penalty": restore_overload_penalty,
        }

    def _firewall_contradiction_count(self, actions: dict[str, StructuredAction]) -> int:
        by_edge: dict[str, set[str]] = defaultdict(set)
        for action in actions.values():
            if action.action_type in {"BlockTrafficZone", "AllowTrafficZone"} and action.target_entity:
                by_edge[action.target_entity].add(action.action_type)
        return sum(1 for types in by_edge.values() if {"BlockTrafficZone", "AllowTrafficZone"}.issubset(types))

    @staticmethod
    def _looks_mission_critical(action: StructuredAction) -> bool:
        critical_tokens = ("restricted_zone", "operational_zone")
        return any(token in (action.source_zone or "") or token in (action.target_zone or "") for token in critical_tokens)
