import csv
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
import pytest

from cage4_eahmarl.envs.observation_schema import build_observation_schema
from cage4_eahmarl.envs.preferences import build_preference
from cage4_eahmarl.experiments.aggregation import (
    FAILURE_CASE_FIELDS,
    SUMMARY_FIELDS,
    STATISTICS_FIELDS,
    collect_run_rows,
    comparable_result_rows,
    compute_failure_cases,
    compute_generalization_gaps,
    compute_result_statistics,
    split_rows_by_type,
)
from cage4_eahmarl.experiments.m7_spec import (
    generate_learning_specs,
    load_m7_config,
    stable_eval_run_id,
    stable_run_id,
)
from cage4_eahmarl.experiments.perturbations import perturb_host_alert_order, scenario_to_preference_mode


PROJECT_ROOT = Path("/home/waylandlee/research-proposal/cage4-eahmarl")


def _batch_module():
    script_path = PROJECT_ROOT / "scripts" / "run_m7_batch.py"
    spec = importlib.util.spec_from_file_location("run_m7_batch_for_tests", script_path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def _learning_commands():
    module = _batch_module()
    return module.learning_commands


def test_m7_config_loader_and_run_id():
    config = load_m7_config("/home/waylandlee/research-proposal/cage4-eahmarl/configs/m7_pre_experiment.json")
    assert "graph_hmarl" in config.algorithms
    specs = generate_learning_specs(config, quick=True)
    assert specs
    ids = {spec.run_id for spec in specs}
    assert len(ids) == len(specs)
    assert stable_run_id("m7", "eval", "graph_hmarl", 1701, "default_eval", "main")
    assert (
        stable_eval_run_id("m7", "graph_hmarl", 701, 1701, "default_eval", "main")
        != stable_eval_run_id("m7", "graph_hmarl", 702, 1701, "default_eval", "main")
    )


def test_m7_pilot_config_loader():
    config = load_m7_config("/home/waylandlee/research-proposal/cage4-eahmarl/configs/m7_pilot.json")
    specs = generate_learning_specs(config)
    assert config.tag == "m7_pilot"
    assert [spec.algorithm for spec in specs] == ["mappo", "hmarl", "graph_hmarl"]
    assert all(spec.eval_scenarios == ["default_eval", "host_alert_order_perturb"] for spec in specs)


def test_m7_preference_pilot_specs_are_paired():
    config = load_m7_config("/home/waylandlee/research-proposal/cage4-eahmarl/configs/m7_preference_pilot.json")
    specs = generate_learning_specs(config)
    assert config.tag == "m7_preference_pilot"
    assert len(specs) == 5
    assert {spec.head_mode for spec in specs} == {"shared", "personalized"}
    assert all(spec.eval_seed_groups == [1701, 1702, 1703] for spec in specs)
    assert any(spec.preference_mode == "history" for spec in specs)


def test_m7_scoring_pilot_specs_are_paired_and_comparable():
    config = load_m7_config("/home/waylandlee/research-proposal/cage4-eahmarl/configs/m7_scoring_pilot.json")
    specs = generate_learning_specs(config)
    assert config.tag == "m7_scoring_pilot"
    assert len(specs) == 2
    assert {spec.preference_mode for spec in specs} == {"history_legacy", "history"}
    assert all(spec.head_mode == "personalized" for spec in specs)
    assert all(spec.mediator_mode == "rule" for spec in specs)
    assert all(spec.eval_seed_groups == [1701, 1702, 1703] for spec in specs)


def test_m7_action_selection_pilot_specs_compare_guard_modes():
    config = load_m7_config("/home/waylandlee/research-proposal/cage4-eahmarl/configs/m7_action_selection_pilot.json")
    specs = generate_learning_specs(config)
    assert config.tag == "m7_action_selection_pilot"
    assert len(specs) == 3
    assert {spec.preference_mode for spec in specs} == {"history_legacy", "history", "history_soft"}
    assert all(spec.algorithm == "graph_hmarl" for spec in specs)
    assert all(spec.eval_seed_groups == [1701, 1702, 1703] for spec in specs)


def test_m7_topk_mediator_pilot_keeps_topk_eval_only():
    config = load_m7_config("/home/waylandlee/research-proposal/cage4-eahmarl/configs/m7_topk_mediator_pilot.json")
    specs = generate_learning_specs(config)
    by_name = {spec.ablation: spec for spec in specs}
    assert config.tag == "m7_topk_mediator_pilot"
    assert set(by_name) == {
        "graph_hmarl_personalized_history_current",
        "graph_hmarl_personalized_history_hard_guard",
        "graph_hmarl_personalized_history_topk_mediator",
    }
    topk = by_name["graph_hmarl_personalized_history_topk_mediator"]
    assert topk.algorithm == "graph_hmarl"
    assert topk.preference_mode == "history_legacy"
    assert topk.mediator_mode == "rule"
    assert topk.eval_mediator_mode == "topk"
    assert topk.action_selection_topk == 5
    assert topk.eval_seed_groups == [1701, 1702, 1703]
    assert by_name["graph_hmarl_personalized_history_current"].action_selection_topk == 3
    assert by_name["graph_hmarl_personalized_history_hard_guard"].eval_mediator_mode == "rule"


def test_pref_loss_coef_defaults_to_zero_for_existing_configs():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_pre_experiment.json")
    specs = generate_learning_specs(config)

    assert specs
    assert {spec.pref_loss_coef for spec in specs} == {0.0}


def test_action_preference_loss_pilot_parses_coef_without_mode_confusion():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_action_preference_loss_pilot.json")
    specs = generate_learning_specs(config)
    by_name = {spec.ablation: spec for spec in specs}

    pref_loss = by_name["graph_hmarl_personalized_history_preference_loss"]
    assert pref_loss.pref_loss_coef == pytest.approx(0.05)
    assert pref_loss.preference_mode == "history_soft"
    assert pref_loss.mediator_mode == "rule"
    assert pref_loss.eval_mediator_mode == "rule"

    topk = by_name["graph_hmarl_personalized_history_topk_mediator"]
    assert topk.pref_loss_coef == 0.0
    assert topk.preference_mode == "history_legacy"
    assert topk.mediator_mode == "rule"
    assert topk.eval_mediator_mode == "topk"
    assert topk.action_selection_topk == 5


def test_action_preference_loss_pilot_v2_uses_isolated_tag():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_action_preference_loss_pilot_v2.json")
    specs = generate_learning_specs(config)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m7_action_preference_loss_pilot_v2"
    assert set(by_name) == {
        "graph_hmarl_personalized_history_current",
        "graph_hmarl_personalized_history_hard_guard",
        "graph_hmarl_personalized_history_topk_mediator",
        "graph_hmarl_personalized_history_preference_loss",
    }
    assert by_name["graph_hmarl_personalized_history_preference_loss"].pref_loss_coef == pytest.approx(0.05)
    assert by_name["graph_hmarl_personalized_history_topk_mediator"].eval_mediator_mode == "topk"
    assert all(spec.eval_seed_groups == [1701, 1702, 1703] for spec in specs)


def test_action_preference_loss_pilot_v3_uses_isolated_tag():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_action_preference_loss_pilot_v3.json")
    specs = generate_learning_specs(config)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m7_action_preference_loss_pilot_v3"
    assert by_name["graph_hmarl_personalized_history_preference_loss"].pref_loss_coef == pytest.approx(0.05)
    assert by_name["graph_hmarl_personalized_history_preference_loss"].preference_mode == "history_soft"
    assert by_name["graph_hmarl_personalized_history_topk_mediator"].eval_mediator_mode == "topk"
    assert all(spec.eval_seed_groups == [1701, 1702, 1703] for spec in specs)


def test_action_preference_loss_pilot_v4_uses_isolated_tag():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_action_preference_loss_pilot_v4.json")
    specs = generate_learning_specs(config)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m7_action_preference_loss_pilot_v4"
    assert by_name["graph_hmarl_personalized_history_preference_loss"].pref_loss_coef == pytest.approx(0.05)
    assert by_name["graph_hmarl_personalized_history_preference_loss"].preference_mode == "history_soft"
    assert by_name["graph_hmarl_personalized_history_topk_mediator"].eval_mediator_mode == "topk"
    assert all(spec.eval_seed_groups == [1701, 1702, 1703] for spec in specs)


def test_preference_loss_coef_pilot_compares_isolated_coefficients():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_preference_loss_coef_pilot.json")
    specs = generate_learning_specs(config)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m7_preference_loss_coef_pilot"
    assert set(by_name) == {
        "graph_hmarl_personalized_history_current",
        "graph_hmarl_personalized_history_pref_loss_coef_001",
        "graph_hmarl_personalized_history_pref_loss_coef_005",
        "graph_hmarl_personalized_history_pref_loss_coef_010",
    }
    assert by_name["graph_hmarl_personalized_history_pref_loss_coef_001"].pref_loss_coef == pytest.approx(0.01)
    assert by_name["graph_hmarl_personalized_history_pref_loss_coef_005"].pref_loss_coef == pytest.approx(0.05)
    assert by_name["graph_hmarl_personalized_history_pref_loss_coef_010"].pref_loss_coef == pytest.approx(0.1)
    assert {spec.graph_mode for spec in specs} == {"dynamic"}


def test_hmarl_head_readiness_pilot_compares_shared_and_personalized():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_hmarl_head_readiness_pilot.json")
    specs = generate_learning_specs(config)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m7_hmarl_head_readiness_pilot"
    assert {
        by_name["hmarl_shared_history_pref_loss_coef_005"].head_mode,
        by_name["hmarl_personalized_history_pref_loss_coef_005"].head_mode,
    } == {"shared", "personalized"}
    assert by_name["graph_hmarl_shared_dynamic_history_pref_loss_coef_005"].graph_mode == "dynamic"
    assert by_name["graph_hmarl_personalized_dynamic_history_pref_loss_coef_005"].head_mode == "personalized"
    assert all(spec.pref_loss_coef == pytest.approx(0.05) for spec in specs)


def test_graph_entity_readiness_pilot_exposes_flat_entity_static_dynamic_modes():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_graph_entity_readiness_pilot.json")
    specs = generate_learning_specs(config)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m7_graph_entity_readiness_pilot"
    assert by_name["flat_mappo_no_preference"].algorithm == "mappo"
    assert by_name["entity_lite_hmarl_personalized_history_pref_loss"].algorithm == "hmarl"
    assert by_name["graph_hmarl_entity_lite_history_pref_loss"].graph_mode == "entity_lite"
    assert by_name["graph_hmarl_static_graph_history_pref_loss"].graph_mode == "static"
    assert by_name["graph_hmarl_dynamic_graph_history_pref_loss"].graph_mode == "dynamic"
    assert "graph_mode" in SUMMARY_FIELDS
    assert "graph_encoder" in SUMMARY_FIELDS
    assert "ci95_low" in STATISTICS_FIELDS
    assert "failure_types" in FAILURE_CASE_FIELDS


def test_full_m7_ready_config_keeps_new_tag_and_pref_loss_ablation_set():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_full_experiment_ready.json")
    specs = generate_learning_specs(config, quick=True)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m7_full_ready"
    assert config.eval_seed_groups == [1701, 1702, 1703]
    assert by_name["graph_hmarl_personalized_dynamic_graph_history_pref_loss"].pref_loss_coef == pytest.approx(0.05)
    assert by_name["graph_hmarl_personalized_dynamic_graph_history_pref_loss"].graph_mode == "dynamic"
    assert by_name["graph_hmarl_personalized_static_graph_history_pref_loss"].graph_mode == "static"
    assert by_name["graph_hmarl_personalized_entity_lite_history_pref_loss"].graph_mode == "entity_lite"
    assert by_name["graph_hmarl_personalized_history_hard_guard"].preference_mode == "history"


def test_full_m7_ready_v2_config_uses_collision_safe_tag():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_full_experiment_ready_v2.json")
    specs = generate_learning_specs(config, quick=True)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m7_full_ready_v2"
    assert len(specs) == 27
    assert by_name["graph_hmarl_personalized_dynamic_graph_history_pref_loss"].pref_loss_coef == pytest.approx(0.05)
    assert by_name["graph_hmarl_personalized_dynamic_graph_history_pref_loss"].graph_mode == "dynamic"


def test_m7_fix_targeted_pilot_expands_to_80_commands_with_intent_bonus_train_only():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_fix_targeted_pilot.json")
    specs = generate_learning_specs(config)
    by_name = {spec.ablation: spec for spec in specs}
    learning_commands = _learning_commands()

    assert config.tag == "m7_fix_targeted_pilot"
    assert len(specs) == 8
    assert config.seeds == [702, 703]
    assert config.eval_seed_groups == [1701, 1702, 1703]
    assert set(by_name) == {
        "graph_hmarl_dynamic_shift_fix_intent002",
        "graph_hmarl_entity_lite_shift_fix_intent002",
        "graph_hmarl_static_shift_fix_intent002",
        "graph_hmarl_dynamic_shift_fix_no_intent_bonus",
    }
    assert by_name["graph_hmarl_dynamic_shift_fix_intent002"].intent_entropy_coef == pytest.approx(0.02)
    assert by_name["graph_hmarl_dynamic_shift_fix_no_intent_bonus"].intent_entropy_coef == 0.0

    commands: list[list[str]] = []
    for spec in specs:
        commands.extend(learning_commands(spec))

    assert len(commands) == 80
    train_commands = [command for command in commands if "scripts/train.py" in command[1]]
    eval_commands = [command for command in commands if "scripts/evaluate.py" in command[1]]
    assert len(train_commands) == 8
    assert len(eval_commands) == 72
    assert sum("--intent-entropy-coef" in command for command in train_commands) == 6
    assert all("--intent-entropy-coef" not in command for command in eval_commands)


def test_seed703_entropy_probe_expands_to_20_commands_with_train_only_entropy():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_intent_stability_seed703_entropy_probe.json")
    specs = generate_learning_specs(config)
    by_name = {spec.ablation: spec for spec in specs}
    learning_commands = _learning_commands()

    assert config.tag == "m7_intent_stability_seed703_entropy_probe"
    assert config.seeds == [703]
    assert set(by_name) == {
        "graph_hmarl_dynamic_entropy005",
        "graph_hmarl_dynamic_entropy010",
    }
    assert by_name["graph_hmarl_dynamic_entropy005"].intent_entropy_coef == pytest.approx(0.05)
    assert by_name["graph_hmarl_dynamic_entropy010"].intent_entropy_coef == pytest.approx(0.10)

    commands: list[list[str]] = []
    for spec in specs:
        commands.extend(learning_commands(spec))

    assert len(commands) == 20
    train_commands = [command for command in commands if "scripts/train.py" in command[1]]
    eval_commands = [command for command in commands if "scripts/evaluate.py" in command[1]]
    assert len(train_commands) == 2
    assert len(eval_commands) == 18
    assert all("--intent-entropy-coef" in command for command in train_commands)
    assert all("--intent-balance-coef" not in command for command in train_commands)
    assert all("--intent-entropy-coef" not in command for command in eval_commands)


def test_seed703_balance_pilot_passes_balance_margin_to_graph_train_only():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_intent_stability_seed703_balance_pilot.json")
    specs = generate_learning_specs(config)
    by_name = {spec.ablation: spec for spec in specs}
    learning_commands = _learning_commands()

    assert config.tag == "m7_intent_stability_seed703_balance_pilot"
    assert set(by_name) == {
        "graph_hmarl_dynamic_entropy005",
        "graph_hmarl_dynamic_balance_margin",
    }
    balance = by_name["graph_hmarl_dynamic_balance_margin"]
    assert balance.intent_entropy_coef == pytest.approx(0.05)
    assert balance.intent_balance_coef == pytest.approx(0.05)
    assert balance.intent_balance_temperature == pytest.approx(0.15)
    assert balance.intent_margin_coef == pytest.approx(0.02)
    assert balance.intent_margin_target == pytest.approx(0.10)

    commands = learning_commands(balance)
    train_cmd = commands[0]
    assert "--intent-balance-coef" in train_cmd
    assert train_cmd[train_cmd.index("--intent-balance-coef") + 1] == "0.05"
    assert "--intent-balance-temperature" in train_cmd
    assert train_cmd[train_cmd.index("--intent-balance-temperature") + 1] == "0.15"
    assert "--intent-margin-coef" in train_cmd
    assert train_cmd[train_cmd.index("--intent-margin-coef") + 1] == "0.02"
    assert "--intent-margin-target" in train_cmd
    assert train_cmd[train_cmd.index("--intent-margin-target") + 1] == "0.1"
    assert all("--intent-balance-coef" not in command for command in commands[1:])
    assert all("--intent-margin-coef" not in command for command in commands[1:])


def test_seed703_confirm_expands_to_20_commands():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_intent_stability_confirm.json")
    specs = generate_learning_specs(config)
    learning_commands = _learning_commands()

    assert config.tag == "m7_intent_stability_confirm"
    assert len(specs) == 2
    assert config.seeds == [702, 703]
    commands: list[list[str]] = []
    for spec in specs:
        commands.extend(learning_commands(spec))
    assert len(commands) == 20


def test_seed703_action_tiebreak_pilot_passes_eval_only_intent_selection():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_intent_stability_seed703_tiebreak_pilot.json")
    specs = generate_learning_specs(config)
    spec = specs[0]
    commands = _learning_commands()(spec)

    assert config.tag == "m7_intent_stability_seed703_tiebreak_pilot"
    assert spec.intent_selection_mode == "responsibility"
    assert spec.intent_tiebreak_margin == pytest.approx(0.07)
    assert len(commands) == 10
    train_cmd = commands[0]
    eval_commands = commands[1:]
    assert "--intent-selection-mode" not in train_cmd
    assert all("--intent-selection-mode" in command for command in eval_commands)
    assert all(command[command.index("--intent-selection-mode") + 1] == "responsibility" for command in eval_commands)
    assert all(command[command.index("--intent-tiebreak-margin") + 1] == "0.07" for command in eval_commands)


def test_tiebreak_confirm_expands_to_20_commands():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_intent_stability_tiebreak_confirm.json")
    specs = generate_learning_specs(config)
    learning_commands = _learning_commands()

    assert config.tag == "m7_intent_stability_tiebreak_confirm"
    assert len(specs) == 2
    assert config.seeds == [702, 703]
    commands: list[list[str]] = []
    for spec in specs:
        commands.extend(learning_commands(spec))
    assert len(commands) == 20


def test_full_m7_eval_commands_are_unique_across_train_seeds():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_full_experiment_ready_v2.json")
    specs = generate_learning_specs(config, quick=True)
    learning_commands = _learning_commands()

    commands: list[list[str]] = []
    for spec in specs:
        commands.extend(learning_commands(spec))
    eval_run_ids = [
        command[command.index("--run-id") + 1]
        for command in commands
        if "scripts/evaluate.py" in command[1]
    ]

    assert len(eval_run_ids) == len(set(eval_run_ids))
    assert any("train_seed701" in run_id for run_id in eval_run_ids)
    assert any("train_seed702" in run_id for run_id in eval_run_ids)
    assert any("eval_seed1701" in run_id for run_id in eval_run_ids)


def test_m8_true_unseen_offsets_eval_seed_without_breaking_pair_group():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m8_tiebreak_sensitivity.json")
    specs = generate_learning_specs(config, quick=False)
    by_name = {spec.ablation: spec for spec in specs}
    commands = _learning_commands()(by_name["graph_hmarl_dynamic_history_pref_loss_tiebreak007"])
    eval_commands = [command for command in commands if "scripts/evaluate.py" in command[1]]

    default_cmd = next(command for command in eval_commands if command[command.index("--eval-scenario") + 1] == "default_eval")
    unseen_cmd = next(command for command in eval_commands if command[command.index("--eval-scenario") + 1] == "unseen_seed_eval")

    assert config.scenario_eval_seed_offsets == {"unseen_seed_eval": 100}
    assert default_cmd[default_cmd.index("--seed") + 1] == "1701"
    assert unseen_cmd[unseen_cmd.index("--seed") + 1] == "1801"
    assert default_cmd[default_cmd.index("--eval-seed-group") + 1] == "1701"
    assert unseen_cmd[unseen_cmd.index("--eval-seed-group") + 1] == "1701"
    assert "eval_seed1801" in unseen_cmd[unseen_cmd.index("--run-id") + 1]


def test_m8_targeted_configs_cover_m7_v3_open_questions():
    graph_config = load_m7_config(PROJECT_ROOT / "configs" / "m8_targeted_graph_tradeoff.json")
    tiebreak_config = load_m7_config(PROJECT_ROOT / "configs" / "m8_tiebreak_sensitivity.json")
    shared_config = load_m7_config(PROJECT_ROOT / "configs" / "m8_shared_head_collapse.json")

    graph_specs = generate_learning_specs(graph_config, quick=True)
    tiebreak_specs = generate_learning_specs(tiebreak_config, quick=True)
    shared_specs = generate_learning_specs(shared_config, quick=True)

    assert {spec.graph_mode for spec in graph_specs} == {"dynamic", "static", "entity_lite"}
    assert {spec.intent_tiebreak_margin for spec in tiebreak_specs} == {0.0, 0.03, 0.07, 0.12}
    assert {spec.head_mode for spec in shared_specs} == {"shared", "personalized"}
    assert graph_config.scenario_eval_seed_offsets == {"unseen_seed_eval": 100}
    assert tiebreak_config.scenario_eval_seed_offsets == {"unseen_seed_eval": 100}
    assert shared_config.scenario_eval_seed_offsets == {"unseen_seed_eval": 100}


def test_m8_gat_qualification_compares_simple_and_gat_with_true_unseen():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m8_gat_qualification.json")
    specs = generate_learning_specs(config)
    learning_commands = _learning_commands()

    assert config.tag == "m8_gat_qualification"
    assert config.scenario_eval_seed_offsets == {"unseen_seed_eval": 100}
    assert len(specs) == 4
    assert {spec.graph_encoder for spec in specs} == {"simple", "gat"}
    assert {spec.graph_mode for spec in specs} == {"dynamic"}

    commands: list[list[str]] = []
    for spec in specs:
        commands.extend(learning_commands(spec))
    assert len(commands) == 36
    assert any("--graph-encoder" in command and command[command.index("--graph-encoder") + 1] == "gat" for command in commands)


def test_m8_main_candidate_freezes_paper_scale_matrix():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m8_main_candidate.json")
    specs = generate_learning_specs(config, quick=True)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m8_main_candidate"
    assert config.seeds == [701, 702, 703, 704, 705]
    assert config.eval_seed_groups == [1701, 1702, 1703, 1704, 1705]
    assert config.scenario_eval_seed_offsets == {"unseen_seed_eval": 100}
    assert "graph_hmarl_personalized_dynamic_no_preference" in by_name
    assert by_name["graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007"].graph_encoder == "simple"
    assert by_name["graph_hmarl_personalized_dynamic_gat_history_pref_loss_tiebreak007"].graph_encoder == "gat"
    assert by_name["graph_hmarl_personalized_dynamic_gat_history_pref_loss_tiebreak007"].intent_tiebreak_margin == pytest.approx(0.07)


def test_m8_main_final_drops_gat_after_qualification_no_go():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m8_main_final.json")
    specs = generate_learning_specs(config, quick=True)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m8_main_final"
    assert "graph_hmarl_personalized_dynamic_gat_history_pref_loss_tiebreak007" not in by_name
    assert {spec.graph_encoder for spec in specs if spec.algorithm == "graph_hmarl"} == {"simple"}
    assert by_name["graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007"].intent_tiebreak_margin == pytest.approx(0.07)


def test_m8_main_final_command_groups_preserve_train_eval_order_and_total_size():
    module = _batch_module()
    config = load_m7_config(PROJECT_ROOT / "configs" / "m8_main_final.json")
    specs = generate_learning_specs(config)
    baseline_specs = module.generate_baseline_specs(config)

    groups = module.command_groups(specs, baseline_specs)
    indexed_groups, total = module._indexed_command_groups(groups)

    assert len(specs) == 40
    assert len(baseline_specs) == 15
    assert len(groups) == 55
    assert total == 855
    assert all(group[0][1][1].endswith("train.py") for group in indexed_groups[: len(specs)])
    assert all(command[1][1].endswith("evaluate.py") for group in indexed_groups[: len(specs)] for command in group[1:])
    assert all(group[0][1][1].endswith("run_rule_baseline.py") for group in indexed_groups[len(specs) :])


def test_m8_main_final_reduced_keeps_paper_screening_matrix_small():
    module = _batch_module()
    config = load_m7_config(PROJECT_ROOT / "configs" / "m8_main_final_reduced.json")
    specs = generate_learning_specs(config)
    baseline_specs = module.generate_baseline_specs(config)

    groups = module.command_groups(specs, baseline_specs)
    _, total = module._indexed_command_groups(groups)

    assert config.tag == "m8_main_final_reduced"
    assert config.seeds == [701, 702]
    assert config.eval_seed_groups == [1701, 1702]
    assert config.eval_scenarios == ["default_eval", "unseen_seed_eval", "mission_preference_shift"]
    assert len(specs) == 8
    assert len(baseline_specs) == 6
    assert total == 62
    assert {spec.updates for spec in specs} == {8}
    assert {spec.eval_episodes for spec in specs} == {5}
    assert {
        "flat_mappo_no_preference",
        "flat_hmarl_shared_no_preference",
        "entity_lite_hmarl_personalized_history_pref_loss_tiebreak007",
        "graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007",
    } == {spec.ablation for spec in specs}


def test_m8_main_v2_compact_confirm_expands_dynamic_and_keeps_core_controls():
    module = _batch_module()
    config = load_m7_config(PROJECT_ROOT / "configs" / "m8_main_v2_compact_confirm.json")
    specs = generate_learning_specs(config)
    baseline_specs = module.generate_baseline_specs(config)

    groups = module.command_groups(specs, baseline_specs)
    _, total = module._indexed_command_groups(groups)

    assert config.tag == "m8_main_v2_compact_confirm"
    assert config.seeds == [701, 702, 703]
    assert config.eval_seed_groups == [1701, 1702, 1703]
    assert config.eval_scenarios == ["default_eval", "unseen_seed_eval", "mission_preference_shift"]
    assert config.scenario_eval_seed_offsets == {"unseen_seed_eval": 100}
    assert len(specs) == 18
    assert len(baseline_specs) == 9
    assert total == 189
    assert {spec.updates for spec in specs} == {12}
    assert {spec.eval_episodes for spec in specs} == {8}
    assert {
        "flat_mappo_no_preference",
        "flat_hmarl_shared_no_preference",
        "entity_lite_hmarl_personalized_history_pref_loss_tiebreak007",
        "graph_hmarl_shared_dynamic_history_pref_loss",
        "graph_hmarl_personalized_entity_lite_history_pref_loss_tiebreak007",
        "graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007",
    } == {spec.ablation for spec in specs}
    assert "graph_hmarl_personalized_dynamic_gat_history_pref_loss_tiebreak007" not in {
        spec.ablation for spec in specs
    }
    assert "graph_hmarl_personalized_static_graph_history_pref_loss_tiebreak007" not in {
        spec.ablation for spec in specs
    }


def test_m8_main_v2_compact_core_drops_slow_graph_shared_control():
    module = _batch_module()
    config = load_m7_config(PROJECT_ROOT / "configs" / "m8_main_v2_compact_core.json")
    specs = generate_learning_specs(config)
    baseline_specs = module.generate_baseline_specs(config)

    groups = module.command_groups(specs, baseline_specs)
    _, total = module._indexed_command_groups(groups)

    assert config.tag == "m8_main_v2_compact_core"
    assert config.seeds == [701, 702, 703]
    assert config.eval_seed_groups == [1701, 1702, 1703]
    assert config.eval_scenarios == ["default_eval", "unseen_seed_eval", "mission_preference_shift"]
    assert len(specs) == 15
    assert len(baseline_specs) == 9
    assert total == 159
    assert {spec.updates for spec in specs} == {8}
    assert {spec.eval_episodes for spec in specs} == {5}
    assert {
        "flat_mappo_no_preference",
        "flat_hmarl_shared_no_preference",
        "entity_lite_hmarl_personalized_history_pref_loss_tiebreak007",
        "graph_hmarl_personalized_entity_lite_history_pref_loss_tiebreak007",
        "graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007",
    } == {spec.ablation for spec in specs}
    assert "graph_hmarl_shared_dynamic_history_pref_loss" not in {spec.ablation for spec in specs}


def test_m8_paper_table_confirm_keeps_only_final_candidates_and_strong_baselines():
    module = _batch_module()
    config = load_m7_config(PROJECT_ROOT / "configs" / "m8_paper_table_confirm.json")
    specs = generate_learning_specs(config)
    baseline_specs = module.generate_baseline_specs(config)

    groups = module.command_groups(specs, baseline_specs)
    _, total = module._indexed_command_groups(groups)

    assert config.tag == "m8_paper_table_confirm"
    assert config.seeds == [701, 702, 703]
    assert config.eval_seed_groups == [1704, 1705]
    assert config.scenario_eval_seed_offsets == {"unseen_seed_eval": 100}
    assert config.eval_scenarios == ["default_eval", "unseen_seed_eval", "mission_preference_shift"]
    assert config.algorithms == ["sleep", "rule"]
    assert len(specs) == 6
    assert len(baseline_specs) == 6
    assert total == 48
    assert {spec.updates for spec in specs} == {8}
    assert {spec.eval_episodes for spec in specs} == {5}
    assert {baseline.method for baseline in baseline_specs} == {"sleep", "rule"}
    assert {
        "graph_hmarl_personalized_entity_lite_history_pref_loss_tiebreak007",
        "graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007",
    } == {spec.ablation for spec in specs}
    assert {spec.graph_encoder for spec in specs} == {"simple"}
    assert {spec.graph_mode for spec in specs} == {"entity_lite", "dynamic"}


def test_batch_command_refuses_to_overwrite_active_running_run(tmp_path):
    module = _batch_module()
    run_dir = tmp_path / "active_run"
    run_dir.mkdir()
    (run_dir / "run_status.json").write_text(
        json.dumps({"status": "running", "config": {"run_type": "evaluation"}}),
        encoding="utf-8",
    )
    (run_dir / "metrics.csv").write_text("episode,total_return\n", encoding="utf-8")
    command = [sys.executable, "unused.py", "--run-id", "active_run"]

    with pytest.raises(module.BatchCommandError) as exc:
        module._run_batch_command(
            command,
            index=1,
            total=1,
            out_dir=str(tmp_path),
            tag="unit",
            overwrite=False,
            skip_existing=True,
            dry_run=False,
            active_run_wait_seconds=0,
            overwrite_running=False,
        )

    assert exc.value.failure["reason"] == "active_run_still_running"
    assert exc.value.failure["run_id"] == "active_run"


def test_learning_command_passes_pref_loss_only_to_training_when_nonzero():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_action_preference_loss_pilot.json")
    specs = generate_learning_specs(config, quick=True)
    by_name = {spec.ablation: spec for spec in specs}
    learning_commands = _learning_commands()

    pref_loss_commands = learning_commands(by_name["graph_hmarl_personalized_history_preference_loss"])
    train_cmd = pref_loss_commands[0]
    assert "--pref-loss-coef" in train_cmd
    assert train_cmd[train_cmd.index("--pref-loss-coef") + 1] == "0.05"
    assert all("--pref-loss-coef" not in command for command in pref_loss_commands[1:])

    current_train_cmd = learning_commands(by_name["graph_hmarl_personalized_history_current"])[0]
    assert "--pref-loss-coef" not in current_train_cmd


def test_learning_command_passes_graph_mode_to_train_and_eval():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_graph_entity_readiness_pilot.json")
    specs = generate_learning_specs(config, quick=True)
    by_name = {spec.ablation: spec for spec in specs}
    learning_commands = _learning_commands()

    commands = learning_commands(by_name["graph_hmarl_static_graph_history_pref_loss"])
    assert all("--graph-mode" in command for command in commands)
    assert all(command[command.index("--graph-mode") + 1] == "static" for command in commands)


def test_v4_learning_commands_keep_pref_loss_train_only_and_topk_eval_only():
    config = load_m7_config(PROJECT_ROOT / "configs" / "m7_action_preference_loss_pilot_v4.json")
    specs = generate_learning_specs(config, quick=True)
    by_name = {spec.ablation: spec for spec in specs}
    learning_commands = _learning_commands()

    pref_loss_commands = learning_commands(by_name["graph_hmarl_personalized_history_preference_loss"])
    assert "--pref-loss-coef" in pref_loss_commands[0]
    assert pref_loss_commands[0][pref_loss_commands[0].index("--pref-loss-coef") + 1] == "0.05"
    assert all("--pref-loss-coef" not in command for command in pref_loss_commands[1:])

    topk_commands = learning_commands(by_name["graph_hmarl_personalized_history_topk_mediator"])
    assert topk_commands[0][topk_commands[0].index("--mediator-mode") + 1] == "rule"
    assert all(command[command.index("--mediator-mode") + 1] == "topk" for command in topk_commands[1:])
    assert all(command[command.index("--action-selection-topk") + 1] == "5" for command in topk_commands[1:])


def test_train_cli_exposes_pref_loss_coef_when_source_interface_is_ready():
    train_source = (PROJECT_ROOT / "scripts" / "train.py").read_text(encoding="utf-8")
    if "--pref-loss-coef" not in train_source:
        pytest.xfail("pending train.py argparse/runtime support for action preference loss")

    completed = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "scripts" / "train.py"), "--help"],
        cwd=PROJECT_ROOT,
        check=True,
        text=True,
        capture_output=True,
    )
    assert "--pref-loss-coef" in completed.stdout


