from __future__ import annotations

from dataclasses import asdict, dataclass, replace
from typing import Any


@dataclass(frozen=True)
class MissionPreference:
    agent: str
    mission_phase: int
    responsible_zones: list[str]
    zone_priority: dict[str, float]
    action_authority: dict[str, bool]
    business_disruption_tolerance: float
    response_aggressiveness: float
    traffic_control_tolerance: float
    critical_block_tolerance: float
    traffic_guard_enabled: bool = False
    traffic_guard_mode: str = "none"
    recent_conflict_count: int = 0
    recent_conflict_types: dict[str, int] | None = None
    recent_traffic_conflict_count: int = 0
    recent_restore_overload_count: int = 0
    critical_alert_count: int = 0
    original_mission_phase: int | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _priority_for_zone(zone: str, mission_phase: int) -> float:
    zone = zone.lower()
    if mission_phase == 1 and ("restricted_zone_a" in zone or "operational_zone_a" in zone):
        return 1.0
    if mission_phase == 2 and ("restricted_zone_b" in zone or "operational_zone_b" in zone):
        return 1.0
    if "restricted_zone" in zone or "operational_zone" in zone:
        return 0.65
    if "public_access" in zone or "contractor" in zone:
        return 0.35
    return 0.2


def build_static_preference(
    agent: str,
    mission_phase: int,
    responsible_zones: list[str],
    recent_conflict_count: int = 0,
    recent_conflict_types: dict[str, int] | None = None,
    critical_alert_count: int = 0,
) -> MissionPreference:
    zone_priority = {zone: _priority_for_zone(zone, mission_phase) for zone in responsible_zones}
    high_priority = max(zone_priority.values(), default=0.2)
    traffic_tolerance = 0.3 if high_priority >= 0.9 else 0.55
    critical_block_tolerance = 0.05 if high_priority >= 0.9 else 0.25
    conflict_types = recent_conflict_types or {}
    return MissionPreference(
        agent=agent,
        mission_phase=mission_phase,
        responsible_zones=responsible_zones,
        zone_priority=zone_priority,
        action_authority={
            "Sleep": True,
            "Monitor": True,
            "Analyse": True,
            "Remove": True,
            "Restore": True,
            "DeployDecoy": True,
            "BlockTrafficZone": True,
            "AllowTrafficZone": True,
        },
        business_disruption_tolerance=0.25 if high_priority >= 0.9 else 0.5,
        response_aggressiveness=0.8 if high_priority >= 0.9 else 0.55,
        traffic_control_tolerance=traffic_tolerance,
        critical_block_tolerance=critical_block_tolerance,
        recent_conflict_count=recent_conflict_count,
        recent_conflict_types=conflict_types,
        recent_traffic_conflict_count=_traffic_conflicts(conflict_types),
        recent_restore_overload_count=conflict_types.get("restore_overload", 0),
        critical_alert_count=critical_alert_count,
    )


def build_legacy_history_preference(
    agent: str,
    mission_phase: int,
    responsible_zones: list[str],
    recent_conflict_count: int = 0,
    recent_conflict_types: dict[str, int] | None = None,
    critical_alert_count: int = 0,
) -> MissionPreference:
    pref = build_static_preference(
        agent,
        mission_phase,
        responsible_zones,
        recent_conflict_count=recent_conflict_count,
        recent_conflict_types=recent_conflict_types,
        critical_alert_count=critical_alert_count,
    )
    conflict_types = recent_conflict_types or {}
    authority = dict(pref.action_authority)
    tolerance = pref.business_disruption_tolerance
    aggressiveness = pref.response_aggressiveness
    traffic_tolerance = pref.traffic_control_tolerance
    critical_block_tolerance = pref.critical_block_tolerance

    traffic_conflicts = _traffic_conflicts(conflict_types)
    if traffic_conflicts > 0:
        aggressiveness = max(0.2, aggressiveness - 0.15 * min(traffic_conflicts, 3))
        traffic_tolerance = max(0.1, traffic_tolerance - 0.1 * min(traffic_conflicts, 3))
    if traffic_conflicts >= 2:
        authority["BlockTrafficZone"] = False
        authority["AllowTrafficZone"] = False

    restore_conflicts = conflict_types.get("restore_overload", 0)
    if restore_conflicts > 0:
        tolerance = max(0.15, tolerance - 0.1 * min(restore_conflicts, 3))
    if restore_conflicts >= 2:
        authority["Restore"] = False

    if critical_alert_count > 0:
        aggressiveness = min(1.0, aggressiveness + 0.1 * min(critical_alert_count, 3))

    return replace(
        pref,
        action_authority=authority,
        business_disruption_tolerance=tolerance,
        response_aggressiveness=aggressiveness,
        traffic_control_tolerance=traffic_tolerance,
        critical_block_tolerance=critical_block_tolerance,
        recent_traffic_conflict_count=traffic_conflicts,
        recent_restore_overload_count=restore_conflicts,
    )


