
2026-06-01 M8/KEEP ???????? KEEP upstream evaluator ???????????????Python `statistics.stdev`???? KEEP 100x500 ????????? M8 official-style run ???? `step_mean_reward_score`?????????? 5 ? blue agents ? per-agent return ????? `mean_agent_return` ?? fallback????????? M8 `-6706.21 ? 1464.759182`?KEEP `-195.1 ? 65.2865`?


# 评价指标

## 性能指标

M15-0 起，论文主比较列统一为 `mean_step_mean_reward_score`。新运行应显式记录 `step_mean_reward_score`；旧 M8 运行没有该字段时，在 5 个 blue agents 固定活跃的前提下可使用 `mean_agent_return` 作为等价 fallback。

2026-06-01 M8/KEEP 严格对齐补充：与 KEEP upstream evaluator 比较时，标准差使用样本标准差（Python `statistics.stdev`），因为 KEEP 100x500 输出使用该口径。旧 M8 official-style run 没有显式 `step_mean_reward_score`，只能在审计确认固定 5 个 blue agents 且 per-agent return 等价后，用 `mean_agent_return` 作为 fallback；本次严格对齐值为 M8 `-6706.21 ± 1464.759182`、KEEP `-195.1 ± 65.2865`。

2026-06-01 起，M15 structured graph-action PPO evaluation 记录 policy-vs-heuristic shadow divergence 指标：

- `heuristic_prior_decision_count`：评估阶段 shadow heuristic 产生的可比较动作决策数量。该 heuristic 只用于诊断；是否影响 policy logits 仍由 `--heuristic-prior-coef` 决定。
- `heuristic_prior_match_count`：policy 选中动作与 shadow heuristic 在 `action_type`、`target_entity`、`source_zone`、`target_zone` 四个结构化字段上完全一致的次数。
- `heuristic_prior_match_rate`：`heuristic_prior_match_count / heuristic_prior_decision_count`。接近 1 表示 policy 基本复刻 heuristic；在启用 heuristic prior 时，不能把这种结果直接解释为 PPO 学习贡献。
- `policy_vs_heuristic_action_divergence_rate`：`1 - heuristic_prior_match_rate`。该值只说明动作层面偏离 heuristic 的比例，不自动代表改进；需要同时结合 score、invalid action rate、mission critical block rate 和 action-head distribution 判断偏离是有效学习还是 collapse。

- episode return。
- per-agent return。
- phase-specific return。
- red impact count。
- compromised host count，仅用于安全的离线评估。
- clean host ratio，仅用于安全的离线评估。

## 业务连续性指标

- green availability proxy。
- business disruption。
- critical zone service disruption。
- preference-weighted action cost。

## 协同指标

- invalid action rate。
- redundant action rate。
- conflict rate。
- mediator intervention rate。
- action deviation cost。
- mission preference violation rate。

当前短训练原型已经实现并输出：

- `total_return`
- `sum_agent_return`
- `mean_agent_return`
- `step_mean_reward_score`
- `steps`
- `done_reason`
- `invalid_action_rate`
- `mediator_intervention_rate`
- `checkpoint_exists`
- `action_type_distribution`
- `intent_distribution`
- `conflict_type_distribution`
- `per_agent_intent_distribution`
- `mission_preference_violation_rate`
- `authority_violation_rate`
- `mission_critical_block_rate`
- `traffic_conflict_rate`
- `mediator_changed_traffic_rate`
- `preference_block_violation_rate`
- `blocked_by_preference_guard_rate`
- `restore_after_block_guard_rate`
- `allow_after_block_guard_rate`
- `soft_penalty_candidate_rate`
- `soft_penalty_selected_rate`
- `topk_mediator_replacement_rate`
- `topk_selected_rank_mean`
- `topk_critical_block_avoided_rate`
- `topk_fallback_sleep_rate`
- `topk_action_deviation_cost`
- `pref_loss_coef`
- `pref_loss_value`
- `weighted_loss_pref`
- `graph_advantage_baseline`
- `value_loss_unweighted`
- `graph_value_nonzero_target_weight`
- `graph_value_target_nonzero_rate`
- `graph_value_loss_weight_mean`
- `intent_entropy_coef`
- `train_intent_entropy`
- `weighted_intent_entropy_bonus`
- `intent_balance_coef`
- `intent_balance_temperature`
- `intent_balance_loss`
- `weighted_intent_balance_loss`
- `intent_margin_coef`
- `intent_margin_target`
- `intent_margin_loss`
- `weighted_intent_margin_loss`
- `mean_train_intent_top1_margin`
- `mean_intent_top1_margin`
- `mean_eval_intent_top1_margin`
- `mean_intent_prob_entropy`
- `intent_tiebreak_rate`
- `agent_intent_collapse_count`
- `per_agent_intent_entropy`
- `per_agent_intent_top1_share`
- `preference_penalty_mean`
- `preference_penalty_active_rate`

## M13 Gate 指标判定补充

M13 Hetero Graph v2 的 gate 不能只看 `total_return`。当前 Stage 4/5 同时检查 relation replacement 是否非零、replacement-cost `mean_return_delta`、harmful replacement rows、runtime suppressor 命中、unknown-prior rows、selected intent entropy、agent intent collapse、traffic-control action rate、policy-gap action/intent/target change rate、per-agent role drift、target transition、candidate target rank/score gap、target oracle replay delta、target-ranker transfer coverage、target-ranker signature sweep、policy-candidate profile transfer coverage，以及 safety failure 相关的 invalid action、mediator intervention、mission critical block。

2026-05-29 第二 train seed703 复核显示：runtime filtered router 的 replacement rows 为 default/mission/unseen 12/11/5，harmful 0、mean delta 0、safety failure 0，entropy 相对 Hetero baseline 从 1.019/0.992/1.017 提升到 1.153/1.125/1.106；但 Hetero critic-only return 为 -52.5/-52.5/-90.0，同口径 dynamic control 为 0.0/-2.5/-5.0，且 Hetero traffic-control rate 约 0.53。初始化隔离后 Hetero 回到 -5.0/0.0/-30.0、traffic-control 0；`graph_advantage_baseline=none` 仍为 -5.0/0.0/-30.0。进一步 policy-gap 诊断显示 init-fix/advnone 相比 dynamic 的 true unseen `intent_changed_rate=0.358`、`action_type_changed_rate=0.363`、`target_changed_rate=0.595`；`action_responsibility margin=0.12` 可把 unseen 改到 -15.0，但 residual gap 主要是 target drift。target-oracle probe 显示 84 target drift rows 中 dynamic target 78.6% 已在 baseline adjusted top-3，全部替换 mean delta +7.5，但 local-risk filtered replay only +2.5。后续 topk10 ep4 ranker 在 seed703 分布内有正向信号，但 seed702 cross-checkpoint selected 0，且 seed702 train-specific dynamic source 在 seed1804 上为 -78.75、差于 Hetero baseline -30.0。因此该指标组合支持“Stage 5 router 没有新增安全风险”“初始化污染是旧 seed703 退化主因之一”“残余 gap 与 role/action/target drift 相关”“target ranking 在特定 policy distribution 下有可恢复空间”，不支持“Stage 4/5 已可跨 train seed 放权”。

2026-05-30 target-ranker transfer coverage 进一步解释了 seed702 cross-checkpoint 的 no-op：seed703 ranker 迁移到 seed703 holdout 时 temporal-role-rank selected 6/9/9、exact-target-temporal selected 6/6/3，且每个 run eligible rows 为 304/380；同一 ranker 迁移到 seed702 confirm20 checkpoint 时，每个 run eligible rows 只有 76/380，temporal/exact selected 均为 0，usable/unsafe signature matches 均为 0，`action_type_filtered=304/380`。这说明失败不是 suppressor 过保守，而是 policy/checkpoint action-target 分布漂移；下一步需要 policy-conditioned/richer feature target ranker 或重新定义 source oracle，不能直接进入 Stage 6 actor selective integration。

2026-05-30 signature sweep 进一步排除了“只是 temporal/exact 太窄”的解释：seed703 holdouts 中 role_rank/rank_score_role 能增加 selected rows，但源侧会选择 unknown candidates 或产生 unsafe-conflict；seed702 cross-checkpoint 下全部 11 个 strict/relaxed signatures selected 0。因此宽松 signature 不能作为 Stage 4/5 放权证据。随后 feature-family support audit 显示，seed703 holdouts 在 `score_only`、`role_score`、`action_role_score` 等 broader backoff 上有少量 clean usable support，但 mixed/unsafe 更多；seed702 cross-checkpoint 所有带 agent/action/role/history 语义的 feature families clean usable 都为 0，只有 `score_only` 在 seed1806 给 13 行 clean support。这个唯一信号过粗，不能解释具体 relation/action/target 因果，因此仍不支持 Stage 6 actor selective integration。

2026-05-30 policy-candidate profile transfer 新增一组窄覆盖 source-label 指标：`source_clean_positive_profiles`、`selected_rows`、`selected_profiles`、`top_selected_profiles`、`profile_transfer_replay_candidate` / `no_target_profile_coverage` reading，以及 transfer replay 的 `mean_filtered_return_delta`、`min/max_filtered_return_delta`、`attempted_rows`、`applied_rows`、`fallback_rows` 和 safety rates。1804->1805 与 1805->1804 均 selected/applied 5 rows、mean delta +10.0、safety 0；1804/1805->1806 selected 0。该指标支持“profile 可互迁”但不支持“coverage 足够部署”。

2026-05-30 policy-candidate profile-family generalization 新增 source rejection 指标：`source_total_profiles`、`source_clean_positive_profiles`、`source_rejected_no_helpful_profiles`、`source_rejected_harmful_profiles`、`source_rejected_unclean_profiles`，以及 target validation 指标 `target_selected_rows`、`target_helpful_rows`、`target_harmful_rows`、`target_neutral_rows`、`target_mean_delta` 和 `reading`。1804+1805->1806 中 exact transition profile 有 source clean-positive 1 但 target coverage 0；broader families 均为 source clean-positive 0 且各有 1 个 harmful rejection。1804+1806->1805 与 1805+1806->1804 只有 exact selected 5、target harmful 0、mean delta +8.0。该指标支持“broader family 被 source-side harmful contamination 阻断”，不能解读为可部署 selector。

2026-05-30 active action-switch source-run-label gate 新增 `source_helpful_run_label_count`、`source_helpful_run_labels` 和 `source_rejected_insufficient_helpful_run_labels_profiles`。`--min-helpful-run-labels=2` 用于要求 source clean-positive profile 至少有两个 source holdout 提供 helpful rows，而不是一个 holdout positive、另一个 holdout silent/neutral。Seed702 active action-switch 三组 leave-target 严格审计全部 `target_selected_rows=0`、`source_clean_positive_profiles=0`；原 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 的 helpful source 只来自 holdout1805。因此该指标把 active action-switch positive 判为单源 clue，而不是跨源 gate。

2026-05-30 active source combined context gate 新增 `helpful_run_label_count`、`helpful_run_labels` 和 `--profile-search-min-helpful-run-labels`。这些字段与 profile-search 的 `state_conditioned_gate_candidate` 直接绑定，用于区分“profile 覆盖多个 run labels”与“helpful rows 真正来自多个 run labels”。合并 holdouts1804-1808 后，profile search 输出 191,447 rows；56,549 个 profiles 的 helpful rows 来自至少两个 run labels，但 clean/no-harmful profiles 为 0，state-conditioned gate candidates 仍为 0。因此 helpful-run-label 数量只是必要条件，不是充分条件；同一 profile 只要混入 harmful rows 就不能进入 learned gate 或 runtime selector。

2026-05-30 critic aux target reset 新增 `critic_risk_aux_target_mode` 和 `critic_risk_aux_return_scale`。`metadata` 是旧口径：mission risk、traffic risk、responsibility signal；`return_risk` 为 `[reward-to-go risk, immediate reward risk, metadata traffic risk]`；`metadata_return_risk` 为 `[metadata mission risk, metadata traffic risk, reward-to-go risk]`；`temporal_return_risk` 为 `[future-return risk, immediate reward risk, nonzero negative-return flag]`；`event_risk` 为 `[negative_reward_event, selected_penalty_event, traffic_action_event]`。这些字段只解释 critic auxiliary head 的训练目标，不表示 actor 使用了 return labels。`m13_stage4_critic_aux_return_risk_pilot_seed702` 中 aux loss 非零但 default/mission/unseen 为 -2.5/-2.5/-30.0，因此该 target mode 当前是诊断/消融字段，不是 Go 指标。

