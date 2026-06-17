from scripts.analyze_policy_action_candidate_context import (
    build_context_rows,
    mine_state_conditioned_profiles,
    summarize_context_rows,
)


def _outcome(
    run_label="holdout_a",
    *,
    row_id=0,
    step=0,
    agent="blue_agent_2",
    candidate="DeployDecoy restricted_zone_b_subnet_user_host_0",
    label="helpful",
    delta="5.0",
):
    return {
        "run_label": run_label,
        "row_id": str(row_id),
        "episode": "0",
        "step": str(step),
        "agent": agent,
        "baseline_intent": "Monitor",
        "candidate_intent": "Deceive",
        "baseline_action_type": "Monitor",
        "candidate_action_type": "DeployDecoy",
        "baseline_action_label": "Monitor",
        "candidate_action_label": candidate,
        "baseline_target": "",
        "candidate_target": candidate.replace("DeployDecoy ", ""),
        "candidate_rank": "2",
        "candidate_action_index": "72",
        "candidate_rank_bucket": "rank_2_3",
        "score_delta_bucket": "",
        "single_intervention_label": label,
        "single_intervention_return_delta": delta,
        "causal_evidence_quality": "clean",
        "intervention_invalid_action_rate": "0.0",
        "intervention_preference_block_violation_rate": "0.0",
        "intervention_traffic_control_action_rate": "0.0",
        "transition": f"Monitor->{candidate}",
    }


def _log(step=0, agent="blue_agent_2", *, score=0.31, policy_blocked=0.22):
    return {
        "episode": 0,
        "step": step,
        "agent": agent,
        "selected_action": {
            "index": 16,
            "label": "Monitor",
            "action_type": "Monitor",
            "target_entity": None,
        },
        "selected_intent": "Monitor",
        "intent_argmax": "Stabilize",
        "intent_top1": "Stabilize",
        "intent_top2": "Monitor",
        "intent_top1_prob": 0.20,
        "intent_top2_prob": 0.18,
        "intent_top1_margin": 0.06,
        "intent_prob_entropy": 1.78,
        "intent_tiebreak_applied": True,
        "intent_tiebreak_reason": "action_responsibility",
        "intent_candidate_intents": ["Monitor", "Deceive", "Stabilize"],
        "relation_context_snapshot": {
            "host_count": 16,
            "host_alert_sum": 2,
            "subnet_count": 3,
            "subnet_policy_blocked_mean_max": policy_blocked,
            "mission_priority_max": 0.65,
            "responsible_subnet_count": 1,
            "responsible_subnet_priority_max": 0.65,
            "traffic_relation_count": 27,
            "traffic_currently_blocked_count": 0,
        },
        "entity_state_snapshot": {
            "agent_id": agent,
            "mission_phase": 1,
            "preference_mission_phase": 1,
            "original_mission_phase": "",
            "responsible_subnets": ["restricted_zone_b_subnet"],
            "responsible_subnet_count": 1,
            "message_sum": 2,
            "message_active_count": 2,
            "responsible_subnet_priority_max": 0.65,
            "responsible_high_priority_subnet_count": 0,
            "responsible_host_alert_sum": 1,
            "zone_priority_by_subnet": {"restricted_zone_b_subnet": 0.65},
        },
        "penalized_actions": [{"action_type": "BlockTrafficZone"}],
        "adjusted_top_actions": [{"label": "Monitor", "action_type": "Monitor", "target_entity": None, "score": -0.02}],
        "candidate_top_actions": [
            {
                "index": 70,
                "label": "DeployDecoy restricted_zone_b_subnet_server_host_0",
                "action_type": "DeployDecoy",
                "target_entity": "restricted_zone_b_subnet_server_host_0",
                "score": 0.40,
            },
            {
                "index": 72,
                "label": "DeployDecoy restricted_zone_b_subnet_user_host_0",
                "action_type": "DeployDecoy",
                "target_entity": "restricted_zone_b_subnet_user_host_0",
                "score": score,
            },
        ],
    }


