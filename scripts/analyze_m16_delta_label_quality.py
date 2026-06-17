from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


FEATURE_SETS: dict[str, tuple[str, ...]] = {
    "option_reason_targetkind": ("selected_option", "evidence_reason", "target_kind"),
    "option_reason": ("selected_option", "evidence_reason"),
    "option_targetkind": ("selected_option", "target_kind"),
    "option_reason_agent": ("selected_option", "evidence_reason", "agent"),
    "option_reason_target": ("selected_option", "evidence_reason", "target_key"),
}
DEFAULT_FEATURE_SETS = ("option_reason_targetkind", "option_reason", "option_targetkind")

GROUP_FIELDS = (
    "feature_set",
    "feature_key",
    "rows",
    "desired_delta_rate",
    "discovery_delta_rate",
    "adverse_delta_rate",
    "neutral_delta_rate",
    "non_neutral_rate",
    "mean_reward_t",
    "negative_reward_rate",
    "mean_future5_sum",
    "future5_bad_rate",
    "distinct_run_labels",
    "distinct_run_ids",
    "distinct_episode_units",
    "distinct_agents",
    "distinct_targets",
    "delta_labels",
    "evidence_reasons",
    "transition_flags",
    "candidate_type",
    "local_candidate",
    "promotable_candidate",
    "gate_reasons",
)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Gate M16 observation-delta labels before any auxiliary-head training. "
            "The script separates local clean groups from promotable labels with cross-run/episode support."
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
    parser.add_argument("--label", default="m16_delta_label_quality_gate")
    parser.add_argument(
        "--feature-set",
        action="append",
        choices=sorted(FEATURE_SETS),
        default=[],
        help="Feature set to aggregate. Defaults to option_reason_targetkind, option_reason, option_targetkind.",
    )
    parser.add_argument("--min-group-rows", type=int, default=20)
    parser.add_argument("--clean-rate-threshold", type=float, default=0.95)
    parser.add_argument("--max-opposite-rate", type=float, default=0.05)
    parser.add_argument("--min-runs-for-promote", type=int, default=2)
    parser.add_argument("--min-episodes-for-promote", type=int, default=2)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    for label, path in args.diagnostic:
        rows.extend(load_delta_rows(label, path))
    feature_sets = tuple(args.feature_set or DEFAULT_FEATURE_SETS)

    group_rows = build_group_summary(
        rows,
        feature_sets=feature_sets,
        min_group_rows=args.min_group_rows,
        clean_rate_threshold=args.clean_rate_threshold,
        max_opposite_rate=args.max_opposite_rate,
        min_runs_for_promote=args.min_runs_for_promote,
        min_episodes_for_promote=args.min_episodes_for_promote,
    )
    candidate_rows = [row for row in group_rows if int(row["local_candidate"])]
    summary = build_summary(args, feature_sets, rows, group_rows, candidate_rows)
    write_outputs(args.out_dir, summary, group_rows, candidate_rows)
    print(
        json.dumps(
            {
                "rows": summary["rows"],
                "groups": summary["groups"],
                "local_candidate_groups": summary["local_candidate_groups"],
                "promotable_candidate_groups": summary["promotable_candidate_groups"],
                "local_positive_groups": summary["local_positive_groups"],
                "local_negative_groups": summary["local_negative_groups"],
                "local_discovery_groups": summary["local_discovery_groups"],
                "label_training_gate": summary["label_training_gate"],
                "gate_reasons": summary["gate_reasons"],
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


def _float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _int(value: Any, default: int = 0) -> int:
    if value in (None, ""):
        return default
    try:
        return int(float(value))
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


def _feature_key(row: dict[str, Any], fields: tuple[str, ...]) -> str:
    return "|".join(str(row.get(field, "")) for field in fields)


def build_group_summary(
    rows: list[dict[str, Any]],
    *,
    feature_sets: tuple[str, ...],
    min_group_rows: int,
    clean_rate_threshold: float,
    max_opposite_rate: float,
    min_runs_for_promote: int,
    min_episodes_for_promote: int,
) -> list[dict[str, Any]]:
    buckets: dict[tuple[str, str], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        for feature_set in feature_sets:
            fields = FEATURE_SETS[feature_set]
            buckets[(feature_set, _feature_key(row, fields))].append(row)

    output = []
    for (feature_set, feature_key), group in sorted(buckets.items()):
        output.append(
            summarize_group(
                feature_set,
                feature_key,
                group,
                min_group_rows=min_group_rows,
                clean_rate_threshold=clean_rate_threshold,
                max_opposite_rate=max_opposite_rate,
                min_runs_for_promote=min_runs_for_promote,
                min_episodes_for_promote=min_episodes_for_promote,
            )
        )
    return output


def summarize_group(
    feature_set: str,
    feature_key: str,
    group: list[dict[str, Any]],
    *,
    min_group_rows: int,
    clean_rate_threshold: float,
    max_opposite_rate: float,
    min_runs_for_promote: int,
    min_episodes_for_promote: int,
) -> dict[str, Any]:
    desired_values = [bool(_int(row.get("desired_delta"))) for row in group if row.get("desired_delta") != ""]
    discovery_values = [bool(_int(row.get("discovery_delta"))) for row in group if row.get("discovery_delta") != ""]
    adverse_values = [bool(_int(row.get("adverse_delta"))) for row in group if row.get("adverse_delta") != ""]
    neutral_values = [bool(_int(row.get("neutral_delta"))) for row in group if row.get("neutral_delta") != ""]
    reward_values = [_float(row.get("reward_t")) for row in group]
    future5_sums = [_float(row.get("future5_sum")) for row in group if row.get("future5_sum") != ""]
    future5_bad = [bool(_int(row.get("future5_bad"))) for row in group if row.get("future5_bad") != ""]

    desired_rate = _rate(desired_values) or 0.0
    discovery_rate = _rate(discovery_values) or 0.0
    adverse_rate = _rate(adverse_values) or 0.0
    neutral_rate = _rate(neutral_values) or 0.0
    non_neutral_rate = 1.0 - neutral_rate

    run_labels = {str(row.get("diagnostic_label", "")) for row in group}
    run_ids = {str(row.get("run_id", "")) for row in group}
    episode_units = {
        (str(row.get("diagnostic_label", "")), str(row.get("run_id", "")), str(row.get("episode", "")))
        for row in group
    }
    agents = {str(row.get("agent", "")) for row in group}
    targets = {str(row.get("target_key", "")) for row in group}

    candidate_type = "none"
    if len(group) >= min_group_rows and desired_rate >= clean_rate_threshold and adverse_rate <= max_opposite_rate:
        candidate_type = "positive"
    elif len(group) >= min_group_rows and discovery_rate >= clean_rate_threshold and adverse_rate <= max_opposite_rate:
        candidate_type = "discovery"
    elif (
        len(group) >= min_group_rows
        and neutral_rate >= clean_rate_threshold
        and desired_rate <= max_opposite_rate
        and discovery_rate <= max_opposite_rate
        and adverse_rate <= max_opposite_rate
    ):
        candidate_type = "negative"

    local_candidate = candidate_type != "none"
    reasons = []
    if len(group) < min_group_rows:
        reasons.append("insufficient_rows")
    if not local_candidate and len(group) >= min_group_rows:
        reasons.append("label_not_clean")
    if local_candidate and len(run_ids) < min_runs_for_promote:
        reasons.append("insufficient_run_support")
    if local_candidate and len(episode_units) < min_episodes_for_promote:
        reasons.append("insufficient_episode_support")
    if local_candidate and feature_set in {"option_reason_agent", "option_reason_target"}:
        reasons.append("overfit_feature_set")
    promotable = local_candidate and not reasons

    flag_counts = Counter()
    for row in group:
        for key, value in row.items():
            if key.endswith("_cleared") or key.endswith("_added") or key.endswith("_removed") or key.endswith("_appeared") or key.endswith("_resolved"):
                if _int(value):
                    flag_counts[key] += 1

    return {
        "feature_set": feature_set,
        "feature_key": feature_key,
        "rows": len(group),
        "desired_delta_rate": desired_rate,
        "discovery_delta_rate": discovery_rate,
        "adverse_delta_rate": adverse_rate,
        "neutral_delta_rate": neutral_rate,
        "non_neutral_rate": non_neutral_rate,
        "mean_reward_t": _mean(reward_values),
        "negative_reward_rate": _rate([value < 0.0 for value in reward_values]),
        "mean_future5_sum": _mean(future5_sums),
        "future5_bad_rate": _rate(future5_bad),
        "distinct_run_labels": len(run_labels),
        "distinct_run_ids": len(run_ids),
        "distinct_episode_units": len(episode_units),
        "distinct_agents": len(agents),
        "distinct_targets": len(targets),
        "delta_labels": _top_items(Counter(str(row.get("delta_label", "")) for row in group), len(group)),
        "evidence_reasons": _top_items(Counter(str(row.get("evidence_reason", "")) for row in group), len(group)),
        "transition_flags": _top_items(flag_counts, len(group)),
        "candidate_type": candidate_type,
        "local_candidate": int(local_candidate),
        "promotable_candidate": int(promotable),
        "gate_reasons": ";".join(reasons),
    }


def build_summary(
    args: argparse.Namespace,
    feature_sets: tuple[str, ...],
    rows: list[dict[str, Any]],
    group_rows: list[dict[str, Any]],
    candidate_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    positive = [row for row in candidate_rows if row["candidate_type"] == "positive"]
    negative = [row for row in candidate_rows if row["candidate_type"] == "negative"]
    discovery = [row for row in candidate_rows if row["candidate_type"] == "discovery"]
    promotable = [row for row in candidate_rows if int(row["promotable_candidate"])]
    promotable_positive = [row for row in promotable if row["candidate_type"] == "positive"]
    promotable_negative = [row for row in promotable if row["candidate_type"] == "negative"]
    gate_reasons = Counter()
    for row in candidate_rows:
        for reason in str(row.get("gate_reasons", "")).split(";"):
            if reason:
                gate_reasons[reason] += 1
    if promotable_positive and promotable_negative:
        gate = "go_to_tiny_auxiliary_head"
    else:
        gate = "hold"
        if not promotable_positive:
            gate_reasons["no_promotable_positive_label"] += 1
        if not promotable_negative:
            gate_reasons["no_promotable_negative_label"] += 1
    return {
        "label": args.label,
        "diagnostics": [{"label": label, "diagnostic_dir": str(path)} for label, path in args.diagnostic],
        "feature_sets": list(feature_sets),
        "min_group_rows": args.min_group_rows,
        "clean_rate_threshold": args.clean_rate_threshold,
        "max_opposite_rate": args.max_opposite_rate,
        "min_runs_for_promote": args.min_runs_for_promote,
        "min_episodes_for_promote": args.min_episodes_for_promote,
        "rows": len(rows),
        "groups": len(group_rows),
        "local_candidate_groups": len(candidate_rows),
        "promotable_candidate_groups": len(promotable),
        "local_positive_groups": len(positive),
        "local_negative_groups": len(negative),
        "local_discovery_groups": len(discovery),
        "promotable_positive_groups": len(promotable_positive),
        "promotable_negative_groups": len(promotable_negative),
        "label_counts": dict(Counter(str(row.get("delta_label", "")) for row in rows)),
        "local_candidate_examples": candidate_rows[:12],
        "promotable_candidate_examples": promotable[:12],
        "label_training_gate": gate,
        "gate_reasons": dict(gate_reasons),
        "command": " ".join(sys.argv),
    }


def write_outputs(
    out_dir: Path,
    summary: dict[str, Any],
    group_rows: list[dict[str, Any]],
    candidate_rows: list[dict[str, Any]],
) -> None:
    _write_csv(out_dir / "m16_delta_label_quality_group_summary.csv", group_rows)
    _write_csv(out_dir / "m16_delta_label_quality_candidate_summary.csv", candidate_rows)
    (out_dir / "m16_delta_label_quality_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary), encoding="utf-8")


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=GROUP_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(summary: dict[str, Any]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- rows: {summary['rows']}",
        f"- groups: {summary['groups']}",
        f"- local_candidate_groups: {summary['local_candidate_groups']}",
        f"- promotable_candidate_groups: {summary['promotable_candidate_groups']}",
        f"- local_positive_groups: {summary['local_positive_groups']}",
        f"- local_negative_groups: {summary['local_negative_groups']}",
        f"- local_discovery_groups: {summary['local_discovery_groups']}",
        f"- promotable_positive_groups: {summary['promotable_positive_groups']}",
        f"- promotable_negative_groups: {summary['promotable_negative_groups']}",
        f"- label_training_gate: {summary['label_training_gate']}",
        f"- gate_reasons: `{json.dumps(summary['gate_reasons'], ensure_ascii=False, sort_keys=True)}`",
        f"- label_counts: `{json.dumps(summary['label_counts'], ensure_ascii=False, sort_keys=True)}`",
        "",
        "## Local Candidate Examples",
        "",
    ]
    for row in summary["local_candidate_examples"]:
        lines.append(
            f"- `{row['candidate_type']}` `{row['feature_set']}` `{row['feature_key']}` rows={row['rows']} "
            f"desired={row['desired_delta_rate']} neutral={row['neutral_delta_rate']} "
            f"runs={row['distinct_run_ids']} episodes={row['distinct_episode_units']} "
            f"promotable={row['promotable_candidate']} reasons={row['gate_reasons'] or 'none'}"
        )
    if not summary["local_candidate_examples"]:
        lines.append("- none")
    lines.extend(["", "## Promotable Candidate Examples", ""])
    for row in summary["promotable_candidate_examples"]:
        lines.append(
            f"- `{row['candidate_type']}` `{row['feature_set']}` `{row['feature_key']}` rows={row['rows']}"
        )
    if not summary["promotable_candidate_examples"]:
        lines.append("- none")
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
