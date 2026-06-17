from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass, field
import math
from typing import Any


@dataclass
class EpisodeAccumulator:
    episode: int
    returns: dict[str, float] = field(default_factory=lambda: defaultdict(float))
    steps: int = 0
    step_mean_reward_score: float = 0.0
    action_types: Counter[str] = field(default_factory=Counter)
    invalid_actions: int = 0
    total_actions: int = 0
    mediator_interventions: int = 0
    conflict_types: Counter[str] = field(default_factory=Counter)
    authority_violations: int = 0
    mission_preference_violations: int = 0
    mission_critical_blocks: int = 0
    traffic_conflicts: int = 0
    mediator_changed_traffic: int = 0
    preference_block_violations: int = 0
    preference_guard_blocks: int = 0
    restore_after_guard: int = 0
    allow_after_guard: int = 0
    soft_penalty_candidates: int = 0
    soft_penalty_selected: int = 0
    topk_mediator_replacements: int = 0
    topk_selected_rank_sum: float = 0.0
    topk_selected_rank_count: int = 0
    topk_critical_block_avoided: int = 0
    topk_fallback_sleep: int = 0
    topk_action_deviation_cost: float = 0.0
    guard_blocked_action_types: Counter[str] = field(default_factory=Counter)
    soft_penalized_action_types: Counter[str] = field(default_factory=Counter)
    raw_top_action_types: Counter[str] = field(default_factory=Counter)

    def record_step(
        self,
        rewards: dict[str, float],
        structured_actions: dict[str, Any],
        masks: dict[str, list[bool]],
        mediator_decision: Any | None = None,
        preferences: dict[str, Any] | None = None,
    ) -> None:
        self.steps += 1
        for agent, reward in rewards.items():
            self.returns[agent] += float(reward)
        if rewards:
            self.step_mean_reward_score += sum(float(value) for value in rewards.values()) / len(rewards)
        for agent, action in structured_actions.items():
            self.action_types[action.action_type] += 1
            self.total_actions += 1
            if agent in masks and action.index < len(masks[agent]) and not masks[agent][action.index]:
                self.invalid_actions += 1
            preference = preferences.get(agent) if preferences else None
            if preference is not None:
                if not preference.action_authority.get(action.action_type, True):
                    self.authority_violations += 1
                if _mission_preference_violation(action, preference):
                    self.mission_preference_violations += 1
                if _preference_block_violation(action, preference):
                    self.preference_block_violations += 1
        if mediator_decision is not None:
            self.mediator_interventions += len(mediator_decision.changed_agents)
            self.conflict_types.update(mediator_decision.conflict_types)
            score_terms = mediator_decision.score_terms
            self.traffic_conflicts += int("firewall_contradiction" in mediator_decision.conflict_types)
            self.mission_critical_blocks += int(score_terms.get("mission_critical_block_count", 0.0))
            self.topk_mediator_replacements += int(score_terms.get("topk_replacement_count", 0.0))
            self.topk_selected_rank_sum += float(score_terms.get("topk_selected_rank_sum", 0.0))
            self.topk_selected_rank_count += int(score_terms.get("topk_selected_rank_count", 0.0))
            self.topk_critical_block_avoided += int(score_terms.get("topk_critical_block_avoided_count", 0.0))
            self.topk_fallback_sleep += int(score_terms.get("topk_fallback_sleep_count", 0.0))
            self.topk_action_deviation_cost += float(score_terms.get("topk_action_deviation_cost", 0.0))
            for agent in mediator_decision.changed_agents:
                original_action = mediator_decision.original_actions.get(agent)
                if original_action is not None and original_action.action_type in {"BlockTrafficZone", "AllowTrafficZone"}:
                    self.mediator_changed_traffic += 1
            changed = set(mediator_decision.changed_agents)
            for agent, action in mediator_decision.original_actions.items():
                if agent not in changed:
                    continue
                preference = preferences.get(agent) if preferences else None
                if preference is not None and _preference_block_violation(action, preference):
                    self.preference_block_violations += 1

    def record_action_selection(
        self,
        selected_action: Any,
        blocked_actions: list[dict[str, Any]] | None = None,
        penalized_actions: list[dict[str, Any]] | None = None,
        raw_top_actions: list[dict[str, Any]] | None = None,
    ) -> None:
        blocked = blocked_actions or []
        penalized = penalized_actions or []
        raw_top = raw_top_actions or []
        guard_blocks = [item for item in blocked if item.get("reason") == "critical_block_guard"]
        if guard_blocks:
            self.preference_guard_blocks += 1
            if selected_action.action_type == "Restore":
                self.restore_after_guard += 1
            if selected_action.action_type == "AllowTrafficZone":
                self.allow_after_guard += 1
            self.guard_blocked_action_types.update(item.get("action_type", "unknown") for item in guard_blocks)
        if penalized:
            self.soft_penalty_candidates += 1
            self.soft_penalized_action_types.update(item.get("action_type", "unknown") for item in penalized)
            if any(int(item.get("index", -1)) == int(selected_action.index) for item in penalized):
                self.soft_penalty_selected += 1
        if raw_top:
            self.raw_top_action_types.update(item.get("action_type", "unknown") for item in raw_top[:1])

    def summary(self) -> dict[str, Any]:
        total_return = sum(self.returns.values())
        return {
            "episode": self.episode,
            "steps": self.steps,
            "done_reason": "episode_finished",
            "total_return": total_return,
            "sum_agent_return": total_return,
            "mean_agent_return": total_return / max(1, len(self.returns)),
            "step_mean_reward_score": self.step_mean_reward_score,
            "invalid_action_rate": self.invalid_actions / max(1, self.total_actions),
            "mediator_intervention_rate": self.mediator_interventions / max(1, self.total_actions),
            "mission_preference_violation_rate": self.mission_preference_violations / max(1, self.total_actions),
            "authority_violation_rate": self.authority_violations / max(1, self.total_actions),
            "mission_critical_block_rate": self.mission_critical_blocks / max(1, self.total_actions),
            "traffic_conflict_rate": self.traffic_conflicts / max(1, self.total_actions),
            "mediator_changed_traffic_rate": self.mediator_changed_traffic / max(1, self.total_actions),
            "preference_block_violation_rate": self.preference_block_violations / max(1, self.total_actions),
            "blocked_by_preference_guard_rate": self.preference_guard_blocks / max(1, self.total_actions),
            "restore_after_block_guard_rate": self.restore_after_guard / max(1, self.preference_guard_blocks),
            "allow_after_block_guard_rate": self.allow_after_guard / max(1, self.preference_guard_blocks),
            "soft_penalty_candidate_rate": self.soft_penalty_candidates / max(1, self.total_actions),
            "soft_penalty_selected_rate": self.soft_penalty_selected / max(1, self.total_actions),
            "topk_mediator_replacement_rate": self.topk_mediator_replacements / max(1, self.total_actions),
            "topk_selected_rank_mean": (
                self.topk_selected_rank_sum / self.topk_selected_rank_count
                if self.topk_selected_rank_count
                else ""
            ),
            "topk_selected_rank_sum": self.topk_selected_rank_sum,
            "topk_selected_rank_count": self.topk_selected_rank_count,
            "topk_critical_block_avoided_rate": self.topk_critical_block_avoided / max(1, self.total_actions),
            "topk_fallback_sleep_rate": self.topk_fallback_sleep / max(1, self.total_actions),
            "topk_action_deviation_cost": self.topk_action_deviation_cost / max(1, self.total_actions),
            "intent_entropy": 0.0,
            "restore_action_rate": self.action_types["Restore"] / max(1, self.total_actions),
            "traffic_control_action_rate": (
                self.action_types["BlockTrafficZone"] + self.action_types["AllowTrafficZone"]
            )
            / max(1, self.total_actions),
            "checkpoint_exists": "",
            "action_type_distribution": dict(self.action_types),
            "intent_distribution": {},
            "conflict_type_distribution": dict(self.conflict_types),
            "guard_blocked_action_distribution": dict(self.guard_blocked_action_types),
            "soft_penalized_action_distribution": dict(self.soft_penalized_action_types),
            "raw_top_action_distribution": dict(self.raw_top_action_types),
            "per_agent_intent_distribution": {},
            "per_agent_return": dict(self.returns),
        }


