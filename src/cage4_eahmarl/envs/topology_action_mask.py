"""Scenario4 topology-aware action masking for fair KEEP-chasing experiments."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Iterable

from cage4_eahmarl.envs.action_catalog import ActionCatalog, StructuredAction
from cage4_eahmarl.envs.scenario4_topology import (
    agent_owns_subnet,
    agent_responsibility_score,
    host_subnet,
    mission_critical_zone,
    traffic_edge_in_scope,
)


@dataclass(frozen=True)
class TopologyMaskDecision:
    action_index: int
    allowed: bool
    reason: str
    responsibility_score: float


@dataclass(frozen=True)
class TopologyMaskResult:
    agent: str
    mode: str
    mask: list[bool]
    decisions: list[TopologyMaskDecision]

    @property
    def allowed_count(self) -> int:
        return sum(self.mask)

    @property
    def total_count(self) -> int:
        return len(self.mask)

    @property
    def blocked_count(self) -> int:
        return max(0, self.total_count - self.allowed_count)

    @property
    def reason_counts(self) -> dict[str, int]:
        return dict(Counter(d.reason for d in self.decisions))

    @property
    def blocked_reason_counts(self) -> dict[str, int]:
        return dict(Counter(d.reason for d in self.decisions if not d.allowed))

    def to_summary(self, *, max_examples: int = 5) -> dict[str, object]:
        """Return a compact per-agent mask audit suitable for long rollouts.

        The full decision table can contain hundreds of rows per agent and step.
        Long 500-step CAGE4 evaluations therefore become noisy and unnecessarily
        large if every row is persisted.  This summary preserves the audit signal
        needed for fairness/debugging while keeping ``action_selection.jsonl``
        small enough for matrix runs.
        """

        blocked_examples = [
            {
                "action_index": d.action_index,
                "reason": d.reason,
                "responsibility_score": d.responsibility_score,
            }
            for d in self.decisions
            if not d.allowed and d.reason != "base_mask_false"
        ][: max(0, max_examples)]
        return {
            "agent": self.agent,
            "mode": self.mode,
            "total_count": self.total_count,
            "allowed_count": self.allowed_count,
            "blocked_count": self.blocked_count,
            "reason_counts": self.reason_counts,
            "blocked_reason_counts": self.blocked_reason_counts,
            "blocked_examples": blocked_examples,
        }

    def to_records(self) -> list[dict[str, object]]:
        return [
            {
                "agent": self.agent,
                "mode": self.mode,
                "action_index": d.action_index,
                "allowed": d.allowed,
                "reason": d.reason,
                "responsibility_score": d.responsibility_score,
            }
            for d in self.decisions
        ]


def scenario4_action_allowed(
    agent: str,
    action: StructuredAction,
    *,
    mode: str = "soft",
    allow_cross_group_host_actions: bool = False,
    allow_block_mission_critical: bool = False,
) -> tuple[bool, str, float]:
    """Return whether an action is allowed by public Scenario4 topology prior.

    Modes:
    - ``off``: no topology filtering.
    - ``soft``: keep global actions and in-scope actions; host actions on same group
      may be kept when ``allow_cross_group_host_actions`` is true.
    - ``hard``: require direct subnet ownership for host actions and direct edge
      scope for traffic actions.
    """

    if mode == "off":
        return True, "topology_mask_off", 1.0
    if not action.is_valid or action.is_padding:
        return False, "invalid_or_padding", 0.0
    if action.action_type in {"Sleep", "Monitor"}:
        return True, "global_action", 1.0

    if action.target_kind == "host":
        subnet = host_subnet(action.target_entity)
        score = agent_responsibility_score(agent, subnet)
        if agent_owns_subnet(agent, subnet):
            return True, "owned_host_subnet", score
        if mode == "soft" and allow_cross_group_host_actions and score >= 0.5:
            return True, "same_group_host_subnet", score
        return False, "out_of_scope_host_subnet", score

    if action.target_kind == "traffic_edge":
        score = max(
            agent_responsibility_score(agent, action.source_zone),
            agent_responsibility_score(agent, action.target_zone),
        )
        if action.action_type == "BlockTrafficZone" and not allow_block_mission_critical:
            if mission_critical_zone(action.source_zone) or mission_critical_zone(action.target_zone):
                return False, "block_mission_critical_zone_guard", score
        if traffic_edge_in_scope(agent, action.source_zone, action.target_zone):
            return True, "owned_traffic_edge", score
        return False, "out_of_scope_traffic_edge", score

    # Unknown but valid action types are kept in soft mode and removed in hard mode.
    return (mode == "soft"), "unknown_action_type_soft_keep" if mode == "soft" else "unknown_action_type_hard_drop", 0.0


def scenario4_topology_mask(
    catalog: ActionCatalog,
    agent: str,
    base_mask: Iterable[bool],
    *,
    mode: str = "soft",
    allow_cross_group_host_actions: bool = False,
    allow_block_mission_critical: bool = False,
) -> TopologyMaskResult:
    base = list(base_mask)
    decisions: list[TopologyMaskDecision] = []
    mask: list[bool] = []
    for idx, action in enumerate(catalog.actions_by_agent[agent]):
        base_allowed = idx < len(base) and bool(base[idx])
        if not base_allowed:
            allowed, reason, score = False, "base_mask_false", 0.0
        else:
            allowed, reason, score = scenario4_action_allowed(
                agent,
                action,
                mode=mode,
                allow_cross_group_host_actions=allow_cross_group_host_actions,
                allow_block_mission_critical=allow_block_mission_critical,
            )
        decisions.append(TopologyMaskDecision(idx, allowed, reason, score))
        mask.append(allowed)

    if not any(mask):
        sleep_idx = catalog.sleep_index(agent)
        if sleep_idx < len(mask):
            mask[sleep_idx] = True
            decisions[sleep_idx] = TopologyMaskDecision(sleep_idx, True, "fallback_sleep", 1.0)
    return TopologyMaskResult(agent=agent, mode=mode, mask=mask, decisions=decisions)


def apply_scenario4_topology_mask_to_intent(
    catalog: ActionCatalog,
    agent: str,
    intent_mask: Iterable[bool],
    *,
    mode: str = "soft",
    allow_cross_group_host_actions: bool = False,
    allow_block_mission_critical: bool = False,
) -> TopologyMaskResult:
    return scenario4_topology_mask(
        catalog,
        agent,
        intent_mask,
        mode=mode,
        allow_cross_group_host_actions=allow_cross_group_host_actions,
        allow_block_mission_critical=allow_block_mission_critical,
    )
