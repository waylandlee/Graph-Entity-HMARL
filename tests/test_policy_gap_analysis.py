import json

from scripts.analyze_policy_gap import _agent_rows, _compare_runs, _summarize_run


def _write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def _action(action_type, target):
    return {
        "label": f"{action_type} {target}",
        "action_type": action_type,
        "target_entity": target,
    }


def test_policy_gap_analysis_compares_aligned_actions(tmp_path):
    baseline = tmp_path / "baseline"
    candidate = tmp_path / "candidate"
    baseline.mkdir()
    candidate.mkdir()
    (baseline / "config.json").write_text('{"eval_scenario": "unseen_seed_eval", "eval_seed": 1803}', encoding="utf-8")
    (candidate / "config.json").write_text('{"eval_scenario": "unseen_seed_eval", "eval_seed": 1803}', encoding="utf-8")
    _write_jsonl(
        baseline / "episode.jsonl",
        [{"episode": 0, "total_return": -5.0, "per_agent_return": {"blue_agent_0": -1.0}}],
    )
    _write_jsonl(
        candidate / "episode.jsonl",
        [{"episode": 0, "total_return": -30.0, "per_agent_return": {"blue_agent_0": -6.0}}],
    )
    _write_jsonl(
        baseline / "action_selection.jsonl",
        [
            {
                "episode": 0,
                "step": 0,
                "agent": "blue_agent_0",
                "selected_intent": "Investigate",
                "final_action": _action("Analyse", "host_0"),
            }
        ],
    )
    _write_jsonl(
        candidate / "action_selection.jsonl",
        [
            {
                "episode": 0,
                "step": 0,
                "agent": "blue_agent_0",
                "selected_intent": "Stabilize",
                "final_action": _action("Monitor", "host_1"),
            }
        ],
    )

    run_summary = _summarize_run("candidate", candidate)
    comparison, pair_rows = _compare_runs("baseline", baseline, "candidate", candidate)
    agent_rows = _agent_rows("candidate", candidate)

    assert run_summary["mean_return"] == -30.0
    assert comparison["candidate_minus_baseline_return"] == -25.0
    assert comparison["intent_changed_rate"] == 1.0
    assert comparison["action_type_changed_rate"] == 1.0
    assert comparison["target_changed_rate"] == 1.0
    assert comparison["top_target_transitions"] == "host_0->host_1:1/1"
    assert pair_rows[0]["baseline_action_type"] == "Analyse"
    assert pair_rows[0]["candidate_action_type"] == "Monitor"
    assert agent_rows[0]["mean_agent_return"] == -6.0
