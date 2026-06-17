from __future__ import annotations

import csv

from cage4_eahmarl.training.metrics import EpisodeAccumulator, aggregate_episode_summaries
from scripts.align_m15_evaluator_metrics import summarize_project_run


def test_episode_accumulator_records_step_mean_reward_score():
    acc = EpisodeAccumulator(episode=0)
    acc.record_step({"blue_agent_0": 1.0, "blue_agent_1": -3.0}, {}, {})
    acc.record_step({"blue_agent_0": 3.0, "blue_agent_1": 1.0}, {}, {})

    summary = acc.summary()

    assert summary["sum_agent_return"] == 2.0
    assert summary["mean_agent_return"] == 1.0
    assert summary["step_mean_reward_score"] == 1.0


def test_aggregate_episode_summaries_exposes_aligned_score():
    summary = aggregate_episode_summaries(
        [
            {
                "total_return": 10.0,
                "sum_agent_return": 10.0,
                "mean_agent_return": 2.0,
                "step_mean_reward_score": 2.0,
                "invalid_action_rate": 0.0,
                "mediator_intervention_rate": 0.0,
            },
            {
                "total_return": 20.0,
                "sum_agent_return": 20.0,
                "mean_agent_return": 4.0,
                "step_mean_reward_score": 4.0,
                "invalid_action_rate": 0.0,
                "mediator_intervention_rate": 0.0,
            },
        ]
    )

    assert summary["mean_sum_agent_return"] == 15.0
    assert summary["mean_agent_return"] == 3.0
    assert summary["mean_step_mean_reward_score"] == 3.0


def test_alignment_falls_back_to_mean_agent_return_for_legacy_runs(tmp_path):
    run_dir = tmp_path / "legacy"
    run_dir.mkdir()
    with (run_dir / "metrics.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "episode",
                "total_return",
                "mean_agent_return",
                "invalid_action_rate",
                "mission_critical_block_rate",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "episode": 0,
                "total_return": -10.0,
                "mean_agent_return": -2.0,
                "invalid_action_rate": 0.0,
                "mission_critical_block_rate": 0.0,
            }
        )

    row = summarize_project_run(run_dir, "legacy")

    assert row["mean_sum_agent_return"] == -10.0
    assert row["mean_agent_return"] == -2.0
    assert row["mean_step_mean_reward_score"] == -2.0
    assert row["score_source"].startswith("fallback")
