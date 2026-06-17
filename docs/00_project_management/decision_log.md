## D170: C4 low-intervention factorized selector is No-Go; do not launch 5-seed confirm

- Date: 2026-06-17
- Background: D169 showed naive candidate-first action factorization over-intervenes. C4 tested whether rank/score/role/transition/cooldown/timing gates could turn the same candidate-slate signal into a low-intervention, paper-cleaner controller.
- Decision: record C4 as completed No-Go and do not run 5-seed confirmation for the current low-intervention selector variants. Keep S4-C1/C3 as the paper-usable S4 mainline, explicitly described as a fair rule-proposal hybrid/controller with override rate reported.
- Evidence: small matrix `4 variants x 3 scenarios x 1 x 500` completed with failure rows `0`. Gate required mean score `> -6129.7`, selector `<0.35`, final RR `<=0.45`, Restore `<=0.15`, invalid/critical `0.000/0.000`. Baseline was `-6612.3`; C4 rank-margin reached `-7542.0` with selector `0.054`; restore-timing was a no-op at `-6612.3`; hybrid-mimic reached `-7429.7` with selector `0.110`. All were safety-clean but score-failing.
- Impact: candidate RR availability plus low-rate gates still does not produce a usable controller. Future factorized-action work should move into train-time architecture (`action_type + target_entity` heads) or first collect state-conditioned positive/negative intervention labels; current C4 should remain a diagnostic appendix/negative result, not a main result.

## D169: Naive action factorization is useful diagnostic evidence, but not the S4 main controller

- Date: 2026-06-17
- Background: after S4-C3, the open question was whether the M8 dynamic Graph-HMARL candidate slate already contained enough `Remove/Restore` options for a simple `action type + target entity` selector to replace the fair rule-proposal controller.
- Decision: keep the action factorization result as mechanism evidence and future architecture motivation, but do not promote the naive `candidate_rr_first` selector as the next S4 mainline. The paper-usable S4 mainline remains the disclosed fair hybrid/controller (`rule_always_rm` S4-C1/C3), with override rate reported.
- Evidence: Stage 1 refreshed diagnostics show original M8 selected RR `0.200`, C3 pre-hybrid selected RR `0.200`, C3 final RR `0.331`, C3 Restore `0.084`, and C3 hybrid override `0.152`. Stage 3 small matrix shows baseline top5 mean score `-6612.3`; `rr_nonrr` score `-8034.7` with selector `0.790`; `rr_all` score `-6129.7` with selector `0.924`; Restore-only score `-8193.3` with selector `0.422`. All keep invalid/critical block `0.000/0.000`.
- Impact: candidate availability is not enough. The controller needs timing/state conditioning and low intervention, or the model needs a train-time factorized action architecture. Claims should say that entity/action factorization explains the failure mode and motivates future work; it should not replace the fair hybrid/controller evidence table.

## D168: S4-C3 official-style default 100x500 confirms the fair hybrid/controller signal, but remains non-KEEP and non-pure-policy

- Date: 2026-06-08
- Background: D167 kept S4-C1 as the strongest fair hybrid/controller evidence and allowed S4-C3 as a larger official-style follow-up for the frozen `rule_always_rm` variant.
- Decision: record S4-C3 as completed default-only official-style confirmation. It supports the claim that the disclosed fair rule-proposal hybrid/controller can shrink the M8-S4 reward gap while preserving safety, but it does not change the claim boundary: no KEEP-level claim, no pure learned-policy SOTA claim, and no hidden/unfair information use.
- Evidence: `100 x 500` default_eval with eval seed group `5001` reaches mean step score `-2321.03`, delta vs M8 S4-E1 `+4433.2`, delta vs S4-R1 pure rule `+689.2`, gap to KEEP strict `-2125.9`, override rate `0.152` (`37944/249500`), Restore/traffic-control `0.084/0.170`, invalid/critical block `0.000/0.000`.
- Impact: S4-C3 strengthens the larger-scale default-eval evidence for the fair hybrid/controller route. Future work should either freeze this variant for mission/unseen official-style confirmation or design a new low-override target/timing filter; all future claims must continue reporting override rate and fair-boundary assumptions.

## D167: S4-C2 low-override selected-type sweep does not beat S4-C1

- Date: 2026-06-04
- Background: after D166, S4-C2 searched for a paper-friendlier fair hybrid variant with lower override rate and reward close to S4-C1.
- Decision: do not promote S4-C2 as the new strongest result. Keep S4-C1 `rule_always_rm` multi-seed confirmation as the strongest fair hybrid/controller evidence. Keep S4-C2 as override-performance tradeoff evidence, and move the next step to S4-C3 official-style larger evaluation or reward-driver guided target/timing filters.
- Evidence: best S4-C2 selected-type variant `s4_c2_sel_sma_allow_deploy_remove` reaches overall `-2929.3` with override `0.133`, weaker than S4-C1 mean `-2175.0` and only slightly stronger than S4-R1 pure rule `-3010.2`. Lowest-override `s4_c2_sel_sm` reaches override `0.045` but only `-4243.0`. All S4-C2 rows keep invalid/critical block `0.000/0.000`.
- Impact: lower override is cleaner for disclosure, but currently loses too much reward. Future performance claims must still report override rate and stay within fair hybrid/controller boundaries.

## D166：S4-C1 确认 rule_always_rm 的 fair hybrid reward-gap reduction，但仍非 KEEP-level / 非纯 policy

- 日期：2026-06-04
- 背景：D165 选择 `rule_always_rm` 进入 S4-C1；S4-C1 固定变体，不再调参，运行 5 个 eval seed groups 的 strict-aligned confirmation。
- 决策：将 S4-C1 `rule_always_rm` 固定为当前最强 fair hybrid/controller evidence；允许进入 S4-C2 low-override 或 official-style larger evaluation，但论文 claim 必须限定为 reward-gap reduction / fair fixed-topology hybrid controller，禁止写成 KEEP-level、KEEP imitation 或 pure learned-policy SOTA。
- 证据：15-run mean score `-2175.0 ± 881.9`，95% CI `[-2621.3, -1728.7]`；相对 M8 S4-E1 改善 `+4579.2`，相对 S4-R1 pure rule 改善 `+835.2`，但仍与 KEEP strict `-195.1` 相差约 `1979.9`；override rate `0.155 ± 0.017`，95% CI `[0.146, 0.164]`；invalid/critical block `0.000/0.000`。
- 影响：这是一个很有论文价值的诊断/工程贡献：说明 fixed-topology fair proposal 能稳定弥补 policy timing/target-selection 缺陷。但它也清楚暴露 M8 learned policy 仍未解决闭环防御节奏问题。


## D165：S4-R1b rule_always_rm 作为 fair hybrid/controller 进入 S4-C1，禁止写成纯 learned policy

- 日期：2026-06-04
- 背景：S4-T1/S4-T1b 证明 supervised warm-start 不能把 fair rule rhythm 稳定迁移到 policy。S4-R1b 改为 rollout-time proposal gate，并显式统计 override rate。
- 决策：选择 `s4_r1b_rule_always_rm_confirm_2x500` 进入 S4-C1 多 seed/严格口径确认；但论文和文档必须将其定位为 disclosed fair rule-proposal hybrid/controller，而不是 M8 learned policy 或 KEEP imitation。
- 证据：best confirm overall `-2430.2`，相对 M8 S4-E1 `+4324.0`，相对旧 S4-R1 hybrid `+2167.6`，相对 S4-R1 pure rule `+580.0`；default/mission/unseen `-2702.0/-2513.0/-2075.5`；override rate `0.143`（`2137/14970`），Remove/Restore proposal `952/1185`；invalid/critical block `0.000/0.000`。
- 影响：这是目前公平追 KEEP 最强 reward 进展，但仍与 KEEP strict `-195.1` 相差约 `2235` 分；而且 14.3% rule override 使其更适合作为 fixed-topology hybrid/controller 或 upper-bound diagnostic。下一步确认重点是多 seed 稳定性、override-rate confidence、strict evaluator 对齐和是否能找到低 override-rate 近似变体。


## D164：S4-T1b class-weighted warm-start 仍 No-Go，停止扩大纯 BC，转向 rollout-time proposal/hybrid

- 日期：2026-06-04
- 背景：D163 判定 naive supervised warm-start 无法把 fair rule teacher 的 Restore/Remove rhythm 迁移到 M8 policy。S4-T1b 因此加入透明 `recover_restore` class-balance profile，以检查问题是否只是 Monitor/Stabilize 类别过多导致的监督塌缩。
- 决策：停止继续扩大纯 supervised warm-start/BC 路线；下一步改做 S4-R1b rollout-time fair proposal/hybrid sweep 或极小 online rule-guided gate。所有方法仍必须披露 rule trigger、intervention rate 和 fixed-topology prior，且继续禁止 KEEP traces/weights、hidden state、future red action、reward/evaluator 修改。
- 证据：S4-T1b training teacher rollout score `-2021.0`、Restore rate `0.0922`，class weighting 后 eval agent-intent collapse 从 `5.0` 降到 `4.0`、intent-prob entropy 到 `1.536`；但 eval overall 仍为 `-6576.0`，与 S4-T1 naive 完全相同，Restore/traffic-control rate 仍为 `0.000/0.000`。
- 影响：当前瓶颈不是静态 label imbalance，而是闭环 rollout 分布偏移、动作时机和目标选择。论文中可把 S4-T1/S4-T1b 作为 negative evidence，说明 fair rule-guided learning 需要在线/决策时约束，不能宣称已学到 KEEP-like policy。


## D163：S4-T1 naive rule-guided warm-start 判定 No-Go，下一步转向 balanced/non-collapse 或 rollout proposal gate

- 日期：2026-06-04
- 背景：S4-R1 证明 fair `RuleBaseline + Scenario4RuleMediator` 能以 `-3010.2` 的 overall 分数追回大量 M8 reward gap，因此尝试把该非 KEEP teacher 的基础 Restore/Remove rhythm 通过 supervised warm-start 注入 M8 `graph_hmarl` policy。
- 决策：不放大当前 naive BC warm-start。后续若继续追 KEEP，应优先做 balanced/non-collapse rule-guided training 或 rollout-time rule proposal gating；仍禁止 KEEP weights/traces、hidden state、future red action、reward/evaluator 修改和 held-out seed 调参。
- 证据：S4-T1 teacher rollout score `-3124.0`、Restore rate `0.0866`，说明 teacher 本身有有效节奏；但 warm-start eval overall 仅 `-6576.0`，相对 M8 S4-E1 只改善 `+178.2`，且 Restore/traffic-control rate 均为 `0.000`、agent-intent collapse count `5.0`。这明显弱于 S4-R1 hybrid `-4597.8` 和 pure rule `-3010.2`。
- 影响：论文/文档可把 S4-T1 作为 negative diagnostic：fair rule teacher 可提供行为证据，但简单 imitation 会塌缩，不能声称已学到 KEEP-like defense rhythm。下一阶段必须显式处理 action/intent imbalance 和闭环 rollout 分布偏移。


# 技术决策日志

## D162：M8-S4 S4-R1 采用 fair non-KEEP rule-guided 路线作为下一步追 KEEP 证据，不采用 KEEP imitation

- 日期：2026-06-04
- 状态：已采纳
- 背景：S4-D1 发现 M8 S4-E1 的 18 个 run 全部 `Restore rate=0`，reward gap 指向主动修复/清除/服务保持节奏不足。S4-R1 因此实现 fair Scenario4 rhythm baseline、baseline matrix 和 conservative policy-rule hybrid gate。
- 决策：将 `RuleBaseline + Scenario4RuleMediator` 作为当前最强 fair non-KEEP proposal/reference，允许后续做更严格 hybrid sweep 或 train-time rule-guided warm start；继续禁止 KEEP weights、KEEP traces、hidden state、future red action、reward/evaluator 修改和 final seed 调参。若后续使用 rule-guided 学习，论文中必须明确标注为 non-KEEP rule-guided，而非 KEEP-guided。
- 证据：S4-R1 pure rule baseline best overall `-3010.2`，相对 M8 S4-E1 `-6754.2` 改善 `+3744.0`；policy+fair-rule hybrid overall `-4597.8`，改善 `+2156.4`；所有 rows invalid/mission-critical block 均为 `0.0`。但二者仍显著弱于 KEEP reproduced `-195.1`。
- 影响：S4-R1 证明基础防御节奏能追回大量 gap，但也说明 M8 policy 本身的 timing/target selection 仍不足。下一步优先做 hybrid gate sweep 或 train-time prior/warm start，而不是继续添加 evaluation-time topology mask。

## D161：M8-S4 fair KEEP-chasing 转向训练时 prior / rule-RL hybrid，而不是继续堆 evaluation-time mask

- 日期：2026-06-04
- 状态：已采纳
- 背景：为了公平追近 KEEP reward performance，已实现 Scenario4 public-topology mask、role prior、Scenario4 rule mediator 和评估矩阵 runner，并完成 `6 variants x 3 scenarios x 2 episodes x 500 steps` 的 Stage S4-E1 evaluation-only 矩阵。
- 决策：保留 Scenario4 topology hooks 作为公平、可披露的 benchmark-specific prior，但不再把单纯 evaluation-time mask 当作主要性能追赶路线。下一阶段转向：S4-T1 train-time Scenario4 prior、S4-R1 fair rule/RL hybrid baseline、S4-D1 reward-driver diagnostics。继续禁止 KEEP weights、KEEP traces、hidden state、future red action、reward/evaluator 修改和 final seed 调参。
- 证据：S4-E1 中 original/soft/hard mask overall step-score 均为 `-6754.2`；role prior 0.1/0.2 改善 default/mission（`-7304 -> -6418`，`-7152 -> -6504`），但 unseen seed 退化（`-5806.5 -> -7852`）；所有变体 invalid 与 mission-critical block 均为 `0.0`。
- 影响：M8 与 KEEP 的差距主要不是 obvious invalid/critical-block 问题，而是有效防御行为、目标选择和动作时机问题。论文中可以披露 Scenario4 specialization 尝试，但不能把 S4-E1 写成泛化或 KEEP-competitive 结果。




## D160：M16 Stage 39 通过 full-manuscript claim audit，只放行章节级草稿整合检查

- 日期：2026-06-01
- 状态：已采纳
- 背景：D159 已把 M16 residual-label 材料整理成 Discussion、Limitations、Appendix 三个 insertion bundle。进入论文草稿章节整合前，需要扫描完整写作文档集合，确认没有把该离线分支误写成 Main Results、KEEP comparison、official-style evaluation、runtime/training 或 closed-loop improvement 证据。
- 决策：新增 `scripts/analyze_m16_mpbo_stage39_full_manuscript_claim_audit.py` 与 `tests/test_analyze_m16_mpbo_stage39_full_manuscript_claim_audit.py`，只读 Stage 38 summary、section bundles、placement audit 和 `docs/06_writing/*.md`，生成 `runs/m16_stage39_mpbo_full_manuscript_claim_audit/` 与 `docs/06_writing/m16_full_manuscript_claim_audit.md`。最终结果 documents scanned `11`，risky hits `51`，blocker violations `0`，major violations `0`，guarded references `51`，Stage 38 placement violations `0`，`stage39_claim_audit_gate=pass_to_section_level_draft_integration_check_only`，`manuscript_use_gate=section_level_draft_integration_check_only`，`runtime_integration_gate=hold`，`training_gate=hold`，`large_evaluation_gate=hold`。Stage 39 单测为 `8 passed`，Stage 28-39 targeted regression 为 `50 passed`。
- 审计校准：初版关键词扫描曾报告 `11` 个 blocker 和 `1` 个 major violation；复核发现主要是 `Blocked From`、`Must Exclude`、禁止清单和 `filtering`/`training` 子串误报。最终采用上下文窗口和词边界规则，保留 guardrail 命中为受控引用。
- 备选方案：把所有风险词命中都当成违规并删除 guardrail 表；不做全文 claim audit 直接进入草稿；把 Stage 39 pass 解释成可进入主结果、KEEP 对比或 official-style evaluation。上述方案均不采纳：Stage 39 只证明写作边界一致，不证明任何 closed-loop policy improvement。
- 影响：M16 residual-label 分支现在可以进入 section-level draft integration consistency check 和附录/图表排版核查。该分支仍不得作为 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500`、official-style evaluation 或 KEEP baseline comparison 的依据。


## D159：M16 Stage 38 通过 manuscript insertion placement audit，只放行全文 claim audit

- 日期：2026-06-01
- 状态：已采纳
- 背景：D158 已生成附录材料包。进入草稿整合前，需要把插入项按论文章节分组，并确认没有任何 M16 residual-label 材料被放入 Main Results、KEEP comparison 或 official-style evaluation protocol。
- 决策：新增 `scripts/analyze_m16_mpbo_stage38_manuscript_insertion_bundle.py` 与 `tests/test_analyze_m16_mpbo_stage38_manuscript_insertion_bundle.py`，只读 Stage 37 summary、insertion plan、table drafts 和 figure checklist，生成 `runs/m16_stage38_mpbo_manuscript_insertion_bundle/` 与 `docs/06_writing/m16_manuscript_insertion_bundle.md`。结果 bundle rows `3`，audit rows `8`，placement violations `0`，`stage38_insertion_bundle_gate=pass_to_full_manuscript_claim_audit_only`，`manuscript_use_gate=full_manuscript_claim_audit_only`，`runtime_integration_gate=hold`，`training_gate=hold`，`large_evaluation_gate=hold`。Stage 38 单测为 `5 passed`，Stage 28-38 targeted regression 为 `42 passed`。
- 备选方案：直接进入论文草稿而不做 placement audit；允许 M16 residual-label 表格进入 Main Results；把 Appendix bundle 与 KEEP comparison 合并。上述方案均不采纳：Stage 38 明确 M16 residual-label 分支只能作为 Discussion、Limitations 和 Appendix 材料。
- 影响：M16 residual-label 分支现在具备按章节分组的插入包，可以进入 full manuscript claim audit 和 section-level draft integration consistency check。该分支仍不得作为 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500`、official-style evaluation 或 KEEP baseline comparison 的依据。


## D158：M16 Stage 37 生成附录材料包，继续禁止主结果和基线对比使用

- 日期：2026-06-01
- 状态：已采纳
- 背景：D157 已通过 claim consistency scan，允许 M16 residual-label 材料进入草稿整合。为了防止草稿阶段把离线证据误放进主性能表或 KEEP 对比，需要先生成明确的附录表格草稿、图示 checklist 和插入清单。
- 决策：新增 `scripts/analyze_m16_mpbo_stage37_appendix_material_pack.py` 与 `tests/test_analyze_m16_mpbo_stage37_appendix_material_pack.py`，只读 Stage 36 summary 与 Stage 35 paragraph/table/figure CSV，生成 `runs/m16_stage37_mpbo_appendix_material_pack/` 与 `docs/06_writing/m16_appendix_material_pack.md`。结果 table draft rows `2`，figure checklist rows `1`，insertion plan rows `8`，`stage37_appendix_pack_gate=pass_to_appendix_material_integration_only`，`manuscript_use_gate=appendix_material_only`，`runtime_integration_gate=hold`，`training_gate=hold`，`large_evaluation_gate=hold`。Stage 37 单测为 `4 passed`，Stage 28-37 targeted regression 为 `37 passed`。
- 备选方案：直接把 Stage 35 段落和表格自由插入草稿；把 residual diagnostics 表放进 Main Results；把 evidence-gate flow 画成算法架构性能提升路径。上述方案均不采纳：Stage 37 的插入计划明确 blocked from Main Results、KEEP comparison 和 official-style evaluation protocol。
- 影响：M16 residual-label 分支现在可以作为附录和限制章节材料进入论文草稿准备。该分支仍不得作为 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500`、official-style evaluation 或 KEEP baseline comparison 的依据。


## D157：M16 Stage 36 通过 claim consistency scan，只放行草稿整合

- 日期：2026-06-01
- 状态：已采纳
- 背景：D156 已把 M16 residual-label 分支整理成段落/表格/图示写作包。进入论文草稿整合前，需要确认现有写作文档没有把该分支误写成 closed-loop reward improvement、calibrated runtime predictor、KEEP/leaderboard 优越性或 official-style evaluation 替代证据。
- 决策：新增 `scripts/analyze_m16_mpbo_stage36_claim_consistency_scan.py` 与 `tests/test_analyze_m16_mpbo_stage36_claim_consistency_scan.py`，只读 Stage 35 summary/checklist 与 6 个写作文档。结果 documents scanned `6`，phrase hits `12`，blocker violations `0`，major violations `0`，guarded references `12`，`stage36_claim_scan_gate=pass_to_manuscript_draft_integration_only`，`manuscript_use_gate=draft_integration_only`，`runtime_integration_gate=hold`，`training_gate=hold`，`large_evaluation_gate=hold`。Stage 36 单测为 `4 passed`，Stage 28-36 targeted regression 为 `33 passed`。
- 备选方案：不做一致性扫描就进入草稿；把 checklist 风险短语全部当作违规并删除 guardrail 表；把 scan pass 解释成可进入主结果或 KEEP comparison。上述方案均不采纳：Stage 36 只证明当前写作材料的 claim 边界一致，不证明任何 closed-loop policy improvement。
- 影响：M16 residual-label 分支现在可以进入论文草稿整合和附录表格/图示准备，但只能作为 Discussion、Limitations 或 Appendix 的离线边界材料。该分支仍不得作为 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500`、official-style evaluation 或 KEEP baseline comparison 的依据。


## D156：M16 Stage 35 固化论文段落/表格包，residual-label 分支仍只作写作边界材料

- 日期：2026-06-01
- 状态：已采纳
- 背景：D155 已把 M16 residual-label 分支固定到 Discussion、Limitations 或 Appendix。下一步需要把这些章节位置转换为论文可直接使用的段落草稿、附录表格规格、图示建议和 claim checklist，同时继续防止它被误写成主性能结果或 KEEP 对比。
- 决策：新增 `scripts/analyze_m16_mpbo_stage35_paragraph_pack.py` 与 `tests/test_analyze_m16_mpbo_stage35_paragraph_pack.py`，只读 Stage 34 summary、section pack CSV 和 guardrails CSV，生成 `runs/m16_stage35_mpbo_paragraph_table_pack/` 与 `docs/06_writing/m16_paragraph_table_pack.md`。结果 paragraph rows `5`，table rows `2`，figure rows `1`，checklist rows `5`，`stage35_paragraph_pack_gate=pass_to_manuscript_paragraph_table_pack_only`，`manuscript_use_gate=paragraph_table_pack_only`，`runtime_integration_gate=hold`，`training_gate=hold`，`large_evaluation_gate=hold`。Stage 35 单测为 `4 passed`，Stage 28-35 targeted regression 为 `29 passed`。
- 备选方案：直接把 Stage 34 safe sentences 手工写入论文；把 residual-label diagnostics 做成 Main Results 表；把 Stage 28-31 指标与 KEEP baseline 同表比较；把 evidence-gate 图画成算法性能提升路径。上述方案均不采纳：Stage 35 明确这些材料只可作为 Discussion、Limitations 或 Appendix 的写作包，不能构成 closed-loop performance claim。
- 影响：M16 residual-label 分支现在有完整写作入口：`docs/06_writing/m16_paragraph_table_pack.md`。后续论文可直接引用其中的 5 段 safe paragraphs、2 个 appendix/limitation table specs、1 个 evidence-gate figure spec 和 5 条 blocker/major checklist；该分支仍不得作为 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500`、official-style evaluation 或 KEEP baseline comparison 的依据。


## D155：M16 Stage 34 固化论文章节放置，residual-label 分支不进入主结果

- 日期：2026-06-01
- 状态：已采纳
- 背景：D154 已固化 M16 claim-evidence pack，但论文写作还需要明确这些 claim 应放在哪些章节，避免在主结果、KEEP 对比或 official-style evaluation 叙事中误用 residual-label 分支。
- 决策：新增 `scripts/analyze_m16_mpbo_stage34_section_pack.py` 与 `tests/test_analyze_m16_mpbo_stage34_section_pack.py`，只读 Stage 33 summary、supported claims CSV 和 prohibited claims CSV，生成 `runs/m16_stage34_mpbo_manuscript_section_pack/` 与 `docs/06_writing/m16_manuscript_section_pack.md`。结果 section rows `5`，guardrail rows `5`，`stage34_section_pack_gate=pass_to_manuscript_section_planning_only`，`manuscript_use_gate=section_planning_only`，`runtime_integration_gate=hold`，`training_gate=hold`。Stage 33-34 targeted regression 为 `6 passed`。
- 备选方案：把 M16 residual-label diagnostics 放入 Main Results；把 source-local counterfactual flips 放入 KEEP comparison；把 Stage 31 calibration hold 写成方法可训练但暂未训练；把 Stage 28-32 写成 official-style protocol 的一部分。上述方案均不采纳：Stage 34 明确该分支只能放入 Discussion、Limitations 或 Appendix。
- 影响：M16 residual-label 分支的论文位置已经固定。后续写作可使用 `docs/06_writing/m16_manuscript_section_pack.md` 中的 safe sentences 与 guardrails；该分支仍不得作为 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500`、official-style evaluation 或 KEEP baseline comparison 的依据。


## D154：M16 Stage 33 固化 claim-evidence pack，论文写作只能使用离线边界表述

- 日期：2026-06-01
- 状态：已采纳
- 背景：D153 已将 M16 residual label 分支收敛为论文离线证据资产。为了防止后续论文写作把 Stage 28-32 的 offline diagnostics 误写成 closed-loop performance、KEEP 对比或 official-style evaluation，需要进一步把可写 claim、禁止 claim 和 required qualification 固化为 claim-evidence pack。
- 决策：新增 `scripts/analyze_m16_mpbo_stage33_claim_pack.py` 与 `tests/test_analyze_m16_mpbo_stage33_claim_pack.py`，只读 `runs/m16_stage32_mpbo_residual_report_spec/` 的 summary/table，生成 `runs/m16_stage33_mpbo_claim_evidence_pack/` 与 `docs/06_writing/m16_claim_evidence_pack.md`。结果 dataset rows `1075`，positive/negative `385/690`，pooled residual flip rows `45`，supported claims `5`，prohibited claims `5`，`stage33_claim_pack_gate=pass_to_manuscript_claim_evidence_pack_only`，`manuscript_use_gate=claim_evidence_pack_only`，`runtime_integration_gate=hold`，`training_gate=hold`。Stage 32-33 targeted regression 为 `7 passed`。
- 备选方案：直接在论文中自由表述 Stage 28-32；把 residual label 写入主性能表；把 Stage 31 calibration hold 弱化为“可训练但待优化”；把 Stage 29 的 source-local flips 写成跨 source 泛化。上述方案均不采纳：Stage 33 明确禁止 closed-loop reward improvement、calibrated predictor、official-style evaluation 替代证据、KEEP/leaderboard 优越性和跨所有 source 泛化这五类 claim。
- 影响：M16 residual label 分支现在有正式写作入口：`docs/06_writing/m16_claim_evidence_pack.md`。后续论文只能把该分支用于 method/objective design、diagnostic result、limitation 和 future-work discussion；不得作为 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 或 official-style evaluation 的依据。


## D153：M16 Stage 32 将 residual label 收敛为论文证据表，继续禁止 runtime/training

- 日期：2026-06-01
- 状态：已采纳
- 背景：D152 判定 Stage 31 residual label 不能作为可靠校准模型，只能作为离线报告资产。下一步需要把 Stage 28-31 的证据链整理成可审计的 manuscript evidence table，并防止后续写作或实验把该离线 label 误读为训练 Go。
- 决策：新增 `scripts/analyze_m16_mpbo_stage32_report_spec.py` 与 `tests/test_analyze_m16_mpbo_stage32_report_spec.py`，只读 Stage 28-31 summary/CSV 与 Stage 30 frozen residual dataset，生成 `runs/m16_stage32_mpbo_residual_report_spec/` 和 `docs/04_experiments/m16_residual_label_report_spec.md`。结果 dataset rows `1075`，positive/negative `385/690`，pooled residual flip rows `45`，`stage28_residual_gate=pass_to_tiny_counterfactual_consistency_for_selected_candidates`，`stage29_counterfactual_gate=pass_to_residual_label_specification`，`stage30_label_spec_gate=pass_to_residual_label_dataset_freeze`，`stage31_calibration_gate=hold_calibration_not_reliable`，`stage32_report_gate=pass_to_manuscript_evidence_table_only`，`manuscript_use_gate=offline_explanatory_evidence_only`。Stage 28-32 targeted regression 为 `19 passed`。
- 备选方案：把 Stage 32 写成 calibrated report；把 Stage 30 frozen label 用作 runtime auxiliary target；把 Stage 29 source rows 与 pooled row 重复相加后报告 `90` flips；用 Stage 28-32 代替 official-style evaluation。上述方案均不采纳：Stage 31 已明确 calibration hold，Stage 29 的权威 pooled flips 是 `45`，且整条证据链没有任何 closed-loop performance 证据。
- 影响：M16 residual label 分支当前正式收敛为论文离线证据资产。它可以支持 residual-label method definition、failure-boundary discussion 和 negative calibration result，但不能支持 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 或 official-style evaluation。下一步只能做论文材料整理、机制边界写作，或设计新的低成本离线 gate。


## D152：M16 Stage 31 residual label 不能作为可靠校准模型，只保留为离线报告资产

- 日期：2026-06-01
- 状态：已采纳
- 背景：D151 冻结了 `reward_neutral_future5_safe_residual` 离线 label specification。下一步允许的工作只能是 offline calibration preflight 或 dataset/report specification，不能训练 runtime head。
- 决策：新增 `scripts/analyze_m16_mpbo_stage31_calibration.py` 与 `tests/test_analyze_m16_mpbo_stage31_calibration.py`。对 Stage 30 frozen dataset 做 leave-seed calibration 审计，比较 majority、allowed context、targetkind、agent-only、forbidden option/reason 和 forbidden full pre-action feature sets。结果 dataset rows `1075`，positive/negative `385/690`，mean majority AUROC/Brier `0.5/0.2313`，mean allowed AUROC/Brier/ECE/score gap `0.5973/0.2369/0.1396/0.0558`，best allowed AUROC/Brier/ECE `0.7377/0.2143/0.2103`，best forbidden AUROC `0.7342`。最终 `stage31_calibration_gate=hold_calibration_not_reliable`，原因 `weak_allowed_auroc`。Targeted regression 为 `69 passed, 1 warning`。
- 备选方案：因为 best allowed AUROC 达到 `0.7377` 就冻结 calibrator；使用 forbidden full pre-action 特征做 calibrated head；直接把 residual labels 用作 auxiliary head 训练；进入 runtime integration。上述方案均不采纳：跨 seed mean AUROC 只有 `0.5973`，Brier 弱于 majority baseline，且 best ECE `0.2103` 不适合作为可靠概率。
- 影响：M16 residual label 现在应定位为可解释离线 evidence/report 资产，而不是 calibrated probability model 或 training target。下一步只允许整理 dataset/report specification、正负例解释表、论文 evidence table 和方法定义；继续禁止 runtime auxiliary head、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 和 official-style evaluation。


## D151：M16 Stage 30 冻结 `reward_neutral_future5_safe_residual` 离线 label specification

- 日期：2026-06-01
- 状态：已采纳
- 背景：D150 允许进入 residual label specification 阶段。该阶段必须把 label 输入、禁用字段、正负样本规则、coverage 和 leakage/heldout 审计写清楚，避免把 Stage 28-29 的 residual 信号误用为 runtime reward 或 option/reason shortcut。
- 决策：新增 `scripts/analyze_m16_mpbo_stage30_label_spec_audit.py` 与 `tests/test_analyze_m16_mpbo_stage30_label_spec_audit.py`。正式 label definition 为：只使用 `reward_t == 0` rows；`future5_sum >= 0 and future5_bad == 0` 为 positive，否则 negative；禁止把 `selected_option`、`selected_action_type`、`evidence_reason`、delta labels、future1/future20 字段作为 label 输入。existing logs 审计得到 raw rows `1485`，dataset rows `1075`，positive/negative `385/690`，positive run labels `3`，positive agents `5`，positive targets `56`，top positive profile rate `0.1558`。allowed context best F1+ / balanced accuracy 为 `0.7731/0.7181`，forbidden option/reason best F1+ / balanced accuracy 为 `0.7731/0.6983`，未触发近满分 shortcut，`stage30_label_spec_gate=pass_to_residual_label_dataset_freeze`。Targeted regression 为 `65 passed, 1 warning`。
- 备选方案：直接把 residual label 用作 auxiliary head training target；把 future1/future20 或 option/reason 纳入 label 输入；因为 Stage 30 pass 就启动 runtime integration；立即跑 PPO/MAPPO。上述方案均不采纳：Stage 30 只冻结离线 label specification 和 dataset，不证明 runtime utility。
- 影响：M16 MPBO 分支现在有一个可审计的冻结离线 residual label dataset。下一步只能做 offline calibration preflight 或 dataset/report specification，例如阈值稳定性、probability calibration、leave-source reliability、正负例解释表和论文方法定义。继续禁止 runtime auxiliary head、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 和 official-style evaluation。


## D150：M16 Stage 29 residual label 通过 tiny counterfactual preflight，但证据集中于 Stage 10 cap10

- 日期：2026-06-01
- 状态：已采纳
- 背景：D149 放行 `reward_neutral_future5_safe_residual` 进入 tiny counterfactual consistency audit。该 audit 必须证明 residual label 不只是静态日志切分，而会在已有受控 paired/counterfactual 替换中随 future outcome 方向一致变化。
- 决策：新增 `scripts/analyze_m16_mpbo_stage29_counterfactual.py` 与 `tests/test_analyze_m16_mpbo_stage29_counterfactual.py`。复用 Stage 10 cap10 paired、Stage 14 no-alert Monitor paired、Stage 14 remediation cooldown paired 三个 existing paired CSV。结果 pooled rows `1485`，changed rows `674`，reward-neutral changed rows `479`，residual flip rows `45`，positive flips `40`，negative flips `5`，direction consistency rate `1.0`，mean future5 delta on flips `3.6667`，top flip transition `InvestigateHost->MonitorLocal`，`stage29_counterfactual_gate=pass_to_residual_label_specification`。Targeted regression 为 `62 passed, 1 warning`。
- 备选方案：直接把 residual label 接入 runtime auxiliary head；因为 pooled consistency 通过就启动 PPO/MAPPO；忽略 Stage 14 零翻转边界；把 Stage 10 cap10 证据当成闭环性能证据。上述方案均不采纳：Stage 29 是 tiny offline preflight，正证据集中于一个 cap10 paired source，Stage 14 两个严格微反事实均无 residual flip。
- 影响：M16 MPBO 分支可以进入 residual label specification 阶段：把 `reward_neutral_future5_safe_residual` 的定义、输入字段、禁用字段、正负样本规则和预期用途写清楚，并继续做低成本 leakage/coverage/heldout audit。该阶段仍不能训练、不能接入 runtime、不能运行 PPO/MAPPO、不能进入 `2/5/100 x 500` 或 official-style evaluation。


## D149：M16 Stage 28 采用 reward-neutral future5 residual 作为下一步 tiny counterfactual 候选

