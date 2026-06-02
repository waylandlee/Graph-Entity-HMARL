# M8 论文表格候选与模块删减冻结

本文档把 M8 main final 的全量 855 条命令替换为成本受控的少轮证据链，用于冻结论文主表、泛化 gap 表、failure-case 表和模块删减表。`configs/m8_main_final.json` 仍作为完整矩阵配置保留，但当前不再恢复执行。

## 证据来源

| 证据源 | 位置 | 规模 | 用途 |
| --- | --- | ---: | --- |
| M8 reduced first-pass | `configs/m8_main_final_reduced.json`、`runs/m8_main_final_reduced_aggregate/` | 62 runs | 初筛明显弱模块，证明不应直接启动 855 条全量矩阵 |
| M8 compact core | `configs/m8_main_v2_compact_core.json`、`runs/m8_main_v2_compact_core_aggregate/` | 159 runs | 少轮核心交叉确认：保留必要学习模块和强基线 |
| M8 paper table confirm | `configs/m8_paper_table_confirm.json`、`runs/m8_paper_table_confirm_aggregate/` | 48 runs | 论文主表候选确认：只保留 dynamic、entity-lite、sleep/rule |

关键边界：这些结果可以支持“成本受控的论文主表候选冻结”，不能写成“855 条 full final 已完成”或“dynamic graph 在所有场景全面最优”。

## 表 1：论文主性能表候选

主表建议优先使用 `m8_paper_table_confirm`。该配置使用 train seeds 701/702/703、eval seed groups 1704/1705，三个核心评估场景为 `default_eval`、`mission_preference_shift`、true `unseen_seed_eval`。Return 越高越好；表中越接近 0 表示防御表现越好。

| 论文角色 | 方法 | Default return | Mission-shift return | True-unseen return | Overall eval return | Safety/failure 边界 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 最终主线候选 | Graph-HMARL dynamic personalized | -142.167 | -152.333 | -167.000 | -153.833 | critical/mediator 0.0；0 行 failure |
| 强消融 | Graph-HMARL entity-lite personalized | -147.333 | -148.500 | -208.000 | -167.944 | critical/mediator 约 0.0003；6 行 failure |
| 强基线 | Sleep baseline | N/A | N/A | N/A | -210.417 | 短预算强基线，必须保留 |
| 可解释规则基线 | RuleBaseline | N/A | N/A | N/A | -273.958 | 规则可解释但 return 弱于 sleep/dynamic |

主表读法：

- Dynamic 是当前最终算法行：overall return 高于 entity-lite、sleep 和 rule，并且三场景 safety failure 均未触发。
- Entity-lite 不能删除为“无效模块”：它在 default/mission 场景接近 dynamic，但 true unseen 均值降到 -208.000，且 failure rows 集中出现，因此应作为轻量图结构/泛化边界消融。
- Sleep 在短预算下很强，是论文中必须诚实报告的强基线。不能只用 random baseline 来支撑算法有效性。

## 表 2：Compact Core 交叉确认表

`m8_main_v2_compact_core` 用更宽的学习模块对照验证少轮结论。该结果不作为最终主表唯一来源，但用于支持模块删减。

| 方法 | Default return | Mission-shift return | True-unseen return | Overall eval return | Failure rows | 论文角色 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| Graph-HMARL dynamic personalized | -190.667 | -184.111 | -188.333 | -187.704 | 0 | 主线交叉确认 |
| Graph-HMARL entity-lite personalized | -164.111 | -184.556 | -234.667 | -194.444 | 9 | 强消融；unseen 边界更窄 |
| Entity-lite H-MARL personalized | -222.667 | -212.444 | -333.444 | -256.185 | 27 | 不再扩大；说明图约束版本必要 |
| Flat H-MARL shared | -504.222 | -504.222 | -635.333 | -547.926 | 27 | 负面对照；shared collapse |
| Flat MAPPO | -623.556 | -623.556 | -667.444 | -638.185 | 0 | 弱学习基线；仅保留 compact 证据 |
| Sleep baseline | N/A | N/A | N/A | -210.417 | 0 | 强基线 |
| RuleBaseline | N/A | N/A | N/A | -273.958 | 0 | 规则基线 |
| Random baseline | N/A | N/A | N/A | -1345.833 | 0 | 附录级弱基线 |

