from __future__ import annotations

from dataclasses import dataclass
import json
from pathlib import Path
from typing import Any

import torch
from torch import nn

from cage4_eahmarl.envs.entity_interface import EntityObservation
from cage4_eahmarl.envs.m16_options import M16_OPTIONS, M16OptionTarget


M16_FEATURE_DIM = 16
M16_TARGET_FEATURE_DIM = 14
M16_OPTION_TO_INDEX = {name: idx for idx, name in enumerate(M16_OPTIONS)}
M16_INDEX_TO_OPTION = {idx: name for name, idx in M16_OPTION_TO_INDEX.items()}


@dataclass(frozen=True)
class M16TraceExample:
    state_features: list[float]
    option_index: int
    target_features: list[float]
    option_target: M16OptionTarget


def _safe_div(value: float, denom: float) -> float:
    return value / denom if denom else 0.0


def state_features_from_entity(entity_obs: EntityObservation) -> list[float]:
    hosts = [host for host in entity_obs.hosts if host.exists]
    alerted_hosts = [host for host in hosts if host.malicious_process_alert or host.network_connection_alert]
    traffic_edges = list(entity_obs.traffic_edges)
    critical_edges = [edge for edge in traffic_edges if edge.mission_critical]
    blocked_edges = [edge for edge in traffic_edges if edge.currently_blocked]
    repair_edges = [
        edge for edge in traffic_edges if edge.mission_critical and edge.intended_allowed and edge.currently_blocked
    ]
    blockable_edges = [
        edge for edge in traffic_edges if not edge.mission_critical and not edge.intended_allowed and not edge.currently_blocked
    ]
    priorities = [entity_obs.preference.zone_priority.get(host.subnet_id, 0.0) for host in hosts]
    subnet_priorities = [subnet.mission_priority for subnet in entity_obs.subnets]
    message_ones = sum(int(bit) for bit in entity_obs.agent.message_bits)
    mission_phase = float(entity_obs.agent.mission_phase)
    return [
        mission_phase / 2.0,
        _safe_div(len(hosts), 80.0),
        _safe_div(len(alerted_hosts), max(1.0, float(len(hosts)))),
        _safe_div(sum(int(host.malicious_process_alert) for host in hosts), max(1.0, float(len(hosts)))),
        _safe_div(sum(int(host.network_connection_alert) for host in hosts), max(1.0, float(len(hosts)))),
        _safe_div(len(traffic_edges), 64.0),
        _safe_div(len(critical_edges), max(1.0, float(len(traffic_edges)))),
        _safe_div(len(blocked_edges), max(1.0, float(len(traffic_edges)))),
        _safe_div(len(repair_edges), max(1.0, float(len(traffic_edges)))),
        _safe_div(len(blockable_edges), max(1.0, float(len(traffic_edges)))),
        max(priorities) if priorities else 0.0,
        _safe_div(sum(priorities), max(1.0, float(len(priorities)))),
        max(subnet_priorities) if subnet_priorities else 0.0,
        _safe_div(sum(subnet_priorities), max(1.0, float(len(subnet_priorities)))),
        _safe_div(message_ones, 8.0),
        1.0,
    ]


def target_features_from_option_target(
    option_target: M16OptionTarget,
    entity_obs: EntityObservation,
) -> list[float]:
    host_by_id = {host.host_id: host for host in entity_obs.hosts if host.exists}
    traffic_pairs = {}
    for edge in entity_obs.traffic_edges:
        traffic_pairs[(edge.src_subnet, edge.dst_subnet)] = edge
        traffic_pairs[(edge.dst_subnet, edge.src_subnet)] = edge

    option = option_target.option
    option_idx = float(M16_OPTION_TO_INDEX.get(option, len(M16_OPTIONS) - 1)) / max(1, len(M16_OPTIONS) - 1)
    is_host = float(option_target.target_kind == "host")
    is_edge = float(option_target.target_kind == "traffic_edge")
    is_global = float(option_target.target_kind is None)

    host_alert = 0.0
    host_malicious = 0.0
    host_network = 0.0
    host_priority = 0.0
    host_responsible = 0.0
    if option_target.target_entity in host_by_id:
        host = host_by_id[option_target.target_entity]
        host_malicious = float(host.malicious_process_alert)
        host_network = float(host.network_connection_alert)
        host_alert = max(host_malicious, host_network)
        host_priority = entity_obs.preference.zone_priority.get(host.subnet_id, 0.0)
        host_responsible = float(host.subnet_id in entity_obs.agent.responsible_subnets)

    edge_intended = 0.0
    edge_blocked = 0.0
    edge_critical = 0.0
    edge_priority = 0.0
    edge = traffic_pairs.get((option_target.source_zone, option_target.target_zone))
    if edge is not None:
        edge_intended = float(edge.intended_allowed)
        edge_blocked = float(edge.currently_blocked)
        edge_critical = float(edge.mission_critical)
        edge_priority = max(
            entity_obs.preference.zone_priority.get(edge.src_subnet, 0.0),
            entity_obs.preference.zone_priority.get(edge.dst_subnet, 0.0),
        )

    return [
        option_idx,
        is_host,
        is_edge,
        is_global,
        host_alert,
        host_malicious,
        host_network,
        host_priority,
        host_responsible,
        edge_intended,
        edge_blocked,
        edge_critical,
        edge_priority,
        1.0,
    ]


