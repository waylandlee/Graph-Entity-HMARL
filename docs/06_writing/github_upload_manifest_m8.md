# M8 主线 GitHub 上传清单：干净分支方案

本文档用于指导将 CAGE4 Graph Entity-HMARL 项目中的 **M8 主线**整理为一个干净、可读、可复现、适合论文审稿或公开展示的 GitHub 分支。

推荐分支名：

```text
m8-mainline-clean
```

如果沿用 Codex/GitHub 工作流，也可以使用：

```text
codex/m8-mainline-clean
```

---

## 1. 整理目标

M8 clean branch 的目标不是把整个本地研究目录原样上传，而是只保留 M8 主线需要的内容。

这个分支应该满足四个要求：

1. **方法可理解**：读者能够从 README 和文档理解 M8 做了什么、为什么这样做、graph mode 是什么、智能体如何分工。
2. **代码可运行**：保留 M8 训练、评估、聚合、规则基线和 KEEP 对齐审计所需代码。
3. **实验可追踪**：保留 M8 的配置文件、聚合结果、统计表格、泛化结果和失败案例分析。
4. **仓库足够干净**：不上传原始大规模 runs、checkpoint、缓存、本地路径配置、后续 M15/M16 探索代码和版权不明 PDF。

当前本地目录：

```text
/home/waylandlee/research-proposal/cage4-eahmarl
```

当前目录尚不是 Git 仓库。因此建议优先新建一个干净目录，再初始化 Git，而不是直接在原始研究目录中强行 `git init`。

---

## 2. 推荐仓库结构

建议整理成如下结构：

```text
cage4-eahmarl-m8-clean/
  README.md
  environment.yml
  .gitignore

  configs/
    local_cc4.example.yaml
    m8_*.json

  src/
    cage4_eahmarl/
      agents/
      envs/
      experiments/
      mediators/
      models/
      training/

  scripts/
    train.py
    evaluate.py
    run_m7_batch.py
    aggregate_results.py
    analyze_action_selection.py
    run_rule_baseline.py
    smoke_cage4.py
    audit_m8_keep_strict_alignment.py

  tests/
    test_action_catalog.py
    test_cage4_factory.py
    test_entity_interface.py
    test_graph_builder.py
    test_intent_regularization.py
    test_m7_experiments.py
    test_models.py
    test_observation_schema.py
    test_preferences.py
    test_rule_baseline.py
    test_rule_mediator.py
    test_run_logger.py
    test_scoring_mediator.py

  docs/
    README.md
    01_design/
    02_cage4_interface/
    03_implementation/
    04_experiments/
    06_writing/

  results/
    m8/
      m8_main_v2_compact_core_aggregate/
      m8_paper_table_confirm_aggregate/
      m8_targeted_graph_tradeoff_aggregate/
      m8_tiebreak_sensitivity_aggregate/
      m8_shared_head_collapse_aggregate/
      m8_gat_qualification_aggregate/
      m8_main_final_reduced_aggregate/
      m8_keep_strict_alignment_20260601/
```

---

## 3. 必须上传的根目录文件

应上传：

```text
README.md
environment.yml
.gitignore
```

上传前需要修改 `README.md`：

当前 README 中包含本地路径，例如：

```text
/home/waylandlee/cc4
/home/waylandlee/miniconda3
```

公开上传前建议改成通用说明：

```bash
conda env create -f environment.yml
conda activate cc4
export PYTHONPATH=/path/to/cage4:${PYTHONPATH}
```

README 中还应明确说明：

- 本仓库不包含 CAGE4 原始源码；
- 用户需要自行配置 CAGE4；
- M8 实验依赖 CAGE4 路径；
- 本分支只展示 M8 主线，不包含 M15/M16 后续探索。

不上传：

```text
Restore
```

该文件为空文件，无需进入 GitHub。

---

## 4. 必须上传的 M8 配置文件

保留全部 M8 配置：

```text
configs/m8_gat_qualification.json
configs/m8_main_candidate.json
configs/m8_main_final.json
configs/m8_main_final_reduced.json
configs/m8_main_v2_compact_confirm.json
configs/m8_main_v2_compact_core.json
configs/m8_official_style_eval.json
configs/m8_paper_table_confirm.json
configs/m8_shared_head_collapse.json
configs/m8_targeted_graph_tradeoff.json
configs/m8_tiebreak_sensitivity.json
```

