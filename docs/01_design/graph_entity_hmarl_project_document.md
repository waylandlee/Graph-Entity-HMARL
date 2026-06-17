# Graph Entity-based Hierarchical MARL for Autonomous Cyber Defence 项目文档

> 文档位置：`docs/01_design/graph_entity_hmarl_project_document.md`

## 1. 项目定位

本项目面向自主网络防御场景，拟基于 CAGE Challenge 4（CAGE4）构建并验证一种图实体化分层多智能体强化学习方法：

**Graph Entity-based Hierarchical MARL for Autonomous Cyber Defence**

中文可表述为：

**面向自主网络防御的图实体化分层多智能体强化学习协同决策方法**

该项目服务于开题中“面向网络自主防御的分层多智能体强化学习协同决策方法”相关研究内容，目标不是简单运行 CAGE4，也不是单独复现已有 H-MARL 或 Entity-based RL，而是在 CAGE4 多蓝方协同防御环境中，系统研究以下问题：

- 如何在动态主机数量、服务数量、动作目标变化的网络环境中表示防御状态与动作；
- 如何利用网络拓扑结构提升强化学习防御策略的结构泛化能力；
- 如何通过分层策略降低复杂网络防御任务的学习难度；
- 如何通过显式联合动作仲裁减少多蓝方智能体之间的协同冲突；
- 如何借鉴两层攻防博弈思想，显式建模蓝方内部的任务偏好、业务约束和协同冲突；
- 如何在不同拓扑扰动、任务阶段和红方策略下评估策略泛化能力。

## 2. 环境选择：CAGE4

本项目选择 CAGE Challenge 4 作为主要实验环境。

CAGE4 是基于 CybORG 的多智能体自主网络防御环境，具有以下特征：

- 多个蓝方防御智能体协同保护分区企业网络；
- 红方攻击者从 Contractor Network 获得初始访问，并尝试扫描、利用、横向移动和造成 impact；
- 绿方正常用户产生业务流量，蓝方动作既可能阻止攻击，也可能破坏业务可用性；
- 环境具有任务阶段变化，包括 Phase 1、Phase 2A、Phase 2B；
- 不同任务阶段下，不同 zone 的业务重要性不同；
- 每个 zone 中 host 与 service 数量随机变化；
- 蓝方智能体只能获得局部观测，并可通过有限 8-bit 消息进行通信；
- 蓝方动作包括 Monitor、Analyse、Remove、Restore、DeployDecoy、BlockTrafficZone、AllowTrafficZone、Sleep；
- 官方 wrapper 提供固定动作空间、action label 和 action mask，用于处理动态目标和无效动作。

选择 CAGE4 的理由：

- 它天然支持多蓝方智能体协同，与本项目的 MARL 方向高度一致；
- 它具有动态实体数量，适合研究 Entity-based RL；
- 它具有分区网络与通信边，适合引入 GNN/GAT；
- 它存在业务连续性约束，适合研究安全约束和 conflict_mediator；
- 它支持多类红方策略和任务阶段变化，适合做泛化实验。

项目结构上，CAGE4 原始源码已经位于：

```text
/home/waylandlee/cc4/
```

本项目应通过 `PYTHONPATH=/home/waylandlee/cc4` 或后续 editable install 引用该源码仓库，不再在项目内部克隆或复制 CAGE4。

本项目自研代码放置在：

```text
/home/waylandlee/research-proposal/cage4-eahmarl/
```

## 3. 研究问题

本项目的核心研究问题可以表述为：

> 在 CAGE4 动态企业网络防御场景中，如何构建一种实体感知的图分层多智能体强化学习方法，使蓝方防御策略在节点数量变化、节点排列变化、通信拓扑扰动、任务阶段切换和红方策略变化下保持更稳定的协同防御能力？

进一步可拆分为五个子问题：

1. **动态实体表示问题**  
   如何将 CAGE4 中可变数量的 host、service、subnet、traffic edge、blue agent、alert/IOC 表示为可供策略网络使用的实体结构？

