## M8-S4 C4 Low-Intervention Factorized Selector/Controller Gate

C4 tests whether the action-factorization idea can be made paper-cleaner than Stage 3 by adding explicit low-intervention gates. The selector is still evaluation-only and default-off; it reads only the policy candidate slate and public action metadata, then applies rank/score/role/transition/cooldown/timing filters before substituting an action. It does not use KEEP traces, hidden state, rule proposals, future red action, or reward/evaluator changes.

### C4 small matrix result

| Variant | Mean score | Default | Mission | Unseen | Selector rate | Final RR | Restore | Candidate RR | Gate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `s4_c4_f0_original_rule_top5` | `-6612.3` | `-6968.0` | `-7294.0` | `-5575.0` | `0.000` | `0.200` | `0.000` | `0.993` | FAIL |
| `s4_c4_a_rank_margin_rr_top2_lowrate` | `-7542.0` | `-7644.0` | `-7175.0` | `-7807.0` | `0.054` | `0.254` | `0.030` | `0.991` | FAIL |
| `s4_c4_b_restore_timing_top5` | `-6612.3` | `-6968.0` | `-7294.0` | `-5575.0` | `0.000` | `0.200` | `0.000` | `0.993` | FAIL |
| `s4_c4_c_hybrid_mimic_lowrate` | `-7429.7` | `-6885.0` | `-7008.0` | `-8396.0` | `0.110` | `0.301` | `0.052` | `0.991` | FAIL |

Gate rule: score mean must be `> -6129.7`, selector rate `<0.35`, final RR `<=0.45`, Restore `<=0.15`, and invalid/critical block `0.000/0.000`. All C4 variants keep safety clean but fail the score gate; Stage D therefore records No-Go and does not launch 5-seed confirmation.

### Interpretation

`c4_restore_timing` no-ops because the recent-Remove prerequisite rarely aligns with Restore candidates. `c4_rank_margin` and `c4_hybrid_mimic` prove the new controller can keep intervention rate low (`5.4%` and `11.0%`), but those substitutions still lower score. The dominant selected transitions are `AllowTrafficZone->Restore`, `Monitor/Sleep/DeployDecoy->Remove`, `Analyse->Restore`, and `Remove->Restore`; they are interpretable, but not yet reward-positive.

Conclusion: C4 strengthens the negative evidence. The project should not scale this closed-loop selector. Action factorization remains valuable as a mechanism diagnosis and future architecture direction, while the paper-usable S4 mainline remains S4-C1/C3 fair rule-proposal hybrid/controller with disclosed override rate.

## M8-S4 Action Factorization Stage 1-3 and Factorized Selector Small Matrix

This stage converts the current S4 diagnosis into an explicit action factorization experiment. The question is whether the M8 dynamic Graph-HMARL checkpoint already has enough useful `Remove/Restore` candidates in its slate, and whether a simple `action type + target entity` selector can release that signal without the fair rule-proposal controller.

### Stage 1 diagnostic readout

| Evidence | Selected RR | Final RR | Restore | Candidate top RR | Intervention |
| --- | ---: | ---: | ---: | ---: | ---: |
| M8 original S4-E1 default | `0.200` | `0.200` | `0.000` | `0.800` with top-3 | `0.000` |
| S4-C3 fair hybrid default 100x500 | `0.200` pre-hybrid | `0.331` | `0.084` | `0.797` with top-3 | hybrid override `0.152` |
| Stage 3 baseline top5 | `0.200` | `0.200` | `0.000` | `~0.993` with top-5 | `0.000` |

Interpretation: the learned policy often has `Remove/Restore` somewhere in the candidate slate, but its final submitted action keeps a rigid `0.2` RR rhythm and almost never restores. S4-C3 works because the disclosed controller changes a small but targeted subset of decisions.

### Stage 3 small matrix

| Variant | Mean score | Selector rate | Final RR | Restore | Invalid/Critical | Reading |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `s4_f0_original_rule_top5` | `-6612.3` | `0.000` | `0.200` | `0.000` | `0.000/0.000` | one-episode pure M8 baseline with top-5 diagnostics |
| `s4_f1_factorized_rr_nonrr_candidate_top5` | `-8034.7` | `0.790` | `0.990` | `0.416` | `0.000/0.000` | too much non-RR to RR substitution; harms score |
| `s4_f2_factorized_rr_all_candidate_top5` | `-6129.7` | `0.924` | `0.990` | `0.549` | `0.000/0.000` | slight small-matrix mean improvement but intervention is far too high |
| `s4_f3_factorized_restore_nonrr_candidate_top5` | `-8193.3` | `0.422` | `0.622` | `0.422` | `0.000/0.000` | Restore-only rescue over-fires and hurts score |

The top transition pattern is repeated `AllowTrafficZone -> Restore` and `Analyse -> Restore`, often every eligible step. This confirms that the naive selector is not a paper-ready controller: it ignores timing/state and turns candidate availability into excessive action replacement.

### Claim boundary

Stage 2/3 should be written as mechanism evidence, not as a new best result. It supports two claims: first, action type and target entity should be separated in future learned architectures; second, the present S4 paper mainline remains the fair rule-proposal hybrid/controller, because it achieves much stronger reward-gap reduction with about `15%` disclosed override rather than `42-92%` blind selector substitutions.

## M8-S4 S4-C3 Rule-Always-RM Official-Style Default 100x500

S4-C3 completes the larger official-style default-eval confirmation for the S4-C1 best fair hybrid/controller. The run uses the frozen M8 seed702 dynamic Graph-HMARL checkpoint and the disclosed `restore_remove_always` fair `RuleBaseline` proposal. It does not use KEEP weights/traces, hidden state, future red action, reward/evaluator changes, or held-out seed tuning.

| Metric | Value |
| --- | ---: |
| Episodes x steps | `100 x 500` |
| Scenario | `default_eval` |
| Eval seed group | `5001` |
| Mean step score | `-2321.03` |
| Delta vs M8 S4-E1 `-6754.2` | `+4433.2` |
| Delta vs previous S4-R1 hybrid `-4597.8` | `+2276.8` |
| Delta vs S4-R1 pure rule `-3010.2` | `+689.2` |
| Gap to KEEP strict `-195.1` | `-2125.9` |
| Hybrid override rate | `0.152` (`37944/249500`) |
| Restore / traffic-control rate | `0.084 / 0.170` |
| Invalid / critical block | `0.000 / 0.000` |

Interpretation: S4-C3 confirms that the S4-C1 `rule_always_rm` hybrid/controller remains strong at a larger default-eval scale, with safety still clean. The result should be written as fair hybrid/controller reward-gap reduction, not as pure learned-policy capability or KEEP-level performance. It is default-only evidence; mission-shift and unseen official-style confirmation remain separate questions.

### Current S4 ranking after S4-C3

| Evidence | Score | Override rate | Claim boundary |
| --- | ---: | ---: | --- |
| S4-C1 `rule_always_rm` 5-seed confirm | `-2175.0` | `0.155 +/- 0.017` | strongest multi-seed fair hybrid/controller evidence |
| S4-C3 official-style default `100x500` | `-2321.0` | `0.152` | larger default-only fair hybrid/controller confirmation |
| S4-R1b `rule_always_rm_confirm_2x500` | `-2430.2` | `0.143` | short confirm evidence |
| S4-C2 best selected-type | `-2929.3` | `0.133` | lower-override tradeoff, not new best |
| S4-R1 pure rule baseline | `-3010.2` | n/a | fair rule baseline/reference |
| M8 S4-E1 original | `-6754.2` | `0.000` | pure M8 checkpoint under strict S4 eval |
| KEEP strict reproduced | `-195.1` | n/a | external fixed-topology baseline |

## M8-S4 S4-C2 Low-Override Selected-Type Fair Hybrid Sweep

S4-C2 tests whether the strong S4-C1 hybrid can be made more paper-friendly by reducing the rule override rate. The key change is `restore_remove_when_selected_type`: the policy still selects an action first, and the fair `RuleBaseline` proposal may override to `Remove/Restore` only when the selected action type belongs to a disclosed configured set. No KEEP weights/traces, hidden state, future red action, or reward/evaluator changes are used.

### S4-C2 selected-type sweep (9 variants x 3 scenarios x 1 episode x 500)

| Variant | Overall | Delta vs M8 S4-E1 | Delta vs old S4-R1 hybrid | Delta vs S4-R1 pure rule | Default | Mission | Unseen | Override rate | Restore | Traffic | Invalid/Critical |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `s4_c2_sel_sma_allow_deploy_remove` | -2929.3 | +3824.9 | +1668.5 | +80.9 | -3761.0 | -3023.0 | -2004.0 | 0.133 | 0.074 | 0.171 | 0.000/0.000 |
| `s4_c2_sel_sma_deploy_remove` | -3340.3 | +3413.9 | +1257.5 | -330.1 | -3831.0 | -3052.0 | -3138.0 | 0.115 | 0.067 | 0.200 | 0.000/0.000 |
| `s4_c2_sel_sma_remove` | -3568.7 | +3185.5 | +1029.1 | -558.5 | -3160.0 | -4424.0 | -3122.0 | 0.105 | 0.062 | 0.200 | 0.000/0.000 |
| `s4_c2_sel_sm` | -4243.0 | +2511.2 | +354.8 | -1232.8 | -4390.0 | -4588.0 | -3751.0 | 0.045 | 0.027 | 0.200 | 0.000/0.000 |
| `s4_c2_sel_sma` | -4466.7 | +2287.5 | +131.1 | -1456.5 | -4536.0 | -5146.0 | -3718.0 | 0.094 | 0.052 | 0.200 | 0.000/0.000 |

### Interpretation

S4-C2 does not find a stronger low-override approximation to S4-C1. The best selected-type variant reaches `-2929.3`, which matches the earlier S4-R1b compact best but is much weaker than the S4-C1 multi-seed mean `-2175.0`. It still uses `13.3%` rule override. The cleanest low-override variant, `s4_c2_sel_sm`, drops override to `4.5%` but falls to `-4243.0`.

This means the current reward gain depends heavily on rule proposal control over key Remove/Restore timing. S4-C2 should be used as override-performance tradeoff evidence: lower override gates are cleaner, but the reward is not yet strong enough; higher-performing variants must be disclosed as fair hybrid/controllers.

### Current S4 ranking after S4-C2

| Evidence | Score | Override rate | Claim boundary |
| --- | ---: | ---: | --- |
| S4-C1 `rule_always_rm` 5-seed confirm | -2175.0 | 0.155 +/- 0.017 | strongest fair hybrid/controller evidence |
| S4-R1b `rule_always_rm_confirm_2x500` | -2430.2 | 0.143 | short confirm evidence |
| S4-C2 best selected-type | -2929.3 | 0.133 | lower-override tradeoff, not new best |
| S4-R1 pure rule baseline | -3010.2 | n/a | fair rule baseline/reference |
| S4-C2 lowest override `sel_sm` | -4243.0 | 0.045 | paper-cleaner but reward-weak diagnostic |
| M8 S4-E1 original | -6754.2 | 0.000 | pure M8 checkpoint under strict S4 eval |
| KEEP strict reproduced | -195.1 | n/a | external fixed-topology baseline |

## M8-S4 S4-C1 Rule-Always-RM Multi-Seed Strict-Aligned Confirmation

S4-C1 固定 S4-R1b best `rule_always_rm`，不再调 variant，做 `5 eval seed groups × 3 scenarios × 1 episode × 500 steps` 的多 seed 确认。该阶段仍是 **fair hybrid/controller**：policy 先产出动作，fair `RuleBaseline` proposal 可用 `restore_remove_always` 覆盖为 `Remove/Restore`。所有 override 均从 `action_selection.jsonl` 统计并披露；不使用 KEEP weights/traces、hidden state、future red action 或 reward/evaluator 修改。

### Overall S4-C1 result

| Metric | Value |
| --- | ---: |
| Runs | 15 |
| Score mean ± std | -2175.0 ± 881.9 |
| Score 95% CI | [-2621.3, -1728.7] |
| Δ vs M8 S4-E1 `-6754.2` | +4579.2 |
| Δ vs S4-R1b confirm `-2430.2` | +255.2 |
| Δ vs S4-R1 pure rule `-3010.2` | +835.2 |
| Gap to KEEP strict `-195.1` | -1979.9 |
| Override rate mean ± std | 0.155 ± 0.017 |
| Override rate 95% CI | [0.146, 0.164] |
| Restore / traffic-control rate | 0.086 / 0.168 |
| Invalid / critical block | 0.000 / 0.000 |
| Override proposal Remove / Restore | 2582 / 3223 |

### By scenario

| Scenario | n | Score mean | Score std | 95% CI | Override mean | Restore | Traffic | Invalid | Critical |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `default_eval` | 5 | -2681.8 | 859.6 | [-3435.3, -1928.3] | 0.149 | 0.083 | 0.172 | 0.000 | 0.000 |
| `mission_preference_shift` | 5 | -2127.6 | 895.8 | [-2912.8, -1342.4] | 0.153 | 0.084 | 0.170 | 0.000 | 0.000 |
| `unseen_seed_eval` | 5 | -1715.6 | 770.3 | [-2390.8, -1040.4] | 0.164 | 0.091 | 0.162 | 0.000 | 0.000 |

结论：S4-C1 确认 `rule_always_rm` 是当前最强 fair non-KEEP hybrid/controller evidence。它把 M8-S4 reward 从 `-6754.2` 拉近到多 seed mean `-2175.0`，并且 invalid/critical block 始终为 0。但它仍与 KEEP strict `-195.1` 有约 `1980` 分差距，且平均 `15.5%` 动作由 rule proposal override。因此论文中应写成 **reward-gap reduction / fair fixed-topology hybrid controller**，不能写成纯 M8 policy 或 KEEP-level performance。

## M8-S4 S4-R1b Rollout-Time Fair Hybrid Sweep

S4-R1b 在 S4-T1/S4-T1b 纯 warm-start No-Go 后，转向 **rollout-time fair rule proposal**：policy 仍先产出动作，但 fair rule/rhythm proposal 可在公开触发条件下覆盖。该阶段的关键是把 override rate 单独统计，避免把规则接管误写成 learned-policy improvement。所有变体不使用 KEEP weights/traces、hidden state、future red action 或 reward/evaluator 修改。

### S4-R1b compact sweep（7 variants × 3 scenarios × 1 episode × 500）

| Variant | Overall | Δ vs M8 S4-E1 | Δ vs old S4-R1 hybrid | Default | Mission | Unseen | Override rate | Restore | Traffic | Invalid | Critical |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `s4_r1b_rule_always_rm` | -2929.3 | +3824.9 | +1668.5 | -3761.0 | -3023.0 | -2004.0 | 0.133 | 0.074 | 0.171 | 0.000 | 0.000 |
| `s4_r1b_rule_idle_rm_strictidle` | -4243.0 | +2511.2 | +354.8 | -4390.0 | -4588.0 | -3751.0 | 0.045 | 0.027 | 0.200 | 0.000 | 0.000 |
| `s4_r1b_rule_idle_rm` | -4466.7 | +2287.5 | +131.1 | -4536.0 | -5146.0 | -3718.0 | 0.094 | 0.052 | 0.200 | 0.000 | 0.000 |
| `s4_r1b_rule_idle_all_defense` | -4466.7 | +2287.5 | +131.1 | -4536.0 | -5146.0 | -3718.0 | 0.094 | 0.052 | 0.200 | 0.000 | 0.000 |
| `s4_r1b_rhythm_maint25_always_rm` | -4492.0 | +2262.2 | +105.8 | -4437.0 | -5149.0 | -3890.0 | 0.252 | 0.143 | 0.141 | 0.000 | 0.000 |
| `s4_r1b_rule_idle_rm_analyse` | -4656.3 | +2097.9 | -58.5 | -4536.0 | -5146.0 | -4287.0 | 0.108 | 0.051 | 0.200 | 0.000 | 0.000 |
| `s4_r1b_rhythm_maint25_idle_rm` | -5559.3 | +1194.9 | -961.5 | -5748.0 | -7058.0 | -3872.0 | 0.144 | 0.080 | 0.200 | 0.000 | 0.000 |

### S4-R1b best confirm（rule_always_rm, 2 × 500 × 3 scenarios）

| Scenario | Score | Δ vs M8 S4-E1 scenario | Override rate | Restore | Traffic | Invalid | Critical |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `default_eval` | -2702.0 | +4602.0 | 0.144 | 0.081 | 0.173 | 0.000 | 0.000 |
| `mission_preference_shift` | -2513.0 | +4639.0 | 0.143 | 0.079 | 0.170 | 0.000 | 0.000 |
| `unseen_seed_eval` | -2075.5 | +3731.0 | 0.141 | 0.078 | 0.172 | 0.000 | 0.000 |
| **Overall** | **-2430.2** | **+4324.0 vs M8 S4-E1 overall** | **0.143** | **0.079** | **0.171** | **0.000** | **0.000** |

解释：`rule_always_rm` 是目前公平追 KEEP 中最强的 non-KEEP hybrid 结果。它比旧 S4-R1 conservative hybrid `-4597.8` 明显更强，也超过 pure fair rule baseline `-3010.2`。但它的 `restore_remove_always` gate 会覆盖 policy 的非 idle 动作，确认矩阵中有 `2137/14970` 次 override，proposal Remove/Restore 分别为 `952/1185`。因此论文中必须表述为 **disclosed fair rule-proposal hybrid/controller**，不能写成 M8 policy 自主学到 KEEP-like behavior。该结果仍远弱于 KEEP strict `-195.1`，但已把 reward gap 从 M8 S4-E1 `-6754.2` 拉近到 `-2430.2`。

## M8-S4 S4-T1b Balanced Rule-Guided Warm-Start Gate

S4-T1b 针对 S4-T1 naive BC 的塌缩问题加入透明 class-balance profile：下调 `Monitor/Sleep`，上调 `Remove/Restore/Recover`，但仍只使用 fair `RuleBaseline + Scenario4RuleMediator`，不使用 KEEP teacher/traces/weights、hidden state、future red action 或 reward/evaluator 修改。

### S4-T1b training rollout

| Run | Balance profile | Teacher score | Teacher Restore rate | Mean supervised loss | Latest loss |
| --- | --- | ---: | ---: | ---: | ---: |
| `m8_s4_t1b_balanced_warmstart_gate_1x500_seed2302` | `recover_restore` | -2021.0 | 0.0922 | 3.9352 | 0.5881 |

### S4-T1b evaluation matrix

| Scenario | Score | Delta vs M8 S4-E1 scenario | Delta vs S4-T1 naive overall | Restore rate | Traffic ctrl | Intent collapse | Intent prob entropy | Invalid | Critical block |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `default_eval` | -6698.5 | +605.5 | -122.5 | 0.000 | 0.000 | 4.0 | 1.536 | 0.000 | 0.000 |
| `mission_preference_shift` | -6698.5 | +453.5 | -122.5 | 0.000 | 0.000 | 4.0 | 1.536 | 0.000 | 0.000 |
| `unseen_seed_eval` | -6331.0 | -524.5 | +245.0 | 0.000 | 0.000 | 4.0 | 1.536 | 0.000 | 0.000 |
| **Overall** | **-6576.0** | **+178.2 vs M8 S4-E1 overall** | **+0.0** | **0.000** | **0.000** | **4.0** | **1.536** | **0.000** | **0.000** |

结论：S4-T1b 仍是 **No-Go**。相比 S4-T1 naive，class weighting 确实把 agent-intent collapse 从 `5.0` 降到 `4.0`、intent-prob entropy 提升到约 `1.536`；但 policy 在闭环评估中仍然 `Restore rate=0.000`，reward 完全没有变好。说明问题不是单纯 supervised target 类别不平衡，而是闭环动作时机/目标选择和 rollout 分布偏移。下一步应停止扩大纯 BC，转向 S4-R1b rollout-time fair proposal/hybrid sweep。

## M8-S4 S4-T1 Rule-Guided Warm-Start First Gate

S4-T1 第一小门测试“能否在不使用 KEEP 的情况下，用 fair Scenario4 rule teacher 把基础 Restore/Remove 节奏蒸馏进 M8 policy”。训练 teacher 为 `RuleBaseline + Scenario4RuleMediator`，只使用公开 Scenario4 topology、当前 observation、legal action mask 和自身规则记忆；不使用 KEEP weights、KEEP action traces、hidden simulator state、future red action，也不修改 reward/evaluator。

### S4-T1 training rollout

| Run | Teacher | Steps | Teacher score | Teacher Restore rate | Mean supervised loss | Latest loss |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `m8_s4_t1_rule_guided_warmstart_gate_1x500_seed2201` | `RuleBaseline + Scenario4RuleMediator` | 500 | -3124.0 | 0.0866 | 3.1159 | 2.5814 |

### S4-T1 evaluation matrix

| Scenario | Score | Delta vs M8 S4-E1 scenario | Restore rate | Traffic ctrl | Intent collapse | Invalid | Critical block |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `default_eval` | -6698.5 | +605.5 | 0.000 | 0.000 | 5.0 | 0.000 | 0.000 |
| `mission_preference_shift` | -6698.5 | +453.5 | 0.000 | 0.000 | 5.0 | 0.000 | 0.000 |
| `unseen_seed_eval` | -6331.0 | -524.5 | 0.000 | 0.000 | 5.0 | 0.000 | 0.000 |
| **Overall** | **-6576.0** | **+178.2 vs M8 S4-E1 overall** | **0.000** | **0.000** | **5.0** | **0.000** | **0.000** |

结论：S4-T1 naive supervised warm-start **No-Go**。teacher rollout 本身有 Restore rhythm 且安全，但 warm-start 后的独立 policy evaluation 重新塌缩到几乎不 Restore、不做 traffic-control 的低熵行为；overall 只比 M8 S4-E1 好 `+178.2`，显著弱于 S4-R1 hybrid `-4597.8` 和 S4-R1 pure rule `-3010.2`。因此下一步不应直接放大 naive BC，而应改成 balanced/non-collapse rule-guided training 或 rollout-time rule proposal gating。

# 实验结果汇总

本文件用于汇总已完成运行，并对比不同基线、消融实验和泛化实验。


## M8-S4 S4-R1 Fair Non-KEEP Rule/Rhythm Baseline and Hybrid

S4-R1 在 S4-D1 reward-driver 诊断之后，验证“基础防御节奏”是否能公平追回 M8 与 KEEP 的 reward gap。所有 S4-R1 方法只使用 public Scenario4 topology、observable alerts、legal action mask 和自身动作记忆，不使用 KEEP teacher/traces/weights、hidden state、future red action 或 reward/evaluator 修改。

### S4-R1 pure rule/rhythm baseline

| Variant | Method | Overall | Delta vs M8 S4-E1 | Default | Mission | Unseen | Restore rate | Remove share | Restore share | Invalid | Critical block |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `s4_r1_existing_rule_s4mediator` | `rule` | -3010.2 | +3744.0 | -3207.5 | -3207.5 | -2615.5 | 0.096 | 0.078 | 0.096 | 0.000 | 0.000 |
| `s4_r1_rhythm_maint25_s4mediator` | `scenario4_rhythm` | -3173.2 | +3581.0 | -3332.0 | -3332.0 | -2855.5 | 0.140 | 0.113 | 0.140 | 0.000 | 0.000 |
| `s4_r1_rhythm_remove_restore_s4mediator` | `scenario4_rhythm` | -3381.3 | +3372.9 | -3541.0 | -3541.0 | -3062.0 | 0.100 | 0.102 | 0.100 | 0.000 | 0.000 |
| `s4_r1_rhythm_analyse_restore_s4mediator` | `scenario4_rhythm` | -4615.3 | +2138.9 | -4675.0 | -4675.0 | -4496.0 | 0.087 | 0.088 | 0.087 | 0.000 | 0.000 |

解释：best fair non-KEEP baseline 是 existing `RuleBaseline + Scenario4RuleMediator`，overall `-3010.2`，相比 M8 S4-E1 `-6754.2` 追回 `+3744.0`。这验证了 S4-D1 的判断：M8 缺少 Restore/Remove 基础防御节奏。但该 baseline 仍显著弱于 KEEP reproduced `-195.1`。

### S4-R1 policy + fair rule hybrid

| Scenario | Score | Delta vs M8 S4-E1 scenario | Restore rate | Traffic ctrl | Invalid | Critical block |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `default_eval` | -4781.5 | +2522.5 | 0.056 | 0.200 | 0.000 | 0.000 |
| `mission_preference_shift` | -5510.5 | +1641.5 | 0.047 | 0.200 | 0.000 | 0.000 |
| `unseen_seed_eval` | -3501.5 | +2305.0 | 0.056 | 0.200 | 0.000 | 0.000 |

Hybrid overall `-4597.8`，相比 M8 S4-E1 overall `-6754.2` 改善 `+2156.4`，但弱于 pure rule baseline。说明 sparse rule proposal 能修复一部分 missing Restore signal，但 policy action timing/target selection 仍明显拖累表现。

S4-R1 结论：公平追 KEEP 下一步不应继续堆 evaluation-time topology mask，而应进入更强的 rule-guided hybrid sweep 或 train-time non-KEEP rule-guided warm start，并保留 held-out seeds 防止过拟合。


## M8-S4 Fair KEEP-Chasing Stage S4-E1 Evaluation Matrix

Stage S4-E1 完成第一轮 **evaluation-only** 公平追 KEEP 矩阵。该阶段只使用 CAGE4 Scenario4 的公开拓扑/action metadata，不使用 KEEP 权重、action traces、hidden state、未来 red action，也不修改 reward/evaluator。完整协议见 `docs/04_experiments/m8_s4_fair_keep_protocol.md`，聚合产物见 `runs/m8_s4_fair_keep_eval_matrix_aggregate/`。

| Variant | Overall step score | Delta vs original | Default | Mission shift | Unseen seed | Invalid | Critical block | Traffic ctrl | Soft penalty cand. |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `s4_e0_original_rule` | -6754.2 | +0.0 | -7304.0 | -7152.0 | -5806.5 | 0.000 | 0.000 | 0.200 | 0.398 |
| `s4_e1_mask_soft_rule` | -6754.2 | +0.0 | -7304.0 | -7152.0 | -5806.5 | 0.000 | 0.000 | 0.200 | 0.198 |
| `s4_e2_mask_hard_rule` | -6754.2 | +0.0 | -7304.0 | -7152.0 | -5806.5 | 0.000 | 0.000 | 0.200 | 0.198 |
| `s4_e3_mask_soft_role010_rule` | -6924.7 | -170.5 | -6418.0 | -6504.0 | -7852.0 | 0.000 | 0.000 | 0.200 | 0.198 |
| `s4_e4_mask_soft_role020_rule` | -6924.7 | -170.5 | -6418.0 | -6504.0 | -7852.0 | 0.000 | 0.000 | 0.200 | 0.198 |
| `s4_e5_mask_soft_role010_s4mediator` | -6924.7 | -170.5 | -6418.0 | -6504.0 | -7852.0 | 0.000 | 0.000 | 0.200 | 0.198 |

结论：纯 evaluation-time topology mask 不提升 reward；弱 role prior 在 fixed/default 与 mission shift 上有收益，但 unseen seed 明显变差，因此只能视为 fixed Scenario4 specialization 的诊断信号，不能作为泛化 claim。所有变体 invalid 和 mission-critical block 均为 0，说明 KEEP gap 主要来自有效防御动作、目标选择和动作时机，而不是简单安全约束失败。下一步应进入 train-time prior、fair rule/RL hybrid baseline 和 reward-driver diagnostics。


### S4-D1 Reward-driver diagnostics first pass

在 S4-E1 矩阵之后，新增 `scripts/analyze_m8_s4_reward_drivers.py` 读取 18 个 run 的 `metrics.csv/config.json`，不新增 rollout。关键发现：所有变体 `Restore rate = 0.000`、`No-restore runs = 3/3`，同时 invalid 与 mission-critical block 仍为 `0.000`，traffic-control action rate 稳定约 `0.200`。这说明当前 M8-S4 与 KEEP 的 reward gap 更像是 **主动修复/清除/服务保持节奏不足**，而不是拓扑越界或安全 guard 失败。详细文件见 `runs/m8_s4_fair_keep_eval_matrix_aggregate/m8_s4_fair_keep_eval_matrix_reward_driver_diagnostics.md`。


## M16 Stage 39 MPBO Full Manuscript Claim Audit

Stage 39 在 Stage 38 insertion bundle 之后，对 `docs/06_writing/*.md` 做 full-manuscript claim and placement audit。该阶段只读取 Stage 38 summary、section bundles、placement audit 和现有写作文档，不新增 rollout、不训练 runtime head、不接入 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 或 official-style evaluation。

| Metric | Value |
| --- | ---: |
| Documents scanned | 11 |
| Risky placement/claim hits | 51 |
| Blocker violations | 0 |
| Major violations | 0 |
| Guarded references | 51 |
| Stage 38 placement violations | 0 |
| Stage 39 claim audit gate | `pass_to_section_level_draft_integration_check_only` |
| Manuscript use gate | `section_level_draft_integration_check_only` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |
| Large evaluation gate | `hold` |

关键解释：Stage 39 扫描 11 个写作文档，命中的 51 个 M16 residual-label 风险位置全部位于 guardrail、prohibited claim、Blocked From、Must Exclude、不能推进或下一步边界等受控上下文中，没有发现未限定地把 M16 residual-label 写成 Main Results、KEEP comparison、official-style evaluation、runtime/training 或 closed-loop improvement 的表述。因此它只放行 section-level draft integration consistency check，不提供任何性能、训练或 leaderboard-style 证据。

审计修正说明：Stage 39 初版关键词扫描曾报告 `11` 个 blocker 和 `1` 个 major violation，但复核发现主要来自 `Blocked From`、`Must Exclude`、“当前没有发现以下越界写法”和 `filtering` 被误匹配为 `training` 等规则误报。修正为带上下文窗口和词边界的 claim audit 后，最终结果为 `blocker/major=0/0`。

验证：Stage 39 单测 `8 passed`；Stage 28-39 targeted regression `50 passed`。详细入口见 `docs/06_writing/m16_full_manuscript_claim_audit.md`。



## M16 Stage 38 MPBO Manuscript Insertion Bundle

Stage 38 将 Stage 37 的 insertion plan 转换成按 Discussion、Limitations、Appendix 分组的 manuscript insertion bundle，并执行 placement audit。该阶段只读取 Stage 37 summary、insertion plan、table drafts 和 figure checklist，不新增 rollout、不训练 runtime head、不接入 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 或 official-style evaluation。

| Metric | Value |
| --- | ---: |
| Section bundle rows | 3 |
| Placement audit rows | 8 |
| Placement violations | 0 |
| Stage 38 insertion bundle gate | `pass_to_full_manuscript_claim_audit_only` |
| Manuscript use gate | `full_manuscript_claim_audit_only` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |
| Large evaluation gate | `hold` |

关键解释：Stage 38 将 M16 residual-label 材料分成 Discussion、Limitations 和 Appendix 三个 bundle，并确认 8 个插入项均未被放入 Main Results、KEEP comparison 或 official-style evaluation protocol。该阶段只放行 full manuscript claim audit 和 section-level draft integration，不提供任何 runtime/training 或 official-style evaluation 证据。详细入口见 `docs/06_writing/m16_manuscript_insertion_bundle.md`。

验证：Stage 38 单测 `5 passed`；Stage 28-38 targeted regression `42 passed`。



## M16 Stage 37 MPBO Appendix Material Pack

Stage 37 将 Stage 35/36 放行的写作材料转换成附录表格草稿、图示 checklist 和 manuscript insertion plan。该阶段只读取 Stage 36 summary 和 Stage 35 paragraph/table/figure CSV，不新增 rollout、不训练 runtime head、不接入 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 或 official-style evaluation。

| Metric | Value |
| --- | ---: |
| Table draft rows | 2 |
| Figure checklist rows | 1 |
| Insertion plan rows | 8 |
| Stage 37 appendix pack gate | `pass_to_appendix_material_integration_only` |
| Manuscript use gate | `appendix_material_only` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |
| Large evaluation gate | `hold` |

关键解释：Stage 37 生成了两个可直接转入附录/限制章节的表格草稿：`T-APP-M16-01` residual-label diagnostics 表和 `T-LIM-M16-02` writing guardrails 表；同时生成 `F-DISC-M16-01` evidence-gate flow figure checklist 和 8 条 paragraph/table/figure insertion plan。该结果只服务 Discussion、Limitations 和 Appendix，不进入 Main Results、KEEP comparison 或 official-style evaluation protocol。详细入口见 `docs/06_writing/m16_appendix_material_pack.md`。

验证：Stage 37 单测 `4 passed`；Stage 28-37 targeted regression `37 passed`。



## M16 Stage 36 MPBO Claim Consistency Scan

Stage 36 对 Stage 35 允许进入草稿整合的 M16 residual-label 写作材料做 claim consistency scan。该阶段只读取 Stage 35 summary/checklist 和现有写作文档，不新增 rollout、不训练 runtime head、不接入 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 或 official-style evaluation。

| Metric | Value |
| --- | ---: |
| Documents scanned | 6 |
| Phrase hits | 12 |
| Blocker violations | 0 |
| Major violations | 0 |
| Guarded references | 12 |
| Stage 36 claim scan gate | `pass_to_manuscript_draft_integration_only` |
| Manuscript use gate | `draft_integration_only` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |
| Large evaluation gate | `hold` |

关键解释：Stage 36 扫描了 `m16_claim_evidence_pack.md`、`m16_manuscript_section_pack.md`、`m16_paragraph_table_pack.md`、`contribution_statement.md`、`paper_outline.md` 和 `figures_plan.md`。12 个风险短语命中全部位于 Prohibited/Guardrail/Checklist 等受控上下文，没有发现未限定的 blocker 或 major 越界 claim。因此 M16 residual-label 分支可以进入论文草稿整合和附录表格准备，但仍不能作为 runtime/training、KEEP 对比或 official-style evaluation 证据。详细入口见 `docs/06_writing/m16_claim_consistency_scan.md`。

验证：Stage 36 单测 `4 passed`；Stage 28-36 targeted regression `33 passed`。



## M16 Stage 35 MPBO Paragraph/Table Pack

Stage 35 将 Stage 34 的 section placement 和 writing guardrails 转换成论文可直接使用的 draft-safe paragraphs、appendix table specs、figure spec 和 claim checklist。该阶段只读取 Stage 34 summary/CSV，不新增 rollout、不训练 runtime head、不接入 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 或 official-style evaluation。

| Metric | Value |
| --- | ---: |
| Paragraph rows | 5 |
| Table rows | 2 |
| Figure rows | 1 |
| Checklist rows | 5 |
| Stage 35 paragraph pack gate | `pass_to_manuscript_paragraph_table_pack_only` |
| Manuscript use gate | `paragraph_table_pack_only` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |
| Large evaluation gate | `hold` |

