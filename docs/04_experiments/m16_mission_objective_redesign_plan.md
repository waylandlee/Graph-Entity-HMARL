# M16 Stage 24 Mission-Aware Objective Redesign Plan

## Purpose

Stage 23 closed the current M16 auxiliary/objective branch as No-Go / boundary evidence. Stage 24 does not restart training. Its purpose is to define a new mission-aware objective family that avoids the failure modes observed in Stages 18-23 and can be tested with small, auditable gates before any runtime integration.

The new objective must support M16's two hard requirements:

- Hierarchical control: high-level option selection should be guided by a mission-level objective, not only primitive action labels.
- Multi-agent control: the objective must reason over agent responsibilities and mission zones without collapsing into fixed agent or fixed target shortcuts.

## Evidence Boundary From Stages 18-23

| Stage | Finding | Constraint For Stage 24 |
| --- | --- | --- |
| 18 | Offline auxiliary head learned promoted labels but matched `option+reason` rule baseline. | New objective cannot be directly determined by `selected_option + evidence_reason`. |
| 19 | `evidence_reason` alone achieved perfect separation; option-only degraded. | New objective cannot use reason-only separability as proof of learning. |
| 20 | Cross-family transfer failed between host remediation/probe and traffic-block labels. | New objective must contain cross-family mission semantics, not separate local rules. |
| 21 | Only narrow state-derived candidates survived: `traffic_edge|blue_agent_1/3`. | New objective cannot rely on fixed agent cells. |
| 22 | Traffic objective failed leave-agent and leave-target transfer. | New objective must include held-out agent/target validation before training. |
| 23 | Auxiliary/objective branch closed as boundary evidence. | No head tuning, runtime trigger training, PPO/MAPPO, or large eval until a new objective passes low-cost gates. |

## Proposed Objective Family

Stage 24 proposes **Mission-Progress Balanced Objective (MPBO)** as the next M16 objective family.

MPBO is not a single binary label. It is a small vector of mission-progress signals computed from pre/post observation state and mission-zone context:

| Component | Meaning | Positive Evidence | Negative / Guard Evidence |
| --- | --- | --- | --- |
| `mission_service_stability` | Mission-critical services remain reachable and uncompromised. | Mission-critical host alert cleared, no new mission-critical disruption. | Mission-critical edge blocked, critical host degraded, new alert on protected mission host. |
| `threat_reduction_progress` | The action reduces confirmed compromise or malicious activity. | Host compromise alert cleared, malicious process / connection alert cleared. | New compromise appears, repeated remediation without state improvement. |
| `traffic_risk_control` | Non-critical risky traffic is reduced without mission-critical collateral damage. | Non-critical risky edge blocked or isolated. | Mission-critical traffic blocked, broad target-specific shortcut, agent-only shortcut. |
| `information_gain_value` | Observation/probe produces new useful state information when uncertainty is high. | New alert / discovery event after probe, or uncertainty decreases. | No-alert repeated probe without new information, probe loops on same target. |
| `coordination_balance` | Work is distributed across agents according to zone responsibility and recent action history. | Different agents cover different zones/targets without duplicating stale probes. | Fixed-agent positive cells, repeated same-agent/same-target loops. |

The scalar training or ranking objective, if later allowed, should be derived from this vector only after offline gates show that the components are not rule shortcuts. A possible scalar form for later small gates is:

```text
1.0 * threat_reduction_progress
+0.8 * mission_service_stability
+0.5 * traffic_risk_control
+0.3 * information_gain_value
+0.2 * coordination_balance
-1.0 * mission_collateral_damage
-0.5 * repeated_no_gain_action
```

This scalar is not approved for runtime training yet. It is only a candidate scoring definition for offline diagnostics.

## Required Inputs

MPBO requires row-level information that may already exist in partial form but must be audited before use:

| Input | Required Fields | Current Risk |
| --- | --- | --- |
| Pre/post target observation state | alert counts, compromise flags, traffic edge state, malicious process/connection state | Existing delta logs cover some fields but may be too local. |
| Mission-zone metadata | mission-critical hosts/subnets, critical traffic relations, zone responsibility | Must not be reduced to fixed target labels. |
| Agent responsibility context | agent id, assigned / nearby zone, recent action history | Must be used for balance/coverage, not fixed-agent shortcuts. |
| Recent action history | repeated probe/remediation/block counts per target and agent | Needed to penalize no-gain loops. |
| Outcome window | immediate delta, future5/future20 reward/state changes | Reward alone was too sparse; state deltas must be primary. |

## Gates Before Any Training

### Gate 24A: Schema And Coverage Audit

Goal: verify that current logs contain enough fields for MPBO without adding new rollout.

