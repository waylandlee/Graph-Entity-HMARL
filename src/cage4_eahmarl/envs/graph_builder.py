from __future__ import annotations

from collections import Counter
from dataclasses import asdict, dataclass
from typing import Any

import numpy as np

from cage4_eahmarl.envs.entity_interface import EntityObservation


@dataclass(frozen=True)
class EntityGraph:
    node_features: np.ndarray
    edge_index: np.ndarray
    edge_features: np.ndarray
    node_ids: list[str]
    edge_ids: list[tuple[str, str]]
    agent_context: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        return {
            "node_features": self.node_features.tolist(),
            "edge_index": self.edge_index.tolist(),
            "edge_features": self.edge_features.tolist(),
            "node_ids": self.node_ids,
            "edge_ids": self.edge_ids,
            "agent_context": self.agent_context,
        }


HETERO_GRAPH_MODES = {
    "hetero_host_subnet",
    "hetero_host_subnet_agent",
    "hetero_host_subnet_mission",
    "hetero_entity",
    "hetero_entity_v2",
    "hetero_entity_v2_no_host",
    "hetero_entity_v2_no_agent",
    "hetero_entity_v2_no_mission",
    "hetero_entity_v2_no_traffic",
    "hetero_entity_v2_subnet_only",
}

HETERO_RELATION_TYPE_CODES = {
    "self": 0.0,
    "host_subnet": 0.25,
    "subnet_traffic": 0.50,
    "agent_subnet": 0.75,
    "mission_subnet": 1.0,
}


def build_subnet_graph(entity_obs: EntityObservation, graph_mode: str = "dynamic") -> EntityGraph:
    if graph_mode not in {"dynamic", "static", "entity_lite", *HETERO_GRAPH_MODES}:
        raise ValueError(f"Unknown graph_mode: {graph_mode}")
    if graph_mode in HETERO_GRAPH_MODES:
        options = _hetero_graph_options(graph_mode)
        return _build_hetero_entity_graph(
            entity_obs,
            graph_mode=graph_mode,
            include_host=options["include_host"],
            include_agent=options["include_agent"],
            include_mission=options["include_mission"],
            include_traffic=options["include_traffic"],
            schema_version=options["schema_version"],
        )
    node_ids = [subnet.subnet_id for subnet in entity_obs.subnets]
    if not node_ids:
        node_ids = ["empty"]

    alert_count_by_subnet = {node: 0 for node in node_ids}
    for host in entity_obs.hosts:
        if host.subnet_id in alert_count_by_subnet:
            alert_count_by_subnet[host.subnet_id] += int(host.malicious_process_alert or host.network_connection_alert)

    node_features = []
    for subnet in entity_obs.subnets:
        blocked_sum = float(sum(subnet.is_blocked_vector))
        comms_blocked_sum = float(sum(subnet.comms_policy_vector))
        blocked_feature = blocked_sum / max(1, len(subnet.is_blocked_vector))
        comms_feature = comms_blocked_sum / max(1, len(subnet.comms_policy_vector))
        alert_feature = float(alert_count_by_subnet.get(subnet.subnet_id, 0))
        if graph_mode in {"static", "entity_lite"}:
            blocked_feature = 0.0
            comms_feature = 0.0
            alert_feature = 0.0
        node_features.append(
            [
                float(subnet.owned_by_agent),
                float(subnet.mission_priority),
                blocked_feature,
                comms_feature,
                alert_feature,
            ]
        )
    if not node_features:
        node_features = [[0.0, 0.0, 0.0, 0.0, 0.0]]

    node_lookup = {node: idx for idx, node in enumerate(node_ids)}
    edge_pairs: list[tuple[int, int]] = []
    edge_features: list[list[float]] = []
    edge_ids: list[tuple[str, str]] = []
    if graph_mode == "entity_lite":
        edge_pairs = [(idx, idx) for idx in range(len(node_ids))]
        edge_ids = [(node, node) for node in node_ids]
        edge_features = [[1.0, 0.0, 0.0] for _ in node_ids]
    else:
        for edge in entity_obs.traffic_edges:
            if edge.src_subnet not in node_lookup or edge.dst_subnet not in node_lookup:
                continue
            edge_pairs.append((node_lookup[edge.src_subnet], node_lookup[edge.dst_subnet]))
            edge_ids.append((edge.src_subnet, edge.dst_subnet))
            blocked_feature = float(edge.currently_blocked)
            if graph_mode == "static":
                blocked_feature = 0.0
            edge_features.append(
                [
                    float(edge.intended_allowed),
                    blocked_feature,
                    float(edge.mission_critical),
                ]
            )

    if not edge_pairs:
        edge_pairs = [(idx, idx) for idx in range(len(node_ids))]
        edge_ids = [(node, node) for node in node_ids]
        edge_features = [[1.0, 0.0, 0.0] for _ in node_ids]

    return EntityGraph(
        node_features=np.asarray(node_features, dtype=np.float32),
        edge_index=np.asarray(edge_pairs, dtype=np.int64).T,
        edge_features=np.asarray(edge_features, dtype=np.float32),
        node_ids=node_ids,
        edge_ids=edge_ids,
        agent_context={
            "agent": entity_obs.agent.agent_id,
            "mission_phase": entity_obs.agent.mission_phase,
            "message_sum": int(sum(entity_obs.agent.message_bits)),
            "graph_mode": graph_mode,
        },
    )


