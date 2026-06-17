import json

import pytest

from cage4_eahmarl.training.logger import RunLogger
from cage4_eahmarl.training.metrics import aggregate_episode_summaries


def test_run_logger_rejects_existing_artifact_dir(tmp_path):
    logger = RunLogger(tmp_path, run_id="repeat_run")
    config = {"run_type": "evaluation", "algorithm": "mappo"}
    logger.write_config(config)
    logger.mark_running(command="pytest", config=config)
    logger.mark_completed()

    with pytest.raises(FileExistsError):
        RunLogger(tmp_path, run_id="repeat_run")


def test_run_logger_overwrite_and_status_file(tmp_path):
    logger = RunLogger(tmp_path, run_id="status_run")
    config = {"run_type": "train", "algorithm": "hmarl"}
    logger.write_config(config)
    logger.mark_running(command="pytest", config=config)
    logger.mark_completed({"checkpoint_exists": False})

    status = json.loads((logger.run_dir / "run_status.json").read_text(encoding="utf-8"))
    assert status["status"] == "completed"
    assert status["command"] == "pytest"
    assert status["config"]["algorithm"] == "hmarl"
    assert status["artifact_checks"]["config_exists"] is True

    overwritten = RunLogger(tmp_path, run_id="status_run", overwrite=True)
    assert overwritten.run_dir.exists()
    assert not (overwritten.run_dir / "run_status.json").exists()


def test_run_logger_failed_status(tmp_path):
    logger = RunLogger(tmp_path, run_id="failed_run")
    config = {"run_type": "evaluation", "algorithm": "graph_hmarl"}
    logger.write_config(config)
    logger.mark_running(command="pytest", config=config)
    logger.mark_failed("intentional failure")

    status = json.loads((logger.run_dir / "run_status.json").read_text(encoding="utf-8"))
    assert status["status"] == "failed"
    assert status["error_message"] == "intentional failure"


def test_run_logger_writes_topk_mediator_metrics(tmp_path):
    logger = RunLogger(tmp_path, run_id="topk_metrics")
    logger.write_metrics(
        [
            {
                "episode": 0,
                "steps": 1,
                "total_return": -1.0,
                "mean_agent_return": -0.2,
                "topk_mediator_replacement_rate": 0.2,
                "topk_selected_rank_mean": 2.0,
                "topk_critical_block_avoided_rate": 0.1,
                "topk_fallback_sleep_rate": 0.0,
                "topk_action_deviation_cost": 0.2,
            }
        ]
    )

    header, row = (logger.run_dir / "metrics.csv").read_text(encoding="utf-8").splitlines()[:2]
    assert "topk_mediator_replacement_rate" in header
    assert "topk_selected_rank_mean" in header
    assert "topk_fallback_sleep_rate" in header
    assert "0.2" in row


def test_run_logger_writes_preference_loss_metrics(tmp_path):
    logger = RunLogger(tmp_path, run_id="pref_loss_metrics")
    logger.write_metrics(
        [
            {
                "episode": 0,
                "steps": 1,
                "total_return": -1.0,
                "mean_agent_return": -0.2,
                "pref_loss_coef": 0.05,
                "pref_loss_value": 0.125,
            }
        ]
    )

    header, row = (logger.run_dir / "metrics.csv").read_text(encoding="utf-8").splitlines()[:2]
    assert "pref_loss_coef" in header
    assert "pref_loss_value" in header
    assert "0.05" in row
    assert "0.125" in row


def test_topk_rank_mean_ignores_episodes_without_selection():
    summary = aggregate_episode_summaries(
        [
            {
                "total_return": 0.0,
                "invalid_action_rate": 0.0,
                "mediator_intervention_rate": 0.0,
                "topk_selected_rank_mean": "",
                "topk_selected_rank_sum": 0.0,
                "topk_selected_rank_count": 0,
            },
            {
                "total_return": 0.0,
                "invalid_action_rate": 0.0,
                "mediator_intervention_rate": 0.0,
                "topk_selected_rank_mean": 3.0,
                "topk_selected_rank_sum": 6.0,
                "topk_selected_rank_count": 2,
            },
        ]
    )

    assert summary["mean_topk_selected_rank_mean"] == 3.0


