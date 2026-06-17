from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


RR_TYPES = {"Remove", "Restore"}
TRAFFIC_TYPES = {"AllowTrafficZone", "BlockTrafficZone"}
NULL_TARGET_TYPES = {"Sleep", "Monitor"}


def main() -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Analyze M8-S4 action selections as action-type + target-entity "
            "factorization evidence."
        )
    )
    parser.add_argument(
        "--run",
        action="append",
        default=[],
        help="Run spec in LABEL=RUN_DIR form. May be repeated.",
    )
    parser.add_argument(
        "--run-glob",
        action="append",
        default=[],
        help="Run glob in LABEL_PREFIX=GLOB form. Each matched run dir becomes LABEL_PREFIX:DIRNAME.",
    )
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--step-bucket-size", type=int, default=50)
    parser.add_argument("--max-example-rows", type=int, default=2000)
    parser.add_argument(
        "--max-lines-per-run",
        type=int,
        default=0,
        help="Debug limit. 0 means stream the full action_selection.jsonl.",
    )
    args = parser.parse_args()

    run_specs = [_parse_run_spec(item) for item in args.run]
    for item in args.run_glob:
        run_specs.extend(_parse_run_glob(item))
    if not run_specs:
        parser.error("at least one --run LABEL=RUN_DIR is required")

    args.out_dir.mkdir(parents=True, exist_ok=True)
    analyses = [
        analyze_run(
            label,
            run_dir,
            step_bucket_size=args.step_bucket_size,
            max_examples=args.max_example_rows,
            max_lines=args.max_lines_per_run,
        )
        for label, run_dir in run_specs
    ]
    _write_csv(args.out_dir / "run_summary.csv", [item["run_summary"] for item in analyses])
    _write_csv(args.out_dir / "action_type_summary.csv", _flatten(analyses, "action_type_rows"))
    _write_csv(args.out_dir / "agent_summary.csv", _flatten(analyses, "agent_rows"))
    _write_csv(args.out_dir / "timing_summary.csv", _flatten(analyses, "timing_rows"))
    _write_csv(args.out_dir / "target_role_summary.csv", _flatten(analyses, "target_role_rows"))
    _write_csv(args.out_dir / "override_transition_summary.csv", _flatten(analyses, "override_rows"))
    _write_csv(args.out_dir / "factorized_selector_transition_summary.csv", _flatten(analyses, "selector_rows"))
    _write_csv(args.out_dir / "factorization_example_rows.csv", _flatten(analyses, "example_rows"))
    _write_report(args.out_dir / "action_factorization_diagnostic.md", analyses)
    print(f"wrote {args.out_dir}")
    return 0