2026-05-30 event-conditioned target distribution 读法：`event_risk` 依赖 rollout `Transition.action_metadata` 中的 selected action type、target kind、selected action penalty 与 traffic-action flags。`m13_stage4_critic_aux_event_risk_target_stats_smoke_seed702` 中 20 个 target rows 的 negative reward / selected penalty / traffic action active rate 为 0.75 / 0.15 / 0.35，说明该目标比 simple aux target family 的全 active 标签更有区分度。后续 frozen eval/drift 小门干净，actor_heads/shared_actor_encoder drift 为 0；但 10-update seed702 pilot 的 default/mission/unseen return 为 -55.0/-55.0/-45.0，safety 0，selected intent entropy 约 1.30-1.32。因此 `event_risk` 当前读法是“target distribution healthier, performance No-Go”，不能作为 Stage 5 learned gate 或 Stage 6 actor evidence。

2026-05-30 nonzero-weight value objective 读法：`graph_value_nonzero_target_weight` 只说明 Graph-HMARL value loss 对非零 reward-to-go target 做了 scalar weighting，必须同时看 `value_loss_unweighted`、`graph_value_target_nonzero_rate`、`graph_value_loss_weight_mean` 以及离线 value calibration。`m13_stage4_value_nonzero_weight_fixed_actor_seed702` 中 nonzero rate 为 0.875、loss weight mean 2.75，actor drift 为 0，eval return/safety 不退化；但 off-policy overall MAE/RMSE 为 0.855/0.921，差于 noaux 与 fixed_event。它只在 unseen `target_neg_lt_1` 90-row slice 上优于 noaux，且弱于 fixed_event。因此这些 metrics 是诊断字段，不是 Stage 4 Go 或 Stage 5/6 放权指标。

- `guard_blocked_action_distribution`
- `soft_penalized_action_distribution`
- `raw_top_action_distribution`
- `intent_entropy`
- `restore_action_rate`
- `traffic_control_action_rate`
- `per_agent_return`
- `graph_mode`
- `relation_intent_gate_trigger_mode`
- `relation_replacement_safety_enabled`
- `relation_replacement_safety_suppressed`
- `relation_replacement_signature_key`
- `relation_replacement_risk_mean_cost`
- `relation_replacement_risk_unsafe_rows`
- `policy_gap_intent_changed_rate`
- `policy_gap_action_type_changed_rate`
- `policy_gap_target_changed_rate`
- `policy_gap_top_action_transitions`
- `policy_gap_top_target_transitions`
- `policy_gap_top_agent_target_transitions`
- `policy_gap_agent_role_distribution`
- `target_rank_candidate_in_topk_rate`
- `target_rank_mean_candidate_rank`
- `target_rank_mean_score_delta`
- `target_oracle_single_intervention_label`
- `target_oracle_batch_replay_delta`
- `target_oracle_filtered_replay_delta`
- `source_clean_positive_profiles`
- `source_helpful_run_label_count`
- `source_rejected_insufficient_helpful_run_labels_profiles`
- `policy_candidate_profile_transfer_selected_rows`
- `policy_candidate_profile_transfer_selected_profiles`
- `policy_candidate_profile_transfer_reading`
- `policy_candidate_profile_transfer_replay_delta`
- `policy_candidate_profile_transfer_target_coverage`

M13 Stage 5 replacement-cost 离线审计还输出以下 target artifact 字段，用于后续 learned replacement-safety 目标，不是在线 episode metric：

- `replacement_rows`
- `harmful_replacement_rows`
- `replacement_safe_target`
- `replacement_cost_target`
- `intent_transition`
- `action_type_transition`
- `candidate_minus_baseline_gate_bias`
- `candidate_minus_baseline_selection_score`
- `traffic_action_introduced`
- `traffic_action_removed`
- `replacement_transition_safe_rate`
- `predicted_unsafe_risk`
- `harmful_caught_rows`
- `harmful_missed_rows`
- `safe_suppressed_rows`
- `safe_keep_rate`
- `signature_conflict_rows`
- `prior_fallback_rows`
- `single_intervention_return_delta`
- `single_intervention_label`
- `causal_evidence_quality`
- `target_action_valid`
- `intervention_applied`
- `fallback_after_target`
- `clean_rows`
- `harmful_rows`
- `neutral_rows`
- `single_intervention_signature_id`
- `single_intervention_signature_risk`
- `train_unsafe_rows`
- `train_safe_rows`
- `signature_conflict`
- `predicted_unsafe`
- `actual_unsafe`
- `unknown_safe_prior_rows`
- `harmful_caught_rows`
- `harmful_missed_rows`
- `safe_suppressed_rows`
- `safe_kept_rows`
- `filtered_replay_return_delta`
- `suppressed_by_safety`
- `suppressed_rows`
- `attempted_rows`
- `applied_rows`
- `relation_intervention_nonzero`
- `unsafe_suppression_nonzero`
- `relation_replacement_safety_enabled`
- `relation_replacement_safety_suppressed`
- `relation_replacement_signature_key`
- `relation_replacement_risk_rows`
- `relation_replacement_risk_unsafe_rows`
- `relation_replacement_risk_safe_rows`
- `relation_replacement_used_unknown_safe_prior`

M7-Preflight / M7-Preflight-2 聚合器进一步输出：

- `mean_total_return`
- `std_total_return`
- `mean_invalid_action_rate`
- `mean_mediator_intervention_rate`
- `mean_mission_preference_violation_rate`
- `mean_authority_violation_rate`
- `mean_mission_critical_block_rate`
- `mean_traffic_conflict_rate`
- `mean_mediator_changed_traffic_rate`
- `mean_preference_block_violation_rate`
- `mean_intent_entropy`
- `mean_restore_action_rate`
- `mean_traffic_control_action_rate`
- `checkpoint_load_success_rate`
- 汇总后的 `action_type_distribution`
- 汇总后的 `intent_distribution`
- 汇总后的 `conflict_type_distribution`
- 汇总后的 `guard_blocked_action_distribution`
- 汇总后的 `soft_penalized_action_distribution`
- 汇总后的 `raw_top_action_distribution`
- `mean_topk_mediator_replacement_rate`
- `mean_topk_selected_rank_mean`
- `mean_topk_critical_block_avoided_rate`
- `mean_topk_fallback_sleep_rate`
- `mean_topk_action_deviation_cost`
- `mean_pref_loss_coef`
- `mean_pref_loss_value`
- `mean_weighted_loss_pref`
- `mean_intent_entropy_coef`
- `mean_train_intent_entropy`
- `mean_weighted_intent_entropy_bonus`
- `mean_intent_balance_coef`
- `mean_intent_balance_temperature`
- `mean_intent_balance_loss`
- `mean_weighted_intent_balance_loss`
- `mean_intent_margin_coef`
- `mean_intent_margin_target`
- `mean_intent_margin_loss`
- `mean_weighted_intent_margin_loss`
- `mean_train_intent_top1_margin`
- `mean_intent_top1_margin`
- `mean_eval_intent_top1_margin`
- `mean_intent_prob_entropy`
- `mean_intent_tiebreak_rate`
- `mean_agent_intent_collapse_count`
- `mean_preference_penalty_mean`
- `mean_preference_penalty_active_rate`
- `graph_mode`

M7-Preflight-3 新增的细粒度 traffic-control 指标用于区分“策略本身合理”与“mediator 事后兜底”：

- `mission_critical_block_rate`：由原始动作或 mediator scoring 捕获的关键区域 BlockTrafficZone 比例。
- `traffic_conflict_rate`：同一步中 Block/AllowTrafficZone 矛盾的比例。
- `mediator_changed_traffic_rate`：mediator 修改的 traffic-control 动作比例。
- `preference_block_violation_rate`：违反 mission-aware critical block tolerance 的 BlockTrafficZone 比例。

M7-Preflight-4 新增的 action-selection 诊断指标用于区分“偏好约束实际阻断了什么”与“策略最终替代成了什么”：

- `blocked_by_preference_guard_rate`：hard preference guard 屏蔽候选动作的比例。
- `restore_after_block_guard_rate`：某 agent 存在 hard guard 屏蔽动作后，最终动作转为 `Restore` 的比例。
- `allow_after_block_guard_rate`：某 agent 存在 hard guard 屏蔽动作后，最终动作转为 `AllowTrafficZone` 的比例。
- `soft_penalty_candidate_rate`：soft preference penalty 标记候选动作的比例。
- `soft_penalty_selected_rate`：被 soft penalty 标记的动作最终仍被选中的比例。
- `guard_blocked_action_distribution`：hard guard 实际屏蔽的动作类型分布。
- `soft_penalized_action_distribution`：soft penalty 影响的动作类型分布。
- `raw_top_action_distribution`：mask/penalty 前模型 top-k 候选动作类型分布。

评估脚本额外写入 `action_selection.jsonl`，记录每一步每个 agent 的 intent、mask 前 top-k action、调整后 top-k action、hard-blocked actions 和 soft-penalized actions。该日志用于后续 top-k candidate mediator 和 action preference loss 调试。

M7-Preflight-5 新增的 top-k mediator 诊断指标用于判断 mediator 是否真的从候选集合中替换动作，而不是只保持安全表象：

- `topk_mediator_replacement_rate`：top-k mediator 将 pre-mediator 动作替换为其他动作的比例。
- `topk_selected_rank_mean`：发生 top-k 替换时，被选中候选的平均 rank；没有替换事件时保持为空，避免把“无事件”误读为 rank 0。
- `topk_critical_block_avoided_rate`：原始候选为 mission-critical BlockTrafficZone 且被 top-k 替换为非 critical block 的比例。
- `topk_fallback_sleep_rate`：没有安全候选时回退为 Sleep 的比例。
- `topk_action_deviation_cost`：top-k 替换带来的动作偏离成本，目前按非原始动作替换计数后除以总动作数。

`action_selection.jsonl` 现在区分：

- `selected_action`：pre-mediator action selection 结果。
- `executed_action` / `final_action`：mediator 后实际送入环境的动作。
- `raw_top_actions`：intent mask 内、preference guard/penalty 前的 top-k。
- `adjusted_top_actions`：preference guard/penalty 后的 top-k。
- `candidate_top_actions`：全有效动作 mask 下供 top-k mediator 参考的候选集合。

M13 Stage 5 relation-intent gate 评估会在 `action_selection.jsonl` 中额外记录 gate 诊断字段：

- `relation_intent_gate_trigger_mode`：`metadata` 表示使用静态 metadata 触发 relation bias；`evidence` 表示只使用 host alert、subnet blocked state、currently blocked traffic 等动态证据触发正向 bias。
- `relation_intent_gate_active` / `relation_intent_gate_reasons`：用于统计本步是否实际加入 relation bias，以及由 host、mission、agent、traffic 哪类 relation 触发。
- `relation_intent_gate_suppressed_by_margin`：当 `--relation-intent-gate-margin` 大于 0 且 intent top1-top2 margin 超过阈值时记录 suppression。

这些字段当前用于诊断 Stage 5 gate 是否过密、是否改变 intent/action，以及是否增加危险 traffic action；它们不是单独的 Go 指标，必须结合 return、safety failure、selected intent entropy、collapse count 和 relation ablation 一起解释。

M7-Preflight-6 新增并修正了训练期 action preference loss 诊断口径：

- `pref_loss_coef`：训练命令传入的 action preference loss 系数。
- `pref_loss_value`：当前 update 的 `loss_pref`，即 masked action softmax 对 action penalties 的期望值。
- `weighted_loss_pref`：`pref_loss_coef * pref_loss_value`，用于判断该项是否实际进入总 loss。
- `preference_penalty_mean`：训练 batch 中 action penalty 的平均值。
- `preference_penalty_active_rate`：训练 batch 中 penalty 大于 0 的 action 槽位比例。

训练 run 现在也写入 `metrics.csv`，并记录每个 update 的动作类型分布和 intent 分布。聚合器会在 `*_train_runs.csv` 中输出 `mean_pref_loss_coef` 和 `mean_pref_loss_value`；缺失字段保持为空，不把旧 run 误填为 0。

M7-Preflight-7 将 `history_soft` 的 penalty 信号从单一 critical block 二值 penalty 扩展为连续 soft penalty，并补齐聚合口径：

- `mean_weighted_loss_pref`：训练 run 中 `weighted_loss_pref` 的均值；旧 run 缺失该字段时保持为空。
- `mean_preference_penalty_mean`：训练 batch action penalty 平均强度的 run 均值；用于判断 penalty 是否过宽或过强。
- `mean_preference_penalty_active_rate`：训练 batch 中非零 penalty action 槽位比例的 run 均值；v2 诊断门槛要求 `0 < active_rate <= 0.25`。
- `traffic_disruption_soft_penalty`：`history_soft` 对中高优先级 `BlockTrafficZone` 产生的 graded penalty reason。
- `critical_block_soft_penalty`：保留原有关键区域 full penalty reason；用于和 graded traffic disruption penalty 区分。

