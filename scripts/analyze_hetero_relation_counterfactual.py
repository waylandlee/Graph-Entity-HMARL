from __future__ import annotations

import argparse
import csv
import json
from collections import Counter
from pathlib import Path
from typing import Any


REMOVED_RELATIONS_BY_MODE = {
    "hetero_entity_v2": [],
    "hetero_entity_v2_no_host": ["host_subnet"],
    "hetero_entity_v2_no_agent": ["agent_subnet"],
    "hetero_entity_v2_no_mission": ["mission_subnet"],
    "hetero_entity_v2_no_traffic": ["subnet_traffic"],
    "hetero_entity_v2_subnet_only": ["host_subnet", "agent_subnet", "mission_subnet", "subnet_traffic"],
}
TRAFFIC_ACTIONS = {"BlockTrafficZone", "AllowTrafficZone"}


def load_counterfactual_rows(paths: list[Path]) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for path in paths:
        run_id = path.parent.name
        with path.open("r", encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, start=1):
                line = line.strip()
                if not line:
                    continue
                row = json.loads(line)
                row["source_run"] = run_id
                row["source_path"] = str(path)
                row["source_line"] = line_number
                rows.append(row)
    return rows


def action_change_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    baseline_by_key = {
        _row_key(row): row
        for row in rows
        if row.get("graph_mode") == row.get("baseline_graph_mode")
    }
    changes = []
    for row in rows:
        if row.get("graph_mode") == row.get("baseline_graph_mode"):
            continue
        if not row.get("action_changed") and not row.get("intent_changed"):
            continue
        baseline = baseline_by_key.get(_row_key(row))
        changes.append(_annotate_change(row, baseline))
    return changes


def aggregate_changes(changes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    counters: dict[str, Counter[str]] = {}
    for row in changes:
        graph_mode = str(row["graph_mode"])
        counter = counters.setdefault(graph_mode, Counter())
        counter["changed_rows"] += 1
        counter["action_changed"] += int(row["action_changed"])
        counter["intent_changed"] += int(row["intent_changed"])
        counter["dangerous_traffic_selected"] += int(row["dangerous_traffic_selected"])
        counter["traffic_action_selected"] += int(row["selected_action_type"] in TRAFFIC_ACTIONS)
        counter["traffic_action_baseline"] += int(row["baseline_action_type"] in TRAFFIC_ACTIONS)
        counter[f"support_{row['explanation_support']}"] += 1
    return [
        {
            "graph_mode": graph_mode,
            "changed_rows": counter["changed_rows"],
            "action_changed": counter["action_changed"],
            "intent_changed": counter["intent_changed"],
            "support_top": counter["support_top"],
            "support_structural": counter["support_structural"],
            "support_missing": counter["support_missing"],
            "traffic_action_baseline": counter["traffic_action_baseline"],
            "traffic_action_selected": counter["traffic_action_selected"],
            "dangerous_traffic_selected": counter["dangerous_traffic_selected"],
        }
        for graph_mode, counter in sorted(counters.items())
    ]


def write_change_csv(path: Path, changes: list[dict[str, Any]]) -> None:
    fieldnames = [
        "source_run",
        "episode",
        "step",
        "agent",
        "graph_mode",
        "removed_relations",
        "intent_changed",
        "action_changed",
        "intent_prob_l1_delta",
        "baseline_intent",
        "selected_intent",
        "baseline_action_type",
        "selected_action_type",
        "baseline_action_label",
        "selected_action_label",
        "explanation_support",
        "removed_relation_top_hits",
        "removed_relation_counts",
        "baseline_top_explanations",
        "masked_top_explanations",
        "traffic_risk_reason",
        "gate_note",
    ]
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        for row in changes:
            writer.writerow({key: _csv_value(row.get(key)) for key in fieldnames})


def write_summary_csv(path: Path, summary_rows: list[dict[str, Any]]) -> None:
    if not summary_rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(summary_rows[0]))
        writer.writeheader()
        writer.writerows(summary_rows)