def analyze_run(
    label: str,
    run_dir: Path,
    *,
    step_bucket_size: int,
    max_examples: int,
    max_lines: int,
) -> dict[str, Any]:
    action_path = run_dir / "action_selection.jsonl"
    config = _read_json(run_dir / "config.json")
    status = _read_json(run_dir / "run_status.json")
    metrics_summary = _summary_metrics(run_dir)

    counters: dict[str, Counter[str]] = defaultdict(Counter)
    agent_counts: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    timing_counts: dict[tuple[str, str], Counter[str]] = defaultdict(Counter)
    target_counts: dict[tuple[str, str, str], Counter[str]] = defaultdict(Counter)
    override_counts: dict[tuple[str, str, str, str, str], Counter[str]] = defaultdict(Counter)
    selector_counts: dict[tuple[str, str, str, str, str], Counter[str]] = defaultdict(Counter)
    examples: list[dict[str, Any]] = []
    episodes: set[int] = set()
    max_step = -1
    total = 0
    malformed = 0

    if not action_path.exists():
        return _empty_analysis(label, run_dir, config, status, metrics_summary)

    with action_path.open("r", encoding="utf-8") as handle:
        for line in handle:
            if max_lines and total >= max_lines:
                break
            raw = line.strip()
            if not raw:
                continue
            try:
                row = json.loads(raw)
            except json.JSONDecodeError:
                malformed += 1
                continue
            total += 1
            episode = _as_int(row.get("episode"), -1)
            step = _as_int(row.get("step"), -1)
            agent = str(row.get("agent") or "")
            if episode >= 0:
                episodes.add(episode)
            max_step = max(max_step, step)
            bucket = _step_bucket(step, step_bucket_size)

            final = row.get("final_action") or row.get("executed_action") or {}
            hybrid = row.get("scenario4_hybrid_proposal") or {}
            selected = row.get("selected_action") or {}
            factorized_enabled = bool(row.get("factorized_selector_enabled", False))
            factorized_selected = bool(row.get("factorized_selector_selected", False))
            if hybrid.get("enabled"):
                selected_type = str(hybrid.get("selected_action_type") or _action_type(selected))
                selected_target = _target_from_label(str(hybrid.get("selected_action_label") or ""))
            elif factorized_enabled:
                selected_type = str(row.get("factorized_selector_baseline_action_type") or _action_type(selected))
                selected_target = str(row.get("factorized_selector_baseline_target") or _target(selected))
            else:
                selected_type = _action_type(selected)
                selected_target = _target(selected)
            final_type = _action_type(final)
            final_target = _target(final)
            selected_role = _target_role(selected_type, selected_target)
            final_role = _target_role(final_type, final_target)
            final_subnet = _target_subnet(final_type, final_target)
            intent = str(row.get("selected_intent") or row.get("intent") or "")
            adjusted_top = row.get("adjusted_top_actions") or []
            candidate_top = row.get("candidate_top_actions") or []
            top_rr = _first_rr(candidate_top)
            adjusted_rr = _first_rr(adjusted_top)
            counters["selected_type"][selected_type] += 1
            counters["final_type"][final_type] += 1
            counters["intent"][intent] += 1
            counters["selected_target_role"][selected_role] += 1
            counters["final_target_role"][final_role] += 1
            counters["final_target_subnet"][final_subnet] += 1
            counters["candidate_top_has_rr"][str(bool(top_rr))] += 1
            counters["adjusted_top_has_rr"][str(bool(adjusted_rr))] += 1
            if bool(row.get("intent_tiebreak_applied", False)):
                counters["flags"]["intent_tiebreak"] += 1
            if final_type in RR_TYPES:
                counters["flags"]["final_rr"] += 1
            if selected_type in RR_TYPES:
                counters["flags"]["selected_rr"] += 1
            if final_type == "Restore":
                counters["flags"]["final_restore"] += 1
            if final_type in TRAFFIC_TYPES:
                counters["flags"]["final_traffic"] += 1
            if final_target:
                counters["flags"]["final_targeted"] += 1
            if bool(row.get("mediator_changed", False)):
                counters["flags"]["mediator_changed"] += 1

            agent_key = (agent, intent)
            agent_counts[agent_key]["rows"] += 1
            agent_counts[agent_key][f"final_{final_type}"] += 1
            agent_counts[agent_key][f"selected_{selected_type}"] += 1
            if final_type in RR_TYPES:
                agent_counts[agent_key]["final_rr"] += 1
            if bool(hybrid.get("override_applied", False)):
                agent_counts[agent_key]["hybrid_override"] += 1
            if factorized_selected:
                agent_counts[agent_key]["factorized_selector"] += 1

            timing_key = (bucket, intent)
            timing_counts[timing_key]["rows"] += 1
            timing_counts[timing_key][f"final_{final_type}"] += 1
            timing_counts[timing_key][f"selected_{selected_type}"] += 1
            if top_rr:
                timing_counts[timing_key]["candidate_top_has_rr"] += 1
            if adjusted_rr:
                timing_counts[timing_key]["adjusted_top_has_rr"] += 1
            if bool(hybrid.get("override_applied", False)):
                timing_counts[timing_key]["hybrid_override"] += 1
            if factorized_selected:
                timing_counts[timing_key]["factorized_selector"] += 1

            target_key = (final_type, final_role, final_subnet)
            target_counts[target_key]["rows"] += 1
            target_counts[target_key][f"agent_{agent}"] += 1

            if factorized_enabled:
                counters["flags"]["factorized_selector_enabled"] += 1
                if factorized_selected:
                    counters["flags"]["factorized_selector_selected"] += 1
                    candidate_type = str(row.get("factorized_selector_candidate_action_type") or "")
                    candidate_target = str(row.get("factorized_selector_candidate_target") or "")
                    candidate_role = _target_role(candidate_type, candidate_target)
                    counters["factorized_selector_pair"][f"{selected_type}->{candidate_type}"] += 1
                    counters["factorized_selector_candidate_type"][candidate_type] += 1
                    selector_key = (
                        selected_type,
                        candidate_type,
                        final_type,
                        selected_role,
                        candidate_role,
                    )
                    selector_counts[selector_key]["rows"] += 1
                    selector_counts[selector_key][f"agent_{agent}"] += 1
                    selector_counts[selector_key][f"bucket_{bucket}"] += 1
                    if len(examples) < max_examples:
                        examples.append(
                            _example_row(
                                label,
                                run_dir,
                                row,
                                selected_type,
                                selected_target,
                                final_type,
                                final_target,
                                top_rr,
                                adjusted_rr,
                                reason="factorized_selector",
                            )
                        )

            if hybrid.get("enabled"):
                counters["flags"]["hybrid_enabled"] += 1
                proposal_type = str(hybrid.get("proposal_action_type") or "")
                proposal_label = str(hybrid.get("proposal_action_label") or "")
                proposal_role = _target_role(proposal_type, _target_from_label(proposal_label))
                if hybrid.get("override_applied"):
                    counters["flags"]["hybrid_override"] += 1
                    counters["override_pair"][f"{selected_type}->{proposal_type}"] += 1
                    counters["override_proposal_type"][proposal_type] += 1
                    override_key = (
                        selected_type,
                        proposal_type,
                        final_type,
                        selected_role,
                        proposal_role,
                    )
                    override_counts[override_key]["rows"] += 1
                    override_counts[override_key][f"agent_{agent}"] += 1
                    override_counts[override_key][f"bucket_{bucket}"] += 1
                    if len(examples) < max_examples:
                        examples.append(
                            _example_row(
                                label,
                                run_dir,
                                row,
                                selected_type,
                                selected_target,
                                final_type,
                                final_target,
                                top_rr,
                                adjusted_rr,
                                reason="hybrid_override",
                            )
                        )
            elif top_rr and selected_type not in RR_TYPES and len(examples) < max_examples:
                examples.append(
                    _example_row(
                        label,
                        run_dir,
                        row,
                        selected_type,
                        selected_target,
                        final_type,
                        final_target,
                        top_rr,
                        adjusted_rr,
                        reason="candidate_rr_not_selected",
                    )
                )

    run_summary = {
        "label": label,
        "run_dir": str(run_dir),
        "run_id": run_dir.name,
        "eval_scenario": config.get("eval_scenario", ""),
        "ablation": config.get("ablation", ""),
        "tag": config.get("tag", ""),
        "status": status.get("status", ""),
        "rows": total,
        "malformed_rows": malformed,
        "episodes": len(episodes),
        "max_step": max_step,
        "score": metrics_summary.get("mean_step_mean_reward_score", ""),
        "restore_rate_metric": metrics_summary.get("mean_restore_action_rate", ""),
        "traffic_rate_metric": metrics_summary.get("mean_traffic_control_action_rate", ""),
        "invalid_rate_metric": metrics_summary.get("mean_invalid_action_rate", ""),
        "critical_block_rate_metric": metrics_summary.get("mean_mission_critical_block_rate", ""),
        "selected_rr_rate": _rate(counters["flags"]["selected_rr"], total),
        "final_rr_rate": _rate(counters["flags"]["final_rr"], total),
        "final_restore_rate": _rate(counters["flags"]["final_restore"], total),
        "final_traffic_rate": _rate(counters["flags"]["final_traffic"], total),
        "final_targeted_rate": _rate(counters["flags"]["final_targeted"], total),
        "candidate_top_rr_rate": _rate(counters["candidate_top_has_rr"]["True"], total),
        "adjusted_top_rr_rate": _rate(counters["adjusted_top_has_rr"]["True"], total),
        "hybrid_enabled_rows": counters["flags"]["hybrid_enabled"],
        "hybrid_override_count": counters["flags"]["hybrid_override"],
        "hybrid_override_rate": _rate(counters["flags"]["hybrid_override"], counters["flags"]["hybrid_enabled"]),
        "factorized_selector_enabled_rows": counters["flags"]["factorized_selector_enabled"],
        "factorized_selector_count": counters["flags"]["factorized_selector_selected"],
        "factorized_selector_rate": _rate(
            counters["flags"]["factorized_selector_selected"],
            counters["flags"]["factorized_selector_enabled"],
        ),
        "intent_tiebreak_rate": _rate(counters["flags"]["intent_tiebreak"], total),
        "mediator_changed_rate": _rate(counters["flags"]["mediator_changed"], total),
        "selected_type_distribution": _json_counter(counters["selected_type"]),
        "final_type_distribution": _json_counter(counters["final_type"]),
        "override_pair_distribution": _json_counter(counters["override_pair"]),
        "factorized_selector_pair_distribution": _json_counter(counters["factorized_selector_pair"]),
    }
    return {
        "run_summary": run_summary,
        "action_type_rows": _counter_rows(label, run_dir, "selected", counters["selected_type"])
        + _counter_rows(label, run_dir, "final", counters["final_type"])
        + _counter_rows(label, run_dir, "intent", counters["intent"]),
        "agent_rows": _agent_rows(label, run_dir, agent_counts),
        "timing_rows": _timing_rows(label, run_dir, timing_counts),
        "target_role_rows": _target_rows(label, run_dir, target_counts),
        "override_rows": _override_rows(label, run_dir, override_counts),
        "selector_rows": _selector_rows(label, run_dir, selector_counts),
        "example_rows": examples,
    }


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
    paths = sorted(Path().glob(pattern.strip()))
    return [(f"{prefix}:{path.name}", path) for path in paths if path.is_dir()]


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
    rows: list[dict[str, str]] = []
    with path.open("r", encoding="utf-8", newline="") as handle:
        rows = [dict(row) for row in csv.DictReader(handle)]
    if not rows:
        return {}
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


