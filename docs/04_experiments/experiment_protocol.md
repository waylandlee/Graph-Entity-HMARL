# 实验协议

## 目标

评估 entity-based action、graph encoder、hierarchical policy、mission-aware preference 和 conflict mediator 是否能提升 CAGE4 自主网络防御中的协同能力与泛化能力。

## 默认训练设置

- 环境：`/home/waylandlee/cc4` 中的 CAGE4
- wrapper：`BlueEnterpriseWrapper`
- 红方：`FiniteStateRedAgent`
- 绿方：`EnterpriseGreenAgent`
- episode 长度：500

## M7 论文预实验协议

M7 采用“论文预实验”强度，不作为最终论文级结果。目标是验证 Graph Entity-HMARL 在动态变化下的泛化趋势，并确认实验工程可以批量运行、复现和聚合。

配置入口：

```text
configs/m7_pre_experiment.json
```

实验前加固 pilot 配置：

```text
configs/m7_pilot.json
```

Mission-aware Preference 与 personalized heads 复测配置：

```text
configs/m7_preference_pilot.json
```

Traffic-control preference scoring 复测配置：

```text
configs/m7_scoring_pilot.json
```

Action-selection 诊断与 soft preference 对照配置：

```text
configs/m7_action_selection_pilot.json
```

Top-k mediator 评估期对照配置：

```text
configs/m7_topk_mediator_pilot.json
```

Action preference loss 训练期偏好引导配置：

```text
configs/m7_action_preference_loss_pilot.json
```

Action preference loss penalty 信号修复配置：

```text
configs/m7_action_preference_loss_pilot_v2.json
```

完整 M7 前置 readiness 配置：

```text
configs/m7_action_preference_loss_pilot_v4.json
configs/m7_preference_loss_coef_pilot.json
configs/m7_hmarl_head_readiness_pilot.json
configs/m7_graph_entity_readiness_pilot.json
configs/m7_full_experiment_ready.json
```

Seed 703 intent stability repair 配置：

```text
configs/m7_intent_stability_seed703_entropy_probe.json
configs/m7_intent_stability_seed703_balance_pilot.json
configs/m7_intent_stability_confirm.json
configs/m7_intent_stability_seed703_tiebreak_pilot.json
configs/m7_intent_stability_tiebreak_confirm.json
configs/m7_full_experiment_ready_v3.json
```

默认算法：

- `sleep`
- `random`
- `rule`
- `mappo`
- `hmarl`
- `graph_hmarl`

默认 seeds：

```text
701, 702, 703
```

默认学习预算：

- `updates=30`
- `rollout_steps=32`
- `episode_steps=100`
- `eval_episodes=10`

最小验收运行使用 `limit_overrides`：

- `updates=1`
- `rollout_steps=2`
- `episode_steps=5`
- `eval_episodes=1`

## Run 防污染与状态文件

M7-Preflight 后，所有通过 `RunLogger` 创建的 run 目录采用“存在即报错”的默认策略：如果目标 run 目录已经存在且包含 `config.json`、`metrics.csv`、`episode.jsonl`、`summary.md`、`checkpoint.pt` 或 `run_status.json` 等实验产物，脚本会直接失败，避免旧结果污染新实验。

显式覆盖旧 run 时必须使用：

```bash
--overwrite
```

`--resume` 参数已保留，但当前阶段只作为后续扩展入口，不作为默认行为。每个 run 都写入 `run_status.json`，记录：

- `status`：`running`、`completed` 或 `failed`
- `started_at` 与 `finished_at`
- `command`
- `config`
- `error_message`
- `artifact_checks`

聚合时按 `run_type` 分表：训练 run 写入 `*_train_runs.csv`，评估 run 写入 `*_eval_runs.csv`，baseline run 写入 `*_baseline_runs.csv`。`*_results.csv` 只包含 evaluation 与 baseline，训练 run 只用于 checkpoint 和训练诊断。

## 完整 M7 进入门控

完整 M7 真实运行前必须满足以下前置条件：

