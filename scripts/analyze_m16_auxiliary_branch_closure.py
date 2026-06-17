from __future__ import annotations

import argparse
import csv
import json
import sys
from pathlib import Path
from typing import Any


EVIDENCE_FIELDS = (
    "stage",
    "artifact",
    "gate",
    "runtime_gate",
    "primary_signal",
    "blocking_signal",
    "branch_reading",
)


DEFAULT_STAGE_PATHS = {
    "stage18": Path(
        "runs/m16_stage18_delta_auxiliary_head_preflight_3x1x100_seed1665_1667/"
        "m16_delta_auxiliary_head_summary.json"
    ),
    "stage19_no_evidence": Path(
        "runs/m16_stage19_delta_aux_ablation_no_evidence_3x1x100_seed1665_1667/"
        "m16_delta_auxiliary_head_summary.json"
    ),
    "stage19_reason_only": Path(
        "runs/m16_stage19_delta_aux_ablation_reason_only_3x1x100_seed1665_1667/"
        "m16_delta_auxiliary_head_summary.json"
    ),
    "stage19_option_only": Path(
        "runs/m16_stage19_delta_aux_ablation_option_only_3x1x100_seed1665_1667/"
        "m16_delta_auxiliary_head_summary.json"
    ),
    "stage20": Path(
        "runs/m16_stage20_delta_family_transfer_audit_3x1x100_seed1665_1667/"
        "m16_delta_family_transfer_summary.json"
    ),
    "stage21": Path(
        "runs/m16_stage21_state_objective_inventory_3x1x100_seed1665_1667/"
        "m16_state_objective_summary.json"
    ),
    "stage22": Path(
        "runs/m16_stage22_traffic_objective_transfer_audit_3x1x100_seed1665_1667/"
        "m16_traffic_objective_transfer_summary.json"
    ),
}


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description=(
            "Close the M16 auxiliary/objective branch by auditing Stage 18-22 gates. "
            "This script is offline-only and never authorizes runtime training."
        )
    )
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="m16_auxiliary_branch_closure")
    parser.add_argument("--overwrite", action="store_true")
    for stage, default_path in DEFAULT_STAGE_PATHS.items():
        parser.add_argument(f"--{stage}", type=Path, default=default_path)
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")
    args.out_dir.mkdir(parents=True, exist_ok=True)

    stage_data = {stage: load_json(getattr(args, stage)) for stage in DEFAULT_STAGE_PATHS}
    evidence_rows = build_evidence_rows(stage_data)
    summary = build_summary(args, stage_data, evidence_rows)
    write_outputs(args.out_dir, summary, evidence_rows)
    print(
        json.dumps(
            {
                "evidence_rows": summary["evidence_rows"],
                "blocking_evidence_count": summary["blocking_evidence_count"],
                "positive_evidence_count": summary["positive_evidence_count"],
                "branch_closure_gate": summary["branch_closure_gate"],
                "runtime_integration_gate": summary["runtime_integration_gate"],
                "recommended_next_action": summary["recommended_next_action"],
            },
            ensure_ascii=False,
            sort_keys=True,
        )
    )
    return 0


def load_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        raise FileNotFoundError(path)
    return json.loads(path.read_text(encoding="utf-8"))