def _empty_analysis(
    label: str,
    run_dir: Path,
    config: dict[str, Any],
    status: dict[str, Any],
    metrics_summary: dict[str, Any],
) -> dict[str, Any]:
    return {
        "run_summary": {
            "label": label,
            "run_dir": str(run_dir),
            "run_id": run_dir.name,
            "eval_scenario": config.get("eval_scenario", ""),
            "ablation": config.get("ablation", ""),
            "tag": config.get("tag", ""),
            "status": status.get("status", ""),
            "rows": 0,
            "malformed_rows": 0,
            "episodes": 0,
            "max_step": -1,
            "score": metrics_summary.get("mean_step_mean_reward_score", ""),
        },
        "action_type_rows": [],
        "agent_rows": [],
        "timing_rows": [],
        "target_role_rows": [],
        "override_rows": [],
        "selector_rows": [],
        "example_rows": [],
    }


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
    if not target or action_type in NULL_TARGET_TYPES:
        return "none"
    if action_type in TRAFFIC_TYPES or "->" in target:
        return "traffic_edge"
    if "_server_host_" in target:
        return "server_host"
    if "_user_host_" in target:
        return "user_host"
    if "_router" in target or target.endswith("_router"):
        return "router"
    if target.endswith("_subnet") or "_subnet" in target:
        return "subnet_or_host"
    return "other_host"


