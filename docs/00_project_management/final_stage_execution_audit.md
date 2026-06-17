# 阶段性创新提升计划执行审计与论文主线收敛

本文件用于审计“从 M8 结果封存到 M9-M12 创新性提升”的阶段性计划是否已经执行完毕，并给出当前论文主线的最终收敛口径。

## 审计结论

阶段性计划已执行完毕。所有分支均已有当前证据：

- M8 结果已封存，dynamic personalized 保持论文 fallback 主线。
- Learnable Responsibility Router 已实现、运行、聚合并判定 No-Go。
- Heterogeneous Cyber Entity Graph 已实现、confirm、node/edge 消融、relation final gate 并判定不进入主表。
- Topology-aware Router v2 已作为第二轮 router 重设运行并判定 No-Go。
- Relation-safe encoder damping 已运行并判定 No-Go。
- Relation-action credit 已运行并判定 No-Go。
- 论文路线已收敛为 M8 dynamic personalized 主线，M9-M12 写作角色为透明探索边界、附录诊断或未来工作。

因此，当前不再继续在 M9-M12 既有模块上做增量修补；下一步应进入论文写作和主表整理。若未来继续追求 hetero graph 主线化，应开新阶段，而不是把 M12 延续成系数 sweep。

## 原计划要求到证据映射

| 要求 | 当前证据 | 判定 |
| --- | --- | --- |
| 封存当前 M8 结果，避免后续失败改写主线 | `docs/04_experiments/m8_paper_tables.md`、`docs/04_experiments/m8_claim_evidence.md`、`docs/00_project_management/phase_0_6_completion_audit.md` | 完成 |
| 先做 Learnable Responsibility Router | `configs/m9_lrr_seed703_pilot.json`、`runs/m9_lrr_seed703_pilot_aggregate/`、D026 | 完成；No-Go |
| LRR 不成功则转向 Heterogeneous Cyber Entity Graph | `configs/m9_hetero_graph_prototype.json`、`configs/m9_hetero_graph_confirm.json`、D027-D028 | 完成 |
| 诊断 hetero graph 是否能成为主线 | `m9_hetero_graph_ablation`、`m9_hetero_relation_pilot`、`m9_hetero_final_gate`、D029-D031 | 完成；不进主表 |
| 继续尝试提升创新性但不强行堆模块 | `docs/04_experiments/m10_innovation_upgrade_plan.md`、`m10_topology_router_v2_pilot`、D032-D033 | 完成；Router v2 No-Go |
| 对 hetero relation 做稳定化重设 | `docs/04_experiments/m11_hetero_stabilization_plan.md`、`m11_hetero_relation_safe_pilot`、D034 | 完成；relation_safe No-Go |
| 验证 action/intent 层 relation-aware safety 约束 | `configs/m12_relation_action_credit_pilot.json`、`runs/m12_relation_action_credit_pilot_aggregate/`、`docs/04_experiments/m12_relation_action_credit_report.md`、D035 | 完成；relation-action credit No-Go |
| 根据结果收敛论文主线 | `docs/06_writing/contribution_statement.md`、`docs/06_writing/paper_outline.md`、本文档 | 完成 |

## 最终模块角色

| 模块/方向 | 当前角色 | 原因 |
| --- | --- | --- |
| Graph-HMARL dynamic personalized + `history_soft` + responsibility tie-break | 论文主线 | M8 paper table confirm 中 overall return 最好且 failure rows 为 0 |
| Graph-HMARL entity-lite personalized | 强消融 | default/mission 接近 dynamic，但 true unseen gap 与 failure rows 更明显 |
| Sleep / Rule baselines | 强基线 | 短预算下 sleep 很强，rule 提供可解释基线 |
| Shared heads | 负面对照 | shared-head collapse 稳定复现 |
| GAT encoder | 附录/No-Go | GAT qualification 中 return、intent、failure 均不支持进主表 |
| Learnable Responsibility Router | 附录/未来工作 | 未超过 argmax/fixed tie-break |
| Topology-aware Router v2 | 附录/未来工作 | 改变分布但引入 traffic-control 偏置，return 退化 |
| Heterogeneous Cyber Entity Graph | 结构候选/未来工作 | 有解释性和局部信号，但当前 confirm/final gate 不稳定 |
| Relation-aware encoder | 诊断/未来工作 | true unseen 强但 default/mission、tiebreak 和 safety 不稳 |
| Relation-safe damping | No-Go | 与原 relation 基本等价 |
| Relation-action credit | No-Go | 训练信号增强，但 evaluation tiebreak/safety 未修复 |

## 论文主线收敛口径

主文 Method 不应把 M9-M12 的失败模块混入最终算法。建议主线定义为：

1. entity-derived dynamic subnet graph representation；
2. personalized Graph-HMARL policy heads；
3. `history_soft` mission-aware preference loss；
4. deterministic responsibility tie-break for low-margin intent selection；
5. rule mediator / conflict logging as safety and interpretability backstop。

主文 Experiment 使用 M8 少轮证据链：

- `m8_main_v2_compact_core` 做交叉确认；
- `m8_paper_table_confirm` 做主性能表候选；
- failure-case 与泛化 gap 表解释模块删减；
- M9-M12 可放入 discussion/appendix，作为“更强创新方向的负结果与边界”。

## 后续阶段建议

当前项目已经具备完整论文写作入口。下一步不再是继续优化已有 M9-M12 模块，而是：

1. 整理论文主表、compact core 表、gap 表和 failure-case 表。
2. 画方法架构图、entity/action catalog 图、graph construction 图和实验流程图。
3. 起草论文初稿，重点解释为什么 dynamic personalized 是稳健主线，以及为什么 entity-lite、router、hetero/relation 被降级。
4. 如审稿或内部复核要求更强统计，只补 `dynamic/entity-lite/sleep/rule` 同口径小规模确认，不恢复 855 条 full final。

若未来另开创新增强阶段，推荐从以下方向之一重新开始：

1. counterfactual relation ablation；
2. relation-gated intent selection；
3. typed-relation auxiliary objective；
4. full HGT/R-GCN only after relation semantics and credit labels are stable。
