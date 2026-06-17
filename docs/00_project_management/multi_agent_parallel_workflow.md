# 多智能体并行协作协议

本文件记录 CAGE4 Graph Entity-HMARL 项目从 M7-Preflight-5 之后采用的多智能体分工方式。目标是让多个智能体真正并行推进，而不是只由主智能体串行完成所有工作。

## 基本原则

- 主智能体负责总控、冲突协调、最终集成、实验门控和最终结论边界。
- 子智能体按互不重叠的写入范围并行工作，避免同时修改同一文件。
- 每个子智能体必须在最终汇报中列出改动文件、验证命令、未完成风险和需要主智能体集成的接口。
- 子智能体不得回退其他智能体或用户的改动。
- 实验运行结束后仍由主智能体统一执行中文文档同步。

## 当前并行分工

| 智能体 | 角色 | 写入范围 | 当前任务 |
| --- | --- | --- | --- |
| Copernicus | Action Agent | `src/cage4_eahmarl/envs/preferences.py`，`scripts/train.py` | 已完成 `history_soft` graded penalty 与 PPO adjusted logits 口径修复；下一步聚焦更显式的 logit/reward shaping |
| Hooke | Experiment Agent | `configs/m7_action_preference_loss_pilot_v2.json`，`src/cage4_eahmarl/experiments/m7_spec.py`，`scripts/run_m7_batch.py` | 已确认 v2 隔离配置、training/evaluation mediator 分离和 dry-run 28 条命令链路 |
| Hume | Metrics/Logger Agent | `src/cage4_eahmarl/training/metrics.py`，`src/cage4_eahmarl/training/logger.py`，`src/cage4_eahmarl/experiments/aggregation.py` | 已补齐 `mean_weighted_loss_pref`、`mean_preference_penalty_mean`、`mean_preference_penalty_active_rate` 聚合字段 |
| Banach | QA Agent | `tests/` | 已补齐 graded penalty、v2 配置、聚合字段和 hard/soft 语义隔离测试；最新 `58 passed` |
| 主智能体 | Integrator | 全项目，但遵守保护目录约束 | 已跑 Preflight-7 诊断、v2 paired pilot、聚合、No-Go 判定、测试和中文文档同步 |

## 交付与集成顺序

1. 子智能体各自完成独立补丁并汇报。
2. 主智能体先审查 Action Agent 与 Experiment Agent 的接口是否一致。
3. 主智能体再合并 Metrics/Logger Agent 的字段名，避免 CSV/summary/aggregation 不一致。
4. 主智能体最后合并 QA Agent 的测试，并补齐缺失断言。
5. 集成后必须运行：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 pytest -q tests
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_action_preference_loss_pilot_v2.json --dry-run
```

6. dry-run 通过后才能运行真实 pilot 与 aggregation。

## 下一阶段门控

Preference-aware shaping 下一轮 pilot 进入完整 M7 的 Go 条件：

- 所有测试通过。
- 所有 run_status 为 `completed`。
- evaluation invalid action rate 为 0.0。
- `mission_critical_block_rate` 为 0.0 或显著低于对照。
- `mean_total_return >= -85.0`。
- `intent_entropy >= 1.2`。
- preference loss 机制产生可观察动作分布变化，例如高风险 raw top-k 占比下降。
- evaluation mean return 不再停留在 hard guard 等价的 -98.3333 附近。

本轮 M7-Preflight-7 实际结论：No-Go。`preference_loss` 组训练信号已非零，正式 v2 pilot 中 `mean_pref_loss_value=0.1813`、`mean_weighted_loss_pref=0.00907`、`mean_preference_penalty_active_rate=0.00450`，但 return 仍与 hard guard 相同为 -98.3333。下一轮多智能体分工应围绕“信号如何转化为更好的动作选择”展开。

No-Go 条件：

- return 接近或低于 hard/soft 的 `-98.3333`。
- 偏好损失没有改变 action-selection 分布。
- mediator 或 fallback 仍只是事后兜底。
- paired gap 无法正确计算。