v2 结果中的诊断读法：

- 诊断训练 `loss_pref=0.1938`、`weighted_loss_pref=0.00969`、`preference_penalty_active_rate=0.00661`，说明 penalty 信号非零且不过宽。
- 正式 v2 `preference_loss` 训练均值为 `mean_pref_loss_value=0.1813`、`mean_weighted_loss_pref=0.00907`、`mean_preference_penalty_active_rate=0.00450`。

M7 full readiness gate 新增 graph/entity 消融口径：

- `graph_mode`：实验配置与聚合表字段，取值为 `dynamic`、`static` 或 `entity_lite`。`dynamic` 使用当前 subnet-level graph 的动态 blocked/comms/alert 与 edge blocked 特征；`static` 保留 subnet/edge 拓扑、mission priority、intended communication 和 mission criticality，但清零动态 blocked/comms/alert/currently_blocked 特征；`entity_lite` 保留 subnet 节点与静态节点特征，使用 self-loop 替代 communication-policy edges，用于验证“实体节点表示”与“图边结构”的差异。
- `m7_graph_entity_readiness_pilot_generalization_gap.csv` 继续按 `algorithm + train_seed + eval_seed_group + ablation` 配对计算 gap；`graph_mode` 写入 all/train/eval/results CSV，用于解释 graph 消融表，不改变 paired key。

M13 Hetero Graph v2 新增 counterfactual relation audit 口径：

- `hetero_entity_v2`：完整 Heterogeneous Cyber Entity Graph v2，对 host/subnet/agent/mission/traffic relation 同时建模，并输出可审计 metadata。
- `hetero_entity_v2_no_host` / `no_agent` / `no_mission` / `no_traffic`：仅移除对应节点或 relation，用于判断该 relation 是否改变 intent/action。
- `hetero_entity_v2_subnet_only`：只保留 subnet 节点与 self-loop，用于估计所有 hetero relation 的整体影响。
- `relation_mask`：`agent_context` 中记录各 relation 是否 active。
- `relation_type_counts` / `node_type_counts`：当前图中实际 active 的 relation/node 类型数量。
- `intent_changed_rate`：在 frozen checkpoint counterfactual audit 中，masked graph 的 selected intent 与 full `hetero_entity_v2` 不同的比例。
- `action_changed_rate`：masked graph 的 selected action index 与 full `hetero_entity_v2` 不同的比例。
- `mean_intent_prob_l1_delta`：masked graph 与 full graph intent softmax 分布的 L1 距离均值，用于捕捉未改变 argmax 但已经改变置信分布的 relation influence。
- `mean_intent_margin_delta`：masked graph 与 full graph top1-top2 intent logit margin 差异均值，用于判断 relation 是否改变低 margin 决策稳定性。
- `relation_explanations`：counterfactual audit JSONL 中每条 graph decision 的 top relation-ranked explanation，包含 `relation_type`、`source`、`target`、`score` 和 `reasons`。该字段只用于解释和人工审计，不参与策略输出。
- `critic_graph_mode`：Stage 4 critic-only 训练/评估配置字段；`same` 表示旧行为，其他 graph mode 只用于 value-side graph encoder。
- `critic_graph_encoder`：Stage 4 独立 critic graph encoder 类型。若配置为 `same`，checkpoint 中记录实际使用的 actor `graph_encoder` 类型。
- `critic_risk_aux_coef`：Stage 4 auxiliary risk head 训练系数；仅用于 `graph_hmarl`，默认 0。
- `critic_risk_aux_loss`：三维 auxiliary target 的 MSE，预测值使用 sigmoid 压到 `[0, 1]`。
- `weighted_critic_risk_aux_loss`：`critic_risk_aux_coef * critic_risk_aux_loss`。
- `relation_intent_gate_coef`：Stage 5 relation-gated intent bias 系数，默认 0，表示不改变 intent logits。
- `relation_intent_gate_margin`：Stage 5 margin suppression 阈值，默认 0 表示不启用 suppression；大于 0 时，只有低于该 top1-top2 intent probability margin 的决策继续应用 relation bias。
- `relation_intent_gate_trigger_mode`：Stage 5 gate 触发口径。`metadata` 保持静态 relation metadata 触发；`evidence` 只允许 host alert、subnet blocked state、currently blocked traffic 等动态 evidence 触发正向 relation bias。
- `relation_intent_gate_graph_mode`：Stage 5 gate metadata 的 graph mode。`same` 表示读取 actor graph metadata；`hetero_entity_v2` 可在 actor graph 仍为 `dynamic` 时单独读取 Hetero v2 relation metadata。
- `relation_intent_gate_active`：写入 `action_selection.jsonl`，表示本步 gate bias 是否非零。
- `relation_intent_gate_suppressed_by_margin`：写入 `action_selection.jsonl`，表示本步 relation bias 因 `relation_intent_gate_margin` 被抑制。
- `relation_intent_gate_intent_margin`：写入 `action_selection.jsonl`，表示应用 relation bias 前的 intent probability top1-top2 margin。
- `relation_intent_gate_bias`：每个 intent 的 logits bias，顺序与 `INTENTS` 一致；该值在训练 rollout 中保存并在 update 中复用。
- `relation_intent_gate_reasons`：触发 bias 的 relation 规则，例如 `host_subnet->Investigate/Recover`、`subnet_traffic->safety_suppress_ControlTraffic`。
- `relation_intent_gate_traffic_gate`：traffic relation 的 safe/unsafe 摘要，用于判断 `ControlTraffic` 是被鼓励还是被抑制。
- `relation_context_snapshot`：写入 `action_selection.jsonl` 的 Stage 5 state/relation context 摘要，包含 host alert load、subnet blocked/policy state、mission priority、agent responsible subnet state、blocked traffic relation counts 和 critical traffic counts。它只用于离线 replacement target / calibration，不直接参与 actor 决策。
- `intent_selection_mode=relation_evidence`：M13 Stage 5 selection-router 诊断模式。它不把 relation bias 直接加进 logits，而是在低 margin candidate intents 中按正向 relation evidence、责任顺序和候选 action score 做确定性选择。
- `intent_selection_mode=relation_evidence_audit`：M13 Stage 5 evaluation-only 复现实验模式。它要求正向 relation evidence，但不使用 action-score 竞争性过滤；仅用于生成 context-rich replacement target，不允许作为 actor/gate 放权证据。
- `relation_replacement_safety_enabled` / `relation_replacement_safety_suppressed`：写入 `action_selection.jsonl` 的 runtime filtered-router 字段。前者表示加载了 single-intervention signature risk table；后者表示本步 relation-driven selection 命中 unsafe/no-safe-conflict local signature，并回退 baseline argmax intent/action。
- `relation_replacement_signature_key` / `relation_replacement_signature`：runtime filtered-router 对 agent、baseline/candidate intent、baseline/candidate action type、normalized action label、exact step 和 step bucket 生成的 signature 标识。空值表示本步没有发生可检查的 relation-driven replacement。
- `relation_replacement_risk_rows` / `relation_replacement_risk_unsafe_rows` / `relation_replacement_risk_safe_rows` / `relation_replacement_risk_mean_cost`：命中 risk table 时的训练侧局部风险统计，用于审计 suppressor 是否只抑制有 unsafe evidence 且无 safe conflict 的 pattern。
- `relation_replacement_used_unknown_safe_prior`：signature 未在 risk table 中出现时为 true，表示当前采用 conservative unknown-safe prior；它不是“证明安全”，只是不因未知而硬抑制。
- `context_*` replacement target fields：`scripts/analyze_relation_replacement_cost.py` 从 `relation_context_snapshot` 展开的 CSV 字段，例如 `context_host_alert_count`、`context_subnet_blocked_mean_max`、`context_responsible_intended_allowed_blocked_traffic_count`、`context_traffic_critical_blocked_count`。这些字段用于检验 learned replacement-safety scorer 是否能区分同一 transition 在不同状态下的 safe/harmful 结果。
- `baseline_adjusted_top_gap` / `candidate_adjusted_top_gap` / `selected_adjusted_score_delta` / `*_selected_candidate_rank`：replacement target 中的 action-ranking context，用于判断 relation-driven replacement 是否把策略推向明显更弱或更强的 action candidate。
- `episode_replacement_count` / `episode_tiebreak_replacement_count`：同一 candidate episode 中发生的 replacement 总数和 tiebreak replacement 总数。若负 return episode 中该值大于 1，则单行 replacement target 属于低置信 episode-level attribution。
- `replacement_attribution_confidence`：replacement target 的归因置信标签。`single_replacement` 表示整集只有一个 replacement；`multi_replacement_cost_episode` 表示负 return / safety cost episode 中同时有多个 replacement，不能证明单个 replacement 的因果成本；`multi_replacement_neutral_episode` 表示多 replacement 但 episode 未变差。
- `replacement_cost_target_per_replacement`：把 episode-level replacement cost 按同一 episode replacement 数量均分的诊断值，仅用于审计 attribution noise，不作为在线 gate feature。

Stage 4 smoke 的诊断读法：

- `graph_mode=dynamic` 且 `critic_graph_mode=hetero_entity_v2` 表示 actor 仍使用旧 dynamic graph，Hetero v2 只进入 critic/value path。
- `checkpoint` 中出现 `critic_graph_encoder.*` 只能证明独立 value-side graph path 已实例化，不能证明 value/return 已经改善；必须结合 10-20 updates pilot 的 `value_loss`、return、safety 和 intent 指标判断。
- M13 seed702 10-update pilot 的读法：critic-only Hetero v2 相比 dynamic control 降低 `loss_base` spike，并把短评估 traffic-control rate 从 0.2 降到 0；但 return 没有改善，selected intent entropy 明显降低。因此该信号只能支持继续 critic-only value/risk head 复核，不能支持 Stage 5 actor/intent 放权。
- M13 auxiliary risk head 读法：非零 `critic_risk_aux_loss` 只能证明 mission/traffic/responsibility targets 接通；若 return 不改善、selected intent entropy 仍低于 control、或 value-side spike 反弹，则不能作为 Stage 4 Go 证据。
- M13 Stage 5 gate 读法：pure gate audit 中应同时看 `intent/action changed`、`unsafe suppressed rows`、traffic action count、`BlockTrafficZone` count、return 和 safety。gate 能改变 intent/action 但不能增加 dangerous traffic；训练 pilot 还必须检查 selected intent entropy、collapse count 和 traffic-control rate。10-update `coef=0.05/0.025` 曾因 return/safety 不退化、entropy 1.56/1.51-1.56、collapse count 3/3/3 进入 Go-to-confirm；但 20-update confirm 均退化到 entropy 1.259/1.296/1.259、collapse count 4/4/4，因此 Stage 5 当前 Hold。
- M13 margin gate 读法：`relation_intent_gate_suppressed_by_margin > 0` 只说明 suppression 机制触发，不等同于行为改善。当前 `margin=0.12` 没有触发 suppression；`margin=0.02` 抑制约 40% gate rows，但 selected intent/action 分布没有变化，因此不能作为 Stage 5 Go 证据。
- M13 evidence trigger 读法：`relation_intent_gate_trigger_mode=evidence` 能证明 gate 是否由动态证据触发，而不是静态 topology/mission metadata 触发。本轮把 gate active 降到 58/56/50 并改善 10-update entropy，但 20-update confirm 仍退回 1.259/1.296/1.259、collapse 4/4/4，因此它是有效诊断，不是 Stage 5 Go。
- M13 relation-evidence selection-router 读法：`mean_intent_tiebreak_rate > 0` 需要同时满足 return/safety 不退化。v1 有 0.089-0.116 的 tiebreak rate，但 default/mission return 降到 -25；v2 return/safety 干净但 tiebreak rate 为 0，因此两者都不能作为 Stage 5 Go。
- M13 runtime filtered router 读法：`relation_replacement_safety_suppressed > 0` 只有在 relation intervention 仍非零、replacement-cost audit 的 mean delta 不为负、safety failure 为 0 时才是正向信号。当前 default/mission 各 suppress 1 次已知 harmful signature，并保留 7 个最终 replacement；unseen 保留 6 个；三场景 delta 0、safety 0。因此它通过 closed-loop evaluation-only 小门，但仍不能替代训练期 confirm 或第二 seed/holdout confirm。

v4/readiness 结果中的诊断读法：

