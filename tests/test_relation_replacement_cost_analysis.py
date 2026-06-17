import json

import pytest

from scripts.analyze_relation_replacement_cost import (
    build_replacement_safety_targets,
    build_transition_summary,
    analyze_candidate,
    write_outputs,
)


def _write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def _action(index, action_type):
    return {"index": index, "label": f"{action_type} label", "action_type": action_type}


def test_relation_replacement_cost_marks_harmful_replacements(tmp_path):
    baseline = tmp_path / "baseline"
    candidate = tmp_path / "candidate"
    baseline.mkdir()
    candidate.mkdir()

    _write_jsonl(
        baseline / "episode.jsonl",
        [{"episode": 0, "total_return": 0.0, "invalid_action_rate": 0.0, "mission_critical_block_rate": 0.0}],
    )
    _write_jsonl(
        candidate / "episode.jsonl",
        [{"episode": 0, "total_return": -25.0, "invalid_action_rate": 0.0, "mission_critical_block_rate": 0.0}],
    )
    _write_jsonl(
        baseline / "action_selection.jsonl",
        [
            {
                "episode": 0,
                "step": 1,
                "agent": "blue_agent_0",
                "selected_intent": "ControlTraffic",
                "selected_action": _action(10, "AllowTrafficZone"),
            }
        ],
    )
    _write_jsonl(
        candidate / "action_selection.jsonl",
        [
            {
                "episode": 0,
                "step": 1,
                "agent": "blue_agent_0",
                "selected_intent": "Stabilize",
                "selected_action": _action(20, "Monitor"),
                "intent_tiebreak_applied": True,
                "intent_tiebreak_reason": "relation_evidence",
                "relation_intent_gate_active": True,
                "relation_intent_gate_reasons": ["subnet_traffic->safe_ControlTraffic"],
                "relation_intent_gate_bias": [0.0, 0.0, 0.0, -0.05, 0.0, 0.05],
                "relation_intent_gate_traffic_gate": {"safe": 0.0, "unsafe": 1.0},
                "relation_context_snapshot": {
                    "host_alert_count": 2,
                    "traffic_intended_allowed_blocked_count": 1,
                    "responsible_subnet_priority_max": 0.9,
                },
                "intent_selection_score_terms": {"ControlTraffic": -0.04, "Stabilize": 0.02},
                "adjusted_top_actions": [
                    {"index": 20, "score": 0.30},
                    {"index": 21, "score": 0.10},
                ],
                "candidate_top_actions": [
                    {"index": 20, "score": 0.30},
                ],
            }
        ],
    )

    summary, rows = analyze_candidate("router", baseline, candidate)

    assert summary["replacement_rows"] == 1
    assert summary["harmful_replacement_rows"] == 1
    assert summary["candidate_tiebreak_changed_rows"] == 1
    assert summary["mean_return_delta"] == -25.0
    assert rows[0]["replacement_cost_label"] == "harmful"
    assert rows[0]["baseline_intent"] == "ControlTraffic"
    assert rows[0]["candidate_intent"] == "Stabilize"
    assert rows[0]["baseline_intent_gate_bias"] == -0.05
    assert rows[0]["candidate_intent_gate_bias"] == 0.05
    assert rows[0]["candidate_adjusted_top_gap"] == pytest.approx(0.20)
    assert rows[0]["candidate_selected_candidate_rank"] == 1
    assert rows[0]["episode_replacement_count"] == 1
    assert rows[0]["replacement_attribution_confidence"] == "single_replacement"


def test_relation_replacement_cost_writes_outputs(tmp_path):
    out_dir = tmp_path / "out"
    summary_rows = [
        {
            "label": "router",
            "baseline_run": "baseline",
            "candidate_run": "candidate",
            "aligned_rows": 1,
            "replacement_rows": 0,
            "intent_changed_rows": 0,
            "action_changed_rows": 0,
            "candidate_tiebreak_changed_rows": 0,
            "harmful_replacement_rows": 0,
            "neutral_replacement_rows": 0,
            "helpful_replacement_rows": 0,
            "baseline_mean_return": 0.0,
            "candidate_mean_return": 0.0,
            "mean_return_delta": 0.0,
            "candidate_safety_failure": 0.0,
            "top_intent_replacements": "",
            "top_action_type_replacements": "",
        }
    ]

    write_outputs(out_dir, summary_rows, [])

    assert (out_dir / "replacement_summary.csv").exists()
    assert (out_dir / "replacement_rows.csv").exists()
    assert (out_dir / "replacement_safety_targets.csv").exists()
    assert (out_dir / "replacement_transition_summary.csv").exists()
    assert "Relation Replacement-Cost Audit" in (out_dir / "replacement_cost_audit.md").read_text(encoding="utf-8")


def test_replacement_safety_targets_encode_cost_and_transition_summary():
    rows = [
        {
            "label": "router",
            "episode": 0,
            "step": 1,
            "agent": "blue_agent_1",
            "baseline_intent": "ControlTraffic",
            "candidate_intent": "Stabilize",
            "intent_changed": True,
            "baseline_action_type": "AllowTrafficZone",
            "candidate_action_type": "Monitor",
            "action_changed": True,
            "action_type_changed": True,
            "candidate_tiebreak_applied": True,
            "candidate_gate_active": True,
            "candidate_gate_reasons": "subnet_traffic->safety_suppress_ControlTraffic",
            "baseline_intent_gate_bias": -0.05,
            "candidate_intent_gate_bias": 0.05,
            "candidate_minus_baseline_gate_bias": 0.10,
            "candidate_gate_traffic_safe": 0.0,
            "candidate_gate_traffic_unsafe": 1.0,
            "relation_context_snapshot": {
                "host_alert_count": 2,
                "traffic_intended_allowed_blocked_count": 1,
                "responsible_subnet_priority_max": 0.9,
            },
            "baseline_adjusted_top_gap": 0.1,
            "candidate_adjusted_top_gap": 0.2,
            "baseline_selected_adjusted_score": 0.1,
            "candidate_selected_adjusted_score": 0.3,
            "candidate_score_terms": json.dumps({"ControlTraffic": -0.04, "Stabilize": 0.02}),
            "episode_replacement_count": 2,
            "episode_tiebreak_replacement_count": 2,
            "replacement_attribution_weight": 0.5,
            "replacement_attribution_confidence": "multi_replacement_cost_episode",
            "low_confidence_episode_attribution": True,
            "episode_return_delta": -25.0,
            "candidate_safety_failure": 0.0,
            "replacement_cost_label": "harmful",
        }
    ]

    targets = build_replacement_safety_targets(rows)
    summary = build_transition_summary(targets)

    assert targets[0]["replacement_safe_target"] == 0
    assert targets[0]["replacement_cost_target"] == 25.0
    assert targets[0]["traffic_action_removed"]
    assert targets[0]["has_traffic_safety_suppress_signal"]
    assert targets[0]["candidate_minus_baseline_selection_score"] == pytest.approx(0.06)
    assert targets[0]["context_host_alert_count"] == 2.0
    assert targets[0]["context_traffic_intended_allowed_blocked_count"] == 1.0
    assert targets[0]["selected_adjusted_score_delta"] == pytest.approx(0.2)
    assert targets[0]["episode_replacement_count"] == 2
    assert targets[0]["low_confidence_episode_attribution"]
    assert targets[0]["replacement_cost_target_per_replacement"] == pytest.approx(12.5)
    assert summary[0]["recommendation"] == "learn_suppress_or_cost"
