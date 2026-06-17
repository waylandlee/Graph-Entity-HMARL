from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def clean_positive_transitions(
    source_rows: list[dict[str, str]],
    *,
    min_helpful_rows: int = 1,
    max_harmful_rows: int = 0,
    require_all_clean: bool = True,
) -> dict[str, dict[str, Any]]:
    by_transition: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in source_rows:
        transition = _transition(row)
        if transition:
            by_transition[transition].append(row)

    profiles: dict[str, dict[str, Any]] = {}
    for transition, rows in by_transition.items():
        helpful = [row for row in rows if row.get("single_intervention_label") == "helpful"]
        harmful = [row for row in rows if row.get("single_intervention_label") == "harmful"]
        clean = [row for row in rows if row.get("causal_evidence_quality") == "clean"]
        if len(helpful) < min_helpful_rows:
            continue
        if len(harmful) > max_harmful_rows:
            continue
        if require_all_clean and len(clean) != len(rows):
            continue
        profiles[transition] = {
            "transition": transition,
            "source_rows": len(rows),
            "source_helpful_rows": len(helpful),
            "source_harmful_rows": len(harmful),
            "source_neutral_rows": sum(1 for row in rows if row.get("single_intervention_label") == "neutral"),
            "source_mean_delta": _mean([_float(row.get("single_intervention_return_delta", 0.0)) for row in rows]),
            "source_min_delta": min((_float(row.get("single_intervention_return_delta", 0.0)) for row in rows), default=0.0),
            "source_max_delta": max((_float(row.get("single_intervention_return_delta", 0.0)) for row in rows), default=0.0),
        }
    return profiles


