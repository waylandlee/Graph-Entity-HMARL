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
    "target_key",
    "true_event_family",
    "event_ordinal",
    "event_ordinal_bucket",
    "selected_option",
    "original_option",
    "selected_action_type",
    "evidence_reason",
    "proxy_consistent",
    "overridden",
    "host_alert",
    "blockable_noncritical_edge",
    "mission_repair_edge",
    "reward_t",
    "outcome_label",
)

GROUP_FIELDS = (
    "run_label",
    "true_event_family",
    "event_ordinal_bucket",
    "selected_option",
    "original_option",
    "overridden",
    "rows",
    "proxy_consistent_rate",
    "mean_reward_t",
    "negative_reward_rate",
    "mean_primary_future_sum",
    "primary_future_bad_rate",
    "strict_bad_rate",
    "stable_zero_rate",
    "suppressor_candidate",
    "stable_candidate",
    "outcome_labels",
    "evidence_reasons",
)

FAMILY_FIELDS = (
    "run_label",
    "true_event_family",
    "rows",
    "proxy_consistent_rate",
    "mean_reward_t",
    "negative_reward_rate",
    "mean_primary_future_sum",
    "primary_future_bad_rate",
    "strict_bad_rate",
    "stable_zero_rate",
    "outcome_labels",
    "selected_options",
    "original_options",
    "evidence_reasons",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Analyze M16 observation-state logs for true alert/traffic evidence label feasibility."
    )
    parser.add_argument(
        "--run",
        action="append",
        required=True,
        type=_label_path,
        metavar="LABEL=RUN_DIR",
        help="Run directory with --log-observation-state action_selection.jsonl.",
    )
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_observation_state_label_diagnostic")
    parser.add_argument("--future-window", action="append", type=int, default=[])
    parser.add_argument("--primary-future-window", type=int, default=5)
    parser.add_argument("--min-group-rows", type=int, default=20)
    parser.add_argument("--clean-rate-threshold", type=float, default=0.8)
    parser.add_argument("--max-opposite-rate", type=float, default=0.1)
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
            iter_observation_state_rows(
                label,
                run_dir,
                future_windows=future_windows,
                primary_window=args.primary_future_window,
            )
        )

    group_rows = build_group_summary(
        rows,
        primary_window=args.primary_future_window,
        min_group_rows=args.min_group_rows,
        clean_rate_threshold=args.clean_rate_threshold,
        max_opposite_rate=args.max_opposite_rate,
    )
    family_rows = build_family_summary(rows, primary_window=args.primary_future_window)
    summary = build_summary(args, future_windows, rows, group_rows, family_rows)
    write_outputs(args.out_dir, summary, rows, group_rows, family_rows, future_windows)
    print(
        json.dumps(
            {
                "rows": summary["rows"],
                "groups": summary["groups"],
                "families": summary["families"],
                "missing_observation_state_rows": summary["missing_observation_state_rows"],
                "proxy_consistent_rate": summary["proxy_consistent_rate"],
                "suppressor_candidate_groups": summary["suppressor_candidate_groups"],
                "stable_candidate_groups": summary["stable_candidate_groups"],
                "true_event_family_counts": summary["true_event_family_counts"],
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


def _option(mapped: dict[str, Any]) -> str:
    return str((mapped.get("option_target") or {}).get("option") or "")


def _original_option(mapped: dict[str, Any]) -> str:
    selection = mapped.get("selection") or {}
    return str(selection.get("trigger_budget_original_option") or _option(mapped))


def _target_key(mapped: dict[str, Any]) -> str:
    option_target = mapped.get("option_target") or {}
    selection = mapped.get("selection") or {}
    obs_state = mapped.get("observation_state") or {}
    target = (
        option_target.get("target_entity")
        or selection.get("trigger_budget_original_target")
        or obs_state.get("target_entity")
        or ""
    )
    source = option_target.get("source_zone") or obs_state.get("source_zone") or ""
    target_zone = option_target.get("target_zone") or obs_state.get("target_zone") or ""
    if source or target_zone:
        return f"{source}->{target_zone}"
    return str(target or "global")


def _outcome_label(reward_t: float, future_sum: float) -> str:
    if reward_t < 0.0 and future_sum < 0.0:
        return "strict_bad"
    if future_sum < 0.0:
        return "future_bad"
    if reward_t == 0.0 and future_sum == 0.0:
        return "stable_zero"
    if future_sum > 0.0:
        return "future_positive"
    return "mixed"


def proxy_consistent(evidence_reason: str, obs_state: dict[str, Any]) -> int | str:
    if not obs_state:
        return ""
    if evidence_reason in {"host_alert", "no_host_alert"} and "host_alert" in obs_state:
        return int(bool(obs_state.get("host_alert")) == (evidence_reason == "host_alert"))
    if evidence_reason in {"blockable_noncritical_edge", "no_blockable_noncritical_edge"}:
        return int(bool(obs_state.get("blockable_noncritical_edge")) == (evidence_reason == "blockable_noncritical_edge"))
    if evidence_reason == "mission_critical_repair":
        return int(bool(obs_state.get("mission_repair_edge")))
    return ""


def classify_true_event(
    *,
    selected_option: str,
    original_option: str,
    selected_action_type: str,
    obs_state: dict[str, Any],
    overridden: bool,
    first_response_done: bool,
) -> str:
    target_kind = str(obs_state.get("target_kind") or "")
    host_alert = bool(obs_state.get("host_alert", False))
    blockable = bool(obs_state.get("blockable_noncritical_edge", False))
    mission_repair = bool(obs_state.get("mission_repair_edge", False))

    if target_kind == "host":
        if host_alert:
            if original_option in REMEDIATION_OPTIONS or selected_option in REMEDIATION_OPTIONS:
                return "true_alert_first_response" if not first_response_done else "true_repeated_alert_remediation"
            if original_option == "InvestigateHost":
                return "true_alert_probe"
            return "true_host_alert_other"
        if original_option == "InvestigateHost" and selected_option == "MonitorLocal" and overridden:
            return "true_no_alert_probe_suppressed_to_monitor"
        if original_option == "InvestigateHost":
            return "true_no_alert_probe"
        if original_option in REMEDIATION_OPTIONS or selected_option in REMEDIATION_OPTIONS:
            return "true_no_alert_remediation"
        if selected_option == "MonitorLocal" or selected_action_type == "Monitor":
            return "true_no_alert_monitor"
        return "true_no_alert_other"

    if target_kind == "traffic_edge":
        if original_option == "BlockRiskyTraffic":
            return "true_blockable_blockrisk" if blockable else "true_no_blockable_blockrisk"
        if original_option == "AllowMissionTraffic":
            return "true_mission_repair_allow" if mission_repair else "true_no_mission_repair_allow"
        return "true_traffic_other"

    return f"true_{original_option or selected_option or 'unknown'}_global"


def iter_observation_state_rows(
    run_label: str,
    run_dir: Path,
    *,
    future_windows: tuple[int, ...] = DEFAULT_FUTURE_WINDOWS,
    primary_window: int = 5,
) -> list[dict[str, Any]]:
    rewards = _reward_index(run_dir)
    target_state: dict[tuple[int, str, str], dict[str, Any]] = defaultdict(
        lambda: {"first_response_done": False, "family_counts": defaultdict(int)}
    )
    output: list[dict[str, Any]] = []
    for record in _load_jsonl(run_dir / "action_selection.jsonl"):
        episode = int(record.get("episode", 0))
        step = int(record.get("step", 0))
        for agent, mapped in (record.get("mapped_actions") or {}).items():
            agent = str(agent)
            option_target = mapped.get("option_target") or {}
            action = mapped.get("action") or {}
            selection = mapped.get("selection") or {}
            obs_state = mapped.get("observation_state") or {}
            selected_option = _option(mapped)
            original_option = _original_option(mapped)
            selected_action_type = str(action.get("action_type") or "")
            evidence_reason = str(selection.get("selected_evidence_reason") or "")
            overridden = bool(selection.get("trigger_budget_overridden", False))
            target_key = _target_key(mapped)
            state = target_state[(episode, agent, target_key)]
            true_family = classify_true_event(
                selected_option=selected_option,
                original_option=original_option,
                selected_action_type=selected_action_type,
                obs_state=obs_state,
                overridden=overridden,
                first_response_done=bool(state["first_response_done"]),
            )
            if true_family == "true_alert_first_response":
                state["first_response_done"] = True
            family_counts = state["family_counts"]
            family_counts[true_family] += 1
            ordinal = int(family_counts[true_family])
            reward_t = rewards.get((episode, step, agent), 0.0)
            row: dict[str, Any] = {
                "run_label": run_label,
                "run_id": run_dir.name,
                "episode": episode,
                "step": step,
                "agent": agent,
                "target_key": target_key,
                "true_event_family": true_family,
                "event_ordinal": ordinal,
                "event_ordinal_bucket": _ordinal_bucket(ordinal),
                "selected_option": selected_option,
                "original_option": original_option,
                "selected_action_type": selected_action_type,
                "evidence_reason": evidence_reason,
                "proxy_consistent": proxy_consistent(evidence_reason, obs_state),
                "overridden": int(overridden),
                "host_alert": int(bool(obs_state.get("host_alert", False))) if obs_state else "",
                "blockable_noncritical_edge": int(bool(obs_state.get("blockable_noncritical_edge", False)))
                if obs_state
                else "",
                "mission_repair_edge": int(bool(obs_state.get("mission_repair_edge", False))) if obs_state else "",
                "reward_t": reward_t,
            }
            for window in future_windows:
                values = _future_values(rewards, episode=episode, step=step, agent=agent, window=window)
                future_sum = sum(values)
                row[f"future{window}_count"] = len(values)
                row[f"future{window}_sum"] = future_sum
                row[f"future{window}_mean"] = future_sum / len(values) if values else 0.0
                row[f"future{window}_bad"] = int(future_sum < 0.0)
            row["outcome_label"] = _outcome_label(reward_t, _float(row.get(f"future{primary_window}_sum")))
            output.append(row)
    return output


def _group_rates(rows: list[dict[str, Any]], primary_window: int) -> dict[str, Any]:
    rewards = [_float(row.get("reward_t")) for row in rows]
    future_values = [_float(row.get(f"future{primary_window}_sum")) for row in rows]
    consistency_values = [int(row["proxy_consistent"]) for row in rows if row.get("proxy_consistent") != ""]
    return {
        "proxy_consistent_rate": _rate([bool(value) for value in consistency_values]),
        "mean_reward_t": _mean(rewards),
        "negative_reward_rate": _rate([value < 0.0 for value in rewards]),
        "mean_primary_future_sum": _mean(future_values),
        "primary_future_bad_rate": _rate([value < 0.0 for value in future_values]),
        "strict_bad_rate": _rate(
            [
                _float(row.get("reward_t")) < 0.0
                and _float(row.get(f"future{primary_window}_sum")) < 0.0
                for row in rows
            ]
        ),
        "stable_zero_rate": _rate(
            [
                _float(row.get("reward_t")) == 0.0
                and _float(row.get(f"future{primary_window}_sum")) == 0.0
                for row in rows
            ]
        ),
    }


def build_group_summary(
    rows: list[dict[str, Any]],
    *,
    primary_window: int = 5,
    min_group_rows: int = 20,
    clean_rate_threshold: float = 0.8,
    max_opposite_rate: float = 0.1,
) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str, str, str, str, int], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        key = (
            str(row["run_label"]),
            str(row["true_event_family"]),
            str(row["event_ordinal_bucket"]),
            str(row["selected_option"]),
            str(row["original_option"]),
            int(row["overridden"]),
        )
        grouped[key].append(row)

    output = []
    for key, group in sorted(grouped.items()):
        run_label, true_family, bucket, selected_option, original_option, overridden = key
        rates = _group_rates(group, primary_window)
        future_bad_rate = rates["primary_future_bad_rate"]
        stable_zero_rate = rates["stable_zero_rate"]
        enough_rows = len(group) >= min_group_rows
        suppressor = bool(
            enough_rows
            and future_bad_rate != ""
            and stable_zero_rate != ""
            and float(future_bad_rate) >= clean_rate_threshold
            and float(stable_zero_rate) <= max_opposite_rate
        )
        stable = bool(
            enough_rows
            and future_bad_rate != ""
            and stable_zero_rate != ""
            and float(stable_zero_rate) >= clean_rate_threshold
            and float(future_bad_rate) <= max_opposite_rate
        )
        output.append(
            {
                "run_label": run_label,
                "true_event_family": true_family,
                "event_ordinal_bucket": bucket,
                "selected_option": selected_option,
                "original_option": original_option,
                "overridden": overridden,
                "rows": len(group),
                **rates,
                "suppressor_candidate": int(suppressor),
                "stable_candidate": int(stable),
                "outcome_labels": _top_items(Counter(str(row["outcome_label"]) for row in group), len(group)),
                "evidence_reasons": _top_items(Counter(str(row["evidence_reason"]) for row in group), len(group)),
            }
        )
    return output


def build_family_summary(rows: list[dict[str, Any]], *, primary_window: int = 5) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[(str(row["run_label"]), str(row["true_event_family"]))].append(row)
    output = []
    for (run_label, true_family), group in sorted(grouped.items()):
        output.append(
            {
                "run_label": run_label,
                "true_event_family": true_family,
                "rows": len(group),
                **_group_rates(group, primary_window),
                "outcome_labels": _top_items(Counter(str(row["outcome_label"]) for row in group), len(group)),
                "selected_options": _top_items(Counter(str(row["selected_option"]) for row in group), len(group)),
                "original_options": _top_items(Counter(str(row["original_option"]) for row in group), len(group)),
                "evidence_reasons": _top_items(Counter(str(row["evidence_reason"]) for row in group), len(group)),
            }
        )
    return output


def build_summary(
    args: argparse.Namespace,
    future_windows: tuple[int, ...],
    rows: list[dict[str, Any]],
    group_rows: list[dict[str, Any]],
    family_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    missing = [row for row in rows if row.get("host_alert") == "" and row.get("blockable_noncritical_edge") == ""]
    consistency_values = [int(row["proxy_consistent"]) for row in rows if row.get("proxy_consistent") != ""]
    suppressor_groups = [row for row in group_rows if int(row["suppressor_candidate"])]
    stable_groups = [row for row in group_rows if int(row["stable_candidate"])]
    return {
        "label": args.label,
        "runs": [{"label": label, "run_dir": str(path)} for label, path in args.run],
        "future_windows": list(future_windows),
        "primary_future_window": args.primary_future_window,
        "min_group_rows": args.min_group_rows,
        "clean_rate_threshold": args.clean_rate_threshold,
        "max_opposite_rate": args.max_opposite_rate,
        "rows": len(rows),
        "groups": len(group_rows),
        "families": len(family_rows),
        "missing_observation_state_rows": len(missing),
        "proxy_consistent_rate": _rate([bool(value) for value in consistency_values]),
        "true_event_family_counts": dict(Counter(str(row["true_event_family"]) for row in rows)),
        "suppressor_candidate_groups": len(suppressor_groups),
        "stable_candidate_groups": len(stable_groups),
        "suppressor_candidate_examples": suppressor_groups[:10],
        "stable_candidate_examples": stable_groups[:10],
        "command": " ".join(sys.argv),
    }


def write_outputs(
    out_dir: Path,
    summary: dict[str, Any],
    rows: list[dict[str, Any]],
    group_rows: list[dict[str, Any]],
    family_rows: list[dict[str, Any]],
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
    _write_csv(out_dir / "m16_observation_state_rows.csv", rows, row_fields)
    _write_csv(out_dir / "m16_observation_state_group_summary.csv", group_rows, GROUP_FIELDS)
    _write_csv(out_dir / "m16_observation_state_family_summary.csv", family_rows, FAMILY_FIELDS)
    (out_dir / "m16_observation_state_summary.json").write_text(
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
        f"- families: {summary['families']}",
        f"- missing_observation_state_rows: {summary['missing_observation_state_rows']}",
        f"- proxy_consistent_rate: {summary['proxy_consistent_rate']}",
        f"- suppressor_candidate_groups: {summary['suppressor_candidate_groups']}",
        f"- stable_candidate_groups: {summary['stable_candidate_groups']}",
        f"- true_event_family_counts: `{json.dumps(summary['true_event_family_counts'], ensure_ascii=False, sort_keys=True)}`",
        "",
        "## Suppressor Candidate Examples",
        "",
    ]
    for row in summary["suppressor_candidate_examples"]:
        lines.append(
            f"- `{row['run_label']}` `{row['true_event_family']}` bucket `{row['event_ordinal_bucket']}` "
            f"{row['original_option']}->{row['selected_option']} rows={row['rows']} "
            f"future_bad={row['primary_future_bad_rate']} stable_zero={row['stable_zero_rate']}"
        )
    if not summary["suppressor_candidate_examples"]:
        lines.append("- none")
    lines.extend(["", "## Stable Candidate Examples", ""])
    for row in summary["stable_candidate_examples"]:
        lines.append(
            f"- `{row['run_label']}` `{row['true_event_family']}` bucket `{row['event_ordinal_bucket']}` "
            f"{row['original_option']}->{row['selected_option']} rows={row['rows']} "
            f"future_bad={row['primary_future_bad_rate']} stable_zero={row['stable_zero_rate']}"
        )
    if not summary["stable_candidate_examples"]:
        lines.append("- none")
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())