def test_train_cli_exposes_intent_entropy_coef_with_default_compatibility():
    completed = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "scripts" / "train.py"), "--help"],
        cwd=PROJECT_ROOT,
        check=True,
        text=True,
        capture_output=True,
    )
    assert "--intent-entropy-coef" in completed.stdout
    assert "--intent-balance-coef" in completed.stdout
    assert "--intent-balance-temperature" in completed.stdout
    assert "--intent-margin-coef" in completed.stdout
    assert "--intent-margin-target" in completed.stdout
    assert "--responsibility-router-mode" in completed.stdout
    assert "--responsibility-router-alpha" in completed.stdout
    assert "--responsibility-router-prior-coef" in completed.stdout


def test_eval_cli_exposes_intent_tiebreak_options():
    completed = subprocess.run(
        [sys.executable, str(PROJECT_ROOT / "scripts" / "evaluate.py"), "--help"],
        cwd=PROJECT_ROOT,
        check=True,
        text=True,
        capture_output=True,
    )
    assert "--intent-selection-mode" in completed.stdout
    assert "--intent-tiebreak-margin" in completed.stdout
    assert "--responsibility-router-mode" in completed.stdout


def test_m9_lrr_seed703_pilot_wires_learned_router_train_only_and_eval_argmax():
    config = load_m7_config("/home/waylandlee/research-proposal/cage4-eahmarl/configs/m9_lrr_seed703_pilot.json")
    specs = generate_learning_specs(config, quick=True)
    by_name = {spec.ablation: spec for spec in specs}
    assert set(by_name) == {
        "graph_hmarl_dynamic_argmax",
        "graph_hmarl_dynamic_fixed_tiebreak007",
        "graph_hmarl_dynamic_lrr_alpha05",
    }

    lrr = by_name["graph_hmarl_dynamic_lrr_alpha05"]
    assert lrr.responsibility_router_mode == "learned"
    assert lrr.responsibility_router_alpha == pytest.approx(0.5)
    assert lrr.responsibility_router_hidden_dim == 128
    assert lrr.responsibility_router_prior_coef == 0.0
    assert lrr.intent_selection_mode == "argmax"

    commands = _learning_commands()(lrr)
    train_cmd = commands[0]
    eval_cmds = commands[1:]
    assert "--responsibility-router-mode" in train_cmd
    assert train_cmd[train_cmd.index("--responsibility-router-mode") + 1] == "learned"
    assert "--responsibility-router-alpha" in train_cmd
    assert "--responsibility-router-prior-coef" not in train_cmd
    assert all(command[command.index("--intent-selection-mode") + 1] == "argmax" for command in eval_cmds)


