# M16 Paragraph/Table Pack

本文档冻结 M16 Stage 35 的论文段落、表格和图示写作包。它基于 Stage 34 的 section placement 与 writing guardrails，只服务 Discussion、Limitations 和 Appendix 写作，不进入 Main Results、KEEP comparison 或 official-style evaluation protocol。

## 结论

| Gate | Value |
| --- | --- |
| Stage 35 paragraph pack gate | `pass_to_manuscript_paragraph_table_pack_only` |
| Manuscript use gate | `paragraph_table_pack_only` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |
| Large evaluation gate | `hold` |

核心数据：

| Metric | Value |
| --- | ---: |
| Draft-safe paragraph rows | 5 |
| Appendix/limitation table specs | 2 |
| Figure specs | 1 |
| Claim checklist rows | 5 |

## Draft-Safe Paragraphs

| Paragraph | Section | Use |
| --- | --- | --- |
| `P-DISC-OBJ-01` | Discussion: Mission-aware objective boundary | 把 `reward_neutral_future5_safe_residual` 写成 offline objective-design probe，用于解释 delayed mission-safety evidence，而不是 runtime reward 或 trained objective。 |
| `P-LIM-CAL-01` | Limitations | 说明 Stage 31 calibration preflight 没有达到可靠性要求，因此不训练 runtime auxiliary head，也不接入 closed-loop training。 |
| `P-APP-SUP-01` | Appendix: M16 residual-label diagnostics | 报告 reward-neutral 子集仍有正负样本支撑：dataset rows `1075`，positive/negative `385/690`，reward contrast `0.0000`，best pre-action F1+ `0.4759`。 |
| `P-APP-CF-01` | Appendix: M16 residual-label diagnostics | 报告 tiny paired counterfactual consistency：pooled residual flips `45`，positive/negative flips `40/5`，但正证据集中在 Stage 10 cap10，其他 sources 是 zero-flip boundary。 |
| `P-DISC-FW-01` | Discussion / Future Work | 把 residual-label branch 写成 future mission-aware objective design 的 method-boundary evidence，不替代 closed-loop evaluation 或 external baseline comparison。 |

## Appendix Table Specs

| Table | Target Section | Must Include | Must Exclude |
| --- | --- | --- | --- |
| `T-APP-M16-01` | Appendix: M16 residual-label diagnostics | `1075` dataset rows；`385/690` positive/negative labels；reward contrast `0.0000`；best pre-action F1+ `0.4759`；`45` pooled residual flips；`40/5` positive/negative flips；Stage 31 AUROC/Brier/ECE `0.5973/0.2369/0.1396`。 | closed-loop reward gain；KEEP comparison；official-style `100 x 500` claim。 |
| `T-LIM-M16-02` | Limitations or Appendix | runtime/training/large-evaluation gates 全部为 `hold`；manuscript use gate 为 `paragraph_table_pack_only`。 | 任何把该分支提升到 Main Results 或 baseline comparison 的表述。 |

## Figure Spec

| Figure | Target Section | Type | Boundary |
| --- | --- | --- | --- |
| `F-DISC-M16-01` | Discussion or Appendix | evidence-gate flow diagram | 画成 audit/gate flow，而不是 policy architecture improvement 或 leaderboard result。终点必须是 manuscript evidence only。 |

## Claim Checklist

| Check | Severity | Risk Phrase | Safe Rewrite |
| --- | --- | --- | --- |
| `M16-P1` | `blocker` | M16 residual labels improve closed-loop CAGE4 reward. | M16 residual labels provide offline objective-design evidence and a boundary for future closed-loop work. |
| `M16-P2` | `major` | The residual label can be used as a calibrated predictor. | The calibration preflight is a negative result that blocks runtime head training. |
| `M16-P3` | `blocker` | Stage 28-32 evidence replaces official-style `100 x 500` evaluation. | Use Stage 28-32 as offline evidence, not as a leaderboard protocol result. |
| `M16-P4` | `blocker` | M16 residual labels outperform KEEP or any leaderboard baseline. | Compare KEEP only with approved closed-loop evaluation outputs, not this offline label report. |
| `M16-P5` | `major` | Counterfactual consistency generalizes across all tested sources. | Report source-local counterfactual evidence and name the zero-flip boundary. |

## 与当前论文主线的关系

Stage 35 不改变 M8 frozen dynamic personalized 主线，也不改变任何主结果表。它只把 M16 residual-label 分支整理成写作材料：

- Discussion：解释为什么需要 mission-aware objective redesign，以及 residual label 目前只能作为 offline probe。
- Limitations：解释为什么 Stage 31 calibration hold 阻止 auxiliary-head training 和 closed-loop integration。
- Appendix：放 Stage 28-31 residual-label diagnostics、counterfactual consistency boundary 和 claim checklist。

不建议放置在：

- Main Results：没有 closed-loop policy improvement 证据。
- KEEP comparison：没有同协议 baseline 比较。
- Experimental Protocol 的 official-style evaluation 小节：没有 `100 x 500` 运行。

## 产物

| Artifact | Path |
| --- | --- |
| Stage 35 script | `scripts/analyze_m16_mpbo_stage35_paragraph_pack.py` |
| Stage 35 test | `tests/test_analyze_m16_mpbo_stage35_paragraph_pack.py` |
| Stage 35 run directory | `runs/m16_stage35_mpbo_paragraph_table_pack/` |
| Summary | `runs/m16_stage35_mpbo_paragraph_table_pack/summary.md` |
| Paragraphs CSV | `runs/m16_stage35_mpbo_paragraph_table_pack/m16_mpbo_stage35_paragraphs.csv` |
| Tables CSV | `runs/m16_stage35_mpbo_paragraph_table_pack/m16_mpbo_stage35_tables.csv` |
| Figures CSV | `runs/m16_stage35_mpbo_paragraph_table_pack/m16_mpbo_stage35_figures.csv` |
| Claim checklist CSV | `runs/m16_stage35_mpbo_paragraph_table_pack/m16_mpbo_stage35_claim_checklist.csv` |
| Summary JSON | `runs/m16_stage35_mpbo_paragraph_table_pack/m16_mpbo_stage35_paragraph_pack_summary.json` |

## 下一步

下一步只适合做论文草稿整合、附录表格绘制、claim consistency scan，或设计新的低成本离线 gate。除非后续出现新的低成本 gate 放行，否则继续禁止 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 或 official-style evaluation。