def aggregate_episode_summaries(summaries: list[dict[str, Any]]) -> dict[str, Any]:
    if not summaries:
        return {}
    return {
        "episodes": len(summaries),
        "mean_total_return": sum(item["total_return"] for item in summaries) / len(summaries),
        "mean_sum_agent_return": _mean_present(summaries, "sum_agent_return", "total_return"),
        "mean_agent_return": _mean_present(summaries, "mean_agent_return"),
        "mean_step_mean_reward_score": _mean_present(
            summaries,
            "step_mean_reward_score",
            "mean_agent_return",
        ),
        "mean_invalid_action_rate": sum(item["invalid_action_rate"] for item in summaries) / len(summaries),
        "mean_mediator_intervention_rate": sum(item["mediator_intervention_rate"] for item in summaries) / len(summaries),
        "mean_mission_preference_violation_rate": sum(
            item.get("mission_preference_violation_rate", 0.0) for item in summaries
        )
        / len(summaries),
        "mean_authority_violation_rate": sum(item.get("authority_violation_rate", 0.0) for item in summaries)
        / len(summaries),
        "mean_mission_critical_block_rate": sum(item.get("mission_critical_block_rate", 0.0) for item in summaries)
        / len(summaries),
        "mean_traffic_conflict_rate": sum(item.get("traffic_conflict_rate", 0.0) for item in summaries)
        / len(summaries),
        "mean_mediator_changed_traffic_rate": sum(
            item.get("mediator_changed_traffic_rate", 0.0) for item in summaries
        )
        / len(summaries),
        "mean_preference_block_violation_rate": sum(
            item.get("preference_block_violation_rate", 0.0) for item in summaries
        )
        / len(summaries),
        "mean_blocked_by_preference_guard_rate": sum(
            item.get("blocked_by_preference_guard_rate", 0.0) for item in summaries
        )
        / len(summaries),
        "mean_restore_after_block_guard_rate": sum(
            item.get("restore_after_block_guard_rate", 0.0) for item in summaries
        )
        / len(summaries),
        "mean_allow_after_block_guard_rate": sum(
            item.get("allow_after_block_guard_rate", 0.0) for item in summaries
        )
        / len(summaries),
        "mean_soft_penalty_candidate_rate": sum(item.get("soft_penalty_candidate_rate", 0.0) for item in summaries)
        / len(summaries),
        "mean_soft_penalty_selected_rate": sum(item.get("soft_penalty_selected_rate", 0.0) for item in summaries)
        / len(summaries),
        "mean_topk_mediator_replacement_rate": sum(
            item.get("topk_mediator_replacement_rate", 0.0) for item in summaries
        )
        / len(summaries),
        "mean_topk_selected_rank_mean": _weighted_topk_rank_mean(summaries),
        "mean_topk_critical_block_avoided_rate": sum(
            item.get("topk_critical_block_avoided_rate", 0.0) for item in summaries
        )
        / len(summaries),
        "mean_topk_fallback_sleep_rate": sum(item.get("topk_fallback_sleep_rate", 0.0) for item in summaries)
        / len(summaries),
        "mean_topk_action_deviation_cost": sum(item.get("topk_action_deviation_cost", 0.0) for item in summaries)
        / len(summaries),
        "mean_pref_loss_coef": _mean_present(
            summaries,
            "pref_loss_coef",
            "preference_loss_coef",
            "action_preference_loss_coef",
        ),
        "mean_pref_loss_value": _mean_present(
            summaries,
            "pref_loss_value",
            "loss_pref",
            "preference_loss_value",
            "action_preference_loss_value",
            "action_preference_loss",
        ),
        "mean_intent_entropy_coef": _mean_present(summaries, "intent_entropy_coef"),
        "mean_train_intent_entropy": _mean_present(summaries, "train_intent_entropy"),
        "mean_weighted_intent_entropy_bonus": _mean_present(summaries, "weighted_intent_entropy_bonus"),
        "mean_intent_balance_coef": _mean_present(summaries, "intent_balance_coef"),
        "mean_intent_balance_temperature": _mean_present(summaries, "intent_balance_temperature"),
        "mean_intent_balance_loss": _mean_present(summaries, "intent_balance_loss"),
        "mean_weighted_intent_balance_loss": _mean_present(summaries, "weighted_intent_balance_loss"),
        "mean_intent_margin_coef": _mean_present(summaries, "intent_margin_coef"),
        "mean_intent_margin_target": _mean_present(summaries, "intent_margin_target"),
        "mean_intent_margin_loss": _mean_present(summaries, "intent_margin_loss"),
        "mean_weighted_intent_margin_loss": _mean_present(summaries, "weighted_intent_margin_loss"),
        "mean_train_intent_top1_margin": _mean_present(summaries, "mean_train_intent_top1_margin"),
        "mean_intent_top1_margin": _mean_present(summaries, "mean_intent_top1_margin"),
        "mean_eval_intent_top1_margin": _mean_present(summaries, "mean_eval_intent_top1_margin"),
        "mean_intent_prob_entropy": _mean_present(summaries, "mean_intent_prob_entropy"),
        "mean_intent_tiebreak_rate": _mean_present(summaries, "intent_tiebreak_rate"),
        "mean_agent_intent_collapse_count": _mean_present(summaries, "agent_intent_collapse_count"),
        "mean_intent_entropy": sum(item.get("intent_entropy", 0.0) for item in summaries) / len(summaries),
        "mean_restore_action_rate": sum(item.get("restore_action_rate", 0.0) for item in summaries) / len(summaries),
        "mean_traffic_control_action_rate": sum(item.get("traffic_control_action_rate", 0.0) for item in summaries)
        / len(summaries),
    }


