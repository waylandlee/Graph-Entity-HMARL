# M15 Structured Graph-PPO with Evidence-Gated Safety Diagnostics Research Plan

## Material Passport

- 阶段：M15 论文主线重构
- 目标层次：面向 CCF-B+ 会议/期刊的性能与机制兼具主线
- 上游证据：M8 official-style 100 x 500、KEEP reproduced 100 x 500、M14 evidence-gated Hold
- 当前决策：不继续小修 M8；冻结 M8/M14 为诊断资产；启动 M15 新主线预研
- 执行原则：先接口与评价口径，再小门训练/评估；20 x 500 未显著缩小与 KEEP 差距时停止性能型路线


## Full Redesign Update

2026-05-31 更新：用户明确要求 M15 做全面大改，以达到能与 reproduced KEEP 正面对比的程度。现将 M15 的主入口升级为 `docs/04_experiments/m15_full_redesign_blueprint.md`。新蓝图把 M15 定义为 `Heuristic-Informed Structured Graph-Action PPO`，要求重建控制核心，而不是继续小修 M8 或把 M14 C 级 clue runtime 化。

关键变化：

- 旧 M8 intent/mediator/tie-break 链退为诊断资产，不再作为 M15 主控路径。
- M15 控制核心改为 operational graph state + valid structured action enumerator + node/edge/global action heads + independent PPO。
- 引入 top heuristic insight：valid host awareness、round-robin Analyse、Restore/Remove reactive policy、traffic policy prior。
- M14 evidence gate 在 A/B 证据出现前只做 logging，不做 action override。
- 20 x 500 未显著缩小与 KEEP 的差距时，停止性能型路线。

## 为什么需要 M15

当前 M8 已能在 official-style 100 x 500 协议下稳定运行，并且 invalid action rate 与 mission critical block rate 均为 0。但 M8 的 mean total return 为 -33531.05，mean-agent return 为 -6706.21；KEEP 本地 reproduced 100 x 500 mean 为 -195.1，接近其公开 leaderboard 结果。即使考虑 reward aggregation 口径不同，当前差距仍然过大。

M14 的结论也很清楚：复杂 hetero/entity/context evidence 有诊断价值，但 A/B promotable profiles=0，clean helpful candidate files=0，只有 C 级 source-local clue 和 D 级 mixed harmful profiles。因此不能把 M14 直接接入 runtime、closed-loop、训练或 actor/action-head 集成。

因此，若目标是 CCF-B+，M15 必须重构论文主线。M15 不应继续沿着“M8 + 更多 relation/hetero 补丁”的路线走，而应吸收 KEEP 的成功结构：动态 observation graph、node/edge/global 结构化动作头、GNN actor-critic 和 PPO 训练；同时保留本项目已有优势：safety metrics、intent diagnostics、evidence-gated risk audit 与 mission-aware 解释。

## 核心研究问题

M15 应回答三个问题：

1. 结构化 graph-action policy 是否能显著缩小 M8 与 KEEP 之间的性能差距？
2. 本项目已有的 safety / intent / evidence diagnostics 能否为 KEEP 类 graph PPO 提供更强解释性和安全审计能力？
3. evidence gate 是否可以作为 conservative diagnostic/overlay，而不是直接替代 actor 或把 M14 C 级 clue 放权到动作输出？

## 候选路线评估

| 路线 | 描述 | 优点 | 风险 | 决策 |
| --- | --- | --- | --- | --- |
| M8++ 局部优化 | 继续调 mediator、tie-break、preference loss 或 graph mode | 工程改动小，复用现有框架 | 无法解决结构性性能差距；容易重复 M9-M14 No-Go | 不作为 CCF-B+ 主线 |
| M14 runtime 化 | 把 hetero/entity evidence gate 接入 actor/selector | 能延续复杂图创新 | A/B gate=0，mixed harmful 严重，证据不足 | 禁止 |
| KEEP 复用/改写 | 直接基于 KEEP 代码继续改 | 性能起点高 | 容易变成 baseline fork；论文贡献和代码归属不清 | 不直接复制代码 |
| M15 structured graph-action PPO | 在本项目内重建结构化图动作 PPO，并接入本项目诊断/安全审计 | 有性能提升路径，也有差异化贡献 | 工程量较大，需要严格小门 | 采用 |

