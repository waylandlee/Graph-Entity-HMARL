# M15 Final Boundary Report

更新时间：2026-06-01 01:44 Asia/Shanghai

## 结论

M15 `Heuristic-Informed Structured Graph-Action PPO` 已完成从 M15-0 到 M15-3 的阶段性验证。工程链路可用，structured node/edge/global action scorer、valid action grounding、checkpoint save/load、shadow heuristic diagnostics、BC warm-start、action-type auxiliary head 和 minimal context features 均已跑通；但性能型路线没有通过小门控。

最终判定：M15 性能型路线暂停，禁止进入 `5 x 500`、`20 x 500` 或 `100 x 500 official-style confirm`。M15 不应作为论文主性能方法写入主表；更适合写成 structured graph-action PPO 重构的边界实验/负结果。

## 已通过的工程门

| 阶段 | 证据 | 结论 |
| --- | --- | --- |
| M15-0 evaluator alignment | M8/KEEP/M15 统一 `mean_step_mean_reward_score`；相关测试通过 | 通过 |
| M15-1 action translator | `m15_action_translation_smoke_1x20_seed1501` invalid 0.0 | 通过 |
| M15-1 graph grounding | `m15_graph_grounding_smoke_1x20_seed1502` node/edge grounding 1.0/1.0 | 通过 |
| M15-1 random-valid baseline | `m15_random_valid_baseline_smoke_1x500_seed1503` score `-6368.0` | 通过；下界 |
| M15-1 heuristic baseline | `m15_heuristic_baseline_smoke_1x500_seed1504` score `-1707.0` | 通过；强启发式参考 |
| M15-2 tiny PPO loop | checkpoint save/load、`2 x 500` eval、invalid 0.0 | 工程通过 |
| diagnostics | shadow heuristic match/divergence、head/action distributions、candidate grounding | 通过 |

## 性能门控结果

| Run | 配置 | Eval | Score | Safety | 关键诊断 | 判定 |
| --- | --- | --- | ---: | --- | --- | --- |
| `m15_structured_ppo_tiny_1u_2x500_seed1510` | no prior | 2 x 500 | -2345.5 | invalid/critical 0.0/0.0 | global/Monitor collapse | Hold |
| `m15_structured_ppo_tiny_prior3_1u_2x500_seed1511` | heuristic prior 3.0 | 2 x 500 | -1477.5 | 0.0/0.0 | 看似优于 heuristic | 小门通过但需诊断 |
| `m15_structured_ppo_prior3_pilot_1u_5x500_seed1512` | heuristic prior 3.0 | 5 x 500 | -1226.2 | 0.0/0.0 | 小样本正信号 | 允许 20 x 500 |
| `m15_structured_ppo_prior3_perf_1u_20x500_seed1513` | heuristic prior 3.0 | 20 x 500 | -1855.8 | 0.0/0.0 | 弱于 heuristic-only | M15-3 No-Go |
| `m15_prior_vs_heuristic_20x500_diagnostic` | prior PPO vs pure heuristic | 20 x 500 | -1855.8 vs -1855.8 | 0.0/0.0 | exact score matches 20/20 | heuristic lock |
| `m15_structured_ppo_tiny_prior05_1u_2x500_seed1520` | prior 0.5 | 2 x 500 | -1356.0 | 0.0/0.0 | match 1.0, divergence 0.0 | heuristic lock |
| `m15_structured_ppo_tiny_prior01_shadow_1u_2x500_seed1524` | prior 0.1 | 2 x 500 | -1709.0 | 0.0/0.0 | match 1.0, divergence 0.0 | heuristic lock |
| `m15_structured_ppo_tiny_prior0_shadow_1u_2x500_seed1523` | prior 0.0 | 2 x 500 | -8134.0 | 0.0/0.0 | edge/BlockTrafficZone collapse | No-Go |
| `m15_structured_ppo_bc20e5_prior0_1u_2x500_seed1530` | exact BC weak | 2 x 500 | -7265.0 | 0.0/0.0 | edge-heavy bad divergence | No-Go |
| `m15_structured_ppo_bc100e20_prior0_1u_2x500_seed1531` | exact BC stronger | 2 x 500 | -9301.5 | 0.0/0.0 | all Analyse | No-Go |
| `m15_structured_ppo_bc_actiontype100e20_prior0_1u_2x500_seed1532` | action-type soft BC | 2 x 500 | -7710.0 | 0.0/0.0 | all Analyse | No-Go |
| `m15_structured_ppo_actiontype_aux_prior2_1u_2x500_seed1540` | action-type auxiliary head | 2 x 500 | -5738.5 | 0.0/0.0 | all Analyse | No-Go |
| `m15_structured_ppo_context_actiontype_aux_1u_2x500_seed1550` | minimal context features | 2 x 500 | -6915.0 | 0.0/0.0 | all Analyse | No-Go |

