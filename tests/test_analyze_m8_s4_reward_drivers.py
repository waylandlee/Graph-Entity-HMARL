from __future__ import annotations

import csv
import json
from pathlib import Path

from scripts.analyze_m8_s4_reward_drivers import collect_run_diagnostics, summarize_by_variant


def _write_run(root: Path, run_id: str, *, variant: str, scenario: str, score: float, restore_rate: float) -> None:
    run_dir = root / run_id
    run_dir.mkdir(parents=True)
    (run_dir / "config.json").write_text(
        json.dumps({"ablation": variant, "eval_scenario": scenario, "seed": 123}),
        encoding="utf-8",
    )
    with (run_dir / "metrics.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "step_mean_reward_score",
                "invalid_action_rate",
                "mission_critical_block_rate",
                "restore_action_rate",
                "traffic_control_action_rate",
                "soft_penalty_candidate_rate",
                "action_type_distribution",
                "per_agent_return",
                "done_reason",
            ],
        )
        writer.writeheader()
        writer.writerow(
            {
                "step_mean_reward_score": score,
                "invalid_action_rate": 0.0,
                "mission_critical_block_rate": 0.0,
                "restore_action_rate": restore_rate,
                "traffic_control_action_rate": 0.2,
                "soft_penalty_candidate_rate": 0.1,
                "action_type_distribution": json.dumps({"Sleep": 3, "Restore": int(restore_rate > 0)}),
                "per_agent_return": json.dumps({"blue_agent_0": score}),
                "done_reason": "episode_finished",
            }
        )


def test_collect_run_diagnostics_flags_no_restore(tmp_path: Path) -> None:
    tag = "m8_s4_fair_keep_eval_matrix"
    _write_run(
        tmp_path,
        f"{tag}_eval_s4_e0_original_rule_default_eval_train_seed702_eval_seed1706",
        variant="s4_e0_original_rule",
        scenario="default_eval",
        score=-7000.0,
        restore_rate=0.0,
    )

    rows = collect_run_diagnostics(tmp_path, tag)

    assert len(rows) == 1
    assert rows[0]["variant"] == "s4_e0_original_rule"
    assert rows[0]["scenario"] == "default_eval"
    assert rows[0]["no_restore_signal"] is True
    assert rows[0]["large_negative_score"] is True
    assert rows[0]["top_action_type"] == "Sleep"


def test_summarize_by_variant_computes_unseen_gap(tmp_path: Path) -> None:
    tag = "m8_s4_fair_keep_eval_matrix"
    _write_run(
        tmp_path,
        f"{tag}_eval_s4_e0_original_rule_default_eval_train_seed702_eval_seed1706",
        variant="s4_e0_original_rule",
        scenario="default_eval",
        score=-7000.0,
        restore_rate=0.0,
    )
    _write_run(
        tmp_path,
        f"{tag}_eval_s4_e0_original_rule_unseen_seed_eval_train_seed702_eval_seed1806",
        variant="s4_e0_original_rule",
        scenario="unseen_seed_eval",
        score=-6000.0,
        restore_rate=0.1,
    )

    rows = collect_run_diagnostics(tmp_path, tag)
    summary = summarize_by_variant(rows)

    assert len(summary) == 1
    assert summary[0]["overall_step_score"] == -6500.0
    assert summary[0]["unseen_minus_default"] == 1000.0
    assert summary[0]["no_restore_runs"] == 1
