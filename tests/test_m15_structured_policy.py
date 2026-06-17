import torch

from cage4_eahmarl.agents.m15_heuristic import M15HeuristicBaseline
from cage4_eahmarl.envs.action_catalog import StructuredAction
from cage4_eahmarl.envs.entity_interface import (
    AgentEntity,
    EntityObservation,
    HostEntity,
    SubnetEntity,
)
from cage4_eahmarl.envs.preferences import build_preference
from cage4_eahmarl.models.m15_structured_policy import (
    ACTION_TYPES,
    CANDIDATE_FEATURE_DIM,
    CONTEXT_DIM,
    GRAPH_FEATURE_DIM,
    M15StructuredGraphActionPolicy,
    build_m15_candidate_tensors,
)
from scripts.train_m15_structured_ppo import (
    _action_type_prior_bias,
    _aggregate_extra,
    _bc_supervised_loss,
    _bc_target_positions,
    _candidate_position_for_index,
    _heuristic_prior_bias,
    _matches_heuristic_decision,
)


def _graph():
    return {
        "node_features": [
            [0.0, 1.0, 0.9, 0.0, 1.0],
            [0.33, 1.0, 1.0, 1.0, 0.0],
            [0.0, 1.0, 0.3, 0.0, 0.0],
        ],
        "edge_features": [
            [0.0, 0.0, 0.0],
            [0.5, 1.0, 1.0],
        ],
        "node_ids": ["subnet:critical_zone", "host:h0", "subnet:source_zone"],
        "edge_ids": [
            ["subnet:critical_zone", "subnet:critical_zone"],
            ["subnet:source_zone", "subnet:critical_zone"],
        ],
        "agent_context": {"mission_phase": 1, "message_sum": 2},
    }


def _context_graph():
    graph = _graph()
    graph["agent_context"] = {
        **graph["agent_context"],
        "host_to_subnet": {
            "h0": {
                "subnet_id": "critical_zone",
                "malicious_process_alert": True,
                "network_connection_alert": False,
            }
        },
        "subnet_mission_priority": {"critical_zone": 1.0, "source_zone": 0.2},
        "agent_responsible_subnets": ["critical_zone"],
        "traffic_relations": [
            {
                "src_subnet": "source_zone",
                "dst_subnet": "critical_zone",
                "intended_allowed": True,
                "currently_blocked": True,
                "mission_critical": True,
            }
        ],
    }
    return graph


def test_m15_candidate_tensors_cover_node_edge_and_global_actions():
    candidates = [
        StructuredAction("blue_agent_0", 0, "Analyse h0", "Analyse", "host", "h0"),
        StructuredAction(
            "blue_agent_0",
            1,
            "AllowTrafficZone critical_zone <- source_zone",
            "AllowTrafficZone",
            "traffic_edge",
            "source_zone->critical_zone",
            "source_zone",
            "critical_zone",
        ),
        StructuredAction("blue_agent_0", 2, "Monitor", "Monitor"),
    ]

    candidate_features, graph_features = build_m15_candidate_tensors(_graph(), candidates)

    assert candidate_features.shape == (3, CANDIDATE_FEATURE_DIM)
    assert graph_features.shape == (GRAPH_FEATURE_DIM,)
    assert float(candidate_features[0].abs().sum()) > 0.0
    assert float(candidate_features[1].abs().sum()) > 0.0
    assert float(candidate_features[2].abs().sum()) > 0.0


def test_m15_candidate_tensors_include_minimal_context_features():
    candidates = [
        StructuredAction("blue_agent_0", 0, "Analyse h0", "Analyse", "host", "h0"),
        StructuredAction(
            "blue_agent_0",
            1,
            "AllowTrafficZone critical_zone <- source_zone",
            "AllowTrafficZone",
            "traffic_edge",
            "source_zone->critical_zone",
            "source_zone",
            "critical_zone",
        ),
    ]

    candidate_features, _ = build_m15_candidate_tensors(_context_graph(), candidates)
    context_start = 4 * 5 + 2 * 3
    host_context = candidate_features[0, context_start : context_start + CONTEXT_DIM]
    traffic_context = candidate_features[1, context_start : context_start + CONTEXT_DIM]

    assert host_context.tolist()[:5] == [0.5, 1.0, 0.0, 1.0, 1.0]
    assert traffic_context.tolist()[5:] == [1.0, 1.0, 1.0, 1.0, 0.0]