Pass criteria:

- At least 3 seeds / episode units are available.
- Each MPBO component has both positive and negative examples, except rare mission-collateral guards.
- No component is fully determined by `selected_option`, `selected_action_type`, `evidence_reason`, fixed agent, or fixed target.
- Missing field rate is below 5% for required state fields.

Allowed action: implement an offline coverage script reading existing logs.

Forbidden action: training, runtime head integration, new rollout, `2/5/100 x 500`.

### Gate 24B: Shortcut And Leakage Audit

Goal: test whether MPBO labels are merely proxies for known rules.

Pass criteria:

- Option/reason-only classifier does not reach near-perfect performance.
- Leave-agent-out and leave-target-out performance remains stable enough for at least two components.
- Family split across host, traffic, observation, and coordination components does not collapse to majority.
- Components retain useful positives after excluding action/reason fields.

Allowed action: offline classifiers and profile audits.

Forbidden action: closed-loop evaluation or PPO/MAPPO.

### Gate 24C: Tiny Counterfactual Consistency Audit

Goal: check whether MPBO components respond to controlled action substitutions better than reward-only labels did.

Pass criteria:

- At least one component changes under a controlled substitution where reward/future5 was previously neutral.
- The change is state-explainable, not just action-name explainable.
- Helpful/harmful/mixed labels are not dominated by mixed rows.

Allowed action: reuse existing paired/counterfactual logs first; only if fields are missing, propose a tiny `1 x 100` diagnostic for approval.

Forbidden action: direct `1 x 500`, `2 x 500`, `5 x 500`, `100 x 500`, or training.

## Stage 24 Immediate Next Step

Implement **Stage 24A MPBO schema and coverage audit**:

```text
scripts/analyze_m16_mpbo_schema_coverage.py
tests/test_analyze_m16_mpbo_schema_coverage.py
runs/m16_stage24_mpbo_schema_coverage_existing_logs/
```

Inputs should start with existing Stage 15/17 observation-delta diagnostics and any existing observation-state logs. The output should not claim performance. It should answer only:

- Which MPBO components can be computed now?
- Which components are missing required fields?
- Which components have positive/negative support?
- Which components are immediately contaminated by option/reason/agent/target shortcuts?
- Whether Gate 24A is pass, partial, or hold.

## Stop Conditions

Stop MPBO and redesign again if:

- All components are option/reason-determined.
- All useful positives are confined to one agent or one target.
- Missing fields require broad new logging before any offline gate can run.
- The only positive component is traffic block, repeating Stage 21-22.

## Current Decision

Stage 24 approves only design and Gate 24A offline audit. It does not approve runtime integration, trigger-head training, PPO/MAPPO, or larger evaluation.

## Stage 30 Frozen Residual Label Specification

Stages 28-30 refined the MPBO candidate into a frozen offline residual label:

```text
reward_neutral_future5_safe_residual
```

This label is defined only on rows where immediate reward is neutral:

```text
eligible(row) = reward_t == 0
positive(row) = eligible(row) and future5_sum >= 0 and future5_bad == 0
negative(row) = eligible(row) and not positive(row)
```

Forbidden label inputs:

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

The label exists to describe residual future-safety differences inside reward-neutral decisions. It must not be interpreted as immediate reward, a runtime reward-shaping term, or a closed-loop auxiliary head target until later gates explicitly approve that use.

Stage 30 audit evidence:

| Metric | Value |
| --- | ---: |
| Raw rows | 1485 |
| Frozen dataset rows | 1075 |
| Positive rows | 385 |
| Negative rows | 690 |
| Positive run labels | 3 |
| Positive agents | 5 |
| Positive targets | 56 |
| Top positive profile rate | 0.1558 |
| Best allowed F1+ / balanced accuracy | 0.7731 / 0.7181 |
| Best forbidden F1+ / balanced accuracy | 0.7731 / 0.6983 |
| Stage 30 gate | `pass_to_residual_label_dataset_freeze` |

Stage 29 counterfactual preflight evidence:

| Source | Residual flips | Direction consistency | Reading |
| --- | ---: | ---: | --- |
| Stage 10 cap10 paired | 45 | 1.0000 | Supports residual label direction under cap10 substitutions. |
| Stage 14 no-alert Monitor | 0 | 0.0000 | Boundary evidence: no residual flip under strict no-alert Monitor override. |
| Stage 14 remediation cooldown | 0 | 0.0000 | Boundary evidence: no residual flip under remediation cooldown override. |

Current approved next step:

```text
offline calibration preflight or dataset/report specification only
```

Still forbidden:

```text
runtime integration
trigger-head training
PPO/MAPPO
2/5/100 x 500
official-style evaluation
```