## M15 架构草案

```text
CAGE4 / BlueEnterpriseWrapper observation
  -> Dynamic observation graph
  -> Structured action candidates
       - node-level host actions
       - edge-level traffic actions
       - global/no-target actions
  -> GNN actor-critic PPO
  -> Safety / intent / evidence diagnostics
  -> Optional conservative overlay only after A/B evidence gate
```

### 1. Observation Graph

M15 的图表示应优先服务动作结构，而不是先追求复杂 hetero relation。建议第一版使用较清晰的 typed homogeneous graph 或轻量 typed graph：

- host / server / user host
- subnet / router
- traffic edge / subnet connectivity
- process / port / decoy
- file / suspicious artifact
- optional mission/global context

第一版不要直接继承 M13/M14 的复杂 hetero actor 放权路线。原因是 M14 已证明当前 relation/entity context 无法形成 A/B runtime gate。M15 的图首先要服务稳定性能和 action grounding。

### 2. Structured Action Head

M15 的核心差异应放在动作结构上。当前 M8 的层次 intent/action 解释强，但性能弱；KEEP 的成功说明 CAGE4 更需要 action head 与网络图结构对齐。

建议 M15 actor 输出三类动作：

| Action head | 对象 | 动作例子 | 设计目的 |
| --- | --- | --- | --- |
| Node-level head | host nodes | Analyse, Remove, Restore, DeployDecoy | 让 host 防御动作直接绑定 host embedding |
| Edge-level head | subnet/router pair | AllowTrafficZone, BlockTrafficZone | 让 traffic-control 动作直接绑定 edge/subnet relation |
| Global/no-target head | whole state | Monitor / Sleep / no-target action | 处理无需 host target 的动作 |

动作空间最终必须通过本项目 `ActionCatalog` 或等价结构翻译回 CybORG legal action，并记录 `(action_type, target_entity)`，保证和 M8/M14 诊断链兼容。

### 3. Actor-Critic

第一版采用 independent PPO，更接近 KEEP 的可行路径：

- 5 个 blue agents 各自 actor-critic，先不做 centralized critic。
- actor 使用 GNN 编码后的 node/edge/global embeddings 输出结构化动作分布。
- critic 使用 graph-level embedding 输出 scalar value。
- agent 4 管理多个 subnet 时，需要显式处理 multi-subnet batching，避免把它当成普通单 subnet agent。

后续如果 independent PPO 有明显性能信号，再考虑共享 encoder、agent-specific heads 或 centralized value。不要一开始引入过多 MARL 复杂度。

### 4. Communication

KEEP 使用 8-bit message 共享 compromised/scanned 信息。M15 可以分两阶段处理：

1. M15-core：先不依赖 message，优先跑通 graph-action PPO 与诊断链。
2. M15-msg：若 M15-core 有性能信号，再加入 8-bit message features，并做 message ablation。

这样能避免在最初阶段同时调 graph、action head、message、safety overlay。

### 5. Safety / Intent / Evidence Diagnostics

M15 的差异化贡献不应是“比 KEEP 多一个复杂补丁”，而应是：

- 同时报告 performance 和 safety/diagnostic metrics。
- 对每个 action 记录 graph candidate、selected head、target entity、legal mask、risk/evidence context。
- 保留 M8/M14 的 invalid action、mission critical block、traffic-control action rate、intent/action-type entropy、target distribution、replacement harmful-risk audit。
- evidence gate 在 A/B evidence 前只做 logging，不做 action override。

## 与 KEEP 的关系

KEEP 是 reproduced external baseline，不是 M15 的代码母体。M15 可以吸收以下设计经验：

- 动态 observation graph 比 flat observation 更适合 CAGE4。
- node/edge/global action decomposition 能更好匹配 cyber defense 动作。
- GNN actor-critic + PPO 是已被 leaderboard 结果验证的可行路线。
- 8-bit inter-agent messages 可能有价值，但不应在第一版同时引入所有复杂性。

M15 不应直接复制 KEEP 代码作为本项目方法。若后续复用任何 KEEP 代码片段，必须检查 license、保留 attribution，并在论文中清楚说明；更推荐在本项目框架内重新实现必要思想。

## 评价口径

M15 必须从一开始同时记录两类 reward aggregation：