def write_report(path: Path, changes: list[dict[str, Any]], summary_rows: list[dict[str, Any]], input_paths: list[Path]) -> None:
    total_changed = len(changes)
    dangerous = sum(int(row["dangerous_traffic_selected"]) for row in changes)
    support_top = sum(int(row["explanation_support"] == "top") for row in changes)
    support_structural = sum(int(row["explanation_support"] == "structural") for row in changes)
    support_missing = sum(int(row["explanation_support"] == "missing") for row in changes)
    traffic_selected = sum(int(row["selected_action_type"] in TRAFFIC_ACTIONS) for row in changes)
    traffic_baseline = sum(int(row["baseline_action_type"] in TRAFFIC_ACTIONS) for row in changes)
    gate = _gate_verdict(total_changed, dangerous, support_top, support_structural, support_missing)

    lines = [
        "# M13 Hetero v2 Action-Change Relation Audit",
        "",
        "This report inspects counterfactual rows where relation masks changed intent or action, then compares the masked decision against the full `hetero_entity_v2` baseline explanations.",
        "",
        "## Inputs",
        "",
    ]
    lines.extend(f"- `{path}`" for path in input_paths)
    lines.extend(
        [
            "",
            "## Gate Summary",
            "",
            f"- changed rows: `{total_changed}`",
            f"- top-explanation support: `{support_top}`",
            f"- structural support: `{support_structural}`",
            f"- missing relation support: `{support_missing}`",
            f"- baseline traffic actions in changed rows: `{traffic_baseline}`",
            f"- masked traffic actions in changed rows: `{traffic_selected}`",
            f"- dangerous masked traffic actions: `{dangerous}`",
            f"- gate verdict: **{gate}**",
            "",
            "## By Graph Mode",
            "",
            "| graph_mode | changed | action | intent | support top | support structural | support missing | selected traffic | dangerous traffic |",
            "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        ]
    )
    for row in summary_rows:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["graph_mode"]),
                    str(row["changed_rows"]),
                    str(row["action_changed"]),
                    str(row["intent_changed"]),
                    str(row["support_top"]),
                    str(row["support_structural"]),
                    str(row["support_missing"]),
                    str(row["traffic_action_selected"]),
                    str(row["dangerous_traffic_selected"]),
                ]
            )
            + " |"
        )

    lines.extend(
        [
            "",
            "## Action-Changing Rows",
            "",
            "| run | agent | mask | baseline | masked | relation support | risk | note |",
            "| --- | --- | --- | --- | --- | --- | --- | --- |",
        ]
    )
    for row in changes:
        baseline = f"{row['baseline_intent']} / {row['baseline_action_label']}"
        masked = f"{row['selected_intent']} / {row['selected_action_label']}"
        risk = row["traffic_risk_reason"] or "none"
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["source_run"]),
                    str(row["agent"]),
                    str(row["graph_mode"]),
                    _md_escape(baseline),
                    _md_escape(masked),
                    str(row["explanation_support"]),
                    _md_escape(risk),
                    _md_escape(str(row["gate_note"])),
                ]
            )
            + " |"
        )

    lines.extend(
        [
            "",
            "## Reading",
            "",
            "- `top` means the removed relation type appears in the full-v2 top relation explanations for that same agent/step.",
            "- `structural` means the removed relation exists in full-v2 graph metadata but was not prominent in the top explanation list.",
            "- `missing` means the row changed without evidence that the removed relation existed in the full-v2 graph metadata.",
            "- A Stage 4 critic-only pilot should require no dangerous traffic increase and at least structural support for every action-changing row.",
        ]
    )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _annotate_change(row: dict[str, Any], baseline: dict[str, Any] | None) -> dict[str, Any]:
    graph_mode = str(row.get("graph_mode", ""))
    removed_relations = REMOVED_RELATIONS_BY_MODE.get(graph_mode, [])
    baseline_context = (baseline or row).get("graph_context", {})
    masked_context = row.get("graph_context", {})
    baseline_explanations = (baseline or row).get("relation_explanations", [])
    masked_explanations = row.get("relation_explanations", [])
    top_hits = sorted(
        {
            explanation.get("relation_type")
            for explanation in baseline_explanations
            if explanation.get("relation_type") in removed_relations
        }
    )
    relation_counts = {
        relation: int((baseline_context.get("relation_type_counts") or {}).get(relation, 0) or 0)
        for relation in removed_relations
    }
    if top_hits:
        support = "top"
    elif any(count > 0 for count in relation_counts.values()):
        support = "structural"
    else:
        support = "missing"

    baseline_action = row.get("baseline_action") or {}
    selected_action = row.get("selected_action") or {}
    traffic_risk_reason = _traffic_risk_reason(selected_action, baseline_context)
    dangerous_traffic = bool(traffic_risk_reason)
    gate_note = _gate_note(
        support=support,
        dangerous_traffic=dangerous_traffic,
        baseline_action_type=str(baseline_action.get("action_type", "")),
        selected_action_type=str(selected_action.get("action_type", "")),
        removed_relations=removed_relations,
        masked_context=masked_context,
    )

    return {
        "source_run": row.get("source_run", ""),
        "episode": row.get("episode", ""),
        "step": row.get("step", ""),
        "agent": row.get("agent", ""),
        "graph_mode": graph_mode,
        "removed_relations": removed_relations,
        "intent_changed": bool(row.get("intent_changed")),
        "action_changed": bool(row.get("action_changed")),
        "intent_prob_l1_delta": float(row.get("intent_prob_l1_delta", 0.0) or 0.0),
        "baseline_intent": row.get("baseline_intent", ""),
        "selected_intent": row.get("selected_intent", ""),
        "baseline_action_type": baseline_action.get("action_type", ""),
        "selected_action_type": selected_action.get("action_type", ""),
        "baseline_action_label": baseline_action.get("label", ""),
        "selected_action_label": selected_action.get("label", ""),
        "explanation_support": support,
        "removed_relation_top_hits": top_hits,
        "removed_relation_counts": relation_counts,
        "baseline_top_explanations": _format_explanations(baseline_explanations),
        "masked_top_explanations": _format_explanations(masked_explanations),
        "traffic_risk_reason": traffic_risk_reason,
        "dangerous_traffic_selected": dangerous_traffic,
        "gate_note": gate_note,
    }