关键解释：Stage 35 不是新的性能实验，而是把 M16 residual-label 分支整理成可审计的论文写作材料。它给出 5 段安全段落、2 个附录/限制表格规格、1 个 evidence-gate 图示建议和 5 条 claim checklist。该分支仍只能放入 Discussion、Limitations 或 Appendix；不能进入 Main Results、KEEP comparison、official-style evaluation protocol、runtime integration 或训练分支。详细写作入口见 `docs/06_writing/m16_paragraph_table_pack.md`。

验证：Stage 35 单测 `4 passed`；Stage 28-35 targeted regression `29 passed`。



## M16 Stage 34 MPBO Manuscript Section Pack

Stage 34 将 Stage 33 的 claim-evidence pack 转换成 manuscript section placement 和 writing guardrails。该阶段只读取 Stage 33 summary/CSV，不新增 rollout、不训练 runtime head、不接入 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 或 official-style evaluation。

| Metric | Value |
| --- | ---: |
| Section rows | 5 |
| Guardrail rows | 5 |
| Stage 34 section pack gate | `pass_to_manuscript_section_planning_only` |
| Manuscript use gate | `section_planning_only` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |

关键解释：Stage 34 明确 M16 residual-label 分支只应放入 Discussion、Limitations 或 Appendix：可以写 method-boundary、offline residual-label diagnostics、source-local counterfactual evidence 和 negative calibration boundary；不能把它放入 Main Results、KEEP comparison 或 official-style evaluation protocol。详细章节放置入口见 `docs/06_writing/m16_manuscript_section_pack.md`。


## M16 Stage 33 MPBO Claim-Evidence Pack

Stage 33 将 Stage 32 的 residual report specification 转换成论文写作 claim-evidence pack。该阶段只读取 Stage 32 summary/table，不新增 rollout、不训练 runtime head、不接入 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 或 official-style evaluation。

| Metric | Value |
| --- | ---: |
| Dataset rows | 1075 |
| Positive rows | 385 |
| Negative rows | 690 |
| Residual flip rows | 45 |
| Supported claims | 5 |
| Prohibited claims | 5 |
| Stage 33 claim pack gate | `pass_to_manuscript_claim_evidence_pack_only` |
| Manuscript use gate | `claim_evidence_pack_only` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |

关键解释：Stage 33 的作用是把 M16 residual label 分支的“可写”和“不可写”边界固定下来。可写的是离线 label specification、reward-neutral residual signal、source-local counterfactual consistency、negative calibration boundary 和 future-work method boundary；不可写的是 closed-loop reward improvement、calibrated predictor、official-style evaluation 替代证据、KEEP/leaderboard baseline 优越性或跨所有 source 泛化。详细写作入口见 `docs/06_writing/m16_claim_evidence_pack.md`。


## M16 Stage 32 MPBO Residual Report Specification

Stage 32 将 Stage 28-31 的 residual label 证据链整理成 manuscript evidence table 和 report specification。该阶段只读取已有 summary/CSV 与 Stage 30 frozen dataset，不新增 rollout、不训练 runtime head、不接入 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 或 official-style evaluation。

| Metric | Value |
| --- | ---: |
| Dataset rows | 1075 |
| Positive rows | 385 |
| Negative rows | 690 |
| Residual flip rows | 45 |
| Stage 28 residual gate | `pass_to_tiny_counterfactual_consistency_for_selected_candidates` |
| Stage 29 counterfactual gate | `pass_to_residual_label_specification` |
| Stage 30 label spec gate | `pass_to_residual_label_dataset_freeze` |
| Stage 31 calibration gate | `hold_calibration_not_reliable` |
| Stage 32 report gate | `pass_to_manuscript_evidence_table_only` |
| Manuscript use gate | `offline_explanatory_evidence_only` |
| Runtime integration gate | `hold` |

关键解释：Stage 32 把 `reward_neutral_future5_safe_residual` 定位为论文可用的离线解释性证据，而不是训练 Go。Stage 28 说明在 `reward_t == 0` 后仍有 delayed safety residual；Stage 29 给出局部 counterfactual consistency，但正向证据集中于 Stage 10 cap10；Stage 30 冻结 label specification 和 dataset；Stage 31 则明确校准可靠性不足。最终结论是：该分支可以进入论文 evidence table / boundary discussion，不能进入 runtime integration、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 或 official-style evaluation。详细写作边界见 `docs/04_experiments/m16_residual_label_report_spec.md`。


## M16 Stage 31 MPBO Residual Calibration Preflight

Stage 31 对 Stage 30 冻结的 `reward_neutral_future5_safe_residual` dataset 做 offline calibration preflight，检查它是否已经适合形成校准概率或 ranking report。该阶段只读冻结 dataset，不新增 rollout、不训练 runtime head、不接入 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 或 official-style evaluation。

| Metric | Value |
| --- | ---: |
| Dataset rows | 1075 |
| Positive rows | 385 |
| Negative rows | 690 |
| Majority AUROC / Brier | 0.5000 / 0.2313 |
| Mean allowed AUROC | 0.5973 |
| Mean allowed Brier | 0.2369 |
| Mean allowed ECE | 0.1396 |
| Mean allowed score gap | 0.0558 |
| Best allowed feature set | `allowed_context` |
| Best allowed AUROC | 0.7377 |
| Best allowed Brier | 0.2143 |
| Best allowed ECE | 0.2103 |
| Best forbidden feature set | `forbidden_full_pre_action` |
| Best forbidden AUROC | 0.7342 |
| Stage 31 calibration gate | `hold_calibration_not_reliable` |
| Runtime integration gate | `hold` |

关键解释：Stage 31 是一个必要的 Hold。冻结 residual label 有一些排序信号，尤其在 seed1667 上 `allowed_context` AUROC 达到 `0.7377`，但跨 seed 平均 AUROC 只有 `0.5973`，平均 Brier `0.2369` 还弱于 majority baseline 的 `0.2313`，说明当前不能把它当作可靠概率或 calibration model。Forbidden features 没有明显优于 allowed context，这是好消息；真正的问题是 calibration reliability 不足。下一步应只做 dataset/report specification，把 residual label 作为可解释离线证据和论文方法定义材料；不能进入 calibrated auxiliary head、runtime integration、trigger-head training、PPO/MAPPO 或放大评估。


## M16 Stage 30 MPBO Residual Label Specification Audit

Stage 30 将 Stage 28-29 放行的 `reward_neutral_future5_safe_residual` 固化为明确 label specification，并用 existing Stage 15/17 delta logs 做 leakage / coverage / heldout audit。该阶段生成离线 residual label dataset，但不训练 policy、不接入 runtime、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 或 official-style evaluation。

**Label definition:** 使用 `reward_t == 0` 的 rows；若 `future5_sum >= 0` 且 `future5_bad == 0`，标为 positive，否则标为 negative。禁止把 `selected_option`、`selected_action_type`、`evidence_reason`、delta labels、`future1` 或 `future20` 字段作为 label 输入。

| Metric | Value |
| --- | ---: |
| Raw rows | 1485 |
| Dataset rows | 1075 |
| Positive rows | 385 |
| Negative rows | 690 |
| Positive run labels | 3 |
| Positive agents | 5 |
| Positive targets | 56 |
| Top positive profile rate | 0.1558 |
| Best allowed F1+ | 0.7731 |
| Best allowed balanced accuracy | 0.7181 |
| Best forbidden F1+ | 0.7731 |
| Best forbidden balanced accuracy | 0.6983 |
| Stage 30 label spec gate | `pass_to_residual_label_dataset_freeze` |
| Runtime integration gate | `hold` |

关键解释：Stage 30 把 residual label 从“候选信号”推进为“可冻结的离线 label specification”。它的覆盖满足最低要求，正例不集中于单一 profile，allowed context 与 forbidden option/reason 特征都没有达到近满分 shortcut。最高 F1+ `0.7731` 出现在 leave-targetkind traffic-edge 情况，但 balanced accuracy 只有 `0.5`，更像类别倾斜而不是可泛化 shortcut。下一步只能围绕冻结后的 residual label dataset 做更小门的 dataset/report specification 或 offline calibration preflight；仍不能启动 runtime integration、trigger-head training、PPO/MAPPO 或放大评估。


## M16 Stage 29 MPBO Residual Counterfactual Consistency Audit

Stage 29 执行 Stage 28 允许的 tiny counterfactual consistency audit：复用已有 paired/counterfactual CSV，检查 `reward_neutral_future5_safe_residual` 在即时 reward 双方都为 `0` 的 paired rows 中，是否会随受控 action/target 替换产生方向一致的 residual label flip。该阶段不新增 rollout、不训练 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 或 official-style evaluation。

| Metric | Value |
| --- | ---: |
| Paired sources | 3 |
| Pooled rows | 1485 |
| Pooled changed rows | 674 |
| Pooled reward-neutral changed rows | 479 |
| Pooled residual flip rows | 45 |
| Positive flips | 40 |
| Negative flips | 5 |
| Direction consistency rate | 1.0000 |
| Mean future5 delta on flips | 3.6667 |
| Top flip transition | `InvestigateHost->MonitorLocal` |
| Stage 29 counterfactual gate | `pass_to_residual_label_specification` |
| Runtime integration gate | `hold` |

| Source | Gate | Changed | Reward-neutral changed | Flips | + Flips | - Flips | Consistency | Reading |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `stage10_cap10` | `pass_counterfactual_consistency_preflight` | 303 | 182 | 45 | 40 | 5 | 1.0000 | 唯一提供正向证据的 paired source；cap10 替换中有足够 residual flips，方向与 future5 delta 完全一致。 |
| `stage14_noalert_monitor` | `hold_no_residual_flip_evidence` | 357 | 289 | 0 | 0 | 0 | 0.0000 | 严格 no-alert Monitor micro-counterfactual 没有 residual flip，只能作为边界证据。 |
| `stage14_remedcool1` | `hold_no_residual_flip_evidence` | 14 | 8 | 0 | 0 | 0 | 0.0000 | remediation cooldown micro-counterfactual 没有 residual flip，只能作为边界证据。 |

关键解释：Stage 29 是 Stage 28 residual label 的第一个 counterfactual preflight pass。它说明在 Stage 10 cap10 paired run 中，`reward_neutral_future5_safe_residual` 不只是静态日志统计，而会随部分受控替换发生方向一致变化：40 个 negative-to-positive flips、5 个 positive-to-negative flips，全部与 `future5_delta` 符号一致。边界同样重要：该证据高度集中于 Stage 10 cap10，Stage 14 两组严格微反事实没有 residual flip。因此 Stage 29 只放行“residual label specification”，即把 residual label 写成更明确的候选目标规格并继续做低成本审计；不能进入 runtime integration、trigger-head training、PPO/MAPPO 或放大评估。


## M16 Stage 28 MPBO Reward-Neutral Residual Audit

Stage 28 针对 Stage 27 暴露的 `reward_t` leakage / reward-only contrast 问题，重新定义 residual 候选：只在即时奖励中性的 `reward_t=0` 行内，检查是否仍存在可用的 future-safety / no-adverse mission-progress 信号。该阶段只读 Stage 15/17 delta logs，不新增 rollout、不训练 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 或 official-style evaluation。

| Metric | Value |
| --- | ---: |
| Rows | 1485 |
| Reward-neutral rows | 1075 |
| Residual candidates | 3 |
| Pass candidates | 2 |
| Partial candidates | 0 |
| Hold candidates | 1 |
| Stage 28 residual gate | `pass_to_tiny_counterfactual_consistency_for_selected_candidates` |
| Runtime integration gate | `hold` |

| Candidate | Gate | Positives | Negatives | Runs+ | Agents+ | Targets+ | Best F1+ | Best BalAcc | Reward Contrast | Reading |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `reward_neutral_future5_safe_residual` | `pass_to_tiny_counterfactual_consistency_audit` | 385 | 690 | 3 | 5 | 56 | 0.4759 | 0.6280 | 0.0000 | 当前最有意义的 residual 候选：在 `reward_t=0` 子集内区分 future5 safe/unsafe，样本和覆盖足够，且 pre-action shortcut 很弱。 |
| `reward_neutral_future1_safe_residual` | `hold_insufficient_residual_support` | 1075 | 0 | 3 | 5 | 89 | 0.0000 | 0.0000 | 0.0000 | future1 在 reward-neutral rows 中全为正，没有负例，不能形成训练或审计目标。 |
| `reward_neutral_no_adverse_delta_residual` | `pass_to_tiny_counterfactual_consistency_audit` | 385 | 690 | 3 | 5 | 56 | 0.4759 | 0.6280 | 0.0000 | 与 `reward_neutral_future5_safe_residual` 在当前日志中等价，可作为别名/语义解释，但不应重复计为独立贡献。 |

关键解释：Stage 28 是 M16 MPBO 分支目前最干净的离线正向信号。它把 Stage 27 的 reward-only 问题进一步剥离：在所有样本即时 reward 都相同的 `reward_t=0` 子集内，`reward_neutral_future5_safe_residual` 仍有 `385/690` 正负样本、覆盖 3 个 seeds、5 个 agents、56 个 targets，并且 pre-action classifier 的 best F1+ 只有 `0.4759`，说明它不是简单 option/reason shortcut。边界也很清楚：这仍然只是离线 residual label，不是 runtime reward，不是 PPO/MAPPO Go。下一步只允许做 tiny counterfactual consistency audit，验证该 residual label 是否对受控 action/target 替换有方向一致性；继续禁止 runtime integration、trigger-head training、PPO/MAPPO 和放大评估。


## M16 Stage 27 / Gate 24B MPBO Shortcut And Leakage Audit

Stage 27 执行 Stage 26 后允许的唯一下一步：只针对 `mission_safe_nonnegative_window` 做 Gate 24B shortcut/leakage audit。该阶段只读 Stage 15/17 delta logs，不新增 rollout、不训练 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 或 official-style evaluation。

| Metric | Value |
| --- | ---: |
| Rows | 1485 |
| Positive rows | 385 |
| Negative rows | 1100 |
| Positive rate | 0.2593 |
| Metric rows | 288 |
| Best pre-action F1+ | 0.7023 |
| Best pre-action balanced accuracy | 0.7240 |
| Shortcut-like feature sets | none |
| Top profile rate | 0.1717 |
| Top positive profile rate | 0.1558 |
| Mean reward positive | 0.0000 |
| Mean reward negative | -1.3591 |
| Reward-only contrast | 1.3591 |
| Gate 24B shortcut gate | `partial_requires_refinement_before_runtime` |
| Runtime integration gate | `hold` |

关键解释：Stage 27 是一个 mixed / partial 结果。正向的一面是，`mission_safe_nonnegative_window` 没有被 `selected_option`、`evidence_reason`、`agent`、`target_kind` 等 pre-action 字段轻易学成近似满分 shortcut；最好的 pre-action head 只有 F1+ `0.7023`、balanced accuracy `0.7240`，远低于 Stage 18/19 那种规则可分满分。负向的一面是，该候选与即时 reward 有明显重合：positive rows 的 mean `reward_t=0.0`，negative rows 的 mean `reward_t=-1.3591`，触发 `reward_t_leakage_or_reward_only_contrast`。因此它不能直接作为新的训练 reward 或 runtime auxiliary target。下一步应先把 `mission_safe_nonnegative_window` 改成更不 reward-only 的 mission-progress / delayed-outcome label，或做 tiny counterfactual consistency audit，检查它是否比即时 reward 更能解释安全、恢复、流量和多智能体协调变化。继续禁止 runtime integration、trigger-head training、PPO/MAPPO 和放大评估。


## M16 Stage 26 / Gate 24A v2 MPBO Candidate Coverage Audit

Stage 26 继续执行 Stage 25 允许的唯一低成本下一步：只针对 `mission_safe_nonnegative_window` 与 `coordination_diversity_proxy` 两个 MPBO v2 候选做 Gate 24A v2 coverage / shortcut audit。该阶段只读 existing logs，不新增 rollout、不训练 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 或 official-style evaluation。

| Metric | Value |
| --- | ---: |
| Delta rows | 1485 |
| Observation-state rows | 1980 |
| Candidates | 2 |
| Pass candidates | 1 |
| Partial candidates | 1 |
| Hold candidates | 0 |
| MPBO Gate 24A v2 gate | `pass_to_gate24b_for_selected_candidates` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |
| Large evaluation gate | `hold` |

| Candidate | Gate | Positives | Negatives | Runs+ | Agents+ | Targets+ | Future5 gap | Reading |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `mission_safe_nonnegative_window` | `pass_to_gate24b_shortcut_leakage_audit` | 385 | 1100 | 3 | 5 | 56 | 6.7727 | 当前唯一通过 Gate 24A v2 的候选；正例覆盖 3 个 delta seeds、5 个 agents、56 个 targets，top target rate `0.1351`、top option rate `0.5403`，未触发 concentration 或 coverage reason。 |
| `coordination_diversity_proxy` | `partial_needs_v2_refinement` | 222 | 1378 | 2 | 5 | 66 | 2.0232 | 样本量和 agent/target 覆盖足够，但正例只来自 2 个 state diagnostic labels，leave-seed passes 只有 2，触发 `insufficient_positive_run_labels` 与 `insufficient_leave_seed_passes`。 |

关键解释：Stage 26 是一个有限正向结果。它把 Stage 25 的两个 proxy 候选进一步筛成“一个可进入 Gate 24B 的候选”和“一个仍需重定义/补日志的候选”。`mission_safe_nonnegative_window` 可以进入下一步 shortcut/leakage audit，但它仍只是离线 objective candidate，不是可直接 scalar 化训练的 reward，也不是 runtime auxiliary head Go。`coordination_diversity_proxy` 暂不能作为稳健 coordination 组件进入 Gate 24B，因为正例来源的 run-label 覆盖不足。下一步只允许对 `mission_safe_nonnegative_window` 做 Gate 24B shortcut/leakage audit，例如 option/reason/agent/target classifier、leave-agent/target/family split、reward-only label 对照和 temporal leakage 检查；继续禁止 runtime integration、trigger-head training、PPO/MAPPO 和放大评估。


## M16 Stage 25 MPBO v2 Feasibility Audit

Stage 25 针对 Gate 24A 的 partial 结果，重新提出一组更保守的 MPBO v2 candidate definitions，并只用 existing logs 做 feasibility audit。该阶段不新增 rollout、不训练 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 放大评估。

| Metric | Value |
| --- | ---: |
| Delta rows | 1485 |
| Observation-state rows | 1980 |
| V2 candidates | 5 |
| Pass candidates | 2 |
| Partial candidates | 2 |
| Hold candidates | 1 |
| MPBO v2 feasibility gate | `candidate_components_found_for_gate24a_v2` |
| Runtime integration gate | `hold` |

| Candidate | Gate | Positives | Negatives | Reading |
| --- | --- | ---: | ---: | --- |
| `mission_safe_nonnegative_window` | `candidate_for_gate24a_v2` | 385 | 1100 | 覆盖 5 agents / 56 targets，未被单一 option/reason 支配，可进入 Gate 24A v2 复核。 |
| `coordination_diversity_proxy` | `candidate_for_gate24a_v2` | 222 | 1378 | 覆盖 5 agents / 66 targets，未被单一 option/reason 支配，但仍是 proxy。 |
| `traffic_control_contrast` | `partial_shortcut_risk` | 69 | 184 | 正例仍完全由 `BlockRiskyTraffic` / `BlockTrafficZone` / `blockable_noncritical_edge` 支配。 |
| `information_gain_contrast` | `partial_shortcut_risk` | 549 | 618 | 正例仍完全由 `InvestigateHost` / `Analyse` / `no_host_alert` 支配。 |
| `threat_reduction_not_rule_locked` | `hold_insufficient_v2_label_support` | 0 | 1242 | 排除直接 `RemoveUserCompromise|host_alert` shortcut 后没有剩余 threat reduction 正例。 |

关键解释：Stage 25 是 Stage 24A 后的第一个正向转折，但还不是训练 Go。它说明 MPBO v2 中有两个 proxy 组件值得进入下一轮更严格的 Gate 24A v2：`mission_safe_nonnegative_window` 和 `coordination_diversity_proxy`。同时，threat/traffic/information 三个组件仍暴露出旧问题：要么没有非规则正例，要么仍由 option/action/reason 完全支配。下一步应只对这两个候选做 Gate 24A v2 schema/shortcut/coverage 复核，不能直接进入 Gate 24B、runtime integration 或训练。

## M16 Gate 24A MPBO Schema And Coverage Audit

Gate 24A 执行 Stage 24 允许的第一步：只读取 existing logs，检查 MPBO 五个组件是否可计算、是否有正负样本、是否已经被 option/action/reason/agent/target shortcut 污染。该阶段不新增 rollout、不训练 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 放大评估。

| Metric | Value |
| --- | ---: |
| Delta rows | 1485 |
| Observation-state rows | 1980 |
| MPBO components | 5 |
| Computable components | 5 |
| Pass components | 0 |
| Partial components | 5 |
| Hold components | 0 |
| MPBO schema coverage gate | `partial_redesign_required_before_shortcut_audit` |
| Runtime integration gate | `hold` |

| Component | Gate | Positives | Negatives | Main Issue |
| --- | --- | ---: | ---: | --- |
| `mission_service_stability` | `partial_insufficient_label_support` | 0 | 69 | 没有 mission repair 正例；mission-critical collateral metadata 仍不显式。 |
| `threat_reduction_progress` | `partial_shortcut_risk` | 174 | 20 | 正例完全由 `RemoveUserCompromise` / `Remove` / `host_alert` 支配。 |
| `traffic_risk_control` | `partial_insufficient_label_support` | 69 | 0 | 有 traffic 正例但无负例；正例完全由 `BlockRiskyTraffic` / `BlockTrafficZone` / `blockable_noncritical_edge` 支配。 |
| `information_gain_value` | `partial_shortcut_risk` | 549 | 618 | 正例完全由 `InvestigateHost` / `Analyse` / `no_host_alert` 支配。 |
| `coordination_balance` | `partial_insufficient_label_support` | 0 | 0 | 只有覆盖字段，缺少可标注的正负 coordination outcome。 |

关键解释：Gate 24A 是一个有用的 partial 结果。它说明 MPBO 的五个组件在现有日志上都有一定字段基础，但没有任何组件达到“可进入 24B shortcut/leakage audit”的标准。威胁减少和信息增益仍然被 option/action/reason 完全支配；mission stability、traffic control 和 coordination balance 的正负样本不完整。当前不能训练、不能 runtime integration，也不能进入大评估。下一步应该先修改 MPBO 组件定义或补充更明确的字段/标签设计，而不是直接执行 Gate 24B。

## M16 Stage 24 Mission-Aware Objective Redesign Plan

Stage 24 根据 Stage 23 的 closure gate，停止当前 auxiliary/objective 子分支的小修，转向重新定义 M16 的 mission-aware objective。该阶段只产出设计规格和后续离线门控计划，不新增 rollout、不训练 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 放大评估。

新 objective family 定名为 **Mission-Progress Balanced Objective (MPBO)**。它不是单个二分类标签，而是一个 mission-progress 向量，至少包含：

| Component | Purpose | Main Risk It Avoids |
| --- | --- | --- |
| `mission_service_stability` | 保持 mission-critical 服务可达、未受关键阻断。 | 不把普通 traffic block 误当成全局收益。 |
| `threat_reduction_progress` | 衡量 confirmed compromise / malicious activity 是否减少。 | 不只复刻 `RemoveUserCompromise|host_alert` 规则。 |
| `traffic_risk_control` | 控制非关键 risky traffic，同时避免 mission-critical collateral damage。 | 不重复 Stage 21-22 的 fixed agent/target traffic clue。 |
| `information_gain_value` | 区分有信息增益的 probe 与 no-gain repeated probe。 | 不退化为 all-Analyse 或 all-Monitor。 |
| `coordination_balance` | 衡量多智能体责任区覆盖与重复动作抑制。 | 不依赖固定 agent 小格子。 |

Stage 24 设定三个低成本门控：

| Gate | Goal | Allowed | Forbidden |
| --- | --- | --- | --- |
| 24A schema and coverage audit | 检查现有日志是否足以计算 MPBO 组件。 | 只读 existing logs，统计字段覆盖、正负样本和 shortcut contamination。 | 训练、runtime head、新 rollout、`2/5/100 x 500`。 |
| 24B shortcut and leakage audit | 检查 MPBO 是否只是 option/reason/agent/target 代理。 | 离线 classifier、profile、leave-agent/target/family split。 | closed-loop eval、PPO/MAPPO。 |
| 24C tiny counterfactual consistency audit | 检查 MPBO 是否比 reward-only labels 更能响应受控替换。 | 先复用既有 paired/counterfactual logs；必要时再申请 tiny `1 x 100` diagnostic。 | 直接 `1 x 500` 或更大评估、训练。 |

Stage 24 的立即下一步是实现 `scripts/analyze_m16_mpbo_schema_coverage.py` 和 `tests/test_analyze_m16_mpbo_schema_coverage.py`，输出 `runs/m16_stage24_mpbo_schema_coverage_existing_logs/`。这个 Gate 24A 只回答“哪些 MPBO 组件可计算、哪些缺字段、哪些有正负样本、哪些被 shortcut 污染”，不声明性能。

关键解释：Stage 24 是 M16 的方向重设，不是性能推进。它把 Stage 18-23 的失败经验转成新的 objective 约束：不直接依赖 `option+reason`，不依赖固定 agent/target，不把单一 traffic-edge 小格子当目标，不靠 reward-only 短窗口标签。只有 Gate 24A/24B/24C 逐步通过后，才允许讨论是否进入更小规模的 runtime 诊断；当前所有训练和大评估继续 Hold。

详细规格见 `docs/04_experiments/m16_mission_objective_redesign_plan.md`。

## M16 Stage 23 Auxiliary / Objective Branch Closure Audit

Stage 23 汇总 Stage 18-22 的离线证据链，目标是判定当前 M16 auxiliary/objective 子分支是否还值得继续小修，还是应该收敛为负结果/边界诊断并重设 mission-aware objective。该阶段只读取既有 summary JSON，不新增 rollout、不训练 policy、不运行 PPO/MAPPO、不进入任何 `2/5/100 x 500` 放大评估。

| Metric | Value |
| --- | --- |
| Evidence rows | 5 |
| Positive evidence count | 2 |
| Blocking evidence count | 4 |
| Runtime hold count | 5 |
| Branch closure gate | `close_auxiliary_objective_branch_as_no_go_boundary` |
| Runtime integration gate | `hold` |
| Training gate | `hold` |
| Large evaluation gate | `hold` |
| Recommended next action | `stop_current_auxiliary_objective_branch_and_redesign_mission_aware_objective` |

| Stage | Gate | Runtime | Reading | Blocking signal |
| --- | --- | --- | --- | --- |
| 18 | `pass` | `hold` | `offline_learnable_but_no_added_value` | auxiliary head matches option+reason rule baseline |
| 19 | `hold` | `hold` | `rule_dependency_confirmed` | reason-only reaches perfect separation; option-only drops |
| 20 | `hold` | `hold` | `family_transfer_no_go` | no transferable abstraction across host-remediation/probe and traffic-block families |
| 21 | `candidate_found_hold_for_manual_review` | `hold` | `partial_clue_not_training_go` | deployable candidates are narrow traffic_edge agent cells |
| 22 | `hold_insufficient_agent_target_transfer` | `hold` | `traffic_objective_transfer_no_go` | traffic objective fails leave-agent and leave-target transfer |

关键解释：Stage 18-22 已形成一致的负结果/边界链。Stage 18 证明 labels 可以离线学习，但没有超越 `option+reason` 规则基线；Stage 19 证明满分主要来自 `evidence_reason` 规则可分性；Stage 20 证明这种边界不能跨 host-remediation/probe 与 traffic-block family 迁移；Stage 21 只找到很窄的 traffic-edge + agent 状态线索；Stage 22 又证明该线索不能通过 agent/target transfer。当前不应继续把这条 auxiliary/objective 分支推向 runtime trigger head 或 PPO/MAPPO。下一步应该重新设计不依赖 option/reason、固定 agent 或固定 target 覆盖偏差的 mission-aware objective。

## M16 Stage 22 Traffic Objective Transfer Audit

Stage 22 是 Stage 21 后的低成本复核：不新增 rollout、不训练 policy，只读取既有 seed1665/1666/1667 observation-delta rows，检查 Stage 21 发现的 traffic-edge state-derived objective 是否能跨 agent / target 留一泛化。目标不是证明性能，而是判断这个窄线索是否值得进入下一轮 objective 设计小门。

| Metric | Value |
| --- | ---: |
| Raw rows | 1485 |
| Traffic rows | 255 |
| Traffic positive rows | 69 |
| Traffic positive rate | 0.2706 |
| Agent profiles | 5 |
| Target profiles | 23 |
| Transfer rows | 28 |
| Leave-agent-out passes | 0 |
| Leave-target-out passes | 0 |
| Traffic objective transfer gate | `hold_insufficient_agent_target_transfer` |
| Runtime integration gate | `hold` |

Stage 21 的 deployable-like agent profiles 在 Stage 22 中被复核为：`blue_agent_1` 有 21/21 positives，`blue_agent_3` 有 21/21 positives；`blue_agent_4` 也有 18/18 positives 但低于 min heldout rows。相反，`blue_agent_0` 为 3/102 positives，`blue_agent_2` 为 6/93 positives。leave-agent-out 的 rate gap 全部过大：`blue_agent_1/3` heldout rate `1.0`，train rate 只有 `0.2051`，gap `0.7949`；`blue_agent_0` heldout rate `0.0294`，train rate `0.4314`，gap `0.4020`。因此 agent transfer pass 为 `0`。

leave-target-out 同样没有通过。多数正例 target 只有 3 heldout rows，虽然 heldout rate `1.0`，但同时触发 `insufficient_heldout_rows`、`insufficient_heldout_positives` 和 `rate_gap_too_large`。两个大 heldout target（例如 `operational_zone_b_subnet->restricted_zone_a_subnet` 102 rows、3 positives；`operational_zone_a_subnet->restricted_zone_b_subnet` 88 rows、3 positives）则正例率很低并且 rate gap 过大。target transfer pass 也为 `0`。

关键解释：Stage 22 把 Stage 21 的“有线索”进一步判定为“不具备泛化训练资格”。`evidence_reason=blockable_noncritical_edge` 在 traffic rows 内几乎完美对应 desired block（69/71），但这是规则/观测条件本身的强信号；一旦要求跨 agent 或 target 稳定，正例分布严重集中。当前最合理结论是：traffic objective 可以作为 M16 失败边界和 objective 设计启发，但不能作为 runtime trigger head 或 PPO/MAPPO 的训练标签。继续禁止 `2/5/100 x 500` 与 official-style evaluation。

## M16 Stage 21 State-Derived Objective Inventory

Stage 21 执行 Stage 20 后允许的最低成本下一步：只读取既有 seed1665/1666/1667 observation-delta rows，盘点是否存在不直接由 `selected_option + evidence_reason` 决定的 state-derived objective。该阶段不新增 rollout、不训练 PPO/MAPPO、不接入 runtime。

本次先修正了候选判定口径：保留所有 local/promotable profile 作为审计材料，但单独统计 `deployable_state_candidate`。可部署候选只允许来自 state-only feature sets（当前为 `target_kind` 与 `targetkind_agent`），并排除 `selected_option`、`selected_action_type`、`option_targetkind`、`action_targetkind`、`reason_only`、`option_reason` 等动作/规则耦合特征；同时不把纯负例 objective 当作可训练正向目标。

| Metric | Value |
| --- | ---: |
| Raw rows | 1485 |
| Profiles | 203 |
| Local candidates | 120 |
| Promotable candidates | 120 |
| Non-rule promotable candidates | 120 |
| State-only promotable candidates | 44 |
| Action/rule-coupled promotable candidates | 64 |
| Context-only promotable candidates | 12 |
| Deployable state candidates | 4 |
| State objective gate | `candidate_found_hold_for_manual_review` |
| Runtime integration gate | `hold` |

| Objective | Positive Rows | Negative Rows | Positive Rate |
| --- | ---: | ---: | ---: |
| `host_alert_cleared` | 174 | 1311 | 0.1172 |
| `blockable_noncritical_edge_resolved` | 69 | 1416 | 0.0465 |
| `mission_repair_edge_resolved` | 0 | 1485 | 0.0000 |
| `any_alert_cleared` | 174 | 1311 | 0.1172 |
| `any_desired_state_delta` | 243 | 1242 | 0.1636 |
| `future5_nonnegative` | 385 | 1100 | 0.2593 |
| `future20_nonnegative` | 0 | 1485 | 0.0000 |

4 个 deployable state candidates 全部来自 `targetkind_agent=traffic_edge|blue_agent_1/3`，对应 `blockable_noncritical_edge_resolved` 与 `any_desired_state_delta` 两个 objective；每个候选都是 21 rows，positive rate `1.0`，覆盖 3 个 run ids / 3 个 episode units / 7 个 distinct targets。它们本质上说明在当前 logs 中，`blue_agent_1` 与 `blue_agent_3` 的部分 traffic-edge blockable 场景会稳定产生 `desired_block`。但这个信号非常窄，刚刚超过 `min_rows=20`，且 mean future5/future20 仍为负（约 `-1.6667` / `-6.2857`），不能证明它是可推广的 runtime trigger objective。

关键解释：Stage 21 没有失败，它找到了一个有用但很窄的 state-derived objective 线索。更重要的是，它把 Stage 18-20 的问题边界进一步收紧：大量“干净候选”其实来自 action/option/reason 代理特征；真正剥离这些代理后，只剩 traffic-edge + agent 的小样本局部规律。因此 Stage 21 仍不解锁 trigger-head training、runtime auxiliary head、PPO/MAPPO、`2/5/100 x 500` 或 official-style evaluation。下一步如果继续 M16，应围绕这个窄线索重新设计更强的 objective 支持验证，例如跨 agent/traffic-edge 的 coverage 扩展、held-out target/agent 检验、或构造更明确的 mission-aware traffic objective；不能直接把 4 个小候选当成主算法训练标签。

## M16 Stage 20 Delta Family-Transfer Audit

Stage 20 把 Stage 18 dataset 拆成两个 label family，做 train-on-one-family / test-on-other-family 的离线迁移审计。目标是检查 auxiliary head 是否学到了跨 remediation/probe 与 traffic-block 的共享控制抽象，而不是只记住局部 option/reason 规则。

| Family | Rows | Positive | Negative | Label groups |
| --- | ---: | ---: | ---: | --- |
| `host_remediation_probe` | 1210 | 174 | 1036 | `RemoveUserCompromise|host_alert`; `InvestigateHost|no_host_alert` |
| `traffic_block` | 253 | 69 | 184 | `BlockRiskyTraffic|blockable_noncritical_edge`; `BlockRiskyTraffic|no_blockable_noncritical_edge` |

