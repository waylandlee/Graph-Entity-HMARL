# M10 创新性再提升计划

本文件记录 M9 最终 gate 之后的新一轮创新增强。M9 的旧 LRR、hetero graph 和 relation-aware encoder 已经完成 Go/No-Go：均不进入论文主表。M10 不改写这些历史结论，而是在 M8 frozen dynamic 主线之上重新设计更有针对性的机制。

## 总体目标

M10 的目标是把“deterministic responsibility tie-break + subnet-level graph”的稳健工程方案，继续推进到更强的算法贡献：

1. 用 topology-/mission-conditioned router v2 替代旧 LRR 的弱学习信号。
2. 如果 router v2 达标，再考虑与更稳定的 hetero/relation 表示组合。
3. 所有新模块必须通过 return、intent、collapse、tiebreak dependency 和 safety failure 的联合门槛，不能只凭单一场景收益进入主线。

## 阶段 0：M8/M9 状态封存

状态：已完成审计。

- M8 dynamic personalized 仍是可写论文 fallback。
- M9 LRR No-Go：旧 router 没有超过 fixed tie-break。
- M9 hetero/relation No-Go：relation-aware 能改善 true unseen，但 default/mission 与 safety 不稳定。
- 后续创新不能回头改写 M8/M9 结论，只能作为新阶段候选。

## 阶段 1：Topology-aware Responsibility Router v2

状态：已完成最小实现、dry-run、正式 pilot 与聚合。

实现要点：

- 新增 `responsibility_router_mode=topology`。
- `topology` router 在旧 `learned` router 的 agent embedding + policy features 基础上，额外读取 10 维 mission/preference context。
- 在 Graph-HMARL 中，policy features 已包含 observation embedding 与 graph embedding，因此 router v2 是 graph/context-conditioned router。
- `none` 与旧 `learned` 入口保留，M8/M9 checkpoint 兼容路径不作为新结论改写。

当前产物：

- `src/cage4_eahmarl/models/hierarchical_policy.py`
- `scripts/train.py`
- `scripts/evaluate.py`
- `configs/m10_topology_router_v2_pilot.json`
- `tests/test_models.py`
- `tests/test_m7_experiments.py`

已验证：

- `PYTHONPATH=src python3 scripts/run_m7_batch.py --config configs/m10_topology_router_v2_pilot.json --dry-run` 展开 27 条命令。
- targeted tests 覆盖 topology router 使用 preference context、router prior loss 支持 `topology` 模式、M10 pilot 配置展开。
- 全量测试通过：`125 passed, 13 warnings`。警告来自 Matplotlib/PyParsing deprecation，不影响验收。

## 阶段 2：Router v2 seed703 pilot

状态：已完成，结论为 No-Go。

配置：`configs/m10_topology_router_v2_pilot.json`

对照组：

| 组别 | 目的 |
| --- | --- |
| `graph_hmarl_dynamic_argmax` | 复核无 tie-break 的 seed703 边界 |
| `graph_hmarl_dynamic_fixed_tiebreak007` | M8 当前 fixed tie-break 强对照 |
| `graph_hmarl_dynamic_lrr_alpha05` | M9 旧 LRR 对照 |
| `graph_hmarl_dynamic_topology_router_alpha025_prior002` | Router v2 保守 alpha |
| `graph_hmarl_dynamic_topology_router_alpha05_prior002` | Router v2 强一些的 alpha |
| `sleep/rule` | 强基线边界 |

聚合产物：

- `runs/m10_topology_router_v2_pilot_aggregate/`
- `runs/m10_topology_router_v2_pilot_diagnostics/`

运行规模：

- `rows=27`
- `train_rows=5`
- `eval_rows=20`
- `baseline_rows=2`
- `statistics_rows=22`
- `failure_rows=0`

关键结果：

| 组别 | Default | Host perturb | Mission shift | True unseen | Overall | Intent entropy | Collapse | Traffic rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| argmax | -165 | -165 | -182 | -92 | -151.00 | 约 1.312 | 4.00 | 0.000 |
| fixed tie-break 0.07 | -165 | -165 | -195 | -92 | -154.25 | 约 1.312 | 4.00 | 0.000 |
| old LRR alpha0.5 | -166 | -166 | -218 | -80 | -157.50 | 约 1.302 | 3.50 | 0.000 |
| topology router alpha0.25 + prior0.02 | -185 | -225 | -254 | -127 | -197.75 | 约 1.318 | 4.00 | 约 0.001 |
| topology router alpha0.5 + prior0.02 | -195 | -252 | -179 | -273 | -224.75 | 约 1.242 | 2.55 | 约 0.391 |

解释：

- `topology_router_alpha025_prior002` 让 intent entropy 略高，但 return 在 default、host perturb、mission shift 和 true unseen 全部退化，说明它没有形成有效分工，只是引入了无收益扰动。
- `topology_router_alpha05_prior002` 降低了 collapse count，并在 mission shift 上略优于 fixed tie-break，但代价是 default、host perturb 和 true unseen 大幅退化；action-selection diagnostics 显示它把约 39% 的选择推向 traffic-control 动作，属于新的动作偏置，不是稳定责任分配。
- 所有组的 invalid action、mission critical block 和 mediator intervention 均为 0，`failure_rows=0`。因此 M10 的失败不是安全或工程失败，而是算法收益不成立。

Go 条件：

- Router v2 overall return 不低于 fixed tie-break，mission shift 不明显退化。
- intent entropy 不低于 fixed tie-break，collapse count 不增加。
- tiebreak rate 在 argmax router 评估中不依赖 deterministic tie-break；若后续叠加 tie-break，必须证明依赖下降。
- `mission_critical_block_rate`、`mediator_intervention_rate` 和 failure rows 不增加。

No-Go 条件：

- 只提升 entropy 但 return/safety 退化。
- 只在 default 或 true unseen 单场景改善，mission shift 退化。
- router prior loss 有数值但 per-agent responsibility 没有可解释差异。

## 阶段 3：Router v2 诊断与解释输出

状态：已完成第一轮诊断；不进入 confirm。

若阶段 2 Go，应补充：

- per-agent router logits / prior heatmap。
- base intent logits 与 router logits 的贡献比例。
- default、mission shift、true unseen 下 responsibility shift。
- fixed tie-break vs router v2 的 tiebreak dependency 分析。

阶段 2 已触发 No-Go，因此停止 router v2 扩大。可写成透明负结果：topology-/mission-conditioned router v2 接口可运行，且能改变 collapse/traffic-control 分布，但在当前训练信号下不能稳定替代 deterministic tie-break。

## 阶段 4：Hetero/relation 稳定化重开条件

状态：应转入独立重设，不与 Router v2 叠加。

只有当 Router v2 至少不劣于 M8 fixed tie-break，才考虑与 hetero/relation 组合。若 router v2 失败，下一步应独立重设 hetero typed-relation credit assignment，而不是复用 M9 relation final gate 的不稳定版本。

## 当前判定

M10 Topology-aware Responsibility Router v2 完成 seed703 pilot，判定为 No-Go。它没有替代 fixed tie-break，也不应进入论文主表或 confirm 扩大。后续已进入 M11/M12 Hetero Graph 稳定化重设：`relation_safe` encoder-side damping 和 `relation_action_credit` action-layer penalty 均已判定 No-Go。因此下一步重点不再是简单增加节点/边、轻量调 GNN 消息权重或继续堆动作 penalty，而是重设 counterfactual relation ablation、relation-gated intent selection、typed-relation auxiliary objective 等更靠前的 relation credit 机制。
