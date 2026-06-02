import pytest

from cage4_eahmarl.envs.action_catalog import ActionCatalog, StructuredAction
from cage4_eahmarl.envs.preferences import (
    apply_preference_action_mask,
    build_preference,
    build_static_preference,
    preference_action_penalties,
    relation_action_penalties,
    preference_vector,
)


def test_mission_phase_a_priority():
    pref = build_static_preference("blue_agent_0", 1, ["restricted_zone_a_subnet", "office_network_subnet"])
    assert pref.zone_priority["restricted_zone_a_subnet"] > pref.zone_priority["office_network_subnet"]


def test_mission_phase_b_priority():
    pref = build_static_preference("blue_agent_1", 2, ["restricted_zone_b_subnet", "office_network_subnet"])
    assert pref.zone_priority["restricted_zone_b_subnet"] > pref.zone_priority["office_network_subnet"]


def test_history_preference_changes_authority_and_aggressiveness():
    static = build_preference("blue_agent_0", 1, ["restricted_zone_a_subnet"], mode="static")
    history = build_preference(
        "blue_agent_0",
        1,
        ["restricted_zone_a_subnet"],
        mode="history",
        recent_conflict_count=4,
        recent_conflict_types={"firewall_contradiction": 2, "restore_overload": 2},
    )
    assert history.response_aggressiveness < static.response_aggressiveness
    assert history.business_disruption_tolerance < static.business_disruption_tolerance
    assert history.action_authority["BlockTrafficZone"] is False
    assert history.action_authority["Restore"] is False
    assert history.traffic_control_tolerance < static.traffic_control_tolerance
    assert history.recent_traffic_conflict_count == 2
    assert history.recent_restore_overload_count == 2


def test_history_legacy_keeps_current_mode_available():
    legacy = build_preference(
        "blue_agent_0",
        1,
        ["restricted_zone_a_subnet"],
        mode="history_legacy",
        recent_conflict_types={"mission_critical_block": 1},
    )
    scoring = build_preference(
        "blue_agent_0",
        1,
        ["restricted_zone_a_subnet"],
        mode="history",
        recent_conflict_types={"mission_critical_block": 1},
    )
    assert scoring.critical_block_tolerance <= legacy.critical_block_tolerance


def test_preference_vector_is_stable_length():
    pref = build_preference("blue_agent_0", 1, ["restricted_zone_a_subnet"], mode="history", critical_alert_count=3)
    vector = preference_vector(pref)
    assert len(vector) == 10
    assert vector[0] == 1.0
    assert vector[5] == 0.3


def test_critical_alert_does_not_increase_critical_block_tolerance():
    base = build_preference("blue_agent_0", 1, ["restricted_zone_a_subnet"], mode="history")
    alerted = build_preference(
        "blue_agent_0",
        1,
        ["restricted_zone_a_subnet"],
        mode="history",
        critical_alert_count=3,
    )
    assert alerted.critical_block_tolerance <= base.critical_block_tolerance


def test_history_preference_action_mask_blocks_critical_traffic_action():
    catalog = ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction(
                    "blue_agent_0",
                    1,
                    "BlockTrafficZone restricted_zone_a_subnet <- public_access_zone_subnet",
                    "BlockTrafficZone",
                    "traffic_edge",
                    "public_access_zone_subnet->restricted_zone_a_subnet",
                    "public_access_zone_subnet",
                    "restricted_zone_a_subnet",
                ),
                StructuredAction(
                    "blue_agent_0",
                    2,
                    "AllowTrafficZone restricted_zone_a_subnet <- public_access_zone_subnet",
                    "AllowTrafficZone",
                    "traffic_edge",
                    "public_access_zone_subnet->restricted_zone_a_subnet",
                    "public_access_zone_subnet",
                    "restricted_zone_a_subnet",
                ),
            ]
        }
    )
    current = build_preference("blue_agent_0", 1, ["restricted_zone_a_subnet"], mode="history_legacy")
    scoring = build_preference("blue_agent_0", 1, ["restricted_zone_a_subnet"], mode="history")
    assert apply_preference_action_mask(catalog, "blue_agent_0", [True, True, True], current)[1] is True
    assert apply_preference_action_mask(catalog, "blue_agent_0", [True, True, True], scoring)[1] is False
    assert apply_preference_action_mask(catalog, "blue_agent_0", [True, True, True], scoring)[2] is True


