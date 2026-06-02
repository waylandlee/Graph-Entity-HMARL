from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from cage4_eahmarl.envs.action_catalog import ActionCatalog, StructuredAction
from cage4_eahmarl.mediators.base import ActionCandidate, MediationDecision
from cage4_eahmarl.mediators.rule_mediator import RuleMediator


@dataclass(frozen=True)
class ScoringWeights:
    mission_critical_block_penalty: float = 10.0
    authority_violation_penalty: float = 8.0
    business_disruption_penalty: float = 2.0
    traffic_control_penalty: float = 1.0
    recent_conflict_penalty: float = 1.0
    restore_overload_penalty: float = 1.0
    non_original_action_penalty: float = 0.5
    rank_penalty: float = 0.25


class ScoringMediator:
    """Preference-aware top-k mediator for evaluation-time candidate projection."""

    def __init__(self, catalog: ActionCatalog, weights: ScoringWeights | None = None):
        self.catalog = catalog
        self.weights = weights or ScoringWeights()
        self.rule_backstop = RuleMediator(catalog)

    def mediate(self, actions: dict[str, int], preferences: dict[str, Any] | None = None) -> MediationDecision:
        candidates = {
            agent: ActionCandidate(
                agent=agent,
                ranked_actions=[self.catalog.for_action(agent, action_index)],
                scores=[0.0],
            )
            for agent, action_index in actions.items()
        }
        return self.mediate_candidates(actions, candidates, preferences=preferences)

    def mediate_candidates(
        self,
        actions: dict[str, int],
        candidates: dict[str, ActionCandidate],
        preferences: dict[str, Any] | None = None,
    ) -> MediationDecision:
        preferences = preferences or {}
        original = {agent: self.catalog.for_action(agent, index) for agent, index in actions.items()}
        projected: dict[str, StructuredAction] = dict(original)
        reasons: dict[str, str] = {}
        conflict_types: list[str] = []
        ranking_records: dict[str, list[dict[str, Any]]] = {}
        selected_ranks: dict[str, int] = {}
        penalty_totals: dict[str, float] = {}
        replacement_count = 0
        selected_rank_sum = 0.0
        selected_rank_count = 0
        fallback_sleep_count = 0
        critical_block_avoided_count = 0
        original_critical_block_count = 0
        action_deviation_cost = 0.0

        for agent, action in original.items():
            preference = preferences.get(agent)
            if self._is_critical_block(action, preference):
                original_critical_block_count += 1
            if self._is_safe(action, preference):
                continue
            candidate = candidates.get(agent)
            selected = self._sleep(agent)
            selected_rank = -1
            selected_penalties: dict[str, float] = {}
            records: list[dict[str, Any]] = []

            if candidate is not None:
                for rank, candidate_action in enumerate(candidate.ranked_actions):
                    policy_score = candidate.scores[rank] if rank < len(candidate.scores) else 0.0
                    penalties = self._penalty_terms(candidate_action, preference, original_action=action, rank=rank)
                    final_score = float(policy_score) - sum(penalties.values())
                    safe = self._is_safe(candidate_action, preference)
                    records.append(
                        {
                            "rank": rank,
                            "policy_score": float(policy_score),
                            "final_score": final_score,
                            "safe": safe,
                            "penalties": penalties,
                            "action": candidate_action.to_dict(),
                        }
                    )
                    if safe and (selected_rank < 0 or final_score > records[selected_rank]["final_score"]):
                        selected = candidate_action
                        selected_rank = rank
                        selected_penalties = penalties

            if selected_rank < 0:
                fallback_sleep_count += 1
                reasons[agent] = "topk_no_safe_candidate_fallback_sleep"
                conflict_types.append("topk_fallback_sleep")
            else:
                selected_rank_sum += float(selected_rank)
                selected_rank_count += 1
                selected_ranks[agent] = selected_rank
                reasons[agent] = f"topk_preference_replacement_rank_{selected_rank}"
                conflict_types.append("topk_preference_replacement")

            if action.index != selected.index:
                replacement_count += 1
                action_deviation_cost += 0.0 if selected_rank == 0 else 1.0
            if self._is_critical_block(action, preference) and not self._is_critical_block(selected, preference):
                critical_block_avoided_count += 1

            projected[agent] = selected
            ranking_records[agent] = records
            penalty_totals[agent] = sum(selected_penalties.values())

        backstop = self.rule_backstop.mediate(
            {agent: action.index for agent, action in projected.items()},
            preferences=preferences,
        )
        final_actions = backstop.mediated_actions
        final_reasons = dict(reasons)
        for agent, reason in backstop.reasons.items():
            final_reasons[agent] = reason if agent not in final_reasons else f"{final_reasons[agent]};{reason}"
        final_conflicts = sorted(set(conflict_types + backstop.conflict_types))
        changed_agents = sorted(
            agent
            for agent, original_action in original.items()
            if final_actions.get(agent, original_action).index != original_action.index
        )
        score_terms = {
            **backstop.score_terms,
            "topk_replacement_count": float(replacement_count),
            "topk_selected_rank_sum": float(selected_rank_sum),
            "topk_selected_rank_count": float(selected_rank_count),
            "topk_original_critical_block_count": float(original_critical_block_count),
            "topk_critical_block_avoided_count": float(critical_block_avoided_count),
            "topk_fallback_sleep_count": float(fallback_sleep_count),
            "topk_action_deviation_cost": float(action_deviation_cost),
            "topk_candidate_rankings": ranking_records,
            "topk_selected_ranks": selected_ranks,
            "topk_selected_penalty_totals": penalty_totals,
        }
        return MediationDecision(
            original_actions=original,
            mediated_actions=final_actions,
            changed_agents=changed_agents,
            reasons=final_reasons,
            conflict_types=final_conflicts,
            score_terms=score_terms,
        )

    def _sleep(self, agent: str) -> StructuredAction:
        return self.catalog.for_action(agent, self.catalog.sleep_index(agent))

    def _is_safe(self, action: StructuredAction, preference: Any | None) -> bool:
        if not action.is_valid or action.is_padding:
            return False
        if action.action_type == "TrueState":
            return False
        authority = getattr(preference, "action_authority", {}) if preference is not None else {}
        if not authority.get(action.action_type, True):
            return False
        return not self._is_critical_block(action, preference)

    def _is_critical_block(self, action: StructuredAction, preference: Any | None) -> bool:
        if action.action_type != "BlockTrafficZone":
            return False
        if RuleMediator._looks_mission_critical(action):
            return True
        if preference is None:
            return False
        priorities = getattr(preference, "zone_priority", {})
        source_priority = priorities.get(action.source_zone or "", 0.0)
        target_priority = priorities.get(action.target_zone or "", 0.0)
        tolerance = float(getattr(preference, "critical_block_tolerance", 0.5))
        return max(source_priority, target_priority) >= 0.9 and tolerance <= 0.1

    def _penalty_terms(
        self,
        action: StructuredAction,
        preference: Any | None,
        original_action: StructuredAction,
        rank: int,
    ) -> dict[str, float]:
        terms: dict[str, float] = {}
        if preference is None:
            return {"rank_penalty": self.weights.rank_penalty * float(rank)}
        authority = getattr(preference, "action_authority", {})
        tolerance = float(getattr(preference, "business_disruption_tolerance", 0.5))
        traffic_tolerance = float(getattr(preference, "traffic_control_tolerance", 0.5))
        recent_conflicts = float(getattr(preference, "recent_traffic_conflict_count", 0))
        recent_restore = float(getattr(preference, "recent_restore_overload_count", 0))

        if not action.is_valid or action.is_padding:
            terms["invalid_action_penalty"] = self.weights.authority_violation_penalty
        if action.action_type == "TrueState":
            terms["truestate_penalty"] = self.weights.authority_violation_penalty
        if not authority.get(action.action_type, True):
            terms["authority_violation_penalty"] = self.weights.authority_violation_penalty
        if self._is_critical_block(action, preference):
            terms["mission_critical_block_penalty"] = self.weights.mission_critical_block_penalty
        if action.action_type in {"BlockTrafficZone", "AllowTrafficZone", "Restore"}:
            terms["business_disruption_penalty"] = self.weights.business_disruption_penalty * max(0.0, 1.0 - tolerance)
        if action.action_type in {"BlockTrafficZone", "AllowTrafficZone"}:
            terms["traffic_control_penalty"] = self.weights.traffic_control_penalty * max(0.0, 1.0 - traffic_tolerance)
            terms["recent_conflict_penalty"] = self.weights.recent_conflict_penalty * min(recent_conflicts / 10.0, 1.0)
        if action.action_type == "Restore":
            terms["restore_overload_penalty"] = self.weights.restore_overload_penalty * min(recent_restore / 10.0, 1.0)
        if action.index != original_action.index:
            terms["non_original_action_penalty"] = self.weights.non_original_action_penalty
        terms["rank_penalty"] = self.weights.rank_penalty * float(rank)
        return terms
