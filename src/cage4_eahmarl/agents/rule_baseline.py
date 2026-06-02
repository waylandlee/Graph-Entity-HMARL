from __future__ import annotations

from collections import defaultdict
from typing import Any

from cage4_eahmarl.envs.action_catalog import ActionCatalog
from cage4_eahmarl.envs.entity_interface import EntityObservation, build_entity_observation


class RuleBaseline:
    """A conservative, explainable baseline used for debugging coordination."""

    def __init__(self, remove_after_alerts: int = 2):
        self.remove_after_alerts = remove_after_alerts
        self.alert_counts: dict[tuple[str, str], int] = defaultdict(int)
        self.restored_after_alert: set[tuple[str, str]] = set()

    def act(
        self,
        agent: str,
        obs: Any,
        env: Any,
        catalog: ActionCatalog,
        action_mask: list[bool],
    ) -> int:
        entity_obs = build_entity_observation(env, agent, obs)
        return self._choose_action(agent, entity_obs, catalog, action_mask)

    def _choose_action(
        self,
        agent: str,
        entity_obs: EntityObservation,
        catalog: ActionCatalog,
        action_mask: list[bool],
    ) -> int:
        alerted_hosts = self._ranked_alert_hosts(entity_obs)
        for host_id in alerted_hosts:
            key = (agent, host_id)
            self.alert_counts[key] += 1
            self.restored_after_alert.discard(key)

        if alerted_hosts:
            host_id = alerted_hosts[0]
            key = (agent, host_id)
            if self.alert_counts[key] >= self.remove_after_alerts:
                idx = catalog.find_index(agent, action_type="Remove", target_entity=host_id)
                if self._is_available(idx, action_mask):
                    return int(idx)
            idx = catalog.find_index(agent, action_type="Analyse", target_entity=host_id)
            if self._is_available(idx, action_mask):
                return int(idx)

        restore_idx = self._restore_cleared_alert(agent, entity_obs, catalog, action_mask)
        if restore_idx is not None:
            return restore_idx

        traffic_idx = self._traffic_control_action(agent, entity_obs, catalog, action_mask)
        if traffic_idx is not None:
            return traffic_idx

        for action_type in ("Monitor", "Sleep"):
            idx = catalog.find_index(agent, action_type=action_type)
            if self._is_available(idx, action_mask):
                return int(idx)
        return catalog.valid_indices(agent)[0] if catalog.valid_indices(agent) else 0

    def _restore_cleared_alert(
        self,
        agent: str,
        entity_obs: EntityObservation,
        catalog: ActionCatalog,
        action_mask: list[bool],
    ) -> int | None:
        active_alerts = set(self._ranked_alert_hosts(entity_obs))
        candidates = [
            host
            for host in entity_obs.hosts
            if host.host_id not in active_alerts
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
            idx = catalog.find_index(agent, action_type="Restore", target_entity=host.host_id)
            if self._is_available(idx, action_mask):
                self.restored_after_alert.add((agent, host.host_id))
                return int(idx)
        return None

    @staticmethod
    def _traffic_control_action(
        agent: str,
        entity_obs: EntityObservation,
        catalog: ActionCatalog,
        action_mask: list[bool],
    ) -> int | None:
        for edge in sorted(
            entity_obs.traffic_edges,
            key=lambda item: (not item.mission_critical, item.src_subnet, item.dst_subnet),
        ):
            if edge.mission_critical and edge.intended_allowed and edge.currently_blocked:
                idx = catalog.find_index(
                    agent,
                    action_type="AllowTrafficZone",
                    source_zone=edge.src_subnet,
                    target_zone=edge.dst_subnet,
                )
                if RuleBaseline._is_available(idx, action_mask):
                    return int(idx)

        for edge in sorted(entity_obs.traffic_edges, key=lambda item: (item.src_subnet, item.dst_subnet)):
            if not edge.mission_critical and not edge.intended_allowed and not edge.currently_blocked:
                idx = catalog.find_index(
                    agent,
                    action_type="BlockTrafficZone",
                    source_zone=edge.src_subnet,
                    target_zone=edge.dst_subnet,
                )
                if RuleBaseline._is_available(idx, action_mask):
                    return int(idx)
        return None

    @staticmethod
    def _ranked_alert_hosts(entity_obs: EntityObservation) -> list[str]:
        alerted = [
            host
            for host in entity_obs.hosts
            if host.malicious_process_alert or host.network_connection_alert
        ]
        ranked = sorted(
            alerted,
            key=lambda host: (
                -entity_obs.preference.zone_priority.get(host.subnet_id, 0.0),
                -(int(host.malicious_process_alert) + int(host.network_connection_alert)),
                host.host_id,
            ),
        )
        return [host.host_id for host in ranked]

    @staticmethod
    def _is_available(index: int | None, action_mask: list[bool]) -> bool:
        return index is not None and index < len(action_mask) and bool(action_mask[index])
