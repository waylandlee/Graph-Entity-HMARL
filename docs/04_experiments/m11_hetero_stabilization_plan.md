# M11 Hetero Graph 稳定化重设

本文件记录 M10 Router v2 No-Go 之后的 hetero graph 稳定化阶段。M11 不再叠加 Router v2，而是独立验证 typed relation 是否能在不引入 traffic-control 偏置和 safety failure 的前提下保留 true unseen 收益。

## 阶段目标

M11 的目标不是扩大 M9 relation-aware hetero，而是定位可修复点：

1. 保留 heterogeneous cyber entity graph 的结构解释性。
2. 抑制 M9 relation-aware encoder 的 tiebreak overuse、mission-critical block 和 mediator intervention。
3. 判断轻量 encoder-side safety damping 是否足以修复 relation-aware hetero。
4. 若仍失败，转向训练级或动作级 typed-relation credit assignment，而不是继续调 encoder 消息权重。

## 阶段 1：Safety-aware Relation Encoder

状态：已完成实现、测试、dry-run、正式 pilot 与聚合。

实现要点：

- 新增 `SafetyAwareRelationGraphEncoder`。
- 新增 `graph_encoder=relation_safe` / `safety_relation`。
- 该 encoder 继承 relation-aware typed-edge message passing，但对 mission-critical subnet traffic relation 施加保守 gate，降低这类 edge message 的强度。
- 保持 `EntityGraph` 张量接口不变，不改变 action mask、preference loss、deterministic tie-break 或 mediator。

当前产物：

- `src/cage4_eahmarl/models/graph_encoders.py`
- `src/cage4_eahmarl/models/hierarchical_policy.py`
- `scripts/train.py`
- `configs/m11_hetero_relation_safe_pilot.json`
- `tests/test_models.py`
- `tests/test_m7_experiments.py`

验证：

- targeted tests：`73 passed`
- dry-run：`configs/m11_hetero_relation_safe_pilot.json` 展开 24 条命令
- full tests：`128 passed, 13 warnings`

## 阶段 2：M11 relation-safe pilot

状态：已完成，结论为 No-Go。

配置：`configs/m11_hetero_relation_safe_pilot.json`

对照组：

| 组别 | 目的 |
| --- | --- |
| `graph_hmarl_dynamic_m8_frozen_control` | M8 dynamic fallback |
| `graph_hmarl_hetero_entity_relation` | M9 relation-aware typed-edge 对照 |
| `graph_hmarl_hetero_entity_relation_safe` | M11 safety-aware relation encoder |

运行规模：

- `rows=24`
- `train_rows=6`
- `eval_rows=18`
- `statistics_rows=9`
- `failure_rows=12`

关键结果：

| 组别 | Default | Mission shift | True unseen | Critical / mediator | Tiebreak | 结论 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| dynamic control | -178.125 | -184.375 | -265.000 | 0 / 0 | 约 0.155 | fallback 安全，但 true unseen 弱 |
| relation | -235.625 | -238.750 | -116.875 | 约 0.0017 / 0.0017 | 约 0.389 | unseen 强，但 safety/tiebreak 失败 |
| relation_safe | -235.625 | -238.750 | -116.875 | 约 0.0017 / 0.0017 | 约 0.389 | 与 relation 等价，未修复 |

解释：

- `relation_safe` 没有把原 relation 的行为拉开：return、intent entropy、tiebreak、critical/mediator 和 action-selection 统计均与 relation 基本等价。
- 这说明问题不是单条 mission-critical traffic edge message 过强这么简单；更可能是 relation-aware representation 改变了上游 intent/action logits 的整体排序，使 deterministic tie-break 与 traffic/control action preference 共同产生偏置。
- M11 不能进入 confirm，也不能写成论文主贡献。

## 阶段 3：下一步方向

状态：M12 已执行 action-layer relation credit，结论仍为 No-Go。

M11 之后不应继续在 encoder 内部做轻量 damping。M12 进一步发现，实际 CAGE4 hetero traffic edge 的 `mission_critical` feature 为 0，因此 M11 的 edge-side damping 很可能没有在真实关键 relation 上形成有效信号。M12 改为从相邻 subnet node mission priority 推导关键性，并将 relation signal 约束到高风险 `BlockTrafficZone` action 上，但 evaluation 仍未改善。

M12 之后，仍可考虑的方向需要比“encoder damping”或“action penalty”更靠前地影响 intent/relation credit：

1. Relation-aware action credit：把 typed relation signal 与 action type/target zone 对齐，在训练损失中惩罚高风险 relation-action coupling。
2. Safety-aware intent selection：让 relation-aware 图只影响 candidate intent score，而不是直接改变所有 intent logits 后再依赖 tie-break。
3. Counterfactual relation ablation：评估每类 relation 关闭后对 traffic-control、restore、remove/analyse 的边际影响，用于解释和删减。
4. Hetero graph 写作边界：当前 hetero/relation 仍是候选和诊断，不进主表；M8 dynamic personalized 继续是论文 fallback。

## M12 follow-up 判定

M12 `relation_action_credit` 的正式 pilot 结果为 No-Go：

| 组别 | Default | Mission shift | True unseen | Critical / mediator | Tiebreak | 判定 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| dynamic control | -178.125 | -184.375 | -265.000 | 0 / 0 | 约 0.155 | fallback |
| relation | -235.625 | -238.750 | -116.875 | 约 0.0017 / 0.0017 | 约 0.389 | No-Go |
| relation-action credit | -235.625 | -261.875 | -136.875 | 约 0.0045 / 0.0045 | 约 0.505 | No-Go |

训练期 `mean_pref_loss_value` 和 `mean_preference_penalty_mean` 均被 relation-action credit 提高，说明 M12 不是 no-op；但它没有修复 evaluation 行为，反而加重 tiebreak 依赖。因此当前不继续扫 action penalty 系数。

## 当前判定

M11 已证明 encoder-side safety damping 不足以成熟化 hetero relation，M12 又证明当前 action-layer relation credit 也不足以成熟化 hetero relation。下一步如果继续追求真正创新性，必须开新阶段做 counterfactual relation ablation、relation-gated intent selection 或 typed-relation auxiliary objective，而不是继续微调 GNN 聚合或动作 penalty。
