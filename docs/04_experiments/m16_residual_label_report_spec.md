# M16 Residual Label Report Specification

本文档记录 M16 MPBO 分支在 Stage 28-32 形成的 `reward_neutral_future5_safe_residual` 离线证据链。该证据链的用途是论文中的 residual label specification、负结果边界和方法分析材料，不是 runtime training target、calibrated predictor 或 leaderboard performance 结果。

## 结论

Stage 32 将 Stage 28-31 的已有产物整理为 manuscript evidence table。最终 gate 为：

| Gate | Value |
| --- | --- |
| Stage 32 report gate | `pass_to_manuscript_evidence_table_only` |
| Manuscript use gate | `offline_explanatory_evidence_only` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |
| Large evaluation gate | `hold` |

核心边界：当前证据支持“存在一个可审计的离线 mission-progress residual label”，但不支持“该 label 已经可以训练 auxiliary head / PPO / MAPPO / official-style evaluation”，也不支持“该 label 是可靠校准概率模型”。

## 冻结 Label

Stage 30 冻结的 residual label 定义如下：

```text
eligible(row) = reward_t == 0
positive(row) = eligible(row) and future5_sum >= 0 and future5_bad == 0
negative(row) = eligible(row) and not positive(row)
```

禁止作为 label 输入或训练特征依赖的字段包括：

```text
selected_option
selected_action_type
evidence_reason
delta_label
desired_delta
neutral_delta
adverse_delta
future1_sum
future1_bad
future20_sum
future20_bad
```

## Evidence Table

| Stage | Evidence Role | Key Result | Gate | Paper Use | Limitation |
| --- | --- | --- | --- | --- | --- |
| Stage 28 | reward-neutral residual signal | `385/690` positive/negative rows；reward contrast `0.0000`；best pre-action F1+ `0.4759` | `pass_to_tiny_counterfactual_consistency_audit` | 说明在 `reward_t == 0` 后仍有 delayed safety residual 信号。 | 只是离线诊断，不是 runtime reward 或 policy improvement。 |
| Stage 29 | tiny counterfactual consistency | pooled residual flips `45`；positive/negative flips `40/5`；最强 source 为 `stage10_cap10`，direction consistency `1.0000` | `pass_to_residual_label_specification` | 作为 residual label 对受控替换有局部方向一致性的证据。 | 正向证据集中在 Stage 10 cap10；Stage 14 两组 micro-counterfactual 为零翻转边界。 |
| Stage 30 | frozen label specification | dataset `1075` rows；positive/negative `385/690`；best allowed F1+ `0.7731`；best forbidden F1+ `0.7731` | `pass_to_residual_label_dataset_freeze` | 作为可复现的 residual label 定义和 dataset specification。 | 来自 existing offline logs，不能写成 leaderboard performance。 |
| Stage 31 | calibration boundary | mean allowed AUROC/Brier/ECE `0.5973/0.2369/0.1396`；best allowed AUROC `0.7377` | `hold_calibration_not_reliable` | 作为不训练 runtime head 的负面校准边界。 | 当前 residual label 不足以形成可靠 calibrated probability 或 closed-loop integration。 |

## 论文写法边界

可以写：

- M16 在 M8/M15 之后尝试重新定义 mission-aware objective，并通过 MPBO residual 分支得到一个更干净的 delayed safety label。
- 该 label 在 `reward_t == 0` 子集内有非平凡正负样本和弱 pre-action shortcut risk。
- tiny counterfactual audit 给出了局部方向一致性证据，但证据范围有限。
- calibration preflight 失败，因此作者没有把该 label 接入 runtime，也没有用它训练 auxiliary head。

不能写：

- 不能说 M16 residual label 提升了 CAGE4 closed-loop reward。
- 不能说该 label 已经优于 KEEP 或任何 leaderboard baseline。
- 不能说 Stage 31 形成了可靠 calibrated predictor。
- 不能把 Stage 28-32 作为 `100 episodes x 500 steps` official-style evaluation 的替代证据。

## 产物

| Artifact | Path |
| --- | --- |
| Stage 32 script | `scripts/analyze_m16_mpbo_stage32_report_spec.py` |
| Stage 32 test | `tests/test_analyze_m16_mpbo_stage32_report_spec.py` |
| Stage 32 run directory | `runs/m16_stage32_mpbo_residual_report_spec/` |
| Report summary | `runs/m16_stage32_mpbo_residual_report_spec/summary.md` |
| Report table CSV | `runs/m16_stage32_mpbo_residual_report_spec/m16_mpbo_stage32_report_table.csv` |
| Report table JSON | `runs/m16_stage32_mpbo_residual_report_spec/m16_mpbo_stage32_report_table.json` |
| Report summary JSON | `runs/m16_stage32_mpbo_residual_report_spec/m16_mpbo_stage32_report_summary.json` |

## 下一步

建议下一步只进入论文材料整理或机制边界写作：把 Stage 28-32 做成 residual-label evidence table、negative result / boundary paragraph 和 method limitation。继续禁止 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 或 official-style evaluation，除非后续另有新的低成本 gate 证明该 residual label 的泛化、校准和闭环价值。
