from __future__ import annotations

import argparse
import csv
import hashlib
from collections import Counter, defaultdict
from pathlib import Path
import re
import sys
from statistics import mean

import numpy as np
import torch

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.analyze_target_ranker_training_targets import (  # noqa: E402
    SIGNATURES as TARGET_RANKER_SIGNATURES,
    TARGET_MODES as TARGET_RANKER_TARGET_MODES,
    _first_value as _target_ranker_first_value,
    _group_by_slot as _target_ranker_group_by_slot,
    _learn_signatures as _target_ranker_learn_signatures,
    new_target_history_state,
    target_history_features,
    update_target_history_state,
)
from cage4_eahmarl.agents.rule_baseline import RuleBaseline
from cage4_eahmarl.agents.scenario4_rhythm_baseline import Scenario4RhythmBaseline, Scenario4RhythmConfig
from cage4_eahmarl.envs.action_catalog import ActionCatalog
from cage4_eahmarl.envs.cage4_factory import Cage4EnvConfig, blue_agents, empty_messages, make_cage4_env
from cage4_eahmarl.envs.entity_interface import build_entity_observation
from cage4_eahmarl.envs.graph_builder import HETERO_GRAPH_MODES, build_subnet_graph
from cage4_eahmarl.envs.preferences import (
    combine_action_penalties,
    preference_action_mask_result,
    preference_vector,
)
from cage4_eahmarl.envs.topology_action_mask import apply_scenario4_topology_mask_to_intent
from cage4_eahmarl.experiments.perturbations import (
    apply_observation_perturbation,
    scenario_to_perturbation,
    scenario_to_preference_mode,
)
from cage4_eahmarl.mediators.base import ActionCandidate
from cage4_eahmarl.mediators.rule_mediator import RuleMediator
from cage4_eahmarl.mediators.scenario4_rule_mediator import Scenario4RuleMediator
from cage4_eahmarl.mediators.scoring_mediator import ScoringMediator
from cage4_eahmarl.models.flat_policy import FlatActorCritic
from cage4_eahmarl.models.hierarchical_policy import GraphHierarchicalActorCritic, HierarchicalActorCritic, INTENTS
from cage4_eahmarl.training.logger import RunLogger
from cage4_eahmarl.training.intent_selection import (
    IntentSelectionDecision,
    candidate_intent_indices,
    select_intent,
)
from cage4_eahmarl.training.relation_intent_gate import apply_relation_intent_gate
from cage4_eahmarl.training.scenario4_role_prior import apply_scenario4_role_prior
from cage4_eahmarl.training.metrics import EpisodeAccumulator, aggregate_episode_summaries, entropy_from_counts
from cage4_eahmarl.training.ppo import masked_logits


def _top_actions(logits: torch.Tensor, mask: list[bool], catalog: ActionCatalog, agent: str, topk: int) -> list[dict]:
    if topk <= 0 or not any(mask):
        return []
    scores = masked_logits(logits, torch.as_tensor(mask, dtype=torch.bool))
    count = min(topk, int(sum(mask)))
    values, indices = torch.topk(scores, k=count)
    records = []
    for value, index in zip(values.tolist(), indices.tolist(), strict=False):
        action = catalog.for_action(agent, int(index))
        records.append(
            {
                "index": int(index),
                "label": action.label,
                "action_type": action.action_type,
                "target_entity": action.target_entity,
                "source_zone": action.source_zone,
                "target_zone": action.target_zone,
                "score": float(value),
            }
        )
    return records


def _candidate_from_records(agent: str, records: list[dict], catalog: ActionCatalog, intent: str | None) -> ActionCandidate:
    return ActionCandidate(
        agent=agent,
        ranked_actions=[catalog.for_action(agent, int(record["index"])) for record in records],
        scores=[float(record["score"]) for record in records],
        intent=intent,
    )


def _intent_diagnostics(
    intent_logits: torch.Tensor,
    selected_intent: str,
    decision: IntentSelectionDecision | None = None,
    mode: str = "argmax",
    margin_threshold: float = 0.0,
) -> dict:
    logits = intent_logits.squeeze(0).detach().cpu().float()
    probs = torch.softmax(logits, dim=-1)
    count = min(2, int(probs.numel()))
    values, indices = torch.topk(logits, k=count)
    top1_idx = int(indices[0].item())
    top2_idx = int(indices[1].item()) if count > 1 else top1_idx
    top1_prob = float(probs[top1_idx].item())
    top2_prob = float(probs[top2_idx].item()) if count > 1 else 0.0
    top1_margin = float((values[0] - values[1]).item()) if count > 1 else 0.0
    entropy = float((-(probs * torch.log(probs.clamp_min(1e-12))).sum()).item())
    record = {
        "intent_logits": [float(value) for value in logits.tolist()],
        "intent_probs": [float(value) for value in probs.tolist()],
        "intent_top1": INTENTS[top1_idx],
        "intent_top2": INTENTS[top2_idx],
        "intent_top1_prob": top1_prob,
        "intent_top2_prob": top2_prob,
        "intent_top1_margin": top1_margin,
        "intent_prob_entropy": entropy,
        "selected_intent": selected_intent,
    }
    if decision is not None:
        record.update(
            {
                "intent_selection_mode": mode,
                "intent_tiebreak_margin_threshold": float(margin_threshold),
                "intent_tiebreak_applied": bool(decision.applied),
                "intent_tiebreak_reason": decision.reason,
                "intent_argmax": decision.argmax_intent,
                "intent_candidate_intents": decision.candidate_intents,
                "intent_selection_score_terms": decision.score_terms,
            }
        )
    return record


def _episode_intent_diagnostics(
    per_agent_intents: dict[str, Counter[str]],
    diagnostic_records: list[dict],
) -> dict:
    per_agent_entropy = {
        agent: entropy_from_counts(counts)
        for agent, counts in sorted(per_agent_intents.items())
    }
    per_agent_top1_share = {}
    collapse_count = 0
    for agent, counts in sorted(per_agent_intents.items()):
        total = sum(counts.values())
        share = max(counts.values()) / total if total else 0.0
        per_agent_top1_share[agent] = share
        if share >= 0.98:
            collapse_count += 1
    margins = [float(record["intent_top1_margin"]) for record in diagnostic_records]
    entropies = [float(record["intent_prob_entropy"]) for record in diagnostic_records]
    tiebreaks = [1.0 for record in diagnostic_records if record.get("intent_tiebreak_applied")]
    mean_margin = mean(margins) if margins else ""
    return {
        "mean_intent_top1_margin": mean_margin,
        "mean_eval_intent_top1_margin": mean_margin,
        "mean_intent_prob_entropy": mean(entropies) if entropies else "",
        "intent_tiebreak_rate": len(tiebreaks) / max(1, len(diagnostic_records)),
        "per_agent_intent_entropy": per_agent_entropy,
        "per_agent_intent_top1_share": per_agent_top1_share,
        "agent_intent_collapse_count": collapse_count,
    }


def _select_with_preference(
    action_logits: torch.Tensor,
    env_mask: list[bool],
    intent_mask: list[bool],
    catalog: ActionCatalog,
    agent: str,
    preference,
    topk: int,
    graph_context=None,
    relation_action_penalty_coef: float = 0.0,
) -> tuple[int, list[bool], list[dict], list[dict], list[dict], list[dict], list[dict]]:
    raw_logits = action_logits.squeeze(0)
    candidate_top = _top_actions(raw_logits, env_mask, catalog, agent, topk)
    raw_top = _top_actions(raw_logits, intent_mask, catalog, agent, topk)
    mask_result = preference_action_mask_result(catalog, agent, intent_mask, preference)
    penalties, penalized = combine_action_penalties(
        catalog,
        agent,
        mask_result.mask,
        preference,
        graph_context=graph_context,
        relation_action_penalty_coef=relation_action_penalty_coef,
    )
    adjusted_logits = raw_logits - torch.as_tensor(penalties, dtype=torch.float32)
    adjusted_top = _top_actions(adjusted_logits, mask_result.mask, catalog, agent, topk)
    action = int(torch.argmax(masked_logits(adjusted_logits, torch.as_tensor(mask_result.mask, dtype=torch.bool))).item())
    return action, mask_result.mask, mask_result.blocked_actions, penalized, raw_top, adjusted_top, candidate_top


def _maybe_apply_scenario4_topology_mask(
    catalog: ActionCatalog,
    agent: str,
    mask: list[bool],
    args,
) -> tuple[list[bool], dict[str, object] | list[dict[str, object]]]:
    mode = getattr(args, "scenario4_topology_mask_mode", "off")
    if mode == "off":
        return list(mask), []
    result = apply_scenario4_topology_mask_to_intent(
        catalog,
        agent,
        mask,
        mode=mode,
        allow_cross_group_host_actions=getattr(args, "scenario4_allow_cross_group_host_actions", False),
        allow_block_mission_critical=getattr(args, "scenario4_allow_block_mission_critical", False),
    )
    if getattr(args, "scenario4_log_topology_mask_records", False):
        return result.mask, result.to_records()
    return result.mask, result.to_summary()


def _make_scenario4_hybrid_proposer(args):
    proposal = getattr(args, "scenario4_hybrid_proposal", "off")
    if proposal == "off":
        return None
    if proposal == "rule":
        return RuleBaseline()
    if proposal == "rhythm":
        return Scenario4RhythmBaseline(
            Scenario4RhythmConfig(
                remove_after_alert_steps=getattr(args, "scenario4_hybrid_rhythm_remove_after_alert_steps", 1),
                restore_after_remove_steps=getattr(args, "scenario4_hybrid_rhythm_restore_after_remove_steps", 1),
                analyse_cooldown_steps=getattr(args, "scenario4_hybrid_rhythm_analyse_cooldown_steps", 3),
                restore_cooldown_steps=getattr(args, "scenario4_hybrid_rhythm_restore_cooldown_steps", 10),
                maintenance_restore_interval=getattr(args, "scenario4_hybrid_rhythm_maintenance_restore_interval", 0),
                prefer_remove_over_analyse=not getattr(args, "scenario4_hybrid_rhythm_analyse_before_remove", False),
            )
        )
    raise ValueError(f"unknown scenario4 hybrid proposal: {proposal}")


def _parse_csv_set(value: str | None, default: set[str]) -> set[str]:
    if value is None or not str(value).strip():
        return set(default)
    return {item.strip() for item in str(value).split(",") if item.strip()}


def _maybe_apply_scenario4_hybrid_proposal(
    proposer,
    *,
    agent: str,
    obs,
    env,
    catalog: ActionCatalog,
    action_mask: list[bool],
    selected_action_index: int,
    preference_mode: str,
    args,
) -> tuple[int, dict[str, object]]:
    if proposer is None:
        return int(selected_action_index), {"enabled": False}
    selected = catalog.for_action(agent, int(selected_action_index))
    if isinstance(proposer, Scenario4RhythmBaseline):
        proposal_index = proposer.act(
            agent,
            obs,
            env,
            catalog,
            action_mask,
            preference_mode=preference_mode,
        )
    else:
        proposal_index = proposer.act(agent, obs, env, catalog, action_mask)
    proposal = catalog.for_action(agent, int(proposal_index))
    allowed_proposal_types = _parse_csv_set(
        getattr(args, "scenario4_hybrid_action_types", "Remove,Restore"),
        {"Remove", "Restore"},
    )
    idle_policy_types = _parse_csv_set(
        getattr(args, "scenario4_hybrid_policy_idle_types", "Sleep,Monitor,Analyse"),
        {"Sleep", "Monitor", "Analyse"},
    )
    mode = getattr(args, "scenario4_hybrid_override_mode", "restore_remove_when_policy_idle")
    proposal_allowed = proposal.action_type in allowed_proposal_types
    if mode == "restore_remove_always":
        should_override = proposal_allowed and selected.index != proposal.index
    elif mode in {"restore_remove_when_policy_idle", "restore_remove_when_selected_type"}:
        should_override = proposal_allowed and selected.action_type in idle_policy_types and selected.index != proposal.index
    else:
        should_override = False
    final_index = int(proposal.index if should_override else selected.index)
    return final_index, {
        "enabled": True,
        "proposal": getattr(args, "scenario4_hybrid_proposal", "off"),
        "override_mode": mode,
        "override_applied": bool(should_override),
        "selected_action_index": int(selected.index),
        "selected_action_type": selected.action_type,
        "selected_action_label": selected.label,
        "proposal_action_index": int(proposal.index),
        "proposal_action_type": proposal.action_type,
        "proposal_action_label": proposal.label,
        "final_action_index": final_index,
        "allowed_proposal_types": sorted(allowed_proposal_types),
        "idle_policy_types": sorted(idle_policy_types),
    }


