import pytest
import torch

from scripts.analyze_actor_critic_drift import param_group, reading_for_group, summarize_drift


def test_param_group_separates_actor_and_critic_paths():
    assert param_group("graph_encoder.node_proj.weight") == "shared_actor_encoder"
    assert param_group("obs_encoder.0.weight") == "shared_actor_encoder"
    assert param_group("personal_action_heads.blue_agent_0.weight") == "actor_heads"
    assert param_group("critic.weight") == "critic_head"
    assert param_group("critic_graph_encoder.node_proj.weight") == "critic_graph_encoder"


def test_summarize_drift_groups_common_and_missing_tensors():
    reference = {
        "obs_encoder.0.weight": torch.tensor([1.0, 2.0]),
        "critic.weight": torch.tensor([1.0]),
    }
    candidate = {
        "obs_encoder.0.weight": torch.tensor([2.0, 4.0]),
        "critic.weight": torch.tensor([1.0]),
        "critic_graph_encoder.node_proj.weight": torch.tensor([3.0]),
    }

    group_rows, param_rows = summarize_drift(reference, candidate, comparison="a__vs__b")
    by_group = {row["group"]: row for row in group_rows}

    assert by_group["shared_actor_encoder"]["common_tensors"] == 1
    assert by_group["shared_actor_encoder"]["changed_tensors"] == 1
    assert by_group["shared_actor_encoder"]["relative_l2_delta"] == pytest.approx(1.0)
    assert by_group["critic_head"]["changed_tensors"] == 0
    assert by_group["critic_graph_encoder"]["candidate_only_tensors"] == 1
    assert any(row["status"] == "candidate_only" for row in param_rows)


def test_reading_marks_nontrivial_actor_divergence():
    row = {
        "group": "actor_heads",
        "relative_l2_delta": 0.10,
        "common_tensors": 2,
        "candidate_only_tensors": 0,
    }

    assert reading_for_group(row) == "nontrivial_actor_path_divergence"
