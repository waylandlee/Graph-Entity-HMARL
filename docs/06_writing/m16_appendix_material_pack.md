# M16 Appendix Material Pack

本文档冻结 M16 Stage 37 的附录表格草稿、图示 checklist 和 manuscript insertion plan。它基于 Stage 35/36 的写作材料和 claim consistency scan，只服务 Discussion、Limitations 和 Appendix。

## 结论

| Gate | Value |
| --- | --- |
| Stage 37 appendix pack gate | `pass_to_appendix_material_integration_only` |
| Manuscript use gate | `appendix_material_only` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |
| Large evaluation gate | `hold` |

核心数据：

| Metric | Value |
| --- | ---: |
| Table draft rows | 2 |
| Figure checklist rows | 1 |
| Insertion plan rows | 8 |

## 附录表格草稿

### `T-APP-M16-01` Offline Residual-Label Diagnostics

| Stage | Diagnostic object | Key metric | Gate | Manuscript use |
| --- | --- | --- | --- | --- |
| Stage 28 | Reward-neutral residual audit | dataset rows `1075`; positive/negative `385/690`; reward contrast `0.0000`; best pre-action F1+ `0.4759` | pass to tiny counterfactual consistency | offline diagnostic evidence only |
| Stage 29 | Tiny paired counterfactual audit | pooled residual flips `45`; positive/negative flips `40/5`; direction consistency `1.0000` | pass to residual label specification | source-local boundary evidence |
| Stage 30 | Frozen residual label specification | label dataset `1075` rows; positive/negative `385/690` | pass to residual label dataset freeze | offline label definition |
| Stage 31 | Calibration preflight | mean AUROC/Brier/ECE `0.5973/0.2369/0.1396` | hold calibration not reliable | negative calibration boundary |
| Stage 32-36 | Manuscript evidence and claim boundary | no blocker/major unqualified claim violations in Stage 36 scan | pass to draft integration only | discussion, limitations, appendix only |

边界：必须排除 closed-loop reward gain、KEEP comparison、official-style `100 x 500` claim。

### `T-LIM-M16-02` Writing Guardrails

| Risk boundary | Blocking evidence | Safe manuscript use |
| --- | --- | --- |
| Closed-loop reward improvement | no closed-loop policy evaluation in Stage 28-36 | use as offline objective-design evidence only |
| Calibrated runtime predictor | Stage 31 calibration gate is hold | report as negative calibration boundary |
| Official-style `100 x 500` replacement | Stage 28-36 use existing/offline evidence only | keep out of official-style protocol results |
| KEEP or leaderboard comparison | no comparable external baseline metric in this branch | compare KEEP only with approved closed-loop outputs |
| Cross-source counterfactual generalization | Stage 29 evidence is source-local; Stage 14 sources have zero flips | name the source-local boundary |

边界：不得把该表提升到 Main Results 或 baseline comparison。

## 图示 Checklist

`F-DISC-M16-01` 应画成 evidence-gate flow diagram，至少包含：

- Stage 28 reward-neutral residual audit。
- Stage 29 tiny paired counterfactual audit。
- Stage 30 frozen label specification。
- Stage 31 calibration hold。
- Stage 32-36 manuscript-only gates。

不得展示：

- policy reward improvement。
- KEEP comparison。
- official leaderboard result。
- runtime auxiliary head。

## 插入计划

| Source | Target Section | Type | Blocked From |
| --- | --- | --- | --- |
| `P-DISC-OBJ-01` | Discussion: Mission-aware objective boundary | paragraph | Main Results; KEEP comparison; official-style evaluation protocol |
| `P-LIM-CAL-01` | Limitations | paragraph | Main Results; KEEP comparison; official-style evaluation protocol |
| `P-APP-SUP-01` | Appendix: M16 residual-label diagnostics | paragraph | Main Results; KEEP comparison; official-style evaluation protocol |
| `P-APP-CF-01` | Appendix: M16 residual-label diagnostics | paragraph | Main Results; KEEP comparison; official-style evaluation protocol |
| `P-DISC-FW-01` | Discussion / Future Work | paragraph | Main Results; KEEP comparison; official-style evaluation protocol |
| `T-APP-M16-01` | Appendix: M16 residual-label diagnostics | table | Main Results performance table; KEEP comparison table |
| `T-LIM-M16-02` | Limitations or Appendix | table | Main Results performance table; KEEP comparison table |
| `F-DISC-M16-01` | Discussion or Appendix | figure | architecture-as-performance figure; leaderboard result figure |

## 产物

| Artifact | Path |
| --- | --- |
| Stage 37 script | `scripts/analyze_m16_mpbo_stage37_appendix_material_pack.py` |
| Stage 37 test | `tests/test_analyze_m16_mpbo_stage37_appendix_material_pack.py` |
| Stage 37 run directory | `runs/m16_stage37_mpbo_appendix_material_pack/` |
| Summary | `runs/m16_stage37_mpbo_appendix_material_pack/summary.md` |
| Appendix table drafts CSV | `runs/m16_stage37_mpbo_appendix_material_pack/m16_mpbo_stage37_appendix_table_drafts.csv` |
| Figure checklist CSV | `runs/m16_stage37_mpbo_appendix_material_pack/m16_mpbo_stage37_figure_checklist.csv` |
| Insertion plan CSV | `runs/m16_stage37_mpbo_appendix_material_pack/m16_mpbo_stage37_insertion_plan.csv` |
| Summary JSON | `runs/m16_stage37_mpbo_appendix_material_pack/m16_mpbo_stage37_appendix_pack_summary.json` |

## 下一步

下一步只适合做完整 manuscript claim audit、附录图表排版检查，或设计新的低成本离线 gate。除非后续出现新的低成本 gate 放行，否则继续禁止 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 或 official-style evaluation。
