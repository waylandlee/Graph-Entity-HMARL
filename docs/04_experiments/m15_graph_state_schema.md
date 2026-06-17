# M15 Operational Graph State Schema

## Material Passport

- 阶段：M15-1 operational graph state design
- 目标：定义服务 structured action grounding 的最小图状态
- 代码底座：`entity_interface.py` 与 `graph_builder.py`
- 当前状态：设计完成；尚未运行 graph builder smoke

## 设计原则

M15 图状态不是 M14 hetero evidence 图的延续。第一版图只服务三个问题：

1. 哪些 host / subnet / traffic edge 当前存在？
2. 哪些合法动作可以绑定到这些对象？
3. policy 是否能从图对象直接得到 node/edge/global action logits？

## Node Schema

| Node type | 必要性 | 最小特征 |
| --- | --- | --- |
| `host` | 必须 | exists、subnet id、malicious_process_alert、network_connection_alert、responsible agent flag |
| `subnet` | 必须 | owned_by_agent、mission_priority、blocked_mean、comms_policy_blocked_mean、alert_count |
| `global/agent` | 建议 | agent id、mission_phase、message_sum、episode step bucket |
| `file/process/port` | 暂缓 | 只在 node/edge/global smoke 通过后考虑 |

## Edge Schema

| Edge type | 用途 | 最小特征 |
| --- | --- | --- |
| `host_subnet` | host action grounding | host exists、subnet ownership |
| `subnet_traffic` | traffic action grounding | intended_allowed、currently_blocked、mission_critical |
| `self` | GNN 稳定性 fallback | identity |
| `agent_subnet` | agent responsibility context | responsible flag |

## 与现有代码的关系

- `build_entity_observation()` 已能生成 `HostEntity`、`SubnetEntity`、`TrafficEdgeEntity`。
- `build_subnet_graph(..., graph_mode="hetero_entity_v2")` 已有 host/subnet/agent/mission/traffic 节点和 relation metadata。
- M15 第一版不直接使用 M14 evidence gate；只复用实体解析和图对象。
- 如果 hetero v2 对 smoke 来说过重，应退回 host/subnet-only operational graph。

## Action Grounding Contract

- `node` candidate 的 `target_entity` 必须能映射到一个 `host` node，或被记录为 missing-host mask。
- `edge` candidate 的 `source_zone,target_zone` 必须能映射到 `subnet_traffic` edge，或被记录为 missing-edge mask。
- `global` candidate 只依赖 graph-level embedding。
- 所有 mask reason 必须写入 action log，供后续 M15 diagnostics 使用。

## M15-1 Smoke Gate

graph builder smoke 只需要证明：

- reset/step 后每个 agent 都能构图。
- graph node ids 和 structured action candidates 可以对齐。
- host 数量变化或 padding 不导致异常。
- 不调用 PPO，不使用 heuristic prior，不启用 evidence override。


## 1x20 Graph Grounding Result

`runs/m15_graph_grounding_smoke_1x20_seed1502` 已完成：

- requested 1 episode x 20 steps，环境执行 19 个 multi-agent steps 后结束。
- invalid action rate = 0.0。
- mission critical block rate = 0.0。
- node candidate count = 5320，grounded node candidate count = 5320，node grounding rate = 1.0。
- edge candidate count = 2128，grounded edge candidate count = 2128，edge grounding rate = 1.0。
- missing node/edge candidate count 均为 0。

诊断发现：CybORG wrapper 的 traffic action label 与旧 graph traffic metadata 方向不同。为避免改动旧图张量，`graph_builder.py` 现在在 `action_target_hints` 中同时保留旧 `traffic_targets` 和 M15 action-oriented `traffic_action_targets`。M15 edge head 后续应优先使用 `traffic_action_targets` 做 action grounding。
