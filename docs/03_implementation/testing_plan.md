# 测试计划

## 单元测试

- `test_cage4_factory.py`：环境可以 reset 和 step。已通过。
- `test_action_catalog.py`：action label 能正确解析为结构化动作。已通过。
- `test_observation_schema.py`：observation 切片与 wrapper 布局一致。已通过。
- `test_entity_interface.py`：entity-lite 表只由允许输入生成，输出可序列化。已通过。
- `test_rule_mediator.py`：冲突规则能输出预期仲裁动作。已通过。
- `test_preferences.py`：任务阶段优先级、`none/static/history/history_legacy/history_soft` preference、shifted family preference、history conflict 调整、preference vector、traffic preference action mask guard、soft action penalty、graded traffic disruption penalty、hard/soft 语义隔离、relation-derived action penalty。已通过。
- `test_scoring_mediator.py`：top-k candidate mediator 的候选排序、critical block 避免、Sleep fallback 和 rule backstop。已通过。
- `test_graph_builder.py`：`dynamic/static/entity_lite/hetero_entity` graph mode 的动态特征清零、self-loop entity-lite graph、hetero host/subnet/agent/mission 节点与 graph mode 记录；M13 新增 `hetero_entity_v2` schema metadata、no-host/no-agent/no-mission/no-traffic/subnet-only relation masks，以及 hetero risk explanation ranking。已通过。
- `test_models.py`：flat、hierarchical、graph hierarchical policy、personalized heads、checkpoint round-trip、masked sampling、`action_preference_loss` 数学语义、mediator 改写动作后的 `policy_weight` helper、Learnable Responsibility Router 对 intent logits 的可控影响、router prior loss 责任分布诊断、`relation_safe` encoder 的 mission-critical traffic edge damping、M13 critic-only graph 不影响 actor logits、critic graph encoder 不改变 actor 初始化、critic auxiliary logits 与 auxiliary targets 的隔离检查、`graph_advantage_baseline` 的 critic/none 口径与非法参数检查、`graph_policy_loss_coef=0.0` 时 actor path frozen / critic path 更新检查、`--init-checkpoint` 只加载 shape-compatible policy tensors 的 warm-start helper，以及 Stage 5 relation-intent gate 的 relation→intent 映射、unsafe traffic suppression、margin suppression 和 evidence trigger。已通过。
- `test_intent_regularization.py`：`intent_balance_loss` 默认均匀分布为 0、dominated logits 下大于 0、低温 balance proxy 可捕获小 margin argmax 倾向、`intent_margin_loss` 只在 margin 超阈值时激活、deterministic tie-break candidate 选择、`argmax` 兼容、`action_responsibility` 评分，以及 M13 `relation_evidence` selection-router 的正向 evidence、负向-only fallback、action-score 过滤和 `relation_evidence_audit` 无 action-score 过滤复现实验模式。已通过。
- `test_relation_replacement_cost_analysis.py`：M13 relation-router baseline/candidate 对齐、harmful replacement 标注、replacement-safety target 构建、episode-level attribution confidence、transition summary 和输出文件写入。已通过。
- `test_relation_replacement_safety_calibration.py`：M13 replacement-safety target CSV 读取、transition-level risk calibration、leave-one-scenario-out summary 和 calibration 输出文件写入。已通过。
- `test_relation_replacement_context_safety_calibration.py`：M13 context-signature replacement-safety calibration、numeric context binning、ambiguous signature 标注和输出文件写入。已通过。
- `test_evaluate_relation_context_snapshot.py`：M13 evaluation-time `relation_context_snapshot` 从 host/subnet/traffic metadata 生成 state/relation summary，过滤 inactive traffic relation 并统计 responsibility context。已通过。
- `test_relation_single_intervention_audit.py`：M13 single-intervention replacement audit 的 action choice、target action index 解析、clean harmful/neutral 分类和 summary reading。已通过。
- `test_relation_single_intervention_safety_calibration.py`：M13 single-intervention local temporal safety calibration 的 action label 归一化、step bucket、unknown-safe prior、harmful catch 与 neutral keep 输出。已通过。
- `test_relation_filtered_replacement_replay.py`：M13 filtered replacement replay 的 unsafe signature suppress、conflicting signature 保留、nonzero intervention summary reading。已通过。
- `test_evaluate_relation_replacement_safety.py`：M13 runtime filtered router 的 signature 归一化、unsafe/no-safe-conflict suppress、conflicting/unknown signature 保留。已通过。
- `test_policy_gap_analysis.py`：M13 policy-gap analyzer 的 run summary、baseline/candidate 对齐、intent/action/target change rate、per-agent role rows 和 target transition 输出。已通过。
- `test_target_rank_gap_analysis.py`：M13 target-rank gap analyzer 的 same-action target drift row 构建、candidate target rank/score gap、replacement label 和 action-type-change 过滤。已通过。
- `test_target_outcome_feature_analysis.py`：M13 target-outcome feature analyzer 的 host role/subnet 解析、score/rank bucket、rank/single/batch row join、feature group summary 和 policy slice summary。已通过。
- `test_target_candidate_ranking_analysis.py`：M13 target-candidate ranking analyzer 的 logged top-k candidate 展开、oracle-missing upper-bound row、candidate metadata、policy selector summary 和 harmful/helpful oracle hit 统计。已通过。
- `test_target_ranker_training_targets.py`：M13 outcome-aware target ranker training-target analyzer 的 logged/missing target label、batch-positive harmful conflict、episode-split signature ranker 和 unsafe suppression 统计。已通过。
- `test_target_ranker_replacement_builder.py`：M13 target-ranker replacement builder 的 split-ranker selection、replay replacement row 导出、unknown selection hold 判定。已通过。
- `test_policy_candidate_replacement_builder.py`：M13 policy-candidate replacement builder 的同 action-type target 导出、action-type 过滤、per-run row cap，以及 no-target baseline 到 host-level action 的 active action-switch 导出。已通过。
- `test_policy_candidate_outcome_analysis.py`：M13 policy-candidate outcome profiler 的 replacement/replay join、mixed/clean-positive profile reading 和 clean-positive replacement row 导出。已通过。
- `test_policy_candidate_profile_transfer.py`：M13 clean-positive policy-candidate profile transfer builder 的 source-only profile selection、target coverage/no-coverage reading 和 replay row 导出。已通过。
- `test_policy_candidate_profile_generalization.py`：M13 policy-candidate profile-family generalization audit 的 family key、source harmful rejection、target harmful validation 和 no-coverage reading。已通过。
- `test_policy_action_candidate_context_analysis.py`：M13 active action-switch context audit 的 baseline action-log join、candidate score/rank bucket、intent margin/tiebreak context 和 cross-holdout clean-positive / mixed summary reading。已通过。
- `test_evaluate_target_ranker_selector.py`：M13 evaluation-only target-ranker selector 的 leave-one-split signature match、positive/unsafe conflict suppress 和 action-type filter。已通过。
- `test_target_source_candidate_analysis.py`：M13 target-source mining 诊断的 positive source 判定、无 target drift 拒绝和 eval seed mismatch diagnostic-only。已通过。
- `test_actor_critic_drift_analysis.py`：M13 actor/critic drift audit 的参数分组、common/missing tensor 汇总和 actor divergence reading。已通过。
- `test_m7_experiments.py`：M7/M8/M9/M10/M11/M12 配置解析、run_id、host alert perturbation、preference mode、paired eval seed group、top-k mediator pilot 配置、action preference loss pilot/v2/v3/v4 配置、readiness 配置、M7-Fix targeted pilot 80 命令展开、Seed 703 intent stability configs 展开、`intent_entropy_coef` / balance / margin train-only 传参、`intent_selection_mode` / `intent_tiebreak_margin` eval-only 传参、M7 v3 dry-run 360 命令展开、`graph_mode` 命令传递、LRR pilot/prior 配置与 router train-only 传参、hetero graph prototype/confirm/relation-safe/relation-action-credit 配置、训练 preference loss 与 intent stability 聚合器、旧 metrics.csv 向后兼容。已通过。
- `test_run_logger.py`：重复 run 默认报错、`--overwrite` 重建、`run_status.json` 的 running/completed/failed 状态写入、top-k 指标写入、preference loss 指标写入、intent entropy bonus、intent balance/margin summary 和 rank 均值口径。已通过。

## 集成测试

- 运行 3 步 Sleep baseline。
- 运行 3 步 RandomMasked baseline。
- 验证 metrics 和 JSONL 日志可以写入。
- 验证 mediator 能记录原始动作和仲裁后动作。

## 最近一次测试记录


2026-06-17 已执行 M8-S4 C4 low-intervention factorized selector/controller gate：

```text
python3 scripts/analyze_m8_s4_c4_intervention_profiles.py --run ... --run-glob ... --out-dir runs/m8_s4_c4_intervention_profile_source --max-profile-rows 0
python3 -m py_compile scripts/evaluate.py
python3 -m py_compile scripts/run_m8_s4_eval_matrix.py
/home/waylandlee/miniconda3/bin/conda run -n cc4 env PYTHONPATH=src:. python scripts/run_m8_s4_eval_matrix.py --config configs/m8_s4_c4_low_intervention_selector_small.json --dry-run
/home/waylandlee/miniconda3/bin/conda run -n cc4 env PYTHONPATH=src:. python scripts/run_m8_s4_eval_matrix.py --config configs/m8_s4_c4_low_intervention_selector_small.json --overwrite
/home/waylandlee/miniconda3/bin/conda run -n cc4 env PYTHONPATH=src:. python scripts/aggregate_results.py --runs-dir runs --tag m8_s4_c4_low_intervention_selector_small --output-dir runs/m8_s4_c4_low_intervention_selector_small_aggregate
/home/waylandlee/miniconda3/bin/conda run -n cc4 env PYTHONPATH=src:. python scripts/analyze_m8_s4_action_factorization.py --run-glob "c4=runs/m8_s4_c4_low_intervention_selector_small_eval_*" --out-dir runs/m8_s4_c4_low_intervention_selector_small_action_factorization --max-example-rows 3000
/home/waylandlee/miniconda3/bin/conda run -n cc4 env PYTHONPATH=src:. python scripts/analyze_m8_s4_c4_intervention_profiles.py --run-glob "c4=runs/m8_s4_c4_low_intervention_selector_small_eval_*" --out-dir runs/m8_s4_c4_low_intervention_selector_small_profile --max-profile-rows 0
```

结果：C4 profile source 输出 `278915` profile rows、`413` transition rows、`19` variant rows；C4 小矩阵 dry-run 展开 12 条命令，真实矩阵 12/12 completed；聚合 `rows=12`、`failure_rows=0`；profile 输出 `29690` rows、`122` transition rows、`12` variant rows。所有 C4 variants invalid/critical block 为 `0.000/0.000`，但全部未过 score gate，因此 Stage D 判定 No-Go，不执行 5-seed confirm。


2026-06-17 已执行 M8-S4 action factorization Stage 1-3 工程与实验验证：

```text
python3 -m py_compile scripts/evaluate.py
python3 -m py_compile scripts/run_m8_s4_eval_matrix.py
python3 -m py_compile scripts/analyze_m8_s4_action_factorization.py
python3 -m json.tool configs/m8_s4_factorized_selector_stage3_small.json
python3 scripts/run_m8_s4_eval_matrix.py --config configs/m8_s4_factorized_selector_stage3_small.json --dry-run
/home/waylandlee/miniconda3/bin/conda run -n cc4 env PYTHONPATH=src:. python scripts/run_m8_s4_eval_matrix.py --config configs/m8_s4_factorized_selector_stage3_small.json --overwrite
/home/waylandlee/miniconda3/bin/conda run -n cc4 env PYTHONPATH=src:. python scripts/aggregate_results.py --runs-dir runs --tag m8_s4_factorized_selector_stage3_small
python3 scripts/analyze_m8_s4_action_factorization.py --run-glob "stage3=runs/m8_s4_factorized_selector_stage3_small_eval_*" --out-dir runs/m8_s4_factorized_selector_stage3_small_action_factorization --max-example-rows 3000
```

结果：`evaluate.py`、runner、factorization analyzer 均通过 py_compile；配置 JSON 有效；dry-run 展开 12 条命令；真实矩阵 12/12 completed；聚合输出 `runs/m8_s4_factorized_selector_stage3_small_aggregate/`；诊断输出 `runs/m8_s4_factorized_selector_stage3_small_action_factorization/`。所有 Stage 3 variants invalid/critical block 为 `0.000/0.000`，但 naive selector 的高介入率导致其只作为诊断证据，不作为主线 controller。
2026-05-30 已执行 M13 Stage 4 nonzero-weight value objective 回归验证：

```text
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py scripts/diagnose_critic_value_offpolicy.py scripts/analyze_critic_value_calibration.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py tests/test_critic_value_calibration.py tests/test_offpolicy_value_diagnostic.py
rg -n "^(<<<<<<<|=======|>>>>>>>)" docs scripts src tests
```

结果：三个脚本 py_compile 通过；聚焦测试为 `44 passed in 1.25s`；冲突标记扫描无命中。本次真实诊断输出 `m13_stage4_value_nonzero_weight_fixed_actor_seed702`、`m13_stage4_value_nonzero_weight_offpolicy_seed702`、`m13_stage4_value_nonzero_weight_calibration_nonzero_seed702` 和 `m13_stage4_value_nonzero_weight_calibration_all_seed702`。判定是 `graph_value_nonzero_target_weight=3.0` 只保留 unseen 负 target 的窄 slice 改善，但 overall/default/mission/unseen value error 更差，因此不是 Stage 4 Go。

2026-05-30 已执行 M13 Stage 4 fixed-trained-actor value diagnostic 回归验证：

```text
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/diagnose_critic_value_offpolicy.py scripts/analyze_critic_value_calibration.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_critic_value_calibration.py tests/test_offpolicy_value_diagnostic.py
rg -n "^(<<<<<<<|=======|>>>>>>>)" docs scripts src tests
```

结果：两个诊断脚本 py_compile 通过；聚焦测试为 `8 passed in 0.74s`；冲突标记扫描无命中。本次真实诊断输出 `m13_stage4_fixed_event_value_offpolicy_seed702`、`m13_stage4_fixed_event_value_calibration_nonzero_seed702` 和 `m13_stage4_fixed_event_value_calibration_all_seed702`。判定是 fixed_event 只有 unseen 负 target 的窄 calibration slice 通过，不代表 Stage 5/6 放权。

2026-05-30 已执行 M13 Stage 4 fixed-trained-actor event-risk isolation 工程验证：

```text
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py
```

结果：`scripts/train.py` py_compile 通过；`tests/test_models.py` 为 `35 passed in 1.28s`。新增测试覆盖 `_load_initial_checkpoint()` 对 compatible policy tensors 的加载与 bad-shape tensor 跳过边界。真实 fixed-trained-actor run 加载 no-aux confirm policy tensors 51/51，后续 drift audit 证明 actor_heads/shared_actor_encoder relative delta 为 0.0/0.0。本记录只验证工程入口和隔离诊断链路，不代表 Stage 5/6 放权。

2026-05-30 已执行 M13 Stage 4 active action-switch context label audit：

```text
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_action_candidate_context.py
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_action_candidate_context_analysis.py
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_action_candidate_context.py --outcome-rows runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdouts/policy_candidate_outcome_rows.csv --baseline holdout1804=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed702 --baseline holdout1805=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1805_unseen_seed702 --baseline holdout1806=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_unseen_seed702 --out-dir runs/m13_stage4_policy_action_candidate_context_seed702_holdouts --label policy_action_candidate_context_seed702 --overwrite
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_action_candidate_context.py scripts/build_policy_candidate_replacements.py scripts/analyze_policy_candidate_outcomes.py scripts/analyze_policy_candidate_profile_generalization.py
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_action_candidate_context_analysis.py tests/test_policy_candidate_replacement_builder.py tests/test_policy_candidate_outcome_analysis.py tests/test_policy_candidate_profile_generalization.py tests/test_policy_candidate_profile_transfer.py tests/test_relation_single_intervention_audit.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py tests/test_actor_critic_drift_analysis.py tests/test_target_source_candidate_analysis.py tests/test_target_learned_ranker.py tests/test_target_score_calibration.py tests/test_feature_support_replacement_builder.py tests/test_target_ranker_feature_support.py tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_evaluate_target_ranker_selector.py
rg -n "^(<<<<<<<|=======|>>>>>>>)" docs scripts tests src
```

