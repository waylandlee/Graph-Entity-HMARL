import json

from scripts.analyze_m16_paired_counterfactual import build_pairs, summarize_transitions


def _write_jsonl(path, rows):
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")


def _mapped(option, action_type, reason):
    return {
        "option_target": {"option": option, "target_entity": "host_a"},
        "action": {"action_type": action_type},
        "selection": {"selected_evidence_reason": reason},
    }


def test_paired_counterfactual_builds_delta_rows(tmp_path):
    baseline = tmp_path / "baseline"
    candidate = tmp_path / "candidate"
    baseline.mkdir()
    candidate.mkdir()
    _write_jsonl(
        baseline / "action_selection.jsonl",
        [
            {
                "episode": 0,
                "step": 0,
                "mapped_actions": {
                    "blue_agent_0": _mapped("InvestigateHost", "Analyse", "no_host_alert")
                },
            }
        ],
    )
    _write_jsonl(
        candidate / "action_selection.jsonl",
        [
            {
                "episode": 0,
                "step": 0,
                "mapped_actions": {
                    "blue_agent_0": _mapped("MonitorLocal", "Monitor", "no_host_alert")
                },
            }
        ],
    )
    _write_jsonl(
        baseline / "episode.jsonl",
        [{"episode": 0, "step": 0, "rewards": {"blue_agent_0": -5.0}}],
    )
    _write_jsonl(
        candidate / "episode.jsonl",
        [{"episode": 0, "step": 0, "rewards": {"blue_agent_0": 0.0}}],
    )

    rows = build_pairs(baseline, candidate)
    transitions = summarize_transitions(rows)

    assert len(rows) == 1
    assert rows[0]["reward_delta"] == 5.0
    assert rows[0]["future5_delta"] == 5.0
    assert rows[0]["label"] == "helpful"
    assert transitions[0]["transition"] == "InvestigateHost->MonitorLocal"
    assert transitions[0]["labels"] == "helpful:1/1"
