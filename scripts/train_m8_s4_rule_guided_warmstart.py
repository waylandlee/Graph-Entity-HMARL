from __future__ import annotations

import argparse
from collections import Counter
from pathlib import Path
import sys

import numpy as np
import torch

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cage4_eahmarl.agents.rule_baseline import RuleBaseline
from cage4_eahmarl.agents.scenario4_rhythm_baseline import Scenario4RhythmBaseline, Scenario4RhythmConfig
from cage4_eahmarl.envs.action_catalog import ActionCatalog, INTENT_ACTION_TYPES, StructuredAction
from cage4_eahmarl.envs.cage4_factory import Cage4EnvConfig, blue_agents, empty_messages, make_cage4_env
from cage4_eahmarl.mediators.rule_mediator import RuleMediator
from cage4_eahmarl.mediators.scenario4_rule_mediator import Scenario4RuleMediator
from cage4_eahmarl.models.hierarchical_policy import INTENTS
from cage4_eahmarl.training.logger import RunLogger
from cage4_eahmarl.training.metrics import EpisodeAccumulator, aggregate_episode_summaries
from cage4_eahmarl.training.ppo import masked_logits
from scripts.evaluate import _load_policy
from scripts.train import _critic_graph_policy_kwargs, _graph_tensors, _with_critic_graph


ACTION_TYPE_TO_INTENT = {
    action_type: intent
    for intent, action_types in INTENT_ACTION_TYPES.items()
    for action_type in action_types
}
ACTION_TYPE_TO_INTENT.setdefault("Sleep", "Stabilize")

RECOVER_RESTORE_ACTION_WEIGHTS = {
    "Sleep": 0.25,
    "Monitor": 0.25,
    "Analyse": 1.0,
    "Remove": 4.0,
    "Restore": 4.0,
    "AllowTrafficZone": 2.0,
    "BlockTrafficZone": 2.0,
}
RECOVER_RESTORE_INTENT_WEIGHTS = {
    "Stabilize": 0.25,
    "Investigate": 1.0,
    "Recover": 3.0,
    "ControlTraffic": 2.0,
}


def _parse_weight_mapping(value: str | None) -> dict[str, float]:
    if value is None:
        return {}
    value = value.strip()
    if not value or value.lower() in {"none", "off"}:
        return {}
    weights: dict[str, float] = {}
    for item in value.split(","):
        item = item.strip()
        if not item:
            continue
        if "=" not in item:
            raise ValueError(f"weight item must be KEY=VALUE, got: {item!r}")
        key, raw = item.split("=", 1)
        key = key.strip()
        if not key:
            raise ValueError("weight key must be non-empty")
        weight = float(raw.strip())
        if weight <= 0.0:
            raise ValueError(f"weight for {key!r} must be positive")
        weights[key] = weight
    return weights


def _resolve_balance_weights(
    profile: str,
    action_type_weights: str | None,
    intent_weights: str | None,
) -> tuple[dict[str, float], dict[str, float]]:
    action = dict(RECOVER_RESTORE_ACTION_WEIGHTS) if profile == "recover_restore" else {}
    intent = dict(RECOVER_RESTORE_INTENT_WEIGHTS) if profile == "recover_restore" else {}
    action.update(_parse_weight_mapping(action_type_weights))
    intent.update(_parse_weight_mapping(intent_weights))
    return action, intent


def _class_weight(weights: dict[str, float], key: str, default: float = 1.0) -> float:
    return float(weights.get(key, default))


def _intent_for_action(action: StructuredAction) -> str:
    return ACTION_TYPE_TO_INTENT.get(action.action_type, "Stabilize")


def _masked_cross_entropy(logits: torch.Tensor, target_index: int, mask: list[bool] | None = None) -> torch.Tensor:
    row = logits.squeeze(0) if logits.dim() > 1 else logits
    if mask is not None:
        row = masked_logits(row, torch.as_tensor(mask, dtype=torch.bool, device=row.device))
    target = torch.as_tensor([int(target_index)], dtype=torch.long, device=row.device)
    return torch.nn.functional.cross_entropy(row.unsqueeze(0), target)


def _make_teacher(name: str):
    if name == "rule":
        return RuleBaseline()
    if name == "rhythm":
        return Scenario4RhythmBaseline(Scenario4RhythmConfig())
    raise ValueError(f"Unknown teacher: {name}")


