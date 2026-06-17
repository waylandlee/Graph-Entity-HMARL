# 消融计划

## 核心消融


## M8-S4 Action Factorization / Selector Ablation

This ablation tests whether the M8 dynamic Graph-HMARL policy's candidate slate can be exploited by a minimal evaluation-only `action type + target entity` selector. It is not a new learned controller and does not use rule proposals or KEEP information.

| Ablation | Purpose | Current conclusion |
| --- | --- | --- |
| Stage 1 action factorization diagnostic | Separate pre-intervention selected action, final action, candidate RR availability, target role and hybrid override transitions | Confirms original M8 selected RR stays at `0.200` and Restore is absent, while candidate top often contains RR; S4-C3 low-rate hybrid raises final RR/Restore through targeted override |
| `candidate_rr_first`, non-RR triggers | Test whether selecting first RR candidate when baseline is non-RR is enough | No-Go: selector rate about `0.790`, final RR about `0.990`, mean score `-8034.7` |
| `candidate_rr_first`, all triggers | Test aggressive type-target decoupling including `Remove -> Restore` | Diagnostic only: mean score `-6129.7` beats the one-episode top5 baseline but requires `0.924` substitutions and is far weaker than S4-C1/C3 |
| Restore-only non-RR trigger | Test whether Restore absence is the dominant missing action | No-Go: Restore rate rises to `0.422` but mean score drops to `-8193.3` |

### C4 low-intervention factorized selector gate

| Ablation | Purpose | Current conclusion |
| --- | --- | --- |
| `c4_rank_margin` | Keep only high-ranked, low score-delta `Remove/Restore` candidates with target cooldown and max one selector substitution per step | No-Go: selector rate `0.054`, final RR `0.254`, Restore `0.030`, but mean score drops to `-7542.0` |
| `c4_restore_timing` | Only restore a host shortly after a previous Remove on the same target | No-Go/no-op: selector rate `0.000`, mean score equals baseline `-6612.3`; recent-Remove timing rarely matches candidate Restore |
| `c4_hybrid_mimic` | Mimic a disclosed low-rate hybrid transition set without using rule proposals | No-Go: selector rate `0.110`, final RR `0.301`, Restore `0.052`, but mean score drops to `-7429.7` |

C4 gate decision: do not launch 5-seed confirm. The next action-factorization ablation must either use train-time factorized heads or start from state-conditioned positive/negative intervention labels instead of another blind closed-loop selector.

Next ablation should not simply increase candidate slate size or selector aggressiveness. A viable follow-up must add state/timing conditioning and an explicit low-intervention objective, or move the factorization into training as an action-head architecture rather than a blind evaluation-time RR selector.
- flat observation vs entity-lite。
- entity-lite vs graph encoder。
- flat policy vs H-MARL。
- no mediator vs rule mediator vs scoring mediator。
- no preference vs static mission preference vs history-aware preference。
- shared heads vs personalized heads vs independent policies。
- no structured message vs structured 8-bit message。

## M13 Hetero v2 Gate 消融边界

M13 的 Hetero Graph v2 不再从 full actor 消融开始，而是采用 staged gate。当前 seed702 已通过 Stage 4 critic-only confirm，但第二 train seed703 暴露 Hetero critic-only 稳定性不足；初始化隔离修复后仍有 true unseen 差距，且 `--graph-advantage-baseline none` 未改善。policy-gap 诊断显示残余问题先是 role/action drift，再在 action-aware tie-break 后收窄为 target drift；target-oracle probe 进一步证明 target drift 有组合恢复空间，但不能直接硬编码。topk10 ep4 已让 single-helpful ranker 出现 7/8 positive hit，ranker-selected replay 给出 +5.0 open-loop delta；evaluation-only target selector 在 seed1803 closed-loop 中把 mean return 从 -15.0 提到 -10.0。seed703 checkpoint 的 holdout seeds1804/1805/1806 中 temporal-role-rank 聚合从 baseline -22.08 提到 -10.83，且 safety/traffic 0；exact-target-temporal 聚合为 -18.75，并在 seed1806 no-op。但同一 ranker rows 迁移到 seed702 checkpoint 后 selected 0、聚合 return 与 baseline 同为 -21.25；进一步尝试 seed702 train-specific dynamic source 时，dynamic mean return -78.75，差于 Hetero baseline -30.0，rank-gap 14 rows 且 target in top-k rate 0。transfer coverage 又显示 seed702 baseline 的 usable signature matches 为 0，失败来自 policy/checkpoint action-target distribution shift。signature/history/profile sweep 排除了“只是 temporal/exact signature 太窄”“缺 recent history”“selector 漏选可用 profile”的解释。feature-support audit 显示 seed702 semantic feature families clean usable 全为 0，只有无语义 `score_only` 有 13 行 clean support；进一步的 `score_only` single-intervention 负对照 applied 13/13 但全部 neutral、mean delta 0.0。target score calibration 也只导出 seed702 14 rows，single-intervention 14/14 clean neutral，且 source CV 会选中 unverified unknown。offline learned ranker 加入 policy/history features 后，source CV 直接命中 known harmful，seed702 replay 18/18 仍全 neutral；source mining 37 pairs usable 0。actor/critic drift audit 显示 seed703 init-fix Hetero-vs-dynamic actor-path drift 很小，但 seed702 old Hetero confirm drift 异常大；lower/frozen policy-loss 又证明少动或冻结 actor 不修复 seed703 gap。policy-near replay 直接从 seed702 baseline 自身 top-k 取最近 target，228 rows 中 helpful 0、harmful 14、neutral 214；进一步扩展到 top10 全候选后，2052 rows 中 helpful 2、harmful 152、neutral 1898，整体仍不可放权，但发现一个 clean-positive exact transition profile。因此 broader backoff/scorecard/learned ranker/source mining/actor-drift/conservative-update/policy-near labels 都不能直接放权；top10 positive profile 只能进入下一轮 profile-level validation。Stage 5 relation-gated intent 仍为 Hold，Stage 6 selective actor integration 禁止启动。

| 消融/诊断 | 作用 | 当前结论 |
| --- | --- | --- |
| `hetero_entity_v2` relation masks | 验证 no-host/no-agent/no-mission/no-traffic/subnet-only 是否真实改变 intent/action | targeted audit 有 relation influence 且 dangerous masked traffic 为 0 |
| critic-only Hetero v2 | actor 保持 dynamic，critic/value head 读取 Hetero v2 | seed702 `advnorm/vcoef0.1` 20-update confirm Go；旧 seed703 dynamic 0.0/-2.5/-5.0 vs Hetero -52.5/-52.5/-90.0；初始化隔离后 Hetero 为 -5.0/0.0/-30.0 |
| `graph_advantage_baseline=none` | 将 policy advantage 从 `ret - V(s)` 解耦为 reward-to-go | seed703 advnone 仍为 -5.0/0.0/-30.0，说明 true unseen gap 不能只归因于 critic baseline advantage |
| policy-gap / action-target drift analyzer | 对齐 dynamic/init-fix/advnone/action-responsibility 的 intent、action type、target 与 agent roles | init-fix/advnone true unseen 主要从 `Analyse/DeployDecoy` 漂到 no-target `Monitor/Stabilize`；`action_responsibility margin=0.12` 把 unseen 从 -30.0 提到 -15.0，但 residual gap 转为 target drift，且 mission 从 0.0 退到 -2.5 |
| target-rank / target-oracle probe | 分析 same-action target drift 的 rank/score gap，并用 dynamic target 做 open-loop oracle replay | 84 target drift rows 中 dynamic target 78.6% 在 adjusted top-3，batch replay mean delta +7.5；single-intervention 4 helpful/4 harmful/76 neutral，local-risk filtered replay only +2.5，说明需要 target-ranking learner 而不是硬规则 |
| topk10 ep4 target-ranker validation | 扩大 target outcome episodes，检查 logged candidate ranker 是否有可泛化正样本 | 168 drift rows、oracle coverage 168/168、single 8 helpful/6 harmful/154 neutral、batch delta +8.75；single-helpful temporal/exact split ranker hit 7/8 且 unsafe/unknown 0，但 batch-positive 仍过宽，只能算 offline Go-to-validate |
| ranker-selected target replay | 将 split ranker 选择导出为 target replacement rows 并做 open-loop replay | temporal/exact ranker 各 selected 20 rows，positive hit 7/8、unsafe/unknown 0；4-episode replay applied 20/20、fallback 0、mean delta +5.0、safety/traffic 0，只能算 open-loop Go-to-validate |
| evaluation-only target selector | 将 target ranker 接入 `evaluate.py` closed-loop action selection，但默认关闭且只改同 action-type target | temporal/exact selector 各 selected 21 rows，mean return -10.0 vs baseline -15.0，traffic/safety 0；只能算 closed-loop Go-to-cross-seed |
| target-ranker holdout eval seed | 用 seed1803 ranker rows 复核新的 true-unseen eval seed1804 | baseline mean return -16.25，temporal/exact selector 均 -11.25，selector 各 selected 14 rows，traffic/safety 0；首个 holdout eval seed pass |
| target-ranker more holdout seeds | 继续用 seed1803 ranker rows 复核 true-unseen eval seeds1805/1806 | seed1805 baseline/temporal/exact 为 -21.25/-8.75/-16.25；seed1806 为 -28.75/-12.50/-28.75；三 holdout seeds 聚合 baseline -22.08、temporal -10.83、exact -18.75，traffic/safety 0；temporal 稳定，exact 泛化不足 |
| target-ranker cross-checkpoint | 将 seed703 ranker rows 迁移到 seed702 Stage 4 confirm checkpoint | holdout seeds1804/1805/1806 聚合 baseline/temporal/exact 均 -21.25；temporal/exact selected 0，原因是 action type 分布与 signature 不匹配；安全 no-op，不是跨 train seed Go |
| target-ranker seed702 source | 为 seed702 checkpoint 补跑 dynamic target source，检查能否生成 train-seed-specific ranker rows | dynamic source seed1804 mean return -78.75，Hetero baseline -30.0；target drift 14 rows，candidate target in top-k 0.0；source 不是更优 oracle，不进入 ranker training 或 closed-loop holdout |
| target-ranker transfer coverage | 离线复现 ranker signature matching，检查 target logs 是否有 eligible rows、alternative targets 与 usable positive signatures | seed703 holdouts 每 run eligible 304/380，temporal selected 6/9/9，exact selected 6/6/3；seed702 cross-checkpoint 每 run eligible 76/380，temporal/exact selected 0、usable matches 0；定位为 action-target distribution shift |
| target-ranker signature sweep | 扩展 role/target relaxed signatures，并用 `--signature all` 同时检查源侧 split signal 与目标侧 transfer coverage | seed703 源侧 temporal/exact 仍是唯一 unsafe=0、unknown=0 的正向 split signal；seed703 holdout role_rank selected 152 但风险更高；seed702 全部 11 个 signatures selected 0 |
| target-ranker feature support | 用 broader feature families 检查 learned/backoff ranker 是否有源侧 outcome support | seed703 holdouts 中 `score_only`/`role_score` 有少量 clean support 但 mixed/unsafe 更多；seed702 semantic feature families usable 0，只有 `score_only` 13 rows，过粗且只在 seed1806 出现 |
| `score_only` feature-support negative control | 将 seed702 唯一 clean `score_only` support 导出为 target replacements 并做单点 replay | 13 rows 全部 applied/clean，但 helpful 0、harmful 0、neutral 13、mean delta 0.0；确认 `score_only` 只能作为 calibration 候选，不是 hard selector |
| target score calibration scorecard | 用 smoothed source scorecard 检查 rank/score/action/role/policy score 是否能替代 hard signature | source CV 不干净：`policy_score` selected 51 但 positive 0、unknown 49；seed702 只导出 `score` 13 + `policy_score` 1，single-intervention replay 14/14 clean neutral、mean delta 0.0；不能解锁 Stage 6 |
| offline learned target ranker | 用 logistic positive/unsafe ranker 学习 score/action/policy/history features | `policy` source CV 选中 1 个 known harmful，`policy_history` 选中 2 个 known harmful；seed702 holdout1806 replay 18/18 clean neutral、mean delta 0.0；不能替代跨 checkpoint ranker |
| actor/critic drift audit | 分组比较 dynamic/Hetero checkpoint 参数漂移，并重建 initial state 做 provenance 对照 | seed703 init-fix Hetero-vs-dynamic actor drift 很小；seed702 old Hetero confirm actor drift 异常大，说明需补 clean provenance 或做 conservative policy-update 小门，不支持 Stage 6 |
| frozen-policy graph update smoke | 关闭 Graph-HMARL actor-side policy/entropy/intent/preference/router loss，只保留 value/critic-side update | `graph_policy_loss_coef=0.0` 的 seed702 2-update smoke 中 actor_heads/shared_actor_encoder drift 为 0，critic_graph_encoder 有小幅更新，eval safety 为 0；这是 conservative update 工具链 Go，不是 performance Go |
| lower/frozen policy-loss seed703 diagnostic | 用 10-update 预算比较 `graph_policy_loss_coef=0.1` 与 `0.0` 是否能缓解 seed703 true-unseen gap | `0.1` actor drift 更小但 return 仍 -5.0/0.0/-30.0；`0.0` actor drift 为 0 但 return -2.5/-25.0/-30.0；不继续扫 policy-loss 系数 |
| policy-candidate replacement replay | 直接从 seed702 baseline 自身 adjusted top-k 中导出 `Analyse/DeployDecoy` 同 action-type 近邻 target，检查是否存在隐藏正向 source | holdouts1804/1805/1806 合计 228/228 applied+clean；helpful 0、harmful 14、neutral 214；harmful 全部为 `DeployDecoy server_host_2 -> server_host_1`，`Analyse` 全 neutral；policy-near target pool No-Go |
| policy-candidate top10 outcome expansion | 将同一 source-label 检查扩到 rank≤10 全部同 action-type target，并做 profile summary / batch replay | 2052/2052 applied+clean；helpful 2、harmful 152、neutral 1898；唯一 clean-positive exact transition `DeployDecoy server_host_1 -> user_host_4` 在 10 rows 中 helpful 2、harmful 0，1804/1805 batch replay mean delta +10.0；只支持继续 profile validation |
| policy-candidate profile transfer | 用 source clean-positive exact transition profile 选择 target replacement rows，不读取 target outcome label | 1804->1805 与 1805->1804 各 selected/applied 5 rows，batch replay mean delta +10.0、safety 0；1804/1805->1806 selected 0，说明 profile 有局部跨 holdout 可复放性但覆盖不足 |
| policy-candidate profile-family generalization | 检查 exact transition 是否能放宽到 action/role/rank/score/agent family | 1804+1805->1806 selected 0；broader families source clean-positive profile 0 且各有 harmful contamination；1804+1806->1805 与 1805+1806->1804 只有 exact transition selected 5、mean target delta +8.0；broader family No-Go |
| relation-gated intent logits | relation metadata 只影响 intent bias，不接 action head | 10-update 有信号，20-update entropy/collapse 未过，Hold |
| relation-evidence selection-router | evaluation-only 诊断 relation replacement | v1 有介入但伤 return，v2 安全但 no-op |
| transition/context replacement calibration | 离线学习坏 replacement pattern | harmful recall 与 safe keep 不能同时成立 |
| single-intervention audit | 单次注入 candidate replacement，去掉 multi-replacement attribution noise | 定位 default/mission 同一局部 harmful replacement |
| local temporal safety calibration | 用 exact-step local signature 区分 harmful 与 neutral single-intervention rows | 当前小样本抓住 2/2 harmful、保留 24/24 safe/neutral |
| filtered replacement replay | suppress unsafe local signature，保留其余 relation replacements | default/mission 各 suppress 1、apply 9、delta 0；unseen suppress 0、apply 6、delta 0；evaluation-only 小门通过 |
| runtime filtered relation-router | 将 single-intervention signature risk 接入 `evaluate.py` 的 relation-evidence selection path | 首组 eval seed default/mission 各 suppress 1、保留 7 个最终 replacement，unseen 保留 6 个；holdout eval seed default/mission 各 suppress 1、保留 4 个，unseen 保留 7 个；seed703 保留 12/11/5 个 replacement、harmful 0、delta 0、safety 0，但没有修复 Hetero return 退化；evaluation-only 小门通过，训练/多 seed 稳健性未过 |

