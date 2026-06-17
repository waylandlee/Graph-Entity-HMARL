from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


PROFILE_FIELDS = (
    "group_field",
    "group_value",
    "rows",
    "positive_rows",
    "negative_rows",
    "positive_rate",
    "desired_block_rows",
    "neutral_rows",
    "distinct_run_ids",
    "distinct_episode_units",
    "distinct_agents",
    "distinct_targets",
    "mean_reward_t",
    "mean_future5_sum",
    "mean_future20_sum",
    "reason_counts",
    "label_counts",
)

TRANSFER_FIELDS = (
    "split_type",
    "heldout_value",
    "train_rows",
    "heldout_rows",
    "train_positive_rate",
    "heldout_positive_rate",
    "train_positive_rows",
    "heldout_positive_rows",
    "train_distinct_agents",
    "heldout_distinct_agents",
    "train_distinct_targets",
    "heldout_distinct_targets",
    "absolute_rate_gap",
    "passes_rate_stability",
    "gate_reasons",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Audit whether the narrow M16 Stage 21 traffic-edge objective transfers across "
            "agents and targets before any runtime trigger-head training."
        )
    )
    parser.add_argument(
        "--diagnostic",
        action="append",
        required=True,
        type=_label_path,
        metavar="LABEL=DIAG_DIR",
        help="Observation-delta diagnostic directory containing m16_observation_delta_rows.csv.",
    )
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_traffic_objective_transfer")
    parser.add_argument("--objective", default="blockable_noncritical_edge_resolved")
    parser.add_argument("--min-heldout-rows", type=int, default=20)
    parser.add_argument("--min-heldout-positives", type=int, default=5)
    parser.add_argument("--max-rate-gap", type=float, default=0.25)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    raw_rows: list[dict[str, Any]] = []
    for label, path in args.diagnostic:
        raw_rows.extend(load_delta_rows(label, path))
    traffic_rows = [row for row in raw_rows if str(row.get("target_kind", "")) == "traffic_edge"]
    for row in traffic_rows:
        row["traffic_objective"] = int(to_int(row.get(args.objective)) > 0)

    profile_rows = []
    for group_field in ("agent", "target_key", "evidence_reason", "diagnostic_label"):
        profile_rows.extend(build_profiles(traffic_rows, group_field))
    transfer_rows = []
    for split_type, field in (("leave_agent_out", "agent"), ("leave_target_out", "target_key")):
        transfer_rows.extend(
            build_transfer_rows(
                traffic_rows,
                split_type=split_type,
                field=field,
                min_heldout_rows=args.min_heldout_rows,
                min_heldout_positives=args.min_heldout_positives,
                max_rate_gap=args.max_rate_gap,
            )
        )
    summary = build_summary(args, raw_rows, traffic_rows, profile_rows, transfer_rows)
    write_outputs(args.out_dir, summary, profile_rows, transfer_rows)
    print(
        json.dumps(
            {
                "rows": summary["rows"],
                "traffic_rows": summary["traffic_rows"],
                "traffic_positive_rows": summary["traffic_positive_rows"],
                "traffic_positive_rate": summary["traffic_positive_rate"],
                "agent_profiles": summary["agent_profiles"],
                "target_profiles": summary["target_profiles"],
                "transfer_rows": summary["transfer_rows"],
                "agent_transfer_passes": summary["agent_transfer_passes"],
                "target_transfer_passes": summary["target_transfer_passes"],
                "traffic_objective_transfer_gate": summary["traffic_objective_transfer_gate"],
                "runtime_integration_gate": summary["runtime_integration_gate"],
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


def _label_path(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("Expected LABEL=DIAG_DIR")
    label, path = value.split("=", 1)
    if not label:
        raise argparse.ArgumentTypeError("LABEL cannot be empty")
    return label, Path(path)


def load_delta_rows(label: str, diagnostic_dir: Path) -> list[dict[str, Any]]:
    path = diagnostic_dir / "m16_observation_delta_rows.csv"
    if not path.exists():
        raise FileNotFoundError(path)
    rows = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        for raw in csv.DictReader(handle):
            row = dict(raw)
            row["diagnostic_label"] = label
            rows.append(row)
    return rows


def build_profiles(rows: list[dict[str, Any]], group_field: str) -> list[dict[str, Any]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[str(row.get(group_field, ""))].append(row)
    return [summarize_profile(group_field, key, group) for key, group in sorted(grouped.items())]


def summarize_profile(group_field: str, group_value: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    positives = sum(to_int(row.get("traffic_objective")) for row in rows)
    negatives = len(rows) - positives
    run_ids = {str(row.get("run_id", "")) for row in rows}
    episode_units = {
        (str(row.get("diagnostic_label", "")), str(row.get("run_id", "")), str(row.get("episode", "")))
        for row in rows
    }
    return {
        "group_field": group_field,
        "group_value": group_value,
        "rows": len(rows),
        "positive_rows": positives,
        "negative_rows": negatives,
        "positive_rate": positives / len(rows) if rows else 0.0,
        "desired_block_rows": sum(1 for row in rows if str(row.get("delta_label", "")) == "desired_block"),
        "neutral_rows": sum(1 for row in rows if str(row.get("delta_label", "")) == "neutral"),
        "distinct_run_ids": len(run_ids),
        "distinct_episode_units": len(episode_units),
        "distinct_agents": len({str(row.get("agent", "")) for row in rows}),
        "distinct_targets": len({str(row.get("target_key", "")) for row in rows}),
        "mean_reward_t": mean_float(rows, "reward_t"),
        "mean_future5_sum": mean_float(rows, "future5_sum"),
        "mean_future20_sum": mean_float(rows, "future20_sum"),
        "reason_counts": compact_counts(Counter(str(row.get("evidence_reason", "")) for row in rows), len(rows)),
        "label_counts": compact_counts(Counter(str(row.get("delta_label", "")) for row in rows), len(rows)),
    }


def build_transfer_rows(
    rows: list[dict[str, Any]],
    *,
    split_type: str,
    field: str,
    min_heldout_rows: int,
    min_heldout_positives: int,
    max_rate_gap: float,
) -> list[dict[str, Any]]:
    values = sorted({str(row.get(field, "")) for row in rows})
    output = []
    for value in values:
        heldout = [row for row in rows if str(row.get(field, "")) == value]
        train = [row for row in rows if str(row.get(field, "")) != value]
        output.append(
            summarize_transfer(
                split_type,
                value,
                train,
                heldout,
                min_heldout_rows=min_heldout_rows,
                min_heldout_positives=min_heldout_positives,
                max_rate_gap=max_rate_gap,
            )
        )
    return output


def summarize_transfer(
    split_type: str,
    heldout_value: str,
    train: list[dict[str, Any]],
    heldout: list[dict[str, Any]],
    *,
    min_heldout_rows: int,
    min_heldout_positives: int,
    max_rate_gap: float,
) -> dict[str, Any]:
    train_positive_rows = sum(to_int(row.get("traffic_objective")) for row in train)
    heldout_positive_rows = sum(to_int(row.get("traffic_objective")) for row in heldout)
    train_rate = train_positive_rows / len(train) if train else 0.0
    heldout_rate = heldout_positive_rows / len(heldout) if heldout else 0.0
    rate_gap = abs(train_rate - heldout_rate)
    reasons = []
    if len(heldout) < min_heldout_rows:
        reasons.append("insufficient_heldout_rows")
    if heldout_positive_rows < min_heldout_positives:
        reasons.append("insufficient_heldout_positives")
    if rate_gap > max_rate_gap:
        reasons.append("rate_gap_too_large")
    if not train:
        reasons.append("empty_train_split")
    passes = not reasons
    return {
        "split_type": split_type,
        "heldout_value": heldout_value,
        "train_rows": len(train),
        "heldout_rows": len(heldout),
        "train_positive_rate": train_rate,
        "heldout_positive_rate": heldout_rate,
        "train_positive_rows": train_positive_rows,
        "heldout_positive_rows": heldout_positive_rows,
        "train_distinct_agents": len({str(row.get("agent", "")) for row in train}),
        "heldout_distinct_agents": len({str(row.get("agent", "")) for row in heldout}),
        "train_distinct_targets": len({str(row.get("target_key", "")) for row in train}),
        "heldout_distinct_targets": len({str(row.get("target_key", "")) for row in heldout}),
        "absolute_rate_gap": rate_gap,
        "passes_rate_stability": int(passes),
        "gate_reasons": ";".join(reasons),
    }


def build_summary(
    args: argparse.Namespace,
    raw_rows: list[dict[str, Any]],
    traffic_rows: list[dict[str, Any]],
    profile_rows: list[dict[str, Any]],
    transfer_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    traffic_positive_rows = sum(to_int(row.get("traffic_objective")) for row in traffic_rows)
    agent_profiles = [row for row in profile_rows if row["group_field"] == "agent"]
    target_profiles = [row for row in profile_rows if row["group_field"] == "target_key"]
    agent_transfer = [row for row in transfer_rows if row["split_type"] == "leave_agent_out"]
    target_transfer = [row for row in transfer_rows if row["split_type"] == "leave_target_out"]
    agent_passes = [row for row in agent_transfer if int(row["passes_rate_stability"])]
    target_passes = [row for row in target_transfer if int(row["passes_rate_stability"])]
    deployable_like_agent_profiles = [
        row
        for row in agent_profiles
        if int(row["rows"]) >= args.min_heldout_rows
        and int(row["positive_rows"]) >= args.min_heldout_positives
        and float(row["positive_rate"]) >= 0.95
    ]
    target_positive_profiles = [
        row
        for row in target_profiles
        if int(row["positive_rows"]) > 0
    ]
    if agent_passes and len(target_passes) >= 2:
        gate = "candidate_for_next_small_objective_gate"
    else:
        gate = "hold_insufficient_agent_target_transfer"
    return {
        "label": args.label,
        "diagnostics": [{"label": label, "diagnostic_dir": str(path)} for label, path in args.diagnostic],
        "objective": args.objective,
        "rows": len(raw_rows),
        "traffic_rows": len(traffic_rows),
        "traffic_positive_rows": traffic_positive_rows,
        "traffic_negative_rows": len(traffic_rows) - traffic_positive_rows,
        "traffic_positive_rate": traffic_positive_rows / len(traffic_rows) if traffic_rows else 0.0,
        "agent_profiles": len(agent_profiles),
        "target_profiles": len(target_profiles),
        "deployable_like_agent_profiles": deployable_like_agent_profiles,
        "target_positive_profiles": target_positive_profiles,
        "transfer_rows": len(transfer_rows),
        "agent_transfer_passes": len(agent_passes),
        "target_transfer_passes": len(target_passes),
        "agent_transfer_examples": sorted(
            agent_transfer,
            key=lambda row: (-int(row["passes_rate_stability"]), -int(row["heldout_positive_rows"]), -float(row["heldout_positive_rate"])),
        ),
        "target_transfer_examples": sorted(
            target_transfer,
            key=lambda row: (-int(row["passes_rate_stability"]), -int(row["heldout_positive_rows"]), -float(row["heldout_positive_rate"])),
        )[:20],
        "traffic_objective_transfer_gate": gate,
        "runtime_integration_gate": "hold",
        "runtime_integration_gate_reason": (
            "Stage 22 is an offline transfer/coverage audit. It cannot justify runtime "
            "trigger-head integration, PPO/MAPPO training, or larger official-style evaluation."
        ),
        "command": " ".join(sys.argv),
    }


def write_outputs(
    out_dir: Path,
    summary: dict[str, Any],
    profile_rows: list[dict[str, Any]],
    transfer_rows: list[dict[str, Any]],
) -> None:
    write_csv(out_dir / "m16_traffic_objective_profiles.csv", profile_rows, PROFILE_FIELDS)
    write_csv(out_dir / "m16_traffic_objective_transfer.csv", transfer_rows, TRANSFER_FIELDS)
    (out_dir / "m16_traffic_objective_transfer_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary), encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, Any]], fields: tuple[str, ...]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(summary: dict[str, Any]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- rows: {summary['rows']}",
        f"- traffic_rows: {summary['traffic_rows']}",
        f"- traffic_positive_rows: {summary['traffic_positive_rows']}",
        f"- traffic_positive_rate: {summary['traffic_positive_rate']:.4f}",
        f"- agent_profiles: {summary['agent_profiles']}",
        f"- target_profiles: {summary['target_profiles']}",
        f"- agent_transfer_passes: {summary['agent_transfer_passes']}",
        f"- target_transfer_passes: {summary['target_transfer_passes']}",
        f"- traffic_objective_transfer_gate: {summary['traffic_objective_transfer_gate']}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        "",
        "## Deployable-Like Agent Profiles",
        "",
    ]
    for row in summary["deployable_like_agent_profiles"]:
        lines.append(
            f"- `{row['group_value']}` rows={row['rows']} positives={row['positive_rows']} "
            f"positive_rate={row['positive_rate']:.4f} targets={row['distinct_targets']} "
            f"mean_future5={float_or_empty(row['mean_future5_sum'])} "
            f"mean_future20={float_or_empty(row['mean_future20_sum'])}"
        )
    if not summary["deployable_like_agent_profiles"]:
        lines.append("- none")
    lines.extend(["", "## Leave-Agent-Out Transfer", ""])
    for row in summary["agent_transfer_examples"]:
        lines.append(
            f"- `{row['heldout_value']}` heldout_rows={row['heldout_rows']} "
            f"heldout_pos={row['heldout_positive_rows']} heldout_rate={row['heldout_positive_rate']:.4f} "
            f"train_rate={row['train_positive_rate']:.4f} gap={row['absolute_rate_gap']:.4f} "
            f"pass={row['passes_rate_stability']} reasons={row['gate_reasons'] or 'none'}"
        )
    lines.extend(["", "## Leave-Target-Out Transfer Examples", ""])
    for row in summary["target_transfer_examples"]:
        lines.append(
            f"- `{row['heldout_value']}` heldout_rows={row['heldout_rows']} "
            f"heldout_pos={row['heldout_positive_rows']} heldout_rate={row['heldout_positive_rate']:.4f} "
            f"train_rate={row['train_positive_rate']:.4f} gap={row['absolute_rate_gap']:.4f} "
            f"pass={row['passes_rate_stability']} reasons={row['gate_reasons'] or 'none'}"
        )
    lines.extend(["", "## Interpretation", ""])
    lines.append(f"- runtime hold reason: {summary['runtime_integration_gate_reason']}")
    if summary["traffic_objective_transfer_gate"] == "candidate_for_next_small_objective_gate":
        lines.append("- Traffic objective has enough transfer signal for a further small offline objective gate, not for runtime training.")
    else:
        lines.append("- Traffic objective remains too narrow or unstable across agent/target splits for runtime training.")
    lines.append("")
    return "\n".join(lines)


def compact_counts(counter: Counter[str], total: int | None = None, limit: int = 8) -> str:
    denom = total if total is not None else sum(counter.values())
    if not denom:
        return ""
    return ";".join(f"{key}:{value}/{denom}" for key, value in counter.most_common(limit))


def mean_float(rows: list[dict[str, Any]], field: str) -> float | str:
    values = [to_float(row.get(field)) for row in rows if row.get(field) not in (None, "")]
    return mean(values) if values else ""


def float_or_empty(value: Any) -> str:
    if value == "":
        return ""
    return f"{float(value):.4f}"


def to_int(value: Any, default: int = 0) -> int:
    if value in (None, ""):
        return default
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return default


def to_float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


if __name__ == "__main__":
    raise SystemExit(main())