- 日期：2026-06-01
- 状态：已采纳
- 背景：D148 显示 `mission_safe_nonnegative_window` 未被 pre-action shortcut 近满分解释，但仍与即时 reward 存在明显 contrast。继续推进时必须剥离 reward-only 部分，而不是把 future5 nonnegative 直接当 reward 或 training target。
- 决策：新增 `scripts/analyze_m16_mpbo_stage28_residual.py` 与 `tests/test_analyze_m16_mpbo_stage28_residual.py`。只读 seed1665/1666/1667 delta logs，先筛选 `reward_t=0` 的 reward-neutral rows，再审计 residual candidates。结果 rows `1485`，reward-neutral rows `1075`，candidates `3`，pass candidates `2`，hold candidates `1`，`stage28_residual_gate=pass_to_tiny_counterfactual_consistency_for_selected_candidates`。最有意义的候选是 `reward_neutral_future5_safe_residual`：385 positives / 690 negatives，覆盖 3 positive run labels、5 agents、56 targets，best pre-action F1+ `0.4759`，best balanced accuracy `0.6280`，reward contrast `0.0`。`reward_neutral_future1_safe_residual` 因 1075 positives / 0 negatives 被 hold。Targeted regression 为 `58 passed, 1 warning`。
- 备选方案：继续使用原 `mission_safe_nonnegative_window`；把 reward-neutral future1 当正例目标；直接把 residual label 接入 runtime auxiliary head；启动 PPO/MAPPO 或 `1 x 500` 验证。上述方案均不采纳：原标签仍有 reward-only 问题；future1 没有负例；Stage 28 只证明 residual label 具备离线候选资格，不证明闭环价值。
- 影响：M16 MPBO 分支从 reward-only partial 进入一个更干净的 residual-label 候选阶段。下一步只允许对 `reward_neutral_future5_safe_residual` 做 tiny counterfactual consistency audit，优先复用 existing paired/counterfactual logs，检查受控 action/target 替换是否与 residual label 方向一致。在该 audit 通过前，继续禁止 runtime auxiliary head、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 和 official-style evaluation。


## D148：M16 Gate 24B 未发现强 pre-action shortcut，但 `mission_safe_nonnegative_window` 仍受 reward-only contrast 限制

- 日期：2026-06-01
- 状态：已采纳
- 背景：D147 只放行 `mission_safe_nonnegative_window` 进入 Gate 24B。该 audit 必须回答两个问题：候选是否只是 `option/reason/agent/target` 等 pre-action proxy；以及它是否已经退化为即时 reward 或 future-window reward 标签。
- 决策：新增 `scripts/analyze_m16_mpbo_gate24b_shortcut.py` 与 `tests/test_analyze_m16_mpbo_gate24b_shortcut.py`。只读 seed1665/1666/1667 delta logs，对 `full_pre_action`、`option_reason`、`option_only`、`reason_only`、`agent_targetkind`、`targetkind_only` 做 leave-seed / leave-agent / leave-targetkind / leave-option-reason-pair 审计。结果 rows `1485`，positive/negative `385/1100`，best pre-action F1+ `0.7023`，best pre-action balanced accuracy `0.7240`，shortcut-like feature sets `none`，top profile rate `0.1717`，top positive profile rate `0.1558`。但 positive rows 的 mean `reward_t=0.0`，negative rows 的 mean `reward_t=-1.3591`，reward-only contrast `1.3591`，触发 `reward_t_leakage_or_reward_only_contrast`，最终 `gate24b_shortcut_gate=partial_requires_refinement_before_runtime`。Targeted regression 为 `54 passed, 1 warning`。
- 备选方案：因为没有强 pre-action shortcut 就进入 Gate 24C 或 runtime；把 `future5_sum>=0` 直接用作 shaping reward；忽略 reward-only contrast；直接跑 `1 x 500` 或 PPO/MAPPO。上述方案均不采纳：该候选虽摆脱了 Stage 18/19 的 option/reason 近满分规则问题，但仍可能只是即时 reward/future-window reward 的变体，不能支撑新的算法贡献。
- 影响：M16 继续保留一个有潜力但尚未可训练的 mission-progress 方向。下一步应重定义或细化 `mission_safe_nonnegative_window`，例如加入 safety/mission-service/traffic/collaboration 子条件、剔除即时 reward 可解释部分、改为 delayed mission-progress residual，或做 tiny counterfactual consistency audit 来证明它比 reward-only 标签更有价值。在此之前，继续禁止 runtime auxiliary head、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 和 official-style evaluation。


## D147：M16 Gate 24A v2 只放行 `mission_safe_nonnegative_window` 进入 Gate 24B

- 日期：2026-06-01
- 状态：已采纳
- 背景：D146 发现两个 MPBO v2 proxy 候选，但二者仍需更严格的 Gate 24A v2 coverage / shortcut preflight。该阶段必须确认候选是否跨 seed、agent、target 有基本覆盖，并排除明显 target/option concentration，不能把 Stage 25 feasibility 直接当成 Gate 24B Go。
- 决策：新增 `scripts/analyze_m16_mpbo_gate24a_v2.py` 与 `tests/test_analyze_m16_mpbo_gate24a_v2.py`，只读 Stage 15/17 delta logs 与 Stage 13/14 observation-state logs。结果 delta rows `1485`，state rows `1980`，candidates `2`，pass candidates `1`，partial candidates `1`，hold candidates `0`，`mpbo_gate24a_v2_gate=pass_to_gate24b_for_selected_candidates`。`mission_safe_nonnegative_window` 有 385 positives / 1100 negatives，覆盖 3 positive run labels、5 agents、56 targets，future5 gap `6.7727`，未触发 concentration 或 coverage reason，因此进入 `pass_to_gate24b_shortcut_leakage_audit`。`coordination_diversity_proxy` 有 222 positives / 1378 negatives，覆盖 5 agents、66 targets，但只有 2 positive run labels 与 2 leave-seed passes，因此为 `partial_needs_v2_refinement`。Targeted regression 为 `51 passed, 1 warning`。
- 备选方案：把两个候选都进入 Gate 24B；直接把 `mission_safe_nonnegative_window` scalar 化为训练 reward；因为 summary gate 有 pass 就启动 runtime integration；继续用 `coordination_diversity_proxy` 作为 coordination 组件。上述方案均不采纳：Stage 26 仍是离线 preflight，`mission_safe_nonnegative_window` 还没有通过 shortcut/leakage audit；`coordination_diversity_proxy` 的正例 run-label 覆盖不足，不能作为稳健 coordination signal。
- 影响：M16 现在有一个可继续推进的 MPBO 候选，但推进边界很窄。下一步只允许对 `mission_safe_nonnegative_window` 做 Gate 24B shortcut/leakage audit，包括 option/reason/agent/target classifier、leave-agent/target/family split、reward-only label 对照、temporal leakage 检查和与 MPBO 语义的一致性分析。在 Gate 24B 通过前，继续禁止 runtime auxiliary head、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 和 official-style evaluation。


## D146：M16 Stage 25 找到两个 MPBO v2 proxy 候选，但仍只允许 Gate 24A v2

- 日期：2026-06-01
- 状态：已采纳
- 背景：D145 显示 MPBO v1 五个组件都只是 partial，不能进入 Gate 24B 或训练。下一步必须先修订组件定义，并用 existing logs 做 feasibility audit，判断是否存在值得重新进入 Gate 24A 的 v2 候选。
- 决策：新增 `scripts/analyze_m16_mpbo_v2_feasibility.py` 与 `tests/test_analyze_m16_mpbo_v2_feasibility.py`。只读 Stage 15/17 delta logs 与 Stage 13/14 observation-state logs，审计 5 个 v2 candidates。结果 delta rows `1485`，state rows `1980`，pass candidates `2`，partial candidates `2`，hold candidates `1`，`mpbo_v2_feasibility_gate=candidate_components_found_for_gate24a_v2`。两个通过 feasibility 的候选为 `mission_safe_nonnegative_window`（385 positives / 1100 negatives，5 agents / 56 targets）和 `coordination_diversity_proxy`（222 positives / 1378 negatives，5 agents / 66 targets）。Targeted regression 为 `48 passed, 1 warning`。
- 备选方案：直接把两个 v2 candidates scalar 化并训练；把 Stage 25 当成 Gate 24B Go；继续使用 traffic/information shortcut 候选；继续挖 threat reduction 非规则正例。上述方案均不采纳：两个通过项仍是 proxy，只能进入 Gate 24A v2 复核；traffic/information 仍被 option/action/reason 支配，threat reduction 排除 direct shortcut 后没有正例。
- 影响：M16 出现新的低成本推进点，但不是 runtime/training Go。下一步只允许针对 `mission_safe_nonnegative_window` 与 `coordination_diversity_proxy` 做 Gate 24A v2 schema/shortcut/coverage 复核，检查它们是否跨 seed、agent、target、option family 稳定，并确认是否比 reward-only 标签更有解释价值。在通过前，继续禁止 Gate 24B、runtime auxiliary head、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 和 official-style evaluation。

## D145：M16 Gate 24A 显示 MPBO 组件均为 partial，不能进入 shortcut/leakage audit 或训练

- 日期：2026-06-01
- 状态：已采纳
- 背景：D144 只批准 MPBO 设计与 Gate 24A schema/coverage audit。Gate 24A 必须回答现有日志是否足以支持 MPBO 组件，而不是直接进入 24B、runtime 或训练。
- 决策：新增 `scripts/analyze_m16_mpbo_schema_coverage.py` 与 `tests/test_analyze_m16_mpbo_schema_coverage.py`。只读 Stage 15/17 observation-delta diagnostics 与 Stage 13/14 observation-state diagnostics。结果 delta rows `1485`，state rows `1980`，5 个 MPBO components 均 computable，但 pass components `0`，partial components `5`，hold components `0`；`mpbo_schema_coverage_gate=partial_redesign_required_before_shortcut_audit`。Targeted regression 为 `45 passed, 1 warning`。
- 备选方案：因为 5 个组件都 computable 就进入 Gate 24B；把 partial 组件直接 scalar 化；用 threat/information 的大量正例启动 trigger head；直接补跑 `1 x 500` 看闭环。上述方案均不采纳：`threat_reduction_progress` 与 `information_gain_value` 被 option/action/reason 完全支配，`mission_service_stability`、`traffic_risk_control`、`coordination_balance` 正负样本不完整。
- 影响：MPBO 当前是 partial schema clue，不是训练目标。下一步应修改 MPBO 组件定义或补足 mission/coordination 语义字段，优先解决 mission stability 无正例、traffic control 无负例、coordination 无 outcome label、threat/information 被规则支配的问题。在新的 Gate 24A 版本通过前，继续禁止 Gate 24B、runtime auxiliary head、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 和 official-style evaluation。

## D144：M16 Stage 24 采用 MPBO 作为新的 mission-aware objective 设计方向

- 日期：2026-06-01
- 状态：已采纳
- 背景：D143 已关闭当前 auxiliary/objective 子分支。继续 M16 时不能再调同一 head、降低同一门槛或继续挖同一批规则耦合日志；必须重新定义 objective，并先通过低成本离线门控。
- 决策：新增 `docs/04_experiments/m16_mission_objective_redesign_plan.md`。新的 objective family 定为 Mission-Progress Balanced Objective (MPBO)，包含 `mission_service_stability`、`threat_reduction_progress`、`traffic_risk_control`、`information_gain_value`、`coordination_balance` 五个组件。MPBO 是 mission-progress 向量，不是直接训练用的单一标签；任何 scalar score 只能在离线 gate 通过后再考虑。Stage 24 同时定义 Gate 24A schema/coverage audit、Gate 24B shortcut/leakage audit、Gate 24C tiny counterfactual consistency audit。
- 备选方案：继续调 Stage 18 auxiliary head；把 Stage 21/22 traffic clue 改名后继续用；直接进入 runtime trigger head；直接跑 `1 x 500` 或更大评估。上述方案均不采纳：它们没有摆脱 `option+reason`、固定 agent/target、单一 traffic-edge 小格子或 reward-only 短窗口标签的失败模式。
- 影响：Stage 24 只批准设计和 Gate 24A 离线 schema/coverage audit。下一步允许实现 `scripts/analyze_m16_mpbo_schema_coverage.py` 与对应测试，只读 existing logs，检查 MPBO 组件是否可计算、是否有正负样本、是否被 shortcut 污染。在 Gate 24A/24B/24C 通过前，继续禁止 runtime auxiliary head、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 和 official-style evaluation。

## D143：M16 Stage 23 关闭当前 auxiliary/objective 子分支，转向重设 mission-aware objective

- 日期：2026-06-01
- 状态：已采纳
- 背景：D138-D142 已连续证明当前 auxiliary/objective 路线存在明确边界：Stage 18 可学习但不超越规则，Stage 19 规则依赖，Stage 20 不跨 family，Stage 21 只有窄 state clue，Stage 22 不跨 agent/target。需要把这条证据链收敛为正式分支判定，避免继续在同一失败模式上消耗实验预算。
- 决策：新增 `scripts/analyze_m16_auxiliary_branch_closure.py` 与 `tests/test_analyze_m16_auxiliary_branch_closure.py`，只读 Stage 18-22 summary JSON，生成 closure evidence table。结果 evidence rows `5`，positive evidence count `2`，blocking evidence count `4`，runtime hold count `5`；`branch_closure_gate=close_auxiliary_objective_branch_as_no_go_boundary`，`runtime_integration_gate=hold`，`training_gate=hold`，`large_evaluation_gate=hold`，`recommended_next_action=stop_current_auxiliary_objective_branch_and_redesign_mission_aware_objective`。Targeted regression 为 `42 passed, 1 warning`。
- 备选方案：继续在 Stage 18/19 label set 上调 head；降低 Stage 20 family-transfer 要求；把 Stage 21 的 4 个窄候选当成训练正例；忽略 Stage 22 transfer No-Go 直接进入 runtime trigger head 或 PPO/MAPPO。上述方案均不采纳：这些动作都会把规则耦合或固定 coverage bias 伪装成可泛化算法机制。
- 影响：当前 M16 auxiliary/objective 子分支正式收敛为 No-Go / boundary evidence。后续 M16 若继续推进，应重新定义 mission-aware objective，要求不直接依赖 `option+reason`、固定 agent、固定 target 或单一 traffic-edge 小格子；在新 objective 通过低成本离线门控前，继续禁止 runtime auxiliary head、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 和 official-style evaluation。

## D142：M16 Stage 22 traffic objective 未通过 agent/target transfer，objective 分支继续 Hold

- 日期：2026-06-01
- 状态：已采纳
- 背景：D141 发现 4 个窄 deployable state candidates，全部来自 `traffic_edge|blue_agent_1/3`。要判断它是否值得进入下一轮 objective 设计，必须先做 leave-agent / leave-target transfer 和 coverage 审计，而不是直接训练。
- 决策：新增 `scripts/analyze_m16_traffic_objective_transfer.py` 与 `tests/test_analyze_m16_traffic_objective_transfer.py`。只读 seed1665/1666/1667 observation-delta rows，筛选 `target_kind=traffic_edge`，以 `blockable_noncritical_edge_resolved` 作为 traffic objective。结果 raw rows `1485`、traffic rows `255`、traffic positives `69`、positive rate `0.2706`；agent profiles `5`，target profiles `23`，transfer rows `28`。leave-agent-out passes `0`，leave-target-out passes `0`，`traffic_objective_transfer_gate=hold_insufficient_agent_target_transfer`。Targeted regression 为 `40 passed, 1 warning`。
- 备选方案：因为 `blue_agent_1/3` 都是 21/21 positives 就直接设计 traffic trigger head；因为 `evidence_reason=blockable_noncritical_edge` 在 traffic rows 内几乎完美就接入 runtime；降低 heldout rows / positives / rate-gap 门槛；直接跑 `2/5/100 x 500` 验证。上述方案均不采纳：leave-agent rate gap 最高约 `0.7949`，target 正例多为 3-row 小格子，大 target 反而正例率很低，说明当前线索主要是固定 agent/target 覆盖偏差。
- 影响：Stage 22 把 Stage 21 的 partial clue 降级为 transfer No-Go / boundary evidence。M16 当前 auxiliary/objective 分支不应继续走 runtime trigger head、PPO/MAPPO 或 official-style 评估。若继续 M16，应重新定义不依赖固定 agent/target 覆盖偏差的 mission-aware objective，或把 Stage 18-22 系列整理为论文中的失败机制与方法边界。

## D141：M16 Stage 21 只发现窄 state-derived traffic objective 线索，仍不放权 runtime 训练

- 日期：2026-06-01
- 状态：已采纳
- 背景：D140 证明 Stage 18-20 的 auxiliary-head 证据不能跨 label family 迁移。若继续 M16，必须先寻找不由 `option+reason` 直接决定的 state-derived objective，而不是继续在原 label set 上调 head。
- 决策：新增并修正 `scripts/analyze_m16_state_objective_inventory.py` 与 `tests/test_analyze_m16_state_objective_inventory.py`。Stage 21 只读 seed1665/1666/1667 的 observation-delta rows，得到 rows `1485`、profiles `203`、local candidates `120`、promotable candidates `120`、state-only promotable candidates `44`、action/rule-coupled promotable candidates `64`、context-only promotable candidates `12`。收紧 deployable 判定后，只有 `4` 个 deployable state candidates，全部来自 `targetkind_agent=traffic_edge|blue_agent_1/3`，对应 `blockable_noncritical_edge_resolved` 与 `any_desired_state_delta`；每个候选 21 rows、positive rate `1.0`、覆盖 3 run ids / 3 episode units / 7 targets。Targeted regression 为 `38 passed, 1 warning`。
- 备选方案：把 120 个 promotable candidates 全部当作 state objective；把 `selected_option` / `selected_action_type` / `option_targetkind` / `action_targetkind` 等动作代理特征当成 deployable；把纯负例 objective 当成训练标签；因为存在 4 个 deployable candidates 就直接训练 trigger head 或进入 `2/5/100 x 500`。上述方案均不采纳：大多数干净 profile 是 action/option/reason 代理，真正 state-only 的正向信号非常窄，且刚过最小样本门槛。
- 影响：Stage 21 是 objective-inventory partial clue / runtime Hold。它提示 M16 后续若继续，应围绕 traffic-edge + agent 的局部线索设计更强的 mission-aware traffic objective、held-out target/agent 检验或 coverage 扩展；但当前不得启动 runtime auxiliary head、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 或 official-style evaluation。

## D137：M16 Stage 17 跨 seed delta labels 可晋升为 tiny auxiliary-head 预检输入，但仍不放权 runtime 训练

- 日期：2026-06-01
- 状态：已采纳
- 背景：D136 表明 Stage 16 在单 run 中找到 local clean labels，但没有跨 run / episode 支持。按低成本原则，只允许补极小 multi-seed observation-delta diagnostic，验证这些 labels 是否复现。
- 决策：新增两个同 checkpoint `1 x 100` eval-only observation-delta runs：seed1666 score `-54.0`，seed1667 score `-159.0`，两者 invalid/critical 均为 `0.0/0.0`。对 seed1666/1667 分别执行 observation-delta analyzer 后，与 Stage15 seed1665 合并跑 label-quality gate。合并结果 rows `1485`、local candidates `10`、promotable candidates `10`、promotable positive groups `5`、promotable negative groups `5`，`label_training_gate=go_to_tiny_auxiliary_head`。典型 promotable 正例为 `RemoveUserCompromise|host_alert` 与 `BlockRiskyTraffic|blockable_noncritical_edge`；典型 promotable 负例为 `BlockRiskyTraffic|no_blockable_noncritical_edge` 与 `InvestigateHost|no_host_alert`。
- 备选方案：直接训练 trigger head 并接入 runtime；把 `go_to_tiny_auxiliary_head` 理解成 MAPPO Go；直接跑 `2 x 500` 或 `100 x 500` 验证。上述方案均不采纳：当前 gate 只证明 label source 可用于离线 tiny auxiliary-head 预检，discovery 正例仍极少，且正例集中在 remediation/traffic 两个 option family。
- 影响：M16 从 label construction Hold 前进到 tiny auxiliary-head preflight Go。下一步仅允许离线构造 delta-label dataset、训练/验证 split、class balance/threshold audit 和 head calibration 检查。任何 closed-loop runtime 接入、trigger-head training、MAPPO、`2/5/100 x 500` 或 official-style evaluation 仍需新的小门证据。

## D136：M16 Stage 16 发现本地干净 delta labels，但没有可晋升训练标签

- 日期：2026-06-01
- 状态：已采纳
- 背景：D135 判定 observation-delta 有可解释辅助信号，但仍不能直接训练。下一步需要做 label-quality gate，验证 desired/neutral labels 是否具备跨 run 或跨 episode 支持，而不是只在单个 `1 x 100` run 中看起来干净。
- 决策：新增 `scripts/analyze_m16_delta_label_quality.py` 和 `tests/test_analyze_m16_delta_label_quality.py`。小测试为 `7 passed`，M16 targeted regression 为 `30 passed, 1 warning`。对 Stage 15 seed1665 的 delta rows 执行 gate：rows `495`、groups `11`、local candidate groups `10`、promotable candidate groups `0`；local positive groups `5`，local negative groups `5`，local discovery groups `0`。所有 local candidates 均因 `insufficient_run_support` 与 `insufficient_episode_support` 被挡下，最终 `label_training_gate=hold`。
- 备选方案：把 local positive/negative groups 直接当训练集；降低 promote 要求为单 run 单 episode；先训练 auxiliary head 再看结果；进入 MAPPO 或更长评估。上述方案均不采纳：当前证据只说明单个 run 内的规则干净，不证明跨随机性稳定；贸然训练会把窄规则误当成一般机制。
- 影响：Stage 16 作为 label-quality gate 完成，但 M16 仍不能训练 trigger head 或 auxiliary head。下一步若继续，只允许补充极小 multi-seed / multi-episode observation-delta diagnostic，用同一 gate 检查 local positive/negative groups 是否复现。继续禁止 `2 x 500`、`5 x 500`、`100 x 500`、MAPPO 和 official-style evaluation。

## D135：M16 Stage 15 observation-delta 提供可解释辅助信号，但仍不解锁训练或放大评估

- 日期：2026-06-01
- 状态：已采纳
- 背景：D134 显示 no-alert Analyse->Monitor 与 repeated remediation cooldown 的 strict paired micro-counterfactual 在 reward/future5 口径下完全 neutral。继续使用同一 reward 标签无法训练 trigger head，因此需要先改变 outcome 观测信号，而不是放大 rollout。
- 决策：`scripts/train_m16_bc.py` 保留默认关闭的 `--log-observation-delta`，在 action 前后记录目标 observation state 与 delta；新增 `scripts/analyze_m16_observation_delta.py` 和 `tests/test_analyze_m16_observation_delta.py`。新增小测试为 `5 passed`，M16 targeted regression 为 `28 passed, 1 warning`。在 seed 1665 的 `1 x 100` eval-only 中，score 为 `-86.0`，invalid/critical 均为 `0.0`。离线 delta diagnostic 得到 rows `495`、missing delta rows `0`、desired delta rate `0.1333`、discovery delta rate `0.0061`、adverse delta rate `0.0`、neutral delta rate `0.8606`；label counts 为 `neutral=426`、`desired_remediation=43`、`desired_block=23`、`discovery=3`。
- 备选方案：因为 `RemoveUserCompromise + host_alert` 和 `BlockRiskyTraffic + blockable_noncritical_edge` 均有 100% desired-delta，就直接训练 auxiliary trigger head；把所有 neutral rows 当负例；立即跑 `2 x 500` 或 MAPPO 验证。上述方案均不采纳：当前正例集中在两个局部 option family，neutral 占比过高，且 `InvestigateHost + no_host_alert` 几乎没有 discovery 正例；直接训练会过拟合到窄规则或复现 Monitor/Analyse 失衡。
- 影响：Stage 15 判定为 engineering Go、auxiliary-signal partial Go、training Hold。observation-delta 可以作为下一阶段 option objective / label-quality gate 的输入，但不能直接作为论文主性能证据。M16 仍禁止 trigger-head training、MAPPO、`2 x 500`、`5 x 500` 和 `100 x 500`。下一步只允许离线检查 label purity、跨 run 稳定性和 desired/neutral 边界，或补极小 `1 x 100` 对照日志。

## D134：M16 Stage 14 micro-counterfactual 没有产生 reward 差异，不能训练 trigger head

- 日期：2026-06-01
- 状态：已采纳
- 背景：D133 指出真实 observation-state logging 通过，但真实状态标签仍然污染。下一步只能做严格 paired micro-counterfactual：同 checkpoint/seed 下只改变 no-alert observe action 或 repeated remediation cooldown，验证是否存在可学习的因果差异。
- 决策：`scripts/train_m16_bc.py` 新增默认关闭的诊断开关 `--force-no-alert-investigate-to-monitor` 与 `--max-alert-remediation-per-target`，并新增 `tests/test_m16_micro_counterfactual_overrides.py`。targeted tests 为 `24 passed, 1 warning`。在 seed 1663 的 `1 x 100` eval-only 中，baseline、no-alert Monitor、remediation cooldown 三组 score 均为 `-22.0`。paired 分析显示 no-alert Analyse->Monitor 改变 357 rows，remediation cooldown 改变 14 rows，但两者 score delta、mean reward delta、mean future5 delta 全部为 `0.0`，label counts 均为 `neutral=495`。
- 备选方案：因为 no-alert Monitor 不降低 score 就把它当 positive label；把 changed rows 全部训练为 Monitor；直接放大到 `2 x 500`；继续添加更多 suppression/cooldown 规则。上述方案均不采纳：当前反事实没有 reward 差异，说明标签不可学习，强行训练只会把策略推向无根据的 Monitor-heavy。
- 影响：Stage 14 判定为 micro-counterfactual No-Go。M16 仍不能启动 trigger-head training、MAPPO、`2 x 500`、`5 x 500` 或 `100 x 500`。下一步若继续，必须改变 outcome 信号或 option objective：例如使用受控 `1 x 500` diagnostic paired gate 检查长窗口是否有差异，或新增 alert-clearance、state-delta、compromise-persistence 等辅助 outcome，而不是继续挖当前 reward/future5 标签。

## D133：M16 Stage 13 observation-state logging 通过，但真实状态标签仍不足以训练 trigger head

- 日期：2026-06-01
- 状态：已采纳
- 背景：D132 指出 Stage 12 的 sequence-evidence 只是 proxy，缺少真实 pre-action target observation state。需要用最小成本验证：如果直接记录真实 target alert/traffic state，是否能得到更干净的 no-alert/alert-remediation labels。
- 决策：`scripts/train_m16_bc.py` 新增默认关闭的 `--log-observation-state`，并新增 `scripts/analyze_m16_observation_state_labels.py`、`tests/test_m16_observation_state_logging.py`、`tests/test_analyze_m16_observation_state_labels.py`。targeted tests 为 `24 passed, 1 warning`。用同一 Stage 10 checkpoint 跑一个 cap10 `1 x 100` eval-only：score `-74.0`，invalid/critical `0.0/0.0`，observation rows `495`，missing rows `0`。离线诊断显示 proxy consistent rate `1.0`，true event families 为 `true_no_alert_probe_suppressed_to_monitor=261`、`true_no_alert_probe=80`、`true_no_blockable_blockrisk=55`、`true_alert_first_response=45`、`true_repeated_alert_remediation=29`、`true_blockable_blockrisk=25`。结果为 suppressor candidate groups `0`、stable candidate groups `2`。
- 备选方案：因为 proxy consistent rate 为 1.0 就回到 Stage 12 proxy 标签训练；把 `true_alert_first_response` 当正标签；把两个 traffic stable groups 当 keep source；直接运行 `2 x 500` 检查。上述方案均不采纳：真实观测态只证明 evidence reason 没明显解析错误，没有解决 outcome label 混合；stable groups 太窄且主要是 traffic 短窗口稳定，不能支撑完整 trigger policy。
- 影响：Stage 13 工程链路 Go，算法训练 Hold。M16 仍不能启动 trigger-head training、MAPPO、`2 x 500`、`5 x 500` 或 `100 x 500`。下一步若继续，应转为严格 paired micro-counterfactual：同 checkpoint/seed 下只改变 no-alert observe action 或 post-alert remediation cooldown，验证 label 可分性后再考虑训练。

## D132：M16 Stage 12 sequence-evidence proxy 诊断有分析价值，但仍不解锁训练或放大评估

- 日期：2026-06-01
- 状态：已采纳
- 背景：D131 表明继续挖 Stage 10 `1 x 100` paired rows 不会产生 clean profile。下一步必须改变 evidence 来源，但仍不能轻易跑大实验。因此 Stage 12 先使用已有日志构造 sequence-level proxy evidence，而不是新增 rollout 或训练 trigger head。
- 决策：新增 `scripts/analyze_m16_sequence_evidence.py` 与 `tests/test_analyze_m16_sequence_evidence.py`。targeted tests 为 `24 passed, 1 warning`。诊断读取 Stage 10 no-cap/cap10 `1 x 100`、Stage 5 no-cap `1 x 500`、Stage 8 cap10 `1 x 500`，产物为 `runs/m16_stage12_sequence_evidence_diagnostic_existing_logs/`。总计 rows 5980、groups 97、families 22、suppressor candidate groups 22、stable candidate groups 3。主要 suppressor 来源包括 high-ordinal `no_alert_probe`、`no_alert_probe_suppressed_to_monitor`、重复 `repeated_host_alert_remediation` 与 high-ordinal `no_blockable_blockrisk`。stable source 仅来自首轮 `blockable_blockrisk`，三组各 23 rows，stable zero rate `0.9565`。
- 备选方案：把 Stage 12 的 stable `blockable_blockrisk` 直接当作 keep source 训练 trigger head；把 `alert_onset_first_response` 当作正标签；继续扩大到 `2 x 500` 验证；把 Stage 8 cap10 写成最终 policy。上述方案均不采纳：当前日志没有真实 pre/post entity observation，`alert_onset` 只是 `selected_evidence_reason` proxy；stable source 太窄且集中在 traffic first-block；Stage 8 的 no-alert Monitor fallback 在长回合后期仍强负面。
- 影响：Stage 12 判定为 diagnostic Hold。它支持下一步改变 logging/evidence construction，而不是继续在已有 logs 上过拟合。M16 仍禁止 trigger-head training、MAPPO、`2 x 500`、`5 x 500` 和 `100 x 500`。下一步只允许低成本验证：加入真实 observation-state 日志，或做 `1 x 100` paired Monitor/no-op micro-counterfactual，专门检查 alert-onset first response、post-alert remediation cooldown 与 no-alert observe/monitor 的可标注性。

## D131：M16 Stage 11 paired-row 分层仍无 clean profile，当前 paired 数据不能训练 trigger head

- 日期：2026-06-01
- 状态：已采纳
- 背景：D130 证明 cap10 same-checkpoint paired counterfactual 有弱平均收益，但 labels 明显混合。下一步只能在 paired rows 上继续分层寻找更干净的 keep/suppress 条件，不能扩大评估或训练 trigger head。
- 决策：新增 `scripts/analyze_m16_paired_profiles.py` 与 `tests/test_analyze_m16_paired_profiles.py`。targeted tests 为 `21 passed, 1 warning`。在 Stage 10 paired rows 上按 transition、reason、trigger family、ordinal bucket、agent 分层，门控为 profile rows >= 8、clean rate >= 0.75、opposite rate <= 0.1。结果为 rows 495、profiles 26、clean helpful profiles 0、clean harmful profiles 0。代表性 profile `InvestigateHost->MonitorLocal | no_alert_investigate | 21-50` 虽然 mean future5 delta 为 `+2.588`，但 helpful/harmful/mixed 为 `21/8/56`，mixed 占主导；`51-100` 反而 mean future5 delta 为 `-1.231`。
- 备选方案：降低 clean threshold；继续在同一 paired rows 上增加 profile 字段直到找到表面 clean profile；把 `21-50` 的平均正收益作为 trigger-head 训练标签；直接扩大到 `2 x 500`。上述方案均不采纳：当前数据量小且 mixed label 主导，继续挖 profile 有过拟合风险。
- 影响：Stage 11 判定为 profile-mining No-Go。M16 下一步不能继续从这批 `1 x 100` paired rows 中硬挖监督标签，也不能启动 trigger-head training、MAPPO、`2 x 500`、`5 x 500` 或 `100 x 500`。若继续 M16，应改变 evidence 来源：专门构造 alert-onset/first-response labels、post-alert remediation cooldown、Monitor/no-op 对照，或跨 seed outcome-balanced trigger dataset。

## D130：M16 Stage 10 same-checkpoint paired counterfactual 是弱正信号，但不足以训练 trigger head

- 日期：2026-06-01
- 状态：已采纳
- 背景：D129 指出 Stage 9 只有 suppressor source、没有 keep source。为补 paired counterfactual，先跑同 seed no-cap/cap10 `1 x 100`，但发现两次训练出的 policy 不同，不能强解读。因此需要修正协议为同一 checkpoint 下只改变 cap 开关。
- 决策：`scripts/train_m16_bc.py` 新增 `--eval-checkpoint`，并在训练前设置 `torch.manual_seed(seed)`；新增 `scripts/analyze_m16_paired_counterfactual.py` 与测试。targeted tests 为 `19 passed, 1 warning`。同一 checkpoint 的 no-cap vs cap10 `1 x 100` paired eval 中，score 从 `-68.0` 到 `-58.0`，delta `+10.0`，invalid/critical 均为 0。paired rows 为 495，changed rows 为 299，label counts 为 helpful 40、harmful 35、mixed 115、neutral 305。核心替换 `InvestigateHost->MonitorLocal` 有 255 rows，mean future5 delta `+0.686`，但 helpful 32、harmful 25、mixed 83、neutral 115。
- 备选方案：把 score delta `+10.0` 当作 Stage 10 Go 并进入 `2 x 500`；把所有 `InvestigateHost->MonitorLocal` 作为正标签训练 trigger head；继续扩大 cap10；忽略首次同 seed 双跑的 policy 不一致。上述方案均不采纳：paired labels 仍明显污染，只有弱平均收益，不能支撑训练目标或大规模评估。
- 影响：`--eval-checkpoint` 成为后续 M16 反事实诊断的标准入口。Stage 10 只证明 cap10 在同 checkpoint `1 x 100` 下有弱平均收益，不解锁 trigger-head training、MAPPO、`2 x 500`、`5 x 500` 或 `100 x 500`。下一步应在 paired rows 上继续分层，寻找更干净的 keep/suppress 条件，例如 ordinal bucket、alert onset、recent remediation cooldown、action family 与 future5 outcome 的组合。

## D129：M16 Stage 9 trigger-label 诊断只支持 suppressor source，不足以直接训练 trigger policy

- 日期：2026-06-01
- 状态：已采纳
- 背景：D128 说明 Stage 8 target-level cap 能改善长回合分数，但收益主要来自大量 Monitor fallback，不是完整 trigger policy。下一步不能继续扫 cap，而应验证 closed-loop 日志是否能构造 outcome-aware trigger labels。
- 决策：新增 `scripts/analyze_m16_trigger_labels.py` 与 `tests/test_analyze_m16_trigger_labels.py`，对 Stage 5 no-cap 与 Stage 8 cap10 的两个 `1 x 500` 日志做离线 trigger-label 诊断。测试为 `18 passed, 1 warning`。诊断产物 `m16_stage9_trigger_label_diagnostic_stage5_stage8_1x500` 包含 4990 rows、46 groups，其中 suppressor candidate groups 为 21，keep candidate groups 为 0。主要 suppressor source 来自 high-ordinal `no_alert_investigate`、重复 `host_alert_remove` 与 high-ordinal `no_blockable_blockrisk`。
- 备选方案：直接把 suppressor groups 接入 runtime gate；用这些 labels 训练 trigger head；把 keep label 缺失视为“全 Monitor 更安全”；继续跑 `1/2/5 x 500` 验证。上述方案均不采纳：只有负标签会诱导过度 suppression，且 Stage 8 已显示 Monitor-heavy 是主要风险。
- 影响：Stage 9 作为 label-construction diagnostic Go，但 policy/training 继续 Hold。M16 下一步必须先补正向 keep source 或 paired counterfactual，例如 alert onset 后的 first-response labels、post-alert remediation cooldown、Monitor/no-op 对照、跨 seed outcome-balanced trigger dataset。没有 keep/suppress 双侧标签前，不启动 trigger-head training、MAPPO、`2 x 500`、`5 x 500` 或 `100 x 500`。

## D128：M16 Stage 8 target-level no-alert repeat cap 有长回合改善，但仍判定 Hold

