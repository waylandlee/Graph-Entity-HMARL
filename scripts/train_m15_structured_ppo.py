from __future__ import annotations

import argparse
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
import sys
from typing import Any

import numpy as np
import torch
from torch.distributions import Categorical

from cage4_eahmarl.agents.m15_heuristic import M15HeuristicBaseline
from cage4_eahmarl.envs.action_catalog import ActionCatalog, StructuredAction
from cage4_eahmarl.envs.cage4_factory import (
    Cage4EnvConfig,
    blue_agents,
    empty_messages,
    make_cage4_env,
)
from cage4_eahmarl.envs.entity_interface import build_entity_observation
from cage4_eahmarl.envs.graph_builder import build_subnet_graph
from cage4_eahmarl.models.m15_structured_policy import (
    ACTION_TYPE_INDEX,
    GRAPH_FEATURE_DIM,
    CANDIDATE_FEATURE_DIM,
    M15StructuredGraphActionPolicy,
    build_m15_candidate_tensors,
)
from cage4_eahmarl.training.logger import RunLogger
from cage4_eahmarl.training.metrics import EpisodeAccumulator, aggregate_episode_summaries
from cage4_eahmarl.training.ppo import normalize_advantages


@dataclass
class M15Transition:
    candidate_features: torch.Tensor
    graph_features: torch.Tensor
    action_position: int
    old_log_prob: float
    value: float
    reward: float
    done: bool
    agent: str
    action: StructuredAction


@dataclass
class M15BCExample:
    candidate_features: torch.Tensor
    graph_features: torch.Tensor
    action_position: int
    target_positions: tuple[int, ...]
    action_type_index: int


