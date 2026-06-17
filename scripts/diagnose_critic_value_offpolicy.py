from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
import sys
from statistics import mean

import numpy as np
import torch

from cage4_eahmarl.envs.action_catalog import ActionCatalog
from cage4_eahmarl.envs.cage4_factory import Cage4EnvConfig, blue_agents, empty_messages, make_cage4_env
from cage4_eahmarl.envs.entity_interface import build_entity_observation
from cage4_eahmarl.envs.graph_builder import build_subnet_graph
from cage4_eahmarl.envs.preferences import preference_vector
from cage4_eahmarl.experiments.perturbations import (
    apply_observation_perturbation,
    scenario_to_perturbation,
    scenario_to_preference_mode,
)
from cage4_eahmarl.models.hierarchical_policy import INTENTS
from cage4_eahmarl.training.intent_selection import select_intent
from cage4_eahmarl.training.logger import RunLogger
from cage4_eahmarl.training.ppo import masked_logits

SCRIPT_DIR = Path(__file__).resolve().parent
if str(SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPT_DIR))

from evaluate import _load_policy, _select_with_preference


def _parse_named_path(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("expected NAME=PATH")
    name, path = value.split("=", 1)
    name = name.strip()
    path = path.strip()
    if not name:
        raise argparse.ArgumentTypeError("candidate name must not be empty")
    if not path:
        raise argparse.ArgumentTypeError("candidate path must not be empty")
    return name, Path(path)


def _parse_scenario_seed(value: str) -> tuple[str, int]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("expected SCENARIO=SEED")
    scenario, seed_text = value.split("=", 1)
    scenario = scenario.strip()
    if not scenario:
        raise argparse.ArgumentTypeError("scenario must not be empty")
    try:
        seed = int(seed_text)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("seed must be an integer") from exc
    return scenario, seed


def _checkpoint_graph_modes(ckpt: dict[str, object]) -> tuple[str, str]:
    graph_mode = str(ckpt.get("graph_mode", "dynamic"))
    critic_graph_mode = str(ckpt.get("critic_graph_mode", "same"))
    return graph_mode, critic_graph_mode


def _value_prediction(
    ckpt: dict[str, object],
    policy,
    env,
    agent: str,
    obs,
    preference_mode: str,
    recent_conflict_count: int = 0,
    recent_conflict_types: dict[str, int] | None = None,
) -> float:
    obs_t = torch.as_tensor(obs, dtype=torch.float32).unsqueeze(0)
    with torch.no_grad():
        if ckpt["algorithm"] in {"ippo", "mappo"}:
            _, value = policy(obs_t)
            return float(value.squeeze(0))

        entity = build_entity_observation(
            env,
            agent,
            obs,
            preference_mode=preference_mode,
            recent_conflict_count=recent_conflict_count,
            recent_conflict_types=recent_conflict_types,
        )
        pref_t = torch.as_tensor(preference_vector(entity.preference), dtype=torch.float32).unsqueeze(0)
        if ckpt["algorithm"] == "hmarl":
            _, _, value = policy(obs_t, preference_vector=pref_t, agent_ids=agent)
            return float(value.squeeze(0))

        graph_mode, critic_graph_mode = _checkpoint_graph_modes(ckpt)
        graph = build_subnet_graph(entity, graph_mode=graph_mode)
        node = torch.as_tensor(graph.node_features, dtype=torch.float32)
        edge_index = torch.as_tensor(graph.edge_index, dtype=torch.long)
        edge = torch.as_tensor(graph.edge_features, dtype=torch.float32)
        critic_kwargs = {}
        if critic_graph_mode not in {"", "same", graph_mode}:
            critic_graph = build_subnet_graph(entity, graph_mode=critic_graph_mode)
            critic_kwargs = {
                "critic_node_features": torch.as_tensor(critic_graph.node_features, dtype=torch.float32),
                "critic_edge_index": torch.as_tensor(critic_graph.edge_index, dtype=torch.long),
                "critic_edge_features": torch.as_tensor(critic_graph.edge_features, dtype=torch.float32),
            }
        _, _, value = policy(
            obs_t,
            node,
            edge_index,
            edge,
            preference_vector=pref_t,
            agent_ids=agent,
            **critic_kwargs,
        )
        return float(value.squeeze(0))


def _behavior_action(
    ckpt: dict[str, object],
    policy,
    env,
    agent: str,
    obs,
    mask: list[bool],
    catalog: ActionCatalog,
    preference_mode: str,
    recent_conflict_count: int = 0,
    recent_conflict_types: dict[str, int] | None = None,
    relation_action_penalty_coef: float = 0.0,
) -> int:
    obs_t = torch.as_tensor(obs, dtype=torch.float32).unsqueeze(0)
    with torch.no_grad():
        if ckpt["algorithm"] in {"ippo", "mappo"}:
            logits, _ = policy(obs_t)
            return int(torch.argmax(masked_logits(logits.squeeze(0), torch.as_tensor(mask, dtype=torch.bool))).item())

        entity = build_entity_observation(
            env,
            agent,
            obs,
            preference_mode=preference_mode,
            recent_conflict_count=recent_conflict_count,
            recent_conflict_types=recent_conflict_types,
        )
        pref_t = torch.as_tensor(preference_vector(entity.preference), dtype=torch.float32).unsqueeze(0)
        if ckpt["algorithm"] == "hmarl":
            intent_logits, _, _ = policy(obs_t, preference_vector=pref_t, agent_ids=agent)
            graph_context = None
            action_forward = lambda one_hot: policy(
                obs_t,
                one_hot,
                preference_vector=pref_t,
                agent_ids=agent,
            )[1]
        else:
            graph_mode, critic_graph_mode = _checkpoint_graph_modes(ckpt)
            graph = build_subnet_graph(entity, graph_mode=graph_mode)
            node = torch.as_tensor(graph.node_features, dtype=torch.float32)
            edge_index = torch.as_tensor(graph.edge_index, dtype=torch.long)
            edge = torch.as_tensor(graph.edge_features, dtype=torch.float32)
            critic_kwargs = {}
            if critic_graph_mode not in {"", "same", graph_mode}:
                critic_graph = build_subnet_graph(entity, graph_mode=critic_graph_mode)
                critic_kwargs = {
                    "critic_node_features": torch.as_tensor(critic_graph.node_features, dtype=torch.float32),
                    "critic_edge_index": torch.as_tensor(critic_graph.edge_index, dtype=torch.long),
                    "critic_edge_features": torch.as_tensor(critic_graph.edge_features, dtype=torch.float32),
                }
            intent_logits, _, _ = policy(
                obs_t,
                node,
                edge_index,
                edge,
                preference_vector=pref_t,
                agent_ids=agent,
                **critic_kwargs,
            )
            graph_context = graph
            action_forward = lambda one_hot: policy(
                obs_t,
                node,
                edge_index,
                edge,
                one_hot,
                preference_vector=pref_t,
                agent_ids=agent,
                **critic_kwargs,
            )[1]

        intent_idx = select_intent(
            intent_logits.squeeze(0),
            agent=agent,
            mission_phase=entity.preference.mission_phase,
        ).selected_index
        intent = INTENTS[intent_idx]
        intent_mask = catalog.intent_mask(agent, intent, mask)
        one_hot = torch.nn.functional.one_hot(torch.as_tensor([intent_idx]), num_classes=len(INTENTS)).float()
        action_logits = action_forward(one_hot)
        action, *_ = _select_with_preference(
            action_logits,
            mask,
            intent_mask,
            catalog,
            agent,
            entity.preference,
            topk=0,
            graph_context=graph_context,
            relation_action_penalty_coef=relation_action_penalty_coef,
        )
        return action


def _discounted_returns(samples: list[dict[str, object]], gamma: float) -> None:
    by_episode_agent: dict[tuple[str, int, str], list[int]] = defaultdict(list)
    for index, sample in enumerate(samples):
        key = (str(sample["scenario"]), int(sample["episode"]), str(sample["agent"]))
        by_episode_agent[key].append(index)
    for indices in by_episode_agent.values():
        running = 0.0
        for index in reversed(indices):
            sample = samples[index]
            running = float(sample["reward"]) + gamma * running * (1.0 - float(bool(sample["done"])))
            sample["return_target"] = running


def _value_error_metrics(values: list[float], targets: list[float]) -> dict[str, float | int | str]:
    if len(values) != len(targets):
        raise ValueError("values and targets must have the same length")
    if not values:
        return {
            "n": 0,
            "value_mean": "",
            "target_mean": "",
            "bias": "",
            "mae": "",
            "mse": "",
            "rmse": "",
            "corr": "",
            "explained_variance": "",
        }
    pred = np.asarray(values, dtype=np.float64)
    target = np.asarray(targets, dtype=np.float64)
    error = pred - target
    target_var = float(np.var(target))
    error_var = float(np.var(target - pred))
    corr = ""
    if len(values) > 1 and float(np.std(pred)) > 1e-12 and float(np.std(target)) > 1e-12:
        corr = float(np.corrcoef(pred, target)[0, 1])
    return {
        "n": int(len(values)),
        "value_mean": float(np.mean(pred)),
        "target_mean": float(np.mean(target)),
        "bias": float(np.mean(error)),
        "mae": float(np.mean(np.abs(error))),
        "mse": float(np.mean(error * error)),
        "rmse": float(np.sqrt(np.mean(error * error))),
        "corr": corr,
        "explained_variance": float(1.0 - error_var / target_var) if target_var > 1e-12 else "",
    }


def _metric_rows(samples: list[dict[str, object]], candidate_names: list[str]) -> list[dict[str, object]]:
    rows: list[dict[str, object]] = []
    scenarios = sorted({str(sample["scenario"]) for sample in samples})
    for scenario in [*scenarios, "overall"]:
        scenario_samples = samples if scenario == "overall" else [s for s in samples if s["scenario"] == scenario]
        targets = [float(sample["return_target"]) for sample in scenario_samples]
        for candidate in candidate_names:
            values = [float(sample["values"][candidate]) for sample in scenario_samples]
            rows.append(
                {
                    "episode": scenario,
                    "done_reason": "offpolicy_value_diagnostic",
                    "candidate": candidate,
                    "scenario": scenario,
                    **_value_error_metrics(values, targets),
                }
            )
    return rows


def _markdown_table(rows: list[dict[str, object]]) -> str:
    lines = [
        "| scenario | candidate | n | bias | mae | rmse | corr | explained_variance |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        lines.append(
            "| {scenario} | {candidate} | {n} | {bias:.3f} | {mae:.3f} | {rmse:.3f} | {corr} | {ev} |".format(
                scenario=row["scenario"],
                candidate=row["candidate"],
                n=row["n"],
                bias=float(row["bias"]),
                mae=float(row["mae"]),
                rmse=float(row["rmse"]),
                corr=f"{float(row['corr']):.3f}" if isinstance(row["corr"], float) else "",
                ev=f"{float(row['explained_variance']):.3f}" if isinstance(row["explained_variance"], float) else "",
            )
        )
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--behavior-checkpoint", required=True)
    parser.add_argument("--candidate", action="append", type=_parse_named_path, required=True)
    parser.add_argument("--scenario-seed", action="append", type=_parse_scenario_seed, default=[])
    parser.add_argument("--eval-scenario", default="default_eval")
    parser.add_argument("--seed", type=int, default=1701)
    parser.add_argument("--episodes", type=int, default=2)
    parser.add_argument("--episode-steps", type=int, default=20)
    parser.add_argument("--gamma", type=float, default=0.99)
    parser.add_argument("--preference-mode", default="history_soft")
    parser.add_argument("--out-dir", default="/home/waylandlee/research-proposal/cage4-eahmarl/runs")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()
    if args.episodes <= 0:
        parser.error("--episodes must be positive")
    if args.episode_steps <= 0:
        parser.error("--episode-steps must be positive")
    if args.gamma < 0.0 or args.gamma > 1.0:
        parser.error("--gamma must be in [0, 1]")

    scenarios = args.scenario_seed or [(args.eval_scenario, args.seed)]
    behavior_ckpt, behavior_policy = _load_policy(Path(args.behavior_checkpoint))
    behavior_graph_mode, _ = _checkpoint_graph_modes(behavior_ckpt)
    behavior_relation_penalty = float(behavior_ckpt.get("relation_action_penalty_coef", 0.0))
    candidates = [(name, *_load_policy(path)) for name, path in args.candidate]
    candidate_names = [name for name, _, _ in candidates]

    logger = RunLogger(
        args.out_dir,
        run_id=args.run_id or f"critic_value_offpolicy_seed{args.seed}",
        overwrite=args.overwrite,
    )
    config = {
        **{
            key: value
            for key, value in vars(args).items()
            if key not in {"candidate", "scenario_seed", "behavior_checkpoint"}
        },
        "behavior_checkpoint": str(args.behavior_checkpoint),
        "candidate": [{"name": name, "path": str(path)} for name, path in args.candidate],
        "run_type": "evaluation",
        "diagnostic_type": "offpolicy_value",
        "behavior_graph_mode": behavior_graph_mode,
        "candidate_names": candidate_names,
        "scenario_seed": [{"scenario": s, "seed": seed} for s, seed in scenarios],
    }
    logger.write_config(config)
    logger.mark_running(command=" ".join(sys.argv), config=config)
    logger.install_exception_hook()

    env = make_cage4_env(Cage4EnvConfig(steps=args.episode_steps, pad_spaces=True))
    agents = blue_agents(env)
    catalog = ActionCatalog.from_env(env, agents)
    samples: list[dict[str, object]] = []
    episode_returns: list[float] = []
    conflict_history: dict[str, Counter[str]] = {agent: Counter() for agent in agents}

    for scenario, seed in scenarios:
        preference_mode = scenario_to_preference_mode(scenario, args.preference_mode)
        perturbation = scenario_to_perturbation(scenario)
        for episode in range(args.episodes):
            obs, _ = env.reset(seed=seed + episode)
            total_return = 0.0
            for step in range(args.episode_steps):
                policy_obs = apply_observation_perturbation(obs, perturbation, seed=seed + episode)
                masks = {agent: list(env.action_mask(agent)) for agent in agents}
                actions = {}
                step_records = []
                for agent in agents:
                    values = {
                        name: _value_prediction(
                            ckpt,
                            policy,
                            env,
                            agent,
                            policy_obs[agent],
                            preference_mode=preference_mode,
                            recent_conflict_count=sum(conflict_history[agent].values()),
                            recent_conflict_types=dict(conflict_history[agent]),
                        )
                        for name, ckpt, policy in candidates
                    }
                    action = _behavior_action(
                        behavior_ckpt,
                        behavior_policy,
                        env,
                        agent,
                        policy_obs[agent],
                        masks[agent],
                        catalog,
                        preference_mode=preference_mode,
                        recent_conflict_count=sum(conflict_history[agent].values()),
                        recent_conflict_types=dict(conflict_history[agent]),
                        relation_action_penalty_coef=behavior_relation_penalty,
                    )
                    actions[agent] = action
                    step_records.append(
                        {
                            "scenario": scenario,
                            "episode": episode,
                            "step": step,
                            "agent": agent,
                            "values": values,
                        }
                    )
                obs, rewards, terminated, truncated, _ = env.step(actions, messages=empty_messages(agents))
                for record in step_records:
                    agent = str(record["agent"])
                    reward = float(rewards.get(agent, 0.0))
                    done = bool(terminated.get(agent, False) or truncated.get(agent, False))
                    record.update({"reward": reward, "done": done})
                    total_return += reward
                    samples.append(record)
                if all(terminated.get(agent, False) or truncated.get(agent, False) for agent in agents):
                    break
            episode_returns.append(total_return)
            logger.log_episode(
                {
                    "scenario": scenario,
                    "episode": episode,
                    "steps": step + 1,
                    "total_return": total_return,
                }
            )

    _discounted_returns(samples, gamma=args.gamma)
    rows = _metric_rows(samples, candidate_names)
    logger.write_metrics(rows)
    sample_path = logger.run_dir / "value_predictions.jsonl"
    with sample_path.open("w", encoding="utf-8") as handle:
        for sample in samples:
            handle.write(json.dumps(sample, ensure_ascii=False) + "\n")
    summary = {
        "episodes": len(episode_returns),
        "mean_total_return": mean(episode_returns) if episode_returns else "未记录",
        "mean_invalid_action_rate": "未记录",
        "mean_mediator_intervention_rate": 0.0,
    }
    logger.write_summary(
        "off-policy critic value diagnostic",
        summary,
        notes=(
            f"behavior_checkpoint: `{args.behavior_checkpoint}`\n\n"
            f"value_predictions: `{sample_path}`\n\n"
            "## Overall value error\n\n"
            f"{_markdown_table(rows)}"
        ),
    )
    logger.mark_completed({"value_predictions_exists": sample_path.exists()})
    print(f"run_dir={logger.run_dir}")
    print(_markdown_table(rows))


if __name__ == "__main__":
    main()
