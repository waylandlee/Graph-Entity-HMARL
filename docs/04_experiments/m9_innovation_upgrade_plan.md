# M9 创新性提升阶段计划

本文件记录 M8 结果封存之后的创新提升计划。M8 的论文主线仍以 Graph-HMARL dynamic personalized + `history_soft` preference loss + deterministic responsibility tie-break 为冻结基线；M9 只在该基线上探索更强创新点，不能回头改写 M8 已完成实验。

## 总体目标

M9 的目标是把当前框架从“可写论文的稳健工程方案”推进到“贡献更强、审稿风险更低的算法方案”：

1. 将 deterministic evaluation-time responsibility tie-break 升级为 Learnable Responsibility Router，减少 heuristic 色彩。
2. 将当前 entity-derived subnet-level graph 升级为 Heterogeneous Cyber Entity Graph，使 host、subnet、service/mission 等 cyber entity 以异构节点/边进入图模型。
3. 在每一步都保留 Go/No-Go gate；如果模块没有带来稳定收益或解释价值，应降级为附录/失败案例，而不是强行加入主线。

## 阶段 0：M8 封存与边界冻结

状态：已完成。

- 冻结 M8 主表候选：Graph-HMARL dynamic personalized 为当前稳健主线，Graph-HMARL entity-lite 为强消融，sleep/rule 为强基线。
- 冻结禁止宣称：不能说 full final 855 已完成；不能说当前图是完整 host-level heterogeneous GNN；不能说 dynamic 全面优于 entity-lite。
- 产物：`docs/04_experiments/m8_paper_tables.md`、`docs/00_project_management/phase_0_6_completion_audit.md`、`docs/06_writing/contribution_statement.md`。

## 阶段 1：Learnable Responsibility Router 最小实现

状态：已完成最小闭环。

已完成内容：

- `ResponsibilityRouter` 接入 H-MARL / Graph-HMARL policy。
- 新增 `responsibility_router_mode`、`responsibility_router_alpha`、`responsibility_router_hidden_dim`。
- 默认 `none/0.0` 保持 M8 frozen baseline 不变。
- 训练 checkpoint 保存 router 配置；评估默认从 checkpoint 恢复。
- 批量配置、dry-run、聚合器和测试均已接通。
- quick smoke 已完成，验证无崩溃和无聚合缺口。

当前边界：

- LRR 还没有正式证明优于 fixed tie-break。
- quick run 的 return 全为 0.0，只能解释为接口检查。
- router prior 还需要可解释诊断输出，例如 per-agent router logits、intent prior heatmap 和场景变化下的 responsibility shift。

## 阶段 2：LRR seed703 pilot

状态：已完成；No-Go。

配置：`configs/m9_lrr_seed703_pilot.json`

对照组：

| 组别 | 目的 |
| --- | --- |
| `graph_hmarl_dynamic_argmax` | 复现 seed703 argmax selected-intent 稳定性问题 |
| `graph_hmarl_dynamic_fixed_tiebreak007` | M8 当前 deterministic 修复上界/强对照 |
| `graph_hmarl_dynamic_lrr_alpha05` | 判断可学习 router 是否能替代 fixed tie-break |
| `sleep/rule` | 保留强基线解释边界 |

评估场景：

- `default_eval`
- `host_alert_order_perturb`
- `mission_preference_shift`
- true `unseen_seed_eval`

实际结果：

- `m9_lrr_seed703_pilot` 完成 17 runs，聚合 `rows=17`、`eval_rows=12`、`baseline_rows=2`、`failure_rows=0`。
- overall return：argmax -151.0，fixed tie-break -154.25，LRR alpha0.5 -157.5。
- mean intent entropy：argmax 1.3121，fixed 1.3122，LRR alpha0.5 1.3022。
- mission shift return：argmax -182，fixed -195，LRR alpha0.5 -218。
- safety 全为 0，但 LRR 没有超过 fixed tie-break，也没有稳定改善 entropy/collapse。

原 Go 条件：