def main() -> None:
    parser = argparse.ArgumentParser(description="M15-2 tiny structured graph-action PPO gate.")
    parser.add_argument("--train-updates", type=int, default=1)
    parser.add_argument("--rollout-steps", type=int, default=20)
    parser.add_argument("--ppo-epochs", type=int, default=2)
    parser.add_argument("--eval-episodes", type=int, default=2)
    parser.add_argument("--eval-steps", type=int, default=500)
    parser.add_argument("--seed", type=int, default=1510)
    parser.add_argument("--cage4-root", default="/home/waylandlee/cc4")
    parser.add_argument("--graph-mode", default="hetero_entity_v2")
    parser.add_argument("--preference-mode", default="static")
    parser.add_argument("--hidden-dim", type=int, default=96)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--gamma", type=float, default=0.99)
    parser.add_argument("--clip-ratio", type=float, default=0.2)
    parser.add_argument("--value-coef", type=float, default=0.5)
    parser.add_argument("--entropy-coef", type=float, default=0.01)
    parser.add_argument("--reward-scale", type=float, default=0.01)
    parser.add_argument("--heuristic-prior-coef", type=float, default=0.0)
    parser.add_argument("--bc-warmstart-steps", type=int, default=0)
    parser.add_argument("--bc-warmstart-epochs", type=int, default=3)
    parser.add_argument("--bc-lr", type=float, default=3e-4)
    parser.add_argument("--bc-target-mode", choices=("exact_action", "action_type"), default="exact_action")
    parser.add_argument("--bc-action-type-aux-coef", type=float, default=0.0)
    parser.add_argument("--action-type-prior-coef", type=float, default=0.0)
    parser.add_argument("--out-dir", default="/home/waylandlee/research-proposal/cage4-eahmarl/runs")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--no-pad-spaces", action="store_true")
    args = parser.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    run_id = args.run_id or f"m15_structured_ppo_tiny_{args.train_updates}u_{args.eval_episodes}x{args.eval_steps}_seed{args.seed}"
    logger = RunLogger(args.out_dir, run_id=run_id, overwrite=args.overwrite)
    run_config = {
        **vars(args),
        "run_type": "training",
        "algorithm": "m15_structured_graph_action_ppo",
        "method": "m15_tiny_structured_candidate_ppo",
        "tag": "m15_structured_ppo_tiny",
        "ablation": "m15_2_tiny_ppo_gate",
        "eval_scenario": "default_eval",
        "train_seed": args.seed,
        "eval_seed": args.seed + 1000,
        "pad_spaces": not args.no_pad_spaces,
    }
    logger.write_config(run_config)
    logger.mark_running(command=" ".join(sys.argv), config=run_config)
    logger.install_exception_hook()

    device = torch.device("cpu")
    policy = M15StructuredGraphActionPolicy(
        candidate_feature_dim=CANDIDATE_FEATURE_DIM,
        graph_feature_dim=GRAPH_FEATURE_DIM,
        hidden_dim=args.hidden_dim,
    ).to(device)
    optimizer = torch.optim.Adam(policy.parameters(), lr=args.lr)
    heuristic = M15HeuristicBaseline()

    bc_losses: list[dict[str, float]] = []
    if args.bc_warmstart_steps > 0:
        bc_losses = behavior_clone_warmstart(policy, args, device=device)
        logger.log_action_selection({"phase": "bc_warmstart", "losses": bc_losses})

    train_losses: list[dict[str, float]] = []
    for update in range(args.train_updates):
        transitions = collect_rollout(policy, args, seed=args.seed + update, device=device, heuristic=heuristic)
        losses = update_policy(policy, optimizer, transitions, args)
        losses["update"] = float(update)
        losses["transition_count"] = float(len(transitions))
        train_losses.append(losses)
        logger.log_action_selection({"phase": "train_update", "update": update, "losses": losses})

    checkpoint_path = logger.run_dir / "checkpoint.pt"
    torch.save(
        {
            "model_state_dict": policy.state_dict(),
            "config": run_config,
            "candidate_feature_dim": CANDIDATE_FEATURE_DIM,
            "graph_feature_dim": GRAPH_FEATURE_DIM,
            "hidden_dim": args.hidden_dim,
            "train_losses": train_losses,
            "bc_losses": bc_losses,
        },
        checkpoint_path,
    )

    loaded_policy = M15StructuredGraphActionPolicy(
        candidate_feature_dim=CANDIDATE_FEATURE_DIM,
        graph_feature_dim=GRAPH_FEATURE_DIM,
        hidden_dim=args.hidden_dim,
    ).to(device)
    checkpoint = torch.load(checkpoint_path, map_location=device)
    loaded_policy.load_state_dict(checkpoint["model_state_dict"])

    eval_summaries = evaluate_policy(loaded_policy, args, logger, device=device)
    aggregate = aggregate_episode_summaries(eval_summaries)
    aggregate.update(_aggregate_extra(eval_summaries))
    if train_losses:
        aggregate.update({f"last_{key}": value for key, value in train_losses[-1].items()})
    if bc_losses:
        aggregate.update({f"last_bc_{key}": value for key, value in bc_losses[-1].items()})
    aggregate["checkpoint_reload_success"] = True
    aggregate["checkpoint_path"] = str(checkpoint_path)
    logger.write_metrics(eval_summaries)
    logger.write_summary(
        "M15 structured graph-action PPO tiny gate",
        aggregate,
        notes=(
            "M15-2 tiny gate validates a real structured node/edge/global candidate scorer, "
            "checkpoint save/load, and 2 x 500 evaluation. It is not a performance-scale run."
        ),
    )
    logger.mark_completed({"checkpoint_exists": checkpoint_path.exists(), "checkpoint_reload_success": True})
    print(f"run_dir={logger.run_dir}")
    print(aggregate)