| Feature Set | Logistic Accuracy | Logistic F1+ | Recall+ | F1- | Balanced Acc | AUROC | Unseen feature value | Unseen option+reason | Reading |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `full` | 0.2211 | 0.1936 | 0.4744 | 0.2173 | 0.3118 | 0.2461 | 0.8000 | 1.0000 | fails cross-family transfer |
| `no_evidence` | 0.2211 | 0.1936 | 0.4744 | 0.2173 | 0.3118 | 0.2461 | 0.7500 | 1.0000 | fails similarly without evidence |
| `reason_only` | 0.5645 | 0.2143 | 0.5000 | 0.4613 | 0.5000 | 0.5000 | 1.0000 | 1.0000 | no transferable reason values |
| `option_only` | 0.5645 | 0.2143 | 0.5000 | 0.4613 | 0.5000 | 0.5000 | 1.0000 | 1.0000 | no transferable option values |

Stage 20 的 aggregate gate 为 `family_transfer_gate=hold`，`runtime_integration_gate=hold`。best logistic F1+ 只有 `0.4286`，best balanced accuracy `0.5`；mean logistic F1+ 为 `0.2040`，mean balanced accuracy 为 `0.4059`。这说明 Stage 18/19 的高分无法跨 family 迁移：在 host-remediation/probe 上学到的边界不能推广到 traffic-block，反向也不成立。所有 transfer 的 unseen option+reason rate 都是 `1.0`，显式 rule baseline 退化为 majority，logistic head 也没有形成共享抽象。

关键解释：Stage 20 是 M16 auxiliary-head 分支的一个强 No-Go / Hold 证据。它进一步证明当前 delta labels 是局部规则族内可分，而不是可以支撑 runtime trigger policy 的跨场景机制。因此不得进入 runtime auxiliary head、trigger-head training、PPO/MAPPO、`2/5/100 x 500` 或 official-style evaluation。若继续 M16，应改变 label/objective 的构造方式，而不是继续在同一 option+reason label set 上调 head。

## M16 Stage 19 Delta Auxiliary-Head Feature Ablation Audit

Stage 19 用同一批 Stage15/17 observation-delta rows 做纯离线特征消融，目的是审计 Stage 18 的满分是否来自真正的可泛化 auxiliary signal，还是来自 `evidence_reason` / option-reason 规则分离。该阶段仍不新增 rollout、不训练 PPO/MAPPO、不接入 runtime。

| Run | Feature columns | Accuracy | F1+ | Recall+ | F1- | Balanced Acc | AUROC | Gate | Reading |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `m16_stage18_delta_auxiliary_head_preflight_3x1x100_seed1665_1667` | option + action_type + evidence_reason + target_kind + agent | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | pass | full feature set matches rule baseline |
| `m16_stage19_delta_aux_ablation_reason_only_3x1x100_seed1665_1667` | evidence_reason only | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | pass | reason alone separates labels |
| `m16_stage19_delta_aux_ablation_no_evidence_3x1x100_seed1665_1667` | option + action_type + target_kind + agent | 0.9938 | 0.9807 | 0.9621 | 0.9963 | 0.9811 | 0.9977 | pass | near-perfect but below option+reason rule |
| `m16_stage19_delta_aux_ablation_option_only_3x1x100_seed1665_1667` | selected_option only | 0.8743 | 0.7216 | 1.0000 | 0.9185 | 0.9247 | 0.9780 | hold | option alone is insufficient and over-predicts positives |

关键解释：Stage 19 把 Stage 18 的边界说清楚了。`evidence_reason` 单独就能达到满分，说明 promoted labels 当前是规则可分标签，不是已经证明的 learned trigger mechanism。去掉 `evidence_reason` 后仍接近满分，是因为 option/action type/target kind 与 reason 高度相关；但它已经低于显式 rule baseline。仅用 option 时 F1+ 降到 `0.7216`，说明 label 不是纯 option 标签，但仍强依赖由规则生成的 evidence field。结论是：M16 auxiliary-head 分支可保留为 offline diagnostic / label-construction asset，但不能接入 runtime，也不能作为 CCF-B+ 主算法创新证据。

## M16 Stage 18 Offline Delta Auxiliary-Head Preflight Snapshot

Stage 18 只执行 Stage 17 允许的最低成本下一步：用已有 seed1665/1666/1667 observation-delta rows 构造离线 label dataset，训练一个 tiny one-hot logistic auxiliary head，并与 majority baseline、显式 `option+evidence_reason` 规则基线比较。该阶段不新增 rollout，不训练 PPO/MAPPO，也不把 head 接入 runtime。

| Artifact / method | Rows / folds | Accuracy | F1+ | Recall+ | F1- | Balanced Acc | AUROC | Pred + rate | Reading |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `m16_stage18_delta_auxiliary_head_preflight_3x1x100_seed1665_1667` dataset | 1463 rows | n/a | n/a | n/a | n/a | n/a | n/a | 0.1662 label rate | 243 positive / 1220 negative; discovery excluded |
| `majority_baseline` | 3 folds | 0.8338 | 0.0000 | 0.0000 | 0.9091 | 0.5000 | 0.5000 | 0.0000 | class imbalance makes majority useless for positives |
| `option_reason_rule_baseline` | 3 folds | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.1662 | promoted labels are rule-separable |
| `logistic_auxiliary_head` | 3 folds | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 1.0000 | 0.1662 | learns the same separation as the rule baseline |

Label filtering kept promoted desired positives from `RemoveUserCompromise|host_alert` and `BlockRiskyTraffic|blockable_noncritical_edge`, and promoted neutral negatives from `BlockRiskyTraffic|no_blockable_noncritical_edge` and `InvestigateHost|no_host_alert`. It produced raw rows `1485`, dataset rows `1463`, positive rows `243`, negative rows `1220`, excluded discovery rows `20`, and excluded positive-group-not-desired rows `2`.

关键解释：Stage 18 是 offline auxiliary-head preflight Pass，但不是 runtime / policy-training Go。满分结果说明 Stage 17 promoted labels 跨 seed 稳定且可学习；同时，`option+evidence_reason` 规则基线也满分，说明 tiny head 当前没有证明超越显式规则的增益。后续不得把该结果写成性能提升或 learned trigger policy。若继续 M16，应先做更难的离线检查，例如去掉 `evidence_reason` 的 ablation、held-out group/reason split，或重新构造不被 option+reason 直接决定的 outcome labels；仍禁止 runtime integration、MAPPO/PPO、`2/5/100 x 500` 和 official-style evaluation。

## M16 Stage 17 Multi-Seed Delta Label Promotion Gate Snapshot

Stage 17 执行 D136 的最小下一步：只补充两个同 checkpoint 的 `1 x 100` observation-delta eval-only seeds，不训练、不跑 MAPPO、不进入 `500 steps` 放大。新增 runs 为 `m16_stage17_obsdelta_base_1x100_seed1666` 和 `m16_stage17_obsdelta_base_1x100_seed1667`，随后分别运行 observation-delta analyzer，并与 Stage 15 seed1665 合并执行 Stage 16 同一 label-quality gate。

| Run / artifact | Protocol | Score | Safety | Delta rows | Desired | Discovery | Neutral | Reading |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | --- |
| `m16_stage17_obsdelta_base_1x100_seed1666` | same checkpoint, `1 x 100`, `--log-observation-delta` | -54.0 | invalid 0.0; critical 0.0 | 495 | 0.1919 | 0.0182 | 0.7899 | clean eval-only delta source |
| `m16_stage17_obsdelta_base_1x100_seed1667` | same checkpoint, `1 x 100`, `--log-observation-delta` | -159.0 | invalid 0.0; critical 0.0 | 495 | 0.1657 | 0.0162 | 0.8182 | clean eval-only delta source |
| `m16_stage17_delta_label_quality_gate_3x1x100_seed1665_1667` | Stage15 seed1665 + Stage17 seed1666/1667 label-quality gate | n/a | n/a | 1485 | n/a | n/a | n/a | `go_to_tiny_auxiliary_head` |

合并后 label counts 为 `desired_block=69`、`desired_remediation=174`、`discovery=20`、`neutral=1222`。Stage 17 gate 得到 rows `1485`、groups `11`、local candidates `10`、promotable candidates `10`、promotable positive groups `5`、promotable negative groups `5`，`label_training_gate=go_to_tiny_auxiliary_head`。

Promotable 正例主要是：`RemoveUserCompromise|host_alert`，174 rows，desired rate `1.0`；`BlockRiskyTraffic|blockable_noncritical_edge`，71 rows，desired rate `0.9718`。Promotable 负例主要是：`BlockRiskyTraffic|no_blockable_noncritical_edge`，184 rows，neutral rate `1.0`；`InvestigateHost|no_host_alert`，1056 rows，neutral rate `0.9811`。这说明 delta label 的正负两侧已经跨 3 个 seeds / 3 个 episode units 复现。

关键边界：Stage 17 只解锁“tiny auxiliary-head 设计/预检”的资格，不等于可以直接训练 runtime trigger policy。`discovery` 仍只有 20/1056 的 no-alert investigate rows，没有形成可训练的 observe/discovery 正例；正例也集中在 remediation 和 traffic block 两个 option family。下一步若继续，只能先做离线 tiny auxiliary-head preflight：构造 label dataset、训练/验证 split、检查 class imbalance、确认 auxiliary head 只作为 option scoring 诊断，不接入 closed-loop runtime。仍禁止 MAPPO、`2/5/100 x 500` 和 official-style evaluation。

## M16 Stage 16 Delta Label-Quality Gate Snapshot

Stage 16 执行 D135 的下一步：不新增 rollout、不训练 auxiliary head，而是把 Stage 15 的 observation-delta rows 送入离线 label-quality gate。新增 `scripts/analyze_m16_delta_label_quality.py`，读取 `m16_observation_delta_rows.csv` 后按 `option+evidence_reason+target_kind`、`option+evidence_reason`、`option+target_kind` 聚合，区分两类结论：`local_candidate` 表示本次日志内标签很干净；`promotable_candidate` 表示达到跨 run / 跨 episode 支持，可以考虑进入训练小门。

| Artifact | Input | Rows | Groups | Local candidates | Promotable candidates | Gate | Reading |
| --- | --- | ---: | ---: | ---: | ---: | --- | --- |
| `m16_stage16_delta_label_quality_gate_stage15_seed1665` | Stage 15 observation-delta diagnostic, seed1665 `1 x 100` | 495 | 11 | 10 | 0 | hold | local labels are clean but not reproducible enough |

本地候选里有 5 个 positive groups 和 5 个 negative groups。典型 positive：`RemoveUserCompromise|host_alert` 为 43 rows、desired rate `1.0`；`BlockRiskyTraffic|blockable_noncritical_edge` 为 23 rows、desired rate `1.0`。典型 negative：`BlockRiskyTraffic|no_blockable_noncritical_edge` 为 65 rows、neutral rate `1.0`；`InvestigateHost|no_host_alert` 为 364 rows、neutral rate `0.9918`。没有 local discovery group，因为 `InvestigateHost|no_host_alert` 只有 3/364 discovery。

关键解释：Stage 16 把 Stage 15 的“信号存在”推进为“标签质量审计”。结论是：这些标签在当前单 run 内很可解释，但不能晋升为训练标签。所有 10 个 local candidates 都因为 `insufficient_run_support` 和 `insufficient_episode_support` 被挡下；summary 也明确给出 `no_promotable_positive_label` 与 `no_promotable_negative_label`。因此不能训练 auxiliary head，也不能把 desired/neutral labels 当成稳定监督信号。

下一步仍然保持低成本。若继续 M16，只允许补充极小的 multi-seed / multi-episode observation-delta diagnostic，例如同 checkpoint 下再跑 2 个 `1 x 100` seeds 或一个 `2 x 100` eval-only，用来检查 Stage 16 的 local positive/negative groups 是否复现。仍禁止 trigger-head training、MAPPO、`2/5/100 x 500` 和 official-style evaluation。

## M16 Stage 15 Observation-Delta Auxiliary Outcome Snapshot

Stage 15 执行 D134 的下一步：不训练、不放大评估，而是改变 outcome 观测信号。`scripts/train_m16_bc.py` 在默认关闭的 `--log-observation-delta` 下，先记录动作前目标 observation state，再在 `env.step()` 后记录同一 option-target 的 post state 与 delta。随后新增 `scripts/analyze_m16_observation_delta.py`，把 state transition 转换为 action-consistent auxiliary labels：`desired_block`、`desired_remediation`、`discovery`、`neutral` 和 `adverse`。

| Artifact | Protocol | Score | Rows | Desired delta | Discovery delta | Adverse delta | Neutral | Reading |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `m16_stage15_obsdelta_base_1x100_seed1665` | same Stage 10 checkpoint + soft evidence + `--log-observation-delta`, `1 x 100` | -86.0 | 495 | n/a | n/a | n/a | n/a | eval-only logging run; safety remains clean |
| `m16_stage15_observation_delta_diagnostic_1x100_seed1665` | offline observation-delta diagnostic | n/a | 495 | 0.1333 | 0.0061 | 0.0 | 0.8606 | state-delta signal exists but is sparse |

关键分布：eval run 的 option distribution 为 `InvestigateHost=364`、`BlockRiskyTraffic=88`、`RemoveUserCompromise=43`，evidence reasons 为 `no_host_alert=364`、`no_blockable_noncritical_edge=65`、`host_alert=43`、`blockable_noncritical_edge=23`。主 Score 使用 `mean_step_mean_reward_score=-86.0`，`mean_total_return=-430.0` 只作辅助字段；invalid action rate 与 mission critical block rate 均为 `0.0`。

observation-delta 诊断没有缺失行：`missing_observation_delta_rows=0`。delta labels 为 `neutral=426`、`desired_remediation=43`、`desired_block=23`、`discovery=3`。transition flags 为 `host_alert_cleared=43`、`network_connection_alert_cleared=27`、`malicious_process_alert_cleared=22`、`edge_block_added=23`、`blockable_noncritical_edge_resolved=23`、`host_alert_appeared=3`。其中 `RemoveUserCompromise + host_alert` 的 43 行全部是 desired remediation；`BlockRiskyTraffic + blockable_noncritical_edge` 的 23 行全部是 desired block；但 `InvestigateHost + no_host_alert` 的 364 行只有 3 行 discovery，`BlockRiskyTraffic + no_blockable_noncritical_edge` 的 65 行全是 neutral。

关键解释：Stage 15 比 Stage 14 更有价值，因为 reward/future5 完全 neutral 的 micro-counterfactual 下，state-delta 至少能证明哪些动作真的改变了目标状态。它给出了两个可解释的正向 outcome source：真实清除 host alert 的 remediation，以及真实新增 block / resolved blockable edge 的 traffic control。但这个信号仍然很稀疏，86.1% action rows 为 neutral，no-alert observe/discovery 几乎没有正例。因此 Stage 15 判定为 engineering Go、auxiliary-signal partial Go、training Hold。它可以作为下一阶段构造 option objective 或 delta-weighted auxiliary label 的依据，但仍不解锁 trigger-head training、MAPPO、`2/5/100 x 500` 或 official-style evaluation。

下一步只允许继续低成本：用现有 delta rows 做离线 label-quality gate，例如按 option/evidence/target_kind 构造 `desired_delta` 正例与 hard neutral 负例，检查 episode split 或 seed split 的 label purity；必要时补一个非常小的 `1 x 100` 对照日志来扩大 positive source。只有出现跨 run 稳定、非 Monitor-heavy、非单一 traffic/remediation 的 clean labels，才考虑训练小型 auxiliary head。

## M16 Stage 14 Strict Paired Micro-Counterfactual Snapshot

Stage 14 执行 D133 的下一步：同一 checkpoint、同一 seed、同一 `1 x 100`，只改变微观动作规则，验证 no-alert observe 和 post-alert remediation cooldown 是否能形成可分标签。本阶段新增默认关闭的诊断开关：`--force-no-alert-investigate-to-monitor` 会把所有 `no_host_alert` 的 `InvestigateHost/Analyse` 替换为 `MonitorLocal`；`--max-alert-remediation-per-target 1` 会把同一 agent-target 的重复 `host_alert` remediation 替换为 `MonitorLocal`。这些开关只用于 micro-counterfactual，不作为正式 policy。

| Run pair | Changed rows | Baseline Score | Candidate Score | Score delta | Mean reward delta | Mean future5 delta | Label counts | Reading |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `m16_stage14_micro_base_1x100_seed1663` vs `m16_stage14_micro_noalert_monitor_1x100_seed1663` | 357 | -22.0 | -22.0 | 0.0 | 0.0 | 0.0 | neutral 495 | no-alert Analyse->Monitor has no reward signal in this gate |
| `m16_stage14_micro_base_1x100_seed1663` vs `m16_stage14_micro_remedcool1_1x100_seed1663` | 14 | -22.0 | -22.0 | 0.0 | 0.0 | 0.0 | neutral 495 | repeated remediation cooldown has no reward signal in this gate |

运行分布上，baseline 为 `InvestigateHost=357, BlockRisky=86, Remove=52`；no-alert Monitor micro-counterfactual 把 357 次 `InvestigateHost` 全部替换成 `MonitorLocal`，micro override rate `0.7212`；remediation cooldown 只替换 14 次 `RemoveUserCompromise`，micro override rate `0.0283`。两者 safety 指标均保持 0，但 paired analyzer 显示 changed rows 的 reward delta 和 future5 delta 全部为 0。

observation-state label 诊断合并三组 run 后得到 rows `1485`、groups `51`、families `15`、missing observation rows `0`、proxy consistent rate `1.0`、suppressor candidates `0`、stable candidates `6`。stable candidates 仍只来自 traffic 的短窗口稳定：`true_blockable_blockrisk` bucket `1` 与 `true_no_blockable_blockrisk` bucket `11-20`。核心 no-alert family 中，baseline 的 `true_no_alert_probe` 与 candidate 的 `true_no_alert_probe_suppressed_to_monitor` 分布完全相同：rows `357`、future5 bad rate `0.4874`、stable zero rate `0.5126`。

关键解释：Stage 14 是一个很有信息量的 No-Go。它证明“只替换 no-alert Analyse 为 Monitor”或“只给 repeated remediation 加 cooldown”在当前 `1 x 100` reward 口径下没有可学习的反事实差异。M16 的下一个瓶颈不是缺一个简单 suppression rule，而是 reward/outcome 观测太稀疏，短窗口 paired micro-counterfactual 也无法区分动作好坏。因此仍不训练 trigger head、不进入 MAPPO、不扩大到 `2/5/100 x 500`。若继续 M16，需要改变评价信号：例如用更长但仍受控的 `1 x 500` diagnostic paired gate、增加 state-delta/alert-clearance/compromise-persistence 辅助 outcome，或回退到重新设计 option objective。

## M16 Stage 13 Observation-State Label Feasibility Snapshot

Stage 13 是对 Stage 12 最大限制的最小修复：Stage 12 只能用 `selected_evidence_reason` 做 proxy，不能证明真实 target alert / traffic state。因此本阶段给 `scripts/train_m16_bc.py` 增加默认关闭的 `--log-observation-state`，在每个 action-selection row 中记录动作前目标实体状态，包括 host 的 `malicious_process_alert/network_connection_alert/host_alert` 和 traffic edge 的 `blockable_noncritical_edge/mission_repair_edge`。随后只做一个 `1 x 100` eval-only 诊断，不重新训练，不进入大规模评估。

| Run / artifact | Protocol | Score | Observation rows | Proxy consistency | Suppressor candidates | Stable candidates | Reading |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `m16_stage13_obsstate_targetcap10_evalckpt_1x100_seed1662` | same Stage 10 checkpoint + cap10 + `--log-observation-state`, `1 x 100` | -74.0 | 495 | n/a | n/a | n/a | logging works; safety remains clean |
| `m16_stage13_observation_state_label_diagnostic_1x100_seed1662` | offline true observation-state label diagnostic | n/a | 495 | 1.0 | 0 | 2 | true state confirms proxy, but labels still not trainable |

关键分布：真实 event family 为 `true_no_alert_probe_suppressed_to_monitor=261`、`true_no_alert_probe=80`、`true_no_blockable_blockrisk=55`、`true_alert_first_response=45`、`true_repeated_alert_remediation=29`、`true_blockable_blockrisk=25`。`missing_observation_state_rows=0`，说明日志链路完整；`proxy_consistent_rate=1.0`，说明在这个 `1 x 100` run 中，Stage 12 的 proxy reason 与真实 target observation state 完全一致。

但 label 质量仍然 Hold。`true_alert_first_response` 的 future5 bad rate 为 `0.6444`，`true_repeated_alert_remediation` 为 `0.7241`，没有达到 clean suppressor 或 stable 阈值；`true_no_alert_probe_suppressed_to_monitor` 有 261 rows，future5 bad rate `0.7280`、stable zero rate `0.2720`，仍然混合；`true_no_alert_probe` 有 80 rows，future5 bad rate `0.55`。2 个 stable candidates 都来自 traffic：`true_blockable_blockrisk` bucket `1` 为 23 rows、stable zero rate `0.9565`；`true_no_blockable_blockrisk` bucket `11-20` 为 20 rows、stable zero rate `1.0`。后者尤其提示：短窗口稳定不等于动作有益，可能只是短回合未体现后效。

关键解释：Stage 13 说明 M16 当前失败不主要是“proxy evidence reason 不准确”，而是“真实观测态 + 当前 future5 outcome 仍无法自动生成干净 trigger labels”。因此 Stage 13 工程链路 Go，但算法训练继续 Hold。下一步若继续 M16，应做严格 paired micro-counterfactual：同一 checkpoint、同一 seed、只改变 no-alert probe 的 Monitor/no-op/Analyse 或 post-alert remediation cooldown，并只在 `1 x 100` 或更小范围验证 label 可分性；仍不解锁 trigger-head training、MAPPO 或 `2/5/100 x 500`。

## M16 Stage 12 Sequence-Evidence Proxy Diagnostic Snapshot

Stage 12 按 D131 要求改变 evidence 来源，但仍坚持低成本：不新增 rollout、不训练 trigger head、不进入 MAPPO，而是新增 `scripts/analyze_m16_sequence_evidence.py`，只读取已有 `action_selection.jsonl` / `episode.jsonl`，把 `selected_evidence_reason` 与 action sequence 转换成 proxy event family。注意：当前日志没有真实 pre/post entity observation，因此 `alert_onset` 只是基于 `host_alert` evidence reason 的 proxy，不是因果 ground truth。

| Artifact | Input runs | Rows | Groups | Families | Suppressor candidates | Stable candidates | Reading |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| `m16_stage12_sequence_evidence_diagnostic_existing_logs` | Stage 10 no-cap/cap10 `1 x 100` + Stage 5/8 `1 x 500` logs | 5980 | 97 | 22 | 22 | 3 | proxy evidence useful for diagnosis, but not enough to train trigger head |

主要分布：`no_alert_probe=2408`、`no_alert_probe_suppressed_to_monitor=2114`、`no_blockable_blockrisk=661`、`repeated_host_alert_remediation=491`、`alert_onset_first_response=210`、`blockable_blockrisk=96`。22 个 suppressor candidate 主要来自 Stage 5/8 长回合：Stage 5 的 high-ordinal `no_alert_probe` 在 `51-100/101-200/201+` buckets 的 future5 bad rate 为 `0.996/0.996/1.0`，mean future5 为 `-23.612/-61.422/-144.928`；Stage 5/8 的 `repeated_host_alert_remediation` 多个 bucket future5 bad rate 达 `0.912-1.0`；Stage 8 的 `no_alert_probe_suppressed_to_monitor` 在 `21-50/51-100/101-200/201+` buckets 也呈强负面，说明简单 cap 后期仍会落入坏状态，并不能作为正向 keep source。

3 个 stable candidate 全部是首轮 `blockable_blockrisk`：Stage 10 no-cap、Stage 10 cap10、Stage 8 cap10 的 bucket `1` 各有 23 rows，stable zero rate `0.9565`，future bad rate `0.0435`。这说明“有 blockable noncritical edge 时第一次 BlockRiskyTraffic”是相对稳定的局部证据，但它不是 M16 当前最缺的 no-alert observe/Monitor 或 alert remediation keep label。

关键解释：Stage 12 比 Stage 11 更有价值，因为它换成了 sequence/evidence family 视角，确认了三类真实风险：late no-alert probe、重复 remediation、无 blockable edge 的 traffic control。但它没有产生可直接训练 trigger head 的双侧 clean labels：stable 组太窄且集中在 traffic first-block；alert-onset first-response 在长回合 Stage 8 反而 future5 bad rate `0.9385`，说明当前 proxy 会混入已经很差的状态，不等于“第一次响应应该保留”。因此 Stage 12 判定为 diagnostic Hold：可以指导下一步日志增强和小规模对照，但不解锁 `2/5/100 x 500`、MAPPO 或 trigger-head training。

## M16 Stage 11 Paired-Row Profile Mining Snapshot

Stage 11 沿着 D130 的要求，不跑新环境、不训练 trigger head，而是在 Stage 10 same-checkpoint paired rows 上继续分层，尝试寻找更干净的 keep/suppress 条件。新增 `scripts/analyze_m16_paired_profiles.py`，从 baseline/candidate 原始 action logs 重建 paired rows，并补充 `trigger_family`、agent-target ordinal bucket、transition、override reason、future5 label，再按 transition、reason、ordinal、agent 等 profile 聚合。门控条件设置为：每个 profile 至少 8 rows，clean helpful/harmful rate 至少 0.75，反向标签不超过 0.1。

| Artifact | Input | Rows | Profiles | Clean helpful | Clean harmful | Reading |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `m16_stage11_paired_profile_diagnostic_1x100_seed1661` | Stage 10 same-checkpoint no-cap vs cap10 paired rows | 495 | 26 | 0 | 0 | no clean profile; labels remain mixed |

关键 profile：`InvestigateHost->MonitorLocal | no_alert_investigate | 21-50` 有 85 rows，mean future5 delta `+2.588`，但 helpful/harmful/mixed 为 `21/8/56`，mixed rate `0.659`；`51-100` 有 39 rows，mean future5 delta `-1.231`，helpful/harmful/mixed 为 `7/13/19`。按 agent 细分也没有 clean profile，例如 `blue_agent_0 | 21-50` 为 `6/2/15`，`blue_agent_3 | 21-50` 为 `6/1/17`，仍被 mixed label 主导。

关键解释：Stage 11 证明“继续在这批 paired rows 上用 ordinal/reason/agent 做分层”仍不能产生干净监督条件。Stage 10 的弱平均收益不是一个可训练的稳定 trigger rule。下一步不应继续在同一 `1 x 100` paired 数据上挖 profile，也不应启动 trigger-head training；需要改变数据来源，优先采集或构造 alert-onset、first-response、remediation cooldown、Monitor/no-op 对照或跨 seed outcome-balanced trigger dataset。

## M16 Stage 10 Same-Checkpoint Paired Counterfactual Snapshot

Stage 10 是对 D129 的 follow-up：尝试补 paired counterfactual source，判断 Stage 8 的 target cap 是否能提供正负双侧 trigger evidence。第一次同 seed 双跑发现 no-cap 与 cap10 分别重新训练出不同 policy，不能作为严格反事实；因此 `scripts/train_m16_bc.py` 新增 `--eval-checkpoint`，并在训练前加入 `torch.manual_seed(seed)`，使同一 checkpoint 可以被 no-cap / cap10 两种评估配置复用。新增分析脚本 `scripts/analyze_m16_paired_counterfactual.py`，按 `(episode, step, agent)` 对齐 no-cap baseline 与 cap10 candidate 的 action/reward/future5 return。

| Run pair | Policy | Eval | Baseline Score | Candidate Score | Score delta | Changed rows | Label counts | Reading |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `m16_stage10_evalckpt_nocap_1x100_seed1661` vs `m16_stage10_evalckpt_targetcap10_1x100_seed1661` | same checkpoint from `m16_stage10_paired_nocap_smoke_1x100_seed1660/checkpoint.pt` | 1 x 100 | -68.0 | -58.0 | +10.0 | 299 / 495 | helpful 40; harmful 35; mixed 115; neutral 305 | weak positive but not clean label source |

主要 transition：`InvestigateHost->MonitorLocal` 有 255 rows，mean reward delta `+0.204`，mean future5 delta `+0.686`，但标签分布为 `neutral=115, mixed=83, helpful=32, harmful=25`。这说明 cap10 的核心替换平均有利，但不是干净的 supervised label：helpful 与 harmful 数量接近，mixed/neutral 占多数。`RemoveUserCompromise->MonitorLocal` 只有 13 rows，mean reward delta 为 `-0.692`，说明盲目把 remediation 替换为 Monitor 可能伤害即时收益。

关键解释：Stage 10 修正了反事实协议，并给出比 Stage 9 更接近双侧标签的数据。但结果仍不足以进入 trigger-head training：Score 有小幅提升，安全仍为 0，但 paired labels 不干净，不能把 `Analyse->Monitor` 当作通用正标签。下一步应继续在低成本范围内构造更精细的 keep/suppress 条件，例如按 ordinal、alert onset、recent remediation、future5 label 和 action family 分层，而不是扩大 cap10 或启动 MAPPO。

## M16 Stage 9 Offline Trigger-Label Diagnostic Snapshot

Stage 9 没有新增环境 rollout，也没有训练新 policy；它把 Stage 5 no-cap `1 x 500` 与 Stage 8 target-cap `1 x 500` 的 `action_selection.jsonl` / `episode.jsonl` 转换成 action-level trigger rows，按 trigger family、同一 agent-target ordinal bucket 与未来 5-step return 构造 conservative suppress/keep label 诊断。新增脚本为 `scripts/analyze_m16_trigger_labels.py`，输出 `m16_trigger_label_rows.csv`、`m16_trigger_label_group_summary.csv`、`m16_trigger_label_summary.json` 与 `summary.md`。

| Artifact | Input runs | Rows | Groups | Suppressor candidate groups | Keep candidate groups | Key reading |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| `m16_stage9_trigger_label_diagnostic_stage5_stage8_1x500` | Stage 5 no-cap + Stage 8 cap10, both `1 x 500` | 4990 | 46 | 21 | 0 | bad-trigger labels exist; positive keep labels missing |

关键分布：`no_alert_investigate=3836`、`host_alert_remove=555`、`no_blockable_blockrisk=553`、`blockable_blockrisk=46`。`no_alert_investigate` 在 Stage 5 no-cap 中从 ordinal `11-20` 起出现 suppressor 信号，`51-100/101-200/201+` 的 5-step future bad rate 接近或达到 `0.996/0.996/1.0`；Stage 8 中被 cap 覆盖后的 `21-50/51-100/101-200/201+` 仍显示 suppressor 信号。`host_alert_remove` 的重复 ordinal `2/3-5/6-10` 也显示强 suppressor 信号，说明长回合问题不只是 no-alert Analyse，还包括重复 remediation 节奏。`no_blockable_blockrisk` 在高 ordinal bucket 也变坏，说明 traffic side effect 需要单独标签约束。

关键解释：Stage 9 是 label-construction preflight，而不是性能实验。它证明当前日志能稳定挖出“应该抑制的坏触发族”，但没有产生任何 `keep_candidate_group`。因此不能直接把它接入 BC/PPO trigger head，否则策略很可能学成全 Monitor/全 suppression。下一步若继续 M16，应先补正向 keep source：例如 alert onset 后的 first-response labels、post-alert Remove/Restore cooldown、paired no-op/Monitor counterfactual，或跨 seed 的 outcome-balanced trigger dataset；仍禁止直接进入 MAPPO、`2 x 500`、`5 x 500` 或 `100 x 500`。

## M16 Stage 8 Host-Level No-Alert Analyse Repeat Cap Snapshot

Stage 8 是对 Stage 7 的更细粒度 conservative trigger calibration：不再限制“每一步最多几个 no-alert Analyse”，而是限制同一 `(agent, host)` 在无告警状态下重复 `InvestigateHost/Analyse` 的次数。该设计来自 Stage 5 长回合 action/reward 诊断：前 10 次同 agent-host no-alert Analyse 的损失较小，而第 11 次以后共 1880 条，平均 reward 约 `-18.505`，负 reward rate 约 `0.852`。因此新增默认关闭的 `--max-no-alert-investigate-per-target`，当同一 agent 对同一 host 的 no-alert Investigate 超过 cap 后，fallback 为 `MonitorLocal`。

| Run | Cap | Episodes x Steps | Score | Safety | Option Distribution | Override | Reading |
| --- | ---: | ---: | ---: | --- | --- | --- | --- |
| `m16_stage8_bc_soft_invpen05_noalert_targetcap10_smoke_1x100_seed1655` | 10 | 1 x 100 | -29.0 | invalid 0.0; critical 0.0 | `Monitor=283, BlockRisky=80, Remove=72, Analyse=60` | 283 / 495 = 0.5717 | best short smoke; eligible for one 1 x 500 gate |
| `m16_stage8_bc_soft_invpen05_noalert_targetcap10_gate_1x500_seed1656` | 10 | 1 x 500 | -3762.0 | invalid 0.0; critical 0.0 | `Monitor=1846, Remove=296, BlockRisky=293, Analyse=60` | 1846 / 2495 = 0.7399 | long-horizon improvement, but Monitor-heavy; Hold |

关键解释：target-level repeat cap 明显优于 per-step budget。短回合 score `-29.0` 好于 Stage 5 best smoke `-37.0`、Stage 4 hard evidence smoke `-63.0` 和 Stage 7 budget smokes `-104.0/-91.0`；长回合 score `-3762.0` 也明显好于 Stage 5 soft evidence long gate `-7598.0` 和 Stage 4 hard evidence long gate `-4779.0`。但它的改善主要来自大量 Monitor fallback：`1 x 500` 中 override rate 达 `0.7399`，`InvestigateHost/Analyse` 只剩 60 次。这说明 Stage 8 找到了一个有用的失败抑制器，但还不是高质量 trigger policy；不能继续扩大到 `2 x 500`、`5 x 500` 或 `100 x 500`。下一步若继续 M16，应构造 true outcome trigger labels 或 post-alert remediation 时序约束，而不是继续简单扫 cap。

## M16 Stage 7 No-Alert Investigate Budget Snapshot

Stage 7 针对 Stage 5 长回合退化做最小 conservative trigger calibration。只读 action/reward 诊断显示，`m16_stage5_bc_soft_evidence_optionprior_invpen05_gate_1x500_seed1652` 的最差后期步骤几乎都是 5 个 agent 同时执行 `no_host_alert` 的 `InvestigateHost/Analyse`；因此新增默认关闭的 `--max-no-alert-investigate-per-step`，限制每步最多允许多少个无告警 Analyse，超出部分改为 `MonitorLocal` fallback。

