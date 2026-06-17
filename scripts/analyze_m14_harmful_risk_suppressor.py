from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from statistics import mean
from typing import Any


SIGNATURE_FAMILIES: dict[str, tuple[str, ...]] = {
    "transition": ("transition",),
    "action_type_transition": ("action_type_transition",),
    "action_type_target_role": ("action_type_transition", "candidate_target_role"),
    "action_type_target_subnet": (
        "action_type_transition",
        "candidate_target_role",
        "candidate_target_subnet",
    ),
    "agent_action_step": ("agent", "action_type_transition", "step_bucket"),
    "ranked_target_context": (
        "action_type_transition",
        "candidate_target_role",
        "candidate_target_subnet",
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
    "policy_margin_context": (
        "action_type_transition",
        "candidate_target_role",
        "intent_margin_bucket",
        "intent_tiebreak_reason",
        "candidate_rank_bucket",
    ),
    "relation_state_context": (
        "action_type_transition",
        "candidate_target_role",
        "context_host_alert_bucket",
        "context_responsible_priority_bucket",
        "context_policy_blocked_bucket",
        "context_traffic_blocked_bucket",
    ),
    "entity_responsibility_context": (
        "action_type_transition",
        "candidate_target_role",
        "entity_responsible_priority_bucket",
        "entity_responsible_host_alert_bucket",
        "candidate_target_responsible_bucket",
    ),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Build and evaluate conservative M14 harmful-risk suppressor signatures."
    )
    parser.add_argument("--evidence-rows", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--min-harmful-rows", type=int, default=1)
    parser.add_argument("--max-helpful-rows", type=int, default=0)
    parser.add_argument("--require-gate-clean", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    rows = load_csv(args.evidence_rows)
    signature_summary = build_signature_summary(
        rows,
        min_harmful_rows=args.min_harmful_rows,
        max_helpful_rows=args.max_helpful_rows,
        require_gate_clean=args.require_gate_clean,
    )
    loro_rows = leave_one_run_label_out(
        rows,
        min_harmful_rows=args.min_harmful_rows,
        max_helpful_rows=args.max_helpful_rows,
        require_gate_clean=args.require_gate_clean,
    )
    config = {
        "evidence_rows": str(args.evidence_rows),
        "rows": len(rows),
        "min_harmful_rows": args.min_harmful_rows,
        "max_helpful_rows": args.max_helpful_rows,
        "require_gate_clean": args.require_gate_clean,
        "command": " ".join(sys.argv),
    }
    write_outputs(args.out_dir, config, signature_summary, loro_rows)
    print(
        json.dumps(
            {
                "rows": len(rows),
                "risk_signatures": len(signature_summary),
                "loro_rows": len(loro_rows),
                "best_family": loro_rows[0]["signature_family"] if loro_rows else "",
                "best_harmful_caught": loro_rows[0]["harmful_caught"] if loro_rows else 0,
                "best_helpful_suppressed": loro_rows[0]["helpful_suppressed"] if loro_rows else 0,
            },
            sort_keys=True,
        )
    )
    return 0


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def build_signature_summary(
    rows: list[dict[str, str]],
    *,
    min_harmful_rows: int,
    max_helpful_rows: int,
    require_gate_clean: bool,
) -> list[dict[str, Any]]:
    output: list[dict[str, Any]] = []
    for family, fields in SIGNATURE_FAMILIES.items():
        grouped = group_by_signature(rows, fields)
        for key, group_rows in grouped.items():
            stats = summarize_group(group_rows)
            if not is_risk_signature(
                stats,
                min_harmful_rows=min_harmful_rows,
                max_helpful_rows=max_helpful_rows,
                require_gate_clean=require_gate_clean,
            ):
                continue
            output.append(
                {
                    "signature_family": family,
                    "signature_fields": "|".join(fields),
                    "signature_key": key,
                    **stats,
                    "example_transition": first_nonempty(group_rows[0].get("transition")),
                    "example_candidate_target": first_nonempty(group_rows[0].get("candidate_target")),
                }
            )
    return sorted(
        output,
        key=lambda row: (
            -int(row["harmful_rows"]),
            int(row["helpful_rows"]),
            int(row["neutral_rows"]),
            str(row["signature_family"]),
            str(row["signature_key"]),
        ),
    )


def leave_one_run_label_out(
    rows: list[dict[str, str]],
    *,
    min_harmful_rows: int,
    max_helpful_rows: int,
    require_gate_clean: bool,
) -> list[dict[str, Any]]:
    run_labels = sorted({str(row.get("run_label", "")) for row in rows if row.get("run_label", "")})
    output: list[dict[str, Any]] = []
    for family, fields in SIGNATURE_FAMILIES.items():
        fold_rows = []
        for holdout in run_labels:
            train_rows = [row for row in rows if str(row.get("run_label", "")) != holdout]
            test_rows = [row for row in rows if str(row.get("run_label", "")) == holdout]
            risk_keys = {
                key
                for key, group_rows in group_by_signature(train_rows, fields).items()
                if is_risk_signature(
                    summarize_group(group_rows),
                    min_harmful_rows=min_harmful_rows,
                    max_helpful_rows=max_helpful_rows,
                    require_gate_clean=require_gate_clean,
                )
            }
            fold_rows.append(evaluate_fold(family, fields, holdout, risk_keys, test_rows))
        output.append(aggregate_folds(family, fields, fold_rows))
        output.extend(fold_rows)
    return sorted(output, key=loro_sort_key)


def group_by_signature(rows: list[dict[str, str]], fields: tuple[str, ...]) -> dict[str, list[dict[str, str]]]:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        key = "|".join(str(row.get(field, "")) for field in fields)
        if key.strip("|") == "":
            continue
        grouped[key].append(row)
    return grouped


def summarize_group(rows: list[dict[str, str]]) -> dict[str, Any]:
    labels = Counter(str(row.get("single_intervention_label", "")) for row in rows)
    deltas = [floatish(row.get("single_intervention_return_delta"), 0.0) for row in rows]
    run_labels = {str(row.get("run_label", "")) for row in rows if row.get("run_label", "")}
    harmful_run_labels = {
        str(row.get("run_label", ""))
        for row in rows
        if row.get("single_intervention_label") == "harmful" and row.get("run_label", "")
    }
    return {
        "total_rows": len(rows),
        "helpful_rows": labels.get("helpful", 0),
        "harmful_rows": labels.get("harmful", 0),
        "neutral_rows": labels.get("neutral", 0),
        "unknown_label_rows": len(rows) - labels.get("helpful", 0) - labels.get("harmful", 0) - labels.get("neutral", 0),
        "dirty_rows": sum(1 for row in rows if int_float(row.get("evidence_clean"), 0) != 1),
        "gate_unclean_rows": sum(1 for row in rows if int_float(row.get("gate_clean"), 0) != 1),
        "mean_return_delta": round(mean(deltas), 6) if deltas else 0.0,
        "distinct_run_labels": len(run_labels),
        "harmful_run_labels": len(harmful_run_labels),
        "distinct_transitions": len({str(row.get("transition", "")) for row in rows if row.get("transition", "")}),
        "distinct_candidate_targets": len(
            {str(row.get("candidate_target", "")) for row in rows if row.get("candidate_target", "")}
        ),
    }


def is_risk_signature(
    stats: dict[str, Any],
    *,
    min_harmful_rows: int,
    max_helpful_rows: int,
    require_gate_clean: bool,
) -> bool:
    if int(stats["harmful_rows"]) < min_harmful_rows:
        return False
    if int(stats["helpful_rows"]) > max_helpful_rows:
        return False
    if require_gate_clean and (int(stats["dirty_rows"]) > 0 or int(stats["gate_unclean_rows"]) > 0):
        return False
    return True


def evaluate_fold(
    family: str,
    fields: tuple[str, ...],
    holdout: str,
    risk_keys: set[str],
    rows: list[dict[str, str]],
) -> dict[str, Any]:
    suppressed = [row for row in rows if "|".join(str(row.get(field, "")) for field in fields) in risk_keys]
    labels = Counter(str(row.get("single_intervention_label", "")) for row in rows)
    suppressed_labels = Counter(str(row.get("single_intervention_label", "")) for row in suppressed)
    return {
        "row_type": "fold",
        "signature_family": family,
        "signature_fields": "|".join(fields),
        "holdout_run_label": holdout,
        "risk_signature_count": len(risk_keys),
        "test_rows": len(rows),
        "suppressed_rows": len(suppressed),
        "harmful_total": labels.get("harmful", 0),
        "harmful_caught": suppressed_labels.get("harmful", 0),
        "harmful_missed": labels.get("harmful", 0) - suppressed_labels.get("harmful", 0),
        "helpful_total": labels.get("helpful", 0),
        "helpful_suppressed": suppressed_labels.get("helpful", 0),
        "neutral_total": labels.get("neutral", 0),
        "neutral_suppressed": suppressed_labels.get("neutral", 0),
        "suppress_rate": ratio(len(suppressed), len(rows)),
        "harmful_recall": ratio(suppressed_labels.get("harmful", 0), labels.get("harmful", 0)),
        "suppressed_precision_harmful": ratio(suppressed_labels.get("harmful", 0), len(suppressed)),
    }


def aggregate_folds(family: str, fields: tuple[str, ...], fold_rows: list[dict[str, Any]]) -> dict[str, Any]:
    total_rows = sum(int(row["test_rows"]) for row in fold_rows)
    suppressed_rows = sum(int(row["suppressed_rows"]) for row in fold_rows)
    harmful_total = sum(int(row["harmful_total"]) for row in fold_rows)
    harmful_caught = sum(int(row["harmful_caught"]) for row in fold_rows)
    helpful_total = sum(int(row["helpful_total"]) for row in fold_rows)
    helpful_suppressed = sum(int(row["helpful_suppressed"]) for row in fold_rows)
    neutral_total = sum(int(row["neutral_total"]) for row in fold_rows)
    neutral_suppressed = sum(int(row["neutral_suppressed"]) for row in fold_rows)
    return {
        "row_type": "aggregate",
        "signature_family": family,
        "signature_fields": "|".join(fields),
        "holdout_run_label": "ALL",
        "risk_signature_count": "",
        "test_rows": total_rows,
        "suppressed_rows": suppressed_rows,
        "harmful_total": harmful_total,
        "harmful_caught": harmful_caught,
        "harmful_missed": harmful_total - harmful_caught,
        "helpful_total": helpful_total,
        "helpful_suppressed": helpful_suppressed,
        "neutral_total": neutral_total,
        "neutral_suppressed": neutral_suppressed,
        "suppress_rate": ratio(suppressed_rows, total_rows),
        "harmful_recall": ratio(harmful_caught, harmful_total),
        "suppressed_precision_harmful": ratio(harmful_caught, suppressed_rows),
    }


def write_outputs(
    out_dir: Path,
    config: dict[str, Any],
    signature_summary: list[dict[str, Any]],
    loro_rows: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    write_csv(out_dir / "m14_harmful_risk_signature_summary.csv", signature_summary)
    write_csv(out_dir / "m14_harmful_risk_loro.csv", loro_rows)
    write_audit(out_dir / "m14_harmful_risk_audit.md", config, signature_summary, loro_rows)


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_audit(
    path: Path,
    config: dict[str, Any],
    signature_summary: list[dict[str, Any]],
    loro_rows: list[dict[str, Any]],
) -> None:
    aggregates = [row for row in loro_rows if row["row_type"] == "aggregate"]
    lines = [
        "# M14 Harmful-Risk Suppressor Audit",
        "",
        "## Scope",
        "",
        "This is an offline-only suppressor analysis over M14 evidence rows. It does not train, evaluate, or change runtime policy behavior.",
        "",
        "## Config",
        "",
        f"- evidence rows: `{config['evidence_rows']}`",
        f"- rows: {config['rows']}",
        f"- min harmful rows: {config['min_harmful_rows']}",
        f"- max helpful rows allowed in risk signature: {config['max_helpful_rows']}",
        f"- require gate clean: {config['require_gate_clean']}",
        "",
        "## Risk Signature Count",
        "",
        f"- candidate suppressor signatures: {len(signature_summary)}",
        f"- strict no-helpful/no-neutral signatures: {len(strict_signatures(signature_summary))}",
        "",
        "## Top Strict Signatures",
        "",
    ]
    strict = strict_signatures(signature_summary)
    if strict:
        lines.append("| family | rows | harmful | helpful | neutral | key | example |")
        lines.append("| --- | ---: | ---: | ---: | ---: | --- | --- |")
        for row in strict[:10]:
            lines.append(
                "| {family} | {rows} | {harmful} | {helpful} | {neutral} | `{key}` | `{example}` |".format(
                    family=row["signature_family"],
                    rows=row["total_rows"],
                    harmful=row["harmful_rows"],
                    helpful=row["helpful_rows"],
                    neutral=row["neutral_rows"],
                    key=row["signature_key"],
                    example=row["example_transition"],
                )
            )
    else:
        lines.append("No strict no-helpful/no-neutral harmful signatures were found.")
    lines.extend(
        [
            "",
        "## Leave-One-Run-Label-Out Aggregates",
        "",
        ]
    )
    if aggregates:
        lines.append("| family | suppressed | harmful caught / total | helpful suppressed / total | neutral suppressed | harmful recall | precision harmful |")
        lines.append("| --- | ---: | ---: | ---: | ---: | ---: | ---: |")
        for row in aggregates:
            lines.append(
                "| {family} | {suppressed} | {hc}/{ht} | {hs}/{help_total} | {ns} | {recall} | {precision} |".format(
                    family=row["signature_family"],
                    suppressed=row["suppressed_rows"],
                    hc=row["harmful_caught"],
                    ht=row["harmful_total"],
                    hs=row["helpful_suppressed"],
                    help_total=row["helpful_total"],
                    ns=row["neutral_suppressed"],
                    recall=row["harmful_recall"],
                    precision=row["suppressed_precision_harmful"],
                )
            )
    else:
        lines.append("No aggregate rows were produced.")
    lines.extend(
        [
            "",
            "## Decision",
            "",
            decision_text(signature_summary, aggregates),
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def strict_signatures(signature_summary: list[dict[str, Any]]) -> list[dict[str, Any]]:
    return [
        row
        for row in signature_summary
        if int(row["harmful_rows"]) > 0 and int(row["helpful_rows"]) == 0 and int(row["neutral_rows"]) == 0
    ]


def decision_text(signature_summary: list[dict[str, Any]], aggregates: list[dict[str, Any]]) -> str:
    strict = strict_signatures(signature_summary)
    viable = [
        row
        for row in aggregates
        if int(row["harmful_caught"]) > 0 and int(row["helpful_suppressed"]) == 0
    ]
    if not viable:
        if strict:
            best_signature = strict[0]
            return (
                f"No family-level suppressor survived leave-one-run-label-out without helpful suppression, but "
                f"strict harmful signatures exist. The strongest is `{best_signature['signature_family']}` / "
                f"`{best_signature['signature_key']}` with {best_signature['harmful_rows']} harmful rows and "
                "0 helpful/neutral rows. Treat this as manual diagnostic evidence only, not runtime deployment."
            )
        return (
            "No suppressor family caught harmful rows without suppressing helpful rows under leave-one-run-label-out. "
            "Do not deploy a runtime suppressor; keep the analysis as diagnostic evidence."
        )
    high_precision = [
        row
        for row in viable
        if float(row["suppressed_precision_harmful"]) >= 0.95 and int(row["neutral_suppressed"]) == 0
    ]
    best_precision = max(
        high_precision,
        key=lambda row: (int(row["harmful_caught"]), float(row["harmful_recall"])),
        default=None,
    )
    best_recall = max(viable, key=lambda row: (float(row["harmful_recall"]), int(row["harmful_caught"])))
    if best_precision is not None:
        strict_note = ""
        if strict:
            strict_note = (
                f" The strongest strict signature is `{strict[0]['signature_family']}` / "
                f"`{strict[0]['signature_key']}` with {strict[0]['harmful_rows']} harmful and 0 helpful/neutral rows."
            )
        return (
            f"The safest offline suppressor candidate is `{best_precision['signature_family']}`: it caught "
            f"{best_precision['harmful_caught']}/{best_precision['harmful_total']} harmful rows while suppressing "
            f"{best_precision['helpful_suppressed']}/{best_precision['helpful_total']} helpful rows and "
            f"{best_precision['neutral_suppressed']} neutral rows. The highest-recall diagnostic family is "
            f"`{best_recall['signature_family']}`, which caught {best_recall['harmful_caught']}/"
            f"{best_recall['harmful_total']} harmful rows but also suppressed {best_recall['neutral_suppressed']} "
            "neutral rows, so it is too broad for direct runtime use. This supports manual single-intervention "
            f"follow-up for the high-precision signature only, not runtime deployment.{strict_note}"
        )
    best = best_recall
    strict_note = ""
    if strict:
        strict_note = (
            f" However, strict signature-level hazards exist; the strongest is `{strict[0]['signature_family']}` / "
            f"`{strict[0]['signature_key']}` with {strict[0]['harmful_rows']} harmful rows and 0 helpful/neutral rows."
        )
    return (
        f"The strongest offline suppressor family is `{best['signature_family']}`: it caught "
        f"{best['harmful_caught']}/{best['harmful_total']} harmful rows while suppressing "
        f"{best['helpful_suppressed']}/{best['helpful_total']} helpful rows. This supports only manual "
        f"single-intervention follow-up, not runtime deployment.{strict_note}"
    )


def loro_sort_key(row: dict[str, Any]) -> tuple[Any, ...]:
    return (
        0 if row["row_type"] == "aggregate" else 1,
        -float(row["harmful_recall"]),
        int(row["helpful_suppressed"]),
        -int(row["harmful_caught"]),
        str(row["signature_family"]),
        str(row["holdout_run_label"]),
    )


def first_nonempty(*values: Any) -> str:
    for value in values:
        if value is None:
            continue
        text = str(value)
        if text != "":
            return text
    return ""


def floatish(value: Any, default: float = 0.0) -> float:
    try:
        if value is None or str(value) == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def int_float(value: Any, default: int = 0) -> int:
    try:
        if value is None or str(value) == "":
            return default
        return int(float(value))
    except (TypeError, ValueError):
        return default


def ratio(num: int, denom: int) -> float:
    if denom == 0:
        return 0.0
    return round(num / denom, 6)


if __name__ == "__main__":
    raise SystemExit(main())
