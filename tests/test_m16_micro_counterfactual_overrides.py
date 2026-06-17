from __future__ import annotations

from cage4_eahmarl.envs.m16_options import M16OptionTarget
from scripts.train_m16_bc import _micro_counterfactual_selection


def test_micro_counterfactual_selection_preserves_host_original_target():
    selection = _micro_counterfactual_selection(
        {"selected_evidence_reason": "no_host_alert"},
        M16OptionTarget(option="InvestigateHost", target_kind="host", target_entity="host_a"),
        reason="force_no_alert_investigate_to_monitor",
    )

    assert selection["trigger_budget_overridden"] is True
    assert selection["trigger_budget_override_reason"] == "force_no_alert_investigate_to_monitor"
    assert selection["trigger_budget_original_option"] == "InvestigateHost"
    assert selection["trigger_budget_original_target"] == "host_a"
    assert selection["micro_counterfactual_overridden"] is True
    assert selection["micro_counterfactual_original_target"] == "host_a"


def test_micro_counterfactual_selection_preserves_edge_original_target():
    selection = _micro_counterfactual_selection(
        {"selected_evidence_reason": "blockable_noncritical_edge"},
        M16OptionTarget(
            option="BlockRiskyTraffic",
            target_kind="traffic_edge",
            source_zone="src_subnet",
            target_zone="dst_subnet",
        ),
        reason="unit_test",
    )

    assert selection["trigger_budget_original_source_zone"] == "src_subnet"
    assert selection["trigger_budget_original_target_zone"] == "dst_subnet"
    assert selection["micro_counterfactual_original_source_zone"] == "src_subnet"
    assert selection["micro_counterfactual_original_target_zone"] == "dst_subnet"
