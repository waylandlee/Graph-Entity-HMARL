from scripts.analyze_target_ranker_training_targets import (
    build_ranker_rows,
    evaluate_ranker_policies,
    summarize_dataset,
    summarize_slot_targets,
)


def _candidate(
    slot_id,
    episode,
    step,
    *,
    agent="blue_agent_0",
    target="restricted_zone_a_subnet_user_host_2",
    baseline_target="restricted_zone_a_subnet_user_host_4",
    source="logged_topk",
    rank="2",
    oracle=1,
    baseline=0,
    single_label="helpful",
    single_delta="5.0",
    batch_delta="15.0",
    score_bucket="score_minus_0_10_to_0_05",
):
    baseline_role = "server_host" if "server_host" in baseline_target else "user_host"
    candidate_role = "server_host" if "server_host" in target else "user_host"
    baseline_subnet = baseline_target.rsplit("_", 2)[0] if "_host_" in baseline_target else "restricted_zone_a_subnet"
    candidate_subnet = target.rsplit("_", 2)[0] if "_host_" in target else "restricted_zone_a_subnet"
    return {
        "slot_id": str(slot_id),
        "episode": str(episode),
        "step": str(step),
        "step_bucket": "early_0_2" if int(step) <= 2 else "late_7_plus",
        "agent": agent,
        "baseline_intent": "Deceive",
        "candidate_intent": "Deceive",
        "intent_transition": "Deceive->Deceive",
        "baseline_action_type": "DeployDecoy",
        "oracle_action_type": "DeployDecoy",
        "candidate_action_type": "DeployDecoy",
        "candidate_action_label": f"DeployDecoy {target}",
        "baseline_target": baseline_target,
        "oracle_target": target,
        "candidate_target": target,
        "candidate_source": source,
        "candidate_rank": rank,
        "candidate_rank_bucket": "rank_2_3" if rank else "rank_missing",
        "candidate_score": "0.05" if rank else "",
        "baseline_selected_score": "0.10",
        "candidate_minus_baseline_score": "-0.05" if rank else "",
        "score_delta_bucket": score_bucket if rank else "score_missing",
        "baseline_target_role": baseline_role,
        "candidate_target_role": candidate_role,
        "target_role_transition": f"{baseline_role}->{candidate_role}",
        "baseline_target_subnet": baseline_subnet,
        "candidate_target_subnet": candidate_subnet,
        "target_subnet_transition": f"{baseline_subnet}->{candidate_subnet}",
        "same_target_subnet": "1" if baseline_subnet == candidate_subnet else "0",
        "same_target_role": "1" if baseline_role == candidate_role else "0",
        "candidate_is_baseline_selected": baseline,
        "candidate_is_oracle_target": oracle,
        "oracle_single_intervention_label": single_label,
        "oracle_single_intervention_return_delta": single_delta,
        "candidate_single_intervention_label": single_label if oracle else "unknown",
        "candidate_single_intervention_return_delta": single_delta if oracle else "",
        "observed_batch_replay_return_delta": batch_delta,
    }


def test_ranker_rows_mark_logged_and_missing_training_targets():
    rows = [
        _candidate(0, 0, 0, single_label="helpful"),
        _candidate(1, 0, 1, source="oracle_missing_from_logged_topk", rank="", single_label="helpful"),
        _candidate(2, 0, 2, single_label="harmful", single_delta="-25.0"),
        _candidate(3, 0, 3, single_label="harmful", single_delta="-25.0"),
    ]

    ranker_rows = build_ranker_rows(rows, label="ranker")
    by_slot = {row["slot_id"]: row for row in ranker_rows}

    assert by_slot["0"]["ranker_candidate_scope"] == "logged_alternative"
    assert by_slot["0"]["single_helpful_target"] == 1
    assert by_slot["0"]["batch_positive_safe_target"] == 1
    assert by_slot["1"]["ranker_candidate_scope"] == "missing_oracle_upper_bound"
    assert by_slot["1"]["single_helpful_target"] == 0
    assert by_slot["2"]["single_harmful_target"] == 1
    assert by_slot["2"]["batch_positive_harmful_conflict"] == 1

    slots = summarize_slot_targets(ranker_rows, label="ranker")
    dataset = summarize_dataset(slots, label="ranker")[0]
    assert dataset["single_helpful_logged_targets"] == 1
    assert dataset["single_helpful_missing_oracle"] == 1
    assert dataset["single_harmful_logged_targets"] == 2
    assert dataset["reading"] == "logged_single_helpful_signal_too_sparse_for_safe_ranker"


def test_split_signature_ranker_recovers_positive_without_harmful():
    rows = [
        _candidate(0, 0, 0, single_label="helpful"),
        _candidate(1, 1, 0, single_label="helpful"),
        _candidate(
            2,
            1,
            0,
            target="restricted_zone_a_subnet_server_host_3",
            baseline_target="restricted_zone_a_subnet_server_host_1",
            single_label="harmful",
            single_delta="-50.0",
            score_bucket="score_minus_0_20_to_0_10",
        ),
    ]

    ranker_rows = build_ranker_rows(rows, label="ranker")
    _, policies = evaluate_ranker_policies(ranker_rows, label="ranker", split_field="episode")
    temporal = next(
        row
        for row in policies
        if row["target_mode"] == "single_helpful_only"
        and row["policy"] == "split_signature_ranker"
        and row["signature"] == "temporal_role_rank"
    )

    assert temporal["positive_target_slots"] == 2
    assert temporal["positive_target_hits"] == 2
    assert temporal["unsafe_selected_rows"] == 0
    assert temporal["reading"] == "split_signal_promising"


def test_signature_conflict_suppresses_unsafe_and_misses_positive():
    rows = [
        _candidate(0, 0, 0, single_label="helpful"),
        _candidate(1, 0, 1, single_label="harmful", single_delta="-25.0"),
        _candidate(2, 1, 0, single_label="helpful"),
        _candidate(3, 1, 1, single_label="harmful", single_delta="-25.0"),
    ]

    ranker_rows = build_ranker_rows(rows, label="ranker")
    _, policies = evaluate_ranker_policies(ranker_rows, label="ranker", split_field="episode")
    role_rank = next(
        row
        for row in policies
        if row["target_mode"] == "single_helpful_only"
        and row["policy"] == "split_signature_ranker"
        and row["signature"] == "role_rank"
    )

    assert role_rank["positive_target_slots"] == 2
    assert role_rank["positive_target_hits"] == 0
    assert role_rank["unsafe_selected_rows"] == 0
    assert role_rank["reading"] == "no_go_misses_positive_targets"
