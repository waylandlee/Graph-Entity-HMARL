from types import SimpleNamespace

from scripts.evaluate import (
    _load_replacement_signature_risks,
    _replacement_safety_details,
    _replacement_signature,
)


def _action(action_type: str, label: str):
    return SimpleNamespace(action_type=action_type, label=label)


def test_replacement_signature_normalizes_action_labels():
    key_plain, signature_plain = _replacement_signature(
        agent="blue_agent_4",
        step=2,
        baseline_intent="Deceive",
        candidate_intent="Stabilize",
        baseline_action_type="DeployDecoy",
        candidate_action_type="Sleep",
        baseline_action_label="DeployDecoy office_network_subnet_server_host_2",
        candidate_action_label="Sleep",
    )
    key_with_parenthetical, signature_with_parenthetical = _replacement_signature(
        agent="blue_agent_4",
        step=2,
        baseline_intent="Deceive",
        candidate_intent="Stabilize",
        baseline_action_type="DeployDecoy",
        candidate_action_type="Sleep",
        baseline_action_label="DeployDecoy office_network_subnet_server_host_2 (10.0.0.2)",
        candidate_action_label="Sleep",
    )

    assert key_with_parenthetical == key_plain
    assert signature_with_parenthetical == signature_plain


def test_replacement_safety_suppresses_unsafe_unconflicted_signature(tmp_path):
    key, signature = _replacement_signature(
        agent="blue_agent_4",
        step=2,
        baseline_intent="Deceive",
        candidate_intent="Stabilize",
        baseline_action_type="DeployDecoy",
        candidate_action_type="Sleep",
        baseline_action_label="DeployDecoy office_network_subnet_server_host_2",
        candidate_action_label="Sleep",
    )
    risk_path = tmp_path / "risk.csv"
    risk_path.write_text(
        "signature_key,signature,rows,unsafe_rows,safe_rows,mean_single_intervention_cost\n"
        f"{key},{signature},2,2,0,50\n",
        encoding="utf-8",
    )

    details = _replacement_safety_details(
        _load_replacement_signature_risks(risk_path),
        agent="blue_agent_4",
        step=2,
        baseline_intent="Deceive",
        candidate_intent="Stabilize",
        baseline_action=_action("DeployDecoy", "DeployDecoy office_network_subnet_server_host_2"),
        candidate_action=_action("Sleep", "Sleep"),
    )

    assert details["suppressed_by_safety"] is True
    assert details["used_unknown_safe_prior"] is False
    assert details["risk_unsafe_rows"] == 2


def test_replacement_safety_keeps_conflicting_or_unknown_signatures(tmp_path):
    key, signature = _replacement_signature(
        agent="blue_agent_4",
        step=2,
        baseline_intent="Deceive",
        candidate_intent="Stabilize",
        baseline_action_type="DeployDecoy",
        candidate_action_type="Sleep",
        baseline_action_label="DeployDecoy office_network_subnet_server_host_2",
        candidate_action_label="Sleep",
    )
    risk_path = tmp_path / "risk.csv"
    risk_path.write_text(
        "signature_key,signature,rows,unsafe_rows,safe_rows,mean_single_intervention_cost\n"
        f"{key},{signature},3,1,2,10\n",
        encoding="utf-8",
    )
    risks = _load_replacement_signature_risks(risk_path)

    conflicting = _replacement_safety_details(
        risks,
        agent="blue_agent_4",
        step=2,
        baseline_intent="Deceive",
        candidate_intent="Stabilize",
        baseline_action=_action("DeployDecoy", "DeployDecoy office_network_subnet_server_host_2"),
        candidate_action=_action("Sleep", "Sleep"),
    )
    unknown = _replacement_safety_details(
        risks,
        agent="blue_agent_4",
        step=11,
        baseline_intent="Deceive",
        candidate_intent="Stabilize",
        baseline_action=_action("DeployDecoy", "DeployDecoy office_network_subnet_server_host_2"),
        candidate_action=_action("Sleep", "Sleep"),
    )

    assert conflicting["suppressed_by_safety"] is False
    assert conflicting["used_unknown_safe_prior"] is False
    assert unknown["suppressed_by_safety"] is False
    assert unknown["used_unknown_safe_prior"] is True