下一步消融不是 full actor，也不是 HGT/R-GCN。第二 train seed 已显示 Hetero critic-only 本体不稳；初始化与 advantage baseline 诊断已经排除两个较浅原因，policy-gap 和 target-oracle 又证明 residual gap 与 target ranking 强相关。topk10 ep4 的 positive hit、ranker replay、closed-loop selector 和 seed703 三个 holdout eval seeds 的 temporal pass 说明 target-ranking learner 值得继续，但 cross-checkpoint no-op、seed702 source 负检验、transfer coverage、signature/history/profile sweep、feature-support audit、score calibration replay、learned-ranker replay、source mining、actor/critic drift audit、lower/frozen policy-loss 以及 policy-candidate nearest replay 已经证明它不是现成跨 train seed ranker。top10 全候选发现的稀疏 exact transition 正向 profile已通过 1804<->1805 profile-transfer replay，但 1806 无 target profile 覆盖；profile-family generalization 又证明 broader action/role/rank/score family 在 source 侧已被 harmful evidence 污染，不能扩大成 hard gate。因此它只是新的窄覆盖 Stage 4 source-label candidate；下一步应做 policy/checkpoint-conditioned profile/ranker 特征、主动采集 seed702 正向 source，或 critic objective/auxiliary target 重设。通过前仍不能启动 Stage 6 selective actor integration。

## M7 最小消融矩阵

M7 中先执行最小消融，不覆盖所有可能组合：

| 消融名 | 算法 | Preference | Mediator | 目的 |
| --- | --- | --- | --- | --- |
| `flat_mappo` | `mappo` | `none` | `none` | flat observation CTDE baseline |
| `flat_hmarl` | `hmarl` | `none` | `none` | 验证层级策略本身 |
| `graph_hmarl_no_preference` | `graph_hmarl` | `none` | `none` | 验证图实体编码，不加入任务偏好 |
| `graph_hmarl_static_preference` | `graph_hmarl` | `static` | `none` | 验证静态 mission-aware preference |
| `graph_hmarl_static_preference_mediator` | `graph_hmarl` | `static` | `rule` | 验证 mediator 对图实体分层策略的影响 |

上述矩阵已写入 `configs/m7_pre_experiment.json`，可通过：

```bash
python scripts/run_m7_batch.py --config configs/m7_pre_experiment.json --include-ablations
```

运行。M7 的结论只能表述为预实验趋势，正式统计结论留到 M8。

## M7 Pilot 与完整消融的关系

M7-Preflight pilot 暂不运行完整消融矩阵，只保留三个主线方法用于检查实验工程是否可信：

| Pilot 方法 | 对应作用 | 是否属于完整消融 |
| --- | --- | --- |
| `mappo` | flat observation CTDE baseline | 是，后续对应 `flat_mappo` |
| `hmarl` | flat observation + hierarchical policy | 是，后续对应 `flat_hmarl` |
| `graph_hmarl` | graph/entity + H-MARL + static preference | 是，后续对应 `graph_hmarl_static_preference` 的主方法近似 |

pilot 已完成 `default_eval` 与 `host_alert_order_perturb` 两个场景，结果只用于检查 run 防污染、checkpoint、指标、泛化 gap 配对和聚合输出是否正常。完整 M7 仍需运行：

- `graph_hmarl_no_preference`
- `graph_hmarl_static_preference`
- `graph_hmarl_static_preference_mediator`
- 多 seed 主实验矩阵
- 多场景泛化评估

## M7-Preflight-2 Preference Pilot 矩阵

本轮新增的 preference pilot 不是完整 M7 消融，而是用于判断是否值得进入完整 M7 的 MVP 加固实验：

| 消融名 | 算法 | Preference | Head mode | Mediator | 目的 |
| --- | --- | --- | --- | --- | --- |
| `hmarl_shared_none` | `hmarl` | `none` | `shared` | `none` | 复现并量化 H-MARL intent collapse |
| `hmarl_personalized_static` | `hmarl` | `static` | `personalized` | `none` | 验证个性化 actor heads 是否改善 H-MARL |
| `graph_hmarl_shared_static` | `graph_hmarl` | `static` | `shared` | `none` | 图实体主线的共享头对照 |
| `graph_hmarl_personalized_static` | `graph_hmarl` | `static` | `personalized` | `none` | 验证图实体 + 个性化头 |
| `graph_hmarl_personalized_history` | `graph_hmarl` | `history` | `personalized` | `rule` | 验证历史偏好与 mediator scoring 是否产生可解释干预 |

本轮结果显示 `hmarl_personalized_static` 相比 `hmarl_shared_none` 明显改善 return 和 intent entropy；`graph_hmarl_personalized_history` 在 pilot 中 return 最好，但仍有 `mission_critical_block` 干预，完整 M7 前应继续增强 traffic-control scoring。

## M7-Preflight-3 Scoring Pilot 矩阵

本轮 scoring pilot 是针对 M7-Preflight-2 暴露出的 `mission_critical_block` 兜底问题的最小消融，不是完整 M7 消融。

| 消融名 | 算法 | Preference | Head mode | Mediator | Traffic guard | 目的 |
| --- | --- | --- | --- | --- | --- | --- |
| `graph_hmarl_personalized_history_current` | `graph_hmarl` | `history_legacy` | `personalized` | `rule` | 关闭 | 保留当前 history preference 对照 |
| `graph_hmarl_personalized_history_scoring` | `graph_hmarl` | `history` | `personalized` | `rule` | 开启 | 验证增强 traffic-control preference 与 action mask guard |

本轮结果显示两组 paired gap 均为 0.0，且最终 invalid action rate、mediator intervention rate、mission critical block rate 均为 0.0。`history_scoring` 安全指标达标，但 mean return 低于 `history_current`，并出现少量 Restore 替代动作。因此完整 M7 前建议继续保留该消融，用于区分“安全约束”与“性能提升”。

## M7-Preflight-4 Action Selection Pilot 矩阵

本轮 action-selection pilot 是针对 M7-Preflight-3 暴露出的 return 下降与替代动作问题的最小对照，不是完整 M7 消融。

| 消融名 | 算法 | Preference | Head mode | Mediator | Action selection | 目的 |
| --- | --- | --- | --- | --- | --- | --- |
| `graph_hmarl_personalized_history_current` | `graph_hmarl` | `history_legacy` | `personalized` | `rule` | 无额外 guard | 保留当前最好 short pilot 对照 |
| `graph_hmarl_personalized_history_hard_guard` | `graph_hmarl` | `history` | `personalized` | `rule` | hard preference guard | 验证硬屏蔽关键区域 BlockTrafficZone 的收益与代价 |
| `graph_hmarl_personalized_history_soft_penalty` | `graph_hmarl` | `history_soft` | `personalized` | `rule` | action-logit soft penalty | 验证保留动作可选性是否能降低 return 损失 |

本轮结果显示 `history_current` 仍是 return 最好的对照；hard guard 与 soft penalty 均把平均 return 从 -75.0 降至 -98.3333。hard guard 的 blocked action 主要是 `BlockTrafficZone`，且 `allow_after_block_guard_rate` 为 1.0；soft penalty 的 `soft_penalty_selected_rate` 为 0.0，但训练后策略仍与 hard guard 一样出现 return 下降。因此下一轮消融应加入 preference-aware top-k mediator 或 action preference loss，而不是继续单纯加大 hard/soft 权重。