def _hetero_graph_options(graph_mode: str) -> dict[str, Any]:
    if graph_mode == "hetero_host_subnet":
        return _hetero_options(include_host=True, include_agent=False, include_mission=False, include_traffic=True)
    if graph_mode == "hetero_host_subnet_agent":
        return _hetero_options(include_host=True, include_agent=True, include_mission=False, include_traffic=True)
    if graph_mode == "hetero_host_subnet_mission":
        return _hetero_options(include_host=True, include_agent=False, include_mission=True, include_traffic=True)
    if graph_mode == "hetero_entity":
        return _hetero_options(include_host=True, include_agent=True, include_mission=True, include_traffic=True)
    if graph_mode == "hetero_entity_v2":
        return _hetero_options(include_host=True, include_agent=True, include_mission=True, include_traffic=True, schema_version="v2")
    if graph_mode == "hetero_entity_v2_no_host":
        return _hetero_options(include_host=False, include_agent=True, include_mission=True, include_traffic=True, schema_version="v2")
    if graph_mode == "hetero_entity_v2_no_agent":
        return _hetero_options(include_host=True, include_agent=False, include_mission=True, include_traffic=True, schema_version="v2")
    if graph_mode == "hetero_entity_v2_no_mission":
        return _hetero_options(include_host=True, include_agent=True, include_mission=False, include_traffic=True, schema_version="v2")
    if graph_mode == "hetero_entity_v2_no_traffic":
        return _hetero_options(include_host=True, include_agent=True, include_mission=True, include_traffic=False, schema_version="v2")
    if graph_mode == "hetero_entity_v2_subnet_only":
        return _hetero_options(include_host=False, include_agent=False, include_mission=False, include_traffic=False, schema_version="v2")
    raise ValueError(f"Unknown hetero graph_mode: {graph_mode}")


def _hetero_options(
    *,
    include_host: bool,
    include_agent: bool,
    include_mission: bool,
    include_traffic: bool,
    schema_version: str = "v1",
) -> dict[str, Any]:
    return {
        "include_host": include_host,
        "include_agent": include_agent,
        "include_mission": include_mission,
        "include_traffic": include_traffic,
        "schema_version": schema_version,
    }


