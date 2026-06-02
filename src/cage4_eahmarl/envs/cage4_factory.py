from __future__ import annotations
import os

from dataclasses import dataclass
from pathlib import Path
import random
import sys
from typing import Any

import numpy as np


DEFAULT_CAGE4_ROOT = Path(os.environ.get("CAGE4_ROOT", "/path/to/cage4"))


@dataclass(frozen=True)
class Cage4EnvConfig:
    cage4_root: Path | str = DEFAULT_CAGE4_ROOT
    steps: int = 500
    pad_spaces: bool = False


def ensure_cage4_path(cage4_root: Path | str = DEFAULT_CAGE4_ROOT) -> Path:
    root = Path(cage4_root).expanduser().resolve()
    if not root.exists():
        raise FileNotFoundError(f"CAGE4 root does not exist: {root}")
    root_str = str(root)
    if root_str not in sys.path:
        sys.path.insert(0, root_str)
    return root


def make_cage4_env(config: Cage4EnvConfig | None = None) -> Any:
    cfg = config or Cage4EnvConfig()
    ensure_cage4_path(cfg.cage4_root)

    from CybORG import CybORG
    from CybORG.Agents.SimpleAgents.ConstantAgent import SleepAgent
    from CybORG.Agents.SimpleAgents.EnterpriseGreenAgent import EnterpriseGreenAgent
    from CybORG.Agents.SimpleAgents.FiniteStateRedAgent import FiniteStateRedAgent
    from CybORG.Agents.Wrappers import BlueEnterpriseWrapper
    from CybORG.Simulator.Scenarios.EnterpriseScenarioGenerator import (
        EnterpriseScenarioGenerator,
    )

    scenario_generator = EnterpriseScenarioGenerator(
        blue_agent_class=SleepAgent,
        green_agent_class=EnterpriseGreenAgent,
        red_agent_class=FiniteStateRedAgent,
        steps=cfg.steps,
    )
    cyborg = CybORG(scenario_generator=scenario_generator)
    return BlueEnterpriseWrapper(cyborg, pad_spaces=cfg.pad_spaces)


def reset_env(env: Any, seed: int | None = None) -> tuple[dict[str, np.ndarray], dict]:
    return env.reset(seed=seed)


def blue_agents(env: Any) -> list[str]:
    agents = getattr(env, "possible_agents", None) or getattr(env, "agents", [])
    return sorted(agent for agent in agents if "blue" in agent)


def sleep_action_indices(env: Any, agents: list[str] | None = None) -> dict[str, int]:
    selected_agents = agents or blue_agents(env)
    indices: dict[str, int] = {}
    for agent in selected_agents:
        labels = list(env.action_labels(agent))
        indices[agent] = labels.index("Sleep")
    return indices


def empty_messages(agents: list[str]) -> dict[str, np.ndarray]:
    return {agent: np.zeros(8, dtype=bool) for agent in agents}


def random_valid_actions(
    env: Any,
    agents: list[str] | None = None,
    seed: int | None = None,
) -> dict[str, int]:
    rng = random.Random(seed)
    selected_agents = agents or blue_agents(env)
    actions: dict[str, int] = {}
    for agent in selected_agents:
        mask = list(env.action_mask(agent))
        valid = [idx for idx, is_valid in enumerate(mask) if is_valid]
        if not valid:
            valid = [env.action_labels(agent).index("Sleep")]
        actions[agent] = rng.choice(valid)
    return actions
