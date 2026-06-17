from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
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


def _action(row: dict[str, Any]) -> dict[str, Any]:
    action = row.get("final_action") or row.get("executed_action") or row.get("selected_action") or {}
    return action if isinstance(action, dict) else {}


def _intent(row: dict[str, Any]) -> str:
    return str(row.get("selected_intent") or row.get("intent") or "")


def _key(row: dict[str, Any]) -> RowKey:
    return (int(row.get("episode", -1)), int(row.get("step", -1)), str(row.get("agent") or ""))


def _index_rows(run_dir: Path) -> dict[RowKey, dict[str, Any]]:
    return {_key(row): row for row in _load_jsonl(run_dir / "action_selection.jsonl")}


def _episode_returns(run_dir: Path) -> dict[int, float]:
    returns: dict[int, float] = {}
    for row in _load_jsonl(run_dir / "episode.jsonl"):
        returns[int(row.get("episode", -1))] = _float(row.get("total_return"))
    return returns


def build_target_rank_rows(
    baseline_dir: Path,
    candidate_dir: Path,
    *,
    label: str,
    same_action_type_only: bool = True,
    nonempty_target_only: bool = True,
) -> list[dict[str, Any]]:
    baseline_rows = _index_rows(baseline_dir)
    candidate_rows = _index_rows(candidate_dir)
    baseline_returns = _episode_returns(baseline_dir)
    candidate_returns = _episode_returns(candidate_dir)
    output: list[dict[str, Any]] = []
    for episode, step, agent in sorted(set(baseline_rows) & set(candidate_rows)):
        baseline = baseline_rows[(episode, step, agent)]
        candidate = candidate_rows[(episode, step, agent)]
        base_action = _action(baseline)
        cand_action = _action(candidate)
        base_type = str(base_action.get("action_type") or "")
        cand_type = str(cand_action.get("action_type") or "")
        base_target = str(base_action.get("target_entity") or "")
        cand_target = str(cand_action.get("target_entity") or "")
        if same_action_type_only and base_type != cand_type:
            continue
        if base_target == cand_target:
            continue
        if nonempty_target_only and (not base_target or not cand_target):
            continue
        rank, score, selected_score = _rank_candidate_action(
            baseline.get("adjusted_top_actions"),
            candidate_label=str(cand_action.get("label") or ""),
            candidate_type=cand_type,
            candidate_target=cand_target,
        )
        return_delta = candidate_returns.get(episode, 0.0) - baseline_returns.get(episode, 0.0)
        output.append(
            {
                "label": label,
                "episode": episode,
                "step": step,
                "agent": agent,
                "baseline_intent": _intent(baseline),
                "candidate_intent": _intent(candidate),
                "same_intent": int(_intent(baseline) == _intent(candidate)),
                "baseline_action_type": base_type,
                "candidate_action_type": cand_type,
                "baseline_action_label": str(base_action.get("label") or ""),
                "candidate_action_label": str(cand_action.get("label") or ""),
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
                "replacement_attribution_confidence": "target_oracle_probe",
            }
        )
    return output


def summarize_target_rank_rows(rows: list[dict[str, Any]], label: str) -> list[dict[str, Any]]:
    if not rows:
        return [
            {
                "label": label,
                "group": "overall",
                "rows": 0,
                "same_intent_rate": 0.0,
                "candidate_target_in_topk_rate": 0.0,
                "mean_candidate_target_rank": "",
                "mean_candidate_minus_baseline_score": "",
                "top_agent_target_replacements": "",
                "top_action_target_replacements": "",
                "reading": "no_target_drift_rows",
            }
        ]
    ranks = [int(row["candidate_target_baseline_adjusted_rank"]) for row in rows if row["candidate_target_baseline_adjusted_rank"] != ""]
    score_deltas = [
        float(row["candidate_minus_baseline_adjusted_score"])
        for row in rows
        if row["candidate_minus_baseline_adjusted_score"] != ""
    ]
    top_agent_targets = Counter(
        f"{row['agent']}:{row['baseline_target']}->{row['candidate_target']}" for row in rows
    )
    top_action_targets = Counter(
        f"{row['baseline_action_type']}:{row['baseline_target']}->{row['candidate_target']}" for row in rows
    )
    topk_rows = sum(int(row["candidate_target_in_baseline_adjusted_topk"]) for row in rows)
    same_intent_rows = sum(int(row["same_intent"]) for row in rows)
    return [
        {
            "label": label,
            "group": "overall",
            "rows": len(rows),
            "same_intent_rate": same_intent_rows / len(rows),
            "candidate_target_in_topk_rate": topk_rows / len(rows),
            "mean_candidate_target_rank": mean(ranks) if ranks else "",
            "mean_candidate_minus_baseline_score": mean(score_deltas) if score_deltas else "",
            "top_agent_target_replacements": _top_items(top_agent_targets, len(rows)),
            "top_action_target_replacements": _top_items(top_action_targets, len(rows)),
            "reading": _reading(rows, topk_rows),
        }
    ]


