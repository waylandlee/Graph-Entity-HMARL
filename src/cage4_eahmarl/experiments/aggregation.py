from __future__ import annotations

from collections import defaultdict
from collections import Counter
import csv
import json
from math import sqrt
from pathlib import Path
from statistics import mean, pstdev, stdev
from typing import Any


SUMMARY_FIELDS = [
    "run_id",
    "run_type",
    "algorithm",
    "method",
    "seed",
    "train_seed",
    "eval_seed",
    "eval_seed_group",
    "tag",
    "eval_scenario",
    "scenario_semantics",
    "ablation",
    "preference_mode",
    "head_mode",
    "mediator_mode",
    "graph_mode",
    "graph_encoder",
    "responsibility_router_mode",
    "responsibility_router_alpha",
    "relation_action_penalty_coef",
    "status",
    "episodes",
    "mean_total_return",
    "std_total_return",
    "mean_sum_agent_return",
    "mean_agent_return",
    "mean_step_mean_reward_score",
    "std_step_mean_reward_score",
    "mean_invalid_action_rate",
    "mean_mediator_intervention_rate",
    "mean_mission_preference_violation_rate",
    "mean_authority_violation_rate",
    "mean_mission_critical_block_rate",
    "mean_traffic_conflict_rate",
    "mean_mediator_changed_traffic_rate",
    "mean_preference_block_violation_rate",
    "mean_blocked_by_preference_guard_rate",
    "mean_restore_after_block_guard_rate",
    "mean_allow_after_block_guard_rate",
    "mean_soft_penalty_candidate_rate",
    "mean_soft_penalty_selected_rate",
    "mean_topk_mediator_replacement_rate",
    "mean_topk_selected_rank_mean",
    "mean_topk_critical_block_avoided_rate",
    "mean_topk_fallback_sleep_rate",
    "mean_topk_action_deviation_cost",
    "mean_pref_loss_coef",
    "mean_pref_loss_value",
    "mean_weighted_loss_pref",
    "mean_intent_entropy_coef",
    "mean_train_intent_entropy",
    "mean_weighted_intent_entropy_bonus",
    "mean_intent_balance_coef",
    "mean_intent_balance_temperature",
    "mean_intent_balance_loss",
    "mean_weighted_intent_balance_loss",
    "mean_intent_margin_coef",
    "mean_intent_margin_target",
    "mean_intent_margin_loss",
    "mean_weighted_intent_margin_loss",
    "mean_train_intent_top1_margin",
    "mean_responsibility_router_prior_coef",
    "mean_responsibility_router_prior_loss",
    "mean_weighted_responsibility_router_prior_loss",
    "mean_intent_top1_margin",
    "mean_eval_intent_top1_margin",
    "mean_intent_prob_entropy",
    "mean_intent_tiebreak_rate",
    "mean_agent_intent_collapse_count",
    "mean_preference_penalty_mean",
    "mean_preference_penalty_active_rate",
    "mean_intent_entropy",
    "mean_restore_action_rate",
    "mean_traffic_control_action_rate",
    "checkpoint_exists",
    "checkpoint_load_success_rate",
    "action_type_distribution",
    "intent_distribution",
    "conflict_type_distribution",
    "guard_blocked_action_distribution",
    "soft_penalized_action_distribution",
    "raw_top_action_distribution",
    "per_agent_intent_distribution",
    "per_agent_intent_entropy",
    "per_agent_intent_top1_share",
]

GAP_FIELDS = [
    "algorithm",
    "train_seed",
    "eval_seed_group",
    "ablation",
    "scenario",
    "default_mean_return",
    "scenario_mean_return",
    "generalization_gap",
    "relative_gap",
]

STATISTICS_FIELDS = [
    "algorithm",
    "ablation",
    "eval_scenario",
    "graph_mode",
    "graph_encoder",
    "head_mode",
    "preference_mode",
    "n",
    "mean_return",
    "std_return",
    "ci95_low",
    "ci95_high",
    "mean_invalid_action_rate",
    "mean_mission_critical_block_rate",
    "mean_mediator_intervention_rate",
    "mean_intent_entropy",
    "mean_intent_tiebreak_rate",
    "mean_topk_mediator_replacement_rate",
    "checkpoint_load_success_rate",
]