## M7-Preflight-5 Top-k Mediator Pilot 矩阵

本轮 top-k mediator pilot 是对 M7-Preflight-4 的直接后续，用于验证 evaluation-only candidate mediator 是否能缓解 hard/soft preference 的 return trade-off。它不是完整 M7 消融。

| 消融名 | 算法 | Preference | Train mediator | Eval mediator | Action top-k | 目的 |
| --- | --- | --- | --- | --- | ---: | --- |
| `graph_hmarl_personalized_history_current` | `graph_hmarl` | `history_legacy` | `rule` | `rule` | 3 | 保留当前最好 short pilot 对照 |
| `graph_hmarl_personalized_history_hard_guard` | `graph_hmarl` | `history` | `rule` | `rule` | 3 | 保留 hard guard 安全对照 |
| `graph_hmarl_personalized_history_topk_mediator` | `graph_hmarl` | `history_legacy` | `rule` | `topk` | 5 | 验证 top-k mediator 是否从候选中选择低代价替代动作 |

本轮结果显示 `topk_mediator` 的 return 与 `history_current` 相同，安全指标也达标，但 top-k 替换率为 0.0，说明 mediator 没有实际介入。该消融不能作为“top-k mediator 已有效”的证据。完整 M7 前应进入 action preference loss 或训练期偏好引导，并在后续 pilot 中要求 top-k 或偏好机制产生可观察的动作分布变化。

## M7-Preflight-6 Action Preference Loss Pilot 矩阵

本轮 action preference loss pilot 是对 M7-Preflight-5 No-Go 的后续，用于验证训练期 preference loss 是否能让策略提前降低高风险动作概率。它不是完整 M7 消融。

| 消融名 | 算法 | Preference | Head mode | Mediator | 训练机制 | 目的 |
| --- | --- | --- | --- | --- | --- | --- |
| `graph_hmarl_personalized_history_current` | `graph_hmarl` | `history_legacy` | `personalized` | `rule` | 无额外 preference loss | 保留当前最好 short pilot 对照 |
| `graph_hmarl_personalized_history_hard_guard` | `graph_hmarl` | `history` | `personalized` | `rule` | hard action mask | 保留安全但 return 下降的对照 |
| `graph_hmarl_personalized_history_topk_mediator` | `graph_hmarl` | `history_legacy` | `personalized` | train `rule` / eval `topk` | evaluation-only top-k | 保留 top-k mediator 对照 |
| `graph_hmarl_personalized_history_preference_loss` | `graph_hmarl` | `history_soft` | `personalized` | `rule` | `pref_loss_coef=0.05` | 验证训练期偏好损失是否产生动作分布变化 |

本轮结果显示 `preference_loss` 组平均 return 为 -98.3333，与 hard guard 相同，且训练期 `loss_pref=0.0`、`preference_penalty_active_rate=0.0`。这说明当前失败不是系数过小，而是 penalty 信号为空。完整 M7 前不应进入 `0.01/0.05/0.1` 系数敏感性，应先设计能在训练期产生非零且可解释 penalty 的 preference signal。

## M7-Preflight-7 Preference Penalty Signal Repair 矩阵

本轮 penalty signal repair pilot 是对 M7-Preflight-6 No-Go 的修复复测，用于区分“preference loss 没有信号”和“preference loss 有信号但机制仍不够好”。它不是完整 M7 消融。

| 消融名 | 算法 | Preference | Head mode | Mediator | 训练机制 | v2 变化 |
| --- | --- | --- | --- | --- | --- | --- |
| `graph_hmarl_personalized_history_current` | `graph_hmarl` | `history_legacy` | `personalized` | `rule` | 无额外 preference loss | 对照不变 |
| `graph_hmarl_personalized_history_hard_guard` | `graph_hmarl` | `history` | `personalized` | `rule` | hard action mask | 对照不变 |
| `graph_hmarl_personalized_history_topk_mediator` | `graph_hmarl` | `history_legacy` | `personalized` | train `rule` / eval `topk` | evaluation-only top-k | 对照不变 |
| `graph_hmarl_personalized_history_preference_loss` | `graph_hmarl` | `history_soft` | `personalized` | `rule` | `pref_loss_coef=0.05` | `history_soft` 增加 graded traffic disruption penalty，PPO update 使用 adjusted logits 计算 log_prob/entropy |

本轮结果显示 v2 已经产生训练信号：`preference_loss` 的 `mean_pref_loss_value=0.1813`、`mean_weighted_loss_pref=0.00907`、`mean_preference_penalty_active_rate=0.00450`。训练动作分布也发生变化，`AllowTrafficZone` 从 current 的 16 次升至 112 次，`Sleep` 从 214 次降至 116 次。但 evaluation mean return 仍为 -98.3333，与 hard guard 相同，未达到 Go 条件。因此当前失败不再是 signal 缺失，而是 preference loss 对高价值动作选择的引导仍不足。完整 M7 前应设计更直接的 logit shaping 或 reward-side preference shaping，而不是先做系数敏感性。

## M7 Full Readiness 消融矩阵

本轮 readiness 已把完整 M7 前置消融拆为三个小规模关卡，并创建完整 M7 ready 配置。该配置用于进入完整 M7，不代表已经完成完整 M7。

| 配置 | 消融名 | 目的 | Go 结果 |
| --- | --- | --- | --- |
| `m7_preference_loss_coef_pilot.json` | `pref_loss_coef_001/005/010` | 判断 action preference loss 系数是否会重新触发 return 崩塌 | 三组 mean return 均为 -75.0，安全指标均为 0.0 |
| `m7_hmarl_head_readiness_pilot.json` | Graph shared vs personalized | 验证 personalized heads 是否减少 intent collapse | personalized return -75.0、entropy 1.3701；shared return -159.1667、entropy 0.6090 |
| `m7_graph_entity_readiness_pilot.json` | flat / HMARL entity-lite / graph entity-lite / static graph / dynamic graph | 验证完整 M7 表征消融能运行并保持安全门控 | dynamic/static/entity-lite Graph-HMARL safety 均为 0，return -75.0/-77.5/-77.5 |
| `m7_full_experiment_ready.json` | 完整 M7 ready matrix | 多 seed、多场景、baselines、preference/action/head/graph 消融 | dry-run 360 条命令通过，未启动真实 M7 |

完整 M7 ready 主线和对照：

- `flat_mappo_no_preference`
- `flat_hmarl_shared_no_preference`
- `entity_lite_hmarl_personalized_history_pref_loss`
- `graph_hmarl_shared_dynamic_history_pref_loss`
- `graph_hmarl_personalized_entity_lite_history_pref_loss`
- `graph_hmarl_personalized_static_graph_history_pref_loss`
- `graph_hmarl_personalized_dynamic_graph_history_pref_loss`
- `graph_hmarl_personalized_history_current`
- `graph_hmarl_personalized_history_hard_guard`
- `sleep/random/rule` baselines

解释边界：full readiness 只说明完整 M7 现在可以启动；Graph/entity 方法是否稳定优于 baselines，必须等待 `m7_full_ready` 的真实多 seed 聚合结果。

## 完整 M7 v2 消融结论

`m7_full_ready_v2` 已完成完整矩阵运行与聚合：27 个训练 run、324 个 evaluation run、9 个 baseline run、243 个 paired gap，全部 run status 为 `completed`。

| 消融维度 | 完整 M7 v2 结果 | 后续动作 |
| --- | --- | --- |
| flat vs hierarchical/graph | flat MAPPO default mean return -964.4444，flat H-MARL shared -1362.8333；Graph-HMARL personalized graph 组 default return 约 -444 到 -498 | 保留 graph/personality 主线，flat/H-MARL 作为弱基线 |
| shared vs personalized heads | Graph-HMARL shared dynamic default intent entropy 约 0.3292，train seed 703 甚至为 0.0；personalized graph 组平均更高 | shared head 仅保留为 collapse 对照 |
| graph mode | entity_lite default return -444.4444，dynamic -486.4444，static -498.2778；host perturb gap entity_lite 最小 | 下一轮 targeted pilot 应比较 entity_lite 与 dynamic 的偏好转移安全性 |
| preference loss | preference-loss 训练信号非零，default safety 达标；`mission_preference_shift` 下 critical block 再次出现 | 暂停 M8，优先修复 shift 场景的 preference safety |
| history current/hard guard | current default return -571.0000，hard guard -546.1667，critical block 很低但仍非 0 | 作为对照保留，不作为最终主线 |

当前结论：完整 M7 v2 已经完成实验协议层面的成熟化验证，但算法证据未达到 M8 门槛。下一阶段消融不应扩大规模，而应设计 M7-Fix targeted matrix，集中检查 `mission_preference_shift` 下 critical block 与 seed 703 intent entropy。

## M7-Fix Targeted Pilot 消融结论

`m7_fix_targeted_pilot` 只针对完整 M7 v2 的两个阻塞项，不新增大图结构，也不扩大到 M8。该 pilot 使用 train seeds 702/703、eval seed groups 1701/1702/1703 和三个场景，共 80 个 run。

| 消融名 | 图模式 | Intent bonus | 目的 | 结果 |
| --- | --- | ---: | --- | --- |
| `graph_hmarl_dynamic_shift_fix_intent002` | `dynamic` | 0.02 | 主线修复：shifted history_soft + intent entropy bonus | seed 702 mission shift critical block 降到 0.0，return 改善；seed 703 entropy 仍约 1.02，未达 1.2 |
| `graph_hmarl_entity_lite_shift_fix_intent002` | `entity_lite` | 0.02 | 检查 entity-lite 是否更稳 | safety 达标，但 seed 702 mission shift return 较 v2 下降超过 10%，seed 703 entropy 更低 |
| `graph_hmarl_static_shift_fix_intent002` | `static` | 0.02 | 检查静态图在偏好转移下的稳定性 | seed 702 mission shift return 改善且 critical block 为 0.0，但 default return 较 v2 static seed702 下降；seed 703 entropy 仍低 |
| `graph_hmarl_dynamic_shift_fix_no_intent_bonus` | `dynamic` | 0.0 | 判断 `intent_entropy_coef=0.02` 是否产生可见作用 | 与 dynamic intent002 基本一致，说明该 bonus 不足以修复 evaluation intent collapse |

模块裁剪判断：

- shifted family preference 保留进入后续主线；它直接修复了 `mission_preference_shift` 下 `history_soft` 退化成 static shifted preference 的问题。
- dynamic graph 暂时仍是后续 intent 修复的主线，因为它在 seed 702 mission shift 中同时修复 safety 且 return 未劣化；entity-lite 和 static 不应直接升为 M7 v3 主线。
- personalized heads 仍保留为主线，但当前 personalized 还不是完全成熟机制；seed 703 说明它不能单独保证 intent 稳定。
- shared heads 继续只作为 collapse 对照；top-k mediator 继续作为诊断/附录工具；hard guard 继续作为负面对照。
- 当前不创建 `configs/m7_full_experiment_ready_v3.json`；下一轮应先做 seed 703 intent stability targeted repair。

## Seed 703 Intent Stability Repair 消融结论

本轮消融只针对 `graph_hmarl_dynamic + train_seed=703`，不扩大完整 M7，不新增 graph 结构，不替换已经通过的 shifted family preference safety repair。