def build_evidence_rows(stage_data: dict[str, dict[str, Any]]) -> list[dict[str, str]]:
    rows = []
    stage18 = stage_data["stage18"]
    rows.append(
        {
            "stage": "18",
            "artifact": stage18.get("label", "stage18"),
            "gate": str(stage18.get("offline_auxiliary_head_gate", "")),
            "runtime_gate": str(stage18.get("runtime_integration_gate", "")),
            "primary_signal": (
                f"dataset_rows={stage18.get('dataset_rows')}; positives={stage18.get('positive_rows')}; "
                f"value_added={stage18.get('value_added_vs_rule_baseline')}"
            ),
            "blocking_signal": "auxiliary head matches option+reason rule baseline",
            "branch_reading": "offline_learnable_but_no_added_value",
        }
    )
    stage19_no = stage_data["stage19_no_evidence"]
    stage19_reason = stage_data["stage19_reason_only"]
    stage19_option = stage_data["stage19_option_only"]
    rows.append(
        {
            "stage": "19",
            "artifact": "delta_auxiliary_feature_ablation",
            "gate": str(stage19_option.get("offline_auxiliary_head_gate", "")),
            "runtime_gate": str(stage19_option.get("runtime_integration_gate", "")),
            "primary_signal": (
                f"reason_only={metric_pack(stage19_reason)}; "
                f"no_evidence={metric_pack(stage19_no)}; "
                f"option_only={metric_pack(stage19_option)}"
            ),
            "blocking_signal": "reason-only reaches perfect separation; option-only drops",
            "branch_reading": "rule_dependency_confirmed",
        }
    )
    stage20 = stage_data["stage20"]
    rows.append(
        {
            "stage": "20",
            "artifact": stage20.get("label", "stage20"),
            "gate": str(stage20.get("family_transfer_gate", "")),
            "runtime_gate": str(stage20.get("runtime_integration_gate", "")),
            "primary_signal": (
                f"best_f1+={stage20.get('best_logistic_f1_positive')}; "
                f"best_bal_acc={stage20.get('best_logistic_balanced_accuracy')}; "
                f"mean_f1+={stage20.get('mean_logistic_f1_positive')}; "
                f"mean_bal_acc={stage20.get('mean_logistic_balanced_accuracy')}"
            ),
            "blocking_signal": "no transferable abstraction across host-remediation/probe and traffic-block families",
            "branch_reading": "family_transfer_no_go",
        }
    )
    stage21 = stage_data["stage21"]
    rows.append(
        {
            "stage": "21",
            "artifact": stage21.get("label", "stage21"),
            "gate": str(stage21.get("state_objective_gate", "")),
            "runtime_gate": str(stage21.get("runtime_integration_gate", "")),
            "primary_signal": (
                f"deployable_state_candidates={stage21.get('deployable_state_candidates')}; "
                f"state_only_promotable={stage21.get('state_only_promotable_candidates')}; "
                f"action_or_rule_coupled={stage21.get('action_or_rule_coupled_promotable_candidates')}"
            ),
            "blocking_signal": "deployable candidates are narrow traffic_edge agent cells",
            "branch_reading": "partial_clue_not_training_go",
        }
    )
    stage22 = stage_data["stage22"]
    rows.append(
        {
            "stage": "22",
            "artifact": stage22.get("label", "stage22"),
            "gate": str(stage22.get("traffic_objective_transfer_gate", "")),
            "runtime_gate": str(stage22.get("runtime_integration_gate", "")),
            "primary_signal": (
                f"traffic_rows={stage22.get('traffic_rows')}; positives={stage22.get('traffic_positive_rows')}; "
                f"agent_passes={stage22.get('agent_transfer_passes')}; "
                f"target_passes={stage22.get('target_transfer_passes')}"
            ),
            "blocking_signal": "traffic objective fails leave-agent and leave-target transfer",
            "branch_reading": "traffic_objective_transfer_no_go",
        }
    )
    return rows


def metric_pack(summary: dict[str, Any]) -> str:
    method_summary = summary.get("method_summary", {})
    logistic = method_summary.get("logistic_auxiliary_head", {})
    return (
        f"acc={fmt(first_present(logistic, 'mean_accuracy', 'accuracy_mean'))}/"
        f"f1+={fmt(first_present(logistic, 'mean_f1_positive', 'f1_positive_mean'))}/"
        f"bal={fmt(first_present(logistic, 'mean_balanced_accuracy', 'balanced_accuracy_mean'))}/"
        f"auc={fmt(first_present(logistic, 'mean_auroc', 'auroc_mean'))}"
    )


