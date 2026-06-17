# 任务看板

## 当前任务

- [x] 完成 M8-S4 fair KEEP-chasing Stage S4-E1：实现 Scenario4 public-topology hooks、compact mask audit、18-run evaluation matrix 与聚合诊断。
- [x] 完成 M8-S4 S4-D1 reward-driver diagnostics 第一版：18 个 S4-E1 run 全部 `Restore rate=0`，reward gap 指向主动修复/清除/服务保持节奏不足。
- [x] 完成 M8-S4 S4-R1 fair non-KEEP rule/rhythm baseline 与 conservative policy-rule hybrid：pure rule best `-3010.2`，hybrid `-4597.8`，均安全但仍远弱于 KEEP。
- [x] 完成 M8-S4 S4-T1 naive non-KEEP rule-guided warm-start first gate：teacher rollout 有 Restore rhythm，但 eval overall `-6576.0`、Restore/traffic-control `0.000/0.000`，判定 No-Go，不放大。
- [x] 完成 M8-S4 S4-T1b balanced class-weighted warm-start：intent collapse `5.0 -> 4.0`，但 reward 与 S4-T1 naive 相同、Restore/traffic-control 仍 `0.000/0.000`，判定纯 BC No-Go。
- [x] 完成 M8-S4 S4-R1b rollout-time fair proposal/hybrid sweep：best confirm `rule_always_rm` overall `-2430.2`，override rate `0.143`，invalid/critical `0.000/0.000`；定位为 fair hybrid/controller，不是纯 learned policy。
- [x] 完成 M8-S4 S4-C1 多 seed/严格口径确认：`rule_always_rm` 15-run mean `-2175.0`，95% CI `[-2621.3, -1728.7]`，override rate `0.155 ± 0.017`，invalid/critical `0.000/0.000`。
- [x] M8-S4 S4-C2 low-override selected-type sweep completed: best selected-type `-2929.3` with override `0.133`; lowest override `0.045` but reward `-4243.0`; keep as override-performance tradeoff evidence, not a new best.
- [x] M8-S4 S4-C3 official-style default 100x500 completed: `rule_always_rm` score `-2321.03`, override `0.152`, invalid/critical `0.000/0.000`; keep as default-only fair hybrid/controller confirmation, not pure-policy or KEEP-level evidence.
- [x] 完成 M8-S4 action factorization Stage 1-3：刷新 Stage 1 诊断，新增 default-off factorized selector，运行 12-run 小矩阵；结论为 naive candidate RR-first 不是主线 controller，但支持 action type + target entity 架构动机。
- [x] 完成 M8-S4 C4 low-intervention factorized selector/controller gate：12-run 小矩阵完成，rank-margin/hybrid-mimic 低介入但降分，restore-timing no-op；按 gate 判定 No-Go，不进入 5-seed confirm。
- [ ] M8-S4 next: move factorized-action work to train-time `action_type + target_entity` architecture or collect state-conditioned intervention labels; keep S4-C1/C3 fair hybrid/controller as paper mainline.

- [x] 补充 M8 与 KEEP 的严格评价口径对齐：生成 `m8_keep_strict_alignment_20260601`，确认 M8 严格 reward performance 不竞争 KEEP，但保留 safety/diagnostics 价值。
- [x] 启动 M16 `Mission-Aware Hierarchical Multi-Agent Option-Target PPO` 阶段 1。
- [x] 实现 M16 option catalog、option-target mapper 与 mission-aware shield 第一版。
- [x] 新增 M16 option-target 单元测试，并通过 `tests/test_m16_options.py tests/test_action_catalog.py`。
- [x] 完成 M16 stage 1 真实 CAGE4 smoke：heuristic-source `1 x 20` 与 ranked-entity `1 x 50`。
- [x] 进入 M16 stage 2：生成 heuristic option trace，统计 option/target label coverage 与 all-Analyse/heuristic-lock 诊断。
- [x] 实现 M16 BC warm-start 最小入口；已加入 option distribution/collapse diagnostics，并完成 `1 x 100` / `1 x 500` 小门控。
- [x] 修正 M16 rich trace 的 `candidate_targets.is_selected` 结构匹配，正样本命中从 `0/2495` 修复为 `2495/2495`。
- [x] 完成 M16 BC collapse diagnostics：unweighted/sqrt-inverse 仍 all-Analyse，full inverse 过补偿到 Remove/Restore。
- [x] 实现 balanced mini-batch + same-option candidate CE 小门；`1 x 500` 非塌缩但 performance Hold。
- [x] M16 evidence-gated option prior / trigger diagnostics 已完成到 Stage 8；全过程未进入 MAPPO、`5 x 500` 或 `100 x 500`。
- [x] 实现 M16 evidence-trigger option gate：`none/evidence/strict_evidence` 三种评估模式，默认关闭保持兼容。
- [x] 完成 M16 Stage 4 evidence gate 小门：`1 x 100` smoke、`1 x 500` gate、strict evidence `1 x 100` 负诊断。
- [x] 完成 M16 Stage 5 soft evidence bias / trigger prior 小门：target-only bias 暴露层级错误，option-level prior 修正诊断信号但性能 No-Go。
- [x] 完成 M16 Stage 6 trigger-memory state context preflight：离线 label 冲突显著下降，train option accuracy 提升到约 `0.88`，但闭环 `1 x 100` No-Go。
- [x] 修正 M16 Stage 5/6 Score 口径：主比较列统一使用 `mean_step_mean_reward_score`，不再混用 `mean_total_return`。
- [x] 补跑 Stage 5 best soft option prior `1 x 500` gate：`m16_stage5_bc_soft_evidence_optionprior_invpen05_gate_1x500_seed1652` score `-7598.0`，长回合 No-Go。
- [x] 完成 M16 Stage 7 no-alert Analyse budget 小门：budget=1/2 均弱于 Stage 4/5 smoke，per-step budget calibration No-Go。
- [x] 完成 M16 Stage 8 host-level no-alert Analyse repeat cap：cap=10 的 `1 x 100` score `-29.0`，`1 x 500` score `-3762.0`，invalid/critical `0.0/0.0`。
- [x] M16 Stage 8 判定为 Hold：停止 trigger-memory imitation、additive soft-prior、per-step budget 和简单 cap 放大。
- [x] 完成 M16 Stage 9 offline trigger-label diagnostic：`4990` rows、`46` groups、`21` suppressor candidate groups、`0` keep candidate groups；targeted tests `18 passed`。
- [x] 完成 M16 Stage 10 same-checkpoint paired counterfactual：新增 `--eval-checkpoint`，no-cap score `-68.0`，cap10 score `-58.0`，paired labels helpful/harmful/mixed/neutral 为 `40/35/115/305`。
- [x] 完成 M16 Stage 11 paired-row profile mining：profile count `26`，clean helpful `0`，clean harmful `0`，paired rows 不能直接训练 trigger head。
- [x] 完成 M16 Stage 12 sequence-evidence proxy diagnostic：新增 `scripts/analyze_m16_sequence_evidence.py`，读取既有 Stage 10/5/8 logs，得到 rows `5980`、groups `97`、suppressor candidates `22`、stable candidates `3`，但 stable source 仅限 traffic first-block，仍不解锁 trigger-head training。
- [x] 完成 M16 Stage 13 observation-state logging 与 label feasibility：`1 x 100` eval-only score `-74.0`，observation rows `495`、missing `0`、proxy consistent `1.0`，但 suppressor candidates `0`、stable candidates `2`，真实状态仍不能直接训练 trigger head。
- [x] 完成 M16 Stage 14 strict paired micro-counterfactual：no-alert Analyse->Monitor 改变 `357` rows，remediation cooldown 改变 `14` rows，但 score delta、mean reward delta、mean future5 delta 均为 `0.0`，label counts 全部 neutral，判定 No-Go。
- [x] 完成 M16 Stage 15 observation-delta auxiliary outcome diagnostic：`1 x 100` eval-only score `-86.0`，delta rows `495`，missing `0`，desired delta rate `0.1333`，discovery `0.0061`，neutral `0.8606`，targeted regression `28 passed`。
- [x] 完成 M16 Stage 16 delta label-quality gate：只读 Stage 15 delta rows，得到 local candidate groups `10`、promotable candidate groups `0`、label training gate `hold`，targeted regression `30 passed`。
- [x] 完成 M16 Stage 17 multi-seed observation-delta promotion gate：补 seed1666/1667 两个 `1 x 100` eval-only，合并 seed1665-1667 后 rows `1485`、promotable candidate groups `10`、label training gate `go_to_tiny_auxiliary_head`。
- [x] 完成 M16 Stage 18 offline delta auxiliary-head preflight：dataset rows `1463`，positive/negative `243/1220`，leave-one-run-out logistic head accuracy/F1+/balanced accuracy/AUROC 均为 `1.0`，但 `option+reason` rule baseline 同样为 `1.0`，判定 offline pass / no added value vs rule / runtime hold。
- [x] 完成 M16 Stage 19 delta auxiliary-head feature ablation：reason-only 仍 `1.0/1.0/1.0/1.0`，no-evidence 为 accuracy/F1+/balanced accuracy/AUROC `0.9938/0.9807/0.9811/0.9977`，option-only F1+ 降到 `0.7216`；判定 Stage 18 满分主要来自 evidence/reason 规则可分性。
- [x] 完成 M16 Stage 20 delta family-transfer audit：host_remediation_probe 与 traffic_block 双向 transfer 的 best logistic F1+ 仅 `0.4286`，best balanced accuracy `0.5`，mean logistic F1+ `0.2040`，family transfer gate `hold`；判定当前 auxiliary labels 不具备跨 family 共享抽象。
- [x] 完成 M16 Stage 21 state-derived objective inventory：rows `1485`、profiles `203`、state-only promotable candidates `44`、deployable state candidates `4`；候选全部是 `traffic_edge|blue_agent_1/3` 的窄 traffic objective 线索，runtime integration 仍为 `hold`。
- [x] 完成 M16 Stage 22 traffic objective transfer audit：traffic rows `255`、positive rows `69`，leave-agent-out passes `0`，leave-target-out passes `0`，`traffic_objective_transfer_gate=hold_insufficient_agent_target_transfer`；判定 Stage 21 窄线索不具备泛化训练资格。
- [x] 完成 M16 Stage 23 auxiliary/objective branch closure audit：evidence rows `5`、blocking evidence `4`、runtime hold `5`，`branch_closure_gate=close_auxiliary_objective_branch_as_no_go_boundary`；当前 auxiliary/objective 子分支收敛为 No-Go / boundary evidence。
- [x] 完成 M16 Stage 24 mission-aware objective redesign plan：新增 MPBO objective family，包含 mission stability、threat reduction、traffic risk control、information gain 和 coordination balance 五个组件；明确 Gate 24A/24B/24C，继续禁止训练和大评估。
- [x] 完成 M16 Gate 24A MPBO schema and coverage audit：delta rows `1485`、state rows `1980`、5 个组件均 computable，但 pass `0`、partial `5`，`mpbo_schema_coverage_gate=partial_redesign_required_before_shortcut_audit`；不能进入 Gate 24B 或训练。
- [x] 完成 M16 Stage 25 MPBO v2 feasibility audit：5 个 v2 candidates 中 `mission_safe_nonnegative_window` 与 `coordination_diversity_proxy` 达到 `candidate_for_gate24a_v2`，其余为 shortcut risk 或无非规则正例；runtime/training 继续 hold。
- [x] 完成 M16 Stage 26 / Gate 24A v2 MPBO candidate coverage audit：`mission_safe_nonnegative_window` 达到 `pass_to_gate24b_shortcut_leakage_audit`，`coordination_diversity_proxy` 因 positive run-label 覆盖不足为 partial；runtime/training 继续 hold。
- [x] 完成 M16 Stage 27 / Gate 24B MPBO shortcut and leakage audit：`mission_safe_nonnegative_window` 未被 pre-action option/reason/agent/target-kind 近满分 shortcut 解释，但与即时 reward 存在明显 contrast，判定 partial / runtime hold。
- [x] 完成 M16 Stage 28 MPBO reward-neutral residual audit：`reward_neutral_future5_safe_residual` 在 `reward_t=0` 子集内通过 residual gate，正负 `385/690`，pre-action shortcut 弱，reward contrast `0.0`；runtime/training 继续 hold。
- [x] 完成 M16 Stage 29 MPBO residual counterfactual consistency audit：pooled reward-neutral changed rows `479`、residual flips `45`、direction consistency `1.0`，但正证据集中在 Stage 10 cap10，Stage 14 两组为零翻转边界；runtime/training 继续 hold。
- [x] 完成 M16 Stage 30 MPBO residual label specification audit：冻结 `reward_neutral_future5_safe_residual` 离线 label definition，dataset `1075` rows、正负 `385/690`，best forbidden F1+/balanced accuracy `0.7731/0.6983`，通过到 `pass_to_residual_label_dataset_freeze`；runtime/training 继续 hold。
- [x] 完成 M16 Stage 31 MPBO residual calibration preflight：mean allowed AUROC/Brier/ECE 为 `0.5973/0.2369/0.1396`，best allowed AUROC `0.7377` 但 calibration gate 为 `hold_calibration_not_reliable`；runtime/training 继续 hold。
- [x] 完成 M16 Stage 32 MPBO residual report specification：生成 `runs/m16_stage32_mpbo_residual_report_spec/` 与 `docs/04_experiments/m16_residual_label_report_spec.md`，确认 residual label 只能进入 manuscript evidence table / boundary discussion，不能进入 runtime/training。
- [x] 完成 M16 Stage 33 MPBO claim-evidence pack：生成 `runs/m16_stage33_mpbo_claim_evidence_pack/` 与 `docs/06_writing/m16_claim_evidence_pack.md`，固定 5 条 supported claims 与 5 条 prohibited claims；runtime/training 继续 hold。
- [x] 完成 M16 Stage 34 MPBO manuscript section pack：生成 `runs/m16_stage34_mpbo_manuscript_section_pack/` 与 `docs/06_writing/m16_manuscript_section_pack.md`，确认 M16 residual-label 分支只放 Discussion / Limitations / Appendix，不进 Main Results 或 KEEP comparison。
- [x] 完成 M16 Stage 35 MPBO paragraph/table pack：生成 `runs/m16_stage35_mpbo_paragraph_table_pack/` 与 `docs/06_writing/m16_paragraph_table_pack.md`，固定 5 段 draft-safe paragraphs、2 个表格规格、1 个图示规格和 5 条 claim checklist；runtime/training/large-evaluation 继续 hold。
- [x] 完成 M16 Stage 36 MPBO claim consistency scan：扫描 6 个写作文档，blocker/major violations 为 `0/0`，12 个风险短语均为受控 guardrail/checklist 引用；只放行 draft integration。
- [x] 完成 M16 Stage 37 MPBO appendix material pack：生成 2 个附录/限制表格草稿、1 个 evidence-gate figure checklist 和 8 条 insertion plan；只放行 appendix material integration。
- [x] 完成 M16 Stage 38 MPBO manuscript insertion bundle：生成 Discussion/Limitations/Appendix 三个 section bundle，8 条 placement audit 全部 pass，违规数 `0`。
- [x] 完成 M16 Stage 39 MPBO full manuscript claim audit：扫描 11 个写作文档，51 个 risky hits 全部为受控引用，blocker/major violations 为 `0/0`，只放行 section-level draft integration consistency check。
- [ ] M16 下一步只允许进入 section-level draft integration consistency check、附录/图表排版核查或新的低成本离线 gate 设计；继续禁止 closed-loop runtime 接入、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。

