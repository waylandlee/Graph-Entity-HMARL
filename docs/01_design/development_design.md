# Graph Entity-HMARL 项目开发设计

## 1. 开发边界

本项目基于已有设计文档 `graph_entity_hmarl_project_document.md` 开发，第一阶段目标不是直接训练完整 Graph Entity-HMARL，而是建立一个可验证、可扩展、可消融的 CAGE4 实验工程。

当前硬约束：

- CAGE4 源码仓库使用 `/home/waylandlee/cc4`。
- 项目不再克隆或复制 CAGE4 到 `third_party`。
- 开发和实验环境先使用系统中已有的 conda 环境 `cc4`。
- 在 `cc4` 环境中，CybORG 需要通过 `PYTHONPATH=/home/waylandlee/cc4` 引用。
- actor 输入必须来自局部 observation、action mask、action labels 和消息；不能把 TrueState 作为执行期策略输入。
- critic、调试脚本和离线分析可以在严格标注用途的前提下读取更丰富状态，但必须和 actor 输入隔离。
- `/home/waylandlee/research-proposal/research-proposal` 是开题/论文材料目录，执行本 Graph Entity-HMARL 项目时不得修改该目录中的任何文件；如确需参考，只能只读访问。

推荐启动方式：

```bash
source /home/waylandlee/miniconda3/etc/profile.d/conda.sh
conda activate cc4
export PYTHONPATH=/home/waylandlee/cc4:/home/waylandlee/research-proposal/cage4-eahmarl/src:${PYTHONPATH}
```

已验证的最小导入方式：

```bash
source /home/waylandlee/miniconda3/etc/profile.d/conda.sh
PYTHONPATH=/home/waylandlee/cc4 conda run -n cc4 python -c "import CybORG; print(CybORG.__file__)"
```

## 2. 总体开发目标

项目应按“先接口可信，再算法复杂”的顺序推进。

第一层目标是 CAGE4 接口工程化：

- 能稳定创建 CAGE4 环境；
- 能读取每个 blue agent 的 observation、action mask、action labels、messages；
- 能将 action index、action label、结构化动作三者互相映射；
- 能记录 episode 级日志和基础指标；
- 能运行 RandomMasked 和 RuleBaseline。

第二层目标是实体化和仲裁：

- 将官方 flat observation 转换为 entity-lite 表示；
- 将 action labels 解析为 `(action_type, target_entity, source_zone, target_zone)`；
- 实现 rule-based conflict mediator；
- 记录 mediator 修改前后的联合动作和原因。

第三层目标是学习算法：

- 实现 IPPO/MAPPO 作为 flat baseline；
- 实现 H-MARL intent/action/target 分层策略；
- 实现 shared graph/entity encoder + personalized heads；
- 接入 mission-aware preference；
- 接入 subnet-level GAT 或轻量图消息传递。

第四层目标是论文实验：

- 拓扑扰动泛化；
- 红方策略泛化；
- mediator 消融；
- entity/GNN/H-MARL/个性化头消融；
- mission preference 权重敏感性。

## 3. 推荐工程结构

```text
cage4-eahmarl/
  configs/
    local_cc4.yaml
    smoke.yaml
    baseline_rule.yaml
    train_ippo.yaml
    train_hmarl.yaml
  docs/
    README.md
    00_project_management/
    01_design/
      development_design.md
      graph_entity_hmarl_project_document.md
      architecture.md
      method_formulation.md
    02_cage4_interface/
    03_implementation/
    04_experiments/
    05_literature/
    06_writing/
    assets/
  scripts/
    smoke_cage4.py
    inspect_cage4_interface.py
    run_rule_baseline.py
    train.py
    evaluate.py
  src/cage4_eahmarl/
    envs/
      cage4_factory.py
      action_catalog.py
      observation_schema.py
      entity_interface.py
      graph_builder.py
      preferences.py
    mediators/
      base.py
      rule_mediator.py
      scoring_mediator.py
    models/
      encoders.py
      graph_encoders.py
      flat_policy.py
      hierarchical_policy.py
      action_heads.py
      critics.py
    training/
      rollout.py
      ppo.py
      losses.py
      metrics.py
      logger.py
      evaluator.py
    agents/
      random_masked.py
      rule_baseline.py
  tests/
    test_cage4_factory.py
    test_action_catalog.py
    test_observation_schema.py
    test_entity_interface.py
    test_rule_mediator.py
```

