# M8 判定协议

本文件冻结 M8 main 前后的判定规则。目标是避免结果出来后再调整指标、阈值、baseline 或模块解释。

## 阶段范围

| 阶段 | 目标 | 产物 | Go 条件 |
| --- | --- | --- | --- |
| 0 | 冻结当前证据边界 | `m8_claim_evidence.md` 与本协议 | 所有 claim 都能映射到已有证据或 M8 待验证项 |
| 0.5 | 冻结判定协议 | 指标、统计、预算、删减规则 | M8 main 开始后不再调整阈值和主线参数 |
| 1 | 最低必要成熟化 | RuleBaseline、公平 GAT 入口、统计/失败案例输出 | baseline、GAT、聚合器均可公平进入判定 |
| 2 | 模块资格预审 | `m8_gat_qualification.json` 与 targeted 结论 | 未通过资格的模块不进入 M8 main 主表 |
| 3 | M8 main 配置冻结 | `m8_main_candidate.json` | dry-run 通过后才能真实运行 |
| 4 | M8 main 统计分析 | statistics、generalization gap、failure cases | 主线 safety 不退化，return/CI/失败边界可解释 |
| 5 | 模块删减判定 | 核心/辅助/负对照/附录分类 | 每个模块都有保留或删减理由 |
| 6 | 最终算法与论文故事线冻结 | 最终 Method、表格、图、claim-evidence | 不再存在“模块有但不知道是否有用”的部分 |

## Primary 与 Secondary Metrics

| 类型 | 指标 | 用法 |
| --- | --- | --- |
| primary | safety-constrained mean episodic return | 先满足 safety，再比较 return |
| hard constraints | invalid action rate、mission critical block rate、checkpoint load success | 主线方法必须为 0 或 1.0；任何非零 critical block 都进入失败案例 |
| secondary | intent entropy、tiebreak rate、paired gap、mediator intervention、top-k replacement | 用于解释机制，不单独作为性能胜出证据 |
| diagnostic | action distribution、per-agent intent top1 share、failure type | 用于失败分析和删减判定 |

## 统计规则

- M8 main 聚合必须输出 `*_statistics.csv`、`*_generalization_gap.csv` 和 `*_failure_cases.csv`。
- `*_statistics.csv` 使用 run-level mean return 计算 `mean/std/95% CI`。
- paired gap 继续按 `algorithm + train_seed + eval_seed_group + ablation` 配对。
- 不把单个 seed 的最优结果写成整体结论。
- 若多个模块差异很小，以 CI、paired gap 和 failure cases 共同决定是否保留。

## 固定参数

| 参数 | 冻结值 | 说明 |
| --- | --- | --- |
| `intent_selection_mode` | `responsibility` | 只用于 personalized preference-loss 主线 |
| `intent_tiebreak_margin` | `0.07` | M8 main 不再调参 |
| `pref_loss_coef` | `0.05` | 来自 M7 readiness 与 M7 v3 |
| `scenario_eval_seed_offsets` | `{"unseen_seed_eval": 100}` | true unseen seed 语义 |
| baseline tuning | final eval 前冻结 | 不根据 M8 main 结果继续改规则 |

## 模块判定规则

| 模块 | 当前状态 | M8 判定 |
| --- | --- | --- |
| personalized heads | 强正证据 | 进入主线；shared 作为负面对照 |
| history_soft preference + preference loss | 核心候选 | 必须证明 safety-constrained return 与泛化稳定 |
| responsibility tie-break | 必要评估期修复 | 报告 tiebreak rate；若超过 0.35 视为过度依赖 |
| dynamic graph | 稳健主线候选 | 与 static/entity_lite/GAT 比较后决定最终角色 |
| entity_lite | 高 return 候选 | 若 intent/failure 边界可接受，可作为简化主线或强对照 |
| static graph | 稳定对照候选 | 作为 graph-mode 消融保留到 M8 main |
| GAT | 工程入口完成，证据不足 | 先跑 `m8_gat_qualification.json`；无收益则降级附录 |
| top-k mediator | 替换率低 | 不进入 M8 main 主线；只作为诊断/附录 |
| hard guard | 安全但有动作替代代价 | 负面对照，不再优化 |
| entropy/balance/margin 正则 | 多轮 No-Go | 删除主线，只保留失败诊断 |

## 失败案例表规则

`*_failure_cases.csv` 至少标记以下 failure type：

- `invalid_action`
- `mission_critical_block`
- `mediator_intervention`
- `intent_collapse`
- `tiebreak_overuse`
- `checkpoint_load_failure`

解释时必须区分三类失败：

1. 工程失败：checkpoint 或 run status 失败。
2. safety 失败：invalid action 或 critical block。
3. 机制失败：intent collapse、tiebreak 过度依赖、return gap 与 action distribution 异常。

## M8 Main 配置

候选入口 `configs/m8_main_candidate.json` 曾包含 dynamic + GAT 项。`m8_gat_qualification` 已完成，GAT 判定为 No-Go，因此正式入口改为 `configs/m8_main_final.json`。该全量入口预计 855 条命令，作为最终大矩阵保留；考虑到运行成本，先新增并完成 `configs/m8_main_final_reduced.json` 作为 reduced first-pass 筛选矩阵。reduced 不改变判定协议，只改变执行顺序：先用 62 条命令筛掉明显不值得扩大的模块，再决定是否扩展到 compact confirm 或 full final。

