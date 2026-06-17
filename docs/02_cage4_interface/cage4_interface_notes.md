# CAGE4 接口记录

## 环境信息

- CAGE4 源码目录：`/home/waylandlee/cc4`
- conda 环境：`cc4`
- 导入方式：`PYTHONPATH=/home/waylandlee/cc4`
- 主要 wrapper：`BlueEnterpriseWrapper`

## 已验证导入命令

```bash
source /home/waylandlee/miniconda3/etc/profile.d/conda.sh
PYTHONPATH=/home/waylandlee/cc4 conda run -n cc4 python -c "from CybORG import CybORG; from CybORG.Agents.Wrappers import BlueEnterpriseWrapper; print('ok')"
```

已观察到的非阻塞警告：

- Gym 停止维护提示。
- 默认 Matplotlib 配置目录不可写时，会临时创建 cache 目录。

## M0 smoke test 实测结果

运行日期：2026-05-26 Asia/Shanghai

已执行：

```bash
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/smoke_cage4.py --steps 3 --seed 123 --mode sleep
PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src conda run -n cc4 python scripts/smoke_cage4.py --steps 3 --seed 124 --mode random
```

实测结论：

- agent 列表：`blue_agent_0`、`blue_agent_1`、`blue_agent_2`、`blue_agent_3`、`blue_agent_4`。
- `reset(seed=...)` 返回 `(obs, info)`，其中 `obs` 是按 agent 划分的向量观测字典，`info[agent]["action_mask"]` 是动作合法性掩码。
- `step(actions, messages=...)` 返回 `(obs, rewards, terminated, truncated, info)`。
- message 长度：每个 agent 发送 8 bit；flat observation 尾部包含其他 agent 消息，共 32 bit。
- 普通 agent observation shape 为 `92`；`blue_agent_4` observation shape 为 `210`。
- 普通 agent 动作空间大小为 `82`；`blue_agent_4` 动作空间大小为 `242`。
- Sleep smoke test 能执行；RandomMasked smoke test 只从有效 mask 中采样，也能执行。

Seed 123 下 Sleep smoke test 的动作与观测摘要：

| Agent | Obs shape | Action n | Valid actions | Invalid actions | Sleep index |
| --- | ---: | ---: | ---: | ---: | ---: |
| `blue_agent_0` | 92 | 82 | 58 | 24 | 49 |
| `blue_agent_1` | 92 | 82 | 46 | 36 | 49 |
| `blue_agent_2` | 92 | 82 | 70 | 12 | 49 |
| `blue_agent_3` | 92 | 82 | 42 | 40 | 49 |
| `blue_agent_4` | 210 | 242 | 150 | 92 | 145 |

Seed 124 下 RandomMasked smoke test 的有效动作数量随 episode 动态主机生成变化：

| Agent | Obs shape | Action n | Valid actions | Invalid actions |
| --- | ---: | ---: | ---: | ---: |
| `blue_agent_0` | 92 | 82 | 78 | 4 |
| `blue_agent_1` | 92 | 82 | 54 | 28 |
| `blue_agent_2` | 92 | 82 | 50 | 32 |
| `blue_agent_3` | 92 | 82 | 58 | 24 |
| `blue_agent_4` | 210 | 242 | 162 | 80 |

## 当前实现状态

- `src/cage4_eahmarl/envs/cage4_factory.py` 已封装 CAGE4 路径注入、环境创建、Sleep action 和 RandomMasked action。
- `src/cage4_eahmarl/envs/action_catalog.py` 已将 action label 解析为 `StructuredAction`。
- `src/cage4_eahmarl/envs/observation_schema.py` 已显式记录普通 agent 与 `blue_agent_4` 的 observation 切片。
- `src/cage4_eahmarl/envs/entity_interface.py` 已构建 entity-lite 表，actor 输入不读取 TrueState。

## M13 Stage 5 gate smoke

运行日期：2026-05-29 Asia/Shanghai

已验证 `scripts/evaluate.py` 与 `scripts/train.py` 可在 CAGE4 wrapper 上使用 Stage 5 relation-intent gate：

- actor graph 保持 `dynamic`；
- relation gate 单独读取 `hetero_entity_v2` metadata；
- 训练 smoke 使用 `--relation-intent-gate-graph-mode hetero_entity_v2 --relation-intent-gate-coef 0.1` 跑通 1 update；
- default/mission/unseen targeted audit 与后续 10-update pilot 的 invalid action、mission critical block、preference block violation 和 mediator intervention 均为 0。