def write_outputs(out_dir: Path, *, config: dict[str, Any], rows: list[dict[str, Any]], summary: list[dict[str, Any]]) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True), encoding="utf-8")
    _write_csv(out_dir / "target_rank_rows.csv", rows)
    _write_csv(out_dir / "target_replacement_rows.csv", rows)
    _write_csv(out_dir / "target_rank_summary.csv", summary)
    _write_report(out_dir / "target_rank_audit.md", config, summary, rows)


def _rank_candidate_action(
    top_actions: Any,
    *,
    candidate_label: str,
    candidate_type: str,
    candidate_target: str,
) -> tuple[int, float | str, float | str]:
    if not isinstance(top_actions, list) or not top_actions:
        return 0, "", ""
    selected_score: float | str = _float(top_actions[0].get("score", ""), default=float("nan"))
    if selected_score != selected_score:
        selected_score = ""
    for index, item in enumerate(top_actions, start=1):
        label = str(item.get("label") or "")
        action_type = str(item.get("action_type") or "")
        target = str(item.get("target_entity") or "")
        if label == candidate_label or (action_type == candidate_type and target == candidate_target):
            return index, _float(item.get("score")), selected_score
    return 0, "", selected_score


def _delta_label(delta: float) -> str:
    if delta > 1e-9:
        return "helpful"
    if delta < -1e-9:
        return "harmful"
    return "neutral"


def _reading(rows: list[dict[str, Any]], topk_rows: int) -> str:
    if not rows:
        return "no_target_drift_rows"
    topk_rate = topk_rows / len(rows)
    if topk_rate >= 0.5:
        return "target_drift_near_topk_candidate"
    return "target_drift_not_explained_by_logged_topk"


def _top_items(counter: Counter[str], total: int, limit: int = 6) -> str:
    if total <= 0:
        return ""
    return ";".join(f"{key}:{count}/{total}" for key, count in counter.most_common(limit))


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
    summary: list[dict[str, Any]],
    rows: list[dict[str, Any]],
) -> None:
    lines = [
        "# Target Rank Gap Audit",
        "",
        "This diagnostic treats the baseline run as the plan to replay and the candidate run as an oracle source of target choices. It is offline-only and does not change the policy.",
        "",
        f"- baseline: `{config['baseline']}`",
        f"- candidate: `{config['candidate']}`",
        f"- rows: {len(rows)}",
        "",
        "## Summary",
        "",
        "| label | rows | same intent | target in baseline top-k | mean rank | mean score delta | reading |",
        "|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in summary:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["label"]),
                    str(row["rows"]),
                    _fmt(row["same_intent_rate"]),
                    _fmt(row["candidate_target_in_topk_rate"]),
                    _fmt(row["mean_candidate_target_rank"]),
                    _fmt(row["mean_candidate_minus_baseline_score"]),
                    str(row["reading"]),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Top Target Replacements",
            "",
            f"- agent/target: `{summary[0].get('top_agent_target_replacements', '') if summary else ''}`",
            f"- action/target: `{summary[0].get('top_action_target_replacements', '') if summary else ''}`",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _fmt(value: Any) -> str:
    if value == "":
        return ""
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Analyze same-action target drift between two action-selection runs.")
    parser.add_argument("--baseline", required=True, type=Path)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="target_oracle")
    parser.add_argument("--allow-action-type-change", action="store_true")
    parser.add_argument("--allow-empty-target", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    rows = build_target_rank_rows(
        args.baseline,
        args.candidate,
        label=args.label,
        same_action_type_only=not args.allow_action_type_change,
        nonempty_target_only=not args.allow_empty_target,
    )
    summary = summarize_target_rank_rows(rows, args.label)
    config = {
        "baseline": str(args.baseline),
        "candidate": str(args.candidate),
        "label": args.label,
        "baseline_config": _read_json(args.baseline / "config.json"),
        "candidate_config": _read_json(args.candidate / "config.json"),
        "allow_action_type_change": bool(args.allow_action_type_change),
        "allow_empty_target": bool(args.allow_empty_target),
    }
    write_outputs(args.out_dir, config=config, rows=rows, summary=summary)
    print(json.dumps(summary[0], sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
