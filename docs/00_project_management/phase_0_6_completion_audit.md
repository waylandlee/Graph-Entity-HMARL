# 阶段 0-6 完成度审计

本审计用于确认“从阶段 0 执行到阶段 6”的当前完成状态。项目内存在两套阶段编号：

- 早期实现路线的阶段 0-6：环境、基线、Flat MARL、H-MARL、Mediator、Entity-lite、GNN/GAT。
- 当前论文级 M8 判定协议的阶段 0-6：证据边界、判定协议、必要成熟化、资格预审、main 配置、统计分析、模块删减、最终算法与论文故事线冻结。

本轮验收以 M8 阶段 0-6 为主线；早期实现阶段 0-6 作为底层实现成熟度的辅助审计。

## M8 阶段 0-6 审计结论

| 阶段 | 要求 | 当前证据 | 问题诊断与处理 | 判定 |
| --- | --- | --- | --- | --- |
| 0：冻结证据边界 | 所有 claim 都能映射到已有证据或 M8 待验证项 | `docs/04_experiments/m8_claim_evidence.md` 已列出 M7 v3、M8 targeted、compact core、paper table confirm 和 paper tables freeze；`docs/04_experiments/m8_decision_protocol.md` 已给出阶段范围 | 早期 M7 的 `unseen_seed_eval` 语义不是真正 unseen，已在 M8 用 `scenario_eval_seed_offsets={"unseen_seed_eval": 100}` 修正 | 完成 |
| 0.5：冻结判定协议 | 指标、统计、预算、删减规则在 M8 main 前固定 | `m8_decision_protocol.md` 冻结 primary/secondary metrics、hard constraints、统计规则、固定参数和模块判定规则 | 避免结果出来后继续调 `intent_tiebreak_margin`、`pref_loss_coef` 或 baseline；当前协议已固定 | 完成 |
| 1：最低必要成熟化 | RuleBaseline、公平 GAT 入口、统计/失败案例输出可进入判定 | `src/cage4_eahmarl/agents/rule_baseline.py`、`src/cage4_eahmarl/models/graph_encoders.py`、`scripts/aggregate_results.py`；`docs/03_implementation/module_specs.md` 记录 RuleBaseline 冻结、GAT 入口和 `*_statistics.csv` / `*_failure_cases.csv` 输出 | GAT 先作为资格实验入口而非主表默认模块；聚合器已支持 statistics/failure cases | 完成 |
| 2：模块资格预审 | GAT 与 targeted 小矩阵决定模块是否进入 M8 main 主表 | `m8_targeted_graph_tradeoff` 126/126 completed；`m8_tiebreak_sensitivity` 52/52 completed；`m8_shared_head_collapse` 60/60 completed；`m8_gat_qualification` 36/36 completed | GAT qualification No-Go，已从 `configs/m8_main_final.json` 主表项删除；shared-head collapse 和 tie-break 依赖已作为边界保留 | 完成 |
| 3：M8 main 配置冻结 | main 配置 dry-run/执行路径冻结，并能解释为什么不跑 855 full final | `configs/m8_main_final.json` 保留 855 条全量矩阵；`configs/m8_main_final_reduced.json` 完成 62 runs；`configs/m8_main_v2_compact_core.json` 完成 159 runs；`configs/m8_paper_table_confirm.json` 完成 48 runs | 855 条 full final 成本过高；初版 compact confirm 中 shared dynamic graph 单条 eval 约 8-9 分钟，已诊断为过重对照并删减到 compact core | 完成 |
| 4：M8 main 统计分析 | statistics、generalization gap、failure cases 足以解释主线安全、return、CI 和失败边界 | `runs/m8_main_v2_compact_core_aggregate/`：`statistics_rows=18`、`gaps=90`、`failure_rows=63`；`runs/m8_paper_table_confirm_aggregate/`：`statistics_rows=8`、`gaps=24`、`failure_rows=6`；`docs/04_experiments/m8_paper_tables.md` 汇总主表/gap/failure | Dynamic 主线在 compact core 与 paper table confirm 中均无 failure row；entity-lite 有 return 信号但 unseen/failure 边界更窄 | 完成 |
| 5：模块删减判定 | 每个模块都有核心、强消融、强基线、负对照、附录或 No-Go 角色 | `docs/04_experiments/m8_paper_tables.md` 的模块删减判定表；`docs/04_experiments/ablation_plan.md` 的 M8 删减结论；`docs/00_project_management/decision_log.md` D020-D023 | 不是简单删除弱模块：entity-lite 保留为强消融，GAT/top-k/entropy/balance/margin/hard guard 降级为附录、诊断或负面对照 | 完成 |
| 6：最终算法与论文故事线冻结 | 最终 Method、主表、图表计划和 claim-evidence 不再有“不知道是否有用”的模块 | `docs/06_writing/paper_outline.md` 已冻结章节叙事；`docs/06_writing/contribution_statement.md` 已同步贡献边界；`docs/06_writing/figures_plan.md` 已引用 `m8_paper_tables.md`；`docs/04_experiments/m8_paper_tables.md` 已冻结主表候选 | 论文可写状态已达到，但这不等于完整论文正文已经写完；后续应进入 manuscript drafting，而不是继续扩大 M8 矩阵 | 完成 |

