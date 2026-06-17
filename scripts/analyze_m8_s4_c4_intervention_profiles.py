from __future__ import annotations

import argparse
import csv
import json
import re
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


RR_TYPES = {"Remove", "Restore"}
TRAFFIC_TYPES = {"AllowTrafficZone", "BlockTrafficZone"}


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Build C4 intervention profiles from M8-S4 action-selection logs."
    )
    parser.add_argument("--run", action="append", default=[], help="LABEL=RUN_DIR. May be repeated.")
    parser.add_argument(
        "--run-glob",
        action="append",
        default=[],
        help="LABEL_PREFIX=GLOB. Each matched run dir becomes LABEL_PREFIX:DIRNAME.",
    )
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--step-bucket-size", type=int, default=50)
    parser.add_argument("--max-profile-rows", type=int, default=0, help="0 writes all rows.")
    args = parser.parse_args()

    run_specs = [_parse_run_spec(item) for item in args.run]
    for item in args.run_glob:
        run_specs.extend(_parse_run_glob(item))
    if not run_specs:
        parser.error("at least one --run or --run-glob is required")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    profile_rows: list[dict[str, Any]] = []
    transition_counts: dict[tuple[str, ...], Counter[str]] = defaultdict(Counter)
    variant_counts: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)

    for label, run_dir in run_specs:
        rows, transitions, variants = analyze_run(
            label,
            run_dir,
            step_bucket_size=args.step_bucket_size,
            max_profile_rows=max(0, args.max_profile_rows - len(profile_rows)) if args.max_profile_rows else 0,
        )
        profile_rows.extend(rows)
        _merge_counts(transition_counts, transitions)
        _merge_counts(variant_counts, variants)
        if args.max_profile_rows and len(profile_rows) >= args.max_profile_rows:
            break

    transition_rows = _transition_rows(transition_counts)
    variant_rows = _variant_rows(variant_counts)
    _write_csv(args.out_dir / "m8_s4_c4_intervention_profile_source.csv", profile_rows)
    _write_csv(args.out_dir / "m8_s4_c4_transition_risk_summary.csv", transition_rows)
    _write_csv(args.out_dir / "m8_s4_c4_variant_summary.csv", variant_rows)
    _write_report(
        args.out_dir / "m8_s4_c4_intervention_profile_report.md",
        profile_rows=profile_rows,
        transition_rows=transition_rows,
        variant_rows=variant_rows,
    )
    print(f"wrote {args.out_dir}")
    print(f"profile_rows={len(profile_rows)}")
    print(f"transition_rows={len(transition_rows)}")
    print(f"variant_rows={len(variant_rows)}")
    return 0


