from scripts.analyze_target_ranker_training_targets import build_ranker_rows
from scripts.build_target_ranker_replacements import build_ranker_replacements


def _candidate(
    slot_id,
    episode,
    step,
    *,
    target="restricted_zone_a_subnet_user_host_2",
    baseline_target="restricted_zone_a_subnet_user_host_4",
    rank="2",
    oracle=1,
    baseline=0,
    single_label="helpful",
    single_delta="5.0",
    batch_delta="15.0",
):
    baseline_role = "server_host" if "server_host" in baseline_target else "user_host"
    candidate_role = "server_host" if "server_host" in target else "user_host"
    return {
        "slot_id": str(slot_id),
        "episode": str(episode),
        "step": str(step),
        "step_bucket": "early_0_2" if int(step) <= 2 else "late_7_plus",
        "agent": "blue_agent_0",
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
        "candidate_source": "logged_topk",
        "candidate_rank": rank,
        "candidate_rank_bucket": "rank_2_3",
        "candidate_score": "0.05",
        "baseline_selected_score": "0.10",
        "candidate_minus_baseline_score": "-0.05",
        "score_delta_bucket": "score_minus_0_10_to_0_05",
        "baseline_target_role": baseline_role,
        "candidate_target_role": candidate_role,
        "target_role_transition": f"{baseline_role}->{candidate_role}",
        "baseline_target_subnet": "restricted_zone_a_subnet",
        "candidate_target_subnet": "restricted_zone_a_subnet",
        "target_subnet_transition": "restricted_zone_a_subnet->restricted_zone_a_subnet",
        "same_target_subnet": "1",
        "same_target_role": "1" if baseline_role == candidate_role else "0",
        "candidate_is_baseline_selected": baseline,
        "candidate_is_oracle_target": oracle,
        "oracle_single_intervention_label": single_label,
        "oracle_single_intervention_return_delta": single_delta,
        "candidate_single_intervention_label": single_label if oracle else "unknown",
        "candidate_single_intervention_return_delta": single_delta if oracle else "",
        "observed_batch_replay_return_delta": batch_delta,
    }


def test_split_ranker_exports_replayable_positive_replacements():
    rows = build_ranker_rows(
        [
            _candidate(0, 0, 0, target="restricted_zone_a_subnet_user_host_2"),
            _candidate(1, 1, 0, target="restricted_zone_a_subnet_user_host_3"),
        ],
        label="ranker",
    )

    replacements, decisions, splits, overall = build_ranker_replacements(
        rows,
        label="replay",
        target_mode="single_helpful_only",
        policy="split_signature_ranker",
        signature_name="temporal_role_rank",
    )

    assert len(decisions) == 2
    assert len(replacements) == 2
    assert overall[0]["positive_target_hits"] == 2
    assert overall[0]["unsafe_selected_rows"] == 0
    assert overall[0]["reading"] == "replay_candidate"
    assert {row["candidate_action_label"] for row in replacements} == {
        "DeployDecoy restricted_zone_a_subnet_user_host_2",
        "DeployDecoy restricted_zone_a_subnet_user_host_3",
    }
    assert all(row["baseline_action_label"] == "DeployDecoy restricted_zone_a_subnet_user_host_4" for row in replacements)
    assert {row["split_value"] for row in splits} == {"0", "1"}


def test_split_ranker_marks_unknown_selection_as_hold():
    rows = build_ranker_rows(
        [
            _candidate(0, 0, 0, target="restricted_zone_a_subnet_user_host_2"),
            _candidate(1, 1, 0, target="restricted_zone_a_subnet_user_host_3", oracle=0, rank="1"),
            _candidate(1, 1, 0, target="restricted_zone_a_subnet_user_host_5", rank="2"),
        ],
        label="ranker",
    )

    replacements, _, _, overall = build_ranker_replacements(
        rows,
        label="replay",
        target_mode="single_helpful_only",
        policy="split_signature_ranker",
        signature_name="temporal_role_rank",
    )

    assert len(replacements) == 2
    assert overall[0]["positive_target_hits"] == 1
    assert overall[0]["unknown_selected_rows"] == 1
    assert overall[0]["reading"] == "hold_selects_unverified_candidate"
