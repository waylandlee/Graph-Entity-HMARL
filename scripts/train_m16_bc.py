from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import json
from pathlib import Path
import re
import sys
from typing import Any

import torch
import torch.nn.functional as F

from cage4_eahmarl.envs.action_catalog import ActionCatalog
from cage4_eahmarl.envs.cage4_factory import Cage4EnvConfig, blue_agents, empty_messages, make_cage4_env
from cage4_eahmarl.envs.entity_interface import build_entity_observation
from cage4_eahmarl.envs.m16_options import (
    M16OptionTarget,
    fallback_option_target,
    is_evidence_supported_option_target,
    map_option_target_to_action,
    option_targets_from_catalog,
)
from cage4_eahmarl.models.m16_bc_policy import (
    M16BCPolicy,
    M16_INDEX_TO_OPTION,
    M16_OPTION_TO_INDEX,
    M16_OPTIONS,
    load_trace_examples,
    state_features_from_entity,
    target_features_from_option_target,
)
from cage4_eahmarl.training.logger import RunLogger
from cage4_eahmarl.training.metrics import EpisodeAccumulator, aggregate_episode_summaries


STATE_CONTEXT_BASE = "base"
STATE_CONTEXT_AGENT_TRIGGER_MEMORY = "agent_trigger_memory"
STATE_CONTEXT_CHOICES = [STATE_CONTEXT_BASE, STATE_CONTEXT_AGENT_TRIGGER_MEMORY]


