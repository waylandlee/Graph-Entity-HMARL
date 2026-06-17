from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

import numpy as np
import torch

from cage4_eahmarl.envs.action_catalog import ActionCatalog
from cage4_eahmarl.envs.cage4_factory import Cage4EnvConfig, blue_agents, empty_messages, make_cage4_env
from cage4_eahmarl.envs.entity_interface import build_entity_observation
from cage4_eahmarl.envs.graph_builder import HETERO_GRAPH_MODES, build_subnet_graph
from cage4_eahmarl.envs.hetero_risk import top_relation_explanations
from cage4_eahmarl.envs.preferences import preference_vector
from cage4_eahmarl.experiments.perturbations import (
    apply_observation_perturbation,
    scenario_to_perturbation,
    scenario_to_preference_mode,
)
from cage4_eahmarl.models.hierarchical_policy import INTENTS

from evaluate import _load_policy, _select_with_preference


DEFAULT_MASK_MODES = [
    "hetero_entity_v2_no_host",
    "hetero_entity_v2_no_agent",
    "hetero_entity_v2_no_mission",
    "hetero_entity_v2_no_traffic",
    "hetero_entity_v2_subnet_only",
]


def _decision_for_graph(
    policy,
    obs: np.ndarray,
    graph,
    mask: list[bool],
    catalog: ActionCatalog,
    agent: str,
    preference,
    topk: int,
) -> dict[str, Any]:
    obs_t = torch.as_tensor(obs, dtype=torch.float32).unsqueeze(0)
    node = torch.as_tensor(graph.node_features, dtype=torch.float32)
    edge_index = torch.as_tensor(graph.edge_index, dtype=torch.long)
    edge = torch.as_tensor(graph.edge_features, dtype=torch.float32)
    pref_t = torch.as_tensor(preference_vector(preference), dtype=torch.float32).unsqueeze(0)

    with torch.no_grad():
        intent_logits, _, _ = policy(obs_t, node, edge_index, edge, preference_vector=pref_t, agent_ids=agent)
        logits = intent_logits.squeeze(0).detach().cpu().float()
        probs = torch.softmax(logits, dim=-1)
        intent_idx = int(torch.argmax(logits).item())
        intent = INTENTS[intent_idx]
        one_hot = torch.nn.functional.one_hot(torch.as_tensor([intent_idx]), num_classes=len(INTENTS)).float()
        _, action_logits, _ = policy(
            obs_t,
            node,
            edge_index,
            edge,
            one_hot,
            preference_vector=pref_t,
            agent_ids=agent,
        )
        action, action_mask, blocked, penalized, raw_top, adjusted_top, candidate_top = _select_with_preference(
            action_logits,
            mask,
            catalog.intent_mask(agent, intent, mask),
            catalog,
            agent,
            preference,
            topk,
            graph_context=graph,
            relation_action_penalty_coef=0.0,
        )

    selected_action = catalog.for_action(agent, action)
    top2 = torch.topk(logits, k=min(2, logits.numel()))
    margin = float((top2.values[0] - top2.values[1]).item()) if logits.numel() > 1 else 0.0
    return {
        "intent": intent,
        "intent_index": intent_idx,
        "intent_logits": [float(value) for value in logits.tolist()],
        "intent_probs": [float(value) for value in probs.tolist()],
        "intent_margin": margin,
        "action": selected_action.to_dict(),
        "action_mask_true_count": int(sum(action_mask)),
        "blocked_actions": blocked,
        "penalized_actions": penalized,
        "raw_top_actions": raw_top,
        "adjusted_top_actions": adjusted_top,
        "candidate_top_actions": candidate_top,
    }


def _intent_l1_delta(left: list[float], right: list[float]) -> float:
    return float(sum(abs(float(a) - float(b)) for a, b in zip(left, right, strict=False)))


def _write_json(path: Path, value: Any) -> None:
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2), encoding="utf-8")


