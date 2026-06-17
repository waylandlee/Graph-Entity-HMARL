from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any


LEARNING_ALGORITHMS = {"ippo", "mappo", "hmarl", "graph_hmarl"}
BASELINE_ALGORITHMS = {"sleep", "random", "rule"}


@dataclass(frozen=True)
class ExperimentSpec:
    algorithm: str
    seed: int
    updates: int
    rollout_steps: int
    episode_steps: int
    preference_mode: str
    head_mode: str
    mediator_mode: str
    eval_mediator_mode: str
    pref_loss_coef: float
    relation_action_penalty_coef: float
    intent_entropy_coef: float
    intent_balance_coef: float
    intent_balance_temperature: float
    intent_margin_coef: float
    intent_margin_target: float
    responsibility_router_mode: str
    responsibility_router_alpha: float
    responsibility_router_hidden_dim: int
    responsibility_router_prior_coef: float
    intent_selection_mode: str
    intent_tiebreak_margin: float
    eval_scenarios: list[str]
    eval_seed_groups: list[int]
    scenario_eval_seed_offsets: dict[str, int]
    eval_episodes: int
    action_selection_topk: int
    scenario4_topology_mask_mode: str
    scenario4_allow_cross_group_host_actions: bool
    scenario4_allow_block_mission_critical: bool
    scenario4_role_prior_coef: float
    obs_perturbation: str
    graph_mode: str
    graph_encoder: str
    graph_heads: int
    graph_rounds: int
    record_intents: bool
    ablation: str
    tag: str
    out_dir: str
    run_id: str

    @property
    def is_learning(self) -> bool:
        return self.algorithm in LEARNING_ALGORITHMS


@dataclass(frozen=True)
class BaselineSpec:
    method: str
    seed: int
    episodes: int
    episode_steps: int
    mediator_mode: str
    tag: str
    out_dir: str
    run_id: str


@dataclass(frozen=True)
class M7Config:
    project_root: str
    out_dir: str
    tag: str
    algorithms: list[str]
    seeds: list[int]
    eval_scenarios: list[str]
    learning_budget: dict[str, int]
    baseline_budget: dict[str, int]
    ablations: list[dict[str, Any]]
    limit_overrides: dict[str, int]
    eval_seed_groups: list[int]
    scenario_eval_seed_offsets: dict[str, int]
    experiments: list[dict[str, Any]]


def stable_run_id(
    tag: str,
    phase: str,
    algorithm: str,
    seed: int,
    scenario: str | None = None,
    ablation: str | None = None,
) -> str:
    parts = [tag, phase, algorithm]
    if ablation:
        parts.append(ablation)
    if scenario:
        parts.append(scenario)
    parts.append(f"seed{seed}")
    return "_".join(_clean(part) for part in parts if part)


def stable_eval_run_id(
    tag: str,
    algorithm: str,
    train_seed: int,
    eval_seed: int,
    scenario: str,
    ablation: str,
) -> str:
    parts = [
        tag,
        "eval",
        algorithm,
        ablation,
        scenario,
        f"train_seed{train_seed}",
        f"eval_seed{eval_seed}",
    ]
    return "_".join(_clean(part) for part in parts if part)


def _clean(value: str) -> str:
    return value.replace("-", "_").replace("/", "_").replace(" ", "_")


def load_m7_config(path: Path | str) -> M7Config:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    required = [
        "project_root",
        "out_dir",
        "tag",
        "algorithms",
        "seeds",
        "eval_scenarios",
        "learning_budget",
        "baseline_budget",
        "ablations",
    ]
    missing = [key for key in required if key not in data]
    if missing:
        raise ValueError(f"M7 config missing required fields: {missing}")
    return M7Config(
        project_root=data["project_root"],
        out_dir=data["out_dir"],
        tag=data["tag"],
        algorithms=list(data["algorithms"]),
        seeds=[int(seed) for seed in data["seeds"]],
        eval_scenarios=list(data["eval_scenarios"]),
        learning_budget=dict(data["learning_budget"]),
        baseline_budget=dict(data["baseline_budget"]),
        ablations=list(data["ablations"]),
        limit_overrides=dict(data.get("limit_overrides", {})),
        eval_seed_groups=[int(seed) for seed in data.get("eval_seed_groups", [])],
        scenario_eval_seed_offsets={
            str(scenario): int(offset)
            for scenario, offset in data.get("scenario_eval_seed_offsets", {}).items()
        },
        experiments=list(data.get("experiments", [])),
    )


