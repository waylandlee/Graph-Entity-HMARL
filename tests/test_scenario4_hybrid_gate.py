from argparse import Namespace

from cage4_eahmarl.envs.action_catalog import ActionCatalog, StructuredAction
from scripts.evaluate import _maybe_apply_scenario4_hybrid_proposal


class _Proposal:
    def __init__(self, index: int):
        self.index = index

    def act(self, agent, obs, env, catalog, action_mask):
        return self.index


def _catalog() -> ActionCatalog:
    return ActionCatalog(
        {
            "blue_agent_0": [
                StructuredAction("blue_agent_0", 0, "Sleep", "Sleep"),
                StructuredAction("blue_agent_0", 1, "Monitor", "Monitor"),
                StructuredAction("blue_agent_0", 2, "Analyse h0", "Analyse", "host", "h0"),
                StructuredAction("blue_agent_0", 3, "Remove h0", "Remove", "host", "h0"),
                StructuredAction("blue_agent_0", 4, "Restore h0", "Restore", "host", "h0"),
                StructuredAction("blue_agent_0", 5, "BlockTrafficZone z1 <- z0", "BlockTrafficZone", "traffic_edge", "z0->z1", "z0", "z1"),
            ]
        }
    )


def _args(mode="restore_remove_when_policy_idle"):
    return Namespace(
        scenario4_hybrid_proposal="rule",
        scenario4_hybrid_override_mode=mode,
        scenario4_hybrid_action_types="Remove,Restore",
        scenario4_hybrid_policy_idle_types="Sleep,Monitor,Analyse",
    )


def test_hybrid_gate_overrides_idle_policy_with_restore_remove_proposal():
    catalog = _catalog()
    action, details = _maybe_apply_scenario4_hybrid_proposal(
        _Proposal(3),
        agent="blue_agent_0",
        obs=[],
        env=None,
        catalog=catalog,
        action_mask=[True] * 6,
        selected_action_index=1,
        preference_mode="history_soft",
        args=_args(),
    )

    assert action == 3
    assert details["override_applied"] is True
    assert details["selected_action_type"] == "Monitor"
    assert details["proposal_action_type"] == "Remove"


def test_hybrid_gate_does_not_override_non_idle_policy_by_default():
    catalog = _catalog()
    action, details = _maybe_apply_scenario4_hybrid_proposal(
        _Proposal(4),
        agent="blue_agent_0",
        obs=[],
        env=None,
        catalog=catalog,
        action_mask=[True] * 6,
        selected_action_index=5,
        preference_mode="history_soft",
        args=_args(),
    )

    assert action == 5
    assert details["override_applied"] is False
    assert details["selected_action_type"] == "BlockTrafficZone"
    assert details["proposal_action_type"] == "Restore"



def test_hybrid_gate_selected_type_alias_allows_explicit_non_idle_type_set():
    catalog = _catalog()
    args = _args(mode="restore_remove_when_selected_type")
    args.scenario4_hybrid_policy_idle_types = "BlockTrafficZone"
    action, details = _maybe_apply_scenario4_hybrid_proposal(
        _Proposal(4),
        agent="blue_agent_0",
        obs=[],
        env=None,
        catalog=catalog,
        action_mask=[True] * 6,
        selected_action_index=5,
        preference_mode="history_soft",
        args=args,
    )

    assert action == 4
    assert details["override_applied"] is True
    assert details["override_mode"] == "restore_remove_when_selected_type"
    assert details["selected_action_type"] == "BlockTrafficZone"
    assert details["proposal_action_type"] == "Restore"
