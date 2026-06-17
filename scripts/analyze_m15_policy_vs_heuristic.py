from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path
from statistics import mean, pstdev


def _read_metrics(run_dir: Path) -> list[dict[str, str]]:
    with (run_dir / "metrics.csv").open(newline="", encoding="utf-8") as handle:
        return list(csv.DictReader(handle))


def _as_float(row: dict[str, str], key: str) -> float:
    value = row.get(key, "")
    return float(value) if value != "" else 0.0


def _maybe_json(value: str):
    if not value:
        return {}
    try:
        return json.loads(value.replace("'", '"'))
    except Exception:
        try:
            return eval(value, {"__builtins__": {}}, {})  # noqa: S307 - trusted local experiment CSV
        except Exception:
            return value


def main() -> None:
    parser = argparse.ArgumentParser(description="Compare M15 prior-PPO against aligned heuristic baseline.")
    parser.add_argument("--policy-run", required=True)
    parser.add_argument("--heuristic-run", required=True)
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    policy_dir = Path(args.policy_run)
    heuristic_dir = Path(args.heuristic_run)
    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    policy_rows = _read_metrics(policy_dir)
    heuristic_rows = _read_metrics(heuristic_dir)
    if len(policy_rows) != len(heuristic_rows):
        raise ValueError(f"episode count mismatch: {len(policy_rows)} vs {len(heuristic_rows)}")

    rows: list[dict[str, object]] = []
    deltas: list[float] = []
    action_mismatches = 0
    for policy, heuristic in zip(policy_rows, heuristic_rows, strict=True):
        policy_score = _as_float(policy, "step_mean_reward_score")
        heuristic_score = _as_float(heuristic, "step_mean_reward_score")
        delta = policy_score - heuristic_score
        deltas.append(delta)
        policy_heads = policy.get("selected_head_distribution", "")
        heuristic_heads = heuristic.get("selected_head_distribution", "")
        policy_actions = policy.get("selected_action_type_distribution", "")
        heuristic_actions = heuristic.get("action_type_distribution", "")
        action_match = policy_heads == heuristic_heads and (
            policy_actions == heuristic_actions or policy_actions == heuristic.get("selected_action_type_distribution", "")
        )
        action_mismatches += int(not action_match)
        rows.append(
            {
                "episode": int(policy["episode"]),
                "policy_score": policy_score,
                "heuristic_score": heuristic_score,
                "delta_policy_minus_heuristic": delta,
                "policy_invalid": _as_float(policy, "invalid_action_rate"),
                "heuristic_invalid": _as_float(heuristic, "invalid_action_rate"),
                "policy_critical": _as_float(policy, "mission_critical_block_rate"),
                "heuristic_critical": _as_float(heuristic, "mission_critical_block_rate"),
                "policy_heads": policy_heads,
                "heuristic_heads": heuristic_heads,
                "policy_actions": policy_actions,
                "heuristic_actions": heuristic_actions,
                "policy_reasons": policy.get("heuristic_prior_reason_distribution", ""),
                "heuristic_reasons": heuristic.get("heuristic_reason_distribution", ""),
                "action_summary_match": action_match,
            }
        )

    with (out_dir / "episode_comparison.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)

    policy_scores = [float(row["policy_score"]) for row in rows]
    heuristic_scores = [float(row["heuristic_score"]) for row in rows]
    exact_score_matches = sum(1 for delta in deltas if abs(delta) < 1e-9)
    summary = {
        "policy_run": str(policy_dir),
        "heuristic_run": str(heuristic_dir),
        "episodes": len(rows),
        "policy_mean_score": mean(policy_scores),
        "heuristic_mean_score": mean(heuristic_scores),
        "mean_delta_policy_minus_heuristic": mean(deltas),
        "std_delta_policy_minus_heuristic": pstdev(deltas) if len(deltas) > 1 else 0.0,
        "exact_score_match_episodes": exact_score_matches,
        "action_summary_mismatch_episodes": action_mismatches,
        "max_abs_delta": max(abs(delta) for delta in deltas) if deltas else 0.0,
        "verdict": (
            "policy_matches_heuristic"
            if exact_score_matches == len(rows) and action_mismatches == 0
            else "policy_differs_from_heuristic"
        ),
    }
    (out_dir / "summary.json").write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "summary.md").write_text(
        "# M15 Prior PPO vs Heuristic Alignment Diagnostic\n\n"
        f"- Policy run: `{policy_dir}`\n"
        f"- Heuristic run: `{heuristic_dir}`\n"
        f"- Episodes: {summary['episodes']}\n"
        f"- Policy mean score: {summary['policy_mean_score']}\n"
        f"- Heuristic mean score: {summary['heuristic_mean_score']}\n"
        f"- Mean delta: {summary['mean_delta_policy_minus_heuristic']}\n"
        f"- Exact score matches: {summary['exact_score_match_episodes']}/{summary['episodes']}\n"
        f"- Action summary mismatches: {summary['action_summary_mismatch_episodes']}\n"
        f"- Verdict: `{summary['verdict']}`\n",
        encoding="utf-8",
    )
    print(json.dumps(summary, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