结果：context-audit targeted tests 为 `3 passed`；合并 M13 target/ranker/replay/drift 相关回归为 `89 passed in 1.34s`；冲突标记扫描无命中。真实 audit 输出 120/120 joined rows，candidate_in_policy_slate_rate 1.0，candidate_top_policy_action_rate 0.55，relation_context_active_rows 0。唯一 cross-holdout clean-positive slice 是 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`，6 rows 中 helpful 2、harmful 0、neutral 4、mean +1.667；更粗 action/subnet/score/agent/intent context 仍 mixed 或 harmful。本验收只证明离线 context label audit 链路正确，不代表 Stage 5 learned gate 或 Stage 6 actor 放权。

2026-05-30 已执行 M13 Stage 4 active action-switch source diagnostic：

```text
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/build_policy_candidate_replacements.py
/home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_replacement_builder.py
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/build_policy_candidate_replacements.py --baseline holdout1804=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed702 --out-dir runs/m13_stage4_policy_action_candidate_global_replacements_seed702_holdout1804 --label policy_action_candidate_global_1804 --top-actions-field candidate_top_actions --action-types Analyse DeployDecoy Restore Remove --baseline-action-types Monitor Stabilize Sleep --candidate-rank-max 10 --max-candidates-per-slot 1 --max-rows-per-run 40 --allow-action-type-change --include-no-target-baseline --overwrite
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_single_intervention.py --baseline runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed702 --replacement-rows runs/m13_stage4_policy_action_candidate_global_replacements_seed702_holdout1804/policy_candidate_replacement_rows.csv --out-dir runs/m13_stage4_policy_action_candidate_global_single_replay_seed702_holdout1804 --seed 1804 --episode-steps 20 --eval-scenario unseen_seed_eval --label policy_action_candidate_global_1804 --overwrite
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_candidate_outcomes.py --input holdout1804=runs/m13_stage4_policy_action_candidate_global_replacements_seed702_holdout1804:runs/m13_stage4_policy_action_candidate_global_single_replay_seed702_holdout1804 --input holdout1805=runs/m13_stage4_policy_action_candidate_global_replacements_seed702_holdout1805:runs/m13_stage4_policy_action_candidate_global_single_replay_seed702_holdout1805 --input holdout1806=runs/m13_stage4_policy_action_candidate_global_replacements_seed702_holdout1806:runs/m13_stage4_policy_action_candidate_global_single_replay_seed702_holdout1806 --out-dir runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdouts --label policy_action_candidate_global_seed702 --overwrite
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_replacement_builder.py tests/test_policy_candidate_outcome_analysis.py tests/test_policy_candidate_profile_generalization.py tests/test_policy_candidate_profile_transfer.py tests/test_relation_single_intervention_audit.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py tests/test_actor_critic_drift_analysis.py tests/test_target_source_candidate_analysis.py tests/test_target_learned_ranker.py tests/test_target_score_calibration.py tests/test_feature_support_replacement_builder.py tests/test_target_ranker_feature_support.py tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_evaluate_target_ranker_selector.py
rg -n "^(<<<<<<<|=======|>>>>>>>)" docs scripts tests src
```

同口径运行了 holdout1805/1806 replacement builder 与 single-intervention replay，并用 `analyze_policy_candidate_profile_generalization.py` 检查 1805 clean-positive profile 到 1804/1806 的覆盖。结果：builder targeted tests 为 `4 passed`；合并 M13 target/ranker/replay/drift 相关回归为 `86 passed in 1.31s`；冲突标记扫描无命中。三 holdout 各 selected 40 个 active action-switch rows，合计 120/120 applied+clean、fallback 0、helpful 12、harmful 75、neutral 33、mean delta -3.583。helpful 全部出现在 1805；`Restore` 57/57 harmful；1805 的 clean-positive transition 到 1804 selected 0，到 1806 selected 3 但全 neutral。结论是 active action-switch 只提供局部 source 证据，不支持 learned gate 或 Stage 6 actor 放权。

2026-05-30 已执行 M13 Stage 4 policy-candidate profile-family generalization audit：

```text
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_candidate_profile_generalization.py
/home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_profile_generalization.py
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_candidate_profile_generalization.py --source holdout1804=runs/m13_stage4_policy_candidate_top10_all_outcome_profile_seed702_holdout1804/policy_candidate_outcome_rows.csv --source holdout1805=runs/m13_stage4_policy_candidate_top10_all_outcome_profile_seed702_holdout1805/policy_candidate_outcome_rows.csv --target holdout1806=runs/m13_stage4_policy_candidate_top10_all_outcome_profile_seed702_holdout1806/policy_candidate_outcome_rows.csv --out-dir runs/m13_stage4_policy_candidate_profile_generalization_seed702_1804_1805_to_1806 --overwrite
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_profile_generalization.py tests/test_policy_candidate_profile_transfer.py tests/test_policy_candidate_outcome_analysis.py tests/test_policy_candidate_replacement_builder.py tests/test_relation_filtered_replacement_replay.py tests/test_relation_single_intervention_audit.py tests/test_models.py tests/test_actor_critic_drift_analysis.py tests/test_target_source_candidate_analysis.py tests/test_target_learned_ranker.py tests/test_target_score_calibration.py tests/test_feature_support_replacement_builder.py tests/test_target_ranker_feature_support.py tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_evaluate_target_ranker_selector.py
rg -n "^(<<<<<<<|=======|>>>>>>>)" docs scripts tests src
```

同口径运行了 `1804+1806 -> 1805` 与 `1805+1806 -> 1804`。结果：profile-generalization targeted tests 为 `4 passed`；合并 M13 target/ranker/replay/drift 相关回归为 `85 passed in 1.33s`；冲突标记扫描无命中。1804+1805->1806 中 exact transition source clean-positive profile 为 1 但 target selected 0；broader families source clean-positive profile 全为 0，且各有 1 个 harmful rejection。1804+1806->1805 与 1805+1806->1804 只有 exact transition selected 5、target harmful 0、mean delta +8.0。结论是 broader profile family No-Go。

2026-05-30 已执行 M13 Stage 4 policy-candidate profile-transfer validation：

```text
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/build_policy_candidate_profile_transfer.py scripts/analyze_policy_candidate_outcomes.py scripts/build_policy_candidate_replacements.py scripts/audit_relation_filtered_replacement_replay.py
/home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_profile_transfer.py
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_profile_transfer.py tests/test_policy_candidate_outcome_analysis.py tests/test_policy_candidate_replacement_builder.py tests/test_relation_filtered_replacement_replay.py tests/test_relation_single_intervention_audit.py tests/test_models.py tests/test_actor_critic_drift_analysis.py tests/test_target_source_candidate_analysis.py tests/test_target_learned_ranker.py tests/test_target_score_calibration.py tests/test_feature_support_replacement_builder.py tests/test_target_ranker_feature_support.py tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_evaluate_target_ranker_selector.py
rg -n "^(<<<<<<<|=======|>>>>>>>)" docs scripts tests src
```

结果：profile-transfer targeted tests 为 `3 passed`；合并 M13 target/ranker/replay/drift 相关回归为 `81 passed in 1.31s`；冲突标记扫描无命中。新增 builder 用 source outcome rows 的 clean-positive exact transition profile 选择 target replacement rows，不读取 target outcome label。1804->1805 与 1805->1804 各 selected 5 rows；两组 filtered batch replay 均为 attempted/applied 5/5、fallback 0、mean filtered return delta +10.0、min 0、max +40、safety 0。1804->1806 与 1805->1806 selected rows 为 0，reading 为 `no_target_profile_coverage`。

2026-05-30 已执行 M13 Stage 4 policy-candidate replacement replay diagnostic：

```text
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/build_policy_candidate_replacements.py
/home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_replacement_builder.py
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/build_policy_candidate_replacements.py --baseline hetero1804=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed702 --out-dir runs/m13_stage4_policy_candidate_replacements_seed702_holdout1804_all --label policy_candidate_1804_all --action-types Analyse DeployDecoy --candidate-rank-max 5 --max-candidates-per-slot 1 --overwrite
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_single_intervention.py --baseline runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed702 --replacement-rows runs/m13_stage4_policy_candidate_replacements_seed702_holdout1804_all/policy_candidate_replacement_rows.csv --out-dir runs/m13_stage4_policy_candidate_single_replay_seed702_holdout1804_all --seed 1804 --episode-steps 20 --eval-scenario unseen_seed_eval --label policy_candidate_1804_all --overwrite
```

同口径运行了 holdout1805 与 holdout1806。结果：py_compile 通过；builder targeted tests 为 `3 passed`；合并 M13 target/ranker/drift 相关回归为 `72 passed`；冲突标记扫描无命中。三个 holdout 各导出 76 条 `Analyse/DeployDecoy` 同 action-type policy-near replacements；single-intervention replay 合计 228/228 applied+clean、fallback_after_target 0、helpful 0、harmful 14、neutral 214，invalid/preference violation 最大值 0。结论是 policy-near target pool 不是 Stage 4 positive source，只能作为负样本/风险证据。

随后扩展到 rank≤10 全候选并新增 outcome profiler：

```text
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_candidate_outcomes.py scripts/build_policy_candidate_replacements.py
/home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_outcome_analysis.py tests/test_policy_candidate_replacement_builder.py
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_single_intervention.py --baseline runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed702 --replacement-rows runs/m13_stage4_policy_candidate_top10_all_replacements_seed702_holdout1804/policy_candidate_replacement_rows.csv --out-dir runs/m13_stage4_policy_candidate_top10_all_single_replay_seed702_holdout1804 --seed 1804 --episode-steps 20 --eval-scenario unseen_seed_eval --label policy_candidate_top10_all_1804 --overwrite
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_candidate_outcomes.py --input holdout1804=runs/m13_stage4_policy_candidate_top10_all_replacements_seed702_holdout1804:runs/m13_stage4_policy_candidate_top10_all_single_replay_seed702_holdout1804 --input holdout1805=runs/m13_stage4_policy_candidate_top10_all_replacements_seed702_holdout1805:runs/m13_stage4_policy_candidate_top10_all_single_replay_seed702_holdout1805 --input holdout1806=runs/m13_stage4_policy_candidate_top10_all_replacements_seed702_holdout1806:runs/m13_stage4_policy_candidate_top10_all_single_replay_seed702_holdout1806 --out-dir runs/m13_stage4_policy_candidate_top10_all_outcome_profile_seed702 --label policy_candidate_top10_all_outcomes_seed702 --overwrite
```

结果：outcome profiler targeted tests 为 `3 passed`；builder + profiler targeted tests 为 `5 passed`；合并 policy-candidate、single-intervention、filtered replay、target-ranker 和 drift 相关回归为 `78 passed`；冲突标记扫描无命中。Top10 全候选 replay 合计 2052/2052 applied+clean、helpful 2、harmful 152、neutral 1898；clean-positive profile rows 导出 10 行，helpful rows 导出 2 行。对 1804/1805 的 clean-positive profile 做 batch replay，各 applied 5/5、fallback 0、mean delta +10.0、safety 0。该结果支持继续做 profile-level validation，但不支持 Stage 6 actor 放权。

2026-05-30 已执行 M13 Stage 4 lower/frozen policy-loss seed703 diagnostic：

```text
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 703 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.1 --record-intents --run-id m13_stage4_policycoef01_advnone_vcoef01_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_actor_critic_drift.py --checkpoint dynamic703=runs/m13_dynamic_advnorm_vcoef01_confirm20_seed703/checkpoint.pt --checkpoint advnone703=runs/m13_hetero_v2_advnorm_advnone_vcoef01_seed703/checkpoint.pt --checkpoint policycoef01=runs/m13_stage4_policycoef01_advnone_vcoef01_seed703/checkpoint.pt --pair dynamic703:policycoef01 --pair advnone703:policycoef01 --compare-to-initial --out-dir runs/m13_stage4_policycoef01_drift_seed703
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 703 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --record-intents --run-id m13_stage4_frozen_policy_advnone_vcoef01_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_actor_critic_drift.py --checkpoint dynamic703=runs/m13_dynamic_advnorm_vcoef01_confirm20_seed703/checkpoint.pt --checkpoint frozen703=runs/m13_stage4_frozen_policy_advnone_vcoef01_seed703/checkpoint.pt --checkpoint policycoef01=runs/m13_stage4_policycoef01_advnone_vcoef01_seed703/checkpoint.pt --pair dynamic703:frozen703 --pair policycoef01:frozen703 --compare-to-initial --out-dir runs/m13_stage4_frozen_policy_drift_seed703
```

两组 checkpoint 都同口径运行了 default / mission shift / true unseen 三场景评估。结果：`coef=0.1` returns 为 -5.0/0.0/-30.0，initial actor_heads/shared_encoder relative drift 为 0.010987/0.009953；`coef=0.0` returns 为 -2.5/-25.0/-30.0，initial actor_heads/shared_encoder drift 为 0，critic_graph_encoder drift 为 0.016560。两组 safety failure 和 traffic-control rate 均为 0。结论是降低或冻结 actor-side policy loss 不能修复 seed703 true-unseen gap。

2026-05-30 已执行 M13 Stage 4 frozen-policy conservative update smoke：

```text
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py scripts/analyze_actor_critic_drift.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py tests/test_actor_critic_drift_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 2 --rollout-steps 4 --episode-steps 10 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --record-intents --run-id m13_stage4_frozen_policy_smoke_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_actor_critic_drift.py --checkpoint frozen_smoke=runs/m13_stage4_frozen_policy_smoke_seed702/checkpoint.pt --compare-to-initial --out-dir runs/m13_stage4_frozen_policy_smoke_seed702_drift --checkpoint dynamic_smoke=runs/m13_dynamic_critic_control_pilot_seed702/checkpoint.pt --pair dynamic_smoke:frozen_smoke
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_stage4_frozen_policy_smoke_seed702/checkpoint.pt --episodes 1 --episode-steps 10 --seed 1802 --eval-scenario unseen_seed_eval --record-intents --action-selection-topk 10 --run-id m13_stage4_frozen_policy_smoke_unseen_eval_seed702 --overwrite
```

结果：py_compile 通过；targeted tests `34 passed in 1.56s`。训练 smoke 写出 `graph_policy_loss_coef=0.0`、`weighted_graph_policy_loss=0.0`、`weighted_graph_entropy_bonus=0.0`；drift audit 中 initial vs frozen checkpoint 的 actor_heads/shared_actor_encoder relative L2 delta 均为 0，critic_graph_encoder relative L2 delta 为 0.003723；true-unseen seed1802 eval return 为 0.0，safety failure 为 0。结论是 frozen-policy conservative update 工具链通过 smoke，但仍需 10-20 update 或 clean provenance confirm。

2026-05-30 已执行 M13 Stage 4 target-ranker signature sweep targeted tests：

```text
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_ranker_transfer.py scripts/analyze_target_ranker_training_targets.py scripts/build_target_ranker_replacements.py scripts/evaluate.py tests/test_target_ranker_transfer_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_ranker_replacement_builder.py tests/test_evaluate_target_ranker_selector.py
```

结果：`12 passed in 0.73s`，py_compile 通过。`scripts/analyze_target_ranker_transfer.py --signature all` 已用于离线 sweep；该路径只读 baseline logs，不改变 actor、mediator 或训练行为。

2026-05-29 已执行 M13 Stage 4 evaluation-only target-ranker selector closed-loop validation：

```text
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest tests/test_evaluate_target_ranker_selector.py tests/test_target_ranker_training_targets.py tests/test_target_ranker_replacement_builder.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1803 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --action-selection-topk 10 --record-intents --target-ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/target_ranker_rows.csv --target-ranker-target-mode single_helpful_only --target-ranker-signature temporal_role_rank --target-ranker-split-field episode --run-id m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_target_ranker_temporal_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1803 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --action-selection-topk 10 --record-intents --target-ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/target_ranker_rows.csv --target-ranker-target-mode single_helpful_only --target-ranker-signature exact_target_temporal --target-ranker-split-field episode --run-id m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_target_ranker_exact_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest tests/test_evaluate_relation_replacement_safety.py tests/test_evaluate_relation_context_snapshot.py tests/test_evaluate_target_ranker_selector.py
```

结果：target-ranker 相关测试 `8 passed in 1.26s`，evaluate 相关测试 `7 passed in 0.83s`。temporal-role-rank 与 exact-target-temporal closed-loop eval 均为 4 episodes mean return -10.0，较 baseline topk10 ep4 -15.0 改善；target-ranker selected 各 21 rows，traffic-control 与 safety failure 均为 0。结论是 target-ranker 通过 closed-loop evaluation-only 小门，但仍需跨 seed/holdout validation，Stage 6 继续禁止。

2026-05-29 已执行 M13 Stage 4 ranker-selected target replay：

```text
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_training_targets.py tests/test_relation_filtered_replacement_replay.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/build_target_ranker_replacements.py --ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/target_ranker_rows.csv --out-dir runs/m13_stage4_target_ranker_replacements_topk10_ep4_temporal_seed703 --label target_ranker_replacements_topk10_ep4_temporal_seed703 --target-mode single_helpful_only --policy split_signature_ranker --signature temporal_role_rank --split-field episode --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_filtered_replacement_replay.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703 --replacement-rows runs/m13_stage4_target_ranker_replacements_topk10_ep4_temporal_seed703/ranker_replacement_rows.csv --signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --out-dir runs/m13_stage4_target_ranker_replay_topk10_ep4_temporal_seed703 --seed 1803 --episode-steps 20 --eval-scenario unseen_seed_eval --label target_ranker_replay_topk10_ep4_temporal_seed703 --include-all-baseline-episodes --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/build_target_ranker_replacements.py --ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/target_ranker_rows.csv --out-dir runs/m13_stage4_target_ranker_replacements_topk10_ep4_exact_seed703 --label target_ranker_replacements_topk10_ep4_exact_seed703 --target-mode single_helpful_only --policy split_signature_ranker --signature exact_target_temporal --split-field episode --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_filtered_replacement_replay.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703 --replacement-rows runs/m13_stage4_target_ranker_replacements_topk10_ep4_exact_seed703/ranker_replacement_rows.csv --signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --out-dir runs/m13_stage4_target_ranker_replay_topk10_ep4_exact_seed703 --seed 1803 --episode-steps 20 --eval-scenario unseen_seed_eval --label target_ranker_replay_topk10_ep4_exact_seed703 --include-all-baseline-episodes --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_target_outcome_feature_analysis.py tests/test_target_rank_gap_analysis.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_filtered_replacement_replay.py
```

结果：最终相关测试 `18 passed in 0.11s`。temporal-role-rank 与 exact-target-temporal 两个 ranker 均 selected 20 rows、positive target hit 7/8、unsafe/unknown selected 0；4-episode open-loop replay applied 20/20、fallback 0、mean filtered return delta +5.0，safety/traffic 0。结论是 target-ranker 通过 open-loop replay 小门，但仍不是 closed-loop actor Go。

2026-05-29 已执行 M13 Stage 4 topk10 ep4 target outcome expansion：

```text
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1803 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --action-selection-topk 10 --record-intents --run-id m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_dynamic_advnorm_vcoef01_confirm20_seed703/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1803 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode same --action-selection-topk 10 --record-intents --run-id m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_unseen_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_rank_gap.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703 --candidate runs/m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_unseen_seed703 --label dynamic_target_oracle_topk10_ep4 --out-dir runs/m13_stage4_target_oracle_probe_topk10_ep4_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_single_intervention.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703 --candidate runs/m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_unseen_seed703 --replacement-rows runs/m13_stage4_target_oracle_probe_topk10_ep4_seed703/target_replacement_rows.csv --out-dir runs/m13_stage4_target_oracle_single_intervention_topk10_ep4_seed703 --seed 1803 --episode-steps 20 --eval-scenario unseen_seed_eval --label dynamic_target_oracle_single_topk10_ep4 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_filtered_replacement_replay.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703 --candidate runs/m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_unseen_seed703 --replacement-rows runs/m13_stage4_target_oracle_probe_topk10_ep4_seed703/target_replacement_rows.csv --signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --out-dir runs/m13_stage4_target_oracle_batch_replay_topk10_ep4_seed703 --seed 1803 --episode-steps 20 --eval-scenario unseen_seed_eval --label dynamic_target_oracle_batch_topk10_ep4 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_outcome_features.py --rank-rows runs/m13_stage4_target_oracle_probe_topk10_ep4_seed703/target_rank_rows.csv --single-rows runs/m13_stage4_target_oracle_single_intervention_topk10_ep4_seed703/single_intervention_rows.csv --batch-rows runs/m13_stage4_target_oracle_batch_replay_topk10_ep4_seed703/filtered_replay_rows.csv --out-dir runs/m13_stage4_target_outcome_features_topk10_ep4_seed703 --label target_outcome_features_topk10_ep4_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_candidate_ranking.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703 --target-outcome-rows runs/m13_stage4_target_outcome_features_topk10_ep4_seed703/target_outcome_rows.csv --out-dir runs/m13_stage4_target_candidate_ranking_topk10_ep4_seed703 --label target_candidate_ranking_topk10_ep4_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_ranker_training_targets.py --candidate-rows runs/m13_stage4_target_candidate_ranking_topk10_ep4_seed703/target_candidate_rows.csv --out-dir runs/m13_stage4_target_ranker_training_topk10_ep4_seed703 --label target_ranker_training_topk10_ep4_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_target_outcome_feature_analysis.py tests/test_target_rank_gap_analysis.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_filtered_replacement_replay.py
```

结果：相关测试 `16 passed in 0.13s`。topk10 ep4 Hetero/Dynamic return 为 -15.0/-5.0，safety failure 与 traffic-control 均为 0。target drift rows 168，oracle logged top-k coverage 168/168；single-intervention 8 helpful / 6 harmful / 154 neutral，batch replay mean delta +8.75。ranker audit 中 `single_helpful_only` temporal/exact split ranker positive hit 7/8、unsafe/unknown 0；batch-positive 模式仍选过多 neutral/unknown。结论是 offline ranker 出现 Go-to-validate 信号，但 Stage 6 仍不能放权。

2026-05-29 已执行 M13 Stage 4 topk10 target coverage repair：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 2 --episode-steps 20 --seed 1803 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --action-selection-topk 10 --record-intents --run-id m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_unseen_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_candidate_ranking.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_unseen_seed703 --target-outcome-rows runs/m13_stage4_target_outcome_features_seed703/target_outcome_rows.csv --out-dir runs/m13_stage4_target_candidate_ranking_topk10_seed703 --label target_candidate_ranking_topk10_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_ranker_training_targets.py --candidate-rows runs/m13_stage4_target_candidate_ranking_topk10_seed703/target_candidate_rows.csv --out-dir runs/m13_stage4_target_ranker_training_topk10_seed703 --label target_ranker_training_topk10_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py
```

