# M8 / KEEP 严格评价口径对齐补充

## 结论先行

本补充已经完成。它不新增训练、不重跑 `100 x 500`，而是对已有 M8 official-style run 与 KEEP 本地复现结果做严格 reward aggregation 对齐和可宣称边界审计。

- 严格对齐主列采用 KEEP-style score：`sum_t mean_i reward_{i,t}`。
- KEEP upstream evaluator 的实现为每步 `mean(rew.values())`，episode score 为这些 step mean 的求和，标准差为 Python `statistics.stdev`，即样本标准差。
- M8 official-style legacy run 没有显式记录 `step_mean_reward_score`，因此本轮只允许在审计通过的前提下使用 `mean_agent_return` 作为 fallback。
- Fallback 条件已审计通过：100 个 episode、每个 episode 记录 499 步、固定 5 个 blue agents、所有 episode 内 5 个 agent 的 `per_agent_return` 相等，且 `sum(per_agent_return)==total_return`、`mean(per_agent_return)==mean_agent_return`。
- 严格对齐后：M8 dynamic Graph-HMARL 的 KEEP-style score 为 `-6706.21 ± 1464.759182`；KEEP reproduced 为 `-195.1 ± 65.2865`。奖励越高/越不负越好，因此 M8 在 leaderboard-style reward 上明显弱于 KEEP。
- M8 的优势仍然是 safety/diagnostics：invalid action rate max `0.0`、mission critical block rate max `0.0`、intent/tie-break/action diagnostics 完整；但不能宣称性能 SOTA 或优于 KEEP。

## 严格公式

KEEP upstream evaluator：

```text
score_KEEP = sum_t mean(rew_t.values())
```

M8 当前项目 evaluator 的新指标定义：

```text
step_mean_reward_score = sum_t mean_i reward_{i,t}
```

M8 legacy official-style run 的旧 `metrics.csv` 字段没有 `step_mean_reward_score`，只有：

```text
total_return       = sum_i sum_t reward_{i,t}
mean_agent_return  = total_return / number_of_active_blue_agents
```

当且仅当 active blue-agent set 固定，且每个 episode 中 per-agent return 结构满足记录审计条件时，才可把 `mean_agent_return` 作为 `step_mean_reward_score` 的 fallback。这个 fallback 是对旧 run 的审计修正，不应替代后续新 run 显式记录 `step_mean_reward_score`。

## 审计结果

M8 run：`runs/m8_official_style_100x500_dynamic_seed702_eval5001`

| 审计项 | 结果 |
| --- | --- |
| episodes | 100 |
| recorded steps per episode | `[499]` |
| 显式 `step_mean_reward_score` | False |
| fallback used | True |
| agent counts | `[5]` |
| fixed active agent set | True |
| per-agent returns equal in every episode | True |
| `sum(per_agent_return)==total_return` | True |
| `mean(per_agent_return)==mean_agent_return` | True |

## 对齐后的主表口径

| Method | Episodes | KEEP-style mean score | Sample std | Raw total mean | Raw total sample std | Safety diagnostics | Score source |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| M8 dynamic Graph-HMARL | 100 | -6706.21 | 1464.759182 | -33531.05 | 7323.795909 | invalid max 0.0; mission critical block max 0.0 | audited fallback from `mean_agent_return` |
| KEEP reproduced | 100 | -195.1 | 65.2865 | n/a | n/a | upstream evaluator 未暴露 | upstream `evaluation.py` |

差距解释：M8 的 KEEP-style mean score 比 KEEP 低 `6511.11` 分；按负分绝对值看，M8 约为 KEEP 负分幅度的 `34.37x`。因此严格口径下，M8 不能作为击败 KEEP 的性能方法。

## 论文写法边界

可以写：

- M8 是一个稳定、可诊断的 Graph-HMARL 主线，在项目 evaluator 下保持 invalid/critical safety 为 0，并提供 intent、responsibility tie-break、action-selection 等诊断。
- KEEP 是本项目复现到的更强 external performance baseline。
- M8 与 KEEP 的比较必须使用 `mean_step_mean_reward_score` / KEEP-style score，并显式标注旧 M8 run 使用 `mean_agent_return` fallback。

不能写：

- M8 优于 KEEP。
- M8 达到 leaderboard-equivalent SOTA。
- M8 raw `total_return` 可以直接与 KEEP upstream score 比。
- M8 的 safety/diagnostics 优势等同于 reward performance 优势。

## 后续表格规则

1. 新 run 必须显式记录 `step_mean_reward_score`。
2. 与 KEEP/leaderboard-style score 比较时，主列使用 `mean_step_mean_reward_score`，标准差使用样本标准差。
3. 旧 M8 100 x 500 只能在写明 fallback 审计条件时使用 `mean_agent_return`。
4. `total_return` 只作为项目内部诊断或附录列，不进入与 KEEP 的直接主比较。

## 产物

- 审计脚本：`scripts/audit_m8_keep_strict_alignment.py`
- 审计产物目录：`runs/m8_keep_strict_alignment_20260601/`
- 机器可读审计：`runs/m8_keep_strict_alignment_20260601/alignment_audit.json`
- 对齐表：`runs/m8_keep_strict_alignment_20260601/strict_alignment_rows.csv`
- 运行摘要：`runs/m8_keep_strict_alignment_20260601/m8_keep_strict_alignment_summary.md`