- 日期：2026-06-01
- 状态：已采纳
- 背景：D127 的 per-step no-alert Analyse budget 过粗，budget=1/2 均弱于 Stage 4/5 smoke。进一步只读诊断显示，Stage 5 长回合退化集中在同一 agent-host 的重复 no-alert Analyse：第 11 次以后 reward 明显恶化。因此需要验证更细的 host-level repeat cap，而不是继续按每步数量限制。
- 决策：新增默认关闭的 `--max-no-alert-investigate-per-target`，并运行 cap=10 的 `1 x 100` smoke 与 `1 x 500` gate。smoke score 为 `-29.0`，优于 Stage 5 best smoke `-37.0` 和 Stage 4 hard evidence smoke `-63.0`；gate score 为 `-3762.0`，优于 Stage 5 long gate `-7598.0` 与 Stage 4 hard evidence long gate `-4779.0`。两次运行 invalid action rate 与 mission critical block rate 均为 `0.0`。
- 备选方案：因为 `1 x 500` 改善而直接进入 `2/5/100 x 500`；继续扫 cap=5/15/20；把该 cap 写成最终 M16 trigger policy；把 `mean_total_return` 当主指标。上述方案均不采纳：`1 x 500` override rate 达 `0.7399`，`MonitorLocal=1846/2495`，说明收益主要来自保守抑制 repeated Analyse，而不是形成高质量 observe/act/remediate trigger policy。
- 影响：Stage 8 是 M16 当前最好的 conservative calibration 证据，但只升级为 Hold，不进入大规模评估。`--max-no-alert-investigate-per-target` 保留为默认关闭的诊断/消融开关。M16 下一步若继续，应构造 true outcome trigger labels、post-alert remediation 时序约束或更明确的 option trigger objective；所有新方案先跑 `1 x 100`，禁止直接进入 `2 x 500`、`5 x 500`、`100 x 500` 或 MAPPO。

## D127：M16 Stage 7 no-alert Analyse budget 过粗，conservative trigger calibration No-Go

- 日期：2026-06-01
- 状态：已采纳
- 背景：D126 的 Stage 5 long-horizon gate 退化到 `-7598.0`。action/reward 日志显示后期最差步骤主要是 5 个 agent 同时执行 `no_host_alert` 的 `InvestigateHost/Analyse`，因此先验证一个最小保守校准：限制每步无告警 Analyse 数量，超出部分转为 Monitor fallback。
- 决策：新增默认关闭的 `--max-no-alert-investigate-per-step`，但 Stage 7 budget 分支 No-Go，不进入 `1 x 500`。budget=1 的 `1 x 100` score 为 `-104.0`，override `248/495`；budget=2 的 score 为 `-91.0`，override `132/495`。两者安全指标均为 0，但均弱于 Stage 5 best smoke `-37.0` 和 Stage 4 hard evidence smoke `-63.0`。
- 备选方案：继续扫 budget=3/4；直接把 budget=2 放大到 `1 x 500`；把 Monitor fallback 换成 Sleep fallback；只看 Investigate rate 下降而忽略 score。上述方案均不采纳：当前结果说明单一 per-step budget 太粗，会破坏观测/响应节奏。
- 影响：`--max-no-alert-investigate-per-step` 只作为诊断开关保留，默认关闭。M16 下一步若继续，应设计更细的 outcome-aware trigger calibration，例如按 host/agent/history 的重复观测收益估计、post-alert remediation 时序约束，或从 closed-loop returns 构造 conservative trigger labels。继续禁止 `1/2/5/100 x 500` 放大，除非新的 `1 x 100` gate 明确优于当前 Stage 4/5 小门并且分布健康。

## D126：M16 Stage 5 指标口径纠正后，soft option prior 长回合 gate 仍 No-Go

- 日期：2026-06-01
- 状态：已采纳
- 背景：复核 M16 Stage 4-6 run summary 时发现，部分文档把 `mean_total_return` 误写进 `Score` 列，而 Stage 3/4 与 KEEP 对齐口径应使用 `mean_step_mean_reward_score`。更正后，Stage 5 最佳 `soft_evidence optionprior invpen=0.5` 的 `1 x 100` score 为 `-37.0`，而不是 `-185.0`，因此允许补一个 `1 x 500` 小门。
- 决策：补跑 `m16_stage5_bc_soft_evidence_optionprior_invpen05_gate_1x500_seed1652`。结果为 KEEP-style score `-7598.0`，invalid `0.0`，critical block `0.0`，option 分布 `InvestigateHost=1930, BlockRiskyTraffic=306, RemoveUserCompromise=259`，其中 `no_blockable_noncritical_edge=283`。该结果明显弱于 Stage 4 hard evidence `1 x 500` 的 `-4779.0`，说明 Stage 5 的 `1 x 100` 正信号不能外推到长回合。
- 备选方案：继续用 `1 x 100` 的 `-37.0` 放行 `2 x 500`；改用 `mean_total_return` 做主指标；继续扫 soft-prior 系数；直接启动 MAPPO。上述方案均不采纳：主指标必须与 KEEP-style score 对齐，且长回合 gate 已明确退化。
- 影响：后续 M16 文档和 gate 判定统一使用 `mean_step_mean_reward_score` 作为主 Score，必要时另报 `mean_total_return`。Stage 5 additive soft option prior 正式长回合 No-Go，不进入 `2/5/100 x 500`。下一步若继续 M16，应做 outcome-aware / conservative trigger calibration，而不是继续 additive soft prior 或 trigger-memory imitation。

## D125：M16 Stage 6 trigger-memory context 改善离线拟合但闭环 No-Go

- 日期：2026-06-01
- 状态：已采纳
- 背景：D124 后不能继续 additive soft prior 系数扫描，需要判断 M16 option trigger 失败是否来自 state 欠表达。只读 trace 诊断显示，原始 16 维 aggregate state 下 `2362/2495` 行处在 option-label 冲突组；加入 agent id 与最小 trigger memory 后冲突行降到 `49/2495`。
- 决策：保留默认关闭的 `--state-context-mode agent_trigger_memory` 作为 M16 诊断开关，但 Stage 6 不因离线拟合提升而进入 `1 x 500` 或更大评估。该开关把 state dim 从 16 增到 21，训练 option accuracy 提升到约 `0.88`；但按 KEEP-style `mean_step_mean_reward_score` 口径，`soft_evidence` 闭环 `1 x 100` score 为 `-474.0`，过度触发 `Restore=220` 和 `BlockRisky=189`。与 hard `evidence` gate 结合后 score 为 `-53.0`，安全干净但 `InvestigateHost=428/495`，仍呈 Analyse-heavy。
- 备选方案：因为 train option accuracy 高而继续跑 `1 x 500`；把 trigger memory 作为最终 M16 trigger objective；继续扫 soft-prior / evidence gate 组合；直接启动 MAPPO。上述方案均不采纳：闭环已经显示离线拟合不等于有效控制，扩大评估不符合低成本门控原则。
- 影响：M16 的下一步不能只靠 imitation 更好地复刻 heuristic memory。若继续 M16，应转向闭环保守校准的 trigger objective，例如 evidence-supported remediation budget、observe-before-act constraints、outcome-aware trigger calibration，或把 heuristic memory 只作为 teacher feature 而非直接行为目标。Stage 6 trigger-memory 分支本身不放大。

## D124：M16 Stage 5 soft evidence prior 小门 No-Go，停止放大并转向 trigger objective 重建

- 日期：2026-06-01
- 状态：已采纳
- 背景：D123 要求把 hard evidence gate 改成 soft evidence bias / trigger prior：不硬删候选，而是对有证据 option 加权、对无证据 option 降权，并先通过低成本 `1 x 100` 小门。Stage 5 先实现 target-only soft bias，再根据 smoke 结果修正为 option-level evidence prior。
- 决策：本条中的 score 口径已在 D125 后更正为 KEEP-style `mean_step_mean_reward_score`，不是 `mean_total_return`。target-only soft bias 的 `1 x 100` score 为 `-940.0`，且 `evidence_bias_changed_selection_rate=0.0`，说明 bias 层级错误；option-level prior 修正后能改变 60.6% 的 option 选择，score 改为 `-86.0`，把 investigate no-alert penalty 提到 `0.5` 后最佳 score 为 `-37.0`，优于 Stage 4 hard evidence smoke `-63.0`，但仍有 `no_blockable_noncritical_edge=64` 与 high Investigate side effect。因此允许补跑一个 `1 x 500` gate，但在该 gate 通过前仍禁止 `2 x 500`、MAPPO 或 official-style evaluation。
- 备选方案：用最佳 `1 x 100` 配置直接跑 `2 x 500`；继续扫 soft-bias 系数；回退 hard evidence gate 作为正式方案；直接启动 MAPPO。上述方案均不采纳：当前小门只允许先补 `1 x 500`，不能越级放大。
- 影响：M16 的 option-target mapper、BC warm-start、evidence diagnostics 都保留为工程资产。Stage 5 additive soft prior 仍不是可投稿主算法，但在正确 score 口径下具有一个可验证的 `1 x 500` 候选。继续保持低成本门控：只允许补跑最佳 Stage 5 配置的 `1 x 500`；若长回合分布或 score 退化，则再次停止并转向 outcome-aware / conservative trigger calibration。

## D123：M16 Stage 4 hard evidence gate 只作为诊断通过，下一步改为 soft evidence bias

- 日期：2026-06-01
- 状态：已采纳
- 背景：D121 后执行 evidence-gated option trigger 小门，目标是减少无证据 `BlockRiskyTraffic`、无告警 `Remove/Restore` 和长回合近 all-Analyse。新增 `option_trigger_mode=none/evidence/strict_evidence`，并保持默认 `none` 兼容旧行为。
- 决策：保留 hard evidence gate 作为诊断和 safety backstop，但不把它作为 M16 最终 option trigger 机制。`evidence` gate 的 `1 x 500` score 从 Stage 3 的 `-6047.0` 改为 `-4779.0`，Restore 归零、traffic rate 降到 `0.0088`，但 `InvestigateHost` 占比升到 `0.881`；`strict_evidence` 在 `1 x 100` 中退化为 `MonitorLocal=424/495`。因此 M16 下一步应改为 soft evidence bias / trigger prior，而不是更硬的 option mask。
- 备选方案：把 evidence gate 直接扩大到 `2/5 x 500`；继续收紧 Investigate；回退 Stage 3 无 gate；直接启动 MAPPO。上述方案均不采纳：当前数据已经显示 hard gate 两端分别导致 near all-Analyse 或 Monitor-heavy，扩大评估只会浪费预算。
- 影响：M16 继续保持低成本小门控。下一步只允许实现 soft trigger prior：无证据 option 降权但不删除，有证据 option 加权，记录 trigger reason、option margin 和被 bias 改变的 option/action。只有 `1 x 500` 同时改善 score、保持 invalid/critical 为 0、并避免 investigate rate 接近 0 或 1，才允许进入 `2 x 500`。
## D122：M8/KEEP 严格评价口径对齐后，M8 不作为击败 KEEP 的性能主线

- 日期：2026-06-01
- 状态：已采纳
- 背景：此前 M8 official-style 100x500 与 KEEP reproduced 100x500 已完成，但 M8 legacy `total_return`、`mean_agent_return` 与 KEEP upstream score 的 reward aggregation 口径需要严格对齐。用户要求只补充 M8 与 KEEP 的严格评价口径对齐。
- 决策：主比较列统一为 KEEP-style `sum_t mean_i reward_{i,t}`；新 run 必须显式记录 `step_mean_reward_score`。旧 M8 official-style run 因缺少该字段，只能在审计确认固定 5 blue agents、per-agent return 等价、`total_return`/`mean_agent_return` 一致后，把 `mean_agent_return` 用作 fallback。严格对齐后 M8 dynamic Graph-HMARL 为 `-6706.21 ± 1464.759182`，KEEP reproduced 为 `-195.1 ± 65.2865`；M8 不作为击败 KEEP 或 leaderboard-equivalent 的性能主线。
- 备选方案：继续裸比 M8 raw `total_return` 与 KEEP score；不做 fallback 审计；为了显式 `step_mean_reward_score` 立即重跑昂贵 100x500；忽略 KEEP baseline 只报告项目内部短预算表格。
- 影响：M8 在论文中只能定位为 safe/diagnosable Graph-HMARL 机制、消融与负结果资产；若目标是 CCF-B+ 性能型文章，必须另起或继续新路线，显式使用 KEEP-style score 并显著缩小与 KEEP 的差距。详细见 `docs/04_experiments/m8_keep_strict_alignment.md`。


## D121：M16 Stage 3 BC 解除单点塌缩但性能 Hold，下一步转向 evidence-gated option prior

- 日期：2026-06-01
- 状态：已采纳
- 背景：M16 Stage 2 rich trace 起初发现 `candidate_targets.is_selected=0/2495`，原因是候选 option-target 的 `reason=catalog` 与 heuristic label 的 `reason=heuristic_oracle` 参与 dataclass 全字段比较。修正为结构字段匹配后，正样本命中恢复为 `2495/2495`。随后执行 unweighted、inverse-frequency、sqrt-inverse 和 balanced candidate-CE BC 小门。
- 决策：M16 Stage 3 继续保留 BC warm-start 作为工程入口和诊断工具，但当前不进入 MAPPO 或更大评估。balanced mini-batch + same-option candidate CE 是目前最合理的小门配置，因为它把 `InvestigateHost` 闭环占比从 `1.0` 降到 `0.4822`，且 invalid / mission-critical block 均为 `0.0`；但 `1 x 500` score 为 `-6047.0`，说明策略质量严重不足。
- 备选方案：直接扩大 `2/5/20 x 500`；继续扫类别权重；直接启动 MAPPO；把 non-collapse 当作 Go。上述方案均被否决，因为当前性能退化来自 option trigger 不足，而不是训练步数不足。
- 影响：下一步 M16 只允许低成本实现 evidence-gated option prior / option mask：无告警不应偏向 `Remove/Restore`，无非关键风险证据不应频繁 `BlockRiskyTraffic`，traffic option 必须保留 mission-aware shield。只有 `1 x 500` gate 同时满足 score 明显改善、collapse=false、invalid=0、critical block=0，才允许进入 `2 x 500`；在 `20 x 500` 显著缩小与 KEEP 差距前继续禁止 `100 x 500 official-style confirm`。

## D120：M16 启动 mission-aware hierarchical option-target 路线

- 日期：2026-06-01
- 状态：已采纳
- 背景：M8 作为性能主线创新性与 official-style 结果不足；M14/M15 证明更复杂 graph 或 flat structured graph-action PPO 不能自然解决 CAGE4 中的分支控制、target selection、heuristic lock 和 all-Analyse/edge collapse。用户要求面向 CCF-B+ 继续执行 M16，并保留“分层”和“多智能体”作为算法硬约束。
- 决策：M16 采用 `Mission-Aware Hierarchical Multi-Agent Option-Target PPO` 路线。第一阶段先实现 option-target action pipeline：高层 defence option、option-conditioned target、primitive action mapper 与 mission-aware safety shield。当前只允许 smoke、trace、BC 小门控和 `2/5/20 x 500` 分级验证；在 20 x 500 明显缩小与 KEEP 差距前禁止 `100 x 500 official-style confirm`。
- 备选方案：继续修补 M15 candidate scorer；回退 M8 作为最终 CCF-B+ 主线；直接复用 KEEP；一开始引入复杂 Hetero GNN、learned communication 或大规模 MAPPO。
- 影响：M16 stage 1 已新增 `src/cage4_eahmarl/envs/m16_options.py`、`tests/test_m16_options.py` 和 `scripts/smoke_m16_option_target.py`。1 x 20 heuristic-source 与 1 x 50 ranked-entity smoke 均完成且 invalid/critical block 为 0；ranked-entity 的全 `InvestigateHost` 分布被记录为后续 collapse 风险，不作为性能证据。

## D119：M15 性能型路线暂停，转为结构化动作 PPO 边界/负结果

- 日期：2026-06-01
- 状态：已采纳
- 背景：M15 已完成 evaluator alignment、structured action translator、graph grounding、random-valid/heuristic baseline、tiny PPO、heuristic-prior gate、20 x 500 performance gate、prior-vs-heuristic diagnostic，以及 weak prior、BC warm-start、action-type soft BC、action-type auxiliary head、minimal context feature 等低成本修复。所有修复均未产生可进入更大评估的学习型策略。
- 决策：暂停 M15 性能型路线。`heuristic-prior` 结果视为 heuristic lock，不作为 PPO 学习贡献；no-prior 与 BC/aux/context variants 均表现为 edge 或 Analyse collapse。禁止继续 `5 x 500`、`20 x 500` 或 `100 x 500 official-style confirm`。M15 转为 structured graph-action PPO 重构的边界实验/负结果资产。
- 备选方案：继续扫 prior 系数；继续堆 BC epoch；扩大 action-type aux 或 context feature 评估；直接跑 `100 x 500` 寻找偶然正信号；把 prior PPO 写成学习贡献。
- 影响：论文主性能路线不采用 M15。M15 可用于机制分析：说明结构化动作空间、候选打分器和弱 imitation 仍不足以替代强启发式/KEEP 级控制。若未来继续，需要另起新的 policy/training objective 重建，而不是小修当前 candidate scorer。详细报告见 `docs/04_experiments/m15_final_boundary_report.md`。

## D118：M15 全面重构为 heuristic-informed structured graph-action PPO

- 日期：2026-05-31
- 状态：已采纳
- 背景：用户明确要求 M15 做全面大改，使其达到能与 reproduced KEEP 比较的程度。旧 M8 框架包含 intent、mediator、preference、tie-break、hetero evidence 等多层路径，作用边界复杂且性能弱；M14 A/B gate=0，不能放权。AAAI-25 CAGE4 perspective 还显示 top heuristic agents 强于 Cybermonic/KEEP，说明 M15 不能只复制 KEEP，也需要吸收 valid-target、reactive remediation 和 traffic policy 等 heuristic insight。
- 决策：M15 主线升级为 `Heuristic-Informed Structured Graph-Action PPO`。控制核心重建为 operational graph state、valid structured action enumerator、node/edge/global action heads、independent GNN PPO、heuristic prior 和 safety/evidence diagnostics。旧 M8 H-MARL 主控链退为 baseline/diagnostic；M14 evidence gate 在 A/B 证据前只做 logging。
- 备选方案：继续沿用旧 M8 H-MARL 框架；直接把 M14 C 级 clue 接入 runtime；只复制 KEEP；只做纯 heuristic。
- 影响：M15 第一阶段必须先完成 evaluator alignment、structured action enumerator、valid-host/valid-edge mask audit、random-valid/heuristic-only smoke。tiny PPO 前不得启动大规模训练；20 x 500 未接近 KEEP 时停止性能型路线。详细蓝图见 `docs/04_experiments/m15_full_redesign_blueprint.md`。

## D117：M15 采用 structured graph-action PPO 新主线，而不是 M8 小修或 M14 runtime 化

- 日期：2026-05-31
- 状态：已采纳
- 背景：M8 official-style 长评估稳定但性能弱；KEEP reproduced baseline 显著更强；M14 A/B gate=0，不能放权。继续小修 M8 或把 M14 C 级 clue runtime 化都不足以支撑 CCF-B+ 性能型论文。
- 决策：M15 新主线采用 `Structured Graph-PPO with Evidence-Gated Safety Diagnostics`。核心是重新构造 graph-action policy：node-level host action、edge-level traffic action、global/no-target action；先使用 independent GNN PPO 跑通性能路径，再接入本项目 safety/intent/evidence diagnostics。M14 evidence gate 在 A/B evidence 前只做 logging，不做 action override。
- 备选方案：M8++ 局部优化；M14 runtime selector；直接复用 KEEP 代码作为方法；同时引入 centralized critic、message、hetero actor 和 evidence overlay。
- 影响：M15 必须按 M15-0 到 M15-5 门控推进。M15-3 的 20 x 500 未显著缩小与 KEEP 的差距时，停止性能型路线。M15-4 前不得启动 100 x 500 official-style。详细计划见 `docs/04_experiments/m15_structured_graph_ppo_research_plan.md`。

## D116：面向 CCF-B+ 投稿不再继续小修 M8，启动 M15 新主线预研

- 日期：2026-05-31
- 状态：已采纳
- 背景：M8 已完成 official-style 100 x 500，但 mean total return -33531.05、mean-agent return -6706.21；KEEP 本地复现 100 x 500 mean -195.1，接近 leaderboard 公开分数。M14 evidence gate 已完成 M14-4 stop-gate，A/B promotable profiles=0，clean helpful candidate files=0，只能作为 offline diagnostic/safety audit。
- 决策：若目标为 CCF-B+，当前 M8 不再作为最终性能主线继续小修。冻结 M8/M14 作为诊断、消融和负结果资产；启动 M15 `Structured Graph-PPO with Evidence-Gated Safety Diagnostics` 作为新主线预研，吸收 KEEP 的 structured graph-action head / GNN PPO 成功结构，同时保留本项目的 safety、intent 和 evidence diagnostics。
- 备选方案：继续优化 M8 的 mediator、tie-break、hetero relation 或 evidence gate；把 M14 C 级 clue 强行接入 runtime；直接用 M8 写性能型 CCF-B+ 论文。
- 影响：后续实验必须先做 M15 小门：2 x 500、5 x 500、20 x 500，只有显著缩小与 KEEP 的性能差距且 safety/diagnostics 保持稳定，才允许 100 x 500 official-style 和论文主表扩展。若 M15 20 x 500 后仍明显弱于 KEEP，则停止性能型路线，转为机制分析型论文。
- 详细分析：`docs/06_writing/ccf_b_plus_submission_assessment.md`

## D115：M14-1 扩展 evidence audit 仍无 A/B gate，positive gate 分支保持 Hold

- 日期：2026-05-31
- 状态：已采纳
- 背景：M14-0 仅发现 C 级 source-local exact clue；M14-2 suppressor 只证明 active action-switch 中存在 `Monitor->Restore` harmful candidate-construction hazard。为了确认是否有更宽证据支持，M14-1 将 policy/checkpoint outcome labels 与 relation single-intervention rows 纳入统一 evidence dataset。
- 决策：新增对 `policy_checkpoint_outcome_rows.csv` 与 relation `single_intervention_rows.csv` 的 M14 evidence builder 兼容；运行 `runs/m14_evidence_dataset_seed702_expanded_m14_1` 和 `runs/m14_harmful_risk_suppressor_seed702_expanded_m14_1`。没有 A/B gate 前继续禁止 closed-loop、训练、runtime deployment、Stage 6 actor/action-head 集成和 leaderboard 协议。
- 结果：扩展 evidence 共 2358 rows，helpful/harmful/neutral 为 22/324/2012，gate candidates A=0、B=0、C=10。relation single-intervention default/mission/unseen 只新增 2 harmful 与 24 neutral，没有新增 helpful。扩展 suppressor 中 `transition` family 抓到 276/324 harmful 但抑制 1397 neutral，过宽；严格 `Monitor->Restore` signature 仍是 131 harmful、0 helpful、0 neutral，但 131/131 均来自 `hetero702_active`，仍是 candidate-construction hazard。
- 备选方案：把 C 级 exact clue 或 `Monitor->Restore` strict signature 推入 single-intervention/closed-loop；继续扩大训练；直接进入 leaderboard 评估。
- 影响：M14 positive gate 分支保持 Hold。后续若继续，只能做离线 evidence source 扩展或非常窄的手工 profile audit；当前不应消耗训练或大评估预算。

## D114：M14-2 suppressor 只支持高精度 harmful 诊断，不支持 runtime deployment

- 日期：2026-05-31
- 状态：已采纳
- 背景：M14-0 没有发现 A/B 级 positive gate，因此按低成本路线转向 harmful-risk suppressor。目标是判断已有 M13/M14 evidence 中是否存在可稳定识别 harmful replacements 的高精度签名，而不是主动提高 return。
- 决策：新增 `scripts/analyze_m14_harmful_risk_suppressor.py`，对 `runs/m14_evidence_dataset_seed702_initial/m14_evidence_rows.csv` 做 leave-one-run-label-out suppressor audit。当前只允许把 suppressor 作为离线风险诊断或 single-intervention follow-up 候选，不允许接入 runtime、closed-loop 或 actor/action head。
- 结果：`runs/m14_harmful_risk_suppressor_seed702_initial` 中，`transition` family 捕获 274/322 harmful 且 helpful suppressed 为 0，但同时抑制 1386 neutral rows，过宽；`action_type_target_role` 与 `action_type_transition` 捕获 131/322 harmful，helpful suppressed 0/22，neutral suppressed 0，主要对应 `Monitor->Restore` 高风险模式。
- 备选方案：选择最高 recall 的 broad `transition` suppressor 直接进入 runtime；忽略 suppressor 分析继续 positive selector；扩大闭环评估。
- 影响：M14 当前形成一个安全诊断结论：`Monitor->Restore` active replacement 是高精度 harmful source。后续人工复核确认 131/131 rows 全部来自 active-action-switch、blue_agent_0、rank_1、`restricted_zone_a_subnet`，因此它是 candidate-construction hazard，不是 runtime suppressor 证据。M14 仍不进入训练、大评估或 runtime deployment。

## D113：M14 采用 evidence-gated overlay，M14-0 无 A/B gate 前禁止大实验

- 日期：2026-05-31
- 状态：已采纳
- 背景：M12/M13 已证明 Hetero/relation signal 有局部影响，但直接进入 actor、action credit 或 broad selector 容易产生 mixed/harmful evidence、tiebreak overuse、role/intent surface rotation 或 cross-checkpoint 失效。用户要求执行 M14，同时强调不要轻易做大规模实验、注意实验效率。
- 决策：M14 改为 `Hetero Evidence-Gated Graph-HMARL`，即 M8 actor 仍给出 baseline action，Hetero/entity/context evidence 只作为 conservative overlay 的证据裁判。先执行离线 M14-0 evidence dataset，再按 A/B/C/D 评级决定是否允许 single-intervention 或 tiny closed-loop；没有 A/B gate 前禁止训练、Stage 6 actor/action-head 集成和 leaderboard 协议。
- M14-0 结果：`runs/m14_evidence_dataset_seed702_initial` 合并 2332 rows，其中 helpful/harmful/neutral 为 22/322/1988；gate candidates 为 A=0、B=0、C=10。C 级 clue 仍是 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 与 `DeployDecoy office_network_subnet_server_host_1->DeployDecoy office_network_subnet_user_host_4` 等 source-local exact profiles。
- 备选方案：直接训练 Hetero actor；扩大 relation gate 系数搜索；把 exact transition clue 放入 closed-loop selector；直接跑 leaderboard `100 episodes x 500 steps`。
- 影响：M14 下一步只能推进离线 harmful-risk suppressor 或扩展已有 evidence audit。M8 dynamic personalized 继续作为论文主线 fallback；M14 暂时是高价值诊断/潜在 overlay 支线，而非主线替代。

## D001：使用 `/home/waylandlee/cc4` 作为 CAGE4 源码目录

- 日期：2026-05-25
- 状态：已采纳
- 背景：完整 CAGE4 源码仓库已经位于 `/home/waylandlee/cc4`。
- 决策：本实验项目通过 `PYTHONPATH` 引用 `/home/waylandlee/cc4`，不在项目内部再次克隆或复制 CAGE4。
- 备选方案：克隆到 `third_party/cage4`；全局安装 CAGE4；复制所需模块。
- 影响：项目保持轻量，避免源码重复；所有脚本需要保证 `/home/waylandlee/cc4` 在 `PYTHONPATH` 中。

## D002：优先使用已有 `cc4` conda 环境

- 日期：2026-05-25
- 状态：已采纳
- 背景：系统中已经存在名为 `cc4` 的 conda 环境。
- 决策：初期开发和实验统一使用 `cc4` 环境。
- 备选方案：新建 `cage4` 环境；安装依赖到 base 环境。
- 影响：启动更快；后续如需新增训练依赖，应明确记录依赖变更。

## D003：在 `docs/` 内集中管理项目文档

- 日期：2026-05-25
- 状态：已采纳
- 背景：项目需要持续维护设计、接口、实验、文献和写作材料。
- 决策：采用结构化 `docs/` 目录，包括 `00_project_management`、`01_design`、`02_cage4_interface`、`03_implementation`、`04_experiments`、`05_literature` 和 `06_writing`。
- 备选方案：所有 Markdown 平铺存放；单独建立文档仓库。
- 影响：项目上下文与代码库保持同位置管理，每类文档都有明确用途。

## D004：安装 `$cage4-experiment-doc-sync` 用于实验后文档同步

- 日期：2026-05-25
- 状态：已采纳
- 背景：项目需要形成固定流程，保证每次实验后同步更新实验记录和相关项目文档。
- 决策：在 `$CODEX_HOME/skills` 下创建并安装 Codex skill `$cage4-experiment-doc-sync`，并创建 `docs/04_experiments/experiment_records.md` 作为持续实验记录文件。
- 备选方案：依赖人工提醒；只更新 `results_summary.md`；将实验记录放在项目外部。
- 影响：每次 smoke test、基线、训练、评估、消融和失败实验后，Codex 都应追加实验记录并同步相关文档。

## D005：保护 `/home/waylandlee/research-proposal/research-proposal` 目录不被本项目修改

- 日期：2026-05-25
- 状态：已采纳
- 背景：`/home/waylandlee/research-proposal/research-proposal` 存放开题/论文相关材料，与 Graph Entity-HMARL 实验工程分离。
- 决策：执行 Graph Entity-HMARL 项目时，不修改 `/home/waylandlee/research-proposal/research-proposal` 中的任何文件；如确需参考，只能只读读取。
- 备选方案：允许实验文档同步到该目录；在两个项目目录间共享写入。
- 影响：所有代码、配置、实验记录和项目文档更新都限制在 `/home/waylandlee/research-proposal/cage4-eahmarl` 及项目 skill 目录内。

## D006：完整 M7 前先加固 Mission-aware Preference 与个性化头

- 日期：2026-05-26
- 状态：已采纳
- 背景：M7 pilot 证明批量实验框架可运行，但 H-MARL 存在明显 intent collapse，且旧泛化 gap 使用不同 eval seed，容易混入环境随机性。
- 决策：在完整 M7 前增加 M7-Preflight-2，优先实现 paired eval seed group、history preference、personalized actor heads、intent entropy、preference violation 和 restore/traffic-control rate。
- 备选方案：直接运行完整 M7；只扩大训练预算；只保留 Graph-HMARL 当前实现。
- 影响：完整 M7 的结果解释会更稳；同时需要在正式实验前继续处理 `mission_critical_block` 干预偏高的问题。

## D007：完整 M7 前增加 traffic-control action-selection guard

- 日期：2026-05-26
- 状态：已采纳
- 背景：`m7_preference_pilot` 显示 Graph-HMARL personalized history 组合表现最好，但依赖 rule mediator 拦截 `mission_critical_block`。第一次 M7-Preflight-3 scoring 试跑也显示，仅增加 preference vector 和 scoring terms 不足以让短训练策略自动避开关键区域 Block。
- 决策：保留 `history_legacy` 作为 current 对照；增强版 `history` 增加 traffic-control tolerance、critical block tolerance、近期 traffic conflict/restore overload 统计，并在 action selection 阶段启用仅针对关键区域 BlockTrafficZone 的 preference action mask guard。
- 备选方案：直接实现复杂 top-k scoring mediator；只在 mediator 事后修复；直接扩大训练预算等待策略学习。
- 影响：安全性指标更可控，`m7_scoring_pilot` 中 mission critical block 与 mediator traffic 干预降为 0；但 return 略低且出现少量 Restore 替代行为，完整 M7 前仍需诊断性能代价。

## D008：完整 M7 前暂不采用单纯 hard guard 或简单 soft penalty 作为最终 action-selection 机制

- 日期：2026-05-26
- 状态：已采纳
- 背景：`m7_action_selection_pilot` 比较了 `history_legacy`、hard preference guard 和 `history_soft` logit penalty。三组都保持 invalid action rate、mission critical block rate 和 mediator intervention rate 为 0.0，但 hard guard 与 soft penalty 的平均 return 均从 -75.0 降至 -98.3333。
- 决策：当前 hard guard 和简单 soft penalty 只作为安全约束与诊断工具，不作为成熟算法核心的最终 action-selection 方案。完整 M7 前优先实现 preference-aware top-k candidate mediator 或 action preference loss，使危险动作被替换为低代价、可解释的候选动作，而不是简单地触发 AllowTrafficZone/Restore 替代链。
- 备选方案：直接扩大完整 M7；继续提高 hard/soft penalty 权重；只依赖 rule mediator 事后修复。
- 影响：项目继续停留在 M7 前的算法核心成熟化阶段，不直接扩大正式预实验；下一轮验收重点是保持 `mission_critical_block_rate=0.0` 的同时降低 return 损失和 Restore/Allow 替代率。

## D009：top-k mediator 仅作为评估期诊断工具，No-Go 后转向训练期偏好引导

- 日期：2026-05-26
- 状态：已采纳
- 背景：`m7_topk_mediator_pilot` 已实现 evaluation-only `ScoringMediator`，并在 paired pilot 中与 `history_current`、`hard_guard` 对照。结果显示安全指标达标，`topk_mediator` 平均 return 与 current 同为 -75.0，但 `topk_mediator_replacement_rate=0.0`，没有实际候选替换事件。
- 决策：top-k mediator 保留为评估期诊断和 safety backstop 机制，但不作为进入完整 M7 的 Go 依据。下一阶段优先实现 action preference loss 或训练期 preference-aware logit shaping，使策略本身减少高风险候选，而不是只在评估期通过 mediator 事后修复。
- 备选方案：把 top-k mediator 直接接入训练；扩大完整 M7；把 `topk_mediator` 与 current 相同 return 误判为成功。
- 影响：完整 M7 继续暂停；后续 pilot 的 Go 条件除了安全达标，还必须观察到偏好机制对动作分布或 mediator 替换行为产生可解释影响。

## D010：action preference loss No-Go 后先修复 penalty 信号，再做系数敏感性

- 日期：2026-05-26
- 状态：已采纳
- 背景：`m7_action_preference_loss_pilot` 已实现训练期 `action_preference_loss`，并完成 current、hard guard、top-k mediator 和 preference-loss 四组 paired pilot。结果显示安全指标达标，但 `preference_loss` 平均 return 为 -98.3333，与 hard guard 相同，低于 current/top-k 的 -75.0；训练日志显示 `loss_pref=0.0`、`weighted_loss_pref=0.0`、`preference_penalty_active_rate=0.0`。
- 决策：当前不进入 `pref_loss_coef=0.01/0.05/0.1` 系数敏感性，也不进入完整 M7。下一步先修复 `history_soft` / action penalty 信号构造，使训练期出现非零、可解释且不过强的 preference penalty；训练 run 必须写出 `metrics.csv` 并由聚合器读取 `mean_pref_loss_coef` 与 `mean_pref_loss_value`。
- 备选方案：直接调大 `pref_loss_coef`；把本轮 safety 达标误判为 Go；直接扩大完整 M7；只依赖 top-k mediator 或 rule mediator 事后兜底。
- 影响：完整 M7 继续暂停；Action Preference Loss Pilot 的成功标准从“参数存在”提高为“训练信号非零、动作分布变化可观察、return 不低于 -85.0 且安全指标达标”。

## D011：penalty 信号修复成功但 action preference loss 仍 No-Go