2. **拓扑结构建模问题**  
   如何利用 GNN/GAT 编码网络连接、子网关系、通信策略、防火墙状态和潜在攻击传播路径？

3. **分层协同决策问题**  
   如何将复杂蓝方防御动作拆解为高层防御意图和低层实体目标动作，从而降低学习难度并提升可解释性？

4. **联合动作冲突问题**  
   如何在多个蓝方智能体独立产生动作后，对联合动作进行约束仲裁，避免防火墙冲突、重复响应、恢复过载和任务阶段业务损伤？

5. **任务偏好与内部协调问题**  
   如何将不同 blue agent 的 zone 职责、动作权限、任务阶段业务优先级和安全响应强度建模为可学习或可约束的内部偏好，从而避免“共享奖励”掩盖实际协同冲突？

## 4. 理论建模

本项目可建模为：

**Graph-structured Constrained Hierarchical Partially Observable Stochastic Game**

中文可称为：

**图结构约束分层部分可观测随机博弈**

可定义为：

```text
G = (N_B, N_R, S, {O_i}, {A_i}, P, r_B, r_R, gamma, G_t, C, Phi)
```

其中：

- `N_B` 表示蓝方智能体集合；
- `N_R` 表示红方攻击者或红方策略集合；
- `S` 表示全局网络安全状态；
- `G_t = (V_t, E_t)` 表示时刻 `t` 的动态网络实体图；
- `O_i` 表示蓝方智能体 `i` 的局部观测；
- `A_i(s_t)` 表示状态相关动作空间；
- `P(s_{t+1} | s_t, a_B, a_R)` 表示状态转移；
- `r_B` 表示蓝方团队奖励；
- `r_R` 表示红方收益；
- `C` 表示业务连续性、安全约束、动作合法性和协同一致性约束；
- `Phi = {phi_i}` 表示蓝方 agent / zone 在任务阶段下的安全-业务偏好、响应强度和约束权重；
- `gamma` 表示折扣因子。

蓝方内部是共享奖励的合作式 Dec-POMDP 或 team Markov game：

```text
max_pi_B E[sum_t gamma^t r_B(s_t, a_B,t, a_R,t)]
```

蓝方与红方之间可以有两种建模方式：

- 固定红方策略下的蓝方团队最优控制；
- 多红方分布或对抗红方下的鲁棒随机博弈。

项目第一阶段建议采用固定红方策略和多红方测试，后续再考虑自适应红方或 self-play。

从两层攻防博弈视角看，本项目也可以分解为：

- **外部攻防层**：蓝方团队与红方攻击者之间围绕网络控制权、业务可用性和 impact 的动态对抗；
- **内部协调层**：多个蓝方 agent 在共享奖励下仍会产生局部职责、动作权限、业务损伤容忍度和响应时机差异，表现为重复响应、防火墙冲突、恢复过载或局部最优防御。

GFED/APT 论文中的 “willingness-aware” 思想不适合直接照搬为 CAGE4 的资源分配模型，但可以转化为本项目中的 **mission-aware / zone-aware preference**。即：不同 agent 在不同任务阶段对安全收益、业务连续性、动作风险和协同冲突具有不同权重。该偏好不应替代团队奖励，而应作为 policy head、critic 特征或 mediator 评分项的一部分。

## 5. 总体方法框架

项目方法由六个核心模块组成：

```text
CAGE4 Environment
    ↓
Entity-based Interface
    ↓
GNN / GAT Encoder
    ↓
Mission-aware Preference Modeling
    ↓
Hierarchical MARL Policy
    ↓
Graph-Constrained Conflict Mediator
    ↓
CAGE4 Joint Action Execution
```

更具体地说：

1. CAGE4 提供原始 observation、action labels、action mask、reward 和环境状态转移；
2. Entity-based interface 将 flat observation 重组为 host、subnet、edge、agent、message 等实体；
3. GNN/GAT encoder 对实体图进行编码，得到节点、边和图级表示；
4. mission-aware preference module 根据任务阶段、zone 重要性、动作权限和业务损伤风险生成 agent/zone 级偏好特征；
5. H-MARL policy 高层选择 intent，低层选择 action type 和 target entity；
6. conflict_mediator 对多个 agent 的候选动作进行约束协调；
7. adapter 将结构化动作映射回 CAGE4 动作索引并执行。

