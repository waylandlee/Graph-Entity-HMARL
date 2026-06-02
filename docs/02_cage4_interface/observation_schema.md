# 观测结构

## 来源

第一版实现使用 CAGE4 的 `BlueEnterpriseWrapper`，该 wrapper 继承自 `BlueFlatWrapper`。

## 预期布局

除 `blue_agent_4` 之外的 agent，其 observation 大致包含：

```text
mission_phase
subnet one-hot
blocked_subnets
comms_policy
malicious_processes
network_connections
messages
```

`blue_agent_4` 负责多个 subnet，因此中间字段块会按负责 subnet 重复。

## 下一步

- 从源码和 smoke test 输出中记录具体 slice index。
- 验证 5 个 blue agent 的 observation 长度。
- 明确哪些字段可用于 actor、critic 和离线分析。

