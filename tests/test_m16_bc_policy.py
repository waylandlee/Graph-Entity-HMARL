from __future__ import annotations

import json

import torch

from cage4_eahmarl.envs.m16_options import M16OptionTarget
from cage4_eahmarl.models.m16_bc_policy import (
    M16BCPolicy,
    M16_FEATURE_DIM,
    M16_OPTIONS,
    M16_TARGET_FEATURE_DIM,
    load_trace_examples,
)


def test_m16_bc_policy_shapes():
    model = M16BCPolicy(hidden_dim=16)
    state = torch.zeros((3, M16_FEATURE_DIM))
    targets = torch.zeros((3, 5, M16_TARGET_FEATURE_DIM))
    single_targets = torch.zeros((3, M16_TARGET_FEATURE_DIM))

    option_logits = model.option_logits(state)
    target_scores = model.target_scores(state, targets)
    single_target_scores = model.target_scores(state, single_targets)

    assert option_logits.shape == (3, len(M16_OPTIONS))
    assert target_scores.shape == (3, 5)
    assert single_target_scores.shape == (3,)


def test_m16_bc_policy_checkpoint_roundtrip(tmp_path):
    model = M16BCPolicy(hidden_dim=16)
    path = tmp_path / "checkpoint.pt"
    model.save_checkpoint(path, metadata={"unit_test": True})

    loaded = M16BCPolicy.load_checkpoint(path)

    state = torch.zeros((1, M16_FEATURE_DIM))
    assert loaded.option_logits(state).shape == (1, len(M16_OPTIONS))


def test_load_trace_examples_with_features(tmp_path):
    row = {
        "option_target": M16OptionTarget(
            option="InvestigateHost",
            target_kind="host",
            target_entity="host_a",
            reason="heuristic_oracle",
        ).to_dict(),
        "state_features": [0.1] * M16_FEATURE_DIM,
        "target_features": [0.2] * M16_TARGET_FEATURE_DIM,
    }
    trace = tmp_path / "trace.jsonl"
    trace.write_text(json.dumps(row) + "\n", encoding="utf-8")

    examples = load_trace_examples(trace)

    assert len(examples) == 1
    assert examples[0].option_target.option == "InvestigateHost"
    assert examples[0].state_features == [0.1] * M16_FEATURE_DIM
    assert examples[0].target_features == [0.2] * M16_TARGET_FEATURE_DIM