结果：相关测试 `5 passed in 0.02s`。topk10 evaluation return 仍为 -15.0、safety failure 0；candidate rows 821，oracle in logged top-k 为 84/84，missing oracle 0。ranker audit 中 single helpful logged 4、harmful logged 4，episode split positive hit 仍为 0。结论是 top-k coverage 已修复，但 outcome 可学习性仍未通过。

2026-05-29 已执行 M13 Stage 4 target-ranker training target audit：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_training_targets.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_ranker_training_targets.py --candidate-rows runs/m13_stage4_target_candidate_ranking_seed703/target_candidate_rows.csv --out-dir runs/m13_stage4_target_ranker_training_seed703 --label target_ranker_training_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_target_outcome_feature_analysis.py tests/test_target_rank_gap_analysis.py tests/test_policy_gap_analysis.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py
```

结果：最小测试 `3 passed in 0.01s`；最终 targeted suite 为 `47 passed in 1.41s`。ranker audit 输出 84 slots，single helpful logged target 1、single helpful missing oracle 3、single harmful logged target 4；batch-positive safe logged target 25、missing 11。episode split signature rankers 在 `single_helpful_only` 和 `batch_positive_safe` 下 positive hit 均为 0，unsafe selected 为 0。结论是当前 logged top-k/outcome 数据不足以训练可部署 target ranker，应先修复 candidate coverage 或补充反事实 outcome 数据。

2026-05-29 已执行 M13 Stage 4 target-candidate ranking audit：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_candidate_ranking_analysis.py tests/test_target_outcome_feature_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_candidate_ranking.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_unseen_seed703 --target-outcome-rows runs/m13_stage4_target_outcome_features_seed703/target_outcome_rows.csv --out-dir runs/m13_stage4_target_candidate_ranking_seed703 --label target_candidate_ranking_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_candidate_ranking.py tests/test_target_candidate_ranking_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_candidate_ranking_analysis.py tests/test_target_outcome_feature_analysis.py tests/test_target_rank_gap_analysis.py tests/test_policy_gap_analysis.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py
```

结果：最小测试 `5 passed in 0.02s`；最终 targeted suite 为 `44 passed in 1.39s`。candidate ranking audit 输出 84 slots、270 candidate rows，dynamic oracle target 有 66/84 在 baseline logged top-k，另有 18 个 oracle-missing upper-bound rows。简单 selector 不够安全：`top_logged_alternative` 命中 58/84 oracle target，但包含 4 harmful / 1 helpful；`user_host_logged_alternative` 仍包含 2 harmful；`server_to_user_logged` 命中 45/84 且全 single-step neutral。结论是 logged candidate set 足够支撑离线 outcome-aware target ranker，但不能用简单 rank/role 规则闭环放权。

2026-05-29 已执行 M13 Stage 4 target-outcome feature audit：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_outcome_feature_analysis.py tests/test_target_rank_gap_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_outcome_features.py --rank-rows runs/m13_stage4_target_oracle_probe_seed703/target_rank_rows.csv --single-rows runs/m13_stage4_target_oracle_single_intervention_seed703/single_intervention_rows.csv --batch-rows runs/m13_stage4_target_oracle_batch_replay_seed703/filtered_replay_rows.csv --out-dir runs/m13_stage4_target_outcome_features_seed703 --label target_outcome_features_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_outcome_features.py tests/test_target_outcome_feature_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_outcome_feature_analysis.py tests/test_target_rank_gap_analysis.py tests/test_policy_gap_analysis.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py
```

结果：最小测试 `5 passed in 0.02s`；最终 targeted suite 为 `42 passed in 1.37s`。target-outcome audit 输出 84 rows，总体 single-intervention 为 4 helpful / 4 harmful / 76 neutral、mean delta -1.131，observed all-target batch delta +7.5。candidate-in-top-k 的 66 rows 含 4 harmful / 1 helpful，rank_missing 的 18 rows 含 3 helpful / 0 harmful；agent3 Analyse server->user 38 rows 全 single-step neutral。结论是 target-ranking 需要 outcome-aware 诊断，不能用 top-k 或简单 feature slice 直接 gate。

2026-05-29 已执行 M13 Stage 4 target-oracle / target-rank gap 诊断：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_rank_gap.py tests/test_target_rank_gap_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_rank_gap_analysis.py tests/test_policy_gap_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_rank_gap.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_unseen_seed703 --candidate runs/m13_dynamic_advnorm_vcoef01_confirm20_unseen_seed703 --label dynamic_target_oracle --out-dir runs/m13_stage4_target_oracle_probe_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_single_intervention.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_unseen_seed703 --candidate runs/m13_dynamic_advnorm_vcoef01_confirm20_unseen_seed703 --replacement-rows runs/m13_stage4_target_oracle_probe_seed703/target_replacement_rows.csv --out-dir runs/m13_stage4_target_oracle_single_intervention_seed703 --seed 1803 --episode-steps 20 --eval-scenario unseen_seed_eval --label dynamic_target_oracle_single --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_filtered_replacement_replay.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_unseen_seed703 --candidate runs/m13_dynamic_advnorm_vcoef01_confirm20_unseen_seed703 --replacement-rows runs/m13_stage4_target_oracle_probe_seed703/target_replacement_rows.csv --signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --out-dir runs/m13_stage4_target_oracle_batch_replay_seed703 --seed 1803 --episode-steps 20 --eval-scenario unseen_seed_eval --label dynamic_target_oracle_batch --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_rank_gap_analysis.py tests/test_policy_gap_analysis.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py
```

结果：target-rank 诊断 84 rows，dynamic target in baseline adjusted top-3 rate 0.786、mean rank 2.121、mean score gap -0.082。single-intervention replay 为 84 applied / clean rows，4 helpful、4 harmful、76 neutral；全部 target-oracle batch replay mean delta +7.5、fallback 0、safety failure 0；用单替换 harmful signature 过滤后 mean delta 只剩 +2.5。最终 targeted tests 为 `39 passed in 0.83s`。

2026-05-29 已执行 M13 Stage 4 true unseen policy-gap/action-target drift 诊断：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_gap.py tests/test_policy_gap_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_gap_analysis.py tests/test_models.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_gap.py --baseline dynamic=runs/m13_dynamic_advnorm_vcoef01_confirm20_unseen_seed703 --candidate initfix=runs/m13_hetero_v2_advnorm_vcoef01_initfix20_unseen_seed703 --candidate advnone=runs/m13_hetero_v2_advnorm_advnone_vcoef01_unseen_seed703 --out-dir runs/m13_stage4_true_unseen_policy_gap_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 2 --episode-steps 20 --seed 1803 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode checkpoint --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --record-intents --run-id m13_hetero_v2_initfix20_action_resp_tiebreak012_unseen_seed703 --overwrite
```

同口径补充运行了 `action_resp012` 的 default / mission 评估、`responsibility margin0.12` 与 `action_resp margin0.07` true unseen probe，并生成 `runs/m13_stage4_true_unseen_policy_gap_seed703/`、`runs/m13_stage4_true_unseen_policy_gap_tiebreak_seed703/` 和 `runs/m13_stage4_true_unseen_policy_gap_target_seed703/`。结果：py_compile 通过；`tests/test_policy_gap_analysis.py tests/test_models.py` 为 `31 passed in 0.80s`。init-fix/advnone 相比 dynamic 的 true unseen 差距先表现为 agent2/agent3 漂到 no-target `Monitor/Stabilize`；`action_responsibility margin=0.12` 将 unseen return 从 -30.0 提到 -15.0 且 safety/traffic 为 0，但 mission 从 0.0 退到 -2.5，residual gap 主要转为 target drift。

2026-05-29 已执行 M13 Stage 4 advantage baseline 解耦诊断与 seed703 advnone 复核：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 703 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --record-intents --run-id m13_hetero_v2_advnorm_advnone_vcoef01_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_advnone_vcoef01_seed703/checkpoint.pt --episodes 2 --episode-steps 20 --seed 1703 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario default_eval --graph-mode dynamic --critic-graph-mode checkpoint --record-intents --run-id m13_hetero_v2_advnorm_advnone_vcoef01_default_seed703 --overwrite
```

同口径运行了 `mission_preference_shift seed1703` 与 `unseen_seed_eval seed1803`。最终复核 `tests/test_models.py` 为 `30 passed in 1.33s`。advnone Hetero seed703 default/mission/unseen return 为 -5.0/0.0/-30.0，safety failure 与 traffic-control rate 均为 0；与 init-fix 结果基本一致，说明 true unseen 差距不能只归因于 critic baseline advantage。Stage 4 仍为 partial repair，Stage 5/6 继续 Hold / No-Go。

2026-05-29 已执行 M13 Stage 4 critic-only 初始化隔离修复与 seed703 init-fix 复核：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 703 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_hetero_v2_advnorm_vcoef01_initfix20_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 2 --episode-steps 20 --seed 1703 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario default_eval --graph-mode dynamic --critic-graph-mode checkpoint --record-intents --run-id m13_hetero_v2_advnorm_vcoef01_initfix20_default_seed703 --overwrite
```

同口径运行了 `mission_preference_shift seed1703` 与 `unseen_seed_eval seed1803`。结果：`tests/test_models.py` 为 `30 passed in 1.38s`。init-fix Hetero seed703 default/mission/unseen return 为 -5.0/0.0/-30.0，旧 Hetero 为 -52.5/-52.5/-90.0，dynamic control 为 0.0/-2.5/-5.0；traffic-control rate 从旧 Hetero 的约 0.53 降为 0，safety failure 全 0。该修复解决了 critic graph encoder 改变 actor 初始权重的问题，但 true unseen 仍未追上 dynamic。

2026-05-29 已执行 M13 Stage 5 第二 train seed703 复核：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 703 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_hetero_v2_advnorm_vcoef01_confirm20_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 703 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_dynamic_advnorm_vcoef01_confirm20_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed703/checkpoint.pt --episodes 2 --episode-steps 20 --seed 1703 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario default_eval --graph-mode dynamic --critic-graph-mode checkpoint --record-intents --run-id m13_hetero_v2_advnorm_vcoef01_confirm20_default_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed703/checkpoint.pt --episodes 2 --episode-steps 20 --seed 1703 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario default_eval --graph-mode dynamic --critic-graph-mode checkpoint --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-trigger-mode evidence --intent-selection-mode relation_evidence_audit --intent-tiebreak-margin 0.12 --relation-replacement-signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --record-intents --run-id m13_stage5_relation_evidence_filtered_default_seed703 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_relation_replacement_cost.py --baseline runs/m13_hetero_v2_advnorm_vcoef01_confirm20_default_seed703 --candidate filtered_default=runs/m13_stage5_relation_evidence_filtered_default_seed703 --out-dir runs/m13_stage5_filtered_runtime_replacement_cost_default_seed703 --overwrite
```

同口径运行了 `mission_preference_shift seed1703` 与 `unseen_seed_eval seed1803`，并对 dynamic seed703 checkpoint 运行三场景 control eval。本轮未新增代码变更，未重跑单元测试；这是训练/评估复核。结果：dynamic control default/mission/unseen return 为 0.0/-2.5/-5.0，Hetero critic-only 为 -52.5/-52.5/-90.0，filtered router return 不变但 entropy 从 1.019/0.992/1.017 提升到 1.153/1.125/1.106。filtered replacement rows 为 12/11/5，harmful 0、mean delta 0、safety failure 0；runtime suppressor 没有命中，所有 replacement 均为 unknown-prior safe path。Stage 5 仍为 Hold，且 Stage 4 seed702 confirm 不能视为多 seed 稳健 Go。

2026-05-29 已执行 M13 Stage 5 runtime filtered relation-router holdout eval seed 复核：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 2 --episode-steps 20 --seed 1702 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario default_eval --graph-mode dynamic --critic-graph-mode checkpoint --record-intents --run-id m13_hetero_v2_advnorm_vcoef01_confirm20_holdout_default_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 2 --episode-steps 20 --seed 1702 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario default_eval --graph-mode dynamic --critic-graph-mode checkpoint --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-trigger-mode evidence --intent-selection-mode relation_evidence_audit --intent-tiebreak-margin 0.12 --relation-replacement-signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --record-intents --run-id m13_stage5_relation_evidence_filtered_holdout_default_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_relation_replacement_cost.py --baseline runs/m13_hetero_v2_advnorm_vcoef01_confirm20_holdout_default_seed702 --candidate filtered_default=runs/m13_stage5_relation_evidence_filtered_holdout_default_seed702 --out-dir runs/m13_stage5_filtered_runtime_replacement_cost_holdout_default_seed702 --overwrite
```

同口径运行了 `mission_preference_shift seed1702` 与 `unseen_seed_eval seed1802`。本轮未新增代码变更，未重跑单元测试；沿用上一轮 runtime suppressor 的 targeted tests `63 passed`。结果：default/mission baseline 与 filtered return 均为 0.0，runtime 各 suppress 1 次、保留 4 个最终 relation replacements；unseen baseline 与 filtered return 均为 -2.5，suppress 0、保留 7 个最终 replacements。三场景 replacement-cost mean delta 均为 0.0，candidate safety failure 为 0。Stage 5 仍为 Hold，但 holdout closed-loop evaluation-only 小门已通过；Stage 6 仍为 No-Go。

2026-05-29 已执行 M13 Stage 5 runtime filtered relation-router 评估：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/evaluate.py tests/test_evaluate_relation_replacement_safety.py tests/test_relation_filtered_replacement_replay.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_evaluate_relation_replacement_safety.py tests/test_relation_filtered_replacement_replay.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_evaluate_relation_replacement_safety.py tests/test_relation_filtered_replacement_replay.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_single_intervention_audit.py tests/test_relation_replacement_cost_analysis.py tests/test_relation_replacement_context_safety_calibration.py tests/test_relation_replacement_safety_calibration.py tests/test_intent_regularization.py tests/test_evaluate_relation_context_snapshot.py tests/test_models.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 2 --episode-steps 20 --seed 1701 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario default_eval --graph-mode dynamic --critic-graph-mode checkpoint --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-trigger-mode evidence --intent-selection-mode relation_evidence_audit --intent-tiebreak-margin 0.12 --relation-replacement-signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --record-intents --run-id m13_stage5_relation_evidence_filtered_default_seed702 --overwrite
```

同口径运行了 `mission_preference_shift seed1701` 与 `unseen_seed_eval seed1801`，并用 `scripts/analyze_relation_replacement_cost.py` 生成 `runs/m13_stage5_filtered_runtime_replacement_cost_<scenario>_seed702/`。结果：py_compile 通过；targeted tests `6 passed in 1.23s`；扩展 targeted tests `63 passed in 0.90s`。default/mission 闭环各 suppress 1 次已知 unsafe signature，保留 7 个最终 relation replacements；unseen suppress 0、保留 6 个；三场景 replacement-cost mean delta 均为 0.0，candidate safety failure 为 0。Stage 5 仍为 Hold，但 runtime filtered router 小门已通过；Stage 6 仍为 No-Go。

2026-05-29 已执行 M13 Stage 5 filtered replacement replay：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/audit_relation_filtered_replacement_replay.py tests/test_relation_filtered_replacement_replay.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_relation_filtered_replacement_replay.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_single_intervention_audit.py tests/test_relation_replacement_cost_analysis.py tests/test_relation_replacement_context_safety_calibration.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_relation_filtered_replacement_replay.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_single_intervention_audit.py tests/test_relation_replacement_cost_analysis.py tests/test_relation_replacement_context_safety_calibration.py tests/test_relation_replacement_safety_calibration.py tests/test_intent_regularization.py tests/test_evaluate_relation_context_snapshot.py tests/test_models.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_filtered_replacement_replay.py --baseline runs/m13_hetero_v2_advnorm_vcoef01_confirm20_default_seed702 --candidate runs/m13_stage5_relation_evidence_audit_context_default_seed702 --replacement-rows runs/m13_stage5_relation_replacement_cost_context_default_seed702/replacement_rows.csv --signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --out-dir runs/m13_stage5_filtered_replacement_replay_default_seed702 --label default --overwrite
```

同口径运行了 `mission_preference_shift seed1701` 与 `unseen_seed_eval seed1801`。结果：py_compile 通过；targeted tests `16 passed in 0.18s`；扩展 targeted tests `60 passed in 0.88s`。default/mission 各 suppress 1、apply 9、fallback 0、mean delta 0.0；unseen suppress 0、apply 6、fallback 0、mean delta 0.0。Stage 5 仍为 Hold，但 filtered relation intervention 小门已通过；Stage 6 仍为 No-Go。

2026-05-29 已执行 M13 Stage 5 single-intervention local temporal safety calibration：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/calibrate_relation_single_intervention_safety.py tests/test_relation_single_intervention_safety_calibration.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_single_intervention_audit.py tests/test_relation_replacement_context_safety_calibration.py tests/test_relation_replacement_cost_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_single_intervention_audit.py tests/test_relation_replacement_cost_analysis.py tests/test_relation_replacement_context_safety_calibration.py tests/test_relation_replacement_safety_calibration.py tests/test_intent_regularization.py tests/test_evaluate_relation_context_snapshot.py tests/test_models.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/calibrate_relation_single_intervention_safety.py --input default=runs/m13_stage5_single_intervention_default_seed702/single_intervention_rows.csv --input mission=runs/m13_stage5_single_intervention_mission_seed702/single_intervention_rows.csv --input unseen=runs/m13_stage5_single_intervention_unseen_seed702/single_intervention_rows.csv --out-dir runs/m13_stage5_single_intervention_safety_calibration_seed702 --overwrite
```

结果：py_compile 通过；targeted tests `13 passed in 0.17s`；扩展 targeted tests `57 passed in 1.36s`。calibration 共 26 rows，default/mission/unseen 汇总为 harmful caught 2、harmful missed 0、safe suppressed 0、safe kept 24。唯一 unsafe signature 是 step 2 `blue_agent_4` 的 `Deceive/DeployDecoy office_network_subnet_server_host_2 -> Stabilize/Sleep`。该结果只说明 local temporal signature 能在当前小样本中同时抓住 harmful row 并保留 neutral row；Stage 5 仍为 Hold，下一步需 filtered-replacement replay。

