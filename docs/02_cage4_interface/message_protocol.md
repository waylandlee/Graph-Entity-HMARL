# 消息协议

## 当前来源

CAGE4 支持部分 blue agent 之间进行受限 8-bit 消息通信。

## 初始消息编码设想

第一版可使用可解释的结构化消息：

```text
bit 0-1: intent 摘要
bit 2-3: 风险等级
bit 4-5: 目标 zone 组
bit 6: 请求协助
bit 7: 保留位
```

## 待解决问题

- 当前 wrapper 中哪些 blue agent 可以发送或接收消息？
- wrapper 是否以稳定顺序暴露其他 agent 的消息？
- H-MARL 阶段应先使用结构化消息，还是直接学习消息编码？

