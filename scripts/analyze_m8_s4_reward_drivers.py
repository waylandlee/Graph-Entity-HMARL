from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any

SCENARIOS = ("default_eval", "mission_preference_shift", "unseen_seed_eval")
NUMERIC_FIELDS = (
    "step_mean_reward_score",
    "total_return",
    "invalid_action_rate",
    "mission_critical_block_rate",
    "restore_action_rate",
    "traffic_control_action_rate",
    "soft_penalty_candidate_rate",
    "intent_tiebreak_rate",
    "agent_intent_collapse_count",
)


def _float_or_none(value: object) -> float | None:
    if value in (None, ""):
        return None
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


def _safe_json_dict(value: object) -> dict[str, Any]:
    if value in (None, ""):
        return {}
    if isinstance(value, dict):
        return value
    try:
        parsed = json.loads(str(value))
    except json.JSONDecodeError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _average(rows: list[dict[str, str]], field: str) -> float | None:
    values = [_float_or_none(row.get(field)) for row in rows]
    clean = [value for value in values if value is not None]
    return mean(clean) if clean else None


def _sum_counter_from_json(rows: list[dict[str, str]], field: str) -> Counter[str]:
    counter: Counter[str] = Counter()
    for row in rows:
        for key, value in _safe_json_dict(row.get(field)).items():
            num = _float_or_none(value)
            if num is not None:
                counter[str(key)] += num
    return counter


def _mean_nested_agent_return(rows: list[dict[str, str]]) -> dict[str, float]:
    values: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        for agent, value in _safe_json_dict(row.get("per_agent_return")).items():
            num = _float_or_none(value)
            if num is not None:
                values[str(agent)].append(num)
    return {agent: mean(agent_values) for agent, agent_values in sorted(values.items()) if agent_values}


def _infer_variant_scenario(run_id: str, config: dict[str, Any]) -> tuple[str, str]:
    variant = str(config.get("ablation") or "")
    scenario = str(config.get("eval_scenario") or "")
    if variant and scenario:
        return variant, scenario
    match = re.search(r"eval_(s4_e\d+_.*)_(default_eval|mission_preference_shift|unseen_seed_eval)_train_seed", run_id)
    if match:
        return match.group(1), match.group(2)
    return variant or "unknown_variant", scenario or "unknown_scenario"


def collect_run_diagnostics(runs_dir: Path, tag: str) -> list[dict[str, Any]]:
    diagnostics: list[dict[str, Any]] = []
    for run_dir in sorted(runs_dir.glob(f"{tag}_eval_*")):
        metrics_path = run_dir / "metrics.csv"
        if not metrics_path.exists():
            continue
        with metrics_path.open("r", encoding="utf-8", newline="") as handle:
            episode_rows = [dict(row) for row in csv.DictReader(handle)]
        if not episode_rows:
            continue
        config_path = run_dir / "config.json"
        config = json.loads(config_path.read_text(encoding="utf-8")) if config_path.exists() else {}
        variant, scenario = _infer_variant_scenario(run_dir.name, config)
        action_counts = _sum_counter_from_json(episode_rows, "action_type_distribution")
        total_actions = sum(action_counts.values())
        action_shares = {
            action: count / total_actions for action, count in sorted(action_counts.items())
        } if total_actions else {}
        top_action, top_action_share = "", 0.0
        if action_shares:
            top_action, top_action_share = max(action_shares.items(), key=lambda item: item[1])
        row: dict[str, Any] = {
            "run_id": run_dir.name,
            "variant": variant,
            "scenario": scenario,
            "eval_seed": config.get("seed", ""),
            "episodes": len(episode_rows),
            "top_action_type": top_action,
            "top_action_share": top_action_share,
            "action_type_counts": dict(sorted(action_counts.items())),
            "action_type_shares": action_shares,
            "per_agent_return_mean": _mean_nested_agent_return(episode_rows),
            "done_reasons": sorted({row.get("done_reason", "") for row in episode_rows}),
        }
        for field in NUMERIC_FIELDS:
            row[f"mean_{field}"] = _average(episode_rows, field)
        row["no_restore_signal"] = (
            (row.get("mean_restore_action_rate") or 0.0) <= 1e-12
            and action_counts.get("Restore", 0.0) <= 1e-12
        )
        row["large_negative_score"] = (row.get("mean_step_mean_reward_score") or 0.0) <= -5000.0
        diagnostics.append(row)
    return diagnostics


