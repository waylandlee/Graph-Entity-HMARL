import numpy as np

from cage4_eahmarl.envs.entity_interface import (
    AgentEntity,
    EntityObservation,
    HostEntity,
    SubnetEntity,
    TrafficEdgeEntity,
)
from cage4_eahmarl.envs.graph_builder import build_subnet_graph
from cage4_eahmarl.envs.hetero_risk import top_relation_explanations
from cage4_eahmarl.envs.observation_schema import build_observation_schema
from cage4_eahmarl.envs.preferences import build_static_preference


def _entity_observation() -> EntityObservation:
    zones = ["restricted_zone_a_subnet", "office_network_subnet"]
    return EntityObservation(
        agent=AgentEntity(
            agent_id="blue_agent_0",
            responsible_subnets=["restricted_zone_a_subnet"],
            mission_phase=1,
            message_bits=[1, 0, 0],
        ),
        subnets=[
            SubnetEntity(
                subnet_id="restricted_zone_a_subnet",
                owned_by_agent=True,
                is_blocked_vector=[1, 0],
                comms_policy_vector=[1, 1],
                mission_priority=0.9,
            ),
            SubnetEntity(
                subnet_id="office_network_subnet",
                owned_by_agent=False,
                is_blocked_vector=[0, 0],
                comms_policy_vector=[0, 1],
                mission_priority=0.4,
            ),
        ],
        hosts=[
            HostEntity(
                host_id="restricted_zone_a_subnet_user_host_0",
                subnet_id="restricted_zone_a_subnet",
                exists=True,
                malicious_process_alert=True,
                network_connection_alert=False,
            )
        ],
        traffic_edges=[
            TrafficEdgeEntity(
                src_subnet="restricted_zone_a_subnet",
                dst_subnet="office_network_subnet",
                intended_allowed=True,
                currently_blocked=True,
                mission_critical=True,
            )
        ],
        preference=build_static_preference("blue_agent_0", 1, zones),
        schema=build_observation_schema("blue_agent_0"),
    )


def test_static_graph_removes_dynamic_state_but_keeps_mission_topology():
    entity = _entity_observation()
    dynamic = build_subnet_graph(entity, graph_mode="dynamic")
    static = build_subnet_graph(entity, graph_mode="static")

    assert dynamic.node_features[0, 2] > 0.0
    assert dynamic.node_features[0, 3] > 0.0
    assert dynamic.node_features[0, 4] > 0.0
    np.testing.assert_array_equal(dynamic.edge_index, static.edge_index)
    assert static.node_features[0, 2] == 0.0
    assert static.node_features[0, 3] == 0.0
    assert static.node_features[0, 4] == 0.0
    assert static.edge_features[0, 0] == 1.0
    assert static.edge_features[0, 1] == 0.0
    assert static.edge_features[0, 2] == 1.0


def test_entity_lite_graph_uses_subnet_nodes_without_communication_edges():
    entity = _entity_observation()
    graph = build_subnet_graph(entity, graph_mode="entity_lite")

    assert graph.edge_ids == [
        ("restricted_zone_a_subnet", "restricted_zone_a_subnet"),
        ("office_network_subnet", "office_network_subnet"),
    ]
    np.testing.assert_array_equal(graph.edge_index, np.asarray([[0, 1], [0, 1]], dtype=np.int64))
    assert graph.node_features[0, 4] == 0.0
    assert graph.agent_context["graph_mode"] == "entity_lite"


def test_hetero_entity_graph_uses_host_subnet_agent_and_mission_nodes():
    entity = _entity_observation()
    graph = build_subnet_graph(entity, graph_mode="hetero_entity")

    assert "subnet:restricted_zone_a_subnet" in graph.node_ids
    assert "host:restricted_zone_a_subnet_user_host_0" in graph.node_ids
    assert "agent:blue_agent_0" in graph.node_ids
    assert "mission:phase_1" in graph.node_ids
    assert graph.agent_context["graph_mode"] == "hetero_entity"
    assert graph.agent_context["node_type_counts"] == {
        "subnet": 2,
        "host": 1,
        "agent": 1,
        "mission": 1,
    }
    assert graph.node_features.shape[1] == 5
    assert graph.edge_features.shape[1] == 3
    assert (
        "host:restricted_zone_a_subnet_user_host_0",
        "subnet:restricted_zone_a_subnet",
    ) in graph.edge_ids
    assert (
        "agent:blue_agent_0",
        "subnet:restricted_zone_a_subnet",
    ) in graph.edge_ids


def test_hetero_host_subnet_graph_omits_agent_and_mission_nodes():
    entity = _entity_observation()
    graph = build_subnet_graph(entity, graph_mode="hetero_host_subnet")

    assert "subnet:restricted_zone_a_subnet" in graph.node_ids
    assert "host:restricted_zone_a_subnet_user_host_0" in graph.node_ids
    assert not any(node_id.startswith("agent:") for node_id in graph.node_ids)
    assert not any(node_id.startswith("mission:") for node_id in graph.node_ids)
    assert graph.agent_context["graph_mode"] == "hetero_host_subnet"
    assert graph.agent_context["node_type_counts"] == {
        "subnet": 2,
        "host": 1,
        "agent": 0,
        "mission": 0,
    }


