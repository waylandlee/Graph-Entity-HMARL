from __future__ import annotations

import argparse
import csv
import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


FEATURE_FAMILIES: dict[str, tuple[str, ...]] = {
    "agent_action_role_score": (
        "agent",
        "candidate_action_type",
        "target_role_transition",
        "same_target_subnet",
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
    "action_role_score": (
        "candidate_action_type",
        "target_role_transition",
        "same_target_subnet",
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
    "agent_action_role": (
        "agent",
        "candidate_action_type",
        "target_role_transition",
        "same_target_subnet",
    ),
    "action_role": (
        "candidate_action_type",
        "target_role_transition",
        "same_target_subnet",
    ),
    "agent_action_score": (
        "agent",
        "candidate_action_type",
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
    "action_score": (
        "candidate_action_type",
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
    "role_score": (
        "target_role_transition",
        "same_target_subnet",
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
    "history_role": (
        "agent",
        "candidate_action_type",
        "target_role_transition",
        "candidate_vs_baseline_agent_action_history",
    ),
    "score_only": (
        "candidate_rank_bucket",
        "score_delta_bucket",
    ),
}

TARGET_MODE_FIELDS: dict[str, tuple[str, tuple[str, ...]]] = {
    "single_helpful_only": ("single_helpful_target", ("single_harmful_target",)),
    "batch_positive_safe": (
        "batch_positive_safe_target",
        ("single_harmful_target", "batch_positive_harmful_conflict"),
    ),
}


def load_csv(path: Path) -> list[dict[str, Any]]:
    with path.open("r", encoding="utf-8", newline="") as handle:
        return [dict(row) for row in csv.DictReader(handle)]


def build_feature_support_index(
    source_rows: list[dict[str, Any]],
    *,
    target_mode: str,
    source_scope: str = "logged_alternative",
    feature_families: dict[str, tuple[str, ...]] | None = None,
) -> dict[str, dict[str, dict[str, Any]]]:
    families = feature_families or FEATURE_FAMILIES
    positive_field, unsafe_fields = _target_fields(target_mode)
    support: dict[str, dict[str, dict[str, Any]]] = {name: {} for name in families}
    for row in source_rows:
        if not _include_source_row(row, source_scope=source_scope):
            continue
        positive = _bool(row.get(positive_field))
        unsafe = any(_bool(row.get(field)) for field in unsafe_fields)
        for family, fields in families.items():
            key = _feature_key(row, fields)
            entry = support[family].setdefault(
                key,
                {
                    "family": family,
                    "feature_key": key,
                    "source_rows": 0,
                    "source_positive_rows": 0,
                    "source_unsafe_rows": 0,
                    "source_neutral_rows": 0,
                },
            )
            entry["source_rows"] += 1
            if unsafe:
                entry["source_unsafe_rows"] += 1
            elif positive:
                entry["source_positive_rows"] += 1
            else:
                entry["source_neutral_rows"] += 1
    return support


def summarize_source_support(
    support: dict[str, dict[str, dict[str, Any]]],
    *,
    label: str,
) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for family, entries in sorted(support.items()):
        states = Counter(_support_state(entry) for entry in entries.values())
        source_rows = sum(int(entry["source_rows"]) for entry in entries.values())
        positive_rows = sum(int(entry["source_positive_rows"]) for entry in entries.values())
        unsafe_rows = sum(int(entry["source_unsafe_rows"]) for entry in entries.values())
        rows.append(
            {
                "label": label,
                "feature_family": family,
                "source_keys": len(entries),
                "source_rows": source_rows,
                "source_positive_rows": positive_rows,
                "source_unsafe_rows": unsafe_rows,
                "usable_positive_keys": states["usable_positive_support"],
                "mixed_keys": states["mixed_support"],
                "unsafe_only_keys": states["unsafe_support"],
                "neutral_only_keys": states["neutral_only_support"],
                "positive_row_rate": _rate(positive_rows, source_rows),
                "unsafe_row_rate": _rate(unsafe_rows, source_rows),
                "reading": _source_reading(states),
            }
        )
    return rows


def dedupe_candidate_rows(rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
    seen: set[tuple[str, str, str]] = set()
    deduped: list[dict[str, Any]] = []
    for row in rows:
        key = (
            str(row.get("run_label", "")),
            str(row.get("slot_key", "")),
            str(row.get("candidate_index", "")),
        )
        if key in seen:
            continue
        seen.add(key)
        deduped.append(row)
    return deduped


def annotate_candidate_support(
    candidate_rows: list[dict[str, Any]],
    support: dict[str, dict[str, dict[str, Any]]],
    *,
    label: str,
    feature_families: dict[str, tuple[str, ...]] | None = None,
) -> list[dict[str, Any]]:
    families = feature_families or FEATURE_FAMILIES
    deduped = dedupe_candidate_rows(candidate_rows)
    rows: list[dict[str, Any]] = []
    for candidate in deduped:
        for family, fields in sorted(families.items()):
            key = _feature_key(candidate, fields)
            entry = support.get(family, {}).get(key)
            source_rows = int(entry["source_rows"]) if entry else 0
            positive_rows = int(entry["source_positive_rows"]) if entry else 0
            unsafe_rows = int(entry["source_unsafe_rows"]) if entry else 0
            neutral_rows = int(entry["source_neutral_rows"]) if entry else 0
            state = _support_state(entry)
            rows.append(
                {
                    "label": label,
                    "feature_family": family,
                    "feature_key": key,
                    "support_state": state,
                    "source_rows": source_rows,
                    "source_positive_rows": positive_rows,
                    "source_unsafe_rows": unsafe_rows,
                    "source_neutral_rows": neutral_rows,
                    "source_positive_rate": _rate(positive_rows, source_rows),
                    "source_unsafe_rate": _rate(unsafe_rows, source_rows),
                    "run_label": candidate.get("run_label", ""),
                    "slot_key": candidate.get("slot_key", ""),
                    "episode": candidate.get("episode", ""),
                    "step": candidate.get("step", ""),
                    "agent": candidate.get("agent", ""),
                    "baseline_action_type": candidate.get("baseline_action_type", ""),
                    "baseline_target": candidate.get("baseline_target", ""),
                    "candidate_index": candidate.get("candidate_index", ""),
                    "candidate_action_type": candidate.get("candidate_action_type", ""),
                    "candidate_target": candidate.get("candidate_target", ""),
                    "candidate_rank": candidate.get("candidate_rank", ""),
                    "candidate_rank_bucket": candidate.get("candidate_rank_bucket", ""),
                    "score_delta_bucket": candidate.get("score_delta_bucket", ""),
                    "target_role_transition": candidate.get("target_role_transition", ""),
                    "same_target_subnet": candidate.get("same_target_subnet", ""),
                    "candidate_vs_baseline_agent_action_history": candidate.get(
                        "candidate_vs_baseline_agent_action_history", ""
                    ),
                }
            )
    return rows


def summarize_candidate_support_rows(rows: list[dict[str, Any]], *, label: str) -> list[dict[str, Any]]:
    grouped: dict[tuple[str, str], list[dict[str, Any]]] = {}
    for row in rows:
        key = (str(row.get("feature_family", "")), str(row.get("run_label", "")))
        grouped.setdefault(key, []).append(row)
    summaries: list[dict[str, Any]] = []
    for (family, run_label), group_rows in sorted(grouped.items()):
        states = Counter(str(row.get("support_state", "")) for row in group_rows)
        candidate_rows = len(group_rows)
        summaries.append(
            {
                "label": label,
                "feature_family": family,
                "run_label": run_label,
                "candidate_rows": candidate_rows,
                "eligible_slots_with_candidates": len({str(row.get("slot_key", "")) for row in group_rows}),
                "usable_candidate_rows": states["usable_positive_support"],
                "mixed_candidate_rows": states["mixed_support"],
                "unsafe_candidate_rows": states["unsafe_support"],
                "neutral_only_candidate_rows": states["neutral_only_support"],
                "no_source_candidate_rows": states["no_source_support"],
                "usable_candidate_rate": _rate(states["usable_positive_support"], candidate_rows),
                "mixed_candidate_rate": _rate(states["mixed_support"], candidate_rows),
                "unsafe_candidate_rate": _rate(states["unsafe_support"], candidate_rows),
                "no_source_candidate_rate": _rate(states["no_source_support"], candidate_rows),
                "top_usable_profiles": _top_profiles(group_rows, "usable_positive_support"),
                "top_mixed_profiles": _top_profiles(group_rows, "mixed_support"),
                "top_unsafe_profiles": _top_profiles(group_rows, "unsafe_support"),
                "top_no_source_profiles": _top_profiles(group_rows, "no_source_support"),
                "reading": _candidate_reading(states, candidate_rows),
            }
        )
    return summaries


def write_outputs(
    out_dir: Path,
    *,
    config: dict[str, Any],
    source_summary: list[dict[str, Any]],
    candidate_support_rows: list[dict[str, Any]],
    candidate_summary: list[dict[str, Any]],
) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "config.json").write_text(json.dumps(config, indent=2, sort_keys=True), encoding="utf-8")
    _write_csv(out_dir / "target_ranker_feature_source_summary.csv", source_summary)
    _write_csv(out_dir / "target_ranker_feature_support_rows.csv", candidate_support_rows)
    _write_csv(out_dir / "target_ranker_feature_support_summary.csv", candidate_summary)
    _write_report(
        out_dir / "target_ranker_feature_support_audit.md",
        config=config,
        source_summary=source_summary,
        candidate_summary=candidate_summary,
    )


def _target_fields(target_mode: str) -> tuple[str, tuple[str, ...]]:
    try:
        return TARGET_MODE_FIELDS[target_mode]
    except KeyError as exc:
        raise ValueError(f"Unknown target mode: {target_mode}") from exc


def _include_source_row(row: dict[str, Any], *, source_scope: str) -> bool:
    if source_scope == "all":
        return True
    if source_scope != "logged_alternative":
        raise ValueError(f"Unknown source scope: {source_scope}")
    if "ranker_candidate_scope" in row:
        return row.get("ranker_candidate_scope") == "logged_alternative"
    return row.get("candidate_source") == "logged_topk" and not _bool(row.get("candidate_is_baseline_selected"))


def _feature_key(row: dict[str, Any], fields: tuple[str, ...]) -> str:
    return "|".join(str(row.get(field, "")) for field in fields)


def _support_state(entry: dict[str, Any] | None) -> str:
    if not entry or int(entry.get("source_rows", 0)) <= 0:
        return "no_source_support"
    positive = int(entry.get("source_positive_rows", 0))
    unsafe = int(entry.get("source_unsafe_rows", 0))
    if positive > 0 and unsafe == 0:
        return "usable_positive_support"
    if positive > 0 and unsafe > 0:
        return "mixed_support"
    if unsafe > 0:
        return "unsafe_support"
    return "neutral_only_support"


def _source_reading(states: Counter[str]) -> str:
    if states["usable_positive_support"] > 0 and states["mixed_support"] == 0:
        return "source_has_clean_positive_backoff_keys"
    if states["usable_positive_support"] > 0:
        return "source_has_positive_but_conflicted_backoff_keys"
    if states["mixed_support"] > 0:
        return "source_positive_keys_are_conflicted"
    if states["unsafe_support"] > 0:
        return "source_only_unsafe_or_neutral"
    return "source_neutral_only"


def _candidate_reading(states: Counter[str], candidate_rows: int) -> str:
    if candidate_rows == 0:
        return "no_candidate_rows"
    if states["usable_positive_support"] > 0 and states["mixed_support"] == 0 and states["unsafe_support"] == 0:
        return "candidate_rows_have_clean_positive_support"
    if states["usable_positive_support"] > 0:
        return "candidate_rows_have_some_clean_support_but_conflicts"
    if states["mixed_support"] > 0:
        return "candidate_rows_only_conflicted_positive_support"
    if states["unsafe_support"] > 0:
        return "candidate_rows_have_only_unsafe_or_neutral_support"
    if states["neutral_only_support"] > 0:
        return "candidate_rows_have_only_neutral_or_no_source_support"
    return "candidate_rows_have_no_source_support"


def _profile(row: dict[str, Any]) -> str:
    return (
        f"{row.get('agent')}:{row.get('candidate_action_type')}:"
        f"{row.get('baseline_target')}->{row.get('candidate_target')}:"
        f"{row.get('target_role_transition')}:"
        f"{row.get('candidate_rank_bucket')}:{row.get('score_delta_bucket')}"
    )


def _top_profiles(rows: list[dict[str, Any]], state: str, limit: int = 5) -> str:
    return _top_counts(Counter(_profile(row) for row in rows if row.get("support_state") == state), limit=limit)


def _bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    if value in (None, ""):
        return False
    if isinstance(value, (int, float)):
        return bool(value)
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def _rate(count: int, total: int) -> float:
    return 0.0 if total <= 0 else count / total


def _fmt(value: Any) -> str:
    if isinstance(value, float):
        return f"{value:.3f}"
    return str(value)


def _top_counts(counter: Counter[str], limit: int = 5) -> str:
    total = sum(counter.values())
    if total <= 0:
        return ""
    return ";".join(f"{key}:{count}/{total}" for key, count in counter.most_common(limit))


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
    *,
    config: dict[str, Any],
    source_summary: list[dict[str, Any]],
    candidate_summary: list[dict[str, Any]],
) -> None:
    lines = [
        "# Target Ranker Feature Support Audit",
        "",
        "This offline diagnostic checks whether target baseline candidates have source-side outcome support under broader feature families than the strict transfer signatures. It is a support/coverage test only; it does not select actions or train an actor.",
        "",
        f"- source ranker rows: `{config['ranker_rows']}`",
        f"- candidate rows: `{config['candidate_rows']}`",
        f"- target mode: `{config['target_mode']}`",
        f"- source scope: `{config['source_scope']}`",
        "",
        "## Source Support",
        "",
        "| feature family | keys | source rows | positive | unsafe | usable keys | mixed keys | reading |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    for row in source_summary:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["feature_family"]),
                    str(row["source_keys"]),
                    str(row["source_rows"]),
                    str(row["source_positive_rows"]),
                    str(row["source_unsafe_rows"]),
                    str(row["usable_positive_keys"]),
                    str(row["mixed_keys"]),
                    str(row["reading"]),
                ]
            )
            + " |"
        )
    lines.extend(
        [
            "",
            "## Candidate Support",
            "",
            "| feature family | run | candidate rows | usable | mixed | unsafe | no source | reading |",
            "|---|---|---:|---:|---:|---:|---:|---|",
        ]
    )
    for row in candidate_summary:
        lines.append(
            "| "
            + " | ".join(
                [
                    str(row["feature_family"]),
                    str(row["run_label"]),
                    str(row["candidate_rows"]),
                    f"{row['usable_candidate_rows']} ({_fmt(row['usable_candidate_rate'])})",
                    f"{row['mixed_candidate_rows']} ({_fmt(row['mixed_candidate_rate'])})",
                    f"{row['unsafe_candidate_rows']} ({_fmt(row['unsafe_candidate_rate'])})",
                    f"{row['no_source_candidate_rows']} ({_fmt(row['no_source_candidate_rate'])})",
                    str(row["reading"]),
                ]
            )
            + " |"
        )
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Audit feature-family source support for target-ranker candidates.")
    parser.add_argument("--ranker-rows", required=True, type=Path)
    parser.add_argument("--candidate-rows", required=True, type=Path)
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--label", default="target_ranker_feature_support")
    parser.add_argument("--target-mode", choices=sorted(TARGET_MODE_FIELDS), default="single_helpful_only")
    parser.add_argument("--source-scope", choices=("logged_alternative", "all"), default="logged_alternative")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    if args.out_dir.exists() and any(args.out_dir.iterdir()) and not args.overwrite:
        raise SystemExit(f"Output directory exists and is not empty: {args.out_dir}")

    source_rows = load_csv(args.ranker_rows)
    candidate_rows = load_csv(args.candidate_rows)
    support = build_feature_support_index(
        source_rows,
        target_mode=args.target_mode,
        source_scope=args.source_scope,
    )
    source_summary = summarize_source_support(support, label=args.label)
    candidate_support_rows = annotate_candidate_support(
        candidate_rows,
        support,
        label=args.label,
    )
    candidate_summary = summarize_candidate_support_rows(candidate_support_rows, label=args.label)
    config = {
        "ranker_rows": str(args.ranker_rows),
        "candidate_rows": str(args.candidate_rows),
        "label": args.label,
        "target_mode": args.target_mode,
        "source_scope": args.source_scope,
        "feature_families": {name: list(fields) for name, fields in FEATURE_FAMILIES.items()},
        "deduped_candidate_rows": len(dedupe_candidate_rows(candidate_rows)),
        "raw_candidate_rows": len(candidate_rows),
    }
    write_outputs(
        args.out_dir,
        config=config,
        source_summary=source_summary,
        candidate_support_rows=candidate_support_rows,
        candidate_summary=candidate_summary,
    )
    print(json.dumps(candidate_summary, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
