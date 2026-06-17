from __future__ import annotations

from typing import Any

import numpy as np
import torch

from cage4_eahmarl.envs.hetero_risk import relation_risk_explanations
from cage4_eahmarl.models.hierarchical_policy import INTENTS
from cage4_eahmarl.training.intent_selection import AGENT_RESPONSIBILITY_ORDER


def relation_intent_gate(
    agent_context: dict[str, Any] | None,
    *,
    agent: str,
    coef: float = 0.0,
    trigger_mode: str = "metadata",
) -> dict[str, Any]:
    """Build a conservative Stage 5 relation-to-intent bias.

    The gate is deliberately metadata-only and defaults to zero. It constrains
    each relation family to the intents allowed by the Hetero v2 plan.
    """
    bias = np.zeros(len(INTENTS), dtype=np.float32)
    coef = float(coef)
    if coef <= 0.0 or not isinstance(agent_context, dict):
        return _details(bias, coef, active=False, reasons=[], trigger_mode=trigger_mode)

    trigger_mode = str(trigger_mode or "metadata")
    if trigger_mode == "metadata":
        relation_scores = _relation_scores(agent_context)
        traffic = _traffic_gate(agent_context, evidence_only=False)
    elif trigger_mode == "evidence":
        relation_scores = _evidence_relation_scores(agent_context)
        traffic = _traffic_gate(agent_context, evidence_only=True)
    else:
        raise ValueError(f"unsupported relation intent gate trigger mode: {trigger_mode}")
    reasons: list[str] = []

    host_score = relation_scores.get("host_subnet", 0.0)
    if host_score > 0.0:
        _add(bias, "Investigate", 1.0 * host_score)
        _add(bias, "Recover", 0.5 * host_score)
        reasons.append("host_subnet->Investigate/Recover")

    mission_score = relation_scores.get("mission_subnet", 0.0)
    if mission_score > 0.0:
        _add(bias, "Stabilize", 1.0 * mission_score)
        if traffic["unsafe"] <= 0.0 and (trigger_mode == "metadata" or traffic["safe"] > 0.0):
            _add(bias, "ControlTraffic", 0.35 * mission_score)
        reasons.append("mission_subnet->Stabilize/ControlTraffic")

    agent_score = relation_scores.get("agent_subnet", 0.0)
    if agent_score > 0.0:
        for rank, intent in enumerate(AGENT_RESPONSIBILITY_ORDER.get(agent, INTENTS)[:2]):
            _add(bias, intent, (0.4 - 0.15 * rank) * agent_score)
        reasons.append("agent_subnet->responsibility_order")

    if traffic["safe"] > 0.0:
        _add(bias, "ControlTraffic", traffic["safe"])
        reasons.append("subnet_traffic->safe_ControlTraffic")
    if traffic["unsafe"] > 0.0:
        _add(bias, "ControlTraffic", -traffic["unsafe"])
        reasons.append("subnet_traffic->safety_suppress_ControlTraffic")

    bias = np.clip(bias * coef, -abs(coef), abs(coef)).astype(np.float32)
    return _details(
        bias,
        coef,
        active=bool(np.any(np.abs(bias) > 1e-8)),
        reasons=reasons,
        relation_scores=relation_scores,
        traffic_gate=traffic,
        trigger_mode=trigger_mode,
    )


def apply_relation_intent_gate(
    intent_logits: torch.Tensor,
    agent_context: dict[str, Any] | None,
    *,
    agent: str,
    coef: float = 0.0,
    margin_threshold: float = 0.0,
    trigger_mode: str = "metadata",
) -> tuple[torch.Tensor, dict[str, Any]]:
    details = relation_intent_gate(agent_context, agent=agent, coef=coef, trigger_mode=trigger_mode)
    margin_threshold = float(margin_threshold)
    margin = _intent_probability_margin(intent_logits)
    details["intent_margin"] = float(margin)
    details["margin_threshold"] = margin_threshold
    if margin_threshold > 0.0 and details.get("active", False) and margin > margin_threshold:
        zero_bias = np.zeros(len(INTENTS), dtype=np.float32)
        details = {
            **details,
            "active": False,
            "bias": [float(value) for value in zero_bias.tolist()],
            "suppressed_by_margin": True,
            "reasons": [*list(details.get("reasons", [])), "margin_gate_suppressed"],
        }
    else:
        details["suppressed_by_margin"] = False
    bias = torch.as_tensor(details["bias"], dtype=intent_logits.dtype, device=intent_logits.device)
    while bias.dim() < intent_logits.dim():
        bias = bias.unsqueeze(0)
    return intent_logits + bias, details


def _intent_probability_margin(intent_logits: torch.Tensor) -> float:
    probs = torch.softmax(intent_logits.detach().reshape(-1), dim=-1)
    if probs.numel() < 2:
        return 1.0
    top2 = torch.topk(probs, k=2).values
    return float((top2[0] - top2[1]).item())