def collect_rollout(
    policy: M15StructuredGraphActionPolicy,
    args: argparse.Namespace,
    *,
    seed: int,
    device: torch.device,
    heuristic: M15HeuristicBaseline,
) -> list[M15Transition]:
    env = make_cage4_env(
        Cage4EnvConfig(
            cage4_root=Path(args.cage4_root),
            steps=args.rollout_steps,
            pad_spaces=not args.no_pad_spaces,
        )
    )
    agents = blue_agents(env)
    obs, info = env.reset(seed=seed)
    transitions: list[M15Transition] = []
    for step in range(args.rollout_steps):
        catalog = ActionCatalog.from_env(env, agents)
        selected: dict[str, tuple[int, int, float, float, StructuredAction, torch.Tensor, torch.Tensor]] = {}
        executed: dict[str, int] = {}
        for agent in agents:
            action_index, candidate_position, log_prob, value, action, candidate_features, graph_features = select_action(
                policy,
                env,
                agent,
                obs[agent],
                catalog,
                args,
                device=device,
                deterministic=False,
                heuristic=heuristic,
            )
            selected[agent] = (action_index, candidate_position, log_prob, value, action, candidate_features, graph_features)
            executed[agent] = action_index
        next_obs, rewards, terminated, truncated, info = env.step(executed, messages=empty_messages(agents))
        done_all = all(terminated.get(agent, False) or truncated.get(agent, False) for agent in agents)
        for agent in agents:
            action_index, candidate_position, log_prob, value, action, candidate_features, graph_features = selected[agent]
            done = bool(terminated.get(agent, False) or truncated.get(agent, False) or done_all)
            transitions.append(
                M15Transition(
                    candidate_features=candidate_features.detach().cpu(),
                    graph_features=graph_features.detach().cpu(),
                    action_position=int(candidate_position),
                    old_log_prob=float(log_prob),
                    value=float(value),
                    reward=float(rewards[agent]) * float(args.reward_scale),
                    done=done,
                    agent=agent,
                    action=action,
                )
            )
        obs = next_obs
        if done_all:
            break
    return transitions


def behavior_clone_warmstart(
    policy: M15StructuredGraphActionPolicy,
    args: argparse.Namespace,
    *,
    device: torch.device,
) -> list[dict[str, float]]:
    examples = collect_bc_examples(args, seed=args.seed + 500, device=device)
    if not examples:
        return [{"bc_loss": 0.0, "bc_entropy": 0.0, "bc_example_count": 0.0, "bc_epoch": 0.0}]
    optimizer = torch.optim.Adam(policy.parameters(), lr=float(args.bc_lr))
    losses: list[dict[str, float]] = []
    for epoch in range(max(1, int(args.bc_warmstart_epochs))):
        ce_terms = []
        aux_terms = []
        entropies = []
        for example in examples:
            logits, _ = policy(example.candidate_features, example.graph_features)
            ce_terms.append(_bc_supervised_loss(logits, example.target_positions))
            if float(args.bc_action_type_aux_coef) > 0.0:
                type_logits = policy.action_type_logits(example.graph_features)
                type_target = torch.as_tensor([example.action_type_index], dtype=torch.long, device=type_logits.device)
                aux_terms.append(torch.nn.functional.cross_entropy(type_logits.unsqueeze(0), type_target))
            entropies.append(Categorical(logits=logits).entropy())
        bc_loss = torch.stack(ce_terms).mean()
        aux_loss = torch.stack(aux_terms).mean() if aux_terms else bc_loss.detach() * 0.0
        bc_entropy = torch.stack(entropies).mean()
        total_loss = bc_loss + float(args.bc_action_type_aux_coef) * aux_loss
        optimizer.zero_grad(set_to_none=True)
        total_loss.backward()
        torch.nn.utils.clip_grad_norm_(policy.parameters(), 1.0)
        optimizer.step()
        losses.append(
            {
                "bc_loss": float(bc_loss.detach().cpu()),
                "bc_action_type_aux_loss": float(aux_loss.detach().cpu()),
                "bc_total_loss": float(total_loss.detach().cpu()),
                "bc_entropy": float(bc_entropy.detach().cpu()),
                "bc_example_count": float(len(examples)),
                "bc_target_set_size_mean": float(np.mean([len(example.target_positions) for example in examples])),
                "bc_epoch": float(epoch),
            }
        )
    return losses


