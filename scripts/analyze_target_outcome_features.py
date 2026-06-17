from __future__ import annotations

import argparse
import csv
import json
import re
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any, Callable


FEATURE_GROUPS = (
    "agent",
    "candidate_action_type",
    "intent_transition",
    "target_role_transition",
    "target_subnet_transition",
    "same_target_subnet",
    "candidate_target_rank_bucket",
    "score_delta_bucket",
    "step_bucket",
    "agent_action_target_transition",
)


def load_csv(path: Path | None) -> list[dict[str, Any]]:
    if path is None or not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def build_target_outcome_rows(
    rank_rows: list[dict[str, Any]],
    single_rows: list[dict[str, Any]],
    batch_rows: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    single_by_key = _index_by_key(single_rows)
    batch_by_key = _index_by_key(batch_rows or [])
    output: list[dict[str, Any]] = []
    for fallback_row_id, rank_row in enumerate(rank_rows):
        key = _row_key(rank_row)
        single = single_by_key.get(key, {})
        batch = batch_by_key.get(key, {})
        baseline_target = str(rank_row.get("baseline_target", ""))
        candidate_target = str(rank_row.get("candidate_target", ""))
        base_meta = target_metadata(baseline_target)
        cand_meta = target_metadata(candidate_target)
        step = int(_float(rank_row.get("step", 0)))
        rank_value = rank_row.get("candidate_target_baseline_adjusted_rank", "")
        score_delta = rank_row.get("candidate_minus_baseline_adjusted_score", "")
        intent_transition = f"{rank_row.get('baseline_intent', '')}->{rank_row.get('candidate_intent', '')}"
        action_transition = (
            f"{rank_row.get('baseline_action_type', '')}->{rank_row.get('candidate_action_type', '')}"
        )
        target_role_transition = f"{base_meta['role']}->{cand_meta['role']}"
        target_subnet_transition = f"{base_meta['subnet']}->{cand_meta['subnet']}"
        same_subnet = _same_or_unknown(base_meta["subnet"], cand_meta["subnet"])
        same_role = _same_or_unknown(base_meta["role"], cand_meta["role"])
        row_id = single.get("row_id", fallback_row_id)
        output.append(
            {
                "label": rank_row.get("label", ""),
                "row_id": row_id,
                "episode": rank_row.get("episode", ""),
                "step": rank_row.get("step", ""),
                "step_bucket": step_bucket(step),
                "agent": rank_row.get("agent", ""),
                "baseline_intent": rank_row.get("baseline_intent", ""),
                "candidate_intent": rank_row.get("candidate_intent", ""),
                "intent_transition": intent_transition,
                "baseline_action_type": rank_row.get("baseline_action_type", ""),
                "candidate_action_type": rank_row.get("candidate_action_type", ""),
                "action_type_transition": action_transition,
                "baseline_action_label": normalize_action_label(str(rank_row.get("baseline_action_label", ""))),
                "candidate_action_label": normalize_action_label(str(rank_row.get("candidate_action_label", ""))),
                "baseline_target": baseline_target,
                "candidate_target": candidate_target,
                "baseline_target_kind": base_meta["kind"],
                "candidate_target_kind": cand_meta["kind"],
                "baseline_target_role": base_meta["role"],
                "candidate_target_role": cand_meta["role"],
                "target_role_transition": target_role_transition,
                "baseline_target_subnet": base_meta["subnet"],
                "candidate_target_subnet": cand_meta["subnet"],
                "target_subnet_transition": target_subnet_transition,
                "same_target_subnet": same_subnet,
                "same_target_role": same_role,
                "candidate_target_in_baseline_adjusted_topk": int(
                    _bool(rank_row.get("candidate_target_in_baseline_adjusted_topk", 0))
                ),
                "candidate_target_baseline_adjusted_rank": rank_value,
                "candidate_target_rank_bucket": rank_bucket(rank_value),
                "baseline_selected_adjusted_score": rank_row.get("baseline_selected_adjusted_score", ""),
                "candidate_target_baseline_adjusted_score": rank_row.get(
                    "candidate_target_baseline_adjusted_score", ""
                ),
                "candidate_minus_baseline_adjusted_score": score_delta,
                "score_delta_bucket": score_delta_bucket(score_delta),
                "logged_episode_return_delta": rank_row.get("episode_return_delta", ""),
                "logged_replacement_cost_label": rank_row.get("replacement_cost_label", ""),
                "single_intervention_return_delta": single.get("single_intervention_return_delta", ""),
                "single_intervention_label": single.get("single_intervention_label", ""),
                "single_causal_evidence_quality": single.get("causal_evidence_quality", ""),
                "observed_batch_replay_return_delta": batch.get("filtered_replay_return_delta", ""),
                "batch_intervention_applied": batch.get("intervention_applied", ""),
                "batch_suppressed_by_safety": batch.get("suppressed_by_safety", ""),
                "agent_action_target_transition": (
                    f"{rank_row.get('agent', '')}|{rank_row.get('candidate_action_type', '')}|"
                    f"{target_role_transition}|{same_subnet}"
                ),
            }
        )
    return output


def summarize_feature_groups(
    rows: list[dict[str, Any]],
    *,
    label: str,
    group_fields: tuple[str, ...] = FEATURE_GROUPS,
) -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []
    for field in group_fields:
        grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for row in rows:
            grouped[str(row.get(field, ""))].append(row)
        for value, group in sorted(grouped.items(), key=lambda item: (-len(item[1]), item[0])):
            summaries.append(_summary_row(label, field, value, group))
    return summaries


def summarize_policy_candidates(rows: list[dict[str, Any]], *, label: str) -> list[dict[str, Any]]:
    policies: list[tuple[str, str, Callable[[dict[str, Any]], bool]]] = [
        ("all_target_replacements", "Apply every target replacement from the candidate run.", lambda row: True),
        (
            "candidate_in_logged_topk",
            "Keep rows where the candidate target appears in baseline adjusted top-k.",
            lambda row: _bool(row.get("candidate_target_in_baseline_adjusted_topk")),
        ),
        (
            "candidate_not_in_logged_topk",
            "Keep rows where the candidate target is outside logged baseline top-k.",
            lambda row: not _bool(row.get("candidate_target_in_baseline_adjusted_topk")),
        ),
        (
            "rank_1_to_3",
            "Keep candidate targets ranked in the first three logged adjusted actions.",
            lambda row: 0 < _float(row.get("candidate_target_baseline_adjusted_rank", 0)) <= 3,
        ),
        (
            "score_delta_ge_minus_0_10",
            "Keep logged top-k rows whose adjusted score is within 0.10 of baseline selected action.",
            lambda row: _has_float(row.get("candidate_minus_baseline_adjusted_score"))
            and _float(row.get("candidate_minus_baseline_adjusted_score")) >= -0.10,
        ),
        (
            "score_delta_missing",
            "Keep rows without a logged candidate score, usually outside adjusted top-k.",
            lambda row: not _has_float(row.get("candidate_minus_baseline_adjusted_score")),
        ),
        (
            "same_target_subnet",
            "Keep replacements that stay inside the same parsed subnet.",
            lambda row: str(row.get("same_target_subnet", "")) == "1",
        ),
        (
            "different_target_subnet",
            "Keep replacements that move between parsed subnets.",
            lambda row: str(row.get("same_target_subnet", "")) == "0",
        ),
        (
            "server_to_user_host",
            "Keep host replacements from server_host to user_host.",
            lambda row: row.get("target_role_transition") == "server_host->user_host",
        ),
        (
            "user_to_user_host",
            "Keep host replacements from user_host to user_host.",
            lambda row: row.get("target_role_transition") == "user_host->user_host",
        ),
        (
            "agent0_deploydecoy",
            "Keep blue_agent_0 DeployDecoy retargeting rows.",
            lambda row: row.get("agent") == "blue_agent_0" and row.get("candidate_action_type") == "DeployDecoy",
        ),
        (
            "agent3_analyse",
            "Keep blue_agent_3 Analyse retargeting rows.",
            lambda row: row.get("agent") == "blue_agent_3" and row.get("candidate_action_type") == "Analyse",
        ),
        (
            "early_steps_0_6",
            "Keep rows from steps 0 through 6.",
            lambda row: _float(row.get("step", 0)) <= 6,
        ),
        (
            "mid_late_steps_7_plus",
            "Keep rows from step 7 onward.",
            lambda row: _float(row.get("step", 0)) >= 7,
        ),
    ]
    summaries: list[dict[str, Any]] = []
    for name, description, predicate in policies:
        selected = [row for row in rows if predicate(row)]
        summary = _summary_row(label, "policy", name, selected)
        summary["description"] = description
        summary["selected_rate"] = 0.0 if not rows else len(selected) / len(rows)
        summaries.append(summary)
    return summaries


def target_metadata(target: str) -> dict[str, str]:
    clean = normalize_target(target)
    if not clean:
        return {"kind": "none", "role": "none", "subnet": "", "index": ""}
    if "->" in clean or "<-" in clean:
        return {"kind": "traffic_relation", "role": "traffic_relation", "subnet": "", "index": ""}
    match = re.match(r"^(?P<subnet>.+_subnet)_(?P<role>server_host|user_host)_(?P<index>\d+)$", clean)
    if match:
        return {
            "kind": "host",
            "role": match.group("role"),
            "subnet": match.group("subnet"),
            "index": match.group("index"),
        }
    if clean.endswith("_subnet"):
        return {"kind": "subnet", "role": "subnet", "subnet": clean, "index": ""}
    subnet_match = re.search(r"(?P<subnet>.+_subnet)", clean)
    return {
        "kind": "unknown",
        "role": "unknown",
        "subnet": subnet_match.group("subnet") if subnet_match else "",
        "index": "",
    }


def normalize_target(target: str) -> str:
    return normalize_action_label(target)


def normalize_action_label(label: str) -> str:
    label = re.sub(r"\s+\([^)]+\)", "", label)
    return " ".join(label.split())


def step_bucket(step: float | int | str) -> str:
    value = int(_float(step, 0.0))
    if value <= 2:
        return "early_0_2"
    if value <= 6:
        return "early_3_6"
    if value <= 12:
        return "mid_7_12"
    return "late_13_plus"


def rank_bucket(rank: Any) -> str:
    if not _has_float(rank):
        return "rank_missing"
    value = int(_float(rank))
    if value <= 1:
        return "rank_1"
    if value <= 3:
        return "rank_2_3"
    if value <= 5:
        return "rank_4_5"
    return "rank_gt5"


def score_delta_bucket(score_delta: Any) -> str:
    if not _has_float(score_delta):
        return "score_missing"
    value = _float(score_delta)
    if value >= 0.0:
        return "score_ge_0"
    if value >= -0.05:
        return "score_minus_0_05_to_0"
    if value >= -0.10:
        return "score_minus_0_10_to_0_05"
    if value >= -0.20:
        return "score_minus_0_20_to_0_10"
    return "score_below_minus_0_20"


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    rows: list[dict[str, Any]],
    group_summary: list[dict[str, Any]],
    policy_summary: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True), encoding="utf-8")
    _write_csv(out_dir / "target_outcome_rows.csv", rows)
    _write_csv(out_dir / "target_outcome_group_summary.csv", group_summary)
    _write_csv(out_dir / "target_outcome_policy_summary.csv", policy_summary)
    _write_report(out_dir / "target_outcome_feature_audit.md", config, rows, group_summary, policy_summary)


