# 系统架构

## 当前目标架构

```text
CAGE4 / CybORG
  -> BlueEnterpriseWrapper
  -> CAGE4 Factory
  -> ActionCatalog + ObservationSchema
  -> Entity-lite Interface
  -> Subnet Graph Builder
  -> Mission-aware Preference Module
  -> Policy / Baseline Agent
  -> Graph-Constrained Conflict Mediator
  -> CAGE4 Joint Action Execution
```

## 设计原则

- 优先使用 CAGE4 官方 wrapper，不绕过 action mask。
- actor 输入仅来自局部 observation、wrapper 暴露的 action label/action mask 和消息。
- TrueState 只允许用于调试、离线评估或 critic 训练上下文，不能进入执行期 actor 输入。
- 每个主要模块都应可以独立测试。
- 为 entity interface、graph encoder、H-MARL、mediator 和 mission-aware preference 保留清晰的消融路径。

