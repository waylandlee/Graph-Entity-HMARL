from __future__ import annotations

from typing import Any


def top_relation_explanations(
    agent_context: dict[str, Any],
    *,
    limit: int = 5,
) -> list[dict[str, Any]]:
    explanations = relation_risk_explanations(agent_context)
    return explanations[: max(0, int(limit))]


def relation_risk_explanations(agent_context: dict[str, Any]) -> list[dict[str, Any]]:
    """Rank hetero graph relations without feeding the score back into the policy."""
    edge_metadata = agent_context.get("edge_metadata")
    if not isinstance(edge_metadata, list):
        return []
    subnet_priorities = agent_context.get("subnet_mission_priority")
    if not isinstance(subnet_priorities, dict):
        subnet_priorities = {}

    explanations: list[dict[str, Any]] = []
    for edge in edge_metadata:
        if not isinstance(edge, dict):
            continue
        relation_type = str(edge.get("relation_type", ""))
        if relation_type == "self":
            continue
        score, reasons = _relation_score(edge, subnet_priorities)
        if score <= 0.0:
            continue
        explanations.append(
            {
                "relation_type": relation_type,
                "source": edge.get("source", ""),
                "target": edge.get("target", ""),
                "score": round(float(score), 6),
                "reasons": reasons,
            }
        )
    explanations.sort(key=lambda item: (-float(item["score"]), str(item["relation_type"]), str(item["source"]), str(item["target"])))
    return explanations


def _relation_score(edge: dict[str, Any], subnet_priorities: dict[str, Any]) -> tuple[float, list[str]]:
    relation_type = str(edge.get("relation_type", ""))
    dynamic = float(edge.get("dynamic", 0.0) or 0.0)
    critical = float(edge.get("critical", 0.0) or 0.0)
    src_priority = _subnet_priority(edge.get("source", ""), subnet_priorities)
    dst_priority = _subnet_priority(edge.get("target", ""), subnet_priorities)
    priority = max(src_priority, dst_priority)
    reasons: list[str] = []

    if relation_type == "host_subnet":
        score = dynamic + 0.25 * priority
        if dynamic > 0.0:
            reasons.append("host_alert_signal")
        if priority > 0.0:
            reasons.append("host_in_mission_context")
        return score, reasons

    if relation_type == "subnet_traffic":
        blocked = float(edge.get("currently_blocked", dynamic) or 0.0)
        intended_allowed = bool(edge.get("intended_allowed", True))
        score = 2.0 * critical + blocked + priority + (0.25 if not intended_allowed else 0.0)
        if critical > 0.0:
            reasons.append("mission_critical_traffic")
        if blocked > 0.0:
            reasons.append("currently_blocked")
        if not intended_allowed:
            reasons.append("policy_disallows_traffic")
        if priority > 0.0:
            reasons.append("traffic_touches_prioritized_subnet")
        return score, reasons

    if relation_type == "agent_subnet":
        owned = 1.0 if bool(edge.get("owned_by_agent", dynamic > 0.0)) else 0.0
        score = owned + 0.5 * priority
        if owned > 0.0:
            reasons.append("agent_responsibility")
        if priority > 0.0:
            reasons.append("responsibility_on_prioritized_subnet")
        return score, reasons

    if relation_type == "mission_subnet":
        score = 1.5 * max(priority, critical, dynamic)
        if score > 0.0:
            reasons.append("mission_priority_relation")
        return score, reasons

    return 0.0, reasons


def _subnet_priority(node_id: Any, subnet_priorities: dict[str, Any]) -> float:
    value = str(node_id)
    if not value.startswith("subnet:"):
        return 0.0
    subnet_id = value.split(":", 1)[1]
    return float(subnet_priorities.get(subnet_id, 0.0) or 0.0)
