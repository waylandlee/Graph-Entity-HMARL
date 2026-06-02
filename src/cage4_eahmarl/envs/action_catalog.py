from __future__ import annotations

from dataclasses import asdict, dataclass
import re
from typing import Any, Iterable


HOST_ACTIONS = {"Analyse", "Remove", "Restore", "DeployDecoy"}
TRAFFIC_ACTIONS = {"BlockTrafficZone", "AllowTrafficZone"}
GLOBAL_ACTIONS = {"Sleep", "Monitor"}
ACTION_HEAD_TYPES = {"node", "edge", "global", "invalid"}
INTENT_ACTION_TYPES = {
    "Monitor": {"Monitor"},
    "Investigate": {"Analyse", "Monitor"},
    "Recover": {"Remove", "Restore"},
    "ControlTraffic": {"BlockTrafficZone", "AllowTrafficZone"},
    "Deceive": {"DeployDecoy"},
    "Stabilize": {"Sleep", "Monitor"},
}

_TRAFFIC_RE = re.compile(
    r"^(?P<action>BlockTrafficZone|AllowTrafficZone)\s+"
    r"(?P<dst>[a-zA-Z0-9_]+)\s+\([^)]+\)\s+<-\s+"
    r"(?P<src>[a-zA-Z0-9_]+)\s+\([^)]+\)$"
)


@dataclass(frozen=True)
class StructuredAction:
    agent: str
    index: int
    label: str
    action_type: str
    target_kind: str | None = None
    target_entity: str | None = None
    source_zone: str | None = None
    target_zone: str | None = None
    is_valid: bool = True
    is_padding: bool = False

    @property
    def head_type(self) -> str:
        return action_head_type(self.action_type, is_valid=self.is_valid and not self.is_padding)

    def to_dict(self) -> dict[str, Any]:
        data = asdict(self)
        data["head_type"] = self.head_type
        return data


def action_head_type(action_type: str, *, is_valid: bool = True) -> str:
    if not is_valid:
        return "invalid"
    if action_type in HOST_ACTIONS:
        return "node"
    if action_type in TRAFFIC_ACTIONS:
        return "edge"
    if action_type in GLOBAL_ACTIONS:
        return "global"
    return "invalid"


def parse_action_label(agent: str, index: int, label: str, mask_value: bool = True) -> StructuredAction:
    original_label = label
    is_padding = False
    is_valid = bool(mask_value)

    if label.startswith("[Padding] "):
        is_padding = True
        is_valid = False
        label = label.removeprefix("[Padding] ").strip()
    if label.startswith("[Invalid] "):
        is_valid = False
        label = label.removeprefix("[Invalid] ").strip()

    if label in {"Sleep", "Monitor"}:
        return StructuredAction(
            agent=agent,
            index=index,
            label=original_label,
            action_type=label,
            is_valid=is_valid,
            is_padding=is_padding,
        )

    traffic_match = _TRAFFIC_RE.match(label)
    if traffic_match:
        action_type = traffic_match.group("action")
        return StructuredAction(
            agent=agent,
            index=index,
            label=original_label,
            action_type=action_type,
            target_kind="traffic_edge",
            target_entity=f"{traffic_match.group('src')}->{traffic_match.group('dst')}",
            source_zone=traffic_match.group("src"),
            target_zone=traffic_match.group("dst"),
            is_valid=is_valid,
            is_padding=is_padding,
        )

    parts = label.split(maxsplit=1)
    action_type = parts[0] if parts else label
    target = parts[1] if len(parts) == 2 else None
    target_kind = "host" if action_type in HOST_ACTIONS else None
    return StructuredAction(
        agent=agent,
        index=index,
        label=original_label,
        action_type=action_type,
        target_kind=target_kind,
        target_entity=target,
        is_valid=is_valid,
        is_padding=is_padding,
    )