- v4 `preference_loss` 训练均值为 `mean_pref_loss_value=0.3207`、`mean_weighted_loss_pref=0.0160`、`mean_preference_penalty_active_rate=0.0148`，evaluation mean return 回到 -75.0，说明 action-selection gate 已从 v2 No-Go 推进为 Go。
- `m7_preference_loss_coef_pilot` 中 `0.01/0.05/0.1` 的 weighted pref loss 分别约为 0.0032、0.0160、0.0321，但 evaluation mean return 均为 -75.0；完整 M7 默认仍用 0.05。
- `m7_graph_entity_readiness_pilot` 中 dynamic/static/entity-lite Graph-HMARL 的 evaluation safety 指标均为 0.0，return 分别为 -75.0、-77.5、-77.5；该读法只能支持进入完整 M7 的消融设计，不能替代完整 M7 统计结论。
- `m7_full_ready_v2` 中 Graph-HMARL dynamic/static/entity_lite preference-loss 训练 `mean_pref_loss_value` 约为 0.3516/0.3520/0.3518，说明 preference-loss 信号在完整 M7 中仍可观测；但 `mission_preference_shift` 下 critical block rate 约为 0.0709/0.0672/0.0706，说明偏好信号还没有在偏好转移场景中形成足够稳定的安全约束。
- 早期 Preflight-7 v2 的 evaluation return 仍为 -98.3333，因此只能说明训练信号已修复；后续 v4/readiness 解除进入完整 M7 的阻塞，但完整 M7 v2 又暴露出 M8 前必须修复的偏好转移与 intent 稳定性问题。

M7-Fix 新增 intent stability 与 shifted preference 诊断口径：

- `intent_entropy_coef`：训练命令传入的额外 intent entropy bonus 系数；当前只传给 `hmarl` 与 `graph_hmarl`，MAPPO 不使用。
- `train_intent_entropy`：训练 update 中 intent 分布的独立 entropy，不与 action entropy 混合。
- `weighted_intent_entropy_bonus`：`intent_entropy_coef * train_intent_entropy`，用于判断 bonus 是否实际进入 loss。
- `original_mission_phase` / `shifted_mission_phase`：`shifted_history_soft` 等 shifted family preference 在 `penalized_actions` 中记录的偏好相位来源，用于确认 mission shift 场景没有退化为 static preference。

`m7_fix_targeted_pilot` 的诊断读法：

- 所有 evaluation 的 `mean_mission_critical_block_rate` 均为 0.0，说明 shifted family preference 修复了完整 M7 v2 的偏好转移 safety 失败。

Seed 703 deterministic tie-break 新增 selected-intent 诊断口径：

- `intent_tiebreak_rate`：evaluation 中低 margin deterministic tie-break 被实际触发的动作比例。该指标只表示低 margin argmax 固定被重排的频率，不等同于 mediator intervention，也不表示动作被安全兜底替换。
- `mean_intent_tiebreak_rate`：聚合后的 tiebreak 触发率均值；旧 run 缺失该字段时保持为空。
- `intent_selection_mode`：写入 `action_selection.jsonl` 的评估期 intent 选择模式，当前取值包括 `argmax`、`responsibility`、`action_responsibility`、`relation_evidence` 和 `relation_evidence_audit`。
- `intent_tiebreak_margin_threshold`：低 margin candidate intent 的阈值；本轮 confirm 采用 `0.07`。
- `intent_tiebreak_applied` / `intent_tiebreak_reason`：记录是否从 argmax 切换到 responsibility 选择，以及触发原因。
- `intent_argmax` / `intent_candidate_intents`：分别记录原始 argmax intent 和低 margin 候选集合，用于解释 tie-break 是否只发生在 logits 接近时。

`m7_intent_stability_tiebreak_confirm` 的诊断读法：

- seed 703 default/host/mission shift 的 `mean_intent_tiebreak_rate` 约为 0.2009/0.1995/0.2008，说明修复只在约 20% 的低 margin 决策上介入。
- seed 703 三场景 `mean_intent_entropy` 提升到 1.3435/1.3461/1.3326，同时 invalid action rate、mission critical block rate 和 mediator intervention rate 均为 0.0。
- seed 702 三场景 `mean_intent_entropy` 约 1.6094，return 不低于 frozen baseline，说明保守 tie-break 没有拖垮已通过 seed。
- dynamic seed 702 的 mission shift return 从 v2 的 -563.1667 改善到 -537.3333，且 critical block 从约 0.2127 降至 0.0。
- train seed 703 的 evaluation `mean_intent_entropy` 仍低于 1.2：dynamic 约 1.02，entity_lite/static 低于 0.9；因此 `intent_entropy_coef=0.02` 不能视为有效 intent repair。

完整 M7 v3 的诊断读法：

- `m7_full_ready_v3` 聚合 `rows=360`、`eval_rows=324`、`train_rows=27`、`baseline_rows=9`、`gaps=243`，所有 run status 为 `completed`，evaluation checkpoint load success 最小值为 1.0。
- Graph-HMARL personalized dynamic 主线的 `mean_invalid_action_rate`、`mean_mission_critical_block_rate` 和 `mean_mediator_intervention_rate` 均为 0.0；seed 703 四个场景 `mean_intent_entropy` 为 1.3435/1.3435/1.3461/1.3326。
- `mean_intent_tiebreak_rate` 在 dynamic 主线中均值约 0.1847，最大值 0.3246；该值用于说明低 margin responsibility tie-break 的依赖程度，不能等同于 mediator intervention。
- Graph-HMARL entity_lite/static/dynamic 的 mean return 分别为 -421.681/-451.375/-459.361，均优于 rule baseline -559.833 与 sleep baseline -637.333；但 entity_lite seed 703 selected-intent entropy 低于 1.2，因此不能只按 return 把 entity_lite 升为最终主线。
- `unseen_seed_eval` 当前没有额外 observation perturbation，且与 `default_eval` 使用相同 eval seed group；相关 gap 为 0.0 时只能说明聚合配对链路一致，不能作为真实未见随机种子泛化的充分证据。

Seed 703 intent stability repair 新增诊断口径：

- `intent_logits` / `intent_probs`：evaluation 每步每个 agent 的 intent logits 与 softmax 概率，写入 `action_selection.jsonl`，用于区分 soft probability 分布和 deterministic argmax 行为。
- `intent_top1` / `intent_top2`：概率最高和次高 intent 的索引。
- `intent_top1_prob` / `intent_top2_prob`：top-1 与 top-2 intent 概率。
- `intent_top1_margin`：`top1_prob - top2_prob`；低 margin 但 argmax entropy 低时，说明主要是 deterministic tie-breaking 或低差距固定选择。
- `intent_prob_entropy`：每步 soft intent probability entropy；接近 `ln(num_intents)` 时说明模型并非高置信度塌缩。
- `per_agent_intent_entropy`：每个 agent 的 selected intent 序列 entropy，用于判断 collapse 是否集中在少数 agent。
- `per_agent_intent_top1_share`：每个 agent 最常用 intent 的占比。
- `agent_intent_collapse_count`：top1 share 大于等于 0.98 的 agent 数。
- `intent_balance_loss`：按 agent 聚合 batch 内 intent probability，惩罚单一 intent 的 agent-level mean probability 超过阈值。
- `intent_margin_loss`：惩罚 top1 与 top2 logit margin 超过目标值，尝试降低 deterministic argmax 的高差距固定。

本轮 seed 703 诊断读法：

- `m7_intent_stability_seed703_diagnostic` 中 dynamic seed 703 的 `mean_intent_prob_entropy` 约 1.7724，接近 6 个 intent 的均匀分布上限；但 selected-intent entropy 只有约 1.01-1.03，说明 soft distribution 本身没有高置信度塌缩。
- `mean_eval_intent_top1_margin` 约 0.16，配合较高 `mean_intent_prob_entropy`，说明失败点是低 margin argmax 固定，不是训练期 entropy bonus 可以直接解决的高置信度 fixation。
- `m7_intent_stability_seed703_entropy_probe` 中 `intent_entropy_coef=0.05/0.10` 没有提升 evaluation argmax entropy。
- `m7_intent_stability_seed703_balance_pilot` 中 balance/margin loss 非零但量级很小，evaluation 指标与 entropy-only 对照相同；因此当前 No-Go，下一步转向结构性 intent prior 或 responsibility regularizer。

尚需在 M7 扩展：

- green availability proxy。
- critical zone service disruption。
- redundant action rate。
- action deviation cost。
- 更精细的 mission preference violation 分解，例如按 zone、action type、原始动作、执行动作和 mediator reason 拆分。

## 泛化指标

```text
generalization_gap = default_eval_mean_return - perturbed_eval_mean_return
relative_gap = generalization_gap / max(abs(default_eval_mean_return), 1.0)
```

M7 中泛化 gap 只对 evaluation run 计算，配对键为 `algorithm + train_seed + ablation`。`host_alert_order_perturb` 仅表示 observation-level host alert order perturbation，不表示真实 CAGE4 拓扑变化。

M7-Preflight-2 起，paired pilot 的泛化 gap 配对键扩展为：

```text
algorithm + train_seed + eval_seed_group + ablation
```

这样同一 `eval_seed_group` 下的 `default_eval` 与 `host_alert_order_perturb` 使用相同 CAGE4 eval seed，减少环境随机性对扰动结论的污染。

## M8 统计与失败案例输出

M8 起，`scripts/aggregate_results.py` 除原有结果表外，还会输出：

- `*_statistics.csv`：按 `algorithm + ablation + eval_scenario + graph_mode + graph_encoder + head_mode + preference_mode` 聚合 run-level return，输出 `n`、`mean_return`、`std_return`、`ci95_low`、`ci95_high` 和主要 safety/intent 均值。
- `*_failure_cases.csv`：标记需要进入失败案例分析的 run。

失败类型包括：

- `invalid_action`：`mean_invalid_action_rate > 0`。
- `mission_critical_block`：`mean_mission_critical_block_rate > 0`。
- `mediator_intervention`：`mean_mediator_intervention_rate > 0`。
- `intent_collapse`：H-MARL / Graph-HMARL 的 `mean_intent_entropy < 1.2`。
- `tiebreak_overuse`：`mean_intent_tiebreak_rate > 0.35`。
- `checkpoint_load_failure`：evaluation checkpoint load success 小于 1.0。

这些阈值是 M8 判定协议的一部分。M8 main 开始后不得根据最终结果再放宽阈值。

## Off-policy Value Diagnostic 指标

M13 Stage 4 起，`scripts/diagnose_critic_value_offpolicy.py` 会在 frozen behavior policy 生成的同一批状态上比较不同 checkpoint 的 value 预测。相关字段只用于 critic/value 诊断，不等同于 evaluation return。

- `candidate`：被评估的 value checkpoint 名称，例如 `dynamic`、`hetero_no_aux`、`hetero_aux1`。
- `scenario`：诊断场景；`overall` 表示跨场景合并。
- `n`：用于该 candidate/scenario 聚合的 per-agent transition 数。
- `return_target`：由实际 reward 按 `gamma` 反向折扣得到的 per-agent reward-to-go，写入 `value_predictions.jsonl`。
- `value_mean`：candidate value 预测均值。
- `target_mean`：`return_target` 均值。
- `bias`：`mean(value - return_target)`；正值表示 value 相对 target 更乐观。
- `mae`：`mean(abs(value - return_target))`；只衡量绝对误差幅度。
- `mse`：`mean((value - return_target)^2)`。
- `rmse`：`sqrt(mse)`；对大误差更敏感，当前用于 Stage 4 value diagnostic 的主要误差口径。
- `corr`：value 与 `return_target` 的 Pearson correlation；target 或 prediction 方差过小时留空。
- `explained_variance`：`1 - var(return_target - value) / var(return_target)`；target 方差过小时留空。小于等于 0 说明没有解释 return target 方差。

M13 当前读法：Hetero critic 的 MAE 小幅改善不能单独作为 Go；只有 RMSE、correlation/EV、return、safety 与 selected intent entropy 同时不弱于 dynamic control，才可能进入 Stage 5。

## Graph Update Stability 指标

M13 Stage 4 起，Graph-HMARL 训练日志可额外记录以下 value/advantage 稳定性字段。默认训练行为仍为 `graph_advantage_mode=raw`、`graph_value_loss_coef=0.5`，历史结果不需要重解释。

- `graph_advantage_mode`：Graph-HMARL PPO-style update 使用的 advantage 口径；`raw` 为旧行为，`normalized` 表示 batch 内 `(advantage - mean) / std`。
- `graph_advantage_mean`：实际用于 policy loss 的 advantage 均值。`normalized` 模式下应接近 0。
- `graph_advantage_std`：实际用于 policy loss 的 advantage 标准差。`normalized` 模式下应接近 1。
- `graph_value_loss_coef`：Graph-HMARL base loss 中 value loss 的系数。旧行为为 0.5。
- `weighted_graph_value_loss`：`graph_value_loss_coef * value_loss`，用于判断 value loss 对 `loss_base` 的实际贡献。
- `graph_policy_loss_coef`：Graph-HMARL actor-side update 系数。默认 1.0 保持旧行为；0.0 用于 frozen-policy / critic-side diagnostic，会把 policy loss、entropy bonus、intent/preference/router 等 actor-side 项置零。
- `weighted_graph_policy_loss`：`graph_policy_loss_coef * policy_loss`，用于确认 policy loss 是否实际参与 `loss_base`。
- `weighted_graph_entropy_bonus`：`graph_policy_loss_coef * 0.01 * entropy`，用于确认 PPO entropy bonus 是否仍在 actor path 上施加影响。
- `policy_loss` / `value_loss` / `entropy`：训练 update 的 policy、value 与 entropy 子项，和 `loss_base` 一起用于诊断 value-side spike 是否来自 raw value loss 或 policy advantage。