2026-05-29 已执行 M13 Stage 5 single-intervention replacement counterfactual audit：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/audit_relation_single_intervention.py tests/test_relation_single_intervention_audit.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_relation_single_intervention_audit.py tests/test_intent_regularization.py tests/test_relation_replacement_cost_analysis.py tests/test_relation_replacement_context_safety_calibration.py tests/test_evaluate_relation_context_snapshot.py tests/test_models.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_single_intervention.py --baseline runs/m13_hetero_v2_advnorm_vcoef01_confirm20_default_seed702 --candidate runs/m13_stage5_relation_evidence_audit_context_default_seed702 --replacement-rows runs/m13_stage5_relation_replacement_cost_context_default_seed702/replacement_rows.csv --out-dir runs/m13_stage5_single_intervention_default_seed702 --label default --overwrite
```

同口径运行了 `mission_preference_shift seed1701` 与 `unseen_seed_eval seed1801`。结果：py_compile 通过；targeted tests `51 passed in 0.83s`。default/mission/unseen clean applied rows 为 10/10/6，`fallback_after_target=0`。default/mission 各 1 个局部 harmful replacement，均为 episode 1 step 2 `blue_agent_4` 的 `Deceive/DeployDecoy -> Stabilize/Sleep`，single-intervention delta -50；unseen 6/6 neutral。Stage 5 仍为 Hold，下一步需 temporal/outcome-aware replacement-safety target 或 local causal learner。

2026-05-29 已执行 M13 Stage 5 context-rich relation-evidence audit 与 replacement-safety calibration：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/evaluate.py src/cage4_eahmarl/training/intent_selection.py scripts/analyze_relation_replacement_cost.py scripts/calibrate_relation_replacement_context_safety.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_intent_regularization.py tests/test_relation_replacement_cost_analysis.py tests/test_relation_replacement_context_safety_calibration.py tests/test_evaluate_relation_context_snapshot.py tests/test_models.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 2 --episode-steps 20 --seed 1701 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario default_eval --graph-mode dynamic --critic-graph-mode checkpoint --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-trigger-mode evidence --intent-selection-mode relation_evidence_audit --intent-tiebreak-margin 0.12 --record-intents --run-id m13_stage5_relation_evidence_audit_context_default_seed702 --overwrite
```

同口径运行了 `mission_preference_shift seed1701` 与 `unseen_seed_eval seed1801`，随后刷新 `runs/m13_stage5_relation_replacement_cost_context_<scenario>_seed702/` 并运行 `runs/m13_stage5_relation_replacement_context_safety_calibration_context_seed702/`。结果：py_compile 通过；targeted tests `47 passed in 0.84s`。default/mission/unseen replacement rows 为 10/10/6；context calibration default/mission harmful caught 5/5，但 safe suppressed 5/5，unseen safe suppressed 6/6。新增 attribution confidence 显示 default/mission harmful rows 全部来自 multi-replacement cost episode；后续已用 single-intervention replacement counterfactual 继续复核。

2026-05-29 已执行 M13 Stage 5 state/relation context snapshot logging smoke：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/evaluate.py scripts/analyze_relation_replacement_cost.py scripts/calibrate_relation_replacement_context_safety.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_relation_replacement_cost_analysis.py tests/test_relation_replacement_context_safety_calibration.py tests/test_relation_replacement_safety_calibration.py tests/test_intent_regularization.py tests/test_models.py tests/test_evaluate_relation_context_snapshot.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 1 --episode-steps 5 --seed 1701 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario default_eval --graph-mode dynamic --critic-graph-mode checkpoint --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-trigger-mode evidence --intent-selection-mode relation_evidence --intent-tiebreak-margin 0.12 --record-intents --run-id m13_stage5_relation_context_snapshot_smoke_seed702 --overwrite
```

结果：py_compile 通过；targeted tests `49 passed in 1.38s`。smoke eval 产出 `runs/m13_stage5_relation_context_snapshot_smoke_seed702/`，return 0.0、safety failure 0、intent tiebreak rate 0；`action_selection.jsonl` 20/20 rows 写出非空 `relation_context_snapshot`。该结果只证明日志入口和 target 字段可用；Stage 5 仍为 Hold，需重跑三场景 relation-router audit 后再校准。

2026-05-29 已执行 M13 Stage 5 context-signature replacement-safety calibration：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py scripts/evaluate.py scripts/analyze_relation_replacement_cost.py scripts/calibrate_relation_replacement_safety.py scripts/calibrate_relation_replacement_context_safety.py src/cage4_eahmarl/training/intent_selection.py src/cage4_eahmarl/training/relation_intent_gate.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_relation_replacement_context_safety_calibration.py tests/test_relation_replacement_safety_calibration.py tests/test_relation_replacement_cost_analysis.py tests/test_intent_regularization.py tests/test_models.py tests/test_offpolicy_value_diagnostic.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/calibrate_relation_replacement_context_safety.py --target default=runs/m13_stage5_relation_replacement_cost_default_seed702/replacement_safety_targets.csv --target mission=runs/m13_stage5_relation_replacement_cost_mission_seed702/replacement_safety_targets.csv --target unseen=runs/m13_stage5_relation_replacement_cost_unseen_seed702/replacement_safety_targets.csv --out-dir runs/m13_stage5_relation_replacement_context_safety_calibration_seed702 --overwrite
```

结果：py_compile 通过；targeted tests `62 passed in 1.37s`。context-signature scorer 加入 relation/gate/intent/action context 后仍未通过：default 漏掉 6/11 harmful rows，mission 抑制 7/9 safe rows，unseen 20/20 neutral rows 被误抑制。Stage 5 仍为 Hold，下一步应补充 state/relation context 后再校准。

2026-05-29 已执行 M13 Stage 5 transition-level replacement-safety calibration：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py scripts/evaluate.py scripts/analyze_relation_replacement_cost.py scripts/calibrate_relation_replacement_safety.py src/cage4_eahmarl/training/intent_selection.py src/cage4_eahmarl/training/relation_intent_gate.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_relation_replacement_safety_calibration.py tests/test_relation_replacement_cost_analysis.py tests/test_intent_regularization.py tests/test_models.py tests/test_offpolicy_value_diagnostic.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/calibrate_relation_replacement_safety.py --target default=runs/m13_stage5_relation_replacement_cost_default_seed702/replacement_safety_targets.csv --target mission=runs/m13_stage5_relation_replacement_cost_mission_seed702/replacement_safety_targets.csv --target unseen=runs/m13_stage5_relation_replacement_cost_unseen_seed702/replacement_safety_targets.csv --out-dir runs/m13_stage5_relation_replacement_safety_calibration_seed702 --overwrite
```

结果：py_compile 通过；targeted tests `59 passed in 0.82s`。calibration 显示 transition-only scorer 抓住 default/mission harmful rows，但 over-suppress 所有 safe/neutral holdout rows，true unseen accuracy 为 0；Stage 5 仍为 Hold，下一步应做 context-aware replacement-safety scorer。

2026-05-29 已执行 M13 Stage 5 replacement-safety target builder 刷新：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py scripts/evaluate.py scripts/analyze_relation_replacement_cost.py src/cage4_eahmarl/training/intent_selection.py src/cage4_eahmarl/training/relation_intent_gate.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_relation_replacement_cost_analysis.py tests/test_intent_regularization.py tests/test_models.py tests/test_offpolicy_value_diagnostic.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_relation_replacement_cost.py --baseline runs/m13_hetero_v2_advnorm_vcoef01_confirm20_default_seed702 --candidate v1=runs/m13_stage5_relation_evidence_router_default_seed702 --candidate v2=runs/m13_stage5_relation_evidence_router_v2_default_seed702 --out-dir runs/m13_stage5_relation_replacement_cost_default_seed702 --overwrite
```

同口径刷新了 `mission_preference_shift` 与 `unseen_seed_eval` 两个 replacement-cost 输出目录。结果：py_compile 通过；targeted tests `56 passed in 1.35s`。三个输出目录均新增 `replacement_safety_targets.csv` 与 `replacement_transition_summary.csv`，用于后续 learned replacement-cost / replacement-safety 目标。default/mission 中坏 transition 被标为 cost-positive，true unseen 同类 transition 暂为 neutral；Stage 5 仍为 Hold，Stage 6 selective actor integration 仍为 No-Go。

2026-05-29 已执行 M13 Stage 5 relation-evidence selection-router 诊断：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_relation_replacement_cost.py
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/evaluate.py src/cage4_eahmarl/training/intent_selection.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_relation_replacement_cost_analysis.py tests/test_intent_regularization.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_intent_regularization.py tests/test_models.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 2 --episode-steps 20 --seed 1701 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario default_eval --graph-mode dynamic --critic-graph-mode checkpoint --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-trigger-mode evidence --intent-selection-mode relation_evidence --intent-tiebreak-margin 0.12 --record-intents --run-id m13_stage5_relation_evidence_router_v2_default_seed702 --overwrite
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_relation_replacement_cost.py --baseline runs/m13_hetero_v2_advnorm_vcoef01_confirm20_default_seed702 --candidate v1=runs/m13_stage5_relation_evidence_router_default_seed702 --candidate v2=runs/m13_stage5_relation_evidence_router_v2_default_seed702 --out-dir runs/m13_stage5_relation_replacement_cost_default_seed702 --overwrite
```

同口径还运行了 `mission_preference_shift seed1701` 与 `unseen_seed_eval seed1801`，并保留 v1/v2 两组 audit。结果：py_compile 通过；replacement-cost targeted tests `12 passed in 0.76s`；最终 targeted tests `53 passed in 0.83s`。v1 relation-evidence router 在 default/mission/unseen 的 tiebreak rate 为 0.116/0.089/0.105，safety failure 0，但 default/mission return 降到 -25.0；v2 加入正向 evidence 与 action-score 过滤后 return/safety 回到 0.0/0.0/-2.5 和 safety 0，但 tiebreak rate 为 0.0/0.0/0.0。Replacement-cost audit 显示 default/mission 的 v1 harmful replacement rows 为 11/9，top bad pattern 为 `ControlTraffic->Stabilize` 和 `Deceive->Stabilize`。Stage 5 仍为 Hold；Stage 6 selective actor integration 仍为 No-Go。

2026-05-29 已执行 M13 Stage 5 evidence-conditioned relation gate 诊断与最终回归：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py scripts/evaluate.py src/cage4_eahmarl/training/relation_intent_gate.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py tests/test_offpolicy_value_diagnostic.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-trigger-mode evidence --record-intents --run-id m13_stage5_evidence_gate_coef005_pilot_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-trigger-mode evidence --record-intents --run-id m13_stage5_evidence_gate_coef005_confirm20_seed702 --overwrite
```

结果：py_compile 通过；targeted tests `43 passed in 1.36s`。新增 `--relation-intent-gate-trigger-mode {metadata,evidence}`、checkpoint/config 恢复与 action-selection 日志字段。`evidence` 模式不再把静态 `comms_policy_blocked_mean` 当作动态 evidence，只让 host alert、subnet blocked state、currently blocked traffic 等信号触发正向 relation bias。10-update pilot 中 gate active 降到 default/mission/unseen 58/56/50，return 为 0.0/0.0/-2.5，safety failure 0，selected intent entropy 为 1.550/1.557/1.555，collapse count 3/3/3；但 20-update confirm 又退回 entropy 1.259/1.296/1.259，collapse count 4/4/4。Stage 5 仍为 Hold；Stage 6 selective actor integration 仍为 No-Go。

2026-05-29 已执行 M13 Stage 5 confirm 与 margin-gated router 诊断：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py scripts/evaluate.py src/cage4_eahmarl/training/relation_intent_gate.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py tests/test_offpolicy_value_diagnostic.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --record-intents --run-id m13_stage5_gate_dynamic_actor_coef005_confirm20_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.025 --record-intents --run-id m13_stage5_gate_dynamic_actor_coef0025_confirm20_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-margin 0.02 --record-intents --run-id m13_stage5_margin_gate_coef005_m002_pilot_seed702 --overwrite
```

结果：py_compile 通过；targeted tests `41 passed in 0.85s`。`coef=0.05/0.025` 的 20-update confirm 均保持 default/mission/unseen return 0.0/0.0/-2.5、safety failure 0，但 selected intent entropy 均退化到 1.259/1.296/1.259，collapse count 4/4/4，Stage 5 confirm 未通过。新增 `--relation-intent-gate-margin`、checkpoint/config 恢复与 action-selection 日志字段；`margin=0.12` 未触发 suppression，`margin=0.02` 将 gate active 降到约 113-114/190、suppressed 约 76-77/190，但 selected intent/action 分布不变。Stage 6 仍为 No-Go。

2026-05-29 已执行 M13 Stage 5 relation-gated intent router 测试、targeted audit 与小训练 pilot：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py scripts/evaluate.py src/cage4_eahmarl/training/relation_intent_gate.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py tests/test_offpolicy_value_diagnostic.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 1 --rollout-steps 2 --episode-steps 5 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.1 --record-intents --run-id m13_stage5_gate_dynamic_actor_train_smoke_seed702 --overwrite
```

结果：py_compile 通过；targeted tests `40 passed in 0.87s`；train smoke 完成，`relation_intent_gate_coef=0.1`、`loss_base=1.785`，证明 rollout 和 PPO update 可使用同一份 stored gate bias。随后 pure gate audit 保持 actor `dynamic`、gate metadata `hetero_entity_v2`，default/mission/unseen 共 270 paired rows，产生 19 个 intent/action changes、48 行 unsafe suppressions、BlockTrafficZone 0，return/safety 不退化。10-update pilot 中 `coef=0.1` 判定 Hold；`coef=0.05` default/mission/unseen return 为 0.0/0.0/-2.5，safety failure 0，selected intent entropy 为 1.561/1.511/1.561，collapse count 3/3/3，判定 Stage 5 Go-to-confirm。

2026-05-29 已执行 M13 Stage 4 confirm20 paired run：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_hetero_v2_advnorm_vcoef01_confirm20_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_dynamic_advnorm_vcoef01_confirm20_seed702 --overwrite
```

随后两个 checkpoint 均运行 default_eval、mission_preference_shift、unseen_seed_eval，每个场景 2 episodes x 20 steps。结果：Hetero v2 confirm20 default/mission/unseen return 为 0.0/0.0/-2.5，同口径 dynamic control 为 -2.5/-17.5/-30.0；两组 safety failure 均为 0。Hetero selected intent entropy 为 1.398/1.398/1.332，dynamic 为 1.609/1.630/1.609；traffic-control rate 约 0.2。Stage 4 判定为 confirm Go，但 Hetero `loss_base_max=618.005` 高于 dynamic `208.931`，因此只允许进入 Stage 5 relation-gated intent 设计，不允许 Stage 6 selective actor integration。

2026-05-29 已执行 M13 Stage 4 critic-only Hetero v2 工程 smoke：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile src/cage4_eahmarl/models/hierarchical_policy.py scripts/train.py scripts/evaluate.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 1 --rollout-steps 2 --episode-steps 5 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --record-intents --run-id m13_hetero_v2_critic_only_smoke_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_critic_only_smoke_seed702/checkpoint.pt --episodes 1 --episode-steps 5 --seed 1701 --preference-mode history_soft --eval-scenario default_eval --graph-mode dynamic --critic-graph-mode checkpoint --record-intents --run-id m13_hetero_v2_critic_only_smoke_eval_seed702 --overwrite
```

结果：py_compile 通过；targeted tests `30 passed in 1.38s`；train smoke 完成并生成 checkpoint，metadata 为 `graph_mode=dynamic`、`critic_graph_mode=hetero_entity_v2`、`critic_graph_encoder=simple`，state dict 包含 `critic_graph_encoder.*`；eval smoke 完成，`mean_invalid_action_rate=0.0`、`mean_mission_critical_block_rate=0.0`、`mean_preference_block_violation_rate=0.0`、`mean_traffic_control_action_rate=0.0`。该测试只验证 Stage 4 接口和安全日志链路，不代表 10-20 updates pilot 已通过。

2026-05-29 已执行 M13 Stage 4 auxiliary risk head 工程测试与 pilot：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile src/cage4_eahmarl/models/hierarchical_policy.py scripts/train.py scripts/evaluate.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-risk-aux-coef 1.0 --record-intents --run-id m13_hetero_v2_critic_aux_pilot_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-risk-aux-coef 0.1 --record-intents --run-id m13_hetero_v2_critic_aux01_pilot_seed702 --overwrite
```

结果：targeted tests `32 passed in 0.83s`；两个 aux checkpoint 均完成 default_eval、mission_preference_shift、unseen_seed_eval 短评估。Aux loss 非零，但 return 不改善，selected intent entropy 仍低于 dynamic control，且 `loss_base_max` 反弹到 2475.943；Stage 4 auxiliary risk head 判定 No-Go。

2026-05-29 已执行 M13 Stage 4 frozen-actor/off-policy value diagnostic：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/diagnose_critic_value_offpolicy.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_offpolicy_value_diagnostic.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/diagnose_critic_value_offpolicy.py --behavior-checkpoint runs/m13_dynamic_critic_control_pilot_seed702/checkpoint.pt --candidate dynamic=runs/m13_dynamic_critic_control_pilot_seed702/checkpoint.pt --candidate hetero_no_aux=runs/m13_hetero_v2_critic_only_pilot_seed702/checkpoint.pt --candidate hetero_aux1=runs/m13_hetero_v2_critic_aux_pilot_seed702/checkpoint.pt --candidate hetero_aux01=runs/m13_hetero_v2_critic_aux01_pilot_seed702/checkpoint.pt --scenario-seed default_eval=1701 --scenario-seed mission_preference_shift=1701 --scenario-seed unseen_seed_eval=1801 --episodes 2 --episode-steps 20 --preference-mode history_soft --run-id m13_hetero_v2_value_offpolicy_diag_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/diagnose_critic_value_offpolicy.py --behavior-checkpoint runs/m13_hetero_v2_critic_only_pilot_seed702/checkpoint.pt --candidate dynamic=runs/m13_dynamic_critic_control_pilot_seed702/checkpoint.pt --candidate hetero_no_aux=runs/m13_hetero_v2_critic_only_pilot_seed702/checkpoint.pt --candidate hetero_aux1=runs/m13_hetero_v2_critic_aux_pilot_seed702/checkpoint.pt --candidate hetero_aux01=runs/m13_hetero_v2_critic_aux01_pilot_seed702/checkpoint.pt --scenario-seed default_eval=1701 --scenario-seed mission_preference_shift=1701 --scenario-seed unseen_seed_eval=1801 --episodes 2 --episode-steps 20 --preference-mode history_soft --run-id m13_hetero_v2_value_offpolicy_diag_hetero_behavior_seed702 --overwrite
```