def _target_subnet(action_type: str, target: str) -> str:
    if not target:
        return ""
    if action_type in TRAFFIC_TYPES or "->" in target:
        return target
    for marker in ("_server_host_", "_user_host_"):
        if marker in target:
            return target.split(marker, 1)[0]
    if "_host_" in target:
        return target.split("_host_", 1)[0]
    return target


def _first_rr(actions: list[dict[str, Any]]) -> dict[str, Any] | None:
    for action in actions:
        if str(action.get("action_type") or "") in RR_TYPES:
            return action
    return None


def _step_bucket(step: int, bucket_size: int) -> str:
    if step < 0:
        return "unknown"
    start = (step // max(1, bucket_size)) * max(1, bucket_size)
    end = start + max(1, bucket_size) - 1
    return f"{start:03d}-{end:03d}"


def _as_int(value: Any, default: int) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _rate(count: int | float, total: int | float) -> float:
    return float(count) / float(total) if total else 0.0


def _json_counter(counter: Counter[str]) -> str:
    return json.dumps(dict(counter), ensure_ascii=False, sort_keys=True)


def _counter_rows(label: str, run_dir: Path, stage: str, counter: Counter[str]) -> list[dict[str, Any]]:
    total = sum(counter.values())
    return [
        {
            "label": label,
            "run_id": run_dir.name,
            "stage": stage,
            "value": value,
            "count": count,
            "rate": _rate(count, total),
        }
        for value, count in counter.most_common()
    ]


def _agent_rows(label: str, run_dir: Path, rows: dict[tuple[str, str], Counter[str]]) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for (agent, intent), counter in sorted(rows.items()):
        total = counter["rows"]
        output.append(
            {
                "label": label,
                "run_id": run_dir.name,
                "agent": agent,
                "intent": intent,
                "rows": total,
                "final_rr_rate": _rate(counter["final_rr"], total),
                "hybrid_override_rate": _rate(counter["hybrid_override"], total),
                "factorized_selector_rate": _rate(counter["factorized_selector"], total),
                "counts": _json_counter(counter),
            }
        )
    return output


def _timing_rows(label: str, run_dir: Path, rows: dict[tuple[str, str], Counter[str]]) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for (bucket, intent), counter in sorted(rows.items()):
        total = counter["rows"]
        output.append(
            {
                "label": label,
                "run_id": run_dir.name,
                "step_bucket": bucket,
                "intent": intent,
                "rows": total,
                "candidate_top_rr_rate": _rate(counter["candidate_top_has_rr"], total),
                "adjusted_top_rr_rate": _rate(counter["adjusted_top_has_rr"], total),
                "hybrid_override_rate": _rate(counter["hybrid_override"], total),
                "factorized_selector_rate": _rate(counter["factorized_selector"], total),
                "counts": _json_counter(counter),
            }
        )
    return output


def _target_rows(label: str, run_dir: Path, rows: dict[tuple[str, str, str], Counter[str]]) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for (action_type, role, subnet), counter in sorted(rows.items(), key=lambda item: (-item[1]["rows"], item[0])):
        output.append(
            {
                "label": label,
                "run_id": run_dir.name,
                "action_type": action_type,
                "target_role": role,
                "target_subnet": subnet,
                "rows": counter["rows"],
                "agent_distribution": _json_counter(Counter({k.removeprefix("agent_"): v for k, v in counter.items() if k.startswith("agent_")})),
            }
        )
    return output


def _override_rows(label: str, run_dir: Path, rows: dict[tuple[str, str, str, str, str], Counter[str]]) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for key, counter in sorted(rows.items(), key=lambda item: (-item[1]["rows"], item[0])):
        selected_type, proposal_type, final_type, selected_role, proposal_role = key
        output.append(
            {
                "label": label,
                "run_id": run_dir.name,
                "selected_action_type": selected_type,
                "proposal_action_type": proposal_type,
                "final_action_type": final_type,
                "selected_target_role": selected_role,
                "proposal_target_role": proposal_role,
                "rows": counter["rows"],
                "agent_distribution": _json_counter(Counter({k.removeprefix("agent_"): v for k, v in counter.items() if k.startswith("agent_")})),
                "bucket_distribution": _json_counter(Counter({k.removeprefix("bucket_"): v for k, v in counter.items() if k.startswith("bucket_")})),
            }
        )
    return output


def _selector_rows(label: str, run_dir: Path, rows: dict[tuple[str, str, str, str, str], Counter[str]]) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for key, counter in sorted(rows.items(), key=lambda item: (-item[1]["rows"], item[0])):
        baseline_type, candidate_type, final_type, baseline_role, candidate_role = key
        output.append(
            {
                "label": label,
                "run_id": run_dir.name,
                "baseline_action_type": baseline_type,
                "candidate_action_type": candidate_type,
                "final_action_type": final_type,
                "baseline_target_role": baseline_role,
                "candidate_target_role": candidate_role,
                "rows": counter["rows"],
                "agent_distribution": _json_counter(Counter({k.removeprefix("agent_"): v for k, v in counter.items() if k.startswith("agent_")})),
                "bucket_distribution": _json_counter(Counter({k.removeprefix("bucket_"): v for k, v in counter.items() if k.startswith("bucket_")})),
            }
        )
    return output


def _example_row(
    label: str,
    run_dir: Path,
    row: dict[str, Any],
    selected_type: str,
    selected_target: str,
    final_type: str,
    final_target: str,
    top_rr: dict[str, Any] | None,
    adjusted_rr: dict[str, Any] | None,
    *,
    reason: str,
) -> dict[str, Any]:
    hybrid = row.get("scenario4_hybrid_proposal") or {}
    return {
        "label": label,
        "run_id": run_dir.name,
        "reason": reason,
        "episode": row.get("episode", ""),
        "step": row.get("step", ""),
        "agent": row.get("agent", ""),
        "intent": row.get("selected_intent") or row.get("intent") or "",
        "selected_action_type": selected_type,
        "selected_target": selected_target,
        "final_action_type": final_type,
        "final_target": final_target,
        "proposal_action_type": hybrid.get("proposal_action_type", ""),
        "proposal_action_label": hybrid.get("proposal_action_label", ""),
        "candidate_rr_action_type": "" if top_rr is None else top_rr.get("action_type", ""),
        "candidate_rr_target": "" if top_rr is None else top_rr.get("target_entity", ""),
        "candidate_rr_score": "" if top_rr is None else top_rr.get("score", ""),
        "adjusted_rr_action_type": "" if adjusted_rr is None else adjusted_rr.get("action_type", ""),
        "adjusted_rr_target": "" if adjusted_rr is None else adjusted_rr.get("target_entity", ""),
        "adjusted_rr_score": "" if adjusted_rr is None else adjusted_rr.get("score", ""),
        "host_alert_count": (row.get("entity_state_snapshot") or {}).get("host_alert_count", ""),
        "responsible_host_alert_count": (row.get("entity_state_snapshot") or {}).get("responsible_host_alert_count", ""),
        "traffic_currently_blocked_count": (row.get("entity_state_snapshot") or {}).get("traffic_currently_blocked_count", ""),
    }


def _flatten(items: list[dict[str, Any]], key: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for item in items:
        rows.extend(item[key])
    return rows


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields = list(rows[0].keys())
    for row in rows[1:]:
        for field in row.keys():
            if field not in fields:
                fields.append(field)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _write_report(path: Path, analyses: list[dict[str, Any]]) -> None:
    lines = [
        "# M8-S4 Action Factorization Diagnostic",
        "",
        "This report treats each logged decision as an action-type plus target-entity choice. "
        "It is offline analysis only; it does not change policy behavior.",
        "",
        "## Run Summary",
        "",
        "| Label | Scenario | Rows | Score | Selected RR | Final RR | Candidate top RR | Adjusted top RR | Hybrid override | Factorized selector |",
        "| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for item in analyses:
        row = item["run_summary"]
        lines.append(
            "| {label} | {scenario} | {rows} | {score} | {selected_rr:.3f} | {final_rr:.3f} | {cand_rr:.3f} | {adj_rr:.3f} | {override:.3f} | {selector:.3f} |".format(
                label=row.get("label", ""),
                scenario=row.get("eval_scenario", ""),
                rows=row.get("rows", 0),
                score=_fmt(row.get("score", "")),
                selected_rr=float(row.get("selected_rr_rate", 0.0) or 0.0),
                final_rr=float(row.get("final_rr_rate", 0.0) or 0.0),
                cand_rr=float(row.get("candidate_top_rr_rate", 0.0) or 0.0),
                adj_rr=float(row.get("adjusted_top_rr_rate", 0.0) or 0.0),
                override=float(row.get("hybrid_override_rate", 0.0) or 0.0),
                selector=float(row.get("factorized_selector_rate", 0.0) or 0.0),
            )
        )
    lines.extend(
        [
            "",
            "## Main Readout",
            "",
            "- `selected_rr_rate` measures how often the learned policy selected `Remove` or `Restore` before hybrid proposal or mediator changes.",
            "- `final_rr_rate` measures how often the executed/final action was `Remove` or `Restore` after evaluation-time interventions.",
            "- `candidate_top_rr_rate` measures whether the unmasked candidate slate contained a `Remove`/`Restore` option, even when the selected action was not RR.",
            "- `hybrid_override_rate` measures disclosed Scenario4 fair proposal overrides.",
            "- `factorized_selector_rate` measures evaluation-only action type + target entity substitutions from the policy candidate slate.",
            "",
            "## Output Files",
            "",
            "- `run_summary.csv`: per-run factorization metrics.",
            "- `action_type_summary.csv`: selected/final action type and intent distributions.",
            "- `agent_summary.csv`: per-agent intent/action slices.",
            "- `timing_summary.csv`: step-bucket timing slices.",
            "- `target_role_summary.csv`: final action target-role slices.",
            "- `override_transition_summary.csv`: selected-type to proposal-type override transitions.",
            "- `factorized_selector_transition_summary.csv`: baseline-type to candidate-type selector transitions.",
            "- `factorization_example_rows.csv`: bounded examples for manual inspection.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _fmt(value: Any) -> str:
    if value in (None, ""):
        return ""
    try:
        return f"{float(value):.3f}"
    except (TypeError, ValueError):
        return str(value)


if __name__ == "__main__":
    raise SystemExit(main())