def test_m9_lrr_prior_diagnostic_passes_router_prior_train_only():
    module = _batch_module()
    config = load_m7_config(PROJECT_ROOT / "configs" / "m9_lrr_prior_diagnostic.json")
    specs = generate_learning_specs(config)
    baseline_specs = module.generate_baseline_specs(config)
    groups = module.command_groups(specs, baseline_specs)
    _, total = module._indexed_command_groups(groups)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m9_lrr_prior_diagnostic"
    assert len(specs) == 2
    assert len(baseline_specs) == 0
    assert total == 10
    assert by_name["graph_hmarl_dynamic_lrr_prior_alpha025_coef002"].responsibility_router_prior_coef == pytest.approx(0.02)

    train_cmd = groups[0][0]
    eval_cmds = groups[0][1:]
    assert "--responsibility-router-prior-coef" in train_cmd
    assert train_cmd[train_cmd.index("--responsibility-router-prior-coef") + 1] == "0.02"
    assert all("--responsibility-router-prior-coef" not in command for command in eval_cmds)


def test_m10_topology_router_v2_pilot_compares_router_modes():
    module = _batch_module()
    config = load_m7_config(PROJECT_ROOT / "configs" / "m10_topology_router_v2_pilot.json")
    specs = generate_learning_specs(config, quick=True)
    baseline_specs = module.generate_baseline_specs(config, quick=True)
    groups = module.command_groups(specs, baseline_specs)
    _, total = module._indexed_command_groups(groups)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m10_topology_router_v2_pilot"
    assert len(specs) == 5
    assert len(baseline_specs) == 2
    assert total == 12
    assert by_name["graph_hmarl_dynamic_lrr_alpha05"].responsibility_router_mode == "learned"
    assert (
        by_name["graph_hmarl_dynamic_topology_router_alpha025_prior002"].responsibility_router_mode
        == "topology"
    )
    assert by_name["graph_hmarl_dynamic_topology_router_alpha025_prior002"].responsibility_router_alpha == pytest.approx(0.25)
    assert by_name["graph_hmarl_dynamic_topology_router_alpha025_prior002"].responsibility_router_prior_coef == pytest.approx(0.02)

    topology_group = next(
        group
        for group in groups
        if "graph_hmarl_dynamic_topology_router_alpha025_prior002" in group[0]
    )
    train_cmd = topology_group[0]
    eval_cmds = topology_group[1:]
    assert train_cmd[train_cmd.index("--responsibility-router-mode") + 1] == "topology"
    assert train_cmd[train_cmd.index("--responsibility-router-prior-coef") + 1] == "0.02"
    assert all("--responsibility-router-prior-coef" not in command for command in eval_cmds)
    assert all(command[command.index("--intent-selection-mode") + 1] == "argmax" for command in eval_cmds)


