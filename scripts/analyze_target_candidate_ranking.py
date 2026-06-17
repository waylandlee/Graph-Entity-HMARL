from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import defaultdict
from pathlib import Path
from statistics import mean
from typing import Any, Callable

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.analyze_target_outcome_features import (  # noqa: E402
    normalize_action_label,
    rank_bucket,
    score_delta_bucket,
    step_bucket,
    target_metadata,
)
from scripts.analyze_target_ranker_training_targets import (  # noqa: E402
    copy_target_history_state,
    new_target_history_state,
    target_history_features,
    update_target_history_state,
)


RowKey = tuple[int, int, str]


def load_csv(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def build_target_candidate_rows(
    baseline_dir: Path,
    target_outcome_rows: list[dict[str, Any]],
    *,
    label: str,
    top_action_field: str = "adjusted_top_actions",
    include_missing_oracle: bool = True,
) -> list[dict[str, Any]]:
    baseline_rows, history_by_key = _index_action_rows_and_history(baseline_dir)
    output: list[dict[str, Any]] = []
    for fallback_slot_id, target_row in enumerate(target_outcome_rows):
        key = _key_from_csv_row(target_row)
        baseline_row = baseline_rows.get(key, {})
        history_state = history_by_key.get(key, new_target_history_state())
        top_actions = baseline_row.get(top_action_field)
        if not isinstance(top_actions, list):
            top_actions = []
        slot_id = str(target_row.get("row_id") or fallback_slot_id)
        selected_score = _selected_score(top_actions, target_row)
        seen: set[tuple[str, str]] = set()
        oracle_seen_in_logged_topk = False
        for rank, action in enumerate(top_actions, start=1):
            action_type = str(action.get("action_type") or "")
            target = str(action.get("target_entity") or "")
            if action_type != str(target_row.get("candidate_action_type", "")):
                continue
            if not target:
                continue
            dedupe_key = (action_type, target)
            if dedupe_key in seen:
                continue
            seen.add(dedupe_key)
            candidate = _candidate_row(
                label,
                slot_id,
                target_row,
                action,
                candidate_rank=rank,
                selected_score=selected_score,
                candidate_source="logged_topk",
                history_state=history_state,
            )
            oracle_seen_in_logged_topk = oracle_seen_in_logged_topk or bool(candidate["candidate_is_oracle_target"])
            output.append(candidate)

        if include_missing_oracle and not oracle_seen_in_logged_topk:
            oracle_action = {
                "index": target_row.get("candidate_action_index", ""),
                "label": target_row.get("candidate_action_label", ""),
                "action_type": target_row.get("candidate_action_type", ""),
                "target_entity": target_row.get("candidate_target", ""),
                "score": "",
            }
            output.append(
                _candidate_row(
                    label,
                    slot_id,
                    target_row,
                    oracle_action,
                    candidate_rank="",
                    selected_score=selected_score,
                    candidate_source="oracle_missing_from_logged_topk",
                    history_state=history_state,
                )
            )
    return output


def summarize_candidate_rows(rows: list[dict[str, Any]], *, label: str) -> list[dict[str, Any]]:
    slots = _group_by_slot(rows)
    slot_count = len(slots)
    oracle_logged_slots = sum(
        1
        for slot_rows in slots.values()
        if any(
            _bool(row.get("candidate_is_oracle_target"))
            and str(row.get("candidate_source", "")) == "logged_topk"
            for row in slot_rows
        )
    )
    missing_oracle_slots = sum(
        1
        for slot_rows in slots.values()
        if any(str(row.get("candidate_source", "")) == "oracle_missing_from_logged_topk" for row in slot_rows)
    )
    logged_counts = [
        sum(1 for row in slot_rows if str(row.get("candidate_source", "")) == "logged_topk")
        for slot_rows in slots.values()
    ]
    oracle_labels = [_oracle_row(slot_rows).get("oracle_single_intervention_label", "") for slot_rows in slots.values()]
    return [
        {
            "label": label,
            "slots": slot_count,
            "candidate_rows": len(rows),
            "mean_candidates_per_slot": _mean_or_blank([len(slot_rows) for slot_rows in slots.values()]),
            "mean_logged_candidates_per_slot": _mean_or_blank(logged_counts),
            "oracle_in_logged_topk_slots": oracle_logged_slots,
            "oracle_missing_added_slots": missing_oracle_slots,
            "oracle_in_logged_topk_rate": _safe_rate(oracle_logged_slots, slot_count),
            "oracle_helpful_slots": sum(1 for value in oracle_labels if value == "helpful"),
            "oracle_harmful_slots": sum(1 for value in oracle_labels if value == "harmful"),
            "oracle_neutral_slots": sum(1 for value in oracle_labels if value == "neutral"),
            "reading": _coverage_reading(oracle_logged_slots, slot_count),
        }
    ]


def summarize_candidate_policies(rows: list[dict[str, Any]], *, label: str) -> list[dict[str, Any]]:
    policies: list[tuple[str, str, Callable[[list[dict[str, Any]]], dict[str, Any] | None]]] = [
        ("keep_baseline", "Select the original baseline target.", _select_baseline),
        ("top_logged_alternative", "Select the highest-ranked logged non-baseline target.", _select_top_logged_alt),
        (
            "user_host_logged_alternative",
            "Select the highest-ranked logged non-baseline user_host target.",
            _select_logged_user_host_alt,
        ),
        (
            "same_subnet_user_host_logged",
            "Select the highest-ranked logged non-baseline user_host target in the baseline subnet.",
            _select_logged_same_subnet_user_host_alt,
        ),
        (
            "server_to_user_logged",
            "When baseline target is server_host, select the highest-ranked logged user_host target.",
            _select_logged_server_to_user_alt,
        ),
        (
            "oracle_if_logged_else_baseline",
            "Upper-bound selector that uses the oracle only when it is in logged top-k.",
            _select_oracle_if_logged_else_baseline,
        ),
        (
            "oracle_target_upper_bound",
            "Upper-bound selector that can also use missing oracle targets.",
            _select_oracle,
        ),
    ]
    slots = _group_by_slot(rows)
    summaries: list[dict[str, Any]] = []
    for policy, description, selector in policies:
        selected: list[dict[str, Any]] = []
        for slot_rows in slots.values():
            choice = selector(slot_rows)
            if choice is not None:
                selected.append(choice)
        summaries.append(_policy_summary(label, policy, description, len(slots), selected))
    return summaries


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    candidate_rows: list[dict[str, Any]],
    candidate_summary: list[dict[str, Any]],
    policy_summary: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True), encoding="utf-8")
    _write_csv(out_dir / "target_candidate_rows.csv", candidate_rows)
    _write_csv(out_dir / "target_candidate_summary.csv", candidate_summary)
    _write_csv(out_dir / "target_candidate_policy_summary.csv", policy_summary)
    _write_report(out_dir / "target_candidate_ranking_audit.md", config, candidate_summary, policy_summary)


