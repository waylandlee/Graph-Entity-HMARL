import csv
from types import SimpleNamespace

from scripts.evaluate import (
    _load_target_ranker_selector,
    _parse_action_type_filter,
    _target_ranker_decision,
)
from scripts.analyze_target_ranker_training_targets import new_target_history_state, update_target_history_state


def _write_rows(tmp_path, rows):
    path = tmp_path / "target_ranker_rows.csv"
    fieldnames = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    return path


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


def _baseline_action(action_type="DeployDecoy"):
    return SimpleNamespace(
        index=10,
        label=f"{action_type} restricted_zone_a_subnet_user_host_4",
        action_type=action_type,
        target_entity="restricted_zone_a_subnet_user_host_4",
    )


def _adjusted_top(action_type="DeployDecoy"):
    return [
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
    ]


def test_target_ranker_selects_signature_match_from_leave_one_split(tmp_path):
    path = _write_rows(
        tmp_path,
        [
            _ranker_row(0, oracle=0),
            _ranker_row(1, single_label="helpful"),
        ],
    )
    selector = _load_target_ranker_selector(
        path,
        target_mode="single_helpful_only",
        signature_name="temporal_role_rank",
        split_field="episode",
    )

    decision = _target_ranker_decision(
        selector,
        episode=0,
        step=0,
        agent="blue_agent_0",
        baseline_action=_baseline_action(),
        adjusted_top=_adjusted_top(),
        allowed_action_types={"DeployDecoy"},
    )

    assert decision["target_ranker_selected"] is True
    assert decision["target_ranker_candidate_action_index"] == 11
    assert decision["target_ranker_split_policy"] == "leave_one_split"
    assert decision["target_ranker_reason"] == "signature_match"


def test_target_ranker_conflict_suppresses_shared_unsafe_signature(tmp_path):
    path = _write_rows(
        tmp_path,
        [
            _ranker_row(0, oracle=0),
            _ranker_row(1, single_label="helpful"),
            _ranker_row(2, single_label="harmful"),
        ],
    )
    selector = _load_target_ranker_selector(
        path,
        target_mode="single_helpful_only",
        signature_name="temporal_role_rank",
        split_field="episode",
    )

    decision = _target_ranker_decision(
        selector,
        episode=0,
        step=0,
        agent="blue_agent_0",
        baseline_action=_baseline_action(),
        adjusted_top=_adjusted_top(),
        allowed_action_types={"DeployDecoy"},
    )

    assert decision["target_ranker_selected"] is False
    assert decision["target_ranker_unsafe_skips"] == 1
    assert decision["target_ranker_reason"] == "no_matching_signature"


def test_target_ranker_respects_allowed_action_type_filter(tmp_path):
    path = _write_rows(tmp_path, [_ranker_row(1, single_label="helpful")])
    selector = _load_target_ranker_selector(
        path,
        target_mode="single_helpful_only",
        signature_name="temporal_role_rank",
        split_field="episode",
    )

    decision = _target_ranker_decision(
        selector,
        episode=0,
        step=0,
        agent="blue_agent_0",
        baseline_action=_baseline_action(),
        adjusted_top=_adjusted_top(),
        allowed_action_types=_parse_action_type_filter("Analyse"),
    )

    assert decision["target_ranker_selected"] is False
    assert decision["target_ranker_reason"] == "action_type_filtered"


def test_target_ranker_can_use_recent_history_signature(tmp_path):
    path = _write_rows(
        tmp_path,
        [
            _history_ranker_row(0, oracle=0),
            _history_ranker_row(1, candidate_hist="hist_1", baseline_hist="hist_0"),
        ],
    )
    selector = _load_target_ranker_selector(
        path,
        target_mode="single_helpful_only",
        signature_name="agent_history_target",
        split_field="episode",
    )
    history = new_target_history_state()
    update_target_history_state(
        history,
        agent="blue_agent_0",
        action_type="DeployDecoy",
        target="restricted_zone_a_subnet_user_host_2",
    )

    decision = _target_ranker_decision(
        selector,
        episode=0,
        step=1,
        agent="blue_agent_0",
        baseline_action=_baseline_action(),
        adjusted_top=_adjusted_top(),
        allowed_action_types={"DeployDecoy"},
        history_state=history,
    )

    assert decision["target_ranker_selected"] is True
    assert decision["target_ranker_signature"] == "agent_history_target"
