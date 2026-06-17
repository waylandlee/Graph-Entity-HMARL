from __future__ import annotations

import argparse
import csv
import json
from dataclasses import dataclass
from pathlib import Path
import sys
from typing import Iterable

import torch

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from cage4_eahmarl.models.flat_policy import CentralCritic, FlatActorCritic  # noqa: E402
from cage4_eahmarl.models.hierarchical_policy import (  # noqa: E402
    GraphHierarchicalActorCritic,
    HierarchicalActorCritic,
)


ACTOR_HEAD_PREFIXES = (
    "intent_head.",
    "action_head.",
    "personal_intent_heads.",
    "personal_action_heads.",
    "responsibility_router.",
)
SHARED_ACTOR_PREFIXES = (
    "encoder.",
    "obs_encoder.",
    "graph_encoder.",
    "preference_proj.",
)
CRITIC_HEAD_PREFIXES = (
    "critic.",
    "critic_aux_head.",
)
CRITIC_GRAPH_PREFIXES = ("critic_graph_encoder.",)


@dataclass(frozen=True)
class CheckpointSpec:
    label: str
    path: Path


def parse_checkpoint_spec(value: str) -> CheckpointSpec:
    if "=" not in value:
        raise argparse.ArgumentTypeError("checkpoint must be LABEL=PATH")
    label, path = value.split("=", 1)
    label = label.strip()
    if not label:
        raise argparse.ArgumentTypeError("checkpoint label must be non-empty")
    return CheckpointSpec(label=label, path=Path(path))


def parse_pair(value: str) -> tuple[str, str]:
    if ":" not in value:
        raise argparse.ArgumentTypeError("pair must be REFERENCE_LABEL:CANDIDATE_LABEL")
    left, right = value.split(":", 1)
    left = left.strip()
    right = right.strip()
    if not left or not right:
        raise argparse.ArgumentTypeError("pair labels must be non-empty")
    return left, right


def param_group(name: str) -> str:
    if name.startswith(CRITIC_GRAPH_PREFIXES):
        return "critic_graph_encoder"
    if name.startswith(CRITIC_HEAD_PREFIXES):
        return "critic_head"
    if name.startswith(ACTOR_HEAD_PREFIXES):
        return "actor_heads"
    if name.startswith(SHARED_ACTOR_PREFIXES):
        return "shared_actor_encoder"
    return "other"


def load_checkpoint(path: Path) -> dict:
    return torch.load(path, map_location="cpu", weights_only=False)


def state_dict_from_checkpoint(checkpoint: dict) -> dict[str, torch.Tensor]:
    state = checkpoint.get("state_dict") or checkpoint.get("policy_state_dict")
    if not isinstance(state, dict):
        raise ValueError("checkpoint has no state_dict")
    return {
        str(name): tensor.detach().cpu().float()
        for name, tensor in state.items()
        if isinstance(tensor, torch.Tensor) and tensor.is_floating_point()
    }


def build_initial_state(checkpoint: dict) -> dict[str, torch.Tensor]:
    seed = int(checkpoint.get("seed", 0) or 0)
    torch.manual_seed(seed)
    algorithm = str(checkpoint.get("algorithm", ""))
    obs_dim = int(checkpoint["obs_dim"])
    action_dim = int(checkpoint["action_dim"])
    if algorithm in {"ippo", "mappo"}:
        policy = FlatActorCritic(obs_dim, action_dim)
        if algorithm == "mappo":
            _ = CentralCritic(obs_dim * len(checkpoint.get("agent_ids") or []))
    elif algorithm == "hmarl":
        policy = HierarchicalActorCritic(
            obs_dim,
            action_dim,
            head_mode=str(checkpoint.get("head_mode", "shared")),
            agent_ids=list(checkpoint.get("agent_ids") or []),
            responsibility_router_mode=str(checkpoint.get("responsibility_router_mode", "none")),
            responsibility_router_alpha=float(checkpoint.get("responsibility_router_alpha", 0.0) or 0.0),
            responsibility_router_hidden_dim=_optional_int(checkpoint.get("responsibility_router_hidden_dim")),
        )
    elif algorithm == "graph_hmarl":
        critic_graph_encoder = None
        if str(checkpoint.get("critic_graph_mode", "same")) != "same":
            critic_graph_encoder = str(checkpoint.get("critic_graph_encoder", checkpoint.get("graph_encoder", "simple")))
            if critic_graph_encoder == "same":
                critic_graph_encoder = str(checkpoint.get("graph_encoder", "simple"))
        policy = GraphHierarchicalActorCritic(
            obs_dim,
            action_dim,
            head_mode=str(checkpoint.get("head_mode", "shared")),
            agent_ids=list(checkpoint.get("agent_ids") or []),
            graph_encoder=str(checkpoint.get("graph_encoder", "simple")),
            critic_graph_encoder=critic_graph_encoder,
            graph_heads=int(checkpoint.get("graph_heads", 4) or 4),
            graph_rounds=int(checkpoint.get("graph_rounds", 1) or 1),
            responsibility_router_mode=str(checkpoint.get("responsibility_router_mode", "none")),
            responsibility_router_alpha=float(checkpoint.get("responsibility_router_alpha", 0.0) or 0.0),
            responsibility_router_hidden_dim=_optional_int(checkpoint.get("responsibility_router_hidden_dim")),
        )
    else:
        raise ValueError(f"unsupported algorithm for initial reconstruction: {algorithm}")
    return {
        name: tensor.detach().cpu().float()
        for name, tensor in policy.state_dict().items()
        if isinstance(tensor, torch.Tensor) and tensor.is_floating_point()
    }


