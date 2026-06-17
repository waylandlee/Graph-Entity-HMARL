from scripts.build_feature_support_replacements import build_feature_support_replacements


def _row(
    *,
    slot_key="run_a|0|3|blue_agent_4|212",
    run_label="run_a",
    episode="0",
    step="3",
    agent="blue_agent_4",
    feature_family="score_only",
    feature_key="rank_4_5|score_minus_0_10_to_0_05",
    support_state="usable_positive_support",
    source_positive_rows="7",
    source_unsafe_rows="0",
    baseline_action_type="Analyse",
    baseline_target="public_access_zone_subnet_user_host_0",
    candidate_index="16",
    candidate_action_type="Analyse",
    candidate_target="office_network_subnet_server_host_0",
    candidate_rank="4",
):
    return {
        "label": "support",
        "feature_family": feature_family,
        "feature_key": feature_key,
        "support_state": support_state,
        "source_rows": "37",
        "source_positive_rows": source_positive_rows,
        "source_unsafe_rows": source_unsafe_rows,
        "source_neutral_rows": "30",
        "source_positive_rate": "0.189",
        "source_unsafe_rate": "0.0",
        "run_label": run_label,
        "slot_key": slot_key,
        "episode": episode,
        "step": step,
        "agent": agent,
        "baseline_action_type": baseline_action_type,
        "baseline_target": baseline_target,
        "candidate_index": candidate_index,
        "candidate_action_type": candidate_action_type,
        "candidate_target": candidate_target,
        "candidate_rank": candidate_rank,
        "candidate_rank_bucket": "rank_4_5",
        "score_delta_bucket": "score_minus_0_10_to_0_05",
        "target_role_transition": "user_host->server_host",
        "same_target_subnet": "0",
        "candidate_vs_baseline_agent_action_history": "baseline_more_seen",
    }


def test_score_only_feature_support_exports_negative_control_replacement():
    replacements, decisions, run_summary, overall = build_feature_support_replacements(
        [_row()],
        label="score_only_control",
        feature_families={"score_only"},
        support_states={"usable_positive_support"},
    )

    assert len(decisions) == 1
    assert len(replacements) == 1
    assert overall[0]["reading"] == "negative_control_only_coarse_score_support"
    assert overall[0]["semantic_selected_rows"] == 0
    assert run_summary[0]["run_label"] == "run_a"
    assert replacements[0]["baseline_action_label"] == "Analyse public_access_zone_subnet_user_host_0"
    assert replacements[0]["candidate_action_label"] == "Analyse office_network_subnet_server_host_0"
    assert replacements[0]["baseline_intent"] == "Investigate"
    assert replacements[0]["ranker_policy"] == "feature_support_negative_control"


def test_feature_support_builder_filters_before_candidate_dedupe():
    rows = [
        _row(feature_family="score_only", feature_key="rank_4_5|score_minus_0_10_to_0_05"),
        _row(feature_family="action_role", feature_key="Analyse|user_host->server_host|0"),
    ]

    replacements, decisions, _, overall = build_feature_support_replacements(
        rows,
        label="score_only_control",
        feature_families={"score_only"},
        support_states={"usable_positive_support"},
    )

    assert len(decisions) == 1
    assert len(replacements) == 1
    assert decisions[0]["feature_family"] == "score_only"
    assert overall[0]["feature_families"] == "score_only"


def test_feature_support_builder_selects_best_rank_per_slot_and_run_filter():
    rows = [
        _row(candidate_index="99", candidate_target="office_network_subnet_server_host_3", candidate_rank="6"),
        _row(candidate_index="16", candidate_target="office_network_subnet_server_host_0", candidate_rank="4"),
        _row(
            slot_key="run_b|0|3|blue_agent_4|212",
            run_label="run_b",
            candidate_index="15",
            candidate_target="office_network_subnet_server_host_1",
            candidate_rank="3",
        ),
    ]

    replacements, decisions, _, overall = build_feature_support_replacements(
        rows,
        label="score_only_control",
        feature_families={"score_only"},
        support_states={"usable_positive_support"},
        run_label="run_a",
    )

    assert len(decisions) == 1
    assert len(replacements) == 1
    assert replacements[0]["candidate_target"] == "office_network_subnet_server_host_0"
    assert overall[0]["selected_runs"] == 1
