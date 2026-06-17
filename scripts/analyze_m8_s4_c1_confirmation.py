from __future__ import annotations

import argparse
import csv
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean, stdev
from typing import Any

from scripts.analyze_m8_s4_hybrid_sweep import build_compact_rows, load_eval_rows, write_csv

M8_S4_E1_OVERALL = -6754.2
S4_R1B_CONFIRM_OVERALL = -2430.1666666666665
S4_R1_RULE_OVERALL = -3010.2
KEEP_STRICT_SCORE = -195.1


def _as_float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _mean(values: list[float]) -> float:
    return mean(values) if values else 0.0


def _std(values: list[float]) -> float:
    return stdev(values) if len(values) >= 2 else 0.0


def _ci95(values: list[float]) -> tuple[float, float, float]:
    if not values:
        return 0.0, 0.0, 0.0
    m = _mean(values)
    if len(values) < 2:
        return m, m, m
    half = 1.96 * _std(values) / math.sqrt(len(values))
    return m - half, m, m + half


def _json_counter(value: str) -> Counter[str]:
    try:
        return Counter(json.loads(value or "{}"))
    except json.JSONDecodeError:
        return Counter()


def summarize(compact_rows: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    by_scenario: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in compact_rows:
        by_scenario[str(row["scenario"])].append(row)

    scenario_summary: list[dict[str, Any]] = []
    for scenario, rows in sorted(by_scenario.items()):
        scores = [_as_float(row["mean_step_score"]) for row in rows]
        overrides = [_as_float(row["hybrid_override_rate"]) for row in rows]
        restore = [_as_float(row["mean_restore_rate"]) for row in rows]
        traffic = [_as_float(row["mean_traffic_control_rate"]) for row in rows]
        invalid = [_as_float(row["mean_invalid_rate"]) for row in rows]
        critical = [_as_float(row["mean_critical_block_rate"]) for row in rows]
        lo, m, hi = _ci95(scores)
        olo, om, ohi = _ci95(overrides)
        scenario_summary.append(
            {
                "scenario": scenario,
                "n_runs": len(rows),
                "score_mean": m,
                "score_std": _std(scores),
                "score_ci95_low": lo,
                "score_ci95_high": hi,
                "override_rate_mean": om,
                "override_rate_std": _std(overrides),
                "override_rate_ci95_low": olo,
                "override_rate_ci95_high": ohi,
                "restore_rate_mean": _mean(restore),
                "traffic_control_rate_mean": _mean(traffic),
                "invalid_rate_mean": _mean(invalid),
                "critical_block_rate_mean": _mean(critical),
            }
        )

    scores = [_as_float(row["mean_step_score"]) for row in compact_rows]
    overrides = [_as_float(row["hybrid_override_rate"]) for row in compact_rows]
    restore = [_as_float(row["mean_restore_rate"]) for row in compact_rows]
    traffic = [_as_float(row["mean_traffic_control_rate"]) for row in compact_rows]
    invalid = [_as_float(row["mean_invalid_rate"]) for row in compact_rows]
    critical = [_as_float(row["mean_critical_block_rate"]) for row in compact_rows]
    override_types: Counter[str] = Counter()
    override_pairs: Counter[str] = Counter()
    for row in compact_rows:
        override_types.update(_json_counter(str(row.get("hybrid_override_proposal_type_distribution", "{}"))))
        override_pairs.update(_json_counter(str(row.get("hybrid_override_pair_distribution", "{}"))))
    lo, m, hi = _ci95(scores)
    olo, om, ohi = _ci95(overrides)
    overall_summary = [
        {
            "n_runs": len(compact_rows),
            "score_mean": m,
            "score_std": _std(scores),
            "score_ci95_low": lo,
            "score_ci95_high": hi,
            "delta_vs_m8_s4_e1": m - M8_S4_E1_OVERALL,
            "delta_vs_s4_r1b_confirm": m - S4_R1B_CONFIRM_OVERALL,
            "delta_vs_s4_r1_rule": m - S4_R1_RULE_OVERALL,
            "gap_to_keep": m - KEEP_STRICT_SCORE,
            "override_rate_mean": om,
            "override_rate_std": _std(overrides),
            "override_rate_ci95_low": olo,
            "override_rate_ci95_high": ohi,
            "restore_rate_mean": _mean(restore),
            "traffic_control_rate_mean": _mean(traffic),
            "invalid_rate_mean": _mean(invalid),
            "critical_block_rate_mean": _mean(critical),
            "override_proposal_types": json.dumps(dict(override_types), ensure_ascii=False, sort_keys=True),
            "override_pairs_top10": json.dumps(dict(override_pairs.most_common(10)), ensure_ascii=False),
        }
    ]
    return overall_summary, scenario_summary


def write_markdown(path: Path, tag: str, overall: dict[str, Any], scenarios: list[dict[str, Any]]) -> None:
    lines = [
        "# M8-S4 S4-C1 multi-seed strict-aligned confirmation",
        "",
        "This S4-C1 report confirms the S4-R1b `rule_always_rm` fair hybrid/controller across multiple eval seed groups. It reports reward and override-rate confidence intervals from the same logged `action_selection.jsonl` evidence used in S4-R1b. No KEEP traces/weights, hidden state, future red action, or reward/evaluator changes are used.",
        "",
        "## Overall",
        "",
        f"- Runs: `{int(overall['n_runs'])}`",
        f"- Score mean ± std: `{overall['score_mean']:.1f} ± {overall['score_std']:.1f}`",
        f"- Score 95% CI: `[{overall['score_ci95_low']:.1f}, {overall['score_ci95_high']:.1f}]`",
        f"- Delta vs M8 S4-E1 `-6754.2`: `{overall['delta_vs_m8_s4_e1']:+.1f}`",
        f"- Delta vs prior S4-R1b confirm `-2430.2`: `{overall['delta_vs_s4_r1b_confirm']:+.1f}`",
        f"- Delta vs S4-R1 pure rule `-3010.2`: `{overall['delta_vs_s4_r1_rule']:+.1f}`",
        f"- Gap to KEEP strict `-195.1`: `{overall['gap_to_keep']:+.1f}`",
        f"- Override rate mean ± std: `{overall['override_rate_mean']:.3f} ± {overall['override_rate_std']:.3f}`",
        f"- Override rate 95% CI: `[{overall['override_rate_ci95_low']:.3f}, {overall['override_rate_ci95_high']:.3f}]`",
        f"- Restore / traffic-control rate: `{overall['restore_rate_mean']:.3f}` / `{overall['traffic_control_rate_mean']:.3f}`",
        f"- Invalid / critical block: `{overall['invalid_rate_mean']:.3f}` / `{overall['critical_block_rate_mean']:.3f}`",
        f"- Override proposal types: `{overall['override_proposal_types']}`",
        "",
        "## By scenario",
        "",
        "| Scenario | n | Score mean | Score std | 95% CI | Override mean | Restore | Traffic | Invalid | Critical |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in scenarios:
        lines.append(
            f"| `{row['scenario']}` | {int(row['n_runs'])} | {row['score_mean']:.1f} | {row['score_std']:.1f} | "
            f"[{row['score_ci95_low']:.1f}, {row['score_ci95_high']:.1f}] | {row['override_rate_mean']:.3f} | "
            f"{row['restore_rate_mean']:.3f} | {row['traffic_control_rate_mean']:.3f} | "
            f"{row['invalid_rate_mean']:.3f} | {row['critical_block_rate_mean']:.3f} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- This is a strict-aligned fair hybrid/controller confirmation, not a pure learned-policy result.",
            "- Stability should be judged jointly by score CI, override-rate CI, and zero invalid/critical-block behavior.",
            "- If the multi-seed mean remains far from KEEP, the correct paper claim is reward-gap reduction and diagnostic controller evidence, not KEEP-level performance.",
            "",
            f"Artifacts: `{tag}_s4_c1_runs_compact.csv`, `{tag}_s4_c1_overall_summary.csv`, `{tag}_s4_c1_scenario_summary.csv`.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze M8-S4 S4-C1 multi-seed confirmation.")
    parser.add_argument("--runs-dir", default="runs")
    parser.add_argument("--aggregate-dir", required=True)
    parser.add_argument("--tag", required=True)
    args = parser.parse_args()
    runs_dir = Path(args.runs_dir)
    aggregate_dir = Path(args.aggregate_dir)
    eval_rows = load_eval_rows(aggregate_dir, args.tag)
    compact_rows = build_compact_rows(eval_rows, runs_dir)
    overall_rows, scenario_rows = summarize(compact_rows)
    write_csv(aggregate_dir / f"{args.tag}_s4_c1_runs_compact.csv", compact_rows)
    write_csv(aggregate_dir / f"{args.tag}_s4_c1_overall_summary.csv", overall_rows)
    write_csv(aggregate_dir / f"{args.tag}_s4_c1_scenario_summary.csv", scenario_rows)
    write_markdown(aggregate_dir / f"{args.tag}_s4_c1_diagnostic_summary.md", args.tag, overall_rows[0], scenario_rows)
    print(f"compact_rows={len(compact_rows)}")
    print(f"score_mean={overall_rows[0]['score_mean']:.3f}")
    print(f"override_rate_mean={overall_rows[0]['override_rate_mean']:.6f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