- 日期：2026-05-26
- 状态：已采纳
- 背景：`m7_action_preference_loss_pilot_v2` 修复了 `history_soft` penalty 信号，并修正 PPO update 分布口径。诊断训练显示 `loss_pref=0.1938`、`weighted_loss_pref=0.00969`、`preference_penalty_active_rate=0.00661`；正式 v2 pilot 中 `preference_loss` 训练均值 `mean_pref_loss_value=0.1813`、`mean_weighted_loss_pref=0.00907`、`mean_preference_penalty_active_rate=0.00450`，训练动作分布确实改变。但 evaluation mean return 仍为 -98.3333，与 hard guard 相同，未达到 -85.0 的 Go 条件。
- 决策：认为 Preflight-7 解决了“无信号”问题，但没有证明 action preference loss 机制成熟。当前不进入完整 M7，也不做 `pref_loss_coef=0.01/0.05/0.1` 系数敏感性；下一阶段转向更显式的 preference-aware logit shaping 或 reward-side preference shaping。
- 备选方案：把非零 preference loss 误判为 Go；直接做系数敏感性；继续扩大完整 M7；只保留当前 preference loss 作为最终机制。
- 影响：完整 M7 继续暂停；后续 Go 条件必须同时包含训练信号、evaluation return、安全指标、intent entropy 和动作分布解释，而不是只看 `loss_pref > 0`。并行复核还指出两个下一阶段优先风险：训练期 mediator 改写动作后不能继续用采样前 old log_prob 更新 mediator 后动作；`history_soft` 是否继承 `history` 的 authority hard block 也需要明确，否则部分 traffic 动作会在 penalty 前被硬屏蔽。

## D012：完整 M7 使用隔离 ready 配置并进入 Go 状态

- 日期：2026-05-27
- 状态：已采纳
- 背景：v4 action-selection、preference loss 系数、H-MARL/head 和 Graph/entity readiness 均已完成小规模 paired pilot。`m7_action_preference_loss_pilot_v4` 中 preference-loss evaluation return 回到 -75.0，invalid action rate 与 mission critical block rate 均为 0.0；`m7_preference_loss_coef_pilot` 显示 `pref_loss_coef=0.01/0.05/0.1` 均安全且 return 稳定；`m7_hmarl_head_readiness_pilot` 显示 Graph-HMARL personalized dynamic 组合优于 Graph-HMARL shared head；`m7_graph_entity_readiness_pilot` 显示 dynamic/static/entity-lite graph 消融均安全达标。`configs/m7_full_experiment_ready.json` 的 dry-run 已展开 360 条命令并通过。
- 决策：完整 M7 不使用历史 `m7_pre_experiment.json` 直接运行，而使用隔离配置 `configs/m7_full_experiment_ready.json` 与 tag `m7_full_ready`。进入完整 M7 的前置门控已达标，但本阶段按任务要求停止在完整 M7 启动前；真实运行前应先执行 `--limit 1` rehearsal，再运行完整矩阵和聚合。
- 备选方案：继续暂停并做更多 readiness pilot；直接覆盖历史 `m7` tag；只运行旧 `m7_pre_experiment.json`；把 readiness pilot 误写成最终论文级证据。
- 影响：项目现在可以进入完整 M7，但 readiness 结果仍只说明“进入完整 M7 的条件满足”，不能写成 Graph Entity-HMARL 已最终优于所有基线。完整 M7 完成后，才可判断多 seed safety、return、intent、preference loss 和 graph/entity 消融证据是否足够支撑 M8 与论文级结论。

## D013：完整 M7 v2 完成但不进入 M8

- 日期：2026-05-27
- 状态：已采纳
- 背景：`m7_full_ready_v2` 已完成完整 M7 ready matrix 的真实运行与聚合，包含 27 个训练 run、324 个 evaluation run、9 个 baseline run 和 243 个 paired generalization gap。所有 run status 为 `completed`，evaluation checkpoint load success 最小值为 1.0。Graph-HMARL personalized graph 组在 default 场景下优于 sleep/rule/flat baselines，preference-loss 训练信号也保持非零。
- 决策：完整 M7 v2 只判定为“实验框架闭环成功、算法证据 M8 No-Go”。当前不进入 M8，不扩大论文级实验。下一阶段进入 M7-Fix targeted pilot，优先修复 `mission_preference_shift` 下的 mission critical block，并复核 train seed 703 的 intent entropy 不稳定。
- 备选方案：把 default 场景优势视为 Go 并直接进入 M8；忽略 mission preference shift；继续扩大 seed 数而不修复安全失败；回退到只报告 readiness pilot。
- 影响：项目结论边界更清楚：完整 M7 证明了框架可复现运行、消融可聚合、Graph-HMARL 主线有性能信号，但也暴露了偏好转移安全性和 intent 稳定性不足。后续报告应把这些失败作为算法成熟化方向，而不是掩盖或淡化。

## D014：M7-Fix targeted pilot 部分通过但不创建完整 M7 v3

- 日期：2026-05-27
- 状态：已采纳
- 背景：`m7_fix_targeted_pilot` 已完成 80 个 targeted run 和聚合。shifted family preference 修复后，`mission_preference_shift` 下 dynamic/entity_lite/static 的 mission critical block rate 全部降为 0.0，说明完整 M7 v2 中 seed 702 的偏好转移安全失败已经被定位到 preference mode 映射退化问题。但 `intent_entropy_coef=0.02` 与 no-bonus 对照基本一致，train seed 703 的 evaluation intent entropy 仍低于 1.2。
- 决策：保留 shifted family preference 作为后续主线修复；不创建 `configs/m7_full_experiment_ready_v3.json`，也不进入 M8。下一阶段继续做更小规模 seed 703 intent stability repair，而不是扩大完整实验。
- 备选方案：只看 critical block 已为 0.0 就进入 M7 v3；把 `intent_entropy_coef=0.02` 写成有效；改用 entity-lite 或 static 作为主线；直接扩大 M8。
- 影响：项目现在的 M7-Fix 证据边界是“偏好转移 safety 修复成功，intent 稳定性仍未成熟”。后续 claim 必须把这两个结论分开写，不能把 safety 修复泛化成完整算法成熟。

## D015：Seed 703 intent stability repair No-Go，转向结构性 intent 机制

- 日期：2026-05-27
- 状态：已采纳
- 背景：本轮完成 `m7_intent_stability_seed703_diagnostic`、`m7_intent_stability_seed703_entropy_probe` 和 `m7_intent_stability_seed703_balance_pilot`。诊断评估显示 dynamic seed 703 的 `mean_intent_prob_entropy` 约 1.7724，接近 6 intent 均匀分布上限，但 deterministic argmax 的 evaluation `intent_entropy` 只有约 1.01-1.03，`mean_eval_intent_top1_margin` 约 0.16。`intent_entropy_coef=0.05/0.10` 与低温 balance/margin 正则均未提升 argmax intent entropy。
- 决策：判定 seed 703 intent stability repair 为 No-Go；不运行 `m7_intent_stability_confirm.json`，不创建完整 M7 v3，不进入 M8。下一阶段从结构性 intent 机制入手，包括 mission-phase-aware intent prior、per-agent responsibility prior、action-type responsibility regularizer，或可解释的低 margin deterministic tie-break。
- 备选方案：继续盲扫 entropy/balance/margin 系数；通过 stochastic evaluation 提高 entropy；忽略 seed 703 进入完整 M7 v3；直接降级到 entity-lite/static 主线。
- 影响：项目保留 shifted family preference 和 dynamic graph 作为当前修复主线，但 intent 稳定性成熟化不能再只靠标量 entropy bonus。后续实验必须同时报告 soft intent probability 诊断和 deterministic selected-intent 诊断，避免把高 probability entropy 误读为 argmax 行为稳定。

## D016：采用低 margin deterministic responsibility tie-break，进入完整 M7 v3 ready 状态

- 日期：2026-05-27
- 状态：已采纳
- 背景：D015 后继续做 seed 703 专项修复。aggressive `action_responsibility` tie-break 能提高 selected-intent entropy，但 default/host/mission shift return 崩塌到约 -1269.5/-1288.0/-1301.5，说明 action-aware 强制重排会破坏策略动作价值。保守 `responsibility` tie-break 只在低 margin candidate intent 内按 agent responsibility 做确定性选择，`intent_tiebreak_margin=0.07` 的 seed703 pilot 和 seed702/703 confirm 均通过。confirm 中 seed 703 三个场景 `intent_entropy` 为 1.3435/1.3461/1.3326，invalid action rate、mission critical block rate、mediator intervention rate 均为 0.0；seed 702 return 未被拖垮。
- 决策：完整 M7 v3 采用 deterministic `intent_selection_mode=responsibility`、`intent_tiebreak_margin=0.07` 作为 personalized preference-loss 主线的 evaluation intent selection 修复；shared head、history current 与 hard guard 对照继续使用 argmax。创建 `configs/m7_full_experiment_ready_v3.json`，使用隔离 tag `m7_full_ready_v3`，并通过 360 条命令 dry-run。
- 备选方案：继续盲扫 entropy/balance/margin 系数；采用 aggressive `action_responsibility`；改用 stochastic evaluation 提高 entropy；忽略 seed 703 直接进入 v3；把 shared/current/hard guard 对照也应用 tie-break。
- 影响：该决策当时使项目进入完整 M7 v3 ready 状态；后续 D017 已记录真实完整 M7 v3 完成。报告中仍必须说明该机制解决的是低 margin argmax 固定，而不是证明每个 agent 内部都有丰富 intent 切换；per-agent top1 share 和 collapse count 仍需要作为解释边界保留。

## D017：完整 M7 v3 Go，进入 M8 讨论与证据整理

- 日期：2026-05-27
- 状态：已采纳
- 背景：`m7_full_ready_v3` 已完成真实完整矩阵运行与聚合。聚合结果为 `rows=360`、`train_rows=27`、`eval_rows=324`、`baseline_rows=9`、`gaps=243`；所有 run status 为 `completed`，evaluation checkpoint load success 最小值为 1.0。Graph-HMARL personalized dynamic 主线 36 个 eval row 的 invalid action rate、mission critical block rate 和 mediator intervention rate 均为 0.0，seed 703 四个场景 intent entropy 为 1.3435/1.3435/1.3461/1.3326。
- 决策：判定完整 M7 v3 为 Go，可以进入 M8 讨论、证据整理和下一阶段实验设计。M8 不应直接无约束扩大规模，而应围绕 v3 的已验证结论和边界条件建立 claim-evidence 表。
- 备选方案：把 M7 v3 写成最终论文级定论；仅按最高 return 选择 entity_lite；忽略 shared-head collapse；继续停留在 M7 targeted pilot；直接扩大 seed 数而不修正 `unseen_seed_eval` 语义。
- 影响：后续报告可写“personalized Graph-HMARL preference-loss 系列整体优于 flat/shared/baseline，且 v2 的 mission shift safety 与 seed 703 intent 稳定性阻塞已在主线 dynamic 中解除”。但不得写成“dynamic graph 全面优于 entity-lite”或“每个 agent 都学到丰富 intent 切换”。M8 必须复核 dynamic/entity_lite trade-off、tie-break 依赖、shared-head collapse，并修正或明确真实 unseen seed 泛化设置。

## D018：M8 先冻结 claim-evidence，并用 seed offset 修正 true unseen 语义

- 日期：2026-05-27
- 状态：已采纳
- 背景：用户要求按阶段推进到 M8 最终 Go/No-Go。M7 v3 已经 Go，但历史 `unseen_seed_eval` 与 `default_eval` 使用相同 actual eval seeds 且无 observation perturbation，不能支持“真实未见随机种子泛化”。同时 M7 v3 暴露出 dynamic/entity_lite trade-off、tie-break 依赖和 shared-head collapse 等边界。
- 决策：M8 不直接扩大完整实验，先创建 `docs/04_experiments/m8_claim_evidence.md` 冻结可宣称/待验证/禁止宣称的结论；在配置层新增 `scenario_eval_seed_offsets`，使 M8 中 `unseen_seed_eval` 可在同一 logical eval group 下使用不同 actual eval seed，例如 `1701 -> 1801`；创建 `configs/m8_targeted_graph_tradeoff.json`、`configs/m8_tiebreak_sensitivity.json` 和 `configs/m8_shared_head_collapse.json` 作为第一批 targeted 小矩阵。
- 备选方案：继续沿用 M7 v3 的 `unseen_seed_eval` 语义；直接扩大 train/eval seeds；只按最高 return 选择 entity_lite；跳过 claim-evidence 表直接写论文结论。
- 影响：M8 的第一阶段目标变为证据整合和 targeted 验证。只有当 true unseen、graph trade-off、tie-break sensitivity 和 shared-head collapse 小矩阵通过后，才进入 M8 main 扩大实验；M7 v3 历史 `unseen_seed_eval` 仍只能解释为 paired no-perturb 一致性检查，不能回溯改写为真实泛化证据。

## D019：M8 targeted Go 后先冻结判定协议，再进入 GAT 资格与 M8 main

- 日期：2026-05-28
- 状态：已采纳
- 背景：M8 targeted 三组小矩阵均已运行并聚合。true unseen seed 协议、graph-mode trade-off、tie-break sensitivity 和 shared-head collapse 均达到 targeted Go，但这些仍不是论文级统计证据。继续扩大前必须冻结 primary/secondary metrics、统计口径、删减标准、tie-break margin 与 baseline tuning 规则。
- 决策：新增 `docs/04_experiments/m8_decision_protocol.md` 作为 M8 main 前判定协议；RuleBaseline 在 final eval 前冻结为告警优先级、重复告警 Remove、告警清除后一次 Restore、mission-critical Allow 和非关键 Block 的可解释规则；聚合器新增 `*_statistics.csv` 和 `*_failure_cases.csv`；创建 `configs/m8_gat_qualification.json` 先判定 GAT 是否进入主表，再使用 `configs/m8_main_candidate.json` 作为 M8 main 候选矩阵。
- 备选方案：直接运行 M8 main；继续开放式优化 GAT 或 top-k mediator；根据 main 结果再调整判定阈值；继续让 RuleBaseline 保持过弱基线。
- 影响：项目进入“消融驱动成熟化与删减判定”阶段。GAT、top-k mediator、entropy/balance/margin 正则等模块必须通过证据决定保留/降级；M8 main 开始后不得再根据 final eval 结果调整 `intent_tiebreak_margin=0.07`、`pref_loss_coef=0.05` 或 RuleBaseline。

## D020：GAT qualification No-Go，M8 main final 删除 GAT 主表项

- 日期：2026-05-28
- 状态：已采纳
- 背景：`m8_gat_qualification` 完成 36 个 run 并聚合：4 个 train、32 个 eval、24 个 paired gaps。simple encoder 在 default/unseen 的 mean return 分别为 -447.500/-435.125，mean intent entropy 约 1.558，critical/mediator 均为 0.0；GAT 在 default/unseen 的 mean return 分别为 -528.750/-588.250，mean intent entropy 约 1.122，critical/mediator 均约 0.009。GAT failure cases 为 16 行，包含 mission critical block、mediator intervention、intent collapse 与 tiebreak overuse。
- 决策：判定 GAT 在当前 subnet-level CAGE4 图和训练预算下 No-Go，不进入 M8 main 主表。创建 `configs/m8_main_final.json`，从 candidate 矩阵中删除 `graph_hmarl_personalized_dynamic_gat_history_pref_loss_tiebreak007`；GAT 只保留为附录/失败案例候选。
- 备选方案：继续调 GAT heads/rounds；把 GAT 保留到 M8 main 主表；忽略 GAT 的 safety/intent 失败只看可运行性；删除所有 graph 模块。
- 影响：M8 main final 聚焦 simple encoder 下的 flat/H-MARL/baseline、shared vs personalized、no preference、entity_lite/static/dynamic graph-mode 消融。最终主线不再把 GAT 作为贡献候选，除非后续单独设计拓扑扰动或更大图结构任务。

## D021：M8 main final 先执行 reduced first-pass，而不是直接跑 855 条全量矩阵

- 日期：2026-05-28
- 状态：已采纳
- 背景：`configs/m8_main_final.json` 已冻结，但全量预计 855 条命令，直接运行成本过高。用户要求将 M8 main final 简化为更少轮实验。已新增并完成 `configs/m8_main_final_reduced.json`：train seeds 701/702、eval seed groups 1701/1702、三个场景和四个学习对照，加上 sleep/random/rule baselines，共 62 runs。聚合结果为 `rows=62`、`train_rows=8`、`eval_rows=48`、`baseline_rows=6`、`gaps=32`，所有 run status completed。
- 决策：M8 main final 的执行顺序改为先跑 reduced first-pass。当前不直接恢复 855 条全量矩阵；下一步基于 reduced 结果设计 M8 main v2 compact confirm，优先扩大 Graph-HMARL dynamic personalized，并保留 entity-lite、flat MAPPO、flat H-MARL shared 和必要 baseline 作为对照。
- 备选方案：继续直接运行 855 条全量矩阵；只报告 targeted 结果并跳过 main；只保留 Graph-HMARL dynamic 而删除所有对照；按 reduced 单次结果直接写论文最终结论。
- 影响：实验成本显著降低，且模块删减更有依据。Reduced 结果显示 Graph-HMARL dynamic personalized 在 default/mission/unseen 三场景 return 和 safety 上是当前最强候选；entity-lite 有 return 信号但存在 critical/mediator 与 intent collapse failure cases；flat/shared 明显较弱。该结果仍不是最终论文统计规模，后续必须用 compact confirm 验证 dynamic 的 true unseen 方差和置信区间。

## D022：M8 main v2 采用 compact core，不恢复 855 条全量矩阵

- 日期：2026-05-28
- 状态：已采纳
- 背景：用户要求将 M8 main final 全量实验继续简化为更少轮实验。初版 `configs/m8_main_v2_compact_confirm.json` dry-run 展开 189 条命令并通过测试，但真实运行显示 `graph_hmarl_shared_dynamic_history_pref_loss` 的图评估单条约 8-9 分钟且高 CPU。该问题不是挂死，而是 shared dynamic 图对照本身成本过高。随后创建并完成 `configs/m8_main_v2_compact_core.json`：159 runs 全部 completed，聚合 `rows=159`、`train_rows=15`、`eval_rows=135`、`baseline_rows=9`、`gaps=90`、`statistics_rows=18`、`failure_rows=63`。
- 决策：正式 M8 main v2 采用 compact core 作为少轮核心确认结果，不恢复 `configs/m8_main_final.json` 的 855 条全量矩阵。Graph-HMARL dynamic personalized 保留为当前论文主线候选；Graph-HMARL entity-lite personalized 保留为强 return/trade-off 消融；entity-lite H-MARL、flat H-MARL shared 和 flat MAPPO 仅保留最小对照；过重 shared dynamic 图对照不再进入主表。
- 备选方案：继续等待初版 compact confirm 跑完；恢复 855 条 full final；删除 entity-lite 图消融；只报告 reduced 结果；只以 return 选择 entity-lite 作为主线。
- 影响：项目进入“论文主表候选冻结 + 针对性补跑”阶段。可写的主线结论是：Graph-HMARL dynamic 在 compact core 中三场景均衡最好（overall eval mean return -187.704，default/mission/unseen 为 -190.667/-184.111/-188.333，critical/mediator 0.0，未进入 failure cases）。仍需保留边界：sleep baseline 在短预算下很强（-210.417），Graph-HMARL entity-lite default return 更高（-164.111）但 true unseen 降到 -234.667，dynamic 不是所有单场景最高 return 模块。

## D023：M8 paper table confirm 冻结最终主表候选，不再扩大弱对照

- 日期：2026-05-28
- 状态：已采纳
- 背景：`m8_main_v2_compact_core` 已经足以删减明显弱模块，但用户要求进一步把 M8 main final 全量实验简化为更少轮实验。为避免恢复 855 条全量矩阵，新增 `configs/m8_paper_table_confirm.json`，只保留 Graph-HMARL dynamic personalized、Graph-HMARL entity-lite personalized 和 sleep/rule baselines。该实验 48 runs 全部 completed，聚合 `rows=48`、`train_rows=6`、`eval_rows=36`、`baseline_rows=6`、`gaps=24`、`statistics_rows=8`、`failure_rows=6`。
- 决策：将 M8 paper table confirm 作为主表候选冻结实验。Graph-HMARL dynamic personalized 冻结为论文主线候选：overall eval mean return -153.833，default/mission/unseen 为 -142.167/-152.333/-167.000，critical/mediator 0.0，未进入 failure cases。Graph-HMARL entity-lite personalized 保留为强消融：overall -167.944，true unseen -208.000，且 6 行 failure cases。sleep/rule 保留为强基线，flat/shared/GAT/random 不再扩大。
- 备选方案：恢复 855 条 full final；继续扩大 flat/shared 对照；只用 compact core 不做最终候选确认；按 entity-lite 的部分场景 return 把它升为主线；删除 sleep/rule 强基线。
- 影响：项目进入论文表格与模块删减表整理阶段。最终写作应把 dynamic 写成“当前稳健主线”，把 entity-lite 写成“轻量图/高 return 但 unseen/failure 边界更窄的强消融”，把 sleep/rule 写成短预算解释边界。后续若补实验，只能围绕 dynamic/entity-lite/sleep/rule 做同口径小规模确认，不再恢复 full final 或扩大已删减模块。

## D024：阶段 0-6 审计完成，M8 判定链路进入论文写作入口

- 日期：2026-05-28
- 状态：已采纳
- 背景：用户要求按照阶段安排持续执行到阶段 6，并在过程中诊断和解决问题。项目内存在早期实现阶段 0-6 和 M8 判定协议阶段 0-6 两套编号；当前与论文级 readiness 最相关的是 `docs/04_experiments/m8_decision_protocol.md` 中的 M8 阶段 0-6。
- 决策：新增 `docs/00_project_management/phase_0_6_completion_audit.md` 作为完成度审计入口。审计确认 M8 阶段 0/0.5/1/2/3/4/5/6 均有当前证据支撑：claim-evidence、判定协议、RuleBaseline/GAT/聚合器成熟化、targeted 与 GAT 资格预审、reduced/compact/confirm 执行路径、statistics/gap/failure-case 表、模块删减表和论文故事线冻结。早期实现阶段 0-6 也均已有代码、测试和文档证据。
- 备选方案：仅按任务板勾选判定完成；只审计 M8 阶段不审计早期实现阶段；恢复 855 条 full final 作为“阶段完成”证明。
- 影响：阶段 0-6 可以判定为执行完成。下一步不应继续扩大已删减模块，而应进入论文正文撰写；若需要补实验，只围绕 dynamic/entity-lite/sleep/rule 做同口径小规模确认。

## D025：M8 结果封存后启动 M9 创新升级，先做 Learnable Responsibility Router

- 日期：2026-05-29
- 状态：已采纳
- 背景：M8 paper table confirm 已经冻结当前论文主线候选，但当前 responsibility tie-break 仍是 deterministic evaluation-time selection，容易被审稿人认为偏 heuristic；当前图结构也仍是 entity-derived subnet-level graph，而不是完整 heterogeneous cyber entity graph。用户要求在封存现有结果后进入真正提升创新性的阶段。
- 决策：M9 分两条主线推进，但不平均用力。第一优先级是 Learnable Responsibility Router：把 agent responsibility 从 fixed evaluation-time tie-break 升级为可学习 intent prior，并用 seed703 pilot 判断能否替代 fixed tie-break。若 LRR 成功，再在此基础上推进 Heterogeneous Cyber Entity Graph；若 LRR 不成功，则停止扩大 LRR，直接转向 hetero graph。M8 frozen baseline 保持不变，M9 结果不得回写为 M8 主表结论。
- 备选方案：直接同时实现 LRR 与 hetero graph；先做 hetero graph；继续写论文不做创新升级；把 deterministic tie-break 直接包装成主创新。
- 影响：项目进入 M9 创新探索阶段。当前已完成 LRR 最小实现和 quick smoke，但 quick run 只证明接口闭环，不能作为算法 Go 证据。下一步必须运行完整 `m9_lrr_seed703_pilot`，以 intent entropy、collapse count、return、critical/mediator safety 和 router 可解释性共同判定 LRR 是否进入 confirm。

## D026：Learnable Responsibility Router 判定为 No-Go，不进入主线 confirm

- 日期：2026-05-29
- 状态：已采纳
- 背景：`m9_lrr_seed703_pilot` 已完成 17 runs，包含 argmax、fixed tie-break、LRR alpha0.5 和 sleep/rule baseline。聚合显示 LRR alpha0.5 overall return -157.5，弱于 argmax -151.0 和 fixed tie-break -154.25；mean intent entropy 1.302，也低于 argmax/fixed 的约 1.312；mission shift return 从 fixed 的 -195 降到 -218。随后 `m9_lrr_prior_diagnostic` 测试 alpha0.25/0.5 + weak responsibility prior，仍未超过 fixed tie-break。
- 决策：LRR 当前不进入 confirm，不作为 M9 主贡献。保留 `ResponsibilityRouter`、CLI、checkpoint 和聚合字段，作为已实现但未通过 Go/No-Go 的可复现实验模块；论文中如果提及，只能作为附录尝试或未来工作，而不能包装成已成功替代 deterministic tie-break 的算法贡献。
- 备选方案：继续扩大 LRR seed；调更多 alpha/prior 系数；把 quick smoke 的 entropy 改善当作成功；把 fixed tie-break 与 LRR 叠加后写成新模块。
- 影响：避免把弱学习信号扩大成论文风险。M9 继续转向 Heterogeneous Cyber Entity Graph；当前 M8 frozen dynamic 主线保持不变。

## D027：`hetero_entity` 图进入结构候选，但 confirm 暂不支持替代 M8 dynamic 主线

- 日期：2026-05-29
- 状态：已采纳
- 背景：M9 已实现 `graph_mode=hetero_entity`，把 subnet、host、blue agent 和 mission phase 作为显式节点，并用 edge feature 区分 self、host-subnet、subnet traffic、agent-subnet 和 mission-subnet 关系。`m9_hetero_graph_prototype` 在 seed703 上显示 default return -110，优于 dynamic control -165；mission shift 接近，true unseen 略差，安全全 0。随后 `m9_hetero_graph_confirm` 扩展到 train seeds 702/703、eval groups 1701/1702 和四场景，36 runs 全部 completed，`failure_rows=0`。
- 决策：`hetero_entity` 保留为结构创新候选，但不替代 M8 dynamic 主线。confirm 中 hetero overall mean return -191.500，略差于 dynamic control -188.375；hetero default/host 略优，但 mission/unseen 略差；mean intent entropy 约 1.323，低于 dynamic 的约 1.523。下一步若继续优化 hetero graph，应优先诊断 seed702 下 traffic-control 固定行为和 typed node/edge feature 设计，而不是直接扩大最终表格。
- 备选方案：只看 seed703 prototype 把 hetero 写成主贡献；因 confirm 略差就删除 hetero 模块；直接叠加 LRR；立刻引入复杂 HGT/R-GCN。
- 影响：论文主线仍可回到 M8 frozen dynamic；hetero graph 可以作为“有创新潜力但当前未成熟”的候选方向。若后续要真正提升创新性，应做更细的异构图消融和失败诊断，而不是平均加模块。

## D028：M9 当前组合判定为不叠加 LRR 与 hetero graph

- 日期：2026-05-29
- 状态：已采纳
- 背景：用户原计划要求先做 LRR，若成功再在此基础上做 hetero graph；若 LRR 不成功，则直接做 hetero graph。当前 LRR 已 No-Go，hetero graph confirm 也只是结构候选而非主线 Go。
- 决策：当前不运行 LRR+hetero 组合矩阵，也不把 M9 模块强行加入最终主表。阶段 7/8 的写作策略应是：M8 dynamic personalized 继续作为可写论文 fallback；LRR 写成透明 No-Go；hetero graph 写成候选机制、附录诊断或未来工作，除非后续 seed702/typed-edge 修复后重新达到 Go。
- 备选方案：为了显得创新而组合两个未成熟模块；继续扩大无明确收益的实验；回头改写 M8 冻结结论。
- 影响：保持论文叙事清爽，避免“模块堆叠但贡献不清”的审稿风险。下一步的技术工作应只围绕 hetero graph 的失败原因做窄诊断，或者直接进入 M8 frozen 论文写作。

## D029：Hetero graph node/edge 消融显示 host-subnet only 不进入候选

- 日期：2026-05-29
- 状态：已采纳
- 背景：`m9_hetero_graph_confirm` 显示 `hetero_entity` 在 seed703/default 有收益，但整体没有超过 dynamic control，且 seed702 下出现 traffic-control 固定行为。为定位退化来源，新增 `hetero_host_subnet`、`hetero_host_subnet_agent`、`hetero_host_subnet_mission` 和 full `hetero_entity` 对照。
- 决策：`hetero_host_subnet` 不作为后续候选。`m9_hetero_graph_ablation` 完成 50 runs，dynamic control overall -171.406，`hetero_host_subnet` overall -245.156；agent/mission/full hetero 均约 -180.000，未超过 dynamic，也未修复 seed702 collapse。因此 host-subnet only 是明确 No-Go，agent/mission edge 也不能单独宣称为有效贡献。
- 备选方案：继续优化 host-subnet only；只看 full hetero 的 seed703 收益；直接扩大 hetero final 表；删除全部 hetero 代码。
- 影响：hetero graph 的论文角色进一步收缩为结构候选/诊断模块。若未来继续做 full heterogeneous graph，应重新设计 typed relation 和 credit assignment，而不是沿用 host-subnet only。

## D030：Relation-aware hetero encoder 有诊断收益但不进论文主表

- 日期：2026-05-29
- 状态：已采纳
- 背景：为缓解 seed702 的 traffic-control 固定行为，新增 relation-aware typed-edge encoder，使不同 edge type 使用不同消息变换。`m9_hetero_relation_pilot` 与 `m9_hetero_final_gate` 已完成并聚合。
- 决策：relation-aware hetero 不进入论文主表。它确实改善了 seed702 collapse 和 true unseen：pilot 中 relation true unseen -111.250，final gate 中 relation true unseen -122.500，均明显优于 hetero simple；但 default/mission return 退化，tiebreak rate 升到约 0.38-0.40，并触发 mission-critical block / mediator intervention。final gate 的 6 行 failure cases 全部来自 relation。
- 备选方案：只看 true unseen 收益把 relation 写成主贡献；继续扩大 relation seed；把 relation 与 LRR 叠加；删除 relation 实现。
- 影响：relation-aware encoder 保留为诊断和未来工作。论文主线继续采用 M8 dynamic personalized；hetero/relation 可用于说明项目诚实评估了更强异构实体图方向，但当前版本尚未满足安全和稳定门控。

## D031：M9 最终 gate 后冻结论文路线为 M8 dynamic 主线

- 日期：2026-05-29
- 状态：已采纳
- 背景：M9 已完成 LRR、hetero graph、node/edge 消融和 relation-aware typed-edge final gate。没有任何 M9 模块在 return、intent、safety 和 failure-case 四类指标上稳定超过 M8 frozen dynamic 主线。
- 决策：论文路线冻结为 M8 dynamic personalized 主线，Graph-HMARL entity-lite 作为强消融，sleep/rule 作为强基线。LRR、hetero graph、relation-aware encoder 不进入主表，只作为附录尝试、结构候选、失败诊断或未来工作。
- 备选方案：为了创新性强行加入 hetero/relation；继续调参直到某个指标超过 dynamic；恢复 855 条 M8 full final；推迟论文写作。
- 影响：项目现在达到可以写论文的状态，但创新性叙事必须克制：主贡献写成熟且证据稳定的模块，M9 写成透明探索边界。后续若要“真正再提升创新性”，应开新阶段重设 hetero typed-relation 机制，而不是继续在当前 relation 版本上扩大实验。

## D032：M10 重启创新增强，先做 Topology-aware Responsibility Router v2

- 日期：2026-05-29
- 状态：已采纳
- 背景：用户要求继续执行更详细的创新升级阶段计划。旧 M9 已证明 agent-embedding-only LRR 与当前 hetero/relation 版本均不足以进入主线；但当前 deterministic tie-break 仍有 heuristic 风险，多智能体分工也还不是 topology-conditioned learned assignment。
- 决策：启动 M10，先在 M8 dynamic frozen 主线上实现 `responsibility_router_mode=topology`。Router v2 在旧 LRR 的 agent embedding + policy features 之外加入 10 维 mission/preference context；Graph-HMARL 的 policy features 已包含 graph embedding，因此该机制可作为 topology-/mission-conditioned responsibility prior 的最小实现。新增 `configs/m10_topology_router_v2_pilot.json`，比较 argmax、fixed tie-break、旧 LRR、topology router alpha0.25/0.5 和 sleep/rule。当前只完成工程入口与 dry-run，不把它写作算法成功。
- 备选方案：直接继续扩大 M9 relation-aware hetero；重跑旧 LRR 更多 seed；把 deterministic tie-break 继续包装为主创新；同时叠加 router 与 hetero。
- 影响：M10 的下一步是正式运行 topology router v2 seed703 pilot，并按 return、intent entropy、collapse count、tiebreak dependency、failure rows 和 safety 指标判定 Go/No-Go。若 Router v2 仍 No-Go，停止扩大并转向 hetero/relation 稳定化重设。

## D033：Topology-aware Responsibility Router v2 No-Go，转向 hetero 稳定化重设

- 日期：2026-05-29
- 状态：已采纳
- 背景：`m10_topology_router_v2_pilot` 已完成 27 runs 并聚合，包含 argmax、fixed tie-break、旧 LRR、topology router alpha0.25/0.5 和 sleep/rule baseline。聚合为 `rows=27`、`eval_rows=20`、`baseline_rows=2`、`statistics_rows=22`、`failure_rows=0`。argmax overall return -151.00，fixed tie-break -154.25，旧 LRR -157.50；topology router alpha0.25 为 -197.75，alpha0.5 为 -224.75。alpha0.25 只略提高 intent entropy 但 return 全场景退化；alpha0.5 降低 collapse count 到约 2.55，但 action-selection diagnostics 显示 selected traffic-control rate 约 0.391，并导致 default、host perturb 和 true unseen 大幅退化。
- 决策：判定 Topology-aware Responsibility Router v2 为 No-Go，不进入 confirm，也不与 hetero/relation 模块叠加。保留实现、配置和诊断产物作为可复现实验记录；论文中不能把它写成成功替代 deterministic tie-break 的贡献。
- 备选方案：继续扫 router alpha/prior；只看 mission shift -179 的单场景改善进入 confirm；把 collapse count 降低误判为有效分工；强行与 hetero graph 组合。
- 影响：M10 的后续创新路线转向 Heterogeneous Cyber Entity Graph 稳定化重设。重点应从“给 router 加上下文”转向 typed relation credit assignment、traffic-control 偏置抑制、安全约束联合训练和可解释 relation ablation。M8 dynamic personalized 继续作为论文 fallback 主线。

## D034：Relation-safe encoder-side damping No-Go，转向训练级 relation credit

- 日期：2026-05-29
- 状态：已采纳
- 背景：M10 Router v2 No-Go 后，M11 实现 `SafetyAwareRelationGraphEncoder`，在 relation-aware typed-edge message passing 中对 mission-critical traffic relation message 做保守 damping，并新增 `graph_encoder=relation_safe`。`m11_hetero_relation_safe_pilot` 使用 train seeds 702/703、eval group 1703 和 default/mission/true unseen 三场景，对比 dynamic control、原 relation 和 relation_safe。实验完成 24 runs，聚合 `train_rows=6`、`eval_rows=18`、`statistics_rows=9`、`failure_rows=12`。dynamic control default/mission/unseen 为 -178.125/-184.375/-265.000 且 safety 0；relation 为 -235.625/-238.750/-116.875，true unseen 强但 critical/mediator 和 tiebreak overuse 失败；relation_safe 与 relation 指标基本等价，未降低 failure rows。
- 决策：判定 encoder-side `relation_safe` damping 为 No-Go，不进入 confirm，不作为论文主贡献。保留实现和配置作为可复现实验模块，用于说明轻量 message damping 不足以修复 relation-aware hetero。
- 备选方案：继续调 `traffic_risk_damping` 或 `min_gate`；只看 true unseen 收益继续扩大；把 relation_safe 与 Router v2 叠加；删除 hetero/relation 代码。
- 影响：下一阶段如果继续提升创新性，应转向训练级 typed-relation credit assignment 或 action/intent 层 relation-aware safety 约束。换言之，需要约束“哪些 typed relation 可以支持哪些 action/intent”，而不是只调整 GNN 内部消息强度。M8 dynamic personalized 继续作为论文 fallback 主线。

## D035：Relation-action credit No-Go，停止当前 hetero/relation 增量修补