## M13 Stage 5 context snapshot smoke

运行日期：2026-05-29 Asia/Shanghai

已验证 `scripts/evaluate.py` 在 CAGE4 wrapper 上可为 Stage 5 relation-router 诊断写出 state/relation context：

- 命令使用冻结 `runs/m13_hetero_v2_advnorm_vcoef01_confirm20_seed702/checkpoint.pt`，default_eval seed 1701，1 episode x 5 steps；
- actor graph 保持 `dynamic`，relation gate context 单独读取 `hetero_entity_v2`；
- `runs/m13_stage5_relation_context_snapshot_smoke_seed702/action_selection.jsonl` 中 20/20 action rows 含非空 `relation_context_snapshot`；
- snapshot 包含 host/subnet/mission/responsibility/traffic relation 计数与动态摘要；
- 该 smoke return 0.0、safety failure 0，仅证明日志接口可用，不改变 Stage 5/6 gate 判定。

## M13 Stage 4 temporal-return aux smoke

运行日期：2026-05-30 Asia/Shanghai

已验证 `scripts/train.py` / `scripts/evaluate.py` 可在 CAGE4 wrapper 上使用 `--critic-risk-aux-target-mode temporal_return_risk`：

- actor graph 保持 `dynamic`，critic graph 读取 `hetero_entity_v2`；
- frozen smoke 使用 `--graph-policy-loss-coef 0.0`，actor_heads/shared_actor_encoder drift 为 0；
- 1 episode unseen smoke eval return 0.0，invalid、mission critical block、traffic conflict、preference/authority violation 均为 0；
- 后续 10-update pilot performance No-Go，因此该接口只作为 critic-side aux target 诊断，不改变 Stage 5/6 gate。

## M13 Stage 4 critic aux target metrics smoke

运行日期：2026-05-30 Asia/Shanghai

已验证 CAGE4 training run 的 `metrics.csv` 可写出 critic aux target distribution 字段：

- run：`m13_stage4_critic_aux_target_stats_smoke_seed702`；
- `critic_risk_aux_target_count=20`；
- temporal target 的 future-return risk active rate 0.95；
- immediate risk active rate 0.75；
- nonzero-return flag active rate 1.0；
- 该 smoke 只验证训练日志接口，不改变 CAGE4 wrapper 交互、action selection 或 Stage 5/6 gate。

## M13 Stage 4 simple aux target distribution smoke

运行日期：2026-05-30 Asia/Shanghai

已验证同一 CAGE4 training smoke 口径可比较不同 critic aux target mode 的 target 分布：

- `metadata`、`return_risk`、`metadata_return_risk`、`temporal_return_risk` 均可完成 1 update x 4 rollout steps；
- 每组均写出 20 个 aux target rows；
- 除 immediate risk 外，多数 target 维度 active rate 为 1.0 或 0.95；
- 该 smoke 只用于 target distribution 体检，不改变 wrapper 接口、action selection、mediator 或 Stage 5/6 gate。

## M13 Stage 4 event-risk aux target smoke

运行日期：2026-05-30 Asia/Shanghai

已验证 CAGE4 training smoke 可使用 `--critic-risk-aux-target-mode event_risk`：

- actor graph 保持 `dynamic`，critic graph 读取 `hetero_entity_v2`；
- training run 可从 selected action metadata 构造 negative reward、selected penalty、traffic action 三维 target；
- 1 update x 4 rollout steps 写出 20 个 aux target rows；
- target active rate 为 0.75 / 0.15 / 0.35，避免了 simple aux target 的全 active 问题；
- 该 smoke 只验证 target construction 和 metrics logging，不改变 CAGE4 wrapper 接口、action selection、mediator 或 Stage 5/6 gate。

## M13 Stage 4 event-risk aux pilot

运行日期：2026-05-30 Asia/Shanghai

已验证 `event_risk` target 可完成 frozen eval/drift 与 10-update train/eval 链路：

- frozen unseen eval return 0.0，safety failure 0；
- frozen checkpoint 的 actor_heads/shared_actor_encoder drift 为 0；
- 10-update pilot 可正常训练并写出 event target distribution metrics；
- pilot eval default/mission/unseen return 为 -55.0/-55.0/-45.0，safety failure 0；
- 该接口链路可用，但 performance No-Go，不改变 Stage 5/6 gate。
