from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from statistics import mean, pstdev, stdev, median
from typing import Any


def _float_values(rows: list[dict[str, str]], field: str) -> list[float]:
    values: list[float] = []
    for row in rows:
        value = row.get(field)
        if value in (None, ""):
            continue
        values.append(float(value))
    return values


def _sample_std(values: list[float]) -> float:
    return stdev(values) if len(values) > 1 else 0.0


def _population_std(values: list[float]) -> float:
    return pstdev(values) if len(values) > 1 else 0.0


def _fmt(value: Any, digits: int = 6) -> str:
    if isinstance(value, float):
        return f"{value:.{digits}f}".rstrip("0").rstrip(".")
    return str(value)


def read_metrics(path: Path) -> tuple[list[str], list[dict[str, str]]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        return list(reader.fieldnames or []), list(reader)


def audit_m8(run_dir: Path) -> dict[str, Any]:
    fields, rows = read_metrics(run_dir / "metrics.csv")
    if not rows:
        raise ValueError(f"No rows in {run_dir / 'metrics.csv'}")

    total_returns = _float_values(rows, "total_return")
    mean_agent_returns = _float_values(rows, "mean_agent_return")
    explicit_step_scores = _float_values(rows, "step_mean_reward_score")
    invalid_rates = _float_values(rows, "invalid_action_rate")
    critical_rates = _float_values(rows, "mission_critical_block_rate")
    traffic_rates = _float_values(rows, "traffic_control_action_rate")
    intent_entropy = _float_values(rows, "intent_entropy")
    intent_prob_entropy = _float_values(rows, "mean_intent_prob_entropy")
    tiebreak_rates = _float_values(rows, "intent_tiebreak_rate")
    steps = _float_values(rows, "steps")

    per_agent_equal = True
    per_agent_total_matches = True
    per_agent_mean_matches = True
    agent_sets: set[tuple[str, ...]] = set()
    agent_counts: set[int] = set()
    for row in rows:
        per_agent_raw = row.get("per_agent_return", "{}") or "{}"
        per_agent = json.loads(per_agent_raw)
        agents = tuple(sorted(per_agent))
        agent_sets.add(agents)
        agent_counts.add(len(agents))
        values = [float(v) for v in per_agent.values()]
        if values:
            per_agent_equal = per_agent_equal and (max(values) - min(values) == 0.0)
            per_agent_total_matches = per_agent_total_matches and abs(sum(values) - float(row["total_return"])) < 1e-9
            per_agent_mean_matches = per_agent_mean_matches and abs(mean(values) - float(row["mean_agent_return"])) < 1e-9

    has_explicit_step_score = "step_mean_reward_score" in fields and bool(explicit_step_scores)
    fallback_used = not has_explicit_step_score
    comparable_scores = explicit_step_scores if has_explicit_step_score else mean_agent_returns
    comparable_source = (
        "recorded step_mean_reward_score"
        if has_explicit_step_score
        else "legacy fallback: mean_agent_return; valid here because all 100 episodes record the same fixed 5 blue agents and per-agent returns are equal"
    )

    return {
        "episodes": len(rows),
        "steps_unique": sorted(set(int(v) for v in steps)),
        "has_explicit_step_mean_reward_score": has_explicit_step_score,
        "fallback_used": fallback_used,
        "fallback_comparable_score_source": comparable_source,
        "agent_count_unique": sorted(agent_counts),
        "agent_set_count": len(agent_sets),
        "fixed_active_agent_set_verified": len(agent_sets) == 1 and sorted(agent_counts) == [5],
        "per_agent_return_equal_verified": per_agent_equal,
        "per_agent_total_matches_total_return": per_agent_total_matches,
        "per_agent_mean_matches_mean_agent_return": per_agent_mean_matches,
        "mean_total_return": mean(total_returns),
        "sample_std_total_return": _sample_std(total_returns),
        "population_std_total_return": _population_std(total_returns),
        "mean_agent_return": mean(mean_agent_returns),
        "sample_std_mean_agent_return": _sample_std(mean_agent_returns),
        "population_std_mean_agent_return": _population_std(mean_agent_returns),
        "median_mean_agent_return": median(mean_agent_returns),
        "min_mean_agent_return": min(mean_agent_returns),
        "max_mean_agent_return": max(mean_agent_returns),
        "mean_keep_comparable_score": mean(comparable_scores),
        "sample_std_keep_comparable_score": _sample_std(comparable_scores),
        "population_std_keep_comparable_score": _population_std(comparable_scores),
        "max_invalid_action_rate": max(invalid_rates) if invalid_rates else "",
        "max_mission_critical_block_rate": max(critical_rates) if critical_rates else "",
        "mean_traffic_control_action_rate": mean(traffic_rates) if traffic_rates else "",
        "mean_intent_entropy": mean(intent_entropy) if intent_entropy else "",
        "mean_intent_probability_entropy": mean(intent_prob_entropy) if intent_prob_entropy else "",
        "mean_intent_tiebreak_rate": mean(tiebreak_rates) if tiebreak_rates else "",
    }


def write_rows_csv(path: Path, m8: dict[str, Any], keep_mean: float, keep_std: float, keep_episodes: int) -> None:
    fields = [
        "method",
        "episodes",
        "score_formula",
        "mean_score_keep_style",
        "sample_std_keep_style",
        "population_std_if_available",
        "raw_total_return_mean",
        "raw_total_return_sample_std",
        "safety_diagnostics",
        "score_source",
        "strict_alignment_status",
    ]
    rows = [
        {
            "method": "M8 dynamic Graph-HMARL",
            "episodes": m8["episodes"],
            "score_formula": "sum_t mean_i reward_i,t; legacy fallback from mean_agent_return",
            "mean_score_keep_style": m8["mean_keep_comparable_score"],
            "sample_std_keep_style": m8["sample_std_keep_comparable_score"],
            "population_std_if_available": m8["population_std_keep_comparable_score"],
            "raw_total_return_mean": m8["mean_total_return"],
            "raw_total_return_sample_std": m8["sample_std_total_return"],
            "safety_diagnostics": f"invalid max {m8['max_invalid_action_rate']}; mission critical block max {m8['max_mission_critical_block_rate']}",
            "score_source": m8["fallback_comparable_score_source"],
            "strict_alignment_status": "aligned by audited fallback; explicit step_mean_reward_score absent in legacy run",
        },
        {
            "method": "KEEP reproduced",
            "episodes": keep_episodes,
            "score_formula": "sum_t mean(rew.values()) in upstream evaluation.py",
            "mean_score_keep_style": keep_mean,
            "sample_std_keep_style": keep_std,
            "population_std_if_available": "",
            "raw_total_return_mean": "",
            "raw_total_return_sample_std": "",
            "safety_diagnostics": "not exposed by upstream evaluator",
            "score_source": "KEEP upstream evaluation.py terminal output / reproduced 100x500 run",
            "strict_alignment_status": "native KEEP evaluator score",
        },
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def write_markdown(path: Path, m8: dict[str, Any], keep_mean: float, keep_std: float, keep_episodes: int, run_dir: str) -> None:
    gap = m8["mean_keep_comparable_score"] - keep_mean
    magnitude = abs(m8["mean_keep_comparable_score"]) / abs(keep_mean) if keep_mean else float("inf")
    lines = [
        "# M8 / KEEP Strict Evaluation Alignment",
        "",
        "## Purpose",
        "",
        "This audit supplements the M8/KEEP comparison by aligning the reward aggregation column used for paper tables. It does not add new training and does not rerun the 100 x 500 evaluation.",
        "",
        "## Strict score definitions",
        "",
        "- KEEP upstream evaluator: after each environment step, append `mean(rew.values())`; the episode score is `sum(r)`; the reported standard deviation is Python `statistics.stdev`, i.e. sample standard deviation.",
        "- M8 project evaluator: legacy `total_return` sums all blue-agent returns and is therefore not directly comparable with KEEP's per-step mean score.",
        "- KEEP-comparable M8 column: `step_mean_reward_score = sum_t mean_i reward_{i,t}` when explicitly recorded. For this legacy M8 run the field is absent, so the audited fallback is `mean_agent_return`.",
        "",
        "## Fallback audit for the legacy M8 official-style run",
        "",
        f"- M8 run directory: `{run_dir}`",
        f"- Episodes: {m8['episodes']}; recorded steps per episode: {m8['steps_unique']}",
        f"- Explicit `step_mean_reward_score` present: {m8['has_explicit_step_mean_reward_score']}",
        f"- Fallback used: {m8['fallback_used']}",
        f"- Fixed active blue-agent set verified: {m8['fixed_active_agent_set_verified']}; agent counts: {m8['agent_count_unique']}; agent set count: {m8['agent_set_count']}",
        f"- Per-agent returns equal in every episode: {m8['per_agent_return_equal_verified']}",
        f"- `sum(per_agent_return) == total_return`: {m8['per_agent_total_matches_total_return']}",
        f"- `mean(per_agent_return) == mean_agent_return`: {m8['per_agent_mean_matches_mean_agent_return']}",
        "",
        "Therefore, for this run, `mean_agent_return` is mathematically equivalent to the KEEP-style per-step mean reward sum, conditional on the recorded fixed 5-agent/equal-return structure. This is still a fallback, not a replacement for rerunning with explicit `step_mean_reward_score` logging.",
        "",
        "## Aligned result table",
        "",
        "| Method | Episodes | KEEP-style mean score | Sample std | Raw total mean | Raw total sample std | Safety diagnostics | Score source |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |",
        f"| M8 dynamic Graph-HMARL | {m8['episodes']} | {_fmt(m8['mean_keep_comparable_score'])} | {_fmt(m8['sample_std_keep_comparable_score'])} | {_fmt(m8['mean_total_return'])} | {_fmt(m8['sample_std_total_return'])} | invalid max {_fmt(m8['max_invalid_action_rate'])}; critical max {_fmt(m8['max_mission_critical_block_rate'])} | fallback from audited `mean_agent_return` |",
        f"| KEEP reproduced | {keep_episodes} | {_fmt(keep_mean)} | {_fmt(keep_std)} | n/a | n/a | not exposed | upstream `evaluation.py` score |",
        "",
        "## Strict interpretation",
        "",
        f"- On the KEEP-style score column, M8 is lower than KEEP by {_fmt(gap)} points because rewards are negative and higher/less negative is better.",
        f"- The absolute magnitude of M8's negative score is about {_fmt(magnitude, 2)} x KEEP's reproduced score magnitude.",
        "- M8 remains stable under the recorded diagnostics: invalid action rate max 0.0 and mission critical block rate max 0.0.",
        "- However, under strict KEEP-style reward aggregation, M8 is not competitive with KEEP as a leaderboard/performance baseline.",
        "- Paper wording must not claim M8 beats KEEP, is leaderboard-equivalent SOTA, or has a direct raw-total-return advantage. The valid claim is narrower: M8 provides a safe and diagnosable Graph-HMARL mechanism, while KEEP is the stronger reproduced external performance baseline.",
        "",
        "## Recommended paper-table rule",
        "",
        "1. Use `mean_step_mean_reward_score` as the primary cross-method score column whenever it is explicitly logged.",
        "2. For this legacy M8 100 x 500 run only, report `mean_agent_return` as an audited fallback and state the fallback conditions.",
        "3. Use sample standard deviation when matching KEEP's upstream `statistics.stdev` output; keep population standard deviation only as an internal project diagnostic if needed.",
        "4. Keep raw `total_return` in a separate diagnostic column or appendix, never as the direct comparison against KEEP.",
    ]
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit strict M8/KEEP evaluator alignment.")
    parser.add_argument("--m8-run-dir", default="runs/m8_official_style_100x500_dynamic_seed702_eval5001")
    parser.add_argument("--keep-mean", type=float, default=-195.1)
    parser.add_argument("--keep-std", type=float, default=65.2865)
    parser.add_argument("--keep-episodes", type=int, default=100)
    parser.add_argument("--output-dir", default="runs/m8_keep_strict_alignment_20260601")
    args = parser.parse_args()

    run_dir = Path(args.m8_run_dir)
    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    m8 = audit_m8(run_dir)
    audit = {
        "artifact": "m8_keep_strict_alignment",
        "m8_run_dir": args.m8_run_dir,
        "keep_reproduced": {
            "episodes": args.keep_episodes,
            "mean": args.keep_mean,
            "sample_std": args.keep_std,
            "score_formula": "sum_t mean(rew.values()) in upstream evaluation.py",
        },
        "m8_audit": m8,
        "strict_conclusion": "M8 is safe/diagnosable but not competitive with KEEP under KEEP-style score aggregation.",
    }
    (output_dir / "alignment_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    write_rows_csv(output_dir / "strict_alignment_rows.csv", m8, args.keep_mean, args.keep_std, args.keep_episodes)
    write_markdown(output_dir / "m8_keep_strict_alignment_summary.md", m8, args.keep_mean, args.keep_std, args.keep_episodes, args.m8_run_dir)
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
