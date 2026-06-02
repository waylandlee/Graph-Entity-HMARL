# M8 Claim-Evidence 表

本文件冻结 M8 前的结论边界：哪些结论已经由完整 M7 v3 支持，哪些必须在 M8 继续验证，哪些当前不得宣称。

## 当前证据来源

| 证据源 | 位置 | 用途 |
| --- | --- | --- |
| 完整 M7 v3 聚合 | `runs/m7_full_ready_v3_aggregate/` | M7 v3 Go、主线 safety/intent/return 与消融边界 |
| M7 v3 结果总结 | `docs/04_experiments/results_summary.md` | 当前可用结论和失败边界 |
| M7 v3 协议记录 | `docs/04_experiments/experiment_protocol.md` | 场景语义、运行命令、门控 |
| M8 targeted configs | `configs/m8_targeted_graph_tradeoff.json`、`configs/m8_tiebreak_sensitivity.json`、`configs/m8_shared_head_collapse.json` | M8 小矩阵入口 |
| M8 compact core 聚合 | `runs/m8_main_v2_compact_core_aggregate/` | 少轮核心主线/对照判定与模块删减 |
| M8 paper table confirm 聚合 | `runs/m8_paper_table_confirm_aggregate/` | 论文主表候选确认：dynamic/entity-lite/sleep/rule |
| M8 paper tables freeze | `docs/04_experiments/m8_paper_tables.md` | 主表、泛化 gap、failure-case 与模块删减表的写作冻结入口 |

## 已由 M7 v3 支持的结论

| Claim | 支持证据 | 边界 |
| --- | --- | --- |
| 完整 M7 v3 实验工程链路已成熟到可复现实验级别 | `rows=360`、`eval_rows=324`、`train_rows=27`、`baseline_rows=9`、`gaps=243`；所有 run status completed；checkpoint load success 最小值 1.0 | 这是工程和 M7 级证据，不是最终论文级统计充分性 |
| Graph-HMARL personalized preference-loss 系列整体优于 sleep/rule/random baselines | entity_lite/static/dynamic mean return 分别为约 `-421.681/-451.375/-459.361`，优于 rule `-559.833` 与 sleep `-637.333` | 该结论是系列层面，不等于 dynamic 单独最高 return |
| Graph-HMARL personalized dynamic 是当前稳健主线 | dynamic 主线 invalid action、mission critical block、mediator intervention 均为 `0.0`；seed 703 四场景 intent entropy 为 `1.3435/1.3435/1.3461/1.3326` | dynamic return 低于 entity_lite，不能写成全面最优 |
| personalized heads 对 shared-head collapse 有明确改善 | shared dynamic mean return 约 `-555.944`、intent entropy 约 `0.3299`、critical block 约 `0.0611`；personalized dynamic 通过 safety/intent 门控 | shared head 应作为负面对照，不是主线候选 |
| `responsibility` tie-break 修复了 seed 703 低 margin argmax 固定问题 | tie-break confirm 与完整 M7 v3 中 seed 703 entropy 均高于 1.2，且 safety 不退化 | 该机制是 evaluation-time deterministic selection，不是训练期学习机制 |

## 已由 M8 targeted 支持的结论

| Claim | 支持证据 | 边界 |
| --- | --- | --- |
| true unseen seed 泛化协议在当前门控下为 Go（主线 dynamic/static） | `runs/m8_targeted_graph_tradeoff_aggregate/`：dynamic/static 在 `unseen_seed_eval` 的 critical block/invalid/mediator 均为 0.0，intent entropy 最小值分别为约 1.3568/1.3122（均 >1.2）；entity_lite safety 也为 0.0，但 train seed 703 在 unseen 下 `mean_intent_entropy≈1.139`，延续了 entity_lite 的 seed703 弱点；return 未相对 default 系统性崩塌 | 这是 targeted 小矩阵与当前 episode budget 下的结论，不代表论文级统计充分性 |
| graph-mode trade-off 更清晰：entity_lite return 最好，dynamic 稳健但 return 略低，static 在 unseen return 更高但 default 不占优 | `runs/m8_targeted_graph_tradeoff_aggregate/m8_targeted_graph_tradeoff_results.csv`：entity_lite default mean return 约 `-416.611`，dynamic 约 `-464.167`，static 约 `-466.611`；static unseen mean return 约 `-376.722` | 当前没有覆盖更大训练/评估规模与拓扑变化/红方变化的 main，不能外推为最终主线胜出 |
| tie-break 对 seed 703 intent 稳定性是必要但可控的 evaluation-time 修复 | `runs/m8_tiebreak_sensitivity_aggregate/`：argmax mean intent entropy 约 `1.02`（低于 1.2）；margin `0.03/0.07/0.12` 均提升到高于 1.31，tiebreak rate 约 0.2，return 不崩塌 | 依赖仍是 evaluation-time deterministic selection，不等同训练期学到可切换 intent |
| shared-head collapse 在 true unseen 语义下仍稳定复现 | `runs/m8_shared_head_collapse_aggregate/`：shared dynamic mean intent entropy 约 `0.33` 且 critical block 约 `0.061`；personalized dynamic 维持 safety=0 且 intent entropy 高于 1.45 | shared 仅作为负对照，不是主线候选 |

