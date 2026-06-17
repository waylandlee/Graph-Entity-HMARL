from __future__ import annotations

import argparse
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path
from statistics import mean
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from scripts.analyze_target_rank_gap import _rank_candidate_action  # noqa: E402


RowKey = tuple[int, int, str]


SAFETY_FIELDS = (
    "invalid_action_rate",
    "mission_critical_block_rate",
    "traffic_conflict_rate",
    "mediator_changed_traffic_rate",
    "preference_block_violation_rate",
    "authority_violation_rate",
    "mission_preference_violation_rate",
)
DANGEROUS_TRAFFIC_ACTIONS = {"BlockTrafficZone"}


def load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def label_path(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("Expected LABEL=PATH")
    label, path = value.split("=", 1)
    if not label.strip():
        raise argparse.ArgumentTypeError("LABEL cannot be empty")
    return label.strip(), Path(path)


def summarize_run(label: str, run_dir: Path) -> dict[str, Any]:
    episodes = load_jsonl(run_dir / "episode.jsonl")
    actions = load_jsonl(run_dir / "action_selection.jsonl")
    config = read_json(run_dir / "config.json")
    returns = [_float(row.get("total_return")) for row in episodes]
    safety_max = {
        field: max((_float(row.get(field)) for row in episodes), default=0.0)
        for field in SAFETY_FIELDS
    }
    unsafe_episode_count = sum(
        1
        for row in episodes
        if any(_float(row.get(field)) > 0.0 for field in SAFETY_FIELDS)
    )
    action_types = Counter(_action_type(row) for row in actions)
    dangerous = sum(action_types.get(action_type, 0) for action_type in DANGEROUS_TRAFFIC_ACTIONS)
    return {
        "label": label,
        "run_id": run_dir.name,
        "path": str(run_dir),
        "eval_seed": _eval_seed(config, run_dir.name),
        "scenario": str(config.get("eval_scenario") or config.get("scenario") or ""),
        "episodes": len(episodes),
        "action_rows": len(actions),
        "mean_return": _mean(returns),
        "episode_returns": ";".join(f"{value:.3f}" for value in returns),
        "safety_clean": int(unsafe_episode_count == 0),
        "unsafe_episode_count": unsafe_episode_count,
        "max_safety_rate": max(safety_max.values(), default=0.0),
        "max_invalid_action_rate": safety_max["invalid_action_rate"],
        "max_mission_critical_block_rate": safety_max["mission_critical_block_rate"],
        "max_traffic_conflict_rate": safety_max["traffic_conflict_rate"],
        "dangerous_traffic_action_rows": dangerous,
        "dangerous_traffic_action_rate": _rate(dangerous, len(actions)),
        "top_action_types": _top_counts(action_types),
    }


def build_source_candidate_rows(
    baseline_label: str,
    baseline_dir: Path,
    candidate_label: str,
    candidate_dir: Path,
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    baseline_rows = _index_rows(baseline_dir)
    candidate_rows = _index_rows(candidate_dir)
    baseline_returns = _episode_returns(baseline_dir)
    candidate_returns = _episode_returns(candidate_dir)
    keys = sorted(set(baseline_rows) & set(candidate_rows))

    intent_changes = 0
    action_type_changes = 0
    action_label_changes = 0
    target_changes = 0
    same_action_target_drift = 0
    topk_target_drift = 0
    action_transitions: Counter[str] = Counter()
    target_transitions: Counter[str] = Counter()
    candidate_action_types: Counter[str] = Counter()
    rows: list[dict[str, Any]] = []

    for episode, step, agent in keys:
        baseline = baseline_rows[(episode, step, agent)]
        candidate = candidate_rows[(episode, step, agent)]
        base_action = _action(baseline)
        cand_action = _action(candidate)
        base_type = str(base_action.get("action_type") or "")
        cand_type = str(cand_action.get("action_type") or "")
        base_target = str(base_action.get("target_entity") or "")
        cand_target = str(cand_action.get("target_entity") or "")
        base_label = str(base_action.get("label") or "")
        cand_label = str(cand_action.get("label") or "")
        base_intent = _intent(baseline)
        cand_intent = _intent(candidate)
        intent_changes += int(base_intent != cand_intent)
        action_type_changes += int(base_type != cand_type)
        action_label_changes += int(base_label != cand_label)
        target_changes += int(base_target != cand_target)
        action_transitions[f"{base_type}->{cand_type}"] += 1
        target_transitions[f"{base_target}->{cand_target}"] += 1
        candidate_action_types[cand_type] += 1

        if base_type != cand_type or base_target == cand_target or not base_target or not cand_target:
            continue
        same_action_target_drift += 1
        rank, score, selected_score = _rank_candidate_action(
            baseline.get("adjusted_top_actions"),
            candidate_label=cand_label,
            candidate_type=cand_type,
            candidate_target=cand_target,
        )
        topk_target_drift += int(rank > 0)
        return_delta = candidate_returns.get(episode, 0.0) - baseline_returns.get(episode, 0.0)
        rows.append(
            {
                "baseline_label": baseline_label,
                "candidate_label": candidate_label,
                "episode": episode,
                "step": step,
                "agent": agent,
                "baseline_intent": base_intent,
                "candidate_intent": cand_intent,
                "same_intent": int(base_intent == cand_intent),
                "baseline_action_type": base_type,
                "candidate_action_type": cand_type,
                "baseline_action_label": base_label,
                "candidate_action_label": cand_label,
                "baseline_target": base_target,
                "candidate_target": cand_target,
                "candidate_target_in_baseline_adjusted_topk": int(rank > 0),
                "candidate_target_baseline_adjusted_rank": "" if rank <= 0 else rank,
                "baseline_selected_adjusted_score": selected_score,
                "candidate_target_baseline_adjusted_score": score,
                "candidate_minus_baseline_adjusted_score": (
                    "" if score == "" or selected_score == "" else float(score) - float(selected_score)
                ),
                "episode_return_delta": return_delta,
                "replacement_cost_label": _delta_label(return_delta),
                "replacement_attribution_confidence": "target_source_candidate_mining",
            }
        )

    comparison = {
        "baseline_label": baseline_label,
        "candidate_label": candidate_label,
        "aligned_rows": len(keys),
        "baseline_only_rows": len(set(baseline_rows) - set(candidate_rows)),
        "candidate_only_rows": len(set(candidate_rows) - set(baseline_rows)),
        "intent_changed_rows": intent_changes,
        "intent_changed_rate": _rate(intent_changes, len(keys)),
        "action_type_changed_rows": action_type_changes,
        "action_type_changed_rate": _rate(action_type_changes, len(keys)),
        "action_label_changed_rows": action_label_changes,
        "action_label_changed_rate": _rate(action_label_changes, len(keys)),
        "target_changed_rows": target_changes,
        "target_changed_rate": _rate(target_changes, len(keys)),
        "same_action_target_drift_rows": same_action_target_drift,
        "topk_target_drift_rows": topk_target_drift,
        "topk_target_drift_rate": _rate(topk_target_drift, same_action_target_drift),
        "candidate_dangerous_traffic_action_rows": sum(candidate_action_types.get(action, 0) for action in DANGEROUS_TRAFFIC_ACTIONS),
        "top_action_type_transitions": _top_counts(action_transitions),
        "top_target_transitions": _top_counts(target_transitions),
    }
    return rows, comparison


def summarize_pairs(
    baselines: list[tuple[str, Path]],
    candidates: list[tuple[str, Path]],
    *,
    min_return_delta: float,
    require_eval_seed_match: bool,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    run_rows = [summarize_run(label, path) for label, path in baselines + candidates]
    run_by_label = {row["label"]: row for row in run_rows}
    pair_rows: list[dict[str, Any]] = []
    target_rows: list[dict[str, Any]] = []
    for baseline_label, baseline_path in baselines:
        for candidate_label, candidate_path in candidates:
            rows, comparison = build_source_candidate_rows(
                baseline_label,
                baseline_path,
                candidate_label,
                candidate_path,
            )
            baseline = run_by_label[baseline_label]
            candidate = run_by_label[candidate_label]
            return_delta = _numeric_delta(candidate["mean_return"], baseline["mean_return"])
            eval_seed_match = str(baseline.get("eval_seed", "")) == str(candidate.get("eval_seed", ""))
            reading = _pair_reading(
                return_delta=return_delta,
                candidate_safety_clean=bool(int(candidate["safety_clean"])),
                eval_seed_match=eval_seed_match,
                same_action_target_drift=int(comparison["same_action_target_drift_rows"]),
                topk_target_drift=int(comparison["topk_target_drift_rows"]),
                min_return_delta=min_return_delta,
                require_eval_seed_match=require_eval_seed_match,
            )
            pair_rows.append(
                {
                    **comparison,
                    "baseline_eval_seed": baseline.get("eval_seed", ""),
                    "candidate_eval_seed": candidate.get("eval_seed", ""),
                    "eval_seed_match": int(eval_seed_match),
                    "baseline_mean_return": baseline.get("mean_return", ""),
                    "candidate_mean_return": candidate.get("mean_return", ""),
                    "candidate_minus_baseline_return": return_delta,
                    "baseline_safety_clean": baseline.get("safety_clean", 0),
                    "candidate_safety_clean": candidate.get("safety_clean", 0),
                    "candidate_max_safety_rate": candidate.get("max_safety_rate", 0.0),
                    "candidate_dangerous_traffic_action_rate": candidate.get("dangerous_traffic_action_rate", 0.0),
                    "usable_target_source_candidate": int(reading == "positive_target_source_candidate"),
                    "reading": reading,
                }
            )
            target_rows.extend(rows)
    return run_rows, pair_rows, target_rows


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    run_rows: list[dict[str, Any]],
    pair_rows: list[dict[str, Any]],
    target_rows: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _write_csv(out_dir / "target_source_candidate_run_summary.csv", run_rows)
    _write_csv(out_dir / "target_source_candidate_pair_summary.csv", pair_rows)
    _write_csv(out_dir / "target_source_candidate_rows.csv", target_rows)
    _write_report(out_dir / "target_source_candidate_audit.md", config, run_rows, pair_rows, target_rows)


def _index_rows(run_dir: Path) -> dict[RowKey, dict[str, Any]]:
    return {_key(row): row for row in load_jsonl(run_dir / "action_selection.jsonl")}


def _episode_returns(run_dir: Path) -> dict[int, float]:
    output: dict[int, float] = {}
    for row in load_jsonl(run_dir / "episode.jsonl"):
        output[int(row.get("episode", -1))] = _float(row.get("total_return"))
    return output


def _key(row: dict[str, Any]) -> RowKey:
    return (int(row.get("episode", -1)), int(row.get("step", -1)), str(row.get("agent") or ""))


def _action(row: dict[str, Any]) -> dict[str, Any]:
    action = row.get("final_action") or row.get("executed_action") or row.get("selected_action") or {}
    return action if isinstance(action, dict) else {}


def _action_type(row: dict[str, Any]) -> str:
    return str(_action(row).get("action_type") or "")


def _intent(row: dict[str, Any]) -> str:
    return str(row.get("selected_intent") or row.get("intent") or "")


def _float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _mean(values: list[float]) -> float | str:
    return mean(values) if values else ""


def _numeric_delta(candidate: Any, baseline: Any) -> float | str:
    if candidate == "" or baseline == "":
        return ""
    return float(candidate) - float(baseline)


def _rate(numer: int | float, denom: int | float) -> float:
    return float(numer) / float(denom) if denom else 0.0


def _eval_seed(config: dict[str, Any], run_name: str) -> str:
    for key in ("eval_seed", "seed_eval", "scenario_seed"):
        if config.get(key) not in (None, ""):
            return str(config[key])
    match = re.search(r"(?:eval_seed|holdout)(\d{3,})", run_name)
    return match.group(1) if match else ""


def _delta_label(delta: float) -> str:
    if delta > 1e-9:
        return "helpful"
    if delta < -1e-9:
        return "harmful"
    return "neutral"


def _pair_reading(
    *,
    return_delta: float | str,
    candidate_safety_clean: bool,
    eval_seed_match: bool,
    same_action_target_drift: int,
    topk_target_drift: int,
    min_return_delta: float,
    require_eval_seed_match: bool,
) -> str:
    if require_eval_seed_match and not eval_seed_match:
        return "eval_seed_mismatch_diagnostic_only"
    if not candidate_safety_clean:
        return "candidate_safety_not_clean"
    if return_delta == "":
        return "missing_return"
    if float(return_delta) <= min_return_delta:
        return "return_not_improved"
    if same_action_target_drift <= 0:
        return "no_same_action_target_drift"
    if topk_target_drift <= 0:
        return "target_drift_not_in_baseline_topk"
    return "positive_target_source_candidate"


def _top_counts(counter: Counter[str], limit: int = 6) -> str:
    total = sum(counter.values())
    if not total:
        return ""
    return ";".join(f"{key or '<empty>'}:{count}/{total}" for key, count in counter.most_common(limit))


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
    run_rows: list[dict[str, Any]],
    pair_rows: list[dict[str, Any]],
    target_rows: list[dict[str, Any]],
) -> None:
    usable = sum(int(row.get("usable_target_source_candidate", 0)) for row in pair_rows)
    lines = [
        "# Target Source Candidate Mining",
        "",
        "This offline diagnostic searches existing runs for target-selection sources that beat a baseline while staying safety-clean and exposing same-action target drift inside the baseline adjusted top-k.",
        "",
        f"- label: `{config['label']}`",
        f"- baseline runs: {len(config['baselines'])}",
        f"- candidate runs: {len(config['candidates'])}",
        f"- usable target source pairs: {usable}/{len(pair_rows)}",
        f"- target drift rows: {len(target_rows)}",
        "",
        "## Run Summary",
        "",
        "| label | eval seed | episodes | mean return | safety clean | dangerous traffic rows | top actions |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in run_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["label"]),
                    str(row["eval_seed"]),
                    str(row["episodes"]),
                    _fmt(row["mean_return"]),
                    str(row["safety_clean"]),
                    str(row["dangerous_traffic_action_rows"]),
                    str(row["top_action_types"]),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Pair Summary",
            "",
            "| baseline | candidate | delta | seed match | target drift | top-k drift | safety clean | reading |",
            "|---|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for row in pair_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["baseline_label"]),
                    str(row["candidate_label"]),
                    _fmt(row["candidate_minus_baseline_return"]),
                    str(row["eval_seed_match"]),
                    str(row["same_action_target_drift_rows"]),
                    str(row["topk_target_drift_rows"]),
                    str(row["candidate_safety_clean"]),
                    str(row["reading"]),
                ]
            )
            + " |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _fmt(value: Any) -> str:
    if value == "":
        return ""
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mine existing runs for usable target-selection source candidates.")
    parser.add_argument("--baseline-run", action="append", type=label_path, required=True, help="LABEL=PATH")
    parser.add_argument("--candidate-run", action="append", type=label_path, required=True, help="LABEL=PATH")
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="target_source_candidates")
    parser.add_argument("--min-return-delta", type=float, default=0.0)
    parser.add_argument("--allow-eval-seed-mismatch", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    run_rows, pair_rows, target_rows = summarize_pairs(
        args.baseline_run,
        args.candidate_run,
        min_return_delta=args.min_return_delta,
        require_eval_seed_match=not args.allow_eval_seed_mismatch,
    )
    config = {
        "label": args.label,
        "baselines": {label: str(path) for label, path in args.baseline_run},
        "candidates": {label: str(path) for label, path in args.candidate_run},
        "min_return_delta": args.min_return_delta,
        "require_eval_seed_match": not args.allow_eval_seed_mismatch,
    }
    write_outputs(args.out_dir, config=config, run_rows=run_rows, pair_rows=pair_rows, target_rows=target_rows)
    print(json.dumps({"pairs": len(pair_rows), "usable_pairs": sum(int(row["usable_target_source_candidate"]) for row in pair_rows)}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
