from scripts.analyze_target_ranker_feature_support import (
    annotate_candidate_support,
    build_feature_support_index,
    dedupe_candidate_rows,
    summarize_candidate_support_rows,
)


def _source_row(
    *,
    agent="blue_agent_0",
    action="DeployDecoy",
    transition="user_host->user_host",
    same_subnet="1",
    positive=0,
    unsafe=0,
    scope="logged_alternative",
):
    return {
        "ranker_candidate_scope": scope,
        "agent": agent,
        "candidate_action_type": action,
        "target_role_transition": transition,
        "same_target_subnet": same_subnet,
        "candidate_rank_bucket": "rank_2_3",
        "score_delta_bucket": "score_minus_0_05_to_0",
        "candidate_vs_baseline_agent_action_history": "both_unseen",
        "single_helpful_target": str(positive),
        "single_harmful_target": str(unsafe),
        "batch_positive_safe_target": str(positive),
        "batch_positive_harmful_conflict": "0",
    }


def _candidate_row(
    candidate_index,
    *,
    action="DeployDecoy",
    transition="user_host->user_host",
    same_subnet="1",
):
    return {
        "run_label": "target_run",
        "slot_key": "target_run|0|0|blue_agent_0|10",
        "candidate_index": str(candidate_index),
        "episode": "0",
        "step": "0",
        "agent": "blue_agent_0",
        "baseline_action_type": action,
        "baseline_target": "subnet_user_host_0",
        "candidate_action_type": action,
        "candidate_target": f"subnet_user_host_{candidate_index}",
        "candidate_rank": "2",
        "candidate_rank_bucket": "rank_2_3",
        "score_delta_bucket": "score_minus_0_05_to_0",
        "target_role_transition": transition,
        "same_target_subnet": same_subnet,
        "candidate_vs_baseline_agent_action_history": "both_unseen",
    }


def test_feature_support_distinguishes_clean_unsafe_and_mixed_backoff():
    source = [
        _source_row(positive=1, transition="user_host->user_host"),
        _source_row(unsafe=1, transition="server_host->server_host"),
        _source_row(
            scope="baseline_selected",
            positive=1,
            transition="admin_host->admin_host",
        ),
    ]
    support = build_feature_support_index(source, target_mode="single_helpful_only")
    candidates = [
        _candidate_row(1, transition="user_host->user_host"),
        _candidate_row(1, transition="user_host->user_host"),  # duplicate from --signature all
        _candidate_row(2, transition="server_host->server_host"),
    ]

    assert len(dedupe_candidate_rows(candidates)) == 2

    rows = annotate_candidate_support(candidates, support, label="audit")
    by_family_target = {
        (row["feature_family"], row["candidate_target"]): row
        for row in rows
    }

    assert by_family_target[("action_role", "subnet_user_host_1")]["support_state"] == "usable_positive_support"
    assert by_family_target[("action_role", "subnet_user_host_2")]["support_state"] == "unsafe_support"
    assert by_family_target[("action_score", "subnet_user_host_1")]["support_state"] == "mixed_support"
    assert by_family_target[("action_score", "subnet_user_host_2")]["support_state"] == "mixed_support"

    summary = summarize_candidate_support_rows(rows, label="audit")
    action_role = {
        row["feature_family"]: row
        for row in summary
        if row["run_label"] == "target_run"
    }["action_role"]

    assert action_role["candidate_rows"] == 2
    assert action_role["usable_candidate_rows"] == 1
    assert action_role["unsafe_candidate_rows"] == 1
    assert action_role["reading"] == "candidate_rows_have_some_clean_support_but_conflicts"