def _index_by_key(rows: list[dict[str, Any]]) -> dict[tuple[int, int, str, str], dict[str, Any]]:
    indexed: dict[tuple[int, int, str, str], dict[str, Any]] = {}
    for row in rows:
        indexed[_row_key(row)] = row
    return indexed


def _row_key(row: dict[str, Any]) -> tuple[int, int, str, str]:
    return (
        int(_float(row.get("episode", -1), -1.0)),
        int(_float(row.get("step", -1), -1.0)),
        str(row.get("agent", "")),
        normalize_action_label(str(row.get("candidate_action_label", ""))),
    )


def _summary_row(label: str, group_by: str, group_value: str, rows: list[dict[str, Any]]) -> dict[str, Any]:
    single_deltas = [_float(row.get("single_intervention_return_delta")) for row in rows if _has_float(row.get("single_intervention_return_delta"))]
    score_deltas = [_float(row.get("candidate_minus_baseline_adjusted_score")) for row in rows if _has_float(row.get("candidate_minus_baseline_adjusted_score"))]
    ranks = [_float(row.get("candidate_target_baseline_adjusted_rank")) for row in rows if _has_float(row.get("candidate_target_baseline_adjusted_rank"))]
    batch_deltas_by_episode: dict[str, float] = {}
    for row in rows:
        if _has_float(row.get("observed_batch_replay_return_delta")):
            batch_deltas_by_episode[str(row.get("episode", ""))] = _float(row.get("observed_batch_replay_return_delta"))
    batch_deltas = list(batch_deltas_by_episode.values())
    helpful = sum(1 for row in rows if str(row.get("single_intervention_label", "")).lower() == "helpful")
    harmful = sum(1 for row in rows if str(row.get("single_intervention_label", "")).lower() == "harmful")
    neutral = sum(1 for row in rows if str(row.get("single_intervention_label", "")).lower() == "neutral")
    topk = sum(1 for row in rows if _bool(row.get("candidate_target_in_baseline_adjusted_topk")))
    return {
        "label": label,
        "group_by": group_by,
        "group_value": group_value,
        "rows": len(rows),
        "helpful_rows": helpful,
        "harmful_rows": harmful,
        "neutral_rows": neutral,
        "harmful_rate": _safe_rate(harmful, len(rows)),
        "helpful_rate": _safe_rate(helpful, len(rows)),
        "mean_single_intervention_return_delta": _mean_or_blank(single_deltas),
        "min_single_intervention_return_delta": min(single_deltas) if single_deltas else "",
        "max_single_intervention_return_delta": max(single_deltas) if single_deltas else "",
        "candidate_target_in_topk_rate": _safe_rate(topk, len(rows)),
        "mean_candidate_target_rank": _mean_or_blank(ranks),
        "mean_candidate_minus_baseline_score": _mean_or_blank(score_deltas),
        "observed_batch_episode_return_delta_mean": _mean_or_blank(batch_deltas),
        "observed_batch_episode_return_delta_values": ";".join(
            f"{episode}:{delta:g}" for episode, delta in sorted(batch_deltas_by_episode.items())
        ),
        "reading": _reading(helpful, harmful, single_deltas, batch_deltas),
    }


