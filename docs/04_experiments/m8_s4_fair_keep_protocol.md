# M8-S4 Fair KEEP-Chasing Protocol

本文件记录 M8 主线在 **不使用 KEEP teacher / 不作弊** 前提下，如何公平地追近 KEEP reward performance。这里的 “S4” 指 CAGE4 Scenario4 的公开拓扑与 agent 管辖规则；这些信息可以作为 benchmark-specific prior 使用，但必须和 KEEP 比较边界清晰分开。

---

## 1. 当前起点与目标

严格 KEEP-style 评价口径采用：

```text
step_mean_reward_score = sum_t mean_i reward_{i,t}
```

已知基准：

| Method | Episodes | KEEP-style mean score | Sample std | 说明 |
| --- | ---: | ---: | ---: | --- |
| KEEP reproduced | 100 | -195.1 | 65.2865 | 本地复现 KEEP evaluator |
| M8 dynamic Graph-HMARL | 100 | -6706.21 | 1464.759182 | safety/diagnostics 价值明确，但 reward 不竞争 KEEP |

阶段目标不是立刻声称超过 KEEP，而是先定位 reward gap 来源，并在公平边界内逐步把 M8 从 `-6k~-7k` 区间往 KEEP 拉近。

---

## 2. 公平边界

### 允许使用

- CAGE4 Scenario4 的公开拓扑、subnet/router、agent-scope、host 命名和 action metadata。
- 环境合法 action mask、observation 中可见的 alert/message/blocked state/mission preference。
- 基于公开拓扑的 role prior、action mask、rule mediator、训练时 curriculum 或 reward diagnostics。
- 非 KEEP 的手写规则 baseline，只要规则来源公开、可解释、可复现。

### 禁止使用

- KEEP 模型权重、KEEP action traces、KEEP 行为克隆或蒸馏。
- hidden simulator state、未来 red action、test seed 泄漏。
- 修改 reward、evaluator、episode length 或 strict score 口径。
- 反复调最终 official seeds 来做隐式过拟合。

若后续真的引入 KEEP distillation，必须单独命名为 `KEEP-guided` / `teacher-assisted` 分支，不能作为独立 fair comparison。

---

## 3. 已实现的公平追 KEEP hooks

### 3.1 Scenario4 公开拓扑模块

```text
src/cage4_eahmarl/envs/scenario4_topology.py
```

记录 Scenario4 subnet、router、agent 管辖区域、host limit、episode length、host/subnet 解析、mission-critical zone 判断，以及 `Scenario4FairnessPolicy`。该模块只编码公开 benchmark 信息。

### 3.2 topology-aware action mask

```text
src/cage4_eahmarl/envs/topology_action_mask.py
```

提供 `off/soft/hard` 三种模式：

- `off`：完全不启用 topology prior。
- `soft`：保留全局动作与本 agent 管辖范围内动作；可选择允许同组跨区 host action。
- `hard`：更严格地要求 host/traffic action 落在本 agent 直接职责范围内。

默认阻止 mission-critical zone 的 `BlockTrafficZone`，除非显式允许。

### 3.3 Scenario4 role prior

```text
src/cage4_eahmarl/training/scenario4_role_prior.py
```

对 intent logits 加弱偏置，使 agent 的高层 intent 更符合 Scenario4 职责划分。例如 restricted/operational agent 偏向 Recover/Investigate，admin/office/public-access agent 对 ControlTraffic/Monitor 有更高偏置。该 prior 是弱偏置，不直接替代策略网络。

### 3.4 Scenario4 rule mediator

```text
src/cage4_eahmarl/mediators/scenario4_rule_mediator.py
```

在原 `RuleMediator` 之前增加 Scenario4 拓扑投影：明显越界 host action 或 mission-critical block 会被投影到 Sleep，然后再进入常规 mediator。该 mediator 不读取 KEEP 行为或隐藏状态。

### 3.5 评估入口与矩阵 runner

```text
scripts/evaluate.py
scripts/run_m8_s4_eval_matrix.py
configs/m8_s4_fair_keep_eval_matrix.json
```

新增参数：

```text
--scenario4-topology-mask-mode {off,soft,hard}
--scenario4-role-prior-coef <float>
--scenario4-allow-cross-group-host-actions
--scenario4-allow-block-mission-critical
--scenario4-log-topology-mask-records
--mediator-mode scenario4_rule
```

