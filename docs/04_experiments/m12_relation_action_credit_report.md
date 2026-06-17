# M12 Relation-action Credit 判定报告

本文件记录 M11 `relation_safe` No-Go 后的动作层 relation credit 实验。M12 的目标不是继续扩大 hetero graph 矩阵，而是验证：如果把 typed relation signal 直接约束到高风险 action/target 上，是否能够保留 relation-aware hetero 的 true unseen 收益，同时降低 tiebreak overuse、mission-critical block 和 mediator intervention。

## 实验目标

M11 证明 encoder-side damping 不足以修复 relation-aware hetero。M12 因此把约束位置从 GNN message passing 内部移动到 action credit 层：

1. 从 hetero graph 中识别 mission-priority subnet。
2. 对指向高优先级 subnet 的高风险 `BlockTrafficZone` 动作施加 relation-derived soft penalty。
3. 通过 `relation_action_penalty_coef=2.0` 检查训练期是否能形成可观察的 action preference 信号。
4. 用 frozen dynamic control、原 relation、relation-action credit 三组比较，判断该方向是否值得进入 confirm。

实现中有一个重要修正：实际 CAGE4 hetero traffic edge 的 `mission_critical` edge feature 为 0，M11 的 relation-safe damping 因此很可能没有有效触发。M12 改为从相邻 hetero subnet node 的 mission priority 推导关键性，例如 `restricted_zone_a_subnet` 的 mission priority 约为 0.65，并用该信号定位高风险 traffic action。

## 实现与产物

主要代码入口：

- `src/cage4_eahmarl/envs/preferences.py`
- `scripts/train.py`
- `scripts/evaluate.py`
- `scripts/run_m7_batch.py`
- `src/cage4_eahmarl/experiments/m7_spec.py`
- `src/cage4_eahmarl/experiments/aggregation.py`
- `src/cage4_eahmarl/training/logger.py`

实验配置与结果：

- 配置：`configs/m12_relation_action_credit_pilot.json`
- 聚合：`runs/m12_relation_action_credit_pilot_aggregate/`
- 诊断：`runs/m12_relation_action_credit_pilot_diagnostics/`

测试与运行：

- targeted tests：`74 passed`
- dry-run：24 条命令
- formal pilot：24 runs completed
- 聚合：`rows=24`、`train_rows=6`、`eval_rows=18`、`statistics_rows=9`、`failure_rows=12`
- 全量测试：`131 passed, 13 warnings`

## 关键结果

| 组别 | Default | Mission shift | True unseen | Critical / mediator | Tiebreak | Failure rows | 判定 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| dynamic control | -178.125 | -184.375 | -265.000 | 0 / 0 | 约 0.155 | 0 | fallback |
| relation | -235.625 | -238.750 | -116.875 | 约 0.0017 / 0.0017 | 约 0.389 | 6 | No-Go |
| relation-action credit | -235.625 | -261.875 | -136.875 | 约 0.0045 / 0.0045 | 约 0.505 | 6 | No-Go |

更细的 seed-level failure：

- `relation-action credit` 在 seed 702 的 default、mission shift、true unseen 三个场景均出现 `mission_critical_block;mediator_intervention;tiebreak_overuse`。
- seed 703 三个场景虽没有 mission-critical block / mediator intervention，但仍出现 `tiebreak_overuse`。
- failure rows 总数仍为 12，全部来自 relation 与 relation-action credit；dynamic control 为 0。

训练信号方面，M12 不是“没有生效”：

| 组别 | Seed | Train pref loss | Preference penalty mean |
| --- | ---: | ---: | ---: |
| relation | 702 | 0.2545 | 0.0206 |
| relation-action credit | 702 | 0.3881 | 0.0307 |
| relation | 703 | 0.2642 | 0.0231 |
| relation-action credit | 703 | 0.4076 | 0.0332 |

这说明 action credit 确实增强了训练期 penalty 信号，但没有转化为更好的 evaluation 行为。

## 解释

M12 的失败比 M11 更有诊断价值：M11 可能因为 edge critical feature 为 0 导致 damping 几乎没有触发，而 M12 已经证明 relation-derived action penalty 能触发、能改变训练损失、能改变 action distribution，但仍然没有修复 evaluation 层面的行为。

主要原因有三点：

1. 约束位置仍然偏后。relation-aware hetero 的主要问题不是单个 `BlockTrafficZone` 动作是否应被惩罚，而是 representation 改变了 intent/action logits 的整体排序，随后 deterministic tie-break 被频繁触发。
2. action penalty 容易造成替代偏置。它会降低部分高风险 block action 的概率，但不保证替代动作就是更合理的 cyber defense action；结果是 tiebreak rate 从 relation 的约 0.389 进一步升到约 0.505。
3. true unseen 收益与 default/mission 稳定性仍冲突。relation 方向在 unseen 上一直有信号，但 M12 证明简单 action-layer credit 不能同时保留泛化收益和消除安全失败。

## 判定

M12 判定为 No-Go。当前不应继续扫 `relation_action_penalty_coef`，也不应把 relation-action credit 写入论文主贡献。

更稳妥的结论是：

- M8 dynamic personalized 继续作为论文主线 fallback。
- M9-M12 的 LRR、hetero graph、relation-aware encoder、relation-safe damping 和 relation-action credit 都保留为透明探索边界。
- 如果后续仍要把 hetero graph 变成主线，下一轮必须重设为 intent-level 或 counterfactual relation mechanism，而不是继续堆 action penalty。

## 后续建议

若继续追求 hetero graph 主线化，建议开新阶段而不是延续 M12：

1. Counterfactual relation ablation：逐类关闭 host-subnet、subnet-traffic、agent-subnet、mission-subnet relation，测量每类 relation 对 return、traffic-control rate、tiebreak rate 和 safety failure 的边际影响。
2. Relation-gated intent selection：让 relation signal 先约束 candidate intent，而不是直接影响所有 action logits 后再由 tie-break 收拾。
3. Typed-relation auxiliary objective：用可解释的 relation-action compatibility label 训练 representation，而不是只给危险动作加 soft penalty。
4. 完整 HGT/R-GCN 只有在 relation 语义和 credit label 明确后再尝试，否则会放大当前不稳定性。
