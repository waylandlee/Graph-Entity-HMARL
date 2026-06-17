# 创新点表述

## 初步贡献

1. 面向动态 CAGE4 自主网络防御的图实体化接口。
2. 将动作 ID 映射为 `(action_type, target_entity)` 决策的结构化动作表示。
3. 具有共享图/实体编码器和个性化 agent head 的分层 MARL 策略。
4. 面向多蓝方 agent 联合动作协同的图约束 conflict mediator。
5. 表示任务阶段安全-业务权衡的 mission-aware preference 机制。
6. 覆盖拓扑变化、任务阶段变化和红方策略变化的泛化实验协议。

## 当前 M8 写作边界

- 主线算法候选：Graph-HMARL personalized dynamic graph + `history_soft` preference loss + deterministic `responsibility` tie-break (`margin=0.07`)。
- 强消融：Graph-HMARL personalized entity-lite。它在部分场景 return 接近或超过 dynamic，但 true unseen/failure 边界更窄。
- 强基线：sleep/rule。短预算下 sleep 很强，论文中不能只和 random 比较。
- 不进入主表的模块：GAT、top-k mediator、entropy/balance/margin 正则、hard guard、过重 shared dynamic 图对照。它们可作为附录、失败案例或负面对照解释。

## M8 表格冻结后的贡献边界

- 最终贡献应围绕“图实体化 + 个性化分层策略 + 任务偏好约束 + 可解释的 responsibility tie-break”组织，而不是围绕所有曾尝试模块组织。
- 实验证据采用 `docs/04_experiments/m8_paper_tables.md` 冻结的少轮证据链：`m8_main_v2_compact_core` 做交叉确认，`m8_paper_table_confirm` 做主表候选。
- 可宣称的是 dynamic personalized 在少轮 M8 证据链中表现为稳健主线；不可宣称的是 full final 855 已完成或 dynamic 对 entity-lite 全面胜出。

## M9 创新升级候选

- Learnable Responsibility Router 已完成最小实现、正式 pilot 和 weak prior 诊断，但当前判定为 No-Go。它没有稳定优于 deterministic responsibility tie-break：LRR alpha0.5 overall return -157.5，弱于 argmax -151.0 和 fixed -154.25，entropy 也略低。因此论文主贡献暂不写 LRR，只可作为附录/未来工作说明“我们尝试将 tie-break 学习化，但当前训练信号不足”。
- Heterogeneous Cyber Entity Graph 已实现 `graph_mode=hetero_entity`，把 host/subnet/agent/mission phase 显式建成异构节点。prototype 在 seed703 上有正向信号，但 confirm 后 overall return -191.500，略差于 dynamic control -188.375，intent entropy 也更低。后续 node/edge 消融显示 host-subnet only 明显有害，agent/mission edge 没有单独解释收益；relation-aware typed-edge encoder 能改善 seed702 collapse 和 true unseen，但带来 default/mission 退化、tiebreak overuse 和少量 safety failure。因此 hetero/relation 是有创新潜力的结构候选，不应直接覆盖 M8 主线。
- 当前最稳妥论文路线仍是 M8 frozen dynamic personalized 主线；M9 可以帮助写出更诚实的“创新提升探索与边界”：LRR 不进主贡献，hetero graph 和 relation-aware encoder 作为候选机制、未来工作或附录诊断。若论文篇幅有限，M9 内容应放在 appendix/future work，而不是混入主算法定义。

## M10-M12 后的写作边界

- Topology-aware Responsibility Router v2、`relation_safe` encoder-side damping 和 `relation_action_credit` action-layer penalty 均已完成正式 pilot，结论均为 No-Go。它们不能写成主贡献，也不能与 M8 dynamic 主线混合定义。
- M12 的价值在于进一步排除“给 relation-aware hetero 加动作惩罚即可成熟化”的路线：该机制确实提高训练期 preference penalty 信号，但 evaluation 的 tiebreak overuse、mission-critical block 和 mediator intervention 没有改善。
- 如果论文需要提到 M9-M12，建议放在附录或讨论部分，作为负结果和设计边界：更强异构实体图方向有潜力，但当前版本缺少可靠的 relation-to-intent/action credit 机制。主文贡献仍应保持清爽，围绕 M8 dynamic personalized 的稳定证据展开。