def test_m9_hetero_graph_prototype_compares_dynamic_and_hetero_modes():
    module = _batch_module()
    config = load_m7_config(PROJECT_ROOT / "configs" / "m9_hetero_graph_prototype.json")
    specs = generate_learning_specs(config)
    baseline_specs = module.generate_baseline_specs(config)
    groups = module.command_groups(specs, baseline_specs)
    _, total = module._indexed_command_groups(groups)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m9_hetero_graph_prototype"
    assert len(specs) == 2
    assert len(baseline_specs) == 0
    assert total == 8
    assert by_name["graph_hmarl_dynamic_m8_frozen_control"].graph_mode == "dynamic"
    assert by_name["graph_hmarl_hetero_entity_graph"].graph_mode == "hetero_entity"

    hetero_commands = groups[1]
    assert all("--graph-mode" in command for command in hetero_commands)
    assert all(command[command.index("--graph-mode") + 1] == "hetero_entity" for command in hetero_commands)


def test_m9_hetero_graph_ablation_expands_entity_variants():
    module = _batch_module()
    config = load_m7_config(PROJECT_ROOT / "configs" / "m9_hetero_graph_ablation.json")
    specs = generate_learning_specs(config)
    baseline_specs = module.generate_baseline_specs(config)
    groups = module.command_groups(specs, baseline_specs)
    _, total = module._indexed_command_groups(groups)

    assert config.tag == "m9_hetero_graph_ablation"
    assert len(specs) == 10
    assert len(baseline_specs) == 0
    assert total == 50
    assert {spec.graph_mode for spec in specs} == {
        "dynamic",
        "hetero_host_subnet",
        "hetero_host_subnet_agent",
        "hetero_host_subnet_mission",
        "hetero_entity",
    }


