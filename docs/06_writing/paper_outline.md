# 论文大纲

## 暂定题目

Graph Entity-HMARL for Mission-Aware Multi-Agent Cyber Defense in CAGE4

## 核心叙事

本文要回答的问题不是单纯把 CAGE4 reward 刷高，而是在动态网络防御中同时满足三件事：动作合法、任务关键流量不被误封、策略能在 seed 与 mission preference shift 下保持可解释的多 agent 分工。最终算法主线冻结为 Graph-HMARL dynamic personalized：动态图实体编码、个性化 agent heads、`history_soft` mission-aware preference loss、deterministic responsibility tie-break 和图约束 conflict mediator。

## 章节结构

1. 引言
   - 问题：CAGE4 中蓝方 agent 需要在安全响应和业务连续性之间做任务感知权衡。
   - 核心挑战：动作空间结构复杂、multi-agent 协同易产生冲突、flat/shared 策略容易出现 intent collapse。
   - 贡献摘要：图实体化接口、分层多智能体策略、任务偏好机制、少轮但可复现实验证据链。

2. 相关工作
   - Autonomous cyber defense / CAGE challenge。
   - Multi-agent reinforcement learning 与 CTDE。
   - Hierarchical policy、graph representation、action masking 和 safety-constrained RL。

3. CAGE4 防御问题建模
   - Observation 到 entity/action catalog 的结构化映射。
   - 动作表示：`(action_type, target_entity)`。
   - 指标：safety-constrained episodic return、invalid action、mission critical block、mediator intervention、intent entropy、paired generalization gap。

4. Graph Entity-HMARL 方法
   - Entity-lite 与 dynamic graph representation。
   - Intent/action/target 分层策略。
   - Personalized heads 对 shared-head collapse 的修复作用。
   - `history_soft` mission-aware preference loss。
   - Responsibility tie-break：定位为 deterministic evaluation-time 修复，而不是随机采样。

5. 图约束联合动作仲裁
   - Conflict mediator 的输入、冲突类型和输出。
   - 为什么 top-k mediator、hard guard 只作为诊断/负对照。
   - 与 mission preference 约束的关系。

6. 实验设计
   - M7 v3：进入 M8 的成熟化门控证据。
   - M8 targeted：true unseen seed、tie-break sensitivity、shared-head collapse。
   - M8 reduced/compact/confirm：用成本受控证据链替代 855 条 full final。
   - 主要表格入口：`docs/04_experiments/m8_paper_tables.md`。

7. 主结果
   - 主性能表：使用 `m8_paper_table_confirm`，比较 Graph-HMARL dynamic、Graph-HMARL entity-lite、sleep、rule。
   - Compact core 交叉确认表：说明 flat/shared/GAT/random 不再扩大。
   - 关键写法：dynamic 是稳健主线，不宣称每个单场景全面最优。

8. 消融、泛化与失败案例
   - 泛化 gap 表：default 到 mission shift / true unseen 的 paired gap。
   - Failure-case 表：dynamic 无 failure row；entity-lite、entity-lite H-MARL、flat H-MARL shared 的 failure 边界。
   - 模块删减表：核心、强消融、强基线、负面对照、附录/No-Go。

9. 讨论
   - 为什么 sleep 是短预算强基线。
   - 为什么 entity-lite 有价值但不升为最终主线。
   - 少轮证据链的边界：不是 full final 855 完整替代。
   - M9-M12 创新增强负结果：LRR、Topology Router v2、hetero relation、relation_safe 和 relation-action credit 均不进主表；它们用于界定更强异构图和可学习分工的后续研究边界。
   - 后续可补充的统计：只围绕 dynamic/entity-lite/sleep/rule 小规模同口径确认。

10. 结论
    - 总结 Graph Entity-HMARL 在 mission-aware CAGE4 防御中的稳健性、可解释性和删减后的模块边界。

## 图表放置计划

| 图表 | 放置章节 | 数据来源 |
| --- | --- | --- |
| 系统架构图 | 方法章节 | 代码模块与设计文档 |
| Entity/action catalog 图 | 问题建模章节 | `ActionCatalog` 与 entity-lite interface |
| Graph-HMARL 策略结构图 | 方法章节 | 模型实现与 module specs |
| Conflict mediator 流程图 | 仲裁章节 | mediator 实现与 failure type |
| 主性能表 | 主结果章节 | `runs/m8_paper_table_confirm_aggregate/` |
| Compact core 交叉确认表 | 主结果章节 | `runs/m8_main_v2_compact_core_aggregate/` |
| 泛化 gap 表 | 消融/泛化章节 | `*_generalization_gap.csv` |
| Failure-case 与模块删减表 | 消融/讨论章节 | `*_failure_cases.csv`、`m8_paper_tables.md` |
| M9-M12 负结果边界表 | 讨论或附录 | `final_stage_execution_audit.md`、`m12_relation_action_credit_report.md` |

## 当前禁止写法

- 不写“855 条 full final 已完成”。
- 不写“dynamic graph 全面优于 entity-lite”。
- 不写“entity-lite 无用”。
- 不把 top-k mediator、GAT、entropy/balance/margin 正则写成核心贡献。
- 不把 LRR、Topology Router v2、hetero relation、relation_safe 或 relation-action credit 写成已成功的核心贡献。
- 不只和 random baseline 对比；sleep/rule 必须进入核心结果边界。
