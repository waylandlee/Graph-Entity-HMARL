# M8 主线详解：给第一次接触本项目的读者

## 0. 这份文档解决什么问题

这份文档面向**从未了解过 CAGE4 Graph Entity-HMARL 项目的人**，用尽量完整但不依赖历史上下文的方式解释 M8 主线：它要解决什么问题、方法由哪些模块组成、为什么最后选择 dynamic personalized Graph-HMARL、做过哪些实验、哪些结论可以写进论文、哪些结论不能写，以及它和 KEEP 强基线严格对齐后的真实边界。

一句话概括 M8：

> M8 是一个面向 CAGE Challenge 4 多蓝方智能体网络防御任务的 Graph-HMARL 主线。它把防御任务拆成“图实体状态表示 + 分层 intent/action 决策 + personalized 多智能体角色分工 + mission-aware preference/safety 约束 + responsibility tie-break 修复”，目标是获得安全稳定、可诊断的防御策略。M8 在项目内部短预算实验中相对 flat/shared/baseline 有稳定优势，但在严格 KEEP-style 100×500 reward 对齐后，性能明显弱于 KEEP，因此不能定位为 SOTA 性能方法。

---

## 1. 项目背景：CAGE4 和本项目想做什么

CAGE Challenge 4 是一个 autonomous cyber defence 场景。环境中有多个 blue agents 需要保护企业网络，面对 red agent 的攻击和 green/background activity。Blue agents 可以执行 Analyse、Remove、Restore、DeployDecoy、Sleep、Block/Allow traffic 等动作。任务难点包括：

1. **多智能体协同**：多个 blue agents 同时行动，动作可能重复、冲突或互相抵消。
2. **动作空间结构复杂**：很多动作有 host、subnet、traffic edge 等目标，盲目探索会产生无效动作或低效动作。
3. **mission-critical traffic 约束**：防御不能随意阻断关键业务流量，否则虽然看似安全，实际上破坏业务连续性。
4. **奖励稀疏且负分为主**：return 越接近 0 越好，负分越大表示防御表现越差。
5. **泛化和稳定性难**：同一方法可能在 default 场景表现尚可，但在 mission preference shift 或 true unseen eval seeds 下退化。

本项目从早期 M1-M7 逐步搭建 CAGE4 接口、baseline、MAPPO/H-MARL、Graph-HMARL、preference loss、mediator、targeted diagnostics。M8 是在 M7 v3 已经通过 Go 判定之后，对 Graph-HMARL 主线进行论文级候选冻结、消融筛选和结果边界整理的阶段。

---

## 2. M8 主线到底是什么

M8 最终冻结的主线是：

```text
Graph-HMARL dynamic personalized
+ history_soft preference loss
+ responsibility intent selection
+ intent_tiebreak_margin = 0.07
+ rule mediator / preference guard
+ simple graph encoder
```

可以拆成六个核心部分。

### 2.1 Graph-HMARL：图实体分层多智能体强化学习

M8 不是直接使用 flat MAPPO 从原始观测到动作，而是引入 Graph-HMARL：

- **Graph**：将 CAGE4 网络状态抽象成与 subnet、host、traffic relation、blue responsibility 等相关的图实体表示。
- **H-MARL**：策略不是只输出 primitive action，而是先有高层 intent，再选择具体动作。
- **MARL**：多个 blue agents 各自决策，但共享环境和任务目标。

M8 选择图结构的原因是：CAGE4 的动作和观测天然具有网络拓扑、host/subnet、traffic edge 和 mission preference 结构。直接 flat policy 容易学到不稳定或不可解释的动作分布。

### 2.2 dynamic graph mode

M8 中比较过 entity-lite、static、dynamic 等 graph mode。

最终保留的是 **dynamic graph**，原因不是它在所有场景 return 都最高，而是它在多个实验里表现得更均衡：

- true unseen gap 更可控；
- failure rows 更少；
- mission critical block 与 mediator intervention 更稳定；
- 不像 entity-lite 那样在部分 unseen 场景出现明显退化。

因此，dynamic 的定位是：

> 当前最稳健主线，而不是所有单场景最高 return 模块。

### 2.3 personalized heads

M8 保留 personalized heads，删除 shared-head 作为主线。

原因是 targeted 和 compact 实验反复显示：shared head 容易出现 intent collapse。也就是说，多个 agent 的高层 intent 选择趋于单一或僵化，协同角色不清楚，甚至出现 mission critical block。

personalized heads 的意义是让不同 blue agents 能形成更清楚的角色分工，例如：

- 有的 agent 更偏 recovery/remove；
- 有的 agent 更偏 traffic control；
- 有的 agent 更偏 investigate/monitor；
- 有的 agent 保持 stabilize/sleep。

需要注意：M8 的 personalized 不等于每个 agent 内部都有丰富切换；实验中仍有多个 agent 的 per-agent intent top1 share 较高。更稳妥的表述是：

> personalized heads 改善了跨 agent 的 responsibility 分工，降低 shared-head collapse 风险。

### 2.4 history_soft preference loss

M8 使用 `history_soft` preference mode 和 preference loss。它的作用是把 mission preference、traffic risk、action preference 等约束以软惩罚/训练信号方式注入策略，而不是简单硬封锁所有高风险动作。

早期硬 guard 虽然能避免部分危险动作，但会带来动作替代代价，例如把 Block/Restore/Allow 替换成低效动作。M8 使用 history_soft 的目标是：

- 保留 safety 约束；
- 避免过度硬规则导致策略无法学习；
- 让高风险动作在训练和选择中被惩罚，但不完全破坏动作空间。

### 2.5 responsibility intent selection 与 tie-break margin 0.07

这是 M8 最关键也最容易被误解的模块。

M7/M8 过程中发现：即使 intent probability entropy 很高，deterministic argmax evaluation 仍可能只选少数 intent，导致 selected-intent entropy 低。这说明 soft probability 看起来多样，但最终执行动作可能 collapse。

M8 引入 `responsibility` intent selection 和固定 margin tie-break：

```text
intent_selection_mode = responsibility
intent_tiebreak_margin = 0.07
```

含义是：当多个 intent 的得分接近时，不简单取 argmax，而根据 agent responsibility 做 deterministic tie-break，使不同 agent 更容易落到各自责任相关的 intent 上。

这个机制的价值：

- 修复 seed703 deterministic argmax intent entropy 低的问题；
- 提升 selected intent entropy；
- 降低 shared/collapse 风险；
- 在 targeted sweep 中 margin 0.03/0.07/0.12 都有效，最终冻结 0.07。

它的边界也必须写清楚：

> responsibility tie-break 是 evaluation-time deterministic selection repair，不是训练期学到的 communication/router，也不是完全 learned coordination mechanism。

这也是为什么后续 M9 尝试 Learnable Responsibility Router，但 LRR 没有超过 fixed tie-break。

### 2.6 rule mediator 与 safety diagnostics

M8 保留 rule mediator / preference guard 作为 safety backstop，重点监控：

- invalid action rate；
- mission critical block rate；
- mediator intervention rate；
- preference violation；
- traffic conflict；
- tiebreak overuse；
- intent collapse。

M8 的一个强项是 diagnostics 很完整：不仅看 return，还看 failure case 类型、intent distribution、per-agent intent entropy、traffic-control action rate、action distribution 等。这使得 M8 很适合做机制分析和失败边界解释。

---

### 2.7 核心执行链路：从 CAGE4 观测到最终动作

如果把 M8 当成一个可执行系统，而不是几个名词的组合，它的核心链路可以按下面顺序理解：

```text
CAGE4 BlueEnterpriseWrapper
→ per-agent flat observation + action_mask + action_labels
→ observation_schema.py 拆分 mission / subnet block / messages
→ entity_interface.py 构造 Agent / Subnet / Host / TrafficEdge 实体
→ graph_builder.py 构造 subnet-level EntityGraph
→ GraphHierarchicalActorCritic 编码 obs_h、preference_h、graph_h
→ personalized intent head 产生 6 类 intent logits
→ responsibility tie-break 在近似并列 intent 中选择执行 intent
→ ActionCatalog.intent_mask 把 intent 映射到可选动作类型
→ history_soft preference penalty 调整候选动作分数
→ rule mediator / preference guard 做安全兜底与日志记录
→ 输出最终 CAGE4 primitive action
```

这条链路说明 M8 不是“一个普通 PPO policy 换了个名字”，而是把 CAGE4 的原始接口分成三层结构：

1. **接口解析层**：把原始 flat observation、action label、action mask 解析成可诊断字段；
2. **结构表达层**：把 subnet、host alert、traffic edge、mission priority、agent responsibility 组织成图和 preference；
3. **分层决策层**：先选择高层 intent，再在 intent 允许的动作集合内选择具体动作，并由 safety/preference 模块修正风险动作。

因此，新读者理解 M8 时不要只看最终 return，还要看它是否实现了三个目标：

- 防御动作是否合法、安全；
- 多个 blue agents 是否形成可解释分工；
- 图结构、preference、intent 分层是否真的改变了决策分布。

### 2.8 输入层：observation schema 与 action catalog

CAGE4 wrapper 给每个 blue agent 一个 flat observation。M8 显式解析这个 observation，而不是把它完全当黑箱向量处理。

每个 observation 包含：

- `mission_phase`：1 个标量，表示当前任务阶段；
- `subnet_blocks`：每个负责 subnet 一个 block；
- `messages`：32 bit，表示其他 blue agents 的通信消息拼接结果。

单个 subnet block 的长度是：

```text
9 维 subnet_one_hot
+ 9 维 blocked_subnets
+ 9 维 comms_policy
+ 16 维 malicious_processes
+ 16 维 network_connections
= 59 维
```

因此普通 agent 的 observation 长度是：

```text
1 + 1 × 59 + 32 = 92
```

而 `blue_agent_4` 负责 3 个 subnet block，所以 observation 长度是：

```text
1 + 3 × 59 + 32 = 210
```