- 单元测试通过；完整 M7 readiness gate 历史记录为 `73 passed`，seed 703 deterministic tie-break confirm 后最新记录为 `94 passed`。
- action-selection 主线必须同时满足 evaluation invalid action rate 为 0.0、mission critical block rate 为 0.0、mean return 不低于 -85.0、intent entropy 不低于 1.2。
- `pref_loss_coef` 必须已完成小规模系数检查；当前 `0.01/0.05/0.1` 均达标，完整 M7 默认 `0.05`。
- personalized heads 必须有 shared-head 对照；当前 Graph-HMARL personalized dynamic 在 return 与 intent entropy 上均优于 shared dynamic。
- Graph/entity 消融必须能显式区分 `entity_lite`、`static` 与 `dynamic` graph mode，且聚合表写出 `graph_mode`。
- 完整 M7 使用隔离 tag，当前 v3 为 `m7_full_ready_v3`，不得覆盖历史 `m7` limit run、`m7_full_ready` 或 `m7_full_ready_v2`。

当前完整 M7 ready 配置：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_full_experiment_ready.json --dry-run
```

dry-run 已展开 360 条命令并通过。随后已使用隔离 tag `m7_full_ready_v2` 完成完整 M7 运行与聚合：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_full_ready_v2
```

聚合结果为 `rows=360`、`train_rows=27`、`eval_rows=324`、`baseline_rows=9`、`gaps=243`。所有 run 均为 `completed`，evaluation checkpoint 加载成功率最小值为 1.0。

完整 M7 v2 的阶段结论是 M8 No-Go：default/unseen/host perturb 下 personalized graph preference-loss 组 safety 基本达标，但 `mission_preference_shift` 下 dynamic/entity_lite/static graph 仍出现 mission critical block，且 shared head 与部分 train seed 的 personalized graph 仍存在 intent collapse 或 entropy 低于 1.2。下一阶段不得直接进入 M8，应先运行 targeted M7-Fix。

后续 M7-Fix 已完成 mission shift safety 修复。最初 seed 703 entropy/balance/margin 修复为 No-Go，因为 `intent_entropy_coef=0.05/0.10` 与 balance/margin 正则均没有让 seed 703 dynamic graph 的 evaluation argmax `intent_entropy` 达到 1.2；随后 deterministic responsibility tie-break 修复已通过 pilot 与 seed702/703 confirm。最新专项实现后的单元测试记录为 `94 passed`，`configs/m7_full_experiment_ready_v3.json` dry-run 展开 360 条命令并通过。

完整 M7 v3 已使用隔离 tag `m7_full_ready_v3` 完成真实运行与聚合：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_full_experiment_ready_v3.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_full_experiment_ready_v3.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_full_ready_v3
```

v3 配置规则：

- personalized preference-loss 主线使用 deterministic `intent_selection_mode=responsibility` 和 `intent_tiebreak_margin=0.07`。
- shared head、history current 与 hard guard 对照保留 argmax 口径，避免把负面对照一并修复。
- 聚合结果为 `rows=360`、`train_rows=27`、`eval_rows=324`、`baseline_rows=9`、`gaps=243`；正式 run status 全部 completed，checkpoint load success 最小值为 1.0。
- 完整 M7 v3 判定为 Go，可进入 M8 讨论与准备。结论边界是：Graph-HMARL personalized preference-loss 系列整体有效；dynamic graph 是稳健主线但不是最高 return 结构；entity_lite return 最好但 seed 703 intent entropy 未达 1.2；shared dynamic 继续作为 collapse 负面对照。
- M8 前必须修正或明确 `unseen_seed_eval` 语义。当前实现中 `unseen_seed_eval` 不施加 observation perturbation，且与 `default_eval` 共享 eval seed group，因此不能单独作为“真实未见随机种子泛化”证据。

## M7 Pilot 协议

M7 pilot 只用于检查实验流程和早期趋势，不作为最终论文结论。当前 pilot 设置为：

- 算法：`mappo`、`hmarl`、`graph_hmarl`
- train seed：701
- eval scenarios：`default_eval`、`host_alert_order_perturb`
- `updates=10`
- `rollout_steps=16`
- `episode_steps=50`
- `eval_episodes=5`

运行命令：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_pilot.json --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_pilot
```

输出位置：

- `runs/m7_pilot_aggregate/m7_pilot_all_runs.csv`
- `runs/m7_pilot_aggregate/m7_pilot_train_runs.csv`
- `runs/m7_pilot_aggregate/m7_pilot_eval_runs.csv`
- `runs/m7_pilot_aggregate/m7_pilot_results.csv`
- `runs/m7_pilot_aggregate/m7_pilot_generalization_gap.csv`
- `runs/m7_pilot_aggregate/m7_pilot_summary.md`