def generate_learning_specs(config: M7Config, quick: bool = False) -> list[ExperimentSpec]:
    budget = dict(config.learning_budget)
    if quick:
        budget.update(
            {
                key: config.limit_overrides[key]
                for key in ("updates", "rollout_steps", "episode_steps", "eval_episodes")
                if key in config.limit_overrides
            }
        )
    specs: list[ExperimentSpec] = []
    experiment_items = config.experiments or [
        {
            "name": "main",
            "algorithm": algorithm,
            "preference_mode": "static" if algorithm == "graph_hmarl" else "none",
            "head_mode": "shared",
            "mediator_mode": "none",
        }
        for algorithm in config.algorithms
    ]
    for item in experiment_items:
        algorithm = item["algorithm"]
        if algorithm not in LEARNING_ALGORITHMS:
            continue
        for seed in config.seeds:
            ablation = item.get("name", "main")
            specs.append(
                ExperimentSpec(
                    algorithm=algorithm,
                    seed=seed,
                    updates=int(budget["updates"]),
                    rollout_steps=int(budget["rollout_steps"]),
                    episode_steps=int(budget["episode_steps"]),
                    preference_mode=item.get("preference_mode", "static" if algorithm == "graph_hmarl" else "none"),
                    head_mode=item.get("head_mode", "shared"),
                    mediator_mode=_train_mediator_mode(item),
                    eval_mediator_mode=_eval_mediator_mode(item),
                    pref_loss_coef=_pref_loss_coef(item),
                    relation_action_penalty_coef=_relation_action_penalty_coef(item),
                    intent_entropy_coef=_intent_entropy_coef(item),
                    intent_balance_coef=_intent_balance_coef(item),
                    intent_balance_temperature=_intent_balance_temperature(item),
                    intent_margin_coef=_intent_margin_coef(item),
                    intent_margin_target=_intent_margin_target(item),
                    responsibility_router_mode=_responsibility_router_mode(item),
                    responsibility_router_alpha=_responsibility_router_alpha(item),
                    responsibility_router_hidden_dim=_responsibility_router_hidden_dim(item),
                    responsibility_router_prior_coef=_responsibility_router_prior_coef(item),
                    intent_selection_mode=_intent_selection_mode(item),
                    intent_tiebreak_margin=_intent_tiebreak_margin(item),
                    eval_scenarios=config.eval_scenarios[:1] if quick else config.eval_scenarios,
                    eval_seed_groups=_eval_seed_groups(config, seed),
                    scenario_eval_seed_offsets=dict(config.scenario_eval_seed_offsets),
                    eval_episodes=int(budget["eval_episodes"]),
                    action_selection_topk=int(item.get("action_selection_topk", 3)),
                    scenario4_topology_mask_mode=str(item.get("scenario4_topology_mask_mode", "off")),
                    scenario4_allow_cross_group_host_actions=bool(item.get("scenario4_allow_cross_group_host_actions", False)),
                    scenario4_allow_block_mission_critical=bool(item.get("scenario4_allow_block_mission_critical", False)),
                    scenario4_role_prior_coef=float(item.get("scenario4_role_prior_coef", 0.0)),
                    obs_perturbation=item.get("obs_perturbation", "none"),
                    graph_mode=item.get("graph_mode", "dynamic"),
                    graph_encoder=item.get("graph_encoder", "simple"),
                    graph_heads=int(item.get("graph_heads", 4)),
                    graph_rounds=int(item.get("graph_rounds", 1)),
                    record_intents=item.get("record_intents", algorithm in {"hmarl", "graph_hmarl"}),
                    ablation=ablation,
                    tag=config.tag,
                    out_dir=config.out_dir,
                    run_id=stable_run_id(config.tag, "train", algorithm, seed, ablation=ablation),
                )
            )
    return specs


def generate_baseline_specs(config: M7Config, quick: bool = False) -> list[BaselineSpec]:
    budget = dict(config.baseline_budget)
    if quick and "baseline_episodes" in config.limit_overrides:
        budget["episodes"] = config.limit_overrides["baseline_episodes"]
    if quick and "episode_steps" in config.limit_overrides:
        budget["episode_steps"] = config.limit_overrides["episode_steps"]
    specs: list[BaselineSpec] = []
    for algorithm in config.algorithms:
        if algorithm not in BASELINE_ALGORITHMS:
            continue
        for seed in config.seeds:
            specs.append(
                BaselineSpec(
                    method=algorithm,
                    seed=seed,
                    episodes=int(budget["episodes"]),
                    episode_steps=int(budget["episode_steps"]),
                    mediator_mode="none",
                    tag=config.tag,
                    out_dir=config.out_dir,
                    run_id=stable_run_id(config.tag, "baseline", algorithm, seed),
                )
            )
    return specs