结果：`tests/test_offpolicy_value_diagnostic.py` 为 `4 passed`。dynamic behavior 分布下 dynamic critic overall RMSE 为 3.232，hetero no-aux/aux1/aux0.1 为 3.302/3.319/3.318；hetero behavior 分布下 dynamic RMSE 为 3.520，hetero 为 3.607/3.627/3.626。Hetero critic 在部分场景 MAE 小幅更低，但 correlation/explained variance 接近 0 或为负，因此 off-policy value diagnostic 判定 No-Go。

2026-05-29 已执行 M13 Stage 4 advantage-normalized value pilot：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py scripts/evaluate.py scripts/diagnose_critic_value_offpolicy.py src/cage4_eahmarl/models/hierarchical_policy.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py tests/test_offpolicy_value_diagnostic.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_hetero_v2_advnorm_vcoef01_pilot_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_dynamic_advnorm_vcoef01_control_seed702 --overwrite
```

随后对两个 checkpoint 分别运行 default_eval、mission_preference_shift、unseen_seed_eval，每个场景 2 episodes x 20 steps，并补充新 checkpoint 的 off-policy value diagnostic。结果：Hetero v2 advnorm/vcoef0.1 default/mission/unseen return 为 0.0/0.0/-2.5，同口径 dynamic control 为 0.0/0.0/-27.5；两组 safety failure 均为 0。Hetero selected intent entropy 为 1.561，低于 dynamic control 的 1.71+，但明显高于此前 no-aux 的约 0.98-1.01；traffic-control rate 为 0.126/0.158/0.126，低于 dynamic control 的 0.2。当时判定为 Stage 4 Go-to-confirm，不直接进入 Stage 5；后续 confirm20 已完成复核。

2026-05-29 已执行 M13 Stage 4 critic-only seed702 10-update pilot 与 dynamic control：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --record-intents --run-id m13_hetero_v2_critic_only_pilot_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --record-intents --run-id m13_dynamic_critic_control_pilot_seed702 --overwrite
```

随后对两个 checkpoint 分别运行 default_eval、mission_preference_shift、unseen_seed_eval，每个场景 2 episodes x 20 steps。结果：critic-only `loss_base_mean/max=72.37/390.13`，dynamic control `478.65/2129.66`；两者 safety failure 均为 0。critic-only default/mission/unseen return 为 -2.5/-2.5/-30.0，dynamic control 为 0.0/0.0/-27.5；critic-only selected intent entropy 约 0.98-1.01，dynamic control 约 1.71-1.74。Stage 4 判定为 Hold / partial Go，不进入 Stage 5。

2026-05-29 已执行 M13 Hetero Graph v2 schema 与 counterfactual relation audit smoke：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile src/cage4_eahmarl/envs/graph_builder.py src/cage4_eahmarl/envs/hetero_risk.py scripts/audit_hetero_relation_counterfactual.py scripts/train.py scripts/evaluate.py
PYTHONPATH=src /home/waylandlee/miniconda3/envs/cc4/bin/pytest -q tests/test_graph_builder.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_hetero_relation_counterfactual.py --checkpoint runs/m9_hetero_final_gate_train_graph_hmarl_graph_hmarl_hetero_entity_simple_seed702/checkpoint.pt --episodes 1 --episode-steps 2 --seed 1701 --eval-scenario default_eval --preference-mode history_soft --run-id m13_hetero_v2_counterfactual_smoke_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_hetero_relation_counterfactual.py --checkpoint runs/m9_hetero_final_gate_train_graph_hmarl_graph_hmarl_hetero_entity_simple_seed702/checkpoint.pt --episodes 1 --episode-steps 2 --seed 1701 --eval-scenario mission_preference_shift --preference-mode history_soft --run-id m13_hetero_v2_counterfactual_mission_shift_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_hetero_relation_counterfactual.py --checkpoint runs/m9_hetero_final_gate_train_graph_hmarl_graph_hmarl_hetero_entity_simple_seed702/checkpoint.pt --episodes 1 --episode-steps 2 --seed 1801 --eval-scenario unseen_seed_eval --preference-mode history_soft --run-id m13_hetero_v2_counterfactual_unseen_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/pytest -q tests
```

结果：py_compile 通过；targeted graph tests `8 passed in 0.09s`；三次 counterfactual audit 输出 `runs/m13_hetero_v2_counterfactual_smoke_seed702/`、`runs/m13_hetero_v2_counterfactual_mission_shift_seed702/`、`runs/m13_hetero_v2_counterfactual_unseen_seed702/`，均包含 `config.json`、`counterfactual_audit.jsonl`、`counterfactual_summary.csv` 和 `summary.md`，且 JSONL rows 写入 `relation_explanations`。三场景合计 90 records；聚合后 `subnet_only` action_changed_rate 0.400，`no_host/no_agent/no_mission` action_changed_rate 均为 0.200，`no_traffic` 暂未触发 action/intent 变化。全量测试 `134 passed, 13 warnings in 5.61s`；警告为 Matplotlib/PyParsing deprecation，不影响 smoke 结论。

2026-05-29 已执行 M13 Hetero Graph v2 targeted action-change gate：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_hetero_relation_counterfactual_analysis.py tests/test_graph_builder.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_hetero_relation_counterfactual.py --checkpoint runs/m9_hetero_final_gate_train_graph_hmarl_graph_hmarl_hetero_entity_simple_seed702/checkpoint.pt --episodes 2 --episode-steps 10 --seed 1701 --run-id m13_hetero_v2_counterfactual_default_targeted_seed702 --eval-scenario default_eval --preference-mode history_soft --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_hetero_relation_counterfactual.py --checkpoint runs/m9_hetero_final_gate_train_graph_hmarl_graph_hmarl_hetero_entity_simple_seed702/checkpoint.pt --episodes 2 --episode-steps 10 --seed 1701 --run-id m13_hetero_v2_counterfactual_mission_shift_targeted_seed702 --eval-scenario mission_preference_shift --preference-mode history_soft --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_hetero_relation_counterfactual.py --checkpoint runs/m9_hetero_final_gate_train_graph_hmarl_graph_hmarl_hetero_entity_simple_seed702/checkpoint.pt --episodes 2 --episode-steps 10 --seed 1801 --run-id m13_hetero_v2_counterfactual_unseen_targeted_seed702 --eval-scenario unseen_seed_eval --preference-mode history_soft --overwrite
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_hetero_relation_counterfactual.py runs/m13_hetero_v2_counterfactual_default_targeted_seed702/counterfactual_audit.jsonl runs/m13_hetero_v2_counterfactual_mission_shift_targeted_seed702/counterfactual_audit.jsonl runs/m13_hetero_v2_counterfactual_unseen_targeted_seed702/counterfactual_audit.jsonl --out-dir runs/m13_hetero_v2_action_change_audit_targeted --overwrite
```

结果：targeted tests `10 passed in 0.16s`；三次 targeted audit 各输出 540 records，合计 1620 records；action-change analyzer 输出 `runs/m13_hetero_v2_action_change_audit_targeted/`。关键 gate 指标为 changed rows 210、top explanation support 154、structural support 56、missing support 0、dangerous masked traffic action 0。判定为 Stage 4 critic-only design gate Go；actor 仍未放权。

2026-05-29 已执行 M12 Relation-action Credit 工程入口、正式 pilot、聚合诊断与全量测试：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_preferences.py tests/test_m7_experiments.py
python3 -m py_compile src/cage4_eahmarl/envs/preferences.py scripts/train.py scripts/evaluate.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m12_relation_action_credit_pilot.json --dry-run --no-skip-existing
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m12_relation_action_credit_pilot.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m12_relation_action_credit_pilot --runs-dir runs --output-dir runs/m12_relation_action_credit_pilot_aggregate
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_action_selection.py --tag m12_relation_action_credit_pilot --runs-dir runs --output-dir runs/m12_relation_action_credit_pilot_diagnostics
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests
```

结果：targeted tests `74 passed`；py_compile 通过；dry-run 展开 24 条命令；正式 pilot 聚合 `rows=24`、`train_rows=6`、`eval_rows=18`、`statistics_rows=9`、`failure_rows=12`；action-selection diagnostics 已生成。全量测试 `131 passed, 13 warnings in 5.75s`，警告仍为 Gym/Matplotlib/PyParsing，不影响验收。算法判定为 `relation_action_credit` No-Go：训练期 preference penalty 信号增强，但 evaluation return、tiebreak overuse、mission-critical block / mediator intervention 没有改善。

2026-05-29 已执行 M11 Hetero relation-safe encoder 工程入口、正式 pilot、聚合诊断与全量测试：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py tests/test_m7_experiments.py
python3 -m py_compile src/cage4_eahmarl/models/graph_encoders.py src/cage4_eahmarl/models/hierarchical_policy.py scripts/train.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m11_hetero_relation_safe_pilot.json --dry-run --no-skip-existing
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m11_hetero_relation_safe_pilot.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m11_hetero_relation_safe_pilot --runs-dir runs --output-dir runs/m11_hetero_relation_safe_pilot_aggregate
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_action_selection.py --tag m11_hetero_relation_safe_pilot --runs-dir runs --output-dir runs/m11_hetero_relation_safe_pilot_diagnostics
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests
```

结果：targeted tests `73 passed`；dry-run 展开 24 条命令；正式 pilot 聚合 `rows=24`、`train_rows=6`、`eval_rows=18`、`statistics_rows=9`、`failure_rows=12`；action-selection diagnostics 已生成。全量测试 `128 passed, 13 warnings in 5.65s`，警告仍为 Matplotlib/PyParsing deprecation，不影响验收。算法判定为 `relation_safe` No-Go：它与原 relation 指标基本等价，没有降低 tiebreak overuse 或 seed702 mission-critical block / mediator intervention。

2026-05-29 已执行 M10 Topology-aware Responsibility Router v2 工程入口、正式 pilot、聚合诊断与全量测试：

```bash
PYTHONPATH=src python3 scripts/run_m7_batch.py --config configs/m10_topology_router_v2_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m10_topology_router_v2_pilot.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m10_topology_router_v2_pilot --runs-dir runs --output-dir runs/m10_topology_router_v2_pilot_aggregate
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_action_selection.py --tag m10_topology_router_v2_pilot --runs-dir runs --output-dir runs/m10_topology_router_v2_pilot_diagnostics
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests
```

结果：dry-run 展开 27 条命令，包含 argmax、fixed tie-break、旧 LRR、topology router alpha0.25/0.5 + weak prior，以及 sleep/rule baseline。正式 pilot 完成并聚合：`rows=27`、`train_rows=5`、`eval_rows=20`、`baseline_rows=2`、`statistics_rows=22`、`failure_rows=0`。action-selection diagnostics 生成 `runs/m10_topology_router_v2_pilot_diagnostics/`。全量测试 `125 passed, 13 warnings in 5.72s`，警告仍为 Matplotlib/PyParsing deprecation，不影响验收。算法判定为 Router v2 No-Go：topology router 未超过 argmax/fixed/old LRR，alpha0.5 虽降低 collapse 但引入约 0.391 selected traffic-control rate。

2026-05-29 已执行 M9 hetero graph 诊断、relation-aware encoder 和 final gate 相关测试与运行：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_graph_builder.py tests/test_models.py tests/test_m7_experiments.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_hetero_graph_ablation.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m9_hetero_graph_ablation --runs-dir runs --output-dir runs/m9_hetero_graph_ablation_aggregate
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_action_selection.py --tag m9_hetero_graph_ablation --runs-dir runs --output-dir runs/m9_hetero_graph_ablation_diagnostics
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_hetero_relation_pilot.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m9_hetero_relation_pilot --runs-dir runs --output-dir runs/m9_hetero_relation_pilot_aggregate
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_action_selection.py --tag m9_hetero_relation_pilot --runs-dir runs --output-dir runs/m9_hetero_relation_pilot_diagnostics
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_hetero_final_gate.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_hetero_final_gate.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m9_hetero_final_gate --runs-dir runs --output-dir runs/m9_hetero_final_gate_aggregate
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_action_selection.py --tag m9_hetero_final_gate --runs-dir runs --output-dir runs/m9_hetero_final_gate_diagnostics
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests
```

结果：targeted tests 已覆盖 `hetero_host_subnet` / agent / mission graph modes 和 relation encoder；`m9_hetero_graph_ablation` 完成 50 runs，`failure_rows=0`；`m9_hetero_relation_pilot` 完成 32 runs，`failure_rows=11`；`m9_hetero_final_gate` dry-run 展开 24 条命令，真实运行 24 runs completed，`failure_rows=6`；action-selection diagnostics 均已生成。最终全量测试为 `122 passed, 13 warnings in 5.55s`，警告仍为 Matplotlib/PyParsing deprecation，不影响验收。

2026-05-29 已执行 M9 LRR 最小实现相关 targeted tests：

```bash
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py tests/test_m7_experiments.py tests/test_intent_regularization.py
```

结果：`67 passed in 4.28s`。该验证覆盖 ResponsibilityRouter 对 logits 的影响、train/eval CLI router 字段、`configs/m9_lrr_seed703_pilot.json` 命令展开、评估默认从 checkpoint 恢复 router 配置，以及既有 deterministic tie-break/intent regularization 测试。

随后执行全量测试：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests
```

结果：`112 passed, 13 warnings in 5.70s`。警告仍为 Matplotlib/PyParsing deprecation，不影响验收。

同日已做 M9 LRR quick smoke：

```bash
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_lrr_seed703_pilot.json --dry-run --no-skip-existing
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_lrr_seed703_pilot.json --limit 3 --overwrite --no-skip-existing --stop-on-failure
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m9_lrr_seed703_pilot --runs-dir runs --output-dir runs/m9_lrr_seed703_pilot_quick_aggregate
```

结果：dry-run 展开 17 条命令；quick smoke 完成 3 train + 3 eval，聚合 `rows=6`、`train_rows=3`、`eval_rows=3`、`failure_rows=0`。该运行只验证接口闭环，不作为 LRR Go/No-Go。

随后完成 M9 LRR 正式 pilot、LRR prior 诊断、hetero graph prototype 与 confirm：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_lrr_seed703_pilot.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m9_lrr_seed703_pilot --runs-dir runs --output-dir runs/m9_lrr_seed703_pilot_aggregate
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_lrr_prior_diagnostic.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m9_lrr_prior_diagnostic --runs-dir runs --output-dir runs/m9_lrr_prior_diagnostic_aggregate
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_hetero_graph_prototype.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m9_hetero_graph_prototype --runs-dir runs --output-dir runs/m9_hetero_graph_prototype_aggregate
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_hetero_graph_confirm.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m9_hetero_graph_confirm --runs-dir runs --output-dir runs/m9_hetero_graph_confirm_aggregate
```

结果：LRR pilot `rows=17`、`failure_rows=0`，判定 LRR No-Go；LRR prior diagnostic `rows=10`、`failure_rows=0`，仍 No-Go；hetero prototype `rows=8`、`failure_rows=0`，进入 confirm；hetero confirm `rows=36`、`eval_rows=32`、`gaps=24`、`statistics_rows=8`、`failure_rows=0`，判定为结构候选但暂不替代 dynamic 主线。

M9 hetero confirm 前执行 targeted dry-run 与测试：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_hetero_graph_confirm.json --dry-run --no-skip-existing
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_graph_builder.py tests/test_m7_experiments.py
```

结果：dry-run 展开 36 条命令，true unseen seed offset 正确映射为 1801/1802；targeted tests `53 passed in 2.83s`。

M9 hetero confirm 后一次全量测试：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests
```

结果：`116 passed, 13 warnings in 5.63s`。警告仍为 Matplotlib/PyParsing deprecation，不影响验收。

2026-05-28 已执行阶段 0-6 完成度审计相关验证：

```bash
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_m7_experiments.py
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests
```

结果：`tests/test_m7_experiments.py` 为 `47 passed in 3.47s`；全量测试为 `110 passed, 13 warnings in 7.62s`。警告均来自 Matplotlib/PyParsing deprecation，不影响当前验收。该验证覆盖 M8 配置解析、true unseen seed offset、GAT qualification、M8 main final/reduced/compact/paper table confirm 配置约束、statistics/failure-case 聚合规则，以及底层环境、动作目录、entity interface、graph builder、模型、mediator、logger、preference/intent regularization 等模块。

同日对 M8 关键 tags 的 run status 与聚合产物做了只读核对：

| Tag | Run status | 关键聚合产物 |
| --- | --- | --- |
| `m8_targeted_graph_tradeoff` | 126/126 completed | `statistics=15`、`gaps=81`、`failure=12` |
| `m8_tiebreak_sensitivity` | 52/52 completed | `statistics=16`、`gaps=36`、`failure=12` |
| `m8_shared_head_collapse` | 60/60 completed | `statistics=6`、`gaps=36`、`failure=27` |
| `m8_gat_qualification` | 36/36 completed | `statistics=8`、`gaps=24`、`failure=16` |
| `m8_main_final_reduced` | 62/62 completed | `statistics=15`、`gaps=32`、`failure=24` |
| `m8_main_v2_compact_core` | 159/159 completed | `statistics=18`、`gaps=90`、`failure=63` |
| `m8_paper_table_confirm` | 48/48 completed | `statistics=8`、`gaps=24`、`failure=6` |

阶段 0-6 审计结论记录在 `docs/00_project_management/phase_0_6_completion_audit.md`。

2026-05-27 已执行：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 pytest -q tests
```

结果：当时为 `94 passed`。非阻塞警告来自 CAGE4 依赖中的 Gym 维护状态提示和 Matplotlib cache 目录提示。

M7 集成验收：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_pre_experiment.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_pre_experiment.json --limit 1
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7
```

结果：dry-run 展开 54 条命令；limit 1 完成 MAPPO 最小训练与 default_eval；聚合输出 `runs/m7_aggregate`。

M7-Preflight pilot 验收：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_pilot.json --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_pilot
```

结果：dry-run 展开 9 条命令；pilot 完成 3 个训练 run 与 6 个评估 run；聚合输出 `runs/m7_pilot_aggregate`；训练 run 未混入 `m7_pilot_results.csv`；`m7_pilot_generalization_gap.csv` 包含 `mappo`、`hmarl`、`graph_hmarl` 三行。

M7-Preflight-2 preference pilot 验收：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_preference_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_preference_pilot.json --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_preference_pilot
```

结果：dry-run 展开 35 条命令；真实运行完成 5 个训练 run 与 30 个 evaluation run；聚合输出 `runs/m7_preference_pilot_aggregate`；`m7_preference_pilot_generalization_gap.csv` 包含 15 行 paired gap；所有 evaluation invalid action rate 为 0.0；未发现 failed/running run status。

M7-Preflight-3 scoring pilot 验收：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_scoring_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_scoring_pilot.json --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_scoring_pilot
```

结果：dry-run 展开 14 条命令；真实运行完成 2 个训练 run 与 12 个 evaluation run；聚合输出 `runs/m7_scoring_pilot_aggregate`；`m7_scoring_pilot_generalization_gap.csv` 包含 6 行 paired gap；所有 evaluation invalid action rate 为 0.0；最终 mediator intervention rate、mission critical block rate 和 mediator changed traffic rate 均为 0.0；未发现 failed/running run status。