def _candidate_row(
    label: str,
    slot_id: str,
    target_row: dict[str, Any],
    action: dict[str, Any],
    *,
    candidate_rank: int | str,
    selected_score: float | str,
    candidate_source: str,
    history_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    baseline_target = str(target_row.get("baseline_target", ""))
    oracle_target = str(target_row.get("candidate_target", ""))
    candidate_target = str(action.get("target_entity") or "")
    baseline_meta = target_metadata(baseline_target)
    candidate_meta = target_metadata(candidate_target)
    score = action.get("score", "")
    score_delta = "" if not _has_float(score) or not _has_float(selected_score) else _float(score) - _float(selected_score)
    candidate_action_type = str(action.get("action_type") or "")
    candidate_label = str(action.get("label") or "")
    candidate_is_oracle = (
        candidate_target == oracle_target
        and candidate_action_type == str(target_row.get("candidate_action_type", ""))
    )
    candidate_is_baseline = (
        candidate_target == baseline_target
        and candidate_action_type == str(target_row.get("baseline_action_type", ""))
    )
    role_transition = f"{baseline_meta['role']}->{candidate_meta['role']}"
    subnet_transition = f"{baseline_meta['subnet']}->{candidate_meta['subnet']}"
    single_delta = target_row.get("single_intervention_return_delta", "") if candidate_is_oracle else ""
    single_label = target_row.get("single_intervention_label", "") if candidate_is_oracle else "unknown"
    history_fields = target_history_features(
        history_state,
        agent=str(target_row.get("agent", "")),
        baseline_action_type=str(target_row.get("baseline_action_type", "")),
        baseline_target=baseline_target,
        candidate_action_type=candidate_action_type,
        candidate_target=candidate_target,
    )
    return {
        "label": label,
        "slot_id": slot_id,
        "episode": target_row.get("episode", ""),
        "step": target_row.get("step", ""),
        "step_bucket": step_bucket(target_row.get("step", 0)),
        "agent": target_row.get("agent", ""),
        "baseline_intent": target_row.get("baseline_intent", ""),
        "candidate_intent": target_row.get("candidate_intent", ""),
        "intent_transition": target_row.get("intent_transition", ""),
        "baseline_action_type": target_row.get("baseline_action_type", ""),
        "oracle_action_type": target_row.get("candidate_action_type", ""),
        "candidate_action_type": candidate_action_type,
        "candidate_action_label": normalize_action_label(candidate_label),
        "baseline_target": baseline_target,
        "oracle_target": oracle_target,
        "candidate_target": candidate_target,
        "candidate_source": candidate_source,
        "candidate_rank": candidate_rank,
        "candidate_rank_bucket": rank_bucket(candidate_rank),
        "candidate_score": score,
        "baseline_selected_score": selected_score,
        "candidate_minus_baseline_score": score_delta,
        "score_delta_bucket": score_delta_bucket(score_delta),
        "baseline_target_role": baseline_meta["role"],
        "candidate_target_role": candidate_meta["role"],
        "target_role_transition": role_transition,
        "baseline_target_subnet": baseline_meta["subnet"],
        "candidate_target_subnet": candidate_meta["subnet"],
        "target_subnet_transition": subnet_transition,
        "same_target_subnet": _same_or_unknown(baseline_meta["subnet"], candidate_meta["subnet"]),
        "same_target_role": _same_or_unknown(baseline_meta["role"], candidate_meta["role"]),
        "candidate_is_baseline_selected": int(candidate_is_baseline),
        "candidate_is_oracle_target": int(candidate_is_oracle),
        "oracle_single_intervention_label": target_row.get("single_intervention_label", ""),
        "oracle_single_intervention_return_delta": target_row.get("single_intervention_return_delta", ""),
        "candidate_single_intervention_label": single_label,
        "candidate_single_intervention_return_delta": single_delta,
        "observed_batch_replay_return_delta": target_row.get("observed_batch_replay_return_delta", ""),
        **history_fields,
    }


def _index_action_rows_and_history(
    run_dir: Path,
) -> tuple[dict[RowKey, dict[str, Any]], dict[RowKey, dict[str, Any]]]:
    rows: dict[RowKey, dict[str, Any]] = {}
    history_by_key: dict[RowKey, dict[str, Any]] = {}
    path = run_dir / "action_selection.jsonl"
    loaded_rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if not line:
                continue
            loaded_rows.append(json.loads(line))
    history = new_target_history_state()
    current_episode: int | None = None
    grouped: dict[tuple[int, int], list[dict[str, Any]]] = defaultdict(list)
    for row in loaded_rows:
        grouped[(int(row.get("episode", -1)), int(row.get("step", -1)))].append(row)
    for (episode, _step), step_rows in sorted(grouped.items()):
        if current_episode != episode:
            history = new_target_history_state()
            current_episode = episode
        snapshot = copy_target_history_state(history)
        for row in step_rows:
            key = (int(row.get("episode", -1)), int(row.get("step", -1)), str(row.get("agent", "")))
            rows[key] = row
            history_by_key[key] = copy_target_history_state(snapshot)
        for row in step_rows:
            action = _action_from_log_row(row)
            update_target_history_state(
                history,
                agent=str(row.get("agent", "")),
                action_type=str(action.get("action_type", "")),
                target=str(action.get("target_entity", "")),
            )
    return rows, history_by_key


def _action_from_log_row(row: dict[str, Any]) -> dict[str, Any]:
    for key in ("final_action", "executed_action", "selected_action"):
        action = row.get(key)
        if isinstance(action, dict):
            return action
    return {}


def _key_from_csv_row(row: dict[str, Any]) -> RowKey:
    return (
        int(_float(row.get("episode", -1), -1.0)),
        int(_float(row.get("step", -1), -1.0)),
        str(row.get("agent", "")),
    )


def _selected_score(top_actions: list[dict[str, Any]], target_row: dict[str, Any]) -> float | str:
    baseline_target = str(target_row.get("baseline_target", ""))
    baseline_type = str(target_row.get("baseline_action_type", ""))
    for action in top_actions:
        if str(action.get("action_type", "")) == baseline_type and str(action.get("target_entity", "")) == baseline_target:
            return _float(action.get("score", ""))
    if _has_float(target_row.get("baseline_selected_adjusted_score")):
        return _float(target_row.get("baseline_selected_adjusted_score"))
    if top_actions and _has_float(top_actions[0].get("score", "")):
        return _float(top_actions[0].get("score"))
    return ""


def _group_by_slot(rows: list[dict[str, Any]]) -> dict[str, list[dict[str, Any]]]:
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[str(row.get("slot_id", ""))].append(row)
    return grouped


def _oracle_row(slot_rows: list[dict[str, Any]]) -> dict[str, Any]:
    for row in slot_rows:
        if _bool(row.get("candidate_is_oracle_target")):
            return row
    return {}


def _select_baseline(slot_rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    return _first_ranked([row for row in slot_rows if _bool(row.get("candidate_is_baseline_selected"))])


def _select_top_logged_alt(slot_rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    return _first_ranked(_logged_nonbaseline(slot_rows))


def _select_logged_user_host_alt(slot_rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    return _first_ranked([row for row in _logged_nonbaseline(slot_rows) if row.get("candidate_target_role") == "user_host"])


def _select_logged_same_subnet_user_host_alt(slot_rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    return _first_ranked(
        [
            row
            for row in _logged_nonbaseline(slot_rows)
            if row.get("candidate_target_role") == "user_host" and str(row.get("same_target_subnet", "")) == "1"
        ]
    )


def _select_logged_server_to_user_alt(slot_rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    baseline = _select_baseline(slot_rows)
    if not baseline or baseline.get("baseline_target_role") != "server_host":
        return None
    return _first_ranked([row for row in _logged_nonbaseline(slot_rows) if row.get("candidate_target_role") == "user_host"])


def _select_oracle_if_logged_else_baseline(slot_rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    oracle = _first_ranked(
        [
            row
            for row in slot_rows
            if _bool(row.get("candidate_is_oracle_target")) and row.get("candidate_source") == "logged_topk"
        ]
    )
    return oracle or _select_baseline(slot_rows)


def _select_oracle(slot_rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    return _oracle_row(slot_rows) or None


def _logged_nonbaseline(slot_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        row
        for row in slot_rows
        if row.get("candidate_source") == "logged_topk" and not _bool(row.get("candidate_is_baseline_selected"))
    ]


def _first_ranked(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    if not rows:
        return None
    return sorted(rows, key=lambda row: (_rank_sort_value(row.get("candidate_rank")), str(row.get("candidate_target", ""))))[0]


def _rank_sort_value(rank: Any) -> int:
    if not _has_float(rank):
        return 10_000
    return int(_float(rank))


def _policy_summary(
    label: str,
    policy: str,
    description: str,
    total_slots: int,
    selected: list[dict[str, Any]],
) -> dict[str, Any]:
    oracle_hits = [row for row in selected if _bool(row.get("candidate_is_oracle_target"))]
    deltas = [
        _float(row.get("candidate_single_intervention_return_delta"))
        for row in oracle_hits
        if _has_float(row.get("candidate_single_intervention_return_delta"))
    ]
    helpful = sum(1 for row in oracle_hits if row.get("candidate_single_intervention_label") == "helpful")
    harmful = sum(1 for row in oracle_hits if row.get("candidate_single_intervention_label") == "harmful")
    neutral = sum(1 for row in oracle_hits if row.get("candidate_single_intervention_label") == "neutral")
    logged = sum(1 for row in selected if row.get("candidate_source") == "logged_topk")
    return {
        "label": label,
        "policy": policy,
        "description": description,
        "slots": total_slots,
        "selected_slots": len(selected),
        "selection_rate": _safe_rate(len(selected), total_slots),
        "logged_selection_rate": _safe_rate(logged, len(selected)),
        "oracle_hit_rows": len(oracle_hits),
        "oracle_hit_rate": _safe_rate(len(oracle_hits), total_slots),
        "oracle_helpful_hits": helpful,
        "oracle_harmful_hits": harmful,
        "oracle_neutral_hits": neutral,
        "mean_oracle_hit_single_delta": _mean_or_blank(deltas),
        "reading": _policy_reading(policy, len(oracle_hits), helpful, harmful, total_slots),
    }


def _coverage_reading(oracle_logged_slots: int, total_slots: int) -> str:
    rate = _safe_rate(oracle_logged_slots, total_slots)
    if rate >= 0.75:
        return "oracle_often_available_in_logged_topk"
    if rate >= 0.5:
        return "oracle_partly_available_in_logged_topk"
    return "oracle_mostly_missing_from_logged_topk"


def _policy_reading(policy: str, hits: int, helpful: int, harmful: int, total_slots: int) -> str:
    if policy == "oracle_target_upper_bound":
        return "upper_bound_not_deployable"
    if hits == 0:
        return "no_oracle_recovery"
    if harmful > 0 and helpful > 0:
        return "recovers_oracle_but_hits_mixed_outcomes"
    if harmful > 0:
        return "recovers_oracle_harmful_rows"
    if _safe_rate(hits, total_slots) >= 0.5:
        return "recovers_many_oracle_rows"
    return "limited_oracle_recovery"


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
    candidate_summary: list[dict[str, Any]],
    policy_summary: list[dict[str, Any]],
) -> None:
    summary = candidate_summary[0] if candidate_summary else {}
    lines = [
        "# Target Candidate Ranking Audit",
        "",
        "This is an offline candidate-set diagnostic. It measures whether logged target candidates contain the oracle target and whether simple ranking policies can recover it.",
        "",
        f"- baseline: `{config['baseline']}`",
        f"- target outcome rows: `{config['target_outcome_rows']}`",
        f"- top action field: `{config['top_action_field']}`",
        "",
        "## Candidate Coverage",
        "",
        "| slots | candidate rows | mean candidates | mean logged candidates | oracle in logged top-k | missing oracle added | reading |",
        "|---:|---:|---:|---:|---:|---:|---|",
        "| "
        + " | ".join(
            [
                str(summary.get("slots", 0)),
                str(summary.get("candidate_rows", 0)),
                _fmt(summary.get("mean_candidates_per_slot", "")),
                _fmt(summary.get("mean_logged_candidates_per_slot", "")),
                _fmt(summary.get("oracle_in_logged_topk_rate", "")),
                str(summary.get("oracle_missing_added_slots", 0)),
                str(summary.get("reading", "")),
            ]
        )
        + " |",
        "",
        "## Simple Ranking Policies",
        "",
        "| policy | selected | oracle hit | helpful | harmful | neutral | mean hit delta | reading |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in policy_summary:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["policy"]),
                    _fmt(row["selection_rate"]),
                    _fmt(row["oracle_hit_rate"]),
                    str(row["oracle_helpful_hits"]),
                    str(row["oracle_harmful_hits"]),
                    str(row["oracle_neutral_hits"]),
                    _fmt(row["mean_oracle_hit_single_delta"]),
                    str(row["reading"]),
                ]
            )
            + " |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _same_or_unknown(left: str, right: str) -> str:
    if not left or not right:
        return "unknown"
    return "1" if left == right else "0"


def _safe_rate(count: int, total: int) -> float:
    return 0.0 if total <= 0 else count / total


def _mean_or_blank(values: list[int | float]) -> float | str:
    clean = [float(value) for value in values]
    return mean(clean) if clean else ""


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


def _fmt(value: Any) -> str:
    if value == "":
        return ""
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build candidate-level target ranking diagnostics from logged top actions.")
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--target-outcome-rows", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="target_candidate_ranking")
    parser.add_argument("--top-action-field", default="adjusted_top_actions")
    parser.add_argument("--no-missing-oracle", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    target_rows = load_csv(args.target_outcome_rows)
    candidate_rows = build_target_candidate_rows(
        args.baseline,
        target_rows,
        label=args.label,
        top_action_field=args.top_action_field,
        include_missing_oracle=not args.no_missing_oracle,
    )
    candidate_summary = summarize_candidate_rows(candidate_rows, label=args.label)
    policy_summary = summarize_candidate_policies(candidate_rows, label=args.label)
    config = {
        "baseline": str(args.baseline),
        "target_outcome_rows": str(args.target_outcome_rows),
        "label": args.label,
        "top_action_field": args.top_action_field,
        "include_missing_oracle": not args.no_missing_oracle,
    }
    write_outputs(
        args.out_dir,
        config=config,
        candidate_rows=candidate_rows,
        candidate_summary=candidate_summary,
        policy_summary=policy_summary,
    )
    print(json.dumps(candidate_summary[0], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
