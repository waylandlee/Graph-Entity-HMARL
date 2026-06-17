from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import torch
from torch import nn

from cage4_eahmarl.envs.action_catalog import StructuredAction


ACTION_TYPES = [
    "Analyse",
    "Remove",
    "Restore",
    "DeployDecoy",
    "BlockTrafficZone",
    "AllowTrafficZone",
    "Monitor",
    "Sleep",
]
HEAD_TYPES = ["node", "edge", "global"]
ACTION_TYPE_INDEX = {value: index for index, value in enumerate(ACTION_TYPES)}
HEAD_TYPE_INDEX = {value: index for index, value in enumerate(HEAD_TYPES)}
NODE_DIM = 5
EDGE_DIM = 3
CONTEXT_DIM = 10
CANDIDATE_FEATURE_DIM = NODE_DIM * 4 + EDGE_DIM * 2 + CONTEXT_DIM + len(HEAD_TYPES) + len(ACTION_TYPES)
GRAPH_FEATURE_DIM = NODE_DIM + EDGE_DIM + 4


@dataclass(frozen=True)
class M15TensorSpec:
    candidate_feature_dim: int = CANDIDATE_FEATURE_DIM
    graph_feature_dim: int = GRAPH_FEATURE_DIM
    context_feature_dim: int = CONTEXT_DIM
    action_types: tuple[str, ...] = tuple(ACTION_TYPES)
    head_types: tuple[str, ...] = tuple(HEAD_TYPES)