def build_history_preference(
    agent: str,
    mission_phase: int,
    responsible_zones: list[str],
    recent_conflict_count: int = 0,
    recent_conflict_types: dict[str, int] | None = None,
    critical_alert_count: int = 0,
) -> MissionPreference:
    pref = build_legacy_history_preference(
        agent,
        mission_phase,
        responsible_zones,
        recent_conflict_count=recent_conflict_count,
        recent_conflict_types=recent_conflict_types,
        critical_alert_count=critical_alert_count,
    )
    conflict_types = recent_conflict_types or {}
    traffic_conflicts = _traffic_conflicts(conflict_types)
    mission_critical_blocks = conflict_types.get("mission_critical_block", 0)
    restore_conflicts = conflict_types.get("restore_overload", 0)

    traffic_tolerance = pref.traffic_control_tolerance
    critical_block_tolerance = pref.critical_block_tolerance
    aggressiveness = pref.response_aggressiveness
    authority = dict(pref.action_authority)

    if traffic_conflicts > 0:
        traffic_tolerance = max(0.05, traffic_tolerance - 0.15 * min(traffic_conflicts, 3))
        aggressiveness = max(0.15, aggressiveness - 0.1 * min(traffic_conflicts, 3))
    if mission_critical_blocks > 0:
        critical_block_tolerance = max(0.0, critical_block_tolerance - 0.05 * min(mission_critical_blocks, 3))
    if traffic_conflicts >= 2:
        authority["BlockTrafficZone"] = False
    if traffic_conflicts >= 3:
        authority["AllowTrafficZone"] = False

    # Critical alerts should favor analysis/recovery pressure, not make critical blocking easier.
    if critical_alert_count > 0:
        critical_block_tolerance = min(critical_block_tolerance, pref.critical_block_tolerance)

    return replace(
        pref,
        action_authority=authority,
        response_aggressiveness=aggressiveness,
        traffic_control_tolerance=traffic_tolerance,
        critical_block_tolerance=critical_block_tolerance,
        traffic_guard_enabled=True,
        traffic_guard_mode="hard",
        recent_traffic_conflict_count=traffic_conflicts,
        recent_restore_overload_count=restore_conflicts,
    )


def build_soft_history_preference(
    agent: str,
    mission_phase: int,
    responsible_zones: list[str],
    recent_conflict_count: int = 0,
    recent_conflict_types: dict[str, int] | None = None,
    critical_alert_count: int = 0,
) -> MissionPreference:
    pref = build_history_preference(
        agent,
        mission_phase,
        responsible_zones,
        recent_conflict_count=recent_conflict_count,
        recent_conflict_types=recent_conflict_types,
        critical_alert_count=critical_alert_count,
    )
    authority = dict(pref.action_authority)
    authority["BlockTrafficZone"] = True
    authority["AllowTrafficZone"] = True
    return replace(
        pref,
        action_authority=authority,
        traffic_guard_enabled=False,
        traffic_guard_mode="soft",
    )


