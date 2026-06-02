from __future__ import annotations

import random
from typing import Any


class RandomMaskedAgent:
    def __init__(self, seed: int | None = None):
        self.rng = random.Random(seed)

    def act(self, agent: str, action_mask: list[bool], env: Any | None = None) -> int:
        valid = [idx for idx, is_valid in enumerate(action_mask) if is_valid]
        if valid:
            return self.rng.choice(valid)
        if env is not None:
            labels = list(env.action_labels(agent))
            if "Sleep" in labels:
                return labels.index("Sleep")
        return 0


class SleepPolicy:
    def act(self, agent: str, action_mask: list[bool], env: Any | None = None) -> int:
        if env is None:
            return 0
        labels = list(env.action_labels(agent))
        return labels.index("Sleep") if "Sleep" in labels else 0
