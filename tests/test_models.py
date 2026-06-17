import importlib.util
from collections import Counter
from pathlib import Path

import numpy as np
import pytest
import torch

from cage4_eahmarl.models.flat_policy import FlatActorCritic
from cage4_eahmarl.models.graph_encoders import SafetyAwareRelationGraphEncoder
from cage4_eahmarl.models.hierarchical_policy import (
    GraphHierarchicalActorCritic,
    HierarchicalActorCritic,
    INTENTS,
    PREFERENCE_DIM,
)
from cage4_eahmarl.training.ppo import MaskedCategorical, action_preference_loss
from cage4_eahmarl.training.relation_intent_gate import apply_relation_intent_gate, relation_intent_gate
from cage4_eahmarl.training.rollout import RolloutBuffer, Transition


PROJECT_ROOT = Path("/home/waylandlee/research-proposal/cage4-eahmarl")


def _train_module():
    script_path = PROJECT_ROOT / "scripts" / "train.py"
    spec = importlib.util.spec_from_file_location("train_for_model_tests", script_path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_flat_policy_forward_and_masked_sample():
    policy = FlatActorCritic(obs_dim=10, action_dim=4)
    logits, values = policy(torch.zeros(2, 10))
    assert logits.shape == (2, 4)
    assert values.shape == (2,)
    dist = MaskedCategorical(logits[0], torch.tensor([True, False, True, False]))
    assert int(dist.sample()) in {0, 2}


def test_hierarchical_policy_forward():
    policy = HierarchicalActorCritic(obs_dim=10, action_dim=5)
    intent_one_hot = torch.nn.functional.one_hot(torch.tensor([0]), num_classes=len(INTENTS)).float()
    intent_logits, action_logits, values = policy(torch.zeros(1, 10), intent_one_hot)
    assert intent_logits.shape == (1, len(INTENTS))
    assert action_logits.shape == (1, 5)
    assert values.shape == (1,)


def test_personalized_hierarchical_policy_forward_and_checkpoint(tmp_path):
    agents = ["blue_agent_0", "blue_agent_1"]
    policy = HierarchicalActorCritic(obs_dim=10, action_dim=5, head_mode="personalized", agent_ids=agents)
    intent_one_hot = torch.nn.functional.one_hot(torch.tensor([0, 1]), num_classes=len(INTENTS)).float()
    preference = torch.zeros(2, PREFERENCE_DIM)
    intent_logits, action_logits, values = policy(
        torch.zeros(2, 10),
        intent_one_hot,
        preference_vector=preference,
        agent_ids=agents,
    )
    assert intent_logits.shape == (2, len(INTENTS))
    assert action_logits.shape == (2, 5)
    assert values.shape == (2,)

    checkpoint = tmp_path / "policy.pt"
    torch.save(
        {
            "algorithm": "hmarl",
            "obs_dim": 10,
            "action_dim": 5,
            "head_mode": "personalized",
            "agent_ids": agents,
            "state_dict": policy.state_dict(),
        },
        checkpoint,
    )
    loaded = HierarchicalActorCritic(obs_dim=10, action_dim=5, head_mode="personalized", agent_ids=agents)
    loaded.load_state_dict(torch.load(checkpoint, weights_only=True)["state_dict"])


def test_graph_hierarchical_policy_forward():
    policy = GraphHierarchicalActorCritic(obs_dim=10, action_dim=5)
    node = torch.zeros(2, 5)
    edge_index = torch.tensor([[0, 1], [1, 0]])
    edge = torch.zeros(2, 3)
    intent_one_hot = torch.nn.functional.one_hot(torch.tensor([0]), num_classes=len(INTENTS)).float()
    intent_logits, action_logits, values = policy(torch.zeros(1, 10), node, edge_index, edge, intent_one_hot)
    assert intent_logits.shape == (1, len(INTENTS))
    assert action_logits.shape == (1, 5)
    assert values.shape == (1,)


def test_graph_hierarchical_policy_keeps_critic_graph_out_of_actor_logits():
    policy = GraphHierarchicalActorCritic(obs_dim=10, action_dim=5, graph_dim=8, critic_graph_encoder="simple")
    with torch.no_grad():
        for parameter in policy.critic_graph_encoder.parameters():
            parameter.fill_(0.1)
        policy.critic.weight.zero_()
        policy.critic.bias.zero_()
        policy.critic.weight[:, -8:] = 1.0

    node = torch.zeros(2, 5)
    edge_index = torch.empty((2, 0), dtype=torch.long)
    edge = torch.empty((0, 3))
    critic_a = torch.zeros(2, 5)
    critic_b = torch.ones(2, 5)
    intent_one_hot = torch.nn.functional.one_hot(torch.tensor([0]), num_classes=len(INTENTS)).float()

    intent_a, action_a, value_a = policy(
        torch.zeros(1, 10),
        node,
        edge_index,
        edge,
        intent_one_hot,
        critic_node_features=critic_a,
        critic_edge_index=edge_index,
        critic_edge_features=edge,
    )
    intent_b, action_b, value_b = policy(
        torch.zeros(1, 10),
        node,
        edge_index,
        edge,
        intent_one_hot,
        critic_node_features=critic_b,
        critic_edge_index=edge_index,
        critic_edge_features=edge,
    )

    assert torch.allclose(intent_a, intent_b)
    assert torch.allclose(action_a, action_b)
    assert not torch.allclose(value_a, value_b)


def test_critic_graph_encoder_does_not_shift_actor_initialization():
    torch.manual_seed(123)
    baseline = GraphHierarchicalActorCritic(
        obs_dim=10,
        action_dim=5,
        graph_dim=8,
        head_mode="personalized",
        agent_ids=["blue_agent_0", "blue_agent_1"],
    )
    torch.manual_seed(123)
    critic_only = GraphHierarchicalActorCritic(
        obs_dim=10,
        action_dim=5,
        graph_dim=8,
        head_mode="personalized",
        agent_ids=["blue_agent_0", "blue_agent_1"],
        critic_graph_encoder="simple",
    )

    baseline_state = baseline.state_dict()
    critic_only_state = critic_only.state_dict()
    for name, expected in baseline_state.items():
        assert name in critic_only_state
        assert torch.allclose(expected, critic_only_state[name]), name


def test_graph_hierarchical_policy_returns_critic_aux_logits_from_critic_path():
    policy = GraphHierarchicalActorCritic(obs_dim=10, action_dim=5, graph_dim=8, critic_graph_encoder="simple")
    node = torch.zeros(2, 5)
    edge_index = torch.empty((2, 0), dtype=torch.long)
    edge = torch.empty((0, 3))
    intent_one_hot = torch.nn.functional.one_hot(torch.tensor([0]), num_classes=len(INTENTS)).float()

    _, _, _, details = policy(
        torch.zeros(1, 10),
        node,
        edge_index,
        edge,
        intent_one_hot,
        return_critic_details=True,
        critic_node_features=torch.ones(2, 5),
        critic_edge_index=edge_index,
        critic_edge_features=edge,
    )

    assert details["critic_aux_logits"].shape == (1, 3)


def test_graph_hierarchical_policy_can_add_learned_responsibility_router_logits():
    policy = GraphHierarchicalActorCritic(
        obs_dim=10,
        action_dim=5,
        responsibility_router_mode="learned",
        responsibility_router_alpha=0.5,
    )
    node = torch.zeros(2, 5)
    edge_index = torch.tensor([[0, 1], [1, 0]])
    edge = torch.zeros(2, 3)
    intent_one_hot = torch.nn.functional.one_hot(torch.tensor([0]), num_classes=len(INTENTS)).float()

    intent_logits, action_logits, values, details = policy(
        torch.zeros(1, 10),
        node,
        edge_index,
        edge,
        intent_one_hot,
        agent_ids="blue_agent_0",
        return_intent_details=True,
    )

    expected = details["base_intent_logits"] + 0.5 * details["router_logits"]
    assert torch.allclose(intent_logits, expected)
    assert action_logits.shape == (1, 5)
    assert values.shape == (1,)
    assert details["router_logits"].shape == (1, len(INTENTS))


def test_graph_hierarchical_policy_topology_router_uses_preference_context():
    policy = GraphHierarchicalActorCritic(
        obs_dim=10,
        action_dim=5,
        graph_dim=8,
        responsibility_router_mode="topology",
        responsibility_router_alpha=0.25,
    )
    node = torch.zeros(2, 5)
    edge_index = torch.tensor([[0, 1], [1, 0]])
    edge = torch.zeros(2, 3)
    intent_one_hot = torch.nn.functional.one_hot(torch.tensor([0]), num_classes=len(INTENTS)).float()
    preference = torch.zeros(1, PREFERENCE_DIM)

    intent_logits, _, _, details = policy(
        torch.zeros(1, 10),
        node,
        edge_index,
        edge,
        intent_one_hot,
        preference_vector=preference,
        agent_ids="blue_agent_0",
        return_intent_details=True,
    )

    expected = details["base_intent_logits"] + 0.25 * details["router_logits"]
    assert torch.allclose(intent_logits, expected)
    assert details["responsibility_router_mode"] == "topology"
    assert policy.responsibility_router.network[0].in_features == 128 + 8 + 16 + PREFERENCE_DIM
    assert details["router_logits"].shape == (1, len(INTENTS))


def test_responsibility_router_prior_loss_prefers_agent_responsibility_order():
    module = _train_module()
    aligned = torch.tensor([[6.0, 5.0, 2.0, 1.0, 3.0, 4.0]])
    reversed_logits = -aligned

    aligned_loss = module._responsibility_router_prior_loss(
        {"responsibility_router_mode": "learned", "router_logits": aligned},
        ["blue_agent_0"],
    )
    reversed_loss = module._responsibility_router_prior_loss(
        {"responsibility_router_mode": "learned", "router_logits": reversed_logits},
        ["blue_agent_0"],
    )

    assert aligned_loss < reversed_loss


def test_responsibility_router_prior_loss_supports_topology_router():
    module = _train_module()
    aligned = torch.tensor([[6.0, 5.0, 2.0, 1.0, 3.0, 4.0]])

    learned_loss = module._responsibility_router_prior_loss(
        {"responsibility_router_mode": "learned", "router_logits": aligned},
        ["blue_agent_0"],
    )
    topology_loss = module._responsibility_router_prior_loss(
        {"responsibility_router_mode": "topology", "router_logits": aligned},
        ["blue_agent_0"],
    )

    assert torch.allclose(topology_loss, learned_loss)


def test_graph_hierarchical_policy_forward_with_gat_encoder():
    policy = GraphHierarchicalActorCritic(obs_dim=10, action_dim=5, graph_encoder="gat", graph_heads=4, graph_rounds=2)
    node = torch.zeros(2, 5)
    edge_index = torch.tensor([[0, 1], [1, 0]])
    edge = torch.zeros(2, 3)
    intent_one_hot = torch.nn.functional.one_hot(torch.tensor([0]), num_classes=len(INTENTS)).float()
    intent_logits, action_logits, values = policy(torch.zeros(1, 10), node, edge_index, edge, intent_one_hot)
    assert intent_logits.shape == (1, len(INTENTS))
    assert action_logits.shape == (1, 5)
    assert values.shape == (1,)


def test_graph_hierarchical_policy_forward_with_relation_encoder():
    policy = GraphHierarchicalActorCritic(obs_dim=10, action_dim=5, graph_encoder="relation", graph_rounds=2)
    node = torch.zeros(4, 5)
    edge_index = torch.tensor([[0, 1, 2, 3], [1, 0, 3, 2]])
    edge = torch.tensor(
        [
            [0.00, 0.0, 0.0],
            [0.25, 1.0, 0.0],
            [0.75, 1.0, 0.9],
            [1.00, 0.9, 0.9],
        ]
    )
    intent_one_hot = torch.nn.functional.one_hot(torch.tensor([0]), num_classes=len(INTENTS)).float()
    intent_logits, action_logits, values = policy(torch.zeros(1, 10), node, edge_index, edge, intent_one_hot)
    assert intent_logits.shape == (1, len(INTENTS))
    assert action_logits.shape == (1, 5)
    assert values.shape == (1,)


def test_safety_relation_encoder_damps_mission_critical_traffic_edges():
    encoder = SafetyAwareRelationGraphEncoder(hidden_dim=8)
    edge = torch.tensor(
        [
            [0.50, 0.0, 0.0],
            [0.50, 0.0, 1.0],
            [0.75, 1.0, 1.0],
        ]
    )

    gate = encoder._edge_safety_gate(edge)

    assert torch.isclose(gate[0], torch.tensor(1.0))
    assert gate[1] < gate[0]
    assert torch.isclose(gate[2], torch.tensor(1.0))


def test_graph_hierarchical_policy_forward_with_relation_safe_encoder():
    policy = GraphHierarchicalActorCritic(obs_dim=10, action_dim=5, graph_encoder="relation_safe", graph_rounds=2)
    node = torch.zeros(4, 5)
    edge_index = torch.tensor([[0, 1, 2, 3], [1, 0, 3, 2]])
    edge = torch.tensor(
        [
            [0.00, 0.0, 0.0],
            [0.50, 1.0, 1.0],
            [0.75, 1.0, 0.9],
            [1.00, 0.9, 0.9],
        ]
    )
    intent_one_hot = torch.nn.functional.one_hot(torch.tensor([0]), num_classes=len(INTENTS)).float()
    intent_logits, action_logits, values = policy(torch.zeros(1, 10), node, edge_index, edge, intent_one_hot)
    assert intent_logits.shape == (1, len(INTENTS))
    assert action_logits.shape == (1, 5)
    assert values.shape == (1,)


def test_personalized_graph_hierarchical_policy_forward():
    policy = GraphHierarchicalActorCritic(
        obs_dim=10,
        action_dim=5,
        head_mode="personalized",
        agent_ids=["blue_agent_0"],
    )
    node = torch.zeros(2, 5)
    edge_index = torch.tensor([[0, 1], [1, 0]])
    edge = torch.zeros(2, 3)
    intent_one_hot = torch.nn.functional.one_hot(torch.tensor([0]), num_classes=len(INTENTS)).float()
    intent_logits, action_logits, values = policy(
        torch.zeros(1, 10),
        node,
        edge_index,
        edge,
        intent_one_hot,
        preference_vector=torch.zeros(1, PREFERENCE_DIM),
        agent_ids="blue_agent_0",
    )
    assert intent_logits.shape == (1, len(INTENTS))
    assert action_logits.shape == (1, 5)
    assert values.shape == (1,)


def test_short_preference_vector_is_padded_for_checkpoint_compatibility():
    policy = HierarchicalActorCritic(obs_dim=10, action_dim=5)
    intent_one_hot = torch.nn.functional.one_hot(torch.tensor([0]), num_classes=len(INTENTS)).float()
    intent_logits, action_logits, values = policy(
        torch.zeros(1, 10),
        intent_one_hot,
        preference_vector=torch.zeros(1, 6),
    )
    assert intent_logits.shape == (1, len(INTENTS))
    assert action_logits.shape == (1, 5)
    assert values.shape == (1,)


def test_action_preference_loss_uses_masked_action_probabilities():
    logits = torch.tensor([[0.0, 0.0, 0.0]])
    penalties = torch.tensor([[0.0, 6.0, 999.0]])
    mask = torch.tensor([[True, True, False]])

    loss = action_preference_loss(logits, penalties, mask)

    assert loss == torch.tensor(3.0)


def test_action_preference_loss_is_zero_without_penalties():
    logits = torch.tensor([[2.0, -1.0]])
    penalties = torch.zeros(1, 2)
    mask = torch.tensor([[True, True]])

    assert action_preference_loss(logits, penalties, mask) == torch.tensor(0.0)


def test_transition_policy_weight_defaults_to_policy_update_enabled():
    transition = Transition(
        obs=torch.zeros(2).numpy(),
        action=0,
        mask=[True],
        log_prob=0.0,
        value=0.0,
        reward=0.0,
        done=False,
        agent="blue_agent_0",
    )

    assert transition.policy_weight == 1.0


def test_policy_weight_helpers_drop_mediated_actions_from_policy_terms():
    module = _train_module()
    buffer = RolloutBuffer()
    buffer.add(
        Transition(
            obs=np.zeros(3, dtype=np.float32),
            action=0,
            mask=[True, True],
            log_prob=0.0,
            value=0.0,
            reward=1.0,
            done=False,
            agent="blue_agent_0",
            policy_weight=1.0,
        )
    )
    buffer.add(
        Transition(
            obs=np.zeros(3, dtype=np.float32),
            action=1,
            mask=[True, True],
            log_prob=0.0,
            value=0.0,
            reward=1.0,
            done=False,
            agent="blue_agent_1",
            policy_weight=0.0,
        )
    )

    weights = module._policy_weights(buffer)
    assert weights.tolist() == [1.0, 0.0]
    values = torch.tensor([2.0, 100.0])
    assert module._weighted_mean(values, weights) == torch.tensor(2.0)
    assert module._weighted_mean(values, torch.zeros_like(weights)) == torch.tensor(0.0)


def test_critic_graph_policy_kwargs_extracts_prefixed_graph_tensors():
    module = _train_module()
    kwargs = module._critic_graph_policy_kwargs(
        {
            "critic_node_features": np.zeros((2, 5), dtype=np.float32),
            "critic_edge_index": np.zeros((2, 0), dtype=np.int64),
            "critic_edge_features": np.zeros((0, 3), dtype=np.float32),
        }
    )

    assert set(kwargs) == {"critic_node_features", "critic_edge_index", "critic_edge_features"}
    assert kwargs["critic_node_features"].dtype == torch.float32
    assert kwargs["critic_edge_index"].dtype == torch.long


def test_critic_aux_targets_use_hetero_metadata():
    module = _train_module()

    targets = module._critic_aux_targets(
        {
            "critic_agent_context": {
                "subnet_mission_priority": {"s1": 0.2, "s2": 1.0},
                "agent_responsible_subnets": ["s1"],
                "traffic_relations": [
                    {
                        "active": True,
                        "src_priority": 1.0,
                        "dst_priority": 0.2,
                        "mission_critical": True,
                        "currently_blocked": True,
                        "intended_allowed": True,
                    }
                ],
            }
        }
    )

    assert np.allclose(targets, np.asarray([1.0, 1.0, 0.2], dtype=np.float32))


def test_critic_aux_targets_can_use_return_risk_modes():
    module = _train_module()
    graph = {
        "critic_agent_context": {
            "subnet_mission_priority": {"s1": 0.7},
            "agent_responsible_subnets": ["s1"],
            "traffic_relations": [
                {
                    "active": True,
                    "src_priority": 1.0,
                    "dst_priority": 0.2,
                    "mission_critical": True,
                    "currently_blocked": True,
                    "intended_allowed": True,
                }
            ],
        }
    }

    return_risk = module._critic_aux_targets(
        graph,
        mode="return_risk",
        reward_to_go=-25.0,
        reward=-5.0,
        return_scale=50.0,
    )
    metadata_return = module._critic_aux_targets(
        graph,
        mode="metadata_return_risk",
        reward_to_go=-25.0,
        reward=-5.0,
        return_scale=50.0,
    )
    temporal_return = module._critic_aux_targets(
        graph,
        mode="temporal_return_risk",
        reward_to_go=-25.0,
        reward=-5.0,
        return_scale=50.0,
    )
    event_risk = module._critic_aux_targets(
        graph,
        mode="event_risk",
        reward_to_go=-25.0,
        reward=-5.0,
        return_scale=50.0,
        event={"selected_action_penalty": 2.0, "selected_traffic_action": True},
    )

    assert np.allclose(return_risk, np.asarray([0.5, 0.1, 1.0], dtype=np.float32))
    assert np.allclose(metadata_return, np.asarray([0.7, 1.0, 0.5], dtype=np.float32))
    assert np.allclose(temporal_return, np.asarray([0.4, 0.1, 1.0], dtype=np.float32))
    assert np.allclose(event_risk, np.asarray([1.0, 1.0, 1.0], dtype=np.float32))


def test_critic_aux_target_stats_are_named_by_target_mode():
    module = _train_module()
    targets = torch.tensor(
        [
            [0.4, 0.0, 1.0],
            [0.0, 0.2, 0.0],
        ],
        dtype=torch.float32,
    )

    stats = module._critic_aux_target_stats(targets, mode="temporal_return_risk")

    assert stats["critic_risk_aux_target_count"] == 2.0
    assert stats["critic_risk_aux_target_future_return_risk_mean"] == pytest.approx(0.2)
    assert stats["critic_risk_aux_target_future_return_risk_active_rate"] == pytest.approx(0.5)
    assert stats["critic_risk_aux_target_immediate_risk_mean"] == pytest.approx(0.1)
    assert stats["critic_risk_aux_target_nonzero_return_flag_active_rate"] == pytest.approx(0.5)

    event_stats = module._critic_aux_target_stats(targets, mode="event_risk")
    assert event_stats["critic_risk_aux_target_negative_reward_event_active_rate"] == pytest.approx(0.5)
    assert event_stats["critic_risk_aux_target_selected_penalty_event_mean"] == pytest.approx(0.1)
    assert event_stats["critic_risk_aux_target_traffic_action_event_active_rate"] == pytest.approx(0.5)


def test_training_metric_row_preserves_critic_aux_target_stats():
    module = _train_module()
    row = module._training_metric_row(
        update=0,
        rollout_steps=4,
        total_actions=8,
        mediator_interventions=0,
        losses={
            "critic_risk_aux_target_count": 8.0,
            "critic_risk_aux_target_nonzero_return_flag_active_rate": 0.25,
        },
        action_type_counts=Counter(),
        intent_counts=Counter(),
    )

    assert row["critic_risk_aux_target_count"] == 8.0
    assert row["critic_risk_aux_target_nonzero_return_flag_active_rate"] == 0.25


def test_graph_advantages_can_normalize_batch_advantages():
    module = _train_module()
    transitions = [
        Transition(
            obs=np.zeros(3, dtype=np.float32),
            action=0,
            mask=[True],
            log_prob=0.0,
            value=0.5,
            reward=0.0,
            done=False,
            agent="blue_agent_0",
        ),
        Transition(
            obs=np.zeros(3, dtype=np.float32),
            action=0,
            mask=[True],
            log_prob=0.0,
            value=1.0,
            reward=0.0,
            done=True,
            agent="blue_agent_0",
        ),
    ]

    raw = module._graph_advantages(transitions, [1.0, 3.0], mode="raw")
    normalized = module._graph_advantages(transitions, [1.0, 3.0], mode="normalized")
    no_baseline = module._graph_advantages(transitions, [1.0, 3.0], mode="raw", baseline="none")

    assert raw.tolist() == [0.5, 2.0]
    assert no_baseline.tolist() == [1.0, 3.0]
    assert float(normalized.mean()) == pytest.approx(0.0)
    assert float(normalized.std(unbiased=False)) == pytest.approx(1.0)


def test_graph_value_loss_weights_upweight_nonzero_targets():
    module = _train_module()

    weights = module._graph_value_loss_weights([0.0, -0.5, 1.0], nonzero_target_weight=3.0)

    assert torch.allclose(weights, torch.tensor([1.0, 3.0, 3.0]))


def test_graph_advantages_reject_unknown_mode():
    module = _train_module()

    with pytest.raises(ValueError):
        module._graph_advantages([], [], mode="mystery")

    with pytest.raises(ValueError):
        module._graph_advantages([], [], baseline="mystery")


def test_graph_policy_loss_coef_zero_keeps_actor_path_fixed():
    module = _train_module()
    torch.manual_seed(0)
    policy = GraphHierarchicalActorCritic(
        obs_dim=10,
        action_dim=4,
        head_mode="personalized",
        agent_ids=["blue_agent_0"],
        critic_graph_encoder="simple",
    )
    optimizer = torch.optim.SGD(policy.parameters(), lr=0.05)
    before = {name: tensor.detach().clone() for name, tensor in policy.state_dict().items()}
    edge_index = np.empty((2, 0), dtype=np.int64)
    graph = {
        "node_features": np.zeros((2, 5), dtype=np.float32),
        "edge_index": edge_index,
        "edge_features": np.empty((0, 3), dtype=np.float32),
        "critic_node_features": np.ones((2, 5), dtype=np.float32),
        "critic_edge_index": edge_index,
        "critic_edge_features": np.empty((0, 3), dtype=np.float32),
    }
    buffer = RolloutBuffer()
    buffer.add(
        Transition(
            obs=np.zeros(10, dtype=np.float32),
            action=0,
            mask=[True, True, True, True],
            log_prob=0.0,
            value=0.0,
            reward=10.0,
            done=True,
            agent="blue_agent_0",
            intent="Monitor",
            preference_vector=np.zeros(PREFERENCE_DIM, dtype=np.float32),
            graph=graph,
        )
    )

    losses = module._graph_update(
        policy,
        optimizer,
        buffer,
        graph_advantage_baseline="none",
        graph_policy_loss_coef=0.0,
        graph_value_loss_coef=1.0,
    )

    assert losses["graph_policy_loss_coef"] == 0.0
    assert losses["weighted_graph_policy_loss"] == pytest.approx(0.0)
    assert losses["weighted_graph_entropy_bonus"] == pytest.approx(0.0)
    changed_critic_tensors = 0
    for name, tensor in policy.state_dict().items():
        if name.startswith(("critic.", "critic_graph_encoder.")):
            if not torch.allclose(before[name], tensor):
                changed_critic_tensors += 1
            continue
        assert torch.allclose(before[name], tensor), name
    assert changed_critic_tensors > 0


def test_load_initial_checkpoint_loads_compatible_policy_tensors(tmp_path):
    module = _train_module()
    source = GraphHierarchicalActorCritic(
        obs_dim=10,
        action_dim=4,
        head_mode="personalized",
        agent_ids=["blue_agent_0"],
        critic_graph_encoder="simple",
    )
    with torch.no_grad():
        source.personal_intent_heads["blue_agent_0"].bias.fill_(0.42)
    checkpoint = tmp_path / "warm_start.pt"
    state = source.state_dict()
    state["personal_intent_heads.blue_agent_0.bias_bad_shape"] = torch.ones(2)
    torch.save({"state_dict": state}, checkpoint)

    target = GraphHierarchicalActorCritic(
        obs_dim=10,
        action_dim=4,
        head_mode="personalized",
        agent_ids=["blue_agent_0"],
        critic_graph_encoder="simple",
    )

    stats = module._load_initial_checkpoint(checkpoint, target)

    assert stats["init_checkpoint_policy_tensors_loaded"] == len(target.state_dict())
    assert stats["init_checkpoint_policy_tensors_skipped"] == 0
    assert torch.allclose(
        target.personal_intent_heads["blue_agent_0"].bias,
        source.personal_intent_heads["blue_agent_0"].bias,
    )


def test_relation_intent_gate_maps_relations_to_allowed_intents():
    context = {
        "edge_metadata": [
            {"relation_type": "host_subnet", "source": "host:h0", "target": "subnet:s0", "dynamic": 1.0},
            {"relation_type": "mission_subnet", "source": "mission:m0", "target": "subnet:s0", "critical": 1.0},
            {
                "relation_type": "agent_subnet",
                "source": "agent:blue_agent_2",
                "target": "subnet:s0",
                "owned_by_agent": True,
            },
            {
                "relation_type": "subnet_traffic",
                "source": "subnet:s0",
                "target": "subnet:s1",
                "critical": 0.0,
                "currently_blocked": 0.0,
                "intended_allowed": False,
            },
        ],
        "subnet_mission_priority": {"s0": 1.0, "s1": 0.0},
        "traffic_relations": [
            {
                "active": True,
                "src_priority": 0.0,
                "dst_priority": 0.0,
                "mission_critical": False,
                "intended_allowed": False,
                "currently_blocked": False,
            }
        ],
    }

    details = relation_intent_gate(context, agent="blue_agent_2", coef=0.2)
    bias = details["bias"]

    assert details["active"] is True
    assert bias[INTENTS.index("Investigate")] > 0.0
    assert bias[INTENTS.index("Recover")] > 0.0
    assert bias[INTENTS.index("Stabilize")] > 0.0
    assert bias[INTENTS.index("ControlTraffic")] > 0.0


def test_relation_intent_gate_suppresses_unsafe_traffic_boost():
    context = {
        "edge_metadata": [
            {
                "relation_type": "subnet_traffic",
                "source": "subnet:s0",
                "target": "subnet:s1",
                "critical": 1.0,
                "currently_blocked": 0.0,
                "intended_allowed": True,
            }
        ],
        "subnet_mission_priority": {"s0": 1.0, "s1": 1.0},
        "traffic_relations": [
            {
                "active": True,
                "src_priority": 1.0,
                "dst_priority": 1.0,
                "mission_critical": True,
                "intended_allowed": True,
                "currently_blocked": False,
            }
        ],
    }

    details = relation_intent_gate(context, agent="blue_agent_2", coef=0.2)

    assert details["traffic_gate"]["unsafe"] > 0.0
    assert details["bias"][INTENTS.index("ControlTraffic")] < 0.0


def test_relation_intent_gate_margin_suppresses_high_confidence_logits():
    context = {
        "edge_metadata": [
            {"relation_type": "host_subnet", "source": "host:h0", "target": "subnet:s0", "dynamic": 1.0}
        ],
        "subnet_mission_priority": {"s0": 1.0},
        "traffic_relations": [],
    }
    logits = torch.tensor([[4.0, 0.0, 0.0, 0.0, 0.0, 0.0]], dtype=torch.float32)

    gated, details = apply_relation_intent_gate(
        logits,
        context,
        agent="blue_agent_2",
        coef=0.2,
        margin_threshold=0.1,
    )

    assert torch.allclose(gated, logits)
    assert details["active"] is False
    assert details["suppressed_by_margin"] is True
    assert details["intent_margin"] > details["margin_threshold"]


def test_relation_intent_gate_evidence_mode_ignores_static_metadata_only():
    context = {
        "node_metadata_by_id": {
            "subnet:s0": {
                "node_type": "subnet",
                "local_id": "s0",
                "mission_priority": 1.0,
                "alert_count": 0,
                "blocked_mean": 0.0,
                "comms_policy_blocked_mean": 0.0,
            },
            "host:h0": {
                "node_type": "host",
                "local_id": "h0",
                "alert_sum": 0.0,
            },
        },
        "edge_metadata": [
            {"relation_type": "host_subnet", "source": "host:h0", "target": "subnet:s0", "dynamic": 0.0},
            {"relation_type": "mission_subnet", "source": "mission:phase_0", "target": "subnet:s0", "dynamic": 1.0},
            {"relation_type": "agent_subnet", "source": "agent:blue_agent_2", "target": "subnet:s0", "dynamic": 1.0},
        ],
        "subnet_mission_priority": {"s0": 1.0},
        "agent_responsible_subnets": ["s0"],
        "traffic_relations": [
            {
                "active": True,
                "src_priority": 0.0,
                "dst_priority": 0.0,
                "mission_critical": False,
                "intended_allowed": False,
                "currently_blocked": False,
            }
        ],
    }

    metadata_details = relation_intent_gate(context, agent="blue_agent_2", coef=0.2, trigger_mode="metadata")
    evidence_details = relation_intent_gate(context, agent="blue_agent_2", coef=0.2, trigger_mode="evidence")

    assert metadata_details["active"] is True
    assert evidence_details["active"] is False
    assert evidence_details["trigger_mode"] == "evidence"
    assert all(value == 0.0 for value in evidence_details["bias"])


def test_relation_intent_gate_evidence_mode_uses_dynamic_alerts():
    context = {
        "node_metadata_by_id": {
            "subnet:s0": {
                "node_type": "subnet",
                "local_id": "s0",
                "mission_priority": 1.0,
                "alert_count": 1,
                "blocked_mean": 0.0,
                "comms_policy_blocked_mean": 0.0,
            },
            "host:h0": {
                "node_type": "host",
                "local_id": "h0",
                "alert_sum": 1.0,
            },
        },
        "edge_metadata": [],
        "subnet_mission_priority": {"s0": 1.0},
        "agent_responsible_subnets": ["s0"],
        "traffic_relations": [],
    }

    details = relation_intent_gate(context, agent="blue_agent_3", coef=0.2, trigger_mode="evidence")

    assert details["active"] is True
    assert details["bias"][INTENTS.index("Investigate")] > 0.0
    assert details["bias"][INTENTS.index("Stabilize")] > 0.0
    assert details["bias"][INTENTS.index("ControlTraffic")] == 0.0
