from __future__ import annotations

import argparse
from pathlib import Path

from cage4_eahmarl.experiments.aggregation import (
    FAILURE_CASE_FIELDS,
    GAP_FIELDS,
    STATISTICS_FIELDS,
    SUMMARY_FIELDS,
    collect_run_rows,
    comparable_result_rows,
    compute_failure_cases,
    compute_generalization_gaps,
    compute_result_statistics,
    split_rows_by_type,
    write_csv,
    write_markdown_summary,
)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--runs-dir", default="/home/waylandlee/research-proposal/cage4-eahmarl/runs")
    parser.add_argument("--tag", default="m7")
    parser.add_argument("--output-dir", default=None)
    args = parser.parse_args()

    runs_dir = Path(args.runs_dir)
    output_dir = Path(args.output_dir) if args.output_dir else runs_dir / f"{args.tag}_aggregate"
    output_dir.mkdir(parents=True, exist_ok=True)

    rows = collect_run_rows(runs_dir, tag=args.tag)
    split = split_rows_by_type(rows)
    results = comparable_result_rows(rows)
    gaps = compute_generalization_gaps(rows)
    statistics = compute_result_statistics(rows)
    failures = compute_failure_cases(rows)

    write_csv(output_dir / f"{args.tag}_all_runs.csv", rows, SUMMARY_FIELDS)
    write_csv(output_dir / f"{args.tag}_train_runs.csv", split["train"], SUMMARY_FIELDS)
    write_csv(output_dir / f"{args.tag}_eval_runs.csv", split["evaluation"], SUMMARY_FIELDS)
    write_csv(output_dir / f"{args.tag}_baseline_runs.csv", split["baseline"], SUMMARY_FIELDS)
    write_csv(output_dir / f"{args.tag}_results.csv", results, SUMMARY_FIELDS)
    write_csv(output_dir / f"{args.tag}_generalization_gap.csv", gaps, GAP_FIELDS)
    write_csv(output_dir / f"{args.tag}_statistics.csv", statistics, STATISTICS_FIELDS)
    write_csv(output_dir / f"{args.tag}_failure_cases.csv", failures, FAILURE_CASE_FIELDS)
    write_markdown_summary(output_dir / f"{args.tag}_summary.md", results, gaps)
    write_markdown_summary(output_dir / f"{args.tag}_ablation_summary.md", results, gaps)
    print(f"rows={len(rows)}")
    print(f"train_rows={len(split['train'])}")
    print(f"eval_rows={len(split['evaluation'])}")
    print(f"baseline_rows={len(split['baseline'])}")
    print(f"result_rows={len(results)}")
    print(f"gaps={len(gaps)}")
    print(f"statistics_rows={len(statistics)}")
    print(f"failure_rows={len(failures)}")
    print(f"output_dir={output_dir}")


if __name__ == "__main__":
    main()