| 指标 | 定义 | 用途 |
| --- | --- | --- |
| `sum_agent_return` | 5 个 blue agent return 求和 | 与 M8 现有日志兼容 |
| `mean_agent_return` | `sum_agent_return / 5` | 与 KEEP score 尺度更接近 |
| `step_mean_reward_score` | 每步 `mean(rew.values())` 后求和 | 与 KEEP upstream evaluator 对齐 |

论文主表不得混用未说明的 reward 口径。M15 与 KEEP 的主比较优先使用 `step_mean_reward_score` 或明确说明等价/不等价。

## 阶段计划与 Go/No-Go

### M15-0：冻结和口径对齐

目标：

- 冻结 M8/M14，不再小修。
- 明确 M8、KEEP、M15 的 reward aggregation。
- 若必要，补一个轻量 evaluator alignment 工具，输出 `sum_agent_return`、`mean_agent_return`、`step_mean_reward_score`。

Go 条件：

- 文档中所有主表都带 metric definition。
- M15 设计不依赖 M14 C 级 clue 放权。

Stop 条件：

- 继续围绕 M8/M14 做局部优化，导致主线再次发散。

### M15-1：接口与动作翻译 smoke

目标：

- 实现 observation graph builder 的最小版本。
- 实现 structured action head 到 CybORG action 的 translator。
- 实现 legal action mask / invalid action check。
- 不训练，只做 reset/step smoke。

建议运行：

- 1 episode x 20 steps action translation smoke。
- 1 episode x 500 steps random/model-sample smoke。

Go 条件：

- 无崩溃。
- invalid action rate = 0。
- action log 可记录 node/edge/global head 与 target entity。

Stop 条件：

- action translator 不稳定。
- agent 4 multi-subnet batching 处理不清楚。
- legal mask 与 action id 对不齐。

### M15-2：最小 PPO 训练闭环

目标：

- independent PPO 跑通。
- 训练日志无 NaN。
- checkpoint 可保存/加载。
- evaluation 可输出 M8/KEEP 对齐指标。

建议运行：

- tiny train：极小 update / rollout，仅验证链路。
- eval：2 x 500。
- pilot：5 x 500。

Go 条件：

- invalid action rate = 0。
- checkpoint 加载评估稳定。
- score 有限且明显优于随机/崩溃级策略。
- action distribution 不完全 collapse 到单一 no-target action。

Stop 条件：

- PPO loss 不稳定或 NaN。
- 长回合频繁卡死。
- score 与 action distribution 显示策略没有学习信号。

### M15-3：小规模性能判断

目标：

- 在不启动大规模训练/评估前判断 M15 是否有性能潜力。

建议运行：

- 固定训练预算的 small pilot。
- 20 x 500 evaluation。
- 与 M8、KEEP 同口径比较。

Go 条件：

- 相比 M8 aligned score 有数量级改善。
- 与 KEEP 差距明显缩小。
- safety metrics 保持干净：invalid=0，mission critical block 不反弹。
- action entropy / target distribution 不表现为 trivial collapse。

Stop 条件：

- 20 x 500 仍远弱于 KEEP，且没有清晰可解释的性能上升趋势。
- 性能提升来自不安全 traffic behavior 或 mission critical block。
- evidence diagnostics 显示大量 mixed harmful replacements。

### M15-4：official-style confirm

目标：

- 只有 M15-3 通过后，才跑 100 x 500。

建议运行：

- 100 x 500 official-style。
- 至少一个 holdout seed group。
- 保留完整 action/evidence diagnostics。

Go 条件：

- M15 接近 KEEP，或者形成明确的 performance/safety/diagnostic trade-off。
- 能作为 CCF-B+ 主表方法。

Stop 条件：

- 与 KEEP 差距仍大，且相比 M8 没有足够贡献。

### M15-5：消融与论文矩阵

只有 M15-4 通过后才做。

必要消融：

- no structured action head / flat action head。
- no graph encoder / tabular-only 或 entity-lite。
- no safety diagnostics / diagnostics-only logging。
- no evidence overlay。
- no message features。
- independent agents vs shared encoder/head，如果实现。

主表应至少包含：

- KEEP reproduced baseline。
- M8 dynamic Graph-HMARL baseline。
- M15 full。
- M15 ablations。

## 实验效率约束

