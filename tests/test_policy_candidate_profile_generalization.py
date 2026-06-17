from scripts.analyze_policy_candidate_profile_generalization import (
    build_profile_generalization,
    clean_positive_profiles,
    profile_key,
)


def _row(
    *,
    run_label="holdout",
    label="helpful",
    transition="DeployDecoy host_a->DeployDecoy host_b",
    role="server_host->user_host",
    rank="rank_6_plus",
    score="score_below_minus_0_25",
):
    base, cand = transition.split("->")
    delta = "40.0" if label == "helpful" else "-20.0" if label == "harmful" else "0.0"
    return {
        "run_label": run_label,
        "episode": "0",
        "step": "2",
        "agent": "blue_agent_4",
        "baseline_action_type": "DeployDecoy",
        "candidate_action_type": "DeployDecoy",
        "baseline_action_label": base,
        "candidate_action_label": cand,
        "target_role_transition": role,
        "candidate_rank_bucket": rank,
        "score_delta_bucket": score,
        "single_intervention_label": label,
        "single_intervention_return_delta": delta,
        "causal_evidence_quality": "clean",
        "transition": transition,
    }


def test_profile_key_uses_family_fields():
    row = _row()

    assert profile_key(row, "action_role_rank_score") == (
        "baseline_action_type=DeployDecoy|candidate_action_type=DeployDecoy|"
        "target_role_transition=server_host->user_host|candidate_rank_bucket=rank_6_plus|"
        "score_delta_bucket=score_below_minus_0_25"
    )


def test_clean_positive_profiles_reject_harmful_source_conflict():
    profiles = clean_positive_profiles(
        [
            _row(label="helpful"),
            _row(label="harmful", transition="DeployDecoy host_c->DeployDecoy host_d"),
        ],
        family="action_role",
    )

    assert profiles == {}


def test_clean_positive_profiles_can_require_multiple_helpful_run_labels():
    rows = [
        _row(run_label="holdout1804", label="helpful"),
        _row(run_label="holdout1805", label="neutral"),
    ]

    assert (
        clean_positive_profiles(rows, family="exact_transition", min_helpful_run_labels=2) == {}
    )

    profiles = clean_positive_profiles(
        [
            _row(run_label="holdout1804", label="helpful"),
            _row(run_label="holdout1805", label="helpful"),
            _row(run_label="holdout1806", label="neutral"),
        ],
        family="exact_transition",
        min_helpful_run_labels=2,
    )

    profile = next(iter(profiles.values()))
    assert profile["source_helpful_run_label_count"] == 2
    assert profile["source_helpful_run_labels"] == "holdout1804;holdout1805"


def test_generalization_reports_target_harmful_for_broad_profile():
    selected, _, summary = build_profile_generalization(
        source_labels=["source"],
        target_label="target",
        source_rows=[_row(label="helpful")],
        target_rows=[_row(label="harmful", transition="DeployDecoy host_x->DeployDecoy host_y")],
        families=["action_role"],
    )

    assert len(selected) == 1
    assert summary[0]["target_harmful_rows"] == 1
    assert summary[0]["reading"] == "target_harmful_nonzero"


def test_generalization_reports_no_target_coverage_for_exact_profile():
    selected, _, summary = build_profile_generalization(
        source_labels=["source"],
        target_label="target",
        source_rows=[_row(label="helpful")],
        target_rows=[_row(label="neutral", transition="DeployDecoy host_x->DeployDecoy host_y")],
        families=["exact_transition"],
    )

    assert selected == []
    assert summary[0]["reading"] == "no_target_profile_coverage"