def _reading(helpful: int, harmful: int, single_deltas: list[float], batch_deltas: list[float]) -> str:
    mean_single = mean(single_deltas) if single_deltas else 0.0
    mean_batch = mean(batch_deltas) if batch_deltas else 0.0
    if harmful > 0 and helpful > 0:
        return "mixed_single_step_effects_require_gate"
    if harmful > 0:
        return "single_step_harm_signal"
    if helpful > 0:
        return "single_step_help_signal"
    if mean_batch > 0.0:
        return "batch_positive_but_single_neutral"
    if mean_single < 0.0:
        return "weak_negative_single_proxy"
    return "mostly_neutral"


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _write_report(
    path: Path,
    config: dict[str, Any],
    rows: list[dict[str, Any]],
    group_summary: list[dict[str, Any]],
    policy_summary: list[dict[str, Any]],
) -> None:
    overall = _summary_row(str(config["label"]), "overall", "overall", rows)
    lines = [
        "# Target Outcome Feature Audit",
        "",
        "This is an offline diagnostic. Policy rows below are feature slices, not trained gates and not deployment rules.",
        "",
        f"- target rank rows: `{config['rank_rows']}`",
        f"- single intervention rows: `{config['single_rows']}`",
        f"- batch rows: `{config.get('batch_rows') or ''}`",
        f"- rows: {len(rows)}",
        "",
        "## Overall",
        "",
        "| rows | helpful | harmful | neutral | mean single delta | observed batch delta | reading |",
        "|---:|---:|---:|---:|---:|---:|---|",
        _summary_markdown_row(overall),
        "",
        "## Policy Slices",
        "",
        "| slice | rows | selected | helpful | harmful | mean single delta | observed batch delta | top-k | reading |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in policy_summary:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["group_value"]),
                    str(row["rows"]),
                    _fmt(row.get("selected_rate", "")),
                    str(row["helpful_rows"]),
                    str(row["harmful_rows"]),
                    _fmt(row["mean_single_intervention_return_delta"]),
                    _fmt(row["observed_batch_episode_return_delta_mean"]),
                    _fmt(row["candidate_target_in_topk_rate"]),
                    str(row["reading"]),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Feature Slices With Non-neutral Single-step Evidence",
            "",
            "| group | value | rows | helpful | harmful | mean single delta | top-k | reading |",
            "|---|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    evidence_rows = [
        row
        for row in group_summary
        if int(row["helpful_rows"]) > 0 or int(row["harmful_rows"]) > 0
    ]
    for row in sorted(
        evidence_rows,
        key=lambda item: (-int(item["harmful_rows"]), -int(item["helpful_rows"]), str(item["group_by"])),
    )[:30]:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["group_by"]),
                    str(row["group_value"]),
                    str(row["rows"]),
                    str(row["helpful_rows"]),
                    str(row["harmful_rows"]),
                    _fmt(row["mean_single_intervention_return_delta"]),
                    _fmt(row["candidate_target_in_topk_rate"]),
                    str(row["reading"]),
                ]
            )
            + " |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _summary_markdown_row(row: dict[str, Any]) -> str:
    return (
        "| "
        + " | ".join(
            [
                str(row["rows"]),
                str(row["helpful_rows"]),
                str(row["harmful_rows"]),
                str(row["neutral_rows"]),
                _fmt(row["mean_single_intervention_return_delta"]),
                _fmt(row["observed_batch_episode_return_delta_mean"]),
                str(row["reading"]),
            ]
        )
        + " |"
    )


