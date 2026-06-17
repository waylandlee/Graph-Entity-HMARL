from scripts.analyze_target_learned_ranker import (
    build_source_cv_decisions,
    build_transfer_decisions,
)


def _source_row(
    slot_id,
    episode,
    step,
    *,
    candidate_target="office_network_subnet_server_host_0",
    rank="2",
    rank_bucket="rank_2_3",
    score_bucket="score_minus_0_10_to_0_05",
    single_label="helpful",
):
    return {
        "slot_id": str(slot_id),
        "episode": str(episode),
        "step": str(step),
        "step_bucket": "early_0_2",
        "agent": "blue_agent_4",
        "baseline_intent": "Investigate",
        "candidate_intent": "Investigate",
        "baseline_action_type": "Analyse",
        "candidate_action_type": "Analyse",
        "baseline_target": "public_access_zone_subnet_user_host_0",
        "candidate_target": candidate_target,
        "candidate_source": "logged_topk",
        "candidate_rank": str(rank),
        "candidate_rank_bucket": rank_bucket,
        "candidate_score": "0.45",
        "baseline_selected_score": "0.50",
        "candidate_minus_baseline_score": "-0.05",
        "score_delta_bucket": score_bucket,
        "target_role_transition": "user_host->server_host",
        "same_target_subnet": "0",
        "candidate_vs_baseline_agent_action_history": "baseline_more_seen",
        "candidate_vs_baseline_global_action_history": "both_unseen",
        "candidate_is_baseline_selected": "0",
        "candidate_is_oracle_target": "1",
        "candidate_single_intervention_label": single_label,
        "observed_batch_replay_return_delta": "10.0",
        "ranker_candidate_scope": "logged_alternative",
    }


def _target_row(
    *,
    slot_key="run_a|0|0|blue_agent_4|38",
    run_label="run_a",
    candidate_target="office_network_subnet_server_host_0",
    candidate_index="16",
    rank="2",
    rank_bucket="rank_2_3",
    score_bucket="score_minus_0_10_to_0_05",
):
    return {
        "signature": "all",
        "run_label": run_label,
        "slot_key": slot_key,
        "episode": "0",
        "step": "0",
        "step_bucket": "early_0_2",
        "agent": "blue_agent_4",
        "baseline_action_index": "38",
        "baseline_action_type": "Analyse",
        "baseline_target": "public_access_zone_subnet_user_host_0",
        "candidate_index": candidate_index,
        "candidate_action_type": "Analyse",
        "candidate_target": candidate_target,
        "candidate_rank": str(rank),
        "candidate_score": "0.45",
        "baseline_selected_score": "0.50",
        "candidate_minus_baseline_score": "-0.05",
        "candidate_rank_bucket": rank_bucket,
        "score_delta_bucket": score_bucket,
        "target_role_transition": "user_host->server_host",
        "same_target_subnet": "0",
        "candidate_vs_baseline_agent_action_history": "baseline_more_seen",
        "candidate_vs_baseline_global_action_history": "both_unseen",
    }


def test_learned_ranker_selects_transfer_candidate_and_exports_replacement():
    source_rows = [
        _source_row(0, 0, 0, candidate_target="office_network_subnet_server_host_0"),
        _source_row(1, 0, 1, candidate_target="office_network_subnet_server_host_1"),
        _source_row(
            2,
            0,
            2,
            candidate_target="office_network_subnet_user_host_9",
            rank="5",
            rank_bucket="rank_4_5",
            score_bucket="score_below_minus_0_20",
            single_label="harmful",
        ),
    ]

    decisions, summary, replacements = build_transfer_decisions(
        source_rows,
        [_target_row()],
        label="learned",
        preset="policy",
        target_mode="single_helpful_only",
        epochs=80,
        learning_rate=0.05,
        l2=0.001,
        class_weight_cap=20.0,
        min_positive_prob=0.10,
        max_unsafe_prob=0.70,
        min_utility=-0.10,
        unsafe_penalty=1.0,
    )

    assert len(decisions) == 1
    assert decisions[0]["selected"] == 1
    assert decisions[0]["selection_reason"] == "learned_ranker_match"
    assert summary[0]["selected_rows"] == 1
    assert summary[0]["reading"] == "unlabeled_transfer_projection"
    assert len(replacements) == 1
    assert replacements[0]["candidate_action_label"] == "Analyse office_network_subnet_server_host_0"
    assert replacements[0]["ranker_policy"] == "offline_logistic_target_ranker"


def test_learned_ranker_dedupes_transfer_candidates_before_selection():
    source_rows = [
        _source_row(0, 0, 0, candidate_target="office_network_subnet_server_host_0"),
        _source_row(1, 0, 1, candidate_target="office_network_subnet_server_host_1"),
    ]
    rows = [
        _target_row(candidate_target="office_network_subnet_server_host_0"),
        _target_row(candidate_target="office_network_subnet_server_host_0"),
    ]

    decisions, _, replacements = build_transfer_decisions(
        source_rows,
        rows,
        label="learned",
        preset="policy",
        target_mode="single_helpful_only",
        epochs=40,
        learning_rate=0.05,
        l2=0.001,
        class_weight_cap=20.0,
        min_positive_prob=0.05,
        max_unsafe_prob=0.80,
        min_utility=-0.50,
        unsafe_penalty=1.0,
    )

    assert len(decisions) == 1
    assert len(replacements) == 1


def test_learned_ranker_source_cv_flags_harmful_selection():
    rows = [
        _source_row(0, 0, 0, candidate_target="office_network_subnet_server_host_0"),
        _source_row(
            1,
            1,
            0,
            candidate_target="office_network_subnet_server_host_0",
            single_label="harmful",
        ),
    ]

    decisions, summary = build_source_cv_decisions(
        rows,
        label="learned",
        preset="policy",
        target_mode="single_helpful_only",
        split_field="episode",
        epochs=80,
        learning_rate=0.05,
        l2=0.001,
        class_weight_cap=20.0,
        min_positive_prob=0.05,
        max_unsafe_prob=1.0,
        min_utility=-1.0,
        unsafe_penalty=1.0,
    )

    assert len(decisions) == 2
    assert any(row["selected_unsafe"] == 1 for row in decisions)
    assert any(row["reading"] == "no_go_selects_known_harmful" for row in summary)