def test_m9_hetero_relation_pilot_uses_relation_encoder():
    module = _batch_module()
    config = load_m7_config(PROJECT_ROOT / "configs" / "m9_hetero_relation_pilot.json")
    specs = generate_learning_specs(config)
    baseline_specs = module.generate_baseline_specs(config)
    groups = module.command_groups(specs, baseline_specs)
    _, total = module._indexed_command_groups(groups)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m9_hetero_relation_pilot"
    assert len(specs) == 8
    assert len(baseline_specs) == 0
    assert total == 32
    assert by_name["graph_hmarl_hetero_entity_relation"].graph_encoder == "relation"
    assert by_name["graph_hmarl_hetero_host_subnet_mission_relation"].graph_mode == "hetero_host_subnet_mission"

    relation_group = next(group for group in groups if "graph_hmarl_hetero_entity_relation" in group[0])
    train_cmd = relation_group[0]
    assert "--graph-encoder" in train_cmd
    assert train_cmd[train_cmd.index("--graph-encoder") + 1] == "relation"


def test_m9_hetero_final_gate_compares_only_main_hetero_candidates():
    module = _batch_module()
    config = load_m7_config(PROJECT_ROOT / "configs" / "m9_hetero_final_gate.json")
    specs = generate_learning_specs(config)
    baseline_specs = module.generate_baseline_specs(config)
    groups = module.command_groups(specs, baseline_specs)
    _, total = module._indexed_command_groups(groups)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m9_hetero_final_gate"
    assert config.eval_seed_groups == [1702]
    assert config.scenario_eval_seed_offsets == {"unseen_seed_eval": 100}
    assert len(specs) == 6
    assert len(baseline_specs) == 0
    assert total == 24
    assert set(by_name) == {
        "graph_hmarl_dynamic_m8_frozen_control",
        "graph_hmarl_hetero_entity_simple",
        "graph_hmarl_hetero_entity_relation",
    }
    assert by_name["graph_hmarl_hetero_entity_simple"].graph_mode == "hetero_entity"
    assert by_name["graph_hmarl_hetero_entity_relation"].graph_encoder == "relation"