def _load_target_ranker_selector(
    path: Path | None,
    *,
    target_mode: str,
    signature_name: str,
    split_field: str,
) -> dict:
    if path is None:
        return {}
    rows: list[dict] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = [dict(row) for row in csv.DictReader(handle)]
    fields = TARGET_RANKER_SIGNATURES[signature_name]
    slots = _target_ranker_group_by_slot(rows)
    split_values = sorted({_target_ranker_first_value(slot_rows, split_field) for slot_rows in slots.values()})
    all_signature_sets = _target_ranker_signature_sets(slots, target_mode, fields)
    split_signature_sets = {}
    for split_value in split_values:
        train_slots = {
            slot_id: slot_rows
            for slot_id, slot_rows in slots.items()
            if _target_ranker_first_value(slot_rows, split_field) != split_value
        }
        split_signature_sets[split_value] = _target_ranker_signature_sets(train_slots, target_mode, fields)
    return {
        "path": str(path),
        "target_mode": target_mode,
        "signature_name": signature_name,
        "fields": fields,
        "split_field": split_field,
        "rows": rows,
        "slots": slots,
        "split_values": set(split_values),
        "all_signature_sets": all_signature_sets,
        "split_signature_sets": split_signature_sets,
    }


def _target_ranker_signature_sets(slots: dict[str, list[dict]], target_mode: str, fields: tuple[str, ...]) -> dict:
    positive = _target_ranker_learn_signatures(slots, target_mode, fields, desired_state="positive")
    unsafe = _target_ranker_learn_signatures(slots, target_mode, fields, desired_state="unsafe")
    return {
        "positive": positive,
        "unsafe": unsafe,
        "usable_positive": positive - unsafe,
    }


def _parse_action_type_filter(value: str | None) -> set[str] | None:
    if value is None:
        return set()
    if str(value).strip().lower() == "all":
        return None
    return {part.strip() for part in str(value).split(",") if part.strip()}


def _target_ranker_decision(
    selector: dict,
    *,
    episode: int,
    step: int,
    agent: str,
    baseline_action,
    adjusted_top: list[dict],
    allowed_action_types: set[str] | None,
    history_state: dict | None = None,
) -> dict:
    base = _target_ranker_default_decision(selector, episode=episode, step=step)
    if not selector:
        return base
    if allowed_action_types is not None and baseline_action.action_type not in allowed_action_types:
        base["target_ranker_reason"] = "action_type_filtered"
        base["target_ranker_baseline_action_type"] = baseline_action.action_type
        return base
    if not baseline_action.target_entity:
        base["target_ranker_reason"] = "baseline_has_no_target"
        base["target_ranker_baseline_action_type"] = baseline_action.action_type
        return base

    split_value = _target_ranker_current_split_value(selector["split_field"], episode=episode, step=step, agent=agent)
    if split_value in selector["split_values"]:
        signature_sets = selector["split_signature_sets"][split_value]
        split_policy = "leave_one_split"
    else:
        signature_sets = selector["all_signature_sets"]
        split_policy = "all_rows"
    base.update(
        {
            "target_ranker_split_value": split_value,
            "target_ranker_split_policy": split_policy,
            "target_ranker_positive_signatures": len(signature_sets["positive"]),
            "target_ranker_unsafe_signatures": len(signature_sets["unsafe"]),
            "target_ranker_usable_positive_signatures": len(signature_sets["usable_positive"]),
            "target_ranker_baseline_action_index": baseline_action.index,
            "target_ranker_baseline_action_type": baseline_action.action_type,
            "target_ranker_baseline_target": baseline_action.target_entity or "",
            "target_ranker_baseline_action_label": baseline_action.label,
        }
    )

    baseline_score = _score_for_action_index(adjusted_top, baseline_action.index)
    unsafe_skips = 0
    for rank, record in enumerate(adjusted_top, start=1):
        action_type = str(record.get("action_type") or "")
        target = str(record.get("target_entity") or "")
        if allowed_action_types is not None and action_type not in allowed_action_types:
            continue
        if action_type != baseline_action.action_type or not target:
            continue
        if int(record.get("index", -1)) == int(baseline_action.index) or target == baseline_action.target_entity:
            continue
        row = _target_ranker_candidate_row(
            agent=agent,
            step=step,
            baseline_action=baseline_action,
            candidate=record,
            candidate_rank=rank,
            baseline_score=baseline_score,
            history_state=history_state,
        )
        signature_key = "|".join(str(row.get(field, "")) for field in selector["fields"])
        if signature_key in signature_sets["unsafe"]:
            unsafe_skips += 1
            continue
        if signature_key in signature_sets["usable_positive"]:
            base.update(
                {
                    "target_ranker_selected": True,
                    "target_ranker_reason": "signature_match",
                    "target_ranker_unsafe_skips": unsafe_skips,
                    "target_ranker_signature_key": signature_key,
                    "target_ranker_signature_fields": list(selector["fields"]),
                    "target_ranker_candidate_action_index": int(record.get("index", -1)),
                    "target_ranker_candidate_action_type": action_type,
                    "target_ranker_candidate_target": target,
                    "target_ranker_candidate_action_label": str(record.get("label") or ""),
                    "target_ranker_candidate_rank": rank,
                    "target_ranker_candidate_rank_bucket": row["candidate_rank_bucket"],
                    "target_ranker_score_delta_bucket": row["score_delta_bucket"],
                    "target_ranker_candidate_score": record.get("score", ""),
                    "target_ranker_baseline_score": baseline_score,
                }
            )
            return base

    base["target_ranker_reason"] = "no_matching_signature"
    base["target_ranker_unsafe_skips"] = unsafe_skips
    return base


def _target_ranker_default_decision(selector: dict, *, episode: int, step: int) -> dict:
    return {
        "target_ranker_enabled": bool(selector),
        "target_ranker_selected": False,
        "target_ranker_reason": "disabled" if not selector else "not_evaluated",
        "target_ranker_target_mode": selector.get("target_mode", "") if selector else "",
        "target_ranker_signature": selector.get("signature_name", "") if selector else "",
        "target_ranker_split_field": selector.get("split_field", "") if selector else "",
        "target_ranker_split_value": "",
        "target_ranker_split_policy": "",
        "target_ranker_episode": int(episode),
        "target_ranker_step": int(step),
        "target_ranker_positive_signatures": 0,
        "target_ranker_unsafe_signatures": 0,
        "target_ranker_usable_positive_signatures": 0,
        "target_ranker_unsafe_skips": 0,
        "target_ranker_signature_key": "",
        "target_ranker_signature_fields": [],
        "target_ranker_baseline_action_index": "",
        "target_ranker_baseline_action_type": "",
        "target_ranker_baseline_target": "",
        "target_ranker_baseline_action_label": "",
        "target_ranker_candidate_action_index": "",
        "target_ranker_candidate_action_type": "",
        "target_ranker_candidate_target": "",
        "target_ranker_candidate_action_label": "",
        "target_ranker_candidate_rank": "",
        "target_ranker_candidate_rank_bucket": "",
        "target_ranker_score_delta_bucket": "",
        "target_ranker_candidate_score": "",
        "target_ranker_baseline_score": "",
    }


def _parse_string_filter(value: str | None) -> set[str] | None:
    if value is None:
        return set()
    if str(value).strip().lower() == "all":
        return None
    return {part.strip() for part in str(value).split(",") if part.strip()}


def _optional_float(value: object) -> float | None:
    if value in (None, ""):
        return None
    return float(value)


def _make_factorized_selector(args) -> dict:
    mode = getattr(args, "factorized_selector_mode", "off")
    if mode == "off":
        return {}
    return {
        "mode": mode,
        "source": getattr(args, "factorized_selector_source", "candidate_top"),
        "allowed_action_types": _parse_action_type_filter(
            getattr(args, "factorized_selector_allowed_action_types", "Remove,Restore")
        ),
        "trigger_action_types": _parse_action_type_filter(
            getattr(
                args,
                "factorized_selector_trigger_action_types",
                "Sleep,Monitor,Analyse,AllowTrafficZone,DeployDecoy",
            )
        ),
        "max_candidate_rank": int(getattr(args, "factorized_selector_max_candidate_rank", 0) or 0),
        "min_score_delta": _optional_float(getattr(args, "factorized_selector_min_score_delta", None)),
        "allowed_target_roles": _parse_string_filter(
            getattr(args, "factorized_selector_allowed_target_roles", "all")
        ),
        "allowed_transitions": _parse_string_filter(
            getattr(args, "factorized_selector_allowed_transitions", "all")
        ),
        "restore_cooldown_steps": int(getattr(args, "factorized_selector_restore_cooldown_steps", 0) or 0),
        "remove_cooldown_steps": int(getattr(args, "factorized_selector_remove_cooldown_steps", 0) or 0),
        "target_cooldown_steps": int(getattr(args, "factorized_selector_target_cooldown_steps", 0) or 0),
        "restore_after_remove_window": int(
            getattr(args, "factorized_selector_restore_after_remove_window", 0) or 0
        ),
        "max_selections_per_step": int(getattr(args, "factorized_selector_max_selections_per_step", 0) or 0),
    }


def _new_factorized_selector_state() -> dict:
    return {
        "last_remove_by_target": {},
        "last_restore_by_target": {},
        "last_rr_by_agent": {},
        "step_selection_counts": defaultdict(int),
    }


def _factorized_selector_age(state: dict | None, field: str, key: tuple, step: int) -> int | str:
    if not state:
        return ""
    last_step = state.get(field, {}).get(key)
    if last_step is None:
        return ""
    return int(step) - int(last_step)


def _factorized_selector_recent_target_age(
    state: dict | None,
    *,
    episode: int,
    step: int,
    target: str,
) -> int | str:
    if not target:
        return ""
    ages = [
        _factorized_selector_age(state, "last_remove_by_target", (episode, target), step),
        _factorized_selector_age(state, "last_restore_by_target", (episode, target), step),
    ]
    numeric = [int(age) for age in ages if age != ""]
    return min(numeric) if numeric else ""


def _factorized_selector_step_count(state: dict | None, *, episode: int, step: int) -> int:
    if not state:
        return 0
    return int(state.get("step_selection_counts", {}).get((int(episode), int(step)), 0))


def _record_factorized_selector_selection(state: dict | None, *, episode: int, step: int) -> None:
    if state is None:
        return
    state["step_selection_counts"][(int(episode), int(step))] += 1


