# M16 Manuscript Section Pack

本文档冻结 M16 Stage 34 的论文放置方案。它基于 Stage 33 的 claim-evidence pack，将 M16 residual-label 分支放入讨论、限制或附录，明确不进入主性能表、KEEP 对比或 official-style evaluation 叙事。

## 结论

| Gate | Value |
| --- | --- |
| Stage 34 section pack gate | `pass_to_manuscript_section_planning_only` |
| Manuscript use gate | `section_planning_only` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |
| Large evaluation gate | `hold` |

核心数据：

| Metric | Value |
| --- | ---: |
| Section rows | 5 |
| Guardrail rows | 5 |

## Section Placement

| Claim | Target Section | Placement | Safe Sentence | Qualification |
| --- | --- | --- | --- | --- |
| M16-C1 | Discussion or Appendix: Mission-aware objective boundary | short method-boundary paragraph | We define a reward-neutral future-window residual label as an offline probe for delayed mission-safety evidence. | Describe this as an offline label specification, not as a runtime reward or trained policy objective. |
| M16-C2 | Appendix: M16 residual-label diagnostics | diagnostic evidence table | In existing offline logs, the residual label retains nontrivial support after filtering to immediate-reward-neutral rows (`385/690` positive/negative rows; reward contrast `0.0000`; best pre-action F1+ `0.4759`). | Limit the claim to existing offline logs and delayed residual labels. |
| M16-C3 | Appendix: M16 residual-label diagnostics | counterfactual boundary paragraph | A small paired audit provides source-local direction-consistency evidence (`45` pooled residual flips with `40/5` positive/negative flips), concentrated in the Stage 10 cap10 source. | State that the positive evidence is source-local and concentrated in the Stage 10 cap10 paired source. |
| M16-C4 | Limitations | negative calibration paragraph | We do not train a calibrated runtime head from this label because the calibration preflight remains below reliability requirements (Stage 31 gate `hold_calibration_not_reliable`; mean allowed AUROC/Brier/ECE `0.5973/0.2369/0.1396`). | Use this as a negative boundary explaining why no auxiliary-head training or closed-loop integration was run. |
| M16-C5 | Discussion / Future Work | future-work paragraph | Accordingly, the M16 residual-label branch is used as method-boundary evidence and future-work motivation rather than as a performance result. | Keep the result out of main performance tables unless a future low-cost gate authorizes closed-loop evaluation. |

## Writing Guardrails

| Claim | Target Section | Do Not Write | Safe Rewrite |
| --- | --- | --- | --- |
| M16-P1 | Main Results | M16 residual labels improve closed-loop CAGE4 reward. | M16 residual labels provide offline objective-design evidence and a boundary for future closed-loop work. |
| M16-P2 | Method / Limitations | The residual label can be used as a calibrated predictor. | The calibration preflight is a negative result that blocks runtime head training. |
| M16-P3 | Experimental Protocol | Stage 28-32 evidence replaces official-style `100 x 500` evaluation. | Use Stage 28-32 as offline evidence, not as a leaderboard protocol result. |
| M16-P4 | Main Results | M16 residual labels outperform KEEP or any leaderboard baseline. | Compare KEEP only with approved closed-loop evaluation outputs, not this offline label report. |
| M16-P5 | Diagnostic Results | Counterfactual consistency generalizes across all tested sources. | Report source-local counterfactual evidence and name the zero-flip boundary. |

## 与当前论文大纲的关系

Stage 34 不改变当前 M8 frozen dynamic personalized 主线，也不改变主结果表。M16 residual-label 分支只建议放置在：

- Discussion：作为 mission-aware objective redesign 的边界和 future-work motivation。
- Limitations：说明为什么没有训练 auxiliary head 或 closed-loop runtime head。
- Appendix：放 residual-label diagnostics 表，包括 Stage 28-31 的离线证据链。

不建议放置在：

- Main Results：没有 closed-loop policy improvement 证据。
- KEEP comparison：没有同协议 baseline 比较。
- Experimental Protocol 的 official-style evaluation 小节：没有 `100 x 500` 运行。

## 产物

| Artifact | Path |
| --- | --- |
| Stage 34 script | `scripts/analyze_m16_mpbo_stage34_section_pack.py` |
| Stage 34 test | `tests/test_analyze_m16_mpbo_stage34_section_pack.py` |
| Stage 34 run directory | `runs/m16_stage34_mpbo_manuscript_section_pack/` |
| Summary | `runs/m16_stage34_mpbo_manuscript_section_pack/summary.md` |
| Section pack CSV | `runs/m16_stage34_mpbo_manuscript_section_pack/m16_mpbo_stage34_section_pack.csv` |
| Guardrails CSV | `runs/m16_stage34_mpbo_manuscript_section_pack/m16_mpbo_stage34_guardrails.csv` |
| Summary JSON | `runs/m16_stage34_mpbo_manuscript_section_pack/m16_mpbo_stage34_section_pack_summary.json` |

## 下一步

下一步只适合写作层面的整理：把 M16 residual-label diagnostics 做成附录表，把 negative calibration boundary 放入 Limitations，把 method-boundary sentence 放入 Discussion 或 Future Work。除非后续出现新的低成本 gate 放行，否则继续禁止 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 或 official-style evaluation。
