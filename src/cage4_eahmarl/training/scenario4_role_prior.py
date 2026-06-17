"""Scenario4 public-topology role priors for fair KEEP-chasing experiments."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Mapping

import torch


# Intent order used by GraphHierarchicalActorCritic in this project.
DEFAULT_INTENTS: tuple[str, ...] = (
    "Monitor",
    "Investigate",
    "Recover",
    "ControlTraffic",
    "Deceive",
    "Stabilize",
)

# Small, public-topology role biases. These are deliberately weak by default and
# should be swept in {0.05, 0.10, 0.20, 0.40}; no KEEP teacher signal is used.
SCENARIO4_ROLE_PRIOR: dict[str, dict[str, float]] = {
    "blue_agent_0": {"Recover": 1.0, "Investigate": 0.5, "Deceive": 0.25},
    "blue_agent_1": {"Recover": 0.75, "Monitor": 0.5, "Investigate": 0.25},
    "blue_agent_2": {"Recover": 1.0, "Investigate": 0.5, "Deceive": 0.25},
    "blue_agent_3": {"Recover": 0.75, "Monitor": 0.5, "Investigate": 0.25},
    "blue_agent_4": {"ControlTraffic": 0.75, "Investigate": 0.5, "Monitor": 0.25},
}


@dataclass(frozen=True)
class RolePriorDetails:
    agent: str
    coef: float
    bias: list[float]
    active: bool

    def to_dict(self) -> dict[str, object]:
        return {
            "agent": self.agent,
            "coef": self.coef,
            "bias": self.bias,
            "active": self.active,
        }


def scenario4_role_prior_bias(
    agent: str,
    *,
    coef: float = 0.0,
    intents: tuple[str, ...] = DEFAULT_INTENTS,
    prior: Mapping[str, Mapping[str, float]] = SCENARIO4_ROLE_PRIOR,
) -> RolePriorDetails:
    raw = prior.get(agent, {})
    bias = [float(coef) * float(raw.get(intent, 0.0)) for intent in intents]
    return RolePriorDetails(agent=agent, coef=float(coef), bias=bias, active=coef > 0.0 and any(bias))


def apply_scenario4_role_prior(
    intent_logits: torch.Tensor,
    agent: str,
    *,
    coef: float = 0.0,
    intents: tuple[str, ...] = DEFAULT_INTENTS,
) -> tuple[torch.Tensor, RolePriorDetails]:
    details = scenario4_role_prior_bias(agent, coef=coef, intents=intents)
    if not details.active:
        return intent_logits, details
    bias = torch.as_tensor(details.bias, dtype=intent_logits.dtype, device=intent_logits.device)
    while bias.ndim < intent_logits.ndim:
        bias = bias.unsqueeze(0)
    return intent_logits + bias, details