def test_m15_policy_forward_supports_variable_candidate_count():
    policy = M15StructuredGraphActionPolicy(hidden_dim=16)
    candidates = [
        StructuredAction("blue_agent_0", 0, "Analyse h0", "Analyse", "host", "h0"),
        StructuredAction("blue_agent_0", 2, "Monitor", "Monitor"),
    ]
    candidate_features, graph_features = build_m15_candidate_tensors(_graph(), candidates)

    logits, value = policy(candidate_features, graph_features)

    assert logits.shape == (2,)
    assert value.shape == torch.Size([])
    assert torch.isfinite(logits).all()
    assert torch.isfinite(value)


def test_m15_policy_action_type_head_returns_one_logit_per_type():
    policy = M15StructuredGraphActionPolicy(hidden_dim=16)
    candidates = [
        StructuredAction("blue_agent_0", 0, "Analyse h0", "Analyse", "host", "h0"),
    ]
    _, graph_features = build_m15_candidate_tensors(_graph(), candidates)

    type_logits = policy.action_type_logits(graph_features)

    assert type_logits.shape == (len(ACTION_TYPES),)
    assert torch.isfinite(type_logits).all()


def test_m15_heuristic_prior_bias_marks_heuristic_candidate():
    class EnvStub:
        def action_mask(self, agent):
            return [True, True]

    class Args:
        preference_mode = "static"
        heuristic_prior_coef = 3.0

    catalog = type(
        "CatalogStub",
        (),
        {
            "find_index": lambda self, agent, action_type=None, target_entity=None, **kwargs: (
                0 if action_type == "Analyse" and target_entity == "h0" else None
            ),
            "for_action": lambda self, agent, index: candidates[int(index)],
        },
    )()
    candidates = [
        StructuredAction("blue_agent_0", 0, "Analyse h0", "Analyse", "host", "h0"),
        StructuredAction("blue_agent_0", 1, "Monitor", "Monitor"),
    ]
    entity = EntityObservation(
        agent=AgentEntity("blue_agent_0", ["zone"], 1, []),
        subnets=[SubnetEntity("zone", True, [], [], 1.0)],
        hosts=[HostEntity("h0", "zone", True, False, False)],
        traffic_edges=[],
        preference=build_preference("blue_agent_0", 1, ["zone"], mode="static"),
        schema=None,
    )
    heuristic = M15HeuristicBaseline()
    # Bypass env observation parsing for this unit test; the bias helper only
    # needs a deterministic heuristic index.
    heuristic._choose_action = lambda agent, entity_obs, catalog, action_mask: (0, heuristic._decision(catalog, agent, 0, "round_robin_analyse"))
    heuristic.act = lambda agent, obs, env, catalog, action_mask, preference_mode="static": 0

    bias = _heuristic_prior_bias(
        heuristic,
        EnvStub(),
        "blue_agent_0",
        entity,
        catalog,
        candidates,
        Args(),
        device=torch.device("cpu"),
    )

    assert bias.tolist() == [3.0, 0.0]


