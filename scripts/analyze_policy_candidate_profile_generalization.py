from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


PROFILE_FAMILIES: dict[str, tuple[str, ...]] = {
    "exact_transition": ("transition",),
    "action_role": ("baseline_action_type", "candidate_action_type", "target_role_transition"),
    "action_role_rank": (
        "baseline_action_type",
        "candidate_action_type",
        "target_role_transition",
        "candidate_rank_bucket",
    ),
    "action_role_score": (
        "baseline_action_type",
        "candidate_action_type",
        "target_role_transition",
        "score_delta_bucket",
    ),
    "action_role_rank_score": (
        "baseline_action_type",
        "candidate_action_type",
        "target_role_transition",
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
    "agent_action_role_rank_score": (
        "agent",
        "baseline_action_type",
        "candidate_action_type",
        "target_role_transition",
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
}


def load_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def label_path(value: str) -> tuple[str, Path]:
    if "=" not in value:
        raise argparse.ArgumentTypeError("Expected LABEL=CSV_PATH")
    label, path = value.split("=", 1)
    label = label.strip()
    if not label:
        raise argparse.ArgumentTypeError("LABEL cannot be empty")
    return label, Path(path)


def build_profile_generalization(
    *,
    source_labels: list[str],
    target_label: str,
    source_rows: list[dict[str, str]],
    target_rows: list[dict[str, str]],
    families: list[str],
    min_helpful_rows: int = 1,
    max_harmful_rows: int = 0,
    min_helpful_run_labels: int = 1,
    require_all_clean: bool = True,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    selected_rows: list[dict[str, Any]] = []
    profile_summary: list[dict[str, Any]] = []
    family_summary: list[dict[str, Any]] = []
    source_label = "+".join(source_labels)
    for family in families:
        profiles = clean_positive_profiles(
            source_rows,
            family=family,
            min_helpful_rows=min_helpful_rows,
            max_harmful_rows=max_harmful_rows,
            min_helpful_run_labels=min_helpful_run_labels,
            require_all_clean=require_all_clean,
        )
        source_profile_stats = source_profile_rejection_stats(
            source_rows,
            family=family,
            min_helpful_rows=min_helpful_rows,
            max_harmful_rows=max_harmful_rows,
            min_helpful_run_labels=min_helpful_run_labels,
            require_all_clean=require_all_clean,
        )
        family_selected: list[dict[str, Any]] = []
        for row_id, row in enumerate(target_rows):
            key = profile_key(row, family)
            profile = profiles.get(key)
            if not profile:
                continue
            selected = _selected_row(
                source_label=source_label,
                target_label=target_label,
                family=family,
                profile=profile,
                row_id=row_id,
                row=row,
            )
            selected_rows.append(selected)
            family_selected.append(selected)

        profile_summary.extend(
            _profile_summary_rows(
                source_label=source_label,
                target_label=target_label,
                family=family,
                profiles=profiles,
                selected_rows=family_selected,
            )
        )
        family_summary.append(
            _family_summary_row(
                source_label=source_label,
                target_label=target_label,
                family=family,
                profiles=profiles,
                source_profile_stats=source_profile_stats,
                selected_rows=family_selected,
                target_rows=target_rows,
            )
        )
    return selected_rows, profile_summary, family_summary


def clean_positive_profiles(
    rows: list[dict[str, str]],
    *,
    family: str,
    min_helpful_rows: int = 1,
    max_harmful_rows: int = 0,
    min_helpful_run_labels: int = 1,
    require_all_clean: bool = True,
) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        key = profile_key(row, family)
        if key:
            grouped[key].append(row)

    profiles: dict[str, dict[str, Any]] = {}
    for key, profile_rows in grouped.items():
        helpful = [row for row in profile_rows if row.get("single_intervention_label") == "helpful"]
        harmful = [row for row in profile_rows if row.get("single_intervention_label") == "harmful"]
        clean = [row for row in profile_rows if row.get("causal_evidence_quality") == "clean"]
        helpful_run_labels = sorted({str(row.get("run_label", "")) for row in helpful if row.get("run_label", "")})
        if len(helpful) < min_helpful_rows:
            continue
        if len(harmful) > max_harmful_rows:
            continue
        if len(helpful_run_labels) < min_helpful_run_labels:
            continue
        if require_all_clean and len(clean) != len(profile_rows):
            continue
        deltas = [_float(row.get("single_intervention_return_delta", 0.0)) for row in profile_rows]
        run_labels = sorted({str(row.get("run_label", "")) for row in profile_rows if row.get("run_label", "")})
        profiles[key] = {
            "profile_key": key,
            "source_rows": len(profile_rows),
            "source_helpful_rows": len(helpful),
            "source_harmful_rows": len(harmful),
            "source_neutral_rows": sum(1 for row in profile_rows if row.get("single_intervention_label") == "neutral"),
            "source_run_label_count": len(run_labels),
            "source_run_labels": ";".join(run_labels),
            "source_helpful_run_label_count": len(helpful_run_labels),
            "source_helpful_run_labels": ";".join(helpful_run_labels),
            "source_mean_delta": _mean(deltas),
            "source_min_delta": min(deltas, default=0.0),
            "source_max_delta": max(deltas, default=0.0),
        }
    return profiles


def source_profile_rejection_stats(
    rows: list[dict[str, str]],
    *,
    family: str,
    min_helpful_rows: int = 1,
    max_harmful_rows: int = 0,
    min_helpful_run_labels: int = 1,
    require_all_clean: bool = True,
) -> dict[str, int]:
    grouped: dict[str, list[dict[str, str]]] = defaultdict(list)
    for row in rows:
        key = profile_key(row, family)
        if key:
            grouped[key].append(row)

    stats = {
        "source_total_profiles": len(grouped),
        "source_clean_positive_profiles": 0,
        "source_rejected_no_helpful_profiles": 0,
        "source_rejected_harmful_profiles": 0,
        "source_rejected_insufficient_helpful_run_labels_profiles": 0,
        "source_rejected_unclean_profiles": 0,
    }
    for profile_rows in grouped.values():
        helpful = sum(1 for row in profile_rows if row.get("single_intervention_label") == "helpful")
        harmful = sum(1 for row in profile_rows if row.get("single_intervention_label") == "harmful")
        clean = sum(1 for row in profile_rows if row.get("causal_evidence_quality") == "clean")
        helpful_run_labels = {
            str(row.get("run_label", ""))
            for row in profile_rows
            if row.get("single_intervention_label") == "helpful" and row.get("run_label", "")
        }
        if helpful < min_helpful_rows:
            stats["source_rejected_no_helpful_profiles"] += 1
            continue
        if harmful > max_harmful_rows:
            stats["source_rejected_harmful_profiles"] += 1
            continue
        if len(helpful_run_labels) < min_helpful_run_labels:
            stats["source_rejected_insufficient_helpful_run_labels_profiles"] += 1
            continue
        if require_all_clean and clean != len(profile_rows):
            stats["source_rejected_unclean_profiles"] += 1
            continue
        stats["source_clean_positive_profiles"] += 1
    return stats


def profile_key(row: dict[str, str], family: str) -> str:
    if family not in PROFILE_FAMILIES:
        raise ValueError(f"Unknown profile family: {family}")
    values = []
    for field in PROFILE_FAMILIES[family]:
        value = _transition(row) if field == "transition" else str(row.get(field, ""))
        if value == "":
            return ""
        values.append(f"{field}={value}")
    return "|".join(values)


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    selected_rows: list[dict[str, Any]],
    profile_summary: list[dict[str, Any]],
    family_summary: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    _write_csv(out_dir / "policy_candidate_profile_generalization_rows.csv", selected_rows)
    _write_csv(out_dir / "policy_candidate_profile_generalization_profile_summary.csv", profile_summary)
    _write_csv(out_dir / "policy_candidate_profile_generalization_family_summary.csv", family_summary)
    _write_report(out_dir / "policy_candidate_profile_generalization_audit.md", config, family_summary, profile_summary)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Audit clean-positive policy-candidate profile families across holdout outcome rows."
    )
    parser.add_argument("--source", action="append", required=True, type=label_path, help="LABEL=OUTCOME_ROWS_CSV")
    parser.add_argument("--target", required=True, type=label_path, help="LABEL=OUTCOME_ROWS_CSV")
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--family", action="append", choices=sorted(PROFILE_FAMILIES), help="Profile family to audit")
    parser.add_argument("--min-helpful-rows", type=int, default=1)
    parser.add_argument("--max-harmful-rows", type=int, default=0)
    parser.add_argument("--min-helpful-run-labels", type=int, default=1)
    parser.add_argument("--allow-unclean-source", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise FileExistsError(f"Output directory is not empty: {args.out_dir}")

    source_labels: list[str] = []
    source_rows: list[dict[str, str]] = []
    source_config = []
    for label, path in args.source:
        rows = load_csv(path)
        source_labels.append(label)
        source_rows.extend(rows)
        source_config.append({"label": label, "path": str(path), "rows": len(rows)})
    target_label, target_path = args.target
    target_rows = load_csv(target_path)
    families = args.family or list(PROFILE_FAMILIES)
    selected_rows, profile_summary, family_summary = build_profile_generalization(
        source_labels=source_labels,
        target_label=target_label,
        source_rows=source_rows,
        target_rows=target_rows,
        families=families,
        min_helpful_rows=args.min_helpful_rows,
        max_harmful_rows=args.max_harmful_rows,
        min_helpful_run_labels=args.min_helpful_run_labels,
        require_all_clean=not args.allow_unclean_source,
    )
    config = {
        "sources": source_config,
        "target": {"label": target_label, "path": str(target_path), "rows": len(target_rows)},
        "families": families,
        "min_helpful_rows": args.min_helpful_rows,
        "max_harmful_rows": args.max_harmful_rows,
        "min_helpful_run_labels": args.min_helpful_run_labels,
        "require_all_clean": not args.allow_unclean_source,
        "selected_rows": len(selected_rows),
        "command": " ".join(sys.argv),
    }
    write_outputs(
        args.out_dir,
        config=config,
        selected_rows=selected_rows,
        profile_summary=profile_summary,
        family_summary=family_summary,
    )
    print(json.dumps({"rows": len(selected_rows), "families": len(family_summary)}, sort_keys=True))
    return 0


def _selected_row(
    *,
    source_label: str,
    target_label: str,
    family: str,
    profile: dict[str, Any],
    row_id: int,
    row: dict[str, str],
) -> dict[str, Any]:
    output: dict[str, Any] = {
        "source_label": source_label,
        "target_label": target_label,
        "profile_family": family,
        "profile_key": profile["profile_key"],
        "target_row_id": row_id,
    }
    output.update(profile)
    for key, value in row.items():
        output[f"target_{key}"] = value
    output["target_single_intervention_return_delta"] = _float(row.get("single_intervention_return_delta", 0.0))
    output["target_harmful"] = int(row.get("single_intervention_label") == "harmful")
    output["target_helpful"] = int(row.get("single_intervention_label") == "helpful")
    output["target_neutral"] = int(row.get("single_intervention_label") == "neutral")
    return output


def _profile_summary_rows(
    *,
    source_label: str,
    target_label: str,
    family: str,
    profiles: dict[str, dict[str, Any]],
    selected_rows: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    selected_by_profile: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in selected_rows:
        selected_by_profile[str(row["profile_key"])].append(row)
    rows = []
    for key, profile in sorted(profiles.items()):
        target_profile_rows = selected_by_profile.get(key, [])
        rows.append(
            {
                "source_label": source_label,
                "target_label": target_label,
                "profile_family": family,
                **profile,
                **_target_stats(target_profile_rows),
                "reading": _reading(bool(profiles), target_profile_rows),
            }
        )
    return rows


def _family_summary_row(
    *,
    source_label: str,
    target_label: str,
    family: str,
    profiles: dict[str, dict[str, Any]],
    source_profile_stats: dict[str, int],
    selected_rows: list[dict[str, Any]],
    target_rows: list[dict[str, str]],
) -> dict[str, Any]:
    target_stats = _target_stats(selected_rows)
    profile_counts = Counter(str(row.get("profile_key", "")) for row in selected_rows)
    return {
        "source_label": source_label,
        "target_label": target_label,
        "profile_family": family,
        **source_profile_stats,
        "source_profile_rows": sum(int(profile["source_rows"]) for profile in profiles.values()),
        "source_helpful_rows": sum(int(profile["source_helpful_rows"]) for profile in profiles.values()),
        "source_harmful_rows": sum(int(profile["source_harmful_rows"]) for profile in profiles.values()),
        "target_candidate_rows": len(target_rows),
        **target_stats,
        "top_selected_profiles": ";".join(f"{key}:{count}" for key, count in profile_counts.most_common(5)),
        "reading": _reading(bool(profiles), selected_rows),
    }


def _target_stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    deltas = [_float(row.get("target_single_intervention_return_delta", row.get("single_intervention_return_delta", 0.0))) for row in rows]
    helpful = sum(1 for row in rows if _target_label(row) == "helpful")
    harmful = sum(1 for row in rows if _target_label(row) == "harmful")
    neutral = sum(1 for row in rows if _target_label(row) == "neutral")
    clean = sum(1 for row in rows if _target_clean(row))
    return {
        "target_selected_rows": len(rows),
        "target_helpful_rows": helpful,
        "target_harmful_rows": harmful,
        "target_neutral_rows": neutral,
        "target_clean_rows": clean,
        "target_mean_delta": _mean(deltas),
        "target_min_delta": min(deltas, default=0.0),
        "target_max_delta": max(deltas, default=0.0),
    }


def _reading(has_profiles: bool, target_rows: list[dict[str, Any]]) -> str:
    if not has_profiles:
        return "no_source_clean_positive_profile"
    if not target_rows:
        return "no_target_profile_coverage"
    if any(_target_label(row) == "harmful" for row in target_rows):
        return "target_harmful_nonzero"
    if any(_target_label(row) == "helpful" for row in target_rows):
        return "profile_generalization_positive"
    return "target_clean_but_neutral"


def _target_label(row: dict[str, Any]) -> str:
    return str(row.get("target_single_intervention_label", row.get("single_intervention_label", "")))


def _target_clean(row: dict[str, Any]) -> bool:
    return str(row.get("target_causal_evidence_quality", row.get("causal_evidence_quality", ""))) == "clean"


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
    family_summary: list[dict[str, Any]],
    profile_summary: list[dict[str, Any]],
) -> None:
    lines = [
        "# Policy Candidate Profile Generalization Audit",
        "",
        "This diagnostic builds clean-positive source profiles and checks how those profile families behave on target outcome rows. Target labels are used only for validation, not for selection.",
        "",
        f"- sources: `{', '.join(item['label'] for item in config['sources'])}`",
        f"- target: `{config['target']['label']}`",
        f"- families: `{', '.join(config['families'])}`",
        "",
        "## Family Summary",
        "",
        "| family | clean profiles | rejected helpful runs | rejected harmful | selected | helpful | harmful | neutral | mean delta | reading |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in family_summary:
        lines.append(
            "| {profile_family} | {source_clean_positive_profiles} | "
            "{source_rejected_insufficient_helpful_run_labels_profiles} | {source_rejected_harmful_profiles} | "
            "{target_selected_rows} | {target_helpful_rows} | {target_harmful_rows} | {target_neutral_rows} | "
            "{target_mean_delta:.3f} | {reading} |".format(**row)
        )
    if profile_summary:
        lines.extend(["", "## Top Profiles", ""])
        for row in sorted(
            profile_summary,
            key=lambda item: (int(item.get("target_selected_rows", 0)), str(item.get("profile_key", ""))),
            reverse=True,
        )[:10]:
            lines.append(
                "- `{profile_family}` `{profile_key}`: selected={target_selected_rows}, "
                "helpful={target_helpful_rows}, harmful={target_harmful_rows}, "
                "source_helpful_runs={source_helpful_run_label_count}, "
                "mean_delta={target_mean_delta:.3f}, reading={reading}".format(**row)
            )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


if __name__ == "__main__":
    raise SystemExit(main())
