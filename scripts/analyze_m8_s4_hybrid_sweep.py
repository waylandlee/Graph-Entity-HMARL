from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any

M8_S4_E1_OVERALL = -6754.2
M8_S4_E1_SCENARIO = {
    "default_eval": -7304.0,
    "mission_preference_shift": -7152.0,
    "unseen_seed_eval": -5806.5,
}
S4_R1_HYBRID_OVERALL = -4597.8
S4_R1_RULE_OVERALL = -3010.2
KEEP_STRICT_SCORE = -195.1


def _as_float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _json_counter_text(counter: Counter[str]) -> str:
    return json.dumps(dict(counter), ensure_ascii=False, sort_keys=True)


def analyze_action_selection(path: Path) -> dict[str, Any]:
    total = 0
    enabled = 0
    overrides = 0
    selected_types: Counter[str] = Counter()
    proposal_types: Counter[str] = Counter()
    final_types: Counter[str] = Counter()
    override_proposal_types: Counter[str] = Counter()
    override_pairs: Counter[str] = Counter()
    mode_counts: Counter[str] = Counter()
    proposal_name_counts: Counter[str] = Counter()

    if not path.exists():
        return {
            "action_selection_rows": 0,
            "hybrid_enabled_rows": 0,
            "hybrid_override_count": 0,
            "hybrid_override_rate": 0.0,
            "hybrid_selected_type_distribution": {},
            "hybrid_proposal_type_distribution": {},
            "hybrid_final_type_distribution": {},
            "hybrid_override_proposal_type_distribution": {},
            "hybrid_override_pair_distribution": {},
            "hybrid_override_mode_distribution": {},
            "hybrid_proposal_name_distribution": {},
        }

    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            total += 1
            try:
                record = json.loads(line)
            except json.JSONDecodeError:
                continue
            hybrid = record.get("scenario4_hybrid_proposal") or {}
            if not hybrid.get("enabled"):
                continue
            enabled += 1
            selected_type = str(hybrid.get("selected_action_type") or "unknown")
            proposal_type = str(hybrid.get("proposal_action_type") or "unknown")
            final_type = str((record.get("final_action") or {}).get("action_type") or hybrid.get("proposal_action_type") or "unknown")
            selected_types[selected_type] += 1
            proposal_types[proposal_type] += 1
            final_types[final_type] += 1
            mode_counts[str(hybrid.get("override_mode") or "unknown")] += 1
            proposal_name_counts[str(hybrid.get("proposal") or "unknown")] += 1
            if hybrid.get("override_applied"):
                overrides += 1
                override_proposal_types[proposal_type] += 1
                override_pairs[f"{selected_type}->{proposal_type}"] += 1

    return {
        "action_selection_rows": total,
        "hybrid_enabled_rows": enabled,
        "hybrid_override_count": overrides,
        "hybrid_override_rate": overrides / max(1, enabled),
        "hybrid_selected_type_distribution": dict(selected_types),
        "hybrid_proposal_type_distribution": dict(proposal_types),
        "hybrid_final_type_distribution": dict(final_types),
        "hybrid_override_proposal_type_distribution": dict(override_proposal_types),
        "hybrid_override_pair_distribution": dict(override_pairs),
        "hybrid_override_mode_distribution": dict(mode_counts),
        "hybrid_proposal_name_distribution": dict(proposal_name_counts),
    }