## 失败机制

M15 的失败不是单一 bug，而是一个稳定的训练/决策结构边界：

- 加 heuristic prior 会得到安全、干净的行为，但会 100% 复刻 heuristic，不能作为 PPO 学习贡献。
- 去掉 heuristic prior 后，当前 candidate scorer 会 collapse：早期偏 edge/BlockTrafficZone，后续 BC/aux/context 修复后偏 all Analyse。
- exact BC 不能学习 heuristic 的上下文分支，尤其无法稳定复现 `reactive_remove_alert`、`post_alert_restore` 和少量 `traffic_policy_prior`。
- action-type soft BC 降低了 supervised loss，但没有改变 evaluation collapse。
- action-type auxiliary head 有局部改善，但仍无法激活 Remove/Restore/traffic 分支。
- minimal context features 证明问题不只是缺少少量显式上下文字段，而是当前 candidate scorer + tiny PPO/BC objective 无法稳定学习分支控制逻辑。

## 与 KEEP/M8 的关系

- KEEP reproduced `100 x 500`：mean score `-195.1`。
- M8 dynamic official-style `100 x 500`：mean-agent / aligned score `-6706.21`。
- M15 目前没有产生可进入 official-style confirm 的学习型策略。
- M15 不应替代 KEEP 或 M8 dynamic 进入性能主表；可作为结构化动作空间重构尝试的负结果，帮助论证为什么仅把动作空间结构化仍不足以接近强启发式/KEEP 级表现。

## 论文可用表述

可写：

- “我们进一步尝试将 CAGE4 防御动作重构为 node/edge/global structured graph-action PPO，并建立了严格的小门控与 shadow heuristic diagnostics。”
- “结果显示，heuristic prior 能带来安全稳定行为，但会导致 heuristic lock；去除 prior 后，策略容易出现 action-head collapse。”
- “BC warm-start、action-type soft targets、action-type auxiliary head 和 minimal context features 均未在 `2 x 500` 小门控中产生可扩展学习策略。”
- “该负结果说明，在 CAGE4 中，结构化动作空间本身不足以替代强启发式控制逻辑；后续需要更强的训练目标、状态机式技能层或 offline imitation/RL objective，而不是继续微调当前 candidate scorer。”

不能写：

- 不能把 `heuristic-prior coef=3.0` 的结果写成 PPO 学习贡献。
- 不能把 `5 x 500` 的 `-1226.2` 写成稳定提升，因为 `20 x 500` 退化且后续诊断证明 heuristic lock。
- 不能进入 `100 x 500` official-style confirm。
- 不能声称 M15 接近 KEEP 或可作为当前论文性能主线。

## 下一步

当前 M15 性能型路线暂停。后续只有两类合理方向：

1. 写作方向：将 M15 作为 structured graph-action PPO 重构的边界实验/负结果，服务机制分析型论文。
2. 新方法方向：另起新的 policy/training objective 重建，例如技能层/option policy、offline imitation dataset、explicit finite-state remediation controller + RL selector、或更强的 credit assignment；这已经不是当前 M15 candidate scorer 的小修。

