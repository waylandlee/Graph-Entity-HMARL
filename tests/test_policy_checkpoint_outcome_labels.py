from scripts.analyze_policy_checkpoint_outcome_labels import (
    normalize_rows,
    profile_key,
    summarize_policies,
    summarize_profiles,
    write_outputs,
)


def _row(
    *,
    run_label="holdout1804",
    baseline="Monitor",
    candidate="DeployDecoy host_a",
    outcome="helpful",
    delta="5.0",
):
    return {
        "run_label": run_label,
        "episode": "0",
        "step": "1",
        "agent": "blue_agent_0",
        "baseline_intent": "Monitor",
        "candidate_intent": "Deceive",
        "baseline_action_type": baseline.split()[0],
        "candidate_action_type": candidate.split()[0],
        "baseline_action_label": baseline,
        "candidate_action_label": candidate,
        "target_role_transition": "->user_host",
        "candidate_rank_bucket": "rank_1",
        "candidate_score_bucket": "score_0_20_to_0_30",
        "intent_margin_bucket": "margin_0_12_to_0_25",
        "context_mission_priority_bucket": "mission_priority_0_50_to_0_90",
        "context_responsible_priority_bucket": "responsible_priority_0_50_to_0_90",
        "entity_responsible_priority_bucket": "entity_responsible_priority_0_50_to_0_90",
        "candidate_target_responsible_bucket": "candidate_responsible_1",
        "candidate_target_priority_bucket": "candidate_target_priority_0_50_to_0_90",
        "single_intervention_label": outcome,
        "single_intervention_return_delta": delta,
        "causal_evidence_quality": "clean",
    }


def test_normalize_rows_adds_policy_label_and_transition():
    rows = normalize_rows([("checkpoint_a", [_row(candidate="Restore host_b")])])

    assert rows[0]["source_policy_label"] == "checkpoint_a"
    assert rows[0]["run_label"] == "holdout1804"
    assert rows[0]["single_intervention_return_delta"] == 5.0
    assert rows[0]["transition"] == "Monitor->Restore host_b"
    assert rows[0]["action_type_transition"] == "Monitor->Restore"


def test_profile_summary_requires_cross_policy_and_holdout_support():
    rows = normalize_rows(
        [
            ("checkpoint_a", [_row(run_label="holdout1804"), _row(run_label="holdout1805", outcome="neutral", delta="0")]),
            ("checkpoint_b", [_row(run_label="holdout1806", outcome="helpful", delta="7")]),
        ]
    )

    summary = summarize_profiles(
        rows,
        families=["exact_transition"],
        min_rows=2,
        min_helpful_rows=2,
        max_harmful_rows=0,
        min_helpful_policy_labels=2,
        min_helpful_run_labels=2,
        require_all_clean=True,
    )

    assert len(summary) == 1
    assert summary[0]["policy_checkpoint_gate_candidate"] == 1
    assert summary[0]["helpful_policy_label_count"] == 2
    assert summary[0]["helpful_run_label_count"] == 2
    assert summary[0]["reading"] == "policy_checkpoint_clean_gate_candidate"


def test_harmful_row_blocks_policy_checkpoint_gate():
    rows = normalize_rows(
        [
            ("checkpoint_a", [_row(run_label="holdout1804")]),
            ("checkpoint_b", [_row(run_label="holdout1805", outcome="harmful", delta="-5")]),
        ]
    )

    summary = summarize_profiles(
        rows,
        families=["exact_transition"],
        min_rows=2,
        min_helpful_rows=1,
        max_harmful_rows=0,
        min_helpful_policy_labels=1,
        min_helpful_run_labels=1,
        require_all_clean=True,
    )

    assert summary[0]["policy_checkpoint_gate_candidate"] == 0
    assert "harmful_rows" in summary[0]["rejection_reasons"]
    assert summary[0]["reading"] == "mixed_helpful_harmful_profile"


def test_profile_key_supports_relation_entity_context_missing_fields():
    rows = normalize_rows([("checkpoint_a", [{"baseline_action_type": "Monitor", "candidate_action_type": "Restore"}])])

    key = profile_key(rows[0], "relation_entity_context")

    assert "baseline_action_type=Monitor" in key
    assert "candidate_action_type=Restore" in key
    assert "context_mission_priority_bucket=missing" in key


def test_policy_summary_groups_by_checkpoint_label():
    rows = normalize_rows([("checkpoint_a", [_row(), _row(outcome="harmful", delta="-5")])])

    summary = summarize_policies(rows)

    assert summary[0]["group_value"] == "checkpoint_a"
    assert summary[0]["helpful_rows"] == 1
    assert summary[0]["harmful_rows"] == 1


def test_empty_gate_candidate_csv_keeps_header(tmp_path):
    rows = normalize_rows([("checkpoint_a", [_row(outcome="neutral", delta="0")])])
    policy_summary = summarize_policies(rows)
    profile_summary = summarize_profiles(
        rows,
        families=["exact_transition"],
        min_rows=2,
        min_helpful_rows=1,
        max_harmful_rows=0,
        min_helpful_policy_labels=1,
        min_helpful_run_labels=1,
        require_all_clean=True,
    )

    write_outputs(
        tmp_path,
        config={"label": "unit", "inputs": [], "rows": len(rows)},
        rows=rows,
        policy_summary=policy_summary,
        profile_summary=profile_summary,
    )

    header = (tmp_path / "policy_checkpoint_gate_candidates.csv").read_text(encoding="utf-8").splitlines()[0]
    assert "policy_checkpoint_gate_candidate" in header
