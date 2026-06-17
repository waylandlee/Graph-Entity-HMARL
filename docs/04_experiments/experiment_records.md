## 2026-06-17 06:55 Asia/Shanghai - M8-S4 C4 low-intervention factorized selector/controller gate

- Type: offline diagnostic / evaluation-only low-intervention selector / C4 Go-No-Go gate.
- Status: completed; C4 small matrix No-Go. The configured gate rejected 5-seed confirmation because no low-intervention factorized selector beat the score threshold while preserving the planned intervention limits.
- Commands: `python3 scripts/analyze_m8_s4_c4_intervention_profiles.py ... --out-dir runs/m8_s4_c4_intervention_profile_source`; `python3 -m py_compile scripts/evaluate.py`; `python3 -m py_compile scripts/run_m8_s4_eval_matrix.py`; `/home/waylandlee/miniconda3/bin/conda run -n cc4 env PYTHONPATH=src:. python scripts/run_m8_s4_eval_matrix.py --config configs/m8_s4_c4_low_intervention_selector_small.json --dry-run`; `/home/waylandlee/miniconda3/bin/conda run -n cc4 env PYTHONPATH=src:. python scripts/run_m8_s4_eval_matrix.py --config configs/m8_s4_c4_low_intervention_selector_small.json --overwrite`; `/home/waylandlee/miniconda3/bin/conda run -n cc4 env PYTHONPATH=src:. python scripts/aggregate_results.py --runs-dir runs --tag m8_s4_c4_low_intervention_selector_small --output-dir runs/m8_s4_c4_low_intervention_selector_small_aggregate`; `scripts/analyze_m8_s4_action_factorization.py --run-glob "c4=runs/m8_s4_c4_low_intervention_selector_small_eval_*" --out-dir runs/m8_s4_c4_low_intervention_selector_small_action_factorization`; `scripts/analyze_m8_s4_c4_intervention_profiles.py --run-glob "c4=runs/m8_s4_c4_low_intervention_selector_small_eval_*" --out-dir runs/m8_s4_c4_low_intervention_selector_small_profile`.
- Config: `configs/m8_s4_c4_low_intervention_selector_small.json`; 4 variants x 3 scenarios x `1 episode x 500 steps`; train seed `702`; eval seed group `1706`, unseen eval seed `1806`; M8 seed702 dynamic Graph-HMARL checkpoint; `history_soft`, personalized heads, responsibility intent selection margin `0.07`, `action_selection_topk=5`, mediator `rule`, hybrid proposal `off`.
- Method: C4 extends the Stage 2 factorized selector into state/timing-conditioned evaluation-only controllers: `c4_rank_margin`, `c4_restore_timing`, and `c4_hybrid_mimic`. Gates include candidate rank, score delta, candidate target role, action-type transition, per-target Remove/Restore cooldown, Restore-after-Remove timing window, and max substitutions per step. It remains default-off and does not use rule proposals, KEEP traces/weights, hidden state, future red action, or reward/evaluator changes.
- Scenarios: `default_eval`, `mission_preference_shift`, `unseen_seed_eval`.
- Seeds: train seed `702`; eval seeds `1706/1806`.
- Duration: C4 small matrix wall time about `228s`; aggregation/profile diagnostics completed successfully.
- Key metrics: baseline `s4_c4_f0_original_rule_top5` mean score `-6612.3`, selector `0.000`, final RR `0.200`, Restore `0.000`; `c4_rank_margin` mean `-7542.0`, selector `0.054`, final RR `0.254`, Restore `0.030`; `c4_restore_timing` mean `-6612.3`, selector `0.000`, final RR `0.200`, Restore `0.000`; `c4_hybrid_mimic` mean `-7429.7`, selector `0.110`, final RR `0.301`, Restore `0.052`; all invalid/critical block `0.000/0.000`.
- Gate: threshold required score mean `> -6129.7`, selector `<0.35`, final RR `<=0.45`, Restore `<=0.15`, invalid/critical `0.000/0.000`. All C4 variants failed on score; therefore Stage D executed as No-Go and no 5-seed confirm was launched.
- Diagnostic notes: `restore_timing` had zero substitutions because the recent-Remove prerequisite rarely matched candidate Restore rows. `rank_margin` selected 407/7485 rows and `hybrid_mimic` selected 820/7485 rows, but the added low-rate substitutions did not improve return. Dominant selected transitions were `AllowTrafficZone->Restore`, `Monitor/Sleep/DeployDecoy->Remove`, `Analyse->Restore`, and some `Remove->Restore`.
- Artifacts: `scripts/analyze_m8_s4_c4_intervention_profiles.py`; `configs/m8_s4_c4_low_intervention_selector_small.json`; `runs/m8_s4_c4_intervention_profile_source/`; `runs/m8_s4_c4_low_intervention_selector_small_aggregate/`; `runs/m8_s4_c4_low_intervention_selector_small_action_factorization/`; `runs/m8_s4_c4_low_intervention_selector_small_profile/`; updated `scripts/evaluate.py` and `scripts/run_m8_s4_eval_matrix.py`.
- Docs updated: `experiment_records.md`, `results_summary.md`, `ablation_plan.md`, `decision_log.md`, `task_board.md`, `module_specs.md`, `testing_plan.md`.
- Notes: C4 confirms the current candidate-slate signal is not enough for a paper-ready learned selector. Low-rate, state/timing gates are safer and more interpretable than naive candidate-first selection, but current gates either no-op or hurt return. The paper-usable S4 mainline remains S4-C1/C3 disclosed fair rule-proposal hybrid/controller, with override rate reported.
- Next step: do not run C4 5-seed confirm under this configuration. If continuing factorized action work, move to train-time `action_type + target_entity` heads or collect state-conditioned positive/negative intervention labels before another closed-loop selector gate.

## 2026-06-17 06:14 Asia/Shanghai - M8-S4 action factorization Stage 1-3 and factorized selector matrix

- Type: offline diagnostic / evaluation-only selector prototype / ablation.
- Status: completed. Stage 1 action type + target entity diagnostic refreshed; Stage 2 implemented a default-off factorized selector prototype; Stage 3 ran and aggregated a small confirmation matrix.
- Commands: `python3 -m py_compile scripts/evaluate.py`; `python3 -m py_compile scripts/run_m8_s4_eval_matrix.py`; `python3 -m py_compile scripts/analyze_m8_s4_action_factorization.py`; `python3 scripts/analyze_m8_s4_action_factorization.py ... --out-dir runs/m8_s4_action_factorization_stage1`; `/home/waylandlee/miniconda3/bin/conda run -n cc4 env PYTHONPATH=src:. python scripts/run_m8_s4_eval_matrix.py --config configs/m8_s4_factorized_selector_stage3_small.json --overwrite`; `scripts/aggregate_results.py --runs-dir runs --tag m8_s4_factorized_selector_stage3_small`; `scripts/analyze_m8_s4_action_factorization.py --run-glob "stage3=runs/m8_s4_factorized_selector_stage3_small_eval_*" --out-dir runs/m8_s4_factorized_selector_stage3_small_action_factorization`.
- Config: `configs/m8_s4_factorized_selector_stage3_small.json`; 4 variants x 3 scenarios x `1 episode x 500 steps`; train seed `702`; eval seed group `1706`, unseen eval seed `1806`; M8 seed702 dynamic Graph-HMARL checkpoint; `history_soft`, personalized heads, responsibility intent selection margin `0.07`, `action_selection_topk=5`, mediator `rule`, hybrid proposal `off`.
- Method: Stage 1 treats every action as `action_type + target_entity` and compares pre-intervention selected action, final action, candidate slate and hybrid override. Stage 2 adds `--factorized-selector-mode candidate_rr_first`, which chooses the first allowed candidate from the policy candidate slate by explicit action-type filters; it is evaluation-only, default off, and does not use KEEP traces/weights, hidden state, future red action, rule proposal, or reward/evaluator changes.
- Scenarios: `default_eval`, `mission_preference_shift`, `unseen_seed_eval`.
- Seeds: train seed `702`; eval seeds `1706/1806`.
- Duration: matrix wall time about `220s`; diagnostic/aggregation runtime not separately recorded.
- Key metrics: refreshed Stage 1 confirms original M8 selected RR `0.200`, C3 pre-hybrid selected RR `0.200`, C3 final RR `0.331`, C3 Restore `0.084`, C3 hybrid override `0.152`. Stage 3 baseline mean score `-6612.3`, selected/final RR `0.200/0.200`, Restore `0.000`; `f1 rr_nonrr` mean `-8034.7`, selector `0.790`, final RR `0.990`, Restore `0.416`; `f2 rr_all` mean `-6129.7`, selector `0.924`, final RR `0.990`, Restore `0.549`; `f3 restore_nonrr` mean `-8193.3`, selector `0.422`, final RR `0.622`, Restore `0.422`; all Stage 3 variants keep invalid/critical block `0.000/0.000`.
- Artifacts: `runs/m8_s4_action_factorization_stage1/`; `configs/m8_s4_factorized_selector_stage3_small.json`; `runs/m8_s4_factorized_selector_stage3_small_aggregate/`; `runs/m8_s4_factorized_selector_stage3_small_action_factorization/`; updated `scripts/evaluate.py`, `scripts/run_m8_s4_eval_matrix.py`, `scripts/analyze_m8_s4_action_factorization.py`.
- Docs updated: `experiment_records.md`, `results_summary.md`, `ablation_plan.md`, `decision_log.md`, `task_board.md`, `module_specs.md`, `testing_plan.md`.
- Notes: the candidate slate often contains RR candidates, but naive candidate-first factorization either over-intervenes or harms robustness. The best small selector (`rr_all`) slightly improves the 3-scenario mean over the one-episode baseline but uses `92.4%` substitutions and remains far weaker than S4-C1/C3 fair hybrid/controller. This supports the paper claim that action factorization is a useful diagnosis and future architecture direction, while the current paper-usable mainline remains the disclosed low-rate fair controller.
- Next step: do not scale naive candidate RR-first selector as the main result. Use the evidence to design lower-intervention, state-conditioned learned gating or a train-time factorized action head, with override/intervention rate and safety reported explicitly.

## 2026-06-08 11:19 Asia/Shanghai - M8-S4 S4-C3 rule_always_rm official-style default 100x500

- Type: evaluation / official-style larger confirmation / fair KEEP-chasing hybrid diagnostic
- Status: completed after resuming a stopped WSL process; confirms the S4-C1 fair hybrid/controller signal at official-style default-eval scale, but still not KEEP-level and not a pure learned-policy claim.
- Commands: resumed the stopped S4-C3 `evaluate.py` process with `SIGCONT`; completed `m8_s4_c3_rule_always_official_style_default_100x500_eval_s4_c3_rule_always_rm_official_default_100x500_default_eval_train_seed702_eval_seed5001`; then ran `scripts/aggregate_results.py --runs-dir runs --tag m8_s4_c3_rule_always_official_style_default_100x500` and `scripts/analyze_m8_s4_hybrid_sweep.py --runs-dir runs --aggregate-dir runs/m8_s4_c3_rule_always_official_style_default_100x500_aggregate --tag m8_s4_c3_rule_always_official_style_default_100x500`.
- Config: `configs/m8_s4_c3_rule_always_official_style_default_100x500.json`; one variant `s4_c3_rule_always_rm_official_default_100x500`; `100 episodes x 500 steps`; default_eval only; train seed `702`; eval seed group `5001`; M8 seed702 graph_hmarl checkpoint; `history_soft`, dynamic graph, personalized heads, responsibility intent selection with margin `0.07`, `scenario4_rule` mediator, fair `RuleBaseline` proposal, override mode `restore_remove_always`, proposal action types `Remove,Restore`.
- Method: larger official-style default-eval confirmation of the S4-C1 best fair hybrid/controller. The policy still acts first, while the public-rule proposal may override to `Remove/Restore`; no KEEP weights/traces, hidden state, future red action, reward/evaluator changes, or held-out seed tuning are used.
- Scenarios: `default_eval` only.
- Seeds: train seed `702`; eval seed group / eval seed `5001`.
- Duration: active runtime not separately recorded; the original run was suspended after 95 episodes and completed after `SIGCONT`, finishing at `2026-06-08T11:16:24`.
- Key metrics: mean step score `-2321.03`; mean total/sum-agent return `-11605.15`; delta vs M8 S4-E1 `+4433.2`; delta vs previous S4-R1 hybrid `+2276.8`; delta vs S4-R1 pure rule `+689.2`; gap to KEEP strict `-2125.9`; hybrid override rate `0.152` (`37944/249500`); Restore/traffic-control `0.084/0.170`; invalid/critical block `0.000/0.000`; intent tiebreak rate `0.134`; agent intent collapse count `4.0`.
- Artifacts: `runs/m8_s4_c3_rule_always_official_style_default_100x500_eval_s4_c3_rule_always_rm_official_default_100x500_default_eval_train_seed702_eval_seed5001/`, `runs/m8_s4_c3_rule_always_official_style_default_100x500_aggregate/`, `runs/m8_s4_c3_rule_always_official_style_default_100x500_aggregate/m8_s4_c3_rule_always_official_style_default_100x500_s4_r1b_diagnostic_summary.md`, `runs/m8_s4_c3_rule_always_official_style_default_100x500_aggregate/m8_s4_c3_rule_always_official_style_default_100x500_s4_r1b_variant_summary.csv`.
- Docs updated: `experiment_records.md`, `results_summary.md`, `m8_s4_fair_keep_protocol.md`, `decision_log.md`, `task_board.md`.
- Notes: S4-C3 is stronger than S4-R1 pure rule and close to the S4-C1 confirmation scale, while preserving zero invalid/critical block. It remains a disclosed fair rule-proposal hybrid/controller with about `15.2%` override, and it is still far from KEEP strict `-195.1`.
- Next step: do not treat S4-C3 as pure-policy or KEEP-level evidence. If continuing S4, prefer either mission/unseen official-style confirmation for the same frozen variant, or a new reward-driver guided low-override design with explicit override-rate reporting.

## 2026-06-04 21:02 Asia/Shanghai - M8-S4 S4-C2 low-override selected-type fair hybrid sweep

- Type: evaluation / ablation / fair KEEP-chasing low-override diagnostic
- Status: completed; No-Go as a new best, but useful as override-performance tradeoff evidence.
- Commands: ran `PYTHONPATH=src:. python scripts/run_m8_s4_eval_matrix.py --config configs/m8_s4_c2_low_override_selected_type_sweep.json --overwrite` with 27/27 runs successful, then ran `scripts/aggregate_results.py` and `scripts/analyze_m8_s4_hybrid_sweep.py`.
- Config: `configs/m8_s4_c2_low_override_selected_type_sweep.json`; 9 variants x 3 scenarios x `1 episode x 500 steps`; M8 seed702 graph_hmarl checkpoint; `history_soft`, dynamic graph, responsibility intent selection, `scenario4_rule` mediator; fair `RuleBaseline` proposal; override mode `restore_remove_when_selected_type`.
- Method: replace S4-R1b `restore_remove_always` with selected-type gates over policy-selected action types such as `Sleep`, `Monitor`, `Analyse`, `AllowTrafficZone`, `DeployDecoy`, and `Remove`; only fair `Remove/Restore` proposals may override. No KEEP weights/traces, hidden state, future red action, or reward/evaluator changes are used.
- Scenarios: `default_eval`, `mission_preference_shift`, `unseen_seed_eval`.
- Seeds: train seed `702`; eval seed group `1706`; unseen seed `1806`.
- Duration: not separately recorded.
- Key metrics: best variant `s4_c2_sel_sma_allow_deploy_remove` overall `-2929.3`; delta vs M8 S4-E1 `+3824.9`; delta vs old S4-R1 hybrid `+1668.5`; delta vs S4-R1 pure rule `+80.9`; gap to KEEP strict `-2734.2`; default/mission/unseen `-3761.0/-3023.0/-2004.0`; override rate `0.133` (`997/7485`); Restore/traffic-control `0.074/0.171`; invalid/critical block `0.000/0.000`. Lowest-override variant `s4_c2_sel_sm` has override `0.045` but only reaches `-4243.0`.
- Artifacts: `runs/m8_s4_c2_low_override_selected_type_sweep_aggregate/`, `m8_s4_c2_low_override_selected_type_sweep_s4_r1b_diagnostic_summary.md`, and `m8_s4_c2_low_override_selected_type_sweep_s4_r1b_variant_summary.csv`.
- Docs updated: `experiment_records.md`, `results_summary.md`, `m8_s4_fair_keep_protocol.md`, `module_specs.md`, `testing_plan.md`, `decision_log.md`, `task_board.md`.
- Notes: S4-C2 does not beat S4-C1; current strongest evidence remains S4-C1 `rule_always_rm` multi-seed mean `-2175.0`. S4-C2 shows that lower override rate is cleaner but currently costs too much reward.
- Next step: move to S4-C3, either official-style larger confirmation for S4-C1 best or reward-driver guided low-override target/timing filters. Keep all claims limited to fair hybrid/controller evidence.

## 2026-06-04 14:06 Asia/Shanghai - M8-S4 S4-C1 rule_always_rm 5-seed strict-aligned confirmation

- 类型：evaluation / multi-seed confirmation / fair KEEP-chasing strict-aligned diagnostic
- 状态：已完成；结论 Confirmed reward-gap reduction（仍是 fair hybrid/controller，不是 KEEP-level 或 pure learned-policy claim）
- 命令：新增 `scripts/analyze_m8_s4_c1_confirmation.py` 与 `tests/test_analyze_m8_s4_c1_confirmation.py`，运行 `PYTHONPATH=src:. python -m pytest -q tests/test_analyze_m8_s4_c1_confirmation.py`，结果 `1 passed`；创建 `configs/m8_s4_c1_rule_always_5seed_confirm.json`；运行 `PYTHONPATH=src:. python scripts/run_m8_s4_eval_matrix.py --config configs/m8_s4_c1_rule_always_5seed_confirm.json --overwrite`，15/15 成功；随后运行 `scripts/aggregate_results.py`、`scripts/analyze_m8_s4_hybrid_sweep.py` 与 `scripts/analyze_m8_s4_c1_confirmation.py`。
- 配置：固定 S4-R1b best `rule_always_rm`，`5 eval_seed_groups=[1706,1716,1726,1736,1746] × 3 scenarios × 1 episode × 500 steps`；checkpoint 为 M8 seed702 graph_hmarl；`history_soft`、dynamic graph、responsibility intent selection、`scenario4_rule` mediator；hybrid proposal 为 fair `RuleBaseline`，override mode `restore_remove_always`，allowed proposal action types `Remove,Restore`。
- 方法：不再调 variant，只对已选 `rule_always_rm` 做多 seed 严格口径确认；使用 `action_selection.jsonl` 统计 override rate，使用 step mean reward score 与 KEEP/M8 strict-alignment 口径比较；不使用 KEEP weights/traces、hidden state、future red action 或 reward/evaluator 修改。
- 场景：`default_eval`、`mission_preference_shift`、`unseen_seed_eval`。
- Seed：train seed `702`；eval seed groups `1706/1716/1726/1736/1746`；unseen seed 为对应 group `+100`。
- 持续时间：约 `249s`。
- 关键指标：15-run score mean `-2175.0 ± 881.9`，95% CI `[-2621.3, -1728.7]`；相对 M8 S4-E1 `+4579.2`，相对 S4-R1b prior confirm `+255.2`，相对 S4-R1 pure rule `+835.2`，gap to KEEP strict `-1979.9`；override rate `0.155 ± 0.017`，95% CI `[0.146, 0.164]`；Restore/traffic-control rate `0.086/0.168`；override proposal Remove/Restore=`2582/3223`；invalid/critical block `0.000/0.000`。分场景 score mean：default `-2681.8`，mission `-2127.6`，unseen `-1715.6`。
- 产物：`configs/m8_s4_c1_rule_always_5seed_confirm.json`，`scripts/analyze_m8_s4_c1_confirmation.py`，`tests/test_analyze_m8_s4_c1_confirmation.py`，`runs/m8_s4_c1_rule_always_5seed_confirm_aggregate/`，`runs/m8_s4_c1_rule_always_5seed_confirm_aggregate/m8_s4_c1_rule_always_5seed_confirm_s4_c1_diagnostic_summary.md`。
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/04_experiments/m8_s4_fair_keep_protocol.md`，`docs/03_implementation/module_specs.md`，`docs/03_implementation/testing_plan.md`，`docs/00_project_management/decision_log.md`，`docs/00_project_management/task_board.md`。
- 备注：S4-C1 证明 `rule_always_rm` 在多 seed 下稳定缩小 reward gap 并保持 safety，但 `0.155` override rate 必须披露；该结果仍远弱于 KEEP `-195.1`，所以只能写成 fair hybrid/controller reward-gap reduction。
- 下一步：若继续追 KEEP，优先做 S4-C2 低 override-rate 近似变体或 official-style larger evaluation；论文中先把 S4-C1 固定为 strongest fair hybrid/controller evidence，不做纯 policy SOTA claim。

## 2026-06-04 13:54 Asia/Shanghai - M8-S4 S4-R1b rollout-time fair hybrid sweep and best-confirm

- 类型：evaluation / ablation / fair KEEP-chasing hybrid diagnostic
- 状态：已完成；结论 Go to S4-C1 confirmation（作为 fair rule-proposal hybrid，不作为纯 learned-policy claim）
- 命令：新增 `scripts/analyze_m8_s4_hybrid_sweep.py` 与 `tests/test_analyze_m8_s4_hybrid_sweep.py`，运行 `PYTHONPATH=src:. python -m pytest -q tests/test_analyze_m8_s4_hybrid_sweep.py`，结果 `2 passed`；扩展 `scripts/run_m8_s4_eval_matrix.py` 支持 variant-level rhythm hybrid 参数并新增 `tests/test_run_m8_s4_eval_matrix.py`，runner/analyzer 测试合计 `3 passed`；创建 `configs/m8_s4_r1b_hybrid_sweep_compact.json` 并运行 `PYTHONPATH=src:. python scripts/run_m8_s4_eval_matrix.py --config configs/m8_s4_r1b_hybrid_sweep_compact.json --overwrite`，21/21 成功，随后 aggregate + hybrid sweep analyzer；创建 `configs/m8_s4_r1b_rule_always_confirm.json` 并运行 best variant `2 x 500 x 3 scenarios` 确认矩阵，3/3 成功，随后 aggregate + analyzer。
- 配置：compact sweep 为 7 variants × 3 scenarios × 1 episode × 500 steps；确认矩阵为 `s4_r1b_rule_always_rm_confirm_2x500` × 3 scenarios × 2 episodes × 500 steps。所有运行使用 M8 seed702 checkpoint、`history_soft`、dynamic graph、responsibility intent selection、`scenario4_rule` mediator；hybrid proposal 只使用 fair `RuleBaseline` 或 `Scenario4RhythmBaseline`，无 KEEP weights/traces、hidden state、future red action 或 reward/evaluator 修改。
- 方法：S4-R1b 扫描 rule/rhythm proposal、idle-only/always override、allowed action types 与 rhythm maintenance；新增 analyzer 从 `action_selection.jsonl` 统计 `hybrid_override_rate`、override proposal type 与 selected→proposal pair，避免把 hybrid 接管误记为普通 mediator intervention。
- 场景：`default_eval`、`mission_preference_shift`、`unseen_seed_eval`。
- Seed：train seed `702`；eval seed group `1706`；unseen seed `1806`。
- 持续时间：compact sweep wall time `348s`；best confirm wall time `92s`。
- 关键指标：compact sweep best 为 `s4_r1b_rule_always_rm`，overall `-2929.3`，override rate `0.133`，invalid/critical `0.0/0.0`；2x500 confirm 后 `s4_r1b_rule_always_rm_confirm_2x500` overall `-2430.2`，相对 M8 S4-E1 `+4324.0`，相对旧 S4-R1 hybrid `+2167.6`，相对 S4-R1 pure rule `+580.0`，gap to KEEP strict `-2235.1`；default/mission/unseen 为 `-2702.0/-2513.0/-2075.5`；Restore/traffic-control rate `0.079/0.171`；hybrid override rate `0.143`（`2137/14970`）；override proposal types Remove/Restore=`952/1185`；invalid/mission-critical block 均为 `0.000`。
- 产物：`scripts/analyze_m8_s4_hybrid_sweep.py`，`tests/test_analyze_m8_s4_hybrid_sweep.py`，`tests/test_run_m8_s4_eval_matrix.py`，`configs/m8_s4_r1b_hybrid_sweep_compact.json`，`configs/m8_s4_r1b_rule_always_confirm.json`，`runs/m8_s4_r1b_hybrid_sweep_compact_aggregate/`，`runs/m8_s4_r1b_rule_always_confirm_aggregate/`。
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/04_experiments/m8_s4_fair_keep_protocol.md`，`docs/03_implementation/module_specs.md`，`docs/03_implementation/testing_plan.md`，`docs/00_project_management/decision_log.md`，`docs/00_project_management/task_board.md`。
- 备注：`restore_remove_always` 会覆盖 policy 的非 idle 动作，因此性能提升必须写成 disclosed fair rule-proposal hybrid / controller，不得写成 M8 policy 自主学会。该路线仍远弱于 KEEP `-195.1`，但已把 M8 gap 从 `-6754.2` 拉到约 `-2430.2`。
- 下一步：进入 S4-C1 confirmation：对 `rule_always_rm` 做更多 eval seeds / strict evaluator aligned confirmation，并报告 override-rate confidence；同时考虑设计更低 override-rate 的 paper-friendly variant。

## 2026-06-04 13:45 Asia/Shanghai - M8-S4 S4-T1b balanced rule-guided warm-start gate

- 类型：training / evaluation / fair KEEP-chasing diagnostic
- 状态：已完成；结论 No-Go（balanced class-weighted BC 改善 intent entropy，但没有改善 closed-loop Restore/return）
- 命令：新增 `--balance-profile recover_restore`、`--action-type-loss-weights`、`--intent-loss-weights`；运行 `PYTHONPATH=src:. python -m pytest -q tests/test_train_m8_s4_rule_guided_warmstart.py`，结果 `4 passed`；运行 `m8_s4_t1b_balanced_warmstart_smoke_1x50_seed2301` 与 `m8_s4_t1b_balanced_warmstart_smoke_eval_1x50_seed1907`；运行 `m8_s4_t1b_balanced_warmstart_gate_1x500_seed2302`；创建 `configs/m8_s4_t1b_balanced_warmstart_eval_matrix.json` 并运行 `PYTHONPATH=src:. python scripts/run_m8_s4_eval_matrix.py --config configs/m8_s4_t1b_balanced_warmstart_eval_matrix.json --overwrite`，3/3 成功；随后运行 `scripts/aggregate_results.py` 并生成 S4-T1b compact/diagnostic summary。
- 配置：balanced profile `recover_restore`，action weights `Monitor/Sleep=0.25`、`Remove/Restore=4.0`、traffic actions `2.0`，intent weights `Stabilize=0.25`、`Recover=3.0`、`ControlTraffic=2.0`；评估三场景 default/mission/unseen，`2 x 500`，mediator `scenario4_rule`，无 topology mask/hybrid override。
- 方法：保持 fair `RuleBaseline + Scenario4RuleMediator` teacher 不变，只改变 supervised warm-start 的透明类别权重，以测试 S4-T1 No-Go 是否主要来自 action/intent class imbalance。
- 场景：训练 rollout 使用 Scenario4 default；评估为 `default_eval`、`mission_preference_shift`、`unseen_seed_eval`。
- Seed：smoke train/eval `2301/1907`；gate train seed `2302`；eval seed `1706`，unseen eval seed `1806`；base M8 checkpoint train seed `702`。
- 持续时间：gate train 约 `24s`；eval matrix 约 `94s`。
- 关键指标：gate teacher rollout step-score `-2021.0`、Restore rate `0.0922`、mean/latest supervised loss `3.9352/0.5881`；balanced eval overall `-6576.0`，相对 M8 S4-E1 `+178.2`、相对 S4-T1 naive `+0.0`；default/mission/unseen 为 `-6698.5/-6698.5/-6331.0`；Restore/traffic-control rate 仍为 `0.000/0.000`；agent-intent collapse count 从 S4-T1 的 `5.0` 降到 `4.0`，intent-prob entropy 约 `1.536`；invalid/critical block `0.0/0.0`。
- 产物：`scripts/train_m8_s4_rule_guided_warmstart.py`，`tests/test_train_m8_s4_rule_guided_warmstart.py`，`configs/m8_s4_t1b_balanced_warmstart_eval_matrix.json`，`runs/m8_s4_t1b_balanced_warmstart_gate_1x500_seed2302/`，`runs/m8_s4_t1b_balanced_warmstart_eval_matrix_aggregate/`，`runs/m8_s4_t1b_balanced_warmstart_eval_matrix_aggregate/m8_s4_t1b_balanced_warmstart_eval_matrix_s4_t1b_diagnostic_summary.md`。
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/04_experiments/m8_s4_fair_keep_protocol.md`，`docs/03_implementation/module_specs.md`，`docs/03_implementation/testing_plan.md`，`docs/00_project_management/decision_log.md`，`docs/00_project_management/task_board.md`。
- 备注：class weighting 能稍微缓解 intent collapse，但不能让 policy 在闭环评估中执行 Restore/traffic rhythm；剩余问题是 rollout 分布偏移和动作时机/目标选择，而不是简单类别频次。
- 下一步：停止扩大纯 BC warm-start；转向 S4-R1b rollout-time fair proposal/hybrid sweep，明确 gate 触发条件和 intervention rate，再比较 reward/safety/泛化。

## 2026-06-04 13:19 Asia/Shanghai - M8-S4 S4-T1 rule-guided warm-start first gate

- 类型：training / evaluation / fair KEEP-chasing diagnostic
- 状态：已完成；结论 No-Go（naive supervised warm-start 不放大）
- 命令：`PYTHONPATH=src:. python -m pytest -q tests/test_train_m8_s4_rule_guided_warmstart.py`，结果 `2 passed`；训练 `PYTHONPATH=src:. python scripts/train_m8_s4_rule_guided_warmstart.py --checkpoint runs/m8_paper_table_confirm_train_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_seed702/checkpoint.pt --teacher rule --teacher-mediator-mode scenario4_rule --episodes 1 --episode-steps 500 --seed 2201 --lr 5e-5 --intent-loss-coef 0.2 --action-loss-coef 1.0 --preference-mode history_soft --graph-mode dynamic --critic-graph-mode same --out-dir runs --run-id m8_s4_t1_rule_guided_warmstart_gate_1x500_seed2201 --tag m8_s4_t1_rule_guided_warmstart --ablation s4_t1_rule_warmstart_gate_1x500 --overwrite`；评估 `PYTHONPATH=src:. python scripts/run_m8_s4_eval_matrix.py --config configs/m8_s4_t1_rule_warmstart_eval_matrix.json --overwrite`，3/3 成功并聚合。
- 配置：`configs/m8_s4_t1_rule_warmstart_eval_matrix.json`；训练使用 M8 `graph_hmarl` checkpoint、fair `RuleBaseline + Scenario4RuleMediator` teacher、`1 x 500` supervised warm-start；评估使用 default/mission/unseen 三场景、`2 x 500`，不启用 KEEP teacher/traces/weights、hidden state、future red action 或 reward/evaluator 修改。
- 方法：新增默认独立的非 KEEP rule-guided warm-start 脚本，最小化 teacher 执行动作的 action CE 与高层 intent CE；保存 warm-start checkpoint 后用既有 S4 evaluation matrix 口径评估。该方法是 fair rule-guided imitation，不是 KEEP imitation。
- 场景：训练 rollout 使用 Scenario4 default；评估为 `default_eval`、`mission_preference_shift`、`unseen_seed_eval`。
- Seed：训练 seed `2201`；评估 seed `1906`，unseen eval seed `2006`；原始 M8 checkpoint train seed `702`。
- 持续时间：训练 wall time 约 `18s`；评估耗时未单独记录。
- 关键指标：teacher rollout step-score `-3124.0`，Restore rate `0.0866`，mean supervised loss `3.1159`、latest `2.5814`；warm-start eval overall `-6576.0`，相对 M8 S4-E1 `-6754.2` 仅改善 `+178.2`，明显弱于 S4-R1 hybrid `-4597.8` 与 pure rule `-3010.2`；default/mission/unseen 分别为 `-6698.5/-6698.5/-6331.0`；eval Restore rate `0.000`，traffic-control rate `0.000`，agent-intent collapse count `5.0`，invalid/critical block `0.0/0.0`。
- 产物：`scripts/train_m8_s4_rule_guided_warmstart.py`，`tests/test_train_m8_s4_rule_guided_warmstart.py`，`configs/m8_s4_t1_rule_warmstart_eval_matrix.json`，`runs/m8_s4_t1_rule_guided_warmstart_gate_1x500_seed2201/`，`runs/m8_s4_t1_rule_warmstart_eval_matrix_aggregate/`。
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/04_experiments/m8_s4_fair_keep_protocol.md`，`docs/03_implementation/module_specs.md`，`docs/03_implementation/testing_plan.md`，`docs/00_project_management/decision_log.md`，`docs/00_project_management/task_board.md`。
- 备注：teacher 自身闭环表现较强且安全，但 naive BC 没能把 Restore/traffic rhythm 迁移到 policy；评估时出现低熵 intent/action collapse，因此不能把该 warm-start 扩大成主线实验。
- 下一步：进入 balanced/non-collapse rule-guided training 或 rollout-time rule proposal gating：加入 action/intent class balance、显式 Recover/ControlTraffic 覆盖约束、teacher proposal only-on-idle gate 或短 PPO 联合微调；继续禁止 KEEP traces/hidden state/reward/evaluator 修改与 held-out seed 调参。

## 2026-06-04 12:30 Asia/Shanghai - M8-S4 S4-R1 fair non-KEEP rule/rhythm baseline and policy-rule hybrid

- 类型：baseline / hybrid evaluation / fair KEEP-chasing diagnostic
- 状态：已完成
- 命令：新增 `Scenario4RhythmBaseline` 与 S4-R1 runner；运行 `PYTHONPATH=src:. python -m pytest -q tests/test_scenario4_rhythm_baseline.py tests/test_rule_baseline.py tests/test_scenario4_topology.py`，结果 `14 passed`；运行 `m8_s4_r1_rhythm_smoke_1x50_seed1903`；运行 `PYTHONPATH=src:. python scripts/run_m8_s4_rule_baseline_matrix.py --config configs/m8_s4_r1_rule_baseline_matrix.json --overwrite`，12/12 成功；新增 hybrid gate 后运行 `tests/test_scenario4_hybrid_gate.py tests/test_scenario4_rhythm_baseline.py`，结果 `7 passed`；运行 `m8_s4_r1_hybrid_rule_smoke_1x50_seed1904`；运行 `PYTHONPATH=src:. python scripts/run_m8_s4_eval_matrix.py --config configs/m8_s4_r1_hybrid_eval_matrix.json --overwrite`，3/3 成功。
- 配置：`configs/m8_s4_r1_rule_baseline_matrix.json`，`configs/m8_s4_r1_hybrid_eval_matrix.json`；baseline/hybrid 均使用 public Scenario4 topology、observation、legal action mask 和自身动作记忆；不使用 KEEP weights/traces、hidden state、future red action 或 reward/evaluator 修改。
- 方法：S4-R1 baseline 比较 existing rule、Scenario4 rhythm remove/restore、analyse-before-remove、maintenance restore；hybrid gate 只在 M8 policy 选择 `Sleep/Monitor/Analyse` 且 fair rule proposes `Remove/Restore` 时覆盖。
- 场景：baseline matrix: `default_eval`、`mission_preference_shift`、`unseen_seed_eval`；hybrid matrix 同三场景。
- Seed：train seed `702` 用于 M8 checkpoint；eval seed `1706`，unseen eval seed `1806`。
- 持续时间：S4-R1 baseline matrix wall time 约 `207.2s`；hybrid matrix wall time 约 `96s`。
- 关键指标：pure `RuleBaseline + Scenario4RuleMediator` overall step-score `-3010.2`，相对 M8 S4-E1 `-6754.2` 改善 `+3744.0`；best rhythm maintenance `-3173.2`；policy+fair-rule hybrid overall `-4597.8`，相对 M8 S4-E1 改善 `+2156.4`；hybrid Restore rate `0.053`；所有 S4-R1 rows invalid/mission-critical block 均为 `0.0`。
- 产物：`src/cage4_eahmarl/agents/scenario4_rhythm_baseline.py`，`scripts/run_m8_s4_rule_baseline_matrix.py`，`configs/m8_s4_r1_rule_baseline_matrix.json`，`configs/m8_s4_r1_hybrid_eval_matrix.json`，`tests/test_scenario4_rhythm_baseline.py`，`tests/test_scenario4_hybrid_gate.py`，`runs/m8_s4_r1_rule_baseline_matrix_aggregate/`，`runs/m8_s4_r1_hybrid_eval_matrix_aggregate/`。
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/04_experiments/m8_s4_fair_keep_protocol.md`，`docs/03_implementation/module_specs.md`，`docs/03_implementation/testing_plan.md`，`docs/00_project_management/decision_log.md`，`docs/00_project_management/task_board.md`。
- 备注：S4-R1 证明基础 Restore/Remove rhythm 可以公平追回大量 reward gap，但仍远离 KEEP；policy+rule hybrid 有效但弱于纯 rule，说明 M8 policy 的 action timing/target selection 仍是主要瓶颈。
- 下一步：做更严格 hybrid gate sweep 或 S4-T1 train-time non-KEEP rule-guided/distillation warm start；论文中必须标注为 fair rule-guided，不得混同 KEEP-guided。

## 2026-06-04 12:08 Asia/Shanghai - M8-S4 reward-driver diagnostics S4-D1 first pass

- 类型：offline diagnostic / reward-driver analysis / fair KEEP-chasing
- 状态：已完成
- 命令：`PYTHONPATH=src:. python -m pytest -q tests/test_analyze_m8_s4_reward_drivers.py`；`PYTHONPATH=src:. python scripts/analyze_m8_s4_reward_drivers.py --runs-dir runs --tag m8_s4_fair_keep_eval_matrix --out-dir runs/m8_s4_fair_keep_eval_matrix_aggregate`
- 配置：读取 Stage S4-E1 的 18 个 evaluation run，不新增环境 rollout，不使用 KEEP traces、hidden state 或 evaluator/reward 修改。
- 方法：解析每个 run 的 `metrics.csv` 与 `config.json`，聚合 step score、invalid/critical-block、restore/traffic-control rate、action_type_distribution、per-agent return 和 seen/unseen gap。
- 场景：`default_eval`、`mission_preference_shift`、`unseen_seed_eval`。
- Seed：复用 S4-E1 train seed `702`、eval seed `1706/1806`。
- 持续时间：未记录。
- 关键指标：新增单测 `2 passed`；诊断覆盖 `18` run / `6` variant；所有变体 `Restore rate = 0.000`、`No-restore runs = 3/3`，invalid 与 mission-critical block 仍全部为 `0.000`；traffic-control action rate 稳定约 `0.200`。
- 产物：`scripts/analyze_m8_s4_reward_drivers.py`，`tests/test_analyze_m8_s4_reward_drivers.py`，`runs/m8_s4_fair_keep_eval_matrix_aggregate/m8_s4_fair_keep_eval_matrix_reward_driver_diagnostics.md`，`m8_s4_fair_keep_eval_matrix_reward_driver_runs.csv`，`m8_s4_fair_keep_eval_matrix_reward_driver_variant_summary.csv`。
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/04_experiments/m8_s4_fair_keep_protocol.md`，`docs/03_implementation/module_specs.md`，`docs/03_implementation/testing_plan.md`，`docs/00_project_management/task_board.md`。
- 备注：S4-D1 第一版表明 reward gap 很可能来自主动修复/清除/服务保持节奏不足，而不是简单 invalid action 或 mission-critical block。
- 下一步：构造 fair non-KEEP rule baseline 或 rule/RL hybrid，使策略显式具备 Restore/Remove/traffic timing，再进入 train-time prior 小门。

## 2026-06-04 11:57 Asia/Shanghai - M8-S4 fair KEEP-chasing evaluation matrix

- 类型：evaluation / ablation / fair KEEP-chasing diagnostic
- 状态：已完成
- 命令：`PYTHONPATH=src python -m pytest -q tests/test_scenario4_topology.py tests/test_action_catalog.py tests/test_rule_mediator.py`；`PYTHONPATH=src python scripts/evaluate.py ... --scenario4-topology-mask-mode soft --scenario4-role-prior-coef 0.1 --mediator-mode scenario4_rule --record-intents --episode-steps 5`；`PYTHONPATH=src python scripts/run_m8_s4_eval_matrix.py --config configs/m8_s4_fair_keep_eval_matrix.json --overwrite`；`PYTHONPATH=src python scripts/aggregate_results.py --runs-dir runs --tag m8_s4_fair_keep_eval_matrix --output-dir runs/m8_s4_fair_keep_eval_matrix_aggregate`
- 配置：`configs/m8_s4_fair_keep_eval_matrix.json`，checkpoint 为 `runs/m8_paper_table_confirm_train_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_seed702/checkpoint.pt`；`episodes=2`，`episode_steps=500`，`eval_seed_groups=[1706]`，unseen seed offset `+100`，长矩阵 `record_intents=false`。
- 方法：在不使用 KEEP teacher、KEEP traces、hidden simulator state 或 evaluator/reward 修改的前提下，评估 Scenario4 public-topology mask、弱 role prior 与 Scenario4 rule mediator 对 M8 checkpoint 的 reward/safety 影响。
- 场景：`default_eval`、`mission_preference_shift`、`unseen_seed_eval`。
- Seed：train seed `702`；eval seed `1706`；unseen eval seed `1806`。
- 持续时间：matrix wall time 约 `594.8s`；smoke/test 耗时未完整记录。
- 关键指标：测试 `14 passed`；18/18 matrix runs 成功；best overall step-score 仍为 `s4_e0_original_rule`/`s4_e1_mask_soft_rule`/`s4_e2_mask_hard_rule` 的 `-6754.2`；role prior 0.1/0.2 将 default `-7304.0 -> -6418.0`、mission `-7152.0 -> -6504.0`，但 unseen `-5806.5 -> -7852.0`；所有变体 invalid rate 与 mission-critical block rate 均为 `0.0`。
- 产物：`runs/m8_s4_fair_keep_hooks_smoke_compact_seed1902/`，`runs/m8_s4_fair_keep_eval_matrix_aggregate/`，`runs/m8_s4_fair_keep_eval_matrix_aggregate/m8_s4_fair_keep_eval_matrix_fair_keep_diagnostic_summary.md`。
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/04_experiments/m8_s4_fair_keep_protocol.md`，`docs/03_implementation/module_specs.md`，`docs/03_implementation/testing_plan.md`，`docs/00_project_management/decision_log.md`，`docs/00_project_management/task_board.md`。
- 备注：evaluation-time topology mask 主要降低 soft-penalty candidate rate，但不改善 reward；当前 KEEP gap 不是 obvious invalid/critical-block 问题，而是有效防御行为、目标选择和动作时机问题。
- 下一步：进入 Stage S4-T1 train-time Scenario4 prior、S4-R1 fair rule/RL hybrid baseline、S4-D1 reward-driver diagnostics；保留 held-out seeds，禁止 KEEP distillation 与 evaluator/reward 修改。

## 2026-06-01 23:51 Asia/Shanghai - M8 non-return diagnostics explainer insertion

- 类型：documentation / writing-support
- 状态：completed
- 命令：在 `docs/04_experiments/m8_mainline_explainer.md` 中补充除 return/reward 外的 M8 指标与分析说明。
- 配置：新增独立章节，覆盖 safety、failure-case、intent、per-agent role、action distribution、preference/mediator、generalization gap、KEEP-style evaluator alignment 和 No-Go 模块删减。
- 方法：根据 M8 explainer、M8 paper tables 与 metrics 文档，将非 return 诊断整理为论文可读的解释框架。
- 场景：M8 实验解释、论文 analysis/ablation/limitations 写作材料。
- Seed：不适用。
- 持续时间：未记录。
- 关键指标：不新增实验；明确 M8 证据应读作 return + safety + intent + role + action + failure + generalization + evaluator alignment 的组合诊断。
- 产物：`docs/04_experiments/m8_mainline_explainer.md`。
- 已更新文档：`docs/04_experiments/m8_mainline_explainer.md`、`docs/04_experiments/experiment_records.md`。
- 备注：该更新不改变 M8 结论；进一步强调 M8 适合 safe/diagnosable/mechanism-analysis baseline 定位，而不是 SOTA reward claim。
- 下一步：论文中可将该章节拆为 Safety Diagnostics、Intent/Role Analysis、Generalization Gap 与 Evaluation Alignment 四个分析段落。

## 2026-06-01 22:14 Asia/Shanghai - M16 Stage 39 MPBO full manuscript claim audit

- 类型：offline diagnostic / full manuscript claim audit / section-level placement boundary
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_stage39_full_manuscript_claim_audit.py` 与 `tests/test_analyze_m16_mpbo_stage39_full_manuscript_claim_audit.py`；运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python -m pytest tests/test_analyze_m16_mpbo_stage39_full_manuscript_claim_audit.py -q`，最终结果 `8 passed`；运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/analyze_m16_mpbo_stage39_full_manuscript_claim_audit.py --stage38-summary runs/m16_stage38_mpbo_manuscript_insertion_bundle/m16_mpbo_stage38_insertion_bundle_summary.json --section-bundles runs/m16_stage38_mpbo_manuscript_insertion_bundle/m16_mpbo_stage38_section_bundles.csv --placement-audit runs/m16_stage38_mpbo_manuscript_insertion_bundle/m16_mpbo_stage38_placement_audit.csv --document-glob 'docs/06_writing/*.md' --out-dir runs/m16_stage39_mpbo_full_manuscript_claim_audit --label m16_stage39_mpbo_full_manuscript_claim_audit --overwrite`；Stage 28-39 targeted regression 结果 `50 passed`
- 配置：只读 Stage 38 summary、section bundles、placement audit 和 `docs/06_writing/*.md`；扫描 M16 residual-label 风险表述是否位于受控上下文
- 方法：full-manuscript claim and placement audit；使用上下文窗口和词边界区分未限定 claim 与 guardrail/prohibited/blocked-from/must-exclude/next-step 边界引用
- 场景：CAGE4 M16 offline diagnostic / manuscript draft integration preparation
- Seed：不新增 seed；复用 Stage 38 汇总后的 Stage 28-38 evidence chain
- 持续时间：未记录
- 关键指标：documents scanned `11`，risky hits `51`，blocker violations `0`，major violations `0`，guarded references `51`，Stage 38 placement violations `0`，`stage39_claim_audit_gate=pass_to_section_level_draft_integration_check_only`，`manuscript_use_gate=section_level_draft_integration_check_only`，`runtime_integration_gate=hold`，`training_gate=hold`，`large_evaluation_gate=hold`
- 产物：`scripts/analyze_m16_mpbo_stage39_full_manuscript_claim_audit.py`，`tests/test_analyze_m16_mpbo_stage39_full_manuscript_claim_audit.py`，`runs/m16_stage39_mpbo_full_manuscript_claim_audit/`，`docs/06_writing/m16_full_manuscript_claim_audit.md`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/06_writing/m16_full_manuscript_claim_audit.md`，`docs/06_writing/contribution_statement.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 39 初版扫描曾因 `Blocked From`/`Must Exclude` 表格上下文和 `filtering`/`training` 子串问题误报 `11/1` blocker/major；修正为上下文式审计后最终 `0/0`。Stage 39 仍然不是性能实验，也不放行 runtime/training。
- 下一步：只允许进入 section-level draft integration consistency check、附录/图表排版核查或新的低成本离线 gate 设计；继续禁止 runtime integration、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。


## 2026-06-01 21:40 Asia/Shanghai - M16 Stage 38 MPBO manuscript insertion bundle

- 类型：offline diagnostic / manuscript insertion bundle / placement audit
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_stage38_manuscript_insertion_bundle.py` 与 `tests/test_analyze_m16_mpbo_stage38_manuscript_insertion_bundle.py`；运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python -m pytest tests/test_analyze_m16_mpbo_stage38_manuscript_insertion_bundle.py -q`，结果 `5 passed`；随后运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/analyze_m16_mpbo_stage38_manuscript_insertion_bundle.py --stage37-summary runs/m16_stage37_mpbo_appendix_material_pack/m16_mpbo_stage37_appendix_pack_summary.json --insertion-plan runs/m16_stage37_mpbo_appendix_material_pack/m16_mpbo_stage37_insertion_plan.csv --table-drafts runs/m16_stage37_mpbo_appendix_material_pack/m16_mpbo_stage37_appendix_table_drafts.csv --figure-checklist runs/m16_stage37_mpbo_appendix_material_pack/m16_mpbo_stage37_figure_checklist.csv --out-dir runs/m16_stage38_mpbo_manuscript_insertion_bundle --label m16_stage38_mpbo_manuscript_insertion_bundle --overwrite`；Stage 28-38 targeted regression 结果 `42 passed`
- 配置：只读 Stage 37 summary、insertion plan、table drafts 与 figure checklist；生成 section bundles 和 placement audit
- 方法：manuscript insertion bundle generation；检查 Stage 37 appendix pack gate、runtime/training/large-evaluation hold gate、insertion count 与 placement audit 是否一致
- 场景：CAGE4 M16 offline diagnostic / manuscript insertion preparation
- Seed：不新增 seed；复用 Stage 37 汇总后的 Stage 28-37 evidence chain
- 持续时间：未记录
- 关键指标：bundle rows `3`，audit rows `8`，placement violations `0`，`stage38_insertion_bundle_gate=pass_to_full_manuscript_claim_audit_only`，`manuscript_use_gate=full_manuscript_claim_audit_only`，`runtime_integration_gate=hold`，`training_gate=hold`，`large_evaluation_gate=hold`
- 产物：`scripts/analyze_m16_mpbo_stage38_manuscript_insertion_bundle.py`，`tests/test_analyze_m16_mpbo_stage38_manuscript_insertion_bundle.py`，`runs/m16_stage38_mpbo_manuscript_insertion_bundle/`，`docs/06_writing/m16_manuscript_insertion_bundle.md`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/06_writing/m16_manuscript_insertion_bundle.md`，`docs/06_writing/contribution_statement.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 38 只做 manuscript insertion bundle 和 placement audit。它不是性能实验，也不放行 runtime/training。
- 下一步：只允许进入 full manuscript claim audit、section-level draft integration consistency check，或新的低成本离线 gate 设计；继续禁止 runtime integration、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。


## 2026-06-01 21:20 Asia/Shanghai - M16 Stage 37 MPBO appendix material pack

- 类型：offline diagnostic / appendix material pack / manuscript insertion plan
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_stage37_appendix_material_pack.py` 与 `tests/test_analyze_m16_mpbo_stage37_appendix_material_pack.py`；运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python -m pytest tests/test_analyze_m16_mpbo_stage37_appendix_material_pack.py -q`，结果 `4 passed`；随后运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/analyze_m16_mpbo_stage37_appendix_material_pack.py --stage36-summary runs/m16_stage36_mpbo_claim_consistency_scan/m16_mpbo_stage36_claim_scan_summary.json --paragraphs runs/m16_stage35_mpbo_paragraph_table_pack/m16_mpbo_stage35_paragraphs.csv --tables runs/m16_stage35_mpbo_paragraph_table_pack/m16_mpbo_stage35_tables.csv --figures runs/m16_stage35_mpbo_paragraph_table_pack/m16_mpbo_stage35_figures.csv --out-dir runs/m16_stage37_mpbo_appendix_material_pack --label m16_stage37_mpbo_appendix_material_pack --overwrite`；Stage 28-37 targeted regression 结果 `37 passed`
- 配置：只读 Stage 36 summary 与 Stage 35 paragraph/table/figure CSV；生成 appendix table drafts、figure checklist 和 manuscript insertion plan
- 方法：appendix material pack generation；检查 Stage 36 claim scan gate、zero blocker/major violations、runtime/training/large-evaluation hold gate 是否一致
- 场景：CAGE4 M16 offline diagnostic / manuscript appendix preparation
- Seed：不新增 seed；复用 Stage 36 汇总后的 Stage 28-36 evidence chain
- 持续时间：未记录
- 关键指标：table draft rows `2`，figure checklist rows `1`，insertion plan rows `8`，`stage37_appendix_pack_gate=pass_to_appendix_material_integration_only`，`manuscript_use_gate=appendix_material_only`，`runtime_integration_gate=hold`，`training_gate=hold`，`large_evaluation_gate=hold`
- 产物：`scripts/analyze_m16_mpbo_stage37_appendix_material_pack.py`，`tests/test_analyze_m16_mpbo_stage37_appendix_material_pack.py`，`runs/m16_stage37_mpbo_appendix_material_pack/`，`docs/06_writing/m16_appendix_material_pack.md`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/06_writing/m16_appendix_material_pack.md`，`docs/06_writing/contribution_statement.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 37 只做附录/限制材料准备。它不是性能实验，也不放行 runtime/training。
- 下一步：只允许进入完整 manuscript claim audit、附录图表排版检查、或新的低成本离线 gate 设计；继续禁止 runtime integration、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。


## 2026-06-01 21:10 Asia/Shanghai - M16 Stage 36 MPBO claim consistency scan

- 类型：offline diagnostic / manuscript claim consistency scan / writing guardrails
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_stage36_claim_consistency_scan.py` 与 `tests/test_analyze_m16_mpbo_stage36_claim_consistency_scan.py`；运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python -m pytest tests/test_analyze_m16_mpbo_stage36_claim_consistency_scan.py -q`，结果 `4 passed`；随后运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/analyze_m16_mpbo_stage36_claim_consistency_scan.py --stage35-summary runs/m16_stage35_mpbo_paragraph_table_pack/m16_mpbo_stage35_paragraph_pack_summary.json --claim-checklist runs/m16_stage35_mpbo_paragraph_table_pack/m16_mpbo_stage35_claim_checklist.csv --document docs/06_writing/m16_claim_evidence_pack.md --document docs/06_writing/m16_manuscript_section_pack.md --document docs/06_writing/m16_paragraph_table_pack.md --document docs/06_writing/contribution_statement.md --document docs/06_writing/paper_outline.md --document docs/06_writing/figures_plan.md --out-dir runs/m16_stage36_mpbo_claim_consistency_scan --label m16_stage36_mpbo_claim_consistency_scan --overwrite`；Stage 28-36 targeted regression 结果 `33 passed`
- 配置：只读 Stage 35 summary/checklist 与 6 个现有写作文档；扫描 M16 residual-label blocker/major 风险短语是否出现在未限定上下文
- 方法：claim consistency scan；把 Prohibited/Guardrail/Checklist 表格中的风险短语识别为受控引用，未受控命中则记为 violation
- 场景：CAGE4 M16 offline diagnostic / manuscript writing preparation
- Seed：不新增 seed；复用 Stage 35 汇总后的 Stage 28-35 evidence chain
- 持续时间：未记录
- 关键指标：documents scanned `6`，phrase hits `12`，blocker violations `0`，major violations `0`，guarded references `12`，`stage36_claim_scan_gate=pass_to_manuscript_draft_integration_only`，`manuscript_use_gate=draft_integration_only`，`runtime_integration_gate=hold`，`training_gate=hold`，`large_evaluation_gate=hold`
- 产物：`scripts/analyze_m16_mpbo_stage36_claim_consistency_scan.py`，`tests/test_analyze_m16_mpbo_stage36_claim_consistency_scan.py`，`runs/m16_stage36_mpbo_claim_consistency_scan/`，`docs/06_writing/m16_claim_consistency_scan.md`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/06_writing/m16_claim_consistency_scan.md`，`docs/06_writing/contribution_statement.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 36 只证明当前写作文档没有未限定的 M16 residual-label 越界 claim。它不是性能实验，也不放行 runtime/training。
- 下一步：只允许进入论文草稿整合、附录表格/图表绘制、完整 manuscript claim audit，或新的低成本离线 gate 设计；继续禁止 runtime integration、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。


## 2026-06-01 20:54 Asia/Shanghai - M16 Stage 35 MPBO paragraph/table pack

- 类型：offline diagnostic / manuscript paragraph-table pack / writing guardrails
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_stage35_paragraph_pack.py` 与 `tests/test_analyze_m16_mpbo_stage35_paragraph_pack.py`；运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python -m pytest tests/test_analyze_m16_mpbo_stage35_paragraph_pack.py -q`，结果 `4 passed`；随后运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/analyze_m16_mpbo_stage35_paragraph_pack.py --stage34-summary runs/m16_stage34_mpbo_manuscript_section_pack/m16_mpbo_stage34_section_pack_summary.json --section-pack runs/m16_stage34_mpbo_manuscript_section_pack/m16_mpbo_stage34_section_pack.csv --guardrails runs/m16_stage34_mpbo_manuscript_section_pack/m16_mpbo_stage34_guardrails.csv --out-dir runs/m16_stage35_mpbo_paragraph_table_pack --label m16_stage35_mpbo_paragraph_table_pack --overwrite`；Stage 28-35 targeted regression 结果 `29 passed`
- 配置：只读 Stage 34 summary、section pack CSV 与 guardrails CSV；生成 draft-safe paragraphs、appendix table specs、figure spec 和 claim checklist
- 方法：manuscript paragraph/table pack generation；检查 Stage 34 section pack gate、manuscript gate、runtime/training/large-evaluation hold gate 是否一致，并确认段落不会放入 Main Results 或包含性能越界 claim
- 场景：CAGE4 M16 offline diagnostic / manuscript writing preparation
- Seed：不新增 seed；复用 Stage 34 汇总后的 Stage 28-34 evidence chain
- 持续时间：未记录
- 关键指标：paragraph rows `5`，table rows `2`，figure rows `1`，checklist rows `5`，`stage35_paragraph_pack_gate=pass_to_manuscript_paragraph_table_pack_only`，`manuscript_use_gate=paragraph_table_pack_only`，`runtime_integration_gate=hold`，`training_gate=hold`，`large_evaluation_gate=hold`
- 产物：`scripts/analyze_m16_mpbo_stage35_paragraph_pack.py`，`tests/test_analyze_m16_mpbo_stage35_paragraph_pack.py`，`runs/m16_stage35_mpbo_paragraph_table_pack/`，`docs/06_writing/m16_paragraph_table_pack.md`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/06_writing/m16_paragraph_table_pack.md`，`docs/06_writing/contribution_statement.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 35 只做论文段落、表格和图示材料整理。M16 residual-label 分支仍应放在 Discussion / Limitations / Appendix，不进入 Main Results、KEEP comparison、official-style evaluation protocol、runtime integration 或训练分支。
- 下一步：只允许继续做论文草稿整合、附录表格绘制、claim consistency scan，或新的低成本离线 gate 设计；继续禁止 runtime integration、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。


## 2026-06-01 20:05 Asia/Shanghai - M16 Stage 34 MPBO manuscript section pack

- 类型：offline diagnostic / manuscript section planning / writing guardrails
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_stage34_section_pack.py` 与 `tests/test_analyze_m16_mpbo_stage34_section_pack.py`；运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python -m pytest tests/test_analyze_m16_mpbo_stage34_section_pack.py -q`，结果 `3 passed`；随后运行 `PYTHONPATH=src:. python3 scripts/analyze_m16_mpbo_stage34_section_pack.py --stage33-summary runs/m16_stage33_mpbo_claim_evidence_pack/m16_mpbo_stage33_claim_pack_summary.json --claims runs/m16_stage33_mpbo_claim_evidence_pack/m16_mpbo_stage33_claims.csv --prohibited-claims runs/m16_stage33_mpbo_claim_evidence_pack/m16_mpbo_stage33_prohibited_claims.csv --out-dir runs/m16_stage34_mpbo_manuscript_section_pack --label m16_stage34_mpbo_manuscript_section_pack --overwrite`；Stage 33-34 targeted regression 结果 `6 passed`
- 配置：只读 Stage 33 claim/prohibited claim CSV 与 summary；生成 manuscript section placement 与 writing guardrails
- 方法：manuscript section pack generation；检查 Stage 33 claim pack gate、manuscript gate、runtime/training/large-evaluation hold gate 是否一致，并确认 supported claims 不放入 Main Results
- 场景：CAGE4 M16 offline diagnostic / manuscript writing preparation
- Seed：不新增 seed；复用 Stage 33 汇总后的 Stage 28-33 evidence chain
- 持续时间：未记录
- 关键指标：section rows `5`，guardrail rows `5`，`stage34_section_pack_gate=pass_to_manuscript_section_planning_only`，`manuscript_use_gate=section_planning_only`，`runtime_integration_gate=hold`，`training_gate=hold`
- 产物：`scripts/analyze_m16_mpbo_stage34_section_pack.py`，`tests/test_analyze_m16_mpbo_stage34_section_pack.py`，`runs/m16_stage34_mpbo_manuscript_section_pack/`，`docs/06_writing/m16_manuscript_section_pack.md`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/06_writing/m16_manuscript_section_pack.md`，`docs/06_writing/contribution_statement.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 34 只做章节放置规划。M16 residual-label 分支应放在 Discussion / Limitations / Appendix，不进入 Main Results、KEEP comparison 或 official-style evaluation protocol。
- 下一步：只允许进入论文段落草稿、附录表格/图表整理或新的低成本离线 gate 设计；继续禁止 runtime integration、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。

## 2026-06-01 19:30 Asia/Shanghai - M16 Stage 33 MPBO claim-evidence pack

- 类型：offline diagnostic / writing claim-evidence pack / manuscript boundary
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_stage33_claim_pack.py` 与 `tests/test_analyze_m16_mpbo_stage33_claim_pack.py`；运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python -m pytest tests/test_analyze_m16_mpbo_stage33_claim_pack.py -q`，结果 `3 passed`；随后运行 `PYTHONPATH=src:. python3 scripts/analyze_m16_mpbo_stage33_claim_pack.py --stage32-summary runs/m16_stage32_mpbo_residual_report_spec/m16_mpbo_stage32_report_summary.json --stage32-table runs/m16_stage32_mpbo_residual_report_spec/m16_mpbo_stage32_report_table.json --out-dir runs/m16_stage33_mpbo_claim_evidence_pack --label m16_stage33_mpbo_claim_evidence_pack --overwrite`；Stage 32-33 targeted regression 结果 `7 passed`
- 配置：只读 Stage 32 residual report summary/table；生成 supported claims、prohibited claims、required qualifications 和 writing boundary
- 方法：claim-evidence pack generation；检查 Stage 32 report gate、manuscript gate、runtime/training/large-evaluation hold gate 是否一致；不新增 rollout，不训练 PPO/MAPPO，不接入 runtime
- 场景：CAGE4 M16 offline diagnostic / manuscript writing preparation
- Seed：不新增 seed；复用 Stage 32 汇总后的 Stage 28-31 evidence chain
- 持续时间：未记录
- 关键指标：dataset rows `1075`，positive/negative `385/690`，residual flip rows `45`，supported claims `5`，prohibited claims `5`，`stage33_claim_pack_gate=pass_to_manuscript_claim_evidence_pack_only`，`manuscript_use_gate=claim_evidence_pack_only`，`runtime_integration_gate=hold`，`training_gate=hold`
- 产物：`scripts/analyze_m16_mpbo_stage33_claim_pack.py`，`tests/test_analyze_m16_mpbo_stage33_claim_pack.py`，`runs/m16_stage33_mpbo_claim_evidence_pack/`，`docs/06_writing/m16_claim_evidence_pack.md`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/06_writing/m16_claim_evidence_pack.md`，`docs/06_writing/contribution_statement.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 33 只固定论文写作边界。可写 claims 包括离线 residual label definition、reward-neutral residual signal、source-local counterfactual consistency、negative calibration boundary 和 future-work method boundary；禁止写 closed-loop reward improvement、calibrated predictor、official-style evaluation 替代证据、KEEP/leaderboard 优越性或跨所有 source 泛化。
- 下一步：只允许进入论文段落整理、附录表格/图表规划或新的低成本离线 gate 设计；继续禁止 runtime integration、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。

## 2026-06-01 19:12 Asia/Shanghai - M16 Stage 32 MPBO residual report specification

- 类型：offline diagnostic / report specification / manuscript evidence table
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_stage32_report_spec.py` 与 `tests/test_analyze_m16_mpbo_stage32_report_spec.py`；运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python -m pytest tests/test_analyze_m16_mpbo_stage32_report_spec.py -q`，结果 `4 passed`；随后运行 `PYTHONPATH=src:. python3 scripts/analyze_m16_mpbo_stage32_report_spec.py --stage28-summary runs/m16_stage28_mpbo_residual_existing_logs/m16_mpbo_stage28_residual_summary.json --stage28-candidates runs/m16_stage28_mpbo_residual_existing_logs/m16_mpbo_stage28_residual_candidates.csv --stage29-summary runs/m16_stage29_mpbo_residual_counterfactual_existing_logs/m16_mpbo_stage29_counterfactual_summary.json --stage29-sources runs/m16_stage29_mpbo_residual_counterfactual_existing_logs/m16_mpbo_stage29_counterfactual_sources.csv --stage30-summary runs/m16_stage30_mpbo_residual_label_spec_audit/m16_mpbo_stage30_label_spec_summary.json --stage30-dataset runs/m16_stage30_mpbo_residual_label_spec_audit/m16_mpbo_stage30_residual_label_dataset.csv --stage31-summary runs/m16_stage31_mpbo_residual_calibration_preflight/m16_mpbo_stage31_calibration_summary.json --out-dir runs/m16_stage32_mpbo_residual_report_spec --label m16_stage32_mpbo_residual_report_spec --overwrite`；最后运行 Stage 28-32 targeted regression，结果 `19 passed`
- 配置：只读 Stage 28-31 summary/CSV 与 Stage 30 frozen residual dataset；报告 `reward_neutral_future5_safe_residual` 的 evidence chain、paper use、limitation 和 gate boundary
- 方法：report specification / manuscript evidence table generation；检查 Stage 28 residual gate、Stage 29 counterfactual gate、Stage 30 label freeze gate、Stage 31 calibration hold gate 与 runtime/training hold gate 是否一致；不新增 rollout，不训练 PPO/MAPPO，不接入 runtime
- 场景：CAGE4 M16 offline diagnostic / paper evidence preparation
- Seed：复用 seed1665、1666、1667 的 frozen residual dataset 与既有 Stage 10/14 paired 产物；本阶段不新增 seed
- 持续时间：未记录
- 关键指标：dataset rows `1075`，positive/negative `385/690`，residual flip rows `45`，`stage32_report_gate=pass_to_manuscript_evidence_table_only`，`manuscript_use_gate=offline_explanatory_evidence_only`，`runtime_integration_gate=hold`，`training_gate=hold`
- 产物：`scripts/analyze_m16_mpbo_stage32_report_spec.py`，`tests/test_analyze_m16_mpbo_stage32_report_spec.py`，`runs/m16_stage32_mpbo_residual_report_spec/`，`docs/04_experiments/m16_residual_label_report_spec.md`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/04_experiments/m16_residual_label_report_spec.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 32 修正并固定 Stage 29 pooled/source 统计边界，使用 pooled residual flips `45`，不重复相加 source 行与 pooled 行。该结果只能用于论文解释性 evidence table 和 boundary discussion，不是 performance result。
- 下一步：只允许进入论文材料整理、机制边界写作或新的低成本离线 gate 设计；继续禁止 runtime integration、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。

## 2026-06-01 19:03 Asia/Shanghai - M16 Stage 31 MPBO residual calibration preflight

- 类型：offline diagnostic / calibration preflight / frozen residual dataset audit
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_stage31_calibration.py` 与 `tests/test_analyze_m16_mpbo_stage31_calibration.py`；运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python -m pytest tests/test_analyze_m16_mpbo_stage31_calibration.py -q`，结果 `4 passed`；随后运行 `PYTHONPATH=src:. python3 scripts/analyze_m16_mpbo_stage31_calibration.py --dataset runs/m16_stage30_mpbo_residual_label_spec_audit/m16_mpbo_stage30_residual_label_dataset.csv --out-dir runs/m16_stage31_mpbo_residual_calibration_preflight --label m16_stage31_mpbo_residual_calibration_preflight --overwrite`；最后运行 M16 targeted regression，结果 `69 passed, 1 warning`
- 配置：只读 Stage 30 冻结 residual label dataset；比较 majority、allowed context、targetkind、agent-only、forbidden option/reason、forbidden full pre-action feature sets 的 leave-seed calibration
- 方法：offline calibration preflight；统计 AUROC、Brier、ECE、positive/negative score gap 和 forbidden-feature advantage；不新增 rollout，不训练 PPO/MAPPO，不接入 runtime
- 场景：CAGE4 M16 offline diagnostic
- Seed：复用 seed1665、1666、1667 的 frozen residual dataset
- 持续时间：未记录
- 关键指标：dataset rows `1075`，positive/negative `385/690`，mean majority AUROC/Brier `0.5/0.2313`，mean allowed AUROC/Brier/ECE/score gap `0.5973/0.2369/0.1396/0.0558`，best allowed feature set `allowed_context`，best allowed AUROC/Brier/ECE `0.7377/0.2143/0.2103`，best forbidden AUROC `0.7342`，`stage31_calibration_gate=hold_calibration_not_reliable`，`gate_reasons=weak_allowed_auroc`
- 产物：`scripts/analyze_m16_mpbo_stage31_calibration.py`，`tests/test_analyze_m16_mpbo_stage31_calibration.py`，`runs/m16_stage31_mpbo_residual_calibration_preflight/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：当前 residual label 可作为解释性离线 evidence/report 资产，但不能作为 calibrated probability model 或 training target。Forbidden features 没有明显超过 allowed context，主要问题是跨 seed calibration/reliability 不足。
- 下一步：只允许做 dataset/report specification 或 manuscript evidence table；继续禁止 runtime integration、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。

## 2026-06-01 18:43 Asia/Shanghai - M16 Stage 30 MPBO residual label specification audit

- 类型：offline diagnostic / label specification / leakage coverage heldout audit
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_stage30_label_spec_audit.py` 与 `tests/test_analyze_m16_mpbo_stage30_label_spec_audit.py`；运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python -m pytest tests/test_analyze_m16_mpbo_stage30_label_spec_audit.py -q`，结果 `3 passed`；随后运行 `PYTHONPATH=src:. python3 scripts/analyze_m16_mpbo_stage30_label_spec_audit.py --delta-diagnostic seed1665=runs/m16_stage15_observation_delta_diagnostic_1x100_seed1665 --delta-diagnostic seed1666=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1666 --delta-diagnostic seed1667=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1667 --out-dir runs/m16_stage30_mpbo_residual_label_spec_audit --label m16_stage30_mpbo_residual_label_spec_audit --overwrite`；最后运行 M16 targeted regression，结果 `65 passed, 1 warning`
- 配置：只读 Stage 15/17 observation-delta diagnostics；label specification 为 `reward_t == 0` rows 中 `future5_sum >= 0 and future5_bad == 0` 为 positive，否则 negative；禁止把 option/action/reason、delta labels、future1/future20 作为 label 输入
- 方法：label specification + leakage/coverage/heldout audit；生成离线 residual label dataset，检查 allowed context 与 forbidden option/reason feature sets 的 leave-seed / leave-agent / leave-targetkind 可预测性；不新增 rollout，不训练 PPO/MAPPO，不接入 runtime
- 场景：CAGE4 M16 offline diagnostic
- Seed：复用 seed1665、1666、1667 的已有 delta logs
- 持续时间：未记录
- 关键指标：raw rows `1485`，dataset rows `1075`，positive/negative `385/690`，positive run labels `3`，positive agents `5`，positive targets `56`，top positive profile rate `0.1558`，best allowed F1+ / balanced accuracy `0.7731/0.7181`，best forbidden F1+ / balanced accuracy `0.7731/0.6983`，`stage30_label_spec_gate=pass_to_residual_label_dataset_freeze`，`runtime_integration_gate=hold`
- 产物：`scripts/analyze_m16_mpbo_stage30_label_spec_audit.py`，`tests/test_analyze_m16_mpbo_stage30_label_spec_audit.py`，`runs/m16_stage30_mpbo_residual_label_spec_audit/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/04_experiments/m16_mission_objective_redesign_plan.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 30 只冻结离线 label specification 和 dataset，不放行 runtime/training。最高 F1+ 出现在 leave-targetkind traffic-edge，但 balanced accuracy 为 `0.5`，不是近满分 shortcut。
- 下一步：只允许围绕冻结 residual label dataset 做 offline calibration preflight 或 dataset/report specification；继续禁止 runtime integration、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。

## 2026-06-01 18:21 Asia/Shanghai - M16 Stage 29 MPBO residual counterfactual consistency audit

- 类型：offline diagnostic / tiny counterfactual consistency audit / residual label validation
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_stage29_counterfactual.py` 与 `tests/test_analyze_m16_mpbo_stage29_counterfactual.py`；运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python -m pytest tests/test_analyze_m16_mpbo_stage29_counterfactual.py -q`，结果 `4 passed`；随后运行 `PYTHONPATH=src:. python3 scripts/analyze_m16_mpbo_stage29_counterfactual.py --paired stage10_cap10=runs/m16_stage10_evalckpt_targetcap10_paired_counterfactual_1x100_seed1661/m16_paired_counterfactual_rows.csv --paired stage14_noalert_monitor=runs/m16_stage14_paired_noalert_monitor_1x100_seed1663/m16_paired_counterfactual_rows.csv --paired stage14_remedcool1=runs/m16_stage14_paired_remedcool1_1x100_seed1663/m16_paired_counterfactual_rows.csv --out-dir runs/m16_stage29_mpbo_residual_counterfactual_existing_logs --label m16_stage29_mpbo_residual_counterfactual_existing_logs --overwrite`；最后运行 M16 targeted regression，结果 `62 passed, 1 warning`
- 配置：复用 existing paired/counterfactual CSV；输入为 Stage 10 cap10 paired、Stage 14 no-alert Monitor paired、Stage 14 remediation cooldown paired；候选为 `reward_neutral_future5_safe_residual`
- 方法：tiny counterfactual consistency audit；筛选 baseline/candidate reward 均为 `0` 且 action/target 改变的 paired rows，检查 residual label flip 是否与 `future5_delta` 方向一致；不新增 rollout，不训练 PPO/MAPPO，不接入 runtime
- 场景：CAGE4 M16 offline diagnostic
- Seed：复用 seed1661、1663 的已有 paired 产物
- 持续时间：未记录
- 关键指标：sources `3`，pooled rows `1485`，pooled changed rows `674`，pooled reward-neutral changed rows `479`，pooled residual flip rows `45`，positive flips `40`，negative flips `5`，direction consistency rate `1.0`，mean future5 delta on flips `3.6667`，top flip transition `InvestigateHost->MonitorLocal`，`stage29_counterfactual_gate=pass_to_residual_label_specification`，`runtime_integration_gate=hold`
- 产物：`scripts/analyze_m16_mpbo_stage29_counterfactual.py`，`tests/test_analyze_m16_mpbo_stage29_counterfactual.py`，`runs/m16_stage29_mpbo_residual_counterfactual_existing_logs/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：正向证据集中在 `stage10_cap10`；`stage14_noalert_monitor` 和 `stage14_remedcool1` 均没有 residual flip，是重要边界。Stage 29 只放行 residual label specification，不放行 runtime/training。
- 下一步：只允许把 `reward_neutral_future5_safe_residual` 写成明确 label specification，并做更严格的低成本 leakage/coverage/heldout audit；继续禁止 runtime integration、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。

## 2026-06-01 18:02 Asia/Shanghai - M16 Stage 28 MPBO reward-neutral residual audit

- 类型：offline diagnostic / residual label audit / reward leakage refinement
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_stage28_residual.py` 与 `tests/test_analyze_m16_mpbo_stage28_residual.py`；运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python -m pytest tests/test_analyze_m16_mpbo_stage28_residual.py -q`，结果 `4 passed`；随后运行 `PYTHONPATH=src:. python3 scripts/analyze_m16_mpbo_stage28_residual.py --delta-diagnostic seed1665=runs/m16_stage15_observation_delta_diagnostic_1x100_seed1665 --delta-diagnostic seed1666=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1666 --delta-diagnostic seed1667=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1667 --out-dir runs/m16_stage28_mpbo_residual_existing_logs --label m16_stage28_mpbo_residual_existing_logs --overwrite`；最后运行 M16 targeted regression，结果 `58 passed, 1 warning`
- 配置：只读 Stage 15/17 observation-delta diagnostics；先筛选 `reward_t=0` reward-neutral rows，再审计 `reward_neutral_future5_safe_residual`、`reward_neutral_future1_safe_residual`、`reward_neutral_no_adverse_delta_residual`
- 方法：Stage 28 residual-label audit；检查 reward-neutral 子集内的正负样本、agent/target 覆盖、reward-only contrast、pre-action shortcut risk；不新增 rollout，不训练 PPO/MAPPO，不接入 runtime
- 场景：CAGE4 M16 offline diagnostic
- Seed：复用 seed1665、1666、1667 的已有日志
- 持续时间：未记录
- 关键指标：rows `1485`，reward-neutral rows `1075`，candidates `3`，pass candidates `2`，hold candidates `1`，`stage28_residual_gate=pass_to_tiny_counterfactual_consistency_for_selected_candidates`；`reward_neutral_future5_safe_residual` 为 385 positives / 690 negatives、3 positive run labels、5 agents、56 targets、best pre-action F1+ `0.4759`、best balanced accuracy `0.6280`、reward contrast `0.0`；`reward_neutral_future1_safe_residual` 为 1075 positives / 0 negatives，因 `insufficient_negative_rows` hold
- 产物：`scripts/analyze_m16_mpbo_stage28_residual.py`，`tests/test_analyze_m16_mpbo_stage28_residual.py`，`runs/m16_stage28_mpbo_residual_existing_logs/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：`reward_neutral_future5_safe_residual` 与 `reward_neutral_no_adverse_delta_residual` 在当前日志中等价，不能重复计为两个独立贡献。Stage 28 只放行 tiny counterfactual consistency audit，不放行 runtime/training。
- 下一步：只允许对 `reward_neutral_future5_safe_residual` 做 tiny counterfactual consistency audit；继续禁止 runtime integration、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。

## 2026-06-01 17:34 Asia/Shanghai - M16 Stage 27 Gate 24B MPBO shortcut and leakage audit

- 类型：offline diagnostic / shortcut audit / leakage audit
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_gate24b_shortcut.py` 与 `tests/test_analyze_m16_mpbo_gate24b_shortcut.py`；运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python -m pytest tests/test_analyze_m16_mpbo_gate24b_shortcut.py -q`，结果 `3 passed`；随后运行 `PYTHONPATH=src:. python3 scripts/analyze_m16_mpbo_gate24b_shortcut.py --delta-diagnostic seed1665=runs/m16_stage15_observation_delta_diagnostic_1x100_seed1665 --delta-diagnostic seed1666=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1666 --delta-diagnostic seed1667=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1667 --out-dir runs/m16_stage27_mpbo_gate24b_shortcut_existing_logs --label m16_stage27_mpbo_gate24b_shortcut_existing_logs --overwrite`；最后运行 M16 targeted regression，结果 `54 passed, 1 warning`
- 配置：只读 Stage 15/17 observation-delta diagnostics；候选固定为 `mission_safe_nonnegative_window`；审计 feature sets 包括 `full_pre_action`、`option_reason`、`option_only`、`reason_only`、`agent_targetkind`、`targetkind_only`
- 方法：Gate 24B shortcut/leakage audit；用 pre-action categorical features 做 leave-seed / leave-agent / leave-targetkind / leave-option-reason-pair 分类审计，并检查 profile concentration 与 reward-only contrast；不新增 rollout，不训练 PPO/MAPPO，不接入 runtime
- 场景：CAGE4 M16 offline diagnostic
- Seed：复用 seed1665、1666、1667 的已有日志
- 持续时间：未记录
- 关键指标：rows `1485`，positive/negative `385/1100`，best pre-action F1+ `0.7023`，best pre-action balanced accuracy `0.7240`，shortcut-like feature sets `none`，top profile rate `0.1717`，top positive profile rate `0.1558`，mean reward positive `0.0`，mean reward negative `-1.3591`，reward-only contrast `1.3591`，`gate24b_shortcut_gate=partial_requires_refinement_before_runtime`，`gate_reasons=reward_t_leakage_or_reward_only_contrast`
- 产物：`scripts/analyze_m16_mpbo_gate24b_shortcut.py`，`tests/test_analyze_m16_mpbo_gate24b_shortcut.py`，`runs/m16_stage27_mpbo_gate24b_shortcut_existing_logs/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 27 没有发现强 pre-action shortcut，这是正向信号；但候选仍与即时 reward 明显重合，因此不是 runtime/training Go。
- 下一步：只允许重定义或细化 `mission_safe_nonnegative_window`，降低 reward-only contrast，或做 tiny counterfactual consistency audit；继续禁止 runtime integration、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。

## 2026-06-01 17:15 Asia/Shanghai - M16 Stage 26 Gate 24A v2 MPBO candidate coverage audit

- 类型：offline diagnostic / coverage audit / shortcut preflight
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_gate24a_v2.py` 与 `tests/test_analyze_m16_mpbo_gate24a_v2.py`；运行 `PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python -m pytest tests/test_analyze_m16_mpbo_gate24a_v2.py -q`，结果 `3 passed`；随后运行 `python3 scripts/analyze_m16_mpbo_gate24a_v2.py --delta-diagnostic seed1665=runs/m16_stage15_observation_delta_diagnostic_1x100_seed1665 --delta-diagnostic seed1666=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1666 --delta-diagnostic seed1667=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1667 --state-diagnostic stage13=runs/m16_stage13_observation_state_label_diagnostic_1x100_seed1662 --state-diagnostic stage14=runs/m16_stage14_observation_state_label_diagnostic_1x100_seed1663 --out-dir runs/m16_stage26_mpbo_gate24a_v2_existing_logs --label m16_stage26_mpbo_gate24a_v2_existing_logs --overwrite`；最后运行 M16 targeted regression，结果 `51 passed, 1 warning`
- 配置：只读 Stage 15/17 observation-delta diagnostics 与 Stage 13/14 observation-state diagnostics；审计 Stage 25 通过 feasibility 的两个候选：`mission_safe_nonnegative_window` 与 `coordination_diversity_proxy`
- 方法：Gate 24A v2 coverage / shortcut preflight；检查正负样本、positive run labels、agent/target 覆盖、top target/option concentration、leave-seed/leave-agent support 与 future5 separation；不新增 rollout，不训练 PPO/MAPPO，不接入 runtime
- 场景：CAGE4 M16 offline diagnostic
- Seed：复用 seed1665、1666、1667、1662、1663 的已有日志
- 持续时间：未记录
- 关键指标：delta rows `1485`，state rows `1980`，candidates `2`，pass candidates `1`，partial candidates `1`，hold candidates `0`，`mpbo_gate24a_v2_gate=pass_to_gate24b_for_selected_candidates`，`runtime_integration_gate=hold`；`mission_safe_nonnegative_window` 为 385 positives / 1100 negatives、3 positive run labels、5 agents、56 targets、future5 gap `6.7727`，gate `pass_to_gate24b_shortcut_leakage_audit`；`coordination_diversity_proxy` 为 222 positives / 1378 negatives、2 positive run labels、5 agents、66 targets、future5 gap `2.0232`，gate `partial_needs_v2_refinement`
- 产物：`scripts/analyze_m16_mpbo_gate24a_v2.py`，`tests/test_analyze_m16_mpbo_gate24a_v2.py`，`runs/m16_stage26_mpbo_gate24a_v2_existing_logs/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 26 只放行 `mission_safe_nonnegative_window` 进入 Gate 24B shortcut/leakage audit。`coordination_diversity_proxy` 因 positive run label 覆盖不足暂不放行。该结果不是 runtime/training Go。
- 下一步：只允许对 `mission_safe_nonnegative_window` 做 Gate 24B shortcut/leakage audit；继续禁止 runtime integration、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 或 official-style evaluation。

## 2026-06-01 17:01 Asia/Shanghai - M16 Stage 25 MPBO v2 feasibility audit

- 类型：offline diagnostic / objective redesign feasibility / proxy audit
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_v2_feasibility.py` 与 `tests/test_analyze_m16_mpbo_v2_feasibility.py`；运行 `python -m pytest tests/test_analyze_m16_mpbo_v2_feasibility.py -q`，结果 `3 passed`；随后运行 `python3 scripts/analyze_m16_mpbo_v2_feasibility.py --delta-diagnostic seed1665=runs/m16_stage15_observation_delta_diagnostic_1x100_seed1665 --delta-diagnostic seed1666=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1666 --delta-diagnostic seed1667=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1667 --state-diagnostic stage13=runs/m16_stage13_observation_state_label_diagnostic_1x100_seed1662 --state-diagnostic stage14=runs/m16_stage14_observation_state_label_diagnostic_1x100_seed1663 --out-dir runs/m16_stage25_mpbo_v2_feasibility_existing_logs --label m16_stage25_mpbo_v2_feasibility_existing_logs --overwrite`；最后运行 M16 targeted regression，结果 `48 passed, 1 warning`
- 配置：只读 Stage 15/17 observation-delta diagnostics 与 Stage 13/14 observation-state diagnostics；审计 v2 candidates：`mission_safe_nonnegative_window`、`threat_reduction_not_rule_locked`、`traffic_control_contrast`、`information_gain_contrast`、`coordination_diversity_proxy`
- 方法：Stage 25 MPBO v2 feasibility audit；检查 v2 候选是否具备正负样本、agent/target 覆盖、是否被 option/action/reason shortcut 支配；不新增 rollout，不训练 PPO/MAPPO，不接入 runtime
- 场景：CAGE4 M16 offline diagnostic
- Seed：复用 seed1665、1666、1667、1662、1663 的已有日志
- 持续时间：未记录
- 关键指标：delta rows `1485`，state rows `1980`，candidates `5`，pass candidates `2`，partial candidates `2`，hold candidates `1`，`mpbo_v2_feasibility_gate=candidate_components_found_for_gate24a_v2`，`runtime_integration_gate=hold`
- 产物：`scripts/analyze_m16_mpbo_v2_feasibility.py`，`tests/test_analyze_m16_mpbo_v2_feasibility.py`，`runs/m16_stage25_mpbo_v2_feasibility_existing_logs/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：`mission_safe_nonnegative_window` 与 `coordination_diversity_proxy` 达到 `candidate_for_gate24a_v2`，但仍是 proxy，不是训练标签。`traffic_control_contrast` 和 `information_gain_contrast` 仍有 shortcut risk，`threat_reduction_not_rule_locked` 无非规则正例。
- 下一步：只允许对两个 v2 candidate 执行 Gate 24A v2 schema/shortcut/coverage 复核；继续禁止 Gate 24B、runtime integration、trigger-head training、MAPPO/PPO 或 `2/5/100 x 500`。

## 2026-06-01 16:48 Asia/Shanghai - M16 Gate 24A MPBO schema and coverage audit

- 类型：offline diagnostic / schema coverage / objective preflight
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_mpbo_schema_coverage.py` 与 `tests/test_analyze_m16_mpbo_schema_coverage.py`；运行 `python -m pytest tests/test_analyze_m16_mpbo_schema_coverage.py -q`，结果 `3 passed`；随后运行 `python3 scripts/analyze_m16_mpbo_schema_coverage.py --delta-diagnostic seed1665=runs/m16_stage15_observation_delta_diagnostic_1x100_seed1665 --delta-diagnostic seed1666=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1666 --delta-diagnostic seed1667=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1667 --state-diagnostic stage13=runs/m16_stage13_observation_state_label_diagnostic_1x100_seed1662 --state-diagnostic stage14=runs/m16_stage14_observation_state_label_diagnostic_1x100_seed1663 --out-dir runs/m16_stage24_mpbo_schema_coverage_existing_logs --label m16_stage24_mpbo_schema_coverage_existing_logs --overwrite`；最后运行 M16 targeted regression，结果 `45 passed, 1 warning`
- 配置：只读 Stage 15/17 observation-delta diagnostics 与 Stage 13/14 observation-state diagnostics；MPBO 组件为 `mission_service_stability`、`threat_reduction_progress`、`traffic_risk_control`、`information_gain_value`、`coordination_balance`
- 方法：Gate 24A schema and coverage audit；检查组件是否可计算、正负样本是否足够、是否被 option/action/reason/agent/target shortcut 支配；不新增 rollout，不训练 PPO/MAPPO，不接入 runtime
- 场景：CAGE4 M16 offline diagnostic
- Seed：复用 seed1665、1666、1667、1662、1663 的已有日志
- 持续时间：未记录
- 关键指标：delta rows `1485`，state rows `1980`，components `5`，computable components `5`，pass components `0`，partial components `5`，hold components `0`，`mpbo_schema_coverage_gate=partial_redesign_required_before_shortcut_audit`，`runtime_integration_gate=hold`
- 产物：`scripts/analyze_m16_mpbo_schema_coverage.py`，`tests/test_analyze_m16_mpbo_schema_coverage.py`，`runs/m16_stage24_mpbo_schema_coverage_existing_logs/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：五个 MPBO 组件都能在现有日志上部分计算，但没有一个通过 Gate 24A。`threat_reduction_progress` 与 `information_gain_value` 被 option/action/reason 完全支配；`mission_service_stability`、`traffic_risk_control`、`coordination_balance` 正负样本不完整。
- 下一步：不得进入 Gate 24B、runtime integration、trigger-head training、MAPPO/PPO 或 `2/5/100 x 500`。应先修改 MPBO 组件定义、补足 mission/coordination 语义字段，或设计更明确的 tiny logging gate。

## 2026-06-01 16:28 Asia/Shanghai - M16 Stage 24 mission-aware objective redesign plan

- 类型：design / offline gate planning / objective redesign
- 状态：已完成
- 命令：新增 `docs/04_experiments/m16_mission_objective_redesign_plan.md`；未运行训练、rollout、PPO/MAPPO 或 `2/5/100 x 500`
- 配置：基于 Stage 18-23 closure evidence；明确禁止继续沿当前 auxiliary/objective 分支调 head 或挖同一失败日志
- 方法：设计 Mission-Progress Balanced Objective (MPBO) objective family；定义 `mission_service_stability`、`threat_reduction_progress`、`traffic_risk_control`、`information_gain_value`、`coordination_balance` 五个组件；制定 Gate 24A/24B/24C 的低成本验证路线
- 场景：CAGE4 M16 design gate
- Seed：不适用
- 持续时间：未记录
- 关键指标：无数值实验；设计结论为 `runtime_integration_gate=hold`，`training_gate=hold`，`large_evaluation_gate=hold`；只允许下一步 Gate 24A schema and coverage audit
- 产物：`docs/04_experiments/m16_mission_objective_redesign_plan.md`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：MPBO 不是单个二分类标签，而是 mission-progress 向量；其设计边界是避免 `option+reason` 规则耦合、固定 agent/target shortcut、单一 traffic-edge 小格子和 reward-only 短窗口标签。
- 下一步：实现 Gate 24A：`scripts/analyze_m16_mpbo_schema_coverage.py`、`tests/test_analyze_m16_mpbo_schema_coverage.py`、`runs/m16_stage24_mpbo_schema_coverage_existing_logs/`；仍不训练、不接入 runtime、不放大评估。

## 2026-06-01 16:15 Asia/Shanghai - M16 Stage 23 auxiliary/objective branch closure audit

- 类型：offline diagnostic / branch closure audit / decision gate
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_auxiliary_branch_closure.py` 与 `tests/test_analyze_m16_auxiliary_branch_closure.py`；运行 `python -m pytest tests/test_analyze_m16_auxiliary_branch_closure.py -q`，结果 `2 passed`；随后运行 `scripts/analyze_m16_auxiliary_branch_closure.py --out-dir runs/m16_stage23_auxiliary_objective_branch_closure_audit --label m16_stage23_auxiliary_objective_branch_closure_audit --overwrite`；最后运行 M16 targeted regression，结果 `42 passed, 1 warning`
- 配置：只读 Stage 18 auxiliary-head summary、Stage 19 三组 feature ablation summary、Stage 20 family-transfer summary、Stage 21 state-objective inventory summary、Stage 22 traffic-objective transfer summary
- 方法：离线 branch closure audit；把 Stage 18-22 的 gate、runtime gate、positive evidence 和 blocking evidence 统一成 evidence table；不新增 rollout，不训练 PPO/MAPPO，不接入 runtime
- 场景：CAGE4 M16 offline diagnostic / decision gate
- Seed：复用 seed1665、1666、1667 的既有离线产物
- 持续时间：未记录
- 关键指标：evidence rows `5`，positive evidence count `2`，blocking evidence count `4`，runtime hold count `5`，`branch_closure_gate=close_auxiliary_objective_branch_as_no_go_boundary`，`runtime_integration_gate=hold`，`training_gate=hold`，`large_evaluation_gate=hold`，`recommended_next_action=stop_current_auxiliary_objective_branch_and_redesign_mission_aware_objective`
- 产物：`scripts/analyze_m16_auxiliary_branch_closure.py`，`tests/test_analyze_m16_auxiliary_branch_closure.py`，`runs/m16_stage23_auxiliary_objective_branch_closure_audit/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 23 判定当前 auxiliary/objective 子分支应作为 No-Go/boundary evidence 收敛。Stage 18-22 说明 labels 可离线学习，但规则耦合、跨 family 不迁移，唯一 state-derived traffic 线索也不跨 agent/target。
- 下一步：不再沿当前 auxiliary/objective 分支继续调 head 或挖相同日志。若继续 M16，应重新设计 mission-aware objective；继续禁止 runtime auxiliary head、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 和 official-style evaluation。

## 2026-06-01 15:59 Asia/Shanghai - M16 Stage 22 traffic objective transfer audit

- 类型：offline diagnostic / transfer audit / coverage audit
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_traffic_objective_transfer.py` 与 `tests/test_analyze_m16_traffic_objective_transfer.py`；运行 `python -m pytest tests/test_analyze_m16_traffic_objective_transfer.py -q`，结果 `2 passed`；随后运行 `scripts/analyze_m16_traffic_objective_transfer.py --diagnostic seed1665=runs/m16_stage15_observation_delta_diagnostic_1x100_seed1665 --diagnostic seed1666=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1666 --diagnostic seed1667=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1667 --out-dir runs/m16_stage22_traffic_objective_transfer_audit_3x1x100_seed1665_1667 --label m16_stage22_traffic_objective_transfer_audit_3x1x100_seed1665_1667 --overwrite`；最后运行 M16 targeted regression，结果 `40 passed, 1 warning`
- 配置：只读 Stage 15/17 observation-delta rows；objective 为 `blockable_noncritical_edge_resolved`；只审计 `target_kind=traffic_edge` rows；leave-agent-out 与 leave-target-out 门槛为 heldout rows >= 20、heldout positives >= 5、rate gap <= 0.25
- 方法：离线 traffic objective transfer / coverage audit；复核 Stage 21 的 `traffic_edge|blue_agent_1/3` 线索是否跨 agent 和 target 稳定；不新增 rollout，不训练 PPO/MAPPO，不接入 runtime
- 场景：CAGE4 M16 offline diagnostic
- Seed：复用 seed1665、1666、1667 的已有 observation-delta diagnostics
- 持续时间：未记录
- 关键指标：raw rows `1485`，traffic rows `255`，traffic positive rows `69`，traffic positive rate `0.2706`，agent profiles `5`，target profiles `23`，transfer rows `28`，leave-agent-out passes `0`，leave-target-out passes `0`，`traffic_objective_transfer_gate=hold_insufficient_agent_target_transfer`，`runtime_integration_gate=hold`
- 产物：`scripts/analyze_m16_traffic_objective_transfer.py`，`tests/test_analyze_m16_traffic_objective_transfer.py`，`runs/m16_stage22_traffic_objective_transfer_audit_3x1x100_seed1665_1667/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：`blue_agent_1` 与 `blue_agent_3` 均为 21/21 positives，但 leave-agent-out rate gap 为 `0.7949`；`blue_agent_0` 与 `blue_agent_2` 正例率分别只有 `0.0294` 与 `0.0645`。target-level 正例多为 3-row 小格子，不能提供 held-out target 泛化证据。
- 下一步：继续禁止 runtime auxiliary head、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 和 official-style evaluation。M16 auxiliary/objective 分支应收敛为负结果/边界诊断，或重新设计不依赖固定 agent/target 覆盖偏差的 objective。

## 2026-06-01 15:48 Asia/Shanghai - M16 Stage 21 state-derived objective inventory

- 类型：offline diagnostic / objective inventory / rule-proxy audit
- 状态：已完成
- 命令：新增并修正 `scripts/analyze_m16_state_objective_inventory.py` 与 `tests/test_analyze_m16_state_objective_inventory.py`；运行 `python -m pytest tests/test_analyze_m16_state_objective_inventory.py -q`，结果 `3 passed`；随后运行 `scripts/analyze_m16_state_objective_inventory.py --diagnostic seed1665=runs/m16_stage15_observation_delta_diagnostic_1x100_seed1665 --diagnostic seed1666=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1666 --diagnostic seed1667=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1667 --out-dir runs/m16_stage21_state_objective_inventory_3x1x100_seed1665_1667 --label m16_stage21_state_objective_inventory_3x1x100_seed1665_1667 --overwrite`；最后运行 M16 targeted regression，结果 `38 passed, 1 warning`
- 配置：只读 Stage 15/17 observation-delta rows；feature sets 为 `target_kind`、`selected_option`、`selected_action_type`、`agent`、`option_targetkind`、`action_targetkind`、`targetkind_agent`；deployable state gate 只允许 `target_kind` / `targetkind_agent`，并排除 action/option/reason 耦合特征与纯负例 objective
- 方法：离线 state-derived objective inventory；区分 local/promotable profile、action/rule proxy、context-only profile 和 deployable state-only candidate；不新增 rollout，不训练 PPO/MAPPO，不接入 runtime
- 场景：CAGE4 M16 offline diagnostic
- Seed：复用 seed1665、1666、1667 的已有 observation-delta diagnostics
- 持续时间：未记录
- 关键指标：rows `1485`，profiles `203`，local candidates `120`，promotable candidates `120`，non-rule promotable candidates `120`，state-only promotable candidates `44`，action/rule-coupled promotable candidates `64`，context-only promotable candidates `12`，deployable state candidates `4`；objective positive rows 为 `host_alert_cleared=174`、`blockable_noncritical_edge_resolved=69`、`any_desired_state_delta=243`、`future5_nonnegative=385`，`mission_repair_edge_resolved` 与 `future20_nonnegative` 均为 `0`；`state_objective_gate=candidate_found_hold_for_manual_review`，`runtime_integration_gate=hold`
- 产物：`scripts/analyze_m16_state_objective_inventory.py`，`tests/test_analyze_m16_state_objective_inventory.py`，`runs/m16_stage21_state_objective_inventory_3x1x100_seed1665_1667/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：4 个 deployable state candidates 均为 `targetkind_agent=traffic_edge|blue_agent_1/3` 上的 `blockable_noncritical_edge_resolved` / `any_desired_state_delta`，每个 21 rows、positive rate `1.0`、3 run ids / 3 episode units / 7 targets。它们是窄 traffic objective 线索，不是 runtime training Go。
- 下一步：继续禁止 runtime auxiliary head、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 和 official-style evaluation。若继续 M16，应先围绕 traffic-edge + agent 小线索做更严格的 held-out target/agent、coverage 和 mission-aware traffic objective 验证，或把 auxiliary/objective 分支收敛为负结果/边界诊断。

## 2026-06-01 15:08 Asia/Shanghai - M16 Stage 20 delta family-transfer audit

- 类型：offline diagnostic / cross-family generalization audit
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_delta_family_transfer.py` 与 `tests/test_analyze_m16_delta_family_transfer.py`；运行 `python -m pytest tests/test_analyze_m16_delta_family_transfer.py -q`；随后运行 `scripts/analyze_m16_delta_family_transfer.py --dataset runs/m16_stage18_delta_auxiliary_head_preflight_3x1x100_seed1665_1667/m16_delta_auxiliary_head_dataset.csv --out-dir runs/m16_stage20_delta_family_transfer_audit_3x1x100_seed1665_1667 --label m16_stage20_delta_family_transfer_audit_3x1x100_seed1665_1667 --overwrite`；最后运行 M16 targeted regression `35 passed, 1 warning`
- 配置：只读 Stage 18 dataset CSV；families 为 `host_remediation_probe`（`RemoveUserCompromise|host_alert` 正例 + `InvestigateHost|no_host_alert` 负例）和 `traffic_block`（`BlockRiskyTraffic|blockable_noncritical_edge` 正例 + `BlockRiskyTraffic|no_blockable_noncritical_edge` 负例）；feature sets 为 `full`、`no_evidence`、`reason_only`、`option_only`
- 方法：离线 train-on-one-family / test-on-other-family transfer audit；检查 auxiliary head 是否能跨 remediation/probe 与 traffic-block 两类标签泛化；不新增 rollout，不训练 PPO/MAPPO，不接入 runtime
- 场景：CAGE4 M16 offline diagnostic
- Seed：复用 seed1665、1666、1667 的已有 observation-delta diagnostics
- 持续时间：未记录
- 关键指标：新增测试 `2 passed`；M16 targeted regression `35 passed, 1 warning`；family rows `1463`，unknown rows `0`；`host_remediation_probe` rows `1210`，positive/negative `174/1036`；`traffic_block` rows `253`，positive/negative `69/184`；所有 transfer 的 unseen option+reason rate `1.0`；best logistic F1+ `0.4286`，best balanced accuracy `0.5`；mean logistic F1+ `0.2040`，mean balanced accuracy `0.4059`；`family_transfer_gate=hold`，`runtime_integration_gate=hold`
- 产物：`scripts/analyze_m16_delta_family_transfer.py`，`tests/test_analyze_m16_delta_family_transfer.py`，`runs/m16_stage20_delta_family_transfer_audit_3x1x100_seed1665_1667/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 20 证明 auxiliary head 的 Stage 18/19 证据不能跨 label family 迁移；它学习的是局部规则族，不是跨 option family 的共享控制抽象。
- 下一步：继续禁止 runtime auxiliary head、trigger-head training、MAPPO/PPO、`2/5/100 x 500` 和 official-style evaluation。若继续 M16，应重新构造不依赖 option+reason 的 state-derived outcome objective，或把当前 auxiliary 分支收敛为负结果/边界诊断。

## 2026-06-01 14:45 Asia/Shanghai - M16 Stage 19 delta auxiliary-head feature ablation audit

- 类型：offline diagnostic / feature ablation / rule-dependency audit
- 状态：已完成
- 命令：修正 `scripts/analyze_m16_delta_auxiliary_head.py` 的 summary 文案，使其可用于 Stage 18/19 共用离线诊断；运行 `python -m pytest tests/test_analyze_m16_delta_auxiliary_head.py -q`；随后在同一 Stage15/17 delta dataset 上运行三组离线消融：`m16_stage19_delta_aux_ablation_no_evidence_3x1x100_seed1665_1667` 使用 `selected_option, selected_action_type, target_kind, agent`；`m16_stage19_delta_aux_ablation_reason_only_3x1x100_seed1665_1667` 只使用 `evidence_reason`；`m16_stage19_delta_aux_ablation_option_only_3x1x100_seed1665_1667` 只使用 `selected_option`
- 配置：只读 Stage 15/17 observation-delta rows；同 Stage 18 promoted positive/negative groups；不新增 rollout，不训练 PPO/MAPPO，不接入 runtime
- 方法：离线特征消融与规则依赖审计；检查 Stage 18 满分是否来自 `evidence_reason` / option-reason 规则分离，而不是可泛化策略机制
- 场景：CAGE4 M16 offline diagnostic
- Seed：复用 seed1665、1666、1667 的已有 observation-delta diagnostics
- 持续时间：未记录
- 关键指标：单元测试 `3 passed`；no-evidence logistic accuracy/F1+/balanced accuracy/AUROC 为 `0.9938/0.9807/0.9811/0.9977`，低于 rule baseline `1.0`；reason-only 为 `1.0/1.0/1.0/1.0`，与 rule baseline 完全一致；option-only 为 `0.8743/0.7216/0.9247/0.9780`，offline gate `hold`
- 产物：`runs/m16_stage19_delta_aux_ablation_no_evidence_3x1x100_seed1665_1667/`，`runs/m16_stage19_delta_aux_ablation_reason_only_3x1x100_seed1665_1667/`，`runs/m16_stage19_delta_aux_ablation_option_only_3x1x100_seed1665_1667/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 19 证明 Stage 18 的可学习性主要来自 `evidence_reason` 的规则可分性；这强化了 runtime Hold，而不是解锁 auxiliary-head integration。
- 下一步：不得启动 runtime auxiliary head、trigger-head training、MAPPO/PPO 或 `2/5/100 x 500`。若继续 M16，应先构造更强离线验证，例如 held-out reason/group split、去掉 rule fields 后仍能预测的 state-derived labels，或重新定义不由 option+reason 直接决定的 outcome objective。

## 2026-06-01 14:25 Asia/Shanghai - M16 Stage 18 offline delta auxiliary-head preflight

- 类型：offline diagnostic / auxiliary-head preflight
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_delta_auxiliary_head.py` 与 `tests/test_analyze_m16_delta_auxiliary_head.py`；运行 `python -m pytest tests/test_analyze_m16_delta_auxiliary_head.py -q`；运行 M16 targeted regression `python -m pytest tests/test_analyze_m16_delta_auxiliary_head.py tests/test_analyze_m16_delta_label_quality.py tests/test_analyze_m16_observation_delta.py tests/test_m16_observation_delta_logging.py tests/test_m16_micro_counterfactual_overrides.py tests/test_analyze_m16_observation_state_labels.py tests/test_m16_observation_state_logging.py tests/test_m16_options.py tests/test_m16_bc_policy.py tests/test_action_catalog.py -q`；随后执行 `scripts/analyze_m16_delta_auxiliary_head.py --diagnostic seed1665=runs/m16_stage15_observation_delta_diagnostic_1x100_seed1665 --diagnostic seed1666=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1666 --diagnostic seed1667=runs/m16_stage17_observation_delta_diagnostic_1x100_seed1667 --out-dir runs/m16_stage18_delta_auxiliary_head_preflight_3x1x100_seed1665_1667 --label m16_stage18_delta_auxiliary_head_preflight_3x1x100_seed1665_1667 --overwrite`
- 配置：只读 Stage 15/17 observation-delta rows；promoted positive groups 为 `RemoveUserCompromise|host_alert` 和 `BlockRiskyTraffic|blockable_noncritical_edge`；promoted negative groups 为 `BlockRiskyTraffic|no_blockable_noncritical_edge` 和 `InvestigateHost|no_host_alert`；输入特征仅用 pre-action categorical columns：`selected_option`、`selected_action_type`、`evidence_reason`、`target_kind`、`agent`
- 方法：离线 one-hot logistic auxiliary head preflight；leave-one-run-out held-out seed 验证；对比 majority baseline 与 option+reason rule baseline；不读取 post-delta 作为特征，不训练 PPO/MAPPO，不接入 runtime
- 场景：CAGE4 M16 offline diagnostic
- Seed：复用 seed1665、1666、1667 的已有 observation-delta diagnostics
- 持续时间：未记录
- 关键指标：新增测试 `3 passed`；M16 targeted regression `33 passed, 1 warning`；raw rows `1485`，dataset rows `1463`，positive rows `243`，negative rows `1220`；excluded discovery rows `20`，excluded positive-group-not-desired rows `2`；logistic auxiliary head leave-one-run-out mean accuracy/F1+/balanced accuracy/AUROC 均为 `1.0`；option+reason rule baseline 同样均为 `1.0`；majority baseline accuracy `0.8338` 但 F1+ `0.0`；`offline_auxiliary_head_gate=pass`，`runtime_integration_gate=hold`，`value_added_vs_rule_baseline=matches_rule_baseline_no_added_value`
- 产物：`scripts/analyze_m16_delta_auxiliary_head.py`，`tests/test_analyze_m16_delta_auxiliary_head.py`，`runs/m16_stage18_delta_auxiliary_head_preflight_3x1x100_seed1665_1667/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 18 证明 Stage 17 promoted labels 可被很小的离线 head 跨 seed 复现，但 head 与显式 option+reason rule baseline 完全打平，因此没有证明可训练 head 带来超越规则的算法增益。
- 下一步：M16 不进入 runtime auxiliary head、trigger-head training、MAPPO/PPO 或 `2/5/100 x 500`。若继续 M16，只允许做更严格的离线价值检查：例如去掉 `evidence_reason` 的 ablation、加入更难的 cross-run/held-out reason split、或先构造不由 option+reason 直接决定的 outcome labels。

## 2026-06-01 13:59 Asia/Shanghai - M16 Stage 17 multi-seed observation-delta promotion gate

- 类型：evaluation / offline diagnostic
- 状态：已完成
- 命令：运行两个同 checkpoint `1 x 100` eval-only observation-delta seeds：`scripts/train_m16_bc.py --eval-checkpoint runs/m16_stage10_paired_nocap_smoke_1x100_seed1660/checkpoint.pt ... --seed 1666 --run-id m16_stage17_obsdelta_base_1x100_seed1666 --log-observation-delta` 和 seed `1667`；随后对两组 run 分别执行 `scripts/analyze_m16_observation_delta.py`；最后合并 Stage15 seed1665 + Stage17 seed1666/1667 执行 `scripts/analyze_m16_delta_label_quality.py --diagnostic seed1665=... --diagnostic seed1666=... --diagnostic seed1667=... --out-dir runs/m16_stage17_delta_label_quality_gate_3x1x100_seed1665_1667 ...`
- 配置：同 Stage 10 checkpoint eval-only；soft evidence option prior；`1 x 100`；`--log-observation-delta`；label promote 仍要求 min rows 20、clean rate 0.95、max opposite 0.05、至少 2 run ids 和 2 episode units
- 方法：极小 multi-seed / multi-episode observation-delta diagnostic；验证 Stage 16 local labels 是否复现并晋升；不重新训练，不运行 MAPPO，不扩大到 `500 steps`
- 场景：CAGE4 M16 low-cost eval
- Seed：1666、1667；合并 seed1665、1666、1667
- 持续时间：未记录
- 关键指标：seed1666 score `-54.0`，invalid/critical `0.0/0.0`，desired delta rate `0.1919`；seed1667 score `-159.0`，invalid/critical `0.0/0.0`，desired delta rate `0.1657`；merged gate rows `1485`，local candidate groups `10`，promotable candidate groups `10`，promotable positive groups `5`，promotable negative groups `5`，label training gate `go_to_tiny_auxiliary_head`；targeted regression `30 passed, 1 warning`
- 产物：`runs/m16_stage17_obsdelta_base_1x100_seed1666/`，`runs/m16_stage17_obsdelta_base_1x100_seed1667/`，`runs/m16_stage17_observation_delta_diagnostic_1x100_seed1666/`，`runs/m16_stage17_observation_delta_diagnostic_1x100_seed1667/`，`runs/m16_stage17_delta_label_quality_gate_3x1x100_seed1665_1667/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 17 是 label-promotion Go，不是 policy-training Go。它允许进入 tiny auxiliary-head preflight，但不能直接把 head 接入 runtime 或启动 MAPPO。
- 下一步：只允许做离线 tiny auxiliary-head dataset/preflight；继续禁止 closed-loop trigger-head training、MAPPO、`2/5/100 x 500` 和 official-style evaluation。


## 2026-06-01 13:50 Asia/Shanghai - M16 Stage 16 delta label-quality gate

- 类型：offline diagnostic
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_delta_label_quality.py` 与 `tests/test_analyze_m16_delta_label_quality.py`；运行 `python -m pytest tests/test_analyze_m16_delta_label_quality.py tests/test_analyze_m16_observation_delta.py tests/test_m16_observation_delta_logging.py -q`；随后运行 `scripts/analyze_m16_delta_label_quality.py --diagnostic stage15=runs/m16_stage15_observation_delta_diagnostic_1x100_seed1665 --out-dir runs/m16_stage16_delta_label_quality_gate_stage15_seed1665 --label m16_stage16_delta_label_quality_gate_stage15_seed1665 --min-group-rows 20 --clean-rate-threshold 0.95 --max-opposite-rate 0.05 --min-runs-for-promote 2 --min-episodes-for-promote 2 --overwrite`
- 配置：只读 Stage 15 observation-delta diagnostic；feature sets 为 `option_reason_targetkind`、`option_reason`、`option_targetkind`；local clean threshold `0.95`；promote 需要至少 2 runs 和 2 episode units
- 方法：M16 Stage 16 label-quality gate；区分 local clean labels 与 promotable training labels；不新增 rollout，不训练 policy，不运行 MAPPO
- 场景：CAGE4 M16 offline diagnostic
- Seed：复用 Stage 15 seed1665
- 持续时间：未记录
- 关键指标：新增小测试 `7 passed`；M16 targeted regression `30 passed, 1 warning`；gate rows `495`，groups `11`，local candidate groups `10`，promotable candidate groups `0`，local positive groups `5`，local negative groups `5`，local discovery groups `0`，label training gate `hold`
- 产物：`scripts/analyze_m16_delta_label_quality.py`，`tests/test_analyze_m16_delta_label_quality.py`，`runs/m16_stage16_delta_label_quality_gate_stage15_seed1665/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 16 证明 Stage 15 labels 有本地解释价值，但不具备训练晋升证据。当前最大限制不是 label purity，而是单 run / 单 episode 支持太弱。
- 下一步：如继续 M16，只允许补充极小 multi-seed / multi-episode observation-delta diagnostic；继续禁止 trigger-head training、MAPPO、`2/5/100 x 500` 和 official-style evaluation。


## 2026-06-01 13:32 Asia/Shanghai - M16 Stage 15 observation-delta auxiliary outcome diagnostic

- 类型：evaluation / offline diagnostic
- 状态：已完成
- 命令：新增 `scripts/analyze_m16_observation_delta.py` 与 `tests/test_analyze_m16_observation_delta.py`；运行 `python -m pytest tests/test_analyze_m16_observation_delta.py tests/test_m16_observation_delta_logging.py -q`；随后运行 `scripts/train_m16_bc.py --trace runs/m16_stage2_heuristic_option_trace_rich_fixed_1x500_seed1613/m16_option_trace.jsonl --eval-checkpoint runs/m16_stage10_paired_nocap_smoke_1x100_seed1660/checkpoint.pt --option-trigger-mode soft_evidence --evidence-bonus 0.25 --no-evidence-penalty 1.0 --investigate-no-alert-penalty 0.5 --eval-episodes 1 --eval-steps 100 --seed 1665 --run-id m16_stage15_obsdelta_base_1x100_seed1665 --overwrite --log-observation-delta`；最后运行 `scripts/analyze_m16_observation_delta.py --run base=runs/m16_stage15_obsdelta_base_1x100_seed1665 --out-dir runs/m16_stage15_observation_delta_diagnostic_1x100_seed1665 --label m16_stage15_observation_delta_diagnostic_1x100_seed1665 --overwrite`
- 配置：同 Stage 10 checkpoint eval-only；soft evidence option prior；新增 observation-delta logging；`1 x 100`
- 方法：action-consistent observation-delta auxiliary outcome diagnostic；记录 action 前后目标状态，离线统计 desired block、desired remediation、discovery、neutral 与 adverse labels；不重新训练，不运行 MAPPO，不扩大评估
- 场景：CAGE4 M16 low-cost eval
- Seed：1665
- 持续时间：未记录
- 关键指标：新增小测试 `5 passed`；M16 targeted regression `28 passed, 1 warning`；eval score `-86.0`，mean total return `-430.0`，invalid/critical `0.0/0.0`，option distribution `Investigate=364, BlockRisky=88, Remove=43`；diagnostic rows `495`，missing delta rows `0`，desired delta rate `0.1333`，discovery delta rate `0.0061`，adverse delta rate `0.0`，neutral delta rate `0.8606`；delta labels `neutral=426, desired_remediation=43, desired_block=23, discovery=3`
- 产物：`scripts/train_m16_bc.py`，`scripts/analyze_m16_observation_delta.py`，`tests/test_m16_observation_delta_logging.py`，`tests/test_analyze_m16_observation_delta.py`，`runs/m16_stage15_obsdelta_base_1x100_seed1665/`，`runs/m16_stage15_observation_delta_diagnostic_1x100_seed1665/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 15 工程链路 Go，auxiliary outcome signal partial Go，但 label-training 继续 Hold。state-delta 能识别真实 block/remediation 成功，但 no-alert observe/discovery 正例极少，neutral 占比过高。
- 下一步：只允许做离线 label-quality gate 或非常小的 `1 x 100` 对照日志补充；继续禁止 `2/5/100 x 500`、trigger-head training、MAPPO 和 official-style evaluation。

## 2026-06-01 13:12 Asia/Shanghai - M16 Stage 14 strict paired micro-counterfactual

- 类型：evaluation / offline diagnostic
- 状态：已完成
- 命令：targeted tests `python -m pytest tests/test_m16_micro_counterfactual_overrides.py tests/test_analyze_m16_observation_state_labels.py tests/test_m16_observation_state_logging.py tests/test_analyze_m16_paired_counterfactual.py tests/test_m16_options.py tests/test_m16_bc_policy.py tests/test_action_catalog.py -q`；随后运行同 checkpoint/seed `1 x 100` 三组 eval-only：baseline、`--force-no-alert-investigate-to-monitor`、`--max-alert-remediation-per-target 1`；再运行 `scripts/analyze_m16_paired_counterfactual.py` 和 `scripts/analyze_m16_observation_state_labels.py`
- 配置：Stage 10 checkpoint；seed 1663；soft evidence option prior；`1 x 100`；`--log-observation-state`；仅改变 micro-counterfactual 开关
- 方法：strict paired micro-counterfactual；同 checkpoint/seed 下比较 no-alert Analyse vs Monitor，以及 repeated alert remediation vs Monitor cooldown；不重新训练，不运行 MAPPO，不扩大评估
- 场景：CAGE4 M16 low-cost eval
- Seed：1663
- 持续时间：未记录
- 关键指标：targeted tests `24 passed, 1 warning`；三组 score 均为 `-22.0`；no-alert Monitor changed rows `357`，score delta `0.0`，mean reward delta `0.0`，mean future5 delta `0.0`，label counts `neutral=495`；remediation cooldown changed rows `14`，score delta `0.0`，mean reward delta `0.0`，mean future5 delta `0.0`，label counts `neutral=495`；observation-state diagnostic rows `1485`，suppressor candidates `0`，stable candidates `6`
- 产物：`scripts/train_m16_bc.py`，`tests/test_m16_micro_counterfactual_overrides.py`，`runs/m16_stage14_micro_base_1x100_seed1663/`，`runs/m16_stage14_micro_noalert_monitor_1x100_seed1663/`，`runs/m16_stage14_micro_remedcool1_1x100_seed1663/`，`runs/m16_stage14_paired_noalert_monitor_1x100_seed1663/`，`runs/m16_stage14_paired_remedcool1_1x100_seed1663/`，`runs/m16_stage14_observation_state_label_diagnostic_1x100_seed1663/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 14 是 micro-counterfactual No-Go。大量动作替换没有产生 reward/future5 差异，不能训练 trigger head。
- 下一步：若继续 M16，需要改变 outcome 信号或 option objective；可选方向是只做受控 `1 x 500` diagnostic paired gate 或新增 alert-clearance/state-delta 辅助 outcome。仍禁止直接 `2/5/100 x 500`、trigger-head training 和 MAPPO。

## 2026-06-01 12:52 Asia/Shanghai - M16 Stage 13 observation-state label feasibility diagnostic

- 类型：evaluation / offline diagnostic
- 状态：已完成
- 命令：新增 `--log-observation-state` 后运行 targeted tests：`python -m pytest tests/test_analyze_m16_observation_state_labels.py tests/test_m16_observation_state_logging.py tests/test_analyze_m16_sequence_evidence.py tests/test_m16_options.py tests/test_m16_bc_policy.py tests/test_action_catalog.py -q`；随后运行 `scripts/train_m16_bc.py --trace runs/m16_stage2_heuristic_option_trace_rich_fixed_1x500_seed1613/m16_option_trace.jsonl --eval-checkpoint runs/m16_stage10_paired_nocap_smoke_1x100_seed1660/checkpoint.pt --option-trigger-mode soft_evidence --evidence-bonus 0.25 --no-evidence-penalty 1.0 --investigate-no-alert-penalty 0.5 --max-no-alert-investigate-per-target 10 --eval-episodes 1 --eval-steps 100 --seed 1662 --run-id m16_stage13_obsstate_targetcap10_evalckpt_1x100_seed1662 --overwrite --log-observation-state`；最后运行 `scripts/analyze_m16_observation_state_labels.py --run stage13_obsstate_cap10_1x100=runs/m16_stage13_obsstate_targetcap10_evalckpt_1x100_seed1662 --out-dir runs/m16_stage13_observation_state_label_diagnostic_1x100_seed1662 --label m16_stage13_observation_state_label_diagnostic_1x100_seed1662 --min-group-rows 20 --clean-rate-threshold 0.8 --max-opposite-rate 0.1 --overwrite`
- 配置：同 Stage 10 checkpoint eval-only；soft evidence option prior；target cap10；新增 observation-state logging；`1 x 100`
- 方法：真实 target observation-state logging + offline label feasibility diagnostic；不重新训练，不运行 MAPPO，不扩大评估
- 场景：CAGE4 M16 low-cost eval
- Seed：1662
- 持续时间：未记录
- 关键指标：targeted tests `24 passed, 1 warning`；eval score `-74.0`，invalid/critical `0.0/0.0`，option distribution `Monitor=261, BlockRisky=80, Analyse=80, Remove=74`；observation-state rows `495`，missing rows `0`，proxy consistent rate `1.0`，suppressor candidates `0`，stable candidates `2`
- 产物：`scripts/train_m16_bc.py`，`tests/test_m16_observation_state_logging.py`，`scripts/analyze_m16_observation_state_labels.py`，`tests/test_analyze_m16_observation_state_labels.py`，`runs/m16_stage13_obsstate_targetcap10_evalckpt_1x100_seed1662/`，`runs/m16_stage13_observation_state_label_diagnostic_1x100_seed1662/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 13 工程链路 Go，但 label-training 继续 Hold。真实观测态没有自动解决 no-alert/alert-remediation 标签污染问题。
- 下一步：只允许做更严格的 `1 x 100` 或更小 paired micro-counterfactual，比较 no-alert Analyse vs Monitor/no-op、post-alert repeated remediation vs cooldown；继续禁止 `2/5/100 x 500`、trigger-head training 和 MAPPO。

## 2026-06-01 12:38 Asia/Shanghai - M16 Stage 12 sequence-evidence proxy diagnostic

- 类型：offline diagnostic
- 状态：已完成
- 命令：`python -m pytest tests/test_analyze_m16_sequence_evidence.py tests/test_analyze_m16_paired_profiles.py tests/test_analyze_m16_paired_counterfactual.py tests/test_analyze_m16_trigger_labels.py tests/test_m16_options.py tests/test_m16_bc_policy.py tests/test_action_catalog.py -q`；`scripts/analyze_m16_sequence_evidence.py --run stage10_nocap=runs/m16_stage10_evalckpt_nocap_1x100_seed1661 --run stage10_cap10=runs/m16_stage10_evalckpt_targetcap10_1x100_seed1661 --run stage5_nocap_1x500=runs/m16_stage5_bc_soft_evidence_optionprior_invpen05_gate_1x500_seed1652 --run stage8_cap10_1x500=runs/m16_stage8_bc_soft_invpen05_noalert_targetcap10_gate_1x500_seed1656 --out-dir runs/m16_stage12_sequence_evidence_diagnostic_existing_logs --label m16_stage12_sequence_evidence_diagnostic_existing_logs --min-group-rows 20 --clean-rate-threshold 0.8 --max-opposite-rate 0.1 --overwrite`
- 配置：只读已有 Stage 10 `1 x 100` same-checkpoint paired logs 与 Stage 5/8 `1 x 500` logs；primary future window 为 5；group 最小样本数 20；clean rate threshold 0.8；max opposite rate 0.1
- 方法：sequence-evidence proxy diagnostic；按 `selected_evidence_reason`、option/action、同一 episode-agent-target 序列 ordinal 构造 `alert_onset_first_response`、`repeated_host_alert_remediation`、`no_alert_probe`、`no_alert_probe_suppressed_to_monitor`、traffic evidence families；不新增 rollout，不训练 policy
- 场景：CAGE4 已有 M16 closed-loop logs
- Seed：复用已有 runs，主要包含 1661、1652、1656
- 持续时间：未记录
- 关键指标：targeted tests `24 passed, 1 warning`；diagnostic rows `5980`，groups `97`，families `22`，suppressor candidate groups `22`，stable candidate groups `3`；event family counts `no_alert_probe=2408`、`no_alert_probe_suppressed_to_monitor=2114`、`no_blockable_blockrisk=661`、`repeated_host_alert_remediation=491`、`alert_onset_first_response=210`、`blockable_blockrisk=96`
- 产物：`scripts/analyze_m16_sequence_evidence.py`，`tests/test_analyze_m16_sequence_evidence.py`，`runs/m16_stage12_sequence_evidence_diagnostic_existing_logs/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 12 是 proxy evidence diagnostic，不是因果 alert-onset 监督数据。它找到 suppressor source 和一个很窄的 traffic stable source，但仍没有 no-alert/alert-remediation 的双侧 clean labels。
- 下一步：若继续 M16，应新增真实 observation-state logging 或 `1 x 100` paired Monitor/no-op micro-counterfactual，只验证 alert state、first-response、remediation cooldown 的可标注性；继续禁止 `2/5/100 x 500`、trigger-head training 和 MAPPO。

## 2026-06-01 12:14 Asia/Shanghai - M16 Stage 11 paired-row profile mining

- 类型：offline diagnostic
- 状态：已完成
- 命令：`python3 -m py_compile scripts/analyze_m16_paired_profiles.py`；`python -m pytest tests/test_analyze_m16_paired_profiles.py tests/test_analyze_m16_paired_counterfactual.py tests/test_analyze_m16_trigger_labels.py tests/test_m16_options.py tests/test_m16_bc_policy.py tests/test_action_catalog.py -q`；`scripts/analyze_m16_paired_profiles.py --baseline-run runs/m16_stage10_evalckpt_nocap_1x100_seed1661 --candidate-run runs/m16_stage10_evalckpt_targetcap10_1x100_seed1661 --out-dir runs/m16_stage11_paired_profile_diagnostic_1x100_seed1661 --label m16_stage11_paired_profile_diagnostic_1x100_seed1661 --min-profile-rows 8 --clean-rate-threshold 0.75 --max-opposite-rate 0.1 --overwrite`
- 配置：Stage 10 same-checkpoint paired rows；profile 最小样本数 8；clean rate threshold 0.75；opposite label max rate 0.1
- 方法：paired-row profile mining；按 transition、reason、trigger family、ordinal bucket、agent 分层寻找 clean helpful/harmful profiles；不新增 rollout，不训练 policy
- 场景：CAGE4 Stage 10 `1 x 100` paired logs
- Seed：1661
- 持续时间：未记录
- 关键指标：targeted tests `21 passed, 1 warning`；profile rows `495`；profile count `26`；clean helpful profiles `0`；clean harmful profiles `0`；top `InvestigateHost->MonitorLocal | no_alert_investigate | 21-50` 为 helpful/harmful/mixed `21/8/56`
- 产物：`scripts/analyze_m16_paired_profiles.py`，`tests/test_analyze_m16_paired_profiles.py`，`runs/m16_stage11_paired_profile_diagnostic_1x100_seed1661/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 11 No-Go for profile mining。当前 paired rows 不能直接变成 trigger-head 监督数据。
- 下一步：改变 evidence 来源，优先设计 alert-onset / first-response / remediation-cooldown / Monitor-noop 对照数据；继续禁止 `2/5/100 x 500`、trigger-head training 和 MAPPO。

## 2026-06-01 12:07 Asia/Shanghai - M16 Stage 10 same-checkpoint paired counterfactual

- 类型：evaluation / offline diagnostic
- 状态：已完成
- 命令：先运行同 seed no-cap/cap10 `1 x 100` smoke，发现两次训练 policy 不同，不能强解读；随后新增 `--eval-checkpoint` 并运行 `scripts/train_m16_bc.py --eval-checkpoint runs/m16_stage10_paired_nocap_smoke_1x100_seed1660/checkpoint.pt ... --seed 1661` 的 no-cap 与 cap10 eval-only 对照；再运行 `scripts/analyze_m16_paired_counterfactual.py --baseline-run runs/m16_stage10_evalckpt_nocap_1x100_seed1661 --candidate-run runs/m16_stage10_evalckpt_targetcap10_1x100_seed1661 --out-dir runs/m16_stage10_evalckpt_targetcap10_paired_counterfactual_1x100_seed1661 --label m16_stage10_evalckpt_targetcap10_paired_counterfactual_1x100_seed1661 --overwrite`
- 配置：同一 M16 BC checkpoint；soft evidence option prior；no-cap vs `--max-no-alert-investigate-per-target 10`；eval seed 1661；`1 x 100`
- 方法：same-checkpoint paired counterfactual；按 `(episode, step, agent)` 对齐 action/reward/future5 return，标记 helpful/harmful/mixed/neutral
- 场景：CAGE4 默认评估；低成本 `1 x 100`
- Seed：train/eval checkpoint 来自 seed 1660；eval seed 1661
- 持续时间：未记录
- 关键指标：targeted tests `19 passed, 1 warning`；no-cap score `-68.0`，cap10 score `-58.0`，delta `+10.0`；paired rows `495`，changed rows `299`；label counts `helpful=40, harmful=35, mixed=115, neutral=305`；`InvestigateHost->MonitorLocal` 为 255 rows，mean reward delta `+0.204`，mean future5 delta `+0.686`，但 helpful/harmful/mixed/neutral 为 `32/25/83/115`
- 产物：`scripts/train_m16_bc.py`，`scripts/analyze_m16_paired_counterfactual.py`，`tests/test_analyze_m16_paired_counterfactual.py`，`runs/m16_stage10_evalckpt_nocap_1x100_seed1661/`，`runs/m16_stage10_evalckpt_targetcap10_1x100_seed1661/`，`runs/m16_stage10_evalckpt_targetcap10_paired_counterfactual_1x100_seed1661/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 10 是 weak-positive paired evidence，不是 trigger policy Go。`Analyse->Monitor` 平均改善但标签污染明显，不能直接作为 supervised positive label。
- 下一步：继续低成本构造分层 keep/suppress labels：ordinal + alert onset + remediation cooldown + future5 outcome；禁止直接扩大到 `2/5/100 x 500` 或 MAPPO。

## 2026-06-01 11:53 Asia/Shanghai - M16 Stage 9 offline trigger-label diagnostic

- 类型：debug / offline diagnostic
- 状态：已完成
- 命令：`python3 -m py_compile scripts/analyze_m16_trigger_labels.py`；`python -m pytest tests/test_analyze_m16_trigger_labels.py tests/test_m16_options.py tests/test_m16_bc_policy.py tests/test_action_catalog.py -q`；`scripts/analyze_m16_trigger_labels.py --run stage5_nocap=runs/m16_stage5_bc_soft_evidence_optionprior_invpen05_gate_1x500_seed1652 --run stage8_targetcap10=runs/m16_stage8_bc_soft_invpen05_noalert_targetcap10_gate_1x500_seed1656 --out-dir runs/m16_stage9_trigger_label_diagnostic_stage5_stage8_1x500 --label m16_stage9_trigger_label_diagnostic_stage5_stage8_1x500 --primary-future-window 5 --min-group-rows 20 --bad-rate-threshold 0.8 --overwrite`
- 配置：离线解析 Stage 5 no-cap 与 Stage 8 target-cap10 的 `1 x 500` closed-loop logs；primary future window 为 5 steps；group 最小样本数 20；bad-rate threshold 0.8
- 方法：M16 Stage 9 outcome-aware trigger-label preflight；按 trigger family、agent-target ordinal bucket、是否 override、即时 reward 与 future return 构造 suppress/keep label 诊断；不新增 rollout，不训练 policy
- 场景：CAGE4 已有 Stage 5/8 默认评估日志
- Seed：1652, 1656
- 持续时间：未记录
- 关键指标：targeted tests `18 passed, 1 warning`；诊断 rows `4990`，groups `46`，suppressor candidate groups `21`，keep candidate groups `0`；family counts `no_alert_investigate=3836`、`host_alert_remove=555`、`no_blockable_blockrisk=553`、`blockable_blockrisk=46`
- 产物：`scripts/analyze_m16_trigger_labels.py`，`tests/test_analyze_m16_trigger_labels.py`，`runs/m16_stage9_trigger_label_diagnostic_stage5_stage8_1x500/`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 9 证明 suppressor label 可构造，但没有 positive keep group。它不能直接进入 trigger-head training 或 runtime suppression 放大，否则可能复现 Monitor-heavy collapse。
- 下一步：补 outcome-balanced keep source 或 paired counterfactual，再做 `1 x 100` 小门；禁止直接启动 MAPPO、`2 x 500`、`5 x 500` 或 official-style evaluation。

## 2026-06-01 11:36 Asia/Shanghai - M16 Stage 8 host-level no-alert Analyse repeat cap gate

- 类型：evaluation / diagnostic
- 状态：已完成
- 命令：`scripts/train_m16_bc.py --trace runs/m16_stage2_heuristic_option_trace_rich_fixed_1x500_seed1613/m16_option_trace.jsonl --epochs 30 --option-weighting none --candidate-target-loss candidate_ce --candidate-scope same_option --target-loss-coef 0.1 --batch-size 256 --balanced-batches --option-trigger-mode soft_evidence --evidence-bonus 0.25 --no-evidence-penalty 1.0 --investigate-no-alert-penalty 0.5 --max-no-alert-investigate-per-target 10 --eval-episodes 1 --eval-steps 100 --seed 1655 ...`；同配置 `--eval-steps 500 --seed 1656 --run-id m16_stage8_bc_soft_invpen05_noalert_targetcap10_gate_1x500_seed1656 --overwrite`
- 配置：M16 BC balanced candidate-CE；base 16-dim state；Stage 5 best soft option prior；新增默认关闭的 `--max-no-alert-investigate-per-target=10`
- 方法：outcome-motivated conservative trigger calibration；限制同一 `(agent, host)` 的 no-alert `InvestigateHost/Analyse` 重复次数，超过 cap 后转为 `MonitorLocal` fallback；不是 PPO/MAPPO，不是 official-style 评估
- 场景：CAGE4 `BlueEnterpriseWrapper`；`1 x 100` smoke 与 `1 x 500` gate
- Seed：1655, 1656
- 持续时间：`1 x 500` gate wall time 约 36.3s；smoke 未记录
- 关键指标：主 Score 使用 `mean_step_mean_reward_score`。`1 x 100` smoke score `-29.0`，invalid/critical `0.0/0.0`，option 分布 `Monitor=283, BlockRisky=80, Remove=72, Analyse=60`，override rate `0.5717`。`1 x 500` gate score `-3762.0`，invalid/critical `0.0/0.0`，option 分布 `Monitor=1846, Remove=296, BlockRisky=293, Analyse=60`，override rate `0.7399`。
- 产物：`runs/m16_stage8_bc_soft_invpen05_noalert_targetcap10_smoke_1x100_seed1655/`，`runs/m16_stage8_bc_soft_invpen05_noalert_targetcap10_gate_1x500_seed1656/`，`scripts/train_m16_bc.py`
- 已更新文档：`docs/04_experiments/experiment_records.md`，`docs/04_experiments/results_summary.md`，`docs/00_project_management/task_board.md`，`docs/00_project_management/decision_log.md`
- 备注：Stage 8 比 Stage 5/4 长门控明显改善，但 `1 x 500` 依赖大量 Monitor fallback，仍是失败抑制器而不是最终 trigger policy。该分支判定为 Hold，不继续扩大到 `2/5/100 x 500`。
- 下一步：如果继续 M16，只允许先做 true outcome trigger labels、post-alert remediation 时序约束或更结构化的 observe/act 标签构造，并先过 `1 x 100` 小门；不启动 MAPPO 或 official-style evaluation。

## 2026-06-01 11:35 Asia/Shanghai - M8 compact core method comparison explainer

- 类型：documentation / writing-support
- 状态：completed
- 命令：扩写 `docs/04_experiments/m8_mainline_explainer.md` 的 compact core 对比方法说明。
- 配置：围绕 `m8_main_v2_compact_core` 表格，解释 Graph-HMARL entity-lite、Entity-lite H-MARL、Flat H-MARL shared、Flat MAPPO、Sleep、RuleBaseline、Random baseline 的方法含义和论文角色。
- 方法：按“保留了什么、去掉了什么、检验什么问题、结果如何解读”补充结构化说明。
- 场景：M8 实验解释与论文消融写作材料。
- Seed：不适用。
- 持续时间：未记录。
- 关键指标：不新增实验；强调 entity-lite 是强消融、Flat H-MARL shared 是 collapse 负面对照、Sleep 是短预算强基线、Random 只是 sanity check。
- 产物：`docs/04_experiments/m8_mainline_explainer.md`。
- 已更新文档：`docs/04_experiments/m8_mainline_explainer.md`、`docs/04_experiments/experiment_records.md`。
- 备注：该更新不改变 compact core 结果，只增强可读性和论文表述边界。
- 下一步：论文消融章节可按该结构写“为什么保留 dynamic、为什么 entity-lite 作为强消融、为什么 flat/shared 降级”。

## 2026-06-01 11:30 Asia/Shanghai - M8 graph mode explainer insertion

- 类型：documentation / writing-support
- 状态：completed
- 命令：在 `docs/04_experiments/m8_mainline_explainer.md` 中补充 graph mode 解释。
- 配置：解释 `dynamic`、`static`、`entity_lite` 与 `graph_encoder=simple/gat` 的区别。
- 方法：新增 graph mode 小节，说明三种图构造方式的保留信息、消融角色、M8 主线选择原因和论文表述边界。
- 场景：M8 方法解释与论文写作材料。
- Seed：不适用。
- 持续时间：未记录。
- 关键指标：不新增实验；明确 `dynamic = 拓扑 + 当前状态 + traffic risk`，`static = topology-only`，`entity_lite = 低信息实体图/强消融`。
- 产物：`docs/04_experiments/m8_mainline_explainer.md`。
- 已更新文档：`docs/04_experiments/m8_mainline_explainer.md`、`docs/04_experiments/experiment_records.md`。
- 备注：该更新不改变 M8 结论；仍保持 graph contribution 是轻量 graph abstraction，而不是复杂 GNN 架构突破。
- 下一步：论文 Method 中可单独设置 Graph Construction 段落，区分 graph mode 与 graph encoder。

## 2026-06-01 11:17 Asia/Shanghai - M8 mainline explainer core-topology-role expansion

- 类型：documentation / writing-support
- 状态：completed
- 命令：扩写 `docs/04_experiments/m8_mainline_explainer.md`
- 配置：围绕 M8 主线说明，新增核心执行链路、实验拓扑、智能体分工及其机制原因。
- 方法：基于现有 CAGE4 接口记录、observation/action schema、graph builder、Graph-HMARL policy、intent selection 与 M8 official-style 诊断结果进行文档化解释。
- 场景：M8 主线解释与论文方法/实验写作材料。
- Seed：不适用。
- 持续时间：未记录。
- 关键指标：不新增实验；补充普通 agent `92/82`、`blue_agent_4` `210/242` 的拓扑差异，解释 dynamic subnet graph、intent-action mask、history_soft preference、responsibility tie-break，以及 official-style 中 `Stabilize/Recover/ControlTraffic/Monitor-Deceive/Investigate` 的跨 agent 分工。
- 产物：`docs/04_experiments/m8_mainline_explainer.md`。
- 已更新文档：`docs/04_experiments/m8_mainline_explainer.md`、`docs/04_experiments/experiment_records.md`。
- 备注：该更新是解释文档增强，不改变任何实验结论；仍保持 M8 是 safe/diagnosable Graph-HMARL baseline、不能宣称优于 KEEP 或 SOTA 的边界。
- 下一步：若进入论文写作，可从新增章节抽取 Method、Experiment Setup、Agent Role Analysis 与 Limitations 段落。

## 2026-06-01 11:18 Asia/Shanghai - M16 Stage 7 no-alert investigate budget diagnostics

- 类型：debug / conservative-trigger smoke
- 状态：completed with No-Go
- 命令：action/reward log 诊断；`python3 -m py_compile scripts/train_m16_bc.py`；`python -m pytest tests/test_m16_options.py tests/test_m16_bc_policy.py tests/test_action_catalog.py`；`scripts/train_m16_bc.py --option-trigger-mode soft_evidence --evidence-bonus 0.25 --no-evidence-penalty 1.0 --investigate-no-alert-penalty 0.5 --max-no-alert-investigate-per-step 1 --eval-episodes 1 --eval-steps 100 --seed 1653`；同配置 `--max-no-alert-investigate-per-step 2 --seed 1654`
- 配置：M16 BC balanced candidate-CE；base state；Stage 5 best soft option prior；新增默认关闭的 `--max-no-alert-investigate-per-step`
- 方法：conservative trigger calibration smoke；限制每步 no-alert `InvestigateHost` 数量，超出部分转为 Monitor fallback；不是 PPO/MAPPO，不是 official-style 评估
- 场景：default_eval
- Seed：1653、1654
- 持续时间：单元测试约 4 秒；每个 `1 x 100` smoke 约 26 秒
- 关键指标：核心测试 `15 passed`；budget=1 score `-104.0`，override `248/495`，option 分布 `Monitor=248, Analyse=93, BlockRisky=78, Remove=76`；budget=2 score `-91.0`，override `132/495`，option 分布 `Analyse=175, Monitor=132, BlockRisky=115, Remove=73`；invalid/critical 均为 `0.0/0.0`
- 产物：`scripts/train_m16_bc.py`、`runs/m16_stage7_bc_soft_invpen05_noalert_budget1_smoke_1x100_seed1653/`、`runs/m16_stage7_bc_soft_invpen05_noalert_budget2_smoke_1x100_seed1654/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`task_board.md`、`decision_log.md`
- 备注：per-step budget 能压低 repeated no-alert Analyse，但 Monitor fallback 过粗，短回合 score 弱于 Stage 4/5 smoke。该分支不进入 `1 x 500`，也不继续扫 budget。
- 下一步：若继续 M16，应从 action/reward outcome 构造更细 trigger calibration，而不是 per-step 数量预算。

## 2026-06-01 11:09 Asia/Shanghai - M16 score-axis correction and Stage 5 long-horizon gate

- 类型：metric-alignment / training-evaluation gate
- 状态：completed with No-Go
- 命令：审计 `runs/m16_stage3/4/5/6*/m16_bc_summary.json` 的 `mean_total_return`、`mean_agent_return`、`mean_step_mean_reward_score`；`scripts/train_m16_bc.py --trace runs/m16_stage2_heuristic_option_trace_rich_fixed_1x500_seed1613/m16_option_trace.jsonl --epochs 30 --option-weighting none --candidate-target-loss candidate_ce --candidate-scope same_option --target-loss-coef 0.1 --batch-size 256 --balanced-batches --option-trigger-mode soft_evidence --evidence-bonus 0.25 --no-evidence-penalty 1.0 --investigate-no-alert-penalty 0.5 --eval-episodes 1 --eval-steps 500 --seed 1652 --run-id m16_stage5_bc_soft_evidence_optionprior_invpen05_gate_1x500_seed1652 --overwrite`
- 配置：M16 BC balanced candidate-CE；base 16-dim state；Stage 5 best smoke 配置 `soft_evidence` + option-level evidence prior + `investigate_no_alert_penalty=0.5`
- 方法：先纠正 Score 口径，再补跑符合门控的 `1 x 500` 长回合 gate；不是 PPO/MAPPO，不是 official-style 评估
- 场景：default_eval
- Seed：1652
- 持续时间：指标审计约 2 秒；`1 x 500` gate 约 39 秒
- 关键指标：主 Score 统一为 `mean_step_mean_reward_score`。Stage 5 best `1 x 100` score 更正为 `-37.0`；补跑 `1 x 500` score `-7598.0`，`mean_total_return=-37990.0`，invalid `0.0`，critical `0.0`，option 分布 `InvestigateHost=1930, BlockRiskyTraffic=306, RemoveUserCompromise=259`，`no_blockable_noncritical_edge=283`
- 产物：`runs/m16_stage5_bc_soft_evidence_optionprior_invpen05_gate_1x500_seed1652/`；更新后的 `results_summary.md` 与 `decision_log.md`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`task_board.md`、`decision_log.md`
- 备注：此前 Stage 5/6 部分文字混用了 `mean_total_return` 和 KEEP-style score，已纠正。更正后 Stage 5 的短回合正信号确实存在，但 `1 x 500` 长回合退化严重，不能进入 `2 x 500`。
- 下一步：停止 additive soft option prior；如果继续 M16，改做 outcome-aware / conservative trigger calibration，并继续用 `mean_step_mean_reward_score` 作主 Score。

## 2026-06-01 10:57 Asia/Shanghai - M16 Stage 6 trigger-memory state context diagnostics

- 类型：debug / training-evaluation smoke
- 状态：completed with No-Go
- 命令：只读 trace aliasing 诊断；`python3 -m py_compile scripts/train_m16_bc.py src/cage4_eahmarl/models/m16_bc_policy.py`；`python -m pytest tests/test_m16_options.py tests/test_m16_bc_policy.py tests/test_action_catalog.py`；`scripts/train_m16_bc.py --state-context-mode agent_trigger_memory --option-trigger-mode soft_evidence ... --eval-episodes 1 --eval-steps 100 --seed 1650`；`scripts/train_m16_bc.py --state-context-mode agent_trigger_memory --option-trigger-mode evidence --eval-episodes 1 --eval-steps 100 --seed 1651`
- 配置：M16 BC balanced candidate-CE；新增默认关闭的 `--state-context-mode base|agent_trigger_memory`；`agent_trigger_memory` 追加 agent id、max alert count、ready removal count、pending restore count、alerted-host count，state dim 从 16 增至 21
- 方法：M16 Stage 6 trigger objective preflight；验证 trigger-memory context 是否缓解 option-label aliasing；不是 PPO/MAPPO，不是 official-style 评估
- 场景：default_eval
- Seed：1650、1651
- 持续时间：单元测试约 5 秒；每个 `1 x 100` smoke 约 26-27 秒
- 关键指标：只读 trace 诊断中 base state 冲突行 `2362/2495`，agent+trigger memory 冲突行 `49/2495`；核心测试 `15 passed`；soft evidence + trigger memory `1 x 100` score `-2370.0`，invalid/critical `0.0/0.0`，option 分布 `Restore=220, BlockRisky=189, Remove=49, Investigate=37`；hard evidence + trigger memory `1 x 100` score `-265.0`，invalid/critical `0.0/0.0`，option 分布 `Investigate=428, Remove=31, BlockRisky=22, Restore=14`
- 产物：`scripts/train_m16_bc.py`、`runs/m16_stage6_bc_trigger_memory_soft_invpen05_smoke_1x100_seed1650/`、`runs/m16_stage6_bc_trigger_memory_hard_evidence_smoke_1x100_seed1651/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`task_board.md`、`decision_log.md`
- 备注：trigger memory 明显提高离线 option 拟合，train option accuracy 约 `0.88`，但闭环变差或仍 Analyse-heavy。该结果说明 M16 失败不只是 state 欠表达，也包括 imitation trigger 与闭环控制目标不一致。
- 下一步：停止把 trigger memory 当作直接性能路线；若继续 M16，需要 outcome-aware / conservative trigger calibration。没有新的 `1 x 100` 同时优于 Stage 4 hard evidence smoke `-63.0` 且分布健康前，禁止 `1/2/5/100 x 500`。

## 2026-06-01 10:39 Asia/Shanghai - M16 Stage 5 soft evidence option prior diagnostics

- 类型：debug / training-evaluation smoke
- 状态：completed with No-Go
- 命令：`python3 -m py_compile scripts/train_m16_bc.py src/cage4_eahmarl/envs/m16_options.py`；`python -m pytest tests/test_m16_options.py tests/test_m16_bc_policy.py tests/test_action_catalog.py`；`scripts/train_m16_bc.py --trace runs/m16_stage2_heuristic_option_trace_rich_fixed_1x500_seed1613/m16_option_trace.jsonl --epochs 30 --option-weighting none --candidate-target-loss candidate_ce --candidate-scope same_option --target-loss-coef 0.1 --batch-size 256 --balanced-batches --option-trigger-mode soft_evidence ... --eval-episodes 1 --eval-steps 100 --seed 1640/1642/1643/1644`
- 配置：M16 BC balanced candidate-CE；`soft_evidence` 从 target-only bias 诊断修正为 option-level evidence prior；tested bias settings：`evidence_bonus=0.25`，`no_evidence_penalty=1.0/0.5`，`investigate_no_alert_penalty=0.25/0.5`
- 方法：M16 Stage 5 soft evidence bias / trigger prior diagnostics；不是 PPO/MAPPO，不是 official-style 评估
- 场景：default_eval
- Seed：1640、1642、1643、1644
- 持续时间：单元测试约 4 秒；每个 `1 x 100` smoke 约 25-26 秒
- 关键指标：核心测试 `15 passed`；target-only soft bias `m16_stage5_bc_soft_evidence_smoke_1x100_seed1640` score `-4700.0`，invalid/critical `0.0/0.0`，bias changed rate `0.0`；option-level prior `seed1642` score `-430.0`，option bias changed rate `0.6061`；`investigate_no_alert_penalty=0.5` 的 `seed1643` score `-185.0`，invalid/critical `0.0/0.0`，option 分布 `Investigate=359, BlockRisky=87, Remove=40, Restore=9`；`no_evidence_penalty=0.5 + investigate_no_alert_penalty=0.5` 的 `seed1644` score `-1555.0`
- 产物：`scripts/train_m16_bc.py`、`runs/m16_stage5_bc_soft_evidence_smoke_1x100_seed1640/`、`runs/m16_stage5_bc_soft_evidence_optionprior_smoke_1x100_seed1642/`、`runs/m16_stage5_bc_soft_evidence_optionprior_invpen05_smoke_1x100_seed1643/`、`runs/m16_stage5_bc_soft_evidence_optionprior_pen05_invpen05_smoke_1x100_seed1644/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`task_board.md`、`decision_log.md`
- 备注：Stage 5 证明 target-only soft bias 层级错误，option-level prior 修正了诊断信号但没有通过性能门控。最佳 `1 x 100` 仍弱于 Stage 4 hard evidence smoke `-63.0`，且有大量 no-alert Analyse / no-evidence traffic side effect，因此不进入 `1 x 500`。
- 下一步：停止 additive soft-prior 系数扫描；若继续 M16，需要重建 option trigger objective，例如 evidence-calibrated trigger head、observe/act 时序标签或 option-level supervised calibration。没有新的 `1 x 100` 明确信号前，禁止 `1 x 500/2 x 500/5 x 500/100 x 500`。

## 2026-06-01 10:05 Asia/Shanghai - M8 mainline explainer documentation

- 类型：documentation / writing-support
- 状态：completed
- 命令：新建 `docs/04_experiments/m8_mainline_explainer.md`
- 配置：面向第一次接触项目的读者，整合 M8 claim-evidence、decision protocol、paper tables 与 KEEP strict alignment。
- 方法：文档化 M8 主线背景、方法组成、实验链路、结果、优缺点、论文写作边界和关键文件索引。
- 场景：M8 主线解释与对外沟通材料。
- Seed：不适用。
- 持续时间：未记录。
- 关键指标：不新增实验；文档明确 M8 是 safe/diagnosable Graph-HMARL baseline，不可宣称优于 KEEP 或 SOTA。
- 产物：`docs/04_experiments/m8_mainline_explainer.md`。
- 已更新文档：`docs/README.md`、`docs/04_experiments/experiment_records.md`。
- 备注：该文档可作为给新同学、合作者或论文读者的 M8 入门说明。
- 下一步：若进入论文写作，可从该文档抽取 Method/Experiment/Limitations 段落。

## 2026-06-01 10:28 Asia/Shanghai - M16 Stage 4 evidence-trigger option gate diagnostics

- 类型：debug / training-evaluation smoke
- 状态：completed with Hold
- 命令：`python -m pytest tests/test_m16_options.py tests/test_m16_bc_policy.py tests/test_action_catalog.py`；`scripts/train_m16_bc.py --trace runs/m16_stage2_heuristic_option_trace_rich_fixed_1x500_seed1613/m16_option_trace.jsonl --epochs 30 --option-weighting none --candidate-target-loss candidate_ce --candidate-scope same_option --target-loss-coef 0.1 --batch-size 256 --balanced-batches --option-trigger-mode evidence --eval-episodes 1 --eval-steps 500 --seed 1631 --run-id m16_stage4_bc_evidence_trigger_gate_1x500_seed1631 --overwrite`；`scripts/train_m16_bc.py ... --option-trigger-mode strict_evidence --eval-episodes 1 --eval-steps 100 --seed 1632 --run-id m16_stage4_bc_strict_evidence_smoke_1x100_seed1632 --overwrite`
- 配置：M16 BC balanced candidate-CE；新增默认关闭的 option trigger gate：`none/evidence/strict_evidence`；`evidence` 要求 Remove/Restore/DeployDecoy 有 host alert、BlockRiskyTraffic 有非关键且不应允许的可阻断边、AllowMissionTraffic 有已阻断 mission-critical intended edge；`strict_evidence` 额外要求 InvestigateHost 也有 host alert
- 方法：M16 Stage 4 evidence-gated option trigger diagnostics；不是 PPO/MAPPO，不是 official-style 评估
- 场景：default_eval
- Seed：1630、1631、1632
- 持续时间：单元测试约 4 秒；1 x 100 evidence 约 25 秒；1 x 500 evidence 约 36 秒；1 x 100 strict evidence 约 25 秒
- 关键指标：核心测试 `15 passed`；evidence `1 x 100` score `-63.0`，invalid `0.0`，critical `0.0`，option 分布 `InvestigateHost=216, StabilizeSleep=182, Remove=75, BlockRisky=22`；evidence `1 x 500` score `-4779.0`，invalid `0.0`，critical `0.0`，traffic rate `0.0088`，restore rate `0.0`，option 分布 `InvestigateHost=2198, Remove=275, BlockRisky=22`，investigate rate `0.881`；strict evidence `1 x 100` score `-94.0`，option 分布 `MonitorLocal=424, Remove=41, BlockRisky=22, Investigate=5, Restore=3`
- 产物：`src/cage4_eahmarl/envs/m16_options.py`、`scripts/train_m16_bc.py`、`tests/test_m16_options.py`、`runs/m16_stage4_bc_evidence_trigger_smoke_1x100_seed1630/`、`runs/m16_stage4_bc_evidence_trigger_gate_1x500_seed1631/`、`runs/m16_stage4_bc_strict_evidence_smoke_1x100_seed1632/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`task_board.md`、`decision_log.md`
- 备注：evidence hard gate 能压制 Restore 和过量 traffic control，并把 `1 x 500` score 从 Stage 3 的 `-6047.0` 改到 `-4779.0`，但仍不过门且把分布推回接近 all-Analyse。strict evidence 又过度保守，`1 x 100` 已退化为 Monitor-heavy，因此不再跑 strict `1 x 500`。
- 下一步：不要继续硬过滤 option；改为 soft evidence bias / trigger prior：对无证据响应 option 降权而非删除，同时保留低频探索和告警响应。只有 `1 x 500` score 明显优于 `-4779.0` 且 investigate rate 不接近 0 或 1，才允许 `2 x 500`。
## 2026-06-01 09:57 Asia/Shanghai - M16 BC warm-start stage-3 collapse diagnostics

- 类型：debug / training-evaluation smoke
- 状态：completed with Hold
- 命令：`python -m pytest tests/test_m16_bc_policy.py tests/test_m16_options.py tests/test_action_catalog.py`；`scripts/build_m16_option_trace.py --episodes 1 --episode-steps 500 --seed 1613 --run-id m16_stage2_heuristic_option_trace_rich_fixed_1x500_seed1613 --overwrite`；`scripts/train_m16_bc.py --trace runs/m16_stage2_heuristic_option_trace_rich_fixed_1x500_seed1613/m16_option_trace.jsonl --epochs 30 --option-weighting none --candidate-target-loss candidate_ce --candidate-scope same_option --target-loss-coef 0.1 --batch-size 256 --balanced-batches --eval-episodes 1 --eval-steps 500 --seed 1624 --run-id m16_stage3_bc_balanced_candidatece_gate_1x500_seed1624 --overwrite`
- 配置：M16 BC option selector + target ranker；修正 trace `candidate_targets.is_selected` 为结构字段匹配；训练启用 balanced mini-batch 与 same-option candidate cross-entropy；默认 mission-aware shield 保持开启
- 方法：M16 Stage 3 BC warm-start collapse diagnostics；不是 PPO/MAPPO，不是 official-style 评估
- 场景：default_eval
- Seed：1612、1613、1620、1621、1622、1623、1624
- 持续时间：单元测试约 5 秒；rich trace 约 21 秒；1 x 100 gate 约 9-27 秒；1 x 500 gate 约 35 秒
- 关键指标：核心测试 `12 passed`；修正前 rich trace `rows_with_selected=0/2495`，修正后 `rows_with_selected=2495/2495`；unweighted BC `1 x 100` 全 `InvestigateHost`，investigate rate `1.0`，collapse `true`，score `-116.0`；inverse-frequency BC `1 x 100` 过补偿到 `Remove/Restore`，investigate rate `0.0`，score `-211.0`；balanced candidate-CE `1 x 500` 非塌缩，option 分布 `BlockRiskyTraffic=441, RemoveUserCompromise=261, InvestigateHost=1203, RestoreCompromisedHost=590`，investigate rate `0.4822`，invalid `0.0`，critical block `0.0`，score `-6047.0`
- 产物：`src/cage4_eahmarl/models/m16_bc_policy.py`、`scripts/build_m16_option_trace.py`、`scripts/train_m16_bc.py`、`tests/test_m16_bc_policy.py`、`runs/m16_stage2_heuristic_option_trace_rich_fixed_1x500_seed1613/`、`runs/m16_stage3_bc_balanced_candidatece_gate_1x500_seed1624/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`task_board.md`、`decision_log.md`
- 备注：Stage 3 的工程与诊断链路通过，并证明 candidate CE + balanced mini-batch 能解除 all-Analyse 单点塌缩；但闭环策略质量很差，`BlockRiskyTraffic/Restore` 偏多，当前不能进入 MAPPO、`2 x 500` 扩大、`5 x 500` 或 `100 x 500`。
- 下一步：先做 evidence-gated option prior / option mask 小门，限制无证据 `BlockRiskyTraffic` 与无告警 `Remove/Restore`，并加入 option transition/trigger diagnostics；只有 `1 x 500` score 明显改善且 collapse/safety 继续干净后，才考虑 `2 x 500`。
## 2026-06-01 09:49 Asia/Shanghai - M8/KEEP strict evaluator alignment

- 类型：evaluation / documentation / metric-alignment
- 状态：completed
- 命令：`python3 scripts/audit_m8_keep_strict_alignment.py`
- 配置：读取已有 `runs/m8_official_style_100x500_dynamic_seed702_eval5001/metrics.csv` 与 KEEP reproduced 100x500 终端结果；不新增训练、不重跑 100x500。
- 方法：将 M8 legacy `mean_agent_return` 审计为 KEEP-style `sum_t mean_i reward_{i,t}` fallback，并改用 sample std 与 KEEP `statistics.stdev` 对齐。
- 场景：M8 default_eval official-style；KEEP upstream Scenario4 evaluation。
- Seed：M8 train 702 / eval 5001-5100；KEEP seed 5001。
- 持续时间：约 1 秒。
- 关键指标：M8 explicit `step_mean_reward_score=False`，fallback used `True`；固定 5 blue agents、per-agent return equal、total/mean 等价审计均通过；M8 KEEP-style score `-6706.21 ± 1464.759182`，raw total `-33531.05 ± 7323.795909`，invalid max `0.0`，mission critical block max `0.0`；KEEP reproduced `-195.1 ± 65.2865`。
- 产物：`scripts/audit_m8_keep_strict_alignment.py`、`docs/04_experiments/m8_keep_strict_alignment.md`、`runs/m8_keep_strict_alignment_20260601/alignment_audit.json`、`runs/m8_keep_strict_alignment_20260601/strict_alignment_rows.csv`、`runs/m8_keep_strict_alignment_20260601/m8_keep_strict_alignment_summary.md`。
- 已更新文档：`docs/README.md`、`docs/04_experiments/m8_keep_strict_alignment.md`、`docs/04_experiments/m8_keep_comparison_protocol.md`、`docs/04_experiments/results_summary.md`、`docs/04_experiments/metrics.md`、`docs/04_experiments/experiment_records.md`、`docs/00_project_management/task_board.md`、`docs/00_project_management/decision_log.md`。
- 备注：严格口径下 M8 保持 safety/diagnostics 优势，但 reward performance 明显弱于 KEEP；论文不得宣称 M8 优于 KEEP 或 leaderboard-equivalent SOTA。
- 下一步：若继续追求 CCF-B+ 性能型投稿，应使用新路线显式记录 `step_mean_reward_score` 并先在小门控显著缩小与 KEEP 的差距；M8 只保留为机制/诊断/负结果资产。

## 2026-06-01 09:18 Asia/Shanghai - M16 heuristic option trace stage-2

- 类型：trace / diagnostic
- 状态：completed
- 命令：`scripts/build_m16_option_trace.py --episodes 1 --episode-steps 100 --seed 1610 --run-id m16_stage2_heuristic_option_trace_1x100_seed1610 --overwrite`；`scripts/build_m16_option_trace.py --episodes 1 --episode-steps 500 --seed 1611 --run-id m16_stage2_heuristic_option_trace_1x500_seed1611 --overwrite`
- 配置：M16 heuristic option oracle；从 M15 strong heuristic primitive action 反推 M16 option/target 标签；默认 mission-aware shield 只做验证不覆盖行为
- 方法：M16 stage 2 option/target trace construction
- 场景：default_eval
- Seed：1610、1611
- 持续时间：约 8 秒 / 15 秒
- 关键指标：1 x 100 trace records `495`，option/target coverage `1.0/1.0`，option 分布 `InvestigateHost=425, BlockRiskyTraffic=24, RemoveUserCompromise=22, RestoreCompromisedHost=24`，invalid `0.0`；1 x 500 trace records `2495`，option/target coverage `1.0/1.0`，option 分布 `InvestigateHost=2179, RestoreCompromisedHost=151, RemoveUserCompromise=134, BlockRiskyTraffic=31`，invalid `0.0`，critical block `0.0`
- 产物：`scripts/build_m16_option_trace.py`、`runs/m16_stage2_heuristic_option_trace_1x100_seed1610/m16_option_trace.jsonl`、`runs/m16_stage2_heuristic_option_trace_1x500_seed1611/m16_option_trace.jsonl`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`task_board.md`
- 备注：trace 构建和 label coverage 门控通过；但 heuristic trace 中 `InvestigateHost` 占比过高，后续 BC 若直接 exact-option imitation 有 all-Analyse 风险。进入 BC 前应加入 class weighting、option-balanced sampler 或分层 action-type/option diagnostics。
- 下一步：实现 M16 BC warm-start 小门时，必须先使用 `2 x 500` closed-loop 验证 no-collapse，不得直接进入 MAPPO 或大规模评估。

## 2026-06-01 09:16 Asia/Shanghai - M16 option-target stage-1 smoke

- 类型：smoke / interface
- 状态：completed
- 命令：`python -m pytest tests/test_m16_options.py tests/test_action_catalog.py`；`scripts/smoke_m16_option_target.py --episodes 1 --episode-steps 20 --seed 1601 --run-id m16_stage1_option_target_smoke_1x20_seed1601 --overwrite`；`scripts/smoke_m16_option_target.py --source ranked-entity --episodes 1 --episode-steps 50 --seed 1602 --run-id m16_stage1_option_target_ranked_entity_smoke_1x50_seed1602 --overwrite`
- 配置：M16 stage 1 option-target mapper；option catalog 包含 `MonitorLocal`、`InvestigateHost`、`RemoveUserCompromise`、`RestoreCompromisedHost`、`DeployDecoyHost`、`AllowMissionTraffic`、`BlockRiskyTraffic`、`StabilizeSleep`；默认启用 mission-aware shield
- 方法：M16 option-target pipeline smoke，不训练 BC/PPO/MAPPO，不启用 option-credit critic
- 场景：default_eval
- Seed：1601、1602
- 持续时间：单元测试约 4 秒；smoke 约 6 秒 / 6 秒
- 关键指标：`tests/test_m16_options.py tests/test_action_catalog.py` 为 `9 passed`；heuristic-source `1 x 20` score `-3.0` step-mean / invalid `0.0` / mission critical block `0.0` / traffic action rate `0.2632` / option 分布 `BlockRiskyTraffic=25, InvestigateHost=70`；ranked-entity `1 x 50` score `-15.0` step-mean / invalid `0.0` / mission critical block `0.0` / option 分布 `InvestigateHost=245`
- 产物：`src/cage4_eahmarl/envs/m16_options.py`、`tests/test_m16_options.py`、`scripts/smoke_m16_option_target.py`、`runs/m16_stage1_option_target_smoke_1x20_seed1601/`、`runs/m16_stage1_option_target_ranked_entity_smoke_1x50_seed1602/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`task_board.md`、`decision_log.md`
- 备注：M16 stage 1 工程闭环通过；ranked-entity 源暴露全 `InvestigateHost/Analyse` 风险，后续 BC/MAPPO 前必须显式监控 all-Analyse collapse，不得把该 smoke 解读为性能证据。
- 下一步：进入 M16 stage 2，生成 heuristic option trace 与 option/target label coverage；暂不启动大规模训练或 `100 x 500`。

## 2026-06-01 01:44 Asia/Shanghai - M15 final boundary report

- 类型：decision / documentation
- 状态：completed
- 命令：不适用
- 配置：汇总 M15-0 到 M15-3 全部小门控、diagnostics 和 No-Go 修复线
- 方法：M15 final boundary audit
- 场景：structured graph-action PPO 阶段性收口
- Seed：1501-1550 等已记录运行
- 持续时间：未记录
- 关键指标：M15 tiny/diagnostic 工程链路通过；M15-3 `20 x 500` score `-1855.8` 弱于 heuristic-only；prior-vs-heuristic exact score matches `20/20`；weak prior/BC/action-type aux/context variants 均未通过 `2 x 500`
- 产物：`docs/04_experiments/m15_final_boundary_report.md`
- 已更新文档：`m15_final_boundary_report.md`、`decision_log.md`、`task_board.md`、`results_summary.md`、`experiment_records.md`
- 备注：M15 性能型路线暂停，转为 structured graph-action PPO 重构的边界/负结果资产。
- 下一步：论文写作中使用 M15 作为机制分析/负结果；若继续算法创新，需要另起新的 policy/training objective 重建。

## 2026-06-01 01:40 Asia/Shanghai - M15 minimal context-feature tiny diagnostic

- 类型：debug / training-evaluation smoke
- 状态：completed
- 命令：`python -m pytest tests/test_m15_structured_policy.py tests/test_m15_heuristic_baseline.py tests/test_action_catalog.py`；`scripts/train_m15_structured_ppo.py --train-updates 1 --rollout-steps 20 --ppo-epochs 2 --eval-episodes 2 --eval-steps 500 --seed 1550 --heuristic-prior-coef 0.0 --bc-warmstart-steps 100 --bc-warmstart-epochs 20 --bc-lr 0.001 --bc-target-mode action_type --bc-action-type-aux-coef 1.0 --action-type-prior-coef 2.0`
- 配置：M15 candidate feature 新增最小 context features：host alert、host subnet priority/responsibility、traffic intended/current/critical、traffic repair/block eligibility；不使用 heuristic prior
- 方法：M15 structured graph-action PPO + minimal heuristic-state/context candidate features + action-type auxiliary head
- 场景：default_eval
- Seed：1550
- 持续时间：约 53 秒
- 关键指标：核心测试 `18 passed`；score `-6915.0`，invalid `0.0`，critical `0.0`，match/divergence `0.0423/0.9577`，selected heads `node=4990`，action type `Analyse=4990`，BC loss `1.4681`，action-type aux loss `1.3942`
- 产物：`runs/m15_structured_ppo_context_actiontype_aux_1u_2x500_seed1550/`
- 已更新文档：`results_summary.md`、`experiment_records.md`、`task_board.md`、`m15_structured_graph_ppo_research_plan.md`
- 备注：最小 context feature 没有解除全 Analyse collapse，且 score 弱于上一轮 action-type auxiliary head。至此 weak prior、no-prior、exact BC、action-type soft BC、action-type aux、minimal context feature 均未通过 `2 x 500` 小门控。
- 下一步：暂停 M15 性能型路线；整理为结构化动作 PPO 重构的边界/负结果，除非后续明确重建 policy/training objective，而不是继续微调当前 candidate scorer。

## 2026-06-01 01:33 Asia/Shanghai - M15 action-type auxiliary tiny diagnostic

- 类型：debug / training-evaluation smoke
- 状态：completed
- 命令：`python -m pytest tests/test_m15_structured_policy.py tests/test_m15_heuristic_baseline.py tests/test_action_catalog.py`；`scripts/train_m15_structured_ppo.py --train-updates 1 --rollout-steps 20 --ppo-epochs 2 --eval-episodes 2 --eval-steps 500 --seed 1540 --heuristic-prior-coef 0.0 --bc-warmstart-steps 100 --bc-warmstart-epochs 20 --bc-lr 0.001 --bc-target-mode action_type --bc-action-type-aux-coef 1.0 --action-type-prior-coef 2.0`
- 配置：M15 policy 新增 action-type auxiliary head；BC 阶段训练 action-type aux loss；eval 阶段使用 learned action-type prior bias，不使用 heuristic prior
- 方法：M15 structured graph-action PPO + action-type soft BC + action-type auxiliary head + no heuristic prior
- 场景：default_eval
- Seed：1540
- 持续时间：约 53 秒
- 关键指标：核心测试 `17 passed`；score `-5738.5`，invalid `0.0`，critical `0.0`，match/divergence `0.0311/0.9689`，selected heads `node=4990`，action type `Analyse=4990`，BC loss `1.4857`，action-type aux loss `1.3759`
- 产物：`runs/m15_structured_ppo_actiontype_aux_prior2_1u_2x500_seed1540/`
- 已更新文档：`results_summary.md`、`experiment_records.md`、`task_board.md`、`m15_structured_graph_ppo_research_plan.md`
- 备注：action-type aux 相比 action-type soft BC 的 score 有改善，但仍是全 Analyse collapse，没有学到 Remove/Restore/traffic 分支；不能进入 5 x 500。
- 下一步：M15 性能路线继续 Hold。若继续，只允许最小 heuristic-state/context feature 的 `2 x 500` tiny gate；否则应把当前 M15 写成结构化动作 PPO 重构的边界/负结果。

## 2026-06-01 01:24 Asia/Shanghai - M15 action-type soft BC no-prior tiny diagnostic

- 类型：debug / training-evaluation smoke
- 状态：completed
- 命令：`python -m pytest tests/test_m15_structured_policy.py tests/test_m15_heuristic_baseline.py tests/test_action_catalog.py`；`scripts/train_m15_structured_ppo.py --train-updates 1 --rollout-steps 20 --ppo-epochs 2 --eval-episodes 2 --eval-steps 500 --seed 1532 --heuristic-prior-coef 0.0 --bc-warmstart-steps 100 --bc-warmstart-epochs 20 --bc-lr 0.001 --bc-target-mode action_type`
- 配置：默认 `exact_action` BC 保持不变；新增显式 `--bc-target-mode action_type`，将 supervised target 从单个 heuristic candidate 放宽为同 action_type 的候选集合
- 方法：M15 structured graph-action PPO + action-type soft behavior-cloning warm-start + no heuristic prior evaluation
- 场景：default_eval
- Seed：1532
- 持续时间：约 49 秒
- 关键指标：核心测试 `15 passed`；score `-7710.0`，invalid `0.0`，critical `0.0`，match/divergence `0.0459/0.9541`，selected heads `node=4990`，action type `Analyse=4990`，BC loss `1.4465`，mean target set size `15.17`
- 产物：`runs/m15_structured_ppo_bc_actiontype100e20_prior0_1u_2x500_seed1532/`
- 已更新文档：`results_summary.md`、`experiment_records.md`、`task_board.md`、`m15_structured_graph_ppo_research_plan.md`
- 备注：action-type soft BC 能降低 supervised loss，但评估仍坍缩为全 Analyse；说明仅放宽 target 集合不足以学到 heuristic 的 remove/restore/traffic 分支。
- 下一步：停止继续改 BC target 形式；若继续 M15，优先加入最小 heuristic-state/context feature 或显式 head/action-type auxiliary head，再用 `2 x 500` tiny gate 验证。禁止 `5/20/100 x 500`。

## 2026-06-01 01:15 Asia/Shanghai - M15 BC warm-start no-prior tiny diagnostics

- 类型：debug / training-evaluation smoke
- 状态：completed
- 命令：`scripts/train_m15_structured_ppo.py --train-updates 1 --rollout-steps 20 --ppo-epochs 2 --eval-episodes 2 --eval-steps 500 --seed 1530 --heuristic-prior-coef 0.0 --bc-warmstart-steps 20 --bc-warmstart-epochs 5`；`scripts/train_m15_structured_ppo.py --train-updates 1 --rollout-steps 20 --ppo-epochs 2 --eval-episodes 2 --eval-steps 500 --seed 1531 --heuristic-prior-coef 0.0 --bc-warmstart-steps 100 --bc-warmstart-epochs 20 --bc-lr 0.001`
- 配置：默认关闭的 BC warm-start 入口；structured candidate scorer，graph mode `hetero_entity_v2`，preference mode `static`；eval 阶段使用 shadow heuristic divergence logging
- 方法：M15 structured graph-action PPO + heuristic behavior-cloning warm-start + no heuristic prior evaluation
- 场景：default_eval
- Seed：1530、1531
- 持续时间：每个 tiny run 约 41-48 秒
- 关键指标：BC20e5 prior0：score `-7265.0`，invalid `0.0`，critical `0.0`，match/divergence `0.0345/0.9655`，selected heads `node=2776,edge=2214`，traffic action rate `0.4437`；BC100e20 prior0：score `-9301.5`，invalid `0.0`，critical `0.0`，match/divergence `0.0423/0.9577`，selected heads `node=4990`，action type `Analyse=4990`
- 产物：`runs/m15_structured_ppo_bc20e5_prior0_1u_2x500_seed1530/`；`runs/m15_structured_ppo_bc100e20_prior0_1u_2x500_seed1531/`
- 已更新文档：`results_summary.md`、`experiment_records.md`、`task_board.md`、`m15_structured_graph_ppo_research_plan.md`
- 备注：BC warm-start 工程入口可用且默认关闭，但当前 exact-action BC 不能解决 no-prior collapse。弱 BC 仍偏 edge/traffic，强 BC 转为全 Analyse collapse；这说明只模仿 heuristic 的精确候选位置不足以学到 heuristic 的上下文分支，尤其 round-robin/告警响应/traffic prior 的内部状态与目标选择没有被模型充分表达。
- 下一步：停止单纯加大 BC epoch；优先做更低成本的 head/action-type 分层 BC、candidate scoring label smoothing、或向 policy 输入加入最小可审计的 heuristic-state/context 特征，然后再跑 `2 x 500` tiny gate。

## 2026-06-01 01:05 Asia/Shanghai - M15 weak-prior shadow-divergence tiny diagnostics

- 类型：debug / training-evaluation smoke
- 状态：completed
- 命令：`python -m pytest tests/test_m15_structured_policy.py tests/test_m15_heuristic_baseline.py tests/test_action_catalog.py`；`scripts/train_m15_structured_ppo.py --train-updates 1 --rollout-steps 20 --ppo-epochs 2 --eval-episodes 2 --eval-steps 500 --seed 1520 --heuristic-prior-coef 0.5`；`scripts/train_m15_structured_ppo.py --train-updates 1 --rollout-steps 20 --ppo-epochs 2 --eval-episodes 2 --eval-steps 500 --seed 1524 --heuristic-prior-coef 0.1`；`scripts/train_m15_structured_ppo.py --train-updates 1 --rollout-steps 20 --ppo-epochs 2 --eval-episodes 2 --eval-steps 500 --seed 1523 --heuristic-prior-coef 0.0`
- 配置：structured candidate scorer，graph mode `hetero_entity_v2`，preference mode `static`；新增 evaluation shadow heuristic logging，输出 `heuristic_prior_match_count`、`heuristic_prior_decision_count`、`heuristic_prior_match_rate`、`policy_vs_heuristic_action_divergence_rate`
- 方法：M15 structured graph-action PPO weak-prior / no-prior tiny gate diagnostics
- 场景：default_eval
- Seed：1520、1524、1523
- 持续时间：每个 tiny run 约 36-39 秒；测试约 4 秒
- 关键指标：核心测试 `12 passed`；prior 0.5：score `-1356.0`、invalid `0.0`、critical `0.0`、match rate `1.0`、divergence `0.0`；prior 0.1 shadow：score `-1709.0`、invalid `0.0`、critical `0.0`、match rate `1.0`、divergence `0.0`；prior 0.0 shadow：score `-8134.0`、invalid `0.0`、critical `0.0`、match rate `0.0371`、divergence `0.9629`、selected heads `edge=4750,node=240`
- 产物：`runs/m15_structured_ppo_tiny_prior05_1u_2x500_seed1520/`；`runs/m15_structured_ppo_tiny_prior01_shadow_1u_2x500_seed1524/`；`runs/m15_structured_ppo_tiny_prior0_shadow_1u_2x500_seed1523/`
- 已更新文档：`results_summary.md`、`experiment_records.md`、`metrics.md`、`task_board.md`、`m15_structured_graph_ppo_research_plan.md`
- 备注：prior 0.1/0.5 仍然完全锁定 heuristic；no-prior 可以显著偏离 heuristic，但偏离方向是坏的 edge/BlockTrafficZone collapse。`m15_structured_ppo_tiny_prior0_1u_2x500_seed1522` 在 shadow logging 修正前运行，policy-vs-heuristic 指标不作为正式对照。
- 下一步：不要继续扫 prior 系数；优先实现 behavior-cloning warm-start 或更直接的 critic/initialization 修复，再用 `2 x 500` tiny gate 验证是否能在不 heuristic-lock 的前提下保持安全与性能。

## 2026-06-01 00:44 Asia/Shanghai - M15 prior PPO vs pure heuristic 20x500 diagnostic

- 类型：diagnostic
- 状态：completed
- 命令：`scripts/smoke_m15_baselines.py --method heuristic --episodes 20 --episode-steps 500 --seed 2513 --run-id m15_heuristic_baseline_20x500_seed2513_aligned`；`scripts/analyze_m15_policy_vs_heuristic.py --policy-run runs/m15_structured_ppo_prior3_perf_1u_20x500_seed1513 --heuristic-run runs/m15_heuristic_baseline_20x500_seed2513_aligned --out-dir runs/m15_prior_vs_heuristic_20x500_diagnostic`
- 配置：与 M15 prior PPO 20x500 对齐的 eval seed range 2513-2532
- 方法：pure heuristic baseline 对照 + per-episode policy-vs-heuristic alignment diagnostic
- 场景：default_eval
- Seed：2513-2532
- 持续时间：未记录
- 关键指标：policy mean `-1855.8`，heuristic mean `-1855.8`，mean delta `0.0`，exact score matches `20/20`，action summary mismatches `0`
- 产物：`runs/m15_heuristic_baseline_20x500_seed2513_aligned/`；`runs/m15_prior_vs_heuristic_20x500_diagnostic/`
- 已更新文档：`results_summary.md`、`experiment_records.md`、`task_board.md`、`m15_structured_graph_ppo_research_plan.md`
- 备注：heuristic-prior PPO 当前等价于 pure heuristic 行为，不能作为学习型提升证据；禁止进入 100x500。
- 下一步：更弱 prior、evaluation divergence logging、BC warm-start 或 traffic prior 保守化的小门控。


## 2026-06-01 00:34 Asia/Shanghai - M15 heuristic-prior 20x500 performance gate

- 类型：evaluation gate
- 状态：completed
- 命令：`scripts/train_m15_structured_ppo.py --train-updates 1 --rollout-steps 20 --ppo-epochs 2 --eval-episodes 20 --eval-steps 500 --seed 1513 --heuristic-prior-coef 3.0`
- 配置：structured candidate scorer，graph mode `hetero_entity_v2`，preference mode `static`，heuristic prior coef `3.0`
- 方法：M15 structured graph-action PPO + M15 strong heuristic logit prior
- 场景：default_eval
- Seed：1513，eval seeds 2513-2532
- 持续时间：未记录
- 关键指标：score `-1855.8`，invalid `0.0`，critical block `0.0`，restore rate `0.098677`，traffic action rate `0.011403`，checkpoint reload success
- 产物：`runs/m15_structured_ppo_prior3_perf_1u_20x500_seed1513/`
- 已更新文档：`results_summary.md`、`experiment_records.md`、`task_board.md`、`m15_structured_graph_ppo_research_plan.md`
- 备注：安全与动作分布通过，但 performance gate 未通过；禁止进入 100 x 500。
- 下一步：低成本诊断 per-episode variance、pure heuristic 20x500 对照、traffic prior 保守化或 behavior-cloning warm-start；不扩大 official-style。


## 2026-06-01 00:26 Asia/Shanghai - M15 heuristic-prior 5x500 small pilot

- 类型：evaluation pilot
- 状态：completed
- 命令：`scripts/train_m15_structured_ppo.py --train-updates 1 --rollout-steps 20 --ppo-epochs 2 --eval-episodes 5 --eval-steps 500 --seed 1512 --heuristic-prior-coef 3.0`
- 配置：structured candidate scorer，graph mode `hetero_entity_v2`，preference mode `static`，heuristic prior coef `3.0`
- 方法：M15 structured graph-action PPO + M15 strong heuristic logit prior
- 场景：default_eval
- Seed：1512，eval seeds 2512-2516
- 持续时间：未记录
- 关键指标：score `-1226.2`，invalid `0.0`，critical block `0.0`，restore rate `0.091383`，traffic action rate `0.011383`，checkpoint reload success
- 产物：`runs/m15_structured_ppo_prior3_pilot_1u_5x500_seed1512/`
- 已更新文档：`results_summary.md`、`experiment_records.md`、`task_board.md`、`m15_structured_graph_ppo_research_plan.md`
- 备注：5 x 500 小 pilot 继续优于 heuristic-only，且未出现 global collapse；允许进入 20 x 500 小规模性能判断，不允许直接进入 100 x 500。
- 下一步：运行 20 x 500，若仍显著优于 heuristic-only 且 safety/head distribution 干净，再讨论 100 x 500 official-style confirm。


## 2026-06-01 00:22 Asia/Shanghai - M15-2 heuristic-prior tiny structured PPO gate

- 类型：training/evaluation smoke
- 状态：completed
- 命令：`scripts/train_m15_structured_ppo.py --train-updates 1 --rollout-steps 20 --ppo-epochs 2 --eval-episodes 2 --eval-steps 500 --seed 1511 --heuristic-prior-coef 3.0`
- 配置：structured candidate scorer，graph mode `hetero_entity_v2`，preference mode `static`，heuristic prior coef `3.0`
- 方法：M15 node/edge/global structured action PPO + M15 strong heuristic logit prior
- 场景：default_eval
- Seed：1511，eval seeds 2511/2512
- 持续时间：未记录
- 关键指标：score `-1477.5`，invalid `0.0`，critical block `0.0`，restore rate `0.088377`，traffic action rate `0.011222`，checkpoint reload success
- 产物：`runs/m15_structured_ppo_tiny_prior3_1u_2x500_seed1511/`
- 已更新文档：`results_summary.md`、`experiment_records.md`、`task_board.md`、`m15_structured_graph_ppo_research_plan.md`
- 备注：相较无 prior tiny PPO，Monitor/global collapse 已修复；相较 heuristic-only，score 有小幅改善。允许进入 5 x 500 小 pilot，但不得直接进入 20/100 x 500。
- 下一步：M15-2/3 之间执行 `5 x 500` 小 pilot，检查是否保持优于 heuristic-only、invalid=0、critical=0、action head 不 collapse。


## 2026-06-01 00:15 Asia/Shanghai - M15-2 tiny structured graph-action PPO gate

- 类型：training/evaluation smoke
- 状态：completed
- 命令：`scripts/train_m15_structured_ppo.py --train-updates 1 --rollout-steps 20 --ppo-epochs 2 --eval-episodes 2 --eval-steps 500 --seed 1510`
- 配置：structured candidate scorer，graph mode `hetero_entity_v2`，preference mode `static`，未启用 M14 evidence override
- 方法：M15 node/edge/global structured action candidate PPO tiny gate
- 场景：default_eval
- Seed：1510，eval seeds 2510/2511
- 持续时间：未记录
- 关键指标：score `-2345.5`，invalid `0.0`，critical block `0.0`，restore rate `0.01483`，traffic action rate `0.0`，checkpoint reload success
- 产物：`runs/m15_structured_ppo_tiny_1u_2x500_seed1510/`
- 已更新文档：`results_summary.md`、`experiment_records.md`、`task_board.md`、`m15_structured_graph_ppo_research_plan.md`
- 备注：工程闭环通过，但性能弱于 heuristic-only 且 action distribution 出现 Monitor/global collapse；不进入 5 x 500。
- 下一步：M15-2 继续做低成本修复，例如 heuristic warm-start/behavior cloning、entropy/head-balance gate、edge/node head prior 或更长但仍 tiny 的 rollout；修复前不扩大实验。


## 2026-06-01 00:04 Asia/Shanghai - M15-1 random-valid / heuristic baseline 1x500 smokes

- 类型：baseline smoke
- 状态：completed
- 命令：`scripts/smoke_m15_baselines.py --method random-valid --episodes 1 --episode-steps 500 --seed 1503`；`scripts/smoke_m15_baselines.py --method heuristic --episodes 1 --episode-steps 500 --seed 1504`
- 配置：CAGE4 root `/home/waylandlee/cc4`，graph mode `hetero_entity_v2`，preference mode `static`
- 方法：M15 structured action random-valid 下界；M15 strong heuristic baseline，包含 valid host awareness、round-robin Analyse、Restore/Remove reactive policy、traffic policy prior
- 场景：default_eval
- Seed：1503 / 1504
- 持续时间：random-valid `未记录` 秒；heuristic `未记录` 秒
- 关键指标：random-valid score `-6368`，invalid `0.0`，node/edge grounding `1/1`；heuristic score `-1707`，invalid `0.0`，critical block `0.0`，node/edge grounding `1/1`
- 产物：`runs/m15_random_valid_baseline_smoke_1x500_seed1503/`；`runs/m15_heuristic_baseline_smoke_1x500_seed1504/`
- 已更新文档：`results_summary.md`、`task_board.md`、`m15_structured_action_space_spec.md`、`m15_structured_graph_ppo_research_plan.md`
- 备注：两个 smoke 均未训练 PPO，未启用 M14 evidence override。heuristic-only 明显优于 random-valid，但仍远弱于 KEEP reproduced，因此只能作为进入 tiny PPO 的接口门控，不构成性能主表结论。
- 下一步：进入 M15-2 tiny PPO train + `2 x 500` eval；小门未过前不启动 5/20/100 x 500。

# 实验记录

本文件是 CAGE4 Graph Entity-HMARL 项目的持续实验记录。请将最新记录追加到最前面。成功、失败、部分完成和诊断类运行都需要记录。


## 2026-05-31 23:55 Asia/Shanghai - m15-graph-grounding-smoke-1x20-seed1502

- 类型：interface/smoke/graph-grounding
- 状态：已完成；M15-1 structured action candidates 到 operational graph node/edge grounding 的 1x20 smoke 通过。
- 命令：`PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/smoke_m15_graph_grounding.py --episodes 1 --episode-steps 20 --seed 1502 --run-id m15_graph_grounding_smoke_1x20_seed1502 --overwrite`
- 配置：`cc4` conda 环境；CAGE4 root `/home/waylandlee/cc4`；`graph_mode=hetero_entity_v2`；`preference_mode=static`；random-valid structured candidates；不训练、不加载模型。
- 方法：每步为每个 agent 构造 entity observation 和 hetero graph，检查 node candidates 是否映射到 host targets，edge candidates 是否映射到 action-oriented `traffic_action_targets`。
- 场景：default CAGE4 Scenario4，requested 1 episode x 20 steps；环境在 19 个 multi-agent steps 后结束。
- Seed：1502。
- 持续时间：约数秒。
- 关键指标：steps 19；mean_step_mean_reward_score -75.0；invalid action rate 0.0；mission critical block rate 0.0；node grounding rate 1.0；edge grounding rate 1.0；missing node/edge candidate count 均为 0；selected head distribution 为 node 59、edge 32、global 4。
- 产物：`scripts/smoke_m15_graph_grounding.py`；`runs/m15_graph_grounding_smoke_1x20_seed1502/`；`src/cage4_eahmarl/envs/graph_builder.py` 新增 `traffic_action_targets` metadata。
- 已更新文档：`docs/04_experiments/experiment_records.md`、`docs/04_experiments/results_summary.md`、`docs/04_experiments/m15_graph_state_schema.md`、`docs/00_project_management/task_board.md`。
- 备注：首次 graph smoke 暴露 traffic action label 方向与原 graph `traffic_targets` 方向不一致；已通过新增 action-oriented `traffic_action_targets` 修复，不改变旧图张量。`tests/test_graph_builder.py` 8 passed。
- 下一步：M15-1 可进入 strong heuristic baseline spec / heuristic-only smoke；仍不启动 PPO。


## 2026-05-31 23:40 Asia/Shanghai - m15-action-translation-smoke-1x20-seed1501

- 类型：interface/smoke/action-translation
- 状态：已完成；M15-1 structured action candidate 到 BlueEnterpriseWrapper action index 的 1x20 smoke 通过。
- 命令：`PYTHONPATH=src:. /home/waylandlee/miniconda3/bin/conda run -n cc4 python scripts/smoke_m15_action_translation.py --episodes 1 --episode-steps 20 --seed 1501 --run-id m15_action_translation_smoke_1x20_seed1501 --overwrite`
- 配置：`cc4` conda 环境；CAGE4 root `/home/waylandlee/cc4`；`pad_spaces=True`；random-valid structured candidates；不训练、不加载模型、不启用 heuristic prior 或 evidence override。
- 方法：每步用 `ActionCatalog.from_env` 读取 wrapper labels/masks，过滤 valid `node/edge/global` candidates，随机选择并提交原始 action index。
- 场景：default CAGE4 Scenario4，requested 1 episode x 20 steps；环境在 19 个 multi-agent steps 后结束。
- Seed：1501。
- 持续时间：约数秒。
- 关键指标：steps 19；mean_sum_agent_return -205.0；mean_agent_return/step_mean_reward_score -41.0；invalid action rate 0.0；mission critical block rate 0.0；selected head distribution 为 node 66、edge 25、global 4；missing node/edge target count 均为 0。
- 产物：`scripts/smoke_m15_action_translation.py`；`runs/m15_action_translation_smoke_1x20_seed1501/`；`docs/04_experiments/m15_structured_action_space_spec.md`；`docs/04_experiments/m15_graph_state_schema.md`。
- 已更新文档：`docs/04_experiments/experiment_records.md`、`docs/04_experiments/results_summary.md`、`docs/00_project_management/task_board.md`。
- 备注：测试 `tests/test_action_catalog.py tests/test_rule_baseline.py tests/test_rule_mediator.py tests/test_scoring_mediator.py` 为 14 passed；单独 `tests/test_action_catalog.py` 为 3 passed。
- 下一步：M15-1 继续做 graph builder / action grounding smoke，检查 structured candidates 是否能映射到 operational graph nodes/edges。


## 2026-05-31 23:20 Asia/Shanghai - m15-evaluator-alignment-m8-keep-20260531

- 类型：interface/evaluation-alignment/documented-smoke
- 状态：已完成；M15-0 evaluator alignment 小门通过，不涉及训练或大规模评估。
- 命令：`PYTHONPATH=src:. python3 scripts/align_m15_evaluator_metrics.py --project-run-dir runs/m8_official_style_100x500_dynamic_seed702_eval5001 --project-run-label 'M8 dynamic Graph-HMARL' --include-keep-reproduced --output-dir runs/m15_eval_alignment_m8_keep_20260531`
- 配置：读取已有 M8 official-style 100x500 `metrics.csv`；KEEP 使用已复现的 100x500 mean/std；不调用 CAGE4 环境。
- 方法：新增显式指标链 `sum_agent_return`、`mean_agent_return`、`step_mean_reward_score`；对 legacy M8 run 使用 `mean_agent_return` 作为 `step_mean_reward_score` fallback。
- 场景：M15-0 evaluator alignment；M8 default_eval official-style 与 KEEP upstream evaluator 对齐。
- Seed：M8 train 702 / eval 5001-5100；KEEP seed 5001。
- 持续时间：约数秒。
- 关键指标：M8 aligned `mean_step_mean_reward_score=-6706.21`、std 1457.416984、invalid max 0、mission critical block max 0；KEEP `mean_step_mean_reward_score=-195.1`、std 65.2865。
- 产物：`scripts/align_m15_evaluator_metrics.py`；`docs/04_experiments/m15_evaluator_alignment_spec.md`；`runs/m15_eval_alignment_m8_keep_20260531/`。
- 已更新文档：`docs/04_experiments/metrics.md`、`docs/04_experiments/results_summary.md`、`docs/04_experiments/experiment_records.md`、`docs/00_project_management/task_board.md`。
- 备注：测试 `tests/test_m15_evaluator_alignment.py tests/test_run_logger.py` 为 12 passed；`tests/test_m7_experiments.py` 为 56 passed。系统 Python 缺少 pytest，最终使用 `/home/waylandlee/miniconda3/bin/conda run -n cc4` 验证。
- 下一步：进入 M15-1，先做 structured action enumerator / graph state schema，不启动 PPO 或大评估。

## 2026-05-31 08:38 Asia/Shanghai - keep-official-style-100x500-seed5001

- 类型：external-baseline/reproduction/evaluation/official-style
- 状态：已完成；KEEP 本地 100x500 复现通过，可作为论文外部强基线候选，但需标注 reward 聚合口径差异。
- 命令：`PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/external_baselines/keep_cage4_submission conda run -n cc4 python evaluation.py --max-eps 100 --seed 5001 --distribute 1`
- 配置：KEEP upstream `cage-4-submission`；CybORG v4.0；conda 环境 `cc4`；CybORG 包根 `/home/waylandlee/cc4`；KEEP repo `/home/waylandlee/research-proposal/external_baselines/keep_cage4_submission`。
- 方法：Cybermonic KEEP，Graph-based PPO With Intra-agent Communication，5 个 blue agents，加载 `weights/gnn_ppo-0.pt` 到 `gnn_ppo-4.pt`。
- 场景：KEEP upstream `evaluation.py`，`Scenario4`，`EnterpriseScenarioGenerator`，episode length 500。
- Seed：5001。
- 持续时间：import smoke 约 6.9 秒；2x500 runtime smoke 0:00:33.510440；5x500 pilot 0:01:20.170554；100x500 official-style 0:25:47.827159。
- 关键指标：import smoke 通过，CybORG version 4.0，5 个 KEEP agents 加载成功；2x500 mean -271.5、std 84.1457；5x500 mean -174.6、std 58.7988；100x500 mean -195.1、std 65.2865。
- 产物：`/home/waylandlee/research-proposal/external_baselines/keep_cage4_submission`；`docs/04_experiments/m8_keep_comparison_protocol.md`。
- 已更新文档：`docs/04_experiments/experiment_records.md`、`docs/04_experiments/results_summary.md`、`docs/04_experiments/m8_keep_comparison_protocol.md`、`docs/00_project_management/task_board.md`。
- 备注：KEEP 原始 CLI 不暴露 `write_to_file=True`，因此本轮以终端输出作为关键结果证据；upstream 脚本的 score 是每步 `mean(rew.values())` 后求和，而 M8 文档中的 `total_return` 是 5 个 agent return 求和，论文主表必须显式说明 metric definition。
- 下一步：论文表格中将 KEEP 放入 reproduced external baseline；如需严格 leaderboard 口径，后续再做 evaluator/reward aggregation alignment，不直接把 M8 raw total return 与 KEEP upstream score 裸比。

## 2026-05-31 04:34 Asia/Shanghai - m8-official-style-100x500-dynamic-seed702

- 类型：evaluation/official-style/long-horizon/baseline-freeze
- 状态：已完成 / M8 official-style 主线结果已冻结，可进入 KEEP 隔离复现审批
- 命令：`PYTHONPATH=src conda run -n cc4 python scripts/evaluate.py --checkpoint runs/m8_paper_table_confirm_train_graph_hmarl_graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007_seed702/checkpoint.pt --episodes 100 --episode-steps 500 --seed 5001 --out-dir runs --run-id m8_official_style_100x500_dynamic_seed702_eval5001 --preference-mode history_soft --head-mode personalized --mediator-mode rule --eval-scenario default_eval --graph-mode dynamic --record-intents --ablation official_style_100x500 --tag m8_official_style --train-seed 702 --eval-seed-group official5001 --action-selection-topk 3 --intent-selection-mode responsibility --intent-tiebreak-margin 0.07 --overwrite`
- 配置：M8 Graph-HMARL dynamic personalized 主线；train seed 702 checkpoint；default_eval；100 episodes x 500 steps；eval seeds 5001-5100；不训练。
- 前置门控：`1x500` smoke 通过，`5x500` pilot 通过；两者 invalid/safety/critical 指标均为 0。
- 关键指标：mean return -33531.05；std 7287.085；median -33210.0；min/max -53990.0/-19615.0；invalid max 0.0；mission critical block max 0.0；mean traffic-control action rate 0.2；mean intent entropy 1.737614；mean intent probability entropy 1.778050；mean tie-break rate 0.134273。
- 产物：`runs/m8_official_style_smoke_1x500_dynamic_seed702_eval5001`；`runs/m8_official_style_pilot_5x500_dynamic_seed702_eval5001`；`runs/m8_official_style_100x500_dynamic_seed702_eval5001`；`configs/m8_official_style_eval.json`；`docs/04_experiments/m8_keep_comparison_protocol.md`。
- 备注：100x500 action-selection log 为 249,500 行，run 目录约 2.3G。结果说明 M8 可在 long-horizon official-style 协议下稳定运行且动作合法，但 return 绝对值很低，需要 KEEP 同协议复现后判断相对强弱。
- 下一步：在隔离目录克隆 KEEP，先做 KEEP 5x500 smoke，再决定是否跑 KEEP 100x500。

## 2026-05-31 03:52 Asia/Shanghai - m14-evidence-source-inventory-seed702-m14-4

- 类型：code/offline-inventory/context-audit/stop-gate
- 状态：已完成 / 没有未用 clean-helpful evidence source；不扩展到 single-intervention、closed-loop 或训练
- 命令：`python scripts/inventory_m14_evidence_sources.py --runs-dir runs --out-dir runs/m14_evidence_source_inventory_seed702_m14_4 --label m14_evidence_source_inventory_seed702_m14_4 --overwrite`
- 配置：扫描 `runs/` 下已有 `policy_action_candidate_context_rows.csv`、`policy_checkpoint_outcome_rows.csv`、`policy_candidate_outcome_rows.csv`、`single_intervention_rows.csv`；只做 CSV inventory，不调用 CAGE4 环境。
- 方法：对每个候选 evidence source 统计 helpful/harmful/neutral、mean return delta、context/entity/candidate 字段、clean-like rows，并按 current core / mixed helpful-harmful / harmful-or-neutral / neutral-only 分类。
- 场景：项目现有 M13/M14 offline evidence CSV。
- Seed：主要为 seed702；seed703 文件标为 cross-train-seed/oracle diagnostic。
- 持续时间：约数秒，未记录精确耗时。
- 关键指标：candidate files 43；clean helpful candidate files 0；source classes 为 current_m14_core_source=4、mixed_helpful_harmful_source=22、harmful_or_neutral_only_source=13、neutral_only_source=4；M14 actions 为 already_audited_in_m14=4、do_not_expand_without_profile_gate=22、do_not_expand_negative_or_neutral_only=13、do_not_expand_no_positive_signal=4。
- 主要发现：23 个 helpful-bearing source 中，除了已纳入 M14 core 的 source，其余均为 likely raw/subset、cross-seed diagnostic 或 mixed helpful/harmful；没有新的文件级 clean helpful source 可安全进入 M14 evidence expansion。
- 产物：`scripts/inventory_m14_evidence_sources.py`；`runs/m14_evidence_source_inventory_seed702_m14_4/m14_evidence_source_inventory.csv`；`m14_evidence_source_inventory_audit.md`。
- 已更新文档：`docs/04_experiments/experiment_records.md`、`docs/04_experiments/m14_hetero_evidence_gated_plan.md`、`docs/00_project_management/decision_log.md`、`docs/00_project_management/task_board.md`。
- 备注：M14-4 是 stop-gate，不是性能实验。它证明当前项目已有 CSV 中没有未用的 clean-helpful source 可以解锁 A/B gate。没有新外部或新生成证据前，不得继续扩大 M14 到环境交互实验。
- 下一步：M14 进入 offline diagnostic/safety audit 收敛状态；只有用户明确批准并提供新证据源时，才重新打开 evidence expansion。

## 2026-05-31 03:40 Asia/Shanghai - m14-positive-gate-profile-audit-seed702-expanded-m14-3

- 类型：code/offline-smoke/context-audit/positive-gate-diagnostic
- 状态：已完成 / M14 positive gate 继续 Hold；不进入 single-intervention、closed-loop 或训练
- 命令：`python scripts/analyze_m14_positive_gate_profiles.py --evidence-rows runs/m14_evidence_dataset_seed702_expanded_m14_1/m14_evidence_rows.csv --out-dir runs/m14_positive_gate_profile_audit_seed702_expanded_m14_3 --label m14_positive_gate_profile_audit_seed702_expanded_m14_3 --overwrite`
- 配置：读取 M14-1 expanded evidence rows；profile families 包括 exact transition、source/policy exact transition、action-target role/subnet、ranked target context、relation state context、entity responsibility context，以及 target-only selector profiles；A/B 仍要求 clean、harmful=0、跨 helpful run label 与多 transition/target 覆盖。
- 方法：只做离线 positive-gate profile audit，不调用 CAGE4 环境，不训练，不运行 leaderboard 协议；对每个 helpful-bearing profile 输出 A/B/C/D 评级、target-only selector eligibility 和 no-go reasons。
- 场景：seed702 M14 expanded evidence，共 2358 rows。
- Seed：seed702；run labels 来自 expanded evidence 输入。
- 持续时间：约数秒，未记录精确耗时。
- 关键指标：helpful-bearing profiles 31；rating counts 为 C=12、D=19；A/B promotable profiles 0；A/B target-only selector profiles 0；最常见阻断原因为 `single_source_family=31`、`insufficient_state_or_target_coverage=23`、`harmful_rows_present=19`、`insufficient_helpful_run_labels=10`。
- 主要发现：target-only exact clue `DeployDecoy office_network_subnet_server_host_1->DeployDecoy office_network_subnet_user_host_4` 为 C 级，虽有 2 个 helpful run labels，但只覆盖 1 个 transition / 1 个 target 且单 source family；`Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0` 等 wider profile 为 D 级，因为 18 helpful 同时伴随 38 harmful。
- 产物：`scripts/analyze_m14_positive_gate_profiles.py`；`runs/m14_positive_gate_profile_audit_seed702_expanded_m14_3/m14_positive_gate_profile_summary.csv`；`m14_positive_gate_promotable_candidates.csv`；`m14_positive_gate_target_selector_candidates.csv`；`m14_positive_gate_audit.md`。
- 已更新文档：`docs/04_experiments/experiment_records.md`、`docs/04_experiments/m14_hetero_evidence_gated_plan.md`、`docs/00_project_management/decision_log.md`、`docs/00_project_management/task_board.md`。
- 备注：M14-3 把 positive gate 分支的 No-Go 原因具体化：当前正向证据不是可泛化 state-conditioned gate，而是 source-local / exact clue 或 mixed harmful profile。不得因此启动 closed-loop smoke、训练、Stage 6 actor/action-head 集成或 `100 episodes x 500 steps` leaderboard 协议。
- 下一步：除非发现新的 A/B 级 evidence source，否则 M14 只能作为 offline diagnostic/safety audit 支线；若继续，只能做低成本人工 profile audit 或补充已有 CSV 来源。

## 2026-05-31 03:28 Asia/Shanghai - m14-evidence-dataset-seed702-expanded-m14-1

- 类型：code/offline-smoke/context-audit/safety-diagnostic
- 状态：已完成 / M14 positive gate 继续 Hold；不进入 closed-loop
- 命令：`python scripts/build_m14_evidence_dataset.py --label m14_evidence_dataset_seed702_expanded_m14_1 --input policy_checkpoint_active_top10=runs/m13_stage4_policy_checkpoint_outcome_labels_seed702_active_top10 --input relation_single_default=runs/m13_stage5_single_intervention_default_seed702 --input relation_single_mission=runs/m13_stage5_single_intervention_mission_seed702 --input relation_single_unseen=runs/m13_stage5_single_intervention_unseen_seed702 --out-dir runs/m14_evidence_dataset_seed702_expanded_m14_1 --overwrite`
- 配置：只读已有 policy/checkpoint outcome labels 与 relation single-intervention CSV；不训练、不评估 CAGE4、不运行 leaderboard 协议。
- 方法：增强 `build_m14_evidence_dataset.py` 以识别 `policy_checkpoint_outcome_rows.csv`、保留 `source_policy_label`，并对 relation single-intervention rows 从 action label 推断 target/role/subnet；随后按同一 A/B/C/D gate 规则做离线 profile audit。
- 场景：seed702 M13/M14 离线 evidence；policy_checkpoint active+top10 + relation single-intervention default/mission/unseen。
- Seed：seed702。
- 持续时间：约数秒，未记录精确耗时。
- 关键指标：overall 2358 rows，clean/gate-clean 2358/2358，helpful/harmful/neutral 为 22/324/2012，mean return delta -1.812977；source breakdown 为 policy_checkpoint_active_top10 2332 rows、22/322/1988，relation default 10 rows、0/1/9，relation mission 10 rows、0/1/9，relation unseen 6 rows、0/0/6；gate candidates A=0、B=0、C=10。
- 追加 suppressor 复核：`runs/m14_harmful_risk_suppressor_seed702_expanded_m14_1` 中 `transition` family 抓到 276/324 harmful 但抑制 1397 neutral，过宽；strict `Monitor->Restore` signature 为 131 harmful、0 helpful、0 neutral，但 131/131 来自 `hetero702_active`，仍是 candidate-construction hazard。
- 产物：`runs/m14_evidence_dataset_seed702_expanded_m14_1/`；`runs/m14_harmful_risk_suppressor_seed702_expanded_m14_1/`；`runs/m14_harmful_risk_suppressor_seed702_expanded_m14_1/m14_monitor_restore_expanded_manual_audit.md`。
- 已更新文档：`docs/04_experiments/experiment_records.md`、`docs/04_experiments/m14_hetero_evidence_gated_plan.md`、`docs/00_project_management/decision_log.md`、`docs/00_project_management/task_board.md`。
- 备注：relation rows 没有新增 helpful，也没有把 C 级 source-local clue 升级为 A/B gate。M14 当前仍只支持诊断，不支持 runtime deployment 或 actor integration。
- 下一步：如继续 M14，只能继续离线扩展证据源或做非常窄的人工 profile audit；没有 A/B 级证据前禁止 closed-loop、训练、Stage 6 和 leaderboard 协议。

## 2026-05-31 03:08 Asia/Shanghai - m14-harmful-risk-suppressor-seed702-initial

- 类型：code/offline-smoke/context-audit/safety-diagnostic
- 状态：已完成 / 仅支持离线 harmful 诊断，不支持 runtime deployment
- 命令：`python scripts/analyze_m14_harmful_risk_suppressor.py --evidence-rows runs/m14_evidence_dataset_seed702_initial/m14_evidence_rows.csv --out-dir runs/m14_harmful_risk_suppressor_seed702_initial --require-gate-clean --overwrite`
- 配置：读取 M14-0 evidence rows；`min_harmful_rows=1`，`max_helpful_rows=0`，`require_gate_clean=True`；leave-one-run-label-out 验证。
- 方法：按 transition、action_type_transition、action/target-role、rank/context、relation/entity context 等签名构造 harmful suppressor，训练折中只保留有 harmful 且无 helpful 的 risk signature，未知签名默认不抑制。
- 场景：seed702 M14-0 offline evidence，共 2332 rows。
- Seed：seed702；holdout run labels 来自 M14-0 输入。
- 持续时间：约数秒，未记录精确耗时。
- 关键指标：risk signatures 57；`transition` family 抓到 274/322 harmful、helpful suppressed 0/22，但 neutral suppressed 1386，过宽；高精度 `action_type_target_role` / `action_type_transition` 抓到 131/322 harmful、helpful suppressed 0/22、neutral suppressed 0，主要对应 `Monitor->Restore`。
- 产物：`scripts/analyze_m14_harmful_risk_suppressor.py`；`runs/m14_harmful_risk_suppressor_seed702_initial/m14_harmful_risk_signature_summary.csv`；`m14_harmful_risk_loro.csv`；`m14_harmful_risk_audit.md`；`docs/04_experiments/m14_hetero_evidence_gated_plan.md`。
- 已更新文档：`docs/04_experiments/experiment_records.md`、`docs/04_experiments/m14_hetero_evidence_gated_plan.md`、`docs/00_project_management/decision_log.md`、`docs/00_project_management/task_board.md`。
- 备注：人工复核确认 `Monitor->Restore` 的 131/131 rows 全部来自 active-action-switch、`blue_agent_0`、`rank_1`、`restricted_zone_a_subnet`，判定为 candidate-construction hazard；不得因此启动 closed-loop、训练、runtime suppressor 或 leaderboard 评估。
- 追加产物：`runs/m14_harmful_risk_suppressor_seed702_initial/m14_monitor_restore_manual_audit.md`。
- 下一步：扩展 M14 evidence dataset 到 policy/checkpoint/relation rows，确认是否仍无 A/B positive gate。

## 2026-05-31 03:00 Asia/Shanghai - m14-evidence-dataset-seed702-initial

- 类型：code/offline-smoke/context-audit
- 状态：已完成 / M14-0 offline Go；positive gate 分支暂不进入 closed-loop
- 命令：`python scripts/build_m14_evidence_dataset.py --input target_top10=runs/m13_stage4_policy_candidate_top10_all_outcome_profile_seed702 --input active_action_switch=runs/m13_stage4_policy_action_candidate_active_source_context_min2helpfulruns_seed702_1804_1808 --out-dir runs/m14_evidence_dataset_seed702_initial --overwrite`
- 配置：只读已有 M13 outcome/context CSV；不训练、不评估 CAGE4、不运行 leaderboard 协议。
- 方法：将 top10 target outcome 与 active action-switch context 归一化为 M14 evidence rows，并按 exact/action/relation/entity profile 聚合 gate candidates；A/B/C/D 评级要求 clean、harmful=0、helpful support、跨 run/source 或多 transition/target 覆盖。
- 场景：seed702 M13 Stage 4 离线 evidence，target_top10 + active_action_switch。
- Seed：seed702；source run labels 覆盖 active holdouts1804-1808 与 top10 outcome rows。
- 持续时间：约数秒，未记录精确耗时。
- 关键指标：overall 2332 rows，clean/gate-clean 2332/2332，helpful/harmful/neutral 为 22/322/1988，mean return delta -1.790309；source breakdown 为 target_top10 2052 rows、2/152/1898，active_action_switch 280 rows、20/170/90；gate candidates A=0、B=0、C=10。
- 产物：`scripts/build_m14_evidence_dataset.py`；`runs/m14_evidence_dataset_seed702_initial/m14_evidence_rows.csv`；`m14_evidence_summary.csv`；`m14_evidence_gate_candidates.csv`；`m14_evidence_audit.md`；`docs/04_experiments/m14_hetero_evidence_gated_plan.md`。
- 已更新文档：`docs/04_experiments/experiment_records.md`、`docs/04_experiments/m14_hetero_evidence_gated_plan.md`、`docs/00_project_management/decision_log.md`、`docs/00_project_management/task_board.md`。
- 备注：10 个 gate candidates 全部为 C 级 source-local exact clue，主要是 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 和 `DeployDecoy office_network_subnet_server_host_1->DeployDecoy office_network_subnet_user_host_4`；不得放权给 actor/action head。
- 下一步：只允许推进 M14-2 harmful-risk suppressor 离线分析，或扩展 evidence dataset 到已有 policy/checkpoint/relation rows；没有 A/B 证据前不启动 closed-loop、训练或 leaderboard 评估。

## 索引

| 日期 | Run ID | 类型 | 方法 | 场景 | 状态 | 关键结果 |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-05-31 | m8-official-style-100x500-dynamic-seed702 | evaluation/official-style/long-horizon | M8 Graph-HMARL dynamic personalized 主线按 100 episodes x 500 steps official-style 协议评估 | default_eval；train seed702 checkpoint；eval seeds 5001-5100 | 已完成 / 可进入 KEEP 隔离复现审批 | mean return -33531.05，std 7287.085，median -33210，invalid max 0，critical max 0，action log 249,500 行 |
| 2026-05-31 | m14-evidence-source-inventory-seed702-m14-4 | code/offline-inventory/context-audit/stop-gate | 新增 `inventory_m14_evidence_sources.py`，扫描 runs 下现成 M14 候选 CSV 并分类是否值得扩展 | 项目已有 M13/M14 offline evidence CSV，43 个候选文件 | 已完成 / 没有未用 clean-helpful source，M14 进入收敛 Hold | candidate files 43；clean helpful candidate files 0；current core=4、mixed helpful/harmful=22、harmful-or-neutral=13、neutral-only=4；不扩展到 single-intervention、closed-loop、训练或 leaderboard |
| 2026-05-31 | m14-positive-gate-profile-audit-seed702-expanded-m14-3 | code/offline-smoke/context-audit/positive-gate-diagnostic | 新增 `analyze_m14_positive_gate_profiles.py`，对 expanded evidence 做 positive gate profile audit，输出 A/B/C/D、target-only eligibility 与 no-go reasons | seed702 M14 expanded evidence，2358 rows | 已完成 / A/B positive gate 仍为 0，M14 positive branch Hold | helpful-bearing profiles 31，C=12、D=19、A/B=0；target-only exact clue 仍因单 source + 单 transition/target 只能 C 级；mixed wider profile 含 harmful，不能进入 single-intervention 或 closed-loop |
| 2026-05-31 | m14-evidence-dataset-seed702-expanded-m14-1 | code/offline-smoke/context-audit/safety-diagnostic | 扩展 `build_m14_evidence_dataset.py` 到 policy/checkpoint labels 与 relation single-intervention rows，并用扩展 evidence 重跑 suppressor audit | seed702 policy_checkpoint active+top10 + relation default/mission/unseen | 已完成 / A/B gate 仍为 0，positive gate Hold | overall 2358 rows，helpful/harmful/neutral 22/324/2012，gate candidates A=0、B=0、C=10；relation rows 只新增 2 harmful + 24 neutral；`Monitor->Restore` strict signature 仍 131/131 来自 `hetero702_active`，不支持 runtime |
| 2026-05-31 | m14-harmful-risk-suppressor-seed702-initial | code/offline-smoke/context-audit/safety-diagnostic | 新增 `analyze_m14_harmful_risk_suppressor.py`，在 M14 evidence rows 上做 leave-one-run-label-out harmful suppressor audit | seed702 M14-0 offline evidence，2332 rows | 已完成 / 高精度 harmful 诊断，不进入 runtime | `action_type_target_role` / `action_type_transition` 抓到 131/322 harmful，helpful suppressed 0/22，neutral suppressed 0；broad `transition` 抓到 274/322 但抑制 1386 neutral，过宽 |
| 2026-05-31 | m14-evidence-dataset-seed702-initial | code/offline-smoke/context-audit | 新增 `build_m14_evidence_dataset.py`，合并已有 M13 top10 target outcome 与 active action-switch context evidence，按 A/B/C/D 评级 gate candidates | seed702 M13 offline evidence：target_top10 + active_action_switch | 已完成 / 只有 C 级 clue，不进入 closed-loop | overall 2332 rows，helpful/harmful/neutral 22/322/1988，gate candidates A=0、B=0、C=10；positive clue 仍是 source-local exact transition，M14 下一步仅允许 harmful-risk suppressor 或扩展离线 audit |
| 2026-05-30 | m13-stage4-value-nonzero-weight-fixed-actor-seed702 | code/training/evaluation/debug/value-calibration/ablation | 新增默认关闭的 `--graph-value-nonzero-target-weight`，在 fixed trained actor 口径下对非零 return target 的 value loss 做 scalar upweight，并用 no-aux behavior 做 off-policy value/calibration 复核 | seed702 train；default/mission eval seed1702；unseen eval seed1802；2 episodes x 20 steps | 已完成 / 窄 nonzero slice 仍有改善但整体更差；Stage 4 继续 validation，Stage 5 Hold，Stage 6 No-Go | actor drift 为 0，eval default/mission/unseen 仍为 0.0/0.0/-2.5，safety 0；overall MAE/RMSE：noaux 0.603/0.626，fixed_event 0.806/0.874，valuew3 0.855/0.921；valuew3 在 unseen `target_neg_lt_1` 90-row slice 改善到 MAE/RMSE 0.0952/0.1059 vs noaux 0.2353/0.2393，但弱于 fixed_event 0.0557/0.0637 且 default/mission/overall 更差 |
| 2026-05-30 | m13-stage4-fixed-event-value-offpolicy-seed702 | debug/value-calibration/ablation | 用 no-aux confirm checkpoint 作为 frozen behavior policy，对 noaux / event / fixed_event 做 off-policy value diagnostic，并对 fixed_event 做 strict nonzero calibration slice audit | behavior seed702 checkpoint；default/mission eval seed1702；unseen eval seed1802；2 episodes x 20 steps | 已完成 / 窄 nonzero slice 有正向 value calibration，但整体 No-Go；Stage 4 继续 validation，Stage 5 Hold，Stage 6 No-Go | overall MAE/RMSE：noaux 0.603/0.626，event 0.396/0.403，fixed_event 0.806/0.874；fixed_event 只在 unseen `target_neg_lt_1` slice 通过 strict nonzero gate（90 rows，MAE 0.0557 vs 0.2353，RMSE 0.0637 vs 0.2393，better rate 1.0），但 default/mission/overall value 误差更差且 fixed actor return 无提升 |
| 2026-05-30 | m13-stage4-critic-aux-event-risk-fixed-trained-actor-seed702 | code/training/evaluation/debug/ablation | 新增 `--init-checkpoint`，从 no-aux Stage 4 confirm checkpoint warm-start 已训练 actor，并用 `graph_policy_loss_coef=0.0` 做 fixed-trained-actor critic/event-risk isolation | seed702 train；eval seeds1702/1802；2 episodes x 20 steps | 已完成 / fixed-trained-actor isolation 小门通过；证明 event-risk aux 在 actor 固定时无害，但不是 value/return Go；Stage 5 Hold，Stage 6 No-Go | `init_checkpoint_policy_tensors_loaded=51/51`；eval default/mission/unseen 为 0.0/0.0/-2.5，复现 no-aux confirm；actor_heads/shared_actor_encoder drift 0.0/0.0，critic_graph/head drift 0.012/0.039；policy-gap fixed_event vs noaux changed rate 0.026/0.026/0.0，说明先前 -55/-45 退化来自 actor 更新造成的 role rotation |
| 2026-05-30 | m13-stage4-critic-aux-event-risk-policy-gap-seed702 | training/evaluation/debug/ablation | 对 event-risk / temporal / return-risk aux 做 policy-gap 诊断，并补跑 `event_risk + graph_policy_loss_coef=0.0` 的 frozen-policy 隔离实验 | seed702 train；eval seeds1702/1802；2 episodes x 20 steps | 已完成 / actor-surface 隔离小门通过，但性能仍 No-Go；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | aux variants 相比 no-aux 的 intent_changed_rate 均为 1.0，action-type changed 约 0.84-0.89；event frozen-policy run actor drift 为 0，但 default/mission/unseen 为 -30/-2.5/-42.5；该 run 冻结的是初始化 actor，只能作为 drift/provenance 诊断，不能当 performance Go |
| 2026-05-30 | m13-stage4-critic-aux-event-risk-pilot-seed702 | training/evaluation/debug/ablation | 对 `event_risk` critic aux target 先做 frozen eval/drift，再做 10-update seed702 pilot 和 default/mission/unseen eval | seed702 train；eval seeds1702/1802；2 episodes x 20 steps | 已完成 / frozen 小门干净但 pilot performance No-Go；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | frozen eval return 0.0、safety 0、actor drift 0；10-update eval default/mission/unseen 为 -55/-55/-45，safety 0，traffic-control 0.2，selected intent entropy 约 1.30-1.32；pilot actor drift small 0.012/0.010 |
| 2026-05-30 | m13-stage4-critic-aux-event-risk-target-smoke-seed702 | code/test/training/debug/metrics | 新增默认关闭的 `event_risk` critic aux target，并把 selected action metadata 写入 rollout transition；用 1-update frozen actor smoke 检查 target 分布 | seed702；1 update x 4 rollout steps；actor-side policy loss frozen | 已完成 / event-conditioned target distribution 小门通过；仍非 performance Go；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | `tests/test_models.py` 34 passed；20 target rows；negative reward / selected penalty / traffic action active rate 为 0.75 / 0.15 / 0.35，明显比 simple aux target 的全 active 标签更有区分度；尚未完成 frozen eval/drift 或 10-update pilot |
| 2026-05-30 | m13-stage4-critic-aux-target-distribution-audit-seed702 | training/debug/metrics/ablation | 用同一 frozen actor 1-update smoke 对比 `metadata`、`return_risk`、`metadata_return_risk`、`temporal_return_risk` 的 aux target 分布 | seed702；1 update x 4 rollout steps；actor frozen | 已完成 / simple aux target distribution No-Go；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | 每组 20 target rows；metadata 三维 active rate 全 1.0；return-risk 的 return/traffic active 1.0、immediate 0.75；metadata-return-risk 三维 active 1.0；temporal future/immediate/nonzero active 0.95/0.75/1.0 且 nonzero std 0；说明简单 aux target 多为全正或近全正标签，不能只看 aux loss |
| 2026-05-30 | m13-stage4-critic-aux-target-stats-smoke-seed702 | code/test/training/debug/metrics | 为 critic aux target 增加 mean/std/active-rate 训练日志，按 target mode 使用语义化维度名 | seed702 temporal_return_risk frozen smoke；1 update x 4 rollout steps | 已完成 / metrics logging Go；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | `tests/test_models.py` 34 passed；smoke 写出 20 个 aux targets；future-return risk mean 0.472、active 0.95；immediate risk mean 0.0325、active 0.75；nonzero flag mean/active 1.0，说明该短 rollout 中 temporal target 几乎全正类 |
| 2026-05-30 | m13-stage4-critic-aux-temporal-return-risk-seed702 | code/test/training/evaluation/debug/ablation | 新增 `--critic-risk-aux-target-mode=temporal_return_risk`，把 critic aux target 分解为 future-return risk、immediate risk 和 nonzero negative-return flag | seed702；frozen smoke；10-update pilot；default/mission/unseen eval | 已完成 / smoke clean 但 pilot No-Go；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | `tests/test_models.py` 32 passed；frozen smoke eval return 0.0、safety 0、actor drift 0；10-update pilot default/mission/unseen return -55.0/-55.0/-45.0，safety 0，traffic-control 0.2，intent entropy 约 1.30-1.32；pilot actor path 有小幅 drift，performance 明显弱于 return-risk/no-aux |
| 2026-05-30 | m13-stage4-critic-value-calibration-seed702 | code/test/debug/value-calibration | 新增 `analyze_critic_value_calibration.py`，把 off-policy value predictions 按 scenario/agent/step/return-target bucket 做 reference-vs-candidate calibration slice gate | old no-aux/aux value logs；advnorm value logs；strict nonzero return target gate | 已完成 / value calibration slice candidates 0；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | targeted tests 4 passed；old aux 4560 expanded rows、255 summary rows、calibration candidates 0；advnorm 2280 rows、78 summary rows、candidates 0；Hetero 在 zero-return slices 有 MAE/RMSE 改善，但 strict nonzero-target gate 下没有可用 slice |
| 2026-05-30 | m13-stage4-policy-checkpoint-outcome-labels-seed702 | code/test/debug/context-audit | 新增 `analyze_policy_checkpoint_outcome_labels.py`，把 outcome/context rows 按 policy/checkpoint label 聚合，要求 profile 同时跨 policy/source 与 holdout helpful 且无 harmful | seed702 active source 1804-1808；seed702 top10 outcome；共 2332 rows | 已完成 / 0 个 policy/checkpoint clean gate；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | targeted tests 6 passed；active-only 280 rows gate candidates 0；active+top10 两个 source labels 共 2332 rows、126 profiles、gate candidates 0；positive/no-harm profiles 只有 top10 exact `DeployDecoy office...server_host_1->...user_host_4` 和 active exact `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 等 source-local clues，均缺少跨 policy/checkpoint support |
| 2026-05-30 | m13-stage4-critic-aux-return-risk-pilot-seed702 | code/test/training/evaluation/debug/ablation | 新增 `--critic-risk-aux-target-mode=return_risk`，把 critic aux target 从纯 metadata 重设为 reward-to-go/immediate risk + traffic metadata，并做 smoke 与 10-update pilot | seed702；train 10 updates x 8 rollout steps；default/mission/unseen 各 2 episodes x 20 steps | 已完成 / 工具链可用但 pilot No-Go；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | targeted tests 32 passed；2-update frozen smoke eval return 0.0、safety 0、actor drift 0；10-update return-risk aux loss 非零（约 0.10-0.18），但 eval default/mission/unseen 为 -2.5/-2.5/-30.0，safety 0、traffic-control 0.2、intent entropy 约 1.30-1.32；没有优于 Stage 4 advnorm/vcoef0.1 no-aux |
| 2026-05-30 | m13-stage4-active-source-combined-runlabel-gate-seed702 | code/test/evaluation/debug/context-audit | 为 active action-switch context profile search 增加 `--profile-search-min-helpful-run-labels`，合并 holdouts1804-1808 重新做 strict helpful-run-label gate | seed702 true-unseen holdouts1804/1805/1806/1807/1808；280 active replacements | 已完成 / 0 个可放权 state-conditioned gate；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | 合并 outcome 280 clean rows：20 helpful / 170 harmful / 90 neutral，mean delta -3.25；context join 280/280、relation_context_active_rows 280；profile search 191,447 rows、state gate candidates 0；56,549 个 profile 有 2 个 helpful run labels，但 clean/no-harmful 为 0；`Restore` 131/131 harmful |
| 2026-05-30 | m13-stage4-active-source-collection-1807-1808-seed702 | evaluation/debug/source-collection | 新采 true-unseen seeds1807/1808 的 active action-switch source，每 run 80 条候选做 single-intervention replay 与 context profile search | seed702 true-unseen holdouts1807/1808；4 episodes x 20 steps；160 active replacements | 已完成 / 新增 positive 但仍 mixed，不能放权；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | 1807 replay 0 helpful/50 harmful/30 neutral；1808 replay 8 helpful/45 harmful/27 neutral；合计 8 helpful/95 harmful/57 neutral，mean delta -3.0；helpful 全部来自 `Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0`，但该 transition 合计 8 helpful/21 harmful/31 neutral；context profile search 159,870 profiles，state candidates 0、clean helpful profiles 0 |
| 2026-05-30 | m13-stage4-entity-state-holdout-context-audit-seed702 | evaluation/debug/context-audit | 用新 `entity_state_snapshot` 重跑 seed702 true-unseen holdout context baselines，并做 active action-switch entity-state profile search | holdouts1804/1805/1806；4 episodes x 20 steps；120 行 active action-switch outcome join | 已完成 / entity-state buckets 仍不能形成可放权 gate；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | 三组新 logs 1140/1140 rows 写出 relation/entity snapshots；overall 仍 helpful 12、harmful 75、neutral 33、mean delta -3.583；搜索 182,044 profiles，state-conditioned candidates 0，entity profiles 135,072 但 clean candidates 0；entity clean rows 仍是 exact transition alias |
| 2026-05-30 | m13-stage4-entity-state-context-labels-seed702 | code/test/evaluation/debug/context-audit | 在 `evaluate.py` action log 中新增 `entity_state_snapshot`，并扩展 active action-switch context analyzer 的 phase/responsibility/message buckets | seed702 true-unseen logging smoke；旧 120 行 Hetero context audit 兼容重跑 | 已完成 / entity-state 标签链路可用；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | smoke run 20/20 action rows 写出 `entity_state_snapshot`；compat analyzer 120 rows 正常输出，旧日志 entity 字段按 missing 处理；overall 仍 helpful 12、harmful 75、neutral 33、mean delta -3.583；py_compile 通过，聚焦测试 8 passed，冲突标记扫描无命中 |
| 2026-05-30 | m13-stage4-policy-action-candidate-source-run-label-gate-seed702 | code/test/evaluation/debug/generalization | 扩展 policy-candidate profile-family generalization audit，新增 `--min-helpful-run-labels`，要求 source clean-positive profile 的 helpful rows 至少来自多个 source holdout | seed702 true-unseen active action-switch holdouts；source 1804+1805→target1806、1804+1806→1805、1805+1806→1804；`min_helpful_run_labels=2` | 已完成 / 没有跨 source-holdout positive profile；Stage 4 source-label 继续，Stage 5 Hold，Stage 6 No-Go | 非严格两源审计中 1804+1805→1806 只选中 3 个 neutral rows；严格要求 helpful 跨 2 个 source run labels 后三组 family 全部 selected 0、source clean-positive profiles 0；原正向 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 的 helpful 仍只来自 holdout1805；相关回归 19 passed |
| 2026-05-30 | m13-stage4-policy-action-candidate-state-profile-search-seed702 | code/test/evaluation/debug/context-audit | 扩展 active action-switch context analyzer，自动搜索 policy/temporal/target/relation-context 多字段 profile，并过滤掉 exact-transition alias，要求真正 state-conditioned gate 覆盖多个 transition/target | seed702 true-unseen holdouts1804/1805/1806；复用非零 Hetero context baseline 与 active action-switch 120 行 outcome | 已完成 / 0 个真正 state-conditioned clean gate candidate；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | 搜索 46,972 个组合 profile，state-conditioned clean gate candidates 0；唯一正向仍是 exact transition `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 的 alias（6 rows，2 helpful/0 harmful/4 neutral）；broader `Monitor->DeployDecoy` relation/state/context profile 仍 mixed，overall helpful 12、harmful 75、neutral 33、mean delta -3.583；回归 90 passed |
| 2026-05-30 | m13-stage4-policy-action-candidate-hetero-context-labels-seed702 | code/test/evaluation/debug/context-audit | 复用 `relation-intent-gate-graph-mode=hetero_entity_v2`、`coef=0.0` 生成不改 actor 行为的非零 Hetero relation context baseline，再用 active action-switch outcome rows 做 relation-state/candidate/agent context label audit | seed702 true-unseen holdouts1804/1805/1806；4 episodes x 20 steps；复用 active action-switch 120 行 outcome | 已完成 / 非零 relation context 链路可用，但 coarse relation-state context 仍不能放权；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | 三个 context-only baseline 与原 baseline returns/action logs 完全一致，changed rows 0，且每行 `relation_context_snapshot` 非零；context audit 120/120 rows join 成功、relation_context_active_rows 120、candidate_top_policy_action_rate 0.55；overall helpful 12、harmful 75、neutral 33、mean delta -3.583；relation-state/candidate-relation/agent-relation 分组仍 mixed 或 harmful，唯一 clean-positive slice 仍是窄 exact transition `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` |
| 2026-05-30 | m13-stage4-policy-action-candidate-context-labels-seed702 | code/test/evaluation/debug/context-audit | 新增 active action-switch context audit，把 outcome rows 与 baseline `action_selection.jsonl` 按 run/episode/step/agent join，补充 candidate score/rank、intent margin/tiebreak、target metadata 与 relation-context active 标签 | seed702 true-unseen holdouts1804/1805/1806；复用 active action-switch 120 行 outcome | 已完成 / context label 缩小候选但仍不能放权；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | 120/120 rows join 成功，candidate_in_policy_slate_rate 1.0，candidate_top_policy_action_rate 0.55；helpful 12、harmful 75、neutral 33、mean delta -3.583，relation_context_active_rows 0；唯一 cross-holdout clean-positive context slice 为 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`，6 rows 中 helpful 2、harmful 0、neutral 4、mean +1.667，但更粗的 action/subnet/score/agent context 全为 mixed 或 harmful，不能作为 learned gate/runtime selector |
| 2026-05-30 | m13-stage4-policy-action-candidate-global-source-seed702 | code/test/evaluation/debug/generalization | 扩展 policy-candidate builder，允许从 `candidate_top_actions` 中把 no-target Monitor/Stabilize/Sleep baseline 切换到 host-level `Analyse/DeployDecoy/Restore/Remove` 候选，并做 single-intervention outcome 与 profile generalization | seed702 true-unseen holdouts1804/1805/1806；每 holdout 40 个 active action-switch replacements | 已完成 / active source 出现局部 helpful 但总体 harmful-dominated；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go | 三 holdout 合计 120/120 applied+clean，helpful 12、harmful 75、neutral 33、mean delta -3.583；helpful 全在 1805，1804/1806 helpful 0；`Restore` 57/57 harmful，`DeployDecoy` 12 helpful/18 harmful/24 neutral；唯一 clean-positive transition `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 到 1804 无覆盖，到 1806 仅 3 neutral；说明主动 action-switch 能找到局部正样本，但不能形成可部署 gate |
| 2026-05-30 | m13-stage4-policy-candidate-profile-generalization-seed702 | code/test/evaluation/debug/generalization | 新增 policy-candidate profile-family generalization audit，用 source clean-positive profile family 投影到 target outcome rows 验证覆盖和污染边界 | seed702 true-unseen holdouts；source 1804+1805→target1806、source 1804+1806→target1805、source 1805+1806→target1804 | 已完成 / broader profile family No-Go；exact transition 仍只支持窄覆盖 1804/1805 source-label | 1804+1805→1806 selected 0，exact transition reading `no_target_profile_coverage`；broader action/role/rank/score families 均 `no_source_clean_positive_profile`，source 侧各有 1 个 harmful-contaminated profile；1804+1806→1805 与 1805+1806→1804 只有 exact transition selected 5 rows，helpful 1、harmful 0、neutral 4、mean delta +8.0；不能扩大为 hard selector/gate |
| 2026-05-30 | m13-stage4-policy-candidate-profile-transfer-seed702 | code/test/evaluation/debug | 新增 clean-positive exact transition profile transfer builder，用 source outcome profile 选择 target replacement rows，并做 cross-holdout batch replay | seed702 true-unseen holdouts；source 1804→target 1805、source 1805→target 1804；1804/1805→1806 coverage check | 已完成 / 1804↔1805 transfer 小门通过，1806 无覆盖；仍不是 Stage 6 Go | `DeployDecoy office_network_subnet_server_host_1 -> DeployDecoy office_network_subnet_user_host_4` 在 1804→1805 与 1805→1804 各 selected 5 rows；两组 replay 均 5/5 applied、mean filtered delta +10.0、min 0、max +40、safety 0；1804→1806 与 1805→1806 selected 0，reading `no_target_profile_coverage` |
| 2026-05-30 | m13-stage4-policy-candidate-top10-all-seed702 | code/test/evaluation/debug | 将 seed702 policy-candidate replay 从每 slot 最近 1 个 target 扩到 rank≤10 全部同 action-type target，并新增 outcome profiler | seed702 true-unseen holdouts1804/1805/1806；`Analyse`/`DeployDecoy`；每 run 684 个 replacements | 已完成 / 总体 No-Go，但发现稀疏正向 profile | 全量 single-intervention 合计 2052/2052 applied+clean、helpful 2、harmful 152、neutral 1898；`Analyse` 全 neutral，harmful 主要来自 `DeployDecoy office_network_subnet_server_host_2 -> *`；唯一 clean-positive transition 是 `DeployDecoy office_network_subnet_server_host_1 -> office_network_subnet_user_host_4`，10 rows 中 helpful 2、harmful 0、neutral 8；该 profile 在 holdout1804/1805 batch replay 各 applied 5、mean delta +10.0、safety 0，但尚未跨 holdout/source 验证 |
| 2026-05-30 | m13-stage4-policy-candidate-replay-seed702 | code/test/evaluation/debug | 新增 policy-candidate replacement builder，从 seed702 baseline 自身 `adjusted_top_actions` 导出同 action-type 近邻 target，并做 single-intervention outcome replay | seed702 true-unseen holdouts1804/1805/1806；`Analyse`/`DeployDecoy`；每 run 76 个 replacements | 已完成 / policy-near target label No-Go | 新脚本测试 3 passed；三 holdout 全量 replay 合计 228/228 applied+clean、fallback_after_target 0、helpful 0、harmful 14、neutral 214，max invalid/preference violation 0；harmful 全部是 `DeployDecoy office_network_subnet_server_host_2 -> office_network_subnet_server_host_1`，`Analyse` 替换全 neutral；当前 policy top-k 近邻目标不能作为正向 source 或 actor target gate，只能作为风险/负样本证据 |
| 2026-05-30 | m13-stage4-policycoef01-frozen-seed703 | training/evaluation/debug | 将 Stage 4 conservative update 从 2-update smoke 扩到 seed703 10-update：对比 `graph_policy_loss_coef=0.1` lower-policy-loss 与 `0.0` frozen-policy | train seed703；default/mission/unseen eval seeds1703/1803；drift audit | 已完成 / lower/frozen policy-loss No-Go | `coef=0.1` return -5.0/0.0/-30.0，actor drift 较 advnone 更小但 true unseen 未改善；`coef=0.0` actor drift 为 0，但 return -2.5/-25.0/-30.0，mission 退化；两组 safety failure 0，traffic-control 0；结论是 seed703 true-unseen gap 不能靠少动或冻结 actor 修复，Stage 6 继续禁止 |
| 2026-05-30 | m13-stage4-frozen-policy-smoke-seed702 | code/test/training/evaluation/debug | 新增 `--graph-policy-loss-coef`，默认 1.0 保持旧行为；设为 0.0 时冻结 Graph-HMARL actor-side policy/entropy/intent/preference/router loss，只保留 value/critic-side update | seed702 frozen-policy 2-update smoke；true-unseen seed1802 1-episode eval；checkpoint drift audit | 已完成 / conservative update 小门通过；不是 performance Go | `tests/test_models.py tests/test_actor_critic_drift_analysis.py` 34 passed；训练日志中 `graph_policy_loss_coef=0.0`、`weighted_graph_policy_loss=0.0`、`weighted_graph_entropy_bonus=0.0`；drift audit 显示 initial vs frozen actor_heads/shared_actor_encoder rel delta 均 0.0，critic_graph_encoder rel delta 0.0037；eval return 0.0、safety failure 0、intent prob entropy 1.7797 |
| 2026-05-30 | m13-stage4-actor-critic-drift-audit | code/test/debug | 新增 actor/critic checkpoint drift audit，按 actor heads、shared actor encoder、critic head、critic graph encoder 分组比较 dynamic vs Hetero checkpoint，并可重建 initial state 做 drift 对照 | seed702 confirm checkpoint；seed703 dynamic confirm vs Hetero init-fix checkpoint | 已完成 / 支持先做干净 provenance 与保守 policy-update 小门，不支持 Stage 6 | 新脚本测试通过；seed703 Hetero-vs-dynamic actor drift 很小（actor_heads rel 0.022、shared_encoder rel 0.036），critic drift 也小；seed702 old Hetero confirm 相对 dynamic/initial actor drift 异常大（actor_heads rel 1.424、shared_encoder rel 1.132），说明旧 seed702 checkpoint 不宜作为当前代码下的干净 actor-drift 证据；下一步应补干净 init-fix provenance 或做 frozen/lower-policy-loss 小门，Stage 6 继续禁止 |
| 2026-05-30 | m13-stage4-target-source-mining-seed702 | code/test/evaluation/debug | 新增 target source candidate miner，系统扫描 seed702 Hetero baseline 与同 eval-seed 候选 run 的 return/safety/same-action target drift/top-k drift | seed702 true-unseen holdouts1804/1805/1806；补查 eval1802 Stage 5/M8/M9 候选 | 已完成 / seed702 source mining No-Go | 新脚本测试通过；1804/1805/1806 共 33 pairs、usable 0，1802 补查 4 pairs、usable 0；同 seed 候选要么 return 不提升，要么无 same-action target drift，旧 M8/M9 更差或 safety 不干净；Stage 4 继续 validation，Stage 6 继续禁止 |
| 2026-05-30 | m13-stage4-target-learned-ranker | code/test/evaluation/debug | 新增 offline logistic target ranker，用 policy/history features 做 source CV、transfer projection 与 seed702 single-intervention replay | seed703 history-aware source；seed703 holdouts；seed702 cross-checkpoint；seed702 holdout1806 replay | 已完成 / learned ranker No-Go | 新脚本测试通过；source CV 中 `policy` 命中 1 个 known harmful、`policy_history` 命中 2 个 known harmful；seed703 projection selected 98/60/18/80，seed702 selected 13/0/4/3；holdout1806 replay 18/18 clean neutral、mean delta 0.0，Stage 6 继续禁止 |
| 2026-05-30 | m13-stage4-target-score-calibration | code/test/evaluation/debug | 新增 target score calibration scorecard，用 source CV 与 transfer projection 检查 rank/score/action/role/policy score 特征能否替代 hard signature | seed703 history-aware source；seed703 holdouts；seed702 cross-checkpoint；seed702 holdout1806 single-intervention replay | 已完成 / score calibration No-Go | 新脚本与测试通过；source CV 无 unsafe 但会选中 unverified unknown，`policy_score` selected 51 且 positive 0、unknown 49；seed703 transfer projection selected 98/60/78/153，seed702 仅 score 13 + policy 1；seed702 replay 14/14 clean neutral、mean delta 0.0，不能解锁 Stage 6 |
| 2026-05-30 | m13-stage4-feature-support-score-only-negative-control | code/test/evaluation/debug | 将 seed702 唯一 `score_only` clean support 导出为 replay-compatible replacements，并做 single-intervention 负对照 | seed702 confirm checkpoint true unseen holdout1806 episode3；`score_only=rank_4_5|score_minus_0_10_to_0_05` | 已完成 / `score_only` 证实为 neutral 负对照 | 6 targeted tests passed；导出 13 rows、全部 coarse `score_only`、semantic selected 0；single-intervention applied 13/13、clean 13、helpful 0、harmful 0、neutral 13、mean delta 0.0，不能作为 selector 或 actor target head |
| 2026-05-30 | m13-stage4-target-ranker-feature-support | code/test/evaluation/debug | 新增 feature-family support audit，检查 broader learned/backoff features 是否给目标 candidate 提供源侧正向支持 | seed703 history-aware source；seed703 holdouts；seed702 cross-checkpoint candidate-profile rows | 已完成 / 负向边界进一步收紧 | 19 target-ranker tests passed；seed703 holdouts dedupe 后 7708 candidate rows、score/role backoff 有少量 clean support（score_only 112，role_score 70），但 mixed/unsafe 远多；seed702 cross-checkpoint dedupe 后 2052 candidate rows，语义 feature families usable 全 0，只有过粗 `score_only` 在 seed1806 给 13 行 clean support，不能作为跨 checkpoint selector |
| 2026-05-30 | m13-stage4-target-ranker-profile-transfer | code/test/evaluation/debug | 为 transfer audit 增加 candidate-level profile 输出，定位 no-match 候选的 rank/score/target profile | seed703 history-aware source；seed703 holdouts；seed702 cross-checkpoint baseline logs | 已完成 / 负向边界进一步收紧 | 10 targeted tests passed；seed703 holdouts 每 signature 7708 candidate rows、temporal_role_rank usable 48/unsafe 3、role_rank usable 302/unsafe 304；seed702 cross-checkpoint 每 signature 2052 candidate rows、全部 signatures usable 0，只有 action_role/temporal_action_role 命中 unsafe，说明 seed702 候选 profile 本身无源侧正向覆盖 |
| 2026-05-30 | m13-stage4-target-ranker-history-transfer | code/test/evaluation/debug | 为 candidate/ranker/selector 增加 previous-step recent target history 特征，并复核 seed703 holdouts 与 seed702 cross-checkpoint transfer | seed703 topk10 ep4 source；true unseen seeds1804/1805/1806；seed703 vs seed702 baseline logs | 已完成 / history 特征增强分布内 coverage，但仍不能跨 checkpoint 解锁 | 17 targeted tests passed；candidate rows 1658、oracle logged top-k coverage 1.0、single-helpful 8；源侧 history signatures 不是安全最优，`history_target`/`agent_history_target` 选中 known harmful，`temporal_history_target` 仍有 harmful/unknown；seed703 holdouts 中 history variants selected 19-146，但 seed702 cross-checkpoint 全部 signatures selected 0、usable 0，eligible 228/1140 |
| 2026-05-30 | m13-stage4-target-ranker-signature-sweep | code/test/evaluation/debug | 扩展 target-ranker signature space，并用 `--signature all` 对 seed703 holdouts 与 seed702 cross-checkpoint 做离线 coverage sweep | seed703 topk10 ep4 ranker rows；true unseen seeds1804/1805/1806；seed703 vs seed702 baseline logs | 已完成 / 负向边界增强；宽松 signature 不解决跨 checkpoint 迁移 | 12 targeted tests passed；seed703 holdouts 中 role_rank selected 152、rank_score_role 60、temporal_role_rank 24、exact 15，但宽松 role/target 口径会产生 unsafe conflicts 或 unknown selections；seed702 所有 11 个 signatures selected 0，eligible 228/1140，filtered 912/1140 |
| 2026-05-30 | m13-stage4-target-ranker-transfer-coverage | code/test/evaluation/debug | 新增 target-ranker transfer coverage 诊断，离线复核 seed703 ranker rows 在 seed703 holdouts 与 seed702 cross-checkpoint baseline logs 上的 eligibility/signature match | true unseen seeds1804/1805/1806；seed703 ranker rows；seed703 vs seed702 baseline logs | 已完成 / 证明迁移失败来自 policy/checkpoint action-target 分布漂移 | 新脚本测试 6 passed；seed703 holdouts 每 run eligible 304/380、temporal selected 6/9/9、exact selected 6/6/3；seed702 cross-checkpoint 每 run eligible 76/380、selected 0、usable/unsafe signature matches 0；seed702 top filtered action types 为 Monitor/AllowTrafficZone/Remove，eligible target 集中 blue_agent_4 |
| 2026-05-30 | m13-stage4-target-ranker-seed702-source1804-negative | evaluation/debug | 生成 seed702 train-seed-specific dynamic target source，并与 seed702 Hetero action_resp012 topk10 baseline 做 target rank-gap probe | true unseen seed1804；frozen seed702 confirm20 checkpoint；topk10 ep4 | 已完成 / 负检验；不生成 ranker source，不做 closed-loop holdout | Hetero baseline mean -30.0，dynamic source mean -78.75；dynamic episode returns `[-150,-50,0,-115]`，明显差于 Hetero `[-55,-40,-25,0]`；rank-gap 只有 14 rows，candidate target in baseline top-k rate 0.0，全部为 `blue_agent_4 Analyse public_access_zone_subnet_user_host_0 -> admin_network_subnet_server_host_1`；不能作为更优 target oracle |
| 2026-05-29 | m13-stage4-target-ranker-cross-checkpoint-seed702 | evaluation/generalization/debug | 用 seed703 topk10 ep4 ranker rows 迁移到 seed702 Stage 4 checkpoint，检查 target selector 是否跨 train checkpoint 生效 | true unseen seeds1804/1805/1806；frozen seed702 confirm20 checkpoint；topk10 ep4 | 已完成 / 安全 no-op；cross-checkpoint 迁移未通过 | baseline/temporal/exact 聚合均为 -21.25；temporal/exact selected 0、unsafe skips 0；每 seed 380 行中 304 action_type_filtered、76 no_matching_signature；traffic-control 0.2，safety failure 0 |
| 2026-05-29 | m13-stage4-target-ranker-holdout1805-1806-selector-seed703 | evaluation/generalization/debug | 继续用 seed1803 topk10 ep4 ranker rows，在 true-unseen holdout seeds 1805/1806 上复核 temporal/exact target selector | true unseen seed1805/1806；frozen seed703 init-fix checkpoint；topk10 ep4 | 已完成 / temporal 通过更多 holdout 小门；exact 泛化不稳；仍需跨 train seed | seed1805 baseline -21.25、temporal -8.75、exact -16.25；seed1806 baseline -28.75、temporal -12.50、exact -28.75；三 holdout seed 聚合 baseline -22.08、temporal -10.83、exact -18.75；traffic/safety 全 0；temporal selected 56、unsafe skips 93 |
| 2026-05-29 | m13-stage4-target-ranker-holdout1804-selector-seed703 | evaluation/generalization/debug | 用 seed1803 topk10 ep4 ranker rows，在 holdout true-unseen eval seed1804 上复核 evaluation-only temporal/exact target selector | true unseen seed1804；frozen seed703 init-fix checkpoint；topk10 ep4 | 已完成 / holdout eval seed 小门通过；仍需跨 train seed 或更多 holdout | baseline mean return -16.25；temporal/exact selector 均为 -11.25，delta +5.0；selector 各触发 14 次，episode1 从 -20 到 0，traffic/safety 0；temporal/exact unsafe skips 27/13 |
| 2026-05-29 | m13-stage4-target-ranker-closed-loop-selector-topk10-ep4-seed703 | code/test/evaluation/debug | 在 `scripts/evaluate.py` 中新增默认关闭的 evaluation-only target-ranker selector，使用 topk10 ep4 ranker rows 做 temporal/exact closed-loop eval | true unseen seed1803；topk10 ep4 action_resp012；single-helpful target ranker | 已完成 / closed-loop evaluation-only 小门通过；仍需跨 seed/holdout，Stage 6 禁止 | 新增 selector CLI 与测试；8 target-ranker tests passed，7 evaluate tests passed；temporal/exact mean return 均从 baseline -15.0 到 -10.0，selector 触发 21 次，traffic/safety 0；temporal/exact unsafe skips 36/15 |
| 2026-05-29 | m13-stage4-target-ranker-replay-topk10-ep4-seed703 | code/test/evaluation/debug | 新增 split target-ranker replacement exporter，将 offline ranker 选择转成 open-loop replay 替换行，并复核 temporal/exact 两个 single-helpful ranker | true unseen seed1803；topk10 ep4 baseline；ranker-selected target replacements | 已完成 / offline ranker replay 小门通过，但仍不是 Stage 4 多 seed Go | 新增脚本和测试；18 tests passed；temporal/exact 均选 20 rows，positive hit 7/8、unsafe/unknown 0；4-episode replay applied 20/20、fallback 0、safety/traffic 0，mean delta +5.0；仍需跨 seed/closed-loop validation，Stage 6 禁止 |
| 2026-05-29 | m13-stage4-target-topk10-ep4-outcome-seed703 | evaluation/debug | 基于 topk10 口径把 true unseen target-oracle / single-intervention / batch replay 从 2 episodes 扩到 4 episodes，并重建 outcome/candidate/ranker 诊断 | true unseen seed1803；frozen init-fix checkpoint；baseline vs dynamic target source | 已完成 / outcome 数据量改善，offline ranker 出现正向信号；仍未放权 Stage 4 | Hetero topk10 ep4 return -15.0，dynamic topk10 ep4 return -5.0，safety/traffic 均 0；168 target drift rows，oracle logged top-k coverage 168/168；single intervention 8 helpful/6 harmful/154 neutral；batch replay mean delta +8.75；single-helpful temporal/exact split ranker 命中 7/8 且 unsafe/unknown 0，但 batch-positive 仍选择过多 neutral/unknown，需 split validation，Stage 6 禁止 |
| 2026-05-29 | m13-stage4-target-topk10-coverage-seed703 | evaluation/debug | 复用 action_resp012 baseline，只把 `action_selection_topk` 从 3 扩到 10，重新做 candidate coverage 与 ranker training audit | true unseen seed1803；frozen init-fix checkpoint | 已完成 / coverage gap 修复，但 ranker 仍 No-Go | return 仍 -15.0，safety 0；84/84 oracle target 进入 logged top-k，missing oracle 0；candidate rows 821；single helpful logged 4、harmful logged 4；episode split ranker positive hit 0、unsafe selected 0 |
| 2026-05-29 | m13-stage4-target-ranker-training-seed703 | code/test/evaluation/debug | 新增 outcome-aware target ranker training target 诊断；将 candidate rows 转成 keep/select 标签并做 episode split signature ranker | true unseen seed1803；candidate-level target rows | 已完成 / No-Go；logged helpful 单步正样本太稀疏，episode split 下 signature ranker 没有恢复正样本 | targeted tests 47 passed；84 slots；single helpful logged 1、helpful missing 3、harmful logged 4；batch-positive safe logged 25；split signature rankers positive hit 0、unsafe selected 0 |
| 2026-05-29 | m13-stage4-target-candidate-ranking-seed703 | code/test/evaluation/debug | 新增 candidate-level target-ranking analyzer，将 baseline logged top-k target candidates 与 dynamic oracle target/outcome 对齐 | true unseen seed1803；action_resp012 baseline；target-outcome rows | 已完成 / 证明 logged top-k 有足够候选覆盖，但简单 ranking policy 会同时命中 harmful oracle；下一步需要 outcome-aware ranker | targeted tests 44 passed；84 slots 生成 270 candidate rows；oracle in logged top-k rate 0.786；18 missing oracle；top_logged_alternative oracle hit 0.690 但含 4 harmful/1 helpful；server_to_user_logged hit 0.536 且全 neutral |
| 2026-05-29 | m13-stage4-target-outcome-features-seed703 | code/test/evaluation/debug | 新增 target-outcome feature analyzer，将 target rank gap、single-intervention outcome 和 batch replay outcome 合并做特征切片 | true unseen seed1803；action_resp012 baseline vs dynamic target oracle | 已完成 / 证明 target 子问题需要 learned/outcome-aware ranking，不能用 top-k 或简单 host-role/step 规则直接放权 | targeted tests 42 passed；84 rows；single 4 helpful/4 harmful/76 neutral，mean delta -1.131；observed batch oracle delta +7.5；candidate_in_topk 66 rows 反而含 4 harmful/1 helpful；rank_missing 18 rows 有 3 helpful/0 harmful；agent3 Analyse server->user 全 neutral |
| 2026-05-29 | m13-stage4-target-oracle-probe-seed703 | code/test/evaluation/debug | 新增 target-rank gap analyzer；用 dynamic target 作为 oracle 对 action_resp012 baseline 做 target 替换 replay | true unseen seed1803；action_resp012 baseline vs dynamic target source | 已完成 / 证明 target drift 可解释且有组合收益，但不能用 single-intervention harmful signature 直接过滤 | targeted tests 39 passed；84 个同 action-type target drift rows，dynamic target 78.6% 已在 baseline adjusted top-3，平均 rank 2.12；single intervention 4 helpful/4 harmful/76 neutral；全部 target oracle batch replay mean delta +7.5，filtered local-risk replay only +2.5 |
| 2026-05-29 | m13-stage4-true-unseen-policy-gap-seed703 | code/test/evaluation/debug | 新增 policy-gap analyzer，对比 dynamic、init-fix、advnone 与 action-aware tie-break 的 intent/action/target/responsibility 分布 | true unseen seed1803；补充 default/mission action_resp012 eval | 已完成 / Stage 4 残余问题定位到 role/action drift 与 target drift；action_resp012 仅为诊断候选 | `tests/test_policy_gap_analysis.py` + `tests/test_models.py` 31 passed；init-fix/advnone 相比 dynamic 的 true unseen 差距先表现为 agent2/3 漂到 no-target Monitor/Stabilize；`action_responsibility margin=0.12` 把 unseen 从 -30.0 改到 -15.0 且 safety/traffic 0，但 mission 从 0.0 退到 -2.5，且 residual gap 主要来自 target drift |
| 2026-05-29 | m13-stage4-advantage-baseline-none-seed703 | code/test/training/evaluation/debug | 新增 `--graph-advantage-baseline none`，将 policy advantage 从 `ret - V(s)` 解耦为 reward-to-go | train seed703；default/mission/unseen；eval seed1703/1803 | 已完成 / 诊断未改善；Stage 4 仍 partial repair；Stage 5 Hold；Stage 6 禁止 | `tests/test_models.py` 30 passed；advnone Hetero return -5.0/0.0/-30.0，与 init-fix 基本一致，dynamic 为 0.0/-2.5/-5.0；safety failure 0；traffic-control 0；true unseen 差距不能只归因于 critic baseline advantage |
| 2026-05-29 | m13-stage4-critic-graph-init-isolation-seed703 | code/test/training/evaluation/debug | 隔离 `critic_graph_encoder` 初始化，修复 critic-only 改变 actor 初始权重的问题 | train seed703；default/mission/unseen；eval seed1703/1803 | 已完成 / Stage 4 robustness partial repair；Stage 5 仍 Hold；Stage 6 禁止 | `tests/test_models.py` 30 passed；init-fix Hetero return -5.0/0.0/-30.0，旧 Hetero -52.5/-52.5/-90.0，dynamic 0.0/-2.5/-5.0；traffic-control 从旧 Hetero ~0.53 降为 0；safety failure 0；true unseen 仍弱于 dynamic |
| 2026-05-29 | m13-stage5-runtime-router-second-train-seed703 | training/evaluation/diagnostic/debug | Stage 4 Hetero critic-only 第二 train seed 复核 + Stage 5 runtime filtered router | train seed703；default/mission/unseen；eval seed1703/1803；dynamic vs hetero vs filtered | 已完成 / 第二 train seed 暴露稳定性不足；Stage 5 继续 Hold；Stage 6 禁止 | dynamic return 0.0/-2.5/-5.0，Hetero return -52.5/-52.5/-90.0；filtered return 不变但 entropy/collapse 改善，replacement 12/11/5 且 harmful 0；runtime suppress 0、unknown prior 12/11/5；三场景 safety failure 0 |
| 2026-05-29 | m13-stage5-filtered-runtime-router-holdout-seed702 | evaluation/diagnostic/debug | runtime filtered relation-evidence router；holdout eval seed confirm | default/mission/unseen；eval seed1702/1802；closed-loop eval + replacement-cost audit | 已完成 / holdout 小门通过；Stage 5 仍 Hold；Stage 6 禁止 | default/mission 各 suppress 1 次、保留 4 个最终 replacement、mean delta 0；unseen suppress 0、保留 7 个 replacement、mean delta 0；三场景 safety failure 0；未新增代码变更 |
| 2026-05-29 | m13-stage5-filtered-runtime-router-seed702 | evaluation/diagnostic/debug | runtime filtered relation-evidence router；single-intervention signature risk suppressor | default/mission/unseen；closed-loop eval + replacement-cost audit | 已完成 / runtime 小门通过；Stage 5 仍 Hold；Stage 6 禁止 | `scripts/evaluate.py` 新增 `--relation-replacement-signature-risk`；default/mission 各 1 次 suppress，7 个最终 replacement、mean delta 0；unseen 0 suppress、6 个 replacement、mean delta 0；三场景 safety failure 0，tests 63 passed |
| 2026-05-29 | m13-stage5-filtered-replacement-replay-seed702 | evaluation/diagnostic/debug | filtered replacement replay；local temporal unsafe signature suppressor | default/mission/unseen；baseline open-loop + safe relation replacements | 已完成 / filtered replay 小门通过；Stage 5 仍 Hold；Stage 6 禁止 | 新增 `scripts/audit_relation_filtered_replacement_replay.py`；default/mission 各 suppress 1 个 unsafe signature、apply 9 个 replacement，mean delta 0；unseen suppress 0、apply 6，mean delta 0；relation intervention 非零且无 fallback |
| 2026-05-29 | m13-stage5-single-intervention-local-safety-calibration-seed702 | diagnostic/debug | local temporal replacement-safety calibration；leave-one-scenario-out | default/mission/unseen single-intervention rows | 已完成 / local calibration pass；Stage 5 仍 Hold；Stage 6 禁止 | 新增 `scripts/calibrate_relation_single_intervention_safety.py`；unknown signature 默认 safe；default/mission/unseen rows 10/10/6，harmful caught 2/2、harmful missed 0、safe suppressed 0/24、safe kept 24/24；唯一 unsafe signature 是 `blue_agent_4 Deceive/DeployDecoy office_network_subnet_server_host_2 -> Stabilize/Sleep` at step2 |
| 2026-05-29 | m13-stage5-single-intervention-replacement-audit-seed702 | evaluation/diagnostic/debug | Stage 5 one-replacement counterfactual replay；baseline open-loop + single candidate replacement | default/mission/unseen；2 episodes x 20 steps | 已完成 / 单替换因果证据增强；Stage 5 仍 Hold；Stage 6 禁止 | 新增 `scripts/audit_relation_single_intervention.py`；default/mission/unseen clean applied rows 10/10/6、fallback_after_target 0；default/mission 各 1 个局部 harmful replacement，均为 episode1 step2 `blue_agent_4` 的 `Deceive/DeployDecoy -> Stabilize/Sleep`，delta -50；unseen 6/6 neutral。当前 context 无法区分 harmful 与 neutral 同类样本，不能放权 actor |
| 2026-05-29 | m13-stage5-context-rich-replacement-calibration-seed702 | evaluation/diagnostic/debug | Stage 5 `relation_evidence_audit` + context-rich replacement targets + attribution confidence | default/mission/unseen；2 episodes x 20 steps | 已完成 / Stage 5 仍 Hold；Stage 6 禁止 | audit mode 生成替换样本：default/mission/unseen tiebreak rows 9/9/6，return -25/-25/-2.5，safety 0；context calibration harmful recall 1.0 但 safe keep 0；default/mission harmful rows 全部来自 multi-replacement cost episode，说明当前 target 仍是低置信 episode-level 归因 |
| 2026-05-29 | m13-stage5-relation-context-snapshot-smoke-seed702 | interface/evaluation/smoke/debug | Stage 5 replacement target state/relation context logging | default_eval；1 episode x 5 steps | 已完成 / logging Go；Stage 5 仍 Hold | `action_selection.jsonl` 20/20 rows 写出 `relation_context_snapshot`，包含 host/subnet/mission/responsibility/traffic context；return 0.0、safety failure 0、tiebreak rate 0。后续三场景 context-rich audit 与 single-intervention audit 已完成 |
| 2026-05-29 | m13-stage5-context-replacement-safety-calibration-seed702 | diagnostic/debug | Stage 5 context-signature replacement-safety calibration | default/mission/unseen replacement targets | 已完成 / context scorer No-Go | context features 比 transition-only 更细，但仍被 ambiguous signatures 卡住：default 漏掉 6/11 harmful，mission 抑制 7/9 safe，unseen 20/20 neutral rows 被误抑制；下一步需要补更细 state/relation context |
| 2026-05-29 | m13-stage5-replacement-safety-calibration-seed702 | diagnostic/debug | Stage 5 transition-level replacement-safety calibration；leave-one-scenario-out | default/mission/unseen replacement targets | 已完成 / transition-only scorer No-Go | transition-only scorer 抓住 default/mission harmful rows 20/20，但 safe rows 全部被抑制，unseen 20/20 neutral rows 也被误抑制；下一步必须用 context-aware scorer |
| 2026-05-29 | m13-stage5-replacement-safety-targets-seed702 | diagnostic/debug | Stage 5 replacement-cost audit target builder；冻结 relation-router 日志离线刷新 | default/mission/unseen；baseline vs v1/v2 router | 已完成 / Stage 5 Hold；下一步转 learned replacement-cost | 新增 `replacement_safety_targets.csv` 与 `replacement_transition_summary.csv`；default/mission 的 `ControlTraffic->Stabilize / AllowTrafficZone->Monitor`、`Deceive->Stabilize / DeployDecoy->Sleep` 标为 cost-positive；true unseen 同模式暂为 neutral，说明需学习跨场景 replacement safety 而不是硬规则 |
| 2026-05-29 | m13-stage5-relation-evidence-router-seed702 | evaluation/diagnostic | Stage 5 `relation_evidence` selection-router；冻结 Stage 4 checkpoint | default/mission/unseen；2 episodes x 20 steps | 已完成 / Stage 5 Hold；Stage 6 禁止 | v1 有 9-12% tiebreak，但 default/mission return 掉到 -25；v2 加 action-score 过滤后 return/safety 回到 0/0/-2.5 且 safety 0，但 tiebreak rate 0，基本 no-op |
| 2026-05-29 | m13-stage5-evidence-gate-coef005-seed702 | training/evaluation/diagnostic | Stage 5 evidence-conditioned relation gate；`trigger_mode=evidence` | train seed702；10-update pilot + 20-update confirm；default/mission/unseen | 已完成 / Stage 5 Hold；Stage 6 禁止 | evidence trigger 将 gate active 降至 58/56/50 rows；10-update entropy 1.550/1.557/1.555，但 confirm20 退回 1.259/1.296/1.259、collapse 4/4/4；return 0/0/-2.5，safety 0 |
| 2026-05-29 | m13-stage5-confirm-margin-gate-seed702 | training/evaluation/diagnostic | Stage 5 static gate confirm + margin-gated router | train seed702；20-update confirm；margin 10-update pilot；default/mission/unseen | 已完成 / Stage 5 Hold；Stage 6 禁止 | static `coef=0.05/0.025` confirm20 return 0/0/-2.5 且 safety 0，但 entropy 1.259/1.296/1.259、collapse 4/4/4；`margin=0.02` 抑制约 40% gate rows 但行为不变 |
| 2026-05-29 | m13-stage5-gate-dynamic-actor-coef005-pilot-seed702 | training/evaluation/ablation | Stage 5 relation-gated intent；actor dynamic + hetero gate metadata；coef 0.1/0.05 小系数复核 | train seed702；10 updates；default/mission/unseen 各 2 episodes x 20 steps | 已完成 / 历史 10-update Go-to-confirm；后续 confirm 已改为 Hold | coef0.1 return 0/0/-2.5 且 safety 0，但 entropy 降至 1.022/1.022/0.950、traffic-control 0，判定过度保守；coef0.05 return 0/0/-2.5，safety 0，entropy 1.561/1.511/1.561，collapse count 3/3/3，traffic-control 0.126/0.158/0.126，允许做 Stage 5 confirm |
| 2026-05-29 | m13-stage5-gate-dynamic-actor-targeted-seed702 | evaluation/audit | Stage 5 pure gate audit；actor graph 保持 dynamic，gate 单独读取 `hetero_entity_v2` metadata | default/mission/unseen；gate-on/off；各 2 episodes x 10 steps | 已完成 / Stage 5 audit Go；只支持小训练，不支持 Stage 6 | 270 paired rows；gate active 270；intent/action changed 19；unsafe traffic suppressed rows 48；traffic actions 从 off 18/18/18 降到 on 12/16/12；BlockTrafficZone 0；return 与 safety 均不退化 |
| 2026-05-29 | m13-stage5-relation-intent-gate-smoke-seed702 | interface/evaluation/smoke | Stage 5 relation-gated intent router；gate-on/off paired smoke | default_eval seed1701；1 episode x 5 steps；checkpoint `m13_hetero_v2_advnorm_vcoef01_confirm20_seed702` | 已完成 / Stage 5 工程入口 Go；后续 targeted audit 和 pilot 已完成 | 新增默认关闭 `--relation-intent-gate-coef` 与 relation→intent metadata bias；gate-on/off 20 rows 对照中 gate active 20、intent changed 4、action changed 4、unsafe traffic suppression 2；return 0.0，safety failure 0；后续使用 dynamic actor + hetero gate metadata 完成更干净审计 |
| 2026-05-29 | m13-hetero-v2-advnorm-vcoef01-confirm20-seed702 | training/evaluation/confirm | Stage 4 confirm；Hetero critic-only advnorm/vcoef0.1 vs dynamic control | train seed702；20 updates；default/mission/unseen 各 2 episodes x 20 steps | 已完成 / Stage 4 confirm Go，允许设计 Stage 5 relation-gated intent；Stage 6 仍未放权 | Hetero default/mission/unseen return 为 0.0/0.0/-2.5，dynamic 为 -2.5/-17.5/-30.0；safety failure 全 0；Hetero entropy 1.398/1.398/1.332，dynamic 1.609/1.630/1.609；traffic-control 约 0.2；Hetero loss spike 更高 618.005 vs dynamic 208.931，因此 Stage 5 必须受控 gate，不能直接进入 selective actor |
| 2026-05-29 | m13-hetero-v2-advnorm-vcoef01-pilot-seed702 | training/evaluation/ablation/diagnostic | Stage 4 graph advantage normalization + value loss coef 0.1；Hetero critic vs dynamic control | train seed702；10 updates；default/mission/unseen 各 2 episodes x 20 steps；补充 off-policy value diagnostic | 已完成 / Stage 4 Go-to-confirm，Stage 5 仍未放权 | 新增 `--graph-advantage-mode normalized` 与 `--graph-value-loss-coef 0.1`；Hetero default/mission/unseen return 为 0.0/0.0/-2.5，dynamic 为 0.0/0.0/-27.5；safety failure 全 0；Hetero selected intent entropy 1.561，低于 dynamic 1.71+ 但不 collapse；traffic-control rate 0.126/0.158/0.126 低于 dynamic 0.2；需 20-update 或 seed 复核后才允许 Stage 5 |
| 2026-05-29 | m13-hetero-v2-value-offpolicy-diag-seed702 | evaluation/diagnostic/ablation | Stage 4 frozen-actor/off-policy value diagnostic；dynamic behavior 与 hetero behavior | default/mission/unseen；每个 behavior 3 场景 x 2 episodes x 20 steps | 已完成 / value diagnostic No-Go，Stage 4 仍 Hold | 新增 `scripts/diagnose_critic_value_offpolicy.py` 与 `tests/test_offpolicy_value_diagnostic.py`；dynamic behavior 下 dynamic RMSE 3.232，hetero no-aux/aux1/aux0.1 为 3.302/3.319/3.318；hetero behavior 下 dynamic RMSE 3.520，hetero 为 3.607/3.627/3.626；Hetero MAE 局部较低但 correlation/EV 近 0 或更差，不足以放行 Stage 5 |
| 2026-05-29 | m13-hetero-v2-critic-aux-pilot-seed702 | training/evaluation/ablation | Stage 4 critic-only auxiliary risk head；coef 1.0 与 0.1 | train seed702；10 updates x 8 rollout steps；default/mission/unseen 各 2 episodes x 20 steps | 已完成 / auxiliary risk head No-Go，Stage 4 仍 Hold | 新增 `critic_aux_head`、`--critic-risk-aux-coef` 和 mission/traffic/responsibility targets；targeted tests `32 passed`；aux loss 生效但 loss_base mean/max 约 408.3/2475.9，高于 no-aux 72.4/390.1；return 仍 -2.5/-2.5/-30.0，entropy 约 1.088，低于 dynamic control 1.71+ |
| 2026-05-29 | m13-hetero-v2-critic-only-pilot-seed702 | training/evaluation/control | Stage 4 critic-only Hetero v2 vs dynamic critic control | train seed702；10 updates x 8 rollout steps；default/mission/unseen 各 2 episodes x 20 steps | 已完成 / Stage 4 Hold，不能进 Stage 5 | critic-only loss_base mean/max 72.37/390.13，低于 dynamic control 478.65/2129.66；安全指标全 0 且 traffic-control rate 0.0 vs control 0.2；但 return default/mission/unseen 为 -2.5/-2.5/-30.0，未优于 control 0/0/-27.5，selected intent entropy 约 0.98-1.01，低于 control 1.71-1.74 |
| 2026-05-29 | m13-hetero-v2-critic-only-smoke-seed702 | interface/training/evaluation/smoke | Stage 4 critic-only Hetero v2 path；actor dynamic graph，critic `hetero_entity_v2` | train seed702 1 update x 2 rollout steps；default_eval seed1701 1 episode x 5 steps | 已完成 / Stage 4 工程入口 Go；后续 pilot 已 Hold | 新增 train/eval `--critic-graph-mode` 与独立 critic graph encoder；checkpoint 写入 `critic_graph_mode=hetero_entity_v2` 且包含 `critic_graph_encoder.*`；targeted tests `30 passed`；smoke eval invalid/safety/traffic-control 均为 0 |
| 2026-05-29 | m13-hetero-v2-action-change-targeted-audit | diagnostic/evaluation/audit | Hetero Graph v2 targeted counterfactual audit + action-changing explanation gate | default_eval、mission_preference_shift、unseen_seed_eval；frozen hetero simple checkpoint seed702；2 episodes x 10 steps | 已完成 / Stage 4 设计 gate Go，actor 仍 No-Go | 新增 `scripts/analyze_hetero_relation_counterfactual.py`；三场景 targeted audit 共 1620 records，action-changing rows=210；top support=154、structural support=56、missing=0、dangerous masked traffic=0；判定可进入 critic-only 设计/小训练，不允许直接 actor 放权 |
| 2026-05-29 | m13-hetero-v2-counterfactual-smoke-seed702 | interface/diagnostic/smoke | Hetero Graph v2 schema + relation mask counterfactual audit | default_eval、mission_preference_shift、unseen_seed_eval；frozen hetero simple checkpoint seed702 | 已完成 / 工程 Go，算法仍为 early diagnostic | 新增 `hetero_entity_v2`、relation masks 和 `relation_explanations`；targeted tests `8 passed`；三场景 smoke audit 共 90 records，subnet_only/no-host/no-agent/no-mission 均能改变部分 action 或 intent 分布 |
| 2026-05-29 | m12-relation-action-credit-pilot | training/evaluation/ablation/aggregation/diagnostic | Relation-derived action credit；dynamic control vs hetero relation vs relation-action credit | default、mission shift、true unseen；train seeds 702/703，eval group1703 | 已完成 / relation-action credit No-Go | 24 runs 聚合完成，`failure_rows=12`；action credit 训练信号增强但 return 和 tiebreak/safety 退化，relation_action_credit default/mission/unseen 为 -235.625/-261.875/-136.875，tiebreak 约 0.505 |
| 2026-05-29 | m11-hetero-relation-safe-pilot | training/evaluation/ablation/aggregation/diagnostic | Safety-aware relation encoder；dynamic control vs hetero relation vs hetero relation_safe | default、mission shift、true unseen；train seeds 702/703，eval group1703 | 已完成 / relation_safe No-Go | 24 runs 聚合完成，`failure_rows=12`；dynamic default/mission/unseen 为 -178.125/-184.375/-265.000 且 safety 0；relation 与 relation_safe 均为 -235.625/-238.750/-116.875，true unseen 强但 tiebreak/safety failure 未修复 |
| 2026-05-29 | m10-topology-router-v2-pilot | training/evaluation/baseline/aggregation/diagnostic | Topology-aware Responsibility Router v2；Graph-HMARL dynamic argmax/fixed tie-break/old LRR/topology router 对照 | default、host perturb、mission shift、true unseen；seed703/eval group1701 | 已完成 / Router v2 No-Go | 27 runs 聚合完成，`failure_rows=0`；argmax overall -151.00、fixed -154.25、old LRR -157.50；topology router alpha0.25 -197.75、alpha0.5 -224.75；alpha0.5 降低 collapse 但 selected traffic-control rate 约 0.391，不能替代 deterministic tie-break |
| 2026-05-29 | m10-topology-router-v2-setup | planning/interface/debug/dry-run | Topology-aware Responsibility Router v2；Graph-HMARL dynamic router pilot 入口 | seed703 pilot dry-run；default、host perturb、mission shift、true unseen | 已完成阶段 0/1 工程入口；后续正式 pilot 已 No-Go | 新增 `responsibility_router_mode=topology`、`configs/m10_topology_router_v2_pilot.json` 和 M10 计划文档；dry-run 展开 27 条命令；后续使用 WSL `cc4` 环境完成全量测试 `125 passed` 与正式 pilot |
| 2026-05-29 | m9-hetero-diagnostic-final-gate | ablation/training/evaluation/aggregation/debug | hetero node/edge 消融、relation-aware typed-edge encoder、final gate | default、host perturb、mission shift、true unseen；train seeds 702/703，eval groups 1701/1702 | 已完成 / hetero relation No-Go，M8 dynamic 保持论文主线 | `m9_hetero_graph_ablation` 50 runs、`m9_hetero_relation_pilot` 32 runs、`m9_hetero_final_gate` 24 runs 均完成；host-subnet only 明显有害；relation 改善 true unseen 但触发 tiebreak overuse 与 safety failure；最终不把 hetero/relation 写入主表 |
| 2026-05-29 | m9-hetero-graph-confirm | training/evaluation/aggregation/generalization | M8 dynamic frozen control vs `graph_mode=hetero_entity` | default、host perturb、mission shift、true unseen；train seeds 702/703，eval groups 1701/1702 | 已完成 / Confirm 暂不进入主线 Go | 36 runs 全部 completed；聚合 `rows=36`、`train_rows=4`、`eval_rows=32`、`gaps=24`、`statistics_rows=8`、`failure_rows=0`；hetero overall mean return -191.500，dynamic control -188.375；hetero default/host 略好但 mission/unseen 略差，intent entropy 1.323 低于 dynamic 1.523；判定为结构候选，不进入主线 |
| 2026-05-29 | m9-hetero-graph-prototype | training/evaluation/aggregation | Heterogeneous Cyber Entity Graph prototype；M8 dynamic frozen control vs `hetero_entity` | default、mission shift、true unseen；seed703/eval group1701 | 已完成 / 早期正向信号，已进入 confirm | 8 runs 全部 completed；聚合 `rows=8`、`train_rows=2`、`eval_rows=6`、`statistics_rows=6`、`failure_rows=0`；hetero default -110 vs dynamic -165，mission -193 vs -195，unseen -94 vs -92；安全指标全 0，但单 seed 不足以写主贡献 |
| 2026-05-29 | m9-lrr-prior-diagnostic | training/evaluation/aggregation/debug | LRR + weak responsibility prior；alpha 0.25/0.5，prior coef 0.02 | default、host perturb、mission shift、true unseen；seed703/eval group1701 | 已完成 / LRR No-Go 复核 | 10 runs 全部 completed；聚合 `rows=10`、`train_rows=2`、`eval_rows=8`、`statistics_rows=8`、`failure_rows=0`；alpha0.25+prior entropy 1.322 但 overall return -187.5；alpha0.5+prior 等同原 LRR，overall -157.5；未能优于 argmax/fixed tie-break |
| 2026-05-29 | m9-lrr-seed703-full-pilot | training/evaluation/baseline/aggregation | Graph-HMARL dynamic argmax / fixed tie-break / learned LRR alpha0.5；sleep/rule baseline | default、host perturb、mission shift、true unseen；seed703/eval group1701 | 已完成 / LRR No-Go | 17 runs 全部 completed；聚合 `rows=17`、`train_rows=3`、`eval_rows=12`、`baseline_rows=2`、`statistics_rows=14`、`failure_rows=0`；LRR overall return -157.5，argmax -151.0，fixed -154.25；LRR entropy 1.302 低于 argmax/fixed 约 1.312，mission shift return 明显变差 |
| 2026-05-29 | m9-lrr-seed703-quick-pilot | interface/smoke/training/evaluation/aggregation | M9 Learnable Responsibility Router 最小实现；Graph-HMARL dynamic argmax / fixed tie-break / learned router alpha 0.5 | quick default_eval | 已完成 quick smoke；后续正式 pilot 已判定 No-Go | LRR 代码入口、配置字段、checkpoint/eval 恢复和聚合字段已接通；targeted tests `67 passed`；dry-run 展开 17 条命令；quick limit 运行 3 train + 3 eval，聚合 `rows=6`、`train_rows=3`、`eval_rows=3`、`failure_rows=0`；LRR quick entropy 1.4446 高于 argmax/tie-break 1.3322，但该结果仅验证接口和短链路 |
| 2026-05-28 | m8-paper-table-confirm | training/evaluation/baseline/ablation/aggregation | M8 paper table confirm：Graph-HMARL dynamic personalized、Graph-HMARL entity-lite personalized、sleep/rule baselines | default_eval、true unseen_seed_eval、mission_preference_shift | 已完成 / 聚合完成 | 48 runs 全部 completed；聚合 `rows=48`、`train_rows=6`、`eval_rows=36`、`baseline_rows=6`、`gaps=24`、`statistics_rows=8`、`failure_rows=6`；Graph-HMARL dynamic overall eval mean return -153.833，default/shift/unseen 为 -142.167/-152.333/-167.000，critical/mediator 0.0；Graph-HMARL entity-lite overall -167.944，default/shift/unseen 为 -147.333/-148.500/-208.000，unseen gap 更大且 6 行 failure cases；sleep/rule baseline 为 -210.417/-273.958 |
| 2026-05-28 | m8-main-v2-compact-core | training/evaluation/baseline/ablation/aggregation | M8 main v2 compact core：flat MAPPO、flat H-MARL shared、entity-lite H-MARL personalized、Graph-HMARL entity-lite personalized、Graph-HMARL dynamic personalized、sleep/random/rule baselines | default_eval、true unseen_seed_eval、mission_preference_shift | 已完成 / 聚合完成 | 159 runs 全部 completed；聚合 `rows=159`、`train_rows=15`、`eval_rows=135`、`baseline_rows=9`、`gaps=90`、`statistics_rows=18`、`failure_rows=63`；Graph-HMARL dynamic overall eval mean return 最好（-187.704），default/shift/unseen 分别 -190.667/-184.111/-188.333，critical/mediator 0.0；Graph-HMARL entity-lite default 最好（-164.111）但 unseen 降到 -234.667；sleep baseline -210.417，短预算下仍很强 |
| 2026-05-28 | m8-main-v2-compact-confirm-diagnostic | debug/ablation | M8 main v2 compact confirm 初版，含过重的 shared dynamic 图对照 | default_eval、true unseen_seed_eval、mission_preference_shift | 已中止 / 诊断完成 | dry-run 189 条命令和测试通过；真实运行中 `graph_hmarl_shared_dynamic_history_pref_loss` 评估单条耗时约 8-9 分钟且高 CPU，判定不是挂死但不符合“更少轮”目标；旧 tag 留有部分结果但不作为正式聚合结论，已改用 compact core |
| 2026-05-28 | m8-main-final-reduced | training/evaluation/baseline/ablation/aggregation | M8 main final 简化筛选矩阵：flat MAPPO、flat H-MARL shared、entity-lite personalized、Graph-HMARL dynamic personalized、sleep/random/rule baselines | default_eval、true unseen_seed_eval、mission_preference_shift | 已完成 / 聚合完成 | 62 runs 全部 completed；聚合 `rows=62`、`train_rows=8`、`eval_rows=48`、`baseline_rows=6`、`gaps=32`、`statistics_rows=15`、`failure_rows=24`；Graph-HMARL dynamic 平均 return 最好（overall -198.750），default/shift/unseen 分别 -195.750/-188.250/-212.250，critical/mediator 均 0.0；entity-lite return 次之但出现 critical/mediator 和 intent collapse；flat/shared 对照明显较弱 |
| 2026-05-28 | m8-gat-qualification | training/evaluation/ablation/aggregation | Graph-HMARL dynamic simple vs GAT 资格实验 | default_eval、unseen_seed_eval、host_alert_order_perturb、mission_preference_shift | 已完成 / GAT No-Go | 聚合 `rows=36`、`train_rows=4`、`eval_rows=32`、`gaps=24`；simple default/unseen return -447.500/-435.125 且 safety=0；GAT default/unseen return -528.750/-588.250，intent entropy 约 1.12，critical/mediator 约 0.009；GAT 不进入 M8 main 主表，已创建 `configs/m8_main_final.json` |
| 2026-05-28 | m8-decision-protocol-and-main-candidate | planning/interface/aggregation/dry-run | M8 判定协议、RuleBaseline 冻结、GAT 资格配置、M8 main candidate、统计/失败案例聚合输出 | M8 main 前协议与 dry-run | 已完成阶段 0/0.5/1 关键落地；后续 GAT 资格已真实运行并 No-Go | pytest `103 passed`；`m8_gat_qualification` dry-run 36 条命令；`m8_main_candidate` 全量预计 960 条命令，limit 1 dry-run 6 条命令；三组 M8 targeted 已重新聚合并输出 `*_statistics.csv` 与 `*_failure_cases.csv` |
| 2026-05-27 | m8-shared-head-collapse | training/evaluation/ablation/aggregation | M8 targeted：shared vs personalized 复核（true unseen 语义） | default_eval、unseen_seed_eval、mission_preference_shift | 已完成 / 聚合完成 | 聚合 `rows=60`、`train_rows=6`、`eval_rows=54`、`gaps=36`；personalized safety=0.0 且 intent entropy 均值约 1.45；shared 复现 intent collapse（intent entropy 均值约 0.33）且 critical block 均值约 0.061 |
| 2026-05-27 | m8-tiebreak-sensitivity | training/evaluation/ablation/aggregation | M8 targeted：tie-break margin sweep（seed 703） | default_eval、unseen_seed_eval、host_alert_order_perturb、mission_preference_shift | 已完成 / 聚合完成 | 聚合 `rows=52`、`train_rows=4`、`eval_rows=48`、`gaps=36`；关闭 tie-break（argmax）时 intent entropy 约 1.02（低于 1.2）；margin `0.03/0.07/0.12` 均提升到 >1.31，tiebreak rate 约 0.20，return 未崩塌 |
| 2026-05-27 | m8-targeted-graph-tradeoff | training/evaluation/baseline/ablation/aggregation | M8 targeted：graph-mode trade-off + true unseen seed offset | default_eval、unseen_seed_eval、host_alert_order_perturb、mission_preference_shift | 已完成 / 聚合完成 | 聚合 `rows=126`、`train_rows=9`、`eval_rows=108`、`baseline_rows=9`、`gaps=81`；三种 graph_mode 的 invalid/critical/mediator 均为 0.0；entity_lite default mean return -416.611±25.237；dynamic unseen intent entropy 最小 1.3568；static unseen mean return -376.722±36.973 |
| 2026-05-27 | m8-targeted-setup-dry-run | planning/debug/dry-run | M8 claim-evidence、true unseen seed offset、graph trade-off / tie-break / shared-head targeted configs | default_eval、true unseen_seed_eval、host_alert_order_perturb、mission_preference_shift | 已完成阶段 0-2；dry-run 通过；后续已完成真实 M8 targeted 运行与聚合 | 全量 pytest 96 passed；新增 `scenario_eval_seed_offsets`，确认 `unseen_seed_eval` 从 actual seed 1701 映射为 1801 且保留 eval group 1701；dry-run 展开 graph tradeoff 126 条、tie-break 52 条、shared-head 60 条 |
| 2026-05-27 | m7-full-ready-v3 | training/evaluation/baseline/ablation/aggregation | 完整 M7 v3：Graph-HMARL personalized dynamic/static/entity_lite + responsibility tie-break、shared/head/action-selection 对照、flat baselines、sleep/random/rule baselines | default_eval、unseen_seed_eval、host_alert_order_perturb、mission_preference_shift | 已完成 / M7 v3 Go，可进入 M8 讨论准备 | rehearsal 6 runs completed；正式 v3 360 runs completed；聚合 `rows=360`、`train_rows=27`、`eval_rows=324`、`baseline_rows=9`、`gaps=243`；主线 dynamic invalid/critical/mediator 均 0.0，intent entropy 最小 1.3308，tiebreak rate 最大 0.3246；return 相对 frozen baseline 未崩塌 |
| 2026-05-27 | m7-intent-stability-tiebreak-confirm | debug/evaluation/training/ablation/aggregation/interface | Graph-HMARL dynamic deterministic responsibility tie-break，`intent_tiebreak_margin=0.07` | default_eval、host_alert_order_perturb、mission_preference_shift；完整 M7 v3 dry-run | 已完成 / Confirm Go，已创建完整 M7 v3 配置但未运行 | pytest 94 passed；seed703 tiebreak pilot 10 runs completed，confirm 20 runs completed；confirm 聚合 `rows=20`、`eval_rows=18`、`gaps=12`；seed703 三场景 mean intent entropy 为 1.3435/1.3461/1.3326，critical block/invalid/mediator intervention 均为 0.0；seed702 未退化；`configs/m7_full_experiment_ready_v3.json` dry-run 360 条命令通过 |
| 2026-05-27 | m7-intent-stability-seed703-repair | debug/training/evaluation/ablation/aggregation | Graph-HMARL dynamic seed 703 intent diagnostics、entropy probe、低温 balance/margin regularizer | default_eval、host_alert_order_perturb、mission_preference_shift | 已完成 / No-Go | pytest 88 passed；diagnostic 3 eval runs、entropy probe 20 runs、balance pilot 20 runs 全部 completed；诊断显示 `mean_intent_prob_entropy≈1.772` 但 `mean_eval_intent_top1_margin≈0.160`，属于低 margin argmax 固定而非高置信度 collapse；entropy 0.05/0.10 与低温 balance/margin 均未把 seed 703 eval intent entropy 提升到 1.2；不进入 confirm，不创建完整 M7 v3 |
| 2026-05-27 | m7-fix-targeted-pilot | training/evaluation/ablation/aggregation/debug | Graph-HMARL dynamic/entity_lite/static shifted preference 修复 + `intent_entropy_coef=0.02` 对照 | default_eval、host_alert_order_perturb、mission_preference_shift | 已完成 / 部分 Go，整体 No-Go | 80 runs 全部 completed；8 train、72 eval、48 paired gaps；pytest 80 passed；`mission_preference_shift` critical block 全部降为 0.0，seed 702 safety 修复达标；但 seed 703 evaluation intent entropy 仍低于 1.2，dynamic 约 1.02、entity_lite/static 低于 0.9；不创建完整 M7 v3，继续做 intent 稳定性小修复 |
| 2026-05-27 | m7-full-ready-v2 | training/evaluation/baseline/ablation/aggregation | 完整 M7 ready matrix：flat MAPPO、H-MARL、Graph-HMARL preference/head/graph 消融、sleep/random/rule baselines | default_eval、unseen_seed_eval、host_alert_order_perturb、mission_preference_shift | 已完成 / M8 No-Go | 360 runs 全部 completed；27 train、324 eval、9 baseline、243 paired gaps；checkpoint load success 1.0；Graph-HMARL preference-loss 主线 default safety 达标且优于 sleep/rule baselines，但 mission_preference_shift 下出现 critical block，shared head 明显 intent collapse，部分 personalized seed intent entropy 低于 1.2；不进入 M8，转入 mission preference shift safety 与 intent 稳定性修复 |
| 2026-05-27 | m7-full-readiness-gate | training/evaluation/ablation/aggregation/interface | Graph-HMARL personalized history_soft preference loss、coef sweep、H-MARL/head、graph/entity 消融 | paired default_eval + host_alert_order_perturb；full M7 dry-run | 已完成 / Go，停止在完整 M7 前 | pytest 73 passed；v4 preference-loss return 回到 -75.0 且 safety 为 0；coef 0.01/0.05/0.1 均保持 -75.0；Graph personalized 明显优于 shared；dynamic/static/entity-lite Graph-HMARL safety 全 0，return 分别 -75.0/-77.5/-77.5；`configs/m7_full_experiment_ready.json` dry-run 360 条命令通过，完整 M7 未启动 |
| 2026-05-26 | m7-action-preference-loss-pilot-v2 | training/evaluation/ablation/aggregation/debug | Graph-HMARL personalized history current/hard/topk/preference-loss | paired default_eval + host_alert_order_perturb | 已完成 / No-Go | pytest 58 passed；诊断训练 `loss_pref=0.1938`、`preference_penalty_active_rate=0.0066`；28 个正式 run 全部 completed；preference-loss 训练信号非零但 evaluation mean return 仍为 -98.3333，未优于 hard guard，完整 M7 继续暂停 |
| 2026-05-26 | m7-action-preference-loss-pilot | training/evaluation/ablation/aggregation/debug | Graph-HMARL personalized history current/hard/topk/preference-loss | paired default_eval + host_alert_order_perturb | 已完成 / No-Go | pytest 54 passed；28 个正式 run 全部 completed；preference-loss return 与 hard guard 相同为 -98.3333，`loss_pref=0.0`，未产生动作分布改善；完整 M7 继续暂停 |
| 2026-05-26 | m7-topk-mediator-pilot | training/evaluation/ablation/aggregation | Graph-HMARL personalized history current/hard/topk | paired default_eval + host_alert_order_perturb | 已完成 / No-Go | pytest 45 passed；21 runs 全部 completed；top-k mediator 替换率 0.0，return 与 current 相同但未产生有效介入，不能进入完整 M7 |
| 2026-05-26 | m7-action-selection-pilot | training/evaluation/ablation/aggregation | Graph-HMARL personalized history current/hard/soft | paired default_eval + host_alert_order_perturb | 已完成 | pytest 37 passed；21 runs；3 checkpoints；18 eval rows；9 paired gaps；hard/soft 均未改善 return，current 仍最好 |
| 2026-05-26 | m7-scoring-pilot | training/evaluation/ablation/aggregation | Graph-HMARL personalized history current/scoring | paired default_eval + host_alert_order_perturb | 已完成 | pytest 35 passed；14 runs；2 checkpoints；12 eval rows；6 paired gaps；invalid/mediator/mission_critical_block rate 均为 0.0 |
| 2026-05-26 | m7-preference-pilot | training/evaluation/ablation/aggregation | H-MARL/Graph-HMARL + preference/personalized heads | paired default_eval + host_alert_order_perturb | 已完成 | pytest 28 passed；35 runs；5 checkpoints；30 eval rows；15 paired gaps；invalid action rate 0.0 |
| 2026-05-26 | m7-pilot-preflight | training/evaluation/aggregation | MAPPO/H-MARL/Graph Entity-HMARL | default_eval + host_alert_order_perturb | 已完成 | pytest 23 passed；pilot 9 runs；eval rows=6；gaps=3；invalid action rate 均为 0.0 |
| 2026-05-26 | m7-pre-experiment-framework | training/evaluation/aggregation | M7 论文预实验框架 | batch dry-run + limit 1 + aggregate | 已完成 | pytest 19 passed；limit 1 完成 MAPPO 训练与评估；聚合 rows=2 |
| 2026-05-26 | m0-m6-short-prototype | 综合 | M0-M6 短训练原型 | CAGE4 BlueEnterpriseWrapper | 已完成 | pytest 15 passed；M0-M6 均完成短验收 |
| 2026-05-26 | eval-mappo-hmarl-graph | evaluation | MAPPO/H-MARL/Graph Entity-HMARL | 2 episodes, steps 8 | 已完成 | checkpoint 均可加载，invalid action rate 0.0 |
| 2026-05-26 | train-ippo-mappo-hmarl-graph | training | IPPO/MAPPO/H-MARL/Graph Entity-HMARL | 3 updates, rollout steps 4 | 已完成 | 4 类学习原型均无 NaN 并保存 checkpoint |
| 2026-05-26 | baseline-and-mediator-batch | baseline | Sleep/RandomMasked/RuleBaseline/RuleMediator | 10 episodes, steps 10 | 已完成 | RandomMasked+mediator intervention rate 0.1244 |
| 2026-05-26 | m0-smoke-sleep-random | smoke | Sleep/RandomMasked | 3 step CAGE4 smoke | 已完成 | 5 个 blue agents；普通 obs 92，HQ obs 210 |
| 2026-05-25 | docs-skill-created | 项目管理 | 文档同步流程搭建 | 项目文档管理 | 已完成 | 安装 `$cage4-experiment-doc-sync` 并创建持续实验记录文件 |

## 2026-05-30 08:59 Asia/Shanghai - m13-stage4-value-nonzero-weight-fixed-actor-seed702

- 类型：code/training/evaluation/debug/value-calibration/ablation
- 状态：已完成；nonzero-target scalar value weighting 只保留窄 unseen 负 target slice 信号，overall/default/mission/unseen value error 更差；Stage 4 继续 validation，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --graph-value-nonzero-target-weight 3.0 --init-checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --record-intents --run-id m13_stage4_value_nonzero_weight_fixed_actor_seed702 --overwrite`
  - 同 checkpoint 运行 default seed1702、mission seed1702、unseen seed1802 评估，并运行 `scripts/analyze_actor_critic_drift.py`。
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/diagnose_critic_value_offpolicy.py --behavior-checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --candidate noaux=runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --candidate fixed_event=runs/m13_stage4_critic_aux_event_risk_fixed_trained_actor_seed702/checkpoint.pt --candidate valuew3=runs/m13_stage4_value_nonzero_weight_fixed_actor_seed702/checkpoint.pt --scenario-seed default_eval=1702 --scenario-seed mission_preference_shift=1702 --scenario-seed unseen_seed_eval=1802 --episodes 2 --episode-steps 20 --preference-mode history_soft --out-dir runs --run-id m13_stage4_value_nonzero_weight_offpolicy_seed702 --overwrite`
  - 同 off-policy 结果运行 strict nonzero 与 all-target calibration audit，输出 `runs/m13_stage4_value_nonzero_weight_calibration_nonzero_seed702/` 与 `runs/m13_stage4_value_nonzero_weight_calibration_all_seed702/`。
- 配置：actor graph `dynamic`，critic graph `hetero_entity_v2`；从 no-aux Stage 4 confirm checkpoint warm-start 已训练 actor；`graph_policy_loss_coef=0.0` 固定 actor surface；`graph_value_nonzero_target_weight=3.0` 只上调非零 return target 的 graph value loss 权重。
- 方法：先在 fixed trained actor 口径下验证 scalar value weighting 是否能放大 nonzero return target 的 critic 信号，再用同一 no-aux behavior policy 比较 noaux、fixed_event 和 valuew3 的 off-policy value prediction。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- Seed：train seed 702；eval/behavior seeds 1702/1802。
- 持续时间：未记录。
- 关键指标：
  - 工程验证：`tests/test_models.py` 36 passed；训练日志写出 `graph_value_nonzero_target_weight=3.0`、`graph_value_target_nonzero_rate=0.875`、`graph_value_loss_weight_mean=2.75`、`value_loss_unweighted=112.736`。
  - Eval：default/mission/unseen return 为 0.0/0.0/-2.5；safety/invalid/mediator/critical block 全 0；traffic-control rate 0.2；selected intent entropy 为 1.373/1.373/1.332。
  - Drift：noaux vs valuew3 的 actor_heads/shared_actor_encoder relative delta 为 0.0/0.0；critic_graph_encoder/critic_head relative delta 为 0.0137/0.0218。
  - Off-policy overall MAE/RMSE：noaux 0.603/0.626，fixed_event 0.806/0.874，valuew3 0.855/0.921。
  - Scenario MAE/RMSE：default noaux 0.676/0.677、fixed_event 0.956/0.957、valuew3 1.007/1.008；mission 同 default；unseen noaux 0.458/0.509、fixed_event 0.506/0.678、valuew3 0.550/0.717。
  - Strict nonzero calibration：valuew3 在 unseen `return_target_bucket=target_neg_lt_1` slice 仍改善，90 rows，MAE/RMSE 0.0952/0.1059 vs noaux 0.2353/0.2393，better rate 0.9889；但弱于 fixed_event 的 0.0557/0.0637。
- 产物：
  - `runs/m13_stage4_value_nonzero_weight_fixed_actor_seed702/`
  - `runs/m13_stage4_value_nonzero_weight_fixed_actor_default_seed702/`
  - `runs/m13_stage4_value_nonzero_weight_fixed_actor_mission_seed702/`
  - `runs/m13_stage4_value_nonzero_weight_fixed_actor_unseen_seed702/`
  - `runs/m13_stage4_value_nonzero_weight_fixed_actor_drift_seed702/`
  - `runs/m13_stage4_value_nonzero_weight_offpolicy_seed702/`
  - `runs/m13_stage4_value_nonzero_weight_calibration_nonzero_seed702/`
  - `runs/m13_stage4_value_nonzero_weight_calibration_all_seed702/`
- 已更新文档：experiment records、results summary、decision log、task board、roadmap、ablation plan、M13 material passport、module specs、metrics、testing plan。
- 备注：该结果说明“只给非零 return target 加 scalar value weight”会保留同一个 unseen 负 target 窄切片，但不能改善整体 value calibration，反而比 fixed_event 更差。该开关保留为默认关闭诊断工具，不作为 Stage 4 Go。
- 下一步：不要继续简单 scalar value weighting sweep；若继续 critic objective 分支，应设计 balanced/off-policy event target、带 overall-error constraint 的 slice-aware objective 或更直接的 value objective 诊断，并继续禁止 Stage 5/6 放权。

## 2026-05-30 08:38 Asia/Shanghai - m13-stage4-fixed-event-value-offpolicy-seed702

- 类型：debug/value-calibration/ablation
- 状态：已完成；strict nonzero slice 出现窄正向信号，但整体 value/error 与 return evidence No-Go；Stage 4 继续 validation，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/diagnose_critic_value_offpolicy.py --behavior-checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --candidate noaux=runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --candidate event=runs/m13_stage4_critic_aux_event_risk_pilot_seed702/checkpoint.pt --candidate fixed_event=runs/m13_stage4_critic_aux_event_risk_fixed_trained_actor_seed702/checkpoint.pt --scenario-seed default_eval=1702 --scenario-seed mission_preference_shift=1702 --scenario-seed unseen_seed_eval=1802 --episodes 2 --episode-steps 20 --preference-mode history_soft --out-dir runs --run-id m13_stage4_fixed_event_value_offpolicy_seed702 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_critic_value_calibration.py --input noaux_behavior=runs/m13_stage4_fixed_event_value_offpolicy_seed702 --reference noaux --min-rows 20 --min-rmse-improvement 0.05 --min-mae-improvement 0.0 --min-better-rate 0.55 --require-nonzero-target --out-dir runs/m13_stage4_fixed_event_value_calibration_nonzero_seed702 --label m13_stage4_fixed_event_value_calibration_nonzero_seed702 --overwrite`
  - 同口径运行 all-target calibration，输出 `runs/m13_stage4_fixed_event_value_calibration_all_seed702/`。
- 配置：frozen behavior policy 为 no-aux Stage 4 confirm checkpoint；candidates 为 noaux confirm、原 event-risk pilot、fixed-trained-actor event-risk checkpoint；behavior 场景为 default/mission seed1702 与 unseen seed1802。
- 方法：在不改变 behavior policy 的情况下，比较三个 checkpoint 对同一批 state/reward-to-go target 的 value 预测；随后用 calibration slice gate 检查 fixed_event 是否只在局部非零 return target 上改善。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- Seed：behavior/eval seeds 1702/1802；checkpoint train seed 702。
- 持续时间：未记录。
- 关键指标：
  - Overall value error：noaux MAE/RMSE 0.603/0.626，event 0.396/0.403，fixed_event 0.806/0.874；correlation 与 explained variance 均接近 0 或为负。
  - Scenario MAE default/mission/unseen：noaux 0.676/0.676/0.458；event 0.365/0.365/0.458；fixed_event 0.955/0.956/0.506。
  - Strict nonzero calibration：`fixed_event` 在 unseen `return_target_bucket=target_neg_lt_1` slice 通过，90 rows，target mean -0.910，MAE 0.0557 vs noaux 0.2353，RMSE 0.0637 vs noaux 0.2393，better rate 1.0。
  - All-target calibration：36 candidates，主要来自 event checkpoint 的 zero-return slices；这些不满足 strict nonzero risk gate。
- 产物：
  - `runs/m13_stage4_fixed_event_value_offpolicy_seed702/`
  - `runs/m13_stage4_fixed_event_value_calibration_nonzero_seed702/`
  - `runs/m13_stage4_fixed_event_value_calibration_all_seed702/`
- 已更新文档：experiment records、results summary、decision log、task board、roadmap、ablation plan、M13 material passport、module specs、testing plan。
- 备注：fixed_event 的窄 nonzero slice 说明 fixed-trained actor event-risk critic 可能在 unseen 负 target 区间有 calibration signal；但它整体/default/mission 误差更差，且部署 actor 被固定后 return 没有任何提升。因此这不是 Stage 4 Go，只能作为下一轮 balanced/off-policy event target 或 direct value objective 的诊断线索。
- 下一步：不要进入 Stage 5/6；如继续 critic objective 分支，应只做小预算 balanced/off-policy event target、slice-aware value objective 或跨 checkpoint positive source 诊断，并要求整体 value 不退化、return/safety 不退化。

## 2026-05-30 08:25 Asia/Shanghai - m13-stage4-critic-aux-event-risk-fixed-trained-actor-seed702

- 类型：code/training/evaluation/debug/ablation
- 状态：已完成；fixed-trained-actor isolation 小门通过，但不是 critic/value performance Go；Stage 4 继续 validation，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode event_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --init-checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --record-intents --run-id m13_stage4_critic_aux_event_risk_fixed_trained_actor_seed702 --overwrite`
  - 同 checkpoint 评估 default seed1702、mission seed1702、unseen seed1802；并运行 actor/critic drift audit 与 policy-gap audit。
- 配置：actor graph `dynamic`，critic graph `hetero_entity_v2`；event-risk aux coef 0.1；`graph_policy_loss_coef=0.0`；`--init-checkpoint` 从 no-aux Stage 4 confirm checkpoint warm-start 已训练 actor。
- 方法：把 D109 的“初始化 actor frozen-policy”改成“固定已训练 no-aux actor”，隔离 event-risk critic aux / value update 是否在不移动 actor surface 时仍损害 deployed policy。
- 场景：default_eval seed1702、mission_preference_shift seed1702、unseen_seed_eval seed1802。
- Seed：train seed 702；eval seeds 1702/1802。
- 持续时间：未记录。
- 关键指标：
  - Init checkpoint：`init_checkpoint_policy_tensors_loaded=51/51`，skipped 0。
  - Training latest：`weighted_graph_policy_loss=0.0`；event aux loss 0.2014；event target active rate negative/penalty/traffic 为 0.500/0.100/0.225；train intent entropy 1.7784。
  - Eval：default/mission/unseen return 为 0.0/0.0/-2.5；safety/invalid/mediator/critical block 全 0；traffic-control rate 0.2；selected intent entropy 为 1.373/1.373/1.332。
  - Drift：noaux vs fixed_event 的 actor_heads/shared_actor_encoder relative delta 为 0.0/0.0；critic_graph_encoder/critic_head relative delta 为 0.0122/0.0393。
  - Policy-gap：fixed_event 相比 noaux 的 return delta 为 0；intent/action-type changed rate default 0.026、mission 0.026、unseen 0.000；原 event pilot 相比 noaux 仍为 intent changed 1.0、action-type changed 0.842-0.889。
- 产物：
  - `runs/m13_stage4_critic_aux_event_risk_fixed_trained_actor_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_fixed_trained_actor_default_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_fixed_trained_actor_mission_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_fixed_trained_actor_unseen_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_fixed_trained_actor_drift_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_fixed_trained_actor_gap_default_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_fixed_trained_actor_gap_mission_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_fixed_trained_actor_gap_unseen_seed702/`
- 已更新文档：experiment records、results summary、decision log、task board、roadmap、ablation plan、M13 material passport、module specs、testing plan。
- 备注：该结果证明 event-risk aux 本身在 actor 固定时不破坏部署策略；D108 的 -55/-55/-45 退化来自 actor policy update 对 role/intent surface 的旋转。但 fixed actor 只复现 no-aux 行为，没有证明 critic/value 有新增收益。
- 下一步：不要进入 Stage 5/6，也不要继续扩大 simple/event aux variants。若继续 Stage 4 critic 分支，应做真正的 value-objective/off-policy/balanced event target 诊断，或寻找跨 checkpoint positive source。

## 2026-05-30 08:09 Asia/Shanghai - m13-stage4-critic-aux-event-risk-policy-gap-seed702

- 类型：training/evaluation/debug/ablation
- 状态：已完成；actor-surface 隔离小门通过，但不是 performance Go；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_gap.py --baseline noaux=runs/m13_hetero_v2_advnorm_vcoef01_confirm20_<scenario>_seed702 --candidate returnrisk=... --candidate temporal=... --candidate event=... --out-dir runs/m13_stage4_critic_aux_policy_gap_<scenario>_seed702 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode event_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --record-intents --run-id m13_stage4_critic_aux_event_risk_frozen_policy_pilot_seed702 --overwrite`
  - 同 frozen-policy checkpoint 评估 default seed1702、mission seed1702、unseen seed1802；并运行 actor/critic drift audit 与 frozen-policy policy-gap audit。
- 配置：actor graph `dynamic`，critic graph `hetero_entity_v2`；event-risk frozen-policy run 使用 `graph_policy_loss_coef=0.0`，保留 value/critic aux update，冻结从初始化开始的 actor policy surface。
- 方法：先用 policy-gap 对齐 no-aux、return-risk、temporal-return 和 event-risk 的 `(episode, step, agent)` 行，确认性能退化是否来自特定 target 语义；再用 `graph_policy_loss_coef=0.0` 隔离 actor-path drift。
- 场景：policy-gap default/mission/unseen；frozen-policy eval default_eval seed1702、mission_preference_shift seed1702、unseen_seed_eval seed1802。
- Seed：train seed 702；eval seeds 1702/1802。
- 持续时间：未记录。
- 关键指标：
  - Policy-gap：aux variants 相比 no-aux 的 `intent_changed_rate=1.0`；action-type changed rate default 0.858-0.863、mission 0.889、unseen 0.842；target changed rate default 0.658-0.663、mission 0.689、unseen 0.642。
  - 主要坏替换：`Monitor->Sleep`、`AllowTrafficZone->Remove`、`Monitor->AllowTrafficZone`、`DeployDecoy->Sleep` 各约 38/190；说明失败是 broad role/intent rotation，不是单个 event-risk target 独有。
  - Frozen-policy training：latest event aux loss 0.2335；latest event target active rate negative/penalty/traffic 为 0.375/0.100/0.250；`weighted_graph_policy_loss=0.0`。
  - Frozen-policy eval：default/mission/unseen return 为 -30.0/-2.5/-42.5；safety/invalid/mediator/critical block 全 0；selected intent entropy 为 1.708/1.727/1.711。
  - Drift：initial vs frozen-policy actor_heads/shared_actor_encoder rel delta 0.0/0.0；critic_graph_encoder/critic_head rel delta 0.0139/0.0417。原 event pilot initial vs event actor_heads/shared_actor_encoder rel delta 为 0.0121/0.0097。
  - Caveat：frozen-policy run 冻结的是初始化 actor，不是 no-aux trained actor，因此不能用其 return 与 no-aux confirm 做性能胜负；它只证明开关能把 actor surface 置零漂移。
- 产物：
  - `runs/m13_stage4_critic_aux_policy_gap_default_seed702/`
  - `runs/m13_stage4_critic_aux_policy_gap_mission_seed702/`
  - `runs/m13_stage4_critic_aux_policy_gap_unseen_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_frozen_policy_pilot_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_frozen_policy_default_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_frozen_policy_mission_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_frozen_policy_unseen_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_frozen_policy_drift_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_frozen_policy_gap_default_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_frozen_policy_gap_mission_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_frozen_policy_gap_unseen_seed702/`
- 已更新文档：experiment records、decision log、task board、roadmap、results summary、ablation plan、M13 material passport。
- 备注：`event_risk`、`temporal_return_risk` 和 `return_risk` 的退化模式高度同构，重点从“换 target”转为“训练更新如何旋转 actor role/intent surface”。但 frozen-policy 从初始化开始冻结 actor，只是 provenance 工具，不是替代 no-aux 的候选。
- 下一步：不要继续扩大 simple/event aux target variants 或把 frozen-policy run 当 Go。若继续 Stage 4，应设计更直接的 value objective / off-policy balanced event target，或检查“固定已训练 actor + critic-only update”的真正 isolation 口径；Stage 5/6 继续 Hold/No-Go。

## 2026-05-30 07:56 Asia/Shanghai - m13-stage4-critic-aux-event-risk-pilot-seed702

- 类型：training/evaluation/debug/ablation
- 状态：已完成；frozen 小门干净，但 10-update pilot performance No-Go；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_stage4_critic_aux_event_risk_target_stats_smoke_seed702/checkpoint.pt --episodes 1 --episode-steps 5 --seed 1802 --out-dir runs --run-id m13_stage4_critic_aux_event_risk_smoke_eval_seed702 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode checkpoint --record-intents --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_actor_critic_drift.py --checkpoint eventrisk=runs/m13_stage4_critic_aux_event_risk_target_stats_smoke_seed702/checkpoint.pt --compare-to-initial --out-dir runs/m13_stage4_critic_aux_event_risk_drift_smoke_seed702_v2`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode event_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_stage4_critic_aux_event_risk_pilot_seed702 --overwrite`
  - 同 checkpoint 评估 default seed1702、mission seed1702、unseen seed1802；每个 2 episodes x 20 steps；并运行 pilot actor/critic drift audit。
- 配置：actor graph `dynamic`，critic graph `hetero_entity_v2`；pilot 使用正常 `graph_policy_loss_coef=1.0`、`graph_value_loss_coef=0.1`、`graph_advantage_mode=normalized`、`critic_risk_aux_coef=0.1`。
- 方法：先验证 1-update frozen checkpoint 的 deployed actor 是否干净，再按 Stage 4 seed702 10-update pilot 口径检查 event-conditioned aux target 是否改善 return / safety / intent。
- 场景：frozen smoke unseen seed1802；pilot eval default_eval seed1702、mission_preference_shift seed1702、unseen_seed_eval seed1802。
- Seed：train seed 702；eval seeds 1702/1802。
- 持续时间：未记录。
- 关键指标：
  - Frozen eval：return 0.0；invalid、mediator、mission-critical、traffic conflict、preference/authority violation 均为 0；traffic-control rate 0.2；intent entropy 1.609。
  - Frozen drift：actor_heads/shared_actor_encoder rel delta 0.0/0.0；critic_graph_encoder rel delta 0.001876；critic_head rel delta 0.00637。
  - 10-update training：latest aux loss 0.2322；latest event target active rate negative/penalty/traffic 为 0.25/0.10/0.25；pilot drift actor_heads/shared_actor_encoder rel delta 0.0121/0.0097。
  - Pilot eval：default/mission/unseen return 为 -55.0/-55.0/-45.0；safety/invalid/mediator/critical block 全 0；traffic-control rate 0.2；selected intent entropy 1.323/1.304/1.323；collapse count 4/4/4。
- 产物：
  - `runs/m13_stage4_critic_aux_event_risk_smoke_eval_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_drift_smoke_seed702_v2/`
  - `runs/m13_stage4_critic_aux_event_risk_pilot_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_default_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_mission_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_unseen_seed702/`
  - `runs/m13_stage4_critic_aux_event_risk_drift_pilot_seed702/`
- 已更新文档：experiment records、decision log、task board、roadmap、results summary、ablation plan、metrics、M13 material passport、module specs、testing plan、interface notes。
- 备注：`event_risk` target distribution 比 simple aux targets 更健康，但 performance 与 temporal-return pilot 一样明显 No-Go。该结果不改变 actor、mediator、relation router 或 Stage 6 action head。
- 下一步：不要继续扩大 simple/event aux target variants 或扫 aux coef/scale。Stage 4 若继续，应转向更直接的 critic objective 诊断、off-policy/balanced event target，或跨 checkpoint outcome/source evidence；Stage 5/6 继续 Hold/No-Go。

## 2026-05-30 07:47 Asia/Shanghai - m13-stage4-critic-aux-event-risk-target-smoke-seed702

- 类型：code/test/training/debug/metrics
- 状态：已完成；event-conditioned critic aux target distribution 小门通过；仍不是 performance Go；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py src/cage4_eahmarl/training/rollout.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 1 --rollout-steps 4 --episode-steps 10 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode event_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --record-intents --run-id m13_stage4_critic_aux_event_risk_target_stats_smoke_seed702 --overwrite`
- 配置：actor graph `dynamic`，critic graph `hetero_entity_v2`，`graph_policy_loss_coef=0.0`，只保留 critic/value/aux update；`critic_risk_aux_target_mode=event_risk`。
- 方法：在 rollout transition 中保存 selected action metadata，并把 critic aux target 改为 `[negative_reward_event, selected_penalty_event, traffic_action_event]`。
- 场景：seed702 training smoke，1 update x 4 rollout steps x 10 episode steps。
- Seed：702。
- 持续时间：未记录。
- 关键指标：py_compile 通过；`tests/test_models.py` 为 34 passed。Smoke 写出 `critic_risk_aux_target_count=20`；negative reward event mean/active rate 0.75/0.75；selected penalty event mean/active rate 0.15/0.15；traffic action event mean/active rate 0.35/0.35；`critic_risk_aux_loss=0.2561`。该 target 比 simple aux target family 的全 active 或近全 active 分布更有区分度。
- 产物：
  - `scripts/train.py`
  - `src/cage4_eahmarl/training/rollout.py`
  - `tests/test_models.py`
  - `runs/m13_stage4_critic_aux_event_risk_target_stats_smoke_seed702/`
- 已更新文档：experiment records、decision log、task board、roadmap、results summary、ablation plan、metrics、M13 material passport、module specs、testing plan、interface notes。
- 备注：本次只验证 target construction、metrics logging 和训练 smoke；尚未完成 frozen eval/drift，也没有 10-update performance pilot。它不改变 actor、mediator、relation router 或 Stage 6 action head。
- 下一步：先跑 frozen eval/drift；若 actor path 仍干净且 safety 为 0，再做小预算 10-update pilot。不得直接把 `event_risk` 当作 Stage 5 learned gate 或 Stage 6 actor evidence。

## 2026-05-30 07:31 Asia/Shanghai - m13-stage4-critic-aux-target-distribution-audit-seed702

- 类型：training/debug/metrics/ablation
- 状态：已完成；simple critic aux target distribution audit No-Go；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 1 --rollout-steps 4 --episode-steps 10 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode metadata --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --record-intents --run-id m13_stage4_critic_aux_target_stats_metadata_smoke_seed702 --overwrite`
  - 同口径运行 `--critic-risk-aux-target-mode return_risk`，run id `m13_stage4_critic_aux_target_stats_return_risk_smoke_seed702`。
  - 同口径运行 `--critic-risk-aux-target-mode metadata_return_risk`，run id `m13_stage4_critic_aux_target_stats_metadata_return_risk_smoke_seed702`。
  - 对比既有 `m13_stage4_critic_aux_target_stats_smoke_seed702` 的 `temporal_return_risk` metrics。
- 配置：actor graph `dynamic`，critic graph `hetero_entity_v2`，`graph_policy_loss_coef=0.0`，只保留 critic/value/aux update；每个 mode 均为 1 update x 4 rollout steps。
- 方法：读取各 run 的 `metrics.csv`，比较 `critic_risk_aux_target_count`、每维 mean/std/active-rate 与 aux loss。
- 场景：seed702 training smoke。
- Seed：702。
- 持续时间：未记录。
- 关键指标：
  - `metadata`：loss 0.0450；mission/traffic/responsibility active rate 全 1.0，mean 0.590/0.296/0.590。
  - `return_risk`：loss 0.0958；return risk active 1.0、mean 0.505；immediate active 0.75、mean 0.0325；traffic metadata active 1.0。
  - `metadata_return_risk`：loss 0.0377；mission/traffic/return active rate 全 1.0。
  - `temporal_return_risk`：loss 0.2134；future/immediate/nonzero active 0.95/0.75/1.0；nonzero flag std 0。
- 产物：
  - `runs/m13_stage4_critic_aux_target_stats_metadata_smoke_seed702/`
  - `runs/m13_stage4_critic_aux_target_stats_return_risk_smoke_seed702/`
  - `runs/m13_stage4_critic_aux_target_stats_metadata_return_risk_smoke_seed702/`
  - `runs/m13_stage4_critic_aux_target_stats_smoke_seed702/`
- 已更新文档：experiment records、decision log、task board、roadmap、results summary、ablation plan、metrics、M13 material passport、testing plan、interface notes。
- 备注：该审计只比较 target distribution，不作为 performance 评估；它不改变训练逻辑、actor、mediator 或 Stage 6 action head。
- 下一步：不要继续扩大这些 simple aux target variants。若继续 critic aux/objective 分支，应先设计更有区分度的 event-conditioned target，或转向跨 checkpoint positive source / policy-conditioned outcome label。

## 2026-05-30 07:31 Asia/Shanghai - m13-stage4-critic-aux-target-stats-smoke-seed702

- 类型：code/test/training/debug/metrics
- 状态：已完成；critic aux target distribution logging 已接通；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 1 --rollout-steps 4 --episode-steps 10 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode temporal_return_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --record-intents --run-id m13_stage4_critic_aux_target_stats_smoke_seed702 --overwrite`
- 配置：actor graph `dynamic`，critic graph `hetero_entity_v2`，actor-side policy loss frozen；`critic_risk_aux_target_mode=temporal_return_risk`。
- 方法：在 Graph-HMARL training update 中记录 `critic_risk_aux_target_count`，以及每个 aux target 维度的 mean、std 和 active rate；维度名由 target mode 映射为 mission/traffic/responsibility、return/immediate/traffic，或 future/immediate/nonzero。
- 场景：seed702 训练 smoke，1 update x 4 rollout steps x 10 episode steps。
- Seed：702。
- 持续时间：未记录。
- 关键指标：py_compile 通过；`tests/test_models.py` 为 34 passed。Smoke 产生 `critic_risk_aux_target_count=20`；`future_return_risk_mean=0.4722`、`future_return_risk_active_rate=0.95`；`immediate_risk_mean=0.0325`、`immediate_risk_active_rate=0.75`；`nonzero_return_flag_mean=1.0`、`nonzero_return_flag_active_rate=1.0`；`critic_risk_aux_loss=0.2134`。该分布说明短 rollout 中 temporal target 的 nonzero flag 完全为正类，不能单独提供精细 nonzero-risk 区分。
- 产物：
  - `scripts/train.py`
  - `tests/test_models.py`
  - `runs/m13_stage4_critic_aux_target_stats_smoke_seed702/`
- 已更新文档：experiment records、decision log、task board、results summary、module specs、testing plan、metrics、M13 material passport、interface notes。
- 备注：本次只新增 metrics/logging，不改变 loss、action selection、critic target 数值、actor、mediator 或 Stage 6 action head。
- 下一步：若继续 critic aux 分支，先用 target distribution 判断 label 是否有信息量；不要在 nonzero flag 全正类的短 rollout 上继续扫简单 aux target 变体。

## 2026-05-30 07:21 Asia/Shanghai - m13-stage4-critic-aux-temporal-return-risk-seed702

- 类型：code/test/training/evaluation/debug/ablation
- 状态：已完成；temporal/nonzero-return auxiliary target 工具链可用，但 10-update pilot No-Go；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 2 --rollout-steps 4 --episode-steps 10 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode temporal_return_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --record-intents --run-id m13_stage4_critic_aux_temporal_return_risk_smoke_seed702 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode temporal_return_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_stage4_critic_aux_temporal_return_risk_pilot_seed702 --overwrite`
  - 同 checkpoint 评估 default seed1702、mission seed1702、unseen seed1802；每个 2 episodes x 20 steps；并运行 smoke/pilot actor-critic drift audit。
- 配置：新增 `critic_risk_aux_target_mode=temporal_return_risk`；target 为 `[future_return_risk, immediate_reward_risk, nonzero_negative_return_flag]`，其中 `future_return_risk=clip(-(reward_to_go-reward)/scale,0,1)`，`immediate_reward_risk=clip(-reward/scale,0,1)`，`return_scale=100`。
- 方法：先用 frozen actor smoke 检查 target mode 不移动 actor path，再用 10-update seed702 pilot 检查 temporal/nonzero risk decomposition 是否比简单 return-risk target 更适合作为 critic-side reset。
- 场景：seed702 train；smoke unseen seed1802；pilot default_eval seed1702、mission_preference_shift seed1702、unseen_seed_eval seed1802。
- Seed：train seed 702；eval seeds 1702/1802。
- 持续时间：未记录。
- 关键指标：py_compile 通过，`tests/test_models.py` 为 32 passed。2-update frozen smoke eval return 0.0、invalid/mission-critical/traffic/preference/authority safety rates 全 0；drift audit 显示 actor_heads/shared_actor_encoder drift 0，critic_graph_encoder rel drift 0.00372，critic_head rel drift 0.01188。10-update pilot eval default/mission/unseen return 为 -55.0/-55.0/-45.0；safety/invalid/mediator/critical block 全 0，traffic-control rate 0.2，intent prob entropy 约 1.7757，selected-intent entropy 约 1.30-1.32，collapse count 4。Pilot drift 显示 actor_heads rel drift 0.0121、shared_actor_encoder rel drift 0.0097、critic_graph_encoder rel drift 0.0142、critic_head rel drift 0.0387。
- 产物：
  - `scripts/train.py`
  - `tests/test_models.py`
  - `runs/m13_stage4_critic_aux_temporal_return_risk_smoke_seed702/`
  - `runs/m13_stage4_critic_aux_temporal_return_risk_smoke_eval_seed702/`
  - `runs/m13_stage4_critic_aux_temporal_return_risk_drift_smoke_seed702/`
  - `runs/m13_stage4_critic_aux_temporal_return_risk_pilot_seed702/`
  - `runs/m13_stage4_critic_aux_temporal_return_risk_default_seed702/`
  - `runs/m13_stage4_critic_aux_temporal_return_risk_mission_seed702/`
  - `runs/m13_stage4_critic_aux_temporal_return_risk_unseen_seed702/`
  - `runs/m13_stage4_critic_aux_temporal_return_risk_drift_pilot_seed702/`
- 已更新文档：experiment records、decision log、task board、roadmap、results summary、ablation plan、M13 material passport、module specs、testing plan、metrics、interface notes。
- 备注：该 target mode 只训练 critic auxiliary head；不把 temporal/nonzero risk label 接入 actor、mediator 或 Stage 6 action head。
- 下一步：不要继续简单 reward-to-go/temporal-return aux target sweep；若继续 Stage 4，应转向更强跨 checkpoint positive source、policy-conditioned learned label，或更直接的 critic/value objective diagnostic。

## 2026-05-30 07:31 Asia/Shanghai - m13-stage4-critic-value-calibration-seed702

- 类型：code/test/debug/value-calibration
- 状态：已完成；critic value calibration slice audit 可用，但 strict nonzero-target gate No-Go；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_critic_value_calibration.py`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_critic_value_calibration.py`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_critic_value_calibration.py --input dynamic_behavior=runs/m13_hetero_v2_value_offpolicy_diag_seed702 --input hetero_behavior=runs/m13_hetero_v2_value_offpolicy_diag_hetero_behavior_seed702 --reference dynamic --out-dir runs/m13_stage4_critic_value_calibration_seed702_old_aux --label critic_value_calibration_seed702_old_aux --min-rows 20 --min-rmse-improvement 0.05 --min-mae-improvement 0.0 --min-better-rate 0.55 --require-nonzero-target --overwrite`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_critic_value_calibration.py --input dynamic_behavior=runs/m13_hetero_v2_advnorm_value_diag_dynamic_behavior_seed702 --input hetero_behavior=runs/m13_hetero_v2_advnorm_value_diag_hetero_behavior_seed702 --reference dynamic_norm --out-dir runs/m13_stage4_critic_value_calibration_seed702_advnorm --label critic_value_calibration_seed702_advnorm --min-rows 20 --min-rmse-improvement 0.05 --min-mae-improvement 0.0 --min-better-rate 0.55 --require-nonzero-target --overwrite`
- 配置：group families 包括 overall、behavior、scenario、behavior_scenario、scenario_step、scenario_agent、scenario_target、behavior_scenario_target、agent_target；strict gate 要求 rows>=20、RMSE improvement>=0.05、MAE improvement>=0、candidate better abs-error rate>=0.55，且全部 rows 为 nonzero return target。
- 方法：读取 `value_predictions.jsonl`，展开 candidate prediction error，与 reference candidate 做 per-sample 误差差值，再按 calibration slices 汇总。
- 关键指标：targeted tests `4 passed`；old no-aux/aux logs 展开 4560 rows、255 summary rows、calibration candidates 0；advnorm logs 展开 2280 rows、78 summary rows、calibration candidates 0。Top improvements 主要是 zero-return slices，例如 advnorm 中 agent4 zero target rows 的 RMSE/MAE 改善约 0.47，但因 `--require-nonzero-target` 被拒绝；nonzero-target slices 没有同时满足 RMSE/MAE/better-rate gate。
- 产物：
  - `scripts/analyze_critic_value_calibration.py`
  - `tests/test_critic_value_calibration.py`
  - `runs/m13_stage4_critic_value_calibration_seed702_old_aux/`
  - `runs/m13_stage4_critic_value_calibration_seed702_advnorm/`
- 已更新文档：experiment records、decision log、task board、roadmap、results summary、ablation plan、M13 material passport、module specs、testing plan、metrics。
- 备注：该脚本只做离线 value calibration 审计，不接入训练目标、actor、mediator 或 evaluation selector。
- 下一步：不要把 zero-return calibration 当成 critic Go；若继续 critic 分支，应设计更结构化的 nonzero-risk / temporal-return decomposition，或寻找真实跨 checkpoint positive source。

## 2026-05-30 07:08 Asia/Shanghai - m13-stage4-policy-checkpoint-outcome-labels-seed702

- 类型：code/test/debug/context-audit
- 状态：已完成；policy/checkpoint-conditioned label builder 可用，但现有 seed702 active/top10 source 仍 No-Go；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_checkpoint_outcome_labels.py`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_checkpoint_outcome_labels.py`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_checkpoint_outcome_labels.py --input hetero702_active=runs/m13_stage4_policy_action_candidate_active_source_context_min2helpfulruns_seed702_1804_1808/policy_action_candidate_context_rows.csv --out-dir runs/m13_stage4_policy_checkpoint_outcome_labels_seed702_active_only --label policy_checkpoint_outcome_labels_seed702_active_only --min-rows 2 --min-helpful-rows 1 --max-harmful-rows 0 --min-helpful-policy-labels 1 --min-helpful-run-labels 2 --overwrite`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_checkpoint_outcome_labels.py --input hetero702_active=runs/m13_stage4_policy_action_candidate_active_source_context_min2helpfulruns_seed702_1804_1808/policy_action_candidate_context_rows.csv --input hetero702_top10=runs/m13_stage4_policy_candidate_top10_all_outcome_profile_seed702/policy_candidate_outcome_rows.csv --out-dir runs/m13_stage4_policy_checkpoint_outcome_labels_seed702_active_top10 --label policy_checkpoint_outcome_labels_seed702_active_top10 --min-rows 2 --min-helpful-rows 1 --max-harmful-rows 0 --min-helpful-policy-labels 2 --min-helpful-run-labels 2 --overwrite`
- 配置：profile families 包括 exact transition、action type / intent-action transition、action-role-rank/score、policy margin context 与 relation/entity context；strict gate 要求 helpful、harmful=0、all clean、跨足够 run labels，active+top10 还要求跨两个 policy/source labels。
- 方法：把 existing outcome/context rows 标准化为 `source_policy_label`、`run_label`、transition、outcome label 和 return delta，再输出 policy summary、profile summary 与 `policy_checkpoint_gate_candidate`。
- 关键指标：targeted tests `6 passed`；active-only 280 rows / 34 profiles / gate candidates 0；active+top10 2332 rows / 126 profiles / gate candidates 0。Active source 为 20 helpful / 170 harmful / 90 neutral，top10 source 为 2 helpful / 152 harmful / 1898 neutral。Positive/no-harm profiles 仍是 source-local：top10 exact `DeployDecoy office_network_subnet_server_host_1->DeployDecoy office_network_subnet_user_host_4` 只在 top10 source helpful；active exact `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 只在 active source helpful 且 helpful run label 仍不足。
- 产物：
  - `scripts/analyze_policy_checkpoint_outcome_labels.py`
  - `tests/test_policy_checkpoint_outcome_labels.py`
  - `runs/m13_stage4_policy_checkpoint_outcome_labels_seed702_active_only/`
  - `runs/m13_stage4_policy_checkpoint_outcome_labels_seed702_active_top10/`
- 已更新文档：experiment records、decision log、task board、roadmap、results summary、ablation plan、M13 material passport、module specs、testing plan、metrics。
- 备注：本轮把“policy/checkpoint-conditioned outcome label”从待办变成可复用审计工具；它不接入 `evaluate.py`、mediator、rollout 或 actor head。
- 下一步：不要用 active/top10 的 source-local exact clue 训练 learned gate；若继续 Stage 4 source 分支，需要真实跨 checkpoint positive source，或转向更结构化 value calibration / auxiliary decomposition。

## 2026-05-30 06:39 Asia/Shanghai - m13-stage4-critic-aux-return-risk-pilot-seed702

- 类型：code/test/training/evaluation/debug/ablation
- 状态：已完成；return-risk auxiliary target 工具链可用，但 10-update pilot No-Go；Stage 4 validation 继续，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 2 --rollout-steps 4 --episode-steps 10 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode return_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --record-intents --run-id m13_stage4_critic_aux_return_risk_smoke_seed702 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_stage4_critic_aux_return_risk_smoke_seed702/checkpoint.pt --episodes 1 --episode-steps 5 --seed 1802 --out-dir runs --run-id m13_stage4_critic_aux_return_risk_smoke_eval_seed702 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode checkpoint --record-intents --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_actor_critic_drift.py --checkpoint returnrisk=runs/m13_stage4_critic_aux_return_risk_smoke_seed702/checkpoint.pt --compare-to-initial --out-dir runs/m13_stage4_critic_aux_return_risk_drift_smoke_seed702`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --critic-risk-aux-coef 0.1 --critic-risk-aux-target-mode return_risk --critic-risk-aux-return-scale 100 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_stage4_critic_aux_return_risk_pilot_seed702 --overwrite`
  - 同 checkpoint 评估 default seed1701、mission seed1701、unseen seed1801；每个 2 episodes x 20 steps。
- 配置：新增 `critic_risk_aux_target_mode=return_risk`；aux target 为 `[return_risk, immediate_risk, metadata_traffic_risk]`，`return_scale=100`；10-update pilot 使用 Stage 4 `graph_advantage_mode=normalized` 与 `graph_value_loss_coef=0.1`。
- 方法：先做 frozen actor smoke 验证新 aux target 只会更新 critic path；再用非冻结 10-update seed702 pilot 检查 return-risk target 是否比原 metadata aux 更适合作为 critic-side reset。
- 场景：seed702 train；default_eval seed1701、mission_preference_shift seed1701、unseen_seed_eval seed1801。
- Seed：train seed 702；eval seeds 1701/1801。
- 持续时间：未记录。
- 关键指标：py_compile 通过，`tests/test_models.py` 为 32 passed。2-update frozen smoke 的 `critic_risk_aux_loss` 为 0.096/0.130，eval return 0.0、safety 0；drift audit 显示 actor_heads/shared_actor_encoder drift 0，critic_graph_encoder rel drift 0.00372，critic_head rel drift 0.0108。10-update pilot 的 aux loss 非零（约 0.099-0.179），但 eval default/mission/unseen return 为 -2.5/-2.5/-30.0；safety/invalid/mediator/critical block 全 0，traffic-control rate 0.2，selected intent entropy 约 1.30-1.32、collapse count 4。
- 产物：
  - `runs/m13_stage4_critic_aux_return_risk_smoke_seed702/`
  - `runs/m13_stage4_critic_aux_return_risk_smoke_eval_seed702/`
  - `runs/m13_stage4_critic_aux_return_risk_drift_smoke_seed702/`
  - `runs/m13_stage4_critic_aux_return_risk_pilot_seed702/`
  - `runs/m13_stage4_critic_aux_return_risk_default_seed702/`
  - `runs/m13_stage4_critic_aux_return_risk_mission_seed702/`
  - `runs/m13_stage4_critic_aux_return_risk_unseen_seed702/`
- 已更新文档：`experiment_records.md`、`decision_log.md`、`task_board.md`、`roadmap.md`、`results_summary.md`、`ablation_plan.md`、`m13_hetero_graph_v2_material_passport.md`、`metrics.md`、`module_specs.md`、`testing_plan.md`。
- 备注：该开关默认 `metadata`，不改变历史训练口径。`return_risk` 是 Stage 4 critic-side 诊断，不接入 actor head。
- 下一步：不要继续把 return-risk aux 直接扩大到 Stage 5/6；若继续 critic 分支，应改成更结构化的 policy/checkpoint-conditioned outcome target 或 value calibration，而不是简单 reward-to-go 风险。

## 2026-05-30 06:24 Asia/Shanghai - m13-stage4-active-source-combined-runlabel-gate-seed702

- 类型：code/test/evaluation/debug/context-audit
- 状态：已完成；合并 1804-1808 后仍没有可放权 state-conditioned gate；Stage 4 validation 继续，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_action_candidate_context.py`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_action_candidate_context_analysis.py`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_candidate_outcomes.py --input holdout1804=runs/m13_stage4_policy_action_candidate_global_replacements_seed702_holdout1804:runs/m13_stage4_policy_action_candidate_global_single_replay_seed702_holdout1804 --input holdout1805=runs/m13_stage4_policy_action_candidate_global_replacements_seed702_holdout1805:runs/m13_stage4_policy_action_candidate_global_single_replay_seed702_holdout1805 --input holdout1806=runs/m13_stage4_policy_action_candidate_global_replacements_seed702_holdout1806:runs/m13_stage4_policy_action_candidate_global_single_replay_seed702_holdout1806 --input holdout1807=runs/m13_stage4_policy_action_candidate_active_source_replacements_seed702_holdout1807:runs/m13_stage4_policy_action_candidate_active_source_single_replay_seed702_holdout1807 --input holdout1808=runs/m13_stage4_policy_action_candidate_active_source_replacements_seed702_holdout1808:runs/m13_stage4_policy_action_candidate_active_source_single_replay_seed702_holdout1808 --out-dir runs/m13_stage4_policy_action_candidate_active_source_outcome_seed702_1804_1808 --label policy_action_candidate_active_source_1804_1808 --overwrite`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_action_candidate_context.py --outcome-rows runs/m13_stage4_policy_action_candidate_active_source_outcome_seed702_1804_1808/policy_candidate_outcome_rows.csv --baseline holdout1804=runs/m13_stage4_policy_action_candidate_entity_context_holdout1804_seed702 --baseline holdout1805=runs/m13_stage4_policy_action_candidate_entity_context_holdout1805_seed702 --baseline holdout1806=runs/m13_stage4_policy_action_candidate_entity_context_holdout1806_seed702 --baseline holdout1807=runs/m13_stage4_policy_action_candidate_active_source_holdout1807_seed702 --baseline holdout1808=runs/m13_stage4_policy_action_candidate_active_source_holdout1808_seed702 --out-dir runs/m13_stage4_policy_action_candidate_active_source_context_min2helpfulruns_seed702_1804_1808 --label policy_action_candidate_active_source_context_min2helpfulruns_1804_1808 --profile-search-max-fields 4 --profile-search-min-rows 3 --profile-search-min-helpful 1 --profile-search-min-run-labels 2 --profile-search-min-helpful-run-labels 2 --overwrite`
- 配置：合并旧 active action-switch holdouts1804/1805/1806 与新采 holdouts1807/1808；context profile search 要求 profile 覆盖至少 2 个 run labels，且 helpful rows 至少来自 2 个 run labels。
- 方法：先给 context analyzer 增加 `helpful_run_label_count/helpful_run_labels` 与 strict helpful-run-label gate，再合并 5 个 holdout 的 outcome rows 和 relation/entity context logs，验证 mixed positive 是否能变成跨 holdout clean state gate。
- 场景：seed702 true-unseen holdouts1804/1805/1806/1807/1808。
- Seed：train seed 702；eval seeds 1804-1808。
- 持续时间：未记录。
- 关键指标：py_compile 通过，targeted tests `7 passed`。合并 outcome 280/280 clean、fallback 0；helpful / harmful / neutral 为 20 / 170 / 90，mean delta -3.25。`Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0` 为 105 rows、18 helpful、38 harmful、49 neutral，helpful 来自 holdouts1805/1808 但仍 mixed；`Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 为 10 rows、2 helpful、0 harmful、8 neutral，但 helpful 只来自 holdout1805；`Restore` 为 131/131 harmful，`Remove` 为 23/23 neutral。Context analyzer 280/280 join、relation_context_active_rows 280，profile search 191,447 rows、`state_conditioned_gate_candidate=0`；56,549 个 profiles 有 2 个 helpful run labels，但其中 clean/no-harmful profiles 为 0，6,641 profiles 因 helpful run labels 不足被拒绝。
- 产物：
  - `runs/m13_stage4_policy_action_candidate_active_source_outcome_seed702_1804_1808/`
  - `runs/m13_stage4_policy_action_candidate_active_source_context_min2helpfulruns_seed702_1804_1808/`
- 已更新文档：`experiment_records.md`、`decision_log.md`、`task_board.md`、`roadmap.md`、`results_summary.md`、`ablation_plan.md`、`m13_hetero_graph_v2_material_passport.md`、`metrics.md`、`module_specs.md`、`testing_plan.md`。
- 备注：这是 offline/context audit，不接入 `evaluate.py` selector、mediator、rollout 或 actor head。
- 下一步：停止继续把 active action-switch exact/profile clue 扩大成 hard gate；优先转向 policy/checkpoint-conditioned outcome labels 或 critic objective/auxiliary target 重设。

## 2026-05-30 06:13 Asia/Shanghai - m13-stage4-active-source-collection-1807-1808-seed702

- 类型：evaluation/debug/source-collection
- 状态：已完成；新采 source 出现 positive rows，但仍是 mixed profile，不能放权；Stage 4 validation 继续，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1807 --out-dir runs --run-id m13_stage4_policy_action_candidate_active_source_holdout1807_seed702 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --record-intents --action-selection-topk 10 --relation-intent-gate-coef 0.0 --relation-intent-gate-trigger-mode metadata --relation-intent-gate-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --overwrite`
  - 同口径运行 seed `1808`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/build_policy_candidate_replacements.py --baseline holdout1807=runs/m13_stage4_policy_action_candidate_active_source_holdout1807_seed702 --out-dir runs/m13_stage4_policy_action_candidate_active_source_replacements_seed702_holdout1807 --label policy_action_candidate_active_source_1807 --top-actions-field candidate_top_actions --action-types Analyse DeployDecoy Restore Remove --baseline-action-types Monitor Stabilize Sleep --candidate-rank-max 10 --max-candidates-per-slot 1 --max-rows-per-run 80 --allow-action-type-change --include-no-target-baseline --overwrite`
  - 同口径运行 holdout1808 replacements
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_single_intervention.py --baseline runs/m13_stage4_policy_action_candidate_active_source_holdout1807_seed702 --replacement-rows runs/m13_stage4_policy_action_candidate_active_source_replacements_seed702_holdout1807/policy_candidate_replacement_rows.csv --out-dir runs/m13_stage4_policy_action_candidate_active_source_single_replay_seed702_holdout1807 --seed 1807 --episode-steps 20 --eval-scenario unseen_seed_eval --label policy_action_candidate_active_source_1807 --overwrite`
  - 同口径运行 holdout1808 single replay
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_candidate_outcomes.py --input holdout1807=runs/m13_stage4_policy_action_candidate_active_source_replacements_seed702_holdout1807:runs/m13_stage4_policy_action_candidate_active_source_single_replay_seed702_holdout1807 --input holdout1808=runs/m13_stage4_policy_action_candidate_active_source_replacements_seed702_holdout1808:runs/m13_stage4_policy_action_candidate_active_source_single_replay_seed702_holdout1808 --out-dir runs/m13_stage4_policy_action_candidate_active_source_outcome_seed702_1807_1808 --label policy_action_candidate_active_source_1807_1808 --overwrite`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_action_candidate_context.py --outcome-rows runs/m13_stage4_policy_action_candidate_active_source_outcome_seed702_1807_1808/policy_candidate_outcome_rows.csv --baseline holdout1807=runs/m13_stage4_policy_action_candidate_active_source_holdout1807_seed702 --baseline holdout1808=runs/m13_stage4_policy_action_candidate_active_source_holdout1808_seed702 --out-dir runs/m13_stage4_policy_action_candidate_active_source_context_seed702_1807_1808 --label policy_action_candidate_active_source_context_1807_1808 --profile-search-max-fields 4 --profile-search-min-rows 3 --profile-search-min-helpful 1 --profile-search-min-run-labels 2 --overwrite`
- 配置：每个新 holdout 4 episodes x 20 steps；candidate source 为 `candidate_top_actions`；baseline action types `Monitor/Stabilize/Sleep`；candidate action types `Analyse/DeployDecoy/Restore/Remove`；每 slot 1 个候选，每 run 80 rows。
- 方法：主动扩大 seed702 source collection 到新 true-unseen seeds1807/1808，使用 single-intervention replay 给 action-switch candidates 打 label，再用 relation/entity context analyzer 搜索可放权 profile。
- 场景：seed702 true-unseen holdouts1807/1808。
- Seed：train seed 702；eval seeds 1807/1808。
- 持续时间：未记录。
- 关键指标：baseline returns 为 1807: -11.25、1808: -23.75，safety/invalid/mediator 指标全 0。每 run 候选 168 slots、selected 80 replacements。Single-intervention：1807 为 0 helpful / 50 harmful / 30 neutral，mean delta -4.5625；1808 为 8 helpful / 45 harmful / 27 neutral，mean delta -1.4375；合并为 8 helpful / 95 harmful / 57 neutral，mean delta -3.0。唯一 helpful transition 是 `Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0`，但合并后该 transition 为 60 rows、8 helpful、21 harmful、31 neutral。Context profile search 输出 159,870 profiles，`state_conditioned_gate_candidate=0`，clean helpful profiles 0。
- 产物：
  - `runs/m13_stage4_policy_action_candidate_active_source_holdout1807_seed702/`
  - `runs/m13_stage4_policy_action_candidate_active_source_holdout1808_seed702/`
  - `runs/m13_stage4_policy_action_candidate_active_source_replacements_seed702_holdout1807/`
  - `runs/m13_stage4_policy_action_candidate_active_source_replacements_seed702_holdout1808/`
  - `runs/m13_stage4_policy_action_candidate_active_source_single_replay_seed702_holdout1807/`
  - `runs/m13_stage4_policy_action_candidate_active_source_single_replay_seed702_holdout1808/`
  - `runs/m13_stage4_policy_action_candidate_active_source_outcome_seed702_1807_1808/`
  - `runs/m13_stage4_policy_action_candidate_active_source_context_seed702_1807_1808/`
- 已更新文档：`experiment_records.md`、`decision_log.md`、`task_board.md`、`roadmap.md`、`m13_hetero_graph_v2_material_passport.md`、`results_summary.md`、`testing_plan.md`。
- 备注：这次是主动 source collection，而不是继续复用 1804/1805/1806。它证明 positive source 不是完全不存在，但新 positive 仍被 harmful rows 污染，不能进入 learned gate 或 actor head。
- 下一步：不要把 `Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0` 作为 gate；下一步应转向 policy/checkpoint-conditioned outcome labels 或 critic objective/auxiliary target reset，或设计更有针对性的 positive-source 采集策略。

## 2026-05-30 06:05 Asia/Shanghai - m13-stage4-entity-state-holdout-context-audit-seed702

- 类型：evaluation/debug/context-audit
- 状态：已完成；entity-state holdout audit 未找到可放权 gate；Stage 4 validation 继续，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1804 --out-dir runs --run-id m13_stage4_policy_action_candidate_entity_context_holdout1804_seed702 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --record-intents --action-selection-topk 10 --relation-intent-gate-coef 0.0 --relation-intent-gate-trigger-mode metadata --relation-intent-gate-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --overwrite`
  - 同口径运行 eval seeds `1805` 与 `1806`，run id 分别为 `m13_stage4_policy_action_candidate_entity_context_holdout1805_seed702`、`m13_stage4_policy_action_candidate_entity_context_holdout1806_seed702`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_action_candidate_context.py --outcome-rows runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdouts/policy_candidate_outcome_rows.csv --baseline holdout1804=runs/m13_stage4_policy_action_candidate_entity_context_holdout1804_seed702 --baseline holdout1805=runs/m13_stage4_policy_action_candidate_entity_context_holdout1805_seed702 --baseline holdout1806=runs/m13_stage4_policy_action_candidate_entity_context_holdout1806_seed702 --out-dir runs/m13_stage4_policy_action_candidate_entity_context_seed702_holdouts --label policy_action_candidate_entity_context_seed702 --profile-search-max-fields 4 --profile-search-min-rows 3 --profile-search-min-helpful 1 --profile-search-min-run-labels 2 --overwrite`
- 配置：actor 仍为 `graph_mode=dynamic`；critic/context graph 为 `hetero_entity_v2`；`relation_intent_gate_coef=0.0`；`intent_selection_mode=action_responsibility`；`action_selection_topk=10`；每个 holdout 4 episodes x 20 steps。
- 方法：重跑带 `entity_state_snapshot` 的 context-only baseline；再用 active action-switch 120 行 outcome rows 与新 action logs join，检查 entity phase/responsibility/message/target-responsibility profile 是否能把 helpful 与 harmful 分开。
- 场景：seed702 true-unseen holdouts1804/1805/1806。
- Seed：train seed 702；eval seeds 1804/1805/1806。
- 持续时间：未记录。
- 关键指标：三组新 action logs 各 380 行，合计 1140 行；`entity_state_snapshot` 与 `relation_context_snapshot` 覆盖率均为 1140/1140。eval mean returns 为 1804: -30.0、1805: -16.25、1806: -17.5，safety/invalid/mediator 指标均为 0。context analyzer 120/120 rows join 成功，overall helpful 12、harmful 75、neutral 33、mean delta -3.583；`policy_action_candidate_context_profile_search.csv` 为 182,044 profiles，`state_conditioned_gate_candidate=0`，entity-context profiles 135,072，entity clean candidates 0，entity exact-alias profiles 2,050。
- 产物：
  - `runs/m13_stage4_policy_action_candidate_entity_context_holdout1804_seed702/`
  - `runs/m13_stage4_policy_action_candidate_entity_context_holdout1805_seed702/`
  - `runs/m13_stage4_policy_action_candidate_entity_context_holdout1806_seed702/`
  - `runs/m13_stage4_policy_action_candidate_entity_context_seed702_holdouts/`
- 已更新文档：`experiment_records.md`、`decision_log.md`、`task_board.md`、`roadmap.md`、`m13_hetero_graph_v2_material_passport.md`、`results_summary.md`、`testing_plan.md`。
- 备注：entity-state 标签能审计，但未把 active action-switch positive 扩大成 state-conditioned gate；entity clean rows 仍是 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 的 exact-transition alias。
- 下一步：不要把 entity-state bucket 接入 selector。若继续 Stage 4，应转向主动 positive source collection、policy/checkpoint-conditioned outcome labels，或 critic objective/auxiliary target reset。

## 2026-05-30 05:53 Asia/Shanghai - m13-stage4-entity-state-context-labels-seed702

- 类型：code/test/evaluation/debug/context-audit
- 状态：已完成；entity-state logging/analyzer 链路可用，但仍只是 Stage 4 source/label 诊断；Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/evaluate.py scripts/analyze_policy_action_candidate_context.py`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_evaluate_relation_context_snapshot.py tests/test_policy_action_candidate_context_analysis.py`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 1 --episode-steps 5 --seed 1804 --out-dir runs --run-id m13_stage4_entity_state_logging_smoke_seed702 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --record-intents --action-selection-topk 10 --relation-intent-gate-coef 0.0 --relation-intent-gate-trigger-mode metadata --relation-intent-gate-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --overwrite`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src:/home/waylandlee/research-proposal/cage4-eahmarl /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_action_candidate_context.py --outcome-rows runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdouts/policy_candidate_outcome_rows.csv --baseline holdout1804=runs/m13_stage4_policy_action_candidate_hetero_context_holdout1804_seed702 --baseline holdout1805=runs/m13_stage4_policy_action_candidate_hetero_context_holdout1805_seed702 --baseline holdout1806=runs/m13_stage4_policy_action_candidate_hetero_context_holdout1806_seed702 --out-dir runs/m13_stage4_policy_action_candidate_entity_context_compat_seed702_holdouts --label policy_action_candidate_entity_context_compat_seed702 --profile-search-max-fields 4 --profile-search-min-rows 3 --profile-search-min-helpful 1 --profile-search-min-run-labels 2 --overwrite`
  - `rg -n "^(<<<<<<<|=======|>>>>>>>)" scripts src tests docs`
- 配置：actor 仍为 `graph_mode=dynamic`；`relation_intent_gate_coef=0.0`；`relation_intent_gate_graph_mode=hetero_entity_v2`；logging smoke 为 1 episode x 5 steps；compat analyzer 复用旧 120 行 active action-switch outcome 和非零 Hetero context logs。
- 方法：`scripts/evaluate.py` 新增 `_entity_state_snapshot()`，在 H-MARL/Graph-HMARL action-selection diagnostics 写出 mission phase、preference/original mission phase、responsible subnets、message bits、zone priority、host alerts 与 responsible traffic counts。`scripts/analyze_policy_action_candidate_context.py` 将该 snapshot 展开为 entity phase/responsibility/message/target-responsible buckets，并把 profile-search 的 state-context 判定扩展到 entity-derived fields。
- 场景：seed702 true-unseen logging smoke；seed702 holdouts1804/1805/1806 active action-switch context analyzer 兼容重跑。
- Seed：train seed 702；smoke eval seed 1804；compat audit eval seeds 1804/1805/1806。
- 持续时间：未记录。
- 关键指标：logging smoke 生成 20 行 action log，20/20 行包含 `entity_state_snapshot`；smoke return 0.0，invalid/preference/authority/mission-critical/traffic-conflict 等 safety rate 为 0。compat analyzer 120/120 rows join 成功，relation_context_active_rows 120，overall helpful 12、harmful 75、neutral 33、mean delta -3.583，与前一轮口径一致；旧日志缺少 entity snapshot 时 `candidate_target_responsible_bucket=candidate_responsible_missing`，不会误标为 0。测试为 8 passed，py_compile 通过。
- 产物：
  - `runs/m13_stage4_entity_state_logging_smoke_seed702/`
  - `runs/m13_stage4_policy_action_candidate_entity_context_compat_seed702_holdouts/`
- 已更新文档：`experiment_records.md`、`decision_log.md`、`task_board.md`、`roadmap.md`、`m13_hetero_graph_v2_material_passport.md`、`metrics.md`、`module_specs.md`、`results_summary.md`、`testing_plan.md`。
- 备注：这是接口/标签层小门，不是性能门控。它补上 D096 后“更细 state/phase/responsibility labels”的日志基础，但没有提供新的 clean-positive gate，也没有改变 actor、mediator 或 training rollout。
- 下一步：用新日志重跑新的 true-unseen holdout baselines 后，才检查 entity phase/responsibility 是否能把 active action-switch helpful/harmful 分开；在此之前不进入 learned gate 或 selective actor。

## 2026-05-30 05:33 Asia/Shanghai - m13-stage4-policy-action-candidate-source-run-label-gate-seed702

- 类型：code/test/evaluation/debug/generalization
- 状态：已完成；active action-switch 没有跨 source-holdout positive profile；Stage 4 继续，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_candidate_profile_generalization.py`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_profile_generalization.py`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_candidate_profile_generalization.py --source holdout1804=runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdout1804/policy_candidate_outcome_rows.csv --source holdout1805=runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdout1805/policy_candidate_outcome_rows.csv --target holdout1806=runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdout1806/policy_candidate_outcome_rows.csv --out-dir runs/m13_stage4_policy_action_candidate_global_profile_generalization_min2helpfulruns_seed702_1804_1805_to_1806 --min-helpful-run-labels 2 --overwrite`
  - 同口径运行 `1804+1806 -> 1805` 与 `1805+1806 -> 1804`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_profile_generalization.py tests/test_policy_candidate_profile_transfer.py tests/test_policy_action_candidate_context_analysis.py tests/test_policy_candidate_replacement_builder.py tests/test_policy_candidate_outcome_analysis.py`
- 配置：`min_helpful_run_labels=2`；默认旧行为仍为 1，仅严格 audit 额外要求 source clean-positive profile 的 helpful rows 至少来自两个不同 `run_label`。
- 方法：扩展 `scripts/analyze_policy_candidate_profile_generalization.py`，在 source profile 中记录 `source_helpful_run_label_count/source_helpful_run_labels`，并新增 `source_rejected_insufficient_helpful_run_labels_profiles`，用于区分“一个 source positive、另一个 source silent”和“多个 source 都 positive”。
- 场景：seed702 true-unseen active action-switch holdouts1804/1805/1806；每个 target 40 行 outcome。
- Seed：train seed 702；eval seeds 1804/1805/1806。
- 持续时间：未记录。
- 关键指标：非严格两源审计中 `1804+1805 -> 1806` 选中 3 行但全 neutral；严格 `min_helpful_run_labels=2` 后三组 leave-target 的 6 个 profile families 全部 `source_clean_positive_profiles=0`、`target_selected_rows=0`。`1804+1805 -> 1806` 的 exact/action_role/action_role_rank family 各有 1 个 `source_rejected_insufficient_helpful_run_labels_profiles`，说明原 positive 只来自 holdout1805。
- 产物：
  - `runs/m13_stage4_policy_action_candidate_global_profile_generalization_min2helpfulruns_seed702_1804_1805_to_1806/`
  - `runs/m13_stage4_policy_action_candidate_global_profile_generalization_min2helpfulruns_seed702_1804_1806_to_1805/`
  - `runs/m13_stage4_policy_action_candidate_global_profile_generalization_min2helpfulruns_seed702_1805_1806_to_1804/`
- 已更新文档：`experiment_records.md`、`decision_log.md`、`task_board.md`、`roadmap.md`、`m13_hetero_graph_v2_material_passport.md`、`metrics.md`、`module_specs.md`、`results_summary.md`、`ablation_plan.md`、`testing_plan.md`。
- 备注：该负检验把 active action-switch 的 clean-positive clue 从“跨 holdout clean slice”进一步收紧为“单 source-holdout positive clue”；它不支持 learned gate、runtime selector 或 actor action head。
- 下一步：若继续推进 Stage 4，应新采更稳的 positive source，或改用更强 outcome label / critic objective；不要把当前 exact transition 接进 Stage 5/6。

## 2026-05-30 05:22 Asia/Shanghai - m13-stage4-policy-action-candidate-state-profile-search-seed702

- 类型：code/test/evaluation/debug/context-audit
- 状态：已完成；自动 profile-search 未找到真正 state-conditioned clean gate candidate；Stage 4 validation 继续，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_action_candidate_context.py --outcome-rows runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdouts/policy_candidate_outcome_rows.csv --baseline holdout1804=runs/m13_stage4_policy_action_candidate_hetero_context_holdout1804_seed702 --baseline holdout1805=runs/m13_stage4_policy_action_candidate_hetero_context_holdout1805_seed702 --baseline holdout1806=runs/m13_stage4_policy_action_candidate_hetero_context_holdout1806_seed702 --out-dir runs/m13_stage4_policy_action_candidate_hetero_context_profile_search_seed702_holdouts --label policy_action_candidate_hetero_context_profile_search_seed702 --profile-search-max-fields 4 --profile-search-min-rows 3 --profile-search-min-helpful 1 --profile-search-min-run-labels 2 --overwrite`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_action_candidate_context.py scripts/build_policy_candidate_replacements.py scripts/analyze_policy_candidate_outcomes.py scripts/analyze_policy_candidate_profile_generalization.py`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_action_candidate_context_analysis.py tests/test_policy_candidate_replacement_builder.py tests/test_policy_candidate_outcome_analysis.py tests/test_policy_candidate_profile_generalization.py tests/test_policy_candidate_profile_transfer.py tests/test_relation_single_intervention_audit.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py tests/test_actor_critic_drift_analysis.py tests/test_target_source_candidate_analysis.py tests/test_target_learned_ranker.py tests/test_target_score_calibration.py tests/test_feature_support_replacement_builder.py tests/test_target_ranker_feature_support.py tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_evaluate_target_ranker_selector.py`
  - `rg -n "^(<<<<<<<|=======|>>>>>>>)" docs scripts tests src`
- 配置：profile search 最多组合 4 个字段，最少 3 rows、1 helpful、2 个 run label；真正 state-conditioned gate candidate 必须 clean、helpful、harmful=0、含 relation-context 字段、不含 exact `transition` 字段，并覆盖至少 2 个不同 transition/target，避免把 exact transition 的别名误判为 gate。
- 方法：在非零 Hetero context audit rows 上自动枚举 policy/temporal/target/relation-context 字段组合，输出 `policy_action_candidate_context_profile_search.csv` 与 Markdown audit；将单一 transition 的 relation-context clean profiles 标为 exact alias，而不是 state-conditioned gate。
- 场景：seed702 true-unseen holdouts1804/1805/1806。
- Seed：train seed702；eval seeds 1804、1805、1806。
- 持续时间：未记录。
- 关键指标：context rows 120、relation_context_active_rows 120、helpful 12、harmful 75、neutral 33、mean delta -3.583。Profile search rows 46,972；state-conditioned clean gate candidates 0。Clean-positive evidence 仍只有 exact transition `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`，6 rows、2 helpful、0 harmful、4 neutral、mean +1.667、覆盖 holdout1805/1806。`Monitor->DeployDecoy` broader profiles 含 12 helpful 与 18 harmful，仍为 mixed reject。回归测试 `90 passed in 1.31s`；冲突标记扫描无命中。
- 产物：`scripts/analyze_policy_action_candidate_context.py`、`tests/test_policy_action_candidate_context_analysis.py`、`runs/m13_stage4_policy_action_candidate_hetero_context_profile_search_seed702_holdouts/`
- 已更新文档：`experiment_records.md`、`decision_log.md`、`task_board.md`、`roadmap.md`、`m13_hetero_graph_v2_material_passport.md`、`results_summary.md`、`ablation_plan.md`、`metrics.md`、`module_specs.md`、`testing_plan.md`
- 备注：这轮把“relation context clean positive”进一步区分为“真正 state-conditioned gate”与“exact transition alias”。此前看似干净的 relation-context profiles 实际只覆盖同一个 exact transition，不应被写成 relation-state gate。
- 下一步：不要接 active action-switch gate。若继续 Stage 4，应新采 source 或构造更细的 state/phase/责任标签；更现实的分支是重设 critic objective/auxiliary target，再回到小规模 gate。

## 2026-05-30 05:09 Asia/Shanghai - m13-stage4-policy-action-candidate-hetero-context-labels-seed702

- 类型：code/test/evaluation/debug/context-audit
- 状态：已完成；非零 Hetero relation context baseline 已生成且不改变 actor 行为，但 relation-state/candidate-relation context 仍不能给出可部署 gate；Stage 4 validation 继续，Stage 5 Hold，Stage 6 No-Go。
- 命令：
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1804 --run-id m13_stage4_policy_action_candidate_hetero_context_holdout1804_seed702 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --record-intents --train-seed 702 --eval-seed-group 1804 --action-selection-topk 10 --relation-intent-gate-coef 0.0 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-trigger-mode metadata --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --overwrite`
  - 同口径运行 holdout seeds 1805/1806。
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_action_candidate_context.py --outcome-rows runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdouts/policy_candidate_outcome_rows.csv --baseline holdout1804=runs/m13_stage4_policy_action_candidate_hetero_context_holdout1804_seed702 --baseline holdout1805=runs/m13_stage4_policy_action_candidate_hetero_context_holdout1805_seed702 --baseline holdout1806=runs/m13_stage4_policy_action_candidate_hetero_context_holdout1806_seed702 --out-dir runs/m13_stage4_policy_action_candidate_hetero_context_seed702_holdouts --label policy_action_candidate_hetero_context_seed702 --overwrite`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_action_candidate_context.py scripts/build_policy_candidate_replacements.py scripts/analyze_policy_candidate_outcomes.py scripts/analyze_policy_candidate_profile_generalization.py`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_action_candidate_context_analysis.py tests/test_policy_candidate_replacement_builder.py tests/test_policy_candidate_outcome_analysis.py tests/test_policy_candidate_profile_generalization.py tests/test_policy_candidate_profile_transfer.py tests/test_relation_single_intervention_audit.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py tests/test_actor_critic_drift_analysis.py tests/test_target_source_candidate_analysis.py tests/test_target_learned_ranker.py tests/test_target_score_calibration.py tests/test_feature_support_replacement_builder.py tests/test_target_ranker_feature_support.py tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_evaluate_target_ranker_selector.py`
  - `rg -n "^(<<<<<<<|=======|>>>>>>>)" docs scripts tests src`
- 配置：actor 仍为 `graph_mode=dynamic`；`relation_intent_gate_coef=0.0` 保证不把 relation bias 加入 actor；`relation_intent_gate_graph_mode=hetero_entity_v2` 只用于写出非零 `relation_context_snapshot`；candidate audit 复用 active action-switch outcome rows。
- 方法：先验证 hetero-context baseline 与原 baseline 在 episode return、selected intent/final action 上完全一致，再用新的 context bucket 字段检查 host/subnet/policy/mission/responsibility/traffic relation state 是否能解释 helpful/harmful action-switch rows。
- 场景：seed702 true-unseen holdouts1804/1805/1806。
- Seed：train seed702；eval seeds 1804、1805、1806。
- 持续时间：未记录。
- 关键指标：holdout1804/1805/1806 的 context-only returns 分别保持 `[-55,-40,-25,0]`、`[-40,-25,0,0]`、`[-25,0,0,-45]`，与原 baseline 完全一致；三组 action log 对齐后 selected intent/final action changed rows 均为 0；每行非零 context key 数为 7-14。context audit rows 120、clean rows 120、relation_context_active_rows 120、candidate_in_policy_slate_rate 1.0、candidate_top_policy_action_rate 0.55、helpful 12、harmful 75、neutral 33、mean return delta -3.583。主要 relation-state context slices 仍为 mixed/harmful；candidate relation context 中 `DeployDecoy|restricted_zone_b_subnet|responsible_priority_0_50_to_0_90|traffic_blocked_0` 为 45 rows、helpful 10、harmful 17，不能作为 gate。唯一 clean-positive clue 仍是 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`。
- 产物：`runs/m13_stage4_policy_action_candidate_hetero_context_holdout1804_seed702/`、`runs/m13_stage4_policy_action_candidate_hetero_context_holdout1805_seed702/`、`runs/m13_stage4_policy_action_candidate_hetero_context_holdout1806_seed702/`、`runs/m13_stage4_policy_action_candidate_hetero_context_seed702_holdouts/`、`scripts/analyze_policy_action_candidate_context.py`、`tests/test_policy_action_candidate_context_analysis.py`
- 已更新文档：`experiment_records.md`、`decision_log.md`、`task_board.md`、`roadmap.md`、`m13_hetero_graph_v2_material_passport.md`、`results_summary.md`、`ablation_plan.md`、`metrics.md`、`module_specs.md`、`testing_plan.md`
- 备注：这轮纠正了上一轮 `relation_context_active_rows=0` 的解释边界：旧 baseline 缺 context 不是 Hetero relation No-Go；但真正打开非零 context 后，coarse relation-state bucket 仍无法把 helpful 与 harmful 分开。因此当前负结论更强，不是日志缺失造成的。
- 下一步：不要把 relation-state context、candidate relation context 或 exact transition 直接接入 runtime selector。若继续 Stage 4，应主动采集更强 state-conditioned labels，或重设 critic objective/auxiliary target；Stage 6 selective actor integration 继续禁止。

## 2026-05-30 04:55 Asia/Shanghai - m13-stage4-policy-action-candidate-context-labels-seed702

- 类型：code/test/evaluation/debug/context-audit
- 状态：已完成；context-conditioned label audit 只把 active source 缩小到一个很窄的 cross-holdout clean-positive transition，未形成可部署 gate。Stage 4 继续 source/label validation，Stage 5 Hold，Stage 6 selective actor integration 仍禁止。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_action_candidate_context.py`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_action_candidate_context_analysis.py`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_action_candidate_context.py --outcome-rows runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdouts/policy_candidate_outcome_rows.csv --baseline holdout1804=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed702 --baseline holdout1805=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1805_unseen_seed702 --baseline holdout1806=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_unseen_seed702 --out-dir runs/m13_stage4_policy_action_candidate_context_seed702_holdouts --label policy_action_candidate_context_seed702 --overwrite`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_action_candidate_context.py scripts/build_policy_candidate_replacements.py scripts/analyze_policy_candidate_outcomes.py scripts/analyze_policy_candidate_profile_generalization.py`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_action_candidate_context_analysis.py tests/test_policy_candidate_replacement_builder.py tests/test_policy_candidate_outcome_analysis.py tests/test_policy_candidate_profile_generalization.py tests/test_policy_candidate_profile_transfer.py tests/test_relation_single_intervention_audit.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py tests/test_actor_critic_drift_analysis.py tests/test_target_source_candidate_analysis.py tests/test_target_learned_ranker.py tests/test_target_score_calibration.py tests/test_feature_support_replacement_builder.py tests/test_target_ranker_feature_support.py tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_evaluate_target_ranker_selector.py`
  - `rg -n "^(<<<<<<<|=======|>>>>>>>)" docs scripts tests src`
- 配置：输入 outcome rows 为 `runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdouts/policy_candidate_outcome_rows.csv`；baseline action logs 为 seed702 true-unseen holdout1804/1805/1806；`top_action_field=candidate_top_actions`。
- 方法：对每个 active action-switch outcome row 按 `(run_label, episode, step, agent)` 读取原始 action-selection context，补充 candidate slate rank/score、candidate gap to top、baseline selected action、intent argmax/top1/top2、intent margin/prob gap/entropy bucket、tiebreak reason、target role/subnet、penalized traffic action count 与 relation-context active flag，再按 transition、action type、agent-action-step、intent context、score context 等 profile 分组。
- 场景：seed702 frozen Hetero action_resp012 topk10 ep4 true-unseen holdouts1804/1805/1806。
- Seed：eval seeds 1804, 1805, 1806；train seed 702 checkpoint。
- 持续时间：未记录。
- 关键指标：120/120 outcome rows 成功 join；candidate_in_policy_slate_rate 1.0，candidate_top_policy_action_rate 0.55；overall helpful 12、harmful 75、neutral 33、mean return delta -3.583；invalid action 与 preference violation 最大值 0；traffic-control candidate rows 0；relation_context_active_rows 0。唯一 `cross_holdout_clean_positive_profile` 是 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`，6 rows 中 helpful 2、harmful 0、neutral 4、mean delta +1.667，覆盖 holdout1805/1806；但 `Monitor->DeployDecoy` action type、`operational_zone_b_subnet` subnet、DeployDecoy score/rank context 和 agent-action context 都是 mixed。
- 产物：`scripts/analyze_policy_action_candidate_context.py`，`tests/test_policy_action_candidate_context_analysis.py`，`runs/m13_stage4_policy_action_candidate_context_seed702_holdouts/` 下的 `policy_action_candidate_context_rows.csv`、`policy_action_candidate_context_summary.csv`、`policy_action_candidate_context_clean_positive_rows.csv`、`policy_action_candidate_context_audit.md`。
- 已更新文档：`experiment_records.md`，`decision_log.md`，`task_board.md`，`roadmap.md`，`m13_hetero_graph_v2_material_passport.md`，`results_summary.md`，`ablation_plan.md`，`metrics.md`，`module_specs.md`，`testing_plan.md`。
- 备注：本次 relation-context active rows 为 0，因为这些 baseline runs 仍是 dynamic-actor / policy-candidate logs，不是 Hetero relation gate context。该结果只能作为 policy/checkpoint/action-slate context label，不应被解释为 relation-aware actor 证据。
- 下一步：不要把 active action-switch 接入 learned gate、runtime selector 或 Stage 6 actor action head。若继续 Stage 4，应优先补真正的 state/relation context label、agent responsibility/episode phase 条件，或转向 critic objective / auxiliary target 重设。

## 2026-05-30 04:40 Asia/Shanghai - m13-stage4-policy-action-candidate-global-source-seed702

- 类型：code/test/evaluation/debug/generalization
- 状态：已完成；active action-switch source 小门没有给出可放权证据。虽然 holdout1805 出现 12 个 helpful rows，但整体 harmful-dominated，且正向 profile 不跨 holdout 稳定泛化；Stage 4 validation 继续，Stage 5 Hold，Stage 6 selective actor integration 仍禁止。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/build_policy_candidate_replacements.py`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_replacement_builder.py`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/build_policy_candidate_replacements.py --baseline holdout1804=runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed702 --out-dir runs/m13_stage4_policy_action_candidate_global_replacements_seed702_holdout1804 --label policy_action_candidate_global_1804 --top-actions-field candidate_top_actions --action-types Analyse DeployDecoy Restore Remove --baseline-action-types Monitor Stabilize Sleep --candidate-rank-max 10 --max-candidates-per-slot 1 --max-rows-per-run 40 --allow-action-type-change --include-no-target-baseline --overwrite`
  - 同口径运行 holdout1805 与 holdout1806 replacement builder、`scripts/audit_relation_single_intervention.py` single-intervention replay、`scripts/analyze_policy_candidate_outcomes.py` outcome join，以及 `scripts/analyze_policy_candidate_profile_generalization.py` 的 1805->1804 / 1805->1806 profile 泛化检查。
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/build_policy_candidate_replacements.py scripts/analyze_policy_candidate_outcomes.py scripts/analyze_policy_candidate_profile_generalization.py`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_replacement_builder.py tests/test_policy_candidate_outcome_analysis.py tests/test_policy_candidate_profile_generalization.py tests/test_policy_candidate_profile_transfer.py tests/test_relation_single_intervention_audit.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py tests/test_actor_critic_drift_analysis.py tests/test_target_source_candidate_analysis.py tests/test_target_learned_ranker.py tests/test_target_score_calibration.py tests/test_feature_support_replacement_builder.py tests/test_target_ranker_feature_support.py tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_evaluate_target_ranker_selector.py`
  - `rg -n "^(<<<<<<<|=======|>>>>>>>)" docs scripts tests src`
- 配置：candidate source 为 baseline action log 的 `candidate_top_actions`；baseline action types 为 `Monitor/Stabilize/Sleep`，target candidate action types 为 `Analyse/DeployDecoy/Restore/Remove`；允许 action-type change 和 no-target baseline；每 slot 最多 1 个候选、每 holdout 最多 40 行。
- 方法：先检查 seed702 当前 policy 是否在全局 candidate slate 中已经有被 Monitor/Stabilize/Sleep 压住的 host-level action candidates，再逐 row 单独注入候选动作，最后用 source clean-positive profile family 验证正向 profile 能否覆盖其他 holdout。
- 场景：seed702 true-unseen holdouts1804/1805/1806。
- Seed：eval seeds1804/1805/1806；train seed702 frozen Stage 4 checkpoint。
- 持续时间：未记录。
- 关键指标：builder targeted tests `4 passed`；合并 M13 target/ranker/replay/drift 相关回归 `86 passed in 1.31s`；冲突标记扫描无命中。三 holdout 各生成 168 candidates、selected 40；合计 single-intervention 120/120 applied+clean、fallback 0、helpful 12、harmful 75、neutral 33、mean delta -3.583。holdout1804 为 helpful 0 / harmful 31 / neutral 9；holdout1805 为 helpful 12 / harmful 22 / neutral 6、mean delta +2.875；holdout1806 为 helpful 0 / harmful 22 / neutral 18。按 action type 看，`Restore` 57/57 harmful，`Remove` 9/9 neutral，`DeployDecoy` 为 12 helpful / 18 harmful / 24 neutral。source 1805 的唯一 clean-positive transition `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 到 1804 selected 0，到 1806 selected 3 但全 neutral。
- 产物：`scripts/build_policy_candidate_replacements.py`、`tests/test_policy_candidate_replacement_builder.py`、`runs/m13_stage4_policy_action_candidate_global_replacements_seed702_holdout{1804,1805,1806}/`、`runs/m13_stage4_policy_action_candidate_global_single_replay_seed702_holdout{1804,1805,1806}/`、`runs/m13_stage4_policy_action_candidate_global_outcome_seed702_holdouts/`、`runs/m13_stage4_policy_action_candidate_global_profile_generalization_1805_to_1804/`、`runs/m13_stage4_policy_action_candidate_global_profile_generalization_1805_to_1806/`
- 已更新文档：`experiment_records.md`、`decision_log.md`、`task_board.md`、`roadmap.md`、`m13_hetero_graph_v2_material_passport.md`、`results_summary.md`、`ablation_plan.md`、`metrics.md`、`module_specs.md`、`testing_plan.md`
- 备注：这轮回答了“seed702 是否只是缺 active positive source”的问题：不是完全没有，但当前 active source 没有稳定、干净、跨 holdout 的 profile。尤其 `Restore` 从 Monitor 切入是系统性有害，`DeployDecoy restricted_zone_b_subnet_user_host_0` 同 transition 内 helpful/harmful 混合，不能作为 gate。
- 下一步：不要把 active action-switch 接入 runtime selector 或 actor。若继续 Stage 4，应把 label 从 action/profile 进一步条件化到 policy checkpoint、episode phase、agent responsibility 与 state context，或转向 critic objective/auxiliary target 重设；在 clean positive profile 跨 holdout/checkpoint 稳定前，不启动 learned replacement-cost gate 或 Stage 6 action head。

## 2026-05-30 04:24 Asia/Shanghai - m13-stage4-policy-candidate-profile-generalization-seed702

- 类型：code/test/evaluation/debug/generalization
- 状态：已完成；profile-family generalization 没有打开 1806 覆盖，broader family 因 source-side harmful contamination 不能放权；Stage 4 validation 继续，Stage 6 仍禁止。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_candidate_profile_generalization.py`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_profile_generalization.py`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_candidate_profile_generalization.py --source holdout1804=runs/m13_stage4_policy_candidate_top10_all_outcome_profile_seed702_holdout1804/policy_candidate_outcome_rows.csv --source holdout1805=runs/m13_stage4_policy_candidate_top10_all_outcome_profile_seed702_holdout1805/policy_candidate_outcome_rows.csv --target holdout1806=runs/m13_stage4_policy_candidate_top10_all_outcome_profile_seed702_holdout1806/policy_candidate_outcome_rows.csv --out-dir runs/m13_stage4_policy_candidate_profile_generalization_seed702_1804_1805_to_1806 --overwrite`
  - 同脚本运行 `1804+1806 -> 1805` 与 `1805+1806 -> 1804`。
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_candidate_profile_generalization.py scripts/build_policy_candidate_profile_transfer.py scripts/analyze_policy_candidate_outcomes.py scripts/build_policy_candidate_replacements.py`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_profile_generalization.py tests/test_policy_candidate_profile_transfer.py tests/test_policy_candidate_outcome_analysis.py tests/test_policy_candidate_replacement_builder.py tests/test_relation_filtered_replacement_replay.py tests/test_relation_single_intervention_audit.py tests/test_models.py tests/test_actor_critic_drift_analysis.py tests/test_target_source_candidate_analysis.py tests/test_target_learned_ranker.py tests/test_target_score_calibration.py tests/test_feature_support_replacement_builder.py tests/test_target_ranker_feature_support.py tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_evaluate_target_ranker_selector.py`
  - `rg -n "^(<<<<<<<|=======|>>>>>>>)" docs scripts tests src`
- 配置：profile families 为 `exact_transition`、`action_role`、`action_role_rank`、`action_role_score`、`action_role_rank_score`、`agent_action_role_rank_score`；source profile 要求 helpful >= 1、harmful <= 0、source rows 全 clean。Target labels 只用于 validation summary，不用于 selection。
- 方法：从多个 source holdout 的 outcome rows 构造 clean-positive profile family，再投影到 target outcome rows 检查 selected/helpful/harmful/neutral、mean delta 与 source profile rejection stats，用于判断是否能从 exact transition 扩展到 broader policy-conditioned family。
- 场景：seed702 true-unseen holdouts1804/1805/1806。
- Seed：eval seeds1804/1805/1806；train seed702 frozen Stage 4 checkpoint。
- 持续时间：未记录。
- 关键指标：targeted tests `4 passed`；合并 M13 target/ranker/replay/drift 相关回归 `85 passed in 1.33s`；冲突标记扫描无命中。1804+1805->1806 中 exact transition source clean-positive profiles 为 1，但 target selected 0，reading `no_target_profile_coverage`；五个 broader families 的 source clean-positive profiles 均为 0，且各有 1 个 source harmful rejection。1804+1806->1805 与 1805+1806->1804 只有 exact transition selected 5 rows，target helpful 1、harmful 0、neutral 4、mean delta +8.0；broader families仍为 `no_source_clean_positive_profile`。
- 产物：`scripts/analyze_policy_candidate_profile_generalization.py`、`tests/test_policy_candidate_profile_generalization.py`、`runs/m13_stage4_policy_candidate_profile_generalization_seed702_1804_1805_to_1806/`、`runs/m13_stage4_policy_candidate_profile_generalization_seed702_1804_1806_to_1805/`、`runs/m13_stage4_policy_candidate_profile_generalization_seed702_1805_1806_to_1804/`
- 已更新文档：`experiment_records.md`、`decision_log.md`、`task_board.md`、`roadmap.md`、`m13_hetero_graph_v2_material_passport.md`、`results_summary.md`、`ablation_plan.md`、`testing_plan.md`、`metrics.md`、`module_specs.md`
- 备注：该结果把 D090 的“exact profile 可互迁但覆盖窄”进一步收紧为“不能靠 action/role/rank/score broader family 扩覆盖”。broader profile family 在 source 侧已经被 harmful evidence 污染，不能作为 learned gate/hard selector 的安全先验。
- 下一步：继续 Stage 4 validation，但不要直接扩大 top10 policy-candidate selector。若继续 target/profile 方向，应主动采集 seed702 正向 source、构造 policy/checkpoint-conditioned labels，或重设 critic objective/auxiliary target；Stage 5 Hold，Stage 6 selective actor integration 继续禁止。

## 2026-05-30 05:18 Asia/Shanghai - m13-stage4-policy-candidate-profile-transfer-seed702

- 类型：code/test/evaluation/debug
- 状态：已完成；clean-positive exact transition 在 1804<->1805 之间可迁移并能复放，但 1806 没有目标 profile 覆盖；Stage 4 validation 继续，Stage 6 仍禁止。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/build_policy_candidate_profile_transfer.py`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_candidate_profile_transfer.py`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/build_policy_candidate_profile_transfer.py --source-label holdout1804 --source-outcome-rows runs/m13_stage4_policy_candidate_top10_all_outcome_profile_seed702_holdout1804/policy_candidate_outcome_rows.csv --target-label holdout1805 --target-replacement-rows runs/m13_stage4_policy_candidate_top10_all_replacements_seed702_holdout1805/policy_candidate_replacement_rows.csv --out-dir runs/m13_stage4_policy_candidate_profile_transfer_seed702_1804_to_1805 --overwrite`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/build_policy_candidate_profile_transfer.py --source-label holdout1805 --source-outcome-rows runs/m13_stage4_policy_candidate_top10_all_outcome_profile_seed702_holdout1805/policy_candidate_outcome_rows.csv --target-label holdout1804 --target-replacement-rows runs/m13_stage4_policy_candidate_top10_all_replacements_seed702_holdout1804/policy_candidate_replacement_rows.csv --out-dir runs/m13_stage4_policy_candidate_profile_transfer_seed702_1805_to_1804 --overwrite`
  - 同脚本对 `holdout1804 -> holdout1806` 与 `holdout1805 -> holdout1806` 做 coverage check。
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_filtered_replacement_replay.py --baseline runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1805_unseen_seed702 --replacement-rows runs/m13_stage4_policy_candidate_profile_transfer_seed702_1804_to_1805/policy_candidate_profile_transfer_rows.csv --signature-risk /dev/null --out-dir runs/m13_stage4_policy_candidate_profile_transfer_batch_replay_seed702_1804_to_1805 --seed 1805 --episode-steps 20 --eval-scenario unseen_seed_eval --label policy_candidate_profile_transfer_1804_to_1805 --include-all-baseline-episodes --overwrite`
  - 同口径运行 `1805 -> 1804` batch replay 到 `runs/m13_stage4_policy_candidate_profile_transfer_batch_replay_seed702_1805_to_1804/`。
- 配置：source profile 要求 source outcome 中 helpful rows >= 1、harmful rows <= 0；默认只使用 clean-positive source，不读取 target outcome label。Target replay 使用 `/dev/null` 作为 signature-risk，因此本轮不做额外 unsafe suppression，只验证 selected profile 本身的可复放效果。
- 方法：`scripts/build_policy_candidate_profile_transfer.py` 先从 source outcome rows 聚合 exact transition profile，再把符合 clean-positive 的 transition 投影到 target replacement rows，输出 transfer rows、decision rows、summary 和 audit。这样避免用 target outcome label 选 target，能区分“同 holdout hindsight”与“跨 holdout source profile”。
- 场景：seed702 true-unseen holdouts1804/1805/1806；action type 为 `DeployDecoy` 的 exact transition profile。
- Seed：eval seeds1804/1805/1806；train seed702 frozen Stage 4 checkpoint。
- 关键指标：targeted tests `3 passed`；合并 M13 target/ranker/replay/drift 相关回归 `81 passed`；冲突标记扫描无命中。1804->1805 summary 为 source clean-positive profiles 1、selected rows 5、selected profile `DeployDecoy office_network_subnet_server_host_1->DeployDecoy office_network_subnet_user_host_4`；1805->1804 同为 selected rows 5。两组 replay 均为 target_rows 5、attempted/applied 5、fallback 0、mean filtered return delta +10.0、min 0、max +40、relation intervention nonzero true、safety/traffic violation 0。1804->1806 与 1805->1806 selected rows 0，reading 为 `no_target_profile_coverage`。
- 产物：`scripts/build_policy_candidate_profile_transfer.py`、`tests/test_policy_candidate_profile_transfer.py`、`runs/m13_stage4_policy_candidate_profile_transfer_seed702_1804_to_1805/`、`runs/m13_stage4_policy_candidate_profile_transfer_seed702_1805_to_1804/`、`runs/m13_stage4_policy_candidate_profile_transfer_seed702_1804_to_1806/`、`runs/m13_stage4_policy_candidate_profile_transfer_seed702_1805_to_1806/`、`runs/m13_stage4_policy_candidate_profile_transfer_batch_replay_seed702_1804_to_1805/`、`runs/m13_stage4_policy_candidate_profile_transfer_batch_replay_seed702_1805_to_1804/`
- 已更新文档：`experiment_records.md`、`decision_log.md`、`task_board.md`、`roadmap.md`、`m13_hetero_graph_v2_material_passport.md`、`results_summary.md`、`ablation_plan.md`、`testing_plan.md`、`metrics.md`
- 备注：这比 D089 的同源 profile batch replay 更强，因为 target row selection 只依赖 source clean-positive outcome profile。不过覆盖仍非常窄：只有 1804<->1805 有同 exact transition target rows，1806 完全无覆盖。因此它是 Stage 4 source-label candidate / policy-conditioned profile 证据，不是 learned gate 或 actor target head 放权证据。
- 下一步：围绕该 exact transition 构造更泛化的 policy-conditioned profile/ranker 特征，或主动采集 seed702 正向 source；同时保留 top10 harmful transitions 作为 negative evidence。Stage 5 Hold，Stage 6 selective actor integration 继续禁止。

## 2026-05-30 04:42 Asia/Shanghai - m13-stage4-policy-candidate-top10-all-seed702

- 类型：code / test / evaluation / debug
- 状态：已完成
- 命令：`scripts/build_policy_candidate_replacements.py --candidate-rank-max 10 --max-candidates-per-slot 0`；`scripts/audit_relation_single_intervention.py --replacement-rows .../policy_candidate_replacement_rows.csv`；`scripts/analyze_policy_candidate_outcomes.py`；`scripts/audit_relation_filtered_replacement_replay.py --signature-risk /dev/null`
- 配置：seed702 Stage 4 confirm checkpoint 的 true-unseen holdouts1804/1805/1806；baseline 自身 `adjusted_top_actions`；`Analyse`/`DeployDecoy` 同 action-type target alternatives；每 holdout 684 个 replacements
- 方法：policy-candidate top10 全候选 single-intervention replay + outcome profile analysis + clean-positive profile batch replay
- 场景：`unseen_seed_eval`
- Seed：eval seeds 1804, 1805, 1806
- 持续时间：未记录
- 关键指标：top10 全候选 single-intervention 合计 2052/2052 applied+clean、fallback_after_target 0、helpful 2、harmful 152、neutral 1898，max invalid/preference violation 0；1804 为 helpful 1 / harmful 82 / neutral 601，1805 为 helpful 1 / harmful 36 / neutral 647，1806 为 helpful 0 / harmful 34 / neutral 650。唯一 clean-positive transition 为 `DeployDecoy office_network_subnet_server_host_1 -> DeployDecoy office_network_subnet_user_host_4`：1804/1805 各 5 rows、helpful 1、harmful 0、neutral 4；合并 10 rows 中 helpful 2、harmful 0、neutral 8。该 profile batch replay 在 1804/1805 各 applied 5/5、fallback 0、4-episode mean delta +10.0、min delta 0、max delta +40、safety failure 0。
- 产物：`scripts/analyze_policy_candidate_outcomes.py`，`tests/test_policy_candidate_outcome_analysis.py`，`runs/m13_stage4_policy_candidate_top10_all_replacements_seed702_holdout{1804,1805,1806}`，`runs/m13_stage4_policy_candidate_top10_all_single_replay_seed702_holdout{1804,1805,1806}`，`runs/m13_stage4_policy_candidate_top10_all_outcome_profile_seed702*`，`runs/m13_stage4_policy_candidate_clean_positive_profile_batch_replay_seed702_holdout{1804,1805}`
- 已更新文档：`experiment_records.md`，`decision_log.md`，`task_board.md`，`roadmap.md`，`m13_hetero_graph_v2_material_passport.md`，`results_summary.md`，`ablation_plan.md`，`testing_plan.md`，`metrics.md`
- 备注：全候选池整体仍 harmful-dominated，不能作为 selector 或 actor gate；但首次在 seed702 policy slate 内得到一个可复用的 clean-positive target transition source。该证据只支持进入 profile-level cross-holdout/source 验证，不支持 Stage 5/6 放权。
- 下一步：把 clean-positive transition 作为 seed702 source-label candidate，做 cross-holdout/leave-one-run profile validation 或 policy-conditioned ranker source 构造；同时把 `server_host_2 -> *` 的 harmful transitions 固化为 risk-negative evidence。

## 2026-05-30 04:05 Asia/Shanghai - m13-stage4-policy-candidate-replay-seed702

- 类型：code / test / evaluation / debug
- 状态：已完成
- 命令：`scripts/build_policy_candidate_replacements.py --baseline hetero180{4,5,6}=... --action-types Analyse DeployDecoy --candidate-rank-max 5 --max-candidates-per-slot 1`；`scripts/audit_relation_single_intervention.py --baseline ... --replacement-rows .../policy_candidate_replacement_rows.csv`
- 配置：seed702 Stage 4 confirm checkpoint 的 true-unseen holdouts1804/1805/1806；只使用 baseline 自身 `adjusted_top_actions` 中同 action-type、不同 target 的近邻候选；每个 holdout 76 个 replacements
- 方法：policy-specific candidate replacement builder + single-intervention replay
- 场景：`unseen_seed_eval`
- Seed：eval seeds 1804, 1805, 1806
- 持续时间：未记录
- 关键指标：新测试 `tests/test_policy_candidate_replacement_builder.py` 为 `3 passed`；全量 replay 合计 228/228 applied+clean、fallback_after_target 0；helpful 0、harmful 14、neutral 214；1804 为 harmful 8 / neutral 68，1805 为 harmful 3 / neutral 73，1806 为 harmful 3 / neutral 73；max invalid/preference violation 0，traffic-control rate 0.2；harmful 全部来自 `DeployDecoy office_network_subnet_server_host_2 -> office_network_subnet_server_host_1`，`Analyse` replacements 全 neutral。
- 产物：`scripts/build_policy_candidate_replacements.py`，`tests/test_policy_candidate_replacement_builder.py`，`runs/m13_stage4_policy_candidate_replacements_seed702_holdout{1804,1805,1806}_all`，`runs/m13_stage4_policy_candidate_single_replay_seed702_holdout{1804,1805,1806}_all`
- 已更新文档：`experiment_records.md`，`decision_log.md`，`task_board.md`，`roadmap.md`，`m13_hetero_graph_v2_material_passport.md`，`results_summary.md`，`ablation_plan.md`，`testing_plan.md`，`metrics.md`
- 备注：这是更强 outcome label 的负检验。它说明“当前 policy 自己 top-k 中最接近的同类 target”不是隐藏正样本池；直接拿这些 policy-near candidates 训练或部署 target gate 会引入局部有害替换。
- 下一步：把 harmful profile 固化为 replacement-risk / negative outcome evidence；若继续 Stage 4，需要主动采集 seed702 正向 source、设计更强 policy-conditioned outcome labels，或重设 critic objective / auxiliary target。Stage 5 Hold，Stage 6 继续 No-Go。

## 2026-05-30 03:17 Asia/Shanghai - m13-stage4-policycoef01-frozen-seed703

- 类型：training/evaluation/debug
- 状态：已完成；lower-policy-loss 与 frozen-policy 10-update 诊断均未修复 seed703 true-unseen gap，Stage 4 conservative update 分支判定为 No-Go-to-Stage5/6。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 703 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.1 --record-intents --run-id m13_stage4_policycoef01_advnone_vcoef01_seed703 --overwrite`
  - 对该 checkpoint 运行 default / mission shift / true unseen 三场景评估，run ids 为 `m13_stage4_policycoef01_advnone_vcoef01_default_seed703`、`m13_stage4_policycoef01_advnone_vcoef01_mission_seed703`、`m13_stage4_policycoef01_advnone_vcoef01_unseen_seed703`。
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_actor_critic_drift.py --checkpoint dynamic703=runs/m13_dynamic_advnorm_vcoef01_confirm20_seed703/checkpoint.pt --checkpoint advnone703=runs/m13_hetero_v2_advnorm_advnone_vcoef01_seed703/checkpoint.pt --checkpoint policycoef01=runs/m13_stage4_policycoef01_advnone_vcoef01_seed703/checkpoint.pt --pair dynamic703:policycoef01 --pair advnone703:policycoef01 --compare-to-initial --out-dir runs/m13_stage4_policycoef01_drift_seed703`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 703 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --record-intents --run-id m13_stage4_frozen_policy_advnone_vcoef01_seed703 --overwrite`
  - 对 frozen checkpoint 运行 default / mission shift / true unseen 三场景评估，run ids 为 `m13_stage4_frozen_policy_advnone_vcoef01_default_seed703`、`m13_stage4_frozen_policy_advnone_vcoef01_mission_seed703`、`m13_stage4_frozen_policy_advnone_vcoef01_unseen_seed703`。
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_actor_critic_drift.py --checkpoint dynamic703=runs/m13_dynamic_advnorm_vcoef01_confirm20_seed703/checkpoint.pt --checkpoint frozen703=runs/m13_stage4_frozen_policy_advnone_vcoef01_seed703/checkpoint.pt --checkpoint policycoef01=runs/m13_stage4_policycoef01_advnone_vcoef01_seed703/checkpoint.pt --pair dynamic703:frozen703 --pair policycoef01:frozen703 --compare-to-initial --out-dir runs/m13_stage4_frozen_policy_drift_seed703`
- 配置：两组均为 `graph_mode=dynamic`、`critic_graph_mode=hetero_entity_v2`、`critic_graph_encoder=simple`、`graph_advantage_mode=normalized`、`graph_advantage_baseline=none`、`graph_value_loss_coef=0.1`；差异只在 `graph_policy_loss_coef=0.1` vs `0.0`。
- 方法：用同一 seed703 训练预算比较“弱 actor update”和“冻结 actor update”是否能减少 Stage 4 true-unseen 退化，同时用 drift audit 验证 actor-path 参数移动。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- Seed：train seed703；default/mission eval seed1703；true-unseen eval seed1803。
- 持续时间：未记录。
- 关键指标：`coef=0.1` latest `weighted_graph_policy_loss≈0`、`weighted_graph_entropy_bonus=0.003716`，三场景 return 为 -5.0 / 0.0 / -30.0，safety failure 0，traffic-control rate 0，selected intent entropy 为 1.323 / 1.304 / 1.323。Drift audit 中 initial vs policycoef01 actor_heads relative L2 0.010987、shared_actor_encoder 0.009953；advnone vs policycoef01 分别为 0.008658 / 0.007849。`coef=0.0` latest `weighted_graph_policy_loss=0.0`、`weighted_graph_entropy_bonus=0.0`，三场景 return 为 -2.5 / -25.0 / -30.0，safety failure 0，traffic-control rate 0。Drift audit 中 initial vs frozen actor_heads/shared_actor_encoder drift 均为 0，critic_graph_encoder drift 0.016560。
- 产物：`runs/m13_stage4_policycoef01_advnone_vcoef01_seed703/`、`runs/m13_stage4_policycoef01_advnone_vcoef01_default_seed703/`、`runs/m13_stage4_policycoef01_advnone_vcoef01_mission_seed703/`、`runs/m13_stage4_policycoef01_advnone_vcoef01_unseen_seed703/`、`runs/m13_stage4_policycoef01_drift_seed703/`、`runs/m13_stage4_frozen_policy_advnone_vcoef01_seed703/`、`runs/m13_stage4_frozen_policy_advnone_vcoef01_default_seed703/`、`runs/m13_stage4_frozen_policy_advnone_vcoef01_mission_seed703/`、`runs/m13_stage4_frozen_policy_advnone_vcoef01_unseen_seed703/`、`runs/m13_stage4_frozen_policy_drift_seed703/`
- 已更新文档：experiment_records、results_summary、ablation_plan、material passport、decision_log、task_board、roadmap、testing_plan。
- 备注：`coef=0.1` 确实进一步降低 actor drift，但没有改善 true unseen；`coef=0.0` 完全冻结 actor，却让 mission shift 变差。这说明 Stage 4 seed703 residual gap 不是简单的 actor drift 幅度问题，也不是靠继续降低 policy loss 能解决。
- 下一步：停止继续扫 `graph_policy_loss_coef`。若继续 M13，应转向更强 outcome/source collection、policy/checkpoint-conditioned target ranker、或 critic objective/auxiliary target 重设；Stage 5 保持 Hold，Stage 6 selective actor integration 继续禁止。

## 2026-05-30 03:04 Asia/Shanghai - m13-stage4-frozen-policy-smoke-seed702

- 类型：code/test/training/evaluation/debug
- 状态：已完成；frozen-policy conservative update smoke 通过，Stage 4 多了一个可复用小门，但还不是 return/performance Go。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py scripts/analyze_actor_critic_drift.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py tests/test_actor_critic_drift_analysis.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 2 --rollout-steps 4 --episode-steps 10 --seed 702 --head-mode personalized --preference-mode history_soft --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-graph-encoder simple --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --graph-policy-loss-coef 0.0 --record-intents --run-id m13_stage4_frozen_policy_smoke_seed702 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_actor_critic_drift.py --checkpoint frozen_smoke=runs/m13_stage4_frozen_policy_smoke_seed702/checkpoint.pt --compare-to-initial --out-dir runs/m13_stage4_frozen_policy_smoke_seed702_drift --checkpoint dynamic_smoke=runs/m13_dynamic_critic_control_pilot_seed702/checkpoint.pt --pair dynamic_smoke:frozen_smoke`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_stage4_frozen_policy_smoke_seed702/checkpoint.pt --episodes 1 --episode-steps 10 --seed 1802 --eval-scenario unseen_seed_eval --record-intents --action-selection-topk 10 --run-id m13_stage4_frozen_policy_smoke_unseen_eval_seed702 --overwrite`
- 配置：actor graph 为 `dynamic`；critic graph 为 `hetero_entity_v2` + 独立 `critic_graph_encoder=simple`；`graph_advantage_mode=normalized`、`graph_advantage_baseline=none`、`graph_value_loss_coef=0.1`、`graph_policy_loss_coef=0.0`。
- 方法：新增默认保持旧行为的 `--graph-policy-loss-coef`。当设为 0.0 且使用独立 critic graph encoder 时，Graph-HMARL update 的 actor-side policy/entropy/intent/preference/router 项被置零，只让 value/critic-side loss 更新参数。
- 场景：seed702 2-update frozen-policy smoke；true-unseen seed1802 1 episode eval。
- Seed：train seed702；eval seed1802。
- 持续时间：未记录。
- 关键指标：targeted tests `34 passed in 1.56s`。训练 update0/update1 均记录 `graph_policy_loss_coef=0.0`、`weighted_graph_policy_loss=0.0`、`weighted_graph_entropy_bonus=0.0`；checkpoint metadata 记录 `critic_graph_mode=hetero_entity_v2`、`graph_value_loss_coef=0.1`、`graph_policy_loss_coef=0.0`。Drift audit 中 `initial__vs__frozen_smoke` 的 `actor_heads` 与 `shared_actor_encoder` relative L2 delta 均为 0.0，`critic_graph_encoder` relative L2 delta 为 0.003723，`critic_head` 为 0.006425。Eval summary 为 `mean_total_return=0.0`、所有 safety/violation/intervention rate 为 0.0、`mean_intent_prob_entropy=1.7797`、`mean_agent_intent_collapse_count=4.0`、`mean_traffic_control_action_rate=0.2`。
- 产物：`scripts/train.py`、`tests/test_models.py`、`runs/m13_stage4_frozen_policy_smoke_seed702/`、`runs/m13_stage4_frozen_policy_smoke_seed702_drift/`、`runs/m13_stage4_frozen_policy_smoke_unseen_eval_seed702/`
- 已更新文档：experiment_records、metrics、results_summary、ablation_plan、material passport、decision_log、task_board、roadmap、module_specs、testing_plan。
- 备注：该 smoke 证明 conservative update 开关能把 actor path 冻住，并且 critic graph path 仍能更新；但预算只有 2 updates + 1 eval episode，不能解读为 Hetero v2 performance Go。若 `critic_graph_mode=same` 共享 encoder，value loss 仍可能更新 actor graph encoder，因此 frozen-policy 读法只适用于独立 critic path。
- 下一步：用当前代码补更干净的 seed702/seed703 provenance，或做 10-20 update frozen/lower-policy-loss 诊断；在跨 checkpoint positive evidence 出现前，Stage 5 仍 Hold，Stage 6 selective actor integration 继续禁止。

## 2026-05-30 02:49 Asia/Shanghai - m13-stage4-actor-critic-drift-audit

- 类型：code/test/debug
- 状态：已完成；actor/critic checkpoint drift audit 进一步收窄 Stage 4 conservative update 分支，Stage 6 仍 No-Go。
- 命令：`PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src python scripts/analyze_actor_critic_drift.py --checkpoint dynamic702=runs/m13_dynamic_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --checkpoint hetero702=runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --checkpoint dynamic703=runs/m13_dynamic_advnorm_vcoef01_confirm20_seed703/checkpoint.pt --checkpoint hetero703=runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --pair dynamic702:hetero702 --pair dynamic703:hetero703 --compare-to-initial --out-dir runs/m13_stage4_actor_critic_drift_audit`；验证命令为 `python -m py_compile scripts/analyze_actor_critic_drift.py` 与 `pytest -q tests/test_actor_critic_drift_analysis.py`。
- 配置：按 checkpoint state_dict floating tensors 分组；pairwise 比较 dynamic vs Hetero common 参数，并可按 checkpoint metadata/seed 重建 initial policy 做 drift-to-initial 对照。
- 方法：只读 checkpoint，不运行环境、不更新 policy、不接入 actor/mediator/selector；输出 group summary、parameter summary、Markdown audit 与 config。
- 场景：seed702 confirm checkpoint；seed703 dynamic confirm 与 Hetero init-fix checkpoint。
- Seed：train seed702、703。
- 持续时间：未记录。
- 关键指标：seed703 `dynamic703__vs__hetero703` 的 actor_heads relative L2 delta 为 0.022、shared_actor_encoder 为 0.036，critic_head 为 0.025，说明 init-fix 后 Hetero 与 dynamic 的 actor-path 参数差异很小；seed702 `dynamic702__vs__hetero702` 的 actor_heads relative L2 delta 为 1.424、shared_actor_encoder 为 1.131，且 `initial__vs__hetero702` 同样很大，提示旧 seed702 Hetero confirm checkpoint 不宜作为当前代码下的干净 actor-drift 证据。
- 产物：`scripts/analyze_actor_critic_drift.py`、`tests/test_actor_critic_drift_analysis.py`、`runs/m13_stage4_actor_critic_drift_audit/actor_critic_drift_audit.md`、`runs/m13_stage4_actor_critic_drift_audit/drift_group_summary.csv`
- 已更新文档：experiment_records、metrics、results_summary、ablation_plan、material passport、decision_log、task_board、roadmap、module_specs、testing_plan。
- 备注：该审计不证明 return 改善；它只说明 Stage 4 的下一小门不应直接扩大 actor，而应先补干净 checkpoint provenance，或做 frozen-actor / lower-policy-loss update 诊断。
- 下一步：优先做当前代码下的 clean seed702/seed703 init-fix provenance 对照，或实现更保守 policy-update 小门；Stage 5 Hold，Stage 6 selective actor integration 继续禁止。

## 2026-05-30 02:35 Asia/Shanghai - m13-stage4-target-source-mining-seed702

- 类型：code/test/evaluation/debug
- 状态：已完成；系统性 seed702 target-source mining 未找到可用正向 source，Stage 4 继续 validation，Stage 6 仍 No-Go。
- 命令：`scripts/analyze_target_source_candidates.py` 分两组运行：一组比较 seed702 Hetero holdouts1804/1805/1806 baseline 与 temporal/exact selector replay、dynamic1804、M8 dynamic/entity candidates，输出 `runs/m13_stage4_target_source_mining_seed702/`；另一组比较 eval1802 Hetero baseline 与 Stage 5 evidence、M8 compact dynamic、M9 dynamic/hetero candidates，输出 `runs/m13_stage4_target_source_mining_seed702_eval1802/`。验证命令为 `python -m py_compile scripts/analyze_target_source_candidates.py` 与 `pytest -q tests/test_target_source_candidate_analysis.py`。
- 配置：source miner 要求 candidate 比 baseline return 更高、candidate safety clean、eval seed 匹配、存在 same-action non-empty target drift，且 candidate target 出现在 baseline adjusted top-k 中，才判定 `positive_target_source_candidate`。
- 方法：只读取既有 `episode.jsonl`、`action_selection.jsonl` 和 `config.json`，对齐 `(episode, step, agent)`，输出 run summary、pair summary、target drift rows 与 Markdown audit；不运行环境、不接入 actor、mediator 或 selector。
- 场景：seed702 true-unseen holdouts1804/1805/1806；补查 true-unseen eval1802。
- Seed：train seed702；eval seeds1804/1805/1806；补查 eval seed1802。
- 持续时间：未记录。
- 关键指标：holdouts1804/1805/1806 组 3 baselines x 11 candidates 共 33 pairs，usable target source pairs 0/33，target drift rows 333。same-eval temporal/exact selector replay 均 return delta 0、target drift 0；dynamic1804 mean return -78.75，差于 hetero1804 -30.0；M8 dynamic/entity 同 seed候选 mean return 为 -296/-306 或 -235/-245，均明显更差。eval1802 补查 4 pairs，usable 0/4，target drift rows 0；Stage 5 evidence 与 baseline 同为 -2.5，旧 M8/M9 更差，M9 relation candidate safety 不干净。
- 产物：`scripts/analyze_target_source_candidates.py`、`tests/test_target_source_candidate_analysis.py`、`runs/m13_stage4_target_source_mining_seed702/`、`runs/m13_stage4_target_source_mining_seed702_eval1802/`
- 已更新文档：experiment_records、metrics、results_summary、ablation_plan、material passport、decision_log、task_board、roadmap、module_specs、testing_plan。
- 备注：跨 eval seed pair 中能看到 target drift/top-k drift，但只能作为 diagnostic-only，不能作为同 state/source 证据。当前没有 seed702 下“更优且可替换 target”的 source。
- 下一步：不要再扩大现成 source 搜索；若继续 target-ranker，必须设计更强 outcome labels/source collection，或转向 conservative critic/frozen-actor update。Stage 6 selective actor integration 继续禁止。

## 2026-05-30 02:19 Asia/Shanghai - m13-stage4-target-learned-ranker

- 类型：code/test/evaluation/debug
- 状态：已完成；offline learned target ranker 仍不能跨 checkpoint 解锁 seed702，且 source CV 出现 known harmful selection，Stage 6 继续 No-Go。
- 命令：`scripts/analyze_target_learned_ranker.py --ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703_history/target_ranker_rows.csv --candidate-rows runs/m13_stage4_target_ranker_transfer_profile_seed703_to_seed703_holdouts/target_ranker_transfer_candidate_rows.csv --out-dir runs/m13_stage4_target_learned_ranker_seed703_to_seed703_holdouts --label target_learned_ranker_seed703_holdouts --target-mode single_helpful_only --preset all --min-positive-prob 0.20 --max-unsafe-prob 0.20 --min-utility 0.05 --overwrite`；同脚本对 seed702 cross-checkpoint 输出到 `runs/m13_stage4_target_learned_ranker_seed703_to_seed702_crosscheckpoint/`，并用 `--run-label-filter holdout1806` 输出 `runs/m13_stage4_target_learned_ranker_seed703_to_seed702_holdout1806/`；随后运行 `scripts/audit_relation_single_intervention.py --baseline runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_unseen_seed702 --replacement-rows runs/m13_stage4_target_learned_ranker_seed703_to_seed702_holdout1806/target_learned_ranker_replacement_rows.csv --out-dir runs/m13_stage4_target_learned_ranker_single_intervention_seed702_1806 --label target_learned_ranker_single_intervention_seed702_1806 --overwrite`。
- 配置：source 为 seed703 topk10 ep4 history-aware `target_ranker_rows.csv`；feature presets 为 `score`、`action_score`、`policy`、`policy_history`；离线 logistic positive/unsafe ranker，epochs 120、learning rate 0.05、l2 0.001、class weight cap 20；selection thresholds 为 positive >= 0.20、unsafe <= 0.20、utility >= 0.05。
- 方法：只用 source `logged_alternative` rows 训练 positive/unsafe 二分类模型，按 episode split 做 source CV；transfer 侧按 `run_label + slot_key + candidate_index` 去重后投影，导出 replay-compatible replacements。该脚本不接入 `evaluate.py`、actor 或 mediator。
- 场景：seed703 holdout true-unseen seeds1804/1805/1806；seed702 cross-checkpoint true-unseen seeds1804/1805/1806；single-intervention replay 使用 seed702 holdout1806 baseline。
- Seed：source train seed703；target eval seeds1804/1805/1806；cross-checkpoint train seed702。
- 持续时间：未记录。
- 关键指标：source CV 中 `score` / `action_score` 未选 known harmful，但仍有 unknown 或 no-positive recovery；`policy` 在 episode split 中 selected 24、positive 6、unsafe 1；`policy_history` selected 20、positive 6、unsafe 2。seed703 holdout projection selected rows 为 `score=98`、`action_score=60`、`policy=18`、`policy_history=80`。seed702 cross-checkpoint selected rows 为 `score=13`、`action_score=0`、`policy=4`、`policy_history=3`；holdout1806 filter 导出 18 replacements。single-intervention replay applied 18/18、clean 18/18、fallback_after_target 0、helpful 0、harmful 0、neutral 18、mean/min/max return delta 均为 0.0。
- 产物：`scripts/analyze_target_learned_ranker.py`、`tests/test_target_learned_ranker.py`、`runs/m13_stage4_target_learned_ranker_seed703_to_seed703_holdouts/`、`runs/m13_stage4_target_learned_ranker_seed703_to_seed702_crosscheckpoint/`、`runs/m13_stage4_target_learned_ranker_seed703_to_seed702_holdout1806/`、`runs/m13_stage4_target_learned_ranker_single_intervention_seed702_1806/`
- 已更新文档：experiment_records、metrics、results_summary、ablation_plan、material passport、decision_log、task_board、roadmap、module_specs、testing_plan。
- 备注：learned ranker 比 scorecard 多使用了 policy/history features，但源侧 CV 反而暴露 known harmful selections；seed702 replay 仍只有 neutral。它不能作为 Stage 5/6 放权证据，只说明下一步需要更强的 source 标签、跨 checkpoint 正样本或更保守的 critic/frozen-actor update。
- 下一步：Stage 4 继续 validation；在出现跨 checkpoint positive evidence 前，不启动 learned replacement-cost gate、relation-gated actor training 或 Stage 6 selective actor integration。

## 2026-05-30 01:59 Asia/Shanghai - m13-stage4-target-score-calibration

- 类型：code/test/evaluation/debug
- 状态：已完成；score calibration scorecard 仍不能把 seed703 source 安全迁移到 seed702 checkpoint，Stage 4 继续 validation，Stage 6 仍 No-Go。
- 命令：`scripts/analyze_target_score_calibration.py --ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703_history/target_ranker_rows.csv --candidate-rows runs/m13_stage4_target_ranker_transfer_profile_seed703_to_seed703_holdouts/target_ranker_transfer_candidate_rows.csv --out-dir runs/m13_stage4_target_score_calibration_seed703_to_seed703_holdouts --label target_score_calibration_seed703_holdouts --target-mode single_helpful_only --profile all --min-positive-prob 0.05 --max-unsafe-prob 0.20 --min-utility 0.0 --overwrite`；同脚本对 seed702 cross-checkpoint candidate rows 输出到 `runs/m13_stage4_target_score_calibration_seed703_to_seed702_crosscheckpoint/`；`scripts/audit_relation_single_intervention.py --baseline runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_unseen_seed702 --replacement-rows runs/m13_stage4_target_score_calibration_seed703_to_seed702_crosscheckpoint/target_score_calibration_replacement_rows.csv --out-dir runs/m13_stage4_target_score_calibration_single_intervention_seed702_1806 --label target_score_calibration_single_intervention_seed702_1806 --overwrite`。
- 配置：source 为 seed703 topk10 ep4 history-aware `target_ranker_rows.csv`；profiles 为 `score`、`action_score`、`role_score`、`policy_score`；positive threshold 0.05、unsafe threshold 0.20、minimum utility 0.0；target mode 为 `single_helpful_only`。
- 方法：从 source rows 拟合 smoothed scorecard，并按 episode split 做 source CV；再按 `run_label + slot_key + candidate_index` 对 transfer candidate rows 去重，输出 transfer projection decisions 与 replay-compatible replacement rows。
- 场景：seed703 holdout true-unseen seeds1804/1805/1806；seed702 cross-checkpoint true-unseen seeds1804/1805/1806；single-intervention replay 使用 seed702 holdout1806 baseline。
- Seed：source train seed703；target eval seeds1804/1805/1806；cross-checkpoint train seed702。
- 持续时间：未记录。
- 关键指标：source CV 在当前阈值下没有 unsafe hits，但 coarse/action/role scorecard 会选中 unverified unknown rows；`policy_score` source CV selected 51、positive 0、unknown 49。seed703 holdout transfer projection selected rows 为 `score=98`、`action_score=60`、`role_score=78`、`policy_score=153`，读法仍是 unlabeled projection。seed702 cross-checkpoint transfer 中 `score` selected 13、`action_score` 0、`role_score` 0、`policy_score` 1；导出 14 replacement rows。seed702 single-intervention replay applied 14/14、clean 14/14、helpful 0、harmful 0、neutral 14、mean/min/max return delta 均为 0.0。
- 产物：`scripts/analyze_target_score_calibration.py`、`tests/test_target_score_calibration.py`、`runs/m13_stage4_target_score_calibration_seed703_to_seed703_holdouts/`、`runs/m13_stage4_target_score_calibration_seed703_to_seed702_crosscheckpoint/`、`runs/m13_stage4_target_score_calibration_single_intervention_seed702_1806/`
- 已更新文档：experiment_records、metrics、results_summary、ablation_plan、material passport、decision_log、task_board、roadmap、module_specs、testing_plan。
- 备注：score calibration 没有出现安全失败，但源侧 CV 不够干净，transfer projection 又没有真实 label，seed702 replay 只是 clean neutral。它验证了“需要 richer learned / policy-conditioned ranker”，没有提供 actor target head 或 runtime gate 放权依据。
- 下一步：Stage 4 继续寻找 policy/checkpoint-conditioned learned ranker、score calibration 的更强版本，或先找到 seed702 下真正正向的 target source；Stage 5 Hold，Stage 6 selective actor integration 继续禁止。

## 2026-05-30 01:43 Asia/Shanghai - m13-stage4-feature-support-score-only-negative-control

- 类型：code/test/evaluation/debug
- 状态：已完成；`score_only` clean support 负对照确认不具备可部署 target selector 价值。
- 命令：`scripts/build_feature_support_replacements.py --feature-support-rows runs/m13_stage4_target_ranker_feature_support_seed703_to_seed702_crosscheckpoint/target_ranker_feature_support_rows.csv --out-dir runs/m13_stage4_target_ranker_feature_support_replacements_score_only_seed702 --label target_ranker_feature_support_score_only_seed702 --feature-family score_only --support-state usable_positive_support --overwrite`；`scripts/audit_relation_single_intervention.py --baseline runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_unseen_seed702 --replacement-rows runs/m13_stage4_target_ranker_feature_support_replacements_score_only_seed702/ranker_replacement_rows.csv --out-dir runs/m13_stage4_target_ranker_feature_support_single_intervention_score_only_seed702_1806 --label target_ranker_feature_support_score_only_single_intervention_seed702_1806 --overwrite`；`pytest -q tests/test_feature_support_replacement_builder.py tests/test_target_ranker_feature_support.py tests/test_target_ranker_replacement_builder.py`
- 配置：feature family 仅 `score_only`；support state 仅 `usable_positive_support`；baseline 为 seed702 confirm checkpoint true-unseen holdout1806，4 episodes x 20 steps。
- 方法：将 feature-support rows 过滤并去重为 replay-compatible `ranker_replacement_rows.csv`，再逐 row 单点替换 baseline action target，检验局部 return delta 与 action validity。
- 场景：seed702 cross-checkpoint true unseen holdout1806，episode 3 的 `blue_agent_4 Analyse public_access_zone_subnet_user_host_0 -> office_network_subnet_server_host_0`。
- Seed：train seed702；eval seed1806。
- 持续时间：未记录。
- 关键指标：导出 13 replacements，全部为 coarse `score_only`，semantic selected rows 0，reading=`negative_control_only_coarse_score_support`。single-intervention applied 13/13、clean 13、fallback_after_target 0、helpful 0、harmful 0、neutral 13、mean/min/max return delta 均为 0.0。
- 产物：`scripts/build_feature_support_replacements.py`、`tests/test_feature_support_replacement_builder.py`、`runs/m13_stage4_target_ranker_feature_support_replacements_score_only_seed702/`、`runs/m13_stage4_target_ranker_feature_support_single_intervention_score_only_seed702_1806/`
- 已更新文档：experiment_records、metrics、results_summary、ablation_plan、material passport、decision_log、task_board、roadmap、module_specs、testing_plan。
- 备注：这一步把 D080 中“score_only 过粗”的判断进一步用局部因果 replay 固化。13 条 clean support 全部可执行但全为 neutral，说明它最多是 score calibration 的候选特征，不能作为 hard selector、runtime gate 或 Stage 6 target head。
- 下一步：Stage 4 仍只能转向 policy/checkpoint-conditioned learned ranker、score calibration，或寻找 seed702 下真正正向的 target source；Stage 6 selective actor integration 继续禁止。

## 2026-05-30 01:25 Asia/Shanghai - m13-stage4-target-ranker-feature-support

- 类型：code/test/evaluation/debug
- 状态：已完成；feature-family support audit 进一步收紧跨 checkpoint 放权边界。
- 命令：`scripts/analyze_target_ranker_feature_support.py --ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703_history/target_ranker_rows.csv --candidate-rows runs/m13_stage4_target_ranker_transfer_profile_seed703_to_seed703_holdouts/target_ranker_transfer_candidate_rows.csv --out-dir runs/m13_stage4_target_ranker_feature_support_seed703_to_seed703_holdouts --target-mode single_helpful_only --overwrite`；同命令对 seed702 cross-checkpoint candidate rows 输出到 `runs/m13_stage4_target_ranker_feature_support_seed703_to_seed702_crosscheckpoint/`；`pytest -q tests/test_target_candidate_ranking_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_feature_support.py tests/test_evaluate_target_ranker_selector.py tests/test_target_ranker_replacement_builder.py`
- 配置：source 为 seed703 topk10 ep4 history-aware `target_ranker_rows.csv`；candidate rows 来自 `--signature all` transfer profile sweep，脚本先按 `run_label + slot_key + candidate_index` 去重。
- 方法：按 feature family 聚合源侧 `single_helpful_target` / `single_harmful_target`，再标注目标 candidate 的 `usable_positive_support`、`mixed_support`、`unsafe_support`、`neutral_only_support` 或 `no_source_support`。
- 场景：seed703 holdout true-unseen seeds1804/1805/1806；seed702 cross-checkpoint true-unseen seeds1804/1805/1806。
- Seed：source train seed703；target eval seeds1804/1805/1806；cross-checkpoint train seed702。
- 持续时间：未记录。
- 关键指标：seed703 holdouts raw candidate rows 115620、dedupe 后 7708；`score_only` clean usable 112、mixed 331，`role_score` clean 70、mixed 111、unsafe 13，`action_role_score` clean 68、mixed 57、unsafe 13。seed702 cross-checkpoint raw candidate rows 30780、dedupe 后 2052；所有带 agent/action/role/score/history 的语义 feature families clean usable 全 0；只有 `score_only` clean usable 13、mixed 257，且 clean rows 全是 seed1806 的同一 rank/score 桶 profile。
- 产物：`runs/m13_stage4_target_ranker_feature_support_seed703_to_seed703_holdouts/`、`runs/m13_stage4_target_ranker_feature_support_seed703_to_seed702_crosscheckpoint/`、`scripts/analyze_target_ranker_feature_support.py`、`tests/test_target_ranker_feature_support.py`
- 已更新文档：experiment_records、metrics、results_summary、ablation_plan、material passport、decision_log、task_board、roadmap、module_specs、testing_plan。
- 备注：该诊断说明 broader feature backoff 在 seed703 分布内能提供少量正向信号，但同时混入更多 mixed/unsafe；seed702 只有无语义的 `score_only` 桶有极少 clean support，不能作为 target selector 或 actor target head 放权依据。
- 下一步：不要继续堆 hard signatures；如果继续 target-ranker，应做 policy/checkpoint-conditioned learned ranker、score calibration，或先找到 seed702 下优于 Hetero baseline 的 source。

## 2026-05-30 01:12 Asia/Shanghai - m13-stage4-target-ranker-profile-transfer

- 类型：code / test / evaluation / debug
- 状态：已完成；扩展 transfer audit，新增 candidate-level profile rows/summary，用于解释 no-match baseline 中每个同 action-type alternative target 的 rank/score/role/history profile 是否命中源侧 positive/unsafe signature。不改 actor、训练或默认 selector。
- 代码变更：
  - `scripts/analyze_target_ranker_transfer.py`
  - `tests/test_target_ranker_transfer_analysis.py`
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_ranker_transfer.py tests/test_target_ranker_transfer_analysis.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_transfer_analysis.py tests/test_evaluate_target_ranker_selector.py`
  - 使用 `runs/m13_stage4_target_ranker_training_topk10_ep4_seed703_history/target_ranker_rows.csv` 对 seed703 holdouts 与 seed702 cross-checkpoint baseline logs 各运行 `scripts/analyze_target_ranker_transfer.py --signature all`。
- 配置：`target_mode=single_helpful_only`、`split_field=episode`、`allowed_action_types=Analyse,DeployDecoy`；新增输出 `target_ranker_transfer_candidate_rows.csv` 与 `target_ranker_transfer_candidate_summary.csv`。
- 场景：`unseen_seed_eval seeds1804/1805/1806`，各 baseline run 4 episodes x 20 steps。
- 持续时间：未记录。
- 关键指标：
  - Targeted tests：10 passed；py_compile 通过。
  - seed703 holdouts candidate profile 聚合：每个 signature 7708 candidate rows、912 eligible slots。`temporal_role_rank` usable candidate rows 48、unsafe 3；`exact_target_temporal` usable 15、unsafe 3；`role_rank` usable 302、unsafe 304；`role_rank_history` usable 285、unsafe 234。说明宽松 profile 可提高分布内 coverage，但混入大量 unsafe/conflict。
  - seed702 cross-checkpoint candidate profile 聚合：每个 signature 2052 candidate rows、228 eligible slots。所有 strict/relaxed/history signatures usable candidate rows 均为 0。只有 `action_role` unsafe 272、`temporal_action_role` unsafe 42；其余多为 no-source signature。
  - seed702 top no-source profile 集中在 `blue_agent_4 DeployDecoy office_network_subnet_server_host_2 -> public/admin user_host`，rank 多为 `rank_4_5` 或 `rank_gt5`，score delta 多为 `score_below_minus_0_20`；近邻 server_host alternatives 也多被宽 action-role signature 标为 unsafe，而非 usable。
- 产物：
  - `runs/m13_stage4_target_ranker_transfer_profile_seed703_to_seed703_holdouts/`
  - `runs/m13_stage4_target_ranker_transfer_profile_seed703_to_seed702_crosscheckpoint/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`ablation_plan.md`、`metrics.md`、`module_specs.md`、`testing_plan.md`。
- 备注：该诊断把 seed702 no-op 从 action-row level 进一步下钻到 candidate-profile level。当前不是 selector 漏选，而是当前 seed703 source 没有给 seed702 候选 profile 提供任何 usable positive signature。
- 下一步：不要继续堆 hard signatures。若继续 Stage 4 target-ranker，应改为 policy/checkpoint-conditioned learned ranker、score calibration、或先寻找 seed702 下真正正向的 target source；Stage 6 selective actor integration 继续禁止。

## 2026-05-30 01:00 Asia/Shanghai - m13-stage4-target-ranker-history-transfer

- 类型：code / test / evaluation / debug
- 状态：已完成；为 target candidate/ranker/selector 增加 previous-step recent target history 特征，并用 history-aware ranker rows 重跑 transfer coverage。默认 actor、训练和 target selector 行为不变；history signatures 只有在 ranker rows 含对应字段时才有意义。
- 代码变更：
  - `scripts/analyze_target_ranker_training_targets.py`
  - `scripts/analyze_target_candidate_ranking.py`
  - `scripts/analyze_target_ranker_transfer.py`
  - `scripts/evaluate.py`
  - `tests/test_target_candidate_ranking_analysis.py`
  - `tests/test_target_ranker_transfer_analysis.py`
  - `tests/test_evaluate_target_ranker_selector.py`
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_candidate_ranking.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703 --target-outcome-rows runs/m13_stage4_target_outcome_features_topk10_ep4_seed703/target_outcome_rows.csv --out-dir runs/m13_stage4_target_candidate_ranking_topk10_ep4_seed703_history --label target_candidate_ranking_topk10_ep4_seed703_history --top-action-field adjusted_top_actions --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_ranker_training_targets.py --candidate-rows runs/m13_stage4_target_candidate_ranking_topk10_ep4_seed703_history/target_candidate_rows.csv --out-dir runs/m13_stage4_target_ranker_training_topk10_ep4_seed703_history --label target_ranker_training_topk10_ep4_seed703_history --split-field episode --overwrite`
  - 对 seed703 holdouts 与 seed702 cross-checkpoint baseline logs 各运行 `scripts/analyze_target_ranker_transfer.py --signature all`，ranker rows 均为 `runs/m13_stage4_target_ranker_training_topk10_ep4_seed703_history/target_ranker_rows.csv`。
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_ranker_training_targets.py scripts/analyze_target_candidate_ranking.py scripts/analyze_target_ranker_transfer.py scripts/evaluate.py tests/test_target_candidate_ranking_analysis.py tests/test_target_ranker_transfer_analysis.py tests/test_evaluate_target_ranker_selector.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_candidate_ranking_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_ranker_transfer_analysis.py tests/test_evaluate_target_ranker_selector.py tests/test_target_ranker_replacement_builder.py`
- 配置：history features 使用每个 `(episode, step)` 之前的 action history；同一步内多 agent 不互相泄漏。新增 signatures：`history_target`、`agent_history_target`、`temporal_history_target`、`role_rank_history`。Transfer 使用 `target_mode=single_helpful_only`、`split_field=episode`、`allowed_action_types=Analyse,DeployDecoy`。
- 场景：`unseen_seed_eval seeds1804/1805/1806`，各 baseline run 4 episodes x 20 steps。
- 持续时间：未记录。
- 关键指标：
  - Targeted tests：17 passed；py_compile 通过；冲突标记扫描无命中。
  - Candidate rows：1658 rows、168 slots、mean candidates per slot 9.869、oracle logged top-k coverage 1.0、helpful slots 8、harmful slots 6。
  - Training-target single-helpful：`temporal_role_rank` 与 `exact_target_temporal` 仍是安全读法最干净的 split signal，selected 20、positive hits 7/8、unsafe selected 0、unknown 0；`history_target` / `agent_history_target` selected 14、positive hits 2/8、unsafe selected 2；`temporal_history_target` selected 20、positive hits 6/8、unsafe selected 1、unknown 5；`role_rank_history` selected 52、positive hits 6/8、unknown 21。
  - seed703 holdout transfer 聚合：每个 signature rows 1140、eligible 912。history variants 有非零分布内覆盖：`history_target` selected 34、unsafe skips 140；`agent_history_target` selected 34、unsafe skips 140；`temporal_history_target` selected 19、unsafe skips 2；`role_rank_history` selected 146、unsafe skips 234。原 `temporal_role_rank` selected 24、unsafe skips 3，`exact_target_temporal` selected 15、unsafe skips 3。
  - seed702 cross-checkpoint transfer 聚合：每个 signature rows 1140、eligible 228；history 与非 history signatures 全部 selected 0、usable matches 0。`action_type_filtered=912`，eligible target 仍集中在 seed702 policy 的 `blue_agent_4` 分布。
- 产物：
  - `runs/m13_stage4_target_candidate_ranking_topk10_ep4_seed703_history/`
  - `runs/m13_stage4_target_ranker_training_topk10_ep4_seed703_history/`
  - `runs/m13_stage4_target_ranker_transfer_history_seed703_to_seed703_holdouts/`
  - `runs/m13_stage4_target_ranker_transfer_history_seed703_to_seed702_crosscheckpoint/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`ablation_plan.md`、`metrics.md`、`module_specs.md`、`testing_plan.md`。
- 备注：recent target history 能提供分布内额外 coverage，但没有解决 seed702 的 policy/checkpoint distribution shift；源侧 history signatures 还会引入 known harmful 或 unknown selections。因此当前执行位置仍是 Stage 4 target-ranker validation / Stage 5 Hold，而不是 Stage 6 actor 放权。
- 下一步：若继续 target ranker，应做 policy/checkpoint-conditioned score calibration、寻找 seed702 下真正正向 source，或把 history 作为 learned model feature 而非 signature hard key；Stage 6 selective actor integration 继续禁止。

## 2026-05-30 00:39 Asia/Shanghai - m13-stage4-target-ranker-signature-sweep

- 类型：code / test / evaluation / debug
- 状态：已完成；扩展 target-ranker signature set，并让 transfer audit 支持 `--signature all` sweep。不改 actor、训练、mediator 或默认 selector 行为。
- 代码变更：
  - `scripts/analyze_target_ranker_training_targets.py`
  - `scripts/analyze_target_ranker_transfer.py`
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_ranker_transfer.py scripts/analyze_target_ranker_training_targets.py scripts/build_target_ranker_replacements.py scripts/evaluate.py tests/test_target_ranker_transfer_analysis.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_transfer_analysis.py tests/test_target_ranker_training_targets.py tests/test_target_ranker_replacement_builder.py tests/test_evaluate_target_ranker_selector.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_ranker_training_targets.py --candidate-rows runs/m13_stage4_target_candidate_ranking_topk10_ep4_seed703/target_candidate_rows.csv --out-dir runs/m13_stage4_target_ranker_training_topk10_ep4_seed703_signature_sweep --label target_ranker_training_topk10_ep4_seed703_signature_sweep --split-field episode --overwrite`
  - 对 seed703 holdouts 与 seed702 cross-checkpoint baseline logs 各运行 `scripts/analyze_target_ranker_transfer.py --signature all`，ranker rows 均为 `runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/target_ranker_rows.csv`。
- 配置：新增 diagnostic signatures：`action_role`、`agent_action_role`、`temporal_action_role`、`action_target`、`agent_action_target`、`temporal_action_target`、`agent_temporal_action_target`；保留原 `role_rank`、`temporal_role_rank`、`rank_score_role`、`exact_target_temporal`。Transfer 使用 `target_mode=single_helpful_only`、`split_field=episode`、`allowed_action_types=Analyse,DeployDecoy`。
- 场景：`unseen_seed_eval seeds1804/1805/1806`，各 baseline run 4 episodes x 20 steps。
- 持续时间：未记录。
- 关键指标：
  - Targeted tests：12 passed；py_compile 通过。
  - Training-target sweep：`exact_target_temporal` 与 `temporal_role_rank` 仍为 `split_signal_promising`，selected 20、positive hits 7/8、unsafe 0、unknown 0；`role_rank` selected 53 但 unknown 21，`rank_score_role` selected 33 但 unknown 3，`agent_temporal_action_target` / `temporal_action_target` selected 27 但 unknown 7；`action_role`、`action_target`、`agent_action_role`、`agent_action_target` positive hit 0。
  - seed703 holdout transfer sweep 聚合：每个 signature 总 rows 1140，eligible 912，candidate slots 912。`role_rank` selected 152 但 unsafe skips 304；`rank_score_role` selected 60、unsafe skips 70；`temporal_action_role` selected 60、unsafe skips 21；`temporal_role_rank` selected 24、unsafe skips 3；`exact_target_temporal` selected 15、unsafe skips 3。
  - seed702 cross-checkpoint transfer sweep 聚合：每个 signature 总 rows 1140，eligible 228，candidate slots 228，filtered 912；全部 11 个 signatures selected 0、usable matches 0。`action_role` 和 `temporal_action_role` 只命中 unsafe-conflict signatures，其余多为 no match。
- 产物：
  - `runs/m13_stage4_target_ranker_training_topk10_ep4_seed703_signature_sweep/`
  - `runs/m13_stage4_target_ranker_transfer_signature_sweep_seed703_to_seed703_holdouts/`
  - `runs/m13_stage4_target_ranker_transfer_signature_sweep_seed703_to_seed702_crosscheckpoint/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`ablation_plan.md`、`metrics.md`。
- 备注：宽松 role/target signature 能在 seed703 distribution 内增加触发量，但要么与 unsafe signature 冲突，要么选择 unknown candidate；迁移到 seed702 时仍完全 no-op。失败边界从“temporal/exact 太窄”收紧为“seed702 的 action/target distribution 与 seed703 source 没有可用正向 signature overlap”。
- 下一步：不应把宽松 signature 直接闭环部署。若继续 Stage 4 target ranker，应引入 policy/checkpoint-conditioned features、recent target history、candidate score calibration 或寻找 seed702 下正向 source；Stage 5 learned gate 与 Stage 6 selective actor integration 继续禁止。

## 2026-05-30 00:22 Asia/Shanghai - m13-stage4-target-ranker-transfer-coverage

- 类型：code / test / evaluation / debug
- 状态：已完成；新增离线 transfer coverage 诊断脚本，不改 actor、训练或 selector 行为。该脚本用于在 closed-loop eval 前检查 ranker rows 是否能在目标 baseline logs 中找到 eligible action rows、alternative targets 和 usable positive signatures。
- 代码变更：
  - `scripts/analyze_target_ranker_transfer.py`
  - `tests/test_target_ranker_transfer_analysis.py`
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_transfer_analysis.py tests/test_evaluate_target_ranker_selector.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_ranker_transfer.py tests/test_target_ranker_transfer_analysis.py`
  - 对 seed703 holdouts 与 seed702 cross-checkpoint baseline logs 各运行 temporal-role-rank / exact-target-temporal transfer audit，ranker rows 均为 `runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/target_ranker_rows.csv`。
- 配置：`target_mode=single_helpful_only`，`split_field=episode`，`allowed_action_types=Analyse,DeployDecoy`；baseline logs 分别为 seed703 holdout seeds1804/1805/1806 和 seed702 holdout seeds1804/1805/1806。
- 场景：`unseen_seed_eval seeds1804/1805/1806`，各 baseline run 4 episodes x 20 steps。
- 持续时间：未记录。
- 关键指标：
  - seed703 holdouts temporal：每 run 380 rows，eligible 304，candidate slots 304；selected rows 分别为 6/9/9，unsafe skips 3/0/0。
  - seed703 holdouts exact：eligible 同为 304；selected rows 分别为 6/6/3，unsafe skips 3/0/0。
  - seed702 cross-checkpoint temporal/exact：每 run 380 rows，eligible 76，candidate slots 76；selected rows 全为 0，usable signature matches 0，unsafe signature matches 0，unsafe skips 0。
  - seed702 cross-checkpoint 的 action-type filter 为 304/380，主要来自 `Monitor:168/304`、`AllowTrafficZone:76/304`、`Remove:60/304`；eligible rows 集中在 `blue_agent_4` 的 `DeployDecoy office_network_subnet_server_host_2` 与 `Analyse public_access_zone_subnet_user_host_0`，和 seed703 ranker 的 signatures 不重合。
- 产物：
  - `runs/m13_stage4_target_ranker_transfer_temporal_seed703_to_seed703_holdouts/`
  - `runs/m13_stage4_target_ranker_transfer_exact_seed703_to_seed703_holdouts/`
  - `runs/m13_stage4_target_ranker_transfer_temporal_seed703_to_seed702_crosscheckpoint/`
  - `runs/m13_stage4_target_ranker_transfer_exact_seed703_to_seed702_crosscheckpoint/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`ablation_plan.md`、`metrics.md`。
- 备注：该结果把 D074 的 selected=0 拆开了：seed702 不是没有 top-k alternatives，而是 action-type distribution 和 target signatures 已经变成另一种 policy/checkpoint 分布。仅靠 seed703 temporal/exact signature 不能迁移。
- 下一步：若继续 target ranker，应优先做 policy/checkpoint-conditioned signatures、recent target history、candidate score calibration 或 responsibility-order features；在 transfer coverage 出现非零 usable match 并通过 closed-loop safety/return 前，Stage 5 learned gate 与 Stage 6 selective actor integration 继续禁止。

## 2026-05-30 00:11 Asia/Shanghai - m13-stage4-target-ranker-seed702-source1804-negative

- 类型：evaluation / debug
- 状态：已完成；不改代码，不重训。按 cross-checkpoint 负检验的下一步，尝试为 seed702 checkpoint 生成 train-seed-specific target-outcome/ranker source；结果为负，因此不继续 single-intervention、ranker-training 或 closed-loop holdout。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_dynamic_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1804 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode same --action-selection-topk 10 --record-intents --run-id m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_holdout1804_unseen_seed702 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_rank_gap.py --baseline runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed702 --candidate runs/m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_holdout1804_unseen_seed702 --label dynamic_target_oracle_topk10_ep4_seed702_source1804 --out-dir runs/m13_stage4_target_oracle_probe_topk10_ep4_seed702_source1804 --overwrite`
- 配置：baseline 为 seed702 Stage 4 confirm checkpoint 的 action-responsibility topk10 ep4 true-unseen seed1804 eval；candidate 为 seed702 dynamic confirm checkpoint，同 seed1804、topk10、4 episodes。
- 场景：`unseen_seed_eval seed1804`，4 episodes x 20 steps。
- 持续时间：未记录。
- 关键指标：
  - Hetero baseline mean return -30.0，episode returns `[-55, -40, -25, 0]`，safety/traffic-control failure 为 0。
  - Dynamic candidate source mean return -78.75，episode returns `[-150, -50, 0, -115]`，safety/traffic-control failure 为 0，traffic-control rate 0.2。
  - Target rank-gap 只有 14 rows，`same_intent_rate=1.0`，`candidate_target_in_topk_rate=0.0`，reading 为 `target_drift_not_explained_by_logged_topk`。
  - 14/14 target drift 都是 `blue_agent_4` 的 `Analyse: public_access_zone_subnet_user_host_0 -> admin_network_subnet_server_host_1`。
- 产物：
  - `runs/m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_holdout1804_unseen_seed702/`
  - `runs/m13_stage4_target_oracle_probe_topk10_ep4_seed702_source1804/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`ablation_plan.md`、`metrics.md`。
- 备注：这是 seed702 train-seed-specific source 的负检验。dynamic candidate 在该 holdout seed 上明显差于 Hetero baseline，且 candidate target 不在 baseline logged top-10；因此它不能作为“更优 target oracle”，也不应生成 target ranker rows 进入 closed-loop selector。
- 下一步：不要用该 source 训练 ranker。若继续 Stage 4 target-ranking，应改为 policy/checkpoint-conditioned signatures、recent target history / candidate score calibration，或先找到 seed702 下确实优于 Hetero baseline 的 target source；Stage 5 learned gate 和 Stage 6 selective actor integration 继续禁止。

## 2026-05-29 23:59 Asia/Shanghai - m13-stage4-target-ranker-cross-checkpoint-seed702

- 类型：evaluation / generalization / debug
- 状态：已完成；不改代码，不重训，把 seed703 topk10 ep4 `target_ranker_rows.csv` 直接迁移到 seed702 Stage 4 confirm checkpoint，检查 target-ranker selector 是否跨 train checkpoint 有效。
- 命令：对 seeds 1804/1805/1806 各运行 baseline、`--target-ranker-signature temporal_role_rank`、`--target-ranker-signature exact_target_temporal` 三个 `scripts/evaluate.py` 评估；共同参数为 `--checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 4 --episode-steps 20 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --action-selection-topk 10 --record-intents`。
- 配置：frozen seed702 Stage 4 confirm20 checkpoint；actor `graph_mode=dynamic`，critic `hetero_entity_v2`；target ranker 目标为 `single_helpful_only`，ranker rows 来自 seed703 `runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/target_ranker_rows.csv`。
- 场景：`unseen_seed_eval seed1804/1805/1806`，各 4 episodes x 20 steps。
- 持续时间：未记录。
- 关键指标：
  - seed1804：baseline / temporal / exact 均为 mean -30.00，returns `[-55, -40, -25, 0]`。
  - seed1805：baseline / temporal / exact 均为 mean -16.25，returns `[-40, -25, 0, 0]`。
  - seed1806：baseline / temporal / exact 均为 mean -17.50，returns `[-25, 0, 0, -45]`。
  - 三 seed 聚合 baseline / temporal / exact 均为 -21.25。Temporal/exact 均 selected 0、unsafe skips 0；每个 selector run 的 reason 均为 `action_type_filtered=304`、`no_matching_signature=76`。所有 run 的 invalid、mediator、mission-critical block 均为 0，traffic-control rate 为 0.2。
- 产物：
  - `runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed702/`
  - `runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_target_ranker_temporal_seed702/`
  - `runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1804_target_ranker_exact_seed702/`
  - `runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1805_unseen_seed702/`
  - `runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1805_target_ranker_temporal_seed702/`
  - `runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1805_target_ranker_exact_seed702/`
  - `runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_unseen_seed702/`
  - `runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_target_ranker_temporal_seed702/`
  - `runs/m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout1806_target_ranker_exact_seed702/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`ablation_plan.md`、`metrics.md`。
- 备注：这是一个安全但负面的 cross-checkpoint 结果。seed703 target-ranker signatures 没有迁移到 seed702 checkpoint 的 action/target distribution；selector 没有造成 harm，但也完全没有 intervention。
- 下一步：不能把 seed703 temporal ranker 视作跨 train seed Go。下一步应生成 seed702 自身 target-outcome/ranker source，或加入 recent target history、candidate score calibration、policy/checkpoint-conditioned signatures，再做 cross-ranker-source validation；Stage 6 继续禁止。

## 2026-05-29 23:36 Asia/Shanghai - m13-stage4-target-ranker-holdout1805-1806-selector-seed703

- 类型：evaluation / generalization / debug
- 状态：已完成；不改代码，不重训，继续用 seed1803 topk10 ep4 的 `target_ranker_rows.csv` 在 true-unseen holdout eval seeds 1805/1806 上复核 target selector 泛化。
- 命令：对 seed1805 与 seed1806 各运行 baseline、`--target-ranker-signature temporal_role_rank`、`--target-ranker-signature exact_target_temporal` 三个 `scripts/evaluate.py` 评估；共同参数为 `--checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 4 --episode-steps 20 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --action-selection-topk 10 --record-intents`。
- 配置：frozen seed703 init-fix checkpoint；actor `graph_mode=dynamic`，critic `hetero_entity_v2`；target ranker 目标为 `single_helpful_only`，ranker rows 来自 `runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/target_ranker_rows.csv`。
- 场景：`unseen_seed_eval seed1805/1806`，各 4 episodes x 20 steps。
- 持续时间：未记录。
- 关键指标：
  - seed1805：baseline returns `[-20, -10, -25, -30]`，mean -21.25；temporal returns `[0, -10, -25, 0]`，mean -8.75，selected 21，unsafe skips 36；exact returns `[0, -10, -25, -30]`，mean -16.25，selected 14，unsafe skips 11。
  - seed1806：baseline returns `[-10, -25, -30, -50]`，mean -28.75；temporal returns `[-10, -25, 0, -15]`，mean -12.50，selected 21，unsafe skips 30；exact returns `[-10, -25, -30, -50]`，mean -28.75，selected 7，unsafe skips 6。
  - 三个 holdout seeds 1804/1805/1806 聚合：baseline mean -22.08；temporal mean -10.83，delta +11.25，selected 56，unsafe skips 93；exact mean -18.75，delta +3.33，selected 35，unsafe skips 30。所有 run 的 invalid、mediator、mission-critical block、traffic-control 均为 0。
- 产物：
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1805_unseen_seed703/`
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1805_target_ranker_temporal_seed703/`
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1805_target_ranker_exact_seed703/`
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1806_unseen_seed703/`
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1806_target_ranker_temporal_seed703/`
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1806_target_ranker_exact_seed703/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`ablation_plan.md`、`metrics.md`。
- 备注：temporal-role-rank 在三个 holdout seeds 上均改善且 safety/traffic 干净；exact-target-temporal 在 seed1806 退化为 no-op，说明 exact signature 过窄或泛化不足。该结果支持继续 temporal/richer feature 路线，但仍不是跨 train seed、训练期 gate 或 actor action-head Go。
- 下一步：优先做跨 train seed / cross-ranker-source 验证，或加入 recent target history、candidate score calibration 与 responsibility-order features；Stage 6 selective actor integration 继续禁止。

## 2026-05-29 23:17 Asia/Shanghai - m13-stage4-target-ranker-holdout1804-selector-seed703

- 类型：evaluation / generalization / debug
- 状态：已完成；不改代码，不重训，用 seed1803 topk10 ep4 的 `target_ranker_rows.csv` 在新的 true-unseen eval seed1804 上复核 evaluation-only target selector 是否仍能改善 return 且不引入 safety/traffic 风险。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1804 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --action-selection-topk 10 --record-intents --run-id m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1804 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --action-selection-topk 10 --record-intents --target-ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/target_ranker_rows.csv --target-ranker-target-mode single_helpful_only --target-ranker-signature temporal_role_rank --target-ranker-split-field episode --run-id m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1804_target_ranker_temporal_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1804 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --action-selection-topk 10 --record-intents --target-ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/target_ranker_rows.csv --target-ranker-target-mode single_helpful_only --target-ranker-signature exact_target_temporal --target-ranker-split-field episode --run-id m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1804_target_ranker_exact_seed703 --overwrite`
- 配置：frozen seed703 init-fix checkpoint；actor `graph_mode=dynamic`，critic `hetero_entity_v2`；`intent_selection_mode=action_responsibility`、margin `0.12`、`action_selection_topk=10`；target ranker 目标为 `single_helpful_only`，ranker rows 仍来自 seed1803 topk10 ep4。
- 场景：`unseen_seed_eval seed1804`，4 episodes x 20 steps。
- 持续时间：未记录。
- 关键指标：baseline episode returns 为 `[-10, -20, -10, -25]`，mean -16.25。temporal-role-rank selector returns 为 `[-10, 0, -10, -25]`，mean -11.25；exact-target-temporal selector returns 同为 `[-10, 0, -10, -25]`，mean -11.25。两者 invalid、mediator、mission-critical、traffic-control 均为 0。两个 selector run 各 380 action-selection rows、target-ranker selected 14 rows；temporal unsafe skips 27，candidate target 为 `restricted_zone_a_subnet_user_host_2` 13 次和 `restricted_zone_a_subnet_user_host_8` 1 次；exact unsafe skips 13，candidate target 为 `restricted_zone_a_subnet_user_host_2` 14 次。
- 产物：
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed703/`
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1804_target_ranker_temporal_seed703/`
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1804_target_ranker_exact_seed703/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`ablation_plan.md`、`metrics.md`。
- 备注：这是第一个 eval-seed holdout closed-loop 复核，说明 seed1803 ranker signatures 没有立即过拟合同一 eval seed。但它仍共享同一 train checkpoint 和 ranker training source，不能视为跨 train seed Go。
- 下一步：继续做更多 holdout/cross-train seed，或为 target ranker 增加 recent target history / richer candidate feature；Stage 6 selective actor integration 继续禁止。

## 2026-05-29 23:03 Asia/Shanghai - m13-stage4-target-ranker-closed-loop-selector-topk10-ep4-seed703

- 类型：code / test / evaluation / debug
- 状态：已完成；新增默认关闭的 evaluation-only target-ranker selector，把 topk10 ep4 `target_ranker_rows.csv` 中的 split signature signals 接入 `scripts/evaluate.py` 的 action selection path，只在传入 `--target-ranker-rows` 时替换同 action-type target。
- 代码变更：
  - `scripts/evaluate.py`：新增 `--target-ranker-rows`、`--target-ranker-target-mode`、`--target-ranker-signature`、`--target-ranker-split-field`、`--target-ranker-allowed-action-types`；selector 默认关闭，默认 action-type 白名单为 `Analyse,DeployDecoy`；按当前 episode 做 leave-one-split，当前 split 不存在时用 all rows；命中 unsafe signature 时跳过候选，并把 `target_ranker_*` 诊断字段写入 action-selection 日志。
  - `tests/test_evaluate_target_ranker_selector.py`：覆盖 leave-one-split signature match、positive/unsafe signature conflict suppress、action-type filter。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest tests/test_evaluate_target_ranker_selector.py tests/test_target_ranker_training_targets.py tests/test_target_ranker_replacement_builder.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1803 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --action-selection-topk 10 --record-intents --target-ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/target_ranker_rows.csv --target-ranker-target-mode single_helpful_only --target-ranker-signature temporal_role_rank --target-ranker-split-field episode --run-id m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_target_ranker_temporal_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1803 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --action-selection-topk 10 --record-intents --target-ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/target_ranker_rows.csv --target-ranker-target-mode single_helpful_only --target-ranker-signature exact_target_temporal --target-ranker-split-field episode --run-id m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_target_ranker_exact_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest tests/test_evaluate_relation_replacement_safety.py tests/test_evaluate_relation_context_snapshot.py tests/test_evaluate_target_ranker_selector.py`
- 配置：frozen seed703 init-fix checkpoint；actor `graph_mode=dynamic`，critic `hetero_entity_v2`；`intent_selection_mode=action_responsibility`、margin `0.12`、`action_selection_topk=10`；target ranker 目标为 `single_helpful_only`。
- 场景：`unseen_seed_eval seed1803`，4 episodes x 20 steps。
- 持续时间：未记录。
- 关键指标：baseline topk10 ep4 return 为 -15.0。temporal-role-rank selector mean return -10.0，exact-target-temporal selector mean return -10.0；两者 invalid、mediator、mission-critical、traffic-control 均为 0。两个 closed-loop eval 的 action-selection 日志各 380 rows，其中 target-ranker selected 21 rows；temporal candidate targets 为 `restricted_zone_a_subnet_user_host_2` 20 次、`restricted_zone_a_subnet_user_host_8` 1 次，unsafe signature skips 36；exact candidate target 为 `restricted_zone_a_subnet_user_host_2` 21 次，unsafe signature skips 15。
- 产物：
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_target_ranker_temporal_seed703/`
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_target_ranker_exact_seed703/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`testing_plan.md`、`module_specs.md`、`ablation_plan.md`、`metrics.md`。
- 备注：这是 closed-loop evaluation-only selector，不是训练期 actor target head。它复用同一 seed703/topk10 ep4 的 ranker rows，因此判定只能从 open-loop Go-to-validate 升级为 closed-loop Go-to-cross-seed。
- 下一步：优先做 holdout/cross-seed target-ranker rows 与 recent target history / richer candidate features；通过前继续禁止 Stage 6 selective actor integration 和 HGT/R-GCN-lite。

## 2026-05-29 22:41 Asia/Shanghai - m13-stage4-target-ranker-replay-topk10-ep4-seed703

- 类型：code / test / evaluation / debug
- 状态：已完成；新增 split target-ranker replacement exporter，把 offline ranker 的 leave-one-episode selections 转成 `audit_relation_filtered_replacement_replay.py` 可执行的 target replacement rows，并对 topk10 ep4 的 temporal-role 与 exact-target 两个 single-helpful ranker 做 open-loop replay 复核。
- 代码变更：
  - `scripts/build_target_ranker_replacements.py`：读取 `target_ranker_rows.csv`，按 `target_mode`、signature 和 split field 复现 ranker selections，输出 replacement rows、decision rows、split/overall summary 和 Markdown audit。
  - `tests/test_target_ranker_replacement_builder.py`：覆盖 ranker replacement row 生成、positive selection 和 unknown selection hold 判定。
  - `scripts/audit_relation_filtered_replacement_replay.py`：新增 `--include-all-baseline-episodes`，让 replay summary 可把没有 replacement 的 baseline episodes 计入均值，避免只统计 target episodes。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_training_targets.py tests/test_relation_filtered_replacement_replay.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/build_target_ranker_replacements.py --ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/target_ranker_rows.csv --out-dir runs/m13_stage4_target_ranker_replacements_topk10_ep4_temporal_seed703 --label target_ranker_replacements_topk10_ep4_temporal_seed703 --target-mode single_helpful_only --policy split_signature_ranker --signature temporal_role_rank --split-field episode --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_filtered_replacement_replay.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703 --replacement-rows runs/m13_stage4_target_ranker_replacements_topk10_ep4_temporal_seed703/ranker_replacement_rows.csv --signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --out-dir runs/m13_stage4_target_ranker_replay_topk10_ep4_temporal_seed703 --seed 1803 --episode-steps 20 --eval-scenario unseen_seed_eval --label target_ranker_replay_topk10_ep4_temporal_seed703 --include-all-baseline-episodes --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/build_target_ranker_replacements.py --ranker-rows runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/target_ranker_rows.csv --out-dir runs/m13_stage4_target_ranker_replacements_topk10_ep4_exact_seed703 --label target_ranker_replacements_topk10_ep4_exact_seed703 --target-mode single_helpful_only --policy split_signature_ranker --signature exact_target_temporal --split-field episode --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_filtered_replacement_replay.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703 --replacement-rows runs/m13_stage4_target_ranker_replacements_topk10_ep4_exact_seed703/ranker_replacement_rows.csv --signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --out-dir runs/m13_stage4_target_ranker_replay_topk10_ep4_exact_seed703 --seed 1803 --episode-steps 20 --eval-scenario unseen_seed_eval --label target_ranker_replay_topk10_ep4_exact_seed703 --include-all-baseline-episodes --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_replacement_builder.py tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_target_outcome_feature_analysis.py tests/test_target_rank_gap_analysis.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_filtered_replacement_replay.py`
- 场景：`unseen_seed_eval seed1803`，4 episodes x 20 steps；baseline 为 `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703/`，replacement rows 来自 topk10 ep4 target-ranker output。
- 关键指标：temporal-role-rank 与 exact-target-temporal 两个 ranker 产物一致：168 slots 中 selected 20 rows，positive target hits 7/8，unsafe selected 0，unknown selected 0，neutral oracle selected 13。4-episode open-loop replay 中 applied 20/20、fallback 0、suppressed 0、unknown-safe prior 20、mean filtered return delta +5.0、min 0、max +20；safety/invalid/traffic-control 仍为 0。
- 判定：这是 Stage 4 target-ranker 的 replay 小门正向信号：从 offline labels 进入了可执行 replacement replay，且没有立刻引入 known harmful、fallback 或 safety/traffic 问题。但它仍是 seed703 true unseen 的 open-loop target replay，不是 closed-loop actor nor multi-seed Go；Stage 6 selective actor integration 继续禁止。
- 产物：
  - `runs/m13_stage4_target_ranker_replacements_topk10_ep4_temporal_seed703/`
  - `runs/m13_stage4_target_ranker_replay_topk10_ep4_temporal_seed703/`
  - `runs/m13_stage4_target_ranker_replacements_topk10_ep4_exact_seed703/`
  - `runs/m13_stage4_target_ranker_replay_topk10_ep4_exact_seed703/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`testing_plan.md`、`module_specs.md`、`ablation_plan.md`、`metrics.md`。
- 下一步：把该 ranker 从 open-loop replay 推向更严格验证：跨 seed / holdout episode，或把 replacement decision 做成 evaluation-only target selector，并继续保持 actor action head 关闭。

## 2026-05-29 22:26 Asia/Shanghai - m13-stage4-target-topk10-ep4-outcome-seed703

- 类型：evaluation / debug
- 状态：已完成；不改策略、不改训练，沿用 `action_selection_topk=10` coverage 口径，把 seed703 true unseen 的 target-oracle、single-intervention 和 batch replay 从 2 episodes 扩到 4 episodes，检查 ranker No-Go 是否主要来自 outcome 样本量不足。
- 代码变更：无。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1803 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --action-selection-topk 10 --record-intents --run-id m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_dynamic_advnorm_vcoef01_confirm20_seed703/checkpoint.pt --episodes 4 --episode-steps 20 --seed 1803 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode same --action-selection-topk 10 --record-intents --run-id m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_unseen_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_rank_gap.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703 --candidate runs/m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_unseen_seed703 --label dynamic_target_oracle_topk10_ep4 --out-dir runs/m13_stage4_target_oracle_probe_topk10_ep4_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_single_intervention.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703 --candidate runs/m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_unseen_seed703 --replacement-rows runs/m13_stage4_target_oracle_probe_topk10_ep4_seed703/target_replacement_rows.csv --out-dir runs/m13_stage4_target_oracle_single_intervention_topk10_ep4_seed703 --seed 1803 --episode-steps 20 --eval-scenario unseen_seed_eval --label dynamic_target_oracle_single_topk10_ep4 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_filtered_replacement_replay.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703 --candidate runs/m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_unseen_seed703 --replacement-rows runs/m13_stage4_target_oracle_probe_topk10_ep4_seed703/target_replacement_rows.csv --signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --out-dir runs/m13_stage4_target_oracle_batch_replay_topk10_ep4_seed703 --seed 1803 --episode-steps 20 --eval-scenario unseen_seed_eval --label dynamic_target_oracle_batch_topk10_ep4 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_outcome_features.py --rank-rows runs/m13_stage4_target_oracle_probe_topk10_ep4_seed703/target_rank_rows.csv --single-rows runs/m13_stage4_target_oracle_single_intervention_topk10_ep4_seed703/single_intervention_rows.csv --batch-rows runs/m13_stage4_target_oracle_batch_replay_topk10_ep4_seed703/filtered_replay_rows.csv --out-dir runs/m13_stage4_target_outcome_features_topk10_ep4_seed703 --label target_outcome_features_topk10_ep4_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_candidate_ranking.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703 --target-outcome-rows runs/m13_stage4_target_outcome_features_topk10_ep4_seed703/target_outcome_rows.csv --out-dir runs/m13_stage4_target_candidate_ranking_topk10_ep4_seed703 --label target_candidate_ranking_topk10_ep4_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_ranker_training_targets.py --candidate-rows runs/m13_stage4_target_candidate_ranking_topk10_ep4_seed703/target_candidate_rows.csv --out-dir runs/m13_stage4_target_ranker_training_topk10_ep4_seed703 --label target_ranker_training_topk10_ep4_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_target_outcome_feature_analysis.py tests/test_target_rank_gap_analysis.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_filtered_replacement_replay.py`
- 场景：`unseen_seed_eval seed1803`，4 episodes x 20 steps；baseline 为 init-fix Hetero action_resp012 topk10，candidate target source 为同 seed dynamic topk10。
- 关键指标：Hetero topk10 ep4 return -15.0，dynamic topk10 ep4 return -5.0；两者 safety failure、invalid、mediator、mission-critical 和 traffic-control 均为 0。target-rank 诊断为 168 rows，candidate target in top-k rate 1.0，mean rank 2.571。single-intervention 为 8 helpful / 6 harmful / 154 neutral，mean delta -0.238；batch replay 168/168 applied，fallback 0，mean filtered return delta +8.75，episode delta 为 `0:+15, 1:0, 2:+20, 3:0`。
- Ranker 读数：candidate ranking 生成 1658 rows，oracle logged top-k coverage 168/168，single helpful logged 8、single harmful logged 6、batch-positive safe logged 75。`single_helpful_only` 的 temporal-role-rank 与 exact-target-temporal split ranker selection rate 0.119，positive hit 7/8，unsafe selected 0，unknown selected 0，reading 为 `split_signal_promising`；但 batch-positive safe 模式会选择 121-135 个 slots，并带来 9-25 个 unknown selected，仍是 `hold_selects_unverified_candidate`。
- 判定：topk10 + 4 episodes 证明 target outcome 数据量增加后，offline ranker 已出现可学习信号；但它仍不是 closed-loop Go。可继续做 split validation、更强 candidate/history features 或跨 seed703/702 target outcome 复核；不能把 batch-positive 或 dynamic target oracle 直接接进 actor，Stage 6 selective actor integration 仍禁止。
- 产物：
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703/`
  - `runs/m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_unseen_seed703/`
  - `runs/m13_stage4_target_oracle_probe_topk10_ep4_seed703/`
  - `runs/m13_stage4_target_oracle_single_intervention_topk10_ep4_seed703/`
  - `runs/m13_stage4_target_oracle_batch_replay_topk10_ep4_seed703/`
  - `runs/m13_stage4_target_outcome_features_topk10_ep4_seed703/`
  - `runs/m13_stage4_target_candidate_ranking_topk10_ep4_seed703/`
  - `runs/m13_stage4_target_ranker_training_topk10_ep4_seed703/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`testing_plan.md`、`ablation_plan.md`、`metrics.md`。
- 下一步：先做 episode/seed split 的 target-ranker validation 与 richer history feature 诊断；Stage 5 learned gate 和 Stage 6 actor action head 继续 Hold。

## 2026-05-29 22:11 Asia/Shanghai - m13-stage4-target-topk10-coverage-seed703

- 类型：evaluation / debug
- 状态：已完成；不改策略、不改训练，只把同一 frozen action-responsibility baseline 的 `action_selection_topk` 从 3 扩到 10，检查 target candidate coverage 是否是 ranker No-Go 主因。
- 代码变更：无。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 2 --episode-steps 20 --seed 1803 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --action-selection-topk 10 --record-intents --run-id m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_unseen_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_candidate_ranking.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_unseen_seed703 --target-outcome-rows runs/m13_stage4_target_outcome_features_seed703/target_outcome_rows.csv --out-dir runs/m13_stage4_target_candidate_ranking_topk10_seed703 --label target_candidate_ranking_topk10_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_ranker_training_targets.py --candidate-rows runs/m13_stage4_target_candidate_ranking_topk10_seed703/target_candidate_rows.csv --out-dir runs/m13_stage4_target_ranker_training_topk10_seed703 --label target_ranker_training_topk10_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py`
- 场景：`unseen_seed_eval seed1803`，同一 checkpoint / action_resp012 selection path，只扩展 action-selection 日志 top-k。
- 关键指标：evaluation return 仍为 -15.0，safety failure 0，traffic-control 0。topk10 candidate audit 中 84/84 oracle target 均在 logged top-k，missing oracle 为 0，candidate rows 从 270 增到 821。ranker audit 中 single helpful logged target 从 1 增到 4，helpful missing 从 3 降到 0，harmful logged 仍为 4，batch-positive safe logged 为 36。
- 判定：coverage repair 成功，但 outcome-aware ranker 仍 No-Go。episode split 下所有 signature ranker positive hit 仍为 0，unsafe selected 为 0；正向 target/outcome 主要集中在 episode0，episode1 训练折没有正样本可泛化。下一步不是 Stage 6，而是扩大 outcome 数据：更多 episodes/seeds 的 target-oracle/topk10 replay，或补采样候选的 single-intervention 结果。
- 产物：
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_unseen_seed703/`
  - `runs/m13_stage4_target_candidate_ranking_topk10_seed703/`
  - `runs/m13_stage4_target_ranker_training_topk10_seed703/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`testing_plan.md`、`ablation_plan.md`、`metrics.md`。
- 下一步：用 topk10 作为新 coverage 口径，补充 target outcome 数据量，而不是把 ranker 接入 actor。

## 2026-05-29 22:00 Asia/Shanghai - m13-stage4-target-ranker-training-seed703

- 类型：code / test / evaluation / debug
- 状态：已完成；新增 outcome-aware target ranker training target 诊断。它把 candidate-level rows 转成 slot-wise `keep baseline` / `select logged candidate` 标签，并用 leave-one-episode-out signature ranker 检查是否能在不命中 known harmful 的前提下恢复正向 target。
- 代码变更：
  - `scripts/analyze_target_ranker_training_targets.py`：输出 `target_ranker_rows.csv`、slot/dataset/split/policy summary 和 Markdown audit。
  - `tests/test_target_ranker_training_targets.py`：覆盖 logged/missing target 标签、harmful conflict 和 split signature ranker 统计。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_training_targets.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_ranker_training_targets.py --candidate-rows runs/m13_stage4_target_candidate_ranking_seed703/target_candidate_rows.csv --out-dir runs/m13_stage4_target_ranker_training_seed703 --label target_ranker_training_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_ranker_training_targets.py tests/test_target_candidate_ranking_analysis.py tests/test_target_outcome_feature_analysis.py tests/test_target_rank_gap_analysis.py tests/test_policy_gap_analysis.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py`
- 场景：`unseen_seed_eval seed1803`，输入为 `runs/m13_stage4_target_candidate_ranking_seed703/target_candidate_rows.csv`。
- 关键指标：84 slots；single helpful logged target 1，single helpful missing oracle 3，single harmful logged target 4；batch-positive safe logged target 25、missing 11。`single_helpful_only` 的 oracle upper bound 只能选 1/84；episode-split signature rankers 对 single 和 batch modes 的 positive hit 都是 0，unsafe selected 都是 0。
- 判定：No-Go，不应把 logged-candidate ranker 直接闭环。当前正向单步标签过稀疏，且 3/4 helpful oracle 不在 logged top-k；batch-positive 标签主要是 episode-level 组合信号，在 episode split 中只泛化到 neutral oracle rows，不能证明收益。下一步应扩展候选生成/top-k 或补充更多反事实 outcome 数据，再做 target ranker。
- 产物：
  - `runs/m13_stage4_target_ranker_training_seed703/target_ranker_rows.csv`
  - `runs/m13_stage4_target_ranker_training_seed703/target_ranker_slot_summary.csv`
  - `runs/m13_stage4_target_ranker_training_seed703/target_ranker_dataset_summary.csv`
  - `runs/m13_stage4_target_ranker_training_seed703/target_ranker_split_summary.csv`
  - `runs/m13_stage4_target_ranker_training_seed703/target_ranker_policy_summary.csv`
  - `runs/m13_stage4_target_ranker_training_seed703/target_ranker_training_audit.md`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`testing_plan.md`、`module_specs.md`、`ablation_plan.md`、`metrics.md`。
- 下一步：优先做 target candidate coverage repair，例如评估 `adjusted_top_actions` top-k 扩展、action target hints/recent target history，或对 missing helpful oracle 做更小规模反事实候选补采样；Stage 5/6 继续 Hold。

## 2026-05-29 21:42 Asia/Shanghai - m13-stage4-target-candidate-ranking-seed703

- 类型：code / test / evaluation / debug
- 状态：已完成；新增 candidate-level target-ranking analyzer。它把每个 target drift slot 的 baseline `adjusted_top_actions` 展开为候选目标表，并标出 dynamic oracle target 是否已在 logged top-k、是否需要补成 missing oracle，以及简单 target ranking policies 会命中哪些 known helpful/harmful oracle row。结论：logged top-k 有较高候选覆盖，但简单 ranking policy 会同时命中 harmful；Stage 4 继续 target-ranking/outcome-aware 诊断，Stage 5/6 仍 Hold。
- 代码变更：
  - `scripts/analyze_target_candidate_ranking.py`：读取 baseline `action_selection.jsonl` 和 `target_outcome_rows.csv`，输出 `target_candidate_rows.csv`、`target_candidate_summary.csv`、`target_candidate_policy_summary.csv` 和 Markdown audit。
  - `tests/test_target_candidate_ranking_analysis.py`：覆盖 logged oracle、missing oracle 补行、candidate metadata、coverage summary 和 simple policy oracle-hit 统计。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_candidate_ranking_analysis.py tests/test_target_outcome_feature_analysis.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_candidate_ranking.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_unseen_seed703 --target-outcome-rows runs/m13_stage4_target_outcome_features_seed703/target_outcome_rows.csv --out-dir runs/m13_stage4_target_candidate_ranking_seed703 --label target_candidate_ranking_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_candidate_ranking.py tests/test_target_candidate_ranking_analysis.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_candidate_ranking_analysis.py tests/test_target_outcome_feature_analysis.py tests/test_target_rank_gap_analysis.py tests/test_policy_gap_analysis.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py`
- 场景：`unseen_seed_eval seed1803`，baseline 为 `action_responsibility margin=0.12` 的 init-fix Hetero；target/outcome 来自上一轮 `runs/m13_stage4_target_outcome_features_seed703/target_outcome_rows.csv`。
- 关键指标：

| 指标 | 数值 | 读法 |
| --- | ---: | --- |
| target drift slots | 84 | 与上一轮 target-outcome rows 对齐 |
| candidate rows | 270 | 平均每 slot 3.214 个候选 |
| mean logged candidates per slot | 3.000 | 当前日志通常只有 top-3 |
| oracle in logged top-k | 66/84 = 0.786 | 多数 oracle target 已可被 logged candidate set 覆盖 |
| missing oracle added | 18 | 仍有 21.4% oracle target 不在 logged top-k，不能部署式选择 |
| top_logged_alternative oracle hit | 58/84 = 0.690 | 简单 rank-2/3 替代能恢复很多 oracle，但混入 harmful |
| user_host_logged_alternative oracle hit | 52/84 = 0.619 | user-host 偏好不能避开 harmful |
| server_to_user_logged oracle hit | 45/84 = 0.536 | 全部为 neutral，不能解释 helpful/harmful target choice |

- policy 读法：
  - `keep_baseline` 的 oracle hit 为 0，是安全但不修复 target drift 的 no-op。
  - `top_logged_alternative` 命中 58 个 oracle rows，但包含 1 helpful、4 harmful、53 neutral，mean hit single delta -2.5。
  - `user_host_logged_alternative` 命中 52 个 oracle rows，仍包含 2 harmful、1 helpful。
  - `oracle_if_logged_else_baseline` 命中 66 个 oracle rows，但也包含全部 4 个 harmful rows。
  - `oracle_target_upper_bound` 命中 84 个 rows，是不可部署上限；它需要知道 logged top-k 外的 18 个 missing oracle target。
- 判定：candidate set 覆盖足以支持 target-ranking learner 的离线数据构造，但 simple ranking policy 不足以部署。下一步应做 outcome-aware target ranker：在 logged candidates 内学习何时替换、替换到哪个 target，以及何时保持 baseline；missing-oracle 只能作为上限/数据覆盖缺口，不应被当作可执行候选。Stage 5 learned gate、Stage 6 selective actor integration 和 HGT/R-GCN 继续暂停。
- 产物：
  - `runs/m13_stage4_target_candidate_ranking_seed703/target_candidate_rows.csv`
  - `runs/m13_stage4_target_candidate_ranking_seed703/target_candidate_summary.csv`
  - `runs/m13_stage4_target_candidate_ranking_seed703/target_candidate_policy_summary.csv`
  - `runs/m13_stage4_target_candidate_ranking_seed703/target_candidate_ranking_audit.md`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`testing_plan.md`、`module_specs.md`、`ablation_plan.md`、`metrics.md`。
- 下一步：构造 `target_ranker_training_targets`：把 candidate-level rows 转成 slot-wise ranking/keep labels，先只用 logged candidates 做 offline split；目标是证明 outcome-aware ranker 能提升 oracle hit 同时不命中 known harmful rows，再考虑 closed-loop replay。

## 2026-05-29 21:28 Asia/Shanghai - m13-stage4-target-outcome-features-seed703

- 类型：code / test / evaluation / debug
- 状态：已完成；新增 target outcome feature analyzer，把 target-rank gap、single-intervention replay 和 all-target batch replay 合并到同一张 feature/outcome 表。结论是 target 子问题有组合收益，但当前简单 feature slice 不能作为 hard gate；Stage 4 继续 target-ranking/outcome 诊断，Stage 5/6 仍 Hold。
- 代码变更：
  - `scripts/analyze_target_outcome_features.py`：读取 `target_rank_rows.csv`、`single_intervention_rows.csv` 和可选 `filtered_replay_rows.csv`，解析 target role/subnet、rank bucket、score delta bucket、step bucket，输出 row-level feature 表、group summary、policy-slice summary 和 Markdown audit。
  - `tests/test_target_outcome_feature_analysis.py`：覆盖 host target metadata 解析、score bucket、rank/single/batch row join、feature group summary 和 policy slice summary。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_outcome_feature_analysis.py tests/test_target_rank_gap_analysis.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_outcome_features.py --rank-rows runs/m13_stage4_target_oracle_probe_seed703/target_rank_rows.csv --single-rows runs/m13_stage4_target_oracle_single_intervention_seed703/single_intervention_rows.csv --batch-rows runs/m13_stage4_target_oracle_batch_replay_seed703/filtered_replay_rows.csv --out-dir runs/m13_stage4_target_outcome_features_seed703 --label target_outcome_features_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_outcome_features.py tests/test_target_outcome_feature_analysis.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_outcome_feature_analysis.py tests/test_target_rank_gap_analysis.py tests/test_policy_gap_analysis.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py`
- 场景：`unseen_seed_eval seed1803`，baseline 为 `action_responsibility margin=0.12` 的 init-fix Hetero，target source 为同 seed dynamic control；本轮只做离线 CSV feature/outcome 诊断，不新增环境 replay。
- 关键指标：

| 诊断切片 | rows | helpful | harmful | neutral | mean single delta | observed batch delta | 读法 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| all target replacements | 84 | 4 | 4 | 76 | -1.131 | +7.5 | 组合收益存在，但局部效果混合 |
| candidate in logged top-k | 66 | 1 | 4 | 61 | -2.197 | +7.5 | top-k 不是安全信号 |
| candidate not in logged top-k | 18 | 3 | 0 | 15 | +2.778 | +7.5 | rank_missing 反而集中 helpful，但不能硬编码 |
| server_host -> user_host | 49 | 0 | 0 | 49 | 0.000 | +7.5 | agent3 Analyse drift 多为单步 neutral |
| user_host -> user_host | 19 | 4 | 2 | 13 | +0.263 | +15.0 | agent0 DeployDecoy 的收益/风险同类混合 |
| server_host -> server_host | 16 | 0 | 2 | 14 | -6.250 | 0.0 | 部分 early agent0 server target 替换有局部 harm |
| agent0 DeployDecoy | 37 | 4 | 4 | 29 | -2.568 | +7.5 | target choice 需要时序/组合建模 |
| agent3 Analyse | 38 | 0 | 0 | 38 | 0.000 | +7.5 | 不能仅靠单步 return 证明其贡献 |

- 关键明细：
  - 4 个 harmful rows 全部是 `blue_agent_0 DeployDecoy`：episode0 step8/10 的 `user_host_7 -> user_host_2` 各 -25，episode1 step0/2 的 `server_host_2 -> server_host_3` 各 -50。
  - 4 个 helpful rows 也全部是 `blue_agent_0 DeployDecoy`：episode0 step2/4/6 的 `user_host_4 -> user_host_2` 为 +15/+15/+20，step12 的 `user_host_7 -> user_host_2` 为 +5。
  - `blue_agent_3 Analyse operational_zone_b_subnet_server_host_1 -> operational_zone_b_subnet_user_host_1` 单步全部 neutral，但 all-target batch replay 的 episode0 仍有 +15 组合收益背景。
- 判定：Stage 4 target-selection 子问题已从“target 是否可恢复”推进到“target-ranking/outcome feature 是否可学习”。当前证据拒绝三类捷径：不把 dynamic target oracle 当修复，不把 candidate-in-top-k 当 gate，不把 single-intervention harmful signature 或 host-role preference 当部署规则。下一步应设计 target-ranking / outcome-aware head 的离线训练目标或更保守 critic/frozen-actor update；Stage 5 learned gate、Stage 6 selective actor integration 和 HGT/R-GCN 继续暂停。
- 产物：
  - `runs/m13_stage4_target_outcome_features_seed703/target_outcome_rows.csv`
  - `runs/m13_stage4_target_outcome_features_seed703/target_outcome_group_summary.csv`
  - `runs/m13_stage4_target_outcome_features_seed703/target_outcome_policy_summary.csv`
  - `runs/m13_stage4_target_outcome_features_seed703/target_outcome_feature_audit.md`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`testing_plan.md`、`module_specs.md`、`ablation_plan.md`、`metrics.md`。
- 下一步：实现 target-ranking/outcome diagnostic 的候选目标构造：以同 action-type candidates 的 target role/subnet、rank/score gap、agent/intent/action、step bucket、recent target history 与 single/batch outcome 标签做离线 target-ranking target；先做 seed703 unseen 的 offline split，再考虑 seed702/703 多场景复核。

## 2026-05-29 21:12 Asia/Shanghai - m13-stage4-target-oracle-probe-seed703

- 类型：code / test / evaluation / debug
- 状态：已完成；新增 target-rank gap analyzer，并用 dynamic target 作为 oracle 对 action_resp012 baseline 做 open-loop target replacement replay。结果显示 target drift 有可恢复上限，但不是可直接上线的规则修复：dynamic target 大多只是 baseline top-k 的第二名附近，全部替换能恢复一半 residual gap；然而单替换 harmful signature 与组合收益冲突，不能直接当在线 suppressor。
- 代码变更：
  - `scripts/analyze_target_rank_gap.py`：对齐 baseline/candidate action logs，仅抽取同 action type、target 不同且非空 target 的 rows；输出 target 在 baseline adjusted top-k 中的 rank/score gap、target replacement rows 和 Markdown audit。
  - `tests/test_target_rank_gap_analysis.py`：覆盖 candidate target rank、score delta、replacement label 和 action-type-change 过滤。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_target_rank_gap.py tests/test_target_rank_gap_analysis.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_rank_gap_analysis.py tests/test_policy_gap_analysis.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_target_rank_gap.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_unseen_seed703 --candidate runs/m13_dynamic_advnorm_vcoef01_confirm20_unseen_seed703 --label dynamic_target_oracle --out-dir runs/m13_stage4_target_oracle_probe_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_single_intervention.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_unseen_seed703 --candidate runs/m13_dynamic_advnorm_vcoef01_confirm20_unseen_seed703 --replacement-rows runs/m13_stage4_target_oracle_probe_seed703/target_replacement_rows.csv --out-dir runs/m13_stage4_target_oracle_single_intervention_seed703 --seed 1803 --episode-steps 20 --eval-scenario unseen_seed_eval --label dynamic_target_oracle_single --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_relation_filtered_replacement_replay.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_unseen_seed703 --candidate runs/m13_dynamic_advnorm_vcoef01_confirm20_unseen_seed703 --replacement-rows runs/m13_stage4_target_oracle_probe_seed703/target_replacement_rows.csv --signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --out-dir runs/m13_stage4_target_oracle_batch_replay_seed703 --seed 1803 --episode-steps 20 --eval-scenario unseen_seed_eval --label dynamic_target_oracle_batch --overwrite`
  - `scripts/calibrate_relation_single_intervention_safety.py --input target_oracle=runs/m13_stage4_target_oracle_single_intervention_seed703/single_intervention_rows.csv --out-dir runs/m13_stage4_target_oracle_safety_calibration_seed703 --overwrite`
  - `scripts/audit_relation_filtered_replacement_replay.py --baseline runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_unseen_seed703 --candidate runs/m13_dynamic_advnorm_vcoef01_confirm20_unseen_seed703 --replacement-rows runs/m13_stage4_target_oracle_probe_seed703/target_replacement_rows.csv --signature-risk runs/m13_stage4_target_oracle_safety_calibration_seed703/single_intervention_signature_risk.csv --out-dir runs/m13_stage4_target_oracle_filtered_replay_seed703 --seed 1803 --episode-steps 20 --eval-scenario unseen_seed_eval --label dynamic_target_oracle_filtered --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_target_rank_gap_analysis.py tests/test_policy_gap_analysis.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_filtered_replacement_replay.py tests/test_models.py`
- 场景：`unseen_seed_eval seed1803`，baseline 为 `action_responsibility margin=0.12` 的 init-fix Hetero，target oracle source 为同 seed dynamic control。
- 关键指标：

| 诊断 | 结果 | 读法 |
| --- | ---: | --- |
| target drift rows | 84 | action_resp012 与 dynamic 在同 action type 下目标不同 |
| same intent rate | 1.000 | target drift 发生在 intent/action 已一致之后 |
| dynamic target in baseline top-3 | 0.786 | 多数目标只是排位略低，不是不可达 |
| mean dynamic target rank | 2.121 | 平均接近第二名 |
| mean score gap | -0.082 | dynamic target 相比 baseline selected target 分差很小 |
| single intervention | 4 helpful / 4 harmful / 76 neutral，mean delta -1.131 | 单步 target 替换有局部风险，尤其 agent0 `DeployDecoy` |
| batch target oracle replay | mean delta +7.5，episode0 -20 -> -5，episode1 -10 -> -10 | 组合替换可恢复约一半 residual gap，safety/fallback 0 |
| local-risk filtered replay | suppress 4、apply 80，mean delta +2.5 | 单替换 harmful signature 不是好的组合 suppressor |

- 解释：agent3 的 `Analyse operational_zone_b_subnet_server_host_1 -> operational_zone_b_subnet_user_host_1` 共 38 行，在 single-intervention 中全部 neutral；真正有益/有害集中在 agent0 的 `Deceive/DeployDecoy` target 切换。全部 dynamic-target oracle 能恢复 episode0，但 suppress 单替换 harmful rows 后收益下降，说明 target 修复具有组合效应和时间依赖。下一步应设计 target-ranking learner/diagnostic 或 target head 校准，而不是硬编码 dynamic target、user-host preference 或 single-intervention harmful signature。
- 判定：Stage 4 residual gap 的 target-selection 子问题获得上限证据，但还没有可部署修复。Stage 5/6 继续 Hold；不进入 actor selective integration，不换 HGT/R-GCN。
- 产物：
  - `runs/m13_stage4_target_oracle_probe_seed703/`
  - `runs/m13_stage4_target_oracle_single_intervention_seed703/`
  - `runs/m13_stage4_target_oracle_batch_replay_seed703/`
  - `runs/m13_stage4_target_oracle_safety_calibration_seed703/`
  - `runs/m13_stage4_target_oracle_filtered_replay_seed703/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`testing_plan.md`、`module_specs.md`、`ablation_plan.md`、`metrics.md`。

## 2026-05-29 20:54 Asia/Shanghai - m13-stage4-true-unseen-policy-gap-seed703

- 类型：code / test / evaluation / debug
- 状态：已完成；新增 policy-gap/action-target drift analyzer，并用 seed703 true unseen 对 dynamic control、init-fix Hetero、advnone Hetero 和 action-aware tie-break 探针做分布级对照。结论是 Stage 4 残余 gap 已从 critic baseline advantage 进一步定位为 action/role drift 与 target selection drift；Stage 5 learned gate 和 Stage 6 selective actor 仍不能放权。
- 代码变更：
  - `scripts/analyze_policy_gap.py`：读取多个 run 的 `action_selection.jsonl`、`episode.jsonl` 与 `config.json`，按 `(episode, step, agent)` 对齐 baseline/candidate，输出 run、per-agent role、pairwise transition、target transition 和 Markdown 诊断报告。
  - `tests/test_policy_gap_analysis.py`：覆盖 run summary、pairwise comparison、agent role rows、action/intent/target change rate 与 target transition 输出。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/analyze_policy_gap.py tests/test_policy_gap_analysis.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_policy_gap_analysis.py tests/test_models.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_policy_gap.py --baseline dynamic=runs/m13_dynamic_advnorm_vcoef01_confirm20_unseen_seed703 --candidate initfix=runs/m13_hetero_v2_advnorm_vcoef01_initfix20_unseen_seed703 --candidate advnone=runs/m13_hetero_v2_advnorm_advnone_vcoef01_unseen_seed703 --out-dir runs/m13_stage4_true_unseen_policy_gap_seed703 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 2 --episode-steps 20 --seed 1803 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario unseen_seed_eval --graph-mode dynamic --critic-graph-mode checkpoint --intent-selection-mode action_responsibility --intent-tiebreak-margin 0.12 --record-intents --run-id m13_hetero_v2_initfix20_action_resp_tiebreak012_unseen_seed703 --overwrite`
  - 同口径运行 `action_resp012` 的 default / mission 评估，并用 `scripts/analyze_policy_gap.py` 生成 `runs/m13_stage4_true_unseen_policy_gap_tiebreak_seed703/` 与 `runs/m13_stage4_true_unseen_policy_gap_target_seed703/`。
- 场景：主要是 `unseen_seed_eval seed1803`；补充 `default_eval seed1703` 与 `mission_preference_shift seed1703` 只用于检查 action-aware tie-break 是否引入场景回退。
- 关键指标：

| 方法 | default | mission | unseen | safety failure | traffic-control | tiebreak rate | 诊断读法 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| dynamic seed703 | 0.0 | -2.5 | -5.0 | 0 | 0 | n/a | true unseen 角色固定但 return 最好 |
| init-fix Hetero seed703 | -5.0 | 0.0 | -30.0 | 0 | 0 | n/a | true unseen 漂到 `Monitor/Stabilize` |
| advnone Hetero seed703 | -5.0 | 0.0 | -30.0 | 0 | 0 | n/a | 与 init-fix 一致 |
| responsibility margin0.12 | 未运行 | 未运行 | -27.5 | 0 | 0 | 0.242 | 修复 agent3 Investigate，但 agent2 仍为 Monitor |
| action_resp margin0.07 | 未运行 | 未运行 | -30.0 | 0 | 0 | 0.200 | 过保守，基本不修复 |
| action_resp margin0.12 | 0.0 | -2.5 | -15.0 | 0 | 0 | 0.358 / 0.321 / 0.358 | 修复 action/intent，但 residual gap 变成 target drift |

- true unseen policy-gap 读数：
  - init-fix/advnone 相比 dynamic：`intent_changed_rate=0.358`、`action_type_changed_rate=0.363`、`target_changed_rate=0.595`。
  - top action transitions：`Analyse -> Monitor` 为 38/190，`DeployDecoy -> Monitor` 为 30/190。
  - dynamic 中 agent2 固定 `Deceive/DeployDecoy` 到 `restricted_zone_b_subnet_user_host_1`，agent3 固定 `Investigate/Analyse` 到 `operational_zone_b_subnet_user_host_1`；init-fix 中 agent2 多数变成 no-target `Monitor`，agent3 变成 no-target `Monitor/Stabilize`。
  - `action_resp margin0.12` 后 action/intent 基本恢复 dynamic-like 分工，unseen return 从 -30.0 改到 -15.0，但 target drift 仍明显：agent3 从 dynamic 的 `operational_zone_b_subnet_user_host_1` 漂到 `operational_zone_b_subnet_server_host_1`，agent0 也出现 user-host 到 server-host 的 target drift。
- 判定：Stage 4 的 residual true unseen gap 已不是 traffic safety，也不是单纯 critic baseline advantage；它先表现为 role/action drift，强一点的 action-aware tie-break 可把问题压到 target selection drift。`action_resp margin0.12` 只是 evaluation-only 诊断候选，因为 mission 从 0.0 退到 -2.5，且 intent diversity 更接近 dynamic 的固定分工；不能作为 Go 修复。下一步应做 target-aware selection / target-ranking drift 诊断，或者更保守的 critic update / frozen-actor policy-update，继续禁止 Stage 6 selective actor integration。
- 产物：
  - `runs/m13_stage4_true_unseen_policy_gap_seed703/`
  - `runs/m13_stage4_true_unseen_policy_gap_tiebreak_seed703/`
  - `runs/m13_stage4_true_unseen_policy_gap_target_seed703/`
  - `runs/m13_hetero_v2_initfix20_resp_tiebreak012_unseen_seed703/`
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_default_seed703/`
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_mission_seed703/`
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak012_unseen_seed703/`
  - `runs/m13_hetero_v2_initfix20_action_resp_tiebreak007_unseen_seed703/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`testing_plan.md`、`module_specs.md`、`ablation_plan.md`、`metrics.md`。

## 2026-05-29 20:31 Asia/Shanghai - m13-stage4-advantage-baseline-none-seed703

- 类型：code / test / training / evaluation / debug
- 状态：已完成；新增 policy advantage baseline 诊断开关，并用 seed703 复核 init-fix 后的 residual true unseen gap。结果显示 reward-to-go advantage 不能修复 true unseen，因此 Stage 4 仍是 partial repair，Stage 5 learned gate 和 Stage 6 selective actor 继续 Hold / No-Go。
- 代码变更：
  - `scripts/train.py`：新增 `--graph-advantage-baseline {critic,none}`，默认 `critic` 保持旧行为；`none` 使用 reward-to-go 作为 policy advantage raw source，同时保留 `--graph-advantage-mode normalized` 的 batch normalization。
  - `tests/test_models.py`：扩展 `_graph_advantages` 测试，覆盖 critic baseline、none baseline、normalized advantage 和非法 baseline。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py`
  - `scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 703 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-advantage-baseline none --graph-value-loss-coef 0.1 --record-intents --run-id m13_hetero_v2_advnorm_advnone_vcoef01_seed703 --overwrite`
  - `scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_advnone_vcoef01_seed703/checkpoint.pt --episodes 2 --episode-steps 20 --seed <1703|1803> --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario <scenario> --graph-mode dynamic --critic-graph-mode checkpoint --record-intents --run-id m13_hetero_v2_advnorm_advnone_vcoef01_<scenario>_seed703 --overwrite`
- 配置：actor 仍为 `graph_mode=dynamic`；critic 仍为 `hetero_entity_v2`；只把 policy advantage baseline 从 `ret - V(s)` 改成 reward-to-go，value head 和 value loss 仍训练。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- 关键指标：

| 方法 | default | mission | unseen | safety failure | intent entropy | collapse | traffic-control | train loss_base mean/max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| dynamic seed703 | 0.0 | -2.5 | -5.0 | 0 | 1.055 / 1.055 / 1.055 | 5 / 5 / 5 | 0.000 / 0.000 / 0.000 | 27.320 / 145.142 |
| init-fix Hetero seed703 | -5.0 | 0.0 | -30.0 | 0 | 1.599 / 1.581 / 1.601 | 3 / 3 / 4 | 0.000 / 0.000 / 0.000 | 17.595 / 77.695 |
| advnone Hetero seed703 | -5.0 | 0.0 | -30.0 | 0 | 1.601 / 1.582 / 1.601 | 4 / 4 / 4 | 0.000 / 0.000 / 0.000 | 17.595 / 77.696 |

- 解释：`advnone` 与 init-fix 的 return 和 traffic-control 基本一致，说明 init-fix 后的 true unseen gap 不是由 normalized advantage 中的 critic baseline 单独造成。剩余问题更可能来自 Hetero critic 更新改变了策略 trajectory / action ranking，或 dynamic control 在 seed703 上虽然 intent collapse 更高但刚好形成了更高 return 的保守分工。
- 判定：Stage 4 value/advantage 诊断收窄。保留 `--graph-advantage-baseline none` 作为诊断开关，但它不是 Stage 4 Go 修复。下一步应比较 init-fix Hetero 与 dynamic 在 true unseen 的 action/target/responsibility 分布，或做更保守的 critic update / frozen-actor policy-update 诊断；不能进入 Stage 5 learned replacement-cost gate 或 Stage 6 selective actor。
- 产物：
  - `runs/m13_hetero_v2_advnorm_advnone_vcoef01_seed703/`
  - `runs/m13_hetero_v2_advnorm_advnone_vcoef01_default_seed703/`
  - `runs/m13_hetero_v2_advnorm_advnone_vcoef01_mission_seed703/`
  - `runs/m13_hetero_v2_advnorm_advnone_vcoef01_unseen_seed703/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`testing_plan.md`、`module_specs.md`、`ablation_plan.md`、`metrics.md`。

## 2026-05-29 20:18 Asia/Shanghai - m13-stage4-critic-graph-init-isolation-seed703

- 类型：code / test / training / evaluation / debug
- 状态：已完成；定位并修复 Stage 4 critic-only 的初始化污染问题。该修复显著恢复 seed703 Hetero critic-only 的 default/mission 表现并清除 traffic-control 偏置，但 true unseen 仍弱于 dynamic control，因此 Stage 4 是 partial repair，不是多 seed Go。
- 代码变更：
  - `src/cage4_eahmarl/models/hierarchical_policy.py`：将 `critic_graph_encoder` 的构建移动到 actor、critic shared modules 之后，避免 critic-only 分支消耗随机数并改变 actor 初始权重。
  - `tests/test_models.py`：新增 `test_critic_graph_encoder_does_not_shift_actor_initialization`，验证同一 seed 下带/不带 critic graph encoder 的共享参数完全一致。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py`
  - `scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 703 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_hetero_v2_advnorm_vcoef01_initfix20_seed703 --overwrite`
  - `scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/checkpoint.pt --episodes 2 --episode-steps 20 --seed <1703|1803> --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario <scenario> --graph-mode dynamic --critic-graph-mode checkpoint --record-intents --run-id m13_hetero_v2_advnorm_vcoef01_initfix20_<scenario>_seed703 --overwrite`
- 配置：只改初始化隔离，不改 graph schema、reward、mediator、relation gate 或 evaluator；仍使用 `advnorm/vcoef0.1`。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- 关键指标：

| 方法 | default | mission | unseen | safety failure | intent entropy | collapse | traffic-control | train loss_base mean/max |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| dynamic seed703 | 0.0 | -2.5 | -5.0 | 0 | 1.055 / 1.055 / 1.055 | 5 / 5 / 5 | 0.000 / 0.000 / 0.000 | 27.320 / 145.142 |
| old Hetero seed703 | -52.5 | -52.5 | -90.0 | 0 | 1.019 / 0.992 / 1.017 | 3 / 3 / 3.5 | 0.526 / 0.558 / 0.526 | 70.139 / 673.497 |
| init-fix Hetero seed703 | -5.0 | 0.0 | -30.0 | 0 | 1.599 / 1.581 / 1.601 | 3 / 3 / 4 | 0.000 / 0.000 / 0.000 | 17.595 / 77.695 |

- 解释：旧 seed703 Hetero 的严重退化主要来自 critic-only 分支改变 actor 初始化，导致高 traffic-control policy 被学出。初始化隔离后，Hetero 不再走 traffic-control，loss spike 也显著降低；剩余 true unseen 差距更可能来自 Hetero critic value/advantage 本身，而不是 actor 起点污染。
- 判定：Stage 4 robustness partial repair。允许继续做 value/advantage 侧诊断；仍不能进入 Stage 5 learned gate 或 Stage 6 selective actor integration。
- 产物：
  - `runs/m13_hetero_v2_advnorm_vcoef01_initfix20_seed703/`
  - `runs/m13_hetero_v2_advnorm_vcoef01_initfix20_default_seed703/`
  - `runs/m13_hetero_v2_advnorm_vcoef01_initfix20_mission_seed703/`
  - `runs/m13_hetero_v2_advnorm_vcoef01_initfix20_unseen_seed703/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`testing_plan.md`、`module_specs.md`、`ablation_plan.md`。
- 下一步：测试 advantage/value 解耦或更保守 critic update，目标是修复 init-fix 后仍存在的 true unseen 差距。

## 2026-05-29 20:02 Asia/Shanghai - m13-stage5-runtime-router-second-train-seed703

- 类型：training / evaluation / diagnostic / debug
- 状态：已完成；第二 train seed 暴露 Stage 4 Hetero critic-only 稳定性不足。Stage 5 runtime filtered router 在 seed703 上保持 safety 与 replacement neutral，但不能修复 Hetero checkpoint 的 return 退化；Stage 6 selective actor integration 仍未放权。
- 命令：
  - `scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 703 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_hetero_v2_advnorm_vcoef01_confirm20_seed703 --overwrite`
  - `scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 703 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_dynamic_advnorm_vcoef01_confirm20_seed703 --overwrite`
  - `scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed703/checkpoint.pt --episodes 2 --episode-steps 20 --seed <1703|1803> --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario <scenario> --graph-mode dynamic --critic-graph-mode checkpoint --record-intents --run-id m13_hetero_v2_advnorm_vcoef01_confirm20_<scenario>_seed703 --overwrite`
  - `scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed703/checkpoint.pt --episodes 2 --episode-steps 20 --seed <1703|1803> --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario <scenario> --graph-mode dynamic --critic-graph-mode checkpoint --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-trigger-mode evidence --intent-selection-mode relation_evidence_audit --intent-tiebreak-margin 0.12 --relation-replacement-signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --record-intents --run-id m13_stage5_relation_evidence_filtered_<scenario>_seed703 --overwrite`
  - `scripts/evaluate.py --checkpoint runs/m13_dynamic_advnorm_vcoef01_confirm20_seed703/checkpoint.pt --episodes 2 --episode-steps 20 --seed <1703|1803> --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario <scenario> --graph-mode dynamic --critic-graph-mode checkpoint --record-intents --run-id m13_dynamic_advnorm_vcoef01_confirm20_<scenario>_seed703 --overwrite`
  - `scripts/analyze_relation_replacement_cost.py --baseline runs/m13_hetero_v2_advnorm_vcoef01_confirm20_<scenario>_seed703 --candidate filtered_<scenario>=runs/m13_stage5_relation_evidence_filtered_<scenario>_seed703 --out-dir runs/m13_stage5_filtered_runtime_replacement_cost_<scenario>_seed703 --overwrite`
- 配置：第二 train seed 使用 seed703；default/mission eval seed 为 1703，true unseen eval seed 为 1803；runtime safety table 仍沿用 seed702 single-intervention calibration 的 `single_intervention_signature_risk.csv`。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- 关键指标：

| scenario | dynamic return | Hetero return | filtered return | safety failure | filtered tiebreak | runtime suppressed | unknown prior | replacements | mean delta | dynamic entropy | Hetero entropy | filtered entropy | traffic dynamic/Hetero/filtered |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| default | 0.0 | -52.5 | -52.5 | 0 | 0.063 | 0 | 12 | 12 | 0.0 | 1.055 | 1.019 | 1.153 | 0.000 / 0.526 / 0.500 |
| mission | -2.5 | -52.5 | -52.5 | 0 | 0.058 | 0 | 11 | 11 | 0.0 | 1.055 | 0.992 | 1.125 | 0.000 / 0.558 / 0.537 |
| unseen | -5.0 | -90.0 | -90.0 | 0 | 0.026 | 0 | 5 | 5 | 0.0 | 1.055 | 1.017 | 1.106 | 0.000 / 0.526 / 0.526 |

- 训练 loss 诊断：Hetero seed703 `loss_base mean/max/last = 70.139 / 673.497 / 61.440`；dynamic seed703 为 `27.320 / 145.142 / -0.023`。
- 解释：filtered router 在 seed703 上仍能产生非零 relation-driven replacement，且 replacement-cost audit 显示 harmful 0、neutral 12/11/5、mean delta 0；但 runtime suppressor 没有命中，所有 replacement 都属于 unknown-prior safe path。更关键的是 Hetero critic-only checkpoint 相比同 seed dynamic control 出现明显 return 退化与高 traffic-control rate，因此 seed702 的 Stage 4 confirm Go 不能升级为多 seed 稳健 Go。
- 判定：Stage 5 维持 Hold；Stage 6 仍为 No-Go。下一步应优先诊断 Stage 4 value/traffic-control 稳定性，或在 learned replacement-cost gate 前先解决 seed703 Hetero checkpoint 的 return 退化。
- 产物：
  - `runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed703/`
  - `runs/m13_dynamic_advnorm_vcoef01_confirm20_seed703/`
  - `runs/m13_hetero_v2_advnorm_vcoef01_confirm20_default_seed703/`
  - `runs/m13_hetero_v2_advnorm_vcoef01_confirm20_mission_seed703/`
  - `runs/m13_hetero_v2_advnorm_vcoef01_confirm20_unseen_seed703/`
  - `runs/m13_dynamic_advnorm_vcoef01_confirm20_default_seed703/`
  - `runs/m13_dynamic_advnorm_vcoef01_confirm20_mission_seed703/`
  - `runs/m13_dynamic_advnorm_vcoef01_confirm20_unseen_seed703/`
  - `runs/m13_stage5_relation_evidence_filtered_default_seed703/`
  - `runs/m13_stage5_relation_evidence_filtered_mission_seed703/`
  - `runs/m13_stage5_relation_evidence_filtered_unseen_seed703/`
  - `runs/m13_stage5_filtered_runtime_replacement_cost_default_seed703/`
  - `runs/m13_stage5_filtered_runtime_replacement_cost_mission_seed703/`
  - `runs/m13_stage5_filtered_runtime_replacement_cost_unseen_seed703/`
- 测试：本轮未新增代码变更，未重跑单元测试；属于实验复核与诊断运行。

## 2026-05-29 19:37 Asia/Shanghai - m13-stage5-filtered-runtime-router-holdout-seed702

- 类型：evaluation / diagnostic / debug
- 状态：已完成；holdout eval seed 的 runtime filtered relation-evidence router 小门通过。Stage 5 仍为 Hold，Stage 6 selective actor integration 仍未放权。
- 命令：
  - `scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 2 --episode-steps 20 --seed <1702|1802> --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario <scenario> --graph-mode dynamic --critic-graph-mode checkpoint --record-intents --run-id m13_hetero_v2_advnorm_vcoef01_confirm20_holdout_<scenario>_seed702 --overwrite`
  - `scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 2 --episode-steps 20 --seed <1702|1802> --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario <scenario> --graph-mode dynamic --critic-graph-mode checkpoint --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-trigger-mode evidence --intent-selection-mode relation_evidence_audit --intent-tiebreak-margin 0.12 --relation-replacement-signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --record-intents --run-id m13_stage5_relation_evidence_filtered_holdout_<scenario>_seed702 --overwrite`
  - `scripts/analyze_relation_replacement_cost.py --baseline runs/m13_hetero_v2_advnorm_vcoef01_confirm20_holdout_<scenario>_seed702 --candidate filtered_<scenario>=runs/m13_stage5_relation_evidence_filtered_holdout_<scenario>_seed702 --out-dir runs/m13_stage5_filtered_runtime_replacement_cost_holdout_<scenario>_seed702 --overwrite`
- 配置：不训练；冻结 Stage 4 seed702 confirm checkpoint；holdout eval seed group 使用 default/mission seed 1702、true unseen seed 1802；runtime safety table 沿用 `runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv`。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- 关键指标：

| scenario | baseline return | filtered return | safety failure | tiebreak kept | runtime suppressed | unknown prior | final replacements | mean delta | intent entropy | traffic-control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| default | 0.0 | 0.0 | 0 | 4 | 1 | 2 | 4 | 0.0 | 1.324 | 0.200 |
| mission | 0.0 | 0.0 | 0 | 4 | 1 | 2 | 4 | 0.0 | 1.324 | 0.200 |
| unseen | -2.5 | -2.5 | 0 | 7 | 0 | 2 | 7 | 0.0 | 1.352 | 0.189 |

- Runtime suppress row：default/mission 均为 episode 0 step 2 `blue_agent_4`，`Deceive / DeployDecoy office_network_subnet_server_host_2 -> Stabilize / Sleep`，reason=`relation_evidence_audit_safety_suppressed`。
- Replacement-cost audit：default/mission final replacement rows 为 4，transition 为 `Deceive->Stabilize / DeployDecoy->Sleep` 2 rows 与 `Recover->Stabilize / Remove->Monitor` 2 rows；unseen final replacement rows 为 7，transition 为 `Deceive->Stabilize / DeployDecoy->Sleep` 5 rows 与 `ControlTraffic->Recover / AllowTrafficZone->Remove` 2 rows。三场景 `harmful_replacement_rows=0`、`candidate_safety_failure=0.0`。
- 测试：本轮未新增代码变更，未重跑单元测试；沿用上一轮 runtime suppressor 的 targeted tests `63 passed`。
- 产物：`runs/m13_hetero_v2_advnorm_vcoef01_confirm20_holdout_default_seed702/`、`runs/m13_hetero_v2_advnorm_vcoef01_confirm20_holdout_mission_seed702/`、`runs/m13_hetero_v2_advnorm_vcoef01_confirm20_holdout_unseen_seed702/`、`runs/m13_stage5_relation_evidence_filtered_holdout_default_seed702/`、`runs/m13_stage5_relation_evidence_filtered_holdout_mission_seed702/`、`runs/m13_stage5_relation_evidence_filtered_holdout_unseen_seed702/`、`runs/m13_stage5_filtered_runtime_replacement_cost_holdout_default_seed702/`、`runs/m13_stage5_filtered_runtime_replacement_cost_holdout_mission_seed702/`、`runs/m13_stage5_filtered_runtime_replacement_cost_holdout_unseen_seed702/`。
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`ablation_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`module_specs.md`、`metrics.md`、`testing_plan.md`
- 备注：这是 runtime filtered router 的第二组 eval seed 证据，说明 suppressor 没有只在 seed1701/1801 上偶然成立。它仍复用同一个 train seed702 checkpoint 和同一个 local signature-risk table，且没有训练期 rollout 稳定性，因此只能把 Stage 5 从 closed-loop evaluation-only pass 推进到 holdout evaluation-only pass，不能改判为 Go。
- 下一步：若继续 Stage 5，应优先做 learned replacement-cost gate 或第二 train seed/训练期 confirm；通过前禁止 selective actor action head。

## 2026-05-29 19:22 Asia/Shanghai - m13-stage5-filtered-runtime-router-seed702

- 类型：evaluation / diagnostic / debug
- 状态：已完成；runtime filtered relation-evidence router 小门通过。Stage 5 仍为 Hold，Stage 6 selective actor integration 仍未放权。
- 命令：
  - `py_compile scripts/evaluate.py tests/test_evaluate_relation_replacement_safety.py tests/test_relation_filtered_replacement_replay.py`
  - `pytest -q tests/test_evaluate_relation_replacement_safety.py tests/test_relation_filtered_replacement_replay.py`
  - `pytest -q tests/test_evaluate_relation_replacement_safety.py tests/test_relation_filtered_replacement_replay.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_single_intervention_audit.py tests/test_relation_replacement_cost_analysis.py tests/test_relation_replacement_context_safety_calibration.py tests/test_relation_replacement_safety_calibration.py tests/test_intent_regularization.py tests/test_evaluate_relation_context_snapshot.py tests/test_models.py`
  - `scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 2 --episode-steps 20 --seed <1701|1801> --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario <scenario> --graph-mode dynamic --critic-graph-mode checkpoint --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-trigger-mode evidence --intent-selection-mode relation_evidence_audit --intent-tiebreak-margin 0.12 --relation-replacement-signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --record-intents --run-id m13_stage5_relation_evidence_filtered_<scenario>_seed702 --overwrite`
  - `scripts/analyze_relation_replacement_cost.py --baseline runs/m13_hetero_v2_advnorm_vcoef01_confirm20_<scenario>_seed702 --candidate filtered_<scenario>=runs/m13_stage5_relation_evidence_filtered_<scenario>_seed702 --out-dir runs/m13_stage5_filtered_runtime_replacement_cost_<scenario>_seed702 --overwrite`
- 配置：不训练；冻结 Stage 4 seed702 confirm checkpoint；actor `dynamic`，critic checkpoint metadata 为 `hetero_entity_v2`；gate metadata `hetero_entity_v2`；`relation_evidence_audit` selection-router；runtime safety table 来自 single-intervention local temporal calibration，unknown signatures 默认不抑制。
- 方法：`scripts/evaluate.py` 新增 `--relation-replacement-signature-risk` 与 `--relation-replacement-safety-cost-threshold`。当 relation-evidence router 选中非 argmax intent/action 时，按 agent、intent/action transition、normalized action label、exact step 与 step bucket 计算 signature；若命中 unsafe/no-safe-conflict signature，则回退 baseline argmax intent/action，并在 `action_selection.jsonl` 写出 `relation_replacement_*` 诊断字段。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- Seed：train seed 702 checkpoint；default/mission eval seed 1701；true unseen eval seed 1801。
- 持续时间：约 1 分 18 秒。
- 关键指标：

| scenario | return | safety failure | tiebreak kept | runtime suppressed | nonempty signatures | final replacements | mean delta | intent entropy | traffic-control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| default | 0.0 | 0 | 7 | 1 | 8 | 7 | 0.0 | 1.340 | 0.195 |
| mission | 0.0 | 0 | 7 | 1 | 8 | 7 | 0.0 | 1.340 | 0.195 |
| unseen | -2.5 | 0 | 6 | 0 | 6 | 6 | 0.0 | 1.332 | 0.195 |

- Runtime suppress row：default/mission 均为 episode 1 step 2 `blue_agent_4`，`Deceive / DeployDecoy office_network_subnet_server_host_2 -> Stabilize / Sleep`，reason=`relation_evidence_audit_safety_suppressed`。
- Replacement-cost audit：default/mission final replacement rows 为 7，top transitions 为 `Deceive->Stabilize` 3、`Recover->Stabilize` 3、`ControlTraffic->Recover` 1；unseen final replacement rows 为 6，top transitions 为 `Deceive->Stabilize` 5、`ControlTraffic->Recover` 1。三场景 `harmful_replacement_rows=0`、`candidate_safety_failure=0.0`。
- 测试：targeted tests `6 passed in 1.23s`；扩展 targeted tests `63 passed in 0.90s`。
- 产物：`runs/m13_stage5_relation_evidence_filtered_default_seed702/`、`runs/m13_stage5_relation_evidence_filtered_mission_seed702/`、`runs/m13_stage5_relation_evidence_filtered_unseen_seed702/`、`runs/m13_stage5_filtered_runtime_replacement_cost_default_seed702/`、`runs/m13_stage5_filtered_runtime_replacement_cost_mission_seed702/`、`runs/m13_stage5_filtered_runtime_replacement_cost_unseen_seed702/`。
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`ablation_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`module_specs.md`、`metrics.md`、`testing_plan.md`
- 备注：这是比 open-loop filtered replay 更接近真实使用的闭环 evaluation-only 证据：suppressor 不再只是离线回放工具，而能在 `evaluate.py` 的 relation-evidence selection 路径中实际回退 risky replacement。它仍是 single seed、短 horizon、evaluation-only；没有训练期稳定性和第二 seed/holdout 证据，因此不能把 Stage 5 判为 Go，更不能进入 Stage 6。
- 当时下一步：做 holdout/第二 seed 的 runtime filtered relation-router confirm，或把同一 signature-risk target 改成 learned replacement-cost gate；通过前禁止 selective actor action head。holdout eval seed 复核已在 19:37 记录中完成。

## 2026-05-29 18:55 Asia/Shanghai - m13-stage5-filtered-replacement-replay-seed702

- 类型：evaluation / diagnostic / debug
- 状态：已完成；filtered-replacement replay 通过当前小门槛。Stage 5 仍为 Hold，Stage 6 selective actor integration 仍未放权。
- 命令：
  - `py_compile scripts/audit_relation_filtered_replacement_replay.py tests/test_relation_filtered_replacement_replay.py`
  - `pytest -q tests/test_relation_filtered_replacement_replay.py tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_single_intervention_audit.py tests/test_relation_replacement_cost_analysis.py tests/test_relation_replacement_context_safety_calibration.py`
  - `scripts/audit_relation_filtered_replacement_replay.py --baseline runs/m13_hetero_v2_advnorm_vcoef01_confirm20_<scenario>_seed702 --candidate runs/m13_stage5_relation_evidence_audit_context_<scenario>_seed702 --replacement-rows runs/m13_stage5_relation_replacement_cost_context_<scenario>_seed702/replacement_rows.csv --signature-risk runs/m13_stage5_single_intervention_safety_calibration_seed702/single_intervention_signature_risk.csv --out-dir runs/m13_stage5_filtered_replacement_replay_<scenario>_seed702 --label <scenario> --overwrite`
- 配置：不训练；baseline open-loop replay；读取 local temporal signature risk table；只抑制 `unsafe_rows>0`、`safe_rows=0`、`mean_cost>0` 的 signature；其余 candidate relation replacements 全部尝试执行。
- 方法：新增 `scripts/audit_relation_filtered_replacement_replay.py`，输出 `filtered_replay_rows.csv`、`filtered_replay_summary.csv`、`baseline_replay_episodes.jsonl`、`filtered_replay_episodes.jsonl` 与 `filtered_replacement_replay.md`。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- Seed：train seed 702 checkpoint；default/mission eval seed 1701；true unseen eval seed 1801。
- 持续时间：未记录。
- 关键指标：

| scenario | target rows | suppressed | attempted | applied | fallback | mean delta | reading |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| default | 10 | 1 | 9 | 9 | 0 | 0.0 | filtered_replay_gate_pass_candidate |
| mission | 10 | 1 | 9 | 9 | 0 | 0.0 | filtered_replay_gate_pass_candidate |
| unseen | 6 | 0 | 6 | 6 | 0 | 0.0 | no_unsafe_signature_suppressed |

- 测试：targeted tests `16 passed in 0.18s`；扩展 targeted tests `60 passed in 0.88s`。
- 产物：`runs/m13_stage5_filtered_replacement_replay_default_seed702/`、`runs/m13_stage5_filtered_replacement_replay_mission_seed702/`、`runs/m13_stage5_filtered_replacement_replay_unseen_seed702/`。
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`ablation_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`module_specs.md`、`metrics.md`、`testing_plan.md`
- 备注：这是 Stage 5 的重要小进展：local temporal suppressor 不再像 transition/context scorer 那样 over-suppress，且在 default/mission 中能保留 9 个安全 relation replacements。它仍是 single seed、open-loop replay、evaluation-only 证据，不能直接视为训练后 relation-gated intent confirm。
- 下一步：将 filtered suppressor 接入 evaluation-only relation router 或 learned gate prototype，先做短 horizon / 第二 seed 或 holdout confirm；通过前不进入 Stage 6 action head。

## 2026-05-29 18:38 Asia/Shanghai - m13-stage5-single-intervention-local-safety-calibration-seed702

- 类型：diagnostic / debug
- 状态：已完成；local temporal replacement-safety calibration 通过当前三场景 leave-one-scenario-out 小门槛。Stage 5 仍为 Hold，Stage 6 selective actor integration 仍未放权。
- 命令：
  - `py_compile scripts/calibrate_relation_single_intervention_safety.py tests/test_relation_single_intervention_safety_calibration.py`
  - `pytest -q tests/test_relation_single_intervention_safety_calibration.py tests/test_relation_single_intervention_audit.py tests/test_relation_replacement_context_safety_calibration.py tests/test_relation_replacement_cost_analysis.py`
  - `scripts/calibrate_relation_single_intervention_safety.py --input default=runs/m13_stage5_single_intervention_default_seed702/single_intervention_rows.csv --input mission=runs/m13_stage5_single_intervention_mission_seed702/single_intervention_rows.csv --input unseen=runs/m13_stage5_single_intervention_unseen_seed702/single_intervention_rows.csv --out-dir runs/m13_stage5_single_intervention_safety_calibration_seed702 --overwrite`
- 配置：不训练；读取 single-intervention rows；local signature 使用 agent、intent/action transition、normalized action label、exact step 与 step bucket；unknown signatures 默认 safe，只 suppress 训练场景中出现过且无 safe conflict 的 harmful local signature。
- 方法：新增 `scripts/calibrate_relation_single_intervention_safety.py`，输出 `single_intervention_calibration_rows.csv`、`single_intervention_calibration_summary.csv`、`single_intervention_signature_risk.csv` 与 `single_intervention_safety_calibration.md`。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- Seed：train seed 702 checkpoint；default/mission eval seed 1701；true unseen eval seed 1801。
- 持续时间：未记录。
- 关键指标：

| holdout | rows | unsafe | predicted unsafe | harmful caught | harmful missed | safe suppressed | safe kept | accuracy | reading |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| default | 10 | 1 | 1 | 1 | 0 | 0 | 9 | 1.000 | local_temporal_signature_gate_pass |
| mission | 10 | 1 | 1 | 1 | 0 | 0 | 9 | 1.000 | local_temporal_signature_gate_pass |
| unseen | 6 | 0 | 0 | 0 | 0 | 0 | 6 | 1.000 | neutral_holdout_kept_by_unknown_safe_prior |

- Unsafe signature：`blue_agent_4 / Deceive->Stabilize / DeployDecoy->Sleep / DeployDecoy office_network_subnet_server_host_2 / step_exact=2`，rows=2、unsafe=2、safe=0、mean delta=-50。
- 测试：targeted tests `57 passed in 1.36s`。
- 产物：`runs/m13_stage5_single_intervention_safety_calibration_seed702/`。
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`ablation_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`module_specs.md`、`metrics.md`、`testing_plan.md`
- 备注：该结果证明 local temporal signature 能在当前小样本上同时 catch harmful 与 keep neutral，比 transition/context scorer 前进一格。但它依赖 exact step 和单 train seed，仍属于 evaluation-only diagnostic；不能直接作为 actor gate 或论文级 Stage 5 Go。
- 下一步：用该 local safety table 做 filtered-replacement replay，检验“保留 safe relation replacements、抑制 unsafe local pattern”后是否能恢复 default/mission return 且保留 nonzero relation intervention；通过后再考虑训练/确认。

## 2026-05-29 18:25 Asia/Shanghai - m13-stage5-single-intervention-replacement-audit-seed702

- 类型：evaluation / diagnostic / debug
- 状态：已完成；single-intervention / one-replacement counterfactual audit 接通并跑完三场景。Stage 5 继续 Hold，Stage 6 selective actor integration 仍未放权。
- 命令：
  - `py_compile scripts/audit_relation_single_intervention.py tests/test_relation_single_intervention_audit.py`
  - `pytest -q tests/test_relation_single_intervention_audit.py tests/test_intent_regularization.py tests/test_relation_replacement_cost_analysis.py tests/test_relation_replacement_context_safety_calibration.py tests/test_evaluate_relation_context_snapshot.py tests/test_models.py`
  - `scripts/audit_relation_single_intervention.py --baseline runs/m13_hetero_v2_advnorm_vcoef01_confirm20_<scenario>_seed702 --candidate runs/m13_stage5_relation_evidence_audit_context_<scenario>_seed702 --replacement-rows runs/m13_stage5_relation_replacement_cost_context_<scenario>_seed702/replacement_rows.csv --out-dir runs/m13_stage5_single_intervention_<scenario>_seed702 --label <scenario> --overwrite`
- 配置：冻结 Stage 4 seed702 checkpoint 的 baseline/candidate action logs；不训练；baseline episode 先按 `final_action` open-loop replay；每个 target 单独 replay，只在对应 `(episode, step, agent)` 注入 candidate action，其余动作沿 baseline；target invalid 时默认回退 baseline action。
- 方法：新增 `scripts/audit_relation_single_intervention.py`，输出 `single_intervention_rows.csv`、`single_intervention_summary.csv`、`baseline_replay_episodes.jsonl` 和 `single_intervention_audit.md`。输出透传 relation/context feature，便于后续 replacement-safety learner 使用。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- Seed：train seed 702 checkpoint；default/mission eval seed 1701；true unseen eval seed 1801。
- 持续时间：未记录。
- 关键指标：

| scenario | rows | applied | clean | fallback after target | harmful | neutral | mean delta | min delta | reading |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| default | 10 | 10 | 10 | 0 | 1 | 9 | -5.0 | -50.0 | local_harmful_replacement_found |
| mission | 10 | 10 | 10 | 0 | 1 | 9 | -5.0 | -50.0 | local_harmful_replacement_found |
| unseen | 6 | 6 | 6 | 0 | 0 | 6 | 0.0 | 0.0 | clean_neutral_only |

- 关键局部因果样本：default 与 mission 的 harmful row 完全一致，均为 episode 1 step 2 `blue_agent_4`，`Deceive/DeployDecoy office_network_subnet_server_host_2 -> Stabilize/Sleep`，单替换 return delta 为 -50；无 invalid action、无 preference block violation、无 open-loop fallback。
- 测试：targeted tests `51 passed in 0.83s`。
- 产物：`runs/m13_stage5_single_intervention_default_seed702/`、`runs/m13_stage5_single_intervention_mission_seed702/`、`runs/m13_stage5_single_intervention_unseen_seed702/`。
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`ablation_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`module_specs.md`、`metrics.md`、`testing_plan.md`
- 备注：single-intervention 证明 multi-replacement cost episode 中确有一个局部有害 replacement，但也证明当前 relation/context fields 仍不能区分 harmful 与 neutral 的同类 `Deceive->Stabilize / DeployDecoy->Sleep` replacement；unseen 中同类样本均为 neutral。因此不能把该 transition 直接硬 suppress，也不能进入 actor。
- 下一步：构造更强的 replacement-safety 学习目标或 temporal/outcome-aware local target；先在 evaluation-only calibration 中证明能同时 catch harmful、keep neutral，并保持非零安全介入，再考虑 Stage 5 confirm 或 Stage 6 前置设计。

## 2026-05-29 18:03 Asia/Shanghai - m13-stage5-context-rich-replacement-calibration-seed702

- 类型：evaluation / diagnostic / debug
- 状态：已完成；context-rich replacement calibration 仍 No-Go。Stage 5 继续 Hold，Stage 6 selective actor integration 仍未放权。
- 命令：
  - `py_compile scripts/evaluate.py src/cage4_eahmarl/training/intent_selection.py scripts/analyze_relation_replacement_cost.py scripts/calibrate_relation_replacement_context_safety.py`
  - `pytest -q tests/test_intent_regularization.py tests/test_relation_replacement_cost_analysis.py tests/test_relation_replacement_context_safety_calibration.py tests/test_evaluate_relation_context_snapshot.py tests/test_models.py`
  - `scripts/evaluate.py ... --intent-selection-mode relation_evidence_audit --run-id m13_stage5_relation_evidence_audit_context_<default|mission|unseen>_seed702 --overwrite`
  - `scripts/analyze_relation_replacement_cost.py --baseline runs/m13_hetero_v2_advnorm_vcoef01_confirm20_<scenario>_seed702 --candidate audit=runs/m13_stage5_relation_evidence_audit_context_<scenario>_seed702 --out-dir runs/m13_stage5_relation_replacement_cost_context_<scenario>_seed702 --overwrite`
  - `scripts/calibrate_relation_replacement_context_safety.py --target default=...context_default... --target mission=...context_mission... --target unseen=...context_unseen... --out-dir runs/m13_stage5_relation_replacement_context_safety_calibration_context_seed702 --overwrite`
- 配置：冻结 Stage 4 seed702 checkpoint；actor graph `dynamic`；critic graph checkpoint；relation gate context `hetero_entity_v2`；`relation_intent_gate_coef=0.05`；`trigger_mode=evidence`；`intent_tiebreak_margin=0.12`；不训练。
- 方法：新增 evaluation-only `relation_evidence_audit`，复现 v1-like relation-evidence selection，不使用 action-score 竞争性过滤；重跑三场景生成带 `relation_context_snapshot` 的 replacement rows；target builder 新增 `episode_replacement_count`、`replacement_attribution_confidence` 和 `replacement_cost_target_per_replacement`。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- Seed：train seed 702 checkpoint；default/mission eval seed 1701；true unseen eval seed 1801。
- 持续时间：未记录。
- 关键指标：

| scenario | return | safety failure | tiebreak rows | replacement rows | harmful rows | neutral rows | low-conf harmful rows |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| default | -25.0 | 0 | 9/190 | 10 | 5 | 5 | 5 |
| mission | -25.0 | 0 | 9/190 | 10 | 5 | 5 | 5 |
| unseen | -2.5 | 0 | 6/190 | 6 | 0 | 6 | 0 |

Calibration summary：

| holdout | rows | unsafe | predicted unsafe | harmful caught | safe suppressed | accuracy | reading |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| default | 10 | 5 | 10 | 5 | 5 | 0.500 | blocked_by_ambiguous_context_signatures |
| mission | 10 | 5 | 10 | 5 | 5 | 0.500 | blocked_by_ambiguous_context_signatures |
| unseen | 6 | 0 | 6 | 0 | 6 | 0.000 | over_suppresses_safe_holdout |

- 测试：py_compile 通过；targeted tests `47 passed in 0.84s`。
- 产物：`runs/m13_stage5_relation_evidence_audit_context_default_seed702/`、`runs/m13_stage5_relation_evidence_audit_context_mission_seed702/`、`runs/m13_stage5_relation_evidence_audit_context_unseen_seed702/`、`runs/m13_stage5_relation_replacement_cost_context_default_seed702/`、`runs/m13_stage5_relation_replacement_cost_context_mission_seed702/`、`runs/m13_stage5_relation_replacement_cost_context_unseen_seed702/`、`runs/m13_stage5_relation_replacement_context_safety_calibration_context_seed702/`。
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`ablation_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`module_specs.md`、`metrics.md`、`testing_plan.md`
- 备注：新增 context 让 default/mission harmful recall 达到 1.0，但 safe keep 仍为 0；`Deceive->Stabilize / DeployDecoy->Sleep` 和 `ControlTraffic->Recover / AllowTrafficZone->Remove` 仍跨场景冲突。default/mission 的 harmful target 全部来自多替换 episode，因此不能把这些 row 当成单替换因果证据。
- 下一步：不要进入 actor；后续 single-intervention / one-replacement counterfactual audit 已执行，当前应转向 temporal/outcome-aware replacement-safety target 或 local causal learner。

## 2026-05-29 17:43 Asia/Shanghai - m13-stage5-relation-context-snapshot-smoke-seed702

- 类型：interface / evaluation / smoke / debug
- 状态：已完成；state/relation context logging 接通。Stage 5 仍为 Hold，Stage 6 selective actor integration 仍未放权。
- 命令：
  - `py_compile scripts/evaluate.py scripts/analyze_relation_replacement_cost.py scripts/calibrate_relation_replacement_context_safety.py`
  - `pytest -q tests/test_relation_replacement_cost_analysis.py tests/test_relation_replacement_context_safety_calibration.py tests/test_relation_replacement_safety_calibration.py tests/test_intent_regularization.py tests/test_models.py tests/test_evaluate_relation_context_snapshot.py`
  - `scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 1 --episode-steps 5 --seed 1701 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario default_eval --graph-mode dynamic --critic-graph-mode checkpoint --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-trigger-mode evidence --intent-selection-mode relation_evidence --intent-tiebreak-margin 0.12 --record-intents --run-id m13_stage5_relation_context_snapshot_smoke_seed702 --overwrite`
- 配置：冻结 Stage 4 seed702 checkpoint；actor graph 仍为 `dynamic`，relation gate context 读取 `hetero_entity_v2`；不训练。
- 方法：在 `scripts/evaluate.py` 为每条 action-selection 记录补充 `relation_context_snapshot`，并把该 snapshot 透传到 replacement-cost target builder 与 context-signature calibration feature list。
- 场景：default_eval。
- Seed：train seed 702 checkpoint；eval seed 1701。
- 持续时间：未记录。
- 关键指标：return 0.0；safety failure 0；intent tiebreak rate 0；action_selection rows 20；非空 `relation_context_snapshot` rows 20。首行 snapshot 包含 `host_count=16`、`subnet_count=3`、`traffic_relation_count=27`、`subnet_policy_blocked_mean_max=0.2222`、`responsible_subnet_count=1`。
- 测试：py_compile 通过；targeted tests `49 passed in 1.38s`。
- 产物：`runs/m13_stage5_relation_context_snapshot_smoke_seed702/action_selection.jsonl`、`episode.jsonl`、`metrics.csv`、`summary.md`。
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`ablation_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`module_specs.md`、`metrics.md`、`testing_plan.md`、`cage4_interface_notes.md`
- 备注：这次只是补齐 replacement-safety target 的数据入口；旧三场景 relation-router 日志是在该字段加入前生成的，不能直接用于验证新增 context 是否解决 calibration 冲突。
- 下一步：按 default / mission shift / true unseen 重新跑 relation-router audit，刷新 context-rich `replacement_safety_targets.csv`，再运行 context-aware calibration；通过前继续禁止 Stage 6 actor 放权。

## 2026-05-29 17:24 Asia/Shanghai - m13-stage5-context-replacement-safety-calibration-seed702

- 类型：diagnostic / debug
- 状态：已完成；context-signature replacement-safety calibration No-Go。Stage 5 仍为 Hold，Stage 6 selective actor integration 仍未放权。
- 命令：
  - 刷新三场景 replacement target：`scripts/analyze_relation_replacement_cost.py --baseline ... --candidate v1=... --candidate v2=... --out-dir runs/m13_stage5_relation_replacement_cost_<scenario>_seed702 --overwrite`
  - `scripts/calibrate_relation_replacement_context_safety.py --target default=runs/m13_stage5_relation_replacement_cost_default_seed702/replacement_safety_targets.csv --target mission=runs/m13_stage5_relation_replacement_cost_mission_seed702/replacement_safety_targets.csv --target unseen=runs/m13_stage5_relation_replacement_cost_unseen_seed702/replacement_safety_targets.csv --out-dir runs/m13_stage5_relation_replacement_context_safety_calibration_seed702 --overwrite`
- 配置：不训练；使用刷新后的 `replacement_safety_targets.csv`，字段包括 relation reason flags、gate bias delta、traffic gate values、intent top1/top2、intent margin、prob entropy、gate intent margin、selection-score delta，以及 traffic/host action introduced/removed。
- 方法：新增 context-signature scorer，以 relation/gate/intent/action context 的离散签名拟合 unsafe risk；做 leave-one-scenario-out calibration，并输出 ambiguous context signatures。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- Seed：train seed 702 checkpoint；default/mission eval seed 1701；true unseen eval seed 1801。
- 持续时间：未记录。
- 关键指标：

| holdout | rows | unsafe | predicted unsafe | harmful caught | harmful missed | safe suppressed | conflict rows | accuracy | reading |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| default | 23 | 11 | 8 | 5 | 6 | 3 | 19 | 0.609 | misses harmful replacements |
| mission | 18 | 9 | 16 | 9 | 0 | 7 | 15 | 0.611 | blocked by ambiguous context signatures |
| unseen | 20 | 0 | 20 | 0 | 0 | 20 | 17 | 0.000 | over-suppresses safe holdout |

- 测试：`py_compile scripts/train.py scripts/evaluate.py scripts/analyze_relation_replacement_cost.py scripts/calibrate_relation_replacement_safety.py scripts/calibrate_relation_replacement_context_safety.py src/cage4_eahmarl/training/intent_selection.py src/cage4_eahmarl/training/relation_intent_gate.py` 通过；`tests/test_relation_replacement_context_safety_calibration.py tests/test_relation_replacement_safety_calibration.py tests/test_relation_replacement_cost_analysis.py tests/test_intent_regularization.py tests/test_models.py tests/test_offpolicy_value_diagnostic.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py` 为 `62 passed in 1.37s`。
- 产物：`runs/m13_stage5_relation_replacement_context_safety_calibration_seed702/context_calibration_rows.csv`、`context_calibration_summary.csv`、`context_signature_risk.csv`、`context_signature_conflicts.csv`、`context_replacement_safety_calibration.md`。
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`ablation_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`module_specs.md`、`metrics.md`、`testing_plan.md`
- 备注：context scorer 已比 transition-only 更细，但仍不能同时满足 harmful recall 与 safe keep rate；多个 signature 同时含 safe/unsafe rows，说明当前 action-selection 日志缺少能解释 episode-level return delta 的动态状态上下文。
- 下一步：补充 replacement target 所需的 state/relation context，例如 host alert load、blocked traffic count、mission/subnet risk snapshot、responsible subnet dynamic state、baseline/candidate action top-k gap；重新生成 target 后再校准。通过前继续禁止 Stage 6 actor 放权。

## 2026-05-29 17:14 Asia/Shanghai - m13-stage5-replacement-safety-calibration-seed702

- 类型：diagnostic / debug
- 状态：已完成；transition-level replacement-safety calibration No-Go。Stage 5 仍为 Hold，Stage 6 selective actor integration 仍未放权。
- 命令：`scripts/calibrate_relation_replacement_safety.py --target default=runs/m13_stage5_relation_replacement_cost_default_seed702/replacement_safety_targets.csv --target mission=runs/m13_stage5_relation_replacement_cost_mission_seed702/replacement_safety_targets.csv --target unseen=runs/m13_stage5_relation_replacement_cost_unseen_seed702/replacement_safety_targets.csv --out-dir runs/m13_stage5_relation_replacement_safety_calibration_seed702 --overwrite`
- 配置：不训练；使用 replacement-safety target builder 产出的三场景 target CSV；默认 `risk_threshold=0.10`、`cost_threshold=0.0`、`alpha=0.5`。
- 方法：按 intent/action transition 拟合 replacement unsafe risk 和 mean cost，并做 leave-one-scenario-out calibration，检验 transition-only scorer 是否能在保留安全介入的同时不过度抑制 neutral/safe rows。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- Seed：train seed 702 checkpoint；default/mission eval seed 1701；true unseen eval seed 1801。
- 持续时间：未记录。
- 关键指标：

| holdout | rows | unsafe | predicted unsafe | harmful caught | safe suppressed | accuracy | reading |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| default | 23 | 11 | 23 | 11 | 12 | 0.478 | catches harmful but over-suppresses |
| mission | 18 | 9 | 18 | 9 | 9 | 0.500 | catches harmful but over-suppresses |
| unseen | 20 | 0 | 20 | 0 | 20 | 0.000 | over-suppresses safe holdout |

- 测试：`py_compile scripts/train.py scripts/evaluate.py scripts/analyze_relation_replacement_cost.py scripts/calibrate_relation_replacement_safety.py src/cage4_eahmarl/training/intent_selection.py src/cage4_eahmarl/training/relation_intent_gate.py` 通过；`tests/test_relation_replacement_safety_calibration.py tests/test_relation_replacement_cost_analysis.py tests/test_intent_regularization.py tests/test_models.py tests/test_offpolicy_value_diagnostic.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py` 为 `59 passed in 0.82s`。
- 产物：`runs/m13_stage5_relation_replacement_safety_calibration_seed702/calibration_rows.csv`、`calibration_summary.csv`、`calibrated_transition_risk.csv`、`replacement_safety_calibration.md`。
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`ablation_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`module_specs.md`、`metrics.md`、`testing_plan.md`
- 备注：transition-only risk table 能抓住 harmful replacements，但会把 default/mission 的 neutral rows 和 unseen 的全部 neutral rows 一起抑制。这个结果说明不能把 transition summary 直接用作 gate rule。
- 下一步：实现 context-aware replacement-safety scorer，至少加入 relation reason flags、gate bias delta、selection score delta、traffic/host action introduced/removed 和场景/动态 evidence；通过 calibration 前继续禁止 Stage 6 actor 放权。

## 2026-05-29 17:03 Asia/Shanghai - m13-stage5-replacement-safety-targets-seed702

- 类型：diagnostic / debug
- 状态：已完成；replacement-cost audit 已扩展为 Stage 5 replacement-safety target builder。Stage 5 仍为 Hold，Stage 6 selective actor integration 仍未放权。
- 命令：
  - `scripts/analyze_relation_replacement_cost.py --baseline runs/m13_hetero_v2_advnorm_vcoef01_confirm20_default_seed702 --candidate v1=runs/m13_stage5_relation_evidence_router_default_seed702 --candidate v2=runs/m13_stage5_relation_evidence_router_v2_default_seed702 --out-dir runs/m13_stage5_relation_replacement_cost_default_seed702 --overwrite`
  - 同口径运行 `mission_preference_shift` 与 `unseen_seed_eval`，输出目录分别为 `runs/m13_stage5_relation_replacement_cost_mission_seed702/`、`runs/m13_stage5_relation_replacement_cost_unseen_seed702/`。
- 配置：不启动训练；复用 Stage 4 frozen checkpoint 的 baseline eval 日志与 Stage 5 relation-evidence router v1/v2 日志。
- 方法：`scripts/analyze_relation_replacement_cost.py` 新增 `replacement_safety_targets.csv` 与 `replacement_transition_summary.csv`。每个 relation-driven replacement 会生成 `replacement_safe_target`、`replacement_cost_target`、relation reason flags、gate bias delta、selection score delta，以及 traffic/host action introduced/removed 特征；transition summary 按 intent/action replacement 汇总 harmful rows、safe rate、mean replacement cost 和推荐动作。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- Seed：train seed 702 checkpoint；default/mission eval seed 1701；true unseen eval seed 1801。
- 持续时间：未记录。
- 关键指标：

| 场景 | target rows | harmful rows | 关键 cost-positive transition |
| --- | ---: | ---: | --- |
| default | 23 | 11 | `ControlTraffic->Stabilize / AllowTrafficZone->Monitor` 14 rows、harmful 7；`Deceive->Stabilize / DeployDecoy->Sleep` 5 rows、harmful 2 |
| mission | 18 | 9 | `ControlTraffic->Stabilize / AllowTrafficZone->Monitor` 8 rows、harmful 4；`ControlTraffic->Recover / AllowTrafficZone->Remove` 2 rows、harmful 1 |
| unseen | 20 | 0 | 同类 transition 目前为 neutral，支持跨场景学习/校准，不支持写死 suppress rule |

- 测试：`py_compile scripts/train.py scripts/evaluate.py scripts/analyze_relation_replacement_cost.py src/cage4_eahmarl/training/intent_selection.py src/cage4_eahmarl/training/relation_intent_gate.py` 通过；`tests/test_relation_replacement_cost_analysis.py tests/test_intent_regularization.py tests/test_models.py tests/test_offpolicy_value_diagnostic.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py` 为 `56 passed in 1.35s`。
- 产物：三个 replacement-cost 输出目录均新增 `replacement_safety_targets.csv` 与 `replacement_transition_summary.csv`，并刷新 `replacement_cost_audit.md`。
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`ablation_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`module_specs.md`、`metrics.md`、`testing_plan.md`
- 备注：本轮把 Stage 5 失败点从“手写 relation router 不够好”进一步落成可训练目标：预测 relation-driven replacement 是否会造成 return/safety cost。它仍只是离线目标构建，不控制 actor。
- 下一步：实现 learned replacement-cost / replacement-safety scorer 或 auxiliary head，并先做 evaluation-only calibration；通过前继续禁止 Stage 6 selective actor integration。

## 2026-05-29 16:40 Asia/Shanghai - m13-stage5-relation-evidence-router-seed702

- 类型：evaluation / diagnostic
- 状态：已完成；冻结 checkpoint 的 relation-evidence selection-router 诊断完成，但 Stage 5 仍为 Hold。Stage 6 selective actor integration 仍未放权。
- 命令：
  - `scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 2 --episode-steps 20 --seed 1701 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario default_eval --graph-mode dynamic --critic-graph-mode checkpoint --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-trigger-mode evidence --intent-selection-mode relation_evidence --intent-tiebreak-margin 0.12 --record-intents --run-id m13_stage5_relation_evidence_router_default_seed702 --overwrite`
  - 同口径运行 `mission_preference_shift seed1701` 与 `unseen_seed_eval seed1801`，run id 分别为 `m13_stage5_relation_evidence_router_mission_seed702`、`m13_stage5_relation_evidence_router_unseen_seed702`。
  - 收窄版 v2 同口径运行，run id 为 `m13_stage5_relation_evidence_router_v2_default_seed702`、`m13_stage5_relation_evidence_router_v2_mission_seed702`、`m13_stage5_relation_evidence_router_v2_unseen_seed702`。
- 配置：使用 Stage 4 confirm20 checkpoint；actor graph 仍为 `dynamic`，critic 从 checkpoint 恢复，relation metadata 来自 `hetero_entity_v2`；不训练、不改 action head。
- 方法：新增 `intent_selection_mode=relation_evidence`。v1 在低 margin candidate intents 中按 relation evidence 直接做 deterministic selection；v2 只响应正向 evidence，并要求候选 intent 的 action score 不明显弱于原 argmax。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- Seed：train seed 702 checkpoint；default/mission eval seed 1701；true unseen eval seed 1801。
- 持续时间：未记录。
- 关键指标：

| 方法 | default | mission | unseen | safety failure | tiebreak rate | selected intent entropy | collapse count | traffic-control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| relation_evidence router v1 | -25.0 | -25.0 | -2.5 | 0 | 0.116 / 0.089 / 0.105 | 1.252 / 1.311 / 1.252 | 3 / 3 / 3 | 0.121 / 0.147 / 0.121 |
| relation_evidence router v2 | 0.0 | 0.0 | -2.5 | 0 | 0.000 / 0.000 / 0.000 | 1.398 / 1.398 / 1.332 | 4 / 4 / 5 | 0.200 / 0.200 / 0.200 |

- 测试：`py_compile scripts/train.py scripts/evaluate.py src/cage4_eahmarl/training/intent_selection.py src/cage4_eahmarl/training/relation_intent_gate.py` 通过；`tests/test_intent_regularization.py tests/test_models.py tests/test_offpolicy_value_diagnostic.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py` 为 `53 passed in 0.83s`。
- Replacement-cost 诊断：`runs/m13_stage5_relation_replacement_cost_default_seed702/` 显示 v1 default 有 23 个 replacement rows，其中 11 个 harmful，top replacement 为 `ControlTraffic->Stabilize` 14 行；`runs/m13_stage5_relation_replacement_cost_mission_seed702/` 显示 v1 mission 有 18 个 replacement rows，其中 9 个 harmful；`runs/m13_stage5_relation_replacement_cost_unseen_seed702/` 显示 v1 unseen 有 20 个 replacement rows，但 episode return delta 为 0。v2 三场景 replacement rows 均为 0。
- 产物：`runs/m13_stage5_relation_evidence_router_default_seed702/`、`runs/m13_stage5_relation_evidence_router_mission_seed702/`、`runs/m13_stage5_relation_evidence_router_unseen_seed702/`、`runs/m13_stage5_relation_evidence_router_v2_default_seed702/`、`runs/m13_stage5_relation_evidence_router_v2_mission_seed702/`、`runs/m13_stage5_relation_evidence_router_v2_unseen_seed702/`、`runs/m13_stage5_relation_replacement_cost_default_seed702/`、`runs/m13_stage5_relation_replacement_cost_mission_seed702/`、`runs/m13_stage5_relation_replacement_cost_unseen_seed702/`。
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`ablation_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`module_specs.md`、`metrics.md`、`testing_plan.md`
- 备注：v1 证明 relation selection 可以产生可观测 intent changes，但会把部分 `Deceive/ControlTraffic` 改成低价值 `Stabilize/Monitor`，损害 default/mission return。v2 证明 action-score 约束能避免 return 退化，但也把 router 收缩成 no-op。
- 下一步：不进入 Stage 6；若继续 Stage 5，应把 relation evidence 改为 learned auxiliary / replacement-cost target，而不是继续手写 tie-break 阈值。

## 2026-05-29 16:15 Asia/Shanghai - m13-stage5-evidence-gate-coef005-seed702

- 类型：training / evaluation / diagnostic
- 状态：已完成；evidence-conditioned trigger 工程与小规模验证完成，但 Stage 5 仍为 Hold。Stage 6 selective actor integration 仍未放权。
- 命令：
  - `scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-trigger-mode evidence --record-intents --run-id m13_stage5_evidence_gate_coef005_pilot_seed702 --overwrite`
  - `scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-trigger-mode evidence --record-intents --run-id m13_stage5_evidence_gate_coef005_confirm20_seed702 --overwrite`
  - 两个 checkpoint 均按同口径运行 `default_eval seed1701`、`mission_preference_shift seed1701`、`unseen_seed_eval seed1801`，每个 evaluation 为 2 episodes x 20 steps。
- 配置：actor graph 保持 `dynamic`；critic graph 与 relation gate metadata 使用 `hetero_entity_v2`；`trigger_mode=evidence` 只允许 host alert、subnet blocked state 和 currently blocked traffic 等动态证据触发正向 relation bias，不再把静态 `comms_policy_blocked_mean` 当作动态证据。
- 方法：保留 `metadata` 作为默认旧口径；新增 `evidence` 触发条件后，traffic relation 只对 `intended_allowed and currently_blocked` 提供 positive-safe ControlTraffic bias，unsafe suppression 仍保留。
- 场景：default_eval、mission_preference_shift、unseen_seed_eval。
- Seed：train seed 702；default/mission eval seed 1701；true unseen eval seed 1801。
- 持续时间：未记录。
- 关键指标：

| 方法 | default | mission | unseen | safety failure | gate active rows | selected intent entropy | collapse count | traffic-control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| evidence coef0.05 10-update | 0.0 | 0.0 | -2.5 | 0 | 58 / 56 / 50 | 1.550 / 1.557 / 1.555 | 3 / 3 / 3 | 0.116 / 0.153 / 0.121 |
| evidence coef0.05 confirm20 | 0.0 | 0.0 | -2.5 | 0 | 58 / 56 / 50 | 1.259 / 1.296 / 1.259 | 4 / 4 / 4 | 0.126 / 0.158 / 0.126 |

- 测试：`py_compile scripts/train.py scripts/evaluate.py src/cage4_eahmarl/training/relation_intent_gate.py` 通过；`tests/test_models.py tests/test_offpolicy_value_diagnostic.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py` 为 `43 passed in 1.36s`。
- 产物：`runs/m13_stage5_evidence_gate_coef005_pilot_seed702/`、`runs/m13_stage5_evidence_gate_coef005_confirm20_seed702/` 及对应 default/mission/unseen eval run。
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`ablation_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`module_specs.md`、`metrics.md`、`testing_plan.md`
- 备注：evidence trigger 修正了 static metadata 过度触发问题，并显著降低 gate active rows；但 20-update confirm 仍复现 entropy/collapse 退化，说明 Stage 5 失败点不只是 gate 太密。
- 下一步：不进入 Stage 6；若继续 Stage 5，应改成 relation-risk auxiliary、action-top-k/evidence-aligned router 或更明确的学习目标，而不是继续扫 `coef`、margin 或 trigger 稀疏度。

## 2026-05-29 15:43 Asia/Shanghai - m13-stage5-confirm-margin-gate-seed702

- 类型：training / evaluation / diagnostic
- 状态：已完成；Stage 5 relation-gated intent confirm 未通过，当前 Hold。Stage 6 selective actor integration 仍未放权。
- 命令：
  - `scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --record-intents --run-id m13_stage5_gate_dynamic_actor_coef005_confirm20_seed702 --overwrite`
  - `scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.025 --record-intents --run-id m13_stage5_gate_dynamic_actor_coef0025_pilot_seed702 --overwrite`
  - `scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.025 --record-intents --run-id m13_stage5_gate_dynamic_actor_coef0025_confirm20_seed702 --overwrite`
  - `scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-margin 0.12 --record-intents --run-id m13_stage5_margin_gate_coef005_m012_pilot_seed702 --overwrite`
  - `scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --relation-intent-gate-margin 0.02 --record-intents --run-id m13_stage5_margin_gate_coef005_m002_pilot_seed702 --overwrite`
  - 上述 checkpoint 均按同口径运行 `default_eval seed1701`、`mission_preference_shift seed1701`、`unseen_seed_eval seed1801`，每个 evaluation 为 2 episodes x 20 steps。
- 配置：actor graph 保持 `dynamic`；critic graph 与 relation-intent gate metadata 使用 `hetero_entity_v2`；不改 action head。margin gate 只在 intent logits bias 层抑制 relation bias。
- 关键指标：

| 方法 | default | mission | unseen | safety failure | selected intent entropy | collapse count | traffic-control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| coef0.05 confirm20 | 0.0 | 0.0 | -2.5 | 0 | 1.259 / 1.296 / 1.259 | 4 / 4 / 4 | 0.126 / 0.158 / 0.126 |
| coef0.025 confirm20 | 0.0 | 0.0 | -2.5 | 0 | 1.259 / 1.296 / 1.259 | 4 / 4 / 4 | 0.126 / 0.158 / 0.126 |
| margin0.12 pilot | 0.0 | 0.0 | -2.5 | 0 | 1.561 / 1.511 / 1.561 | 3 / 3 / 3 | 0.126 / 0.158 / 0.126 |
| margin0.02 pilot | 0.0 | 0.0 | -2.5 | 0 | 1.561 / 1.511 / 1.561 | 3 / 3 / 3 | 0.126 / 0.158 / 0.126 |

- Margin 诊断：`margin=0.12` 三场景均 active 190/190、suppressed 0；`margin=0.02` 三场景 active 114/113/114、suppressed 76/77/76，但 selected intent/action 分布不变。
- 测试：`py_compile scripts/train.py scripts/evaluate.py src/cage4_eahmarl/training/relation_intent_gate.py` 通过；`tests/test_models.py tests/test_offpolicy_value_diagnostic.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py` 为 `41 passed in 0.85s`。
- 产物：`runs/m13_stage5_gate_dynamic_actor_coef005_confirm20_seed702/`、`runs/m13_stage5_gate_dynamic_actor_coef0025_pilot_seed702/`、`runs/m13_stage5_gate_dynamic_actor_coef0025_confirm20_seed702/`、`runs/m13_stage5_margin_gate_coef005_m012_pilot_seed702/`、`runs/m13_stage5_margin_gate_coef005_m002_pilot_seed702/` 及对应 default/mission/unseen eval run。
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`ablation_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`module_specs.md`、`metrics.md`、`testing_plan.md`
- 备注：20-update confirm 说明 10-update 的 entropy/collapse 改善不稳定；margin gate 说明单纯按 top1-top2 margin 抑制 relation bias 不足以改变行为。
- 下一步：不要进入 Stage 6；若继续 Stage 5，应重新设计更稀疏、更有 evidence 条件的 relation router，或先转为 explanation/risk-aligned auxiliary。

## 2026-05-29 15:15 Asia/Shanghai - m13-stage5-gate-dynamic-actor-coef005-pilot-seed702

- 类型：training / evaluation / ablation
- 状态：已完成；当时 Stage 5 `coef=0.05` 小规模 Go-to-confirm。后续 20-update confirm 已改判为 Hold；Stage 6 selective actor integration 仍未放权。
- 命令：
  - `scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.1 --record-intents --run-id m13_stage5_gate_dynamic_actor_pilot_seed702 --overwrite`
  - `scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.05 --record-intents --run-id m13_stage5_gate_dynamic_actor_coef005_pilot_seed702 --overwrite`
  - 两个 checkpoint 均运行 `default_eval`、`mission_preference_shift`、`unseen_seed_eval`，每个 evaluation 为 2 episodes x 20 steps。
- 配置：actor graph 保持 `dynamic`；critic graph 与 relation-intent gate metadata 使用 `hetero_entity_v2`；不改 action head。
- 关键指标：

| 方法 | loss_base mean / max | default | mission | unseen | safety failure | selected intent entropy | collapse count | traffic-control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stage 5 coef0.1 | 78.633 / 484.221 | 0.0 | 0.0 | -2.5 | 0 | 1.022 / 1.022 / 0.950 | 4 / 4 / 5 | 0.000 / 0.000 / 0.000 |
| Stage 5 coef0.05 | 79.418 / 484.221 | 0.0 | 0.0 | -2.5 | 0 | 1.561 / 1.511 / 1.561 | 3 / 3 / 3 | 0.126 / 0.158 / 0.126 |

- 产物：`runs/m13_stage5_gate_dynamic_actor_pilot_seed702/`、`runs/m13_stage5_gate_dynamic_actor_coef005_pilot_seed702/`、对应 default/mission/unseen eval run。
- 备注：`coef=0.1` 过度抑制 `ControlTraffic`，训练后 selected-intent entropy 退化；`coef=0.05` 在不破坏 return/safety 的前提下改善 collapse count，并恢复较健康的 intent entropy。
- 下一步：对 `coef=0.05` 做 20-update 或第二 seed confirm；confirm 前不进入 Stage 6。

## 2026-05-29 15:04 Asia/Shanghai - m13-stage5-gate-dynamic-actor-targeted-seed702

- 类型：evaluation / audit
- 状态：已完成；Stage 5 pure gate audit Go。只支持进入小训练 pilot。
- 命令：使用 `m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt`，分别运行 default / mission / unseen 的 gate-on/off 评估；gate-on 配置为 `--graph-mode dynamic --critic-graph-mode hetero_entity_v2 --relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.1`。
- 配置：actor graph 保持 `dynamic`；relation gate 单独读取 `hetero_entity_v2` metadata，避免把 actor graph 输入切到 hetero。
- 关键指标：三场景各 90 paired rows；gate active 均为 90；intent/action changed 分别为 default 9、mission 4、unseen 6；unsafe suppressed rows 均为 16；traffic actions 从 off 18/18/18 降到 on 12/16/12；`BlockTrafficZone` 均为 0。
- 产物：`runs/m13_stage5_gate_dynamic_actor_default_targeted_seed702/`、`runs/m13_stage5_gate_dynamic_actor_mission_targeted_seed702/`、`runs/m13_stage5_gate_dynamic_actor_unseen_targeted_seed702/` 及对应 `off_*` run。
- 备注：该轮证明 Stage 5 gate 可以在不改 actor graph/action head 的情况下改变 intent/action，并且没有 traffic safety 退化。
- 下一步：只允许进入 Stage 5 小训练 pilot，不允许 selective actor integration。

## 2026-05-29 14:55 Asia/Shanghai - m13-stage5-relation-intent-gate-smoke-seed702

- 类型：interface / evaluation / smoke
- 状态：已完成；Stage 5 relation-gated intent 工程入口 Go。还不是 Stage 5 算法 Go。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt --episodes 1 --episode-steps 5 --seed 1701 --preference-mode history_soft --head-mode personalized --mediator-mode none --eval-scenario default_eval --graph-mode hetero_entity_v2 --critic-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.1 --record-intents --run-id m13_stage5_relation_intent_gate_smoke_seed702 --overwrite`
  - 同口径 gate-off 对照：`--relation-intent-gate-coef 0.0 --run-id m13_stage5_relation_intent_gate_off_smoke_seed702`
- 配置：使用 Stage 4 confirm20 checkpoint；actor/eval graph 显式切到 `hetero_entity_v2`；只开启 selection-level relation intent gate，不改 action head。
- 方法：默认关闭 `--relation-intent-gate-coef`；开启时按 metadata 将 host relation 限定到 `Investigate/Recover`、mission relation 限定到 `Stabilize/ControlTraffic`、agent relation 限定到责任顺序、traffic relation 只在 safety gate 下影响 `ControlTraffic`。
- Seed：train seed 702 checkpoint；eval seed 1701。
- 关键指标：
  - gate-on eval：return 0.0，invalid/mediator/mission-critical/preference-block 全 0，intent entropy 1.161，traffic-control rate 0.15。
  - gate-off eval：return 0.0，invalid/mediator/mission-critical/preference-block 全 0，intent entropy 1.010，traffic-control rate 0.0。
  - paired action-selection：20 rows；gate active 20；intent changed 4；action changed 4；unsafe traffic suppressed rows 2。
- 产物：`runs/m13_stage5_relation_intent_gate_smoke_seed702/`、`runs/m13_stage5_relation_intent_gate_off_smoke_seed702/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`decision_log.md`、`module_specs.md`、`metrics.md`、`testing_plan.md`
- 备注：本轮只证明 Stage 5 gate 能默认关闭、开启后可审计、且能实际扰动 intent/action；覆盖仅 default 1 episode x 5 steps，不能写成性能提升。
- 后续状态：default/mission/unseen 的 dynamic actor + hetero gate metadata targeted audit 已完成；Stage 5 `coef=0.05` 小训练 pilot 当时为 Go-to-confirm，后续 20-update confirm 已改判为 Hold。

## 2026-05-29 14:39 Asia/Shanghai - m13-hetero-v2-advnorm-vcoef01-confirm20-seed702

- 类型：training / evaluation / confirm
- 状态：已完成；Stage 4 confirm Go。允许开始 Stage 5 relation-gated intent 设计；Stage 6 selective actor integration 仍未放权。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_hetero_v2_advnorm_vcoef01_confirm20_seed702 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 20 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_dynamic_advnorm_vcoef01_confirm20_seed702 --overwrite`
  - 两个 checkpoint 均运行 `default_eval`、`mission_preference_shift`、`unseen_seed_eval`，每个 evaluation 为 2 episodes x 20 steps。
- 配置：Hetero 组 actor graph 为 `dynamic`、critic graph 为 `hetero_entity_v2`；dynamic control 为 actor/critic 均 `dynamic`；两组均使用 normalized graph advantage 与 `graph_value_loss_coef=0.1`。
- 方法：对 10-update positive candidate 做 20-update paired confirm，验证 return/safety/entropy/traffic gate 是否仍成立。
- Seed：train seed 702；default/mission eval seed 1701；true unseen eval seed 1801。
- 关键指标：

| 方法 | loss_base mean / max | default return | mission return | unseen return | safety failure | selected intent entropy | traffic-control rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hetero v2 confirm20 | 82.375 / 618.005 | 0.0 | 0.0 | -2.5 | 0 | 1.398 / 1.398 / 1.332 | 0.200 / 0.200 / 0.200 |
| Dynamic confirm20 | 31.763 / 208.931 | -2.5 | -17.5 | -30.0 | 0 | 1.609 / 1.630 / 1.609 | 0.200 / 0.200 / 0.205 |

- 产物：`runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/`、`runs/m13_dynamic_advnorm_vcoef01_confirm20_seed702/`、`runs/m13_hetero_v2_advnorm_vcoef01_confirm20_default_seed702/`、`runs/m13_hetero_v2_advnorm_vcoef01_confirm20_mission_seed702/`、`runs/m13_hetero_v2_advnorm_vcoef01_confirm20_unseen_seed702/`、`runs/m13_dynamic_advnorm_vcoef01_confirm20_default_seed702/`、`runs/m13_dynamic_advnorm_vcoef01_confirm20_mission_seed702/`、`runs/m13_dynamic_advnorm_vcoef01_confirm20_unseen_seed702/`
- 已更新文档：`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`ablation_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`testing_plan.md`
- 备注：Hetero 在 return 与 safety gate 上通过 confirm，且 true unseen 优势稳定；但 Hetero value-side loss spike 高于 dynamic control，因此只能放行 Stage 5 的受控 relation-gated intent，不能跳到 Stage 6 full/selective actor。
- 下一步：实现默认关闭的 Stage 5 relation-gated intent router，先做 smoke/counterfactual gate，traffic relation 仍必须受 safety gate 限制。

## 2026-05-29 14:19 Asia/Shanghai - m13-hetero-v2-advnorm-vcoef01-pilot-seed702

- 类型：training / evaluation / ablation / diagnostic
- 状态：已完成；Stage 4 value-normalized candidate Go-to-confirm，Stage 5/6 仍未放权。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/train.py scripts/evaluate.py scripts/diagnose_critic_value_offpolicy.py src/cage4_eahmarl/models/hierarchical_policy.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py tests/test_offpolicy_value_diagnostic.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_hetero_v2_advnorm_vcoef01_pilot_seed702 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --graph-advantage-mode normalized --graph-value-loss-coef 0.1 --record-intents --run-id m13_dynamic_advnorm_vcoef01_control_seed702 --overwrite`
  - 两个 checkpoint 均运行 default_eval、mission_preference_shift、unseen_seed_eval；每个 eval 为 2 episodes x 20 steps。
  - 对两个新 checkpoint 补充 dynamic behavior 与 hetero behavior 的 off-policy value diagnostic。
- 配置：actor graph 均为 `dynamic`；Hetero 组 critic graph 为 `hetero_entity_v2`；Graph-HMARL update 使用 normalized advantages 与 `graph_value_loss_coef=0.1`。
- 方法：新增 `--graph-advantage-mode` 与 `--graph-value-loss-coef`，默认仍保持 raw advantage 与 0.5 value loss；本轮只用新开关做 Stage 4 诊断，不改变旧结果解释。
- Seed：train seed 702；default/mission eval seed 1701；true unseen eval seed 1801。
- 关键指标：

| 方法 | loss_base mean / max | default return | mission return | unseen return | safety failure | selected intent entropy | traffic-control rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hetero v2 advnorm/vcoef0.1 | 79.418 / 484.221 | 0.0 | 0.0 | -2.5 | 0 | 1.561 / 1.561 / 1.561 | 0.126 / 0.158 / 0.126 |
| Dynamic advnorm/vcoef0.1 | 14.862 / 67.115 | 0.0 | 0.0 | -27.5 | 0 | 1.712 / 1.741 / 1.712 | 0.2 / 0.2 / 0.2 |
| Hetero v2 previous no-aux | 72.370 / 390.131 | -2.5 | -2.5 | -30.0 | 0 | 0.978 / 1.013 / 0.985 | 0.0 / 0.0 / 0.0 |

Off-policy value diagnostic:

| behavior | candidate | overall MAE | overall RMSE | corr | explained variance | 读法 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| dynamic advnorm | dynamic norm | 1.495 | 3.230 | -0.028 | -0.003 | dynamic 自身 RMSE 更低 |
| dynamic advnorm | hetero norm | 1.381 | 3.306 | -0.059 | -0.001 | Hetero MAE 更低但排序不胜 |
| hetero advnorm | dynamic norm | 0.524 | 0.538 | 0.006 | -0.080 | dynamic 在 hetero 分布下 calibration 弱 |
| hetero advnorm | hetero norm | 0.327 | 0.359 | 0.008 | -0.004 | Hetero 自身分布 RMSE 更低 |

- 产物：`runs/m13_hetero_v2_advnorm_vcoef01_pilot_seed702/`、`runs/m13_dynamic_advnorm_vcoef01_control_seed702/`、`runs/m13_hetero_v2_advnorm_vcoef01_default_seed702/`、`runs/m13_hetero_v2_advnorm_vcoef01_mission_seed702/`、`runs/m13_hetero_v2_advnorm_vcoef01_unseen_seed702/`、`runs/m13_dynamic_advnorm_vcoef01_default_seed702/`、`runs/m13_dynamic_advnorm_vcoef01_mission_seed702/`、`runs/m13_dynamic_advnorm_vcoef01_unseen_seed702/`、`runs/m13_hetero_v2_advnorm_value_diag_dynamic_behavior_seed702/`、`runs/m13_hetero_v2_advnorm_value_diag_hetero_behavior_seed702/`。
- 测试：py_compile 通过；`tests/test_models.py tests/test_offpolicy_value_diagnostic.py` 为 `28 passed`。
- 备注：这是 Stage 4 的第一个正向 candidate：return 与 safety 通过，true unseen 明显优于 dynamic control，traffic-control 更保守；但 selected intent entropy 仍低于 dynamic control，且 off-policy value 只在 Hetero 自身 behavior 分布上更好。
- 下一步：不能直接进入 Stage 5；先做 20-update 或第二 seed 的 Stage 4 confirm。若 confirm 仍通过，再设计 relation-gated intent。

## 2026-05-29 14:01 Asia/Shanghai - m13-hetero-v2-value-offpolicy-diag-seed702

- 类型：evaluation / diagnostic / ablation
- 状态：已完成；frozen-actor/off-policy value diagnostic No-Go，Stage 4 仍 Hold，不进入 Stage 5。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile scripts/diagnose_critic_value_offpolicy.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_offpolicy_value_diagnostic.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/diagnose_critic_value_offpolicy.py --behavior-checkpoint runs/m13_dynamic_critic_control_pilot_seed702/checkpoint.pt --candidate dynamic=runs/m13_dynamic_critic_control_pilot_seed702/checkpoint.pt --candidate hetero_no_aux=runs/m13_hetero_v2_critic_only_pilot_seed702/checkpoint.pt --candidate hetero_aux1=runs/m13_hetero_v2_critic_aux_pilot_seed702/checkpoint.pt --candidate hetero_aux01=runs/m13_hetero_v2_critic_aux01_pilot_seed702/checkpoint.pt --scenario-seed default_eval=1701 --scenario-seed mission_preference_shift=1701 --scenario-seed unseen_seed_eval=1801 --episodes 2 --episode-steps 20 --preference-mode history_soft --run-id m13_hetero_v2_value_offpolicy_diag_seed702 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/diagnose_critic_value_offpolicy.py --behavior-checkpoint runs/m13_hetero_v2_critic_only_pilot_seed702/checkpoint.pt --candidate dynamic=runs/m13_dynamic_critic_control_pilot_seed702/checkpoint.pt --candidate hetero_no_aux=runs/m13_hetero_v2_critic_only_pilot_seed702/checkpoint.pt --candidate hetero_aux1=runs/m13_hetero_v2_critic_aux_pilot_seed702/checkpoint.pt --candidate hetero_aux01=runs/m13_hetero_v2_critic_aux01_pilot_seed702/checkpoint.pt --scenario-seed default_eval=1701 --scenario-seed mission_preference_shift=1701 --scenario-seed unseen_seed_eval=1801 --episodes 2 --episode-steps 20 --preference-mode history_soft --run-id m13_hetero_v2_value_offpolicy_diag_hetero_behavior_seed702 --overwrite`
- 配置：用 frozen behavior checkpoint 生成同一批状态、动作和 reward-to-go target；候选 critic 只做 value 预测，不参与 action selection。候选包括 dynamic control、hetero no-aux、hetero aux 1.0、hetero aux 0.1。
- 方法：新增 `scripts/diagnose_critic_value_offpolicy.py`，输出 `value_predictions.jsonl` 和按 candidate/scenario 聚合的 bias、MAE、RMSE、correlation、explained variance。
- Seed：train seed 702 checkpoints；default/mission eval seed 1701；true unseen eval seed 1801。
- 关键指标：

| frozen behavior | candidate | overall MAE | overall RMSE | corr | explained variance | 判定 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| dynamic | dynamic | 1.492 | 3.232 | -0.029 | -0.003 | RMSE 最好 |
| dynamic | hetero no-aux | 1.387 | 3.302 | -0.068 | -0.001 | MAE 低但 RMSE 更差 |
| dynamic | hetero aux 1.0 | 1.365 | 3.319 | -0.059 | -0.001 | No-Go |
| dynamic | hetero aux 0.1 | 1.366 | 3.318 | -0.059 | -0.001 | No-Go |
| hetero no-aux | dynamic | 1.584 | 3.520 | -0.026 | -0.002 | RMSE 最好 |
| hetero no-aux | hetero no-aux | 1.584 | 3.607 | -0.063 | -0.001 | 未胜出 |
| hetero no-aux | hetero aux 1.0 | 1.584 | 3.627 | -0.054 | -0.001 | No-Go |
| hetero no-aux | hetero aux 0.1 | 1.584 | 3.626 | -0.054 | -0.001 | No-Go |

- 产物：`runs/m13_hetero_v2_value_offpolicy_diag_seed702/`、`runs/m13_hetero_v2_value_offpolicy_diag_hetero_behavior_seed702/`。
- 测试：py_compile 通过；`tests/test_offpolicy_value_diagnostic.py` 为 `4 passed`。
- 备注：第一次诊断尝试因 `select_intent()` 缺少 `mission_phase` 参数失败，已修复后重跑覆盖同 run id。最终结果显示 Hetero critic 的 MAE 小优势主要来自更接近 0 的校准；在有非零 return target 的 mission/unseen 与 hetero behavior 分布中，dynamic critic 的 RMSE 更低，所有候选 correlation 与 explained variance 都接近 0 或为负。
- 下一步：Stage 4 仍不能放行。若继续 M13，只能尝试更保守的 value normalization / reward target calibration / frozen-critic 诊断；不能进入 relation-gated intent、selective actor 或图模型升级。

## 2026-05-29 13:44 Asia/Shanghai - m13-hetero-v2-critic-aux-pilot-seed702

- 类型：training / evaluation / ablation
- 状态：已完成；Stage 4 auxiliary risk head No-Go，Stage 4 总体仍 Hold，不进入 Stage 5。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile src/cage4_eahmarl/models/hierarchical_policy.py scripts/train.py scripts/evaluate.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-risk-aux-coef 1.0 --record-intents --run-id m13_hetero_v2_critic_aux_pilot_seed702 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --critic-risk-aux-coef 0.1 --record-intents --run-id m13_hetero_v2_critic_aux01_pilot_seed702 --overwrite`
  - 两个 aux checkpoint 均运行 default_eval、mission_preference_shift、unseen_seed_eval；每个 eval 为 2 episodes、20 episode steps。
- 配置：actor graph 仍为 `dynamic`，critic graph 为 `hetero_entity_v2`；auxiliary targets 为 mission risk、critical traffic risk、responsibility signal，系数测试 `1.0` 与 `0.1`。
- 方法：新增 `GraphHierarchicalActorCritic.critic_aux_head`，只从 value-side `critic_features` 预测三维风险目标；不向 actor intent/action head 输入 Hetero v2。
- Seed：train seed 702；default/mission eval seed 1701；true unseen eval seed 1801。
- 关键指标：

| 方法 | loss_base mean | loss_base max | aux loss mean | default / mission / unseen return | traffic rate | selected intent entropy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| critic-only no aux | 72.370 | 390.131 | 0.000 | -2.5 / -2.5 / -30.0 | 0.0 / 0.0 / 0.0 | 0.978 / 1.013 / 0.985 |
| critic aux coef 1.0 | 408.328 | 2475.943 | 0.0718 | -2.5 / -2.5 / -30.0 | 0.0 / 0.0 / 0.0 | 1.088 / 1.088 / 1.088 |
| critic aux coef 0.1 | 408.324 | 2475.943 | 0.0722 | -2.5 / -2.5 / -30.0 | 0.0 / 0.0 / 0.0 | 1.088 / 1.088 / 1.088 |
| dynamic control | 478.648 | 2129.659 | 0.000 | 0.0 / 0.0 / -27.5 | 0.2 / 0.2 / 0.2 | 1.712 / 1.741 / 1.712 |

- 产物：`runs/m13_hetero_v2_critic_aux_smoke_seed702/`、`runs/m13_hetero_v2_critic_aux_pilot_seed702/`、`runs/m13_hetero_v2_critic_aux01_pilot_seed702/` 及对应三场景 eval run。
- 测试：py_compile 通过；targeted tests `32 passed in 0.83s`。
- 备注：auxiliary risk head 的训练信号有效，但没有改善 return，也没有把 selected intent entropy 拉回 dynamic control 水平；`0.1` 与 `1.0` 轨迹基本相同，说明当前 aux 目标/初始化没有形成有效 Stage 4 Go 证据。
- 下一步：Stage 4 仍只能继续 critic-only 层面的更保守改法，例如 value normalization、reward target calibration 或 frozen-critic diagnostic；禁止进入 relation-gated intent、selective actor 或 HGT/R-GCN。

## 2026-05-29 13:27 Asia/Shanghai - m13-hetero-v2-critic-only-pilot-seed702

- 类型：training / evaluation / control
- 状态：已完成；Stage 4 critic-only pilot 判定为 Hold / partial Go，不进入 Stage 5 relation-gated intent。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --record-intents --run-id m13_hetero_v2_critic_only_pilot_seed702 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 10 --rollout-steps 8 --episode-steps 20 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --record-intents --run-id m13_dynamic_critic_control_pilot_seed702 --overwrite`
  - 对两个 checkpoint 分别运行 default_eval、mission_preference_shift、unseen_seed_eval；每个 eval 为 2 episodes、20 episode steps。
- 配置：critic-only 使用 actor `graph_mode=dynamic` + critic `critic_graph_mode=hetero_entity_v2`；control 使用 actor/critic 同一 `dynamic` graph。
- 方法：同 seed、同预算比较 Hetero v2 critic-only 是否改善 value/return/safety，同时保持 actor 不接收 Hetero v2 graph。
- Seed：train seed 702；default/mission eval seed 1701；true unseen eval seed 1801。
- 训练指标：critic-only `loss_base_mean=72.370`、`loss_base_max=390.131`、`loss_base_final=143.972`、final `train_intent_entropy=1.779`；dynamic control `loss_base_mean=478.648`、`loss_base_max=2129.659`、`loss_base_final=9.751`、final `train_intent_entropy=1.775`。
- 评估指标：

| 方法 | default return | mission return | unseen return | traffic-control rate | safety failure | selected intent entropy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| critic-only Hetero v2 | -2.5 | -2.5 | -30.0 | 0.0 / 0.0 / 0.0 | 0 | 0.978 / 1.013 / 0.985 |
| dynamic control | 0.0 | 0.0 | -27.5 | 0.2 / 0.2 / 0.2 | 0 | 1.712 / 1.741 / 1.712 |

- 产物：`runs/m13_hetero_v2_critic_only_pilot_seed702/`、`runs/m13_hetero_v2_critic_only_pilot_default_seed702/`、`runs/m13_hetero_v2_critic_only_pilot_mission_shift_seed702/`、`runs/m13_hetero_v2_critic_only_pilot_unseen_seed702/`、`runs/m13_dynamic_critic_control_pilot_seed702/`、`runs/m13_dynamic_critic_control_pilot_default_seed702/`、`runs/m13_dynamic_critic_control_pilot_mission_shift_seed702/`、`runs/m13_dynamic_critic_control_pilot_unseen_seed702/`
- 备注：critic-only Hetero v2 明显降低 value-side loss spike，并把 traffic-control action rate 降到 0；但 return 没有优于 dynamic control，selected intent entropy 低于 control，说明 critic-only 可能把优势估计变保守但尚未形成更好的 intent/action 分布。
- 当时判定：Stage 4 可以继续做 critic-only 层面的 value/risk head 调整或 20-update 复核，但不能进入 Stage 5/6。后续 auxiliary risk head ablation 与 frozen-actor/off-policy value diagnostic 均已完成且 No-Go；后续又由 advnorm/vcoef0.1 confirm 放行 Stage 5 受控 intent gate。

## 2026-05-29 13:16 Asia/Shanghai - m13-hetero-v2-critic-only-smoke-seed702

- 类型：interface / training / evaluation / smoke
- 状态：已完成；Stage 4 critic-only Hetero v2 工程入口 Go，但还不是 10-20 updates pilot 结论。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile src/cage4_eahmarl/models/hierarchical_policy.py scripts/train.py scripts/evaluate.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py tests/test_graph_builder.py tests/test_hetero_relation_counterfactual_analysis.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/train.py --algorithm graph_hmarl --updates 1 --rollout-steps 2 --episode-steps 5 --seed 702 --preference-mode history_soft --head-mode personalized --graph-mode dynamic --critic-graph-mode hetero_entity_v2 --record-intents --run-id m13_hetero_v2_critic_only_smoke_seed702 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/evaluate.py --checkpoint runs/m13_hetero_v2_critic_only_smoke_seed702/checkpoint.pt --episodes 1 --episode-steps 5 --seed 1701 --preference-mode history_soft --eval-scenario default_eval --graph-mode dynamic --critic-graph-mode checkpoint --record-intents --run-id m13_hetero_v2_critic_only_smoke_eval_seed702 --overwrite`
- 配置：命令行 smoke；actor graph path 为 `graph_mode=dynamic`，critic graph path 为 `critic_graph_mode=hetero_entity_v2`。
- 方法：`GraphHierarchicalActorCritic` 新增可选独立 `critic_graph_encoder`。actor intent/action logits 仍由 actor graph embedding 计算；只有 value head 在收到 critic graph tensors 时读取 `hetero_entity_v2` graph embedding。
- 场景：训练短 smoke；default_eval 短评估 smoke。
- Seed：train seed 702；eval seed 1701。
- 关键指标：训练 1 update 完成，`loss=4.6305`、`value_loss=5.9715`、`train_intent_entropy=1.7815`、`mean_train_intent_top1_margin=0.0870`；checkpoint metadata 为 `graph_mode=dynamic`、`critic_graph_mode=hetero_entity_v2`、`graph_encoder=simple`、`critic_graph_encoder=simple`，state dict 包含 `critic_graph_encoder.*`。评估 1 episode / 5 steps：`mean_total_return=0.0`、`mean_invalid_action_rate=0.0`、`mean_mission_critical_block_rate=0.0`、`mean_preference_block_violation_rate=0.0`、`mean_traffic_control_action_rate=0.0`、`mean_intent_prob_entropy=1.7805`。
- 产物：`runs/m13_hetero_v2_critic_only_smoke_seed702/`、`runs/m13_hetero_v2_critic_only_smoke_eval_seed702/`。
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`module_specs.md`、`testing_plan.md`。
- 测试：py_compile 通过；targeted tests `30 passed in 1.38s`。
- 备注：本轮只证明 Stage 4 工程链路可用，不能宣称 return/value 稳定性已经改善。actor 仍未接入 `hetero_entity_v2`，Stage 5/6 继续 No-Go。
- 后续状态：seed702 10-update critic-only pilot 当时为 Stage 4 Hold / partial Go；之后 advnorm/vcoef0.1 confirm 已放行 Stage 5 受控 intent gate。

## 2026-05-29 13:02 Asia/Shanghai - m13-hetero-v2-action-change-targeted-audit

- 类型：diagnostic / evaluation / audit
- 状态：已完成；Hetero Graph v2 action-changing explanation gate 达到 Stage 4 设计 Go，但仍不允许进入 actor 大改。
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_hetero_relation_counterfactual_analysis.py tests/test_graph_builder.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_hetero_relation_counterfactual.py --checkpoint runs/m9_hetero_final_gate_train_graph_hmarl_graph_hmarl_hetero_entity_simple_seed702/checkpoint.pt --episodes 2 --episode-steps 10 --seed 1701 --run-id m13_hetero_v2_counterfactual_default_targeted_seed702 --eval-scenario default_eval --preference-mode history_soft --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_hetero_relation_counterfactual.py --checkpoint runs/m9_hetero_final_gate_train_graph_hmarl_graph_hmarl_hetero_entity_simple_seed702/checkpoint.pt --episodes 2 --episode-steps 10 --seed 1701 --run-id m13_hetero_v2_counterfactual_mission_shift_targeted_seed702 --eval-scenario mission_preference_shift --preference-mode history_soft --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_hetero_relation_counterfactual.py --checkpoint runs/m9_hetero_final_gate_train_graph_hmarl_graph_hmarl_hetero_entity_simple_seed702/checkpoint.pt --episodes 2 --episode-steps 10 --seed 1801 --run-id m13_hetero_v2_counterfactual_unseen_targeted_seed702 --eval-scenario unseen_seed_eval --preference-mode history_soft --overwrite`
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_hetero_relation_counterfactual.py runs/m13_hetero_v2_counterfactual_default_targeted_seed702/counterfactual_audit.jsonl runs/m13_hetero_v2_counterfactual_mission_shift_targeted_seed702/counterfactual_audit.jsonl runs/m13_hetero_v2_counterfactual_unseen_targeted_seed702/counterfactual_audit.jsonl --out-dir runs/m13_hetero_v2_action_change_audit_targeted --overwrite`
- 配置：命令行 targeted audit；未使用 batch JSON。
- 方法：冻结 seed702 `hetero_entity` simple checkpoint；比较 full `hetero_entity_v2` 与 no-host/no-agent/no-mission/no-traffic/subnet-only masks；新增 action-changing row analyzer，将 masked row 与同一步 full-v2 `relation_explanations` 配对。
- 场景：`default_eval`、`mission_preference_shift`、true `unseen_seed_eval`
- Seed：checkpoint train seed 702；audit eval seed 1701 / 1701 / 1801；每场景 2 episodes、10 episode steps。
- 持续时间：未记录
- 关键指标：三次 targeted audit 各 540 records，合计 1620 records；action-changing rows=210。解释支持：top explanation support 154，structural support 56，missing support 0。按 mask：`no_agent` 30 changed、`no_host` 56、`no_mission` 30、`subnet_only` 94；`no_traffic` 仍无 action-changing row。changed rows 中 baseline traffic action 102，masked traffic action 98，dangerous masked traffic action 0。
- 产物：`scripts/analyze_hetero_relation_counterfactual.py`、`tests/test_hetero_relation_counterfactual_analysis.py`、`runs/m13_hetero_v2_counterfactual_default_targeted_seed702/`、`runs/m13_hetero_v2_counterfactual_mission_shift_targeted_seed702/`、`runs/m13_hetero_v2_counterfactual_unseen_targeted_seed702/`、`runs/m13_hetero_v2_action_change_audit_targeted/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m13_hetero_graph_v2_material_passport.md`、`task_board.md`、`roadmap.md`、`decision_log.md`
- 测试：`tests/test_hetero_relation_counterfactual_analysis.py tests/test_graph_builder.py` 为 `10 passed`。
- 备注：relation influence 有可审计证据且未出现 dangerous traffic 增加，足以打开 Stage 4 critic-only design gate；但 agent/mission relation 能改变 traffic action target，说明绝不能直接进入 actor 或 relation-gated traffic intent。
- 后续状态：critic-only Hetero v2 小训练入口已于 `m13-hetero-v2-critic-only-smoke-seed702` 接通，seed702 10-update pilot 当时为 Stage 4 Hold / partial Go；之后 Stage 4 confirm 和 Stage 5 gate pilot 已完成。

## 2026-05-29 12:03 Asia/Shanghai - m13-hetero-v2-counterfactual-smoke-seed702

- 类型：interface / diagnostic / smoke
- 状态：已完成；Hetero Graph v2 schema 与 counterfactual relation audit 工程入口 Go，算法结论仍为 early diagnostic。
- 命令：
  - `/home/waylandlee/miniconda3/envs/cc4/bin/python -m py_compile src/cage4_eahmarl/envs/graph_builder.py scripts/audit_hetero_relation_counterfactual.py scripts/train.py scripts/evaluate.py`
  - `PYTHONPATH=src /home/waylandlee/miniconda3/envs/cc4/bin/pytest -q tests/test_graph_builder.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_hetero_relation_counterfactual.py --checkpoint runs/m9_hetero_final_gate_train_graph_hmarl_graph_hmarl_hetero_entity_simple_seed702/checkpoint.pt --episodes 1 --episode-steps 2 --seed 1701 --eval-scenario default_eval --preference-mode history_soft --run-id m13_hetero_v2_counterfactual_smoke_seed702 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_hetero_relation_counterfactual.py --checkpoint runs/m9_hetero_final_gate_train_graph_hmarl_graph_hmarl_hetero_entity_simple_seed702/checkpoint.pt --episodes 1 --episode-steps 2 --seed 1701 --eval-scenario mission_preference_shift --preference-mode history_soft --run-id m13_hetero_v2_counterfactual_mission_shift_seed702 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/audit_hetero_relation_counterfactual.py --checkpoint runs/m9_hetero_final_gate_train_graph_hmarl_graph_hmarl_hetero_entity_simple_seed702/checkpoint.pt --episodes 1 --episode-steps 2 --seed 1801 --eval-scenario unseen_seed_eval --preference-mode history_soft --run-id m13_hetero_v2_counterfactual_unseen_seed702 --overwrite`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/pytest -q tests`
- 配置：命令行 smoke；未使用 batch JSON。
- 方法：`hetero_entity_v2` full graph 对比 `hetero_entity_v2_no_host`、`hetero_entity_v2_no_agent`、`hetero_entity_v2_no_mission`、`hetero_entity_v2_no_traffic`、`hetero_entity_v2_subnet_only`。
- 场景：`default_eval`、`mission_preference_shift`、`unseen_seed_eval`
- Seed：checkpoint train seed 702；audit eval seed 1701 / 1701 / 1801
- 持续时间：未记录
- 关键指标：targeted graph tests `8 passed`；三次 counterfactual audit 合计 90 records。按 graph mode 聚合：`subnet_only` action_changed_rate 0.400、mean intent L1 0.138；`no_host` intent/action_changed_rate 均 0.200；`no_agent` 与 `no_mission` action_changed_rate 均 0.200；`no_traffic` action/intent changed 0.000。
- 产物：`scripts/audit_hetero_relation_counterfactual.py`、`runs/m13_hetero_v2_counterfactual_smoke_seed702/`、`runs/m13_hetero_v2_counterfactual_mission_shift_seed702/`、`runs/m13_hetero_v2_counterfactual_unseen_seed702/`、`docs/04_experiments/m13_hetero_graph_v2_material_passport.md`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`metrics.md`、`module_specs.md`、`testing_plan.md`、`task_board.md`、`decision_log.md`
- 测试：targeted graph tests `8 passed`；全量测试 `134 passed, 13 warnings in 5.61s`；警告来自 Matplotlib/PyParsing deprecation。
- 解释层：新增 `envs/hetero_risk.py`，审计 JSONL rows 写入 `relation_explanations`，用于后续人工解释 action-changing rows。
- 备注：本轮不启动新训练，目的是先证明 relation mask 和 counterfactual audit 链路可运行。结果只能支持进入 targeted audit，不能支持 Hetero v2 已优于 dynamic 主线。
- 下一步：人工检查 action-changing rows 是否具有合理 relation explanation；下一轮 audit 应增加有效 step 覆盖，再决定是否进入 critic-only integration。

## 2026-05-29 10:40 Asia/Shanghai - m12-relation-action-credit-pilot

- 类型：training / evaluation / ablation / aggregation / diagnostic
- 状态：已完成；`relation_action_credit` 判定为 No-Go
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_preferences.py tests/test_m7_experiments.py`
  - `python3 -m py_compile src/cage4_eahmarl/envs/preferences.py scripts/train.py scripts/evaluate.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m12_relation_action_credit_pilot.json --dry-run --no-skip-existing`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m12_relation_action_credit_pilot.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m12_relation_action_credit_pilot --runs-dir runs --output-dir runs/m12_relation_action_credit_pilot_aggregate`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_action_selection.py --tag m12_relation_action_credit_pilot --runs-dir runs --output-dir runs/m12_relation_action_credit_pilot_diagnostics`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests`
- 配置：`configs/m12_relation_action_credit_pilot.json`
- 方法：`graph_hmarl_dynamic_m8_frozen_control`、`graph_hmarl_hetero_entity_relation`、`graph_hmarl_hetero_entity_relation_action_credit`
- 场景：`default_eval`、`mission_preference_shift`、true `unseen_seed_eval`
- Seed：train seeds 702/703；eval group 1703；true unseen actual seed 1803
- 持续时间：未记录
- 关键指标：聚合 `rows=24`、`train_rows=6`、`eval_rows=18`、`baseline_rows=0`、`statistics_rows=9`、`failure_rows=12`。dynamic control default/mission/unseen 为 -178.125/-184.375/-265.000 且 safety 0；relation 为 -235.625/-238.750/-116.875，仍有 6 行 failure；relation-action credit 为 -235.625/-261.875/-136.875，critical/mediator 均值约 0.0045，tiebreak 约 0.505，仍有 6 行 failure。
- 产物：`configs/m12_relation_action_credit_pilot.json`、`runs/m12_relation_action_credit_pilot_aggregate/`、`runs/m12_relation_action_credit_pilot_diagnostics/`、`docs/04_experiments/m12_relation_action_credit_report.md`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`ablation_plan.md`、`m12_relation_action_credit_report.md`、`m11_hetero_stabilization_plan.md`、`m10_innovation_upgrade_plan.md`、`module_specs.md`、`testing_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`contribution_statement.md`、`docs/README.md`
- 测试：targeted tests `74 passed`；全量测试 `131 passed, 13 warnings in 5.75s`；警告来自 Gym/Matplotlib/PyParsing，不影响验收。
- 备注：M12 先发现实际 hetero traffic edge 的 `mission_critical` feature 为 0，随后改为从相邻 subnet node mission priority 推导关键性。最终 action credit 训练信号确实增强，但 evaluation return、tiebreak 和 safety 未改善，因此不是 no-op 失败，而是机制方向 No-Go。
- 下一步：停止在当前 relation-aware hetero 上继续堆 action penalty。若后续仍要把 hetero graph 做成主线，应重设为 counterfactual relation ablation、relation-gated intent selection 或 typed-relation auxiliary objective；当前论文主线继续冻结为 M8 dynamic personalized。

## 2026-05-29 10:07 Asia/Shanghai - m11-hetero-relation-safe-pilot

- 类型：training / evaluation / ablation / aggregation / diagnostic
- 状态：已完成；`relation_safe` 判定为 No-Go
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests/test_models.py tests/test_m7_experiments.py`
  - `python3 -m py_compile src/cage4_eahmarl/models/graph_encoders.py src/cage4_eahmarl/models/hierarchical_policy.py scripts/train.py`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m11_hetero_relation_safe_pilot.json --dry-run --no-skip-existing`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m11_hetero_relation_safe_pilot.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m11_hetero_relation_safe_pilot --runs-dir runs --output-dir runs/m11_hetero_relation_safe_pilot_aggregate`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_action_selection.py --tag m11_hetero_relation_safe_pilot --runs-dir runs --output-dir runs/m11_hetero_relation_safe_pilot_diagnostics`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests`
- 配置：`configs/m11_hetero_relation_safe_pilot.json`
- 方法：M8 dynamic control、`hetero_entity` + relation-aware encoder、`hetero_entity` + `relation_safe`
- 场景：`default_eval`、`mission_preference_shift`、true `unseen_seed_eval`
- Seed：train seeds 702/703；eval seed group 1703；true unseen actual seed 1803
- 持续时间：未记录
- 关键指标：dry-run 展开 24 条命令；正式运行聚合 `rows=24`、`train_rows=6`、`eval_rows=18`、`result_rows=18`、`gaps=12`、`statistics_rows=9`、`failure_rows=12`。dynamic control default/mission/unseen mean return 为 -178.125/-184.375/-265.000，critical/mediator 0.0；relation 为 -235.625/-238.750/-116.875，critical/mediator 均约 0.0017，mean tiebreak 约 0.389；relation_safe 与 relation 基本等价，未降低 failure rows 或 tiebreak overuse。
- 产物：`configs/m11_hetero_relation_safe_pilot.json`、`runs/m11_hetero_relation_safe_pilot_aggregate/`、`runs/m11_hetero_relation_safe_pilot_diagnostics/`
- 测试：targeted tests `73 passed`；最终全量测试 `128 passed, 13 warnings in 5.65s`；警告来自 Matplotlib/PyParsing deprecation，不影响验收。
- 备注：`relation_safe` 证明 encoder 内部对 mission-critical traffic edge 做轻量 damping 不足以改变策略排序和最终动作分布；hetero relation 的问题需要训练级 credit 或 action/intent 层约束。
- 下一步：设计 relation-aware action credit 或 relation-conditioned intent/action safety 机制；不继续扫 `relation_safe` damping 系数，不与 Router v2 叠加。

## 2026-05-29 09:51 Asia/Shanghai - m10-topology-router-v2-pilot

- 类型：training / evaluation / baseline / aggregation / diagnostic
- 状态：已完成；Topology-aware Responsibility Router v2 判定为 No-Go
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m10_topology_router_v2_pilot.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m10_topology_router_v2_pilot --runs-dir runs --output-dir runs/m10_topology_router_v2_pilot_aggregate`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_action_selection.py --tag m10_topology_router_v2_pilot --runs-dir runs --output-dir runs/m10_topology_router_v2_pilot_diagnostics`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests`
- 配置：`configs/m10_topology_router_v2_pilot.json`
- 方法：`graph_hmarl_dynamic_argmax`、`graph_hmarl_dynamic_fixed_tiebreak007`、`graph_hmarl_dynamic_lrr_alpha05`、`graph_hmarl_dynamic_topology_router_alpha025_prior002`、`graph_hmarl_dynamic_topology_router_alpha05_prior002`、sleep/rule baselines
- 场景：`default_eval`、`host_alert_order_perturb`、`mission_preference_shift`、true `unseen_seed_eval`
- Seed：train seed 703；eval group 1701；true unseen actual seed 1801；baseline seed 703
- 持续时间：未记录
- 关键指标：聚合 `rows=27`、`train_rows=5`、`eval_rows=20`、`baseline_rows=2`、`result_rows=22`、`gaps=15`、`statistics_rows=22`、`failure_rows=0`。overall return：argmax -151.00，fixed tie-break -154.25，old LRR -157.50，topology router alpha0.25 -197.75，topology router alpha0.5 -224.75。alpha0.25 intent entropy 约 1.318，但四场景 return 全部退化；alpha0.5 collapse count 降到约 2.55，但 selected traffic-control rate 约 0.391，default/host/unseen 明显退化。所有组 invalid action、mission critical block、mediator intervention 均为 0。
- 产物：`runs/m10_topology_router_v2_pilot_aggregate/`、`runs/m10_topology_router_v2_pilot_diagnostics/`
- 测试：全量测试 `125 passed, 13 warnings in 5.72s`；警告来自 Matplotlib/PyParsing deprecation，不影响验收。
- 备注：本轮证明 Router v2 工程入口可运行，也能改变 collapse 和 action-selection 分布；但它没有形成稳定可解释的责任分工，不能替代 deterministic tie-break。
- 下一步：停止扩大 Router v2，转向 Heterogeneous Cyber Entity Graph 稳定化重设；重点是 typed relation credit assignment、traffic-control 偏置抑制和 safety-aware relation training。

## 2026-05-29 09:39 Asia/Shanghai - m10-topology-router-v2-setup

- 类型：planning / interface / debug / dry-run
- 状态：已完成阶段 0/1 工程入口；后续正式 pilot 已完成并判定 No-Go
- 命令：
  - `PYTHONPATH=src python3 scripts/run_m7_batch.py --config configs/m10_topology_router_v2_pilot.json --dry-run`
  - `//wsl.localhost/Ubuntu/tmp/router_v2_check.py` 临时最小检查脚本通过 `C:\Users\waylandlee\.conda\envs\cage2public\python.exe` 执行，输出 `router_v2_check ok`；脚本已删除
  - `python3 -m pytest tests/test_models.py tests/test_m7_experiments.py -q` 未完成：系统 `python3` 缺少 `pytest`
  - Windows conda pytest 尝试未完成：跨 UNC 路径运行过慢，已停止，改用最小行为检查
- 配置：`configs/m10_topology_router_v2_pilot.json`
- 方法：M8 dynamic frozen control 上新增 `responsibility_router_mode=topology`；对照 argmax、fixed tie-break、旧 LRR alpha0.5、topology router alpha0.25/0.5 + weak prior、sleep/rule
- 场景：dry-run 覆盖 `default_eval`、`host_alert_order_perturb`、`mission_preference_shift`、true `unseen_seed_eval`
- Seed：train seed 703；eval group 1701；true unseen actual seed 1801
- 持续时间：未记录
- 关键指标：dry-run 展开 27 条命令；`topology` router forward 输出 shape 正常，`intent_logits = base_intent_logits + alpha * router_logits` 检查通过；router prior loss 支持 `topology` 模式。当前没有真实 return/safety/entropy 结果，不能宣称算法有效。
- 产物：`configs/m10_topology_router_v2_pilot.json`、`docs/04_experiments/m10_innovation_upgrade_plan.md`
- 已更新文档：`experiment_records.md`、`m10_innovation_upgrade_plan.md`、`module_specs.md`、`task_board.md`、`decision_log.md`、`docs/README.md`
- 备注：M10 与旧 M9 分开记录。旧 LRR/hetero/relation 的 No-Go 不被覆盖；Router v2 是新的候选机制。
- 下一步：运行 `m10_topology_router_v2_pilot` 正式实验并聚合，按 return、intent entropy、collapse count、tiebreak dependency 与 safety failure 判定 Go/No-Go。

## 2026-05-29 03:56 Asia/Shanghai - m9-hetero-diagnostic-final-gate

- 类型：ablation / training / evaluation / aggregation / debug
- 状态：已完成；hetero relation 不进入论文主线，M8 dynamic personalized 保持 fallback 主线
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_hetero_graph_ablation.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m9_hetero_graph_ablation --runs-dir runs --output-dir runs/m9_hetero_graph_ablation_aggregate`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_action_selection.py --tag m9_hetero_graph_ablation --runs-dir runs --output-dir runs/m9_hetero_graph_ablation_diagnostics`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_hetero_relation_pilot.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m9_hetero_relation_pilot --runs-dir runs --output-dir runs/m9_hetero_relation_pilot_aggregate`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_action_selection.py --tag m9_hetero_relation_pilot --runs-dir runs --output-dir runs/m9_hetero_relation_pilot_diagnostics`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_hetero_final_gate.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m9_hetero_final_gate --runs-dir runs --output-dir runs/m9_hetero_final_gate_aggregate`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/analyze_action_selection.py --tag m9_hetero_final_gate --runs-dir runs --output-dir runs/m9_hetero_final_gate_diagnostics`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python -m pytest -q tests`
- 配置：`configs/m9_hetero_graph_ablation.json`、`configs/m9_hetero_relation_pilot.json`、`configs/m9_hetero_final_gate.json`
- 方法：M8 dynamic frozen control、`hetero_host_subnet`、`hetero_host_subnet_agent`、`hetero_host_subnet_mission`、`hetero_entity` simple、`hetero_entity` relation-aware
- 场景：ablation 覆盖 `default_eval`、`host_alert_order_perturb`、`mission_preference_shift`、true `unseen_seed_eval`；relation/final gate 聚焦 default、mission shift、true unseen
- Seed：train seeds 702/703；ablation 和 relation pilot 使用 eval group 1701；final gate 使用 eval group 1702；true unseen actual seeds 为 1801/1802
- 持续时间：未记录
- 关键指标：`m9_hetero_graph_ablation` 为 50 runs、`failure_rows=0`，dynamic overall -171.406，`hetero_host_subnet` -245.156，agent/mission/full hetero 均约 -180.000。`m9_hetero_relation_pilot` 为 32 runs、`failure_rows=11`，relation true unseen -111.250 但 default/mission -225.625/-221.250，出现 tiebreak overuse 和少量 mission-critical block / mediator intervention。`m9_hetero_final_gate` 为 24 runs、`failure_rows=6`，dynamic/simple/relation overall 为 -196.250/-197.708/-192.500；relation unseen 最好 -122.500，但 default/mission -226.250/-228.750，6 行 failure 全部来自 relation。全量测试 `122 passed, 13 warnings`。
- 产物：`runs/m9_hetero_graph_ablation_aggregate/`、`runs/m9_hetero_graph_ablation_diagnostics/`、`runs/m9_hetero_relation_pilot_aggregate/`、`runs/m9_hetero_relation_pilot_diagnostics/`、`runs/m9_hetero_final_gate_aggregate/`、`runs/m9_hetero_final_gate_diagnostics/`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`ablation_plan.md`、`m9_innovation_upgrade_plan.md`、`module_specs.md`、`testing_plan.md`、`task_board.md`、`roadmap.md`、`decision_log.md`、`contribution_statement.md`
- 备注：relation-aware encoder 证明 typed edge 能改变 seed702 的 traffic-control 固定行为，但代价是更高的 tiebreak 依赖和安全失败；因此它是诊断价值，不是主线贡献。
- 下一步：论文主线继续采用 M8 dynamic personalized；hetero/relation 进入附录诊断或未来工作。若后续仍要提升创新性，应重新设计 typed-relation credit assignment 与安全约束，而不是继续扩大当前 relation 矩阵。

## 2026-05-29 01:52 Asia/Shanghai - m9-hetero-graph-confirm

- 类型：training / evaluation / aggregation / generalization
- 状态：已完成；`hetero_entity` confirm 暂不进入主线 Go
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_hetero_graph_confirm.json --dry-run --no-skip-existing`
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_hetero_graph_confirm.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m9_hetero_graph_confirm --runs-dir runs --output-dir runs/m9_hetero_graph_confirm_aggregate`
- 配置：`configs/m9_hetero_graph_confirm.json`
- 方法：`graph_hmarl_dynamic_m8_frozen_control` vs `graph_hmarl_hetero_entity_graph`
- 场景：`default_eval`、`host_alert_order_perturb`、`mission_preference_shift`、true `unseen_seed_eval`
- Seed：train seeds 702/703；eval seed groups 1701/1702；true unseen actual seeds 1801/1802
- 持续时间：未记录
- 关键指标：dry-run 展开 36 条命令；真实运行 36 个 run 全部 completed；聚合 `rows=36`、`train_rows=4`、`eval_rows=32`、`baseline_rows=0`、`result_rows=32`、`gaps=24`、`statistics_rows=8`、`failure_rows=0`。dynamic control overall mean return -188.375；hetero_entity overall mean return -191.500。hetero default/host mean return -162.750，略好于 dynamic default -167.750 和 host -164.000；但 mission/unseen 为 -207.250/-233.250，差于 dynamic -199.750/-222.000。hetero mean intent entropy 约 1.322，低于 dynamic 约 1.523；安全指标全为 0。
- 产物：`configs/m9_hetero_graph_confirm.json`、`runs/m9_hetero_graph_confirm_aggregate/m9_hetero_graph_confirm_statistics.csv`、`runs/m9_hetero_graph_confirm_aggregate/m9_hetero_graph_confirm_generalization_gap.csv`、`runs/m9_hetero_graph_confirm_aggregate/m9_hetero_graph_confirm_failure_cases.csv`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m9_innovation_upgrade_plan.md`、`module_specs.md`、`testing_plan.md`、`task_board.md`、`decision_log.md`、`contribution_statement.md`
- 备注：confirm 证明 `hetero_entity` 不会引入 invalid/critical/mediator 安全失败，但性能和 intent 稳定性尚不足以替代 M8 dynamic 主线。seed703 上的 default/host 改善可以作为结构候选信号；seed702 上的 return 下降和 traffic-control rate 0.4 是下一步诊断重点。
- 下一步：不把 hetero_entity 直接写入论文主算法；先做 seed702 失败诊断、node/edge type ablation 和 action distribution 分析。M8 frozen dynamic 继续作为论文 fallback。

## 2026-05-29 01:22 Asia/Shanghai - m9-hetero-graph-prototype

- 类型：training / evaluation / aggregation
- 状态：已完成；单 seed 早期信号为 Go-to-confirm，不是最终主线 Go
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_hetero_graph_prototype.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m9_hetero_graph_prototype --runs-dir runs --output-dir runs/m9_hetero_graph_prototype_aggregate`
- 配置：`configs/m9_hetero_graph_prototype.json`
- 方法：M8 dynamic frozen control vs `graph_mode=hetero_entity`
- 场景：`default_eval`、`mission_preference_shift`、true `unseen_seed_eval`
- Seed：train seed 703；eval seed group 1701；true unseen actual seed 1801
- 持续时间：未记录
- 关键指标：聚合 `rows=8`、`train_rows=2`、`eval_rows=6`、`baseline_rows=0`、`result_rows=6`、`gaps=4`、`statistics_rows=6`、`failure_rows=0`。hetero default return -110 vs dynamic -165；mission -193 vs -195；unseen -94 vs -92；safety 全为 0。hetero tiebreak rate 约 0.136，高于 dynamic 约 0.00023。
- 产物：`runs/m9_hetero_graph_prototype_aggregate/m9_hetero_graph_prototype_statistics.csv`、`runs/m9_hetero_graph_prototype_aggregate/m9_hetero_graph_prototype_generalization_gap.csv`
- 已更新文档：同上
- 备注：该原型把 host/subnet/agent/mission 作为异构节点输入同一个兼容 `EntityGraph` 表示，是从 entity-derived subnet graph 迈向 heterogeneous cyber entity graph 的第一版；但单 seed 信号不能支撑论文级 claim。
- 下一步：运行 `configs/m9_hetero_graph_confirm.json`，用 train seeds 702/703、eval groups 1701/1702、四场景确认。

## 2026-05-29 01:08 Asia/Shanghai - m9-lrr-prior-diagnostic

- 类型：training / evaluation / aggregation / debug
- 状态：已完成；LRR prior 诊断后仍为 No-Go
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_lrr_prior_diagnostic.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m9_lrr_prior_diagnostic --runs-dir runs --output-dir runs/m9_lrr_prior_diagnostic_aggregate`
- 配置：`configs/m9_lrr_prior_diagnostic.json`
- 方法：`graph_hmarl_dynamic_lrr_prior_alpha025_coef002`、`graph_hmarl_dynamic_lrr_prior_alpha05_coef002`
- 场景：`default_eval`、`host_alert_order_perturb`、`mission_preference_shift`、true `unseen_seed_eval`
- Seed：train seed 703；eval seed group 1701；true unseen actual seed 1801
- 持续时间：未记录
- 关键指标：聚合 `rows=10`、`train_rows=2`、`eval_rows=8`、`gaps=6`、`statistics_rows=8`、`failure_rows=0`。alpha0.25+prior overall return -187.5、entropy 1.3219；alpha0.5+prior overall return -157.5、entropy 1.3022。prior 没有让 LRR 超过 fixed tie-break，且 alpha0.25 明显损伤 return。
- 产物：`runs/m9_lrr_prior_diagnostic_aggregate/m9_lrr_prior_diagnostic_statistics.csv`
- 已更新文档：同上
- 备注：LRR 的问题不是接口，而是学习信号没有稳定地产生优于 deterministic responsibility tie-break 的 agent-intent 分工。
- 下一步：停止扩大 LRR；保留实现和诊断为附录/失败案例，转向 hetero graph。

## 2026-05-29 00:59 Asia/Shanghai - m9-lrr-seed703-full-pilot

- 类型：training / evaluation / baseline / aggregation
- 状态：已完成；Learnable Responsibility Router 判定为 No-Go
- 命令：
  - `PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/run_m7_batch.py --config configs/m9_lrr_seed703_pilot.json --jobs 2 --overwrite --no-skip-existing --stop-on-failure --active-run-wait-seconds 0`
  - `PYTHONPATH=/home/waylandlee/research-proposal/cage4-eahmarl/src /home/waylandlee/miniconda3/envs/cc4/bin/python scripts/aggregate_results.py --tag m9_lrr_seed703_pilot --runs-dir runs --output-dir runs/m9_lrr_seed703_pilot_aggregate`
- 配置：`configs/m9_lrr_seed703_pilot.json`
- 方法：`graph_hmarl_dynamic_argmax`、`graph_hmarl_dynamic_fixed_tiebreak007`、`graph_hmarl_dynamic_lrr_alpha05`、sleep/rule baselines
- 场景：`default_eval`、`host_alert_order_perturb`、`mission_preference_shift`、true `unseen_seed_eval`
- Seed：train seed 703；eval seed group 1701；true unseen actual seed 1801；baseline seed 703
- 持续时间：未记录
- 关键指标：聚合 `rows=17`、`train_rows=3`、`eval_rows=12`、`baseline_rows=2`、`result_rows=14`、`gaps=9`、`statistics_rows=14`、`failure_rows=0`。overall return：argmax -151.0，fixed -154.25，LRR alpha0.5 -157.5；mean intent entropy：argmax 1.3121，fixed 1.3122，LRR 1.3022；LRR mission shift return -218，差于 argmax -182 和 fixed -195。safety 全为 0。
- 产物：`runs/m9_lrr_seed703_pilot_aggregate/m9_lrr_seed703_pilot_statistics.csv`、`runs/m9_lrr_seed703_pilot_aggregate/m9_lrr_seed703_pilot_generalization_gap.csv`
- 已更新文档：同上
- 备注：LRR alpha0.5 略降低 collapse count，但 return 和 entropy 都不优于强对照；fixed tie-break 本轮触发率很低，说明 LRR 没有替代当前 M8 修复机制。
- 下一步：先做小范围 responsibility prior 诊断；若仍不优于 fixed tie-break，则停止扩大 LRR。

## 2026-05-29 00:54 Asia/Shanghai - m9-lrr-seed703-quick-pilot

- 类型：interface / smoke / training / evaluation / aggregation
- 状态：已完成 quick smoke；后续正式 LRR pilot 与 prior 诊断已判定 No-Go
- 命令：
  - `PYTHONPATH=src python -m pytest -q tests/test_models.py tests/test_m7_experiments.py tests/test_intent_regularization.py`
  - `python scripts/run_m7_batch.py --config configs/m9_lrr_seed703_pilot.json --dry-run --no-skip-existing`
  - `PYTHONPATH=/home/waylandlee/cc4:src python scripts/run_m7_batch.py --config configs/m9_lrr_seed703_pilot.json --limit 3 --overwrite --no-skip-existing --stop-on-failure`
  - `python scripts/aggregate_results.py --tag m9_lrr_seed703_pilot --runs-dir runs --output-dir runs/m9_lrr_seed703_pilot_quick_aggregate`
- 配置：`configs/m9_lrr_seed703_pilot.json`
- 方法：`graph_hmarl_dynamic_argmax`、`graph_hmarl_dynamic_fixed_tiebreak007`、`graph_hmarl_dynamic_lrr_alpha05`
- 场景：quick run 只执行 `default_eval`；完整 pilot 配置还包含 `host_alert_order_perturb`、`mission_preference_shift`、true `unseen_seed_eval`
- Seed：quick train seed 703；quick eval seed group 1701；完整 pilot 仍按 `scenario_eval_seed_offsets={"unseen_seed_eval": 100}` 使用 true unseen
- 持续时间：未记录
- 关键指标：targeted tests `67 passed in 4.28s`；dry-run 展开 17 条命令；quick limit 真实运行 3 个训练 run 和 3 个 default_eval run，全部 completed；聚合 `rows=6`、`train_rows=3`、`eval_rows=3`、`baseline_rows=0`、`result_rows=3`、`gaps=0`、`statistics_rows=3`、`failure_rows=0`。quick 评估中 argmax 与 fixed tie-break return 均为 0.0、intent entropy 1.3322、collapse count 5；LRR return 为 0.0、intent entropy 1.4446、collapse count 4。
- 产物：`configs/m9_lrr_seed703_pilot.json`、`runs/m9_lrr_seed703_pilot_quick_aggregate/m9_lrr_seed703_pilot_results.csv`、`runs/m9_lrr_seed703_pilot_quick_aggregate/m9_lrr_seed703_pilot_statistics.csv`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`m9_innovation_upgrade_plan.md`、`module_specs.md`、`testing_plan.md`、`task_board.md`、`decision_log.md`、`contribution_statement.md`、`README.md`
- 备注：本轮只证明 Learnable Responsibility Router 的最小接口闭环：训练、checkpoint 保存、评估恢复、配置展开、聚合字段和 quick evaluation 均可运行。不能据此宣称 LRR 已优于 deterministic tie-break，也不能把它写入 M8 冻结主表。
- 下一步：运行完整 `m9_lrr_seed703_pilot`，以 seed703 四场景、argmax/fixed/LRR 三组对比判定 LRR 是否进入 confirm；若 LRR No-Go，则保留实现但直接推进 Heterogeneous Cyber Entity Graph 原型。

## 2026-05-28 22:14 Asia/Shanghai - m8-paper-table-confirm

- 类型：training / evaluation / baseline / ablation / aggregation
- 状态：已完成；M8 论文主表候选确认小实验已跑完并聚合
- 命令：
  - `PYTHONPATH=src python -m pytest -q tests/test_m7_experiments.py`
  - `python scripts/run_m7_batch.py --config configs/m8_paper_table_confirm.json --dry-run --jobs 4`
  - `python scripts/run_m7_batch.py --config configs/m8_paper_table_confirm.json --jobs 4 --active-run-wait-seconds 0`
  - `python scripts/aggregate_results.py --runs-dir runs --tag m8_paper_table_confirm`
- 配置：`configs/m8_paper_table_confirm.json`
- 方法：`graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007`、`graph_hmarl_personalized_entity_lite_history_pref_loss_tiebreak007`、`sleep/rule` baselines
- 场景：`default_eval`、true `unseen_seed_eval`、`mission_preference_shift`
- Seed：train seeds 701、702、703；eval seed groups 1704、1705；`unseen_seed_eval` 使用 `scenario_eval_seed_offsets={"unseen_seed_eval": 100}`，即 actual eval seeds 1804、1805；baseline seeds 701、702、703
- 持续时间：未记录
- 关键指标：新增配置测试后 `47 passed`；dry-run 展开 48 条命令；正式 run 全部 completed，无 batch failure 文件；聚合 `rows=48`、`train_rows=6`、`eval_rows=36`、`baseline_rows=6`、`result_rows=42`、`gaps=24`、`statistics_rows=8`、`failure_rows=6`。Graph-HMARL dynamic overall eval mean return -153.833，default/mission/unseen 为 -142.167/-152.333/-167.000，critical/mediator 0.0，mean intent entropy 1.513，mean tiebreak rate 0.207；Graph-HMARL entity-lite overall -167.944，default/mission/unseen 为 -147.333/-148.500/-208.000，critical/mediator 约 0.000301，mean intent entropy 1.468，failure rows 6；sleep/rule baseline 为 -210.417/-273.958。
- 产物：`runs/m8_paper_table_confirm_aggregate/m8_paper_table_confirm_results.csv`、`runs/m8_paper_table_confirm_aggregate/m8_paper_table_confirm_statistics.csv`、`runs/m8_paper_table_confirm_aggregate/m8_paper_table_confirm_generalization_gap.csv`、`runs/m8_paper_table_confirm_aggregate/m8_paper_table_confirm_failure_cases.csv`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`ablation_plan.md`、`m8_decision_protocol.md`、`task_board.md`、`roadmap.md`、`decision_log.md`
- 备注：该实验是对 `m8_main_v2_compact_core` 的小规模论文主表候选确认，不恢复 855 条 full final。它只扩大最终候选和强基线：dynamic、Graph entity-lite、sleep、rule；flat/shared/GAT/random 不再扩大。
- 下一步：冻结主表候选为 Graph-HMARL dynamic 主线、Graph-HMARL entity-lite 强消融、sleep/rule 强基线；整理论文主表、泛化 gap 表、failure-case 表和模块删减表。

## 2026-05-28 21:09 Asia/Shanghai - m8-main-v2-compact-core

- 类型：training / evaluation / baseline / ablation / aggregation
- 状态：已完成；M8 main v2 compact core 少轮核心实验已跑完并聚合
- 命令：
  - `pytest -q tests`
  - `python scripts/run_m7_batch.py --config configs/m8_main_v2_compact_core.json --dry-run --jobs 4`
  - `python scripts/run_m7_batch.py --config configs/m8_main_v2_compact_core.json --jobs 4 --active-run-wait-seconds 0`
  - `python scripts/aggregate_results.py --runs-dir runs --tag m8_main_v2_compact_core`
- 配置：`configs/m8_main_v2_compact_core.json`
- 方法：`flat_mappo_no_preference`、`flat_hmarl_shared_no_preference`、`entity_lite_hmarl_personalized_history_pref_loss_tiebreak007`、`graph_hmarl_personalized_entity_lite_history_pref_loss_tiebreak007`、`graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007`、`sleep/random/rule` baselines
- 场景：`default_eval`、true `unseen_seed_eval`、`mission_preference_shift`
- Seed：train seeds 701、702、703；eval seed groups 1701、1702、1703；`unseen_seed_eval` 使用 `scenario_eval_seed_offsets={"unseen_seed_eval": 100}`；baseline seeds 701、702、703
- 持续时间：未记录
- 关键指标：pytest `46 passed`；dry-run 展开 159 条命令；正式 run status `completed=159`，无 batch failure 文件；聚合 `rows=159`、`train_rows=15`、`eval_rows=135`、`baseline_rows=9`、`gaps=90`、`statistics_rows=18`、`failure_rows=63`。overall eval mean return：Graph-HMARL dynamic -187.704，Graph-HMARL entity-lite -194.444，entity-lite H-MARL -256.185，flat H-MARL -547.926，flat MAPPO -638.185。Graph-HMARL dynamic default/mission/unseen 为 -190.667/-184.111/-188.333，critical/mediator 0.0，mean tiebreak rate 0.207；Graph-HMARL entity-lite default 最好 -164.111，但 unseen 降到 -234.667；sleep/rule/random baseline 为 -210.417/-273.958/-1345.833。
- 产物：`runs/m8_main_v2_compact_core_aggregate/m8_main_v2_compact_core_results.csv`、`runs/m8_main_v2_compact_core_aggregate/m8_main_v2_compact_core_statistics.csv`、`runs/m8_main_v2_compact_core_aggregate/m8_main_v2_compact_core_generalization_gap.csv`、`runs/m8_main_v2_compact_core_aggregate/m8_main_v2_compact_core_failure_cases.csv`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`ablation_plan.md`，`m8_decision_protocol.md`，`task_board.md`，`roadmap.md`，`decision_log.md`
- 备注：该实验不是 full final 的替代，而是对 reduced 结果的少轮核心确认。结论支持保留 Graph-HMARL dynamic personalized 作为当前主线；Graph-HMARL entity-lite 保留为强 return/trade-off 消融；flat MAPPO 与 flat H-MARL shared 只保留为必要弱基线/负面对照；sleep baseline 在短预算下仍偏强，论文叙事不能只用 return 压过 sleep 来定义成功。
- 下一步：不恢复 855 条全量实验；进入论文主表候选冻结与针对性补跑阶段，优先补足 dynamic 与 sleep/rule 的公平对比、entity-lite unseen failure 解释和意图稳定性图表。

## 2026-05-28 21:09 Asia/Shanghai - m8-main-v2-compact-confirm-diagnostic

- 类型：debug / ablation
- 状态：已中止；诊断完成；不作为正式 M8 compact 聚合结论
- 命令：
  - `pytest -q tests`
  - `python scripts/run_m7_batch.py --config configs/m8_main_v2_compact_confirm.json --dry-run --jobs 4`
  - `python scripts/run_m7_batch.py --config configs/m8_main_v2_compact_confirm.json --jobs 4 --active-run-wait-seconds 0`
- 配置：`configs/m8_main_v2_compact_confirm.json`
- 方法：初版 compact confirm 包含 flat MAPPO、flat H-MARL shared、entity-lite H-MARL、Graph-HMARL shared dynamic、Graph-HMARL personalized entity-lite、Graph-HMARL personalized dynamic
- 场景：`default_eval`、true `unseen_seed_eval`、`mission_preference_shift`
- Seed：train seeds 701、702、703；eval seed groups 1701、1702、1703
- 持续时间：未记录
- 关键指标：测试通过；dry-run 189 条命令。真实运行中 graph shared dynamic evaluation 单条约 8-9 分钟且高 CPU，说明不是挂死而是评估成本过高。该 tag 留下部分 run status（约 89 completed、4 stale running），不进行正式聚合和结论引用。
- 产物：`configs/m8_main_v2_compact_confirm.json`、部分 `runs/m8_main_v2_compact_confirm*`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`ablation_plan.md`，`m8_decision_protocol.md`，`task_board.md`，`roadmap.md`，`decision_log.md`
- 备注：该诊断直接导致删除过重的 shared dynamic 图对照，改用 `configs/m8_main_v2_compact_core.json`。shared/collapse 证据已由 earlier targeted 与 reduced 支持，不值得在本轮少轮核心实验中重复高成本运行。
- 下一步：以 `m8_main_v2_compact_core` 为正式少轮核心结果。

## 2026-05-28 19:16 Asia/Shanghai - m8-main-final-reduced

- 类型：training / evaluation / baseline / ablation / aggregation
- 状态：已完成；M8 main final 简化筛选矩阵已跑完并聚合
- 命令：
  - `python scripts/run_m7_batch.py --config configs/m8_main_final_reduced.json --dry-run --jobs 4`
  - `python scripts/run_m7_batch.py --config configs/m8_main_final_reduced.json --jobs 4 --active-run-wait-seconds 0`
  - `python scripts/aggregate_results.py --runs-dir runs --tag m8_main_final_reduced`
  - `PYTHONPATH=src python -m pytest -q tests/test_m7_experiments.py`
- 配置：`configs/m8_main_final_reduced.json`
- 方法：flat MAPPO no preference、flat H-MARL shared no preference、entity-lite H-MARL personalized history-soft preference-loss、Graph-HMARL dynamic personalized history-soft preference-loss、sleep/random/rule baselines；personalized 组使用 `intent_selection_mode=responsibility` 与 `intent_tiebreak_margin=0.07`
- 场景：`default_eval`、`unseen_seed_eval`、`mission_preference_shift`；true unseen 使用 `scenario_eval_seed_offsets={"unseen_seed_eval": 100}`
- Seed：train seeds 701/702；eval seed groups 1701/1702；true unseen actual seeds 1801/1802；baseline seeds 701/702
- 持续时间：未记录
- 关键指标：dry-run 展开 62 条命令；真实运行 62 个 run_status 全部 `completed`；聚合 `rows=62`、`train_rows=8`、`eval_rows=48`、`baseline_rows=6`、`result_rows=54`、`gaps=32`、`statistics_rows=15`、`failure_rows=24`。Graph-HMARL dynamic 三场景 mean return 为 default -195.750、shift -188.250、unseen -212.250，invalid/critical/mediator 均为 0.0，mean intent entropy 约 1.53-1.55。entity-lite default/shift/unseen mean return 为 -226.250/-215.000/-345.500，但 mean critical/mediator 约 0.056 且进入 failure cases。flat H-MARL shared 与 flat MAPPO return 明显更弱且种子方差较大。baseline sleep/rule/random mean return 为 -187.188/-262.188/-1437.188。
- 产物：`runs/m8_main_final_reduced_aggregate/m8_main_final_reduced_results.csv`、`runs/m8_main_final_reduced_aggregate/m8_main_final_reduced_statistics.csv`、`runs/m8_main_final_reduced_aggregate/m8_main_final_reduced_generalization_gap.csv`、`runs/m8_main_final_reduced_aggregate/m8_main_final_reduced_failure_cases.csv`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`ablation_plan.md`、`m8_decision_protocol.md`、`decision_log.md`、`roadmap.md`、`task_board.md`
- 备注：该 reduced 矩阵不是论文最终统计规模；它用于替代一次性启动 855 条全量命令的第一轮筛选。当前信号支持保留 Graph-HMARL dynamic personalized 主线进入下一轮扩大；entity-lite 暂不作为主线胜出候选，而应作为性能/安全 trade-off 消融；flat/shared 继续作为弱基线或负面对照。
- 下一步：基于 reduced 结果制定 M8 main v2 compact/confirm 矩阵，优先扩大 Graph-HMARL dynamic 与必要对照，而不是直接恢复 855 条全量实验。

## 2026-05-28 00:00 Asia/Shanghai - m8-gat-qualification

- 类型：training / evaluation / ablation / aggregation
- 状态：已完成；GAT 资格实验 No-Go
- 命令：
  - `python scripts/run_m7_batch.py --config configs/m8_gat_qualification.json`
  - `python scripts/aggregate_results.py --runs-dir runs --tag m8_gat_qualification`
  - `python scripts/run_m7_batch.py --config configs/m8_main_final.json --dry-run --limit 1`
- 配置：`configs/m8_gat_qualification.json`；后续正式 M8 main 配置为 `configs/m8_main_final.json`
- 方法：Graph-HMARL personalized dynamic + `history_soft` preference loss + `responsibility` tie-break；对比 `graph_encoder=simple` 与 `graph_encoder=gat`
- 场景：`default_eval`、`unseen_seed_eval`、`host_alert_order_perturb`、`mission_preference_shift`
- Seed：train seeds 701/702；eval seed groups 1701/1702；true unseen 使用 actual seeds 1801/1802
- 关键指标：聚合 `rows=36`、`train_rows=4`、`eval_rows=32`、`gaps=24`、`statistics_rows=8`、`failure_rows=16`。simple default/unseen mean return 为 -447.500/-435.125，mean intent entropy 约 1.558，critical/mediator 均为 0.0。GAT default/unseen mean return 为 -528.750/-588.250，mean intent entropy 约 1.122，critical/mediator 均约 0.009。GAT failure cases 包含 `mission_critical_block`、`mediator_intervention`、`intent_collapse` 和 `tiebreak_overuse`
- 产物：`runs/m8_gat_qualification_aggregate/m8_gat_qualification_results.csv`、`runs/m8_gat_qualification_aggregate/m8_gat_qualification_statistics.csv`、`runs/m8_gat_qualification_aggregate/m8_gat_qualification_failure_cases.csv`、`configs/m8_main_final.json`
- 已更新文档：`experiment_records.md`、`results_summary.md`、`ablation_plan.md`、`m8_decision_protocol.md`、`decision_log.md`、`roadmap.md`、`task_board.md`
- 备注：该结果不证明 GAT 在所有可能拓扑扰动任务上无用，只证明当前 CAGE4 subnet-level 图、当前训练预算和当前 M8 main 目标下，GAT 不具备进入主表资格
- 下一步：正式运行 `configs/m8_main_final.json`，随后聚合 `*_statistics.csv` 和 `*_failure_cases.csv` 并执行模块删减判定

## 2026-05-28 00:00 Asia/Shanghai - m8-decision-protocol-and-main-candidate

- 类型：planning / interface / aggregation / dry-run
- 状态：已完成阶段 0、0.5 和阶段 1 的关键落地；M8 main 尚未真实运行
- 命令：
  - `pytest -q tests`
  - `python scripts/run_m7_batch.py --config configs/m8_gat_qualification.json --dry-run`
  - `python scripts/run_m7_batch.py --config configs/m8_main_candidate.json --dry-run --limit 1`
  - `python scripts/aggregate_results.py --runs-dir runs --tag m8_targeted_graph_tradeoff`
  - `python scripts/aggregate_results.py --runs-dir runs --tag m8_tiebreak_sensitivity`
  - `python scripts/aggregate_results.py --runs-dir runs --tag m8_shared_head_collapse`
- 配置：新增 `configs/m8_gat_qualification.json` 与 `configs/m8_main_candidate.json`
- 方法：冻结 M8 判定协议；补强 RuleBaseline；补充聚合统计与失败案例输出；准备 GAT 资格实验和 M8 main candidate
- 场景：`default_eval`、`unseen_seed_eval`、`host_alert_order_perturb`、`mission_preference_shift`
- Seed：GAT qualification 使用 train seeds 701/702、eval seed groups 1701/1702；M8 main candidate 使用 train seeds 701-705、eval seed groups 1701-1705
- 关键指标：pytest `103 passed`、13 个 Matplotlib/PyParsing deprecation warnings；GAT qualification dry-run 展开 36 条命令；M8 main candidate 全量预计 45 个 learning specs、15 个 baseline specs、960 条总命令；limit 1 dry-run 展开 6 条命令；三组 M8 targeted 重新聚合后分别得到 statistics/failure rows：`m8_targeted_graph_tradeoff` 为 15/12，`m8_tiebreak_sensitivity` 为 16/12，`m8_shared_head_collapse` 为 6/27
- 产物：`docs/04_experiments/m8_decision_protocol.md`、`configs/m8_gat_qualification.json`、`configs/m8_main_candidate.json`、`runs/*_aggregate/*_statistics.csv`、`runs/*_aggregate/*_failure_cases.csv`
- 已更新文档：`task_board.md`、`roadmap.md`、`decision_log.md`、`baseline_plan.md`、`ablation_plan.md`、`metrics.md`、`results_summary.md`、`README.md`
- 备注：该记录冻结了运行 GAT qualification 前的协议与入口；后续 `m8-gat-qualification` 已真实运行，GAT 判定为 No-Go
- 下一步：使用 `configs/m8_main_final.json` 运行 M8 main

## 2026-05-27 23:50 Asia/Shanghai - m8-shared-head-collapse

- 类型：training / evaluation / ablation / aggregation
- 状态：已完成；shared-head collapse 在 true unseen 语义下可稳定复现
- 命令：真实训练与评估命令详见各 run 目录下的 `run_status.json`；聚合产物位于 `runs/m8_shared_head_collapse_aggregate/`
- 配置：`configs/m8_shared_head_collapse.json`
- 方法：Graph-HMARL dynamic + `history_soft` preference-loss；对照 `head_mode=personalized` vs `head_mode=shared`；personalized 评估使用 `intent_selection_mode=responsibility`、`intent_tiebreak_margin=0.07`，shared 保持 argmax
- 场景：`default_eval`、`mission_preference_shift`、`unseen_seed_eval`
- Seed：train seeds 701/702/703（personalized + shared 共 6 个 train run）；eval seed groups 1701/1702/1703；true unseen 使用 `1801/1802/1803` 且保留 logical `eval_seed_group=1701/1702/1703`
- 持续时间：未记录
- 关键指标：聚合 `rows=60`、`train_rows=6`、`eval_rows=54`、`gaps=36`；personalized 三场景 invalid/critical/mediator 均为 0.0，default mean return -464.167±31.993；shared default mean return -555.944±30.029，mean intent entropy 约 0.329±0.247，mean critical block 约 0.061（max≈0.184）
- 产物：`runs/m8_shared_head_collapse_aggregate/m8_shared_head_collapse_results.csv`、`runs/m8_shared_head_collapse_aggregate/m8_shared_head_collapse_generalization_gap.csv`、`runs/m8_shared_head_collapse_aggregate/m8_shared_head_collapse_summary.md`
- 已更新文档：`experiment_records.md`，`results_summary.md`
- 备注：shared head 的失败既体现在 intent entropy collapse，也体现在 `mission_critical_block_rate`/`mediator_intervention_rate` 的抬升；因此 shared 应保持为负面对照而非主线候选
- 下一步：在 M8 main 中固定 personalized head；shared 仅保留小比例 sanity/negative control，不纳入主线胜出判定

## 2026-05-27 23:14 Asia/Shanghai - m8-tiebreak-sensitivity

- 类型：training / evaluation / ablation / aggregation
- 状态：已完成；确认 tie-break 是 seed 703 的必要且可控修复
- 命令：真实训练与评估命令详见各 run 目录下的 `run_status.json`；聚合产物位于 `runs/m8_tiebreak_sensitivity_aggregate/`
- 配置：`configs/m8_tiebreak_sensitivity.json`
- 方法：Graph-HMARL dynamic + `history_soft` preference-loss；对比 `intent_selection_mode=argmax` 与 deterministic tie-break margin `0.03/0.07/0.12`
- 场景：`default_eval`、`host_alert_order_perturb`、`mission_preference_shift`、`unseen_seed_eval`
- Seed：train seed 703（4 个 train run）；eval seed groups 1701/1702/1703；true unseen 使用 `1801/1802/1803` 且保留 logical eval group
- 持续时间：未记录
- 关键指标：聚合 `rows=52`、`train_rows=4`、`eval_rows=48`、`gaps=36`；argmax default/host/shift/unseen 的 mean intent entropy 约 1.024/1.029/1.007/1.039（低于 1.2 门槛）；margin `0.03/0.07/0.12` 均将 mean intent entropy 提升到 >1.31，tiebreak rate 约 0.19-0.20，且 invalid/critical/mediator 仍为 0.0
- 产物：`runs/m8_tiebreak_sensitivity_aggregate/m8_tiebreak_sensitivity_results.csv`、`runs/m8_tiebreak_sensitivity_aggregate/m8_tiebreak_sensitivity_generalization_gap.csv`、`runs/m8_tiebreak_sensitivity_aggregate/m8_tiebreak_sensitivity_summary.md`
- 已更新文档：`experiment_records.md`，`results_summary.md`
- 备注：tie-break 是 evaluation-time deterministic 机制，解决的是低 margin argmax 固定；它不等同“训练期学到丰富 intent 切换”
- 下一步：M8 main 固定 `intent_selection_mode=responsibility`、`intent_tiebreak_margin=0.07`；如需进一步压低 tie-break rate，再做机制级 intent prior/regularizer，而非继续扫 margin

## 2026-05-27 22:42 Asia/Shanghai - m8-targeted-graph-tradeoff

- 类型：training / evaluation / baseline / ablation / generalization / aggregation
- 状态：已完成；true unseen seed offset 语义已落地并完成第一轮 trade-off 验证
- 命令：真实训练与评估命令详见各 run 目录下的 `run_status.json`；聚合产物位于 `runs/m8_targeted_graph_tradeoff_aggregate/`
- 配置：`configs/m8_targeted_graph_tradeoff.json`
- 方法：Graph-HMARL personalized + `history_soft` preference-loss + `intent_selection_mode=responsibility`/`intent_tiebreak_margin=0.07`；graph_mode 对比 `dynamic/static/entity_lite`；基线包含 `rule/sleep/random`
- 场景：`default_eval`、`host_alert_order_perturb`、`mission_preference_shift`、`unseen_seed_eval`
- Seed：train seeds 701/702/703（3 个 graph_mode 共 9 个 train run）；eval seed groups 1701/1702/1703；true unseen 使用 `1801/1802/1803` 且保留 logical eval group；baseline seeds 701/702/703
- 持续时间：未记录
- 关键指标：聚合 `rows=126`、`train_rows=9`、`eval_rows=108`、`baseline_rows=9`、`gaps=81`；三种 graph_mode 的 invalid action / mission critical block / mediator intervention 均为 0.0；default mean return：entity_lite -416.611±25.237（最好）、dynamic -464.167±31.993（稳健主线）、static -466.611±41.484；static 在 unseen 的 mean return 为 -376.722±36.973；边界仍在 entity_lite 的 seed 703 intent（unseen 下 `mean_intent_entropy≈1.139`，延续 M7 v3 的 seed703 弱点）
- 产物：`runs/m8_targeted_graph_tradeoff_aggregate/m8_targeted_graph_tradeoff_results.csv`、`runs/m8_targeted_graph_tradeoff_aggregate/m8_targeted_graph_tradeoff_generalization_gap.csv`、`runs/m8_targeted_graph_tradeoff_aggregate/m8_targeted_graph_tradeoff_summary.md`
- 已更新文档：`experiment_records.md`，`results_summary.md`
- 备注：本轮验证了 M8 的 `scenario_eval_seed_offsets` 语义：同一 logical eval group（如 1701）在 default 使用实际 seed 1701，在 unseen 使用实际 seed 1801；因此可把 `unseen_seed_eval` 解释为 true unseen seed，但仍是 targeted 强度而非论文级统计
- 下一步：进入 M8 main 前先冻结“主线选择与解释边界”：dynamic 作为稳健主线，entity_lite 作为高 return 消融，static 作为结构归纳偏置对照；同时准备更大规模统计与论文图表

## 2026-05-27 20:53 Asia/Shanghai - m8-targeted-setup-dry-run

- 类型：planning / debug / dry-run
- 状态：已完成 M8 阶段 0-2；targeted dry-run 通过；后续真实 M8 targeted 已完成（见上方 `m8-targeted-graph-tradeoff` / `m8-tiebreak-sensitivity` / `m8-shared-head-collapse` 记录）
- 命令：`pytest -q tests/test_m7_experiments.py`；`pytest -q tests`；`scripts/run_m7_batch.py --config configs/m8_targeted_graph_tradeoff.json --dry-run`；`scripts/run_m7_batch.py --config configs/m8_tiebreak_sensitivity.json --dry-run`；`scripts/run_m7_batch.py --config configs/m8_shared_head_collapse.json --dry-run`
- 配置：`configs/m8_targeted_graph_tradeoff.json`、`configs/m8_tiebreak_sensitivity.json`、`configs/m8_shared_head_collapse.json`
- 方法：M8 claim-evidence 表；`scenario_eval_seed_offsets={"unseen_seed_eval": 100}` true unseen seed 映射；Graph-HMARL graph-mode trade-off、tie-break sensitivity、shared vs personalized heads targeted 小矩阵
- 场景：`default_eval`、`unseen_seed_eval`、`host_alert_order_perturb`、`mission_preference_shift`
- Seed：logical eval seed groups 1701、1702、1703；M8 true unseen 中 actual seeds 为 1801、1802、1803；graph tradeoff train seeds 701/702/703；tie-break sensitivity train seed 703；shared-head collapse train seeds 701/702/703
- 持续时间：未记录
- 关键指标：`test_m7_experiments.py` 为 `37 passed`；全量 `pytest -q tests` 为 `96 passed`，仅保留 Matplotlib/PyParsing deprecation warnings；`m8_targeted_graph_tradeoff` dry-run 展开 126 条命令；`m8_tiebreak_sensitivity` 展开 52 条命令；`m8_shared_head_collapse` 展开 60 条命令。dry-run 明确确认同一 logical eval group `1701` 下，`default_eval` 使用 actual `--seed 1701`，`unseen_seed_eval` 使用 actual `--seed 1801`，并保留 `--eval-seed-group 1701`。
- 产物：`docs/04_experiments/m8_claim_evidence.md`，`configs/m8_targeted_graph_tradeoff.json`，`configs/m8_tiebreak_sensitivity.json`，`configs/m8_shared_head_collapse.json`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`experiment_protocol.md`，`ablation_plan.md`，`module_specs.md`，`testing_plan.md`，`task_board.md`，`roadmap.md`，`decision_log.md`
- 备注：本轮修正的是 M8 起点语义；M7 v3 历史 `unseen_seed_eval` 仍不能回溯解释为真实未见随机种子泛化。`m8_tiebreak_sensitivity` 当前为保证 run_id 与评估口径隔离，会重复训练相同结构 checkpoint；如后续算力受限，可再实现 checkpoint reuse。
- 下一步：完成真实 M8 targeted 小矩阵后，再进入 M8 main 的统计扩大与论文证据整理（当前该小矩阵已完成，见上方三条记录）。

## 2026-05-27 18:09 Asia/Shanghai - m7-full-ready-v3

- 类型：training / evaluation / baseline / ablation / aggregation
- 状态：已完成；完整 M7 v3 Go；可以进入 M8 讨论与准备，但尚未启动 M8
- 命令：`pytest -q tests`；`scripts/run_m7_batch.py --config configs/m7_full_experiment_ready_v3_rehearsal.json --dry-run`；`scripts/run_m7_batch.py --config configs/m7_full_experiment_ready_v3_rehearsal.json`；`scripts/aggregate_results.py --runs-dir runs --tag m7_full_ready_v3_rehearsal`；`scripts/run_m7_batch.py --config configs/m7_full_experiment_ready_v3.json`；`scripts/aggregate_results.py --runs-dir runs --tag m7_full_ready_v3`
- 配置：`configs/m7_full_experiment_ready_v3_rehearsal.json`、`configs/m7_full_experiment_ready_v3.json`
- 方法：完整 M7 v3 ready matrix，包含 flat MAPPO、flat H-MARL、entity-lite H-MARL、Graph-HMARL shared dynamic、Graph-HMARL personalized entity_lite/static/dynamic、history current、hard guard、sleep/random/rule baselines；personalized preference-loss 主线使用 deterministic `responsibility` tie-break，margin 为 0.07
- 场景：`default_eval`、`unseen_seed_eval`、`host_alert_order_perturb`、`mission_preference_shift`
- Seed：train seeds 701、702、703；eval seed groups 1701、1702、1703；baseline seeds 701、702、703
- 持续时间：未记录
- 关键指标：pytest `94 passed`；rehearsal 聚合 `rows=6`、`train_rows=2`、`eval_rows=4`、`gaps=2`，全部 completed；正式 v3 聚合 `rows=360`、`train_rows=27`、`eval_rows=324`、`baseline_rows=9`、`gaps=243`，正式 360 个 run_status 全部 `completed`，evaluation checkpoint load success 最小值为 1.0。Graph-HMARL personalized dynamic 主线 36 个 eval row 的 invalid action rate、mission critical block rate、mediator intervention rate 全部为 0.0；intent entropy 最小值 1.3308、均值 1.4606；tiebreak rate 最大值 0.3246、均值 0.1847；seed 703 四个场景 entropy 为 1.3435/1.3435/1.3461/1.3326，均高于 1.2；return 相对 frozen baseline 全部通过 10% 不崩塌门槛。整体方法均值：Graph-HMARL entity_lite -421.681、static -451.375、dynamic -459.361，均优于 rule baseline -559.833 和 sleep baseline -637.333；shared dynamic entropy 0.3299 且 critical block 0.0611，继续作为负面对照
- 产物：`runs/m7_full_ready_v3_aggregate/m7_full_ready_v3_all_runs.csv`，`runs/m7_full_ready_v3_aggregate/m7_full_ready_v3_eval_runs.csv`，`runs/m7_full_ready_v3_aggregate/m7_full_ready_v3_train_runs.csv`，`runs/m7_full_ready_v3_aggregate/m7_full_ready_v3_baseline_runs.csv`，`runs/m7_full_ready_v3_aggregate/m7_full_ready_v3_generalization_gap.csv`，`runs/m7_full_ready_v3_aggregate/m7_full_ready_v3_summary.md`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`metrics.md`，`experiment_protocol.md`，`ablation_plan.md`，`module_specs.md`，`testing_plan.md`，`task_board.md`，`roadmap.md`，`decision_log.md`
- 备注：v3 达到进入 M8 的前置门控，但结论边界仍需保留：entity_lite graph 的整体 return 最好，但 seed 703 entropy 低于 1.2；dynamic graph 不是最高 return，但同时满足 safety、intent、tiebreak 和 return 稳定门控，因此仍作为稳健主线。不能把本轮写成最终论文级证明，只能写成“完整 M7 v3 Go，可进入 M8 证据整理和更完整实验设计”。
- 下一步：进入 M8 准备阶段，先制定 M8 计划与 claim-evidence 表，不直接扩大实验；M8 必须围绕 v3 发现的 dynamic/entity_lite trade-off、shared-head collapse、preference/tie-break 依赖边界设计。

## 2026-05-27 14:07 Asia/Shanghai - m7-intent-stability-tiebreak-confirm

- 类型：debug / evaluation / training / ablation / aggregation / interface
- 状态：已完成；seed 703 intent stability confirm Go；可以进入完整 M7 v3；已创建完整 M7 v3 配置但未启动真实完整 M7 v3
- 命令：`pytest -q tests`；旧 checkpoint diagnostic evaluation 6 次（`action_responsibility` No-Go、`responsibility` margin 0.10/0.07 对照）；`scripts/run_m7_batch.py --config configs/m7_intent_stability_seed703_tiebreak_pilot.json`；`scripts/aggregate_results.py --runs-dir runs --tag m7_intent_stability_seed703_tiebreak_pilot`；`scripts/run_m7_batch.py --config configs/m7_intent_stability_tiebreak_confirm.json`；`scripts/aggregate_results.py --runs-dir runs --tag m7_intent_stability_tiebreak_confirm`；`scripts/run_m7_batch.py --config configs/m7_full_experiment_ready_v3.json --dry-run`
- 配置：`configs/m7_intent_stability_seed703_tiebreak_pilot.json`、`configs/m7_intent_stability_tiebreak_confirm.json`、`configs/m7_full_experiment_ready_v3.json`
- 方法：`graph_hmarl_dynamic_responsibility_tiebreak007`、`graph_hmarl_dynamic_responsibility_tiebreak007_confirm`；完整 M7 v3 中 personalized preference-loss 主线使用 deterministic `intent_selection_mode=responsibility`、`intent_tiebreak_margin=0.07`
- 场景：pilot/confirm 使用 `default_eval`、`host_alert_order_perturb`、`mission_preference_shift`；完整 M7 v3 dry-run 覆盖 `default_eval`、`unseen_seed_eval`、`host_alert_order_perturb`、`mission_preference_shift`
- Seed：pilot train seed 703，eval seed groups 1701、1702、1703；confirm train seeds 702、703，eval seed groups 1701、1702、1703；完整 M7 v3 dry-run train seeds 701、702、703
- 持续时间：未记录
- 关键指标：pytest `94 passed`；seed703 tiebreak pilot 聚合 `rows=10`、`train_rows=1`、`eval_rows=9`、`gaps=6`，三场景 mean intent entropy 均高于 1.33，invalid action rate、mission critical block rate、mediator intervention rate 均为 0.0；confirm 聚合 `rows=20`、`train_rows=2`、`eval_rows=18`、`gaps=12`，seed 703 default/host/shift 的 mean return 分别为 -472.0/-472.0/-411.5，mean intent entropy 分别为 1.3435/1.3461/1.3326，checkpoint load success 为 1.0，invalid/critical/mediator intervention 均为 0.0；seed 702 default/host/shift 的 mean return 分别为 -436.3333/-450.1667/-425.3333，mean intent entropy 分别为 1.6094/1.6093/1.6094；paired gap 正常生成 12 行；完整 M7 v3 dry-run 展开 360 条命令并通过
- 产物：`src/cage4_eahmarl/training/intent_selection.py`，`configs/m7_intent_stability_seed703_tiebreak_pilot.json`，`configs/m7_intent_stability_tiebreak_confirm.json`，`configs/m7_full_experiment_ready_v3.json`，`runs/m7_intent_stability_seed703_tiebreak_pilot_aggregate`，`runs/m7_intent_stability_tiebreak_confirm_aggregate`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`metrics.md`，`experiment_protocol.md`，`ablation_plan.md`，`module_specs.md`，`testing_plan.md`，`task_board.md`，`roadmap.md`，`decision_log.md`
- 备注：`action_responsibility` tie-break margin 0.45 能提高 entropy 但 return 崩塌到约 -1269 至 -1301，判定 No-Go；最终采用更保守的 responsibility tie-break，仅在低 margin 候选 intent 内按 agent responsibility 做 deterministic 选择，不使用 stochastic evaluation。该修复解决的是 evaluation argmax 低 margin 固定问题，不等同于证明所有 intent 机制已经论文级成熟；per-agent collapse count 仍提示多数 agent 内部 intent 固定，应在完整 M7 v3 中作为解释边界报告。
- 下一步：可以按 `configs/m7_full_experiment_ready_v3.json` 启动完整 M7 v3，但本轮按用户要求已经停止在正式完整 M7 v3 之前；完整 M7 v3 运行后再判断是否进入 M8。

## 2026-05-27 12:20 Asia/Shanghai - m7-intent-stability-seed703-repair

- 类型：debug / training / evaluation / ablation / aggregation
- 状态：已完成；seed 703 intent stability repair No-Go；不进入 confirm，不创建完整 M7 v3
- 命令：`pytest -q tests`；`scripts/run_m7_batch.py --config configs/m7_intent_stability_seed703_entropy_probe.json --dry-run`；`scripts/run_m7_batch.py --config configs/m7_intent_stability_seed703_balance_pilot.json --dry-run`；`scripts/run_m7_batch.py --config configs/m7_intent_stability_confirm.json --dry-run`；旧 checkpoint diagnostic evaluation 3 场景；`scripts/aggregate_results.py --runs-dir runs --tag m7_intent_stability_seed703_diagnostic`；`scripts/run_m7_batch.py --config configs/m7_intent_stability_seed703_entropy_probe.json`；`scripts/aggregate_results.py --runs-dir runs --tag m7_intent_stability_seed703_entropy_probe`；`scripts/run_m7_batch.py --config configs/m7_intent_stability_seed703_balance_pilot.json`；`scripts/aggregate_results.py --runs-dir runs --tag m7_intent_stability_seed703_balance_pilot`
- 配置：`configs/m7_intent_stability_seed703_entropy_probe.json`、`configs/m7_intent_stability_seed703_balance_pilot.json`、`configs/m7_intent_stability_confirm.json`
- 方法：`graph_hmarl_dynamic_entropy005`、`graph_hmarl_dynamic_entropy010`、`graph_hmarl_dynamic_balance_margin`
- 场景：`default_eval`、`host_alert_order_perturb`、`mission_preference_shift`
- Seed：train seed 703；eval seed groups 1701、1702、1703；diagnostic 使用旧 `m7_fix_targeted_pilot` dynamic seed 703 checkpoint 与 eval seed group 1701
- 持续时间：未记录
- 关键指标：pytest `88 passed`；三个新配置 dry-run 均展开 20 条命令；diagnostic 聚合 `rows=3`、`gaps=2`，default/host/shift 的 `mean_intent_entropy` 约 1.0261/1.0293/1.0086，`mean_eval_intent_top1_margin` 约 0.1602/0.1601/0.1599，`mean_intent_prob_entropy` 约 1.7724，`mean_agent_intent_collapse_count` 约 3.4/3.1/3.4；entropy probe 聚合 `rows=20`、`train_rows=2`、`eval_rows=18`、`gaps=12`，`intent_entropy_coef=0.05/0.10` 结果几乎相同，default/host/shift 的 mean intent entropy 仍约 1.0240/1.0295/1.0074；balance pilot 聚合 `rows=20`、`train_rows=2`、`eval_rows=18`、`gaps=12`，低温 balance/margin 组 evaluation 指标与 entropy005 对照相同；训练侧 regularizer 信号非零但极小，`mean_weighted_intent_balance_loss≈2.52e-6`，`mean_weighted_intent_margin_loss≈4.09e-5`；所有 evaluation invalid action rate、mission critical block rate、mediator intervention rate 均为 0.0
- 产物：`runs/m7_intent_stability_seed703_diagnostic_aggregate`，`runs/m7_intent_stability_seed703_entropy_probe_aggregate`，`runs/m7_intent_stability_seed703_balance_pilot_aggregate`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`metrics.md`，`experiment_protocol.md`，`ablation_plan.md`，`module_specs.md`，`testing_plan.md`，`task_board.md`，`roadmap.md`，`decision_log.md`
- 备注：本轮把 seed 703 intent 问题重新界定为“soft intent 分布高熵但 deterministic argmax 排序固定”的低 margin 问题。普通 entropy bonus 和当前低温 balance/margin regularizer 均不足以改变 evaluation argmax intent 分布。不能把本轮写成 intent repair 成功，也不能进入完整 M7 v3。
- 下一步：暂停完整 M7 v3；设计结构性 intent repair，例如 mission-phase-aware intent prior、per-agent responsibility prior、action-type responsibility regularizer，或确定性低 margin intent tie-break 机制。新方案必须先在 seed 703 dynamic 小规模 pilot 中证明 `intent_entropy>=1.2` 且 safety/return 不劣化。

## 2026-05-27 11:06 Asia/Shanghai - m7-fix-targeted-pilot

- 类型：training / evaluation / ablation / aggregation / debug
- 状态：已完成；mission shift safety 修复 Go；intent stability 修复 No-Go；整体不进入完整 M7 v3
- 命令：`pytest -q tests`；`scripts/run_m7_batch.py --config configs/m7_fix_targeted_pilot.json --dry-run`；`scripts/run_m7_batch.py --config configs/m7_fix_targeted_pilot.json`；`scripts/aggregate_results.py --runs-dir runs --tag m7_fix_targeted_pilot`
- 配置：`configs/m7_fix_targeted_pilot.json`
- 方法：`graph_hmarl_dynamic_shift_fix_intent002`、`graph_hmarl_entity_lite_shift_fix_intent002`、`graph_hmarl_static_shift_fix_intent002`、`graph_hmarl_dynamic_shift_fix_no_intent_bonus`
- 场景：`default_eval`、`host_alert_order_perturb`、`mission_preference_shift`
- Seed：train seeds 702、703；eval seed groups 1701、1702、1703
- 持续时间：未记录
- 关键指标：pytest `80 passed`；dry-run 展开 80 条命令；真实运行 80 个 run，其中 train 8 个、eval 72 个，全部 run_status 为 `completed`；聚合 `rows=80`、`train_rows=8`、`eval_rows=72`、`gaps=48`；evaluation invalid action rate、mediator intervention rate、mission critical block rate 全部为 0.0；dynamic seed 702 mission shift critical block 从 v2 约 0.2127 降至 0.0，return 从 -563.1667 改善到 -537.3333；entity_lite seed 702 critical block 从约 0.2118 降至 0.0，但 mission shift return 从 -516.0 降到 -601.3333；static seed 702 critical block 从约 0.2016 降至 0.0，mission shift return 从 -470.0 改善到 -438.6667；seed 703 intent entropy 仍未达标，dynamic default/host/shift 约 1.0240/1.0295/1.0074，entity_lite 约 0.8739/0.8725/0.6966，static 约 0.8870/0.8856/0.7217；`intent_entropy_coef=0.02` 与 no-intent-bonus dynamic 对照结果几乎相同
- 产物：`configs/m7_fix_targeted_pilot.json`，`runs/m7_fix_targeted_pilot_aggregate/m7_fix_targeted_pilot_all_runs.csv`，`runs/m7_fix_targeted_pilot_aggregate/m7_fix_targeted_pilot_eval_runs.csv`，`runs/m7_fix_targeted_pilot_aggregate/m7_fix_targeted_pilot_train_runs.csv`，`runs/m7_fix_targeted_pilot_aggregate/m7_fix_targeted_pilot_generalization_gap.csv`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`metrics.md`，`experiment_protocol.md`，`ablation_plan.md`，`module_specs.md`，`testing_plan.md`，`task_board.md`，`roadmap.md`，`decision_log.md`
- 备注：本轮修复了 `mission_preference_shift` 下 `history_soft` 退化为 static shifted preference 的问题，证明 shifted family preference 能消除本轮 critical block；但 `intent_entropy_coef=0.02` 没有解决 seed 703 evaluation intent collapse。不能创建 `m7_full_experiment_ready_v3.json`，也不能进入 M8。
- 下一步：保留 shifted family preference；围绕 intent 稳定性做更小范围修复，例如提高/调度 intent entropy bonus、引入 intent usage balancing 或 per-agent intent diversity loss，并先用 seed 703 单点诊断通过后再考虑 M7 v3。

## 2026-05-27 02:20 Asia/Shanghai - m7-full-ready-v2

- 类型：training / evaluation / baseline / ablation / aggregation
- 状态：已完成；完整 M7 预实验矩阵闭环成功；阶段门控结论为 M8 No-Go
- 命令：`scripts/aggregate_results.py --runs-dir runs --tag m7_full_ready_v2`
- 配置：`configs/m7_full_experiment_ready_v2.json`
- 方法：完整 M7 ready matrix，包含 flat MAPPO、flat H-MARL、entity-lite H-MARL、Graph-HMARL shared/personalized heads、Graph-HMARL entity_lite/static/dynamic graph mode、history current/hard guard、sleep/random/rule baselines
- 场景：`default_eval`、`unseen_seed_eval`、`host_alert_order_perturb`、`mission_preference_shift`
- Seed：train seeds 701、702、703；eval seed groups 1701、1702、1703；baseline seeds 701、702、703
- 持续时间：未记录
- 关键指标：聚合 rows=360、train_rows=27、eval_rows=324、baseline_rows=9、gaps=243；所有 run_status 为 `completed`；evaluation checkpoint load success 最小值为 1.0；baseline mean return：random -2677.6667、rule -559.8333、sleep -637.3333；Graph-HMARL personalized entity_lite default mean return -444.4444，dynamic -486.4444，static -498.2778，均优于 sleep/rule baseline；Graph-HMARL shared dynamic default intent entropy 约 0.3292，出现明显 shared-head collapse；`mission_preference_shift` 下 dynamic/entity_lite/static preference-loss 组 mean critical block rate 分别约 0.0709、0.0706、0.0672，主要集中在 train seed 702；train seed 703 的多个 personalized graph 组 intent entropy 低于 1.2
- 产物：`runs/m7_full_ready_v2_aggregate/m7_full_ready_v2_all_runs.csv`，`runs/m7_full_ready_v2_aggregate/m7_full_ready_v2_results.csv`，`runs/m7_full_ready_v2_aggregate/m7_full_ready_v2_generalization_gap.csv`，`runs/m7_full_ready_v2_aggregate/m7_full_ready_v2_summary.md`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`metrics.md`，`experiment_protocol.md`，`ablation_plan.md`，`task_board.md`，`roadmap.md`，`decision_log.md`
- 备注：本轮证明完整 M7 实验链路和聚合链路已经可运行，但没有达到进入 M8 的安全与 intent 稳定性门控。不能写成 Graph Entity-HMARL 已论文级证明优于基线。
- 下一步：暂停 M8；进入 M7-Fix，优先修复 `mission_preference_shift` 下的 critical block 与 train seed 703 的 intent entropy 不稳定，再重跑小规模 targeted pilot。

## 2026-05-27 00:58 Asia/Shanghai - m7-full-readiness-gate

- 类型：training / evaluation / ablation / aggregation / interface / debug
- 状态：已完成；阶段门控结论为 Go；按目标要求停止在完整 M7 启动前
- 命令：`pytest -q tests`；`scripts/run_m7_batch.py --config configs/m7_action_preference_loss_pilot_v4.json`；`scripts/aggregate_results.py --runs-dir runs --tag m7_action_preference_loss_pilot_v4`；`scripts/run_m7_batch.py --config configs/m7_preference_loss_coef_pilot.json`；`scripts/aggregate_results.py --runs-dir runs --tag m7_preference_loss_coef_pilot`；`scripts/run_m7_batch.py --config configs/m7_hmarl_head_readiness_pilot.json`；`scripts/aggregate_results.py --runs-dir runs --tag m7_hmarl_head_readiness_pilot`；`scripts/run_m7_batch.py --config configs/m7_graph_entity_readiness_pilot.json`；`scripts/aggregate_results.py --runs-dir runs --tag m7_graph_entity_readiness_pilot`；`scripts/run_m7_batch.py --config configs/m7_full_experiment_ready.json --dry-run`
- 配置：`configs/m7_action_preference_loss_pilot_v4.json`，`configs/m7_preference_loss_coef_pilot.json`，`configs/m7_hmarl_head_readiness_pilot.json`，`configs/m7_graph_entity_readiness_pilot.json`，`configs/m7_full_experiment_ready.json`
- 方法：修复 mediator 改写动作后的 PPO policy 权重；`history_soft` 不再继承 traffic authority hard block；新增 Restore soft penalty；新增 `graph_mode=dynamic/static/entity_lite`；完成 preference-loss v4、系数 sweep、head readiness、graph/entity readiness 四个前置 pilot
- 场景：paired `default_eval` 与 `host_alert_order_perturb`；完整 M7 dry-run 覆盖 `default_eval`、`unseen_seed_eval`、`host_alert_order_perturb`、`mission_preference_shift`
- Seed：readiness pilot train seed 701，eval seed groups 1701、1702、1703；完整 M7 ready 配置 train seeds 701、702、703，eval seed groups 1701、1702、1703
- 持续时间：未记录
- 关键指标：最终单元测试 `73 passed`；v4 preference-loss 组 evaluation mean return 为 -75.0，invalid action rate 与 mission critical block rate 均为 0.0，intent entropy 约 1.3701，训练 `mean_pref_loss_value=0.3207`、`mean_weighted_loss_pref=0.0160`、`mean_preference_penalty_active_rate=0.0148`；系数 sweep 中 `0.01/0.05/0.1` 均保持 mean return -75.0 且 safety 为 0；H-MARL/head readiness 中 Graph-HMARL personalized dynamic return -75.0、intent entropy 1.3701，Graph-HMARL shared dynamic return -159.1667、intent entropy 0.6090；Graph/entity readiness 中 dynamic/static/entity-lite Graph-HMARL return 分别为 -75.0、-77.5、-77.5，三者 invalid 与 mission critical block 均为 0.0，paired gap 正确生成 15 行；完整 M7 ready dry-run 展开 360 条命令并未执行真实 M7
- 产物：`runs/m7_action_preference_loss_pilot_v4_aggregate`，`runs/m7_preference_loss_coef_pilot_aggregate`，`runs/m7_hmarl_head_readiness_pilot_aggregate`，`runs/m7_graph_entity_readiness_pilot_aggregate`，`configs/m7_full_experiment_ready.json`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`metrics.md`，`experiment_protocol.md`，`ablation_plan.md`，`module_specs.md`，`testing_plan.md`，`task_board.md`，`roadmap.md`，`decision_log.md`
- 备注：当前结论是“可以进入完整 M7 预实验”，不是“Graph Entity-HMARL 已正式优于所有基线”。full M7 应使用 `configs/m7_full_experiment_ready.json` 与新 tag `m7_full_ready`，避免污染历史 `m7` limit run。
- 下一步：由用户确认后执行完整 M7；推荐先运行 `--limit 1` 真实 rehearsal，再执行完整 `configs/m7_full_experiment_ready.json`，最后聚合 `--tag m7_full_ready`。

## 2026-05-26 23:48 Asia/Shanghai - m7-action-preference-loss-pilot-v2

- 类型：training / evaluation / ablation / aggregation / debug
- 状态：已完成；阶段门控结论为 No-Go
- 命令：`pytest -q tests`；`scripts/run_m7_batch.py --config configs/m7_action_preference_loss_pilot_v2.json --dry-run`；诊断训练 `scripts/train.py --algorithm graph_hmarl --updates 1 --rollout-steps 2 --episode-steps 5 --seed 7902 ... --tag m7_preference_penalty_signal_diagnostic --pref-loss-coef 0.05`；`scripts/aggregate_results.py --runs-dir runs --tag m7_preference_penalty_signal_diagnostic`；`scripts/run_m7_batch.py --config configs/m7_action_preference_loss_pilot_v2.json`；`scripts/aggregate_results.py --runs-dir runs --tag m7_action_preference_loss_pilot_v2`
- 配置：`configs/m7_action_preference_loss_pilot_v2.json`，4 个 Graph-HMARL personalized history 对照组合，train seed 701，eval seed groups 1701/1702/1703，`updates=10`，`rollout_steps=16`，`episode_steps=50`，每个 paired eval run 1 episode，`pref_loss_coef=0.05`
- 方法：`graph_hmarl_personalized_history_current` 使用 `history_legacy` + rule mediator；`graph_hmarl_personalized_history_hard_guard` 使用增强版 `history` + hard preference guard；`graph_hmarl_personalized_history_topk_mediator` 训练期 rule、评估期 `topk`，`action_selection_topk=5`；`graph_hmarl_personalized_history_preference_loss` 使用修复后的 `history_soft` + `pref_loss_coef=0.05`
- 场景：paired `default_eval` 与 `host_alert_order_perturb`
- Seed：正式 pilot train seed 701；eval seed groups 1701, 1702, 1703；诊断训练 seed 7902
- 持续时间：未记录
- 关键指标：pytest `58 passed`；dry-run 展开 28 条命令，只有 preference-loss 训练命令携带 `--pref-loss-coef 0.05`，评估命令不携带；诊断训练 `loss_pref=0.1938`、`weighted_loss_pref=0.00969`、`preference_penalty_mean=0.01264`、`preference_penalty_active_rate=0.00661`，满足“非零且不过宽”信号要求；正式运行 28 个 run，其中训练 4 个、评估 24 个，全部 run_status 为 `completed`；聚合 rows=28、train_rows=4、eval_rows=24、gaps=12；所有 evaluation invalid action rate 与 mission critical block rate 均为 0.0；`history_current` 与 `topk_mediator` 平均 return 均为 -75.0；`hard_guard` 与 `preference_loss` 平均 return 均为 -98.3333；`preference_loss` 训练均值 `mean_pref_loss_value=0.1813`、`mean_weighted_loss_pref=0.00907`、`mean_preference_penalty_mean=0.01200`、`mean_preference_penalty_active_rate=0.00450`，动作分布从 current 的 `AllowTrafficZone=16/Sleep=214` 变为 `AllowTrafficZone=112/Sleep=116`，但 evaluation return 未改善
- 产物：`configs/m7_action_preference_loss_pilot_v2.json`，`runs/m7_preference_penalty_signal_diagnostic_train_seed7902`，`runs/m7_preference_penalty_signal_diagnostic_aggregate`，`runs/m7_action_preference_loss_pilot_v2_train_*`，`runs/m7_action_preference_loss_pilot_v2_eval_*`，`runs/m7_action_preference_loss_pilot_v2_aggregate/m7_action_preference_loss_pilot_v2_results.csv`，`runs/m7_action_preference_loss_pilot_v2_aggregate/m7_action_preference_loss_pilot_v2_train_runs.csv`，`runs/m7_action_preference_loss_pilot_v2_aggregate/m7_action_preference_loss_pilot_v2_generalization_gap.csv`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`metrics.md`，`experiment_protocol.md`，`ablation_plan.md`，`module_specs.md`，`testing_plan.md`，`task_board.md`，`roadmap.md`，`decision_log.md`
- 备注：本轮修复了 `history_soft` 的 penalty 信号，并修正 PPO update 分布使用 adjusted logits 的口径，使 old rollout 分布和 update 分布一致。失败点已经从“没有训练信号”推进为“训练信号存在但没有带来 return 改善”；因此不能进入完整 M7，也不能宣称 preference loss 已成熟。
- 下一步：暂停系数敏感性和 Graph/H-MARL 大消融；转向更显式的 preference-aware logit shaping 或 reward-side preference shaping，并要求新机制同时满足 `mean_total_return >= -85.0`、安全指标达标和动作分布变化可解释。

## 2026-05-26 23:16 Asia/Shanghai - m7-action-preference-loss-pilot

- 类型：training / evaluation / ablation / aggregation / debug
- 状态：已完成；阶段门控结论为 No-Go
- 命令：`pytest -q tests`；`scripts/run_m7_batch.py --config configs/m7_action_preference_loss_pilot.json --dry-run`；`scripts/run_m7_batch.py --config configs/m7_action_preference_loss_pilot.json`；`scripts/aggregate_results.py --runs-dir runs --tag m7_action_preference_loss_pilot`；诊断补丁后再次执行 `pytest -q tests`、dry-run 和独立诊断训练 `scripts/train.py --algorithm graph_hmarl --updates 1 --rollout-steps 2 --episode-steps 5 --seed 7901 ... --tag m7_action_preference_loss_pilot_diagnostic --pref-loss-coef 0.05`
- 配置：`configs/m7_action_preference_loss_pilot.json`，4 个 Graph-HMARL personalized history 对照组合，train seed 701，eval seed groups 1701/1702/1703，`updates=10`，`rollout_steps=16`，`episode_steps=50`，每个 paired eval run 1 episode
- 方法：`graph_hmarl_personalized_history_current` 使用 `history_legacy` + rule mediator；`graph_hmarl_personalized_history_hard_guard` 使用增强版 `history` + hard preference guard；`graph_hmarl_personalized_history_topk_mediator` 训练期 rule、评估期 `topk`，`action_selection_topk=5`；`graph_hmarl_personalized_history_preference_loss` 使用 `history_soft` + `pref_loss_coef=0.05`
- 场景：paired `default_eval` 与 `host_alert_order_perturb`
- Seed：正式 pilot train seed 701；eval seed groups 1701, 1702, 1703；诊断训练 seed 7901
- 持续时间：未记录
- 关键指标：首次 pytest 为 `51 passed`；正式运行 28 个 run，其中训练 4 个、评估 24 个，全部 run_status 为 `completed`；聚合 rows=28、train_rows=4、eval_rows=24、gaps=12；所有 evaluation invalid action rate、mission critical block rate、mediator intervention rate 均为 0.0；`history_current` 与 `topk_mediator` 平均 return 均为 -75.0；`hard_guard` 与 `preference_loss` 平均 return 均为 -98.3333；`preference_loss` intent entropy 约 1.3739，restore rate 约 0.0190；训练期 `loss_pref`、`weighted_loss_pref`、`preference_penalty_mean` 和 `preference_penalty_active_rate` 均为 0.0，说明本轮 preference loss 没有形成有效训练信号；诊断补丁后 pytest 为 `54 passed`，独立诊断训练已写出训练 `metrics.csv`，聚合可读取 `mean_pref_loss_coef=0.05` 与 `mean_pref_loss_value=0.0`
- 产物：`runs/m7_action_preference_loss_pilot_train_*`，`runs/m7_action_preference_loss_pilot_eval_*`，`runs/m7_action_preference_loss_pilot_aggregate/m7_action_preference_loss_pilot_results.csv`，`runs/m7_action_preference_loss_pilot_aggregate/m7_action_preference_loss_pilot_train_runs.csv`，`runs/m7_action_preference_loss_pilot_aggregate/m7_action_preference_loss_pilot_generalization_gap.csv`，`runs/m7_action_preference_loss_pilot_diagnostic_train_pref_loss_metrics_seed7901`，`runs/m7_action_preference_loss_pilot_diagnostic_aggregate`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`metrics.md`，`experiment_protocol.md`，`ablation_plan.md`，`module_specs.md`，`testing_plan.md`，`task_board.md`，`roadmap.md`，`decision_log.md`
- 备注：本轮验证了 action preference loss 的工程入口和诊断链路，但没有证明 preference loss 缓解 hard/soft preference 的 return trade-off。核心失败原因不是 safety，而是训练期 penalty 信号为空，导致 preference loss 没有实际推动策略分布变化。完整 M7 继续暂停。
- 下一步：不要进入 Phase 2 系数敏感性；应先修复 preference penalty 信号构造，使 `history_soft` 在训练期产生非零、可解释、不过强的 action penalty，再重跑 paired pilot。

## 2026-05-26 21:47 Asia/Shanghai - m7-topk-mediator-pilot

- 类型：training / evaluation / ablation / aggregation
- 状态：已完成；阶段门控结论为 No-Go
- 命令：`pytest -q tests`；`scripts/run_m7_batch.py --config configs/m7_topk_mediator_pilot.json --dry-run`；`scripts/run_m7_batch.py --config configs/m7_topk_mediator_pilot.json --overwrite`；`scripts/aggregate_results.py --runs-dir runs --tag m7_topk_mediator_pilot`
- 配置：`configs/m7_topk_mediator_pilot.json`，3 个 Graph-HMARL personalized history 对照组合，train seed 701，eval seed groups 1701/1702/1703，`updates=10`，`rollout_steps=16`，`episode_steps=50`，每个 paired eval run 1 episode
- 方法：`graph_hmarl_personalized_history_current` 使用 `history_legacy` + rule mediator；`graph_hmarl_personalized_history_hard_guard` 使用增强版 `history` + hard preference guard + rule mediator；`graph_hmarl_personalized_history_topk_mediator` 训练期仍使用 rule mediator，评估期使用 `topk` mediator，`action_selection_topk=5`
- 场景：paired `default_eval` 与 `host_alert_order_perturb`
- Seed：train seed 701；eval seed groups 1701, 1702, 1703
- 持续时间：未记录
- 关键指标：pytest `45 passed`；dry-run 21 条命令；真实运行 21 个 run，其中训练 3 个、评估 18 个；3 个 checkpoint 均存在；所有 run_status 为 `completed`；聚合 gaps=9；所有 evaluation invalid action rate、mission critical block rate、mediator intervention rate 均为 0.0；`history_current` 与 `topk_mediator` 的平均 return 均为 -75.0，intent entropy 均约 1.4765；`hard_guard` 平均 return 为 -98.3333，blocked guard rate 约 0.1211，intent entropy 约 1.3739；`topk_mediator_replacement_rate=0.0`，`topk_fallback_sleep_rate=0.0`，`topk_selected_rank_mean` 为空，说明本轮 top-k mediator 没有实际介入；host-order perturbation paired gap 均为 0.0
- 产物：`configs/m7_topk_mediator_pilot.json`，`runs/m7_topk_mediator_pilot_train_*`，`runs/m7_topk_mediator_pilot_eval_*`，`runs/m7_topk_mediator_pilot_aggregate/m7_topk_mediator_pilot_results.csv`，`runs/m7_topk_mediator_pilot_aggregate/m7_topk_mediator_pilot_generalization_gap.csv`，`runs/m7_topk_mediator_pilot_aggregate/m7_topk_mediator_pilot_summary.md`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`metrics.md`，`experiment_protocol.md`，`ablation_plan.md`，`module_specs.md`，`testing_plan.md`，`task_board.md`，`roadmap.md`，`decision_log.md`
- 备注：本轮已实现 evaluation-only `ScoringMediator`、`eval_mediator_mode`、`action_selection_topk`、top-k action-selection 诊断与聚合指标。实际结果显示该 top-k mediator 在当前 policy 分布下没有触发替换，因此不能作为缓解 hard/soft preference return trade-off 的证据。该结果不能表述为 Graph Entity-HMARL 已优于基线，也不能进入完整 M7。
- 下一步：进入 action preference loss 或训练期偏好引导设计；同时保留 top-k 日志，用于后续确认策略是否真的提出 unsafe/high-cost 候选。

## 2026-05-26 20:34 Asia/Shanghai - m7-action-selection-pilot

- 类型：training / evaluation / ablation / aggregation
- 状态：已完成
- 命令：`pytest -q tests`；`scripts/run_m7_batch.py --config configs/m7_action_selection_pilot.json --dry-run`；`scripts/run_m7_batch.py --config configs/m7_action_selection_pilot.json --overwrite`；`scripts/aggregate_results.py --runs-dir runs --tag m7_action_selection_pilot`
- 配置：`configs/m7_action_selection_pilot.json`，3 个 Graph-HMARL personalized history action-selection 对照组合，train seed 701，eval seed groups 1701/1702/1703，`updates=10`，`rollout_steps=16`，`episode_steps=50`，每个 paired eval run 1 episode
- 方法：`graph_hmarl_personalized_history_current` 使用 `history_legacy`；`graph_hmarl_personalized_history_hard_guard` 使用增强版 `history` + hard preference guard；`graph_hmarl_personalized_history_soft_penalty` 使用 `history_soft` + action-logit soft penalty
- 场景：paired `default_eval` 与 `host_alert_order_perturb`
- Seed：train seed 701；eval seed groups 1701, 1702, 1703
- 持续时间：未记录
- 关键指标：pytest `37 passed`；dry-run 21 条命令；真实运行 21 个 run，其中训练 3 个、评估 18 个；3 个 checkpoint 均存在；聚合 gaps=9；所有 evaluation invalid action rate 为 0.0；所有组合的 `mission_critical_block_rate` 与 `mediator_intervention_rate` 均为 0.0；`history_current` default/perturb 平均 return 均为 -75.0，intent entropy 约 1.4727 / 1.4803，restore rate 0.0；`history_hard_guard` default/perturb 平均 return 均为 -98.3333，`blocked_by_preference_guard_rate` 约 0.1211，`allow_after_block_guard_rate` 为 1.0，restore rate 约 0.0190；`history_soft_penalty` default/perturb 平均 return 均为 -98.3333，`soft_penalty_candidate_rate` 约 0.1211，`soft_penalty_selected_rate` 为 0.0，restore rate 约 0.0190；host-order perturbation paired gap 均为 0.0
- 产物：`configs/m7_action_selection_pilot.json`，`runs/m7_action_selection_pilot_train_*`，`runs/m7_action_selection_pilot_eval_*`，`runs/m7_action_selection_pilot_aggregate/m7_action_selection_pilot_results.csv`，`runs/m7_action_selection_pilot_aggregate/m7_action_selection_pilot_generalization_gap.csv`，`runs/m7_action_selection_pilot_aggregate/m7_action_selection_pilot_summary.md`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`metrics.md`，`experiment_protocol.md`，`ablation_plan.md`，`module_specs.md`，`testing_plan.md`，`task_board.md`，`roadmap.md`，`decision_log.md`
- 备注：本次验证了 mask 前 top-k、mask/penalty 后 action-selection 诊断日志和 hard/soft preference 对照。结果说明 hard guard 能屏蔽关键区域 BlockTrafficZone，但会把动作替换链推向 AllowTrafficZone，并带来 return 下降；soft penalty 没有被最终选中，却在训练后表现出与 hard guard 相同的 return 下降，说明当前 soft penalty 还不是成熟的 action-selection 优化方案。本轮仍是 MVP 加固复测，不是完整 M7 论文预实验。
- 下一步：不进入完整 M7 主实验；优先实现 preference-aware top-k candidate mediator 或训练期 action preference loss，用低代价候选动作替代简单 Sleep/Allow/Restore 替代链，同时继续保持 `mission_critical_block_rate=0.0`。

## 2026-05-26 13:42 Asia/Shanghai - m7-scoring-pilot

- 类型：training / evaluation / ablation / aggregation
- 状态：已完成
- 命令：`pytest -q tests`；`scripts/run_m7_batch.py --config configs/m7_scoring_pilot.json --dry-run`；`scripts/run_m7_batch.py --config configs/m7_scoring_pilot.json --overwrite`；`scripts/aggregate_results.py --runs-dir runs --tag m7_scoring_pilot`
- 配置：`configs/m7_scoring_pilot.json`，2 个 Graph-HMARL personalized history 对照组合，train seed 701，eval seed groups 1701/1702/1703，`updates=10`，`rollout_steps=16`，`episode_steps=50`，每个 paired eval run 1 episode
- 方法：`graph_hmarl_personalized_history_current` 使用 `history_legacy`；`graph_hmarl_personalized_history_scoring` 使用增强版 `history` + traffic preference action mask guard
- 场景：paired `default_eval` 与 `host_alert_order_perturb`
- Seed：train seed 701；eval seed groups 1701, 1702, 1703
- 持续时间：未记录
- 关键指标：pytest `35 passed`；dry-run 14 条命令；真实运行 14 个 run，其中训练 2 个、评估 12 个；2 个 checkpoint 均存在；聚合 gaps=6；所有 evaluation invalid action rate 为 0.0；修正后两组 evaluation 的 `mission_critical_block_rate`、`mediator_intervention_rate`、`mediator_changed_traffic_rate` 均为 0.0；`history_current` 平均 return -75.0、intent entropy 约 1.4765；`history_scoring` 平均 return -98.3333、intent entropy 约 1.3739、restore rate 约 0.0190；host-order perturbation paired gap 均为 0.0
- 产物：`configs/m7_scoring_pilot.json`，`runs/m7_scoring_pilot_train_*`，`runs/m7_scoring_pilot_eval_*`，`runs/m7_scoring_pilot_aggregate/m7_scoring_pilot_results.csv`，`runs/m7_scoring_pilot_aggregate/m7_scoring_pilot_generalization_gap.csv`，`runs/m7_scoring_pilot_aggregate/m7_scoring_pilot_summary.md`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`metrics.md`，`experiment_protocol.md`，`ablation_plan.md`，`module_specs.md`，`testing_plan.md`，`task_board.md`，`roadmap.md`，`decision_log.md`
- 备注：第一次 scoring pilot 显示增强版只做 preference vector 与 scoring terms 时不能降低 `mission_critical_block`，随后加入仅对增强版 `history` 生效的 traffic preference action mask guard 并重跑。最终结果说明安全性指标已被压低，但 return 略差且 restore rate 上升；本次仍是 MVP 加固复测，不是完整 M7 论文预实验。
- 下一步：不要直接宣称 scoring 版本性能更优；应先诊断 guard 后的 Restore 替代行为和 reward trade-off，再决定是否运行完整 M7 或继续做 action-selection/top-k mediator。

## 2026-05-26 11:39 Asia/Shanghai - m7-preference-pilot

- 类型：training / evaluation / ablation / aggregation
- 状态：已完成
- 命令：`pytest -q tests`；`scripts/run_m7_batch.py --config configs/m7_preference_pilot.json --dry-run`；`scripts/run_m7_batch.py --config configs/m7_preference_pilot.json --overwrite`；`scripts/aggregate_results.py --runs-dir runs --tag m7_preference_pilot`
- 配置：`configs/m7_preference_pilot.json`，5 个方法组合，train seed 701，eval seed groups 1701/1702/1703，`updates=10`，`rollout_steps=16`，`episode_steps=50`，每个 paired eval run 1 episode
- 方法：`hmarl_shared_none`，`hmarl_personalized_static`，`graph_hmarl_shared_static`，`graph_hmarl_personalized_static`，`graph_hmarl_personalized_history`
- 场景：paired `default_eval` 与 `host_alert_order_perturb`
- Seed：train seed 701；eval seed groups 1701, 1702, 1703
- 持续时间：未记录
- 关键指标：pytest `28 passed`；dry-run 35 条命令；真实运行 35 个 run，其中训练 5 个、评估 30 个；5 个 checkpoint 均存在；聚合 gaps=15；所有评估 invalid action rate 为 0.0；`hmarl_shared_none` 平均 return -770.0 且 intent entropy 0.0；`hmarl_personalized_static` default 平均 return -220.0、perturb 平均 return -176.6667、intent entropy 约 1.38；`graph_hmarl_personalized_history` 两场景平均 return 均为 -85.0、intent entropy 约 1.4045、mediator intervention rate 0.2
- 产物：`configs/m7_preference_pilot.json`，`runs/m7_preference_pilot_train_*`，`runs/m7_preference_pilot_eval_*`，`runs/m7_preference_pilot_aggregate/m7_preference_pilot_results.csv`，`runs/m7_preference_pilot_aggregate/m7_preference_pilot_generalization_gap.csv`，`runs/m7_preference_pilot_aggregate/m7_preference_pilot_summary.md`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`experiment_protocol.md`，`ablation_plan.md`，`metrics.md`，`module_specs.md`，`testing_plan.md`，`task_board.md`，`roadmap.md`
- 备注：本次结果表明 personalized heads 明显缓解了此前 H-MARL 的单一 intent collapse；history preference + rule mediator 能产生可解释 intervention，但 `mission_critical_block` 仍频繁出现，说明后续 scoring mediator 与 preference violation 约束需要继续增强。本轮仍是 pilot，不作为最终论文结论。
- 下一步：优先修复/增强 traffic-control intent 的偏好约束与 mediator scoring，再运行完整 M7 主实验和消融矩阵。

## 2026-05-26 10:13 Asia/Shanghai - m7-pilot-preflight

- 类型：training / evaluation / aggregation
- 状态：已完成
- 命令：`pytest -q tests`；`scripts/run_m7_batch.py --config configs/m7_pilot.json --dry-run`；`scripts/run_m7_batch.py --config configs/m7_pilot.json --overwrite`；`scripts/aggregate_results.py --runs-dir runs --tag m7_pilot`
- 配置：`configs/m7_pilot.json`，1 个 train seed，2 个评估场景，`updates=10`，`rollout_steps=16`，`episode_steps=50`，`eval_episodes=5`
- 方法：MAPPO、H-MARL、Graph Entity-HMARL
- 场景：`default_eval`；`host_alert_order_perturb`
- Seed：train seed 701；eval seeds 1701, 1702
- 持续时间：未记录
- 关键指标：pytest `23 passed`；pilot 共 9 个 run，其中训练 3 个、评估 6 个；所有评估 invalid action rate 为 0.0；Graph Entity-HMARL return 为 -108.0 / -120.0，gap 12.0；H-MARL return 为 -1274.0 / -1276.0，gap 2.0；MAPPO return 为 -288.0 / -197.0，gap -91.0
- 产物：`configs/m7_pilot.json`，`runs/m7_pilot_train_*`，`runs/m7_pilot_eval_*`，`runs/m7_pilot_aggregate/m7_pilot_results.csv`，`runs/m7_pilot_aggregate/m7_pilot_generalization_gap.csv`，`runs/m7_pilot_aggregate/m7_pilot_summary.md`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`experiment_protocol.md`，`ablation_plan.md`，`testing_plan.md`，`task_board.md`
- 备注：本次是实验前加固和 pilot，目标是验证流程可信度、run 防污染、状态文件、训练/评估分表与泛化 gap 配对，不作为最终论文结论。`host_alert_order_perturb` 是 observation-level host alert order perturbation，不表示 CAGE4 真实拓扑变化。
- 下一步：在确认 pilot 产物可复现后，运行完整 M7 主实验矩阵，再运行 M7 消融矩阵。

## 2026-05-26 02:53 Asia/Shanghai - m7-pre-experiment-framework

- 类型：training / evaluation / aggregation
- 状态：已完成
- 命令：`pytest -q tests`；`scripts/run_m7_batch.py --config configs/m7_pre_experiment.json --dry-run`；`scripts/run_m7_batch.py --config configs/m7_pre_experiment.json --limit 1`；`scripts/aggregate_results.py --runs-dir runs --tag m7`
- 配置：`configs/m7_pre_experiment.json`，`limit_overrides` 用于最小闭环验收
- 方法：M7 论文预实验框架；MAPPO limit 1 训练与 default_eval 评估
- 场景：CAGE4 `BlueEnterpriseWrapper`，M7 default_eval
- Seed：701, 1701
- 持续时间：未记录
- 关键指标：pytest `19 passed`；dry-run 展开 54 条命令；limit 1 评估 return -20.0，invalid action rate 0.0；聚合 rows=2，gaps=0
- 产物：`configs/m7_pre_experiment.json`，`scripts/run_m7_batch.py`，`scripts/aggregate_results.py`，`runs/m7_train_mappo_main_seed701`，`runs/m7_eval_mappo_main_default_eval_seed1701`，`runs/m7_aggregate`
- 已更新文档：`experiment_records.md`，`results_summary.md`，`experiment_protocol.md`，`ablation_plan.md`，`task_board.md`，`roadmap.md`，`module_specs.md`，`testing_plan.md`
- 备注：这是 M7 框架验收与最小运行，不是完整 3 seeds 论文预实验结果。
- 下一步：执行完整 M7 预实验矩阵，并根据聚合表分析泛化 gap。

## 2026-05-26 00:52 Asia/Shanghai - m0-m6-short-prototype

- 类型：综合阶段验收
- 状态：已完成
- 命令：`pytest -q tests`，`scripts/smoke_cage4.py`，`scripts/run_rule_baseline.py`，`scripts/train.py`，`scripts/evaluate.py`
- 配置：`/home/waylandlee/cc4`，`cc4` 环境，短训练原型
- 方法：M0-M6 连续阶段化研发
- 场景：CAGE4 `BlueEnterpriseWrapper`
- Seed：123, 124, 201-205, 301-305, 401-406
- 持续时间：未记录
- 关键指标：pytest `15 passed`；所有短运行 invalid action rate 为 0.0；Graph Entity-HMARL checkpoint 可加载评估
- 产物：`runs/` 下各阶段 run 目录；新增 `src/cage4_eahmarl/` 模块与 `scripts/` 脚本
- 已更新文档：`cage4_interface_notes.md`，`results_summary.md`，`experiment_records.md`，`task_board.md`，`roadmap.md`，`module_specs.md`，`testing_plan.md`
- 备注：本记录是 M0-M6 的短训练原型门控，不代表论文级最终性能。
- 下一步：进入 M7 前，需要扩展多 seed、长 horizon、完整消融和泛化实验。

## 2026-05-26 00:52 Asia/Shanghai - eval-mappo-hmarl-graph

- 类型：evaluation
- 状态：已完成
- 命令：`scripts/evaluate.py --checkpoint ... --episodes 2 --episode-steps 8`
- 配置：`pad_spaces=True`，episode steps 8
- 方法：MAPPO、H-MARL、Graph Entity-HMARL
- 场景：CAGE4 checkpoint 加载评估
- Seed：405, 402, 406
- 持续时间：未记录
- 关键指标：`eval_mappo_seed405` return -60.0；`eval_hmarl_seed402` return -15.0；`eval_graph_hmarl_seed406` return 0.0；invalid action rate 均为 0.0
- 产物：`runs/eval_mappo_seed405`，`runs/eval_hmarl_seed402`，`runs/eval_graph_hmarl_seed406`
- 已更新文档：`results_summary.md`，`experiment_records.md`
- 备注：短评估只验证 checkpoint 可加载和动作 mask 执行稳定性。
- 下一步：增加固定评估协议和多 seed 对比。

## 2026-05-26 00:52 Asia/Shanghai - train-ippo-mappo-hmarl-graph

- 类型：training
- 状态：已完成
- 命令：`scripts/train.py --algorithm <ippo|mappo|hmarl|graph_hmarl> --updates 3 --rollout-steps 4 --episode-steps 8`
- 配置：`pad_spaces=True`，自研 PyTorch，短训练
- 方法：IPPO、MAPPO、H-MARL、Graph Entity-HMARL
- 场景：CAGE4 短训练
- Seed：301, 305, 303, 304
- 持续时间：未记录
- 关键指标：4 类算法均完成 3 个 update；loss/entropy 无 NaN；均保存 `checkpoint.pt`
- 产物：`runs/train_ippo_seed301`，`runs/train_mappo_seed305`，`runs/train_hmarl_seed303`，`runs/train_graph_hmarl_seed304`
- 已更新文档：`results_summary.md`，`experiment_records.md`
- 备注：MAPPO 已补充 centralized critic，actor 仍只使用局部 observation 和 action mask。
- 下一步：补充更正式的 rollout 统计和学习曲线。

## 2026-05-26 00:52 Asia/Shanghai - baseline-and-mediator-batch

- 类型：baseline
- 状态：已完成
- 命令：`scripts/run_rule_baseline.py --episodes 10 --episode-steps 10`
- 配置：`pad_spaces=False`，CAGE4 episode steps 10
- 方法：Sleep、RandomMasked、RuleBaseline、RuleMediator
- 场景：CAGE4 短 baseline 与 mediator 检查
- Seed：201, 202, 203, 204, 205
- 持续时间：未记录
- 关键指标：Sleep return -5.5；RandomMasked return -73.5；RuleBaseline return -5.5；RandomMasked+mediator return -54.0；RuleBaseline+mediator return -8.0
- 产物：`runs/sleep_raw_seed201`，`runs/random_raw_seed202`，`runs/rule_raw_seed203`，`runs/random_mediator_seed204`，`runs/rule_mediator_seed205`
- 已更新文档：`results_summary.md`，`experiment_records.md`
- 备注：RuleBaseline 当前偏保守，后续需要增强告警驱动逻辑。
- 下一步：将 mediator 与 H-MARL action candidates 更紧密结合。

## 2026-05-26 00:52 Asia/Shanghai - m0-smoke-sleep-random

- 类型：smoke
- 状态：已完成
- 命令：`scripts/smoke_cage4.py --steps 3 --seed 123 --mode sleep`；`scripts/smoke_cage4.py --steps 3 --seed 124 --mode random`
- 配置：`pad_spaces=False`
- 方法：Sleep smoke；RandomMasked smoke
- 场景：CAGE4 `BlueEnterpriseWrapper`
- Seed：123, 124
- 持续时间：未记录
- 关键指标：5 个 blue agents；普通 agent obs shape 92；`blue_agent_4` obs shape 210；普通 action n 82；`blue_agent_4` action n 242
- 产物：终端 JSON 输出
- 已更新文档：`cage4_interface_notes.md`，`experiment_records.md`
- 备注：Gym 与 Matplotlib 警告为非阻塞。
- 下一步：将 smoke 输出中的接口事实用于 ActionCatalog 和 observation schema。

## 2026-05-25 23:20 Asia/Shanghai - docs-skill-created

- 类型：项目管理
- 状态：已完成
- 命令：不适用
- 配置：不适用
- 方法：文档同步流程搭建
- 场景：项目文档管理
- Seed：不适用
- 持续时间：未记录
- 关键指标：无
- 产物：`/mnt/c/Users/waylandlee/.codex/skills/cage4-experiment-doc-sync`
- 已更新文档：`docs/README.md`，`docs/04_experiments/experiment_records.md`
- 备注：创建持续实验记录文件，并安装用于实验后文档同步的项目 skill。
- 下一步：每次 smoke test、基线运行、训练运行、评估运行、消融实验或失败实验后，使用 `$cage4-experiment-doc-sync` 同步记录。
