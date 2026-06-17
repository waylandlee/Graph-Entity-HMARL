import csv

from scripts.analyze_target_ranker_transfer import (
    build_selector,
    build_transfer_candidate_rows,
    build_transfer_rows,
    summarize_candidate_profile_rows,
    summarize_transfer_rows,
)


def _ranker_row(episode, *, oracle=1, single_label="helpful"):
    return {
        "slot_id": str(episode),
        "episode": str(episode),
        "step": "0",
        "step_bucket": "early_0_2",
        "agent": "blue_agent_0",
        "candidate_action_type": "DeployDecoy",
        "candidate_target": "restricted_zone_a_subnet_user_host_2",
        "candidate_source": "logged_topk",
        "candidate_rank_bucket": "rank_2_3",
        "score_delta_bucket": "score_minus_0_05_to_0",
        "target_role_transition": "user_host->user_host",
        "same_target_subnet": "1",
        "candidate_is_baseline_selected": "0",
        "candidate_is_oracle_target": str(oracle),
        "candidate_single_intervention_label": single_label if oracle else "unknown",
        "observed_batch_replay_return_delta": "10.0",
    }


def _history_ranker_row(episode, *, oracle=1, single_label="helpful", candidate_hist="hist_1", baseline_hist="hist_0"):
    row = _ranker_row(episode, oracle=oracle, single_label=single_label)
    row.update(
        {
            "candidate_agent_action_target_recent_bucket": candidate_hist,
            "baseline_agent_action_target_recent_bucket": baseline_hist,
            "candidate_vs_baseline_agent_action_history": "candidate_more_seen",
        }
    )
    return row


def _action_row(action_type="DeployDecoy"):
    return {
        "episode": 0,
        "step": 0,
        "agent": "blue_agent_0",
        "final_action": {
            "index": 10,
            "label": f"{action_type} restricted_zone_a_subnet_user_host_4",
            "action_type": action_type,
            "target_entity": "restricted_zone_a_subnet_user_host_4",
        },
        "adjusted_top_actions": [
            {
                "index": 10,
                "label": f"{action_type} restricted_zone_a_subnet_user_host_4",
                "action_type": action_type,
                "target_entity": "restricted_zone_a_subnet_user_host_4",
                "score": 0.50,
            },
            {
                "index": 11,
                "label": f"{action_type} restricted_zone_a_subnet_user_host_2",
                "action_type": action_type,
                "target_entity": "restricted_zone_a_subnet_user_host_2",
                "score": 0.45,
            },
        ],
    }


def _history_action_rows():
    return [
        {
            "episode": 0,
            "step": 0,
            "agent": "blue_agent_0",
            "final_action": {
                "index": 11,
                "label": "DeployDecoy restricted_zone_a_subnet_user_host_2",
                "action_type": "DeployDecoy",
                "target_entity": "restricted_zone_a_subnet_user_host_2",
            },
            "adjusted_top_actions": [
                {
                    "index": 11,
                    "label": "DeployDecoy restricted_zone_a_subnet_user_host_2",
                    "action_type": "DeployDecoy",
                    "target_entity": "restricted_zone_a_subnet_user_host_2",
                    "score": 0.45,
                },
            ],
        },
        _action_row("DeployDecoy") | {"step": 1},
    ]


def test_transfer_selects_matching_signature_from_target_log():
    selector = build_selector(
        [_ranker_row(0, oracle=0), _ranker_row(1, single_label="helpful")],
        target_mode="single_helpful_only",
        signature_name="temporal_role_rank",
        split_field="episode",
    )

    rows = build_transfer_rows(
        selector,
        [_action_row()],
        run_label="target_run",
        allowed_action_types={"DeployDecoy"},
    )

    assert rows[0]["selected"] == 1
    assert rows[0]["reason"] == "signature_match"
    assert rows[0]["selected_candidate_index"] == 11