def test_policy_action_candidate_context_joins_log_scores_and_buckets():
    rows = build_context_rows(
        [_outcome()],
        {"holdout_a": {(0, 0, "blue_agent_2"): _log()}},
    )

    assert len(rows) == 1
    assert rows[0]["log_row_found"] == 1
    assert rows[0]["candidate_in_policy_slate"] == 1
    assert rows[0]["candidate_logged_rank"] == 2
    assert rows[0]["candidate_score_bucket"] == "score_ge_0_30"
    assert rows[0]["candidate_gap_to_top_bucket"] == "score_minus_0_10_to_0_05"
    assert rows[0]["intent_margin_bucket"] == "margin_0_05_to_0_12"
    assert rows[0]["intent_tiebreak_reason"] == "action_responsibility"
    assert rows[0]["penalized_traffic_action_count"] == 1
    assert rows[0]["relation_context_active"] == 1
    assert rows[0]["context_host_alert_bucket"] == "host_alert_2_3"
    assert rows[0]["context_policy_blocked_bucket"] == "policy_blocked_lt_0_25"
    assert rows[0]["context_responsible_priority_bucket"] == "responsible_priority_0_50_to_0_90"
    assert rows[0]["context_traffic_blocked_bucket"] == "traffic_blocked_0"
    assert rows[0]["entity_state_active"] == 1
    assert rows[0]["entity_mission_phase_bucket"] == "entity_mission_phase_1"
    assert rows[0]["entity_message_bucket"] == "entity_message_2_3"
    assert rows[0]["entity_responsible_priority_bucket"] == "entity_responsible_priority_0_50_to_0_90"
    assert rows[0]["candidate_target_responsible_bucket"] == "candidate_responsible_1"
    assert rows[0]["candidate_target_priority_bucket"] == "candidate_target_priority_0_50_to_0_90"


def test_policy_action_candidate_context_marks_missing_entity_snapshot_as_missing():
    log = _log()
    log.pop("entity_state_snapshot")
    rows = build_context_rows(
        [_outcome()],
        {"holdout_a": {(0, 0, "blue_agent_2"): log}},
    )

    assert rows[0]["entity_state_active"] == 0
    assert rows[0]["candidate_target_responsible_bucket"] == "candidate_responsible_missing"
    assert rows[0]["candidate_target_priority_bucket"] == "candidate_target_priority_missing"


def test_policy_action_candidate_context_summary_marks_single_holdout_positive():
    rows = build_context_rows(
        [_outcome(), _outcome(row_id=1, step=1, label="neutral", delta="0.0")],
        {
            "holdout_a": {
                (0, 0, "blue_agent_2"): _log(step=0),
                (0, 1, "blue_agent_2"): _log(step=1),
            }
        },
    )
    summary = summarize_context_rows(rows, label="context")

    transition = next(row for row in summary if row["group"] == "transition")

    assert transition["helpful_rows"] == 1
    assert transition["harmful_rows"] == 0
    assert transition["run_label_count"] == 1
    assert transition["reading"] == "single_holdout_clean_positive_profile"


def test_policy_action_candidate_context_summary_marks_cross_holdout_and_mixed_profiles():
    rows = build_context_rows(
        [
            _outcome("holdout_a", row_id=0, label="helpful", delta="5.0"),
            _outcome("holdout_b", row_id=0, label="neutral", delta="0.0"),
            _outcome(
                "holdout_b",
                row_id=1,
                step=1,
                candidate="DeployDecoy restricted_zone_b_subnet_user_host_1",
                label="harmful",
                delta="-10.0",
            ),
        ],
        {
            "holdout_a": {(0, 0, "blue_agent_2"): _log()},
            "holdout_b": {
                (0, 0, "blue_agent_2"): _log(),
                (0, 1, "blue_agent_2"): _log(step=1),
            },
        },
    )
    summary = summarize_context_rows(rows, label="context")

    action_type = next(
        row
        for row in summary
        if row["group"] == "action_type_transition" and row["group_value"] == "Monitor->DeployDecoy"
    )
    exact_transition = next(
        row
        for row in summary
        if row["group"] == "transition"
        and row["group_value"] == "Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0"
    )

    assert exact_transition["reading"] == "cross_holdout_clean_positive_profile"
    assert action_type["reading"] == "mixed_helpful_harmful_profile"


