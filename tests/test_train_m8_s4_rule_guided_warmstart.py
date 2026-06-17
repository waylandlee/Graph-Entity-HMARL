import torch

from cage4_eahmarl.envs.action_catalog import StructuredAction
from scripts.train_m8_s4_rule_guided_warmstart import (
    _class_weight,
    _intent_for_action,
    _masked_cross_entropy,
    _parse_weight_mapping,
    _resolve_balance_weights,
)


def test_intent_for_action_maps_recovery_and_control_actions():
    assert _intent_for_action(StructuredAction("a", 0, "Remove h", "Remove", "host", "h")) == "Recover"
    assert _intent_for_action(StructuredAction("a", 1, "Restore h", "Restore", "host", "h")) == "Recover"
    assert _intent_for_action(StructuredAction("a", 2, "BlockTrafficZone x", "BlockTrafficZone")) == "ControlTraffic"
    assert _intent_for_action(StructuredAction("a", 3, "Sleep", "Sleep")) == "Stabilize"


def test_masked_cross_entropy_ignores_invalid_high_logit():
    logits = torch.tensor([0.0, 10.0, 1.0])
    loss = _masked_cross_entropy(logits, 2, [True, False, True])
    expected = torch.nn.functional.cross_entropy(torch.tensor([[0.0, torch.finfo(torch.float32).min, 1.0]]), torch.tensor([2]))
    assert torch.allclose(loss, expected)



def test_parse_weight_mapping_accepts_overrides_and_rejects_nonpositive():
    assert _parse_weight_mapping("Remove=4, Restore=2.5") == {"Remove": 4.0, "Restore": 2.5}
    try:
        _parse_weight_mapping("Monitor=0")
    except ValueError as exc:
        assert "must be positive" in str(exc)
    else:
        raise AssertionError("expected nonpositive weight to be rejected")


def test_recover_restore_profile_upweights_recovery_classes_with_overrides():
    action_weights, intent_weights = _resolve_balance_weights(
        "recover_restore",
        "Restore=5.0",
        "Recover=3.5",
    )
    assert action_weights["Remove"] > action_weights["Monitor"]
    assert action_weights["Restore"] == 5.0
    assert intent_weights["Recover"] == 3.5
    assert _class_weight(action_weights, "UnknownAction") == 1.0