- 不直接启动 100 x 500。
- 不同时修改 graph、message、safety overlay、critic、centralized value。
- 每个阶段必须先有 smoke，再有 pilot，再有 confirm。
- 大运行期间减少轮询，只记录最终结果。
- 每个 No-Go 都要写清楚失败原因，避免重复 M9-M14 的发散探索。

## 预期论文贡献

如果 M15 成功，论文贡献可以重写为：

1. 提出面向 CAGE4 的 structured graph-action PPO，将 host/node action、traffic/edge action 与 global/no-target action 显式分解。
2. 在 reproduced KEEP 强基线和 M8 Graph-HMARL 诊断基线下，验证 M15 的性能与安全表现。
3. 提供 safety/intent/evidence diagnostics，使 graph PPO 的动作选择可审计。
4. 基于 M14 evidence gate 负结果，证明复杂 relation evidence 需要严格门控，不能直接放权到 actor。

如果 M15 不成功，论文应切换为机制分析型：

- M8 作为可解释框架。
- KEEP 作为强性能基线。
- M14 作为 evidence-gated graph integration 的负结果。
- M15 作为 structured graph-action 重构尝试的边界实验。

## 当前禁止事项

- 禁止把 M14 C 级 exact clue 接入 runtime selector。
- 禁止在 M15-3 前启动 100 x 500。
- 禁止把 KEEP 代码直接混入本项目方法而不做 license/attribution 审查。
- 禁止用未对齐 reward aggregation 写性能优越结论。
- 禁止同时大改 actor、critic、message、evidence overlay 和 training objective。

## 下一步最小行动

1. 建立 M15 implementation design note，列出需要新增/复用的模块。
2. 先做 evaluator alignment：M8/M15/KEEP 都输出可解释 reward aggregation。
3. 做 structured action translator 的只读/无训练 smoke。
4. 只有 action translator 与 logging 稳定后，才进入 tiny PPO train。

## 相关文档

- `docs/06_writing/ccf_b_plus_submission_assessment.md`
- `docs/04_experiments/m8_keep_comparison_protocol.md`
- `docs/04_experiments/m14_hetero_evidence_gated_plan.md`
- `docs/04_experiments/results_summary.md`
- `docs/00_project_management/decision_log.md`
- `docs/00_project_management/task_board.md`

## M15-1 Baseline Gate Completion

M15-1 的 random-valid 与 heuristic-only `1 x 500` smoke 已完成。两个运行均满足 invalid action rate = 0、node grounding rate = 1.0、edge grounding rate = 1.0。random-valid score 为 `-6368`，heuristic-only score 为 `-1707`。因此 M15-1 接口门控和强启发式门控通过。下一阶段只允许执行 M15-2 tiny PPO train + `2 x 500` eval；在 tiny PPO 的 checkpoint/load、loss 稳定性、action distribution 和安全指标通过前，不得启动 5/20/100 x 500。

## M15-2 Tiny PPO Gate Result

`m15_structured_ppo_tiny_1u_2x500_seed1510` 完成真实 structured graph-action PPO tiny gate：1 update / 20 rollout steps / 2 PPO epochs，`2 x 500` eval 后 checkpoint reload success，invalid action rate = 0，mission critical block rate = 0。但 score 为 `-2345.5`，弱于 heuristic-only `-1707.0`，且 selected heads 为 `global=4634,node=356,edge=0`，说明当前 tiny policy 存在 Monitor/global collapse。判定为：工程闭环 Go，性能/分布 Hold；不得进入 5 x 500、20 x 500 或 100 x 500。下一步仍属于 M15-2：优先低成本修复训练信号和 action-head 分布，再重复 tiny gate。

## M15-2 Heuristic-Prior Tiny Gate Result

`m15_structured_ppo_tiny_prior3_1u_2x500_seed1511` 在不扩大训练规模的前提下加入 heuristic prior coef `3.0`。`2 x 500` score `-1477.5`，invalid action rate `0.0`，mission critical block rate `0.0`；selected heads 为 `node=4934,edge=56,global=0`，说明上一轮 `Monitor/global` collapse 已被修复。该结果优于 heuristic-only `-1707.0`，因此 M15-2 tiny gate 通过，可以进入 `5 x 500` 小 pilot。但这仍不是 M15-3/4 的性能确认，禁止直接运行 `20 x 500` 或 `100 x 500`。5 x 500 的 Go 条件是：score 不弱于 heuristic-only，invalid=0，critical block=0，action head 不重新 collapse，checkpoint reload 正常。