def test_policy_action_candidate_context_profile_search_finds_state_conditioned_candidate():
    rows = build_context_rows(
        [
            _outcome("holdout_a", row_id=0, label="helpful", delta="5.0"),
            _outcome(
                "holdout_b",
                row_id=0,
                step=1,
                candidate="DeployDecoy restricted_zone_b_subnet_user_host_1",
                label="neutral",
                delta="0.0",
            ),
            _outcome("holdout_c", row_id=0, step=2, label="harmful", delta="-10.0"),
        ],
        {
            "holdout_a": {(0, 0, "blue_agent_2"): _log()},
            "holdout_b": {(0, 1, "blue_agent_2"): _log(step=1)},
            "holdout_c": {(0, 2, "blue_agent_2"): _log(step=2, policy_blocked=0.65)},
        },
    )

    profiles = mine_state_conditioned_profiles(
        rows,
        label="context",
        fields=("action_type_transition", "context_policy_blocked_bucket"),
        max_fields=2,
        min_rows=2,
        min_helpful=1,
        min_run_labels=2,
    )

    candidate = next(
        row for row in profiles if row["gate_verdict"] == "state_conditioned_clean_candidate"
    )
    assert candidate["state_conditioned_gate_candidate"] == 1
    assert candidate["group_value"] == "Monitor->DeployDecoy|policy_blocked_lt_0_25"
    assert candidate["helpful_rows"] == 1
    assert candidate["harmful_rows"] == 0
    assert candidate["unique_transition_count"] == 2


def test_policy_action_candidate_context_profile_search_accepts_entity_context():
    rows = build_context_rows(
        [
            _outcome("holdout_a", row_id=0, label="helpful", delta="5.0"),
            _outcome(
                "holdout_b",
                row_id=0,
                step=1,
                candidate="DeployDecoy restricted_zone_b_subnet_user_host_1",
                label="neutral",
                delta="0.0",
            ),
        ],
        {
            "holdout_a": {(0, 0, "blue_agent_2"): _log()},
            "holdout_b": {(0, 1, "blue_agent_2"): _log(step=1)},
        },
    )

    profiles = mine_state_conditioned_profiles(
        rows,
        label="context",
        fields=("action_type_transition", "candidate_target_responsible_bucket"),
        max_fields=2,
        min_rows=2,
        min_helpful=1,
        min_run_labels=2,
    )

    candidate = next(
        row for row in profiles if row["gate_verdict"] == "state_conditioned_clean_candidate"
    )
    assert candidate["state_conditioned_gate_candidate"] == 1
    assert candidate["contains_entity_context_field"] == 1
    assert candidate["contains_state_context_field"] == 1


def test_policy_action_candidate_context_profile_search_requires_helpful_holdout_support():
    rows = build_context_rows(
        [
            _outcome("holdout_a", row_id=0, label="helpful", delta="5.0"),
            _outcome(
                "holdout_b",
                row_id=0,
                step=1,
                candidate="DeployDecoy restricted_zone_b_subnet_user_host_1",
                label="neutral",
                delta="0.0",
            ),
        ],
        {
            "holdout_a": {(0, 0, "blue_agent_2"): _log()},
            "holdout_b": {(0, 1, "blue_agent_2"): _log(step=1)},
        },
    )

    profiles = mine_state_conditioned_profiles(
        rows,
        label="context",
        fields=("action_type_transition", "context_policy_blocked_bucket"),
        max_fields=2,
        min_rows=2,
        min_helpful=1,
        min_run_labels=2,
        min_helpful_run_labels=2,
    )

    rejected = next(
        row for row in profiles if row["gate_verdict"] == "insufficient_helpful_run_labels_candidate"
    )
    assert rejected["state_conditioned_gate_candidate"] == 0
    assert rejected["helpful_run_label_count"] == 1
    assert rejected["helpful_run_labels"] == "holdout_a"

    rows = build_context_rows(
        [
            _outcome("holdout_a", row_id=0, label="helpful", delta="5.0"),
            _outcome(
                "holdout_b",
                row_id=0,
                step=1,
                candidate="DeployDecoy restricted_zone_b_subnet_user_host_1",
                label="helpful",
                delta="2.5",
            ),
        ],
        {
            "holdout_a": {(0, 0, "blue_agent_2"): _log()},
            "holdout_b": {(0, 1, "blue_agent_2"): _log(step=1)},
        },
    )

    profiles = mine_state_conditioned_profiles(
        rows,
        label="context",
        fields=("action_type_transition", "context_policy_blocked_bucket"),
        max_fields=2,
        min_rows=2,
        min_helpful=1,
        min_run_labels=2,
        min_helpful_run_labels=2,
    )

    candidate = next(
        row for row in profiles if row["gate_verdict"] == "state_conditioned_clean_candidate"
    )
    assert candidate["state_conditioned_gate_candidate"] == 1
    assert candidate["helpful_run_label_count"] == 2
    assert candidate["helpful_run_labels"] == "holdout_a;holdout_b"