## 6. 核心组件

### 6.1 Entity-based Interface

Entity-based interface 是本项目的基础组件。

它要解决的问题是：CAGE4 中每个 episode 的 host/service 数量可能变化，固定长度 MLP 和固定编号动作很难自然泛化。

传统动作形式：

```text
action_id = 17
```

实体化动作形式：

```text
action_type = Restore
target_entity = host_i
```

MVP 阶段建议构建以下实体：

- `host entity`：主机实体，包含所属 subnet、是否存在、告警事件、最近动作历史等；
- `subnet entity`：子网实体，包含 zone 类型、任务阶段权重、当前阻断状态等；
- `traffic edge entity`：通信边实体，包含 allowed/blocked、跨区关系、任务关键性等；
- `agent entity`：蓝方角色实体，包含负责区域、动作权限、收到的消息等；
- `message entity`：8-bit 通信消息，可编码 intent、风险等级或目标实体摘要。

主要困难：

- CAGE4 observation 是 wrapper 后的向量，需要反解析；
- actor 不能使用 TrueState，否则破坏部分可观测设定；
- 不同 agent 权限不同，尤其 `blue_agent_4` 负责多个子网；
- 结构化动作必须正确映射回 CAGE4 action label 和 action index；
- 动作目标不存在时必须结合 action mask 处理。

### 6.2 GNN/GAT Encoder

GNN/GAT encoder 是增强拓扑泛化能力的核心组件。

Entity-based interface 解决“实体数量可变”和“动作目标可变”问题；GNN/GAT 进一步解决“实体之间存在网络连接关系”这一问题。

GNN/GAT 适合建模：

- 主机和子网之间的归属关系；
- 子网之间的通信关系；
- 防火墙阻断状态；
- 红方可能的横向移动路径；
- 关键任务区与业务服务依赖；
- 已观测告警对邻居节点风险的影响。

MVP 阶段建议先做 subnet-level GAT：

```text
node = subnet / zone
edge = communication policy or firewall state
```

第二阶段再扩展到 host-subnet graph：

```text
host → subnet → subnet → host
```

主要困难：

- CAGE4 的完整 host-level 通信图未必直接暴露；
- 静态拓扑、当前防火墙状态、动态流量图需要区分；
- 默认 CAGE4 拓扑较固定，必须设计扰动实验才能体现 GNN/GAT 价值；
- GAT attention 不等于真实解释性，不能直接当作审计证据；
- 多层 GNN 可能存在 over-smoothing 和 over-squashing；
- GNN/GAT 不能单独解决红方策略变化、部分可观测和奖励变化问题。

### 6.3 Hierarchical MARL Policy

H-MARL 用于降低复杂动作空间和长期任务决策难度。

高层策略选择防御意图：

```text
z_i ∈ {Monitor, Investigate, Recover, ControlTraffic, Deceive, Stabilize}
```

低层策略在高层意图条件下选择具体动作：

```text
a_i = (action_type_i, target_entity_i)
```

例如：

- `Investigate` 对应 Analyse、Monitor；
- `Recover` 对应 Remove、Restore；
- `ControlTraffic` 对应 BlockTrafficZone、AllowTrafficZone；
- `Deceive` 对应 DeployDecoy；
- `Stabilize` 对应 Sleep 或低风险保守动作。

训练范式建议采用 CTDE：

- actor 只使用本地可观测子图和消息；
- critic 训练时可以使用更丰富的全局图信息；
- 执行时保持去中心化。

受 GFED 中“共享表示层 + 个性化决策层”思想启发，H-MARL policy 可以采用以下参数结构：

```text
shared graph/entity encoder
    → agent-specific intent head
    → agent-specific action-type head
    → agent-specific target-entity head
```