- 日期：2026-05-29
- 状态：已采纳
- 背景：D034 后实现 M12 `relation_action_penalty_coef=2.0`，将 hetero graph 中的 mission-priority subnet 映射到高风险 `BlockTrafficZone` action penalty。运行中发现实际 hetero traffic edge 的 `mission_critical` feature 为 0，因此 M12 改为从相邻 subnet node mission priority 推导关键性，避免重复 M11 中 damping 可能没有触发的问题。正式 pilot 完成 24 runs，聚合 `train_rows=6`、`eval_rows=18`、`statistics_rows=9`、`failure_rows=12`。
- 决策：判定 relation-action credit 为 No-Go，不进入 confirm，不继续扫 penalty 系数，也不作为论文主贡献。该机制增强了训练信号，但 evaluation 结果退化：relation-action credit default/mission/unseen 为 -235.625/-261.875/-136.875，tiebreak 约 0.505，高于原 relation 的约 0.389；critical/mediator 均值约 0.0045，也高于原 relation。
- 备选方案：继续调 `relation_action_penalty_coef`；把 action credit 与 Router v2 或 relation_safe 叠加；只看 true unseen 相对 dynamic control 更强而进入主表；删除所有 hetero 代码。
- 影响：当前 M9-M12 的创新增强模块均未达到替代 M8 dynamic personalized 主线的门槛。论文主线继续冻结为 M8 dynamic personalized；hetero/relation 只能写作结构候选、透明负结果或未来工作。若后续仍要让 hetero graph 成为主线，必须开新阶段重设为 counterfactual relation ablation、relation-gated intent selection 或 typed-relation auxiliary objective，而不是继续增加动作层 penalty。

## D036：阶段性创新提升计划执行完成，论文主线收敛为 M8 dynamic personalized

- 日期：2026-05-29
- 状态：已采纳
- 背景：用户要求从 M8 结果封存开始，按阶段尝试真正提升创新性：先做 LRR，失败则转向 hetero graph；之后又继续尝试 Router v2、relation_safe 和 relation-action credit。当前 M9-M12 全部候选均已实现、测试、运行、聚合并完成 Go/No-Go 判定。
- 决策：判定该阶段性创新提升计划已经执行完成。论文主线收敛为 M8 dynamic personalized；Graph-HMARL entity-lite 保留为强消融；sleep/rule 保留为强基线；LRR、Topology Router v2、hetero graph、relation-aware encoder、relation_safe 和 relation-action credit 均不进入主表，只作为附录诊断、透明负结果或未来工作。
- 备选方案：继续对 M9-M12 模块做增量调参；把多个 No-Go 模块组合成新主线；推迟论文写作直到 hetero graph 成功；恢复 855 条 full final。
- 影响：下一步进入论文写作、图表整理和主结果表生成。若未来继续追求 hetero graph 主线化，必须开新阶段重设 relation credit 机制，例如 counterfactual relation ablation、relation-gated intent selection 或 typed-relation auxiliary objective。

## D037：Hetero Graph v2 重启采用 schema-first 与 counterfactual audit gate

- 日期：2026-05-29
- 状态：已采纳
- 背景：用户明确要求即使大改框架也继续做 Hetero graph。M9-M12 已证明旧 `hetero_entity`、relation-aware encoder、relation_safe 和 relation-action credit 均不足以进入主线；继续直接扩大训练矩阵会重复高成本 No-Go。
- 决策：启动 M13 Hetero Graph v2 Material Passport 轨道。第一步不训练新模型，而是实现 `hetero_entity_v2` schema、relation masks 和 frozen checkpoint counterfactual audit。只有当 no-host/no-agent/no-mission/no-traffic/subnet-only 的变化能被解释为合理 relation influence，并且不引入 safety 退化时，才进入 critic-only integration 和 relation-gated intent。当前 default/mission/unseen 三场景 smoke audit 已证明 relation mask 链路可运行：`subnet_only` action_changed_rate 0.400，`no_host/no_agent/no_mission` action_changed_rate 均为 0.200，`no_traffic` 暂未触发 action/intent 变化；最小 explainable risk layer 已写入 `relation_explanations` 供后续人工审计。但算法结论仍为 early diagnostic。
- 备选方案：直接训练 HGT/R-GCN 或 full Hetero v2 actor；继续调 M12 penalty 系数；把一次 smoke audit 误写成性能提升；恢复全量实验矩阵。
- 影响：Hetero Graph v2 的后续工作将以 gate-based 小实验推进。M8 dynamic personalized 继续保留为论文 fallback；M13 只有通过 targeted audit、解释层和 critic-only gate 后，才有资格挑战主线。

## D038：Hetero v2 action-changing gate 允许进入 critic-only 设计

- 日期：2026-05-29
- 状态：已采纳
- 背景：D037 要求先解释 action-changing rows，再决定是否进入 critic-only integration。原 smoke audit 只有 90 records，覆盖过窄，不能支撑 Stage 4。
- 决策：新增 `scripts/analyze_hetero_relation_counterfactual.py`，将 masked counterfactual row 与同一 agent/step 的 full-v2 explanations 配对；随后运行 seed702 targeted audit，覆盖 default、mission shift 和 true unseen，每场景 2 episodes x 10 steps，共 1620 records。结果显示 210 个 changed rows 中 top explanation support 154、structural support 56、missing support 0、dangerous masked traffic 0。因此允许进入 Stage 4 critic-only design / 小训练。
- 备选方案：继续只依赖 smoke audit；直接进入 relation-gated intent 或 actor；忽略 no-agent/no-mission 改变 traffic target 的风险。
- 影响：Stage 4 只能让 `hetero_entity_v2` 进入 critic 或 auxiliary risk head；actor 仍必须保持原输入路径。由于 no-agent/no-mission 会改变 `AllowTrafficZone` 目标边，Stage 5/6 必须另设 relation-gated intent 与 traffic safety gate，不能把本次 audit 解读成 actor Go。

## D039：Stage 4 critic-only 先接独立 value-side graph path，不放权 actor

- 日期：2026-05-29
- 状态：已采纳
- 背景：D038 只允许进入 critic-only，不允许 Hetero v2 直接影响 intent/action。现有 `GraphHierarchicalActorCritic` 历史上同一 graph embedding 同时喂给 intent/action/value，如果直接把 `graph_mode` 改成 `hetero_entity_v2`，会违反 Stage 4 gate。
- 决策：新增独立 `critic_graph_encoder` 与 train/eval `--critic-graph-mode`。默认 `critic_graph_mode=same` 时旧行为保持不变；显式设置 `--graph-mode dynamic --critic-graph-mode hetero_entity_v2` 时，actor 仍使用 dynamic graph，value head 使用 `hetero_entity_v2` critic graph。1-update train smoke 与 1-episode eval smoke 已跑通，checkpoint 写入 `critic_graph_mode=hetero_entity_v2` 且包含 `critic_graph_encoder.*`，eval invalid/safety/traffic-control 指标为 0。
- 备选方案：把 `hetero_entity_v2` 直接作为 actor graph；只在日志中记录 hetero graph 而不接入 value；先设计 auxiliary risk head 但不跑 smoke。
- 影响：M13 Stage 4 工程入口 Go，但算法 gate 仍未完成。下一步必须跑 seed702 10-20 updates critic-only pilot，并用 default/mission shift/true unseen eval 检查 return/value/safety/intent；Stage 5/6 actor 放权仍保持 No-Go。

## D040：Stage 4 critic-only pilot 判定为 Hold，不进入 relation-gated intent

- 日期：2026-05-29
- 状态：已采纳
- 背景：D039 接通了工程入口，但 Stage 4 的 Go 条件还要求 value/return 稳定性不能退化，并且 safety 保持干净。为避免只看单个 smoke，补跑同 seed、同预算 dynamic-only critic control。
- 决策：运行 seed702 10-update critic-only Hetero v2 pilot 与 dynamic control。critic-only 的 `loss_base_mean/max` 为 72.37/390.13，低于 dynamic control 的 478.65/2129.66；default/mission/unseen safety failure 均为 0，traffic-control rate 为 0.0，低于 control 的 0.2。但 critic-only return 为 -2.5/-2.5/-30.0，未优于 control 的 0.0/0.0/-27.5；selected intent entropy 约 0.98-1.01，低于 control 的 1.71-1.74。因此判定为 Stage 4 Hold / partial Go：可以继续 value/risk head 复核，不能进入 Stage 5 relation-gated intent。
- 备选方案：把 value loss spike 改善直接解读为 Stage 5 Go；忽略 return 和 intent entropy；停止 Hetero v2；直接扩大到论文级矩阵。
- 影响：M13 后续若继续，应只在 critic-only 层面试 value normalization、auxiliary risk head 或 20-update 复核。Actor selective integration、traffic relation gate、HGT/R-GCN 等仍全部暂停。

## D041：当前 auxiliary risk head 不足以通过 Stage 4

- 日期：2026-05-29
- 状态：已采纳
- 背景：D040 允许继续在 critic-only 内做 risk/value head 复核。Stage 4 原设计允许 mission risk、critical traffic risk 和 responsibility consistency prediction，但不能让 Hetero relation 进入 actor。
- 决策：新增 `critic_aux_head`、`--critic-risk-aux-coef` 和三维 target：mission risk、critical traffic risk、responsibility signal。系数 1.0 与 0.1 均产生非零 auxiliary loss，说明训练信号接通；但 default/mission/unseen return 仍为 -2.5/-2.5/-30.0，未优于 dynamic control；selected intent entropy 仅升到 1.088，仍低于 control 1.71+；`loss_base_max` 反弹到 2475.943。因此当前 auxiliary risk head No-Go，Stage 4 仍 Hold。
- 备选方案：提高 auxiliary 系数；把 entropy 小幅改善误判为 Go；直接把 risk score 接入 intent router；进入 HGT/R-GCN。
- 影响：Stage 5/6 继续暂停。后续 frozen-actor/off-policy value diagnostic 已完成且 No-Go；若继续推进 M13，优先方向应转为 value normalization、reward target calibration、frozen-critic diagnostic 或更保守的 target 设计，而不是扩大当前 auxiliary head。

## D042：off-policy value diagnostic 未证明 Hetero critic 优于 dynamic critic

- 日期：2026-05-29
- 状态：已采纳
- 背景：D041 后需要区分“critic-only Hetero v2 没带来 return 改善”是 actor 更新副作用，还是 value head 本身没有更好。为避免继续扩大训练，新增 frozen-actor/off-policy value diagnostic：用 frozen behavior checkpoint 生成同一批状态、动作和 reward-to-go target，候选 checkpoint 只做 value 预测。
- 决策：新增 `scripts/diagnose_critic_value_offpolicy.py` 与 `tests/test_offpolicy_value_diagnostic.py`。在 dynamic behavior 分布下，dynamic critic overall RMSE 为 3.232，hetero no-aux/aux1/aux0.1 为 3.302/3.319/3.318；在 hetero no-aux behavior 分布下，dynamic RMSE 为 3.520，hetero 为 3.607/3.627/3.626。Hetero 在部分 zero-return 状态上 MAE 更低，但 correlation 与 explained variance 近 0 或为负，不能证明 value ordering 更好。因此 off-policy value diagnostic No-Go，Stage 4 仍 Hold。
- 备选方案：只按 MAE 小幅改善放行 Stage 5；继续扩大 aux risk head；切到 HGT/R-GCN；停止记录失败诊断。
- 影响：Stage 5/6 继续暂停。若继续 M13，下一步应是 value normalization、reward target calibration、frozen-critic diagnostic 或更保守的 value/risk target，而不是 relation-gated intent 或 actor selective integration。

## D043：advantage normalization + lower value loss 产生 Stage 4 正向候选

- 日期：2026-05-29
- 状态：已采纳
- 背景：D042 显示 Hetero critic 未在离线 value ordering 上胜出，但 `_graph_update` 与 H-MARL/MAPPO 的训练口径存在基础差异：Graph-HMARL 使用 raw advantages，且 value loss 系数固定为 0.5。为测试 Stage 4 是否被更新口径限制，新增默认关闭的 `--graph-advantage-mode` 和 `--graph-value-loss-coef`。
- 决策：在 seed702、10 updates、同 eval 口径下测试 `--graph-advantage-mode normalized --graph-value-loss-coef 0.1`。Hetero v2 critic-only default/mission/unseen return 为 0.0/0.0/-2.5，同口径 dynamic control 为 0.0/0.0/-27.5；safety failure 全为 0；Hetero selected intent entropy 为 1.561，低于 dynamic 的 1.71+，但已明显高于此前 no-aux 的约 0.98-1.01 且不 collapse；traffic-control rate 为 0.126/0.158/0.126，低于 dynamic 的 0.2。判定为 Stage 4 Go-to-confirm。
- 备选方案：直接进入 Stage 5；把这次单 seed 结果写成最终 Go；只看 off-policy value diagnostic 的 mixed 结果继续 Hold；恢复 auxiliary risk head 扩大实验。
- 影响：Stage 5/6 仍暂停，但下一步从“寻找 Stage 4 修复”转为“确认 advnorm/vcoef0.1 是否稳定”。建议先做 20-update seed702 或第二 train seed 小规模复核；confirm 通过后再设计 relation-gated intent。

## D044：Stage 4 confirm 通过，进入受控 Stage 5 设计

- 日期：2026-05-29
- 状态：已采纳
- 背景：D043 只产生了 10-update 正向候选，不能直接放权 actor。按 Material Passport gate，必须用 20-update seed702 或第二 train seed 复核 `advnorm/vcoef0.1`。
- 决策：运行 20-update seed702 paired confirm。Hetero v2 critic-only default/mission/unseen return 为 0.0/0.0/-2.5，同口径 dynamic control 为 -2.5/-17.5/-30.0；safety failure 全为 0；Hetero selected intent entropy 为 1.398/1.398/1.332，未 collapse；traffic-control rate 约 0.2，与 dynamic 基本一致。判定为 Stage 4 confirm Go。
- 备选方案：要求第二 train seed 后才进入 Stage 5；忽略 Hetero loss spike 直接进入 Stage 6；只按 dynamic entropy 更高继续 Hold。
- 影响：允许开始 Stage 5 relation-gated intent router 的默认关闭实现和 smoke/counterfactual audit。由于 Hetero confirm20 的 loss_base max 618.005 高于 dynamic 208.931，Stage 6 selective actor integration 仍暂停；traffic relation 只能通过 safety gate 影响 `ControlTraffic`。

## D045：Stage 5 gate metadata 与 actor graph 解耦

- 日期：2026-05-29
- 状态：已采纳
- 背景：Stage 5 的目标是先让 Hetero relation 影响 intent selection，而不是把 full hetero graph 直接作为 actor/action head 输入。早期 smoke 用 `graph_mode=hetero_entity_v2` 做 actor 输入，能验证 gate 工程链路，但不够干净。
- 决策：新增 `--relation-intent-gate-graph-mode`。默认 `same` 保持旧行为；设置为 `hetero_entity_v2` 时，actor graph 可以继续用 `dynamic`，gate 单独读取 Hetero v2 metadata 生成 intent logits bias。训练 rollout 会保存 `relation_intent_gate_bias`，PPO update 复用同一 bias，保证 sampled log-prob 与 update log-prob 一致。pure gate targeted audit 在 default/mission/unseen 共 270 paired rows 中产生 19 个 intent/action changes、48 行 unsafe traffic suppression，traffic actions 从 off 18/18/18 降至 on 12/16/12，BlockTrafficZone 为 0。
- 备选方案：继续用 `graph_mode=hetero_entity_v2` 作为 actor 输入；直接进入 action head；只做评估期 tie-break 而不保存训练 bias。
- 影响：Stage 5 可以进入小训练 pilot，但 Stage 6 仍未放权。

## D046：Stage 5 relation-intent gate 选择 coef0.05 进入 confirm

- 日期：2026-05-29
- 状态：已采纳
- 背景：D045 证明 gate 可以安全改变 intent/action，但 Stage 5 gate 还必须在训练后保持 return、安全和 intent 分工。为避免一次性扩大，先跑 seed702 10-update 小训练，并比较 `coef=0.1` 与 `coef=0.05`。
- 决策：`coef=0.1` 保持 default/mission/unseen return 0.0/0.0/-2.5 且 safety 0，但 selected intent entropy 降至 1.022/1.022/0.950，traffic-control rate 归零，判定为过度保守 Hold。`coef=0.05` 的 return 为 0.0/0.0/-2.5，safety failure 为 0，selected intent entropy 为 1.561/1.511/1.561，collapse count 为 3/3/3，traffic-control rate 为 0.126/0.158/0.126。判定为 Stage 5 Go-to-confirm。
- 备选方案：把 `coef=0.1` 的安全干净误写为 Go；直接进入 Stage 6；继续扫更大系数；停止 Stage 5。
- 影响：下一步只允许对 `coef=0.05` 做 20-update 或第二 train seed confirm。confirm 通过前，selective actor integration、host/mission/traffic evidence action head 和 HGT/R-GCN-lite 均继续暂停。

## D047：Stage 5 20-update confirm 未通过，Stage 6 继续 No-Go

- 日期：2026-05-29
- 状态：已采纳
- 背景：D046 的 `coef=0.05` 只是 10-update 小规模 Go-to-confirm。随后分别运行 `coef=0.05` 与更弱 `coef=0.025` 的 20-update seed702 confirm，并补充 margin-gated router 诊断，避免把短期 entropy 改善误判为可放权 actor。
- 决策：判定 Stage 5 relation-gated intent 当前为 Hold，不进入 Stage 6。`coef=0.05` 与 `coef=0.025` confirm20 均保持 default/mission/unseen return 0.0/0.0/-2.5 且 safety failure 为 0，但 selected intent entropy 均退化到 1.259/1.296/1.259，collapse count 为 4/4/4，未优于 Stage 4 confirm。新增 `--relation-intent-gate-margin` 后，`margin=0.12` 没有触发 suppression；`margin=0.02` 可抑制约 40% gate active rows，但 selected intent/action 分布不变。因此当前失败点不是简单降低 gate 触发率能解决，而是 relation bias 与 learned intent/action ranking 的耦合仍不稳定。
- 备选方案：把 return/safety 干净解读为 Stage 5 Go；只看 10-update pilot 进入 selective actor；继续盲扫 `coef` 或 margin；直接切 HGT/R-GCN-lite。
- 影响：Stage 6 selective actor integration、host/mission/traffic evidence action head 和 HGT/R-GCN-lite 继续暂停。后续若继续 M13，应重新设计更稀疏、更具证据条件的 relation router，或先把 relation gate 限制为 explanation/risk-aligned auxiliary，而不是继续扩大静态 intent bias。

## D048：Evidence-conditioned gate 稀疏化有效但仍未通过 Stage 5

- 日期：2026-05-29
- 状态：已采纳
- 背景：D047 后继续诊断 static metadata gate 是否因为触发过密而失败。实现新增 `--relation-intent-gate-trigger-mode`，默认 `metadata` 保持旧行为；`evidence` 模式只允许 host alert、subnet blocked state、currently blocked traffic 等动态证据触发正向 relation bias，并修正静态 `comms_policy_blocked_mean` 被误当成动态 evidence 的问题。
- 决策：判定 evidence-conditioned trigger 工程有效，但 Stage 5 仍未通过。`trigger_mode=evidence` 把 default/mission/unseen 的 gate active rows 从 190/190 降到 58/56/50；10-update pilot 保持 return 0.0/0.0/-2.5、safety failure 0，selected intent entropy 回到 1.550/1.557/1.555，collapse count 3/3/3。但 20-update confirm 又退回 entropy 1.259/1.296/1.259、collapse count 4/4/4，和 static confirm 的退化模式一致。
- 备选方案：把 10-update evidence pilot 误判为 Stage 5 Go；继续只调 `coef`、margin 或 trigger 稀疏度；直接进入 selective actor；删除 relation gate。
- 影响：Stage 6 selective actor integration 继续 No-Go。当前证据说明“让 relation bias 更稀疏”不足以稳定 intent 分工；后续若继续 M13，应改变 gate 学习目标，例如 relation-risk auxiliary、action-top-k/evidence-aligned router 或 explanation/risk-aligned target，而不是继续扩大静态或 evidence bias 的标量搜索。

## D049：Relation-evidence selection-router 定位为边界诊断，不放行 Stage 6

- 日期：2026-05-29
- 状态：已采纳
- 背景：D048 显示 logits bias 即使稀疏化仍不能稳定过 Stage 5。为避免继续训练不稳定 bias，新增 evaluation-only `intent_selection_mode=relation_evidence`，让 Hetero v2 relation evidence 只在低 margin candidate intents 之间做 deterministic selection，不改 actor graph 和 action head。
- 决策：判定手写 relation-evidence selection-router 仍不能作为 Stage 5 Go。v1 能产生可观测介入：default/mission/unseen tiebreak rate 为 0.116/0.089/0.105，safety failure 为 0，但 default/mission return 降到 -25.0，说明 relation evidence 会把部分 `Deceive/ControlTraffic` 改成低价值 `Stabilize/Monitor`。v2 只响应正向 evidence，并要求候选 intent 的 action score 不明显弱于原 argmax；它把 default/mission/unseen return 恢复到 0.0/0.0/-2.5、safety failure 为 0，但 tiebreak rate 降到 0.0/0.0/0.0，基本无有效 relation intervention。
- 备选方案：把 v1 的 entropy/collapse 改善写成 Go；接受 v2 no-op 进入 Stage 6；继续手调 margin/action-score tolerance；恢复 logits bias 训练。
- 影响：Stage 5 继续 Hold，Stage 6 selective actor integration 仍禁止。当前更可信的下一步是学习 relation evidence 的 replacement cost 或把 relation influence 改成 auxiliary / risk-aligned target，而不是继续手写 tie-break 规则。

## D050：Stage 5 下一步转为 replacement-safety 学习目标

- 日期：2026-05-29
- 状态：已采纳
- 背景：D049 后已确认手写 selection-router 存在二难：v1 能介入但伤害 default/mission return，v2 安全但 no-op。继续调 margin、action-score tolerance 或 relation evidence 阈值，只会在“过强伤 return”和“过严无介入”之间摆动。
- 决策：将 `scripts/analyze_relation_replacement_cost.py` 从事后诊断扩展为 replacement-safety target builder。它现在输出 `replacement_safety_targets.csv` 与 `replacement_transition_summary.csv`，为每个 relation-driven intent/action replacement 记录 relation reason flags、gate bias delta、selection score delta、traffic/host action introduced/removed、`replacement_safe_target` 与 `replacement_cost_target`。default/mission 中 `ControlTraffic->Stabilize / AllowTrafficZone->Monitor`、`Deceive->Stabilize / DeployDecoy->Sleep` 等 transition 为 cost-positive；true unseen 同类 transition 暂为 neutral。
- 备选方案：把 default/mission 的坏 transition 直接写成硬 suppress rule；继续扫手写阈值；跳到 selective actor integration；把 true unseen neutral 反例忽略。
- 影响：Stage 5 仍为 Hold，但失败点已转化为可学习目标。下一步应实现 learned replacement-cost / replacement-safety scorer 或 auxiliary head，并先用 evaluation-only calibration 证明能保留非零安全介入；通过前 Stage 6 action head 继续 No-Go。

## D051：Transition-only replacement-safety scorer 不足以过 Stage 5

- 日期：2026-05-29
- 状态：已采纳
- 背景：D050 产出的 target rows 仍需要先验证最简单的 learned/calibrated replacement-cost 形式是否有用，避免直接上复杂 scorer 或 actor gate。
- 决策：新增 `scripts/calibrate_relation_replacement_safety.py`，按 intent/action transition 拟合 replacement unsafe risk 与 mean cost，并做 leave-one-scenario-out calibration。结果显示 transition-only scorer 能抓住 default/mission 的全部 harmful rows（20/20），但会过度抑制所有 safe/neutral rows：default safe suppressed 12/12、mission 9/9、true unseen 20/20，unseen accuracy 为 0。
- 备选方案：把 transition risk 表作为 hard gate；只看 harmful recall 进入 Stage 5 Go；忽略 unseen neutral 反例；直接尝试 selective actor integration。
- 影响：Stage 5 继续 Hold。下一步 scorer 必须是 context-aware：至少使用 relation reason flags、gate bias delta、selection score delta、traffic/host action introduced/removed、动态 evidence 或场景上下文；transition-only rule/table 不允许接入 gate 或 actor。

## D052：当前 context-signature scorer 仍不足以支撑 Stage 5 放权

- 日期：2026-05-29
- 状态：已采纳
- 背景：D051 之后，补充 `replacement_safety_targets.csv` 字段，包括 intent top1/top2、intent margin、prob entropy、gate intent margin、traffic gate、relation flags、gate bias delta、selection-score delta、traffic/host action introduced/removed，并新增 context-signature calibration。
- 决策：新增 `scripts/calibrate_relation_replacement_context_safety.py`。leave-one-scenario-out 结果显示当前日志特征仍不足：default holdout 只抓住 5/11 harmful rows、漏掉 6；mission 抓住 9/9 harmful 但抑制 7/9 safe rows；unseen 没有 unsafe rows，但 20/20 neutral rows 全部被预测 unsafe。`context_signature_conflicts.csv` 显示多个 signature 同时包含 safe 与 unsafe rows。
- 备选方案：接受 mission harmful recall 进入 Stage 5 Go；把 ambiguous signatures 全部作为 hard suppress；降低阈值/升高阈值继续调；直接进入 actor selective integration。
- 影响：Stage 5 继续 Hold，且下一步应优先补日志/target context，而不是继续调 scorer。至少需要加入 host alert load、blocked traffic count、mission/subnet risk snapshot、responsible subnet dynamic state、baseline/candidate action top-k gap 等 state-level evidence 后再校准。

## D053：Stage 5 replacement target 先补 context logging，再重跑 calibration

- 日期：2026-05-29
- 状态：已采纳
- 背景：D052 说明当前 context-signature scorer 的问题不是阈值，而是 replacement target 缺少足够解释 episode-level return delta 的状态上下文。继续直接调 scorer 会复用同一批 ambiguous signatures。
- 决策：先补 `relation_context_snapshot` 日志和 target 字段，不进入 Stage 6。`scripts/evaluate.py` 每条 action-selection row 现在写出 host alert load、subnet blocked/policy state、mission priority、agent responsible subnet state、blocked traffic relation counts 与 critical traffic counts；`scripts/analyze_relation_replacement_cost.py` 会转成 `context_*` columns，并加入 baseline/candidate adjusted action top-k gap、selected adjusted score 和 selected candidate rank；`scripts/calibrate_relation_replacement_context_safety.py` 已把这些字段纳入 signature features。1 episode x 5 steps smoke 显示 20/20 action rows 写出非空 snapshot，return 0.0、safety failure 0。
- 备选方案：继续在旧 target 上调 context scorer；把旧 No-Go 结果直接作为 Stage 5 终局；立即训练 learned gate；直接进入 selective actor。
- 影响：Stage 5 仍为 Hold，Stage 6 仍禁止。下一步必须重跑 default / mission shift / true unseen relation-router audit，刷新 context-rich `replacement_safety_targets.csv` 后再做 calibration；只有新增上下文能同时提升 harmful recall 与 safe keep，才允许讨论 learned gate 或更靠近 actor 的集成。

## D054：Context-rich replacement targets 仍不足，下一步必须做单替换因果审计

- 日期：2026-05-29
- 状态：已采纳
- 背景：D053 后新增 `relation_evidence_audit` evaluation-only 模式，复现 v1-like relation evidence selection，同时保留新的 `relation_context_snapshot`。三场景 context-rich audit 生成了足够的 replacement rows，可重新检验 context-aware scorer。
- 决策：判定 Stage 5 仍不能 Go。context-rich calibration 在 default/mission 中抓住 5/5 harmful rows，但也抑制 5/5 safe rows；unseen 没有 unsafe rows，却 6/6 neutral rows 被预测 unsafe。新增 `episode_replacement_count` 和 `replacement_attribution_confidence` 后发现 default/mission 的 harmful rows 全部来自 `multi_replacement_cost_episode`，即同一负 return episode 中同时发生多个 relation replacements，当前 target 只能说明“这一集变差”，不能证明某个 replacement 单独有害。
- 备选方案：把 harmful recall 1.0 当作 Stage 5 Go；把所有 ambiguous context signatures 硬 suppress；忽略 multi-replacement attribution noise；直接训练 learned gate 或进入 actor。
- 影响：Stage 5 继续 Hold，Stage 6 selective actor integration 继续 No-Go。下一步应做 single-intervention / one-replacement counterfactual audit：在同一 episode 中只允许一个 relation-driven replacement 发生，或逐个把 candidate replacement 回退到 baseline action/intent，形成更强的局部因果 target。没有单替换证据前，replacement-safety scorer 只能作为失败诊断，不可接入 actor。

## D055：单替换审计证明局部成本存在，但仍不足以放权 Stage 5

- 日期：2026-05-29
- 状态：已采纳
- 背景：D054 指出 context-rich replacement target 的 harmful rows 全部来自 multi-replacement cost episode，不能证明某个 replacement 单独有害。继续训练 gate 或把 ambiguous signature 硬 suppress 都会复用低置信 episode-level attribution。
- 决策：新增并运行 `scripts/audit_relation_single_intervention.py`。该脚本对 baseline action log 做 open-loop replay，并对每个 replacement row 单独注入一次 candidate action，其余动作保持 baseline。default/mission/unseen 分别得到 10/10/6 个 clean applied rows，`fallback_after_target=0`。default 与 mission 各只有 1 个局部 harmful replacement，且为同一个样本：episode 1 step 2 `blue_agent_4` 的 `Deceive/DeployDecoy office_network_subnet_server_host_2 -> Stabilize/Sleep`，single-intervention return delta 为 -50；unseen 6/6 rows 全为 neutral。
- 备选方案：把 `Deceive->Stabilize / DeployDecoy->Sleep` 直接硬 suppress；把单个 harmful replacement 视为 Stage 5 Go；忽略 unseen neutral 反例；直接进入 selective actor。
- 影响：Stage 5 继续 Hold，Stage 6 selective actor integration 继续 No-Go。单替换审计已提供更强局部因果 evidence，但当前 relation/context fields 仍不能区分同类 harmful 与 neutral replacement，也没有发现 helpful replacement。下一步应构造 temporal/outcome-aware replacement-safety target 或 local causal learner，并先在 evaluation-only calibration 中证明 harmful catch 与 neutral keep 能同时成立。

## D056：Local temporal safety calibration 通过诊断门，但不放行 actor gate

- 日期：2026-05-29
- 状态：已采纳
- 背景：D055 之后，default/mission 各有 1 个 clean harmful single-intervention replacement，unseen 有 6 个 neutral rows。直接按 transition 或粗 context 抑制会伤害 neutral rows；但如果完全不抑制，又会保留已知局部 harmful pattern。
- 决策：新增 `scripts/calibrate_relation_single_intervention_safety.py`，用 agent、baseline/candidate intent、baseline/candidate action type、归一化 action label、exact step 和 step bucket 构造 local temporal signature，并采用保守 unknown-safe prior：训练集中明确 unsafe 且无 safe conflict 的 signature 才预测 unsafe。default/mission/unseen leave-one-scenario-out 结果为 harmful caught 2、harmful missed 0、safe suppressed 0、safe kept 24；唯一 unsafe signature 是 episode early step 2 的 `blue_agent_4`：`Deceive/DeployDecoy office_network_subnet_server_host_2 -> Stabilize/Sleep`。
- 备选方案：把该 signature 写成硬规则并接入 router；继续使用 transition-only/context-only scorer；忽略局部 harmful row 进入 Stage 6；直接扩大训练 seed。
- 影响：这是 Stage 5 的局部诊断 pass，但不是 Go。exact-step signature 可能过拟合单 seed 与短 episode，且还没有证明“过滤 unsafe replacement 后 relation intervention 仍非零、return 能恢复”。下一步必须做 filtered-replacement replay；在该 replay 通过前，relation-gated intent 仍为 Hold，Stage 6 selective actor integration 仍为 No-Go。

## D057：Filtered replacement replay 通过 evaluation-only 小门，但仍需 confirm

- 日期：2026-05-29
- 状态：已采纳
- 背景：D056 的 local temporal safety table 能同时 catch harmful 与 keep neutral，但还没有证明接近真实 router 使用时不会把 relation intervention 全部清空，或在保留 safe replacements 时继续伤害 return。
- 决策：新增并运行 `scripts/audit_relation_filtered_replacement_replay.py`。该脚本在 baseline open-loop replay 中执行所有未命中 unsafe local temporal signature 的 candidate relation replacements，命中 unsafe signature 的行回退 baseline action。default/mission 各有 10 个 target rows，均 suppress 1、attempt/apply 9、fallback 0、mean filtered return delta 0.0；unseen 有 6 个 target rows，suppress 0、apply 6、fallback 0、mean delta 0.0。
- 备选方案：把 D056 的 exact-step suppressor 直接接入训练；只使用 v2 action-score 过滤导致 no-op；继续手写 transition/context hard rule；直接进入 selective actor。
- 影响：Stage 5 从“local calibration pass”前进到“evaluation-only filtered replay pass”：已证明可以过滤已知 harmful local pattern，同时保留非零 relation intervention 且不损失 return。但该证据仍是 single seed、open-loop replay、短 episode；下一步应接入 evaluation-only relation router 或 learned gate prototype，并做短 horizon / 第二 seed 或 holdout confirm。Stage 6 selective actor integration 继续 No-Go。

## D058：Runtime filtered router 通过闭环评估小门，但 Stage 5 仍不放权

- 日期：2026-05-29
- 状态：已采纳
- 背景：D057 的 filtered replay 已证明 open-loop replacement 过滤不会清空 relation intervention，但还没有进入真实 `evaluate.py` selection path；如果 suppressor 只能在离线 replay 有效，不能支撑后续 relation-router 或 learned gate 设计。
- 决策：在 `scripts/evaluate.py` 新增 `--relation-replacement-signature-risk` 与 `--relation-replacement-safety-cost-threshold`，仅在 `relation_evidence` / `relation_evidence_audit` 选择了非 argmax intent/action 时计算 local temporal signature；若命中 unsafe/no-safe-conflict signature，则本步回退 baseline argmax intent/action，并写出 `relation_replacement_*` 日志字段。三场景短评估显示 default/mission 各 suppress 1 次已知 harmful signature，保留 7 个最终 relation replacements；unseen suppress 0、保留 6 个；三场景 replacement-cost audit 的 mean delta 均为 0，candidate safety failure 为 0。
- 备选方案：停留在 open-loop filtered replay；把 suppressor 直接接进训练 rollout；把 runtime pass 视为 Stage 5 Go；删除 suppressor 只用 action-score 过滤 no-op router。
- 影响：Stage 5 从 open-loop evaluation-only pass 推进到 closed-loop evaluation-only pass，但仍不是训练 confirm。下一步只能做 holdout/第二 seed runtime confirm 或 learned replacement-cost gate；在通过这些门控前，Stage 6 selective actor integration 继续 No-Go。

## D059：Holdout eval seed 通过 runtime filtered router，小门增强但仍非 Go

- 日期：2026-05-29
- 状态：已采纳
- 背景：D058 的闭环 runtime pass 仍只覆盖 eval seed1701/1801。按 staged gate，Stage 5 至少需要确认 suppressor 在不同 eval seed group 下不会清空 relation intervention、不会带来 return delta 或 safety failure。
- 决策：复用 seed702 Stage 4 confirm checkpoint 与同一个 single-intervention signature-risk table，新增 holdout baseline + filtered runtime router 评估：default/mission 使用 eval seed1702，true unseen 使用 eval seed1802。default/mission 各 runtime suppress 1 次已知 unsafe signature，保留 4 个最终 relation replacements；unseen suppress 0、保留 7 个最终 replacements。三场景 replacement-cost audit 均为 `harmful_replacement_rows=0`、mean delta 0、candidate safety failure 0。
- 备选方案：把单一 eval seed 的 D058 直接视为足够；要求马上进入第二 train seed 大实验；把 holdout pass 误判为训练 Go；跳到 selective actor action head。
- 影响：Stage 5 从 closed-loop evaluation-only pass 推进到 holdout closed-loop evaluation-only pass，证据比 D058 更稳，但仍复用同一 train seed/checkpoint 与本地 signature table，没有训练期 rollout 稳定性。Stage 5 继续 Hold，Stage 6 selective actor integration 继续 No-Go；下一步应做 learned replacement-cost gate、第二 train seed 或训练期 confirm。

