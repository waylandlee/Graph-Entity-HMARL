from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


DEFAULT_ACTION_TYPES = ("Analyse", "DeployDecoy")


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def label_path(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("Expected LABEL=PATH")
    label, path = value.split("=", 1)
    label = label.strip()
    if not label:
        raise argparse.ArgumentTypeError("LABEL cannot be empty")
    return label, Path(path)


def build_policy_candidate_replacements(
    runs: list[tuple[str, Path, list[dict[str, Any]]]],
    *,
    label: str,
    action_types: set[str],
    baseline_action_types: set[str] | None = None,
    top_actions_field: str = "adjusted_top_actions",
    candidate_rank_max: int = 10,
    max_candidates_per_slot: int = 1,
    max_rows_per_run: int | None = None,
    allow_action_type_change: bool = False,
    require_baseline_target: bool = True,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    all_candidates: list[dict[str, Any]] = []
    all_selected_candidates: list[dict[str, Any]] = []
    replacement_rows: list[dict[str, Any]] = []
    run_summary: list[dict[str, Any]] = []

    for run_label, run_dir, action_rows in runs:
        run_candidates = _candidate_rows_for_run(
            run_label,
            run_dir,
            action_rows,
            label=label,
            action_types=action_types,
            baseline_action_types=baseline_action_types,
            top_actions_field=top_actions_field,
            candidate_rank_max=candidate_rank_max,
            max_candidates_per_slot=max_candidates_per_slot,
            allow_action_type_change=allow_action_type_change,
            require_baseline_target=require_baseline_target,
        )
        selected = _select_run_rows(run_candidates, max_rows_per_run=max_rows_per_run)
        selected_keys = {_row_key(selected_row) for selected_row in selected}
        for row in run_candidates:
            row["selected"] = int(_row_key(row) in selected_keys)
        all_candidates.extend(run_candidates)
        all_selected_candidates.extend(selected)
        replacement_rows.extend(_replacement_row(row) for row in selected)
        run_summary.append(_summary_row(label, run_label, run_candidates, selected))

    overall_summary = [_summary_row(label, "overall", all_candidates, all_selected_candidates)]
    return replacement_rows, all_candidates, run_summary, overall_summary


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    replacement_rows: list[dict[str, Any]],
    candidate_rows: list[dict[str, Any]],
    run_summary: list[dict[str, Any]],
    overall_summary: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _write_csv(out_dir / "policy_candidate_replacement_rows.csv", replacement_rows)
    _write_csv(out_dir / "policy_candidate_rows.csv", candidate_rows)
    _write_csv(out_dir / "policy_candidate_run_summary.csv", run_summary)
    _write_csv(out_dir / "policy_candidate_summary.csv", overall_summary)
    _write_report(out_dir / "policy_candidate_replacement_audit.md", config, overall_summary, run_summary)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build replay-ready single-action target replacements from a policy's own top-k candidate slate."
    )
    parser.add_argument("--baseline", action="append", required=True, type=label_path, help="LABEL=RUN_DIR")
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="policy_candidate")
    parser.add_argument("--action-types", nargs="+", default=list(DEFAULT_ACTION_TYPES))
    parser.add_argument("--baseline-action-types", nargs="+")
    parser.add_argument("--top-actions-field", default="adjusted_top_actions")
    parser.add_argument("--candidate-rank-max", type=int, default=10)
    parser.add_argument("--max-candidates-per-slot", type=int, default=1)
    parser.add_argument("--max-rows-per-run", type=int)
    parser.add_argument("--allow-action-type-change", action="store_true")
    parser.add_argument("--include-no-target-baseline", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    runs = [
        (run_label, run_dir, load_jsonl(run_dir / "action_selection.jsonl"))
        for run_label, run_dir in args.baseline
    ]
    replacement_rows, candidate_rows, run_summary, overall_summary = build_policy_candidate_replacements(
        runs,
        label=args.label,
        action_types=set(args.action_types),
        baseline_action_types=set(args.baseline_action_types) if args.baseline_action_types else None,
        top_actions_field=args.top_actions_field,
        candidate_rank_max=args.candidate_rank_max,
        max_candidates_per_slot=args.max_candidates_per_slot,
        max_rows_per_run=args.max_rows_per_run,
        allow_action_type_change=args.allow_action_type_change,
        require_baseline_target=not args.include_no_target_baseline,
    )
    config = {
        "baselines": [{"label": label, "path": str(path)} for label, path, _ in runs],
        "label": args.label,
        "action_types": sorted(set(args.action_types)),
        "baseline_action_types": sorted(set(args.baseline_action_types)) if args.baseline_action_types else [],
        "top_actions_field": args.top_actions_field,
        "candidate_rank_max": args.candidate_rank_max,
        "max_candidates_per_slot": args.max_candidates_per_slot,
        "max_rows_per_run": args.max_rows_per_run,
        "allow_action_type_change": args.allow_action_type_change,
        "require_baseline_target": not args.include_no_target_baseline,
        "replacement_rows": len(replacement_rows),
        "candidate_rows": len(candidate_rows),
        "command": " ".join(sys.argv),
    }
    write_outputs(
        args.out_dir,
        config=config,
        replacement_rows=replacement_rows,
        candidate_rows=candidate_rows,
        run_summary=run_summary,
        overall_summary=overall_summary,
    )
    print(json.dumps(overall_summary[0], sort_keys=True))
    return 0


def _candidate_rows_for_run(
    run_label: str,
    run_dir: Path,
    action_rows: list[dict[str, Any]],
    *,
    label: str,
    action_types: set[str],
    baseline_action_types: set[str] | None,
    top_actions_field: str,
    candidate_rank_max: int,
    max_candidates_per_slot: int,
    allow_action_type_change: bool,
    require_baseline_target: bool,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for action_row in action_rows:
        baseline = _action(action_row)
        baseline_action_type = str(baseline.get("action_type") or "")
        baseline_target = str(baseline.get("target_entity") or "")
        baseline_label = str(baseline.get("label") or _action_label(baseline_action_type, baseline_target))
        if baseline_action_types and baseline_action_type not in baseline_action_types:
            continue
        if not allow_action_type_change and baseline_action_type not in action_types:
            continue
        if require_baseline_target and not baseline_target:
            continue

        top_actions = action_row.get(top_actions_field)
        if not isinstance(top_actions, list):
            continue
        baseline_rank, baseline_score = _find_action_rank_score(top_actions, baseline_label, baseline_action_type, baseline_target)
        slot_candidates = 0
        seen_targets: set[str] = set()
        for rank, candidate in enumerate(top_actions, start=1):
            if rank > candidate_rank_max:
                break
            candidate_action_type = str(candidate.get("action_type") or "")
            candidate_target = str(candidate.get("target_entity") or "")
            candidate_label = str(candidate.get("label") or _action_label(candidate_action_type, candidate_target))
            if candidate_action_type not in action_types:
                continue
            if not allow_action_type_change and candidate_action_type != baseline_action_type:
                continue
            if not candidate_target:
                continue
            if candidate_action_type == baseline_action_type and candidate_target == baseline_target:
                continue
            if candidate_label == baseline_label or candidate_target in seen_targets:
                continue
            seen_targets.add(candidate_target)
            slot_candidates += 1
            if max_candidates_per_slot > 0 and slot_candidates > max_candidates_per_slot:
                break
            candidate_score = _float(candidate.get("score"), default="")
            rows.append(
                _candidate_row(
                    label=label,
                    run_label=run_label,
                    run_dir=run_dir,
                    source=top_actions_field,
                    action_row=action_row,
                    baseline=baseline,
                    baseline_action_label=baseline_label,
                    baseline_action_type=baseline_action_type,
                    baseline_target=baseline_target,
                    baseline_rank=baseline_rank,
                    baseline_score=baseline_score,
                    candidate=candidate,
                    candidate_action_label=candidate_label,
                    candidate_action_type=candidate_action_type,
                    candidate_target=candidate_target,
                    candidate_rank=rank,
                    candidate_score=candidate_score,
                )
            )
    return sorted(rows, key=_candidate_sort_key)


def _candidate_row(
    *,
    label: str,
    run_label: str,
    run_dir: Path,
    source: str,
    action_row: dict[str, Any],
    baseline: dict[str, Any],
    baseline_action_label: str,
    baseline_action_type: str,
    baseline_target: str,
    baseline_rank: int | str,
    baseline_score: float | str,
    candidate: dict[str, Any],
    candidate_action_label: str,
    candidate_action_type: str,
    candidate_target: str,
    candidate_rank: int,
    candidate_score: float | str,
) -> dict[str, Any]:
    baseline_intent = str(action_row.get("selected_intent") or action_row.get("intent") or _intent_for_action_type(baseline_action_type))
    candidate_intent = _intent_for_action_type(candidate_action_type)
    score_delta = "" if baseline_score == "" or candidate_score == "" else float(candidate_score) - float(baseline_score)
    slot_key = "|".join(
        [
            run_label,
            str(action_row.get("episode", "")),
            str(action_row.get("step", "")),
            str(action_row.get("agent", "")),
            str(baseline.get("index", "")),
        ]
    )
    return {
        "label": label,
        "run_label": run_label,
        "run_id": run_dir.name,
        "source_run": str(run_dir),
        "episode": action_row.get("episode", ""),
        "step": action_row.get("step", ""),
        "agent": action_row.get("agent", ""),
        "baseline_intent": baseline_intent,
        "candidate_intent": candidate_intent,
        "same_intent": int(baseline_intent == candidate_intent),
        "baseline_action_type": baseline_action_type,
        "candidate_action_type": candidate_action_type,
        "baseline_action_label": baseline_action_label,
        "candidate_action_label": candidate_action_label,
        "baseline_target": baseline_target,
        "candidate_target": candidate_target,
        "baseline_action_index": baseline.get("index", ""),
        "candidate_action_index": candidate.get("index", ""),
        "candidate_target_in_baseline_adjusted_topk": 1,
        "allow_action_type_change": int(baseline_action_type != candidate_action_type),
        "candidate_target_baseline_adjusted_rank": candidate_rank,
        "baseline_selected_adjusted_rank": baseline_rank,
        "baseline_selected_adjusted_score": baseline_score,
        "candidate_target_baseline_adjusted_score": candidate_score,
        "candidate_minus_baseline_adjusted_score": score_delta,
        "candidate_rank": candidate_rank,
        "candidate_rank_bucket": _rank_bucket(candidate_rank),
        "score_delta_bucket": _score_delta_bucket(score_delta),
        "baseline_target_role": _target_role(baseline_target),
        "candidate_target_role": _target_role(candidate_target),
        "target_role_transition": f"{_target_role(baseline_target)}->{_target_role(candidate_target)}",
        "baseline_target_subnet": _target_subnet(baseline_target),
        "candidate_target_subnet": _target_subnet(candidate_target),
        "same_target_subnet": int(_target_subnet(baseline_target) == _target_subnet(candidate_target)),
        "top_actions_field": source,
        "slot_key": slot_key,
        "episode_return_delta": "",
        "replacement_cost_label": "policy_candidate_unverified",
        "replacement_attribution_confidence": "policy_specific_candidate_slate",
        "candidate_source": source,
        "target_mode": "single_policy_candidate",
        "ranker_policy": "policy_candidate_slate",
        "ranker_signature": f"{source}:{baseline_action_type}->{candidate_action_type}",
        "selected": 0,
    }


def _replacement_row(row: dict[str, Any]) -> dict[str, Any]:
    fields = [
        "label",
        "episode",
        "step",
        "agent",
        "baseline_intent",
        "candidate_intent",
        "same_intent",
        "baseline_action_type",
        "candidate_action_type",
        "baseline_action_label",
        "candidate_action_label",
        "baseline_target",
        "candidate_target",
        "candidate_target_in_baseline_adjusted_topk",
        "allow_action_type_change",
        "candidate_target_baseline_adjusted_rank",
        "baseline_selected_adjusted_rank",
        "baseline_selected_adjusted_score",
        "candidate_target_baseline_adjusted_score",
        "candidate_minus_baseline_adjusted_score",
        "episode_return_delta",
        "replacement_cost_label",
        "replacement_attribution_confidence",
        "target_mode",
        "ranker_policy",
        "ranker_signature",
        "candidate_source",
        "candidate_action_index",
        "candidate_rank",
        "candidate_rank_bucket",
        "score_delta_bucket",
        "target_role_transition",
        "same_target_subnet",
        "run_label",
        "source_run",
        "slot_key",
    ]
    return {field: row.get(field, "") for field in fields}


def _select_run_rows(rows: list[dict[str, Any]], *, max_rows_per_run: int | None) -> list[dict[str, Any]]:
    if max_rows_per_run is None or max_rows_per_run <= 0:
        return list(rows)
    return list(rows[:max_rows_per_run])


def _summary_row(
    label: str,
    run_label: str,
    candidate_rows: list[dict[str, Any]],
    selected_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    selected = selected_rows
    action_types = Counter(str(row.get("baseline_action_type", "")) for row in candidate_rows)
    selected_action_types = Counter(str(row.get("baseline_action_type", "")) for row in selected)
    candidate_action_types = Counter(str(row.get("candidate_action_type", "")) for row in candidate_rows)
    selected_candidate_action_types = Counter(str(row.get("candidate_action_type", "")) for row in selected)
    profiles = Counter(
        "|".join(
            [
                str(row.get("agent", "")),
                str(row.get("baseline_action_type", "")),
                str(row.get("baseline_target_role", "")),
                str(row.get("candidate_target_role", "")),
                str(row.get("same_target_subnet", "")),
            ]
        )
        for row in selected
    )
    return {
        "label": label,
        "run_label": run_label,
        "candidate_rows": len(candidate_rows),
        "selected_rows": len(selected),
        "candidate_slots": len({str(row.get("slot_key", "")) for row in candidate_rows}),
        "selected_slots": len({str(row.get("slot_key", "")) for row in selected}),
        "candidate_action_types": _top_counts(action_types, len(candidate_rows)),
        "selected_action_types": _top_counts(selected_action_types, len(selected)),
        "candidate_target_action_types": _top_counts(candidate_action_types, len(candidate_rows)),
        "selected_target_action_types": _top_counts(selected_candidate_action_types, len(selected)),
        "top_selected_profiles": _top_counts(profiles, len(selected)),
        "mean_selected_score_delta": _mean(
            [
                float(row["candidate_minus_baseline_adjusted_score"])
                for row in selected
                if row.get("candidate_minus_baseline_adjusted_score") != ""
            ]
        ),
        "reading": _reading(candidate_rows, selected),
    }


def _reading(candidate_rows: list[dict[str, Any]], selected_rows: list[dict[str, Any]]) -> str:
    if not candidate_rows:
        return "no_policy_candidate_rows"
    if not selected_rows:
        return "no_selected_policy_candidates"
    if any(int(row.get("allow_action_type_change", 0) or 0) for row in selected_rows):
        return "policy_action_replay_candidate"
    if any(str(row.get("candidate_action_type", "")) == "DeployDecoy" for row in selected_rows):
        return "policy_target_replay_candidate"
    return "policy_investigate_replay_candidate"


def _action(row: dict[str, Any]) -> dict[str, Any]:
    action = row.get("final_action") or row.get("executed_action") or row.get("selected_action") or {}
    return action if isinstance(action, dict) else {}


def _find_action_rank_score(
    actions: list[Any],
    label: str,
    action_type: str,
    target: str,
) -> tuple[int | str, float | str]:
    for rank, action in enumerate(actions, start=1):
        if not isinstance(action, dict):
            continue
        candidate_label = str(action.get("label") or "")
        candidate_type = str(action.get("action_type") or "")
        candidate_target = str(action.get("target_entity") or "")
        if candidate_label == label or (candidate_type == action_type and candidate_target == target):
            return rank, _float(action.get("score"), default="")
    return "", ""


def _candidate_sort_key(row: dict[str, Any]) -> tuple[str, int, int, str, float, float, str]:
    return (
        str(row.get("run_label", "")),
        int(_float(row.get("episode", ""), 1_000_000)),
        int(_float(row.get("step", ""), 1_000_000)),
        str(row.get("agent", "")),
        _float(row.get("candidate_rank", ""), 1_000_000.0),
        -_float(row.get("candidate_target_baseline_adjusted_score", ""), -1_000_000.0),
        str(row.get("candidate_action_label", "")),
    )


def _row_key(row: dict[str, Any]) -> tuple[str, str, str, str, str, str]:
    return (
        str(row.get("run_label", "")),
        str(row.get("episode", "")),
        str(row.get("step", "")),
        str(row.get("agent", "")),
        str(row.get("baseline_action_index", "")),
        str(row.get("candidate_action_index", "")),
    )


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


def _target_role(target: str) -> str:
    if "server_host" in target:
        return "server_host"
    if "user_host" in target:
        return "user_host"
    if "->" in target:
        return "traffic_relation"
    if target:
        return "other"
    return ""


def _target_subnet(target: str) -> str:
    if "->" in target:
        return target
    marker = "_subnet_"
    if marker not in target:
        return ""
    return target.split(marker, 1)[0] + "_subnet"


def _rank_bucket(rank: int) -> str:
    if rank <= 1:
        return "rank_1"
    if rank <= 3:
        return "rank_2_3"
    if rank <= 5:
        return "rank_4_5"
    return "rank_6_plus"


def _score_delta_bucket(value: float | str) -> str:
    if value == "":
        return ""
    delta = float(value)
    if delta >= 0.0:
        return "score_ge_0"
    if delta >= -0.05:
        return "score_minus_0_05_to_0"
    if delta >= -0.10:
        return "score_minus_0_10_to_0_05"
    if delta >= -0.25:
        return "score_minus_0_25_to_0_10"
    return "score_below_minus_0_25"


def _float(value: Any, default: float | str = 0.0) -> float | str:
    try:
        if value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _mean(values: list[float]) -> float:
    return 0.0 if not values else sum(values) / len(values)


def _top_counts(counter: Counter[str], total: int, limit: int = 5) -> str:
    if total <= 0:
        return ""
    return ";".join(f"{key}:{count}/{total}" for key, count in counter.most_common(limit))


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
        "# Policy Candidate Replacement Builder",
        "",
        "This builder exports same-action-type target alternatives from a policy top-k slate for single-intervention replay.",
        "",
        "## Config",
        "",
        f"- baselines: `{'; '.join(item['label'] for item in config['baselines'])}`",
        f"- action types: `{';'.join(config['action_types'])}`",
        f"- top actions field: `{config['top_actions_field']}`",
        f"- candidate rank max: `{config['candidate_rank_max']}`",
        f"- max candidates per slot: `{config['max_candidates_per_slot']}`",
        f"- max rows per run: `{config['max_rows_per_run']}`",
        "",
        "## Overall",
        "",
        f"- candidate rows: `{overall.get('candidate_rows', 0)}`",
        f"- selected rows: `{overall.get('selected_rows', 0)}`",
        f"- selected action types: `{overall.get('selected_action_types', '')}`",
        f"- mean selected score delta: `{overall.get('mean_selected_score_delta', 0.0):.6f}`",
        f"- reading: `{overall.get('reading', '')}`",
        "",
        "## Runs",
        "",
    ]
    for row in run_summary:
        lines.append(
            "- "
            f"{row['run_label']}: candidates `{row['candidate_rows']}`, selected `{row['selected_rows']}`, "
            f"types `{row['selected_action_types']}`, reading `{row['reading']}`"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
