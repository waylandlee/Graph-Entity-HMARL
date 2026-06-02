from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

import numpy as np


NUM_SUBNETS = 9
MAX_HOSTS_PER_SUBNET = 16
MESSAGE_BITS = 32
BLOCK_SIZE = NUM_SUBNETS + NUM_SUBNETS + NUM_SUBNETS + MAX_HOSTS_PER_SUBNET + MAX_HOSTS_PER_SUBNET


@dataclass(frozen=True)
class SliceSpec:
    name: str
    start: int
    stop: int

    def values(self, obs: np.ndarray) -> np.ndarray:
        return obs[self.start : self.stop]

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


@dataclass(frozen=True)
class ObservationSchema:
    agent: str
    obs_length: int
    block_count: int
    mission_phase: SliceSpec
    subnet_blocks: list[dict[str, SliceSpec]]
    messages: SliceSpec

    def to_dict(self) -> dict[str, Any]:
        return {
            "agent": self.agent,
            "obs_length": self.obs_length,
            "block_count": self.block_count,
            "mission_phase": self.mission_phase.to_dict(),
            "subnet_blocks": [
                {name: spec.to_dict() for name, spec in block.items()}
                for block in self.subnet_blocks
            ],
            "messages": self.messages.to_dict(),
        }


def infer_block_count(agent: str, obs_length: int) -> int:
    if obs_length < 1 + MESSAGE_BITS:
        raise ValueError(f"Observation too short for {agent}: {obs_length}")
    middle = obs_length - 1 - MESSAGE_BITS
    if middle % BLOCK_SIZE != 0:
        raise ValueError(
            f"Observation length {obs_length} cannot be split into CAGE4 flat blocks"
        )
    return middle // BLOCK_SIZE


def build_observation_schema(agent: str, obs_length: int | None = None) -> ObservationSchema:
    if obs_length is None:
        obs_length = 1 + (3 if agent == "blue_agent_4" else 1) * BLOCK_SIZE + MESSAGE_BITS
    block_count = infer_block_count(agent, obs_length)
    mission = SliceSpec("mission_phase", 0, 1)
    blocks: list[dict[str, SliceSpec]] = []
    cursor = 1
    for block_idx in range(block_count):
        prefix = f"subnet_block_{block_idx}"
        block: dict[str, SliceSpec] = {}
        block["subnet_one_hot"] = SliceSpec(f"{prefix}.subnet_one_hot", cursor, cursor + NUM_SUBNETS)
        cursor += NUM_SUBNETS
        block["blocked_subnets"] = SliceSpec(f"{prefix}.blocked_subnets", cursor, cursor + NUM_SUBNETS)
        cursor += NUM_SUBNETS
        block["comms_policy"] = SliceSpec(f"{prefix}.comms_policy", cursor, cursor + NUM_SUBNETS)
        cursor += NUM_SUBNETS
        block["malicious_processes"] = SliceSpec(
            f"{prefix}.malicious_processes", cursor, cursor + MAX_HOSTS_PER_SUBNET
        )
        cursor += MAX_HOSTS_PER_SUBNET
        block["network_connections"] = SliceSpec(
            f"{prefix}.network_connections", cursor, cursor + MAX_HOSTS_PER_SUBNET
        )
        cursor += MAX_HOSTS_PER_SUBNET
        blocks.append(block)
    messages = SliceSpec("messages", cursor, cursor + MESSAGE_BITS)
    return ObservationSchema(agent, obs_length, block_count, mission, blocks, messages)


def split_observation(obs: np.ndarray | list[int], schema: ObservationSchema) -> dict[str, Any]:
    array = np.asarray(obs)
    if array.shape[0] != schema.obs_length:
        raise ValueError(
            f"Observation length mismatch for {schema.agent}: "
            f"expected {schema.obs_length}, got {array.shape[0]}"
        )
    blocks = []
    for block in schema.subnet_blocks:
        blocks.append({name: spec.values(array).astype(int).tolist() for name, spec in block.items()})
    return {
        "mission_phase": int(schema.mission_phase.values(array)[0]),
        "subnet_blocks": blocks,
        "messages": schema.messages.values(array).astype(int).tolist(),
    }