def _read_trace_rows(paths: list[Path]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in paths:
        for line in path.read_text(encoding="utf-8").splitlines():
            if line.strip():
                rows.append(json.loads(line))
    return rows


def _agent_index(agent: str) -> int:
    match = re.search(r"_(\d+)$", agent)
    return int(match.group(1)) if match else 0


def _agent_feature(agent: str) -> float:
    return min(1.0, max(0.0, _agent_index(agent) / 4.0))


def _alerted_hosts_from_candidate_targets(row: dict[str, Any]) -> set[str]:
    alerted: set[str] = set()
    for candidate in row.get("candidate_targets", []):
        option_target = candidate.get("option_target", {})
        target_features = candidate.get("target_features") or []
        if option_target.get("target_kind") != "host":
            continue
        if len(target_features) > 4 and float(target_features[4]) > 0.5 and option_target.get("target_entity"):
            alerted.add(str(option_target["target_entity"]))
    return alerted


def _alerted_hosts_from_entity(entity_obs: Any) -> set[str]:
    return {
        host.host_id
        for host in entity_obs.hosts
        if host.exists and (host.malicious_process_alert or host.network_connection_alert)
    }




def _target_observation_state(
    entity_obs: Any,
    option_target: M16OptionTarget,
    selection: dict[str, Any] | None = None,
) -> dict[str, Any]:
    selection = selection or {}
    target_entity = option_target.target_entity or selection.get("trigger_budget_original_target")
    target_kind = option_target.target_kind or ("host" if target_entity else None)
    state: dict[str, Any] = {
        "target_kind": target_kind or "",
        "target_entity": str(target_entity or ""),
        "source_zone": option_target.source_zone or "",
        "target_zone": option_target.target_zone or "",
        "host_count": len(getattr(entity_obs, "hosts", [])),
        "alerted_host_count": len(_alerted_hosts_from_entity(entity_obs)),
    }

    if target_kind == "host" and target_entity:
        host = next((item for item in entity_obs.hosts if item.host_id == target_entity), None)
        state.update(
            {
                "target_known": host is not None,
                "target_exists": bool(host.exists) if host is not None else False,
                "target_subnet": host.subnet_id if host is not None else "",
                "malicious_process_alert": bool(host.malicious_process_alert) if host is not None else False,
                "network_connection_alert": bool(host.network_connection_alert) if host is not None else False,
                "host_alert": bool(host and (host.malicious_process_alert or host.network_connection_alert)),
            }
        )
        return state

    if option_target.source_zone or option_target.target_zone:
        query = (option_target.source_zone, option_target.target_zone)
        edge = next(
            (
                item
                for item in entity_obs.traffic_edges
                if query in {(item.src_subnet, item.dst_subnet), (item.dst_subnet, item.src_subnet)}
            ),
            None,
        )
        state.update(
            {
                "edge_known": edge is not None,
                "edge_src_subnet": edge.src_subnet if edge is not None else "",
                "edge_dst_subnet": edge.dst_subnet if edge is not None else "",
                "intended_allowed": bool(edge.intended_allowed) if edge is not None else False,
                "currently_blocked": bool(edge.currently_blocked) if edge is not None else False,
                "mission_critical": bool(edge.mission_critical) if edge is not None else False,
                "blockable_noncritical_edge": bool(
                    edge and (not edge.mission_critical) and (not edge.intended_allowed) and (not edge.currently_blocked)
                ),
                "mission_repair_edge": bool(
                    edge and edge.mission_critical and edge.intended_allowed and edge.currently_blocked
                ),
            }
        )
        return state

    state["target_known"] = False
    return state





def _observation_delta(pre_state: dict[str, Any], post_state: dict[str, Any]) -> dict[str, Any]:
    delta: dict[str, Any] = {
        "pre": pre_state,
        "post": post_state,
    }
    if "host_alert" in pre_state or "host_alert" in post_state:
        pre_alert = bool(pre_state.get("host_alert", False))
        post_alert = bool(post_state.get("host_alert", False))
        delta.update(
            {
                "host_alert_pre": pre_alert,
                "host_alert_post": post_alert,
                "host_alert_cleared": bool(pre_alert and not post_alert),
                "host_alert_appeared": bool((not pre_alert) and post_alert),
                "malicious_process_alert_cleared": bool(
                    pre_state.get("malicious_process_alert", False)
                    and not post_state.get("malicious_process_alert", False)
                ),
                "network_connection_alert_cleared": bool(
                    pre_state.get("network_connection_alert", False)
                    and not post_state.get("network_connection_alert", False)
                ),
            }
        )
    if "currently_blocked" in pre_state or "currently_blocked" in post_state:
        pre_blocked = bool(pre_state.get("currently_blocked", False))
        post_blocked = bool(post_state.get("currently_blocked", False))
        pre_blockable = bool(pre_state.get("blockable_noncritical_edge", False))
        post_blockable = bool(post_state.get("blockable_noncritical_edge", False))
        pre_repair = bool(pre_state.get("mission_repair_edge", False))
        post_repair = bool(post_state.get("mission_repair_edge", False))
        delta.update(
            {
                "edge_blocked_pre": pre_blocked,
                "edge_blocked_post": post_blocked,
                "edge_block_added": bool((not pre_blocked) and post_blocked),
                "edge_block_removed": bool(pre_blocked and not post_blocked),
                "blockable_noncritical_edge_pre": pre_blockable,
                "blockable_noncritical_edge_post": post_blockable,
                "blockable_noncritical_edge_resolved": bool(pre_blockable and not post_blockable),
                "mission_repair_edge_pre": pre_repair,
                "mission_repair_edge_post": post_repair,
                "mission_repair_edge_resolved": bool(pre_repair and not post_repair),
            }
        )
    return delta

def _micro_counterfactual_selection(
    selection: dict[str, Any],
    option_target: M16OptionTarget,
    *,
    reason: str,
) -> dict[str, Any]:
    output = {
        **selection,
        "trigger_budget_overridden": True,
        "trigger_budget_override_reason": reason,
        "trigger_budget_original_option": option_target.option,
        "micro_counterfactual_overridden": True,
        "micro_counterfactual_reason": reason,
        "micro_counterfactual_original_option": option_target.option,
    }
    if option_target.target_entity:
        output["trigger_budget_original_target"] = option_target.target_entity
        output["micro_counterfactual_original_target"] = option_target.target_entity
    if option_target.source_zone:
        output["trigger_budget_original_source_zone"] = option_target.source_zone
        output["micro_counterfactual_original_source_zone"] = option_target.source_zone
    if option_target.target_zone:
        output["trigger_budget_original_target_zone"] = option_target.target_zone
        output["micro_counterfactual_original_target_zone"] = option_target.target_zone
    return output

def _memory_context_features(
    agent: str,
    alerted_hosts: set[str],
    alert_counts: dict[str, Counter[str]],
    restored_after_alert: set[tuple[str, str]],
) -> list[float]:
    counts = alert_counts[agent]
    max_alert_count = max(counts.values()) if counts else 0
    removal_ready_count = sum(int(count >= 2) for count in counts.values())
    pending_restore_count = sum(
        1
        for host_id, count in counts.items()
        if count >= 2 and host_id not in alerted_hosts and (agent, host_id) not in restored_after_alert
    )
    return [
        _agent_feature(agent),
        min(1.0, max_alert_count / 4.0),
        min(1.0, removal_ready_count / 4.0),
        min(1.0, pending_restore_count / 4.0),
        min(1.0, len(alerted_hosts) / 4.0),
    ]


def _state_features_from_trace_rows(rows: list[dict[str, Any]], mode: str) -> list[list[float]]:
    features: list[list[float]] = []
    alert_counts: dict[str, Counter[str]] = defaultdict(Counter)
    restored_after_alert: set[tuple[str, str]] = set()
    current_episode: int | None = None
    for row in rows:
        episode = int(row.get("episode", 0))
        if current_episode is None or episode != current_episode:
            alert_counts.clear()
            restored_after_alert.clear()
            current_episode = episode
        state_features = list(row.get("state_features") or [])
        if mode == STATE_CONTEXT_BASE:
            features.append(state_features)
            continue
        if mode != STATE_CONTEXT_AGENT_TRIGGER_MEMORY:
            raise ValueError(f"Unsupported state context mode: {mode}")
        agent = str(row.get("agent", "blue_agent_0"))
        alerted_hosts = _alerted_hosts_from_candidate_targets(row)
        for host_id in alerted_hosts:
            alert_counts[agent][host_id] += 1
            restored_after_alert.discard((agent, host_id))
        features.append(
            state_features
            + _memory_context_features(agent, alerted_hosts, alert_counts, restored_after_alert)
        )
        option_target = row.get("option_target", {})
        if option_target.get("option") == "RestoreCompromisedHost" and option_target.get("target_entity"):
            restored_after_alert.add((agent, str(option_target["target_entity"])))
    return features


def _option_weights(option_indices: torch.Tensor, mode: str) -> torch.Tensor | None:
    if mode == "none":
        return None
    counts = Counter(int(idx) for idx in option_indices.tolist())
    if mode == "inverse_frequency":
        exponent = 1.0
    elif mode == "sqrt_inverse_frequency":
        exponent = 0.5
    else:
        raise ValueError(f"Unsupported option weighting mode: {mode}")
    weights = torch.ones(len(M16_OPTIONS), dtype=torch.float32)
    for idx in range(len(M16_OPTIONS)):
        count = counts.get(idx, 0)
        weights[idx] = 0.0 if count == 0 else float(count) ** (-exponent)
    nonzero = weights[weights > 0]
    if len(nonzero):
        weights = weights / nonzero.mean()
    return weights


def _iter_batches(
    option_indices: torch.Tensor,
    *,
    batch_size: int,
    balanced_batches: bool,
    generator: torch.Generator,
):
    n = int(option_indices.numel())
    if n == 0:
        return
    if batch_size <= 0 or batch_size >= n:
        yield torch.arange(n, dtype=torch.long)
        return
    if not balanced_batches:
        order = torch.randperm(n, generator=generator)
        for start in range(0, n, batch_size):
            yield order[start : start + batch_size]
        return

    groups = [torch.nonzero(option_indices == idx, as_tuple=False).flatten() for idx in range(len(M16_OPTIONS))]
    groups = [group for group in groups if int(group.numel()) > 0]
    steps = max(1, (n + batch_size - 1) // batch_size)
    per_group = max(1, batch_size // max(1, len(groups)))
    for _ in range(steps):
        pieces = []
        for group in groups:
            picked = torch.randint(int(group.numel()), (per_group,), generator=generator)
            pieces.append(group[picked])
        batch = torch.cat(pieces) if pieces else torch.randint(n, (batch_size,), generator=generator)
        if int(batch.numel()) < batch_size:
            extra = torch.randint(n, (batch_size - int(batch.numel()),), generator=generator)
            batch = torch.cat([batch, extra])
        if int(batch.numel()) > batch_size:
            keep = torch.randperm(int(batch.numel()), generator=generator)[:batch_size]
            batch = batch[keep]
        yield batch


def _candidate_target_loss(
    model: M16BCPolicy,
    state_batch: torch.Tensor,
    rows: list[dict[str, Any]],
    *,
    candidate_scope: str,
) -> tuple[torch.Tensor, int, int]:
    losses: list[torch.Tensor] = []
    skipped = 0
    for row_index, row in enumerate(rows):
        features: list[list[float]] = []
        selected_index: int | None = None
        for candidate in row.get("candidate_targets", []):
            if candidate_scope in {"same_option", "safe_same_option"} and not candidate.get("is_same_option"):
                continue
            if candidate_scope == "safe_same_option" and not candidate.get("safe_by_m16_shield", False):
                continue
            if candidate.get("is_selected"):
                selected_index = len(features)
            features.append(candidate["target_features"])
        if selected_index is None or len(features) < 2:
            skipped += 1
            continue
        target_features = torch.tensor([features], dtype=torch.float32)
        scores = model.target_scores(state_batch[row_index : row_index + 1], target_features)
        label = torch.tensor([selected_index], dtype=torch.long)
        losses.append(F.cross_entropy(scores, label))
    if not losses:
        return state_batch.new_tensor(0.0), 0, skipped
    return torch.stack(losses).mean(), len(losses), skipped


def _train_model(
    trace_paths: list[Path],
    *,
    epochs: int,
    lr: float,
    hidden_dim: int,
    option_weighting: str,
    target_loss_coef: float,
    candidate_target_loss: str,
    candidate_scope: str,
    batch_size: int,
    balanced_batches: bool,
    state_context_mode: str,
    seed: int,
) -> tuple[M16BCPolicy, dict[str, Any]]:
    rows = _read_trace_rows(trace_paths)
    if not rows:
        raise ValueError("No trace rows provided")
    examples = []
    for path in trace_paths:
        examples.extend(load_trace_examples(path))
    if len(examples) != len(rows):
        raise ValueError(f"Trace row/example mismatch: rows={len(rows)}, examples={len(examples)}")
    state_feature_rows = _state_features_from_trace_rows(rows, state_context_mode)
    state = torch.tensor(state_feature_rows, dtype=torch.float32)
    option_y = torch.tensor([item.option_index for item in examples], dtype=torch.long)
    target_x = torch.tensor([item.target_features for item in examples], dtype=torch.float32)
    torch.manual_seed(seed)
    model = M16BCPolicy(state_dim=state.shape[1], hidden_dim=hidden_dim)
    optimizer = torch.optim.Adam(model.parameters(), lr=lr)
    option_weights = _option_weights(option_y, option_weighting)
    generator = torch.Generator().manual_seed(seed)

    final_losses: dict[str, float] = {}
    for _ in range(epochs):
        totals = Counter()
        for batch_idx in _iter_batches(
            option_y,
            batch_size=batch_size,
            balanced_batches=balanced_batches,
            generator=generator,
        ):
            optimizer.zero_grad()
            state_batch = state[batch_idx]
            option_batch = option_y[batch_idx]
            option_logits = model.option_logits(state_batch)
            option_loss = F.cross_entropy(option_logits, option_batch, weight=option_weights)
            if candidate_target_loss == "candidate_ce":
                batch_rows = [rows[int(idx)] for idx in batch_idx.tolist()]
                target_loss, target_used, target_skipped = _candidate_target_loss(
                    model,
                    state_batch,
                    batch_rows,
                    candidate_scope=candidate_scope,
                )
            elif candidate_target_loss == "positive":
                target_score = model.target_scores(state_batch, target_x[batch_idx])
                target_loss = F.softplus(-target_score).mean()
                target_used = int(batch_idx.numel())
                target_skipped = 0
            else:
                raise ValueError(f"Unsupported candidate target loss: {candidate_target_loss}")
            loss = option_loss + target_loss_coef * target_loss
            loss.backward()
            optimizer.step()
            batch_count = int(batch_idx.numel())
            totals["batches"] += 1
            totals["samples"] += batch_count
            totals["loss"] += float(loss.detach())
            totals["option_loss"] += float(option_loss.detach())
            totals["target_loss"] += float(target_loss.detach())
            totals["target_used"] += target_used
            totals["target_skipped"] += target_skipped
        denom = max(1, int(totals["batches"]))
        final_losses = {
            "loss": float(totals["loss"] / denom),
            "option_loss": float(totals["option_loss"] / denom),
            "target_loss": float(totals["target_loss"] / denom),
            "target_rank_rows_used_last_epoch": int(totals["target_used"]),
            "target_rank_rows_skipped_last_epoch": int(totals["target_skipped"]),
        }

    with torch.no_grad():
        pred = model.option_logits(state).argmax(dim=-1)
    option_counts = Counter(M16_INDEX_TO_OPTION[int(idx)] for idx in option_y.tolist())
    pred_counts = Counter(M16_INDEX_TO_OPTION[int(idx)] for idx in pred.tolist())
    metadata = {
        "trace_paths": [str(path) for path in trace_paths],
        "trace_rows": len(rows),
        "epochs": epochs,
        "lr": lr,
        "hidden_dim": hidden_dim,
        "option_weighting": option_weighting,
        "target_loss_coef": target_loss_coef,
        "candidate_target_loss": candidate_target_loss,
        "candidate_scope": candidate_scope,
        "batch_size": batch_size,
        "balanced_batches": balanced_batches,
        "state_context_mode": state_context_mode,
        "state_dim": int(state.shape[1]),
        "train_option_accuracy": float((pred == option_y).float().mean().item()),
        "train_option_distribution": dict(option_counts),
        "train_predicted_option_distribution": dict(pred_counts),
        **final_losses,
    }
    return model, metadata

def _select_option_target(
    model: M16BCPolicy,
    agent: str,
    catalog: ActionCatalog,
    entity_obs: Any,
    *,
    state_features: list[float],
    min_option_prob: float,
    option_trigger_mode: str,
    evidence_bonus: float,
    no_evidence_penalty: float,
    investigate_no_alert_penalty: float,
) -> tuple[M16OptionTarget, dict[str, Any]]:
    state = torch.tensor([state_features], dtype=torch.float32)
    with torch.no_grad():
        logits = model.option_logits(state)[0]
    candidates = option_targets_from_catalog(agent, catalog)
    investigate_requires_alert = option_trigger_mode in {"strict_evidence", "soft_evidence"}
    evidence_rows = [
        (
            candidate,
            *is_evidence_supported_option_target(
                candidate,
                entity_obs=entity_obs,
                investigate_requires_alert=investigate_requires_alert,
            ),
        )
        for candidate in candidates
    ]
    evidence_support = {candidate: (supported, reason) for candidate, supported, reason in evidence_rows}
    raw_option_idx = int(torch.argmax(logits).item())
    option_bias = torch.zeros_like(logits)
    if option_trigger_mode == "soft_evidence":
        for option_name, idx in M16_OPTION_TO_INDEX.items():
            option_rows = [
                (candidate, supported, reason)
                for candidate, supported, reason in evidence_rows
                if candidate.option == option_name
            ]
            if not option_rows:
                option_bias[idx] = -no_evidence_penalty
                continue
            if option_name in {"MonitorLocal", "StabilizeSleep"}:
                option_bias[idx] = 0.0
            elif any(supported for _, supported, _ in option_rows):
                option_bias[idx] = evidence_bonus
            elif option_name == "InvestigateHost" and all(reason == "no_host_alert" for _, _, reason in option_rows):
                option_bias[idx] = -investigate_no_alert_penalty
            else:
                option_bias[idx] = -no_evidence_penalty
    adjusted_logits = logits + option_bias
    probs = torch.softmax(adjusted_logits, dim=-1)
    raw_probs = torch.softmax(logits, dim=-1)
    option_idx = int(torch.argmax(adjusted_logits).item())
    option = M16_INDEX_TO_OPTION[option_idx]
    option_prob = float(probs[option_idx].item())
    if option_trigger_mode in {"evidence", "strict_evidence"}:
        evidence_candidates = [candidate for candidate, supported, _ in evidence_rows if supported]
        option_candidates = [candidate for candidate in evidence_candidates if candidate.option == option]
        if option_prob < min_option_prob or not option_candidates:
            option_candidates = evidence_candidates or candidates
    elif option_trigger_mode in {"none", "soft_evidence"}:
        option_candidates = [candidate for candidate in candidates if candidate.option == option]
        if option_prob < min_option_prob or not option_candidates:
            option_candidates = candidates
    else:
        raise ValueError(f"Unsupported option trigger mode: {option_trigger_mode}")
    target_features = torch.tensor(
        [[target_features_from_option_target(candidate, entity_obs) for candidate in option_candidates]],
        dtype=torch.float32,
    )
    with torch.no_grad():
        scores = model.target_scores(state, target_features)[0]
    raw_scores = scores.clone()
    if option_trigger_mode == "soft_evidence":
        biases = []
        for candidate in option_candidates:
            supported, reason = evidence_support.get(candidate, (False, "not_in_evidence_rows"))
            if supported:
                biases.append(evidence_bonus)
            elif candidate.option == "InvestigateHost" and reason == "no_host_alert":
                biases.append(-investigate_no_alert_penalty)
            else:
                biases.append(-no_evidence_penalty)
        bias_tensor = torch.tensor(biases, dtype=scores.dtype)
        scores = scores + bias_tensor
    else:
        bias_tensor = torch.zeros_like(scores)
    target_idx = int(torch.argmax(scores).item())
    raw_target_idx = int(torch.argmax(raw_scores).item())
    selected = option_candidates[target_idx]
    selected_supported, selected_evidence_reason = evidence_support.get(selected, (False, "not_in_evidence_rows"))
    return selected, {
        "option": option,
        "option_prob": option_prob,
        "raw_option": M16_INDEX_TO_OPTION[raw_option_idx],
        "raw_option_prob": float(raw_probs[raw_option_idx].item()),
        "selected_option_raw_prob": float(raw_probs[option_idx].item()),
        "selected_option_evidence_bias": float(option_bias[option_idx].item()),
        "raw_option_changed_by_evidence": raw_option_idx != option_idx,
        "option_probs": {name: float(probs[idx].item()) for name, idx in M16_OPTION_TO_INDEX.items()},
        "raw_option_probs": {name: float(raw_probs[idx].item()) for name, idx in M16_OPTION_TO_INDEX.items()},
        "option_evidence_biases": {name: float(option_bias[idx].item()) for name, idx in M16_OPTION_TO_INDEX.items()},
        "candidate_count": len(candidates),
        "option_candidate_count": len(option_candidates),
        "evidence_supported_candidate_count": sum(int(supported) for _, supported, _ in evidence_rows),
        "option_trigger_mode": option_trigger_mode,
        "selected_evidence_supported": selected_supported,
        "selected_evidence_reason": selected_evidence_reason,
        "selected_target_score": float(scores[target_idx].item()),
        "selected_raw_target_score": float(raw_scores[target_idx].item()),
        "selected_evidence_bias": float(bias_tensor[target_idx].item()),
        "raw_target_rank_changed_by_evidence": raw_target_idx != target_idx,
    }


def _evaluate(
    model: M16BCPolicy,
    logger: RunLogger,
    args: argparse.Namespace,
) -> dict[str, Any]:
    env = make_cage4_env(
        Cage4EnvConfig(
            cage4_root=Path(args.cage4_root),
            steps=args.eval_steps,
            pad_spaces=not args.no_pad_spaces,
        )
    )
    agents = blue_agents(env)
    summaries: list[dict[str, Any]] = []
    option_counts: Counter[str] = Counter()
    action_counts: Counter[str] = Counter()
    shield_counts: Counter[str] = Counter()
    evidence_counts: Counter[str] = Counter()
    option_bias_change_count = 0
    target_bias_change_count = 0
    trigger_budget_override_count = 0
    micro_counterfactual_override_count = 0
    total_selection_count = 0
    alert_counts: dict[str, Counter[str]] = defaultdict(Counter)
    no_alert_investigate_counts: dict[str, Counter[str]] = defaultdict(Counter)
    alert_remediation_counts: dict[str, Counter[str]] = defaultdict(Counter)
    restored_after_alert: set[tuple[str, str]] = set()

    for episode in range(args.eval_episodes):
        obs, info = env.reset(seed=args.seed + episode)
        alert_counts.clear()
        no_alert_investigate_counts.clear()
        alert_remediation_counts.clear()
        restored_after_alert.clear()
        acc = EpisodeAccumulator(episode)
        for step in range(args.eval_steps):
            catalog = ActionCatalog.from_env(env, agents)
            masks = {agent: list(env.action_mask(agent)) for agent in agents}
            action_indices: dict[str, int] = {}
            structured = {}
            mapped_rows: dict[str, Any] = {}
            pre_observation_states: dict[str, dict[str, Any]] = {}
            no_alert_investigate_count = 0
            for agent in agents:
                entity_obs = build_entity_observation(
                    env,
                    agent,
                    obs[agent],
                    preference_mode=args.preference_mode,
                )
                state_features = state_features_from_entity(entity_obs)
                if args.state_context_mode == STATE_CONTEXT_AGENT_TRIGGER_MEMORY:
                    alerted_hosts = _alerted_hosts_from_entity(entity_obs)
                    for host_id in alerted_hosts:
                        alert_counts[agent][host_id] += 1
                        restored_after_alert.discard((agent, host_id))
                    state_features = state_features + _memory_context_features(
                        agent,
                        alerted_hosts,
                        alert_counts,
                        restored_after_alert,
                    )
                elif args.state_context_mode != STATE_CONTEXT_BASE:
                    raise ValueError(f"Unsupported state context mode: {args.state_context_mode}")
                option_target, selection = _select_option_target(
                    model,
                    agent,
                    catalog,
                    entity_obs,
                    state_features=state_features,
                    min_option_prob=args.min_option_prob,
                    option_trigger_mode=args.option_trigger_mode,
                    evidence_bonus=args.evidence_bonus,
                    no_evidence_penalty=args.no_evidence_penalty,
                    investigate_no_alert_penalty=args.investigate_no_alert_penalty,
                )
                if (
                    args.max_no_alert_investigate_per_step >= 0
                    and option_target.option == "InvestigateHost"
                    and selection.get("selected_evidence_reason") == "no_host_alert"
                ):
                    if no_alert_investigate_count >= args.max_no_alert_investigate_per_step:
                        option_target = fallback_option_target(agent, catalog, masks[agent])
                        selection = {
                            **selection,
                            "trigger_budget_overridden": True,
                            "trigger_budget_override_reason": "max_no_alert_investigate_per_step",
                            "trigger_budget_original_option": "InvestigateHost",
                        }
                        trigger_budget_override_count += 1
                    else:
                        no_alert_investigate_count += 1
                if (
                    args.max_no_alert_investigate_per_target >= 0
                    and option_target.option == "InvestigateHost"
                    and option_target.target_entity
                    and selection.get("selected_evidence_reason") == "no_host_alert"
                ):
                    target_entity = str(option_target.target_entity)
                    if no_alert_investigate_counts[agent][target_entity] >= args.max_no_alert_investigate_per_target:
                        option_target = fallback_option_target(agent, catalog, masks[agent])
                        selection = {
                            **selection,
                            "trigger_budget_overridden": True,
                            "trigger_budget_override_reason": "max_no_alert_investigate_per_target",
                            "trigger_budget_original_option": "InvestigateHost",
                            "trigger_budget_original_target": target_entity,
                        }
                        trigger_budget_override_count += 1
                    else:
                        no_alert_investigate_counts[agent][target_entity] += 1
                if (
                    args.force_no_alert_investigate_to_monitor
                    and option_target.option == "InvestigateHost"
                    and selection.get("selected_evidence_reason") == "no_host_alert"
                ):
                    selection = _micro_counterfactual_selection(
                        selection,
                        option_target,
                        reason="force_no_alert_investigate_to_monitor",
                    )
                    option_target = fallback_option_target(agent, catalog, masks[agent])
                    trigger_budget_override_count += 1
                    micro_counterfactual_override_count += 1
                if (
                    args.max_alert_remediation_per_target >= 0
                    and option_target.option in {"RemoveUserCompromise", "RestoreCompromisedHost"}
                    and option_target.target_entity
                    and selection.get("selected_evidence_reason") == "host_alert"
                ):
                    target_entity = str(option_target.target_entity)
                    if alert_remediation_counts[agent][target_entity] >= args.max_alert_remediation_per_target:
                        selection = _micro_counterfactual_selection(
                            selection,
                            option_target,
                            reason="max_alert_remediation_per_target",
                        )
                        option_target = fallback_option_target(agent, catalog, masks[agent])
                        trigger_budget_override_count += 1
                        micro_counterfactual_override_count += 1
                    else:
                        alert_remediation_counts[agent][target_entity] += 1
                mapped = map_option_target_to_action(
                    agent,
                    option_target,
                    catalog,
                    masks[agent],
                    entity_obs=entity_obs,
                    apply_shield=not args.disable_shield,
                )
                action_indices[agent] = mapped.action_index
                structured[agent] = mapped.action
                if mapped.option_target.option == "RestoreCompromisedHost" and mapped.option_target.target_entity:
                    restored_after_alert.add((agent, mapped.option_target.target_entity))
                option_counts[mapped.option_target.option] += 1
                action_counts[mapped.action.action_type] += 1
                shield_counts[mapped.shield_reason] += 1
                evidence_counts[str(selection.get("selected_evidence_reason", "unknown"))] += 1
                option_bias_change_count += int(bool(selection.get("raw_option_changed_by_evidence", False)))
                target_bias_change_count += int(bool(selection.get("raw_target_rank_changed_by_evidence", False)))
                total_selection_count += 1
                mapped_row = {**mapped.to_dict(), "selection": selection}
                if args.log_observation_state or args.log_observation_delta:
                    pre_state = _target_observation_state(
                        entity_obs,
                        mapped.option_target,
                        selection,
                    )
                    mapped_row["observation_state"] = pre_state
                    pre_observation_states[agent] = pre_state
                mapped_rows[agent] = mapped_row
            next_obs, rewards, terminated, truncated, info = env.step(action_indices, messages=empty_messages(agents))
            if args.log_observation_delta:
                for agent in agents:
                    post_entity_obs = build_entity_observation(
                        env,
                        agent,
                        next_obs[agent],
                        preference_mode=args.preference_mode,
                    )
                    mapped_row = mapped_rows[agent]
                    post_state = _target_observation_state(
                        post_entity_obs,
                        M16OptionTarget(**mapped_row["option_target"]),
                        mapped_row.get("selection") or {},
                    )
                    mapped_row["post_observation_state"] = post_state
                    mapped_row["observation_delta"] = _observation_delta(
                        pre_observation_states.get(agent, {}),
                        post_state,
                    )
            logger.log_action_selection(
                {
                    "episode": episode,
                    "step": step,
                    "policy": "m16_bc",
                    "mapped_actions": mapped_rows,
                    "executed_indices": action_indices,
                }
            )
            obs = next_obs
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
        summaries.append(acc.summary())

    aggregate = aggregate_episode_summaries(summaries)
    aggregate["option_distribution"] = dict(option_counts)
    aggregate["selected_action_type_distribution"] = dict(action_counts)
    aggregate["shield_reason_distribution"] = dict(shield_counts)
    aggregate["evidence_reason_distribution"] = dict(evidence_counts)
    aggregate["option_evidence_bias_changed_selection_rate"] = option_bias_change_count / max(1, total_selection_count)
    aggregate["target_evidence_bias_changed_selection_rate"] = target_bias_change_count / max(1, total_selection_count)
    aggregate["evidence_bias_changed_selection_rate"] = (
        (option_bias_change_count + target_bias_change_count) / max(1, total_selection_count)
    )
    aggregate["trigger_budget_override_count"] = trigger_budget_override_count
    aggregate["trigger_budget_override_rate"] = trigger_budget_override_count / max(1, total_selection_count)
    aggregate["micro_counterfactual_override_count"] = micro_counterfactual_override_count
    aggregate["micro_counterfactual_override_rate"] = micro_counterfactual_override_count / max(1, total_selection_count)
    aggregate["shield_intervention_count"] = sum(count for reason, count in shield_counts.items() if reason != "allowed")
    total_options = sum(option_counts.values())
    aggregate["investigate_option_rate"] = option_counts["InvestigateHost"] / max(1, total_options)
    aggregate["option_collapse_flag"] = aggregate["investigate_option_rate"] >= args.collapse_rate_threshold
    logger.write_metrics(summaries)
    return aggregate


def main() -> None:
    parser = argparse.ArgumentParser(description="Train and evaluate minimal M16 BC policy.")
    parser.add_argument("--trace", action="append", required=True, help="Path to m16_option_trace.jsonl")
    parser.add_argument("--epochs", type=int, default=50)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--hidden-dim", type=int, default=64)
    parser.add_argument("--option-weighting", choices=["none", "inverse_frequency", "sqrt_inverse_frequency"], default="inverse_frequency")
    parser.add_argument("--target-loss-coef", type=float, default=0.1)
    parser.add_argument("--candidate-target-loss", choices=["positive", "candidate_ce"], default="positive")
    parser.add_argument("--candidate-scope", choices=["all", "same_option", "safe_same_option"], default="same_option")
    parser.add_argument("--batch-size", type=int, default=0)
    parser.add_argument("--balanced-batches", action="store_true")
    parser.add_argument("--state-context-mode", choices=STATE_CONTEXT_CHOICES, default=STATE_CONTEXT_BASE)
    parser.add_argument("--eval-checkpoint", type=Path, default=None)
    parser.add_argument("--eval-episodes", type=int, default=2)
    parser.add_argument("--eval-steps", type=int, default=500)
    parser.add_argument("--seed", type=int, default=1620)
    parser.add_argument("--cage4-root", default="/home/waylandlee/cc4")
    parser.add_argument("--preference-mode", default="static")
    parser.add_argument("--out-dir", default="/home/waylandlee/research-proposal/cage4-eahmarl/runs")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--no-pad-spaces", action="store_true")
    parser.add_argument("--disable-shield", action="store_true")
    parser.add_argument("--min-option-prob", type=float, default=0.0)
    parser.add_argument("--option-trigger-mode", choices=["none", "evidence", "strict_evidence", "soft_evidence"], default="none")
    parser.add_argument("--evidence-bonus", type=float, default=0.25)
    parser.add_argument("--no-evidence-penalty", type=float, default=1.0)
    parser.add_argument("--investigate-no-alert-penalty", type=float, default=0.25)
    parser.add_argument("--max-no-alert-investigate-per-step", type=int, default=-1)
    parser.add_argument("--max-no-alert-investigate-per-target", type=int, default=-1)
    parser.add_argument("--log-observation-state", action="store_true")
    parser.add_argument("--log-observation-delta", action="store_true")
    parser.add_argument("--force-no-alert-investigate-to-monitor", action="store_true")
    parser.add_argument("--max-alert-remediation-per-target", type=int, default=-1)
    parser.add_argument("--collapse-rate-threshold", type=float, default=0.95)
    args = parser.parse_args()

    run_id = args.run_id or f"m16_bc_{args.eval_episodes}x{args.eval_steps}_seed{args.seed}"
    logger = RunLogger(args.out_dir, run_id=run_id, overwrite=args.overwrite)
    config = {
        **vars(args),
        "eval_checkpoint": str(args.eval_checkpoint) if args.eval_checkpoint is not None else None,
        "run_type": "m16_bc_train_eval",
        "algorithm": "m16_bc_option_target",
        "tag": "m16_stage3_bc",
        "ablation": f"m16_stage3_bc_{args.option_weighting}",
        "eval_scenario": "default_eval",
        "train_seed": "trace",
        "eval_seed": args.seed,
        "pad_spaces": not args.no_pad_spaces,
    }
    logger.write_config(config)
    logger.mark_running(command=" ".join(sys.argv), config=config)
    logger.install_exception_hook()

    trace_paths = [Path(item) for item in args.trace]
    checkpoint_path = logger.run_dir / "checkpoint.pt"
    if args.eval_checkpoint is not None:
        model = M16BCPolicy.load_checkpoint(args.eval_checkpoint)
        train_metadata = {
            "eval_checkpoint": str(args.eval_checkpoint),
            "eval_checkpoint_mode": True,
            "state_dim": model.state_dim,
            "hidden_dim": model.hidden_dim,
            "target_dim": model.target_dim,
        }
    else:
        model, train_metadata = _train_model(
            trace_paths,
            epochs=args.epochs,
            lr=args.lr,
            hidden_dim=args.hidden_dim,
            option_weighting=args.option_weighting,
            target_loss_coef=args.target_loss_coef,
            candidate_target_loss=args.candidate_target_loss,
            candidate_scope=args.candidate_scope,
            batch_size=args.batch_size,
            balanced_batches=args.balanced_batches,
            state_context_mode=args.state_context_mode,
            seed=args.seed,
        )
        model.save_checkpoint(checkpoint_path, metadata=train_metadata)
    eval_summary = _evaluate(model, logger, args)
    summary = {**train_metadata, **eval_summary}
    (logger.run_dir / "m16_bc_summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    logger.write_summary(
        "M16 BC warm-start",
        summary,
        notes=(
            "M16-3 trains a minimal option selector plus target ranker from heuristic option traces. "
            "This is a low-cost BC gate, not MAPPO or official-style confirmation."
        ),
    )
    logger.mark_completed({"checkpoint_exists": checkpoint_path.exists()})
    print(f"run_dir={logger.run_dir}")
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
