from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from threading import Event

from cage4_eahmarl.experiments.m7_spec import (
    BaselineSpec,
    ExperimentSpec,
    generate_ablation_specs,
    generate_baseline_specs,
    generate_learning_specs,
    load_m7_config,
    stable_eval_run_id,
    stable_run_id,
)


def _project_root() -> Path:
    return Path(__file__).resolve().parents[1]


def _python() -> str:
    return sys.executable


def learning_commands(spec: ExperimentSpec) -> list[list[str]]:
    root = _project_root()
    train_cmd = [
        _python(),
        str(root / "scripts" / "train.py"),
        "--algorithm",
        spec.algorithm,
        "--updates",
        str(spec.updates),
        "--rollout-steps",
        str(spec.rollout_steps),
        "--episode-steps",
        str(spec.episode_steps),
        "--seed",
        str(spec.seed),
        "--out-dir",
        spec.out_dir,
        "--run-id",
        spec.run_id,
        "--preference-mode",
        spec.preference_mode,
        "--head-mode",
        spec.head_mode,
        "--mediator-mode",
        spec.mediator_mode,
        "--eval-scenario",
        "train",
        "--obs-perturbation",
        spec.obs_perturbation,
        "--graph-mode",
        spec.graph_mode,
        "--graph-encoder",
        spec.graph_encoder,
        "--graph-heads",
        str(spec.graph_heads),
        "--graph-rounds",
        str(spec.graph_rounds),
        "--ablation",
        spec.ablation,
        "--tag",
        spec.tag,
    ]
    if spec.pref_loss_coef > 0.0:
        train_cmd.extend(["--pref-loss-coef", str(spec.pref_loss_coef)])
    if spec.relation_action_penalty_coef > 0.0:
        train_cmd.extend(["--relation-action-penalty-coef", str(spec.relation_action_penalty_coef)])
    if spec.intent_entropy_coef > 0.0 and spec.algorithm in {"hmarl", "graph_hmarl"}:
        train_cmd.extend(["--intent-entropy-coef", str(spec.intent_entropy_coef)])
    if spec.algorithm in {"hmarl", "graph_hmarl"}:
        if spec.intent_balance_coef > 0.0:
            train_cmd.extend(
                [
                    "--intent-balance-coef",
                    str(spec.intent_balance_coef),
                    "--intent-balance-temperature",
                    str(spec.intent_balance_temperature),
                ]
            )
        if spec.intent_margin_coef > 0.0:
            train_cmd.extend(
                [
                    "--intent-margin-coef",
                    str(spec.intent_margin_coef),
                    "--intent-margin-target",
                    str(spec.intent_margin_target),
                ]
            )
        if spec.responsibility_router_mode != "none":
            train_cmd.extend(
                [
                    "--responsibility-router-mode",
                    spec.responsibility_router_mode,
                    "--responsibility-router-alpha",
                    str(spec.responsibility_router_alpha),
                ]
            )
            if spec.responsibility_router_hidden_dim > 0:
                train_cmd.extend(
                    [
                        "--responsibility-router-hidden-dim",
                        str(spec.responsibility_router_hidden_dim),
                    ]
                )
            if spec.responsibility_router_prior_coef > 0.0:
                train_cmd.extend(
                    [
                        "--responsibility-router-prior-coef",
                        str(spec.responsibility_router_prior_coef),
                    ]
                )
    if spec.record_intents:
        train_cmd.append("--record-intents")

    commands = [train_cmd]
    checkpoint = str(Path(spec.out_dir) / spec.run_id / "checkpoint.pt")
    if spec.eval_seed_groups:
        eval_pairs = [
            (
                eval_seed + int(spec.scenario_eval_seed_offsets.get(scenario, 0)),
                str(eval_seed),
                scenario,
            )
            for eval_seed in spec.eval_seed_groups
            for scenario in spec.eval_scenarios
        ]
    else:
        eval_pairs = [
            (
                spec.seed + 1000 + eval_index + int(spec.scenario_eval_seed_offsets.get(scenario, 0)),
                "all",
                scenario,
            )
            for eval_index, scenario in enumerate(spec.eval_scenarios)
        ]
    for eval_seed, eval_seed_group, scenario in eval_pairs:
        eval_run_id = stable_eval_run_id(
            spec.tag,
            spec.algorithm,
            spec.seed,
            eval_seed,
            scenario,
            spec.ablation,
        )
        eval_cmd = [
            _python(),
            str(root / "scripts" / "evaluate.py"),
            "--checkpoint",
            checkpoint,
            "--episodes",
            str(spec.eval_episodes),
            "--episode-steps",
            str(spec.episode_steps),
            "--seed",
            str(eval_seed),
            "--train-seed",
            str(spec.seed),
            "--eval-seed-group",
            eval_seed_group,
            "--out-dir",
            spec.out_dir,
            "--run-id",
            eval_run_id,
            "--preference-mode",
            spec.preference_mode,
            "--head-mode",
            spec.head_mode,
            "--mediator-mode",
            spec.eval_mediator_mode,
            "--eval-scenario",
            scenario,
            "--ablation",
            spec.ablation,
            "--tag",
            spec.tag,
            "--action-selection-topk",
            str(spec.action_selection_topk),
            "--graph-mode",
            spec.graph_mode,
            "--intent-selection-mode",
            spec.intent_selection_mode,
            "--intent-tiebreak-margin",
            str(spec.intent_tiebreak_margin),
            "--scenario4-topology-mask-mode",
            spec.scenario4_topology_mask_mode,
            "--scenario4-role-prior-coef",
            str(spec.scenario4_role_prior_coef),
        ]
        if spec.scenario4_allow_cross_group_host_actions:
            eval_cmd.append("--scenario4-allow-cross-group-host-actions")
        if spec.scenario4_allow_block_mission_critical:
            eval_cmd.append("--scenario4-allow-block-mission-critical")
        if spec.record_intents:
            eval_cmd.append("--record-intents")
        commands.append(eval_cmd)
    return commands


