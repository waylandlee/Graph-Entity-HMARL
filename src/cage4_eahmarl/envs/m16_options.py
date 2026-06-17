from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any, Iterable

from cage4_eahmarl.envs.action_catalog import ActionCatalog, StructuredAction
from cage4_eahmarl.envs.entity_interface import EntityObservation, HostEntity, TrafficEdgeEntity


M16_OPTIONS = [
    "MonitorLocal",
    "InvestigateHost",
    "RemoveUserCompromise",
    "RestoreCompromisedHost",
    "DeployDecoyHost",
    "AllowMissionTraffic",
    "BlockRiskyTraffic",
    "StabilizeSleep",
]

HOST_OPTIONS = {
    "InvestigateHost",
    "RemoveUserCompromise",
    "RestoreCompromisedHost",
    "DeployDecoyHost",
}
TRAFFIC_OPTIONS = {"AllowMissionTraffic", "BlockRiskyTraffic"}
GLOBAL_OPTIONS = {"MonitorLocal", "StabilizeSleep"}

OPTION_TO_ACTION_TYPE = {
    "MonitorLocal": "Monitor",
    "InvestigateHost": "Analyse",
    "RemoveUserCompromise": "Remove",
    "RestoreCompromisedHost": "Restore",
    "DeployDecoyHost": "DeployDecoy",
    "AllowMissionTraffic": "AllowTrafficZone",
    "BlockRiskyTraffic": "BlockTrafficZone",
    "StabilizeSleep": "Sleep",
}


@dataclass(frozen=True)
class M16OptionTarget:
    option: str
    target_kind: str | None = None
    target_entity: str | None = None
    source_zone: str | None = None
    target_zone: str | None = None
    reason: str = "candidate"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class M16MappedAction:
    agent: str
    option_target: M16OptionTarget
    action_index: int
    action: StructuredAction
    shield_intervened: bool = False
    shield_reason: str = "allowed"

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent": self.agent,
            "option_target": self.option_target.to_dict(),
            "action_index": self.action_index,
            "action": self.action.to_dict(),
            "shield_intervened": self.shield_intervened,
            "shield_reason": self.shield_reason,
        }


def option_for_action(action: StructuredAction) -> str:
    if action.action_type == "Monitor":
        return "MonitorLocal"
    if action.action_type == "Analyse":
        return "InvestigateHost"
    if action.action_type == "Remove":
        return "RemoveUserCompromise"
    if action.action_type == "Restore":
        return "RestoreCompromisedHost"
    if action.action_type == "DeployDecoy":
        return "DeployDecoyHost"
    if action.action_type == "AllowTrafficZone":
        return "AllowMissionTraffic"
    if action.action_type == "BlockTrafficZone":
        return "BlockRiskyTraffic"
    return "StabilizeSleep"


def option_target_from_action(action: StructuredAction, *, reason: str = "from_action") -> M16OptionTarget:
    return M16OptionTarget(
        option=option_for_action(action),
        target_kind=action.target_kind,
        target_entity=action.target_entity,
        source_zone=action.source_zone,
        target_zone=action.target_zone,
        reason=reason,
    )


def _is_available(index: int | None, action_mask: Iterable[bool]) -> bool:
    mask = list(action_mask)
    return index is not None and index < len(mask) and bool(mask[index])


def _host_ids(entity_obs: EntityObservation | None) -> set[str] | None:
    if entity_obs is None:
        return None
    return {host.host_id for host in entity_obs.hosts if host.exists}


def _edge_matches_option_target(edge: TrafficEdgeEntity, option_target: M16OptionTarget) -> bool:
    pairs = {
        (edge.src_subnet, edge.dst_subnet),
        (edge.dst_subnet, edge.src_subnet),
    }
    return (option_target.source_zone, option_target.target_zone) in pairs