def _teacher_act(teacher, agent: str, obs, env, catalog: ActionCatalog, mask: list[bool], preference_mode: str) -> int:
    if isinstance(teacher, Scenario4RhythmBaseline):
        return teacher.act(agent, obs, env, catalog, mask, preference_mode=preference_mode)
    return teacher.act(agent, obs, env, catalog, mask)


def _make_mediator(mode: str, catalog: ActionCatalog):
    if mode == "none":
        return None
    if mode == "rule":
        return RuleMediator(catalog)
    if mode == "scenario4_rule":
        return Scenario4RuleMediator(catalog)
    raise ValueError(f"Unknown mediator mode: {mode}")


def _supervised_loss_for_agent(
    policy,
    ckpt: dict,
    env,
    agent: str,
    obs,
    catalog: ActionCatalog,
    mask: list[bool],
    teacher_action_index: int,
    *,
    preference_mode: str,
    graph_mode: str,
    critic_graph_mode: str,
    intent_loss_coef: float,
    action_loss_coef: float,
    intent_class_weights: dict[str, float] | None = None,
    action_type_class_weights: dict[str, float] | None = None,
) -> tuple[torch.Tensor, dict[str, float | str]]:
    teacher_action = catalog.for_action(agent, teacher_action_index)
    teacher_intent = _intent_for_action(teacher_action)
    teacher_intent_idx = INTENTS.index(teacher_intent)
    obs_t = torch.as_tensor(np.asarray(obs, dtype=np.float32), dtype=torch.float32).unsqueeze(0)

    if ckpt["algorithm"] == "hmarl":
        graph = _graph_tensors(env, agent, obs, preference_mode=preference_mode, graph_mode="dynamic")
        preference = torch.as_tensor(graph["preference_vector"], dtype=torch.float32).unsqueeze(0)
        intent_logits, _, _ = policy(obs_t, preference_vector=preference, agent_ids=agent)
        one_hot = torch.nn.functional.one_hot(torch.as_tensor([teacher_intent_idx]), num_classes=len(INTENTS)).float()
        _, action_logits, _ = policy(obs_t, one_hot, preference_vector=preference, agent_ids=agent)
    elif ckpt["algorithm"] == "graph_hmarl":
        graph = _graph_tensors(env, agent, obs, preference_mode=preference_mode, graph_mode=graph_mode)
        graph = _with_critic_graph(graph, env, agent, obs, preference_mode, graph_mode, critic_graph_mode)
        node = torch.as_tensor(graph["node_features"], dtype=torch.float32)
        edge_index = torch.as_tensor(graph["edge_index"], dtype=torch.long)
        edge = torch.as_tensor(graph["edge_features"], dtype=torch.float32)
        preference = torch.as_tensor(graph["preference_vector"], dtype=torch.float32).unsqueeze(0)
        critic_kwargs = _critic_graph_policy_kwargs(graph)
        intent_logits, _, _ = policy(
            obs_t,
            node,
            edge_index,
            edge,
            preference_vector=preference,
            agent_ids=agent,
            **critic_kwargs,
        )
        one_hot = torch.nn.functional.one_hot(torch.as_tensor([teacher_intent_idx]), num_classes=len(INTENTS)).float()
        _, action_logits, _ = policy(
            obs_t,
            node,
            edge_index,
            edge,
            one_hot,
            preference_vector=preference,
            agent_ids=agent,
            **critic_kwargs,
        )
    else:
        raise ValueError("S4-T1 warm-start currently supports hmarl and graph_hmarl checkpoints only")

    intent_loss = _masked_cross_entropy(intent_logits, teacher_intent_idx)
    action_loss = _masked_cross_entropy(action_logits, teacher_action_index, mask)
    intent_weight = _class_weight(intent_class_weights or {}, teacher_intent)
    action_weight = _class_weight(action_type_class_weights or {}, teacher_action.action_type)
    loss = (
        float(intent_loss_coef) * float(intent_weight) * intent_loss
        + float(action_loss_coef) * float(action_weight) * action_loss
    )
    return loss, {
        "teacher_intent": teacher_intent,
        "teacher_action_type": teacher_action.action_type,
        "intent_loss": float(intent_loss.detach()),
        "action_loss": float(action_loss.detach()),
        "intent_loss_weight": float(intent_weight),
        "action_loss_weight": float(action_weight),
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="S4-T1 non-KEEP rule-guided warm-start for M8 Graph/H-MARL.")
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--teacher", choices=["rule", "rhythm"], default="rule")
    parser.add_argument("--teacher-mediator-mode", choices=["none", "rule", "scenario4_rule"], default="scenario4_rule")
    parser.add_argument("--episodes", type=int, default=1)
    parser.add_argument("--episode-steps", type=int, default=100)
    parser.add_argument("--seed", type=int, default=2101)
    parser.add_argument("--lr", type=float, default=1e-4)
    parser.add_argument("--intent-loss-coef", type=float, default=0.2)
    parser.add_argument("--action-loss-coef", type=float, default=1.0)
    parser.add_argument(
        "--balance-profile",
        choices=["none", "recover_restore"],
        default="none",
        help="Optional transparent class-balance profile; recover_restore upweights Remove/Restore/Recover targets.",
    )
    parser.add_argument(
        "--action-type-loss-weights",
        default="",
        help="Comma-separated action_type=weight overrides, e.g. Remove=4,Restore=4,Monitor=0.25.",
    )
    parser.add_argument(
        "--intent-loss-weights",
        default="",
        help="Comma-separated intent=weight overrides, e.g. Recover=3,Stabilize=0.25.",
    )
    parser.add_argument("--preference-mode", default="history_soft")
    parser.add_argument("--graph-mode", default="dynamic")
    parser.add_argument("--critic-graph-mode", default="same")
    parser.add_argument("--out-dir", default="/home/waylandlee/research-proposal/cage4-eahmarl/runs")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--tag", default="m8_s4_t1_rule_guided_warmstart")
    parser.add_argument("--ablation", default="s4_t1_rule_guided_warmstart")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    if args.lr <= 0.0:
        parser.error("--lr must be positive")
    if args.intent_loss_coef < 0.0 or args.action_loss_coef < 0.0:
        parser.error("loss coefficients must be non-negative")
    try:
        action_type_class_weights, intent_class_weights = _resolve_balance_weights(
            args.balance_profile,
            args.action_type_loss_weights,
            args.intent_loss_weights,
        )
    except ValueError as exc:
        parser.error(str(exc))

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    ckpt, policy = _load_policy(Path(args.checkpoint))
    if ckpt["algorithm"] not in {"hmarl", "graph_hmarl"}:
        parser.error("S4-T1 warm-start currently supports hmarl/graph_hmarl checkpoints only")
    policy.train()
    optimizer = torch.optim.Adam(policy.parameters(), lr=args.lr)

    logger = RunLogger(
        args.out_dir,
        run_id=args.run_id or f"s4_t1_{args.teacher}_warmstart_seed{args.seed}",
        overwrite=args.overwrite,
        resume=args.resume,
    )
    run_config = {
        **vars(args),
        "run_type": "train",
        "algorithm": ckpt["algorithm"],
        "base_checkpoint": str(args.checkpoint),
        "fairness_boundary": "non_KEEP_rule_guided_no_hidden_state_no_reward_or_evaluator_change",
        "balance_profile": args.balance_profile,
        "action_type_class_weights": action_type_class_weights,
        "intent_class_weights": intent_class_weights,
        "train_seed": args.seed,
        "eval_seed": "",
    }
    logger.write_config(run_config)
    logger.mark_running(command=" ".join(sys.argv), config=run_config)
    logger.install_exception_hook()

    env = make_cage4_env(Cage4EnvConfig(steps=args.episode_steps, pad_spaces=True))
    agents = blue_agents(env)
    teacher = _make_teacher(args.teacher)
    episode_summaries = []
    training_rows = []
    loss_values = []
    intent_counts: Counter[str] = Counter()
    action_counts: Counter[str] = Counter()

    for episode in range(args.episodes):
        obs, info = env.reset(seed=args.seed + episode)
        catalog = ActionCatalog.from_env(env, agents)
        mediator = _make_mediator(args.teacher_mediator_mode, catalog)
        acc = EpisodeAccumulator(episode)
        for step in range(args.episode_steps):
            masks = {agent: list(env.action_mask(agent)) for agent in agents}
            raw_actions = {
                agent: _teacher_act(teacher, agent, obs[agent], env, catalog, masks[agent], args.preference_mode)
                for agent in agents
            }
            decision = mediator.mediate(raw_actions) if mediator is not None else None
            executed = {
                agent: decision.mediated_actions[agent].index if decision is not None else action
                for agent, action in raw_actions.items()
            }
            structured = {agent: catalog.for_action(agent, action) for agent, action in executed.items()}

            losses = []
            per_agent_details = {}
            for agent in agents:
                loss, details = _supervised_loss_for_agent(
                    policy,
                    ckpt,
                    env,
                    agent,
                    obs[agent],
                    catalog,
                    masks[agent],
                    int(executed[agent]),
                    preference_mode=args.preference_mode,
                    graph_mode=args.graph_mode,
                    critic_graph_mode=args.critic_graph_mode,
                    intent_loss_coef=args.intent_loss_coef,
                    action_loss_coef=args.action_loss_coef,
                    intent_class_weights=intent_class_weights,
                    action_type_class_weights=action_type_class_weights,
                )
                losses.append(loss)
                per_agent_details[agent] = details
                intent_counts[str(details["teacher_intent"])] += 1
                action_counts[str(details["teacher_action_type"])] += 1
            batch_loss = torch.stack(losses).mean()
            optimizer.zero_grad(set_to_none=True)
            batch_loss.backward()
            torch.nn.utils.clip_grad_norm_(policy.parameters(), 1.0)
            optimizer.step()
            loss_values.append(float(batch_loss.detach()))

            obs, rewards, terminated, truncated, info = env.step(executed, messages=empty_messages(agents))
            acc.record_step(rewards, structured, masks, decision)
            logger.log_episode(
                {
                    "episode": episode,
                    "step": step,
                    "teacher_actions": {agent: action.to_dict() for agent, action in structured.items()},
                    "teacher_details": per_agent_details,
                    "loss": float(batch_loss.detach()),
                    "rewards": rewards,
                }
            )
            if all(terminated.get(agent, False) or truncated.get(agent, False) for agent in agents):
                break
        summary = acc.summary()
        summary.update(
            {
                "loss": float(np.mean(loss_values)) if loss_values else 0.0,
                "teacher": args.teacher,
                "teacher_mediator_mode": args.teacher_mediator_mode,
                "intent_distribution": dict(intent_counts),
                "action_type_distribution": dict(action_counts),
            }
        )
        episode_summaries.append(summary)
        training_rows.append(summary)

    aggregate = aggregate_episode_summaries(episode_summaries)
    latest_loss = float(loss_values[-1]) if loss_values else 0.0
    mean_loss = float(np.mean(loss_values)) if loss_values else 0.0
    checkpoint = logger.run_dir / "checkpoint.pt"
    out_ckpt = dict(ckpt)
    out_ckpt.update(
        {
            "state_dict": policy.state_dict(),
            "seed": args.seed,
            "preference_mode": args.preference_mode,
            "graph_mode": args.graph_mode,
            "critic_graph_mode": args.critic_graph_mode,
            "s4_t1_rule_guided_warmstart": True,
            "s4_t1_teacher": args.teacher,
            "s4_t1_teacher_mediator_mode": args.teacher_mediator_mode,
            "s4_t1_intent_loss_coef": args.intent_loss_coef,
            "s4_t1_action_loss_coef": args.action_loss_coef,
            "s4_t1_balance_profile": args.balance_profile,
            "s4_t1_action_type_class_weights": action_type_class_weights,
            "s4_t1_intent_class_weights": intent_class_weights,
            "s4_t1_base_checkpoint": str(args.checkpoint),
            "ablation": args.ablation,
            "tag": args.tag,
        }
    )
    torch.save(out_ckpt, checkpoint)
    for row in training_rows:
        row["checkpoint_exists"] = checkpoint.exists()
        row["mean_supervised_loss"] = mean_loss
        row["latest_supervised_loss"] = latest_loss
        row["balance_profile"] = args.balance_profile
        row["action_type_class_weights"] = action_type_class_weights
        row["intent_class_weights"] = intent_class_weights
    logger.write_metrics(training_rows)
    logger.write_summary(
        "S4-T1 rule-guided warm-start",
        {
            **aggregate,
            "teacher": args.teacher,
            "teacher_mediator_mode": args.teacher_mediator_mode,
            "mean_supervised_loss": mean_loss,
            "latest_supervised_loss": latest_loss,
            "balance_profile": args.balance_profile,
            "action_type_class_weights": action_type_class_weights,
            "intent_class_weights": intent_class_weights,
            "checkpoint_exists": checkpoint.exists(),
        },
        notes=(
            "Fairness: non-KEEP rule-guided warm-start only. "
            "No KEEP traces/weights, hidden state, future red action, or reward/evaluator changes.\n\n"
            f"checkpoint: `{checkpoint}`"
        ),
    )
    logger.mark_completed({"checkpoint_exists": checkpoint.exists(), "mean_supervised_loss": mean_loss})
    print(f"run_dir={logger.run_dir}")
    print({"mean_supervised_loss": mean_loss, "latest_supervised_loss": latest_loss, **aggregate})
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