def _float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _has_float(value: Any) -> bool:
    if value in (None, ""):
        return False
    try:
        float(value)
        return True
    except (TypeError, ValueError):
        return False


def _bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, (int, float)):
        return bool(value)
    return str(value).strip().lower() in {"1", "true", "yes"}


def _same_or_unknown(left: str, right: str) -> str:
    if not left or not right:
        return "unknown"
    return "1" if left == right else "0"


def _safe_rate(count: int, total: int) -> float:
    return 0.0 if total <= 0 else count / total


def _mean_or_blank(values: list[float]) -> float | str:
    return mean(values) if values else ""


def _fmt(value: Any) -> str:
    if value == "":
        return ""
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Join target rank, single-intervention, and batch replay rows into feature/outcome diagnostics."
    )
    parser.add_argument("--rank-rows", required=True, type=Path)
    parser.add_argument("--single-rows", required=True, type=Path)
    parser.add_argument("--batch-rows", type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="target_outcome_features")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    rank_rows = load_csv(args.rank_rows)
    single_rows = load_csv(args.single_rows)
    batch_rows = load_csv(args.batch_rows)
    rows = build_target_outcome_rows(rank_rows, single_rows, batch_rows)
    group_summary = summarize_feature_groups(rows, label=args.label)
    policy_summary = summarize_policy_candidates(rows, label=args.label)
    config = {
        "label": args.label,
        "rank_rows": str(args.rank_rows),
        "single_rows": str(args.single_rows),
        "batch_rows": "" if args.batch_rows is None else str(args.batch_rows),
    }
    write_outputs(
        args.out_dir,
        config=config,
        rows=rows,
        group_summary=group_summary,
        policy_summary=policy_summary,
    )
    print(json.dumps(_summary_row(args.label, "overall", "overall", rows), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