def build_preference(
    agent: str,
    mission_phase: int,
    responsible_zones: list[str],
    mode: str = "static",
    recent_conflict_count: int = 0,
    recent_conflict_types: dict[str, int] | None = None,
    critical_alert_count: int = 0,
) -> MissionPreference:
    if mode == "static":
        return build_static_preference(
            agent,
            mission_phase,
            responsible_zones,
            recent_conflict_count=recent_conflict_count,
            recent_conflict_types=recent_conflict_types,
            critical_alert_count=critical_alert_count,
        )
    if mode == "history":
        return build_history_preference(
            agent,
            mission_phase,
            responsible_zones,
            recent_conflict_count=recent_conflict_count,
            recent_conflict_types=recent_conflict_types,
            critical_alert_count=critical_alert_count,
        )
    if mode == "history_soft":
        return build_soft_history_preference(
            agent,
            mission_phase,
            responsible_zones,
            recent_conflict_count=recent_conflict_count,
            recent_conflict_types=recent_conflict_types,
            critical_alert_count=critical_alert_count,
        )
    if mode == "history_legacy":
        return build_legacy_history_preference(
            agent,
            mission_phase,
            responsible_zones,
            recent_conflict_count=recent_conflict_count,
            recent_conflict_types=recent_conflict_types,
            critical_alert_count=critical_alert_count,
        )
    if mode == "shifted_history":
        return _shifted_preference(
            build_history_preference,
            agent,
            mission_phase,
            responsible_zones,
            recent_conflict_count=recent_conflict_count,
            recent_conflict_types=recent_conflict_types,
            critical_alert_count=critical_alert_count,
        )
    if mode == "shifted_history_soft":
        return _shifted_preference(
            build_soft_history_preference,
            agent,
            mission_phase,
            responsible_zones,
            recent_conflict_count=recent_conflict_count,
            recent_conflict_types=recent_conflict_types,
            critical_alert_count=critical_alert_count,
        )
    if mode == "shifted_history_legacy":
        return _shifted_preference(
            build_legacy_history_preference,
            agent,
            mission_phase,
            responsible_zones,
            recent_conflict_count=recent_conflict_count,
            recent_conflict_types=recent_conflict_types,
            critical_alert_count=critical_alert_count,
        )
    if mode == "none":
        conflict_types = recent_conflict_types or {}
        return MissionPreference(
            agent=agent,
            mission_phase=mission_phase,
            responsible_zones=responsible_zones,
            zone_priority={zone: 0.0 for zone in responsible_zones},
            action_authority={
                "Sleep": True,
                "Monitor": True,
                "Analyse": True,
                "Remove": True,
                "Restore": True,
                "DeployDecoy": True,
                "BlockTrafficZone": True,
                "AllowTrafficZone": True,
            },
            business_disruption_tolerance=0.5,
            response_aggressiveness=0.5,
            traffic_control_tolerance=0.5,
            critical_block_tolerance=0.5,
            recent_conflict_count=recent_conflict_count,
            recent_conflict_types=conflict_types,
            recent_traffic_conflict_count=_traffic_conflicts(conflict_types),
            recent_restore_overload_count=conflict_types.get("restore_overload", 0),
            critical_alert_count=critical_alert_count,
        )
    if mode == "shifted":
        return _shifted_preference(
            build_static_preference,
            agent,
            mission_phase,
            responsible_zones,
            recent_conflict_count=recent_conflict_count,
            recent_conflict_types=recent_conflict_types,
            critical_alert_count=critical_alert_count,
        )
    raise ValueError(f"Unknown preference mode: {mode}")


def _shifted_mission_phase(mission_phase: int) -> int:
    return 2 if mission_phase == 1 else 1 if mission_phase == 2 else 0


def _shifted_preference(builder: Any, agent: str, mission_phase: int, responsible_zones: list[str], **kwargs: Any) -> MissionPreference:
    shifted_phase = _shifted_mission_phase(mission_phase)
    pref = builder(agent, shifted_phase, responsible_zones, **kwargs)
    return replace(pref, original_mission_phase=mission_phase)


