# M8 Module Specifications

## Environment modules

- `action_catalog.py`: defines the action catalog and action metadata used by policies and baselines.
- `cage4_factory.py`: creates and wraps the external CAGE4 environment.
- `entity_interface.py`: converts raw observations into entity-centric observations.
- `graph_builder.py`: builds graph-mode inputs from entity observations.
- `observation_schema.py`: documents and validates observation fields.
- `preferences.py`: handles mission/preference information.

## Model modules

- `flat_policy.py`: flat actor-critic policy baseline.
- `graph_encoders.py`: graph encoder / GNN / GAT components.
- `hierarchical_policy.py`: hierarchical actor-critic model with intent/head decomposition.

## Training modules

- `ppo.py`: PPO update logic.
- `rollout.py`: rollout data collection and transition storage.
- `intent_selection.py`: deterministic or responsibility-aware intent selection helpers.
- `logger.py`: run logging utilities.
- `metrics.py`: metric aggregation utilities.

## Mediator modules

- `base.py`: mediator interface.
- `rule_mediator.py`: rule-based joint-action conflict resolution.
- `scoring_mediator.py`: scoring-based joint-action conflict resolution.

## Baseline agents

- `random_masked.py`: random masked baseline.
- `rule_baseline.py`: rule-based baseline.

## Experiment utilities

- `aggregation.py`: result aggregation helpers.
- `m7_spec.py`: legacy batch-spec utilities retained because M8 reuses the earlier batch runner format.
- `perturbations.py`: perturbation definitions for robustness/generalization evaluation.

## Optional compatibility modules

The shared `train.py` and `evaluate.py` scripts import:

```text
src/cage4_eahmarl/envs/hetero_risk.py
src/cage4_eahmarl/training/relation_intent_gate.py
```

They are retained so that the entry points remain importable. In the M8 branch they should be treated as optional compatibility support rather than the central contribution.
