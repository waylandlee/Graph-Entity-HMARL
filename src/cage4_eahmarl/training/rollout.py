from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np
import torch


@dataclass
class Transition:
    obs: np.ndarray
    action: int
    mask: list[bool]
    log_prob: float
    value: float
    reward: float
    done: bool
    agent: str
    intent: str | None = None
    preference_vector: np.ndarray | None = None
    graph: dict[str, Any] | None = None
    global_obs: np.ndarray | None = None
    policy_weight: float = 1.0
    action_metadata: dict[str, Any] | None = None


@dataclass
class RolloutBuffer:
    transitions: list[Transition] = field(default_factory=list)

    def add(self, transition: Transition) -> None:
        self.transitions.append(transition)

    def clear(self) -> None:
        self.transitions.clear()

    def flat_tensors(self, gamma: float = 0.99) -> tuple[torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor, torch.Tensor]:
        returns = []
        running = 0.0
        for transition in reversed(self.transitions):
            running = transition.reward + gamma * running * (1.0 - float(transition.done))
            returns.append(running)
        returns = list(reversed(returns))
        obs = torch.as_tensor(np.stack([t.obs for t in self.transitions]), dtype=torch.float32)
        actions = torch.as_tensor([t.action for t in self.transitions], dtype=torch.long)
        masks = torch.as_tensor(np.asarray([t.mask for t in self.transitions]), dtype=torch.bool)
        old_log_probs = torch.as_tensor([t.log_prob for t in self.transitions], dtype=torch.float32)
        returns_t = torch.as_tensor(returns, dtype=torch.float32)
        values = torch.as_tensor([t.value for t in self.transitions], dtype=torch.float32)
        advantages = returns_t - values
        return obs, actions, masks, old_log_probs, returns_t, advantages
