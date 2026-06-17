from scripts.analyze_target_outcome_features import (
    build_target_outcome_rows,
    score_delta_bucket,
    summarize_feature_groups,
    summarize_policy_candidates,
    target_metadata,
)


def test_target_metadata_parses_host_role_and_subnet():
    meta = target_metadata("restricted_zone_a_subnet_user_host_4")

    assert meta["kind"] == "host"
    assert meta["role"] == "user_host"
    assert meta["subnet"] == "restricted_zone_a_subnet"
    assert meta["index"] == "4"


def test_score_delta_bucket_marks_missing_and_near_candidates():
    assert score_delta_bucket("") == "score_missing"
    assert score_delta_bucket("-0.08") == "score_minus_0_10_to_0_05"
    assert score_delta_bucket("-0.25") == "score_below_minus_0_20"


def test_target_outcome_rows_join_rank_single_and_batch_features():
    rank_rows = [
        {
            "label": "oracle",
            "episode": "0",
            "step": "4",
            "agent": "blue_agent_3",
            "baseline_intent": "Investigate",
            "candidate_intent": "Investigate",
            "baseline_action_type": "Analyse",
            "candidate_action_type": "Analyse",
            "baseline_action_label": "Analyse operational_zone_b_subnet_server_host_1",
            "candidate_action_label": "Analyse operational_zone_b_subnet_user_host_1",
            "baseline_target": "operational_zone_b_subnet_server_host_1",
            "candidate_target": "operational_zone_b_subnet_user_host_1",
            "candidate_target_in_baseline_adjusted_topk": "1",
            "candidate_target_baseline_adjusted_rank": "2",
            "candidate_minus_baseline_adjusted_score": "-0.08",
            "episode_return_delta": "15.0",
            "replacement_cost_label": "helpful",
        },
        {
            "label": "oracle",
            "episode": "0",
            "step": "8",
            "agent": "blue_agent_0",
            "baseline_intent": "Deceive",
            "candidate_intent": "Deceive",
            "baseline_action_type": "DeployDecoy",
            "candidate_action_type": "DeployDecoy",
            "baseline_action_label": "DeployDecoy restricted_zone_a_subnet_user_host_7",
            "candidate_action_label": "DeployDecoy restricted_zone_a_subnet_user_host_2",
            "baseline_target": "restricted_zone_a_subnet_user_host_7",
            "candidate_target": "restricted_zone_a_subnet_user_host_2",
            "candidate_target_in_baseline_adjusted_topk": "0",
            "candidate_target_baseline_adjusted_rank": "",
            "candidate_minus_baseline_adjusted_score": "",
            "episode_return_delta": "15.0",
            "replacement_cost_label": "helpful",
        },
    ]
    single_rows = [
        {
            "row_id": "0",
            "episode": "0",
            "step": "4",
            "agent": "blue_agent_3",
            "candidate_action_label": "Analyse operational_zone_b_subnet_user_host_1",
            "single_intervention_return_delta": "0.0",
            "single_intervention_label": "neutral",
            "causal_evidence_quality": "clean",
        },
        {
            "row_id": "1",
            "episode": "0",
            "step": "8",
            "agent": "blue_agent_0",
            "candidate_action_label": "DeployDecoy restricted_zone_a_subnet_user_host_2",
            "single_intervention_return_delta": "-25.0",
            "single_intervention_label": "harmful",
            "causal_evidence_quality": "clean",
        },
    ]
    batch_rows = [
        {
            "episode": "0",
            "step": "4",
            "agent": "blue_agent_3",
            "candidate_action_label": "Analyse operational_zone_b_subnet_user_host_1",
            "filtered_replay_return_delta": "15.0",
            "intervention_applied": "True",
            "suppressed_by_safety": "False",
        },
        {
            "episode": "0",
            "step": "8",
            "agent": "blue_agent_0",
            "candidate_action_label": "DeployDecoy restricted_zone_a_subnet_user_host_2",
            "filtered_replay_return_delta": "15.0",
            "intervention_applied": "True",
            "suppressed_by_safety": "False",
        },
    ]

    rows = build_target_outcome_rows(rank_rows, single_rows, batch_rows)

    assert len(rows) == 2
    assert rows[0]["target_role_transition"] == "server_host->user_host"
    assert rows[0]["same_target_subnet"] == "1"
    assert rows[0]["candidate_target_rank_bucket"] == "rank_2_3"
    assert rows[1]["score_delta_bucket"] == "score_missing"
    assert rows[1]["single_intervention_label"] == "harmful"

    group_summary = summarize_feature_groups(rows, label="oracle")
    role_summary = {
        row["group_value"]: row
        for row in group_summary
        if row["group_by"] == "target_role_transition"
    }
    assert role_summary["user_host->user_host"]["harmful_rows"] == 1

    policy_summary = summarize_policy_candidates(rows, label="oracle")
    policies = {row["group_value"]: row for row in policy_summary}
    assert policies["candidate_in_logged_topk"]["rows"] == 1
    assert policies["candidate_not_in_logged_topk"]["harmful_rows"] == 1