def test_history_soft_penalty_keeps_action_available_but_penalized():
    catalog = ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction(
                    "blue_agent_0",
                    1,
                    "BlockTrafficZone restricted_zone_a_subnet <- public_access_zone_subnet",
                    "BlockTrafficZone",
                    "traffic_edge",
                    "public_access_zone_subnet->restricted_zone_a_subnet",
                    "public_access_zone_subnet",
                    "restricted_zone_a_subnet",
                ),
            ]
        }
    )
    pref = build_preference("blue_agent_0", 1, ["restricted_zone_a_subnet"], mode="history_soft")
    assert pref.traffic_guard_mode == "soft"
    assert apply_preference_action_mask(catalog, "blue_agent_0", [True, True], pref)[1] is True
    penalties, penalized = preference_action_penalties(catalog, "blue_agent_0", [True, True], pref)
    assert penalties[1] == pytest.approx(5.0)
    assert penalized[0]["reason"] == "critical_block_soft_penalty"
    assert penalized[0]["zone_priority"] == pytest.approx(1.0)


def test_history_soft_penalty_marks_medium_priority_block_with_graded_cost():
    catalog = ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction(
                    "blue_agent_0",
                    1,
                    "BlockTrafficZone restricted_zone_a_subnet <- public_access_zone_subnet",
                    "BlockTrafficZone",
                    "traffic_edge",
                    "public_access_zone_subnet->restricted_zone_a_subnet",
                    "public_access_zone_subnet",
                    "restricted_zone_a_subnet",
                ),
            ]
        }
    )
    pref = build_preference("blue_agent_0", 0, ["restricted_zone_a_subnet"], mode="history_soft")

    penalties, penalized = preference_action_penalties(catalog, "blue_agent_0", [True, True], pref)

    assert penalties[1] == pytest.approx(1.9125)
    assert penalized[0]["reason"] == "traffic_disruption_soft_penalty"
    assert penalized[0]["zone_priority"] == pytest.approx(0.65)
    assert penalized[0]["critical_block_tolerance"] == pytest.approx(0.25)


def test_history_soft_penalty_ignores_low_priority_traffic_actions():
    catalog = ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction(
                    "blue_agent_0",
                    1,
                    "BlockTrafficZone public_access_zone_subnet <- office_network_subnet",
                    "BlockTrafficZone",
                    "traffic_edge",
                    "office_network_subnet->public_access_zone_subnet",
                    "office_network_subnet",
                    "public_access_zone_subnet",
                ),
            ]
        }
    )
    pref = build_preference("blue_agent_0", 0, ["public_access_zone_subnet"], mode="history_soft")

    penalties, penalized = preference_action_penalties(catalog, "blue_agent_0", [True, True], pref)

    assert penalties == [0.0, 0.0]
    assert penalized == []


def test_hard_guard_and_soft_penalty_semantics_do_not_overlap():
    catalog = ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction(
                    "blue_agent_0",
                    1,
                    "BlockTrafficZone restricted_zone_a_subnet <- public_access_zone_subnet",
                    "BlockTrafficZone",
                    "traffic_edge",
                    "public_access_zone_subnet->restricted_zone_a_subnet",
                    "public_access_zone_subnet",
                    "restricted_zone_a_subnet",
                ),
            ]
        }
    )
    hard = build_preference("blue_agent_0", 1, ["restricted_zone_a_subnet"], mode="history")
    soft = build_preference("blue_agent_0", 1, ["restricted_zone_a_subnet"], mode="history_soft")

    assert apply_preference_action_mask(catalog, "blue_agent_0", [True, True], hard)[1] is False
    assert apply_preference_action_mask(catalog, "blue_agent_0", [True, True], soft)[1] is True
    hard_penalties, hard_penalized = preference_action_penalties(catalog, "blue_agent_0", [True, True], hard)
    soft_penalties, soft_penalized = preference_action_penalties(catalog, "blue_agent_0", [True, True], soft)
    assert hard_penalties == [0.0, 0.0]
    assert hard_penalized == []
    assert soft_penalties[1] > 0.0
    assert soft_penalized