- LRR 在 seed703 四场景下 intent entropy 达到或接近 fixed tie-break，且明显优于 argmax。
- `mission_critical_block_rate`、`mediator_intervention_rate` 维持 0.0。
- return 不比 fixed tie-break 明显劣化。
- `agent_intent_collapse_count` 降低，或 per-agent router prior 呈现合理责任分工。

No-Go 处理：

- 若 LRR 稳定性不足但 safety/return 未坏，先做小范围 `alpha=0.25/0.5/1.0`。
- 若 LRR 只提升 entropy 但 return 明显劣化，诊断 router prior 是否过度覆盖 policy logits。
- 若 LRR 没有可解释变化，降级为附录尝试，直接进入 Heterogeneous Cyber Entity Graph。

## 阶段 3：LRR confirm 与机制解释

状态：已完成 No-Go 判定；不进入 confirm。

若阶段 2 Go：

- 扩展 train seeds 至 702/703 或 701/702/703。
- 扩展 eval groups 至 1701/1702/1703。
- 增加 router 可解释输出：agent x intent prior 表、场景间 prior shift、router entropy、base logits 与 router logits 的贡献比例。
- 做消融：`alpha=0`、learned router、fixed tie-break、fixed+router 是否叠加。

已执行的诊断：

- 不继续扩大 LRR。
- 保留代码入口和 quick/pilot 结果作为“为什么没有把 heuristic 升级为主线”的透明证据。
- 下一阶段直接从 M8 dynamic 主线实现 hetero graph。
- 已额外运行 `m9_lrr_prior_diagnostic`：alpha0.25+prior0.02 的 entropy 约 1.322，但 overall return 下降到 -187.5；alpha0.5+prior0.02 与原 LRR 基本一致。该诊断确认问题不是接口缺失，而是当前 router 学习信号不足以稳定替代 deterministic tie-break。

## 阶段 4：Heterogeneous Cyber Entity Graph 原型

状态：已完成。

当前 M8 图结构是 entity-derived subnet-level graph：HostEntity 没有作为独立 GNN 节点进入图，而是被汇总为 subnet 的告警特征，例如 `alert_feature`。M9 目标是把它升级为真正的异构 cyber entity graph。

建议节点类型：

| 节点类型 | 信息来源 | 作用 |
| --- | --- | --- |
| host | host alert、compromise/scan 观测、recent action history | 细粒度安全态势与攻击传播信号 |
| subnet | CAGE4 子网、zone、mission priority | 拓扑聚合和业务区域语义 |
| service/mission | mission phase、critical service、allowed/blocked flow | 业务安全约束与任务偏好 |
| blue agent | agent responsibility、可执行动作范围 | 连接策略分工与拓扑/实体 |

建议边类型：

| 边类型 | 语义 |
| --- | --- |
| host-in-subnet | host 与 subnet 归属 |
| subnet-adjacent | 子网拓扑连接 |
| service-on-host / mission-depends-on | 业务依赖 |
| agent-observes / agent-controls | 蓝方 agent 的责任边界 |
| alert-related / temporal-risk | 告警和近期风险传播 |

最低可行实现：

- 已实现 `graph_mode=hetero_entity`：包含 subnet、host、agent、mission phase 节点，并通过 edge feature 编码 self、host-subnet、subnet traffic、agent-subnet、mission-subnet 等关系。
- 第一版保持 `EntityGraph` 张量形状兼容，继续使用现有 `SimpleGraphEncoder`，避免一次性引入 HGT/R-GCN 造成 attribution 不清。
- 已增加 unit tests 验证 hetero graph 包含 host/subnet/agent/mission 节点和图模式上下文。

## 阶段 5：Hetero graph pilot

状态：prototype 已完成，confirm 已完成；暂不进入主线 Go。

对照组：

- M8 dynamic simple graph
- entity-lite graph
- hetero cyber entity graph
- 若 LRR 已 Go，则加入 LRR+hetero；否则不叠加 LRR

Go 条件：

- true unseen 与 mission shift 下 return/gap 优于或不劣于 M8 dynamic。
- safety 仍保持 0.0。
- failure cases 不增加。
- 能提供更强解释：host/subnet/service/agent 层面的风险传播或 responsibility attention/aggregation 证据。