最核心配置：

```text
configs/m8_main_v2_compact_core.json
configs/m8_paper_table_confirm.json
configs/m8_official_style_eval.json
configs/m8_targeted_graph_tradeoff.json
configs/m8_tiebreak_sensitivity.json
configs/m8_shared_head_collapse.json
configs/m8_gat_qualification.json
```

各配置用途：

| 文件 | 建议定位 |
|---|---|
| `m8_main_v2_compact_core.json` | M8 compact core 主实验配置，是当前 M8 主线最关键入口。 |
| `m8_paper_table_confirm.json` | 面向论文表格确认的实验配置。 |
| `m8_official_style_eval.json` | 接近官方评价口径的评估配置。 |
| `m8_targeted_graph_tradeoff.json` | 图结构与目标选择 trade-off 验证。 |
| `m8_tiebreak_sensitivity.json` | tiebreak 稳定性与敏感性验证。 |
| `m8_shared_head_collapse.json` | shared-head collapse 对照或失败模式验证。 |
| `m8_gat_qualification.json` | GAT 或 graph encoder 合格性验证。 |
| `m8_main_candidate.json` | 早期候选配置，可作为实验演化记录。 |
| `m8_main_final.json` | 历史 final 配置。如果 full run 未完全完成，应标为 archived 或 planned，避免误称最终充分实验。 |
| `m8_main_final_reduced.json` | 缩减规模 final 版本，可作为补充验证。 |
| `m8_main_v2_compact_confirm.json` | compact core 的确认型配置。 |

不要原样上传：

```text
configs/local_cc4.yaml
```

应改为示例文件：

```text
configs/local_cc4.example.yaml
```

示例内容：

```yaml
cage4_root: /path/to/cage4
pythonpath_extra:
  - /path/to/cage4
```

---

## 5. 必须上传的 M8 源码

如果做 M8 clean branch，不建议把 M15/M16 后续探索源码混入。建议保留如下 M8 相关源码。

### 5.1 环境、实体接口与 graph mode

```text
src/cage4_eahmarl/__init__.py
src/cage4_eahmarl/envs/__init__.py
src/cage4_eahmarl/envs/action_catalog.py
src/cage4_eahmarl/envs/cage4_factory.py
src/cage4_eahmarl/envs/entity_interface.py
src/cage4_eahmarl/envs/graph_builder.py
src/cage4_eahmarl/envs/observation_schema.py
src/cage4_eahmarl/envs/preferences.py
```

这些文件支撑：

- CAGE4 环境创建；
- 原始观测到实体化观测的转换；
- action catalog；
- graph mode 下的节点和边构建；
- mission-aware preference 信息处理。

### 5.2 智能体与基线

```text
src/cage4_eahmarl/agents/__init__.py
src/cage4_eahmarl/agents/random_masked.py
src/cage4_eahmarl/agents/rule_baseline.py
```

这些文件用于：

- random masked baseline；
- rule-based baseline；
- M8 与规则基线、KEEP 相关评价口径对照。

### 5.3 模型结构

```text
src/cage4_eahmarl/models/__init__.py
src/cage4_eahmarl/models/flat_policy.py
src/cage4_eahmarl/models/graph_encoders.py
src/cage4_eahmarl/models/hierarchical_policy.py
```

这些文件对应 M8 的关键模型组件：

- flat policy；
- hierarchical policy；
- graph encoder、GNN、GAT；
- entity-based HMARL 的 actor 和 critic。

### 5.4 训练与评估

```text
src/cage4_eahmarl/training/__init__.py
src/cage4_eahmarl/training/intent_selection.py
src/cage4_eahmarl/training/logger.py
src/cage4_eahmarl/training/metrics.py
src/cage4_eahmarl/training/ppo.py
src/cage4_eahmarl/training/rollout.py
```

这些文件支撑：

- PPO 训练；
- rollout 收集；
- intent/head 选择；
- 指标记录；
- 训练日志和评估日志生成。

### 5.5 Mediator 动作仲裁

```text
src/cage4_eahmarl/mediators/__init__.py
src/cage4_eahmarl/mediators/base.py
src/cage4_eahmarl/mediators/rule_mediator.py
src/cage4_eahmarl/mediators/scoring_mediator.py
```

