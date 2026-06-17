from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


TRAFFIC_ACTIONS = {"AllowTrafficZone", "BlockTrafficZone"}


def _read_json(path: Path) -> dict[str, Any]:
    return json.loads(path.read_text(encoding="utf-8"))


def _load_jsonl(path: Path) -> list[dict[str, Any]]:
    rows = []
    with path.open(encoding="utf-8") as handle:
        for line in handle:
            line = line.strip()
            if line:
                rows.append(json.loads(line))
    return rows


def _load_metrics(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def _float(value: object, default: float = 0.0) -> float:
    if value in (None, ""):
        return default
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _rate(count: int, total: int) -> float:
    return float(count) / float(total) if total else 0.0


def _action_type(record: dict[str, Any], field: str) -> str:
    action = record.get(field)
    if isinstance(action, dict):
        return str(action.get("action_type") or "")
    return ""


def _top_action_type(record: dict[str, Any], field: str) -> str:
    values = record.get(field)
    if isinstance(values, list) and values:
        first = values[0]
        if isinstance(first, dict):
            return str(first.get("action_type") or "")
    return ""


def _any_top_action_type(record: dict[str, Any], field: str, action_types: set[str]) -> bool:
    values = record.get(field)
    if not isinstance(values, list):
        return False
    return any(isinstance(item, dict) and item.get("action_type") in action_types for item in values)


def _top_items(counter: Counter[str], total: int, limit: int = 5) -> str:
    if not total:
        return ""
    items = []
    for key, count in counter.most_common(limit):
        label = key if key else "<empty>"
        items.append(f"{label}:{_rate(count, total):.3f}")
    return ";".join(items)


def _summarize_run(run_dir: Path) -> dict[str, Any] | None:
    config_path = run_dir / "config.json"
    actions_path = run_dir / "action_selection.jsonl"
    if not config_path.exists() or not actions_path.exists():
        return None
    config = _read_json(config_path)
    if config.get("run_type") != "evaluation":
        return None
    action_rows = _load_jsonl(actions_path)
    metric_rows = _load_metrics(run_dir / "metrics.csv")
    selected_actions: Counter[str] = Counter()
    executed_actions: Counter[str] = Counter()
    raw_top_actions: Counter[str] = Counter()
    adjusted_top_actions: Counter[str] = Counter()
    candidate_top_actions: Counter[str] = Counter()
    selected_intents: Counter[str] = Counter()
    per_agent_intent: dict[str, Counter[str]] = defaultdict(Counter)

    margins = []
    prob_entropies = []
    tiebreaks = 0
    candidate_traffic_any = 0
    raw_traffic_any = 0
    adjusted_traffic_any = 0
    candidate_traffic_top1 = 0
    raw_traffic_top1 = 0
    adjusted_traffic_top1 = 0

    for row in action_rows:
        selected_action = _action_type(row, "selected_action")
        executed_action = _action_type(row, "executed_action")
        raw_top = _top_action_type(row, "raw_top_actions")
        adjusted_top = _top_action_type(row, "adjusted_top_actions")
        candidate_top = _top_action_type(row, "candidate_top_actions")
        selected_actions[selected_action] += 1
        executed_actions[executed_action] += 1
        raw_top_actions[raw_top] += 1
        adjusted_top_actions[adjusted_top] += 1
        candidate_top_actions[candidate_top] += 1

        intent = str(row.get("selected_intent") or row.get("intent") or "")
        agent = str(row.get("agent") or "")
        selected_intents[intent] += 1
        per_agent_intent[agent][intent] += 1
        margins.append(_float(row.get("intent_top1_margin")))
        prob_entropies.append(_float(row.get("intent_prob_entropy")))
        tiebreaks += int(bool(row.get("intent_tiebreak_applied")))

        candidate_traffic_any += int(_any_top_action_type(row, "candidate_top_actions", TRAFFIC_ACTIONS))
        raw_traffic_any += int(_any_top_action_type(row, "raw_top_actions", TRAFFIC_ACTIONS))
        adjusted_traffic_any += int(_any_top_action_type(row, "adjusted_top_actions", TRAFFIC_ACTIONS))
        candidate_traffic_top1 += int(candidate_top in TRAFFIC_ACTIONS)
        raw_traffic_top1 += int(raw_top in TRAFFIC_ACTIONS)
        adjusted_traffic_top1 += int(adjusted_top in TRAFFIC_ACTIONS)

    total = len(action_rows)
    returns = [_float(row.get("total_return")) for row in metric_rows]
    collapse_counts = [_float(row.get("agent_intent_collapse_count")) for row in metric_rows]
    traffic_rates = [_float(row.get("traffic_control_action_rate")) for row in metric_rows]
    intent_entropies = [_float(row.get("intent_entropy")) for row in metric_rows]
    per_agent_top = {}
    for agent, counter in sorted(per_agent_intent.items()):
        agent_total = sum(counter.values())
        if agent_total:
            top_intent, top_count = counter.most_common(1)[0]
            per_agent_top[agent] = f"{top_intent}:{_rate(top_count, agent_total):.3f}"

    return {
        "run_id": run_dir.name,
        "algorithm": config.get("algorithm", ""),
        "ablation": config.get("ablation", ""),
        "graph_mode": config.get("graph_mode", ""),
        "graph_encoder": config.get("graph_encoder", ""),
        "train_seed": config.get("train_seed", ""),
        "eval_seed": config.get("eval_seed", ""),
        "eval_seed_group": config.get("eval_seed_group", ""),
        "eval_scenario": config.get("eval_scenario", ""),
        "rows": total,
        "episodes": len(metric_rows),
        "mean_return": mean(returns) if returns else "",
        "mean_metric_intent_entropy": mean(intent_entropies) if intent_entropies else "",
        "mean_metric_traffic_control_rate": mean(traffic_rates) if traffic_rates else "",
        "mean_agent_intent_collapse_count": mean(collapse_counts) if collapse_counts else "",
        "selected_traffic_rate": _rate(
            selected_actions["AllowTrafficZone"] + selected_actions["BlockTrafficZone"], total
        ),
        "selected_restore_rate": _rate(selected_actions["Restore"], total),
        "selected_sleep_rate": _rate(selected_actions["Sleep"], total),
        "selected_remove_rate": _rate(selected_actions["Remove"], total),
        "selected_analyse_rate": _rate(selected_actions["Analyse"], total),
        "selected_monitor_rate": _rate(selected_actions["Monitor"], total),
        "mean_intent_top1_margin": mean(margins) if margins else "",
        "mean_intent_prob_entropy": mean(prob_entropies) if prob_entropies else "",
        "intent_tiebreak_rate": _rate(tiebreaks, total),
        "candidate_traffic_top1_rate": _rate(candidate_traffic_top1, total),
        "raw_traffic_top1_rate": _rate(raw_traffic_top1, total),
        "adjusted_traffic_top1_rate": _rate(adjusted_traffic_top1, total),
        "candidate_traffic_any_topk_rate": _rate(candidate_traffic_any, total),
        "raw_traffic_any_topk_rate": _rate(raw_traffic_any, total),
        "adjusted_traffic_any_topk_rate": _rate(adjusted_traffic_any, total),
        "selected_action_distribution": _top_items(selected_actions, total),
        "selected_intent_distribution": _top_items(selected_intents, total),
        "raw_top_action_distribution": _top_items(raw_top_actions, total),
        "adjusted_top_action_distribution": _top_items(adjusted_top_actions, total),
        "candidate_top_action_distribution": _top_items(candidate_top_actions, total),
        "per_agent_top_intents": json.dumps(per_agent_top, ensure_ascii=False, sort_keys=True),
    }


def _group_key(row: dict[str, Any]) -> tuple[Any, ...]:
    return (
        row["ablation"],
        row["graph_mode"],
        row["graph_encoder"],
        row["train_seed"],
        row["eval_scenario"],
    )


def _mean_field(rows: list[dict[str, Any]], field: str) -> float | str:
    values = [_float(row.get(field), default=float("nan")) for row in rows if row.get(field) != ""]
    values = [value for value in values if value == value]
    return mean(values) if values else ""


def _summarize_groups(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    grouped: dict[tuple[Any, ...], list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        grouped[_group_key(row)].append(row)
    output = []
    numeric_fields = [
        "mean_return",
        "mean_metric_intent_entropy",
        "mean_metric_traffic_control_rate",
        "mean_agent_intent_collapse_count",
        "selected_traffic_rate",
        "selected_restore_rate",
        "selected_sleep_rate",
        "selected_remove_rate",
        "selected_analyse_rate",
        "selected_monitor_rate",
        "mean_intent_top1_margin",
        "mean_intent_prob_entropy",
        "intent_tiebreak_rate",
        "candidate_traffic_top1_rate",
        "raw_traffic_top1_rate",
        "adjusted_traffic_top1_rate",
        "candidate_traffic_any_topk_rate",
        "raw_traffic_any_topk_rate",
        "adjusted_traffic_any_topk_rate",
    ]
    for key, values in sorted(grouped.items()):
        ablation, graph_mode, graph_encoder, train_seed, eval_scenario = key
        row = {
            "ablation": ablation,
            "graph_mode": graph_mode,
            "graph_encoder": graph_encoder,
            "train_seed": train_seed,
            "eval_scenario": eval_scenario,
            "runs": len(values),
            "rows": sum(int(value["rows"]) for value in values),
            "episodes": sum(int(value["episodes"]) for value in values),
        }
        for field in numeric_fields:
            row[field] = _mean_field(values, field)
        output.append(row)
    return output


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _format(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def _write_markdown(path: Path, group_rows: list[dict[str, Any]]) -> None:
    focus = [
        row
        for row in group_rows
        if str(row.get("train_seed")) in {"702", "703"} and row.get("eval_scenario") == "default_eval"
    ]
    lines = [
        "# M9 Hetero Action-Selection Diagnostics",
        "",
        "This report summarizes evaluation `action_selection.jsonl` and episode metrics by method, train seed, and scenario.",
        "",
        "## Default-Scenario Seed Focus",
        "",
        "| ablation | graph_mode | seed | return | traffic rate | collapse | entropy | selected top actions |",
        "|---|---|---:|---:|---:|---:|---:|---|",
    ]
    for row in focus:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["ablation"]),
                    str(row["graph_mode"]),
                    str(row["train_seed"]),
                    _format(row["mean_return"]),
                    _format(row["selected_traffic_rate"]),
                    _format(row["mean_agent_intent_collapse_count"]),
                    _format(row["mean_metric_intent_entropy"]),
                    "see run CSV",
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Interpretation Hints",
            "",
            "- `selected_traffic_rate` counts selected AllowTrafficZone/BlockTrafficZone actions from the action log.",
            "- `candidate_traffic_*` describes whether traffic-control actions dominate the all-intent candidate ranking before final intent selection.",
            "- `mean_agent_intent_collapse_count` comes from episode metrics and counts agents whose per-agent intent distribution collapsed to a single top intent.",
            "- Compare the same train seed and scenario between dynamic and hetero graph before making a module-level claim.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--tag", required=True)
    parser.add_argument("--runs-dir", default="runs")
    parser.add_argument("--output-dir", default=None)
    args = parser.parse_args()

    runs_dir = Path(args.runs_dir)
    output_dir = Path(args.output_dir) if args.output_dir else runs_dir / f"{args.tag}_diagnostics"
    output_dir.mkdir(parents=True, exist_ok=True)

    run_rows = []
    for run_dir in sorted(runs_dir.glob(f"{args.tag}_eval_*")):
        if not run_dir.is_dir():
            continue
        summary = _summarize_run(run_dir)
        if summary is not None:
            run_rows.append(summary)

    group_rows = _summarize_groups(run_rows)
    _write_csv(output_dir / f"{args.tag}_action_selection_runs.csv", run_rows)
    _write_csv(output_dir / f"{args.tag}_action_selection_groups.csv", group_rows)
    _write_markdown(output_dir / f"{args.tag}_action_selection_diagnostics.md", group_rows)
    print(
        json.dumps(
            {
                "tag": args.tag,
                "run_rows": len(run_rows),
                "group_rows": len(group_rows),
                "output_dir": str(output_dir),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