M7-Preflight-4 action-selection pilot 验收：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_action_selection_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_action_selection_pilot.json --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_action_selection_pilot
```

结果：dry-run 展开 21 条命令；真实运行完成 3 个训练 run 与 18 个 evaluation run；聚合输出 `runs/m7_action_selection_pilot_aggregate`；`m7_action_selection_pilot_generalization_gap.csv` 包含 9 行 paired gap；3 个 checkpoint 均存在；所有 evaluation invalid action rate、mediator intervention rate 和 mission critical block rate 为 0.0；`history_current` mean return 为 -75.0，hard/soft 两个 action-selection 变体 mean return 为 -98.3333，说明当前 hard guard 与 soft penalty 仍需继续优化。

M7-Preflight-5 top-k mediator pilot 验收：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_topk_mediator_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_topk_mediator_pilot.json --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_topk_mediator_pilot
```

结果：dry-run 展开 21 条命令；真实运行完成 3 个训练 run 与 18 个 evaluation run；聚合输出 `runs/m7_topk_mediator_pilot_aggregate`；`m7_topk_mediator_pilot_generalization_gap.csv` 包含 9 行 paired gap；3 个 checkpoint 均存在；21 个 run_status 全部为 `completed`；所有 evaluation invalid action rate、mediator intervention rate 和 mission critical block rate 为 0.0；`topk_mediator_replacement_rate=0.0`，本阶段结论为 No-Go。

M7-Preflight-6 action preference loss pilot 验收：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 pytest -q tests
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_action_preference_loss_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_action_preference_loss_pilot.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_action_preference_loss_pilot
```

结果：dry-run 展开 28 条命令；真实运行完成 4 个训练 run 与 24 个 evaluation run；聚合输出 `runs/m7_action_preference_loss_pilot_aggregate`；`m7_action_preference_loss_pilot_generalization_gap.csv` 包含 12 行 paired gap；4 个 checkpoint 均存在；28 个正式 run_status 全部为 `completed`；所有 evaluation invalid action rate、mediator intervention rate 和 mission critical block rate 为 0.0；`preference_loss` 平均 return 为 -98.3333，训练期 `loss_pref=0.0`，本阶段结论为 No-Go。随后已补充训练 `metrics.csv` 诊断并用独立诊断训练 `m7_action_preference_loss_pilot_diagnostic_train_pref_loss_metrics_seed7901` 验证聚合链路。

M7-Preflight-7 preference penalty signal repair 验收：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 pytest -q tests
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_action_preference_loss_pilot_v2.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/train.py --algorithm graph_hmarl --updates 1 --rollout-steps 2 --episode-steps 5 --seed 7902 --out-dir runs --run-id m7_preference_penalty_signal_diagnostic_train_seed7902 --preference-mode history_soft --head-mode personalized --mediator-mode rule --eval-scenario train --obs-perturbation none --ablation graph_hmarl_personalized_history_preference_loss_signal_diagnostic --tag m7_preference_penalty_signal_diagnostic --pref-loss-coef 0.05 --record-intents
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_preference_penalty_signal_diagnostic
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_action_preference_loss_pilot_v2.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_action_preference_loss_pilot_v2
```

结果：单元测试 `58 passed`；dry-run 展开 28 条命令，preference-loss 训练命令携带 `--pref-loss-coef 0.05` 且评估命令不携带；诊断训练 `loss_pref=0.1938`、`weighted_loss_pref=0.00969`、`preference_penalty_active_rate=0.00661`，聚合输出 `runs/m7_preference_penalty_signal_diagnostic_aggregate`；正式 v2 运行完成 4 个训练 run 与 24 个 evaluation run，聚合输出 `runs/m7_action_preference_loss_pilot_v2_aggregate`，12 行 paired gap；所有 run_status 为 `completed`，checkpoint load success rate 为 1.0，所有 evaluation invalid action rate 和 mission critical block rate 为 0.0。`preference_loss` 训练信号非零但 mean return 仍为 -98.3333，本阶段结论为 No-Go。

M7 full readiness gate 验收：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 pytest -q tests
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_action_preference_loss_pilot_v4.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_action_preference_loss_pilot_v4
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_preference_loss_coef_pilot.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_preference_loss_coef_pilot
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_hmarl_head_readiness_pilot.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_hmarl_head_readiness_pilot
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_graph_entity_readiness_pilot.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_graph_entity_readiness_pilot
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_full_experiment_ready.json --dry-run
```

结果：最终单元测试 `73 passed`；v4、系数、head、graph/entity 四个前置 pilot 的 run_status 全部为 `completed`；所有 Graph-HMARL readiness 主线 invalid action rate 和 mission critical block rate 为 0.0；完整 M7 ready 配置 dry-run 展开 360 条命令并通过。该条为 readiness gate 历史记录；后续完整 M7 v2 聚合验收见下。

完整 M7 v2 聚合验收：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_full_ready_v2
```

结果：聚合输出 `runs/m7_full_ready_v2_aggregate`；`rows=360`、`train_rows=27`、`eval_rows=324`、`baseline_rows=9`、`gaps=243`；所有 run_status 为 `completed`；evaluation checkpoint load success rate 最小值为 1.0。算法门控结论为 M8 No-Go，原因是 `mission_preference_shift` 下仍出现 mission critical block，且 shared head 与部分 personalized seed 存在 intent entropy 不稳定。

M7-Fix targeted pilot 验收：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 pytest -q tests
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_fix_targeted_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_fix_targeted_pilot.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_fix_targeted_pilot
```

结果：单元测试 `80 passed`；dry-run 展开 80 条命令；真实运行完成 8 个训练 run 与 72 个 evaluation run；聚合输出 `runs/m7_fix_targeted_pilot_aggregate`，`rows=80`、`train_rows=8`、`eval_rows=72`、`gaps=48`；所有 run_status 为 `completed`，所有 evaluation invalid action rate、mediator intervention rate 和 mission critical block rate 为 0.0。算法门控结论为 safety partial Go、intent No-Go。

Seed 703 intent stability repair 验收：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 pytest -q tests
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_intent_stability_seed703_entropy_probe.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_intent_stability_seed703_entropy_probe.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_intent_stability_seed703_entropy_probe
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_intent_stability_seed703_balance_pilot.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_intent_stability_seed703_balance_pilot.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_intent_stability_seed703_balance_pilot
```

结果：单元测试 `88 passed`；entropy probe、balance pilot 和 confirm dry-run 均展开 20 条命令；真实运行完成 entropy probe 20 个 run 与 balance pilot 20 个 run，聚合分别输出 `runs/m7_intent_stability_seed703_entropy_probe_aggregate` 和 `runs/m7_intent_stability_seed703_balance_pilot_aggregate`。诊断评估 `m7_intent_stability_seed703_diagnostic` 显示 `mean_intent_prob_entropy` 约 1.7724、`mean_eval_intent_top1_margin` 约 0.16，定位为低 margin deterministic argmax 固定。`intent_entropy_coef=0.05/0.10` 与 balance/margin pilot 均未使 seed 703 三个场景的 evaluation `intent_entropy` 达到 1.2；`m7_intent_stability_confirm.json` 因 No-Go 未运行。

Seed 703 deterministic tie-break confirm 验收：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 pytest -q tests
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_intent_stability_seed703_tiebreak_pilot.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_intent_stability_seed703_tiebreak_pilot
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_intent_stability_tiebreak_confirm.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_intent_stability_tiebreak_confirm
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_full_experiment_ready_v3.json --dry-run
```

结果：单元测试 `94 passed`；seed703 tiebreak pilot 完成 10 个 run，聚合输出 `runs/m7_intent_stability_seed703_tiebreak_pilot_aggregate`；seed702/703 confirm 完成 20 个 run，聚合输出 `runs/m7_intent_stability_tiebreak_confirm_aggregate`，`rows=20`、`train_rows=2`、`eval_rows=18`、`gaps=12`。confirm 中所有 run_status 为 `completed`，checkpoint load success 为 1.0，evaluation invalid action rate、mission critical block rate 和 mediator intervention rate 均为 0.0；seed 703 三个场景的 `intent_entropy` 均高于 1.2。完整 M7 v3 dry-run 展开 360 条命令并通过。

## 完整 M7 v3 真实运行与聚合

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m7_full_experiment_ready_v3.json
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/aggregate_results.py --runs-dir runs --tag m7_full_ready_v3
```

结果：聚合输出 `runs/m7_full_ready_v3_aggregate`；`rows=360`、`train_rows=27`、`eval_rows=324`、`baseline_rows=9`、`gaps=243`；全部 run_status 为 `completed`，324 个 evaluation checkpoint load success 均为 1.0，27 个 train checkpoint 全部存在。Graph-HMARL personalized dynamic 主线 invalid action rate、mission critical block rate 和 mediator intervention rate 均为 0.0；seed 703 四个场景 intent entropy 为 1.3435/1.3435/1.3461/1.3326。本阶段判定为 M7 v3 Go，可进入 M8 讨论与准备。

## M8 targeted 配置与 true unseen dry-run

2026-05-27 已执行：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 pytest -q tests/test_m7_experiments.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m8_targeted_graph_tradeoff.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m8_tiebreak_sensitivity.json --dry-run
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/run_m7_batch.py --config configs/m8_shared_head_collapse.json --dry-run
```

结果：`test_m7_experiments.py` 为 `37 passed`；随后全量 `pytest -q tests` 为 `96 passed`，仅保留 Matplotlib/PyParsing deprecation warnings。`m8_targeted_graph_tradeoff` dry-run 展开 126 条命令；`m8_tiebreak_sensitivity` 展开 52 条命令；`m8_shared_head_collapse` 展开 60 条命令。dry-run 确认 `scenario_eval_seed_offsets={"unseen_seed_eval": 100}` 已生效：同一 logical eval group `1701` 下，`default_eval` 使用实际 `--seed 1701`，`unseen_seed_eval` 使用实际 `--seed 1801`，且二者保留 `--eval-seed-group 1701` 以便聚合配对。

## M13 Recent Target History 诊断验收

2026-05-30 执行了 target-ranker recent-history 相关验收：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_ranker_training_targets.py scripts/analyze_target_candidate_ranking.py scripts/analyze_target_ranker_transfer.py scripts/evaluate.py tests/test_target_candidate_ranking_analysis.py tests/test_target_ranker_transfer_analysis.py tests/test_evaluate_target_ranker_selector.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_candidate_ranking_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_ranker_transfer_analysis.py tests/test_evaluate_target_ranker_selector.py tests/test_target_ranker_replacement_builder.py
rg -n "<<<<<<<|=======|>>>>>>>" docs scripts tests src
```

结果：py_compile 通过；target-ranker 相关 targeted tests 为 `17 passed`；冲突标记扫描无命中。新增测试覆盖 candidate rows 的 previous-step target history 字段、transfer audit 的 history signature matching，以及 evaluation-only target selector 读取 history-aware ranker rows。该验收只证明诊断/selector 接口正确，不代表 Stage 6 actor action head 放权。

## M13 Target-ranker Candidate Profile 诊断验收

2026-05-30 执行了 transfer candidate-profile 输出验收：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_ranker_transfer.py tests/test_target_ranker_transfer_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_transfer_analysis.py tests/test_evaluate_target_ranker_selector.py
```

结果：py_compile 通过；target-ranker transfer/evaluate targeted tests 为 `10 passed`。新增测试覆盖 `build_transfer_candidate_rows()` 与 `summarize_candidate_profile_rows()`，确认候选级 profile 能标记 usable positive signature、rank bucket 和 summary reading。该诊断不运行环境，只用于解释 cross-checkpoint no-op 的候选覆盖原因。

## M13 Target-ranker Feature Support 诊断验收

2026-05-30 执行了 feature-family source-support coverage 验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_ranker_feature_support.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_feature_support.py tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_training_targets.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_candidate_ranking_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_feature_support.py tests/test_evaluate_target_ranker_selector.py tests/test_target_ranker_replacement_builder.py
rg -n "^(<<<<<<<|=======|>>>>>>>)" docs scripts tests src
```

结果：py_compile 通过；target-ranker transfer/training/feature targeted tests 为 `10 passed`；完整 target-ranker 相关测试为 `19 passed`；冲突标记扫描无命中。新增测试覆盖 feature support index 的 clean/mixed/unsafe state、source-scope exclusion 和 `--signature all` 重复 candidate 去重。该诊断只证明 broader feature support audit 的离线语义正确，不代表 Stage 6 actor target head 放权。

## M13 Feature-support Replacement 负对照验收

2026-05-30 执行了 `score_only` feature-support replacement builder 与 single-intervention 负对照验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/build_feature_support_replacements.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_feature_support_replacement_builder.py tests/test_target_ranker_feature_support.py tests/test_target_ranker_replacement_builder.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/build_feature_support_replacements.py --feature-support-rows runs/m13_stage4_target_ranker_feature_support_seed703_to_seed702_crosscheckpoint/target_ranker_feature_support_rows.csv --out-dir runs/m13_stage4_target_ranker_feature_support_replacements_score_only_seed702 --label target_ranker_feature_support_score_only_seed702 --feature-family score_only --support-state usable_positive_support --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_single_intervention.py --baseline runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_unseen_seed702 --replacement-rows runs/m13_stage4_target_ranker_feature_support_replacements_score_only_seed702/ranker_replacement_rows.csv --out-dir runs/m13_stage4_target_ranker_feature_support_single_intervention_score_only_seed702_1806 --label target_ranker_feature_support_score_only_single_intervention_seed702_1806 --overwrite
```

结果：targeted tests 为 `6 passed`。Builder 导出 13 条 replacement rows，全部来自 coarse `score_only`，summary reading 为 `negative_control_only_coarse_score_support`。Single-intervention replay applied 13/13、clean 13/13、helpful 0、harmful 0、neutral 13、mean return delta 0.0。该验收确认 `score_only` 不能作为 hard selector 或 Stage 6 target head 放权依据。

## M13 Target Score Calibration 诊断验收

2026-05-30 执行了 target score calibration scorecard 诊断验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_score_calibration.py scripts/build_feature_support_replacements.py scripts/analyze_target_ranker_feature_support.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_score_calibration.py tests/test_feature_support_replacement_builder.py tests/test_target_ranker_feature_support.py tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_evaluate_target_ranker_selector.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_score_calibration.py --ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703_history/target_ranker_rows.csv --candidate-rows runs/m13_stage4_target_ranker_transfer_profile_seed703_to_seed703_holdouts/target_ranker_transfer_candidate_rows.csv --out-dir runs/m13_stage4_target_score_calibration_seed703_to_seed703_holdouts --label target_score_calibration_seed703_holdouts --target-mode single_helpful_only --profile all --min-positive-prob 0.05 --max-unsafe-prob 0.20 --min-utility 0.0 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_score_calibration.py --ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703_history/target_ranker_rows.csv --candidate-rows runs/m13_stage4_target_ranker_transfer_profile_seed703_to_seed702_crosscheckpoint/target_ranker_transfer_candidate_rows.csv --out-dir runs/m13_stage4_target_score_calibration_seed703_to_seed702_crosscheckpoint --label target_score_calibration_seed703_to_seed702_crosscheckpoint --target-mode single_helpful_only --profile all --min-positive-prob 0.05 --max-unsafe-prob 0.20 --min-utility 0.0 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_single_intervention.py --baseline runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_unseen_seed702 --replacement-rows runs/m13_stage4_target_score_calibration_seed703_to_seed702_crosscheckpoint/target_score_calibration_replacement_rows.csv --out-dir runs/m13_stage4_target_score_calibration_single_intervention_seed702_1806 --label target_score_calibration_single_intervention_seed702_1806 --overwrite
rg -n "^(<<<<<<<|=======|>>>>>>>)" docs scripts tests src
```

结果：py_compile 通过；target score calibration 与 feature-support / target-ranker 相关回归测试为 `25 passed`；冲突标记扫描无命中。Scorecard source CV 没有 unsafe hits，但 `policy_score` selected 51、positive 0、unknown 49；seed702 cross-checkpoint 只导出 14 条 replacements，single-intervention replay 14/14 clean neutral、mean delta 0.0。该验收说明 score calibration 仍是离线诊断，不代表 Stage 6 actor target head 放权。

## M13 Offline Learned Ranker 诊断验收

2026-05-30 执行了 offline learned target ranker 诊断验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_learned_ranker.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_learned_ranker.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_learned_ranker.py --ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703_history/target_ranker_rows.csv --candidate-rows runs/m13_stage4_target_ranker_transfer_profile_seed703_to_seed703_holdouts/target_ranker_transfer_candidate_rows.csv --out-dir runs/m13_stage4_target_learned_ranker_seed703_to_seed703_holdouts --label target_learned_ranker_seed703_holdouts --target-mode single_helpful_only --preset all --min-positive-prob 0.20 --max-unsafe-prob 0.20 --min-utility 0.05 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_learned_ranker.py --ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703_history/target_ranker_rows.csv --candidate-rows runs/m13_stage4_target_ranker_transfer_profile_seed703_to_seed702_crosscheckpoint/target_ranker_transfer_candidate_rows.csv --out-dir runs/m13_stage4_target_learned_ranker_seed703_to_seed702_crosscheckpoint --label target_learned_ranker_seed703_to_seed702_crosscheckpoint --target-mode single_helpful_only --preset all --min-positive-prob 0.20 --max-unsafe-prob 0.20 --min-utility 0.05 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_learned_ranker.py --ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703_history/target_ranker_rows.csv --candidate-rows runs/m13_stage4_target_ranker_transfer_profile_seed703_to_seed702_crosscheckpoint/target_ranker_transfer_candidate_rows.csv --out-dir runs/m13_stage4_target_learned_ranker_seed703_to_seed702_holdout1806 --label target_learned_ranker_seed703_to_seed702_holdout1806 --target-mode single_helpful_only --preset all --min-positive-prob 0.20 --max-unsafe-prob 0.20 --min-utility 0.05 --run-label-filter holdout1806 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_single_intervention.py --baseline runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_unseen_seed702 --replacement-rows runs/m13_stage4_target_learned_ranker_seed703_to_seed702_holdout1806/target_learned_ranker_replacement_rows.csv --out-dir runs/m13_stage4_target_learned_ranker_single_intervention_seed702_1806 --label target_learned_ranker_single_intervention_seed702_1806 --overwrite
```

结果：learned-ranker targeted tests 为 `3 passed`；合并 score-calibration、feature-support 与 target-ranker 相关回归后为 `28 passed`；冲突标记扫描无命中。Source CV 中 `policy` preset 选中 1 个 known harmful，`policy_history` 选中 2 个 known harmful；seed702 holdout1806 replay applied/clean 18/18、helpful 0、harmful 0、neutral 18、mean delta 0.0。该验收说明简单 learned ranker 仍是 Stage 4 诊断，不代表 Stage 5/6 放权。

## M13 Target Source Mining 诊断验收

2026-05-30 执行了 seed702 target-source mining 诊断验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_source_candidates.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_source_candidate_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_source_candidates.py --baseline-run hetero1804=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed702 --baseline-run hetero1805=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1805_unseen_seed702 --baseline-run hetero1806=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_unseen_seed702 --candidate-run temporal1804=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_target_ranker_temporal_seed702 --candidate-run exact1804=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_target_ranker_exact_seed702 --candidate-run temporal1805=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1805_target_ranker_temporal_seed702 --candidate-run exact1805=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1805_target_ranker_exact_seed702 --candidate-run temporal1806=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_target_ranker_temporal_seed702 --candidate-run exact1806=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_target_ranker_exact_seed702 --candidate-run dynamic1804=runs/m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_holdout1804_unseen_seed702 --candidate-run m8dynamic1804=runs/m8_paper_table_confirm_eval_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_unseen_seed_eval_train_seed702_eval_seed1804 --candidate-run m8dynamic1805=runs/m8_paper_table_confirm_eval_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_unseen_seed_eval_train_seed702_eval_seed1805 --candidate-run m8entity1804=runs/m8_paper_table_confirm_eval_graph_hmarl_graph_hmarl_personalized_entity_lite_history_pref_loss_tiebreak007_unseen_seed_eval_train_seed702_eval_seed1804 --candidate-run m8entity1805=runs/m8_paper_table_confirm_eval_graph_hmarl_graph_hmarl_personalized_entity_lite_history_pref_loss_tiebreak007_unseen_seed_eval_train_seed702_eval_seed1805 --out-dir runs/m13_stage4_target_source_mining_seed702 --label target_source_mining_seed702 --overwrite
```

