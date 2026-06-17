# M16 Claim Consistency Scan

本文档冻结 M16 Stage 36 的论文 claim consistency scan。它基于 Stage 35 的 claim checklist，扫描当前写作文档中是否存在未限定的 M16 residual-label 越界 claim。

## 结论

| Gate | Value |
| --- | --- |
| Stage 36 claim scan gate | `pass_to_manuscript_draft_integration_only` |
| Manuscript use gate | `draft_integration_only` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |
| Large evaluation gate | `hold` |

核心数据：

| Metric | Value |
| --- | ---: |
| Documents scanned | 6 |
| Phrase hits | 12 |
| Blocker violations | 0 |
| Major violations | 0 |
| Guarded references | 12 |

## 扫描范围

| Document | Status | Guarded References |
| --- | --- | ---: |
| `docs/06_writing/m16_claim_evidence_pack.md` | `pass_no_unqualified_risky_claims` | 4 |
| `docs/06_writing/m16_manuscript_section_pack.md` | `pass_no_unqualified_risky_claims` | 4 |
| `docs/06_writing/m16_paragraph_table_pack.md` | `pass_no_unqualified_risky_claims` | 4 |
| `docs/06_writing/contribution_statement.md` | `pass_no_unqualified_risky_claims` | 0 |
| `docs/06_writing/paper_outline.md` | `pass_no_unqualified_risky_claims` | 0 |
| `docs/06_writing/figures_plan.md` | `pass_no_unqualified_risky_claims` | 0 |

## 解释

Stage 36 的 12 个 phrase hits 全部来自 Prohibited Claims、Writing Guardrails 或 Claim Checklist 表格，因此属于受控引用，而不是论文正文中的未限定 claim。当前没有发现以下越界写法：

- M16 residual labels improve closed-loop CAGE4 reward.
- The residual label can be used as a calibrated predictor.
- Stage 28-32 evidence replaces official-style `100 x 500` evaluation.
- M16 residual labels outperform KEEP or any leaderboard baseline.
- Counterfactual consistency generalizes across all tested sources.

## 与论文主线的关系

Stage 36 不改变 M8 frozen dynamic personalized 主线，也不改变任何主结果表。它只证明当前 M16 residual-label 写作材料的 claim 边界一致。

可以继续推进：

- 把 Stage 35 段落整合进 Discussion / Limitations / Appendix 草稿。
- 把 Stage 35 表格规格绘制成附录表。
- 把 evidence-gate flow 画成审计流程图。

仍然不能推进：

- Main Results 中声明 M16 residual-label 性能提升。
- KEEP comparison 中使用 M16 residual-label 指标。
- official-style evaluation protocol 中把 Stage 28-36 当作 `100 x 500` 结果。
- runtime integration、trigger-head training、PPO/MAPPO 或大规模评估。

## 产物

| Artifact | Path |
| --- | --- |
| Stage 36 script | `scripts/analyze_m16_mpbo_stage36_claim_consistency_scan.py` |
| Stage 36 test | `tests/test_analyze_m16_mpbo_stage36_claim_consistency_scan.py` |
| Stage 36 run directory | `runs/m16_stage36_mpbo_claim_consistency_scan/` |
| Summary | `runs/m16_stage36_mpbo_claim_consistency_scan/summary.md` |
| Document scan CSV | `runs/m16_stage36_mpbo_claim_consistency_scan/m16_mpbo_stage36_document_scan.csv` |
| Phrase hits CSV | `runs/m16_stage36_mpbo_claim_consistency_scan/m16_mpbo_stage36_phrase_hits.csv` |
| Summary JSON | `runs/m16_stage36_mpbo_claim_consistency_scan/m16_mpbo_stage36_claim_scan_summary.json` |

## 下一步

下一步只适合做论文草稿整合、附录表格/图示绘制、完整 manuscript claim audit，或设计新的低成本离线 gate。除非后续出现新的低成本 gate 放行，否则继续禁止 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 或 official-style evaluation。
