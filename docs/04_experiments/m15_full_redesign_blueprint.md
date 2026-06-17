# M15 Full Redesign Blueprint: Heuristic-Informed Structured Graph-Action PPO

## Material Passport

- 阶段：M15 论文主线全面重构
- 目标：建设一个能与 reproduced KEEP 正面对比、并有 CCF-B+ 潜力的新主线
- 方法名建议：M15 Heuristic-Informed Structured Graph-Action PPO，简称 `M15-SGA-PPO`
- 上游证据：M8 official-style 100 x 500、KEEP reproduced 100 x 500、M14 evidence-gated Hold、AAAI-25 CAGE Challenge 4 Perspective
- 核心决策：不再小修 M8，不将 M14 C 级 clue 接入 runtime；重建控制核心，把 M8/M14 保留为诊断和消融资产
- 执行约束：先 evaluator alignment、action enumerator、smoke 和 tiny PPO；20 x 500 未明显缩小 KEEP 差距时停止性能型路线

## 一句话结论

M15 必须是一次真正的主线重构，而不是 M8 加补丁。新的主线应以 KEEP 证明有效的 `graph state + structured action + PPO` 为性能骨架，以 CAGE4 顶级 heuristic agent 的 valid-target、reactive remediation、traffic policy 经验作为可消融先验，以本项目已有的 safety / intent / evidence diagnostics 作为差异化解释层。旧 M8 的 intent/mediator/tie-break 控制链应退为 baseline 和诊断资产；M14 evidence gate 在出现 A/B 级证据前只做 logging，不做动作覆盖。

## 为什么必须全面重构

M8 的问题不是“某个模块还不够强”，而是主控链条太长、边界太模糊：

- M8 的 `intent -> action -> target -> mediator -> preference/tie-break` 链条很难归因。性能差时无法判断是 intent 错、target 错、tie-break 错，还是 preference/mediator 在互相抵消。
- M9-M14 已经反复证明，在旧框架上叠加 hetero relation、relation gate、replacement selector、target ranker 和 evidence clue，容易出现 source-local、cross-checkpoint 失效、mixed helpful/harmful、actor surface rotation 等问题。
- M8 虽然 safety clean，但 official-style 100 x 500 的 mean total return 为 `-33531.05`，mean-agent return 为 `-6706.21`；KEEP 本地 reproduced 100 x 500 mean 为 `-195.1`。这个差距不能靠小修主控链解释过去。
- M14 的最终信号是 A/B promotable profiles=0、clean helpful candidate files=0。它有诊断价值，但不支持 runtime/closed-loop/training。

因此 M15 的第一原则是删繁就简：把“决策控制”压缩为一个清楚的 graph-action PPO，把复杂 evidence 留在诊断层，而不是继续沿旧 H-MARL 链条加层。

## 与 KEEP 的定位关系

KEEP 是强外部 MARL baseline，不是 M15 的代码母体。M15 可以吸收 KEEP 的三个高价值思想：

- 使用动态 observation graph 表示网络状态。
- 把动作拆为 node、edge、global/no-target 三类结构化候选。
- 用 GNN actor-critic 和 PPO 训练，而不是依赖手工 target tie-break。

但 M15 不能只是“本项目 fork KEEP”。论文贡献需要体现在：

- 统一 reward/evaluator 口径后与 KEEP 做正面对比。
- 增加强 heuristic-informed prior，并做 no-prior 消融。
- 增加 safety / evidence / mission-aware diagnostics，解释为什么动作合法、安全、是否受 heuristic prior 影响。
- 引入强 heuristic baseline，避免只和 M8/KEEP 比而被质疑 baseline 不充分。

## M15 总体控制路径

```text
CAGE4 observation
  -> M15 Operational Graph State
  -> Valid Structured Action Enumerator
  -> GNN Encoder
  -> Node / Edge / Global Action Heads
  -> Heuristic-informed Logit Prior or BC Warm Start
  -> PPO Update
  -> Safety / Intent / Evidence Diagnostics
```

这个路径的核心只保留三件事：

1. 图状态：当前网络对象、任务上下文和可行动对象。
2. 结构化动作：host node actions、traffic edge actions、global/no-target actions。
3. PPO 学习：先 independent PPO，不在第一版引入 centralized critic、复杂 typed-edge attention 或 relation-gated actor。

## Operational Graph State

M15 的第一版图状态应服务 action grounding，而不是追求 M14 式复杂异构语义。

| 节点/对象 | 第一版必要性 | 建议特征 |
| --- | --- | --- |
| host / user host / server host | 必须 | exists、subnet、role、scanned、compromised/suspicious、last analysed/restored/removed、decoy count |
| subnet / router | 必须 | mission zone、traffic policy、blocked/open state、criticality、responsible agent |
| global / mission node | 建议 | step bucket、mission phase、agent id、episode progress |
| file / process / port | 可选精简 | malicious density、known bad process、open port、decoy or suspicious artifact |