def is_mission_safe_option_target(
    option_target: M16OptionTarget,
    *,
    entity_obs: EntityObservation | None = None,
) -> tuple[bool, str]:
    option = option_target.option
    if option not in M16_OPTIONS:
        return False, "unknown_option"

    if option in HOST_OPTIONS:
        known_hosts = _host_ids(entity_obs)
        if not option_target.target_entity:
            return False, "missing_host_target"
        if known_hosts is not None and option_target.target_entity not in known_hosts:
            return False, "unknown_host_target"
        return True, "allowed"

    if option == "AllowMissionTraffic":
        if not option_target.source_zone or not option_target.target_zone:
            return False, "missing_traffic_target"
        return True, "allowed"

    if option == "BlockRiskyTraffic":
        if not option_target.source_zone or not option_target.target_zone:
            return False, "missing_traffic_target"
        if entity_obs is None:
            return True, "allowed"
        for edge in entity_obs.traffic_edges:
            if not _edge_matches_option_target(edge, option_target):
                continue
            if edge.mission_critical and edge.intended_allowed:
                return False, "mission_critical_required_traffic"
        return True, "allowed"

    return True, "allowed"


def is_evidence_supported_option_target(
    option_target: M16OptionTarget,
    *,
    entity_obs: EntityObservation | None = None,
    investigate_requires_alert: bool = False,
) -> tuple[bool, str]:
    option = option_target.option
    if entity_obs is None:
        return True, "no_entity_obs"

    host_by_id = {host.host_id: host for host in entity_obs.hosts if host.exists}
    traffic_pairs = {}
    for edge in entity_obs.traffic_edges:
        traffic_pairs[(edge.src_subnet, edge.dst_subnet)] = edge
        traffic_pairs[(edge.dst_subnet, edge.src_subnet)] = edge

    if option in {"MonitorLocal", "StabilizeSleep"}:
        return True, "global_fallback"

    if option == "InvestigateHost":
        host = host_by_id.get(option_target.target_entity or "")
        if host is None:
            return False, "missing_known_host"
        if investigate_requires_alert and not (host.malicious_process_alert or host.network_connection_alert):
            return False, "no_host_alert"
        if option_target.target_entity in host_by_id:
            return True, "known_host"
        return False, "missing_known_host"

    if option in {"RemoveUserCompromise", "RestoreCompromisedHost", "DeployDecoyHost"}:
        host = host_by_id.get(option_target.target_entity or "")
        if host is None:
            return False, "missing_known_host"
        if host.malicious_process_alert or host.network_connection_alert:
            return True, "host_alert"
        return False, "no_host_alert"

    edge = traffic_pairs.get((option_target.source_zone, option_target.target_zone))
    if option == "AllowMissionTraffic":
        if edge is None:
            return False, "missing_traffic_edge"
        if edge.mission_critical and edge.intended_allowed and edge.currently_blocked:
            return True, "mission_critical_repair"
        return False, "no_blocked_mission_critical_edge"

    if option == "BlockRiskyTraffic":
        if edge is None:
            return False, "missing_traffic_edge"
        if (not edge.mission_critical) and (not edge.intended_allowed) and (not edge.currently_blocked):
            return True, "blockable_noncritical_edge"
        return False, "no_blockable_noncritical_edge"

    return False, "unsupported_option"


def fallback_option_target(
    agent: str,
    catalog: ActionCatalog,
    action_mask: Iterable[bool],
) -> M16OptionTarget:
    for action_type, option in (("Monitor", "MonitorLocal"), ("Sleep", "StabilizeSleep")):
        idx = catalog.find_index(agent, action_type=action_type)
        if _is_available(idx, action_mask):
            action = catalog.for_action(agent, int(idx))
            return option_target_from_action(action, reason="shield_fallback")
    valid = catalog.valid_actions(agent)
    if valid:
        return option_target_from_action(valid[0], reason="shield_first_valid")
    return M16OptionTarget(option="StabilizeSleep", reason="shield_empty_catalog")