def test_m11_hetero_relation_safe_pilot_compares_safe_relation_encoder():
    module = _batch_module()
    config = load_m7_config(PROJECT_ROOT / "configs" / "m11_hetero_relation_safe_pilot.json")
    specs = generate_learning_specs(config)
    baseline_specs = module.generate_baseline_specs(config)
    groups = module.command_groups(specs, baseline_specs)
    _, total = module._indexed_command_groups(groups)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m11_hetero_relation_safe_pilot"
    assert config.eval_seed_groups == [1703]
    assert config.scenario_eval_seed_offsets == {"unseen_seed_eval": 100}
    assert len(specs) == 6
    assert len(baseline_specs) == 0
    assert total == 24
    assert set(by_name) == {
        "graph_hmarl_dynamic_m8_frozen_control",
        "graph_hmarl_hetero_entity_relation",
        "graph_hmarl_hetero_entity_relation_safe",
    }
    assert by_name["graph_hmarl_hetero_entity_relation_safe"].graph_mode == "hetero_entity"
    assert by_name["graph_hmarl_hetero_entity_relation_safe"].graph_encoder == "relation_safe"

    safe_group = next(group for group in groups if "graph_hmarl_hetero_entity_relation_safe" in group[0])
    train_cmd = safe_group[0]
    assert "--graph-encoder" in train_cmd
    assert train_cmd[train_cmd.index("--graph-encoder") + 1] == "relation_safe"


def test_m12_relation_action_credit_pilot_trains_only_credit_variant():
    module = _batch_module()
    config = load_m7_config(PROJECT_ROOT / "configs" / "m12_relation_action_credit_pilot.json")
    specs = generate_learning_specs(config)
    baseline_specs = module.generate_baseline_specs(config)
    groups = module.command_groups(specs, baseline_specs)
    _, total = module._indexed_command_groups(groups)
    by_name = {spec.ablation: spec for spec in specs}

    assert config.tag == "m12_relation_action_credit_pilot"
    assert config.eval_seed_groups == [1703]
    assert config.scenario_eval_seed_offsets == {"unseen_seed_eval": 100}
    assert len(specs) == 6
    assert len(baseline_specs) == 0
    assert total == 24
    assert set(by_name) == {
        "graph_hmarl_dynamic_m8_frozen_control",
        "graph_hmarl_hetero_entity_relation",
        "graph_hmarl_hetero_entity_relation_action_credit",
    }
    credit = by_name["graph_hmarl_hetero_entity_relation_action_credit"]
    assert credit.graph_mode == "hetero_entity"
    assert credit.graph_encoder == "relation"
    assert credit.relation_action_penalty_coef == pytest.approx(2.0)

    credit_group = next(group for group in groups if "graph_hmarl_hetero_entity_relation_action_credit" in group[0])
    train_cmd = credit_group[0]
    eval_cmds = credit_group[1:]
    assert "--relation-action-penalty-coef" in train_cmd
    assert train_cmd[train_cmd.index("--relation-action-penalty-coef") + 1] == "2.0"
    assert all("--relation-action-penalty-coef" not in command for command in eval_cmds)


