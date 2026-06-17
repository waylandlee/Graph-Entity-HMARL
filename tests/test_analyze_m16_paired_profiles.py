from scripts.analyze_m16_paired_profiles import build_profiles


def _row(label, *, agent="blue_agent_0", transition="InvestigateHost->MonitorLocal", bucket="11-20"):
    return {
        "label": label,
        "agent": agent,
        "transition": transition,
        "baseline_reason": "no_host_alert",
        "candidate_reason": "no_host_alert",
        "baseline_trigger_family": "no_alert_investigate",
        "baseline_ordinal_bucket": bucket,
        "candidate_override_reason": "max_no_alert_investigate_per_target",
        "baseline_target": "host_a",
        "reward_delta": 1.0 if label == "helpful" else -1.0,
        "future5_delta": 1.0 if label == "helpful" else -1.0,
    }


def test_build_profiles_marks_clean_helpful_profile():
    rows = [_row("helpful") for _ in range(8)] + [_row("mixed")]

    profiles = build_profiles(rows, min_profile_rows=8, clean_rate_threshold=0.75, max_opposite_rate=0.1)

    assert any(row["clean_decision"] == "clean_helpful" for row in profiles)


def test_build_profiles_keeps_mixed_profile_from_becoming_clean():
    rows = [_row("helpful") for _ in range(4)] + [_row("harmful") for _ in range(4)]

    profiles = build_profiles(rows, min_profile_rows=8, clean_rate_threshold=0.75, max_opposite_rate=0.1)

    assert profiles
    assert all(row["clean_decision"] == "mixed_or_weak" for row in profiles)