| 消融名 | 机制 | 目的 | 结果 |
| --- | --- | --- | --- |
| `m7_intent_stability_seed703_diagnostic` | 只评估 frozen `m7_fix_targeted_pilot` dynamic seed 703 checkpoint | 区分 soft probability collapse 和 deterministic argmax collapse | `mean_intent_prob_entropy` 约 1.7724，但 selected-intent entropy 约 1.01-1.03，定位为低 margin argmax 固定 |
| `graph_hmarl_dynamic_entropy005` | `intent_entropy_coef=0.05` | 判断加大 entropy bonus 是否提升 seed 703 evaluation intent entropy | safety 0.0，但三场景 entropy 仍约 1.0074-1.0295，No-Go |
| `graph_hmarl_dynamic_entropy010` | `intent_entropy_coef=0.10` | 判断更大 entropy bonus 是否有边际收益 | 与 0.05 基本一致，No-Go |
| `graph_hmarl_dynamic_balance_margin` | `intent_entropy_coef=0.05`、低温 balance loss、margin loss | 判断弱 per-agent balance/margin 正则是否改变 argmax 行为 | 训练 loss 非零但 evaluation 指标与 entropy005 相同，No-Go |
| `graph_hmarl_dynamic_responsibility_tiebreak007` | 低 margin deterministic responsibility tie-break | 直接修复 argmax 固定，不使用随机 evaluation | seed 703 三场景 entropy 均高于 1.33，safety 0.0，return 未崩塌，Go |
| `graph_hmarl_dynamic_responsibility_tiebreak007_confirm` | seeds 702/703 confirm | 检查修复是否只对 seed 703 偶然有效，是否拖垮 seed 702 | 20 runs completed，paired gap 12 行；seed 703 entropy 1.3326-1.3461，seed 702 entropy 约 1.6094，safety 0.0，Confirm Go |

模块裁剪判断：

- 当前不能把 `intent_entropy_coef` 视为 seed 703 修复机制；`0.02/0.05/0.10` 都没有改变 deterministic argmax 下的 intent 使用。
- balance/margin 当前只证明训练指标链路可运行，没有证明可改善 evaluation intent entropy。
- 保守低 margin deterministic responsibility tie-break 已通过 seed 703 pilot 与 seed 702/703 confirm，可作为完整 M7 v3 的 evaluation intent selection 修复机制。
- aggressive `action_responsibility` tie-break 虽然提高 entropy，但 return 崩塌，保留为失败对照，不进入 v3 主线。
- dynamic graph 仍保留为稳健修复主线；entity-lite/static 作为完整 M7 v3 的 graph-mode 消融进入结果解释。

完整 M7 v3 消融矩阵已创建于 `configs/m7_full_experiment_ready_v3.json`。主线和对照如下：

- `flat_mappo_no_preference`
- `flat_hmarl_shared_no_preference`
- `entity_lite_hmarl_personalized_history_pref_loss_tiebreak007`
- `graph_hmarl_shared_dynamic_history_pref_loss`
- `graph_hmarl_personalized_entity_lite_history_pref_loss_tiebreak007`
- `graph_hmarl_personalized_static_graph_history_pref_loss_tiebreak007`
- `graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007`
- `graph_hmarl_personalized_history_current`
- `graph_hmarl_personalized_history_hard_guard`
- `sleep/random/rule` baselines

v3 设计边界：只给 personalized preference-loss 主线加入 `responsibility` tie-break；shared、current 和 hard guard 对照保持 argmax，避免把对照组也隐式改造成最终方案。完整 M7 v3 已运行并聚合，结果为 `rows=360`、`train_rows=27`、`eval_rows=324`、`baseline_rows=9`、`gaps=243`，所有 run status completed。

## M12 Relation-action Credit 消融结论

M12 是 M11 后的最小 action-layer relation credit 消融，不进入 M8 主表，也不改写 M9-M11 的历史 No-Go。

| 消融名 | 图模式 / encoder | Relation action penalty | 目的 | 结果 |
| --- | --- | ---: | --- | --- |
| `graph_hmarl_dynamic_m8_frozen_control` | `dynamic` / `simple` | 0.0 | M8 dynamic fallback | default/mission/unseen 为 -178.125/-184.375/-265.000，safety 0，failure rows 0 |
| `graph_hmarl_hetero_entity_relation` | `hetero_entity` / `relation` | 0.0 | 原 relation-aware typed-edge 对照 | true unseen 强，但 default/mission 弱，tiebreak 约 0.389，6 行 failure |
| `graph_hmarl_hetero_entity_relation_action_credit` | `hetero_entity` / `relation` | 2.0 | 验证 relation-derived action credit 是否修复 safety/tiebreak | 训练信号增强，但 mission/unseen 退化，tiebreak 约 0.505，6 行 failure |

模块裁剪判断：

- `relation_action_penalty_coef` 不进入主线配置，不继续做系数 sweep。
- M12 证明 action-layer penalty 不是 relation-aware hetero 的成熟化路径；它能形成训练信号，但不能稳定修复 intent/action ranking 和 tiebreak overuse。
- hetero/relation 模块保留为结构候选、附录诊断或未来工作；当前论文主线继续采用 M8 dynamic personalized。

## M8 Targeted 消融计划

M8 不直接从完整 M7 v3 扩大到论文级主实验，而是先用 targeted 小矩阵解决四个开放问题：true unseen seed、dynamic/entity_lite trade-off、tie-break 依赖和 shared-head collapse。

| 配置 | 消融名 | 目的 | 关键门控 |
| --- | --- | --- | --- |
| `m8_targeted_graph_tradeoff.json` | dynamic/static/entity_lite personalized Graph-HMARL | 判断最高 return 的 entity_lite 与最稳健 dynamic 应如何进入论文主线 | safety、intent entropy、return、true unseen gap |
| `m8_tiebreak_sensitivity.json` | argmax、tiebreak 0.03/0.07/0.12 | 判断 `intent_tiebreak_margin=0.07` 是否稳健 | seed 703 intent entropy、return 不崩塌、tiebreak rate 不越界 |
| `m8_shared_head_collapse.json` | shared dynamic vs personalized dynamic | 在 true unseen 语义下复核 shared-head collapse | shared 是否持续低 entropy / 高 critical block / 低 return |

所有 M8 targeted 配置均使用 `scenario_eval_seed_offsets={"unseen_seed_eval": 100}`。因此 `default_eval` 的 actual seed `1701` 会与 `unseen_seed_eval` 的 actual seed `1801` 配成同一个 logical eval group `1701`，用于检查真实随机种子变化下的稳定性。

M8 targeted 结论边界：

- targeted Go 后才允许设计 M8 main 扩大实验。
- targeted No-Go 时必须先诊断失败项，不能继续堆 train seeds。
- `m8_tiebreak_sensitivity` 中的 `argmax` 和其他 margin 组会重复训练同结构 checkpoint；该设计优先保证 run_id 和评估口径隔离，后续如需节省算力可再实现 checkpoint reuse。

完整 M7 v3 graph/head/action-selection 消融读法：

| 消融 | Mean return | Safety / intent 结果 | 判定 |
| --- | ---: | --- | --- |
| `graph_hmarl_personalized_entity_lite_history_pref_loss_tiebreak007` | -421.681 | invalid/critical/mediator 均 0.0；整体 intent entropy 1.4446；seed 703 entropy 约 1.1369 | return 最好，但 intent 稳定性边界需保留 |
| `graph_hmarl_personalized_static_graph_history_pref_loss_tiebreak007` | -451.375 | invalid/critical/mediator 均 0.0；整体 intent entropy 1.4756 | 有效消融，不证明动态图必要性 |
| `graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007` | -459.361 | invalid/critical/mediator 均 0.0；seed 703 四场景 entropy 1.3435/1.3435/1.3461/1.3326；tie-break rate 均值 0.1847 | 稳健主线 |
| `graph_hmarl_shared_dynamic_history_pref_loss` | -555.944 | critical block mean 0.0611；intent entropy 0.3299 | 负面对照，支持 personalized heads 必要性 |
| `graph_hmarl_personalized_history_current` / `history_hard_guard` | -561.181 / -545.875 | 仍有轻微 critical block 或动作替代代价 | 不作为最终主线 |

M8 消融应围绕 dynamic/entity_lite trade-off、tie-break 依赖、shared-head collapse 和真实 unseen seed 泛化继续设计；不能仅按 v3 mean return 把 entity_lite 升为最终主线，也不能声称 dynamic graph 全面优于 entity-lite。

## M8 Main 与模块删减计划

M8 targeted 已判定 Go 后，进入两步扩大：

| 配置 | 目的 | 状态 |
| --- | --- | --- |
| `m8_gat_qualification.json` | 在 dynamic graph 主线下比较 `simple` 与 `gat` encoder，判断 GAT 是否有资格进入 M8 main 主表 | 已完成，GAT No-Go |
| `m8_main_candidate.json` | 论文级主实验候选矩阵：增加 train seeds、eval seed groups、eval episodes，并输出 CI 与失败案例表 | 已被 final 配置取代 |
| `m8_main_final.json` | 删除 GAT 主表项后的 M8 main 全量正式配置，预计 855 条命令 | 已冻结，暂不直接全量运行 |
| `m8_main_final_reduced.json` | M8 main final 的 reduced first-pass 筛选矩阵，先验证主线/对照是否值得扩大 | 已完成，62 runs 全部 completed |
| `m8_main_v2_compact_confirm.json` | reduced 后的初版 compact confirm，含 shared dynamic 图对照 | 已诊断并中止；graph shared evaluation 过重 |
| `m8_main_v2_compact_core.json` | 删除过重 shared dynamic 后的少轮核心确认矩阵 | 已完成，159 runs 全部 completed |
| `m8_paper_table_confirm.json` | compact core 后的论文主表候选确认小矩阵，只保留 dynamic/entity-lite 图候选与 sleep/rule 强基线 | 已完成，48 runs 全部 completed |

`m8_main_candidate.json` 当前包含：

- `flat_mappo_no_preference`
- `flat_hmarl_shared_no_preference`
- `entity_lite_hmarl_personalized_history_pref_loss_tiebreak007`
- `graph_hmarl_shared_dynamic_history_pref_loss`
- `graph_hmarl_personalized_dynamic_no_preference`
- `graph_hmarl_personalized_entity_lite_history_pref_loss_tiebreak007`
- `graph_hmarl_personalized_static_graph_history_pref_loss_tiebreak007`
- `graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007`
- `graph_hmarl_personalized_dynamic_gat_history_pref_loss_tiebreak007`
- `sleep/random/rule` baselines

`m8_gat_qualification` 已完成，结论为 GAT No-Go：GAT 的 return 低于 simple encoder，intent entropy 均值约 1.12 且低于 1.2，出现 mission critical block / mediator intervention，并有 tiebreak overuse。M8 main 正式配置已改为 `configs/m8_main_final.json`，GAT 不进入主表，只保留为附录/失败案例候选。

`m8_main_final_reduced` 当前结论：

| 消融 | Reduced 结果 | 后续动作 |
| --- | --- | --- |
| `graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007` | overall eval mean return -198.750；default/mission/unseen 均优于其他学习对照；critical/mediator 均 0.0；未进入 failure cases | 已由 compact core 承接，保留为主线 |
| `entity_lite_hmarl_personalized_history_pref_loss_tiebreak007` | overall eval mean return -262.250，次于 dynamic；但 critical/mediator 均值约 0.056，12 行 failure cases | 保留为 trade-off 消融，不直接升主线 |
| `flat_mappo_no_preference` | overall eval mean return -644.000，train seed 702 明显崩塌 | 保留为弱学习基线，必要时减少评估密度 |
| `flat_hmarl_shared_no_preference` | overall eval mean return -688.083，12 行 intent collapse failure cases | 保留为 shared/collapse 负面对照 |
| `sleep/random/rule` baselines | sleep/rule/random mean return -187.188/-262.188/-1437.188 | 保留基线；解释时说明 sleep 在短预算下偏强，不能单独代表任务成功 |

因此 reduced 后的删减顺序从 reduced 结果出发：优先扩大 dynamic personalized，保留 entity-lite 用于解释性能/安全 trade-off，flat/shared 仅作为必要对照；不建议直接恢复 855 条全量矩阵。该路径已由 `m8_main_v2_compact_core` 承接。

