from __future__ import annotations

import argparse
from pathlib import Path
import sys

from cage4_eahmarl.agents.random_masked import RandomMaskedAgent, SleepPolicy
from cage4_eahmarl.agents.rule_baseline import RuleBaseline
from cage4_eahmarl.agents.scenario4_rhythm_baseline import Scenario4RhythmBaseline, Scenario4RhythmConfig
from cage4_eahmarl.envs.action_catalog import ActionCatalog
from cage4_eahmarl.envs.cage4_factory import (
    Cage4EnvConfig,
    blue_agents,
    empty_messages,
    make_cage4_env,
)
from cage4_eahmarl.mediators.rule_mediator import RuleMediator
from cage4_eahmarl.mediators.scenario4_rule_mediator import Scenario4RuleMediator
from cage4_eahmarl.training.logger import RunLogger
from cage4_eahmarl.training.metrics import EpisodeAccumulator, aggregate_episode_summaries


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--method", choices=["sleep", "random", "rule", "scenario4_rhythm"], default="rule")
    parser.add_argument("--episodes", type=int, default=10)
    parser.add_argument("--episode-steps", type=int, default=20)
    parser.add_argument("--seed", type=int, default=123)
    parser.add_argument("--pad-spaces", action="store_true")
    parser.add_argument("--mediator", action="store_true", help="Backward-compatible alias for --mediator-mode rule.")
    parser.add_argument("--mediator-mode", choices=["none", "rule", "scenario4_rule"], default=None)
    parser.add_argument("--s4-remove-after-alert-steps", type=int, default=1)
    parser.add_argument("--s4-restore-after-remove-steps", type=int, default=1)
    parser.add_argument("--s4-analyse-cooldown-steps", type=int, default=3)
    parser.add_argument("--s4-restore-cooldown-steps", type=int, default=10)
    parser.add_argument("--s4-maintenance-restore-interval", type=int, default=0)
    parser.add_argument("--s4-disable-block-noncritical-traffic", action="store_true")
    parser.add_argument("--s4-disable-allow-critical-traffic", action="store_true")
    parser.add_argument("--s4-analyse-before-remove", action="store_true")
    parser.add_argument("--preference-mode", default="history_soft")
    parser.add_argument("--out-dir", default="/home/waylandlee/research-proposal/cage4-eahmarl/runs")
    parser.add_argument("--run-id", default=None)
    parser.add_argument("--tag", default="")
    parser.add_argument("--ablation", default="baseline")
    parser.add_argument("--eval-scenario", default="baseline")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--resume", action="store_true")
    args = parser.parse_args()

    mediator_mode = args.mediator_mode or ("rule" if args.mediator else "none")

    logger = RunLogger(
        args.out_dir,
        run_id=args.run_id or f"{args.method}_{'mediator' if args.mediator else 'raw'}_seed{args.seed}",
        overwrite=args.overwrite,
        resume=args.resume,
    )
    run_config = {
        **vars(args),
        "run_type": "baseline",
        "algorithm": args.method,
        "mediator_mode": mediator_mode,
        "preference_mode": args.preference_mode,
        "s4_rhythm_config": {
            "remove_after_alert_steps": args.s4_remove_after_alert_steps,
            "restore_after_remove_steps": args.s4_restore_after_remove_steps,
            "analyse_cooldown_steps": args.s4_analyse_cooldown_steps,
            "restore_cooldown_steps": args.s4_restore_cooldown_steps,
            "maintenance_restore_interval": args.s4_maintenance_restore_interval,
            "block_noncritical_traffic": not args.s4_disable_block_noncritical_traffic,
            "allow_critical_traffic": not args.s4_disable_allow_critical_traffic,
            "prefer_remove_over_analyse": not args.s4_analyse_before_remove,
        },
        "train_seed": args.seed,
        "eval_seed": args.seed,
    }
    logger.write_config(run_config)
    logger.mark_running(command=" ".join(sys.argv), config=run_config)
    logger.install_exception_hook()
    env = make_cage4_env(Cage4EnvConfig(steps=args.episode_steps, pad_spaces=args.pad_spaces))
    agents = blue_agents(env)
    random_agent = RandomMaskedAgent(args.seed)
    sleep_policy = SleepPolicy()
    rule_policy = RuleBaseline()
    scenario4_rhythm_policy = Scenario4RhythmBaseline(
        Scenario4RhythmConfig(
            remove_after_alert_steps=args.s4_remove_after_alert_steps,
            restore_after_remove_steps=args.s4_restore_after_remove_steps,
            analyse_cooldown_steps=args.s4_analyse_cooldown_steps,
            restore_cooldown_steps=args.s4_restore_cooldown_steps,
            maintenance_restore_interval=args.s4_maintenance_restore_interval,
            block_noncritical_traffic=not args.s4_disable_block_noncritical_traffic,
            allow_critical_traffic=not args.s4_disable_allow_critical_traffic,
            prefer_remove_over_analyse=not args.s4_analyse_before_remove,
        )
    )
    episode_summaries = []

    for episode in range(args.episodes):
        obs, info = env.reset(seed=args.seed + episode)
        catalog = ActionCatalog.from_env(env, agents)
        if mediator_mode == "rule":
            mediator = RuleMediator(catalog)
        elif mediator_mode == "scenario4_rule":
            mediator = Scenario4RuleMediator(catalog)
        else:
            mediator = None
        acc = EpisodeAccumulator(episode)
        for step in range(args.episode_steps):
            masks = {agent: list(env.action_mask(agent)) for agent in agents}
            actions = {}
            for agent in agents:
                if args.method == "sleep":
                    actions[agent] = sleep_policy.act(agent, masks[agent], env)
                elif args.method == "random":
                    actions[agent] = random_agent.act(agent, masks[agent], env)
                elif args.method == "rule":
                    actions[agent] = rule_policy.act(agent, obs[agent], env, catalog, masks[agent])
                else:
                    actions[agent] = scenario4_rhythm_policy.act(
                        agent,
                        obs[agent],
                        env,
                        catalog,
                        masks[agent],
                        preference_mode=args.preference_mode,
                    )

            decision = mediator.mediate(actions) if mediator is not None else None
            executed = {
                agent: decision.mediated_actions[agent].index if decision is not None else action
                for agent, action in actions.items()
            }
            structured = {
                agent: catalog.for_action(agent, index)
                for agent, index in executed.items()
            }
            if decision is not None and decision.changed_agents:
                logger.log_mediator({"episode": episode, "step": step, **decision.to_dict()})

            obs, rewards, terminated, truncated, info = env.step(executed, messages=empty_messages(agents))
            acc.record_step(rewards, structured, masks, decision)
            logger.log_episode(
                {
                    "episode": episode,
                    "step": step,
                    "actions": {agent: action.to_dict() for agent, action in structured.items()},
                    "rewards": rewards,
                    "terminated": terminated,
                    "truncated": truncated,
                }
            )
            if all(terminated.get(agent, False) or truncated.get(agent, False) for agent in agents):
                break
        episode_summaries.append(acc.summary())

    aggregate = aggregate_episode_summaries(episode_summaries)
    logger.write_metrics(episode_summaries)
    logger.write_summary(
        title=f"{args.method} baseline 短实验",
        summary=aggregate,
        notes="该运行用于 M2/M3 阶段门控，不代表论文级最终性能。",
    )
    logger.mark_completed({"checkpoint_exists": False})
    print(f"run_dir={logger.run_dir}")
    print(aggregate)


if __name__ == "__main__":
    main()