结果：target-source targeted tests 为 `3 passed`。holdouts1804/1805/1806 组输出 33 pairs、usable 0；eval1802 补查另输出 4 pairs、usable 0。该验收确认诊断脚本可复用，并把 seed702 target source 卡口从“零散手工搜索”收敛为明确 No-Go。

## M13 Actor/Critic Drift Audit 验收

2026-05-30 执行了 actor/critic checkpoint drift audit 验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_actor_critic_drift.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_actor_critic_drift_analysis.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_actor_critic_drift.py --checkpoint dynamic702=runs/m13_dynamic_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --checkpoint hetero702=runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --checkpoint dynamic703=runs/m13_dynamic_advnorm_vcoef01_confirm20_seed703/checkpoint.pt --checkpoint hetero703=runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --pair dynamic702:hetero702 --pair dynamic703:hetero703 --compare-to-initial --out-dir runs/m13_stage4_actor_critic_drift_audit
```

结果：targeted tests 为 `3 passed`。脚本输出 6 个 comparisons / 22 个 group rows。seed703 init-fix Hetero-vs-dynamic actor drift 很小（actor_heads rel 0.022、shared_actor_encoder rel 0.036），seed702 old Hetero confirm drift 异常大（actor_heads rel 1.424、shared_actor_encoder rel 1.131）。该验收确认脚本可用于 Stage 4 provenance / conservative update gate；不代表 actor 放权。

## M13 Active Action-switch Hetero Context 验收

2026-05-30 执行了非零 Hetero context action-switch audit 验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_action_candidate_context.py scripts/build_policy_candidate_replacements.py scripts/analyze_policy_candidate_outcomes.py scripts/analyze_policy_candidate_profile_generalization.py
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_action_candidate_context_analysis.py tests/test_policy_candidate_replacement_builder.py tests/test_policy_candidate_outcome_analysis.py tests/test_policy_candidate_profile_generalization.py tests/test_policy_candidate_profile_transfer.py tests/test_relation_single_intervention_audit.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py tests/test_actor_critic_drift_analysis.py tests/test_target_source_candidate_analysis.py tests/test_target_learned_ranker.py tests/test_target_score_calibration.py tests/test_feature_support_replacement_builder.py tests/test_target_ranker_feature_support.py tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_evaluate_target_ranker_selector.py
rg -n "^(<<<<<<<|=======|>>>>>>>)" docs scripts tests src
```

结果：py_compile 通过；相关 M13 Stage 4/target-ranker/action-candidate 回归为 `89 passed in 1.31s`；冲突标记扫描无命中。新增/更新测试覆盖 `relation_context_snapshot` 展开字段、context bucket、relation-state/candidate-relation/agent-relation summary，以及非零 relation context active rows。配套 context-only eval 证明 `coef=0.0` 下 Hetero context logging 不改变 actor selected intent/final action；但审计结果仍为 mixed/harmful profile，因此不代表 Stage 5/6 放权。

## M13 State-conditioned Profile Search 验收

2026-05-30 执行了 active action-switch state-conditioned profile search 验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_action_candidate_context.py --outcome-rows runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdouts/policy_candidate_outcome_rows.csv --baseline holdout1804=runs/m13_stage4_policy_action_candidate_hetero_context_holdout1804_seed702 --baseline holdout1805=runs/m13_stage4_policy_action_candidate_hetero_context_holdout1805_seed702 --baseline holdout1806=runs/m13_stage4_policy_action_candidate_hetero_context_holdout1806_seed702 --out-dir runs/m13_stage4_policy_action_candidate_hetero_context_profile_search_seed702_holdouts --label policy_action_candidate_hetero_context_profile_search_seed702 --profile-search-max-fields 4 --profile-search-min-rows 3 --profile-search-min-helpful 1 --profile-search-min-run-labels 2 --overwrite
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_action_candidate_context.py scripts/build_policy_candidate_replacements.py scripts/analyze_policy_candidate_outcomes.py scripts/analyze_policy_candidate_profile_generalization.py
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_action_candidate_context_analysis.py tests/test_policy_candidate_replacement_builder.py tests/test_policy_candidate_outcome_analysis.py tests/test_policy_candidate_profile_generalization.py tests/test_policy_candidate_profile_transfer.py tests/test_relation_single_intervention_audit.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py tests/test_actor_critic_drift_analysis.py tests/test_target_source_candidate_analysis.py tests/test_target_learned_ranker.py tests/test_target_score_calibration.py tests/test_feature_support_replacement_builder.py tests/test_target_ranker_feature_support.py tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_evaluate_target_ranker_selector.py
rg -n "^(<<<<<<<|=======|>>>>>>>)" docs scripts tests src
```

结果：py_compile 通过；targeted context tests `4 passed`；合并 M13 Stage 4/target-ranker/action-candidate 回归为 `90 passed in 1.31s`；冲突标记扫描无命中。Profile search 输出 46,972 个组合 profile，`state_conditioned_gate_candidate=1` 为 0。该验收确认 relation-context exact alias 不会被误判为 state gate，进一步支持 Stage 5 Hold / Stage 6 No-Go。

## M13 Source-run-label Profile Gate 验收

2026-05-30 执行了 active action-switch source-run-label gate 验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_candidate_profile_generalization.py
/home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_profile_generalization.py
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_candidate_profile_generalization.py --source holdout1804=runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdout1804/policy_candidate_outcome_rows.csv --source holdout1805=runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdout1805/policy_candidate_outcome_rows.csv --target holdout1806=runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdout1806/policy_candidate_outcome_rows.csv --out-dir runs/m13_stage4_policy_action_candidate_global_profile_generalization_min2helpfulruns_seed702_1804_1805_to_1806 --min-helpful-run-labels 2 --overwrite
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_profile_generalization.py tests/test_policy_candidate_profile_transfer.py tests/test_policy_action_candidate_context_analysis.py tests/test_policy_candidate_replacement_builder.py tests/test_policy_candidate_outcome_analysis.py
```

同口径运行了 `1804+1806 -> 1805` 与 `1805+1806 -> 1804`。结果：py_compile 通过；profile-generalization targeted tests `6 passed`；相关 profile/context/replacement 回归 `19 passed in 0.03s`。严格 `--min-helpful-run-labels=2` 后三组 leave-target 全部 `target_selected_rows=0`、`source_clean_positive_profiles=0`；`1804+1805 -> 1806` 的 exact/action_role/action_role_rank 各有 1 个 profile 被 `source_rejected_insufficient_helpful_run_labels_profiles` 拒绝。该验收确认 active action-switch positive 不是跨 source-holdout 支持。

## M13 Entity-state Context Logging 验收

2026-05-30 执行了 entity-state context logging/analyzer 小门验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/evaluate.py scripts/analyze_policy_action_candidate_context.py
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_evaluate_relation_context_snapshot.py tests/test_policy_action_candidate_context_analysis.py
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 1 --episode-steps 5 --seed 1804 --out-dir runs --run-id m13_stage4_entity_state_logging_smoke_seed702 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --record-intents --action-selection-topk 10 --relation-intent-gate-coef 0.0 --relation-intent-gate-trigger-mode metadata --relation-intent-gate-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --overwrite
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_action_candidate_context.py --outcome-rows runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdouts/policy_candidate_outcome_rows.csv --baseline holdout1804=runs/m13_stage4_policy_action_candidate_hetero_context_holdout1804_seed702 --baseline holdout1805=runs/m13_stage4_policy_action_candidate_hetero_context_holdout1805_seed702 --baseline holdout1806=runs/m13_stage4_policy_action_candidate_hetero_context_holdout1806_seed702 --out-dir runs/m13_stage4_policy_action_candidate_entity_context_compat_seed702_holdouts --label policy_action_candidate_entity_context_compat_seed702 --profile-search-max-fields 4 --profile-search-min-rows 3 --profile-search-min-helpful 1 --profile-search-min-run-labels 2 --overwrite
rg -n "^(<<<<<<<|=======|>>>>>>>)" scripts src tests docs
```

结果：py_compile 通过；entity/relation context targeted tests `8 passed in 0.73s`；logging smoke 生成 20 行 `action_selection.jsonl`，20/20 行包含 `entity_state_snapshot`，return 0.0 且 safety rate 0；compat analyzer 在旧 120 行 Hetero context audit 上正常输出，relation result 保持 helpful 12 / harmful 75 / neutral 33、mean delta -3.583，旧日志缺失 entity snapshot 时 candidate responsibility/priority 标记为 missing。冲突标记扫描无命中。该验收只证明标签链路可用，不代表 learned gate 或 Stage 6 放权。

## M13 Entity-state Holdout Context Audit 验收

2026-05-30 执行了 entity-state holdout context audit 验收：

```bash
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1804 --out-dir runs --run-id m13_stage4_policy_action_candidate_entity_context_holdout1804_seed702 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --record-intents --action-selection-topk 10 --relation-intent-gate-coef 0.0 --relation-intent-gate-trigger-mode metadata --relation-intent-gate-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --overwrite
# 同口径运行 seed 1805 / 1806
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_action_candidate_context.py --outcome-rows runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdouts/policy_candidate_outcome_rows.csv --baseline holdout1804=runs/m13_stage4_policy_action_candidate_entity_context_holdout1804_seed702 --baseline holdout1805=runs/m13_stage4_policy_action_candidate_entity_context_holdout1805_seed702 --baseline holdout1806=runs/m13_stage4_policy_action_candidate_entity_context_holdout1806_seed702 --out-dir runs/m13_stage4_policy_action_candidate_entity_context_seed702_holdouts --label policy_action_candidate_entity_context_seed702 --profile-search-max-fields 4 --profile-search-min-rows 3 --profile-search-min-helpful 1 --profile-search-min-run-labels 2 --overwrite
```

结果：三组 eval 均完成，各 380 action rows；`entity_state_snapshot` 与 `relation_context_snapshot` 覆盖率均为 380/380。returns 为 -30.0、-16.25、-17.5，safety/invalid/mediator 指标均为 0。Analyzer 120/120 rows join 成功，profile search 输出 182,044 rows；`state_conditioned_gate_candidate=1` 为 0，entity-context profiles 135,072，但 entity clean candidates 为 0，entity exact-alias profiles 为 2,050。该验收确认 entity-state 标签没有产生可放权 gate。

## M13 Active Source Collection 1807/1808 验收

2026-05-30 执行了新 holdout active source collection 验收：

```bash
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1807 --out-dir runs --run-id m13_stage4_policy_action_candidate_active_source_holdout1807_seed702 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --record-intents --action-selection-topk 10 --relation-intent-gate-coef 0.0 --relation-intent-gate-trigger-mode metadata --relation-intent-gate-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --overwrite
# 同口径运行 seed 1808
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/build_policy_candidate_replacements.py --baseline holdout1807=runs/m13_stage4_policy_action_candidate_active_source_holdout1807_seed702 --out-dir runs/m13_stage4_policy_action_candidate_active_source_replacements_seed702_holdout1807 --label policy_action_candidate_active_source_1807 --top-actions-field candidate_top_actions --action-types Analyse DeployDecoy Restore Remove --baseline-action-types Monitor Stabilize Sleep --candidate-rank-max 10 --max-candidates-per-slot 1 --max-rows-per-run 80 --allow-action-type-change --include-no-target-baseline --overwrite
# 同口径运行 holdout1808 replacement builder
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_single_intervention.py --baseline runs/m13_stage4_policy_action_candidate_active_source_holdout1807_seed702 --replacement-rows runs/m13_stage4_policy_action_candidate_active_source_replacements_seed702_holdout1807/policy_candidate_replacement_rows.csv --out-dir runs/m13_stage4_policy_action_candidate_active_source_single_replay_seed702_holdout1807 --seed 1807 --episode-steps 20 --eval-scenario unseen_seed_eval --label policy_action_candidate_active_source_1807 --overwrite
# 同口径运行 holdout1808 single replay
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_candidate_outcomes.py --input holdout1807=runs/m13_stage4_policy_action_candidate_active_source_replacements_seed702_holdout1807:runs/m13_stage4_policy_action_candidate_active_source_single_replay_seed702_holdout1807 --input holdout1808=runs/m13_stage4_policy_action_candidate_active_source_replacements_seed702_holdout1808:runs/m13_stage4_policy_action_candidate_active_source_single_replay_seed702_holdout1808 --out-dir runs/m13_stage4_policy_action_candidate_active_source_outcome_seed702_1807_1808 --label policy_action_candidate_active_source_1807_1808 --overwrite
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_action_candidate_context.py --outcome-rows runs/m13_stage4_policy_action_candidate_active_source_outcome_seed702_1807_1808/policy_candidate_outcome_rows.csv --baseline holdout1807=runs/m13_stage4_policy_action_candidate_active_source_holdout1807_seed702 --baseline holdout1808=runs/m13_stage4_policy_action_candidate_active_source_holdout1808_seed702 --out-dir runs/m13_stage4_policy_action_candidate_active_source_context_seed702_1807_1808 --label policy_action_candidate_active_source_context_1807_1808 --profile-search-max-fields 4 --profile-search-min-rows 3 --profile-search-min-helpful 1 --profile-search-min-run-labels 2 --overwrite
```

结果：baseline returns 为 -11.25 / -23.75，safety 全 0。Replacement builder 每 run 168 candidate rows、80 selected rows。Single-intervention replay 全部 applied/clean、fallback 0；1807 为 0 helpful / 50 harmful / 30 neutral，1808 为 8 helpful / 45 harmful / 27 neutral。合并 context audit 160/160 rows join，profile search 输出 159,870 rows；`state_conditioned_gate_candidate=1` 为 0，clean helpful profiles 为 0。该验收确认主动采样能找到 positive row，但目前仍无法形成 clean gate。

## M13 Active Source Combined Helpful-run-label Gate 验收

2026-05-30 执行了 active source 1804-1808 合并 helpful-run-label gate 验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_action_candidate_context.py
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_action_candidate_context_analysis.py
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_candidate_outcomes.py --input holdout1804=runs/m13_stage4_policy_action_candidate_global_replacements_seed702_holdout1804:runs/m13_stage4_policy_action_candidate_global_single_replay_seed702_holdout1804 --input holdout1805=runs/m13_stage4_policy_action_candidate_global_replacements_seed702_holdout1805:runs/m13_stage4_policy_action_candidate_global_single_replay_seed702_holdout1805 --input holdout1806=runs/m13_stage4_policy_action_candidate_global_replacements_seed702_holdout1806:runs/m13_stage4_policy_action_candidate_global_single_replay_seed702_holdout1806 --input holdout1807=runs/m13_stage4_policy_action_candidate_active_source_replacements_seed702_holdout1807:runs/m13_stage4_policy_action_candidate_active_source_single_replay_seed702_holdout1807 --input holdout1808=runs/m13_stage4_policy_action_candidate_active_source_replacements_seed702_holdout1808:runs/m13_stage4_policy_action_candidate_active_source_single_replay_seed702_holdout1808 --out-dir runs/m13_stage4_policy_action_candidate_active_source_outcome_seed702_1804_1808 --label policy_action_candidate_active_source_1804_1808 --overwrite
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_action_candidate_context.py --outcome-rows runs/m13_stage4_policy_action_candidate_active_source_outcome_seed702_1804_1808/policy_candidate_outcome_rows.csv --baseline holdout1804=runs/m13_stage4_policy_action_candidate_entity_context_holdout1804_seed702 --baseline holdout1805=runs/m13_stage4_policy_action_candidate_entity_context_holdout1805_seed702 --baseline holdout1806=runs/m13_stage4_policy_action_candidate_entity_context_holdout1806_seed702 --baseline holdout1807=runs/m13_stage4_policy_action_candidate_active_source_holdout1807_seed702 --baseline holdout1808=runs/m13_stage4_policy_action_candidate_active_source_holdout1808_seed702 --out-dir runs/m13_stage4_policy_action_candidate_active_source_context_min2helpfulruns_seed702_1804_1808 --label policy_action_candidate_active_source_context_min2helpfulruns_1804_1808 --profile-search-max-fields 4 --profile-search-min-rows 3 --profile-search-min-helpful 1 --profile-search-min-run-labels 2 --profile-search-min-helpful-run-labels 2 --overwrite
```

结果：py_compile 通过，context analyzer targeted tests `7 passed`。合并 outcome 为 280/280 clean、20 helpful、170 harmful、90 neutral，mean delta -3.25。Context analyzer 280/280 rows join，relation_context_active_rows 280；profile search 输出 191,447 rows，`state_conditioned_gate_candidate=1` 为 0。共有 56,549 个 profiles 的 helpful rows 来自至少两个 run labels，但 clean/no-harmful profiles 为 0；6,641 个 clean-ish profiles 因 helpful run labels 不足被拒绝。该验收确认 active source 的跨 helpful holdout 信号仍然 mixed，不得接入 learned gate 或 Stage 6 actor。

## M13 Critic Aux Return-risk Target Reset 验收