def baseline_command(spec: BaselineSpec) -> list[str]:
    root = _project_root()
    cmd = [
        _python(),
        str(root / "scripts" / "run_rule_baseline.py"),
        "--method",
        spec.method,
        "--episodes",
        str(spec.episodes),
        "--episode-steps",
        str(spec.episode_steps),
        "--seed",
        str(spec.seed),
        "--out-dir",
        spec.out_dir,
        "--run-id",
        spec.run_id,
        "--tag",
        spec.tag,
        "--eval-scenario",
        "baseline",
        "--ablation",
        "baseline",
    ]
    if spec.mediator_mode == "rule":
        cmd.append("--mediator")
    return cmd


def append_common_flags(commands: list[list[str]], overwrite: bool, resume: bool) -> list[list[str]]:
    flagged: list[list[str]] = []
    for command in commands:
        next_command = list(command)
        if overwrite:
            next_command.append("--overwrite")
        if resume:
            next_command.append("--resume")
        flagged.append(next_command)
    return flagged


def command_groups(
    experiment_specs: list[ExperimentSpec],
    baseline_specs: list[BaselineSpec],
    overwrite: bool = False,
    resume: bool = False,
) -> list[list[list[str]]]:
    groups: list[list[list[str]]] = []
    for spec in experiment_specs:
        groups.append(append_common_flags(learning_commands(spec), overwrite=overwrite, resume=resume))
    for spec in baseline_specs:
        groups.append(append_common_flags([baseline_command(spec)], overwrite=overwrite, resume=resume))
    return groups


def _indexed_command_groups(groups: list[list[list[str]]]) -> tuple[list[list[tuple[int, list[str]]]], int]:
    total = sum(len(group) for group in groups)
    index = 0
    indexed: list[list[tuple[int, list[str]]]] = []
    for group in groups:
        next_group: list[tuple[int, list[str]]] = []
        for command in group:
            index += 1
            next_group.append((index, command))
        indexed.append(next_group)
    return indexed, total


def _command_run_id(command: list[str]) -> str | None:
    if "--run-id" not in command:
        return None
    index = command.index("--run-id")
    if index + 1 >= len(command):
        return None
    return command[index + 1]