M13 当前读法：`graph_advantage_mode=normalized` 与 `graph_value_loss_coef=0.1` 在 seed702 上产生 Stage 4 正向候选，但属于训练口径诊断；必须通过小规模 confirm 后才能作为 Stage 5 gate 依据。

2026-05-30 frozen-policy smoke 读法：`graph_policy_loss_coef=0.0`、`weighted_graph_policy_loss=0.0`、`weighted_graph_entropy_bonus=0.0` 时，独立 `critic_graph_encoder` 配置下 actor_heads/shared_actor_encoder drift 为 0，critic_graph_encoder 有小幅 drift。若 `critic_graph_mode=same` 共享 actor graph encoder，value loss 仍可能更新 shared graph path，因此 frozen-policy 结论必须同时检查 checkpoint drift。

2026-05-30 seed703 10-update 读法：`graph_policy_loss_coef=0.1` 能降低 actor drift，但 return 仍为 -5.0/0.0/-30.0；`graph_policy_loss_coef=0.0` 完全冻结 actor path，但 return 为 -2.5/-25.0/-30.0。该系数更适合作为 provenance/diagnostic 字段，而不是当前 Stage 4 的主要修复旋钮。

## M13 Runtime Replacement Safety 指标

Stage 5 runtime filtered router 评估在 `action_selection.jsonl` 中额外记录 relation replacement suppressor 是否启用、是否抑制、signature key 和 risk rows。首组 eval seed1701/1801 中 default/mission 各 suppress 1、保留 7 个最终 relation replacements，unseen 保留 6 个；holdout eval seed1702/1802 中 default/mission 各 suppress 1、保留 4 个最终 replacements，unseen 保留 7 个。两组三场景的 replacement-cost mean delta 均为 0，safety failure 为 0。该指标只支持 Stage 5 evaluation-only gate，不等同于训练期或 actor action-head 放权。

## M13 Target Outcome Feature 指标

Stage 4 target-ranking 诊断现在额外输出 `target_outcome_rows.csv`、`target_outcome_group_summary.csv` 和 `target_outcome_policy_summary.csv`。这些字段只用于离线 target-selection 诊断，不参与 actor 或 mediator。

- `baseline_target_kind` / `candidate_target_kind`：解析后的 target 类型，例如 `host`、`subnet`、`traffic_relation`。
- `baseline_target_role` / `candidate_target_role`：host target 的角色，例如 `server_host`、`user_host`。
- `target_role_transition`：baseline 到 candidate target role 的变化，例如 `server_host->user_host`。
- `baseline_target_subnet` / `candidate_target_subnet`：解析出的 target subnet。
- `same_target_subnet` / `same_target_role`：二值或 `unknown`，用于区分局部 retarget 和跨 subnet retarget。
- `candidate_target_rank_bucket`：candidate target 在 baseline adjusted top-k 中的离散 rank bucket；missing 表示没有出现在记录的 top-k 中。
- `score_delta_bucket`：candidate target score 相对 baseline selected target score 的离散差值 bucket。
- `single_intervention_return_delta` / `single_intervention_label`：单替换反事实 replay 的局部收益标签。
- `observed_batch_replay_return_delta`：对应 episode 在 all-target batch replay 中的观测 delta；这是组合背景，不是该 row 单独因果贡献。
- `reading`：summary 对 feature slice 的读法，例如 `mixed_single_step_effects_require_gate`、`single_step_help_signal`、`batch_positive_but_single_neutral`。

当前 seed703 读法：candidate-in-top-k 不是安全信号，因为 66 个 top-k rows 包含全部 4 个 harmful rows；rank_missing 反而集中 3 个 helpful rows；agent3 Analyse server->user 单步全 neutral。后续 target-ranking learner 必须同时利用 rank/score、时序、agent/action、target role/subnet 和 outcome signal，不能用单一 feature hard gate。

## M13 Target Candidate Ranking 指标

Stage 4 candidate-level target-ranking audit 输出 `target_candidate_rows.csv`、`target_candidate_summary.csv` 和 `target_candidate_policy_summary.csv`。这些字段用于构造离线 target ranker 的候选集与 keep/select 标签，不参与当前 actor 或 mediator。

- `slot_id`：同一 state/agent/action type 下的 target-selection 决策槽，用于比较 baseline target、logged alternatives 和 oracle target。
- `candidate_source`：候选来源，例如 `logged_topk`、`baseline_selected`、`oracle_missing_from_logged_topk`。后者只表示 dynamic oracle target 不在记录 top-k 内，是 upper-bound/coverage gap，不是可部署 candidate。
- `candidate_rank` / `candidate_rank_bucket`：候选 target 在 baseline adjusted top-k 中的排名与离散桶。
- `candidate_is_baseline_selected` / `candidate_is_oracle_target`：是否为 baseline 已选 target、是否等于 dynamic oracle target。
- `candidate_single_intervention_label` / `oracle_single_intervention_label`：候选或 oracle target 的单替换 outcome 标签，用于区分 helpful、harmful 和 neutral。
- `oracle_in_logged_topk_rate`：oracle target 是否已出现在 logged top-k candidate set 中，决定离线 learner 能否在不扩展 action search 的前提下恢复该 target。
- `oracle_missing_added_slots`：为了审计 upper bound 额外补入的 missing oracle slots 数量。
- `oracle_hit_rate` / `oracle_harmful_hits` / `oracle_helpful_hits`：简单 selector 命中 oracle target 的比例及其 outcome 风险。

当前 seed703 读法：84 slots 中 66 个 oracle target 已在 logged top-k，覆盖率足以训练离线 ranker；但 `top_logged_alternative` 虽命中 58/84 oracle target，却包含全部 4 个 harmful rows，`user_host_logged_alternative` 仍含 2 个 harmful，`server_to_user_logged` 45 个命中全为 neutral。因此下一步是 slot-wise outcome-aware ranker/label 设计，而不是把 rank 或 host-role selector 闭环放进 actor。

## M13 Target Ranker Training Target 指标

Stage 4 outcome-aware target-ranker audit 输出 `target_ranker_rows.csv`、`target_ranker_slot_summary.csv`、`target_ranker_dataset_summary.csv`、`target_ranker_split_summary.csv` 和 `target_ranker_policy_summary.csv`。这些指标只评估离线标签可学习性，不参与 actor、mediator 或 runtime router。

- `single_helpful_logged_targets`：logged top-k 内 oracle target 的 single-intervention label 为 helpful 的 slot 数，是最保守可学习正样本。
- `single_helpful_missing_oracle`：helpful oracle 不在 logged top-k 的 slot 数，只能作为 candidate coverage gap / upper bound。
- `single_harmful_logged_targets`：logged top-k 内 oracle target 为 harmful 的 slot 数，ranker 必须避开。
- `batch_positive_safe_logged_targets`：batch replay 为正且 single-step 不 harmful 的 logged oracle slot 数，是弱正样本，含 episode-level 组合归因噪声。
- `target_mode=single_helpful_only`：只把 logged helpful oracle 当正样本。
- `target_mode=batch_positive_safe`：把 batch-positive 且非 harmful 的 logged oracle 当弱正样本。
- `positive_target_hit_rate`：episode split ranker 在 held-out slots 中选中正样本的比例。
- `unsafe_selected_rows`：episode split ranker 选中 known harmful target 的数量。
- `unknown_selected_rows`：ranker 选择了没有 outcome 证据的非-oracle candidate，不能算安全证据。
- `signature`：用于离线 split ranker 的 feature key。当前包括 `action_role`、`agent_action_role`、`temporal_action_role`、`role_rank`、`action_target`、`agent_action_target`、`temporal_action_target`、`agent_temporal_action_target`、`temporal_role_rank`、`rank_score_role`、`exact_target_temporal`。宽松 signature 仅用于诊断，不能因为 selected rows 更多就视为更安全。
- `baseline_agent_action_target_recent_bucket` / `candidate_agent_action_target_recent_bucket`：同一 episode 中、当前 step 之前，该 agent 对同一 action type + target 的 recent count bucket；`hist_0`、`hist_1`、`hist_2_3`、`hist_4_plus`。
- `baseline_global_action_target_recent_bucket` / `candidate_global_action_target_recent_bucket`：所有 agent 的 action type + target recent count bucket。
- `baseline_agent_target_recent_bucket` / `candidate_agent_target_recent_bucket`：该 agent 对同一 target 的 recent count bucket，不区分 action type。
- `candidate_vs_baseline_agent_action_history` / `candidate_vs_baseline_global_action_history`：candidate 与 baseline 的 recent history 对比，例如 `both_unseen`、`candidate_more_seen`、`baseline_more_seen`、`equally_seen`。
- history signatures：`history_target`、`agent_history_target`、`temporal_history_target`、`role_rank_history`。这些 signature 只能用于 history-aware ranker rows；如果旧 rows 没有 history 字段，不能把空字段匹配解读为有效证据。

当前 seed703 读法：single helpful logged 只有 1，helpful missing 有 3，harmful logged 有 4；所有 episode split signature ranker 的 positive hit 都为 0，unsafe selected 为 0。也就是说当前数据可以学到“不乱动更安全”，但学不到“何时安全地修复 target drift”。下一步应扩大 target candidate coverage 或补充反事实 outcome 数据。

2026-05-29 topk10 复核读法：`action_selection_topk=10` 只改变日志候选宽度，不改变策略选择。该复核中 return 仍为 -15.0、safety failure 0；`oracle_in_logged_topk_rate` 从 0.786 提到 1.0，`oracle_missing_added_slots` 从 18 降到 0，说明 candidate coverage 可修复。但 `positive_target_hit_rate` 仍为 0，说明 ranker 仍缺少跨 episode 可泛化的 outcome 标签。

2026-05-29 topk10 ep4 复核读法：4 episodes 下 Hetero/Dynamic return 为 -15.0/-5.0，safety 与 traffic-control 均为 0；target drift rows 168，`oracle_in_logged_topk_rate=1.0`。`single_helpful_logged_targets=8`、`single_harmful_logged_targets=6`、`batch_positive_safe_logged_targets=75`。`single_helpful_only` 的 temporal-role-rank 与 exact-target-temporal split ranker `positive_target_hit_rate=0.875`，且 `unsafe_selected_rows=0`、`unknown_selected_rows=0`，这是 offline ranker 的正向信号；但 `batch_positive_safe` 会选中过多 neutral/unknown，因此不能作为 actor 放权指标。

2026-05-30 signature sweep 读法：在相同 topk10 ep4 source 上，`temporal_role_rank` 与 `exact_target_temporal` 仍是唯一 `unsafe_selected_rows=0` 且 `unknown_selected_rows=0` 的 single-helpful split signal，selected 20、positive hits 7/8。`role_rank` selected 53、`rank_score_role` selected 33、`agent_temporal_action_target` / `temporal_action_target` selected 27，但会选择 unknown candidates；`action_role`、`action_target`、`agent_action_role`、`agent_action_target` positive hit 为 0。因此宽松 signature 只能作为覆盖率诊断，不是更安全的 selector。

## M13 Target Ranker Replacement Replay 指标

Stage 4 ranker-selected replay 输出 `ranker_replacement_rows.csv`、`ranker_replacement_decisions.csv`、`ranker_replacement_split_summary.csv`、`ranker_replacement_summary.csv` 和 `filtered_replay_summary.csv`。这些指标检查 offline ranker 选出的 target replacements 是否能被 open-loop replay 执行，不参与 actor 或训练。

- `selected_rows`：ranker 在全部 slot 中选择替换 target 的次数。
- `positive_target_hits`：selected rows 中命中 helpful oracle target 的次数。
- `unsafe_selected_rows`：selected rows 中命中 known harmful target 的次数；非 0 即 No-Go。
- `unknown_selected_rows`：selected rows 中选择了没有 outcome 证据的非-oracle candidate；非 0 时不能算安全证据。
- `applied_rows`：open-loop replay 中 target action 实际通过 mask 并执行的行数。
- `fallback_rows`：target action 不可用或 replay 过程 fallback 的行数；非 0 表示 replay 口径不干净。
- `mean_filtered_return_delta`：ranker-selected replacements 相对 baseline open-loop replay 的 episode return delta 均值；使用 `--include-all-baseline-episodes` 时包含无 replacement 的 baseline episodes。