| 边 | 用途 |
| --- | --- |
| host-in-subnet | host action grounding |
| subnet-connectivity | traffic action grounding |
| observed-connection | Monitor/Analyse 后的动态证据 |
| host-artifact/process | 可选 detection evidence |

关键原则：

- 必须显式记录 host existence，避免策略对不存在对象出动作。
- 必须记录 traffic policy 和当前 block/open 状态。
- 必须记录 action cooldown / action-in-progress，避免多步动作信用分配混乱。
- M14 relation evidence 不作为 actor 核心输入；它只进入 diagnostics。

## Structured Action Enumerator

M15 不再先选 intent，再通过 mediator/tie-break 找动作。它直接枚举合法的结构化动作候选。

### Node-Level Actions

作用于存在的 host：

- `Analyse(host)`
- `Remove(host)`
- `Restore(host)`
- `DeployDecoy(host)`

不存在的 host 不进入候选集。这个 hard mask 不应留给训练去学，因为 invalid target 是工程可判定约束。

### Edge-Level Actions

作用于 subnet/router pair：

- `AllowTrafficZone(src, dst)`
- `BlockTrafficZone(src, dst)`

edge 候选由 reachable routers、traffic policy、mission phase 和当前 traffic state 生成。所有 traffic action 必须记录 mission-critical risk context。

### Global / No-Target Actions

- `Monitor`
- `Sleep` 或 no-op，如果 CybORG 接口需要

global action 不能成为策略 collapse 的逃生口。若 global/no-target action rate 过高，必须触发诊断。

## Policy Architecture

### Encoder

第一版建议采用最稳妥的 GNN：

- 优先 GraphSAGE 或 GCN，选择项目依赖中最容易稳定实现的一种。
- 输出 host embeddings、subnet/edge embeddings、global embedding。
- agent id / responsible subnet 可作为 feature 或 embedding。

不建议第一版使用复杂 typed-edge attention、relation-gated actor 或多阶段 router。之前 M13/M14 的经验已经说明，这类机制很难归因，且容易产生局部有效但跨 checkpoint 失效的 evidence。

### Actor Heads

| Head | 输入 | 输出 |
| --- | --- | --- |
| host head | host embedding + global embedding | host action logits |
| edge head | src subnet embedding + dst subnet embedding + global embedding | allow/block logits |
| global head | global embedding | Monitor/Sleep logits |

所有 valid candidate logits 拼接成一个 categorical distribution。日志必须记录 selected head、action type、target、rank、logit、probability、mask reason。

### Critic

第一版使用 graph-level value：

- independent critic per agent。
- 输入 global graph embedding。
- 输出 scalar value。

不要一开始做 centralized critic。若 independent PPO 小门通过，再把 centralized value 作为 ablation 或后续增强。

## Heuristic-Informed Learning

AAAI-25 CC4 perspective 显示 top heuristic agents 强于 KEEP：Team UC 约 `-113 ± 35`、Team Lancer 约 `-118 ± 40`、Team Punch 约 `-142 ± 44`，Cybermonic/KEEP 约 `-193 ± 84`。这说明 M15 若要达到可比程度，不能完全忽略 heuristic insight。

建议使用两层 heuristic-informed 机制。

### 1. Hard Grounding

默认开启，不算策略偏置：

- valid host existence mask
- action-in-progress mask
- illegal traffic edge mask
- mission-critical traffic risk logging

这是合法性约束，不是 heuristic cheating。

### 2. Soft Heuristic Prior

作为 M15 的可消融创新候选，必须可关闭：

- Analyse priority：长期未分析且有 suspicious context 的 host 加 prior。
- Restore/Remove priority：connection event、malicious file 或 known bad process 后提高 remediation prior。
- Decoy prior：early phase 或关键 host 未布防时提高 DeployDecoy prior。
- Traffic prior：根据 communication policy 和 mission phase 对 Allow/Block 加 prior。
- Round-robin freshness：防止长期盯同一 host。

最小实现：

```text
final_logit = neural_logit + alpha * heuristic_prior_logit
```

`alpha` 从 0 开始小扫。第一阶段只做 logit prior；如果有效，再考虑 behavior cloning warm start：

```text
heuristic rollout -> action labels -> BC pretrain actor -> PPO finetune
```

BC 不应进入第一天目标。先把 enumerator、logging、heuristic-only 和 PPO core 跑通。

## Strong Heuristic Baseline

