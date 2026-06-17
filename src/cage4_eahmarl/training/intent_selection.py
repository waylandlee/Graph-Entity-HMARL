from __future__ import annotations

from dataclasses import dataclass
import math
from typing import Mapping, Sequence

import torch

from cage4_eahmarl.models.hierarchical_policy import INTENTS


AGENT_RESPONSIBILITY_ORDER = {
    "blue_agent_0": ["Monitor", "Investigate", "Stabilize", "Deceive", "Recover", "ControlTraffic"],
    "blue_agent_1": ["Recover", "Investigate", "Stabilize", "Monitor", "ControlTraffic", "Deceive"],
    "blue_agent_2": ["ControlTraffic", "Monitor", "Investigate", "Stabilize", "Recover", "Deceive"],
    "blue_agent_3": ["Investigate", "Stabilize", "Monitor", "Deceive", "ControlTraffic", "Recover"],
    "blue_agent_4": ["Investigate", "ControlTraffic", "Monitor", "Recover", "Stabilize", "Deceive"],
}

MISSION_PHASE_ORDER = {
    1: ["Investigate", "Monitor", "Recover", "Stabilize", "ControlTraffic", "Deceive"],
    2: ["Investigate", "ControlTraffic", "Recover", "Monitor", "Stabilize", "Deceive"],
}


@dataclass(frozen=True)
class IntentSelectionDecision:
    selected_index: int
    argmax_index: int
    candidate_indices: list[int]
    score_terms: dict[str, float]
    reason: str

    @property
    def selected_intent(self) -> str:
        return INTENTS[self.selected_index]

    @property
    def argmax_intent(self) -> str:
        return INTENTS[self.argmax_index]

    @property
    def candidate_intents(self) -> list[str]:
        return [INTENTS[index] for index in self.candidate_indices]

    @property
    def applied(self) -> bool:
        return self.selected_index != self.argmax_index


def candidate_intent_indices(intent_logits: torch.Tensor, margin: float) -> list[int]:
    logits = intent_logits.detach().float().reshape(-1)
    if logits.numel() == 0:
        return []
    top_value = torch.max(logits)
    threshold = max(float(margin), 0.0)
    return [
        int(index)
        for index, value in enumerate(logits.tolist())
        if float(top_value.item()) - float(value) <= threshold
    ]


def select_intent(
    intent_logits: torch.Tensor,
    agent: str,
    mission_phase: int,
    mode: str = "argmax",
    margin: float = 0.0,
    action_scores: Mapping[int, float] | None = None,
    relation_scores: Mapping[int | str, float] | None = None,
) -> IntentSelectionDecision:
    logits = intent_logits.detach().float().reshape(-1)
    argmax_index = int(torch.argmax(logits).item())
    candidates = candidate_intent_indices(logits, margin)
    if mode == "argmax" or len(candidates) <= 1:
        return IntentSelectionDecision(
            selected_index=argmax_index,
            argmax_index=argmax_index,
            candidate_indices=candidates or [argmax_index],
            score_terms={INTENTS[argmax_index]: float(logits[argmax_index].item())},
            reason="argmax",
        )
    relation_modes = {"relation_evidence", "relation_evidence_audit"}
    if mode not in {"responsibility", "action_responsibility", *relation_modes}:
        raise ValueError(f"Unknown intent selection mode: {mode}")

    order = _responsibility_order(agent, int(mission_phase))
    if mode in relation_modes and not any(_relation_bonus(index, relation_scores) > 1e-8 for index in candidates):
        return IntentSelectionDecision(
            selected_index=argmax_index,
            argmax_index=argmax_index,
            candidate_indices=candidates,
            score_terms={INTENTS[argmax_index]: float(logits[argmax_index].item())},
            reason=f"{mode}_no_signal",
        )

    score_terms: dict[str, float] = {}
    best_index = argmax_index
    best_score = float("-inf")
    for index in candidates:
        intent = INTENTS[index]
        logit_score = float(logits[index].item())
        responsibility_bonus = _responsibility_bonus(intent, order)
        action_score = 0.0
        if mode == "action_responsibility":
            action_score = float((action_scores or {}).get(index, float("-inf")))
        if mode in relation_modes:
            action_score = float((action_scores or {}).get(index, 0.0) or 0.0)
            relation_bonus = _relation_bonus(index, relation_scores)
            if relation_bonus <= 0.0 or (
                mode == "relation_evidence"
                and _action_score_too_weak(index, argmax_index, action_score, action_scores)
            ):
                score_terms[intent] = -1e9
                continue
            else:
                score = relation_bonus + 0.10 * responsibility_bonus + 0.001 * action_score + 0.01 * logit_score
        else:
            score = action_score + responsibility_bonus + 0.01 * logit_score
        score_terms[intent] = score
        if score > best_score or (score == best_score and index == argmax_index):
            best_score = score
            best_index = index

    return IntentSelectionDecision(
        selected_index=best_index,
        argmax_index=argmax_index,
        candidate_indices=candidates,
        score_terms=score_terms,
        reason=mode,
    )


def _responsibility_order(agent: str, mission_phase: int) -> list[str]:
    order: list[str] = []
    for intent in AGENT_RESPONSIBILITY_ORDER.get(agent, INTENTS):
        if intent not in order:
            order.append(intent)
    for intent in MISSION_PHASE_ORDER.get(mission_phase, []):
        if intent not in order:
            order.append(intent)
    for intent in INTENTS:
        if intent not in order:
            order.append(intent)
    return order


def _responsibility_bonus(intent: str, order: Sequence[str]) -> float:
    try:
        rank = order.index(intent)
    except ValueError:
        return 0.0
    return 0.05 * (len(order) - rank) / max(1, len(order))


def _relation_bonus(index: int, relation_scores: Mapping[int | str, float] | None) -> float:
    if not relation_scores:
        return 0.0
    if index in relation_scores:
        return float(relation_scores[index])
    intent = INTENTS[index]
    return float(relation_scores.get(intent, 0.0))


def _action_score_too_weak(
    index: int,
    argmax_index: int,
    action_score: float,
    action_scores: Mapping[int, float] | None,
    tolerance: float = 0.05,
) -> bool:
    if index == argmax_index or not action_scores:
        return False
    argmax_action_score = float(action_scores.get(argmax_index, float("nan")))
    if not math.isfinite(action_score) or not math.isfinite(argmax_action_score):
        return True
    return action_score < argmax_action_score - float(tolerance)