2026-05-29 topk10 ep4 ranker-selected replay 读法：temporal-role-rank 与 exact-target-temporal 均 selected 20/168 rows，positive hit 7/8，unsafe/unknown 0；4-episode replay `applied_rows=20`、`fallback_rows=0`、`mean_filtered_return_delta=+5.0`，safety 与 traffic-control 0。这是 open-loop Go-to-validate，不是 Stage 6 actor 放权指标。

## M13 Evaluation-only Target Ranker 指标

`scripts/evaluate.py` 的 target ranker 默认关闭，只有传入 `--target-ranker-rows` 时才在 action selection 后、mediator 前进行同 action-type target 替换。该路径输出 action-selection 日志字段，不参与训练 rollout 或 actor action head。

- `target_ranker_enabled`：是否加载了 target-ranker rows。
- `target_ranker_selected`：本步是否替换了 selected action 的 target。
- `target_ranker_reason`：选择或保留 baseline 的原因，例如 `signature_match`、`no_matching_signature`、`action_type_filtered`。
- `target_ranker_split_policy`：`leave_one_split` 表示当前 split 值在训练表中，按 split 留出；`all_rows` 表示当前 split 不在训练表中，使用全部 signatures。
- `target_ranker_positive_signatures` / `target_ranker_unsafe_signatures` / `target_ranker_usable_positive_signatures`：当前 split 可用 signature 规模。
- `target_ranker_unsafe_skips`：候选命中 unsafe signature 后被跳过的次数。
- `target_ranker_candidate_rank_bucket` / `target_ranker_score_delta_bucket`：被选 target 在当前 adjusted top-k 中的 rank 与相对 baseline score bucket。

`scripts/analyze_target_ranker_transfer.py` 对已有 baseline `action_selection.jsonl` 做离线迁移覆盖率审计，不运行环境、不改变 action selection。`--signature all` 会对全部 signatures 做 sweep，并在 summary 中写出 `signature` 字段。它输出 `target_ranker_transfer_rows.csv`、`target_ranker_transfer_summary.csv`、`target_ranker_transfer_signature_summary.csv`、`target_ranker_transfer_episode_summary.csv` 和 `target_ranker_transfer_audit.md`。关键字段包括：

- `eligible_rows`：selected action 的 action type 被允许进入 ranker 的行数。
- `candidate_slots`：eligible rows 中可尝试按 signature 匹配 target 的槽位数。
- `usable_signature_matches`：命中正向且未被 unsafe signature 冲突覆盖的槽位数。
- `unsafe_signature_matches` / `unsafe_skips`：命中 unsafe signature 并被跳过的槽位数或次数。
- `selected_rows`：离线 ranker 可替换 baseline target 的行数。
- `action_type_filtered`：因 action type 不在允许集合而过滤的行数。
- `no_matching_signature`：eligible 但找不到可用 signature 的行数。

2026-05-30 起，transfer audit 还输出候选级 profile 文件：

- `target_ranker_transfer_candidate_rows.csv`：每个 eligible action row 下，每个同 action-type alternative target 一行。
- `target_ranker_transfer_candidate_summary.csv`：按 signature/run 聚合 candidate rows。
- `source_match_state`：candidate signature 与源侧标签的关系，包括 `usable_positive_signature`、`unsafe_signature`、`unsafe_positive_conflict`、`no_source_signature`。
- `usable_positive_signature_match` / `unsafe_signature_match` / `positive_signature_match`：候选 profile 是否命中源侧可用正向、unsafe 或原始 positive signature。
- `top_no_source_profiles` / `top_usable_profiles` / `top_unsafe_profiles`：按 `agent:action:baseline_target->candidate_target:role_transition:rank_bucket:score_delta_bucket` 汇总的主要 profile。

2026-05-29 topk10 ep4 closed-loop 读法：baseline Hetero action_resp012 topk10 ep4 return 为 -15.0。temporal-role-rank 与 exact-target-temporal selector 均得到 mean return -10.0，invalid、mediator、mission-critical 和 traffic-control 均为 0。两个 run 的 action-selection rows 各为 380，target-ranker selected 各 21；temporal unsafe skips 合计 36，exact unsafe skips 合计 15。这是 closed-loop evaluation-only Go-to-cross-seed，不是 Stage 6 actor 放权指标。

2026-05-29 holdout seed1804 读法：继续使用 seed1803 topk10 ep4 ranker rows。Baseline mean return 为 -16.25；temporal-role-rank 与 exact-target-temporal selector 均为 -11.25，invalid、mediator、mission-critical 和 traffic-control 仍为 0。两个 selector run 的 action-selection rows 各为 380，target-ranker selected 各 14；temporal unsafe skips 合计 27，exact unsafe skips 合计 13。该指标支持“首个 holdout eval seed pass”，但不是跨 train seed 或 actor 放权指标。

2026-05-29 holdout seeds1805/1806 读法：seed1805 baseline/temporal/exact mean return 为 -21.25/-8.75/-16.25；seed1806 为 -28.75/-12.50/-28.75。两个新增 seeds 中 temporal selector selected 42 rows、unsafe skips 66；exact selector selected 21 rows、unsafe skips 17。合并 holdout seeds1804/1805/1806 后，baseline mean -22.08，temporal mean -10.83，exact mean -18.75；invalid、mediator、mission-critical 和 traffic-control 全为 0。Temporal-role-rank 是更稳的 target-ranker 候选；exact-target-temporal 因 seed1806 no-op 不能作为独立 Go 指标。

2026-05-29 cross-checkpoint seed702 读法：继续使用 seed703 topk10 ep4 ranker rows，但 checkpoint 换成 seed702 Stage 4 confirm20。Holdout seeds1804/1805/1806 的 baseline、temporal selector、exact selector 聚合 mean return 均为 -21.25；temporal/exact selected 0、unsafe skips 0，invalid、mediator、mission-critical 仍为 0，traffic-control rate 为 0.2。每个 selector run 均记录 `action_type_filtered=304`、`no_matching_signature=76`。该指标说明 target-ranker 迁移为 no-op，不支持跨 train seed Go；后续应统计 signature coverage / action type eligibility，并引入 policy-conditioned target-ranker 特征。

2026-05-30 seed702 train-specific source 读法：如果要为 seed702 生成新的 target-ranker source，candidate source 本身必须至少是更优或可解释的 oracle。true-unseen seed1804 上，Hetero action_resp012 topk10 ep4 baseline mean return 为 -30.0，dynamic source mean return 为 -78.75；rank-gap 只有 14 rows，`candidate_target_in_topk_rate=0.0`，且全部是 `blue_agent_4 Analyse public_access_zone_subnet_user_host_0 -> admin_network_subnet_server_host_1`。该指标说明 seed702 dynamic source 不是可用 target oracle；不应继续生成 `target_ranker_rows.csv` 或进入 closed-loop selector。

2026-05-30 transfer coverage 读法：temporal-role-rank 从 seed703 ranker 迁移到 seed703 holdout seeds1804/1805/1806 时 selected rows 为 6/9/9，exact-target-temporal 为 6/6/3，三 run 均有 304/380 eligible rows；但迁移到 seed702 cross-checkpoint holdouts 时 temporal/exact 的 selected rows 全为 0，usable/unsafe signature matches 全为 0，eligible rows 只有 76/380，`action_type_filtered=304/380`。该指标确认 seed702 no-op 主要来自 action-type 与 target signature 覆盖断裂；当前 ranker 只能作为同 policy distribution 内的 evaluation-only selector 候选，不能作为跨 checkpoint、跨 train seed 或 actor 放权证据。

2026-05-30 signature transfer sweep 读法：seed703 holdouts 聚合每个 signature 都有 912/1140 eligible candidate slots。`role_rank` selected 152 但 unsafe skips 304，`rank_score_role` selected 60 但 unsafe skips 70，`temporal_action_role` selected 60 但源侧 unknown selected 20，`temporal_role_rank` selected 24、`exact_target_temporal` selected 15。Seed702 cross-checkpoint 聚合每个 signature 只有 228/1140 eligible rows，且全部 11 个 signatures selected 0、usable matches 0；`action_role` / `temporal_action_role` 只提供 unsafe-conflict evidence。该指标排除“只要放宽 signature 就能迁移”的解释。

2026-05-30 recent-history transfer sweep 读法：history-aware source 仍保持 oracle logged top-k coverage 168/168。源侧 `history_target` / `agent_history_target` selected 14 但各含 2 个 known harmful；`temporal_history_target` selected 20 但含 1 harmful 和 5 unknown；`role_rank_history` selected 52 但 unknown 21。seed703 holdouts 聚合中 history variants selected 19-146，说明 previous-step history 可增加同 distribution coverage；seed702 cross-checkpoint 聚合中 history 与非 history signatures 全部 selected 0、usable 0，说明 history 不能单独解决 policy/checkpoint action-target distribution shift。

2026-05-30 candidate-profile transfer sweep 读法：seed703 holdouts 每个 signature 有 7708 candidate rows、912 eligible slots，`temporal_role_rank` usable candidate rows 48、unsafe 3，`role_rank` usable 302、unsafe 304；seed702 cross-checkpoint 每个 signature 有 2052 candidate rows、228 eligible slots，但全部 signatures usable candidate rows 为 0。只有 `action_role` / `temporal_action_role` 命中 unsafe signatures。该指标说明 seed702 的 no-op 不是 selector 漏掉可用候选，而是当前 seed703 source 对 seed702 candidate profile 没有正向覆盖。

`scripts/analyze_target_ranker_feature_support.py` 会进一步把 source `target_ranker_rows.csv` 与 transfer candidate rows 对齐到 broader feature families，检查 hard signature 以外的 learned/backoff 特征是否有源侧 outcome support。该脚本不运行环境、不选择动作，只输出：

- `target_ranker_feature_source_summary.csv`：每个 feature family 的 source key 数、positive/unsafe rows、clean usable keys、mixed keys。
- `target_ranker_feature_support_rows.csv`：每个去重 candidate 在每个 feature family 下的 support state。
- `target_ranker_feature_support_summary.csv`：按 feature family / run 聚合 candidate rows 的 clean usable、mixed、unsafe、neutral-only 和 no-source 覆盖。
- `support_state=usable_positive_support`：source 中有 positive 且没有 unsafe 的 key；这只是 learner 候选证据，不等同于可部署 selector。
- `support_state=mixed_support`：同一 feature key 同时出现 positive 与 unsafe；只能说明特征太粗。
- `support_state=unsafe_support`：source 只有 unsafe evidence；部署时必须避开。
- `support_state=no_source_support`：目标 candidate profile 在 source 中没有对应 key。
- `feature_support_replacement_summary.csv`：将指定 feature family/support state 导出为 replay replacements 后的选择摘要；`reading=negative_control_only_coarse_score_support` 表示只有 `score_only` 这类无语义粗特征被选中。
- `single_intervention_summary.csv`：对这些 replacements 做逐 row 局部注入后的 applied/clean/helpful/harmful/neutral 与 return delta 汇总。
- `target_score_calibration_source_cv_summary.csv`：scorecard 在 source split 上的 selected、positive、unsafe、unknown 与 reading；`hold_selects_unverified_source_rows` 表示该 profile 会选择未验证 source rows。
- `target_score_calibration_transfer_summary.csv`：scorecard 在目标 candidate rows 上的 projection；`coarse_score_transfer_projection` 表示只有 coarse score profile 被选中，`unlabeled_transfer_projection` 表示目标侧无 outcome label，不能直接作为 Go。
- `target_score_calibration_replacement_rows.csv`：将 transfer selected rows 导出为 replay-compatible replacements；必须再用 `single_intervention_summary.csv` 检查局部 delta。
- `target_learned_ranker_source_cv_summary.csv`：offline logistic positive/unsafe ranker 的 source split selected、positive、unsafe、unknown 与 reading；只要出现 `no_go_selects_known_harmful`，该 preset 不能进入 transfer gate。
- `target_learned_ranker_transfer_summary.csv`：learned ranker 在 transfer candidate rows 上的 projection；目标侧仍无 label，必须通过 replay 或后续 closed-loop 验证。
- `target_learned_ranker_replacement_rows.csv`：learned ranker 选出的 replay-compatible replacements；当前只用于 single-intervention audit。