- [x] 创建 `scripts/smoke_cage4.py`。
- [x] 创建 `src/cage4_eahmarl/envs/cage4_factory.py`。
- [x] 打印 blue agent 列表、观测 shape、动作空间、动作 mask 统计和前若干个 action label。
- [x] 将实测结果写入 `docs/02_cage4_interface/cage4_interface_notes.md`。
- [x] 每次实验或失败运行后使用 `$cage4-experiment-doc-sync` 同步文档。

## 下一步任务

- [x] 实现 `ActionCatalog`。
- [x] 实现 observation schema 切片定义。
- [x] 实现 entity-lite interface。
- [x] 为动作解析和观测结构添加单元测试。

## 后续任务

- [x] 实现 RandomMasked 和 RuleBaseline。
- [x] 实现规则型 mediator。
- [x] 实现 IPPO/MAPPO 基线。
- [x] 实现 H-MARL 和 Graph Entity-HMARL。

## 新的下一步任务

- [x] 将短训练原型扩展为可复现的 M7 实验协议。
- [x] 增加多 seed 运行入口和结果聚合脚本。
- [x] 完成 M7-Preflight 实验前加固：run 防污染、`run_status.json`、训练/评估/baseline 分表、泛化 gap 配对。
- [x] 完成 M7 pilot：`mappo`、`hmarl`、`graph_hmarl`，1 个 train seed，2 个评估场景。
- [x] 完成 M7-Preflight-2：Mission-aware Preference、history preference、personalized heads、paired eval seed group 和 preference pilot。
- [x] 完成 M7-Preflight-3：traffic-control preference scoring、细粒度指标、action-selection guard 和 scoring pilot。
- [x] 完成 M7-Preflight-4：action-selection 诊断、mask 前 top-k 日志、hard guard 与 soft penalty 对照 pilot。
- [x] 完成 M7-Preflight-5：evaluation-only top-k mediator、top-k 指标和 paired pilot；结论为 No-Go，因为 mediator 未实际介入。
- [x] 完成 M7-Preflight-6：action preference loss 入口、paired pilot、训练诊断指标；结论为 No-Go，因为训练期 penalty 信号为空且 return 未改善。
- [x] 完成 M7-Preflight-7：修复 `history_soft` penalty 信号、PPO adjusted logits 口径、v2 paired pilot；结论为 No-Go，因为训练信号非零但 return 仍未改善。
- [x] 完成 M7 full readiness gate：修复 mediator/PPO policy weight、`history_soft` hard-block 继承、Restore soft penalty、`graph_mode` 消融、系数/head/graph 前置 pilot 和完整 M7 ready dry-run。
- [x] 完善 RuleBaseline 的告警响应、恢复时机和流量控制规则。
- [x] 实现 preference-aware top-k candidate mediator，避免 hard guard 后简单替代成 AllowTrafficZone/Restore。
- [x] 实现 action preference loss 训练入口与诊断指标。
- [x] 修复 `history_soft` / action penalty 信号，使训练阶段出现非零且可解释的高风险动作 penalty。
- [x] 修复训练期 mediator 改写动作后的 PPO old log_prob / action 口径，避免用采样前 log_prob 更新 mediator 后动作。
- [x] 明确 `history_soft` 是否应继承 `history` 的 authority hard block；当前 soft 模式不继承 traffic authority hard block。
- [x] 通过 Restore soft penalty 与 v4 paired pilot 解决“有 penalty 信号但 return 不改善”的进入 M7 前置问题；更复杂的 reward-side shaping 留到完整 M7 结果后再决定。
- [x] 为 Graph Entity-HMARL 增加 host order perturbation 和 mission phase shift 评估。

## M7 待执行任务

