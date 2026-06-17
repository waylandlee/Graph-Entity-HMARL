from scripts.audit_relation_single_intervention import (
    build_single_intervention_rows,
    choose_action,
    load_replacement_targets,
    summarize_single_interventions,
)


def _action(index, action_type="Sleep", label=None):
    return {
        "final_action": {
            "index": index,
            "action_type": action_type,
            "label": label or action_type,
        }
    }


def test_choose_action_applies_valid_target_without_fallback():
    choice = choose_action(
        planned_index=1,
        mask=[True, True, True],
        sleep_index=0,
        target_index=2,
        baseline_index=1,
    )

    assert choice.executed_index == 2
    assert choice.target_action_valid is True
    assert choice.intervention_applied is True
    assert choice.fallback_used is False


def test_choose_action_uses_baseline_when_target_invalid():
    choice = choose_action(
        planned_index=1,
        mask=[True, True, False],
        sleep_index=0,
        target_index=2,
        baseline_index=1,
        invalid_target_mode="baseline",
    )

    assert choice.executed_index == 1
    assert choice.target_action_valid is False
    assert choice.intervention_applied is False
    assert choice.invalid_target_mode == "baseline"


def test_load_replacement_targets_gets_candidate_index_from_action_log(tmp_path):
    rows_path = tmp_path / "replacement_rows.csv"
    rows_path.write_text(
        "label,episode,step,agent,baseline_intent,candidate_intent,"
        "baseline_action_type,candidate_action_type,baseline_action_label,candidate_action_label,"
        "episode_return_delta,replacement_cost_label,replacement_attribution_confidence\n"
        "audit,0,3,blue_agent_0,Deceive,Stabilize,DeployDecoy,Sleep,DeployDecoy h,Sleep,-25,harmful,multi\n",
        encoding="utf-8",
    )
    baseline_rows = {(0, 3, "blue_agent_0"): _action(7, "DeployDecoy", "DeployDecoy h")}
    candidate_rows = {(0, 3, "blue_agent_0"): _action(0, "Sleep", "Sleep")}

    targets = load_replacement_targets(rows_path, baseline_rows, candidate_rows)

    assert len(targets) == 1
    assert targets[0].baseline_action_index == 7
    assert targets[0].candidate_action_index == 0
    assert targets[0].episode_return_delta == -25.0


def test_single_intervention_summary_separates_clean_harm_from_episode_attribution():
    target = load_replacement_targets_from_literals(
        episode_return_delta=-25.0,
        replacement_cost_label="harmful",
    )
    baseline_replays = {0: {"total_return": 0.0, "traffic_control_action_rate": 0.2}}
    intervention_replays = [
        (
            target,
            {
                "total_return": -25.0,
                "target_action_index": 0,
                "target_action_valid": True,
                "intervention_applied": True,
                "target_executed_index": 0,
                "target_executed_action_type": "Sleep",
                "fallback_after_target": 0,
                "traffic_control_action_rate": 0.0,
            },
        )
    ]

    rows = build_single_intervention_rows(baseline_replays, intervention_replays)
    summary = summarize_single_interventions(rows, "audit")

    assert rows[0]["single_intervention_label"] == "harmful"
    assert rows[0]["causal_evidence_quality"] == "clean"
    assert summary[0]["harmful_rows"] == 1
    assert summary[0]["reading"] == "local_harmful_replacement_found"


def load_replacement_targets_from_literals(episode_return_delta=0.0, replacement_cost_label="neutral"):
    rows = build_single_intervention_target_csv_row(episode_return_delta, replacement_cost_label)
    return rows[0]


def build_single_intervention_target_csv_row(episode_return_delta, replacement_cost_label):
    from scripts.audit_relation_single_intervention import ReplacementTarget

    return [
        ReplacementTarget(
            row_id=0,
            label="audit",
            episode=0,
            step=3,
            agent="blue_agent_0",
            baseline_intent="Deceive",
            candidate_intent="Stabilize",
            baseline_action_type="DeployDecoy",
            candidate_action_type="Sleep",
            baseline_action_label="DeployDecoy h",
            candidate_action_label="Sleep",
            baseline_action_index=7,
            candidate_action_index=0,
            episode_return_delta=episode_return_delta,
            replacement_cost_label=replacement_cost_label,
            attribution_confidence="multi_replacement_cost_episode",
            source_row={},
        )
    ]
