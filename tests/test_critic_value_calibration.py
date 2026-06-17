import json

import pytest

from scripts.analyze_critic_value_calibration import (
    build_group_summary,
    load_value_predictions,
    return_target_bucket,
    step_bucket,
)


def _write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def _sample(step, target, *, scenario="unseen_seed_eval", agent="blue_agent_0", ref=0.0, cand=0.0):
    return {
        "scenario": scenario,
        "episode": 0,
        "step": step,
        "agent": agent,
        "values": {"dynamic": ref, "hetero": cand},
        "reward": 0.0,
        "done": False,
        "return_target": target,
    }


def test_load_value_predictions_expands_candidate_errors(tmp_path):
    path = tmp_path / "value_predictions.jsonl"
    _write_jsonl(path, [_sample(0, -2.0, ref=-1.0, cand=-2.5)])

    rows = load_value_predictions([("behavior_a", path)])

    assert len(rows) == 2
    hetero = next(row for row in rows if row["candidate"] == "hetero")
    assert hetero["behavior_label"] == "behavior_a"
    assert hetero["return_target_bucket"] == "target_neg_1_to_5"
    assert hetero["abs_error"] == pytest.approx(0.5)
    assert hetero["step_bucket"] == "early_0_2"


def test_group_summary_marks_strict_calibration_candidate(tmp_path):
    path = tmp_path / "value_predictions.jsonl"
    _write_jsonl(
        path,
        [
            _sample(0, -2.0, ref=0.0, cand=-2.0),
            _sample(1, -2.0, ref=0.0, cand=-1.8),
            _sample(2, -2.0, ref=0.0, cand=-2.1),
        ],
    )
    rows = load_value_predictions([("behavior_a", path)])

    summary = build_group_summary(
        rows,
        reference="dynamic",
        families=["scenario_target"],
        min_rows=3,
        min_rmse_improvement=0.05,
        min_mae_improvement=0.0,
        min_better_rate=0.5,
        require_nonzero_target=True,
    )

    assert len(summary) == 1
    assert summary[0]["candidate"] == "hetero"
    assert summary[0]["calibration_slice_candidate"] == 1
    assert summary[0]["rmse_improvement"] > 0.0


def test_zero_return_rows_block_nonzero_required_gate(tmp_path):
    path = tmp_path / "value_predictions.jsonl"
    _write_jsonl(
        path,
        [
            _sample(0, 0.0, ref=-1.0, cand=0.0, scenario="default_eval"),
            _sample(1, 0.0, ref=-1.0, cand=0.0, scenario="default_eval"),
        ],
    )
    rows = load_value_predictions([("behavior_a", path)])

    summary = build_group_summary(
        rows,
        reference="dynamic",
        families=["scenario"],
        min_rows=2,
        min_rmse_improvement=0.05,
        min_mae_improvement=0.0,
        min_better_rate=0.5,
        require_nonzero_target=True,
    )

    assert summary[0]["calibration_slice_candidate"] == 0
    assert "contains_zero_return_targets" in summary[0]["rejection_reasons"]
    assert summary[0]["reading"] == "candidate_better_but_below_gate"


def test_buckets_are_stable():
    assert step_bucket(0) == "early_0_2"
    assert step_bucket(5) == "mid_3_9"
    assert step_bucket(10) == "late_10_plus"
    assert return_target_bucket(0.0) == "target_zero"
    assert return_target_bucket(-0.5) == "target_neg_lt_1"
    assert return_target_bucket(-2.0) == "target_neg_1_to_5"
    assert return_target_bucket(-7.0) == "target_neg_ge_5"