def analyze_run(
    label: str,
    run_dir: Path,
    *,
    step_bucket_size: int,
    max_profile_rows: int = 0,
) -> tuple[list[dict[str, Any]], dict[tuple[str, ...], Counter[str]], dict[tuple[str, str], Counter[str]]]:
    config = _read_json(run_dir / "config.json")
    status = _read_json(run_dir / "run_status.json")
    metrics = _summary_metrics(run_dir)
    action_path = run_dir / "action_selection.jsonl"
    profile_rows: list[dict[str, Any]] = []
    transition_counts: dict[tuple[str, ...], Counter[str]] = defaultdict(Counter)
    variant_counts: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    if not action_path.exists():
        return profile_rows, transition_counts, variant_counts

    run_score = _float(metrics.get("mean_step_mean_reward_score", ""), default=None)
    ablation = str(config.get("ablation", ""))
    scenario = str(config.get("eval_scenario", ""))
    tag = str(config.get("tag", ""))
    run_status = str(status.get("status", ""))
    last_remove_by_target: dict[str, int] = {}
    last_restore_by_target: dict[str, int] = {}
    last_rr_by_agent: dict[str, int] = {}
    total = 0

    with action_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            raw = line.strip()
            if not raw:
                continue
            try:
                row = json.loads(raw)
            except json.JSONDecodeError:
                continue
            total += 1
            episode = _as_int(row.get("episode"), -1)
            step = _as_int(row.get("step"), -1)
            agent = str(row.get("agent") or "")
            bucket = _step_bucket(step, step_bucket_size)
            selected = row.get("selected_action") or {}
            final = row.get("final_action") or row.get("executed_action") or {}
            hybrid = row.get("scenario4_hybrid_proposal") or {}
            factorized_enabled = bool(row.get("factorized_selector_enabled", False))
            factorized_selected = bool(row.get("factorized_selector_selected", False))

            if hybrid.get("enabled"):
                baseline_type = str(hybrid.get("selected_action_type") or _action_type(selected))
                baseline_target = _target_from_label(str(hybrid.get("selected_action_label") or "")) or _target(selected)
            elif factorized_enabled:
                baseline_type = str(row.get("factorized_selector_baseline_action_type") or _action_type(selected))
                baseline_target = str(row.get("factorized_selector_baseline_target") or _target(selected))
            else:
                baseline_type = _action_type(selected)
                baseline_target = _target(selected)

            final_type = _action_type(final)
            final_target = _target(final)
            candidate, candidate_rank = _first_rr(row.get("candidate_top_actions") or [])
            adjusted_candidate, adjusted_rank = _first_rr(row.get("adjusted_top_actions") or [])
            candidate_type = str(candidate.get("action_type") or "") if candidate else ""
            candidate_target = str(candidate.get("target_entity") or "") if candidate else ""
            candidate_label = str(candidate.get("label") or "") if candidate else ""
            candidate_score = candidate.get("score", "") if candidate else ""
            baseline_score = _score_for_action_index(row.get("candidate_top_actions") or [], _action_index(selected))
            if baseline_score == "":
                baseline_score = _score_for_action_index(row.get("adjusted_top_actions") or [], _action_index(selected))
            score_delta = (
                ""
                if candidate_score in ("", None) or baseline_score in ("", None)
                else _float(candidate_score, 0.0) - _float(baseline_score, 0.0)
            )

            intervention_kind = "none"
            intervention_type = ""
            intervention_target = ""
            if bool(hybrid.get("override_applied", False)):
                intervention_kind = "hybrid_override"
                intervention_type = str(hybrid.get("proposal_action_type") or "")
                intervention_target = _target_from_label(str(hybrid.get("proposal_action_label") or ""))
            elif factorized_selected:
                intervention_kind = "factorized_selector"
                intervention_type = str(row.get("factorized_selector_candidate_action_type") or "")
                intervention_target = str(row.get("factorized_selector_candidate_target") or "")

            baseline_role = _target_role(baseline_type, baseline_target)
            candidate_role = _target_role(candidate_type, candidate_target)
            final_role = _target_role(final_type, final_target)
            recent_remove_age = _age(last_remove_by_target, candidate_target, step)
            recent_restore_age = _age(last_restore_by_target, candidate_target, step)
            recent_agent_rr_age = _age(last_rr_by_agent, agent, step)
            row_out = {
                "source_label": label,
                "run_id": run_dir.name,
                "tag": tag,
                "ablation": ablation,
                "eval_scenario": scenario,
                "status": run_status,
                "score": "" if run_score is None else run_score,
                "episode": episode,
                "step": step,
                "step_bucket": bucket,
                "agent": agent,
                "intent": str(row.get("selected_intent") or row.get("intent") or ""),
                "intent_margin": row.get("intent_margin", ""),
                "intent_tiebreak_applied": bool(row.get("intent_tiebreak_applied", False)),
                "baseline_action_type": baseline_type,
                "baseline_target": baseline_target,
                "baseline_target_role": baseline_role,
                "baseline_score": baseline_score,
                "candidate_rr_action_type": candidate_type,
                "candidate_rr_target": candidate_target,
                "candidate_rr_target_role": candidate_role,
                "candidate_rr_label": candidate_label,
                "candidate_rr_rank": candidate_rank,
                "candidate_rr_rank_bucket": _rank_bucket(candidate_rank),
                "candidate_rr_score": candidate_score,
                "candidate_rr_score_delta": score_delta,
                "candidate_rr_score_delta_bucket": _score_delta_bucket(score_delta),
                "adjusted_rr_action_type": str(adjusted_candidate.get("action_type") or "") if adjusted_candidate else "",
                "adjusted_rr_rank": adjusted_rank,
                "final_action_type": final_type,
                "final_target": final_target,
                "final_target_role": final_role,
                "intervention_kind": intervention_kind,
                "intervention_action_type": intervention_type,
                "intervention_target": intervention_target,
                "transition": f"{baseline_type}->{candidate_type}" if candidate_type else f"{baseline_type}->none",
                "final_transition": f"{baseline_type}->{final_type}",
                "recent_remove_age": recent_remove_age,
                "recent_restore_age": recent_restore_age,
                "recent_agent_rr_age": recent_agent_rr_age,
            }
            if candidate_type or intervention_kind != "none":
                if not max_profile_rows or len(profile_rows) < max_profile_rows:
                    profile_rows.append(row_out)

            variant_key = (ablation, scenario)
            variant_counts[variant_key]["rows"] += 1
            variant_counts[variant_key][f"baseline_{baseline_type}"] += 1
            variant_counts[variant_key][f"final_{final_type}"] += 1
            if candidate_type:
                variant_counts[variant_key]["candidate_rr_rows"] += 1
            if final_type in RR_TYPES:
                variant_counts[variant_key]["final_rr_rows"] += 1
            if final_type == "Restore":
                variant_counts[variant_key]["final_restore_rows"] += 1
            if intervention_kind != "none":
                variant_counts[variant_key][f"{intervention_kind}_rows"] += 1
            if run_score is not None:
                variant_counts[variant_key]["score_sum_x1000"] += int(round(run_score * 1000))
                variant_counts[variant_key]["score_count"] += 1

            if candidate_type:
                key = (
                    baseline_type,
                    candidate_type,
                    baseline_role,
                    candidate_role,
                    _rank_bucket(candidate_rank),
                    _score_delta_bucket(score_delta),
                    bucket,
                    agent,
                )
                transition_counts[key]["rows"] += 1
                if intervention_kind != "none":
                    transition_counts[key][f"{intervention_kind}_rows"] += 1
                if final_type in RR_TYPES:
                    transition_counts[key]["final_rr_rows"] += 1
                if final_type == "Restore":
                    transition_counts[key]["final_restore_rows"] += 1
                if run_score is not None:
                    transition_counts[key]["score_sum_x1000"] += int(round(run_score * 1000))
                    transition_counts[key]["score_count"] += 1

            if final_type == "Remove" and final_target:
                last_remove_by_target[final_target] = step
            if final_type == "Restore" and final_target:
                last_restore_by_target[final_target] = step
            if final_type in RR_TYPES:
                last_rr_by_agent[agent] = step

    if total == 0:
        return profile_rows, transition_counts, variant_counts
    return profile_rows, transition_counts, variant_counts