def _build_hetero_entity_graph(
    entity_obs: EntityObservation,
    *,
    graph_mode: str,
    include_host: bool,
    include_agent: bool,
    include_mission: bool,
    include_traffic: bool,
    schema_version: str,
) -> EntityGraph:
    node_ids: list[str] = []
    node_features: list[list[float]] = []
    node_type_by_id: dict[str, str] = {}
    node_metadata_by_id: dict[str, dict[str, Any]] = {}

    def add_node(node_id: str, node_type: str, features: list[float], **metadata: Any) -> int:
        index = len(node_ids)
        node_ids.append(node_id)
        node_features.append(features)
        node_type_by_id[node_id] = node_type
        node_metadata_by_id[node_id] = {
            "node_type": node_type,
            "local_id": node_id.split(":", 1)[1] if ":" in node_id else node_id,
            **metadata,
        }
        return index

    alert_count_by_subnet = {subnet.subnet_id: 0 for subnet in entity_obs.subnets}
    for host in entity_obs.hosts:
        if host.subnet_id in alert_count_by_subnet:
            alert_count_by_subnet[host.subnet_id] += int(host.malicious_process_alert or host.network_connection_alert)

    subnet_lookup: dict[str, int] = {}
    for subnet in entity_obs.subnets:
        blocked_feature = float(sum(subnet.is_blocked_vector)) / max(1, len(subnet.is_blocked_vector))
        comms_feature = float(sum(subnet.comms_policy_vector)) / max(1, len(subnet.comms_policy_vector))
        alert_feature = float(alert_count_by_subnet.get(subnet.subnet_id, 0))
        subnet_lookup[subnet.subnet_id] = add_node(
            f"subnet:{subnet.subnet_id}",
            "subnet",
            [
                0.0,
                float(subnet.owned_by_agent),
                float(subnet.mission_priority),
                blocked_feature + comms_feature,
                alert_feature,
            ],
            owned_by_agent=bool(subnet.owned_by_agent),
            mission_priority=float(subnet.mission_priority),
            blocked_mean=blocked_feature,
            comms_policy_blocked_mean=comms_feature,
            alert_count=int(alert_count_by_subnet.get(subnet.subnet_id, 0)),
            responsible_by_current_agent=subnet.subnet_id in entity_obs.agent.responsible_subnets,
        )

    host_lookup: dict[str, int] = {}
    if include_host:
        for host in entity_obs.hosts:
            alert_sum = float(host.malicious_process_alert) + float(host.network_connection_alert)
            host_lookup[host.host_id] = add_node(
                f"host:{host.host_id}",
                "host",
                [
                    0.33,
                    float(host.exists),
                    alert_sum,
                    float(host.malicious_process_alert),
                    float(host.network_connection_alert),
                ],
                subnet_id=host.subnet_id,
                exists=bool(host.exists),
                malicious_process_alert=bool(host.malicious_process_alert),
                network_connection_alert=bool(host.network_connection_alert),
                alert_sum=alert_sum,
            )

    agent_index: int | None = None
    if include_agent:
        agent_index = add_node(
            f"agent:{entity_obs.agent.agent_id}",
            "agent",
            [
                0.66,
                1.0,
                float(entity_obs.agent.mission_phase) / 2.0,
                float(sum(entity_obs.agent.message_bits)) / max(1, len(entity_obs.agent.message_bits)),
                float(len(entity_obs.agent.responsible_subnets)) / max(1, len(entity_obs.subnets)),
            ],
            responsible_subnets=list(entity_obs.agent.responsible_subnets),
            mission_phase=int(entity_obs.agent.mission_phase),
            message_sum=int(sum(entity_obs.agent.message_bits)),
        )

    mission_index: int | None = None
    if include_mission:
        mission_index = add_node(
            f"mission:phase_{entity_obs.agent.mission_phase}",
            "mission",
            [
                1.0,
                1.0,
                float(entity_obs.agent.mission_phase) / 2.0,
                max((subnet.mission_priority for subnet in entity_obs.subnets), default=0.0),
                float(len(entity_obs.preference.responsible_zones)) / max(1, len(entity_obs.subnets)),
            ],
            mission_phase=int(entity_obs.agent.mission_phase),
            max_subnet_priority=float(max((subnet.mission_priority for subnet in entity_obs.subnets), default=0.0)),
            responsible_zones=list(entity_obs.preference.responsible_zones),
        )

    if not node_ids:
        node_ids = ["empty"]
        node_features = [[0.0, 0.0, 0.0, 0.0, 0.0]]

    edge_pairs: list[tuple[int, int]] = []
    edge_ids: list[tuple[str, str]] = []
    edge_features: list[list[float]] = []
    edge_relation_types: list[str] = []
    edge_metadata: list[dict[str, Any]] = []

    def add_edge(
        src: int,
        dst: int,
        src_id: str,
        dst_id: str,
        relation_type: str,
        dynamic: float,
        critical: float,
        **metadata: Any,
    ) -> None:
        edge_pairs.append((src, dst))
        edge_ids.append((src_id, dst_id))
        edge_features.append([HETERO_RELATION_TYPE_CODES[relation_type], dynamic, critical])
        edge_relation_types.append(relation_type)
        edge_metadata.append(
            {
                "source": src_id,
                "target": dst_id,
                "relation_type": relation_type,
                "dynamic": float(dynamic),
                "critical": float(critical),
                **metadata,
            }
        )

    for idx, node_id in enumerate(node_ids):
        add_edge(idx, idx, node_id, node_id, "self", 0.0, 0.0)

    for host in (entity_obs.hosts if include_host else []):
        if host.host_id not in host_lookup or host.subnet_id not in subnet_lookup:
            continue
        host_id = f"host:{host.host_id}"
        subnet_id = f"subnet:{host.subnet_id}"
        host_idx = host_lookup[host.host_id]
        subnet_idx = subnet_lookup[host.subnet_id]
        alert_sum = float(host.malicious_process_alert) + float(host.network_connection_alert)
        add_edge(host_idx, subnet_idx, host_id, subnet_id, "host_subnet", alert_sum, 0.0, host_id=host.host_id, subnet_id=host.subnet_id)
        add_edge(subnet_idx, host_idx, subnet_id, host_id, "host_subnet", alert_sum, 0.0, host_id=host.host_id, subnet_id=host.subnet_id)

    for edge in (entity_obs.traffic_edges if include_traffic else []):
        if edge.src_subnet not in subnet_lookup or edge.dst_subnet not in subnet_lookup:
            continue
        src_id = f"subnet:{edge.src_subnet}"
        dst_id = f"subnet:{edge.dst_subnet}"
        add_edge(
            subnet_lookup[edge.src_subnet],
            subnet_lookup[edge.dst_subnet],
            src_id,
            dst_id,
            "subnet_traffic",
            float(edge.currently_blocked),
            float(edge.mission_critical),
            src_subnet=edge.src_subnet,
            dst_subnet=edge.dst_subnet,
            intended_allowed=bool(edge.intended_allowed),
            currently_blocked=bool(edge.currently_blocked),
            mission_critical=bool(edge.mission_critical),
        )

    for subnet in entity_obs.subnets:
        if subnet.subnet_id not in subnet_lookup:
            continue
        subnet_idx = subnet_lookup[subnet.subnet_id]
        subnet_id = f"subnet:{subnet.subnet_id}"
        owned = float(subnet.subnet_id in entity_obs.agent.responsible_subnets)
        priority = float(subnet.mission_priority)
        if agent_index is not None:
            add_edge(agent_index, subnet_idx, node_ids[agent_index], subnet_id, "agent_subnet", owned, priority, owned_by_agent=bool(owned), mission_priority=priority)
            add_edge(subnet_idx, agent_index, subnet_id, node_ids[agent_index], "agent_subnet", owned, priority, owned_by_agent=bool(owned), mission_priority=priority)
        if mission_index is not None:
            add_edge(mission_index, subnet_idx, node_ids[mission_index], subnet_id, "mission_subnet", priority, priority, mission_priority=priority)
            add_edge(subnet_idx, mission_index, subnet_id, node_ids[mission_index], "mission_subnet", priority, priority, mission_priority=priority)

    node_type_counts = Counter(node_type_by_id.values())
    relation_type_counts = Counter(edge_relation_types)
    for key in ("subnet", "host", "agent", "mission"):
        node_type_counts.setdefault(key, 0)
    for key in HETERO_RELATION_TYPE_CODES:
        relation_type_counts.setdefault(key, 0)
    relation_mask = {
        "self": True,
        "host_subnet": bool(include_host),
        "subnet_traffic": bool(include_traffic),
        "agent_subnet": bool(include_agent),
        "mission_subnet": bool(include_mission),
    }
    host_to_subnet = {
        host.host_id: {
            "subnet_id": host.subnet_id,
            "active": bool(include_host and host.host_id in host_lookup),
            "malicious_process_alert": bool(host.malicious_process_alert),
            "network_connection_alert": bool(host.network_connection_alert),
        }
        for host in entity_obs.hosts
    }
    subnet_priorities = {
        subnet.subnet_id: float(subnet.mission_priority)
        for subnet in entity_obs.subnets
    }
    traffic_relations = [
        {
            "src_subnet": edge.src_subnet,
            "dst_subnet": edge.dst_subnet,
            "active": bool(include_traffic),
            "intended_allowed": bool(edge.intended_allowed),
            "currently_blocked": bool(edge.currently_blocked),
            "mission_critical": bool(edge.mission_critical),
            "src_priority": float(subnet_priorities.get(edge.src_subnet, 0.0)),
            "dst_priority": float(subnet_priorities.get(edge.dst_subnet, 0.0)),
        }
        for edge in entity_obs.traffic_edges
    ]

    return EntityGraph(
        node_features=np.asarray(node_features, dtype=np.float32),
        edge_index=np.asarray(edge_pairs, dtype=np.int64).T,
        edge_features=np.asarray(edge_features, dtype=np.float32),
        node_ids=node_ids,
        edge_ids=edge_ids,
        agent_context={
            "agent": entity_obs.agent.agent_id,
            "mission_phase": entity_obs.agent.mission_phase,
            "message_sum": int(sum(entity_obs.agent.message_bits)),
            "graph_mode": graph_mode,
            "schema_version": schema_version,
            "node_type_counts": dict(sorted(node_type_counts.items())),
            "relation_type_counts": dict(sorted(relation_type_counts.items())),
            "relation_mask": relation_mask,
            "disabled_relation_types": sorted(key for key, enabled in relation_mask.items() if not enabled),
            "node_type_by_id": node_type_by_id,
            "node_metadata_by_id": node_metadata_by_id,
            "edge_relation_types": edge_relation_types,
            "edge_type_by_id": _edge_relation_types_by_id(edge_ids, edge_relation_types),
            "edge_metadata": edge_metadata,
            "host_to_subnet": host_to_subnet,
            "subnet_mission_priority": subnet_priorities,
            "agent_responsible_subnets": list(entity_obs.agent.responsible_subnets),
            "traffic_relations": traffic_relations,
            "action_target_hints": {
                "host_targets": [host.host_id for host in entity_obs.hosts],
                "traffic_targets": [f"{edge.src_subnet}->{edge.dst_subnet}" for edge in entity_obs.traffic_edges],
                "traffic_action_targets": [
                    f"{edge.dst_subnet}->{edge.src_subnet}"
                    for edge in entity_obs.traffic_edges
                ],
                "responsible_subnets": list(entity_obs.agent.responsible_subnets),
                "mission_critical_subnets": [
                    subnet.subnet_id
                    for subnet in entity_obs.subnets
                    if float(subnet.mission_priority) >= 0.9
                ],
            },
        },
    )


def _edge_relation_types_by_id(
    edge_ids: list[tuple[str, str]],
    edge_relation_types: list[str],
) -> dict[str, list[str]]:
    relation_types_by_id: dict[str, list[str]] = {}
    for (src, dst), relation_type in zip(edge_ids, edge_relation_types, strict=False):
        relation_types_by_id.setdefault(f"{src}->{dst}", []).append(relation_type)
    return relation_types_by_id