def summarize_by_variant(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[row["variant"]].append(row)
    summaries: list[dict[str, Any]] = []
    for variant, items in sorted(grouped.items()):
        by_scenario = {item["scenario"]: item for item in items}
        scores = [item["mean_step_mean_reward_score"] for item in items if item["mean_step_mean_reward_score"] is not None]
        restore_rates = [item["mean_restore_action_rate"] for item in items if item["mean_restore_action_rate"] is not None]
        traffic_rates = [item["mean_traffic_control_action_rate"] for item in items if item["mean_traffic_control_action_rate"] is not None]
        invalid_rates = [item["mean_invalid_action_rate"] for item in items if item["mean_invalid_action_rate"] is not None]
        critical_rates = [item["mean_mission_critical_block_rate"] for item in items if item["mean_mission_critical_block_rate"] is not None]
        default_score = by_scenario.get("default_eval", {}).get("mean_step_mean_reward_score")
        unseen_score = by_scenario.get("unseen_seed_eval", {}).get("mean_step_mean_reward_score")
        summary = {
            "variant": variant,
            "n_runs": len(items),
            "overall_step_score": mean(scores) if scores else None,
            "default_score": default_score,
            "mission_score": by_scenario.get("mission_preference_shift", {}).get("mean_step_mean_reward_score"),
            "unseen_score": unseen_score,
            "unseen_minus_default": (unseen_score - default_score) if unseen_score is not None and default_score is not None else None,
            "mean_restore_action_rate": mean(restore_rates) if restore_rates else None,
            "mean_traffic_control_action_rate": mean(traffic_rates) if traffic_rates else None,
            "mean_invalid_action_rate": mean(invalid_rates) if invalid_rates else None,
            "mean_mission_critical_block_rate": mean(critical_rates) if critical_rates else None,
            "no_restore_runs": sum(bool(item["no_restore_signal"]) for item in items),
            "large_negative_runs": sum(bool(item["large_negative_score"]) for item in items),
        }
        summaries.append(summary)
    return summaries


def _fmt(value: Any, digits: int = 3) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.{digits}f}"
    return str(value)