`configs/local_cc4.yaml` 作为本机默认配置，必须包含：

```yaml
cage4_root: /home/waylandlee/cc4
conda_env: cc4
scenario:
  steps: 500
  wrapper: BlueEnterpriseWrapper
  blue_agent_class: SleepAgent
  green_agent_class: EnterpriseGreenAgent
  red_agent_class: FiniteStateRedAgent
  pad_spaces: false
logging:
  output_dir: runs
  save_jsonl: true
  save_csv: true
```

## 4. CAGE4 环境适配层

### 4.1 `cage4_factory.py`

职责：

- 统一创建 CAGE4 环境；
- 统一设置 red/green/blue agent class；
- 统一选择 wrapper；
- 统一 seed、steps 和 pad_spaces；
- 屏蔽脚本中散落的 CybORG 初始化代码。

第一版使用：

```text
EnterpriseScenarioGenerator(
    blue_agent_class=SleepAgent,
    green_agent_class=EnterpriseGreenAgent,
    red_agent_class=FiniteStateRedAgent,
    steps=500,
)
CybORG(scenario_generator=sg)
BlueEnterpriseWrapper(cyborg, pad_spaces=...)
```

设计接口：

```python
def make_cage4_env(config: Cage4EnvConfig):
    ...
```

返回对象应支持：

- `reset(seed=...) -> (obs, info)`；
- `step(actions, messages=None) -> (obs, rewards, terminated, truncated, info)`；
- `action_labels(agent)`；
- `action_mask(agent)`；
- `actions(agent)`；
- `hosts(agent)`；
- `subnets(agent)`；
- `observation_space(agent)`；
- `action_space(agent)`。

### 4.2 wrapper 选择

第一阶段优先使用 `BlueEnterpriseWrapper`，原因：

- 继承 `BlueFlatWrapper` 和 `BlueFixedActionWrapper`；
- 提供固定 action index、action labels 和 action mask；
- observation 已被转换为固定长度向量；
- action index 会被映射回 CybORG action；
- 支持 8-bit messages。

后续如需更细粒度原始 observation，可补充 `BlueFixedActionWrapper` 分支，但不作为第一阶段主路径。

## 5. Action Catalog 与结构化动作

### 5.1 为什么先做 action catalog

CAGE4 官方 wrapper 已经提供稳定的 action labels 和 mask。实体动作空间不应该绕过官方 wrapper，而应该先把官方 action catalog 解析为结构化形式：

```text
action_index -> action_label -> StructuredAction -> action_index
```

这样可以避免早期直接手写 CybORG concrete action 导致映射错误。

### 5.2 `StructuredAction`

建议数据结构：

```python
@dataclass(frozen=True)
class StructuredAction:
    agent: str
    index: int
    label: str
    action_type: str
    target_kind: str | None
    target_entity: str | None
    source_zone: str | None
    target_zone: str | None
    is_valid: bool
    is_padding: bool
```

解析规则：

- `Sleep` -> action_type=`Sleep`；
- `Monitor` -> action_type=`Monitor`；
- `[Invalid] Restore host` -> is_valid=false, target_kind=`host`；
- `Analyse host`、`Remove host`、`Restore host`、`DeployDecoy host` -> host action；
- `BlockTrafficZone dst (...) <- src (...)` -> traffic edge action；
- `AllowTrafficZone dst (...) <- src (...)` -> traffic edge action；
- `[Padding] Sleep` -> is_padding=true。

### 5.3 `ActionCatalog`

职责：

- 从 env 读取每个 agent 的 labels/masks/actions；
- 为每个 agent 建立 index 到 `StructuredAction` 的表；
- 支持按 action type、target entity、valid mask 查询；
- 支持从候选结构化动作反查 action index；
- 生成调试表格写入 `docs/cage4_interface_notes.md`。

