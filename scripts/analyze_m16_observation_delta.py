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
REMEDIATION_OPTIONS = {"RemoveUserCompromise", "RestoreCompromisedHost"}
TRANSITION_FLAGS = (
    "edge_block_added",
    "edge_block_removed",
    "blockable_noncritical_edge_resolved",
    "mission_repair_edge_resolved",
    "host_alert_cleared",
    "host_alert_appeared",
    "malicious_process_alert_cleared",
    "network_connection_alert_cleared",
)

ROW_FIELDS = (
    "run_label",
    "run_id",
    "episode",
    "step",
    "agent",
    "target_key",
    "target_kind",
    "selected_option",
    "selected_action_type",
    "evidence_reason",
    "delta_label",
    "desired_delta",
    "discovery_delta",
    "adverse_delta",
    "neutral_delta",
    "reward_t",
    *TRANSITION_FLAGS,
)

GROUP_FIELDS = (
    "run_label",
    "selected_option",
    "evidence_reason",
    "target_kind",
    "rows",
    "desired_delta_rate",
    "discovery_delta_rate",
    "adverse_delta_rate",
    "neutral_delta_rate",
    "mean_reward_t",
    "negative_reward_rate",
    "mean_primary_future_sum",
    "primary_future_bad_rate",
    "delta_labels",
    "transition_flags",
)

