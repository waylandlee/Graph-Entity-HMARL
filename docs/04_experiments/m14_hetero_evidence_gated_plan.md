# M14 Hetero Evidence-Gated Graph-HMARL Plan

## Material Passport

- 阶段：M14 Hetero Evidence-Gated Graph-HMARL
- 主线锚点：M8 `Graph-HMARL dynamic personalized + history_soft + responsibility tie-break + rule mediator`
- 执行原则：先离线证据，再单步反事实，再极小闭环；不直接训练 actor，不直接进入 leaderboard `100 episodes x 500 steps` 协议。
- 当前状态：M14-4 evidence source inventory 已完成；未发现未用 clean-helpful source，A/B promotable profiles=0，M14 进入 offline diagnostic/safety audit 收敛 Hold。

## 设计边界

M14 仍然基于实体建模，但 Hetero graph/context 不直接替换 M8 actor 的决策头。M8 actor 先给出 baseline action，M14 只在已有 outcome/context evidence 同时满足 clean、no-harmful、跨 source 支持和状态覆盖条件时，作为 conservative overlay 修改 intent 或 target。

```text
M8 actor baseline action
  -> Hetero/entity/context evidence audit
  -> Conservative evidence gate
  -> keep baseline, or narrow target-only replacement
```

这个设计吸收 M12/M13 的失败经验：复杂 relation signal 不是没有影响，而是容易导致 role/intent/action surface rotation、tiebreak overuse 或 mixed harmful profiles。因此 M14 优先做证据裁判，不把 Hetero representation 直接放权给 actor/action head。

## 分阶段计划

| 阶段 | 目标 | 允许操作 | Go 条件 | No-Go / Stop 条件 |
| --- | --- | --- | --- | --- |
| M14-0 | 统一已有 M13 outcome/context evidence | 只读 CSV，构建 evidence rows、summary、gate candidates | 能复现已有 helpful/harmful/neutral 统计，并区分 C/B/A 证据 | A/B gate 为 0 时，不进入闭环 |
| M14-1 | 证据评级与 profile audit | 离线 profile grouping、跨 run/source 检查 | clean、harmful=0、helpful>=1，且至少跨 2 个 helpful run labels 或覆盖多 transition/target | 只剩 exact transition alias，则只能作为 source-local clue |
| M14-2 | harmful-risk suppressor | 离线学习高精度 suppress signatures | harmful 捕获高，safe/helpful 误杀低 | ambiguous signature 多或 safe 被大量误抑制 |
| M14-3 | target-only conservative selector | 只做 single-intervention replay，不训练 | same intent/action-type 下 target 替换正收益，invalid/fallback/safety 为 0 | mixed/harmful 或只覆盖单 host exact clue |
| M14-4 | state-conditioned gate | 检验 relation/entity/context 是否提供真正状态条件 | profile 覆盖至少 2 个 transition 或 target，helpful 跨 source，harmful=0 | state-conditioned candidates 为 0 |
| M14-5 | tiny closed-loop smoke | 冻结 M8 checkpoint，1-2 holdout seed，小 episode 数 | safety 为 0，return 不低于 M8，replacement 可解释 | 任一 safety 指标非零或 return 明显退化 |
| M14-6 | compact confirm | 仅在 smoke 过关后做小矩阵复核 | 跨 checkpoint/source 仍稳定，A/B 证据保留 | 不启动大规模矩阵 |
| M14-7 | 训练期集成 | 暂缓，仅在 overlay 确认后考虑 | actor drift、intent changed、tiebreak 受控 | 当前禁止 |

## Evidence Rating

| 评级 | 含义 | 可执行后续 |
| --- | --- | --- |
| A | 跨 source family、跨 helpful run label，且覆盖多个 transition 或 target | 人工复核后可做 tiny closed-loop smoke |
| B | 跨 helpful run label，且具备非 exact 的状态/目标覆盖 | 只能 single-intervention 或 replay 级验证 |
| C | clean/no-harmful 但只是一条 source-local exact clue | 只记录诊断，不放权 |
| D | mixed、harmful、dirty、invalid、fallback 或 unknown | No-Go |

硬门槛：

- `harmful_rows == 0`
- `dirty_rows == 0`
- `gate_unclean_rows == 0`
- `helpful_rows >= 1`
- B 级及以上必须满足 `helpful_run_labels >= 2`
- B 级及以上还必须满足 `distinct_transitions >= 2` 或 `distinct_candidate_targets >= 2`
- traffic-control candidate 不得直接进入 closed-loop smoke

