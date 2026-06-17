from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Protocol

from cage4_eahmarl.envs.action_catalog import StructuredAction


@dataclass(frozen=True)
class ActionCandidate:
    agent: str
    ranked_actions: list[StructuredAction]
    scores: list[float]
    intent: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent": self.agent,
            "ranked_actions": [action.to_dict() for action in self.ranked_actions],
            "scores": self.scores,
            "intent": self.intent,
        }


@dataclass(frozen=True)
class MediationDecision:
    original_actions: dict[str, StructuredAction]
    mediated_actions: dict[str, StructuredAction]
    changed_agents: list[str]
    reasons: dict[str, str]
    conflict_types: list[str]
    score_terms: dict[str, float]

    def to_dict(self) -> dict[str, Any]:
        return {
            "original_actions": {agent: action.to_dict() for agent, action in self.original_actions.items()},
            "mediated_actions": {agent: action.to_dict() for agent, action in self.mediated_actions.items()},
            "changed_agents": self.changed_agents,
            "reasons": self.reasons,
            "conflict_types": self.conflict_types,
            "score_terms": self.score_terms,
        }


class Mediator(Protocol):
    def mediate(self, actions: dict[str, int], preferences: dict[str, Any] | None = None) -> MediationDecision:
        ...

    def mediate_candidates(
        self,
        actions: dict[str, int],
        candidates: dict[str, ActionCandidate],
        preferences: dict[str, Any] | None = None,
    ) -> MediationDecision:
        ...