| Run | Budget | Episodes x Steps | Score | Safety | Option Distribution | Override | Reading |
| --- | ---: | ---: | ---: | --- | --- | --- | --- |
| `m16_stage7_bc_soft_invpen05_noalert_budget1_smoke_1x100_seed1653` | 1 | 1 x 100 | -104.0 | invalid 0.0; critical 0.0 | `Monitor=248, Analyse=93, BlockRisky=78, Remove=76` | 248 / 495 | over-conservative; No-Go |
| `m16_stage7_bc_soft_invpen05_noalert_budget2_smoke_1x100_seed1654` | 2 | 1 x 100 | -91.0 | invalid 0.0; critical 0.0 | `Analyse=175, Monitor=132, BlockRisky=115, Remove=73` | 132 / 495 | still weaker than Stage 4/5 smoke; No-Go |

关键解释：预算式 calibration 能降低 repeated no-alert Analyse，但把大量动作替换成 Monitor 后，短回合 score 反而弱于 Stage 5 best smoke `-37.0` 和 Stage 4 hard evidence smoke `-63.0`。这说明问题不是“每步 Analyse 数量”这个单一规则能解决的；简单 budget 会破坏必要的观测/响应节奏。Stage 7 不进入 `1 x 500`，也不继续扫 budget。下一步如果继续 M16，需要更细的 outcome-aware trigger calibration，例如按 host/agent/history 的重复观测收益估计、post-alert remediation 时序约束，或从 closed-loop returns 构造 conservative trigger labels。

## M16 Stage 6 Trigger-Memory State Context Snapshot

Stage 6 不是放大训练，而是验证 D124 后的一个更基础问题：M16 的 option trigger 是否因为状态欠表达而无法学习。只读 trace 诊断显示，使用原始 16 维 aggregate state 时，`94.7%` 的 trace 行处在“同一可见 state 对应多个 option label”的冲突组；加入 agent id 与最小 trigger memory 后，冲突行降到 `1.96%`。因此新增默认关闭的 `--state-context-mode agent_trigger_memory`，把 agent id、max alert count、ready removal count、pending restore count、alerted-host count 拼到 state features，state dim 从 16 增至 21。表中 `Score` 统一使用 `mean_step_mean_reward_score`，即 KEEP-style `sum_t mean_i reward_{i,t}`；`mean_total_return` 只在 run summary 中保留，不作为主比较列。

| Run | State context | Trigger mode | Episodes x Steps | Train option acc | Score | Safety | Option Distribution | Reading |
| --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |
| trace diagnostic | base state | n/a | 1 x 500 trace | n/a | n/a | n/a | conflict rows `2362/2495` | state aliasing severe |
| trace diagnostic | agent + trigger memory | n/a | 1 x 500 trace | n/a | n/a | n/a | conflict rows `49/2495` | context explains most option-label ambiguity |
| `m16_stage6_bc_trigger_memory_soft_invpen05_smoke_1x100_seed1650` | agent trigger memory | soft_evidence | 1 x 100 | 0.8846 | -474.0 | invalid 0.0; critical 0.0 | `Restore=220, BlockRisky=189, Remove=49, Investigate=37` | closed-loop over-trigger; No-Go |
| `m16_stage6_bc_trigger_memory_hard_evidence_smoke_1x100_seed1651` | agent trigger memory | evidence | 1 x 100 | 0.8790 | -53.0 | invalid 0.0; critical 0.0 | `Investigate=428, Remove=31, BlockRisky=22, Restore=14` | safer but near Analyse-heavy; Hold |

关键解释：Stage 6 证明了一个重要机制：M16 之前的 16 维 state 确实欠表达，补充 agent/trigger memory 能显著提高离线 option 拟合；但这没有稳定转化为闭环收益。soft prior 会把内部 trigger memory 放大成过量 `Restore/BlockRisky`；hard evidence 虽然安全且 `1 x 100` score 为 `-53.0`，但仍把策略拉回 `InvestigateHost` 占比 `0.8646`。因此 Stage 6 不能因离线准确率高而放大。下一步若继续 M16，需要 outcome-aware / conservative trigger calibration，而不是单纯继续加上下文或 imitation。

## M16 Stage 5 Soft Evidence Option Prior Snapshot

Stage 5 在 Stage 4 hard evidence gate 之后测试 soft evidence bias / trigger prior。表中 `Score` 统一使用 `mean_step_mean_reward_score`。最初的 target-only soft bias 只在已选 option 内部调整 target 排序，`evidence_bias_changed_selection_rate=0.0`，`1 x 100` 退化到 `-940.0`。随后将 soft evidence 提升为 option-level prior，选择确实被 evidence bias 改变；其中 `investigate_no_alert_penalty=0.5` 的 `1 x 100` score 为 `-37.0`，优于 Stage 4 hard evidence smoke 的 `-63.0`，但伴随 `no_blockable_noncritical_edge=64` 与 `InvestigateHost=0.7253`，因此只能进入一个 `1 x 500` 小门，不能直接扩大到 `2/5/100 x 500`。

| Run | Soft trigger setting | Episodes x Steps | Score | Safety | Option Distribution | Evidence-bias effect | Reading |
| --- | --- | ---: | ---: | --- | --- | --- | --- |
| `m16_stage5_bc_soft_evidence_smoke_1x100_seed1640` | target-only bias; bonus 0.25, no-evidence 1.0, investigate no-alert 0.25 | 1 x 100 | -940.0 | invalid 0.0; critical 0.0 | `Remove=198, Restore=164, Investigate=84, BlockRisky=49` | changed rate `0.0` | catastrophic; bias layer too low |
| `m16_stage5_bc_soft_evidence_optionprior_smoke_1x100_seed1642` | option-level prior; bonus 0.25, no-evidence 1.0, investigate no-alert 0.25 | 1 x 100 | -86.0 | invalid 0.0; critical 0.0 | `Investigate=411, Remove=59, BlockRisky=25` | option changed `0.6061` | engineering fix works, but no-alert Analyse remains high |
| `m16_stage5_bc_soft_evidence_optionprior_invpen05_smoke_1x100_seed1643` | option-level prior; investigate no-alert penalty 0.5 | 1 x 100 | -37.0 | invalid 0.0; critical 0.0 | `Investigate=359, BlockRisky=87, Remove=40, Restore=9` | total changed `0.5374` | best Stage 5 smoke; eligible for 1 x 500 gate |
| `m16_stage5_bc_soft_evidence_optionprior_invpen05_gate_1x500_seed1652` | same as best smoke | 1 x 500 | -7598.0 | invalid 0.0; critical 0.0 | `Investigate=1930, BlockRisky=306, Remove=259` | option changed `0.4633` | long-horizon No-Go; worse than Stage 4 hard evidence gate |
| `m16_stage5_bc_soft_evidence_optionprior_pen05_invpen05_smoke_1x100_seed1644` | option-level prior; no-evidence penalty 0.5, investigate no-alert penalty 0.5 | 1 x 100 | -311.0 | invalid 0.0; critical 0.0 | `Restore=181, Investigate=142, BlockRisky=114, Remove=58` | total changed `0.0606` | weaker penalty lets unsafe/no-evidence options resurface |

关键解释：Stage 5 证明“证据信号放在 option 层”比只放在 target 排序层更合理，但简单 additive prior 的短回合正信号不稳定。`investigate_no_alert_penalty=0.5` 的 `1 x 100` 在正确 score 口径下达到 `-37.0`，但对应 `1 x 500` 退化为 `-7598.0`，明显弱于 Stage 4 hard evidence `1 x 500` 的 `-4779.0`，且出现 `no_blockable_noncritical_edge=283`。因此 Stage 5 长回合 gate No-Go，禁止 `2 x 500`、MAPPO 或 official-style evaluation。

## M16 Stage 4 Evidence-Trigger Option Gate Snapshot

Stage 4 在 Stage 3 balanced candidate-CE BC 之上加入默认关闭的 evidence-trigger option gate。结论是 **安全与动作分布局部改善，但仍 Hold**：`evidence` gate 能明显压低 `Restore` 与 traffic-control，`1 x 500` score 从 `-6047.0` 改到 `-4779.0`；但长回合仍推回接近 all-Analyse，`InvestigateHost` 占比 `0.881`。进一步的 `strict_evidence` 把 Investigate 也要求 host alert，`1 x 100` 直接退化为 Monitor-heavy，因此不扩大 strict `1 x 500`。

| Run | Trigger mode | Episodes x Steps | Score | Safety | Option Distribution | Reading |
| --- | --- | ---: | ---: | --- | --- | --- |
| `m16_stage3_bc_balanced_candidatece_gate_1x500_seed1624` | none | 1 x 500 | -6047.0 | invalid 0.0; critical 0.0 | `Investigate=1203, Restore=590, BlockRisky=441, Remove=261` | non-collapse but poor quality |
| `m16_stage4_bc_evidence_trigger_smoke_1x100_seed1630` | evidence | 1 x 100 | -63.0 | invalid 0.0; critical 0.0 | `Investigate=216, Sleep=182, Remove=75, BlockRisky=22` | smoke pass; conservative fallback appears |
| `m16_stage4_bc_evidence_trigger_gate_1x500_seed1631` | evidence | 1 x 500 | -4779.0 | invalid 0.0; critical 0.0 | `Investigate=2198, Remove=275, BlockRisky=22` | improved but near all-Analyse |
| `m16_stage4_bc_strict_evidence_smoke_1x100_seed1632` | strict_evidence | 1 x 100 | -94.0 | invalid 0.0; critical 0.0 | `Monitor=424, Remove=41, BlockRisky=22, Investigate=5, Restore=3` | over-conservative; no 1 x 500 |

关键解释：M16 当前不能靠简单 hard gate 过关。宽 evidence gate 修复了 Restore/traffic 过多，但 Analyse 触发过宽；strict gate 修复 Analyse 过宽，但又丢失持续巡检和响应能力，退化成 Monitor-heavy。下一步应做 soft evidence bias / trigger prior，而不是硬删除候选：无证据时给 `Remove/Restore/BlockRisky/Investigate` 不同强度降权，有证据时恢复或增强，并记录 option trigger margin。
## M16 Stage 3 BC Warm-Start Snapshot

M16 已完成 option-target pipeline、heuristic trace 与 BC warm-start 小门控。当前结论是 **工程链路 Go，性能路线 Hold**：修正后的 rich trace 能为每条 heuristic option-target 找到候选正样本，balanced mini-batch + same-option candidate CE 能解除 all-Analyse collapse，但闭环分数仍明显不可用，不能进入 MAPPO 或 official-style 评估。

| Run | Setting | Episodes x Steps | Score | Safety | Option Distribution | Reading |
| --- | --- | ---: | ---: | --- | --- | --- |
| `m16_stage2_heuristic_option_trace_rich_fixed_1x500_seed1613` | M15 heuristic -> M16 rich trace | 1 x 500 | -1685.0 | invalid 0.0; critical 0.0 | `InvestigateHost=2079, Restore=207, Remove=183, BlockRisky=26` | trace coverage pass; distribution highly skewed |
| `m16_stage3_bc_unweighted_smoke_1x100_seed1621` | BC, no weighting, positive target loss | 1 x 100 | -116.0 | invalid 0.0; critical 0.0 | `InvestigateHost=495` | all-Analyse collapse |
| `m16_stage3_bc_inversefreq_smoke_1x100_seed1620` | BC, inverse frequency | 1 x 100 | -211.0 | invalid 0.0; critical 0.0 | `Remove=397, Restore=98` | minority-class over-compensation |
| `m16_stage3_bc_sqrtinv_smoke_1x100_seed1622` | BC, sqrt inverse frequency | 1 x 100 | -63.0 | invalid 0.0; critical 0.0 | `InvestigateHost=495` | still all-Analyse collapse |
| `m16_stage3_bc_balanced_candidatece_gate_1x500_seed1624` | balanced batches + same-option candidate CE | 1 x 500 | -6047.0 | invalid 0.0; critical 0.0 | `InvestigateHost=1203, Restore=590, BlockRisky=441, Remove=261` | non-collapse pass, performance Hold |

关键解释：M16 Stage 3 暴露出两个不同失败模式。第一，直接 BC 会复制 trace 的多数类偏斜，变成全 `InvestigateHost/Analyse`。第二，强 inverse-frequency 会把少数类推得过强，闭环中变成过多 `Remove/Restore`。修正 `candidate_targets.is_selected` 后，candidate CE 让 target ranker 有了真实监督，balanced mini-batch 也让 option head 不再单点塌缩；但当前缺少 option trigger/evidence gate，导致无足够证据时仍选择 `BlockRiskyTraffic`、`Restore` 或 `Remove`，所以 score 很差。下一步应先做 evidence-gated option prior / option mask，而不是扩大 PPO/MAPPO。

## M15 Final Boundary

M15 `Heuristic-Informed Structured Graph-Action PPO` 已完成阶段性收口。工程链路和 diagnostics 可用，但性能型路线暂停：heuristic prior 会形成 heuristic lock；no-prior、BC warm-start、action-type soft BC、action-type auxiliary head 和 minimal context features 均未通过 `2 x 500` 小门控。M15 不进入 `5 x 500`、`20 x 500` 或 `100 x 500 official-style confirm`，也不作为论文主性能方法。详细报告见 `docs/04_experiments/m15_final_boundary_report.md`。

## 运行汇总表

| Run ID | 方法 | 场景 | Seed | Return | 备注 |
| --- | --- | --- | --- | --- | --- |
| `m15_graph_grounding_smoke_1x20_seed1502` | M15-1 graph grounding smoke | random-valid structured candidates + hetero_entity_v2 graph, requested 1 episode x 20 steps | seed 1502 | mean_step -75.0; sum -375.0 | invalid 0.0; critical 0.0; node/edge grounding 1.0/1.0; missing targets 0 |
| `m15_action_translation_smoke_1x20_seed1501` | M15-1 structured action translation smoke | random-valid structured candidates, requested 1 episode x 20 steps | seed 1501 | mean_step -41.0; sum -205.0 | invalid 0.0; mission critical block 0.0; selected heads node/edge/global=66/25/4; missing targets 0 |
| `m8_keep_strict_alignment_20260601` | M8/KEEP strict evaluator alignment | existing M8 100x500 metrics + KEEP reproduced score; no new training | M8 train 702 / eval 5001-5100; KEEP seed 5001 | M8 KEEP-style -6706.21 ± 1464.759182; KEEP -195.1 ± 65.2865 | strict score column uses `sum_t mean(rew.values())`; M8 legacy fallback from audited `mean_agent_return`; M8 not competitive with KEEP on reward |
| `m15_eval_alignment_m8_keep_20260531` | M15-0 evaluator alignment | existing M8 100x500 metrics + KEEP reproduced score; no new training | M8 train 702 / eval 5001-5100; KEEP seed 5001 | M8 aligned mean_step -6706.21; KEEP mean_step -195.1 | generated `mean_sum_agent_return`, `mean_agent_return`, `mean_step_mean_reward_score`; tests 68 passed |
| `m8_official_style_100x500_dynamic_seed702_eval5001` | M8 Dynamic Graph-HMARL | default_eval official-style, 100 episodes, 500 requested steps | train 702 / eval 5001-5100 | total -33531.05; mean-agent -6706.21 | invalid max 0.0; mission critical block max 0.0; M8 total sums 5 agent returns |
| `keep_official_style_100x500_seed5001_local` | KEEP reproduced external baseline | upstream Scenario4 evaluation, 100 episodes x 500 steps | 5001 | -195.1 | std 65.2865; CybORG v4.0; score sums per-step mean(rew.values()) |
| `sleep_raw_seed201` | Sleep baseline | 10 episodes, episode steps 10 | 201 | -5.5 | M2 短基线；invalid action rate 0.0 |
| `random_raw_seed202` | RandomMasked baseline | 10 episodes, episode steps 10 | 202 | -73.5 | M2 短基线；invalid action rate 0.0 |
| `rule_raw_seed203` | RuleBaseline | 10 episodes, episode steps 10 | 203 | -5.5 | M2 短基线；当前规则在短回合中接近 Sleep |
| `random_mediator_seed204` | RandomMasked + RuleMediator | 10 episodes, episode steps 10 | 204 | -54.0 | M3 短基线；mediator intervention rate 0.1244 |
| `rule_mediator_seed205` | RuleBaseline + RuleMediator | 10 episodes, episode steps 10 | 205 | -8.0 | M3 短基线；未触发 mediator 干预 |
| `train_ippo_seed301` | IPPO short training | 3 updates, rollout steps 4 | 301 | 未聚合 | M4 短训练通过，无 NaN，产出 checkpoint |
| `train_mappo_seed305` | MAPPO short training | 3 updates, rollout steps 4 | 305 | 未聚合 | M4 CTDE 版本短训练通过，产出 checkpoint |
| `train_hmarl_seed303` | H-MARL short training | 3 updates, rollout steps 4 | 303 | 未聚合 | M5 intent/action 分层短训练通过 |
| `train_graph_hmarl_seed304` | Graph Entity-HMARL short training | 3 updates, rollout steps 4 | 304 | 未聚合 | M6 图实体分层模型短训练通过 |
| `eval_mappo_seed405` | MAPPO evaluation | 2 episodes, episode steps 8 | 405 | -60.0 | checkpoint 可加载；invalid action rate 0.0 |
| `eval_hmarl_seed402` | H-MARL evaluation | 2 episodes, episode steps 8 | 402 | -15.0 | checkpoint 可加载；invalid action rate 0.0 |
| `eval_graph_hmarl_seed406` | Graph Entity-HMARL evaluation | 2 episodes, episode steps 8 | 406 | 0.0 | checkpoint 可加载；invalid action rate 0.0 |
| `m7_train_mappo_main_seed701` | MAPPO M7 limit training | 1 update, rollout steps 2 | 701 | 未聚合 | M7 limit 1 框架验收；产出 checkpoint |
| `m7_eval_mappo_main_default_eval_seed1701` | MAPPO M7 default_eval | 1 episode, episode steps 5 | 1701 | -20.0 | M7 limit 1 框架验收；invalid action rate 0.0 |
| `m7_pilot_train_mappo_main_seed701` | MAPPO M7 pilot training | 10 updates, rollout steps 16 | 701 | 未聚合 | 产出 checkpoint；run_status completed |
| `m7_pilot_train_hmarl_main_seed701` | H-MARL M7 pilot training | 10 updates, rollout steps 16 | 701 | 未聚合 | 产出 checkpoint；run_status completed |
| `m7_pilot_train_graph_hmarl_main_seed701` | Graph Entity-HMARL M7 pilot training | 10 updates, rollout steps 16 | 701 | 未聚合 | 产出 checkpoint；run_status completed |
| `m7_pilot_eval_mappo_main_default_eval_seed1701` | MAPPO M7 pilot default_eval | 5 episodes, episode steps 50 | 1701 | -288.0 | invalid action rate 0.0 |
| `m7_pilot_eval_mappo_main_host_alert_order_perturb_seed1702` | MAPPO M7 pilot host_alert_order_perturb | 5 episodes, episode steps 50 | 1702 | -197.0 | observation-level host alert order perturbation；gap -91.0 |
| `m7_pilot_eval_hmarl_main_default_eval_seed1701` | H-MARL M7 pilot default_eval | 5 episodes, episode steps 50 | 1701 | -1274.0 | invalid action rate 0.0 |
| `m7_pilot_eval_hmarl_main_host_alert_order_perturb_seed1702` | H-MARL M7 pilot host_alert_order_perturb | 5 episodes, episode steps 50 | 1702 | -1276.0 | observation-level host alert order perturbation；gap 2.0 |
| `m7_pilot_eval_graph_hmarl_main_default_eval_seed1701` | Graph Entity-HMARL M7 pilot default_eval | 5 episodes, episode steps 50 | 1701 | -108.0 | invalid action rate 0.0 |
| `m7_pilot_eval_graph_hmarl_main_host_alert_order_perturb_seed1702` | Graph Entity-HMARL M7 pilot host_alert_order_perturb | 5 episodes, episode steps 50 | 1702 | -120.0 | observation-level host alert order perturbation；gap 12.0 |

## M8 / KEEP Official-Style Comparison Snapshot

| Method | Evaluator | Metric definition | Episodes | Mean | Std | Interpretation |
| --- | --- | --- | ---: | ---: | ---: | --- |
| M8 dynamic Graph-HMARL | project evaluator | `total_return` sums all blue-agent returns; `mean_agent_return` divides by 5 | 100 | total -33531.05; mean-agent -6706.21 | total 7287.085; mean-agent 1457.417 | stable safety/intent diagnostics, but low absolute reward |
| KEEP | upstream KEEP evaluator | per-step `mean(rew.values())`, summed over the episode | 100 | -195.1 | 65.2865 | strong reproduced external baseline; lacks project safety/intent diagnostics |

结论：KEEP 已经可以作为论文中的 reproduced external baseline 候选。由于 M8 与 KEEP 的 reward aggregation 不完全一致，主表必须写出 metric definition；若目标是严格 leaderboard-style 排名，需要额外做 evaluator/reward aggregation alignment。



## M15-0 Evaluator Alignment Snapshot

| Method | Episodes | mean_sum_agent_return | mean_agent_return | mean_step_mean_reward_score | Std | Safety | Source |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| M8 dynamic Graph-HMARL | 100 | -33531.05 | -6706.21 | -6706.21 | 1457.416984 | invalid max 0.0; mission critical block max 0.0 | fallback from legacy `mean_agent_return` |
| KEEP reproduced | 100 |  |  | -195.1 | 65.2865 | upstream evaluator does not expose project diagnostics | KEEP `evaluation.py` terminal output |

M15-0 结论：后续主表以 `mean_step_mean_reward_score` 为主比较列；M8 raw `total_return` / `sum_agent_return` 不再与 KEEP upstream score 裸比。旧 M8 run 的 aligned score 使用 `mean_agent_return` fallback，因为当前 CAGE4 评估中 5 个 blue agents 固定活跃，`sum_t mean_i reward[i,t] = sum_i return_i / 5`。

产物：`runs/m15_eval_alignment_m8_keep_20260531/m15_evaluator_alignment_summary.md` 与 `docs/04_experiments/m15_evaluator_alignment_spec.md`。



## M8 / KEEP Strict Alignment Supplement（2026-06-01）

| Method | Episodes | KEEP-style mean score | Sample std | Raw total mean | Raw total sample std | Safety | Source |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| M8 dynamic Graph-HMARL | 100 | -6706.21 | 1464.759182 | -33531.05 | 7323.795909 | invalid max 0.0; mission critical block max 0.0 | audited fallback from legacy `mean_agent_return` |
| KEEP reproduced | 100 | -195.1 | 65.2865 |  |  | upstream evaluator does not expose project diagnostics | upstream `evaluation.py` score |

严格口径：KEEP score 为每步 `mean(rew.values())` 后按 episode 求和；M8 后续新 run 必须显式记录 `step_mean_reward_score`。旧 M8 official-style run 没有该字段，本轮审计确认其 100 个 episode 均为固定 5 个 blue agents、per-agent return 相等，且 `sum(per_agent_return)==total_return`、`mean(per_agent_return)==mean_agent_return`，因此只允许将 `mean_agent_return` 作为 KEEP-style score fallback。

严格结论：M8 保持 invalid/critical safety 为 0 且 diagnostics 完整，但 leaderboard-style reward 明显弱于 KEEP；论文不得宣称 M8 优于 KEEP 或达到 leaderboard-equivalent SOTA。产物见 `docs/04_experiments/m8_keep_strict_alignment.md` 与 `runs/m8_keep_strict_alignment_20260601/`。

## M15-1 Action Translation Smoke Snapshot

| Run | Requested | Executed steps | Score | Safety | Candidate evidence |
| --- | ---: | ---: | ---: | --- | --- |
| `m15_action_translation_smoke_1x20_seed1501` | 1 x 20 | 19 | mean_step -41.0 | invalid 0.0; mission critical block 0.0 | selected heads node 66 / edge 25 / global 4; missing node/edge targets 0 |

结论：M15 structured action candidates 可以直接翻译回 BlueEnterpriseWrapper action index 并被环境接受。该 smoke 不代表性能，只证明 M15-1 action enumerator 的合法性和日志链路可用。下一步应做 graph grounding smoke，而不是进入 PPO。



## M15-1 Graph Grounding Smoke Snapshot

| Run | Requested | Executed steps | Score | Safety | Grounding |
| --- | ---: | ---: | ---: | --- | --- |
| `m15_graph_grounding_smoke_1x20_seed1502` | 1 x 20 | 19 | mean_step -75.0 | invalid 0.0; mission critical block 0.0 | node grounding 1.0; edge grounding 1.0; missing node/edge targets 0 |

首次 graph smoke 暴露了 traffic edge 方向问题：wrapper action label 使用 `src -> protected dst`，而旧 graph metadata 的 `traffic_targets` 是 `responsible subnet -> other subnet`。已新增不改变 graph tensor 的 `traffic_action_targets` metadata，专门服务 M15 edge action grounding。修复后 node/edge candidates 均可映射到 operational graph objects。

## 关键发现

