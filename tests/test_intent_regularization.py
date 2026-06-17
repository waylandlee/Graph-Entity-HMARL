import pytest
import torch

from cage4_eahmarl.models.hierarchical_policy import INTENTS
from cage4_eahmarl.training.ppo import (
    intent_balance_loss,
    intent_margin_loss,
    mean_intent_top1_margin,
)
from cage4_eahmarl.training.intent_selection import candidate_intent_indices, select_intent


def test_intent_balance_loss_is_zero_for_default_compatible_uniform_logits():
    logits = torch.zeros(4, 6)

    loss = intent_balance_loss(logits, ["agent_a", "agent_a", "agent_b", "agent_b"])

    assert loss.item() == pytest.approx(0.0)


def test_intent_balance_loss_penalizes_agent_level_dominance():
    logits = torch.tensor(
        [
            [6.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            [6.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            [0.0, 6.0, 0.0, 0.0, 0.0, 0.0],
        ]
    )

    loss = intent_balance_loss(logits, ["agent_a", "agent_a", "agent_b"], dominance_threshold=0.65)

    assert loss.item() > 0.0


def test_intent_balance_temperature_can_proxy_argmax_dominance():
    logits = torch.tensor(
        [
            [0.16, 0.0, 0.0, 0.0, 0.0, 0.0],
            [0.16, 0.0, 0.0, 0.0, 0.0, 0.0],
            [0.16, 0.0, 0.0, 0.0, 0.0, 0.0],
        ]
    )

    default_loss = intent_balance_loss(logits, ["agent_a", "agent_a", "agent_a"], temperature=1.0)
    sharp_loss = intent_balance_loss(logits, ["agent_a", "agent_a", "agent_a"], temperature=0.05)

    assert default_loss.item() == pytest.approx(0.0)
    assert sharp_loss.item() > 0.0


def test_intent_margin_loss_only_penalizes_margins_above_target():
    low_margin = torch.tensor([[0.2, 0.1, 0.0, 0.0, 0.0, 0.0]])
    high_margin = torch.tensor([[2.0, 0.5, 0.0, 0.0, 0.0, 0.0]])

    assert intent_margin_loss(low_margin, margin_target=0.25).item() == pytest.approx(0.0)
    assert intent_margin_loss(high_margin, margin_target=0.25).item() > 0.0
    assert mean_intent_top1_margin(high_margin).item() == pytest.approx(1.5)


def test_intent_candidate_indices_respect_logit_margin():
    logits = torch.tensor([0.3, 0.2, -0.1, 0.05, 0.0, -0.3])

    assert candidate_intent_indices(logits, margin=0.0) == [0]
    assert candidate_intent_indices(logits, margin=0.11) == [0, 1]


def test_action_responsibility_tiebreak_uses_action_score_within_margin():
    logits = torch.tensor([0.30, 0.29, 0.28, 0.27, 0.26, 0.25])
    action_scores = {
        0: 0.1,
        1: 0.9,
        2: 0.2,
        3: 0.3,
        4: 0.4,
        5: 0.5,
    }

    decision = select_intent(
        logits,
        agent="blue_agent_3",
        mission_phase=1,
        mode="action_responsibility",
        margin=0.1,
        action_scores=action_scores,
    )

    assert decision.argmax_intent == "Monitor"
    assert decision.selected_intent == "Investigate"
    assert decision.applied
    assert "Investigate" in decision.candidate_intents


def test_relation_evidence_tiebreak_uses_relation_score_within_margin():
    logits = torch.tensor([0.30, 0.29, 0.28, 0.27, 0.26, 0.25])

    decision = select_intent(
        logits,
        agent="blue_agent_3",
        mission_phase=1,
        mode="relation_evidence",
        margin=0.1,
        relation_scores={"Investigate": 0.2},
    )

    assert decision.argmax_intent == "Monitor"
    assert decision.selected_intent == "Investigate"
    assert decision.applied
    assert decision.reason == "relation_evidence"


def test_relation_evidence_tiebreak_ignores_negative_only_signal():
    logits = torch.zeros(len(INTENTS))
    logits[INTENTS.index("ControlTraffic")] = 0.30
    logits[INTENTS.index("Stabilize")] = 0.29

    decision = select_intent(
        logits,
        agent="blue_agent_2",
        mission_phase=1,
        mode="relation_evidence",
        margin=0.05,
        relation_scores={"ControlTraffic": -0.2},
    )

    assert decision.argmax_intent == "ControlTraffic"
    assert decision.selected_intent == "ControlTraffic"
    assert not decision.applied


def test_relation_evidence_tiebreak_requires_competitive_action_score():
    logits = torch.tensor([0.30, 0.29, 0.28, 0.27, 0.26, 0.25])

    decision = select_intent(
        logits,
        agent="blue_agent_3",
        mission_phase=1,
        mode="relation_evidence",
        margin=0.1,
        action_scores={0: 0.8, 1: 0.2},
        relation_scores={"Investigate": 0.2},
    )

    assert decision.argmax_intent == "Monitor"
    assert decision.selected_intent == "Monitor"
    assert not decision.applied


def test_relation_evidence_audit_ignores_action_score_filter():
    logits = torch.tensor([0.30, 0.29, 0.28, 0.27, 0.26, 0.25])

    decision = select_intent(
        logits,
        agent="blue_agent_3",
        mission_phase=1,
        mode="relation_evidence_audit",
        margin=0.1,
        action_scores={0: 0.8, 1: 0.2},
        relation_scores={"Investigate": 0.2},
    )

    assert decision.argmax_intent == "Monitor"
    assert decision.selected_intent == "Investigate"
    assert decision.applied


def test_intent_selection_argmax_default_is_backward_compatible():
    logits = torch.tensor([0.1, 0.2, 0.0, -0.1, 0.05, 0.0])

    decision = select_intent(
        logits,
        agent="blue_agent_0",
        mission_phase=1,
        mode="argmax",
        margin=1.0,
        action_scores={0: 99.0},
    )

    assert decision.selected_intent == "Investigate"
    assert not decision.applied