def _optional_int(value: object) -> int | None:
    if value in (None, "", 0, "0"):
        return None
    return int(value)


def summarize_drift(
    reference: dict[str, torch.Tensor],
    candidate: dict[str, torch.Tensor],
    *,
    comparison: str,
) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    names = sorted(set(reference) | set(candidate))
    per_param: list[dict[str, object]] = []
    accum: dict[str, dict[str, float | int]] = {}
    for name in names:
        group = param_group(name)
        group_acc = accum.setdefault(
            group,
            {
                "common_tensors": 0,
                "reference_only_tensors": 0,
                "candidate_only_tensors": 0,
                "changed_tensors": 0,
                "param_count": 0,
                "delta_sq_sum": 0.0,
                "reference_sq_sum": 0.0,
                "candidate_sq_sum": 0.0,
                "max_abs_delta": 0.0,
            },
        )
        left = reference.get(name)
        right = candidate.get(name)
        if left is None:
            group_acc["candidate_only_tensors"] += 1
            per_param.append(_missing_row(comparison, group, name, "candidate_only", right))
            continue
        if right is None:
            group_acc["reference_only_tensors"] += 1
            per_param.append(_missing_row(comparison, group, name, "reference_only", left))
            continue
        if tuple(left.shape) != tuple(right.shape):
            group_acc["reference_only_tensors"] += 1
            group_acc["candidate_only_tensors"] += 1
            per_param.append(
                {
                    "comparison": comparison,
                    "group": group,
                    "parameter": name,
                    "status": "shape_mismatch",
                    "shape": f"{tuple(left.shape)} != {tuple(right.shape)}",
                    "param_count": "",
                    "l2_delta": "",
                    "reference_l2": _l2(left),
                    "candidate_l2": _l2(right),
                    "relative_l2_delta": "",
                    "max_abs_delta": "",
                }
            )
            continue
        delta = right - left
        param_count = int(delta.numel())
        l2_delta = _l2(delta)
        reference_l2 = _l2(left)
        candidate_l2 = _l2(right)
        max_abs_delta = float(delta.abs().max().item()) if param_count else 0.0
        group_acc["common_tensors"] += 1
        group_acc["param_count"] += param_count
        group_acc["delta_sq_sum"] += float(torch.sum(delta * delta).item())
        group_acc["reference_sq_sum"] += float(torch.sum(left * left).item())
        group_acc["candidate_sq_sum"] += float(torch.sum(right * right).item())
        group_acc["max_abs_delta"] = max(float(group_acc["max_abs_delta"]), max_abs_delta)
        if max_abs_delta > 1e-8:
            group_acc["changed_tensors"] += 1
        per_param.append(
            {
                "comparison": comparison,
                "group": group,
                "parameter": name,
                "status": "common",
                "shape": tuple(left.shape),
                "param_count": param_count,
                "l2_delta": l2_delta,
                "reference_l2": reference_l2,
                "candidate_l2": candidate_l2,
                "relative_l2_delta": _safe_ratio(l2_delta, reference_l2),
                "max_abs_delta": max_abs_delta,
            }
        )
    group_rows = []
    for group, values in sorted(accum.items()):
        l2_delta = float(values["delta_sq_sum"]) ** 0.5
        reference_l2 = float(values["reference_sq_sum"]) ** 0.5
        candidate_l2 = float(values["candidate_sq_sum"]) ** 0.5
        group_rows.append(
            {
                "comparison": comparison,
                "group": group,
                "common_tensors": int(values["common_tensors"]),
                "reference_only_tensors": int(values["reference_only_tensors"]),
                "candidate_only_tensors": int(values["candidate_only_tensors"]),
                "changed_tensors": int(values["changed_tensors"]),
                "param_count": int(values["param_count"]),
                "l2_delta": l2_delta,
                "reference_l2": reference_l2,
                "candidate_l2": candidate_l2,
                "relative_l2_delta": _safe_ratio(l2_delta, reference_l2),
                "max_abs_delta": float(values["max_abs_delta"]),
            }
        )
    return group_rows, per_param


def _missing_row(comparison: str, group: str, name: str, status: str, tensor: torch.Tensor | None) -> dict[str, object]:
    return {
        "comparison": comparison,
        "group": group,
        "parameter": name,
        "status": status,
        "shape": "" if tensor is None else tuple(tensor.shape),
        "param_count": "" if tensor is None else int(tensor.numel()),
        "l2_delta": "",
        "reference_l2": "" if tensor is None else _l2(tensor),
        "candidate_l2": "" if tensor is None else _l2(tensor),
        "relative_l2_delta": "",
        "max_abs_delta": "",
    }


