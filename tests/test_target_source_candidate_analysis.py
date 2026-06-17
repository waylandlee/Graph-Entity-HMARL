import json

from scripts.analyze_target_source_candidates import summarize_pairs


def _write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def _action(index, action_type, target):
    return {
        "index": index,
        "label": f"{action_type} {target}".strip(),
        "action_type": action_type,
        "target_entity": target,
        "is_valid": True,
    }


def _make_run(path, *, eval_seed, total_return, final_target, topk_target=None, safety_rate=0.0):
    path.mkdir()
    (path / "config.json").write_text(json.dumps({"eval_seed": eval_seed}), encoding="utf-8")
    _write_jsonl(
        path / "episode.jsonl",
        [
            {
                "episode": 0,
                "total_return": total_return,
                "invalid_action_rate": safety_rate,
                "mission_critical_block_rate": 0.0,
                "traffic_conflict_rate": 0.0,
                "mediator_changed_traffic_rate": 0.0,
                "preference_block_violation_rate": 0.0,
                "authority_violation_rate": 0.0,
                "mission_preference_violation_rate": 0.0,
            }
        ],
    )
    top_actions = [{**_action(1, "Analyse", final_target), "score": 0.4}]
    if topk_target:
        top_actions.append({**_action(2, "Analyse", topk_target), "score": 0.3})
    _write_jsonl(
        path / "action_selection.jsonl",
        [
            {
                "episode": 0,
                "step": 0,
                "agent": "blue_agent_0",
                "selected_intent": "Investigate",
                "final_action": _action(1, "Analyse", final_target),
                "adjusted_top_actions": top_actions,
            }
        ],
    )


def test_source_mining_marks_positive_target_source_candidate(tmp_path):
    baseline = tmp_path / "baseline"
    candidate = tmp_path / "candidate"
    _make_run(baseline, eval_seed=1804, total_return=-10.0, final_target="host_a", topk_target="host_b")
    _make_run(candidate, eval_seed=1804, total_return=0.0, final_target="host_b")

    _, pair_rows, target_rows = summarize_pairs(
        [("base", baseline)],
        [("cand", candidate)],
        min_return_delta=0.0,
        require_eval_seed_match=True,
    )

    assert pair_rows[0]["usable_target_source_candidate"] == 1
    assert pair_rows[0]["reading"] == "positive_target_source_candidate"
    assert pair_rows[0]["same_action_target_drift_rows"] == 1
    assert pair_rows[0]["topk_target_drift_rows"] == 1
    assert len(target_rows) == 1
    assert target_rows[0]["candidate_target_baseline_adjusted_rank"] == 2


def test_source_mining_rejects_return_improvement_without_target_drift(tmp_path):
    baseline = tmp_path / "baseline"
    candidate = tmp_path / "candidate"
    _make_run(baseline, eval_seed=1804, total_return=-10.0, final_target="host_a")
    _make_run(candidate, eval_seed=1804, total_return=0.0, final_target="host_a")

    _, pair_rows, target_rows = summarize_pairs(
        [("base", baseline)],
        [("cand", candidate)],
        min_return_delta=0.0,
        require_eval_seed_match=True,
    )

    assert pair_rows[0]["usable_target_source_candidate"] == 0
    assert pair_rows[0]["reading"] == "no_same_action_target_drift"
    assert target_rows == []


def test_source_mining_keeps_eval_seed_mismatch_diagnostic_only(tmp_path):
    baseline = tmp_path / "baseline"
    candidate = tmp_path / "candidate"
    _make_run(baseline, eval_seed=1804, total_return=-10.0, final_target="host_a", topk_target="host_b")
    _make_run(candidate, eval_seed=1805, total_return=0.0, final_target="host_b")

    _, pair_rows, _ = summarize_pairs(
        [("base", baseline)],
        [("cand", candidate)],
        min_return_delta=0.0,
        require_eval_seed_match=True,
    )

    assert pair_rows[0]["usable_target_source_candidate"] == 0
    assert pair_rows[0]["reading"] == "eval_seed_mismatch_diagnostic_only"