这些文件支撑 M8 的多智能体动作冲突处理：

- 多个 agent 可能同时对相同 host、subnet 或 service 产生动作；
- mediator 将局部动作意图合并为环境可接受的联合动作；
- rule mediator 和 scoring mediator 可作为不同仲裁方式的对照。

### 5.6 实验聚合与扰动

```text
src/cage4_eahmarl/experiments/__init__.py
src/cage4_eahmarl/experiments/aggregation.py
src/cage4_eahmarl/experiments/m7_spec.py
src/cage4_eahmarl/experiments/perturbations.py
```

虽然 `m7_spec.py` 名称来自前一阶段，但 M8 主线仍复用其中部分实验规格和批量运行约定，因此建议保留。

---

## 6. 不建议进入 M8 clean branch 的源码

建议排除 M15/M16 后续探索模块：

```text
src/cage4_eahmarl/agents/m15_heuristic.py
src/cage4_eahmarl/envs/m16_options.py
src/cage4_eahmarl/models/m15_structured_policy.py
src/cage4_eahmarl/models/m16_bc_policy.py
```

可选排除或谨慎保留：

```text
src/cage4_eahmarl/envs/hetero_risk.py
src/cage4_eahmarl/training/relation_intent_gate.py
```

如果它们属于 M9-M14 或 M16 后续探索，建议不要放入 M8 clean branch。若保留，应在 README 中明确说明它们不是 M8 主线贡献。

---

## 7. 必须上传的 M8 脚本

建议上传：

```text
scripts/train.py
scripts/evaluate.py
scripts/run_m7_batch.py
scripts/aggregate_results.py
scripts/analyze_action_selection.py
scripts/run_rule_baseline.py
scripts/smoke_cage4.py
scripts/audit_m8_keep_strict_alignment.py
```

脚本用途：

| 脚本 | 用途 |
|---|---|
| `train.py` | 训练入口。 |
| `evaluate.py` | 评估入口。 |
| `run_m7_batch.py` | 批量训练与评估调度入口，M8 仍复用该批处理框架。 |
| `aggregate_results.py` | 聚合实验结果，生成 summary、statistics、failure cases、generalization gap 等表格。 |
| `analyze_action_selection.py` | 分析动作选择行为，用于解释策略是否学到结构化行为。 |
| `run_rule_baseline.py` | 运行规则基线。 |
| `smoke_cage4.py` | CAGE4 环境连通性和接口 smoke test。 |
| `audit_m8_keep_strict_alignment.py` | M8 与 KEEP 严格评价口径对齐审计。 |

不建议上传大量 M14/M15/M16 后续脚本，例如：

```text
scripts/analyze_m16_*.py
scripts/train_m15_structured_ppo.py
scripts/train_m16_bc.py
scripts/smoke_m15_*.py
scripts/smoke_m16_*.py
```

---

## 8. 必须上传的 M8 文档

### 8.1 M8 核心实验文档

```text
docs/README.md
docs/04_experiments/m8_claim_evidence.md
docs/04_experiments/m8_decision_protocol.md
docs/04_experiments/m8_keep_comparison_protocol.md
docs/04_experiments/m8_keep_strict_alignment.md
docs/04_experiments/m8_mainline_explainer.md
docs/04_experiments/m8_paper_tables.md
docs/04_experiments/metrics.md
docs/04_experiments/results_summary.md
```

其中最重要的是：

```text
docs/04_experiments/m8_mainline_explainer.md
```

它应作为 M8 主线说明中心，解释：

- M8 主线是什么；
- graph mode 是什么；
- compact core 是什么；
- 实验拓扑是什么；
- 智能体如何分工；
- 为什么采用这种分工；
- 除 return/reward 外还有哪些指标；
- M8 与 KEEP 的严格评价口径如何对齐。

### 8.2 支持性设计文档

建议上传：

```text
docs/01_design/development_design.md
docs/01_design/graph_entity_hmarl_project_document.md
docs/02_cage4_interface/cage4_interface_notes.md
docs/02_cage4_interface/action_catalog.md
docs/02_cage4_interface/observation_schema.md
docs/03_implementation/module_specs.md
docs/03_implementation/testing_plan.md
docs/06_writing/contribution_statement.md
docs/06_writing/paper_outline.md
```