OPTION_FIELDS = (
    "run_label",
    "selected_option",
    "rows",
    "desired_delta_rate",
    "discovery_delta_rate",
    "adverse_delta_rate",
    "neutral_delta_rate",
    "mean_reward_t",
    "negative_reward_rate",
    "mean_primary_future_sum",
    "primary_future_bad_rate",
    "delta_labels",
    "evidence_reasons",
    "transition_flags",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Analyze M16 observation-delta logs for action-consistent state-change signals. "
            "This diagnostic is intended to test whether low-cost auxiliary labels are viable before larger training."
        )
    )
    parser.add_argument(
        "--run",
        action="append",
        required=True,
        type=_label_path,
        metavar="LABEL=RUN_DIR",
        help="Run directory with --log-observation-delta action_selection.jsonl.",
    )
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_observation_delta_diagnostic")
    parser.add_argument("--future-window", action="append", type=int, default=[])
    parser.add_argument("--primary-future-window", type=int, default=5)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    future_windows = tuple(sorted(set(args.future_window or DEFAULT_FUTURE_WINDOWS)))
    if args.primary_future_window not in future_windows:
        future_windows = tuple(sorted(set((*future_windows, args.primary_future_window))))
    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    for label, run_dir in args.run:
        rows.extend(
            iter_observation_delta_rows(
                label,
                run_dir,
                future_windows=future_windows,
                primary_window=args.primary_future_window,
            )
        )

    group_rows = build_group_summary(rows, primary_window=args.primary_future_window)
    option_rows = build_option_summary(rows, primary_window=args.primary_future_window)
    summary = build_summary(args, future_windows, rows, group_rows, option_rows)
    write_outputs(args.out_dir, summary, rows, group_rows, option_rows, future_windows)
    print(
        json.dumps(
            {
                "rows": summary["rows"],
                "groups": summary["groups"],
                "option_groups": summary["option_groups"],
                "missing_observation_delta_rows": summary["missing_observation_delta_rows"],
                "desired_delta_rate": summary["desired_delta_rate"],
                "discovery_delta_rate": summary["discovery_delta_rate"],
                "adverse_delta_rate": summary["adverse_delta_rate"],
                "neutral_delta_rate": summary["neutral_delta_rate"],
                "delta_label_counts": summary["delta_label_counts"],
                "transition_flag_counts": summary["transition_flag_counts"],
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


def _top_items(counter: Counter[str], total: int | None = None, limit: int = 8) -> str:
    denom = total if total is not None else sum(counter.values())
    if not denom:
        return ""
    return ";".join(f"{key or '<empty>'}:{count}/{denom}" for key, count in counter.most_common(limit))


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
    values = []
    for next_step in range(step, step + window):
        key = (episode, next_step, agent)
        if key in rewards:
            values.append(rewards[key])
    return values


def _option(mapped: dict[str, Any]) -> str:
    return str((mapped.get("option_target") or {}).get("option") or "")


def _target_key(mapped: dict[str, Any]) -> str:
    option_target = mapped.get("option_target") or {}
    selection = mapped.get("selection") or {}
    delta = mapped.get("observation_delta") or {}
    pre = delta.get("pre") or mapped.get("observation_state") or {}
    target = (
        option_target.get("target_entity")
        or selection.get("trigger_budget_original_target")
        or pre.get("target_entity")
        or ""
    )
    source = option_target.get("source_zone") or pre.get("source_zone") or ""
    target_zone = option_target.get("target_zone") or pre.get("target_zone") or ""
    if source or target_zone:
        return f"{source}->{target_zone}"
    return str(target or "global")


def _target_kind(mapped: dict[str, Any]) -> str:
    option_target = mapped.get("option_target") or {}
    delta = mapped.get("observation_delta") or {}
    pre = delta.get("pre") or mapped.get("observation_state") or {}
    return str(option_target.get("target_kind") or pre.get("target_kind") or "")


def _transition_value(delta: dict[str, Any], flag: str) -> int:
    return int(bool(delta.get(flag, False)))


def classify_delta(selected_option: str, delta: dict[str, Any]) -> tuple[str, int, int, int, int]:
    block_delta = bool(delta.get("edge_block_added") or delta.get("blockable_noncritical_edge_resolved"))
    remediation_delta = bool(
        delta.get("host_alert_cleared")
        or delta.get("malicious_process_alert_cleared")
        or delta.get("network_connection_alert_cleared")
    )
    discovery_delta = bool(delta.get("host_alert_appeared"))
    adverse_delta = bool(delta.get("edge_block_removed") or delta.get("mission_repair_edge_resolved"))

    desired_delta = False
    label = "neutral"
    if selected_option == "BlockRiskyTraffic" and block_delta:
        desired_delta = True
        label = "desired_block"
    elif selected_option in REMEDIATION_OPTIONS and remediation_delta:
        desired_delta = True
        label = "desired_remediation"
    elif selected_option == "InvestigateHost" and discovery_delta:
        label = "discovery"
    elif adverse_delta:
        label = "adverse"

    neutral_delta = not desired_delta and not discovery_delta and not adverse_delta
    return label, int(desired_delta), int(discovery_delta), int(adverse_delta), int(neutral_delta)


def iter_observation_delta_rows(
    run_label: str,
    run_dir: Path,
    *,
    future_windows: tuple[int, ...],
    primary_window: int,
) -> list[dict[str, Any]]:
    rewards = _reward_index(run_dir)
    output = []
    for log_row in _load_jsonl(run_dir / "action_selection.jsonl"):
        episode = int(log_row.get("episode", 0))
        step = int(log_row.get("step", 0))
        for agent, mapped in (log_row.get("mapped_actions") or {}).items():
            selected_option = _option(mapped)
            delta = mapped.get("observation_delta") or {}
            label, desired, discovery, adverse, neutral = classify_delta(selected_option, delta)
            reward_t = rewards.get((episode, step, str(agent)), 0.0)
            row: dict[str, Any] = {
                "run_label": run_label,
                "run_id": run_dir.name,
                "episode": episode,
                "step": step,
                "agent": str(agent),
                "target_key": _target_key(mapped),
                "target_kind": _target_kind(mapped),
                "selected_option": selected_option,
                "selected_action_type": str((mapped.get("action") or {}).get("action_type") or ""),
                "evidence_reason": str((mapped.get("selection") or {}).get("selected_evidence_reason") or ""),
                "delta_label": label if delta else "missing_delta",
                "desired_delta": desired if delta else "",
                "discovery_delta": discovery if delta else "",
                "adverse_delta": adverse if delta else "",
                "neutral_delta": neutral if delta else "",
                "reward_t": reward_t,
            }
            for flag in TRANSITION_FLAGS:
                row[flag] = _transition_value(delta, flag) if delta else ""
            for window in future_windows:
                values = _future_values(rewards, episode=episode, step=step, agent=str(agent), window=window)
                row[f"future{window}_count"] = len(values)
                row[f"future{window}_sum"] = sum(values) if values else ""
                row[f"future{window}_mean"] = mean(values) if values else ""
                row[f"future{window}_bad"] = int(any(value < 0.0 for value in values)) if values else ""
            if f"future{primary_window}_sum" not in row:
                row[f"future{primary_window}_sum"] = ""
                row[f"future{primary_window}_bad"] = ""
            output.append(row)
    return output


def build_group_summary(rows: list[dict[str, Any]], *, primary_window: int) -> list[dict[str, Any]]:
    buckets: dict[tuple[str, str, str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        buckets[
            (
                str(row["run_label"]),
                str(row["selected_option"]),
                str(row["evidence_reason"]),
                str(row["target_kind"]),
            )
        ].append(row)

    output = []
    for (run_label, option, reason, target_kind), group in sorted(buckets.items()):
        output.append(_summarize_rows(run_label, option, reason, target_kind, group, primary_window))
    return output


def build_option_summary(rows: list[dict[str, Any]], *, primary_window: int) -> list[dict[str, Any]]:
    buckets: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        buckets[(str(row["run_label"]), str(row["selected_option"]))].append(row)

    output = []
    for (run_label, option), group in sorted(buckets.items()):
        summary = _summarize_rows(run_label, option, "", "", group, primary_window)
        summary["evidence_reasons"] = _top_items(Counter(str(row["evidence_reason"]) for row in group), len(group))
        output.append(summary)
    return output


def _summarize_rows(
    run_label: str,
    option: str,
    reason: str,
    target_kind: str,
    rows: list[dict[str, Any]],
    primary_window: int,
) -> dict[str, Any]:
    future_sums = [
        _float(row.get(f"future{primary_window}_sum"))
        for row in rows
        if row.get(f"future{primary_window}_sum") != ""
    ]
    future_bad = [
        bool(row.get(f"future{primary_window}_bad"))
        for row in rows
        if row.get(f"future{primary_window}_bad") != ""
    ]
    reward_values = [_float(row.get("reward_t")) for row in rows]
    flag_counts = Counter()
    for row in rows:
        for flag in TRANSITION_FLAGS:
            if row.get(flag) == 1:
                flag_counts[flag] += 1
    return {
        "run_label": run_label,
        "selected_option": option,
        "evidence_reason": reason,
        "target_kind": target_kind,
        "rows": len(rows),
        "desired_delta_rate": _rate([bool(row.get("desired_delta")) for row in rows if row.get("desired_delta") != ""]),
        "discovery_delta_rate": _rate(
            [bool(row.get("discovery_delta")) for row in rows if row.get("discovery_delta") != ""]
        ),
        "adverse_delta_rate": _rate([bool(row.get("adverse_delta")) for row in rows if row.get("adverse_delta") != ""]),
        "neutral_delta_rate": _rate([bool(row.get("neutral_delta")) for row in rows if row.get("neutral_delta") != ""]),
        "mean_reward_t": _mean(reward_values),
        "negative_reward_rate": _rate([value < 0.0 for value in reward_values]),
        "mean_primary_future_sum": _mean(future_sums),
        "primary_future_bad_rate": _rate(future_bad),
        "delta_labels": _top_items(Counter(str(row["delta_label"]) for row in rows), len(rows)),
        "transition_flags": _top_items(flag_counts, len(rows)),
    }


def build_summary(
    args: argparse.Namespace,
    future_windows: tuple[int, ...],
    rows: list[dict[str, Any]],
    group_rows: list[dict[str, Any]],
    option_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    valid_rows = [row for row in rows if row.get("delta_label") != "missing_delta"]
    flag_counts = Counter()
    for row in valid_rows:
        for flag in TRANSITION_FLAGS:
            if row.get(flag) == 1:
                flag_counts[flag] += 1
    desired_groups = sorted(
        [row for row in group_rows if _float(row.get("desired_delta_rate")) > 0.0],
        key=lambda row: (-_float(row.get("desired_delta_rate")), -int(row.get("rows", 0))),
    )
    discovery_groups = sorted(
        [row for row in group_rows if _float(row.get("discovery_delta_rate")) > 0.0],
        key=lambda row: (-_float(row.get("discovery_delta_rate")), -int(row.get("rows", 0))),
    )
    adverse_groups = sorted(
        [row for row in group_rows if _float(row.get("adverse_delta_rate")) > 0.0],
        key=lambda row: (-_float(row.get("adverse_delta_rate")), -int(row.get("rows", 0))),
    )
    return {
        "label": args.label,
        "runs": [{"label": label, "run_dir": str(path)} for label, path in args.run],
        "future_windows": list(future_windows),
        "primary_future_window": args.primary_future_window,
        "rows": len(rows),
        "groups": len(group_rows),
        "option_groups": len(option_rows),
        "missing_observation_delta_rows": len(rows) - len(valid_rows),
        "desired_delta_rate": _rate([bool(row.get("desired_delta")) for row in valid_rows]),
        "discovery_delta_rate": _rate([bool(row.get("discovery_delta")) for row in valid_rows]),
        "adverse_delta_rate": _rate([bool(row.get("adverse_delta")) for row in valid_rows]),
        "neutral_delta_rate": _rate([bool(row.get("neutral_delta")) for row in valid_rows]),
        "delta_label_counts": dict(Counter(str(row["delta_label"]) for row in rows)),
        "transition_flag_counts": dict(flag_counts),
        "option_counts": dict(Counter(str(row["selected_option"]) for row in rows)),
        "evidence_reason_counts": dict(Counter(str(row["evidence_reason"]) for row in rows)),
        "desired_group_examples": desired_groups[:10],
        "discovery_group_examples": discovery_groups[:10],
        "adverse_group_examples": adverse_groups[:10],
        "command": " ".join(sys.argv),
    }


def write_outputs(
    out_dir: Path,
    summary: dict[str, Any],
    rows: list[dict[str, Any]],
    group_rows: list[dict[str, Any]],
    option_rows: list[dict[str, Any]],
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
    _write_csv(out_dir / "m16_observation_delta_rows.csv", rows, row_fields)
    _write_csv(out_dir / "m16_observation_delta_group_summary.csv", group_rows, GROUP_FIELDS)
    _write_csv(out_dir / "m16_observation_delta_option_summary.csv", option_rows, OPTION_FIELDS)
    (out_dir / "m16_observation_delta_summary.json").write_text(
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
        f"- option_groups: {summary['option_groups']}",
        f"- missing_observation_delta_rows: {summary['missing_observation_delta_rows']}",
        f"- desired_delta_rate: {summary['desired_delta_rate']}",
        f"- discovery_delta_rate: {summary['discovery_delta_rate']}",
        f"- adverse_delta_rate: {summary['adverse_delta_rate']}",
        f"- neutral_delta_rate: {summary['neutral_delta_rate']}",
        f"- delta_label_counts: `{json.dumps(summary['delta_label_counts'], ensure_ascii=False, sort_keys=True)}`",
        f"- transition_flag_counts: `{json.dumps(summary['transition_flag_counts'], ensure_ascii=False, sort_keys=True)}`",
        "",
        "## Desired Delta Groups",
        "",
    ]
    _append_group_examples(lines, summary["desired_group_examples"], "desired_delta_rate")
    lines.extend(["", "## Discovery Delta Groups", ""])
    _append_group_examples(lines, summary["discovery_group_examples"], "discovery_delta_rate")
    lines.extend(["", "## Adverse Delta Groups", ""])
    _append_group_examples(lines, summary["adverse_group_examples"], "adverse_delta_rate")
    lines.append("")
    return "\n".join(lines)


def _append_group_examples(lines: list[str], groups: list[dict[str, Any]], rate_key: str) -> None:
    for row in groups:
        lines.append(
            f"- `{row['run_label']}` `{row['selected_option']}` reason `{row['evidence_reason']}` "
            f"target_kind `{row['target_kind']}` rows={row['rows']} {rate_key}={row[rate_key]} "
            f"flags={row['transition_flags']}"
        )
    if not groups:
        lines.append("- none")


if __name__ == "__main__":
    raise SystemExit(main())