## M7-Preflight-2 Preference Pilot 协议

本协议用于验证 Mission-aware Preference、history preference、personalized heads 和 paired evaluation seed group 是否能缓解 H-MARL intent collapse，并产生可解释的 preference/mediator 指标。它仍然是 pilot，不作为最终论文结论。

默认组合：

- `hmarl_shared_none`
- `hmarl_personalized_static`
- `graph_hmarl_shared_static`
- `graph_hmarl_personalized_static`
- `graph_hmarl_personalized_history`

默认 paired eval seed groups：

```text
1701, 1702, 1703
```

每个 eval seed group 同时运行 `default_eval` 和 `host_alert_order_perturb`。泛化 gap 以 `algorithm + train_seed + eval_seed_group + ablation` 配对，避免把不同 eval seed 的环境随机性混入输入扰动结论。

运行命令：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_preference_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_preference_pilot.json --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_preference_pilot
```

新增输出指标：

- `mission_preference_violation_rate`
- `authority_violation_rate`
- `intent_entropy`
- `restore_action_rate`
- `traffic_control_action_rate`
- `per_agent_intent_distribution`

## M7-Preflight-3 Scoring Pilot 协议

本协议用于验证 traffic-control preference scoring、关键区域 block guard 和细粒度 mediator 指标。它是 MVP 加固复测，不作为最终论文结论。

默认组合：

- `graph_hmarl_personalized_history_current`：`history_legacy`，保留当前 history preference 对照。
- `graph_hmarl_personalized_history_scoring`：增强版 `history`，启用 traffic preference action mask guard。

默认 paired eval seed groups：

```text
1701, 1702, 1703
```

运行命令：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_scoring_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_scoring_pilot.json --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_scoring_pilot
```

新增或重点检查指标：

- `mission_critical_block_rate`
- `traffic_conflict_rate`
- `mediator_changed_traffic_rate`
- `preference_block_violation_rate`

验收解释：若这些安全性指标下降但 return 降低，应记录为“安全性加固有效、性能仍需优化”，不得直接表述为算法整体优于对照。

## M7-Preflight-4 Action Selection Pilot 协议

本协议用于诊断 M7-Preflight-3 中暴露出的 return 下降与 Restore/Allow 替代行为。它比较三种 preference/action-selection 方式，仍属于 MVP 加固复测，不作为最终论文结论。

默认组合：

- `graph_hmarl_personalized_history_current`：`history_legacy`，不启用额外 guard 或 soft penalty。
- `graph_hmarl_personalized_history_hard_guard`：增强版 `history`，启用 hard preference guard，直接屏蔽关键区域 `BlockTrafficZone`。
- `graph_hmarl_personalized_history_soft_penalty`：`history_soft`，保留动作可选性，但在 action logits 上施加 preference penalty。

默认 paired eval seed groups：

```text
1701, 1702, 1703
```

运行命令：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_action_selection_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_action_selection_pilot.json --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_action_selection_pilot
```

新增或重点检查指标：

- `blocked_by_preference_guard_rate`
- `restore_after_block_guard_rate`
- `allow_after_block_guard_rate`
- `soft_penalty_candidate_rate`
- `soft_penalty_selected_rate`
- `guard_blocked_action_distribution`
- `soft_penalized_action_distribution`
- `raw_top_action_distribution`

验收解释：若 hard guard 或 soft penalty 能保持 `mission_critical_block_rate=0.0` 且 return 不下降，才可以进入完整 M7；若 return 下降或出现 Restore/Allow 替代链，应继续优化 action selection，例如实现 preference-aware top-k candidate mediator 或训练期 action preference loss。

## M7-Preflight-5 Top-k Mediator Pilot 协议

本协议用于验证 preference-aware top-k candidate mediator 是否能在评估期替代危险动作，同时避免 hard guard 或 soft penalty 带来的 return trade-off。该阶段仍是算法核心成熟化 pilot，不作为最终论文结论。

默认组合：

- `graph_hmarl_personalized_history_current`：`history_legacy`，训练和评估均使用 rule mediator。
- `graph_hmarl_personalized_history_hard_guard`：增强版 `history`，训练和评估均使用 rule mediator。
- `graph_hmarl_personalized_history_topk_mediator`：`history_legacy`，训练期使用 rule mediator，评估期使用 `topk` mediator，`action_selection_topk=5`。

默认 paired eval seed groups：

```text
1701, 1702, 1703
```

运行命令：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_topk_mediator_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_topk_mediator_pilot.json --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_topk_mediator_pilot
```