只复现 KEEP 还不够。由于官方文章中 top heuristic agents 明显强于 KEEP，论文至少需要一个 strong heuristic baseline，否则审稿人会问：为什么不和简单但强的规则策略比？

第一版 strong heuristic baseline 可以是 Lancer/Punch-like，而不必完整复现 UC/Lancer/Punch：

- valid host awareness
- round-robin Analyse
- 发现 malicious file / connection event 后 Restore 或 Remove
- early decoy 或 priority decoy
- traffic policy aware Allow/Block
- mission-critical traffic risk guard

该 baseline 有两重作用：一是论文主表 baseline，二是 M15 heuristic prior 的来源和 sanity check。

## Safety / Intent / Evidence Diagnostics

M15 的诊断层保留本项目已有优势，但不直接控制动作，除非后续 A/B gate 通过。

必须记录：

- invalid action rate
- mission critical block rate
- traffic-control action rate
- action head distribution
- action type entropy
- target entropy
- heuristic prior agreement rate
- neural-vs-prior logit gap
- selected candidate rank
- risky traffic candidate count
- M14 evidence rating if matched known profile

旧 M8 intent 可退化为 action-type taxonomy：

| Old intent | M15 diagnostic category |
| --- | --- |
| Investigate | Analyse / Monitor |
| Recover | Remove / Restore |
| Deceive | DeployDecoy |
| ControlTraffic | Allow/BlockTrafficZone |
| Stabilize | Sleep/no-op/low-risk monitor |

也就是说，intent 不再主控，只做解释标签。

## 与 KEEP 比较的评价口径

M15 从第一天起必须同时输出：

| 指标 | 定义 | 用途 |
| --- | --- | --- |
| `sum_agent_return` | 5 个 blue agent return 求和 | 与 M8 旧日志兼容 |
| `mean_agent_return` | `sum_agent_return / 5` | 方便与 agent 平均尺度比较 |
| `step_mean_reward_score` | 每步 `mean(rew.values())` 后求和 | 与 KEEP upstream evaluator 对齐 |

主表不得混用未说明口径。M15 与 KEEP 的核心比较优先使用 `step_mean_reward_score`，同时在附表给出 `sum_agent_return` 和 `mean_agent_return`。

## 阶段计划与门控

### M15-0：Evaluator Alignment

目标：

- 固定 M8、KEEP、M15 的评价脚本和 reward aggregation。
- 输出同一 run 的 `sum_agent_return`、`mean_agent_return`、`step_mean_reward_score`。
- 明确 KEEP reproduced 的 `-195.1 ± 65.2865` 是哪个口径。

Go 条件：

- 评价脚本能在 M8 和 KEEP 上输出同名指标。
- 文档中所有主表都带 metric definition。

### M15-1：No-Learning Smoke

目标：

- 实现 operational graph builder 最小版本。
- 实现 valid structured action enumerator。
- 实现 CybORG action translator 和 mask audit。
- 跑 random-valid、heuristic-only、untrained-neural sample。

建议运行：

- `1 x 20` action translation smoke。
- `1 x 500` random-valid smoke。
- `1 x 500` heuristic-only smoke。

Go 条件：

- invalid action rate = 0。
- 1 x 500 不崩溃。
- action logs 完整记录 head、target、mask reason、translator output。

Stop 条件：

- agent 4 multi-subnet batching 处理不清楚。
- legal mask 与 CybORG action id 对不齐。
- global/no-target action 在 smoke 中异常高且无法解释。

### M15-2：Tiny PPO

目标：

- independent PPO 训练闭环跑通。
- checkpoint save/load 稳定。
- evaluation 能输出与 KEEP 对齐的指标。

建议运行：

- very small update。
- `2 x 500` eval。
- 通过后才允许 `5 x 500`。

Go 条件：

- 无 NaN。
- invalid action rate = 0。
- checkpoint 加载后评估稳定。
- action distribution 不 collapse 到单一 no-target action。

### M15-3：Core PPO Pilot

目标：

- 测试 pure structured graph PPO，即 `alpha=0`。
- 判断是否存在基础学习信号。

建议运行：

- `5 x 500`
- `20 x 500`

Go 条件：

- 相比 M8 aligned score 有数量级改善。
- 与 KEEP 差距明显缩小。
- invalid=0，mission critical block 不反弹。

Stop 条件：

- 20 x 500 后仍远弱于 KEEP 且无清晰改善趋势。
- 策略出现 Monitor/Sleep collapse。
- traffic action 引入 mission-critical block。

### M15-4：Heuristic Prior Pilot

目标：

- 验证 soft heuristic prior 是否稳定提升 structured graph PPO。

建议运行：

- alpha sweep：`0`、`0.25`、`0.5`、`1.0`
- 每个先 `5 x 500`
- 仅候选 alpha 进入 `20 x 500`

