# M16 Full Manuscript Claim Audit

本文档冻结 M16 Stage 39 的 full-manuscript claim and placement audit。它基于 Stage 38 的 manuscript insertion bundle，只服务 section-level draft integration consistency check 和附录/图表排版核查。

## 结论

| Gate | Value |
| --- | --- |
| Stage 39 claim audit gate | `pass_to_section_level_draft_integration_check_only` |
| Manuscript use gate | `section_level_draft_integration_check_only` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |
| Large evaluation gate | `hold` |

核心数据：

| Metric | Value |
| --- | ---: |
| Documents scanned | 11 |
| Risky placement/claim hits | 51 |
| Blocker violations | 0 |
| Major violations | 0 |
| Guarded references | 51 |
| Stage 38 placement violations | 0 |

## 扫描范围

Stage 39 扫描 `docs/06_writing/*.md` 下的 11 个写作文档，包括 contribution statement、paper outline、figures plan、proposal materials，以及 M16 Stage 33-38 的各类 claim、section、paragraph、appendix 和 insertion bundle 文档。

所有文档的 `blocker_violations` 和 `major_violations` 均为 `0`。风险命中主要来自以下受控上下文：

- Prohibited Claims / Claim Checklist。
- Writing Guardrails。
- Blocked From / Must Exclude 表格。
- “仍然不能推进”或“下一步”边界说明。
- Section Bundles 和 Placement Audit。

## 审计校准

Stage 39 初版关键词扫描曾报告 `11` 个 blocker 和 `1` 个 major violation。复核后发现这些命中主要是安全表格和边界说明本身，例如 `Blocked From: Main Results; KEEP comparison`、`Must Exclude: official-style claim`，以及英文 `filtering` 被子串规则误匹配为 `training`。

最终脚本改为：

- 对 Markdown 行使用前文上下文窗口。
- 把 `Blocked From`、`Must Exclude`、guardrail、prohibited、next-step boundary 识别为受控引用。
- 对英文风险词使用词边界，避免 `filtering` 误触发 `training`。

因此最终结论是：当前写作文档的风险短语存在，但均被明确放在限制、禁止或边界上下文中，不构成未限定的论文 claim。

## 可以推进

- 对 Discussion、Limitations 和 Appendix 做 section-level draft integration consistency check。
- 检查 M16 residual-label 插入项是否仍然与主性能结果、KEEP 对比和 official-style protocol 分离。
- 将附录表格和 evidence-gate flow 图做排版核查。

## 仍然不能推进

- 把 M16 residual-label 指标写入 Main Results。
- 把 M16 residual-label 指标用于 KEEP comparison。
- 把 Stage 28-39 写成 official-style `100 x 500` evaluation result。
- runtime integration、trigger-head training、PPO/MAPPO 或大规模评估。

## 产物

| Artifact | Path |
| --- | --- |
| Stage 39 script | `scripts/analyze_m16_mpbo_stage39_full_manuscript_claim_audit.py` |
| Stage 39 test | `tests/test_analyze_m16_mpbo_stage39_full_manuscript_claim_audit.py` |
| Stage 39 run directory | `runs/m16_stage39_mpbo_full_manuscript_claim_audit/` |
| Summary | `runs/m16_stage39_mpbo_full_manuscript_claim_audit/summary.md` |
| Document claim audit CSV | `runs/m16_stage39_mpbo_full_manuscript_claim_audit/m16_mpbo_stage39_document_claim_audit.csv` |
| Risky placement hits CSV | `runs/m16_stage39_mpbo_full_manuscript_claim_audit/m16_mpbo_stage39_risky_placement_hits.csv` |
| Summary JSON | `runs/m16_stage39_mpbo_full_manuscript_claim_audit/m16_mpbo_stage39_claim_audit_summary.json` |

## 下一步

下一步只适合做 section-level draft integration consistency check、附录/图表排版核查，或设计新的低成本离线 gate。除非后续出现新的低成本 gate 放行，否则继续禁止 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 或 official-style evaluation。