默认全部关闭，保证旧 M8 评估兼容。长矩阵默认 `record_intents=false`，避免 500-step run 生成巨型逐步日志；单独 smoke run 可开启 compact action-selection audit。

---

## 4. Stage S4-E1：evaluation-only fair matrix（2026-06-04）

### 4.1 配置

- Checkpoint：`runs/m8_paper_table_confirm_train_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_seed702/checkpoint.pt`
- Episodes：每个 run `2 x 500`
- Eval seed group：`1706`；unseen scenario 使用 offset `+100 => 1806`
- 场景：`default_eval`、`mission_preference_shift`、`unseen_seed_eval`
- 变体：original rule、soft/hard topology mask、role prior 0.1/0.2、Scenario4 mediator
- 产物：`runs/m8_s4_fair_keep_eval_matrix_aggregate/`

### 4.2 结果表

| Variant | Overall step score | Delta vs original | Default | Mission shift | Unseen seed | Invalid | Critical block | Traffic ctrl | Soft penalty cand. |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `s4_e0_original_rule` | -6754.2 | +0.0 | -7304.0 | -7152.0 | -5806.5 | 0.000 | 0.000 | 0.200 | 0.398 |
| `s4_e1_mask_soft_rule` | -6754.2 | +0.0 | -7304.0 | -7152.0 | -5806.5 | 0.000 | 0.000 | 0.200 | 0.198 |
| `s4_e2_mask_hard_rule` | -6754.2 | +0.0 | -7304.0 | -7152.0 | -5806.5 | 0.000 | 0.000 | 0.200 | 0.198 |
| `s4_e3_mask_soft_role010_rule` | -6924.7 | -170.5 | -6418.0 | -6504.0 | -7852.0 | 0.000 | 0.000 | 0.200 | 0.198 |
| `s4_e4_mask_soft_role020_rule` | -6924.7 | -170.5 | -6418.0 | -6504.0 | -7852.0 | 0.000 | 0.000 | 0.200 | 0.198 |
| `s4_e5_mask_soft_role010_s4mediator` | -6924.7 | -170.5 | -6418.0 | -6504.0 | -7852.0 | 0.000 | 0.000 | 0.200 | 0.198 |

### 4.3 解释

1. **纯 evaluation-time topology mask 不提升 reward**：soft/hard mask 与原始 rule 变体分数完全一致，说明当前 checkpoint 的主要问题不是 obvious illegal/out-of-scope action。
2. **role prior 有固定场景收益但牺牲 unseen seed**：role prior 0.1/0.2 把 default 从 `-7304` 改到 `-6418`，mission shift 从 `-7152` 改到 `-6504`，但 unseen seed 从 `-5806.5` 降到 `-7852`。这更像固定拓扑/固定 seed 的 specialization，而不是稳健泛化。
3. **安全指标不是瓶颈**：所有变体 invalid rate 和 mission-critical block rate 都为 `0.0`。KEEP gap 主要来自有效防御动作、目标选择、动作时机和长期服务保持，而不是简单安全约束失败。
4. **下一步不能只靠后处理 mask**：如果要真正追 reward，应把 Scenario4 先验进入训练、rule/RL hybrid action proposal、或 target-ranking/action-value 机制，而不是只在评估时裁剪动作。


### 4.4 S4-D1 reward-driver diagnostics first pass

新增：

```text
scripts/analyze_m8_s4_reward_drivers.py
runs/m8_s4_fair_keep_eval_matrix_aggregate/m8_s4_fair_keep_eval_matrix_reward_driver_diagnostics.md
```

诊断不新增 rollout，只读取 S4-E1 的 `metrics.csv/config.json`。结果显示：

- 18 个 run 全部 `Restore rate = 0.000`，每个变体 `No-restore runs = 3/3`。
- invalid action rate 与 mission-critical block rate 仍全部为 `0.000`。
- traffic-control action rate 稳定约 `0.200`，说明变体更多改变 high-level intent bias，而不是形成更好的低层防御节奏。

解释：当前 reward gap 的核心嫌疑是缺少主动修复/清除/服务保持节奏，而不是简单越界动作或 unsafe block。下一步 fair rule/RL hybrid baseline 应显式覆盖 Restore/Remove/traffic timing，用来估计“基础防御节奏”可追回多少 KEEP gap。