def test_preference_loss_summary_accepts_current_and_future_field_names():
    summary = aggregate_episode_summaries(
        [
            {
                "total_return": 0.0,
                "invalid_action_rate": 0.0,
                "mediator_intervention_rate": 0.0,
                "pref_loss_coef": 0.0,
                "pref_loss_value": 0.0,
            },
            {
                "total_return": 0.0,
                "invalid_action_rate": 0.0,
                "mediator_intervention_rate": 0.0,
                "action_preference_loss_coef": 0.1,
                "action_preference_loss": 0.25,
            },
            {
                "total_return": 0.0,
                "invalid_action_rate": 0.0,
                "mediator_intervention_rate": 0.0,
                "pref_loss_coef": 0.05,
                "loss_pref": 0.125,
            },
        ]
    )

    assert summary["mean_pref_loss_coef"] == pytest.approx(0.05)
    assert summary["mean_pref_loss_value"] == 0.125


def test_intent_entropy_bonus_summary_uses_present_fields_only():
    summary = aggregate_episode_summaries(
        [
            {
                "total_return": 0.0,
                "invalid_action_rate": 0.0,
                "mediator_intervention_rate": 0.0,
            },
            {
                "total_return": 0.0,
                "invalid_action_rate": 0.0,
                "mediator_intervention_rate": 0.0,
                "intent_entropy_coef": 0.02,
                "train_intent_entropy": 1.3,
                "weighted_intent_entropy_bonus": 0.026,
            },
        ]
    )

    assert summary["mean_intent_entropy_coef"] == pytest.approx(0.02)
    assert summary["mean_train_intent_entropy"] == pytest.approx(1.3)
    assert summary["mean_weighted_intent_entropy_bonus"] == pytest.approx(0.026)


def test_intent_stability_summary_uses_present_fields_only():
    summary = aggregate_episode_summaries(
        [
            {
                "total_return": 0.0,
                "invalid_action_rate": 0.0,
                "mediator_intervention_rate": 0.0,
            },
            {
                "total_return": 0.0,
                "invalid_action_rate": 0.0,
                "mediator_intervention_rate": 0.0,
                "intent_balance_coef": 0.05,
                "intent_balance_temperature": 0.15,
                "intent_balance_loss": 0.4,
                "weighted_intent_balance_loss": 0.02,
                "intent_margin_coef": 0.02,
                "intent_margin_target": 0.25,
                "intent_margin_loss": 0.5,
                "weighted_intent_margin_loss": 0.01,
                "mean_train_intent_top1_margin": 0.9,
                "mean_eval_intent_top1_margin": 0.7,
                "mean_intent_prob_entropy": 1.4,
                "agent_intent_collapse_count": 2,
            },
        ]
    )

    assert summary["mean_intent_balance_coef"] == pytest.approx(0.05)
    assert summary["mean_intent_balance_temperature"] == pytest.approx(0.15)
    assert summary["mean_intent_balance_loss"] == pytest.approx(0.4)
    assert summary["mean_weighted_intent_balance_loss"] == pytest.approx(0.02)
    assert summary["mean_intent_margin_coef"] == pytest.approx(0.02)
    assert summary["mean_intent_margin_target"] == pytest.approx(0.25)
    assert summary["mean_intent_margin_loss"] == pytest.approx(0.5)
    assert summary["mean_weighted_intent_margin_loss"] == pytest.approx(0.01)
    assert summary["mean_train_intent_top1_margin"] == pytest.approx(0.9)
    assert summary["mean_eval_intent_top1_margin"] == pytest.approx(0.7)
    assert summary["mean_intent_prob_entropy"] == pytest.approx(1.4)
    assert summary["mean_agent_intent_collapse_count"] == pytest.approx(2.0)