def collect_bc_examples(
    args: argparse.Namespace,
    *,
    seed: int,
    device: torch.device,
) -> list[M15BCExample]:
    env = make_cage4_env(
        Cage4EnvConfig(
            cage4_root=Path(args.cage4_root),
            steps=args.bc_warmstart_steps,
            pad_spaces=not args.no_pad_spaces,
        )
    )
    agents = blue_agents(env)
    heuristic = M15HeuristicBaseline()
    obs, info = env.reset(seed=seed)
    examples: list[M15BCExample] = []
    for step in range(args.bc_warmstart_steps):
        catalog = ActionCatalog.from_env(env, agents)
        executed: dict[str, int] = {}
        for agent in agents:
            masks = list(env.action_mask(agent))
            candidates = catalog.structured_candidates(agent, {"node", "edge", "global"})
            if not candidates:
                candidates = [catalog.for_action(agent, catalog.sleep_index(agent))]
            heuristic_index = heuristic.act(
                agent,
                obs[agent],
                env,
                catalog,
                masks,
                preference_mode=args.preference_mode,
            )
            position = _candidate_position_for_index(candidates, heuristic_index)
            if position is not None:
                entity = build_entity_observation(env, agent, obs[agent], preference_mode=args.preference_mode)
                graph = build_subnet_graph(entity, graph_mode=args.graph_mode).to_dict()
                candidate_features, graph_features = build_m15_candidate_tensors(graph, candidates, device=device)
                examples.append(
                    M15BCExample(
                        candidate_features=candidate_features.detach().cpu(),
                        graph_features=graph_features.detach().cpu(),
                        action_position=int(position),
                        target_positions=_bc_target_positions(candidates, position, args.bc_target_mode),
                        action_type_index=ACTION_TYPE_INDEX[candidates[int(position)].action_type],
                    )
                )
            executed[agent] = int(heuristic_index)
        obs, rewards, terminated, truncated, info = env.step(executed, messages=empty_messages(agents))
        if all(terminated.get(agent, False) or truncated.get(agent, False) for agent in agents):
            break
    return examples


def update_policy(
    policy: M15StructuredGraphActionPolicy,
    optimizer: torch.optim.Optimizer,
    transitions: list[M15Transition],
    args: argparse.Namespace,
) -> dict[str, float]:
    if not transitions:
        return {"loss": 0.0, "policy_loss": 0.0, "value_loss": 0.0, "entropy": 0.0}
    returns = []
    running = 0.0
    for transition in reversed(transitions):
        running = transition.reward + float(args.gamma) * running * (1.0 - float(transition.done))
        returns.append(running)
    returns = list(reversed(returns))
    returns_t = torch.as_tensor(returns, dtype=torch.float32)
    values_t = torch.as_tensor([transition.value for transition in transitions], dtype=torch.float32)
    advantages = normalize_advantages(returns_t - values_t)

    last_metrics: dict[str, float] = {}
    for _ in range(args.ppo_epochs):
        policy_terms = []
        value_terms = []
        entropies = []
        for idx, transition in enumerate(transitions):
            logits, value = policy(transition.candidate_features, transition.graph_features)
            dist = Categorical(logits=logits)
            action_position = torch.as_tensor(transition.action_position, dtype=torch.long)
            log_prob = dist.log_prob(action_position)
            ratio = torch.exp(log_prob - torch.as_tensor(transition.old_log_prob, dtype=torch.float32))
            unclipped = ratio * advantages[idx]
            clipped = torch.clamp(ratio, 1.0 - args.clip_ratio, 1.0 + args.clip_ratio) * advantages[idx]
            policy_terms.append(-torch.min(unclipped, clipped))
            value_terms.append(torch.nn.functional.mse_loss(value, returns_t[idx]))
            entropies.append(dist.entropy())
        policy_loss = torch.stack(policy_terms).mean()
        value_loss = torch.stack(value_terms).mean()
        entropy = torch.stack(entropies).mean()
        loss = policy_loss + float(args.value_coef) * value_loss - float(args.entropy_coef) * entropy
        optimizer.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(policy.parameters(), 1.0)
        optimizer.step()
        last_metrics = {
            "loss": float(loss.detach().cpu()),
            "policy_loss": float(policy_loss.detach().cpu()),
            "value_loss": float(value_loss.detach().cpu()),
            "entropy": float(entropy.detach().cpu()),
        }
    return last_metrics