def load_eval_rows(aggregate_dir: Path, tag: str) -> list[dict[str, Any]]:
    path = aggregate_dir / f"{tag}_eval_runs.csv"
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def build_compact_rows(eval_rows: list[dict[str, Any]], runs_dir: Path) -> list[dict[str, Any]]:
    compact: list[dict[str, Any]] = []
    for row in eval_rows:
        run_id = row["run_id"]
        scenario = row.get("eval_scenario", "")
        score = _as_float(row.get("mean_step_mean_reward_score"))
        action_stats = analyze_action_selection(runs_dir / run_id / "action_selection.jsonl")
        compact.append(
            {
                "run_id": run_id,
                "variant": row.get("ablation", ""),
                "scenario": scenario,
                "proposal": _first_key(action_stats["hybrid_proposal_name_distribution"]),
                "override_mode": _first_key(action_stats["hybrid_override_mode_distribution"]),
                "mean_step_score": score,
                "delta_vs_m8_s4_e1_scenario": score - M8_S4_E1_SCENARIO.get(scenario, M8_S4_E1_OVERALL),
                "gap_to_keep": score - KEEP_STRICT_SCORE,
                "mean_restore_rate": _as_float(row.get("mean_restore_action_rate")),
                "mean_traffic_control_rate": _as_float(row.get("mean_traffic_control_action_rate")),
                "mean_invalid_rate": _as_float(row.get("mean_invalid_action_rate")),
                "mean_critical_block_rate": _as_float(row.get("mean_mission_critical_block_rate")),
                "mean_intent_entropy": _as_float(row.get("mean_intent_entropy")),
                "mean_agent_intent_collapse_count": _as_float(row.get("mean_agent_intent_collapse_count")),
                "mean_intent_prob_entropy": _as_float(row.get("mean_intent_prob_entropy")),
                "hybrid_override_rate": action_stats["hybrid_override_rate"],
                "hybrid_override_count": action_stats["hybrid_override_count"],
                "hybrid_enabled_rows": action_stats["hybrid_enabled_rows"],
                "hybrid_override_proposal_type_distribution": _json_counter_text(
                    Counter(action_stats["hybrid_override_proposal_type_distribution"])
                ),
                "hybrid_override_pair_distribution": _json_counter_text(
                    Counter(action_stats["hybrid_override_pair_distribution"])
                ),
                "hybrid_proposal_type_distribution": _json_counter_text(
                    Counter(action_stats["hybrid_proposal_type_distribution"])
                ),
                "hybrid_final_type_distribution": _json_counter_text(
                    Counter(action_stats["hybrid_final_type_distribution"])
                ),
            }
        )
    return compact


def _first_key(mapping: dict[str, Any]) -> str:
    if not mapping:
        return ""
    return sorted(mapping, key=lambda key: (-int(mapping[key]), key))[0]