动作侧也有同样的异质性：普通 agent 的动作空间大小为 82，`blue_agent_4` 的动作空间大小为 242。M8 通过 `ActionCatalog` 把 CAGE4 的 action label 解析为结构化动作：

- host 动作：`Analyse`、`Remove`、`Restore`、`DeployDecoy`；
- traffic 动作：`BlockTrafficZone`、`AllowTrafficZone`；
- global 动作：`Sleep`、`Monitor`。

这一步很重要，因为没有结构化动作目录，就很难解释“某个 intent 为什么只能选某些动作”，也很难统计 invalid action、mission-critical block、traffic conflict 等安全指标。

### 2.9 图表示层：dynamic subnet graph 到底编码什么

M8 主线使用 `dynamic` subnet graph。它不是完整异构知识图，而是一个轻量、稳定、可复现的 subnet-level graph。

在 `dynamic/static/entity_lite` 这条 M8 主线中：

- **节点**：subnet；
- **边**：traffic relation / traffic edge；
- **节点特征**包括：
  1. 该 subnet 是否由当前 agent 负责；
  2. mission priority；
  3. blocked subnet 状态摘要；
  4. comms policy 摘要；
  5. host alert 摘要；
- **边特征**包括：
  1. intended allowed；
  2. currently blocked；
  3. mission critical。

三个 graph mode 的区别可以这样理解：

| Graph mode | 保留拓扑 | 保留动态阻断/告警 | 边含义 | 论文中角色 |
| --- | --- | --- | --- | --- |
| `dynamic` | 是 | 是 | 真实 traffic edge | M8 主线 |
| `static` | 是 | 否 | 真实 traffic edge，但动态阻断清零 | 拓扑-only 对照 |
| `entity_lite` | 弱，仅 self-loop | 否 | self-loop | 强消融 / 低信息图对照 |

M8 最终保留 dynamic，不是因为它在每个单独场景都最高，而是因为它在 default、mission shift、true unseen 与 failure diagnostics 之间最均衡。特别是 paper table confirm 中 dynamic 的 failure rows 为 0，而 entity-lite 虽然某些场景 return 接近甚至局部更强，但 true unseen 和 failure rows 更差。

### 2.10 graph mode 详细解释：dynamic、static、entity_lite 分别是什么

M8 文档中反复出现的 **graph mode**，指的是：

> 如何把 CAGE4 当前观测转换成图结构输入给 Graph-HMARL policy。

它和 **graph encoder** 不是同一个概念：

| 概念 | 作用 | M8 中例子 |
| --- | --- | --- |
| `graph_mode` | 决定图怎么构造、保留哪些环境信息 | `dynamic`, `static`, `entity_lite` |
| `graph_encoder` | 决定构造好的图怎么被神经网络编码 | `simple`, `gat` |

因此，M8 最终主线可以更精确地写成：

```text
graph_mode = dynamic
graph_encoder = simple
```

而不是笼统地说“用了图神经网络”。

#### 2.10.1 dynamic graph mode

`dynamic` 是 M8 最终采用的主线 graph mode。

它构造的是 subnet-level traffic graph：

- **node = subnet**；
- **edge = subnet 之间的 traffic relation**。

每个 subnet 节点包含：

```text
[
  owned_by_agent,
  mission_priority,
  blocked_feature,
  comms_feature,
  alert_feature
]
```

含义分别是：

1. 当前 subnet 是否由该 blue agent 负责；
2. 该 subnet 在当前 mission phase 下的重要性；
3. 当前 blocked subnet 状态摘要；
4. 当前通信策略状态摘要；
5. 当前 host alert 摘要。

每条 traffic edge 包含：

```text
[
  intended_allowed,
  currently_blocked,
  mission_critical
]
```

含义分别是：

1. 这条通信是否按任务语义本应允许；
2. 当前是否已经被阻断；
3. 这条通信是否 mission-critical。

它叫 `dynamic`，是因为这些特征会随 episode step 改变：告警、阻断状态、通信策略和 traffic edge 的当前状态都可能变化。换句话说，dynamic graph 不只是“网络拓扑图”，而是“拓扑 + 当前安全态势 + 当前业务连通性风险”。

M8 选择 dynamic 的原因是：它在 default、mission shift、true unseen 与 failure diagnostics 之间最均衡。它不一定在每个单场景 return 上都最高，但在 paper table confirm 中 failure rows 为 0，true unseen 退化也比 entity-lite 更可控。

#### 2.10.2 static graph mode

`static` 仍然保留 subnet 和 traffic edge 拓扑，但会去掉动态状态。

它保留：

- subnet 节点；
- traffic edge；
- intended allowed；
- mission-critical 关系；
- 基本网络结构。

它清零或弱化：

```text
blocked_feature = 0
comms_feature = 0
alert_feature = 0
currently_blocked = 0
```

所以 static 的作用是做 **topology-only 对照**。它回答的问题是：

> 如果只给模型网络拓扑和相对静态的 mission/traffic 关系，不给它当前告警、当前阻断和当前通信状态，Graph-HMARL 还能学到多少？

M8 中 static 有一定诊断价值，但没有进入最终主线。原因是网络防御是强动态任务，只看静态拓扑不足以稳定处理实时 compromise、traffic block 和 mission preference shift。

#### 2.10.3 entity_lite graph mode

`entity_lite` 是更弱的低信息图消融。

它仍然以 subnet 为节点，但边基本退化为 self-loop，同时也不保留动态阻断、通信策略和告警特征。可以把它理解成：

```text
entity_lite = 弱 subnet identity / responsibility signal + self-loop
```

它的作用是回答：

> 如果不提供完整 traffic topology，也不提供动态安全态势，只保留很弱的实体图，模型表现会怎样？

M8 结果显示 entity_lite 并不弱到完全不可用。它在一些 default 场景中 return 接近 dynamic，甚至局部表现很强。因此它是一个“强消融”，不是无意义 baseline。

但 entity_lite 的主要问题是：

- true unseen 场景退化更明显；
- paper table confirm 中出现 6 行 failure；
- 它缺少真实 traffic edge 和动态态势，解释 mission-critical traffic 决策时证据更弱。

所以 M8 把 entity_lite 定位为：

> 强消融 / 低信息图对照，而不是最终主线。

#### 2.10.4 三种 graph mode 的直观对比

| Graph mode | 是否保留 subnet 拓扑 | 是否保留 traffic edge | 是否保留动态告警/阻断 | 直观解释 | M8 角色 |
| --- | --- | --- | --- | --- | --- |
| `dynamic` | 是 | 是 | 是 | 拓扑 + 当前安全态势 + 当前 traffic risk | 最终主线 |
| `static` | 是 | 是 | 否 | 只看拓扑和相对静态的 mission/traffic 关系 | topology-only 对照 |
| `entity_lite` | 弱 | 基本否，主要 self-loop | 否 | 低信息实体图，只保留很弱的责任/实体信号 | 强消融 |

最简化理解是：

```text
dynamic     = 拓扑 + 当前状态 + traffic risk
static      = 拓扑，但不看当前状态
entity_lite = 弱实体图，基本不看真实 traffic 动态
```

#### 2.10.5 graph mode 在 M8 中的论文意义

M8 引入 graph mode 的核心意义不是“为了使用更复杂 GNN”，而是让 policy 显式看到 CAGE4 防御任务的结构：

1. 哪些 subnet 由当前 agent 负责；
2. 哪些 subnet 在 mission 中更重要；
3. 哪些 subnet/host 有 alert；
4. 哪些 traffic edge 当前被阻断；
5. 哪些 traffic edge 本来应该允许；
6. 哪些阻断可能破坏 mission-critical traffic。

因此，graph mode 的本质是：

> 把 CAGE4 的 flat observation 转换为更符合网络防御结构的 subnet-traffic 图表示。

M8 当前实验支持的结论是：

> 轻量 dynamic graph abstraction 对安全稳定和泛化诊断有帮助；但现有证据不支持声称复杂图神经网络架构本身带来了主要突破。

### 2.11 图编码器：为什么主线保留 simple encoder，而不是 GAT

M8 主线使用 `SimpleGraphEncoder`。它的计算方式可以概括为：

1. 用线性层把 node features 投影到 hidden space；
2. 用线性层把 edge features 投影到 hidden space；
3. 对每条边，把源节点表示和边表示作为 message 加到目标节点；
4. 用 `index_add_` 聚合 incoming messages；
5. 经过一轮或多轮 update；
6. 对所有节点表示做 mean pooling，得到 graph-level embedding。

这是一种非常朴素的 message passing。它的优势不是结构新颖，而是：

- 不依赖 PyG/DGL 等额外库；
- 小图上稳定、可复现；
- 不容易因为注意力权重不稳定而放大 traffic-control 风险；
- 与 CAGE4 当前短预算训练更匹配。

M8 做过 GAT qualification，但 GAT 没有进入主线。原因是 GAT 在 qualification 中 default/unseen return、intent entropy 和 safety diagnostics 都没有超过 simple encoder，并出现 mission critical block / mediator intervention / intent collapse 等信号。因此在 M8 论文叙事中，不能把“更复杂 GNN”当作成功贡献；更准确的说法是：

> 当前证据支持轻量 graph abstraction，而不是支持复杂图神经网络架构创新。

### 2.12 分层决策层：intent 不是装饰，而是动作空间约束器

M8 的 intent 集合固定为 6 类：

```text
Monitor, Investigate, Recover, ControlTraffic, Deceive, Stabilize
```

每个 intent 不是自然语言标签，而是会实际约束候选动作集合：

| Intent | 允许动作类型 | 决策含义 |
| --- | --- | --- |
| `Monitor` | `Monitor` | 保守观察，不改变主机或流量状态 |
| `Investigate` | `Analyse`, `Monitor` | 对可疑 host/subnet 做分析，或在不确定时观察 |
| `Recover` | `Remove`, `Restore` | 清除恶意进程或恢复主机 |
| `ControlTraffic` | `BlockTrafficZone`, `AllowTrafficZone` | 调整 zone 间通信策略 |
| `Deceive` | `DeployDecoy` | 部署诱饵，改变攻击者观测/诱导攻击路径 |
| `Stabilize` | `Sleep`, `Monitor` | 尽量减少扰动，维持系统稳定 |