## M14-0 Initial Smoke

运行类型：offline evidence aggregation，不训练、不评估 CAGE4。

输入：

- `runs/m13_stage4_policy_candidate_top10_all_outcome_profile_seed702/policy_candidate_outcome_rows.csv`
- `runs/m13_stage4_policy_action_candidate_active_source_context_min2helpfulruns_seed702_1804_1808/policy_action_candidate_context_rows.csv`

命令：

```text
python scripts/build_m14_evidence_dataset.py \
  --input target_top10=runs/m13_stage4_policy_candidate_top10_all_outcome_profile_seed702 \
  --input active_action_switch=runs/m13_stage4_policy_action_candidate_active_source_context_min2helpfulruns_seed702_1804_1808 \
  --out-dir runs/m14_evidence_dataset_seed702_initial \
  --overwrite
```

产物：

- `runs/m14_evidence_dataset_seed702_initial/m14_evidence_rows.csv`
- `runs/m14_evidence_dataset_seed702_initial/m14_evidence_summary.csv`
- `runs/m14_evidence_dataset_seed702_initial/m14_evidence_gate_candidates.csv`
- `runs/m14_evidence_dataset_seed702_initial/m14_evidence_audit.md`
- `runs/m14_evidence_dataset_seed702_initial/config.json`

结果：

| Source | Rows | Helpful | Harmful | Neutral | 备注 |
| --- | ---: | ---: | ---: | ---: | --- |
| target_top10 | 2052 | 2 | 152 | 1898 | source-local exact clue |
| active_action_switch | 280 | 20 | 170 | 90 | harmful-dominated |
| overall | 2332 | 22 | 322 | 1988 | mean return delta -1.790309 |

Gate candidates:

- A：0
- B：0
- C：10

主要 C 级 clue：

- `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`
- `DeployDecoy office_network_subnet_server_host_1->DeployDecoy office_network_subnet_user_host_4`

判定：

M14-0 没有发现可进入 closed-loop、actor integration 或大规模评估的证据。当前 positive evidence 仍是 exact/source-local clue，不是 state-conditioned gate。下一步只能做 M14-2 harmful-risk suppressor 的离线分析，或继续扩展 evidence dataset 覆盖更多已有 rows；不得启动训练或 leaderboard 协议。

## M14-1 Expanded Evidence Audit

运行类型：offline evidence aggregation，不训练、不评估 CAGE4。

输入：

- `runs/m13_stage4_policy_checkpoint_outcome_labels_seed702_active_top10/policy_checkpoint_outcome_rows.csv`
- `runs/m13_stage5_single_intervention_default_seed702/single_intervention_rows.csv`
- `runs/m13_stage5_single_intervention_mission_seed702/single_intervention_rows.csv`
- `runs/m13_stage5_single_intervention_unseen_seed702/single_intervention_rows.csv`

命令：

```text
python scripts/build_m14_evidence_dataset.py \
  --label m14_evidence_dataset_seed702_expanded_m14_1 \
  --input policy_checkpoint_active_top10=runs/m13_stage4_policy_checkpoint_outcome_labels_seed702_active_top10 \
  --input relation_single_default=runs/m13_stage5_single_intervention_default_seed702 \
  --input relation_single_mission=runs/m13_stage5_single_intervention_mission_seed702 \
  --input relation_single_unseen=runs/m13_stage5_single_intervention_unseen_seed702 \
  --out-dir runs/m14_evidence_dataset_seed702_expanded_m14_1 \
  --overwrite
```

产物：

- `runs/m14_evidence_dataset_seed702_expanded_m14_1/m14_evidence_rows.csv`
- `runs/m14_evidence_dataset_seed702_expanded_m14_1/m14_evidence_summary.csv`
- `runs/m14_evidence_dataset_seed702_expanded_m14_1/m14_evidence_gate_candidates.csv`
- `runs/m14_evidence_dataset_seed702_expanded_m14_1/m14_evidence_audit.md`

结果：

| Source | Rows | Helpful | Harmful | Neutral | Mean delta |
| --- | ---: | ---: | ---: | ---: | ---: |
| policy_checkpoint_active_top10 | 2332 | 22 | 322 | 1988 | -1.790309 |
| relation_single_default | 10 | 0 | 1 | 9 | -5.0 |
| relation_single_mission | 10 | 0 | 1 | 9 | -5.0 |
| relation_single_unseen | 6 | 0 | 0 | 6 | 0.0 |
| overall | 2358 | 22 | 324 | 2012 | -1.812977 |