class M15StructuredGraphActionPolicy(nn.Module):
    """Candidate scorer for M15 node/edge/global structured actions."""

    def __init__(
        self,
        candidate_feature_dim: int = CANDIDATE_FEATURE_DIM,
        graph_feature_dim: int = GRAPH_FEATURE_DIM,
        hidden_dim: int = 96,
    ) -> None:
        super().__init__()
        self.candidate_feature_dim = int(candidate_feature_dim)
        self.graph_feature_dim = int(graph_feature_dim)
        self.hidden_dim = int(hidden_dim)
        self.graph_encoder = nn.Sequential(
            nn.Linear(self.graph_feature_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
        )
        self.candidate_encoder = nn.Sequential(
            nn.Linear(self.candidate_feature_dim + hidden_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
        )
        self.action_score = nn.Linear(hidden_dim, 1)
        self.action_type_head = nn.Linear(hidden_dim, len(ACTION_TYPES))
        self.value_head = nn.Linear(hidden_dim, 1)

    def forward(
        self,
        candidate_features: torch.Tensor,
        graph_features: torch.Tensor,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        if candidate_features.dim() != 2:
            raise ValueError("candidate_features must be [num_candidates, feature_dim]")
        if graph_features.dim() == 1:
            graph_features = graph_features.unsqueeze(0)
        graph_h = self.graph_encoder(graph_features.float())
        if graph_h.shape[0] != 1:
            raise ValueError("M15 tiny policy expects one graph per action-selection call")
        expanded_graph = graph_h.expand(candidate_features.shape[0], -1)
        candidate_h = self.candidate_encoder(torch.cat([candidate_features.float(), expanded_graph], dim=-1))
        logits = self.action_score(candidate_h).squeeze(-1)
        value = self.value_head(graph_h).squeeze(-1).squeeze(0)
        return logits, value

    def action_type_logits(self, graph_features: torch.Tensor) -> torch.Tensor:
        if graph_features.dim() == 1:
            graph_features = graph_features.unsqueeze(0)
        graph_h = self.graph_encoder(graph_features.float())
        if graph_h.shape[0] != 1:
            raise ValueError("M15 tiny policy expects one graph per action-selection call")
        return self.action_type_head(graph_h).squeeze(0)


def build_m15_candidate_tensors(
    graph: dict[str, Any],
    candidates: list[StructuredAction],
    *,
    device: torch.device | str | None = None,
) -> tuple[torch.Tensor, torch.Tensor]:
    node_features = np.asarray(graph.get("node_features", []), dtype=np.float32).reshape(-1, NODE_DIM)
    edge_features = np.asarray(graph.get("edge_features", []), dtype=np.float32).reshape(-1, EDGE_DIM)
    node_ids = [str(item) for item in graph.get("node_ids", [])]
    edge_ids = [_edge_pair(item) for item in graph.get("edge_ids", [])]
    context = graph.get("agent_context", {}) if isinstance(graph.get("agent_context", {}), dict) else {}
    node_lookup = {node_id: node_features[index] for index, node_id in enumerate(node_ids)}
    edge_lookup = {
        (src, dst): edge_features[index]
        for index, (src, dst) in enumerate(edge_ids)
        if index < len(edge_features)
    }
    graph_feature = _graph_feature(node_features, edge_features, context)
    rows = [
        _candidate_feature(action, node_lookup, edge_lookup, node_features, edge_features, context)
        for action in candidates
    ]
    if not rows:
        rows = [np.zeros((CANDIDATE_FEATURE_DIM,), dtype=np.float32)]
    candidate_tensor = torch.as_tensor(np.stack(rows), dtype=torch.float32, device=device)
    graph_tensor = torch.as_tensor(graph_feature, dtype=torch.float32, device=device)
    return candidate_tensor, graph_tensor


def _candidate_feature(
    action: StructuredAction,
    node_lookup: dict[str, np.ndarray],
    edge_lookup: dict[tuple[str, str], np.ndarray],
    node_features: np.ndarray,
    edge_features: np.ndarray,
    context: dict[str, Any],
) -> np.ndarray:
    target_node = np.zeros((NODE_DIM,), dtype=np.float32)
    src_node = np.zeros((NODE_DIM,), dtype=np.float32)
    dst_node = np.zeros((NODE_DIM,), dtype=np.float32)
    graph_node = _mean_or_zero(node_features, NODE_DIM)
    edge_vec = np.zeros((EDGE_DIM,), dtype=np.float32)
    graph_edge = _mean_or_zero(edge_features, EDGE_DIM)
    head_one_hot = np.zeros((len(HEAD_TYPES),), dtype=np.float32)
    action_one_hot = np.zeros((len(ACTION_TYPES),), dtype=np.float32)
    if action.head_type in HEAD_TYPE_INDEX:
        head_one_hot[HEAD_TYPE_INDEX[action.head_type]] = 1.0
    if action.action_type in ACTION_TYPE_INDEX:
        action_one_hot[ACTION_TYPE_INDEX[action.action_type]] = 1.0
    if action.head_type == "node" and action.target_entity:
        target_node = node_lookup.get(f"host:{action.target_entity}", target_node)
    if action.head_type == "edge" and action.source_zone and action.target_zone:
        src_key = f"subnet:{action.source_zone}"
        dst_key = f"subnet:{action.target_zone}"
        src_node = node_lookup.get(src_key, src_node)
        dst_node = node_lookup.get(dst_key, dst_node)
        edge_vec = edge_lookup.get((src_key, dst_key), edge_lookup.get((dst_key, src_key), edge_vec))
    context_vec = _candidate_context_feature(action, context)
    return np.concatenate(
        [
            target_node,
            src_node,
            dst_node,
            graph_node,
            edge_vec,
            graph_edge,
            context_vec,
            head_one_hot,
            action_one_hot,
        ],
        dtype=np.float32,
    )


def _candidate_context_feature(action: StructuredAction, context: dict[str, Any]) -> np.ndarray:
    host_context = _host_context(action, context)
    traffic_context = _traffic_context(action, context)
    return np.asarray(
        [
            host_context["alert_norm"],
            host_context["malicious_alert"],
            host_context["network_alert"],
            host_context["subnet_priority"],
            host_context["responsible"],
            traffic_context["intended_allowed"],
            traffic_context["currently_blocked"],
            traffic_context["mission_critical"],
            traffic_context["repair_eligible"],
            traffic_context["block_eligible"],
        ],
        dtype=np.float32,
    )


def _host_context(action: StructuredAction, context: dict[str, Any]) -> dict[str, float]:
    if action.head_type != "node" or not action.target_entity:
        return {
            "alert_norm": 0.0,
            "malicious_alert": 0.0,
            "network_alert": 0.0,
            "subnet_priority": 0.0,
            "responsible": 0.0,
        }
    host_to_subnet = context.get("host_to_subnet", {}) if isinstance(context.get("host_to_subnet", {}), dict) else {}
    host_meta = host_to_subnet.get(action.target_entity, {})
    if not isinstance(host_meta, dict):
        host_meta = {}
    subnet = str(host_meta.get("subnet_id", ""))
    priorities = context.get("subnet_mission_priority", {}) if isinstance(context.get("subnet_mission_priority", {}), dict) else {}
    responsible = set(context.get("agent_responsible_subnets", []) or [])
    malicious = float(bool(host_meta.get("malicious_process_alert", False)))
    network = float(bool(host_meta.get("network_connection_alert", False)))
    return {
        "alert_norm": min((malicious + network) / 2.0, 1.0),
        "malicious_alert": malicious,
        "network_alert": network,
        "subnet_priority": float(priorities.get(subnet, 0.0)),
        "responsible": float(subnet in responsible),
    }


def _traffic_context(action: StructuredAction, context: dict[str, Any]) -> dict[str, float]:
    empty = {
        "intended_allowed": 0.0,
        "currently_blocked": 0.0,
        "mission_critical": 0.0,
        "repair_eligible": 0.0,
        "block_eligible": 0.0,
    }
    if action.head_type != "edge" or not action.source_zone or not action.target_zone:
        return empty
    relation = _find_traffic_relation(context, action.source_zone, action.target_zone)
    if relation is None:
        return empty
    intended_allowed = float(bool(relation.get("intended_allowed", False)))
    currently_blocked = float(bool(relation.get("currently_blocked", False)))
    mission_critical = float(bool(relation.get("mission_critical", False)))
    repair_eligible = float(
        action.action_type == "AllowTrafficZone"
        and bool(mission_critical)
        and bool(intended_allowed)
        and bool(currently_blocked)
    )
    block_eligible = float(
        action.action_type == "BlockTrafficZone"
        and not bool(mission_critical)
        and not bool(intended_allowed)
        and not bool(currently_blocked)
    )
    return {
        "intended_allowed": intended_allowed,
        "currently_blocked": currently_blocked,
        "mission_critical": mission_critical,
        "repair_eligible": repair_eligible,
        "block_eligible": block_eligible,
    }


def _find_traffic_relation(context: dict[str, Any], source_zone: str, target_zone: str) -> dict[str, Any] | None:
    relations = context.get("traffic_relations", [])
    if not isinstance(relations, list):
        return None
    for relation in relations:
        if not isinstance(relation, dict):
            continue
        src = str(relation.get("src_subnet", ""))
        dst = str(relation.get("dst_subnet", ""))
        if (src, dst) == (source_zone, target_zone) or (src, dst) == (target_zone, source_zone):
            return relation
    return None


def _graph_feature(
    node_features: np.ndarray,
    edge_features: np.ndarray,
    context: dict[str, Any],
) -> np.ndarray:
    node_mean = _mean_or_zero(node_features, NODE_DIM)
    edge_mean = _mean_or_zero(edge_features, EDGE_DIM)
    counts = np.asarray(
        [
            min(float(len(node_features)) / 128.0, 1.0),
            min(float(len(edge_features)) / 256.0, 1.0),
            float(context.get("mission_phase", 0.0)) / 2.0,
            min(float(context.get("message_sum", 0.0)) / 8.0, 1.0),
        ],
        dtype=np.float32,
    )
    return np.concatenate([node_mean, edge_mean, counts], dtype=np.float32)


def _mean_or_zero(values: np.ndarray, dim: int) -> np.ndarray:
    if values.size == 0:
        return np.zeros((dim,), dtype=np.float32)
    return values.reshape(-1, dim).mean(axis=0).astype(np.float32)


def _edge_pair(value: Any) -> tuple[str, str]:
    if isinstance(value, (list, tuple)) and len(value) == 2:
        return str(value[0]), str(value[1])
    text = str(value)
    if "->" in text:
        src, dst = text.split("->", 1)
        return src, dst
    return text, text
