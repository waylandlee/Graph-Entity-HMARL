from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.analyze_target_ranker_training_targets import (
    TARGET_MODES,
    _candidate_scope,
    _first_value,
    _group_by_slot,
    _logged_alternatives,
    _target_state,
)


FEATURE_PRESETS: dict[str, tuple[str, ...]] = {
    "score": (
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
    "action_score": (
        "baseline_action_type",
        "candidate_action_type",
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
    "policy": (
        "agent",
        "step_bucket",
        "baseline_action_type",
        "candidate_action_type",
        "target_role_transition",
        "same_target_subnet",
        "candidate_rank_bucket",
        "score_delta_bucket",
        "candidate_vs_baseline_agent_action_history",
        "candidate_vs_baseline_global_action_history",
    ),
    "policy_history": (
        "agent",
        "step_bucket",
        "baseline_action_type",
        "candidate_action_type",
        "target_role_transition",
        "same_target_subnet",
        "candidate_rank_bucket",
        "score_delta_bucket",
        "baseline_agent_action_target_recent_bucket",
        "candidate_agent_action_target_recent_bucket",
        "baseline_global_action_target_recent_bucket",
        "candidate_global_action_target_recent_bucket",
        "baseline_agent_target_recent_bucket",
        "candidate_agent_target_recent_bucket",
        "candidate_vs_baseline_agent_action_history",
        "candidate_vs_baseline_global_action_history",
    ),
}


@dataclass
class LinearModel:
    preset: str
    fields: tuple[str, ...]
    label: str
    weights: dict[str, float]
    train_rows: int
    positive_rows: int


def load_csv(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def train_model(
    source_rows: list[dict[str, Any]],
    *,
    preset: str,
    target_mode: str,
    label: str,
    epochs: int,
    learning_rate: float,
    l2: float,
    class_weight_cap: float,
) -> LinearModel:
    if preset not in FEATURE_PRESETS:
        raise ValueError(f"Unknown preset: {preset}")
    if target_mode not in TARGET_MODES:
        raise ValueError(f"Unknown target mode: {target_mode}")
    rows = [row for row in source_rows if _candidate_scope(row) == "logged_alternative"]
    positive_rows = sum(1 for row in rows if _binary_label(row, target_mode, label) == 1)
    negative_rows = max(0, len(rows) - positive_rows)
    positive_weight = 1.0
    if positive_rows > 0:
        positive_weight = min(class_weight_cap, max(1.0, negative_rows / positive_rows))

    weights: dict[str, float] = {}
    for _ in range(max(0, epochs)):
        for row in rows:
            y = _binary_label(row, target_mode, label)
            features = _features(row, preset)
            prediction = _sigmoid(_dot(weights, features))
            sample_weight = positive_weight if y else 1.0
            error = (prediction - y) * sample_weight
            for key, value in features.items():
                old_weight = weights.get(key, 0.0)
                weights[key] = old_weight - learning_rate * (error * value + l2 * old_weight)

    return LinearModel(
        preset=preset,
        fields=FEATURE_PRESETS[preset],
        label=label,
        weights=weights,
        train_rows=len(rows),
        positive_rows=positive_rows,
    )


def build_source_cv_decisions(
    source_rows: list[dict[str, Any]],
    *,
    label: str,
    preset: str,
    target_mode: str,
    split_field: str,
    epochs: int,
    learning_rate: float,
    l2: float,
    class_weight_cap: float,
    min_positive_prob: float,
    max_unsafe_prob: float,
    min_utility: float,
    unsafe_penalty: float,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    slots = _group_by_slot(source_rows)
    split_values = sorted({_first_value(slot_rows, split_field) for slot_rows in slots.values()})
    decisions: list[dict[str, Any]] = []
    summary: list[dict[str, Any]] = []
    for split_value in split_values:
        train_rows = [
            row for slot_rows in slots.values() if _first_value(slot_rows, split_field) != split_value for row in slot_rows
        ]
        test_slots = {
            slot_id: slot_rows
            for slot_id, slot_rows in slots.items()
            if _first_value(slot_rows, split_field) == split_value
        }
        positive_model = train_model(
            train_rows,
            preset=preset,
            target_mode=target_mode,
            label="positive",
            epochs=epochs,
            learning_rate=learning_rate,
            l2=l2,
            class_weight_cap=class_weight_cap,
        )
        unsafe_model = train_model(
            train_rows,
            preset=preset,
            target_mode=target_mode,
            label="unsafe",
            epochs=epochs,
            learning_rate=learning_rate,
            l2=l2,
            class_weight_cap=class_weight_cap,
        )
        split_decisions = [
            _source_decision_row(
                label,
                slot_id,
                slot_rows,
                positive_model,
                unsafe_model,
                target_mode=target_mode,
                split_field=split_field,
                split_value=split_value,
                min_positive_prob=min_positive_prob,
                max_unsafe_prob=max_unsafe_prob,
                min_utility=min_utility,
                unsafe_penalty=unsafe_penalty,
            )
            for slot_id, slot_rows in sorted(test_slots.items(), key=lambda item: _slot_sort_key(item[0]))
        ]
        decisions.extend(split_decisions)
        summary.append(
            _summary_row(
                label,
                split_decisions,
                preset=preset,
                target_mode=target_mode,
                group=f"{split_field}:{split_value}",
                train_rows=positive_model.train_rows,
                positive_train_rows=positive_model.positive_rows,
                unsafe_train_rows=unsafe_model.positive_rows,
            )
        )
    return decisions, summary


def build_transfer_decisions(
    source_rows: list[dict[str, Any]],
    candidate_rows: list[dict[str, Any]],
    *,
    label: str,
    preset: str,
    target_mode: str,
    epochs: int,
    learning_rate: float,
    l2: float,
    class_weight_cap: float,
    min_positive_prob: float,
    max_unsafe_prob: float,
    min_utility: float,
    unsafe_penalty: float,
    run_label_filter: str | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    positive_model = train_model(
        source_rows,
        preset=preset,
        target_mode=target_mode,
        label="positive",
        epochs=epochs,
        learning_rate=learning_rate,
        l2=l2,
        class_weight_cap=class_weight_cap,
    )
    unsafe_model = train_model(
        source_rows,
        preset=preset,
        target_mode=target_mode,
        label="unsafe",
        epochs=epochs,
        learning_rate=learning_rate,
        l2=l2,
        class_weight_cap=class_weight_cap,
    )
    filtered_rows = [
        row for row in candidate_rows if run_label_filter is None or run_label_filter in str(row.get("run_label", ""))
    ]
    slots: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in dedupe_candidate_rows(filtered_rows):
        slots[str(row.get("slot_key", ""))].append(row)
    decisions = [
        _transfer_decision_row(
            label,
            slot_key,
            slot_rows,
            positive_model,
            unsafe_model,
            target_mode=target_mode,
            min_positive_prob=min_positive_prob,
            max_unsafe_prob=max_unsafe_prob,
            min_utility=min_utility,
            unsafe_penalty=unsafe_penalty,
        )
        for slot_key, slot_rows in sorted(slots.items(), key=lambda item: _transfer_slot_sort_key(item[0], item[1]))
    ]
    summary = [
        _summary_row(
            label,
            decisions,
            preset=preset,
            target_mode=target_mode,
            group="transfer_overall",
            train_rows=positive_model.train_rows,
            positive_train_rows=positive_model.positive_rows,
            unsafe_train_rows=unsafe_model.positive_rows,
        )
    ]
    for run_label in sorted({str(row.get("run_label", "")) for row in decisions}):
        run_decisions = [row for row in decisions if str(row.get("run_label", "")) == run_label]
        summary.append(
            _summary_row(
                label,
                run_decisions,
                preset=preset,
                target_mode=target_mode,
                group=f"run:{run_label}",
                train_rows=positive_model.train_rows,
                positive_train_rows=positive_model.positive_rows,
                unsafe_train_rows=unsafe_model.positive_rows,
            )
        )
    replacements = [_replacement_row(row) for row in decisions if int(row.get("selected", 0)) == 1]
    return decisions, summary, replacements


def dedupe_candidate_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    deduped: dict[tuple[str, str, str], dict[str, Any]] = {}
    for row in rows:
        key = (
            str(row.get("run_label", "")),
            str(row.get("slot_key", "")),
            str(row.get("candidate_index", "")),
        )
        current = deduped.get(key)
        if current is None or _candidate_sort_key(row) < _candidate_sort_key(current):
            deduped[key] = row
    return [deduped[key] for key in sorted(deduped, key=lambda item: (item[0], item[1], _float(item[2], 1_000_000.0)))]


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    source_cv_decisions: list[dict[str, Any]],
    source_cv_summary: list[dict[str, Any]],
    transfer_decisions: list[dict[str, Any]],
    transfer_summary: list[dict[str, Any]],
    replacement_rows: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _write_csv(out_dir / "target_learned_ranker_source_cv_decisions.csv", source_cv_decisions)
    _write_csv(out_dir / "target_learned_ranker_source_cv_summary.csv", source_cv_summary)
    _write_csv(out_dir / "target_learned_ranker_transfer_decisions.csv", transfer_decisions)
    _write_csv(out_dir / "target_learned_ranker_transfer_summary.csv", transfer_summary)
    _write_csv(out_dir / "target_learned_ranker_replacement_rows.csv", replacement_rows)
    _write_report(out_dir / "target_learned_ranker_audit.md", config, source_cv_summary, transfer_summary)


def _source_decision_row(
    label: str,
    slot_id: str,
    slot_rows: list[dict[str, Any]],
    positive_model: LinearModel,
    unsafe_model: LinearModel,
    *,
    target_mode: str,
    split_field: str,
    split_value: str,
    min_positive_prob: float,
    max_unsafe_prob: float,
    min_utility: float,
    unsafe_penalty: float,
) -> dict[str, Any]:
    candidates = _logged_alternatives(slot_rows)
    scored = [_scored_candidate(row, positive_model, unsafe_model, unsafe_penalty=unsafe_penalty) for row in candidates]
    choice, reason = _choose_candidate(
        scored,
        min_positive_prob=min_positive_prob,
        max_unsafe_prob=max_unsafe_prob,
        min_utility=min_utility,
    )
    row = _base_decision(label, slot_id, slot_rows, choice, reason)
    row.update(
        {
            "preset": positive_model.preset,
            "target_mode": target_mode,
            "split_field": split_field,
            "split_value": split_value,
            "positive_slot": int(any(_target_state(candidate, target_mode) == "positive" for candidate in candidates)),
            "unsafe_slot": int(any(_target_state(candidate, target_mode) == "unsafe" for candidate in candidates)),
        }
    )
    if choice is None:
        row.update(_empty_selection_fields())
        return row
    state = _target_state(choice, target_mode)
    row.update(choice)
    row.update(
        {
            "selected": 1,
            "selected_positive": int(state == "positive"),
            "selected_unsafe": int(state == "unsafe"),
            "selected_unknown": int(state == "unknown"),
            "selected_target_state": state,
        }
    )
    return row


def _transfer_decision_row(
    label: str,
    slot_key: str,
    slot_rows: list[dict[str, Any]],
    positive_model: LinearModel,
    unsafe_model: LinearModel,
    *,
    target_mode: str,
    min_positive_prob: float,
    max_unsafe_prob: float,
    min_utility: float,
    unsafe_penalty: float,
) -> dict[str, Any]:
    scored = [_scored_candidate(row, positive_model, unsafe_model, unsafe_penalty=unsafe_penalty) for row in slot_rows]
    choice, reason = _choose_candidate(
        scored,
        min_positive_prob=min_positive_prob,
        max_unsafe_prob=max_unsafe_prob,
        min_utility=min_utility,
    )
    row = _base_decision(label, slot_key, slot_rows, choice, reason)
    row.update(
        {
            "preset": positive_model.preset,
            "target_mode": target_mode,
            "split_field": "transfer",
            "split_value": "heldout_candidate_rows",
            "positive_slot": "",
            "unsafe_slot": "",
        }
    )
    if choice is None:
        row.update(_empty_selection_fields())
        return row
    row.update(choice)
    row.update(
        {
            "selected": 1,
            "selected_positive": "",
            "selected_unsafe": "",
            "selected_unknown": "",
            "selected_target_state": "unlabeled_transfer",
        }
    )
    return row


def _features(row: dict[str, Any], preset: str) -> dict[str, float]:
    values: dict[str, float] = {"bias": 1.0}
    for field in FEATURE_PRESETS[preset]:
        raw = str(row.get(field, ""))
        values[f"{field}={raw if raw else '<missing>'}"] = 1.0
    rank = _float(row.get("candidate_rank"), 99.0)
    values["num:candidate_rank_clipped"] = min(rank, 10.0) / 10.0
    values["num:candidate_rank_inverse"] = 1.0 / max(1.0, rank)
    values["num:candidate_score"] = _clip(_float(row.get("candidate_score"), 0.0), -5.0, 5.0)
    values["num:score_delta"] = _clip(_float(row.get("candidate_minus_baseline_score"), 0.0), -2.0, 2.0)
    values["num:same_target_subnet"] = 1.0 if _bool(row.get("same_target_subnet")) else 0.0
    return values


def _scored_candidate(
    row: dict[str, Any],
    positive_model: LinearModel,
    unsafe_model: LinearModel,
    *,
    unsafe_penalty: float,
) -> dict[str, Any]:
    scored = dict(row)
    features = _features(row, positive_model.preset)
    positive_prob = _sigmoid(_dot(positive_model.weights, features))
    unsafe_prob = _sigmoid(_dot(unsafe_model.weights, features))
    scored.update(
        {
            "learned_positive_prob": positive_prob,
            "learned_unsafe_prob": unsafe_prob,
            "learned_utility": positive_prob - unsafe_penalty * unsafe_prob,
        }
    )
    return scored


def _choose_candidate(
    rows: list[dict[str, Any]],
    *,
    min_positive_prob: float,
    max_unsafe_prob: float,
    min_utility: float,
) -> tuple[dict[str, Any] | None, str]:
    if not rows:
        return None, "no_candidates"
    sorted_rows = sorted(rows, key=_scored_sort_key)
    eligible = [
        row
        for row in sorted_rows
        if _float(row.get("learned_positive_prob")) >= min_positive_prob
        and _float(row.get("learned_unsafe_prob")) <= max_unsafe_prob
        and _float(row.get("learned_utility")) >= min_utility
    ]
    if eligible:
        return eligible[0], "learned_ranker_match"
    best = sorted_rows[0]
    if _float(best.get("learned_positive_prob")) < min_positive_prob:
        return None, "below_positive_threshold"
    if _float(best.get("learned_unsafe_prob")) > max_unsafe_prob:
        return None, "above_unsafe_threshold"
    return None, "below_utility_threshold"


def _base_decision(
    label: str,
    slot_id: str,
    slot_rows: list[dict[str, Any]],
    choice: dict[str, Any] | None,
    reason: str,
) -> dict[str, Any]:
    first = slot_rows[0] if slot_rows else {}
    baseline_action_type = str(first.get("baseline_action_type", ""))
    return {
        "label": label,
        "slot_id": slot_id,
        "slot_key": slot_id,
        "run_label": first.get("run_label", ""),
        "episode": first.get("episode", ""),
        "step": first.get("step", ""),
        "step_bucket": first.get("step_bucket", ""),
        "agent": first.get("agent", ""),
        "slot_candidate_rows": len(slot_rows),
        "selection_reason": reason,
        "baseline_action_type": baseline_action_type,
        "baseline_target": first.get("baseline_target", ""),
        "baseline_intent": first.get("baseline_intent", _intent_for_action_type(baseline_action_type)),
        "candidate_intent": "" if choice is None else choice.get(
            "candidate_intent", _intent_for_action_type(str(choice.get("candidate_action_type", "")))
        ),
    }


def _empty_selection_fields() -> dict[str, Any]:
    return {
        "selected": 0,
        "selected_positive": 0,
        "selected_unsafe": 0,
        "selected_unknown": 0,
        "selected_target_state": "",
        "candidate_action_type": "",
        "candidate_target": "",
        "candidate_index": "",
        "candidate_rank": "",
        "candidate_rank_bucket": "",
        "score_delta_bucket": "",
        "candidate_minus_baseline_score": "",
        "learned_positive_prob": "",
        "learned_unsafe_prob": "",
        "learned_utility": "",
    }


def _summary_row(
    label: str,
    decisions: list[dict[str, Any]],
    *,
    preset: str,
    target_mode: str,
    group: str,
    train_rows: int,
    positive_train_rows: int,
    unsafe_train_rows: int,
) -> dict[str, Any]:
    selected = [row for row in decisions if int(row.get("selected", 0)) == 1]
    positive_hits = sum(int(row.get("selected_positive", 0) or 0) for row in selected)
    unsafe_hits = sum(int(row.get("selected_unsafe", 0) or 0) for row in selected)
    unknown_hits = sum(int(row.get("selected_unknown", 0) or 0) for row in selected)
    return {
        "label": label,
        "group": group,
        "preset": preset,
        "target_mode": target_mode,
        "train_rows": train_rows,
        "positive_train_rows": positive_train_rows,
        "unsafe_train_rows": unsafe_train_rows,
        "slots": len(decisions),
        "selected_rows": len(selected),
        "selection_rate": _rate(len(selected), len(decisions)),
        "positive_slots": sum(int(row.get("positive_slot", 0) or 0) for row in decisions),
        "unsafe_slots": sum(int(row.get("unsafe_slot", 0) or 0) for row in decisions),
        "positive_hits": positive_hits,
        "unsafe_hits": unsafe_hits,
        "unknown_hits": unknown_hits,
        "mean_positive_prob": _mean([_float(row.get("learned_positive_prob")) for row in selected]),
        "mean_unsafe_prob": _mean([_float(row.get("learned_unsafe_prob")) for row in selected]),
        "mean_utility": _mean([_float(row.get("learned_utility")) for row in selected]),
        "top_selected_profiles": _top_selected_profiles(selected),
        "reading": _transfer_reading(selected) if group == "transfer_overall" or group.startswith("run:") else _source_reading(
            selected, positive_hits, unsafe_hits, unknown_hits
        ),
    }


def _replacement_row(decision: dict[str, Any]) -> dict[str, Any]:
    baseline_action_type = str(decision.get("baseline_action_type", ""))
    candidate_action_type = str(decision.get("candidate_action_type", ""))
    baseline_target = str(decision.get("baseline_target", ""))
    candidate_target = str(decision.get("candidate_target", ""))
    baseline_intent = str(decision.get("baseline_intent", _intent_for_action_type(baseline_action_type)))
    candidate_intent = str(decision.get("candidate_intent", _intent_for_action_type(candidate_action_type)))
    return {
        "label": decision.get("label", ""),
        "episode": decision.get("episode", ""),
        "step": decision.get("step", ""),
        "agent": decision.get("agent", ""),
        "baseline_intent": baseline_intent,
        "candidate_intent": candidate_intent,
        "same_intent": int(baseline_intent == candidate_intent),
        "baseline_action_type": baseline_action_type,
        "candidate_action_type": candidate_action_type,
        "baseline_action_label": _action_label(baseline_action_type, baseline_target),
        "candidate_action_label": _action_label(candidate_action_type, candidate_target),
        "baseline_target": baseline_target,
        "candidate_target": candidate_target,
        "candidate_target_in_baseline_adjusted_topk": int(bool(decision.get("candidate_rank", ""))),
        "candidate_target_baseline_adjusted_rank": decision.get("candidate_rank", ""),
        "baseline_selected_adjusted_score": "",
        "candidate_target_baseline_adjusted_score": "",
        "candidate_minus_baseline_adjusted_score": decision.get("candidate_minus_baseline_score", ""),
        "episode_return_delta": "",
        "replacement_cost_label": "target_learned_ranker_unverified",
        "replacement_attribution_confidence": f"target_learned_ranker_{decision.get('preset', '')}",
        "target_mode": decision.get("target_mode", ""),
        "ranker_policy": "offline_logistic_target_ranker",
        "ranker_signature": decision.get("preset", ""),
        "ranker_split_field": decision.get("split_field", ""),
        "ranker_split_value": decision.get("split_value", ""),
        "selection_reason": decision.get("selection_reason", ""),
        "source_slot_id": decision.get("slot_id", ""),
        "run_label": decision.get("run_label", ""),
        "learned_positive_prob": decision.get("learned_positive_prob", ""),
        "learned_unsafe_prob": decision.get("learned_unsafe_prob", ""),
        "learned_utility": decision.get("learned_utility", ""),
    }


def _binary_label(row: dict[str, Any], target_mode: str, label: str) -> int:
    state = _target_state(row, target_mode)
    if label == "positive":
        return int(state == "positive")
    if label == "unsafe":
        return int(state == "unsafe")
    raise ValueError(f"Unknown binary label: {label}")


def _dot(weights: dict[str, float], features: dict[str, float]) -> float:
    return sum(weights.get(key, 0.0) * value for key, value in features.items())


def _candidate_sort_key(row: dict[str, Any]) -> tuple[float, float, str]:
    return (
        _float(row.get("candidate_rank"), 1_000_000.0),
        -_float(row.get("candidate_score"), -1_000_000.0),
        str(row.get("signature", "")),
    )


def _scored_sort_key(row: dict[str, Any]) -> tuple[float, float, float, float, str]:
    return (
        -_float(row.get("learned_utility")),
        -_float(row.get("learned_positive_prob")),
        _float(row.get("learned_unsafe_prob")),
        _float(row.get("candidate_rank"), 1_000_000.0),
        str(row.get("candidate_target", "")),
    )


def _slot_sort_key(slot_id: str) -> tuple[int, str]:
    try:
        return (int(slot_id), slot_id)
    except ValueError:
        return (1_000_000, slot_id)


def _transfer_slot_sort_key(slot_id: str, rows: list[dict[str, Any]]) -> tuple[str, float, float, str, str]:
    first = rows[0] if rows else {}
    return (
        str(first.get("run_label", "")),
        _float(first.get("episode"), 1_000_000.0),
        _float(first.get("step"), 1_000_000.0),
        str(first.get("agent", "")),
        slot_id,
    )


def _top_selected_profiles(rows: list[dict[str, Any]], limit: int = 5) -> str:
    counts: dict[str, int] = defaultdict(int)
    for row in rows:
        key = "|".join(
            [
                str(row.get("candidate_action_type", "")),
                str(row.get("target_role_transition", "")),
                str(row.get("candidate_rank_bucket", "")),
                str(row.get("score_delta_bucket", "")),
            ]
        )
        counts[key] += 1
    return ";".join(f"{key}:{count}" for key, count in sorted(counts.items(), key=lambda item: (-item[1], item[0]))[:limit])


def _source_reading(selected: list[dict[str, Any]], positive_hits: int, unsafe_hits: int, unknown_hits: int) -> str:
    if unsafe_hits > 0:
        return "no_go_selects_known_harmful"
    if not selected:
        return "hold_no_selection"
    if positive_hits > 0 and unknown_hits == 0:
        return "source_signal_clean"
    if positive_hits > 0:
        return "hold_selects_unverified_source_rows"
    return "hold_no_positive_recovery"


def _transfer_reading(selected: list[dict[str, Any]]) -> str:
    if not selected:
        return "no_transfer_selections"
    return "unlabeled_transfer_projection"


def _intent_for_action_type(action_type: str) -> str:
    mapping = {
        "Analyse": "Investigate",
        "Remove": "Recover",
        "Restore": "Recover",
        "DeployDecoy": "Deceive",
        "BlockTrafficZone": "ControlTraffic",
        "AllowTrafficZone": "ControlTraffic",
        "Sleep": "Stabilize",
        "Monitor": "Stabilize",
    }
    return mapping.get(action_type, "")


def _action_label(action_type: str, target: str) -> str:
    return action_type if not target else f"{action_type} {target}"


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames: list[str] = []
    seen: set[str] = set()
    for row in rows:
        for key in row:
            if key not in seen:
                seen.add(key)
                fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_report(
    path: Path,
    config: dict[str, Any],
    source_summary: list[dict[str, Any]],
    transfer_summary: list[dict[str, Any]],
) -> None:
    lines = [
        "# Target Learned Ranker Audit",
        "",
        "This offline diagnostic trains simple logistic positive/unsafe rankers on source target-ranker rows, validates them with leave-one-split source decisions, and projects them onto transfer candidate rows. It does not change actor training, evaluation policy code, or the mediator.",
        "",
        "## Config",
        "",
        "```json",
        json.dumps(config, indent=2, sort_keys=True),
        "```",
        "",
        "## Source CV Summary",
        "",
        "| group | preset | slots | selected | positive | unsafe | unknown | reading |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in source_summary:
        lines.append(
            f"| {row.get('group', '')} | {row.get('preset', '')} | {row.get('slots', '')} | {row.get('selected_rows', '')} | {row.get('positive_hits', '')} | {row.get('unsafe_hits', '')} | {row.get('unknown_hits', '')} | {row.get('reading', '')} |"
        )
    lines.extend(
        [
            "",
            "## Transfer Summary",
            "",
            "| group | preset | slots | selected | reading |",
            "| --- | --- | ---: | ---: | --- |",
        ]
    )
    for row in transfer_summary:
        lines.append(
            f"| {row.get('group', '')} | {row.get('preset', '')} | {row.get('slots', '')} | {row.get('selected_rows', '')} | {row.get('reading', '')} |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _parse_presets(value: str) -> list[str]:
    if value == "all":
        return list(FEATURE_PRESETS)
    presets = [item.strip() for item in value.split(",") if item.strip()]
    unknown = [item for item in presets if item not in FEATURE_PRESETS]
    if unknown:
        raise ValueError(f"Unknown preset(s): {', '.join(unknown)}")
    return presets


def _sigmoid(value: float) -> float:
    if value >= 0:
        z = math.exp(-value)
        return 1.0 / (1.0 + z)
    z = math.exp(value)
    return z / (1.0 + z)


def _clip(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def _rate(count: int, total: int) -> float:
    if total <= 0:
        return 0.0
    return count / total


def _mean(values: list[float]) -> float | str:
    if not values:
        return ""
    return sum(values) / len(values)


def _float(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ranker-rows", required=True, type=Path)
    parser.add_argument("--candidate-rows", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="target_learned_ranker")
    parser.add_argument("--target-mode", default="single_helpful_only", choices=sorted(TARGET_MODES))
    parser.add_argument("--preset", default="policy", help="Feature preset, comma-separated list, or all.")
    parser.add_argument("--split-field", default="episode")
    parser.add_argument("--epochs", type=int, default=120)
    parser.add_argument("--learning-rate", type=float, default=0.05)
    parser.add_argument("--l2", type=float, default=0.001)
    parser.add_argument("--class-weight-cap", type=float, default=20.0)
    parser.add_argument("--min-positive-prob", type=float, default=0.20)
    parser.add_argument("--max-unsafe-prob", type=float, default=0.20)
    parser.add_argument("--min-utility", type=float, default=0.05)
    parser.add_argument("--unsafe-penalty", type=float, default=1.0)
    parser.add_argument("--run-label-filter", default=None)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise SystemExit(f"Output directory exists and is not empty: {args.out_dir}")

    source_rows = load_csv(args.ranker_rows)
    candidate_rows = load_csv(args.candidate_rows)
    source_cv_decisions: list[dict[str, Any]] = []
    source_cv_summary: list[dict[str, Any]] = []
    transfer_decisions: list[dict[str, Any]] = []
    transfer_summary: list[dict[str, Any]] = []
    replacement_rows: list[dict[str, Any]] = []
    presets = _parse_presets(args.preset)
    for preset in presets:
        cv_decisions, cv_summary = build_source_cv_decisions(
            source_rows,
            label=args.label,
            preset=preset,
            target_mode=args.target_mode,
            split_field=args.split_field,
            epochs=args.epochs,
            learning_rate=args.learning_rate,
            l2=args.l2,
            class_weight_cap=args.class_weight_cap,
            min_positive_prob=args.min_positive_prob,
            max_unsafe_prob=args.max_unsafe_prob,
            min_utility=args.min_utility,
            unsafe_penalty=args.unsafe_penalty,
        )
        decisions, summary, replacements = build_transfer_decisions(
            source_rows,
            candidate_rows,
            label=args.label,
            preset=preset,
            target_mode=args.target_mode,
            epochs=args.epochs,
            learning_rate=args.learning_rate,
            l2=args.l2,
            class_weight_cap=args.class_weight_cap,
            min_positive_prob=args.min_positive_prob,
            max_unsafe_prob=args.max_unsafe_prob,
            min_utility=args.min_utility,
            unsafe_penalty=args.unsafe_penalty,
            run_label_filter=args.run_label_filter,
        )
        source_cv_decisions.extend(cv_decisions)
        source_cv_summary.extend(cv_summary)
        transfer_decisions.extend(decisions)
        transfer_summary.extend(summary)
        replacement_rows.extend(replacements)

    config = {
        "ranker_rows": str(args.ranker_rows),
        "candidate_rows": str(args.candidate_rows),
        "label": args.label,
        "target_mode": args.target_mode,
        "presets": presets,
        "split_field": args.split_field,
        "epochs": args.epochs,
        "learning_rate": args.learning_rate,
        "l2": args.l2,
        "class_weight_cap": args.class_weight_cap,
        "min_positive_prob": args.min_positive_prob,
        "max_unsafe_prob": args.max_unsafe_prob,
        "min_utility": args.min_utility,
        "unsafe_penalty": args.unsafe_penalty,
        "run_label_filter": args.run_label_filter,
    }
    write_outputs(
        args.out_dir,
        config=config,
        source_cv_decisions=source_cv_decisions,
        source_cv_summary=source_cv_summary,
        transfer_decisions=transfer_decisions,
        transfer_summary=transfer_summary,
        replacement_rows=replacement_rows,
    )
    print(
        json.dumps(
            {
                "source_cv_decisions": len(source_cv_decisions),
                "transfer_decisions": len(transfer_decisions),
                "replacement_rows": len(replacement_rows),
                "out_dir": str(args.out_dir),
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