这意味着 M8 的动作选择分两步：

1. policy 先输出 intent logits；
2. 选定 intent 后，`ActionCatalog.intent_mask` 只允许该 intent 对应的动作类型参与最终动作选择。

这种设计的好处是可解释：当某个 agent 选择 `Recover`，读者能预期它只会在 `Remove/Restore` 中选；当某个 agent 选择 `ControlTraffic`，读者能重点检查它是否错误阻断 mission-critical traffic。

但它也带来风险：如果 intent 选错，后续 primitive action 再强也会被限制在错误动作族里。所以 M8 后续才需要 responsibility tie-break、preference penalty 和 diagnostics 来监控 intent collapse。

### 2.13 personalized heads：分工来自“每个 agent 的独立头”，不是共享头硬挤出来

M8 保留 personalized heads。具体实现上，`GraphHierarchicalActorCritic` 会为每个 `blue_agent_i` 建立独立的 intent head 和 action head：

```text
personal_intent_heads[agent](merged)
personal_action_heads[agent]([merged, intent_one_hot])
```

其中 `merged` 是：

```text
merged = [obs_h + preference_h, graph_h]
```

这说明每个 agent 的决策同时受三类信息影响：

- 自己的 flat observation embedding；
- mission preference embedding；
- subnet graph embedding。

shared head 的问题是所有 agent 共用同一个 intent/action 头，容易在 deterministic evaluation 中塌缩到少数 intent。personalized heads 则允许不同 agent 学到不同偏置，例如某些 agent 更偏 `Recover`，某些 agent 更偏 `ControlTraffic` 或 `Investigate`。M8 的 shared-head collapse 实验证明，shared 版本 selected-intent entropy 明显更低，并伴随 mission critical block 信号，因此不进入主线。

### 2.14 preference 与 mediator：M8 的安全性是“学习 + 约束”的混合结果

M8 的 `history_soft` preference 不是简单规则替代 RL，而是把 mission-aware 偏好注入到训练和动作选择中。它包含的信息包括：

- 当前 agent；
- mission phase；
- responsible zones；
- zone priority；
- action authority；
- business disruption tolerance；
- response aggressiveness；
- traffic control tolerance；
- critical block tolerance；
- recent conflict counts。

`history_soft` 的关键点是：它重新允许 `BlockTrafficZone/AllowTrafficZone` 等动作出现在候选集中，但对高风险动作施加软惩罚，而不是像 hard guard 那样直接禁止一大类动作。这样做的动机是避免策略被硬规则推到过度保守或动作替代失败。

同时，rule mediator / preference guard 仍然保留为安全兜底。论文中必须写清楚：

> M8 的安全性不是纯 RL 自发学出来的，而是 learned policy、preference loss、soft penalty、intent mask 和 rule mediator 共同作用的结果。

这是优点，也是边界。优点是系统更安全、更可诊断；边界是不能把所有 safety 结果都归因于 learned coordination。

### 2.15 responsibility tie-break：为什么它解决的是 deterministic execution collapse

M8 中最容易误解的是 responsibility tie-break。它不是训练一个新 router，而是在 evaluation-time deterministic intent selection 中处理“多个 intent 分数接近”的情况。

流程是：

1. 先计算 6 类 intent logits；
2. 找到 top logit；
3. 把与 top logit 差距不超过 `intent_tiebreak_margin = 0.07` 的 intent 作为候选；
4. 如果只有一个候选，就按 argmax；
5. 如果有多个候选，就根据 agent responsibility order 加一个小的责任偏置，再结合 logit score 选 intent。

固定的 agent responsibility order 是：

| Agent | Responsibility order 前几位 | 直觉含义 |
| --- | --- | --- |
| `blue_agent_0` | `Monitor`, `Investigate`, `Stabilize` | restricted A 附近偏观察/稳定 |
| `blue_agent_1` | `Recover`, `Investigate`, `Stabilize` | operational A 附近偏恢复 |
| `blue_agent_2` | `ControlTraffic`, `Monitor`, `Investigate` | restricted B 附近偏流量控制 |
| `blue_agent_3` | `Investigate`, `Stabilize`, `Monitor` | operational B 附近偏调查/稳定 |
| `blue_agent_4` | `Investigate`, `ControlTraffic`, `Monitor` | 多 subnet 覆盖 agent 偏调查与全局流量判断 |

这解释了为什么 M8 能提高 selected-intent entropy：不是因为 softmax probability 更分散，而是因为最终执行的 selected intent 在近似并列时会按 agent responsibility 分散。

但边界也很重要：

- 它不是通信协议；
- 它不是 learned responsibility router；
- 它只在 intent logits 足够接近时改变选择；
- 它修复的是 deterministic execution collapse，而不是从根本上证明策略学会复杂协同。

## 3. M8 实验拓扑详解

M8 的“拓扑”需要分三层理解：CAGE4 环境拓扑、M8 图表示拓扑、实验评价拓扑。三者不是同一个东西。

### 3.1 CAGE4 环境拓扑：5 个 blue agents 与 9 维 subnet universe

CAGE4 接口中有 5 个 blue agents：

```text
blue_agent_0, blue_agent_1, blue_agent_2, blue_agent_3, blue_agent_4
```

接口记录显示，环境使用 9 维 subnet one-hot / blocked-subnet / comms-policy 编码，因此 M8 的 observation schema 固定以 `NUM_SUBNETS = 9` 解析 subnet universe。

M8 official-style 日志中可观察到的责任子网分配为：

| Agent | Responsible subnet(s) | Observation shape | Action space size | 拓扑含义 |
| --- | --- | ---: | ---: | --- |
| `blue_agent_0` | `restricted_zone_a_subnet` | 92 | 82 | 负责 restricted A 相关局部防御 |
| `blue_agent_1` | `operational_zone_a_subnet` | 92 | 82 | 负责 operational A 相关主机恢复 |
| `blue_agent_2` | `restricted_zone_b_subnet` | 92 | 82 | 负责 restricted B 相关流量/安全控制 |
| `blue_agent_3` | `operational_zone_b_subnet` | 92 | 82 | 负责 operational B 相关观察、调查、诱骗 |
| `blue_agent_4` | `admin_network_subnet`, `office_network_subnet`, `public_access_zone_subnet` | 210 | 242 | 负责三个更广覆盖区域，观测和动作空间最大 |

因此，M8 的多智能体异质性不是人为编造的：`blue_agent_4` 天然有更长 observation 和更大 action space，因为它有 3 个 subnet blocks；其他 agent 只负责 1 个 subnet block。

### 3.2 Observation 拓扑：为什么普通 agent 是 92 维，blue_agent_4 是 210 维

每个 agent 的 observation 可以看成下面结构：

```text
mission_phase
+ subnet_block_0
+ [subnet_block_1, subnet_block_2 only for blue_agent_4]
+ messages
```

每个 subnet block 又包含：

```text
subnet_one_hot: 9
blocked_subnets: 9
comms_policy: 9
malicious_processes: 16
network_connections: 16
```

所以：

- 普通 agent：`1 + 59 + 32 = 92`；
- `blue_agent_4`：`1 + 3×59 + 32 = 210`。

这对方法设计有两个影响：

1. **不能简单假设所有 agent 完全同质**。即使 policy architecture 共享某些编码逻辑，输入语义和动作集合仍然不同。
2. **personalized heads 有合理性**。`blue_agent_4` 的角色与普通 agent 明显不同，用完全 shared head 容易压平这种异质性。

### 3.3 Action 拓扑：动作不是一个平面分类问题

CAGE4 动作空间包含不同目标类型：

- host-level：`Analyse/Remove/Restore/DeployDecoy`；
- traffic-edge-level：`BlockTrafficZone/AllowTrafficZone`；
- global：`Sleep/Monitor`。

M8 用 intent 把动作空间划分成更小的候选集合。例如：

- `Recover` 只看 `Remove/Restore`；
- `ControlTraffic` 只看 `BlockTrafficZone/AllowTrafficZone`；
- `Stabilize` 只看 `Sleep/Monitor`。

这就是 M8 “分层”的实际含义：高层 intent 决定动作族，低层 action head 再在动作族内选具体 action index。

### 3.4 Graph 拓扑：subnet node + traffic edge

M8 主线图不是直接把所有 host 都作为节点，而是采用 subnet-level graph：

```text
node = subnet
edge = traffic relation between subnets
```

每个 agent 在当前 step 会根据自己的 entity observation 构造一个 `EntityGraph`：

- `node_features`: `N × 5`；
- `edge_index`: `2 × E`；
- `edge_features`: `E × 3`；
- `node_ids`: subnet id 列表；
- `edge_ids`: `(src_subnet, dst_subnet)` 列表；
- `agent_context`: agent、mission phase、message summary、graph mode。

这种拓扑选择有明确取舍：

- 优点：稳定、轻量、与 traffic-control risk 直接相关；
- 缺点：host-level 细粒度关系被压缩成 alert summary，表达能力有限。

这也是为什么 M8 适合写成“graph abstraction + diagnostics”，而不是写成“完整 cyber knowledge graph reasoning”。

### 3.5 Evaluation 拓扑：default / mission shift / true unseen

M8 的实验不是只在单一 default seed 上看 return，而是至少区分三类评价场景：

| 场景 | 目的 | 解释 |
| --- | --- | --- |
| `default_eval` | 常规评估 | 检查主线在标准任务设置下是否能工作 |
| `mission_preference_shift` | mission 偏好变化 | 检查 preference/mission phase 改变后是否仍安全稳定 |
| `unseen_seed_eval` / true unseen | 泛化评估 | 使用真正不同的 eval seeds，避免把训练/默认种子表现误当泛化 |

在 M8 compact core 中，主要使用 train seeds `701/702/703` 与 eval seed groups `1701/1702/1703`；在 paper table confirm 中，使用 eval seed groups `1704/1705` 做最终表格确认。KEEP 对齐阶段又使用 official-style `100 episodes × 500 steps` 口径，重点解决与外部强基线的尺度差异。

