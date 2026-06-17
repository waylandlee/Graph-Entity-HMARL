from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import sys

import numpy as np
import torch
from torch.distributions import Categorical

from cage4_eahmarl.envs.action_catalog import ActionCatalog
from cage4_eahmarl.envs.cage4_factory import Cage4EnvConfig, blue_agents, empty_messages, make_cage4_env
from cage4_eahmarl.envs.entity_interface import build_entity_observation
from cage4_eahmarl.envs.graph_builder import HETERO_GRAPH_MODES, build_subnet_graph
from cage4_eahmarl.envs.preferences import (
    combine_action_penalties,
    preference_action_mask_result,
    preference_vector,
)
from cage4_eahmarl.experiments.perturbations import apply_observation_perturbation
from cage4_eahmarl.mediators.rule_mediator import RuleMediator
from cage4_eahmarl.models.flat_policy import CentralCritic, FlatActorCritic
from cage4_eahmarl.models.hierarchical_policy import (
    INTENTS,
    PREFERENCE_DIM,
    GraphHierarchicalActorCritic,
    HierarchicalActorCritic,
)
from cage4_eahmarl.training.logger import RunLogger
from cage4_eahmarl.training.ppo import (
    MaskedCategorical,
    PpoBatch,
    action_preference_loss,
    intent_balance_loss,
    intent_margin_loss,
    mean_intent_top1_margin,
    normalize_advantages,
    ppo_update,
)
from cage4_eahmarl.training.intent_selection import AGENT_RESPONSIBILITY_ORDER
from cage4_eahmarl.training.relation_intent_gate import apply_relation_intent_gate
from cage4_eahmarl.training.rollout import RolloutBuffer, Transition


def _intent_one_hot(intent_idx: int) -> torch.Tensor:
    vec = torch.zeros(len(INTENTS), dtype=torch.float32)
    vec[intent_idx] = 1.0
    return vec


def _with_action_penalties(graph: dict[str, object] | None, action_penalties: np.ndarray) -> dict[str, object]:
    context = dict(graph or {})
    context["action_penalties"] = np.asarray(action_penalties, dtype=np.float32)
    return context


def _with_relation_intent_gate(graph: dict[str, object], details: dict[str, object]) -> dict[str, object]:
    context = dict(graph)
    context["relation_intent_gate"] = details
    context["relation_intent_gate_bias"] = np.asarray(details.get("bias", []), dtype=np.float32)
    return context


def _relation_intent_gate_context(
    env,
    agent: str,
    obs,
    *,
    preference_mode: str,
    actor_graph: dict[str, object],
    actor_graph_mode: str,
    gate_graph_mode: str,
    recent_conflict_count: int = 0,
    recent_conflict_types: dict[str, int] | None = None,
) -> dict[str, object] | None:
    if gate_graph_mode in {"", "same", actor_graph_mode}:
        context = actor_graph.get("agent_context")
        return context if isinstance(context, dict) else None
    gate_graph = _graph_tensors(
        env,
        agent,
        obs,
        preference_mode=preference_mode,
        graph_mode=gate_graph_mode,
        recent_conflict_count=recent_conflict_count,
        recent_conflict_types=recent_conflict_types,
    )
    context = gate_graph.get("agent_context")
    return context if isinstance(context, dict) else None


def _apply_stored_relation_intent_gate(intent_logits: torch.Tensor, graph: dict[str, object]) -> torch.Tensor:
    raw_bias = graph.get("relation_intent_gate_bias")
    if raw_bias is None:
        details = graph.get("relation_intent_gate")
        raw_bias = details.get("bias") if isinstance(details, dict) else None
    if raw_bias is None:
        return intent_logits
    bias = torch.as_tensor(raw_bias, dtype=intent_logits.dtype, device=intent_logits.device)
    while bias.dim() < intent_logits.dim():
        bias = bias.unsqueeze(0)
    return intent_logits + bias


def _transition_action_penalties(transition: Transition, action_dim: int) -> np.ndarray:
    penalties = np.zeros(action_dim, dtype=np.float32)
    graph = transition.graph if isinstance(transition.graph, dict) else {}
    raw_penalties = graph.get("action_penalties")
    if raw_penalties is None:
        return penalties
    values = np.asarray(raw_penalties, dtype=np.float32).reshape(-1)
    size = min(action_dim, values.shape[0])
    penalties[:size] = values[:size]
    return penalties


def _transition_event_metadata(catalog: ActionCatalog, agent: str, action_index: int, graph: dict[str, object] | None) -> dict[str, object]:
    action = catalog.for_action(agent, int(action_index))
    raw_penalties = np.asarray((graph or {}).get("action_penalties", []), dtype=np.float32).reshape(-1)
    selected_penalty = float(raw_penalties[int(action_index)]) if int(action_index) < raw_penalties.shape[0] else 0.0
    return {
        "action_type": action.action_type,
        "target_kind": action.target_kind or "",
        "selected_action_penalty": selected_penalty,
        "selected_action_penalized": selected_penalty > 1e-6,
        "selected_traffic_action": action.action_type in {"BlockTrafficZone", "AllowTrafficZone"},
        "selected_block_traffic_action": action.action_type == "BlockTrafficZone",
        "selected_allow_traffic_action": action.action_type == "AllowTrafficZone",
    }


def _action_penalty_batch(buffer: RolloutBuffer, action_dim: int) -> torch.Tensor:
    return torch.as_tensor(
        np.stack([_transition_action_penalties(transition, action_dim) for transition in buffer.transitions]),
        dtype=torch.float32,
    )


def _policy_weights(buffer: RolloutBuffer) -> torch.Tensor:
    return torch.as_tensor([getattr(transition, "policy_weight", 1.0) for transition in buffer.transitions], dtype=torch.float32)


def _weighted_mean(values: torch.Tensor, weights: torch.Tensor) -> torch.Tensor:
    weights = weights.to(device=values.device, dtype=values.dtype)
    return (values * weights).sum() / weights.sum().clamp_min(1.0)


def _responsibility_target_distribution(agent: str, device: torch.device, dtype: torch.dtype) -> torch.Tensor:
    order = AGENT_RESPONSIBILITY_ORDER.get(agent, INTENTS)
    scores = torch.ones(len(INTENTS), device=device, dtype=dtype)
    for rank, intent in enumerate(order):
        if intent in INTENTS:
            scores[INTENTS.index(intent)] = float(len(INTENTS) - rank)
    return scores / scores.sum().clamp_min(1.0)


def _responsibility_router_prior_loss(intent_details: dict[str, object] | None, agent_ids: list[str]) -> torch.Tensor:
    if not intent_details or intent_details.get("responsibility_router_mode") not in {"learned", "topology"}:
        device = torch.device("cpu")
        return torch.zeros((), dtype=torch.float32, device=device)
    router_logits = intent_details.get("router_logits")
    if not isinstance(router_logits, torch.Tensor):
        return torch.zeros((), dtype=torch.float32)
    if router_logits.numel() == 0:
        return router_logits.sum() * 0.0
    targets = torch.stack(
        [
            _responsibility_target_distribution(agent, router_logits.device, router_logits.dtype)
            for agent in agent_ids
        ]
    )
    log_probs = torch.log_softmax(router_logits, dim=-1)
    return -(targets * log_probs).sum(dim=-1).mean()