def summarize_variants(compact_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in compact_rows:
        grouped[str(row["variant"])].append(row)
    summary: list[dict[str, Any]] = []
    for variant, rows in sorted(grouped.items()):
        scenario_scores = {row["scenario"]: float(row["mean_step_score"]) for row in rows}
        overall = mean(float(row["mean_step_score"]) for row in rows)
        summary.append(
            {
                "variant": variant,
                "proposal": _majority(rows, "proposal"),
                "override_mode": _majority(rows, "override_mode"),
                "n_runs": len(rows),
                "overall_step_score": overall,
                "delta_vs_m8_s4_e1": overall - M8_S4_E1_OVERALL,
                "delta_vs_s4_r1_hybrid": overall - S4_R1_HYBRID_OVERALL,
                "delta_vs_s4_r1_rule": overall - S4_R1_RULE_OVERALL,
                "gap_to_keep": overall - KEEP_STRICT_SCORE,
                "default_score": scenario_scores.get("default_eval", ""),
                "mission_score": scenario_scores.get("mission_preference_shift", ""),
                "unseen_score": scenario_scores.get("unseen_seed_eval", ""),
                "restore_rate": mean(float(row["mean_restore_rate"]) for row in rows),
                "traffic_control_rate": mean(float(row["mean_traffic_control_rate"]) for row in rows),
                "invalid_rate": mean(float(row["mean_invalid_rate"]) for row in rows),
                "critical_block_rate": mean(float(row["mean_critical_block_rate"]) for row in rows),
                "intent_collapse_count": mean(float(row["mean_agent_intent_collapse_count"]) for row in rows),
                "hybrid_override_rate": mean(float(row["hybrid_override_rate"]) for row in rows),
                "hybrid_override_count": sum(int(row["hybrid_override_count"]) for row in rows),
                "hybrid_enabled_rows": sum(int(row["hybrid_enabled_rows"]) for row in rows),
                "override_proposal_types": _merge_json_counters(rows, "hybrid_override_proposal_type_distribution"),
                "override_pairs": _merge_json_counters(rows, "hybrid_override_pair_distribution"),
            }
        )
    summary.sort(key=lambda row: float(row["overall_step_score"]), reverse=True)
    return summary


def _majority(rows: list[dict[str, Any]], key: str) -> str:
    counter = Counter(str(row.get(key, "")) for row in rows)
    counter.pop("", None)
    return counter.most_common(1)[0][0] if counter else ""


def _merge_json_counters(rows: list[dict[str, Any]], key: str) -> str:
    counter: Counter[str] = Counter()
    for row in rows:
        raw = row.get(key) or "{}"
        try:
            counter.update(json.loads(str(raw)))
        except json.JSONDecodeError:
            continue
    return _json_counter_text(counter)


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_markdown(path: Path, tag: str, summary_rows: list[dict[str, Any]], compact_rows: list[dict[str, Any]]) -> None:
    best = summary_rows[0] if summary_rows else {}
    lines = [
        f"# M8-S4 S4-R1b rollout-time fair hybrid sweep",
        "",
        "This diagnostic parses evaluation metrics plus `action_selection.jsonl` to report fair rule-proposal override rates separately from mediator interventions. No KEEP traces/weights, hidden state, future red action, or reward/evaluator changes are used.",
        "",
        "## Best variant",
        "",
    ]
    if best:
        lines.extend(
            [
                f"- Variant: `{best['variant']}`",
                f"- Overall step score: `{float(best['overall_step_score']):.1f}`",
                f"- Delta vs M8 S4-E1 `-6754.2`: `{float(best['delta_vs_m8_s4_e1']):+.1f}`",
                f"- Delta vs previous S4-R1 hybrid `-4597.8`: `{float(best['delta_vs_s4_r1_hybrid']):+.1f}`",
                f"- Delta vs S4-R1 pure rule `-3010.2`: `{float(best['delta_vs_s4_r1_rule']):+.1f}`",
                f"- Gap to KEEP strict `-195.1`: `{float(best['gap_to_keep']):+.1f}`",
                f"- Hybrid override rate: `{float(best['hybrid_override_rate']):.3f}` ({int(best['hybrid_override_count'])}/{int(best['hybrid_enabled_rows'])})",
                f"- Restore / traffic-control rate: `{float(best['restore_rate']):.3f}` / `{float(best['traffic_control_rate']):.3f}`",
                f"- Invalid / critical block: `{float(best['invalid_rate']):.3f}` / `{float(best['critical_block_rate']):.3f}`",
            ]
        )
    lines.extend(
        [
            "",
            "## Variant summary",
            "",
            "| Variant | Overall | Δ vs M8 | Δ vs S4-R1 hybrid | Default | Mission | Unseen | Override rate | Restore | Traffic | Invalid | Critical |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in summary_rows:
        lines.append(
            f"| `{row['variant']}` | {float(row['overall_step_score']):.1f} | {float(row['delta_vs_m8_s4_e1']):+.1f} | "
            f"{float(row['delta_vs_s4_r1_hybrid']):+.1f} | {_fmt(row['default_score'])} | {_fmt(row['mission_score'])} | {_fmt(row['unseen_score'])} | "
            f"{float(row['hybrid_override_rate']):.3f} | {float(row['restore_rate']):.3f} | {float(row['traffic_control_rate']):.3f} | "
            f"{float(row['invalid_rate']):.3f} | {float(row['critical_block_rate']):.3f} |"
        )
    lines.extend(
        [
            "",
            "## Interpretation template",
            "",
            "- Variants with high score and low override rate are stronger as paper-friendly fair hybrid evidence; high override rate should be described as rule-proposal control, not as a learned-policy improvement.",
            "- If all variants remain below S4-R1 pure rule, the bottleneck is still policy timing/target selection rather than safety masking.",
            "- A follow-up confirmation matrix should only be run for variants that improve reward without unsafe invalid/critical-block behavior and with a disclosed, bounded override rate.",
            "",
            f"Artifacts: `{tag}_s4_r1b_runs_compact.csv`, `{tag}_s4_r1b_variant_summary.csv`.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _fmt(value: Any) -> str:
    if value in (None, ""):
        return ""
    try:
        return f"{float(value):.1f}"
    except (TypeError, ValueError):
        return str(value)


def main() -> int:
    parser = argparse.ArgumentParser(description="Analyze S4-R1b fair hybrid sweep intervention rates and reward metrics.")
    parser.add_argument("--runs-dir", default="runs")
    parser.add_argument("--aggregate-dir", required=True)
    parser.add_argument("--tag", required=True)
    args = parser.parse_args()

    runs_dir = Path(args.runs_dir)
    aggregate_dir = Path(args.aggregate_dir)
    eval_rows = load_eval_rows(aggregate_dir, args.tag)
    compact_rows = build_compact_rows(eval_rows, runs_dir)
    summary_rows = summarize_variants(compact_rows)
    write_csv(aggregate_dir / f"{args.tag}_s4_r1b_runs_compact.csv", compact_rows)
    write_csv(aggregate_dir / f"{args.tag}_s4_r1b_variant_summary.csv", summary_rows)
    write_markdown(aggregate_dir / f"{args.tag}_s4_r1b_diagnostic_summary.md", args.tag, summary_rows, compact_rows)
    print(f"compact_rows={len(compact_rows)}")
    print(f"variant_rows={len(summary_rows)}")
    print(f"best={summary_rows[0]['variant'] if summary_rows else ''}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
