import csv
import json
from pathlib import Path

from scripts.analyze_m8_s4_hybrid_sweep import analyze_action_selection, build_compact_rows, summarize_variants


def test_analyze_action_selection_counts_overrides(tmp_path: Path):
    path = tmp_path / "action_selection.jsonl"
    records = [
        {
            "final_action": {"action_type": "Restore"},
            "scenario4_hybrid_proposal": {
                "enabled": True,
                "proposal": "rule",
                "override_mode": "restore_remove_when_policy_idle",
                "override_applied": True,
                "selected_action_type": "Monitor",
                "proposal_action_type": "Restore",
            },
        },
        {
            "final_action": {"action_type": "Remove"},
            "scenario4_hybrid_proposal": {
                "enabled": True,
                "proposal": "rule",
                "override_mode": "restore_remove_when_policy_idle",
                "override_applied": False,
                "selected_action_type": "Remove",
                "proposal_action_type": "Monitor",
            },
        },
        {"scenario4_hybrid_proposal": {"enabled": False}},
    ]
    path.write_text("\n".join(json.dumps(record) for record in records), encoding="utf-8")
    stats = analyze_action_selection(path)
    assert stats["action_selection_rows"] == 3
    assert stats["hybrid_enabled_rows"] == 2
    assert stats["hybrid_override_count"] == 1
    assert stats["hybrid_override_rate"] == 0.5
    assert stats["hybrid_override_pair_distribution"] == {"Monitor->Restore": 1}


def test_compact_and_variant_summary_join_eval_rows_with_action_logs(tmp_path: Path):
    runs_dir = tmp_path / "runs"
    run_dir = runs_dir / "run_a"
    run_dir.mkdir(parents=True)
    (run_dir / "action_selection.jsonl").write_text(
        json.dumps(
            {
                "final_action": {"action_type": "Restore"},
                "scenario4_hybrid_proposal": {
                    "enabled": True,
                    "proposal": "rule",
                    "override_mode": "restore_remove_always",
                    "override_applied": True,
                    "selected_action_type": "Sleep",
                    "proposal_action_type": "Restore",
                },
            }
        )
        + "\n",
        encoding="utf-8",
    )
    rows = [
        {
            "run_id": "run_a",
            "ablation": "variant_a",
            "eval_scenario": "default_eval",
            "mean_step_mean_reward_score": "-10",
            "mean_restore_action_rate": "0.1",
            "mean_traffic_control_action_rate": "0.2",
            "mean_invalid_action_rate": "0",
            "mean_mission_critical_block_rate": "0",
            "mean_intent_entropy": "0",
            "mean_agent_intent_collapse_count": "1",
            "mean_intent_prob_entropy": "1.5",
        }
    ]
    compact = build_compact_rows(rows, runs_dir)
    assert compact[0]["hybrid_override_rate"] == 1.0
    summary = summarize_variants(compact)
    assert summary[0]["variant"] == "variant_a"
    assert summary[0]["hybrid_override_count"] == 1
    assert summary[0]["default_score"] == -10.0