def generate_ablation_specs(config: M7Config, quick: bool = False) -> list[ExperimentSpec]:
    budget = dict(config.learning_budget)
    if quick:
        budget.update(
            {
                key: config.limit_overrides[key]
                for key in ("updates", "rollout_steps", "episode_steps", "eval_episodes")
                if key in config.limit_overrides
            }
        )
    specs: list[ExperimentSpec] = []
    seeds = config.seeds[:1] if quick else config.seeds
    for ablation in config.ablations:
        algorithm = ablation["algorithm"]
        if algorithm not in LEARNING_ALGORITHMS:
            continue
        for seed in seeds:
            ablation_name = ablation["name"]
            specs.append(
                ExperimentSpec(
                    algorithm=algorithm,
                    seed=seed,
                    updates=int(budget["updates"]),
                    rollout_steps=int(budget["rollout_steps"]),
                    episode_steps=int(budget["episode_steps"]),
                    preference_mode=ablation.get("preference_mode", "none"),
                    head_mode=ablation.get("head_mode", "shared"),
                    mediator_mode=_train_mediator_mode(ablation),
                    eval_mediator_mode=_eval_mediator_mode(ablation),
                    pref_loss_coef=_pref_loss_coef(ablation),
                    relation_action_penalty_coef=_relation_action_penalty_coef(ablation),
                    intent_entropy_coef=_intent_entropy_coef(ablation),
                    intent_balance_coef=_intent_balance_coef(ablation),
                    intent_balance_temperature=_intent_balance_temperature(ablation),
                    intent_margin_coef=_intent_margin_coef(ablation),
                    intent_margin_target=_intent_margin_target(ablation),
                    responsibility_router_mode=_responsibility_router_mode(ablation),
                    responsibility_router_alpha=_responsibility_router_alpha(ablation),
                    responsibility_router_hidden_dim=_responsibility_router_hidden_dim(ablation),
                    responsibility_router_prior_coef=_responsibility_router_prior_coef(ablation),
                    intent_selection_mode=_intent_selection_mode(ablation),
                    intent_tiebreak_margin=_intent_tiebreak_margin(ablation),
                    eval_scenarios=config.eval_scenarios[:1] if quick else config.eval_scenarios,
                    eval_seed_groups=_eval_seed_groups(config, seed),
                    scenario_eval_seed_offsets=dict(config.scenario_eval_seed_offsets),
                    eval_episodes=int(budget["eval_episodes"]),
                    action_selection_topk=int(ablation.get("action_selection_topk", 3)),
                    scenario4_topology_mask_mode=str(ablation.get("scenario4_topology_mask_mode", "off")),
                    scenario4_allow_cross_group_host_actions=bool(ablation.get("scenario4_allow_cross_group_host_actions", False)),
                    scenario4_allow_block_mission_critical=bool(ablation.get("scenario4_allow_block_mission_critical", False)),
                    scenario4_role_prior_coef=float(ablation.get("scenario4_role_prior_coef", 0.0)),
                    obs_perturbation=ablation.get("obs_perturbation", "none"),
                    graph_mode=ablation.get("graph_mode", "dynamic"),
                    graph_encoder=ablation.get("graph_encoder", "simple"),
                    graph_heads=int(ablation.get("graph_heads", 4)),
                    graph_rounds=int(ablation.get("graph_rounds", 1)),
                    record_intents=algorithm in {"hmarl", "graph_hmarl"},
                    ablation=ablation_name,
                    tag=config.tag,
                    out_dir=config.out_dir,
                    run_id=stable_run_id(config.tag, "train", algorithm, seed, ablation=ablation_name),
                )
            )
    return specs


def _eval_seed_groups(config: M7Config, train_seed: int) -> list[int]:
    if config.eval_seed_groups:
        return config.eval_seed_groups
    return []


def _train_mediator_mode(item: dict[str, Any]) -> str:
    if "train_mediator_mode" in item:
        return item["train_mediator_mode"]
    mediator_mode = item.get("mediator_mode", "none")
    return "rule" if mediator_mode == "topk" else mediator_mode


def _eval_mediator_mode(item: dict[str, Any]) -> str:
    return item.get("eval_mediator_mode", item.get("mediator_mode", "none"))


def _pref_loss_coef(item: dict[str, Any]) -> float:
    return float(item.get("pref_loss_coef", 0.0))


def _relation_action_penalty_coef(item: dict[str, Any]) -> float:
    return float(item.get("relation_action_penalty_coef", 0.0))


def _intent_entropy_coef(item: dict[str, Any]) -> float:
    return float(item.get("intent_entropy_coef", 0.0))


def _intent_balance_coef(item: dict[str, Any]) -> float:
    return float(item.get("intent_balance_coef", 0.0))


def _intent_balance_temperature(item: dict[str, Any]) -> float:
    return float(item.get("intent_balance_temperature", 1.0))


def _intent_margin_coef(item: dict[str, Any]) -> float:
    return float(item.get("intent_margin_coef", 0.0))


def _intent_margin_target(item: dict[str, Any]) -> float:
    return float(item.get("intent_margin_target", 0.25))


def _responsibility_router_mode(item: dict[str, Any]) -> str:
    return str(item.get("responsibility_router_mode", "none"))


def _responsibility_router_alpha(item: dict[str, Any]) -> float:
    return float(item.get("responsibility_router_alpha", 0.0))


def _responsibility_router_hidden_dim(item: dict[str, Any]) -> int:
    return int(item.get("responsibility_router_hidden_dim", 0))


def _responsibility_router_prior_coef(item: dict[str, Any]) -> float:
    return float(item.get("responsibility_router_prior_coef", 0.0))


def _intent_selection_mode(item: dict[str, Any]) -> str:
    return str(item.get("intent_selection_mode", "argmax"))


def _intent_tiebreak_margin(item: dict[str, Any]) -> float:
    return float(item.get("intent_tiebreak_margin", 0.0))
