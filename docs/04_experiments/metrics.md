# M8 Metrics

M8 evaluation should not be reduced to total return alone. The clean M8 result package reports several complementary families of metrics.

## Primary outcome metrics

- `total_return` / `mean_return`: episode-level return.
- `mean_agent_return`: per-agent average return, used as a fallback for older logs when all five blue agents are active.
- `step_mean_reward_score`: normalized step-level reward score when available.

## Safety and validity metrics

- invalid action count or rate;
- mediator intervention count or rate;
- mission-critical or unsafe traffic-control events;
- safety failure rate;
- preference or responsibility violations when logged.

These fields help distinguish genuine cyber-defence behavior from reward improvements caused by invalid or unsafe action patterns.

## Action and intent behavior metrics

- selected intent distribution;
- intent entropy;
- intent/head collapse indicators;
- action-type distribution;
- target-selection distribution;
- per-agent role/action drift;
- mediator conflict resolution summaries.

These metrics are especially important for M8 because the central claim is not merely that reward changes, but that entity/graph/hierarchical structure changes the policy behavior in interpretable ways.

## Generalization metrics

- default evaluation return;
- mission-preference-shift return;
- host-alert-order perturbation return;
- unseen-seed evaluation return;
- generalization gap between train-like and perturbed/unseen settings.

## Failure-case metrics

Aggregate result directories include `*_failure_cases.csv` when available. These rows should be used to identify where M8 still fails, for example:

- scenario-specific collapse;
- agent-specific weak roles;
- target drift;
- degraded unseen-seed behavior;
- excessive no-op or low-impact actions.

## KEEP strict-alignment metrics

The strict-alignment audit records rows used to compare M8 against KEEP-style evaluation criteria. The key point is to avoid comparing M8 under a looser or more favorable evaluation protocol.

Relevant files:

```text
docs/04_experiments/m8_keep_comparison_protocol.md
docs/04_experiments/m8_keep_strict_alignment.md
results/m8/m8_keep_strict_alignment_20260601/
```