其中 shared encoder 学习攻击传播、业务依赖和拓扑结构等通用特征；agent-specific heads 保留不同 blue agent 的职责差异、权限差异和任务阶段偏好。该设计比所有 agent 完全共享参数更适合 CAGE4，因为 `blue_agent_4` 等 agent 的覆盖范围和动作责任并不完全同构。

### 6.4 Graph-Constrained Conflict Mediator

conflict_mediator 是本项目最值得深化的创新抓手。

它不应仅仅是规则后处理器，而应升级为：

**Graph-Constrained Joint Action Mediation Layer**

中文可称为：

**图约束联合动作仲裁层**

它接收每个蓝方 agent 的候选动作：

```text
a_i = (intent_i, action_type_i, target_entity_i)
```

以及当前图状态：

```text
G_t = (hosts, subnets, traffic_edges, mission_phase, alerts, action_masks)
```

然后输出经过协调后的联合动作：

```text
a'_B = M(G_t, a_1, ..., a_n)
```

可以将其建模为动作可行域投影：

```text
a'_B ∈ A_feasible(s_t)
```

也可以建模为约束优化。为体现内部协调层，目标函数不应只追求每个 agent 的局部动作分数，还应综合安全收益、业务损伤、冲突惩罚和任务偏好：

```text
maximize    security_gain(a'_B, G_t)
            + coordination_bonus(a'_B)
            + mission_phase_bonus(a'_B, Phi)
            + agent_preference_bonus(a'_B, Phi)
            - business_disruption_cost(a'_B, G_t)
            - conflict_penalty(a'_B)
            - invalid_action_penalty(a'_B)
            - redundant_action_penalty(a'_B)

subject to  action_mask constraints
            no contradictory firewall actions
            restore budget constraints
            mission-critical communication constraints
            per-agent authority constraints
```

MVP 阶段建议处理以下冲突：

- 无效动作：`action_mask=False`；
- 防火墙冲突：同一通信边同时 Block 和 Allow；
- 恢复过载：同一 subnet 短时间内多个 Restore；
- 重复响应：多个 agent 重复 Analyse 低收益目标；
- 任务阶段冲突：关键阶段错误阻断高优先级 zone 的业务通信；
- 意图冲突：同一实体上同时出现 Recover、Deceive、ControlTraffic 的相互抵消动作。

后续可将 mediator 分三步升级：

1. 规则型 mediator；
2. 基于 top-k 候选动作的评分型 mediator；
3. 可学习 mediator。

### 6.5 Mission-aware Preference Modeling

该模块借鉴 GFED/APT 论文中 “willingness” 对防御者内部差异的刻画，但在 CAGE4 中不直接建模为资源投入意愿，而是建模为任务感知、区域感知和动作风险感知的偏好。

可定义每个 blue agent 的偏好向量：

```text
phi_i(t) = (
    responsible_zones,
    mission_phase,
    zone_priority,
    action_authority,
    business_disruption_tolerance,
    response_aggressiveness,
    recent_conflict_history
)
```

该偏好向量可以用于三个位置：

1. **policy input**：作为 actor 的本地特征，帮助 agent 在不同任务阶段调整 intent；
2. **critic input**：作为 CTDE critic 的全局上下文，帮助估计联合动作对业务和安全的长期影响；
3. **mediator scoring**：作为仲裁层的权重来源，用于决定是否允许 BlockTraffic、Restore、DeployDecoy 等高风险动作。

可进一步设计 group-aware 机制：

- 按负责 zone 或 subnet-level graph proximity 分组；
- 按 mission phase 中的关键业务区域分组；
- 按动作权限和职责范围分组；
- 按历史冲突模式分组。

该机制的目标不是引入联邦学习本身，而是保留 GFED 中“相似偏好局部协同、异质偏好个性化决策”的思想，使蓝方协同不被过度简化为完全同质的共享策略。

### 6.6 Counterfactual Coordination Attribution

作为增强创新点，可以利用 mediator 日志进行反事实协同归因。

每一步记录：

```text
原始联合动作 a_B
仲裁后动作 a'_B
被修改的 agent
修改原因
涉及实体和通信边
最终 reward / business loss
```

可进一步分析：