- [x] 检查 `runs/m7_pilot_aggregate` 的 pilot 结果，确认需要先加固 MVP。
- [x] 运行 `runs/m7_preference_pilot_aggregate`，验证 preference / personalized heads MVP。
- [x] 修复或增强 traffic-control preference scoring，降低 `mission_critical_block` 干预。
- [x] 诊断 `history_scoring` 中关键 Block 被屏蔽后的 Restore/Allow 替代行为与 return 下降问题。
- [x] 基于 `m7_action_selection_pilot` 实现 top-k candidate mediator 并完成 paired pilot。
- [x] 基于 `m7_topk_mediator_pilot` 的 No-Go 结果实现 action preference loss，并再次做 paired pilot；结论为 No-Go。
- [x] 在进入系数敏感性前，重新设计 preference penalty 信号并重跑 action preference loss paired pilot；v2 信号修复成功但 return No-Go。
- [x] 在进入完整 M7 前，先修复 mediator/PPO 口径与 soft preference hard-block 继承问题，并重跑小规模 paired readiness pilot。
- [x] 创建完整 M7 ready 配置并完成 dry-run：`scripts/run_m7_batch.py --config configs/m7_full_experiment_ready.json --dry-run`。
- [x] 运行完整 M7 主实验矩阵隔离版：`configs/m7_full_experiment_ready_v2.json`，tag `m7_full_ready_v2`。
- [x] 运行完整聚合：`scripts/aggregate_results.py --runs-dir runs --tag m7_full_ready_v2`。
- [x] 根据 `runs/m7_full_ready_v2_aggregate` 中的结果撰写预实验分析；结论为 M8 No-Go。
- [x] 设计并运行 M7-Fix targeted pilot：修复 `mission_preference_shift` 下 critical block 与 train seed 703 intent entropy 不稳定。
- [x] 完成 M7-Fix targeted pilot 聚合与判定；结论为 safety partial Go、intent No-Go，不创建完整 M7 v3。
- [x] 在 targeted pilot 达标前暂停 M8 与论文级扩大实验。
- [x] 设计并运行 seed 703 intent stability targeted repair：完成 intent logits/prob/margin 诊断、entropy probe、balance/margin pilot；结论为 No-Go，因为 deterministic argmax entropy 仍低于 1.2。
- [x] 设计并验证结构性 seed 703 intent repair：采用可解释的低 margin deterministic responsibility tie-break，完成 seed703 pilot 与 seed702/703 confirm。
- [x] 创建完整 M7 v3 配置并完成 dry-run：`configs/m7_full_experiment_ready_v3.json` 展开 360 条命令。
- [x] 正式运行完整 M7 v3：`configs/m7_full_experiment_ready_v3.json`，tag `m7_full_ready_v3`。
- [x] 运行完整 M7 v3 聚合：`scripts/aggregate_results.py --runs-dir runs --tag m7_full_ready_v3`。
- [x] 根据 `runs/m7_full_ready_v3_aggregate` 判定阶段结论：M7 v3 Go，可以进入 M8 讨论与准备，但保留 graph-mode 与 intent collapse 边界。
- [x] 制定 M8 claim-evidence 表：区分已由 M7 v3 支持的结论、仍需 M8 验证的结论和不得宣称的结论。
- [x] 修正或重定义 `unseen_seed_eval`：新增 `scenario_eval_seed_offsets`，M8 配置中同一 eval group 的 `unseen_seed_eval` 使用不同实际 eval seed。
- [x] 设计 M8 targeted 实验协议：围绕 dynamic/entity_lite trade-off、tie-break 依赖、shared-head collapse 和真实 unseen seed 泛化设置门控。
- [x] 运行 M8 targeted 配置 dry-run 并记录命令展开数量。
- [x] 运行 M8 targeted 小矩阵：`m8_targeted_graph_tradeoff`、`m8_tiebreak_sensitivity`、`m8_shared_head_collapse`。
- [x] 聚合并判定 M8 targeted：true unseen/graph trade-off/tie-break sensitivity/shared-head collapse 均为 Go，可进入 M8 main 设计。
- [x] 冻结 M8 判定协议：明确 primary/secondary metrics、统计口径、删减规则、tie-break/baseline 冻结规则。
- [x] 增加 M8 聚合统计与失败案例输出：`*_statistics.csv`、`*_failure_cases.csv`。
- [x] 设计 M8 GAT 资格实验入口：`configs/m8_gat_qualification.json`。
- [x] 设计 M8 main candidate 扩大实验入口：`configs/m8_main_candidate.json`，增加 train seeds、eval seed groups、eval episodes，并保留 GAT 条件候选。
- [x] 运行 M8 GAT 资格实验并判定 GAT 是否进入 M8 main；结论为 GAT No-Go，降级为附录/失败案例，不进入 M8 main 主表。
- [x] 根据 GAT 资格结果冻结 M8 main 最终配置并 dry-run：`configs/m8_main_final.json`，预计 855 条总命令，limit 1 dry-run 通过。
- [x] 由于 M8 main final 全量矩阵运行成本过高，新增并运行 `configs/m8_main_final_reduced.json`：62 runs 全部 completed，聚合结果已生成。
- [x] 基于 `m8_main_final_reduced` 结果设计 M8 main v2 compact confirm；初版 `configs/m8_main_v2_compact_confirm.json` 因 shared dynamic graph evaluation 成本过高中止并记录为诊断。
- [x] 创建并完成 `configs/m8_main_v2_compact_core.json`：159 runs 全部 completed，聚合 `rows=159`、`eval_rows=135`、`baseline_rows=9`、`gaps=90`。
- [x] 根据 `m8_main_v2_compact_core` 判定：不恢复 855 条全量运行；Graph-HMARL dynamic personalized 保留为当前主线，Graph-HMARL entity-lite 作为强消融，flat/shared 只保留最小对照。
- [x] 设计最后的针对性补跑：`configs/m8_paper_table_confirm.json` 只围绕 Graph-HMARL dynamic、Graph-HMARL entity-lite 与 sleep/rule baseline 做公平确认，不再扩大 flat/shared/GAT。
- [x] 运行并聚合 `m8_paper_table_confirm`：48 runs 全部 completed，`rows=48`、`eval_rows=36`、`baseline_rows=6`、`gaps=24`、`failure_rows=6`。
- [x] 初步冻结论文主表候选：Graph-HMARL dynamic personalized 为主线，Graph-HMARL entity-lite personalized 为强消融，sleep/rule 为强基线，flat/shared/GAT/random 不再扩大。
- [x] 整理论文主表、泛化 gap 表、failure-case 表和模块删减表，统一引用 `m8_main_v2_compact_core` 与 `m8_paper_table_confirm`。
- [x] 进入论文写作材料冻结：把最终算法、模块删减理由、claim-evidence 和图表计划同步到 `docs/06_writing/`。
- [x] 完成阶段 0-6 完成度审计：确认 M8 判定协议阶段 0-6 与早期实现阶段 0-6 均有当前证据支撑。

## M9 创新性提升任务

- [x] 封存 M8 当前结果和写作边界：M8 dynamic personalized 仍是冻结论文主线候选，M9 不回写 M8 结论。
- [x] 制定 M9 阶段性创新提升计划：先 Learnable Responsibility Router，再 Heterogeneous Cyber Entity Graph，并保留 Go/No-Go 分支。
- [x] 实现 Learnable Responsibility Router 最小版本：policy、train/eval CLI、checkpoint、实验规格、批量运行和聚合字段均已接通。
- [x] 创建 `configs/m9_lrr_seed703_pilot.json`，包含 argmax、fixed tie-break、learned router alpha 0.5、sleep/rule 基线。
- [x] 完成 LRR targeted tests 与 dry-run：targeted tests `67 passed`，完整 pilot dry-run 展开 17 条命令。
- [x] 完成 LRR quick smoke：limit 3 运行 3 train + 3 eval，聚合 `rows=6`、`failure_rows=0`。
- [x] 运行完整 `m9_lrr_seed703_pilot` 并聚合，判断 LRR 是否进入 confirm；结论为 No-Go。
- [x] 执行 LRR prior 诊断：`configs/m9_lrr_prior_diagnostic.json`，结论仍为 No-Go，不扩大 LRR。
- [x] 若 LRR No-Go，停止扩大 LRR，直接进入 Heterogeneous Cyber Entity Graph 原型。
- [x] 实现 hetero cyber entity graph schema：host/subnet/agent/mission 节点类型与 typed edges，保持 `EntityGraph` 张量兼容。
- [x] 完成 `m9_hetero_graph_prototype`，seed703 有正向信号并进入 confirm。
- [x] 新增并运行 `configs/m9_hetero_graph_confirm.json`：36 runs 全部 completed，聚合 `failure_rows=0`，但 overall return 和 intent entropy 未超过 dynamic control。
- [x] 诊断 hetero graph seed702 退化：完成 action-selection 诊断、host/subnet/agent/mission node-edge 消融、relation-aware typed-edge pilot 和 final gate。
- [x] 新增 `configs/m9_hetero_graph_ablation.json`：50 runs completed；`hetero_host_subnet` 明显有害，agent/mission/full hetero 未超过 dynamic。
- [x] 新增 `configs/m9_hetero_relation_pilot.json`：32 runs completed；relation-aware encoder 改善 true unseen 但触发 tiebreak overuse 和 safety failure。
- [x] 新增 `configs/m9_hetero_final_gate.json`：24 runs completed；新 eval group 复核后 relation 不进论文主表。
- [x] 根据 M9 Go/No-Go 结果重构最终论文表格和创新点叙事：LRR 不进主贡献；hetero/relation 作结构候选、附录诊断或未来工作；M8 dynamic 保持 fallback 主线。

## M10 创新性再提升任务