交叉确认读法：

- Compact core 与 paper table confirm 一致支持 dynamic 作为稳健主线：dynamic 在 compact core 中不是所有单场景最高 return，但 failure rows 为 0 且三场景更均衡。
- Flat/shared/GAT/random 已有足够证据降级，不需要为了“完整性”继续烧 855 条 full final。

## 表 3：泛化 Gap 表候选

Gap 定义为 `default_mean_return - scenario_mean_return`。正数表示目标场景比 default 更差；负数表示目标场景表现更好。

| 证据源 | 方法 | Mission-shift gap | True-unseen gap | 解释 |
| --- | --- | ---: | ---: | --- |
| Paper table confirm | Graph-HMARL dynamic personalized | 10.167 | 24.833 | 小规模主表确认中，unseen 有退化但仍优于强基线且无 failure |
| Paper table confirm | Graph-HMARL entity-lite personalized | 1.167 | 60.667 | Mission shift 稳，但 true unseen 退化明显 |
| Compact core | Graph-HMARL dynamic personalized | -6.556 | -2.333 | 更宽 eval groups 下 dynamic 基本无泛化退化 |
| Compact core | Graph-HMARL entity-lite personalized | 20.444 | 70.556 | 与 confirm 一致：entity-lite 的 unseen gap 更大 |
| Compact core | Entity-lite H-MARL personalized | -10.222 | 110.778 | true unseen 明显退化，且 failure rows 多 |
| Compact core | Flat H-MARL shared | 0.000 | 131.111 | shared 对照泛化弱 |
| Compact core | Flat MAPPO | 0.000 | 43.889 | return 绝对值很弱，不能作为强学习对照 |

论文中更稳妥的表述是：dynamic 在少轮证据链中表现出更稳定的 true unseen 边界；entity-lite 在部分 in-distribution 场景 return 接近或更好，但 unseen gap 和 failure cases 暴露了泛化代价。

## 表 4：Failure-case 表候选

| 证据源 | 方法 | Failure rows | Failure type 计数 | 解释 |
| --- | --- | ---: | --- | --- |
| Paper table confirm | Graph-HMARL dynamic personalized | 0 | 无 | 主线未触发 failure table |
| Paper table confirm | Graph-HMARL entity-lite personalized | 6 | `mission_critical_block=6`、`mediator_intervention=6`、`tiebreak_overuse=6`、`intent_collapse=2` | failure 集中在 entity-lite，支持作为强消融而非最终主线 |
| Compact core | Graph-HMARL dynamic personalized | 0 | 无 | 交叉确认 dynamic failure 边界稳定 |
| Compact core | Graph-HMARL entity-lite personalized | 9 | `tiebreak_overuse=9`、`intent_collapse=6`、`mission_critical_block=5`、`mediator_intervention=5` | default/mission/unseen 均有边界信号 |
| Compact core | Entity-lite H-MARL personalized | 27 | `intent_collapse=27`、`mission_critical_block=18`、`mediator_intervention=18` | 不带 Graph-HMARL 图约束时 failure 明显增多 |
| Compact core | Flat H-MARL shared | 27 | `intent_collapse=27` | shared head collapse 负面对照 |

Failure-case 表应放在消融或分析章节，而不是主性能表。它的作用是解释为什么某些模块降级，而不是只按 return 排名删模块。

## 模块删减判定表