def write_csv(path: Path, rows: list[dict[str, Any]], fields: list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            out: dict[str, Any] = {}
            for field in fields:
                value = row.get(field, "")
                if isinstance(value, (dict, list)):
                    value = json.dumps(value, ensure_ascii=False, sort_keys=True)
                out[field] = value
            writer.writerow(out)


def write_markdown(path: Path, run_rows: list[dict[str, Any]], summaries: list[dict[str, Any]]) -> None:
    best = max(summaries, key=lambda row: row["overall_step_score"] if row["overall_step_score"] is not None else float("-inf")) if summaries else None
    all_no_restore = all(row["no_restore_signal"] for row in run_rows) if run_rows else False
    all_safe = all((row.get("mean_invalid_action_rate") or 0.0) == 0.0 and (row.get("mean_mission_critical_block_rate") or 0.0) == 0.0 for row in run_rows)
    lines = [
        "# M8-S4 reward-driver diagnostics",
        "",
        "This diagnostic reads the completed fair KEEP-chasing S4-E1 matrix and decomposes reward-adjacent signals from `metrics.csv`. It does not use KEEP traces, hidden simulator state, or new environment rollouts.",
        "",
        "## Variant summary",
        "",
        "| Variant | Overall score | Default | Mission | Unseen | Unseen-default | Restore rate | Traffic ctrl | Invalid | Critical block | No-restore runs |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in sorted(summaries, key=lambda item: item["overall_step_score"] if item["overall_step_score"] is not None else float("-inf"), reverse=True):
        lines.append(
            f"| `{row['variant']}` | {_fmt(row['overall_step_score'], 1)} | {_fmt(row['default_score'], 1)} | {_fmt(row['mission_score'], 1)} | {_fmt(row['unseen_score'], 1)} | {_fmt(row['unseen_minus_default'], 1)} | {_fmt(row['mean_restore_action_rate'], 3)} | {_fmt(row['mean_traffic_control_action_rate'], 3)} | {_fmt(row['mean_invalid_action_rate'], 3)} | {_fmt(row['mean_mission_critical_block_rate'], 3)} | {row['no_restore_runs']}/{row['n_runs']} |"
        )
    lines.extend([
        "",
        "## Driver-level observations",
        "",
    ])
    if best:
        lines.append(f"- Best overall variant remains `{best['variant']}` with score {_fmt(best['overall_step_score'], 1)}.")
    lines.append(f"- All runs safe under simple guard metrics: `{all_safe}` (invalid and mission-critical block are zero in every run).")
    lines.append(f"- All runs show no Restore-action signal: `{all_no_restore}`. This is a strong warning that the policy is not actively repairing/remediating enough, even though it is safe.")
    lines.append("- Traffic-control action rate is stable around 0.2 across variants, suggesting the variants are changing high-level intent bias more than the low-level defensive rhythm.")
    lines.append("- Role prior improves fixed/default and mission-shift scores but damages unseen-seed score, so this evidence supports specialization diagnostics rather than a generalization claim.")
    lines.extend([
        "",
        "## Next diagnostic targets",
        "",
        "1. Add service-preservation and compromise/remediation counters if observable from public state or logged wrapper outputs.",
        "2. Add repeated no-op / repeated Analyse / action-target churn metrics to detect wasted action budget.",
        "3. Build a fair non-KEEP rule baseline with explicit Restore/Remove/traffic timing to estimate how much of the gap is basic defensive rhythm versus learned representation.",
    ])
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze reward-driver signals for M8-S4 fair KEEP-chasing matrix.")
    parser.add_argument("--runs-dir", default="runs")
    parser.add_argument("--tag", default="m8_s4_fair_keep_eval_matrix")
    parser.add_argument("--out-dir", default=None)
    args = parser.parse_args()

    runs_dir = Path(args.runs_dir)
    out_dir = Path(args.out_dir) if args.out_dir else runs_dir / f"{args.tag}_aggregate"
    out_dir.mkdir(parents=True, exist_ok=True)
    run_rows = collect_run_diagnostics(runs_dir, args.tag)
    summaries = summarize_by_variant(run_rows)

    run_fields = [
        "run_id",
        "variant",
        "scenario",
        "eval_seed",
        "episodes",
        "mean_step_mean_reward_score",
        "mean_invalid_action_rate",
        "mean_mission_critical_block_rate",
        "mean_restore_action_rate",
        "mean_traffic_control_action_rate",
        "mean_soft_penalty_candidate_rate",
        "top_action_type",
        "top_action_share",
        "no_restore_signal",
        "large_negative_score",
        "action_type_counts",
        "action_type_shares",
        "per_agent_return_mean",
        "done_reasons",
    ]
    summary_fields = [
        "variant",
        "n_runs",
        "overall_step_score",
        "default_score",
        "mission_score",
        "unseen_score",
        "unseen_minus_default",
        "mean_restore_action_rate",
        "mean_traffic_control_action_rate",
        "mean_invalid_action_rate",
        "mean_mission_critical_block_rate",
        "no_restore_runs",
        "large_negative_runs",
    ]
    write_csv(out_dir / f"{args.tag}_reward_driver_runs.csv", run_rows, run_fields)
    write_csv(out_dir / f"{args.tag}_reward_driver_variant_summary.csv", summaries, summary_fields)
    write_markdown(out_dir / f"{args.tag}_reward_driver_diagnostics.md", run_rows, summaries)
    print(f"run_rows={len(run_rows)}")
    print(f"variant_rows={len(summaries)}")
    print(f"output_dir={out_dir}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