### 8.3 谨慎上传的文档

```text
docs/04_experiments/experiment_records.md
```

该文件可能包含 M9-M16 后续探索记录。若 M8 分支只保留 M8 内容，建议不要原样上传，而是拆出：

```text
docs/04_experiments/m8_experiment_records.md
```

只保留 M8 阶段相关实验记录。

---

## 9. M8 实验结果：上传聚合结果，不上传原始 runs

### 9.1 可上传的聚合结果源目录

```text
runs/m8_gat_qualification_aggregate/
runs/m8_main_final_reduced_aggregate/
runs/m8_main_v2_compact_core_aggregate/
runs/m8_paper_table_confirm_aggregate/
runs/m8_shared_head_collapse_aggregate/
runs/m8_targeted_graph_tradeoff_aggregate/
runs/m8_tiebreak_sensitivity_aggregate/
runs/m8_keep_strict_alignment_20260601/
```

这些目录较小，适合作为论文证据包上传。

### 9.2 推荐复制到 results/m8

由于 `.gitignore` 已经忽略 `runs/`，不建议直接跟踪 `runs/`。更推荐复制到：

```text
results/m8/
```

目标结构：

```text
results/m8/m8_gat_qualification_aggregate/
results/m8/m8_main_final_reduced_aggregate/
results/m8/m8_main_v2_compact_core_aggregate/
results/m8/m8_paper_table_confirm_aggregate/
results/m8/m8_shared_head_collapse_aggregate/
results/m8/m8_targeted_graph_tradeoff_aggregate/
results/m8/m8_tiebreak_sensitivity_aggregate/
results/m8/m8_keep_strict_alignment_20260601/
```

这些目录中通常包含：

```text
*_summary.md
*_results.csv
*_statistics.csv
*_failure_cases.csv
*_generalization_gap.csv
*_all_runs.csv
*_train_runs.csv
*_eval_runs.csv
*_baseline_runs.csv
alignment_audit.json
strict_alignment_rows.csv
```

这些文件能支撑论文表格、统计分析、泛化分析和 KEEP 对齐审计。

---

## 10. 明确不要上传的内容

不要上传整个：

```text
runs/
```

尤其不要上传：

```text
runs/m8_official_style_100x500_dynamic_seed702_eval5001
runs/m8_official_style_pilot_5x500_dynamic_seed702_eval5001
```

原因：

- 原始实验日志体积大；
- 其中一个 M8 official-style 目录约 2.3GB；
- GitHub 不适合保存这种大规模运行产物；
- 原始 runs 可保留在本地，未来如果需要公开，可以放到 Zenodo、OSF 或 Google Drive。

也不要上传：

```text
__pycache__/
.pytest_cache/
*.pyc
*.pt
*.pth
*.ckpt
*.npy
*.npz
logs/
checkpoints/
wandb/
outputs/
```

不要原样上传：

```text
configs/local_cc4.yaml
```

不要上传版权不明 PDF。对于论文资料，建议上传 citation notes、bibliography、paper summary 或 related work 文档，而不是上传原始 PDF。

---

## 11. M8 clean branch 建议保留的测试

建议保留：

```text
tests/test_action_catalog.py
tests/test_cage4_factory.py
tests/test_entity_interface.py
tests/test_graph_builder.py
tests/test_intent_regularization.py
tests/test_m7_experiments.py
tests/test_models.py
tests/test_observation_schema.py
tests/test_preferences.py
tests/test_rule_baseline.py
tests/test_rule_mediator.py
tests/test_run_logger.py
tests/test_scoring_mediator.py
```

这些测试覆盖：

- CAGE4 factory；
- observation schema；
- entity interface；
- graph builder；
- model forward；
- mediator 行为；
- rule baseline；
- metric/logger；
- intent regularization。

不建议在 M8 clean branch 中保留 M15/M16 测试文件，否则会造成仓库主题混乱。

---

## 12. README 中应明确写出的 M8 贡献边界

建议加入英文说明：

```markdown
This branch contains the M8 mainline of the CAGE4 Graph Entity-HMARL project.

M8 focuses on an entity-based hierarchical multi-agent reinforcement learning framework for autonomous cyber defence in CAGE4. The mainline includes graph/entity observation processing, hierarchical policy heads, action mediation, official-style evaluation, robustness/generalization checks, and strict comparison alignment with KEEP-style evaluation protocols.

This branch intentionally excludes later exploratory modules such as M15/M16 behavior cloning, option policies, or structured heuristic extensions, in order to keep the M8 contribution boundary clear.
```