---

## 5. Stage S4-R1：fair non-KEEP rule/rhythm baseline and hybrid（2026-06-04）

### 5.1 新增实现

```text
src/cage4_eahmarl/agents/scenario4_rhythm_baseline.py
scripts/run_m8_s4_rule_baseline_matrix.py
configs/m8_s4_r1_rule_baseline_matrix.json
configs/m8_s4_r1_hybrid_eval_matrix.json
```

`Scenario4RhythmBaseline` 只使用公开 Scenario4 topology、current observation alerts、legal action mask 和自身动作记忆。它显式编码基础防御节奏：repair critical connectivity、visible alert host Remove/Analyse、Remove 后 Restore、non-critical traffic block、可选 sparse maintenance Restore。它不是 KEEP teacher，不使用 KEEP action traces。

`evaluate.py` 还新增了 conservative hybrid proposal gate：

```text
--scenario4-hybrid-proposal {off,rule,rhythm}
--scenario4-hybrid-override-mode {restore_remove_when_policy_idle,restore_remove_always}
--scenario4-hybrid-action-types Remove,Restore
--scenario4-hybrid-policy-idle-types Sleep,Monitor,Analyse
```

默认关闭。S4-R1 使用 `rule` proposal 且只在 policy 选择 idle action、proposal 为 `Remove/Restore` 时覆盖。

### 5.2 Pure fair baseline 结果

| Variant | Overall | Delta vs M8 S4-E1 | Default | Mission | Unseen | Restore rate | Invalid | Critical block |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `s4_r1_existing_rule_s4mediator` | -3010.2 | +3744.0 | -3207.5 | -3207.5 | -2615.5 | 0.096 | 0.000 | 0.000 |
| `s4_r1_rhythm_maint25_s4mediator` | -3173.2 | +3581.0 | -3332.0 | -3332.0 | -2855.5 | 0.140 | 0.000 | 0.000 |
| `s4_r1_rhythm_remove_restore_s4mediator` | -3381.3 | +3372.9 | -3541.0 | -3541.0 | -3062.0 | 0.100 | 0.000 | 0.000 |
| `s4_r1_rhythm_analyse_restore_s4mediator` | -4615.3 | +2138.9 | -4675.0 | -4675.0 | -4496.0 | 0.087 | 0.000 | 0.000 |

### 5.3 Policy + fair rule hybrid 结果

Hybrid overall score `-4597.8`，相对 M8 S4-E1 overall `-6754.2` 改善 `+2156.4`。分场景：default `-4781.5`、mission `-5510.5`、unseen `-3501.5`；Restore rate 约 `0.053`，invalid/critical block 仍为 `0.0/0.0`。

### 5.4 S4-R1 解释

- S4-R1 明确证明：基础 Restore/Remove rhythm 可以公平追回大量 M8 reward gap。
- Pure fair rule baseline 明显强于 policy+rule sparse hybrid，说明当前 M8 policy 的 action timing/target selection 仍是瓶颈。
- 该路线不构成作弊：没有 KEEP teacher、hidden state 或 evaluator/reward 修改。
- 但 S4-R1 仍远弱于 KEEP `-195.1`，所以只能作为下一阶段 rule-guided/training-time prior 的证据，不是 KEEP-competitive claim。


### 5.5 S4-T1 rule-guided warm-start first gate（2026-06-04）

S4-T1 第一版没有采用 KEEP imitation，而是使用 fair `RuleBaseline + Scenario4RuleMediator` 作为 non-KEEP teacher，对 M8 `graph_hmarl` checkpoint 做 `1 x 500` supervised warm-start。训练目标为 teacher 执行动作 action CE + 高层 intent CE；teacher 只使用公开 Scenario4 topology、observation alerts、legal mask 和自身动作记忆。

| Item | Result |
| --- | ---: |
| Teacher rollout score | -3124.0 |
| Teacher Restore rate | 0.0866 |
| Mean supervised loss / latest | 3.1159 / 2.5814 |
| Warm-start eval overall | -6576.0 |
| Delta vs M8 S4-E1 | +178.2 |
| Delta vs S4-R1 hybrid | -1978.2 |
| Delta vs S4-R1 pure rule | -3565.8 |
| Eval Restore rate | 0.000 |
| Eval traffic-control rate | 0.000 |
| Eval intent collapse count | 5.0 |
| Invalid / critical block | 0.000 / 0.000 |