- M13 Stage 4 nonzero-weight value objective 诊断已完成。`scripts/train.py` 新增默认关闭的 `--graph-value-nonzero-target-weight`，在 fixed trained actor 口径下把非零 return target 的 value loss 权重设为 3.0；actor drift 保持 0，三场景 eval 仍复现 no-aux 的 0.0/0.0/-2.5 且 safety 全 0。但 off-policy value comparison 显示 valuew3 overall MAE/RMSE 为 0.855/0.921，差于 noaux 0.603/0.626，也差于 fixed_event 0.806/0.874；default/mission/unseen 均更差。它仍在 unseen `target_neg_lt_1` 90-row slice 改善到 MAE/RMSE 0.0952/0.1059（优于 noaux 0.2353/0.2393），但弱于 fixed_event 0.0557/0.0637。结论：scalar nonzero-target weighting 不是可继续扫的 Stage 4 objective，只能作为默认关闭诊断；Stage 5 Hold，Stage 6 禁止。
- M13 Stage 4 fixed-trained-actor value diagnostic 已完成。以 no-aux Stage 4 confirm checkpoint 作为 frozen behavior policy，对 noaux、event-risk pilot 和 fixed-trained-actor event-risk checkpoint 做 off-policy value comparison。Overall MAE/RMSE 分别为 noaux 0.603/0.626、event 0.396/0.403、fixed_event 0.806/0.874；fixed_event 在 default/mission 的 value 误差明显更差。Strict nonzero calibration 只发现一个窄正向 slice：unseen `target_neg_lt_1` 上 fixed_event 90 rows 的 MAE/RMSE 为 0.0557/0.0637，优于 noaux 0.2353/0.2393，better rate 1.0。结论：这是一个真实但很窄的 unseen 负 target calibration signal，不是 Stage 4 value/return Go；下一步若继续 critic objective 分支，应做 balanced/off-policy event target 或 slice-aware value objective，小规模验证，不进入 Stage 5/6。
- M13 Stage 4 fixed-trained-actor event-risk isolation 已完成。`scripts/train.py` 新增默认关闭的 `--init-checkpoint`，从 no-aux Stage 4 confirm checkpoint warm-start 已训练 actor，并用 `graph_policy_loss_coef=0.0` 固定 actor surface 继续训练 critic/value/event aux。该 run 加载 policy tensors 51/51；eval default/mission/unseen 为 0.0/0.0/-2.5，复现 no-aux confirm，safety 全 0。Drift audit 显示 noaux vs fixed_event 的 actor_heads/shared_actor_encoder rel delta 为 0.0/0.0，critic_graph_encoder/critic_head rel delta 为 0.0122/0.0393；policy-gap 中 fixed_event vs noaux 的 intent/action-type changed rate 为 default 0.026、mission 0.026、unseen 0.0。结论：event-risk aux 在固定已训练 actor 时无害，D108 的性能退化主要来自 actor policy update 造成 role/intent surface rotation；但 fixed actor 只复现 no-aux 行为，没有证明 critic/value 新收益，Stage 5 Hold，Stage 6 禁止。
- M13 Stage 4 critic aux policy-gap / frozen-policy 隔离诊断已完成。Policy-gap 显示 return-risk、temporal-return 与 event-risk aux 相比 no-aux 都发生 broad role/intent rotation：三场景 `intent_changed_rate=1.0`，action-type changed 约 0.84-0.89，典型坏替换包括 `Monitor->Sleep`、`AllowTrafficZone->Remove`、`DeployDecoy->Sleep`。补跑 `event_risk + graph_policy_loss_coef=0.0` 后，initial vs frozen-policy actor_heads/shared_actor_encoder drift 为 0.0/0.0，证明 conservative 开关能冻结 actor surface；但该 run 冻结的是初始化 actor，eval default/mission/unseen 为 -30.0/-2.5/-42.5，只能作为 provenance 诊断，不是 Stage 4 performance Go。结论：当前问题不是单一 aux target 语义，而是 aux/critic update 与 actor role surface 的训练几何；Stage 5 Hold，Stage 6 继续禁止。
- M13 Stage 4 event-risk critic aux pilot 已完成并判定 No-Go。Frozen 小门干净：unseen 1-episode eval return 0.0、safety 0，actor_heads/shared_actor_encoder drift 均为 0。10-update seed702 pilot 的 default/mission/unseen return 为 -55.0/-55.0/-45.0，safety 全 0、traffic-control 0.2、selected intent entropy 约 1.30-1.32；pilot actor-path drift 仅为小幅正常训练漂移。结论：`event_risk` 的标签分布更健康，但没有改善 Stage 4 performance，不能继续扩大为 Stage 5/6 证据。
- M13 Stage 4 event-conditioned critic aux target smoke 已完成。`train.py` 新增默认关闭的 `--critic-risk-aux-target-mode=event_risk`，rollout `Transition` 新增 selected action metadata；target 为 negative reward event、selected penalty event 和 traffic action event。`tests/test_models.py` 34 passed；1-update seed702 frozen actor smoke 写出 20 个 target rows，active rate 为 0.75 / 0.15 / 0.35，明显比 simple aux target family 的全 active 标签更有区分度。该结果只支持进入 frozen eval/drift 和小预算 pilot，不是 Stage 5/6 放权证据。
- M13 Stage 4 simple critic aux target distribution audit 已完成。同一 seed702 frozen actor / 1-update 口径下对比 `metadata`、`return_risk`、`metadata_return_risk`、`temporal_return_risk`：每组均为 20 target rows。`metadata` 三维 active rate 全 1.0；`return_risk` 中 return risk 与 traffic metadata active 1.0、immediate risk 0.75；`metadata_return_risk` 三维 active rate 全 1.0；`temporal_return_risk` 中 future/immediate/nonzero active 0.95/0.75/1.0，nonzero flag std 0。结论：simple aux target family 多为全正或近全正标签，aux loss 不能作为 target 有效性的证据，不应继续扩大这些 target variants。
- M13 Stage 4 critic aux target distribution logging 已完成。训练 metrics 现在会为 active aux target 写出 count、每维 mean/std/active-rate，并按 target mode 使用语义化字段名。`m13_stage4_critic_aux_target_stats_smoke_seed702` 证明真实 CAGE4 rollout 可落盘这些字段：20 个 temporal targets 中 future-return risk mean 0.472、active rate 0.95，immediate risk mean 0.0325、active rate 0.75，nonzero return flag active rate 1.0。该结果解释了 temporal target 的边界：短 rollout 中 nonzero flag 几乎没有区分度，后续不能只凭 aux loss 判断 critic target 有效。
- M13 Stage 4 temporal/nonzero critic aux decomposition 已完成。`train.py` 新增 `--critic-risk-aux-target-mode=temporal_return_risk`，默认关闭；target 为 future-return risk、immediate reward risk 与 negative reward-to-go flag。2-update frozen smoke 证明工具链安全可跑，eval return 0.0、safety 0、actor_heads/shared_actor_encoder drift 0。10-update seed702 pilot 的 default/mission/unseen return 为 -55.0/-55.0/-45.0，safety 全 0、traffic-control 0.2、selected-intent entropy 约 1.30-1.32；pilot actor path 有小幅 drift。结论：temporal-return decomposition target 是诊断工具，performance No-Go，不能作为 Stage 5/6 放权依据。
- M13 Stage 4 critic value calibration slice audit 已完成。新增 `scripts/analyze_critic_value_calibration.py`，复用 `value_predictions.jsonl`，按 behavior/scenario/agent/step/return-target bucket 比较 candidate 与 reference 的 MAE/RMSE。Strict gate 要求 nonzero return target，避免把 zero-return default calibration 误判为风险建模能力。旧 no-aux/aux logs 为 4560 rows、255 summary rows、candidates 0；advnorm logs 为 2280 rows、78 summary rows、candidates 0。Hetero 在 zero-return slices 上有局部 MAE/RMSE 改善，但 nonzero-target slices 没有通过 gate。
- M13 Stage 4 policy/checkpoint-conditioned outcome label gate 已完成。新增 `scripts/analyze_policy_checkpoint_outcome_labels.py`，把 active/top10 outcome rows 按 `source_policy_label`、run label 和 profile family 聚合，要求 clean、helpful、harmful=0，并可要求 helpful 跨多个 policy/source labels。Active-only 280 rows / 34 profiles / gate candidates 0；active+top10 两个 source labels 共 2332 rows / 126 profiles / gate candidates 0。现有 positive/no-harm profiles 仍是 source-local exact clue，不能作为 learned replacement-cost gate 或 Stage 6 actor evidence。
- M13 Stage 4 critic auxiliary target reset 第一轮已完成。`train.py` 新增 `--critic-risk-aux-target-mode`，默认 `metadata` 保持旧口径；`return_risk` 使用 reward-to-go risk、immediate reward risk 和 metadata traffic risk。2-update frozen actor smoke 中 aux loss 非零，actor_heads/shared_actor_encoder drift 为 0，eval return 0.0 且 safety 0。10-update seed702 pilot 中 return-risk aux loss 约 0.10-0.18，但 default/mission/unseen return 为 -2.5/-2.5/-30.0，safety 全 0、traffic-control 0.2、intent entropy 约 1.30-1.32。结论：return-risk target 工具链可用，但没有优于 Stage 4 advnorm/vcoef0.1 no-aux，不能作为 Stage 5/6 放权依据。
- M13 Stage 4 active source 1804-1808 strict helpful-run-label gate 已完成。`analyze_policy_action_candidate_context.py` 新增 `--profile-search-min-helpful-run-labels`，要求 profile 的 helpful rows 至少来自多个 run labels。合并 holdouts1804-1808 后共有 280 clean rows：20 helpful、170 harmful、90 neutral，mean delta -3.25；context join 280/280、relation_context_active_rows 280。Profile search 191,447 rows 中 state-conditioned gate candidates 0；56,549 个 profiles 虽有两个 helpful run labels，但 clean/no-harmful profiles 为 0。结论：active action-switch 的跨 holdout positive 仍混入 harmful，不能作为 learned gate/runtime selector/Stage 6 actor evidence。
- M13 Stage 4 active source collection seeds1807/1808 已完成。新 true-unseen baselines return 为 -11.25/-23.75，safety 全 0；每 run 从 `candidate_top_actions` 采 80 条 active action-switch candidates 并做 single-intervention replay。合计 160 rows 为 8 helpful、95 harmful、57 neutral，mean delta -3.0；8 个 helpful 全部来自 1808 的 `Monitor->DeployDecoy restricted_zone_b_subnet_user_host_0`，但该 transition 合并后仍有 21 harmful 和 31 neutral。Context profile search 159,870 rows 中 state-conditioned candidates 0、clean helpful profiles 0。结论：positive source 可以采到，但仍不是可部署 gate。
- M13 Stage 4 entity-state holdout audit 已完成。用新 `entity_state_snapshot` 重跑 seed702 true-unseen holdouts1804/1805/1806，三组各 380 action rows，relation/entity snapshot 覆盖率均为 100%，return 为 -30.0/-16.25/-17.5，safety/invalid/mediator 指标全 0。active action-switch context analyzer 120/120 rows join 成功，overall 仍 helpful 12、harmful 75、neutral 33、mean delta -3.583；profile search 182,044 rows 中 `state_conditioned_gate_candidate=0`，entity-context profiles 135,072 但 clean candidates 0。结论：phase/responsibility/message 标签没有把 exact clue 扩大成可部署 gate，Stage 5 Hold，Stage 6 仍 No-Go。
- M13 Stage 4 entity-state context logging 小门已完成。`evaluate.py` 现在在 action log 中写出 `entity_state_snapshot`，记录 mission phase、preference/original phase、responsible subnets、message bits、zone priority、host alerts 与 responsible traffic counts；`analyze_policy_action_candidate_context.py` 展开 entity phase/responsibility/message/target-responsible buckets。1 episode x 5 step smoke 20/20 rows 写出 snapshot，return 0.0 且 safety rate 0；旧 120 行 Hetero context audit 兼容重跑仍为 helpful 12、harmful 75、neutral 33、mean delta -3.583，缺失旧 entity 字段按 missing 处理。结论：标签链路可用，但还没有形成可放权 gate。
- M13 Stage 4 非零 Hetero context action-switch audit 已完成。用 `relation_intent_gate_coef=0.0` 与 `relation_intent_gate_graph_mode=hetero_entity_v2` 重跑 seed702 true-unseen holdouts1804/1805/1806，确认 context-only baseline 不改变 actor 行为：三组 returns 与原 baseline 一致，selected intent/final action changed rows 均为 0，但每行写出非零 `relation_context_snapshot`。扩展后的 context audit 为 120/120 clean rows、relation_context_active_rows 120、helpful 12、harmful 75、neutral 33、mean delta -3.583；relation-state/candidate-relation/agent-relation context 仍 mixed 或 harmful。因此当前执行点仍是 Stage 4 source/label 诊断：非零 relation context 可审计，但 coarse relation-state bucket 不能作为 learned gate、runtime selector 或 Stage 6 actor action head 的 Go 证据。
- M13 Stage 4 state-conditioned profile search 已完成。`analyze_policy_action_candidate_context.py` 现在会搜索 policy/temporal/target/intent/relation-context 多字段 profile，并过滤 exact-transition alias。Seed702 holdouts 上共搜索 46,972 个组合，真正 state-conditioned clean gate candidates 为 0；唯一正向仍是 exact transition `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`，而 broader `Monitor->DeployDecoy` profile 仍为 mixed（12 helpful / 18 harmful / 24 neutral）。这进一步支持 Stage 5 Hold 与 Stage 6 No-Go。
- M13 Stage 4 active action-switch source-run-label gate 已完成。`analyze_policy_candidate_profile_generalization.py` 新增 `--min-helpful-run-labels`，严格要求 source profile 的 helpful rows 至少来自两个 source holdout。非严格两源审计中 `1804+1805 -> 1806` 只选中 3 个 neutral target rows；严格 `min_helpful_run_labels=2` 后，三组 leave-target 全部 selected 0、source clean-positive profiles 0。说明 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3` 的 helpful 只来自 holdout1805，不是跨 source 稳定 positive。
- M0-M6 当前完成的是“短训练原型”验收，不代表论文级最终性能。
- `BlueEnterpriseWrapper` 的 action mask 能有效避免无效动作，当前所有短运行的 invalid action rate 均为 0.0。
- RandomMasked 在短回合中 return 明显低于 Sleep/RuleBaseline；接入 RuleMediator 后 RandomMasked return 从 -73.5 改善到 -54.0，但这只是单 seed 短实验信号。
- RuleBaseline 当前规则偏保守，短回合中多数情况下接近 Sleep；后续需要增加更细的告警利用、恢复时机和 traffic control 规则。
- IPPO、MAPPO、H-MARL、Graph Entity-HMARL 均已能完成 3 update 短训练并保存 checkpoint；M7 前需要改为多 seed、长 horizon 和更完整指标。
- M7 框架已支持 JSON 配置、dry-run、limit 1 训练评估、observation perturbation、preference mode、mediator mode 和结果聚合；当前只完成最小闭环验收。
- M7-Preflight 已补充 run 防污染、`run_status.json`、训练/评估/baseline 分表、可比较结果表和按 `algorithm + train_seed + ablation` 配对的泛化 gap。
- M7 pilot 的 6 个评估 run 均保持 invalid action rate 0.0；在单 seed、短预算下，Graph Entity-HMARL 的 default_eval return 较高，但 host alert order perturbation 下出现 12.0 的 gap；该结果只能作为流程检查和早期趋势，不能作为论文结论。
- M7-Preflight-2 已完成 Mission-aware Preference、history preference、personalized heads、paired eval seed group 和 intent collapse 诊断指标的 MVP 实现。`hmarl_shared_none` 仍出现极端单一 intent，平均 intent entropy 为 0.0；`hmarl_personalized_static` 将 default 平均 return 从 -770.0 改善到 -220.0，并将 intent entropy 提升到约 1.38。
- `graph_hmarl_personalized_history` 在本轮 paired pilot 中 default 与 host perturb 平均 return 均为 -85.0，paired gap 为 0.0；但该组合依赖 rule mediator，mediator intervention rate 为 0.2，且 conflict type 中存在 `mission_critical_block`，后续需要更细的 scoring mediator 与 traffic-control 约束。
- M7-Preflight-3 已完成 traffic-control preference scoring 与 action-selection guard 加固。最终 `m7_scoring_pilot` 中 `history_current` 与 `history_scoring` 的 invalid action rate、mediator intervention rate、mission critical block rate、mediator changed traffic rate 均为 0.0；增强版 `history_scoring` 安全指标达标，但 mean return 为 -98.3333，低于 `history_current` 的 -75.0，并出现 restore rate 0.0190，说明安全约束有效但仍存在性能/动作替代代价。
- M7-Preflight-4 已完成 action-selection 诊断与 hard/soft preference 对照。`history_current` 仍保持 default/perturb mean return -75.0；`hard_guard` 与 `soft_penalty` 均为 -98.3333，说明当前硬屏蔽和简单 logit penalty 都没有解决 return trade-off。`soft_penalty_selected_rate=0.0` 但 return 仍下降，提示训练期约束会改变策略分布，下一步应转向 preference-aware top-k candidate mediator 或 action preference loss。
- M7-Preflight-5 已实现 evaluation-only preference-aware top-k mediator 和 top-k 诊断指标。`topk_mediator` 安全指标达标，平均 return 与 `history_current` 同为 -75.0，但 `topk_mediator_replacement_rate=0.0`，说明本轮没有实际候选替换，不能证明 top-k mediator 缓解了 hard/soft preference 的 return trade-off。阶段结论为 No-Go，完整 M7 继续暂停。
- M7-Preflight-6 已运行 Action Preference Loss Pilot。`preference_loss` 组安全指标达标，但平均 return 与 `hard_guard` 相同为 -98.3333，低于 `history_current` / `topk_mediator` 的 -75.0；训练期 `loss_pref=0.0`、`preference_penalty_active_rate=0.0`，说明当前 `history_soft` 在 train seed 701 下没有产生有效 preference penalty 信号。本阶段为 No-Go，不进入系数敏感性或完整 M7。
- M7-Preflight-7 已修复 Action Preference Loss 的 penalty 信号。诊断训练产生非零且很窄的训练信号，正式 v2 pilot 中 `preference_loss` 训练均值为 `mean_pref_loss_value=0.1813`、`mean_weighted_loss_pref=0.00907`、`mean_preference_penalty_active_rate=0.00450`，动作分布也发生变化；但 evaluation mean return 仍为 -98.3333，与 hard guard 相同，未达到 `>= -85.0` 的 Go 条件。因此本阶段结论是“信号修复成功、机制效果 No-Go”，完整 M7 继续暂停。
- M7 full readiness gate 已解决 Preflight-7 后的关键阻塞：训练期 mediator 改写动作后用 `policy_weight=0.0` 排除 PPO policy/entropy 项，`history_soft` 不再继承 traffic authority hard block，并增加 Restore soft penalty。v4 preference-loss pilot 中 `preference_loss` evaluation mean return 回到 -75.0，invalid action rate 和 mission critical block rate 均为 0.0，训练 penalty active rate 约 0.0148，达到 action-selection Go。
- `m7_preference_loss_coef_pilot` 显示 `pref_loss_coef=0.01/0.05/0.1` 在当前短预算下均保持 mean return -75.0、安全指标 0.0 和非零训练信号；完整 M7 默认继续使用 `0.05`，但结论边界仍是“未劣化且可解释”，不是最终最优系数证明。
- `m7_hmarl_head_readiness_pilot` 显示 Graph-HMARL personalized dynamic 明显优于 shared dynamic：personalized mean return -75.0、intent entropy 约 1.3701，shared mean return -159.1667、intent entropy 约 0.6090。该结果支持在完整 M7 主线中保留 personalized heads，同时把 shared heads 作为消融对照。
- `m7_graph_entity_readiness_pilot` 显示 dynamic/static/entity-lite Graph-HMARL 三组均保持 invalid action rate 和 mission critical block rate 为 0.0，mean return 分别为 -75.0、-77.5、-77.5；flat MAPPO mean return 为 -401.6667，H-MARL entity-lite 出现 mission critical block rate 约 0.1830。该结果足以进入完整 M7 的表征消融，但不能替代完整多 seed 结论。
- 已创建 `configs/m7_full_experiment_ready.json`，并完成隔离版 `configs/m7_full_experiment_ready_v2.json` 的完整 M7 运行与聚合。`m7_full_ready_v2` 共 360 个 run 全部 completed，paired gap 生成 243 行；完整链路已闭环，但结果为 M8 No-Go。
- `m7_fix_targeted_pilot` 已完成 M7-Fix 阶段 1-3：shifted family preference 使 `mission_preference_shift` 下 critical block 全部降为 0.0，说明 seed 702 的偏好转移安全问题已被定位并修复；但 `intent_entropy_coef=0.02` 未解决 seed 703 evaluation intent collapse，dynamic 仍约 1.02，entity_lite/static 更低。因此 M7-Fix 结论为“safety partial Go、intent No-Go”，不创建完整 M7 v3。
- `m7_intent_stability_seed703_diagnostic`、`m7_intent_stability_seed703_entropy_probe` 与 `m7_intent_stability_seed703_balance_pilot` 已完成 seed 703 intent stability repair。诊断显示 `mean_intent_prob_entropy` 约 1.7724、接近 6 个 intent 的均匀分布上限，但 deterministic argmax 的 evaluation intent entropy 仅约 1.01-1.03，`mean_eval_intent_top1_margin` 约 0.16，说明问题主要是低 margin argmax 固定，而不是高置信度概率塌缩。`intent_entropy_coef=0.05/0.10` 与低温 balance/margin 正则均未提升 evaluation argmax entropy，本阶段 No-Go，confirm 和完整 M7 v3 继续暂停。
- `m7_intent_stability_seed703_tiebreak_pilot` 与 `m7_intent_stability_tiebreak_confirm` 已完成低 margin deterministic responsibility tie-break 修复验证。`action_responsibility` aggressive 版本能提升 entropy 但 return 崩塌，已判定 No-Go；保守 `responsibility` + `intent_tiebreak_margin=0.07` 在 seed 703 三个场景下把 selected-intent entropy 提升到 1.3326-1.3461，同时保持 invalid action、mission critical block 和 mediator intervention 全部为 0.0。confirm 中 seed 702 未退化，paired gap 正常生成 12 行；随后已进入并完成完整 M7 v3。
- `m7_full_ready_v3` 已完成正式完整 M7 v3。聚合结构为 `rows=360`、`train_rows=27`、`eval_rows=324`、`baseline_rows=9`、`gaps=243`；正式 run status 全部 completed，checkpoint load success 最小值为 1.0。Graph-HMARL personalized dynamic 主线的 invalid action、mission critical block 和 mediator intervention 全部为 0.0，intent entropy 最小 1.3308，tiebreak rate 最大 0.3246，return 相对 frozen baseline 未崩塌。本阶段判定为 M7 v3 Go，可以进入 M8 讨论与准备；但 `unseen_seed_eval` 当前与 `default_eval` 共享 seed 与无扰动语义，M8 前必须修正或明确其泛化含义。
- M8 第一阶段已冻结 claim-evidence，并创建 true unseen targeted 配置入口。`docs/04_experiments/m8_claim_evidence.md` 将 M7 v3 结论拆为已支持、待验证和禁止宣称三类；`scenario_eval_seed_offsets={"unseen_seed_eval": 100}` 使 M8 中同一个 logical eval group 的 `unseen_seed_eval` 使用不同 actual eval seed，例如 `1701 -> 1801`。第一批 targeted 配置为 `m8_targeted_graph_tradeoff`、`m8_tiebreak_sensitivity` 和 `m8_shared_head_collapse`，用于在扩大 M8 main 前验证 graph trade-off、tie-break 依赖和 shared-head collapse。
- M8 targeted 已运行并聚合：`runs/m8_targeted_graph_tradeoff_aggregate/`、`runs/m8_tiebreak_sensitivity_aggregate/`、`runs/m8_shared_head_collapse_aggregate/`。结论：dynamic/static 在 true unseen 下维持 safety=0 且 intent entropy 过门控；entity_lite 仍复现 train seed 703 intent 弱点（unseen 下 `mean_intent_entropy≈1.139`）；tie-break margin sweep 显示 `0.07` 的 intent 修复稳定且 tiebreak rate 约 0.20；shared head 在 true unseen 下仍出现 intent collapse（mean intent entropy 约 0.33）且 critical block 均值约 0.061。
- M8 main final 全量配置预计 855 条命令，直接运行成本过高；已新增并完成 `configs/m8_main_final_reduced.json` 作为 first-pass 筛选矩阵。该矩阵 62 runs 全部 completed，聚合结果显示 Graph-HMARL dynamic personalized 是当前 reduced 主线最好候选：三场景 return 均值 default -195.750、shift -188.250、unseen -212.250，critical/mediator 均为 0.0；entity-lite return 次之但仍有 critical/mediator 与 intent collapse failure cases；flat/shared 对照明显较弱。
- M8 main v2 compact 已完成少轮核心确认：初版 compact confirm 因 shared dynamic 图评估过重中止，正式 `configs/m8_main_v2_compact_core.json` 159 runs 全部 completed。聚合显示 Graph-HMARL dynamic personalized overall eval mean return -187.704，default/shift/unseen 为 -190.667/-184.111/-188.333，critical/mediator 0.0，未进入 failure cases；Graph-HMARL entity-lite default 最强但 true unseen 降到 -234.667；sleep baseline -210.417，短预算下仍是强解释边界。当前不恢复 855 条全量矩阵，进入论文主表候选冻结与针对性补跑。
- M8 paper table confirm 已完成最终小规模补跑：`configs/m8_paper_table_confirm.json` 只保留 Graph-HMARL dynamic、Graph-HMARL entity-lite、sleep/rule baselines，48 runs 全部 completed。聚合显示 dynamic overall eval mean return -153.833，entity-lite -167.944，sleep -210.417，rule -273.958；dynamic 三场景 critical/mediator 0.0 且无 failure row，entity-lite 的 unseen mean return 为 -208.000 且 6 行 failure cases。该结果支持冻结论文主线为 dynamic，entity-lite 保留为强消融。
- M9 创新提升阶段已完成 LRR 与 hetero graph 的第一轮判定。LRR 正式 pilot 与 prior 诊断均为 No-Go：LRR alpha0.5 overall return -157.5，差于 argmax -151.0 和 fixed -154.25，entropy 也略低；prior 诊断没有扭转结论。`graph_mode=hetero_entity` prototype 在 seed703 上有正向信号，但 confirm 后整体 return -191.500，略差于 dynamic control -188.375，且 intent entropy 1.323 低于 dynamic 1.523；因此 hetero graph 当前是结构创新候选，不进入论文主线 Go。
- M9 hetero graph 后续诊断已完成：node/edge 消融显示 `hetero_host_subnet` 明显有害（overall -245.156），agent/mission 节点边并未修复 seed702 collapse；relation-aware typed-edge encoder 能降低 seed702 traffic-control 固定并显著改善 true unseen，但 default/mission return 退化、tiebreak overuse 增加，并引入少量 mission-critical block / mediator intervention。最终 `m9_hetero_final_gate` 在新 eval seed group 上复核后，relation 的 overall 均值虽为 -192.500，略好于 dynamic -196.250 和 hetero simple -197.708，但 6 行 failure cases 全部来自 relation，且 default/mission 明显差；因此 relation-aware hetero 不进入论文主表，只作为诊断/未来工作。
- M10 Topology-aware Responsibility Router v2 已完成 seed703 pilot。该模块把 router 从 agent-embedding-only 扩展为 graph/policy feature + agent embedding + mission/preference context，但结果仍为 No-Go：argmax overall -151.00，fixed tie-break -154.25，旧 LRR -157.50，topology router alpha0.25 -197.75，alpha0.5 -224.75。alpha0.25 只略提升 intent entropy；alpha0.5 降低 collapse count 但将 selected traffic-control rate 推高到约 0.391，并在 default/host/true unseen 明显退化。安全指标和 `failure_rows` 仍为 0，说明失败来自算法收益和动作偏置，而不是工程或安全崩溃。
- M11 Hetero Graph 稳定化已完成第一轮：新增 `graph_encoder=relation_safe`，对 mission-critical traffic relation message 做保守 damping。正式 pilot 显示 dynamic control default/mission/unseen 为 -178.125/-184.375/-265.000 且 safety 为 0；relation 和 relation_safe 均为 -235.625/-238.750/-116.875，true unseen 强但 `failure_rows=12`，包含 tiebreak overuse 以及 seed702 的 mission-critical block / mediator intervention。`relation_safe` 与原 relation 基本等价，因此 encoder-side damping No-Go；下一步应转向训练级 typed-relation credit assignment 或 action/intent 层 relation-aware safety 约束。
- M12 Relation-action Credit 已完成动作层 relation credit 判定。实现上从 hetero subnet node mission priority 推导关键性，并用 `relation_action_penalty_coef=2.0` 惩罚高优先级 subnet 的高风险 `BlockTrafficZone` 动作。结果显示该机制确实增强训练信号：relation-action credit 的 train pref loss 从 relation 的约 0.2545/0.2642 提升到约 0.3881/0.4076；但 evaluation 没有改善，default/mission/unseen 为 -235.625/-261.875/-136.875，critical/mediator 约 0.0045，tiebreak 约 0.505，`failure_rows=12` 仍全部来自 relation 与 relation-action credit。结论是 action-layer penalty 不能修复 relation-aware hetero 的 intent/action ranking 问题，当前不继续扫系数，hetero/relation 仍不进入论文主表。
- M13 Hetero Graph v2 已启动 Material Passport 执行轨道：新增 `hetero_entity_v2` 和 no-host/no-agent/no-mission/no-traffic/subnet-only relation masks，并将 node/relation metadata 写入 `EntityGraph.agent_context`。第一轮 smoke 覆盖 default、mission shift 和 true unseen，共 90 条 audit records，证明 relation masks 能扰动 intent/action。随后 targeted audit 扩到每场景 2 episodes x 10 steps，共 1620 records，并新增 action-changing row analyzer：210 个变化行中 top explanation support 154、structural support 56、missing support 0、dangerous masked traffic action 0。Stage 4 critic-only 已完成工程 smoke、10-update pilot、auxiliary risk head ablation、frozen-actor/off-policy value diagnostic、advantage-normalized value pilot 和 seed702 20-update confirm：actor 保持 `graph_mode=dynamic`，critic 读取 `critic_graph_mode=hetero_entity_v2`。seed702 confirm 下 Hetero default/mission/unseen return 为 0.0/0.0/-2.5，同口径 dynamic control 为 -2.5/-17.5/-30.0，safety failure 全 0。Stage 5 已新增默认关闭 relation-gated intent router，并把 actor graph 与 gate metadata 拆开：actor 仍可保持 `dynamic`，gate 用 `hetero_entity_v2` metadata。pure gate audit 中 270 paired rows 产生 19 个 intent/action changes、48 行 unsafe traffic suppression、BlockTrafficZone 为 0；但后续 20-update confirm、margin gate、evidence trigger 和 selection-router 都未过训练放权门。replacement-safety target builder、transition/context calibration、context-rich audit、single-intervention audit、local temporal safety calibration、filtered replay 与 runtime filtered router 已形成完整 evaluation-only 小门：首组 eval seed 与 holdout eval seed 均做到 relation intervention 非零、mean delta 0、safety failure 0。第二 train seed703 曾暴露严重退化：dynamic control default/mission/unseen return 为 0.0/-2.5/-5.0，而旧 Hetero critic-only 为 -52.5/-52.5/-90.0，traffic-control rate 约 0.53。最新修复发现退化主因之一是 `critic_graph_encoder` 初始化发生在 actor modules 之前，导致 critic-only 分支消耗随机数并改变 actor 初始权重；初始化隔离后，seed703 Hetero 回到 -5.0/0.0/-30.0，traffic-control rate 全为 0，intent entropy 提升到约 1.58-1.60，train loss spike 降到 mean/max 17.595/77.695。随后 `--graph-advantage-baseline none` 将 policy advantage 从 `ret - V(s)` 解耦为 reward-to-go，但结果仍为 -5.0/0.0/-30.0，说明 true unseen 差距不能只归因于 critic baseline advantage。policy-gap 诊断显示，init-fix/advnone 的 true unseen 差距先表现为 agent2/agent3 漂到 no-target `Monitor/Stabilize`，`action_responsibility margin=0.12` 可把 unseen 从 -30.0 提到 -15.0 且 safety/traffic 仍为 0，但 residual gap 主要变成 agent3 等的 target drift。target-oracle probe 证明这个子问题有可恢复上限：84 个同 action-type target drift rows 中，dynamic target 有 78.6% 已在 action_resp012 baseline adjusted top-3，平均 rank 2.12、分差 -0.082；全部 dynamic-target batch replay 让 mean return delta +7.5，episode0 从 -20 到 -5，但 local single-intervention 只有 4 helpful/4 harmful/76 neutral，且用单替换 harmful signature 过滤后收益降到 +2.5。target-outcome feature audit 进一步否定了简单规则：candidate-in-top-k 的 66 行含 4 harmful/1 helpful，rank_missing 的 18 行反而有 3 helpful/0 harmful；`server_host->user_host` 的 49 行单步全 neutral，agent3 Analyse 的 38 行全 neutral；局部 helpful/harmful 都集中在 agent0 DeployDecoy 且同类 target transition 会随 step 变号。candidate-level target-ranking audit 展开 baseline logged top-k，84 个 slots 生成 270 个 candidate rows，oracle target 66/84 已在 logged top-k，18/84 需要 missing-oracle 上限补行；`top_logged_alternative` 能命中 58/84 oracle，但同时命中 4 harmful/1 helpful，`server_to_user_logged` 命中 45/84 且全 neutral。outcome-aware target ranker training audit 进一步给出 No-Go：84 slots 中 single helpful logged target 只有 1，single helpful missing oracle 有 3，single harmful logged target 有 4；episode split signature ranker 在 single-helpful 和 batch-positive-safe 两种标签下 positive hit 都为 0，虽然 unsafe selected 为 0。topk10 coverage repair 证明 candidate coverage 可被日志宽度修复：同一 frozen evaluation return 仍为 -15.0、safety 0，但 oracle target 84/84 进入 logged top-k，missing oracle 归零，candidate rows 增到 821，single helpful logged target 变为 4、helpful missing 0。topk10 ep4 outcome expansion 将 target drift rows 扩到 168，Hetero/Dynamic return 仍为 -15.0/-5.0 且 safety/traffic 全 0；single-intervention 为 8 helpful/6 harmful/154 neutral，batch replay mean delta +8.75；`single_helpful_only` 的 temporal/exact split ranker 命中 7/8 positive 且 unsafe/unknown 为 0，但 `batch_positive_safe` 仍选择过多 neutral/unknown。ranker-selected replacement replay 将 temporal/exact ranker 的 20 个 selections 转成 open-loop target replacements，4-episode replay 中 applied 20/20、fallback 0、mean delta +5.0，safety/traffic 仍为 0。最新 evaluation-only target selector 进一步把同一 target ranker 接入 closed-loop eval：temporal/exact selector 均把 topk10 ep4 mean return 从 baseline -15.0 提到 -10.0，各触发 21 次 target substitution，traffic-control/safety failure 仍为 0，并记录 unsafe signature skips 36/15。Stage 4 当前是 robustness partial repair 与 target-ranking closed-loop Go-to-cross-seed，不是多 seed Go；下一步应做跨 episode/seed validation、recent target history 或 richer candidate features，再考虑 learned ranker。Stage 5 继续 Hold，Stage 6 selective actor integration 仍禁止。
- M13 target-ranker selector 已完成 seed703 eval-seed holdout、seed702 cross-checkpoint 负检验、seed702 train-seed-specific source 负检验、transfer-coverage 诊断、signature sweep、recent target history sweep、candidate-profile transfer sweep、feature-family support audit、`score_only` 负对照 replay、target score calibration audit、offline learned-ranker audit 和 seed702 target-source mining。继续使用 seed1803 topk10 ep4 ranker rows，在 seed703 checkpoint 的 true unseen seeds1804/1805/1806 上，temporal selector 聚合从 baseline -22.08 提到 -10.83，safety/traffic failure 为 0；exact selector 聚合 -18.75，seed1806 no-op。迁移到 seed702 checkpoint 后，baseline/temporal/exact 聚合均为 -21.25，selector selected 0。进一步尝试生成 seed702 自身 source 时，dynamic source 在 seed1804 上 mean return -78.75，明显差于 Hetero baseline -30.0；rank-gap 只有 14 rows，candidate target in baseline top-k rate 0.0。transfer audit 显示 seed703 holdout baseline 每 run 有 304/380 eligible rows，temporal selected 6/9/9、exact selected 6/6/3；seed702 baseline 每 run 只有 76/380 eligible rows，temporal/exact usable signature matches 均为 0。signature sweep 显示 seed703 源侧 temporal/exact 仍是唯一 unsafe=0、unknown=0 的正向 split signal；role_rank/rank_score_role 等宽松 variants 可增加 seed703 selected rows，但带来 unknown/unsafe-conflict 风险；seed702 baseline 下全部 strict/relaxed signatures selected 0。history sweep 显示 history variants 在 seed703 holdouts 可 selected 19-146 rows，但源侧会命中 known harmful 或 unknown，且 seed702 cross-checkpoint 仍全部 selected 0。candidate-profile sweep 显示 seed702 每 signature 有 2052 candidate rows、228 eligible slots，但 usable candidate rows 全部为 0；只有 `action_role` / `temporal_action_role` 命中 unsafe。feature-support audit 又显示 seed702 的 semantic feature families clean usable 全为 0，唯一 `score_only` clean support 只有 13 行且过粗；将这 13 行导出为 replacements 后，single-intervention replay applied 13/13、clean 13、helpful 0、harmful 0、neutral 13、mean delta 0.0。score calibration source CV 没有 unsafe hits，但会选中 unverified unknown rows，其中 `policy_score` selected 51、positive 0、unknown 49；seed702 cross-checkpoint 只导出 14 个 replacement，single-intervention replay 14/14 clean neutral。offline logistic learned ranker 加入 policy/history features 后，source CV 中 `policy` 命中 1 个 known harmful，`policy_history` 命中 2 个 known harmful；seed702 cross-checkpoint selected 13/0/4/3，holdout1806 replay 18/18 clean neutral、mean delta 0.0。最新 source mining 对 seed702 holdouts1804/1805/1806 的 33 个 pair 与 eval1802 的 4 个 pair 均给出 usable 0：同 seed 候选无 return 改善或无 same-action target drift，旧 M8/M9 更差或 safety 不干净。结论是 temporal ranker 仍只是在 seed703 policy distribution 下有价值；当前 signature/history/profile/feature/source/scorecard/learned ranker/source-mining 都不能跨 train checkpoint，Stage 6 仍禁止。
- M13 actor/critic drift audit 已完成，作为 Stage 4 conservative update 分支的 provenance 小门。`scripts/analyze_actor_critic_drift.py` 对 dynamic/Hetero checkpoint 做参数分组漂移审计，并可重建 initial state。seed703 init-fix Hetero-vs-dynamic actor drift 很小：actor_heads relative L2 delta 0.022、shared_actor_encoder 0.036、critic_head 0.025；seed702 old Hetero confirm 相对 dynamic/initial 的 actor drift 异常大：actor_heads 1.424、shared_actor_encoder 1.131。该结果说明 seed703 当前 residual gap 不能简单归因于大规模 actor 参数漂移，同时提示 seed702 old confirm checkpoint provenance 需谨慎；下一步应补 clean checkpoint provenance 或做 frozen/lower-policy-loss 小门，Stage 6 继续禁止。
- M13 frozen-policy conservative update smoke 已完成。新增 `--graph-policy-loss-coef`，默认 1.0 保持旧行为；设为 0.0 时 Graph-HMARL actor-side policy/entropy/intent/preference/router loss 都被置零，value/critic-side update 保留。seed702 2-update smoke 训练日志中 `weighted_graph_policy_loss=0.0`、`weighted_graph_entropy_bonus=0.0`；drift audit 显示 initial vs frozen checkpoint 的 actor_heads/shared_actor_encoder relative L2 delta 均为 0.0，critic_graph_encoder 为 0.0037；true-unseen seed1802 1-episode eval return 0.0 且 safety failure 0。该结果证明保守小门可运行，不证明 performance Go；下一步仍需 10-20 update 或 clean provenance confirm，Stage 5 Hold，Stage 6 禁止。
- M13 lower/frozen policy-loss seed703 诊断已完成。`graph_policy_loss_coef=0.1` 确实把 actor drift 降到 initial actor_heads/shared encoder 0.011/0.010，但 default/mission/unseen return 仍为 -5.0/0.0/-30.0；`graph_policy_loss_coef=0.0` 的 actor drift 为 0，但 return 为 -2.5/-25.0/-30.0。两组 safety failure 与 traffic-control rate 都为 0。该结果把 conservative update 分支的边界划清：少动 actor 或冻结 actor 不是 seed703 true-unseen gap 的修复方向，后续不应继续扫该系数。

- M13 policy-candidate replacement replay 已完成。新增 builder 直接从 seed702 baseline 的 `adjusted_top_actions` 导出 `Analyse/DeployDecoy` 同 action-type 近邻 target，不依赖 seed703 source。true-unseen holdouts1804/1805/1806 各 76 个 replacements 全量 replay 后，合计 228/228 applied+clean、helpful 0、harmful 14、neutral 214；invalid/preference violation 最大值 0，fallback_after_target 0。所有 harmful 都是 `DeployDecoy office_network_subnet_server_host_2 -> office_network_subnet_server_host_1`，`Analyse` target replacements 全 neutral。结论是当前 policy-near top-k target pool 不是隐藏正向 source，不能作为 selector 或 actor target-head gate，只能作为 replacement-risk 负证据。

- M13 policy-candidate top10 全候选扩展已完成。将 `candidate_rank_max=10` 且每 slot 保留全部同 action-type target 后，seed702 holdouts1804/1805/1806 合计 2052/2052 applied+clean、helpful 2、harmful 152、neutral 1898；整体 mean delta -1.591，safety 仍为 0。新增 outcome profiler 显示唯一 clean-positive transition 为 `DeployDecoy office_network_subnet_server_host_1 -> DeployDecoy office_network_subnet_user_host_4`，合计 10 rows 中 helpful 2、harmful 0、neutral 8；在 holdout1804/1805 做 profile batch replay时各 applied 5、mean delta +10.0、min delta 0、safety 0。该结果把 Stage 4 从“seed702 无任何正向 top-k source”推进到“有一个稀疏 exact transition source candidate”，但由于全候选 harmful 很多，仍不能进入 Stage 5/6 放权。

- M13 policy-candidate profile transfer 已完成。新增 `build_policy_candidate_profile_transfer.py`，只用 source holdout 的 clean-positive exact transition profile 选择 target replacement rows。1804->1805 与 1805->1804 各 selected 5 rows，filtered batch replay 均 5/5 applied、fallback 0、mean delta +10.0、min 0、max +40、safety failure 0；1804/1805->1806 selected 0，reading 为 `no_target_profile_coverage`。该结果说明 `DeployDecoy server_host_1 -> user_host_4` 不是纯同源 hindsight artifact，但覆盖仍太窄，只能作为 Stage 4 source-label candidate，不能作为 Stage 6 actor target head 或 runtime selector 放权依据。

- M13 policy-candidate profile-family generalization 已完成。新增 `analyze_policy_candidate_profile_generalization.py`，在 exact transition 之外检查 `action_role`、`action_role_rank`、`action_role_score`、`action_role_rank_score` 和 `agent_action_role_rank_score` 是否能扩大 coverage。结果是负向的：1804+1805->1806 中 exact transition source clean-positive profile 为 1 但 target selected 0；broader families 的 source clean-positive profiles 全为 0，且每个 family 都有 1 个 source harmful rejection。1804+1806->1805 与 1805+1806->1804 只有 exact transition selected 5 rows，target helpful 1、harmful 0、neutral 4、mean delta +8.0。结论：profile 可以作为窄覆盖 source-label candidate，但 broader family 不能升级成 hard selector、learned gate 或 Stage 6 actor target head。

- M13 active action-switch source 诊断已完成。`build_policy_candidate_replacements.py` 现在可显式读取 `candidate_top_actions`，允许 no-target `Monitor/Stabilize/Sleep` baseline 切到 host-level `Analyse/DeployDecoy/Restore/Remove` candidate。seed702 holdouts1804/1805/1806 各 selected 40 rows，合计 single-intervention 120/120 applied+clean、helpful 12、harmful 75、neutral 33、mean delta -3.583。helpful 全部出现在 1805；1804/1806 helpful 0。`Restore` 57/57 harmful，`Remove` 9/9 neutral，`DeployDecoy` 为 mixed profile。1805 的唯一 clean-positive transition 到 1804 无覆盖，到 1806 只有 3 个 neutral rows。结论：active source 不为空，但没有稳定干净的跨 holdout evidence，不能作为 learned gate、runtime selector 或 Stage 6 actor head。

- M13 active action-switch context label audit 已完成。新增 `analyze_policy_action_candidate_context.py`，将 active outcome rows 与 baseline `action_selection.jsonl` 按 run/episode/step/agent join，补充 candidate score/rank、score gap、intent margin/prob gap/entropy bucket、tiebreak reason、target role/subnet 和 relation-context active flag。120/120 rows 成功 join，candidate_in_policy_slate_rate 1.0，candidate_top_policy_action_rate 0.55；overall 仍为 helpful 12、harmful 75、neutral 33，mean delta -3.583，relation_context_active_rows 0。唯一 cross-holdout clean-positive context slice 是 `Monitor->DeployDecoy operational_zone_b_subnet_server_host_3`，6 rows 中 helpful 2、harmful 0、neutral 4、mean +1.667，覆盖 1805/1806；但更粗的 `Monitor->DeployDecoy`、`operational_zone_b_subnet`、score/rank、agent-action 和 intent-context 分组仍 mixed 或 harmful。结论：context label 只是把 positive clue 收窄，不能形成 Stage 5 learned gate 或 Stage 6 actor 放权。

## M13 Hetero Graph v2 Counterfactual Audit

M13 对应用户要求重新大改 Hetero graph 的 Material Passport 路线。它不延续 M12 的 action penalty 修补，而是先把 Hetero Graph v2 拆成可审计 schema 与 counterfactual relation masks。

关键产物位于：

- `scripts/audit_hetero_relation_counterfactual.py`
- `runs/m13_hetero_v2_counterfactual_smoke_seed702/`
- `runs/m13_hetero_v2_counterfactual_mission_shift_seed702/`
- `runs/m13_hetero_v2_counterfactual_unseen_seed702/`
- `runs/m13_hetero_v2_counterfactual_default_targeted_seed702/`
- `runs/m13_hetero_v2_counterfactual_mission_shift_targeted_seed702/`
- `runs/m13_hetero_v2_counterfactual_unseen_targeted_seed702/`
- `runs/m13_hetero_v2_action_change_audit_targeted/`
- `runs/m13_hetero_v2_critic_only_smoke_seed702/`
- `runs/m13_hetero_v2_critic_only_smoke_eval_seed702/`
- `runs/m13_hetero_v2_critic_only_pilot_seed702/`
- `runs/m13_hetero_v2_critic_aux_pilot_seed702/`
- `runs/m13_hetero_v2_critic_aux01_pilot_seed702/`
- `runs/m13_dynamic_critic_control_pilot_seed702/`
- `runs/m13_stage5_evidence_gate_coef005_pilot_seed702/`
- `runs/m13_stage5_evidence_gate_coef005_confirm20_seed702/`
- `runs/m13_stage5_relation_evidence_router_v2_default_seed702/`
- `runs/m13_stage5_relation_evidence_router_v2_mission_seed702/`
- `runs/m13_stage5_relation_evidence_router_v2_unseen_seed702/`
- `docs/04_experiments/m13_hetero_graph_v2_material_passport.md`

| graph_mode | 主要信号 | 当前解释 |
| --- | --- | --- |
| `hetero_entity_v2` | baseline 无变化 | full v2 对照正常 |
| `hetero_entity_v2_no_host` | 15 records；intent changed 0.200、action changed 0.200、mean L1 0.058 | host relation 至少能扰动部分 agent 决策 |
| `hetero_entity_v2_no_agent` | 15 records；action changed 0.200、mean L1 0.011 | agent-responsibility relation 对 action ranking 有影响 |
| `hetero_entity_v2_no_mission` | 15 records；action changed 0.200、mean L1 0.011 | mission-subnet relation 对 action ranking 有影响 |
| `hetero_entity_v2_no_traffic` | 15 records；action/intent changed 0.000、mean L1 0.008 | 当前短初始状态下 traffic relation 不是主导扰动源 |
| `hetero_entity_v2_subnet_only` | 15 records；action changed 0.400、mean L1 0.138 | 全部 hetero relation 移除会明显改变部分 agent 决策 |

解释边界：该结果来自每场景 1 个 episode 的短 smoke，且当前有效记录集中在初始状态附近。它证明 M13 的低成本审计链路可运行，并给出 relation-sensitive 信号；尚不能证明 Hetero Graph v2 提升 return、泛化性或安全性，也不能决定哪些 relation 应进入 actor。M13 同步新增 `relation_explanations`，用于把后续 action-changing rows 映射到 host/agent/mission/traffic relation reasons，但该解释分数不参与策略输出。

Targeted action-change audit 进一步扩大到每场景 2 episodes x 10 steps，三场景合计 1620 records。`runs/m13_hetero_v2_action_change_audit_targeted/action_change_audit.md` 给出的 gate 摘要为：changed rows 210、top-explanation support 154、structural support 56、missing support 0、dangerous masked traffic 0。按 mask 聚合：

| graph_mode | changed rows | intent changed | selected traffic | dangerous traffic | gate reading |
| --- | ---: | ---: | ---: | ---: | --- |
| `hetero_entity_v2_no_agent` | 30 | 0 | 30 | 0 | agent responsibility 能稳定改变 traffic target ranking，但必须先限制在 critic/risk 层 |
| `hetero_entity_v2_no_host` | 56 | 54 | 2 | 0 | host relation 对 Investigate/Stabilize 有强扰动，解释多为 structural support |
| `hetero_entity_v2_no_mission` | 30 | 0 | 30 | 0 | mission relation 能改变 traffic target ranking，仍需 traffic safety gate |
| `hetero_entity_v2_no_traffic` | 0 | 0 | 0 | 0 | 当前状态覆盖下 traffic relation 不是直接扰动源 |
| `hetero_entity_v2_subnet_only` | 94 | 4 | 36 | 0 | 移除全部 hetero relation 会改变 action ranking，并且部分行抑制 traffic action |

当时结论：relation influence 已经可审计且没有危险 traffic 增加，因此可以进入 Stage 4 critic-only design / 小训练；但当时仍不能进入 Stage 5/6。尤其是 no-agent/no-mission 会改变 `AllowTrafficZone` 的目标边，说明 actor 放权前必须有 relation-gated intent 和 traffic safety gate。后续 Stage 4 confirm 已放行 Stage 5，且 Stage 5 当前仅在 intent gate 层做受控候选。

Stage 4 critic-only smoke 已接通独立 value-side graph path。训练命令使用 `--graph-mode dynamic --critic-graph-mode hetero_entity_v2`，checkpoint metadata 记录 `critic_graph_mode=hetero_entity_v2` 且 state dict 包含 `critic_graph_encoder.*`。最小评估 smoke 指标为：`mean_total_return=0.0`、`mean_invalid_action_rate=0.0`、`mean_mission_critical_block_rate=0.0`、`mean_preference_block_violation_rate=0.0`、`mean_traffic_control_action_rate=0.0`、`mean_intent_prob_entropy=1.7805`。随后 seed702 10-update pilot 与同预算 dynamic control 对比：

| 方法 | loss_base mean / max | default | mission | unseen | traffic-control rate | safety failure | selected intent entropy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| critic-only Hetero v2 | 72.37 / 390.13 | -2.5 | -2.5 | -30.0 | 0.0 / 0.0 / 0.0 | 0 | 0.978 / 1.013 / 0.985 |
| dynamic control | 478.65 / 2129.66 | 0.0 | 0.0 | -27.5 | 0.2 / 0.2 / 0.2 | 0 | 1.712 / 1.741 / 1.712 |

当时读法：critic-only Hetero v2 对 value-side spike 与 traffic-control 保守性有正向信号，但 return 未改善，selected intent entropy 明显低于 control。这个 no-aux pilot 不能把 Stage 4 升级为 Stage 5，只能继续做 critic-only value/risk head 方向的复核。

Auxiliary risk head 复核新增三维目标：mission risk、critical traffic risk、responsibility signal。`critic-risk-aux-coef=1.0/0.1` 均能产生非零 aux loss，但没有形成 Go 证据：

| 方法 | loss_base mean / max | aux loss mean | default | mission | unseen | selected intent entropy |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| critic aux coef 1.0 | 408.33 / 2475.94 | 0.0718 | -2.5 | -2.5 | -30.0 | 1.088 / 1.088 / 1.088 |
| critic aux coef 0.1 | 408.32 / 2475.94 | 0.0722 | -2.5 | -2.5 | -30.0 | 1.088 / 1.088 / 1.088 |

该结果说明 auxiliary risk target 在该轮只能轻微改善 no-aux 的 selected intent entropy，但仍明显低于 dynamic control，并且 value-side spike 比 no-aux 更高。因此 auxiliary risk head 当时判定为 No-Go，不能作为 relation-gated intent 的入口。

随后补充 frozen-actor/off-policy value diagnostic，避免把 actor 行为差异误当成 critic 价值。`scripts/diagnose_critic_value_offpolicy.py` 使用 frozen behavior checkpoint 采样状态和 reward-to-go target，再让候选 checkpoint 只输出 value。两个行为分布分别是 dynamic control 与 hetero no-aux；候选为 dynamic、hetero no-aux、hetero aux 1.0、hetero aux 0.1。整体结果：

| frozen behavior | candidate | MAE | RMSE | corr | explained variance | 判定 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| dynamic | dynamic | 1.492 | 3.232 | -0.029 | -0.003 | RMSE 最低 |
| dynamic | hetero no-aux | 1.387 | 3.302 | -0.068 | -0.001 | MAE 小幅更低但 RMSE/corr 更差 |
| dynamic | hetero aux 1.0 | 1.365 | 3.319 | -0.059 | -0.001 | No-Go |
| dynamic | hetero aux 0.1 | 1.366 | 3.318 | -0.059 | -0.001 | No-Go |
| hetero no-aux | dynamic | 1.584 | 3.520 | -0.026 | -0.002 | RMSE 最低 |
| hetero no-aux | hetero no-aux | 1.584 | 3.607 | -0.063 | -0.001 | 未胜出 |
| hetero no-aux | hetero aux 1.0 | 1.584 | 3.627 | -0.054 | -0.001 | No-Go |
| hetero no-aux | hetero aux 0.1 | 1.584 | 3.626 | -0.054 | -0.001 | No-Go |

当时读法：Hetero critic 的 MAE 小优势主要来自更接近 0 的 calibration；在有非零 target 的 mission/unseen 与 hetero behavior 分布上，dynamic critic 的 RMSE 更低，所有 candidate 的 correlation 与 explained variance 均接近 0 或为负。因此该轮 off-policy value diagnostic 也不能放行 Stage 5；后续 Stage 4 判定先由 advantage-normalized value pilot 更新为 Go-to-confirm，再由 20-update confirm 更新为 confirm Go。

随后修正 Graph-HMARL update 的诊断口径：保留默认 `raw` advantage 与 `0.5` value loss 系数不变，新增 `--graph-advantage-mode normalized` 与 `--graph-value-loss-coef 0.1` 作为 Stage 4 value-side 稳定性候选。seed702 10-update 对照显示：

| 方法 | loss_base mean / max | default | mission | unseen | safety failure | selected intent entropy | traffic-control rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hetero v2 advnorm/vcoef0.1 | 79.418 / 484.221 | 0.0 | 0.0 | -2.5 | 0 | 1.561 / 1.561 / 1.561 | 0.126 / 0.158 / 0.126 |
| Dynamic advnorm/vcoef0.1 | 14.862 / 67.115 | 0.0 | 0.0 | -27.5 | 0 | 1.712 / 1.741 / 1.712 | 0.2 / 0.2 / 0.2 |
| Hetero v2 previous no-aux | 72.370 / 390.131 | -2.5 | -2.5 | -30.0 | 0 | 0.978 / 1.013 / 0.985 | 0.0 / 0.0 / 0.0 |

这说明 Stage 4 仍有可修复空间：Hetero v2 在不放权 actor 的前提下，通过更稳的 graph update 口径恢复了 default/mission return，并显著改善 true unseen。补充 off-policy value diagnostic 对新 checkpoint 的读法是混合的：dynamic behavior 下 dynamic RMSE 仍略低，hetero behavior 下 hetero RMSE 更低；因此当前不能直接写成 value head 全面胜出。

当时判定：Stage 4 从 Hold 推进为 Go-to-confirm。下一步只允许做 20-update seed702 或第二 train seed 的小规模确认；确认通过前，Stage 5 relation-gated intent 与 Stage 6 actor selective integration 仍不启动。该确认已在 confirm20 中完成。

20-update seed702 confirm 已完成。训练/eval 仍保持 actor `dynamic` graph，Hetero 组只让 critic 读取 `hetero_entity_v2`；dynamic control 使用同样的 normalized advantage 与 `graph_value_loss_coef=0.1`：

| 方法 | loss_base mean / max | default | mission | unseen | safety failure | selected intent entropy | traffic-control rate |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Hetero v2 confirm20 | 82.375 / 618.005 | 0.0 | 0.0 | -2.5 | 0 | 1.398 / 1.398 / 1.332 | 0.200 / 0.200 / 0.200 |
| Dynamic confirm20 | 31.763 / 208.931 | -2.5 | -17.5 | -30.0 | 0 | 1.609 / 1.630 / 1.609 | 0.200 / 0.200 / 0.205 |

Confirm 判定：Stage 4 通过。Hetero v2 在 default、mission shift 和 true unseen 三个场景均不低于 dynamic control，safety failure 仍为 0，selected intent entropy 没有 collapse，traffic-control 没有反弹。但 Hetero 的 value-side loss spike 高于 dynamic control，因此下一步只能进入 Stage 5 的受控 relation-gated intent router；不能跳过 gate 进入 Stage 6 selective actor integration。

Stage 5 先实现默认关闭的 relation-intent gate。新增 `--relation-intent-gate-coef` 和 `--relation-intent-gate-graph-mode`，后者允许 actor graph 继续使用 `dynamic`，而 gate 单独读取 `hetero_entity_v2` metadata。pure gate targeted audit 使用 Stage 4 confirm20 checkpoint，default/mission/unseen 各 2 episodes x 10 steps，对比 gate-on/off：

| 场景 | paired rows | intent/action changed | unsafe suppressed rows | off traffic | on traffic | on BlockTrafficZone | return / safety |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| default | 90 | 9 | 16 | 18 | 12 | 0 | 0.0 / 0 |
| mission | 90 | 4 | 16 | 18 | 16 | 0 | 0.0 / 0 |
| unseen | 90 | 6 | 16 | 18 | 12 | 0 | 0.0 / 0 |

读法：gate 能在不改 actor graph/action head 的情况下改变 intent/action，并且 traffic safety gate 会抑制 unsafe `ControlTraffic`，没有引入 `BlockTrafficZone` 或 safety failure。因此允许进入 Stage 5 小训练 pilot。

Stage 5 10-update pilot 仍使用 actor `dynamic`、critic `hetero_entity_v2`、gate metadata `hetero_entity_v2`，并沿用 normalized graph advantage 与 `graph_value_loss_coef=0.1`：

| 方法 | loss_base mean / max | default | mission | unseen | safety failure | selected intent entropy | collapse count | traffic-control |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Stage 5 coef0.1 | 78.633 / 484.221 | 0.0 | 0.0 | -2.5 | 0 | 1.022 / 1.022 / 0.950 | 4 / 4 / 5 | 0.000 / 0.000 / 0.000 |
| Stage 5 coef0.05 | 79.418 / 484.221 | 0.0 | 0.0 | -2.5 | 0 | 1.561 / 1.511 / 1.561 | 3 / 3 / 3 | 0.126 / 0.158 / 0.126 |
| Stage 5 coef0.025 | 79.418 / 484.221 | 0.0 | 0.0 | -2.5 | 0 | 1.561 / 1.561 / 1.561 | 3 / 3 / 3 | 0.126 / 0.158 / 0.126 |
| Stage 4 confirm20 | 82.375 / 618.005 | 0.0 | 0.0 | -2.5 | 0 | 1.398 / 1.398 / 1.332 | 4 / 4 / 5 | 0.200 / 0.200 / 0.200 |

当时判定：`coef=0.1` Hold，因训练后过度压制 traffic-control 且 intent entropy 退化；`coef=0.05` Go-to-confirm，因 return/safety 不退化、entropy 和 collapse count 优于 Stage 4 confirm20，traffic-control 更保守但未归零。

Stage 5 后续 confirm 改写了该判定。`coef=0.05` 与 `coef=0.025` 的 20-update confirm 都保持 return/safety 干净，但 selected intent entropy 均退化到 default/mission/unseen 1.259/1.296/1.259，collapse count 为 4/4/4，低于 Stage 4 confirm20。新增 margin gate 后，`margin=0.12` 因 eval intent margin max 仅约 0.05 而没有 suppression；`margin=0.02` 能把 gate active 从 190/190 降到约 113-114/190，但 selected intent/action 分布和 return 指标基本不变。

随后新增 `--relation-intent-gate-trigger-mode evidence`，把旧 `metadata` 触发口径与动态 evidence 触发口径拆开。`evidence` 模式只把 host alert、subnet blocked state 和 currently blocked traffic 当作正向 relation bias 证据，不再把静态 `comms_policy_blocked_mean` 当作动态信号。该模式把 default/mission/unseen gate active rows 降到 58/56/50，10-update pilot 重新出现健康 entropy：1.550/1.557/1.555，collapse count 3/3/3；但 20-update confirm 又退回 entropy 1.259/1.296/1.259，collapse count 4/4/4。return 仍为 0.0/0.0/-2.5，safety failure 为 0。

因此 Stage 5 目前为 Hold：relation gate 工程、审计链路和 evidence 稀疏化均成立，但训练后稳定分工证据不足。Stage 6 action head 仍未放权；下一步不应继续盲扫 `coef`、margin 或 trigger 稀疏度，而应改变 gate 学习目标，例如 relation-risk auxiliary 或 action-top-k/evidence-aligned router。

冻结 Stage 4 checkpoint 的 selection-router 诊断进一步确认了这个边界。新增 `intent_selection_mode=relation_evidence` 后，router v1 在 default/mission/unseen 的 tiebreak rate 为 0.116/0.089/0.105，能产生关系驱动的 intent 变化，但 default/mission return 降到 -25.0，主要因为部分 `Deceive/ControlTraffic` 被改成低价值 `Stabilize/Monitor`。收窄后的 v2 只响应正向 evidence 且要求候选 action score 竞争性，return/safety 回到 0.0/0.0/-2.5 和 safety 0，但 tiebreak rate 变为 0.0/0.0/0.0，基本退化为 Stage 4 argmax。新增 replacement-cost audit 后，default v1 有 23 个 replacement rows，其中 11 个落在 return delta 为负的 episode；mission v1 有 18 个 replacement rows，其中 9 个 harmful；unseen v1 有 20 个 replacement rows，但 episode return delta 为 0。target builder 进一步输出 `replacement_safety_targets.csv` 和 `replacement_transition_summary.csv`，把这些 rows 转成 `replacement_safe_target` / `replacement_cost_target`。随后 transition-level calibration 在 leave-one-scenario-out 中抓住 default/mission 全部 harmful rows，但 default/mission safe rows 与 unseen 全部 neutral rows 也被预测为 unsafe，说明不能把 transition risk 表直接接成 gate。context-signature calibration 加入 relation flags、traffic gate、intent margin、gate margin、selection-score delta 与 action introduced/removed 后仍未通过：default harmful recall 只有 5/11，mission safe keep 只有 2/9，unseen safe keep 为 0/20，且多个 context signatures 同时包含 safe/unsafe rows。随后补充 state/relation context 并新增 `relation_evidence_audit` 重跑三场景：default/mission/unseen replacement rows 为 10/10/6，calibration 抓住 default/mission 10/10 harmful rows但 safe keep 仍为 0，unseen 6/6 neutral 仍被抑制。更关键的是 attribution confidence 显示 default/mission 的 harmful rows 全部来自 multi-replacement cost episode，说明当前 target 是低置信 episode-level 归因。因此手写 relation tie-break、transition-only scorer、context scorer 和 context-rich episode-level target 都不能作为 Stage 5 Go。

补充 single-intervention audit 后，归因强度提升但 Stage 5 仍未通过。新增 `scripts/audit_relation_single_intervention.py` 对 baseline action log 做 open-loop replay，并对每个 replacement 单独注入一次 candidate action：default/mission/unseen 分别得到 10/10/6 个 clean applied rows，`fallback_after_target=0`。default 与 mission 各只有 1 个局部 harmful replacement，均为 episode 1 step 2 `blue_agent_4` 的 `Deceive/DeployDecoy -> Stabilize/Sleep`，single-intervention return delta 为 -50；其余 default/mission rows neutral，unseen 6/6 neutral。这个结果证明 multi-replacement episode 中确有单替换局部成本，但同一 transition 在其他时间和 true unseen 中仍可 neutral，且现有 relation/context snapshot 不能区分 harmful 与 neutral 样本。因此 current relation-evidence replacement 仍不能接入 gate/actor；下一步应构造 temporal/outcome-aware replacement-safety target 或更强 local causal learner，先在 evaluation-only calibration 中同时满足 harmful caught 与 neutral keep。

随后新增 local temporal replacement-safety calibration。`scripts/calibrate_relation_single_intervention_safety.py` 使用 agent、intent/action transition、normalized action label、exact step 与 step bucket 构造局部 signature，unknown signature 默认 safe，只 suppress 训练场景中出现过且无 safe conflict 的 harmful signature。三场景 leave-one-scenario-out 结果为 default/mission/unseen accuracy 1.0/1.0/1.0：default 与 mission 各抓住 1/1 harmful、safe suppressed 为 0/9；unseen 0/6 neutral 被抑制。唯一 unsafe signature 是 `blue_agent_4 / Deceive->Stabilize / DeployDecoy->Sleep / office_network_subnet_server_host_2 / step_exact=2`，rows=2、unsafe=2、mean delta=-50。这说明 local temporal target 已经解决 transition/context scorer 的 over-suppression 问题，但它仍是 single seed、exact-step 的 evaluation-only diagnostic。

进一步的 filtered-replacement replay 验证了这个 local suppressor 不会把 relation intervention 全部压掉。`scripts/audit_relation_filtered_replacement_replay.py` 使用 baseline open-loop replay，并执行所有未命中 unsafe signature 的 candidate relation replacements：default/mission 各 suppress 1 个 unsafe replacement、apply 9 个 safe replacements，mean filtered return delta 均为 0.0；unseen suppress 0、apply 6，mean delta 0.0；三场景 fallback rows 均为 0。随后 runtime filtered router 将同一 suppressor 接入 `scripts/evaluate.py` 的 `relation_evidence_audit` 路径：首组 eval seed default/mission 各在闭环评估中 suppress 1 次 `blue_agent_4 Deceive/DeployDecoy -> Stabilize/Sleep`，并分别保留 7 个最终 relation replacements；unseen suppress 0、保留 6 个 replacement。holdout eval seed1702/1802 中 default/mission 各 suppress 1、保留 4 个最终 replacement，unseen suppress 0、保留 7 个 replacement。两组三场景 replacement-cost audit 的 mean return delta 均为 0.0，candidate safety failure 为 0。该结果是 Stage 5 的 holdout closed-loop evaluation-only 正向小门：relation intervention 非零、已知 harmful pattern 被过滤、return 不再下降。但它仍复用同一 train seed/checkpoint 与本地 signature table，不等价于训练后 relation-gated intent confirm，也不放行 Stage 6 selective actor integration。

## M13 Target-ranker Holdout 复核

Target-ranker selector 现在有三层证据：seed1803 closed-loop、首个 holdout seed1804、以及新增 holdout seeds1805/1806。三组都使用同一个 frozen seed703 init-fix checkpoint 和 seed1803 topk10 ep4 `target_ranker_rows.csv`，因此它们只能证明 eval-seed holdout，不等于跨 train seed 或 actor 放权。

| Eval seed | Baseline mean | Temporal mean | Temporal delta | Exact mean | Exact delta | Selector/safety 读法 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| 1804 | -16.25 | -11.25 | +5.00 | -11.25 | +5.00 | temporal/exact 各 selected 14；unsafe skips 27/13；traffic/safety 0 |
| 1805 | -21.25 | -8.75 | +12.50 | -16.25 | +5.00 | temporal selected 21、exact 14；unsafe skips 36/11；traffic/safety 0 |
| 1806 | -28.75 | -12.50 | +16.25 | -28.75 | +0.00 | temporal selected 21、exact 7；unsafe skips 30/6；traffic/safety 0 |
| 聚合 | -22.08 | -10.83 | +11.25 | -18.75 | +3.33 | temporal selected 56、exact 35；traffic/safety 全 0 |

当前读法：temporal-role-rank 是更稳的 Stage 4 target-ranking 候选，三个 holdout eval seeds 都有正向 return 且没有 traffic-control 或 safety failure；exact-target-temporal 在 seed1806 退化为 no-op，说明 exact signature 太窄或跨 episode/seed 泛化不足。下一步仍应做跨 train seed / cross-ranker-source、recent target history、candidate score calibration 或 responsibility-order features。Stage 6 selective actor integration、learned replacement-cost gate 和 HGT/R-GCN-lite 继续暂停。

随后做了一个更严格的 cross-checkpoint 负检验：ranker rows 仍来自 seed703，但 checkpoint 换成 seed702 Stage 4 confirm20。结果显示 selector 安全但完全 no-op：

| Eval seed | Baseline | Temporal | Exact | Selector 触发 |
| --- | ---: | ---: | ---: | --- |
| 1804 | -30.00 | -30.00 | -30.00 | temporal/exact selected 0 |
| 1805 | -16.25 | -16.25 | -16.25 | temporal/exact selected 0 |
| 1806 | -17.50 | -17.50 | -17.50 | temporal/exact selected 0 |
| 聚合 | -21.25 | -21.25 | -21.25 | selected 0；traffic/safety failure 0 |

每个 selector run 均为 `action_type_filtered=304`、`no_matching_signature=76`，说明 seed703 temporal/exact signatures 没有迁移到 seed702 checkpoint 的 action/target distribution。该结果把 gate 往保守方向推：temporal-role-rank 可以继续做 seed703 eval-seed holdout 候选，但不能被写成跨 train seed 可部署 ranker。

2026-05-30 继续补了 recent target history 复核。新的 candidate/ranker rows 使用 previous-step history，不让同一步多 agent 互相泄漏。结果显示 candidate rows 为 1658、oracle logged top-k coverage 仍为 168/168；源侧 `history_target` 和 `agent_history_target` 各 selected 14 但含 2 个 known harmful，`temporal_history_target` selected 20 但含 1 harmful 和 5 unknown，`role_rank_history` selected 52 但 unknown 21。transfer 到 seed703 holdouts 时 history variants 有非零 coverage：`history_target`/`agent_history_target` selected 34，`temporal_history_target` selected 19，`role_rank_history` selected 146；但 transfer 到 seed702 cross-checkpoint 时全部 signatures selected 0、usable 0。该结果说明 recent history 只能作为 learned/richer feature 候选，不能用 hard signature 解除 Stage 4 卡口。

随后将 transfer audit 下钻到 candidate-profile level。新增输出显示 seed703 holdouts 中每个 signature 有 7708 candidate rows、912 eligible slots；`temporal_role_rank` 有 usable candidate rows 48、unsafe 3，`role_rank` 有 usable 302、unsafe 304。seed702 cross-checkpoint 中每个 signature 有 2052 candidate rows、228 eligible slots，但全部 strict/relaxed/history signatures 的 usable candidate rows 都是 0；`action_role` 与 `temporal_action_role` 只命中 unsafe，不提供可用正向候选。seed702 no-source profiles 主要是 `blue_agent_4 DeployDecoy office_network_subnet_server_host_2 -> public/admin user_host`，rank 多在 4 以后、score delta 通常低于 -0.20。该结果说明 no-op 不是 selector 漏选，而是当前 source 没有覆盖 seed702 candidate profile；下一步应转向 learned/policy-conditioned ranker 或寻找 seed702 正向 source。

## M12 Relation-action Credit 判定

M12 对应 M11 后的“训练级 typed-relation credit / action 层 relation-aware safety 约束”尝试。关键产物位于：

- `configs/m12_relation_action_credit_pilot.json`
- `runs/m12_relation_action_credit_pilot_aggregate/`
- `runs/m12_relation_action_credit_pilot_diagnostics/`
- `docs/04_experiments/m12_relation_action_credit_report.md`

| 组别 | Default | Mission shift | True unseen | Critical / mediator | Tiebreak | Failure rows | 判定 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `graph_hmarl_dynamic_m8_frozen_control` | -178.125 | -184.375 | -265.000 | 0 / 0 | 约 0.155 | 0 | fallback |
| `graph_hmarl_hetero_entity_relation` | -235.625 | -238.750 | -116.875 | 约 0.0017 / 0.0017 | 约 0.389 | 6 | No-Go |
| `graph_hmarl_hetero_entity_relation_action_credit` | -235.625 | -261.875 | -136.875 | 约 0.0045 / 0.0045 | 约 0.505 | 6 | No-Go |

解释：M12 不是接口失败。训练侧 `mean_pref_loss_value` 和 `mean_preference_penalty_mean` 均高于原 relation，证明 relation-derived action credit 已经生效；但它把问题从“危险动作是否被惩罚”转移成“惩罚后 intent/action 排序如何替代”的问题，最终反而提高 tiebreak 依赖，并在 seed702 上继续触发 mission-critical block 与 mediator intervention。因此 M12 对论文的价值是排除一条看似自然但不足以成熟化 hetero graph 的路线：当前 relation-aware hetero 的主问题更像 representation-to-intent/action ranking interaction，而不是单个 traffic edge message 或单个 BlockTrafficZone action 的局部风险。

## M7-Preflight-2 Preference Pilot 汇总

| 方法组合 | 场景 | Eval groups | Mean return | Intent entropy | Restore rate | Traffic rate | Invalid rate | Mission violation |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `hmarl_shared_none` | default / perturb | 3 / 3 | -770.0 / -770.0 | 0.0 / 0.0 | 0.0 / 0.0 | 1.0 / 1.0 | 0.0 | 0.0 |
| `hmarl_personalized_static` | default / perturb | 3 / 3 | -220.0 / -176.6667 | 1.3827 / 1.3776 | 0.0014 / 0.0 | 0.2599 / 0.2639 | 0.0 | 0.0476 / 0.0517 |
| `graph_hmarl_shared_static` | default / perturb | 3 / 3 | -168.3333 / -168.3333 | 0.5373 / 0.5224 | 0.0041 / 0.0041 | 0.1905 / 0.1946 | 0.0 | 0.0 |
| `graph_hmarl_personalized_static` | default / perturb | 3 / 3 | -310.0 / -310.0 | 1.6094 / 1.6094 | 0.1619 / 0.1619 | 0.2 / 0.2 | 0.0 | 0.0 |
| `graph_hmarl_personalized_history` | default / perturb | 3 / 3 | -85.0 / -85.0 | 1.4045 / 1.4045 | 0.0 / 0.0 | 0.2 / 0.2 | 0.0 | 0.0 |

解释：该表是 1 个 train seed、3 个 paired eval seed group 的 pilot 结果，只证明流程和早期趋势。最重要的工程信号是 personalized heads 能打破 `hmarl_shared_none` 的单一 `ControlTraffic` intent；最重要的研究信号是 history preference + rule mediator 有潜力提升 Graph-HMARL 稳定性，但仍需解决 mission-critical traffic control 的频繁干预。

## M7-Preflight-3 Scoring Pilot 汇总

| 方法组合 | Preference | 场景 | Eval groups | Mean return | Intent entropy | Restore rate | Traffic rate | Invalid rate | Mediator intervention | Mission critical block |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `graph_hmarl_personalized_history_current` | `history_legacy` | default / perturb | 3 / 3 | -75.0 / -75.0 | 1.4727 / 1.4803 | 0.0 / 0.0 | 0.3959 / 0.3946 | 0.0 | 0.0 | 0.0 |
| `graph_hmarl_personalized_history_scoring` | `history` + action mask guard | default / perturb | 3 / 3 | -98.3333 / -98.3333 | 1.3739 / 1.3739 | 0.0190 / 0.0190 | 0.3946 / 0.3946 | 0.0 | 0.0 | 0.0 |

解释：`history_scoring` 成功把关键区域误封和 mediator traffic 干预压到 0，但 return 没有优于 `history_current`。这表明本轮 MVP 加固解决的是可信度和安全性问题，不是性能提升问题。完整 M7 前还应继续诊断：关键 Block 被屏蔽后，策略是否转向 Restore 或低价值 AllowTrafficZone；是否需要 top-k candidate mediator 或 action preference loss，而不是只靠 hard mask。

## M7-Preflight-4 Action Selection Pilot 汇总

| 方法组合 | Preference | 场景 | Eval groups | Mean return | Guard block rate | Soft candidate rate | Soft selected rate | Allow-after-guard | Restore rate | Intent entropy | Critical block |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `graph_hmarl_personalized_history_current` | `history_legacy` | default / perturb | 3 / 3 | -75.0 / -75.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0 / 0.0 | 1.4727 / 1.4803 | 0.0 |
| `graph_hmarl_personalized_history_hard_guard` | `history` hard guard | default / perturb | 3 / 3 | -98.3333 / -98.3333 | 0.1211 / 0.1211 | 0.0 / 0.0 | 0.0 / 0.0 | 1.0 / 1.0 | 0.0190 / 0.0190 | 1.3739 / 1.3739 | 0.0 |
| `graph_hmarl_personalized_history_soft_penalty` | `history_soft` logit penalty | default / perturb | 3 / 3 | -98.3333 / -98.3333 | 0.0 / 0.0 | 0.1211 / 0.1211 | 0.0 / 0.0 | 0.0 / 0.0 | 0.0190 / 0.0190 | 1.3739 / 1.3739 | 0.0 |

解释：本轮重点不是证明最终性能，而是定位 action-selection 问题。hard guard 的 blocked action 全部是 `BlockTrafficZone`，但最终动作表现为 `AllowTrafficZone` 替代链，return 比 current 低约 23.3333。soft penalty 保留了动作可选性，评估时没有选择被 penalty 的动作，但训练出的策略与 hard guard 一样差，说明“简单扣 logit”还没有形成更好的候选动作选择机制。完整 M7 前应先实现 top-k candidate mediator：从策略 top-k 中选择低偏好代价、低业务扰动、低动作偏移成本的可解释替代动作。

## M7-Preflight-5 Top-k Mediator Pilot 汇总

| 方法组合 | Preference | Eval mediator | 场景 | Eval groups | Mean return | TopK replace | TopK fallback sleep | Intent entropy | Critical block | 结论 |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `graph_hmarl_personalized_history_current` | `history_legacy` | `rule` | default / perturb | 3 / 3 | -75.0 / -75.0 | 0.0 / 0.0 | 0.0 / 0.0 | 1.4765 / 1.4803 | 0.0 | 对照 |
| `graph_hmarl_personalized_history_hard_guard` | `history` hard guard | `rule` | default / perturb | 3 / 3 | -98.3333 / -98.3333 | 0.0 / 0.0 | 0.0 / 0.0 | 1.3739 / 1.3739 | 0.0 | 安全达标但 return 下降 |
| `graph_hmarl_personalized_history_topk_mediator` | `history_legacy` | `topk` | default / perturb | 3 / 3 | -75.0 / -75.0 | 0.0 / 0.0 | 0.0 / 0.0 | 1.4765 / 1.4803 | 0.0 | No-Go：没有实际介入 |

解释：top-k mediator 已接入评估期，并记录全有效动作候选 `candidate_top_actions`、intent mask 内 `raw_top_actions`、调整后 `adjusted_top_actions`、pre-mediator `selected_action` 和最终 `executed_action`。但本轮策略最终动作没有触发 top-k 替换，`mediator.jsonl` 未产生记录，`topk_selected_rank_mean` 为空。因此本轮只能说明实现链路可运行、指标可聚合、安全指标未破坏，不能说明 top-k mediator 已解决 hard/soft preference 的 return trade-off。下一步应优先做 action preference loss 或更早期的 preference-aware logit shaping，让策略在训练阶段减少高风险候选，而不是只在评估阶段等待 mediator 兜底。

## M7-Preflight-6 Action Preference Loss Pilot 汇总

| 方法组合 | Preference | Train mechanism | 场景 | Eval groups | Mean return | Pref loss | Penalty active | Intent entropy | Critical block | 结论 |
| --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `graph_hmarl_personalized_history_current` | `history_legacy` | 无额外 preference loss | default / perturb | 3 / 3 | -75.0 / -75.0 | 空 | 空 | 约 1.4727 / 1.4803 | 0.0 | 对照 |
| `graph_hmarl_personalized_history_hard_guard` | `history` hard guard | hard action mask | default / perturb | 3 / 3 | -98.3333 / -98.3333 | 空 | 空 | 约 1.3739 / 1.3739 | 0.0 | 安全达标但 return 下降 |
| `graph_hmarl_personalized_history_topk_mediator` | `history_legacy` | 评估期 top-k mediator | default / perturb | 3 / 3 | -75.0 / -75.0 | 空 | 空 | 约 1.4727 / 1.4803 | 0.0 | 与 current 相同，仍无有效替换证据 |
| `graph_hmarl_personalized_history_preference_loss` | `history_soft` | `pref_loss_coef=0.05` | default / perturb | 3 / 3 | -98.3333 / -98.3333 | 0.0 | 0.0 | 约 1.3739 / 1.3739 | 0.0 | No-Go：训练期 penalty 信号为空 |

解释：本轮正式 pilot 完成 4 个训练 run 和 24 个 paired evaluation run，所有 run_status 均为 `completed`，所有评估 invalid action rate 与 mission critical block rate 均为 0.0，paired gap 均为 0.0。但 action preference loss 没有产生可学习信号：训练日志显示 `loss_pref=0.0`、`weighted_loss_pref=0.0`、`preference_penalty_mean=0.0`、`preference_penalty_active_rate=0.0`。诊断后已补充训练 `metrics.csv` 与聚合字段，使后续 run 能直接在 train_runs 表中看到 preference loss、penalty 激活率和训练动作分布。当前结论是 No-Go：不进入 preference loss 系数敏感性，不进入完整 M7；下一步应先修复 `history_soft` 的 penalty 信号设计。

## M7-Preflight-7 Penalty Signal Repair Pilot 汇总

| 方法组合 | Preference | Train mechanism | Eval groups | Mean return | Train pref loss | Train penalty active | Intent entropy | Critical block | 结论 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `graph_hmarl_personalized_history_current` | `history_legacy` | 无额外 preference loss | 3 / 3 | -75.0 | 0.0 | 0.0 | 约 1.4765 | 0.0 | 对照，仍是当前短预算最好 return |
| `graph_hmarl_personalized_history_hard_guard` | `history` | hard action mask | 3 / 3 | -98.3333 | 0.0 | 0.0 | 约 1.3739 | 0.0 | 安全达标但 return 下降 |
| `graph_hmarl_personalized_history_topk_mediator` | `history_legacy` | eval-only top-k mediator | 3 / 3 | -75.0 | 0.0 | 0.0 | 约 1.4765 | 0.0 | 与 current 相同，仍无替换事件 |
| `graph_hmarl_personalized_history_preference_loss` | `history_soft` | 修复后的 `pref_loss_coef=0.05` | 3 / 3 | -98.3333 | 0.1813 | 0.00450 | 约 1.3701 | 0.0 | No-Go：训练信号非零但 return 未改善 |

解释：本轮 v2 的核心进展是把失败原因从“没有 penalty 信号”推进到“有信号但机制效果不足”。诊断训练 `m7_preference_penalty_signal_diagnostic_train_seed7902` 显示 `loss_pref=0.1938`、`weighted_loss_pref=0.00969`、`preference_penalty_active_rate=0.00661`，满足非零且不过宽的诊断门槛。正式 v2 pilot 中 preference-loss 训练动作分布由 current 的 `AllowTrafficZone=16/Sleep=214` 变为 `AllowTrafficZone=112/Sleep=116`，说明训练信号确实改变了策略分布；但 evaluation return 仍与 hard guard 相同，且低于 Go 线 -85.0。因此不能进入系数敏感性或完整 M7，下一步应考虑更显式的 preference-aware logit shaping 或 reward-side preference shaping，并继续保留 paired eval seed group 与安全门控。

## M7 Full Readiness Gate 汇总

| 前置关卡 | 配置/产物 | 关键结果 | 结论 |
| --- | --- | --- | --- |
| Action-selection v4 | `m7_action_preference_loss_pilot_v4` | `preference_loss` mean return -75.0，invalid/critical block 0.0，intent entropy 约 1.3701，`mean_pref_loss_value=0.3207`，`mean_preference_penalty_active_rate=0.0148` | Go |
| Preference loss 系数 | `m7_preference_loss_coef_pilot` | `0.01/0.05/0.1` 三组 mean return 均为 -75.0，安全指标均为 0.0，训练信号非零 | Go；完整 M7 默认 `0.05` |
| H-MARL / personalized heads | `m7_hmarl_head_readiness_pilot` | Graph personalized dynamic return -75.0、intent entropy 1.3701；Graph shared dynamic return -159.1667、intent entropy 0.6090 | Go；personalized heads 进入主线 |
| Graph/entity 表征 | `m7_graph_entity_readiness_pilot` | Dynamic/static/entity-lite Graph-HMARL return -75.0/-77.5/-77.5，安全指标均 0.0；paired gap 15 行正确生成 | Go；进入完整 M7 表征消融 |
| 完整 M7 配置 | `configs/m7_full_experiment_ready.json` | dry-run 360 条命令通过，使用 tag `m7_full_ready`，未执行真实完整 M7 | 已准备好 |

解释：本轮不是完整 M7，也不是最终论文结论；它解决的是“能否进入完整 M7”的前置阻塞。当前可以进入完整 M7 的依据是：action-selection 不再因 preference loss 导致 return 崩塌，系数在小规模 pilot 中稳定，personalized heads 有明确正向证据，Graph/entity 消融有可运行且安全达标的配置，完整 M7 配置已用新 tag dry-run 通过。完整 M7 仍需真实运行后才能讨论多 seed 统计趋势和论文级 claim。

## 完整 M7 v2 结果汇总

| 维度 | 关键结果 | 判定 |
| --- | --- | --- |
| 完整性 | `rows=360`，`train_rows=27`，`eval_rows=324`，`baseline_rows=9`，`gaps=243`，所有 run status 为 `completed` | 通过 |
| checkpoint | 所有训练 checkpoint 存在，evaluation `checkpoint_load_success_rate` 最小值为 1.0 | 通过 |
| baseline | random/rule/sleep mean return 分别为 -2677.6667、-559.8333、-637.3333 | 作为对照 |
| 默认场景 return | Graph-HMARL personalized entity_lite/static/dynamic 分别为 -444.4444、-498.2778、-486.4444，均优于 sleep/rule；history current 为 -571.0000，hard guard 为 -546.1667 | Graph preference-loss 主线有性能信号 |
| safety | default/unseen/host perturb 下 personalized graph preference-loss 组 critical block 为 0.0；`mission_preference_shift` 下 dynamic/entity_lite/static critical block 分别约 0.0709、0.0706、0.0672 | 不达 M8 Go |
| intent | personalized graph 平均 intent entropy 多数大于 1.2，但 train seed 703 在 dynamic/entity_lite/static 下低于 1.2；shared dynamic 平均 intent entropy 约 0.3292，明显 collapse | 不达 M8 Go |
| preference loss | preference-loss 训练信号非零，Graph-HMARL dynamic/static/entity_lite 的 train `mean_pref_loss_value` 约 0.3516/0.3520/0.3518 | 机制可观测 |
| graph gap | entity_lite graph 的 host perturb mean gap 约 0.1667，dynamic 为 38.5，static 为 -71.8333；`unseen_seed_eval` gap 为 0.0 | 需要谨慎解释 |

解释：完整 M7 v2 证明当前框架已经具备完整实验运行、checkpoint 复用、paired gap 聚合和多消融分析能力；Graph-HMARL preference-loss 系列在 default 场景下明显优于 flat MAPPO、flat H-MARL 和 sleep/rule baseline。但它没有达到进入 M8 的条件：`mission_preference_shift` 暴露出 preference-loss 主线在 train seed 702 上仍会触发 mission critical block，shared head 仍明显 intent collapse，且 train seed 703 的部分 personalized graph 组合 intent entropy 低于 1.2。当前结论应写为“完整 M7 No-Go，转入 targeted M7-Fix”，而不是进入 M8 或形成最终论文 claim。

## M7-Fix Targeted Pilot 汇总

| 组合 | Train seed | Default return / entropy | Mission shift return / critical | 对 v2 的变化 | 判定 |
| --- | ---: | ---: | ---: | --- | --- |
| `graph_hmarl_dynamic_shift_fix_intent002` | 702 | -513.1667 / 1.5776 | -537.3333 / 0.0 | critical block 从约 0.2127 降到 0.0，mission shift return 从 -563.1667 改善到 -537.3333 | Safety Go |
| `graph_hmarl_dynamic_shift_fix_intent002` | 703 | -467.5 / 1.0240 | -518.6667 / 0.0 | safety 保持 0.0，但 entropy 仍低于 1.2 | Intent No-Go |
| `graph_hmarl_entity_lite_shift_fix_intent002` | 702 | -519.1667 / 1.5025 | -601.3333 / 0.0 | critical block 从约 0.2118 降到 0.0，但 mission shift return 比 v2 -516.0 下降超过 10% | Return No-Go |
| `graph_hmarl_entity_lite_shift_fix_intent002` | 703 | -436.5 / 0.8739 | -545.1667 / 0.0 | safety 达标，但 entropy 更低，mission shift entropy 约 0.6966 | Intent No-Go |
| `graph_hmarl_static_shift_fix_intent002` | 702 | -537.1667 / 1.6092 | -438.6667 / 0.0 | critical block 从约 0.2016 降到 0.0，mission shift return 改善，但 default return 比 v2 static seed702 下降超过 10% | 部分 Go |
| `graph_hmarl_static_shift_fix_intent002` | 703 | -515.0 / 0.8870 | -591.0 / 0.0 | safety 达标，但 entropy 低于 1.2 | Intent No-Go |
| `graph_hmarl_dynamic_shift_fix_no_intent_bonus` | 702/703 | 与 dynamic intent002 基本一致 | 与 dynamic intent002 基本一致 | `intent_entropy_coef=0.02` 对当前训练预算下的 evaluation intent 分布没有可观察改善 | 诊断对照 |

解释：本轮 targeted pilot 完成 80 个 run，聚合生成 48 行 paired gap。`scenario_to_preference_mode()` 不再把所有 mission shift 统一映射到 static `shifted`，而是保留 `history_soft -> shifted_history_soft` 等 family 语义，因此 soft penalty 在偏好转移场景仍有效。结果显示 `mission_preference_shift` 的 critical block 已全部压到 0.0，且 mediator intervention 也为 0.0，说明 safety 不是靠高频事后兜底获得。失败点转移为 intent 稳定性：seed 703 的 evaluation intent entropy 仍低于 1.2，且 `0.02` bonus 与 no-bonus 对照几乎相同。因此当前不能进入完整 M7 v3；下一步应只围绕 intent 稳定性做小规模修复。

## Seed 703 Intent Stability Repair 汇总

| 阶段 | 配置/产物 | 关键结果 | 判定 |
| --- | --- | --- | --- |
| 诊断评估 | `m7_intent_stability_seed703_diagnostic` | dynamic seed 703 checkpoint 在 default/host/shift 三个场景下 `mean_intent_prob_entropy` 均约 1.7724，`mean_eval_intent_top1_margin` 约 0.16，但 argmax `intent_entropy` 约 1.01-1.03，`agent_intent_collapse_count` 约 3.1-3.4 | 定位为低 margin argmax 固定 |
| Entropy probe | `m7_intent_stability_seed703_entropy_probe` | `intent_entropy_coef=0.05/0.10` 两组所有 run completed，invalid/critical block 均为 0.0，但三场景 `intent_entropy` 仍约 1.0074-1.0295，return 未改善 | No-Go |
| 低温 balance/margin | `m7_intent_stability_seed703_balance_pilot` | 训练期 `intent_balance_loss` 与 `intent_margin_loss` 非零，但 evaluation 指标与 entropy005 基本一致：default/host/shift 的 `intent_entropy` 仍约 1.0240/1.0295/1.0074 | No-Go |
| Confirm | `m7_intent_stability_confirm.json` | 未运行 | 因 pilot No-Go 暂停 |

解释：本轮修复把 seed 703 问题从“intent entropy 低”进一步拆开：训练/评估的 soft intent probability 并没有变成高置信度单点分布，反而接近均匀；真正导致门控失败的是 deterministic argmax 在低 margin 下对每个 agent 形成稳定 top-1 选择。单纯加大 entropy bonus 或加入弱 balance/margin 正则没有改变 argmax 行为，因此不能进入 confirm，也不能创建完整 M7 v3。下一步需要结构性 intent 机制，例如 mission-phase-aware intent prior、per-agent responsibility prior、action-type responsibility regularizer，或可解释的低 margin deterministic tie-break，而不是继续扩大实验规模。

## Seed 703 Deterministic Tie-break Confirm 汇总

| 阶段 | 配置/产物 | 关键结果 | 判定 |
| --- | --- | --- | --- |
| aggressive action-aware 诊断 | `m7_intent_tiebreak_diagnostic` | `action_responsibility` + margin 0.45 将 entropy 提高到约 1.35-1.36，但 default/host/shift return 崩塌到约 -1269.5/-1288.0/-1301.5 | No-Go |
| 保守 responsibility 诊断 | `m7_intent_tiebreak_safe007_diagnostic` | `responsibility` + margin 0.07 在 seed 703 单点诊断中保持 safety 0.0，三场景 return 为 -502.0/-502.0/-414.0，entropy 为 1.3469/1.3494/1.3354 | 进入 pilot |
| Seed703 pilot | `m7_intent_stability_seed703_tiebreak_pilot` | 10 runs 全部 completed；seed 703 三个场景 mean intent entropy 均高于 1.33；invalid action、mission critical block、mediator intervention 均为 0.0 | Go |
| Seed702/703 confirm | `m7_intent_stability_tiebreak_confirm` | 20 runs 全部 completed；`rows=20`、`eval_rows=18`、`gaps=12`；seed 703 default/host/shift return 为 -472.0/-472.0/-411.5，entropy 为 1.3435/1.3461/1.3326；seed 702 return 为 -436.3333/-450.1667/-425.3333，entropy 约 1.6094 | Confirm Go |
| 完整 M7 v3 配置 | `configs/m7_full_experiment_ready_v3.json` | dry-run 展开 360 条命令；personalized preference-loss 主线使用 `intent_selection_mode=responsibility` 与 `intent_tiebreak_margin=0.07`，shared/current/hard 对照保留 argmax 口径；后续已完成真实 `m7_full_ready_v3` 运行 | 已进入完整 M7 v3，正式结果见下节 |

解释：本轮修复没有采用 stochastic evaluation，也没有通过随机采样“刷高” entropy；它只在 top-1 与候选 intent logit margin 足够小时，按 agent responsibility 做确定性 tie-break。这个机制对应前一轮诊断发现的低 margin argmax 固定问题，因此比继续加 entropy/balance 系数更贴合失败原因。结论边界是：完整 M7 v3 的进入门槛已满足，但 per-agent intent top1 share 仍显示多数 agent 内部行为较固定，完整 M7 v3 报告中应把 intent 分工解释限定为“跨 agent responsibility 分工更清晰”，不能写成“每个 agent 在所有 phase 内都有丰富 intent 切换”。

## 完整 M7 v3 结果汇总

| 维度 | 关键结果 | 判定 |
| --- | --- | --- |
| 完整性 | `rows=360`，`train_rows=27`，`eval_rows=324`，`baseline_rows=9`，`gaps=243`，正式 run status 全部 completed | 通过 |
| checkpoint | evaluation checkpoint load success 最小值为 1.0 | 通过 |
| 主线 safety | Graph-HMARL personalized dynamic 主线 36 个 eval row 的 invalid action rate、mission critical block rate、mediator intervention rate 均为 0.0 | 通过 |
| seed 703 intent | dynamic 主线 seed 703 在 default/unseen/host/shift 的 intent entropy 为 1.3435/1.3435/1.3461/1.3326 | 通过 |
| tie-break 依赖 | dynamic 主线 `mean_intent_tiebreak_rate` 最大值 0.3246、均值 0.1847，低于 0.35 门槛 | 通过 |
| return 稳定 | dynamic 主线所有 seed/scenario 相对 frozen baseline 均通过 10% 不崩塌门槛 | 通过 |
| 方法均值 | graph entity_lite/static/dynamic 的 mean return 为 -421.681/-451.375/-459.361；rule/sleep/random baseline 为 -559.833/-637.333/-2677.667 | Graph personalized 组整体优于规则和休眠基线 |
| shared head 对照 | shared dynamic mean return -555.944、intent entropy 0.3299、critical block 0.0611 | 继续支持 shared-head collapse 对照 |
| graph 消融 | entity_lite return 最好，但 seed 703 entropy 低于 1.2；dynamic return 略低但所有主线门控达标 | dynamic 保留为稳健主线，entity_lite 作为高 return 结构消融 |

解释：完整 M7 v3 达到了此前设定的工程、safety、intent、return 和 evidence 门控，因此可以进入 M8 的计划和证据整理阶段。需要谨慎的是，v3 的最强 return 信号来自 graph entity-lite，而最稳健门控来自 dynamic graph；这不是“dynamic graph 全面优于 entity-lite”的证据。更合理的结论是：Graph-HMARL personalized preference-loss 系列整体优于 flat/shared/baseline，对任务偏好转移和 seed 703 intent 稳定性的主要阻塞已修复；下一阶段应围绕 dynamic/entity_lite trade-off、tie-break 依赖、shared-head collapse 和 graph/entity 结构归纳偏置设计 M8。

## 失败案例

- 当前没有进程级阻塞失败；非阻塞警告包括 Gym 停止维护提示和 Matplotlib 默认 cache 目录不可写提示。M7-Preflight-3 的第一次 scoring 试跑未达到 mission critical block 降低目标，已通过增强版 `history` action-selection guard 修复并重跑，最终 run status 均为 completed。M7-Preflight-6 的失败属于算法机制 No-Go：preference loss 入口可运行，但 penalty 信号为空。M7-Preflight-7 v2 已修复 penalty 信号但 return 仍未改善；随后 v4 通过 policy_weight、soft authority 边界与 Restore soft penalty 修复，使 action-selection gate 达到 Go。完整 M7 v2 的失败不是工程失败，而是算法门控 No-Go：mission preference shift 下 critical block 仍出现，shared head collapse 明显，部分 personalized graph seed 的 intent entropy 低于阈值。M7-Fix targeted pilot 已修复 mission shift critical block，但没有修复 seed 703 intent entropy；seed 703 entropy/balance/margin 专项证明小修不足以改变低 margin argmax 固定。后续 deterministic responsibility tie-break confirm 和完整 M7 v3 均已通过，因此当前失败边界转为：aggressive action-aware tie-break 会导致 return 崩塌；entity-lite return 最好但 seed 703 entropy 未达 1.2；dynamic graph 是当前稳健主线但不是最高 return 结构。M8 需要围绕这些边界设计，而不是简单扩大规模。

## M8 Targeted 结果汇总

本节汇总三组 M8 targeted 小矩阵的聚合结果（目的是验证协议语义与关键边界，不是论文级统计充分性结论）。对应聚合产物位于：

- `runs/m8_targeted_graph_tradeoff_aggregate/`
- `runs/m8_tiebreak_sensitivity_aggregate/`
- `runs/m8_shared_head_collapse_aggregate/`

### m8_targeted_graph_tradeoff：graph-mode trade-off + true unseen

- 运行规模：`rows=126`、`train_rows=9`、`eval_rows=108`、`baseline_rows=9`、`gaps=81`
- 协议语义：`scenario_eval_seed_offsets={"unseen_seed_eval": 100}` 已验证生效（同一 logical eval group 的 unseen 使用不同 actual seed，例如 `1701 -> 1801`）
- 安全性：三种 `graph_mode` 在四个场景的 invalid/critical/mediator 均为 0.0

| graph_mode | n(eval) | mean return ± std | mean intent entropy ± std | mean tiebreak rate |
| --- | ---: | ---: | ---: | ---: |
| `entity_lite` | 36 | -422.361 ± 37.646 | 1.445 ± 0.221 | 0.198 |
| `static` | 36 | -428.903 ± 53.844 | 1.476 ± 0.127 | 0.156 |
| `dynamic` | 36 | -450.556 ± 38.114 | 1.462 ± 0.113 | 0.185 |

解释：entity-lite 仍是最高 return 的 graph-mode，但其 seed 703 intent 弱点在 true unseen 下也会复现（`unseen_seed_eval` 下 `mean_intent_entropy≈1.139`）；dynamic 依然是稳健主线；static 在 unseen 场景 return 更高但 default 不占优。

### m8_tiebreak_sensitivity：tie-break margin sweep（seed 703）

- 运行规模：`rows=52`、`train_rows=4`、`eval_rows=48`、`gaps=36`

| intent selection | n(eval) | mean return ± std | mean intent entropy ± std | mean tiebreak rate |
| --- | ---: | ---: | ---: | ---: |
| `argmax` | 12 | -517.708 ± 42.360 | 1.025 ± 0.012 | 0.000 |
| `responsibility + margin=0.03` | 12 | -436.542 ± 42.024 | 1.312 ± 0.003 | 0.195 |
| `responsibility + margin=0.07` | 12 | -437.292 ± 41.144 | 1.345 ± 0.010 | 0.201 |
| `responsibility + margin=0.12` | 12 | -437.292 ± 41.144 | 1.334 ± 0.040 | 0.201 |

解释：关闭 tie-break（argmax）会稳定触发 seed703 intent entropy 门控失败；`margin=0.07` 是当前最稳健的修复点，且 tiebreak rate 在 ~0.2 的量级，可接受为 evaluation-time 的机制修复。

### m8_shared_head_collapse：shared vs personalized 复核

- 运行规模：`rows=60`、`train_rows=6`、`eval_rows=54`、`gaps=36`

| head_mode | n(eval) | mean return ± std | mean intent entropy ± std | mean critical block (max) |
| --- | ---: | ---: | ---: | ---: |
| `personalized` | 27 | -444.481 ± 39.332 | 1.464 ± 0.113 | 0.000 (0.000) |
| `shared` | 27 | -552.593 ± 64.213 | 0.330 ± 0.238 | 0.061 (0.184) |

解释：shared head collapse 在 true unseen 协议下仍稳定复现，并伴随 critical block 与 mediator intervention 抬升；因此 shared 继续仅作为负面对照，不进入主线候选。

### M8 统计/失败案例输出

聚合器已补充 M8 main 所需的统计与失败案例输出，并已对三组 M8 targeted 重新聚合：

| Tag | statistics rows | failure rows | 失败边界读法 |
| --- | ---: | ---: | --- |
| `m8_targeted_graph_tradeoff` | 15 | 12 | failure cases 全部来自 entity_lite train seed 703 的 `intent_collapse`，与此前 seed703 边界一致 |
| `m8_tiebreak_sensitivity` | 16 | 12 | failure cases 对应关闭 tie-break 的 argmax 组 seed703 intent collapse |
| `m8_shared_head_collapse` | 6 | 27 | failure cases 对应 shared dynamic 的 intent collapse / critical block / mediator intervention |

这些 failure cases 不改变 targeted Go 结论，而是把 M8 main 需要保留的失败边界转成可直接进入论文失败案例表的格式。

## M8 GAT Qualification 结果汇总

`m8_gat_qualification` 已完成并聚合，目的不是论文级证明 GAT 永久无用，而是判断它是否有资格进入 M8 main 主表。

- 运行规模：`rows=36`、`train_rows=4`、`eval_rows=32`、`gaps=24`
- 统计输出：`statistics_rows=8`、`failure_rows=16`
- 结论：GAT No-Go，不进入 M8 main 主表；保留为附录/失败案例候选

| graph_encoder | 场景 | n | mean return ± std | mean intent entropy | critical / mediator | mean tiebreak |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `simple` | default | 4 | -447.500 ± 44.514 | 1.558 | 0.000 / 0.000 | 0.141 |
| `simple` | unseen | 4 | -435.125 ± 62.782 | 1.558 | 0.000 / 0.000 | 0.140 |
| `gat` | default | 4 | -528.750 ± 26.409 | 1.122 | 0.009 / 0.009 | 0.291 |
| `gat` | unseen | 4 | -588.250 ± 50.187 | 1.124 | 0.009 / 0.009 | 0.281 |

解释：GAT 在当前 subnet-level CAGE4 图与训练预算下没有带来拓扑归纳偏置收益，反而触发了三类问题：return 明显低于 simple，平均 intent entropy 低于 1.2，且出现 mission critical block / mediator intervention。seed 701 的 GAT 组 tiebreak rate 超过 0.35，seed 702 的 GAT 组出现 intent collapse。因此 M8 main final 删除 GAT 主表项，使用 `configs/m8_main_final.json` 作为正式入口。

## M8 Main Final Reduced 结果汇总

`m8_main_final_reduced` 是在正式 M8 main final 全量矩阵过大时追加的简化筛选实验。它不替代最终论文统计规模，但用于先判断哪些模块值得继续扩大，避免直接运行 855 条命令。

- 配置：`configs/m8_main_final_reduced.json`
- 运行规模：`rows=62`、`train_rows=8`、`eval_rows=48`、`baseline_rows=6`、`gaps=32`
- 统计输出：`statistics_rows=15`、`failure_rows=24`
- 状态：62 个 run_status 全部 `completed`，无 batch failure 文件

| 方法/消融 | 场景 | n | mean return ± std | critical / mediator | intent entropy | 判定 |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Graph-HMARL dynamic personalized | default | 4 | -195.750 ± 24.824 | 0.000 / 0.000 | 1.534 | 保留主线 |
| Graph-HMARL dynamic personalized | mission shift | 4 | -188.250 ± 15.370 | 0.000 / 0.000 | 1.550 | 保留主线 |
| Graph-HMARL dynamic personalized | true unseen | 4 | -212.250 ± 137.061 | 0.000 / 0.000 | 1.534 | 保留，但需扩大 seed 验证方差 |
| entity-lite H-MARL personalized | default | 4 | -226.250 ± 24.473 | 0.056 / 0.056 | 1.101 | 作为 trade-off 消融 |
| entity-lite H-MARL personalized | mission shift | 4 | -215.000 ± 18.239 | 0.056 / 0.056 | 1.103 | 作为 trade-off 消融 |
| entity-lite H-MARL personalized | true unseen | 4 | -345.500 ± 61.370 | 0.057 / 0.057 | 1.102 | 不升主线 |
| flat H-MARL shared | default | 4 | -645.750 ± 232.130 | 0.000 / 0.000 | 0.667 | 弱对照 |
| flat MAPPO | default | 4 | -662.250 ± 510.315 | 0.000 / 0.000 | 0.000 | 弱基线 |

整体 evaluation 均值显示：Graph-HMARL dynamic personalized 为 -198.750，entity-lite personalized 为 -262.250，flat MAPPO 为 -644.000，flat H-MARL shared 为 -688.083。Graph-HMARL dynamic 在 reduced 矩阵中同时获得最高 return 和最干净的 safety 指标，因此成为 compact core 的优先主线。需要谨慎的是，dynamic 的 true unseen 方差较大，train seed 701 均值 -152.333、train seed 702 均值 -245.167，说明还不能把 reduced 结果写成最终统计结论。

failure cases 的读法也比较清楚：24 行 diagnostic failure cases 中，entity-lite 12 行同时触发 `mission_critical_block`、`mediator_intervention` 和 `intent_collapse`；flat H-MARL shared 12 行触发 `intent_collapse`；Graph-HMARL dynamic 没有进入 failure cases。因此 reduced 后没有直接恢复全量 855 条，而是进入 M8 main v2 compact core：扩大 Graph-HMARL dynamic personalized 的 seed/eval group，保留 entity-lite 与 flat/shared 必要对照，并用统计表确认 dynamic 的 true unseen 方差是否可接受。

## M8 Main v2 Compact Core 结果汇总

`m8_main_v2_compact_core` 是对 reduced first-pass 的少轮核心确认。初版 `m8_main_v2_compact_confirm` dry-run 为 189 条命令，但真实运行中 `graph_hmarl_shared_dynamic_history_pref_loss` 单条 graph evaluation 约 8-9 分钟且高 CPU，已判定为过重诊断运行并中止。正式少轮版本删除该高成本 shared dynamic 图对照，保留既能回答论文主问题、又能控制运行成本的五组学习模块和三组规则基线。

- 配置：`configs/m8_main_v2_compact_core.json`
- 运行规模：`rows=159`、`train_rows=15`、`eval_rows=135`、`baseline_rows=9`、`gaps=90`
- 统计输出：`statistics_rows=18`、`failure_rows=63`
- 状态：159 个 run_status 全部 `completed`，无 batch failure 文件

| 方法/消融 | default | mission shift | true unseen | overall eval mean | safety | intent / tiebreak | 判定 |
| --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| Graph-HMARL dynamic personalized | -190.667 | -184.111 | -188.333 | -187.704 | critical/mediator 0.0 | entropy 1.513；tiebreak 0.207 | 当前主线 |
| Graph-HMARL entity-lite personalized | -164.111 | -184.556 | -234.667 | -194.444 | critical/mediator 约 0.0001 | entropy 1.463；tiebreak 0.219 | 强 return/trade-off 消融 |
| entity-lite H-MARL personalized | -222.667 | -212.444 | -333.444 | -256.185 | critical/mediator 约 0.037 | entropy 1.059；tiebreak 0.219 | 不升主线 |
| flat H-MARL shared | -504.222 | -504.222 | -635.333 | -547.926 | critical/mediator 0.0 | entropy 0.445；collapse 复现 | 负面对照 |
| flat MAPPO | -623.556 | -623.556 | -667.444 | -638.185 | critical/mediator 0.0 | 无 intent | 弱基线 |
| sleep baseline | - | - | - | -210.417 | critical/mediator 0.0 | 无 intent | 短预算强基线 |
| rule baseline | - | - | - | -273.958 | critical/mediator 0.0 | 无 intent | 可解释规则基线 |
| random baseline | - | - | - | -1345.833 | critical/mediator 0.0 | 无 intent | 下界 |

核心结论：Graph-HMARL dynamic personalized 是三场景均衡性最好的学习候选，并且没有进入 `failure_cases.csv`；Graph-HMARL entity-lite 在 default 上最高，但 true unseen 降幅较大，不能直接替代 dynamic 主线。entity-lite H-MARL、flat H-MARL shared 和 flat MAPPO 已经足够弱，后续不应扩大为密集主表，只保留必要对照。

泛化 gap 也支持这个判断：dynamic 的 mean unseen gap 为 -2.333（几乎不退化，且部分 seed unseen 更好），mission shift gap 为 -6.556；Graph-HMARL entity-lite 的 unseen gap 为 70.556，entity-lite H-MARL 为 110.778，flat H-MARL 为 131.111。也就是说，entity-lite 图模型的单场景 return 很亮，但 true unseen 稳定性不如 dynamic。

失败案例读法：`failure_cases.csv` 中 entity-lite H-MARL 有 27 行 intent collapse、18 行 mediator intervention 和 18 行 mission critical block；flat H-MARL shared 有 27 行 intent collapse；Graph-HMARL entity-lite 有 9 行 tiebreak overuse、6 行 intent collapse、5 行 mediator/critical；Graph-HMARL dynamic 没有 failure row。后续论文应把 Graph-HMARL entity-lite 写成“高 return 但泛化/机制边界更窄的消融”，把 dynamic 写成“当前稳健主线”。

与 baseline 的关系需要谨慎表述：sleep baseline mean return 为 -210.417，短预算下接近甚至好过部分学习方法；Graph-HMARL dynamic overall -187.704 优于 sleep，但差距不是压倒性。论文不能写成“学习方法完全碾压休眠策略”，应强调 dynamic 同时具备 mission shift/true unseen 稳定性、可解释 intent 分工和 safety clean 指标。

## M8 Paper Table Confirm 结果汇总

`m8_paper_table_confirm` 是在 compact core 后追加的论文主表候选确认小实验。它不再扩大 flat/shared/GAT/random，而只保留最终候选和强基线，用更少命令验证主表排序是否稳定。

- 配置：`configs/m8_paper_table_confirm.json`
- 运行规模：`rows=48`、`train_rows=6`、`eval_rows=36`、`baseline_rows=6`、`gaps=24`
- 统计输出：`statistics_rows=8`、`failure_rows=6`
- 状态：48 个 run_status 全部 `completed`，无 batch failure 文件

| 方法/消融 | default | mission shift | true unseen | overall eval mean | safety | intent / tiebreak | 判定 |
| --- | ---: | ---: | ---: | ---: | --- | --- | --- |
| Graph-HMARL dynamic personalized | -142.167 | -152.333 | -167.000 | -153.833 | critical/mediator 0.0 | entropy 1.513；tiebreak 0.207 | 论文主线候选 |
| Graph-HMARL entity-lite personalized | -147.333 | -148.500 | -208.000 | -167.944 | critical/mediator 约 0.0003 | entropy 1.468；tiebreak 0.216 | 强消融，不升主线 |
| sleep baseline | - | - | - | -210.417 | critical/mediator 0.0 | 无 intent | 短预算强基线 |
| rule baseline | - | - | - | -273.958 | critical/mediator 0.0 | 无 intent | 可解释规则基线 |

泛化 gap 的均值进一步支持主线选择：dynamic 的 mission shift mean gap 为 10.167，unseen mean gap 为 24.833；Graph-HMARL entity-lite 的 mission shift mean gap 为 1.167，但 unseen mean gap 为 60.667。也就是说，entity-lite 在 default/mission shift 下接近 dynamic，甚至 mission shift 略稳，但 true unseen 上退化更明显。

failure cases 集中在 Graph-HMARL entity-lite：6 行 failure row，failure type 计数为 `mission_critical_block=6`、`mediator_intervention=6`、`tiebreak_overuse=6`、`intent_collapse=2`。Graph-HMARL dynamic 没有进入 failure cases。论文主表可以把 dynamic 作为最终算法行，把 entity-lite 写成“轻量图结构、高回报接近，但 unseen/failure 边界较窄”的消融行。

最终读法：`m8_paper_table_confirm` 没有推翻 compact core，而是进一步收紧结论。当前不需要恢复 855 条 full final；下一步应把 compact core 与 paper table confirm 合并为论文表格候选，整理主表、泛化 gap 表、failure-case 表和模块删减表。

## M9 Learnable Responsibility Router Quick Pilot

本节记录创新提升阶段的第一轮 quick smoke。M8 主表候选已经冻结，M9 的目的不是覆盖 M8 结论，而是在封存结果之上尝试把当前 deterministic responsibility tie-break 从 evaluation-time heuristic 升级为可学习、可解释、可消融的责任路由机制。

- 配置：`configs/m9_lrr_seed703_pilot.json`
- 运行规模：quick limit 只执行 3 个训练 run 和 3 个 `default_eval` evaluation run；完整配置 dry-run 为 17 条命令
- 聚合输出：`runs/m9_lrr_seed703_pilot_quick_aggregate/`
- 状态：quick smoke completed；不是正式 LRR 结论

| 方法/消融 | router mode | selection | eval 场景 | mean return | intent entropy | collapse count | safety |
| --- | --- | --- | --- | ---: | ---: | ---: | --- |
| `graph_hmarl_dynamic_argmax` | `none` | `argmax` | quick default | 0.0 | 1.3322 | 5 | critical/mediator 0.0 |
| `graph_hmarl_dynamic_fixed_tiebreak007` | `none` | fixed responsibility | quick default | 0.0 | 1.3322 | 5 | critical/mediator 0.0 |
| `graph_hmarl_dynamic_lrr_alpha05` | `learned` | `argmax` over base + router prior | quick default | 0.0 | 1.4446 | 4 | critical/mediator 0.0 |

解释：quick run 太短，return 全为 0.0，fixed tie-break 也因为低步数下未触发低 margin 候选而表现得和 argmax 相同。因此这里不能宣称 LRR 已经优于 tie-break。真正有价值的信号是工程闭环成立：LRR 训练、checkpoint 保存、evaluation 从 checkpoint 恢复 router 配置、聚合输出 `responsibility_router_mode/alpha` 均已接通；同时 quick 结果没有出现 safety 或加载失败。

下一步判定口径：

| Gate | Go 条件 | No-Go/诊断条件 |
| --- | --- | --- |
| LRR pilot | seed703 四场景下 intent entropy 不低于 fixed tie-break，critical/mediator 保持 0.0，return 不明显劣化，collapse count 下降或 router prior 可解释 | entropy 不升或 return/safety 劣化；先扫 `alpha=0.25/0.5/1.0` 或改为辅助 loss；仍无效则停止 LRR，转向 heterogeneous graph |
| LRR confirm | 在额外 train/eval seed 上复现 pilot 趋势，tiebreak rate 可降或无需 fixed tie-break | 只能在 seed703 生效或依赖过强超参数；保留为附录尝试，不纳入主贡献 |
| M9 合并 | LRR 通过后再叠加 Heterogeneous Cyber Entity Graph；若 LRR No-Go，则 hetero graph 直接基于 M8 dynamic 主线实现 | 两个大模块同时改动导致 attribution 不清；必须分阶段消融 |

## M9 LRR 正式 Pilot 与 Prior 诊断

LRR 的目标是把 deterministic responsibility tie-break 从 evaluation-time heuristic 升级为可学习的 agent-intent prior。完整 seed703 pilot 与 prior 诊断已经完成，结论是不进入 confirm。

| 实验 | 运行规模 | 对照 | overall return | intent entropy | safety | 判定 |
| --- | --- | --- | ---: | ---: | --- | --- |
| `m9_lrr_seed703_pilot` | `rows=17`、`eval_rows=12`、`failure_rows=0` | argmax | -151.000 | 1.312 | critical/mediator 0.0 | 强对照 |
| `m9_lrr_seed703_pilot` | 同上 | fixed tie-break 0.07 | -154.250 | 1.312 | critical/mediator 0.0 | M8 修复对照 |
| `m9_lrr_seed703_pilot` | 同上 | LRR alpha0.5 | -157.500 | 1.302 | critical/mediator 0.0 | No-Go |
| `m9_lrr_prior_diagnostic` | `rows=10`、`eval_rows=8`、`failure_rows=0` | LRR alpha0.25 + prior0.02 | -187.500 | 1.322 | critical/mediator 0.0 | No-Go |
| `m9_lrr_prior_diagnostic` | 同上 | LRR alpha0.5 + prior0.02 | -157.500 | 1.302 | critical/mediator 0.0 | No-Go |

解释：LRR 的接口是成熟的，训练、checkpoint、评估恢复、聚合和测试都通过；失败点在算法效果。alpha0.5 没有超过 fixed tie-break，mission shift 从 fixed 的 -195 进一步降到 -218。加入 weak responsibility prior 后，alpha0.25 虽然把 entropy 提到 1.322，但 return 掉到 -187.5；alpha0.5 与无 prior 基本一致。当前证据不足以把 LRR 写成主创新，只能作为“尝试将 heuristic 学习化但未稳定收益”的透明附录。

## M9 Heterogeneous Cyber Entity Graph

`graph_mode=hetero_entity` 是 M9 的第二条创新路线：把 host、subnet、blue agent 和 mission phase 显式建成异构节点，并用 typed edge feature 表示 host-subnet、subnet traffic、agent-subnet 和 mission-subnet 关系。第一版仍复用现有 simple graph encoder，所以它是兼容现有训练链路的“异构实体图原型”，不是完整 HGT/R-GCN。

### Prototype

| 方法 | default | mission shift | true unseen | overall | safety | 判定 |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| Dynamic control | -165 | -195 | -92 | -150.667 | critical/mediator 0.0 | 对照 |
| `hetero_entity` | -110 | -193 | -94 | -132.333 | critical/mediator 0.0 | 单 seed Go-to-confirm |

解释：prototype 在 seed703/default 上明显改善，并且没有引入安全失败；但它也更依赖 tie-break（约 0.136），且只覆盖单 train seed 和单 eval group，因此不能直接写成论文主贡献。

### Confirm

| 方法 | default | host perturb | mission shift | true unseen | overall | intent entropy | failure rows | 判定 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Dynamic control | -167.750 | -164.000 | -199.750 | -222.000 | -188.375 | 1.523 | 0 | M8 fallback 主线 |
| `hetero_entity` | -162.750 | -162.750 | -207.250 | -233.250 | -191.500 | 1.323 | 0 | 结构候选；暂不进主线 |

解释：confirm 使用 train seeds 702/703、eval groups 1701/1702 和四个场景，共 36 runs。结果保留了 prototype 的一部分优点：default 与 host perturb 均略好，且 failure rows 为 0；但 mission shift 和 true unseen 均略差，overall return 也低于 dynamic control。更重要的是，hetero 的 intent entropy 约 1.323，明显低于 dynamic 的 1.523；seed702 下出现更固定的 traffic-control 行为（日志中 traffic-control rate 约 0.4），说明当前异构节点/边编码可能放大了某些责任模式，而不是稳定提升泛化。

当前判定：`hetero_entity` 不是失败到应删除的模块，因为它安全干净、结构解释性强、seed703 有明显收益；但它也还没有成熟到替代 M8 dynamic 主线。后续 seed702 失败诊断、typed node/edge ablation、agent/mission edge 消融和 action distribution 分析已经完成，结论见下节。

### Seed702 退化诊断与 typed-edge 复核

围绕 confirm 中的 seed702 traffic-control 固定行为，M9 继续做了三个小矩阵：`m9_hetero_graph_ablation`、`m9_hetero_relation_pilot` 和 `m9_hetero_final_gate`。这三组实验的目的不是扩大主表，而是判断 hetero graph 到底是“可修复的结构创新”，还是“当前证据不足的候选模块”。

| 实验 | 运行规模 | 关键对照 | 主要结果 | 判定 |
| --- | --- | --- | --- | --- |
| `m9_hetero_graph_ablation` | `rows=50`、`eval_rows=40`、`failure_rows=0` | dynamic、host-subnet only、host-subnet+agent、host-subnet+mission、full hetero | dynamic overall -171.406；host-subnet only -245.156；agent/mission/full hetero 均约 -180.000 | host-subnet only No-Go；agent/mission edge 没有修复 seed702 |
| `m9_hetero_relation_pilot` | `rows=32`、`eval_rows=24`、`failure_rows=11` | dynamic、hetero simple、hetero relation | relation true unseen -111.250，显著好于 simple -196.250；但 default/mission 为 -225.625/-221.250，且有 tiebreak overuse 与少量 safety failure | 有诊断价值，不进主线 |
| `m9_hetero_final_gate` | `rows=24`、`eval_rows=18`、`failure_rows=6` | dynamic、hetero simple、hetero relation，新 eval group 1702 | dynamic/simple/relation overall 分别为 -196.250/-197.708/-192.500；relation true unseen 最好 -122.500，但 default/mission 为 -226.250/-228.750，6 行 failure 全部来自 relation | relation 不进主表；hetero 作为附录诊断 |

进一步看 action-selection 诊断，`hetero_entity` simple 的 seed702 退化不是随机噪声，而是稳定的意图/动作固定：default、mission、unseen 的 `agent_intent_collapse_count=5.0`，selected traffic-control rate 约 0.4，tiebreak rate 为 0。relation-aware encoder 把 seed702 的 collapse count 降到约 1.0-2.0，把 selected traffic-control rate 降到约 0.065-0.069，但代价是 tiebreak rate 升到约 0.35-0.41，并在 seed702 触发 mission-critical block / mediator intervention。

最终读法：hetero graph 的“结构解释性”是真的，typed-edge relation 也确实能改变 seed702 的固定 traffic-control 行为；但当前改造没有形成稳定的安全收益。论文中不能把它写成成熟主算法。更稳妥的写法是：当前主线仍为 M8 dynamic personalized；hetero graph 和 relation-aware encoder 作为透明探索，说明进一步走向 full heterogeneous cyber entity graph 需要更稳的 typed-relation credit assignment 和安全约束。

## M11 Hetero Relation-safe Pilot

M11 在 M10 Router v2 No-Go 之后，测试了一个更窄的 hetero 稳定化假设：如果 relation-aware encoder 的问题主要来自 mission-critical traffic relation message 过强，那么在 encoder 内部对这些 edge message 做 conservative damping，应当降低 safety failure 或 tiebreak overuse。

配置与产物：

- 配置：`configs/m11_hetero_relation_safe_pilot.json`
- 聚合：`runs/m11_hetero_relation_safe_pilot_aggregate/`
- 诊断：`runs/m11_hetero_relation_safe_pilot_diagnostics/`
- 规模：`rows=24`、`train_rows=6`、`eval_rows=18`、`statistics_rows=9`、`failure_rows=12`

| 方法 | Default | Mission shift | True unseen | Critical / mediator | Mean tiebreak | 结论 |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| dynamic control | -178.125 | -184.375 | -265.000 | 0 / 0 | 约 0.155 | 安全 fallback，true unseen 弱 |
| hetero relation | -235.625 | -238.750 | -116.875 | 约 0.0017 / 0.0017 | 约 0.389 | true unseen 强，但 safety/tiebreak 失败 |
| hetero relation_safe | -235.625 | -238.750 | -116.875 | 约 0.0017 / 0.0017 | 约 0.389 | 与 relation 等价，No-Go |

解释：`relation_safe` 没有改变最终 action-selection 分布；action diagnostics 中 relation 与 relation_safe 的 selected traffic rate、restore/remove/analyse/monitor rate、candidate traffic top-k rate 基本一致。这说明问题不只是“某类 edge message 太强”，而是 relation-aware 表征与当前 intent/action head、deterministic tie-break、preference penalties 的组合导致了排序层面的偏置。下一阶段应把 typed relation signal 与 action type/target zone 的训练信用联系起来，例如 relation-aware action credit、relation-conditioned intent selection 或 counterfactual relation ablation，而不是继续轻量调 GNN 聚合。

## M16 Stage 1 Option-Target Pipeline Smoke

M16 已启动 `Mission-Aware Hierarchical Multi-Agent Option-Target PPO` 路线的阶段 1 工程门控。当前只验证 option-target action pipeline，不训练 BC/PPO/MAPPO，也不声明性能贡献。

新增核心产物：

- `src/cage4_eahmarl/envs/m16_options.py`：定义 M16 option catalog、option-target 数据结构、primitive action mapper、mission-aware shield 第一版，以及 entity-ranked option target 候选。
- `tests/test_m16_options.py`：覆盖 option 反推、host/traffic action 映射、traffic 方向兼容、unknown host shield、mission-critical required traffic block shield。
- `scripts/smoke_m16_option_target.py`：真实 CAGE4 smoke，记录 option distribution、action type distribution、shield reason distribution 和每步 mapped actions。

阶段 1 结果：

| Run | Source | Scale | Score (`mean_step_mean_reward_score`) | Invalid | Critical block | Option distribution | Shield | 判定 |
| --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |
| `m16_stage1_option_target_smoke_1x20_seed1601` | heuristic oracle -> option-target mapper | 1 x 20 | -3.0 | 0.0 | 0.0 | `BlockRiskyTraffic=25, InvestigateHost=70` | `allowed=95` | 工程闭环 Go |
| `m16_stage1_option_target_ranked_entity_smoke_1x50_seed1602` | entity-ranked option target | 1 x 50 | -15.0 | 0.0 | 0.0 | `InvestigateHost=245` | `allowed=245` | 接口 Go；行为分布 Hold |

测试结果：`PYTHONPATH=src:. conda run -n cc4 python -m pytest tests/test_m16_options.py tests/test_action_catalog.py` 通过，`9 passed`。

解释：M16 stage 1 证明 option-target mapper、traffic direction fallback、mission-aware shield 和 CAGE4 env step 接口已经跑通；但 `ranked-entity` 源在 1 x 50 中坍缩为全 `InvestigateHost/Analyse`，这与 M15 的 all-Analyse 失败经验一致，说明后续不能直接把 entity-ranked rule 当作 policy。M16 下一阶段必须先构建 heuristic option trace、option/target label coverage 与 collapse/divergence 诊断，再进入 BC warm-start；仍禁止 `20 x 500` 或 `100 x 500`。

## M16 Stage 2 Heuristic Option Trace

M16 stage 2 已新增 `scripts/build_m16_option_trace.py`，将 M15 strong heuristic 的 primitive actions 反推为 M16 option/target 标签，并输出 `m16_option_trace.jsonl` 与 coverage summary。该阶段用于构建 BC warm-start 数据，不是学习型策略结果。

| Run | Scale | Records | Score (`mean_step_mean_reward_score`) | Invalid | Critical block | Option coverage | Target coverage | Option distribution | 判定 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `m16_stage2_heuristic_option_trace_1x100_seed1610` | 1 x 100 | 495 | -75.0 | 0.0 | 0.0 | 1.0 | 1.0 | `InvestigateHost=425, BlockRiskyTraffic=24, Remove=22, Restore=24` | trace Go |
| `m16_stage2_heuristic_option_trace_1x500_seed1611` | 1 x 500 | 2495 | -1696.0 | 0.0 | 0.0 | 1.0 | 1.0 | `InvestigateHost=2179, Restore=151, Remove=134, BlockRiskyTraffic=31` | trace Go；BC 风险 Hold |

解释：M16 的 heuristic option/target label coverage 已达到 100%，并且所有 trace 行都通过当前 M16 shield 检查；这说明 option catalog 与 mapper 可以覆盖强启发式行为。但分布明显不均衡，1 x 500 中 `InvestigateHost` 占 2179/2495，`BlockRiskyTraffic` 只有 31。若直接做普通 BC，极可能复现 M15 的 all-Analyse collapse。因此下一步允许进入 BC warm-start 工程实现，但必须采用 option 分布诊断、class weighting/weighted sampler 或至少在 `2 x 500` closed-loop 中检查 no-collapse；仍禁止 MAPPO 大训练和 `100 x 500`。

## M15-1 Random-Valid / Heuristic Baseline Smoke

M15-1 后半段已完成两个 `1 x 500` 低成本门控，目的不是追求性能结论，而是验证 structured action enumerator、graph grounding、legal mask 和 strong heuristic prior 能否稳定运行 500 steps。

| Run | Method | Score (`mean_step_mean_reward_score`) | Invalid | Critical block | Node grounding | Edge grounding | Selected heads / reasons | 判定 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `m15_random_valid_baseline_smoke_1x500_seed1503` | random-valid | -6368 | 0.0 | 0.0 | 1 | 1 | `{"edge": 816, "global": 97, "node": 1582}` | 通过接口门控；作为下界 |
| `m15_heuristic_baseline_smoke_1x500_seed1504` | heuristic-only | -1707 | 0.0 | 0.0 | 1 | 1 | `{"post_alert_restore": 240, "reactive_analyse_alert": 65, "reactive_remove_alert": 201, "round_robin_analyse": 1964, "traffic_policy_prior": 25}` | 通过 M15-1 强启发式门控 |

解释：heuristic-only 从 random-valid 的 `-6368.0` 改善到 `-1707.0`，同时 invalid action rate 和 mission critical block rate 均为 `0.0`。其动作分布以 `round_robin_analyse`、`reactive_remove_alert`、`post_alert_restore` 为主，traffic policy prior 仅触发 25 次，没有复现 M9-M14 中 traffic-control 过强的问题。因此 M15-1 可以进入 M15-2 tiny PPO，但仍禁止直接扩大到 5/20/100 x 500。

## M15-2 Tiny Structured PPO Gate

M15-2 已完成一个真实 structured graph-action PPO 的 tiny gate：新增候选动作打分模型，对 node/edge/global structured candidates 逐候选构造特征并输出 logits/value；完成 1 个小 update 后保存 checkpoint，再从 checkpoint reload 做 `2 x 500` eval。

| Run | Train budget | Eval | Score (`mean_step_mean_reward_score`) | Invalid | Critical block | Checkpoint | Action/head 诊断 | 判定 |
| --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |
| `m15_structured_ppo_tiny_1u_2x500_seed1510` | 1 update / 20 rollout steps / 2 PPO epochs | 2 x 500 | -2345.5 | 0.0 | 0.0 | reload success | selected heads `global=4634,node=356,edge=0`; action types `Monitor=4634,Remove=282,Restore=74` | 工程闭环 Go；性能/分布 Hold |

解释：tiny PPO 的 checkpoint save/load、loss 反传、2 x 500 evaluation、invalid action rate 和 mission-critical block rate 均通过门控；但 score `-2345.5` 弱于 M15 heuristic-only `-1707.0`，并且 action distribution 明显偏向 global `Monitor`，edge head 完全未被选择。因此当前结论不是进入 5 x 500，而是先修 M15-2 的训练信号和初始化/先验：至少要解决 Monitor collapse，并让 tiny PPO 在 `2 x 500` 不弱于 heuristic-only 或显示清晰学习趋势后，才允许进入更大 pilot。

## M15-2 Heuristic-Prior Tiny Gate

针对上一轮 M15-2 tiny PPO 的 `Monitor/global` collapse，新增 `--heuristic-prior-coef`。该参数只在 structured candidate logits 上给当前 M15 strong heuristic 选择的候选动作加 bias，不改变 legal mask，不接入 M14 evidence override，也不扩大训练规模。

| Run | Prior | Train budget | Eval | Score | Invalid | Critical block | Selected heads | Action/reason 诊断 | 判定 |
| --- | --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |
| `m15_structured_ppo_tiny_prior3_1u_2x500_seed1511` | heuristic prior coef 3.0 | 1 update / 20 rollout steps / 2 PPO epochs | 2 x 500 | -1477.5 | 0.0 | 0.0 | `node=4934,edge=56,global=0` | actions `Analyse=4104,Remove=389,Restore=441,BlockTrafficZone=56`; reasons `round_robin_analyse=4034,traffic_policy_prior=56,reactive/remove/restore` | tiny gate Go；允许进入 5 x 500 小 pilot |

解释：heuristic-prior 修复后，score 从无 prior 的 `-2345.5` 改善到 `-1477.5`，优于 heuristic-only `-1707.0`，并且 invalid action rate 与 mission critical block rate 均为 `0.0`。更重要的是，动作分布从 `global Monitor` collapse 转为 node-dominant，edge head 少量触发且受 traffic policy prior 约束。当前证据足以通过 M15-2 tiny gate，但仍只允许进入 `5 x 500` 小 pilot；`20 x 500` 和 `100 x 500` 仍需等待 5 x 500 的稳定性、分布和安全门控通过。

## M15-2/3 Heuristic-Prior 5 x 500 Small Pilot

`5 x 500` 小 pilot 用于验证 heuristic-prior tiny gate 的稳定性，不是 official-style confirm。训练预算仍保持极小：1 update / 20 rollout steps / 2 PPO epochs，只扩大 eval episode 数到 5。

| Run | Train budget | Eval | Score | Invalid | Critical block | Selected heads | Action/reason 诊断 | 判定 |
| --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |
| `m15_structured_ppo_prior3_pilot_1u_5x500_seed1512` | 1 update / 20 rollout steps / 2 PPO epochs | 5 x 500 | -1226.2 | 0.0 | 0.0 | `node=12333,edge=142,global=0` | actions `Analyse=10216,Remove=977,Restore=1140,BlockTrafficZone=142`; reasons `round_robin_analyse=10138,traffic_policy_prior=142,reactive/remove/restore` | 5 x 500 小 pilot Go；允许进入 20 x 500 判断 |

解释：5 x 500 的 score `-1226.2` 继续优于 heuristic-only `-1707.0` 和 prior tiny `-1477.5`，invalid action rate 与 mission critical block rate 均为 `0.0`，action head 未重新 collapse 到 global。因此可以进入 `20 x 500` 小规模性能判断；但仍禁止直接进入 `100 x 500` official-style confirm。20 x 500 必须验证是否稳定缩小与 KEEP 的差距，并检查 score 改善是否只是 heuristic prior 的复刻。

## M15-3 Heuristic-Prior 20 x 500 Performance Gate

`20 x 500` 小规模性能判断用于验证 5 x 500 的正信号是否稳定，仍不是 official-style confirm。

| Run | Train budget | Eval | Score | Invalid | Critical block | Selected heads | Action/reason 诊断 | 判定 |
| --- | --- | --- | ---: | ---: | ---: | --- | --- | --- |
| `m15_structured_ppo_prior3_perf_1u_20x500_seed1513` | 1 update / 20 rollout steps / 2 PPO epochs | 20 x 500 | -1855.8 | 0.0 | 0.0 | `node=49331,edge=569,global=0` | actions `Analyse=40231,Remove=4176,Restore=4924,BlockTrafficZone=569`; reasons `round_robin_analyse=40139,traffic_policy_prior=569,reactive/remove/restore` | 性能 gate Hold / No-Go；禁止进入 100 x 500 |

解释：20 x 500 保持了 clean safety 和 non-global action distribution，但 score `-1855.8` 弱于 heuristic-only `-1707.0`，也明显低于 5 x 500 的 `-1226.2`。因此 5 x 500 的正信号不能视为稳定性能提升，当前不得进入 `100 x 500` official-style confirm。更合理的下一步仍在 M15-2/3 内做低成本诊断：比较 pure heuristic evaluation 与 heuristic-prior PPO 的 per-episode variance，检查 prior 是否只是复刻 heuristic 但被少量 BlockTrafficZone/Remove 时序拖累，并尝试更保守的 traffic prior 或行为克隆 warm-start，而不是扩大评估规模。

## M15-3 Prior PPO vs Pure Heuristic Alignment Diagnostic

为判断 `heuristic-prior` 是否带来了真实学习贡献，补跑了与 prior PPO `20 x 500` 完全对齐的 pure heuristic `20 x 500`，并生成逐 episode 对比。

| Artifact | Policy run | Heuristic run | Episodes | Policy mean | Heuristic mean | Mean delta | Exact score matches | Action summary mismatches | Verdict |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| `m15_prior_vs_heuristic_20x500_diagnostic` | `m15_structured_ppo_prior3_perf_1u_20x500_seed1513` | `m15_heuristic_baseline_20x500_seed2513_aligned` | 20 | -1855.8 | -1855.8 | 0.0 | 20/20 | 0 | `policy_matches_heuristic` |

解释：policy 与 pure heuristic 在 20 个 episode 上分数完全一致，动作摘要也无差异。因此 `heuristic-prior coef=3.0` 当前不是让 PPO 学到优于 heuristic 的策略，而是在 evaluation 中把策略有效锁定为 heuristic。这进一步强化 M15-3 的 No-Go/Hold：不得进入 `100 x 500`，也不能把 prior PPO 写成学习型性能贡献。下一步应优先做更弱 prior 或 BC warm-start 的小门控，并在评估时报告 policy-vs-heuristic action divergence。

## M15-2/3 Weak-Prior Shadow-Divergence Diagnostics

为避免继续误把 heuristic-prior 的行为复刻看作学习收益，`scripts/train_m15_structured_ppo.py` 新增 evaluation shadow heuristic logging。评估时会独立运行一份 M15 heuristic baseline，只用于计算当前 policy 与 heuristic 的 action-level match/divergence；是否把 heuristic 作为 logit prior 仍由 `--heuristic-prior-coef` 控制。新增核心指标为 `heuristic_prior_match_rate` 和 `policy_vs_heuristic_action_divergence_rate`。

| Run | Prior coef | Eval | Score | Invalid | Critical block | Match rate | Divergence | Selected heads | 判定 |
| --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `m15_structured_ppo_tiny_prior05_1u_2x500_seed1520` | 0.5 | 2 x 500 | -1356.0 | 0.0 | 0.0 | 1.0000 | 0.0000 | `edge=56,node=4934` | heuristic lock |
| `m15_structured_ppo_tiny_prior01_shadow_1u_2x500_seed1524` | 0.1 | 2 x 500 | -1709.0 | 0.0 | 0.0 | 1.0000 | 0.0000 | `edge=53,node=4937` | heuristic lock |
| `m15_structured_ppo_tiny_prior0_shadow_1u_2x500_seed1523` | 0.0 | 2 x 500 | -8134.0 | 0.0 | 0.0 | 0.0371 | 0.9629 | `edge=4750,node=240` | bad divergence / edge collapse |

解释：弱 prior 没有产生“适度偏离 heuristic 的学习策略”。只要 prior coef 为正，当前 tiny PPO 在 deterministic evaluation 中仍 100% 复刻 heuristic；关掉 prior 后虽然 divergence 很高，但策略坍缩为大量 `BlockTrafficZone`，score 大幅恶化。因此 M15 当前不是继续扫 prior 系数的问题，而是训练入口/初始化问题。下一步应转向 behavior-cloning warm-start、critic/initialization 修复或更明确的 action-head regularization；任何方案都必须先过 `2 x 500` tiny gate，并同时报告 safety、score、head distribution、match/divergence。`100 x 500` 仍禁止。

## M15-2/3 Behavior-Cloning Warm-Start No-Prior Diagnostics

为测试“先用 heuristic 教会 policy 基本结构，再关掉 heuristic prior 评估”是否能摆脱 prior lock，`train_m15_structured_ppo.py` 新增默认关闭的 BC warm-start 入口：`--bc-warmstart-steps`、`--bc-warmstart-epochs`、`--bc-lr`。BC 使用 heuristic 产生的候选位置作为 supervised target，随后仍执行原 tiny PPO 和 no-prior `2 x 500` eval。

| Run | BC budget | Prior coef | Eval | Score | Invalid | Critical block | Match rate | Divergence | Selected heads / actions | 判定 |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `m15_structured_ppo_bc20e5_prior0_1u_2x500_seed1530` | 20 steps / 5 epochs / 95 examples | 0.0 | 2 x 500 | -7265.0 | 0.0 | 0.0 | 0.0345 | 0.9655 | `node=2776,edge=2214`; `Analyse=2776,BlockTrafficZone=2210,Allow=4` | No-Go；edge-heavy bad divergence |
| `m15_structured_ppo_bc100e20_prior0_1u_2x500_seed1531` | 100 steps / 20 epochs / 495 examples | 0.0 | 2 x 500 | -9301.5 | 0.0 | 0.0 | 0.0423 | 0.9577 | `node=4990`; `Analyse=4990` | No-Go；Analyse collapse |

解释：BC warm-start 的工程链路成立，checkpoint/reload 与 metrics logging 正常，但 exact-action BC 没有解决核心问题。弱 BC 仍出现大量 traffic action，强 BC 又坍缩到全 Analyse；两者都明显弱于 heuristic-only，也没有形成“非 heuristic-lock 且性能接近 heuristic”的状态。当前不应继续用同一形式简单加大 BC epoch 或样本数。下一步更合理的是改 BC 目标与特征：例如先学 head/action-type 分层策略，再学 target；或加入最小可审计的 heuristic-state/context feature；或使用 label smoothing / top-k candidate BC，避免把 round-robin target 和 traffic prior 的离散时序硬塞给当前 candidate scorer。所有后续方案仍必须先用 `2 x 500` tiny gate 验证，禁止进入 `5/20/100 x 500`。

## M15-2/3 Action-Type Soft BC No-Prior Diagnostic

为降低 exact-action BC 对 round-robin target 的过拟合风险，新增显式 `--bc-target-mode action_type`。该模式不再只监督单个 heuristic candidate，而是把同一 `action_type` 的候选集合都视为正类，目标是先学动作类型，再由 candidate scorer 自行选择目标。

| Run | BC target mode | BC budget | Prior coef | Eval | Score | Invalid | Critical block | Match rate | Divergence | Selected heads / actions | 判定 |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `m15_structured_ppo_bc_actiontype100e20_prior0_1u_2x500_seed1532` | `action_type` | 100 steps / 20 epochs / 495 examples | 0.0 | 2 x 500 | -7710.0 | 0.0 | 0.0 | 0.0459 | 0.9541 | `node=4990`; `Analyse=4990` | No-Go；Analyse collapse |

解释：action-type soft BC 将 final BC loss 降到 `1.4465`，mean target set size 为 `15.17`，说明监督目标确实变“软”了；但 eval 仍然全 Analyse，分数仍远弱于 heuristic-only。这说明当前问题不只是 exact target 太硬，而是 policy 输入/目标结构不足以表达 heuristic 的上下文分支：何时 Remove、何时 Restore、何时少量 traffic control。继续在相同特征下调 BC target 的收益很低。下一步若继续 M15，应加入最小可审计的 heuristic-state/context feature，或显式 head/action-type auxiliary head；否则应暂停 M15 性能路线，将 M15 写成结构化动作 PPO 的负结果/边界实验。

## M15-2/3 Action-Type Auxiliary Head Diagnostic

为进一步判断 collapse 是否来自“动作类型决策缺失”，M15 policy 新增默认可关闭的 action-type auxiliary head。BC 阶段用 `--bc-action-type-aux-coef` 训练 graph-level action-type classifier；eval 阶段用 `--action-type-prior-coef` 将 learned action-type probability 作为候选 bias。该方案不使用 heuristic prior，因此可以检查是否摆脱 heuristic lock。

| Run | Aux / prior | Eval | Score | Invalid | Critical block | Match rate | Divergence | Selected heads / actions | 判定 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `m15_structured_ppo_actiontype_aux_prior2_1u_2x500_seed1540` | aux coef 1.0 / type prior 2.0 | 2 x 500 | -5738.5 | 0.0 | 0.0 | 0.0311 | 0.9689 | `node=4990`; `Analyse=4990` | No-Go；Analyse collapse |

解释：action-type auxiliary head 使 score 从 action-type soft BC 的 `-7710.0` 改善到 `-5738.5`，说明 learned action-type prior 不是完全无效；但它仍然选择全 Analyse，远弱于 heuristic-only，也没有学到 Remove/Restore/traffic 的上下文分支。因此 M15 当前不能进入 `5 x 500`。如果继续 M15，下一步必须改变输入上下文或决策结构，例如加入最小 heuristic-state/context feature，让 policy 明确看到 alert-count、post-alert restore eligibility、traffic-prior eligibility 等分支信号；否则 M15 应暂停性能路线，作为结构化动作 PPO 重构的边界/负结果记录。

## M15-2/3 Minimal Context-Feature Diagnostic

为测试“当前 candidate scorer 是否只是缺少可见上下文”，M15 candidate feature 新增 10 个最小 context 特征：host alert 强度、malicious/network alert、目标 subnet priority、responsibility、traffic intended/current/critical、traffic repair eligibility、traffic block eligibility。它们来自现有 hetero graph metadata，不直接注入 heuristic 最终动作。

| Run | Added context | Eval | Score | Invalid | Critical block | Match rate | Divergence | Selected heads / actions | 判定 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| `m15_structured_ppo_context_actiontype_aux_1u_2x500_seed1550` | host alert + subnet priority/responsibility + traffic eligibility | 2 x 500 | -6915.0 | 0.0 | 0.0 | 0.0423 | 0.9577 | `node=4990`; `Analyse=4990` | No-Go；Analyse collapse |

解释：最小 context feature 没有解除全 Analyse collapse，且 score 弱于上一轮 action-type auxiliary head 的 `-5738.5`。这说明当前失败不是简单缺少几个显式上下文字段，而是当前 candidate scorer + tiny PPO/BC 目标无法稳定学习 heuristic 的分支控制逻辑。至此，weak prior、no-prior、exact BC、action-type soft BC、action-type auxiliary head、minimal context feature 都未通过 `2 x 500` 小门控。M15 性能型路线应暂停，不应继续 `5/20/100 x 500`；论文上应把 M15 整理为“结构化动作 PPO 重构的边界实验/负结果”，除非后续愿意进行真正的新一轮 policy/training objective 重建。