def _load_run_status(run_dir: Path) -> dict | None:
    status_path = run_dir / "run_status.json"
    if not status_path.exists():
        return None
    try:
        return json.loads(status_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def _required_artifacts(run_type: str | None) -> set[str]:
    if run_type == "train":
        return {"checkpoint.pt", "config.json", "episode.jsonl", "metrics.csv", "run_status.json", "summary.md"}
    if run_type == "evaluation":
        return {"action_selection.jsonl", "config.json", "episode.jsonl", "metrics.csv", "run_status.json", "summary.md"}
    if run_type == "baseline":
        return {"config.json", "episode.jsonl", "metrics.csv", "run_status.json", "summary.md"}
    return {"config.json", "metrics.csv", "run_status.json"}


def _run_is_completed(run_dir: Path) -> bool:
    status = _load_run_status(run_dir)
    if not status or status.get("status") != "completed":
        return False
    run_type = None
    if isinstance(status.get("config"), dict):
        run_type = status["config"].get("run_type")
    required = _required_artifacts(run_type)
    return all((run_dir / name).exists() for name in required)


def _wait_for_running_run(run_dir: Path, wait_seconds: float) -> bool:
    """Wait for a concurrently running run directory to finish.

    Returns True when a running status was observed. The caller re-checks
    completion after the wait and decides whether overwrite is safe.
    """
    observed_running = False
    deadline = time.monotonic() + max(wait_seconds, 0.0)
    while True:
        status = _load_run_status(run_dir)
        if not status or status.get("status") != "running":
            return observed_running
        observed_running = True
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            return observed_running
        print(f"[wait-running] {run_dir}", flush=True)
        time.sleep(min(10.0, remaining))


class BatchCommandError(RuntimeError):
    def __init__(self, failure: dict):
        super().__init__("batch command failed")
        self.failure = failure


def _write_failure(config_tag: str, out_dir: str, failure: dict) -> Path:
    failure_path = Path(out_dir) / f"{config_tag}_batch_failure.json"
    failure_path.write_text(json.dumps(failure, ensure_ascii=False, indent=2), encoding="utf-8")
    return failure_path


def _run_batch_command(
    command: list[str],
    *,
    index: int,
    total: int,
    out_dir: str,
    tag: str,
    overwrite: bool,
    skip_existing: bool,
    dry_run: bool,
    active_run_wait_seconds: float,
    overwrite_running: bool,
) -> None:
    printable = " ".join(command)
    if dry_run:
        print(f"[dry-run {index}/{total}] {printable}")
        return

    run_id = _command_run_id(command)
    if run_id:
        run_dir = Path(out_dir) / run_id
        if not overwrite and skip_existing and _run_is_completed(run_dir):
            print(f"[skip {index}/{total}] {printable}", flush=True)
            return
        if not overwrite and run_dir.exists() and skip_existing and not _run_is_completed(run_dir):
            status = _load_run_status(run_dir)
            if status and status.get("status") == "running":
                _wait_for_running_run(run_dir, active_run_wait_seconds)
                if _run_is_completed(run_dir):
                    print(f"[skip {index}/{total}] {printable}", flush=True)
                    return
                if not overwrite_running:
                    failure = {
                        "status": "failed",
                        "failed_at": datetime.now().isoformat(timespec="seconds"),
                        "index": index,
                        "total": total,
                        "command": command,
                        "returncode": None,
                        "tag": tag,
                        "run_id": run_id,
                        "reason": "active_run_still_running",
                        "run_dir": str(run_dir),
                    }
                    raise BatchCommandError(failure)
            command = list(command)
            if "--overwrite" not in command:
                command.append("--overwrite")
            printable = " ".join(command)
            print(f"[rerun {index}/{total}] {printable}", flush=True)
        else:
            print(f"[run {index}/{total}] {printable}", flush=True)
    else:
        print(f"[run {index}/{total}] {printable}", flush=True)

    try:
        subprocess.run(command, cwd=str(_project_root()), check=True)
    except subprocess.CalledProcessError as exc:
        failure = {
            "status": "failed",
            "failed_at": datetime.now().isoformat(timespec="seconds"),
            "index": index,
            "total": total,
            "command": command,
            "returncode": exc.returncode,
            "tag": tag,
        }
        if run_id:
            failure["run_id"] = run_id
        raise BatchCommandError(failure) from exc


def _run_command_group(
    group: list[tuple[int, list[str]]],
    *,
    total: int,
    out_dir: str,
    tag: str,
    overwrite: bool,
    skip_existing: bool,
    dry_run: bool,
    active_run_wait_seconds: float,
    overwrite_running: bool,
    stop_event: Event | None = None,
) -> None:
    for index, command in group:
        if stop_event is not None and stop_event.is_set():
            return
        _run_batch_command(
            command,
            index=index,
            total=total,
            out_dir=out_dir,
            tag=tag,
            overwrite=overwrite,
            skip_existing=skip_existing,
            dry_run=dry_run,
            active_run_wait_seconds=active_run_wait_seconds,
            overwrite_running=overwrite_running,
        )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default=str(_project_root() / "configs" / "m7_pre_experiment.json"))
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--limit", type=int, default=None)
    parser.add_argument("--include-ablations", action="store_true")
    parser.add_argument("--overwrite", action="store_true")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--stop-on-failure", action="store_true", default=True)
    parser.add_argument(
        "--skip-existing",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Skip commands whose run directory already contains a completed run_status.json (default: true).",
    )
    parser.add_argument(
        "--jobs",
        type=int,
        default=1,
        help="Number of learning/baseline groups to run concurrently. Evaluations within each learning group remain sequential.",
    )
    parser.add_argument(
        "--active-run-wait-seconds",
        type=float,
        default=900.0,
        help="Seconds to wait when a resumable run directory is still marked running before refusing to overwrite it.",
    )
    parser.add_argument(
        "--overwrite-running",
        action="store_true",
        help="Allow overwriting a run directory that is still marked running after the active-run wait.",
    )
    args = parser.parse_args()
    if args.jobs < 1:
        parser.error("--jobs must be >= 1")

    config = load_m7_config(args.config)
    quick = args.limit is not None
    experiment_specs = generate_learning_specs(config, quick=quick)
    if args.include_ablations:
        experiment_specs.extend(generate_ablation_specs(config, quick=quick))
    baseline_specs = generate_baseline_specs(config, quick=quick)

    selected_experiments = experiment_specs[: args.limit] if args.limit is not None else experiment_specs
    selected_baselines = [] if args.limit is not None else baseline_specs

    groups = command_groups(
        selected_experiments,
        selected_baselines,
        overwrite=args.overwrite,
        resume=args.resume,
    )
    indexed_groups, total = _indexed_command_groups(groups)

    if args.dry_run or args.jobs == 1:
        for group in indexed_groups:
            try:
                _run_command_group(
                    group,
                    total=total,
                    out_dir=config.out_dir,
                    tag=config.tag,
                    overwrite=args.overwrite,
                    skip_existing=args.skip_existing,
                    dry_run=args.dry_run,
                    active_run_wait_seconds=args.active_run_wait_seconds,
                    overwrite_running=args.overwrite_running,
                )
            except BatchCommandError as exc:
                failure_path = _write_failure(config.tag, config.out_dir, exc.failure)
                print(f"[failed] wrote {failure_path}", file=sys.stderr)
                if args.stop_on_failure:
                    raise
        return

    stop_event = Event()
    executor = ThreadPoolExecutor(max_workers=args.jobs)
    try:
        futures = [
            executor.submit(
                _run_command_group,
                group,
                total=total,
                out_dir=config.out_dir,
                tag=config.tag,
                overwrite=args.overwrite,
                skip_existing=args.skip_existing,
                dry_run=False,
                active_run_wait_seconds=args.active_run_wait_seconds,
                overwrite_running=args.overwrite_running,
                stop_event=stop_event,
            )
            for group in indexed_groups
        ]
        for future in as_completed(futures):
            try:
                future.result()
            except BatchCommandError as exc:
                failure_path = _write_failure(config.tag, config.out_dir, exc.failure)
                print(f"[failed] wrote {failure_path}", file=sys.stderr)
                if args.stop_on_failure:
                    stop_event.set()
                    for pending in futures:
                        pending.cancel()
                    executor.shutdown(wait=True, cancel_futures=True)
                    raise
    finally:
        executor.shutdown(wait=True, cancel_futures=True)


if __name__ == "__main__":
    main()
