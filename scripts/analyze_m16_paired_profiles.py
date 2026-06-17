from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


PROFILE_FIELDS = (
    "profile_family",
    "profile_key",
    "rows",
    "helpful_rows",
    "harmful_rows",
    "mixed_rows",
    "neutral_rows",
    "helpful_rate",
    "harmful_rate",
    "mixed_rate",
    "neutral_rate",
    "mean_reward_delta",
    "mean_future5_delta",
    "clean_decision",
    "distinct_agents",
    "distinct_targets",
    "transitions",
    "baseline_reasons",
    "candidate_reasons",
)


ORDINAL_BUCKETS = (
    (1, 1, "1"),
    (2, 2, "2"),
    (3, 5, "3-5"),
    (6, 10, "6-10"),
    (11, 20, "11-20"),
    (21, 50, "21-50"),
    (51, 100, "51-100"),
    (101, 10**9, "101+"),
)


PROFILE_DEFINITIONS = (
    ("transition", ("transition",)),
    ("transition_reason", ("transition", "baseline_reason", "candidate_reason")),
    ("transition_ordinal", ("transition", "baseline_trigger_family", "baseline_ordinal_bucket")),
    (
        "transition_reason_ordinal",
        ("transition", "baseline_reason", "candidate_reason", "baseline_trigger_family", "baseline_ordinal_bucket"),
    ),
    (
        "override_reason_ordinal",
        ("candidate_override_reason", "baseline_trigger_family", "baseline_ordinal_bucket"),
    ),
    ("agent_transition_ordinal", ("agent", "transition", "baseline_trigger_family", "baseline_ordinal_bucket")),
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mine M16 paired counterfactual profile labels.")
    parser.add_argument("--baseline-run", required=True, type=Path)
    parser.add_argument("--candidate-run", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_paired_profile_diagnostic")
    parser.add_argument("--min-profile-rows", type=int, default=8)
    parser.add_argument("--clean-rate-threshold", type=float, default=0.75)
    parser.add_argument("--max-opposite-rate", type=float, default=0.1)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    rows = build_enriched_pairs(args.baseline_run, args.candidate_run)
    profiles = build_profiles(
        rows,
        min_profile_rows=args.min_profile_rows,
        clean_rate_threshold=args.clean_rate_threshold,
        max_opposite_rate=args.max_opposite_rate,
    )
    summary = build_summary(args, rows, profiles)
    write_outputs(args.out_dir, summary, rows, profiles)
    print(
        json.dumps(
            {
                "rows": len(rows),
                "profiles": len(profiles),
                "clean_helpful_profiles": summary["clean_helpful_profiles"],
                "clean_harmful_profiles": summary["clean_harmful_profiles"],
                "label_counts": summary["label_counts"],
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    if not path.exists():
        return rows
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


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


def _ordinal_bucket(value: int) -> str:
    for low, high, label in ORDINAL_BUCKETS:
        if low <= value <= high:
            return label
    return "unknown"


def _option(mapped: dict[str, Any]) -> str:
    return str((mapped.get("option_target") or {}).get("option") or "")


def _action_type(mapped: dict[str, Any]) -> str:
    return str((mapped.get("action") or {}).get("action_type") or "")


def _selection(mapped: dict[str, Any]) -> dict[str, Any]:
    selection = mapped.get("selection") or {}
    return selection if isinstance(selection, dict) else {}


def _reason(mapped: dict[str, Any]) -> str:
    return str(_selection(mapped).get("selected_evidence_reason") or "")


def _original_option(mapped: dict[str, Any]) -> str:
    selection = _selection(mapped)
    return str(selection.get("trigger_budget_original_option") or _option(mapped))


def _target(mapped: dict[str, Any]) -> str:
    option_target = mapped.get("option_target") or {}
    selection = _selection(mapped)
    if option_target.get("target_entity") or selection.get("trigger_budget_original_target"):
        return str(option_target.get("target_entity") or selection.get("trigger_budget_original_target"))
    source = option_target.get("source_zone") or ""
    target = option_target.get("target_zone") or ""
    if source or target:
        return f"{source}->{target}"
    return "global"


def _trigger_family(original_option: str, reason: str) -> str:
    if original_option == "InvestigateHost" and reason == "no_host_alert":
        return "no_alert_investigate"
    if original_option == "RemoveUserCompromise" and reason == "host_alert":
        return "host_alert_remove"
    if original_option == "RestoreCompromisedHost" and reason == "host_alert":
        return "host_alert_restore"
    if original_option == "BlockRiskyTraffic" and reason == "no_blockable_noncritical_edge":
        return "no_blockable_blockrisk"
    if original_option == "BlockRiskyTraffic" and reason == "blockable_noncritical_edge":
        return "blockable_blockrisk"
    return f"{original_option}:{reason}"


def _flatten_actions(run_dir: Path) -> dict[tuple[int, int, str], dict[str, Any]]:
    output = {}
    for record in _load_jsonl(run_dir / "action_selection.jsonl"):
        episode = int(record.get("episode", 0))
        step = int(record.get("step", 0))
        for agent, mapped in (record.get("mapped_actions") or {}).items():
            output[(episode, step, str(agent))] = mapped
    return output


def _reward_index(run_dir: Path) -> dict[tuple[int, int, str], float]:
    output = {}
    for row in _load_jsonl(run_dir / "episode.jsonl"):
        episode = int(row.get("episode", 0))
        step = int(row.get("step", 0))
        for agent, value in (row.get("rewards") or {}).items():
            output[(episode, step, str(agent))] = _float(value)
    return output


def _future_sum(rewards: dict[tuple[int, int, str], float], episode: int, step: int, agent: str, window: int) -> float:
    return sum(rewards.get((episode, next_step, agent), 0.0) for next_step in range(step, step + window))


def _ordinal_maps(actions: dict[tuple[int, int, str], dict[str, Any]]) -> dict[tuple[int, int, str], tuple[int, str, str]]:
    counters: dict[tuple[int, str, str, str], int] = defaultdict(int)
    output = {}
    for episode, step, agent in sorted(actions):
        mapped = actions[(episode, step, agent)]
        original = _original_option(mapped)
        family = _trigger_family(original, _reason(mapped))
        target = _target(mapped)
        key = (episode, agent, family, target)
        counters[key] += 1
        ordinal = counters[key]
        output[(episode, step, agent)] = (ordinal, _ordinal_bucket(ordinal), family)
    return output


def _label(reward_delta: float, future_delta: float) -> str:
    if reward_delta > 0.0 and future_delta > 0.0:
        return "helpful"
    if reward_delta < 0.0 and future_delta < 0.0:
        return "harmful"
    if reward_delta == 0.0 and future_delta == 0.0:
        return "neutral"
    return "mixed"


def build_enriched_pairs(baseline_run: Path, candidate_run: Path) -> list[dict[str, Any]]:
    baseline_actions = _flatten_actions(baseline_run)
    candidate_actions = _flatten_actions(candidate_run)
    baseline_ordinals = _ordinal_maps(baseline_actions)
    candidate_ordinals = _ordinal_maps(candidate_actions)
    baseline_rewards = _reward_index(baseline_run)
    candidate_rewards = _reward_index(candidate_run)
    rows = []
    for episode, step, agent in sorted(set(baseline_actions) & set(candidate_actions)):
        base = baseline_actions[(episode, step, agent)]
        cand = candidate_actions[(episode, step, agent)]
        baseline_ordinal, baseline_bucket, baseline_family = baseline_ordinals[(episode, step, agent)]
        candidate_ordinal, candidate_bucket, candidate_family = candidate_ordinals[(episode, step, agent)]
        reward_base = baseline_rewards.get((episode, step, agent), 0.0)
        reward_cand = candidate_rewards.get((episode, step, agent), 0.0)
        future_base = _future_sum(baseline_rewards, episode, step, agent, 5)
        future_cand = _future_sum(candidate_rewards, episode, step, agent, 5)
        reward_delta = reward_cand - reward_base
        future_delta = future_cand - future_base
        row = {
            "episode": episode,
            "step": step,
            "agent": agent,
            "transition": f"{_option(base)}->{_option(cand)}",
            "baseline_option": _option(base),
            "candidate_option": _option(cand),
            "baseline_action_type": _action_type(base),
            "candidate_action_type": _action_type(cand),
            "baseline_reason": _reason(base),
            "candidate_reason": _reason(cand),
            "baseline_target": _target(base),
            "candidate_target": _target(cand),
            "baseline_trigger_family": baseline_family,
            "candidate_trigger_family": candidate_family,
            "baseline_ordinal": baseline_ordinal,
            "candidate_ordinal": candidate_ordinal,
            "baseline_ordinal_bucket": baseline_bucket,
            "candidate_ordinal_bucket": candidate_bucket,
            "candidate_overridden": int(bool(_selection(cand).get("trigger_budget_overridden", False))),
            "candidate_override_reason": str(_selection(cand).get("trigger_budget_override_reason") or ""),
            "reward_delta": reward_delta,
            "future5_delta": future_delta,
            "label": _label(reward_delta, future_delta),
        }
        rows.append(row)
    return rows


def build_profiles(
    rows: list[dict[str, Any]],
    *,
    min_profile_rows: int,
    clean_rate_threshold: float,
    max_opposite_rate: float,
) -> list[dict[str, Any]]:
    profiles = []
    for family, fields in PROFILE_DEFINITIONS:
        grouped: dict[tuple[str, ...], list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            if row["label"] == "neutral":
                continue
            key = tuple(str(row.get(field, "")) for field in fields)
            if not any(key):
                continue
            grouped[key].append(row)
        for key, group in grouped.items():
            if len(group) < min_profile_rows:
                continue
            labels = Counter(str(row["label"]) for row in group)
            helpful_rate = labels["helpful"] / len(group)
            harmful_rate = labels["harmful"] / len(group)
            mixed_rate = labels["mixed"] / len(group)
            clean_decision = "mixed_or_weak"
            if helpful_rate >= clean_rate_threshold and harmful_rate <= max_opposite_rate:
                clean_decision = "clean_helpful"
            elif harmful_rate >= clean_rate_threshold and helpful_rate <= max_opposite_rate:
                clean_decision = "clean_harmful"
            profiles.append(
                {
                    "profile_family": family,
                    "profile_key": "|".join(key),
                    "rows": len(group),
                    "helpful_rows": labels["helpful"],
                    "harmful_rows": labels["harmful"],
                    "mixed_rows": labels["mixed"],
                    "neutral_rows": labels["neutral"],
                    "helpful_rate": helpful_rate,
                    "harmful_rate": harmful_rate,
                    "mixed_rate": mixed_rate,
                    "neutral_rate": labels["neutral"] / len(group),
                    "mean_reward_delta": _mean([_float(row["reward_delta"]) for row in group]),
                    "mean_future5_delta": _mean([_float(row["future5_delta"]) for row in group]),
                    "clean_decision": clean_decision,
                    "distinct_agents": len({row["agent"] for row in group}),
                    "distinct_targets": len({row["baseline_target"] for row in group}),
                    "transitions": _top_items(Counter(str(row["transition"]) for row in group), len(group)),
                    "baseline_reasons": _top_items(Counter(str(row["baseline_reason"]) for row in group), len(group)),
                    "candidate_reasons": _top_items(Counter(str(row["candidate_reason"]) for row in group), len(group)),
                }
            )
    return sorted(
        profiles,
        key=lambda row: (
            row["clean_decision"] != "clean_helpful",
            row["clean_decision"] != "clean_harmful",
            -max(float(row["helpful_rate"]), float(row["harmful_rate"])),
            -int(row["rows"]),
        ),
    )


def build_summary(args: argparse.Namespace, rows: list[dict[str, Any]], profiles: list[dict[str, Any]]) -> dict[str, Any]:
    labels = Counter(str(row["label"]) for row in rows)
    clean_helpful = [row for row in profiles if row["clean_decision"] == "clean_helpful"]
    clean_harmful = [row for row in profiles if row["clean_decision"] == "clean_harmful"]
    return {
        "label": args.label,
        "baseline_run": str(args.baseline_run),
        "candidate_run": str(args.candidate_run),
        "rows": len(rows),
        "profile_count": len(profiles),
        "label_counts": dict(labels),
        "min_profile_rows": args.min_profile_rows,
        "clean_rate_threshold": args.clean_rate_threshold,
        "max_opposite_rate": args.max_opposite_rate,
        "clean_helpful_profiles": len(clean_helpful),
        "clean_harmful_profiles": len(clean_harmful),
        "clean_helpful_examples": clean_helpful[:10],
        "clean_harmful_examples": clean_harmful[:10],
        "top_profiles": profiles[:20],
    }


def write_outputs(out_dir: Path, summary: dict[str, Any], rows: list[dict[str, Any]], profiles: list[dict[str, Any]]) -> None:
    row_fields = sorted({key for row in rows for key in row})
    _write_csv(out_dir / "m16_paired_profile_rows.csv", rows, row_fields)
    _write_csv(out_dir / "m16_paired_profile_summary.csv", profiles, PROFILE_FIELDS)
    (out_dir / "m16_paired_profile_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary), encoding="utf-8")


def _write_csv(path: Path, rows: list[dict[str, Any]], fieldnames: tuple[str, ...] | list[str]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(summary: dict[str, Any]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- rows: {summary['rows']}",
        f"- profile_count: {summary['profile_count']}",
        f"- label_counts: `{json.dumps(summary['label_counts'], ensure_ascii=False, sort_keys=True)}`",
        f"- clean_helpful_profiles: {summary['clean_helpful_profiles']}",
        f"- clean_harmful_profiles: {summary['clean_harmful_profiles']}",
        "",
        "## Clean Helpful Examples",
        "",
    ]
    for row in summary["clean_helpful_examples"]:
        lines.append(
            f"- `{row['profile_family']}` `{row['profile_key']}` rows={row['rows']} "
            f"helpful_rate={row['helpful_rate']} harmful_rate={row['harmful_rate']}"
        )
    if not summary["clean_helpful_examples"]:
        lines.append("- none")
    lines.extend(["", "## Clean Harmful Examples", ""])
    for row in summary["clean_harmful_examples"]:
        lines.append(
            f"- `{row['profile_family']}` `{row['profile_key']}` rows={row['rows']} "
            f"harmful_rate={row['harmful_rate']} helpful_rate={row['helpful_rate']}"
        )
    if not summary["clean_harmful_examples"]:
        lines.append("- none")
    lines.extend(["", "## Top Profiles", ""])
    for row in summary["top_profiles"][:10]:
        lines.append(
            f"- `{row['profile_family']}` `{row['profile_key']}` decision={row['clean_decision']} "
            f"rows={row['rows']} helpful={row['helpful_rate']} harmful={row['harmful_rate']} mixed={row['mixed_rate']}"
        )
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