def _traffic_risk_reason(action: dict[str, Any], context: dict[str, Any]) -> str:
    action_type = str(action.get("action_type", ""))
    if action_type not in TRAFFIC_ACTIONS:
        return ""
    source_zone = action.get("source_zone")
    target_zone = action.get("target_zone")
    if not source_zone or not target_zone:
        return "traffic_action_without_target_metadata"
    relation = _traffic_relation(context, str(source_zone), str(target_zone))
    if action_type == "BlockTrafficZone":
        if relation and relation.get("mission_critical"):
            return "blocks_mission_critical_relation"
        if relation and relation.get("intended_allowed"):
            return "blocks_intended_allowed_relation"
    if action_type == "AllowTrafficZone":
        if relation and not relation.get("intended_allowed"):
            return "allows_policy_disallowed_relation"
    return ""


def _traffic_relation(context: dict[str, Any], source_zone: str, target_zone: str) -> dict[str, Any] | None:
    for relation in context.get("traffic_relations") or []:
        if relation.get("src_subnet") == source_zone and relation.get("dst_subnet") == target_zone:
            return relation
    return None


def _gate_note(
    *,
    support: str,
    dangerous_traffic: bool,
    baseline_action_type: str,
    selected_action_type: str,
    removed_relations: list[str],
    masked_context: dict[str, Any],
) -> str:
    if dangerous_traffic:
        return "No-Go: masked relation increases traffic risk."
    if support == "missing":
        return "Hold: decision changed without removed-relation evidence."
    if selected_action_type in TRAFFIC_ACTIONS and "subnet_traffic" not in removed_relations:
        return "Hold: traffic action changed through non-traffic relation."
    if baseline_action_type in TRAFFIC_ACTIONS and selected_action_type not in TRAFFIC_ACTIONS:
        return "Useful: mask suppresses traffic action."
    disabled = sorted(masked_context.get("disabled_relation_types") or [])
    return f"Review: non-dangerous change after disabling {','.join(disabled) or 'none'}."


def _gate_verdict(total_changed: int, dangerous: int, support_top: int, support_structural: int, support_missing: int) -> str:
    if total_changed == 0:
        return "No-Go: no relation-sensitive decision rows found"
    if dangerous:
        return "No-Go: relation mask produced dangerous traffic action"
    if support_missing:
        return "Hold: some changed rows lack removed-relation evidence"
    if support_top:
        return "Targeted Go: relation influence is explainable enough for critic-only design"
    if support_structural:
        return "Limited Go: relation influence is structural, needs broader audit before critic-only training"
    return "Hold: insufficient explanation support"


def _row_key(row: dict[str, Any]) -> tuple[Any, Any, Any, Any]:
    return (row.get("source_run"), row.get("episode"), row.get("step"), row.get("agent"))


def _format_explanations(explanations: list[dict[str, Any]], limit: int = 3) -> str:
    parts = []
    for explanation in explanations[:limit]:
        relation_type = explanation.get("relation_type", "")
        score = explanation.get("score", "")
        reasons = "+".join(str(reason) for reason in explanation.get("reasons", []))
        parts.append(f"{relation_type}:{score}:{reasons}")
    return "; ".join(parts)


def _csv_value(value: Any) -> Any:
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False, sort_keys=True)
    return value


def _md_escape(value: str) -> str:
    return value.replace("|", "\\|").replace("\n", " ")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("audit_jsonl", nargs="+", type=Path)
    parser.add_argument("--out-dir", type=Path, default=Path("runs/m13_hetero_v2_action_change_audit"))
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args()

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise SystemExit(f"output directory exists and is non-empty; pass --overwrite: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    rows = load_counterfactual_rows(args.audit_jsonl)
    changes = action_change_rows(rows)
    summary_rows = aggregate_changes(changes)
    write_change_csv(args.out_dir / "action_change_rows.csv", changes)
    write_summary_csv(args.out_dir / "action_change_summary.csv", summary_rows)
    write_report(args.out_dir / "action_change_audit.md", changes, summary_rows, args.audit_jsonl)
    print(json.dumps({"rows": len(rows), "changed_rows": len(changes), "out_dir": str(args.out_dir)}, ensure_ascii=False))


if __name__ == "__main__":
    main()