- 哪个 agent 的动作对团队收益贡献最大；
- mediator 减少了多少业务损伤；
- 某次 Block、Restore、DeployDecoy 是否真正有效；
- 哪些冲突模式最常导致性能下降。

该模块可提升方法可解释性，并与合作 MARL 中的反事实信用分配思想衔接。

## 7. 拓扑设置

拓扑设计应遵循“先官方默认，后可控扰动”的原则。

### 7.1 基础拓扑

第一阶段使用 CAGE4 默认企业网络拓扑：

- Deployed Network A；
- Deployed Network B；
- HQ Network；
- Contractor Network；
- 各网络内部包含 Restricted Zone、Operational Zone、Public Access Zone、Admin Zone、Office Network 等。

第一阶段不建议大改 CAGE4 网络结构。

### 7.2 图建模层级

建议分两级：

```text
subnet-level graph
host-subnet graph
```

MVP 优先使用 subnet-level graph，因为 CAGE4 的通信策略和 firewall 动作天然是 zone/subnet 级别。

### 7.3 拓扑扰动

用于泛化测试的拓扑扰动包括：

- host 数量变化；
- host 顺序扰动；
- service 分布扰动；
- communication-policy edge 扰动；
- mission-critical zone 权重扰动；
- 后续可考虑新增或删除辅助 subnet。

推荐实验拓扑：

```text
T0 = CAGE4 default enterprise topology
T1 = T0 + host count randomization
T2 = T0 + host order perturbation
T3 = T0 + service distribution perturbation
T4 = T0 + communication-policy edge perturbation
T5 = T0 + mission priority perturbation
```

## 8. 攻击方设置

攻击方设置应遵循“先官方 FSM，后多红方分布”的原则。

### 8.1 基础红方

第一阶段建议使用官方有限状态机红方作为主要训练红方：

```text
R1 = FiniteStateRedAgent
```

随机红方仅用于 smoke test：

```text
R0 = RandomSelectRedAgent
```

### 8.2 泛化红方

后续建议构造以下红方分布：

```text
R2 = Discovery-focused Red
R3 = Stealthy Red
R4 = Aggressive / Impact Red
```

设置思路：

- Discovery-focused Red 强化侦察和横向扩散；
- Stealthy Red 降低告警强度、延迟 impact；
- Aggressive / Impact Red 提高快速利用、提权和破坏动作比例。

训练与测试建议：

```text
训练：R1 + R2 + 少量 R4
验证：R1/R2/R4 不同随机种子
测试：R3 + 更强 R4 + 混合 red strategy distribution
```

第一阶段不建议直接做自适应红方或 self-play。

## 9. 实验对比与消融

项目应至少包含以下对比组：

```text
RandomMasked
RuleBaseline
IPPO
MAPPO
H-MARL
H-MARL + conflict_mediator
Entity-HMARL
Graph Entity-HMARL
Graph Entity-HMARL + conflict_mediator
Graph Entity-HMARL + mission-aware mediator
Graph Entity-HMARL + shared encoder / personalized heads
```

关键消融包括：

- 是否使用 entity interface；
- 是否使用 GNN/GAT；
- 是否使用分层策略；
- 是否使用 mediator；
- mediator 是规则型、评分型还是可学习型；
- 是否使用 mission-aware / zone-aware preference；
- 是否使用 shared encoder + personalized agent heads；
- 是否使用 group-aware 局部协同机制；
- 是否使用结构化动作头；
- 是否使用 8-bit 结构化通信；
- 是否使用反事实协同归因。

建议增加三组敏感性实验，以吸收 GFED/APT 论文中关于意愿权重和攻击强度变化的实验启发：

1. **mediator 权重敏感性**  
   调整 `business_disruption_cost`、`conflict_penalty`、`mission_phase_bonus`、`agent_preference_bonus` 的权重，观察安全收益与业务损伤之间的折中。

2. **个性化程度敏感性**  
   比较 `fully shared policy`、`shared encoder + personalized heads`、`independent heads` 三种结构，验证个性化是否能减少负迁移并提升异质 agent 协同。

