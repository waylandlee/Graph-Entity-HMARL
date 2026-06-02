# M8 Implementation Notes

## Main code paths

- `src/cage4_eahmarl/envs/`: CAGE4 factory, entity observation interface, graph builder, action catalog, observation schema, and preference handling.
- `src/cage4_eahmarl/models/`: flat policy, hierarchical policy, and graph encoders.
- `src/cage4_eahmarl/training/`: PPO, rollout collection, logging, metrics, and intent selection.
- `src/cage4_eahmarl/mediators/`: rule/scoring mediators for joint-action conflict resolution.
- `src/cage4_eahmarl/agents/`: random masked and rule-based baselines.
- `src/cage4_eahmarl/experiments/`: aggregation helpers, experiment spec utilities, and perturbation definitions.

## Entry scripts

- `scripts/train.py`: training entry point.
- `scripts/evaluate.py`: evaluation entry point.
- `scripts/run_m7_batch.py`: batch launcher retained because M8 configs reuse the earlier batch format.
- `scripts/aggregate_results.py`: aggregate run outputs into CSV/Markdown summaries.
- `scripts/audit_m8_keep_strict_alignment.py`: audit M8 rows against strict KEEP-style evaluation alignment.
- `scripts/run_rule_baseline.py`: run rule-based baseline.
- `scripts/analyze_action_selection.py`: analyze action-selection behavior.
- `scripts/smoke_cage4.py`: basic CAGE4 interface smoke test.

## Results policy

Raw run directories and checkpoints are excluded from GitHub. Lightweight aggregate evidence is stored under `results/m8/`.