## M15-2/3 5 x 500 Small Pilot Result

`m15_structured_ppo_prior3_pilot_1u_5x500_seed1512` 保持极小训练预算，仅将 eval 扩大到 `5 x 500`。结果 score `-1226.2`，invalid `0.0`，mission critical block `0.0`；selected heads 为 `node=12333,edge=142,global=0`。该结果优于 heuristic-only 和 prior tiny gate，且未出现 global collapse，因此允许进入 `20 x 500` 小规模性能判断。但 `100 x 500` official-style confirm 仍禁止，必须等待 20 x 500 的稳定性、安全性和动作分布通过。

## M15-3 20 x 500 Performance Gate Result

`m15_structured_ppo_prior3_perf_1u_20x500_seed1513` 完成 `20 x 500` 小规模性能判断。结果 score `-1855.8`，invalid `0.0`，mission critical block `0.0`；selected heads 为 `node=49331,edge=569,global=0`。虽然安全和动作分布保持干净，但 score 弱于 heuristic-only `-1707.0`，说明 5 x 500 的正信号不稳定。当前 M15-3 判定为 performance Hold/No-Go，禁止进入 `100 x 500` official-style confirm。下一步仍应保持低成本：先做 pure heuristic `20 x 500` 对齐对照、per-episode variance 分析、traffic prior 保守化或 behavior-cloning warm-start，再重复小门控。

## M15-3 Prior-vs-Heuristic Diagnostic Result

`m15_prior_vs_heuristic_20x500_diagnostic` 对齐比较 `m15_structured_ppo_prior3_perf_1u_20x500_seed1513` 与 `m15_heuristic_baseline_20x500_seed2513_aligned`。结果：policy mean `-1855.8`，heuristic mean `-1855.8`，mean delta `0.0`，exact score matches `20/20`，action summary mismatches `0`。`heuristic-prior coef=3.0` 当前等价于 heuristic lock，不是 PPO 学习贡献。因此 M15-3 保持 Hold/No-Go，禁止 `100 x 500`。下一步仍应低成本：降低 prior 系数并强制报告 policy-vs-heuristic divergence，或改为 behavior cloning warm-start 后再关/弱化 prior 做 tiny/5x500 门控。

## M15-2/3 Weak-Prior Shadow-Divergence Result

已完成 evaluation divergence logging 的第一轮修复：`train_m15_structured_ppo.py` 现在在评估阶段独立运行 shadow heuristic，用于记录 `heuristic_prior_match_rate` 与 `policy_vs_heuristic_action_divergence_rate`。核心测试 `12 passed`。

低成本 tiny gate 结果：

- `m15_structured_ppo_tiny_prior05_1u_2x500_seed1520`：prior 0.5，score `-1356.0`，invalid/critical `0.0/0.0`，match rate `1.0`，divergence `0.0`。
- `m15_structured_ppo_tiny_prior01_shadow_1u_2x500_seed1524`：prior 0.1，score `-1709.0`，invalid/critical `0.0/0.0`，match rate `1.0`，divergence `0.0`。
- `m15_structured_ppo_tiny_prior0_shadow_1u_2x500_seed1523`：prior 0.0，score `-8134.0`，invalid/critical `0.0/0.0`，match rate `0.0371`，divergence `0.9629`，selected heads `edge=4750,node=240`。

判定：继续扫 prior 系数 No-Go。弱 prior 仍是 heuristic lock；no-prior 虽然不锁 heuristic，但偏离方向是坏的 edge/BlockTrafficZone collapse。M15 当前应进入 BC warm-start 或 critic/initialization 修复的小门控，而不是扩大 episode 数。M15-4 `100 x 500` 继续禁止。

## M15-2/3 BC Warm-Start No-Prior Result

已实现默认关闭的 BC warm-start 入口：`--bc-warmstart-steps`、`--bc-warmstart-epochs`、`--bc-lr`。该入口只在显式传参时启用；默认 M15 PPO 语义不变。核心测试 `13 passed`。

低成本 tiny gate 结果：

