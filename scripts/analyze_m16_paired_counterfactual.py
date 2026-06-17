from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


PAIR_FIELDS = (
    "episode",
    "step",
    "agent",
    "baseline_option",
    "candidate_option",
    "baseline_action_type",
    "candidate_action_type",
    "baseline_reason",
    "candidate_reason",
    "baseline_target",
    "candidate_target",
    "candidate_overridden",
    "candidate_override_reason",
    "reward_baseline",
    "reward_candidate",
    "reward_delta",
    "future5_baseline",
    "future5_candidate",
    "future5_delta",
    "label",
)

SUMMARY_FIELDS = (
    "transition",
    "rows",
    "mean_reward_delta",
    "positive_reward_delta_rate",
    "negative_reward_delta_rate",
    "mean_future5_delta",
    "positive_future5_delta_rate",
    "negative_future5_delta_rate",
    "labels",
    "baseline_reasons",
    "candidate_reasons",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Compare paired M16 counterfactual eval runs.")
    parser.add_argument("--baseline-run", required=True, type=Path)
    parser.add_argument("--candidate-run", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_paired_counterfactual")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    pairs = build_pairs(args.baseline_run, args.candidate_run)
    transition_rows = summarize_transitions(pairs)
    summary = build_summary(args, pairs, transition_rows)
    write_outputs(args.out_dir, summary, pairs, transition_rows)
    print(
        json.dumps(
            {
                "paired_rows": summary["paired_rows"],
                "changed_rows": summary["changed_rows"],
                "mean_reward_delta": summary["mean_reward_delta"],
                "mean_future5_delta": summary["mean_future5_delta"],
                "label_counts": summary["label_counts"],
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    rows = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _mean(values: list[float]) -> float | str:
    return mean(values) if values else ""


def _rate(values: list[bool]) -> float | str:
    return mean([1.0 if value else 0.0 for value in values]) if values else ""


def _top_items(counter: Counter[str], total: int | None = None, limit: int = 6) -> str:
    denom = total if total is not None else sum(counter.values())
    if not denom:
        return ""
    return ";".join(f"{key or '<empty>'}:{count}/{denom}" for key, count in counter.most_common(limit))


def _rewards(run_dir: Path) -> dict[tuple[int, int, str], float]:
    output = {}
    for row in _load_jsonl(run_dir / "episode.jsonl"):
        episode = int(row.get("episode", 0))
        step = int(row.get("step", 0))
        for agent, value in (row.get("rewards") or {}).items():
            output[(episode, step, str(agent))] = _float(value)
    return output


def _future_sum(rewards: dict[tuple[int, int, str], float], episode: int, step: int, agent: str, window: int) -> float:
    return sum(rewards.get((episode, next_step, agent), 0.0) for next_step in range(step, step + window))


def _target(option_target: dict[str, Any], selection: dict[str, Any]) -> str:
    if option_target.get("target_entity") or selection.get("trigger_budget_original_target"):
        return str(option_target.get("target_entity") or selection.get("trigger_budget_original_target"))
    source = option_target.get("source_zone") or ""
    target = option_target.get("target_zone") or ""
    if source or target:
        return f"{source}->{target}"
    return "global"


def _flatten_actions(run_dir: Path) -> dict[tuple[int, int, str], dict[str, Any]]:
    output = {}
    for record in _load_jsonl(run_dir / "action_selection.jsonl"):
        episode = int(record.get("episode", 0))
        step = int(record.get("step", 0))
        for agent, mapped in (record.get("mapped_actions") or {}).items():
            output[(episode, step, str(agent))] = mapped
    return output


def _option(mapped: dict[str, Any]) -> str:
    return str((mapped.get("option_target") or {}).get("option") or "")


def _action_type(mapped: dict[str, Any]) -> str:
    return str((mapped.get("action") or {}).get("action_type") or "")


def _reason(mapped: dict[str, Any]) -> str:
    return str((mapped.get("selection") or {}).get("selected_evidence_reason") or "")


def _label(reward_delta: float, future_delta: float) -> str:
    if reward_delta > 0.0 and future_delta > 0.0:
        return "helpful"
    if reward_delta < 0.0 and future_delta < 0.0:
        return "harmful"
    if reward_delta == 0.0 and future_delta == 0.0:
        return "neutral"
    return "mixed"


def build_pairs(baseline_run: Path, candidate_run: Path) -> list[dict[str, Any]]:
    baseline_actions = _flatten_actions(baseline_run)
    candidate_actions = _flatten_actions(candidate_run)
    baseline_rewards = _rewards(baseline_run)
    candidate_rewards = _rewards(candidate_run)
    keys = sorted(set(baseline_actions) & set(candidate_actions))
    rows = []
    for episode, step, agent in keys:
        base = baseline_actions[(episode, step, agent)]
        cand = candidate_actions[(episode, step, agent)]
        base_selection = base.get("selection") or {}
        cand_selection = cand.get("selection") or {}
        base_target = _target(base.get("option_target") or {}, base_selection)
        cand_target = _target(cand.get("option_target") or {}, cand_selection)
        reward_base = baseline_rewards.get((episode, step, agent), 0.0)
        reward_cand = candidate_rewards.get((episode, step, agent), 0.0)
        future_base = _future_sum(baseline_rewards, episode, step, agent, 5)
        future_cand = _future_sum(candidate_rewards, episode, step, agent, 5)
        reward_delta = reward_cand - reward_base
        future_delta = future_cand - future_base
        rows.append(
            {
                "episode": episode,
                "step": step,
                "agent": agent,
                "baseline_option": _option(base),
                "candidate_option": _option(cand),
                "baseline_action_type": _action_type(base),
                "candidate_action_type": _action_type(cand),
                "baseline_reason": _reason(base),
                "candidate_reason": _reason(cand),
                "baseline_target": base_target,
                "candidate_target": cand_target,
                "candidate_overridden": int(bool(cand_selection.get("trigger_budget_overridden", False))),
                "candidate_override_reason": str(cand_selection.get("trigger_budget_override_reason") or ""),
                "reward_baseline": reward_base,
                "reward_candidate": reward_cand,
                "reward_delta": reward_delta,
                "future5_baseline": future_base,
                "future5_candidate": future_cand,
                "future5_delta": future_delta,
                "label": _label(reward_delta, future_delta),
            }
        )
    return rows


def summarize_transitions(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        transition = f"{row['baseline_option']}->{row['candidate_option']}"
        grouped[transition].append(row)
    output = []
    for transition, group in sorted(grouped.items()):
        reward_deltas = [_float(row["reward_delta"]) for row in group]
        future_deltas = [_float(row["future5_delta"]) for row in group]
        output.append(
            {
                "transition": transition,
                "rows": len(group),
                "mean_reward_delta": _mean(reward_deltas),
                "positive_reward_delta_rate": _rate([value > 0 for value in reward_deltas]),
                "negative_reward_delta_rate": _rate([value < 0 for value in reward_deltas]),
                "mean_future5_delta": _mean(future_deltas),
                "positive_future5_delta_rate": _rate([value > 0 for value in future_deltas]),
                "negative_future5_delta_rate": _rate([value < 0 for value in future_deltas]),
                "labels": _top_items(Counter(str(row["label"]) for row in group), len(group)),
                "baseline_reasons": _top_items(Counter(str(row["baseline_reason"]) for row in group), len(group)),
                "candidate_reasons": _top_items(Counter(str(row["candidate_reason"]) for row in group), len(group)),
            }
        )
    return output


def build_summary(args: argparse.Namespace, rows: list[dict[str, Any]], transition_rows: list[dict[str, Any]]) -> dict[str, Any]:
    changed = [row for row in rows if row["baseline_option"] != row["candidate_option"]]
    reward_deltas = [_float(row["reward_delta"]) for row in rows]
    future_deltas = [_float(row["future5_delta"]) for row in rows]
    baseline_summary = _read_json(args.baseline_run / "m16_bc_summary.json")
    candidate_summary = _read_json(args.candidate_run / "m16_bc_summary.json")
    return {
        "label": args.label,
        "baseline_run": str(args.baseline_run),
        "candidate_run": str(args.candidate_run),
        "baseline_score": baseline_summary.get("mean_step_mean_reward_score"),
        "candidate_score": candidate_summary.get("mean_step_mean_reward_score"),
        "score_delta": _float(candidate_summary.get("mean_step_mean_reward_score"))
        - _float(baseline_summary.get("mean_step_mean_reward_score")),
        "paired_rows": len(rows),
        "changed_rows": len(changed),
        "changed_rate": len(changed) / max(1, len(rows)),
        "mean_reward_delta": _mean(reward_deltas),
        "mean_future5_delta": _mean(future_deltas),
        "positive_reward_delta_rate": _rate([value > 0 for value in reward_deltas]),
        "negative_reward_delta_rate": _rate([value < 0 for value in reward_deltas]),
        "positive_future5_delta_rate": _rate([value > 0 for value in future_deltas]),
        "negative_future5_delta_rate": _rate([value < 0 for value in future_deltas]),
        "label_counts": dict(Counter(str(row["label"]) for row in rows)),
        "changed_label_counts": dict(Counter(str(row["label"]) for row in changed)),
        "transition_summary": transition_rows,
    }


def write_outputs(
    out_dir: Path,
    summary: dict[str, Any],
    pair_rows: list[dict[str, Any]],
    transition_rows: list[dict[str, Any]],
) -> None:
    _write_csv(out_dir / "m16_paired_counterfactual_rows.csv", pair_rows, PAIR_FIELDS)
    _write_csv(out_dir / "m16_paired_counterfactual_transition_summary.csv", transition_rows, SUMMARY_FIELDS)
    (out_dir / "m16_paired_counterfactual_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary), encoding="utf-8")


def _write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: tuple[str, ...]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(summary: dict[str, Any]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- baseline_score: {summary['baseline_score']}",
        f"- candidate_score: {summary['candidate_score']}",
        f"- score_delta: {summary['score_delta']}",
        f"- paired_rows: {summary['paired_rows']}",
        f"- changed_rows: {summary['changed_rows']}",
        f"- changed_rate: {summary['changed_rate']}",
        f"- mean_reward_delta: {summary['mean_reward_delta']}",
        f"- mean_future5_delta: {summary['mean_future5_delta']}",
        f"- label_counts: `{json.dumps(summary['label_counts'], ensure_ascii=False, sort_keys=True)}`",
        f"- changed_label_counts: `{json.dumps(summary['changed_label_counts'], ensure_ascii=False, sort_keys=True)}`",
        "",
        "## Transitions",
        "",
    ]
    for row in summary["transition_summary"]:
        lines.append(
            f"- `{row['transition']}` rows={row['rows']} "
            f"mean_delta={row['mean_reward_delta']} future5_delta={row['mean_future5_delta']} "
            f"labels=`{row['labels']}`"
        )
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