`m8_main_v2_compact_confirm` 诊断结论：

- 初版 compact confirm dry-run 展开 189 条命令，测试通过；
- 真实运行显示 `graph_hmarl_shared_dynamic_history_pref_loss` 的 graph evaluation 单条约 8-9 分钟且高 CPU，不符合“更少轮实验”的目标；
- 该组并非主线必需证据，shared-head collapse 已由 M8 targeted 和 reduced 结果支持，因此在 compact core 中删除；
- 旧 tag 只作为成本诊断记录，不作为正式聚合结论。

`m8_main_v2_compact_core` 当前结论：

| 消融 | Compact core 结果 | 后续动作 |
| --- | --- | --- |
| `graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007` | overall eval mean return -187.704；default/mission/unseen 为 -190.667/-184.111/-188.333；critical/mediator 0.0；未进入 failure cases；unseen mean gap -2.333 | 保留为论文主线候选；下一步只做针对性补跑和表格冻结 |
| `graph_hmarl_personalized_entity_lite_history_pref_loss_tiebreak007` | overall eval mean return -194.444；default 最好 -164.111；unseen 降到 -234.667；存在 tiebreak/collapse/少量 safety failure cases | 保留为强消融，不直接升主线；论文中解释为高 return 但 true unseen 边界较窄 |
| `entity_lite_hmarl_personalized_history_pref_loss_tiebreak007` | overall eval mean return -256.185；unseen -333.444；critical/mediator 约 0.037；failure cases 明显 | 降级为辅助对照或删减候选，不再扩大 |
| `flat_hmarl_shared_no_preference` | overall eval mean return -547.926；intent collapse 27 行 | 保留最小负面对照，不再扩大 |
| `flat_mappo_no_preference` | overall eval mean return -638.185；seed 方差大 | 保留最小 flat baseline，不再扩大 |
| `sleep/random/rule` baselines | sleep/rule/random mean return -210.417/-273.958/-1345.833 | 保留；短预算下 sleep 偏强，写作时需作为解释边界 |

阶段性删减判定：当前已经不需要恢复 855 条 full final 来判断明显弱模块。更合理的最终实验路径是：以 compact core 作为主结果候选，针对 dynamic 与 entity-lite 图模型补少量公平确认；flat/shared/baselines 保留最小对照；GAT、top-k mediator、entropy/balance/margin 正则和过重 shared dynamic 图对照均不进入主表。

`m8_paper_table_confirm` 当前结论：

| 消融 | Paper confirm 结果 | 后续动作 |
| --- | --- | --- |
| `graph_hmarl_personalized_dynamic_graph_history_pref_loss_tiebreak007` | overall eval mean return -153.833；default/mission/unseen 为 -142.167/-152.333/-167.000；critical/mediator 0.0；无 failure row；unseen mean gap 24.833 | 冻结为论文主线候选 |
| `graph_hmarl_personalized_entity_lite_history_pref_loss_tiebreak007` | overall eval mean return -167.944；default/mission/unseen 为 -147.333/-148.500/-208.000；critical/mediator 约 0.0003；6 行 failure cases；unseen mean gap 60.667 | 保留为强消融与轻量图对照，不升主线 |
| `sleep/rule` baselines | sleep/rule mean return -210.417/-273.958；均无 safety failure | 保留为主表或附表强基线；random 不再扩大 |

最终删减判定：当前模块已经可以按论文角色冻结。核心算法行保留 Graph-HMARL dynamic personalized；Graph-HMARL entity-lite 作为轻量图/高 return trade-off 消融；sleep/rule 作为强基线；flat MAPPO、flat H-MARL shared、entity-lite H-MARL personalized 只保留 compact core 证据，不继续扩大；GAT、top-k mediator、entropy/balance/margin 正则、hard guard 和过重 shared dynamic 图对照不进入论文主表。若后续写作阶段需要更强统计，只应补 dynamic/entity-lite/sleep/rule 的同口径小规模确认，而不是恢复 855 条全量矩阵。

M8 main 后的删减判定：

| 结果 | 处理 |
| --- | --- |
| 有稳定 return/CI 收益且不破坏 safety | 保留为核心或辅助模块 |
| 无 return 收益但能清楚证明必要性 | 作为负面对照 |
| 无收益、无机制解释或只在少数 seed 有效 | 删除主线，最多保留附录 |
| safety 或 checkpoint 失败 | 不进入论文主线 |

## M9 创新升级消融判定

M9 的目标不是推翻 M8 frozen 主线，而是在主线封存后尝试真正提升创新性。当前两条路线的消融判定如下：

| 模块 | 实验 | 结果 | 判定 |
| --- | --- | --- | --- |
| Learnable Responsibility Router | `m9_lrr_seed703_pilot`、`m9_lrr_prior_diagnostic` | LRR alpha0.5 overall return -157.5，弱于 argmax -151.0 和 fixed tie-break -154.25；prior 诊断未改善 | 不进主贡献；保留为附录/失败案例 |
| Heterogeneous Cyber Entity Graph | `m9_hetero_graph_prototype`、`m9_hetero_graph_confirm` | prototype seed703 有 default 改善；confirm overall -191.500，略差于 dynamic -188.375，intent entropy 也更低；failure rows 为 0 | 保留为结构候选；已由后续 node/edge 与 relation 诊断完成判定 |
| Hetero node/edge ablation | `m9_hetero_graph_ablation` | `hetero_host_subnet` overall -245.156，明显差于 dynamic -171.406；agent/mission/full hetero 均约 -180.000，未修复 seed702 collapse | host-subnet only 删除主线；agent/mission edge 不单独宣称贡献 |
| Relation-aware hetero encoder | `m9_hetero_relation_pilot`、`m9_hetero_final_gate` | relation 能改善 seed702 collapse 和 true unseen，但 default/mission return 退化，tiebreak overuse 增加，并触发 mission-critical block / mediator intervention | 不进论文主表；保留为诊断和未来工作 |
| LRR + hetero 组合 | 未运行 | LRR No-Go 且 hetero 未主线 Go，组合 attribution 不清 | 当前不运行组合矩阵 |

删减边界：LRR 当前应删出主算法叙事；`hetero_host_subnet` 不再作为独立候选；relation-aware hetero 不进入主表。hetero graph 不应删除代码，因为它提供了从 subnet-level graph 到 cyber entity graph 的实现入口，但论文中只能写成候选机制、附录诊断或未来工作，不能写成已成熟主贡献。

## M13 Hetero Graph v2 阶段门控消融

M13 不是继续扩大 M9-M12 的旧 hetero 路线，而是按 Material Passport 重新走 staged gate：先完成 `hetero_entity_v2` schema、relation mask counterfactual audit 和 explainable risk layer，再只允许 hetero graph 进入 critic/value 侧。当前 Stage 0-3 已通过低成本 gate；Stage 4 已完成 no-aux critic-only pilot、auxiliary risk head ablation、frozen-actor/off-policy value diagnostic、advnorm/value-coef pilot、seed702 20-update confirm、seed703 second-train 复核、初始化隔离修复、target-outcome feature audit、candidate-level target-ranking audit、target-ranker training-target audit、topk10 coverage repair、topk10 ep4 outcome expansion、ranker-selected replay、evaluation-only target selector、seed703 holdout eval seeds1804/1805/1806 复核、seed702 cross-checkpoint 负检验、seed702 train-specific source 负检验、target-ranker transfer coverage、target-ranker signature/history/profile/feature/score/learned sweeps、seed702 target-source mining、lower/frozen policy-loss 诊断，以及 seed702 policy-candidate replay。前三者 No-Go；seed702 advnorm/vcoef0.1 是单 seed confirm，seed703 init-fix 是 partial repair；topk10 已把 oracle coverage 修到 84/84，topk10 ep4 进一步产生 single-helpful split ranker正向信号，ranker-selected replay、closed-loop selector 和 temporal holdout eval seeds 都为正；但 seed702 cross-checkpoint selected 0，seed702 dynamic source 又差于 Hetero baseline，transfer coverage 中 seed702 usable signature matches 为 0，signature/history/profile/feature/score/learned sweeps 都没有给出可 replay 的 seed702 positive evidence，source mining 也没有发现现成正向 source，lower/frozen policy-loss 不改善 seed703 gap，policy-candidate replay 228 rows 中 helpful 0/harmful 14，说明仍未通过跨 train seed validation。Stage 5 已完成默认关闭 relation-intent gate、pure gate audit、seed702 10-update pilot、20-update confirm、margin gate、evidence-conditioned trigger、relation-evidence selection-router 诊断、replacement-safety calibration、single-intervention replacement counterfactual、filtered replay、runtime filtered router 与 holdout eval seed 复核；当前仍为 Hold。

