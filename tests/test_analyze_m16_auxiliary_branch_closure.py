from scripts.analyze_m16_auxiliary_branch_closure import build_evidence_rows, build_summary


def _stage18():
    return {
        "label": "stage18",
        "dataset_rows": 1463,
        "positive_rows": 243,
        "offline_auxiliary_head_gate": "pass",
        "runtime_integration_gate": "hold",
        "value_added_vs_rule_baseline": "matches_rule_baseline_no_added_value",
    }


def _stage19(gate="pass", acc=1.0):
    return {
        "label": "stage19",
        "offline_auxiliary_head_gate": gate,
        "runtime_integration_gate": "hold",
        "method_summary": {
            "logistic_auxiliary_head": {
                "mean_accuracy": acc,
                "mean_f1_positive": acc,
                "mean_balanced_accuracy": acc,
                "mean_auroc": acc,
            }
        },
    }


def _stage20():
    return {
        "label": "stage20",
        "family_transfer_gate": "hold",
        "runtime_integration_gate": "hold",
        "best_logistic_f1_positive": 0.4286,
        "best_logistic_balanced_accuracy": 0.5,
        "mean_logistic_f1_positive": 0.2040,
        "mean_logistic_balanced_accuracy": 0.4059,
    }


def _stage21():
    return {
        "label": "stage21",
        "state_objective_gate": "candidate_found_hold_for_manual_review",
        "runtime_integration_gate": "hold",
        "deployable_state_candidates": 4,
        "state_only_promotable_candidates": 44,
        "action_or_rule_coupled_promotable_candidates": 64,
    }


def _stage22():
    return {
        "label": "stage22",
        "traffic_objective_transfer_gate": "hold_insufficient_agent_target_transfer",
        "runtime_integration_gate": "hold",
        "traffic_rows": 255,
        "traffic_positive_rows": 69,
        "agent_transfer_passes": 0,
        "target_transfer_passes": 0,
    }


def _stage_data():
    return {
        "stage18": _stage18(),
        "stage19_no_evidence": _stage19(acc=0.98),
        "stage19_reason_only": _stage19(acc=1.0),
        "stage19_option_only": _stage19(gate="hold", acc=0.72),
        "stage20": _stage20(),
        "stage21": _stage21(),
        "stage22": _stage22(),
    }


def test_evidence_chain_contains_expected_stage_readings():
    rows = build_evidence_rows(_stage_data())

    readings = {row["stage"]: row["branch_reading"] for row in rows}

    assert readings["18"] == "offline_learnable_but_no_added_value"
    assert readings["19"] == "rule_dependency_confirmed"
    assert readings["20"] == "family_transfer_no_go"
    assert readings["21"] == "partial_clue_not_training_go"
    assert readings["22"] == "traffic_objective_transfer_no_go"
    stage19 = next(row for row in rows if row["stage"] == "19")
    assert "reason_only=acc=1.0000" in stage19["primary_signal"]


def test_branch_closure_gate_closes_when_every_runtime_gate_holds():
    stage_data = _stage_data()
    rows = build_evidence_rows(stage_data)
    args = type(
        "Args",
        (),
        {
            "label": "unit",
            "stage18": "s18.json",
            "stage19_no_evidence": "s19_no.json",
            "stage19_reason_only": "s19_reason.json",
            "stage19_option_only": "s19_option.json",
            "stage20": "s20.json",
            "stage21": "s21.json",
            "stage22": "s22.json",
        },
    )()

    summary = build_summary(args, stage_data, rows)

    assert summary["branch_closure_gate"] == "close_auxiliary_objective_branch_as_no_go_boundary"
    assert summary["runtime_integration_gate"] == "hold"
    assert summary["training_gate"] == "hold"
    assert summary["large_evaluation_gate"] == "hold"
    assert summary["recommended_next_action"] == "stop_current_auxiliary_objective_branch_and_redesign_mission_aware_objective"
