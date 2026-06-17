# M15 Structured Action Space Spec

## Material Passport

- 阶段：M15-1 structured action enumerator design
- 目标：把 CAGE4 动作空间显式拆为 node / edge / global 三类合法候选
- 代码底座：`src/cage4_eahmarl/envs/action_catalog.py`
- 当前状态：已新增 `head_type` 分类接口；尚未运行 1 x 20 translator smoke

## 候选动作结构

M15 第一版复用现有 `StructuredAction`，并把 `head_type` 作为候选动作进入 policy head 的主路由字段。

| 字段 | 说明 |
| --- | --- |
| `agent` | blue agent id |
| `index` | BlueEnterpriseWrapper action index |
| `label` | wrapper action label |
| `action_type` | `Analyse` / `Restore` / `BlockTrafficZone` 等 |
| `head_type` | `node` / `edge` / `global` / `invalid` |
| `target_kind` | `host` / `traffic_edge` / None |
| `target_entity` | host id 或 `src->dst` |
| `source_zone` / `target_zone` | traffic action 的 src/dst subnet |
| `is_valid` / `is_padding` | wrapper mask 与 padding 状态 |

## Head 分类规则

| Head | Action types | Grounding |
| --- | --- | --- |
| `node` | `Analyse`, `Remove`, `Restore`, `DeployDecoy` | host node |
| `edge` | `AllowTrafficZone`, `BlockTrafficZone` | subnet/traffic edge |
| `global` | `Monitor`, `Sleep` | graph/global context |
| `invalid` | wrapper invalid/padding 或未知动作 | 不进入 policy candidate |

## M15-1 Enumerator 规则

1. 先从 `ActionCatalog.from_env(env)` 读取 wrapper labels 和 masks。
2. `valid_actions(agent)` 去掉 invalid/padding。
3. `structured_candidates(agent)` 返回合法候选，并保留 `head_type`。
4. M15 actor 不直接输出旧 intent；它在 node/edge/global candidate logits 上采样。
5. M15 translator smoke 必须验证 candidate index 可原样提交给 BlueEnterpriseWrapper。

## Smoke 前必须检查

- 每个 blue agent 至少有一个 `global` fallback candidate。
- 所有 `node` candidate 必须有 `target_kind=host` 和非空 `target_entity`。
- 所有 `edge` candidate 必须有 `source_zone`、`target_zone` 和 `target_entity=src->dst`。
- `invalid` 与 padding 不进入 candidate logits。
- agent 4 的多 subnet traffic edge 需要单独统计 candidate count。

## 后续实现边界

当前只完成动作候选结构化，不做 PPO，不做 heuristic prior，不做 evidence override。下一步是 `1 episode x 20 steps` action translation smoke，验证 random-valid structured candidates 的 index 能被环境接受且 invalid rate 为 0。


## 1x20 Smoke Result

`runs/m15_action_translation_smoke_1x20_seed1501` 已完成：

- requested 1 episode x 20 steps，环境执行 19 个 multi-agent steps 后结束。
- invalid action rate = 0.0。
- mission critical block rate = 0.0。
- selected head distribution：node 66、edge 25、global 4。
- missing node target count = 0；missing edge target count = 0。

该结果只证明 action candidate -> wrapper index 的合法翻译链路可用，不证明 M15 policy 性能。

## M15-1 Strong Heuristic Baseline Gate

已新增 `M15HeuristicBaseline` 作为 M15 PPO 前的强启发式行为下界。该基线不训练，不接入 M14 evidence override，只依赖当前 observation/entity graph 与 legal action mask。

规则组成：
- valid host awareness：所有 host action 必须能在当前 entity observation / graph hints 中 grounding。
- round-robin Analyse：无警报时按 mission priority 与 host id 稳定轮询 Analyse，避免退化为 Monitor/Sleep。
- Restore/Remove reactive policy：出现 host alert 后先 Analyse，重复警报后 Remove，警报清除后 Restore 一次。
- traffic policy prior：优先 Allow 被阻断的 mission-critical intended-allowed edge；non-critical Block 仅在 legal mask 允许时保守触发。

1 x 500 smoke 结果：

| Method | Run | Score | Invalid | Critical block | Node grounding | Edge grounding |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| random-valid | `m15_random_valid_baseline_smoke_1x500_seed1503` | -6368 | 0.0 | 0.0 | 1 | 1 |
| heuristic-only | `m15_heuristic_baseline_smoke_1x500_seed1504` | -1707 | 0.0 | 0.0 | 1 | 1 |

判定：M15-1 strong heuristic gate 通过，可进入 M15-2 tiny PPO。该结论只证明接口/行为先验稳定，不证明 M15 性能已接近 KEEP。
