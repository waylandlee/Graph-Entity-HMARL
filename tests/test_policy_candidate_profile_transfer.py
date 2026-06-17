from scripts.build_policy_candidate_profile_transfer import (
    build_profile_transfer_rows,
    clean_positive_transitions,
)


def _source(label="helpful", transition="DeployDecoy host_a->DeployDecoy host_b"):
    base, cand = transition.split("->")
    return {
        "episode": "0",
        "step": "1",
        "agent": "blue_agent_4",
        "baseline_intent": "Deceive",
        "candidate_intent": "Deceive",
        "baseline_action_type": "DeployDecoy",
        "candidate_action_type": "DeployDecoy",
        "baseline_action_label": base,
        "candidate_action_label": cand,
        "single_intervention_label": label,
        "single_intervention_return_delta": "5.0" if label == "helpful" else "0.0",
        "causal_evidence_quality": "clean",
        "transition": transition,
    }


def _target(transition="DeployDecoy host_a->DeployDecoy host_b"):
    base, cand = transition.split("->")
    return {
        "label": "target",
        "episode": "2",
        "step": "3",
        "agent": "blue_agent_4",
        "baseline_intent": "Deceive",
        "candidate_intent": "Deceive",
        "baseline_action_type": "DeployDecoy",
        "candidate_action_type": "DeployDecoy",
        "baseline_action_label": base,
        "candidate_action_label": cand,
        "baseline_target": base.replace("DeployDecoy ", ""),
        "candidate_target": cand.replace("DeployDecoy ", ""),
        "candidate_rank": "8",
        "candidate_action_index": "17",
    }


def test_clean_positive_transitions_require_helpful_and_no_harmful():
    profiles = clean_positive_transitions(
        [
            _source("helpful"),
            _source("neutral"),
            _source("harmful", transition="DeployDecoy host_a->DeployDecoy host_c"),
        ]
    )

    assert set(profiles) == {"DeployDecoy host_a->DeployDecoy host_b"}
    assert profiles["DeployDecoy host_a->DeployDecoy host_b"]["source_helpful_rows"] == 1
    assert profiles["DeployDecoy host_a->DeployDecoy host_b"]["source_neutral_rows"] == 1


def test_profile_transfer_selects_matching_target_rows():
    transfer_rows, decisions, summary = build_profile_transfer_rows(
        source_label="source",
        target_label="target",
        source_rows=[_source("helpful"), _source("neutral")],
        target_replacement_rows=[
            _target("DeployDecoy host_a->DeployDecoy host_b"),
            _target("DeployDecoy host_a->DeployDecoy host_c"),
        ],
    )

    assert len(transfer_rows) == 1
    assert len(decisions) == 2
    assert summary[0]["reading"] == "profile_transfer_replay_candidate"
    assert transfer_rows[0]["label"] == "source_to_target"
    assert transfer_rows[0]["replacement_cost_label"] == "profile_transfer_unverified"


def test_profile_transfer_reports_no_target_coverage():
    transfer_rows, _, summary = build_profile_transfer_rows(
        source_label="source",
        target_label="target",
        source_rows=[_source("helpful")],
        target_replacement_rows=[_target("DeployDecoy host_a->DeployDecoy host_c")],
    )

    assert transfer_rows == []
    assert summary[0]["reading"] == "no_target_profile_coverage"