2026-05-30 feature-support 读法：seed703 holdouts 去重后 7708 candidate rows，`score_only` clean usable 112 但 mixed 331，`role_score` clean 70 但 mixed 111/unsafe 13，`action_role_score` clean 68 但 mixed 57/unsafe 13；seed702 cross-checkpoint 去重后 2052 candidate rows，除 `score_only` 外所有 semantic feature families clean usable 为 0，`score_only` 也只有 13 行 clean 且集中在 seed1806 的同一 rank/score 桶。该结果支持“需要 learned/policy-conditioned calibration”，不支持继续扩硬 signature 或进入 actor target head。

2026-05-30 `score_only` 负对照读法：将 seed702 唯一 13 条 clean `score_only` support 导出为 target replacements 后，single-intervention replay 为 applied 13/13、clean 13/13、helpful 0、harmful 0、neutral 13、mean return delta 0.0。该指标确认 `score_only` 不能作为 hard selector 或 actor target-head gate，只能作为后续 score calibration 的弱候选特征。

2026-05-30 target score calibration 读法：`score`、`action_score`、`role_score` 与 `policy_score` scorecards 在 source CV 中没有 unsafe hits，但仍会选择 unverified unknown rows；`policy_score` 尤其不合格，selected 51、positive 0、unknown 49。seed703 holdout transfer projection selected rows 为 98/60/78/153，只能读作 unlabeled projection；seed702 cross-checkpoint 中 `score` selected 13、`action_score` 0、`role_score` 0、`policy_score` 1，导出的 14 replacements 在 holdout1806 single-intervention replay 中 applied/clean 14/14、helpful 0、harmful 0、neutral 14、mean delta 0.0。该指标说明 score calibration 仍不能替代跨 checkpoint target-ranker，只能作为 learned ranker 的诊断输入。

2026-05-30 offline learned-ranker 读法：`score` 与 `action_score` source CV 没有 known harmful，但仍存在 unknown/no-positive recovery；`policy` source CV selected 24、positive 6、unsafe 1，`policy_history` selected 20、positive 6、unsafe 2，说明 policy/history features 会恢复部分正样本但也会选中 known harmful。seed703 holdout transfer projection selected 98/60/18/80；seed702 cross-checkpoint selected 13/0/4/3。过滤 seed702 holdout1806 后导出 18 replacements，single-intervention replay applied/clean 18/18、helpful 0、harmful 0、neutral 18、mean delta 0.0。因此 simple learned ranker 不是 Stage 4 Go，只是进一步证明当前 source/feature 设计不足。

## M13 Target Source Mining 指标

`scripts/analyze_target_source_candidates.py` 只读取既有 run 日志，用来判断某个 candidate run 能否成为 target-ranker source。它不运行环境、不改 action selection，也不接入 actor/mediator。

- `candidate_minus_baseline_return`：candidate mean return 减 baseline mean return；必须大于门槛才可能成为 source。
- `candidate_safety_clean`：candidate episode 中 invalid、mission-critical block、traffic conflict、preference/authority/mission preference violation 等 safety rate 是否全为 0。
- `eval_seed_match`：baseline 与 candidate 是否同 eval seed；默认不同 eval seed 只能做 diagnostic，不可判为 source。
- `same_action_target_drift_rows`：对齐 `(episode, step, agent)` 后，action type 相同、baseline/candidate target 都非空且不同的行数。
- `topk_target_drift_rows`：上述 target drift 中，candidate target 已在 baseline adjusted top-k 的行数。
- `usable_target_source_candidate`：同时满足 eval seed match、return 改善、safety clean、same-action target drift 非零和 top-k drift 非零时为 1。
- `reading`：pair 级判定，例如 `positive_target_source_candidate`、`return_not_improved`、`no_same_action_target_drift`、`target_drift_not_in_baseline_topk`、`candidate_safety_not_clean` 或 `eval_seed_mismatch_diagnostic_only`。

2026-05-30 seed702 source mining 读法：holdouts1804/1805/1806 组 33 pairs 中 usable 0/33，eval1802 补查 4 pairs 中 usable 0/4。same-eval temporal/exact replay target drift 0 且 return delta 0；dynamic/M8/M9 候选虽有大量 action/target drift，但 return 更差，或 safety 不干净。跨 eval seed pair 的 target drift/top-k drift 只说明不同 state distribution 下存在差异，不可当作 target source。

### M13 Actor/Critic Drift 指标

`scripts/analyze_actor_critic_drift.py` 只读取 checkpoint 参数，用于判断 critic-side Hetero 训练是否也显著移动 actor-path 参数。它不运行环境、不选择动作、不更新模型。

- `group`：参数分组，包括 `actor_heads`、`shared_actor_encoder`、`critic_head` 和 `critic_graph_encoder`。
- `relative_l2_delta`：候选参数相对 reference 参数的 L2 差异比例；pairwise 比较用于 dynamic vs Hetero，initial 比较用于 provenance 检查。
- `changed_tensors`：该组中 max abs delta 大于阈值的 tensor 数。
- `reference_only_tensors` / `candidate_only_tensors`：只存在于其中一个 checkpoint 的 tensor 数，常用于识别 Hetero-only critic graph encoder。
- `reading`：组级读法，例如 `small_actor_path_divergence`、`large_actor_path_divergence` 或 `hetero_only_critic_graph`。

2026-05-30 actor/critic drift 读法：seed703 init-fix 的 Hetero-vs-dynamic actor drift 很小，actor_heads relative L2 delta 为 0.022、shared_actor_encoder 为 0.036；critic_head 为 0.025，critic_graph_encoder 是 Hetero-only。seed702 old Hetero confirm 相对 dynamic/initial 的 actor-path drift 异常大，actor_heads 为 1.424、shared_actor_encoder 为 1.131。该指标说明 seed703 当前 gap 不能简单归因于“大规模 actor 参数漂移”，同时提示 seed702 old confirm provenance 不够干净；下一步应补 clean checkpoint provenance 或做 frozen/lower-policy-loss 小门。

### M13 Policy-candidate Replacement 指标

`scripts/build_policy_candidate_replacements.py` 从既有 `action_selection.jsonl` 中读取当前 policy 的 candidate slate，不运行环境、不比较外部 oracle。它用于判断当前 policy top-k 里是否已有可用的同 action-type target 替换。

- `top_actions_field`：候选来源字段，当前使用 `adjusted_top_actions`，表示已选 intent/action 分支内的排序后候选。
- `candidate_rank_max`：只导出 rank 不超过该值的候选；当前 gate 使用 5。
- `max_candidates_per_slot`：每个 `(episode, step, agent, baseline_action)` 最多导出几个同 action-type、不同 target 的候选；当前 gate 使用 1，优先最接近 baseline 的 alternative target。
- `candidate_minus_baseline_adjusted_score`：候选 adjusted score 减 baseline selected adjusted score；越接近 0 表示 policy 自身越接近选择该 target。
- `policy_candidate_replacement_rows.csv`：可直接传给 single-intervention replay 的 replacement rows。
- `single_intervention_summary.csv`：实际 outcome 标签，重点看 helpful/harmful/neutral、clean_rows、fallback_after_target_rows 与 safety rates。

2026-05-30 policy-candidate replay 读法：seed702 true-unseen holdouts1804/1805/1806 各导出 76 个 `Analyse/DeployDecoy` 同 action-type target replacements，合计 single-intervention replay 228 rows。所有 rows 都 applied/clean，fallback_after_target 0，invalid/preference violation 最大值 0；helpful 0、harmful 14、neutral 214。harmful 全部是 `DeployDecoy office_network_subnet_server_host_2 -> office_network_subnet_server_host_1`，`Analyse` replacements 全 neutral。该指标说明当前 policy-near target alternatives 不是 seed702 正向 source，不能作为 hard selector 或 actor target-head gate。

`scripts/analyze_policy_candidate_outcomes.py` 将 policy-candidate replacement rows 与 single-intervention replay rows 按 `row_id` join，用于生成 outcome-labeled rows、profile summary 和 replay-compatible positive profile rows。

- `policy_candidate_outcome_rows.csv`：每个 replacement 的 candidate rank、score delta、target role transition、single-intervention label、return delta 和 safety rates。
- `policy_candidate_outcome_summary.csv`：按 overall、candidate action type、target role transition、candidate rank bucket、score delta bucket、same-target-subnet 和 exact transition 分组。
- `policy_candidate_helpful_replacement_rows.csv`：仅 actual helpful rows，适合做 source-label but not deployment。
- `policy_candidate_clean_positive_profile_replacement_rows.csv`：exact transition 分组内有 helpful、无 harmful、且全 clean 的 profile rows，包括 helpful 与 neutral rows。
- `reading=clean_positive_profile`：该 profile 可进入下一轮 validation；仍不是 actor 放权条件。
- `reading=mixed_helpful_harmful_profile`：同一分组存在 positive 与 unsafe outcome，不能直接作为 selector。

2026-05-30 top10 全候选读法：将 seed702 policy-candidate 扩到 rank≤10 全部同 action-type target 后，holdouts1804/1805/1806 合计 2052/2052 applied+clean、helpful 2、harmful 152、neutral 1898，overall mean delta -1.591。唯一 clean-positive exact transition 是 `DeployDecoy office_network_subnet_server_host_1 -> DeployDecoy office_network_subnet_user_host_4`：10 rows 中 helpful 2、harmful 0、neutral 8，mean delta +8.0；profile batch replay 在 holdout1804/1805 各 applied 5、mean delta +10.0、min delta 0、safety 0。该指标提供 seed702 内部稀疏 positive source candidate，但全池仍 harmful-dominated，Stage 6 继续禁止。

`scripts/analyze_policy_candidate_profile_generalization.py` 进一步输出 `policy_candidate_profile_generalization_family_summary.csv`，用于检查 exact profile 能否放宽为 broader family。`source_rejected_harmful_profiles` 非 0 表示该 family 在 source 侧已经混入 harmful evidence；`target_harmful_rows` 非 0 表示即使 source clean，target validation 也不安全；`no_target_profile_coverage` 表示 source profile 不能覆盖目标候选 slate。当前三组 leave-target 结果只支持 exact transition 的 1804/1805 窄覆盖，broader family 不能作为 deployment gate。

2026-05-30 active action-switch 读法：`scripts/build_policy_candidate_replacements.py` 在显式设置 `--top-actions-field candidate_top_actions --baseline-action-types Monitor Stabilize Sleep --allow-action-type-change --include-no-target-baseline` 时，会从全局 candidate slate 中导出 no-target baseline 到 host-level action 的替换；默认同 action-type target replay 不变。

- `baseline_action_types`：只允许指定 baseline action type 作为 source slot，当前用于检查 `Monitor/Stabilize/Sleep`。
- `allow_action_type_change`：候选 action type 可以不同于 baseline action type；输出中 `allow_action_type_change=1` 表示这是 active action-switch row。
- `require_baseline_target=False`：允许 baseline action 无 target；当前由 `--include-no-target-baseline` 打开。
- `candidate_target_action_types` / `selected_target_action_types`：summary 中的候选目标 action type 分布，用来区分 baseline action type 与 candidate action type。
- `ranker_signature=SOURCE:BASELINE_TYPE->CANDIDATE_TYPE`：用于后续 profile/outcome join 时区分 same-action target replay 与 action-switch replay。

本轮 seed702 active action-switch 合计 120/120 applied+clean、helpful 12、harmful 75、neutral 33。`Restore` 候选 57/57 harmful，说明从 no-target Monitor/Stabilize/Sleep 主动切 Restore 是明确负证据；`DeployDecoy` 候选同时有 helpful/harmful/neutral，必须进一步条件化到 state/context，不能只按 action type 或 host role 放权。source 1805 的唯一 clean-positive transition 到 1804 无覆盖、到 1806 全 neutral，因此该指标只能说明“存在局部 active positive”，不能作为 runtime gate 或 Stage 6 actor head 的 Go 条件。

`scripts/analyze_policy_action_candidate_context.py` 将 active action-switch outcome rows 与 baseline `action_selection.jsonl` join，用于把 outcome label 条件化到当时的 policy context。它不运行环境、不训练模型、不接入 actor/mediator。

