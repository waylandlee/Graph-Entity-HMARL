import json

from scripts.analyze_target_rank_gap import build_target_rank_rows, summarize_target_rank_rows


def _write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def _action(index, action_type, target):
    return {
        "index": index,
        "label": f"{action_type} {target}",
        "action_type": action_type,
        "target_entity": target,
    }


def test_target_rank_gap_marks_candidate_target_rank_and_score(tmp_path):
    baseline = tmp_path / "baseline"
    candidate = tmp_path / "candidate"
    baseline.mkdir()
    candidate.mkdir()
    _write_jsonl(baseline / "episode.jsonl", [{"episode": 0, "total_return": -15.0}])
    _write_jsonl(candidate / "episode.jsonl", [{"episode": 0, "total_return": -5.0}])
    _write_jsonl(
        baseline / "action_selection.jsonl",
        [
            {
                "episode": 0,
                "step": 0,
                "agent": "blue_agent_3",
                "selected_intent": "Investigate",
                "final_action": _action(1, "Analyse", "server_1"),
                "adjusted_top_actions": [
                    {**_action(1, "Analyse", "server_1"), "score": 0.32},
                    {**_action(7, "Analyse", "user_1"), "score": 0.22},
                ],
            }
        ],
    )
    _write_jsonl(
        candidate / "action_selection.jsonl",
        [
            {
                "episode": 0,
                "step": 0,
                "agent": "blue_agent_3",
                "selected_intent": "Investigate",
                "final_action": _action(7, "Analyse", "user_1"),
            }
        ],
    )

    rows = build_target_rank_rows(baseline, candidate, label="oracle")
    summary = summarize_target_rank_rows(rows, "oracle")

    assert len(rows) == 1
    assert rows[0]["candidate_target_in_baseline_adjusted_topk"] == 1
    assert rows[0]["candidate_target_baseline_adjusted_rank"] == 2
    assert rows[0]["candidate_minus_baseline_adjusted_score"] == -0.1
    assert rows[0]["replacement_cost_label"] == "helpful"
    assert summary[0]["candidate_target_in_topk_rate"] == 1.0
    assert summary[0]["reading"] == "target_drift_near_topk_candidate"


def test_target_rank_gap_filters_action_type_changes(tmp_path):
    baseline = tmp_path / "baseline"
    candidate = tmp_path / "candidate"
    baseline.mkdir()
    candidate.mkdir()
    _write_jsonl(baseline / "episode.jsonl", [{"episode": 0, "total_return": 0.0}])
    _write_jsonl(candidate / "episode.jsonl", [{"episode": 0, "total_return": 0.0}])
    _write_jsonl(
        baseline / "action_selection.jsonl",
        [{"episode": 0, "step": 0, "agent": "blue_agent_0", "final_action": _action(1, "Monitor", "")}],
    )
    _write_jsonl(
        candidate / "action_selection.jsonl",
        [{"episode": 0, "step": 0, "agent": "blue_agent_0", "final_action": _action(2, "Analyse", "host_0")}],
    )

    assert build_target_rank_rows(baseline, candidate, label="oracle") == []