def test_history_soft_does_not_inherit_traffic_authority_hard_blocks():
    catalog = ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction(
                    "blue_agent_0",
                    1,
                    "BlockTrafficZone restricted_zone_a_subnet <- public_access_zone_subnet",
                    "BlockTrafficZone",
                    "traffic_edge",
                    "public_access_zone_subnet->restricted_zone_a_subnet",
                    "public_access_zone_subnet",
                    "restricted_zone_a_subnet",
                ),
                StructuredAction(
                    "blue_agent_0",
                    2,
                    "AllowTrafficZone restricted_zone_a_subnet <- public_access_zone_subnet",
                    "AllowTrafficZone",
                    "traffic_edge",
                    "public_access_zone_subnet->restricted_zone_a_subnet",
                    "public_access_zone_subnet",
                    "restricted_zone_a_subnet",
                ),
            ]
        }
    )
    conflicts = {"firewall_contradiction": 3}
    hard = build_preference("blue_agent_0", 1, ["restricted_zone_a_subnet"], mode="history", recent_conflict_types=conflicts)
    soft = build_preference(
        "blue_agent_0",
        1,
        ["restricted_zone_a_subnet"],
        mode="history_soft",
        recent_conflict_types=conflicts,
    )

    hard_mask = apply_preference_action_mask(catalog, "blue_agent_0", [True, True, True], hard)
    soft_mask = apply_preference_action_mask(catalog, "blue_agent_0", [True, True, True], soft)

    assert hard_mask[1] is False
    assert hard_mask[2] is False
    assert soft.action_authority["BlockTrafficZone"] is True
    assert soft.action_authority["AllowTrafficZone"] is True
    assert soft_mask[1] is True
    assert soft_mask[2] is True


def test_history_soft_penalizes_restore_when_no_critical_alerts():
    catalog = ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction(
                    "blue_agent_0",
                    1,
                    "Restore restricted_zone_a_subnet_server_host_0",
                    "Restore",
                    "host",
                    "restricted_zone_a_subnet_server_host_0",
                ),
            ]
        }
    )
    pref = build_preference("blue_agent_0", 1, ["restricted_zone_a_subnet"], mode="history_soft")

    penalties, penalized = preference_action_penalties(catalog, "blue_agent_0", [True, True], pref)

    assert penalties[1] == pytest.approx(1.0875)
    assert penalized[0]["reason"] == "restore_disruption_soft_penalty"
    assert penalized[0]["critical_alert_count"] == 0


def test_shifted_history_soft_preserves_soft_penalty_semantics():
    catalog = ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction(
                    "blue_agent_0",
                    1,
                    "BlockTrafficZone restricted_zone_b_subnet <- public_access_zone_subnet",
                    "BlockTrafficZone",
                    "traffic_edge",
                    "public_access_zone_subnet->restricted_zone_b_subnet",
                    "public_access_zone_subnet",
                    "restricted_zone_b_subnet",
                ),
            ]
        }
    )
    pref = build_preference(
        "blue_agent_0",
        1,
        ["restricted_zone_a_subnet", "restricted_zone_b_subnet"],
        mode="shifted_history_soft",
    )

    penalties, penalized = preference_action_penalties(catalog, "blue_agent_0", [True, True], pref)

    assert pref.mission_phase == 2
    assert pref.original_mission_phase == 1
    assert pref.traffic_guard_mode == "soft"
    assert apply_preference_action_mask(catalog, "blue_agent_0", [True, True], pref)[1] is True
    assert penalties[1] == pytest.approx(5.0)
    assert penalized[0]["reason"] == "critical_block_soft_penalty"
    assert penalized[0]["original_mission_phase"] == 1
    assert penalized[0]["shifted_mission_phase"] == 2