def build_profile_transfer_rows(
    *,
    source_label: str,
    target_label: str,
    source_rows: list[dict[str, str]],
    target_replacement_rows: list[dict[str, str]],
    min_helpful_rows: int = 1,
    max_harmful_rows: int = 0,
    require_all_clean: bool = True,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    profiles = clean_positive_transitions(
        source_rows,
        min_helpful_rows=min_helpful_rows,
        max_harmful_rows=max_harmful_rows,
        require_all_clean=require_all_clean,
    )
    transfer_rows: list[dict[str, Any]] = []
    decisions: list[dict[str, Any]] = []
    for row_id, row in enumerate(target_replacement_rows):
        transition = _transition(row)
        profile = profiles.get(transition)
        selected = profile is not None
        decision = {
            "source_label": source_label,
            "target_label": target_label,
            "target_row_id": row_id,
            "transition": transition,
            "selected": int(selected),
            "selection_reason": "clean_positive_transition" if selected else "no_clean_positive_source_profile",
        }
        if profile:
            decision.update(profile)
            transfer_rows.append(_transfer_row(source_label, target_label, row_id, row, profile))
        decisions.append(decision)
    summary = [_summary_row(source_label, target_label, profiles, decisions, transfer_rows)]
    return transfer_rows, decisions, summary


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    transfer_rows: list[dict[str, Any]],
    decisions: list[dict[str, Any]],
    summary: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _write_csv(out_dir / "policy_candidate_profile_transfer_rows.csv", transfer_rows)
    _write_csv(out_dir / "policy_candidate_profile_transfer_decisions.csv", decisions)
    _write_csv(out_dir / "policy_candidate_profile_transfer_summary.csv", summary)
    _write_report(out_dir / "policy_candidate_profile_transfer_audit.md", config, summary, transfer_rows)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Transfer clean-positive policy-candidate target profiles from source outcomes to target replacement rows."
    )
    parser.add_argument("--source-label", required=True)
    parser.add_argument("--source-outcome-rows", required=True, type=Path)
    parser.add_argument("--target-label", required=True)
    parser.add_argument("--target-replacement-rows", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--min-helpful-rows", type=int, default=1)
    parser.add_argument("--max-harmful-rows", type=int, default=0)
    parser.add_argument("--allow-unclean-source", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    source_rows = load_csv(args.source_outcome_rows)
    target_rows = load_csv(args.target_replacement_rows)
    transfer_rows, decisions, summary = build_profile_transfer_rows(
        source_label=args.source_label,
        target_label=args.target_label,
        source_rows=source_rows,
        target_replacement_rows=target_rows,
        min_helpful_rows=args.min_helpful_rows,
        max_harmful_rows=args.max_harmful_rows,
        require_all_clean=not args.allow_unclean_source,
    )
    config = {
        "source_label": args.source_label,
        "source_outcome_rows": str(args.source_outcome_rows),
        "target_label": args.target_label,
        "target_replacement_rows": str(args.target_replacement_rows),
        "min_helpful_rows": args.min_helpful_rows,
        "max_harmful_rows": args.max_harmful_rows,
        "require_all_clean": not args.allow_unclean_source,
        "source_rows": len(source_rows),
        "target_rows": len(target_rows),
        "selected_rows": len(transfer_rows),
        "command": " ".join(sys.argv),
    }
    write_outputs(
        args.out_dir,
        config=config,
        transfer_rows=transfer_rows,
        decisions=decisions,
        summary=summary,
    )
    print(json.dumps(summary[0], sort_keys=True))
    return 0


def _transfer_row(
    source_label: str,
    target_label: str,
    row_id: int,
    row: dict[str, str],
    profile: dict[str, Any],
) -> dict[str, Any]:
    output = dict(row)
    output["label"] = f"{source_label}_to_{target_label}"
    output["source_profile_label"] = source_label
    output["target_profile_label"] = target_label
    output["target_row_id"] = row_id
    output["profile_transition"] = profile["transition"]
    output["source_profile_rows"] = profile["source_rows"]
    output["source_profile_helpful_rows"] = profile["source_helpful_rows"]
    output["source_profile_harmful_rows"] = profile["source_harmful_rows"]
    output["source_profile_neutral_rows"] = profile["source_neutral_rows"]
    output["source_profile_mean_delta"] = profile["source_mean_delta"]
    output["source_profile_min_delta"] = profile["source_min_delta"]
    output["source_profile_max_delta"] = profile["source_max_delta"]
    output["replacement_attribution_confidence"] = "policy_candidate_profile_transfer"
    output["replacement_cost_label"] = "profile_transfer_unverified"
    output["candidate_source"] = "clean_positive_policy_candidate_profile"
    return output


def _summary_row(
    source_label: str,
    target_label: str,
    profiles: dict[str, dict[str, Any]],
    decisions: list[dict[str, Any]],
    transfer_rows: list[dict[str, Any]],
) -> dict[str, Any]:
    selected_profiles = sorted({str(row.get("profile_transition", "")) for row in transfer_rows})
    source_helpful = sum(int(profile["source_helpful_rows"]) for profile in profiles.values())
    source_harmful = sum(int(profile["source_harmful_rows"]) for profile in profiles.values())
    transitions = Counter(str(row.get("profile_transition", "")) for row in transfer_rows)
    return {
        "source_label": source_label,
        "target_label": target_label,
        "source_clean_positive_profiles": len(profiles),
        "source_helpful_rows": source_helpful,
        "source_harmful_rows": source_harmful,
        "target_candidate_rows": len(decisions),
        "selected_rows": len(transfer_rows),
        "selected_profiles": ";".join(selected_profiles),
        "top_selected_profiles": ";".join(f"{key}:{count}" for key, count in transitions.most_common(5)),
        "reading": _reading(profiles, transfer_rows),
    }


def _reading(profiles: dict[str, dict[str, Any]], transfer_rows: list[dict[str, Any]]) -> str:
    if not profiles:
        return "no_clean_positive_source_profile"
    if not transfer_rows:
        return "no_target_profile_coverage"
    return "profile_transfer_replay_candidate"


def _transition(row: dict[str, str]) -> str:
    transition = str(row.get("transition", ""))
    if transition:
        return transition
    baseline_label = str(row.get("baseline_action_label", ""))
    candidate_label = str(row.get("candidate_action_label", ""))
    if baseline_label and candidate_label:
        return f"{baseline_label}->{candidate_label}"
    return ""


def _float(value: Any, default: float = 0.0) -> float:
    try:
        if value == "":
            return default
        return float(value)
    except (TypeError, ValueError):
        return default


def _mean(values: list[float]) -> float:
    return 0.0 if not values else sum(values) / len(values)


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fieldnames: list[str] = []
    for row in rows:
        for key in row:
            if key not in fieldnames:
                fieldnames.append(key)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def _write_report(
    path: Path,
    config: dict[str, Any],
    summary: list[dict[str, Any]],
    transfer_rows: list[dict[str, Any]],
) -> None:
    row = summary[0] if summary else {}
    lines = [
        "# Policy Candidate Profile Transfer",
        "",
        "This audit transfers source clean-positive exact target transitions to target policy-candidate rows.",
        "",
        "## Summary",
        "",
        f"- source: `{config['source_label']}`",
        f"- target: `{config['target_label']}`",
        f"- source clean-positive profiles: `{row.get('source_clean_positive_profiles', 0)}`",
        f"- selected rows: `{row.get('selected_rows', 0)}`",
        f"- selected profiles: `{row.get('selected_profiles', '')}`",
        f"- reading: `{row.get('reading', '')}`",
        "",
        "## Selected Examples",
        "",
    ]
    for selected in transfer_rows[:10]:
        lines.append(
            "- "
            f"e{selected.get('episode')} s{selected.get('step')} "
            f"`{selected.get('baseline_action_label')}` -> `{selected.get('candidate_action_label')}` "
            f"source mean delta `{float(selected.get('source_profile_mean_delta', 0.0)):.3f}`"
        )
    if not transfer_rows:
        lines.append("- none")
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