def _training_metric_row(
    update: int,
    rollout_steps: int,
    total_actions: int,
    mediator_interventions: int,
    losses: dict[str, float],
    action_type_counts: Counter[str],
    intent_counts: Counter[str],
    relation_action_penalty_coef: float = 0.0,
) -> dict[str, object]:
    record = {
        "episode": update,
        "steps": rollout_steps,
        "done_reason": "training_update",
        "mediator_intervention_rate": mediator_interventions / max(1, total_actions),
        "pref_loss_coef": losses.get("pref_loss_coef", ""),
        "pref_loss_value": losses.get("loss_pref", ""),
        "weighted_loss_pref": losses.get("weighted_loss_pref", ""),
        "relation_action_penalty_coef": relation_action_penalty_coef,
        "loss_base": losses.get("loss_base", ""),
        "policy_loss": losses.get("policy_loss", ""),
        "value_loss": losses.get("value_loss", ""),
        "entropy": losses.get("entropy", ""),
        "intent_entropy_coef": losses.get("intent_entropy_coef", ""),
        "train_intent_entropy": losses.get("train_intent_entropy", ""),
        "weighted_intent_entropy_bonus": losses.get("weighted_intent_entropy_bonus", ""),
        "intent_balance_coef": losses.get("intent_balance_coef", ""),
        "intent_balance_temperature": losses.get("intent_balance_temperature", ""),
        "intent_balance_loss": losses.get("intent_balance_loss", ""),
        "weighted_intent_balance_loss": losses.get("weighted_intent_balance_loss", ""),
        "intent_margin_coef": losses.get("intent_margin_coef", ""),
        "intent_margin_target": losses.get("intent_margin_target", ""),
        "intent_margin_loss": losses.get("intent_margin_loss", ""),
        "weighted_intent_margin_loss": losses.get("weighted_intent_margin_loss", ""),
        "mean_train_intent_top1_margin": losses.get("mean_train_intent_top1_margin", ""),
        "responsibility_router_prior_coef": losses.get("responsibility_router_prior_coef", ""),
        "responsibility_router_prior_loss": losses.get("responsibility_router_prior_loss", ""),
        "weighted_responsibility_router_prior_loss": losses.get("weighted_responsibility_router_prior_loss", ""),
        "critic_risk_aux_coef": losses.get("critic_risk_aux_coef", ""),
        "critic_risk_aux_target_mode": losses.get("critic_risk_aux_target_mode", ""),
        "critic_risk_aux_return_scale": losses.get("critic_risk_aux_return_scale", ""),
        "critic_risk_aux_loss": losses.get("critic_risk_aux_loss", ""),
        "weighted_critic_risk_aux_loss": losses.get("weighted_critic_risk_aux_loss", ""),
        "relation_intent_gate_coef": losses.get("relation_intent_gate_coef", ""),
        "graph_advantage_mode": losses.get("graph_advantage_mode", ""),
        "graph_advantage_baseline": losses.get("graph_advantage_baseline", ""),
        "graph_advantage_mean": losses.get("graph_advantage_mean", ""),
        "graph_advantage_std": losses.get("graph_advantage_std", ""),
        "graph_policy_loss_coef": losses.get("graph_policy_loss_coef", ""),
        "weighted_graph_policy_loss": losses.get("weighted_graph_policy_loss", ""),
        "weighted_graph_entropy_bonus": losses.get("weighted_graph_entropy_bonus", ""),
        "graph_value_loss_coef": losses.get("graph_value_loss_coef", ""),
        "graph_value_nonzero_target_weight": losses.get("graph_value_nonzero_target_weight", ""),
        "value_loss_unweighted": losses.get("value_loss_unweighted", ""),
        "graph_value_target_nonzero_rate": losses.get("graph_value_target_nonzero_rate", ""),
        "graph_value_loss_weight_mean": losses.get("graph_value_loss_weight_mean", ""),
        "weighted_graph_value_loss": losses.get("weighted_graph_value_loss", ""),
        "preference_penalty_mean": losses.get("preference_penalty_mean", ""),
        "preference_penalty_active_rate": losses.get("preference_penalty_active_rate", ""),
        "action_type_distribution": dict(action_type_counts),
        "intent_distribution": dict(intent_counts),
    }
    for key, value in losses.items():
        if str(key).startswith("critic_risk_aux_target_"):
            record[str(key)] = value
    return record


def _preference_for_obs(
    env,
    agent: str,
    obs,
    preference_mode: str,
    recent_conflict_count: int = 0,
    recent_conflict_types: dict[str, int] | None = None,
):
    entity = build_entity_observation(
        env,
        agent,
        obs,
        preference_mode=preference_mode,
        recent_conflict_count=recent_conflict_count,
        recent_conflict_types=recent_conflict_types,
    )
    return entity.preference, np.asarray(preference_vector(entity.preference), dtype=np.float32)


def _graph_tensors(
    env,
    agent: str,
    obs,
    preference_mode: str = "static",
    graph_mode: str = "dynamic",
    recent_conflict_count: int = 0,
    recent_conflict_types: dict[str, int] | None = None,
) -> dict[str, np.ndarray | object]:
    entity = build_entity_observation(
        env,
        agent,
        obs,
        preference_mode=preference_mode,
        recent_conflict_count=recent_conflict_count,
        recent_conflict_types=recent_conflict_types,
    )
    graph = build_subnet_graph(entity, graph_mode=graph_mode)
    return {
        "node_features": graph.node_features,
        "edge_index": graph.edge_index,
        "edge_features": graph.edge_features,
        "node_ids": graph.node_ids,
        "edge_ids": graph.edge_ids,
        "agent_context": graph.agent_context,
        "preference": entity.preference,
        "preference_vector": np.asarray(preference_vector(entity.preference), dtype=np.float32),
    }


def _with_critic_graph(
    graph: dict[str, np.ndarray | object],
    env,
    agent: str,
    obs,
    preference_mode: str,
    actor_graph_mode: str,
    critic_graph_mode: str,
    recent_conflict_count: int = 0,
    recent_conflict_types: dict[str, int] | None = None,
) -> dict[str, np.ndarray | object]:
    if critic_graph_mode in {"", "same", actor_graph_mode}:
        return graph
    critic_graph = _graph_tensors(
        env,
        agent,
        obs,
        preference_mode=preference_mode,
        graph_mode=critic_graph_mode,
        recent_conflict_count=recent_conflict_count,
        recent_conflict_types=recent_conflict_types,
    )
    merged = dict(graph)
    merged["critic_graph_mode"] = critic_graph_mode
    merged["critic_node_features"] = critic_graph["node_features"]
    merged["critic_edge_index"] = critic_graph["edge_index"]
    merged["critic_edge_features"] = critic_graph["edge_features"]
    merged["critic_node_ids"] = critic_graph["node_ids"]
    merged["critic_edge_ids"] = critic_graph["edge_ids"]
    merged["critic_agent_context"] = critic_graph["agent_context"]
    return merged


def _critic_graph_policy_kwargs(graph: dict[str, object]) -> dict[str, torch.Tensor]:
    required = ("critic_node_features", "critic_edge_index", "critic_edge_features")
    if not all(key in graph for key in required):
        return {}
    return {
        "critic_node_features": torch.as_tensor(graph["critic_node_features"], dtype=torch.float32),
        "critic_edge_index": torch.as_tensor(graph["critic_edge_index"], dtype=torch.long),
        "critic_edge_features": torch.as_tensor(graph["critic_edge_features"], dtype=torch.float32),
    }


def _compatible_state_dict(module: torch.nn.Module, state_dict: dict[str, torch.Tensor]) -> dict[str, torch.Tensor]:
    target = module.state_dict()
    return {
        name: tensor
        for name, tensor in state_dict.items()
        if name in target and tuple(target[name].shape) == tuple(tensor.shape)
    }


def _load_initial_checkpoint(
    path: Path,
    policy: torch.nn.Module,
    central_critic: torch.nn.Module | None = None,
) -> dict[str, object]:
    checkpoint = torch.load(path, map_location="cpu", weights_only=True)
    raw_policy_state = checkpoint.get("state_dict") or checkpoint.get("policy_state_dict")
    if not isinstance(raw_policy_state, dict):
        raise ValueError(f"checkpoint has no policy state_dict: {path}")
    policy_state = _compatible_state_dict(policy, raw_policy_state)
    if not policy_state:
        raise ValueError(f"checkpoint has no compatible policy tensors: {path}")
    policy_target_count = len(policy.state_dict())
    policy.load_state_dict(policy_state, strict=False)

    central_loaded = 0
    central_total = 0
    if central_critic is not None:
        central_total = len(central_critic.state_dict())
        raw_central_state = checkpoint.get("central_critic_state_dict")
        if isinstance(raw_central_state, dict):
            central_state = _compatible_state_dict(central_critic, raw_central_state)
            if central_state:
                central_critic.load_state_dict(central_state, strict=False)
                central_loaded = len(central_state)
    return {
        "init_checkpoint": str(path),
        "init_checkpoint_policy_tensors_loaded": len(policy_state),
        "init_checkpoint_policy_tensors_total": policy_target_count,
        "init_checkpoint_policy_tensors_skipped": max(0, policy_target_count - len(policy_state)),
        "init_checkpoint_central_critic_tensors_loaded": central_loaded,
        "init_checkpoint_central_critic_tensors_total": central_total,
    }


def _critic_aux_metadata_targets(graph: dict[str, object] | None) -> np.ndarray:
    if not isinstance(graph, dict):
        return np.zeros(3, dtype=np.float32)
    context = graph.get("critic_agent_context")
    if not isinstance(context, dict):
        context = graph.get("agent_context")
    if not isinstance(context, dict):
        return np.zeros(3, dtype=np.float32)
    subnet_priorities = context.get("subnet_mission_priority")
    priorities = {
        str(subnet): float(priority or 0.0)
        for subnet, priority in (subnet_priorities.items() if isinstance(subnet_priorities, dict) else [])
    }
    mission_risk = max(priorities.values(), default=0.0)
    responsible = context.get("agent_responsible_subnets")
    responsible_ids = {str(subnet) for subnet in responsible} if isinstance(responsible, list) else set()
    responsibility_signal = max((priorities.get(subnet, 0.0) for subnet in responsible_ids), default=0.0)

    traffic_risk = 0.0
    traffic_relations = context.get("traffic_relations")
    if isinstance(traffic_relations, list):
        for relation in traffic_relations:
            if not isinstance(relation, dict) or not bool(relation.get("active", True)):
                continue
            priority = max(float(relation.get("src_priority", 0.0) or 0.0), float(relation.get("dst_priority", 0.0) or 0.0))
            critical = 1.0 if bool(relation.get("mission_critical", False)) else priority
            blocked = 1.0 if bool(relation.get("currently_blocked", False)) else 0.0
            disallowed = 0.5 if not bool(relation.get("intended_allowed", True)) else 0.0
            traffic_risk = max(traffic_risk, min(1.0, critical * max(blocked, disallowed)))
    return np.asarray(
        [
            np.clip(mission_risk, 0.0, 1.0),
            np.clip(traffic_risk, 0.0, 1.0),
            np.clip(responsibility_signal, 0.0, 1.0),
        ],
        dtype=np.float32,
    )


