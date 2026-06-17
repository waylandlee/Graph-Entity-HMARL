from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


COARSE_FEATURE_FAMILIES = {"score_only"}
DEFAULT_SUPPORT_STATES = ("usable_positive_support",)


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def build_feature_support_replacements(
    rows: list[dict[str, Any]],
    *,
    label: str,
    feature_families: set[str],
    support_states: set[str],
    run_label: str = "",
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    candidate_rows = [
        row
        for row in rows
        if (not feature_families or str(row.get("feature_family", "")) in feature_families)
        and (not support_states or str(row.get("support_state", "")) in support_states)
        and (not run_label or str(row.get("run_label", "")) == run_label)
    ]
    filtered = _dedupe_candidate_rows(candidate_rows)

    slots: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in filtered:
        slots[str(row.get("slot_key", ""))].append(row)

    decisions: list[dict[str, Any]] = []
    for slot_key, slot_rows in sorted(slots.items(), key=lambda item: _slot_sort_key(item[0], item[1])):
        selected = sorted(slot_rows, key=_candidate_sort_key)[0]
        decisions.append(_decision_row(label, slot_key, selected, selected=True, slot_candidates=len(slot_rows)))

    replacement_rows = [_replacement_row(decision) for decision in decisions if int(decision["selected"]) == 1]
    by_run = _run_summary(label, decisions)
    overall = [_summary_row(label, decisions, filtered_rows=len(filtered))]
    return replacement_rows, decisions, by_run, overall


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    replacement_rows: list[dict[str, Any]],
    decision_rows: list[dict[str, Any]],
    run_summary: list[dict[str, Any]],
    overall_summary: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _write_csv(out_dir / "ranker_replacement_rows.csv", replacement_rows)
    _write_csv(out_dir / "feature_support_replacement_decisions.csv", decision_rows)
    _write_csv(out_dir / "feature_support_replacement_run_summary.csv", run_summary)
    _write_csv(out_dir / "feature_support_replacement_summary.csv", overall_summary)
    _write_report(out_dir / "feature_support_replacement_audit.md", config, overall_summary, run_summary)


def _dedupe_candidate_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    deduped: dict[tuple[str, str, str], dict[str, Any]] = {}
    for row in rows:
        key = (
            str(row.get("run_label", "")),
            str(row.get("slot_key", "")),
            str(row.get("candidate_index", "")),
        )
        current = deduped.get(key)
        if current is None or _support_sort_key(row) < _support_sort_key(current):
            deduped[key] = row
    return [deduped[key] for key in sorted(deduped, key=lambda item: (item[0], item[1], _float(item[2], 1_000_000.0)))]


def _decision_row(
    label: str,
    slot_key: str,
    row: dict[str, Any],
    *,
    selected: bool,
    slot_candidates: int,
) -> dict[str, Any]:
    baseline_action_type = str(row.get("baseline_action_type", ""))
    candidate_action_type = str(row.get("candidate_action_type", ""))
    baseline_intent = _intent_for_action_type(baseline_action_type)
    candidate_intent = _intent_for_action_type(candidate_action_type)
    feature_family = str(row.get("feature_family", ""))
    support_state = str(row.get("support_state", ""))
    support_source_rows = int(_float(row.get("source_rows", 0)))
    support_positive_rows = int(_float(row.get("source_positive_rows", 0)))
    support_unsafe_rows = int(_float(row.get("source_unsafe_rows", 0)))
    support_neutral_rows = int(_float(row.get("source_neutral_rows", 0)))
    return {
        "label": label,
        "selected": int(selected),
        "selection_reason": "feature_support_match" if selected else "keep_baseline",
        "slot_key": slot_key,
        "slot_candidates": slot_candidates,
        "run_label": row.get("run_label", ""),
        "episode": row.get("episode", ""),
        "step": row.get("step", ""),
        "agent": row.get("agent", ""),
        "baseline_intent": baseline_intent,
        "candidate_intent": candidate_intent,
        "same_intent": int(baseline_intent == candidate_intent),
        "baseline_action_type": baseline_action_type,
        "candidate_action_type": candidate_action_type,
        "baseline_target": row.get("baseline_target", ""),
        "candidate_target": row.get("candidate_target", ""),
        "candidate_index": row.get("candidate_index", ""),
        "candidate_rank": row.get("candidate_rank", ""),
        "candidate_rank_bucket": row.get("candidate_rank_bucket", ""),
        "score_delta_bucket": row.get("score_delta_bucket", ""),
        "target_role_transition": row.get("target_role_transition", ""),
        "same_target_subnet": row.get("same_target_subnet", ""),
        "candidate_vs_baseline_agent_action_history": row.get("candidate_vs_baseline_agent_action_history", ""),
        "feature_family": feature_family,
        "feature_key": row.get("feature_key", ""),
        "support_state": support_state,
        "support_source_rows": support_source_rows,
        "support_positive_rows": support_positive_rows,
        "support_unsafe_rows": support_unsafe_rows,
        "support_neutral_rows": support_neutral_rows,
        "support_positive_rate": _float(row.get("source_positive_rate", 0.0)),
        "support_unsafe_rate": _float(row.get("source_unsafe_rate", 0.0)),
        "coarse_feature_family": int(feature_family in COARSE_FEATURE_FAMILIES),
        "negative_control": int(feature_family in COARSE_FEATURE_FAMILIES),
        "selected_target_state": support_state,
    }


def _replacement_row(decision: dict[str, Any]) -> dict[str, Any]:
    baseline_action_type = str(decision.get("baseline_action_type", ""))
    candidate_action_type = str(decision.get("candidate_action_type", ""))
    baseline_target = str(decision.get("baseline_target", ""))
    candidate_target = str(decision.get("candidate_target", ""))
    feature_family = str(decision.get("feature_family", ""))
    return {
        "label": decision.get("label", ""),
        "episode": decision.get("episode", ""),
        "step": decision.get("step", ""),
        "agent": decision.get("agent", ""),
        "baseline_intent": decision.get("baseline_intent", ""),
        "candidate_intent": decision.get("candidate_intent", ""),
        "same_intent": decision.get("same_intent", ""),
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
        "candidate_minus_baseline_adjusted_score": "",
        "episode_return_delta": "",
        "replacement_cost_label": "feature_support_unverified",
        "replacement_attribution_confidence": f"feature_support_{feature_family}_negative_control",
        "target_mode": "single_helpful_only",
        "ranker_policy": "feature_support_negative_control",
        "ranker_signature": feature_family,
        "ranker_split_field": "source_scope",
        "ranker_split_value": "heldout_run",
        "selection_reason": decision.get("selection_reason", ""),
        "selected_target_state": decision.get("selected_target_state", ""),
        "candidate_source": "feature_support_rows",
        "candidate_single_intervention_label": "",
        "candidate_single_intervention_return_delta": "",
        "observed_batch_replay_return_delta": "",
        "feature_family": feature_family,
        "feature_key": decision.get("feature_key", ""),
        "support_state": decision.get("support_state", ""),
        "support_source_rows": decision.get("support_source_rows", ""),
        "support_positive_rows": decision.get("support_positive_rows", ""),
        "support_unsafe_rows": decision.get("support_unsafe_rows", ""),
        "support_neutral_rows": decision.get("support_neutral_rows", ""),
        "support_positive_rate": decision.get("support_positive_rate", ""),
        "support_unsafe_rate": decision.get("support_unsafe_rate", ""),
        "score_delta_bucket": decision.get("score_delta_bucket", ""),
        "target_role_transition": decision.get("target_role_transition", ""),
        "same_target_subnet": decision.get("same_target_subnet", ""),
        "candidate_vs_baseline_agent_action_history": decision.get("candidate_vs_baseline_agent_action_history", ""),
        "negative_control": decision.get("negative_control", ""),
        "run_label": decision.get("run_label", ""),
        "slot_key": decision.get("slot_key", ""),
    }


def _summary_row(label: str, decisions: list[dict[str, Any]], *, filtered_rows: int) -> dict[str, Any]:
    selected = [row for row in decisions if int(row.get("selected", 0)) == 1]
    families = sorted({str(row.get("feature_family", "")) for row in selected if str(row.get("feature_family", ""))})
    support_states = sorted({str(row.get("support_state", "")) for row in selected if str(row.get("support_state", ""))})
    coarse = sum(int(row.get("coarse_feature_family", 0)) for row in selected)
    unsafe_support = sum(int(_float(row.get("support_unsafe_rows", 0)) > 0) for row in selected)
    positive_support = sum(int(_float(row.get("support_positive_rows", 0)) > 0) for row in selected)
    return {
        "label": label,
        "filtered_candidate_rows": filtered_rows,
        "selected_rows": len(selected),
        "selected_runs": len({str(row.get("run_label", "")) for row in selected}),
        "feature_families": ";".join(families),
        "support_states": ";".join(support_states),
        "coarse_selected_rows": coarse,
        "semantic_selected_rows": len(selected) - coarse,
        "positive_support_selected_rows": positive_support,
        "unsafe_source_selected_rows": unsafe_support,
        "top_selected_profiles": _top_profiles(selected),
        "reading": _reading(selected),
    }


def _run_summary(label: str, decisions: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    by_run: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for decision in decisions:
        by_run[str(decision.get("run_label", ""))].append(decision)
    for run_label, run_rows in sorted(by_run.items()):
        summary = _summary_row(label, run_rows, filtered_rows=len(run_rows))
        summary["run_label"] = run_label
        rows.append(summary)
    return rows


def _reading(selected: list[dict[str, Any]]) -> str:
    if not selected:
        return "no_feature_support_replacements"
    if any(_float(row.get("support_unsafe_rows", 0)) > 0 for row in selected):
        return "no_go_selected_source_unsafe_support"
    if all(str(row.get("feature_family", "")) in COARSE_FEATURE_FAMILIES for row in selected):
        return "negative_control_only_coarse_score_support"
    if any(str(row.get("feature_family", "")) in COARSE_FEATURE_FAMILIES for row in selected):
        return "hold_mixed_coarse_and_semantic_support"
    return "feature_support_replay_candidate"


def _top_profiles(rows: list[dict[str, Any]], limit: int = 5) -> str:
    counts = Counter(
        "|".join(
            [
                str(row.get("agent", "")),
                str(row.get("baseline_action_type", "")),
                str(row.get("baseline_target", "")),
                str(row.get("candidate_action_type", "")),
                str(row.get("candidate_target", "")),
                str(row.get("feature_family", "")),
                str(row.get("feature_key", "")),
            ]
        )
        for row in rows
    )
    return ";".join(f"{profile}:{count}" for profile, count in counts.most_common(limit))


def _intent_for_action_type(action_type: str) -> str:
    mapping = {
        "Monitor": "Monitor",
        "Analyse": "Investigate",
        "Analyze": "Investigate",
        "Remove": "Recover",
        "Restore": "Recover",
        "DeployDecoy": "Deceive",
        "BlockTrafficZone": "ControlTraffic",
        "AllowTrafficZone": "ControlTraffic",
        "Sleep": "Monitor",
    }
    return mapping.get(action_type, "")


def _action_label(action_type: str, target: str) -> str:
    return action_type if not target else f"{action_type} {target}"


def _candidate_sort_key(row: dict[str, Any]) -> tuple[float, float, float, str]:
    return (
        _float(row.get("candidate_rank", ""), 1_000_000.0),
        _float(row.get("candidate_index", ""), 1_000_000.0),
        -_float(row.get("source_positive_rows", 0)),
        str(row.get("feature_key", "")),
    )


def _support_sort_key(row: dict[str, Any]) -> tuple[int, int, float, float, str]:
    support_rank = {
        "usable_positive_support": 0,
        "mixed_support": 1,
        "neutral_only_support": 2,
        "unsafe_support": 3,
        "no_source_support": 4,
    }.get(str(row.get("support_state", "")), 5)
    coarse_rank = 1 if str(row.get("feature_family", "")) in COARSE_FEATURE_FAMILIES else 0
    return (
        support_rank,
        coarse_rank,
        -_float(row.get("source_positive_rows", 0)),
        _float(row.get("source_unsafe_rows", 0)),
        str(row.get("feature_key", "")),
    )


def _slot_sort_key(slot_key: str, rows: list[dict[str, Any]]) -> tuple[str, float, float, str, str]:
    row = rows[0] if rows else {}
    return (
        str(row.get("run_label", "")),
        _float(row.get("episode", ""), 1_000_000.0),
        _float(row.get("step", ""), 1_000_000.0),
        str(row.get("agent", "")),
        slot_key,
    )


def _parse_csv_set(value: str) -> set[str]:
    return {item.strip() for item in value.split(",") if item.strip()}


def _float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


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
    run_summary: list[dict[str, Any]],
) -> None:
    overall = overall_summary[0] if overall_summary else {}
    lines = [
        "# Feature-support Replacement Audit",
        "",
        "This diagnostic exports relation feature-support matches as replay-compatible target replacement rows. It is an offline negative/control audit and does not change actor training or evaluation policy code.",
        "",
        "## Config",
        "",
        f"- feature-support rows: `{config['feature_support_rows']}`",
        f"- feature families: `{config['feature_families']}`",
        f"- support states: `{config['support_states']}`",
        f"- run label filter: `{config['run_label']}`",
        "",
        "## Overall",
        "",
        "| selected | runs | coarse | semantic | unsafe source | reading |",
        "|---:|---:|---:|---:|---:|---|",
        "| "
        + " | ".join(
            [
                str(overall.get("selected_rows", 0)),
                str(overall.get("selected_runs", 0)),
                str(overall.get("coarse_selected_rows", 0)),
                str(overall.get("semantic_selected_rows", 0)),
                str(overall.get("unsafe_source_selected_rows", 0)),
                str(overall.get("reading", "")),
            ]
        )
        + " |",
        "",
        "## Run Summary",
        "",
        "| run | selected | coarse | semantic | top profile | reading |",
        "|---|---:|---:|---:|---|---|",
    ]
    for row in run_summary:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row.get("run_label", "")),
                    str(row.get("selected_rows", 0)),
                    str(row.get("coarse_selected_rows", 0)),
                    str(row.get("semantic_selected_rows", 0)),
                    str(row.get("top_selected_profiles", "")),
                    str(row.get("reading", "")),
                ]
            )
            + " |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Export feature-support matches as target replacement rows for offline replay."
    )
    parser.add_argument("--feature-support-rows", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="feature_support_replacements")
    parser.add_argument("--feature-family", default="score_only")
    parser.add_argument("--support-state", default=",".join(DEFAULT_SUPPORT_STATES))
    parser.add_argument("--run-label", default="")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    rows = load_csv(args.feature_support_rows)
    feature_families = _parse_csv_set(args.feature_family)
    support_states = _parse_csv_set(args.support_state)
    replacement_rows, decision_rows, run_summary, overall_summary = build_feature_support_replacements(
        rows,
        label=args.label,
        feature_families=feature_families,
        support_states=support_states,
        run_label=args.run_label,
    )
    config = {
        "feature_support_rows": str(args.feature_support_rows),
        "label": args.label,
        "feature_families": ",".join(sorted(feature_families)),
        "support_states": ",".join(sorted(support_states)),
        "run_label": args.run_label,
        "replacement_rows": len(replacement_rows),
        "decision_rows": len(decision_rows),
        "command": " ".join(sys.argv),
    }
    write_outputs(
        args.out_dir,
        config=config,
        replacement_rows=replacement_rows,
        decision_rows=decision_rows,
        run_summary=run_summary,
        overall_summary=overall_summary,
    )
    print(json.dumps(overall_summary[0], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
