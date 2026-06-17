import json

from scripts.analyze_target_candidate_ranking import (
    build_target_candidate_rows,
    summarize_candidate_policies,
    summarize_candidate_rows,
)


def _write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def _action(index, action_type, target, score):
    return {
        "index": index,
        "label": f"{action_type} {target}",
        "action_type": action_type,
        "target_entity": target,
        "score": score,
    }


def test_candidate_rows_include_logged_and_missing_oracle_targets(tmp_path):
    baseline = tmp_path / "baseline"
    baseline.mkdir()
    _write_jsonl(
        baseline / "action_selection.jsonl",
        [
            {
                "episode": 0,
                "step": 0,
                "agent": "blue_agent_3",
                "adjusted_top_actions": [
                    _action(1, "Analyse", "operational_zone_b_subnet_server_host_1", 0.30),
                    _action(2, "Analyse", "operational_zone_b_subnet_user_host_1", 0.20),
                ],
            },
            {
                "episode": 0,
                "step": 1,
                "agent": "blue_agent_0",
                "adjusted_top_actions": [
                    _action(10, "DeployDecoy", "restricted_zone_a_subnet_user_host_4", 0.10),
                    _action(11, "DeployDecoy", "restricted_zone_a_subnet_user_host_6", 0.08),
                ],
            },
        ],
    )
    target_rows = [
        {
            "row_id": "0",
            "episode": "0",
            "step": "0",
            "agent": "blue_agent_3",
            "baseline_intent": "Investigate",
            "candidate_intent": "Investigate",
            "intent_transition": "Investigate->Investigate",
            "baseline_action_type": "Analyse",
            "candidate_action_type": "Analyse",
            "candidate_action_label": "Analyse operational_zone_b_subnet_user_host_1",
            "baseline_target": "operational_zone_b_subnet_server_host_1",
            "candidate_target": "operational_zone_b_subnet_user_host_1",
            "single_intervention_label": "neutral",
            "single_intervention_return_delta": "0.0",
            "observed_batch_replay_return_delta": "15.0",
        },
        {
            "row_id": "1",
            "episode": "0",
            "step": "1",
            "agent": "blue_agent_0",
            "baseline_intent": "Deceive",
            "candidate_intent": "Deceive",
            "intent_transition": "Deceive->Deceive",
            "baseline_action_type": "DeployDecoy",
            "candidate_action_type": "DeployDecoy",
            "candidate_action_label": "DeployDecoy restricted_zone_a_subnet_user_host_2",
            "baseline_target": "restricted_zone_a_subnet_user_host_4",
            "candidate_target": "restricted_zone_a_subnet_user_host_2",
            "single_intervention_label": "helpful",
            "single_intervention_return_delta": "15.0",
            "observed_batch_replay_return_delta": "15.0",
        },
    ]

    rows = build_target_candidate_rows(baseline, target_rows, label="rank")

    assert len(rows) == 5
    logged_oracle = next(row for row in rows if row["slot_id"] == "0" and row["candidate_is_oracle_target"] == 1)
    assert logged_oracle["candidate_source"] == "logged_topk"
    assert logged_oracle["candidate_rank"] == 2
    assert logged_oracle["target_role_transition"] == "server_host->user_host"

    missing_oracle = next(row for row in rows if row["slot_id"] == "1" and row["candidate_is_oracle_target"] == 1)
    assert missing_oracle["candidate_source"] == "oracle_missing_from_logged_topk"
    assert missing_oracle["candidate_rank_bucket"] == "rank_missing"
    assert missing_oracle["candidate_single_intervention_label"] == "helpful"

    summary = summarize_candidate_rows(rows, label="rank")[0]
    assert summary["slots"] == 2
    assert summary["oracle_in_logged_topk_slots"] == 1
    assert summary["oracle_missing_added_slots"] == 1