因此，M8 的实验拓扑可以理解为一个逐级收紧的证据链：

```text
targeted diagnostics
→ GAT qualification
→ reduced first-pass
→ compact core
→ paper table confirm
→ official-style 100×500 KEEP alignment
```

每一级的目的不同：前几级用于筛模块，compact/paper confirm 用于论文内部主表，official-style KEEP alignment 用于外部强基线边界审计。

## 4. M8 智能体分工详解

M8 的智能体分工来自四个因素叠加：

1. CAGE4 环境给每个 agent 的 responsible subnets 不同；
2. observation/action space 本身异质，尤其 `blue_agent_4`；
3. M8 使用 personalized intent/action heads；
4. responsibility tie-break 在近似并列 intent 中引入 agent-specific priority。

### 4.1 official-style 运行中观察到的分工

在 `runs/m8_official_style_100x500_dynamic_seed702_eval5001` 中，100 个 episodes、每个 episode 记录 499 个有效 step，因此每个普通 agent 有 `100 × 499 = 49,900` 条动作记录。观察到的 selected intent 分布非常稳定：

| Agent | Responsible subnet(s) | 主要 selected intent | 典型动作类型 | 观察到的分工 |
| --- | --- | --- | --- | --- |
| `blue_agent_0` | `restricted_zone_a_subnet` | `Stabilize` 49,900 次 | `Sleep` | restricted A 的保守稳定器 |
| `blue_agent_1` | `operational_zone_a_subnet` | `Recover` 49,900 次 | `Remove` | operational A 的恢复/清除角色 |
| `blue_agent_2` | `restricted_zone_b_subnet` | `ControlTraffic` 49,900 次 | `AllowTrafficZone` | restricted B 的流量控制角色 |
| `blue_agent_3` | `operational_zone_b_subnet` | `Monitor` 32,943 次；`Deceive` 16,957 次 | `Monitor` / `DeployDecoy` | operational B 的观察/诱骗混合角色 |
| `blue_agent_4` | `admin_network_subnet`, `office_network_subnet`, `public_access_zone_subnet` | `Investigate` 49,900 次 | `Analyse` | 多区域覆盖的调查/分析角色 |

聚合动作类型也与上述分工一致：

- `Sleep`: 49,900；
- `Remove`: 49,900；
- `AllowTrafficZone`: 49,900；
- `Monitor`: 32,943；
- `DeployDecoy`: 16,957；
- `Analyse`: 49,900。

这说明 M8 确实形成了跨 agent 的角色专门化；但也暴露出一个重要限制：除 `blue_agent_3` 外，多数 agent 在 official-style run 中几乎固定为单一 intent。因此更严谨的表述应该是：

> M8 形成了稳定的跨智能体分工，但还没有证明每个智能体都具备丰富的状态自适应角色切换能力。

### 4.2 blue_agent_0：为什么成为 Stabilize / Sleep

`blue_agent_0` 负责 `restricted_zone_a_subnet`。restricted zone 通常对业务连续性和误操作更敏感，因此过度 Remove/Restore/Block 可能带来较大扰动。M8 中它最终稳定选择 `Stabilize`，典型动作是 `Sleep`。

背后原因有三层：

1. **intent-action 映射**：`Stabilize` 只允许 `Sleep/Monitor`，天然保守；
2. **preference 约束**：restricted/operational zone 有较高 mission priority，critical block tolerance 更低；
3. **learned logits 主导**：`blue_agent_0` 的 responsibility order 前几位是 `Monitor/Investigate/Stabilize`，并不是把 `Stabilize` 固定在第一位。因此它选择 `Stabilize` 不能解释成纯规则硬编码，而是 learned logits 与 responsibility bias 共同作用的结果。

这个角色的优点是安全，缺点是可能过于保守。它帮助 M8 维持 0 critical block，但也可能导致 reward performance 不足。

### 4.3 blue_agent_1：为什么成为 Recover / Remove

`blue_agent_1` 负责 `operational_zone_a_subnet`，official-style 中稳定选择 `Recover`，典型动作为 `Remove`。

原因包括：

- `Recover` 映射到 `Remove/Restore`，正好对应主机级恢复；
- operational zone 与业务运行相关，出现 compromise 或 alert 时，清除恶意进程通常比阻断流量更直接；
- `history_soft` 会惩罚过度 Restore 或高扰动动作，因此在 Recover intent 内更容易表现为 `Remove`；
- responsibility order 把 `Recover` 放在 `blue_agent_1` 的第一位，使近似并列时它更容易承担恢复角色。

因此，`blue_agent_1` 是 M8 分工中最清晰的“恢复/清除”agent。

### 4.4 blue_agent_2：为什么成为 ControlTraffic / AllowTrafficZone

`blue_agent_2` 负责 `restricted_zone_b_subnet`，official-style 中稳定选择 `ControlTraffic`，典型动作是 `AllowTrafficZone`。

这看起来可能反直觉：为什么 traffic-control agent 主要执行 Allow，而不是 Block？原因是 M8 的 safety/preference 设计强烈避免 mission-critical block。对于 restricted zone，错误阻断关键流量的代价很高；如果 traffic policy 中存在被阻断但应允许的边，`AllowTrafficZone` 可以恢复业务连通性，同时避免 Block 带来的 critical failure。

背后原因：

- responsibility order 把 `ControlTraffic` 放在 `blue_agent_2` 第一位；
- `ControlTraffic` intent 只允许 `BlockTrafficZone/AllowTrafficZone`；
- `history_soft` 和 mediator 对 mission-critical block 很敏感；
- 因此低风险方向更容易变成 `AllowTrafficZone`，而不是冒险 `BlockTrafficZone`。

这说明 M8 的 traffic control 更偏“业务连续性修复”，不是 aggressive blocking。

### 4.5 blue_agent_3：为什么是 Monitor / Deceive 混合角色

`blue_agent_3` 负责 `operational_zone_b_subnet`。它是 official-style run 中唯一明显出现两类 intent 的 agent：

- `Monitor`: 32,943 次；
- `Deceive`: 16,957 次。

这说明它没有像其他 agent 一样完全固定到单一 intent，而是在观察和诱骗之间切换。可能原因包括：

- `operational_zone_b_subnet` 既需要保持业务稳定，也可能需要通过 decoy 改变攻击路径；
- `Monitor` 是低扰动动作，适合不确定或低告警状态；
- `Deceive` 对应 `DeployDecoy`，在需要主动防御但不想直接阻断业务流量时更合适；
- responsibility order 中 `Investigate/Stabilize/Monitor/Deceive` 都排在较前，允许它在多个低扰动 intent 之间竞争。

因此，`blue_agent_3` 是 M8 中最接近“状态相关切换”的角色，但当前证据仍然只能说明它有两类 intent 分布，不能夸大为复杂策略调度。

### 4.6 blue_agent_4：为什么成为 Investigate / Analyse

`blue_agent_4` 同时负责 `admin_network_subnet`、`office_network_subnet` 和 `public_access_zone_subnet`，所以它的 observation shape 为 210，action space size 为 242。它看到的局部状态更广，能操作的 host/traffic 候选也更多。

official-style 中它稳定选择 `Investigate`，典型动作是 `Analyse`。这是合理的：

- 多区域覆盖 agent 更适合作为“信息获取/诊断”角色；
- `Investigate` 映射到 `Analyse/Monitor`，能在多个 subnet 上收集 compromise 证据；
- public/admin/office 区域更可能承担入口、办公和管理网络的风险识别职责；
- responsibility order 把 `Investigate` 放在 `blue_agent_4` 第一位；
- personalized head 允许它区别于普通单 subnet agent，形成广域调查者角色。

因此，`blue_agent_4` 是 M8 分工中的“广域分析器”。它的存在也解释了为什么完全 shared head 不合适：一个 210 维观测、242 动作的 agent 与 92 维、82 动作的 agent 被压到同一行为偏置，很容易产生角色塌缩。

### 4.7 分工背后的总体逻辑

M8 的分工可以概括为：

```text
blue_agent_0: 稳定 / 低扰动
blue_agent_1: 恢复 / 清除
blue_agent_2: 流量控制 / 业务连通性
blue_agent_3: 观察 + 诱骗
blue_agent_4: 广域调查 / 分析
```

这种分工不是单一模块造成的，而是以下机制叠加的结果：

1. **环境责任区**决定每个 agent 看到什么、能操作什么；
2. **observation/action space 异质性**使 `blue_agent_4` 天然不同；
3. **personalized heads**允许不同 agent 的 logits 偏置不同；
4. **intent-action mask**把高层角色落实到动作类型；
5. **mission preference**让高优先级区域更保守；
6. **history_soft penalty**抑制高扰动或高风险动作；
7. **responsibility tie-break**在 logits 接近时把 agent 推向各自责任 intent；
8. **rule mediator**防止最终动作越过 safety 边界。

### 4.8 写论文时如何表述智能体分工

推荐表述：

> The personalized Graph-HMARL policy induces stable cross-agent role specialization: one agent behaves as a stabilizer, one as a recovery agent, one as a traffic-control agent, one mixes monitoring and deception, and the broad-coverage agent performs investigation. This specialization is supported by per-agent intent/action diagnostics and by the responsibility-aware deterministic tie-break used during evaluation.

不推荐表述：

> The agents learn fully adaptive coordination and communication.

原因是当前 evidence 更支持“稳定角色分工”，不充分支持“复杂通信协同”或“强状态自适应切换”。如果审稿人追问，应该诚实说明：

- role specialization 很清楚；
- `blue_agent_3` 有一定 intent switching；
- 但多数 agent official-style 下 top1 intent share 很高；
- responsibility tie-break 是 deterministic repair，不是 learned communication router。

## 5. M8 为什么从 M7 发展而来

M7 v3 已经证明 Graph-HMARL personalized dynamic 主线具备工程可复现性和一定稳定性：

