from scripts.analyze_policy_candidate_outcomes import (
    _clean_positive_profile_rows,
    _replacement_compatible_row,
    build_outcome_rows,
    summarize_outcomes,
)


def _replacement(row_id=0, *, candidate="DeployDecoy host_b", rank="3", transition="server_host->user_host"):
    return {
        "episode": "0",
        "step": str(row_id),
        "agent": "blue_agent_4",
        "baseline_intent": "Deceive",
        "candidate_intent": "Deceive",
        "baseline_action_type": "DeployDecoy",
        "candidate_action_type": "DeployDecoy",
        "baseline_action_label": "DeployDecoy host_a",
        "candidate_action_label": candidate,
        "baseline_target": "host_a",
        "candidate_target": candidate.replace("DeployDecoy ", ""),
        "candidate_rank": rank,
        "candidate_rank_bucket": "rank_2_3",
        "score_delta_bucket": "score_minus_0_10_to_0_05",
        "candidate_minus_baseline_adjusted_score": "-0.07",
        "target_role_transition": transition,
        "same_target_subnet": "1",
    }


def _single(row_id=0, *, label="helpful", delta="5.0"):
    return {
        "row_id": str(row_id),
        "episode": "0",
        "step": str(row_id),
        "agent": "blue_agent_4",
        "baseline_intent": "Deceive",
        "candidate_intent": "Deceive",
        "baseline_action_type": "DeployDecoy",
        "candidate_action_type": "DeployDecoy",
        "baseline_action_label": "DeployDecoy host_a",
        "candidate_action_label": "DeployDecoy host_b",
        "single_intervention_label": label,
        "single_intervention_return_delta": delta,
        "causal_evidence_quality": "clean",
        "target_action_valid": "True",
        "intervention_applied": "True",
        "fallback_after_target": "0",
        "intervention_invalid_action_rate": "0.0",
        "intervention_preference_block_violation_rate": "0.0",
        "intervention_traffic_control_action_rate": "0.0",
    }


def test_policy_candidate_outcomes_join_replacement_metadata():
    rows = build_outcome_rows([("run_a", [_replacement()], [_single()])])

    assert len(rows) == 1
    assert rows[0]["run_label"] == "run_a"
    assert rows[0]["candidate_rank"] == "3"
    assert rows[0]["single_intervention_label"] == "helpful"
    assert rows[0]["single_intervention_return_delta"] == 5.0
    assert rows[0]["transition"] == "DeployDecoy host_a->DeployDecoy host_b"


def test_policy_candidate_outcome_summary_marks_mixed_profiles():
    rows = build_outcome_rows(
        [
            (
                "run_a",
                [_replacement(0), _replacement(1, candidate="DeployDecoy host_c")],
                [_single(0, label="helpful", delta="5.0"), _single(1, label="harmful", delta="-10.0")],
            )
        ]
    )

    summary = summarize_outcomes(rows, label="outcomes")
    overall = next(row for row in summary if row["group"] == "overall")
    transition = next(
        row
        for row in summary
        if row["group"] == "transition" and row["group_value"] == "DeployDecoy host_a->DeployDecoy host_b"
    )

    assert overall["helpful_rows"] == 1
    assert overall["harmful_rows"] == 1
    assert overall["reading"] == "mixed_helpful_harmful_profile"
    assert transition["reading"] == "clean_positive_profile"


def test_policy_candidate_outcomes_exports_clean_positive_profile_rows():
    rows = build_outcome_rows(
        [
            (
                "run_a",
                [_replacement(0), _replacement(1), _replacement(2, candidate="DeployDecoy host_c")],
                [
                    _single(0, label="helpful", delta="5.0"),
                    _single(1, label="neutral", delta="0.0"),
                    _single(2, label="harmful", delta="-10.0"),
                ],
            )
        ]
    )

    profile_rows = _clean_positive_profile_rows(rows)
    exported = [_replacement_compatible_row(row) for row in profile_rows]

    assert len(exported) == 2
    assert {row["replacement_cost_label"] for row in exported} == {"helpful", "neutral"}
    assert exported[0]["candidate_action_label"] == "DeployDecoy host_b"