def preference_vector(preference: MissionPreference) -> list[float]:
    max_priority = max(preference.zone_priority.values(), default=0.0)
    mean_priority = sum(preference.zone_priority.values()) / max(1, len(preference.zone_priority))
    return [
        float(max_priority),
        float(mean_priority),
        float(preference.business_disruption_tolerance),
        float(preference.response_aggressiveness),
        min(float(preference.recent_conflict_count) / 10.0, 1.0),
        min(float(preference.critical_alert_count) / 10.0, 1.0),
        float(preference.traffic_control_tolerance),
        float(preference.critical_block_tolerance),
        min(float(preference.recent_traffic_conflict_count) / 10.0, 1.0),
        min(float(preference.recent_restore_overload_count) / 10.0, 1.0),
    ]


def _traffic_conflicts(conflict_types: dict[str, int]) -> int:
    return conflict_types.get("firewall_contradiction", 0) + conflict_types.get("mission_critical_block", 0)


@dataclass(frozen=True)
class PreferenceActionMaskResult:
    mask: list[bool]
    blocked_actions: list[dict[str, Any]]


def apply_preference_action_mask(catalog: Any, agent: str, mask: list[bool], preference: MissionPreference) -> list[bool]:
    return preference_action_mask_result(catalog, agent, mask, preference).mask


def preference_action_mask_result(
    catalog: Any,
    agent: str,
    mask: list[bool],
    preference: MissionPreference,
) -> PreferenceActionMaskResult:
    guarded = list(mask)
    blocked_actions: list[dict[str, Any]] = []
    for index, allowed in enumerate(mask):
        if not allowed:
            continue
        action = catalog.for_action(agent, index)
        if not preference.action_authority.get(action.action_type, True):
            guarded[index] = False
            blocked_actions.append(_action_record(action, "authority"))
            continue
        if preference.traffic_guard_enabled and preference.traffic_guard_mode == "hard" and _preference_block_violation(action, preference):
            guarded[index] = False
            blocked_actions.append(_action_record(action, "critical_block_guard"))
    if not any(guarded):
        guarded[catalog.sleep_index(agent)] = True
    return PreferenceActionMaskResult(mask=guarded, blocked_actions=blocked_actions)


def preference_action_penalties(
    catalog: Any,
    agent: str,
    mask: list[bool],
    preference: MissionPreference,
    soft_penalty: float = 5.0,
) -> tuple[list[float], list[dict[str, Any]]]:
    penalties = [0.0 for _ in mask]
    penalized_actions: list[dict[str, Any]] = []
    if preference.traffic_guard_mode != "soft":
        return penalties, penalized_actions
    for index, allowed in enumerate(mask):
        if not allowed:
            continue
        action = catalog.for_action(agent, index)
        if _preference_block_violation(action, preference):
            penalties[index] = float(soft_penalty)
            penalized_actions.append(
                _action_record(
                    action,
                    "critical_block_soft_penalty",
                    penalty=soft_penalty,
                    zone_priority=_block_zone_priority(action, preference),
                    critical_block_tolerance=preference.critical_block_tolerance,
                    business_disruption_tolerance=preference.business_disruption_tolerance,
                    traffic_control_tolerance=preference.traffic_control_tolerance,
                    **_shift_penalty_context(preference),
                )
            )
            continue

        if action.action_type == "Restore":
            restore_penalty = _restore_soft_penalty(preference, soft_penalty)
            if restore_penalty < 0.25:
                continue
            penalties[index] = restore_penalty
            penalized_actions.append(
                _action_record(
                    action,
                    "restore_disruption_soft_penalty",
                    penalty=restore_penalty,
                    critical_alert_count=preference.critical_alert_count,
                    recent_restore_overload_count=preference.recent_restore_overload_count,
                    business_disruption_tolerance=preference.business_disruption_tolerance,
                    response_aggressiveness=preference.response_aggressiveness,
                    **_shift_penalty_context(preference),
                )
            )
            continue

        if action.action_type != "BlockTrafficZone":
            continue
        zone_priority = _block_zone_priority(action, preference)
        if zone_priority < 0.5:
            continue
        graded_penalty = min(
            float(soft_penalty),
            float(soft_penalty)
            * (
                0.6 * max(0.0, zone_priority - float(preference.critical_block_tolerance))
                + 0.3 * zone_priority * (1.0 - float(preference.business_disruption_tolerance))
                + 0.1 * (1.0 - float(preference.traffic_control_tolerance))
            ),
        )
        if graded_penalty < 0.25:
            continue
        penalties[index] = graded_penalty
        penalized_actions.append(
            _action_record(
                action,
                "traffic_disruption_soft_penalty",
                penalty=graded_penalty,
                zone_priority=zone_priority,
                critical_block_tolerance=preference.critical_block_tolerance,
                business_disruption_tolerance=preference.business_disruption_tolerance,
                traffic_control_tolerance=preference.traffic_control_tolerance,
                **_shift_penalty_context(preference),
            )
        )
    return penalties, penalized_actions