def _write_summary_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fieldnames = [
        "graph_mode",
        "agent",
        "records",
        "intent_changed_rate",
        "action_changed_rate",
        "mean_intent_prob_l1_delta",
        "mean_intent_margin_delta",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_summary_md(path: Path, rows: list[dict[str, Any]], config: dict[str, Any]) -> None:
    lines = [
        "# Hetero Relation Counterfactual Audit",
        "",
        "This low-cost audit replays observations through a frozen Graph-HMARL checkpoint and compares full Hetero Graph v2 against relation-masked graph modes.",
        "",
        f"- checkpoint: `{config['checkpoint']}`",
        f"- full graph mode: `{config['full_graph_mode']}`",
        f"- seed: `{config['seed']}`",
        f"- episodes: `{config['episodes']}`",
        f"- episode steps: `{config['episode_steps']}`",
        f"- eval scenario: `{config['eval_scenario']}`",
        "",
        "| graph_mode | agent | records | intent changed | action changed | mean intent L1 | mean margin delta |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["graph_mode"]),
                    str(row["agent"]),
                    str(row["records"]),
                    f"{float(row['intent_changed_rate']):.3f}",
                    f"{float(row['action_changed_rate']):.3f}",
                    f"{float(row['mean_intent_prob_l1_delta']):.3f}",
                    f"{float(row['mean_intent_margin_delta']):.3f}",
                ]
            )
            + " |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _summary_rows(counters: dict[tuple[str, str], Counter[str]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for (graph_mode, agent), counter in sorted(counters.items()):
        records = int(counter["records"])
        rows.append(
            {
                "graph_mode": graph_mode,
                "agent": agent,
                "records": records,
                "intent_changed_rate": float(counter["intent_changed"]) / max(1, records),
                "action_changed_rate": float(counter["action_changed"]) / max(1, records),
                "mean_intent_prob_l1_delta": float(counter["intent_prob_l1_delta"]) / max(1, records),
                "mean_intent_margin_delta": float(counter["intent_margin_delta"]) / max(1, records),
            }
        )
    return rows


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--episodes", type=int, default=1)
    parser.add_argument("--episode-steps", type=int, default=3)
    parser.add_argument("--seed", type=int, default=1701)
    parser.add_argument("--out-dir", default="/home/waylandlee/research-proposal/cage4-eahmarl/runs")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--preference-mode", default="history_soft")
    parser.add_argument("--eval-scenario", default="default_eval")
    parser.add_argument("--obs-perturbation", choices=["none", "host_alert_order_perturb"], default=None)
    parser.add_argument("--full-graph-mode", choices=sorted(HETERO_GRAPH_MODES), default="hetero_entity_v2")
    parser.add_argument("--mask-graph-modes", nargs="*", choices=sorted(HETERO_GRAPH_MODES), default=DEFAULT_MASK_MODES)
    parser.add_argument("--action-selection-topk", type=int, default=3)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    ckpt, policy = _load_policy(Path(args.checkpoint), responsibility_router_mode="checkpoint")
    if ckpt["algorithm"] != "graph_hmarl":
        raise SystemExit("hetero relation audit requires a graph_hmarl checkpoint")

    run_id = args.run_id or f"m13_hetero_relation_audit_seed{args.seed}"
    run_dir = Path(args.out_dir) / run_id
    if run_dir.exists() and not args.overwrite:
        raise SystemExit(f"run directory exists; pass --overwrite to replace: {run_dir}")
    run_dir.mkdir(parents=True, exist_ok=True)

    graph_modes = [args.full_graph_mode, *[mode for mode in args.mask_graph_modes if mode != args.full_graph_mode]]
    config = {
        **vars(args),
        "run_type": "hetero_relation_counterfactual_audit",
        "algorithm": ckpt["algorithm"],
        "checkpoint_algorithm": ckpt["algorithm"],
        "checkpoint_graph_mode": ckpt.get("graph_mode", ""),
        "checkpoint_graph_encoder": ckpt.get("graph_encoder", ""),
        "graph_modes": graph_modes,
    }
    _write_json(run_dir / "config.json", config)

    env = make_cage4_env(Cage4EnvConfig(steps=args.episode_steps, pad_spaces=True))
    agents = blue_agents(env)
    perturbation = args.obs_perturbation or scenario_to_perturbation(args.eval_scenario)
    preference_mode = scenario_to_preference_mode(args.eval_scenario, args.preference_mode)
    counters: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)

    with (run_dir / "counterfactual_audit.jsonl").open("w", encoding="utf-8") as handle:
        for episode in range(args.episodes):
            obs, _ = env.reset(seed=args.seed + episode)
            catalog = ActionCatalog.from_env(env, agents)
            for step in range(args.episode_steps):
                policy_obs = apply_observation_perturbation(obs, perturbation, seed=args.seed + episode)
                masks = {agent: list(env.action_mask(agent)) for agent in agents}
                full_actions: dict[str, int] = {}
                for agent in agents:
                    entity = build_entity_observation(env, agent, policy_obs[agent], preference_mode=preference_mode)
                    decisions = {}
                    graph_contexts = {}
                    for graph_mode in graph_modes:
                        graph = build_subnet_graph(entity, graph_mode=graph_mode)
                        graph_contexts[graph_mode] = graph.agent_context
                        decisions[graph_mode] = _decision_for_graph(
                            policy,
                            np.asarray(policy_obs[agent], dtype=np.float32),
                            graph,
                            masks[agent],
                            catalog,
                            agent,
                            entity.preference,
                            args.action_selection_topk,
                        )
                    baseline = decisions[args.full_graph_mode]
                    full_actions[agent] = int(baseline["action"]["index"])
                    for graph_mode, decision in decisions.items():
                        intent_changed = decision["intent"] != baseline["intent"]
                        action_changed = decision["action"]["index"] != baseline["action"]["index"]
                        intent_delta = _intent_l1_delta(decision["intent_probs"], baseline["intent_probs"])
                        margin_delta = abs(float(decision["intent_margin"]) - float(baseline["intent_margin"]))
                        key = (graph_mode, agent)
                        counters[key]["records"] += 1
                        counters[key]["intent_changed"] += int(intent_changed)
                        counters[key]["action_changed"] += int(action_changed)
                        counters[key]["intent_prob_l1_delta"] += intent_delta
                        counters[key]["intent_margin_delta"] += margin_delta
                        handle.write(
                            json.dumps(
                                {
                                    "episode": episode,
                                    "step": step,
                                    "agent": agent,
                                    "baseline_graph_mode": args.full_graph_mode,
                                    "graph_mode": graph_mode,
                                    "intent_changed": intent_changed,
                                    "action_changed": action_changed,
                                    "intent_prob_l1_delta": intent_delta,
                                    "intent_margin_delta": margin_delta,
                                    "baseline_intent": baseline["intent"],
                                    "selected_intent": decision["intent"],
                                    "baseline_action": baseline["action"],
                                    "selected_action": decision["action"],
                                    "baseline_adjusted_top_actions": baseline["adjusted_top_actions"],
                                    "adjusted_top_actions": decision["adjusted_top_actions"],
                                    "relation_explanations": top_relation_explanations(graph_contexts[graph_mode]),
                                    "graph_context": graph_contexts[graph_mode],
                                },
                                ensure_ascii=False,
                            )
                            + "\n"
                        )
                obs, _, terminated, truncated, _ = env.step(full_actions, messages=empty_messages(agents))
                if all(terminated.get(agent, False) or truncated.get(agent, False) for agent in agents):
                    break

    rows = _summary_rows(counters)
    _write_summary_csv(run_dir / "counterfactual_summary.csv", rows)
    _write_summary_md(run_dir / "summary.md", rows, config)
    print(f"run_dir={run_dir}")
    print({"rows": len(rows), "records": sum(int(row["records"]) for row in rows)})


if __name__ == "__main__":
    main()