新增或重点检查指标：

- `topk_mediator_replacement_rate`
- `topk_selected_rank_mean`
- `topk_critical_block_avoided_rate`
- `topk_fallback_sleep_rate`
- `topk_action_deviation_cost`
- `selected_action` 与 `executed_action` 的差异

本轮验收结果：所有 run 已完成，invalid action rate 与 mission critical block rate 均为 0.0，intent entropy 大于 1.2，但 `topk_mediator_replacement_rate=0.0`，没有产生实际 top-k 替换。因此本阶段为 No-Go，不进入完整 M7；下一阶段转向 action preference loss 或训练期 preference-aware logit shaping。

## M7-Preflight-6 Action Preference Loss Pilot 协议

本协议用于验证训练期 action preference loss 是否能让策略内化 mission-aware preference，而不是只依赖评估期 mediator 或 hard guard。该阶段仍是算法核心成熟化 pilot，不作为最终论文结论。

默认组合：

- `graph_hmarl_personalized_history_current`：`history_legacy`，rule mediator，对照组。
- `graph_hmarl_personalized_history_hard_guard`：增强版 `history`，hard preference guard，对照 safety trade-off。
- `graph_hmarl_personalized_history_topk_mediator`：`history_legacy`，训练期 rule，评估期 `topk`，保留 Preflight-5 对照。
- `graph_hmarl_personalized_history_preference_loss`：`history_soft`，训练期 `pref_loss_coef=0.05`，rule mediator。

默认 paired eval seed groups：

```text
1701, 1702, 1703
```

运行命令：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_action_preference_loss_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_action_preference_loss_pilot.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_action_preference_loss_pilot
```

新增或重点检查指标：

- `mean_pref_loss_coef`
- `mean_pref_loss_value`
- `weighted_loss_pref`
- `preference_penalty_mean`
- `preference_penalty_active_rate`
- 训练和评估动作类型分布
- `mission_critical_block_rate`
- `intent_entropy`

本轮验收结果：所有 run 已完成，invalid action rate 与 mission critical block rate 均为 0.0，但 `preference_loss` 组平均 return 为 -98.3333，与 hard guard 相同，低于 current/top-k 的 -75.0。训练期 `loss_pref=0.0` 且 `preference_penalty_active_rate=0.0`，说明 `history_soft` 没有产生有效 action penalty 信号。因此本阶段为 No-Go，不进入系数敏感性、不进入完整 M7。下一阶段应先修复 preference penalty 信号构造，再重跑 paired pilot。

## M7-Preflight-7 Preference Penalty Signal Repair 协议

本协议用于修复 M7-Preflight-6 暴露出的 `history_soft` penalty 信号为空问题。目标是先让 action preference loss 产生非零、可解释且不过强的训练信号，再判断是否改善 evaluation return。该阶段仍是 pilot，不作为最终论文结论。

默认组合沿用 Preflight-6：

- `graph_hmarl_personalized_history_current`
- `graph_hmarl_personalized_history_hard_guard`
- `graph_hmarl_personalized_history_topk_mediator`
- `graph_hmarl_personalized_history_preference_loss`

隔离配置：

```text
configs/m7_action_preference_loss_pilot_v2.json
```

运行顺序：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 pytest -q tests
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_action_preference_loss_pilot_v2.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/train.py --algorithm graph_hmarl --updates 1 --rollout-steps 2 --episode-steps 5 --seed 7902 --out-dir runs --run-id m7_preference_penalty_signal_diagnostic_train_seed7902 --preference-mode history_soft --head-mode personalized --mediator-mode rule --eval-scenario train --obs-perturbation none --ablation graph_hmarl_personalized_history_preference_loss_signal_diagnostic --tag m7_preference_penalty_signal_diagnostic --pref-loss-coef 0.05 --record-intents
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_preference_penalty_signal_diagnostic
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_action_preference_loss_pilot_v2.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_action_preference_loss_pilot_v2
```

新增或重点检查指标：