def evaluate_policy(
    policy: M15StructuredGraphActionPolicy,
    args: argparse.Namespace,
    logger: RunLogger,
    *,
    device: torch.device,
) -> list[dict[str, Any]]:
    env = make_cage4_env(
        Cage4EnvConfig(
            cage4_root=Path(args.cage4_root),
            steps=args.eval_steps,
            pad_spaces=not args.no_pad_spaces,
        )
    )
    agents = blue_agents(env)
    prior_heuristic = M15HeuristicBaseline()
    shadow_heuristic = M15HeuristicBaseline()
    summaries: list[dict[str, Any]] = []
    for episode in range(args.eval_episodes):
        obs, info = env.reset(seed=args.seed + 1000 + episode)
        acc = EpisodeAccumulator(episode)
        selected_heads: Counter[str] = Counter()
        selected_action_types: Counter[str] = Counter()
        candidate_heads: Counter[str] = Counter()
        heuristic_prior_reasons: Counter[str] = Counter()
        selected_missing_node_targets = 0
        selected_missing_edge_targets = 0
        heuristic_prior_match_count = 0
        heuristic_prior_decision_count = 0
        for step in range(args.eval_steps):
            catalog = ActionCatalog.from_env(env, agents)
            masks = {agent: list(env.action_mask(agent)) for agent in agents}
            structured: dict[str, StructuredAction] = {}
            executed: dict[str, int] = {}
            decisions: dict[str, dict[str, Any]] = {}
            for agent in agents:
                action_index, candidate_position, log_prob, value, action, candidate_features, graph_features = select_action(
                    policy,
                    env,
                    agent,
                    obs[agent],
                    catalog,
                    args,
                    device=device,
                    deterministic=True,
                    heuristic=prior_heuristic,
                )
                structured[agent] = action
                executed[agent] = action_index
                selected_heads[action.head_type] += 1
                selected_action_types[action.action_type] += 1
                candidate_counts = Counter(candidate.head_type for candidate in catalog.structured_candidates(agent, {"node", "edge", "global"}))
                candidate_heads.update(candidate_counts)
                entity = build_entity_observation(env, agent, obs[agent], preference_mode=args.preference_mode)
                graph = build_subnet_graph(entity, graph_mode=args.graph_mode)
                hints = graph.agent_context.get("action_target_hints", {})
                host_targets = set(hints.get("host_targets", []))
                traffic_targets = set(hints.get("traffic_action_targets") or hints.get("traffic_targets", []))
                if action.head_type == "node" and action.target_entity not in host_targets:
                    selected_missing_node_targets += 1
                if action.head_type == "edge" and action.target_entity not in traffic_targets:
                    selected_missing_edge_targets += 1
                shadow_heuristic.act(
                    agent,
                    obs[agent],
                    env,
                    catalog,
                    masks[agent],
                    preference_mode=args.preference_mode,
                )
                heuristic_decision = shadow_heuristic.last_decision(agent)
                heuristic_matched_selected = _matches_heuristic_decision(action, heuristic_decision)
                if heuristic_decision is not None:
                    heuristic_prior_decision_count += 1
                    heuristic_prior_reasons[heuristic_decision.reason] += 1
                    if heuristic_matched_selected:
                        heuristic_prior_match_count += 1
                decisions[agent] = {
                    "candidate_position": candidate_position,
                    "log_prob": log_prob,
                    "value": value,
                    "candidate_head_counts": dict(candidate_counts),
                    "selected_action": action.to_dict(),
                    "heuristic_prior_reason": heuristic_decision.reason if heuristic_decision is not None else "",
                    "heuristic_prior_matched_selected": heuristic_matched_selected,
                }
            logger.log_action_selection(
                {
                    "phase": "eval",
                    "episode": episode,
                    "step": step,
                    "policy": "m15_structured_graph_action_ppo_argmax",
                    "selected_actions": {agent: action.to_dict() for agent, action in structured.items()},
                    "executed_indices": executed,
                    "decisions": decisions,
                }
            )
            obs, rewards, terminated, truncated, info = env.step(executed, messages=empty_messages(agents))
            acc.record_step(rewards, structured, masks, None)
            logger.log_episode(
                {
                    "episode": episode,
                    "step": step,
                    "actions": {agent: action.to_dict() for agent, action in structured.items()},
                    "rewards": rewards,
                    "terminated": terminated,
                    "truncated": truncated,
                }
            )
            if all(terminated.get(agent, False) or truncated.get(agent, False) for agent in agents):
                break
        summary = acc.summary()
        summary.update(
            {
                "selected_head_distribution": dict(selected_heads),
                "selected_action_type_distribution": dict(selected_action_types),
                "candidate_head_distribution": dict(candidate_heads),
                "heuristic_prior_reason_distribution": dict(heuristic_prior_reasons),
                "selected_missing_node_target_count": selected_missing_node_targets,
                "selected_missing_edge_target_count": selected_missing_edge_targets,
                "heuristic_prior_match_count": heuristic_prior_match_count,
                "heuristic_prior_decision_count": heuristic_prior_decision_count,
                "heuristic_prior_match_rate": (
                    heuristic_prior_match_count / heuristic_prior_decision_count
                    if heuristic_prior_decision_count
                    else 0.0
                ),
                "policy_vs_heuristic_action_divergence_rate": (
                    1.0 - (heuristic_prior_match_count / heuristic_prior_decision_count)
                    if heuristic_prior_decision_count
                    else 0.0
                ),
            }
        )
        summaries.append(summary)
    return summaries


