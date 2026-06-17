from __future__ import annotations

import csv
from datetime import datetime
import json
from pathlib import Path
import shutil
import sys
import time
from typing import Any


class RunLogger:
    ARTIFACT_NAMES = {
        "checkpoint.pt",
        "action_selection.jsonl",
        "config.json",
        "episode.jsonl",
        "mediator.jsonl",
        "metrics.csv",
        "run_status.json",
        "summary.md",
    }

    def __init__(
        self,
        root: Path | str,
        run_id: str | None = None,
        overwrite: bool = False,
        resume: bool = False,
    ):
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.run_id = run_id or f"run_{timestamp}"
        self.run_dir = Path(root) / self.run_id
        self._prepare_run_dir(overwrite=overwrite, resume=resume)
        self.run_dir.mkdir(parents=True, exist_ok=True)
        self.episode_jsonl = self.run_dir / "episode.jsonl"
        self.mediator_jsonl = self.run_dir / "mediator.jsonl"
        self.action_selection_jsonl = self.run_dir / "action_selection.jsonl"
        self.metrics_csv = self.run_dir / "metrics.csv"
        self.summary_md = self.run_dir / "summary.md"
        self.status_json = self.run_dir / "run_status.json"

    def _prepare_run_dir(self, overwrite: bool, resume: bool) -> None:
        if not self.run_dir.exists():
            return
        has_artifacts = any((self.run_dir / name).exists() for name in self.ARTIFACT_NAMES)
        if not has_artifacts:
            return
        if overwrite:
            self._remove_existing_run_dir()
            return
        if resume:
            return
        raise FileExistsError(
            f"Run directory already exists and contains artifacts: {self.run_dir}. "
            "Use --overwrite to replace it."
        )

    def _remove_existing_run_dir(self) -> None:
        for attempt in range(5):
            try:
                shutil.rmtree(self.run_dir)
                return
            except FileNotFoundError:
                return
            except OSError:
                if attempt == 4:
                    raise
                time.sleep(0.2 * (attempt + 1))

    def write_config(self, config: dict[str, Any]) -> None:
        (self.run_dir / "config.json").write_text(
            json.dumps(config, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def mark_running(self, command: str, config: dict[str, Any]) -> None:
        self._write_status(
            {
                "status": "running",
                "started_at": datetime.now().isoformat(timespec="seconds"),
                "finished_at": None,
                "command": command,
                "config": config,
                "error_message": None,
                "artifact_checks": self.artifact_checks(),
            }
        )

    def mark_completed(self, extra_checks: dict[str, Any] | None = None) -> None:
        status = self._read_status()
        checks = self.artifact_checks()
        if extra_checks:
            checks.update(extra_checks)
        status.update(
            {
                "status": "completed",
                "finished_at": datetime.now().isoformat(timespec="seconds"),
                "error_message": None,
                "artifact_checks": checks,
            }
        )
        self._write_status(status)

    def mark_failed(self, error_message: str) -> None:
        status = self._read_status()
        status.update(
            {
                "status": "failed",
                "finished_at": datetime.now().isoformat(timespec="seconds"),
                "error_message": error_message,
                "artifact_checks": self.artifact_checks(),
            }
        )
        self._write_status(status)

    def install_exception_hook(self) -> None:
        previous_hook = sys.excepthook

        def hook(exc_type, exc_value, traceback):
            self.mark_failed(str(exc_value))
            previous_hook(exc_type, exc_value, traceback)

        sys.excepthook = hook

    def artifact_checks(self) -> dict[str, bool]:
        return {
            "config_exists": (self.run_dir / "config.json").exists(),
            "metrics_exists": self.metrics_csv.exists(),
            "episode_jsonl_exists": self.episode_jsonl.exists(),
            "mediator_jsonl_exists": self.mediator_jsonl.exists(),
            "action_selection_jsonl_exists": self.action_selection_jsonl.exists(),
            "summary_exists": self.summary_md.exists(),
            "checkpoint_exists": (self.run_dir / "checkpoint.pt").exists(),
        }

    def _read_status(self) -> dict[str, Any]:
        if not self.status_json.exists():
            return {
                "status": "unknown",
                "started_at": None,
                "finished_at": None,
                "command": None,
                "config": {},
                "error_message": None,
                "artifact_checks": self.artifact_checks(),
            }
        return json.loads(self.status_json.read_text(encoding="utf-8"))

    def _write_status(self, status: dict[str, Any]) -> None:
        self.status_json.write_text(
            json.dumps(status, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def append_jsonl(self, path: Path, record: dict[str, Any]) -> None:
        with path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record, ensure_ascii=False) + "\n")

    def log_episode(self, record: dict[str, Any]) -> None:
        self.append_jsonl(self.episode_jsonl, record)

    def log_mediator(self, record: dict[str, Any]) -> None:
        self.append_jsonl(self.mediator_jsonl, record)

    def log_action_selection(self, record: dict[str, Any]) -> None:
        self.append_jsonl(self.action_selection_jsonl, record)

    def write_metrics(self, rows: list[dict[str, Any]]) -> None:
        if not rows:
            return
        base_fieldnames = [
            "episode",
            "steps",
            "done_reason",
            "total_return",
            "sum_agent_return",
            "mean_agent_return",
            "step_mean_reward_score",
            "invalid_action_rate",
            "mediator_intervention_rate",
            "mission_preference_violation_rate",
            "authority_violation_rate",
            "mission_critical_block_rate",
            "traffic_conflict_rate",
            "mediator_changed_traffic_rate",
            "preference_block_violation_rate",
            "blocked_by_preference_guard_rate",
            "restore_after_block_guard_rate",
            "allow_after_block_guard_rate",
            "soft_penalty_candidate_rate",
            "soft_penalty_selected_rate",
            "topk_mediator_replacement_rate",
            "topk_selected_rank_mean",
            "topk_critical_block_avoided_rate",
            "topk_fallback_sleep_rate",
            "topk_action_deviation_cost",
            "pref_loss_coef",
            "pref_loss_value",
            "intent_entropy_coef",
            "train_intent_entropy",
            "weighted_intent_entropy_bonus",
            "intent_balance_coef",
            "intent_balance_temperature",
            "intent_balance_loss",
            "weighted_intent_balance_loss",
            "intent_margin_coef",
            "intent_margin_target",
            "intent_margin_loss",
            "weighted_intent_margin_loss",
            "mean_train_intent_top1_margin",
            "mean_intent_top1_margin",
            "mean_eval_intent_top1_margin",
            "mean_intent_prob_entropy",
            "intent_tiebreak_rate",
            "agent_intent_collapse_count",
            "intent_entropy",
            "restore_action_rate",
            "traffic_control_action_rate",
            "checkpoint_exists",
            "action_type_distribution",
            "intent_distribution",
            "conflict_type_distribution",
            "guard_blocked_action_distribution",
            "soft_penalized_action_distribution",
            "raw_top_action_distribution",
            "per_agent_intent_distribution",
            "per_agent_intent_entropy",
            "per_agent_intent_top1_share",
        ]
        extra_fieldnames = sorted({key for row in rows for key in row} - set(base_fieldnames))
        fieldnames = base_fieldnames + extra_fieldnames
        with self.metrics_csv.open("w", encoding="utf-8", newline="") as handle:
            writer = csv.DictWriter(handle, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            writer.writerows([self._csv_row(row) for row in rows])

    def write_summary(self, title: str, summary: dict[str, Any], notes: str = "") -> None:
        lines = [
            f"# {title}",
            "",
            f"- run_id: `{self.run_id}`",
            f"- episodes: {summary.get('episodes', '未记录')}",
            f"- mean_total_return: {summary.get('mean_total_return', '未记录')}",
            f"- mean_sum_agent_return: {summary.get('mean_sum_agent_return', '未记录')}",
            f"- mean_agent_return: {summary.get('mean_agent_return', '未记录')}",
            f"- mean_step_mean_reward_score: {summary.get('mean_step_mean_reward_score', '未记录')}",
            f"- mean_invalid_action_rate: {summary.get('mean_invalid_action_rate', '未记录')}",
            f"- mean_mediator_intervention_rate: {summary.get('mean_mediator_intervention_rate', '未记录')}",
            f"- mean_mission_preference_violation_rate: {summary.get('mean_mission_preference_violation_rate', '未记录')}",
            f"- mean_mission_critical_block_rate: {summary.get('mean_mission_critical_block_rate', '未记录')}",
            f"- mean_mediator_changed_traffic_rate: {summary.get('mean_mediator_changed_traffic_rate', '未记录')}",
            f"- mean_blocked_by_preference_guard_rate: {summary.get('mean_blocked_by_preference_guard_rate', '未记录')}",
            f"- mean_soft_penalty_candidate_rate: {summary.get('mean_soft_penalty_candidate_rate', '未记录')}",
            f"- mean_topk_mediator_replacement_rate: {summary.get('mean_topk_mediator_replacement_rate', '未记录')}",
            f"- mean_topk_selected_rank_mean: {summary.get('mean_topk_selected_rank_mean', '未记录')}",
            f"- mean_topk_fallback_sleep_rate: {summary.get('mean_topk_fallback_sleep_rate', '未记录')}",
            f"- mean_pref_loss_coef: {summary.get('mean_pref_loss_coef', '未记录')}",
            f"- mean_pref_loss_value: {summary.get('mean_pref_loss_value', '未记录')}",
            f"- mean_relation_action_penalty_coef: {summary.get('mean_relation_action_penalty_coef', '未记录')}",
            f"- mean_intent_entropy_coef: {summary.get('mean_intent_entropy_coef', '未记录')}",
            f"- mean_train_intent_entropy: {summary.get('mean_train_intent_entropy', '未记录')}",
            f"- mean_weighted_intent_entropy_bonus: {summary.get('mean_weighted_intent_entropy_bonus', '未记录')}",
            f"- mean_intent_balance_coef: {summary.get('mean_intent_balance_coef', '未记录')}",
            f"- mean_intent_balance_temperature: {summary.get('mean_intent_balance_temperature', '未记录')}",
            f"- mean_intent_balance_loss: {summary.get('mean_intent_balance_loss', '未记录')}",
            f"- mean_weighted_intent_balance_loss: {summary.get('mean_weighted_intent_balance_loss', '未记录')}",
            f"- mean_intent_margin_coef: {summary.get('mean_intent_margin_coef', '未记录')}",
            f"- mean_intent_margin_loss: {summary.get('mean_intent_margin_loss', '未记录')}",
            f"- mean_weighted_intent_margin_loss: {summary.get('mean_weighted_intent_margin_loss', '未记录')}",
            f"- mean_train_intent_top1_margin: {summary.get('mean_train_intent_top1_margin', '未记录')}",
            f"- mean_eval_intent_top1_margin: {summary.get('mean_eval_intent_top1_margin', '未记录')}",
            f"- mean_intent_prob_entropy: {summary.get('mean_intent_prob_entropy', '未记录')}",
            f"- mean_intent_tiebreak_rate: {summary.get('mean_intent_tiebreak_rate', '未记录')}",
            f"- mean_agent_intent_collapse_count: {summary.get('mean_agent_intent_collapse_count', '未记录')}",
            f"- mean_intent_entropy: {summary.get('mean_intent_entropy', '未记录')}",
        ]
        if notes:
            lines.extend(["", "## 备注", "", notes])
        self.summary_md.write_text("\n".join(lines) + "\n", encoding="utf-8")

    @staticmethod
    def _csv_row(row: dict[str, Any]) -> dict[str, Any]:
        converted: dict[str, Any] = {}
        for key, value in row.items():
            if isinstance(value, (dict, list, tuple)):
                converted[key] = json.dumps(value, ensure_ascii=False, sort_keys=True)
            else:
                converted[key] = value
        return converted