class M16BCPolicy(nn.Module):
    def __init__(
        self,
        state_dim: int = M16_FEATURE_DIM,
        target_dim: int = M16_TARGET_FEATURE_DIM,
        hidden_dim: int = 64,
    ):
        super().__init__()
        self.state_dim = state_dim
        self.target_dim = target_dim
        self.hidden_dim = hidden_dim
        self.state_encoder = nn.Sequential(
            nn.Linear(state_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, hidden_dim),
            nn.ReLU(),
        )
        self.option_head = nn.Linear(hidden_dim, len(M16_OPTIONS))
        self.target_ranker = nn.Sequential(
            nn.Linear(hidden_dim + target_dim, hidden_dim),
            nn.ReLU(),
            nn.Linear(hidden_dim, 1),
        )

    def option_logits(self, state_features: torch.Tensor) -> torch.Tensor:
        h = self.state_encoder(state_features.float())
        return self.option_head(h)

    def target_scores(self, state_features: torch.Tensor, target_features: torch.Tensor) -> torch.Tensor:
        h = self.state_encoder(state_features.float())
        if target_features.dim() == 2:
            return self.target_ranker(torch.cat([h, target_features.float()], dim=-1)).squeeze(-1)
        if target_features.dim() == 3:
            h = h.unsqueeze(1).expand(-1, target_features.shape[1], -1)
            return self.target_ranker(torch.cat([h, target_features.float()], dim=-1)).squeeze(-1)
        raise ValueError('target_features must be rank 2 or 3')

    def save_checkpoint(
        self,
        path: Path,
        *,
        metadata: dict[str, Any] | None = None,
    ) -> None:
        torch.save(
            {
                "state_dict": self.state_dict(),
                "metadata": {
                    "model": "M16BCPolicy",
                    "state_dim": self.state_dim,
                    "target_dim": self.target_dim,
                    "hidden_dim": self.hidden_dim,
                    "options": M16_OPTIONS,
                    **(metadata or {}),
                },
            },
            path,
        )

    @classmethod
    def load_checkpoint(cls, path: Path | str) -> "M16BCPolicy":
        payload = torch.load(path, map_location="cpu")
        metadata = payload.get("metadata", {})
        model = cls(
            state_dim=int(metadata.get("state_dim", M16_FEATURE_DIM)),
            target_dim=int(metadata.get("target_dim", M16_TARGET_FEATURE_DIM)),
            hidden_dim=int(metadata.get("hidden_dim", 64)),
        )
        model.load_state_dict(payload["state_dict"])
        model.eval()
        return model


def load_trace_examples(trace_path: Path | str) -> list[M16TraceExample]:
    examples: list[M16TraceExample] = []
    for line in Path(trace_path).read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        row = json.loads(line)
        option_data = row["option_target"]
        option_target = M16OptionTarget(**option_data)
        option_idx = M16_OPTION_TO_INDEX[option_target.option]
        state_features = list(row.get("state_features") or [])
        if not state_features:
            state_features = [
                float(row.get("mission_phase", 0)) / 2.0,
                float(row.get("host_count", 0)) / 80.0,
                float(row.get("alerted_host_count", 0)) / max(1.0, float(row.get("host_count", 0))),
                0.0,
                0.0,
                float(row.get("traffic_edge_count", 0)) / 64.0,
                0.0,
                0.0,
                float(row.get("critical_blocked_edge_count", 0)) / max(1.0, float(row.get("traffic_edge_count", 0))),
                0.0,
                0.0,
                0.0,
                0.0,
                0.0,
                0.0,
                1.0,
            ]
        target_features = list(row.get("target_features") or ([0.0] * (M16_TARGET_FEATURE_DIM - 1) + [1.0]))
        examples.append(
            M16TraceExample(
                state_features=state_features,
                option_index=option_idx,
                target_features=target_features,
                option_target=option_target,
            )
        )
    return examples
