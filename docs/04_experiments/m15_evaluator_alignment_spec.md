# M15 Evaluator Alignment Spec

## Material Passport

- 阶段：M15-0 evaluator alignment
- 目标：让 M8、KEEP 和后续 M15 在同一主比较列下可解释地对齐
- 主比较列：`mean_step_mean_reward_score`
- 状态：已落地轻量工具与代码指标链；不涉及训练或大规模评估

## 指标定义

| 指标 | 定义 | 用途 |
| --- | --- | --- |
| `sum_agent_return` | 一个 episode 内所有 blue agent return 的求和；兼容旧 `total_return` | 保留 M8 历史日志口径 |
| `mean_agent_return` | `sum_agent_return / active_agent_count` | legacy project run 的 KEEP-compatible fallback |
| `step_mean_reward_score` | 每一步 `mean(rewards.values())` 后跨步求和 | 与 KEEP upstream evaluator 的 score 口径对齐 |

在 CAGE4 当前 5 个 blue agents 固定活跃的情况下：

```text
step_mean_reward_score = sum_t mean_i reward[i,t]
                       = (sum_i sum_t reward[i,t]) / 5
                       = mean_agent_return
```

因此，旧 M8 产物没有逐步 reward mean 字段时，可以用 `mean_agent_return` 作为 fallback，但新 M15 运行必须显式记录 `step_mean_reward_score`。

## 代码落点

- `src/cage4_eahmarl/training/metrics.py`
  - `EpisodeAccumulator` 显式累计 `step_mean_reward_score`
  - episode summary 输出 `sum_agent_return`、`mean_agent_return`、`step_mean_reward_score`
- `src/cage4_eahmarl/training/logger.py`
  - `metrics.csv` 和 `summary.md` 写出 aligned score 字段
- `src/cage4_eahmarl/experiments/aggregation.py`
  - 聚合输出 `mean_sum_agent_return`、`mean_step_mean_reward_score`、`std_step_mean_reward_score`
- `scripts/align_m15_evaluator_metrics.py`
  - 从已有 project run `metrics.csv` 和 KEEP reproduced 数字生成 alignment artifact

## 已生成对齐产物

```text
runs/m15_eval_alignment_m8_keep_20260531/
```

其中：

- `m15_evaluator_alignment_rows.csv`
- `m15_evaluator_alignment_summary.md`
- `config.json`

## M15-0 Go 条件

- 新运行显式输出 `step_mean_reward_score`。
- 旧 M8 official-style run 可通过 alignment 工具映射到 `mean_step_mean_reward_score`。
- KEEP reproduced result 只进入 `mean_step_mean_reward_score` 列，不与 M8 raw `total_return` 裸比。
- 后续 M15 主表以 `mean_step_mean_reward_score` 为主比较列，保留 `sum_agent_return` 作为历史兼容列。