## CCF-B+ 投稿定位后的贡献边界

- 当前 M8 可作为可运行、可诊断、可解释的 Graph-HMARL 框架证据，但不宜作为 CCF-B+ 性能型论文的最终主线。
- KEEP 复现结果显示 leaderboard-level graph PPO 路线显著强于当前 M8；论文中必须把 KEEP 作为 reproduced external baseline，并显式说明 reward aggregation 口径。
- M14 的贡献是离线 evidence gate 与 safety audit：它证明 complex hetero/entity/context evidence 目前只有 C 级 source-local clue，没有 A/B gate，因此不能放权到 runtime、closed-loop、训练或 Stage 6 actor/action-head integration。
- 若目标是 CCF-B+，建议将 M8/M14 冻结为诊断资产，并启动 M15 structured graph-action PPO 新主线；若 M15 小门失败，则转为机制分析型论文。
- 详细路线见 `docs/06_writing/ccf_b_plus_submission_assessment.md`。

## M16 Stage 32 后的贡献边界

- M16 MPBO residual label 分支目前形成的是离线解释性证据，而不是性能型主贡献。`reward_neutral_future5_safe_residual` 在 Stage 28-30 中具备可审计定义、覆盖和局部 counterfactual consistency，但 Stage 31 calibration preflight 为 `hold_calibration_not_reliable`。
- Stage 32 将该分支正式收敛为 manuscript evidence table：可写成 mission-aware objective 设计中的 residual-label boundary evidence、negative calibration result 和谨慎的 future-work basis。
- 不能把 M16 residual label 写成 runtime auxiliary head、closed-loop policy improvement、KEEP 对比结果或 official-style evaluation 结果。若论文仍以 CCF-B+ 为目标，M16 当前更适合作为“为什么没有贸然训练/为什么需要更强 objective evidence”的严谨性支撑，而不是替代主线性能表。
- 详细边界见 `docs/04_experiments/m16_residual_label_report_spec.md`。

## M16 Stage 33 后的 claim-evidence 边界

- Stage 33 已把 M16 residual-label 分支进一步固化为论文 claim-evidence pack：5 条 supported claims 和 5 条 prohibited claims。该文档是后续写作时的直接边界入口。
- 可以写的内容限于：offline residual-label definition、reward-neutral residual signal、source-local counterfactual consistency、negative calibration boundary 和 method/future-work boundary。
- 禁止写的内容包括：closed-loop reward improvement、calibrated predictor、official-style `100 x 500` 替代证据、KEEP/leaderboard baseline 优越性，以及 counterfactual consistency 跨所有 source 泛化。
- 详细入口见 `docs/06_writing/m16_claim_evidence_pack.md`。该分支仍不进入主性能表，也不放行 runtime integration、trigger-head training、PPO/MAPPO 或 official-style evaluation。

## M16 Stage 34 后的章节放置边界

- Stage 34 已把 M16 residual-label 分支的写作位置固定为 Discussion、Limitations 或 Appendix。它不进入 Main Results、KEEP comparison 或 official-style evaluation protocol。
- 推荐写法是：Discussion 中作为 mission-aware objective redesign 的 method-boundary/future-work；Limitations 中说明 Stage 31 calibration hold；Appendix 中放 Stage 28-31 residual-label diagnostics 表。
- 详细入口见 `docs/06_writing/m16_manuscript_section_pack.md`。后续写论文时，若要引用 M16 residual-label 分支，应优先使用该文档中的 safe sentences 和 guardrails。

