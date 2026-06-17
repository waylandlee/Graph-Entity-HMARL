# CCF-B+ 投稿定位与下一步路线评估

## 结论

如果目标明确是 CCF-B 以上会议或期刊，当前 M8 主线不建议作为最终性能主线继续小修小补。M8/M14 的价值应重新定位为诊断资产、负结果证据和安全/解释性支撑；下一步应启动新的论文主线 M15，而不是继续在 M8 上做局部优化。

核心判断：

- M8 可以支撑“可运行、可诊断、可解释的 Graph-HMARL 框架”叙事。
- M8 当前不能支撑“性能竞争性强、优于 leaderboard-level baseline”的 CCF-B+ 性能型论文叙事。
- KEEP 复现结果提供了强基线，也暴露了 M8 与 leaderboard-level graph PPO 路线之间的性能差距。
- M14 证明复杂 hetero/entity/context evidence 具有诊断价值，但没有 A/B 级可放权证据，不能成为新主线成功结果。

## 当前证据

| 证据 | 状态 | 对 CCF-B+ 的含义 |
| --- | --- | --- |
| M8 official-style 100 x 500 | 已完成；mean total return -33531.05，mean-agent return -6706.21，invalid/critical max 0 | 长时运行稳定，但性能弱 |
| KEEP reproduced 100 x 500 | 已完成；mean -195.1，std 65.2865 | 强外部基线可用，但削弱 M8 性能叙事 |
| M14 evidence gate | A/B promotable profiles=0，clean helpful candidate files=0 | 复杂图证据不能直接放权，只能作为诊断/安全边界 |
| M9-M13 探索 | 多数为 No-Go / Hold | 可写系统性失败边界，但不能混入主算法定义 |

注意：M8 与 KEEP 的 reward aggregation 不完全一致，论文表格必须显式标注 metric definition。M8 `total_return` 为 5 个 blue-agent return 求和；KEEP upstream score 为每步 `mean(rew.values())` 后求和。即使使用 M8 `mean_agent_return`，当前与 KEEP 的差距仍然很大。

## CCF-B+ 风险评估

若用当前 M8 直接写 CCF-B+，主要风险如下：

1. 性能不足：无法证明 M8 接近或优于 KEEP 这类 CAGE-4 强图 PPO 基线。
2. 创新焦点分散：dynamic graph、H-MARL、personalized heads、history preference、rule mediator、tie-break 等模块较多，但缺少一个足够锋利的核心算法贡献。
3. 外部基线压力高：KEEP 的本地复现接近 leaderboard score，审稿人会自然要求解释 M8 为什么差距很大。
4. M14 是负结果：它证明 evidence gate 目前不能放权，不是一个可部署新算法。
5. 单环境风险：若只在 CAGE-4 上验证，CCF-B+ AI/RL 方向会追问泛化性与算法普适性。

因此，当前 M8 原样更适合课程/硕士论文、workshop、或机制分析型文章；若要冲 CCF-B+，需要重构论文主线。

## 是否继续优化 M8

不建议继续做 M8 小修作为最终路线。

原因：

- M8 的短板不是一个参数、mediator 或 graph mode 能解决。
- M13/M14 已经证明继续叠加复杂 hetero relation 容易产生 mixed harmful evidence、source-local clue 和 cross-checkpoint 失效。
- KEEP 的成功来自完整路线：动态图观测、node/edge/global 结构化动作头、GNN actor-critic、大训练预算和 agent 通信；这不是在 M8 上补一个模块就能追上的。

M8 应冻结为：

- 现有框架主线的稳定结果。
- 安全/解释性诊断基准。
- 与 M15 或其他新主线对比的内部 baseline。

## 建议的新主线：M15

建议启动 M15：Structured Graph-PPO with Evidence-Gated Safety Diagnostics。

目标不是复制 KEEP，而是吸收 KEEP 的成功结构，同时保留本项目的诊断与安全贡献：

```text
动态 observation graph
+ node / edge / global structured action head
+ GNN actor-critic / PPO
+ M8/M14 safety, intent, evidence diagnostics
+ conservative evidence-gated safety overlay
```

M15 应该回答的问题：

1. 结构化 graph action head 是否能显著缩小与 KEEP 的性能差距？
2. M8/M14 的 safety / intent / evidence diagnostics 能否作为 KEEP 类强策略的解释与安全增强层？
3. evidence gate 是否只作为 conservative overlay，而不直接替代 actor/action head？