## 6. Observation Schema 与 Entity-lite Interface

### 6.1 observation schema

第一阶段直接复用 CAGE4 `BlueFlatWrapper` 的向量布局。

每个非 HQ agent 的观察结构：

```text
mission_phase
subnet one-hot
blocked_subnets
comms_policy
malicious_processes
network_connections
messages
```

`blue_agent_4` 覆盖 3 个 subnet，因此中间块重复 3 次。

实现 `observation_schema.py` 时应显式记录：

- `mission_phase` index；
- 每个 agent 的 subnet block 数量；
- 每个 subnet block 内部字段范围；
- message slice；
- short/long observation 差异；
- pad_spaces 对 observation 的影响。

### 6.2 entity-lite 第一版

第一版不急着构造完整异构图，先构造可测试的 entity tables：

```python
@dataclass
class AgentEntity:
    agent_id: str
    responsible_subnets: list[str]
    mission_phase: int
    message_bits: list[int]

@dataclass
class SubnetEntity:
    subnet_id: str
    owned_by_agent: bool
    is_blocked_vector: list[int]
    comms_policy_vector: list[int]
    mission_priority: float

@dataclass
class HostEntity:
    host_id: str
    subnet_id: str
    exists: bool
    malicious_process_alert: bool
    network_connection_alert: bool

@dataclass
class TrafficEdgeEntity:
    src_subnet: str
    dst_subnet: str
    intended_allowed: bool
    currently_blocked: bool
    mission_critical: bool
```

注意：actor 可使用的 host alert 必须来自 observation vector。若为了构造 host 名称列表读取 wrapper metadata，可以保留，因为 wrapper metadata 只是 action/observation indexing 元数据；不要把未观测到的 compromise 状态放入 actor input。

## 7. 图构建设计

第一阶段使用 subnet-level graph：

```text
node = subnet
edge = intended communication policy + current firewall/block state
node features = mission priority + owner agent + alert aggregates
edge features = intended_allowed + currently_blocked + criticality
```

第二阶段扩展为 host-subnet graph：

```text
host -> subnet -> subnet -> host
```

`graph_builder.py` 的输出：

```python
@dataclass
class EntityGraph:
    node_features: TensorLike
    edge_index: TensorLike
    edge_features: TensorLike
    node_ids: list[str]
    edge_ids: list[tuple[str, str]]
    agent_context: dict[str, Any]
```

实现优先级：

1. 先用纯 Python / NumPy 构造图数据；
2. 模型阶段先用纯 PyTorch 的轻量 message passing；
3. 只有在 `cc4` 环境确认可用依赖后，再考虑 PyTorch Geometric 或 DGL。

## 8. Mission-aware Preference

### 8.1 偏好向量

`preferences.py` 输出：

```python
@dataclass
class MissionPreference:
    agent: str
    mission_phase: int
    responsible_zones: list[str]
    zone_priority: dict[str, float]
    action_authority: dict[str, bool]
    business_disruption_tolerance: float
    response_aggressiveness: float
    recent_conflict_count: int
```

初始规则：

- Phase 1：所有任务区低优先级；
- Phase 2A：Deployed Network A 相关 zone 高优先级；
- Phase 2B：Deployed Network B 相关 zone 高优先级；
- `BlockTrafficZone` 对 mission-critical edge 成本更高；
- `Restore` 对 mission-critical host 成本更高；
- `Analyse` 和 `Monitor` 的业务损伤低；
- `DeployDecoy` 作为中等风险动作。

### 8.2 用途

偏好向量用于：

- policy 输入；
- critic 输入；
- mediator scoring；
- 实验中的权重敏感性分析。

该模块必须可消融：

```text
no preference
static mission preference
history-aware preference
learned preference weights
```

## 9. Conflict Mediator 设计

### 9.1 输入输出

输入：

```python
@dataclass
class ActionCandidate:
    agent: str
    ranked_actions: list[StructuredAction]
    scores: list[float]
    intent: str | None
```

输出：

```python
@dataclass
class MediationDecision:
    original_actions: dict[str, StructuredAction]
    mediated_actions: dict[str, StructuredAction]
    changed_agents: list[str]
    reasons: dict[str, str]
    conflict_types: list[str]
    score_terms: dict[str, float]
```