## 已由 M8 compact/confirm 支持的结论

| Claim | 支持证据 | 边界 |
| --- | --- | --- |
| M8 不需要恢复 855 条 full final 来判定明显弱模块 | `m8_main_v2_compact_core` 159 runs completed；flat MAPPO、flat H-MARL shared、entity-lite H-MARL personalized 均明显弱于 Graph-HMARL 图候选；GAT 已在 qualification No-Go | 这是成本受控的少轮判定，不是 full final 的完整替代 |
| Graph-HMARL dynamic personalized 可冻结为当前论文主线候选 | compact core：overall eval mean return `-187.704`，critical/mediator `0.0`，无 failure row；paper table confirm：overall `-153.833`，default/mission/unseen `-142.167/-152.333/-167.000`，critical/mediator `0.0`，无 failure row | dynamic 不是每个单场景最高 return；仍需在论文中报告 sleep 强基线边界 |
| Graph-HMARL entity-lite personalized 应作为强消融，而不是最终主线 | compact core：default return 最好 `-164.111`，但 unseen 降到 `-234.667`；paper table confirm：overall `-167.944`，unseen `-208.000`，6 行 failure cases | entity-lite 有高 return/轻量结构价值，不能删成无效模块；但 true unseen/failure 边界更窄 |
| sleep/rule 是必须保留的强基线 | compact core sleep/rule 为 `-210.417/-273.958`；paper table confirm sleep/rule 同为 `-210.417/-273.958` | 短预算下 sleep 偏强，不能只用相对 random 的提升讲成功 |

## 论文写作前整理状态

以下两项已整理到 `docs/04_experiments/m8_paper_tables.md`，并同步到 `docs/06_writing/paper_outline.md`。后续论文写作应引用该冻结入口，而不是重新解释 855 条 full final。

| Claim | 当前状态 | 整理入口 | 写作标准 |
| --- | --- | --- | --- |
| 论文主表排序与显著性边界 | 已冻结为少轮主表候选 | `m8_paper_tables.md` 表 1-3 | 报告 mean/std/CI、paired gap、failure cases，并明确“少轮主表候选确认”的边界 |
| 模块删减叙事 | 已按核心/强消融/强基线/负对照/附录 No-Go 分类 | `m8_paper_tables.md` 模块删减表 | 每个模块都有保留、删减或降级理由 |

## 当前不得宣称

| 禁止宣称 | 原因 | 可替代表述 |
| --- | --- | --- |
| dynamic graph 全面优于 entity_lite | M7 v3 entity_lite 平均 return 更好 | dynamic 是当前稳健主线，entity_lite 是高 return graph-mode 消融 |
| M7 v3 已证明真实未见随机种子泛化（论文级） | M7 v3 `unseen_seed_eval` 实际不改变 eval seed；M8 compact/confirm 虽已使用 true unseen offset，但仍是成本受控少轮证据 | M8 targeted、compact core 与 paper table confirm 已在当前门控下验证 true unseen seed 协议与指标稳定；论文中应按少轮证据边界表述 |
| 每个 agent 都学到丰富 intent 切换 | per-agent top1 share/collapse count 仍提示多个 agent 内部行为固定 | 当前证据支持跨 agent responsibility 分工更清晰 |
| top-k mediator 已是核心性能贡献 | M7 pilot 中 top-k replacement rate 低或为 0 | top-k mediator 是诊断和 safety backstop，不是当前主贡献 |
| M7 v3 是最终论文级结论 | M7 v3 后已有 M8 targeted、compact core 和 paper table confirm 更新；最终主线冻结依据不再只来自 M7 v3 | M7 v3 是进入 M8 的 Go 证据；最终主表候选依据应使用 M8 compact/confirm |

## M8 Go/No-Go 门控

| 门控 | Go | No-Go |
| --- | --- | --- |
| True unseen | safety 维持 0 或接近 0，intent entropy 过门控，return 未相对 default 崩塌 | unseen 下 critical block 复现、return 大幅下降或 intent collapse |
| Graph trade-off | dynamic/entity_lite 的角色可被清楚解释 | 两者优势互相矛盾且无法解释 |
| Tie-break 依赖 | margin sweep 显示 `0.07` 是稳健修复 | 关闭 tie-break 后主线完全失效，或大 margin 才能维持指标但损害 return |
| Shared-head collapse | shared 与 personalized 差异跨场景稳定 | shared 在 true unseen 下反而不弱，说明原机制解释不足 |
| 论文证据 | 每个 claim 都有对应表/图/失败边界 | 只有排行榜，没有机制解释或反例处理 |