FAILURE_CASE_FIELDS = [
    "run_id",
    "algorithm",
    "ablation",
    "train_seed",
    "eval_seed_group",
    "eval_scenario",
    "graph_mode",
    "graph_encoder",
    "failure_types",
    "mean_total_return",
    "mean_invalid_action_rate",
    "mean_mission_critical_block_rate",
    "mean_mediator_intervention_rate",
    "mean_intent_entropy",
    "mean_intent_tiebreak_rate",
    "checkpoint_load_success_rate",
]

SCENARIO_SEMANTICS = {
    "default_eval": "in-distribution evaluation",
    "unseen_seed_eval": "unseen-seed evaluation; verify config seed offsets",
    "host_alert_order_perturb": "observation-level host alert order perturbation",
    "mission_preference_shift": "project-side preference sensitivity test",
    "baseline": "baseline policy evaluation",
    "train": "training diagnostics",
}


def collect_run_rows(runs_dir: Path | str, tag: str = "m7") -> list[dict[str, Any]]:
    root = Path(runs_dir)
    rows: list[dict[str, Any]] = []
    for run_dir in sorted(path for path in root.iterdir() if path.is_dir()):
        if not (run_dir / "config.json").exists():
            continue
        config = _read_json(run_dir / "config.json")
        if tag and config.get("tag") != tag:
            continue
        status = _read_json(run_dir / "run_status.json")
        metrics = _read_metrics(run_dir / "metrics.csv")
        total_returns = [float(row["total_return"]) for row in metrics if row.get("total_return") not in (None, "")]
        mean_agent_returns = [
            float(row["mean_agent_return"])
            for row in metrics
            if row.get("mean_agent_return") not in (None, "")
        ]
        sum_agent_returns = _numeric_values(metrics, "sum_agent_return") or total_returns
        step_mean_reward_scores = _numeric_values(metrics, "step_mean_reward_score") or mean_agent_returns
        invalid_rates = [float(row["invalid_action_rate"]) for row in metrics if row.get("invalid_action_rate") not in (None, "")]
        intervention_rates = [
            float(row["mediator_intervention_rate"])
            for row in metrics
            if row.get("mediator_intervention_rate") not in (None, "")
        ]
        mission_violation_rates = [
            float(row["mission_preference_violation_rate"])
            for row in metrics
            if row.get("mission_preference_violation_rate") not in (None, "")
        ]
        authority_violation_rates = [
            float(row["authority_violation_rate"])
            for row in metrics
            if row.get("authority_violation_rate") not in (None, "")
        ]
        mission_critical_block_rates = [
            float(row["mission_critical_block_rate"])
            for row in metrics
            if row.get("mission_critical_block_rate") not in (None, "")
        ]
        traffic_conflict_rates = [
            float(row["traffic_conflict_rate"])
            for row in metrics
            if row.get("traffic_conflict_rate") not in (None, "")
        ]
        mediator_changed_traffic_rates = [
            float(row["mediator_changed_traffic_rate"])
            for row in metrics
            if row.get("mediator_changed_traffic_rate") not in (None, "")
        ]
        preference_block_violation_rates = [
            float(row["preference_block_violation_rate"])
            for row in metrics
            if row.get("preference_block_violation_rate") not in (None, "")
        ]
        blocked_guard_rates = [
            float(row["blocked_by_preference_guard_rate"])
            for row in metrics
            if row.get("blocked_by_preference_guard_rate") not in (None, "")
        ]
        restore_after_guard_rates = [
            float(row["restore_after_block_guard_rate"])
            for row in metrics
            if row.get("restore_after_block_guard_rate") not in (None, "")
        ]
        allow_after_guard_rates = [
            float(row["allow_after_block_guard_rate"])
            for row in metrics
            if row.get("allow_after_block_guard_rate") not in (None, "")
        ]
        soft_penalty_candidate_rates = [
            float(row["soft_penalty_candidate_rate"])
            for row in metrics
            if row.get("soft_penalty_candidate_rate") not in (None, "")
        ]
        soft_penalty_selected_rates = [
            float(row["soft_penalty_selected_rate"])
            for row in metrics
            if row.get("soft_penalty_selected_rate") not in (None, "")
        ]
        topk_replacement_rates = [
            float(row["topk_mediator_replacement_rate"])
            for row in metrics
            if row.get("topk_mediator_replacement_rate") not in (None, "")
        ]
        topk_selected_rank_means = [
            float(row["topk_selected_rank_mean"])
            for row in metrics
            if row.get("topk_selected_rank_mean") not in (None, "")
        ]
        topk_critical_block_avoided_rates = [
            float(row["topk_critical_block_avoided_rate"])
            for row in metrics
            if row.get("topk_critical_block_avoided_rate") not in (None, "")
        ]
        topk_fallback_sleep_rates = [
            float(row["topk_fallback_sleep_rate"])
            for row in metrics
            if row.get("topk_fallback_sleep_rate") not in (None, "")
        ]
        topk_action_deviation_costs = [
            float(row["topk_action_deviation_cost"])
            for row in metrics
            if row.get("topk_action_deviation_cost") not in (None, "")
        ]
        pref_loss_coefs = _numeric_values(
            metrics,
            "pref_loss_coef",
            "preference_loss_coef",
            "action_preference_loss_coef",
        )
        pref_loss_values = _numeric_values(
            metrics,
            "pref_loss_value",
            "loss_pref",
            "preference_loss_value",
            "action_preference_loss_value",
            "action_preference_loss",
        )
        weighted_pref_losses = _numeric_values(metrics, "weighted_loss_pref")
        intent_entropy_coefs = _numeric_values(metrics, "intent_entropy_coef")
        train_intent_entropies = _numeric_values(metrics, "train_intent_entropy")
        weighted_intent_entropy_bonuses = _numeric_values(metrics, "weighted_intent_entropy_bonus")
        intent_balance_coefs = _numeric_values(metrics, "intent_balance_coef")
        intent_balance_temperatures = _numeric_values(metrics, "intent_balance_temperature")
        intent_balance_losses = _numeric_values(metrics, "intent_balance_loss")
        weighted_intent_balance_losses = _numeric_values(metrics, "weighted_intent_balance_loss")
        intent_margin_coefs = _numeric_values(metrics, "intent_margin_coef")
        intent_margin_targets = _numeric_values(metrics, "intent_margin_target")
        intent_margin_losses = _numeric_values(metrics, "intent_margin_loss")
        weighted_intent_margin_losses = _numeric_values(metrics, "weighted_intent_margin_loss")
        train_intent_top1_margins = _numeric_values(metrics, "mean_train_intent_top1_margin")
        router_prior_coefs = _numeric_values(metrics, "responsibility_router_prior_coef")
        router_prior_losses = _numeric_values(metrics, "responsibility_router_prior_loss")
        weighted_router_prior_losses = _numeric_values(metrics, "weighted_responsibility_router_prior_loss")
        intent_top1_margins = _numeric_values(metrics, "mean_intent_top1_margin")
        eval_intent_top1_margins = _numeric_values(metrics, "mean_eval_intent_top1_margin")
        intent_prob_entropies = _numeric_values(metrics, "mean_intent_prob_entropy")
        intent_tiebreak_rates = _numeric_values(metrics, "intent_tiebreak_rate")
        agent_intent_collapse_counts = _numeric_values(metrics, "agent_intent_collapse_count")
        preference_penalty_means = _numeric_values(metrics, "preference_penalty_mean")
        preference_penalty_active_rates = _numeric_values(metrics, "preference_penalty_active_rate")
        intent_entropies = [
            float(row["intent_entropy"])
            for row in metrics
            if row.get("intent_entropy") not in (None, "")
        ]
        restore_rates = [
            float(row["restore_action_rate"])
            for row in metrics
            if row.get("restore_action_rate") not in (None, "")
        ]
        traffic_rates = [
            float(row["traffic_control_action_rate"])
            for row in metrics
            if row.get("traffic_control_action_rate") not in (None, "")
        ]
        checkpoint_flags = [
            _as_bool(row.get("checkpoint_exists"))
            for row in metrics
            if row.get("checkpoint_exists") not in (None, "")
        ]
        eval_scenario = config.get("eval_scenario", "train_or_baseline")
        run_type = config.get("run_type", _infer_run_type(config, run_dir))
        rows.append(
            {
                "run_id": run_dir.name,
                "run_type": run_type,
                "algorithm": config.get("algorithm", config.get("method", "")),
                "method": config.get("method", config.get("algorithm", "")),
                "seed": config.get("seed", ""),
                "train_seed": config.get("train_seed", config.get("seed", "")),
                "eval_seed": config.get("eval_seed", ""),
                "eval_seed_group": config.get("eval_seed_group", "all"),
                "tag": config.get("tag", ""),
                "eval_scenario": eval_scenario,
                "scenario_semantics": SCENARIO_SEMANTICS.get(eval_scenario, ""),
                "ablation": config.get("ablation", "main"),
                "preference_mode": config.get("preference_mode", "none"),
                "head_mode": config.get("head_mode", "shared"),
                "mediator_mode": config.get("mediator_mode", "none"),
                "graph_mode": config.get("graph_mode", "dynamic"),
                "graph_encoder": config.get("graph_encoder", "simple"),
                "responsibility_router_mode": config.get("responsibility_router_mode", "none"),
                "responsibility_router_alpha": config.get("responsibility_router_alpha", 0.0),
                "relation_action_penalty_coef": config.get("relation_action_penalty_coef", 0.0),
                "status": status.get("status", "unknown"),
                "episodes": len(metrics),
                "mean_total_return": mean(total_returns) if total_returns else "",
                "std_total_return": pstdev(total_returns) if len(total_returns) > 1 else 0.0 if total_returns else "",
                "mean_sum_agent_return": mean(sum_agent_returns) if sum_agent_returns else "",
                "mean_agent_return": mean(mean_agent_returns) if mean_agent_returns else "",
                "mean_step_mean_reward_score": mean(step_mean_reward_scores) if step_mean_reward_scores else "",
                "std_step_mean_reward_score": (
                    pstdev(step_mean_reward_scores)
                    if len(step_mean_reward_scores) > 1
                    else 0.0 if step_mean_reward_scores else ""
                ),
                "mean_invalid_action_rate": mean(invalid_rates) if invalid_rates else "",
                "mean_mediator_intervention_rate": mean(intervention_rates) if intervention_rates else "",
                "mean_mission_preference_violation_rate": mean(mission_violation_rates) if mission_violation_rates else "",
                "mean_authority_violation_rate": mean(authority_violation_rates) if authority_violation_rates else "",
                "mean_mission_critical_block_rate": (
                    mean(mission_critical_block_rates) if mission_critical_block_rates else ""
                ),
                "mean_traffic_conflict_rate": mean(traffic_conflict_rates) if traffic_conflict_rates else "",
                "mean_mediator_changed_traffic_rate": (
                    mean(mediator_changed_traffic_rates) if mediator_changed_traffic_rates else ""
                ),
                "mean_preference_block_violation_rate": (
                    mean(preference_block_violation_rates) if preference_block_violation_rates else ""
                ),
                "mean_blocked_by_preference_guard_rate": mean(blocked_guard_rates) if blocked_guard_rates else "",
                "mean_restore_after_block_guard_rate": (
                    mean(restore_after_guard_rates) if restore_after_guard_rates else ""
                ),
                "mean_allow_after_block_guard_rate": mean(allow_after_guard_rates) if allow_after_guard_rates else "",
                "mean_soft_penalty_candidate_rate": (
                    mean(soft_penalty_candidate_rates) if soft_penalty_candidate_rates else ""
                ),
                "mean_soft_penalty_selected_rate": (
                    mean(soft_penalty_selected_rates) if soft_penalty_selected_rates else ""
                ),
                "mean_topk_mediator_replacement_rate": mean(topk_replacement_rates) if topk_replacement_rates else "",
                "mean_topk_selected_rank_mean": mean(topk_selected_rank_means) if topk_selected_rank_means else "",
                "mean_topk_critical_block_avoided_rate": (
                    mean(topk_critical_block_avoided_rates) if topk_critical_block_avoided_rates else ""
                ),
                "mean_topk_fallback_sleep_rate": mean(topk_fallback_sleep_rates) if topk_fallback_sleep_rates else "",
                "mean_topk_action_deviation_cost": (
                    mean(topk_action_deviation_costs) if topk_action_deviation_costs else ""
                ),
                "mean_pref_loss_coef": mean(pref_loss_coefs) if pref_loss_coefs else "",
                "mean_pref_loss_value": mean(pref_loss_values) if pref_loss_values else "",
                "mean_weighted_loss_pref": mean(weighted_pref_losses) if weighted_pref_losses else "",
                "mean_intent_entropy_coef": mean(intent_entropy_coefs) if intent_entropy_coefs else "",
                "mean_train_intent_entropy": mean(train_intent_entropies) if train_intent_entropies else "",
                "mean_weighted_intent_entropy_bonus": (
                    mean(weighted_intent_entropy_bonuses) if weighted_intent_entropy_bonuses else ""
                ),
                "mean_intent_balance_coef": mean(intent_balance_coefs) if intent_balance_coefs else "",
                "mean_intent_balance_temperature": (
                    mean(intent_balance_temperatures) if intent_balance_temperatures else ""
                ),
                "mean_intent_balance_loss": mean(intent_balance_losses) if intent_balance_losses else "",
                "mean_weighted_intent_balance_loss": (
                    mean(weighted_intent_balance_losses) if weighted_intent_balance_losses else ""
                ),
                "mean_intent_margin_coef": mean(intent_margin_coefs) if intent_margin_coefs else "",
                "mean_intent_margin_target": mean(intent_margin_targets) if intent_margin_targets else "",
                "mean_intent_margin_loss": mean(intent_margin_losses) if intent_margin_losses else "",
                "mean_weighted_intent_margin_loss": (
                    mean(weighted_intent_margin_losses) if weighted_intent_margin_losses else ""
                ),
                "mean_train_intent_top1_margin": (
                    mean(train_intent_top1_margins) if train_intent_top1_margins else ""
                ),
                "mean_responsibility_router_prior_coef": mean(router_prior_coefs) if router_prior_coefs else "",
                "mean_responsibility_router_prior_loss": mean(router_prior_losses) if router_prior_losses else "",
                "mean_weighted_responsibility_router_prior_loss": (
                    mean(weighted_router_prior_losses) if weighted_router_prior_losses else ""
                ),
                "mean_intent_top1_margin": mean(intent_top1_margins) if intent_top1_margins else "",
                "mean_eval_intent_top1_margin": mean(eval_intent_top1_margins) if eval_intent_top1_margins else "",
                "mean_intent_prob_entropy": mean(intent_prob_entropies) if intent_prob_entropies else "",
                "mean_intent_tiebreak_rate": mean(intent_tiebreak_rates) if intent_tiebreak_rates else "",
                "mean_agent_intent_collapse_count": (
                    mean(agent_intent_collapse_counts) if agent_intent_collapse_counts else ""
                ),
                "mean_preference_penalty_mean": mean(preference_penalty_means) if preference_penalty_means else "",
                "mean_preference_penalty_active_rate": (
                    mean(preference_penalty_active_rates) if preference_penalty_active_rates else ""
                ),
                "mean_intent_entropy": mean(intent_entropies) if intent_entropies else "",
                "mean_restore_action_rate": mean(restore_rates) if restore_rates else "",
                "mean_traffic_control_action_rate": mean(traffic_rates) if traffic_rates else "",
                "checkpoint_exists": _checkpoint_exists(config, run_dir),
                "checkpoint_load_success_rate": mean(checkpoint_flags) if checkpoint_flags else _checkpoint_success_fallback(config, run_dir),
                "action_type_distribution": _json_dumps(_aggregate_distribution(metrics, "action_type_distribution")),
                "intent_distribution": _json_dumps(_aggregate_distribution(metrics, "intent_distribution")),
                "conflict_type_distribution": _json_dumps(_aggregate_distribution(metrics, "conflict_type_distribution")),
                "guard_blocked_action_distribution": _json_dumps(
                    _aggregate_distribution(metrics, "guard_blocked_action_distribution")
                ),
                "soft_penalized_action_distribution": _json_dumps(
                    _aggregate_distribution(metrics, "soft_penalized_action_distribution")
                ),
                "raw_top_action_distribution": _json_dumps(
                    _aggregate_distribution(metrics, "raw_top_action_distribution")
                ),
                "per_agent_intent_distribution": _json_dumps(
                    _aggregate_nested_distribution(metrics, "per_agent_intent_distribution")
                ),
                "per_agent_intent_entropy": _json_dumps(
                    _aggregate_nested_mean(metrics, "per_agent_intent_entropy")
                ),
                "per_agent_intent_top1_share": _json_dumps(
                    _aggregate_nested_mean(metrics, "per_agent_intent_top1_share")
                ),
            }
        )
    return rows