### 9.2 MVP 规则型 mediator

第一版只处理可明确验证的冲突：

- invalid action：替换为同 agent 的最高分 valid action 或 Sleep；
- firewall contradiction：同一 edge 同时 Block/Allow 时，根据 mission preference 和 score 保留一个；
- restore overload：同一 subnet 同步 Restore 过多时保留最高优先级目标；
- redundant analyse：多个 agent 重复 Analyse 低收益目标时去重；
- mission-critical block：对关键通信边的 Block 加重惩罚；
- authority violation：不允许 agent 操作超出权限目标。

### 9.3 评分型 mediator

第二版目标函数：

```text
score(a'_B) =
    security_gain
  + coordination_bonus
  + mission_phase_bonus
  + agent_preference_bonus
  - business_disruption_cost
  - conflict_penalty
  - invalid_action_penalty
  - redundant_action_penalty
```

实现时先枚举每个 agent 的 top-k 候选动作，避免搜索全联合动作空间。

## 10. Agent 与 Baseline

### 10.1 RandomMaskedAgent

从 action mask 为 true 的动作中均匀采样。用途：

- smoke test；
- action mask 验证；
- 下界 baseline。

### 10.2 RuleBaseline

第一版规则：

- 若有 malicious process alert，优先 `Analyse`；
- 若同一 host 连续出现 alert，优先 `Remove`；
- 对 mission-critical zone 保守使用 `Restore` 和 `BlockTrafficZone`；
- 无告警时 `Monitor`；
- 无 valid 高价值动作时 `Sleep`。

RuleBaseline 的价值不是追求最优，而是作为 mediator 和 entity interface 的可解释调试基线。

### 10.3 Flat MARL

实现 IPPO/MAPPO：

- 输入为 flat observation；
- action mask 用于采样和 logprob；
- 可选 pad_spaces=true 统一 action/obs 维度；
- 每个 agent 独立 actor 或共享 actor + agent id embedding；
- MAPPO critic 可使用拼接后的全局训练信息，但必须标注 CTDE。

### 10.4 H-MARL

高层 intent：

```text
Monitor, Investigate, Recover, ControlTraffic, Deceive, Stabilize
```

低层动作：

```text
intent -> action_type distribution -> target_entity distribution -> action index
```

早期可采用 action label 过滤：

- `Investigate` -> `Analyse`, `Monitor`
- `Recover` -> `Remove`, `Restore`
- `ControlTraffic` -> `BlockTrafficZone`, `AllowTrafficZone`
- `Deceive` -> `DeployDecoy`
- `Stabilize` -> `Sleep`, low-risk `Monitor`

## 11. 模型设计

### 11.1 Flat encoder

用于 IPPO/MAPPO baseline：

```text
obs vector -> MLP -> policy logits / value
```

### 11.2 Entity encoder

用于 Entity-HMARL：

```text
entity tables -> per-entity embedding -> pooling / attention -> agent context
```

### 11.3 Graph encoder

用于 Graph Entity-HMARL：

```text
subnet graph -> message passing / GAT -> node embeddings -> agent-local readout
```

### 11.4 个性化策略头

借鉴 GFED 的 shared representation + personalized decision layer：

```text
shared graph/entity encoder
  -> agent-specific intent head
  -> agent-specific action-type head
  -> agent-specific target head
```

消融：

- fully shared heads；
- agent-specific heads；
- group-specific heads；
- independent policies。

## 12. 训练与日志

### 12.1 rollout 数据

每一步记录：

```text
episode_id
step
agent
obs
entity_graph_summary
action_mask
raw_action_index
raw_structured_action
mediated_action_index
mediated_structured_action
message
reward
terminated
truncated
info
```

### 12.2 指标

必须输出：

- episode return；
- per-agent return；
- invalid action rate；
- mediator intervention rate；
- conflict rate；
- redundant action rate；
- action deviation cost；
- green availability proxy；
- critical zone service disruption；
- phase-specific return；
- generalization gap。

### 12.3 日志格式

推荐：