- `m15_structured_ppo_bc20e5_prior0_1u_2x500_seed1530`：20 BC steps、5 epochs、95 examples，prior 0.0，score `-7265.0`，invalid/critical `0.0/0.0`，match/divergence `0.0345/0.9655`，selected heads `node=2776,edge=2214`。
- `m15_structured_ppo_bc100e20_prior0_1u_2x500_seed1531`：100 BC steps、20 epochs、495 examples，prior 0.0，score `-9301.5`，invalid/critical `0.0/0.0`，match/divergence `0.0423/0.9577`，selected heads `node=4990`，action type `Analyse=4990`。

判定：exact-action BC warm-start No-Go。它能改变 collapse 形态，但不能学到可用 heuristic 行为：弱 BC 仍有 edge-heavy bad divergence，强 BC 则变成 Analyse collapse。下一步不要继续堆 BC epoch；若继续 M15，应改成 head/action-type 分层 BC、top-k/label-smoothed BC、或加入最小 heuristic-state/context feature 后再做 `2 x 500` tiny gate。M15-4 `100 x 500` 继续禁止。

## M15-2/3 Action-Type Soft BC Result

已新增 `--bc-target-mode action_type`，用于把 BC target 从 exact heuristic candidate 放宽为同 action type 的候选集合。默认仍为 `exact_action`，因此历史运行语义不变。核心测试 `15 passed`。

低成本 tiny gate 结果：

- `m15_structured_ppo_bc_actiontype100e20_prior0_1u_2x500_seed1532`：BC target mode `action_type`，100 BC steps、20 epochs、495 examples，prior 0.0，score `-7710.0`，invalid/critical `0.0/0.0`，match/divergence `0.0459/0.9541`，selected heads `node=4990`，action type `Analyse=4990`，final BC loss `1.4465`。

判定：action-type soft BC No-Go。它降低了 supervised loss，但没有改变 eval collapse，仍然全 Analyse。继续只改 BC target mode 的价值很低。若继续 M15，下一步应改输入和决策结构：加入最小 heuristic-state/context feature，或显式 head/action-type auxiliary head，先用 `2 x 500` tiny gate 验证；否则暂停 M15 性能型路线。M15-4 `100 x 500` 继续禁止。

## M15-2/3 Action-Type Auxiliary Head Result

已新增 action-type auxiliary head：BC 阶段可用 `--bc-action-type-aux-coef` 训练 action-type classifier，eval 阶段可用 `--action-type-prior-coef` 给同类型候选 learned bias。默认系数为 0，因此历史运行语义不变。核心测试 `17 passed`。

低成本 tiny gate 结果：

- `m15_structured_ppo_actiontype_aux_prior2_1u_2x500_seed1540`：action-type aux coef `1.0`，action-type prior coef `2.0`，prior 0.0，score `-5738.5`，invalid/critical `0.0/0.0`，match/divergence `0.0311/0.9689`，selected heads `node=4990`，action type `Analyse=4990`。

判定：action-type auxiliary head No-Go。它比 action-type soft BC 有分数改善，但仍然是全 Analyse collapse，不能进入 `5 x 500`。当前 M15 的性能路线继续 Hold。若继续，应进入最小 heuristic-state/context feature 方案；若该方案也 No-Go，应暂停 M15 性能型路线并整理为负结果/边界实验。

## M15-2/3 Minimal Context-Feature Result

已新增最小 candidate context features：host alert、host subnet priority/responsibility、traffic intended/current/critical、traffic repair/block eligibility。这些特征来自现有 graph metadata，不注入 heuristic 最终动作。核心测试 `18 passed`。

低成本 tiny gate 结果：

- `m15_structured_ppo_context_actiontype_aux_1u_2x500_seed1550`：score `-6915.0`，invalid/critical `0.0/0.0`，match/divergence `0.0423/0.9577`，selected heads `node=4990`，action type `Analyse=4990`。

判定：minimal context feature No-Go。它没有解除全 Analyse collapse，且弱于上一轮 action-type auxiliary head。至此 M15-2/3 内的低成本修复均未通过小门控：weak prior 是 heuristic lock，no-prior 是 collapse，BC / soft BC / action-type aux / context feature 仍 collapse。因此 M15 性能型路线应暂停，禁止 `5/20/100 x 500`；下一步应整理 M15 为边界/负结果，或者另起真正的新 policy/training objective 重建。
