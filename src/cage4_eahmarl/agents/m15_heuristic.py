from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import asdict, dataclass
from typing import Any

from cage4_eahmarl.envs.action_catalog import ActionCatalog
from cage4_eahmarl.envs.entity_interface import (
    EntityObservation,
    HostEntity,
    TrafficEdgeEntity,
    build_entity_observation,
)


@dataclass(frozen=True)
class M15HeuristicDecision:
    reason: str
    action_type: str
    head_type: str
    target_entity: str | None = None
    source_zone: str | None = None
    target_zone: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class M15HeuristicBaseline:
    """Strong no-training baseline for M15 structured graph-action gates.

    The policy is deliberately conservative: react to observed host alerts,
    repair mission-critical connectivity, then use round-robin Analyse over
    valid graph-grounded hosts before falling back to Monitor/Sleep.
    """

    def __init__(
        self,
        *,
        remove_after_alerts: int = 2,
        enable_noncritical_blocks: bool = True,
    ):
        self.remove_after_alerts = remove_after_alerts
        self.enable_noncritical_blocks = enable_noncritical_blocks
        self.alert_counts: dict[tuple[str, str], int] = defaultdict(int)
        self.restored_after_alert: set[tuple[str, str]] = set()
        self.analyse_cursor: dict[str, int] = defaultdict(int)
        self.reason_counts: Counter[str] = Counter()
        self._last_decision: dict[str, M15HeuristicDecision] = {}

    def act(
        self,
        agent: str,
        obs: Any,
        env: Any,
        catalog: ActionCatalog,
        action_mask: list[bool],
        *,
        preference_mode: str = "static",
    ) -> int:
        entity_obs = build_entity_observation(env, agent, obs, preference_mode=preference_mode)
        index, decision = self._choose_action(agent, entity_obs, catalog, action_mask)
        self._last_decision[agent] = decision
        self.reason_counts[decision.reason] += 1
        return index

    def last_decision(self, agent: str) -> M15HeuristicDecision | None:
        return self._last_decision.get(agent)

    def _choose_action(
        self,
        agent: str,
        entity_obs: EntityObservation,
        catalog: ActionCatalog,
        action_mask: list[bool],
    ) -> tuple[int, M15HeuristicDecision]:
        host_by_id = {host.host_id: host for host in entity_obs.hosts if host.exists}
        alerted_hosts = self._ranked_alert_hosts(entity_obs, host_by_id)
        for host in alerted_hosts:
            key = (agent, host.host_id)
            self.alert_counts[key] += 1
            self.restored_after_alert.discard(key)

        for host in alerted_hosts:
            key = (agent, host.host_id)
            if self.alert_counts[key] >= self.remove_after_alerts:
                idx = self._find_host_action(agent, catalog, action_mask, "Remove", host.host_id, host_by_id)
                if idx is not None:
                    return idx, self._decision(catalog, agent, idx, "reactive_remove_alert")
            idx = self._find_host_action(agent, catalog, action_mask, "Analyse", host.host_id, host_by_id)
            if idx is not None:
                return idx, self._decision(catalog, agent, idx, "reactive_analyse_alert")
            idx = self._find_host_action(agent, catalog, action_mask, "Restore", host.host_id, host_by_id)
            if idx is not None:
                return idx, self._decision(catalog, agent, idx, "reactive_restore_alert_fallback")

        restore_idx = self._restore_cleared_alert(agent, entity_obs, catalog, action_mask, host_by_id)
        if restore_idx is not None:
            return restore_idx, self._decision(catalog, agent, restore_idx, "post_alert_restore")

        traffic_idx = self._traffic_policy_prior(agent, entity_obs, catalog, action_mask)
        if traffic_idx is not None:
            return traffic_idx, self._decision(catalog, agent, traffic_idx, "traffic_policy_prior")

        analyse_idx = self._round_robin_analyse(agent, entity_obs, catalog, action_mask, host_by_id)
        if analyse_idx is not None:
            return analyse_idx, self._decision(catalog, agent, analyse_idx, "round_robin_analyse")

        for action_type, reason in (("Monitor", "fallback_monitor"), ("Sleep", "fallback_sleep")):
            idx = catalog.find_index(agent, action_type=action_type)
            if self._is_available(idx, action_mask):
                return int(idx), self._decision(catalog, agent, int(idx), reason)
        valid = catalog.valid_indices(agent)
        idx = int(valid[0]) if valid else 0
        return idx, self._decision(catalog, agent, idx, "fallback_first_valid")

    def _restore_cleared_alert(
        self,
        agent: str,
        entity_obs: EntityObservation,
        catalog: ActionCatalog,
        action_mask: list[bool],
        host_by_id: dict[str, HostEntity],
    ) -> int | None:
        active_alerts = {host.host_id for host in self._ranked_alert_hosts(entity_obs, host_by_id)}
        candidates = [
            host
            for host in entity_obs.hosts
            if host.exists
            and host.host_id not in active_alerts
            and self.alert_counts.get((agent, host.host_id), 0) >= self.remove_after_alerts
            and (agent, host.host_id) not in self.restored_after_alert
        ]
        ranked = sorted(
            candidates,
            key=lambda host: (
                -entity_obs.preference.zone_priority.get(host.subnet_id, 0.0),
                -self.alert_counts[(agent, host.host_id)],
                host.host_id,
            ),
        )
        for host in ranked:
            idx = self._find_host_action(agent, catalog, action_mask, "Restore", host.host_id, host_by_id)
            if idx is not None:
                self.restored_after_alert.add((agent, host.host_id))
                return idx
        return None

    def _traffic_policy_prior(
        self,
        agent: str,
        entity_obs: EntityObservation,
        catalog: ActionCatalog,
        action_mask: list[bool],
    ) -> int | None:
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
            idx = self._find_traffic_action(agent, catalog, action_mask, "AllowTrafficZone", edge)
            if idx is not None:
                return idx

        if not self.enable_noncritical_blocks:
            return None
        noncritical_blocks = sorted(
            (
                edge
                for edge in entity_obs.traffic_edges
                if not edge.mission_critical and not edge.intended_allowed and not edge.currently_blocked
            ),
            key=lambda edge: (
                max(
                    entity_obs.preference.zone_priority.get(edge.src_subnet, 0.0),
                    entity_obs.preference.zone_priority.get(edge.dst_subnet, 0.0),
                ),
                edge.src_subnet,
                edge.dst_subnet,
            ),
        )
        for edge in noncritical_blocks:
            idx = self._find_traffic_action(agent, catalog, action_mask, "BlockTrafficZone", edge)
            if idx is not None:
                return idx
        return None

    def _round_robin_analyse(
        self,
        agent: str,
        entity_obs: EntityObservation,
        catalog: ActionCatalog,
        action_mask: list[bool],
        host_by_id: dict[str, HostEntity],
    ) -> int | None:
        hosts = sorted(
            (host for host in entity_obs.hosts if host.exists),
            key=lambda host: (
                -entity_obs.preference.zone_priority.get(host.subnet_id, 0.0),
                host.subnet_id,
                host.host_id,
            ),
        )
        candidates: list[tuple[HostEntity, int]] = []
        for host in hosts:
            idx = self._find_host_action(agent, catalog, action_mask, "Analyse", host.host_id, host_by_id)
            if idx is not None:
                candidates.append((host, idx))
        if not candidates:
            return None
        cursor = self.analyse_cursor[agent] % len(candidates)
        self.analyse_cursor[agent] += 1
        return int(candidates[cursor][1])

    @staticmethod
    def _ranked_alert_hosts(entity_obs: EntityObservation, host_by_id: dict[str, HostEntity]) -> list[HostEntity]:
        alerted = [
            host
            for host in entity_obs.hosts
            if host.exists
            and host.host_id in host_by_id
            and (host.malicious_process_alert or host.network_connection_alert)
        ]
        return sorted(
            alerted,
            key=lambda host: (
                -entity_obs.preference.zone_priority.get(host.subnet_id, 0.0),
                -(int(host.malicious_process_alert) + int(host.network_connection_alert)),
                host.host_id,
            ),
        )

    def _find_host_action(
        self,
        agent: str,
        catalog: ActionCatalog,
        action_mask: list[bool],
        action_type: str,
        host_id: str,
        host_by_id: dict[str, HostEntity],
    ) -> int | None:
        if host_id not in host_by_id:
            return None
        idx = catalog.find_index(agent, action_type=action_type, target_entity=host_id)
        if self._is_available(idx, action_mask):
            return int(idx)
        return None

    def _find_traffic_action(
        self,
        agent: str,
        catalog: ActionCatalog,
        action_mask: list[bool],
        action_type: str,
        edge: TrafficEdgeEntity,
    ) -> int | None:
        # Entity observations store policy rows from the responsible subnet outward.
        # Some CAGE4 action labels are action-oriented in the opposite direction,
        # so try both exact and reversed zone order while keeping the legal mask as authority.
        zone_pairs = ((edge.src_subnet, edge.dst_subnet), (edge.dst_subnet, edge.src_subnet))
        for source_zone, target_zone in zone_pairs:
            idx = catalog.find_index(
                agent,
                action_type=action_type,
                source_zone=source_zone,
                target_zone=target_zone,
            )
            if self._is_available(idx, action_mask):
                return int(idx)
        return None

    @staticmethod
    def _is_available(index: int | None, action_mask: list[bool]) -> bool:
        return index is not None and index < len(action_mask) and bool(action_mask[index])

    @staticmethod
    def _decision(catalog: ActionCatalog, agent: str, index: int, reason: str) -> M15HeuristicDecision:
        action = catalog.for_action(agent, index)
        return M15HeuristicDecision(
            reason=reason,
            action_type=action.action_type,
            head_type=action.head_type,
            target_entity=action.target_entity,
            source_zone=action.source_zone,
            target_zone=action.target_zone,
        )