def relation_action_penalties(
    catalog: Any,
    agent: str,
    mask: list[bool],
    preference: MissionPreference,
    graph_context: Any,
    relation_penalty: float = 2.0,
) -> tuple[list[float], list[dict[str, Any]]]:
    penalties = [0.0 for _ in mask]
    penalized_actions: list[dict[str, Any]] = []
    if relation_penalty <= 0.0:
        return penalties, penalized_actions
    critical_edges = _critical_hetero_traffic_edges(graph_context)
    if not critical_edges:
        return penalties, penalized_actions
    for index, allowed in enumerate(mask):
        if not allowed:
            continue
        action = catalog.for_action(agent, index)
        if action.action_type != "BlockTrafficZone":
            continue
        edge = critical_edges.get((action.source_zone or "", action.target_zone or ""))
        if edge is None:
            edge = critical_edges.get(("*", action.target_zone or ""))
        if edge is None:
            continue
        zone_priority = _block_zone_priority(action, preference)
        low_tolerance = 1.0 - float(preference.traffic_control_tolerance)
        risk = float(edge["mission_critical"]) * (1.0 + 0.5 * zone_priority + 0.25 * low_tolerance)
        penalty = float(relation_penalty) * risk
        if penalty < 0.25:
            continue
        penalties[index] = penalty
        penalized_actions.append(
            _action_record(
                action,
                "relation_critical_block_penalty",
                penalty=penalty,
                relation_type="subnet_traffic",
                relation_mission_critical=edge["mission_critical"],
                relation_currently_blocked=edge["currently_blocked"],
                relation_penalty_coef=float(relation_penalty),
                zone_priority=zone_priority,
                traffic_control_tolerance=preference.traffic_control_tolerance,
            )
        )
    return penalties, penalized_actions


def combine_action_penalties(
    catalog: Any,
    agent: str,
    mask: list[bool],
    preference: MissionPreference,
    graph_context: Any | None = None,
    relation_action_penalty_coef: float = 0.0,
    soft_penalty: float = 5.0,
) -> tuple[list[float], list[dict[str, Any]]]:
    penalties, penalized_actions = preference_action_penalties(
        catalog,
        agent,
        mask,
        preference,
        soft_penalty=soft_penalty,
    )
    relation_penalties, relation_penalized = relation_action_penalties(
        catalog,
        agent,
        mask,
        preference,
        graph_context,
        relation_penalty=relation_action_penalty_coef,
    )
    if relation_penalized:
        penalties = [float(base) + float(extra) for base, extra in zip(penalties, relation_penalties, strict=False)]
        penalized_actions.extend(relation_penalized)
    return penalties, penalized_actions