- 完整 M7 v3 有 360 runs；
- run status 全部 completed；
- checkpoint load success 最小值为 1.0；
- 主线 dynamic 的 invalid action、mission critical block、mediator intervention 均为 0.0；
- seed703 的 selected-intent entropy 通过门控。

但 M7 v3 也留下几个问题：

1. 历史 `unseen_seed_eval` 与 default 使用相同 actual seed，不足以支持 true unseen 泛化。
2. dynamic/entity-lite/static 的 trade-off 没有完全说清楚。
3. tie-break 是不是必要、margin 是否稳健，需要 targeted sweep。
4. shared-head collapse 需要在 true unseen 语义下复核。
5. GAT、top-k mediator、entropy/balance/margin 正则等模块是否值得进入主表，需要资格实验。

M8 的作用就是把这些问题逐一变成可判定的 Go/No-Go 实验。

---

## 6. M8 实验链路

M8 没有直接跑完整 855 条 full final，而是采用成本受控的证据链。

### 6.1 M8 targeted experiments

第一批 targeted 包括：

1. `m8_targeted_graph_tradeoff`
2. `m8_tiebreak_sensitivity`
3. `m8_shared_head_collapse`

#### graph trade-off

目标：比较 dynamic、static、entity-lite graph mode。

主要结论：

- 三种 graph mode 的 invalid/critical/mediator 基本可控；
- entity-lite 在部分 default 场景 return 很强；
- dynamic 在 true unseen 和 intent 稳定性上更稳；
- static 有一些 unseen return 信号，但 default 不占优。

#### tie-break sensitivity

目标：验证 responsibility tie-break 是否必要，margin 多少合适。

主要结论：

- 关闭 tie-break 的 argmax intent entropy 约 1.02，低于门控；
- margin 0.03/0.07/0.12 均提升到 1.31 以上；
- 最终选择 0.07 作为稳定中间值；
- tie-break 有用，但属于 evaluation-time repair。

#### shared-head collapse

目标：复查 shared vs personalized。

主要结论：

- personalized safety 为 0，intent entropy 约 1.45；
- shared intent entropy 约 0.33，出现 intent collapse；
- shared 还伴随 mission critical block 信号；
- 因此 shared head 不进入主线，只作为负面对照。

### 6.2 GAT qualification

M8 曾尝试让 GAT encoder 进入主表，但 qualification 判定为 No-Go。

原因：

- GAT default/unseen return 低于 simple encoder；
- GAT intent entropy 较低，约 1.12；
- 出现 mission critical block / mediator intervention；
- failure cases 包含 intent collapse、tiebreak overuse 等。

结论：GAT 不进入 M8 主表，只保留为附录/失败诊断。

### 6.3 reduced first-pass

原始 `m8_main_final.json` 预计 855 条命令，成本过高。因此先跑 `m8_main_final_reduced`：

- 62 runs；
- 包含 flat MAPPO、flat H-MARL、sleep/random/rule、entity-lite personalized、Graph-HMARL dynamic personalized；
- 场景包括 default、mission shift、true unseen。

主要结论：

- Graph-HMARL dynamic personalized 是 reduced 中最稳主线；
- entity-lite return 次之，但有 critical/mediator 和 intent collapse failure；
- flat/shared 对照明显较弱；
- 不应直接恢复 855 条全量矩阵。

### 6.4 compact core

正式少轮核心确认是 `m8_main_v2_compact_core`：

- 159 runs；
- train seeds 701/702/703；
- eval seed groups 1701/1702/1703；
- 三个核心场景：default_eval、mission_preference_shift、true unseen_seed_eval；
- 包含 dynamic、entity-lite、entity-lite H-MARL、flat H-MARL shared、flat MAPPO、sleep/rule/random。

核心结果：

| 方法 | Overall eval return | 角色 |
| --- | ---: | --- |
| Graph-HMARL dynamic personalized | -187.704 | 主线交叉确认 |
| Graph-HMARL entity-lite personalized | -194.444 | 强消融 |
| Entity-lite H-MARL personalized | -256.185 | 弱对照 |
| Flat H-MARL shared | -547.926 | shared collapse 负面对照 |
| Flat MAPPO | -638.185 | 弱学习基线 |
| Sleep baseline | -210.417 | 短预算强基线 |
| RuleBaseline | -273.958 | 可解释规则基线 |
| Random baseline | -1345.833 | 弱基线 |

读法：dynamic 在 compact core 中整体最好、failure rows 为 0、safety 稳定。entity-lite default 场景强，但 true unseen 退化更明显。

#### 6.4.1 compact core 中其他对比方法分别是什么

compact core 的目的不是只证明 dynamic 主线分数最高，而是回答一个更重要的问题：**M8 的哪些结构真的必要，哪些只是看起来复杂但没有贡献？** 因此表中的每个对比方法都对应一个明确的消融问题。

| 对比方法 | 保留了什么 | 去掉或弱化了什么 | 主要检验问题 |
| --- | --- | --- | --- |
| `Graph-HMARL entity-lite personalized` | Graph-HMARL、personalized heads、history_soft、tie-break | dynamic traffic graph；只保留低信息 entity-lite 图 | dynamic graph 是否比轻量实体图更稳健？ |
| `Entity-lite H-MARL personalized` | hierarchical intent/action、personalized heads、history_soft、tie-break | Graph-HMARL 的 graph encoder / graph message passing | 图编码器本身是否必要？只有 entity-lite 层级策略够不够？ |
| `Flat H-MARL shared` | hierarchical intent/action | graph、personalized heads、preference 主线结构 | 只有层级策略、且共享头时是否会 collapse？ |
| `Flat MAPPO` | 多智能体 PPO/CTDE 学习框架 | graph、hierarchical intent、personalized role、preference 主线结构 | 普通 flat policy 能否作为有效学习基线？ |
| `Sleep baseline` | 固定安全动作 | 所有学习与图结构 | 不行动/低扰动策略到底有多强？ |
| `RuleBaseline` | 手写可解释规则 | 学习策略 | 规则防御与学习策略相比如何？ |
| `Random baseline` | 合法动作随机采样 | 有效策略结构 | 最弱 sanity check，证明任务不是随机可解 |

下面逐个解释。

##### Graph-HMARL entity-lite personalized：强消融，不是弱 baseline

`Graph-HMARL entity-lite personalized` 与 M8 主线最接近。它仍然保留：

- Graph-HMARL 框架；
- personalized heads；
- hierarchical intent/action；
- `history_soft` preference；
- responsibility tie-break；
- rule mediator / preference guard。

它主要去掉的是 **dynamic traffic graph 信息**。也就是说，它不再完整保留当前 traffic edge、blocked state、alert dynamic 等信息，而是使用更弱的 entity-lite 图。

因此它检验的问题是：

> M8 的收益是否真的来自 dynamic graph，还是只靠 personalized H-MARL + preference/tie-break 就够了？

compact core 中它的 overall return 是 `-194.444`，非常接近 dynamic 的 `-187.704`，说明 entity-lite 不是无效模块；它是强消融。但它的 true unseen return 为 `-234.667`，比 dynamic 的 `-188.333` 退化明显，并且 failure rows 为 9。这说明：

> entity-lite 可以在部分 in-distribution 场景接近 dynamic，但泛化边界和 failure 边界更差。

所以论文中应把它写成强消融，而不是简单写成“去掉图以后性能崩溃”。更严谨的结论是：dynamic graph 的主要价值体现在 **true unseen 稳定性和 failure 控制**，而不是所有场景的绝对 return 碾压。

##### Entity-lite H-MARL personalized：检验 graph message passing 是否必要

`Entity-lite H-MARL personalized` 和上一个方法名字很像，但含义不同。它保留了：

- hierarchical intent/action；
- personalized heads；
- preference / tie-break 等主线机制。

但它不再使用完整的 Graph-HMARL 图编码路径。可以把它理解为：

```text
有分层、有个性化、有偏好，
但没有 Graph-HMARL 的图消息传递表达能力。
```

它检验的问题是：

> 如果只有 H-MARL 分层和 personalized heads，而没有 Graph-HMARL 图约束，是否足够？

compact core 中它的 overall return 是 `-256.185`，明显弱于 Graph-HMARL entity-lite 的 `-194.444`，failure rows 为 27，且 failure case 中包含大量 intent collapse、mission critical block 和 mediator intervention。这说明：

> 图编码路径即使在 entity-lite 这种低信息图下，也比非图的 entity-lite H-MARL 更稳。

因此它的论文角色是“弱对照”或“图路径必要性对照”。它不是最终主表候选，但能支持 Graph-HMARL 相比普通 H-MARL 的必要性。

##### Flat H-MARL shared：shared-head collapse 负面对照

`Flat H-MARL shared` 保留了 hierarchical intent/action，但它是 flat observation 输入，并使用 shared heads。它去掉了：

- graph representation；
- personalized heads；
- 每个 agent 的独立角色偏置；
- M8 主线中的 graph-informed responsibility 分工。

它检验的问题是：

> 只做层级 intent/action，但所有 agent 共用一个 head，能不能形成有效协同？

compact core 中它的 overall return 是 `-547.926`，明显差于 M8 主线；failure rows 为 27，failure type 主要是 intent collapse。这个结果说明：

> 层级结构本身不够；如果没有 personalized heads 和图结构，shared H-MARL 容易把多个 agent 压到相似 intent，形成角色塌缩。

因此它在论文中的作用不是强 baseline，而是负面对照：用来证明 M8 为什么不能只用 shared hierarchical policy。

##### Flat MAPPO：普通学习基线

`Flat MAPPO` 是最常见的多智能体强化学习学习基线之一。它使用 flat observation 到 primitive action 的策略，不显式建模：

- graph mode；
- subnet/traffic edge 结构；
- high-level intent；
- personalized role head；
- mission-aware preference 主线机制。

它检验的问题是：

> 如果直接用普通 flat MAPPO 学 CAGE4，是否足够？

compact core 中它的 overall return 是 `-638.185`，明显弱于 Graph-HMARL 和 Sleep baseline。这个结果说明，在当前短预算和 CAGE4 动作结构下，flat MAPPO 很难有效探索复杂 action space，也缺乏对 traffic/mission risk 的结构先验。