def _update_factorized_selector_action_state(
    state: dict | None,
    *,
    episode: int,
    step: int,
    agent: str,
    action,
) -> None:
    if state is None:
        return
    action_type = str(action.action_type or "")
    target = str(action.target_entity or "")
    if action_type in {"Remove", "Restore"}:
        state["last_rr_by_agent"][(int(episode), agent)] = int(step)
    if not target:
        return
    key = (int(episode), target)
    if action_type == "Remove":
        state["last_remove_by_target"][key] = int(step)
    elif action_type == "Restore":
        state["last_restore_by_target"][key] = int(step)


def _factorized_selector_transition_allowed(
    selector: dict,
    *,
    baseline_action_type: str,
    candidate_action_type: str,
) -> bool:
    allowed = selector.get("allowed_transitions")
    if allowed is None:
        return True
    return f"{baseline_action_type}->{candidate_action_type}" in allowed


def _factorized_selector_decision(
    selector: dict,
    *,
    episode: int,
    step: int,
    agent: str,
    baseline_action,
    adjusted_top: list[dict],
    candidate_top: list[dict],
    state: dict | None = None,
) -> dict:
    base = _factorized_selector_default_decision(selector, episode=episode, step=step)
    if not selector:
        return base

    trigger_action_types = selector.get("trigger_action_types")
    if trigger_action_types is not None and baseline_action.action_type not in trigger_action_types:
        base.update(
            {
                "factorized_selector_reason": "trigger_action_type_filtered",
                "factorized_selector_baseline_action_index": baseline_action.index,
                "factorized_selector_baseline_action_type": baseline_action.action_type,
                "factorized_selector_baseline_target": baseline_action.target_entity or "",
                "factorized_selector_baseline_action_label": baseline_action.label,
            }
        )
        return base

    source = selector.get("source", "candidate_top")
    source_records = candidate_top if source == "candidate_top" else adjusted_top
    if not source_records:
        base["factorized_selector_reason"] = "empty_source"
        return base

    mode = str(selector.get("mode", ""))
    allowed_action_types = selector.get("allowed_action_types")
    allowed_target_roles = selector.get("allowed_target_roles")
    max_rank = int(selector.get("max_candidate_rank", 0) or 0)
    min_score_delta = selector.get("min_score_delta")
    target_cooldown = int(selector.get("target_cooldown_steps", 0) or 0)
    restore_cooldown = int(selector.get("restore_cooldown_steps", 0) or 0)
    remove_cooldown = int(selector.get("remove_cooldown_steps", 0) or 0)
    restore_window = int(selector.get("restore_after_remove_window", 0) or 0)
    max_per_step = int(selector.get("max_selections_per_step", 0) or 0)
    step_count = _factorized_selector_step_count(state, episode=episode, step=step)

    baseline_score = _score_for_action_index(source_records, baseline_action.index)
    if baseline_score == "":
        baseline_score = _score_for_action_index(adjusted_top, baseline_action.index)
    baseline_meta = _target_metadata(str(baseline_action.target_entity or ""))
    base.update(
        {
            "factorized_selector_baseline_action_index": baseline_action.index,
            "factorized_selector_baseline_action_type": baseline_action.action_type,
            "factorized_selector_baseline_target": baseline_action.target_entity or "",
            "factorized_selector_baseline_action_label": baseline_action.label,
            "factorized_selector_baseline_score": baseline_score,
            "factorized_selector_step_selection_count": step_count,
        }
    )

    gate_reasons: Counter[str] = Counter()
    for rank, record in enumerate(source_records, start=1):
        action_type = str(record.get("action_type") or "")
        target = str(record.get("target_entity") or "")
        candidate_index = int(record.get("index", -1))
        if allowed_action_types is not None and action_type not in allowed_action_types:
            gate_reasons["action_type_filtered"] += 1
            continue
        if candidate_index == int(baseline_action.index):
            gate_reasons["same_action_filtered"] += 1
            continue
        if not target:
            gate_reasons["candidate_has_no_target"] += 1
            continue

        score = record.get("score", "")
        score_delta = "" if not _has_float(score) or not _has_float(baseline_score) else _float(score) - _float(baseline_score)
        candidate_meta = _target_metadata(target)
        target_role_transition = f"{baseline_meta['role']}->{candidate_meta['role']}"
        action_type_transition = f"{baseline_action.action_type}->{action_type}"
        recent_remove_age = _factorized_selector_age(
            state,
            "last_remove_by_target",
            (int(episode), target),
            int(step),
        )
        recent_restore_age = _factorized_selector_age(
            state,
            "last_restore_by_target",
            (int(episode), target),
            int(step),
        )
        recent_agent_rr_age = _factorized_selector_age(
            state,
            "last_rr_by_agent",
            (int(episode), agent),
            int(step),
        )
        recent_target_age = _factorized_selector_recent_target_age(
            state,
            episode=int(episode),
            step=int(step),
            target=target,
        )

        if mode != "candidate_rr_first":
            if max_rank > 0 and rank > max_rank:
                gate_reasons["rank_filtered"] += 1
                continue
            if min_score_delta is not None and (not _has_float(score_delta) or _float(score_delta) < float(min_score_delta)):
                gate_reasons["score_delta_filtered"] += 1
                continue
            if allowed_target_roles is not None and candidate_meta["role"] not in allowed_target_roles:
                gate_reasons["target_role_filtered"] += 1
                continue
            if not _factorized_selector_transition_allowed(
                selector,
                baseline_action_type=str(baseline_action.action_type or ""),
                candidate_action_type=action_type,
            ):
                gate_reasons["transition_filtered"] += 1
                continue
            if max_per_step > 0 and step_count >= max_per_step:
                gate_reasons["step_selection_cap"] += 1
                continue
            if target_cooldown > 0 and recent_target_age != "" and int(recent_target_age) < target_cooldown:
                gate_reasons["target_cooldown"] += 1
                continue
            if action_type == "Restore":
                if restore_window > 0 and (recent_remove_age == "" or int(recent_remove_age) > restore_window):
                    gate_reasons["restore_timing_no_recent_remove"] += 1
                    continue
                if restore_cooldown > 0 and recent_restore_age != "" and int(recent_restore_age) < restore_cooldown:
                    gate_reasons["restore_cooldown"] += 1
                    continue
            if action_type == "Remove" and remove_cooldown > 0 and recent_remove_age != "" and int(recent_remove_age) < remove_cooldown:
                gate_reasons["remove_cooldown"] += 1
                continue
            if mode == "c4_restore_timing" and action_type != "Restore":
                gate_reasons["restore_timing_type_filtered"] += 1
                continue

        base.update(
            {
                "factorized_selector_selected": True,
                "factorized_selector_reason": (
                    "candidate_type_target_match" if mode == "candidate_rr_first" else f"{mode}_candidate_passed"
                ),
                "factorized_selector_candidate_action_index": candidate_index,
                "factorized_selector_candidate_action_type": action_type,
                "factorized_selector_candidate_target": target,
                "factorized_selector_candidate_action_label": str(record.get("label") or ""),
                "factorized_selector_candidate_rank": rank,
                "factorized_selector_candidate_rank_bucket": _rank_bucket(rank),
                "factorized_selector_candidate_score": score,
                "factorized_selector_candidate_score_delta": score_delta,
                "factorized_selector_score_delta_bucket": _score_delta_bucket(score_delta),
                "factorized_selector_action_type_transition": action_type_transition,
                "factorized_selector_target_role_transition": target_role_transition,
                "factorized_selector_candidate_target_role": candidate_meta["role"],
                "factorized_selector_candidate_target_subnet": candidate_meta["subnet"],
                "factorized_selector_recent_remove_age": recent_remove_age,
                "factorized_selector_recent_restore_age": recent_restore_age,
                "factorized_selector_recent_agent_rr_age": recent_agent_rr_age,
                "factorized_selector_recent_target_age": recent_target_age,
                "factorized_selector_gate_reasons": "",
            }
        )
        return base

    base["factorized_selector_reason"] = "no_allowed_candidate" if not gate_reasons else "no_candidate_after_gates"
    base["factorized_selector_gate_reasons"] = ";".join(
        f"{reason}:{count}" for reason, count in sorted(gate_reasons.items())
    )
    return base


def _factorized_selector_default_decision(selector: dict, *, episode: int, step: int) -> dict:
    return {
        "factorized_selector_enabled": bool(selector),
        "factorized_selector_selected": False,
        "factorized_selector_reason": "disabled" if not selector else "not_evaluated",
        "factorized_selector_mode": selector.get("mode", "") if selector else "",
        "factorized_selector_source": selector.get("source", "") if selector else "",
        "factorized_selector_episode": int(episode),
        "factorized_selector_step": int(step),
        "factorized_selector_baseline_action_index": "",
        "factorized_selector_baseline_action_type": "",
        "factorized_selector_baseline_target": "",
        "factorized_selector_baseline_action_label": "",
        "factorized_selector_baseline_score": "",
        "factorized_selector_candidate_action_index": "",
        "factorized_selector_candidate_action_type": "",
        "factorized_selector_candidate_target": "",
        "factorized_selector_candidate_action_label": "",
        "factorized_selector_candidate_rank": "",
        "factorized_selector_candidate_rank_bucket": "",
        "factorized_selector_candidate_score": "",
        "factorized_selector_candidate_score_delta": "",
        "factorized_selector_score_delta_bucket": "",
        "factorized_selector_action_type_transition": "",
        "factorized_selector_target_role_transition": "",
        "factorized_selector_candidate_target_role": "",
        "factorized_selector_candidate_target_subnet": "",
        "factorized_selector_recent_remove_age": "",
        "factorized_selector_recent_restore_age": "",
        "factorized_selector_recent_agent_rr_age": "",
        "factorized_selector_recent_target_age": "",
        "factorized_selector_step_selection_count": "",
        "factorized_selector_gate_reasons": "",
    }


def _target_ranker_current_split_value(split_field: str, *, episode: int, step: int, agent: str) -> str:
    if split_field == "episode":
        return str(int(episode))
    if split_field == "step":
        return str(int(step))
    if split_field == "agent":
        return str(agent)
    if split_field == "step_bucket":
        return _step_bucket(step)
    return ""


def _target_ranker_candidate_row(
    *,
    agent: str,
    step: int,
    baseline_action,
    candidate: dict,
    candidate_rank: int,
    baseline_score: float | str,
    history_state: dict | None = None,
) -> dict:
    baseline_meta = _target_metadata(str(baseline_action.target_entity or ""))
    candidate_target = str(candidate.get("target_entity") or "")
    candidate_meta = _target_metadata(candidate_target)
    score = candidate.get("score", "")
    score_delta = "" if not _has_float(score) or not _has_float(baseline_score) else _float(score) - _float(baseline_score)
    history_fields = target_history_features(
        history_state,
        agent=agent,
        baseline_action_type=str(baseline_action.action_type or ""),
        baseline_target=str(baseline_action.target_entity or ""),
        candidate_action_type=str(candidate.get("action_type") or ""),
        candidate_target=candidate_target,
    )
    return {
        "agent": agent,
        "step_bucket": _step_bucket(step),
        "candidate_action_type": str(candidate.get("action_type") or ""),
        "candidate_target": candidate_target,
        "candidate_rank_bucket": _rank_bucket(candidate_rank),
        "score_delta_bucket": _score_delta_bucket(score_delta),
        "target_role_transition": f"{baseline_meta['role']}->{candidate_meta['role']}",
        "same_target_subnet": _same_or_unknown(baseline_meta["subnet"], candidate_meta["subnet"]),
        **history_fields,
    }


def _score_for_action_index(records: list[dict], action_index: int) -> float | str:
    for record in records:
        if int(record.get("index", -1)) == int(action_index):
            return record.get("score", "")
    return ""