def _critic_aux_targets(
    graph: dict[str, object] | None,
    *,
    mode: str = "metadata",
    reward_to_go: float | None = None,
    reward: float | None = None,
    return_scale: float = 100.0,
    event: dict[str, object] | None = None,
) -> np.ndarray:
    metadata_targets = _critic_aux_metadata_targets(graph)
    if mode == "metadata":
        return metadata_targets
    scale = max(float(return_scale), 1e-6)
    rtg = float(reward_to_go or 0.0)
    step_reward = float(reward or 0.0)
    return_risk = np.clip(-rtg / scale, 0.0, 1.0)
    immediate_risk = np.clip(-step_reward / scale, 0.0, 1.0)
    if mode == "return_risk":
        return np.asarray([return_risk, immediate_risk, metadata_targets[1]], dtype=np.float32)
    if mode == "metadata_return_risk":
        return np.asarray([metadata_targets[0], metadata_targets[1], return_risk], dtype=np.float32)
    if mode == "temporal_return_risk":
        future_return_risk = np.clip(-(rtg - step_reward) / scale, 0.0, 1.0)
        nonzero_return_risk = 1.0 if rtg < -1e-6 else 0.0
        return np.asarray([future_return_risk, immediate_risk, nonzero_return_risk], dtype=np.float32)
    if mode == "event_risk":
        event_context = event or {}
        selected_penalty = float(event_context.get("selected_action_penalty", 0.0) or 0.0)
        negative_reward_event = 1.0 if step_reward < -1e-6 else 0.0
        selected_penalty_event = 1.0 if selected_penalty > 1e-6 else 0.0
        traffic_action_event = 1.0 if bool(event_context.get("selected_traffic_action", False)) else 0.0
        return np.asarray([negative_reward_event, selected_penalty_event, traffic_action_event], dtype=np.float32)
    raise ValueError(f"Unknown critic auxiliary target mode: {mode}")


def _critic_aux_target_names(mode: str) -> tuple[str, str, str]:
    if mode == "return_risk":
        return ("return_risk", "immediate_risk", "traffic_metadata")
    if mode == "metadata_return_risk":
        return ("mission_risk", "traffic_risk", "return_risk")
    if mode == "temporal_return_risk":
        return ("future_return_risk", "immediate_risk", "nonzero_return_flag")
    if mode == "event_risk":
        return ("negative_reward_event", "selected_penalty_event", "traffic_action_event")
    return ("mission_risk", "traffic_risk", "responsibility_signal")


def _critic_aux_target_stats(
    targets: torch.Tensor | None,
    *,
    mode: str,
    active_threshold: float = 1e-6,
) -> dict[str, float]:
    if targets is None or targets.numel() == 0:
        return {"critic_risk_aux_target_count": 0.0}
    target_tensor = targets.detach().float()
    if target_tensor.ndim == 1:
        target_tensor = target_tensor.unsqueeze(0)
    names = _critic_aux_target_names(mode)
    stats: dict[str, float] = {"critic_risk_aux_target_count": float(target_tensor.shape[0])}
    for index, name in enumerate(names):
        if index >= target_tensor.shape[1]:
            continue
        values = target_tensor[:, index]
        prefix = f"critic_risk_aux_target_{name}"
        stats[f"{prefix}_mean"] = float(values.mean().detach())
        stats[f"{prefix}_std"] = float(values.std(unbiased=False).detach()) if values.numel() > 1 else 0.0
        stats[f"{prefix}_active_rate"] = float((values > active_threshold).float().mean().detach())
    return stats


def _discounted_returns(transitions: list[Transition], gamma: float = 0.99) -> list[float]:
    returns = []
    running = 0.0
    for transition in reversed(transitions):
        running = transition.reward + gamma * running * (1.0 - float(transition.done))
        returns.append(running)
    return list(reversed(returns))


def _graph_value_loss_weights(returns: list[float], *, nonzero_target_weight: float = 1.0) -> torch.Tensor:
    return torch.as_tensor(
        [
            float(nonzero_target_weight) if abs(float(ret)) > 1e-9 else 1.0
            for ret in returns
        ],
        dtype=torch.float32,
    )


def _graph_advantages(
    transitions: list[Transition],
    returns: list[float],
    mode: str = "raw",
    baseline: str = "critic",
) -> torch.Tensor:
    if mode not in {"raw", "normalized"}:
        raise ValueError(f"Unknown graph advantage mode: {mode}")
    if baseline not in {"critic", "none"}:
        raise ValueError(f"Unknown graph advantage baseline: {baseline}")
    if baseline == "critic":
        values = [ret - transition.value for transition, ret in zip(transitions, returns, strict=False)]
    else:
        values = returns
    raw = torch.as_tensor(values, dtype=torch.float32)
    return normalize_advantages(raw) if mode == "normalized" else raw


def _select_flat(policy, obs, mask):
    obs_t = torch.as_tensor(obs, dtype=torch.float32).unsqueeze(0)
    mask_t = torch.as_tensor(mask, dtype=torch.bool).unsqueeze(0)
    logits, value = policy(obs_t)
    dist = MaskedCategorical(logits.squeeze(0), mask_t.squeeze(0))
    action = dist.sample()
    return int(action.item()), float(dist.log_prob(action).detach()), float(value.squeeze(0).detach())


def _select_hmarl(
    policy,
    env,
    obs,
    mask,
    catalog: ActionCatalog,
    agent: str,
    preference_mode: str,
    recent_conflict_count: int = 0,
    recent_conflict_types: dict[str, int] | None = None,
    relation_action_penalty_coef: float = 0.0,
    relation_intent_gate_coef: float = 0.0,
):
    preference, pref_vector = _preference_for_obs(
        env,
        agent,
        obs,
        preference_mode=preference_mode,
        recent_conflict_count=recent_conflict_count,
        recent_conflict_types=recent_conflict_types,
    )
    obs_t = torch.as_tensor(obs, dtype=torch.float32).unsqueeze(0)
    pref_t = torch.as_tensor(pref_vector, dtype=torch.float32).unsqueeze(0)
    intent_logits, _, value = policy(obs_t, preference_vector=pref_t, agent_ids=agent)
    intent_dist = Categorical(logits=intent_logits.squeeze(0))
    intent_idx = intent_dist.sample()
    intent = INTENTS[int(intent_idx.item())]
    intent_mask = catalog.intent_mask(agent, intent, mask)
    mask_result = preference_action_mask_result(catalog, agent, intent_mask, preference)
    one_hot = _intent_one_hot(int(intent_idx.item())).unsqueeze(0)
    _, action_logits, value = policy(obs_t, one_hot, preference_vector=pref_t, agent_ids=agent)
    penalties, _ = combine_action_penalties(
        catalog,
        agent,
        mask_result.mask,
        preference,
        relation_action_penalty_coef=relation_action_penalty_coef,
    )
    adjusted_logits = action_logits.squeeze(0) - torch.as_tensor(penalties, dtype=torch.float32)
    action_dist = MaskedCategorical(adjusted_logits, torch.as_tensor(mask_result.mask, dtype=torch.bool))
    action = action_dist.sample()
    log_prob = intent_dist.log_prob(intent_idx) + action_dist.log_prob(action)
    return (
        int(action.item()),
        float(log_prob.detach()),
        float(value.squeeze(0).detach()),
        intent,
        mask_result.mask,
        pref_vector,
        preference,
        np.asarray(penalties, dtype=np.float32),
    )


def _select_graph(
    policy,
    env,
    agent: str,
    obs,
    mask,
    catalog: ActionCatalog,
    preference_mode: str = "static",
    graph_mode: str = "dynamic",
    critic_graph_mode: str = "same",
    recent_conflict_count: int = 0,
    recent_conflict_types: dict[str, int] | None = None,
    relation_action_penalty_coef: float = 0.0,
    relation_intent_gate_coef: float = 0.0,
    relation_intent_gate_graph_mode: str = "same",
    relation_intent_gate_margin: float = 0.0,
    relation_intent_gate_trigger_mode: str = "metadata",
):
    graph = _graph_tensors(
        env,
        agent,
        obs,
        preference_mode=preference_mode,
        graph_mode=graph_mode,
        recent_conflict_count=recent_conflict_count,
        recent_conflict_types=recent_conflict_types,
    )
    graph = _with_critic_graph(
        graph,
        env,
        agent,
        obs,
        preference_mode,
        graph_mode,
        critic_graph_mode,
        recent_conflict_count=recent_conflict_count,
        recent_conflict_types=recent_conflict_types,
    )
    obs_t = torch.as_tensor(obs, dtype=torch.float32).unsqueeze(0)
    node = torch.as_tensor(graph["node_features"], dtype=torch.float32)
    edge_index = torch.as_tensor(graph["edge_index"], dtype=torch.long)
    edge = torch.as_tensor(graph["edge_features"], dtype=torch.float32)
    pref_t = torch.as_tensor(graph["preference_vector"], dtype=torch.float32).unsqueeze(0)
    critic_kwargs = _critic_graph_policy_kwargs(graph)
    intent_logits, _, value = policy(
        obs_t,
        node,
        edge_index,
        edge,
        preference_vector=pref_t,
        agent_ids=agent,
        **critic_kwargs,
    )
    gate_context = _relation_intent_gate_context(
        env,
        agent,
        obs,
        preference_mode=preference_mode,
        actor_graph=graph,
        actor_graph_mode=graph_mode,
        gate_graph_mode=relation_intent_gate_graph_mode,
        recent_conflict_count=recent_conflict_count,
        recent_conflict_types=recent_conflict_types,
    )
    intent_logits, gate_details = apply_relation_intent_gate(
        intent_logits,
        gate_context,
        agent=agent,
        coef=relation_intent_gate_coef,
        margin_threshold=relation_intent_gate_margin,
        trigger_mode=relation_intent_gate_trigger_mode,
    )
    gate_details["graph_mode"] = relation_intent_gate_graph_mode
    graph = _with_relation_intent_gate(graph, gate_details)
    intent_dist = Categorical(logits=intent_logits.squeeze(0))
    intent_idx = intent_dist.sample()
    intent = INTENTS[int(intent_idx.item())]
    intent_mask = catalog.intent_mask(agent, intent, mask)
    mask_result = preference_action_mask_result(catalog, agent, intent_mask, graph["preference"])
    one_hot = _intent_one_hot(int(intent_idx.item())).unsqueeze(0)
    _, action_logits, value = policy(
        obs_t,
        node,
        edge_index,
        edge,
        one_hot,
        preference_vector=pref_t,
        agent_ids=agent,
        **critic_kwargs,
    )
    penalties, _ = combine_action_penalties(
        catalog,
        agent,
        mask_result.mask,
        graph["preference"],
        graph_context=graph,
        relation_action_penalty_coef=relation_action_penalty_coef,
    )
    adjusted_logits = action_logits.squeeze(0) - torch.as_tensor(penalties, dtype=torch.float32)
    action_dist = MaskedCategorical(adjusted_logits, torch.as_tensor(mask_result.mask, dtype=torch.bool))
    action = action_dist.sample()
    log_prob = intent_dist.log_prob(intent_idx) + action_dist.log_prob(action)
    return (
        int(action.item()),
        float(log_prob.detach()),
        float(value.squeeze(0).detach()),
        intent,
        mask_result.mask,
        graph,
        graph["preference_vector"],
        graph["preference"],
        np.asarray(penalties, dtype=np.float32),
    )