def _transition_rows(rows: dict[tuple[str, ...], Counter[str]]) -> list[dict[str, Any]]:
    output = []
    for key, counter in sorted(rows.items(), key=lambda item: (-item[1]["rows"], item[0])):
        baseline_type, candidate_type, baseline_role, candidate_role, rank_bucket, score_bucket, step_bucket, agent = key
        total = counter["rows"]
        output.append(
            {
                "baseline_action_type": baseline_type,
                "candidate_action_type": candidate_type,
                "baseline_target_role": baseline_role,
                "candidate_target_role": candidate_role,
                "candidate_rank_bucket": rank_bucket,
                "score_delta_bucket": score_bucket,
                "step_bucket": step_bucket,
                "agent": agent,
                "rows": total,
                "intervention_rate": _rate(counter["hybrid_override_rows"] + counter["factorized_selector_rows"], total),
                "hybrid_override_rate": _rate(counter["hybrid_override_rows"], total),
                "factorized_selector_rate": _rate(counter["factorized_selector_rows"], total),
                "final_rr_rate": _rate(counter["final_rr_rows"], total),
                "final_restore_rate": _rate(counter["final_restore_rows"], total),
                "mean_score": _mean_score(counter),
                "counts": _json_counter(counter),
            }
        )
    return output


def _variant_rows(rows: dict[tuple[str, str], Counter[str]]) -> list[dict[str, Any]]:
    output = []
    for (ablation, scenario), counter in sorted(rows.items()):
        total = counter["rows"]
        output.append(
            {
                "ablation": ablation,
                "eval_scenario": scenario,
                "rows": total,
                "mean_score": _mean_score(counter),
                "candidate_rr_rate": _rate(counter["candidate_rr_rows"], total),
                "final_rr_rate": _rate(counter["final_rr_rows"], total),
                "final_restore_rate": _rate(counter["final_restore_rows"], total),
                "hybrid_override_rate": _rate(counter["hybrid_override_rows"], total),
                "factorized_selector_rate": _rate(counter["factorized_selector_rows"], total),
                "baseline_action_distribution": _json_prefixed(counter, "baseline_"),
                "final_action_distribution": _json_prefixed(counter, "final_"),
            }
        )
    return output