def test_history_soft_allows_restore_without_penalty_when_critical_alerts_exist():
    catalog = ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction(
                    "blue_agent_0",
                    1,
                    "Restore restricted_zone_a_subnet_server_host_0",
                    "Restore",
                    "host",
                    "restricted_zone_a_subnet_server_host_0",
                ),
            ]
        }
    )
    pref = build_preference(
        "blue_agent_0",
        1,
        ["restricted_zone_a_subnet"],
        mode="history_soft",
        critical_alert_count=2,
    )

    penalties, penalized = preference_action_penalties(catalog, "blue_agent_0", [True, True], pref)

    assert penalties == [0.0, 0.0]
    assert penalized == []


def test_relation_action_penalty_targets_hetero_mission_critical_blocks():
    catalog = ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction(
                    "blue_agent_0",
                    1,
                    "BlockTrafficZone restricted_zone_a_subnet <- public_access_zone_subnet",
                    "BlockTrafficZone",
                    "traffic_edge",
                    "public_access_zone_subnet->restricted_zone_a_subnet",
                    "public_access_zone_subnet",
                    "restricted_zone_a_subnet",
                ),
                StructuredAction(
                    "blue_agent_0",
                    2,
                    "AllowTrafficZone restricted_zone_a_subnet <- public_access_zone_subnet",
                    "AllowTrafficZone",
                    "traffic_edge",
                    "public_access_zone_subnet->restricted_zone_a_subnet",
                    "public_access_zone_subnet",
                    "restricted_zone_a_subnet",
                ),
            ]
        }
    )
    pref = build_preference("blue_agent_0", 1, ["restricted_zone_a_subnet"], mode="history_soft")
    graph_context = {
        "node_ids": ["subnet:public_access_zone_subnet", "subnet:restricted_zone_a_subnet"],
        "node_features": [[0.0, 0.0, 0.35, 0.0, 0.0], [0.0, 0.0, 1.0, 0.0, 0.0]],
        "edge_ids": [("subnet:public_access_zone_subnet", "subnet:restricted_zone_a_subnet")],
        "edge_features": [[0.50, 0.0, 0.0]],
        "agent_context": {"graph_mode": "hetero_entity"},
    }

    penalties, penalized = relation_action_penalties(
        catalog,
        "blue_agent_0",
        [True, True, True],
        pref,
        graph_context,
        relation_penalty=2.0,
    )

    assert penalties[0] == 0.0
    assert penalties[1] > 0.0
    assert penalties[2] == 0.0
    assert penalized[0]["reason"] == "relation_critical_block_penalty"
    assert penalized[0]["relation_type"] == "subnet_traffic"


def test_relation_action_penalty_ignores_non_hetero_graphs():
    catalog = ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction(
                    "blue_agent_0",
                    1,
                    "BlockTrafficZone restricted_zone_a_subnet <- public_access_zone_subnet",
                    "BlockTrafficZone",
                    "traffic_edge",
                    "public_access_zone_subnet->restricted_zone_a_subnet",
                    "public_access_zone_subnet",
                    "restricted_zone_a_subnet",
                ),
            ]
        }
    )
    pref = build_preference("blue_agent_0", 1, ["restricted_zone_a_subnet"], mode="history_soft")
    graph_context = {
        "edge_ids": [("public_access_zone_subnet", "restricted_zone_a_subnet")],
        "edge_features": [[1.0, 0.0, 1.0]],
        "agent_context": {"graph_mode": "dynamic"},
    }

    penalties, penalized = relation_action_penalties(
        catalog,
        "blue_agent_0",
        [True, True],
        pref,
        graph_context,
        relation_penalty=2.0,
    )

    assert penalties == [0.0, 0.0]
    assert penalized == []


def test_topk_is_mediator_mode_not_preference_mode():
    hard = build_preference("blue_agent_0", 1, ["restricted_zone_a_subnet"], mode="history")
    soft = build_preference("blue_agent_0", 1, ["restricted_zone_a_subnet"], mode="history_soft")
    assert hard.traffic_guard_mode == "hard"
    assert soft.traffic_guard_mode == "soft"
    with pytest.raises(ValueError):
        build_preference("blue_agent_0", 1, ["restricted_zone_a_subnet"], mode="topk")
