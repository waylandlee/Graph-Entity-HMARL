# 编码规范

## 通用原则

- 模块保持小而可测试。
- 结构化记录优先使用 dataclass。
- actor-facing interface 中不要读取 TrueState。
- 运行输出统一保存到 `runs/`。
- 配置文件统一放在 `configs/` 下。
- 不得修改 `/home/waylandlee/research-proposal/research-proposal` 中的文件；该目录仅可作为只读参考。

## 命名规范

- 模块、函数和字段使用 `snake_case`。
- dataclass 和模型类使用 `PascalCase`。
- 变量名尽量明确，例如 `structured_action`、`mission_preference`、`entity_graph`。

## 日志规范

- step 级日志使用 JSONL。
- 聚合指标使用 CSV。
- 每次运行保存完整配置。
