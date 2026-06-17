# 图表规划

## 计划图表

1. 总体系统架构图。
2. CAGE4 subnet-level 图表示。
3. 实体动作解码流程图。
4. H-MARL 策略结构图。
5. conflict mediator 流程图。
6. 实验协议与扰动矩阵。
7. 主性能对比图。
8. 消融实验结果图。
9. 泛化差距分析图。

## M8 主表候选图表

1. M8 主性能表：Graph-HMARL dynamic、Graph-HMARL entity-lite、sleep、rule，使用 `m8_paper_table_confirm`，并在说明中引用 `m8_main_v2_compact_core` 作为少轮核心确认。
2. M8 泛化 gap 表：default 对 mission shift / true unseen 的 paired gap，突出 dynamic 与 entity-lite 的 unseen 稳定性差异。
3. M8 failure-case 表：dynamic 无 failure row；entity-lite 的 `mission_critical_block`、`mediator_intervention`、`tiebreak_overuse` 和少量 `intent_collapse`。
4. 模块删减表：GAT No-Go、shared-head collapse、flat/shared 弱对照、top-k/entropy/balance/margin 降级原因。

## 表格冻结入口

上述 M8 图表的数值与写作边界统一引用 `docs/04_experiments/m8_paper_tables.md`。论文写作时不要重新使用 `m8_main_final.json` 的 855 条 full matrix 作为已完成证据。