def _target_metadata(target: str) -> dict[str, str]:
    clean = _normalize_action_label(target)
    if not clean:
        return {"role": "none", "subnet": ""}
    if "->" in clean or "<-" in clean:
        return {"role": "traffic_relation", "subnet": ""}
    match = re.match(r"^(?P<subnet>.+_subnet)_(?P<role>server_host|user_host)_(?P<index>\d+)$", clean)
    if match:
        return {"role": match.group("role"), "subnet": match.group("subnet")}
    if clean.endswith("_subnet"):
        return {"role": "subnet", "subnet": clean}
    subnet_match = re.search(r"(?P<subnet>.+_subnet)", clean)
    return {"role": "unknown", "subnet": subnet_match.group("subnet") if subnet_match else ""}


def _rank_bucket(rank: object) -> str:
    if not _has_float(rank):
        return "rank_missing"
    value = int(_float(rank))
    if value <= 1:
        return "rank_1"
    if value <= 3:
        return "rank_2_3"
    if value <= 5:
        return "rank_4_5"
    return "rank_gt5"


def _score_delta_bucket(score_delta: object) -> str:
    if not _has_float(score_delta):
        return "score_missing"
    value = _float(score_delta)
    if value >= 0.0:
        return "score_ge_0"
    if value >= -0.05:
        return "score_minus_0_05_to_0"
    if value >= -0.10:
        return "score_minus_0_10_to_0_05"
    if value >= -0.20:
        return "score_minus_0_20_to_0_10"
    return "score_below_minus_0_20"


def _has_float(value: object) -> bool:
    if value in (None, ""):
        return False
    try:
        float(value)
        return True
    except (TypeError, ValueError):
        return False


def _same_or_unknown(left: str, right: str) -> str:
    if not left or not right:
        return "unknown"
    return "1" if left == right else "0"


def _candidate_action_scores(
    intent_logits: torch.Tensor,
    margin: float,
    logits_for_intents,
    env_mask: list[bool],
    catalog: ActionCatalog,
    agent: str,
    preference,
    graph_context=None,
    relation_action_penalty_coef: float = 0.0,
) -> dict[int, float]:
    scores: dict[int, float] = {}
    candidate_indices = candidate_intent_indices(intent_logits.squeeze(0), margin)
    if not candidate_indices:
        return scores
    action_logits_batch = logits_for_intents(candidate_indices)
    for row_idx, intent_idx in enumerate(candidate_indices):
        intent = INTENTS[intent_idx]
        intent_mask = catalog.intent_mask(agent, intent, env_mask)
        mask_result = preference_action_mask_result(catalog, agent, intent_mask, preference)
        action_logits = action_logits_batch[row_idx]
        penalties, _ = combine_action_penalties(
            catalog,
            agent,
            mask_result.mask,
            preference,
            graph_context=graph_context,
            relation_action_penalty_coef=relation_action_penalty_coef,
        )
        adjusted = action_logits - torch.as_tensor(penalties, dtype=torch.float32)
        scores[intent_idx] = float(
            torch.max(masked_logits(adjusted, torch.as_tensor(mask_result.mask, dtype=torch.bool))).item()
        )
    return scores


def _relation_selection_scores(gate_details: dict) -> dict[int, float]:
    bias = gate_details.get("bias", [])
    if not isinstance(bias, list):
        return {}
    return {index: float(value) for index, value in enumerate(bias)}


