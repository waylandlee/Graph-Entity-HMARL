from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.analyze_target_ranker_training_targets import (
    TARGET_MODES,
    _first_value,
    _group_by_slot,
    _logged_alternatives,
    _target_state,
)


PROFILES: dict[str, tuple[str, ...]] = {
    "score": (
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
    "action_score": (
        "candidate_action_type",
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
    "role_score": (
        "candidate_action_type",
        "target_role_transition",
        "same_target_subnet",
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
    "policy_score": (
        "agent",
        "baseline_action_type",
        "candidate_action_type",
        "target_role_transition",
        "same_target_subnet",
        "candidate_rank_bucket",
        "score_delta_bucket",
        "candidate_vs_baseline_agent_action_history",
    ),
}


@dataclass(frozen=True)
class Scorecard:
    profile: str
    fields: tuple[str, ...]
    source_rows: int
    positive_rows: int
    unsafe_rows: int
    base_positive_logit: float
    base_unsafe_logit: float
    positive_weights: dict[tuple[str, str], float]
    unsafe_weights: dict[tuple[str, str], float]
    support_counts: dict[tuple[str, str], dict[str, int]]


def load_csv(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def build_scorecard(
    source_rows: list[dict[str, Any]],
    *,
    profile: str,
    target_mode: str,
    alpha: float = 0.5,
) -> Scorecard:
    if profile not in PROFILES:
        raise ValueError(f"Unknown profile: {profile}")
    if target_mode not in TARGET_MODES:
        raise ValueError(f"Unknown target mode: {target_mode}")

    fields = PROFILES[profile]
    rows = [row for row in source_rows if _candidate_scope(row) == "logged_alternative"]
    positive_rows = sum(1 for row in rows if _target_state(row, target_mode) == "positive")
    unsafe_rows = sum(1 for row in rows if _target_state(row, target_mode) == "unsafe")
    total = len(rows)
    base_positive_rate = _smooth_rate(positive_rows, total, alpha)
    base_unsafe_rate = _smooth_rate(unsafe_rows, total, alpha)
    base_positive_logit = _logit(base_positive_rate)
    base_unsafe_logit = _logit(base_unsafe_rate)

    support_counts: dict[tuple[str, str], dict[str, int]] = {}
    for field in fields:
        for row in rows:
            key = (field, str(row.get(field, "")))
            entry = support_counts.setdefault(key, {"rows": 0, "positive": 0, "unsafe": 0})
            entry["rows"] += 1
            state = _target_state(row, target_mode)
            if state == "positive":
                entry["positive"] += 1
            elif state == "unsafe":
                entry["unsafe"] += 1

    positive_weights: dict[tuple[str, str], float] = {}
    unsafe_weights: dict[tuple[str, str], float] = {}
    for key, counts in support_counts.items():
        positive_weights[key] = _logit(_smooth_rate(counts["positive"], counts["rows"], alpha)) - base_positive_logit
        unsafe_weights[key] = _logit(_smooth_rate(counts["unsafe"], counts["rows"], alpha)) - base_unsafe_logit

    return Scorecard(
        profile=profile,
        fields=fields,
        source_rows=total,
        positive_rows=positive_rows,
        unsafe_rows=unsafe_rows,
        base_positive_logit=base_positive_logit,
        base_unsafe_logit=base_unsafe_logit,
        positive_weights=positive_weights,
        unsafe_weights=unsafe_weights,
        support_counts=support_counts,
    )


def score_candidate(row: dict[str, Any], scorecard: Scorecard) -> dict[str, Any]:
    positive_logit = scorecard.base_positive_logit
    unsafe_logit = scorecard.base_unsafe_logit
    evidence_rows = 0
    evidence_positive = 0
    evidence_unsafe = 0
    evidence_keys: list[str] = []
    missing_keys = 0
    for field in scorecard.fields:
        value = str(row.get(field, ""))
        key = (field, value)
        evidence_keys.append(f"{field}={value}")
        counts = scorecard.support_counts.get(key)
        if counts is None:
            missing_keys += 1
            continue
        positive_logit += scorecard.positive_weights.get(key, 0.0)
        unsafe_logit += scorecard.unsafe_weights.get(key, 0.0)
        evidence_rows += counts["rows"]
        evidence_positive += counts["positive"]
        evidence_unsafe += counts["unsafe"]
    positive_prob = _sigmoid(positive_logit)
    unsafe_prob = _sigmoid(unsafe_logit)
    return {
        "calibrated_positive_prob": positive_prob,
        "calibrated_unsafe_prob": unsafe_prob,
        "calibrated_utility": positive_prob - unsafe_prob,
        "calibration_evidence_rows": evidence_rows,
        "calibration_evidence_positive_rows": evidence_positive,
        "calibration_evidence_unsafe_rows": evidence_unsafe,
        "calibration_missing_feature_keys": missing_keys,
        "calibration_feature_keys": ";".join(evidence_keys),
    }


def build_source_cv_decisions(
    source_rows: list[dict[str, Any]],
    *,
    label: str,
    profile: str,
    target_mode: str,
    split_field: str,
    min_positive_prob: float,
    max_unsafe_prob: float,
    min_utility: float,
    alpha: float = 0.5,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    slots = _group_by_slot(source_rows)
    split_values = sorted({_first_value(slot_rows, split_field) for slot_rows in slots.values()})
    decisions: list[dict[str, Any]] = []
    split_summary: list[dict[str, Any]] = []
    for split_value in split_values:
        train_rows = [
            row for slot_rows in slots.values() if _first_value(slot_rows, split_field) != split_value for row in slot_rows
        ]
        test_slots = {
            slot_id: slot_rows
            for slot_id, slot_rows in slots.items()
            if _first_value(slot_rows, split_field) == split_value
        }
        scorecard = build_scorecard(train_rows, profile=profile, target_mode=target_mode, alpha=alpha)
        split_decisions = [
            _source_decision_row(
                label,
                slot_id,
                slot_rows,
                scorecard,
                target_mode=target_mode,
                split_field=split_field,
                split_value=split_value,
                min_positive_prob=min_positive_prob,
                max_unsafe_prob=max_unsafe_prob,
                min_utility=min_utility,
            )
            for slot_id, slot_rows in sorted(test_slots.items(), key=lambda item: _slot_sort_key(item[0]))
        ]
        decisions.extend(split_decisions)
        split_summary.append(
            _summary_row(
                label,
                split_decisions,
                profile=profile,
                target_mode=target_mode,
                group=f"{split_field}:{split_value}",
                source_rows=scorecard.source_rows,
            )
        )
    return decisions, split_summary


def build_transfer_decisions(
    source_rows: list[dict[str, Any]],
    candidate_rows: list[dict[str, Any]],
    *,
    label: str,
    profile: str,
    target_mode: str,
    min_positive_prob: float,
    max_unsafe_prob: float,
    min_utility: float,
    alpha: float = 0.5,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    scorecard = build_scorecard(source_rows, profile=profile, target_mode=target_mode, alpha=alpha)
    slots: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in dedupe_candidate_rows(candidate_rows):
        slots[str(row.get("slot_key", ""))].append(row)
    decisions = [
        _transfer_decision_row(
            label,
            slot_key,
            slot_rows,
            scorecard,
            target_mode=target_mode,
            min_positive_prob=min_positive_prob,
            max_unsafe_prob=max_unsafe_prob,
            min_utility=min_utility,
        )
        for slot_key, slot_rows in sorted(slots.items(), key=lambda item: _transfer_slot_sort_key(item[0], item[1]))
    ]
    summary = [
        _summary_row(
            label,
            decisions,
            profile=profile,
            target_mode=target_mode,
            group="transfer_overall",
            source_rows=scorecard.source_rows,
        )
    ]
    for run_label in sorted({str(row.get("run_label", "")) for row in decisions}):
        run_decisions = [row for row in decisions if str(row.get("run_label", "")) == run_label]
        summary.append(
            _summary_row(
                label,
                run_decisions,
                profile=profile,
                target_mode=target_mode,
                group=f"run:{run_label}",
                source_rows=scorecard.source_rows,
            )
        )
    replacement_rows = [_replacement_row(row) for row in decisions if int(row.get("selected", 0)) == 1]
    return decisions, summary, replacement_rows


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
    _write_csv(out_dir / "target_score_calibration_source_cv_decisions.csv", source_cv_decisions)
    _write_csv(out_dir / "target_score_calibration_source_cv_summary.csv", source_cv_summary)
    _write_csv(out_dir / "target_score_calibration_transfer_decisions.csv", transfer_decisions)
    _write_csv(out_dir / "target_score_calibration_transfer_summary.csv", transfer_summary)
    _write_csv(out_dir / "target_score_calibration_replacement_rows.csv", replacement_rows)
    _write_report(
        out_dir / "target_score_calibration_audit.md",
        config,
        source_cv_summary,
        transfer_summary,
    )


def _source_decision_row(
    label: str,
    slot_id: str,
    slot_rows: list[dict[str, Any]],
    scorecard: Scorecard,
    *,
    target_mode: str,
    split_field: str,
    split_value: str,
    min_positive_prob: float,
    max_unsafe_prob: float,
    min_utility: float,
) -> dict[str, Any]:
    candidates = _logged_alternatives(slot_rows)
    scored = [_scored_candidate(row, scorecard) for row in candidates]
    choice, reason = _choose_scored_candidate(
        scored,
        min_positive_prob=min_positive_prob,
        max_unsafe_prob=max_unsafe_prob,
        min_utility=min_utility,
    )
    row = _base_decision(label, slot_id, slot_rows, choice, reason)
    row.update(
        {
            "profile": scorecard.profile,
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
    scorecard: Scorecard,
    *,
    target_mode: str,
    min_positive_prob: float,
    max_unsafe_prob: float,
    min_utility: float,
) -> dict[str, Any]:
    scored = [_scored_candidate(row, scorecard) for row in slot_rows]
    choice, reason = _choose_scored_candidate(
        scored,
        min_positive_prob=min_positive_prob,
        max_unsafe_prob=max_unsafe_prob,
        min_utility=min_utility,
    )
    row = _base_decision(label, slot_key, slot_rows, choice, reason)
    row.update(
        {
            "profile": scorecard.profile,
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


def _scored_candidate(row: dict[str, Any], scorecard: Scorecard) -> dict[str, Any]:
    scored = dict(row)
    scored.update(score_candidate(row, scorecard))
    return scored


def _choose_scored_candidate(
    rows: list[dict[str, Any]],
    *,
    min_positive_prob: float,
    max_unsafe_prob: float,
    min_utility: float,
) -> tuple[dict[str, Any] | None, str]:
    eligible = [
        row
        for row in sorted(rows, key=_scored_sort_key)
        if _float(row.get("calibrated_positive_prob")) >= min_positive_prob
        and _float(row.get("calibrated_unsafe_prob")) <= max_unsafe_prob
        and _float(row.get("calibrated_utility")) >= min_utility
    ]
    if not rows:
        return None, "no_candidates"
    if not eligible:
        best = sorted(rows, key=_scored_sort_key)[0]
        if _float(best.get("calibrated_positive_prob")) < min_positive_prob:
            return None, "below_positive_threshold"
        if _float(best.get("calibrated_unsafe_prob")) > max_unsafe_prob:
            return None, "above_unsafe_threshold"
        return None, "below_utility_threshold"
    return eligible[0], "calibrated_score_match"


def _base_decision(
    label: str,
    slot_id: str,
    slot_rows: list[dict[str, Any]],
    choice: dict[str, Any] | None,
    reason: str,
) -> dict[str, Any]:
    first = slot_rows[0] if slot_rows else {}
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
        "baseline_action_type": first.get("baseline_action_type", ""),
        "baseline_target": first.get("baseline_target", ""),
        "baseline_intent": first.get("baseline_intent", _intent_for_action_type(str(first.get("baseline_action_type", "")))),
        "candidate_intent": "" if choice is None else choice.get("candidate_intent", _intent_for_action_type(str(choice.get("candidate_action_type", "")))),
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
        "calibrated_positive_prob": "",
        "calibrated_unsafe_prob": "",
        "calibrated_utility": "",
        "calibration_evidence_rows": "",
        "calibration_evidence_positive_rows": "",
        "calibration_evidence_unsafe_rows": "",
        "calibration_missing_feature_keys": "",
        "calibration_feature_keys": "",
    }


def _summary_row(
    label: str,
    decisions: list[dict[str, Any]],
    *,
    profile: str,
    target_mode: str,
    group: str,
    source_rows: int,
) -> dict[str, Any]:
    selected = [row for row in decisions if int(row.get("selected", 0)) == 1]
    positive_hits = sum(int(row.get("selected_positive", 0) or 0) for row in selected)
    unsafe_hits = sum(int(row.get("selected_unsafe", 0) or 0) for row in selected)
    unknown_hits = sum(int(row.get("selected_unknown", 0) or 0) for row in selected)
    return {
        "label": label,
        "group": group,
        "profile": profile,
        "target_mode": target_mode,
        "source_rows": source_rows,
        "slots": len(decisions),
        "selected_rows": len(selected),
        "selection_rate": _rate(len(selected), len(decisions)),
        "positive_slots": sum(int(row.get("positive_slot", 0) or 0) for row in decisions),
        "unsafe_slots": sum(int(row.get("unsafe_slot", 0) or 0) for row in decisions),
        "positive_hits": positive_hits,
        "unsafe_hits": unsafe_hits,
        "unknown_hits": unknown_hits,
        "mean_positive_prob": _mean([_float(row.get("calibrated_positive_prob")) for row in selected]),
        "mean_unsafe_prob": _mean([_float(row.get("calibrated_unsafe_prob")) for row in selected]),
        "mean_utility": _mean([_float(row.get("calibrated_utility")) for row in selected]),
        "top_selected_profiles": _top_selected_profiles(selected),
        "reading": _transfer_reading(selected) if group == "transfer_overall" or group.startswith("run:") else _reading(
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
        "replacement_cost_label": "target_score_calibration_unverified",
        "replacement_attribution_confidence": f"target_score_calibration_{decision.get('profile', '')}",
        "target_mode": decision.get("target_mode", ""),
        "ranker_policy": "score_calibration_scorecard",
        "ranker_signature": decision.get("profile", ""),
        "ranker_split_field": decision.get("split_field", ""),
        "ranker_split_value": decision.get("split_value", ""),
        "selection_reason": decision.get("selection_reason", ""),
        "selected_target_state": decision.get("selected_target_state", ""),
        "candidate_source": "target_score_calibration",
        "calibrated_positive_prob": decision.get("calibrated_positive_prob", ""),
        "calibrated_unsafe_prob": decision.get("calibrated_unsafe_prob", ""),
        "calibrated_utility": decision.get("calibrated_utility", ""),
        "calibration_evidence_rows": decision.get("calibration_evidence_rows", ""),
        "calibration_evidence_positive_rows": decision.get("calibration_evidence_positive_rows", ""),
        "calibration_evidence_unsafe_rows": decision.get("calibration_evidence_unsafe_rows", ""),
        "profile": decision.get("profile", ""),
        "run_label": decision.get("run_label", ""),
        "slot_key": decision.get("slot_key", decision.get("slot_id", "")),
    }


def _candidate_scope(row: dict[str, Any]) -> str:
    scope = str(row.get("ranker_candidate_scope", ""))
    if scope:
        return scope
    if _bool(row.get("candidate_is_baseline_selected")):
        return "baseline_selected"
    if str(row.get("candidate_source", "")) == "logged_topk":
        return "logged_alternative"
    return str(row.get("candidate_source", ""))


def _intent_for_action_type(action_type: str) -> str:
    return {
        "Monitor": "Monitor",
        "Analyse": "Investigate",
        "Analyze": "Investigate",
        "Remove": "Recover",
        "Restore": "Recover",
        "DeployDecoy": "Deceive",
        "BlockTrafficZone": "ControlTraffic",
        "AllowTrafficZone": "ControlTraffic",
        "Sleep": "Monitor",
    }.get(action_type, "")


def _action_label(action_type: str, target: str) -> str:
    return action_type if not target else f"{action_type} {target}"


def _top_selected_profiles(rows: list[dict[str, Any]], limit: int = 5) -> str:
    counts = Counter(
        "|".join(
            [
                str(row.get("agent", "")),
                str(row.get("baseline_action_type", "")),
                str(row.get("baseline_target", "")),
                str(row.get("candidate_action_type", "")),
                str(row.get("candidate_target", "")),
                str(row.get("candidate_rank_bucket", "")),
                str(row.get("score_delta_bucket", "")),
            ]
        )
        for row in rows
    )
    return ";".join(f"{profile}:{count}" for profile, count in counts.most_common(limit))


def _reading(selected: list[dict[str, Any]], positive_hits: int, unsafe_hits: int, unknown_hits: int) -> str:
    if not selected:
        return "no_calibrated_selections"
    if unsafe_hits:
        return "no_go_selects_known_harmful"
    if unknown_hits:
        return "hold_selects_unverified_source_rows"
    if positive_hits:
        return "calibration_replay_candidate"
    return "hold_no_positive_recovery"


def _transfer_reading(selected: list[dict[str, Any]]) -> str:
    if not selected:
        return "no_transfer_selections"
    if any(str(row.get("profile", "")) == "score" for row in selected) and len(
        {str(row.get("profile", "")) for row in selected}
    ) == 1:
        return "coarse_score_transfer_projection"
    return "unlabeled_transfer_projection"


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
    source_cv_summary: list[dict[str, Any]],
    transfer_summary: list[dict[str, Any]],
) -> None:
    lines = [
        "# Target Score Calibration Audit",
        "",
        "This offline diagnostic fits a smoothed feature scorecard on source target-ranker rows, validates it with leave-one-split source decisions, and projects it onto transfer candidate rows. It does not change actor training or evaluation policy code.",
        "",
        "## Config",
        "",
        f"- ranker rows: `{config['ranker_rows']}`",
        f"- candidate rows: `{config['candidate_rows']}`",
        f"- profile: `{config['profile']}`",
        f"- target mode: `{config['target_mode']}`",
        f"- min positive prob: `{config['min_positive_prob']}`",
        f"- max unsafe prob: `{config['max_unsafe_prob']}`",
        f"- min utility: `{config['min_utility']}`",
        "",
        "## Source CV",
        "",
        "| group | selected | positive | unsafe | unknown | reading |",
        "|---|---:|---:|---:|---:|---|",
    ]
    for row in source_cv_summary:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row.get("group", "")),
                    str(row.get("selected_rows", 0)),
                    str(row.get("positive_hits", 0)),
                    str(row.get("unsafe_hits", 0)),
                    str(row.get("unknown_hits", 0)),
                    str(row.get("reading", "")),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Transfer",
            "",
            "| group | selected | mean positive prob | mean unsafe prob | mean utility | reading |",
            "|---|---:|---:|---:|---:|---|",
        ]
    )
    for row in transfer_summary:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row.get("group", "")),
                    str(row.get("selected_rows", 0)),
                    f"{_float(row.get('mean_positive_prob')):.3f}",
                    f"{_float(row.get('mean_unsafe_prob')):.3f}",
                    f"{_float(row.get('mean_utility')):.3f}",
                    str(row.get("reading", "")),
                ]
            )
            + " |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _parse_profiles(value: str) -> list[str]:
    if value == "all":
        return list(PROFILES)
    profiles = [item.strip() for item in value.split(",") if item.strip()]
    unknown = [profile for profile in profiles if profile not in PROFILES]
    if unknown:
        raise ValueError(f"Unknown profiles: {', '.join(unknown)}")
    return profiles


def _candidate_sort_key(row: dict[str, Any]) -> tuple[float, float, str]:
    return (
        _float(row.get("candidate_rank", ""), 1_000_000.0),
        _float(row.get("candidate_index", ""), 1_000_000.0),
        str(row.get("candidate_target", "")),
    )


def _scored_sort_key(row: dict[str, Any]) -> tuple[float, float, float, float, str]:
    return (
        -_float(row.get("calibrated_utility")),
        -_float(row.get("calibrated_positive_prob")),
        _float(row.get("calibrated_unsafe_prob")),
        _float(row.get("candidate_rank", ""), 1_000_000.0),
        str(row.get("candidate_target", "")),
    )


def _slot_sort_key(slot_id: str) -> tuple[int, str]:
    return (int(_float(slot_id, 1_000_000.0)), slot_id)


def _transfer_slot_sort_key(slot_id: str, rows: list[dict[str, Any]]) -> tuple[str, float, float, str, str]:
    row = rows[0] if rows else {}
    return (
        str(row.get("run_label", "")),
        _float(row.get("episode", ""), 1_000_000.0),
        _float(row.get("step", ""), 1_000_000.0),
        str(row.get("agent", "")),
        slot_id,
    )


def _smooth_rate(count: int, total: int, alpha: float) -> float:
    return (count + alpha) / (total + (2.0 * alpha)) if total >= 0 else 0.5


def _logit(value: float) -> float:
    bounded = min(max(value, 1e-6), 1.0 - 1e-6)
    return math.log(bounded / (1.0 - bounded))


def _sigmoid(value: float) -> float:
    if value >= 0:
        z = math.exp(-value)
        return 1.0 / (1.0 + z)
    z = math.exp(value)
    return z / (1.0 + z)


def _rate(count: int, total: int) -> float:
    return 0.0 if total <= 0 else count / total


def _mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def _float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if isinstance(value, str):
        return value.strip().lower() in {"1", "true", "yes"}
    return bool(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Fit offline target score calibration scorecards and project them onto transfer candidates."
    )
    parser.add_argument("--ranker-rows", required=True, type=Path)
    parser.add_argument("--candidate-rows", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="target_score_calibration")
    parser.add_argument("--target-mode", choices=sorted(TARGET_MODES), default="single_helpful_only")
    parser.add_argument("--profile", default="policy_score")
    parser.add_argument("--split-field", default="episode")
    parser.add_argument("--min-positive-prob", type=float, default=0.05)
    parser.add_argument("--max-unsafe-prob", type=float, default=0.20)
    parser.add_argument("--min-utility", type=float, default=0.0)
    parser.add_argument("--alpha", type=float, default=0.5)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    source_rows = load_csv(args.ranker_rows)
    candidate_rows = load_csv(args.candidate_rows)
    profiles = _parse_profiles(args.profile)

    all_source_decisions: list[dict[str, Any]] = []
    all_source_summary: list[dict[str, Any]] = []
    all_transfer_decisions: list[dict[str, Any]] = []
    all_transfer_summary: list[dict[str, Any]] = []
    all_replacements: list[dict[str, Any]] = []
    for profile in profiles:
        profile_label = f"{args.label}_{profile}" if len(profiles) > 1 else args.label
        source_decisions, source_summary = build_source_cv_decisions(
            source_rows,
            label=profile_label,
            profile=profile,
            target_mode=args.target_mode,
            split_field=args.split_field,
            min_positive_prob=args.min_positive_prob,
            max_unsafe_prob=args.max_unsafe_prob,
            min_utility=args.min_utility,
            alpha=args.alpha,
        )
        transfer_decisions, transfer_summary, replacement_rows = build_transfer_decisions(
            source_rows,
            candidate_rows,
            label=profile_label,
            profile=profile,
            target_mode=args.target_mode,
            min_positive_prob=args.min_positive_prob,
            max_unsafe_prob=args.max_unsafe_prob,
            min_utility=args.min_utility,
            alpha=args.alpha,
        )
        all_source_decisions.extend(source_decisions)
        all_source_summary.extend(source_summary)
        all_transfer_decisions.extend(transfer_decisions)
        all_transfer_summary.extend(transfer_summary)
        all_replacements.extend(replacement_rows)

    config = {
        "ranker_rows": str(args.ranker_rows),
        "candidate_rows": str(args.candidate_rows),
        "label": args.label,
        "target_mode": args.target_mode,
        "profile": args.profile,
        "split_field": args.split_field,
        "min_positive_prob": args.min_positive_prob,
        "max_unsafe_prob": args.max_unsafe_prob,
        "min_utility": args.min_utility,
        "alpha": args.alpha,
        "source_cv_decision_rows": len(all_source_decisions),
        "transfer_decision_rows": len(all_transfer_decisions),
        "replacement_rows": len(all_replacements),
        "command": " ".join(sys.argv),
    }
    write_outputs(
        args.out_dir,
        config=config,
        source_cv_decisions=all_source_decisions,
        source_cv_summary=all_source_summary,
        transfer_decisions=all_transfer_decisions,
        transfer_summary=all_transfer_summary,
        replacement_rows=all_replacements,
    )
    print(json.dumps({"replacement_rows": len(all_replacements), "profiles": profiles}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