def _write_report(path: Path, *, profile_rows: list[dict[str, Any]], transition_rows: list[dict[str, Any]], variant_rows: list[dict[str, Any]]) -> None:
    lines = [
        "# M8-S4 C4 Intervention Profile Source Analysis",
        "",
        "This is an offline source analysis for C4 low-intervention selectors. It does not change policy behavior.",
        "",
        "## Variant Summary",
        "",
        "| Ablation | Scenario | Rows | Score | Candidate RR | Final RR | Restore | Hybrid | Selector |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in variant_rows[:80]:
        lines.append(
            "| {ablation} | {scenario} | {rows} | {score} | {candidate:.3f} | {final_rr:.3f} | {restore:.3f} | {hybrid:.3f} | {selector:.3f} |".format(
                ablation=row.get("ablation", ""),
                scenario=row.get("eval_scenario", ""),
                rows=row.get("rows", 0),
                score=_fmt(row.get("mean_score", "")),
                candidate=float(row.get("candidate_rr_rate", 0.0) or 0.0),
                final_rr=float(row.get("final_rr_rate", 0.0) or 0.0),
                restore=float(row.get("final_restore_rate", 0.0) or 0.0),
                hybrid=float(row.get("hybrid_override_rate", 0.0) or 0.0),
                selector=float(row.get("factorized_selector_rate", 0.0) or 0.0),
            )
        )
    lines.extend(
        [
            "",
            "## Top Candidate Transitions",
            "",
            "| Baseline -> Candidate | Roles | Rank | Score delta | Step bucket | Agent | Rows | Intervention | Final RR | Restore | Score |",
            "| --- | --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in transition_rows[:40]:
        lines.append(
            "| {base}->{cand} | {brole}->{crole} | {rank} | {score_bucket} | {bucket} | {agent} | {rows} | {intervention:.3f} | {final_rr:.3f} | {restore:.3f} | {score} |".format(
                base=row.get("baseline_action_type", ""),
                cand=row.get("candidate_action_type", ""),
                brole=row.get("baseline_target_role", ""),
                crole=row.get("candidate_target_role", ""),
                rank=row.get("candidate_rank_bucket", ""),
                score_bucket=row.get("score_delta_bucket", ""),
                bucket=row.get("step_bucket", ""),
                agent=row.get("agent", ""),
                rows=row.get("rows", 0),
                intervention=float(row.get("intervention_rate", 0.0) or 0.0),
                final_rr=float(row.get("final_rr_rate", 0.0) or 0.0),
                restore=float(row.get("final_restore_rate", 0.0) or 0.0),
                score=_fmt(row.get("mean_score", "")),
            )
        )
    lines.extend(
        [
            "",
            "## Output Files",
            "",
            "- `m8_s4_c4_intervention_profile_source.csv`: candidate/intervention rows with timing and recent-history features.",
            "- `m8_s4_c4_transition_risk_summary.csv`: grouped transition summaries for C4 gate design.",
            "- `m8_s4_c4_variant_summary.csv`: per-variant candidate/intervention behavior summary.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _parse_run_spec(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise ValueError(f"--run must be LABEL=RUN_DIR, got {value!r}")
    label, path = value.split("=", 1)
    return label.strip(), Path(path).expanduser()


def _parse_run_glob(value: str) -> list[tuple[str, Path]]:
    if "=" not in value:
        raise ValueError(f"--run-glob must be LABEL_PREFIX=GLOB, got {value!r}")
    label, pattern = value.split("=", 1)
    prefix = label.strip()
    return [(f"{prefix}:{path.name}", path) for path in sorted(Path().glob(pattern.strip())) if path.is_dir()]


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _summary_metrics(run_dir: Path) -> dict[str, Any]:
    path = run_dir / "metrics.csv"
    if not path.exists():
        return {}
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = [dict(row) for row in csv.DictReader(handle)]
    numeric: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        for key, value in row.items():
            if value in (None, ""):
                continue
            try:
                numeric[key].append(float(value))
            except ValueError:
                pass
    return {f"mean_{key}": mean(values) for key, values in numeric.items() if values}


def _first_rr(records: list[dict[str, Any]]) -> tuple[dict[str, Any], int | str]:
    for rank, record in enumerate(records, start=1):
        if str(record.get("action_type") or "") in RR_TYPES and str(record.get("target_entity") or ""):
            return record, rank
    return {}, ""


def _score_for_action_index(records: list[dict[str, Any]], action_index: int | str) -> float | str:
    if action_index == "":
        return ""
    for record in records:
        try:
            if int(record.get("index", -1)) == int(action_index):
                return record.get("score", "")
        except (TypeError, ValueError):
            continue
    return ""


def _action_index(action: dict[str, Any]) -> int | str:
    try:
        return int(action.get("index", ""))
    except (TypeError, ValueError):
        return ""


def _action_type(action: dict[str, Any]) -> str:
    return str(action.get("action_type") or "unknown")


def _target(action: dict[str, Any]) -> str:
    return str(action.get("target_entity") or "")


def _target_from_label(label: str) -> str:
    if not label:
        return ""
    parts = label.split(maxsplit=1)
    if len(parts) < 2:
        return ""
    if parts[0] in TRAFFIC_TYPES and "<-" in label:
        left, right = label.split("<-", 1)
        dst = left.split()[1] if len(left.split()) > 1 else ""
        src = right.strip().split()[0] if right.strip() else ""
        return f"{src}->{dst}" if src and dst else ""
    return parts[1]


def _target_role(action_type: str, target: str) -> str:
    if not target:
        return "none"
    if action_type in TRAFFIC_TYPES or "->" in target:
        return "traffic_edge"
    clean = _normalize(target)
    match = re.match(r"^(?P<subnet>.+_subnet)_(?P<role>server_host|user_host)_(?P<idx>\d+)$", clean)
    if match:
        return match.group("role")
    if clean.endswith("_subnet"):
        return "subnet"
    return "unknown"


def _normalize(value: str) -> str:
    return value.replace(" ", "_").replace("(", "").replace(")", "")


def _step_bucket(step: int, bucket_size: int) -> str:
    if step < 0:
        return "unknown"
    start = (step // bucket_size) * bucket_size
    return f"{start}-{start + bucket_size - 1}"


def _rank_bucket(rank: object) -> str:
    if rank in ("", None):
        return "rank_missing"
    value = int(_float(rank, 9999.0))
    if value <= 1:
        return "rank_1"
    if value <= 3:
        return "rank_2_3"
    if value <= 5:
        return "rank_4_5"
    return "rank_gt5"


def _score_delta_bucket(delta: object) -> str:
    if delta in ("", None):
        return "score_missing"
    value = _float(delta, 0.0)
    if value >= 0.0:
        return "score_ge_0"
    if value >= -0.05:
        return "score_minus_0_05_to_0"
    if value >= -0.10:
        return "score_minus_0_10_to_0_05"
    if value >= -0.20:
        return "score_minus_0_20_to_0_10"
    return "score_below_minus_0_20"


def _age(mapping: dict[str, int], key: str, step: int) -> str:
    if not key or key not in mapping or step < 0:
        return ""
    return str(max(0, step - mapping[key]))


def _rate(count: float, total: float) -> float:
    return 0.0 if not total else float(count) / float(total)


def _mean_score(counter: Counter[str]) -> float | str:
    count = counter.get("score_count", 0)
    if not count:
        return ""
    return counter.get("score_sum_x1000", 0) / 1000.0 / count


def _json_counter(counter: Counter[str]) -> str:
    return json.dumps(dict(counter), ensure_ascii=False, sort_keys=True)


def _json_prefixed(counter: Counter[str], prefix: str) -> str:
    return json.dumps(
        {key.removeprefix(prefix): value for key, value in counter.items() if key.startswith(prefix)},
        ensure_ascii=False,
        sort_keys=True,
    )


def _merge_counts(target: dict[tuple[str, ...], Counter[str]], source: dict[tuple[str, ...], Counter[str]]) -> None:
    for key, counter in source.items():
        target[key].update(counter)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields: list[str] = []
    for row in rows:
        for field in row.keys():
            if field not in fields:
                fields.append(field)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _as_int(value: object, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _float(value: object, default: float | None = 0.0) -> float | None:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _fmt(value: Any) -> str:
    try:
        return f"{float(value):.3f}"
    except (TypeError, ValueError):
        return str(value)


if __name__ == "__main__":
    raise SystemExit(main())