Gate candidates:

- A：0
- B：0
- C：10

判定：

M14-1 扩展证据后仍没有 A/B 级 gate。relation single-intervention rows 只增加 2 个 harmful 与 24 个 neutral，没有新增 helpful，也没有把 source-local exact clue 扩展成 state-conditioned gate。M14 仍不得进入 closed-loop、训练、runtime deployment 或 leaderboard 协议。

## M14-2 Harmful-Risk Suppressor Initial Smoke

运行类型：offline suppressor analysis，不训练、不评估 CAGE4。

输入：

- `runs/m14_evidence_dataset_seed702_initial/m14_evidence_rows.csv`

命令：

```text
python scripts/analyze_m14_harmful_risk_suppressor.py \
  --evidence-rows runs/m14_evidence_dataset_seed702_initial/m14_evidence_rows.csv \
  --out-dir runs/m14_harmful_risk_suppressor_seed702_initial \
  --require-gate-clean \
  --overwrite
```

产物：

- `runs/m14_harmful_risk_suppressor_seed702_initial/m14_harmful_risk_signature_summary.csv`
- `runs/m14_harmful_risk_suppressor_seed702_initial/m14_harmful_risk_loro.csv`
- `runs/m14_harmful_risk_suppressor_seed702_initial/m14_harmful_risk_audit.md`
- `runs/m14_harmful_risk_suppressor_seed702_initial/config.json`

leave-one-run-label-out 聚合结果：

| Signature family | Suppressed rows | Harmful caught / total | Helpful suppressed / total | Neutral suppressed | Harmful recall | Harmful precision among suppressed |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| transition | 1660 | 274/322 | 0/22 | 1386 | 0.850932 | 0.165060 |
| ranked_target_context | 884 | 197/322 | 0/22 | 687 | 0.611801 | 0.222851 |
| policy_margin_context | 880 | 190/322 | 0/22 | 690 | 0.590062 | 0.215909 |
| action_type_target_role | 131 | 131/322 | 0/22 | 0 | 0.406832 | 1.000000 |
| action_type_transition | 131 | 131/322 | 0/22 | 0 | 0.406832 | 1.000000 |

判定：

- `transition` family 召回最高，但会抑制 1386 个 neutral rows，过宽，只能作为风险诊断。
- `action_type_target_role` / `action_type_transition` 的高精度签名更有价值：它们主要对应 `Monitor->Restore`，在 leave-one-run-label-out 下抓到 131/322 harmful rows，且没有 suppress helpful 或 neutral rows。
- 这个结果只支持后续人工复核或 single-intervention 级别的 suppressor follow-up，不支持 runtime deployment、closed-loop 或 actor integration。

人工复核：

- `Monitor->Restore` 131/131 rows 全部来自 `active_action_switch`。
- 131/131 rows 都是 `blue_agent_0`，candidate rank 全为 `rank_1`。
- target 只覆盖 `restricted_zone_a_subnet`，其中 server_host 89 rows、user_host 42 rows。
- outcome labels 为 131 harmful、0 helpful、0 neutral。
- 结论：这是 active action-switch 候选构造中的 harmful replacement hazard，不是可部署的 runtime suppressor 证据。
- 产物：`runs/m14_harmful_risk_suppressor_seed702_initial/m14_monitor_restore_manual_audit.md`

扩展数据集复跑：

- 产物：`runs/m14_harmful_risk_suppressor_seed702_expanded_m14_1/`
- rows：2358
- risk signatures：83
- strict no-helpful/no-neutral signatures：26
- highest-recall family：`transition`，抓到 276/324 harmful，但抑制 1397 neutral，过宽。
- strongest strict signature：`action_type_transition` / `Monitor->Restore`，131 harmful、0 helpful、0 neutral。
- 扩展人工复核：`Monitor->Restore` 131/131 rows 仍全部来自 `policy_checkpoint_active_top10` 的 `hetero702_active` source label；relation rows 没有提供新支持。
- 产物：`runs/m14_harmful_risk_suppressor_seed702_expanded_m14_1/m14_monitor_restore_expanded_manual_audit.md`

## M14-3 Positive Gate Profile Audit

运行类型：offline positive-gate profile audit，不训练、不评估 CAGE4。

输入：

- `runs/m14_evidence_dataset_seed702_expanded_m14_1/m14_evidence_rows.csv`

命令：