3. **内部冲突压力测试**  
   构造更容易触发重复 Analyse、Restore 过载、防火墙冲突和关键业务误阻断的场景，专门评估 mediator 是否真的改善内部协调，而不是只提高平均 return。

## 10. 评价指标

不应只看 episode return，还应建立网络防御和协同相关指标。

建议指标包括：

- episode return；
- green availability；
- business disruption；
- red impact count；
- compromised host count；
- clean host ratio；
- invalid action rate；
- redundant action rate；
- conflict rate；
- mediator intervention rate；
- phase-specific return；
- critical zone service disruption；
- mission preference violation rate；
- preference-weighted action cost；
- generalization gap；
- training sample efficiency；
- action deviation cost。

其中，泛化能力重点看：

```text
generalization_gap = train_scenario_performance - unseen_scenario_performance
```

## 11. 实施路线

### 阶段 0：环境安装与 smoke test

目标：

- 克隆 CAGE4；
- 安装依赖；
- 运行官方测试；
- 完成 reset/step 最小脚本；
- 打印 observation、action mask、action labels。

产出：

- `scripts/smoke_cage4.py`
- `docs/02_cage4_interface/cage4_interface_notes.md`

### 阶段 1：规则基线

目标：

- 实现 RandomMaskedAgent；
- 实现 Sleep/Monitor baseline；
- 实现简单 RuleBaseline；
- 建立 episode 日志和指标统计。

### 阶段 2：Flat MARL 基线

目标：

- 实现 IPPO；
- 实现 MAPPO；
- 保证 action mask 正确使用；
- 建立训练曲线和初步评估流程。

### 阶段 3：H-MARL MVP

目标：

- 实现高层 intent policy；
- 实现低层 sub-policy；
- 完成 Flat MAPPO 与 H-MARL 对比。

### 阶段 4：Conflict Mediator MVP

目标：

- 实现规则型 conflict_mediator；
- 输出 conflict log；
- 做 `H-MARL` vs `H-MARL + mediator` 消融。

### 阶段 5：Entity-lite Interface

目标：

- 将 flat observation 重组为实体表；
- 建立 host/subnet/edge/action label 映射；
- 实现结构化动作到 CAGE4 action index 的 adapter。

### 阶段 6：GNN/GAT Encoder

目标：

- 实现 subnet-level GAT；
- 后续扩展 host-subnet graph；
- 做拓扑扰动泛化测试。

当前实现状态（2026-05-28 更新）：

- subnet-level 图输入由 `envs/graph_builder.py` 生成（node dim=5，edge dim=3），并已在 Graph-HMARL 主线中用于 `graph_mode=dynamic/static/entity_lite` 对照；
- 图编码器位于 `models/graph_encoders.py`：默认 `SimpleGraphEncoder`（轻量 message passing），并提供可选 `GATGraphEncoder`（multi-head attention）作为后续拓扑归纳偏置对照入口；
- `GraphHierarchicalActorCritic` 支持 `graph_encoder=simple/gat`；训练脚本会将 `graph_encoder/graph_heads/graph_rounds` 写入 checkpoint，评估脚本会从 checkpoint 恢复对应结构。

### 阶段 7：Graph Entity-HMARL

目标：

- 将 entity interface、GNN/GAT、H-MARL 和 mediator 集成；
- 完成主要实验和消融；
- 评估多拓扑、多红方、多任务阶段下的泛化能力。

### 阶段 8：Mission-aware Personalization

目标：

- 实现 `phi_i(t)` 任务偏好向量；
- 实现 shared graph/entity encoder + personalized heads；
- 将 mission-aware preference 接入 mediator scoring；
- 完成个性化程度、mediator 权重和内部冲突压力测试。

### 阶段 9：论文与开题回填

目标：

- 整理方法描述；
- 整理理论模型；
- 输出实验结果表格；
- 回填开题中的研究内容、技术路线和创新点。

## 12. 创新点总结

本项目的创新不在于单独使用 GNN、单独使用 H-MARL，或单独使用 CAGE4，而在于形成一个面向自主网络防御的完整协同框架。

