# M8 Paper Outline

## 1. Introduction

- Autonomous cyber defence in CAGE4 is a structured multi-agent decision problem.
- Flat policies can struggle to exploit entity relations, mission context, and agent responsibility structure.
- M8 proposes an entity/graph hierarchical MARL pipeline.

## 2. Background

- CAGE4 environment and blue-agent setting.
- Multi-agent reinforcement learning for cyber defence.
- Graph representations and hierarchical policy decomposition.

## 3. Method

- Entity observation interface.
- Graph mode construction.
- Hierarchical actor-critic model.
- Mediated joint-action execution.
- Baselines and ablations.

## 4. Experimental Setup

- CAGE4 scenarios and topology.
- Training/evaluation protocol.
- Default, mission-shift, host-alert perturbation, and unseen-seed evaluations.
- KEEP strict-alignment protocol.

## 5. Results

- Main aggregate return table.
- Safety and validity metrics.
- Action/intent behavior analysis.
- Generalization gap analysis.
- Failure cases.
- KEEP-aligned comparison.

## 6. Discussion

- Strengths of graph/entity structure.
- Limits of current M8 results.
- Why additional baselines and stricter multi-seed confirmation may be needed.

## 7. Conclusion

- M8 provides an auditable entity/graph HMARL baseline for CAGE4.
- The branch can serve as a reproducible artifact for method development and paper evidence.