def test_transfer_counts_action_type_filter_and_no_match():
    selector = build_selector(
        [_ranker_row(1, single_label="helpful")],
        target_mode="single_helpful_only",
        signature_name="temporal_role_rank",
        split_field="episode",
    )

    rows = build_transfer_rows(
        selector,
        [_action_row("Monitor"), _action_row("DeployDecoy")],
        run_label="target_run",
        allowed_action_types={"Analyse"},
    )
    summary = summarize_transfer_rows(rows, label="audit")[0]

    assert summary["rows"] == 2
    assert summary["eligible_rows"] == 0
    assert summary["action_type_filtered"] == 2
    assert summary["reading"] == "no_eligible_action_type"


def test_transfer_suppresses_conflicting_unsafe_signature():
    selector = build_selector(
        [
            _ranker_row(0, oracle=0),
            _ranker_row(1, single_label="helpful"),
            _ranker_row(2, single_label="harmful"),
        ],
        target_mode="single_helpful_only",
        signature_name="temporal_role_rank",
        split_field="episode",
    )

    rows = build_transfer_rows(
        selector,
        [_action_row()],
        run_label="target_run",
        allowed_action_types={"DeployDecoy"},
    )
    summary = summarize_transfer_rows(rows, label="audit")[0]

    assert rows[0]["selected"] == 0
    assert rows[0]["unsafe_skips"] == 1
    assert rows[0]["reason"] == "no_matching_signature"
    assert summary["unsafe_signature_matches"] == 1
    assert summary["reading"] == "unsafe_signatures_only_or_no_usable_match"


def test_transfer_summary_keeps_signatures_separate():
    rows = [
        {
            "signature": "temporal_role_rank",
            "run_label": "target_run",
            "eligible": 1,
            "candidate_count": 1,
            "selected": 1,
            "unsafe_skips": 0,
            "usable_signature_matches": 1,
            "unsafe_signature_matches": 0,
            "baseline_action_type": "DeployDecoy",
            "reason": "signature_match",
        },
        {
            "signature": "action_role",
            "run_label": "target_run",
            "eligible": 1,
            "candidate_count": 1,
            "selected": 0,
            "unsafe_skips": 1,
            "usable_signature_matches": 0,
            "unsafe_signature_matches": 1,
            "baseline_action_type": "DeployDecoy",
            "reason": "no_matching_signature",
        },
    ]

    summaries = summarize_transfer_rows(rows, label="audit")
    by_signature = {row["signature"]: row for row in summaries}

    assert by_signature["temporal_role_rank"]["selected_rows"] == 1
    assert by_signature["temporal_role_rank"]["reading"] == "transfer_signature_match"
    assert by_signature["action_role"]["selected_rows"] == 0
    assert by_signature["action_role"]["unsafe_signature_matches"] == 1


def test_transfer_can_match_recent_history_signature():
    selector = build_selector(
        [_history_ranker_row(0, oracle=0), _history_ranker_row(1)],
        target_mode="single_helpful_only",
        signature_name="agent_history_target",
        split_field="episode",
    )

    rows = build_transfer_rows(
        selector,
        _history_action_rows(),
        run_label="target_run",
        allowed_action_types={"DeployDecoy"},
    )

    assert rows[1]["selected"] == 1
    assert rows[1]["reason"] == "signature_match"


def test_candidate_profile_rows_explain_source_match_state():
    selector = build_selector(
        [_ranker_row(0, oracle=0), _ranker_row(1, single_label="helpful")],
        target_mode="single_helpful_only",
        signature_name="temporal_role_rank",
        split_field="episode",
    )

    rows = build_transfer_candidate_rows(
        selector,
        [_action_row()],
        run_label="target_run",
        allowed_action_types={"DeployDecoy"},
    )
    summary = summarize_candidate_profile_rows(rows, label="audit")[0]

    assert len(rows) == 1
    assert rows[0]["source_match_state"] == "usable_positive_signature"
    assert rows[0]["usable_positive_signature_match"] == 1
    assert rows[0]["candidate_rank_bucket"] == "rank_2_3"
    assert summary["usable_candidate_rows"] == 1
    assert summary["reading"] == "candidate_profiles_have_usable_signature"
