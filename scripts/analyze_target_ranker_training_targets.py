from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


TARGET_MODES: dict[str, str] = {
    "single_helpful_only": "Positive only when a logged oracle target has helpful single-intervention evidence.",
    "batch_positive_safe": "Positive when a logged oracle target is in a positive batch replay and is not single-step harmful.",
}

SIGNATURES: dict[str, tuple[str, ...]] = {
    "action_role": (
        "candidate_action_type",
        "target_role_transition",
        "same_target_subnet",
    ),
    "agent_action_role": (
        "agent",
        "candidate_action_type",
        "target_role_transition",
        "same_target_subnet",
    ),
    "temporal_action_role": (
        "step_bucket",
        "candidate_action_type",
        "target_role_transition",
        "same_target_subnet",
    ),
    "role_rank": (
        "agent",
        "candidate_action_type",
        "target_role_transition",
        "same_target_subnet",
        "candidate_rank_bucket",
    ),
    "action_target": (
        "candidate_action_type",
        "candidate_target",
    ),
    "agent_action_target": (
        "agent",
        "candidate_action_type",
        "candidate_target",
    ),
    "temporal_action_target": (
        "step_bucket",
        "candidate_action_type",
        "candidate_target",
    ),
    "agent_temporal_action_target": (
        "agent",
        "step_bucket",
        "candidate_action_type",
        "candidate_target",
    ),
    "history_target": (
        "candidate_action_type",
        "candidate_target",
        "candidate_agent_action_target_recent_bucket",
        "baseline_agent_action_target_recent_bucket",
    ),
    "agent_history_target": (
        "agent",
        "candidate_action_type",
        "candidate_target",
        "candidate_agent_action_target_recent_bucket",
        "baseline_agent_action_target_recent_bucket",
    ),
    "temporal_history_target": (
        "agent",
        "step_bucket",
        "candidate_action_type",
        "candidate_target",
        "candidate_agent_action_target_recent_bucket",
        "baseline_agent_action_target_recent_bucket",
    ),
    "role_rank_history": (
        "agent",
        "candidate_action_type",
        "target_role_transition",
        "candidate_rank_bucket",
        "candidate_vs_baseline_agent_action_history",
    ),
    "temporal_role_rank": (
        "agent",
        "step_bucket",
        "candidate_action_type",
        "target_role_transition",
        "same_target_subnet",
        "candidate_rank_bucket",
    ),
    "rank_score_role": (
        "agent",
        "candidate_action_type",
        "target_role_transition",
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
    "exact_target_temporal": (
        "agent",
        "step_bucket",
        "candidate_action_type",
        "candidate_target",
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
}


def new_target_history_state() -> dict[str, Counter[tuple[str, ...]]]:
    return {
        "agent_action_target": Counter(),
        "global_action_target": Counter(),
        "agent_target": Counter(),
        "global_target": Counter(),
    }


def copy_target_history_state(
    history: dict[str, Counter[tuple[str, ...]]] | None,
) -> dict[str, Counter[tuple[str, ...]]]:
    if history is None:
        return new_target_history_state()
    return {key: Counter(value) for key, value in history.items()}


def update_target_history_state(
    history: dict[str, Counter[tuple[str, ...]]],
    *,
    agent: str,
    action_type: str,
    target: str,
) -> None:
    if not action_type or not target:
        return
    history["agent_action_target"][(agent, action_type, target)] += 1
    history["global_action_target"][(action_type, target)] += 1
    history["agent_target"][(agent, target)] += 1
    history["global_target"][(target,)] += 1


def target_history_features(
    history: dict[str, Counter[tuple[str, ...]]] | None,
    *,
    agent: str,
    baseline_action_type: str,
    baseline_target: str,
    candidate_action_type: str,
    candidate_target: str,
) -> dict[str, str]:
    state = history or new_target_history_state()
    baseline_agent_action = state["agent_action_target"][(agent, baseline_action_type, baseline_target)]
    candidate_agent_action = state["agent_action_target"][(agent, candidate_action_type, candidate_target)]
    baseline_global_action = state["global_action_target"][(baseline_action_type, baseline_target)]
    candidate_global_action = state["global_action_target"][(candidate_action_type, candidate_target)]
    baseline_agent_target = state["agent_target"][(agent, baseline_target)]
    candidate_agent_target = state["agent_target"][(agent, candidate_target)]
    return {
        "baseline_agent_action_target_recent_bucket": _history_count_bucket(baseline_agent_action),
        "candidate_agent_action_target_recent_bucket": _history_count_bucket(candidate_agent_action),
        "baseline_global_action_target_recent_bucket": _history_count_bucket(baseline_global_action),
        "candidate_global_action_target_recent_bucket": _history_count_bucket(candidate_global_action),
        "baseline_agent_target_recent_bucket": _history_count_bucket(baseline_agent_target),
        "candidate_agent_target_recent_bucket": _history_count_bucket(candidate_agent_target),
        "candidate_vs_baseline_agent_action_history": _history_compare_bucket(
            candidate_agent_action, baseline_agent_action
        ),
        "candidate_vs_baseline_global_action_history": _history_compare_bucket(
            candidate_global_action, baseline_global_action
        ),
    }


def load_csv(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def build_ranker_rows(candidate_rows: list[dict[str, Any]], *, label: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for row in candidate_rows:
        enriched = dict(row)
        enriched["label"] = label
        enriched["ranker_candidate_scope"] = _candidate_scope(row)
        enriched["single_helpful_target"] = int(_target_state(row, "single_helpful_only") == "positive")
        enriched["single_harmful_target"] = int(_target_state(row, "single_helpful_only") == "unsafe")
        enriched["batch_positive_safe_target"] = int(_target_state(row, "batch_positive_safe") == "positive")
        enriched["batch_positive_harmful_conflict"] = int(
            _is_logged_oracle_alternative(row)
            and _single_label(row) == "harmful"
            and _float(row.get("observed_batch_replay_return_delta")) > 0
        )
        for name, fields in SIGNATURES.items():
            enriched[f"signature_{name}"] = _signature(row, fields)
        rows.append(enriched)
    return rows


def summarize_slot_targets(rows: list[dict[str, Any]], *, label: str) -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []
    for slot_id, slot_rows in sorted(_group_by_slot(rows).items(), key=lambda item: _slot_sort_key(item[0])):
        oracle = _oracle_row(slot_rows)
        logged_oracle = oracle if oracle.get("candidate_source") == "logged_topk" else {}
        missing_oracle = oracle if oracle.get("candidate_source") == "oracle_missing_from_logged_topk" else {}
        summaries.append(
            {
                "label": label,
                "slot_id": slot_id,
                "episode": _first_value(slot_rows, "episode"),
                "step": _first_value(slot_rows, "step"),
                "step_bucket": _first_value(slot_rows, "step_bucket"),
                "agent": _first_value(slot_rows, "agent"),
                "baseline_action_type": _first_value(slot_rows, "baseline_action_type"),
                "oracle_action_type": _first_value(slot_rows, "oracle_action_type"),
                "baseline_target": _first_value(slot_rows, "baseline_target"),
                "oracle_target": _first_value(slot_rows, "oracle_target"),
                "logged_candidate_rows": sum(1 for row in slot_rows if row.get("candidate_source") == "logged_topk"),
                "logged_alternative_rows": len(_logged_alternatives(slot_rows)),
                "oracle_source": oracle.get("candidate_source", ""),
                "oracle_single_intervention_label": oracle.get("candidate_single_intervention_label", ""),
                "oracle_single_intervention_return_delta": oracle.get("candidate_single_intervention_return_delta", ""),
                "observed_batch_replay_return_delta": oracle.get("observed_batch_replay_return_delta", ""),
                "single_helpful_logged_target": int(bool(logged_oracle) and _single_label(logged_oracle) == "helpful"),
                "single_harmful_logged_target": int(bool(logged_oracle) and _single_label(logged_oracle) == "harmful"),
                "single_helpful_missing_oracle": int(bool(missing_oracle) and _single_label(missing_oracle) == "helpful"),
                "batch_positive_safe_logged_target": int(
                    bool(logged_oracle)
                    and _float(logged_oracle.get("observed_batch_replay_return_delta")) > 0
                    and _single_label(logged_oracle) != "harmful"
                ),
                "batch_positive_safe_missing_oracle": int(
                    bool(missing_oracle)
                    and _float(missing_oracle.get("observed_batch_replay_return_delta")) > 0
                    and _single_label(missing_oracle) != "harmful"
                ),
                "reading": _slot_reading(logged_oracle, missing_oracle),
            }
        )
    return summaries


def summarize_dataset(slot_rows: list[dict[str, Any]], *, label: str) -> list[dict[str, Any]]:
    total = len(slot_rows)
    single_logged = sum(int(row["single_helpful_logged_target"]) for row in slot_rows)
    single_missing = sum(int(row["single_helpful_missing_oracle"]) for row in slot_rows)
    harmful_logged = sum(int(row["single_harmful_logged_target"]) for row in slot_rows)
    batch_logged = sum(int(row["batch_positive_safe_logged_target"]) for row in slot_rows)
    batch_missing = sum(int(row["batch_positive_safe_missing_oracle"]) for row in slot_rows)
    return [
        {
            "label": label,
            "slots": total,
            "single_helpful_logged_targets": single_logged,
            "single_helpful_missing_oracle": single_missing,
            "single_helpful_logged_rate": _safe_rate(single_logged, total),
            "single_harmful_logged_targets": harmful_logged,
            "batch_positive_safe_logged_targets": batch_logged,
            "batch_positive_safe_missing_oracle": batch_missing,
            "batch_positive_safe_logged_rate": _safe_rate(batch_logged, total),
            "reading": _dataset_reading(single_logged, single_missing, harmful_logged, batch_logged, total),
        }
    ]


def evaluate_ranker_policies(
    rows: list[dict[str, Any]],
    *,
    label: str,
    split_field: str = "episode",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    split_rows: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    slots = _group_by_slot(rows)
    split_values = sorted({_first_value(slot_rows, split_field) for slot_rows in slots.values()})
    for target_mode in TARGET_MODES:
        upper_decisions = _oracle_upper_bound_decisions(slots, target_mode)
        summary_rows.append(_decision_summary(label, target_mode, "oracle_upper_bound", "", upper_decisions))
        for signature_name, fields in SIGNATURES.items():
            all_decisions: list[dict[str, Any]] = []
            for split_value in split_values:
                train_slots = {
                    slot_id: slot_rows
                    for slot_id, slot_rows in slots.items()
                    if _first_value(slot_rows, split_field) != split_value
                }
                test_slots = {
                    slot_id: slot_rows
                    for slot_id, slot_rows in slots.items()
                    if _first_value(slot_rows, split_field) == split_value
                }
                positive_signatures = _learn_signatures(train_slots, target_mode, fields, desired_state="positive")
                unsafe_signatures = _learn_signatures(train_slots, target_mode, fields, desired_state="unsafe")
                conflict_signatures = positive_signatures & unsafe_signatures
                decisions = _signature_decisions(test_slots, target_mode, fields, positive_signatures, unsafe_signatures)
                all_decisions.extend(decisions)
                split_rows.append(
                    _decision_summary(
                        label,
                        target_mode,
                        "split_signature_ranker",
                        signature_name,
                        decisions,
                        split_field=split_field,
                        split_value=split_value,
                        train_slots=len(train_slots),
                        test_slots=len(test_slots),
                        positive_signatures=len(positive_signatures),
                        unsafe_signatures=len(unsafe_signatures),
                        conflict_signatures=len(conflict_signatures),
                    )
                )
            summary_rows.append(
                _decision_summary(
                    label,
                    target_mode,
                    "split_signature_ranker",
                    signature_name,
                    all_decisions,
                    split_field=split_field,
                    split_value="all",
                )
            )
    return split_rows, summary_rows


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    ranker_rows: list[dict[str, Any]],
    slot_summary: list[dict[str, Any]],
    dataset_summary: list[dict[str, Any]],
    split_summary: list[dict[str, Any]],
    policy_summary: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True), encoding="utf-8")
    _write_csv(out_dir / "target_ranker_rows.csv", ranker_rows)
    _write_csv(out_dir / "target_ranker_slot_summary.csv", slot_summary)
    _write_csv(out_dir / "target_ranker_dataset_summary.csv", dataset_summary)
    _write_csv(out_dir / "target_ranker_split_summary.csv", split_summary)
    _write_csv(out_dir / "target_ranker_policy_summary.csv", policy_summary)
    _write_report(out_dir / "target_ranker_training_audit.md", config, dataset_summary, policy_summary)


def _oracle_upper_bound_decisions(
    slots: dict[str, list[dict[str, Any]]],
    target_mode: str,
) -> list[dict[str, Any]]:
    decisions: list[dict[str, Any]] = []
    for slot_id, slot_rows in slots.items():
        choice = _first_ranked(
            [
                row
                for row in _logged_alternatives(slot_rows)
                if _target_state(row, target_mode) == "positive"
            ]
        )
        decisions.append(_decision(slot_id, slot_rows, target_mode, choice, "oracle_upper_bound"))
    return decisions


def _signature_decisions(
    slots: dict[str, list[dict[str, Any]]],
    target_mode: str,
    fields: tuple[str, ...],
    positive_signatures: set[str],
    unsafe_signatures: set[str],
) -> list[dict[str, Any]]:
    decisions: list[dict[str, Any]] = []
    usable_positive = positive_signatures - unsafe_signatures
    for slot_id, slot_rows in slots.items():
        choice = None
        for row in _first_ranked_list(_logged_alternatives(slot_rows)):
            signature = _signature(row, fields)
            if signature in unsafe_signatures:
                continue
            if signature in usable_positive:
                choice = row
                break
        decisions.append(_decision(slot_id, slot_rows, target_mode, choice, "signature_match"))
    return decisions


def _decision(
    slot_id: str,
    slot_rows: list[dict[str, Any]],
    target_mode: str,
    choice: dict[str, Any] | None,
    reason: str,
) -> dict[str, Any]:
    positive_slot = any(_target_state(row, target_mode) == "positive" for row in _logged_alternatives(slot_rows))
    unsafe_slot = any(_target_state(row, target_mode) == "unsafe" for row in _logged_alternatives(slot_rows))
    if choice is None:
        return {
            "slot_id": slot_id,
            "selected": 0,
            "selected_oracle": 0,
            "selected_positive": 0,
            "selected_unsafe": 0,
            "selected_neutral_oracle": 0,
            "selected_unknown": 0,
            "positive_slot": int(positive_slot),
            "unsafe_slot": int(unsafe_slot),
            "selection_reason": "keep_baseline",
        }
    state = _target_state(choice, target_mode)
    selected_oracle = _bool(choice.get("candidate_is_oracle_target"))
    return {
        "slot_id": slot_id,
        "selected": 1,
        "selected_oracle": int(selected_oracle),
        "selected_positive": int(state == "positive"),
        "selected_unsafe": int(state == "unsafe"),
        "selected_neutral_oracle": int(selected_oracle and _single_label(choice) == "neutral"),
        "selected_unknown": int(not selected_oracle),
        "positive_slot": int(positive_slot),
        "unsafe_slot": int(unsafe_slot),
        "selection_reason": reason,
    }


def _decision_summary(
    label: str,
    target_mode: str,
    policy: str,
    signature: str,
    decisions: list[dict[str, Any]],
    **extra: Any,
) -> dict[str, Any]:
    slots = len(decisions)
    selected = sum(int(row["selected"]) for row in decisions)
    positive_slots = sum(int(row["positive_slot"]) for row in decisions)
    unsafe_slots = sum(int(row["unsafe_slot"]) for row in decisions)
    positive_hits = sum(int(row["selected_positive"]) for row in decisions)
    unsafe_hits = sum(int(row["selected_unsafe"]) for row in decisions)
    unknown_hits = sum(int(row["selected_unknown"]) for row in decisions)
    neutral_oracle_hits = sum(int(row["selected_neutral_oracle"]) for row in decisions)
    summary = {
        "label": label,
        "target_mode": target_mode,
        "policy": policy,
        "signature": signature,
        "slots": slots,
        "selected_slots": selected,
        "selection_rate": _safe_rate(selected, slots),
        "positive_target_slots": positive_slots,
        "positive_target_hits": positive_hits,
        "positive_target_hit_rate": _safe_rate(positive_hits, positive_slots),
        "unsafe_target_slots": unsafe_slots,
        "unsafe_selected_rows": unsafe_hits,
        "unsafe_avoid_rate": _safe_rate(unsafe_slots - unsafe_hits, unsafe_slots),
        "neutral_oracle_selected_rows": neutral_oracle_hits,
        "unknown_selected_rows": unknown_hits,
        "reading": _policy_reading(policy, positive_slots, positive_hits, unsafe_hits, unknown_hits),
    }
    summary.update(extra)
    return summary


def _learn_signatures(
    slots: dict[str, list[dict[str, Any]]],
    target_mode: str,
    fields: tuple[str, ...],
    *,
    desired_state: str,
) -> set[str]:
    signatures: set[str] = set()
    for slot_rows in slots.values():
        for row in _logged_alternatives(slot_rows):
            if _target_state(row, target_mode) == desired_state:
                signatures.add(_signature(row, fields))
    return signatures


def _target_state(row: dict[str, Any], target_mode: str) -> str:
    if not _is_logged_oracle_alternative(row):
        return "unknown"
    single_label = _single_label(row)
    if single_label == "harmful":
        return "unsafe"
    if target_mode == "single_helpful_only":
        return "positive" if single_label == "helpful" else "neutral"
    if target_mode == "batch_positive_safe":
        return "positive" if _float(row.get("observed_batch_replay_return_delta")) > 0 else "neutral"
    raise ValueError(f"Unknown target mode: {target_mode}")


def _candidate_scope(row: dict[str, Any]) -> str:
    if row.get("candidate_source") == "oracle_missing_from_logged_topk":
        return "missing_oracle_upper_bound"
    if _bool(row.get("candidate_is_baseline_selected")):
        return "baseline_selected"
    if row.get("candidate_source") == "logged_topk":
        return "logged_alternative"
    return "other"


def _slot_reading(logged_oracle: dict[str, Any], missing_oracle: dict[str, Any]) -> str:
    if logged_oracle and _single_label(logged_oracle) == "helpful":
        return "logged_single_helpful_target"
    if logged_oracle and _single_label(logged_oracle) == "harmful":
        return "logged_single_harmful_target"
    if missing_oracle and _single_label(missing_oracle) == "helpful":
        return "helpful_oracle_missing_from_logged_topk"
    if logged_oracle:
        return "logged_oracle_neutral_or_batch_only"
    if missing_oracle:
        return "oracle_missing_from_logged_topk"
    return "oracle_absent"


def _dataset_reading(
    single_logged: int,
    single_missing: int,
    harmful_logged: int,
    batch_logged: int,
    total: int,
) -> str:
    if single_logged == 0 and single_missing > 0:
        return "helpful_signal_mostly_missing_from_logged_candidates"
    if single_logged <= 1 and harmful_logged > single_logged:
        return "logged_single_helpful_signal_too_sparse_for_safe_ranker"
    if _safe_rate(batch_logged, total) >= 0.25 and harmful_logged == 0:
        return "batch_positive_signal_promising"
    return "requires_split_validation"


def _policy_reading(
    policy: str,
    positive_slots: int,
    positive_hits: int,
    unsafe_hits: int,
    unknown_hits: int,
) -> str:
    if policy == "oracle_upper_bound":
        if positive_slots == 0:
            return "no_logged_positive_upper_bound"
        return "upper_bound_not_deployable"
    if unsafe_hits > 0:
        return "no_go_selects_known_harmful"
    if unknown_hits > 0:
        return "hold_selects_unverified_candidate"
    if positive_slots == 0:
        return "no_positive_test_signal"
    if positive_hits == 0:
        return "no_go_misses_positive_targets"
    if _safe_rate(positive_hits, positive_slots) >= 0.5:
        return "split_signal_promising"
    return "hold_sparse_positive_recovery"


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


def _logged_alternatives(slot_rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        row
        for row in slot_rows
        if row.get("candidate_source") == "logged_topk" and not _bool(row.get("candidate_is_baseline_selected"))
    ]


def _is_logged_oracle_alternative(row: dict[str, Any]) -> bool:
    return (
        row.get("candidate_source") == "logged_topk"
        and _bool(row.get("candidate_is_oracle_target"))
        and not _bool(row.get("candidate_is_baseline_selected"))
    )


def _first_ranked(rows: list[dict[str, Any]]) -> dict[str, Any] | None:
    ranked = _first_ranked_list(rows)
    return ranked[0] if ranked else None


def _first_ranked_list(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return sorted(rows, key=lambda row: (_rank_sort_value(row.get("candidate_rank")), str(row.get("candidate_target", ""))))


def _rank_sort_value(rank: Any) -> int:
    if not _has_float(rank):
        return 10_000
    return int(_float(rank))


def _signature(row: dict[str, Any], fields: tuple[str, ...]) -> str:
    return "|".join(str(row.get(field, "")) for field in fields)


def _first_value(rows: list[dict[str, Any]], key: str) -> str:
    for row in rows:
        value = row.get(key, "")
        if value != "":
            return str(value)
    return ""


def _single_label(row: dict[str, Any]) -> str:
    return str(row.get("candidate_single_intervention_label", "")).strip().lower()


def _slot_sort_key(slot_id: str) -> tuple[int, str]:
    return (int(_float(slot_id, 1_000_000.0)), slot_id)


def _safe_rate(count: int, total: int) -> float:
    return 0.0 if total <= 0 else count / total


def _history_count_bucket(count: int) -> str:
    if count <= 0:
        return "hist_0"
    if count == 1:
        return "hist_1"
    if count <= 3:
        return "hist_2_3"
    return "hist_4_plus"


def _history_compare_bucket(candidate_count: int, baseline_count: int) -> str:
    if candidate_count == 0 and baseline_count == 0:
        return "both_unseen"
    if candidate_count > baseline_count:
        return "candidate_more_seen"
    if baseline_count > candidate_count:
        return "baseline_more_seen"
    return "equally_seen"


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


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_report(
    path: Path,
    config: dict[str, Any],
    dataset_summary: list[dict[str, Any]],
    policy_summary: list[dict[str, Any]],
) -> None:
    dataset = dataset_summary[0] if dataset_summary else {}
    lines = [
        "# Target Ranker Training Target Audit",
        "",
        "This offline diagnostic converts candidate target rows into outcome-aware ranker labels and evaluates simple train/test signature rankers. It does not change the actor, mediator, or action search.",
        "",
        f"- candidate rows: `{config['candidate_rows']}`",
        f"- split field: `{config['split_field']}`",
        "",
        "## Dataset Signal",
        "",
        "| slots | single helpful logged | single helpful missing | harmful logged | batch-positive safe logged | reading |",
        "|---:|---:|---:|---:|---:|---|",
        "| "
        + " | ".join(
            [
                str(dataset.get("slots", 0)),
                str(dataset.get("single_helpful_logged_targets", 0)),
                str(dataset.get("single_helpful_missing_oracle", 0)),
                str(dataset.get("single_harmful_logged_targets", 0)),
                str(dataset.get("batch_positive_safe_logged_targets", 0)),
                str(dataset.get("reading", "")),
            ]
        )
        + " |",
        "",
        "## Policy Summary",
        "",
        "| target mode | policy | signature | selected | positive hit | unsafe selected | unknown selected | reading |",
        "|---|---|---|---:|---:|---:|---:|---|",
    ]
    for row in policy_summary:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["target_mode"]),
                    str(row["policy"]),
                    str(row["signature"]),
                    _fmt(row["selection_rate"]),
                    _fmt(row["positive_target_hit_rate"]),
                    str(row["unsafe_selected_rows"]),
                    str(row["unknown_selected_rows"]),
                    str(row["reading"]),
                ]
            )
            + " |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Build offline target-ranker training labels and split diagnostics.")
    parser.add_argument("--candidate-rows", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="target_ranker_training_targets")
    parser.add_argument("--split-field", default="episode")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    candidate_rows = load_csv(args.candidate_rows)
    ranker_rows = build_ranker_rows(candidate_rows, label=args.label)
    slot_summary = summarize_slot_targets(ranker_rows, label=args.label)
    dataset_summary = summarize_dataset(slot_summary, label=args.label)
    split_summary, policy_summary = evaluate_ranker_policies(ranker_rows, label=args.label, split_field=args.split_field)
    config = {
        "candidate_rows": str(args.candidate_rows),
        "label": args.label,
        "split_field": args.split_field,
        "target_modes": TARGET_MODES,
        "signatures": {name: list(fields) for name, fields in SIGNATURES.items()},
    }
    write_outputs(
        args.out_dir,
        config=config,
        ranker_rows=ranker_rows,
        slot_summary=slot_summary,
        dataset_summary=dataset_summary,
        split_summary=split_summary,
        policy_summary=policy_summary,
    )
    print(json.dumps(dataset_summary[0], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