def _relation_scores(agent_context: dict[str, Any]) -> dict[str, float]:
    scores: dict[str, float] = {}
    for explanation in relation_risk_explanations(agent_context):
        relation_type = str(explanation.get("relation_type", ""))
        score = min(1.0, float(explanation.get("score", 0.0) or 0.0) / 2.0)
        scores[relation_type] = max(scores.get(relation_type, 0.0), score)
    return scores


def _evidence_relation_scores(agent_context: dict[str, Any]) -> dict[str, float]:
    scores: dict[str, float] = {}
    node_metadata = agent_context.get("node_metadata_by_id")
    if not isinstance(node_metadata, dict):
        node_metadata = {}

    traffic_blocked_by_subnet: dict[str, float] = {}
    for relation in agent_context.get("traffic_relations") or []:
        if not isinstance(relation, dict) or not bool(relation.get("active", True)):
            continue
        if not bool(relation.get("currently_blocked", False)):
            continue
        for key in ("src_subnet", "dst_subnet"):
            subnet_id = str(relation.get(key, "") or "")
            if subnet_id:
                traffic_blocked_by_subnet[subnet_id] = 1.0

    subnet_dynamic: dict[str, float] = {}
    subnet_priority: dict[str, float] = {}
    for node_id, metadata in node_metadata.items():
        if not isinstance(metadata, dict) or str(metadata.get("node_type", "")) != "subnet":
            continue
        subnet_id = str(metadata.get("local_id", "") or str(node_id).split(":", 1)[-1])
        priority = float(metadata.get("mission_priority", 0.0) or 0.0)
        dynamic = (
            float(metadata.get("alert_count", 0.0) or 0.0)
            + float(metadata.get("blocked_mean", 0.0) or 0.0)
            + traffic_blocked_by_subnet.get(subnet_id, 0.0)
        )
        subnet_priority[subnet_id] = priority
        subnet_dynamic[subnet_id] = dynamic

    host_score = 0.0
    for metadata in node_metadata.values():
        if not isinstance(metadata, dict) or str(metadata.get("node_type", "")) != "host":
            continue
        host_score = max(host_score, float(metadata.get("alert_sum", 0.0) or 0.0))
    if host_score > 0.0:
        scores["host_subnet"] = min(1.0, host_score)

    mission_score = 0.0
    for subnet_id, dynamic in subnet_dynamic.items():
        if dynamic <= 0.0:
            continue
        mission_score = max(mission_score, min(1.0, subnet_priority.get(subnet_id, 0.0)))
    if mission_score > 0.0:
        scores["mission_subnet"] = mission_score

    responsible = set(str(value) for value in (agent_context.get("agent_responsible_subnets") or []))
    agent_score = 0.0
    for subnet_id in responsible:
        if subnet_dynamic.get(subnet_id, 0.0) <= 0.0:
            continue
        agent_score = max(agent_score, min(1.0, max(subnet_priority.get(subnet_id, 0.0), 0.5)))
    if agent_score > 0.0:
        scores["agent_subnet"] = agent_score
    return scores


def _traffic_gate(agent_context: dict[str, Any], *, evidence_only: bool = False) -> dict[str, float]:
    safe = 0.0
    unsafe = 0.0
    for relation in agent_context.get("traffic_relations") or []:
        if not isinstance(relation, dict) or not bool(relation.get("active", True)):
            continue
        priority = max(float(relation.get("src_priority", 0.0) or 0.0), float(relation.get("dst_priority", 0.0) or 0.0))
        critical = bool(relation.get("mission_critical", False)) or priority >= 0.75
        intended_allowed = bool(relation.get("intended_allowed", True))
        currently_blocked = bool(relation.get("currently_blocked", False))
        relation_strength = min(1.0, max(priority, 0.5 if currently_blocked else 0.0))
        if intended_allowed and currently_blocked:
            safe = max(safe, relation_strength)
        elif not evidence_only and not intended_allowed and not critical:
            safe = max(safe, max(relation_strength, 0.5))
        elif intended_allowed and critical and not currently_blocked:
            unsafe = max(unsafe, max(relation_strength, 0.5))
    return {"safe": float(safe), "unsafe": float(unsafe)}


def _add(bias: np.ndarray, intent: str, value: float) -> None:
    if intent in INTENTS:
        bias[INTENTS.index(intent)] += float(value)


def _details(
    bias: np.ndarray,
    coef: float,
    *,
    active: bool,
    reasons: list[str],
    relation_scores: dict[str, float] | None = None,
    traffic_gate: dict[str, float] | None = None,
    trigger_mode: str = "metadata",
) -> dict[str, Any]:
    return {
        "active": bool(active),
        "coef": float(coef),
        "trigger_mode": str(trigger_mode or "metadata"),
        "bias": [float(value) for value in bias.tolist()],
        "reasons": list(reasons),
        "relation_scores": dict(relation_scores or {}),
        "traffic_gate": dict(traffic_gate or {"safe": 0.0, "unsafe": 0.0}),
    }