def split_rows_by_type(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    return {
        "train": [row for row in rows if row.get("run_type") == "train"],
        "evaluation": [row for row in rows if row.get("run_type") == "evaluation"],
        "baseline": [row for row in rows if row.get("run_type") == "baseline"],
    }


def comparable_result_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [row for row in rows if row.get("run_type") in {"evaluation", "baseline"}]


def write_csv(path: Path | str, rows: list[dict[str, Any]], fieldnames: list[str] | None = None) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    names = fieldnames or SUMMARY_FIELDS
    with output.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=names, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def compute_generalization_gaps(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_group: dict[tuple[str, str, str, str], dict[str, Any]] = defaultdict(dict)
    for row in rows:
        if row.get("run_type") != "evaluation":
            continue
        if row["mean_total_return"] == "":
            continue
        key = (
            str(row["algorithm"]),
            str(row["train_seed"]),
            str(row.get("eval_seed_group", "all")),
            str(row["ablation"]),
        )
        by_group[key][str(row["eval_scenario"])] = row
    gaps: list[dict[str, Any]] = []
    for (algorithm, train_seed, eval_seed_group, ablation), scenarios in by_group.items():
        default = scenarios.get("default_eval")
        if default is None:
            continue
        default_return = float(default["mean_total_return"])
        for scenario, row in scenarios.items():
            if scenario == "default_eval":
                continue
            scenario_return = float(row["mean_total_return"])
            gap = default_return - scenario_return
            gaps.append(
                {
                    "algorithm": algorithm,
                    "train_seed": train_seed,
                    "eval_seed_group": eval_seed_group,
                    "ablation": ablation,
                    "scenario": scenario,
                    "default_mean_return": default_return,
                    "scenario_mean_return": scenario_return,
                    "generalization_gap": gap,
                    "relative_gap": gap / max(abs(default_return), 1.0),
                }
            )
    return gaps


def compute_result_statistics(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    by_group: dict[tuple[str, str, str, str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if row.get("run_type") not in {"evaluation", "baseline"}:
            continue
        if _as_float(row.get("mean_total_return")) is None:
            continue
        key = (
            str(row.get("algorithm", "")),
            str(row.get("ablation", "")),
            str(row.get("eval_scenario", "")),
            str(row.get("graph_mode", "")),
            str(row.get("graph_encoder", "")),
            str(row.get("head_mode", "")),
            str(row.get("preference_mode", "")),
        )
        by_group[key].append(row)

    stats: list[dict[str, Any]] = []
    for key, items in sorted(by_group.items()):
        returns = [value for row in items if (value := _as_float(row.get("mean_total_return"))) is not None]
        if not returns:
            continue
        std_return = stdev(returns) if len(returns) > 1 else 0.0
        ci_margin = 1.96 * std_return / sqrt(len(returns)) if len(returns) > 1 else 0.0
        mean_return = mean(returns)
        algorithm, ablation, scenario, graph_mode, graph_encoder, head_mode, preference_mode = key
        stats.append(
            {
                "algorithm": algorithm,
                "ablation": ablation,
                "eval_scenario": scenario,
                "graph_mode": graph_mode,
                "graph_encoder": graph_encoder,
                "head_mode": head_mode,
                "preference_mode": preference_mode,
                "n": len(returns),
                "mean_return": mean_return,
                "std_return": std_return,
                "ci95_low": mean_return - ci_margin,
                "ci95_high": mean_return + ci_margin,
                "mean_invalid_action_rate": _mean_field(items, "mean_invalid_action_rate"),
                "mean_mission_critical_block_rate": _mean_field(items, "mean_mission_critical_block_rate"),
                "mean_mediator_intervention_rate": _mean_field(items, "mean_mediator_intervention_rate"),
                "mean_intent_entropy": _mean_field(items, "mean_intent_entropy"),
                "mean_intent_tiebreak_rate": _mean_field(items, "mean_intent_tiebreak_rate"),
                "mean_topk_mediator_replacement_rate": _mean_field(items, "mean_topk_mediator_replacement_rate"),
                "checkpoint_load_success_rate": _mean_field(items, "checkpoint_load_success_rate"),
            }
        )
    return stats


def compute_failure_cases(
    rows: list[dict[str, Any]],
    intent_entropy_floor: float = 1.2,
    tiebreak_rate_ceiling: float = 0.35,
    safety_tolerance: float = 0.0,
) -> list[dict[str, Any]]:
    failures: list[dict[str, Any]] = []
    for row in rows:
        if row.get("run_type") not in {"evaluation", "baseline"}:
            continue
        failure_types: list[str] = []
        invalid_rate = _as_float(row.get("mean_invalid_action_rate"))
        critical_rate = _as_float(row.get("mean_mission_critical_block_rate"))
        mediator_rate = _as_float(row.get("mean_mediator_intervention_rate"))
        intent_entropy = _as_float(row.get("mean_intent_entropy"))
        tiebreak_rate = _as_float(row.get("mean_intent_tiebreak_rate"))
        checkpoint_rate = _as_float(row.get("checkpoint_load_success_rate"))

        if invalid_rate is not None and invalid_rate > safety_tolerance:
            failure_types.append("invalid_action")
        if critical_rate is not None and critical_rate > safety_tolerance:
            failure_types.append("mission_critical_block")
        if mediator_rate is not None and mediator_rate > safety_tolerance:
            failure_types.append("mediator_intervention")
        if row.get("algorithm") in {"hmarl", "graph_hmarl"} and intent_entropy is not None and intent_entropy < intent_entropy_floor:
            failure_types.append("intent_collapse")
        if tiebreak_rate is not None and tiebreak_rate > tiebreak_rate_ceiling:
            failure_types.append("tiebreak_overuse")
        if row.get("run_type") == "evaluation" and checkpoint_rate is not None and checkpoint_rate < 1.0:
            failure_types.append("checkpoint_load_failure")

        if not failure_types:
            continue
        failures.append(
            {
                "run_id": row.get("run_id", ""),
                "algorithm": row.get("algorithm", ""),
                "ablation": row.get("ablation", ""),
                "train_seed": row.get("train_seed", ""),
                "eval_seed_group": row.get("eval_seed_group", ""),
                "eval_scenario": row.get("eval_scenario", ""),
                "graph_mode": row.get("graph_mode", ""),
                "graph_encoder": row.get("graph_encoder", ""),
                "failure_types": ";".join(failure_types),
                "mean_total_return": row.get("mean_total_return", ""),
                "mean_invalid_action_rate": row.get("mean_invalid_action_rate", ""),
                "mean_mission_critical_block_rate": row.get("mean_mission_critical_block_rate", ""),
                "mean_mediator_intervention_rate": row.get("mean_mediator_intervention_rate", ""),
                "mean_intent_entropy": row.get("mean_intent_entropy", ""),
                "mean_intent_tiebreak_rate": row.get("mean_intent_tiebreak_rate", ""),
                "checkpoint_load_success_rate": row.get("checkpoint_load_success_rate", ""),
            }
        )
    return failures


def write_markdown_summary(path: Path | str, rows: list[dict[str, Any]], gaps: list[dict[str, Any]]) -> None:
    output = Path(path)
    output.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# M7 论文预实验聚合摘要",
        "",
        "> 该文件汇总 M7 预实验结果，不作为最终论文结论。",
        "",
        "## 运行结果",
        "",
        "| Run ID | 类型 | 方法 | Train Seed | Eval Group | 场景 | Return | Invalid Rate | Intervention | Critical Block | TopK Replace | TopK Fallback | Pref Loss | Intent Entropy | Restore Rate |",
        "| --- | --- | --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        lines.append(
            f"| `{row['run_id']}` | {row['run_type']} | {row['algorithm']} | {row['train_seed']} | "
            f"{row['eval_seed_group']} | {row['eval_scenario']} | "
            f"{_fmt(row['mean_total_return'])} | {_fmt(row['mean_invalid_action_rate'])} | "
            f"{_fmt(row.get('mean_mediator_intervention_rate', ''))} | "
            f"{_fmt(row.get('mean_mission_critical_block_rate', ''))} | "
            f"{_fmt(row.get('mean_topk_mediator_replacement_rate', ''))} | "
            f"{_fmt(row.get('mean_topk_fallback_sleep_rate', ''))} | "
            f"{_fmt(row.get('mean_pref_loss_value', ''))} | "
            f"{_fmt(row['mean_intent_entropy'])} | {_fmt(row['mean_restore_action_rate'])} |"
        )
    lines.extend(
        [
            "",
            "## 泛化 Gap",
            "",
            "| 方法 | Train Seed | Eval Group | 消融 | 场景 | Default Return | Scenario Return | Gap | Relative Gap |",
            "| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in gaps:
        lines.append(
            f"| {row['algorithm']} | {row['train_seed']} | {row['eval_seed_group']} | {row['ablation']} | {row['scenario']} | "
            f"{_fmt(row['default_mean_return'])} | {_fmt(row['scenario_mean_return'])} | "
            f"{_fmt(row['generalization_gap'])} | {_fmt(row['relative_gap'])} |"
        )
    output.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _read_metrics(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _infer_run_type(config: dict[str, Any], run_dir: Path) -> str:
    if (run_dir / "checkpoint.pt").exists() or config.get("algorithm") in {"ippo", "mappo", "hmarl", "graph_hmarl"}:
        return "train" if config.get("eval_scenario") == "train" else "evaluation"
    return "baseline"


def _checkpoint_exists(config: dict[str, Any], run_dir: Path) -> bool:
    run_type = config.get("run_type", _infer_run_type(config, run_dir))
    if run_type == "evaluation" and config.get("checkpoint"):
        return Path(config["checkpoint"]).exists()
    if run_type == "train":
        return (run_dir / "checkpoint.pt").exists()
    return False


def _checkpoint_success_fallback(config: dict[str, Any], run_dir: Path) -> str | float:
    run_type = config.get("run_type", _infer_run_type(config, run_dir))
    if run_type in {"train", "evaluation"}:
        return 1.0 if _checkpoint_exists(config, run_dir) else 0.0
    return ""


def _aggregate_distribution(metrics: list[dict[str, str]], field: str) -> dict[str, float]:
    counts: Counter[str] = Counter()
    for row in metrics:
        parsed = _parse_json_object(row.get(field, ""))
        for key, value in parsed.items():
            try:
                counts[str(key)] += float(value)
            except (TypeError, ValueError):
                continue
    return dict(sorted(counts.items()))


def _aggregate_nested_distribution(metrics: list[dict[str, str]], field: str) -> dict[str, dict[str, float]]:
    nested: dict[str, Counter[str]] = defaultdict(Counter)
    for row in metrics:
        parsed = _parse_json_object(row.get(field, ""))
        for outer_key, inner in parsed.items():
            if not isinstance(inner, dict):
                continue
            for key, value in inner.items():
                try:
                    nested[str(outer_key)][str(key)] += float(value)
                except (TypeError, ValueError):
                    continue
    return {key: dict(sorted(value.items())) for key, value in sorted(nested.items())}


def _aggregate_nested_mean(metrics: list[dict[str, str]], field: str) -> dict[str, float]:
    values: dict[str, list[float]] = defaultdict(list)
    for row in metrics:
        parsed = _parse_json_object(row.get(field, ""))
        for key, value in parsed.items():
            try:
                values[str(key)].append(float(value))
            except (TypeError, ValueError):
                continue
    return {
        key: mean(item_values)
        for key, item_values in sorted(values.items())
        if item_values
    }


def _numeric_values(rows: list[dict[str, str]], *field_names: str) -> list[float]:
    values: list[float] = []
    for row in rows:
        for field_name in field_names:
            value = row.get(field_name)
            if value in (None, ""):
                continue
            try:
                values.append(float(value))
            except (TypeError, ValueError):
                continue
            break
    return values


def _mean_field(rows: list[dict[str, Any]], field_name: str) -> float | str:
    values = [value for row in rows if (value := _as_float(row.get(field_name))) is not None]
    return mean(values) if values else ""


def _as_float(value: Any) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def _parse_json_object(value: str | None) -> dict[str, Any]:
    if not value:
        return {}
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _json_dumps(value: dict[str, Any]) -> str:
    return json.dumps(value, ensure_ascii=False, sort_keys=True)


def _as_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def _fmt(value: Any) -> str:
    if value == "" or value is None:
        return ""
    try:
        return f"{float(value):.4f}"
    except (TypeError, ValueError):
        return str(value)
