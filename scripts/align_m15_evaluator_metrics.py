from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from statistics import mean, pstdev
from typing import Any


FIELDS = [
    "method",
    "source",
    "episodes",
    "metric_definition",
    "mean_sum_agent_return",
    "std_sum_agent_return",
    "mean_agent_return",
    "std_mean_agent_return",
    "mean_step_mean_reward_score",
    "std_step_mean_reward_score",
    "max_invalid_action_rate",
    "max_mission_critical_block_rate",
    "score_source",
    "notes",
]


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Build M15 evaluator-alignment summaries for project runs and KEEP reproduction."
    )
    parser.add_argument("--project-run-dir", action="append", default=[], help="Project run directory.")
    parser.add_argument(
        "--project-run-label",
        action="append",
        default=[],
        help="Optional label for each --project-run-dir, in the same order.",
    )
    parser.add_argument("--include-keep-reproduced", action="store_true")
    parser.add_argument("--keep-mean", type=float, default=-195.1)
    parser.add_argument("--keep-std", type=float, default=65.2865)
    parser.add_argument("--keep-episodes", type=int, default=100)
    parser.add_argument("--output-dir", required=True)
    args = parser.parse_args()

    output_dir = Path(args.output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    rows: list[dict[str, Any]] = []
    for index, run_dir_text in enumerate(args.project_run_dir):
        label = (
            args.project_run_label[index]
            if index < len(args.project_run_label)
            else Path(run_dir_text).name
        )
        rows.append(summarize_project_run(Path(run_dir_text), label))

    if args.include_keep_reproduced:
        rows.append(
            {
                "method": "KEEP reproduced",
                "source": "external_baseline_upstream_evaluator",
                "episodes": args.keep_episodes,
                "metric_definition": "per-step mean(rew.values()) summed over each episode",
                "mean_sum_agent_return": "",
                "std_sum_agent_return": "",
                "mean_agent_return": "",
                "std_mean_agent_return": "",
                "mean_step_mean_reward_score": args.keep_mean,
                "std_step_mean_reward_score": args.keep_std,
                "max_invalid_action_rate": "",
                "max_mission_critical_block_rate": "",
                "score_source": "KEEP upstream evaluation.py terminal output",
                "notes": "No project safety/intent diagnostics exposed by upstream evaluator.",
            }
        )

    write_csv(output_dir / "m15_evaluator_alignment_rows.csv", rows)
    write_summary(output_dir / "m15_evaluator_alignment_summary.md", rows)
    (output_dir / "config.json").write_text(
        json.dumps(
            {
                "artifact": "m15_evaluator_alignment",
                "project_run_dirs": args.project_run_dir,
                "project_run_labels": args.project_run_label,
                "include_keep_reproduced": args.include_keep_reproduced,
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


def summarize_project_run(run_dir: Path, label: str) -> dict[str, Any]:
    metrics_path = run_dir / "metrics.csv"
    if not metrics_path.exists():
        raise FileNotFoundError(f"Missing metrics.csv: {metrics_path}")
    rows = read_csv(metrics_path)
    if not rows:
        raise ValueError(f"No metric rows in {metrics_path}")

    sum_agent_returns = numeric_values(rows, "sum_agent_return") or numeric_values(rows, "total_return")
    mean_agent_returns = numeric_values(rows, "mean_agent_return")
    step_scores = numeric_values(rows, "step_mean_reward_score")
    score_source = "recorded step_mean_reward_score"
    if not step_scores:
        step_scores = mean_agent_returns
        score_source = "fallback: mean_agent_return equals per-step mean reward sum when active agent set is fixed"

    return {
        "method": label,
        "source": str(run_dir),
        "episodes": len(rows),
        "metric_definition": "project metrics.csv; total_return is sum of blue-agent returns",
        "mean_sum_agent_return": safe_mean(sum_agent_returns),
        "std_sum_agent_return": safe_pstdev(sum_agent_returns),
        "mean_agent_return": safe_mean(mean_agent_returns),
        "std_mean_agent_return": safe_pstdev(mean_agent_returns),
        "mean_step_mean_reward_score": safe_mean(step_scores),
        "std_step_mean_reward_score": safe_pstdev(step_scores),
        "max_invalid_action_rate": safe_max(numeric_values(rows, "invalid_action_rate")),
        "max_mission_critical_block_rate": safe_max(numeric_values(rows, "mission_critical_block_rate")),
        "score_source": score_source,
        "notes": "Use mean_step_mean_reward_score as the KEEP-comparable score column.",
    }


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def numeric_values(rows: list[dict[str, str]], field: str) -> list[float]:
    values: list[float] = []
    for row in rows:
        value = row.get(field)
        if value in (None, ""):
            continue
        try:
            values.append(float(value))
        except ValueError:
            continue
    return values


def safe_mean(values: list[float]) -> float | str:
    return mean(values) if values else ""


def safe_pstdev(values: list[float]) -> float | str:
    if not values:
        return ""
    return pstdev(values) if len(values) > 1 else 0.0


def safe_max(values: list[float]) -> float | str:
    return max(values) if values else ""


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def write_summary(path: Path, rows: list[dict[str, Any]]) -> None:
    lines = [
        "# M15 Evaluator Alignment Summary",
        "",
        "This artifact aligns project metrics with the KEEP upstream score column.",
        "",
        "| Method | Episodes | mean_sum_agent_return | mean_agent_return | mean_step_mean_reward_score | std_step_mean_reward_score | Safety | Score source |",
        "| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    for row in rows:
        safety = (
            f"invalid max {row['max_invalid_action_rate']}; "
            f"critical max {row['max_mission_critical_block_rate']}"
        )
        lines.append(
            "| {method} | {episodes} | {sum_score} | {agent_score} | {step_score} | {step_std} | {safety} | {source} |".format(
                method=row["method"],
                episodes=row["episodes"],
                sum_score=format_value(row["mean_sum_agent_return"]),
                agent_score=format_value(row["mean_agent_return"]),
                step_score=format_value(row["mean_step_mean_reward_score"]),
                step_std=format_value(row["std_step_mean_reward_score"]),
                safety=safety,
                source=row["score_source"],
            )
        )
    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "- `mean_step_mean_reward_score` is the preferred KEEP-comparable score column.",
            "- For legacy project runs without recorded step-level reward means, the alignment uses `mean_agent_return` as a mathematically equivalent fallback when the active blue-agent set is fixed.",
            "- Raw `total_return` / `sum_agent_return` must not be compared directly with KEEP upstream scores.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def format_value(value: Any) -> str:
    if value == "":
        return ""
    if isinstance(value, float):
        return f"{value:.6g}"
    return str(value)


if __name__ == "__main__":
    main()