2026-05-30 执行了 Stage 4 critic auxiliary target reset smoke、pilot 与 eval 验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 2 --rollout-steps 4 --episode-steps 10 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode return_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --record-intents --run-id m13_stage4_critic_aux_return_risk_smoke_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_stage4_critic_aux_return_risk_smoke_seed702/checkpoint.pt --episodes 1 --episode-steps 5 --seed 1802 --out-dir runs --run-id m13_stage4_critic_aux_return_risk_smoke_eval_seed702 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode checkpoint --record-intents --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_actor_critic_drift.py --checkpoint returnrisk=runs/m13_stage4_critic_aux_return_risk_smoke_seed702/checkpoint.pt --compare-to-initial --out-dir runs/m13_stage4_critic_aux_return_risk_drift_smoke_seed702
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode return_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_stage4_critic_aux_return_risk_pilot_seed702 --overwrite
# 同口径分别评估 default / mission_shift / unseen_seed_eval，输出到 m13_stage4_critic_aux_return_risk_{default,mission,unseen}_seed702。
```

结果：`tests/test_models.py` 为 `32 passed`，smoke run 中 `critic_risk_aux_loss` 非零，`critic_risk_aux_target_mode=return_risk` 写入 metrics/config；frozen smoke 的 actor_heads/shared_actor_encoder drift 为 0，critic graph/head 有小幅 drift，1-episode eval return 0.0、safety 0。10-update pilot 的 aux loss 约 0.10-0.18，但 default/mission/unseen return 为 -2.5/-2.5/-30.0，safety/invalid/mediator/critical block 全 0，traffic-control rate 0.2，intent entropy 约 1.30-1.32。该验收确认 return-risk target 工具链可用，但 performance No-Go；不能作为 Stage 5 learned gate 或 Stage 6 selective actor 放权依据。

## M13 Policy/Checkpoint Outcome Label Gate 验收

2026-05-30 执行了 policy/checkpoint-conditioned outcome label builder 验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_checkpoint_outcome_labels.py
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_checkpoint_outcome_labels.py
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_checkpoint_outcome_labels.py --input hetero702_active=runs/m13_stage4_policy_action_candidate_active_source_context_min2helpfulruns_seed702_1804_1808/policy_action_candidate_context_rows.csv --out-dir runs/m13_stage4_policy_checkpoint_outcome_labels_seed702_active_only --label policy_checkpoint_outcome_labels_seed702_active_only --min-rows 2 --min-helpful-rows 1 --max-harmful-rows 0 --min-helpful-policy-labels 1 --min-helpful-run-labels 2 --overwrite
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_checkpoint_outcome_labels.py --input hetero702_active=runs/m13_stage4_policy_action_candidate_active_source_context_min2helpfulruns_seed702_1804_1808/policy_action_candidate_context_rows.csv --input hetero702_top10=runs/m13_stage4_policy_candidate_top10_all_outcome_profile_seed702/policy_candidate_outcome_rows.csv --out-dir runs/m13_stage4_policy_checkpoint_outcome_labels_seed702_active_top10 --label policy_checkpoint_outcome_labels_seed702_active_top10 --min-rows 2 --min-helpful-rows 1 --max-harmful-rows 0 --min-helpful-policy-labels 2 --min-helpful-run-labels 2 --overwrite
```

结果：targeted tests `6 passed`。Active-only 审计输出 280 rows、34 profiles、gate candidates 0；active+top10 两个 source labels 输出 2332 rows、126 profiles、gate candidates 0。Active source 为 20 helpful / 170 harmful / 90 neutral，top10 source 为 2 helpful / 152 harmful / 1898 neutral。Positive/no-harm profiles 仍是 source-local exact clue，缺少跨 policy/checkpoint support。该验收确认 label builder 可用，但现有 evidence No-Go；不得接入 learned gate、runtime selector 或 Stage 6 actor action head。

## M13 Critic Value Calibration Slice Gate 验收

2026-05-30 执行了 critic value calibration slice audit 验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_critic_value_calibration.py
PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_critic_value_calibration.py
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_critic_value_calibration.py --input dynamic_behavior=runs/m13_hetero_v2_value_offpolicy_diag_seed702 --input hetero_behavior=runs/m13_hetero_v2_value_offpolicy_diag_hetero_behavior_seed702 --reference dynamic --out-dir runs/m13_stage4_critic_value_calibration_seed702_old_aux --label critic_value_calibration_seed702_old_aux --min-rows 20 --min-rmse-improvement 0.05 --min-mae-improvement 0.0 --min-better-rate 0.55 --require-nonzero-target --overwrite
/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_critic_value_calibration.py --input dynamic_behavior=runs/m13_hetero_v2_advnorm_value_diag_dynamic_behavior_seed702 --input hetero_behavior=runs/m13_hetero_v2_advnorm_value_diag_hetero_behavior_seed702 --reference dynamic_norm --out-dir runs/m13_stage4_critic_value_calibration_seed702_advnorm --label critic_value_calibration_seed702_advnorm --min-rows 20 --min-rmse-improvement 0.05 --min-mae-improvement 0.0 --min-better-rate 0.55 --require-nonzero-target --overwrite
```

结果：targeted tests `4 passed`。Old no-aux/aux logs 展开 4560 rows，输出 255 summary rows，`calibration_slice_candidates=0`；advnorm logs 展开 2280 rows，输出 78 summary rows，`calibration_slice_candidates=0`。Hetero candidate 在 zero-return slices 上有局部 MAE/RMSE 改善，但这些 rows 被 strict nonzero-target gate 拒绝；nonzero-return target slices 没有通过 RMSE/MAE/better-rate 条件。该验收确认 value calibration 审计工具可用，但当前 evidence No-Go，不得作为 Stage 5/6 放权依据。

## M13 Critic Aux Temporal-return Target Reset 验收

2026-05-30 执行了 Stage 4 temporal/nonzero critic auxiliary target reset smoke、pilot 与 eval 验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 2 --rollout-steps 4 --episode-steps 10 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode temporal_return_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --record-intents --run-id m13_stage4_critic_aux_temporal_return_risk_smoke_seed702 --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode temporal_return_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_stage4_critic_aux_temporal_return_risk_pilot_seed702 --overwrite
# 同 checkpoint 分别评估 default / mission_shift / unseen_seed_eval，输出到 m13_stage4_critic_aux_temporal_return_risk_{default,mission,unseen}_seed702；并运行 smoke/pilot drift audit。
```

结果：`tests/test_models.py` 为 `32 passed`，新增 target mode 的 expected target `[0.4, 0.1, 1.0]` 已覆盖。Frozen smoke eval return 0.0，invalid/mission-critical/traffic/preference/authority safety rates 全 0；actor_heads/shared_actor_encoder drift 为 0。10-update pilot default/mission/unseen return 为 -55.0/-55.0/-45.0，safety 全 0，traffic-control rate 0.2，selected-intent entropy 约 1.30-1.32。该验收确认 temporal-return target 工具链可用，但 performance No-Go；不得作为 Stage 5/6 放权依据。

## M13 Critic Aux Target Distribution Logging 验收

2026-05-30 执行了 critic aux target distribution logging 验收：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 1 --rollout-steps 4 --episode-steps 10 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode temporal_return_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --record-intents --run-id m13_stage4_critic_aux_target_stats_smoke_seed702 --overwrite
```

结果：py_compile 通过，`tests/test_models.py` 为 `34 passed`。Smoke run 的 `metrics.csv` 写出 `critic_risk_aux_target_count=20`、`critic_risk_aux_target_future_return_risk_mean=0.4722`、`critic_risk_aux_target_future_return_risk_active_rate=0.95`、`critic_risk_aux_target_immediate_risk_mean=0.0325`、`critic_risk_aux_target_immediate_risk_active_rate=0.75`、`critic_risk_aux_target_nonzero_return_flag_mean=1.0`、`critic_risk_aux_target_nonzero_return_flag_active_rate=1.0`。该验收确认 metrics 字段可用，并暴露 temporal target 在短 rollout 中 nonzero flag 全正类的边界。

## M13 Simple Aux Target Distribution Audit 验收

2026-05-30 在同一 seed702 frozen actor 口径下，对 simple critic aux target family 做 1-update distribution audit：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 1 --rollout-steps 4 --episode-steps 10 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode metadata --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --record-intents --run-id m13_stage4_critic_aux_target_stats_metadata_smoke_seed702 --overwrite
# 同口径运行 return_risk / metadata_return_risk，并对比 temporal_return_risk run。
```

结果：四组 run 均完成。`metadata` 的 mission/traffic/responsibility active rate 全为 1.0；`return_risk` 的 return risk 与 traffic metadata active rate 为 1.0，immediate risk 为 0.75；`metadata_return_risk` 三维 active rate 全为 1.0；`temporal_return_risk` 的 future/immediate/nonzero active rate 为 0.95/0.75/1.0，nonzero flag std 为 0。该验收确认 simple aux target family 主要是全正或近全正标签，不能只看 aux loss 决定扩大。

2026-05-30 执行了 event-conditioned critic auxiliary target smoke：

```bash
/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py src/cage4_eahmarl/training/rollout.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 1 --rollout-steps 4 --episode-steps 10 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode event_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --record-intents --run-id m13_stage4_critic_aux_event_risk_target_stats_smoke_seed702 --overwrite
```

结果：py_compile 通过；`tests/test_models.py` 为 `34 passed`。新增 `Transition.action_metadata` 与 `_transition_event_metadata()`，`event_risk` target 为 negative reward / selected penalty / traffic action events。Smoke run 写出 20 个 target rows，active rate 为 0.75 / 0.15 / 0.35，`critic_risk_aux_loss=0.2561`。该验收确认 event-conditioned target 比 simple target family 更有区分度，但尚未验证 frozen eval/drift 或 10-update performance；Stage 5 Hold，Stage 6 仍 No-Go。

随后执行 event-risk frozen eval/drift 与 10-update pilot：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_stage4_critic_aux_event_risk_target_stats_smoke_seed702/checkpoint.pt --episodes 1 --episode-steps 5 --seed 1802 --out-dir runs --run-id m13_stage4_critic_aux_event_risk_smoke_eval_seed702 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode checkpoint --record-intents --overwrite
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_actor_critic_drift.py --checkpoint eventrisk=runs/m13_stage4_critic_aux_event_risk_target_stats_smoke_seed702/checkpoint.pt --compare-to-initial --out-dir runs/m13_stage4_critic_aux_event_risk_drift_smoke_seed702_v2
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode event_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_stage4_critic_aux_event_risk_pilot_seed702 --overwrite
# 同 checkpoint 分别评估 default / mission_shift / unseen_seed_eval，并运行 pilot drift audit。
```

结果：frozen eval return 0.0、safety 0；drift audit 显示 actor_heads/shared_actor_encoder rel delta 0/0。10-update pilot 的 default/mission/unseen return 为 -55.0/-55.0/-45.0，safety 全 0，traffic-control rate 0.2，selected-intent entropy 1.323/1.304/1.323，collapse count 4。Pilot drift 显示 actor_heads/shared_actor_encoder rel delta 0.012/0.010。该验收确认 `event_risk` target distribution 虽更健康，但 performance No-Go；不得作为 Stage 5 learned gate 或 Stage 6 selective actor 放权依据。

## M8-S4 fair KEEP-chasing 验证记录（2026-06-04）

- 语法检查：`PYTHONPATH=src python -m py_compile src/cage4_eahmarl/envs/topology_action_mask.py scripts/evaluate.py scripts/run_m8_s4_eval_matrix.py tests/test_scenario4_topology.py`。
- 单元测试：`PYTHONPATH=src python -m pytest -q tests/test_scenario4_topology.py tests/test_action_catalog.py tests/test_rule_mediator.py`，结果 `14 passed`。
- Smoke：`m8_s4_fair_keep_hooks_smoke_compact_seed1902`，`1 x 5`，`scenario4_rule + soft mask + role prior 0.1 + record_intents`，确认 compact `scenario4_topology_mask` 写入 `action_selection.jsonl`，invalid/critical block 为 `0.0/0.0`。
- Matrix：`configs/m8_s4_fair_keep_eval_matrix.json`，18/18 runs 成功，聚合目录 `runs/m8_s4_fair_keep_eval_matrix_aggregate/`。
- Reward-driver diagnostic：`PYTHONPATH=src:. python -m pytest -q tests/test_analyze_m8_s4_reward_drivers.py`，结果 `2 passed`；脚本输出 `m8_s4_fair_keep_eval_matrix_reward_driver_diagnostics.md`。
- 后续测试要求：train-time prior 或 rule/RL hybrid 新增后，必须保留 default/mission/unseen 三场景、至少一个 held-out seed，并继续检查 invalid、mission-critical block、traffic-control action rate 与 reward-driver diagnostics。

## S4-R1 fair rule/rhythm baseline and hybrid 验证记录（2026-06-04）

- `PYTHONPATH=src:. python -m pytest -q tests/test_scenario4_rhythm_baseline.py tests/test_rule_baseline.py tests/test_scenario4_topology.py`：`14 passed`。
- `PYTHONPATH=src:. python -m pytest -q tests/test_scenario4_hybrid_gate.py tests/test_scenario4_rhythm_baseline.py`：`7 passed`。
- S4-R1 rhythm smoke：`m8_s4_r1_rhythm_smoke_1x50_seed1903`，score `-65.0`，Restore rate `0.0898`，invalid/critical `0.0/0.0`。
- S4-R1 pure baseline matrix：`configs/m8_s4_r1_rule_baseline_matrix.json`，12/12 runs 成功；best overall `s4_r1_existing_rule_s4mediator=-3010.2`。
- S4-R1 hybrid smoke：`m8_s4_r1_hybrid_rule_smoke_1x50_seed1904`，score `-3.0`，2 次 conservative override，Restore rate `0.0041`。
- S4-R1 hybrid matrix：`configs/m8_s4_r1_hybrid_eval_matrix.json`，3/3 runs 成功；overall `-4597.8`，Restore rate `0.053`。


## S4-T1 rule-guided warm-start 验证记录（2026-06-04）

- 新增单元测试：`PYTHONPATH=src:. python -m pytest -q tests/test_train_m8_s4_rule_guided_warmstart.py`，结果 `2 passed`。
- S4-T1 smoke：`m8_s4_t1_rule_guided_warmstart_smoke_1x50_seed2101` 训练成功；对应 `m8_s4_t1_rule_guided_warmstart_smoke_eval_1x50_seed1906` 可完成闭环评估。
- S4-T1 first gate：`m8_s4_t1_rule_guided_warmstart_gate_1x500_seed2201` 训练成功，teacher rollout score `-3124.0`、Restore rate `0.0866`、mean/latest supervised loss `3.1159/2.5814`。
- S4-T1 eval matrix：`configs/m8_s4_t1_rule_warmstart_eval_matrix.json`，3/3 runs 成功；overall `-6576.0`，Restore rate `0.000`，traffic-control rate `0.000`，intent collapse count `5.0`。
- 验证结论：工程入口可用，但 naive supervised warm-start 性能 No-Go；后续测试应重点覆盖 class-weighted/balanced target、anti-collapse 约束与 rollout-time rule proposal gate，且继续检查默认关闭和公平边界。



## S4-T1b balanced warm-start 验证记录（2026-06-04）

- 新增/扩展单元测试：`PYTHONPATH=src:. python -m pytest -q tests/test_train_m8_s4_rule_guided_warmstart.py`，结果 `4 passed`，覆盖 weight mapping parse、recover_restore profile override 和默认 class weight。
- S4-T1b smoke：`m8_s4_t1b_balanced_warmstart_smoke_1x50_seed2301` 训练成功；`m8_s4_t1b_balanced_warmstart_smoke_eval_1x50_seed1907` score `-5.0`，intent collapse `3.0`，traffic-control rate `0.2041`，但 Restore rate `0.000`。
- S4-T1b gate：`m8_s4_t1b_balanced_warmstart_gate_1x500_seed2302` 训练成功，teacher rollout score `-2021.0`、Restore rate `0.0922`、mean/latest supervised loss `3.9352/0.5881`。
- S4-T1b eval matrix：`configs/m8_s4_t1b_balanced_warmstart_eval_matrix.json`，3/3 runs 成功；overall `-6576.0`，与 S4-T1 naive 相同；Restore/traffic-control `0.000/0.000`，intent collapse `4.0`。
- 验证结论：balanced class weighting 是工程可用但性能 No-Go；后续测试应转向 rollout-time proposal/hybrid gate 和 intervention-rate 诊断。



## S4-R1b rollout-time fair hybrid sweep 验证记录（2026-06-04）

- 新增 analyzer 单测：`PYTHONPATH=src:. python -m pytest -q tests/test_analyze_m8_s4_hybrid_sweep.py`，结果 `2 passed`。
- 新增 runner 单测：`PYTHONPATH=src:. python -m pytest -q tests/test_run_m8_s4_eval_matrix.py tests/test_analyze_m8_s4_hybrid_sweep.py`，结果 `3 passed`，覆盖 variant-level rhythm hybrid 参数与 override-rate 统计。
- S4-R1b compact sweep：`configs/m8_s4_r1b_hybrid_sweep_compact.json`，7 variants × 3 scenarios × `1 x 500`，21/21 runs 成功；best `s4_r1b_rule_always_rm` overall `-2929.3`、override rate `0.133`、invalid/critical `0.0/0.0`。
- S4-R1b best confirm：`configs/m8_s4_r1b_rule_always_confirm.json`，`2 x 500 x 3 scenarios`，3/3 runs 成功；overall `-2430.2`，default/mission/unseen `-2702.0/-2513.0/-2075.5`，override rate `0.143`，Restore/traffic `0.079/0.171`，invalid/critical `0.0/0.0`。
- 验证结论：S4-R1b 工程和分析链路可用；`rule_always_rm` 可进入 S4-C1 多 seed/严格口径确认，但必须作为 disclosed fair hybrid/controller 处理。



## S4-C1 multi-seed strict-aligned confirmation 验证记录（2026-06-04）

- 新增 S4-C1 analyzer 单测：`PYTHONPATH=src:. python -m pytest -q tests/test_analyze_m8_s4_c1_confirmation.py`，结果 `1 passed`。
- S4-C1 matrix：`configs/m8_s4_c1_rule_always_5seed_confirm.json`，`5 eval seed groups × 3 scenarios × 1 episode × 500`，15/15 runs 成功。
- S4-C1 aggregate/analyzer：`runs/m8_s4_c1_rule_always_5seed_confirm_aggregate/`，生成 `s4_c1_runs_compact.csv`、`s4_c1_overall_summary.csv`、`s4_c1_scenario_summary.csv` 与 `s4_c1_diagnostic_summary.md`。
- 关键验证：score mean `-2175.0 ± 881.9`，95% CI `[-2621.3, -1728.7]`；override rate `0.155 ± 0.017`，95% CI `[0.146, 0.164]`；Restore/traffic `0.086/0.168`；invalid/critical `0.000/0.000`。
- 验证结论：S4-C1 confirms reward-gap reduction and safety for fair hybrid/controller；不能作为 pure learned-policy claim。

## S4-C2 low-override selected-type sweep verification (2026-06-04)

- Config: `configs/m8_s4_c2_low_override_selected_type_sweep.json`; 9 variants x 3 scenarios x `1 x 500`; 27/27 runs succeeded.
- Aggregate/analyzer artifacts: `runs/m8_s4_c2_low_override_selected_type_sweep_aggregate/`, including `m8_s4_c2_low_override_selected_type_sweep_s4_r1b_diagnostic_summary.md`, variant summary CSV, and compact runs CSV.
- Key check: best `s4_c2_sel_sma_allow_deploy_remove` overall `-2929.3`, override `0.133`, Restore/traffic `0.074/0.171`, invalid/critical `0.000/0.000`; lowest override `s4_c2_sel_sm` override `0.045` but overall `-4243.0`.
- Verification conclusion: S4-C2 does not beat S4-C1. It verifies the override-performance tradeoff and sends the next stage toward official-style confirmation or reward-driver guided target/timing filters.
