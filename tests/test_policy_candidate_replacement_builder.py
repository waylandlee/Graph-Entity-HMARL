from pathlib import Path

from scripts.build_policy_candidate_replacements import build_policy_candidate_replacements


def _action_row(
    *,
    episode=0,
    step=0,
    agent="blue_agent_4",
    action_type="DeployDecoy",
    target="office_network_subnet_server_host_2",
    candidates=None,
):
    label = f"{action_type} {target}"
    top_actions = candidates or [
        {
            "index": 212,
            "label": label,
            "action_type": action_type,
            "target_entity": target,
            "score": 0.55,
        },
        {
            "index": 211,
            "label": f"{action_type} office_network_subnet_server_host_1",
            "action_type": action_type,
            "target_entity": "office_network_subnet_server_host_1",
            "score": 0.49,
        },
        {
            "index": 38,
            "label": "Analyse public_access_zone_subnet_user_host_0",
            "action_type": "Analyse",
            "target_entity": "public_access_zone_subnet_user_host_0",
            "score": 0.48,
        },
    ]
    return {
        "episode": episode,
        "step": step,
        "agent": agent,
        "selected_intent": "Deceive" if action_type == "DeployDecoy" else "Investigate",
        "final_action": {
            "index": 212,
            "label": label,
            "action_type": action_type,
            "target_entity": target,
        },
        "adjusted_top_actions": top_actions,
    }


def test_policy_candidate_builder_exports_same_action_replacement():
    replacements, candidates, run_summary, overall = build_policy_candidate_replacements(
        [("run_a", Path("/tmp/run_a"), [_action_row()])],
        label="policy_candidates",
        action_types={"DeployDecoy"},
    )

    assert len(candidates) == 1
    assert len(replacements) == 1
    assert replacements[0]["baseline_action_label"] == "DeployDecoy office_network_subnet_server_host_2"
    assert replacements[0]["candidate_action_label"] == "DeployDecoy office_network_subnet_server_host_1"
    assert replacements[0]["candidate_minus_baseline_adjusted_score"] == -0.06000000000000005
    assert replacements[0]["candidate_rank_bucket"] == "rank_2_3"
    assert run_summary[0]["reading"] == "policy_target_replay_candidate"
    assert overall[0]["selected_rows"] == 1


def test_policy_candidate_builder_respects_action_type_filter():
    replacements, candidates, _, overall = build_policy_candidate_replacements(
        [("run_a", Path("/tmp/run_a"), [_action_row()])],
        label="policy_candidates",
        action_types={"Analyse"},
    )

    assert replacements == []
    assert candidates == []
    assert overall[0]["reading"] == "no_policy_candidate_rows"


def test_policy_candidate_builder_limits_rows_per_run_after_slot_selection():
    rows = [
        _action_row(episode=0, step=0, target="office_network_subnet_server_host_2"),
        _action_row(episode=0, step=1, target="office_network_subnet_server_host_3"),
    ]

    replacements, candidates, run_summary, overall = build_policy_candidate_replacements(
        [("run_a", Path("/tmp/run_a"), rows)],
        label="policy_candidates",
        action_types={"DeployDecoy"},
        max_rows_per_run=1,
    )

    assert len(candidates) == 2
    assert len(replacements) == 1
    assert run_summary[0]["candidate_slots"] == 2
    assert run_summary[0]["selected_slots"] == 1
    assert overall[0]["candidate_rows"] == 2


def test_policy_candidate_builder_can_use_global_candidates_for_no_target_baseline():
    row = {
        "episode": 0,
        "step": 0,
        "agent": "blue_agent_0",
        "selected_intent": "Monitor",
        "final_action": {
            "index": 16,
            "label": "Monitor",
            "action_type": "Monitor",
            "target_entity": None,
        },
        "candidate_top_actions": [
            {
                "index": 7,
                "label": "Analyse restricted_zone_a_subnet_user_host_1",
                "action_type": "Analyse",
                "target_entity": "restricted_zone_a_subnet_user_host_1",
                "score": 0.23,
            },
            {
                "index": 16,
                "label": "Monitor",
                "action_type": "Monitor",
                "target_entity": None,
                "score": -0.02,
            },
        ],
    }

    replacements, candidates, run_summary, overall = build_policy_candidate_replacements(
        [("run_a", Path("/tmp/run_a"), [row])],
        label="policy_action_candidates",
        action_types={"Analyse"},
        baseline_action_types={"Monitor"},
        top_actions_field="candidate_top_actions",
        allow_action_type_change=True,
        require_baseline_target=False,
    )

    assert len(candidates) == 1
    assert len(replacements) == 1
    assert replacements[0]["baseline_action_label"] == "Monitor"
    assert replacements[0]["candidate_action_label"] == "Analyse restricted_zone_a_subnet_user_host_1"
    assert replacements[0]["allow_action_type_change"] == 1
    assert replacements[0]["ranker_signature"] == "candidate_top_actions:Monitor->Analyse"
    assert run_summary[0]["reading"] == "policy_action_replay_candidate"
    assert overall[0]["selected_target_action_types"] == "Analyse:1/1"