判定：**No-Go as-is**。这说明“teacher 会做 Restore/Remove”并不自动等价于“policy 学会 Restore/Remove rhythm”。naive BC 受 action/intent 分布不平衡影响，评估时仍会塌缩到低熵行为。下一步若继续 S4-T1，需要先做 non-collapse 设计：class-weighted action CE、显式 Recover/ControlTraffic 覆盖约束、balanced mini-batch、或把 rule teacher 改成 rollout-time proposal/gating，而不是直接扩大这一版 warm-start。


### 5.6 S4-T1b balanced rule-guided warm-start gate（2026-06-04）

S4-T1b 在 S4-T1 naive BC 基础上加入 `recover_restore` class-balance profile：`Remove/Restore` action CE 权重 `4.0`，`Recover` intent CE 权重 `3.0`，`Monitor/Sleep/Stabilize` 权重下调到 `0.25`。公平边界不变：teacher 仍是 non-KEEP fair rule，且不使用 hidden state 或 evaluator/reward 修改。

| Item | Result |
| --- | ---: |
| Teacher rollout score | -2021.0 |
| Teacher Restore rate | 0.0922 |
| Mean supervised loss / latest | 3.9352 / 0.5881 |
| Warm-start eval overall | -6576.0 |
| Delta vs S4-T1 naive | +0.0 |
| Delta vs M8 S4-E1 | +178.2 |
| Eval Restore / traffic-control rate | 0.000 / 0.000 |
| Eval intent collapse count | 4.0 |
| Eval intent-prob entropy | 1.536 |
| Invalid / critical block | 0.000 / 0.000 |

判定：**No-Go as pure BC**。class weighting 能改善 intent confidence/diversity 指标，但没有产生闭环 Restore/traffic 行为，也没有改善 reward。后续 S4-T1 路线不应继续靠单轮 supervised warm-start 加权，而应转向 rollout-time proposal/gating 或与 PPO/online data 结合的极小门控设计。


### 5.7 S4-R1b rollout-time fair hybrid sweep（2026-06-04）

S4-R1b 在 S4-T1/S4-T1b 纯 BC 路线 No-Go 后，测试 rollout-time fair rule proposal 是否能弥补 policy 的 action timing / target selection。新增 analyzer 从 `action_selection.jsonl` 中统计 `hybrid_override_rate` 和 override pair，因此 rule proposal 介入不会被隐藏。

| Variant / Gate | Overall | Δ vs M8 S4-E1 | Δ vs old S4-R1 hybrid | Override rate | Restore | Traffic | Invalid / Critical |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Compact best `s4_r1b_rule_always_rm` (`1x500`) | -2929.3 | +3824.9 | +1668.5 | 0.133 | 0.074 | 0.171 | 0.000 / 0.000 |
| Confirm `s4_r1b_rule_always_rm_confirm_2x500` | -2430.2 | +4324.0 | +2167.6 | 0.143 | 0.079 | 0.171 | 0.000 / 0.000 |

分场景确认结果：default `-2702.0`、mission `-2513.0`、unseen `-2075.5`。确认矩阵 override count 为 `2137/14970`，proposal Remove/Restore 为 `952/1185`。

判定：**Go to S4-C1 confirmation, but only as disclosed fair rule-proposal hybrid**。`restore_remove_always` 明显提升 reward 并保持 invalid/critical block 为零，但它不是纯 policy 能力；它是公开规则 proposal 在决策时接管约 `14.3%` 动作。论文中可以作为 fair fixed-topology hybrid controller 或 upper-bound diagnostic，不得写成 KEEP imitation 或 learned-policy SOTA。


### 5.8 S4-C1 multi-seed strict-aligned confirmation（2026-06-04）

S4-C1 固定 S4-R1b best `rule_always_rm`，执行 `5 eval seed groups × 3 scenarios × 1 episode × 500 steps`。该阶段不再选择变体，只确认 reward、safety 与 override-rate 稳定性。

