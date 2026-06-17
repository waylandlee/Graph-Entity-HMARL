# M16 Manuscript Insertion Bundle

本文档冻结 M16 Stage 38 的 manuscript insertion bundle 和 placement audit。它基于 Stage 37 的 insertion plan，只服务 full manuscript claim audit 和 section-level draft integration consistency check。

## 结论

| Gate | Value |
| --- | --- |
| Stage 38 insertion bundle gate | `pass_to_full_manuscript_claim_audit_only` |
| Manuscript use gate | `full_manuscript_claim_audit_only` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |
| Large evaluation gate | `hold` |

核心数据：

| Metric | Value |
| --- | ---: |
| Section bundle rows | 3 |
| Placement audit rows | 8 |
| Placement violations | 0 |

## Section Bundles

| Bundle | Section | Items | Required Boundary | Blocked From |
| --- | --- | --- | --- | --- |
| `B-DISC-M16` | Discussion | `P-DISC-OBJ-01`; `P-DISC-FW-01` | This material is offline method-boundary evidence, not a closed-loop performance result. | Main Results; KEEP comparison; official-style evaluation protocol |
| `B-LIM-M16` | Limitations | `P-LIM-CAL-01` | The calibration hold prevents treating the residual label as a deployable predictor. | Main Results; KEEP comparison; official-style evaluation protocol |
| `B-APP-M16` | Appendix | `P-APP-SUP-01`; `P-APP-CF-01`; `T-APP-M16-01`; `T-LIM-M16-02`; `F-DISC-M16-01` | All values are offline/manuscript evidence and do not replace official-style evaluation. | Main Results performance table; KEEP comparison table; leaderboard result figure |

## Placement Audit

| Item | Target | Type | Status |
| --- | --- | --- | --- |
| `INS-P-DISC-OBJ-01` | Discussion: Mission-aware objective boundary | paragraph | `pass` |
| `INS-P-LIM-CAL-01` | Limitations | paragraph | `pass` |
| `INS-P-APP-SUP-01` | Appendix: M16 residual-label diagnostics | paragraph | `pass` |
| `INS-P-APP-CF-01` | Appendix: M16 residual-label diagnostics | paragraph | `pass` |
| `INS-P-DISC-FW-01` | Discussion / Future Work | paragraph | `pass` |
| `INS-T-APP-M16-01` | Appendix: M16 residual-label diagnostics | table | `pass` |
| `INS-T-LIM-M16-02` | Limitations or Appendix | table | `pass` |
| `INS-F-DISC-M16-01` | Discussion or Appendix | figure | `pass` |

## 使用方式

可以继续推进：

- 对完整论文草稿做 claim audit。
- 检查 Discussion、Limitations 和 Appendix 的 M16 residual-label 插入是否与主性能结果分离。
- 在附录中保留 Stage 28-36 residual-label diagnostics 和 guardrail table。

仍然不能推进：

- 把 M16 residual-label 表格放进 Main Results。
- 把 M16 residual-label 指标用于 KEEP comparison。
- 把 Stage 28-38 写成 official-style `100 x 500` evaluation result。
- runtime integration、trigger-head training、PPO/MAPPO 或大规模评估。

## 产物

| Artifact | Path |
| --- | --- |
| Stage 38 script | `scripts/analyze_m16_mpbo_stage38_manuscript_insertion_bundle.py` |
| Stage 38 test | `tests/test_analyze_m16_mpbo_stage38_manuscript_insertion_bundle.py` |
| Stage 38 run directory | `runs/m16_stage38_mpbo_manuscript_insertion_bundle/` |
| Summary | `runs/m16_stage38_mpbo_manuscript_insertion_bundle/summary.md` |
| Section bundles CSV | `runs/m16_stage38_mpbo_manuscript_insertion_bundle/m16_mpbo_stage38_section_bundles.csv` |
| Placement audit CSV | `runs/m16_stage38_mpbo_manuscript_insertion_bundle/m16_mpbo_stage38_placement_audit.csv` |
| Summary JSON | `runs/m16_stage38_mpbo_manuscript_insertion_bundle/m16_mpbo_stage38_insertion_bundle_summary.json` |

## 下一步

下一步只适合做 full manuscript claim audit、section-level draft integration consistency check，或设计新的低成本离线 gate。除非后续出现新的低成本 gate 放行，否则继续禁止 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 或 official-style evaluation。
