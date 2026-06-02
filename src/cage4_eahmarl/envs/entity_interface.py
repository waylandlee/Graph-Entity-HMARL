from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np

from cage4_eahmarl.envs.observation_schema import (
    MAX_HOSTS_PER_SUBNET,
    ObservationSchema,
    build_observation_schema,
    split_observation,
)
from cage4_eahmarl.envs.preferences import MissionPreference, build_preference


@dataclass(frozen=True)
class AgentEntity:
    agent_id: str
    responsible_subnets: list[str]
    mission_phase: int
    message_bits: list[int]


@dataclass(frozen=True)
class SubnetEntity:
    subnet_id: str
    owned_by_agent: bool
    is_blocked_vector: list[int]
    comms_policy_vector: list[int]
    mission_priority: float


@dataclass(frozen=True)
class HostEntity:
    host_id: str
    subnet_id: str
    exists: bool
    malicious_process_alert: bool
    network_connection_alert: bool


@dataclass(frozen=True)
class TrafficEdgeEntity:
    src_subnet: str
    dst_subnet: str
    intended_allowed: bool
    currently_blocked: bool
    mission_critical: bool


@dataclass(frozen=True)
class EntityObservation:
    agent: AgentEntity
    subnets: list[SubnetEntity]
    hosts: list[HostEntity]
    traffic_edges: list[TrafficEdgeEntity]
    preference: MissionPreference
    schema: ObservationSchema

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent": asdict(self.agent),
            "subnets": [asdict(item) for item in self.subnets],
            "hosts": [asdict(item) for item in self.hosts],
            "traffic_edges": [asdict(item) for item in self.traffic_edges],
            "preference": self.preference.to_dict(),
            "schema": self.schema.to_dict(),
        }


def _all_subnet_names(env: Any) -> list[str]:
    try:
        state = env.env.environment_controller.state
        return [name.lower() for name, _ in sorted(state.subnet_name_to_cidr.items())]
    except Exception:
        names = set()
        for agent in getattr(env, "possible_agents", []):
            names.update(env.subnets(agent))
        return sorted(names)


def _hosts_for_subnet(hosts: list[str], subnet: str) -> list[str]:
    return [host for host in hosts if subnet in host and "router" not in host]


def _preliminary_preference_mode(preference_mode: str) -> str:
    if preference_mode == "none":
        return "none"
    if preference_mode.startswith("shifted"):
        return "shifted"
    return "static"


def build_entity_observation(
    env: Any,
    agent: str,
    obs: np.ndarray | list[int],
    preference_mode: str = "static",
    recent_conflict_count: int = 0,
    recent_conflict_types: dict[str, int] | None = None,
) -> EntityObservation:
    obs_array = np.asarray(obs)
    schema = build_observation_schema(agent, int(obs_array.shape[0]))
    parsed = split_observation(obs_array, schema)
    mission_phase = int(parsed["mission_phase"])
    responsible_subnets = list(env.subnets(agent))
    all_subnets = _all_subnet_names(env)

    agent_entity = AgentEntity(
        agent_id=agent,
        responsible_subnets=responsible_subnets,
        mission_phase=mission_phase,
        message_bits=parsed["messages"],
    )

    subnet_entities: list[SubnetEntity] = []
    host_entities: list[HostEntity] = []
    edge_entities: list[TrafficEdgeEntity] = []
    known_hosts = list(env.hosts(agent))
    critical_alert_count = 0

    preliminary_preference = build_preference(
        agent,
        mission_phase,
        responsible_subnets,
        mode=_preliminary_preference_mode(preference_mode),
        recent_conflict_count=recent_conflict_count,
        recent_conflict_types=recent_conflict_types,
    )

    for block_idx, block in enumerate(parsed["subnet_blocks"]):
        subnet = responsible_subnets[block_idx] if block_idx < len(responsible_subnets) else f"unknown_{block_idx}"
        priority = preliminary_preference.zone_priority.get(subnet, 0.2)
        subnet_entities.append(
            SubnetEntity(
                subnet_id=subnet,
                owned_by_agent=subnet in responsible_subnets,
                is_blocked_vector=block["blocked_subnets"],
                comms_policy_vector=block["comms_policy"],
                mission_priority=priority,
            )
        )

        subnet_hosts = _hosts_for_subnet(known_hosts, subnet)[:MAX_HOSTS_PER_SUBNET]
        proc_bits = block["malicious_processes"]
        conn_bits = block["network_connections"]
        if priority >= 0.9:
            critical_alert_count += sum(int(bit) for bit in proc_bits) + sum(int(bit) for bit in conn_bits)
        for host_idx, host_id in enumerate(subnet_hosts):
            host_entities.append(
                HostEntity(
                    host_id=host_id,
                    subnet_id=subnet,
                    exists=True,
                    malicious_process_alert=bool(proc_bits[host_idx]) if host_idx < len(proc_bits) else False,
                    network_connection_alert=bool(conn_bits[host_idx]) if host_idx < len(conn_bits) else False,
                )
            )

        for idx, dst_subnet in enumerate(all_subnets):
            if idx >= len(block["comms_policy"]):
                continue
            intended_blocked = bool(block["comms_policy"][idx])
            currently_blocked = bool(block["blocked_subnets"][idx])
            edge_entities.append(
                TrafficEdgeEntity(
                    src_subnet=subnet,
                    dst_subnet=dst_subnet,
                    intended_allowed=not intended_blocked,
                    currently_blocked=currently_blocked,
                    mission_critical=priority >= 0.9 or preliminary_preference.zone_priority.get(dst_subnet, 0.0) >= 0.9,
                )
            )

    preference = build_preference(
        agent,
        mission_phase,
        responsible_subnets,
        mode=preference_mode,
        recent_conflict_count=recent_conflict_count,
        recent_conflict_types=recent_conflict_types,
        critical_alert_count=critical_alert_count,
    )

    return EntityObservation(
        agent=agent_entity,
        subnets=subnet_entities,
        hosts=host_entities,
        traffic_edges=edge_entities,
        preference=preference,
        schema=schema,
    )