| Item | Result |
| --- | ---: |
| Overall score mean ± std | -2175.0 ± 881.9 |
| Score 95% CI | [-2621.3, -1728.7] |
| Δ vs M8 S4-E1 | +4579.2 |
| Δ vs prior S4-R1b confirm | +255.2 |
| Δ vs S4-R1 pure rule | +835.2 |
| Gap to KEEP strict | -1979.9 |
| Override rate mean ± std | 0.155 ± 0.017 |
| Override rate 95% CI | [0.146, 0.164] |
| Restore / traffic-control rate | 0.086 / 0.168 |
| Invalid / critical block | 0.000 / 0.000 |

分场景均值：default `-2681.8`、mission `-2127.6`、unseen `-1715.6`。override proposal Remove/Restore 为 `2582/3223`。

判定：**Confirmed fair hybrid/controller reward-gap reduction**。S4-C1 足以支持“non-KEEP fair rule-proposal hybrid 显著缩小 M8 与 KEEP 的 reward gap，并保持 safety”这一结论；但仍不能支持 KEEP-level 或 pure learned-policy claim。下一步若继续追 performance，应做 S4-C2 lower-override variant 或 official-style larger evaluation。


### 5.9 S4-C2 low-override selected-type sweep (2026-06-04)

S4-C2 asks whether S4-C1 can be made cleaner by reducing override rate without losing too much reward. It uses `restore_remove_when_selected_type`: only policy-selected action types in a disclosed set may be overridden by fair `RuleBaseline` `Remove/Restore` proposals.

| Variant | Overall | Delta vs M8 S4-E1 | Delta vs S4-R1 pure rule | Default | Mission | Unseen | Override | Restore | Traffic | Invalid/Critical |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `s4_c2_sel_sma_allow_deploy_remove` | -2929.3 | +3824.9 | +80.9 | -3761.0 | -3023.0 | -2004.0 | 0.133 | 0.074 | 0.171 | 0.000/0.000 |
| `s4_c2_sel_sma_deploy_remove` | -3340.3 | +3413.9 | -330.1 | -3831.0 | -3052.0 | -3138.0 | 0.115 | 0.067 | 0.200 | 0.000/0.000 |
| `s4_c2_sel_sma_remove` | -3568.7 | +3185.5 | -558.5 | -3160.0 | -4424.0 | -3122.0 | 0.105 | 0.062 | 0.200 | 0.000/0.000 |
| `s4_c2_sel_sm` | -4243.0 | +2511.2 | -1232.8 | -4390.0 | -4588.0 | -3751.0 | 0.045 | 0.027 | 0.200 | 0.000/0.000 |
| `s4_c2_sel_sma` | -4466.7 | +2287.5 | -1456.5 | -4536.0 | -5146.0 | -3718.0 | 0.094 | 0.052 | 0.200 | 0.000/0.000 |

Decision: **No-Go as new best; useful tradeoff evidence**. The best selected-type variant `-2929.3` does not beat S4-C1 mean `-2175.0`; the lowest-override variant reaches only `-4243.0`. S4-C2 supports an override-performance tradeoff claim, not a KEEP-level or pure-policy claim.

Writing boundary: say that S4-C2 quantifies the fair selected-type override tradeoff. Do not say that it improves over S4-C1, reaches KEEP-level performance, or proves pure learned-policy capability.
### 5.10 S4-C3 official-style default 100x500 confirmation (2026-06-08)

S4-C3 runs the frozen S4-C1 best variant, `s4_c3_rule_always_rm_official_default_100x500`, at a larger official-style default-eval scale: `100 episodes x 500 steps`, eval seed group `5001`, train seed `702`. The setup keeps the same fair boundary: public Scenario4 information only, fair `RuleBaseline` proposal, `restore_remove_always`, proposal action types `Remove,Restore`, no KEEP weights/traces, no hidden state, no future red action, and no reward/evaluator changes.

| Item | Result |
| --- | ---: |
| Mean step score | `-2321.03` |
| Delta vs M8 S4-E1 | `+4433.2` |
| Delta vs old S4-R1 hybrid | `+2276.8` |
| Delta vs S4-R1 pure rule | `+689.2` |
| Gap to KEEP strict | `-2125.9` |
| Hybrid override rate | `0.152` (`37944/249500`) |
| Restore / traffic-control rate | `0.084 / 0.170` |
| Invalid / critical block | `0.000 / 0.000` |