核心创新点包括：

1. **图实体化 CAGE4 表示机制**  
   将动态变化的主机、子网、通信边、蓝方角色和任务阶段建模为实体图，缓解固定向量编码在动态网络环境中的泛化不足。

2. **Entity-based action space 与结构化动作解码**  
   将动作从固定编号转换为 `(action_type, target_entity)`，提升跨节点数量和节点排列变化下的动作泛化能力。

3. **GNN/GAT 增强的拓扑策略表示**  
   通过图结构编码攻击传播路径、通信策略和防火墙状态，增强跨拓扑结构的泛化能力。

4. **分层多智能体协同防御策略**  
   通过高层 intent 和低层实体动作将复杂防御任务分解，提升学习稳定性和策略可解释性。

5. **图约束联合动作仲裁机制**  
   通过 conflict_mediator 将多智能体独立动作投影到满足业务连续性和协同一致性的可行联合动作空间。

6. **任务感知偏好与个性化协同机制**  
   借鉴两层攻防博弈中对防御者内部差异的建模思想，将 CAGE4 中的 mission phase、zone priority、动作权限和业务损伤容忍度显式表示为 agent/zone 级偏好，并通过个性化策略头与 mediator 评分机制参与决策。

7. **面向泛化能力的实验协议**  
   系统评估节点数量、节点顺序、服务分布、通信边、任务阶段和红方策略变化下的策略稳定性。

如果完整实现至 `Graph Entity-HMARL + Graph-Constrained Mediator + Mission-aware Personalization + 泛化实验协议`，该方案具有中高到高水平的创新强度，足以支撑博士开题和后续论文工作。

### 12.1 与 GFED/APT 工作的创新性比较定位

GFED/APT 论文的核心贡献是将云环境 APT 防御建模为两层资源竞争问题：外层是攻击者与防御者之间的零和资源对抗，内层是防御者之间由资源投入意愿差异导致的协作-竞争关系；算法上采用 willingness-aware grouping、部分共享的 federated DDQN 和个性化决策层来平衡全局防御收益与个体资源偏好。

该思路对本项目的启发主要在于：自主网络防御不能只把蓝方视为完全同质的共享奖励团队，还应显式建模蓝方内部的局部职责、业务约束、动作权限和协同冲突。对应到 CAGE4，本项目不应直接照搬 Colonel Blotto 资源胜负模型，也不必强行采用 federated learning；更合适的吸收方式是：

- 将 GFED 的 `willingness` 转化为 CAGE4 的 `mission-aware / zone-aware preference`；
- 将 GFED 的“共享表示 + 个性化决策”转化为 `shared graph/entity encoder + personalized agent heads`；
- 将 GFED 的内部博弈视角转化为 `Graph-Constrained Conflict Mediator` 的理论依据；
- 将 GFED 的攻击强度与意愿权重敏感性实验转化为 CAGE4 中的红方分布、任务阶段和 mediator 权重敏感性实验。

两者创新性对比如下：

| 维度 | GFED/APT 论文 | 本项目方案 |
| --- | --- | --- |
| 问题场景 | 云环境 APT 资源竞争，抽象程度较高 | CAGE4 自主网络防御，包含红/蓝/绿、业务可用性和局部观测 |
| 核心建模 | 外部攻防零和博弈 + 内部防御者意愿竞争 | 图结构约束分层部分可观测随机博弈 + 内部协同仲裁 |
| 方法机制 | DDQN + 意愿分组 + 个性化联邦聚合 | Entity action + GNN/GAT + H-MARL + mission-aware mediator |
| 创新性质 | 完整论文中的增量组合创新 | 高潜力系统创新，但需要实验验证 |
| 最大亮点 | 显式建模防御者资源投入意愿 | 动态图实体表示、拓扑泛化、分层动作和联合动作仲裁闭环 |
| 主要风险 | 仿真偏简化、强基线不足、隐私论证偏弱 | 实现复杂、训练不稳定、mediator 可能被视为规则工程 |

