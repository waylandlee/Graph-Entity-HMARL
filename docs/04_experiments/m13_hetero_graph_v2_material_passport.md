# M13 Hetero Graph v2 Material Passport

## Material Passport

- 阶段：M13 Hetero Graph v2 schema + counterfactual audit + Stage 4 robustness/value-advantage/action-target/ranker/profile-transfer diagnosis + Stage 5 filtered relation-router Hold
- 目标：把 Heterogeneous Cyber Entity Graph 从旧 `hetero_entity` 原型推进为可审计、可关系开关、可低成本验证的 v2 研究轨道。
- 状态：阶段 0-3 已通过 gate。Stage 4 seed702 critic-only confirm 曾通过，但第二 train seed703 暴露稳定性问题；初始化隔离后 seed703 Hetero 从 -52.5/-52.5/-90.0 修复到 -5.0/0.0/-30.0，traffic-control 降到 0，但 true unseen 仍弱于 dynamic control。`--graph-advantage-baseline none` 未改善，policy-gap 与 target-oracle 诊断把 residual gap 收窄到 role/action drift 之后的 target-ranking drift。topk10 ep4 后，single-helpful temporal/exact ranker 在 seed703 source 上出现正向信号，ranker replay +5.0，closed-loop selector seed1803 从 -15.0 到 -10.0，seed703 holdout seeds1804/1805/1806 中 temporal 聚合从 -22.08 到 -10.83 且 safety/traffic 为 0；但 exact 在 seed1806 no-op，同一 rows 迁移到 seed702 checkpoint selected 0，且 seed702 train-specific dynamic source 在 seed1804 上比 Hetero baseline 更差（-78.75 vs -30.0）。Transfer coverage 显示 seed703 holdout logs 有 304/380 eligible rows 且 temporal/exact 有少量 signature match，而 seed702 logs 只有 76/380 eligible rows、usable signature matches 为 0。signature/history/profile sweep 又证明，宽松 role/target/history signatures 在 seed703 内会引入 unsafe conflict、known harmful 或 unknown selections，到 seed702 仍无 usable profile。feature-support audit 显示 seed702 semantic feature families clean usable 全为 0，只有无语义 `score_only` 有 13 行 clean support；进一步 single-intervention 负对照 applied 13/13 但全为 neutral、mean delta 0.0。target score calibration 又显示 source CV 仍会选中 unverified unknown，seed702 cross-checkpoint 只导出 14 个 replacements，single-intervention replay 14/14 clean neutral、mean delta 0.0。offline learned ranker 加入 policy/history features 后，source CV 出现 known harmful selections，seed702 holdout1806 replay 18/18 clean neutral。target source mining 系统扫描 seed702 holdouts1804/1805/1806 与 eval1802 的现成候选源，37 个 pair 全部 usable 0。actor/critic drift audit 显示 seed703 init-fix Hetero-vs-dynamic actor-path drift 很小（actor_heads rel 0.022、shared encoder rel 0.036），但 seed702 old Hetero confirm 相对 dynamic/initial actor drift 异常大（actor_heads rel 1.424、shared encoder rel 1.131），提示 seed702 old confirm provenance 需谨慎。policy-candidate top10 全候选在 seed702 中发现唯一 clean-positive exact transition profile，profile-transfer 进一步证明该 profile 在 1804<->1805 之间可复放（各 selected/applied 5、mean delta +10.0、safety 0），但 1806 无目标覆盖。profile-family generalization 又证明 broader action/role/rank/score family 无法扩大覆盖：1804+1805->1806 selected 0，broader families source clean-positive profile 为 0 且存在 harmful-contaminated profile。最新 active action-switch source 检查把 no-target `Monitor/Stabilize/Sleep` 切换到 host-level `Analyse/DeployDecoy/Restore/Remove`，合计 120/120 clean rows 中 helpful 12、harmful 75、neutral 33；helpful 全在 1805，唯一 clean-positive transition 到 1804 无覆盖、到 1806 全 neutral。当前结论是 Stage 4 target/action/profile 候选仍是局部 source-label evidence，尚未取得跨 checkpoint 或跨 holdout稳定 positive evidence；`score_only`、score calibration、learned ranker、现成 source mining、actor-drift audit、profile-transfer/profile-family generalization 和 active action-switch 都不能作为部署 gate；Stage 5 relation-gated intent 仍 Hold，Stage 6 selective actor integration 继续禁止。
- 2026-05-30 非零 Hetero context 更新：旧 active context audit 的 `relation_context_active_rows=0` 已用 context-only baseline 复核。`relation_intent_gate_coef=0.0` + `relation_intent_gate_graph_mode=hetero_entity_v2` 在 holdouts1804/1805/1806 上写出非零 `relation_context_snapshot`，同时保持 returns 和 selected intent/final action 与原 baseline 完全一致、changed rows 0。扩展后的 context analyzer 显示 relation_context_active_rows=120，但 relation-state、candidate-relation 和 agent-relation context 仍 mixed 或 harmful；唯一 clean-positive clue 仍是窄 exact transition `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`。因此负结论从“缺 context”升级为“coarse Hetero relation-state context 不足以放权”。
- 2026-05-30 state-conditioned profile-search 更新：`scripts/analyze_policy_action_candidate_context.py` 新增自动 profile search，枚举 policy/temporal/target/intent/relation-context 组合，并要求真正 gate candidate 覆盖至少 2 个 distinct transitions/targets，避免把 exact transition 的 relation-context alias 误判为 state gate。Seed702 holdouts 搜索 46,972 个组合 profile，state-conditioned clean gate candidates 为 0；唯一 clean-positive 仍是 exact transition `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`。这把 active action-switch 分支进一步收紧为 source-label clue，而不是 relation/state gate。
- 2026-05-30 source-run-label gate 更新：`scripts/analyze_policy_candidate_profile_generalization.py` 新增 `--min-helpful-run-labels`，用于要求 source clean-positive profile 的 helpful rows 至少来自多个 source holdout。非严格两源审计中，`1804+1805 -> 1806` 只选中 3 个 target rows 且全部 neutral；严格设置 `min_helpful_run_labels=2` 后，`1804+1805 -> 1806`、`1804+1806 -> 1805`、`1805+1806 -> 1804` 三组全部 selected 0，所有 profile families 的 source clean-positive profiles 为 0。原 positive 的 helpful 只来自 holdout1805，因此 active action-switch 不能作为跨 source learned gate。
- 2026-05-30 active-source combined run-label gate 更新：`scripts/analyze_policy_action_candidate_context.py` 新增 `--profile-search-min-helpful-run-labels`，把 helpful-run-label 约束直接放进 state/context profile search。合并 holdouts1804-1808 后，280 clean rows 为 20 helpful / 170 harmful / 90 neutral，mean delta -3.25；context join 280/280、relation_context_active_rows 280；profile search 191,447 rows 中 state-conditioned gate candidates 仍为 0。虽然 56,549 个 profiles 有两个 helpful run labels，但没有任何一个同时 clean/no-harmful；这确认跨 helpful holdout 的 broad active-source profile 仍是 mixed/harmful evidence，不可放权。
- 2026-05-30 critic aux target reset 更新：`scripts/train.py` 新增 `--critic-risk-aux-target-mode`，默认 `metadata` 保持旧三维 graph metadata target；`return_risk` 改为预测 reward-to-go risk、immediate reward risk 与 metadata traffic risk。2-update frozen smoke 证明 actor drift 为 0 且 aux loss 非零；10-update seed702 pilot default/mission/unseen 为 -2.5/-2.5/-30.0，safety 全 0，但没有优于 Stage 4 advnorm/vcoef0.1 no-aux。因此简单 return-risk auxiliary target reset No-Go。
- 2026-05-30 event-risk critic aux target 更新：simple aux target family 分布 No-Go 后，新增默认关闭的 `event_risk` target，并在 rollout `Transition.action_metadata` 中保存 selected action metadata。1-update seed702 frozen actor smoke 的 negative reward / selected penalty / traffic action active rate 为 0.75 / 0.15 / 0.35，明显比全 active 标签更有区分度；但该结果只是 target-distribution 小门，尚未通过 frozen eval/drift 或 10-update performance gate。
- 2026-05-30 event-risk pilot 更新：frozen eval/drift 小门干净，unseen smoke return 0.0、safety 0、actor path drift 0；但 10-update seed702 pilot default/mission/unseen 为 -55.0/-55.0/-45.0，safety 0、traffic-control 0.2、selected intent entropy 约 1.30-1.32。`event_risk` 因此判定为 target distribution Go / performance No-Go。
- 2026-05-30 policy-gap / frozen-policy isolation 更新：return-risk、temporal-return、event-risk 三类 aux 相比 no-aux 都触发 `intent_changed_rate=1.0`，action-type changed 约 0.84-0.89，坏替换集中在 `Monitor->Sleep`、`AllowTrafficZone->Remove`、`Monitor->AllowTrafficZone`、`DeployDecoy->Sleep`，说明失败是 actor role/intent surface rotation，而不是单一 target 语义。`event_risk + graph_policy_loss_coef=0.0` 的 10-update run 让 actor_heads/shared_actor_encoder drift 保持 0，但它冻结的是初始化 actor，default/mission/unseen 为 -30.0/-2.5/-42.5，不能当 Stage 4 performance Go；只能证明 conservative 开关可用于 provenance / actor-surface isolation。
- 2026-05-30 fixed-trained-actor isolation 更新：新增默认关闭的 `--init-checkpoint`，从 no-aux Stage 4 confirm checkpoint 加载已训练 actor surface（policy tensors 51/51），再用 `graph_policy_loss_coef=0.0` 训练 event-risk critic aux。三场景 default/mission/unseen 复现 no-aux 0.0/0.0/-2.5，safety 全 0；noaux vs fixed_event actor_heads/shared_actor_encoder drift 为 0.0/0.0，critic_graph/head 有预期更新。Policy-gap 中 fixed_event vs noaux 的 changed rate 只有 default/mission 0.026、unseen 0.0。该结果证明 event-risk aux 在 actor 固定时无害，但只复现 no-aux 行为，没有新增 value/return Go；Stage 5 Hold，Stage 6 继续禁止。
- 2026-05-30 fixed-trained-actor value diagnostic 更新：用 no-aux Stage 4 confirm 作为 frozen behavior policy，对 noaux、event 与 fixed_event checkpoint 做 value prediction 对齐。Overall MAE/RMSE 为 noaux 0.603/0.626、event 0.396/0.403、fixed_event 0.806/0.874；fixed_event default/mission 明显更差。Strict nonzero calibration 只有 fixed_event 在 unseen `target_neg_lt_1` slice 通过：90 rows，target mean -0.910，MAE 0.0557 vs noaux 0.2353，RMSE 0.0637 vs noaux 0.2393，better rate 1.0。该信号是窄 nonzero value calibration clue，不是 Stage 4 Go；后续只能作为 balanced/off-policy event target 或 slice-aware value objective 的小诊断入口。
- 2026-05-30 nonzero-weight value objective 更新：新增默认关闭的 `--graph-value-nonzero-target-weight`，在 fixed actor 口径下把非零 return target 的 graph value loss 权重设为 3.0。Actor drift 仍为 0，三场景 eval 复现 no-aux 0.0/0.0/-2.5 且 safety 全 0；但 valuew3 off-policy overall MAE/RMSE 为 0.855/0.921，差于 noaux 0.603/0.626 与 fixed_event 0.806/0.874。它仍在 unseen `target_neg_lt_1` 90-row slice 改善到 MAE/RMSE 0.0952/0.1059 vs noaux 0.2353/0.2393，但弱于 fixed_event 0.0557/0.0637。该结果把“简单 scalar nonzero-target weighting”判为 No-Go，只保留为诊断开关。
- 2026-05-30 policy/checkpoint label 更新：新增 `scripts/analyze_policy_checkpoint_outcome_labels.py`，把 outcome/context rows 按 `source_policy_label` 与 run label 条件化，要求 profile clean、helpful、harmful=0，并可要求 helpful 跨多个 policy/checkpoint/source labels。Active-only 280 rows / 34 profiles / gate candidates 0；active+top10 两个 source labels 2332 rows / 126 profiles / gate candidates 0。现有 positive/no-harm profiles 仍是 source-local exact clue，不能作为 learned gate 或 Stage 6 actor action head 的证据。
- 2026-05-30 value calibration 更新：新增 `scripts/analyze_critic_value_calibration.py`，把 off-policy `value_predictions.jsonl` 展开到 behavior/scenario/agent/step/return-target buckets，并用 strict nonzero-return target gate 比较 candidate 与 reference。Old no-aux/aux logs 为 4560 rows、255 summary rows、calibration candidates 0；advnorm logs 为 2280 rows、78 summary rows、calibration candidates 0。Hetero 的局部误差改善主要来自 zero-return slices，不足以证明 mission/unseen 非零风险 value calibration。
- 2026-05-29 更新：target-ranker selector 已从单 seed1803 closed-loop 扩展到 holdout eval seeds1804/1805/1806。Temporal-role-rank 三个 holdout seeds 全部改善，聚合 mean return 从 baseline -22.08 到 -10.83，traffic/safety 全 0；exact-target-temporal 聚合为 -18.75，且 seed1806 no-op。该更新把 temporal selector 提升为更强的 Stage 4 validation 候选，但仍未通过跨 train seed / cross-ranker-source，因此 Stage 6 仍禁止。
- 2026-05-29 cross-checkpoint 更新：把同一 seed703 `target_ranker_rows.csv` 迁移到 seed702 Stage 4 confirm checkpoint 后，true-unseen seeds1804/1805/1806 的 baseline/temporal/exact 聚合均为 -21.25，selector selected 0、unsafe skips 0，traffic/safety failure 0。每个 selector run 均为 `action_type_filtered=304`、`no_matching_signature=76`。这说明当前 signatures 是 checkpoint/policy-distribution specific，不能视作跨 train seed ranker。
- 2026-05-30 seed702 source 更新：尝试为 seed702 checkpoint 生成 train-seed-specific dynamic target source。true-unseen seed1804 上 Hetero action_resp012 topk10 ep4 baseline mean return 为 -30.0，dynamic source mean return 为 -78.75；rank-gap 只有 14 rows，candidate target in baseline top-k rate 为 0.0，全部是 `blue_agent_4 Analyse public_access_zone_subnet_user_host_0 -> admin_network_subnet_server_host_1`。该 source 不是更优 oracle，不能进入 ranker-training 或 closed-loop holdout。
- 2026-05-30 transfer coverage 更新：新增 `scripts/analyze_target_ranker_transfer.py`，离线评估 ranker rows 在目标 baseline logs 上的 action-type eligibility、alternative target coverage 和 usable positive signature matches。seed703 ranker rows 回到 seed703 holdouts 时，temporal-role-rank selected 6/9/9，exact-target-temporal selected 6/6/3；迁移到 seed702 baseline logs 时 temporal/exact selected 全为 0，usable/unsafe signature matches 全为 0，eligible rows 仅 76/380。
- 2026-05-30 signature sweep 更新：`scripts/analyze_target_ranker_training_targets.py` 新增宽松 role/target signatures，`scripts/analyze_target_ranker_transfer.py` 支持 `--signature all`。Seed703 training-target sweep 中 temporal/exact 仍是唯一 `unsafe=0/unknown=0` 的 single-helpful split signal；role/rank-score/agent-temporal 等宽松 variants 虽可增加 selected rows，但会选择 unknown candidate。Transfer sweep 中 seed703 holdouts 的 `role_rank` selected 152、`rank_score_role` selected 60、`temporal_role_rank` selected 24、exact selected 15；seed702 cross-checkpoint 下全部 11 个 signatures selected 0。
- 2026-05-30 feature-support 更新：新增 `scripts/analyze_target_ranker_feature_support.py`，把 source outcome labels 聚合到 broader feature families，再检查 transfer candidate rows 是否有 clean/mixed/unsafe/no-source support。Seed703 holdouts 去重后 7708 candidate rows，`score_only` clean usable 112 但 mixed 331，`role_score` clean 70 但 mixed 111/unsafe 13；seed702 cross-checkpoint 去重后 2052 candidate rows，所有 semantic feature families clean usable 为 0，只有 `score_only` 在 seed1806 有 13 行 clean support。随后新增 `scripts/build_feature_support_replacements.py`，将这 13 行导出为 replay-compatible replacements 并做 single-intervention replay：13/13 applied、13/13 clean、helpful 0、harmful 0、neutral 13、mean delta 0.0。该信号过粗且局部无收益，不能作为 selector 或 actor target head 放权依据。
- 2026-05-30 score-calibration 更新：新增 `scripts/analyze_target_score_calibration.py`，用 smoothed source scorecard 对 `score`、`action_score`、`role_score` 与 `policy_score` 做 source CV 和 transfer projection。source CV 当前阈值下没有 unsafe hits，但 coarse/action/role 会选中 unverified unknown；`policy_score` selected 51、positive 0、unknown 49。seed703 holdout projection selected 98/60/78/153；seed702 cross-checkpoint 只剩 `score=13` 与 `policy_score=1`，导出的 14 replacements 在 holdout1806 single-intervention replay 中全部 clean neutral、mean delta 0.0。因此 score calibration 仍只是 learned ranker 诊断，不是 Stage 6 target head 放权证据。
- 2026-05-30 learned-ranker 更新：新增 `scripts/analyze_target_learned_ranker.py`，用离线 logistic positive/unsafe ranker 学习 `score`、`action_score`、`policy`、`policy_history` feature presets。source CV 中 `policy` selected 24、positive 6、unsafe 1；`policy_history` selected 20、positive 6、unsafe 2。seed703 holdout projection selected 98/60/18/80；seed702 cross-checkpoint selected 13/0/4/3，holdout1806 replay 18/18 clean neutral、mean delta 0.0。该结果说明简单 learned ranker 会更快暴露 source unsafe/unknown 风险，但仍不能产生跨 checkpoint positive evidence。
- 2026-05-30 target-source mining 更新：新增 `scripts/analyze_target_source_candidates.py`，系统扫描现有 run 是否能作为 seed702 target source。holdouts1804/1805/1806 组 33 pairs 中 usable 0，target drift rows 333 主要来自跨 eval seed diagnostic-only 或 return 更差的旧 source；同 eval seed temporal/exact selector replay均 target drift 0、return delta 0，dynamic1804 与 M8 dynamic/entity 候选 return 更差。eval1802 补查 4 pairs 中 usable 0，Stage 5 evidence 与 baseline 同为 -2.5 且 target drift 0，M9 relation candidate safety 不干净。现有日志中没有可直接生成 seed702 target-ranker rows 的正向 source。
- 2026-05-30 actor/critic drift 更新：新增 `scripts/analyze_actor_critic_drift.py`，按 actor heads、shared actor encoder、critic head 与 critic graph encoder 分组比较 checkpoint 参数漂移。seed703 init-fix Hetero-vs-dynamic 的 actor_heads relative L2 delta 为 0.022、shared_actor_encoder 为 0.036，说明当前代码下 Hetero 与 dynamic 的 actor-path 参数差异很小；seed702 old Hetero confirm 相对 dynamic/initial 的 actor-path drift 异常大（actor_heads 1.424、shared_encoder 1.131），提示旧 seed702 confirm 不能作为当前代码下的 clean actor-drift 证据。下一步应补 clean provenance 或做 frozen/lower-policy-loss 小门，而不是进入 Stage 6。
- 2026-05-30 frozen-policy smoke 更新：新增默认保持旧行为的 `--graph-policy-loss-coef`。当设为 0.0 且使用独立 `critic_graph_encoder` 时，Graph-HMARL update 的 actor-side policy/entropy/intent/preference/router 项全部置零，value/critic-side update 保留。seed702 2-update smoke 的训练日志显示 `weighted_graph_policy_loss=0.0`、`weighted_graph_entropy_bonus=0.0`；drift audit 显示 initial vs frozen checkpoint 的 `actor_heads` 与 `shared_actor_encoder` relative L2 delta 均为 0.0，`critic_graph_encoder` 为 0.003723，`critic_head` 为 0.006425；true-unseen seed1802 1-episode eval return 0.0、safety failure 0、intent prob entropy 1.7797。该结果把 D085 的 conservative update 小门落地为可运行工具链，但预算太小，不能作为 Stage 4 performance Go；下一步仍需 10-20 update 或 clean provenance confirm。
- 2026-05-30 lower/frozen policy-loss 更新：将 conservative update 小门扩到 seed703 10-update。`graph_policy_loss_coef=0.1` 的 actor drift 确实更小（initial actor_heads/shared encoder rel 0.010987/0.009953），但 default/mission/unseen return 为 -5.0/0.0/-30.0，与 advnone/init-fix 基本一致；`graph_policy_loss_coef=0.0` 的 actor drift 为 0，但 return 为 -2.5/-25.0/-30.0，mission shift 退化。两组 safety failure 与 traffic-control 均为 0。结论是 Stage 4 seed703 residual gap 不能靠少动 actor 或冻结 actor 修复，`graph_policy_loss_coef` 保留为 provenance/diagnostic 工具，不再作为主要修复方向继续扫系数。