def _matches_heuristic_decision(action: StructuredAction, heuristic_decision: Any | None) -> bool:
    return (
        heuristic_decision is not None
        and heuristic_decision.action_type == action.action_type
        and heuristic_decision.target_entity == action.target_entity
        and heuristic_decision.source_zone == action.source_zone
        and heuristic_decision.target_zone == action.target_zone
    )


def _candidate_position_for_index(candidates: list[StructuredAction], action_index: int) -> int | None:
    for position, candidate in enumerate(candidates):
        if int(candidate.index) == int(action_index):
            return int(position)
    return None


def _bc_target_positions(
    candidates: list[StructuredAction],
    heuristic_position: int,
    target_mode: str,
) -> tuple[int, ...]:
    if target_mode == "exact_action":
        return (int(heuristic_position),)
    if target_mode == "action_type":
        action_type = candidates[int(heuristic_position)].action_type
        positions = tuple(
            int(position)
            for position, candidate in enumerate(candidates)
            if candidate.action_type == action_type
        )
        return positions or (int(heuristic_position),)
    raise ValueError(f"unsupported BC target mode: {target_mode}")


def _bc_supervised_loss(logits: torch.Tensor, target_positions: tuple[int, ...]) -> torch.Tensor:
    if not target_positions:
        raise ValueError("target_positions must not be empty")
    targets = torch.as_tensor(list(target_positions), dtype=torch.long, device=logits.device)
    log_probs = torch.nn.functional.log_softmax(logits, dim=0)
    return -torch.logsumexp(log_probs[targets], dim=0)


def _action_type_prior_bias(
    policy: M15StructuredGraphActionPolicy,
    graph_features: torch.Tensor,
    candidates: list[StructuredAction],
    args: argparse.Namespace,
) -> torch.Tensor:
    type_logits = policy.action_type_logits(graph_features)
    type_probs = torch.softmax(type_logits, dim=0)
    bias = torch.zeros((len(candidates),), dtype=torch.float32, device=graph_features.device)
    for position, candidate in enumerate(candidates):
        type_index = ACTION_TYPE_INDEX.get(candidate.action_type)
        if type_index is not None:
            bias[position] = float(args.action_type_prior_coef) * type_probs[type_index]
    return bias