## D060：第二 train seed 暴露 Hetero v2 critic-only 稳定性不足

- 日期：2026-05-29
- 状态：已采纳
- 背景：D059 后，Stage 5 的 holdout 证据仍复用 seed702 checkpoint。按 staged gate，继续放权前需要至少做第二 train seed 或训练期 confirm，避免把单 seed 的 positive signal 误判为主线稳定性。
- 决策：运行 train seed703 的 `advnorm/vcoef0.1` Hetero critic-only 与 dynamic control，并复用同一个 runtime filtered relation-router / signature-risk table 做三场景评估。结果显示 dynamic control default/mission/unseen return 为 0.0/-2.5/-5.0，Hetero critic-only 为 -52.5/-52.5/-90.0；Hetero traffic-control rate 约 0.53，而 dynamic 为 0。filtered router 在 seed703 上保留 12/11/5 个 relation replacements，harmful 0、mean delta 0、safety 0，且 entropy/collapse 相对 Hetero baseline 改善，但 return 不变；runtime suppressor 没有命中，replacement 全部走 unknown-safe prior。
- 备选方案：只看 filtered router 的 harmful 0/delta 0，把 Stage 5 判为 Go；忽略 dynamic control 的强势 seed703 表现；直接训练 learned replacement-cost gate；跳到 selective actor integration 或 HGT-lite。
- 影响：Stage 5 继续 Hold，Stage 6 selective actor integration 继续 No-Go。seed702 的 Stage 4 confirm 只能算单 seed positive evidence，不能作为多 seed 稳健 Go；下一步应先诊断 Hetero critic-only 在 seed703 上的 value/traffic-control 退化，再决定是否继续 learned replacement-cost gate。

## D061：Critic-only 初始化隔离是 Stage 4 robustness 的必要修复

- 日期：2026-05-29
- 状态：已采纳
- 背景：D060 的 seed703 Hetero critic-only 明显退化，但 actor graph/action head 按设计仍走 dynamic。代码检查发现 `GraphHierarchicalActorCritic` 在 actor/obs/head modules 之前构建 `critic_graph_encoder`，因此即使 critic graph 不进入 actor forward，也会消耗随机数并改变同 seed 下 actor 初始权重。这个问题会污染 Stage 4 的 fair comparison。
- 决策：将 `critic_graph_encoder` 的构建移到 actor、critic shared modules 之后，并新增测试验证同一 seed 下带/不带 critic graph encoder 的共享参数完全一致。`tests/test_models.py` 30 passed。重新训练 seed703 init-fix Hetero 后，default/mission/unseen return 从旧 Hetero 的 -52.5/-52.5/-90.0 恢复到 -5.0/0.0/-30.0；traffic-control rate 从约 0.53 降到 0；safety failure 仍为 0；train loss_base mean/max 从 70.139/673.497 降到 17.595/77.695。
- 备选方案：只调 value loss 或 advantage mode；把 seed703 退化完全归因于 Hetero schema；忽略 actor 初始化差异继续 Stage 5 learned gate；直接回退 Stage 4。
- 影响：Stage 4 获得 partial repair，说明旧 seed703 严重退化主要是实验公平性/初始化污染问题。但 init-fix Hetero true unseen 仍为 -30.0，弱于 dynamic control -5.0；因此 Stage 4 仍不能升级为多 seed Go。下一步应诊断 Hetero critic value/advantage 对 unseen policy update 的残余影响，Stage 5 learned gate 与 Stage 6 selective actor integration 继续暂停。

## D062：Reward-to-go advantage 不能单独修复 seed703 true unseen gap

- 日期：2026-05-29
- 状态：已采纳
- 背景：D061 修复初始化污染后，seed703 Hetero critic-only 已不再高频 traffic-control，但 true unseen return 仍为 -30.0，弱于 dynamic control -5.0。需要区分残余问题是否来自 policy advantage 使用 `ret - V(s)`，即 critic baseline 直接污染 actor 更新。
- 决策：新增 `--graph-advantage-baseline {critic,none}`。默认 `critic` 保持旧行为；`none` 使用 reward-to-go 作为 policy advantage raw source，并继续允许 `--graph-advantage-mode normalized` 做 batch normalization。`tests/test_models.py` 30 passed。seed703 `advnone` Hetero default/mission/unseen return 为 -5.0/0.0/-30.0，traffic-control rate 为 0，safety failure 为 0，和 init-fix 基本一致。
- 备选方案：继续只调 value loss 系数；把 true unseen 差距直接归因于 critic baseline；无诊断地进入 Stage 5 learned replacement-cost gate；直接回退 Hetero v2。
- 影响：Stage 4 的 residual gap 被进一步收窄：normalized advantage 中的 critic baseline 不是单独主因。后续应比较 true unseen action/target/responsibility 分布，或测试更保守 critic update / frozen-actor policy-update 诊断。Stage 5 learned gate、Stage 6 selective actor integration 和 HGT/R-GCN-lite 仍继续暂停。

## D063：Seed703 true unseen residual gap 先定位为 role/action drift，再收窄到 target drift

- 日期：2026-05-29
- 状态：已采纳
- 背景：D062 排除了 critic baseline advantage 是单独主因后，需要解释 seed703 init-fix/advnone 为什么在 true unseen 仍为 -30.0，而 dynamic control 为 -5.0。只看 return 已无法继续定位，必须对齐 action-selection 日志中的 intent、action type、target 和 agent responsibility 分布。
- 决策：新增 `scripts/analyze_policy_gap.py` 与 `tests/test_policy_gap_analysis.py`，按 `(episode, step, agent)` 对齐 baseline/candidate action logs，输出 action/intent/target change rate、per-agent role distribution 和 transition report。诊断显示 init-fix/advnone 相比 dynamic 的 true unseen `intent_changed_rate=0.358`、`action_type_changed_rate=0.363`、`target_changed_rate=0.595`，主要坏变化是 agent2/agent3 漂到 no-target `Monitor/Stabilize`。evaluation-only `action_responsibility` tie-break 在 margin 0.12 下把 unseen return 从 -30.0 提到 -15.0，且 safety/traffic 仍为 0，但 mission 从 0.0 退到 -2.5；进一步 target report 显示剩余差距主要来自 target drift，例如 agent3 从 `operational_zone_b_subnet_user_host_1` 漂到 `operational_zone_b_subnet_server_host_1`。
- 备选方案：直接把 `action_responsibility margin=0.12` 作为 Stage 4 修复；继续只扫 advantage/value loss；跳到 relation-gated actor；只看 safety 0 而忽略 target drift。
- 影响：`action_responsibility margin=0.12` 只保留为诊断候选，不作为 Go 修复。Stage 4 下一步转向 target-selection / target-ranking drift 诊断，或更保守 critic update / frozen-actor policy-update。Stage 5 learned gate、Stage 6 selective actor integration 和图模型升级继续暂停。

## D064：Target drift 有恢复上限，但不能用 dynamic target oracle 或 single-step suppressor 直接修

- 日期：2026-05-29
- 状态：已采纳
- 背景：D063 显示 `action_responsibility margin=0.12` 已把 seed703 true unseen 的主要问题从 no-target `Monitor/Stabilize` 收窄到同 action type 内的 target drift。需要判断 dynamic control 的目标是否是 action_resp012 完全学不到的远端动作，还是同一候选集中的近邻排序错位；也需要评估把 target 硬替换成 dynamic 是否真的能解释 return gap。
- 决策：新增 `scripts/analyze_target_rank_gap.py` 与 `tests/test_target_rank_gap_analysis.py`。以 action_resp012 run 为 baseline、dynamic run 为 target source，抽取同 action type 且 target 不同的 84 行。结果显示 dynamic target 有 78.6% 已在 baseline adjusted top-3，平均 rank 2.12、平均 score gap -0.082。用现有 open-loop replay 做 target oracle：单替换为 4 helpful、4 harmful、76 neutral，全部 target-oracle batch replay mean delta +7.5，episode0 从 -20 改到 -5；但基于单替换 harmful signature 的 filtered replay 只剩 +2.5。
- 备选方案：直接写一个 user-host/动态基线 target prior；把全部 target oracle 当作可部署修复；把 single-intervention harmful signature 当作在线 suppressor；忽略 target drift 继续调 intent gate。
- 影响：Stage 4 target 子问题被证明有可恢复空间，但需要真正的 target-ranking learner/diagnostic 或训练期 target calibration。dynamic target oracle、手写 user-host preference、以及 single-step harmful suppressor 都不能作为 Go 修复。Stage 5 learned gate、Stage 6 selective actor integration 和 HGT/R-GCN-lite 仍继续暂停。

## D065：Target-ranking 不能用 top-k 或简单 feature slice 放权

- 日期：2026-05-29
- 状态：已采纳
- 背景：D064 证明 dynamic target oracle 有组合收益，但 single-intervention harmful signature 过滤会削弱收益。仍需判断 target rank、score gap、host role、subnet、step bucket 等简单特征是否足以形成一个安全可解释的 target gate。
- 决策：新增 `scripts/analyze_target_outcome_features.py` 与 `tests/test_target_outcome_feature_analysis.py`，把 `target_rank_rows.csv`、`single_intervention_rows.csv` 和 batch replay rows 对齐为 row-level target-outcome features。seed703 true unseen 结果显示：84 rows 总体为 4 helpful、4 harmful、76 neutral，observed all-target batch delta +7.5；candidate-in-logged-top-k 的 66 rows 含 4 harmful/1 helpful，rank_missing 的 18 rows 反而有 3 helpful/0 harmful；`server_host->user_host` 的 49 rows 单步全 neutral，`blue_agent_3 Analyse` 的 38 rows 全 neutral；局部 helpful/harmful 都集中在 `blue_agent_0 DeployDecoy`，且同类 `user_host_7 -> user_host_2` 在 step8/10 harmful、step12 helpful。
- 备选方案：用 candidate-in-top-k 作为 target gate；用 rank_missing/user-host preference 作为正向规则；只保留 `server_host->user_host` 或 agent3 Analyse；把 agent0 DeployDecoy 全部 suppress；直接训练 Stage 6 actor target head。
- 影响：Stage 4 target 子问题推进为 target-ranking/outcome-aware learner 设计，而不是规则修复。下一步应构造离线 target-ranking target，加入 recent target history、agent/action/intent、rank/score gap、host role/subnet 和 single/batch outcome 标签，再做小规模 offline split / seed 复核。Stage 5 learned gate、Stage 6 selective actor integration 和 HGT/R-GCN-lite 仍暂停。

## D066：Logged candidate set 足够做离线 ranker，但简单 selector 仍会踩 harmful

- 日期：2026-05-29
- 状态：已采纳
- 背景：D065 已经说明单个 feature slice 不能成为 target gate，但还缺少 candidate-level 证据：baseline 的 logged top actions 是否真的包含足够目标候选，以及简单 ranking policy 是否能在可部署候选内挑出 dynamic oracle target。
- 决策：新增 `scripts/analyze_target_candidate_ranking.py` 与 `tests/test_target_candidate_ranking_analysis.py`。脚本按 target drift slot 展开 baseline `adjusted_top_actions` 中同 action-type candidates，标记 baseline selected、dynamic oracle target、logged/missing oracle、rank/score/role/subnet features，并评估 simple selectors。seed703 true unseen 结果为 84 slots、270 candidate rows、mean logged candidates per slot 3.0，oracle in logged top-k 66/84。`top_logged_alternative` oracle hit 58/84，但包含 4 harmful 和 1 helpful；`user_host_logged_alternative` hit 52/84，仍含 2 harmful；`server_to_user_logged` hit 45/84 且全 neutral。
- 备选方案：把 rank-2 target 作为默认替代；只做 user-host selector；只做 server-to-user selector；把 missing oracle 当作可执行候选；直接进入 actor target head。
- 影响：target-ranking 现在具备 candidate-level 离线数据入口，但下一步必须是 outcome-aware ranker 或 keep/replace classifier，而不是 selector heuristic。训练/部署候选只能使用 logged candidate set；missing oracle 只能作为 coverage gap / upper bound。Stage 5 learned gate、Stage 6 selective actor integration 和图模型升级继续暂停。

## D067：Outcome-aware target ranker 还不能闭环，正样本与候选覆盖不足

- 日期：2026-05-29
- 状态：已采纳
- 背景：D066 证明 logged top-k candidate set 覆盖多数 oracle target，但简单 selector 会同时命中 harmful。下一步需要检验把 candidate rows 转成 outcome-aware keep/select 标签后，是否已经足以训练一个安全 ranker。
- 决策：新增 `scripts/analyze_target_ranker_training_targets.py` 与 `tests/test_target_ranker_training_targets.py`。脚本构造 `single_helpful_only` 与 `batch_positive_safe` 两种目标标签，并用 leave-one-episode-out signature ranker 评估。seed703 true unseen 结果显示：84 slots 中 single helpful logged target 只有 1，single helpful missing oracle 有 3，single harmful logged target 有 4；batch-positive safe logged target 有 25、missing 11。所有 split signature ranker 的 positive hit 都为 0，unsafe selected 为 0；batch-positive 模式只泛化到 episode1 的 neutral oracle rows，不能证明收益。
- 备选方案：直接把 batch-positive safe 当正样本训练 ranker；把 single helpful upper bound 作为可部署策略；忽略 missing helpful oracle；进入 actor target head 或 learned replacement-cost gate。
- 影响：Stage 4 target-ranking 子问题进一步收窄为候选覆盖和 outcome 数据不足。下一步优先评估扩大 `adjusted_top_actions` / target hints / recent target history，或补采样 missing helpful oracle 的反事实候选；在 episode split 出现正向恢复前，Stage 5 learned gate、Stage 6 selective actor integration 和 HGT/R-GCN-lite 继续暂停。

## D068：Top-k 扩展修复 target coverage，但没有修复 outcome 泛化

- 日期：2026-05-29
- 状态：已采纳
- 背景：D067 显示 3/4 helpful oracle 不在 top-3 logged candidates。需要判断 ranker No-Go 是否只是日志 top-k 太窄，还是 outcome 数据本身不足。
- 决策：复用 seed703 true unseen 的 action-responsibility baseline checkpoint，只把 `--action-selection-topk` 从 3 扩到 10。策略行为不变：return 仍为 -15.0，safety failure 0，traffic-control 0。candidate coverage 明显改善：84/84 oracle target 进入 logged top-k，missing oracle 为 0，candidate rows 从 270 增到 821；single helpful logged target 从 1 增到 4，single helpful missing oracle 从 3 降到 0。但 outcome-aware split ranker 仍未恢复正样本：`single_helpful_only` 和 `batch_positive_safe` 两种目标下 positive hit 都为 0，unsafe selected 为 0。
- 备选方案：把 topk10 oracle coverage 直接作为 target-ranker Go；把 batch-positive safe labels 当作可部署正样本；直接扩大到 actor target head；继续停留在 top3 数据上判断 ranker 不可行。
- 影响：Top-k 扩展应成为后续 target-ranking 诊断的默认 coverage 口径，但它不是 Stage 4 Go。当前阻塞点转为 target outcome 样本量和跨 episode 泛化不足；下一步应补更多 episodes/seeds 的 target-oracle、single-intervention 和 batch replay outcome，再评估 learned ranker。Stage 5 learned gate、Stage 6 selective actor integration 和 HGT/R-GCN-lite 继续暂停。

## D069：Topk10 ep4 产生 offline ranker 信号，但仍不能闭环 actor

- 日期：2026-05-29
- 状态：已采纳
- 背景：D068 证明 topk10 修复了 candidate coverage，但 2 episodes 下 split ranker positive hit 仍为 0。需要判断问题是否只是 target outcome 数据量不足，还是 logged candidate/outcome 组合本身不可学。
- 决策：沿用 seed703 true unseen action-responsibility topk10 口径，将 baseline 与 dynamic target source 都扩到 4 episodes，并重跑 target rank gap、single-intervention、batch replay、outcome feature、candidate ranking 和 ranker training audit。Hetero topk10 ep4 return 仍为 -15.0，dynamic topk10 ep4 为 -5.0；两者 safety failure、traffic-control、invalid、mediator 和 mission-critical 均为 0。target drift rows 为 168，oracle in logged top-k 为 168/168；single-intervention 为 8 helpful、6 harmful、154 neutral；batch replay 168/168 applied、fallback 0、mean return delta +8.75。ranker training audit 中 `single_helpful_only` temporal-role-rank 与 exact-target-temporal split ranker 命中 7/8 positive，unsafe selected 0、unknown selected 0，reading 为 `split_signal_promising`；但 `batch_positive_safe` 仍会选择 121-135 个 slots，并带来 9-25 个 unknown selected。
- 备选方案：把 7/8 positive hit 直接视为 Stage 4 Go；把 batch-positive safe 当主要训练标签；直接把 dynamic target oracle/topk10 ranker接入 actor；停止 target-ranker 方向。
- 影响：Target-ranker 子问题从“无正样本泛化”推进到“offline Go-to-validate”。下一步应做跨 episode/seed split、recent target history 和 richer candidate feature 诊断，并在 closed-loop replay 证明不引入 harmful/unknown 前继续禁止 Stage 6 selective actor integration、HGT/R-GCN-lite 和 actor target head。

## D070：Ranker-selected target replay 通过 open-loop 小门，但仍不是 actor Go

- 日期：2026-05-29
- 状态：已采纳
- 背景：D069 的 evidence 仍停在 offline label/split summary。需要把 ranker 选择转成真实可执行的 target replacements，验证它们在 baseline open-loop replay 中是否会产生 invalid/fallback/safety 问题，以及组合 return 是否仍为正。
- 决策：新增 `scripts/build_target_ranker_replacements.py` 与 `tests/test_target_ranker_replacement_builder.py`，将 `target_ranker_rows.csv` 中的 leave-one-split ranker decisions 导出为 `ranker_replacement_rows.csv`。同时给 `scripts/audit_relation_filtered_replacement_replay.py` 增加 `--include-all-baseline-episodes`，让没有 replacement 的 baseline episodes 也计入 replay mean。基于 topk10 ep4 seed703，`single_helpful_only` 的 temporal-role-rank 与 exact-target-temporal 两个 ranker 均导出 20 个 replacements：positive hit 7/8，unsafe selected 0，unknown selected 0，neutral oracle 13。4-episode open-loop replay 中两个 ranker 均 applied 20/20、fallback 0、suppressed 0、mean return delta +5.0、safety/traffic-control 0。
- 备选方案：只看 split summary 不做 replay；直接把 ranker 接入 evaluate actor path；把 dynamic target oracle 当 upper bound；继续扩大 batch-positive weak labels。
- 影响：Stage 4 target-ranker 子问题从 offline Go-to-validate 进一步推进到 open-loop Go-to-validate。但该 replay 仍使用同一 seed703 true unseen 数据，且没有 closed-loop policy target selector 或跨 seed holdout，因此 Stage 6 selective actor integration、actor target head、HGT/R-GCN-lite 继续禁止。下一步应做 evaluation-only target selector 或跨 seed/holdout replay。

## D071：Evaluation-only target selector 通过 closed-loop 小门，但只升级到跨 seed 验证

- 日期：2026-05-29
- 状态：已采纳
- 背景：D070 已证明 split ranker selections 可以在 open-loop replay 中执行并恢复 +5.0 mean delta，但还不能说明 closed-loop evaluation path 中按当前 logits/top-k 动态选择 target 是否仍安全、有效。需要把 target ranker 接入 `evaluate.py`，但必须默认关闭，并明确不是 actor training 或 Stage 6 action head。
- 决策：在 `scripts/evaluate.py` 新增默认关闭的 `--target-ranker-rows` 评估接口，配套 `--target-ranker-target-mode`、`--target-ranker-signature`、`--target-ranker-split-field` 和 action-type 白名单。selector 只从当前 `adjusted_top_actions` 中选择同 action-type、非 baseline target 的候选；当前 split 存在时使用 leave-one-split signatures，当前 split 不存在时使用 all-row signatures；positive/unsafe conflict 被视为 unsafe skip。topk10 ep4 seed703 的 temporal-role-rank 与 exact-target-temporal closed-loop eval 均把 mean return 从 baseline -15.0 提到 -10.0，target-ranker selected 21 rows，traffic-control/safety failure 为 0；temporal/exact unsafe skips 分别为 36/15。
- 备选方案：直接把 ranker replacement rows 当脚本化动作注入；不接入 evaluate，只继续 open-loop replay；把 selector 直接接进训练 rollout 或 actor action head；取消 action-type 白名单。
- 影响：Target ranker 从 open-loop Go-to-validate 升级为 closed-loop evaluation-only Go-to-cross-seed。由于训练表和评估仍来自同一 seed703/topk10 ep4 口径，不能视为多 seed Go，也不能启动 Stage 6 selective actor integration 或 HGT/R-GCN-lite。下一步必须做 holdout/cross-seed target-ranker rows、recent target history / richer candidate features，或更严格的 frozen-actor policy-update 诊断。

## D072：Target-ranker selector 通过首个 holdout eval seed，但仍不是跨 train seed Go

- 日期：2026-05-29
- 状态：已采纳
- 背景：D071 的 closed-loop selector 仍在 seed1803 口径内验证，可能只是复用了同一 eval seed 的局部 target pattern。需要用同一 frozen checkpoint 和同一 ranker rows，在新的 true-unseen eval seed 上检查是否仍能改善 return 且不引入 safety/traffic 风险。
- 决策：使用 seed1803 topk10 ep4 `target_ranker_rows.csv`，在 true unseen seed1804 上跑 baseline、temporal-role-rank selector 和 exact-target-temporal selector。Baseline 4 episode returns 为 `[-10,-20,-10,-25]`，mean -16.25。Temporal/exact selector returns 均为 `[-10,0,-10,-25]`，mean -11.25，改善 +5.0；两个 selector run 各 selected 14 rows，traffic-control、invalid、mediator、mission-critical 均为 0。Temporal selector unsafe skips 27，exact selector unsafe skips 13。
- 备选方案：只相信 seed1803 closed-loop 结果；直接进入 actor target head；先做更多 offline ranker feature 而不做 holdout eval；把 exact signature 作为硬编码目标 prior。
- 影响：Target ranker 从 single eval seed closed-loop Go-to-cross-seed 推进到“首个 holdout eval seed pass”。这支持继续投入 target-ranking learner / richer candidate features，但仍不满足跨 train seed、跨 ranker-source 或论文级 confirm。Stage 6 selective actor integration、learned replacement-cost gate 和 HGT/R-GCN-lite 继续暂停。

## D073：Temporal target-ranker 通过三 holdout eval seeds，但 exact signature 泛化不足

- 日期：2026-05-29
- 状态：已采纳
- 背景：D072 只覆盖一个 holdout eval seed。为了判断 target-ranker 是否只是偶然命中 seed1804，需要继续用相同 frozen seed703 init-fix checkpoint 与 seed1803 topk10 ep4 ranker rows，在更多 true-unseen holdout seeds 上复核。
- 决策：补跑 true-unseen seed1805/1806 的 baseline、temporal-role-rank selector 和 exact-target-temporal selector。Seed1805 baseline -21.25，temporal -8.75，exact -16.25；seed1806 baseline -28.75，temporal -12.50，exact -28.75。合并 seeds1804/1805/1806 后，baseline mean -22.08，temporal mean -10.83，exact mean -18.75。Temporal selector 三个 holdout seeds 均改善，selected 56 rows、unsafe skips 93；exact selected 35 rows、unsafe skips 30，但 seed1806 no-op。所有 run 的 invalid、mediator、mission-critical block 和 traffic-control 都为 0。
- 备选方案：把首个 holdout seed pass 直接视作充分泛化；只保留 exact signature；把 selector 直接接入训练 rollout；继续扩大 actor 改动而不做跨 train seed。
- 影响：Temporal-role-rank 可作为 Stage 4 target-ranking 的优先候选继续验证；exact-target-temporal 只能作为保守消融或 feature baseline。该证据仍共享同一 train seed703 checkpoint 与 seed1803 ranker source，所以不能触发 learned replacement-cost gate、Stage 6 selective actor integration 或 HGT/R-GCN-lite。下一步优先跨 train seed / cross-ranker-source，并加入 recent target history、candidate score calibration 和 responsibility-order features。

## D074：Seed703 target-ranker rows 不能直接迁移到 seed702 checkpoint

- 日期：2026-05-29
- 状态：已采纳
- 背景：D073 只证明 seed703 checkpoint 下的 eval-seed holdout，仍可能无法跨 train checkpoint。需要把同一 target-ranker rows 迁移到 seed702 Stage 4 confirm checkpoint，检查 selector 是否仍能触发、是否有 return/safety 影响。
- 决策：使用 seed702 `m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt`，在 true-unseen seeds1804/1805/1806 上运行 baseline、temporal-role-rank selector 和 exact-target-temporal selector。三 seed 聚合 baseline、temporal、exact 都为 -21.25；每个 seed 上 selector returns 与 baseline 完全一致。Temporal/exact selected 0、unsafe skips 0；每个 selector run 的原因分布都是 `action_type_filtered=304`、`no_matching_signature=76`。所有 invalid、mediator、mission-critical block 为 0，traffic-control rate 为 0.2。
- 备选方案：只根据 seed703 holdout 结果宣称 cross-seed Go；继续补更多 seed703 eval seeds；直接把 temporal selector 接入 actor；忽略 selected=0 只看 safety clean。
- 影响：当前 target-ranker signatures 是 policy/checkpoint-distribution specific，不能直接作为跨 train seed ranker。Stage 4 target-ranking 仍值得推进，但下一步必须生成 train-seed-specific target-outcome/ranker source，或把 recent target history、candidate score calibration、policy/checkpoint-conditioned signatures 纳入 ranker。Stage 6 selective actor integration 和 learned replacement-cost gate 继续禁止。

## D075：Seed702 train-specific dynamic source 不是可用 target oracle

- 日期：2026-05-30
- 状态：已采纳
- 背景：D074 说明 seed703 ranker rows 迁移到 seed702 checkpoint 后 selector selected 0。下一步需要检查是否可以为 seed702 checkpoint 自己生成 train-seed-specific target-outcome/ranker source，从而避免跨 checkpoint signature mismatch。
- 决策：使用 seed702 dynamic confirm checkpoint 在 true-unseen seed1804 上补跑 topk10 ep4 target source，并与 seed702 Hetero action_resp012 topk10 ep4 baseline 做 target rank-gap probe。结果显示 dynamic source mean return -78.75，明显差于 Hetero baseline -30.0；target drift 只有 14 rows，candidate target in baseline top-k rate 为 0.0，且 14/14 都是 `blue_agent_4 Analyse public_access_zone_subnet_user_host_0 -> admin_network_subnet_server_host_1`。因此该 source 不作为更优 target oracle，不生成 target ranker rows，也不启动 closed-loop holdout selector。
- 备选方案：即使 dynamic source 更差也继续做 single-intervention/ranker training；把这 14 个 target drift 当作负样本继续训练；回到 seed703 temporal selector 直接放权；进入 Stage 6 actor action head。
- 影响：Stage 4 target-ranking 方向仍有 seed703 分布内正向证据，但 seed702 上既没有跨 checkpoint row 迁移，也没有可用 dynamic source。下一步应转向 policy/checkpoint-conditioned signatures、recent target history、candidate score calibration、responsibility-order features，或先寻找 seed702 下真正优于 Hetero baseline 的 target source。Stage 5 learned gate、Stage 6 selective actor integration 和 HGT/R-GCN-lite 继续禁止。

## D076：Target-ranker 迁移失败来自 policy/checkpoint action-target 分布漂移

- 日期：2026-05-30
- 状态：已采纳
- 背景：D074 只给出 closed-loop eval 里的 `selected=0` 和 reason 分布；D075 又说明 seed702 dynamic source 本身不是可用 oracle。仍需区分 seed703 ranker 迁移失败是缺少 top-k alternative、action-type eligibility 太低，还是 signature 本身与 seed702 policy distribution 不重合。
- 决策：新增 `scripts/analyze_target_ranker_transfer.py` 与 `tests/test_target_ranker_transfer_analysis.py`。脚本读取 `target_ranker_rows.csv` 和目标 baseline `action_selection.jsonl`，离线复现 target-ranker signature matching，输出 eligible rows、candidate slots、usable/unsafe signature matches、selected rows 和 no-match target patterns。使用 seed703 topk10 ep4 ranker rows 扫描 seed703 holdouts 与 seed702 cross-checkpoint baseline logs：seed703 holdouts 每 run eligible 304/380，temporal-role-rank selected 6/9/9，exact-target-temporal selected 6/6/3；seed702 每 run eligible 76/380，temporal/exact selected 全为 0，usable/unsafe signature matches 全为 0。seed702 的 action-type filtered rows 主要是 Monitor、AllowTrafficZone、Remove；eligible rows 集中在 `blue_agent_4 DeployDecoy office_network_subnet_server_host_2` 和 `blue_agent_4 Analyse public_access_zone_subnet_user_host_0`，与 seed703 ranker signatures 不重合。
- 备选方案：继续只看 `evaluate.py` 的 reason counters；直接扩大 allowed action types；把 exact signature 或 temporal signature 直接写成 policy prior；进入 learned replacement-cost gate 或 actor target head。
- 影响：Stage 4 target-ranker 下一步必须显式处理 policy/checkpoint distribution。仅增加 eval seeds 或复用 seed703 signatures 不会解决 seed702；需要 policy-conditioned signatures、recent target history、candidate score calibration、responsibility-order/action-type conditioning，或先构造 seed702 下真正正向的 source/ranker rows。在 transfer coverage 出现非零 usable match 并通过 closed-loop return/safety 前，Stage 5 learned gate、Stage 6 selective actor integration 和 HGT/R-GCN-lite 继续禁止。

## D077：宽松 target-ranker signatures 不能解锁跨 checkpoint 迁移

- 日期：2026-05-30
- 状态：已采纳
- 背景：D076 把 seed702 no-op 定位为 action-target distribution shift，但仍需排除另一种可能：现有 `temporal_role_rank` / `exact_target_temporal` signature 太窄，导致本来可迁移的 role/target pattern 被 rank/score/step 等字段挡住。
- 决策：扩展 `scripts/analyze_target_ranker_training_targets.py` 的 `SIGNATURES`，加入 `action_role`、`agent_action_role`、`temporal_action_role`、`action_target`、`agent_action_target`、`temporal_action_target`、`agent_temporal_action_target`，并让 `scripts/analyze_target_ranker_transfer.py` 支持 `--signature all` 一次性 sweep。结果显示：seed703 源训练目标里 `temporal_role_rank` 与 `exact_target_temporal` 仍是唯一 unsafe=0、unknown=0 且 positive hit 7/8 的 single-helpful split signal；`role_rank`、`rank_score_role` 和 temporal/action target variants 虽能增加 selected rows，但会选择 unknown candidates。迁移到 seed703 holdouts 时宽松 signatures 可增加 selected rows，例如 role_rank selected 152、rank_score_role selected 60；迁移到 seed702 cross-checkpoint 时全部 11 个 signatures selected 0，usable matches 0。
- 备选方案：直接把 `role_rank` 或 `rank_score_role` 作为更强 selector 进入 closed-loop；扩大 allowed action types 到 Monitor/Remove/AllowTrafficZone；将宽松 role signature 作为 actor target prior；跳过 target-ranker 继续 Stage 6。
- 影响：cross-checkpoint no-op 不能通过简单放宽 signature 解决。宽松 signature 在同 distribution 内会增加覆盖，但安全证据更弱，且对 seed702 仍无正向 overlap。下一步必须加入真正的 policy/checkpoint-conditioned features、recent target history、candidate score calibration，或寻找 seed702 下更优 target source；Stage 6 selective actor integration 继续禁止。

## D078：Recent target history 不能单独解除 Stage 4 target-ranker 跨 checkpoint 阻塞

- 日期：2026-05-30
- 状态：已采纳
- 背景：D077 排除了“放宽 signature 就能迁移”的解释，但还没有验证 recent target history 是否能把 seed703 source 与 seed702 checkpoint 的 target 分布重新对齐。按 staged gate，history 只能作为离线/评估期诊断特征，不能直接进入 actor action head。
- 决策：在 `scripts/analyze_target_candidate_ranking.py`、`scripts/analyze_target_ranker_training_targets.py`、`scripts/analyze_target_ranker_transfer.py` 和 `scripts/evaluate.py` 中加入 previous-step target history features。history 以 episode 内上一环境步为边界，同一步多 agent 不互相泄漏；新增 `history_target`、`agent_history_target`、`temporal_history_target`、`role_rank_history` signatures，并补充 targeted tests。基于 seed703 topk10 ep4 source 重建 candidate/ranker rows 后，candidate coverage 仍为 168/168，single-helpful 正样本仍为 8。源侧 `temporal_role_rank` 与 `exact_target_temporal` 仍是最干净 single-helpful split signal；history-only signatures 要么命中 known harmful，要么引入 unknown。seed703 holdouts 中 history variants selected 19-146 rows，但 seed702 cross-checkpoint 所有 history/non-history signatures 仍 selected 0、usable matches 0。
- 备选方案：把 recent target history 直接作为 hard signature 放进 closed-loop selector；把 `role_rank_history` 的高 selected rows 当作 Stage 4 Go；扩大 allowed actions 到 seed702 常见的 Monitor/AllowTrafficZone/Remove；无视 seed702 selected 0 进入 Stage 6 actor target head。
- 影响：Stage 4 target-ranker 的阻塞点进一步确定为 policy/checkpoint distribution shift，而不是缺少 recent-history state。History 特征可以保留给 learned ranker 或 policy-conditioned calibration，但不能单独作为跨 seed selector。当前计划执行位置是 Stage 4 validation 卡口：Stage 0-3 已通过，Stage 4 有单 seed/分布内正向证据但未多 seed Go，Stage 5 仍 Hold，Stage 6 selective actor integration 继续 No-Go。

## D079：Seed702 no-op 是候选 profile 无正向源覆盖，不是 selector 漏选

- 日期：2026-05-30
- 状态：已采纳
- 背景：D078 已证明 recent history hard signature 不能让 seed703 source 迁移到 seed702 checkpoint，但 `selected=0` 仍可能有两种解释：selector 实现太保守，或 seed702 当前 top-k alternatives 的 rank/score/target profile 本来就没有源侧正向覆盖。需要把 transfer audit 从 action-row level 下钻到 candidate-profile level。
- 决策：扩展 `scripts/analyze_target_ranker_transfer.py`，新增 `target_ranker_transfer_candidate_rows.csv` 与 `target_ranker_transfer_candidate_summary.csv`。每个 candidate row 记录同 action-type alternative target 的 rank bucket、score delta bucket、target role transition、history features、signature key，以及是否命中 source positive/unsafe/usable signature。seed703 holdouts 中每个 signature 有 7708 candidate rows、912 eligible slots，`temporal_role_rank` usable 48/unsafe 3，`role_rank` usable 302/unsafe 304。seed702 cross-checkpoint 中每个 signature 有 2052 candidate rows、228 eligible slots，但全部 strict/relaxed/history signatures usable candidate rows 为 0；只有过宽的 `action_role` / `temporal_action_role` 命中 unsafe signatures。seed702 no-source profiles 主要是 `blue_agent_4 DeployDecoy office_network_subnet_server_host_2 -> public/admin user_host`，多为 rank4+ 或 rank_gt5 且 score delta < -0.20。
- 备选方案：继续把 no-op 归因于 selector row summary 不够细；直接扩大 allowed action types；把 rank4+/score-low user-host candidates 当作探索动作；继续硬加 target/profile signatures；进入 Stage 6 actor target head。
- 影响：Stage 4 target-ranker 的下一步应从 hard signature matching 转为 policy/checkpoint-conditioned learned ranker、score calibration 或寻找 seed702 正向 source。当前证据不支持扩大 hard selector，也不支持 Stage 6 selective actor integration；HGT/R-GCN-lite 也仍无进入条件。