- 2026-05-30 policy-candidate outcome replay 更新：新增 `scripts/build_policy_candidate_replacements.py`，从 seed702 baseline 自身 `adjusted_top_actions` 中导出 `Analyse/DeployDecoy` 同 action-type、不同 target 的 policy-near replacements，并在 holdouts1804/1805/1806 全量 single-intervention replay。每个 holdout 76 rows，合计 228/228 applied+clean、fallback_after_target 0；helpful 0、harmful 14、neutral 214，max invalid/preference violation 0。harmful 全部是 `DeployDecoy office_network_subnet_server_host_2 -> office_network_subnet_server_host_1`，`Analyse` replacements 全 neutral。结论：当前 policy top-k 近邻 target 不是隐藏正样本池，不能作为 seed702 source/ranker gate；应作为 replacement-risk 负证据，下一步需要主动新采 seed702 正向 source、设计更强 outcome labels，或重设 critic objective / auxiliary target。

- 2026-05-30 policy-candidate top10 全候选更新：把同一诊断扩展到 `candidate_rank_max=10` 且每个 slot 保留全部同 action-type target，并新增 `scripts/analyze_policy_candidate_outcomes.py` 做 replay outcome/profile join。三 holdout 共 2052 rows，全部 applied+clean；helpful 2、harmful 152、neutral 1898，max invalid/preference violation 0。总体仍是 harmful-dominated，尤其 `DeployDecoy office_network_subnet_server_host_2 -> *`。但首次出现一个 seed702 slate 内 clean-positive transition：`DeployDecoy office_network_subnet_server_host_1 -> DeployDecoy office_network_subnet_user_host_4`，合计 10 rows 中 helpful 2、harmful 0、neutral 8；在 holdout1804/1805 做 profile batch replay时各 applied 5、fallback 0、mean delta +10.0、min delta 0、safety 0。结论：这不是 Stage 6 放权证据，但可作为 Stage 4 新 source-label candidate，下一步应做 leave-one-run / cross-holdout profile validation 或 policy-conditioned ranker source 构造。
- 2026-05-30 policy-candidate profile-transfer 更新：新增 `scripts/build_policy_candidate_profile_transfer.py`，只用 source outcome rows 的 clean-positive exact transition profile 去选择 target replacement rows。1804->1805 与 1805->1804 均 selected 5 rows，batch replay 均 5/5 applied、fallback 0、mean filtered return delta +10.0、min 0、max +40、safety failure 0；1804->1806 与 1805->1806 selected 0，reading 为 `no_target_profile_coverage`。结论：`DeployDecoy server_host_1 -> user_host_4` 已升级为 1804/1805 cross-holdout source-label candidate，但覆盖太窄，1806 无覆盖，仍不能进入 learned gate 或 Stage 6 actor target head。
- 2026-05-30 policy-candidate profile-family generalization 更新：新增 `scripts/analyze_policy_candidate_profile_generalization.py`，把 source clean-positive profiles 从 exact transition 放宽到 action/role/rank/score/agent family 并做 leave-target validation。1804+1805->1806 中 exact transition source clean-positive profile 为 1 但 target selected 0；五个 broader families 均无 source clean-positive profile，且各有 1 个 harmful-contaminated profile。1804+1806->1805 与 1805+1806->1804 只有 exact transition selected 5 rows，target helpful 1、harmful 0、neutral 4、mean delta +8.0；broader families 仍为 `no_source_clean_positive_profile`。结论：不要把 `server_host->user_host`、rank/score bucket 或 action-role family 当作放权证据；Stage 4 仍需新 source/更强 labels。
- 2026-05-30 active action-switch source 更新：`scripts/build_policy_candidate_replacements.py` 新增显式的 `--top-actions-field candidate_top_actions`、`--baseline-action-types`、`--allow-action-type-change` 与 `--include-no-target-baseline` 用法，用于检查 seed702 是否在 no-target Monitor/Stabilize/Sleep 处压住了 host-level action candidates。三条 holdout 各 selected 40 rows，合计 120/120 applied+clean、helpful 12、harmful 75、neutral 33、mean delta -3.583。1804 与 1806 helpful 均为 0；1805 有 12 helpful 但同时有 22 harmful。`Restore` 57/57 harmful，`Remove` 9/9 neutral，`DeployDecoy` mixed；source 1805 的唯一 clean-positive transition `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 到 1804 无覆盖，到 1806 selected 3 但全 neutral。结论：active action-switch 能找到局部正样本，但没有稳定干净的泛化 profile，不能进入 learned gate、runtime selector 或 Stage 6 actor action head。
- 2026-05-30 active action-switch Hetero context 更新：为避免把旧 baseline 的 `relation_context_active_rows=0` 误读为 Hetero relation 无效，补跑 context-only baseline：actor graph 仍为 dynamic，`relation_intent_gate_coef=0.0`，仅用 `hetero_entity_v2` gate graph 写出 relation context。三条 holdout 的 returns 与原 baseline 完全一致，action log changed rows 为 0，但每行 context 非零。新的 context audit 合计 120 rows、relation_context_active_rows 120、candidate_top_policy_action_rate 0.55、helpful 12/harmful 75/neutral 33、mean delta -3.583；主要 relation-state context slice 仍是 mixed/harmful，例如 `host_alert_0|responsible_priority_0_50_to_0_90|policy_blocked_lt_0_25|traffic_blocked_0` 为 46 rows、helpful 5、harmful 32。结论：非零 relation context 已可审计，但当前 coarse buckets 不能形成 Stage 5/6 gate。
- 2026-05-30 state-conditioned profile-search 更新：进一步搜索 46,972 个组合 profile 后，真正 state-conditioned clean gate candidates 为 0。所有看似 relation-context clean 的正向 profiles 都只覆盖同一个 exact transition，属于 alias，不是可泛化 gate。`Monitor->DeployDecoy` broader profile 仍为 54 rows、helpful 12、harmful 18、neutral 24，mean delta -2.222。
- 运行：`runs/m13_hetero_v2_counterfactual_smoke_seed702/`、`runs/m13_hetero_v2_counterfactual_mission_shift_seed702/`、`runs/m13_hetero_v2_counterfactual_unseen_seed702/`、`runs/m13_hetero_v2_counterfactual_default_targeted_seed702/`、`runs/m13_hetero_v2_counterfactual_mission_shift_targeted_seed702/`、`runs/m13_hetero_v2_counterfactual_unseen_targeted_seed702/`、`runs/m13_hetero_v2_action_change_audit_targeted/`、`runs/m13_hetero_v2_critic_only_smoke_seed702/`、`runs/m13_hetero_v2_critic_only_smoke_eval_seed702/`、`runs/m13_hetero_v2_critic_only_pilot_seed702/`、`runs/m13_hetero_v2_critic_aux_pilot_seed702/`、`runs/m13_hetero_v2_critic_aux01_pilot_seed702/`、`runs/m13_hetero_v2_value_offpolicy_diag_seed702/`、`runs/m13_hetero_v2_value_offpolicy_diag_hetero_behavior_seed702/`、`runs/m13_hetero_v2_advnorm_vcoef01_pilot_seed702/`、`runs/m13_dynamic_advnorm_vcoef01_control_seed702/`、`runs/m13_hetero_v2_advnorm_value_diag_dynamic_behavior_seed702/`、`runs/m13_hetero_v2_advnorm_value_diag_hetero_behavior_seed702/`、`runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/`、`runs/m13_dynamic_advnorm_vcoef01_confirm20_seed702/`、`runs/m13_stage5_gate_dynamic_actor_default_targeted_seed702/`、`runs/m13_stage5_gate_dynamic_actor_mission_targeted_seed702/`、`runs/m13_stage5_gate_dynamic_actor_unseen_targeted_seed702/`、`runs/m13_stage5_gate_dynamic_actor_pilot_seed702/`、`runs/m13_stage5_gate_dynamic_actor_coef005_pilot_seed702/`、`runs/m13_stage5_gate_dynamic_actor_coef005_confirm20_seed702/`、`runs/m13_stage5_gate_dynamic_actor_coef0025_pilot_seed702/`、`runs/m13_stage5_gate_dynamic_actor_coef0025_confirm20_seed702/`、`runs/m13_stage5_margin_gate_coef005_m012_pilot_seed702/`、`runs/m13_stage5_margin_gate_coef005_m002_pilot_seed702/`、`runs/m13_stage5_evidence_gate_coef005_pilot_seed702/`、`runs/m13_stage5_evidence_gate_coef005_confirm20_seed702/`、`runs/m13_stage5_relation_evidence_router_default_seed702/`、`runs/m13_stage5_relation_evidence_router_mission_seed702/`、`runs/m13_stage5_relation_evidence_router_unseen_seed702/`、`runs/m13_stage5_relation_evidence_router_v2_default_seed702/`、`runs/m13_stage5_relation_evidence_router_v2_mission_seed702/`、`runs/m13_stage5_relation_evidence_router_v2_unseen_seed702/`、`runs/m13_stage5_relation_replacement_cost_default_seed702/`、`runs/m13_stage5_relation_replacement_cost_mission_seed702/`、`runs/m13_stage5_relation_replacement_cost_unseen_seed702/`、`runs/m13_stage5_relation_replacement_safety_calibration_seed702/`、`runs/m13_stage5_relation_replacement_context_safety_calibration_seed702/`、`runs/m13_stage5_relation_context_snapshot_smoke_seed702/`、`runs/m13_stage5_relation_evidence_audit_context_default_seed702/`、`runs/m13_stage5_relation_evidence_audit_context_mission_seed702/`、`runs/m13_stage5_relation_evidence_audit_context_unseen_seed702/`、`runs/m13_stage5_relation_replacement_cost_context_default_seed702/`、`runs/m13_stage5_relation_replacement_cost_context_mission_seed702/`、`runs/m13_stage5_relation_replacement_cost_context_unseen_seed702/`、`runs/m13_stage5_relation_replacement_context_safety_calibration_context_seed702/`、`runs/m13_stage5_single_intervention_default_seed702/`、`runs/m13_stage5_single_intervention_mission_seed702/`、`runs/m13_stage5_single_intervention_unseen_seed702/`、`runs/m13_stage5_single_intervention_safety_calibration_seed702/`、`runs/m13_stage5_filtered_replacement_replay_default_seed702/`、`runs/m13_stage5_filtered_replacement_replay_mission_seed702/`、`runs/m13_stage5_filtered_replacement_replay_unseen_seed702/`、`runs/m13_stage5_relation_evidence_filtered_default_seed702/`、`runs/m13_stage5_relation_evidence_filtered_mission_seed702/`、`runs/m13_stage5_relation_evidence_filtered_unseen_seed702/`、`runs/m13_stage5_filtered_runtime_replacement_cost_default_seed702/`、`runs/m13_stage5_filtered_runtime_replacement_cost_mission_seed702/`、`runs/m13_stage5_filtered_runtime_replacement_cost_unseen_seed702/`、`runs/m13_hetero_v2_advnorm_vcoef01_confirm20_holdout_default_seed702/`、`runs/m13_hetero_v2_advnorm_vcoef01_confirm20_holdout_mission_seed702/`、`runs/m13_hetero_v2_advnorm_vcoef01_confirm20_holdout_unseen_seed702/`、`runs/m13_stage5_relation_evidence_filtered_holdout_default_seed702/`、`runs/m13_stage5_relation_evidence_filtered_holdout_mission_seed702/`、`runs/m13_stage5_relation_evidence_filtered_holdout_unseen_seed702/`、`runs/m13_stage5_filtered_runtime_replacement_cost_holdout_default_seed702/`、`runs/m13_stage5_filtered_runtime_replacement_cost_holdout_mission_seed702/`、`runs/m13_stage5_filtered_runtime_replacement_cost_holdout_unseen_seed702/`
- 第二 train seed703、init-fix、advantage-baseline、policy-gap 与 target-oracle 诊断产物：`runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed703/`、`runs/m13_dynamic_advnorm_vcoef01_confirm20_seed703/`、`runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/`、`runs/m13_hetero_v2_advnorm_vcoef01_initfix20_default_seed703/`、`runs/m13_hetero_v2_advnorm_vcoef01_initfix20_mission_seed703/`、`runs/m13_hetero_v2_advnorm_vcoef01_initfix20_unseen_seed703/`、`runs/m13_hetero_v2_advnorm_advnone_vcoef01_seed703/`、`runs/m13_hetero_v2_advnorm_advnone_vcoef01_default_seed703/`、`runs/m13_hetero_v2_advnorm_advnone_vcoef01_mission_seed703/`、`runs/m13_hetero_v2_advnorm_advnone_vcoef01_unseen_seed703/`、`runs/m13_stage4_true_unseen_policy_gap_seed703/`、`runs/m13_stage4_true_unseen_policy_gap_tiebreak_seed703/`、`runs/m13_stage4_true_unseen_policy_gap_target_seed703/`、`runs/m13_stage4_target_oracle_probe_seed703/`、`runs/m13_stage4_target_oracle_single_intervention_seed703/`、`runs/m13_stage4_target_oracle_batch_replay_seed703/`、`runs/m13_stage4_target_oracle_safety_calibration_seed703/`、`runs/m13_stage4_target_oracle_filtered_replay_seed703/`、`runs/m13_stage4_target_outcome_features_seed703/`、`runs/m13_stage4_target_candidate_ranking_seed703/`、`runs/m13_stage4_target_ranker_training_seed703/`、`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_unseen_seed703/`、`runs/m13_stage4_target_candidate_ranking_topk10_seed703/`、`runs/m13_stage4_target_ranker_training_topk10_seed703/`、`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703/`、`runs/m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_unseen_seed703/`、`runs/m13_stage4_target_oracle_probe_topk10_ep4_seed703/`、`runs/m13_stage4_target_oracle_single_intervention_topk10_ep4_seed703/`、`runs/m13_stage4_target_oracle_batch_replay_topk10_ep4_seed703/`、`runs/m13_stage4_target_outcome_features_topk10_ep4_seed703/`、`runs/m13_stage4_target_candidate_ranking_topk10_ep4_seed703/`、`runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/`、`runs/m13_stage4_target_ranker_replacements_topk10_ep4_temporal_seed703/`、`runs/m13_stage4_target_ranker_replay_topk10_ep4_temporal_seed703/`、`runs/m13_stage4_target_ranker_replacements_topk10_ep4_exact_seed703/`、`runs/m13_stage4_target_ranker_replay_topk10_ep4_exact_seed703/`、`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_target_ranker_temporal_seed703/`、`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_target_ranker_exact_seed703/`、`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_default_seed703/`、`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_mission_seed703/`、`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_unseen_seed703/`、`runs/m13_stage5_relation_evidence_filtered_default_seed703/`、`runs/m13_stage5_relation_evidence_filtered_mission_seed703/`、`runs/m13_stage5_relation_evidence_filtered_unseen_seed703/`、`runs/m13_stage5_filtered_runtime_replacement_cost_default_seed703/`、`runs/m13_stage5_filtered_runtime_replacement_cost_mission_seed703/`、`runs/m13_stage5_filtered_runtime_replacement_cost_unseen_seed703/`。
- Target-ranker holdout/cross-checkpoint/source/transfer 产物：`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed703/`、`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1804_target_ranker_temporal_seed703/`、`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1804_target_ranker_exact_seed703/`、`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1805_unseen_seed703/`、`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1805_target_ranker_temporal_seed703/`、`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1805_target_ranker_exact_seed703/`、`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1806_unseen_seed703/`、`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1806_target_ranker_temporal_seed703/`、`runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1806_target_ranker_exact_seed703/`、`runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed702/`、`runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_target_ranker_temporal_seed702/`、`runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_target_ranker_exact_seed702/`、`runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1805_unseen_seed702/`、`runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1805_target_ranker_temporal_seed702/`、`runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1805_target_ranker_exact_seed702/`、`runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_unseen_seed702/`、`runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_target_ranker_temporal_seed702/`、`runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_target_ranker_exact_seed702/`、`runs/m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_holdout1804_unseen_seed702/`、`runs/m13_stage4_target_oracle_probe_topk10_ep4_seed702_source1804/`、`runs/m13_stage4_target_ranker_transfer_temporal_seed703_to_seed703_holdouts/`、`runs/m13_stage4_target_ranker_transfer_exact_seed703_to_seed703_holdouts/`、`runs/m13_stage4_target_ranker_transfer_temporal_seed703_to_seed702_crosscheckpoint/`、`runs/m13_stage4_target_ranker_transfer_exact_seed703_to_seed702_crosscheckpoint/`、`runs/m13_stage4_target_ranker_training_topk10_ep4_seed703_signature_sweep/`、`runs/m13_stage4_target_ranker_transfer_signature_sweep_seed703_to_seed703_holdouts/`、`runs/m13_stage4_target_ranker_transfer_signature_sweep_seed703_to_seed702_crosscheckpoint/`。
- Target-ranker feature-support / score-calibration / learned-ranker / source-mining / actor-drift 产物：`runs/m13_stage4_target_ranker_feature_support_seed703_to_seed703_holdouts/`、`runs/m13_stage4_target_ranker_feature_support_seed703_to_seed702_crosscheckpoint/`、`runs/m13_stage4_target_ranker_feature_support_replacements_score_only_seed702/`、`runs/m13_stage4_target_ranker_feature_support_single_intervention_score_only_seed702_1806/`、`runs/m13_stage4_target_score_calibration_seed703_to_seed703_holdouts/`、`runs/m13_stage4_target_score_calibration_seed703_to_seed702_crosscheckpoint/`、`runs/m13_stage4_target_score_calibration_single_intervention_seed702_1806/`、`runs/m13_stage4_target_learned_ranker_seed703_to_seed703_holdouts/`、`runs/m13_stage4_target_learned_ranker_seed703_to_seed702_crosscheckpoint/`、`runs/m13_stage4_target_learned_ranker_seed703_to_seed702_holdout1806/`、`runs/m13_stage4_target_learned_ranker_single_intervention_seed702_1806/`、`runs/m13_stage4_target_source_mining_seed702/`、`runs/m13_stage4_target_source_mining_seed702_eval1802/`、`runs/m13_stage4_actor_critic_drift_audit/`。
- 判定：Stage 5 仍停在 Hold；Stage 4 已完成 initialization robustness partial repair，并已排除 normalized policy advantage 中 critic baseline 是单独主因。true unseen residual gap 已进一步定位：init-fix/advnone 先发生 role/action drift，action-aware tie-break 可部分恢复 action/intent，但剩余差距主要是 target ranking drift。target-oracle replay 证明 target 子问题能恢复一半 residual gap；target-outcome feature audit 证明 top-k、score gap、host role、step bucket、single-step harmful signature 都不足以直接部署；candidate-level audit 证明 top-3 logged candidates 有覆盖缺口且简单 selector 会命中 mixed helpful/harmful；topk10 coverage repair 将 oracle coverage 提到 84/84，topk10 ep4 进一步让 single-helpful split ranker 出现 7/8 positive hit 且 unsafe/unknown 为 0，ranker-selected replacement replay 在 4-episode 口径下给出 +5.0 mean delta、fallback 0、safety/traffic 0。evaluation-only target selector 又在 closed-loop eval 中把 temporal/exact return 从 -15.0 提到 -10.0，selector 各触发 21 次，traffic/safety 0。三个 seed703 holdout eval seeds 中，temporal-role-rank 聚合 mean return 从 baseline -22.08 提到 -10.83，且每个 seed 都改善；exact-target-temporal 聚合为 -18.75，并在 seed1806 退化为 no-op。但 cross-checkpoint seed702 迁移中 temporal/exact selected 0、聚合 return 与 baseline 同为 -21.25，说明当前 ranker signatures 不能跨 train checkpoint 迁移。进一步的 seed702 train-specific source 也未产生可用 oracle：dynamic source 在 seed1804 上 mean return -78.75，显著差于 Hetero baseline -30.0，target drift 14 rows 且全部不在 baseline top-10。transfer coverage 诊断把失败原因细化为 action/target distribution shift：seed703 holdouts 每 run eligible 304/380 且有 3-9 个 signature match，seed702 每 run eligible 76/380 且 usable signature matches 为 0。Signature/history/profile/feature-support/score-calibration/learned-ranker audits 又把“是否只是 temporal/exact 太窄”“是否缺 recent history”“是否 selector 漏掉可用 profile”“是否 broader backoff/scorecard/linear ranker 可直接覆盖”逐一排除：seed703 下宽松或粗粒度 features 有分布内 support，但 mixed/unsafe/unknown 很多；seed702 下 semantic features clean support 为 0。`score_only` 负对照 replay 显示唯一 clean backoff signal 只会产生 13 个 neutral local interventions，score calibration replay 是 14/14 clean neutral，learned-ranker replay 是 18/18 clean neutral，mean delta 全为 0.0。现成 source mining 又确认 37 个 seed702 候选 pair 全部 usable 0。actor/critic drift audit 进一步显示 seed703 init-fix actor-path drift 不是大规模异常，但 seed702 old confirm provenance 不够干净。该结果支持继续研究更强的 source/标签设计或 conservative update 诊断，但不是 actor Go：batch-positive 标签仍过宽，且尚无跨 train seed / cross-ranker-source positive evidence。下一步不应直接进入 actor 或 HGT/R-GCN，而应补 clean checkpoint provenance、主动新采 seed702 正向 source、强化 outcome labels，或做 frozen/lower-policy-loss update 小门。Stage 6 selective actor integration 仍未放权。
- 最新 holdout eval seed1805/1806 复核：seed1805 baseline -21.25、temporal -8.75、exact -16.25；seed1806 baseline -28.75、temporal -12.50、exact -28.75。temporal/exact 在新增两 seed 上 selected 42/21 rows，unsafe skips 66/17，traffic-control/safety failure 全为 0。这把 target-ranker 证据从首个 holdout seed pass 推进到三 holdout seed temporal pass，但仍共享同一 train seed703 checkpoint 与 seed1803 ranker source，因此 Stage 6 actor action head、learned replacement-cost gate 和 HGT/R-GCN-lite 继续暂停。

## 阶段目标

| 阶段 | 目标 | 当前状态 | Go/No-Go 证据 |
| --- | --- | --- | --- |
| 0 封存旧主线 | M8 dynamic 继续作为 fallback；M9-M12 旧 hetero/relation No-Go 不被改写 | 已完成 | 历史 M8-M12 聚合和决策日志 |
| 1 Cyber entity graph schema v2 | 显式记录 host/subnet/agent/mission/traffic relation 的节点、边、类型和元数据 | 已完成首版 | `hetero_entity_v2`、relation masks、`tests/test_graph_builder.py` |
| 2 Counterfactual relation audit | 在冻结 checkpoint 上比较 full v2 与 no-host/no-agent/no-mission/no-traffic/subnet-only | 已完成 smoke + targeted audit | `counterfactual_audit.jsonl`、`counterfactual_summary.csv`、`action_change_audit.md` |
| 3 Explainable risk layer | 输出 relation-ranked risk/explanation，不直接控制 actor | 已完成最小原型并通过 action-changing gate | `hetero_risk.py`、audit JSONL `relation_explanations`、`runs/m13_hetero_v2_action_change_audit_targeted/` |
| 4 Critic-only integration | 让 hetero graph 先进入 critic/auxiliary risk head | seed702 confirm Go；seed703 init-fix 后 partial repair；advantage-baseline none 未改善；policy-gap 已定位 role/action 与 target drift；target oracle 证明可恢复但不可直接部署；target-outcome、candidate-level、ranker-training、topk10 ep4、ranker-selected replay、evaluation-only selector 与 seed703 holdout eval seeds 证明 target 修复已有 closed-loop 正向信号；cross-checkpoint seed702 迁移为 no-op，seed702 train-specific dynamic source 又明显差于 Hetero baseline，transfer/signature/history/profile/feature-support sweep 显示 seed702 usable semantic support 为 0；`score_only` 负对照 replay 全 neutral，因此仍不能视为跨 train seed Go | seed702 Hetero confirm20 default/mission/unseen 为 0.0/0.0/-2.5，dynamic 为 -2.5/-17.5/-30.0；旧 seed703 Hetero 为 -52.5/-52.5/-90.0 且 traffic-control 约 0.53；初始化隔离后 seed703 Hetero 为 -5.0/0.0/-30.0、traffic-control 0、safety 0；`--graph-advantage-baseline none` 仍为 -5.0/0.0/-30.0；policy-gap 显示 init-fix/advnone 相比 dynamic 的 `action_type_changed_rate=0.363`、`target_changed_rate=0.595`；action-aware tie-break 可把 unseen 提到 -15.0；target-oracle batch replay mean delta +7.5，但 local filtered replay only +2.5；topk10 ep4 为 168 rows、single 8 helpful/6 harmful/154 neutral、batch delta +8.75，single-helpful temporal/exact split ranker positive hit 7/8 且 unsafe/unknown 0；ranker replay temporal/exact 均 20 applied、4-episode mean delta +5.0、fallback/safety/traffic 0；evaluation-only temporal/exact selector seed1803 均 mean return -10.0、selected 21 rows、traffic/safety 0；seed703 holdout seeds1804/1805/1806 聚合 baseline -22.08、temporal -10.83、exact -18.75，traffic/safety 全 0；seed702 cross-checkpoint 聚合 baseline/temporal/exact 均 -21.25、selected 0；seed702 source1804 dynamic -78.75 vs Hetero -30.0，rank-gap 14 rows、top-k coverage 0；transfer audit seed703 eligible 304/380 and selected 6-9，seed702 eligible 76/380 and selected 0；signature sweep 中 seed703 role_rank selected 152 但 unsafe/unknown 风险上升，seed702 全部 11 signatures selected 0；feature-support 中 seed702 semantic feature usable 0、score_only 仅 13 rows；score_only single-intervention applied 13/13、neutral 13、mean delta 0.0；batch-positive 仍过宽 |
| 5 Relation-gated intent | 只让被证明有用的 relation 影响对应 intent | 已实现默认关闭 router、pure gate audit、10-update pilot、20-update confirm、margin gate、evidence trigger、relation-evidence selection-router 诊断、replacement-safety target builder、transition/context calibration、state/relation context snapshot logging、context-rich audit、single-intervention replacement audit、local temporal safety calibration、filtered-replacement replay、runtime filtered relation-router、holdout eval seed 复核和第二 train seed703 复核；当前 Hold | pure gate audit 270 rows 中 19 intent/action changes、48 unsafe suppressions、BlockTrafficZone 0；但 static 与 evidence trigger 的 20-update confirm 都退回 entropy 1.259/1.296/1.259、collapse 4/4/4；runtime filtered router 在 seed702 首组与 holdout eval seed 上 delta/safety 均为 0；seed703 filtered router replacement 12/11/5、harmful 0、delta 0、safety 0，但无法修复 Hetero checkpoint 相对 dynamic 的 return 退化；通过多 seed stability 前不能进入 learned gate/Stage 6 |
| 6 Selective actor integration | 仅开放通过 gate 的 relation 到 action head | 未开始 | 需保持 safety failure 为 0 |
| 7 图模型升级 | 必要时再比较 typed MLP/R-GCN-lite/HGT-lite | 未开始 | 只有 simple encoder 表达不足时才做 |
| 8 论文级 confirm | 最小矩阵确认 Hetero v2 是否能替代主线 | 未开始 | 必须通过前面 gate |

## 当前实现

`graph_mode` 新增以下 v2 入口：

- `hetero_entity_v2`
- `hetero_entity_v2_no_host`
- `hetero_entity_v2_no_agent`
- `hetero_entity_v2_no_mission`
- `hetero_entity_v2_no_traffic`
- `hetero_entity_v2_subnet_only`

`EntityGraph.agent_context` 现在提供：

- `schema_version`
- `node_type_counts`
- `relation_type_counts`
- `relation_mask`
- `disabled_relation_types`
- `node_type_by_id`
- `node_metadata_by_id`
- `edge_relation_types`
- `edge_type_by_id`
- `edge_metadata`
- `host_to_subnet`
- `subnet_mission_priority`
- `agent_responsible_subnets`
- `traffic_relations`
- `action_target_hints`

`src/cage4_eahmarl/envs/hetero_risk.py` 新增最小解释层：

- `relation_risk_explanations(agent_context)`
- `top_relation_explanations(agent_context, limit=5)`

该层只读取 graph metadata，按 relation type 生成 score 和 reasons，不把分数反馈给 actor/critic。`scripts/audit_hetero_relation_counterfactual.py` 现在会为每条 counterfactual row 写入 `relation_explanations`，供人工检查 action-changing rows。

Stage 4 新增 critic-only 接口：

- `scripts/train.py --critic-graph-mode`
- `scripts/train.py --critic-graph-encoder`
- `scripts/train.py --critic-risk-aux-coef`
- `scripts/train.py --graph-advantage-baseline`
- `scripts/evaluate.py --critic-graph-mode`
- checkpoint fields：`critic_graph_mode`、`critic_graph_encoder`、`critic_risk_aux_coef`

默认 `critic_graph_mode=same` 时旧行为不变。只有显式设置 `--critic-graph-mode hetero_entity_v2` 时，训练转移会额外保存 `critic_node_features`、`critic_edge_index`、`critic_edge_features`，并传入 policy 的 value-side graph 分支。actor intent/action logits 仍由原 `--graph-mode` 产生；当前 Stage 4 smoke 使用的是 actor `dynamic` graph + critic `hetero_entity_v2` graph。

`--critic-risk-aux-coef` 会启用三维 auxiliary target：

- mission risk：当前 graph 中最大 subnet mission priority；
- critical traffic risk：mission-critical / blocked / policy-disallowed traffic relation 风险；
- responsibility signal：当前 agent 负责区域中的最高 mission priority。

`--critic-risk-aux-target-mode` 默认 `metadata`，即上述旧 target。`return_risk` 模式将 target 改为 `[reward-to-go risk, immediate reward risk, metadata traffic risk]`，`metadata_return_risk` 保留 mission/traffic metadata 并把第三维替换为 reward-to-go risk，`temporal_return_risk` 拆成 future/immediate/nonzero return risk，`event_risk` 使用 selected action metadata 预测 negative reward、selected penalty 与 traffic action events。`--critic-risk-aux-return-scale` 控制负 return 到 0-1 risk 的缩放。该开关只用于 Stage 4 critic-side 诊断。

该 auxiliary head 只读取 value-side `critic_features`，不向 actor intent/action head 注入 Hetero v2。

`--graph-advantage-baseline` 默认 `critic`，保持 `advantage = return - value` 的旧口径；`none` 使用 reward-to-go 作为 policy advantage raw source，主要用于区分 true unseen 退化是否来自 critic baseline。seed703 `advnone` 诊断与 init-fix 结果基本一致，因此该开关保留为诊断工具，不构成 Go 修复。

`scripts/analyze_target_outcome_features.py` 在 `analyze_target_rank_gap.py` 之后追加 target-ranking/outcome 特征诊断：把 target rank rows、single-intervention rows 和 batch replay rows 按 episode/step/agent/candidate action 对齐，解析 baseline/candidate target 的 host role、subnet、rank bucket、score-delta bucket、step bucket，并输出 `target_outcome_rows.csv`、`target_outcome_group_summary.csv`、`target_outcome_policy_summary.csv` 与 `target_outcome_feature_audit.md`。当前 seed703 true unseen 结果显示 simple feature gate 不足以部署 target 修复：candidate-in-top-k 反而包含全部 4 个 harmful rows，rank_missing 包含 3 个 helpful rows；因此该脚本只作为下一步 target-ranking/outcome-aware learner 的数据审计入口，不参与训练或 actor 控制。
`scripts/analyze_target_candidate_ranking.py` 继续把 target outcome rows 展开成 candidate-level ranking dataset：每个 drift slot 读取 baseline `adjusted_top_actions` 中同 action-type target candidates，标记 baseline-selected、dynamic oracle target、logged-vs-missing oracle、rank/score/role/subnet features，并评估 `keep_baseline`、`top_logged_alternative`、`user_host_logged_alternative`、`server_to_user_logged` 等简单 selector 的 oracle hit 与 known helpful/harmful 命中。当前 seed703 结果显示 oracle in logged top-k rate 为 0.786，candidate set 足以支持 logged-candidate ranker；但 `top_logged_alternative` 虽 hit 0.690，也命中全部 4 个 harmful oracle rows，因此简单 rank/role selector 仍不能部署。
`scripts/analyze_target_ranker_training_targets.py` 将 candidate-level rows 进一步转为 outcome-aware target-ranker 标签：`single_helpful_only` 只把 logged oracle 的 helpful single-intervention 作为正样本；`batch_positive_safe` 把 batch-positive 且非 single-step harmful 的 logged oracle 当弱正样本；missing oracle 始终只作为 coverage gap / upper bound。脚本用 leave-one-episode-out signature ranker 评估是否能在不选择 known harmful 的前提下恢复正样本。当前 seed703 结果为 single helpful logged 1、helpful missing 3、harmful logged 4；所有 signature ranker positive hit 为 0，说明当前 logged top-k/outcome 数据还不足以训练可部署 target ranker。
`scripts/evaluate.py --action-selection-topk` 已可直接扩大 action-selection 日志候选宽度，不改变 selected action。seed703 topk10 复核把同一 checkpoint / seed 的 oracle target coverage 从 66/84 提到 84/84，证明前一轮 missing oracle 主要是日志 top-k 太窄。随后 topk10 ep4 outcome expansion 将 drift rows 扩到 168，single-intervention 变为 8 helpful / 6 harmful / 154 neutral，batch replay mean delta +8.75；`single_helpful_only` temporal/exact split ranker positive hit 达到 7/8 且 unsafe/unknown 0。该信号支持继续 offline ranker validation，但 batch-positive 模式仍选中过多 neutral/unknown，不能直接闭环 actor。
`scripts/build_target_ranker_replacements.py` 将 `target_ranker_rows.csv` 中的 leave-one-split ranker decisions 导出为 replay-compatible target replacement rows。它支持 `single_helpful_only` / `batch_positive_safe` 目标、`split_signature_ranker` / `oracle_upper_bound` policy 和当前 `SIGNATURES` 中的 role/rank/target variants，输出 `ranker_replacement_rows.csv`、decision/split/summary CSV 和 Markdown audit。当前 topk10 ep4 temporal/exact ranker 各导出 20 个 target replacements，均不含 known harmful 或 unknown selection；2026-05-30 signature sweep 显示宽松 variants 只适合离线 coverage 诊断，不能直接替代 temporal/exact selector。
`scripts/evaluate.py` 进一步新增默认关闭的 evaluation-only target-ranker selector：`--target-ranker-rows`、`--target-ranker-target-mode`、`--target-ranker-signature`、`--target-ranker-split-field` 和 `--target-ranker-allowed-action-types`。只有显式传入 ranker rows 时才会在 `_select_with_preference` 后、mediator 前，从当前 `adjusted_top_actions` 中选择同 action-type、非 baseline target 的候选；默认 action-type 白名单为 `Analyse,DeployDecoy`，避免 traffic relation 误放权。当前 split 值存在于训练表时使用 leave-one-split signature，当前 split 不存在时使用 all rows；positive/unsafe 冲突会作为 unsafe skip。日志写出 `target_ranker_enabled`、`target_ranker_selected`、signature key/fields、baseline/candidate target、rank bucket、score delta bucket、unsafe skips 和 split policy。topk10 ep4 temporal/exact closed-loop eval 均将 mean return 从 -15.0 提到 -10.0，traffic/safety 为 0；holdout eval seeds1804/1805/1806 聚合中 baseline -22.08、temporal -10.83、exact -18.75，traffic/safety 全为 0；temporal 每个 holdout seed 都改善，exact 在 seed1806 no-op。这是 evaluation-only selector 小门，不是训练期 actor target head。

Stage 5 新增 relation-gated intent 接口：

- `scripts/train.py --relation-intent-gate-coef`
- `scripts/train.py --relation-intent-gate-margin`
- `scripts/train.py --relation-intent-gate-trigger-mode`
- `scripts/train.py --relation-intent-gate-graph-mode`
- `scripts/evaluate.py --relation-intent-gate-coef`
- `scripts/evaluate.py --relation-intent-gate-margin`
- `scripts/evaluate.py --relation-intent-gate-trigger-mode`
- `scripts/evaluate.py --relation-intent-gate-graph-mode`
- `scripts/evaluate.py --intent-selection-mode relation_evidence`
- checkpoint fields：`relation_intent_gate_coef`、`relation_intent_gate_margin`、`relation_intent_gate_trigger_mode`、`relation_intent_gate_graph_mode`

默认 `coef=0.0`，旧行为保持不变。`relation_intent_gate_graph_mode` 默认 `same`；当设置为 `hetero_entity_v2` 时，actor graph 可继续使用 `dynamic`，gate 只额外读取 Hetero v2 metadata 生成 intent logits bias。PPO update 使用 rollout 中存储的 `relation_intent_gate_bias`，保证采样和更新的 intent log-prob 口径一致。
`relation_intent_gate_margin` 默认 0；大于 0 时，若原始 intent probability top1-top2 margin 超过阈值，则本步 relation bias 被抑制，并在 action log 中写入 `relation_intent_gate_suppressed_by_margin`。当前该开关只是诊断工具，还没有形成 Stage 5 Go 证据。
`relation_intent_gate_trigger_mode` 默认 `metadata`，保持历史 static gate 行为。`evidence` 模式只让 host alert、subnet blocked state、currently blocked traffic 等动态证据触发 host/mission/agent 正向 bias；不再把静态 `comms_policy_blocked_mean` 当成 gate 证据。该模式能显著降低 gate active rows，但 20-update confirm 仍未过 Stage 5。
`intent_selection_mode=relation_evidence` 是冻结 checkpoint 的选择层 router 诊断：它不把 relation bias 直接加进 logits，而是在低 margin candidate intents 中按正向 dynamic evidence 和 action-score 竞争性做 deterministic tie-break。第一版证明过强 relation 选择会伤害 return；第二版加 action-score 过滤后成为 no-op，因此仍不是 Stage 5 Go。
`scripts/analyze_relation_replacement_cost.py` 会对齐 baseline run 与 relation-router candidate run 的 `action_selection.jsonl`，输出 `replacement_rows.csv`、`replacement_summary.csv`、`replacement_safety_targets.csv`、`replacement_transition_summary.csv` 和 `replacement_cost_audit.md`，用于把 relation-driven intent/action 替换映射到 episode-level return delta 与 replacement-safety target。`replacement_safety_targets.csv` 记录 relation reason flags、gate bias delta、selection score delta、traffic/host action introduced/removed、`replacement_safe_target` 和 `replacement_cost_target`；`replacement_transition_summary.csv` 按 intent/action transition 汇总 harmful rows、safe rate 和建议。该脚本当前只用于离线 learned replacement-cost target，不参与训练或 actor 控制。
`scripts/calibrate_relation_replacement_safety.py` 在这些 target CSV 上拟合 transition-level replacement unsafe risk，并做 leave-one-scenario-out calibration。当前结果是：default/mission harmful rows 可被全部抓住，但 default/mission safe rows 与 unseen 全部 neutral rows 也被误抑制，说明 transition-only scorer 不能直接成为 gate；后续 scorer 必须加入动态 relation/context feature。
`scripts/calibrate_relation_replacement_context_safety.py` 进一步使用 relation flags、traffic gate、intent margin、gate margin、selection score delta 和 action introduced/removed 等 context signature 做校准。当前结果是 default 漏掉 6/11 harmful rows，mission 抑制 7/9 safe rows，unseen 20/20 neutral rows 仍被误抑制；`context_signature_conflicts.csv` 显示多个签名同时包含 safe 与 unsafe rows。结论是现有日志特征仍不足，必须补更细的 state/relation context。
`scripts/evaluate.py` 现在会为 action-selection 日志写出 `relation_context_snapshot`，压缩记录 host alert load、subnet blocked/policy state、mission priority、agent responsible subnet state、blocked traffic relation counts 和 critical traffic counts。新增 `intent_selection_mode=relation_evidence_audit`，用于 evaluation-only 复现 v1-like relation evidence selection：它要求正向 relation evidence，但不执行 action-score 竞争性过滤，因此只用于生成 replacement target，不可作为部署/actor gate。`scripts/analyze_relation_replacement_cost.py` 会把 snapshot 转成 `context_*` target columns，并额外写出 baseline/candidate adjusted action top-k gap、selected adjusted score、selected candidate rank、`episode_replacement_count`、`replacement_attribution_confidence` 和 `replacement_cost_target_per_replacement`。`scripts/calibrate_relation_replacement_context_safety.py` 已将 context fields 加入 signature feature list。context-rich 三场景重跑后，calibration 仍过度抑制 safe/neutral rows，且 harmful labels 低置信。
`scripts/audit_relation_single_intervention.py` 进一步把 replacement target 转成局部反事实 replay：每个 episode 先按 baseline `final_action` open-loop 重放，再逐 row 单独注入一次 candidate action，其余动作保持 baseline；输出 `single_intervention_rows.csv`、`single_intervention_summary.csv`、`baseline_replay_episodes.jsonl` 和 `single_intervention_audit.md`。该脚本会记录 target action 是否在 baseline 状态可用、是否实际 applied、后续是否发生 open-loop fallback、single-intervention return delta、preference/safety rates，并透传 relation/context features。当前三场景结果证明 default/mission 的 multi-replacement cost episode 中确有一个局部有害 replacement，但也证明现有 context 仍不能区分同类 harmful/neutral rows；下一步应做 temporal/outcome-aware replacement-safety target 或更强 local causal learner。
`scripts/calibrate_relation_single_intervention_safety.py` 读取这些 single-intervention rows，构造 local temporal signatures：agent、intent/action transition、normalized action label、exact step 和 step bucket。它采用 conservative unknown-safe prior，只 suppress 训练场景中出现过、无 safe conflict 且有正成本的 signature。当前 leave-one-scenario-out 结果为 default/mission/unseen accuracy 1.0/1.0/1.0，harmful caught 2/2，safe suppressed 0/24。该结果只支持下一步 filtered-replacement replay 或 learned target 设计，不直接放权 actor。
`scripts/audit_relation_filtered_replacement_replay.py` 将上述 risk table 用作 evaluation-only suppressor：baseline open-loop replay 中执行所有未命中 unsafe signature 的 relation replacements，命中 unsafe signature 的 replacement 回退 baseline。`--include-all-baseline-episodes` 可把没有 replacement 的 baseline episodes 计入 summary 均值，避免只统计 target episodes。当前 default/mission 各 suppress 1、attempt/apply 9、mean delta 0.0；unseen suppress 0、apply 6，mean delta 0.0；fallback rows 均为 0。这证明 local suppressor 可以在不清空 relation intervention 的情况下去掉已知 harmful pattern，但还没有经过训练期或第二 seed confirm。topk10 ep4 target-ranker replay 复用该脚本，temporal/exact target replacements 均 applied 20/20、4-episode mean delta +5.0、fallback 0。
`scripts/evaluate.py` 进一步新增 `--relation-replacement-signature-risk` 与 `--relation-replacement-safety-cost-threshold`，把同一 risk table 接入 runtime `relation_evidence` / `relation_evidence_audit` selection path。只有当 relation router 选择了非 argmax intent/action 时，评估才计算 baseline argmax intent/action 的 local temporal signature；命中 unsafe/no-safe-conflict signature 时，本步回退到 baseline intent/action，并写出 `relation_replacement_safety_enabled`、`relation_replacement_safety_suppressed`、`relation_replacement_signature_key`、`relation_replacement_risk_*` 和 baseline/candidate intent/action fields。首组 eval seed 中 default/mission 闭环各 suppress 1 次、保留 7 个最终 relation replacements，unseen suppress 0、保留 6 个；holdout eval seed1702/1802 中 default/mission 各 suppress 1、保留 4 个最终 replacements，unseen suppress 0、保留 7 个；两组三场景 replacement-cost audit mean delta 均为 0，safety failure 为 0。该 runtime suppressor 仍是 evaluation-only，不参与训练 rollout，也不允许直接进入 action head。

## Smoke Audit 结果

本轮使用已有 seed702 `hetero_entity` simple checkpoint，不启动新训练：

```text
runs/m9_hetero_final_gate_train_graph_hmarl_graph_hmarl_hetero_entity_simple_seed702/checkpoint.pt
```

运行设置：

- `episodes=1`
- `episode_steps=2`
- `default_eval seed=1701`
- `mission_preference_shift seed=1701`
- `unseen_seed_eval seed=1801`
- `preference_mode=history_soft`

三个 smoke run 合计 90 条 counterfactual records。按 graph mode 聚合后的主要信号：

| graph_mode | records | intent changed | action changed | mean intent L1 | 当前解释 |
| --- | ---: | ---: | ---: | ---: | --- |
| `hetero_entity_v2` | 15 | 0.000 | 0.000 | 0.000 | full v2 baseline 正常 |
| `hetero_entity_v2_no_agent` | 15 | 0.000 | 0.200 | 0.011 | agent-responsibility relation 会影响部分 action ranking |
| `hetero_entity_v2_no_host` | 15 | 0.200 | 0.200 | 0.058 | host relation 对部分 agent 的 intent/action 有可见影响 |
| `hetero_entity_v2_no_mission` | 15 | 0.000 | 0.200 | 0.011 | mission-subnet relation 会影响部分 action ranking |
| `hetero_entity_v2_no_traffic` | 15 | 0.000 | 0.000 | 0.008 | 当前短初始状态下 traffic relation 影响最弱 |
| `hetero_entity_v2_subnet_only` | 15 | 0.000 | 0.400 | 0.138 | 移除全部 hetero relation 会明显改变 action ranking |

default smoke 的局部信号：

- v2 full baseline 自身无变化，作为对照正常。
- `no_host` 对 `blue_agent_4` 触发 intent/action 变化，mean intent L1 为 0.118。
- `no_agent` 与 `no_mission` 均对 `blue_agent_2` 触发 action 变化。
- `subnet_only` 对 `blue_agent_2` 和 `blue_agent_4` 触发 action 变化，且 intent probability L1 最高可达 0.211。
- `no_traffic` 本轮未触发 action/intent 变化，说明 traffic relation 在这个极小 default smoke 中不是主导因素。

解释边界：这是每个场景 1 个 episode 的 smoke audit，而且当前 2-step run 只产生每个 agent 1 条有效 step 记录；它证明 relation mask 链路可运行且部分 relation 能扰动决策，不能证明 Hetero v2 性能优于 dynamic 主线，也不能证明对应 relation 应进入 actor。

## Targeted Action-Change Gate

随后将 audit 扩展为每场景 2 episodes、10 episode steps：

```text
runs/m13_hetero_v2_counterfactual_default_targeted_seed702/
runs/m13_hetero_v2_counterfactual_mission_shift_targeted_seed702/
runs/m13_hetero_v2_counterfactual_unseen_targeted_seed702/
runs/m13_hetero_v2_action_change_audit_targeted/
```

三场景合计 1620 条 counterfactual records，其中 action/intent changed rows 为 210。`scripts/analyze_hetero_relation_counterfactual.py` 将每条 masked row 与同一 agent/step 的 full-v2 explanations 配对，得到：

| 指标 | 数值 |
| --- | ---: |
| changed rows | 210 |
| top-explanation support | 154 |
| structural support | 56 |
| missing relation support | 0 |
| baseline traffic actions in changed rows | 102 |
| masked traffic actions in changed rows | 98 |
| dangerous masked traffic actions | 0 |

按 mask 聚合：

| graph_mode | changed rows | intent changed | selected traffic | dangerous traffic | 当前解释 |
| --- | ---: | ---: | ---: | ---: | --- |
| `hetero_entity_v2_no_agent` | 30 | 0 | 30 | 0 | agent responsibility 会改变 traffic target ranking |
| `hetero_entity_v2_no_host` | 56 | 54 | 2 | 0 | host relation 对 Investigate/Stabilize 有稳定影响 |
| `hetero_entity_v2_no_mission` | 30 | 0 | 30 | 0 | mission relation 会改变 traffic target ranking |
| `hetero_entity_v2_no_traffic` | 0 | 0 | 0 | 0 | 当前覆盖下 traffic relation 尚未成为直接扰动源 |
| `hetero_entity_v2_subnet_only` | 94 | 4 | 36 | 0 | 全部 hetero relation 移除会明显改变 action ranking |

Gate 判定：

- 可以进入 Stage 4 critic-only 设计和 seed702 小训练，因为 relation influence 可解释、无 missing support、无 dangerous traffic 增加。
- 当时不能进入 Stage 5/6，因为 agent/mission relation 已经能改变 `AllowTrafficZone` 的目标边；这些 relation 在 actor 侧必须先经过 relation-gated intent 和 traffic safety gate。后续 Stage 5 已以受限 relation gate 形式单独推进，仍未进入 action head。

## Stage 4 Critic-only Smoke

工程 smoke 使用：

```text
--algorithm graph_hmarl
--graph-mode dynamic
--critic-graph-mode hetero_entity_v2
--head-mode personalized
--seed 702
--updates 1
--rollout-steps 2
--episode-steps 5
```

训练 run：`runs/m13_hetero_v2_critic_only_smoke_seed702/`

- checkpoint metadata：`graph_mode=dynamic`、`critic_graph_mode=hetero_entity_v2`、`graph_encoder=simple`、`critic_graph_encoder=simple`
- state dict：包含 `critic_graph_encoder.*`
- 训练指标：`loss=4.6305`、`value_loss=5.9715`、`train_intent_entropy=1.7815`、`mean_train_intent_top1_margin=0.0870`

评估 run：`runs/m13_hetero_v2_critic_only_smoke_eval_seed702/`

- `mean_total_return=0.0`
- `mean_invalid_action_rate=0.0`
- `mean_mission_critical_block_rate=0.0`
- `mean_preference_block_violation_rate=0.0`
- `mean_traffic_control_action_rate=0.0`
- `mean_intent_prob_entropy=1.7805`

测试：

```text
py_compile: passed
tests/test_models.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py: 30 passed
```

解释边界：这是接口和安全日志 smoke，不是算法收益结论。它证明 `hetero_entity_v2` 可以被限制在 critic/value path 内，且旧 actor graph path 没有被迫改写；value/return 稳定性由下一节 10-update pilot 判定。

## Stage 4 Critic-only Pilot

Pilot 对比同 seed、同预算的两个训练：

- critic-only Hetero v2：`--graph-mode dynamic --critic-graph-mode hetero_entity_v2`
- dynamic control：`--graph-mode dynamic --critic-graph-mode same`

共同设置：

```text
--algorithm graph_hmarl
--head-mode personalized
--preference-mode history_soft
--seed 702
--updates 10
--rollout-steps 8
--episode-steps 20
```

训练稳定性：

| 方法 | loss_base mean | loss_base max | loss_base final | final train intent entropy |
| --- | ---: | ---: | ---: | ---: |
| critic-only Hetero v2 | 72.370 | 390.131 | 143.972 | 1.779 |
| dynamic control | 478.648 | 2129.659 | 9.751 | 1.775 |

短评估：default / mission shift 使用 seed1701，true unseen 使用 seed1801；每个场景 2 episodes x 20 steps。

| 方法 | default return | mission return | unseen return | traffic-control rate | safety failure | selected intent entropy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| critic-only Hetero v2 | -2.5 | -2.5 | -30.0 | 0.0 / 0.0 / 0.0 | 0 | 0.978 / 1.013 / 0.985 |
| dynamic control | 0.0 | 0.0 | -27.5 | 0.2 / 0.2 / 0.2 | 0 | 1.712 / 1.741 / 1.712 |

Gate 判定：

- 正向：critic-only Hetero v2 的 `loss_base` spike 明显小于 dynamic control；评估中 invalid、mission-critical block、preference violation 均为 0；traffic-control action rate 从 0.2 降到 0。
- 负向：return 没有优于 dynamic control；selected intent entropy 低于 control，说明 critic-only 通过 advantage 影响 actor 更新后，策略更保守但没有形成更清晰的多 intent 分工。
- 结论：Stage 4 为 Hold / partial Go。后续 auxiliary risk head ablation 与 frozen-actor/off-policy value diagnostic 均已完成且 No-Go；可以继续做 critic-only value normalization、reward target calibration、frozen-critic diagnostic 或更保守的 risk target 复核；不能进入 relation-gated intent 或 actor selective integration。

## Stage 4 Auxiliary Risk Head Ablation

新增 `critic_aux_head` 后，比较 `--critic-risk-aux-coef 1.0` 与 `0.1`：

| 方法 | loss_base mean | loss_base max | aux loss mean | default return | mission return | unseen return | selected intent entropy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| critic aux coef 1.0 | 408.328 | 2475.943 | 0.0718 | -2.5 | -2.5 | -30.0 | 1.088 / 1.088 / 1.088 |
| critic aux coef 0.1 | 408.324 | 2475.943 | 0.0722 | -2.5 | -2.5 | -30.0 | 1.088 / 1.088 / 1.088 |

读法：

- auxiliary risk head 的训练信号有效，`critic_risk_aux_loss` 非零并写入 metrics/checkpoint。
- 相比 no-aux critic-only，selected intent entropy 从约 0.98-1.01 提高到 1.088，但仍显著低于 dynamic control 的 1.71-1.74。
- return 与 no-aux 相同，没有超过 dynamic control。
- `loss_base` spike 从 no-aux 的 max 390.131 反弹到 2475.943，说明当前 auxiliary 头没有稳定 value-side 训练。

判定：auxiliary risk head 在该轮为 No-Go；当时 Stage 4 仍 Hold，后续由 advantage-normalized value pilot 更新为 Go-to-confirm。

## Stage 4 Return-risk Auxiliary Target Reset

为测试旧 metadata aux target 是否过于静态，本轮新增 return-risk target，并先做 frozen actor smoke，再做 seed702 10-update pilot。

Smoke：

| run | actor drift | critic graph drift | critic head drift | eval return | safety |
| --- | ---: | ---: | ---: | ---: | --- |
| `m13_stage4_critic_aux_return_risk_smoke_seed702` | 0.0 | 0.00372 rel | 0.0108 rel | 0.0 | clean |

10-update pilot：

| 方法 | aux target | aux coef | default return | mission return | unseen return | safety | traffic-control | selected intent entropy |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: |
| `m13_stage4_critic_aux_return_risk_pilot_seed702` | return_risk | 0.1 | -2.5 | -2.5 | -30.0 | clean | 0.2 | 1.30-1.32 |

读法：

- return-risk aux target 工具链可用，`critic_risk_aux_loss` 非零，checkpoint/config/metrics 均记录 target mode。
- frozen smoke 证明在 `graph_policy_loss_coef=0.0` 下该目标只移动 critic path，不移动 actor path。
- 10-update pilot 未恢复 true unseen，且 default/mission 也低于 no-aux Stage 4 advnorm/vcoef0.1 confirm。

判定：简单 reward-to-go risk 不是足够的 critic objective reset。若继续 critic 分支，应转向 policy/checkpoint-conditioned outcome target、value calibration 或更结构化的 auxiliary decomposition；不能把 return-risk aux 当作 Stage 5/6 放权证据。

## Stage 4 Policy/Checkpoint Outcome Label Gate

为避免把单一 source-local exact clue 误判为可学习 gate，本轮新增 policy/checkpoint-conditioned outcome label builder。

| 输入 | rows | profiles | gate candidates | 读法 |
| --- | ---: | ---: | ---: | --- |
| active-only 1804-1808 | 280 | 34 | 0 | 单 policy/source label 下，要求 helpful 跨至少 2 个 run labels且 harmful=0，仍无 gate |
| active + top10 | 2332 | 126 | 0 | 两个 source labels 下，要求 helpful 跨两个 source labels，仍无 gate |

关键观察：

- `hetero702_active` 为 20 helpful / 170 harmful / 90 neutral，mean delta -3.25。
- `hetero702_top10` 为 2 helpful / 152 harmful / 1898 neutral，mean delta -1.591。
- Top10 no-harm positive 仍是 exact `DeployDecoy office_network_subnet_server_host_1 -> office_network_subnet_user_host_4`，helpful 只来自 top10 source。
- Active no-harm positive 仍是 exact `Monitor -> DeployDecoy operational_zone_b_subnet_server_host_3`，helpful 只来自 active source 且 helpful run label 不足。

判定：label builder 可用，但现有 active/top10 evidence 仍是 source-local exact clue。没有跨 policy/checkpoint/source clean-positive profile，因此不能启动 learned replacement-cost gate、runtime selector 或 Stage 6 actor action head。

## Stage 4 Critic Value Calibration Slice Gate

为区分“value head 只在 zero-return 状态更接近 0”与“真正学到 mission/unseen 非零风险”，本轮新增 strict nonzero-return calibration gate。

| 输入 | reference | expanded rows | summary rows | calibration candidates | 读法 |
| --- | --- | ---: | ---: | ---: | --- |
| old no-aux/aux value logs | `dynamic` | 4560 | 255 | 0 | zero-return slices 有局部改善，nonzero gate 无 candidate |
| advnorm value logs | `dynamic_norm` | 2280 | 78 | 0 | zero-return slices 有局部改善，nonzero gate 无 candidate |

Gate 条件：

- rows 至少 20；
- RMSE improvement 至少 0.05；
- MAE improvement 非负；
- candidate per-sample abs-error better rate 至少 0.55；
- `--require-nonzero-target` 下该 slice 全部为 nonzero reward-to-go target。

关键观察：

- Top improvements 大多来自 `return_target_bucket=target_zero`。
- Advnorm 中 `agent=blue_agent_4|return_target_bucket=target_zero` 的 Hetero MAE/RMSE improvement 约 0.47，但 nonzero rows 为 0。
- Nonzero target slices 没有同时满足 RMSE、MAE 和 better-rate gate。

判定：value calibration 工具链可用，但当前 evidence No-Go。不能把 zero-return calibration 写成 Stage 4 critic objective Go；若继续 critic 分支，应转向 nonzero-risk / temporal-return decomposition 或更结构化 auxiliary target。

## Stage 4 Frozen-Actor Value Diagnostic

新增 `scripts/diagnose_critic_value_offpolicy.py`，用 frozen behavior checkpoint 生成同一批状态、动作和 reward-to-go target，再让候选 checkpoint 只预测 value。该诊断用于回答：Stage 4 的 Hetero critic 是否在不改变 actor 行为的情况下更会估值。

候选：

- `dynamic`：`runs/m13_dynamic_critic_control_pilot_seed702/checkpoint.pt`
- `hetero_no_aux`：`runs/m13_hetero_v2_critic_only_pilot_seed702/checkpoint.pt`
- `hetero_aux1`：`runs/m13_hetero_v2_critic_aux_pilot_seed702/checkpoint.pt`
- `hetero_aux01`：`runs/m13_hetero_v2_critic_aux01_pilot_seed702/checkpoint.pt`

两个 frozen behavior 分布：

| run | behavior checkpoint | 场景 |
| --- | --- | --- |
| `m13_hetero_v2_value_offpolicy_diag_seed702` | dynamic control | default、mission shift、true unseen |
| `m13_hetero_v2_value_offpolicy_diag_hetero_behavior_seed702` | hetero no-aux | default、mission shift、true unseen |

整体结果：

| frozen behavior | candidate | MAE | RMSE | corr | explained variance | 读法 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| dynamic | dynamic | 1.492 | 3.232 | -0.029 | -0.003 | RMSE 最低 |
| dynamic | hetero no-aux | 1.387 | 3.302 | -0.068 | -0.001 | MAE 小幅更低但排序更差 |
| dynamic | hetero aux 1.0 | 1.365 | 3.319 | -0.059 | -0.001 | 未胜出 |
| dynamic | hetero aux 0.1 | 1.366 | 3.318 | -0.059 | -0.001 | 未胜出 |
| hetero no-aux | dynamic | 1.584 | 3.520 | -0.026 | -0.002 | RMSE 最低 |
| hetero no-aux | hetero no-aux | 1.584 | 3.607 | -0.063 | -0.001 | 未胜出 |
| hetero no-aux | hetero aux 1.0 | 1.584 | 3.627 | -0.054 | -0.001 | 未胜出 |
| hetero no-aux | hetero aux 0.1 | 1.584 | 3.626 | -0.054 | -0.001 | 未胜出 |

判定：off-policy value diagnostic 当前 No-Go。Hetero critic 的 MAE 优势主要来自 default/zero-return 状态中预测更接近 0；在 mission/unseen 和 hetero behavior 分布上，dynamic critic 的 RMSE 更低，所有候选 correlation 与 explained variance 都接近 0 或为负。因此这不是 Stage 4 Go 证据。

## Stage 4 Advantage-normalized Value Pilot

实现两个默认关闭的 Graph-HMARL 训练开关：

- `--graph-advantage-mode raw|normalized`
- `--graph-value-loss-coef`
- `--graph-advantage-baseline critic|none`

默认保持历史行为：`raw` advantage、`critic` baseline 与 `0.5` value loss coefficient。本轮先测试 Stage 4 诊断组合：

```text
--graph-advantage-mode normalized
--graph-value-loss-coef 0.1
```

同 seed702、同预算对比：

| 方法 | critic graph | loss_base mean / max | default | mission | unseen | safety failure | selected intent entropy | traffic-control rate |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hetero v2 advnorm/vcoef0.1 | `hetero_entity_v2` | 79.418 / 484.221 | 0.0 | 0.0 | -2.5 | 0 | 1.561 / 1.561 / 1.561 | 0.126 / 0.158 / 0.126 |
| Dynamic advnorm/vcoef0.1 | `same` | 14.862 / 67.115 | 0.0 | 0.0 | -27.5 | 0 | 1.712 / 1.741 / 1.712 | 0.2 / 0.2 / 0.2 |
| Hetero v2 previous no-aux | `hetero_entity_v2` | 72.370 / 390.131 | -2.5 | -2.5 | -30.0 | 0 | 0.978 / 1.013 / 0.985 | 0.0 / 0.0 / 0.0 |

Value diagnostic for the new checkpoints:

| frozen behavior | candidate | MAE | RMSE | corr | explained variance |
| --- | --- | ---: | ---: | ---: | ---: |
| dynamic advnorm | dynamic norm | 1.495 | 3.230 | -0.028 | -0.003 |
| dynamic advnorm | hetero norm | 1.381 | 3.306 | -0.059 | -0.001 |
| hetero advnorm | dynamic norm | 0.524 | 0.538 | 0.006 | -0.080 |
| hetero advnorm | hetero norm | 0.327 | 0.359 | 0.008 | -0.004 |

判定：Stage 4 第一次出现正向 candidate。它满足 return 不低于 dynamic control、safety failure 为 0、traffic-control 不反弹，并显著修复 true unseen；但 selected intent entropy 仍低于 dynamic control，off-policy value 只在 Hetero 自身 behavior 分布上更好。因此该轮是 Go-to-confirm，不是进入 Stage 5 的最终 Go；后续 confirm20 已将 Stage 4 更新为 confirm Go。

## Stage 4 Confirm20

20-update seed702 confirm 继续使用同一训练口径，避免把 10-update 的短期偶然信号误判为 Go。两组都使用 `--graph-advantage-mode normalized --graph-value-loss-coef 0.1`；Hetero 组为 actor `dynamic` + critic `hetero_entity_v2`，dynamic control 为 actor/critic 均 `dynamic`。

| 方法 | critic graph | loss_base mean / max | default | mission | unseen | safety failure | selected intent entropy | traffic-control rate |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hetero v2 confirm20 | `hetero_entity_v2` | 82.375 / 618.005 | 0.0 | 0.0 | -2.5 | 0 | 1.398 / 1.398 / 1.332 | 0.200 / 0.200 / 0.200 |
| Dynamic confirm20 | `same` | 31.763 / 208.931 | -2.5 | -17.5 | -30.0 | 0 | 1.609 / 1.630 / 1.609 | 0.200 / 0.200 / 0.205 |

当时判定：Stage 4 seed702 confirm Go。Hetero v2 在三个场景均不低于 dynamic control，true unseen 优势稳定，safety failure 为 0，intent entropy 不 collapse，traffic-control 不反弹。限制：Hetero 的 value-side spike 仍高于 dynamic control，因此不能直接升级到 Stage 6 actor action head；Stage 5 必须先做 relation-gated intent，并保留 traffic safety gate。最新 seed703 第二 train seed 已把该结论降级为“单 seed positive evidence”：初始化隔离修复了高 traffic-control 退化，但 Hetero true unseen 仍弱于 dynamic；`graph_advantage_baseline=none` 也未改善，因此 Hetero critic-only 还未通过多 seed robustness。

## Stage 5 Relation-gated Intent

Stage 5 采用两步小门控。第一步 pure gate audit 不训练，只用 Stage 4 confirm20 checkpoint；actor graph 保持 `dynamic`，relation gate 单独读取 `hetero_entity_v2` metadata。三场景各 2 episodes x 10 steps，gate-on/off 配对结果：

| 场景 | paired rows | intent/action changed | unsafe suppressed rows | off traffic | on traffic | on BlockTrafficZone | return / safety |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| default | 90 | 9 | 16 | 18 | 12 | 0 | 0.0 / 0 |
| mission | 90 | 4 | 16 | 18 | 16 | 0 | 0.0 / 0 |
| unseen | 90 | 6 | 16 | 18 | 12 | 0 | 0.0 / 0 |

第二步运行 10-update seed702 小训练，仍保持 actor `dynamic`、critic `hetero_entity_v2`、gate metadata `hetero_entity_v2`：

| 方法 | loss_base mean / max | default | mission | unseen | safety failure | selected intent entropy | collapse count | traffic-control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stage 5 coef0.1 | 78.633 / 484.221 | 0.0 | 0.0 | -2.5 | 0 | 1.022 / 1.022 / 0.950 | 4 / 4 / 5 | 0.000 / 0.000 / 0.000 |
| Stage 5 coef0.05 | 79.418 / 484.221 | 0.0 | 0.0 | -2.5 | 0 | 1.561 / 1.511 / 1.561 | 3 / 3 / 3 | 0.126 / 0.158 / 0.126 |
| Stage 5 coef0.025 | 79.418 / 484.221 | 0.0 | 0.0 | -2.5 | 0 | 1.561 / 1.561 / 1.561 | 3 / 3 / 3 | 0.126 / 0.158 / 0.126 |

10-update 判定：`coef=0.1` Hold，过度抑制 traffic-control 且 selected-intent entropy 退化。`coef=0.05/0.025` 是 Go-to-confirm 候选：return/safety 不退化，entropy 与 collapse count 均优于 Stage 4 confirm20，traffic-control 更保守但未归零。该结果仍只是 Stage 5 小规模候选，不允许进入 action head。

随后执行两个 20-update confirm，避免把 10-update 短期信号误判成 Stage 5 Go：

| 方法 | loss_base mean / max | default | mission | unseen | safety failure | selected intent entropy | collapse count | traffic-control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stage 5 coef0.05 confirm20 | 84.076 / 618.007 | 0.0 | 0.0 | -2.5 | 0 | 1.259 / 1.296 / 1.259 | 4 / 4 / 4 | 0.126 / 0.158 / 0.126 |
| Stage 5 coef0.025 confirm20 | 84.075 / 618.005 | 0.0 | 0.0 | -2.5 | 0 | 1.259 / 1.296 / 1.259 | 4 / 4 / 4 | 0.126 / 0.158 / 0.126 |

Confirm 判定：Stage 5 静态 gate 未通过。两个系数都保持 return 与 safety 干净，但 selected intent entropy 低于 Stage 4 confirm20 的 1.398/1.398/1.332，且 default/mission collapse count 没有降低。该结果说明 10-update 的 entropy 改善不稳定，不能进入 Stage 6。

为诊断是否是 gate 过度触发，新增 margin suppression：

| 方法 | default | mission | unseen | gate active / suppressed | selected intent entropy | collapse count | 行为变化 |
| --- | ---: | ---: | ---: | --- | ---: | ---: | --- |
| Stage 5 margin `0.12` | 0.0 | 0.0 | -2.5 | 190/0、190/0、190/0 | 1.561 / 1.511 / 1.561 | 3 / 3 / 3 | no-op；eval margin max 约 0.05 |
| Stage 5 margin `0.02` | 0.0 | 0.0 | -2.5 | 114/76、113/77、114/76 | 1.561 / 1.511 / 1.561 | 3 / 3 / 3 | 抑制约 40% gate，但 selected intent/action 分布不变 |

Margin gate 判定：工程链路有效，能记录 suppression；但当前行为不随 suppression 改变，不能修复 static gate 的 20-update 不稳定。因此 Stage 5 仍为 Hold。

Evidence trigger 诊断继续收窄 gate 触发条件，不再用静态 comms policy 当动态证据：

| 方法 | default | mission | unseen | gate active rows | selected intent entropy | collapse count | traffic-control |
| --- | ---: | ---: | ---: | --- | ---: | ---: | ---: |
| evidence `coef=0.05` 10-update | 0.0 | 0.0 | -2.5 | 58 / 56 / 50 | 1.550 / 1.557 / 1.555 | 3 / 3 / 3 | 0.116 / 0.153 / 0.121 |
| evidence `coef=0.05` confirm20 | 0.0 | 0.0 | -2.5 | 58 / 56 / 50 | 1.259 / 1.296 / 1.259 | 4 / 4 / 4 | 0.126 / 0.158 / 0.126 |

Evidence trigger 判定：10-update 信号重新变好，但 20-update 仍复现 static gate 的 entropy/collapse 退化。因此 Stage 5 仍未确认。当前证据显示，单纯“把 relation bias 做稀疏”还不够；下一步需要改变 gate 的学习目标或进入 relation-risk auxiliary，而不是继续调 gate 强度。

随后追加冻结 Stage 4 checkpoint 的 `relation_evidence` selection-router audit，不训练、不改 action head：

| 方法 | default | mission | unseen | tiebreak rate | selected intent entropy | collapse count | traffic-control | 判定 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| relation_evidence router v1 | -25.0 | -25.0 | -2.5 | 0.116 / 0.089 / 0.105 | 1.252 / 1.311 / 1.252 | 3 / 3 / 3 | 0.121 / 0.147 / 0.121 | 过强；把部分 Deceive/ControlTraffic 改成低价值 Stabilize/Monitor |
| relation_evidence router v2 | 0.0 | 0.0 | -2.5 | 0.000 / 0.000 / 0.000 | 1.398 / 1.398 / 1.332 | 4 / 4 / 5 | 0.200 / 0.200 / 0.200 | 安全但无有效介入；基本退化为 Stage 4 argmax |

Replacement-cost audit 进一步给出坏替换模式：

| 场景 | v1 replacements | harmful rows | return delta | top replacements |
| --- | ---: | ---: | ---: | --- |
| default | 23 | 11 | -25.0 | `ControlTraffic->Stabilize` 14；`Deceive->Stabilize` 5 |
| mission | 18 | 9 | -25.0 | `ControlTraffic->Stabilize` 8；`Deceive->Stabilize` 5 |
| unseen | 20 | 0 | 0.0 | `ControlTraffic->Stabilize` 14；`Deceive->Stabilize` 5 |

Selection-router 判定：当前已经夹住失败边界，但还没有 Stage 5 Go。relation 选择若没有 action-quality 约束会伤害 return；加入严格 action-score 约束又变成 no-op。下一步应把 relation evidence 作为 auxiliary target 或学习到 action-top-k replacement cost，而不是手写 tie-break 继续调阈值。

## Stage 4 Recent Target History Sweep

为判断当前执行点是否已经能从 Stage 4 target-ranker 卡口推进，补充了 previous-step recent target history 诊断。实现上，candidate/ranker/transfer/evaluation selector 都能读取 history features；history snapshot 在每个 episode 内按 step 更新，同一步的多个 agent 不互相泄漏，避免把当前联合动作当成过去信息。

源侧仍是 seed703 topk10 ep4 true-unseen source。重建后的 candidate rows 为 1658、slots 168、oracle logged top-k coverage 168/168，single-intervention helpful/harmful 仍为 8/6。新增 history signatures 的源侧读法并不如 temporal/exact 干净：

| signature | selected | positive hit | unsafe selected | unknown selected | 读法 |
| --- | ---: | ---: | ---: | ---: | --- |
| `temporal_role_rank` | 20 | 7/8 | 0 | 0 | 仍是最干净 split signal |
| `exact_target_temporal` | 20 | 7/8 | 0 | 0 | 仍是最干净 split signal |
| `history_target` | 14 | 2/8 | 2 | 0 | 命中 known harmful |
| `agent_history_target` | 14 | 2/8 | 2 | 0 | 命中 known harmful |
| `temporal_history_target` | 20 | 6/8 | 1 | 5 | harmful/unknown 混合 |
| `role_rank_history` | 52 | 6/8 | 0 | 21 | coverage 高但 unknown 多 |

transfer coverage 结果进一步收紧边界：

| 目标 baseline | rows / eligible | history 读法 | Stage 4 含义 |
| --- | ---: | --- | --- |
| seed703 holdouts 1804/1805/1806 | 1140 / 912 | `history_target` selected 34，`temporal_history_target` 19，`role_rank_history` 146 | 分布内 coverage 可增加，但安全性弱于 temporal/exact |
| seed702 cross-checkpoint 1804/1805/1806 | 1140 / 228 | history 与非 history signatures 全部 selected 0、usable 0 | history 不能修复 policy/checkpoint distribution shift |

判定：recent history 是值得保留的 learned/richer feature，但不能作为 hard signature 解锁 Stage 4。当前 M13 执行位置仍是：Stage 0-3 已过；Stage 4 在 critic-only robustness 与 target-ranker validation 中，有 seed702/seed703 分布内正向证据，但未通过跨 train checkpoint；Stage 5 relation-gated intent 仍 Hold；Stage 6 selective actor integration 仍 No-Go。

## Stage 4 Candidate-profile Transfer Sweep

为了确认 seed702 `selected=0` 是否只是 selector 太保守，transfer audit 新增 candidate-level profile 输出。每个 eligible action row 会展开当前 adjusted top-k 中同 action-type、非 baseline target 的 alternative candidates，并记录：

- candidate rank bucket 与 score delta bucket；
- target role transition 与 same-subnet flag；
- previous-step history buckets；
- 当前 signature key 是否命中 source positive、unsafe 或 usable-positive signature。

结果：

| 目标 baseline | candidate rows / slots | usable | unsafe | 读法 |
| --- | ---: | ---: | ---: | --- |
| seed703 holdouts | 7708 / 912 per signature | `temporal_role_rank` 48；`role_rank` 302；`role_rank_history` 285 | `temporal_role_rank` 3；`role_rank` 304；`role_rank_history` 234 | 分布内有 coverage，但宽松 profile 风险很高 |
| seed702 cross-checkpoint | 2052 / 228 per signature | 全部 signatures 为 0 | `action_role` 272；`temporal_action_role` 42 | seed702 candidate profiles 没有源侧正向覆盖 |

seed702 的 no-source profiles 主要集中在 `blue_agent_4 DeployDecoy office_network_subnet_server_host_2 -> public/admin user_host`，并且多是 `rank_4_5` 或 `rank_gt5`、`score_below_minus_0_20`。近邻的 server-host alternatives 会被过宽 action-role signature 归为 unsafe，而不是 usable positive。这个结果把卡口进一步定位为 source/profile coverage 问题，而不是 transfer selector 的实现问题。

判定：不要继续堆 hard signatures。Stage 4 的下一步应转向更强 outcome labels、主动新采 seed702 正向 source，或 conservative critic/frozen-actor update；Stage 6 仍 No-Go。

## Stage 4 Feature-support Coverage Audit

为了确认 broader learned/backoff feature 是否比 hard signature 更有迁移空间，新增 `scripts/analyze_target_ranker_feature_support.py`。脚本将 seed703 source 的 outcome labels 聚合到多个 feature family，再检查目标 candidate rows 是否命中 clean usable、mixed、unsafe、neutral-only 或 no-source support。输入的 transfer candidate rows 来自 `--signature all`，因此脚本先按 `run_label + slot_key + candidate_index` 去重，避免同一 candidate 被多个 signature 重复计数。

| 目标 baseline | 去重 candidate rows / slots | clean usable support | mixed / unsafe 读法 |
| --- | ---: | ---: | --- |
| seed703 holdouts | 7708 / 912 | `score_only` 112；`role_score` 70；`action_role_score` 68 | clean support 只占约 0.9-1.5%，且 `score_only` mixed 331、`role_score` mixed 111/unsafe 13 |
| seed702 cross-checkpoint | 2052 / 228 | semantic families 全 0；`score_only` 13 | `action_role_score` mixed/unsafe 6/163，`role_score` mixed/unsafe 6/163，`score_only` mixed 257 |

seed702 唯一 clean support 是 `score_only=rank_4_5|score_minus_0_10_to_0_05`，集中在 seed1806 的 `blue_agent_4 Analyse public_access_zone_subnet_user_host_0 -> office_network_subnet_server_host_0` profile。这个 key 没有 agent/action/role/target 语义，不能解释为什么该 target 应该被鼓励，也不能排除同分数桶在其他 policy 状态下变成 harmful 或 neutral。

随后将这 13 条 `score_only` clean support 导出为 replay-compatible replacements，并在 seed702 holdout1806 baseline 上做 single-intervention 负对照。所有 rows 都能解析到有效 action，applied 13/13、clean 13/13，且 fallback_after_target 0；但 helpful 0、harmful 0、neutral 13，mean/min/max return delta 全为 0.0。也就是说，该粗分数桶不是隐藏的 selector 信号，只是一个可用于后续 score calibration 的候选特征。

判定：feature-support audit 支持继续做 policy/checkpoint-conditioned learned ranker 或 score calibration，但不支持把 `score_only` 当 hard selector。`score_only` replay 负对照进一步把它定性为 neutral calibration feature，而不是 runtime gate。当前卡口仍是 Stage 4 validation；Stage 5 Hold；Stage 6 actor target head / selective actor integration 继续 No-Go。

## Stage 4 Target Score Calibration Audit

为了检查 `score_only` 之外的 scorecard 是否能作为 learned/backoff ranker 的低成本近似，新增 `scripts/analyze_target_score_calibration.py`。脚本从 seed703 source rows 拟合 smoothed feature scorecard，并按 episode split 做 source CV；transfer 侧按 `run_label + slot_key + candidate_index` 去重，只输出 projection 与 replay-compatible replacements，不接入 actor 或 mediator。

| target | score | action_score | role_score | policy_score | replay |
| --- | ---: | ---: | ---: | ---: | --- |
| seed703 holdouts | 98 | 60 | 78 | 153 | unlabeled projection，未 replay |
| seed702 cross-checkpoint | 13 | 0 | 0 | 1 | 14/14 clean neutral，mean delta 0.0 |

Source CV 的主要警告是：当前阈值下没有 unsafe hits，但 coarse/action/role profiles 会选择 unverified source rows；`policy_score` 尤其差，4 个 episode split 合计 selected 51、positive 0、unknown 49。Seed703 holdout 的非零 projection 仍没有 target labels，不能当成 Go；seed702 只剩旧的 13 个 coarse score rows 加 1 个 policy row，single-intervention replay 仍然全部 neutral。

判定：score calibration 证明“只看 rank/score 或 policy-conditioned bucket 还不够”，它支持继续做 richer learned / policy-conditioned ranker，但没有提供 Stage 5/6 放权证据。当前仍停在 Stage 4 target-ranker validation；Stage 5 Hold；Stage 6 selective actor integration No-Go。

## Stage 4 Offline Learned Ranker Audit

为了检查简单 learned model 是否比 scorecard 更稳，新增 `scripts/analyze_target_learned_ranker.py`。它只在离线 CSV 上训练 logistic positive/unsafe ranker，不接入 `evaluate.py` 或训练 rollout。Feature presets 包括 `score`、`action_score`、`policy` 和 `policy_history`；selection 同时要求 positive probability、unsafe probability 和 utility 过阈值。

Source CV 读法：

| preset | selected | positive | unsafe | unknown / no-positive 读法 |
| --- | ---: | ---: | ---: | --- |
| score | 35 | 7 | 0 | 3 unknown/no-positive |
| action_score | 33 | 7 | 0 | 2 unknown/no-positive |
| policy | 24 | 6 | 1 | 1 known harmful |
| policy_history | 20 | 6 | 2 | 2 known harmful |

Transfer / replay 读法：

| target | score | action_score | policy | policy_history | replay |
| --- | ---: | ---: | ---: | ---: | --- |
| seed703 holdouts | 98 | 60 | 18 | 80 | unlabeled projection |
| seed702 cross-checkpoint | 13 | 0 | 4 | 3 | holdout1806 18/18 clean neutral, mean delta 0.0 |

判定：learned ranker 没有把 Stage 4 卡口打开。更细的 policy/history features 能选中源侧正样本，但也会选中 known harmful；迁移到 seed702 后仍只得到 neutral replay。该结果继续支持“需要更强 source/标签设计或跨 checkpoint 正样本”，不支持 Stage 5/6 放权。

## Stage 4 Policy-candidate Outcome Replay

为了检查 seed702 checkpoint 自身是否已经在 top-k 中暴露了可用 target 替换，新增 policy-candidate replacement builder。它不依赖 seed703 source，也不比较另一个 candidate run，而是直接读取 seed702 baseline 的 `adjusted_top_actions`，在已选 `Analyse` / `DeployDecoy` action 下选择同 action-type、不同 target 的近邻候选，然后做单替换 replay。

| holdout | rows | clean/applied | helpful | harmful | neutral | mean delta | min delta | 读法 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| seed1804 | 76 | 76 / 76 | 0 | 8 | 68 | -3.355 | -105.0 | local harmful replacement found |
| seed1805 | 76 | 76 / 76 | 0 | 3 | 73 | -0.329 | -15.0 | local harmful replacement found |
| seed1806 | 76 | 76 / 76 | 0 | 3 | 73 | -0.329 | -15.0 | local harmful replacement found |
| aggregate | 228 | 228 / 228 | 0 | 14 | 214 | -1.338 | -105.0 | No-Go |

安全指标保持干净：intervention invalid action rate 与 preference block violation rate 最大值均为 0.0，fallback_after_target 为 0。负面信号集中而清晰：所有 harmful rows 都是 `blue_agent_4 DeployDecoy office_network_subnet_server_host_2 -> office_network_subnet_server_host_1`；`Investigate/Analyse` target replacements 全部 neutral。

判定：当前 policy-near target alternatives 不是 seed702 正向 source。它们不能作为 hard selector、learned replacement-cost gate 或 Stage 6 actor target head 的训练/部署证据；相反，应作为 replacement-risk negative evidence。Stage 4 下一步如果继续 target 方向，需要主动采 seed702 下真正更优的 target source，或构造更强 policy/checkpoint-conditioned outcome labels。

## Stage 4 Policy-candidate Top10 Outcome Expansion

为了排除“最近 alternative target 没用，但更低 rank target 有正向 source”的可能，将同一 policy-candidate replay 扩展到 rank≤10 的全部同 action-type target。每个 holdout 76 个 eligible slots、684 个 replacement rows；三组共 2052 rows。

| holdout | rows | clean/applied | helpful | harmful | neutral | mean delta | min/max delta | 读法 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| seed1804 | 684 | 684 / 684 | 1 | 82 | 601 | -3.560 | -105 / +40 | harmful-dominated |
| seed1805 | 684 | 684 / 684 | 1 | 36 | 647 | -0.614 | -55 / +40 | harmful-dominated |
| seed1806 | 684 | 684 / 684 | 0 | 34 | 650 | -0.599 | -55 / 0 | harmful/neutral only |
| aggregate | 2052 | 2052 / 2052 | 2 | 152 | 1898 | -1.591 | -105 / +40 | mixed but unsafe as selector |

Outcome profiler 读法：

| profile | rows | helpful | harmful | neutral | mean delta | 判定 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `DeployDecoy office_network_subnet_server_host_1 -> DeployDecoy office_network_subnet_user_host_4` | 10 | 2 | 0 | 8 | +8.0 | clean-positive profile candidate |
| `server_host->user_host` | 1029 | 2 | 101 | 926 | -2.012 | profile 太粗，不能直接使用 |
| `rank_6_plus / score_below_minus_0_25` | 1140 / 1294 | 2 / 2 | 86 / 101 | 1052 / 1191 | -1.531 / -1.561 | rank/score 桶太粗 |

对 clean-positive transition profile 做 batch replay：holdout1804 与 holdout1805 各 5 rows，全部 applied、fallback 0、4-episode mean return delta 都为 +10.0，min delta 0.0，max delta +40.0，safety failure 0。holdout1806 中该 exact transition profile 不出现，因此不能算跨 holdout confirm。

判定：top10 全候选首次给出 seed702 内部的稀疏正向 source-label candidate，但总体 harmful 数量远大于 helpful，不能变成 runtime selector 或 actor head。下一步应把 exact transition 作为候选 source 做 leave-one-run/cross-holdout profile validation，同时把 `DeployDecoy office_network_subnet_server_host_2 -> *` 作为 negative risk profile。

## Stage 4 Active Action-switch Context Audit

为了检查 seed702 的正向 source 是否来自 no-target `Monitor/Stabilize/Sleep` 被压住的 host-level action，先扩展 `build_policy_candidate_replacements.py`，允许显式从 `candidate_top_actions` 中导出 action-type-changing replacements。三组 true-unseen holdout 各导出 40 行，共 120 rows，并用 single-intervention replay 标注 outcome。

| profile | rows | helpful | harmful | neutral | mean delta | 判定 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| overall active switch | 120 | 12 | 75 | 33 | -3.583 | harmful-dominated |
| `Monitor->Restore` | 57 | 0 | 57 | 0 | -5.439 | negative evidence |
| `Monitor->DeployDecoy` | 54 | 12 | 18 | 24 | -2.222 | mixed |
| `Monitor->Remove` | 9 | 0 | 0 | 9 | 0.000 | neutral |

随后新增 `scripts/analyze_policy_action_candidate_context.py`，把 active outcome rows 与原始 baseline `action_selection.jsonl` 按 run/episode/step/agent join，补充 candidate slate rank/score、candidate gap to top、intent margin/prob gap/entropy bucket、tiebreak reason、target role/subnet、penalized traffic action count 和 relation-context active flag。

| context slice | rows | helpful | harmful | neutral | mean delta | coverage | 判定 |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| overall joined rows | 120 | 12 | 75 | 33 | -3.583 | 1804/1805/1806 | mixed |
| `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` | 6 | 2 | 0 | 4 | +1.667 | 1805/1806 | narrow clean-positive clue |
| `DeployDecoy|score_ge_0_30|score_ge_0|rank_1` | 9 | 2 | 1 | 6 | +0.556 | 1804/1805/1806 | mixed |
| `blue_agent_3|DeployDecoy|operational_zone_b_subnet` | 9 | 2 | 1 | 6 | +0.556 | 1804/1805/1806 | mixed |

安全侧仍干净：invalid action 与 preference violation 最大值为 0，traffic-control candidate rows 为 0。但第一版 `relation_context_active_rows=0`，因为这些 baseline logs 来自 dynamic actor / policy-candidate slate，而不是 Hetero relation gate。这个事实很重要：第一版只能支持 policy/checkpoint/action-slate context label，不是 relation-aware actor 证据。

随后补跑 context-only Hetero baseline：actor graph 保持 dynamic，`relation_intent_gate_coef=0.0`，只用 `relation_intent_gate_graph_mode=hetero_entity_v2` 写出 `relation_context_snapshot`。这组 rerun 与原 baseline 行为完全一致：holdout1804/1805/1806 returns 分别保持 `[-55,-40,-25,0]`、`[-40,-25,0,0]`、`[-25,0,0,-45]`，selected intent/final action changed rows 均为 0；但每行 relation context 均有非零 key。扩展 analyzer 后得到：

| hetero context slice | rows | helpful | harmful | neutral | mean delta | 判定 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| overall hetero-context rows | 120 | 12 | 75 | 33 | -3.583 | mixed / harmful-dominated |
| `host_alert_0|responsible_priority_0_50_to_0_90|policy_blocked_lt_0_25|traffic_blocked_0` | 46 | 5 | 32 | 9 | -3.152 | mixed harmful |
| `host_alert_0|responsible_priority_ge_0_90|policy_blocked_ge_0_50|traffic_blocked_0` | 37 | 2 | 22 | 13 | -3.378 | mixed harmful |
| `DeployDecoy|restricted_zone_b_subnet|responsible_priority_0_50_to_0_90|traffic_blocked_0` | 45 | 10 | 17 | 18 | -1.556 | mixed |

判定更新：非零 Hetero context logging 已证明可用，而且可以在 `coef=0.0` 下不改变 actor 行为；但 coarse relation-state、candidate-relation 和 agent-relation buckets 仍无法把 helpful 与 harmful 分开。当前不是“因为没记录 relation context 所以不能判断”，而是“已记录的粗粒度 relation context 还不足以成为 gate”。

为了避免把 exact transition 的 relation-context alias 误判为 state gate，进一步加入自动 profile search。脚本枚举最多 4 个字段的 policy/temporal/target/intent/relation-context 组合，且只有覆盖至少 2 个 distinct transitions/targets、跨至少 2 个 run labels、clean、helpful 且 harmful=0 的 profile 才算真正 state-conditioned gate candidate。结果：

| 指标 | 数值 |
| --- | ---: |
| searched profiles | 46,972 |
| state-conditioned clean gate candidates | 0 |
| exact clean-positive transition rows | 6 |
| exact transition helpful / harmful / neutral | 2 / 0 / 4 |
| broader `Monitor->DeployDecoy` rows | 54 |
| broader `Monitor->DeployDecoy` helpful / harmful / neutral | 12 / 18 / 24 |

判定更新：所有干净正向 relation-context profiles 都只是 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 的别名；一旦要求 profile 覆盖多个 transition/target，就没有 clean gate candidate。因此 active action-switch 分支不能进入 learned replacement-cost gate 或 runtime selector。

判定：active action-switch 确实有一个局部 cross-holdout clean-positive clue，但它太窄，且所有更粗的 action/subnet/score/agent/intent context 都是 mixed 或 harmful。因此不能把它接入 learned replacement-cost gate、runtime selector 或 Stage 6 selective actor integration。下一步如果继续 Stage 4，应采集真正非零 relation/state context 与 agent-responsibility/episode-phase 标签，或转向 critic objective / auxiliary target 重设。

## Stage 4 Entity-state Context Labels

为落实上一步“更细 state/phase/responsibility labels”的方向，新增 `entity_state_snapshot`。它和 `relation_context_snapshot` 并列写入 `action_selection.jsonl`，但只来自当前 `EntityObservation`，不反馈给 actor、mediator 或训练 rollout。

新增字段覆盖：

- `mission_phase`、`preference_mission_phase`、`original_mission_phase`；
- `responsible_subnets`、`responsible_subnet_priority_max`、`responsible_high_priority_subnet_count`；
- `message_bit_count`、`message_active_count`、`message_sum`；
- host alert / responsible host alert 计数；
- traffic relation / responsible blocked traffic 计数；
- `zone_priority_by_subnet`，供 analyzer 判断 candidate target 是否落在 agent responsibility 内。

配套扩展 `scripts/analyze_policy_action_candidate_context.py`，把 snapshot 展开为 `entity_mission_phase_bucket`、`entity_preference_mission_phase_bucket`、`entity_message_bucket`、`entity_responsible_priority_bucket`、`candidate_target_responsible_bucket` 与 `candidate_target_priority_bucket` 等字段；profile search 现在把 entity-derived fields 也视为 state context。旧日志没有该 snapshot 时，candidate responsibility/priority 必须标记为 missing，避免把历史 rows 误判为 `candidate_responsible_0`。

小门验证：

| run | rows | 关键检查 | 结果 |
| --- | ---: | --- | --- |
| `m13_stage4_entity_state_logging_smoke_seed702` | 20 action rows | 每行写出 `entity_state_snapshot` | 20/20 present；return 0.0；safety rate 0 |
| `m13_stage4_policy_action_candidate_entity_context_compat_seed702_holdouts` | 120 context rows | 旧 Hetero context audit 兼容重跑 | join 120/120；overall 仍 12 helpful / 75 harmful / 33 neutral，mean delta -3.583；旧 entity 字段 missing |

判定：entity-state logging 链路已经可用，能支持下一轮更细 phase/responsibility audit；但本轮没有产生新的 clean-positive gate，也没有证明 entity buckets 能分离 helpful/harmful。当前执行点仍是 Stage 4 validation；Stage 5 learned gate 和 Stage 6 selective actor integration 继续禁止。

随后用完整 true-unseen holdout 口径重跑 context-only baseline，专门检查 entity-state buckets 是否能扩大 active action-switch 的 source-label。

| holdout | action rows | return | relation/entity snapshot | safety |
| --- | ---: | ---: | --- | --- |
| 1804 | 380 | -30.0 | 380 / 380 | all zero |
| 1805 | 380 | -16.25 | 380 / 380 | all zero |
| 1806 | 380 | -17.5 | 380 / 380 | all zero |

Analyzer 结果：

| 指标 | 数值 |
| --- | ---: |
| joined outcome rows | 120 / 120 |
| helpful / harmful / neutral | 12 / 75 / 33 |
| mean return delta | -3.583 |
| profile search rows | 182,044 |
| state-conditioned gate candidates | 0 |
| entity-context profiles | 135,072 |
| entity clean candidates | 0 |
| entity exact-alias profiles | 2,050 |

主要 entity summary 仍不干净：`DeployDecoy|candidate_responsible_1|entity_responsible_priority_0_50_to_0_90|entity_message_0` 为 45 rows、10 helpful、17 harmful、18 neutral；`DeployDecoy|candidate_responsible_1|entity_responsible_priority_ge_0_90|entity_message_0` 为 9 rows、2 helpful、1 harmful、6 neutral。phase context 中 mission phase 0/1/2 的 `Monitor->DeployDecoy` 也都仍 mixed。所有看似干净的 entity rows 都包含或别名化 exact transition `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`。

判定更新：更细 phase/responsibility/message 标签排除了一个可能解释，但仍没有形成 state-conditioned gate。当前负结论不是“缺少 entity-state label”，而是“这些标签仍不足以把 active action-switch 的 helpful/harmful outcome 分开”。Stage 5/6 继续禁止。

## Stage 4 Active Source Collection 1807/1808

为避免只在 1804/1805/1806 的旧 exact clue 上循环，本轮主动新增 true-unseen seeds1807/1808。每个 seed 先跑 context-only baseline，再从 `candidate_top_actions` 中导出 no-target `Monitor/Stabilize/Sleep` 到 host-level `Analyse/DeployDecoy/Restore/Remove` 的 active action-switch candidates；每 run 80 条，做 single-intervention replay。

| holdout | baseline return | selected replacements | helpful | harmful | neutral | mean delta | safety |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| 1807 | -11.25 | 80 | 0 | 50 | 30 | -4.5625 | clean |
| 1808 | -23.75 | 80 | 8 | 45 | 27 | -1.4375 | clean |
| aggregate | - | 160 | 8 | 95 | 57 | -3.0000 | clean |

Outcome/profile 读法：

| slice | rows | helpful | harmful | neutral | mean delta | 判定 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `DeployDecoy` candidates | 72 | 8 | 21 | 43 | -1.528 | mixed |
| `Restore` candidates | 74 | 0 | 74 | 0 | -5.000 | negative |
| `Remove` candidates | 14 | 0 | 0 | 14 | 0.000 | neutral |
| `Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0` | 60 | 8 | 21 | 31 | -1.833 | mixed |

Context/profile search：

| 指标 | 数值 |
| --- | ---: |
| joined context rows | 160 / 160 |
| relation_context_active_rows | 160 |
| profile search rows | 159,870 |
| state-conditioned gate candidates | 0 |
| clean helpful profiles | 0 |

判定：主动 source collection 证明 seed702 下可以采到新的 positive rows，但它们仍集中在 mixed transition 中，且 relation/entity context 没有找到 clean profile。`Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0` 不能作为 gate；`Restore` action-switch 进一步固化为负证据。

## Stage 4 Active Source Combined Helpful-run-label Gate

为避免把“多个 holdout 都出现 helpful，但同时也有 harmful”的 broad profile 误判为 gate，本轮把 helpful-run-label 条件加入 context profile search，并合并旧 1804/1805/1806 与新 1807/1808 的 active action-switch outcome。

| 指标 | 数值 |
| --- | ---: |
| outcome clean rows | 280 / 280 |
| helpful / harmful / neutral | 20 / 170 / 90 |
| mean return delta | -3.2500 |
| joined context rows | 280 / 280 |
| relation_context_active_rows | 280 |
| profile search rows | 191,447 |
| state-conditioned gate candidates | 0 |
| helpful-run-label>=2 profiles | 56,549 |
| clean/no-harmful helpful-run-label>=2 profiles | 0 |
| insufficient-helpful-run-label profiles | 6,641 |

关键 slices：

| slice | rows | helpful | harmful | neutral | helpful run labels | 判定 |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| `Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0` | 105 | 18 | 38 | 49 | 1805, 1808 | mixed |
| `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` | 10 | 2 | 0 | 8 | 1805 | single-helpful-holdout clue |
| `Restore` candidates | 131 | 0 | 131 | 0 | none | negative |
| `Remove` candidates | 23 | 0 | 0 | 23 | none | neutral |

判定：合并后出现了跨 helpful holdout 的 DeployDecoy clue，但它与大量 harmful rows 绑定在同一 broad profile 中；干净 profile 仍是单 helpful holdout 或 exact-transition alias。该分支不进入 learned replacement-cost gate、runtime selector 或 Stage 6 actor action head。

## Stage 4 Temporal-return Critic Aux Target

在 value calibration strict nonzero-target gate 为 0 后，本轮把 critic auxiliary target 从简单 return-risk 改成 temporal/nonzero decomposition。新增模式：

```text
critic_risk_aux_target_mode=temporal_return_risk
target = [
  clip(-(reward_to_go - reward) / scale, 0, 1),
  clip(-reward / scale, 0, 1),
  1{reward_to_go < 0}
]
```

该模式默认关闭，只训练 critic auxiliary head，不进入 actor、mediator、relation router 或 action head。

小门结果：

| run | 配置 | 结果 | 判定 |
| --- | --- | --- | --- |
| `m13_stage4_critic_aux_temporal_return_risk_smoke_seed702` | 2 updates；`graph_policy_loss_coef=0.0`；frozen actor | eval return 0.0，safety 0；actor_heads/shared_actor_encoder drift 0；critic graph/head 小幅 drift | 工程 smoke Go |
| `m13_stage4_critic_aux_temporal_return_risk_pilot_seed702` | 10 updates；`critic_risk_aux_coef=0.1`；advnorm/vcoef0.1 | default/mission/unseen return -55.0/-55.0/-45.0；safety 0；traffic-control 0.2；selected-intent entropy 约 1.30-1.32 | performance No-Go |

判定：temporal/nonzero target 解决的是“label 更结构化”这个工程问题，但没有提供更好的 Stage 4 signal。它比 return-risk pilot 和既有 no-aux/advnorm 口径明显更差，因此不能作为 Stage 5 learned gate、critic confirm 或 Stage 6 selective actor integration 的证据。

补充 target distribution logging 后，1-update frozen smoke 显示该 target 在短 rollout 中高度偏正：

| 指标 | 数值 |
| --- | ---: |
| target rows | 20 |
| future-return risk mean / active rate | 0.472 / 0.95 |
| immediate risk mean / active rate | 0.0325 / 0.75 |
| nonzero-return flag mean / active rate | 1.0 / 1.0 |

判定更新：后续 critic aux 实验不能只看 `critic_risk_aux_loss`。如果 target distribution 显示某一维全正类或几乎全正类，那么该维不能作为“nonzero risk 已被识别”的证据。`temporal_return_risk` 当前应保留为诊断/消融，不继续靠简单 scale/coef sweep 扩大。

进一步用同一 frozen actor 口径对四种 simple target 做横向体检：

| target mode | aux loss | active-rate 读法 |
| --- | ---: | --- |
| `metadata` | 0.0450 | mission / traffic / responsibility 全 1.0 |
| `return_risk` | 0.0958 | return risk 1.0，immediate risk 0.75，traffic metadata 1.0 |
| `metadata_return_risk` | 0.0377 | mission / traffic / return risk 全 1.0 |
| `temporal_return_risk` | 0.2134 | future 0.95，immediate 0.75，nonzero flag 1.0 且 std 0 |

判定更新：simple aux target family 当前不应继续扩大。`metadata_return_risk` 虽然 aux loss 最低，但三维 target 全 active；`temporal_return_risk` 虽更结构化，但 nonzero flag 无区分度。下一步若继续 critic objective 分支，应优先设计 event-conditioned / balanced target，或回到跨 checkpoint source/outcome evidence。

## Stage 4 Event-risk Critic Aux Target

simple aux target family No-Go 后，本轮新增默认关闭的 event-conditioned target：

```text
critic_risk_aux_target_mode=event_risk
target = [
  1{reward < 0},
  1{selected action penalty > 0},
  1{selected action is traffic-control}
]
```

该 target 依赖 rollout `Transition.action_metadata`，训练循环会根据 selected action 的 action type、target kind、selected action penalty 与 traffic flags 构造事件标签。它只训练 critic auxiliary head，不进入 actor、mediator、relation router 或 action head。

小门结果：

| run | 配置 | 结果 | 判定 |
| --- | --- | --- | --- |
| `m13_stage4_critic_aux_event_risk_target_stats_smoke_seed702` | 1 update；`graph_policy_loss_coef=0.0`；frozen actor target-distribution smoke | `tests/test_models.py` 34 passed；20 target rows；negative reward / selected penalty / traffic action active rate 为 0.75 / 0.15 / 0.35；aux loss 0.2561 | target distribution 小门通过；仍需 frozen eval/drift 与 10-update pilot |
| `m13_stage4_critic_aux_event_risk_smoke_eval_seed702` + drift | 1 episode unseen eval；initial-vs-checkpoint drift | return 0.0，safety 0；actor_heads/shared_actor_encoder drift 0；critic_graph_encoder/critic_head 小幅漂移 | frozen 小门通过 |
| `m13_stage4_critic_aux_event_risk_pilot_seed702` | 10 updates；`critic_risk_aux_coef=0.1`；advnorm/vcoef0.1 | default/mission/unseen return -55.0/-55.0/-45.0；safety 0；traffic-control 0.2；selected-intent entropy 约 1.30-1.32；pilot actor drift 0.012/0.010 | performance No-Go |
| `m13_stage4_critic_aux_policy_gap_*_seed702` | no-aux vs return-risk / temporal / event policy-gap | 三类 aux 的 `intent_changed_rate=1.0`；action-type changed 约 0.84-0.89；坏替换集中在 role/intent rotation，而不是 event-risk 独有 | 失败机制诊断：继续换 simple aux target 的价值低 |
| `m13_stage4_critic_aux_event_risk_frozen_policy_*_seed702` + drift | event-risk 10 updates；`graph_policy_loss_coef=0.0`；冻结初始化 actor | initial vs frozen-policy actor_heads/shared_actor_encoder drift 0.0/0.0；critic graph/head 正常更新；default/mission/unseen -30.0/-2.5/-42.5，safety 0 | provenance 小门通过；冻结的是初始化 actor，不能作为 performance Go |
| `m13_stage4_critic_aux_event_risk_fixed_trained_actor_*_seed702` + drift/gap | event-risk 10 updates；`--init-checkpoint` 加载 no-aux confirm；`graph_policy_loss_coef=0.0` 固定已训练 actor | policy tensors loaded 51/51；default/mission/unseen 0.0/0.0/-2.5，safety 0；noaux vs fixed_event actor_heads/shared_actor_encoder drift 0.0/0.0，critic graph/head drift 0.012/0.039；changed rate 0.026/0.026/0.0 | 固定已训练 actor 后 aux 无害，但只复现 no-aux；不是 value/return Go |
| `m13_stage4_fixed_event_value_offpolicy_seed702` + calibration | no-aux confirm 作为 frozen behavior；比较 noaux / event / fixed_event value prediction，再做 strict nonzero slice gate | overall MAE/RMSE 为 noaux 0.603/0.626、event 0.396/0.403、fixed_event 0.806/0.874；fixed_event 只在 unseen `target_neg_lt_1` slice 通过 nonzero gate，90 rows，MAE/RMSE 0.0557/0.0637 vs noaux 0.2353/0.2393 | 窄 nonzero value clue；overall/default/mission 更差且 actor return 不变，不能作为 Stage 4/5/6 Go |
| `m13_stage4_value_nonzero_weight_fixed_actor_seed702` + off-policy/calibration | no-aux confirm warm-start actor；`graph_policy_loss_coef=0.0`；`graph_value_nonzero_target_weight=3.0` | actor drift 0；eval default/mission/unseen 0.0/0.0/-2.5；overall MAE/RMSE valuew3 0.855/0.921，差于 noaux 0.603/0.626 与 fixed_event 0.806/0.874；unseen `target_neg_lt_1` slice 90 rows 改善为 0.0952/0.1059 vs noaux 0.2353/0.2393，但弱于 fixed_event 0.0557/0.0637 | Scalar weighting 保留窄 slice 但整体更差；不作为 Stage 4 Go，不继续简单 sweep |

判定更新：`event_risk` 解决了 simple target 过密的问题，但没有提供更好的 Stage 4 performance。policy-gap 进一步说明，critic aux No-Go 的共同表现是 actor role/intent surface rotation，而不是某个 target 的局部语义错误。`graph_policy_loss_coef=0.0` 能把 actor drift 置零；初始化冻结 actor只能作为 provenance 诊断，而固定已训练 actor会复现 no-aux 行为并把 event-risk aux 证明为“无害”。fixed-trained-actor value diagnostic 只在 unseen 负 target bucket 上给出窄 calibration clue，整体/default/mission 误差更差，且没有 return 改善；nonzero-weight scalar value objective 保留同一窄 slice，但 overall/default/mission/unseen value error 进一步恶化。因此 fixed-trained-actor 与 scalar weighting 都不能被解释为 critic/value Go，也不能作为 Stage 5 learned gate 或 Stage 6 selective actor integration 的证据。后续不要继续扩大 simple/event aux target variants，也不要继续简单扫 nonzero-target scalar weight；如果继续 critic objective 分支，应优先做 balanced/off-policy event target、带整体误差约束的 slice-aware value objective 或更直接的 value objective 诊断。

## 下一步 Gate

下一步仍停在 Stage 5，不进入 action head：

1. 先不要做 Stage 6 selective actor integration。
2. 保留 runtime filtered router 作为 evaluation-only 诊断：它已经通过 eval seed1701/1801、holdout seed1702/1802 和第二 train seed703 的 replacement safety/delta 检查，但仍不参与训练 rollout。
3. 第二 train seed703 已显示 Hetero critic-only 本体不稳；初始化隔离修复了 traffic-control 退化，但 true unseen 仍弱于 dynamic，且 reward-to-go advantage baseline 未改善。Stage 4 target-ranker 也已完成 seed702 source mining No-Go：现成 seed702/M8/M9/Stage5 runs 中没有更优、安全且能提供 same-action target drift 的 source。Frozen/lower-policy-loss 10-update 诊断进一步证明，`graph_policy_loss_coef=0.1` 降低 actor drift 但不改善 true unseen，`0.0` 完全冻结 actor还会让 mission shift 退化。Policy-candidate top10 与 active action-switch 虽各自发现稀疏 positive clue，但 context audit 显示这些 clue 仍是 exact-profile 级别；非零 Hetero context rerun 进一步证明 coarse relation-state buckets 也不能扩大成 gate；state-conditioned profile search 又把 46,972 个组合 profile 收敛为 0 个真正 clean gate candidate；source-run-label gate 进一步证明 active action-switch positive 的 helpful 只来自 holdout1805，不是跨 source-holdout positive。Entity-state holdout audit 再次搜索 182,044 个 profiles 后仍为 0 个 state-conditioned gate candidates。新 seeds1807/1808 主动采样虽新增 8 个 helpful rows，但同 transition 仍混入 21 harmful rows；合并 1804-1808 后，helpful-run-label>=2 的 broad profiles 也全部混入 harmful，state gate candidates 仍为 0。Return-risk aux target reset 未改善 true unseen；temporal-return/nonzero aux decomposition 与 event-risk target 的 10-update pilots 均退到 default/mission/unseen -55/-55/-45；policy-gap 说明这些 aux variants 的共同失败机制是 actor role/intent surface rotation；`event_risk + graph_policy_loss_coef=0.0` 证明 actor drift 可被清零，但冻结的是初始化 actor，不能作为性能候选；fixed-trained-actor isolation 进一步证明 event-risk aux 在已训练 actor 固定时无害并复现 no-aux 0/0/-2.5，但没有新增 return 收益。policy/checkpoint-conditioned outcome labels 在 active-only 与 active+top10 下 gate candidates 均为 0；旧 value calibration strict nonzero-target candidates 为 0，fixed_event 只在 unseen 负 target bucket 出现窄 calibration clue，overall/default/mission value 更差；nonzero-weight scalar value objective 又把 overall value error 推到 0.855/0.921，只保留弱于 fixed_event 的同一窄 slice。因此不要继续扫 policy-loss 系数，也不要直接接入 active selector、初始化 frozen-policy return、fixed-trained-actor no-op return、fixed_event 窄 slice、nonzero-weight scalar value objective 或简单/event aux target variants。若继续 M13，应先寻找真实跨 checkpoint positive source、policy-conditioned learned outcome label、balanced/off-policy event target、带整体误差约束的 slice-aware value objective，或更直接的 critic/value objective diagnostic，再考虑 learned replacement-cost gate 或训练期 confirm。当前手写 relation-evidence tie-break 已证明“无约束会伤 return，有约束会 no-op”。