- [x] 审计 M8/M9 当前证据边界：M8 dynamic 仍为 fallback，M9 旧 LRR/hetero/relation 均不进入主表。
- [x] 创建 `docs/04_experiments/m10_innovation_upgrade_plan.md`，把新阶段与 M9 历史 No-Go 分开。
- [x] 实现 `responsibility_router_mode=topology`：router v2 使用 policy graph/obs features + agent embedding + mission/preference context。
- [x] 创建 `configs/m10_topology_router_v2_pilot.json`，比较 argmax、fixed tie-break、旧 LRR、topology router alpha0.25/0.5 与 sleep/rule。
- [x] 完成 `m10_topology_router_v2_pilot` dry-run，展开 27 条命令。
- [x] 运行 `m10_topology_router_v2_pilot` 正式实验并聚合：27 runs 全部进入聚合，`failure_rows=0`。
- [x] 根据 Router v2 pilot 判定是否进入 confirm；结论为 No-Go，停止扩大 Router v2。
- [x] 转向 Heterogeneous Cyber Entity Graph 稳定化重设：实现并验证 `graph_encoder=relation_safe`，完成 `m11_hetero_relation_safe_pilot`。

## M11 Hetero Graph 稳定化任务

- [x] 实现 `SafetyAwareRelationGraphEncoder`：在 relation-aware message passing 上对 mission-critical traffic relation message 做保守 damping。
- [x] 接通 `graph_encoder=relation_safe` / `safety_relation` 到 `GraphHierarchicalActorCritic` 与训练 CLI。
- [x] 新增 `configs/m11_hetero_relation_safe_pilot.json`，对比 dynamic control、relation、relation_safe。
- [x] 完成 targeted tests、dry-run 和正式 pilot：24 runs 完成，聚合 `failure_rows=12`。
- [x] 判定 relation_safe No-Go：与原 relation 行为基本等价，未修复 safety/tiebreak failure。
- [x] 设计并执行下一阶段 action 层 relation-aware safety 约束：M12 relation-action credit 已完成，结论为 No-Go。

## M12 Relation-action Credit 判定任务

- [x] 实现 `relation_action_penalties()` 与 `combine_action_penalties()`，将 hetero graph 中的 mission-priority subnet 映射为高风险 `BlockTrafficZone` soft penalty。
- [x] 接通训练/评估 CLI、checkpoint/config 恢复、批量运行和聚合字段：`relation_action_penalty_coef`。
- [x] 新增 `configs/m12_relation_action_credit_pilot.json`，对比 dynamic control、原 relation 和 relation-action credit。
- [x] 修正 M11/M12 关键性信号口径：actual hetero traffic edge `mission_critical` feature 为 0，M12 改从 subnet node mission priority 推导。
- [x] 完成 targeted tests、dry-run、正式 pilot、聚合与 action-selection diagnostics。
- [x] 判定 relation-action credit No-Go：训练信号增强但 return、tiebreak 和 safety 未改善。
- [x] 进入论文主线收敛：M8 dynamic personalized 作为主线，M9-M12 作为透明探索边界；若继续 hetero graph，需开新阶段做 counterfactual relation ablation 或 relation-gated intent selection。

## M13 Hetero Graph v2 Material Passport 任务