def _hmarl_update(
    policy,
    optimizer,
    buffer: RolloutBuffer,
    gamma: float = 0.99,
    pref_loss_coef: float = 0.0,
    intent_entropy_coef: float = 0.0,
    intent_balance_coef: float = 0.0,
    intent_balance_temperature: float = 1.0,
    intent_margin_coef: float = 0.0,
    intent_margin_target: float = 0.25,
    responsibility_router_prior_coef: float = 0.0,
) -> dict[str, float]:
    obs, actions, masks, old_log_probs, returns, advantages = buffer.flat_tensors(gamma=gamma)
    advantages = normalize_advantages(advantages)
    intent_indices = torch.as_tensor([INTENTS.index(t.intent or "Stabilize") for t in buffer.transitions], dtype=torch.long)
    intent_one_hot = torch.nn.functional.one_hot(intent_indices, num_classes=len(INTENTS)).float()
    preferences = torch.as_tensor(np.stack([t.preference_vector for t in buffer.transitions]), dtype=torch.float32)
    agent_ids = [t.agent for t in buffer.transitions]
    outputs = policy(
        obs,
        intent_one_hot,
        preference_vector=preferences,
        agent_ids=agent_ids,
        return_intent_details=responsibility_router_prior_coef > 0.0,
    )
    intent_details = None
    if responsibility_router_prior_coef > 0.0:
        intent_logits, action_logits, values, intent_details = outputs
    else:
        intent_logits, action_logits, values = outputs
    intent_dist = Categorical(logits=intent_logits)
    action_penalties = _action_penalty_batch(buffer, action_logits.shape[-1]).to(action_logits.device)
    policy_weights = _policy_weights(buffer).to(action_logits.device)
    adjusted_action_logits = action_logits - action_penalties
    action_dist = MaskedCategorical(adjusted_action_logits, masks)
    log_probs = intent_dist.log_prob(intent_indices) + action_dist.log_prob(actions)
    ratio = torch.exp(log_probs - old_log_probs)
    clipped = torch.clamp(ratio, 0.8, 1.2) * advantages
    policy_loss = -_weighted_mean(torch.min(ratio * advantages, clipped), policy_weights)
    value_loss = torch.nn.functional.mse_loss(values, returns)
    intent_entropy = _weighted_mean(intent_dist.entropy(), policy_weights)
    entropy = _weighted_mean(intent_dist.entropy() + action_dist.entropy(), policy_weights)
    base_loss = policy_loss + 0.5 * value_loss - 0.01 * entropy
    loss_pref = action_preference_loss(action_logits, action_penalties, masks)
    loss_intent_balance = intent_balance_loss(
        intent_logits,
        agent_ids,
        temperature=intent_balance_temperature,
    )
    loss_intent_margin = intent_margin_loss(intent_logits, margin_target=intent_margin_target)
    loss_router_prior = _responsibility_router_prior_loss(intent_details, agent_ids).to(intent_logits.device)
    train_intent_top1_margin = mean_intent_top1_margin(intent_logits)
    weighted_intent_entropy_bonus = float(intent_entropy_coef) * intent_entropy
    weighted_intent_balance_loss = float(intent_balance_coef) * loss_intent_balance
    weighted_intent_margin_loss = float(intent_margin_coef) * loss_intent_margin
    weighted_router_prior_loss = float(responsibility_router_prior_coef) * loss_router_prior
    loss = base_loss - weighted_intent_entropy_bonus
    if pref_loss_coef:
        loss = loss + float(pref_loss_coef) * loss_pref
    if intent_balance_coef:
        loss = loss + weighted_intent_balance_loss
    if intent_margin_coef:
        loss = loss + weighted_intent_margin_loss
    if responsibility_router_prior_coef:
        loss = loss + weighted_router_prior_loss
    optimizer.zero_grad(set_to_none=True)
    loss.backward()
    torch.nn.utils.clip_grad_norm_(policy.parameters(), 1.0)
    optimizer.step()
    return {
        "loss": float(loss.detach()),
        "loss_base": float(base_loss.detach()),
        "policy_loss": float(policy_loss.detach()),
        "value_loss": float(value_loss.detach()),
        "entropy": float(entropy.detach()),
        "loss_pref": float(loss_pref.detach()),
        "pref_loss_coef": float(pref_loss_coef),
        "weighted_loss_pref": float((float(pref_loss_coef) * loss_pref).detach()),
        "intent_entropy_coef": float(intent_entropy_coef),
        "train_intent_entropy": float(intent_entropy.detach()),
        "weighted_intent_entropy_bonus": float(weighted_intent_entropy_bonus.detach()),
        "intent_balance_coef": float(intent_balance_coef),
        "intent_balance_temperature": float(intent_balance_temperature),
        "intent_balance_loss": float(loss_intent_balance.detach()),
        "weighted_intent_balance_loss": float(weighted_intent_balance_loss.detach()),
        "intent_margin_coef": float(intent_margin_coef),
        "intent_margin_target": float(intent_margin_target),
        "intent_margin_loss": float(loss_intent_margin.detach()),
        "weighted_intent_margin_loss": float(weighted_intent_margin_loss.detach()),
        "mean_train_intent_top1_margin": float(train_intent_top1_margin.detach()),
        "responsibility_router_prior_coef": float(responsibility_router_prior_coef),
        "responsibility_router_prior_loss": float(loss_router_prior.detach()),
        "weighted_responsibility_router_prior_loss": float(weighted_router_prior_loss.detach()),
        "preference_penalty_mean": float(action_penalties.mean().detach()),
        "preference_penalty_active_rate": float((action_penalties > 0).float().mean().detach()),
    }


def _mappo_update(policy, central_critic, optimizer, buffer: RolloutBuffer, gamma: float = 0.99) -> dict[str, float]:
    obs, actions, masks, old_log_probs, returns, _ = buffer.flat_tensors(gamma=gamma)
    policy_weights = _policy_weights(buffer)
    global_obs = torch.as_tensor(
        np.stack([t.global_obs for t in buffer.transitions if t.global_obs is not None]),
        dtype=torch.float32,
    )
    logits, _ = policy(obs)
    dist = MaskedCategorical(logits, masks)
    log_probs = dist.log_prob(actions)
    values = central_critic(global_obs)
    advantages = normalize_advantages(returns - values.detach())
    ratio = torch.exp(log_probs - old_log_probs)
    clipped = torch.clamp(ratio, 0.8, 1.2) * advantages
    policy_loss = -_weighted_mean(torch.min(ratio * advantages, clipped), policy_weights.to(logits.device))
    value_loss = torch.nn.functional.mse_loss(values, returns)
    entropy = _weighted_mean(dist.entropy(), policy_weights.to(logits.device))
    loss = policy_loss + 0.5 * value_loss - 0.01 * entropy
    optimizer.zero_grad(set_to_none=True)
    loss.backward()
    torch.nn.utils.clip_grad_norm_(list(policy.parameters()) + list(central_critic.parameters()), 1.0)
    optimizer.step()
    return {
        "loss": float(loss.detach()),
        "policy_loss": float(policy_loss.detach()),
        "value_loss": float(value_loss.detach()),
        "entropy": float(entropy.detach()),
    }


