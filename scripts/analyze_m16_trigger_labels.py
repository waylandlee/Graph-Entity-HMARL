from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


DEFAULT_FUTURE_WINDOWS = (1, 5, 20)
ORDINAL_BUCKETS = (
    (1, 1, "1"),
    (2, 2, "2"),
    (3, 5, "3-5"),
    (6, 10, "6-10"),
    (11, 20, "11-20"),
    (21, 50, "21-50"),
    (51, 100, "51-100"),
    (101, 200, "101-200"),
    (201, 10**9, "201+"),
)

ROW_FIELDS = (
    "run_label",
    "run_id",
    "episode",
    "step",
    "agent",
    "trigger_family",
    "ordinal",
    "ordinal_bucket",
    "overridden",
    "selected_option",
    "original_option",
    "selected_action_type",
    "evidence_reason",
    "target_key",
    "reward_t",
    "immediate_bad",
    "suppress_label",
    "keep_label",
)

GROUP_FIELDS = (
    "run_label",
    "trigger_family",
    "ordinal_bucket",
    "overridden",
    "rows",
    "override_rate",
    "mean_reward_t",
    "negative_reward_rate",
    "mean_primary_future_sum",
    "primary_future_bad_rate",
    "suppressor_candidate",
    "keep_candidate",
    "distinct_agents",
    "distinct_targets",
    "selected_options",
    "original_options",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build low-cost M16 trigger-label diagnostics from closed-loop action/reward logs."
    )
    parser.add_argument(
        "--run",
        action="append",
        required=True,
        type=_label_path,
        metavar="LABEL=RUN_DIR",
        help="Run directory containing action_selection.jsonl and episode.jsonl.",
    )
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_trigger_label_diagnostic")
    parser.add_argument("--future-window", action="append", type=int, default=[])
    parser.add_argument("--primary-future-window", type=int, default=5)
    parser.add_argument("--min-group-rows", type=int, default=20)
    parser.add_argument("--bad-rate-threshold", type=float, default=0.8)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    future_windows = tuple(sorted(set(args.future_window or DEFAULT_FUTURE_WINDOWS)))
    if args.primary_future_window not in future_windows:
        future_windows = tuple(sorted(set((*future_windows, args.primary_future_window))))
    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    trigger_rows: list[dict[str, Any]] = []
    for label, run_dir in args.run:
        trigger_rows.extend(
            iter_trigger_rows(label, run_dir, future_windows=future_windows, primary_window=args.primary_future_window)
        )

    group_rows = build_group_summary(
        trigger_rows,
        primary_window=args.primary_future_window,
        min_group_rows=args.min_group_rows,
        bad_rate_threshold=args.bad_rate_threshold,
    )
    summary = build_summary(
        args,
        future_windows=future_windows,
        trigger_rows=trigger_rows,
        group_rows=group_rows,
    )
    write_outputs(args.out_dir, summary, trigger_rows, group_rows, future_windows)
    print(
        json.dumps(
            {
                "rows": len(trigger_rows),
                "groups": len(group_rows),
                "suppressor_candidate_groups": summary["suppressor_candidate_groups"],
                "keep_candidate_groups": summary["keep_candidate_groups"],
                "family_counts": summary["family_counts"],
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


def _label_path(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("Expected LABEL=RUN_DIR")
    label, path = value.split("=", 1)
    if not label:
        raise argparse.ArgumentTypeError("LABEL cannot be empty")
    return label, Path(path)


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


def _ordinal_bucket(ordinal: int) -> str:
    for low, high, label in ORDINAL_BUCKETS:
        if low <= ordinal <= high:
            return label
    return "unknown"


def _target_key(option_target: dict[str, Any], selection: dict[str, Any]) -> str:
    target = (
        option_target.get("target_entity")
        or selection.get("trigger_budget_original_target")
        or option_target.get("target_zone")
        or ""
    )
    source = option_target.get("source_zone") or ""
    target_zone = option_target.get("target_zone") or ""
    if source or target_zone:
        return f"{source}->{target_zone}"
    return str(target or "global")


def trigger_family(original_option: str, evidence_reason: str) -> str:
    if original_option == "InvestigateHost" and evidence_reason == "no_host_alert":
        return "no_alert_investigate"
    if original_option == "RemoveUserCompromise" and evidence_reason == "host_alert":
        return "host_alert_remove"
    if original_option == "RestoreCompromisedHost" and evidence_reason == "host_alert":
        return "host_alert_restore"
    if original_option == "BlockRiskyTraffic" and evidence_reason == "no_blockable_noncritical_edge":
        return "no_blockable_blockrisk"
    if original_option == "BlockRiskyTraffic" and evidence_reason == "blockable_noncritical_edge":
        return "blockable_blockrisk"
    if original_option == "AllowMissionTraffic" and evidence_reason == "mission_critical_repair":
        return "mission_repair_allow"
    return f"{original_option}:{evidence_reason}"


def _reward_index(run_dir: Path) -> dict[tuple[int, int, str], float]:
    rewards: dict[tuple[int, int, str], float] = {}
    for row in _load_jsonl(run_dir / "episode.jsonl"):
        episode = int(row.get("episode", 0))
        step = int(row.get("step", 0))
        for agent, value in (row.get("rewards") or {}).items():
            rewards[(episode, step, str(agent))] = _float(value)
    return rewards


def _future_values(
    rewards: dict[tuple[int, int, str], float],
    *,
    episode: int,
    step: int,
    agent: str,
    window: int,
) -> list[float]:
    output = []
    for next_step in range(step, step + window):
        key = (episode, next_step, agent)
        if key in rewards:
            output.append(rewards[key])
    return output


def iter_trigger_rows(
    run_label: str,
    run_dir: Path,
    *,
    future_windows: tuple[int, ...] = DEFAULT_FUTURE_WINDOWS,
    primary_window: int = 5,
) -> list[dict[str, Any]]:
    action_rows = _load_jsonl(run_dir / "action_selection.jsonl")
    rewards = _reward_index(run_dir)
    ordinals: dict[tuple[int, str, str, str], int] = defaultdict(int)
    output: list[dict[str, Any]] = []

    for record in action_rows:
        episode = int(record.get("episode", 0))
        step = int(record.get("step", 0))
        mapped_actions = record.get("mapped_actions") or {}
        for agent, mapped in mapped_actions.items():
            agent = str(agent)
            option_target = mapped.get("option_target") or {}
            selection = mapped.get("selection") or {}
            action = mapped.get("action") or {}
            selected_option = str(option_target.get("option") or "")
            original_option = str(selection.get("trigger_budget_original_option") or selected_option)
            evidence_reason = str(selection.get("selected_evidence_reason") or "")
            family = trigger_family(original_option, evidence_reason)
            target_key = _target_key(option_target, selection)
            ordinal_key = (episode, agent, family, target_key)
            ordinals[ordinal_key] += 1
            ordinal = ordinals[ordinal_key]

            row: dict[str, Any] = {
                "run_label": run_label,
                "run_id": run_dir.name,
                "episode": episode,
                "step": step,
                "agent": agent,
                "trigger_family": family,
                "ordinal": ordinal,
                "ordinal_bucket": _ordinal_bucket(ordinal),
                "overridden": int(bool(selection.get("trigger_budget_overridden", False))),
                "selected_option": selected_option,
                "original_option": original_option,
                "selected_action_type": str(action.get("action_type") or ""),
                "evidence_reason": evidence_reason,
                "target_key": target_key,
                "reward_t": rewards.get((episode, step, agent), 0.0),
            }
            row["immediate_bad"] = int(float(row["reward_t"]) < 0.0)
            for window in future_windows:
                values = _future_values(rewards, episode=episode, step=step, agent=agent, window=window)
                future_sum = sum(values)
                row[f"future{window}_count"] = len(values)
                row[f"future{window}_sum"] = future_sum
                row[f"future{window}_mean"] = future_sum / len(values) if values else 0.0
                row[f"future{window}_bad"] = int(future_sum < 0.0)
            primary_bad = int(float(row.get(f"future{primary_window}_sum", 0.0)) < 0.0)
            row["suppress_label"] = primary_bad
            row["keep_label"] = int(not primary_bad)
            output.append(row)
    return output


def build_group_summary(
    trigger_rows: list[dict[str, Any]],
    *,
    primary_window: int = 5,
    min_group_rows: int = 20,
    bad_rate_threshold: float = 0.8,
) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str, int], list[dict[str, Any]]] = defaultdict(list)
    for row in trigger_rows:
        key = (
            str(row["run_label"]),
            str(row["trigger_family"]),
            str(row["ordinal_bucket"]),
            int(row["overridden"]),
        )
        grouped[key].append(row)

    output = []
    for key, rows in sorted(grouped.items()):
        run_label, family, bucket, overridden = key
        rewards = [_float(row.get("reward_t")) for row in rows]
        future_values = [_float(row.get(f"future{primary_window}_sum")) for row in rows]
        future_bad = [value < 0.0 for value in future_values]
        bad_rate = _rate(future_bad)
        mean_future = _mean(future_values)
        enough_rows = len(rows) >= min_group_rows
        suppressor = bool(
            enough_rows
            and bad_rate != ""
            and float(bad_rate) >= bad_rate_threshold
            and mean_future != ""
            and float(mean_future) < 0.0
        )
        keep = bool(
            enough_rows
            and bad_rate != ""
            and float(bad_rate) <= 1.0 - bad_rate_threshold
            and mean_future != ""
            and float(mean_future) >= 0.0
        )
        output.append(
            {
                "run_label": run_label,
                "trigger_family": family,
                "ordinal_bucket": bucket,
                "overridden": overridden,
                "rows": len(rows),
                "override_rate": _rate([bool(row.get("overridden")) for row in rows]),
                "mean_reward_t": _mean(rewards),
                "negative_reward_rate": _rate([value < 0.0 for value in rewards]),
                "mean_primary_future_sum": mean_future,
                "primary_future_bad_rate": bad_rate,
                "suppressor_candidate": int(suppressor),
                "keep_candidate": int(keep),
                "distinct_agents": len({row["agent"] for row in rows}),
                "distinct_targets": len({row["target_key"] for row in rows}),
                "selected_options": _top_items(Counter(str(row["selected_option"]) for row in rows), len(rows)),
                "original_options": _top_items(Counter(str(row["original_option"]) for row in rows), len(rows)),
            }
        )
    return output


def build_summary(
    args: argparse.Namespace,
    *,
    future_windows: tuple[int, ...],
    trigger_rows: list[dict[str, Any]],
    group_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    family_counts = Counter(str(row["trigger_family"]) for row in trigger_rows)
    suppressor_groups = [row for row in group_rows if int(row["suppressor_candidate"])]
    keep_groups = [row for row in group_rows if int(row["keep_candidate"])]
    return {
        "label": args.label,
        "runs": [{"label": label, "run_dir": str(path)} for label, path in args.run],
        "future_windows": list(future_windows),
        "primary_future_window": args.primary_future_window,
        "min_group_rows": args.min_group_rows,
        "bad_rate_threshold": args.bad_rate_threshold,
        "rows": len(trigger_rows),
        "groups": len(group_rows),
        "family_counts": dict(family_counts),
        "suppressor_candidate_groups": len(suppressor_groups),
        "keep_candidate_groups": len(keep_groups),
        "suppressor_candidate_examples": suppressor_groups[:10],
        "keep_candidate_examples": keep_groups[:10],
        "command": " ".join(sys.argv),
    }


def write_outputs(
    out_dir: Path,
    summary: dict[str, Any],
    trigger_rows: list[dict[str, Any]],
    group_rows: list[dict[str, Any]],
    future_windows: tuple[int, ...],
) -> None:
    row_fields = list(ROW_FIELDS)
    for window in future_windows:
        row_fields.extend(
            [
                f"future{window}_count",
                f"future{window}_sum",
                f"future{window}_mean",
                f"future{window}_bad",
            ]
        )
    _write_csv(out_dir / "m16_trigger_label_rows.csv", trigger_rows, row_fields)
    _write_csv(out_dir / "m16_trigger_label_group_summary.csv", group_rows, GROUP_FIELDS)
    (out_dir / "m16_trigger_label_summary.json").write_text(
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
        f"- groups: {summary['groups']}",
        f"- primary_future_window: {summary['primary_future_window']}",
        f"- suppressor_candidate_groups: {summary['suppressor_candidate_groups']}",
        f"- keep_candidate_groups: {summary['keep_candidate_groups']}",
        f"- family_counts: `{json.dumps(summary['family_counts'], ensure_ascii=False, sort_keys=True)}`",
        "",
        "## Suppressor Candidate Examples",
        "",
    ]
    for row in summary["suppressor_candidate_examples"]:
        lines.append(
            f"- `{row['run_label']}` `{row['trigger_family']}` bucket `{row['ordinal_bucket']}` "
            f"overridden={row['overridden']} rows={row['rows']} "
            f"bad_rate={row['primary_future_bad_rate']} mean_future={row['mean_primary_future_sum']}"
        )
    if not summary["suppressor_candidate_examples"]:
        lines.append("- none")
    lines.extend(["", "## Keep Candidate Examples", ""])
    for row in summary["keep_candidate_examples"]:
        lines.append(
            f"- `{row['run_label']}` `{row['trigger_family']}` bucket `{row['ordinal_bucket']}` "
            f"overridden={row['overridden']} rows={row['rows']} "
            f"bad_rate={row['primary_future_bad_rate']} mean_future={row['mean_primary_future_sum']}"
        )
    if not summary["keep_candidate_examples"]:
        lines.append("- none")
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