def select_action(
    policy: M15StructuredGraphActionPolicy,
    env,
    agent: str,
    obs,
    catalog: ActionCatalog,
    args: argparse.Namespace,
    *,
    device: torch.device,
    deterministic: bool,
    heuristic: M15HeuristicBaseline | None = None,
) -> tuple[int, int, float, float, StructuredAction, torch.Tensor, torch.Tensor]:
    candidates = catalog.structured_candidates(agent, {"node", "edge", "global"})
    if not candidates:
        candidates = [catalog.for_action(agent, catalog.sleep_index(agent))]
    entity = build_entity_observation(env, agent, obs, preference_mode=args.preference_mode)
    graph = build_subnet_graph(entity, graph_mode=args.graph_mode).to_dict()
    candidate_features, graph_features = build_m15_candidate_tensors(graph, candidates, device=device)
    with torch.no_grad():
        logits, value = policy(candidate_features, graph_features)
        if float(getattr(args, "action_type_prior_coef", 0.0)) > 0.0:
            logits = logits + _action_type_prior_bias(policy, graph_features, candidates, args)
        if args.heuristic_prior_coef > 0.0 and heuristic is not None:
            logits = logits + _heuristic_prior_bias(
                heuristic,
                env,
                agent,
                obs,
                catalog,
                candidates,
                args,
                device=device,
            )
        dist = Categorical(logits=logits)
        if deterministic:
            position = int(torch.argmax(logits).item())
        else:
            position = int(dist.sample().item())
        log_prob = float(dist.log_prob(torch.as_tensor(position)).item())
    action = candidates[position]
    return int(action.index), position, log_prob, float(value.item()), action, candidate_features, graph_features


def _aggregate_extra(summaries: list[dict[str, Any]]) -> dict[str, Any]:
    heads: Counter[str] = Counter()
    action_types: Counter[str] = Counter()
    candidate_heads: Counter[str] = Counter()
    heuristic_reasons: Counter[str] = Counter()
    missing_node = 0
    missing_edge = 0
    match_count = 0
    decision_count = 0
    for summary in summaries:
        heads.update(summary.get("selected_head_distribution", {}) or {})
        action_types.update(summary.get("selected_action_type_distribution", {}) or {})
        candidate_heads.update(summary.get("candidate_head_distribution", {}) or {})
        heuristic_reasons.update(summary.get("heuristic_prior_reason_distribution", {}) or {})
        missing_node += int(summary.get("selected_missing_node_target_count", 0))
        missing_edge += int(summary.get("selected_missing_edge_target_count", 0))
        match_count += int(summary.get("heuristic_prior_match_count", 0))
        decision_count += int(summary.get("heuristic_prior_decision_count", 0))
    return {
        "selected_head_distribution": dict(heads),
        "selected_action_type_distribution": dict(action_types),
        "candidate_head_distribution": dict(candidate_heads),
        "heuristic_prior_reason_distribution": dict(heuristic_reasons),
        "selected_missing_node_target_count": missing_node,
        "selected_missing_edge_target_count": missing_edge,
        "heuristic_prior_match_count": match_count,
        "heuristic_prior_decision_count": decision_count,
        "heuristic_prior_match_rate": match_count / decision_count if decision_count else 0.0,
        "policy_vs_heuristic_action_divergence_rate": (
            1.0 - (match_count / decision_count) if decision_count else 0.0
        ),
    }


def _heuristic_prior_bias(
    heuristic: M15HeuristicBaseline,
    env,
    agent: str,
    obs,
    catalog: ActionCatalog,
    candidates: list[StructuredAction],
    args: argparse.Namespace,
    *,
    device: torch.device,
) -> torch.Tensor:
    masks = list(env.action_mask(agent))
    heuristic_index = heuristic.act(
        agent,
        obs,
        env,
        catalog,
        masks,
        preference_mode=args.preference_mode,
    )
    bias = torch.zeros((len(candidates),), dtype=torch.float32, device=device)
    position = _candidate_position_for_index(candidates, heuristic_index)
    if position is not None:
        bias[position] = float(args.heuristic_prior_coef)
    return bias


if __name__ == "__main__":
    main()