## 当前 M8 运行证据核对

| Tag | Run status | 聚合产物 | 判定用途 |
| --- | --- | --- | --- |
| `m8_targeted_graph_tradeoff` | 126/126 completed，0 个 batch failure | `all_runs=126`、`train=9`、`eval=108`、`baseline=9`、`statistics=15`、`gaps=81`、`failure=12` | true unseen 与 graph trade-off targeted Go |
| `m8_tiebreak_sensitivity` | 52/52 completed，0 个 batch failure | `all_runs=52`、`train=4`、`eval=48`、`statistics=16`、`gaps=36`、`failure=12` | `margin=0.07` 的必要性与边界 |
| `m8_shared_head_collapse` | 60/60 completed，0 个 batch failure | `all_runs=60`、`train=6`、`eval=54`、`statistics=6`、`gaps=36`、`failure=27` | shared-head collapse 负面对照 |
| `m8_gat_qualification` | 36/36 completed，0 个 batch failure | `all_runs=36`、`train=4`、`eval=32`、`statistics=8`、`gaps=24`、`failure=16` | GAT No-Go，不进入主表 |
| `m8_main_final_reduced` | 62/62 completed，0 个 batch failure | `all_runs=62`、`train=8`、`eval=48`、`baseline=6`、`statistics=15`、`gaps=32`、`failure=24` | 855 full final 的 first-pass 筛选 |
| `m8_main_v2_compact_core` | 159/159 completed，0 个 batch failure | `all_runs=159`、`train=15`、`eval=135`、`baseline=9`、`statistics=18`、`gaps=90`、`failure=63` | 少轮核心交叉确认 |
| `m8_paper_table_confirm` | 48/48 completed，0 个 batch failure | `all_runs=48`、`train=6`、`eval=36`、`baseline=6`、`statistics=8`、`gaps=24`、`failure=6` | 论文主表候选冻结 |

## 早期实现阶段 0-6 辅助审计

| 阶段 | 要求 | 当前证据 | 判定 |
| --- | --- | --- | --- |
| 0：环境与 smoke test | reset/step、observation、action mask、action labels | `scripts/smoke_cage4.py`、`src/cage4_eahmarl/envs/cage4_factory.py`、`docs/02_cage4_interface/cage4_interface_notes.md`、`tests/test_cage4_factory.py` | 完成 |
| 1：规则基线 | RandomMasked、Sleep/Monitor、RuleBaseline、日志指标 | `src/cage4_eahmarl/agents/random_masked.py`、`src/cage4_eahmarl/agents/rule_baseline.py`、`src/cage4_eahmarl/training/logger.py`、`tests/test_rule_baseline.py`、`tests/test_run_logger.py` | 完成 |
| 2：Flat MARL | IPPO/MAPPO、action mask、训练评估流程 | `src/cage4_eahmarl/models/flat_policy.py`、`src/cage4_eahmarl/training/ppo.py`、`scripts/train.py`、`scripts/evaluate.py`、M7/M8 flat baselines | 完成 |
| 3：H-MARL MVP | intent policy、低层 action policy、Flat vs H-MARL 对比 | `src/cage4_eahmarl/models/hierarchical_policy.py`、`tests/test_models.py`、M7/M8 H-MARL 对照 | 完成 |
| 4：Conflict Mediator MVP | 规则 mediator、conflict log、消融 | `src/cage4_eahmarl/mediators/rule_mediator.py`、`src/cage4_eahmarl/mediators/scoring_mediator.py`、`tests/test_rule_mediator.py`、`tests/test_scoring_mediator.py` | 完成 |
| 5：Entity-lite Interface | observation 重组、实体映射、结构化 action adapter | `src/cage4_eahmarl/envs/entity_interface.py`、`src/cage4_eahmarl/envs/action_catalog.py`、`tests/test_entity_interface.py`、`tests/test_action_catalog.py` | 完成 |
| 6：GNN/GAT Encoder | subnet-level GNN/GAT、拓扑扰动泛化入口 | `src/cage4_eahmarl/envs/graph_builder.py`、`src/cage4_eahmarl/models/graph_encoders.py`、`tests/test_graph_builder.py`、`tests/test_models.py`、`m8_gat_qualification` | 完成；GAT 算法效果 No-Go，但工程入口成熟 |

## 最终状态

- M8 阶段 0-6 已执行完毕，并且中途暴露的问题均已诊断并处理：true unseen 语义修正、GAT No-Go 降级、855 full final 成本过高改为 reduced/compact/confirm、shared dynamic graph 过重对照删减、entity-lite 保留为强消融。
- 当前最终算法主线是 Graph-HMARL dynamic personalized + `history_soft` preference loss + deterministic `responsibility` tie-break (`margin=0.07`) + 图约束 action mediation。
- 当前论文主表候选与模块删减入口为 `docs/04_experiments/m8_paper_tables.md`。
- 当前仍不应宣称：855 条 full final 已完成、dynamic 全面优于 entity-lite、GAT/top-k/entropy/balance/margin 是核心贡献。
- 后续如果进入论文写作，应从 manuscript drafting 开始；如果进入额外实验，只补 `dynamic/entity-lite/sleep/rule` 的同口径小规模确认，不恢复全量 855 矩阵。
