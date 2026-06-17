from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path
from statistics import mean
from types import SimpleNamespace
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.analyze_target_ranker_training_targets import (  # noqa: E402
    SIGNATURES,
    copy_target_history_state,
    _first_value,
    _group_by_slot,
    _learn_signatures,
    new_target_history_state,
    target_history_features,
    update_target_history_state,
)


def load_csv(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def build_selector(
    ranker_rows: list[dict[str, Any]],
    *,
    target_mode: str,
    signature_name: str,
    split_field: str,
) -> dict[str, Any]:
    fields = SIGNATURES[signature_name]
    slots = _group_by_slot(ranker_rows)
    split_values = sorted({_first_value(slot_rows, split_field) for slot_rows in slots.values()})
    all_signature_sets = _signature_sets(slots, target_mode, fields)
    split_signature_sets: dict[str, dict[str, set[str]]] = {}
    for split_value in split_values:
        train_slots = {
            slot_id: slot_rows
            for slot_id, slot_rows in slots.items()
            if _first_value(slot_rows, split_field) != split_value
        }
        split_signature_sets[split_value] = _signature_sets(train_slots, target_mode, fields)
    return {
        "target_mode": target_mode,
        "signature_name": signature_name,
        "fields": fields,
        "split_field": split_field,
        "rows": ranker_rows,
        "slots": slots,
        "split_values": set(split_values),
        "all_signature_sets": all_signature_sets,
        "split_signature_sets": split_signature_sets,
    }


def build_transfer_rows(
    selector: dict[str, Any],
    action_rows: list[dict[str, Any]],
    *,
    run_label: str,
    allowed_action_types: set[str] | None,
) -> list[dict[str, Any]]:
    transfer_rows: list[dict[str, Any]] = []
    history_by_index = _history_snapshots_for_action_rows(action_rows)
    for index, row in enumerate(action_rows):
        transfer_rows.append(
            _transfer_decision(
                selector,
                row,
                run_label=run_label,
                allowed_action_types=allowed_action_types,
                history_state=history_by_index.get(index),
            )
        )
    return transfer_rows


def build_transfer_candidate_rows(
    selector: dict[str, Any],
    action_rows: list[dict[str, Any]],
    *,
    run_label: str,
    allowed_action_types: set[str] | None,
) -> list[dict[str, Any]]:
    candidate_rows: list[dict[str, Any]] = []
    history_by_index = _history_snapshots_for_action_rows(action_rows)
    for index, row in enumerate(action_rows):
        candidate_rows.extend(
            _transfer_candidate_rows(
                selector,
                row,
                run_label=run_label,
                allowed_action_types=allowed_action_types,
                history_state=history_by_index.get(index),
            )
        )
    return candidate_rows


def summarize_transfer_rows(rows: list[dict[str, Any]], *, label: str) -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []
    by_run: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in rows:
        key = (str(row.get("signature", "")), str(row.get("run_label", "")))
        by_run.setdefault(key, []).append(row)
    for (signature, run_label), run_rows in sorted(by_run.items()):
        reason_counts = Counter(str(row.get("reason", "")) for row in run_rows)
        eligible = sum(int(row.get("eligible", 0)) for row in run_rows)
        candidate_slots = sum(int(row.get("candidate_count", 0)) > 0 for row in run_rows)
        selected = sum(int(row.get("selected", 0)) for row in run_rows)
        unsafe_skips = sum(int(row.get("unsafe_skips", 0)) for row in run_rows)
        usable_matches = sum(int(row.get("usable_signature_matches", 0)) for row in run_rows)
        unsafe_matches = sum(int(row.get("unsafe_signature_matches", 0)) for row in run_rows)
        summaries.append(
            {
                "label": label,
                "signature": signature,
                "run_label": run_label,
                "rows": len(run_rows),
                "eligible_rows": eligible,
                "eligible_rate": _rate(eligible, len(run_rows)),
                "candidate_slots": candidate_slots,
                "candidate_slot_rate": _rate(candidate_slots, eligible),
                "selected_rows": selected,
                "selected_rate": _rate(selected, len(run_rows)),
                "selected_eligible_rate": _rate(selected, eligible),
                "unsafe_skips": unsafe_skips,
                "usable_signature_matches": usable_matches,
                "unsafe_signature_matches": unsafe_matches,
                "action_type_filtered": reason_counts.get("action_type_filtered", 0),
                "baseline_has_no_target": reason_counts.get("baseline_has_no_target", 0),
                "no_matching_signature": reason_counts.get("no_matching_signature", 0),
                "signature_match": reason_counts.get("signature_match", 0),
                "top_filtered_action_types": _top_counts(
                    Counter(
                        str(row.get("baseline_action_type", ""))
                        for row in run_rows
                        if row.get("reason") == "action_type_filtered"
                    )
                ),
                "top_eligible_action_types": _top_counts(
                    Counter(str(row.get("baseline_action_type", "")) for row in run_rows if int(row.get("eligible", 0)))
                ),
                "top_no_match_targets": _top_counts(
                    Counter(
                        f"{row.get('agent')}:{row.get('baseline_action_type')}:{row.get('baseline_target')}"
                        for row in run_rows
                        if row.get("reason") == "no_matching_signature"
                    ),
                    limit=5,
                ),
                "reading": _reading(eligible, candidate_slots, selected, unsafe_skips),
            }
        )
    return summaries


def summarize_candidate_profile_rows(rows: list[dict[str, Any]], *, label: str) -> list[dict[str, Any]]:
    summaries: list[dict[str, Any]] = []
    by_run: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in rows:
        key = (str(row.get("signature", "")), str(row.get("run_label", "")))
        by_run.setdefault(key, []).append(row)
    for (signature, run_label), run_rows in sorted(by_run.items()):
        usable = sum(int(row.get("usable_positive_signature_match", 0)) for row in run_rows)
        unsafe = sum(int(row.get("unsafe_signature_match", 0)) for row in run_rows)
        positive = sum(int(row.get("positive_signature_match", 0)) for row in run_rows)
        no_source = sum(1 for row in run_rows if row.get("source_match_state") == "no_source_signature")
        slot_count = len({str(row.get("slot_key", "")) for row in run_rows})
        summaries.append(
            {
                "label": label,
                "signature": signature,
                "run_label": run_label,
                "candidate_rows": len(run_rows),
                "eligible_slots_with_candidates": slot_count,
                "usable_candidate_rows": usable,
                "unsafe_candidate_rows": unsafe,
                "positive_candidate_rows": positive,
                "no_source_candidate_rows": no_source,
                "usable_candidate_rate": _rate(usable, len(run_rows)),
                "unsafe_candidate_rate": _rate(unsafe, len(run_rows)),
                "top_no_source_profiles": _top_counts(
                    Counter(_candidate_profile(row) for row in run_rows if row.get("source_match_state") == "no_source_signature"),
                    limit=5,
                ),
                "top_usable_profiles": _top_counts(
                    Counter(_candidate_profile(row) for row in run_rows if int(row.get("usable_positive_signature_match", 0))),
                    limit=5,
                ),
                "top_unsafe_profiles": _top_counts(
                    Counter(_candidate_profile(row) for row in run_rows if int(row.get("unsafe_signature_match", 0))),
                    limit=5,
                ),
                "reading": _candidate_profile_reading(len(run_rows), usable, unsafe),
            }
        )
    return summaries


def summarize_signatures(selector: dict[str, Any], *, label: str) -> list[dict[str, Any]]:
    rows = []
    all_sets = selector["all_signature_sets"]
    rows.append(
        {
            "label": label,
            "signature": selector["signature_name"],
            "scope": "all_rows",
            "split_value": "all",
            "positive_signatures": len(all_sets["positive"]),
            "unsafe_signatures": len(all_sets["unsafe"]),
            "usable_positive_signatures": len(all_sets["usable_positive"]),
            "conflict_signatures": len(all_sets["positive"] & all_sets["unsafe"]),
        }
    )
    for split_value, sets in sorted(selector["split_signature_sets"].items()):
        rows.append(
            {
                "label": label,
                "signature": selector["signature_name"],
                "scope": "leave_one_split",
                "split_value": split_value,
                "positive_signatures": len(sets["positive"]),
                "unsafe_signatures": len(sets["unsafe"]),
                "usable_positive_signatures": len(sets["usable_positive"]),
                "conflict_signatures": len(sets["positive"] & sets["unsafe"]),
            }
        )
    return rows


def run_episode_summary(run_dirs: list[Path], *, label: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for run_dir in run_dirs:
        episodes = load_jsonl(run_dir / "episode.jsonl")
        returns = [_float(row.get("total_return")) for row in episodes]
        rows.append(
            {
                "label": label,
                "run_label": run_dir.name,
                "episodes": len(episodes),
                "mean_total_return": mean(returns) if returns else "",
                "returns": ";".join(_fmt(value) for value in returns),
                "mean_invalid_action_rate": _mean_field(episodes, "invalid_action_rate"),
                "mean_mediator_intervention_rate": _mean_field(episodes, "mediator_intervention_rate"),
                "mean_mission_critical_block_rate": _mean_field(episodes, "mission_critical_block_rate"),
                "mean_traffic_control_action_rate": _mean_field(episodes, "traffic_control_action_rate"),
            }
        )
    return rows


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    transfer_rows: list[dict[str, Any]],
    candidate_rows: list[dict[str, Any]],
    transfer_summary: list[dict[str, Any]],
    candidate_summary: list[dict[str, Any]],
    signature_summary: list[dict[str, Any]],
    episode_summary: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True), encoding="utf-8")
    _write_csv(out_dir / "target_ranker_transfer_rows.csv", transfer_rows)
    _write_csv(out_dir / "target_ranker_transfer_candidate_rows.csv", candidate_rows)
    _write_csv(out_dir / "target_ranker_transfer_summary.csv", transfer_summary)
    _write_csv(out_dir / "target_ranker_transfer_candidate_summary.csv", candidate_summary)
    _write_csv(out_dir / "target_ranker_transfer_signature_summary.csv", signature_summary)
    _write_csv(out_dir / "target_ranker_transfer_episode_summary.csv", episode_summary)
    _write_report(
        out_dir / "target_ranker_transfer_audit.md",
        config=config,
        transfer_summary=transfer_summary,
        candidate_summary=candidate_summary,
        signature_summary=signature_summary,
        episode_summary=episode_summary,
    )