注意，Flat MAPPO failure rows 为 0 不代表它好。它可能只是没有触发某些安全 failure，但 return 很差，说明它防御效果弱。论文中应把它写成“弱学习基线”，不能只按 failure rows 判断。

##### Sleep baseline：短预算强基线

`Sleep baseline` 是所有 agent 每步基本选择 Sleep 的非学习策略。它看起来很弱，但在 CAGE4 短预算实验里反而很重要，因为 Sleep 有两个特点：

1. 几乎不会造成 invalid action 或 mission-critical block；
2. 不会因为错误 Remove/Restore/Block 破坏业务或触发安全代价。

compact core 中 Sleep baseline 的 overall return 是 `-210.417`，只比 dynamic 主线的 `-187.704` 差一些，并且强于很多学习基线。这说明：

> CAGE4 短预算下，“少做错事”本身就是很强的策略。

这对 M8 的论文写作非常关键。不能只与 Random 或 Flat MAPPO 比，就宣称算法有效；必须诚实报告 Sleep baseline。M8 的优势应表述为：dynamic 主线在 compact core 和 paper table confirm 中超过 Sleep，同时保持 safety 稳定。但也要承认，Sleep baseline 很强，说明当前学习策略的性能优势并不巨大。

##### RuleBaseline：可解释规则基线

`RuleBaseline` 是手写规则防御策略。它不是学习方法，而是根据 action mask、告警、流量等规则选择动作。它的作用是提供一个可解释的非学习参照：

> 一个专家/启发式规则系统在当前 CAGE4 设置下能达到什么水平？

compact core 中 RuleBaseline overall return 是 `-273.958`，弱于 dynamic 和 Sleep，但强于 Flat MAPPO / Flat H-MARL shared。它的意义是：

- 证明 naive 学习基线并不自动优于规则；
- 提供可解释行为参照；
- 帮助区分“学习策略有效”与“只是动作合法”。

M8 超过 RuleBaseline 可以作为内部正向证据，但不能夸大为超过强外部方法，因为 KEEP 对齐后 M8 仍明显弱于 KEEP。

##### Random baseline：最弱 sanity check

`Random baseline` 通常从合法 action mask 中随机采样动作。它的作用不是作为强对手，而是 sanity check：

> 如果完全没有策略结构，只随机选合法动作，任务表现会有多差？

compact core 中 Random baseline overall return 是 `-1345.833`，远弱于所有其他方法。这说明 CAGE4 任务不是随机动作可以解决的，action mask 只能保证动作合法，不能保证动作有用或安全有效。

因此 Random baseline 最适合放在附录或完整对比表里，不适合作为主论文中唯一的 baseline。只打败 Random 没有说服力。

#### 6.4.2 compact core 对比方法的总体读法

compact core 表应按“结构消融链”阅读，而不是只按分数排序：

```text
Random
→ Flat MAPPO
→ Flat H-MARL shared
→ Entity-lite H-MARL personalized
→ Graph-HMARL entity-lite personalized
→ Graph-HMARL dynamic personalized
```

这条链表达的是逐步加入结构先验的过程：

1. 从随机合法动作开始；
2. 加入 flat 多智能体学习；
3. 加入 hierarchical intent/action；
4. 加入 personalized heads；
5. 加入 graph encoding；
6. 最后加入 dynamic traffic/state graph。

结果支持的结论是：

- flat 学习基线明显不足；
- 只有 H-MARL 分层还不够；
- shared heads 容易 collapse；
- personalized + Graph-HMARL 明显更稳；
- entity-lite 是强消融，不能删除；
- dynamic 的优势主要体现在更均衡的 true unseen 与 failure 边界；
- Sleep 是短预算强基线，必须诚实报告。

#### 6.4.3 写作边界

可以写：

> Compact core results show that the dynamic personalized Graph-HMARL mainline outperforms flat learning baselines, shared-head H-MARL, rule/random baselines, and a strong sleep baseline under the internal short-budget evaluation. Entity-lite remains a strong ablation but exhibits a larger true-unseen gap and more failure cases.

不应写：

> Dynamic graph completely dominates every alternative in every scenario.

也不应写：

> Beating Random and Flat MAPPO alone proves M8 is strong.

更准确的结论是：

> compact core 支持 M8 的内部结构选择和模块删减，但不能替代 KEEP-style external baseline 对齐；M8 的论文价值在于安全稳定、结构化消融和失败边界分析，而不是 SOTA leaderboard 性能。


### 6.5 paper table confirm

最终冻结主表候选的是 `m8_paper_table_confirm`：

- 48 runs；
- 只保留 dynamic、entity-lite、sleep、rule；
- train seeds 701/702/703；
- eval seed groups 1704/1705；
- 三个核心场景不变。

结果：

| 论文角色 | 方法 | Default | Mission shift | True unseen | Overall | Failure |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| 主线 | Graph-HMARL dynamic personalized | -142.167 | -152.333 | -167.000 | -153.833 | 0 行 failure |
| 强消融 | Graph-HMARL entity-lite personalized | -147.333 | -148.500 | -208.000 | -167.944 | 6 行 failure |
| 强基线 | Sleep baseline | N/A | N/A | N/A | -210.417 | 0 |
| 规则基线 | RuleBaseline | N/A | N/A | N/A | -273.958 | 0 |

这组结果支持 M8 的项目内部主表叙事：dynamic 是当前最稳健主线，entity-lite 是强消融，sleep/rule 必须诚实报告。

---


## 7. 除 return/reward 外，M8 还分析了哪些指标

M8 的实验结果不能只按 return/reward 阅读。事实上，M8 当前更适合定位为 **safe / diagnosable / mechanism-analysis baseline**，因此它的核心证据包括大量非 return 指标。下面这些指标解释了为什么 dynamic 被保留、entity-lite 为什么是强消融、shared/flat 为什么降级，以及为什么 M8 不能写成 SOTA 性能方法。

### 7.1 Safety 指标：动作是否合法、是否破坏 mission-critical traffic

M8 最重要的非 return 维度是 safety。原因是 CAGE4 中错误动作可能比不动作更糟，尤其是错误阻断 mission-critical traffic。

| 指标 | 解释 | 读法 |
| --- | --- | --- |
| `invalid_action_rate` | 最终执行动作是否违反 CAGE4 action mask | 越低越好；主线应接近 0 |
| `mission_critical_block_rate` | 是否错误阻断 mission-critical traffic | 关键安全指标；触发即说明业务连续性风险 |
| `mediator_intervention_rate` | rule mediator 是否介入修正动作 | 不是越高越好；过高说明 policy 本身不够安全 |
| `mission_preference_violation_rate` | 是否违反 mission preference | 检查 preference 约束是否被遵守 |
| `authority_violation_rate` | 是否越过 action authority | 检查 agent 是否执行不应执行的动作 |
| `traffic_conflict_rate` | 是否产生 traffic-control 冲突 | 检查 Block/Allow 类动作是否互相抵消或冲突 |
| `preference_block_violation_rate` | 是否违反 preference guard 对阻断动作的约束 | 主要用于 traffic safety 审计 |
| `mediator_changed_traffic_rate` | mediator 是否修改 traffic-control 动作 | 可定位问题是否集中在 traffic actions |

M8 dynamic 主线的重要结果是：在 compact core 与 paper table confirm 中，dynamic 的 failure rows 为 0，且 invalid / critical / mediator 相关安全指标稳定。这一点比单纯 return 更能解释为什么 dynamic 最终成为主线。

特别要注意：`mediator_intervention_rate = 0` 或很低不只是“好看指标”。它说明策略没有频繁依赖规则兜底。如果一个方法 return 尚可但 mediator intervention 很高，那么论文中不能把它写成“策略自发学会安全”，只能写成“靠 mediator 强行修正”。

### 7.2 Failure-case 表：解释为什么一些模块被降级

M8 维护了 failure-case 维度，用于记录每个方法是否触发结构性失败。这个表比平均 return 更能解释模块删减。

| 方法 | Failure rows | Failure 类型 | 说明 |
| --- | ---: | --- | --- |
| Graph-HMARL dynamic personalized | 0 | 无 | 主线 failure 边界最干净 |
| Graph-HMARL entity-lite personalized | paper confirm 6；compact core 9 | `mission_critical_block`、`mediator_intervention`、`tiebreak_overuse`、`intent_collapse` | return 接近 dynamic，但 failure 边界更窄 |
| Entity-lite H-MARL personalized | 27 | `intent_collapse`、`mission_critical_block`、`mediator_intervention` | 不带 Graph-HMARL 图路径时 failure 明显增多 |
| Flat H-MARL shared | 27 | 主要是 `intent_collapse` | shared-head collapse 负面对照 |

这个分析支持一个关键论文表述：

> dynamic 的优势不是“每个单场景 return 全面碾压”，而是 safety/failure 边界更稳定。

因此，failure-case 表应放在消融或 analysis 章节，而不仅是附录。它能解释为什么 entity-lite 虽然分数接近，却不能替代 dynamic 成为最终主线。

### 7.3 Intent 指标：分层策略是否真的避免 collapse

M8 是 H-MARL / Graph-HMARL 主线，policy 先选高层 intent，再选具体动作。因此 intent 相关指标是判断方法是否真的工作的核心。

| 指标 | 解释 | 用途 |
| --- | --- | --- |
| `intent_entropy` | 最终 selected intent 的熵 | 判断执行层 intent 是否多样 |
| `mean_intent_prob_entropy` | intent softmax 概率分布的熵 | 判断 policy logits 是否分散 |
| `mean_intent_top1_margin` | top1 与 top2 intent logit/prob 差距 | 判断是否经常存在近似并列 intent |
| `mean_eval_intent_top1_margin` | evaluation 阶段 top1 margin | 判断 deterministic eval 下是否容易 collapse |
| `intent_tiebreak_rate` | responsibility tie-break 实际介入比例 | 判断 tie-break 是否只是摆设或过度使用 |
| `agent_intent_collapse_count` | agent 是否发生 intent collapse | collapse 诊断核心指标 |
| `per_agent_intent_distribution` | 每个 agent 的 intent 分布 | 分析角色分工 |
| `per_agent_intent_entropy` | 单个 agent 内部 intent 多样性 | 判断 agent 内部是否会切换角色 |
| `per_agent_intent_top1_share` | 单个 agent top1 intent 占比 | 判断是否几乎固定到一种 intent |

