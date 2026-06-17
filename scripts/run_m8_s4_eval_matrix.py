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


def _run_id(tag: str, variant: str, scenario: str, eval_seed: int, train_seed: int | None) -> str:
    parts = [tag, "eval", variant, scenario]
    if train_seed is not None:
        parts.append(f"train_seed{train_seed}")
    parts.append(f"eval_seed{eval_seed}")
    return "_".join(_clean(part) for part in parts if part)


def _bool_flag(command: list[str], flag: str, value: bool) -> None:
    if value:
        command.append(flag)


def build_commands(config: dict[str, Any], *, overwrite: bool = False) -> list[list[str]]:
    root = _project_root()
    checkpoint = Path(config["checkpoint"])
    if not checkpoint.is_absolute():
        checkpoint = root / checkpoint
    out_dir = str(config.get("out_dir", root / "runs"))
    tag = str(config.get("tag", "m8_s4_fair_keep_eval"))
    train_seed = config.get("train_seed")
    train_seed = int(train_seed) if train_seed is not None else None
    episodes = int(config.get("episodes", 2))
    episode_steps = int(config.get("episode_steps", 500))
    preference_mode = str(config.get("preference_mode", "history_soft"))
    head_mode = str(config.get("head_mode", "personalized"))
    graph_mode = str(config.get("graph_mode", "dynamic"))
    intent_selection_mode = str(config.get("intent_selection_mode", "responsibility"))
    intent_tiebreak_margin = float(config.get("intent_tiebreak_margin", 0.07))
    action_selection_topk = int(config.get("action_selection_topk", 3))
    record_intents = bool(config.get("record_intents", True))
    eval_seed_groups = [int(seed) for seed in config.get("eval_seed_groups", [1706])]
    scenarios = list(config.get("eval_scenarios", ["default_eval"]))
    scenario_offsets = {str(k): int(v) for k, v in config.get("scenario_eval_seed_offsets", {}).items()}
    variants = list(config.get("variants", []))
    if not variants:
        raise ValueError("config must define at least one variant")

    commands: list[list[str]] = []
    for variant in variants:
        variant_name = str(variant["name"])
        mediator_mode = str(variant.get("mediator_mode", config.get("mediator_mode", "rule")))
        topology_mode = str(variant.get("scenario4_topology_mask_mode", "off"))
        role_coef = float(variant.get("scenario4_role_prior_coef", 0.0))
        allow_cross_group = bool(variant.get("scenario4_allow_cross_group_host_actions", False))
        allow_block_critical = bool(variant.get("scenario4_allow_block_mission_critical", False))
        hybrid_proposal = str(variant.get("scenario4_hybrid_proposal", config.get("scenario4_hybrid_proposal", "off")))
        hybrid_override_mode = str(variant.get("scenario4_hybrid_override_mode", config.get("scenario4_hybrid_override_mode", "restore_remove_when_policy_idle")))
        hybrid_action_types = str(variant.get("scenario4_hybrid_action_types", config.get("scenario4_hybrid_action_types", "Remove,Restore")))
        hybrid_policy_idle_types = str(variant.get("scenario4_hybrid_policy_idle_types", config.get("scenario4_hybrid_policy_idle_types", "Sleep,Monitor,Analyse")))
        hybrid_rhythm_remove_after_alert_steps = int(
            variant.get(
                "scenario4_hybrid_rhythm_remove_after_alert_steps",
                config.get("scenario4_hybrid_rhythm_remove_after_alert_steps", 1),
            )
        )
        hybrid_rhythm_restore_after_remove_steps = int(
            variant.get(
                "scenario4_hybrid_rhythm_restore_after_remove_steps",
                config.get("scenario4_hybrid_rhythm_restore_after_remove_steps", 1),
            )
        )
        hybrid_rhythm_analyse_cooldown_steps = int(
            variant.get(
                "scenario4_hybrid_rhythm_analyse_cooldown_steps",
                config.get("scenario4_hybrid_rhythm_analyse_cooldown_steps", 3),
            )
        )
        hybrid_rhythm_restore_cooldown_steps = int(
            variant.get(
                "scenario4_hybrid_rhythm_restore_cooldown_steps",
                config.get("scenario4_hybrid_rhythm_restore_cooldown_steps", 10),
            )
        )
        hybrid_rhythm_maintenance_restore_interval = int(
            variant.get(
                "scenario4_hybrid_rhythm_maintenance_restore_interval",
                config.get("scenario4_hybrid_rhythm_maintenance_restore_interval", 0),
            )
        )
        hybrid_rhythm_analyse_before_remove = bool(
            variant.get(
                "scenario4_hybrid_rhythm_analyse_before_remove",
                config.get("scenario4_hybrid_rhythm_analyse_before_remove", False),
            )
        )
        factorized_selector_mode = str(
            variant.get("factorized_selector_mode", config.get("factorized_selector_mode", "off"))
        )
        factorized_selector_source = str(
            variant.get("factorized_selector_source", config.get("factorized_selector_source", "candidate_top"))
        )
        factorized_selector_allowed_action_types = str(
            variant.get(
                "factorized_selector_allowed_action_types",
                config.get("factorized_selector_allowed_action_types", "Remove,Restore"),
            )
        )
        factorized_selector_trigger_action_types = str(
            variant.get(
                "factorized_selector_trigger_action_types",
                config.get(
                    "factorized_selector_trigger_action_types",
                    "Sleep,Monitor,Analyse,AllowTrafficZone,DeployDecoy",
                ),
            )
        )
        factorized_selector_max_candidate_rank = int(
            variant.get(
                "factorized_selector_max_candidate_rank",
                config.get("factorized_selector_max_candidate_rank", 0),
            )
        )
        factorized_selector_min_score_delta = variant.get(
            "factorized_selector_min_score_delta",
            config.get("factorized_selector_min_score_delta"),
        )
        factorized_selector_allowed_target_roles = str(
            variant.get(
                "factorized_selector_allowed_target_roles",
                config.get("factorized_selector_allowed_target_roles", "all"),
            )
        )
        factorized_selector_allowed_transitions = str(
            variant.get(
                "factorized_selector_allowed_transitions",
                config.get("factorized_selector_allowed_transitions", "all"),
            )
        )
        factorized_selector_restore_cooldown_steps = int(
            variant.get(
                "factorized_selector_restore_cooldown_steps",
                config.get("factorized_selector_restore_cooldown_steps", 0),
            )
        )
        factorized_selector_remove_cooldown_steps = int(
            variant.get(
                "factorized_selector_remove_cooldown_steps",
                config.get("factorized_selector_remove_cooldown_steps", 0),
            )
        )
        factorized_selector_target_cooldown_steps = int(
            variant.get(
                "factorized_selector_target_cooldown_steps",
                config.get("factorized_selector_target_cooldown_steps", 0),
            )
        )
        factorized_selector_restore_after_remove_window = int(
            variant.get(
                "factorized_selector_restore_after_remove_window",
                config.get("factorized_selector_restore_after_remove_window", 0),
            )
        )
        factorized_selector_max_selections_per_step = int(
            variant.get(
                "factorized_selector_max_selections_per_step",
                config.get("factorized_selector_max_selections_per_step", 0),
            )
        )
        for seed_group in eval_seed_groups:
            for scenario in scenarios:
                eval_seed = seed_group + int(scenario_offsets.get(scenario, 0))
                command = [
                    sys.executable,
                    str(root / "scripts" / "evaluate.py"),
                    "--checkpoint",
                    str(checkpoint),
                    "--episodes",
                    str(episodes),
                    "--episode-steps",
                    str(episode_steps),
                    "--seed",
                    str(eval_seed),
                    "--eval-seed-group",
                    str(seed_group),
                    "--out-dir",
                    out_dir,
                    "--run-id",
                    _run_id(tag, variant_name, scenario, eval_seed, train_seed),
                    "--preference-mode",
                    preference_mode,
                    "--head-mode",
                    head_mode,
                    "--mediator-mode",
                    mediator_mode,
                    "--eval-scenario",
                    scenario,
                    "--ablation",
                    variant_name,
                    "--tag",
                    tag,
                    "--action-selection-topk",
                    str(action_selection_topk),
                    "--graph-mode",
                    graph_mode,
                    "--intent-selection-mode",
                    intent_selection_mode,
                    "--intent-tiebreak-margin",
                    str(intent_tiebreak_margin),
                    "--scenario4-topology-mask-mode",
                    topology_mode,
                    "--scenario4-role-prior-coef",
                    str(role_coef),
                    "--scenario4-hybrid-proposal",
                    hybrid_proposal,
                    "--scenario4-hybrid-override-mode",
                    hybrid_override_mode,
                    "--scenario4-hybrid-action-types",
                    hybrid_action_types,
                    "--scenario4-hybrid-policy-idle-types",
                    hybrid_policy_idle_types,
                    "--scenario4-hybrid-rhythm-remove-after-alert-steps",
                    str(hybrid_rhythm_remove_after_alert_steps),
                    "--scenario4-hybrid-rhythm-restore-after-remove-steps",
                    str(hybrid_rhythm_restore_after_remove_steps),
                    "--scenario4-hybrid-rhythm-analyse-cooldown-steps",
                    str(hybrid_rhythm_analyse_cooldown_steps),
                    "--scenario4-hybrid-rhythm-restore-cooldown-steps",
                    str(hybrid_rhythm_restore_cooldown_steps),
                    "--scenario4-hybrid-rhythm-maintenance-restore-interval",
                    str(hybrid_rhythm_maintenance_restore_interval),
                    "--factorized-selector-mode",
                    factorized_selector_mode,
                    "--factorized-selector-source",
                    factorized_selector_source,
                    "--factorized-selector-allowed-action-types",
                    factorized_selector_allowed_action_types,
                    "--factorized-selector-trigger-action-types",
                    factorized_selector_trigger_action_types,
                    "--factorized-selector-max-candidate-rank",
                    str(factorized_selector_max_candidate_rank),
                    "--factorized-selector-allowed-target-roles",
                    factorized_selector_allowed_target_roles,
                    "--factorized-selector-allowed-transitions",
                    factorized_selector_allowed_transitions,
                    "--factorized-selector-restore-cooldown-steps",
                    str(factorized_selector_restore_cooldown_steps),
                    "--factorized-selector-remove-cooldown-steps",
                    str(factorized_selector_remove_cooldown_steps),
                    "--factorized-selector-target-cooldown-steps",
                    str(factorized_selector_target_cooldown_steps),
                    "--factorized-selector-restore-after-remove-window",
                    str(factorized_selector_restore_after_remove_window),
                    "--factorized-selector-max-selections-per-step",
                    str(factorized_selector_max_selections_per_step),
                ]
                if factorized_selector_min_score_delta is not None:
                    command.extend(["--factorized-selector-min-score-delta", str(factorized_selector_min_score_delta)])
                if hybrid_rhythm_analyse_before_remove:
                    command.append("--scenario4-hybrid-rhythm-analyse-before-remove")
                if record_intents:
                    command.append("--record-intents")
                if train_seed is not None:
                    command.extend(["--train-seed", str(train_seed)])
                _bool_flag(command, "--scenario4-allow-cross-group-host-actions", allow_cross_group)
                _bool_flag(command, "--scenario4-allow-block-mission-critical", allow_block_critical)
                if overwrite:
                    command.append("--overwrite")
                commands.append(command)
    return commands


def main() -> int:
    parser = argparse.ArgumentParser(description="Run fair Scenario4 KEEP-chasing evaluation-only matrix.")
    parser.add_argument("--config", required=True, help="Path to JSON config.")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    config_path = Path(args.config)
    config = json.loads(config_path.read_text(encoding="utf-8"))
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