def _signature_sets(
    slots: dict[str, list[dict[str, Any]]],
    target_mode: str,
    fields: tuple[str, ...],
) -> dict[str, set[str]]:
    positive = _learn_signatures(slots, target_mode, fields, desired_state="positive")
    unsafe = _learn_signatures(slots, target_mode, fields, desired_state="unsafe")
    return {
        "positive": positive,
        "unsafe": unsafe,
        "usable_positive": positive - unsafe,
    }


def _transfer_decision(
    selector: dict[str, Any],
    row: dict[str, Any],
    *,
    run_label: str,
    allowed_action_types: set[str] | None,
    history_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    episode = int(_float(row.get("episode"), -1))
    step = int(_float(row.get("step"), -1))
    agent = str(row.get("agent") or "")
    action = _action(row)
    action_type = str(action.get("action_type") or "")
    target = str(action.get("target_entity") or "")
    decision = {
        "signature": selector["signature_name"],
        "run_label": run_label,
        "episode": episode,
        "step": step,
        "agent": agent,
        "baseline_action_index": action.get("index", ""),
        "baseline_action_type": action_type,
        "baseline_target": target,
        "baseline_action_label": action.get("label", ""),
        "split_value": "",
        "split_policy": "",
        "positive_signatures": 0,
        "unsafe_signatures": 0,
        "usable_positive_signatures": 0,
        "candidate_count": 0,
        "usable_signature_matches": 0,
        "unsafe_signature_matches": 0,
        "unsafe_skips": 0,
        "selected": 0,
        "selected_candidate_index": "",
        "selected_candidate_action_type": "",
        "selected_candidate_target": "",
        "selected_candidate_rank": "",
        "selected_signature_key": "",
        "selected_candidate_rank_bucket": "",
        "selected_score_delta_bucket": "",
        "eligible": 0,
        "reason": "not_evaluated",
    }
    if allowed_action_types is not None and action_type not in allowed_action_types:
        decision["reason"] = "action_type_filtered"
        return decision
    if not target:
        decision["reason"] = "baseline_has_no_target"
        return decision

    split_value = _current_split_value(selector["split_field"], episode=episode, step=step, agent=agent)
    if split_value in selector["split_values"]:
        signature_sets = selector["split_signature_sets"][split_value]
        split_policy = "leave_one_split"
    else:
        signature_sets = selector["all_signature_sets"]
        split_policy = "all_rows"
    decision.update(
        {
            "eligible": 1,
            "split_value": split_value,
            "split_policy": split_policy,
            "positive_signatures": len(signature_sets["positive"]),
            "unsafe_signatures": len(signature_sets["unsafe"]),
            "usable_positive_signatures": len(signature_sets["usable_positive"]),
        }
    )

    adjusted_top = row.get("adjusted_top_actions")
    if not isinstance(adjusted_top, list):
        adjusted_top = []
    baseline_score = _score_for_action_index(adjusted_top, action.get("index"))
    candidate_count = 0
    unsafe_skips = 0
    usable_matches = 0
    unsafe_matches = 0
    for rank, candidate in enumerate(adjusted_top, start=1):
        candidate_type = str(candidate.get("action_type") or "")
        candidate_target = str(candidate.get("target_entity") or "")
        if allowed_action_types is not None and candidate_type not in allowed_action_types:
            continue
        if candidate_type != action_type or not candidate_target:
            continue
        if _same_action(candidate, action):
            continue
        candidate_count += 1
        candidate_row = _candidate_row(
            agent=agent,
            step=step,
            baseline_action=action,
            candidate=candidate,
            candidate_rank=rank,
            baseline_score=baseline_score,
            history_state=history_state,
        )
        signature_key = "|".join(str(candidate_row.get(field, "")) for field in selector["fields"])
        if signature_key in signature_sets["unsafe"]:
            unsafe_matches += 1
            unsafe_skips += 1
            continue
        if signature_key in signature_sets["usable_positive"]:
            usable_matches += 1
            decision.update(
                {
                    "candidate_count": candidate_count,
                    "usable_signature_matches": usable_matches,
                    "unsafe_signature_matches": unsafe_matches,
                    "unsafe_skips": unsafe_skips,
                    "selected": 1,
                    "selected_candidate_index": candidate.get("index", ""),
                    "selected_candidate_action_type": candidate_type,
                    "selected_candidate_target": candidate_target,
                    "selected_candidate_rank": rank,
                    "selected_signature_key": signature_key,
                    "selected_candidate_rank_bucket": candidate_row["candidate_rank_bucket"],
                    "selected_score_delta_bucket": candidate_row["score_delta_bucket"],
                    "reason": "signature_match",
                }
            )
            return decision
    decision.update(
        {
            "candidate_count": candidate_count,
            "usable_signature_matches": usable_matches,
            "unsafe_signature_matches": unsafe_matches,
            "unsafe_skips": unsafe_skips,
            "reason": "no_matching_signature",
        }
    )
    return decision


def _transfer_candidate_rows(
    selector: dict[str, Any],
    row: dict[str, Any],
    *,
    run_label: str,
    allowed_action_types: set[str] | None,
    history_state: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    episode = int(_float(row.get("episode"), -1))
    step = int(_float(row.get("step"), -1))
    agent = str(row.get("agent") or "")
    action = _action(row)
    action_type = str(action.get("action_type") or "")
    target = str(action.get("target_entity") or "")
    if allowed_action_types is not None and action_type not in allowed_action_types:
        return []
    if not target:
        return []

    split_value = _current_split_value(selector["split_field"], episode=episode, step=step, agent=agent)
    if split_value in selector["split_values"]:
        signature_sets = selector["split_signature_sets"][split_value]
        split_policy = "leave_one_split"
    else:
        signature_sets = selector["all_signature_sets"]
        split_policy = "all_rows"

    adjusted_top = row.get("adjusted_top_actions")
    if not isinstance(adjusted_top, list):
        adjusted_top = []
    baseline_score = _score_for_action_index(adjusted_top, action.get("index"))
    rows: list[dict[str, Any]] = []
    slot_key = f"{run_label}|{episode}|{step}|{agent}|{action.get('index', '')}"
    for rank, candidate in enumerate(adjusted_top, start=1):
        candidate_type = str(candidate.get("action_type") or "")
        candidate_target = str(candidate.get("target_entity") or "")
        if allowed_action_types is not None and candidate_type not in allowed_action_types:
            continue
        if candidate_type != action_type or not candidate_target:
            continue
        if _same_action(candidate, action):
            continue
        candidate_row = _candidate_row(
            agent=agent,
            step=step,
            baseline_action=action,
            candidate=candidate,
            candidate_rank=rank,
            baseline_score=baseline_score,
            history_state=history_state,
        )
        signature_key = "|".join(str(candidate_row.get(field, "")) for field in selector["fields"])
        positive = signature_key in signature_sets["positive"]
        unsafe = signature_key in signature_sets["unsafe"]
        usable = signature_key in signature_sets["usable_positive"]
        rows.append(
            {
                "signature": selector["signature_name"],
                "run_label": run_label,
                "slot_key": slot_key,
                "episode": episode,
                "step": step,
                "agent": agent,
                "baseline_action_index": action.get("index", ""),
                "baseline_action_type": action_type,
                "baseline_target": target,
                "candidate_index": candidate.get("index", ""),
                "candidate_action_type": candidate_type,
                "candidate_target": candidate_target,
                "candidate_rank": rank,
                "split_value": split_value,
                "split_policy": split_policy,
                "signature_key": signature_key,
                "positive_signature_match": int(positive),
                "unsafe_signature_match": int(unsafe),
                "usable_positive_signature_match": int(usable),
                "source_match_state": _source_match_state(positive=positive, unsafe=unsafe, usable=usable),
                **candidate_row,
            }
        )
    return rows


def _action(row: dict[str, Any]) -> dict[str, Any]:
    for key in ("final_action", "executed_action", "selected_action"):
        action = row.get(key)
        if isinstance(action, dict):
            return action
    return {}


def _history_snapshots_for_action_rows(action_rows: list[dict[str, Any]]) -> dict[int, dict[str, Any]]:
    indexed_rows = list(enumerate(action_rows))
    grouped: dict[tuple[int, int], list[tuple[int, dict[str, Any]]]] = {}
    for index, row in indexed_rows:
        key = (int(_float(row.get("episode"), -1)), int(_float(row.get("step"), -1)))
        grouped.setdefault(key, []).append((index, row))
    snapshots: dict[int, dict[str, Any]] = {}
    history = new_target_history_state()
    current_episode: int | None = None
    for (episode, _step), step_rows in sorted(grouped.items()):
        if current_episode != episode:
            history = new_target_history_state()
            current_episode = episode
        snapshot = copy_target_history_state(history)
        for index, _row in step_rows:
            snapshots[index] = copy_target_history_state(snapshot)
        for _index, row in step_rows:
            action = _action(row)
            update_target_history_state(
                history,
                agent=str(row.get("agent", "")),
                action_type=str(action.get("action_type", "")),
                target=str(action.get("target_entity", "")),
            )
    return snapshots


def _same_action(candidate: dict[str, Any], action: dict[str, Any]) -> bool:
    return int(_float(candidate.get("index"), -1)) == int(_float(action.get("index"), -2)) or str(
        candidate.get("target_entity") or ""
    ) == str(action.get("target_entity") or "")


def _current_split_value(split_field: str, *, episode: int, step: int, agent: str) -> str:
    if split_field == "episode":
        return str(int(episode))
    if split_field == "step":
        return str(int(step))
    if split_field == "agent":
        return str(agent)
    if split_field == "step_bucket":
        return _step_bucket(step)
    return ""


def _candidate_row(
    *,
    agent: str,
    step: int,
    baseline_action: dict[str, Any],
    candidate: dict[str, Any],
    candidate_rank: int,
    baseline_score: float | str,
    history_state: dict[str, Any] | None = None,
) -> dict[str, Any]:
    baseline_meta = _target_metadata(str(baseline_action.get("target_entity") or ""))
    candidate_target = str(candidate.get("target_entity") or "")
    candidate_meta = _target_metadata(candidate_target)
    score = candidate.get("score", "")
    score_delta = "" if not _has_float(score) or not _has_float(baseline_score) else _float(score) - _float(baseline_score)
    history_fields = target_history_features(
        history_state,
        agent=agent,
        baseline_action_type=str(baseline_action.get("action_type") or ""),
        baseline_target=str(baseline_action.get("target_entity") or ""),
        candidate_action_type=str(candidate.get("action_type") or ""),
        candidate_target=candidate_target,
    )
    return {
        "agent": agent,
        "step_bucket": _step_bucket(step),
        "candidate_action_type": str(candidate.get("action_type") or ""),
        "candidate_target": candidate_target,
        "candidate_score": score,
        "baseline_selected_score": baseline_score,
        "candidate_minus_baseline_score": score_delta,
        "candidate_rank_bucket": _rank_bucket(candidate_rank),
        "score_delta_bucket": _score_delta_bucket(score_delta),
        "target_role_transition": f"{baseline_meta['role']}->{candidate_meta['role']}",
        "same_target_subnet": _same_or_unknown(baseline_meta["subnet"], candidate_meta["subnet"]),
        **history_fields,
    }


def _score_for_action_index(records: list[dict[str, Any]], action_index: Any) -> float | str:
    for record in records:
        if int(_float(record.get("index"), -1)) == int(_float(action_index, -2)):
            return record.get("score", "")
    return ""


def _target_metadata(target: str) -> dict[str, str]:
    clean = _normalize_action_label(target)
    if not clean:
        return {"role": "none", "subnet": ""}
    if "->" in clean or "<-" in clean:
        return {"role": "traffic_relation", "subnet": ""}
    match = re.match(r"^(?P<subnet>.+_subnet)_(?P<role>server_host|user_host)_(?P<index>\d+)$", clean)
    if match:
        return {"role": match.group("role"), "subnet": match.group("subnet")}
    if clean.endswith("_subnet"):
        return {"role": "subnet", "subnet": clean}
    subnet_match = re.search(r"(?P<subnet>.+_subnet)", clean)
    return {"role": "unknown", "subnet": subnet_match.group("subnet") if subnet_match else ""}


def _normalize_action_label(label: str) -> str:
    return re.sub(r"\s+\([^)]*\)", "", str(label or "")).strip()


def _rank_bucket(rank: object) -> str:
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


def _score_delta_bucket(score_delta: object) -> str:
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


def _step_bucket(step: int) -> str:
    if step <= 2:
        return "early_0_2"
    if step <= 5:
        return "early_3_5"
    if step <= 10:
        return "mid_6_10"
    return "late_11_plus"


def _same_or_unknown(left: str, right: str) -> str:
    if not left or not right:
        return "unknown"
    return "1" if left == right else "0"


def _parse_allowed_action_types(value: str | None) -> set[str] | None:
    if value is None:
        return {"Analyse", "DeployDecoy"}
    if str(value).strip().lower() == "all":
        return None
    return {part.strip() for part in str(value).split(",") if part.strip()}


def _mean_field(rows: list[dict[str, Any]], field: str) -> float | str:
    values = [_float(row.get(field)) for row in rows if row.get(field) not in (None, "")]
    return mean(values) if values else ""


def _has_float(value: Any) -> bool:
    if value in (None, ""):
        return False
    try:
        float(value)
        return True
    except (TypeError, ValueError):
        return False


def _float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _rate(count: int, total: int) -> float:
    return 0.0 if total <= 0 else count / total


def _fmt(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def _top_counts(counter: Counter[str], limit: int = 3) -> str:
    total = sum(counter.values())
    if total <= 0:
        return ""
    return ";".join(f"{key}:{count}/{total}" for key, count in counter.most_common(limit))


def _reading(eligible: int, candidate_slots: int, selected: int, unsafe_skips: int) -> str:
    if eligible == 0:
        return "no_eligible_action_type"
    if candidate_slots == 0:
        return "eligible_but_no_alternative_target"
    if selected == 0 and unsafe_skips > 0:
        return "unsafe_signatures_only_or_no_usable_match"
    if selected == 0:
        return "no_transfer_signature_match"
    if unsafe_skips > 0:
        return "transfer_match_with_unsafe_skips"
    return "transfer_signature_match"


def _source_match_state(*, positive: bool, unsafe: bool, usable: bool) -> str:
    if unsafe and positive:
        return "unsafe_positive_conflict"
    if unsafe:
        return "unsafe_signature"
    if usable:
        return "usable_positive_signature"
    if positive:
        return "positive_not_usable"
    return "no_source_signature"


def _candidate_profile(row: dict[str, Any]) -> str:
    return (
        f"{row.get('agent')}:{row.get('candidate_action_type')}:"
        f"{row.get('baseline_target')}->{row.get('candidate_target')}:"
        f"{row.get('target_role_transition')}:"
        f"{row.get('candidate_rank_bucket')}:{row.get('score_delta_bucket')}"
    )


def _candidate_profile_reading(candidate_rows: int, usable: int, unsafe: int) -> str:
    if candidate_rows == 0:
        return "no_transfer_candidates"
    if usable == 0 and unsafe == 0:
        return "candidate_profiles_have_no_source_signature"
    if usable == 0:
        return "candidate_profiles_only_unsafe_or_conflict"
    if unsafe > 0:
        return "candidate_profiles_mixed_usable_and_unsafe"
    return "candidate_profiles_have_usable_signature"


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
    *,
    config: dict[str, Any],
    transfer_summary: list[dict[str, Any]],
    candidate_summary: list[dict[str, Any]],
    signature_summary: list[dict[str, Any]],
    episode_summary: list[dict[str, Any]],
) -> None:
    lines = [
        "# Target Ranker Transfer Audit",
        "",
        "This offline diagnostic replays a target-ranker signature table against baseline action-selection logs. It estimates whether a ranker source has eligible action rows, alternative targets in the current top-k, and usable positive signature matches before running closed-loop evaluation.",
        "",
        f"- ranker rows: `{config['ranker_rows']}`",
        f"- signature: `{config['signature']}`",
        f"- target mode: `{config['target_mode']}`",
        f"- allowed action types: `{config['allowed_action_types']}`",
        "",
        "## Episode Summary",
        "",
        "| run | episodes | mean return | returns | safety reading |",
        "|---|---:|---:|---|---|",
    ]
    for row in episode_summary:
        safety = (
            f"invalid={_fmt(row['mean_invalid_action_rate'])}, "
            f"mediator={_fmt(row['mean_mediator_intervention_rate'])}, "
            f"critical={_fmt(row['mean_mission_critical_block_rate'])}, "
            f"traffic={_fmt(row['mean_traffic_control_action_rate'])}"
        )
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["run_label"]),
                    str(row["episodes"]),
                    _fmt(row["mean_total_return"]),
                    str(row["returns"]),
                    safety,
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Signature Summary",
            "",
            "| signature | scope | split | positive | unsafe | usable positive | conflicts |",
            "|---|---|---|---:|---:|---:|---:|",
        ]
    )
    for row in signature_summary:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row.get("signature", "")),
                    str(row["scope"]),
                    str(row["split_value"]),
                    str(row["positive_signatures"]),
                    str(row["unsafe_signatures"]),
                    str(row["usable_positive_signatures"]),
                    str(row["conflict_signatures"]),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Transfer Summary",
            "",
            "| signature | run | rows | eligible | candidates | selected | unsafe skips | reading |",
            "|---|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for row in transfer_summary:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row.get("signature", "")),
                    str(row["run_label"]),
                    str(row["rows"]),
                    f"{row['eligible_rows']} ({_fmt(row['eligible_rate'])})",
                    f"{row['candidate_slots']} ({_fmt(row['candidate_slot_rate'])})",
                    f"{row['selected_rows']} ({_fmt(row['selected_eligible_rate'])})",
                    str(row["unsafe_skips"]),
                    str(row["reading"]),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Candidate Profile Summary",
            "",
            "| signature | run | candidate rows | usable | unsafe | no source | reading |",
            "|---|---|---:|---:|---:|---:|---|",
        ]
    )
    for row in candidate_summary:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row.get("signature", "")),
                    str(row.get("run_label", "")),
                    str(row.get("candidate_rows", "")),
                    str(row.get("usable_candidate_rows", "")),
                    str(row.get("unsafe_candidate_rows", "")),
                    str(row.get("no_source_candidate_rows", "")),
                    str(row.get("reading", "")),
                ]
            )
            + " |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit target-ranker signature transfer coverage on baseline logs.")
    parser.add_argument("--ranker-rows", required=True, type=Path)
    parser.add_argument("--baseline-run", action="append", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="target_ranker_transfer")
    parser.add_argument("--target-mode", default="single_helpful_only")
    parser.add_argument("--signature", default="temporal_role_rank", choices=sorted(SIGNATURES) + ["all"])
    parser.add_argument("--split-field", default="episode")
    parser.add_argument("--allowed-action-types", default="Analyse,DeployDecoy")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise SystemExit(f"Output directory exists and is not empty: {args.out_dir}")

    ranker_rows = load_csv(args.ranker_rows)
    allowed = _parse_allowed_action_types(args.allowed_action_types)
    all_transfer_rows: list[dict[str, Any]] = []
    all_candidate_rows: list[dict[str, Any]] = []
    transfer_summary: list[dict[str, Any]] = []
    candidate_summary: list[dict[str, Any]] = []
    signature_summary: list[dict[str, Any]] = []
    signatures = sorted(SIGNATURES) if args.signature == "all" else [args.signature]
    action_rows_by_run = {
        run_dir: load_jsonl(run_dir / "action_selection.jsonl")
        for run_dir in args.baseline_run
    }
    for signature in signatures:
        selector = build_selector(
            ranker_rows,
            target_mode=args.target_mode,
            signature_name=signature,
            split_field=args.split_field,
        )
        signature_transfer_rows: list[dict[str, Any]] = []
        signature_candidate_rows: list[dict[str, Any]] = []
        for run_dir, rows in action_rows_by_run.items():
            signature_transfer_rows.extend(
                build_transfer_rows(selector, rows, run_label=run_dir.name, allowed_action_types=allowed)
            )
            signature_candidate_rows.extend(
                build_transfer_candidate_rows(selector, rows, run_label=run_dir.name, allowed_action_types=allowed)
            )
        all_transfer_rows.extend(signature_transfer_rows)
        all_candidate_rows.extend(signature_candidate_rows)
        transfer_summary.extend(summarize_transfer_rows(signature_transfer_rows, label=args.label))
        candidate_summary.extend(summarize_candidate_profile_rows(signature_candidate_rows, label=args.label))
        signature_summary.extend(summarize_signatures(selector, label=args.label))
    episode_summary = run_episode_summary(args.baseline_run, label=args.label)
    config = {
        "ranker_rows": str(args.ranker_rows),
        "baseline_runs": [str(path) for path in args.baseline_run],
        "label": args.label,
        "target_mode": args.target_mode,
        "signature": args.signature,
        "split_field": args.split_field,
        "allowed_action_types": args.allowed_action_types,
    }
    write_outputs(
        args.out_dir,
        config=config,
        transfer_rows=all_transfer_rows,
        candidate_rows=all_candidate_rows,
        transfer_summary=transfer_summary,
        candidate_summary=candidate_summary,
        signature_summary=signature_summary,
        episode_summary=episode_summary,
    )
    print(json.dumps(transfer_summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