def test_hetero_host_subnet_agent_and_mission_variants_are_separable():
    entity = _entity_observation()
    agent_graph = build_subnet_graph(entity, graph_mode="hetero_host_subnet_agent")
    mission_graph = build_subnet_graph(entity, graph_mode="hetero_host_subnet_mission")

    assert "agent:blue_agent_0" in agent_graph.node_ids
    assert not any(node_id.startswith("mission:") for node_id in agent_graph.node_ids)
    assert agent_graph.agent_context["node_type_counts"]["agent"] == 1
    assert agent_graph.agent_context["node_type_counts"]["mission"] == 0
    assert ("agent:blue_agent_0", "subnet:restricted_zone_a_subnet") in agent_graph.edge_ids

    assert "mission:phase_1" in mission_graph.node_ids
    assert not any(node_id.startswith("agent:") for node_id in mission_graph.node_ids)
    assert mission_graph.agent_context["node_type_counts"]["agent"] == 0
    assert mission_graph.agent_context["node_type_counts"]["mission"] == 1
    assert ("mission:phase_1", "subnet:restricted_zone_a_subnet") in mission_graph.edge_ids


def test_hetero_entity_v2_exposes_relation_metadata_for_audit():
    entity = _entity_observation()
    graph = build_subnet_graph(entity, graph_mode="hetero_entity_v2")
    context = graph.agent_context

    assert context["schema_version"] == "v2"
    assert context["relation_mask"] == {
        "self": True,
        "host_subnet": True,
        "subnet_traffic": True,
        "agent_subnet": True,
        "mission_subnet": True,
    }
    assert context["disabled_relation_types"] == []
    assert context["node_type_by_id"]["host:restricted_zone_a_subnet_user_host_0"] == "host"
    assert context["node_metadata_by_id"]["subnet:restricted_zone_a_subnet"]["mission_priority"] == 0.9
    assert context["host_to_subnet"]["restricted_zone_a_subnet_user_host_0"]["subnet_id"] == "restricted_zone_a_subnet"
    assert context["subnet_mission_priority"]["restricted_zone_a_subnet"] == 0.9
    assert context["relation_type_counts"]["host_subnet"] == 2
    assert context["relation_type_counts"]["subnet_traffic"] == 1
    assert "host_subnet" in context["edge_relation_types"]
    assert context["edge_type_by_id"]["host:restricted_zone_a_subnet_user_host_0->subnet:restricted_zone_a_subnet"] == ["host_subnet"]
    assert context["action_target_hints"]["traffic_targets"] == [
        "restricted_zone_a_subnet->office_network_subnet"
    ]
    assert context["action_target_hints"]["traffic_action_targets"] == [
        "office_network_subnet->restricted_zone_a_subnet"
    ]
    assert context["traffic_relations"] == [
        {
            "src_subnet": "restricted_zone_a_subnet",
            "dst_subnet": "office_network_subnet",
            "active": True,
            "intended_allowed": True,
            "currently_blocked": True,
            "mission_critical": True,
            "src_priority": 0.9,
            "dst_priority": 0.4,
        }
    ]


def test_hetero_entity_v2_relation_masks_remove_only_selected_relations():
    entity = _entity_observation()
    full = build_subnet_graph(entity, graph_mode="hetero_entity_v2")
    no_host = build_subnet_graph(entity, graph_mode="hetero_entity_v2_no_host")
    no_traffic = build_subnet_graph(entity, graph_mode="hetero_entity_v2_no_traffic")
    subnet_only = build_subnet_graph(entity, graph_mode="hetero_entity_v2_subnet_only")

    assert full.agent_context["node_type_counts"]["host"] == 1
    assert no_host.agent_context["node_type_counts"]["host"] == 0
    assert no_host.agent_context["relation_mask"]["host_subnet"] is False
    assert no_host.agent_context["host_to_subnet"]["restricted_zone_a_subnet_user_host_0"]["active"] is False
    assert not any(node_id.startswith("host:") for node_id in no_host.node_ids)
    assert "host_subnet" not in no_host.agent_context["edge_relation_types"]

    assert no_traffic.agent_context["relation_mask"]["subnet_traffic"] is False
    assert no_traffic.agent_context["traffic_relations"][0]["active"] is False
    assert "subnet_traffic" not in no_traffic.agent_context["edge_relation_types"]
    assert ("subnet:restricted_zone_a_subnet", "subnet:office_network_subnet") not in no_traffic.edge_ids

    assert subnet_only.agent_context["node_type_counts"] == {
        "agent": 0,
        "host": 0,
        "mission": 0,
        "subnet": 2,
    }
    assert subnet_only.agent_context["disabled_relation_types"] == [
        "agent_subnet",
        "host_subnet",
        "mission_subnet",
        "subnet_traffic",
    ]


def test_hetero_entity_v2_risk_explanations_rank_active_relations():
    entity = _entity_observation()
    graph = build_subnet_graph(entity, graph_mode="hetero_entity_v2")
    no_traffic = build_subnet_graph(entity, graph_mode="hetero_entity_v2_no_traffic")
    subnet_only = build_subnet_graph(entity, graph_mode="hetero_entity_v2_subnet_only")

    explanations = top_relation_explanations(graph.agent_context, limit=10)
    assert explanations[0]["relation_type"] == "subnet_traffic"
    assert "mission_critical_traffic" in explanations[0]["reasons"]
    assert any(item["relation_type"] == "host_subnet" for item in explanations)

    no_traffic_explanations = top_relation_explanations(no_traffic.agent_context, limit=10)
    assert not any(item["relation_type"] == "subnet_traffic" for item in no_traffic_explanations)
    assert top_relation_explanations(subnet_only.agent_context) == []