def _mean_present(summaries: list[dict[str, Any]], *field_names: str) -> float | str:
    values: list[float] = []
    for item in summaries:
        for field_name in field_names:
            value = item.get(field_name)
            if value in (None, ""):
                continue
            try:
                values.append(float(value))
            except (TypeError, ValueError):
                continue
            break
    return sum(values) / len(values) if values else ""


def _weighted_topk_rank_mean(summaries: list[dict[str, Any]]) -> float | str:
    selected_count = sum(int(item.get("topk_selected_rank_count", 0) or 0) for item in summaries)
    if selected_count <= 0:
        return ""
    selected_sum = sum(float(item.get("topk_selected_rank_sum", 0.0) or 0.0) for item in summaries)
    return selected_sum / selected_count


def entropy_from_counts(counts: dict[str, int] | Counter[str]) -> float:
    total = sum(float(value) for value in counts.values())
    if total <= 0:
        return 0.0
    entropy = 0.0
    for value in counts.values():
        probability = float(value) / total
        if probability > 0:
            entropy -= probability * math.log(probability)
    return entropy


def _mission_preference_violation(action: Any, preference: Any) -> bool:
    if action.action_type == "BlockTrafficZone":
        source_priority = preference.zone_priority.get(action.source_zone or "", 0.0)
        target_priority = preference.zone_priority.get(action.target_zone or "", 0.0)
        return max(source_priority, target_priority) >= 0.9 and preference.business_disruption_tolerance <= 0.3
    if action.action_type == "Restore":
        return not preference.action_authority.get("Restore", True)
    if action.action_type in {"BlockTrafficZone", "AllowTrafficZone"}:
        return not preference.action_authority.get(action.action_type, True)
    return False


def _preference_block_violation(action: Any, preference: Any) -> bool:
    if action.action_type != "BlockTrafficZone":
        return False
    source_priority = preference.zone_priority.get(action.source_zone or "", 0.0)
    target_priority = preference.zone_priority.get(action.target_zone or "", 0.0)
    critical_tolerance = float(getattr(preference, "critical_block_tolerance", 0.5))
    return max(source_priority, target_priority) >= 0.9 and critical_tolerance <= 0.1