def test_m15_aggregate_extra_reports_policy_heuristic_divergence():
    aggregate = _aggregate_extra(
        [
            {
                "selected_head_distribution": {"node": 3},
                "selected_action_type_distribution": {"Analyse": 2, "Remove": 1},
                "candidate_head_distribution": {"node": 30, "edge": 10},
                "heuristic_prior_reason_distribution": {"round_robin_analyse": 2, "reactive_remove_alert": 1},
                "selected_missing_node_target_count": 0,
                "selected_missing_edge_target_count": 1,
                "heuristic_prior_match_count": 2,
                "heuristic_prior_decision_count": 3,
            },
            {
                "selected_head_distribution": {"edge": 1},
                "selected_action_type_distribution": {"BlockTrafficZone": 1},
                "candidate_head_distribution": {"node": 10, "edge": 5},
                "heuristic_prior_reason_distribution": {"traffic_policy_prior": 1},
                "selected_missing_node_target_count": 1,
                "selected_missing_edge_target_count": 0,
                "heuristic_prior_match_count": 1,
                "heuristic_prior_decision_count": 1,
            },
        ]
    )

    assert aggregate["heuristic_prior_match_count"] == 3
    assert aggregate["heuristic_prior_decision_count"] == 4
    assert aggregate["heuristic_prior_match_rate"] == 0.75
    assert aggregate["policy_vs_heuristic_action_divergence_rate"] == 0.25


def test_m15_matches_heuristic_decision_uses_structured_target_fields():
    action = StructuredAction(
        "blue_agent_0",
        1,
        "BlockTrafficZone public <- restricted",
        "BlockTrafficZone",
        "traffic_edge",
        "restricted->public",
        "restricted",
        "public",
    )
    matching = type(
        "Decision",
        (),
        {
            "action_type": "BlockTrafficZone",
            "target_entity": "restricted->public",
            "source_zone": "restricted",
            "target_zone": "public",
        },
    )()
    different_target = type(
        "Decision",
        (),
        {
            "action_type": "BlockTrafficZone",
            "target_entity": "public->restricted",
            "source_zone": "public",
            "target_zone": "restricted",
        },
    )()

    assert _matches_heuristic_decision(action, matching)
    assert not _matches_heuristic_decision(action, different_target)
    assert not _matches_heuristic_decision(action, None)


def test_m15_candidate_position_for_index_returns_matching_position():
    candidates = [
        StructuredAction("blue_agent_0", 3, "Monitor", "Monitor"),
        StructuredAction("blue_agent_0", 7, "Analyse h0", "Analyse", "host", "h0"),
    ]

    assert _candidate_position_for_index(candidates, 7) == 1
    assert _candidate_position_for_index(candidates, 99) is None


def test_m15_bc_action_type_target_positions_group_matching_actions():
    candidates = [
        StructuredAction("blue_agent_0", 1, "Analyse h0", "Analyse", "host", "h0"),
        StructuredAction("blue_agent_0", 2, "Analyse h1", "Analyse", "host", "h1"),
        StructuredAction("blue_agent_0", 3, "Remove h0", "Remove", "host", "h0"),
    ]

    assert _bc_target_positions(candidates, 1, "exact_action") == (1,)
    assert _bc_target_positions(candidates, 1, "action_type") == (0, 1)


def test_m15_bc_supervised_loss_accepts_soft_target_set():
    logits = torch.tensor([0.0, 2.0, -4.0])
    soft_loss = _bc_supervised_loss(logits, (0, 1))
    exact_loss = _bc_supervised_loss(logits, (1,))

    assert torch.isfinite(soft_loss)
    assert soft_loss < exact_loss


def test_m15_action_type_prior_bias_maps_type_probabilities_to_candidates():
    class PolicyStub:
        def action_type_logits(self, graph_features):
            logits = torch.full((len(ACTION_TYPES),), -10.0)
            logits[ACTION_TYPES.index("Remove")] = 10.0
            return logits

    class Args:
        action_type_prior_coef = 2.0

    candidates = [
        StructuredAction("blue_agent_0", 1, "Analyse h0", "Analyse", "host", "h0"),
        StructuredAction("blue_agent_0", 2, "Remove h0", "Remove", "host", "h0"),
    ]

    bias = _action_type_prior_bias(PolicyStub(), torch.zeros(GRAPH_FEATURE_DIM), candidates, Args())

    assert bias[1] > 1.9
    assert bias[0] < 0.1
