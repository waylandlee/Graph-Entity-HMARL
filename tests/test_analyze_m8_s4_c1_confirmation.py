import json
from scripts.analyze_m8_s4_c1_confirmation import summarize


def _row(score, scenario="default_eval", override=0.1):
    return {
        "scenario": scenario,
        "mean_step_score": score,
        "hybrid_override_rate": override,
        "mean_restore_rate": 0.05,
        "mean_traffic_control_rate": 0.2,
        "mean_invalid_rate": 0.0,
        "mean_critical_block_rate": 0.0,
        "hybrid_override_proposal_type_distribution": json.dumps({"Restore": 2}),
        "hybrid_override_pair_distribution": json.dumps({"Sleep->Restore": 2}),
    }


def test_summarize_computes_overall_and_scenario_confidence_fields():
    overall, scenarios = summarize([_row(-10), _row(-20), _row(-30, "unseen_seed_eval", 0.2)])
    assert overall[0]["n_runs"] == 3
    assert overall[0]["score_mean"] == -20
    assert overall[0]["score_std"] > 0
    assert overall[0]["override_rate_mean"] > 0
    assert len(scenarios) == 2
    assert {row["scenario"] for row in scenarios} == {"default_eval", "unseen_seed_eval"}