## D080：Broader feature backoff 仍不能解锁 seed702 target-ranker 迁移

- 日期：2026-05-30
- 状态：已采纳
- 背景：D079 证明 seed702 candidate profiles 没有 hard signature usable coverage，但 learned ranker 不一定只使用严格 signature。需要进一步验证更粗的 feature family，例如 action/role/rank/score/history backoff，是否能为 seed702 candidates 提供 clean positive source support。
- 决策：新增 `scripts/analyze_target_ranker_feature_support.py` 与 `tests/test_target_ranker_feature_support.py`。脚本读取 source `target_ranker_rows.csv` 和 transfer candidate rows，按 `run_label + slot_key + candidate_index` 去重目标候选，再用 `action_role_score`、`agent_action_role_score`、`role_score`、`action_score`、`score_only` 等 feature families 聚合 source positive/unsafe/neutral support。seed703 holdouts 去重后 7708 candidate rows，`score_only` clean usable 112、mixed 331，`role_score` clean 70、mixed 111、unsafe 13，`action_role_score` clean 68、mixed 57、unsafe 13；说明分布内有少量 learned/backoff signal，但风险高。seed702 cross-checkpoint 去重后 2052 candidate rows，所有带 agent/action/role/history 语义的 feature families clean usable 为 0；只有 `score_only` 在 seed1806 有 13 行 clean support，且全部来自同一 rank/score 桶 profile。
- 备选方案：把 `score_only` 作为硬规则 selector；把 seed703 分布内 clean support 当作跨 checkpoint Go；继续人工扩展 signature list；直接把 target score calibration 接进 actor target head。
- 影响：Stage 4 target-ranker 仍未取得跨 train checkpoint positive evidence。`score_only` 信号过粗，缺少 relation/action/target 语义和安全解释，只能作为 learned calibration 的候选特征，不能成为 deployment gate。下一步若继续 target-ranker，应做 policy/checkpoint-conditioned learned ranker、score calibration 或寻找 seed702 下真正优于 Hetero baseline 的 target source；Stage 6 selective actor integration 和 HGT/R-GCN-lite 继续禁止。

## D081：`score_only` 负对照只能作为校准候选，不是 target selector

- 日期：2026-05-30
- 状态：已采纳
- 背景：D080 发现 seed702 cross-checkpoint 中唯一 clean feature support 是 `score_only=rank_4_5|score_minus_0_10_to_0_05` 的 13 行。虽然该 feature 缺少语义，但仍需确认它是否隐藏了可复放的局部收益。
- 决策：新增 `scripts/build_feature_support_replacements.py` 与 `tests/test_feature_support_replacement_builder.py`。脚本从 feature-support rows 过滤指定 feature family/support state，去重后导出 replay-compatible `ranker_replacement_rows.csv`，并把 coarse `score_only` 标记为 negative control。将 seed702 唯一 13 条 `score_only` clean support 导出后，在 holdout1806 baseline 上运行 single-intervention replay：13/13 replacements applied，13/13 clean，fallback_after_target 0；helpful 0、harmful 0、neutral 13，mean/min/max return delta 均为 0.0。
- 备选方案：不做 replay、仅凭 support summary 判定；把 `score_only` 直接加入 evaluation-only selector；扩大到 action head target prior；把 neutral result 解读为安全可用。
- 影响：`score_only` 现在被实验证实为 neutral negative-control signal。它可以保留为 learned score calibration 的候选输入，但不能作为 hard selector、runtime gate 或 Stage 6 actor target head。Stage 4 target-ranker 下一步仍必须是 policy/checkpoint-conditioned learned ranker、score calibration，或找到 seed702 下真正正向的 target source。

## D082：Target score calibration scorecard 仍不能解锁 seed702

- 日期：2026-05-30
- 状态：已采纳
- 背景：D081 证明 `score_only` 单独 replay 为 neutral，但还没有检查 rank/score/action/role/policy scorecard 是否能用概率校准替代 hard signature。按 staged gate，该诊断只能作为离线 score calibration，不允许直接进入 actor target head。
- 决策：新增 `scripts/analyze_target_score_calibration.py` 与 `tests/test_target_score_calibration.py`。脚本从 seed703 source rows 拟合 smoothed scorecard，对 `score`、`action_score`、`role_score` 和 `policy_score` 做 episode split source CV，并在 seed703 holdouts 与 seed702 cross-checkpoint candidate rows 上做去重 projection。source CV 当前阈值下没有 unsafe hits，但会选中 unverified unknown rows；`policy_score` selected 51、positive 0、unknown 49。seed703 holdout projection selected 98/60/78/153；seed702 cross-checkpoint 只导出 `score` 13 与 `policy_score` 1。14 个 seed702 replacements 在 holdout1806 single-intervention replay 中全部 applied/clean，但 helpful 0、harmful 0、neutral 14，mean delta 0.0。
- 备选方案：把 transfer projection selected rows 当作 Go；把 `policy_score` 的高触发数接进 selector；忽略 source CV unknown；把 seed702 clean neutral replay 解读为安全可放权；启动 Stage 6 actor target head。
- 影响：Score calibration 仍不能提供跨 train checkpoint positive evidence。它支持继续设计 richer learned / policy-conditioned target ranker，但不支持 runtime gate、learned replacement-cost gate 或 Stage 6 selective actor integration。

## D083：简单 policy/history learned ranker 也不能解锁 Stage 4

- 日期：2026-05-30
- 状态：已采纳
- 背景：D082 排除了 smoothed scorecard，但仍需检查一个真正有参数学习的轻量 ranker 是否能利用 policy/history features 跨 checkpoint 迁移。按 staged gate，该模型只能作为离线诊断，不能接入 actor、mediator 或 evaluation selector。
- 决策：新增 `scripts/analyze_target_learned_ranker.py` 与 `tests/test_target_learned_ranker.py`。脚本训练 logistic positive/unsafe ranker，feature presets 包括 `score`、`action_score`、`policy`、`policy_history`，并输出 source CV、transfer projection 与 replay-compatible replacements。Source CV 显示 `score`/`action_score` 不选 known harmful 但仍有 unknown/no-positive recovery；`policy` selected 24、positive 6、unsafe 1；`policy_history` selected 20、positive 6、unsafe 2。Seed703 holdout projection selected 98/60/18/80；seed702 cross-checkpoint selected 13/0/4/3。过滤 seed702 holdout1806 后导出 18 replacements，single-intervention replay applied/clean 18/18，helpful 0、harmful 0、neutral 18、mean delta 0.0。
- 备选方案：把 learned transfer projection 当作 Go；只看 policy/history 的 positive hit 而忽略 known harmful；把 seed702 neutral replay 解读成安全可部署；继续调 logistic 阈值直到 selected 变多；进入 learned replacement-cost gate 或 Stage 6 actor target head。
- 影响：简单 learned ranker 仍不是跨 checkpoint target-ranker。它进一步说明当前源侧标签与特征无法同时做到 source safety 和 seed702 positive replay。下一步应寻找 seed702 下真正正向的 source、设计更强的 outcome labels，或转向更保守 critic/frozen-actor update；Stage 6 selective actor integration 继续禁止。

## D084：Seed702 现成 target source mining 未找到可用正向源

- 日期：2026-05-30
- 状态：已采纳
- 背景：D075 已证明 seed702 dynamic source1804 不是可用 oracle；D080-D083 又排除了 feature support、score calibration 和简单 learned ranker。仍需系统检查现有 seed702 / old-main / Stage 5 运行中是否已经存在“return 更高、安全干净、且能提供 same-action target drift”的 target source，避免继续凭单个 negative control 下结论。
- 决策：新增 `scripts/analyze_target_source_candidates.py` 与 `tests/test_target_source_candidate_analysis.py`。脚本对 baseline/candidate run 的 `episode.jsonl`、`action_selection.jsonl` 和 `config.json` 做离线 source mining：只有 eval seed 匹配、candidate return 改善、candidate safety clean、存在 same-action non-empty target drift 且 candidate target 在 baseline adjusted top-k 中，才判为 `positive_target_source_candidate`。在 seed702 true-unseen holdouts1804/1805/1806 上比较 3 个 Hetero baseline 与 11 个候选源，共 33 pairs、usable 0；same-eval temporal/exact selector replay 均 target drift 0、return delta 0，dynamic1804 与 M8 dynamic/entity 候选 return 明显更差。补查 eval1802 的 Hetero baseline、Stage 5 evidence、M8 compact dynamic、M9 dynamic/hetero relation 共 4 pairs，也为 usable 0；Stage 5 evidence 与 baseline 同 return 且无 target drift，M9 hetero relation safety 不干净。
- 备选方案：把跨 eval seed 的 target drift rows 当成 source；继续逐个手工搜索旧 runs；把 no-return-improvement 的 selector replay 当作安全可用 source；直接进入 actor target head；放弃 Stage 4 继续推进。
- 影响：现有日志中没有 seed702 下可用于 target-ranker 的正向 source。Stage 4 target-ranker 卡口从“找现成 source”转为“需要新 source collection / 更强 outcome labels / conservative critic or frozen-actor update”。Stage 5 relation gate 继续 Hold；Stage 6 selective actor integration 和 HGT/R-GCN-lite 继续禁止。

## D085：Actor/critic drift audit 支持先补干净 provenance，而不是直接放权 actor

- 日期：2026-05-30
- 状态：已采纳
- 背景：D084 后，Stage 4 的可行下一步之一是 conservative critic/frozen-actor update。执行该分支前需要先确认所谓 critic-only Hetero runs 是否已经显著移动 actor-path 参数，以及 seed702/seed703 checkpoint 是否处在同一代码 provenance 下。
- 决策：新增 `scripts/analyze_actor_critic_drift.py` 与 `tests/test_actor_critic_drift_analysis.py`，按 actor heads、shared actor encoder、critic head、critic graph encoder 分组比较 checkpoint 参数漂移，并支持按 checkpoint metadata/seed 重建 initial policy。审计 `dynamic702/hetero702/dynamic703/hetero703(init-fix)` 后，seed703 Hetero-vs-dynamic 的 actor_heads relative L2 delta 为 0.022、shared_actor_encoder 为 0.036、critic_head 为 0.025，属于小漂移；但 seed702 old Hetero-vs-dynamic 的 actor_heads relative L2 delta 为 1.424、shared_actor_encoder 为 1.131，且 `initial__vs__hetero702` 同样异常大。
- 备选方案：不看 checkpoint drift，直接实现 freeze-actor 训练；把 seed702 old confirm 继续当作干净 Stage 4 正证据；只看 evaluation return 不审计参数 provenance；直接进入 Stage 6。
- 影响：seed703 init-fix 结果说明当前 true-unseen gap 不能简单解释为“大规模 actor 参数漂移”；seed702 old confirm 的异常漂移说明其 provenance 需谨慎，不能作为当前代码下的 clean actor-drift 依据。下一步应优先补当前代码下的 clean seed702/seed703 init-fix provenance 对照，或做 frozen-actor / lower-policy-loss 小门；Stage 6 selective actor integration 继续禁止。

## D086：Frozen-policy update 小门可用于 Stage 4 conservative validation

- 日期：2026-05-30
- 状态：已采纳
- 背景：D085 指出下一步需要 clean provenance 或 frozen/lower-policy-loss 小门。为了避免 Stage 4 诊断继续混入 actor path drift，需要一个默认不改变旧训练行为、但能显式关闭 actor-side PPO/policy terms 的开关。
- 决策：在 `scripts/train.py` 中新增 `--graph-policy-loss-coef`，默认 1.0 保持历史 Graph-HMARL update；当设为 0.0 时，policy loss、PPO entropy bonus、preference loss、intent entropy/balance/margin loss 和 responsibility router prior loss 都乘以 0，而 value loss 与 critic auxiliary loss 不受该系数影响。配套测试 `test_graph_policy_loss_coef_zero_keeps_actor_path_fixed` 证明在独立 `critic_graph_encoder` 下，`graph_policy_loss_coef=0.0` 后 actor heads 与 shared actor encoder 参数不变，而 critic/critic-graph path 仍更新。
- 备选方案：手动冻结参数 `requires_grad`；把 `graph_value_loss_coef` 调小但仍允许 actor policy term 更新；继续只依赖 checkpoint drift audit；直接进入 Stage 6 actor head。
- 影响：Stage 4 现在具备更干净的 conservative update 工具链。seed702 2-update smoke 记录 `weighted_graph_policy_loss=0.0` 与 `weighted_graph_entropy_bonus=0.0`，drift audit 显示 initial vs frozen checkpoint 的 actor-path relative delta 为 0，critic graph encoder relative delta 为 0.0037。该结果只证明小门可用，不证明 return 稳健；下一步仍需 10-20 update 或 clean provenance confirm。Stage 5 保持 Hold，Stage 6 selective actor integration 继续禁止。

## D087：降低或冻结 Graph policy loss 不能修复 seed703 residual gap

- 日期：2026-05-30
- 状态：已采纳
- 背景：D086 只证明 frozen-policy 小门可运行，还没有判断 conservative policy update 是否能解决 seed703 true-unseen gap。需要用同一 seed703、同一 10-update 预算复核 `graph_policy_loss_coef=0.1` 与 `0.0`。
- 决策：运行 `m13_stage4_policycoef01_advnone_vcoef01_seed703` 与 `m13_stage4_frozen_policy_advnone_vcoef01_seed703`。`coef=0.1` 下 actor drift 比 advnone 更小，initial vs checkpoint 的 actor_heads/shared_encoder relative L2 为 0.010987/0.009953，但 default/mission/unseen return 仍为 -5.0/0.0/-30.0；`coef=0.0` 下 actor path drift 为 0，critic graph path 更新，但 return 为 -2.5/-25.0/-30.0，mission shift 退化。两组 safety failure 与 traffic-control rate 均为 0。
- 备选方案：继续扫 `graph_policy_loss_coef=0.025/0.05/0.2`；把 actor drift 更小误判为算法修复；将 frozen-policy return 作为 Stage 4 Go；直接进入 Stage 6 actor action head。
- 影响：Stage 4 seed703 residual gap 不能归因于 actor update 幅度过大，也不能靠简单冻结 actor 修复。`graph_policy_loss_coef` 保留为 provenance/diagnostic 工具，但不再作为主要修复方向继续扫系数。下一步应回到更强 outcome/source collection、policy/checkpoint-conditioned target ranker，或重新设计 critic objective/auxiliary target；Stage 5 Hold，Stage 6 selective actor integration 继续禁止。

## D088：Policy-near target alternatives 不是 seed702 正向 source

- 日期：2026-05-30
- 状态：已采纳
- 背景：D084-D087 之后，Stage 4 的主要缺口是缺少 seed702 下可迁移的正向 target/outcome labels。需要检查一个更直接的假设：当前 seed702 policy 自己的 adjusted top-k 里是否已经有“很近但没选”的同 action-type target，只是缺少 replay 标签。
- 决策：新增 `scripts/build_policy_candidate_replacements.py` 与 `tests/test_policy_candidate_replacement_builder.py`，从 baseline `adjusted_top_actions` 中导出 `Analyse` / `DeployDecoy` 的同 action-type、不同 target replacement rows，并在 true-unseen holdouts1804/1805/1806 上做 full single-intervention replay。每个 holdout 76 rows，合计 228/228 applied+clean、fallback_after_target 0；helpful 0、harmful 14、neutral 214，max invalid/preference violation 0。harmful 全部来自 `DeployDecoy office_network_subnet_server_host_2 -> office_network_subnet_server_host_1`；`Analyse` replacements 全部 neutral。
- 备选方案：只跑前 20 个候选就下结论；把 neutral rows 当作安全可用正样本；把 policy top-k 最近 target 直接作为 hard selector；继续用 seed703 source labels 迁移到 seed702；跳到 Stage 6 actor target head。
- 影响：当前 policy-near candidate pool 不能作为 seed702 target-ranker 正向 source，也不能作为 learned replacement-cost gate 或 actor target head 的放权依据。它应进入负样本 / replacement-risk 先验，尤其是 `DeployDecoy server_host_2 -> server_host_1` 的局部 harmful profile。下一步若继续 Stage 4，必须主动采集 seed702 正向 source、设计更强 policy/checkpoint-conditioned outcome labels，或重设 critic objective / auxiliary target；Stage 5 Hold，Stage 6 selective actor integration 继续禁止。

## D089：Seed702 policy top10 全候选出现稀疏正向 profile，但总体仍禁止放权

- 日期：2026-05-30
- 状态：已采纳
- 背景：D088 只检查了每个 slot 最近的 1 个 alternative target，可能漏掉 rank 更低但 outcome 更好的候选。为了避免把“最近候选 No-Go”误读成“top-k 全无正样本”，需要扩展到 rank≤10 的全部同 action-type target。
- 决策：用 `scripts/build_policy_candidate_replacements.py --candidate-rank-max 10 --max-candidates-per-slot 0` 在 seed702 true-unseen holdouts1804/1805/1806 上导出每 run 684 rows，并新增 `scripts/analyze_policy_candidate_outcomes.py` 做 outcome/profile join。全量 single-intervention 合计 2052/2052 applied+clean，helpful 2、harmful 152、neutral 1898，invalid/preference violation 为 0。唯一 clean-positive transition 是 `DeployDecoy office_network_subnet_server_host_1 -> DeployDecoy office_network_subnet_user_host_4`：合计 10 rows 中 helpful 2、harmful 0、neutral 8；在 1804/1805 做 profile batch replay时各 applied 5、fallback 0、mean delta +10.0、safety 0。
- 备选方案：因为出现 2 个 helpful 就直接接入 selector；因为 harmful 很多就丢弃整个 top10 outcome dataset；只保留 helpful 行、不保留 neutral profile 和 harmful negatives；跳过 profile-level validation 进入 Stage 6 action head。
- 影响：top10 全候选证明 seed702 policy slate 中存在稀疏可用 positive source，但总体是 harmful-dominated，不能直接部署。下一步可以把 clean-positive transition 作为 seed702 source-label candidate，做 leave-one-run / cross-holdout profile validation 或 policy-conditioned ranker source 构造；同时将 `DeployDecoy office_network_subnet_server_host_2 -> *` harmful transitions 固化为 replacement-risk negative evidence。Stage 5 Hold，Stage 6 selective actor integration 继续禁止。

## D090：Clean-positive profile 可在 1804/1805 互迁，但覆盖不足以放权

- 日期：2026-05-30
- 状态：已采纳
- 背景：D089 发现唯一 clean-positive exact transition `DeployDecoy office_network_subnet_server_host_1 -> DeployDecoy office_network_subnet_user_host_4`，但同源 batch replay 仍可能只是 hindsight selection。需要用 source outcome profile 去选择另一个 holdout 的 target replacement rows，验证它是否具备跨 holdout 可复放性。
- 决策：新增 `scripts/build_policy_candidate_profile_transfer.py` 与 `tests/test_policy_candidate_profile_transfer.py`。该脚本只用 source outcome rows 判断 clean-positive profile，再投影到 target replacement rows，不读取 target outcome label。1804->1805 与 1805->1804 均 selected 5 rows，batch replay 均为 5/5 applied、fallback 0、mean filtered return delta +10.0、min 0、max +40、safety failure 0。1804->1806 与 1805->1806 selected 0，reading 为 `no_target_profile_coverage`。
- 备选方案：把同源 batch replay 当作足够证据；用 target outcome label 直接挑 target rows；因为 1804/1805 互迁成功就接入 runtime selector；因为 1806 无覆盖就否定该 profile 本身。
- 影响：该 profile 已从“同源 hindsight positive”升级为“1804/1805 cross-holdout source-label candidate”，但覆盖仍非常窄，不能支持 learned replacement-cost gate、Stage 6 selective actor integration 或 actor target head。下一步应做 policy/checkpoint-conditioned profile/ranker 特征，或主动采集 seed702 正向 source；1806 无覆盖需要记录为 coverage No-Go，而不是 safety/return 负证据。

## D091：Broader policy-candidate profile family 不能扩大 Stage 4 覆盖

- 日期：2026-05-30
- 状态：已采纳
- 背景：D090 证明 exact transition profile 在 1804/1805 之间可复放，但覆盖太窄，尤其 1806 完全无 target profile coverage。需要判断是否能把 exact transition 放宽为 action/role/rank/score/policy family，从而形成更泛化的 seed702 profile source。
- 决策：新增 `scripts/analyze_policy_candidate_profile_generalization.py` 与 `tests/test_policy_candidate_profile_generalization.py`。脚本使用 source outcome rows 构造 clean-positive profile family，并只在 validation summary 中读取 target outcome label。三组 leave-target 审计显示：1804+1805->1806 中 exact transition source clean-positive profile 为 1 但 target selected 0；`action_role`、`action_role_rank`、`action_role_score`、`action_role_rank_score`、`agent_action_role_rank_score` 均没有 source clean-positive profile，且各有 1 个 source harmful-contaminated profile。1804+1806->1805 与 1805+1806->1804 只有 exact transition selected 5 rows，target helpful 1、harmful 0、neutral 4、mean delta +8.0。
- 备选方案：把 `server_host->user_host`、rank bucket 或 score bucket 直接当成泛化 profile；忽略 source harmful contamination；因为 1804/1805 exact profile positive 就扩大为 hard selector；继续调 wider signature 直到 selected rows 变多。
- 影响：Stage 4 profile source 的边界更清楚：exact transition 是窄覆盖正证据，broader family 不是安全泛化证据。当前不能启动 learned replacement-cost gate、runtime hard selector、actor target head 或 Stage 6 selective actor integration。下一步若继续 target/profile 方向，应主动采集 seed702 正向 source，或引入 policy/checkpoint-conditioned labels 与更强 outcome supervision。

## D092：Active action-switch candidate source 有局部正样本，但总体不能放权

- 日期：2026-05-30
- 状态：已采纳
- 背景：D088-D091 已证明 same-action target candidate 近邻、top10 全候选、exact profile transfer 和 broader profile family 都不能给出可部署的 Stage 4 gate。仍需检查另一个可能性：seed702 的正向 source 是否不是同 action-type target drift，而是当前 policy 在 no-target `Monitor/Stabilize/Sleep` 处压住了 host-level `Analyse/DeployDecoy/Restore/Remove` 候选。
- 决策：扩展 `scripts/build_policy_candidate_replacements.py`，默认保持同 action-type target replay 不变，但显式传入 `--top-actions-field candidate_top_actions --baseline-action-types Monitor Stabilize Sleep --allow-action-type-change --include-no-target-baseline` 时，可以从全局 candidate slate 导出 action-type-changing replacements。新增测试覆盖 no-target Monitor baseline 切换到 host-level Analyse candidate。对 seed702 true-unseen holdouts1804/1805/1806 各导出 40 个 active action-switch replacements 并做 single-intervention replay：合计 120/120 applied+clean、helpful 12、harmful 75、neutral 33、mean return delta -3.583；helpful 全部来自 holdout1805。`Restore` 57/57 harmful；`DeployDecoy` 为 12 helpful、18 harmful、24 neutral；`Remove` 9/9 neutral。1805 的唯一 clean-positive transition `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 到 1804 无 target coverage，到 1806 只有 3 个 clean neutral rows。
- 备选方案：把 1805 的 helpful rows 直接作为 active source 接入 runtime selector；把所有 action-switch 候选作为探索 target；只因 1804/1806 无 helpful 就停止 Stage 4；继续只做 same-action target ranker。
- 影响：active action-switch 证明 seed702 policy slate 中存在局部正样本，但不是稳定、干净、跨 holdout 的 source。`Restore` 从 no-target Monitor 切入应进入负样本/风险先验；`DeployDecoy restricted_zone_b_subnet_user_host_0` 是 mixed profile，不能 hard gate；`operational_zone_b_subnet_server_host_3` 是窄 profile，到 1806 只 neutral。Stage 4 当前仍停在 source/label 诊断，不进入 Stage 5 learned replacement-cost gate 或 Stage 6 selective actor integration。下一步若继续，应把 outcome label 条件化到 policy checkpoint、episode phase、agent responsibility/state context，或转向 critic objective / auxiliary target 重设。

## D093：Active action-switch context label 只支持窄 profile，不支持 Stage 5/6 放权

- 日期：2026-05-30
- 状态：已采纳
- 背景：D092 后，active action-switch 已出现 12 个 helpful rows，但全在 holdout1805，且 broader outcome/profile generalization 不稳。继续推进前需要把这些 row 条件化到原始 policy context，判断是否存在比 exact transition 更可解释、更可迁移的 gate label。
- 决策：新增 `scripts/analyze_policy_action_candidate_context.py` 与 `tests/test_policy_action_candidate_context_analysis.py`。脚本把 active action-switch outcome rows 与对应 baseline `action_selection.jsonl` 按 run/episode/step/agent join，并补充 candidate slate rank/score、candidate-to-top score gap、intent margin/prob gap/entropy bucket、intent tiebreak reason、target role/subnet、penalized traffic action count 和 relation-context active flag。Seed702 holdouts1804/1805/1806 合计 120 rows 全部 join 成功，overall 仍为 helpful 12、harmful 75、neutral 33、mean delta -3.583；candidate_in_policy_slate_rate 为 1.0，candidate_top_policy_action_rate 为 0.55，traffic-control candidate rows 为 0，relation_context_active_rows 为 0。唯一 cross-holdout clean-positive slice 是 exact transition `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`：6 rows，helpful 2、harmful 0、neutral 4、mean +1.667，覆盖 1805/1806；但 action type、subnet、agent-action-step、score/rank 和 intent context 分组都仍 mixed 或 harmful。
- 备选方案：直接把 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 接入 runtime selector；把 candidate score/rank bucket 当作 gate；把 relation_context_active=0 的日志误解为 Hetero relation No-Go；继续只看 exact transition，不记录 context。
- 影响：context label audit 把 active action-switch 的正向证据进一步收窄为“可保留的 source-label clue”，而不是可部署机制。`Restore`、broader `DeployDecoy`、rank/score/context family 仍是负向或 mixed evidence。Stage 4 继续处在 source/outcome label 诊断；Stage 5 learned replacement-cost gate、runtime hard selector 和 Stage 6 selective actor/action head 继续禁止。下一步若继续，应采集真正非零 relation/state context 或重设 critic objective / auxiliary target，而不是把当前 policy-candidate context 当成 relation gate。

## D094：非零 Hetero context 仍不能把 active action-switch label 变成可部署 gate

- 日期：2026-05-30
- 状态：已采纳
- 背景：D093 的 active action-switch context audit 使用原 baseline action logs，`relation_context_active_rows=0`。这说明当时的 context label 只能解释 policy slate/intent/score/target metadata，不能判断真正的 Hetero relation-state context 是否能把 helpful 与 harmful action-switch rows 分开。需要在不改变 actor 行为的前提下补一组非零 Hetero context baseline。
- 决策：用 seed702 Stage 4 checkpoint 在 holdouts1804/1805/1806 上重跑 context-only baseline：actor 仍为 `graph_mode=dynamic`，`relation_intent_gate_coef=0.0`，`relation_intent_gate_graph_mode=hetero_entity_v2` 只负责生成 `relation_context_snapshot`。三组 run 的 episode returns 与原 baseline 完全一致，action log 对齐后 selected intent/final action changed rows 均为 0，但每行都有 7-14 个非零 context keys。随后扩展 `scripts/analyze_policy_action_candidate_context.py`，把 `relation_context_snapshot` 展开成 host/subnet/policy/mission/responsibility/traffic buckets，并新增 `relation_state_context`、`candidate_relation_context` 与 `agent_relation_context` summary。120/120 rows join 成功，relation_context_active_rows 为 120，overall 仍为 helpful 12、harmful 75、neutral 33、mean delta -3.583；主要 relation-state/candidate-relation summaries 仍为 mixed 或 harmful。唯一干净正向线索仍是窄 exact transition `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`。
- 备选方案：把 D093 的 `relation_context_active_rows=0` 直接当作关系 No-Go；直接把 `relation_context_snapshot` 接入 runtime selector；只保留 exact transition hard gate；继续调 actor action head。
- 影响：非零 relation context 链路已经可用，且不会在 `coef=0.0` 下改变 actor 行为；但 coarse Hetero relation-state context 没有提供可部署 gate。Stage 4 继续停在 source/outcome label 诊断；Stage 5 learned replacement-cost gate、runtime hard selector 和 Stage 6 selective actor integration 继续禁止。下一步需要更强 state-conditioned labels、新 source collection 或 critic objective/auxiliary target 重设，而不是把当前 relation-state bucket 直接放权。

## D095：State-conditioned profile search 未找到可放权 gate

- 日期：2026-05-30
- 状态：已采纳
- 背景：D094 证明非零 Hetero context 可记录，但 coarse relation-state summary 仍 mixed。需要排除另一个风险：若手工看 summary，部分 relation-context profile 似乎 clean-positive，但它们可能只是 exact transition 的别名，并没有真正覆盖更广泛的状态条件。
- 决策：扩展 `scripts/analyze_policy_action_candidate_context.py`，新增 state-conditioned profile search。脚本自动枚举 policy、temporal、target、intent 与 relation-context 字段组合，并输出 `policy_action_candidate_context_profile_search.csv`。判为 state-conditioned gate candidate 的条件被收紧为：clean、helpful、harmful=0、跨至少 2 个 run label、包含 relation-context 字段、不包含 exact `transition` 字段，并且覆盖至少 2 个 distinct transitions/targets。这样可以把单一 exact transition 的 relation-context alias 排除。对 seed702 holdouts1804/1805/1806 的 120 行 active action-switch outcome 运行后，搜索 46,972 个组合 profile，state-conditioned clean gate candidates 为 0。唯一 clean-positive 仍是 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`，6 rows 中 helpful 2、harmful 0、neutral 4；broader `Monitor->DeployDecoy` profiles 仍含 12 helpful 与 18 harmful。
- 备选方案：把 relation-context alias 直接当作 gate；只看 exact transition 不做 profile search；手工继续挑 profile；在没有跨 transition 支撑时接入 runtime selector。
- 影响：Stage 4 active action-switch 的边界进一步收紧：它只有 exact-transition source-label clue，没有真正 state-conditioned relation gate。当前不进入 learned replacement-cost gate、runtime selector 或 Stage 6 selective actor integration。下一步应转向新 source collection、更细状态/episode phase/责任标签，或重设 critic objective/auxiliary target。

## D096：Active action-switch source positive 必须跨 source holdout，当前未通过

- 日期：2026-05-30
- 状态：已采纳
- 背景：D092-D095 已把 active action-switch 的正向线索收窄到 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`。但非严格两源 profile generalization 仍可能把“一个 source holdout 有 helpful，另一个 source 只是 silent/neutral”误读成跨源支持。需要显式区分 source helpful 是否来自多个 holdout。
- 决策：扩展 `scripts/analyze_policy_candidate_profile_generalization.py`，新增 `--min-helpful-run-labels`，并在 profile/family summary 中记录 `source_helpful_run_label_count`、`source_helpful_run_labels` 与 `source_rejected_insufficient_helpful_run_labels_profiles`。默认值为 1，保持旧审计口径；严格 gate audit 使用 `--min-helpful-run-labels 2`。对 seed702 active action-switch holdouts 做三组 leave-target 审计：`1804+1805 -> 1806`、`1804+1806 -> 1805`、`1805+1806 -> 1804`。非严格口径下，`1804+1805 -> 1806` 只选中 3 个 target rows 且全 neutral；严格口径下，三组全部 `target_selected_rows=0`，所有 families 的 `source_clean_positive_profiles=0`。原正向 profile 的 helpful rows 只来自 holdout1805。
- 备选方案：把 source clean-positive 只要求 helpful rows 数量、不要求 helpful source 覆盖；把 silent source 当作 positive corroboration；继续用 exact transition 做 runtime selector；直接新开 Stage 5 learned gate。
- 影响：active action-switch 现在只能作为单 holdout source-label clue，不能作为跨 source 可学习 gate。Stage 4 继续停在 source/label 验证和新 source 采集方向；Stage 5 learned replacement-cost gate、runtime hard selector 和 Stage 6 selective actor integration 继续禁止。

## D097：Entity-state context 先作为审计标签落盘，不进入策略路径

- 日期：2026-05-30
- 状态：已采纳
- 背景：D096 后，Stage 4 的主要缺口转向更细的 state/episode-phase/responsibility labels。现有 `relation_context_snapshot` 能记录 coarse Hetero relation state，但缺少 agent mission phase、preference phase、responsible subnet、message bits 与 candidate target 是否属于 agent responsibility 等标签，导致 active action-switch helpful/harmful 仍难以解释。
- 决策：在 `scripts/evaluate.py` 中新增 `entity_state_snapshot` action log 字段，只从当前 `EntityObservation` 压缩记录 mission phase、preference/original mission phase、responsible subnets、message summary、zone priority、host alerts 与 responsible traffic counts；在 `scripts/analyze_policy_action_candidate_context.py` 中把这些字段展开为 entity phase/responsibility/message/target-responsible buckets，并允许 profile search 把 entity-derived fields 视为 state context。该链路只用于离线 audit，不参与 actor、mediator 或 rollout credit。
- 备选方案：直接把 responsibility/phase 特征接进 runtime selector；继续只用 coarse relation-context buckets；把旧日志缺失 entity snapshot 时的 target responsibility 误标为 0；立即重跑全量 holdout 实验。
- 影响：Stage 4 获得了更细 label substrate，可支持下一轮小规模 true-unseen holdout 诊断；但本轮只是 logging smoke 与 analyzer compatibility，未产生新的 clean-positive gate。旧 action logs 缺失 `entity_state_snapshot` 时必须标记为 missing，避免污染历史审计。Stage 5 Hold，Stage 6 selective actor integration 继续禁止。

## D098：Entity-state buckets 没有把 active action-switch 扩大成 gate

- 日期：2026-05-30
- 状态：已采纳
- 背景：D097 只证明了 `entity_state_snapshot` 可以落盘。下一步需要用同一 seed702 true-unseen holdout 口径重跑 action logs，验证 mission phase、responsibility、message 与 candidate target responsibility 是否能把 active action-switch 的 helpful/harmful rows 分离。
- 决策：重跑 holdouts1804/1805/1806 的 context-only baseline，actor 仍为 `graph_mode=dynamic`，`relation_intent_gate_coef=0.0`，仅记录 Hetero relation context 与 entity-state context。三组 logs 各 380 行，relation/entity snapshot 覆盖率均为 100%。用 active action-switch 120 行 outcome join 后，overall 仍为 helpful 12、harmful 75、neutral 33、mean delta -3.583。Profile search 共 182,044 profiles，`state_conditioned_gate_candidate=0`；entity-context profiles 135,072，但 `entity_clean_candidates=0`，entity exact-alias profiles 2,050。`entity_phase_context` 与 `entity_responsibility_context` 的主要分组仍 mixed 或 harmful。
- 备选方案：把 `candidate_target_responsible=1` 或 high-priority responsibility 直接当作 DeployDecoy gate；只保留 exact-transition + entity context 的 clean alias；增加更宽松的 profile-search 条件；跳到 Stage 5 learned replacement gate 或 Stage 6 actor action head。
- 影响：entity-state labels 能提升可审计性，但不能作为当前 active action-switch 的放权依据。Stage 4 继续停在 source/label 诊断；Stage 5 learned gate 与 Stage 6 selective actor integration 继续禁止。下一步应主动采集更稳 seed702 positive source、构造 policy/checkpoint-conditioned outcome labels，或重设 critic objective/auxiliary target，而不是继续把更多 alias 接入 selector。

## D099：新 seeds 主动 source collection 发现 positive 但仍是 mixed profile

- 日期：2026-05-30
- 状态：已采纳
- 背景：D098 排除了“只缺 entity-state label”的解释。Stage 4 下一步需要主动采集新的 seed702 positive source，而不是继续围绕 holdouts1804/1805/1806 的 exact clue。为控制成本，本轮只新增 true-unseen seeds1807/1808，每个 holdout 4 episodes x 20 steps，并从 `candidate_top_actions` 中采样每 run 80 条 no-target `Monitor/Stabilize/Sleep` 到 host-level `Analyse/DeployDecoy/Restore/Remove` 的 active action-switch candidates。
- 决策：1807 baseline return -11.25，1808 baseline return -23.75，safety/invalid/mediator 指标均为 0。Single-intervention replay 合计 160 rows、全部 clean/applied、fallback 0；1807 为 0 helpful / 50 harmful / 30 neutral，1808 为 8 helpful / 45 harmful / 27 neutral。合并后唯一 helpful transition 是 `Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0`，但该 transition 本身为 60 rows、8 helpful、21 harmful、31 neutral。Context profile search 159,870 profiles，`state_conditioned_gate_candidate=0`，clean helpful profiles 0。
- 备选方案：因为 1808 出现 8 helpful 就把该 transition 接入 selector；只看 helpful rows 不看 21 harmful rows；继续扩大同一 active source 采样直到找到 clean slice；直接训练 learned gate 或 actor action head。
- 影响：主动采样证明 positive source 不是完全不存在，但当前 positive 仍是 holdout-/state-sensitive mixed evidence，不能作为 Stage 5 learned gate、runtime hard selector 或 Stage 6 actor head 的 Go 条件。Stage 4 继续，但方向应转为更强 policy/checkpoint-conditioned outcome labels、critic objective/auxiliary target reset，或更有针对性的 source acquisition，而不是继续把 action-switch transition 当成规则。

## D100：Context profile gate 必须要求 helpful 跨多个 holdout，合并 1804-1808 仍 No-Go

- 日期：2026-05-30
- 状态：已采纳
- 背景：D099 新采 seeds1807/1808 后，`Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0` 的 helpful rows 开始来自 holdout1805 与 holdout1808 两个 run labels，但同一 transition 仍 mixed。为了避免把“多个 holdout 有 positive 但同时有 harmful”的 broad profile 误判为 gate，需要把 context profile search 的 helpful-run-label 条件显式化。
- 决策：`scripts/analyze_policy_action_candidate_context.py` 新增 `--profile-search-min-helpful-run-labels`，并输出 `helpful_run_label_count` 与 `helpful_run_labels`。合并 holdouts1804-1808 后，outcome 为 280 clean rows：20 helpful、170 harmful、90 neutral，mean delta -3.25。Context analyzer 280/280 rows join，relation_context_active_rows 280，profile search 191,447 rows。虽然 56,549 个 profiles 的 helpful rows 来自至少 2 个 run labels，但这些 profiles 全部混入 harmful；`clean_no_harmful_ge2=0`，`state_conditioned_gate_candidate=0`。原窄 clean transition `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 仍只有 holdout1805 提供 helpful，`restricted_zone_b_subnet_user_host_0` 则为 105 rows、18 helpful、38 harmful、49 neutral。
- 备选方案：把 helpful-run-label 数量作为唯一 Go 标准；继续调宽 state/context fields 直到出现 clean slice；将 mixed broad profile 交给 learned gate；直接把 `DeployDecoy` active action-switch 作为 Stage 5/6 evidence。
- 影响：active action-switch 分支现在有两个负判据：单源 clean clue 不跨 helpful holdout，跨 helpful holdout 的 broad clue 又 mixed/harmful。当前不能启动 learned replacement-cost gate、runtime selector 或 Stage 6 selective actor integration。下一步应转向 policy/checkpoint-conditioned outcome labels、critic objective/auxiliary target reset，或更有针对性的 source acquisition，而不是继续围绕 exact-transition alias 或 mixed active transition 放权。