No-Go 条件：

- 性能和 safety 均无改善，且解释输出不可读。
- 训练/评估成本明显超过当前少轮协议可承受范围。
- 只有在单一场景偶然改善，不能跨 seed 或场景复现。

实际结果：

- `m9_hetero_graph_prototype`：seed703 下 hetero default -110 vs dynamic -165，mission -193 vs -195，unseen -94 vs -92；安全全 0，判定为 Go-to-confirm。
- `m9_hetero_graph_confirm`：train seeds 702/703、eval groups 1701/1702、四场景，36 runs 全部 completed，`failure_rows=0`。
- confirm overall return：hetero -191.500，dynamic control -188.375。
- hetero default/host 略好，但 mission/unseen 略差；hetero mean intent entropy 约 1.323，低于 dynamic 约 1.523。
- 判定：hetero graph 是保留的结构创新候选，但不能直接替代 M8 dynamic 主线。

后续诊断：

- `m9_hetero_graph_confirm` 的 action-selection 诊断显示，hetero 的主要失败来自 seed702：traffic-control action rate 约 0.4，agent intent collapse count 达到 5.0，说明它把某些责任模式固定化，而不是稳定提升图推理。
- `m9_hetero_graph_ablation` 进一步拆分 host/subnet/agent/mission 节点边：host-subnet only overall -245.156，明显有害；加入 agent 或 mission 节点边后与 full hetero 接近，但均没有超过 dynamic control，也没有修复 seed702。
- `m9_hetero_relation_pilot` 加入 relation-aware typed-edge encoder 后，seed702 的 traffic-control 固定被缓解，true unseen return 明显改善；但 default/mission return 退化，并出现 tiebreak overuse 与少量 mission-critical block / mediator intervention。
- `m9_hetero_final_gate` 使用新的 eval group 1702 复核：relation overall -192.500，略好于 dynamic -196.250 和 hetero simple -197.708，但 default/mission 明显差，6 行 failure cases 全部来自 relation。
- 最终判定：typed relation 有诊断价值，但当前不够安全稳健；hetero/relation 不进入论文主表。

## 阶段 6：LRR 与 Hetero Graph 组合判定

状态：已完成最终组合判定；不做 LRR+hetero 组合扩大。

组合策略：

- LRR Go + hetero Go：做组合小矩阵，检查二者是否互补。
- LRR Go + hetero No-Go：论文主线优先写 LRR，hetero graph 做未来工作或附录失败。
- LRR No-Go + hetero Go：论文主线优先写 Heterogeneous Cyber Entity Graph。
- 二者均 No-Go：回到 M8 冻结方案写论文，M9 作为透明探索记录，不强行加入。

组合实验必须包含拆分消融，避免“两个大模块同时加上，无法判断贡献来源”。

当前判定：LRR No-Go；hetero graph 与 relation-aware typed-edge 均不进入主线 Go。因此不做 LRR+hetero 组合矩阵。后续若继续投入创新提升，应开新阶段重设 hetero typed-relation credit assignment 与安全约束，而不是叠加 LRR 或扩大当前 relation 版本。

## 阶段 7：最终消融与表格重构

状态：已完成；M9 不覆盖 M8 主表。

保留表格：

- Main table：保持 M8 frozen dynamic、entity-lite、sleep/rule，不加入 LRR 或 hetero graph 作为最终算法行。
- Ablation table：LRR 作为 No-Go 附录；hetero graph 作为结构候选/诊断消融；personalized heads、preference loss 和 entity-lite/dynamic 仍沿用 M8 evidence。
- Generalization table：default、mission shift、true unseen、host alert order perturb。
- Failure-case table：继续报告 intent collapse、critical block、mediator intervention、tiebreak/router overuse；M9 hetero confirm `failure_rows=0`，但要额外解释 seed702 traffic-control 固定行为。

删减规则：

- 没有稳定收益的模块不进主表。
- 工程成本高但收益弱的模块只进附录。
- 可解释性强但性能弱的模块必须明确写作边界，不能伪装成主算法。

最终表格判定：