M8 早期发现一个重要现象：**intent probability entropy 高，不等于最终执行的 selected-intent entropy 高**。也就是说，softmax 看起来分散，但 deterministic argmax evaluation 仍可能总选同一个 intent。

因此 M8 引入 responsibility tie-break，并用这些指标证明其作用：

- 关闭 tie-break 时，argmax selected-intent entropy 约 `1.02`，低于门控；
- margin `0.03/0.07/0.12` 都能把 selected-intent entropy 提升到更健康区间；
- 最终冻结 `intent_tiebreak_margin = 0.07`；
- shared head 的 intent entropy 约 `0.33`，明显 collapse；
- personalized 版本 safety 为 0，intent entropy 约 `1.45`。

这些指标支撑的是机制结论：

> personalized heads + responsibility tie-break 缓解了 deterministic selected-intent collapse。

但也要写清楚边界：tie-break 是 evaluation-time deterministic repair，不是 learned communication router。

### 7.4 Per-agent role / 智能体分工分析

M8 还记录 per-agent intent/action 诊断，用于说明不同 blue agents 是否形成稳定分工。

official-style 运行 `runs/m8_official_style_100x500_dynamic_seed702_eval5001` 中，100 个 episodes、每个 episode 499 个有效 step，观察到的分工为：

| Agent | 主要 selected intent | 典型动作 | 解释 |
| --- | --- | --- | --- |
| `blue_agent_0` | `Stabilize` 49,900 次 | `Sleep` | restricted A 附近的保守稳定器 |
| `blue_agent_1` | `Recover` 49,900 次 | `Remove` | operational A 的恢复/清除角色 |
| `blue_agent_2` | `ControlTraffic` 49,900 次 | `AllowTrafficZone` | restricted B 的流量/业务连通性角色 |
| `blue_agent_3` | `Monitor` 32,943 次；`Deceive` 16,957 次 | `Monitor` / `DeployDecoy` | operational B 的观察/诱骗混合角色 |
| `blue_agent_4` | `Investigate` 49,900 次 | `Analyse` | admin/office/public 多区域调查者 |

这个分析不是 reward 指标，但对论文很有价值，因为它说明 personalized Graph-HMARL policy 的行为可解释：不同 agent 形成了稳定的跨智能体角色分工。

同时，这个分析也暴露 M8 的局限：除 `blue_agent_3` 外，多数 agent 几乎固定到一个 intent。因此推荐表述是：

> M8 induces stable cross-agent role specialization.

不推荐写成：

> M8 learns fully adaptive multi-agent communication and coordination.

当前 evidence 支持“稳定分工”，但不足以支持“复杂自适应协同”。

### 7.5 Action distribution：策略到底在做什么动作

M8 还记录动作类型分布，而不是只记录分数。

| 指标 | 解释 |
| --- | --- |
| `action_type_distribution` | 各动作类型出现频率，如 Analyse/Remove/Sleep/AllowTrafficZone |
| `restore_action_rate` | Restore 动作比例，过高可能表示恢复过度或误恢复 |
| `traffic_control_action_rate` | Block/Allow 类动作比例，过高可能说明 aggressive traffic control |
| `guard_blocked_action_distribution` | guard 阻止了哪些动作 |
| `soft_penalized_action_distribution` | soft penalty 惩罚了哪些动作 |
| `raw_top_action_distribution` | policy 原始 logits 最偏好的动作 |
| `blocked_by_preference_guard_rate` | preference guard 是否频繁阻止候选动作 |

这些指标回答的问题是：

- 策略是否只是在 Sleep？
- 是否过度 Restore？
- 是否过度 BlockTrafficZone？
- traffic-control 动作是安全修复，还是破坏业务？
- preference/guard 是否真正改变了动作选择？

例如 official-style 中，M8 主线的动作类型与角色分工相匹配：`Sleep`、`Remove`、`AllowTrafficZone`、`Monitor`、`DeployDecoy`、`Analyse` 分别对应不同 agent 的稳定角色。这比只看 return 更能解释策略行为。

### 7.6 Preference / mediator 诊断：安全约束是否真正起作用

M8 的 safety 来自 learned policy、preference loss、soft penalty、intent mask 和 mediator 的共同作用。因此必须记录 preference/mediator 相关指标。

| 指标 | 解释 | 读法 |
| --- | --- | --- |
| `pref_loss_coef` | preference loss 权重 | 说明训练是否启用该机制 |
| `pref_loss_value` | preference loss 数值 | 判断是否有非零训练信号 |
| `weighted_loss_pref` | 加权后的 preference loss | 判断 preference 对总 loss 的实际贡献 |
| `soft_penalty_candidate_rate` | 候选动作中被 soft penalty 影响的比例 | 判断 penalty 是否覆盖候选动作 |
| `soft_penalty_selected_rate` | 最终选中动作被 penalty 影响的比例 | 判断 penalty 是否影响最终决策 |
| `preference_penalty_mean` | 平均 preference penalty | 判断惩罚强度 |
| `preference_penalty_active_rate` | penalty 激活比例 | 判断偏好信号是否稀疏 |
| `topk_mediator_replacement_rate` | top-k mediator 替换动作比例 | 判断 top-k mediator 是否实际工作 |
| `topk_selected_rank_mean` | top-k 被选动作平均 rank | 判断 mediator 是否经常放弃 top1 |
| `topk_action_deviation_cost` | mediator 替换动作的偏离代价 | 判断替换是否过度干预 |

这些指标的用途是避免错误归因。例如，如果某个方法 safety 很好，但 `mediator_intervention_rate` 或 `blocked_by_preference_guard_rate` 很高，就不能写成“policy 自己学会安全”。更准确的写法是：

> safety emerges from the combined policy-preference-mediator stack.

M8 主线保留 `history_soft` 的原因也与这些诊断有关：硬 guard 虽然安全，但可能带来动作替代代价；soft preference 则尝试保留动作可选性，同时通过 penalty 约束高风险动作。

### 7.7 Generalization gap：不是只看 default 场景

M8 对每个方法至少看三个场景：

| 场景 | 目的 |
| --- | --- |
| `default_eval` | 标准评估 |
| `mission_preference_shift` | mission preference 改变后的稳定性 |
| `true unseen_seed_eval` | 真正不同 eval seed 下的泛化 |

文档中的 gap 读法是：

```text
gap = default_mean_return - scenario_mean_return
```

正数表示目标场景比 default 更差，负数表示目标场景不比 default 差。

M8 的关键结论包括：

- dynamic 在 true unseen 上更稳；
- entity-lite 在 default / mission shift 场景中接近 dynamic，但 true unseen gap 更大；
- compact core 中 dynamic failure rows 为 0，entity-lite failure rows 更高；
- paper table confirm 中 entity-lite true unseen 退到 `-208.000`，dynamic 为 `-167.000`。

这说明 M8 的 graph mode 选择不是只看一个平均 return，而是同时看泛化 gap 和 failure 边界。

### 7.8 KEEP-style 对齐诊断：评价口径本身也是实验结果

M8 还做了 KEEP-style strict alignment。这个分析本身也是重要实验结果，因为它说明内部 short-budget return 不能直接外推到外部 leaderboard-style performance。

对齐审计包含：

- M8 legacy `total_return` 与 KEEP upstream score 聚合尺度不同；
- KEEP 使用 `sum_t mean(rew_t.values())`；
- M8 legacy `total_return` 是 `sum_i sum_t reward_{i,t}`；
- 旧 M8 official-style run 没有显式 `step_mean_reward_score`；
- 审计确认固定 5 个 blue agents、per-agent return 等价后，用 `mean_agent_return` 作为 fallback；
- 标准差使用 KEEP 100×500 的 sample std 口径。

严格对齐结果为：

| Method | KEEP-style score | Sample std | 解释 |
| --- | ---: | ---: | --- |
| M8 dynamic Graph-HMARL | `-6706.21` | `1464.759182` | safety 稳定，但 leaderboard-style reward 很弱 |
| KEEP reproduced | `-195.1` | `65.2865` | 外部强基线明显更强 |

这个结果的意义是：M8 可以写安全稳定、可诊断、结构化消融，但不能写 SOTA 或优于 KEEP。

### 7.9 模块删减 / No-Go 分析

M8 还使用非 return 指标做模块删减。例如：

| 模块/方法 | No-Go 或降级原因 |
| --- | --- |
| GAT encoder | return、intent entropy、safety diagnostics 都不支持进入主线；出现 critical/mediator/collapse 信号 |
| Flat H-MARL shared | selected-intent entropy 低，intent collapse 明显 |
| Entity-lite H-MARL personalized | failure rows 高，critical/mediator/collapse 较多 |
| Top-k mediator | replacement 证据不足，不能作为核心贡献 |
| Entropy/balance/margin 正则 | 多轮不能解决 deterministic argmax collapse |
| Hard guard | safety 可控，但动作替代代价明显 |
| Learnable Responsibility Router | 未超过 fixed responsibility tie-break |

这类分析能支撑论文中“为什么不保留这些模块”的写法。它也避免了只按 return 做不稳定选择。

### 7.10 这些非 return 指标如何服务论文叙事

如果把 M8 写成论文，非 return 指标应支撑四个核心论点：

1. **Safety**：dynamic 主线 invalid / critical / mediator / failure 边界干净；
2. **Mechanism**：personalized heads 和 responsibility tie-break 缓解 intent collapse；
3. **Interpretability**：per-agent intent/action distribution 显示稳定角色分工；
4. **Generalization boundary**：entity-lite 接近 dynamic，但 true unseen gap 和 failure cases 更差；KEEP 对齐显示外部 performance 边界。

