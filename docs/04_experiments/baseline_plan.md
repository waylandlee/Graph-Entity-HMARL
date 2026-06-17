# 基线计划

## 对比基线

1. `SleepAgent`
2. `RandomMaskedAgent`
3. `RuleBaseline`
4. `IPPO`
5. `MAPPO`
6. `H-MARL`
7. `H-MARL + mediator`
8. `Entity-HMARL`
9. `Graph Entity-HMARL`
10. `Graph Entity-HMARL + mission-aware mediator`

## 第一阶段目标

在任何学习型策略之前，先实现 `RandomMaskedAgent` 和 `RuleBaseline`。

## M8 前 RuleBaseline 冻结口径

RuleBaseline 已从最初的“首个告警主机 Analyse / 连续告警 Remove / 否则 Monitor/Sleep”升级为更公平的可解释基线：

- 告警响应：按 mission zone priority 和告警强度排序，优先处理高优先级 zone 的告警主机。
- 重复告警：同一 agent/host 连续达到阈值后从 `Analyse` 升级为 `Remove`。
- 恢复时机：重复告警主机在告警清除后只尝试一次 `Restore`，避免无休止 restore。
- 流量控制：优先恢复被阻断的 mission-critical intended-allowed edge；只对非 mission-critical 且 policy 不应允许的 edge 尝试 `BlockTrafficZone`。
- 安全边界：所有动作仍通过 `ActionCatalog.find_index()` 与 action mask 检查；不使用 TrueState 或未观测 compromise 信息。

M8 main 开始后不再根据最终评估结果继续调整 RuleBaseline，避免 baseline tuning 泄漏。