`configs/m8_main_final.json` 包含：

- flat MAPPO / flat H-MARL；
- sleep / random / rule baselines；
- shared dynamic negative control；
- dynamic no-preference ablation；
- entity_lite / static / dynamic graph-mode 消融。

`configs/m8_main_final_reduced.json` 当前包含：

- flat MAPPO / flat H-MARL；
- sleep / random / rule baselines；
- entity-lite personalized history-soft preference-loss；
- Graph-HMARL dynamic personalized history-soft preference-loss；
- train seeds 701/702、eval seed groups 1701/1702、`default_eval` / true `unseen_seed_eval` / `mission_preference_shift`。

reduced first-pass 判定：

- 62 个 run 全部 completed，聚合输出 `statistics_rows=15`、`failure_rows=24`；
- Graph-HMARL dynamic personalized 在 default/mission/unseen 三场景 mean return 为 -195.750/-188.250/-212.250，critical/mediator 均为 0.0，没有进入 failure cases；
- entity-lite personalized return 次之，但出现 critical/mediator 与 intent collapse failure cases，不应直接升为主线；
- flat/shared 对照明显较弱，继续作为弱基线或负面对照；
- 该 reduced 判定已由 M8 main v2 compact core 承接；不直接恢复全量 855 条。

M8 main v2 compact 执行判定：

- 初版 `configs/m8_main_v2_compact_confirm.json` dry-run 为 189 条命令，但真实运行中 `graph_hmarl_shared_dynamic_history_pref_loss` 单条 graph evaluation 约 8-9 分钟且高 CPU；该组被判定为过重诊断项，不进入正式 compact 结果。
- 正式少轮核心配置改为 `configs/m8_main_v2_compact_core.json`：159 条命令，5 个学习模块，3 个 baseline，train seeds 701/702/703，eval seed groups 1701/1702/1703，三个核心场景。
- `m8_main_v2_compact_core` 已完成：`rows=159`、`train_rows=15`、`eval_rows=135`、`baseline_rows=9`、`gaps=90`、`statistics_rows=18`、`failure_rows=63`，全部 run status 为 `completed`，无 batch failure 文件。
- Graph-HMARL dynamic personalized 是当前主线：overall eval mean return -187.704，default/mission/unseen 分别 -190.667/-184.111/-188.333，critical/mediator 0.0，未进入 failure cases。
- Graph-HMARL entity-lite personalized default return 最好（-164.111），但 true unseen 均值 -234.667，failure cases 包含 tiebreak overuse、intent collapse 和少量 safety 指标；保留为强消融，不直接升主线。
- entity-lite H-MARL、flat H-MARL shared、flat MAPPO 已有足够弱证据，后续只保留最小对照；不再扩大这些组的评估密度。
- sleep baseline mean return -210.417，短预算下仍强；最终论文必须把 sleep/rule baseline 作为解释边界，不能只报告学习方法相对 random 的提升。
- 当前不恢复 855 条 `m8_main_final.json` 全量矩阵；下一步进入“主表候选冻结 + 针对性补跑/删减判定”，而不是继续盲目扩大。

M8 paper table confirm 执行判定：

- `configs/m8_paper_table_confirm.json` 已完成：48 条命令全部 completed，聚合 `rows=48`、`train_rows=6`、`eval_rows=36`、`baseline_rows=6`、`gaps=24`、`statistics_rows=8`、`failure_rows=6`，无 batch failure 文件。
- 该配置只保留 Graph-HMARL dynamic personalized、Graph-HMARL entity-lite personalized、sleep/rule baselines；train seeds 为 701/702/703，eval seed groups 为 1704/1705，三个核心场景不变。
- Graph-HMARL dynamic personalized 为最终主线候选：overall eval mean return -153.833，default/mission/unseen 为 -142.167/-152.333/-167.000，critical/mediator 0.0，未进入 failure cases。
- Graph-HMARL entity-lite personalized 保留为强消融：overall eval mean return -167.944，default/mission/unseen 为 -147.333/-148.500/-208.000，critical/mediator 约 0.0003，但有 6 行 failure cases，failure type 包含 `mission_critical_block`、`mediator_intervention`、`tiebreak_overuse` 和少量 `intent_collapse`。
- sleep/rule baseline mean return 为 -210.417/-273.958。dynamic 在这次小补跑中优于 sleep，但论文仍应把 sleep 写成短预算强基线，而不是把学习算法描述为压倒性胜出。
- 判定：不恢复 855 条 full final；进入论文表格冻结。主表候选为 dynamic 主线、entity-lite 强消融、sleep/rule 强基线；flat/shared/GAT/random 不再扩大。

GAT 降级依据：

- GAT default/unseen mean return 低于 simple；
- GAT mean intent entropy 约 1.12，低于 1.2；
- GAT 出现 mission critical block / mediator intervention；
- 部分 GAT run 触发 tiebreak overuse 或 intent collapse。