- `candidate_in_policy_slate_rate`：candidate 是否能在指定 top action field 中被找回；若为 0，说明 replacement row 与 baseline slate 不一致。
- `candidate_top_policy_action_rate`：candidate 是否是该 slot 的 top policy candidate；只能说明 policy score 偏好，不能说明 outcome 正向。
- `candidate_score_bucket` / `candidate_gap_to_top_bucket`：candidate 原始 score 与相对 top candidate gap 的分桶。
- `intent_margin_bucket` / `intent_prob_gap_bucket` / `intent_entropy_bucket`：baseline 当时 intent 决策的确定性分桶。
- `intent_tiebreak_reason`：baseline intent 是否由 argmax、responsibility 或 action-responsibility 等规则决定。
- `relation_context_active_rows`：baseline log 的 `relation_context_snapshot` 是否有非零字段。旧 active action-switch baseline 是 dynamic actor / policy slate，因此该值为 0，不代表 Hetero relation 本身无效；后续 context-only rerun 用 `relation_intent_gate_coef=0.0` + `relation_intent_gate_graph_mode=hetero_entity_v2` 在不改变 actor 行为的情况下把该值提升到 120/120。
- `context_host_alert_bucket`、`context_policy_blocked_bucket`、`context_mission_priority_bucket`、`context_responsible_priority_bucket`、`context_traffic_blocked_bucket` 等字段：从 `relation_context_snapshot` 展开的 coarse relation-state buckets，用于检查非零 Hetero context 是否能解释 active action-switch outcome。
- `relation_state_context` / `candidate_relation_context` / `agent_relation_context`：context analyzer 的新增 summary group。它们只能作为离线 label 诊断；同一 group 出现 helpful 与 harmful 时，不能作为 learned gate 或 runtime selector。
- `policy_action_candidate_context_profile_search.csv`：state-conditioned profile search 输出。每行是一个 policy/temporal/target/intent/relation-context 字段组合 profile 的 outcome summary，并记录 `unique_transition_count`、`unique_candidate_target_count`、`helpful_run_label_count`、`helpful_run_labels`、`state_conditioned_gate_candidate` 和 `gate_verdict`。
- `state_conditioned_gate_candidate`：严格候选标记，要求 profile clean、helpful、harmful=0、跨至少 2 个 run label、helpful rows 跨足够的 run labels、包含 relation/entity state-context 字段、不包含 exact `transition` 字段，并覆盖至少 2 个 distinct transitions/targets。这个字段用于避免把 exact transition 的 relation-context alias，或“单个 positive holdout + 其他 holdout neutral/silent”的 profile，误判为真正 state gate。
- `reading=cross_holdout_clean_positive_profile`：该 context slice 至少覆盖两个 run label，且 helpful>0、harmful=0、全部 clean；仍只是 source-label clue，不是 deployment gate。
- `reading=mixed_helpful_harmful_profile`：同一 context slice 同时出现 helpful 与 harmful，不能直接作为 selector。

2026-05-30 active action-switch context 读法：seed702 holdouts1804/1805/1806 合计 120 rows 全部成功 join，candidate_in_policy_slate_rate 1.0，candidate_top_policy_action_rate 0.55，relation_context_active_rows 0。唯一 cross-holdout clean-positive slice 是 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`，6 rows 中 helpful 2、harmful 0、neutral 4、mean delta +1.667；但更粗的 action type、subnet、agent-action-step、score/rank 和 intent-context profile 均 mixed 或 harmful。因此它只能作为后续 source-label / relation-state context 采样线索，不能作为 learned replacement-cost gate、runtime selector 或 Stage 6 actor action head。

2026-05-30 非零 Hetero context rerun 读法：holdouts1804/1805/1806 的 context-only baseline returns 与原 baseline 完全一致，selected intent/final action changed rows 均为 0，但每行 `relation_context_snapshot` 有 7-14 个非零 key。重新跑 context audit 后，rows 120、clean rows 120、relation_context_active_rows 120、candidate_top_policy_action_rate 0.55，overall 仍为 helpful 12、harmful 75、neutral 33、mean delta -3.583。主要 relation-state context 仍不能分离 outcome，例如 `host_alert_0|responsible_priority_0_50_to_0_90|policy_blocked_lt_0_25|traffic_blocked_0` 为 46 rows、helpful 5、harmful 32；`DeployDecoy|restricted_zone_b_subnet|responsible_priority_0_50_to_0_90|traffic_blocked_0` 为 45 rows、helpful 10、harmful 17。因此当前负结论不是因为 context 缺失，而是 coarse relation-state bucket 本身还不足以作为 Stage 5/6 gate。

2026-05-30 state-conditioned profile-search 读法：在同一 120 行上搜索 46,972 个组合 profile 后，`state_conditioned_gate_candidate=1` 的 rows 为 0。报告中的 exact clean-positive 仍是 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`，6 rows、2 helpful、0 harmful、4 neutral、mean +1.667；但 broader `Monitor->DeployDecoy` 为 54 rows、12 helpful、18 harmful、24 neutral。结论是：当前 relation-context clean-positive profiles 都是 exact transition alias，不是可泛化 state gate。

2026-05-30 1804-1808 combined helpful-run-label gate 读法：合并 280 行 active source outcome 后，profile search 为 191,447 rows、state-conditioned gate candidates 0。`Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0` 的 helpful rows 来自 holdout1805/1808，但同一 transition 为 105 rows、18 helpful、38 harmful、49 neutral；`Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 仍 clean-ish 但 helpful 只来自 holdout1805。结论是跨 helpful holdout 的 broad profile 如果混入 harmful，仍必须 No-Go。

2026-05-30 policy/checkpoint-conditioned outcome label 读法：`scripts/analyze_policy_checkpoint_outcome_labels.py` 输出 `policy_checkpoint_profile_summary.csv` 与 `policy_checkpoint_gate_candidates.csv`。

- `source_policy_label`：输入 CSV 的 policy/checkpoint/source label，用于区分不同 checkpoint 或 source family。
- `helpful_policy_label_count` / `helpful_policy_labels`：同一 profile 的 helpful rows 覆盖了多少 source policy/checkpoint labels。
- `policy_checkpoint_gate_candidate`：严格 gate 标记，要求 profile clean、helpful、harmful=0、满足最小 rows/helpful rows、helpful run labels，并满足最小 helpful policy/checkpoint labels。
- `rejection_reasons`：profile 未通过 gate 的原因，如 `harmful_rows`、`insufficient_helpful_policy_labels`、`insufficient_helpful_run_labels`。

本轮 active-only 审计为 280 rows、34 profiles、gate candidates 0；active+top10 两个 source labels 为 2332 rows、126 profiles、gate candidates 0。Positive/no-harm profiles 仍是 source-local exact clue：top10 exact `DeployDecoy office_network_subnet_server_host_1->DeployDecoy office_network_subnet_user_host_4` 只由 top10 source 支持，active exact `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 只由 active source 支持且 helpful run label 不足。该指标当前只用于离线 No-Go 判定，不是 runtime selector 指标。

2026-05-30 critic value calibration 读法：`scripts/analyze_critic_value_calibration.py` 输出 `critic_value_calibration_summary.csv` 与 `critic_value_calibration_candidates.csv`。

- `reference`：用于对照的 candidate value head，如 `dynamic` 或 `dynamic_norm`。
- `return_target_bucket`：reward-to-go target 分桶，包含 `target_zero`、`target_neg_lt_1`、`target_neg_1_to_5`、`target_neg_ge_5` 等。
- `mae_improvement` / `rmse_improvement`：reference error 减去 candidate error，正数表示 candidate 更好。
- `candidate_better_abs_rate`：candidate per-sample absolute error 小于 reference 的比例。
- `calibration_slice_candidate`：strict calibration gate，要求 rows、RMSE/MAE improvement、better rate 达标；当使用 `--require-nonzero-target` 时，还要求该 slice 全部为 nonzero return target。
- `reading=mae_only_improvement` 或 `candidate_better_but_below_gate`：说明存在局部误差改善，但未通过严格 gate，不能作为 critic objective Go。

本轮 old no-aux/aux value logs 为 4560 expanded rows、255 summary rows、calibration candidates 0；advnorm logs 为 2280 rows、78 summary rows、calibration candidates 0。Top improvements 主要来自 zero-return slices，例如 advnorm 的 agent4 zero-target slice MAE/RMSE improvement 约 0.47；strict nonzero-target gate 下没有可用 slice。

2026-05-30 temporal-return critic aux target 读法：`--critic-risk-aux-target-mode=temporal_return_risk` 只改变 critic auxiliary target，不改变 actor/mediator。三个 target 维度为：

- `future_return_risk`：`clip(-(reward_to_go - reward) / return_scale, 0, 1)`，表示扣除当前 reward 后的未来负回报风险。
- `immediate_reward_risk`：`clip(-reward / return_scale, 0, 1)`，表示当前步负 reward 风险。
- `nonzero_negative_return_flag`：当 reward-to-go 小于 0 时为 1，否则为 0，用于显式区分 nonzero negative target。

本轮 smoke 中 actor path drift 为 0、eval safety 为 0，说明 target mode 工程链路安全；但 10-update pilot default/mission/unseen return 为 -55.0/-55.0/-45.0，明显弱于 return-risk 和 no-aux 口径。因此该指标只能作为 aux-target 消融，不是 Stage 5/6 Go 条件。

2026-05-30 起，training `metrics.csv` 会记录 critic aux target distribution：

- `critic_risk_aux_target_count`：本次 update 中参与 aux loss 的 target row 数。
- `critic_risk_aux_target_<name>_mean` / `_std`：对应 target 维度的 batch 均值与标准差。
- `critic_risk_aux_target_<name>_active_rate`：对应 target 维度大于 `1e-6` 的比例。
- `<name>` 随 target mode 改变，例如 `metadata` 为 `mission_risk/traffic_risk/responsibility_signal`，`return_risk` 为 `return_risk/immediate_risk/traffic_metadata`，`temporal_return_risk` 为 `future_return_risk/immediate_risk/nonzero_return_flag`。

`m13_stage4_critic_aux_target_stats_smoke_seed702` 的读法：20 个 temporal targets 中 `future_return_risk_active_rate=0.95`、`immediate_risk_active_rate=0.75`、`nonzero_return_flag_active_rate=1.0`。这说明该短 rollout 下 nonzero flag 完全为正类；后续不能把该维度当作已经具备精细 nonzero-risk 区分能力的证据。

2026-05-30 simple aux target distribution audit 读法：

| target mode | aux loss | 主要 target 分布 | 判定 |
| --- | ---: | --- | --- |
| `metadata` | 0.0450 | mission / traffic / responsibility active rate 均 1.0 | dense metadata，不是 outcome-risk target |
| `return_risk` | 0.0958 | return risk active 1.0；immediate risk active 0.75；traffic metadata active 1.0 | return 维全正，信息量有限 |
| `metadata_return_risk` | 0.0377 | mission / traffic / return active rate 均 1.0 | loss 低但三维全 active，不能作为 Go |
| `temporal_return_risk` | 0.2134 | future/immediate/nonzero active 0.95/0.75/1.0；nonzero std 0 | nonzero flag 无区分度 |

读法边界：这些 active-rate 来自同一 seed702、1-update、4 rollout steps 的 frozen actor smoke，只用于 target 体检；不能作为大规模分布结论。但它足以阻止继续盲扫 simple aux target family。

2026-05-30 entity-state context 读法：`scripts/evaluate.py` 的 `action_selection.jsonl` 现在可写出 `entity_state_snapshot`，`scripts/analyze_policy_action_candidate_context.py` 会把它展开为离线 context-label 字段。

- `entity_state_active`：当前 log row 是否包含 entity snapshot；旧日志应为 0。
- `entity_mission_phase_bucket` / `entity_preference_mission_phase_bucket` / `entity_original_mission_phase_bucket`：agent observation 中的 mission phase、preference 使用的 mission phase，以及 shifted preference 的 original phase 分桶。
- `entity_message_bucket` / `entity_message_active_bucket`：message bits 总和与 active count 分桶，用于后续检查 agent communication state 是否解释 active switch。
- `entity_responsible_subnet_count_bucket`、`entity_responsible_priority_bucket`、`entity_responsible_high_priority_bucket`：agent responsibility 范围与 mission priority 摘要。
- `entity_responsible_host_alert_bucket`：responsible subnets 内 host alert load。
- `entity_responsible_blocked_traffic_count` / `entity_responsible_intended_allowed_blocked_traffic_count`：与 responsibility 相关的 blocked traffic 计数。
- `candidate_target_responsible_bucket`：candidate target subnet 是否在 agent responsible subnet 内；当 `entity_state_snapshot` 缺失时必须为 `candidate_responsible_missing`。
- `candidate_target_priority_bucket`：candidate target subnet 的 mission priority 分桶；snapshot 缺失或 target 无 subnet 时为 missing。
- `contains_entity_context_field` / `contains_state_context_field`：profile search 中用于区分 entity-derived state context 与 relation-context 的字段覆盖；`state_conditioned_gate_candidate` 现在允许 relation 或 entity state context，但仍要求 clean、helpful、harmful=0、跨至少 2 个 run label、避开 exact `transition` 字段并覆盖多个 transition/target。

本轮 smoke 只验证 logging/analyzer 链路：20/20 action rows 写出 snapshot，旧 120 行 context audit 兼容重跑时 entity 字段为 missing，overall outcome 仍为 helpful 12、harmful 75、neutral 33、mean delta -3.583。该指标尚未构成 Go 条件。
