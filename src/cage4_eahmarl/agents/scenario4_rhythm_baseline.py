"""Fair Scenario4 defensive-rhythm baseline for KEEP-chasing diagnostics.

The policy intentionally uses only public Scenario4 topology/action metadata,
current observations, and its own action memory.  It does not use KEEP weights,
KEEP action traces, hidden simulator state, future red actions, or evaluator
modifications.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass, field
from typing import Any

from cage4_eahmarl.envs.action_catalog import ActionCatalog
from cage4_eahmarl.envs.entity_interface import EntityObservation, HostEntity, TrafficEdgeEntity, build_entity_observation
from cage4_eahmarl.envs.scenario4_topology import agent_responsibility_score, mission_critical_zone


@dataclass(frozen=True)
class Scenario4RhythmConfig:
    """Knobs for the public-topology rhythm baseline.

    The defaults are intentionally modest: respond to visible alerts, restore
    after own Remove actions, repair critical connectivity first, and avoid
    periodic blind Restore unless explicitly requested.
    """

    remove_after_alert_steps: int = 1
    restore_after_remove_steps: int = 1
    analyse_cooldown_steps: int = 3
    restore_cooldown_steps: int = 10
    maintenance_restore_interval: int = 0
    block_noncritical_traffic: bool = True
    allow_critical_traffic: bool = True
    prefer_remove_over_analyse: bool = True


@dataclass
class Scenario4RhythmDecision:
    action_index: int
    reason: str
    target: str = ""
    score: float = 0.0
    metadata: dict[str, object] = field(default_factory=dict)

    def to_dict(self) -> dict[str, object]:
        return {
            "action_index": self.action_index,
            "reason": self.reason,
            "target": self.target,
            "score": self.score,
            "metadata": self.metadata,
        }


class Scenario4RhythmBaseline:
    """A non-KEEP rule baseline focused on defensive action rhythm.

    Compared with ``RuleBaseline``, this baseline deliberately makes the
    remediation cycle explicit:

    1. repair visibly broken mission-critical connectivity;
    2. Remove or Analyse visible alert hosts according to public zone priority;
    3. Restore hosts after this policy has issued Remove;
    4. block clearly non-critical disallowed traffic edges;
    5. optionally perform sparse maintenance Restore; otherwise Monitor/Sleep.

    This is meant as a diagnostic lower-bound for "basic defensive rhythm", not
    as a hidden-state oracle or KEEP imitation.
    """

    def __init__(self, config: Scenario4RhythmConfig | None = None):
        self.config = config or Scenario4RhythmConfig()
        self.step_by_agent: dict[str, int] = defaultdict(int)
        self.alert_seen_step: dict[tuple[str, str], int] = {}
        self.alert_seen_count: dict[tuple[str, str], int] = defaultdict(int)
        self.last_analyse_step: dict[tuple[str, str], int] = defaultdict(lambda: -10_000)
        self.last_remove_step: dict[tuple[str, str], int] = defaultdict(lambda: -10_000)
        self.last_restore_step: dict[tuple[str, str], int] = defaultdict(lambda: -10_000)
        self.pending_restore_due_step: dict[tuple[str, str], int] = {}
        self.last_traffic_action_step: dict[tuple[str, str], int] = defaultdict(lambda: -10_000)
        self.last_decision: dict[str, Scenario4RhythmDecision] = {}

    def act(
        self,
        agent: str,
        obs: Any,
        env: Any,
        catalog: ActionCatalog,
        action_mask: list[bool],
        *,
        preference_mode: str = "history_soft",
    ) -> int:
        entity_obs = build_entity_observation(env, agent, obs, preference_mode=preference_mode)
        decision = self.choose_action(agent, entity_obs, catalog, action_mask)
        return decision.action_index

    def choose_action(
        self,
        agent: str,
        entity_obs: EntityObservation,
        catalog: ActionCatalog,
        action_mask: list[bool],
    ) -> Scenario4RhythmDecision:
        step = self.step_by_agent[agent]
        self.step_by_agent[agent] += 1
        self._observe_alerts(agent, step, entity_obs)

        decision = (
            self._allow_critical_connectivity(agent, step, entity_obs, catalog, action_mask)
            or self._respond_to_alert(agent, step, entity_obs, catalog, action_mask)
            or self._restore_after_own_remove(agent, step, entity_obs, catalog, action_mask)
            or self._block_noncritical_traffic(agent, step, entity_obs, catalog, action_mask)
            or self._maintenance_restore(agent, step, entity_obs, catalog, action_mask)
            or self._fallback(agent, catalog, action_mask)
        )
        self._record_decision(agent, step, decision)
        self.last_decision[agent] = decision
        return decision

    def _observe_alerts(self, agent: str, step: int, entity_obs: EntityObservation) -> None:
        for host in entity_obs.hosts:
            if not self._host_has_alert(host):
                continue
            key = (agent, host.host_id)
            self.alert_seen_step.setdefault(key, step)
            self.alert_seen_count[key] += 1

    def _allow_critical_connectivity(
        self,
        agent: str,
        step: int,
        entity_obs: EntityObservation,
        catalog: ActionCatalog,
        action_mask: list[bool],
    ) -> Scenario4RhythmDecision | None:
        if not self.config.allow_critical_traffic:
            return None
        for edge in self._rank_edges(entity_obs, critical_first=True):
            if not edge.mission_critical or not edge.intended_allowed or not edge.currently_blocked:
                continue
            key = (agent, f"allow:{edge.src_subnet}->{edge.dst_subnet}")
            if step - self.last_traffic_action_step[key] < 3:
                continue
            idx = catalog.find_index(
                agent,
                action_type="AllowTrafficZone",
                source_zone=edge.src_subnet,
                target_zone=edge.dst_subnet,
            )
            if self._is_available(idx, action_mask):
                return Scenario4RhythmDecision(
                    int(idx),
                    "allow_visible_mission_critical_connectivity",
                    target=f"{edge.src_subnet}->{edge.dst_subnet}",
                    score=self._edge_score(edge),
                )
        return None

    def _respond_to_alert(
        self,
        agent: str,
        step: int,
        entity_obs: EntityObservation,
        catalog: ActionCatalog,
        action_mask: list[bool],
    ) -> Scenario4RhythmDecision | None:
        active_hosts = [host for host in entity_obs.hosts if self._host_has_alert(host)]
        for host in self._rank_hosts(agent, entity_obs, active_hosts):
            key = (agent, host.host_id)
            seen_count = self.alert_seen_count.get(key, 0)
            should_remove = self.config.prefer_remove_over_analyse or seen_count >= self.config.remove_after_alert_steps
            if should_remove:
                idx = catalog.find_index(agent, action_type="Remove", target_entity=host.host_id)
                if self._is_available(idx, action_mask):
                    return Scenario4RhythmDecision(
                        int(idx),
                        "remove_visible_alert_host",
                        target=host.host_id,
                        score=self._host_score(agent, entity_obs, host),
                        metadata={"alert_seen_count": seen_count},
                    )
            if step - self.last_analyse_step[key] >= self.config.analyse_cooldown_steps:
                idx = catalog.find_index(agent, action_type="Analyse", target_entity=host.host_id)
                if self._is_available(idx, action_mask):
                    return Scenario4RhythmDecision(
                        int(idx),
                        "analyse_visible_alert_host",
                        target=host.host_id,
                        score=self._host_score(agent, entity_obs, host),
                        metadata={"alert_seen_count": seen_count},
                    )
        return None

    def _restore_after_own_remove(
        self,
        agent: str,
        step: int,
        entity_obs: EntityObservation,
        catalog: ActionCatalog,
        action_mask: list[bool],
    ) -> Scenario4RhythmDecision | None:
        active_alerts = {host.host_id for host in entity_obs.hosts if self._host_has_alert(host)}
        due_hosts = [
            host
            for host in entity_obs.hosts
            if (agent, host.host_id) in self.pending_restore_due_step
            and step >= self.pending_restore_due_step[(agent, host.host_id)]
            and host.host_id not in active_alerts
            and step - self.last_restore_step[(agent, host.host_id)] >= self.config.restore_cooldown_steps
        ]
        for host in self._rank_hosts(agent, entity_obs, due_hosts):
            idx = catalog.find_index(agent, action_type="Restore", target_entity=host.host_id)
            if self._is_available(idx, action_mask):
                return Scenario4RhythmDecision(
                    int(idx),
                    "restore_after_own_remove",
                    target=host.host_id,
                    score=self._host_score(agent, entity_obs, host),
                    metadata={"remove_step": self.last_remove_step[(agent, host.host_id)]},
                )
        return None

    def _block_noncritical_traffic(
        self,
        agent: str,
        step: int,
        entity_obs: EntityObservation,
        catalog: ActionCatalog,
        action_mask: list[bool],
    ) -> Scenario4RhythmDecision | None:
        if not self.config.block_noncritical_traffic:
            return None
        for edge in self._rank_edges(entity_obs, critical_first=False):
            if edge.mission_critical or edge.intended_allowed or edge.currently_blocked:
                continue
            if mission_critical_zone(edge.src_subnet) or mission_critical_zone(edge.dst_subnet):
                continue
            key = (agent, f"block:{edge.src_subnet}->{edge.dst_subnet}")
            if step - self.last_traffic_action_step[key] < 10:
                continue
            idx = catalog.find_index(
                agent,
                action_type="BlockTrafficZone",
                source_zone=edge.src_subnet,
                target_zone=edge.dst_subnet,
            )
            if self._is_available(idx, action_mask):
                return Scenario4RhythmDecision(
                    int(idx),
                    "block_visible_noncritical_disallowed_edge",
                    target=f"{edge.src_subnet}->{edge.dst_subnet}",
                    score=self._edge_score(edge),
                )
        return None

    def _maintenance_restore(
        self,
        agent: str,
        step: int,
        entity_obs: EntityObservation,
        catalog: ActionCatalog,
        action_mask: list[bool],
    ) -> Scenario4RhythmDecision | None:
        interval = int(self.config.maintenance_restore_interval or 0)
        if interval <= 0 or step <= 0 or step % interval != 0:
            return None
        active_alerts = {host.host_id for host in entity_obs.hosts if self._host_has_alert(host)}
        candidates = [
            host
            for host in entity_obs.hosts
            if host.host_id not in active_alerts
            and step - self.last_restore_step[(agent, host.host_id)] >= self.config.restore_cooldown_steps
        ]
        for host in self._rank_hosts(agent, entity_obs, candidates):
            idx = catalog.find_index(agent, action_type="Restore", target_entity=host.host_id)
            if self._is_available(idx, action_mask):
                return Scenario4RhythmDecision(
                    int(idx),
                    "maintenance_restore_public_topology_schedule",
                    target=host.host_id,
                    score=self._host_score(agent, entity_obs, host),
                    metadata={"interval": interval},
                )
        return None

    def _fallback(self, agent: str, catalog: ActionCatalog, action_mask: list[bool]) -> Scenario4RhythmDecision:
        for action_type, reason in (("Monitor", "fallback_monitor"), ("Sleep", "fallback_sleep")):
            idx = catalog.find_index(agent, action_type=action_type)
            if self._is_available(idx, action_mask):
                return Scenario4RhythmDecision(int(idx), reason)
        valid = catalog.valid_indices(agent)
        return Scenario4RhythmDecision(int(valid[0]) if valid else 0, "fallback_first_valid")

    def _record_decision(self, agent: str, step: int, decision: Scenario4RhythmDecision) -> None:
        key = (agent, decision.target)
        if decision.reason == "analyse_visible_alert_host":
            self.last_analyse_step[key] = step
        elif decision.reason == "remove_visible_alert_host":
            self.last_remove_step[key] = step
            self.pending_restore_due_step[key] = step + max(1, self.config.restore_after_remove_steps)
        elif decision.reason in {"restore_after_own_remove", "maintenance_restore_public_topology_schedule"}:
            self.last_restore_step[key] = step
            self.pending_restore_due_step.pop(key, None)
        elif decision.reason.startswith("allow_"):
            self.last_traffic_action_step[(agent, f"allow:{decision.target}")] = step
        elif decision.reason.startswith("block_"):
            self.last_traffic_action_step[(agent, f"block:{decision.target}")] = step

    def _rank_hosts(self, agent: str, entity_obs: EntityObservation, hosts: list[HostEntity]) -> list[HostEntity]:
        return sorted(
            hosts,
            key=lambda host: (
                -self._host_score(agent, entity_obs, host),
                host.host_id,
            ),
        )

    def _rank_edges(self, entity_obs: EntityObservation, *, critical_first: bool) -> list[TrafficEdgeEntity]:
        return sorted(
            entity_obs.traffic_edges,
            key=lambda edge: (
                not edge.mission_critical if critical_first else edge.mission_critical,
                -self._edge_score(edge),
                edge.src_subnet,
                edge.dst_subnet,
            ),
        )

    @staticmethod
    def _host_has_alert(host: HostEntity) -> bool:
        return bool(host.malicious_process_alert or host.network_connection_alert)

    @staticmethod
    def _edge_score(edge: TrafficEdgeEntity) -> float:
        score = 0.0
        if edge.mission_critical:
            score += 2.0
        if edge.currently_blocked != (not edge.intended_allowed):
            score += 1.0
        return score

    @staticmethod
    def _host_score(agent: str, entity_obs: EntityObservation, host: HostEntity) -> float:
        priority = float(entity_obs.preference.zone_priority.get(host.subnet_id, 0.0))
        responsibility = agent_responsibility_score(agent, host.subnet_id)
        alerts = float(host.malicious_process_alert) + float(host.network_connection_alert)
        server_bonus = 0.25 if "server_host" in host.host_id else 0.0
        return 2.0 * priority + responsibility + alerts + server_bonus

    @staticmethod
    def _is_available(index: int | None, action_mask: list[bool]) -> bool:
        return index is not None and index < len(action_mask) and bool(action_mask[index])