| 模块/方法 | 最终角色 | 判定 |
| --- | --- | --- |
| Graph-HMARL dynamic personalized + `history_soft` + responsibility tie-break | 核心算法 | 保留为最终 Method 和主表算法行 |
| Graph-HMARL entity-lite personalized | 强消融 | 保留，用于解释轻量结构、高 return 接近、但 true unseen/failure 边界较窄 |
| Sleep baseline | 强基线 | 保留在主表或核心对比表 |
| RuleBaseline | 可解释规则基线 | 保留在主表或核心对比表 |
| Graph-HMARL static personalized | compact/targeted 证据 | 不继续扩大；可作为 graph-mode 消融说明 |
| Entity-lite H-MARL personalized | 最小对照 | 不继续扩大；compact core 已证明明显弱于 Graph-HMARL 图候选 |
| Flat MAPPO | 最小学习基线 | 不继续扩大；compact core 已足够显示弱表现 |
| Flat H-MARL shared | 负面对照 | 不继续扩大；用于 shared-head collapse 分析 |
| Random baseline | 附录/弱基线 | 不进入主表核心叙事 |
| GAT encoder | No-Go/附录 | 资格实验 return、intent、failure 均不支持进入主表 |
| Top-k mediator | 诊断/附录 | replacement 证据不足，不作为核心贡献 |
| Entropy/balance/margin 正则 | No-Go 失败诊断 | 多轮不能解决 seed 703 deterministic argmax 问题 |
| Hard guard | 负面对照 | safety 可控但动作替代代价明显 |
| Shared dynamic graph heavy control | 删除扩大计划 | 单条 eval 约 8-9 分钟，高成本且不是主 claim 所必需 |
| Learnable Responsibility Router | 附录/未来工作 | M9 pilot 与 prior 诊断均未超过 fixed tie-break |
| Topology-aware Responsibility Router v2 | 附录/未来工作 | M10 pilot 中 return 退化并出现 traffic-control 偏置 |
| Heterogeneous Cyber Entity Graph | 结构候选/未来工作 | 解释性更强但 confirm/final gate 未稳定超过 dynamic 主线 |
| Relation-aware encoder | 诊断/未来工作 | true unseen 有收益，但 default/mission、tiebreak 与 safety 不稳 |
| Relation-safe encoder damping | No-Go | M11 中与原 relation 基本等价 |
| Relation-action credit | No-Go | M12 中训练信号增强，但 evaluation tiebreak/safety 未修复 |

## 论文写作边界

可以写：

- “我们采用成本受控的 M8 reduced、compact core 与 paper table confirm 证据链，冻结最终主表候选。”
- “Graph-HMARL dynamic personalized 是当前最稳健的最终主线候选。”
- “Entity-lite 是有价值的轻量消融，但 true unseen gap 与 failure cases 更明显。”
- “Sleep 是短预算强基线，学习算法的优势必须在该边界下解释。”

不能写：

- “M8 main final 855 条 full experiment 已完成。”
- “Dynamic graph 在所有场景都全面优于 entity-lite。”
- “Entity-lite 没用，可以直接删除。”
- “学习方法压倒性击败所有非学习基线。”
- “Top-k mediator、GAT 或 entropy/balance/margin 正则是核心贡献。”
- “LRR、Topology Router v2、hetero relation、relation_safe 或 relation-action credit 是已成功的核心贡献。”

## 下一步写作目标

1. Method 章节冻结为 Graph-HMARL dynamic personalized、mission-aware preference loss、responsibility tie-break 和图约束动作仲裁。
2. Experiment 章节使用本文档的四张候选表组织：主性能表、compact 交叉确认表、泛化 gap 表、failure-case/删减表。
3. 消融章节按“保留、强消融、负面对照、附录/No-Go”解释模块，而不是堆完整 855 条矩阵。
4. 若后续审稿或内部复核要求更强统计，只补 `dynamic/entity-lite/sleep/rule` 同口径小规模确认；不要恢复 full final 全量矩阵。