```text
python scripts/analyze_m14_positive_gate_profiles.py \
  --evidence-rows runs/m14_evidence_dataset_seed702_expanded_m14_1/m14_evidence_rows.csv \
  --out-dir runs/m14_positive_gate_profile_audit_seed702_expanded_m14_3 \
  --label m14_positive_gate_profile_audit_seed702_expanded_m14_3 \
  --overwrite
```

产物：

- `runs/m14_positive_gate_profile_audit_seed702_expanded_m14_3/m14_positive_gate_profile_summary.csv`
- `runs/m14_positive_gate_profile_audit_seed702_expanded_m14_3/m14_positive_gate_promotable_candidates.csv`
- `runs/m14_positive_gate_profile_audit_seed702_expanded_m14_3/m14_positive_gate_target_selector_candidates.csv`
- `runs/m14_positive_gate_profile_audit_seed702_expanded_m14_3/m14_positive_gate_audit.md`

结果：

| 指标 | 数值 |
| --- | ---: |
| evidence rows | 2358 |
| helpful-bearing profiles | 31 |
| A/B promotable profiles | 0 |
| A/B target-only selector profiles | 0 |
| C profiles | 12 |
| D profiles | 19 |

主要 no-go reasons：

- `single_source_family`: 31
- `insufficient_state_or_target_coverage`: 23
- `harmful_rows_present`: 19
- `insufficient_helpful_run_labels`: 10

关键解释：

- `DeployDecoy office_network_subnet_server_host_1->DeployDecoy office_network_subnet_user_host_4` 是 target-only exact clue，但只覆盖 1 个 transition / 1 个 target，且来自单一 source family，因此仍为 C 级，不能作为 runtime selector。
- `Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0` 等 wider profile 有 18 helpful，但同时有 38 harmful，属于 D 级 mixed harmful profile。
- relation/entity context profile 没有把 C 级 exact clue 提升为 state-conditioned A/B gate。

判定：

M14-3 没有发现可进入 single-intervention replay、tiny closed-loop smoke、训练或 leaderboard 协议的 A/B positive gate。M14 positive branch 继续 Hold；当前价值主要是 offline diagnostic / safety audit。

## M14-4 Evidence Source Inventory Stop-Gate

运行类型：offline evidence source inventory，不训练、不评估 CAGE4。

输入：

- `runs/` 下现有 `policy_action_candidate_context_rows.csv`
- `policy_checkpoint_outcome_rows.csv`
- `policy_candidate_outcome_rows.csv`
- `single_intervention_rows.csv`

命令：

```text
python scripts/inventory_m14_evidence_sources.py \
  --runs-dir runs \
  --out-dir runs/m14_evidence_source_inventory_seed702_m14_4 \
  --label m14_evidence_source_inventory_seed702_m14_4 \
  --overwrite
```

产物：

- `runs/m14_evidence_source_inventory_seed702_m14_4/m14_evidence_source_inventory.csv`
- `runs/m14_evidence_source_inventory_seed702_m14_4/m14_evidence_source_inventory_audit.md`

结果：

| 指标 | 数值 |
| --- | ---: |
| candidate files | 43 |
| clean helpful candidate files | 0 |
| current M14 core source files | 4 |
| mixed helpful/harmful source files | 22 |
| harmful-or-neutral-only source files | 13 |
| neutral-only source files | 4 |

判定：

M14-4 没有发现未用的文件级 clean-helpful evidence source。现有 helpful-bearing sources 要么已经纳入 M14 core，要么是 raw/subset component、cross-seed diagnostic，或 mixed helpful/harmful source。因此不应继续把当前已有 CSV 硬扩展进 evidence dataset，也不应启动 single-intervention、closed-loop、训练或 leaderboard 协议。

## 下一步

优先级：

1. M14-4 已清点现有 43 个候选 CSV，没有未用 clean-helpful source；当前不再继续把已有 runs 硬扩展进 evidence dataset。
2. 当前 positive gate 分支没有 A/B candidates，应保持 Hold；M14-3 证明 A/B promotable profiles=0、A/B target-only selector profiles=0。
3. 只有新增非 artifact 的 A/B evidence source，且经过离线 profile gate 通过，才允许 single-intervention follow-up；否则 M14 只作为 offline diagnostic / safety audit 支线。

暂不执行：

- 新训练。
- Stage 6 actor/action-head 集成。
- `100 episodes x 500 steps` leaderboard 协议。
- KEEP 或外部 baseline 复现相关运行。
