from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any


def _project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _clean(value: str) -> str:
    return value.replace("-", "_").replace("/", "_").replace(" ", "_")


def _run_id(tag: str, variant: str, scenario: str, seed: int) -> str:
    return "_".join(_clean(part) for part in [tag, "baseline", variant, scenario, f"seed{seed}"])


def _bool_flag(command: list[str], flag: str, value: bool) -> None:
    if value:
        command.append(flag)


def build_commands(config: dict[str, Any], *, overwrite: bool = False) -> list[list[str]]:
    root = _project_root()
    tag = str(config.get("tag", "m8_s4_r1_rule_baseline_matrix"))
    out_dir = str(config.get("out_dir", root / "runs"))
    episodes = int(config.get("episodes", 2))
    episode_steps = int(config.get("episode_steps", 500))
    preference_mode = str(config.get("preference_mode", "history_soft"))
    pad_spaces = bool(config.get("pad_spaces", True))
    seed_groups = [int(seed) for seed in config.get("eval_seed_groups", [1706])]
    scenarios = list(config.get("eval_scenarios", ["default_eval"]))
    scenario_offsets = {str(k): int(v) for k, v in config.get("scenario_eval_seed_offsets", {}).items()}
    variants = list(config.get("variants", []))
    if not variants:
        raise ValueError("config must define variants")

    commands: list[list[str]] = []
    for variant in variants:
        name = str(variant["name"])
        method = str(variant.get("method", "scenario4_rhythm"))
        mediator_mode = str(variant.get("mediator_mode", config.get("mediator_mode", "scenario4_rule")))
        for seed_group in seed_groups:
            for scenario in scenarios:
                seed = seed_group + int(scenario_offsets.get(scenario, 0))
                command = [
                    sys.executable,
                    str(root / "scripts" / "run_rule_baseline.py"),
                    "--method",
                    method,
                    "--episodes",
                    str(episodes),
                    "--episode-steps",
                    str(episode_steps),
                    "--seed",
                    str(seed),
                    "--mediator-mode",
                    mediator_mode,
                    "--preference-mode",
                    preference_mode,
                    "--out-dir",
                    out_dir,
                    "--run-id",
                    _run_id(tag, name, scenario, seed),
                    "--tag",
                    tag,
                    "--ablation",
                    name,
                    "--eval-scenario",
                    scenario,
                ]
                _bool_flag(command, "--pad-spaces", pad_spaces)
                for key, flag in [
                    ("s4_remove_after_alert_steps", "--s4-remove-after-alert-steps"),
                    ("s4_restore_after_remove_steps", "--s4-restore-after-remove-steps"),
                    ("s4_analyse_cooldown_steps", "--s4-analyse-cooldown-steps"),
                    ("s4_restore_cooldown_steps", "--s4-restore-cooldown-steps"),
                    ("s4_maintenance_restore_interval", "--s4-maintenance-restore-interval"),
                ]:
                    if key in variant:
                        command.extend([flag, str(variant[key])])
                _bool_flag(command, "--s4-disable-block-noncritical-traffic", bool(variant.get("s4_disable_block_noncritical_traffic", False)))
                _bool_flag(command, "--s4-disable-allow-critical-traffic", bool(variant.get("s4_disable_allow_critical_traffic", False)))
                _bool_flag(command, "--s4-analyse-before-remove", bool(variant.get("s4_analyse_before_remove", False)))
                if overwrite:
                    command.append("--overwrite")
                commands.append(command)
    return commands


def main() -> int:
    parser = argparse.ArgumentParser(description="Run M8-S4 fair non-KEEP rule/rhythm baseline matrix.")
    parser.add_argument("--config", required=True)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    config = json.loads(Path(args.config).read_text(encoding="utf-8"))
    commands = build_commands(config, overwrite=args.overwrite)
    for idx, command in enumerate(commands, start=1):
        printable = " ".join(command)
        if args.dry_run:
            print(f"[dry-run {idx}/{len(commands)}] {printable}")
        else:
            print(f"[run {idx}/{len(commands)}] {printable}", flush=True)
            subprocess.run(command, check=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