- [x] 启动 Hetero Graph v2 大改轨道：不直接扩大训练矩阵，先做 schema-first 与 audit-first。
- [x] 实现 `hetero_entity_v2` 与 relation-mask graph modes：no-host、no-agent、no-mission、no-traffic、subnet-only。
- [x] 在 `EntityGraph.agent_context` 输出 v2 schema metadata、relation mask、node/edge metadata、traffic relations 和 action target hints。
- [x] 接通训练/评估 CLI 的新 graph mode choices，保持旧 graph mode 兼容。
- [x] 新增 `scripts/audit_hetero_relation_counterfactual.py`，用冻结 checkpoint 对 full v2 与 masked v2 做低成本 counterfactual audit。
- [x] 完成 targeted graph tests 与 smoke audit：`tests/test_graph_builder.py` 8 passed；三场景 M13 audit 合计输出 90 records。
- [x] 扩展 targeted audit 到 seed702 的 `mission_preference_shift` 与 `unseen_seed_eval`，仍限制在 1-2 episodes。
- [x] 实现 Explainable Hetero Risk Layer 最小原型：基于 graph metadata 输出 relation-ranked score/reasons，写入 audit JSONL。
- [x] 基于 action-changing rows 人工解释 relation influence，判断是否进入 critic-only integration：targeted audit 1620 records、210 changed rows、dangerous masked traffic 0。
- [x] 只有 relation explanation 合理且 safety 无退化时，才进入 critic-only integration；当时 Stage 4 设计 gate Go，暂不进入 actor 大改训练。
- [x] 实现 Stage 4 critic-only Hetero v2 小训练入口：actor 保持 `graph_mode=dynamic` 输入路径，critic/value head 读取 `critic_graph_mode=hetero_entity_v2`。
- [x] 完成 Stage 4 工程 smoke：1 update train + 1 episode eval 跑通，checkpoint 包含 `critic_graph_encoder.*`，评估 safety/traffic-control 指标为 0。
- [x] 运行 seed702 10-update critic-only pilot，并按 return/value/safety 判定是否进入 relation-gated intent：该 no-aux 轮次为 Stage 4 Hold / partial Go，不进入 Stage 5。
- [x] 实现并验证 critic-only auxiliary risk head：mission/traffic/responsibility 三维 target 训练信号非零，但 return 不改善且 value-side spike 反弹，判定为 No-Go。
- [x] 完成 frozen-actor/off-policy value diagnostic：dynamic 与 hetero behavior 分布下，Hetero critic RMSE/correlation/EV 未优于 dynamic critic，判定 No-Go。
- [x] 实现并运行 `--graph-advantage-mode normalized --graph-value-loss-coef 0.1` Stage 4 pilot：seed702 true unseen 从 -30.0 改善到 -2.5，同口径 dynamic 为 -27.5，safety 为 0，判定 Go-to-confirm。
- [x] 用 20-update seed702 复核 `advnorm/vcoef0.1`：Hetero default/mission/unseen 为 0.0/0.0/-2.5，dynamic 为 -2.5/-17.5/-30.0，safety 为 0，Stage 4 confirm Go。
- [x] 设计并实现默认关闭的 Stage 5 relation-gated intent router；只能放行受限 relation→intent 映射，traffic relation 必须经过 safety gate。
- [x] 将 Stage 5 gate metadata 与 actor graph 拆开：actor 可保持 `graph_mode=dynamic`，`--relation-intent-gate-graph-mode hetero_entity_v2` 只提供 relation metadata bias。
- [x] 对 Stage 5 router 做 pure gate targeted audit：270 paired rows 中 19 intent/action changes、48 unsafe suppressions，traffic actions 未增加且 BlockTrafficZone 为 0。
- [x] 完成 Stage 5 seed702 10-update 小训练 pilot：`coef=0.1` Hold，`coef=0.05/0.025` 曾进入 Go-to-confirm。
- [x] 对 Stage 5 `coef=0.05/0.025` 做 20-update confirm：return/safety 干净，但 selected intent entropy 与 collapse count 未通过 Stage 5 gate，判定 Hold。
- [x] 实现并验证 `--relation-intent-gate-margin`：`margin=0.12` 为 no-op，`margin=0.02` 可抑制约 40% gate 触发但不改变 intent/action 分布。
- [x] 实现并验证 `--relation-intent-gate-trigger-mode evidence`：只让 host alert、subnet blocked state、currently blocked traffic 等动态证据触发正向 relation bias，不再使用静态 `comms_policy_blocked_mean`。
- [x] 完成 Stage 5 evidence trigger seed702 10-update pilot：gate active 降到 58/56/50，entropy 约 1.55、collapse 3/3/3，return/safety 干净。
- [x] 完成 Stage 5 evidence trigger 20-update confirm：return/safety 仍干净，但 entropy 退回 1.259/1.296/1.259、collapse 4/4/4，Stage 5 仍 Hold。
- [x] 实现 `intent_selection_mode=relation_evidence` 冻结 checkpoint selection-router：只在低 margin candidate intents 中按 relation evidence 选择，不改 action head。
- [x] 完成 relation-evidence router v1/v2 三场景 audit：v1 介入过强导致 default/mission return -25；v2 action-score 过滤后安全但 no-op，Stage 5 仍 Hold。
- [x] 实现并运行 `scripts/analyze_relation_replacement_cost.py`：对齐 baseline/candidate action logs，定位 default/mission 的 harmful replacement rows 和 `ControlTraffic->Stabilize`、`Deceive->Stabilize` 等坏替换模式。
- [x] 将 replacement-cost audit 扩展为 replacement-safety target builder：输出 `replacement_safety_targets.csv` 与 `replacement_transition_summary.csv`，把 relation-driven replacement 标为 safe/cost target，并保留跨场景 neutral 反例。
- [x] 实现并运行 transition-level replacement-safety calibration：leave-one-scenario-out 能抓住 default/mission harmful rows，但会过度抑制 default/mission safe rows 与 true unseen neutral rows，判定 transition-only scorer No-Go。
- [x] 实现并运行 context-signature replacement-safety calibration：加入 relation/gate/intent/action context 后仍漏掉 default harmful rows、过度抑制 mission/unseen safe rows，判定当前日志特征不足。
- [x] 补充 replacement target 所需的 state/relation context 日志入口：`action_selection.jsonl` 写出 `relation_context_snapshot`，target builder 输出 `context_*` 字段和 action top-k score/rank 字段，context calibration 已纳入这些 feature。
- [x] 重跑 default / mission shift / true unseen 的 context-rich relation-router audit：新增 `relation_evidence_audit` 模式，刷新 `replacement_safety_targets.csv` 并重新做 context-aware calibration；结果 harmful recall 1.0 但 safe keep 0，Stage 5 仍 Hold。
- [x] 在 replacement target builder 中加入 episode-level attribution confidence：default/mission 的 harmful rows 全部来自 multi-replacement cost episode，当前不是单替换因果证据。
- [x] 实现并运行 single-intervention / one-replacement counterfactual audit：baseline open-loop replay + 单次 candidate replacement；default/mission 各定位 1 个 clean harmful `Deceive/DeployDecoy -> Stabilize/Sleep`，unseen 全 neutral，Stage 5 仍 Hold。
- [x] 基于 single-intervention rows 实现 local temporal replacement-safety calibration：exact-step local signature 能抓住 default/mission 的 2 个 harmful row，并保留 24 个 safe/neutral row；该结果只作为诊断 pass，不放行 Stage 5。
- [x] 运行 filtered-replacement replay：local temporal safety table 在 default/mission 各抑制 1 个 unsafe replacement、保留 9 个 relation replacements，unseen 保留 6 个，三场景 mean delta 均为 0。
- [x] 将 filtered suppressor 接入 evaluation-only runtime relation router：default/mission 闭环各 suppress 1 次，保留 7 个最终 replacement；unseen 保留 6 个；三场景 replacement-cost delta 0 且 safety failure 0。
- [x] 做 holdout eval seed runtime filtered router confirm：default/mission seed1702 各 suppress 1、保留 4 个 replacement，unseen seed1802 保留 7 个，三场景 delta/safety 0。
- [x] 做第二 train seed703 复核：dynamic control default/mission/unseen 为 0.0/-2.5/-5.0，Hetero critic-only 为 -52.5/-52.5/-90.0；filtered router replacement 12/11/5、harmful 0、delta 0、safety 0，但不能修复 Hetero 退化。
- [x] 修复 Stage 4 critic-only 初始化污染：`critic_graph_encoder` 不再改变 actor 初始权重；`tests/test_models.py` 30 passed；seed703 init-fix Hetero return 改为 -5.0/0.0/-30.0，traffic-control 降为 0。
- [x] 完成 Stage 4 advantage baseline 解耦诊断：新增 `--graph-advantage-baseline none`，`tests/test_models.py` 30 passed；seed703 advnone Hetero 仍为 -5.0/0.0/-30.0，说明 true unseen gap 不能只归因于 critic baseline advantage。
- [x] 完成 Stage 4 true unseen policy-gap 诊断：新增 `scripts/analyze_policy_gap.py`，比较 dynamic、init-fix、advnone 与 action-aware tie-break 的 action/intent/target/responsibility 分布；结论是 residual gap 先来自 agent2/3 漂到 no-target `Monitor/Stabilize`，action-aware tie-break 可部分修复但剩余主要是 target drift。
- [x] 完成 Stage 4 target-oracle probe：新增 `scripts/analyze_target_rank_gap.py`，证明 dynamic target 多数已在 action_resp012 adjusted top-3；全部 target-oracle batch replay 可恢复一半 residual gap，但 single-intervention harmful signature 过滤会削弱组合收益。
- [x] 完成 Stage 4 target-outcome feature audit：新增 `scripts/analyze_target_outcome_features.py`，把 rank gap、single-intervention outcome 和 batch replay outcome 合并；结论是 candidate-in-top-k、host role、step bucket 和 single-step harmful signature 都不足以作为直接 gate。
- [x] 完成 Stage 4 candidate-level target-ranking audit：新增 `scripts/analyze_target_candidate_ranking.py`，把 baseline logged top-k candidates 展开并标记 oracle/missing/outcome；结论是 logged top-k 覆盖率足够做离线 ranker，但简单 selector 会命中 mixed harmful/helpful oracle rows。
- [x] 完成 Stage 4 outcome-aware target ranker training-target audit：新增 `scripts/analyze_target_ranker_training_targets.py`，构造 slot-wise keep/select 标签并做 episode split；结论是 single helpful logged 只有 1、helpful missing 3、harmful logged 4，signature ranker positive hit 为 0。
- [x] 完成 Stage 4 target candidate coverage repair 第一轮：用同一 frozen action_resp012 evaluation 将 `action_selection_topk` 从 3 扩到 10；oracle coverage 从 66/84 提到 84/84，missing oracle 归零，但 episode split ranker positive hit 仍为 0。
- [x] 完成 Stage 4 topk10 ep4 target outcome 数据扩展：4 episodes 下 oracle coverage 168/168，single-intervention 8 helpful / 6 harmful / 154 neutral，batch replay mean delta +8.75；`single_helpful_only` temporal/exact split ranker 命中 7/8 positive 且 unsafe/unknown 为 0，但仍只是 offline Go-to-validate。
- [x] 完成 Stage 4 ranker-selected target replay 小门：新增 `build_target_ranker_replacements.py`，temporal/exact ranker 各导出 20 个 target replacements；4-episode replay applied 20/20、fallback 0、mean delta +5.0、safety/traffic 0。
- [x] 完成 Stage 4 evaluation-only target selector 小门：`scripts/evaluate.py` 新增默认关闭 target-ranker selector；topk10 ep4 temporal/exact closed-loop eval 均把 mean return 从 -15.0 推到 -10.0，selector 各触发 21 次，traffic/safety 0。
- [x] 完成 Stage 4 target-ranker holdout eval seed 小门：用 seed1803 ranker rows 跑 true-unseen seed1804，baseline -16.25，temporal/exact selector 均 -11.25，selector 各触发 14 次，traffic/safety 0。
- [x] 完成 Stage 4 target-ranker 更多 holdout eval seeds：true-unseen seeds1805/1806 中 temporal selector 分别把 baseline -21.25/-28.75 提到 -8.75/-12.50，traffic/safety 全 0；exact selector 在 seed1805 提到 -16.25、seed1806 no-op。三 holdout seeds 聚合 baseline -22.08、temporal -10.83、exact -18.75。
- [x] 完成 Stage 4 target-ranker cross-checkpoint 负检验：把 seed703 ranker rows 迁移到 seed702 checkpoint 后，holdout seeds1804/1805/1806 的 baseline/temporal/exact 聚合均为 -21.25，selector selected 0、unsafe skips 0，说明当前 signatures 不跨 train checkpoint 迁移。
- [x] 完成 seed702 train-specific target source 负检验：seed702 dynamic source 在 true-unseen seed1804 上 mean return -78.75，明显差于 Hetero baseline -30.0；rank-gap 14 rows 且 candidate target in top-k rate 0，因此不能生成 seed702 target-ranker source。
- [x] 完成 Stage 4 target-ranker transfer coverage 诊断：新增 `scripts/analyze_target_ranker_transfer.py`；seed703 holdouts 每 run eligible 304/380 且 temporal/exact 有 3-9 个 signature match，seed702 cross-checkpoint 每 run eligible 76/380 且 usable signature matches 0，定位为 policy/checkpoint action-target distribution shift。
- [x] 完成 Stage 4 target-ranker signature sweep：新增宽松 role/target signatures 与 transfer `--signature all`；seed703 holdouts 中 role_rank/rank_score_role 可增加 selected rows 但带来 unknown/unsafe-conflict 风险，seed702 cross-checkpoint 下全部 11 个 signatures selected 0。
- [x] 完成 Stage 4 recent target history 诊断：candidate/ranker/transfer/evaluation selector 均支持 previous-step target history features；seed703 holdouts 中 history signatures 有非零 selected rows，但源侧会命中 harmful/unknown，seed702 cross-checkpoint 全部 signatures 仍 selected 0。
- [x] 完成 Stage 4 candidate-profile transfer 诊断：transfer audit 输出 candidate-level profile rows/summary；seed702 cross-checkpoint 每 signature 2052 candidate rows、228 eligible slots，但 usable candidate rows 全部为 0，说明 no-op 来自源侧正向覆盖缺失而不是 selector 漏选。
- [x] 完成 Stage 4 feature-support coverage 诊断：新增 broader feature-family support audit；seed703 holdouts 有少量 clean score/role support 但 mixed/unsafe 更多，seed702 semantic features usable 0，只有过粗 `score_only` 13 rows，不能作为 hard selector。
- [x] 完成 Stage 4 `score_only` feature-support 负对照 replay：新增 `build_feature_support_replacements.py`；13 条 seed702 clean `score_only` support 全部 applied/clean，但 helpful 0、harmful 0、neutral 13、mean delta 0.0，确认它不是 target selector。
- [x] 完成 Stage 4 target score calibration 诊断：新增 `analyze_target_score_calibration.py`；source CV 仍会选中 unverified unknown，seed702 只导出 14 个 replacements，single-intervention replay 14/14 clean neutral、mean delta 0.0，确认 scorecard 不能解锁 Stage 6。
- [x] 完成 Stage 4 offline learned target-ranker 诊断：新增 `analyze_target_learned_ranker.py`；policy/history presets 在 source CV 命中 known harmful，seed702 holdout1806 replay 18/18 clean neutral、mean delta 0.0，确认简单 learned ranker 仍不能解锁 Stage 6。
- [x] 完成 Stage 4 seed702 target-source mining 诊断：新增 `analyze_target_source_candidates.py`；holdouts1804/1805/1806 组 33 pairs usable 0，eval1802 补查 4 pairs usable 0，确认现成 runs 中没有更优、安全且可提供 same-action target drift 的 seed702 source。
- [x] 完成 Stage 4 actor/critic checkpoint drift audit：新增 `analyze_actor_critic_drift.py`；seed703 init-fix Hetero-vs-dynamic actor drift 很小，seed702 old Hetero confirm actor drift 异常大，说明下一步要补干净 provenance 或做 conservative policy-update 小门，不能直接 actor 放权。
- [x] 完成 Stage 4 frozen-policy conservative update smoke：新增 `--graph-policy-loss-coef`，默认 1.0 保持旧行为；`0.0` 时 actor-side policy/entropy/intent/preference/router 项为 0，2-update smoke 的 actor path drift 为 0，critic graph path 有更新，eval safety 为 0。
- [x] 完成 Stage 4 lower/frozen policy-loss seed703 诊断：`graph_policy_loss_coef=0.1` 降低 actor drift 但 return 仍为 -5.0/0.0/-30.0；`0.0` 完全冻结 actor 但 mission 退到 -25.0，说明 true-unseen gap 不是简单 actor drift 幅度问题。
- [x] 完成 Stage 4 policy-candidate outcome replay：新增 `build_policy_candidate_replacements.py`，把 seed702 baseline 自身 adjusted top-k 中的 `Analyse/DeployDecoy` 近邻 target 导出为 replacements；holdouts1804/1805/1806 合计 228/228 applied+clean、helpful 0、harmful 14、neutral 214，确认 policy-near target pool 不是正向 source。
- [x] 完成 Stage 4 policy-candidate top10 全候选 outcome replay：rank≤10 全部同 action-type target 合计 2052/2052 clean，helpful 2、harmful 152、neutral 1898；新增 outcome profiler，发现 `DeployDecoy office_network_subnet_server_host_1 -> office_network_subnet_user_host_4` 为 clean-positive transition profile，并在 1804/1805 batch replay 各得到 mean delta +10.0。
- [x] 完成 Stage 4 clean-positive profile transfer validation：新增 `build_policy_candidate_profile_transfer.py`，只用 source outcome profile 选择 target replacement rows；1804->1805 与 1805->1804 各 selected 5 rows，batch replay 均 mean delta +10.0、safety 0；1804/1805->1806 selected 0，记录为 coverage No-Go。
- [x] 完成 Stage 4 policy-candidate profile-family generalization audit：新增 `analyze_policy_candidate_profile_generalization.py`，对 exact/action-role/rank/score/agent profile family 做 leave-target 验证；1804+1805->1806 selected 0，broader families source clean-positive profile 0 且各有 harmful contamination；1804+1806->1805 与 1805+1806->1804 只有 exact transition selected 5、mean target delta +8.0。
- [x] 完成 Stage 4 active action-switch source 诊断：扩展 `build_policy_candidate_replacements.py`，允许显式从 `candidate_top_actions` 中把 no-target `Monitor/Stabilize/Sleep` baseline 切换为 host-level `Analyse/DeployDecoy/Restore/Remove` candidates；seed702 holdouts1804/1805/1806 合计 120/120 applied+clean、helpful 12、harmful 75、neutral 33，helpful 全在 1805；1805 clean-positive transition 到 1804 无覆盖、到 1806 全 neutral，判定为局部 source 证据但不能放权。
- [x] 完成 Stage 4 active action-switch context label audit：新增 `analyze_policy_action_candidate_context.py`，把 active outcome rows 与 baseline action logs join；120/120 rows 成功，candidate_in_policy_slate_rate 1.0、relation_context_active_rows 0，唯一 cross-holdout clean-positive context slice 为 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`（6 rows，2 helpful/0 harmful/4 neutral，mean +1.667），但更粗的 action/subnet/score/agent context 全部 mixed 或 harmful。
- [x] 完成 Stage 4 非零 Hetero context action-switch audit：用 `relation_intent_gate_coef=0.0` + `relation_intent_gate_graph_mode=hetero_entity_v2` 重跑 holdouts1804/1805/1806，确认 context-only baseline 与原 baseline return/action 完全一致、changed rows 0，但每行写出非零 `relation_context_snapshot`；扩展 context analyzer 后 relation_context_active_rows=120，relation-state/candidate-relation/agent-relation context 仍 mixed 或 harmful，不能放权。
- [x] 完成 Stage 4 state-conditioned profile search：自动枚举 46,972 个 policy/temporal/target/relation-context 组合 profile，并过滤 exact-transition alias；真正 state-conditioned clean gate candidates 为 0，唯一正向仍是 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 的 exact source-label clue。
- [x] 完成 Stage 4 active action-switch source-run-label gate 审计：`analyze_policy_candidate_profile_generalization.py` 新增 `--min-helpful-run-labels`，严格要求 source positive 来自至少 2 个 holdout；seed702 三组 leave-target 全部 selected 0，确认 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 的 helpful 只来自 holdout1805，不能作为 learned gate 或 Stage 6 actor head 放权。
- [x] 完成 Stage 4 entity-state context logging 小门：`evaluate.py` 现在写出 `entity_state_snapshot`，context analyzer 展开 mission phase、preference phase、responsibility、message、candidate target responsibility/priority buckets；1 episode x 5 step smoke 20/20 action rows 写出 snapshot，旧 120 行 context audit 兼容重跑通过，缺失旧日志标记为 missing。
- [x] 完成 Stage 4 entity-state holdout context audit：重跑 holdouts1804/1805/1806，1140/1140 action rows 写出 relation/entity snapshots；active action-switch analyzer 搜索 182,044 个 profiles，state-conditioned gate candidates 0，entity clean candidates 0，entity clean rows 仍是 exact-transition alias。
- [x] 完成 Stage 4 active source collection seeds1807/1808：每个新 holdout 80 条 active action-switch candidates，single-intervention 合计 8 helpful / 95 harmful / 57 neutral；新 positive `Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0` 仍 mixed，context profile search clean helpful profiles 0。
- [x] 完成 Stage 4 active source 1804-1808 合并 helpful-run-label gate：`analyze_policy_action_candidate_context.py` 新增 `--profile-search-min-helpful-run-labels`；合并 280 clean rows 后 helpful/harmful/neutral 为 20/170/90，profile search 191,447 rows，state-conditioned gate candidates 0；56,549 个 profiles 虽有两个 helpful run labels，但 clean/no-harmful profiles 为 0。
- [x] 完成 Stage 4 critic aux return-risk target reset 小门：`train.py` 新增 `--critic-risk-aux-target-mode=return_risk`；2-update frozen smoke actor drift 为 0 且 eval safety 0；10-update seed702 pilot default/mission/unseen 为 -2.5/-2.5/-30.0，safety 0，但未优于 no-aux Stage 4 口径，判定 No-Go。
- [x] 完成 Stage 4 policy/checkpoint-conditioned outcome label gate：新增 `analyze_policy_checkpoint_outcome_labels.py`；active-only 280 rows / 34 profiles / gate candidates 0；active+top10 两个 source labels 2332 rows / 126 profiles / gate candidates 0；positive/no-harm profiles 仍是 source-local exact clue，缺少跨 policy/checkpoint support。
- [x] 完成 Stage 4 critic value calibration slice audit：新增 `analyze_critic_value_calibration.py`；old no-aux/aux logs 4560 expanded rows / 255 summary rows / candidates 0；advnorm logs 2280 rows / 78 summary rows / candidates 0；Hetero 的改善主要在 zero-return slices，strict nonzero-target gate No-Go。
- [x] 完成 Stage 4 temporal/nonzero critic aux decomposition 小门：`train.py` 新增 `--critic-risk-aux-target-mode=temporal_return_risk`；2-update frozen smoke actor drift 为 0 且 eval safety 0；10-update seed702 pilot default/mission/unseen 为 -55.0/-55.0/-45.0，safety 0，但明显弱于 return-risk/no-aux 口径，判定 No-Go。
- [x] 完成 Stage 4 critic aux target distribution logging 小门：training metrics 现在记录 aux target count、每维 mean/std/active rate；temporal smoke 中 nonzero flag active rate 为 1.0、future-return risk active rate 0.95，说明该短 rollout 标签几乎全正，不能继续只看 aux loss。
- [x] 完成 Stage 4 simple aux target distribution audit：同一 frozen actor 口径下，`metadata`、`return_risk`、`metadata_return_risk` 和 `temporal_return_risk` 均出现全 active 或近全 active 维度；aux loss 低不代表 target 有效，simple aux target family 暂不扩大。
- [x] 完成 Stage 4 event-conditioned critic aux target smoke：`Transition.action_metadata` 记录 selected action 事件，`--critic-risk-aux-target-mode=event_risk` 输出 negative reward / selected penalty / traffic action 三维 target；1-update seed702 frozen actor smoke 的 active rate 为 0.75 / 0.15 / 0.35，`tests/test_models.py` 34 passed。
- [x] 完成 Stage 4 event-risk 10-update pilot：frozen eval/drift 小门干净，但 10-update seed702 default/mission/unseen return 为 -55.0/-55.0/-45.0，safety 0，traffic-control 0.2，selected intent entropy 约 1.30-1.32；判定 performance No-Go。
- [x] 完成 Stage 4 critic-aux policy-gap 与 frozen-policy 隔离诊断：return-risk、temporal-return 与 event-risk 相比 no-aux 均出现 `intent_changed_rate=1.0` 的 broad role/intent rotation；`event_risk + graph_policy_loss_coef=0.0` 证明 actor path 可零漂移，但冻结的是初始化 actor，default/mission/unseen 为 -30.0/-2.5/-42.5，只能作为 provenance 诊断。
- [x] 完成 Stage 4 fixed-trained-actor event-risk isolation：新增 `--init-checkpoint` 从 no-aux confirm checkpoint 加载 51/51 policy tensors，`graph_policy_loss_coef=0.0` 下 actor_heads/shared_actor_encoder drift 为 0；default/mission/unseen 复现 no-aux 0.0/0.0/-2.5，说明 event-risk aux 在 actor 固定时无害，但没有新增 value/return Go。
- [x] 完成 fixed-trained-actor value diagnostic 与 calibration slice audit：同一 no-aux behavior policy 下 fixed_event overall MAE/RMSE 为 0.806/0.874，差于 noaux 0.603/0.626；但 unseen `target_neg_lt_1` strict nonzero slice 90 rows 上 MAE/RMSE 为 0.0557/0.0637，优于 noaux 0.2353/0.2393。判定为窄 value-calibration clue，不是 Stage 4 Go。
- [x] 完成 nonzero-weight value objective 诊断：新增默认关闭的 `--graph-value-nonzero-target-weight`；fixed actor + weight 3.0 保持 actor drift 0 且 eval 0.0/0.0/-2.5，但 valuew3 overall MAE/RMSE 为 0.855/0.921，差于 noaux 与 fixed_event；unseen `target_neg_lt_1` slice 仍改善但弱于 fixed_event，判定 scalar value weighting No-Go。
- [ ] 继续 Stage 4 validation：不要直接放权 top10 policy-candidate selector、broader profile family、active action-switch selector、context-only exact transition、coarse relation-state context、entity-state bucket、新 mixed positive transition、helpful-run-label mixed profile、return-risk aux target、temporal-return aux target、metadata-return-risk aux target、event-risk aux target、policy/checkpoint source-local exact clue、zero-return value calibration、fixed_event 的窄 nonzero slice、nonzero-weight scalar value objective、target distribution 全正类的 aux label、exact-transition alias、初始化 frozen-policy return 或 fixed-trained-actor no-op return。下一步优先寻找更直接的 critic objective 诊断、balanced/off-policy event target、带整体误差约束的 slice-aware value objective，或真实跨 checkpoint positive source；跨 holdout/checkpoint clean-positive evidence 出现前，不启动 learned replacement-cost gate 或 Stage 6 selective actor integration。

## M14 Hetero Evidence-Gated Graph-HMARL 任务

- [x] 制定 M14 evidence-gated overlay 阶段计划：先离线 evidence dataset，再 harmful suppressor / target-only single-intervention，最后才考虑 tiny closed-loop。
- [x] 实现 `scripts/build_m14_evidence_dataset.py`，统一已有 M13 outcome/context CSV 为 `m14_evidence_rows.csv`、summary、gate candidates 和 audit。
- [x] 完成 M14-0 initial smoke：`runs/m14_evidence_dataset_seed702_initial` 合并 2332 rows，helpful/harmful/neutral 为 22/322/1988，gate candidates A=0、B=0、C=10。
- [x] 执行 M14-2 harmful-risk suppressor 离线分析：`runs/m14_harmful_risk_suppressor_seed702_initial` 显示 `action_type_target_role` / `action_type_transition` 可抓到 131/322 harmful，且 helpful/neutral suppressed 为 0。
- [x] 人工复核 `Monitor->Restore` 高精度 harmful signature：131/131 rows 全部来自 active-action-switch、blue_agent_0、rank_1、restricted_zone_a_subnet，判定为 candidate-construction hazard，不接入 runtime。
- [x] 扩展 M14 evidence dataset 到 policy/checkpoint label 与 relation replacement single-intervention rows：`runs/m14_evidence_dataset_seed702_expanded_m14_1` 为 2358 rows，helpful/harmful/neutral 22/324/2012，gate candidates 仍为 A=0、B=0、C=10。
- [x] 完成 M14-3 positive-gate profile audit：`runs/m14_positive_gate_profile_audit_seed702_expanded_m14_3` 中 helpful-bearing profiles 31，C=12、D=19，A/B promotable profiles=0，A/B target-only selector profiles=0。
- [x] 完成 M14-4 evidence source inventory：`runs/m14_evidence_source_inventory_seed702_m14_4` 扫描 43 个候选 CSV，clean helpful candidate files=0，确认现有 runs 不解锁 A/B gate。
- [x] 用扩展 evidence 重跑 harmful suppressor：`runs/m14_harmful_risk_suppressor_seed702_expanded_m14_1` 仍显示 broad family 过宽，`Monitor->Restore` strict signature 仍全部来自 `hetero702_active`。
- [x] M14 当前已收敛为 offline diagnostic/safety audit；除非出现新的非 artifact A/B evidence source，否则禁止 single-intervention、closed-loop、训练、Stage 6 actor 集成和 leaderboard 协议。

## 论文主线收敛任务

- [x] 新增 `docs/00_project_management/final_stage_execution_audit.md`，审计 M8 封存、M9 LRR、M9 hetero、M10 Router v2、M11 relation_safe、M12 relation_action_credit 的执行证据。
- [x] 将 M9-M12 的最终角色同步到论文大纲、创新点表述、路线图和决策日志。
- [x] 明确下一步进入论文写作和图表整理，不继续对 M9-M12 既有模块做增量修补。

## M8 Official-Style Eval / KEEP 复现任务

- [x] 完成 M8 dynamic 1x500 smoke：`runs/m8_official_style_smoke_1x500_dynamic_seed702_eval5001`，invalid/critical 为 0。
- [x] 完成 M8 dynamic 5x500 pilot：`runs/m8_official_style_pilot_5x500_dynamic_seed702_eval5001`，invalid/critical 为 0，估算 100x500 约半小时。
- [x] 完成 M8 dynamic 100x500 official-style eval：`runs/m8_official_style_100x500_dynamic_seed702_eval5001`，mean return -33531.05，invalid max 0，critical max 0。
- [x] 克隆 KEEP 到隔离目录并做依赖审计：`/home/waylandlee/research-proposal/external_baselines/keep_cage4_submission`。
- [x] 完成 KEEP import smoke：`CybORG` v4.0 从 `/home/waylandlee/cc4` 加载，5 个 KEEP agents/weights 加载成功。
- [x] 完成 KEEP 2x500 runtime smoke：mean -271.5，std 84.1457。
- [x] 完成 KEEP 5x500 pilot：mean -174.6，std 58.7988，允许进入 100x500。
- [x] 完成 KEEP 100x500 official-style reproduction：mean -195.1，std 65.2865，耗时 0:25:47.827159。
- [x] 论文主表整理时显式标注 M8 与 KEEP 的 reward aggregation / metric definition，并完成 M15-0 evaluator alignment 产物。


## CCF-B+ 投稿与 M15 新主线任务

- [x] 完成 CCF-B+ 投稿定位评估：当前 M8 不宜继续小修作为最终性能主线，M8/M14 转为诊断与负结果资产。
- [x] 新增 `docs/06_writing/ccf_b_plus_submission_assessment.md`，记录 CCF-B+ 风险、M8/KEEP/M14 证据、路线选择与 M15 阶段计划。
- [x] 在 `decision_log.md` 记录 D116：面向 CCF-B+ 启动 M15 新主线预研。
- [x] 冻结 M8/M14 表述，不再将 M14 C 级 clue 强行推进 runtime 或训练。
- [x] 设计 M15 `Heuristic-Informed Structured Graph-Action PPO` 原型方案，主入口见 `m15_full_redesign_blueprint.md`。
- [x] M15 只允许按 smoke/tiny -> 5 x 500 -> 20 x 500 -> 100 x 500 门控推进；20 x 500 仍远弱于 KEEP 时停止性能型路线。



### M15-2 tiny PPO 当前判定

- [x] `m15_structured_ppo_tiny_1u_2x500_seed1510` 完成 1 update tiny train、checkpoint save/load 和 `2 x 500` eval。
- [x] 工程门控通过：invalid=0，critical block=0，checkpoint reload success。
- [ ] 性能/分布门控 Hold：score 弱于 heuristic-only，策略偏向 Monitor/global，edge head 未被选择；暂不进入 5 x 500。


### M15-2 heuristic-prior tiny gate 判定

- [x] `m15_structured_ppo_tiny_prior3_1u_2x500_seed1511` 完成 heuristic-prior tiny PPO：score `-1477.5`，invalid `0.0`，critical `0.0`。
- [x] 修复上一轮 Monitor/global collapse：selected heads 为 `node=4934, edge=56, global=0`。
- [x] 相比 heuristic-only `-1707.0` 有小幅改善，允许进入 `5 x 500` 小 pilot。
- [ ] 不允许直接进入 `20 x 500` 或 `100 x 500`；必须先通过 5 x 500 的稳定性、安全和动作分布门控。


### M15-2/3 5 x 500 小 pilot 判定

- [x] `m15_structured_ppo_prior3_pilot_1u_5x500_seed1512` 完成 5 x 500 小 pilot：score `-1226.2`，invalid `0.0`，critical `0.0`。
- [x] action head 未 collapse：`node=12333, edge=142, global=0`。
- [x] 允许进入 `20 x 500` 小规模性能判断。
- [ ] 仍不允许直接进入 `100 x 500`；20 x 500 通过后才允许 official-style confirm。


### M15-3 20 x 500 性能门控判定

- [x] `m15_structured_ppo_prior3_perf_1u_20x500_seed1513` 完成 20 x 500：score `-1855.8`，invalid `0.0`，critical `0.0`。
- [x] safety/head distribution 干净：`node=49331, edge=569, global=0`。
- [ ] performance gate 未过：score 弱于 heuristic-only `-1707.0`，5 x 500 正信号不稳定。
- [ ] 禁止进入 `100 x 500`；下一步仅做低成本诊断和 M15-2/3 内修复。


### M15-3 prior-vs-heuristic 诊断判定

- [x] `m15_heuristic_baseline_20x500_seed2513_aligned` 完成与 prior PPO 对齐的 pure heuristic 20 x 500。
- [x] `m15_prior_vs_heuristic_20x500_diagnostic` 确认 prior PPO 与 heuristic 完全一致：mean delta `0.0`，exact score matches `20/20`，action summary mismatches `0`。
- [ ] 当前 `heuristic-prior coef=3.0` 不能写成 PPO 学习贡献；它是 heuristic lock。
- [ ] 禁止进入 `100 x 500`；下一步只做弱 prior / BC warm-start / divergence logging 等低成本修复。


### M15-2/3 weak-prior shadow-divergence 判定

- [x] 新增 evaluation shadow heuristic logging：`heuristic_prior_match_count`、`heuristic_prior_decision_count`、`heuristic_prior_match_rate`、`policy_vs_heuristic_action_divergence_rate`。
- [x] 核心测试通过：`tests/test_m15_structured_policy.py tests/test_m15_heuristic_baseline.py tests/test_action_catalog.py` 为 `12 passed`。
- [x] `m15_structured_ppo_tiny_prior05_1u_2x500_seed1520`：prior 0.5，score `-1356.0`，invalid/critical `0.0/0.0`，match/divergence `1.0/0.0`，判定 heuristic lock。
- [x] `m15_structured_ppo_tiny_prior01_shadow_1u_2x500_seed1524`：prior 0.1，score `-1709.0`，invalid/critical `0.0/0.0`，match/divergence `1.0/0.0`，判定 heuristic lock。
- [x] `m15_structured_ppo_tiny_prior0_shadow_1u_2x500_seed1523`：prior 0.0，score `-8134.0`，invalid/critical `0.0/0.0`，match/divergence `0.0371/0.9629`，selected heads `edge=4750,node=240`，判定 bad divergence / edge collapse。
- [ ] 不继续扫 prior 系数；下一步优先 BC warm-start 或 critic/initialization 修复的 `2 x 500` tiny gate，仍禁止 `5/20/100 x 500` 扩大运行。


### M15-2/3 BC warm-start no-prior 判定

- [x] 新增默认关闭的 BC warm-start 入口：`--bc-warmstart-steps`、`--bc-warmstart-epochs`、`--bc-lr`；默认 M15 PPO 行为不变。
- [x] 核心测试通过：`tests/test_m15_structured_policy.py tests/test_m15_heuristic_baseline.py tests/test_action_catalog.py` 为 `13 passed`。
- [x] `m15_structured_ppo_bc20e5_prior0_1u_2x500_seed1530`：score `-7265.0`，invalid/critical `0.0/0.0`，match/divergence `0.0345/0.9655`，selected heads `node=2776,edge=2214`，判定 edge-heavy bad divergence。
- [x] `m15_structured_ppo_bc100e20_prior0_1u_2x500_seed1531`：score `-9301.5`，invalid/critical `0.0/0.0`，match/divergence `0.0423/0.9577`，selected heads `node=4990`，action `Analyse=4990`，判定 Analyse collapse。
- [ ] exact-action BC warm-start No-Go；不要继续堆 BC epoch。下一步若继续 M15，只允许 head/action-type 分层 BC、top-k/label-smoothed BC 或最小 heuristic-state/context feature 的 `2 x 500` tiny gate；仍禁止 `5/20/100 x 500`。


### M15-2/3 action-type soft BC 判定

- [x] 新增 `--bc-target-mode action_type`，将 BC target 从 exact heuristic candidate 放宽为同 action type 候选集合；默认仍为 `exact_action`。
- [x] 核心测试通过：`tests/test_m15_structured_policy.py tests/test_m15_heuristic_baseline.py tests/test_action_catalog.py` 为 `15 passed`。
- [x] `m15_structured_ppo_bc_actiontype100e20_prior0_1u_2x500_seed1532`：score `-7710.0`，invalid/critical `0.0/0.0`，match/divergence `0.0459/0.9541`，selected heads `node=4990`，action `Analyse=4990`，判定 Analyse collapse。
- [ ] action-type soft BC No-Go；不继续只改 BC target mode。下一步若继续 M15，只允许最小 heuristic-state/context feature 或显式 head/action-type auxiliary head 的 `2 x 500` tiny gate；仍禁止 `5/20/100 x 500`。


### M15-2/3 action-type auxiliary head 判定

- [x] 新增默认关闭的 action-type auxiliary head：`--bc-action-type-aux-coef` 和 `--action-type-prior-coef`；默认系数为 0，历史运行语义不变。
- [x] 核心测试通过：`tests/test_m15_structured_policy.py tests/test_m15_heuristic_baseline.py tests/test_action_catalog.py` 为 `17 passed`。
- [x] `m15_structured_ppo_actiontype_aux_prior2_1u_2x500_seed1540`：score `-5738.5`，invalid/critical `0.0/0.0`，match/divergence `0.0311/0.9689`，selected heads `node=4990`，action `Analyse=4990`。
- [ ] action-type auxiliary head No-Go；虽然比 action-type soft BC 改善，但仍是全 Analyse collapse。下一步只允许最小 heuristic-state/context feature 的 `2 x 500` tiny gate；若仍 No-Go，应暂停 M15 性能型路线，整理为负结果/边界实验。仍禁止 `5/20/100 x 500`。


### M15-2/3 minimal context-feature 判定

- [x] 新增 candidate context features：host alert、host subnet priority/responsibility、traffic intended/current/critical、traffic repair/block eligibility；不注入 heuristic 最终动作。
- [x] 核心测试通过：`tests/test_m15_structured_policy.py tests/test_m15_heuristic_baseline.py tests/test_action_catalog.py` 为 `18 passed`。
- [x] `m15_structured_ppo_context_actiontype_aux_1u_2x500_seed1550`：score `-6915.0`，invalid/critical `0.0/0.0`，match/divergence `0.0423/0.9577`，selected heads `node=4990`，action `Analyse=4990`。
- [ ] minimal context feature No-Go；M15-2/3 低成本修复已连续 No-Go。暂停 M15 性能型路线，禁止 `5/20/100 x 500`；下一步整理为结构化动作 PPO 重构的负结果/边界实验，除非另起新的 policy/training objective 重建。


### M15 final boundary 判定

- [x] 新增 `docs/04_experiments/m15_final_boundary_report.md`，汇总 M15-0 到 M15-3 的通过项、No-Go 项、失败机制、论文可用表述和禁止事项。
- [x] 在 `decision_log.md` 记录 D119：M15 性能型路线暂停，转为 structured graph-action PPO 边界/负结果。
- [x] 明确 M15 不进入 `5 x 500`、`20 x 500` 或 `100 x 500 official-style confirm`。
- [ ] 后续不再小修当前 M15 candidate scorer；若继续算法创新，必须另起新的 policy/training objective 重建。

## M15 Structured Graph-PPO 新主线任务

- [x] 制定 `docs/04_experiments/m15_structured_graph_ppo_research_plan.md`，明确 M15 的研究问题、架构草案、阶段门控和 Stop 条件。
- [x] 在 `decision_log.md` 记录 D117：M15 采用 structured graph-action PPO，而不是 M8 小修或 M14 runtime 化。
- [x] M15-0：冻结 M8/M14，补齐 M8/KEEP/M15 reward aggregation 对齐方案。
- [x] M15-1：设计 observation graph builder 与 structured action translator 的最小实现方案。
- [x] M15-1：完成 1 episode x 20 steps action translation smoke，invalid action rate 必须为 0。
- [x] M15-1：完成 graph grounding smoke，验证 node/edge candidates 能映射到 operational graph nodes/edges。
- [x] M15-2：完成 tiny PPO train + 2 x 500 eval，小门通过前不启动 5 x 500。
- [x] M15-3：完成 20 x 500 小规模性能判断；结果 performance Hold/No-Go，禁止进入 100 x 500。
- [ ] M15-4：只有 M15-3 通过后，才允许 100 x 500 official-style。




### M15-1 baseline smoke 补充记录

- [x] 新增 `M15HeuristicBaseline`、`scripts/smoke_m15_baselines.py` 与 `tests/test_m15_heuristic_baseline.py`。
- [x] `random-valid 1 x 500`：`m15_random_valid_baseline_smoke_1x500_seed1503`，invalid=0，node/edge grounding=1.0。
- [x] `heuristic-only 1 x 500`：`m15_heuristic_baseline_smoke_1x500_seed1504`，invalid=0，node/edge grounding=1.0。
- [ ] M15-2：下一步仅允许 tiny PPO train + `2 x 500` eval；不允许直接进入 5/20/100 x 500。

## M15 全面重构任务

- [x] 新增 `docs/04_experiments/m15_full_redesign_blueprint.md`，将 M15 重新定义为 Heuristic-Informed Structured Graph-Action PPO。
- [x] 更新 `docs/04_experiments/m15_structured_graph_ppo_research_plan.md`，标注 full redesign blueprint 为 M15 新主入口。
- [x] 在 `decision_log.md` 记录 D118：M15 不再小修 M8，而是重建控制核心。
- [x] M15-0：制定 evaluator alignment spec，输出 `sum_agent_return`、`mean_agent_return`、`step_mean_reward_score`。
- [x] M15-1：设计 operational graph state schema，优先 host/subnet/traffic policy/mission phase，不引入复杂 hetero actor。
- [x] M15-1：设计 valid structured action enumerator，覆盖 node-level、edge-level、global/no-target actions。
- [ ] M15-1：实现 strong heuristic baseline spec，至少包含 valid host awareness、round-robin Analyse、Restore/Remove reactive policy 和 traffic policy prior。
- [ ] M15-1：完成 random-valid 与 heuristic-only 1 x 500 smoke，invalid action rate 必须为 0。
- [x] M15-2：smoke 全通过后才允许 tiny PPO；tiny PPO 通过后允许 5 x 500 小 pilot，但 20/100 x 500 仍需后续门控。
- [ ] M15-3：20 x 500 未显著缩小与 KEEP 差距时，停止性能型路线。