def _l2(tensor: torch.Tensor) -> float:
    return float(torch.linalg.vector_norm(tensor.reshape(-1)).item())


def _safe_ratio(numerator: float, denominator: float) -> float:
    return float(numerator / denominator) if denominator > 1e-12 else 0.0


def write_csv(path: Path, rows: Iterable[dict[str, object]]) -> None:
    rows = list(rows)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def write_audit(path: Path, group_rows: list[dict[str, object]], specs: list[CheckpointSpec]) -> None:
    lines = [
        "# Actor/Critic Drift Audit",
        "",
        "This is an offline diagnostic. It does not prove a policy improvement; it checks whether Hetero critic-side runs also moved actor-path parameters enough to justify a conservative frozen-actor gate.",
        "",
        "## Inputs",
        "",
    ]
    for spec in specs:
        lines.append(f"- `{spec.label}`: `{spec.path}`")
    lines.extend(["", "## Group Summary", ""])
    lines.append(
        "| comparison | group | common | ref-only | cand-only | changed | params | rel_l2_delta | max_abs_delta | reading |"
    )
    lines.append("| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |")
    for row in group_rows:
        lines.append(
            "| {comparison} | {group} | {common_tensors} | {reference_only_tensors} | "
            "{candidate_only_tensors} | {changed_tensors} | {param_count} | {rel:.6f} | {max_abs:.6f} | {reading} |".format(
                **row,
                rel=float(row["relative_l2_delta"]),
                max_abs=float(row["max_abs_delta"]),
                reading=reading_for_group(row),
            )
        )
    lines.extend(
        [
            "",
            "## Gate Reading",
            "",
            "- Actor-path drift is a diagnostic for whether the supposedly critic-side experiment is also changing the deployed policy surface.",
            "- If pairwise Hetero-vs-dynamic actor drift is non-trivial while seed-level returns diverge, the next small gate should be a frozen-actor/value-only or lower policy-loss diagnostic before any actor integration.",
            "- Critic-graph-only drift is expected for Hetero critic runs and should not be interpreted as actor evidence.",
            "",
        ]
    )
    path.write_text("\n".join(lines), encoding="utf-8")


def reading_for_group(row: dict[str, object]) -> str:
    group = str(row["group"])
    rel = float(row["relative_l2_delta"])
    if group == "critic_graph_encoder":
        if int(row["common_tensors"]) == 0 and int(row["candidate_only_tensors"]) > 0:
            return "hetero_only_critic_graph"
        return "critic_graph_specific"
    if group in {"actor_heads", "shared_actor_encoder"}:
        if rel >= 0.25:
            return "large_actor_path_divergence"
        if rel >= 0.05:
            return "nontrivial_actor_path_divergence"
        if rel > 0.0:
            return "small_actor_path_divergence"
        return "no_actor_path_divergence"
    if group == "critic_head":
        if rel >= 0.25:
            return "large_critic_head_divergence"
        if rel >= 0.05:
            return "nontrivial_critic_head_divergence"
        return "small_or_no_critic_head_divergence"
    return "diagnostic_only"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--checkpoint", action="append", type=parse_checkpoint_spec, required=True)
    parser.add_argument("--pair", action="append", type=parse_pair, default=[])
    parser.add_argument("--compare-to-initial", action="store_true")
    parser.add_argument("--out-dir", required=True)
    args = parser.parse_args()

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    checkpoints = {spec.label: load_checkpoint(spec.path) for spec in args.checkpoint}
    states = {label: state_dict_from_checkpoint(ckpt) for label, ckpt in checkpoints.items()}

    group_rows: list[dict[str, object]] = []
    param_rows: list[dict[str, object]] = []
    for left, right in args.pair:
        if left not in states or right not in states:
            raise ValueError(f"unknown pair labels: {left}:{right}")
        rows, params = summarize_drift(states[left], states[right], comparison=f"{left}__vs__{right}")
        group_rows.extend(rows)
        param_rows.extend(params)
    if args.compare_to_initial:
        for label, checkpoint in checkpoints.items():
            initial = build_initial_state(checkpoint)
            rows, params = summarize_drift(initial, states[label], comparison=f"initial__vs__{label}")
            group_rows.extend(rows)
            param_rows.extend(params)

    write_csv(out_dir / "drift_group_summary.csv", group_rows)
    write_csv(out_dir / "drift_parameter_summary.csv", param_rows)
    write_audit(out_dir / "actor_critic_drift_audit.md", group_rows, list(args.checkpoint))
    (out_dir / "config.json").write_text(
        json.dumps(
            {
                "checkpoints": {spec.label: str(spec.path) for spec in args.checkpoint},
                "pairs": [f"{left}:{right}" for left, right in args.pair],
                "compare_to_initial": bool(args.compare_to_initial),
            },
            indent=2,
            sort_keys=True,
        ),
        encoding="utf-8",
    )
    print(json.dumps({"comparisons": len({row["comparison"] for row in group_rows}), "groups": len(group_rows)}))


if __name__ == "__main__":
    main()
