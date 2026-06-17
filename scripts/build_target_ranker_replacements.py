from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.analyze_target_ranker_training_targets import (
    SIGNATURES,
    TARGET_MODES,
    _bool,
    _first_ranked,
    _first_ranked_list,
    _first_value,
    _float,
    _group_by_slot,
    _learn_signatures,
    _logged_alternatives,
    _signature,
    _target_state,
)


def load_csv(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def build_ranker_replacements(
    rows: list[dict[str, Any]],
    *,
    label: str,
    target_mode: str,
    policy: str,
    signature_name: str,
    split_field: str = "episode",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    if target_mode not in TARGET_MODES:
        raise ValueError(f"Unknown target mode: {target_mode}")
    if policy not in {"split_signature_ranker", "oracle_upper_bound"}:
        raise ValueError(f"Unknown ranker policy: {policy}")
    if policy == "split_signature_ranker" and signature_name not in SIGNATURES:
        raise ValueError(f"Unknown signature: {signature_name}")

    slots = _group_by_slot(rows)
    split_values = sorted({_first_value(slot_rows, split_field) for slot_rows in slots.values()})
    decision_rows: list[dict[str, Any]] = []
    split_summary: list[dict[str, Any]] = []

    if policy == "oracle_upper_bound":
        decisions = [
            _decision_row(
                label,
                slot_id,
                slot_rows,
                target_mode=target_mode,
                policy=policy,
                signature_name="",
                split_field="",
                split_value="",
                choice=_first_ranked(
                    [row for row in _logged_alternatives(slot_rows) if _target_state(row, target_mode) == "positive"]
                ),
                selection_reason="oracle_positive",
            )
            for slot_id, slot_rows in sorted(slots.items(), key=lambda item: _slot_sort_key(item[0]))
        ]
        decision_rows.extend(decisions)
    else:
        fields = SIGNATURES[signature_name]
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
            usable_positive = positive_signatures - unsafe_signatures
            decisions: list[dict[str, Any]] = []
            for slot_id, slot_rows in sorted(test_slots.items(), key=lambda item: _slot_sort_key(item[0])):
                choice = None
                reason = "keep_baseline"
                for row in _first_ranked_list(_logged_alternatives(slot_rows)):
                    signature = _signature(row, fields)
                    if signature in unsafe_signatures:
                        continue
                    if signature in usable_positive:
                        choice = row
                        reason = "signature_match"
                        break
                decisions.append(
                    _decision_row(
                        label,
                        slot_id,
                        slot_rows,
                        target_mode=target_mode,
                        policy=policy,
                        signature_name=signature_name,
                        split_field=split_field,
                        split_value=split_value,
                        choice=choice,
                        selection_reason=reason,
                    )
                )
            decision_rows.extend(decisions)
            split_summary.append(
                _summary_row(
                    label,
                    decisions,
                    target_mode=target_mode,
                    policy=policy,
                    signature_name=signature_name,
                    split_field=split_field,
                    split_value=split_value,
                    train_slots=len(train_slots),
                    test_slots=len(test_slots),
                    positive_signatures=len(positive_signatures),
                    unsafe_signatures=len(unsafe_signatures),
                    conflict_signatures=len(positive_signatures & unsafe_signatures),
                )
            )

    replacement_rows = [
        _replacement_row(decision)
        for decision in decision_rows
        if int(decision.get("selected", 0)) == 1
    ]
    overall_summary = [
        _summary_row(
            label,
            decision_rows,
            target_mode=target_mode,
            policy=policy,
            signature_name=signature_name if policy == "split_signature_ranker" else "",
            split_field=split_field if policy == "split_signature_ranker" else "",
            split_value="all" if policy == "split_signature_ranker" else "",
        )
    ]
    return replacement_rows, decision_rows, split_summary, overall_summary


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    replacement_rows: list[dict[str, Any]],
    decision_rows: list[dict[str, Any]],
    split_summary: list[dict[str, Any]],
    overall_summary: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _write_csv(out_dir / "ranker_replacement_rows.csv", replacement_rows)
    _write_csv(out_dir / "ranker_replacement_decisions.csv", decision_rows)
    _write_csv(out_dir / "ranker_replacement_split_summary.csv", split_summary)
    _write_csv(out_dir / "ranker_replacement_summary.csv", overall_summary)
    _write_report(out_dir / "target_ranker_replacement_audit.md", config, overall_summary, split_summary)


def _decision_row(
    label: str,
    slot_id: str,
    slot_rows: list[dict[str, Any]],
    *,
    target_mode: str,
    policy: str,
    signature_name: str,
    split_field: str,
    split_value: str,
    choice: dict[str, Any] | None,
    selection_reason: str,
) -> dict[str, Any]:
    positive_slot = any(_target_state(row, target_mode) == "positive" for row in _logged_alternatives(slot_rows))
    unsafe_slot = any(_target_state(row, target_mode) == "unsafe" for row in _logged_alternatives(slot_rows))
    base = {
        "label": label,
        "slot_id": slot_id,
        "episode": _first_value(slot_rows, "episode"),
        "step": _first_value(slot_rows, "step"),
        "step_bucket": _first_value(slot_rows, "step_bucket"),
        "agent": _first_value(slot_rows, "agent"),
        "target_mode": target_mode,
        "policy": policy,
        "signature": signature_name,
        "split_field": split_field,
        "split_value": split_value,
        "positive_slot": int(positive_slot),
        "unsafe_slot": int(unsafe_slot),
        "selection_reason": selection_reason,
    }
    if choice is None:
        base.update(
            {
                "selected": 0,
                "selected_oracle": 0,
                "selected_positive": 0,
                "selected_unsafe": 0,
                "selected_neutral_oracle": 0,
                "selected_unknown": 0,
            }
        )
        return base

    state = _target_state(choice, target_mode)
    single_label = str(choice.get("candidate_single_intervention_label", "")).strip().lower()
    selected_oracle = _bool(choice.get("candidate_is_oracle_target"))
    base.update(choice)
    base.update(
        {
            "selected": 1,
            "selected_oracle": int(selected_oracle),
            "selected_positive": int(state == "positive"),
            "selected_unsafe": int(state == "unsafe"),
            "selected_neutral_oracle": int(selected_oracle and single_label == "neutral"),
            "selected_unknown": int(not selected_oracle),
            "selected_target_state": state,
        }
    )
    return base


def _replacement_row(decision: dict[str, Any]) -> dict[str, Any]:
    baseline_action_type = str(decision.get("baseline_action_type", ""))
    candidate_action_type = str(decision.get("candidate_action_type", ""))
    baseline_target = str(decision.get("baseline_target", ""))
    candidate_target = str(decision.get("candidate_target", ""))
    single_label = str(decision.get("candidate_single_intervention_label", "")).strip().lower()
    if single_label in {"helpful", "harmful", "neutral"}:
        cost_label = single_label
    elif _float(decision.get("observed_batch_replay_return_delta")) > 0:
        cost_label = "batch_positive_unknown_single"
    else:
        cost_label = "unknown"
    return {
        "label": decision.get("label", ""),
        "episode": decision.get("episode", ""),
        "step": decision.get("step", ""),
        "agent": decision.get("agent", ""),
        "baseline_intent": decision.get("baseline_intent", ""),
        "candidate_intent": decision.get("candidate_intent", decision.get("baseline_intent", "")),
        "same_intent": int(str(decision.get("baseline_intent", "")) == str(decision.get("candidate_intent", decision.get("baseline_intent", "")))),
        "baseline_action_type": baseline_action_type,
        "candidate_action_type": candidate_action_type,
        "baseline_action_label": _action_label(baseline_action_type, baseline_target),
        "candidate_action_label": decision.get("candidate_action_label", _action_label(candidate_action_type, candidate_target)),
        "baseline_target": baseline_target,
        "candidate_target": candidate_target,
        "candidate_target_in_baseline_adjusted_topk": int(decision.get("candidate_source", "") == "logged_topk"),
        "candidate_target_baseline_adjusted_rank": decision.get("candidate_rank", ""),
        "baseline_selected_adjusted_score": decision.get("baseline_selected_score", ""),
        "candidate_target_baseline_adjusted_score": decision.get("candidate_score", ""),
        "candidate_minus_baseline_adjusted_score": decision.get("candidate_minus_baseline_score", ""),
        "episode_return_delta": decision.get("observed_batch_replay_return_delta", ""),
        "replacement_cost_label": cost_label,
        "replacement_attribution_confidence": "target_ranker_split",
        "target_mode": decision.get("target_mode", ""),
        "ranker_policy": decision.get("policy", ""),
        "ranker_signature": decision.get("signature", ""),
        "ranker_split_field": decision.get("split_field", ""),
        "ranker_split_value": decision.get("split_value", ""),
        "selection_reason": decision.get("selection_reason", ""),
        "selected_target_state": decision.get("selected_target_state", ""),
        "candidate_source": decision.get("candidate_source", ""),
        "candidate_single_intervention_label": decision.get("candidate_single_intervention_label", ""),
        "candidate_single_intervention_return_delta": decision.get("candidate_single_intervention_return_delta", ""),
        "observed_batch_replay_return_delta": decision.get("observed_batch_replay_return_delta", ""),
    }


def _summary_row(
    label: str,
    decisions: list[dict[str, Any]],
    *,
    target_mode: str,
    policy: str,
    signature_name: str,
    split_field: str,
    split_value: str,
    **extra: Any,
) -> dict[str, Any]:
    slots = len(decisions)
    selected = sum(int(row.get("selected", 0)) for row in decisions)
    positive_slots = sum(int(row.get("positive_slot", 0)) for row in decisions)
    unsafe_slots = sum(int(row.get("unsafe_slot", 0)) for row in decisions)
    positive_hits = sum(int(row.get("selected_positive", 0)) for row in decisions)
    unsafe_hits = sum(int(row.get("selected_unsafe", 0)) for row in decisions)
    unknown_hits = sum(int(row.get("selected_unknown", 0)) for row in decisions)
    neutral_hits = sum(int(row.get("selected_neutral_oracle", 0)) for row in decisions)
    summary = {
        "label": label,
        "target_mode": target_mode,
        "policy": policy,
        "signature": signature_name,
        "split_field": split_field,
        "split_value": split_value,
        "slots": slots,
        "selected_rows": selected,
        "selection_rate": _safe_rate(selected, slots),
        "positive_target_slots": positive_slots,
        "positive_target_hits": positive_hits,
        "positive_target_hit_rate": _safe_rate(positive_hits, positive_slots),
        "unsafe_target_slots": unsafe_slots,
        "unsafe_selected_rows": unsafe_hits,
        "neutral_oracle_selected_rows": neutral_hits,
        "unknown_selected_rows": unknown_hits,
        "reading": _reading(selected, positive_slots, positive_hits, unsafe_hits, unknown_hits),
    }
    summary.update(extra)
    return summary


def _reading(selected: int, positive_slots: int, positive_hits: int, unsafe_hits: int, unknown_hits: int) -> str:
    if selected == 0:
        return "no_ranker_replacements"
    if unsafe_hits > 0:
        return "no_go_selects_known_harmful"
    if unknown_hits > 0:
        return "hold_selects_unverified_candidate"
    if positive_slots == 0:
        return "no_positive_test_signal"
    if positive_hits == 0:
        return "hold_neutral_only_replacements"
    if _safe_rate(positive_hits, positive_slots) >= 0.5:
        return "replay_candidate"
    return "hold_sparse_positive_recovery"


def _action_label(action_type: str, target: str) -> str:
    return action_type if not target else f"{action_type} {target}"


def _safe_rate(count: int, total: int) -> float:
    return 0.0 if total <= 0 else count / total


def _slot_sort_key(slot_id: str) -> tuple[int, str]:
    return (int(_float(slot_id, 1_000_000.0)), slot_id)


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
    overall_summary: list[dict[str, Any]],
    split_summary: list[dict[str, Any]],
) -> None:
    overall = overall_summary[0] if overall_summary else {}
    lines = [
        "# Target Ranker Replacement Audit",
        "",
        "This diagnostic exports leave-one-split target-ranker selections as replacement rows for open-loop replay. It does not change actor training or evaluation policy code.",
        "",
        "## Config",
        "",
        f"- ranker rows: `{config['ranker_rows']}`",
        f"- target mode: `{config['target_mode']}`",
        f"- policy: `{config['policy']}`",
        f"- signature: `{config['signature']}`",
        f"- split field: `{config['split_field']}`",
        "",
        "## Overall",
        "",
        "| slots | selected | positive hits | unsafe selected | unknown selected | reading |",
        "|---:|---:|---:|---:|---:|---|",
        "| "
        + " | ".join(
            [
                str(overall.get("slots", 0)),
                str(overall.get("selected_rows", 0)),
                str(overall.get("positive_target_hits", 0)),
                str(overall.get("unsafe_selected_rows", 0)),
                str(overall.get("unknown_selected_rows", 0)),
                str(overall.get("reading", "")),
            ]
        )
        + " |",
        "",
        "## Split Summary",
        "",
        "| split | slots | selected | positive hits | unsafe selected | unknown selected | reading |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in split_summary:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row.get("split_value", "")),
                    str(row.get("slots", 0)),
                    str(row.get("selected_rows", 0)),
                    str(row.get("positive_target_hits", 0)),
                    str(row.get("unsafe_selected_rows", 0)),
                    str(row.get("unknown_selected_rows", 0)),
                    str(row.get("reading", "")),
                ]
            )
            + " |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export split target-ranker selections as target replacement rows for replay."
    )
    parser.add_argument("--ranker-rows", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="target_ranker_replacements")
    parser.add_argument("--target-mode", choices=sorted(TARGET_MODES), default="single_helpful_only")
    parser.add_argument("--policy", choices=["split_signature_ranker", "oracle_upper_bound"], default="split_signature_ranker")
    parser.add_argument("--signature", choices=sorted(SIGNATURES), default="temporal_role_rank")
    parser.add_argument("--split-field", default="episode")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    rows = load_csv(args.ranker_rows)
    replacement_rows, decision_rows, split_summary, overall_summary = build_ranker_replacements(
        rows,
        label=args.label,
        target_mode=args.target_mode,
        policy=args.policy,
        signature_name=args.signature,
        split_field=args.split_field,
    )
    config = {
        "ranker_rows": str(args.ranker_rows),
        "label": args.label,
        "target_mode": args.target_mode,
        "policy": args.policy,
        "signature": args.signature,
        "split_field": args.split_field,
        "replacement_rows": len(replacement_rows),
        "decision_rows": len(decision_rows),
        "command": " ".join(sys.argv),
    }
    write_outputs(
        args.out_dir,
        config=config,
        replacement_rows=replacement_rows,
        decision_rows=decision_rows,
        split_summary=split_summary,
        overall_summary=overall_summary,
    )
    print(json.dumps(overall_summary[0], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
