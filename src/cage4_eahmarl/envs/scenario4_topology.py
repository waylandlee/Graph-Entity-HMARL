"""Public CAGE4 Scenario4 topology priors used for fair KEEP-chasing experiments.

This module intentionally contains only benchmark-public Scenario4 structure:
subnet names, router names, blue-agent responsibility scopes, and static
connectivity. It must not contain hidden simulator state, future red behavior,
evaluation-seed-specific information, or KEEP teacher actions/weights.
"""

from __future__ import annotations

from dataclasses import dataclass


SCENARIO4_SUBNETS: tuple[str, ...] = (
    "admin_network_subnet",
    "contractor_network_subnet",
    "internet_subnet",
    "office_network_subnet",
    "operational_zone_a_subnet",
    "operational_zone_b_subnet",
    "public_access_zone_subnet",
    "restricted_zone_a_subnet",
    "restricted_zone_b_subnet",
)

SCENARIO4_ROUTERS: tuple[str, ...] = tuple(f"{subnet}_router" for subnet in SCENARIO4_SUBNETS)

# Mirrors the public Scenario4 blue-team responsibility split used by CAGE4/KEEP wrappers.
SCENARIO4_AGENT_SCOPES: dict[str, tuple[str, ...]] = {
    "blue_agent_0": ("restricted_zone_a_subnet",),
    "blue_agent_1": ("operational_zone_a_subnet",),
    "blue_agent_2": ("restricted_zone_b_subnet",),
    "blue_agent_3": ("operational_zone_b_subnet",),
    "blue_agent_4": (
        "admin_network_subnet",
        "office_network_subnet",
        "public_access_zone_subnet",
    ),
}

# Who can talk to whom without the internet, from the public Scenario4 topology.
SCENARIO4_ACCESSIBLE_OFFLINE: dict[str, tuple[str, ...]] = {
    "admin_network_subnet_router": (
        "admin_network_subnet",
        "office_network_subnet",
        "public_access_zone_subnet",
    ),
    "contractor_network_subnet_router": ("contractor_network_subnet",),
    "internet_subnet_router": (),
    "office_network_subnet_router": (
        "admin_network_subnet",
        "office_network_subnet",
        "public_access_zone_subnet",
    ),
    "operational_zone_a_subnet_router": (
        "operational_zone_a_subnet",
        "restricted_zone_a_subnet",
    ),
    "operational_zone_b_subnet_router": (
        "operational_zone_b_subnet",
        "restricted_zone_b_subnet",
    ),
    "public_access_zone_subnet_router": (
        "admin_network_subnet",
        "office_network_subnet",
        "public_access_zone_subnet",
    ),
    "restricted_zone_a_subnet_router": (
        "operational_zone_a_subnet",
        "restricted_zone_a_subnet",
    ),
    "restricted_zone_b_subnet_router": (
        "operational_zone_b_subnet",
        "restricted_zone_b_subnet",
    ),
}

SCENARIO4_MAX_SERVERS = 6
SCENARIO4_MAX_USERS = 10
SCENARIO4_MAX_HOSTS = 16
SCENARIO4_BLUE_AGENTS = 5
SCENARIO4_EPISODE_LENGTH = 500


@dataclass(frozen=True)
class Scenario4FairnessPolicy:
    """Boundary marker for fair Scenario4-specialized experiments."""

    uses_public_topology_prior: bool = True
    uses_keep_weights: bool = False
    uses_keep_action_traces: bool = False
    uses_hidden_simulator_state: bool = False
    uses_future_red_actions: bool = False
    modifies_reward_or_evaluator: bool = False
    tunes_on_final_eval_seeds: bool = False

    @property
    def is_fair_no_teacher_setting(self) -> bool:
        return (
            self.uses_public_topology_prior
            and not self.uses_keep_weights
            and not self.uses_keep_action_traces
            and not self.uses_hidden_simulator_state
            and not self.uses_future_red_actions
            and not self.modifies_reward_or_evaluator
            and not self.tunes_on_final_eval_seeds
        )


def normalize_agent(agent: str | int) -> str:
    if isinstance(agent, int):
        return f"blue_agent_{agent}"
    if agent.isdigit():
        return f"blue_agent_{agent}"
    return agent


def agent_scope(agent: str | int) -> tuple[str, ...]:
    return SCENARIO4_AGENT_SCOPES.get(normalize_agent(agent), ())


def agent_owns_subnet(agent: str | int, subnet: str | None) -> bool:
    return bool(subnet) and subnet in agent_scope(agent)


def subnet_group(subnet: str | None) -> str:
    if not subnet:
        return "unknown"
    if subnet in {"restricted_zone_a_subnet", "operational_zone_a_subnet"}:
        return "zone_a"
    if subnet in {"restricted_zone_b_subnet", "operational_zone_b_subnet"}:
        return "zone_b"
    if subnet in {"admin_network_subnet", "office_network_subnet", "public_access_zone_subnet"}:
        return "enterprise"
    if subnet == "contractor_network_subnet":
        return "contractor"
    if subnet == "internet_subnet":
        return "internet"
    return "unknown"


def agent_responsibility_score(agent: str | int, subnet: str | None) -> float:
    """Return a soft public-topology responsibility score in [0, 1]."""

    if not subnet:
        return 0.0
    scopes = agent_scope(agent)
    if subnet in scopes:
        return 1.0
    groups = {subnet_group(scope) for scope in scopes}
    if subnet_group(subnet) in groups:
        return 0.5
    return 0.0


def host_subnet(hostname: str | None) -> str | None:
    """Infer Scenario4 subnet name from a public CAGE4 host label."""

    if not hostname:
        return None
    for subnet in SCENARIO4_SUBNETS:
        prefix = f"{subnet}_"
        if hostname == subnet or hostname.startswith(prefix):
            return subnet
    return None


def traffic_edge_in_scope(agent: str | int, source_zone: str | None, target_zone: str | None) -> bool:
    scopes = set(agent_scope(agent))
    return bool(scopes.intersection({source_zone, target_zone}))


def mission_critical_zone(subnet: str | None) -> bool:
    return bool(subnet) and (
        subnet.startswith("restricted_zone_") or subnet.startswith("operational_zone_")
    )
