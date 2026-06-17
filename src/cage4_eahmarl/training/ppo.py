from __future__ import annotations

from dataclasses import dataclass

import torch
from torch import nn
from torch.distributions import Categorical


def masked_logits(logits: torch.Tensor, mask: torch.Tensor) -> torch.Tensor:
    mask_bool = mask.bool()
    if logits.dim() == 1:
        if not torch.any(mask_bool):
            mask_bool = torch.zeros_like(mask_bool)
            mask_bool[0] = True
        return logits.masked_fill(~mask_bool, torch.finfo(logits.dtype).min)
    valid_rows = torch.any(mask_bool, dim=-1)
    if not torch.all(valid_rows):
        mask_bool = mask_bool.clone()
        mask_bool[~valid_rows, 0] = True
    return logits.masked_fill(~mask_bool, torch.finfo(logits.dtype).min)


class MaskedCategorical:
    def __init__(self, logits: torch.Tensor, mask: torch.Tensor):
        self.distribution = Categorical(logits=masked_logits(logits, mask))

    def sample(self) -> torch.Tensor:
        return self.distribution.sample()

    def log_prob(self, actions: torch.Tensor) -> torch.Tensor:
        return self.distribution.log_prob(actions)

    def entropy(self) -> torch.Tensor:
        return self.distribution.entropy()


def action_preference_loss(
    action_logits: torch.Tensor,
    action_penalties: torch.Tensor,
    mask: torch.Tensor | None = None,
) -> torch.Tensor:
    if mask is not None:
        mask = mask.to(device=action_logits.device, dtype=torch.bool)
    scored_logits = masked_logits(action_logits, mask) if mask is not None else action_logits
    penalties = action_penalties.to(device=action_logits.device, dtype=action_logits.dtype)
    probabilities = torch.softmax(scored_logits, dim=-1)
    return torch.sum(probabilities * penalties, dim=-1).mean()


def intent_balance_loss(
    intent_logits: torch.Tensor,
    agent_ids: list[str] | tuple[str, ...] | None,
    dominance_threshold: float = 0.65,
    temperature: float = 1.0,
) -> torch.Tensor:
    if intent_logits.numel() == 0:
        return intent_logits.sum() * 0.0
    if temperature <= 0.0:
        raise ValueError("temperature must be positive")
    if not agent_ids:
        agent_ids = ["all"] * int(intent_logits.shape[0])
    if len(agent_ids) != int(intent_logits.shape[0]):
        raise ValueError("agent_ids length must match intent_logits batch size")
    probabilities = torch.softmax(intent_logits / float(temperature), dim=-1)
    losses = []
    for agent in sorted(set(agent_ids)):
        indexes = [index for index, value in enumerate(agent_ids) if value == agent]
        agent_probs = probabilities[indexes].mean(dim=0)
        losses.append(torch.relu(agent_probs - float(dominance_threshold)).pow(2).sum())
    return torch.stack(losses).mean() if losses else intent_logits.sum() * 0.0


def intent_margin_loss(intent_logits: torch.Tensor, margin_target: float = 0.25) -> torch.Tensor:
    if intent_logits.shape[-1] < 2:
        return intent_logits.sum() * 0.0
    top2 = torch.topk(intent_logits, k=2, dim=-1).values
    margins = top2[..., 0] - top2[..., 1]
    return torch.relu(margins - float(margin_target)).pow(2).mean()


def mean_intent_top1_margin(intent_logits: torch.Tensor) -> torch.Tensor:
    if intent_logits.shape[-1] < 2:
        return intent_logits.sum() * 0.0
    top2 = torch.topk(intent_logits, k=2, dim=-1).values
    return (top2[..., 0] - top2[..., 1]).mean()


@dataclass
class PpoBatch:
    obs: torch.Tensor
    actions: torch.Tensor
    masks: torch.Tensor
    old_log_probs: torch.Tensor
    returns: torch.Tensor
    advantages: torch.Tensor


def normalize_advantages(advantages: torch.Tensor) -> torch.Tensor:
    if advantages.numel() <= 1:
        return advantages
    return (advantages - advantages.mean()) / (advantages.std(unbiased=False) + 1e-8)


def ppo_update(
    policy: nn.Module,
    optimizer: torch.optim.Optimizer,
    batch: PpoBatch,
    clip_ratio: float = 0.2,
    value_coef: float = 0.5,
    entropy_coef: float = 0.01,
) -> dict[str, float]:
    logits, values = policy(batch.obs)
    dist = MaskedCategorical(logits, batch.masks)
    log_probs = dist.log_prob(batch.actions)
    ratio = torch.exp(log_probs - batch.old_log_probs)
    advantages = normalize_advantages(batch.advantages)
    clipped = torch.clamp(ratio, 1.0 - clip_ratio, 1.0 + clip_ratio) * advantages
    policy_loss = -torch.min(ratio * advantages, clipped).mean()
    value_loss = torch.nn.functional.mse_loss(values.squeeze(-1), batch.returns)
    entropy = dist.entropy().mean()
    loss = policy_loss + value_coef * value_loss - entropy_coef * entropy

    optimizer.zero_grad(set_to_none=True)
    loss.backward()
    torch.nn.utils.clip_grad_norm_(policy.parameters(), 1.0)
    optimizer.step()

    return {
        "loss": float(loss.detach().cpu()),
        "policy_loss": float(policy_loss.detach().cpu()),
        "value_loss": float(value_loss.detach().cpu()),
        "entropy": float(entropy.detach().cpu()),
    }