- `mean_weighted_loss_pref`
- `mean_preference_penalty_mean`
- `mean_preference_penalty_active_rate`
- `soft_penalized_action_distribution`
- 训练动作类型分布与 evaluation 动作类型分布差异

本轮验收结果：诊断训练达标，`loss_pref=0.1938`、`weighted_loss_pref=0.00969`、`preference_penalty_active_rate=0.00661`。正式 v2 pilot 中 28 个 run 全部 completed，所有 evaluation invalid action rate 与 mission critical block rate 均为 0.0；`preference_loss` 训练信号非零，`mean_pref_loss_value=0.1813`、`mean_weighted_loss_pref=0.00907`、`mean_preference_penalty_active_rate=0.00450`，且训练动作分布出现变化。但 `preference_loss` evaluation mean return 仍为 -98.3333，与 hard guard 相同，未达到 `mean_total_return >= -85.0`。因此本阶段为 No-Go，不进入完整 M7，也不做系数敏感性；下一阶段转向更显式的 preference-aware logit shaping 或 reward-side preference shaping。

## M7-Fix Targeted Pilot 协议

本协议用于修复完整 M7 v2 暴露出的两个阻塞项：`mission_preference_shift` 下的 mission critical block，以及 train seed 703 的 intent entropy 不稳定。该阶段不进入 M8，不新增大图结构，不创建完整 M7 v3，除非 targeted pilot 同时满足 safety、intent 和 return 门控。

隔离配置：

```text
configs/m7_fix_targeted_pilot.json
```

实验组：

- `graph_hmarl_dynamic_shift_fix_intent002`
- `graph_hmarl_entity_lite_shift_fix_intent002`
- `graph_hmarl_static_shift_fix_intent002`
- `graph_hmarl_dynamic_shift_fix_no_intent_bonus`

运行顺序：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 pytest -q tests
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_fix_targeted_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_fix_targeted_pilot.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_fix_targeted_pilot
```

Go 条件：

- 全部 run_status 为 `completed`。
- evaluation `invalid_action_rate == 0.0`。
- `mission_preference_shift` critical block 降为 0.0 或相对完整 M7 v2 下降至少 90%。
- train seed 703 personalized graph evaluation `intent_entropy >= 1.2`。
- return 不低于完整 M7 v2 对应 graph mode 超过 10%。
- mediator intervention 不明显上升，paired gap 正确生成。

本轮验收结果：pytest `80 passed`；dry-run 展开 80 条命令；真实运行完成 8 个训练 run 与 72 个 evaluation run，全部 `completed`；聚合输出 `rows=80`、`train_rows=8`、`eval_rows=72`、`gaps=48`。`mission_preference_shift` critical block 全部降为 0.0，seed 702 safety 修复达标；但 seed 703 evaluation intent entropy 仍低于 1.2，且 `intent_entropy_coef=0.02` 与 no-bonus 对照基本一致。因此本阶段整体 No-Go，不创建完整 M7 v3；下一阶段继续做 seed 703 intent stability targeted repair。

## Seed 703 Intent Stability Repair 协议

本协议只修复 `graph_hmarl_dynamic + train_seed=703` 的 evaluation intent stability，不扩大完整 M7，不进入 M8。evaluation 继续使用 deterministic argmax，不通过随机采样提高 entropy。

隔离配置：

```text
configs/m7_intent_stability_seed703_entropy_probe.json
configs/m7_intent_stability_seed703_balance_pilot.json
configs/m7_intent_stability_confirm.json
```

运行顺序：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 pytest -q tests
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_intent_stability_seed703_entropy_probe.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_intent_stability_seed703_entropy_probe.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_intent_stability_seed703_entropy_probe
```