def _critical_hetero_traffic_edges(graph_context: Any) -> dict[tuple[str, str], dict[str, float]]:
    graph = _graph_context_dict(graph_context)
    agent_context = graph.get("agent_context") if isinstance(graph.get("agent_context"), dict) else {}
    graph_mode = str(agent_context.get("graph_mode", graph.get("graph_mode", "")))
    if not graph_mode.startswith("hetero_"):
        return {}
    node_priorities = _hetero_subnet_priorities(graph)
    edge_ids = _sequence_or_empty(graph.get("edge_ids"))
    edge_features = _sequence_or_empty(graph.get("edge_features"))
    critical_edges: dict[tuple[str, str], dict[str, float]] = {}
    for edge_id, features in zip(edge_ids, edge_features, strict=False):
        if not isinstance(edge_id, (list, tuple)) or len(edge_id) != 2:
            continue
        values = _feature_values(features)
        if len(values) < 3:
            continue
        relation_type = float(values[0])
        if abs(relation_type - 0.50) > 1e-3:
            continue
        src = _strip_node_prefix(str(edge_id[0]))
        dst = _strip_node_prefix(str(edge_id[1]))
        mission_critical = max(
            float(values[2]),
            float(node_priorities.get(src, 0.0)),
            float(node_priorities.get(dst, 0.0)),
        )
        if mission_critical <= 0.0:
            continue
        key = (src, dst)
        critical_edges[key] = {
            "currently_blocked": float(values[1]),
            "mission_critical": mission_critical,
        }
    for subnet, priority in node_priorities.items():
        if float(priority) < 0.5:
            continue
        critical_edges.setdefault(
            ("*", subnet),
            {
                "currently_blocked": 0.0,
                "mission_critical": float(priority),
            },
        )
    return critical_edges


def _hetero_subnet_priorities(graph: dict[str, Any]) -> dict[str, float]:
    node_ids = _sequence_or_empty(graph.get("node_ids"))
    node_features = _sequence_or_empty(graph.get("node_features"))
    priorities: dict[str, float] = {}
    for node_id, features in zip(node_ids, node_features, strict=False):
        node_id = str(node_id)
        if not node_id.startswith("subnet:"):
            continue
        values = _feature_values(features)
        if len(values) < 3:
            continue
        priorities[_strip_node_prefix(node_id)] = float(values[2])
    return priorities


def _sequence_or_empty(value: Any) -> Any:
    if value is None:
        return []
    return value.tolist() if hasattr(value, "tolist") else value


def _feature_values(features: Any) -> list[Any]:
    values = features.tolist() if hasattr(features, "tolist") else features
    return list(values) if isinstance(values, (list, tuple)) else []


def _graph_context_dict(graph_context: Any) -> dict[str, Any]:
    if graph_context is None:
        return {}
    if isinstance(graph_context, dict):
        return graph_context
    to_dict = getattr(graph_context, "to_dict", None)
    if callable(to_dict):
        return dict(to_dict())
    return {}


def _strip_node_prefix(value: str) -> str:
    return value.split(":", 1)[1] if ":" in value else value


def _restore_soft_penalty(preference: MissionPreference, soft_penalty: float) -> float:
    if preference.critical_alert_count > 0:
        return 0.0
    overload = min(float(preference.recent_restore_overload_count) / 5.0, 1.0)
    caution = 1.0 - float(preference.business_disruption_tolerance)
    restraint = 1.0 - float(preference.response_aggressiveness)
    return min(float(soft_penalty), 1.25 * caution + 0.75 * restraint + overload)


def _preference_block_violation(action: Any, preference: MissionPreference) -> bool:
    if action.action_type != "BlockTrafficZone":
        return False
    return _block_zone_priority(action, preference) >= 0.9 and preference.critical_block_tolerance <= 0.1


def _block_zone_priority(action: Any, preference: MissionPreference) -> float:
    source_priority = preference.zone_priority.get(action.source_zone or "", 0.0)
    target_priority = preference.zone_priority.get(action.target_zone or "", 0.0)
    return max(float(source_priority), float(target_priority))


def _action_record(action: Any, reason: str, penalty: float | None = None, **extra: Any) -> dict[str, Any]:
    record = {
        "index": action.index,
        "label": action.label,
        "action_type": action.action_type,
        "target_entity": action.target_entity,
        "source_zone": action.source_zone,
        "target_zone": action.target_zone,
        "reason": reason,
    }
    if penalty is not None:
        record["penalty"] = penalty
    record.update(extra)
    return record


def _shift_penalty_context(preference: MissionPreference) -> dict[str, int]:
    if preference.original_mission_phase is None:
        return {}
    return {
        "original_mission_phase": int(preference.original_mission_phase),
        "shifted_mission_phase": int(preference.mission_phase),
    }