| 模块 | 实验 | 结果 | 判定 |
| --- | --- | --- | --- |
| Hetero v2 counterfactual audit | `m13_hetero_v2_counterfactual_*`、`m13_hetero_v2_action_change_audit_targeted` | targeted audit 共 1620 records、210 action-changing rows，masked dangerous traffic 为 0；relation explanation 能定位 host/mission/agent/traffic 影响 | Stage 3 Go，可进入 critic-only |
| Critic-only hetero v2 | `m13_hetero_v2_critic_only_pilot_seed702` | mean/max loss_base 72.37/390.13，明显低于 dynamic control 478.65/2129.66；default/mission/unseen return 为 -2.5/-2.5/-30.0，未超过 dynamic 0/0/-27.5；safety 与 traffic-control 干净 | Stage 4 partial Go / Hold，只证明 value-side 稳定信号 |
| Critic auxiliary risk head | `m13_hetero_v2_critic_aux_pilot_seed702`、`m13_hetero_v2_critic_aux01_pilot_seed702` | auxiliary target 非零，aux loss mean 约 0.072；但 loss_base spike 反弹到 max 2475.94，return 不改善，selected intent entropy 约 1.088，仍低于 dynamic control | No-Go，不作为 Stage 5 入口 |
| Frozen-actor value diagnostic | `m13_hetero_v2_value_offpolicy_diag_seed702`、`m13_hetero_v2_value_offpolicy_diag_hetero_behavior_seed702` | dynamic behavior 下 dynamic RMSE 3.232，hetero no-aux/aux 为 3.302/3.319+；hetero behavior 下 dynamic RMSE 3.520，hetero 为 3.607+；correlation/EV 均接近 0 或为负 | No-Go，不证明 Hetero critic 更会估值 |
| Advantage-normalized graph update | `m13_hetero_v2_advnorm_vcoef01_pilot_seed702`、`m13_dynamic_advnorm_vcoef01_control_seed702` | Hetero default/mission/unseen 为 0.0/0.0/-2.5，dynamic 为 0.0/0.0/-27.5；safety 0；Hetero entropy 1.561，低于 dynamic 1.71+ 但不 collapse；traffic-control 不反弹 | Stage 4 Go-to-confirm，不直接 Stage 5 Go |
| Stage 4 confirm20 seed702 | `m13_hetero_v2_advnorm_vcoef01_confirm20_seed702`、`m13_dynamic_advnorm_vcoef01_confirm20_seed702` | Hetero default/mission/unseen 为 0.0/0.0/-2.5，dynamic 为 -2.5/-17.5/-30.0；safety 0；Hetero entropy 1.398/1.398/1.332，不 collapse；traffic-control 约 0.2 | 单 seed confirm Go；允许 Stage 5 设计，不允许 Stage 6 action head |
| Stage 4 second train seed703 | `m13_hetero_v2_advnorm_vcoef01_confirm20_seed703`、`m13_dynamic_advnorm_vcoef01_confirm20_seed703` | dynamic default/mission/unseen 为 0.0/-2.5/-5.0，Hetero 为 -52.5/-52.5/-90.0；Hetero traffic-control 约 0.53，dynamic 为 0 | Stage 4 多 seed robustness 未过；先诊断 value/traffic-control 退化 |
| Stage 4 init isolation repair | `m13_hetero_v2_advnorm_vcoef01_initfix20_seed703` | `critic_graph_encoder` 不再改变 actor 初始化；tests 30 passed；init-fix Hetero default/mission/unseen 为 -5.0/0.0/-30.0，traffic-control 0，safety 0，loss_base mean/max 17.595/77.695 | Partial repair；严重 traffic-control 退化已修复，但 true unseen 仍弱于 dynamic |
| Stage 4 target-outcome feature audit | `m13_stage4_target_outcome_features_seed703` | 84 target drift rows 总体为 4 helpful/4 harmful/76 neutral，observed all-target batch delta +7.5；candidate-in-top-k 66 rows 含 4 harmful/1 helpful，rank_missing 18 rows 含 3 helpful/0 harmful；agent3 Analyse server->user 全 single-step neutral | 简单 top-k/host-role/step feature gate No-Go；下一步应做 target-ranking/outcome-aware diagnostic |
| Stage 4 target-candidate ranking audit | `m13_stage4_target_candidate_ranking_seed703` | 84 slots、270 candidate rows；dynamic oracle target 有 66/84 在 logged top-k，18/84 需要 oracle-missing upper-bound row；`top_logged_alternative` oracle hit 58/84 但含 4 harmful/1 helpful，`user_host_logged_alternative` 仍含 2 harmful，`server_to_user_logged` 45/84 全 neutral | Logged candidate set 可支撑离线 target ranker；简单 candidate selector No-Go |
| Stage 4 target-ranker training-target audit | `m13_stage4_target_ranker_training_seed703` | 84 slots；single helpful logged 1、helpful missing 3、harmful logged 4；batch-positive safe logged 25、missing 11；episode split signature rankers positive hit 0、unsafe selected 0 | Outcome-aware ranker No-Go；先修复 candidate coverage / outcome 数据 |
| Stage 4 topk10 candidate coverage repair | `m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_unseen_seed703`、`m13_stage4_target_candidate_ranking_topk10_seed703`、`m13_stage4_target_ranker_training_topk10_seed703` | 行为不变，return -15.0、safety 0；candidate rows 821；oracle coverage 84/84、missing oracle 0；single helpful logged 4、harmful logged 4；episode split ranker positive hit 0 | Coverage repair Go；ranker/outcome No-Go，需补更多 outcome 数据 |
| Stage 4 topk10 ep4 outcome expansion | `m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_unseen_seed703`、`m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_unseen_seed703`、`m13_stage4_target_ranker_training_topk10_ep4_seed703` | Hetero/Dynamic return -15.0/-5.0，safety/traffic 0；168 drift rows，oracle coverage 168/168；single 8 helpful/6 harmful/154 neutral；batch delta +8.75；single-helpful temporal/exact split ranker positive hit 7/8、unsafe/unknown 0 | Offline Go-to-validate；batch-positive 仍选过多 neutral/unknown，未通过 Stage 4 多 seed Go |
| Stage 4 ranker-selected target replay | `m13_stage4_target_ranker_replacements_topk10_ep4_temporal_seed703`、`m13_stage4_target_ranker_replay_topk10_ep4_temporal_seed703`、`m13_stage4_target_ranker_replacements_topk10_ep4_exact_seed703`、`m13_stage4_target_ranker_replay_topk10_ep4_exact_seed703` | temporal/exact ranker 各 selected 20 rows；positive hit 7/8、unsafe/unknown 0；4-episode open-loop replay applied 20/20、fallback 0、mean delta +5.0、safety/traffic 0 | Open-loop Go-to-validate；仍需 holdout/cross-seed 或 evaluation-only selector |
| Stage 4 evaluation-only target selector | `m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_target_ranker_temporal_seed703`、`m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_target_ranker_exact_seed703` | temporal/exact closed-loop eval mean return 均 -10.0 vs baseline -15.0；target-ranker selected 各 21 rows；traffic-control/safety failure 0；unsafe skips 36/15 | Closed-loop Go-to-cross-seed；仍需 holdout/cross-seed，Stage 6 禁止 |
| Stage 4 target-ranker holdout eval seed | `m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1804_unseen_seed703`、`m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1804_target_ranker_temporal_seed703`、`m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1804_target_ranker_exact_seed703` | seed1804 baseline mean return -16.25；temporal/exact selector mean return -11.25；target-ranker selected 各 14 rows；traffic-control/safety failure 0；unsafe skips 27/13 | 首个 holdout eval seed pass；仍需跨 train seed / 更多 holdout |
| Stage 4 target-ranker more holdout seeds | `m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1805_*_seed703`、`m13_hetero_v2_initfix20_action_resp_tiebreak012_topk10_ep4_holdout1806_*_seed703` | seed1805 baseline/temporal/exact 为 -21.25/-8.75/-16.25；seed1806 为 -28.75/-12.50/-28.75；三 holdout seeds 聚合 baseline -22.08、temporal -10.83、exact -18.75；traffic-control/safety failure 全 0 | Temporal selector holdout 信号增强；exact signature 泛化不足；仍需跨 train seed / cross-ranker-source |
| Stage 4 target-ranker cross-checkpoint | `m13_hetero_v2_confirm20_action_resp_tiebreak012_topk10_ep4_holdout*_seed702` | seed702 checkpoint 下 seeds1804/1805/1806 baseline/temporal/exact 聚合均为 -21.25；selector selected 0、unsafe skips 0；每个 selector run 均为 `action_type_filtered=304`、`no_matching_signature=76` | 安全 no-op；证明 seed703 ranker rows 不能直接跨 checkpoint 部署 |
| Stage 4 target-ranker seed702 source | `m13_dynamic_advnorm_vcoef01_confirm20_topk10_ep4_holdout1804_unseen_seed702`、`m13_stage4_target_oracle_probe_topk10_ep4_seed702_source1804` | seed702 dynamic source mean return -78.75，Hetero baseline -30.0；target drift 14 rows，same intent rate 1.0，candidate target in baseline top-k rate 0.0；14/14 为 `blue_agent_4 Analyse` target drift | 负检验；不能生成 train-specific ranker rows，也不能进入 closed-loop holdout |
| Stage 4 target-ranker transfer coverage | `m13_stage4_target_ranker_transfer_temporal_seed703_to_seed703_holdouts`、`m13_stage4_target_ranker_transfer_exact_seed703_to_seed703_holdouts`、`m13_stage4_target_ranker_transfer_temporal_seed703_to_seed702_crosscheckpoint`、`m13_stage4_target_ranker_transfer_exact_seed703_to_seed702_crosscheckpoint` | seed703 holdouts 每 run eligible 304/380，temporal selected 6/9/9、exact selected 6/6/3；seed702 每 run eligible 76/380，temporal/exact selected 0、usable/unsafe signature matches 0 | 定位 cross-checkpoint no-op 是 policy/checkpoint action-target distribution shift；需 policy-conditioned/richer signatures |
| Stage 4 target-ranker signature sweep | `m13_stage4_target_ranker_training_topk10_ep4_seed703_signature_sweep`、`m13_stage4_target_ranker_transfer_signature_sweep_seed703_to_seed703_holdouts`、`m13_stage4_target_ranker_transfer_signature_sweep_seed703_to_seed702_crosscheckpoint` | seed703 源侧 temporal/exact positive hit 7/8 且 unsafe/unknown 0；role_rank/rank_score_role 会选 unknown；seed703 holdout role_rank selected 152、rank_score_role 60，但 seed702 全部 11 signatures selected 0 | 宽松 signature 不能解决跨 checkpoint no-op，且不能直接部署为安全 selector |
| Stage 4 recent target history transfer | `m13_stage4_target_candidate_ranking_topk10_ep4_seed703_history`、`m13_stage4_target_ranker_training_topk10_ep4_seed703_history`、`m13_stage4_target_ranker_transfer_history_seed703_to_seed703_holdouts`、`m13_stage4_target_ranker_transfer_history_seed703_to_seed702_crosscheckpoint` | 源侧 history signatures 会命中 known harmful 或 unknown；seed703 holdouts 中 history variants selected 19-146；seed702 cross-checkpoint 全部 signatures selected 0、usable 0 | history 可保留为 learned/richer feature，但不能作为 hard signature 放权 Stage 4/6 |
| Stage 4 candidate-profile transfer | `m13_stage4_target_ranker_transfer_profile_seed703_to_seed703_holdouts`、`m13_stage4_target_ranker_transfer_profile_seed703_to_seed702_crosscheckpoint` | seed703 holdouts 每 signature 7708 candidate rows，temporal usable 48/unsafe 3；seed702 每 signature 2052 candidate rows，但全部 signatures usable 0，只有 action-role 级 signature 命中 unsafe | no-op 来自 candidate profile 无正向源覆盖，不应继续堆 hard signatures |
| Stage 4 target-source mining | `m13_stage4_target_source_mining_seed702`、`m13_stage4_target_source_mining_seed702_eval1802` | holdouts1804/1805/1806 组 33 pairs usable 0，eval1802 补查 4 pairs usable 0；同 seed候选无 return 改善或无 same-action target drift，旧 M8/M9 更差或 safety 不干净 | 现成 run 中没有 seed702 正向 target source；下一步必须新采 source/更强 outcome label 或转 conservative critic/frozen-actor update |
| Stage 4 policy-candidate nearest replay | `m13_stage4_policy_candidate_replacements_seed702_holdout*_all`、`m13_stage4_policy_candidate_single_replay_seed702_holdout*_all` | 从 seed702 baseline 自身 adjusted top-k 导出同 action-type `Analyse/DeployDecoy` 最近 target；三 holdout合计 228/228 clean applied、helpful 0、harmful 14、neutral 214，invalid/preference violation 0 | 当前 policy-near target pool 不是正向 source；harmful profile 应进入 replacement-risk 负证据，不能进入 Stage 6 |
| Stage 4 policy-candidate top10 expansion | `m13_stage4_policy_candidate_top10_all_*_seed702*` | rank≤10 全部同 action-type target 合计 2052/2052 clean applied、helpful 2、harmful 152、neutral 1898；clean-positive exact transition profile 10 rows 中 helpful 2/harmful 0，1804/1805 profile batch replay mean delta +10.0 | 稀疏正向 source-label candidate；总体 harmful-dominated，只能进入下一轮 profile validation |
| Stage 4 policy-candidate profile transfer/generalization | `m13_stage4_policy_candidate_profile_transfer_seed702_*`、`m13_stage4_policy_candidate_profile_generalization_seed702_*` | exact transition profile 在 1804->1805 与 1805->1804 各 selected/applied 5、batch replay mean delta +10.0；leave-target generalization 中 1804+1805->1806 selected 0，broader action/role/rank/score families source clean-positive profile 0 且各有 harmful contamination；1804+1806->1805 与 1805+1806->1804 只有 exact selected 5、mean target delta +8.0 | exact profile 可作窄覆盖 source-label；broader family No-Go，不能成为 learned/hard gate |
| Stage 4 active action-switch source | `m13_stage4_policy_action_candidate_global_replacements_seed702_holdout*`、`m13_stage4_policy_action_candidate_global_single_replay_seed702_holdout*`、`m13_stage4_policy_action_candidate_global_outcome_seed702_holdouts` | 从 `candidate_top_actions` 导出 no-target `Monitor/Stabilize/Sleep` 到 host-level `Analyse/DeployDecoy/Restore/Remove` 的切换；三 holdout 合计 120/120 clean applied、helpful 12、harmful 75、neutral 33，mean delta -3.583；helpful 全在 1805，1804/1806 helpful 0；`Restore` 57/57 harmful；1805 clean-positive transition 到 1804 无覆盖、到 1806 全 neutral | 局部 active source 证据但总体 harmful-dominated；不能作为 learned gate、runtime selector 或 Stage 6 actor action head |
| Stage 4 active action-switch context label audit | `m13_stage4_policy_action_candidate_context_seed702_holdouts` | 120/120 active outcome rows 与 baseline action logs 成功 join；candidate_in_policy_slate_rate 1.0、candidate_top_policy_action_rate 0.55、relation_context_active_rows 0；唯一 cross-holdout clean-positive slice 为 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`，6 rows 中 helpful 2/harmful 0/neutral 4、mean +1.667；更粗 action/subnet/score/agent/intent context 仍 mixed 或 harmful | 只提供窄 source-label clue；不能扩大为 context gate、learned replacement-cost gate 或 Stage 6 actor action head |
| Stage 4 active action-switch Hetero context audit | `m13_stage4_policy_action_candidate_hetero_context_holdout*_seed702`、`m13_stage4_policy_action_candidate_hetero_context_seed702_holdouts` | `relation_intent_gate_coef=0.0` + `relation_intent_gate_graph_mode=hetero_entity_v2` 写出非零 `relation_context_snapshot`，且 holdouts1804/1805/1806 与原 baseline returns/action selection 完全一致、changed rows 0；context audit 120/120 clean rows、relation_context_active_rows 120、helpful 12/harmful 75/neutral 33、mean delta -3.583；relation-state/candidate-relation/agent-relation summaries 仍 mixed 或 harmful | 证明 Hetero context logging 可用且不改 actor 行为；但 coarse relation-state context 不能成为 Stage 5/6 gate，继续 No-Go |
| Stage 4 state-conditioned profile search | `m13_stage4_policy_action_candidate_hetero_context_profile_search_seed702_holdouts` | 自动搜索 46,972 个 policy/temporal/target/intent/relation-context 组合 profile；真正 state-conditioned clean gate candidates 为 0；唯一 clean-positive 仍是 exact transition `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`，broader `Monitor->DeployDecoy` profile 为 12 helpful / 18 harmful / 24 neutral | 排除 exact-transition alias 后没有可放权 state gate；active action-switch 仍只能作为 source-label clue |
| Stage 4 active action-switch source-run-label gate | `m13_stage4_policy_action_candidate_global_profile_generalization_min2helpfulruns_seed702_*` | `--min-helpful-run-labels=2` 要求 source clean-positive profile 的 helpful rows 至少来自两个 source holdout；三组 leave-target 全部 selected 0、source clean-positive profiles 0；原 positive 的 helpful 只来自 holdout1805 | 单 source positive + silent/neutral source 不能当作跨源支持；active action-switch 仍不是 learned gate 或 Stage 6 actor evidence |
| Stage 4 active source 1804-1808 helpful-run-label gate | `m13_stage4_policy_action_candidate_active_source_outcome_seed702_1804_1808`、`m13_stage4_policy_action_candidate_active_source_context_min2helpfulruns_seed702_1804_1808` | 合并五个 holdout 后 280 clean rows，helpful/harmful/neutral 为 20/170/90，mean delta -3.25；context join 280/280、relation_context_active_rows 280；profile search 191,447 rows、state-conditioned gate candidates 0；helpful-run-label>=2 profiles 56,549，但 clean/no-harmful 为 0；`Restore` 131/131 harmful | 跨 helpful holdout 的 broad profile 仍 mixed/harmful；active action-switch selector、learned gate 与 Stage 6 actor action head 继续 No-Go |
| Stage 4 critic aux return-risk target reset | `m13_stage4_critic_aux_return_risk_smoke_seed702`、`m13_stage4_critic_aux_return_risk_pilot_seed702`、`m13_stage4_critic_aux_return_risk_*_seed702` | 新增 `--critic-risk-aux-target-mode=return_risk`；2-update frozen smoke actor drift 0、eval return 0.0/safety 0；10-update pilot aux loss 非零，default/mission/unseen 为 -2.5/-2.5/-30.0，safety 0、traffic-control 0.2、intent entropy 约 1.30-1.32 | 工具链 Go，performance No-Go；简单 reward-to-go risk aux target 不能替代更强 outcome labels 或 value calibration |
| Stage 4 policy/checkpoint-conditioned outcome labels | `m13_stage4_policy_checkpoint_outcome_labels_seed702_active_only`、`m13_stage4_policy_checkpoint_outcome_labels_seed702_active_top10` | 新增 `analyze_policy_checkpoint_outcome_labels.py`；active-only 280 rows / 34 profiles / gate candidates 0；active+top10 两个 source labels 2332 rows / 126 profiles / gate candidates 0；positive/no-harm profiles 仅为 source-local exact clue | label builder Go，evidence No-Go；现有 active/top10 source 不能训练 learned replacement-cost gate 或 Stage 6 actor head |
| Stage 4 critic value calibration slices | `m13_stage4_critic_value_calibration_seed702_old_aux`、`m13_stage4_critic_value_calibration_seed702_advnorm` | 新增 `analyze_critic_value_calibration.py`；old aux logs 4560 rows / 255 summary rows / candidates 0；advnorm logs 2280 rows / 78 summary rows / candidates 0；zero-return slices 有局部改善但 strict nonzero-target gate 为 0 | calibration script Go，nonzero-risk evidence No-Go；zero-return calibration 不能作为 Stage 5/6 放权依据 |
| Stage 4 critic aux temporal-return target reset | `m13_stage4_critic_aux_temporal_return_risk_smoke_seed702`、`m13_stage4_critic_aux_temporal_return_risk_pilot_seed702`、`m13_stage4_critic_aux_temporal_return_risk_*_seed702` | 新增 `--critic-risk-aux-target-mode=temporal_return_risk`；target 拆为 future-return risk、immediate risk、negative-return flag；frozen smoke actor drift 0、eval return 0.0/safety 0；10-update pilot default/mission/unseen 为 -55.0/-55.0/-45.0，safety 0、traffic-control 0.2 | 工具链 Go，performance No-Go；temporal/nonzero decomposition 不能替代跨 checkpoint positive source 或更强 critic objective |
| Stage 4 simple aux target distribution audit | `m13_stage4_critic_aux_target_stats_metadata_smoke_seed702`、`m13_stage4_critic_aux_target_stats_return_risk_smoke_seed702`、`m13_stage4_critic_aux_target_stats_metadata_return_risk_smoke_seed702`、`m13_stage4_critic_aux_target_stats_smoke_seed702` | 同一 frozen actor 口径下每组 20 target rows；metadata 三维 active rate 全 1.0；return-risk 的 return/traffic active 1.0；metadata-return-risk 三维 active 1.0；temporal nonzero flag active 1.0、std 0 | Simple aux target family No-Go；不能仅靠 aux loss 或全 active labels 推进 critic objective |
| Stage 4 event-risk aux target distribution smoke | `m13_stage4_critic_aux_event_risk_target_stats_smoke_seed702` | 新增 `Transition.action_metadata` 与 `--critic-risk-aux-target-mode=event_risk`；target 为 negative reward / selected penalty / traffic action events；1-update frozen actor smoke 20 rows active rate 为 0.75/0.15/0.35；`tests/test_models.py` 34 passed | Target distribution 小门通过；仍需 frozen eval/drift 与 10-update pilot，不能作为 Stage 5/6 放权 |
| Stage 4 event-risk aux target pilot | `m13_stage4_critic_aux_event_risk_smoke_eval_seed702`、`m13_stage4_critic_aux_event_risk_pilot_seed702`、`m13_stage4_critic_aux_event_risk_*_seed702` | frozen eval return 0.0、safety 0、actor drift 0；10-update pilot default/mission/unseen return -55.0/-55.0/-45.0，safety 0、traffic-control 0.2、selected intent entropy 约 1.30-1.32；pilot actor drift 0.012/0.010 | Target distribution Go 但 performance No-Go；不要继续扩大 simple/event aux target variants |
| Stage 4 critic-aux policy-gap / frozen-policy isolation | `m13_stage4_critic_aux_policy_gap_*_seed702`、`m13_stage4_critic_aux_event_risk_frozen_policy_*_seed702`、`m13_stage4_critic_aux_event_risk_frozen_policy_drift_seed702` | return-risk、temporal-return、event-risk 相比 no-aux 的 `intent_changed_rate=1.0`，action-type changed 约 0.84-0.89，坏替换集中在 `Monitor->Sleep`、`AllowTrafficZone->Remove`、`DeployDecoy->Sleep`；`graph_policy_loss_coef=0.0` 让 initial vs frozen-policy actor drift 为 0，但 default/mission/unseen return -30.0/-2.5/-42.5 | 证明 aux No-Go 是 actor role-surface rotation 诊断问题；frozen-policy 从初始化冻结，只能作 provenance，不是 performance Go；Stage 5/6 继续禁止 |
| Stage 4 fixed-trained-actor event-risk isolation | `m13_stage4_critic_aux_event_risk_fixed_trained_actor_seed702`、`m13_stage4_critic_aux_event_risk_fixed_trained_actor_*_seed702`、`m13_stage4_critic_aux_event_risk_fixed_trained_actor_drift_seed702` | 新增 `--init-checkpoint`，从 no-aux Stage 4 confirm 加载 policy tensors 51/51；`graph_policy_loss_coef=0.0` 下 default/mission/unseen 复现 no-aux 0.0/0.0/-2.5，safety 0；actor_heads/shared_actor_encoder drift 0.0/0.0，critic_graph/head drift 0.012/0.039；fixed_event vs noaux action changed 0.026/0.026/0.0 | Event-risk aux 在已训练 actor 固定时无害；原性能退化来自 actor update role rotation。但它没有新增 value/return 收益，不能作为 Stage 5/6 Go |
| Stage 4 fixed-trained-actor value calibration | `m13_stage4_fixed_event_value_offpolicy_seed702`、`m13_stage4_fixed_event_value_calibration_nonzero_seed702`、`m13_stage4_fixed_event_value_calibration_all_seed702` | Frozen no-aux behavior 下 overall MAE/RMSE：noaux 0.603/0.626、event 0.396/0.403、fixed_event 0.806/0.874；fixed_event default/mission MAE 约 0.956。Strict nonzero gate 只在 unseen `target_neg_lt_1` slice 通过：90 rows，MAE 0.0557 vs noaux 0.2353，RMSE 0.0637 vs noaux 0.2393，better rate 1.0；all-target 36 candidates 主要是 zero-return slices | 窄 nonzero calibration clue，但 overall/default/mission value 更差且 return 不变；只能支持 balanced/off-policy event target 或 slice-aware value objective 诊断，不能作为 Stage 4/5/6 Go |
| Stage 4 nonzero-weight scalar value objective | `m13_stage4_value_nonzero_weight_fixed_actor_seed702`、`m13_stage4_value_nonzero_weight_offpolicy_seed702`、`m13_stage4_value_nonzero_weight_calibration_nonzero_seed702` | 新增默认关闭的 `--graph-value-nonzero-target-weight`；fixed actor + weight 3.0 下 actor drift 0，eval default/mission/unseen 0.0/0.0/-2.5，safety 0；off-policy valuew3 overall MAE/RMSE 0.855/0.921，default/mission/unseen 均差于 noaux；unseen `target_neg_lt_1` 90-row slice 改善为 0.0952/0.1059 vs noaux 0.2353/0.2393，但弱于 fixed_event 0.0557/0.0637 | Scalar weighting 保留窄 slice 但整体更差；不继续 sweep，后续只能做 balanced/off-policy event target 或带整体误差约束的 slice-aware objective |
| Stage 5 pure gate audit | `m13_stage5_gate_dynamic_actor_*_targeted_seed702` | actor graph 保持 dynamic，gate 读取 hetero metadata；270 paired rows 中 19 intent/action changes、48 unsafe suppressions、traffic actions 从 off 18/18/18 降到 on 12/16/12，BlockTrafficZone 0 | Stage 5 audit Go；允许小训练 pilot |
| Stage 5 relation-intent gate 10-update pilot | `m13_stage5_gate_dynamic_actor_pilot_seed702`、`m13_stage5_gate_dynamic_actor_coef005_pilot_seed702`、`m13_stage5_gate_dynamic_actor_coef0025_pilot_seed702` | coef0.1 return/safety 仍干净但 entropy 退化到 1.022/1.022/0.950 且 traffic-control 归零；coef0.05/0.025 return 0.0/0.0/-2.5，safety 0，entropy 约 1.56，collapse count 3/3/3 | coef0.1 Hold；coef0.05/0.025 仅为短程 Go-to-confirm |
| Stage 5 relation-intent gate 20-update confirm | `m13_stage5_gate_dynamic_actor_coef005_confirm20_seed702`、`m13_stage5_gate_dynamic_actor_coef0025_confirm20_seed702` | 两组 default/mission/unseen return 均为 0.0/0.0/-2.5，safety 0；但 entropy 均为 1.259/1.296/1.259，collapse count 4/4/4，未优于 Stage 4 confirm | Stage 5 confirm 未通过；禁止 Stage 6 |
| Stage 5 margin gate diagnostic | `m13_stage5_margin_gate_coef005_m012_pilot_seed702`、`m13_stage5_margin_gate_coef005_m002_pilot_seed702` | `margin=0.12` suppression 0/190；`margin=0.02` active 约 113-114/190、suppressed 约 76-77/190，但 intent/action 分布不变 | 工程诊断有效，但不能作为 Stage 5 Go |
| Stage 5 evidence trigger diagnostic | `m13_stage5_evidence_gate_coef005_pilot_seed702`、`m13_stage5_evidence_gate_coef005_confirm20_seed702` | `trigger_mode=evidence` 不再使用静态 `comms_policy_blocked_mean` 作为动态证据，gate active 降到 58/56/50；10-update entropy 约 1.55、collapse 3/3/3，但 20-update confirm 又退回 entropy 1.259/1.296/1.259、collapse 4/4/4 | 稀疏化有效但 Stage 5 仍未通过；禁止 Stage 6 |
| Stage 5 relation-evidence selection-router | `m13_stage5_relation_evidence_router_*_seed702`、`m13_stage5_relation_evidence_router_v2_*_seed702` | v1 有 0.089-0.116 tiebreak rate，但 default/mission return 降到 -25；v2 加 action-score 过滤后 return/safety 回到 Stage 4 口径，但 tiebreak rate 变成 0 | 手写 router 边界已定位：过强伤 return，过严 no-op；禁止 Stage 6 |
| Stage 5 replacement-safety target builder | `m13_stage5_relation_replacement_cost_*_seed702` | 新增 `replacement_safety_targets.csv` 与 `replacement_transition_summary.csv`；default/mission 的 `ControlTraffic->Stabilize / AllowTrafficZone->Monitor`、`Deceive->Stabilize / DeployDecoy->Sleep` 为 cost-positive，true unseen 同类 transition 暂为 neutral | 进入 learned replacement-cost / replacement-safety 目标设计；仍禁止 Stage 6 |
| Stage 5 transition-level calibration | `m13_stage5_relation_replacement_safety_calibration_seed702` | leave-one-scenario-out 能抓住 default/mission harmful rows，但 default safe suppressed 12/12、mission 9/9、unseen 20/20，unseen accuracy 0 | Transition-only scorer No-Go；下一步必须引入 context/evidence feature |
| Stage 5 context-signature calibration | `m13_stage5_relation_replacement_context_safety_calibration_seed702` | 加入 relation/gate/intent/action context 后，default harmful caught 5/11、mission safe suppressed 7/9、unseen safe suppressed 20/20；多组 signature 同时包含 safe/unsafe rows | 当前日志特征不足；需补 state/relation context 后再校准 |
| Stage 5 state/relation context snapshot logging | `m13_stage5_relation_context_snapshot_smoke_seed702` | `action_selection.jsonl` 20/20 rows 写出 `relation_context_snapshot`；target builder 已展开 `context_*` 与 action top-k score/rank fields；smoke return 0.0、safety 0 | Logging Go，但不是 Stage 5 Go；需重跑三场景 relation-router audit 生成 context-rich targets |
| Stage 5 context-rich relation-evidence audit | `m13_stage5_relation_evidence_audit_context_*_seed702`、`m13_stage5_relation_replacement_cost_context_*_seed702`、`m13_stage5_relation_replacement_context_safety_calibration_context_seed702` | default/mission/unseen replacement rows 10/10/6；context calibration default/mission harmful caught 5/5 但 safe suppressed 5/5，unseen safe suppressed 6/6；default/mission harmful rows 全部为 multi-replacement cost episode | Context-rich target No-Go；已由 single-intervention replacement counterfactual 继续复核 |
| Stage 5 single-intervention replacement audit | `m13_stage5_single_intervention_default_seed702`、`m13_stage5_single_intervention_mission_seed702`、`m13_stage5_single_intervention_unseen_seed702` | baseline open-loop + 单次 candidate replacement；default/mission/unseen clean applied rows 10/10/6，fallback_after_target 0；default/mission 各 1 个 harmful，均为 `Deceive/DeployDecoy -> Stabilize/Sleep` delta -50；unseen 全 neutral | 单替换因果证据增强，但同类 transition 跨场景/时序冲突；Stage 5 仍 Hold |
| Stage 5 local temporal safety calibration | `m13_stage5_single_intervention_safety_calibration_seed702` | exact-step local signature 抓住 default/mission 2/2 harmful rows，并保留 24/24 safe/neutral rows | 诊断 pass；只允许进入 filtered replay / runtime eval，不允许 actor 放权 |
| Stage 5 filtered replacement replay | `m13_stage5_filtered_replacement_replay_*_seed702` | default/mission 各 suppress 1、apply 9、mean delta 0；unseen suppress 0、apply 6、mean delta 0 | Open-loop evaluation-only 小门通过；仍需闭环 eval |
| Stage 5 runtime filtered router | `m13_stage5_relation_evidence_filtered_*_seed702`、`m13_stage5_filtered_runtime_replacement_cost_*_seed702`、`m13_stage5_relation_evidence_filtered_holdout_*_seed702`、`m13_stage5_filtered_runtime_replacement_cost_holdout_*_seed702`、`m13_stage5_relation_evidence_filtered_*_seed703`、`m13_stage5_filtered_runtime_replacement_cost_*_seed703` | 首组 eval seed default/mission 各 suppress 1、保留 7 个最终 replacement，unseen 保留 6 个；holdout eval seed default/mission 各 suppress 1、保留 4 个，unseen 保留 7 个；seed703 保留 12/11/5 个 replacement、harmful 0、delta/safety 0，但未修复 Hetero return 退化 | Evaluation-only safety/delta 小门通过；第二 train seed 暴露 Stage 4 稳定性问题，禁止 Stage 6 |

M13 删减边界：Stage 5 只允许在 intent logits、deterministic selection 层或离线 replacement-safety target 中使用受限 relation evidence，且 actor graph/action head 仍保持 dynamic 路径；不能进入 selective actor integration。`--critic-risk-aux-coef`、return-risk aux target reset、event-risk aux target、off-policy value MAE 小幅改善、zero-return value calibration、fixed_event 的窄 nonzero calibration slice、nonzero-weight scalar value objective、`coef=0.1` gate、`coef=0.05/0.025` static confirm、margin gate、evidence trigger、手写 relation-evidence router、transition-only calibration、旧 context-signature calibration、context-rich episode-level target、single-intervention harmful-only/neutral evidence、target top-k gate、简单 target feature slice、简单 candidate selector、当前 batch-positive signature ranker、单一 seed/2 episode 的 topk10 coverage、lower/frozen policy-loss、初始化 frozen-policy return、fixed-trained-actor no-op return 和最近 target candidate pool 都只能作为失败/边界消融保留。topk10 ep4 的 single-helpful split ranker、ranker-selected replay、evaluation-only selector 与 seed703 三个 holdout eval seeds 的 temporal pass 是继续验证信号，不是 actor 放权证据；exact-target-temporal 因 seed1806 no-op 只能保留为边界消融；seed702 cross-checkpoint selected 0、seed702 source1804 dynamic -78.75、transfer coverage usable match 0、signature sweep 全部 selected 0、history sweep 全部 selected 0、candidate-profile usable 全部为 0、score/learned replay 全 neutral、source mining 37 pairs usable 0，以及 policy-candidate nearest replay helpful 0 / harmful 14 共同说明当前 ranker 还不能跨 train checkpoint。policy-candidate top10 expansion 虽发现一个 clean-positive exact transition，但全池 helpful 2 / harmful 152，仍不能部署；active action-switch 虽有 12 个 helpful，但 harmful 75 且 positive 只在 1805 出现，也不能部署；第一版 context label audit 只把 positive clue 收窄到一个 6-row exact transition且旧 baseline relation_context_active_rows=0。非零 Hetero context rerun 已把 relation_context_active_rows 提到 120/120，并证明 context logging 不改变 actor 行为，但 relation-state/candidate-relation/agent-relation summaries 仍 mixed 或 harmful；state-conditioned profile search 进一步搜索 46,972 个组合后真正 gate candidates 为 0；source-run-label gate 又证明该 positive 不是跨两个 source holdout 的稳定 positive。新采 seeds1807/1808 后，`restricted_zone_b_subnet_user_host_0` 的 helpful 虽来自 1805/1808，但五 holdout 合并 profile search 191,447 rows 后 gate candidates 仍为 0，且所有 helpful-run-label>=2 的 broad profiles 都混入 harmful。Return-risk auxiliary target 虽能让 critic aux loss 对 reward-to-go 风险有信号，但 10-update seed702 仍回到 -2.5/-2.5/-30.0；event-risk target 虽有更好的 active-rate 分布，但正常 actor 更新的 10-update seed702 退到 -55.0/-55.0/-45.0，而 fixed-trained-actor isolation 只复现 no-aux 0.0/0.0/-2.5，说明问题是 actor update rotation，不是 aux target 本身有可部署收益。进一步的 policy/checkpoint-conditioned label audit 在 active-only 与 active+top10 两组中都给出 gate candidates 0，说明现有 positive/no-harm 仍是 source-local exact clue。旧 value calibration slice audit 显示 Hetero 的改善主要来自 zero-return slices，strict nonzero-target candidates 为 0；fixed_event calibration 虽在 unseen 负 target bucket 通过一个 90-row slice，但整体/default/mission value 误差更差且 return 不变；nonzero-weight scalar value objective 又保留同一窄 slice 但把 overall value error 进一步推差。因此 active/action context、简单 return/event critic reset、当前 policy/checkpoint labels、zero-return calibration、fixed_event 窄 slice 和 scalar value weighting 都不能替代真正可部署的 relation/state/outcome gate。宽松 role/rank-score/history signatures 在 seed703 下也会引入 unknown、unsafe-conflict 或 known harmful 风险，不能替代 temporal/exact 的安全证据。runtime filtered router 虽已通过 evaluation-only safety/delta 小门；Stage 4 init-fix 也修复了 actor 初始化污染，但 true unseen 仍未过 dynamic control，因此 Stage 6 继续禁止。

## 敏感性分析

- business disruption cost 权重。
- conflict penalty 权重。
- mission phase bonus 权重。
- agent preference bonus 权重。
- scoring mediator 中 top-k 候选动作数量。
- action preference loss 系数；已在 `m7_preference_loss_coef_pilot` 中完成 `0.01/0.05/0.1` 小规模检查，当前完整 M7 默认使用 `0.05`。
- intent entropy/balance/margin 系数；seed 703 专项中 `0.05/0.10` entropy probe 与低温 balance/margin 均 No-Go。当前采用低 margin deterministic responsibility tie-break 作为 v3 修复方案，不再盲扫系数。