def _graph_update(
    policy,
    optimizer,
    buffer: RolloutBuffer,
    gamma: float = 0.99,
    pref_loss_coef: float = 0.0,
    intent_entropy_coef: float = 0.0,
    intent_balance_coef: float = 0.0,
    intent_balance_temperature: float = 1.0,
    intent_margin_coef: float = 0.0,
    intent_margin_target: float = 0.25,
    responsibility_router_prior_coef: float = 0.0,
    critic_risk_aux_coef: float = 0.0,
    critic_risk_aux_target_mode: str = "metadata",
    critic_risk_aux_return_scale: float = 100.0,
    graph_advantage_mode: str = "raw",
    graph_advantage_baseline: str = "critic",
    graph_policy_loss_coef: float = 1.0,
    graph_value_loss_coef: float = 0.5,
    graph_value_nonzero_target_weight: float = 1.0,
    relation_intent_gate_coef: float = 0.0,
) -> dict[str, float]:
    returns = _discounted_returns(buffer.transitions, gamma=gamma)
    advantages = _graph_advantages(
        buffer.transitions,
        returns,
        mode=graph_advantage_mode,
        baseline=graph_advantage_baseline,
    )
    policy_losses = []
    value_losses = []
    entropies = []
    intent_entropies = []
    pref_losses = []
    action_penalty_rows = []
    policy_weights = []
    intent_logits_rows = []
    router_prior_losses = []
    critic_aux_logits_rows = []
    critic_aux_target_rows = []
    agent_ids = []
    needs_details = responsibility_router_prior_coef > 0.0 or critic_risk_aux_coef > 0.0
    for transition, ret, advantage_value in zip(buffer.transitions, returns, advantages.tolist(), strict=False):
        obs_t = torch.as_tensor(transition.obs, dtype=torch.float32).unsqueeze(0)
        graph = transition.graph or {}
        node = torch.as_tensor(graph["node_features"], dtype=torch.float32)
        edge_index = torch.as_tensor(graph["edge_index"], dtype=torch.long)
        edge = torch.as_tensor(graph["edge_features"], dtype=torch.float32)
        critic_kwargs = _critic_graph_policy_kwargs(graph)
        preference = torch.as_tensor(transition.preference_vector, dtype=torch.float32).unsqueeze(0)
        intent_idx = INTENTS.index(transition.intent or "Stabilize")
        intent_one_hot = _intent_one_hot(intent_idx).unsqueeze(0)
        outputs = policy(
            obs_t,
            node,
            edge_index,
            edge,
            intent_one_hot,
            preference_vector=preference,
            agent_ids=transition.agent,
            return_intent_details=responsibility_router_prior_coef > 0.0,
            return_critic_details=critic_risk_aux_coef > 0.0,
            **critic_kwargs,
        )
        if needs_details:
            intent_logits, action_logits, value, intent_details = outputs
            if critic_risk_aux_coef > 0.0:
                critic_aux_logits = intent_details.get("critic_aux_logits")
                if isinstance(critic_aux_logits, torch.Tensor):
                    critic_aux_logits_rows.append(critic_aux_logits.squeeze(0))
                    critic_aux_target_rows.append(
                        torch.as_tensor(
                            _critic_aux_targets(
                                graph,
                                mode=critic_risk_aux_target_mode,
                                reward_to_go=ret,
                                reward=transition.reward,
                                return_scale=critic_risk_aux_return_scale,
                                event=getattr(transition, "action_metadata", None),
                            ),
                            dtype=torch.float32,
                        )
                    )
        if responsibility_router_prior_coef > 0.0:
            router_prior_losses.append(
                _responsibility_router_prior_loss(intent_details, [str(transition.agent)])
            )
        elif not needs_details:
            intent_logits, action_logits, value = outputs
        if relation_intent_gate_coef > 0.0:
            intent_logits = _apply_stored_relation_intent_gate(intent_logits, graph)
        intent_dist = Categorical(logits=intent_logits.squeeze(0))
        action_penalties = torch.as_tensor(
            _transition_action_penalties(transition, action_logits.shape[-1]),
            dtype=torch.float32,
        )
        adjusted_action_logits = action_logits.squeeze(0) - action_penalties
        action_dist = MaskedCategorical(adjusted_action_logits, torch.as_tensor(transition.mask, dtype=torch.bool))
        action_t = torch.as_tensor(transition.action, dtype=torch.long)
        log_prob = intent_dist.log_prob(torch.as_tensor(intent_idx)) + action_dist.log_prob(action_t)
        advantage = torch.as_tensor(advantage_value, dtype=torch.float32)
        ratio = torch.exp(log_prob - torch.as_tensor(transition.log_prob, dtype=torch.float32))
        policy_loss = -torch.min(ratio * advantage, torch.clamp(ratio, 0.8, 1.2) * advantage)
        policy_weight = torch.as_tensor(getattr(transition, "policy_weight", 1.0), dtype=torch.float32)
        value_loss = torch.nn.functional.mse_loss(value.squeeze(0), torch.as_tensor(ret, dtype=torch.float32))
        entropy = intent_dist.entropy() + action_dist.entropy()
        intent_entropy = intent_dist.entropy()
        loss_pref = action_preference_loss(
            action_logits.squeeze(0),
            action_penalties,
            torch.as_tensor(transition.mask, dtype=torch.bool),
        )
        policy_losses.append(policy_loss * policy_weight)
        value_losses.append(value_loss)
        entropies.append(entropy * policy_weight)
        intent_entropies.append(intent_entropy * policy_weight)
        pref_losses.append(loss_pref)
        action_penalty_rows.append(action_penalties)
        policy_weights.append(policy_weight)
        intent_logits_rows.append(intent_logits.squeeze(0))
        agent_ids.append(str(transition.agent))
    policy_weight_sum = torch.stack(policy_weights).sum().clamp_min(1.0)
    policy_loss = torch.stack(policy_losses).sum() / policy_weight_sum
    value_loss_raw = torch.stack(value_losses).mean()
    value_loss_weights = _graph_value_loss_weights(
        list(returns),
        nonzero_target_weight=graph_value_nonzero_target_weight,
    ).to(value_loss_raw.device)
    value_loss = (torch.stack(value_losses) * value_loss_weights).sum() / value_loss_weights.sum().clamp_min(1.0)
    entropy = torch.stack(entropies).sum() / policy_weight_sum
    intent_entropy = torch.stack(intent_entropies).sum() / policy_weight_sum
    loss_pref = torch.stack(pref_losses).mean()
    intent_logits_batch = torch.stack(intent_logits_rows)
    loss_intent_balance = intent_balance_loss(
        intent_logits_batch,
        agent_ids,
        temperature=intent_balance_temperature,
    )
    loss_intent_margin = intent_margin_loss(intent_logits_batch, margin_target=intent_margin_target)
    loss_router_prior = (
        torch.stack(router_prior_losses).mean()
        if router_prior_losses
        else intent_logits_batch.sum() * 0.0
    )
    if critic_aux_logits_rows:
        critic_aux_logits = torch.stack(critic_aux_logits_rows)
        critic_aux_targets = torch.stack(critic_aux_target_rows).to(critic_aux_logits.device)
        loss_critic_aux = torch.nn.functional.mse_loss(torch.sigmoid(critic_aux_logits), critic_aux_targets)
        critic_aux_target_stats = _critic_aux_target_stats(
            critic_aux_targets,
            mode=critic_risk_aux_target_mode,
        )
    else:
        loss_critic_aux = intent_logits_batch.sum() * 0.0
        critic_aux_target_stats = _critic_aux_target_stats(None, mode=critic_risk_aux_target_mode)
    train_intent_top1_margin = mean_intent_top1_margin(intent_logits_batch)
    weighted_policy_loss = float(graph_policy_loss_coef) * policy_loss
    weighted_entropy_bonus = float(graph_policy_loss_coef) * 0.01 * entropy
    weighted_value_loss = float(graph_value_loss_coef) * value_loss
    base_loss = weighted_policy_loss + weighted_value_loss - weighted_entropy_bonus
    weighted_pref_loss = float(graph_policy_loss_coef) * float(pref_loss_coef) * loss_pref
    weighted_intent_entropy_bonus = float(graph_policy_loss_coef) * float(intent_entropy_coef) * intent_entropy
    weighted_intent_balance_loss = float(graph_policy_loss_coef) * float(intent_balance_coef) * loss_intent_balance
    weighted_intent_margin_loss = float(graph_policy_loss_coef) * float(intent_margin_coef) * loss_intent_margin
    weighted_router_prior_loss = (
        float(graph_policy_loss_coef) * float(responsibility_router_prior_coef) * loss_router_prior
    )
    weighted_critic_aux_loss = float(critic_risk_aux_coef) * loss_critic_aux
    loss = base_loss - weighted_intent_entropy_bonus
    if pref_loss_coef:
        loss = loss + weighted_pref_loss
    if intent_balance_coef:
        loss = loss + weighted_intent_balance_loss
    if intent_margin_coef:
        loss = loss + weighted_intent_margin_loss
    if responsibility_router_prior_coef:
        loss = loss + weighted_router_prior_loss
    if critic_risk_aux_coef:
        loss = loss + weighted_critic_aux_loss
    action_penalties = torch.stack(action_penalty_rows)
    optimizer.zero_grad(set_to_none=True)
    loss.backward()
    torch.nn.utils.clip_grad_norm_(policy.parameters(), 1.0)
    optimizer.step()
    losses = {
        "loss": float(loss.detach()),
        "loss_base": float(base_loss.detach()),
        "policy_loss": float(policy_loss.detach()),
        "graph_policy_loss_coef": float(graph_policy_loss_coef),
        "weighted_graph_policy_loss": float(weighted_policy_loss.detach()),
        "weighted_graph_entropy_bonus": float(weighted_entropy_bonus.detach()),
        "value_loss": float(value_loss.detach()),
        "value_loss_unweighted": float(value_loss_raw.detach()),
        "graph_value_loss_coef": float(graph_value_loss_coef),
        "graph_value_nonzero_target_weight": float(graph_value_nonzero_target_weight),
        "graph_value_target_nonzero_rate": float((value_loss_weights > 1.0).float().mean().detach()),
        "graph_value_loss_weight_mean": float(value_loss_weights.mean().detach()),
        "weighted_graph_value_loss": float(weighted_value_loss.detach()),
        "graph_advantage_mode": graph_advantage_mode,
        "graph_advantage_baseline": graph_advantage_baseline,
        "graph_advantage_mean": float(advantages.mean().detach()),
        "graph_advantage_std": float(advantages.std(unbiased=False).detach()) if advantages.numel() > 1 else 0.0,
        "entropy": float(entropy.detach()),
        "loss_pref": float(loss_pref.detach()),
        "pref_loss_coef": float(pref_loss_coef),
        "weighted_loss_pref": float(weighted_pref_loss.detach()),
        "intent_entropy_coef": float(intent_entropy_coef),
        "train_intent_entropy": float(intent_entropy.detach()),
        "weighted_intent_entropy_bonus": float(weighted_intent_entropy_bonus.detach()),
        "intent_balance_coef": float(intent_balance_coef),
        "intent_balance_temperature": float(intent_balance_temperature),
        "intent_balance_loss": float(loss_intent_balance.detach()),
        "weighted_intent_balance_loss": float(weighted_intent_balance_loss.detach()),
        "intent_margin_coef": float(intent_margin_coef),
        "intent_margin_target": float(intent_margin_target),
        "intent_margin_loss": float(loss_intent_margin.detach()),
        "weighted_intent_margin_loss": float(weighted_intent_margin_loss.detach()),
        "mean_train_intent_top1_margin": float(train_intent_top1_margin.detach()),
        "responsibility_router_prior_coef": float(responsibility_router_prior_coef),
        "responsibility_router_prior_loss": float(loss_router_prior.detach()),
        "weighted_responsibility_router_prior_loss": float(weighted_router_prior_loss.detach()),
        "critic_risk_aux_coef": float(critic_risk_aux_coef),
        "critic_risk_aux_target_mode": critic_risk_aux_target_mode,
        "critic_risk_aux_return_scale": float(critic_risk_aux_return_scale),
        "critic_risk_aux_loss": float(loss_critic_aux.detach()),
        "weighted_critic_risk_aux_loss": float(weighted_critic_aux_loss.detach()),
        "relation_intent_gate_coef": float(relation_intent_gate_coef),
        "preference_penalty_mean": float(action_penalties.mean().detach()),
        "preference_penalty_active_rate": float((action_penalties > 0).float().mean().detach()),
    }
    losses.update(critic_aux_target_stats)
    return losses


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--algorithm", choices=["ippo", "mappo", "hmarl", "graph_hmarl"], default="ippo")
    parser.add_argument("--updates", type=int, default=3)
    parser.add_argument("--rollout-steps", type=int, default=8)
    parser.add_argument("--episode-steps", type=int, default=20)
    parser.add_argument("--seed", type=int, default=123)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--out-dir", default="/home/waylandlee/research-proposal/cage4-eahmarl/runs")
    parser.add_argument("--run-id", default=None)
    parser.add_argument(
        "--init-checkpoint",
        default="",
        help="Optional checkpoint used to warm-start the policy before training diagnostics.",
    )
    parser.add_argument(
        "--preference-mode",
        choices=[
            "none",
            "static",
            "history",
            "history_legacy",
            "history_soft",
            "shifted",
            "shifted_history",
            "shifted_history_legacy",
            "shifted_history_soft",
        ],
        default="static",
    )
    parser.add_argument("--head-mode", choices=["shared", "personalized"], default="shared")
    parser.add_argument("--mediator-mode", choices=["none", "rule"], default="none")
    parser.add_argument("--pref-loss-coef", type=float, default=0.0)
    parser.add_argument("--relation-action-penalty-coef", type=float, default=0.0)
    parser.add_argument("--intent-entropy-coef", type=float, default=0.0)
    parser.add_argument("--intent-balance-coef", type=float, default=0.0)
    parser.add_argument("--intent-balance-temperature", type=float, default=1.0)
    parser.add_argument("--intent-margin-coef", type=float, default=0.0)
    parser.add_argument("--intent-margin-target", type=float, default=0.25)
    parser.add_argument("--eval-scenario", default="train")
    parser.add_argument("--obs-perturbation", choices=["none", "host_alert_order_perturb"], default="none")
    parser.add_argument(
        "--graph-mode",
        choices=[
            "dynamic",
            "static",
            "entity_lite",
            *sorted(HETERO_GRAPH_MODES),
        ],
        default="dynamic",
    )
    parser.add_argument(
        "--critic-graph-mode",
        choices=[
            "same",
            "dynamic",
            "static",
            "entity_lite",
            *sorted(HETERO_GRAPH_MODES),
        ],
        default="same",
        help="Graph mode used only by the critic/value head; 'same' preserves the actor graph path.",
    )
    parser.add_argument(
        "--graph-encoder",
        choices=["simple", "gat", "relation", "relation_aware", "relation_safe", "safety_relation"],
        default="simple",
    )
    parser.add_argument(
        "--critic-graph-encoder",
        choices=["same", "simple", "gat", "relation", "relation_aware", "relation_safe", "safety_relation"],
        default="same",
        help="Encoder for --critic-graph-mode; 'same' reuses the actor graph encoder type.",
    )
    parser.add_argument("--graph-heads", type=int, default=4)
    parser.add_argument("--graph-rounds", type=int, default=1)
    parser.add_argument("--responsibility-router-mode", choices=["none", "learned", "topology"], default="none")
    parser.add_argument("--responsibility-router-alpha", type=float, default=0.0)
    parser.add_argument("--responsibility-router-hidden-dim", type=int, default=0)
    parser.add_argument("--responsibility-router-prior-coef", type=float, default=0.0)
    parser.add_argument("--critic-risk-aux-coef", type=float, default=0.0)
    parser.add_argument(
        "--critic-risk-aux-target-mode",
        choices=["metadata", "return_risk", "metadata_return_risk", "temporal_return_risk", "event_risk"],
        default="metadata",
        help="Auxiliary critic target source; metadata preserves the original mission/traffic/responsibility targets.",
    )
    parser.add_argument("--critic-risk-aux-return-scale", type=float, default=100.0)
    parser.add_argument("--graph-advantage-mode", choices=["raw", "normalized"], default="raw")
    parser.add_argument(
        "--graph-advantage-baseline",
        choices=["critic", "none"],
        default="critic",
        help="Baseline used for Graph-HMARL policy advantages; 'critic' keeps ret - V(s), 'none' uses reward-to-go.",
    )
    parser.add_argument("--graph-value-loss-coef", type=float, default=0.5)
    parser.add_argument(
        "--graph-value-nonzero-target-weight",
        type=float,
        default=1.0,
        help="Weight for nonzero reward-to-go targets in Graph-HMARL value loss; 1 keeps the old objective.",
    )
    parser.add_argument(
        "--graph-policy-loss-coef",
        type=float,
        default=1.0,
        help="Multiplier for Graph-HMARL actor-side PPO/entropy/intent/preference terms; 0 keeps only critic-side losses.",
    )
    parser.add_argument("--relation-intent-gate-coef", type=float, default=0.0)
    parser.add_argument("--relation-intent-gate-margin", type=float, default=0.0)
    parser.add_argument(
        "--relation-intent-gate-trigger-mode",
        choices=["metadata", "evidence"],
        default="metadata",
    )
    parser.add_argument(
        "--relation-intent-gate-graph-mode",
        choices=[
            "same",
            "dynamic",
            "static",
            "entity_lite",
            *sorted(HETERO_GRAPH_MODES),
        ],
        default="same",
    )
    parser.add_argument("--record-intents", action="store_true")
    parser.add_argument("--ablation", default="main")
    parser.add_argument("--tag", default="")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.pref_loss_coef < 0.0:
        parser.error("--pref-loss-coef must be non-negative")
    if args.relation_action_penalty_coef < 0.0:
        parser.error("--relation-action-penalty-coef must be non-negative")
    if args.intent_entropy_coef < 0.0:
        parser.error("--intent-entropy-coef must be non-negative")
    if args.intent_balance_coef < 0.0:
        parser.error("--intent-balance-coef must be non-negative")
    if args.intent_balance_temperature <= 0.0:
        parser.error("--intent-balance-temperature must be positive")
    if args.intent_margin_coef < 0.0:
        parser.error("--intent-margin-coef must be non-negative")
    if args.intent_margin_target < 0.0:
        parser.error("--intent-margin-target must be non-negative")
    if args.graph_heads <= 0:
        parser.error("--graph-heads must be positive")
    if args.graph_rounds <= 0:
        parser.error("--graph-rounds must be positive")
    if args.critic_graph_mode == "same" and args.critic_graph_encoder != "same":
        parser.error("--critic-graph-encoder requires --critic-graph-mode to be set")
    if args.responsibility_router_alpha < 0.0:
        parser.error("--responsibility-router-alpha must be non-negative")
    if args.responsibility_router_hidden_dim < 0:
        parser.error("--responsibility-router-hidden-dim must be non-negative")
    if args.responsibility_router_prior_coef < 0.0:
        parser.error("--responsibility-router-prior-coef must be non-negative")
    if args.critic_risk_aux_coef < 0.0:
        parser.error("--critic-risk-aux-coef must be non-negative")
    if args.critic_risk_aux_return_scale <= 0.0:
        parser.error("--critic-risk-aux-return-scale must be positive")
    if args.graph_value_loss_coef < 0.0:
        parser.error("--graph-value-loss-coef must be non-negative")
    if args.graph_value_nonzero_target_weight <= 0.0:
        parser.error("--graph-value-nonzero-target-weight must be positive")
    if args.graph_policy_loss_coef < 0.0:
        parser.error("--graph-policy-loss-coef must be non-negative")
    if args.relation_intent_gate_coef < 0.0:
        parser.error("--relation-intent-gate-coef must be non-negative")
    if args.relation_intent_gate_margin < 0.0:
        parser.error("--relation-intent-gate-margin must be non-negative")

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    logger = RunLogger(
        args.out_dir,
        run_id=args.run_id or f"train_{args.algorithm}_seed{args.seed}",
        overwrite=args.overwrite,
        resume=args.resume,
    )
    run_config = {
        **vars(args),
        "run_type": "train",
        "algorithm": args.algorithm,
        "train_seed": args.seed,
        "eval_seed": "",
    }
    logger.write_config(run_config)
    logger.mark_running(command=" ".join(sys.argv), config=run_config)
    logger.install_exception_hook()

    env = make_cage4_env(Cage4EnvConfig(steps=args.episode_steps, pad_spaces=True))
    obs, info = env.reset(seed=args.seed)
    agents = blue_agents(env)
    catalog = ActionCatalog.from_env(env, agents)
    obs_dim = int(np.asarray(next(iter(obs.values()))).shape[0])
    action_dim = int(max(env.action_space(agent).n for agent in agents))

    central_critic = None
    if args.algorithm in {"ippo", "mappo"}:
        policy = FlatActorCritic(obs_dim, action_dim)
        if args.algorithm == "mappo":
            central_critic = CentralCritic(obs_dim * len(agents))
    elif args.algorithm == "hmarl":
        policy = HierarchicalActorCritic(
            obs_dim,
            action_dim,
            head_mode=args.head_mode,
            agent_ids=agents,
            responsibility_router_mode=args.responsibility_router_mode,
            responsibility_router_alpha=args.responsibility_router_alpha,
            responsibility_router_hidden_dim=args.responsibility_router_hidden_dim or None,
        )
    else:
        critic_graph_encoder = (
            None
            if args.critic_graph_mode == "same"
            else args.graph_encoder if args.critic_graph_encoder == "same" else args.critic_graph_encoder
        )
        policy = GraphHierarchicalActorCritic(
            obs_dim,
            action_dim,
            head_mode=args.head_mode,
            agent_ids=agents,
            graph_encoder=args.graph_encoder,
            critic_graph_encoder=critic_graph_encoder,
            graph_heads=args.graph_heads,
            graph_rounds=args.graph_rounds,
            responsibility_router_mode=args.responsibility_router_mode,
            responsibility_router_alpha=args.responsibility_router_alpha,
            responsibility_router_hidden_dim=args.responsibility_router_hidden_dim or None,
        )
    init_checkpoint_stats: dict[str, object] = {}
    if args.init_checkpoint:
        init_checkpoint_stats = _load_initial_checkpoint(Path(args.init_checkpoint), policy, central_critic)
        run_config.update(init_checkpoint_stats)
        logger.write_config(run_config)
    parameters = list(policy.parameters())
    if central_critic is not None:
        parameters.extend(central_critic.parameters())
    optimizer = torch.optim.Adam(parameters, lr=args.lr)

    global_step = 0
    latest_losses = {}
    training_metric_rows: list[dict[str, object]] = []
    conflict_history: dict[str, Counter[str]] = {agent: Counter() for agent in agents}
    for update in range(args.updates):
        buffer = RolloutBuffer()
        intent_counts: Counter[str] = Counter()
        action_type_counts: Counter[str] = Counter()
        mediator_interventions = 0
        total_actions = 0
        for _ in range(args.rollout_steps):
            policy_obs = apply_observation_perturbation(obs, args.obs_perturbation, seed=args.seed + update)
            masks = {agent: list(env.action_mask(agent)) for agent in agents}
            global_obs = np.concatenate([np.asarray(policy_obs[agent], dtype=np.float32) for agent in agents])
            actions = {}
            transition_data = {}
            preferences = {}
            for agent in agents:
                if args.algorithm in {"ippo", "mappo"}:
                    action, log_prob, value = _select_flat(policy, policy_obs[agent], masks[agent])
                    if args.algorithm == "mappo" and central_critic is not None:
                        with torch.no_grad():
                            value = float(central_critic(torch.as_tensor(global_obs, dtype=torch.float32).unsqueeze(0)).squeeze(0))
                    intent = None
                    used_mask = masks[agent]
                    graph = None
                    pref_vector = np.zeros(PREFERENCE_DIM, dtype=np.float32)
                    preference = None
                elif args.algorithm == "hmarl":
                    action, log_prob, value, intent, used_mask, pref_vector, preference, action_penalties = _select_hmarl(
                        policy,
                        env,
                        policy_obs[agent],
                        masks[agent],
                        catalog,
                        agent,
                        preference_mode=args.preference_mode,
                        recent_conflict_count=sum(conflict_history[agent].values()),
                        recent_conflict_types=dict(conflict_history[agent]),
                        relation_action_penalty_coef=args.relation_action_penalty_coef,
                        relation_intent_gate_coef=args.relation_intent_gate_coef,
                    )
                    graph = _with_action_penalties(None, action_penalties)
                else:
                    (
                        action,
                        log_prob,
                        value,
                        intent,
                        used_mask,
                        graph,
                        pref_vector,
                        preference,
                        action_penalties,
                    ) = _select_graph(
                        policy,
                        env,
                        agent,
                        policy_obs[agent],
                        masks[agent],
                        catalog,
                        preference_mode=args.preference_mode,
                        graph_mode=args.graph_mode,
                        critic_graph_mode=args.critic_graph_mode,
                        recent_conflict_count=sum(conflict_history[agent].values()),
                        recent_conflict_types=dict(conflict_history[agent]),
                        relation_action_penalty_coef=args.relation_action_penalty_coef,
                        relation_intent_gate_coef=args.relation_intent_gate_coef,
                        relation_intent_gate_graph_mode=args.relation_intent_gate_graph_mode,
                        relation_intent_gate_margin=args.relation_intent_gate_margin,
                        relation_intent_gate_trigger_mode=args.relation_intent_gate_trigger_mode,
                    )
                    graph = _with_action_penalties(graph, action_penalties)
                if intent is not None:
                    intent_counts[intent] += 1
                if preference is not None:
                    preferences[agent] = preference
                actions[agent] = action
                transition_data[agent] = (
                    np.asarray(policy_obs[agent], dtype=np.float32),
                    action,
                    used_mask,
                    log_prob,
                    value,
                    intent,
                    pref_vector,
                    graph,
                    1.0,
                )

            if args.mediator_mode == "rule":
                decision = RuleMediator(catalog).mediate(actions, preferences=preferences)
                mediator_interventions += len(decision.changed_agents)
                executed_actions = {agent: decision.mediated_actions[agent].index for agent in agents}
                for agent in decision.changed_agents:
                    item = transition_data[agent]
                    transition_data[agent] = (
                        item[0],
                        executed_actions[agent],
                        item[2],
                        item[3],
                        item[4],
                        item[5],
                        item[6],
                        item[7],
                        0.0,
                    )
                    conflict_history[agent].update(decision.conflict_types)
                if decision.changed_agents:
                    logger.log_mediator({"update": update, "step": global_step, **decision.to_dict()})
            else:
                executed_actions = actions

            for agent in agents:
                action_type_counts[catalog.for_action(agent, executed_actions[agent]).action_type] += 1
                total_actions += 1

            next_obs, rewards, terminated, truncated, info = env.step(executed_actions, messages=empty_messages(agents))
            for agent in agents:
                done = bool(terminated.get(agent, False) or truncated.get(agent, False))
                item = transition_data[agent]
                action_metadata = _transition_event_metadata(catalog, agent, item[1], item[7])
                buffer.add(
                    Transition(
                        obs=item[0],
                        action=item[1],
                        mask=item[2],
                        log_prob=item[3],
                        value=item[4],
                        reward=float(rewards.get(agent, 0.0)),
                        done=done,
                        agent=agent,
                        intent=item[5],
                        preference_vector=item[6],
                        graph=item[7],
                        global_obs=global_obs,
                        policy_weight=item[8],
                        action_metadata=action_metadata,
                    )
                )
            global_step += 1
            obs = next_obs
            if all(terminated.get(agent, False) or truncated.get(agent, False) for agent in agents):
                obs, info = env.reset(seed=args.seed + update + global_step)
                catalog = ActionCatalog.from_env(env, agents)

        if args.algorithm == "ippo":
            batch_tensors = buffer.flat_tensors()
            latest_losses = ppo_update(policy, optimizer, PpoBatch(*batch_tensors))
        elif args.algorithm == "mappo" and central_critic is not None:
            latest_losses = _mappo_update(policy, central_critic, optimizer, buffer)
        elif args.algorithm == "hmarl":
            latest_losses = _hmarl_update(
                policy,
                optimizer,
                buffer,
                pref_loss_coef=args.pref_loss_coef,
                intent_entropy_coef=args.intent_entropy_coef,
                intent_balance_coef=args.intent_balance_coef,
                intent_balance_temperature=args.intent_balance_temperature,
                intent_margin_coef=args.intent_margin_coef,
                intent_margin_target=args.intent_margin_target,
                responsibility_router_prior_coef=args.responsibility_router_prior_coef,
            )
        else:
            latest_losses = _graph_update(
                policy,
                optimizer,
                buffer,
                pref_loss_coef=args.pref_loss_coef,
                intent_entropy_coef=args.intent_entropy_coef,
                intent_balance_coef=args.intent_balance_coef,
                intent_balance_temperature=args.intent_balance_temperature,
                intent_margin_coef=args.intent_margin_coef,
                intent_margin_target=args.intent_margin_target,
                responsibility_router_prior_coef=args.responsibility_router_prior_coef,
                critic_risk_aux_coef=args.critic_risk_aux_coef,
                critic_risk_aux_target_mode=args.critic_risk_aux_target_mode,
                critic_risk_aux_return_scale=args.critic_risk_aux_return_scale,
                graph_advantage_mode=args.graph_advantage_mode,
                graph_advantage_baseline=args.graph_advantage_baseline,
                graph_policy_loss_coef=args.graph_policy_loss_coef,
                graph_value_loss_coef=args.graph_value_loss_coef,
                graph_value_nonzero_target_weight=args.graph_value_nonzero_target_weight,
                relation_intent_gate_coef=args.relation_intent_gate_coef,
            )
        logger.log_episode(
            {
                "update": update,
                "losses": latest_losses,
                "intent_distribution": dict(intent_counts) if args.record_intents else {},
                "mediator_interventions": mediator_interventions,
            }
        )
        training_metric_rows.append(
            _training_metric_row(
                update=update,
                rollout_steps=args.rollout_steps,
                total_actions=total_actions,
                mediator_interventions=mediator_interventions,
                losses=latest_losses,
                action_type_counts=action_type_counts,
                intent_counts=intent_counts if args.record_intents else Counter(),
                relation_action_penalty_coef=args.relation_action_penalty_coef,
            )
        )
        print({"update": update, **latest_losses})

    checkpoint = logger.run_dir / "checkpoint.pt"
    torch.save(
        {
            "algorithm": args.algorithm,
            "obs_dim": obs_dim,
            "action_dim": action_dim,
            "state_dict": policy.state_dict(),
            "central_critic_state_dict": central_critic.state_dict() if central_critic is not None else None,
            "seed": args.seed,
            "preference_mode": args.preference_mode,
            "head_mode": args.head_mode,
            "agent_ids": agents,
            "mediator_mode": args.mediator_mode,
            "graph_mode": args.graph_mode,
            "critic_graph_mode": args.critic_graph_mode,
            "graph_encoder": args.graph_encoder,
            "critic_graph_encoder": args.graph_encoder if args.critic_graph_encoder == "same" else args.critic_graph_encoder,
            "graph_heads": args.graph_heads,
            "graph_rounds": args.graph_rounds,
            "responsibility_router_mode": args.responsibility_router_mode,
            "responsibility_router_alpha": args.responsibility_router_alpha,
            "responsibility_router_hidden_dim": args.responsibility_router_hidden_dim,
            "responsibility_router_prior_coef": args.responsibility_router_prior_coef,
            "critic_risk_aux_coef": args.critic_risk_aux_coef,
            "critic_risk_aux_target_mode": args.critic_risk_aux_target_mode,
            "critic_risk_aux_return_scale": args.critic_risk_aux_return_scale,
            "graph_advantage_mode": args.graph_advantage_mode,
            "graph_advantage_baseline": args.graph_advantage_baseline,
            "graph_policy_loss_coef": args.graph_policy_loss_coef,
            "graph_value_loss_coef": args.graph_value_loss_coef,
            "graph_value_nonzero_target_weight": args.graph_value_nonzero_target_weight,
            "relation_intent_gate_coef": args.relation_intent_gate_coef,
            "relation_intent_gate_margin": args.relation_intent_gate_margin,
            "relation_intent_gate_trigger_mode": args.relation_intent_gate_trigger_mode,
            "relation_intent_gate_graph_mode": args.relation_intent_gate_graph_mode,
            "pref_loss_coef": args.pref_loss_coef,
            "relation_action_penalty_coef": args.relation_action_penalty_coef,
            "intent_entropy_coef": args.intent_entropy_coef,
            "intent_balance_coef": args.intent_balance_coef,
            "intent_balance_temperature": args.intent_balance_temperature,
            "intent_margin_coef": args.intent_margin_coef,
            "intent_margin_target": args.intent_margin_target,
            "init_checkpoint": args.init_checkpoint,
            **init_checkpoint_stats,
            "ablation": args.ablation,
            "tag": args.tag,
        },
        checkpoint,
    )
    for row in training_metric_rows:
        row["checkpoint_exists"] = checkpoint.exists()
    logger.write_metrics(training_metric_rows)
    logger.write_summary(
        f"{args.algorithm} 短训练",
        {
            "episodes": args.updates,
            "mean_total_return": "短训练未聚合",
            "mean_invalid_action_rate": "短训练未聚合",
            "mean_mediator_intervention_rate": 0.0,
            "mean_pref_loss_coef": args.pref_loss_coef,
            "mean_pref_loss_value": latest_losses.get("loss_pref", "未记录"),
            "mean_relation_action_penalty_coef": args.relation_action_penalty_coef,
            "mean_intent_entropy_coef": args.intent_entropy_coef,
            "mean_train_intent_entropy": latest_losses.get("train_intent_entropy", "未记录"),
            "mean_weighted_intent_entropy_bonus": latest_losses.get("weighted_intent_entropy_bonus", "未记录"),
            "mean_intent_balance_coef": args.intent_balance_coef,
            "mean_intent_balance_temperature": args.intent_balance_temperature,
            "mean_intent_balance_loss": latest_losses.get("intent_balance_loss", "未记录"),
            "mean_weighted_intent_balance_loss": latest_losses.get("weighted_intent_balance_loss", "未记录"),
            "mean_intent_margin_coef": args.intent_margin_coef,
            "mean_intent_margin_target": args.intent_margin_target,
            "mean_intent_margin_loss": latest_losses.get("intent_margin_loss", "未记录"),
            "mean_weighted_intent_margin_loss": latest_losses.get("weighted_intent_margin_loss", "未记录"),
            "mean_train_intent_top1_margin": latest_losses.get("mean_train_intent_top1_margin", "未记录"),
            "responsibility_router_mode": args.responsibility_router_mode,
            "mean_responsibility_router_alpha": args.responsibility_router_alpha,
            "mean_critic_risk_aux_coef": args.critic_risk_aux_coef,
            "critic_risk_aux_target_mode": args.critic_risk_aux_target_mode,
            "critic_risk_aux_return_scale": args.critic_risk_aux_return_scale,
            "mean_critic_risk_aux_loss": latest_losses.get("critic_risk_aux_loss", "未记录"),
            "graph_advantage_mode": args.graph_advantage_mode,
            "graph_advantage_baseline": args.graph_advantage_baseline,
            "mean_graph_advantage_mean": latest_losses.get("graph_advantage_mean", "未记录"),
            "mean_graph_advantage_std": latest_losses.get("graph_advantage_std", "未记录"),
            "mean_graph_policy_loss_coef": args.graph_policy_loss_coef,
            "mean_weighted_graph_policy_loss": latest_losses.get("weighted_graph_policy_loss", "未记录"),
            "mean_weighted_graph_entropy_bonus": latest_losses.get("weighted_graph_entropy_bonus", "未记录"),
            "mean_graph_value_loss_coef": args.graph_value_loss_coef,
            "mean_graph_value_nonzero_target_weight": args.graph_value_nonzero_target_weight,
            "mean_value_loss_unweighted": latest_losses.get("value_loss_unweighted", "未记录"),
            "mean_graph_value_target_nonzero_rate": latest_losses.get("graph_value_target_nonzero_rate", "未记录"),
            "mean_graph_value_loss_weight_mean": latest_losses.get("graph_value_loss_weight_mean", "未记录"),
            "mean_weighted_graph_value_loss": latest_losses.get("weighted_graph_value_loss", "未记录"),
            "mean_relation_intent_gate_coef": args.relation_intent_gate_coef,
            "mean_relation_intent_gate_margin": args.relation_intent_gate_margin,
            "relation_intent_gate_trigger_mode": args.relation_intent_gate_trigger_mode,
            "relation_intent_gate_graph_mode": args.relation_intent_gate_graph_mode,
        },
        notes=f"checkpoint: `{checkpoint}`\n\nlatest_losses: `{latest_losses}`",
    )
    logger.mark_completed({"checkpoint_exists": checkpoint.exists()})
    print(f"run_dir={logger.run_dir}")


if __name__ == "__main__":
    main()
