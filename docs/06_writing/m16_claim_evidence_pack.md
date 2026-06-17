# M16 Claim-Evidence Pack

本文档冻结 M16 Stage 33 的论文写作边界。它基于 Stage 32 的 `reward_neutral_future5_safe_residual` residual-label report specification，只用于论文中的方法定义、离线诊断、限制讨论和 future work，不用于主性能表、KEEP 对比或 official-style evaluation 结论。

## 结论

| Gate | Value |
| --- | --- |
| Stage 33 claim pack gate | `pass_to_manuscript_claim_evidence_pack_only` |
| Manuscript use gate | `claim_evidence_pack_only` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |
| Large evaluation gate | `hold` |

核心数据：

| Metric | Value |
| --- | ---: |
| Dataset rows | 1075 |
| Positive rows | 385 |
| Negative rows | 690 |
| Residual flip rows | 45 |
| Supported claims | 5 |
| Prohibited claims | 5 |

## Supported Claims

| ID | Section | Strength | Claim | Evidence | Required Qualification |
| --- | --- | --- | --- | --- | --- |
| M16-C1 | Method / Objective Design | `supported_offline_definition` | M16 defines a reward-neutral future-window residual label for studying delayed mission-safety outcomes. | Frozen label dataset: `1075` rows with `385/690` positive/negative labels; Stage 30 gate `pass_to_residual_label_dataset_freeze`. | Describe this as an offline label specification, not as a runtime reward or trained policy objective. |
| M16-C2 | Diagnostic Results | `limited_positive_evidence` | The residual signal remains nontrivial after filtering to immediate-reward-neutral rows. | `385/690` positive/negative rows; reward contrast `0.0000`; best pre-action F1+ `0.4759`. | Limit the claim to existing offline logs and delayed residual labels. |
| M16-C3 | Diagnostic Results | `source_local_counterfactual_evidence` | A tiny paired counterfactual audit finds direction-consistent residual label flips. | `45` pooled residual flips with `40/5` positive/negative flips. | State that the positive evidence is source-local and concentrated in the Stage 10 cap10 paired source. |
| M16-C4 | Limitations / Boundary Evidence | `negative_calibration_boundary` | The frozen residual label is not reliable enough to justify a calibrated runtime head. | Stage 31 gate `hold_calibration_not_reliable`; mean allowed AUROC/Brier/ECE `0.5973/0.2369/0.1396`. | Use this as a negative boundary explaining why no auxiliary-head training or closed-loop integration was run. |
| M16-C5 | Discussion / Future Work | `method_boundary` | M16 residual-label work currently supports a method-boundary discussion rather than a performance claim. | Stage 32 gate `pass_to_manuscript_evidence_table_only`; manuscript gate `offline_explanatory_evidence_only`; runtime/training gates `hold/hold`. | Keep the result out of main performance tables unless a future low-cost gate authorizes closed-loop evaluation. |

## Prohibited Claims

| ID | Prohibited Claim | Reason | Safe Alternative |
| --- | --- | --- | --- |
| M16-P1 | M16 residual labels improve closed-loop CAGE4 reward. | Stages 28-33 are offline diagnostics and writing artifacts only. | M16 residual labels provide offline objective-design evidence and a boundary for future closed-loop work. |
| M16-P2 | The residual label can be used as a calibrated predictor. | Stage 31 failed the calibration gate. | The calibration preflight is a negative result that blocks runtime head training. |
| M16-P3 | Stage 28-32 evidence replaces official-style `100 x 500` evaluation. | The evidence chain contains no new official-style rollout and no policy comparison. | Use Stage 28-32 as offline evidence, not as a leaderboard protocol result. |
| M16-P4 | M16 residual labels outperform KEEP or any leaderboard baseline. | No KEEP comparison or leaderboard-style metric is produced in this branch. | Compare KEEP only with approved closed-loop evaluation outputs, not this offline label report. |
| M16-P5 | Counterfactual consistency generalizes across all tested sources. | Stage 29 positive evidence is concentrated in Stage 10 cap10; Stage 14 sources have zero residual flips. | Report source-local counterfactual evidence and name the zero-flip boundary. |

## 写作位置建议

| Manuscript Section | Use |
| --- | --- |
| Method / Objective Design | 简要定义 reward-neutral future-window residual label，并说明为什么它只作为离线 objective-design probe。 |
| Diagnostic Results | 报告 Stage 28-30 的正负样本、弱 shortcut risk 和 source-local counterfactual flips。 |
| Limitations | 报告 Stage 31 calibration hold，说明没有训练 auxiliary head 或接入 runtime 的原因。 |
| Discussion / Future Work | 把 M16 写成 mission-aware objective 设计边界和 future-work basis，而不是当前主性能贡献。 |

## 产物

| Artifact | Path |
| --- | --- |
| Stage 33 script | `scripts/analyze_m16_mpbo_stage33_claim_pack.py` |
| Stage 33 test | `tests/test_analyze_m16_mpbo_stage33_claim_pack.py` |
| Stage 33 run directory | `runs/m16_stage33_mpbo_claim_evidence_pack/` |
| Summary | `runs/m16_stage33_mpbo_claim_evidence_pack/summary.md` |
| Supported claims CSV | `runs/m16_stage33_mpbo_claim_evidence_pack/m16_mpbo_stage33_claims.csv` |
| Prohibited claims CSV | `runs/m16_stage33_mpbo_claim_evidence_pack/m16_mpbo_stage33_prohibited_claims.csv` |
| Summary JSON | `runs/m16_stage33_mpbo_claim_evidence_pack/m16_mpbo_stage33_claim_pack_summary.json` |

## 下一步

下一步只适合做论文写作整理：把 M16 Stage 28-33 作为 method-boundary / negative-result / future-work material 放入讨论或附录。除非后续另有新的低成本 gate 明确放行，否则继续禁止 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 或 official-style evaluation。