def test_candidate_policy_summary_counts_oracle_hits_and_mixed_outcomes(tmp_path):
    baseline = tmp_path / "baseline"
    baseline.mkdir()
    _write_jsonl(
        baseline / "action_selection.jsonl",
        [
            {
                "episode": 0,
                "step": 0,
                "agent": "blue_agent_0",
                "adjusted_top_actions": [
                    _action(10, "DeployDecoy", "restricted_zone_a_subnet_user_host_7", 0.20),
                    _action(11, "DeployDecoy", "restricted_zone_a_subnet_user_host_2", 0.10),
                ],
            },
            {
                "episode": 0,
                "step": 1,
                "agent": "blue_agent_0",
                "adjusted_top_actions": [
                    _action(10, "DeployDecoy", "restricted_zone_a_subnet_user_host_4", 0.20),
                    _action(11, "DeployDecoy", "restricted_zone_a_subnet_user_host_2", 0.10),
                ],
            },
        ],
    )
    target_rows = [
        {
            "row_id": "0",
            "episode": "0",
            "step": "0",
            "agent": "blue_agent_0",
            "baseline_intent": "Deceive",
            "candidate_intent": "Deceive",
            "intent_transition": "Deceive->Deceive",
            "baseline_action_type": "DeployDecoy",
            "candidate_action_type": "DeployDecoy",
            "candidate_action_label": "DeployDecoy restricted_zone_a_subnet_user_host_2",
            "baseline_target": "restricted_zone_a_subnet_user_host_7",
            "candidate_target": "restricted_zone_a_subnet_user_host_2",
            "single_intervention_label": "harmful",
            "single_intervention_return_delta": "-25.0",
        },
        {
            "row_id": "1",
            "episode": "0",
            "step": "1",
            "agent": "blue_agent_0",
            "baseline_intent": "Deceive",
            "candidate_intent": "Deceive",
            "intent_transition": "Deceive->Deceive",
            "baseline_action_type": "DeployDecoy",
            "candidate_action_type": "DeployDecoy",
            "candidate_action_label": "DeployDecoy restricted_zone_a_subnet_user_host_2",
            "baseline_target": "restricted_zone_a_subnet_user_host_4",
            "candidate_target": "restricted_zone_a_subnet_user_host_2",
            "single_intervention_label": "helpful",
            "single_intervention_return_delta": "15.0",
        },
    ]

    rows = build_target_candidate_rows(baseline, target_rows, label="rank")
    policies = {row["policy"]: row for row in summarize_candidate_policies(rows, label="rank")}

    assert policies["keep_baseline"]["oracle_hit_rows"] == 0
    assert policies["top_logged_alternative"]["oracle_hit_rows"] == 2
    assert policies["top_logged_alternative"]["oracle_helpful_hits"] == 1
    assert policies["top_logged_alternative"]["oracle_harmful_hits"] == 1
    assert policies["top_logged_alternative"]["reading"] == "recovers_oracle_but_hits_mixed_outcomes"
    assert policies["oracle_target_upper_bound"]["oracle_hit_rate"] == 1.0


def test_candidate_rows_include_previous_step_target_history(tmp_path):
    baseline = tmp_path / "baseline"
    baseline.mkdir()
    _write_jsonl(
        baseline / "action_selection.jsonl",
        [
            {
                "episode": 0,
                "step": 0,
                "agent": "blue_agent_0",
                "final_action": _action(11, "DeployDecoy", "restricted_zone_a_subnet_user_host_2", 0.10),
                "adjusted_top_actions": [
                    _action(11, "DeployDecoy", "restricted_zone_a_subnet_user_host_2", 0.10),
                ],
            },
            {
                "episode": 0,
                "step": 1,
                "agent": "blue_agent_0",
                "final_action": _action(10, "DeployDecoy", "restricted_zone_a_subnet_user_host_4", 0.20),
                "adjusted_top_actions": [
                    _action(10, "DeployDecoy", "restricted_zone_a_subnet_user_host_4", 0.20),
                    _action(11, "DeployDecoy", "restricted_zone_a_subnet_user_host_2", 0.10),
                ],
            },
        ],
    )
    target_rows = [
        {
            "row_id": "1",
            "episode": "0",
            "step": "1",
            "agent": "blue_agent_0",
            "baseline_intent": "Deceive",
            "candidate_intent": "Deceive",
            "intent_transition": "Deceive->Deceive",
            "baseline_action_type": "DeployDecoy",
            "candidate_action_type": "DeployDecoy",
            "candidate_action_label": "DeployDecoy restricted_zone_a_subnet_user_host_2",
            "baseline_target": "restricted_zone_a_subnet_user_host_4",
            "candidate_target": "restricted_zone_a_subnet_user_host_2",
            "single_intervention_label": "helpful",
            "single_intervention_return_delta": "15.0",
        },
    ]

    rows = build_target_candidate_rows(baseline, target_rows, label="rank")
    candidate = next(row for row in rows if row["candidate_target"] == "restricted_zone_a_subnet_user_host_2")

    assert candidate["candidate_agent_action_target_recent_bucket"] == "hist_1"
    assert candidate["baseline_agent_action_target_recent_bucket"] == "hist_0"
    assert candidate["candidate_vs_baseline_agent_action_history"] == "candidate_more_seen"
