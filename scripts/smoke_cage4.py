from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np

from cage4_eahmarl.envs.cage4_factory import (
    Cage4EnvConfig,
    blue_agents,
    empty_messages,
    make_cage4_env,
    random_valid_actions,
    sleep_action_indices,
)


def _shape(space_or_obs):
    shape = getattr(space_or_obs, "shape", None)
    if shape is None:
        return None
    return list(shape)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--cage4-root", default="/home/waylandlee/cc4")
    parser.add_argument("--steps", type=int, default=5)
    parser.add_argument("--seed", type=int, default=123)
    parser.add_argument("--pad-spaces", action="store_true")
    parser.add_argument("--mode", choices=["sleep", "random"], default="sleep")
    parser.add_argument("--label-limit", type=int, default=20)
    args = parser.parse_args()

    env = make_cage4_env(
        Cage4EnvConfig(
            cage4_root=Path(args.cage4_root),
            steps=args.steps,
            pad_spaces=args.pad_spaces,
        )
    )
    obs, info = env.reset(seed=args.seed)
    agents = blue_agents(env)

    summary = {
        "seed": args.seed,
        "mode": args.mode,
        "agents": agents,
        "pad_spaces": args.pad_spaces,
        "agent_info": {},
        "steps": [],
    }
    for agent in agents:
        labels = list(env.action_labels(agent))
        mask = list(env.action_mask(agent))
        summary["agent_info"][agent] = {
            "observation_shape": list(np.asarray(obs[agent]).shape),
            "observation_space_shape": _shape(env.observation_space(agent)),
            "action_n": int(env.action_space(agent).n),
            "valid_actions": int(sum(mask)),
            "invalid_actions": int(len(mask) - sum(mask)),
            "first_action_labels": labels[: args.label_limit],
            "message_bits": 8,
            "info_mask_valid": int(sum(info[agent]["action_mask"])),
        }

    for step in range(args.steps):
        if args.mode == "sleep":
            actions = sleep_action_indices(env, agents)
        else:
            actions = random_valid_actions(env, agents, seed=args.seed + step)
        obs, rewards, terminated, truncated, info = env.step(actions, messages=empty_messages(agents))
        summary["steps"].append(
            {
                "step": step,
                "actions": actions,
                "rewards": {agent: float(rewards.get(agent, 0.0)) for agent in agents},
                "terminated": terminated,
                "truncated": truncated,
            }
        )
        if all(terminated.get(agent, False) or truncated.get(agent, False) for agent in agents):
            break

    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