推荐写法：

> Beyond episodic return, we evaluate safety failures, intent collapse, mediator interventions, per-agent role specialization, action-type distributions, and true-unseen generalization gaps. These diagnostics show that the dynamic personalized Graph-HMARL mainline is safer and more stable than close ablations, even though strict KEEP-style evaluation reveals that it is not competitive with the external KEEP baseline.

不推荐写法：

> M8 reward is high, therefore M8 is strong.

更准确的总结是：

> M8 的主要证据不是单一 reward，而是 return + safety + intent + role + action + failure + generalization + evaluator alignment 的组合诊断。

---

## 8. M8 与 KEEP 的严格评价口径对齐

这是理解 M8 当前论文定位的关键。

M8 paper table confirm 在项目内部短预算设置下表现不错，但 later official-style 100×500 与 KEEP reproduced baseline 对齐后，结论发生变化。

### 8.1 为什么不能直接比 raw total_return

KEEP upstream evaluator 的 score 是：

```text
score_KEEP = sum_t mean(rew_t.values())
```

而 M8 legacy `total_return` 是：

```text
total_return = sum_i sum_t reward_{i,t}
```

所以 M8 raw `total_return` 和 KEEP score 聚合尺度不同，不能裸比。

### 8.2 本项目做了严格对齐审计

对齐文档：`docs/04_experiments/m8_keep_strict_alignment.md`

M8 official-style run：

```text
runs/m8_official_style_100x500_dynamic_seed702_eval5001
```

审计结果：

- 100 episodes；
- recorded steps per episode = 499；
- 没有显式 `step_mean_reward_score`；
- 固定 5 个 blue agents；
- per-agent return 每个 episode 内相等；
- `sum(per_agent_return)==total_return`；
- `mean(per_agent_return)==mean_agent_return`。

因此旧 M8 run 可以用 `mean_agent_return` 作为 KEEP-style fallback。

### 8.3 严格对齐结果

| Method | KEEP-style score | Sample std | 解释 |
| --- | ---: | ---: | --- |
| M8 dynamic Graph-HMARL | -6706.21 | 1464.759182 | safety 稳定，但 reward 很弱 |
| KEEP reproduced | -195.1 | 65.2865 | 明显更强外部性能基线 |

奖励越高/越不负越好。因此：

> M8 在严格 leaderboard-style reward 上明显弱于 KEEP，不能宣称优于 KEEP 或 SOTA。

这并不抹掉 M8 的价值，但改变了它的论文定位：M8 不是强性能方法，而是安全稳定、可诊断、机制分析价值较高的 Graph-HMARL baseline / 消融资产。

---

## 9. M8 的优点

### 9.1 安全稳定性好

M8 主线在多个内部实验中保持：

- invalid action rate 为 0；
- mission critical block rate 为 0；
- mediator intervention 可控；
- failure rows 少或为 0。

尤其在 paper table confirm 中，dynamic 主线 0 行 failure，是它能作为主线的核心原因。

### 9.2 机制诊断完整

M8 不只是输出 return，还输出：

- intent entropy；
- mean intent probability entropy；
- intent tiebreak rate；
- per-agent intent distribution；
- per-agent top1 share；
- action type distribution；
- traffic-control action rate；
- failure case type；
- generalization gap。

这使得 M8 很适合写机制分析和失败案例，而不是只做 leaderboard 报分。

### 9.3 消融链条扎实

M8 不是只展示一个方法，而是系统比较了：

- dynamic vs entity-lite vs static；
- personalized vs shared；
- simple graph encoder vs GAT；
- Graph-HMARL vs flat H-MARL / MAPPO；
- learning methods vs sleep/rule/random；
- tie-break margin sweep；
- true unseen seed 设置。

这种证据链有论文价值。

### 9.4 诚实处理强基线

M8 没有回避 sleep baseline 和 KEEP baseline。尤其严格 KEEP 对齐后，项目明确记录 M8 reward performance 不竞争 KEEP。这对后续写高质量论文很重要：它避免了不成立的 SOTA claim。

---

## 10. M8 的缺点和风险

### 10.1 性能弱于 KEEP，且差距很大

这是最大问题。严格对齐后 M8 `-6706.21`，KEEP `-195.1`。如果论文以“性能领先”投稿，会被强烈质疑。

### 10.2 核心 tie-break 偏 heuristic repair

responsibility tie-break 有效，但它是 evaluation-time deterministic selection，不是训练期学到的通信或协调机制。审稿人可能会问：

- 这是不是规则修补？
- learning 部分到底贡献了多少？
- 如果没有 tie-break，策略是否 collapse？

M8 可以回答这些问题，但不能把 tie-break 包装成完全 learned coordination。

### 10.3 图创新不够“硬”

M8 的 dynamic graph 有用，但 GAT、hetero graph、relation-aware 等更强结构创新没有进入主线。最终 M8 的图贡献更像：

> 合理的 graph abstraction + 系统消融 + 稳定诊断。

而不是新的 GNN 架构或理论突破。

### 10.4 规则 mediator / preference guard 的贡献边界复杂

M8 的 safety 很好，但部分来自 mediator、preference guard 和 tie-break。需要避免写成“纯 RL 自发学会安全约束”。更准确表述是：

> 学习策略与规则型 safety backstop 共同形成安全稳定行为。

### 10.5 官方长时域结果暴露出短预算表的局限

M8 在 paper table confirm 的短预算下优于 sleep/rule，但在 100×500 official-style 下 reward 很差。这说明短预算结果不能直接外推到 leaderboard-style performance。

---

## 11. M8 现在可以怎么写论文

### 11.1 推荐论文定位

不建议写成：

> We beat KEEP / SOTA on CAGE4.

建议写成：

> We present a diagnostic Graph-HMARL framework for autonomous cyber defence, showing how graph abstraction, personalized hierarchical policies, mission-aware preference constraints, and responsibility-based intent selection affect safety, intent stability, and generalization in CAGE4. We further provide a strict external-baseline alignment showing the method is safety-stable but reward-limited compared with KEEP.

也就是：

- 方法贡献：Graph-HMARL + personalized + preference + responsibility tie-break；
- 实验贡献：系统消融、failure cases、true unseen、KEEP 对齐；
- 诚实边界：不竞争 KEEP performance。

### 11.2 可以宣称的贡献

1. 提出一个安全诊断型 Graph-HMARL 框架，用于 CAGE4 多智能体网络防御。
2. 证明 personalized hierarchical heads 相比 shared heads 能缓解 intent collapse。
3. 证明 responsibility tie-break 能稳定 deterministic selected-intent 分布。
4. 系统比较 dynamic/entity-lite/static graph mode，并给出 true unseen 泛化边界。
5. 提供 KEEP-style 严格评价口径对齐，明确 M8 的性能边界。
6. 提供可复现实验链：targeted、reduced、compact、paper confirm、official-style、KEEP reproduction。

### 11.3 不能宣称的贡献

1. M8 优于 KEEP。
2. M8 是 CAGE4 SOTA。
3. M8 official-style 100×500 性能强。
4. responsibility tie-break 是完全 learned coordination。
5. dynamic graph 在所有场景全面优于 entity-lite。
6. GAT、LRR、hetero/relation 是已成功主贡献。
7. 855 条 full final 已完成。

---

## 12. 如果给新人解释 M8，可以按这个顺序讲

建议口头介绍时按以下顺序：

1. CAGE4 是多蓝方智能体网络防御任务，动作结构复杂且有 mission-critical 约束。
2. 项目想用 Graph-HMARL 替代 flat policy，让 agent 先选 intent，再选动作，并利用网络图结构辅助决策。
3. M7 v3 证明 Graph-HMARL personalized dynamic 能稳定运行，但还需要验证 true unseen、graph trade-off、tie-break、shared collapse。
4. M8 做了 targeted、GAT qualification、reduced、compact core、paper table confirm。
5. 最终主线是 dynamic personalized Graph-HMARL + history_soft preference + responsibility tie-break 0.07。
6. 项目内部短预算结果中，dynamic overall return 优于 entity-lite、sleep、rule，且 failure rows 为 0。
7. 但严格 KEEP 100×500 对齐后，M8 reward 明显弱于 KEEP。
8. 因此 M8 的价值是机制、诊断、安全稳定和负结果，不是性能 SOTA。
9. 后续如果想冲更高水平，需要新主线显著缩小与 KEEP 的 reward 差距。

---

## 13. 关键文件索引

如果要继续深入阅读，建议按这个顺序：

1. `docs/04_experiments/m8_claim_evidence.md`  
   了解 M8 前哪些 claim 已支持、哪些不能写。

2. `docs/04_experiments/m8_decision_protocol.md`  
   了解 M8 的阶段、指标、Go/No-Go 规则。

3. `docs/04_experiments/m8_paper_tables.md`  
   了解最终主表候选、compact core、failure cases 和模块删减。

4. `docs/04_experiments/m8_keep_comparison_protocol.md`  
   了解 M8 official-style 与 KEEP reproduction 的过程。

5. `docs/04_experiments/m8_keep_strict_alignment.md`  
   了解为什么 M8 不能和 KEEP 裸比，以及严格对齐后的结论。

6. `docs/04_experiments/results_summary.md`  
   查看项目所有阶段的结果总览。

7. `docs/04_experiments/experiment_records.md`  
   查看每次实验的详细记录和时间线。

---

## 14. 最终总结

M8 是本项目目前最完整的 Graph-HMARL 机制主线。它的强项是：

- 安全稳定；
- diagnostics 完整；
- 消融链条扎实；
- graph/personalized/tie-break/preference 机制边界清楚；
- 能作为后续方法的强内部 baseline。

它的弱项是：

- 严格 KEEP-style reward performance 很弱；
- tie-break 偏 deterministic repair；
- 图结构创新不是顶会级硬创新；
- 不能作为 SOTA 性能方法投稿。

因此，M8 最合适的定位是：

> 安全稳定、可解释、可诊断的 Graph-HMARL baseline 与机制分析资产，而不是最终击败 KEEP 的性能主线。
