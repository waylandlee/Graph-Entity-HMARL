import importlib.util
from pathlib import Path

import pytest


PROJECT_ROOT = Path("/home/waylandlee/research-proposal/cage4-eahmarl")


def _diagnostic_module():
    script_path = PROJECT_ROOT / "scripts" / "diagnose_critic_value_offpolicy.py"
    spec = importlib.util.spec_from_file_location("offpolicy_value_diagnostic_for_tests", script_path)
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


def test_parse_named_path_requires_name_and_path():
    module = _diagnostic_module()

    name, path = module._parse_named_path("dynamic=runs/checkpoint.pt")

    assert name == "dynamic"
    assert path == Path("runs/checkpoint.pt")
    with pytest.raises(Exception):
        module._parse_named_path("missing_separator")


def test_parse_scenario_seed_requires_integer_seed():
    module = _diagnostic_module()

    scenario, seed = module._parse_scenario_seed("default_eval=1701")

    assert scenario == "default_eval"
    assert seed == 1701
    with pytest.raises(Exception):
        module._parse_scenario_seed("default_eval=abc")


def test_discounted_returns_are_per_scenario_episode_agent():
    module = _diagnostic_module()
    samples = [
        {"scenario": "a", "episode": 0, "agent": "x", "reward": 1.0, "done": False},
        {"scenario": "a", "episode": 0, "agent": "y", "reward": 10.0, "done": False},
        {"scenario": "a", "episode": 0, "agent": "x", "reward": 2.0, "done": True},
        {"scenario": "a", "episode": 0, "agent": "y", "reward": 20.0, "done": True},
    ]

    module._discounted_returns(samples, gamma=0.5)

    assert samples[0]["return_target"] == 2.0
    assert samples[1]["return_target"] == 20.0
    assert samples[2]["return_target"] == 2.0
    assert samples[3]["return_target"] == 20.0


def test_value_error_metrics_reports_bias_mae_and_rmse():
    module = _diagnostic_module()

    metrics = module._value_error_metrics([1.0, 3.0], [2.0, 1.0])

    assert metrics["n"] == 2
    assert metrics["bias"] == pytest.approx(0.5)
    assert metrics["mae"] == pytest.approx(1.5)
    assert metrics["rmse"] == pytest.approx((2.5) ** 0.5)