中文说明：

```markdown
本分支只包含 M8 主线内容，目标是展示 CAGE4 Graph Entity-HMARL 的核心方法、实验配置、聚合结果和论文证据。后续 M15/M16 等探索性模块不包含在本分支中，以避免混淆 M8 的贡献边界。
```

---

## 13. 推荐整理方式

### 方案 A：新建干净目录后上传，推荐

```bash
mkdir -p /home/waylandlee/research-proposal/cage4-eahmarl-m8-clean
cd /home/waylandlee/research-proposal/cage4-eahmarl-m8-clean
git init
```

然后从原项目复制本文档列出的文件。

优点：

- 不会污染原始研究目录；
- 不容易误上传 M9-M16 或原始 runs；
- 最适合作为论文 artifact 或公开 GitHub 仓库。

缺点：

- 需要复制文件；
- 后续如果原项目继续变动，需要手动同步。

### 方案 B：在原项目初始化 Git，再建 clean branch

```bash
cd /home/waylandlee/research-proposal/cage4-eahmarl
git init
git checkout -b m8-mainline-clean
```

然后只 `git add` 本文档列出的文件。

优点：

- 不需要新建目录；
- 原项目路径保持不变。

缺点：

- 原项目包含大量 M9-M16 和 runs，需要非常小心；
- 容易误 add 大文件或后续探索文件。

综合建议：**优先采用方案 A**。

---

## 14. 复制清单脚本草案

下面只是草案。真正执行前应再次人工确认。

```bash
SRC=/home/waylandlee/research-proposal/cage4-eahmarl
DST=/home/waylandlee/research-proposal/cage4-eahmarl-m8-clean

mkdir -p $DST
cd $DST
git init

cp $SRC/README.md $DST/
cp $SRC/environment.yml $DST/
cp $SRC/.gitignore $DST/

mkdir -p $DST/configs
cp $SRC/configs/m8*.json $DST/configs/

mkdir -p $DST/src/cage4_eahmarl
mkdir -p $DST/scripts
mkdir -p $DST/tests
mkdir -p $DST/docs
mkdir -p $DST/results/m8
```

后续复制源码、脚本、测试、文档和结果时，应严格按照本文档清单选择。

---

## 15. 推荐 commit 组织方式

建议分成多个 commit：

```text
commit 1: Add M8 core source and runnable scripts
commit 2: Add M8 experiment configs
commit 3: Add M8 documentation and explanation files
commit 4: Add M8 aggregate result tables
commit 5: Add README cleanup and reproduction instructions
```

这样历史更清晰，也更适合给审稿人或合作者展示。

---

## 16. 最终上传前检查表

上传前逐项确认：

- [ ] README 中没有个人绝对路径，或个人路径已替换为 `/path/to/...`。
- [ ] 没有上传 `runs/` 原始大目录。
- [ ] 没有上传 checkpoint、`.pt`、`.pth`、`.ckpt`。
- [ ] 没有上传 `__pycache__`、`.pytest_cache`。
- [ ] 没有上传 `configs/local_cc4.yaml` 原始文件。
- [ ] M8 配置文件完整。
- [ ] M8 核心源码完整。
- [ ] M8 训练、评估、聚合、审计脚本完整。
- [ ] M8 文档完整，尤其是 `m8_mainline_explainer.md`。
- [ ] M8 聚合结果已经复制到 `results/m8/`。
- [ ] M15/M16 后续探索模块没有混入 M8 clean branch，或已在 README 中明确标注为非 M8 主线。
- [ ] 本地能运行至少一次 smoke test。
- [ ] 本地能读取或复核聚合结果。

---

## 17. 一句话结论

M8 clean branch 应上传：

```text
M8 源码 + M8 配置 + M8 脚本 + M8 文档 + M8 聚合结果 + M8 测试
```

不应上传：

```text
原始 runs + checkpoints + 缓存 + 本地路径配置 + M15/M16 后续探索 + 版权不明 PDF
```

这样整理出来的 GitHub 分支最适合作为论文方法展示、实验复现入口和审稿 artifact。