补充运行：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_intent_stability_seed703_balance_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_intent_stability_seed703_balance_pilot.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_intent_stability_seed703_balance_pilot
```

Go 条件：

- 全部 run_status 为 `completed`。
- checkpoint load success 为 1.0。
- evaluation invalid action rate 为 0.0。
- `mission_critical_block_rate` 为 0.0。
- seed 703 dynamic graph 在 `default_eval`、`host_alert_order_perturb` 和 `mission_preference_shift` 三个场景下 `intent_entropy >= 1.2`。
- return 不比 frozen `m7_fix_targeted_pilot` dynamic seed 703 baseline 下降超过 10%。
- mediator intervention 不明显上升。

本轮验收结果：单元测试 `88 passed`；entropy probe dry-run 展开 20 条命令，真实运行 `rows=20`、`train_rows=2`、`eval_rows=18`、`gaps=12`；balance pilot dry-run 展开 20 条命令，真实运行同样完成 20 个 run。所有 run completed，invalid action rate 与 mission critical block rate 均为 0.0，但 `intent_entropy` 仍约 1.0074-1.0295，未达到 1.2。诊断评估显示 `mean_intent_prob_entropy` 约 1.7724、`mean_eval_intent_top1_margin` 约 0.16，说明失败点是低 margin argmax 固定。`m7_intent_stability_confirm.json` 因 pilot No-Go 未运行，完整 M7 v3 继续暂停。

M7 运行方式：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_pre_experiment.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_pre_experiment.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7
```

## 评估维度

- 默认拓扑性能。
- host 数量扰动。
- host 顺序扰动。
- service 分布扰动。
- communication-policy edge 扰动。
- mission priority 扰动。
- 未见红方策略分布。

## M7 泛化场景定义

- `default_eval`：训练分布内评估，使用不同 eval seeds。
- `unseen_seed_eval`：当前 M7 v3 实现中不施加 observation perturbation，且与 `default_eval` 使用同一组 eval seed group；该场景当前只能检查 paired 聚合一致性，不能作为真实未见 CAGE4 random seed、动态 host/service 数量变化或未见红方策略分布的充分证据。M8 前需要重定义该场景。
- `host_alert_order_perturb`：observation-level host alert order perturbation，只对 actor observation 中 malicious process / network connection host-alert slice 做固定随机置换，用作输入顺序稳定性压力测试；不声称改变 CAGE4 真实拓扑。
- `mission_preference_shift`：项目侧 preference sensitivity test，保持 CAGE4 环境、奖励和真实 mission phase 不变，只切换项目侧 preference mode，观察 mission-aware preference 的敏感性。

泛化 gap：

```text
generalization_gap = default_eval_mean_return - perturbed_eval_mean_return
relative_gap = generalization_gap / max(abs(default_eval_mean_return), 1.0)
```

## M8 Evidence Consolidation 协议

M8 的目标不是立即扩大完整实验规模，而是把 M7 v3 的 Go 结果转成可 defend 的 claim-evidence，并修正真实泛化语义。M8 第一批配置使用 `scenario_eval_seed_offsets` 字段：例如 `{"unseen_seed_eval": 100}` 表示同一个 logical eval group `1701` 在 `default_eval` 使用实际 seed `1701`，在 `unseen_seed_eval` 使用实际 seed `1801`。这样泛化 gap 仍按 `eval_seed_group=1701` 配对，但环境随机种子不再与 default 相同。

M8 claim-evidence 表：

```text
docs/04_experiments/m8_claim_evidence.md
```

M8 targeted 配置：

```text
configs/m8_targeted_graph_tradeoff.json
configs/m8_tiebreak_sensitivity.json
configs/m8_shared_head_collapse.json
```

运行顺序：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m8_targeted_graph_tradeoff.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m8_tiebreak_sensitivity.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m8_shared_head_collapse.json --dry-run
```

M8 targeted 通过后，才进入真实运行：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m8_targeted_graph_tradeoff.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m8_targeted_graph_tradeoff
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m8_tiebreak_sensitivity.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m8_tiebreak_sensitivity
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m8_shared_head_collapse.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m8_shared_head_collapse
```

M8 targeted 门控：

- `true unseen`：`unseen_seed_eval` 的实际 `eval_seed` 必须不同于同组 `default_eval`，例如 `1701 -> 1801`。
- `graph trade-off`：必须能说明 `dynamic` 与 `entity_lite` 的 return/intent/safety 角色，而不是只按平均 return 排名。
- `tie-break sensitivity`：必须比较 `argmax`、`margin=0.03/0.07/0.12`，确认 `0.07` 是稳健修复而不是偶然调参。
- `shared-head collapse`：必须在 true unseen 语义下复核 shared 与 personalized 的差异。
- targeted No-Go 时不得进入 M8 main 扩大实验；targeted Go 后再增加 train seeds、eval seeds 和 eval episodes。

泛化 gap 只对 evaluation run 计算，配对键固定为：

```text
algorithm + train_seed + eval_seed_group + ablation
```