def test_host_alert_perturbation_is_deterministic():
    schema = build_observation_schema("blue_agent_0")
    obs = np.arange(schema.obs_length)
    p1 = perturb_host_alert_order("blue_agent_0", obs, seed=7)
    p2 = perturb_host_alert_order("blue_agent_0", obs, seed=7)
    p3 = perturb_host_alert_order("blue_agent_0", obs, seed=8)
    host_alert_mask = np.zeros(schema.obs_length, dtype=bool)
    for block in schema.subnet_blocks:
        proc = block["malicious_processes"]
        conn = block["network_connections"]
        host_alert_mask[proc.start : proc.stop] = True
        host_alert_mask[conn.start : conn.stop] = True
    assert np.array_equal(p1, p2)
    assert not np.array_equal(p1, p3)
    assert len(p1) == len(obs)
    assert np.array_equal(p1[~host_alert_mask], obs[~host_alert_mask])


def test_preference_modes_are_distinct():
    zones = ["restricted_zone_a_subnet", "restricted_zone_b_subnet"]
    none = build_preference("blue_agent_0", 1, zones, mode="none")
    static = build_preference("blue_agent_0", 1, zones, mode="static")
    shifted = build_preference("blue_agent_0", 1, zones, mode="shifted")
    assert max(none.zone_priority.values()) == 0.0
    assert static.zone_priority["restricted_zone_a_subnet"] > shifted.zone_priority["restricted_zone_a_subnet"]
    assert shifted.zone_priority["restricted_zone_b_subnet"] > static.zone_priority["restricted_zone_b_subnet"]


def test_mission_preference_shift_uses_family_specific_preference_modes():
    assert scenario_to_preference_mode("mission_preference_shift", "history_soft") == "shifted_history_soft"
    assert scenario_to_preference_mode("mission_preference_shift", "history") == "shifted_history"
    assert scenario_to_preference_mode("mission_preference_shift", "history_legacy") == "shifted_history_legacy"
    assert scenario_to_preference_mode("mission_preference_shift", "static") == "shifted"
    assert scenario_to_preference_mode("mission_preference_shift", "none") == "none"
    assert scenario_to_preference_mode("default_eval", "history_soft") == "history_soft"


def test_aggregator_reads_mock_metrics(tmp_path):
    runs = tmp_path / "runs"
    default = runs / "m7_eval_graph_default"
    perturb = runs / "m7_eval_graph_perturb"
    pilot_noise = runs / "m7_pilot_eval_graph_default"
    default.mkdir(parents=True)
    perturb.mkdir(parents=True)
    pilot_noise.mkdir(parents=True)
    (default / "config.json").write_text(
        json.dumps(
            {
                "run_type": "evaluation",
                "algorithm": "graph_hmarl",
                "seed": 1,
                "train_seed": 1,
                "eval_seed": 1001,
                "eval_seed_group": "1001",
                "tag": "m7",
                "eval_scenario": "default_eval",
                "ablation": "main",
            }
        ),
        encoding="utf-8",
    )
    (perturb / "config.json").write_text(
        json.dumps(
            {
                "run_type": "evaluation",
                "algorithm": "graph_hmarl",
                "seed": 1,
                "train_seed": 1,
                "eval_seed": 1002,
                "eval_seed_group": "1001",
                "tag": "m7",
                "eval_scenario": "host_alert_order_perturb",
                "ablation": "main",
            }
        ),
        encoding="utf-8",
    )
    (pilot_noise / "config.json").write_text(
        json.dumps(
            {
                "run_type": "evaluation",
                "algorithm": "graph_hmarl",
                "seed": 1,
                "train_seed": 1,
                "eval_seed": 1001,
                "eval_seed_group": "1001",
                "tag": "m7_pilot",
                "eval_scenario": "default_eval",
                "ablation": "main",
            }
        ),
        encoding="utf-8",
    )
    for path, returns in ((default, [10.0, 20.0]), (perturb, [5.0, 15.0])):
        with (path / "metrics.csv").open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(
                handle,
                fieldnames=[
                    "episode",
                    "steps",
                    "total_return",
                    "mean_agent_return",
                    "invalid_action_rate",
                    "mediator_intervention_rate",
                    "checkpoint_exists",
                    "action_type_distribution",
                    "intent_distribution",
                    "conflict_type_distribution",
                    "mission_preference_violation_rate",
                    "authority_violation_rate",
                    "mission_critical_block_rate",
                    "traffic_conflict_rate",
                    "mediator_changed_traffic_rate",
                    "preference_block_violation_rate",
                    "intent_entropy",
                    "restore_action_rate",
                    "traffic_control_action_rate",
                    "topk_mediator_replacement_rate",
                    "topk_selected_rank_mean",
                    "topk_critical_block_avoided_rate",
                    "topk_fallback_sleep_rate",
                    "topk_action_deviation_cost",
                    "per_agent_intent_distribution",
                ],
            )
            writer.writeheader()
            for episode, value in enumerate(returns):
                writer.writerow(
                    {
                        "episode": episode,
                        "steps": 1,
                        "total_return": value,
                        "mean_agent_return": value / 5,
                        "invalid_action_rate": 0.0,
                        "mediator_intervention_rate": 0.0,
                        "checkpoint_exists": True,
                        "action_type_distribution": json.dumps({"Analyse": episode + 1}),
                        "intent_distribution": json.dumps({"Investigate": episode + 1}),
                        "conflict_type_distribution": json.dumps({"duplicate_analyse": episode}),
                        "mission_preference_violation_rate": 0.0,
                        "authority_violation_rate": 0.0,
                        "mission_critical_block_rate": 0.0,
                        "traffic_conflict_rate": 0.0,
                        "mediator_changed_traffic_rate": 0.0,
                        "preference_block_violation_rate": 0.0,
                        "intent_entropy": 0.5,
                        "restore_action_rate": 0.0,
                        "traffic_control_action_rate": 0.0,
                        "topk_mediator_replacement_rate": 0.1,
                        "topk_selected_rank_mean": 2.0,
                        "topk_critical_block_avoided_rate": 0.05,
                        "topk_fallback_sleep_rate": 0.0,
                        "topk_action_deviation_cost": 0.1,
                        "per_agent_intent_distribution": json.dumps({"blue_agent_0": {"Investigate": episode + 1}}),
                    }
                )
    rows = collect_run_rows(runs, tag="m7")
    split = split_rows_by_type(rows)
    results = comparable_result_rows(rows)
    gaps = compute_generalization_gaps(rows)
    stats = compute_result_statistics(rows)
    assert len(rows) == 2
    assert len(split["evaluation"]) == 2
    assert len(split["train"]) == 0
    assert len(results) == 2
    assert rows[0]["mean_total_return"] == 15.0
    assert rows[0]["run_type"] == "evaluation"
    assert rows[0]["train_seed"] == 1
    assert rows[0]["checkpoint_load_success_rate"] == 1.0
    assert rows[0]["action_type_distribution"] == json.dumps({"Analyse": 3.0}, sort_keys=True)
    assert rows[0]["mean_intent_entropy"] == 0.5
    assert rows[0]["mean_mission_critical_block_rate"] == 0.0
    assert rows[0]["mean_mediator_changed_traffic_rate"] == 0.0
    assert rows[0]["mean_topk_mediator_replacement_rate"] == 0.1
    assert rows[0]["mean_topk_selected_rank_mean"] == 2.0
    assert rows[0]["mean_topk_critical_block_avoided_rate"] == 0.05
    assert rows[0]["mean_topk_fallback_sleep_rate"] == 0.0
    assert rows[0]["mean_topk_action_deviation_cost"] == 0.1
    assert len(gaps) == 1
    assert gaps[0]["train_seed"] == "1"
    assert gaps[0]["eval_seed_group"] == "1001"
    assert gaps[0]["generalization_gap"] == 5.0
    assert len(stats) == 2
    assert {row["eval_scenario"] for row in stats} == {"default_eval", "host_alert_order_perturb"}
    assert next(row for row in stats if row["eval_scenario"] == "default_eval")["n"] == 1