Go 条件：

- 相比 alpha=0 稳定改善。
- 不牺牲 invalid/mission-critical safety。
- policy entropy 和 neural-vs-prior gap 显示不是纯 heuristic 复制。

### M15-5：Official-Style and Paper Table

只有 M15-3 或 M15-4 通过 20 x 500 后，才允许 100 x 500。

100 x 500 的最低论文门槛：

- 理想：进入 `-250` 到 `-200` 附近，接近 KEEP。
- 可接受但有风险：明显强于 M8，且提供明确 safety/generalization/diagnostic trade-off。
- 不足：仍远弱于 KEEP，且没有泛化或安全优势。此时不应包装为 CCF-B+ 性能主线。

## 主表建议

| 方法 | 角色 |
| --- | --- |
| KEEP reproduced | 强外部 MARL baseline |
| Strong heuristic baseline | CC4 top heuristic insight baseline |
| M8 dynamic Graph-HMARL | 本项目旧主线 baseline |
| M15-core | structured graph-action PPO |
| M15-prior | heuristic-informed structured graph-action PPO |
| M15-prior no diagnostics / diagnostics-only | 解释 M15 的安全与证据贡献 |

## 消融设计

完整消融只在 M15 official-style 有希望后执行。

必要消融：

1. no heuristic prior
2. no graph encoder / tabular-only
3. flat action head
4. no traffic edge head
5. no message features，如果引入 message
6. diagnostics-only，不做 evidence override
7. centralized critic，如果后续引入

## 泛化设计

AAAI-25 CC4 perspective 使用了以下变体：

- Constant Network Size
- Improved Decoy Detection
- Increased Phishing
- Stealthy Red
- Aggressive Red

M15 不应一开始跑完整泛化矩阵。建议：

1. default CC4 先过 100 x 500。
2. 先跑 Constant Network Size，因为它直接检验 valid host awareness。
3. 再选一个 red behavior shift，例如 Aggressive Red 或 Stealthy Red。
4. 只有 M15 接近 KEEP 后，才扩展完整泛化表。

## 风险与止损

| 风险 | 早期信号 | 处理 |
| --- | --- | --- |
| 图状态过复杂 | smoke 崩溃、agent4 batching 混乱 | 回退到 host/subnet-only graph |
| PPO 无学习信号 | 20 x 500 仍远弱于 KEEP | 引入 prior 或停止性能型路线 |
| prior 变成纯 heuristic | agreement 过高、entropy 过低 | 降低 alpha，做 no-prior 消融 |
| traffic 不安全 | mission critical block 上升 | 禁止进入 100 x 500 |
| 解释贡献不清 | 只比 KEEP 多日志，性能不够 | 转为机制分析型论文 |


## M15-0 执行状态

2026-05-31 已完成 evaluator alignment 小门：

- 新增 `docs/04_experiments/m15_evaluator_alignment_spec.md`。
- 代码指标链显式输出 `sum_agent_return`、`mean_agent_return`、`step_mean_reward_score`。
- 新增 `scripts/align_m15_evaluator_metrics.py`。
- 已生成 `runs/m15_eval_alignment_m8_keep_20260531/`。
- 当前同口径主比较列显示：M8 aligned `mean_step_mean_reward_score=-6706.21`，KEEP `mean_step_mean_reward_score=-195.1`。
- 验证：`tests/test_m15_evaluator_alignment.py tests/test_run_logger.py` 12 passed；`tests/test_m7_experiments.py` 56 passed。

下一阶段只允许进入 M15-1 structured action enumerator / operational graph state schema；不得直接启动 PPO、大训练或 100 x 500。

## 第一轮最小任务

1. M15-0：写 evaluator alignment spec，保证 M8/KEEP/M15 reward 口径可比。
2. M15-1：实现 structured action enumerator spec，不训练。
3. M15-1：实现 valid-host / valid-edge mask audit。
4. M15-1：跑 random-valid 和 heuristic-only 1 x 500 smoke。
5. M15-2：只有 smoke 全通过后启动 tiny PPO。

## 最终判断

M15 要达到能和 KEEP 比较的程度，必须从旧 M8 框架中“撤出控制复杂度”，重新围绕 graph-action PPO 构建性能骨架。M8/M14 的价值不在于继续主控，而在于提供 safety / intent / evidence diagnostics。真正值得写 CCF-B+ 的版本应是：

```text
M15-SGA-PPO = structured graph-action PPO
              + valid object grounding
              + heuristic-informed prior
              + safety/evidence diagnostics
```

如果这个版本在 20 x 500 后仍不能接近 KEEP，就不应继续扩大训练或评估，应转为机制分析型论文或重新选择更强的算法路线。