def _load_replacement_signature_risks(path: Path | None, *, cost_threshold: float = 0.0) -> dict[str, dict]:
    if path is None:
        return {}
    risks: dict[str, dict] = {}
    with path.open("r", encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            unsafe_rows = int(_float(row.get("unsafe_rows", 0.0)))
            safe_rows = int(_float(row.get("safe_rows", 0.0)))
            mean_cost = _float(row.get("mean_single_intervention_cost", 0.0))
            predicted_unsafe = unsafe_rows > 0 and safe_rows == 0 and mean_cost > float(cost_threshold)
            key = str(row.get("signature_key", ""))
            if key:
                risks[key] = {
                    "signature_key": key,
                    "signature": row.get("signature", ""),
                    "rows": int(_float(row.get("rows", 0.0))),
                    "unsafe_rows": unsafe_rows,
                    "safe_rows": safe_rows,
                    "mean_cost": mean_cost,
                    "predicted_unsafe": predicted_unsafe,
                }
    return risks


def _replacement_safety_details(
    risks: dict[str, dict],
    *,
    agent: str,
    step: int,
    baseline_intent: str,
    candidate_intent: str,
    baseline_action,
    candidate_action,
) -> dict:
    key, signature = _replacement_signature(
        agent=agent,
        step=step,
        baseline_intent=baseline_intent,
        candidate_intent=candidate_intent,
        baseline_action_type=baseline_action.action_type,
        candidate_action_type=candidate_action.action_type,
        baseline_action_label=baseline_action.label,
        candidate_action_label=candidate_action.label,
    )
    risk = risks.get(key)
    suppressed = bool(risk and risk.get("predicted_unsafe", False))
    return {
        "enabled": bool(risks),
        "signature_key": key,
        "signature": signature,
        "suppressed_by_safety": suppressed,
        "used_unknown_safe_prior": risk is None,
        "risk_rows": 0 if risk is None else int(risk.get("rows", 0)),
        "risk_unsafe_rows": 0 if risk is None else int(risk.get("unsafe_rows", 0)),
        "risk_safe_rows": 0 if risk is None else int(risk.get("safe_rows", 0)),
        "risk_mean_cost": 0.0 if risk is None else float(risk.get("mean_cost", 0.0)),
        "baseline_intent": baseline_intent,
        "candidate_intent": candidate_intent,
        "baseline_action_type": baseline_action.action_type,
        "candidate_action_type": candidate_action.action_type,
        "baseline_action_label": baseline_action.label,
        "candidate_action_label": candidate_action.label,
    }


def _replacement_signature(
    *,
    agent: str,
    step: int,
    baseline_intent: str,
    candidate_intent: str,
    baseline_action_type: str,
    candidate_action_type: str,
    baseline_action_label: str,
    candidate_action_label: str,
) -> tuple[str, str]:
    row = {
        "agent": agent,
        "baseline_intent": baseline_intent,
        "candidate_intent": candidate_intent,
        "baseline_action_type": baseline_action_type,
        "candidate_action_type": candidate_action_type,
        "baseline_action_label_norm": _normalize_action_label(baseline_action_label),
        "candidate_action_label_norm": _normalize_action_label(candidate_action_label),
        "step_exact": str(int(step)),
        "step_bucket": _step_bucket(step),
    }
    features = (
        "agent",
        "baseline_intent",
        "candidate_intent",
        "baseline_action_type",
        "candidate_action_type",
        "baseline_action_label_norm",
        "candidate_action_label_norm",
        "step_exact",
        "step_bucket",
    )
    signature = "|".join(f"{feature}={row.get(feature, '')}" for feature in features)
    return hashlib.sha1(signature.encode("utf-8")).hexdigest()[:12], signature


def _normalize_action_label(label: str) -> str:
    label = re.sub(r"\s+\([^)]+\)", "", str(label))
    return " ".join(label.split())


def _step_bucket(step: int | float) -> str:
    value = int(step)
    if value <= 2:
        return "early_0_2"
    if value <= 6:
        return "early_3_6"
    if value <= 12:
        return "mid_7_12"
    return "late_13_plus"


def _float(value: object, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _critic_graph_policy_kwargs(entity, actor_graph_mode: str, critic_graph_mode: str) -> dict[str, torch.Tensor]:
    if critic_graph_mode in {"", "same", actor_graph_mode}:
        return {}
    graph = build_subnet_graph(entity, graph_mode=critic_graph_mode)
    return {
        "critic_node_features": torch.as_tensor(graph.node_features, dtype=torch.float32),
        "critic_edge_index": torch.as_tensor(graph.edge_index, dtype=torch.long),
        "critic_edge_features": torch.as_tensor(graph.edge_features, dtype=torch.float32),
    }


def _relation_intent_gate_context(entity, actor_graph, actor_graph_mode: str, gate_graph_mode: str):
    if gate_graph_mode in {"", "same", actor_graph_mode}:
        return actor_graph.agent_context if isinstance(actor_graph.agent_context, dict) else None
    graph = build_subnet_graph(entity, graph_mode=gate_graph_mode)
    return graph.agent_context if isinstance(graph.agent_context, dict) else None


def _relation_context_snapshot(agent_context: dict | None) -> dict:
    if not isinstance(agent_context, dict):
        return {}
    node_metadata = agent_context.get("node_metadata_by_id")
    if not isinstance(node_metadata, dict):
        node_metadata = {}

    hosts = [
        metadata
        for metadata in node_metadata.values()
        if isinstance(metadata, dict) and str(metadata.get("node_type", "")) == "host"
    ]
    subnets = [
        metadata
        for metadata in node_metadata.values()
        if isinstance(metadata, dict) and str(metadata.get("node_type", "")) == "subnet"
    ]
    responsible = set(str(value) for value in (agent_context.get("agent_responsible_subnets") or []))
    traffic_relations = [
        relation
        for relation in (agent_context.get("traffic_relations") or [])
        if isinstance(relation, dict) and bool(relation.get("active", True))
    ]

    blocked_by_subnet: Counter[str] = Counter()
    intended_allowed_blocked_by_subnet: Counter[str] = Counter()
    for relation in traffic_relations:
        if not bool(relation.get("currently_blocked", False)):
            continue
        for key in ("src_subnet", "dst_subnet"):
            subnet_id = str(relation.get(key, "") or "")
            if subnet_id:
                blocked_by_subnet[subnet_id] += 1
                if bool(relation.get("intended_allowed", True)):
                    intended_allowed_blocked_by_subnet[subnet_id] += 1

    responsible_subnets = [
        subnet
        for subnet in subnets
        if str(subnet.get("local_id", "")) in responsible
    ]

    def values(items, field: str) -> list[float]:
        return [float(item.get(field, 0.0) or 0.0) for item in items]

    def max_value(items, field: str) -> float:
        vals = values(items, field)
        return max(vals) if vals else 0.0

    def mean_value(items, field: str) -> float:
        vals = values(items, field)
        return sum(vals) / len(vals) if vals else 0.0

    return {
        "host_count": len(hosts),
        "host_alert_count": sum(1 for host in hosts if float(host.get("alert_sum", 0.0) or 0.0) > 0.0),
        "host_alert_sum": sum(values(hosts, "alert_sum")),
        "host_alert_max": max_value(hosts, "alert_sum"),
        "subnet_count": len(subnets),
        "subnet_alert_count_sum": sum(values(subnets, "alert_count")),
        "subnet_blocked_mean_max": max_value(subnets, "blocked_mean"),
        "subnet_blocked_mean_mean": mean_value(subnets, "blocked_mean"),
        "subnet_policy_blocked_mean_max": max_value(subnets, "comms_policy_blocked_mean"),
        "mission_priority_max": max_value(subnets, "mission_priority"),
        "mission_critical_subnet_count": sum(1 for subnet in subnets if float(subnet.get("mission_priority", 0.0) or 0.0) >= 0.9),
        "responsible_subnet_count": len(responsible_subnets),
        "responsible_subnet_priority_max": max_value(responsible_subnets, "mission_priority"),
        "responsible_subnet_alert_count_sum": sum(values(responsible_subnets, "alert_count")),
        "responsible_subnet_blocked_mean_max": max_value(responsible_subnets, "blocked_mean"),
        "responsible_blocked_traffic_count": sum(
            blocked_by_subnet.get(str(subnet.get("local_id", "")), 0)
            for subnet in responsible_subnets
        ),
        "responsible_intended_allowed_blocked_traffic_count": sum(
            intended_allowed_blocked_by_subnet.get(str(subnet.get("local_id", "")), 0)
            for subnet in responsible_subnets
        ),
        "traffic_relation_count": len(traffic_relations),
        "traffic_currently_blocked_count": sum(1 for relation in traffic_relations if bool(relation.get("currently_blocked", False))),
        "traffic_intended_allowed_blocked_count": sum(
            1
            for relation in traffic_relations
            if bool(relation.get("intended_allowed", True)) and bool(relation.get("currently_blocked", False))
        ),
        "traffic_mission_critical_count": sum(1 for relation in traffic_relations if bool(relation.get("mission_critical", False))),
        "traffic_critical_blocked_count": sum(
            1
            for relation in traffic_relations
            if bool(relation.get("mission_critical", False)) and bool(relation.get("currently_blocked", False))
        ),
    }


def _entity_state_snapshot(entity) -> dict:
    if entity is None:
        return {}
    agent_entity = getattr(entity, "agent", None)
    preference = getattr(entity, "preference", None)
    subnets = list(getattr(entity, "subnets", []) or [])
    hosts = list(getattr(entity, "hosts", []) or [])
    traffic_edges = list(getattr(entity, "traffic_edges", []) or [])

    responsible_subnets = [str(value) for value in (getattr(agent_entity, "responsible_subnets", []) or [])]
    responsible = set(responsible_subnets)
    message_bits = [int(_float(value, 0.0)) for value in (getattr(agent_entity, "message_bits", []) or [])]
    zone_priority = getattr(preference, "zone_priority", {}) or {}
    if not isinstance(zone_priority, dict):
        zone_priority = {}

    def subnet_id(subnet) -> str:
        return str(getattr(subnet, "subnet_id", ""))

    def subnet_priority(subnet) -> float:
        sid = subnet_id(subnet)
        return float(getattr(subnet, "mission_priority", zone_priority.get(sid, 0.0)) or 0.0)

    def host_alert_sum(host) -> int:
        return int(bool(getattr(host, "malicious_process_alert", False))) + int(
            bool(getattr(host, "network_connection_alert", False))
        )

    responsible_subnet_entities = [
        subnet
        for subnet in subnets
        if subnet_id(subnet) in responsible or bool(getattr(subnet, "owned_by_agent", False))
    ]
    responsible_host_entities = [
        host
        for host in hosts
        if str(getattr(host, "subnet_id", "")) in responsible
    ]

    blocked_edges = [edge for edge in traffic_edges if bool(getattr(edge, "currently_blocked", False))]
    responsible_blocked_edges = [
        edge
        for edge in blocked_edges
        if str(getattr(edge, "src_subnet", "")) in responsible or str(getattr(edge, "dst_subnet", "")) in responsible
    ]
    zone_priority_by_subnet = {
        subnet_id(subnet): subnet_priority(subnet)
        for subnet in subnets
        if subnet_id(subnet)
    }
    for sid, priority in zone_priority.items():
        zone_priority_by_subnet.setdefault(str(sid), float(priority or 0.0))

    original_phase = getattr(preference, "original_mission_phase", None)
    return {
        "agent_id": str(getattr(agent_entity, "agent_id", "")),
        "mission_phase": int(_float(getattr(agent_entity, "mission_phase", ""), 0.0)),
        "preference_mission_phase": int(_float(getattr(preference, "mission_phase", ""), 0.0)),
        "original_mission_phase": "" if original_phase is None else int(_float(original_phase, 0.0)),
        "responsible_subnets": responsible_subnets,
        "responsible_subnet_count": len(responsible_subnets),
        "message_bit_count": len(message_bits),
        "message_active_count": sum(1 for value in message_bits if value),
        "message_sum": sum(message_bits),
        "zone_priority_by_subnet": zone_priority_by_subnet,
        "mission_priority_max": max(zone_priority_by_subnet.values(), default=0.0),
        "responsible_subnet_priority_max": max(
            (subnet_priority(subnet) for subnet in responsible_subnet_entities),
            default=0.0,
        ),
        "responsible_high_priority_subnet_count": sum(
            1 for subnet in responsible_subnet_entities if subnet_priority(subnet) >= 0.9
        ),
        "host_count": len(hosts),
        "host_alert_count": sum(1 for host in hosts if host_alert_sum(host) > 0),
        "host_alert_sum": sum(host_alert_sum(host) for host in hosts),
        "responsible_host_alert_count": sum(1 for host in responsible_host_entities if host_alert_sum(host) > 0),
        "responsible_host_alert_sum": sum(host_alert_sum(host) for host in responsible_host_entities),
        "traffic_relation_count": len(traffic_edges),
        "traffic_currently_blocked_count": len(blocked_edges),
        "traffic_mission_critical_count": sum(1 for edge in traffic_edges if bool(getattr(edge, "mission_critical", False))),
        "responsible_blocked_traffic_count": len(responsible_blocked_edges),
        "responsible_intended_allowed_blocked_traffic_count": sum(
            1 for edge in responsible_blocked_edges if bool(getattr(edge, "intended_allowed", True))
        ),
    }


def _load_policy(path: Path, responsibility_router_mode: str = "checkpoint"):
    ckpt = torch.load(path, map_location="cpu", weights_only=True)
    head_mode = ckpt.get("head_mode", "shared")
    agent_ids = ckpt.get("agent_ids", [f"blue_agent_{idx}" for idx in range(5)])
    router_mode = ckpt.get("responsibility_router_mode", "none")
    if responsibility_router_mode != "checkpoint":
        router_mode = responsibility_router_mode
    if ckpt["algorithm"] in {"ippo", "mappo"}:
        policy = FlatActorCritic(ckpt["obs_dim"], ckpt["action_dim"])
    elif ckpt["algorithm"] == "hmarl":
        policy = HierarchicalActorCritic(
            ckpt["obs_dim"],
            ckpt["action_dim"],
            head_mode=head_mode,
            agent_ids=agent_ids,
            responsibility_router_mode=router_mode,
            responsibility_router_alpha=float(ckpt.get("responsibility_router_alpha", 0.0)),
            responsibility_router_hidden_dim=int(ckpt.get("responsibility_router_hidden_dim", 0)) or None,
        )
    else:
        graph_encoder = ckpt.get("graph_encoder", "simple")
        critic_graph_encoder = None
        if ckpt.get("critic_graph_mode", "same") != "same":
            critic_graph_encoder = ckpt.get("critic_graph_encoder", graph_encoder)
            if critic_graph_encoder == "same":
                critic_graph_encoder = graph_encoder
        graph_heads = int(ckpt.get("graph_heads", 4))
        graph_rounds = int(ckpt.get("graph_rounds", 1))
        policy = GraphHierarchicalActorCritic(
            ckpt["obs_dim"],
            ckpt["action_dim"],
            head_mode=head_mode,
            agent_ids=agent_ids,
            graph_encoder=graph_encoder,
            critic_graph_encoder=critic_graph_encoder,
            graph_heads=graph_heads,
            graph_rounds=graph_rounds,
            responsibility_router_mode=router_mode,
            responsibility_router_alpha=float(ckpt.get("responsibility_router_alpha", 0.0)),
            responsibility_router_hidden_dim=int(ckpt.get("responsibility_router_hidden_dim", 0)) or None,
        )
    state_dict = _compatible_state_dict(policy, ckpt["state_dict"])
    policy.load_state_dict(state_dict, strict=False)
    policy.eval()
    return ckpt, policy


def _compatible_state_dict(policy, state_dict: dict[str, torch.Tensor]) -> dict[str, torch.Tensor]:
    target = policy.state_dict()
    return {
        key: value
        for key, value in state_dict.items()
        if key in target and target[key].shape == value.shape
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", required=True)
    parser.add_argument("--episodes", type=int, default=2)
    parser.add_argument("--episode-steps", type=int, default=20)
    parser.add_argument("--seed", type=int, default=999)
    parser.add_argument("--out-dir", default="/home/waylandlee/research-proposal/cage4-eahmarl/runs")
    parser.add_argument("--run-id", default=None)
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
    parser.add_argument("--head-mode", choices=["shared", "personalized"], default=None)
    parser.add_argument("--mediator-mode", choices=["none", "rule", "topk", "scenario4_rule"], default="none")
    parser.add_argument("--eval-scenario", default="default_eval")
    parser.add_argument("--obs-perturbation", choices=["none", "host_alert_order_perturb"], default=None)
    parser.add_argument(
        "--graph-mode",
        choices=[
            "dynamic",
            "static",
            "entity_lite",
            *sorted(HETERO_GRAPH_MODES),
        ],
        default=None,
    )
    parser.add_argument(
        "--critic-graph-mode",
        choices=[
            "checkpoint",
            "same",
            "dynamic",
            "static",
            "entity_lite",
            *sorted(HETERO_GRAPH_MODES),
        ],
        default="checkpoint",
    )
    parser.add_argument("--record-intents", action="store_true")
    parser.add_argument("--ablation", default="main")
    parser.add_argument("--tag", default="")
    parser.add_argument("--train-seed", type=int, default=None)
    parser.add_argument("--eval-seed-group", default=None)
    parser.add_argument("--action-selection-topk", type=int, default=3)
    parser.add_argument("--scenario4-topology-mask-mode", choices=["off", "soft", "hard"], default="off")
    parser.add_argument("--scenario4-allow-cross-group-host-actions", action="store_true")
    parser.add_argument("--scenario4-allow-block-mission-critical", action="store_true")
    parser.add_argument(
        "--scenario4-log-topology-mask-records",
        action="store_true",
        help="Persist the full Scenario4 topology-mask decision table; default logs a compact summary for long evaluations.",
    )
    parser.add_argument("--scenario4-role-prior-coef", type=float, default=0.0)
    parser.add_argument("--scenario4-hybrid-proposal", choices=["off", "rule", "rhythm"], default="off")
    parser.add_argument(
        "--scenario4-hybrid-override-mode",
        choices=["restore_remove_when_policy_idle", "restore_remove_when_selected_type", "restore_remove_always"],
        default="restore_remove_when_policy_idle",
    )
    parser.add_argument("--scenario4-hybrid-action-types", default="Remove,Restore")
    parser.add_argument("--scenario4-hybrid-policy-idle-types", default="Sleep,Monitor,Analyse")
    parser.add_argument("--scenario4-hybrid-rhythm-remove-after-alert-steps", type=int, default=1)
    parser.add_argument("--scenario4-hybrid-rhythm-restore-after-remove-steps", type=int, default=1)
    parser.add_argument("--scenario4-hybrid-rhythm-analyse-cooldown-steps", type=int, default=3)
    parser.add_argument("--scenario4-hybrid-rhythm-restore-cooldown-steps", type=int, default=10)
    parser.add_argument("--scenario4-hybrid-rhythm-maintenance-restore-interval", type=int, default=0)
    parser.add_argument("--scenario4-hybrid-rhythm-analyse-before-remove", action="store_true")
    parser.add_argument(
        "--factorized-selector-mode",
        choices=["off", "candidate_rr_first", "c4_rank_margin", "c4_restore_timing", "c4_hybrid_mimic"],
        default="off",
        help="Evaluation-only action type + target entity selector over policy candidate slates.",
    )
    parser.add_argument(
        "--factorized-selector-source",
        choices=["candidate_top", "adjusted_top"],
        default="candidate_top",
        help="Candidate slate used by the evaluation-only factorized selector.",
    )
    parser.add_argument(
        "--factorized-selector-allowed-action-types",
        default="Remove,Restore",
        help="Comma-separated candidate action types the factorized selector may choose; use 'all' to disable filtering.",
    )
    parser.add_argument(
        "--factorized-selector-trigger-action-types",
        default="Sleep,Monitor,Analyse,AllowTrafficZone,DeployDecoy",
        help="Comma-separated baseline action types that trigger factorized substitution; use 'all' for every baseline type.",
    )
    parser.add_argument("--factorized-selector-max-candidate-rank", type=int, default=0)
    parser.add_argument("--factorized-selector-min-score-delta", type=float, default=None)
    parser.add_argument(
        "--factorized-selector-allowed-target-roles",
        default="all",
        help="Comma-separated candidate target roles allowed by C4 selector gates; use 'all' to disable.",
    )
    parser.add_argument(
        "--factorized-selector-allowed-transitions",
        default="all",
        help="Comma-separated baseline_action_type->candidate_action_type transitions allowed by C4 gates.",
    )
    parser.add_argument("--factorized-selector-restore-cooldown-steps", type=int, default=0)
    parser.add_argument("--factorized-selector-remove-cooldown-steps", type=int, default=0)
    parser.add_argument("--factorized-selector-target-cooldown-steps", type=int, default=0)
    parser.add_argument("--factorized-selector-restore-after-remove-window", type=int, default=0)
    parser.add_argument("--factorized-selector-max-selections-per-step", type=int, default=0)
    parser.add_argument("--relation-action-penalty-coef", type=float, default=None)
    parser.add_argument("--relation-intent-gate-coef", type=float, default=None)
    parser.add_argument("--relation-intent-gate-margin", type=float, default=None)
    parser.add_argument(
        "--relation-intent-gate-trigger-mode",
        choices=["metadata", "evidence"],
        default=None,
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
        default=None,
    )
    parser.add_argument(
        "--intent-selection-mode",
        choices=[
            "argmax",
            "responsibility",
            "action_responsibility",
            "relation_evidence",
            "relation_evidence_audit",
        ],
        default="argmax",
    )
    parser.add_argument("--intent-tiebreak-margin", type=float, default=0.0)
    parser.add_argument(
        "--relation-replacement-signature-risk",
        type=Path,
        default=None,
        help="Optional single-intervention signature risk CSV used to suppress unsafe relation-evidence replacements.",
    )
    parser.add_argument("--relation-replacement-safety-cost-threshold", type=float, default=0.0)
    parser.add_argument(
        "--target-ranker-rows",
        type=Path,
        default=None,
        help="Optional target-ranker training rows CSV used for evaluation-only target substitution.",
    )
    parser.add_argument(
        "--target-ranker-target-mode",
        choices=sorted(TARGET_RANKER_TARGET_MODES),
        default="single_helpful_only",
    )
    parser.add_argument(
        "--target-ranker-signature",
        choices=sorted(TARGET_RANKER_SIGNATURES),
        default="temporal_role_rank",
    )
    parser.add_argument("--target-ranker-split-field", default="episode")
    parser.add_argument(
        "--target-ranker-allowed-action-types",
        default="Analyse,DeployDecoy",
        help="Comma-separated action types the evaluation-only target ranker may replace; use 'all' to disable.",
    )
    parser.add_argument(
        "--responsibility-router-mode",
        choices=["checkpoint", "none", "learned", "topology"],
        default="checkpoint",
    )
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    if args.relation_action_penalty_coef is not None and args.relation_action_penalty_coef < 0.0:
        parser.error("--relation-action-penalty-coef must be non-negative")
    if args.relation_intent_gate_coef is not None and args.relation_intent_gate_coef < 0.0:
        parser.error("--relation-intent-gate-coef must be non-negative")
    if args.relation_intent_gate_margin is not None and args.relation_intent_gate_margin < 0.0:
        parser.error("--relation-intent-gate-margin must be non-negative")
    if args.relation_replacement_safety_cost_threshold < 0.0:
        parser.error("--relation-replacement-safety-cost-threshold must be non-negative")
    for name in (
        "factorized_selector_max_candidate_rank",
        "factorized_selector_restore_cooldown_steps",
        "factorized_selector_remove_cooldown_steps",
        "factorized_selector_target_cooldown_steps",
        "factorized_selector_restore_after_remove_window",
        "factorized_selector_max_selections_per_step",
    ):
        if getattr(args, name) < 0:
            parser.error(f"--{name.replace('_', '-')} must be non-negative")

    ckpt, policy = _load_policy(Path(args.checkpoint), responsibility_router_mode=args.responsibility_router_mode)
    relation_action_penalty_coef = (
        float(args.relation_action_penalty_coef)
        if args.relation_action_penalty_coef is not None
        else float(ckpt.get("relation_action_penalty_coef", 0.0))
    )
    relation_intent_gate_coef = (
        float(args.relation_intent_gate_coef)
        if args.relation_intent_gate_coef is not None
        else float(ckpt.get("relation_intent_gate_coef", 0.0))
    )
    relation_intent_gate_graph_mode = (
        args.relation_intent_gate_graph_mode
        if args.relation_intent_gate_graph_mode is not None
        else ckpt.get("relation_intent_gate_graph_mode", "same")
    )
    relation_intent_gate_margin = (
        float(args.relation_intent_gate_margin)
        if args.relation_intent_gate_margin is not None
        else float(ckpt.get("relation_intent_gate_margin", 0.0))
    )
    relation_intent_gate_trigger_mode = (
        args.relation_intent_gate_trigger_mode
        if args.relation_intent_gate_trigger_mode is not None
        else ckpt.get("relation_intent_gate_trigger_mode", "metadata")
    )
    replacement_signature_risks = _load_replacement_signature_risks(
        args.relation_replacement_signature_risk,
        cost_threshold=args.relation_replacement_safety_cost_threshold,
    )
    target_ranker_selector = _load_target_ranker_selector(
        args.target_ranker_rows,
        target_mode=args.target_ranker_target_mode,
        signature_name=args.target_ranker_signature,
        split_field=args.target_ranker_split_field,
    )
    target_ranker_allowed_action_types = _parse_action_type_filter(args.target_ranker_allowed_action_types)
    factorized_selector = _make_factorized_selector(args)
    logger = RunLogger(
        args.out_dir,
        run_id=args.run_id or f"eval_{ckpt['algorithm']}_seed{args.seed}",
        overwrite=args.overwrite,
        resume=args.resume,
    )
    run_config = {
        **vars(args),
        "run_type": "evaluation",
        "algorithm": ckpt["algorithm"],
        "train_seed": args.train_seed if args.train_seed is not None else ckpt.get("seed", ""),
        "eval_seed": args.seed,
        "eval_seed_group": args.eval_seed_group or str(args.seed),
        "head_mode": args.head_mode or ckpt.get("head_mode", "shared"),
        "graph_mode": args.graph_mode or ckpt.get("graph_mode", "dynamic"),
        "critic_graph_mode": (
            ckpt.get("critic_graph_mode", "same")
            if args.critic_graph_mode == "checkpoint"
            else args.critic_graph_mode
        ),
        "graph_encoder": ckpt.get("graph_encoder", "simple"),
        "critic_graph_encoder": ckpt.get("critic_graph_encoder", "same"),
        "graph_heads": ckpt.get("graph_heads", 4),
        "graph_rounds": ckpt.get("graph_rounds", 1),
        "responsibility_router_mode": (
            ckpt.get("responsibility_router_mode", "none")
            if args.responsibility_router_mode == "checkpoint"
            else args.responsibility_router_mode
        ),
        "responsibility_router_alpha": ckpt.get("responsibility_router_alpha", 0.0),
        "responsibility_router_hidden_dim": ckpt.get("responsibility_router_hidden_dim", 0),
        "intent_selection_mode": args.intent_selection_mode,
        "intent_tiebreak_margin": args.intent_tiebreak_margin,
        "relation_action_penalty_coef": relation_action_penalty_coef,
        "relation_intent_gate_coef": relation_intent_gate_coef,
        "relation_intent_gate_margin": relation_intent_gate_margin,
        "relation_intent_gate_trigger_mode": relation_intent_gate_trigger_mode,
        "relation_intent_gate_graph_mode": relation_intent_gate_graph_mode,
        "relation_replacement_signature_risk": (
            "" if args.relation_replacement_signature_risk is None else str(args.relation_replacement_signature_risk)
        ),
        "relation_replacement_safety_cost_threshold": args.relation_replacement_safety_cost_threshold,
        "relation_replacement_signature_risk_rows": len(replacement_signature_risks),
        "target_ranker_rows": "" if args.target_ranker_rows is None else str(args.target_ranker_rows),
        "target_ranker_enabled": bool(target_ranker_selector),
        "target_ranker_target_mode": args.target_ranker_target_mode,
        "target_ranker_signature": args.target_ranker_signature,
        "target_ranker_split_field": args.target_ranker_split_field,
        "target_ranker_allowed_action_types": (
            "all" if target_ranker_allowed_action_types is None else sorted(target_ranker_allowed_action_types)
        ),
        "factorized_selector_enabled": bool(factorized_selector),
        "factorized_selector_mode": args.factorized_selector_mode,
        "factorized_selector_source": args.factorized_selector_source,
        "factorized_selector_allowed_action_types": (
            "all"
            if factorized_selector.get("allowed_action_types") is None
            else sorted(factorized_selector.get("allowed_action_types", []))
        ),
        "factorized_selector_trigger_action_types": (
            "all"
            if factorized_selector.get("trigger_action_types") is None
            else sorted(factorized_selector.get("trigger_action_types", []))
        ),
        "factorized_selector_max_candidate_rank": args.factorized_selector_max_candidate_rank,
        "factorized_selector_min_score_delta": args.factorized_selector_min_score_delta,
        "factorized_selector_allowed_target_roles": (
            "all"
            if factorized_selector.get("allowed_target_roles") is None
            else sorted(factorized_selector.get("allowed_target_roles", []))
        ),
        "factorized_selector_allowed_transitions": (
            "all"
            if factorized_selector.get("allowed_transitions") is None
            else sorted(factorized_selector.get("allowed_transitions", []))
        ),
        "factorized_selector_restore_cooldown_steps": args.factorized_selector_restore_cooldown_steps,
        "factorized_selector_remove_cooldown_steps": args.factorized_selector_remove_cooldown_steps,
        "factorized_selector_target_cooldown_steps": args.factorized_selector_target_cooldown_steps,
        "factorized_selector_restore_after_remove_window": args.factorized_selector_restore_after_remove_window,
        "factorized_selector_max_selections_per_step": args.factorized_selector_max_selections_per_step,
        "target_ranker_training_rows": len(target_ranker_selector.get("rows", [])),
        "target_ranker_training_slots": len(target_ranker_selector.get("slots", {})),
        "target_ranker_split_values": len(target_ranker_selector.get("split_values", set())),
        "target_ranker_all_positive_signatures": (
            len(target_ranker_selector.get("all_signature_sets", {}).get("positive", set()))
            if target_ranker_selector
            else 0
        ),
        "target_ranker_all_unsafe_signatures": (
            len(target_ranker_selector.get("all_signature_sets", {}).get("unsafe", set()))
            if target_ranker_selector
            else 0
        ),
    }
    logger.write_config(run_config)
    logger.mark_running(command=" ".join(sys.argv), config=run_config)
    logger.install_exception_hook()
    env = make_cage4_env(Cage4EnvConfig(steps=args.episode_steps, pad_spaces=True))
    agents = blue_agents(env)
    summaries = []
    perturbation = args.obs_perturbation or scenario_to_perturbation(args.eval_scenario)
    preference_mode = scenario_to_preference_mode(args.eval_scenario, args.preference_mode)
    graph_mode = args.graph_mode or ckpt.get("graph_mode", "dynamic")
    critic_graph_mode = (
        ckpt.get("critic_graph_mode", "same")
        if args.critic_graph_mode == "checkpoint"
        else args.critic_graph_mode
    )

    for episode in range(args.episodes):
        obs, info = env.reset(seed=args.seed + episode)
        catalog = ActionCatalog.from_env(env, agents)
        scenario4_hybrid_proposer = _make_scenario4_hybrid_proposer(args)
        acc = EpisodeAccumulator(episode)
        intent_counts: Counter[str] = Counter()
        per_agent_intents: dict[str, Counter[str]] = defaultdict(Counter)
        intent_diagnostic_records: list[dict] = []
        conflict_history: dict[str, Counter[str]] = {agent: Counter() for agent in agents}
        target_ranker_history = new_target_history_state()
        factorized_selector_state = _new_factorized_selector_state()
        for step in range(args.episode_steps):
            policy_obs = apply_observation_perturbation(obs, perturbation, seed=args.seed + episode)
            actions = {}
            structured = {}
            preferences = {}
            selection_records = {}
            selection_candidates = {}
            masks = {agent: list(env.action_mask(agent)) for agent in agents}
            for agent in agents:
                obs_t = torch.as_tensor(policy_obs[agent], dtype=torch.float32).unsqueeze(0)
                if ckpt["algorithm"] in {"ippo", "mappo"}:
                    logits, _ = policy(obs_t)
                    action = int(torch.argmax(masked_logits(logits.squeeze(0), torch.as_tensor(masks[agent], dtype=torch.bool))).item())
                elif ckpt["algorithm"] == "hmarl":
                    entity = build_entity_observation(
                        env,
                        agent,
                        policy_obs[agent],
                        preference_mode=preference_mode,
                        recent_conflict_count=sum(conflict_history[agent].values()),
                        recent_conflict_types=dict(conflict_history[agent]),
                    )
                    pref_t = torch.as_tensor(preference_vector(entity.preference), dtype=torch.float32).unsqueeze(0)
                    preferences[agent] = entity.preference
                    intent_logits, _, _ = policy(obs_t, preference_vector=pref_t, agent_ids=agent)
                    intent_logits, role_prior_details = apply_scenario4_role_prior(
                        intent_logits,
                        agent,
                        coef=args.scenario4_role_prior_coef,
                    )
                    action_scores = _candidate_action_scores(
                        intent_logits,
                        args.intent_tiebreak_margin,
                        lambda candidate_indices: policy(
                            obs_t.expand(len(candidate_indices), -1),
                            torch.nn.functional.one_hot(
                                torch.as_tensor(candidate_indices),
                                num_classes=len(INTENTS),
                            ).float(),
                            preference_vector=pref_t.expand(len(candidate_indices), -1),
                            agent_ids=[agent] * len(candidate_indices),
                        )[1],
                        masks[agent],
                        catalog,
                        agent,
                        entity.preference,
                        relation_action_penalty_coef=relation_action_penalty_coef,
                    ) if args.intent_selection_mode in {
                        "action_responsibility",
                        "relation_evidence",
                        "relation_evidence_audit",
                    } else None
                    intent_decision = select_intent(
                        intent_logits.squeeze(0),
                        agent=agent,
                        mission_phase=entity.preference.mission_phase,
                        mode=args.intent_selection_mode,
                        margin=args.intent_tiebreak_margin,
                        action_scores=action_scores,
                        relation_scores=None,
                    )
                    intent_idx = intent_decision.selected_index
                    intent = INTENTS[intent_idx]
                    intent_counts[intent] += 1
                    per_agent_intents[agent][intent] += 1
                    intent_diagnostics = _intent_diagnostics(
                        intent_logits,
                        intent,
                        decision=intent_decision,
                        mode=args.intent_selection_mode,
                        margin_threshold=args.intent_tiebreak_margin,
                    )
                    intent_diagnostic_records.append(intent_diagnostics)
                    mask = catalog.intent_mask(agent, intent, masks[agent])
                    mask, scenario4_topology_mask = _maybe_apply_scenario4_topology_mask(catalog, agent, mask, args)
                    one_hot = torch.nn.functional.one_hot(torch.as_tensor([intent_idx]), num_classes=len(INTENTS)).float()
                    _, action_logits, _ = policy(obs_t, one_hot, preference_vector=pref_t, agent_ids=agent)
                    action, mask, blocked, penalized, raw_top, adjusted_top, candidate_top = _select_with_preference(
                        action_logits,
                        masks[agent],
                        mask,
                        catalog,
                        agent,
                        entity.preference,
                        args.action_selection_topk,
                        relation_action_penalty_coef=relation_action_penalty_coef,
                    )
                    target_ranker = _target_ranker_decision(
                        target_ranker_selector,
                        episode=episode,
                        step=step,
                        agent=agent,
                        baseline_action=catalog.for_action(agent, action),
                        adjusted_top=adjusted_top,
                        allowed_action_types=target_ranker_allowed_action_types,
                        history_state=target_ranker_history,
                    )
                    if target_ranker["target_ranker_selected"]:
                        action = int(target_ranker["target_ranker_candidate_action_index"])
                    factorized_selector_record = _factorized_selector_decision(
                        factorized_selector,
                        episode=episode,
                        step=step,
                        agent=agent,
                        baseline_action=catalog.for_action(agent, action),
                        adjusted_top=adjusted_top,
                        candidate_top=candidate_top,
                        state=factorized_selector_state,
                    )
                    if factorized_selector_record["factorized_selector_selected"]:
                        action = int(factorized_selector_record["factorized_selector_candidate_action_index"])
                        _record_factorized_selector_selection(
                            factorized_selector_state,
                            episode=episode,
                            step=step,
                        )
                    intent_diagnostics["entity_state_snapshot"] = _entity_state_snapshot(entity)
                    intent_diagnostics["scenario4_role_prior"] = role_prior_details.to_dict()
                    intent_diagnostics["scenario4_topology_mask_mode"] = args.scenario4_topology_mask_mode
                    intent_diagnostics.update(target_ranker)
                    intent_diagnostics.update(factorized_selector_record)
                    selection_records[agent] = {
                        "intent": intent,
                        "blocked_actions": blocked,
                        "penalized_actions": penalized,
                        "raw_top_actions": raw_top,
                        "adjusted_top_actions": adjusted_top,
                        "candidate_top_actions": candidate_top,
                        "scenario4_topology_mask": scenario4_topology_mask,
                        "intent_diagnostics": intent_diagnostics,
                    }
                    selection_candidates[agent] = _candidate_from_records(agent, candidate_top, catalog, intent)
                else:
                    entity = build_entity_observation(
                        env,
                        agent,
                        policy_obs[agent],
                        preference_mode=preference_mode,
                        recent_conflict_count=sum(conflict_history[agent].values()),
                        recent_conflict_types=dict(conflict_history[agent]),
                    )
                    preferences[agent] = entity.preference
                    graph = build_subnet_graph(entity, graph_mode=graph_mode)
                    node = torch.as_tensor(graph.node_features, dtype=torch.float32)
                    edge_index = torch.as_tensor(graph.edge_index, dtype=torch.long)
                    edge = torch.as_tensor(graph.edge_features, dtype=torch.float32)
                    critic_kwargs = _critic_graph_policy_kwargs(entity, graph_mode, critic_graph_mode)
                    pref_t = torch.as_tensor(preference_vector(entity.preference), dtype=torch.float32).unsqueeze(0)
                    intent_logits, _, _ = policy(
                        obs_t,
                        node,
                        edge_index,
                        edge,
                        preference_vector=pref_t,
                        agent_ids=agent,
                        **critic_kwargs,
                    )
                    pre_gate_intent_logits = intent_logits
                    gate_context = _relation_intent_gate_context(
                        entity,
                        graph,
                        graph_mode,
                        relation_intent_gate_graph_mode,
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
                    selection_intent_logits = (
                        pre_gate_intent_logits
                        if args.intent_selection_mode in {"relation_evidence", "relation_evidence_audit"}
                        else intent_logits
                    )
                    selection_intent_logits, role_prior_details = apply_scenario4_role_prior(
                        selection_intent_logits,
                        agent,
                        coef=args.scenario4_role_prior_coef,
                    )
                    action_scores = _candidate_action_scores(
                        selection_intent_logits,
                        args.intent_tiebreak_margin,
                        lambda candidate_indices: policy(
                            obs_t.expand(len(candidate_indices), -1),
                            node,
                            edge_index,
                            edge,
                            torch.nn.functional.one_hot(
                                torch.as_tensor(candidate_indices),
                                num_classes=len(INTENTS),
                            ).float(),
                            preference_vector=pref_t.expand(len(candidate_indices), -1),
                            agent_ids=[agent] * len(candidate_indices),
                            **critic_kwargs,
                        )[1],
                        masks[agent],
                        catalog,
                        agent,
                        entity.preference,
                        graph_context=graph,
                        relation_action_penalty_coef=relation_action_penalty_coef,
                    ) if args.intent_selection_mode in {
                        "action_responsibility",
                        "relation_evidence",
                        "relation_evidence_audit",
                    } else None
                    intent_decision = select_intent(
                        selection_intent_logits.squeeze(0),
                        agent=agent,
                        mission_phase=entity.preference.mission_phase,
                        mode=args.intent_selection_mode,
                        margin=args.intent_tiebreak_margin,
                        action_scores=action_scores,
                        relation_scores=(
                            _relation_selection_scores(gate_details)
                            if args.intent_selection_mode in {"relation_evidence", "relation_evidence_audit"}
                            else None
                        ),
                    )
                    selected_intent_idx = intent_decision.selected_index
                    selected_intent = INTENTS[selected_intent_idx]
                    mask = catalog.intent_mask(agent, selected_intent, masks[agent])
                    mask, scenario4_topology_mask = _maybe_apply_scenario4_topology_mask(catalog, agent, mask, args)
                    one_hot = torch.nn.functional.one_hot(
                        torch.as_tensor([selected_intent_idx]),
                        num_classes=len(INTENTS),
                    ).float()
                    _, action_logits, _ = policy(
                        obs_t,
                        node,
                        edge_index,
                        edge,
                        one_hot,
                        preference_vector=pref_t,
                        agent_ids=agent,
                        **critic_kwargs,
                    )
                    action, mask, blocked, penalized, raw_top, adjusted_top, candidate_top = _select_with_preference(
                        action_logits,
                        masks[agent],
                        mask,
                        catalog,
                        agent,
                        entity.preference,
                        args.action_selection_topk,
                        graph_context=graph,
                        relation_action_penalty_coef=relation_action_penalty_coef,
                    )

                    replacement_safety = {
                        "enabled": bool(replacement_signature_risks),
                        "signature_key": "",
                        "signature": "",
                        "suppressed_by_safety": False,
                        "used_unknown_safe_prior": False,
                        "risk_rows": 0,
                        "risk_unsafe_rows": 0,
                        "risk_safe_rows": 0,
                        "risk_mean_cost": 0.0,
                        "baseline_intent": INTENTS[intent_decision.argmax_index],
                        "candidate_intent": selected_intent,
                        "baseline_action_type": "",
                        "candidate_action_type": catalog.for_action(agent, action).action_type,
                        "baseline_action_label": "",
                        "candidate_action_label": catalog.for_action(agent, action).label,
                    }
                    if (
                        replacement_signature_risks
                        and args.intent_selection_mode in {"relation_evidence", "relation_evidence_audit"}
                        and intent_decision.applied
                    ):
                        baseline_intent_idx = intent_decision.argmax_index
                        baseline_intent = INTENTS[baseline_intent_idx]
                        baseline_mask = catalog.intent_mask(agent, baseline_intent, masks[agent])
                        baseline_mask, _baseline_s4_topology_mask = _maybe_apply_scenario4_topology_mask(catalog, agent, baseline_mask, args)
                        baseline_one_hot = torch.nn.functional.one_hot(
                            torch.as_tensor([baseline_intent_idx]),
                            num_classes=len(INTENTS),
                        ).float()
                        _, baseline_action_logits, _ = policy(
                            obs_t,
                            node,
                            edge_index,
                            edge,
                            baseline_one_hot,
                            preference_vector=pref_t,
                            agent_ids=agent,
                            **critic_kwargs,
                        )
                        (
                            baseline_action,
                            baseline_mask,
                            baseline_blocked,
                            baseline_penalized,
                            baseline_raw_top,
                            baseline_adjusted_top,
                            baseline_candidate_top,
                        ) = _select_with_preference(
                            baseline_action_logits,
                            masks[agent],
                            baseline_mask,
                            catalog,
                            agent,
                            entity.preference,
                            args.action_selection_topk,
                            graph_context=graph,
                            relation_action_penalty_coef=relation_action_penalty_coef,
                        )
                        replacement_safety = _replacement_safety_details(
                            replacement_signature_risks,
                            agent=agent,
                            step=step,
                            baseline_intent=baseline_intent,
                            candidate_intent=selected_intent,
                            baseline_action=catalog.for_action(agent, baseline_action),
                            candidate_action=catalog.for_action(agent, action),
                        )
                        if replacement_safety["suppressed_by_safety"]:
                            selected_intent_idx = baseline_intent_idx
                            selected_intent = baseline_intent
                            action = baseline_action
                            mask = baseline_mask
                            blocked = baseline_blocked
                            penalized = baseline_penalized
                            raw_top = baseline_raw_top
                            adjusted_top = baseline_adjusted_top
                            candidate_top = baseline_candidate_top

                    intent_idx = selected_intent_idx
                    intent = selected_intent
                    intent_counts[intent] += 1
                    per_agent_intents[agent][intent] += 1
                    intent_diagnostics = _intent_diagnostics(
                        selection_intent_logits,
                        intent,
                        decision=intent_decision,
                        mode=args.intent_selection_mode,
                        margin_threshold=args.intent_tiebreak_margin,
                    )
                    if replacement_safety["suppressed_by_safety"]:
                        intent_diagnostics.update(
                            {
                                "selected_intent": intent,
                                "intent_tiebreak_applied": False,
                                "intent_tiebreak_reason": f"{intent_decision.reason}_safety_suppressed",
                            }
                        )
                    intent_diagnostics.update(
                        {
                            "relation_intent_gate_active": bool(gate_details.get("active", False)),
                            "relation_intent_gate_coef": float(gate_details.get("coef", 0.0) or 0.0),
                            "relation_intent_gate_margin": float(gate_details.get("margin_threshold", 0.0) or 0.0),
                            "relation_intent_gate_intent_margin": float(gate_details.get("intent_margin", 0.0) or 0.0),
                            "relation_intent_gate_suppressed_by_margin": bool(gate_details.get("suppressed_by_margin", False)),
                            "relation_intent_gate_trigger_mode": gate_details.get("trigger_mode", "metadata"),
                            "relation_intent_gate_graph_mode": gate_details.get("graph_mode", "same"),
                            "relation_intent_gate_bias": gate_details.get("bias", []),
                            "relation_intent_gate_reasons": gate_details.get("reasons", []),
                            "relation_intent_gate_relation_scores": gate_details.get("relation_scores", {}),
                            "relation_intent_gate_traffic_gate": gate_details.get("traffic_gate", {}),
                            "relation_context_snapshot": _relation_context_snapshot(gate_context),
                            "entity_state_snapshot": _entity_state_snapshot(entity),
                            "scenario4_role_prior": role_prior_details.to_dict(),
                            "scenario4_topology_mask_mode": args.scenario4_topology_mask_mode,
                            "relation_replacement_safety_enabled": replacement_safety["enabled"],
                            "relation_replacement_safety_suppressed": replacement_safety["suppressed_by_safety"],
                            "relation_replacement_signature_key": replacement_safety["signature_key"],
                            "relation_replacement_signature": replacement_safety["signature"],
                            "relation_replacement_risk_rows": replacement_safety["risk_rows"],
                            "relation_replacement_risk_unsafe_rows": replacement_safety["risk_unsafe_rows"],
                            "relation_replacement_risk_safe_rows": replacement_safety["risk_safe_rows"],
                            "relation_replacement_risk_mean_cost": replacement_safety["risk_mean_cost"],
                            "relation_replacement_used_unknown_safe_prior": replacement_safety["used_unknown_safe_prior"],
                            "relation_replacement_baseline_intent": replacement_safety["baseline_intent"],
                            "relation_replacement_candidate_intent": replacement_safety["candidate_intent"],
                            "relation_replacement_baseline_action_type": replacement_safety["baseline_action_type"],
                            "relation_replacement_candidate_action_type": replacement_safety["candidate_action_type"],
                            "relation_replacement_baseline_action_label": replacement_safety["baseline_action_label"],
                            "relation_replacement_candidate_action_label": replacement_safety["candidate_action_label"],
                        }
                    )
                    target_ranker = _target_ranker_decision(
                        target_ranker_selector,
                        episode=episode,
                        step=step,
                        agent=agent,
                        baseline_action=catalog.for_action(agent, action),
                        adjusted_top=adjusted_top,
                        allowed_action_types=target_ranker_allowed_action_types,
                        history_state=target_ranker_history,
                    )
                    if target_ranker["target_ranker_selected"]:
                        action = int(target_ranker["target_ranker_candidate_action_index"])
                    factorized_selector_record = _factorized_selector_decision(
                        factorized_selector,
                        episode=episode,
                        step=step,
                        agent=agent,
                        baseline_action=catalog.for_action(agent, action),
                        adjusted_top=adjusted_top,
                        candidate_top=candidate_top,
                        state=factorized_selector_state,
                    )
                    if factorized_selector_record["factorized_selector_selected"]:
                        action = int(factorized_selector_record["factorized_selector_candidate_action_index"])
                        _record_factorized_selector_selection(
                            factorized_selector_state,
                            episode=episode,
                            step=step,
                        )
                    intent_diagnostics.update(target_ranker)
                    intent_diagnostics.update(factorized_selector_record)
                    intent_diagnostic_records.append(intent_diagnostics)
                    selection_records[agent] = {
                        "intent": intent,
                        "blocked_actions": blocked,
                        "penalized_actions": penalized,
                        "raw_top_actions": raw_top,
                        "adjusted_top_actions": adjusted_top,
                        "candidate_top_actions": candidate_top,
                        "scenario4_topology_mask": scenario4_topology_mask,
                        "intent_diagnostics": intent_diagnostics,
                    }
                    selection_candidates[agent] = _candidate_from_records(agent, candidate_top, catalog, intent)
                action, scenario4_hybrid_record = _maybe_apply_scenario4_hybrid_proposal(
                    scenario4_hybrid_proposer,
                    agent=agent,
                    obs=policy_obs[agent],
                    env=env,
                    catalog=catalog,
                    action_mask=masks[agent],
                    selected_action_index=action,
                    preference_mode=preference_mode,
                    args=args,
                )
                if agent in selection_records:
                    selection_records[agent]["scenario4_hybrid_proposal"] = scenario4_hybrid_record
                    selection_records[agent].setdefault("intent_diagnostics", {})["scenario4_hybrid_override"] = bool(
                        scenario4_hybrid_record.get("override_applied", False)
                    )
                actions[agent] = action
                structured[agent] = catalog.for_action(agent, action)
            selected_structured = dict(structured)
            if args.mediator_mode == "rule":
                decision = RuleMediator(catalog).mediate(actions, preferences=preferences)
                executed = {agent: decision.mediated_actions[agent].index for agent in agents}
                structured = {agent: decision.mediated_actions[agent] for agent in agents}
                for agent in decision.changed_agents:
                    conflict_history[agent].update(decision.conflict_types)
                if decision.changed_agents:
                    logger.log_mediator({"episode": episode, "step": step, **decision.to_dict()})
            elif args.mediator_mode == "scenario4_rule":
                decision = Scenario4RuleMediator(
                    catalog,
                    allow_block_mission_critical=args.scenario4_allow_block_mission_critical,
                ).mediate(actions, preferences=preferences)
                executed = {agent: decision.mediated_actions[agent].index for agent in agents}
                structured = {agent: decision.mediated_actions[agent] for agent in agents}
                for agent in decision.changed_agents:
                    conflict_history[agent].update(decision.conflict_types)
                if decision.changed_agents:
                    logger.log_mediator({"episode": episode, "step": step, **decision.to_dict()})
            elif args.mediator_mode == "topk":
                decision = ScoringMediator(catalog).mediate_candidates(
                    actions,
                    selection_candidates,
                    preferences=preferences,
                )
                executed = {agent: decision.mediated_actions[agent].index for agent in agents}
                structured = {agent: decision.mediated_actions[agent] for agent in agents}
                for agent in decision.changed_agents:
                    conflict_history[agent].update(decision.conflict_types)
                if decision.changed_agents:
                    logger.log_mediator({"episode": episode, "step": step, **decision.to_dict()})
            else:
                decision = None
                executed = actions
            changed_agents = set(decision.changed_agents) if decision is not None else set()
            for agent, record in selection_records.items():
                selected_action = selected_structured[agent]
                executed_action = structured[agent]
                log_record = {
                    "episode": episode,
                    "step": step,
                    "agent": agent,
                    "preference_mode": preference_mode,
                    "guard_mode": getattr(preferences.get(agent), "traffic_guard_mode", "none"),
                    "mediator_mode": args.mediator_mode,
                    "mediator_changed": agent in changed_agents,
                    "selected_action": selected_action.to_dict(),
                    "executed_action": executed_action.to_dict(),
                    "final_action": executed_action.to_dict(),
                    **record.get("intent_diagnostics", {}),
                    **record,
                }
                log_record.pop("intent_diagnostics", None)
                logger.log_action_selection(log_record)
                acc.record_action_selection(
                    selected_action,
                    blocked_actions=record["blocked_actions"],
                    penalized_actions=record["penalized_actions"],
                    raw_top_actions=record["raw_top_actions"],
                )
            for agent in agents:
                action_for_history = structured[agent]
                update_target_history_state(
                    target_ranker_history,
                    agent=agent,
                    action_type=str(action_for_history.action_type or ""),
                    target=str(action_for_history.target_entity or ""),
                )
                _update_factorized_selector_action_state(
                    factorized_selector_state,
                    episode=episode,
                    step=step,
                    agent=agent,
                    action=action_for_history,
                )
            obs, rewards, terminated, truncated, info = env.step(executed, messages=empty_messages(agents))
            acc.record_step(rewards, structured, masks, decision, preferences=preferences)
            if all(terminated.get(agent, False) or truncated.get(agent, False) for agent in agents):
                break
        episode_summary = acc.summary()
        episode_summary["intent_distribution"] = dict(intent_counts) if args.record_intents else {}
        episode_summary["intent_entropy"] = entropy_from_counts(intent_counts) if args.record_intents else 0.0
        episode_summary["per_agent_intent_distribution"] = {
            agent: dict(counts)
            for agent, counts in per_agent_intents.items()
        } if args.record_intents else {}
        episode_summary.update(_episode_intent_diagnostics(per_agent_intents, intent_diagnostic_records))
        episode_summary["checkpoint_exists"] = True
        logger.log_episode(episode_summary)
        summaries.append(episode_summary)

    aggregate = aggregate_episode_summaries(summaries)
    logger.write_metrics(summaries)
    logger.write_summary(f"{ckpt['algorithm']} 短评估", aggregate)
    logger.mark_completed({"checkpoint_exists": True})
    print(f"run_dir={logger.run_dir}")
    print(aggregate)


if __name__ == "__main__":
    main()