## D101：Return-risk critic auxiliary target 工具链可用，但 10-update pilot No-Go

- 日期：2026-05-30
- 状态：已采纳
- 背景：D100 后 active source/action-switch 路线继续 No-Go。Stage 4 的另一条可行分支是重设 critic objective / auxiliary target。旧 `critic_aux_head` 只预测 mission risk、traffic risk 与 responsibility metadata，曾出现 aux loss 生效但 return/entropy 不改善。需要验证问题是否来自 auxiliary target 太静态、与 value/return 不对齐。
- 决策：`scripts/train.py` 新增默认关闭的 `--critic-risk-aux-target-mode`，默认 `metadata` 保持旧行为；`return_risk` 模式把三维 target 改为 `[reward-to-go risk, immediate reward risk, metadata traffic risk]`，并通过 `--critic-risk-aux-return-scale` 控制归一化。2-update frozen actor smoke 证明新 target 能训练且 actor_heads/shared_actor_encoder drift 为 0，critic graph/head 有小幅 drift；1-episode eval return 0.0、safety 0。随后按 Stage 4 seed702 10-update pilot 口径运行 `critic_risk_aux_coef=0.1`、`graph_advantage_mode=normalized`、`graph_value_loss_coef=0.1`。结果 default/mission/unseen return 为 -2.5/-2.5/-30.0，safety/invalid/mediator/critical block 全 0，traffic-control rate 0.2，selected intent entropy 约 1.30-1.32，collapse count 4。
- 备选方案：因为 smoke 安全就扩大到 20-update confirm；把 return-risk target 当成 learned replacement-cost gate；继续调 return scale 或 aux coef；直接接入 actor action head。
- 影响：return-risk target reset 是一个可复用诊断开关，但当前 10-update pilot 没有优于 Stage 4 advnorm/vcoef0.1 no-aux，也没有修复 true unseen。它不能作为 Stage 5 learned gate 或 Stage 6 actor evidence。若继续 critic 分支，应转向更结构化的 policy/checkpoint-conditioned outcome target、value calibration 或 auxiliary target decomposition，而不是简单 reward-to-go risk。

## D102：Policy/checkpoint-conditioned labels 仍未给出可放权 gate

- 日期：2026-05-30
- 状态：已采纳
- 背景：D100 排除了 active action-switch 的 helpful-run-label broad gate，D101 排除了简单 return-risk critic aux target。Stage 4 下一步需要把 outcome labels 按 policy/checkpoint/source 条件化，避免把单一 source-local exact clue 误当作跨 checkpoint 可学习证据。
- 决策：新增 `scripts/analyze_policy_checkpoint_outcome_labels.py`，输入多个 `POLICY_OR_CHECKPOINT=CSV`，标准化 outcome/context rows，并按 exact/action/context profile 输出 `policy_checkpoint_gate_candidate`。Gate 要求 profile clean、helpful、harmful=0、跨足够 run labels；多输入时还要求 helpful 跨多个 policy/source labels。Targeted tests 为 6 passed。用 seed702 active source 1804-1808 单独审计时，280 rows、34 profiles、gate candidates 0。把 active source 与 top10 outcome source 合并为两个 source labels 后，2332 rows、126 profiles、gate candidates 0；active source 为 20 helpful / 170 harmful / 90 neutral，top10 source 为 2 helpful / 152 harmful / 1898 neutral。
- 备选方案：把 top10 exact `DeployDecoy office_network_subnet_server_host_1 -> office_network_subnet_user_host_4` 或 active exact `Monitor -> DeployDecoy operational_zone_b_subnet_server_host_3` 当作 source-local positive 直接训练 gate；降低 cross-policy/source label 要求；只看 no-harm exact profile，不看 policy/checkpoint coverage；进入 Stage 6 actor head。
- 影响：现有 positive clue 仍是 source-local / exact-profile 证据，不是 policy/checkpoint-conditioned gate。Stage 5 learned gate 与 Stage 6 selective actor integration 继续禁止。若继续 source-label 分支，必须获得真实跨 checkpoint/checkpoint-family positive source；否则应转向更结构化的 critic value calibration 或 auxiliary decomposition。

## D103：Value calibration slice audit 未找到 nonzero-return 可用切片

- 日期：2026-05-30
- 状态：已采纳
- 背景：D102 后 source-label 分支仍没有跨 checkpoint positive。Stage 4 的另一条路线是更结构化的 critic/value calibration，但旧 off-policy value diagnostic 只给 overall/scenario MAE/RMSE，无法判断 Hetero critic 是否只在 zero-return default 状态更接近 0，还是在非零风险状态也有可用优势。
- 决策：新增 `scripts/analyze_critic_value_calibration.py`，读取 `value_predictions.jsonl`，将 candidate prediction error 按 behavior、scenario、agent、step bucket、return-target bucket 等 profile 与 reference candidate 对比，并输出 `calibration_slice_candidate`。Strict gate 要求 rows>=20、RMSE improvement>=0.05、MAE improvement>=0、candidate better abs-error rate>=0.55，并设置 `--require-nonzero-target`。Targeted tests 为 4 passed。旧 no-aux/aux value logs 展开 4560 rows、255 summary rows、calibration candidates 0；advnorm value logs 展开 2280 rows、78 summary rows、calibration candidates 0。Top improvements 主要来自 zero-return slices，例如 advnorm 中 agent4 zero-target slice 的 RMSE/MAE 改善约 0.47；在 nonzero-return target slices 中没有候选通过 gate。
- 备选方案：允许 zero-return slices 作为 calibration Go；只看 overall MAE improvement；降低 nonzero target 要求；把 Hetero critic 的 default calibration 改善写成 Stage 5/6 放权证据；直接把 return-risk aux target 扩大实验。
- 影响：当前 value calibration 证据仍是诊断工具，不是 critic objective Go。不能把 zero-return calibration 当成 mission/unseen 风险建模能力。若继续 critic 分支，应设计 nonzero-risk/temporal-return decomposition 或更结构化 auxiliary target；Stage 5 learned gate 与 Stage 6 selective actor integration 继续禁止。

## D104：Temporal-return critic aux decomposition 跑通但 performance No-Go

- 日期：2026-05-30
- 状态：已采纳
- 背景：D103 证明现有 value calibration 改善主要来自 zero-return slices，strict nonzero-target gate 为 0。为避免继续用单一 reward-to-go risk 目标，把 critic auxiliary target 拆成 temporal/nonzero 风险分量，先低成本验证其是否能稳定提供 critic-side signal。
- 决策：`scripts/train.py` 新增默认关闭的 `--critic-risk-aux-target-mode=temporal_return_risk`。该模式输出 `[future_return_risk, immediate_reward_risk, nonzero_negative_return_flag]`，其中 future risk 来自 `reward_to_go - reward`，immediate risk 来自当前 reward，nonzero flag 只标记负 reward-to-go。Targeted tests 仍为 `tests/test_models.py` 32 passed。2-update frozen smoke 证明 actor_heads/shared_actor_encoder drift 为 0，eval return 0.0 且 safety 0；10-update seed702 pilot 的 default/mission/unseen return 为 -55.0/-55.0/-45.0，safety 仍为 0，但明显弱于 return-risk pilot 与 Stage 4 no-aux/advnorm 口径。
- 备选方案：因为 smoke clean 而扩大到 20-update confirm；继续扫 return scale 或 aux coefficient；把 nonzero flag 直接接入 learned replacement gate；把该 target 作为 Stage 5/6 actor evidence。
- 影响：temporal/nonzero decomposition 是可复用的诊断 target，但当前 performance No-Go。它不能替代跨 checkpoint positive source、policy-conditioned outcome labels 或更强 critic objective。Stage 4 继续 validation，Stage 5 Hold，Stage 6 selective actor integration 继续禁止。

## D140：M16 Stage 20 family-transfer 审计未发现跨 option family 的共享 auxiliary 机制

- 日期：2026-06-01
- 状态：已采纳
- 背景：D139 已证明 Stage 18 的满分主要来自 `evidence_reason` 规则可分性。为了进一步判断 auxiliary head 是否至少能在更抽象层面跨 label family 泛化，需要做 train-on-one-family / test-on-other-family 的离线 transfer，而不是接入 runtime。
- 决策：新增 `scripts/analyze_m16_delta_family_transfer.py` 与 `tests/test_analyze_m16_delta_family_transfer.py`。使用 Stage 18 dataset，将 promoted labels 拆成 `host_remediation_probe` 与 `traffic_block` 两个 family。结果 family rows `1463`、unknown rows `0`；所有 transfer 的 unseen option+reason rate 为 `1.0`。logistic head 的 best F1+ 仅 `0.4286`，best balanced accuracy `0.5`，mean F1+ `0.2040`，mean balanced accuracy `0.4059`；`full` 与 `no_evidence` feature sets 的 mean balanced accuracy 只有 `0.3118`，`reason_only` 与 `option_only` 也只有 `0.5`。Targeted regression 为 `35 passed, 1 warning`。
- 备选方案：因为 Stage 18/19 在同分布下可学习而忽略 cross-family transfer；把 traffic 与 host 分别训练两个 runtime head；直接进入 `2 x 500` 或 PPO/MAPPO 检查闭环；继续在同一 label set 上调 feature/regularization。上述方案均不采纳：cross-family audit 已显示当前 head 没有共享控制抽象，只是局部规则族内可分。
- 影响：M16 auxiliary-head 分支维持 Hold/No-Go，不得进入 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 或 official-style evaluation。若继续 M16，必须改变 objective/label construction，例如构造不由 option+reason 直接决定的 state-derived outcome labels，或把当前 auxiliary 分支整理为负结果/边界诊断，服务论文中的方法边界分析。

## D139：M16 Stage 19 表明 auxiliary-head 满分主要来自 evidence_reason 规则可分性

- 日期：2026-06-01
- 状态：已采纳
- 背景：D138 已经证明 Stage 18 auxiliary head 与 `option+reason` rule baseline 打平。为了判断这是否仍有隐藏的可学习价值，需要进一步做 feature ablation，而不是把满分当成 runtime integration 的理由。
- 决策：复用 `scripts/analyze_m16_delta_auxiliary_head.py`，在同一 Stage15/17 delta dataset 上运行三组离线消融。`reason_only` 只用 `evidence_reason`，accuracy/F1+/balanced accuracy/AUROC 均为 `1.0`；`no_evidence` 去掉 `evidence_reason` 后为 `0.9938/0.9807/0.9811/0.9977`，低于 rule baseline；`option_only` 只用 `selected_option` 时 accuracy `0.8743`、F1+ `0.7216`、balanced accuracy `0.9247`，offline gate 为 hold。测试为 `3 passed`。
- 备选方案：因为 no-evidence 仍接近满分而继续接入 runtime；把 reason-only 满分解释为 evidence abstraction 成功；把 option-only 的高 recall 当成可训练 trigger 依据；直接进入 PPO/MAPPO 或 `2/5/100 x 500`。上述方案均不采纳：当前 promoted labels 与 rule-generated evidence field 之间存在强耦合，不能证明 auxiliary head 学到了独立于规则的闭环控制机制。
- 影响：Stage 19 强化 runtime Hold。M16 auxiliary-head 分支只能作为 offline diagnostic / label-construction asset，不能作为主算法贡献或性能证据。后续若继续 M16，应先设计更难的离线泛化验证：held-out reason/group split、去掉 rule fields 后仍可预测的 state-derived outcome labels、或重新定义不由 option+reason 直接决定的 outcome objective。在这些 gate 通过前，继续禁止 runtime auxiliary head、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 和 official-style evaluation。

## D138：M16 Stage 18 auxiliary head 离线通过，但没有超越 option+reason 规则基线

- 日期：2026-06-01
- 状态：已采纳
- 背景：D137 允许进入 tiny auxiliary-head preflight，但只允许离线诊断，不能直接接入 runtime 或训练 PPO/MAPPO。关键问题是：promoted observation-delta labels 是否跨 seed 可学习，以及可训练 head 是否提供超越显式规则的价值。
- 决策：新增 `scripts/analyze_m16_delta_auxiliary_head.py` 与 `tests/test_analyze_m16_delta_auxiliary_head.py`。脚本只使用 pre-action categorical features：`selected_option`、`selected_action_type`、`evidence_reason`、`target_kind`、`agent`，明确禁止把 `desired_delta`、`neutral_delta`、transition flags、future rewards、run/episode split ids 等作为模型输入。使用 Stage15 seed1665 + Stage17 seed1666/1667 的 delta rows，得到 raw rows `1485`、dataset rows `1463`、positive rows `243`、negative rows `1220`。leave-one-run-out 结果中 logistic auxiliary head accuracy/F1+/balanced accuracy/AUROC 均为 `1.0`；但 `option_reason_rule_baseline` 同样全为 `1.0`，majority baseline F1+ 为 `0.0`。Targeted regression 为 `33 passed, 1 warning`。
- 备选方案：因为 auxiliary head 满分而直接接入 runtime trigger head；启动 PPO/MAPPO 或 `2/5/100 x 500`；把 Stage 18 作为 learned trigger policy 的性能证据；忽略 rule baseline。上述方案均不采纳：当前标签几乎完全由 option + evidence reason 分离，head 只是复现 promoted rule，不证明可学习机制具备额外策略价值。
- 影响：Stage 18 判定为 `offline_auxiliary_head_gate=pass`，但 `runtime_integration_gate=hold`，且 `value_added_vs_rule_baseline=matches_rule_baseline_no_added_value`。M16 仍不得进入 runtime auxiliary head、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。若继续 M16，下一步只能做更严格的离线价值检查，例如去掉 `evidence_reason` 的 ablation、held-out group/reason split、跨 label-family 泛化，或重新构造不由 option+reason 直接决定的 outcome labels。

## D105：Critic aux target 必须记录分布，不能只看 aux loss

- 日期：2026-05-30
- 状态：已采纳
- 背景：D101-D104 显示多种 critic auxiliary target 都能产生非零 aux loss，但 performance 不过 gate。只记录 `critic_risk_aux_loss` 无法判断 target 是有信息量，还是只是稀疏/全正/单维支配的标签。
- 决策：在 `scripts/train.py` 的 Graph-HMARL update 中新增 critic aux target distribution logging：`critic_risk_aux_target_count`，以及每个 target 维度的 mean、std、active rate。维度名由 `critic_risk_aux_target_mode` 映射，例如 `temporal_return_risk` 写出 `future_return_risk`、`immediate_risk`、`nonzero_return_flag`。该日志只进入 metrics/summary，不改变 loss 或训练行为。Targeted tests 更新为 34 passed；1-update seed702 temporal smoke 写出 20 个 target，`future_return_risk_active_rate=0.95`、`immediate_risk_active_rate=0.75`、`nonzero_return_flag_active_rate=1.0`。
- 备选方案：继续只看 aux loss；每个 target mode 单独写 ad hoc debug print；另建离线 parser 重新推 target 分布；直接继续扫 aux coef/scale。
- 影响：后续 Stage 4 critic aux 实验必须先检查 target distribution，避免把全正类或低信息量标签误判为有效 nonzero-risk signal。本次 smoke 也解释了 `temporal_return_risk` 的一个边界：短 rollout 中 nonzero flag 完全为正类，不能单独形成精细 gate。Stage 5/6 判定不变，仍禁止 actor action head 放权。

## D106：Simple critic aux targets 的分布不支持继续扩大

- 日期：2026-05-30
- 状态：已采纳
- 背景：D105 只检查了 `temporal_return_risk` 的 target distribution。为了判断是否还有必要继续扫 simple auxiliary target variants，需要在同一 frozen actor / 同一 seed / 同一 rollout 口径下横向比较 `metadata`、`return_risk`、`metadata_return_risk` 和 `temporal_return_risk`。
- 决策：运行四个 1-update frozen actor target-distribution smokes。每组均有 20 个 aux target rows。`metadata` 的 mission/traffic/responsibility active rate 全为 1.0；`return_risk` 的 return risk 与 traffic metadata active rate 为 1.0，immediate risk 为 0.75；`metadata_return_risk` 三维 active rate 全为 1.0；`temporal_return_risk` 的 future/immediate/nonzero active rate 为 0.95/0.75/1.0，且 nonzero flag std 为 0。Aux loss 大小与 label 有效性不一致，例如 `metadata_return_risk` loss 最低但三维全 active。
- 备选方案：用 aux loss 低的 target 继续做 10/20-update confirm；扫 return scale、aux coef 或 target mode 组合；把全 active metadata 当作 dense supervision；把 nonzero flag 直接作为风险 gate。
- 影响：simple aux target family 当前不支持继续扩大实验。Stage 4 若继续 critic objective 分支，应先设计更有区分度的 event-conditioned / balanced target，或转向跨 checkpoint positive source、policy-conditioned outcome label、off-policy value objective 诊断。Stage 5 Hold，Stage 6 selective actor integration 继续禁止。

## D107：Event-conditioned critic aux target 有区分度，但只通过 target-distribution 小门

- 日期：2026-05-30
- 状态：已采纳
- 背景：D106 显示 simple aux target family 多为全正或近全正标签，不能继续靠 aux loss 或简单 target variants 扩大。下一步需要把 critic aux target 从静态 metadata / return scalar 改成与真实事件相关的、更稀疏的目标，同时保持 actor path 默认冻结。
- 决策：在 rollout `Transition` 中新增 `action_metadata`，由训练循环根据 selected action type、target kind 和 action penalty 记录 selected traffic / block / allow / penalized action 信息。`scripts/train.py` 新增默认关闭的 `--critic-risk-aux-target-mode=event_risk`，target 为 `[negative_reward_event, selected_penalty_event, traffic_action_event]`。1-update seed702 frozen actor smoke 中，20 个 target rows 的 active rate 分别为 0.75 / 0.15 / 0.35，明显比 simple aux target family 更有区分度；`tests/test_models.py` 为 34 passed。
- 备选方案：继续扩大 `metadata_return_risk` 或 `temporal_return_risk`；继续扫 aux coef/scale；把 event target 直接接入 Stage 5 learned gate；立即启动 Stage 6 actor action head。
- 影响：`event_risk` 是下一轮 Stage 4 critic objective 候选，当前只通过 target-distribution smoke。下一步只能先做 frozen eval/drift，再做 10-update seed702 pilot；在 performance、安全和 actor-drift 证据出现前，Stage 5 仍 Hold，Stage 6 selective actor integration 继续禁止。

## D108：Event-risk critic aux target 分布更健康但 10-update performance No-Go

- 日期：2026-05-30
- 状态：已采纳
- 背景：D107 只证明 `event_risk` target distribution 有区分度。按 staged gate，需要先检查 frozen eval/drift 是否干净，再用小预算 pilot 判断它是否真的改善 Stage 4 critic/value 训练，而不是只产生更好看的标签统计。
- 决策：1-update frozen checkpoint 的 unseen eval return 为 0.0，safety 0；actor_heads/shared_actor_encoder drift 均为 0，只有 critic graph/head 小幅更新，因此 frozen 小门通过。随后运行 seed702 10-update pilot，并评估 default/mission/unseen。结果为 -55.0/-55.0/-45.0，safety/invalid/mediator/critical block 全为 0，traffic-control rate 0.2，selected intent entropy 约 1.30-1.32，collapse count 4。Pilot actor drift 为 actor_heads 0.012、shared_actor_encoder 0.010，属于正常训练小幅漂移，但 return 明显弱于 no-aux Stage 4 confirm，也没有优于 return-risk/temporal 分支。
- 备选方案：因为 target distribution 健康而继续扩大到 20-update confirm；继续扫 event target coef/scale；把 event target 当成 learned risk gate；直接进入 Stage 5/6。
- 影响：`event_risk` 只能作为“标签分布健康但 performance No-Go”的边界消融保留。Stage 4 critic aux 分支暂时不应继续扩大 simple/event target variants；后续若继续 critic objective，应转向 balanced/off-policy event target、直接 value objective 诊断，或跨 checkpoint outcome/source evidence。Stage 5 Hold，Stage 6 selective actor integration 继续禁止。

## D109：Critic aux 退化主要表现为 actor role surface rotation，frozen-policy 只能作 provenance 诊断

- 日期：2026-05-30
- 状态：已采纳
- 背景：D101、D104 和 D108 中 return-risk、temporal-return 与 event-risk critic aux target 都没有通过 10-update pilot，且 event/temporal 退化到 default/mission/unseen -55/-55/-45。需要判断是否继续换 aux target，还是先解释这些 No-Go 的共同失败机制。
- 决策：运行 `scripts/analyze_policy_gap.py` 对齐 no-aux、return-risk、temporal-return 与 event-risk 的 action logs。三场景中 aux variants 相比 no-aux 的 `intent_changed_rate=1.0`，action-type changed rate 约 0.84-0.89，target changed rate 约 0.64-0.69；主要坏替换包括 `Monitor->Sleep`、`AllowTrafficZone->Remove`、`Monitor->AllowTrafficZone` 和 `DeployDecoy->Sleep`。这说明退化是 broad actor role/intent rotation，不是某个 aux target 独有。随后运行 `event_risk + graph_policy_loss_coef=0.0` 10-update 隔离实验，drift audit 显示 initial vs frozen-policy actor_heads/shared_actor_encoder relative delta 均为 0，而 critic graph/head 正常更新；但该 run 冻结的是初始化 actor，default/mission/unseen return 为 -30.0/-2.5/-42.5，不能作为性能候选。
- 备选方案：继续扩大 event/temporal target variants；把 frozen-policy return 当成 no-aux 的可比候选；只看 aux loss 或 target active rate；直接调低 aux coef/scale。
- 影响：后续不再把“换一个 simple/event aux target”作为主要推进方向。`graph_policy_loss_coef=0.0` 保留为 provenance 和 actor-surface isolation 工具，但若要做真正隔离，应设计“固定已训练 actor + critic-only/value objective”口径。当前 Stage 4 继续 validation，Stage 5 继续 Hold，Stage 6 selective actor/action head 继续禁止。

## D110：固定已训练 actor 后 event-risk aux 不再破坏策略，但没有新增 value/return 证据

- 日期：2026-05-30
- 状态：已采纳
- 背景：D109 的 frozen-policy 隔离冻结的是初始化 actor，只能证明 `graph_policy_loss_coef=0.0` 能把 actor drift 归零，不能区分 event-risk aux 是否会破坏一个已经训练好的 no-aux actor。需要补一个真正的 fixed-trained-actor isolation：从 no-aux Stage 4 confirm checkpoint 加载 actor surface，然后只允许 critic/value/aux 更新。
- 决策：`scripts/train.py` 新增默认关闭的 `--init-checkpoint`，通过 `_load_initial_checkpoint()` 只加载 shape-compatible policy tensors，并把 loaded/total/skipped 写入 run config 与 checkpoint metadata。用 `runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt` warm-start 后运行 `event_risk + graph_policy_loss_coef=0.0` 10 updates。该 run 加载 policy tensors 51/51、skipped 0；default/mission/unseen eval 为 0.0/0.0/-2.5，与 no-aux confirm 一致；safety/invalid/mediator/critical block 全 0。Drift audit 显示 noaux vs fixed_event 的 actor_heads/shared_actor_encoder relative delta 为 0.0/0.0，critic_graph_encoder/critic_head relative delta 为 0.0122/0.0393。Policy-gap 中 fixed_event vs noaux 的 intent/action-type changed rate 为 default 0.026、mission 0.026、unseen 0.0，远低于原 event pilot 的 intent_changed_rate 1.0。
- 备选方案：只用 D109 的初始化 frozen-policy 结果下结论；把 event-risk aux 直接删掉；继续调 aux coef/scale；把 fixed actor 复现 no-aux return 当成 critic performance Go；进入 Stage 5/6。
- 影响：event-risk aux 在固定已训练 actor 时不破坏部署策略，D108 的 -55/-55/-45 主要来自 actor policy update 导致的 role/intent surface rotation。但 fixed-trained-actor 只复现 no-aux 行为，没有证明 Hetero critic/value/objective 提供新增收益。`--init-checkpoint` 保留为 provenance / fixed-policy isolation 工具；下一步若继续 critic 分支，应转向直接 value objective、balanced/off-policy event target 或跨 checkpoint positive source。Stage 5 继续 Hold，Stage 6 selective actor/action head 继续禁止。

## D111：fixed-event 只有窄 nonzero value slice 信号，不能解锁 Stage 4

- 日期：2026-05-30
- 状态：已采纳
- 背景：D110 证明 fixed-trained-actor event-risk aux 不会移动部署 actor，但它没有说明 critic/value 是否真的学到了更好的风险估值。需要在同一 frozen behavior policy 下比较 noaux、event 与 fixed_event 的 value prediction，并把 zero-return calibration 与 nonzero-risk calibration 分开。
- 决策：用 no-aux Stage 4 confirm checkpoint 作为 behavior policy，运行 `scripts/diagnose_critic_value_offpolicy.py`，候选为 noaux confirm、原 event-risk pilot 和 fixed-trained-actor event-risk checkpoint。Overall MAE/RMSE 为 noaux 0.603/0.626、event 0.396/0.403、fixed_event 0.806/0.874；fixed_event 在 default/mission 的 MAE 接近 0.956，整体更差。随后运行 strict nonzero calibration slice gate，只有 fixed_event 在 unseen `return_target_bucket=target_neg_lt_1` 上通过：90 rows，target mean -0.910，MAE 0.0557 vs noaux 0.2353，RMSE 0.0637 vs noaux 0.2393，better rate 1.0。All-target gate 的 36 个候选主要来自 event checkpoint 的 zero-return slices，不能作为 nonzero-risk 证据。
- 备选方案：把 fixed_event 在 unseen 负 target slice 的改善视为 Stage 4 Go；只看 event checkpoint overall MAE 更低而忽略其 actor 已退化；继续扩大 event-risk aux 训练；直接进入 relation-gated intent 或 actor action head。
- 影响：fixed_event 的 value signal 是真实但窄的 diagnostics clue，只能说明 event-risk critic 可能在 unseen 负 target bucket 上有 calibration 价值。由于 fixed_event 整体/default/mission value 误差更差，且固定 actor return 没有改善，当前不能放行 Stage 4，也不能启动 Stage 5/6。下一步若继续 critic objective，应做 balanced/off-policy event target、slice-aware value objective 或 direct value loss 诊断，并要求整体 value 不退化、return/safety 不退化。

## D112：Nonzero-weight value objective 保留窄 slice 但整体更差，Stage 4 仍 No-Go

- 日期：2026-05-30
- 状态：已采纳
- 背景：D111 留下一个窄线索：fixed_event 在 unseen 负 target bucket 上确实更会校准，但 overall/default/mission 更差。需要验证更直接的 slice-aware value objective 是否能把该窄信号扩大：在固定已训练 actor 的口径下，只给非零 return target 的 graph value loss 上调权重。
- 决策：`scripts/train.py` 新增默认关闭的 `--graph-value-nonzero-target-weight`，默认 1.0 保持旧行为；同时记录 `value_loss_unweighted`、`graph_value_nonzero_target_weight`、`graph_value_target_nonzero_rate` 和 `graph_value_loss_weight_mean`。运行 `m13_stage4_value_nonzero_weight_fixed_actor_seed702`，从 no-aux confirm checkpoint warm-start actor，`graph_policy_loss_coef=0.0`，`graph_value_nonzero_target_weight=3.0`。训练日志显示非零 target rate 0.875、loss weight mean 2.75；default/mission/unseen eval 为 0.0/0.0/-2.5，safety 全 0。Drift audit 显示 actor_heads/shared_actor_encoder drift 为 0.0/0.0，critic graph/head 正常更新。Off-policy value diagnostic 中 valuew3 overall MAE/RMSE 为 0.855/0.921，差于 noaux 0.603/0.626，也差于 fixed_event 0.806/0.874；default/mission/unseen 均更差。Strict nonzero calibration 中 valuew3 仍在 unseen `target_neg_lt_1` 90-row slice 上优于 noaux（MAE/RMSE 0.0952/0.1059 vs 0.2353/0.2393，better rate 0.9889），但弱于 fixed_event 的 0.0557/0.0637。
- 备选方案：继续扫 `graph_value_nonzero_target_weight=2/5/10`；只看 unseen 负 target slice 改善而忽略 overall value 退化；把 fixed actor no-op return 当成 value objective 成功；把 scalar value weight 接入 Stage 5 learned gate 或 Stage 6 actor action head。
- 影响：简单 scalar nonzero-target weighting 不是 Stage 4 修复方向。它没有把 D111 的窄 calibration clue 扩大成整体 value/return 收益，反而恶化 overall/default/mission/unseen value error。该开关只保留为默认关闭的诊断/消融字段；后续若继续 critic objective，应设计 balanced/off-policy event target、带 overall-error constraint 的 slice-aware objective，或更直接的 critic/value objective 诊断。Stage 5 继续 Hold，Stage 6 selective actor integration 继续禁止。

## D113：M14 positive gate profile audit 未发现 A/B 级可放权证据

- 日期：2026-05-31
- 状态：已采纳
- 背景：M14 旨在把 Hetero/entity/context evidence 做成 M8 之后的 conservative overlay，而不是直接替换 actor/action head。M14-0 与 M14-1 已证明 expanded evidence 中只有 C 级 source-local clue；M14-2 的 harmful suppressor 也显示 `Monitor->Restore` 是 candidate-construction hazard，不是 runtime suppressor。
- 决策：新增 `scripts/analyze_m14_positive_gate_profiles.py`，在 `runs/m14_evidence_dataset_seed702_expanded_m14_1/m14_evidence_rows.csv` 上做 M14-3 offline positive-gate profile audit。31 个 helpful-bearing profiles 中，rating counts 为 C=12、D=19，A/B promotable profiles=0，A/B target-only selector profiles=0。target-only exact clue `DeployDecoy office_network_subnet_server_host_1->DeployDecoy office_network_subnet_user_host_4` 仍因单 source family、单 transition、单 target 只能保留为 C 级；`Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0` 等 wider profile 同时含 18 helpful 与 38 harmful，判为 D 级 mixed harmful。
- 备选方案：把 C 级 exact target-only clue 直接接入 runtime selector；降低 A/B 的 state/target coverage 要求；忽略 harmful contamination 继续做 single-intervention 或 tiny closed-loop；把 M14 直接改成 actor/action-head 集成。
- 影响：M14 positive branch 继续 Hold。没有新的 A/B evidence source 前，不得启动 single-intervention follow-up、closed-loop smoke、新训练、Stage 6 actor/action-head integration 或 `100 episodes x 500 steps` leaderboard evaluation。M14 当前保留为 offline diagnostic / safety audit 支线，可服务论文中的失败机制与边界分析。

## D114：M14 evidence source inventory 未发现可解锁 A/B gate 的未用证据源

- 日期：2026-05-31
- 状态：已采纳
- 背景：M14-3 已证明 expanded evidence 中 A/B promotable profiles=0、A/B target-only selector profiles=0。为了判断是否还能低成本继续扩展 evidence，需要清点 `runs/` 下所有现成 M13/M14 候选 CSV，避免重复纳入 raw/subset 文件或把 mixed harmful source 当成新证据。
- 决策：新增 `scripts/inventory_m14_evidence_sources.py`，扫描 43 个支持的 CSV 文件。结果为 clean helpful candidate files=0；source classes 为 current_m14_core_source=4、mixed_helpful_harmful_source=22、harmful_or_neutral_only_source=13、neutral_only_source=4。23 个 helpful-bearing source 中，除已纳入 M14 core 的 source 外，其余均为 likely raw/subset component、cross-train-seed/oracle diagnostic 或 mixed helpful/harmful source。
- 备选方案：把所有现成 CSV 都合并进 M14 evidence dataset；把 seed703 oracle/ranker source 当成 seed702 deployable evidence；把 mixed helpful/harmful source 通过重复计数扩大成表面支持；继续启动 single-intervention 或 closed-loop 查找收益。
- 影响：当前项目内没有可安全扩展的未用 clean-helpful evidence source。M14 进入 offline diagnostic/safety audit 收敛 Hold；没有新的外部证据源或用户明确批准的新实验前，不启动 single-intervention、closed-loop、训练、Stage 6 actor/action-head integration 或 leaderboard evaluation。
