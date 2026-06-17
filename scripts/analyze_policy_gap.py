from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


RowKey = tuple[int, int, str]


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    if not path.exists():
        return rows
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _float(value: Any, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _label_path(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("Expected LABEL=PATH")
    label, path = value.split("=", 1)
    if not label:
        raise argparse.ArgumentTypeError("LABEL cannot be empty")
    return label, Path(path)


def _action(row: dict[str, Any]) -> dict[str, Any]:
    action = row.get("final_action") or row.get("executed_action") or row.get("selected_action") or {}
    return action if isinstance(action, dict) else {}


def _action_type(row: dict[str, Any]) -> str:
    return str(_action(row).get("action_type") or "")


def _action_label(row: dict[str, Any]) -> str:
    return str(_action(row).get("label") or "")


def _target(row: dict[str, Any]) -> str:
    return str(_action(row).get("target_entity") or "")


def _intent(row: dict[str, Any]) -> str:
    return str(row.get("selected_intent") or row.get("intent") or "")


def _key(row: dict[str, Any]) -> RowKey:
    return (int(row.get("episode", -1)), int(row.get("step", -1)), str(row.get("agent") or ""))


def _top_items(counter: Counter[str], total: int | None = None, limit: int = 6) -> str:
    denom = total if total is not None else sum(counter.values())
    if not denom:
        return ""
    items = []
    for key, count in counter.most_common(limit):
        label = key if key else "<empty>"
        items.append(f"{label}:{count}/{denom}")
    return ";".join(items)


def _mean(values: list[float]) -> float | str:
    return mean(values) if values else ""


def _summarize_run(label: str, run_dir: Path) -> dict[str, Any]:
    action_rows = _load_jsonl(run_dir / "action_selection.jsonl")
    episode_rows = _load_jsonl(run_dir / "episode.jsonl")
    config = _read_json(run_dir / "config.json")
    action_types = Counter(_action_type(row) for row in action_rows)
    action_labels = Counter(_action_label(row) for row in action_rows)
    targets = Counter(_target(row) for row in action_rows)
    intents = Counter(_intent(row) for row in action_rows)
    returns = [_float(row.get("total_return")) for row in episode_rows]
    return {
        "label": label,
        "run_id": run_dir.name,
        "scenario": config.get("eval_scenario", ""),
        "eval_seed": config.get("eval_seed", ""),
        "rows": len(action_rows),
        "episodes": len(episode_rows),
        "mean_return": _mean(returns),
        "episode_returns": ";".join(f"{value:.3f}" for value in returns),
        "action_types": _top_items(action_types),
        "intents": _top_items(intents),
        "targets": _top_items(targets),
        "top_action_labels": _top_items(action_labels),
    }


def _agent_rows(label: str, run_dir: Path) -> list[dict[str, Any]]:
    action_rows = _load_jsonl(run_dir / "action_selection.jsonl")
    episode_rows = _load_jsonl(run_dir / "episode.jsonl")
    by_agent: dict[str, list[dict[str, Any]]] = defaultdict(list)
    agent_returns: dict[str, list[float]] = defaultdict(list)
    for row in action_rows:
        by_agent[str(row.get("agent") or "")].append(row)
    for row in episode_rows:
        per_agent_return = row.get("per_agent_return")
        if isinstance(per_agent_return, dict):
            for agent, value in per_agent_return.items():
                agent_returns[str(agent)].append(_float(value))

    output = []
    for agent, rows in sorted(by_agent.items()):
        action_types = Counter(_action_type(row) for row in rows)
        intents = Counter(_intent(row) for row in rows)
        targets = Counter(_target(row) for row in rows)
        output.append(
            {
                "label": label,
                "agent": agent,
                "rows": len(rows),
                "mean_agent_return": _mean(agent_returns.get(agent, [])),
                "action_types": _top_items(action_types),
                "intents": _top_items(intents),
                "targets": _top_items(targets),
                "unique_targets": len([key for key in targets if key]),
            }
        )
    return output


def _index_rows(run_dir: Path) -> dict[RowKey, dict[str, Any]]:
    return {_key(row): row for row in _load_jsonl(run_dir / "action_selection.jsonl")}


def _compare_runs(
    baseline_label: str,
    baseline_dir: Path,
    candidate_label: str,
    candidate_dir: Path,
) -> tuple[dict[str, Any], list[dict[str, Any]]]:
    baseline_rows = _index_rows(baseline_dir)
    candidate_rows = _index_rows(candidate_dir)
    keys = sorted(set(baseline_rows) & set(candidate_rows))
    intent_changes = 0
    action_type_changes = 0
    action_label_changes = 0
    target_changes = 0
    action_transitions: Counter[str] = Counter()
    intent_transitions: Counter[str] = Counter()
    target_transitions: Counter[str] = Counter()
    agent_action_transitions: Counter[str] = Counter()
    agent_target_transitions: Counter[str] = Counter()
    pair_rows: list[dict[str, Any]] = []
    for episode, step, agent in keys:
        base = baseline_rows[(episode, step, agent)]
        cand = candidate_rows[(episode, step, agent)]
        base_intent = _intent(base)
        cand_intent = _intent(cand)
        base_type = _action_type(base)
        cand_type = _action_type(cand)
        base_label = _action_label(base)
        cand_label = _action_label(cand)
        base_target = _target(base)
        cand_target = _target(cand)
        intent_changed = base_intent != cand_intent
        action_type_changed = base_type != cand_type
        action_label_changed = base_label != cand_label
        target_changed = base_target != cand_target
        intent_changes += int(intent_changed)
        action_type_changes += int(action_type_changed)
        action_label_changes += int(action_label_changed)
        target_changes += int(target_changed)
        action_transitions[f"{base_type}->{cand_type}"] += 1
        intent_transitions[f"{base_intent}->{cand_intent}"] += 1
        target_transitions[f"{base_target}->{cand_target}"] += 1
        agent_action_transitions[f"{agent}:{base_type}->{cand_type}"] += 1
        agent_target_transitions[f"{agent}:{base_target}->{cand_target}"] += 1
        pair_rows.append(
            {
                "candidate": candidate_label,
                "episode": episode,
                "step": step,
                "agent": agent,
                "baseline_intent": base_intent,
                "candidate_intent": cand_intent,
                "intent_changed": int(intent_changed),
                "baseline_action_type": base_type,
                "candidate_action_type": cand_type,
                "action_type_changed": int(action_type_changed),
                "baseline_target": base_target,
                "candidate_target": cand_target,
                "target_changed": int(target_changed),
                "baseline_action_label": base_label,
                "candidate_action_label": cand_label,
                "action_label_changed": int(action_label_changed),
            }
        )
    total = len(keys)
    baseline_returns = [_float(row.get("total_return")) for row in _load_jsonl(baseline_dir / "episode.jsonl")]
    candidate_returns = [_float(row.get("total_return")) for row in _load_jsonl(candidate_dir / "episode.jsonl")]
    base_mean = _mean(baseline_returns)
    cand_mean = _mean(candidate_returns)
    return_delta = cand_mean - base_mean if isinstance(base_mean, float) and isinstance(cand_mean, float) else ""
    summary = {
        "baseline": baseline_label,
        "candidate": candidate_label,
        "aligned_rows": total,
        "baseline_only_rows": len(set(baseline_rows) - set(candidate_rows)),
        "candidate_only_rows": len(set(candidate_rows) - set(baseline_rows)),
        "baseline_mean_return": base_mean,
        "candidate_mean_return": cand_mean,
        "candidate_minus_baseline_return": return_delta,
        "intent_changed_rate": intent_changes / total if total else 0.0,
        "action_type_changed_rate": action_type_changes / total if total else 0.0,
        "action_label_changed_rate": action_label_changes / total if total else 0.0,
        "target_changed_rate": target_changes / total if total else 0.0,
        "top_action_type_transitions": _top_items(action_transitions, total),
        "top_intent_transitions": _top_items(intent_transitions, total),
        "top_target_transitions": _top_items(target_transitions, total),
        "top_agent_action_transitions": _top_items(agent_action_transitions, total),
        "top_agent_target_transitions": _top_items(agent_target_transitions, total),
    }
    return summary, pair_rows


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _fmt(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def _write_markdown(
    path: Path,
    run_rows: list[dict[str, Any]],
    comparison_rows: list[dict[str, Any]],
    agent_rows: list[dict[str, Any]],
) -> None:
    lines = [
        "# Policy Gap Diagnostics",
        "",
        "## Runs",
        "",
        "| label | run_id | mean return | episode returns | action types | intents |",
        "|---|---|---:|---|---|---|",
    ]
    for row in run_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["label"]),
                    str(row["run_id"]),
                    _fmt(row["mean_return"]),
                    str(row["episode_returns"]),
                    str(row["action_types"]),
                    str(row["intents"]),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Pairwise Gaps",
            "",
            "| candidate | return delta | intent changed | action type changed | target changed | top action transitions | top target transitions |",
            "|---|---:|---:|---:|---:|---|---|",
        ]
    )
    for row in comparison_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["candidate"]),
                    _fmt(row["candidate_minus_baseline_return"]),
                    _fmt(row["intent_changed_rate"]),
                    _fmt(row["action_type_changed_rate"]),
                    _fmt(row["target_changed_rate"]),
                    str(row["top_action_type_transitions"]),
                    str(row["top_target_transitions"]),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Agent Roles",
            "",
            "| label | agent | mean return | action types | intents | targets |",
            "|---|---|---:|---|---|---|",
        ]
    )
    for row in agent_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["label"]),
                    str(row["agent"]),
                    _fmt(row["mean_agent_return"]),
                    str(row["action_types"]),
                    str(row["intents"]),
                    str(row["targets"]),
                ]
            )
            + " |"
        )
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare aligned action-selection logs between policy runs.")
    parser.add_argument("--baseline", required=True, type=_label_path, help="Baseline as LABEL=RUN_DIR.")
    parser.add_argument("--candidate", action="append", required=True, type=_label_path, help="Candidate as LABEL=RUN_DIR.")
    parser.add_argument("--out-dir", required=True)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    baseline_label, baseline_dir = args.baseline
    candidates: list[tuple[str, Path]] = args.candidate
    out_dir = Path(args.out_dir)
    if out_dir.exists() and not args.overwrite:
        raise SystemExit(f"Output directory already exists: {out_dir}")
    out_dir.mkdir(parents=True, exist_ok=True)

    run_rows = [_summarize_run(baseline_label, baseline_dir)]
    agent_rows = _agent_rows(baseline_label, baseline_dir)
    comparison_rows: list[dict[str, Any]] = []
    pair_rows: list[dict[str, Any]] = []
    for candidate_label, candidate_dir in candidates:
        run_rows.append(_summarize_run(candidate_label, candidate_dir))
        agent_rows.extend(_agent_rows(candidate_label, candidate_dir))
        summary, pairs = _compare_runs(baseline_label, baseline_dir, candidate_label, candidate_dir)
        comparison_rows.append(summary)
        pair_rows.extend(pairs)

    _write_csv(out_dir / "policy_gap_runs.csv", run_rows)
    _write_csv(out_dir / "policy_gap_agent_roles.csv", agent_rows)
    _write_csv(out_dir / "policy_gap_comparisons.csv", comparison_rows)
    _write_csv(out_dir / "policy_gap_pairs.csv", pair_rows)
    _write_markdown(out_dir / "policy_gap_diagnostics.md", run_rows, comparison_rows, agent_rows)
    print(
        json.dumps(
            {
                "baseline": baseline_label,
                "candidates": [label for label, _ in candidates],
                "run_rows": len(run_rows),
                "comparison_rows": len(comparison_rows),
                "pair_rows": len(pair_rows),
                "out_dir": str(out_dir),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
