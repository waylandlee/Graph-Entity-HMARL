from scripts.audit_relation_filtered_replacement_replay import (
    build_filtered_decisions,
    load_signature_risks,
    signature_for_target,
    summarize_filtered_replay,
)
from scripts.audit_relation_single_intervention import ReplacementTarget


def _target(step=2, agent="blue_agent_4"):
    return ReplacementTarget(
        row_id=0,
        label="audit",
        episode=0,
        step=step,
        agent=agent,
        baseline_intent="Deceive",
        candidate_intent="Stabilize",
        baseline_action_type="DeployDecoy",
        candidate_action_type="Sleep",
        baseline_action_label="DeployDecoy office_network_subnet_server_host_2",
        candidate_action_label="Sleep",
        baseline_action_index=7,
        candidate_action_index=0,
        episode_return_delta=-50.0,
        replacement_cost_label="harmful",
        attribution_confidence="single_intervention",
        source_row={},
    )


def test_filtered_decisions_suppress_only_unsafe_signatures(tmp_path):
    unsafe = _target(step=2)
    neutral_unknown = _target(step=11)
    signature_key, signature = signature_for_target(unsafe)
    risk_path = tmp_path / "risk.csv"
    risk_path.write_text(
        "signature_key,signature,rows,unsafe_rows,safe_rows,mean_single_intervention_return_delta,"
        "min_single_intervention_return_delta,mean_single_intervention_cost,scenarios,labels\n"
        f"{signature_key},{signature},2,2,0,-50,-50,50,default;mission,harmful\n",
        encoding="utf-8",
    )

    risks = load_signature_risks(risk_path)
    decisions = build_filtered_decisions([unsafe, neutral_unknown], risks)

    assert decisions[0]["suppressed_by_safety"] is True
    assert decisions[0]["used_unknown_safe_prior"] is False
    assert decisions[1]["suppressed_by_safety"] is False
    assert decisions[1]["used_unknown_safe_prior"] is True


def test_conflicting_signature_is_not_suppressed(tmp_path):
    target = _target(step=2)
    signature_key, signature = signature_for_target(target)
    risk_path = tmp_path / "risk.csv"
    risk_path.write_text(
        "signature_key,signature,rows,unsafe_rows,safe_rows,mean_single_intervention_return_delta,"
        "min_single_intervention_return_delta,mean_single_intervention_cost,scenarios,labels\n"
        f"{signature_key},{signature},3,1,2,-10,-50,10,default;mission;unseen,harmful;neutral\n",
        encoding="utf-8",
    )

    decisions = build_filtered_decisions([target], load_signature_risks(risk_path))

    assert decisions[0]["predicted_unsafe"] is False
    assert decisions[0]["suppressed_by_safety"] is False


def test_summary_requires_suppression_and_nonzero_intervention():
    rows = [
        {"suppressed_by_safety": True, "intervention_applied": False, "fallback_used": False, "used_unknown_safe_prior": False},
        {"suppressed_by_safety": False, "intervention_applied": True, "fallback_used": False, "used_unknown_safe_prior": True},
    ]
    baseline = {0: {"total_return": 0.0}}
    filtered = {0: {"total_return": 0.0}}

    summary = summarize_filtered_replay(rows, baseline, filtered, "default")[0]

    assert summary["suppressed_rows"] == 1
    assert summary["applied_rows"] == 1
    assert summary["reading"] == "filtered_replay_gate_pass_candidate"