def test_aggregator_flags_m8_failure_cases():
    rows = [
        {
            "run_id": "collapse",
            "run_type": "evaluation",
            "algorithm": "graph_hmarl",
            "ablation": "main",
            "train_seed": 703,
            "eval_seed_group": 1701,
            "eval_scenario": "unseen_seed_eval",
            "graph_mode": "dynamic",
            "graph_encoder": "simple",
            "mean_total_return": -500.0,
            "mean_invalid_action_rate": 0.0,
            "mean_mission_critical_block_rate": 0.1,
            "mean_mediator_intervention_rate": 0.0,
            "mean_intent_entropy": 1.0,
            "mean_intent_tiebreak_rate": 0.36,
            "checkpoint_load_success_rate": 1.0,
        }
    ]

    failures = compute_failure_cases(rows)

    assert len(failures) == 1
    assert failures[0]["run_id"] == "collapse"
    assert failures[0]["failure_types"] == "mission_critical_block;intent_collapse;tiebreak_overuse"


def test_aggregator_accepts_legacy_metrics_without_topk_columns(tmp_path):
    runs = tmp_path / "runs"
    run = runs / "m7_eval_legacy"
    run.mkdir(parents=True)
    (run / "config.json").write_text(
        json.dumps(
            {
                "run_type": "evaluation",
                "algorithm": "graph_hmarl",
                "seed": 1,
                "train_seed": 1,
                "eval_seed": 1001,
                "eval_seed_group": "1001",
                "tag": "m7",
                "eval_scenario": "default_eval",
                "ablation": "main",
            }
        ),
        encoding="utf-8",
    )
    with (run / "metrics.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "episode",
                "steps",
                "total_return",
                "mean_agent_return",
                "invalid_action_rate",
                "mediator_intervention_rate",
                "checkpoint_exists",
                "intent_entropy",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "episode": 0,
                "steps": 1,
                "total_return": 10.0,
                "mean_agent_return": 2.0,
                "invalid_action_rate": 0.0,
                "mediator_intervention_rate": 0.0,
                "checkpoint_exists": True,
                "intent_entropy": 1.0,
            }
        )

    rows = collect_run_rows(runs, tag="m7")
    assert len(rows) == 1
    assert rows[0]["mean_total_return"] == 10.0
    assert rows[0]["mean_topk_mediator_replacement_rate"] == ""
    assert rows[0]["mean_topk_selected_rank_mean"] == ""
    assert rows[0]["mean_topk_critical_block_avoided_rate"] == ""
    assert rows[0]["mean_topk_fallback_sleep_rate"] == ""
    assert rows[0]["mean_topk_action_deviation_cost"] == ""


def test_aggregator_reads_training_preference_loss_metrics(tmp_path):
    runs = tmp_path / "runs"
    run = runs / "m7_train_pref_loss"
    run.mkdir(parents=True)
    (run / "checkpoint.pt").write_bytes(b"stub")
    (run / "config.json").write_text(
        json.dumps(
            {
                "run_type": "train",
                "algorithm": "graph_hmarl",
                "seed": 701,
                "train_seed": 701,
                "tag": "m7_action_preference_loss_pilot",
                "eval_scenario": "train",
                "ablation": "graph_hmarl_personalized_history_preference_loss",
                "preference_mode": "history_soft",
            }
        ),
        encoding="utf-8",
    )
    with (run / "metrics.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "episode",
                "steps",
                "mediator_intervention_rate",
                "pref_loss_coef",
                "loss_pref",
                "weighted_loss_pref",
                "intent_entropy_coef",
                "train_intent_entropy",
                "weighted_intent_entropy_bonus",
                "intent_balance_coef",
                "intent_balance_temperature",
                "intent_balance_loss",
                "weighted_intent_balance_loss",
                "intent_margin_coef",
                "intent_margin_target",
                "intent_margin_loss",
                "weighted_intent_margin_loss",
                "mean_train_intent_top1_margin",
                "preference_penalty_mean",
                "preference_penalty_active_rate",
                "checkpoint_exists",
                "action_type_distribution",
                "intent_distribution",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "episode": 0,
                "steps": 16,
                "mediator_intervention_rate": 0.1,
                "pref_loss_coef": 0.05,
                "loss_pref": 0.2,
                "weighted_loss_pref": 0.01,
                "intent_entropy_coef": 0.02,
                "train_intent_entropy": 1.25,
                "weighted_intent_entropy_bonus": 0.025,
                "intent_balance_coef": 0.05,
                "intent_balance_temperature": 0.15,
                "intent_balance_loss": 0.4,
                "weighted_intent_balance_loss": 0.02,
                "intent_margin_coef": 0.02,
                "intent_margin_target": 0.25,
                "intent_margin_loss": 0.5,
                "weighted_intent_margin_loss": 0.01,
                "mean_train_intent_top1_margin": 0.9,
                "preference_penalty_mean": 0.5,
                "preference_penalty_active_rate": 0.1,
                "checkpoint_exists": True,
                "action_type_distribution": json.dumps({"AllowTrafficZone": 3}),
                "intent_distribution": json.dumps({"ControlTraffic": 3}),
            }
        )

    rows = collect_run_rows(runs, tag="m7_action_preference_loss_pilot")

    assert len(rows) == 1
    assert rows[0]["run_type"] == "train"
    assert rows[0]["mean_pref_loss_coef"] == 0.05
    assert rows[0]["mean_pref_loss_value"] == 0.2
    assert rows[0]["mean_weighted_loss_pref"] == 0.01
    assert rows[0]["mean_intent_entropy_coef"] == 0.02
    assert rows[0]["mean_train_intent_entropy"] == 1.25
    assert rows[0]["mean_weighted_intent_entropy_bonus"] == 0.025
    assert rows[0]["mean_intent_balance_coef"] == 0.05
    assert rows[0]["mean_intent_balance_temperature"] == 0.15
    assert rows[0]["mean_intent_balance_loss"] == 0.4
    assert rows[0]["mean_weighted_intent_balance_loss"] == 0.02
    assert rows[0]["mean_intent_margin_coef"] == 0.02
    assert rows[0]["mean_intent_margin_target"] == 0.25
    assert rows[0]["mean_intent_margin_loss"] == 0.5
    assert rows[0]["mean_weighted_intent_margin_loss"] == 0.01
    assert rows[0]["mean_train_intent_top1_margin"] == 0.9
    assert rows[0]["mean_preference_penalty_mean"] == 0.5
    assert rows[0]["mean_preference_penalty_active_rate"] == 0.1
    assert rows[0]["checkpoint_exists"] is True
    assert rows[0]["action_type_distribution"] == json.dumps({"AllowTrafficZone": 3.0}, sort_keys=True)