因此，本项目相对于 GFED/APT 论文的优势在于场景更真实、方法闭环更完整、泛化实验空间更大；弱点在于当前仍处于方案阶段，必须通过强基线、消融实验和未见拓扑/红方测试证明每个模块的实际贡献。

## 13. 主要风险与控制策略

| 风险 | 影响 | 控制策略 |
| --- | --- | --- |
| CAGE4 安装和依赖复杂 | 影响开发启动 | 使用系统已有 conda 环境 `cc4`，并通过 `PYTHONPATH=/home/waylandlee/cc4` 引用源码 |
| observation 反解析困难 | 影响 entity interface | 先做 Entity-lite，不直接做完整异构图 |
| GNN 优势不明显 | 影响创新验证 | 设计拓扑扰动和泛化测试 |
| H-MARL 训练不稳定 | 影响实验进度 | 先做 IPPO/MAPPO 和规则基线 |
| mediator 被认为是规则工程 | 影响创新性 | 升级为评分型或可学习图约束仲裁层 |
| mission-aware preference 被认为是手工调参 | 影响理论贡献 | 将偏好作为可消融、可学习或可从任务阶段推导的模块，并报告权重敏感性 |
| 直接照搬 GFED 资源博弈不适配 CAGE4 | 造成模型牵强 | 只吸收两层博弈和个性化协同思想，不使用服务器资源胜负假设 |
| 红方变化导致策略崩溃 | 影响泛化结果 | 使用多红方训练和未见红方测试 |
| 使用 TrueState 造成信息泄漏 | 影响实验可信性 | actor 严格使用局部观测，critic 才可使用训练期全局信息 |

## 14. 推荐项目目录

当前建议目录如下：

```text
/home/waylandlee/research-proposal/
  research-proposal/
    # 开题/论文材料
  cage4-eahmarl/
    configs/
    docs/
    scripts/
    src/cage4_eahmarl/
      envs/
      mediators/
      models/
      training/
    tests/
  # CAGE4 源码位于 /home/waylandlee/cc4，由本项目通过 PYTHONPATH 引用
```

先使用系统中已存在的 conda 环境：

```text
cc4
```

激活方式：

```bash
source /home/waylandlee/miniconda3/etc/profile.d/conda.sh
conda activate cc4
export PYTHONPATH=/home/waylandlee/cc4:${PYTHONPATH}
```

## 15. 后续最优先任务

下一步最应该完成：

1. 使用系统中的 `cc4` 环境；
2. 通过 `PYTHONPATH=/home/waylandlee/cc4` 引用现有 CAGE4 源码；
3. 写 `scripts/smoke_cage4.py`；
4. 打印并记录每个 blue agent 的 observation、action labels、action mask 和 message；
5. 形成 `docs/cage4_interface_notes.md`；
6. 在此基础上设计 entity interface 和 conflict_mediator 的第一版数据结构；
7. 同步设计 `phi_i(t)` 任务偏好字段，至少包含负责 zone、mission phase、动作权限和业务损伤风险。

完成这一步后，项目就可以从概念设计进入具体代码验证阶段。

## 16. 参考资料

- CAGE Challenge 4 GitHub: https://github.com/cage-challenge/cage-challenge-4
- CAGE Challenge 4 Documentation: https://cage-challenge.github.io/cage-challenge-4/pages/
- BlueFixedActionWrapper Reference: https://cage-challenge.github.io/cage-challenge-4/pages/reference/wrappers/BlueFixedActionWrapper/
- Hierarchical Multi-agent Reinforcement Learning for Cyber Network Defense: https://arxiv.org/abs/2410.17351
- Entity-based Reinforcement Learning for Autonomous Cyber Defence: https://arxiv.org/abs/2410.17647
- Counterfactual Multi-Agent Policy Gradients: https://www.cs.ox.ac.uk/people/shimon.whiteson/pubs/foersteraaai18.pdf
- A Two-Layer Game Framework with Group Federated Reinforcement Learning for APT Defense in Cloud Environments: local manuscript `/mnt/c/Users/waylandlee/Desktop/TDSC-2026-04-1654_Proof_hi.pdf`