class ActionCatalog:
    def __init__(self, actions_by_agent: dict[str, list[StructuredAction]]):
        self.actions_by_agent = actions_by_agent
        self._by_index = {
            agent: {action.index: action for action in actions}
            for agent, actions in actions_by_agent.items()
        }

    @classmethod
    def from_env(cls, env: Any, agents: Iterable[str] | None = None) -> "ActionCatalog":
        selected_agents = list(agents or getattr(env, "possible_agents", getattr(env, "agents", [])))
        actions_by_agent: dict[str, list[StructuredAction]] = {}
        for agent in selected_agents:
            labels = list(env.action_labels(agent))
            mask = list(env.action_mask(agent))
            actions_by_agent[agent] = [
                parse_action_label(agent, idx, label, mask[idx] if idx < len(mask) else False)
                for idx, label in enumerate(labels)
            ]
        return cls(actions_by_agent)

    @property
    def agents(self) -> list[str]:
        return sorted(self.actions_by_agent)

    def __len__(self) -> int:
        return sum(len(actions) for actions in self.actions_by_agent.values())

    def for_action(self, agent: str, index: int) -> StructuredAction:
        return self._by_index[agent][int(index)]

    def labels(self, agent: str) -> list[str]:
        return [action.label for action in self.actions_by_agent[agent]]

    def valid_actions(self, agent: str) -> list[StructuredAction]:
        return [
            action
            for action in self.actions_by_agent[agent]
            if action.is_valid and not action.is_padding
        ]

    def valid_indices(self, agent: str) -> list[int]:
        return [action.index for action in self.valid_actions(agent)]

    def structured_candidates(self, agent: str, head_types: set[str] | None = None) -> list[StructuredAction]:
        allowed = head_types or ACTION_HEAD_TYPES
        return [
            action
            for action in self.valid_actions(agent)
            if action.head_type in allowed
        ]

    def sleep_index(self, agent: str) -> int:
        return self.find_index(agent, action_type="Sleep") or 0

    def by_type(self, agent: str, action_types: set[str]) -> list[StructuredAction]:
        return [
            action
            for action in self.valid_actions(agent)
            if action.action_type in action_types
        ]

    def candidates_for_intent(self, agent: str, intent: str) -> list[StructuredAction]:
        return self.by_type(agent, INTENT_ACTION_TYPES.get(intent, {"Sleep"}))

    def find_index(
        self,
        agent: str,
        action_type: str | None = None,
        target_entity: str | None = None,
        source_zone: str | None = None,
        target_zone: str | None = None,
        prefer_valid: bool = True,
    ) -> int | None:
        candidates = self.actions_by_agent[agent]
        if prefer_valid:
            candidates = [action for action in candidates if action.is_valid and not action.is_padding]
        for action in candidates:
            if action_type is not None and action.action_type != action_type:
                continue
            if target_entity is not None and action.target_entity != target_entity:
                continue
            if source_zone is not None and action.source_zone != source_zone:
                continue
            if target_zone is not None and action.target_zone != target_zone:
                continue
            return action.index
        return None

    def intent_mask(self, agent: str, intent: str, base_mask: Iterable[bool]) -> list[bool]:
        allowed_types = INTENT_ACTION_TYPES.get(intent, {"Sleep"})
        base = list(base_mask)
        mask = [
            idx < len(base)
            and bool(base[idx])
            and action.action_type in allowed_types
            and action.is_valid
            and not action.is_padding
            for idx, action in enumerate(self.actions_by_agent[agent])
        ]
        if any(mask):
            return mask
        sleep_idx = self.sleep_index(agent)
        fallback = [False] * len(self.actions_by_agent[agent])
        fallback[sleep_idx] = True
        return fallback

    def to_rows(self) -> list[dict[str, Any]]:
        rows: list[dict[str, Any]] = []
        for agent in self.agents:
            rows.extend(action.to_dict() for action in self.actions_by_agent[agent])
        return rows