Decision: **completed; confirm as default-only official-style fair hybrid/controller evidence**. S4-C3 is consistent with the S4-C1 reward-gap reduction story and remains safe, but it still depends on a disclosed rule-proposal override rate around `15%` and remains far from KEEP strict `-195.1`. It must not be written as pure M8 learned-policy capability or KEEP-level performance.



---

## 6. 下一阶段计划

### Stage S4-T1b：balanced/non-collapse rule-guided training

- S4-T1 naive BC 已完成并判定 No-Go；不要直接扩大该版本。
- 下一版只允许使用 non-KEEP fair teacher，但必须显式处理类别不平衡与闭环分布偏移：class-weighted action CE、intent/action balanced mini-batch、Recover/ControlTraffic 最小覆盖约束、entropy / anti-collapse diagnostic，或 rollout-time rule proposal gate。
- 小门顺序：先 `1 x 50` smoke 确认工程入口，再 `1 x 500` gate；只有 Restore rate、traffic-control/action diversity 和 default/mission/unseen reward 同时不劣化，才进入 `3 seeds x 2 episodes x 500 eval`。

### Stage S4-R1b：更严格公平 rule/RL hybrid sweep

- 基于 S4-R1 已验证的 fair rule proposal，扫描 override mode、policy idle set、allowed proposal action types、cooldown/target filters。
- 目标不是隐藏地替代 policy，而是定位“哪些 rule proposal 能稳定弥补 policy timing/target selection”；论文中必须标注 proposal gate 规则和触发比例。
- 若 hybrid 明显优于 S4-R1 first gate，应保留 held-out seed 做确认，禁止 final seed 调参。

### Stage S4-D2：reward-driver 细化诊断

- 追加 compromise/remediation proxy、service uptime/traffic consequence、Restore 后收益窗口、重复 Analyse/Monitor 无效段、per-agent contribution 等指标。
- 目的：把 `-6k` 的负分拆成可训练目标，避免继续只凭 total return 调参。

### Stage S4-C1：确认矩阵

- 已完成 `5 eval seed groups × 3 scenarios × 1 episode × 500 steps` strict-aligned confirmation。`rule_always_rm` mean score `-2175.0`，override rate `0.155`，invalid/critical `0.000/0.000`。
- 保留 held-out seed，不参与调参；任何 fixed-topology specialization 和 mean `15.5%` rule override 都要在论文中清楚披露。

### Stage S4-C2: low-override selected-type sweep

- Completed 9 selected-type variants. Best `s4_c2_sel_sma_allow_deploy_remove` reaches `-2929.3` with override `0.133`, below S4-C1. Lowest override `s4_c2_sel_sm` reaches override `0.045` but reward `-4243.0`.
- Conclusion: lower override is cleaner but not reward-competitive yet. The strongest current evidence remains S4-C1 `rule_always_rm` as fair hybrid/controller.

### Stage S4-C3: official-style default 100x500

- Completed Route A for the frozen S4-C1 best variant: `100 x 500` default_eval, eval seed group `5001`, score `-2321.03`, override `0.152`, invalid/critical `0.000/0.000`.
- This is larger default-only fair hybrid/controller confirmation, not mission/unseen generalization evidence and not pure learned-policy evidence.
- Remaining optional routes are mission/unseen official-style confirmation for the same frozen variant, or reward-driver guided low-override target/timing filters with explicit override-rate reporting.

---

## 7. 当前结论

As of 2026-06-08, M8-S4 fair KEEP-chasing has completed evaluation-only hooks, S4-D1 reward-driver diagnostics, S4-R1 fair non-KEEP rule/rhythm baselines, S4-T1/T1b warm-start No-Go checks, S4-R1b rollout-time fair hybrid sweep, S4-C1 multi-seed confirmation, S4-C2 low-override selected-type sweep, and S4-C3 official-style default `100 x 500` confirmation. The current strongest multi-seed evidence is still S4-C1 `rule_always_rm` with mean `-2175.0` and disclosed mean override around `15.5%`; S4-C3 adds larger default-only confirmation at `-2321.03` with override `0.152` and invalid/critical `0.000/0.000`. All hybrid claims must disclose rule override and remain fair hybrid/controller claims, not pure learned-policy or KEEP-level claims.