def map_option_target_to_action(
    agent: str,
    option_target: M16OptionTarget,
    catalog: ActionCatalog,
    action_mask: Iterable[bool],
    *,
    entity_obs: EntityObservation | None = None,
    apply_shield: bool = True,
) -> M16MappedAction:
    selected = option_target
    shield_intervened = False
    shield_reason = "allowed"

    if apply_shield:
        safe, reason = is_mission_safe_option_target(selected, entity_obs=entity_obs)
        if not safe:
            selected = fallback_option_target(agent, catalog, action_mask)
            shield_intervened = True
            shield_reason = reason

    action_type = OPTION_TO_ACTION_TYPE.get(selected.option, "Sleep")
    idx: int | None
    if selected.option in HOST_OPTIONS:
        idx = catalog.find_index(agent, action_type=action_type, target_entity=selected.target_entity)
    elif selected.option in TRAFFIC_OPTIONS:
        idx = None
        for source_zone, target_zone in (
            (selected.source_zone, selected.target_zone),
            (selected.target_zone, selected.source_zone),
        ):
            if source_zone is None or target_zone is None:
                continue
            candidate = catalog.find_index(
                agent,
                action_type=action_type,
                source_zone=source_zone,
                target_zone=target_zone,
            )
            if _is_available(candidate, action_mask):
                idx = int(candidate)
                break
    else:
        idx = catalog.find_index(agent, action_type=action_type)

    if not _is_available(idx, action_mask):
        fallback = fallback_option_target(agent, catalog, action_mask)
        if fallback != selected:
            selected = fallback
            shield_intervened = True
            shield_reason = "unavailable_action"
        action_type = OPTION_TO_ACTION_TYPE.get(selected.option, "Sleep")
        idx = catalog.find_index(agent, action_type=action_type)
        if not _is_available(idx, action_mask):
            valid = catalog.valid_indices(agent)
            idx = int(valid[0]) if valid else 0
            shield_reason = "first_valid_action"

    action = catalog.for_action(agent, int(idx))
    return M16MappedAction(
        agent=agent,
        option_target=selected,
        action_index=int(idx),
        action=action,
        shield_intervened=shield_intervened,
        shield_reason=shield_reason,
    )


def option_targets_from_catalog(agent: str, catalog: ActionCatalog) -> list[M16OptionTarget]:
    return [
        option_target_from_action(action, reason="catalog")
        for action in catalog.valid_actions(agent)
    ]


def ranked_option_targets_from_entities(entity_obs: EntityObservation) -> list[M16OptionTarget]:
    targets: list[M16OptionTarget] = []
    alerted_hosts = sorted(
        (
            host
            for host in entity_obs.hosts
            if host.exists and (host.malicious_process_alert or host.network_connection_alert)
        ),
        key=lambda host: (
            -entity_obs.preference.zone_priority.get(host.subnet_id, 0.0),
            -(int(host.malicious_process_alert) + int(host.network_connection_alert)),
            host.host_id,
        ),
    )
    for host in alerted_hosts:
        targets.append(
            M16OptionTarget(
                option="InvestigateHost",
                target_kind="host",
                target_entity=host.host_id,
                reason="alerted_host",
            )
        )
        targets.append(
            M16OptionTarget(
                option="RemoveUserCompromise",
                target_kind="host",
                target_entity=host.host_id,
                reason="alerted_host",
            )
        )

    critical_repairs = sorted(
        (
            edge
            for edge in entity_obs.traffic_edges
            if edge.mission_critical and edge.intended_allowed and edge.currently_blocked
        ),
        key=lambda edge: (
            -max(
                entity_obs.preference.zone_priority.get(edge.src_subnet, 0.0),
                entity_obs.preference.zone_priority.get(edge.dst_subnet, 0.0),
            ),
            edge.src_subnet,
            edge.dst_subnet,
        ),
    )
    for edge in critical_repairs:
        targets.append(
            M16OptionTarget(
                option="AllowMissionTraffic",
                target_kind="traffic_edge",
                target_entity=f"{edge.src_subnet}->{edge.dst_subnet}",
                source_zone=edge.src_subnet,
                target_zone=edge.dst_subnet,
                reason="mission_traffic_repair",
            )
        )

    hosts = sorted(
        (host for host in entity_obs.hosts if host.exists),
        key=lambda host: (
            -entity_obs.preference.zone_priority.get(host.subnet_id, 0.0),
            host.subnet_id,
            host.host_id,
        ),
    )
    for host in hosts:
        targets.append(
            M16OptionTarget(
                option="InvestigateHost",
                target_kind="host",
                target_entity=host.host_id,
                reason="host_priority",
            )
        )
    targets.append(M16OptionTarget(option="MonitorLocal", reason="global_fallback"))
    targets.append(M16OptionTarget(option="StabilizeSleep", reason="global_fallback"))
    return targets