def first_present(mapping: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        if key in mapping:
            return mapping[key]
    return None


def fmt(value: Any) -> str:
    if isinstance(value, (int, float)):
        return f"{float(value):.4f}"
    return str(value)


def build_summary(
    args: argparse.Namespace,
    stage_data: dict[str, dict[str, Any]],
    evidence_rows: list[dict[str, str]],
) -> dict[str, Any]:
    runtime_holds = [row for row in evidence_rows if row["runtime_gate"] == "hold"]
    blocking_rows = [
        row
        for row in evidence_rows
        if "no_go" in row["branch_reading"]
        or "rule_dependency" in row["branch_reading"]
        or "no_added_value" in row["branch_reading"]
    ]
    positive_rows = [
        row
        for row in evidence_rows
        if row["branch_reading"] in {"offline_learnable_but_no_added_value", "partial_clue_not_training_go"}
    ]
    unresolved_runtime_go = [row for row in evidence_rows if row["runtime_gate"] != "hold"]
    if len(runtime_holds) == len(evidence_rows) and not unresolved_runtime_go:
        closure_gate = "close_auxiliary_objective_branch_as_no_go_boundary"
    else:
        closure_gate = "hold_pending_unresolved_runtime_gate"
    return {
        "label": args.label,
        "stage_artifacts": {stage: str(getattr(args, stage)) for stage in DEFAULT_STAGE_PATHS},
        "evidence_rows": len(evidence_rows),
        "positive_evidence_count": len(positive_rows),
        "blocking_evidence_count": len(blocking_rows),
        "runtime_hold_count": len(runtime_holds),
        "unresolved_runtime_go_count": len(unresolved_runtime_go),
        "branch_closure_gate": closure_gate,
        "runtime_integration_gate": "hold",
        "training_gate": "hold",
        "large_evaluation_gate": "hold",
        "recommended_next_action": (
            "stop_current_auxiliary_objective_branch_and_redesign_mission_aware_objective"
            if closure_gate == "close_auxiliary_objective_branch_as_no_go_boundary"
            else "inspect_unresolved_runtime_gate_before_closure"
        ),
        "main_interpretation": (
            "Stages 18-22 form a consistent negative/boundary chain: labels are learnable "
            "offline, but the signal is rule-coupled, fails cross-family transfer, and the "
            "only state-derived traffic clue fails agent/target transfer."
        ),
        "stage_data_digest": {
            "stage18_value_added": stage_data["stage18"].get("value_added_vs_rule_baseline"),
            "stage20_family_transfer_gate": stage_data["stage20"].get("family_transfer_gate"),
            "stage21_deployable_state_candidates": stage_data["stage21"].get("deployable_state_candidates"),
            "stage22_agent_transfer_passes": stage_data["stage22"].get("agent_transfer_passes"),
            "stage22_target_transfer_passes": stage_data["stage22"].get("target_transfer_passes"),
        },
        "command": " ".join(sys.argv),
    }


def write_outputs(out_dir: Path, summary: dict[str, Any], evidence_rows: list[dict[str, str]]) -> None:
    write_csv(out_dir / "m16_auxiliary_branch_closure_evidence.csv", evidence_rows)
    (out_dir / "m16_auxiliary_branch_closure_summary.json").write_text(
        json.dumps(summary, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out_dir / "summary.md").write_text(render_summary_md(summary, evidence_rows), encoding="utf-8")


def write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=EVIDENCE_FIELDS, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def render_summary_md(summary: dict[str, Any], evidence_rows: list[dict[str, str]]) -> str:
    lines = [
        f"# {summary['label']}",
        "",
        f"- evidence_rows: {summary['evidence_rows']}",
        f"- positive_evidence_count: {summary['positive_evidence_count']}",
        f"- blocking_evidence_count: {summary['blocking_evidence_count']}",
        f"- runtime_hold_count: {summary['runtime_hold_count']}",
        f"- branch_closure_gate: {summary['branch_closure_gate']}",
        f"- runtime_integration_gate: {summary['runtime_integration_gate']}",
        f"- training_gate: {summary['training_gate']}",
        f"- large_evaluation_gate: {summary['large_evaluation_gate']}",
        f"- recommended_next_action: {summary['recommended_next_action']}",
        "",
        "## Evidence Chain",
        "",
        "| Stage | Gate | Runtime | Reading | Blocking Signal |",
        "| --- | --- | --- | --- | --- |",
    ]
    for row in evidence_rows:
        lines.append(
            f"| {row['stage']} | `{row['gate']}` | `{row['runtime_gate']}` | "
            f"`{row['branch_reading']}` | {row['blocking_signal']} |"
        )
    lines.extend(["", "## Interpretation", ""])
    lines.append(summary["main_interpretation"])
    lines.append("")
    return "\n".join(lines)


if __name__ == "__main__":
    raise SystemExit(main())