## M16 Stage 35 后的段落/表格写作包边界

- Stage 35 已把 M16 residual-label 分支转换成论文可用的写作包：5 段 draft-safe paragraphs、2 个 appendix/limitation table specs、1 个 evidence-gate figure spec 和 5 条 claim checklist。
- 可以直接使用的写法包括：Discussion 的 offline objective-design probe，Limitations 的 negative calibration boundary，Appendix 的 residual-label diagnostics 与 source-local counterfactual boundary。
- 仍然禁止把该分支写成 closed-loop reward improvement、calibrated runtime predictor、official-style `100 x 500` 替代证据、KEEP/leaderboard baseline 优越性或跨所有 source 泛化证据。
- 详细入口见 `docs/06_writing/m16_paragraph_table_pack.md`。该分支仍不进入主性能表，也不放行 runtime integration、trigger-head training、PPO/MAPPO 或 official-style evaluation。

## M16 Stage 36 后的 claim consistency 边界

- Stage 36 已扫描 6 个写作文档，未发现 M16 residual-label 分支的未限定 blocker/major 越界 claim；12 个风险短语命中均位于 Prohibited/Guardrail/Checklist 等受控上下文。
- 这意味着 Stage 35 的段落/表格包可以进入论文草稿整合和附录表格准备，但只限 Discussion、Limitations 和 Appendix。
- Stage 36 不改变算法主线，不新增性能证据，也不放行 runtime integration、trigger-head training、PPO/MAPPO、KEEP comparison 或 official-style evaluation。
- 详细入口见 `docs/06_writing/m16_claim_consistency_scan.md`。

## M16 Stage 37 后的附录材料边界

- Stage 37 已生成两个附录/限制表格草稿、一个 evidence-gate flow figure checklist 和 8 条 manuscript insertion plan。
- 这些材料只能用于 Discussion、Limitations 和 Appendix：`T-APP-M16-01` 报告 Stage 28-36 residual-label diagnostics，`T-LIM-M16-02` 报告 writing guardrails，`F-DISC-M16-01` 只能画成 audit/gate flow。
- Stage 37 不改变算法主线，不新增性能证据，也不放行 runtime integration、trigger-head training、PPO/MAPPO、KEEP comparison 或 official-style evaluation。
- 详细入口见 `docs/06_writing/m16_appendix_material_pack.md`。

## M16 Stage 38 后的 manuscript insertion 边界

- Stage 38 已把 M16 residual-label 材料整理成 Discussion、Limitations 和 Appendix 三个 insertion bundle，并完成 8 条 placement audit，违规数为 `0`。
- Discussion bundle 只能用于 offline method-boundary/future-work；Limitations bundle 只能用于 negative calibration boundary；Appendix bundle 只能用于 residual-label diagnostics、guardrail table 和 evidence-gate flow。
- Stage 38 不改变算法主线，不新增性能证据，也不放行 runtime integration、trigger-head training、PPO/MAPPO、KEEP comparison 或 official-style evaluation。
- 详细入口见 `docs/06_writing/m16_manuscript_insertion_bundle.md`。

## M16 Stage 39 后的全文 claim audit 边界

- Stage 39 已扫描 11 个 `docs/06_writing/*.md` 写作文档，51 个 M16 residual-label 风险命中全部是受控引用，未发现 blocker/major 未限定越界 claim。
- 该结果只说明当前写作材料没有把 M16 residual-label 分支误放进 Main Results、KEEP comparison、official-style evaluation、runtime/training 或 closed-loop improvement 叙事。
- Stage 39 只放行 section-level draft integration consistency check 和附录/图表排版核查；不改变算法主线，不新增性能证据，也不放行 runtime integration、trigger-head training、PPO/MAPPO、KEEP comparison 或 official-style evaluation。
- 详细入口见 `docs/06_writing/m16_full_manuscript_claim_audit.md`。

