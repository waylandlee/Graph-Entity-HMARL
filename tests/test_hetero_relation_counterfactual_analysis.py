from __future__ import annotations

import sys
from pathlib import Path


PROJECT_ROOT = Path("/home/waylandlee/research-proposal/cage4-eahmarl")
sys.path.insert(0, str(PROJECT_ROOT / "scripts"))

from analyze_hetero_relation_counterfactual import action_change_rows, aggregate_changes  # noqa: E402


def _action(action_type: str, label: str | None = None, **kwargs):
    return {
        "action_type": action_type,
        "label": label or action_type,
        "source_zone": kwargs.get("source_zone"),
        "target_zone": kwargs.get("target_zone"),
    }


def _base_row():
    return {
        "source_run": "run_a",
        "episode": 0,
        "step": 0,
        "agent": "blue_agent_0",
        "baseline_graph_mode": "hetero_entity_v2",
        "graph_mode": "hetero_entity_v2",
        "intent_changed": False,
        "action_changed": False,
        "baseline_intent": "Stabilize",
        "selected_intent": "Stabilize",
        "baseline_action": _action("Monitor"),
        "selected_action": _action("Monitor"),
        "relation_explanations": [
            {"relation_type": "agent_subnet", "score": 1.0, "reasons": ["agent_responsibility"]},
            {"relation_type": "mission_subnet", "score": 0.8, "reasons": ["mission_priority_relation"]},
        ],
        "graph_context": {
            "relation_type_counts": {"agent_subnet": 2, "mission_subnet": 2, "host_subnet": 4, "subnet_traffic": 1},
            "traffic_relations": [
                {
                    "src_subnet": "a",
                    "dst_subnet": "b",
                    "intended_allowed": True,
                    "mission_critical": False,
                }
            ],
        },
    }


def test_action_change_rows_pairs_full_explanations_with_masked_rows():
    masked = {
        **_base_row(),
        "graph_mode": "hetero_entity_v2_no_agent",
        "action_changed": True,
        "selected_action": _action("Sleep"),
        "graph_context": {"disabled_relation_types": ["agent_subnet"]},
        "relation_explanations": [],
    }

    changes = action_change_rows([_base_row(), masked])

    assert len(changes) == 1
    assert changes[0]["removed_relations"] == ["agent_subnet"]
    assert changes[0]["explanation_support"] == "top"
    assert changes[0]["dangerous_traffic_selected"] is False
    assert "agent_subnet" in changes[0]["baseline_top_explanations"]


def test_action_change_summary_flags_dangerous_traffic_selection():
    masked = {
        **_base_row(),
        "graph_mode": "hetero_entity_v2_no_mission",
        "action_changed": True,
        "selected_action": _action("BlockTrafficZone", "BlockTrafficZone b <- a", source_zone="a", target_zone="b"),
        "graph_context": {"disabled_relation_types": ["mission_subnet"]},
        "relation_explanations": [],
    }

    changes = action_change_rows([_base_row(), masked])
    summary = aggregate_changes(changes)

    assert changes[0]["dangerous_traffic_selected"] is True
    assert changes[0]["traffic_risk_reason"] == "blocks_intended_allowed_relation"
    assert summary[0]["dangerous_traffic_selected"] == 1