## M15 阶段安排

| 阶段 | 目标 | 允许操作 | Go 条件 | Stop 条件 |
| --- | --- | --- | --- | --- |
| M15-0 | 冻结现有证据 | 不改 M8/M14，只整理表格与 metric definition | M8/KEEP/M14 文档一致 | 不再追加 M8 小修 |
| M15-1 | 设计 structured graph-action prototype | 复用 KEEP 思路，接入本项目日志/诊断 | import + action translation smoke 通过 | 动作空间/接口不稳定 |
| M15-2 | 最小运行门控 | 2 x 500、5 x 500 | 无崩溃，invalid 0，score 不异常 | 接口错误或 safety failure |
| M15-3 | 小规模性能判断 | 20 x 500 | 明显缩小与 KEEP 差距，且保留诊断 | 仍远弱于 KEEP |
| M15-4 | official-style confirm | 100 x 500 | 接近 KEEP 或至少形成明确性能/诊断 trade-off | 无竞争性且无新机制发现 |
| M15-5 | 论文实验矩阵 | 多 seed、消融、KEEP/M8/M15 | 主张可被表格支持 | 证据不足则转机制分析论文 |

## 投稿策略

### 如果坚持 CCF-B+ 性能型论文

必须启动 M15。最低要求：

- M15 在相同或可解释的 reward aggregation 下接近 KEEP。
- 至少完成 KEEP、M8、M15 的主表。
- 至少完成 structured action head / evidence diagnostics / safety overlay 的消融。
- 必须报告 official-style 100 x 500。

### 如果转机制分析型论文

可以保留 M8 作为主线，但论文表述必须改变：

- 不声称性能领先。
- 主打可解释 Graph-HMARL 框架、long-horizon 安全稳定性、KEEP 强基线复现、M9-M14 系统性失败边界。
- M14 作为“复杂图证据不能轻易放权”的关键负结果。

该路线更稳，但冲 CCF-B+ 的不确定性仍然较高，尤其是 AI/RL 强会。

## 最终决策建议

面向 CCF-B+，建议：

1. 冻结 M8/M14，不再围绕 M8 做局部优化。
2. 以 KEEP 复现结果作为性能标尺。
3. 启动 M15 新主线，优先实现 structured graph-action PPO 原型。
4. 严格执行 2 x 500 -> 5 x 500 -> 20 x 500 -> 100 x 500 门控。
5. 若 M15 在 20 x 500 后仍远弱于 KEEP，立即停止性能型路线，转为机制分析型论文。

## M15 Detailed Plan Anchor

M15 的详细研究计划、架构草案、阶段门控和 Stop 条件已单独记录在 `docs/04_experiments/m15_structured_graph_ppo_research_plan.md`。该文档是后续执行 M15 的主入口；本文件只保留 CCF-B+ 投稿定位和路线选择摘要。

## 相关文档

- `docs/04_experiments/m8_keep_comparison_protocol.md`
- `docs/04_experiments/m14_hetero_evidence_gated_plan.md`
- `docs/04_experiments/results_summary.md`
- `docs/00_project_management/decision_log.md`
- `docs/06_writing/contribution_statement.md`

## 外部定位参考

- CCF 推荐国际学术会议和期刊目录：https://www.ccf.org.cn/Academic_Evaluation/By_category/2023-03-08/787209.shtml


## M15 全面重构补充

2026-05-31 更新：用户明确要求 M15 做全面大改，使其达到能与 reproduced KEEP 比较的程度。M15 的新主入口为 `docs/04_experiments/m15_full_redesign_blueprint.md`。该蓝图将 M15 定义为 `Heuristic-Informed Structured Graph-Action PPO`，核心不再是旧 M8 的 intent/mediator/tie-break 控制链，而是 operational graph state、valid structured action enumerator、node/edge/global action heads、independent PPO、heuristic prior 和 safety/evidence diagnostics。

对 CCF-B+ 投稿而言，M15 的最低成立条件也随之提高：不能只证明强于 M8，而应在 official-style `100 x 500` 或至少 `20 x 500` 小门中显著缩小与 KEEP 的差距；同时需要一个 strong heuristic baseline，以回应 CAGE4 官方文章中 top heuristic agents 强于 KEEP 的事实。
