from __future__ import annotations

import hashlib
from typing import Any

import numpy as np

from cage4_eahmarl.envs.observation_schema import ObservationSchema, build_observation_schema


def apply_observation_perturbation(
    observations: dict[str, Any],
    mode: str = "none",
    seed: int = 0,
) -> dict[str, np.ndarray]:
    if mode in {"none", "default_eval", "unseen_seed_eval", "mission_preference_shift"}:
        return {agent: np.asarray(obs).copy() for agent, obs in observations.items()}
    if mode != "host_alert_order_perturb":
        raise ValueError(f"Unknown observation perturbation mode: {mode}")
    return {
        agent: perturb_host_alert_order(agent, np.asarray(obs), seed)
        for agent, obs in observations.items()
    }


def perturb_host_alert_order(agent: str, obs: np.ndarray, seed: int) -> np.ndarray:
    output = np.asarray(obs).copy()
    schema = build_observation_schema(agent, int(output.shape[0]))
    for block_index, block in enumerate(schema.subnet_blocks):
        proc = block["malicious_processes"]
        conn = block["network_connections"]
        order = _stable_permutation(proc.stop - proc.start, agent, block_index, seed)
        output[proc.start : proc.stop] = output[proc.start : proc.stop][order]
        output[conn.start : conn.stop] = output[conn.start : conn.stop][order]
    return output


def scenario_to_perturbation(eval_scenario: str) -> str:
    if eval_scenario == "host_alert_order_perturb":
        return "host_alert_order_perturb"
    return "none"


def scenario_to_preference_mode(eval_scenario: str, default_mode: str) -> str:
    if eval_scenario == "mission_preference_shift":
        return {
            "none": "none",
            "static": "shifted",
            "history": "shifted_history",
            "history_legacy": "shifted_history_legacy",
            "history_soft": "shifted_history_soft",
        }.get(default_mode, default_mode)
    return default_mode


def _stable_permutation(length: int, agent: str, block_index: int, seed: int) -> np.ndarray:
    digest = hashlib.sha256(f"{agent}:{block_index}:{seed}".encode("utf-8")).hexdigest()
    rng_seed = int(digest[:8], 16)
    rng = np.random.default_rng(rng_seed)
    return rng.permutation(length)
