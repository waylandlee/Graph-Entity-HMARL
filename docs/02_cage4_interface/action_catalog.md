# 动作目录

## 目的

动作目录用于将 CAGE4 wrapper 提供的动作索引和动作标签转换为结构化动作。

```text
action_index -> action_label -> StructuredAction -> action_index
```

## 目标数据结构

```python
StructuredAction(
    agent: str,
    index: int,
    label: str,
    action_type: str,
    target_kind: str | None,
    target_entity: str | None,
    source_zone: str | None,
    target_zone: str | None,
    is_valid: bool,
    is_padding: bool,
)
```

## 标签模式

- `Sleep`
- `Monitor`
- `Analyse <host>`
- `Remove <host>`
- `Restore <host>`
- `DeployDecoy <host>`
- `BlockTrafficZone <dst> (<dst_cidr>) <- <src> (<src_cidr>)`
- `AllowTrafficZone <dst> (<dst_cidr>) <- <src> (<src_cidr>)`
- `[Invalid] <action_type> <host>`
- `[Padding] Sleep`