- `runs/<run_id>/config.yaml`
- `runs/<run_id>/metrics.csv`
- `runs/<run_id>/episode.jsonl`
- `runs/<run_id>/mediator.jsonl`
- `runs/<run_id>/action_catalog.json`
- `runs/<run_id>/summary.md`

## 13. 测试设计

最早要写的测试：

- `test_cage4_factory.py`：能 reset/step，返回 5 个 blue agents；
- `test_action_catalog.py`：action labels、mask 和结构化解析一致；
- `test_observation_schema.py`：每个 agent 的 slice 长度正确，`blue_agent_4` 特殊处理正确；
- `test_entity_interface.py`：entity-lite 不读取未授权 TrueState；
- `test_rule_mediator.py`：能处理 invalid、Block/Allow 冲突、重复 Analyse、Restore 过载；
- `test_preferences.py`：Phase 2A/2B 的 zone priority 符合预期。

## 14. 开发里程碑

### M0：接口确认

产出：

- `scripts/smoke_cage4.py`
- `docs/cage4_interface_notes.md`
- `configs/local_cc4.yaml`

验收：

- 能在 `cc4` 环境中创建 env；
- 能打印 agent list、obs shape、action space、前 20 个 action labels、mask 统计；
- 能执行 3 到 5 步 Sleep/RandomMasked。

### M1：ActionCatalog + Entity-lite

产出：

- `action_catalog.py`
- `observation_schema.py`
- `entity_interface.py`
- 对应 tests。

验收：

- 任意 action index 都能解析成 `StructuredAction`；
- 任意 `StructuredAction` 能反查候选 action index；
- `blue_agent_4` 的多 subnet observation 能正确拆解；
- entity-lite 输出可序列化。

### M2：RuleBaseline + Metrics

产出：

- `random_masked.py`
- `rule_baseline.py`
- `metrics.py`
- `run_rule_baseline.py`

验收：

- 能运行至少 10 episodes；
- 输出 metrics.csv；
- 输出 mediator 前的基础 action statistics。

### M3：Rule Mediator

产出：

- `mediators/base.py`
- `mediators/rule_mediator.py`
- mediator jsonl 日志。

验收：

- `H-MARL` 之前也可用 RuleBaseline 驱动 mediator；
- 能统计 intervention rate、conflict type 分布、action deviation cost。

### M4：Flat IPPO/MAPPO

产出：

- PPO rollout buffer；
- masked categorical distribution；
- flat policy / critic；
- train/evaluate 脚本。

验收：

- 能跑短训练；
- loss、entropy、return 曲线正常；
- 和 RandomMasked/RuleBaseline 可比。

### M5：H-MARL MVP

产出：

- intent head；
- action-type / target head；
- intent 到 action label 的候选集映射。

验收：

- 与 Flat MAPPO 对比；
- intent 分布可解释；
- mediator 能读取 intent。

### M6：Graph Entity-HMARL

产出：

- subnet-level graph builder；
- lightweight graph encoder；
- shared encoder + personalized heads。

验收：

- 在 host order perturbation 下优于 flat baseline；
- 在 mission phase shift 下保持稳定；
- 完成 entity/GNN/personalized heads 消融。

### M7：泛化实验与论文材料

产出：

- experiment protocol；
- result tables；
- ablation report；
- failure case analysis。

验收：

- 默认拓扑、扰动拓扑、未见红方策略都有结果；
- mediator 和 mission preference 的贡献有独立证据。

## 15. 近期最小任务清单

建议立即实施：

1. 写 `configs/local_cc4.yaml`。
2. 写 `src/cage4_eahmarl/envs/cage4_factory.py`。
3. 写 `scripts/smoke_cage4.py`，打印 env 基本信息。
4. 写 `src/cage4_eahmarl/envs/action_catalog.py`。
5. 写 `docs/cage4_interface_notes.md`，记录 observation/action/mask/message 的实际输出。
6. 写 `tests/test_action_catalog.py`。
7. 再开始 RuleBaseline 和 mediator。

这个顺序可以最大限度降低后续“模型训练失败但不知道是算法问题还是环境接口问题”的风险。