| 模块 | 主表角色 | 理由 |
| --- | --- | --- |
| M8 dynamic personalized | 主线 fallback | compact/paper confirm 已冻结，safety 稳定，M9 未产生更强替代 |
| Graph-HMARL entity-lite | 强消融 | M8 中 return 接近但 unseen/failure 边界更窄 |
| LRR | 不进主表 | 正式 pilot/prior 诊断均未超过 fixed tie-break |
| `hetero_entity` | 候选/附录 | 安全干净且有结构解释性，但 confirm overall 和 entropy 未超过 dynamic |
| `hetero_host_subnet` | 删除主线 | node/edge 消融显示 host-subnet only 明显有害 |
| relation-aware hetero | 诊断/未来工作 | 能缓解 seed702 collapse 和提升 true unseen，但 default/mission 与 safety 失败不可接受 |
| sleep/rule | 强基线 | 继续作为短预算解释边界 |

## 阶段 8：论文叙事升级

状态：已完成；叙事采用“已验证主线 + 透明创新探索边界”。

若 LRR 成功，创新表述从“responsibility tie-break 修复 intent collapse”升级为：

> A learnable responsibility router that assigns agent-intent priors from cyber observations, mitigating intent collapse without relying on post-hoc deterministic tie-breaking.

若 hetero graph 成功，图结构表述从“entity-derived subnet graph”升级为：

> A heterogeneous cyber entity graph that jointly represents hosts, subnets, missions/services, and blue-agent responsibility relations for entity-level cyber defense reasoning.

若二者都成功，论文需要避免臃肿：主贡献写成“可解释责任分工 + 异构实体图表征”两条主线，preference loss 和 mediator 写成安全约束组件，不再展开成同等创新点。

最终实际写法：

- 不把 LRR 写成创新点，因为它未能替代 deterministic tie-break。
- 不把 `hetero_entity` 写成已成熟主算法，因为 confirm 没有稳定超过 dynamic。
- 不把 relation-aware typed-edge encoder 写成主贡献，因为 final gate 证明它的 unseen 收益伴随 default/mission 退化与 safety failure。
- 可以把 M9 写作价值放在“严谨的创新探索和边界”：我们识别了 deterministic tie-break 的 heuristic 风险，也实现了异构 cyber entity graph 原型；但基于 Go/No-Go 证据，最终主线仍选择 M8 dynamic personalized，避免模块堆叠。
- 若需要继续真的提升创新性，下一步不应继续扩大当前 relation 版本，而应重做 typed-relation credit assignment、安全约束和异构图解释输出。

## 当前执行状态

| 阶段 | 状态 | 产物 |
| --- | --- | --- |
| 0 M8 封存 | 已完成 | M8 paper table / phase audit |
| 1 LRR 最小实现 | 已完成 | policy/train/eval/spec/batch/aggregation/tests |
| 2 LRR seed703 pilot | 已完成；No-Go | `runs/m9_lrr_seed703_pilot_aggregate/` |
| 3 LRR confirm | 已完成 No-Go 判定，不进入 confirm | `runs/m9_lrr_prior_diagnostic_aggregate/` |
| 4 Hetero graph prototype | 已完成 | `graph_mode=hetero_entity`、`configs/m9_hetero_graph_prototype.json` |
| 5 Hetero graph pilot | 已完成 prototype + confirm；暂不主线 Go | `runs/m9_hetero_graph_prototype_aggregate/`、`runs/m9_hetero_graph_confirm_aggregate/` |
| 5.5 Hetero graph 诊断 | 已完成；relation 不进主表 | `runs/m9_hetero_graph_ablation_aggregate/`、`runs/m9_hetero_relation_pilot_aggregate/`、`runs/m9_hetero_final_gate_aggregate/` |
| 6 组合判定 | 已完成最终判定：不叠加 LRR | M8 dynamic 保持 fallback |
| 7 最终表格 | 已完成 | M8 主表不被 M9 覆盖；LRR 不进主表；hetero/relation 作候选/附录 |
| 8 论文叙事升级 | 已完成 | LRR 写附录尝试；hetero/relation 写候选、诊断消融或未来工作 |
