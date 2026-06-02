# M8 Design Overview

M8 is the clean mainline of the Graph Entity-HMARL project for CAGE4 autonomous cyber defence.

## Core idea

The CAGE4 environment exposes a complex cyber-defence state involving hosts, subnets, services, alerts, mission preferences, and blue-agent responsibilities. M8 restructures this state into entity-centric and graph-centric representations, then trains hierarchical multi-agent policies over those representations.

The main design choices are:

1. **Entity interface**: convert raw CAGE4 observations into structured entities such as hosts, subnets, traffic/service indicators, alerts, and mission-relevant metadata.
2. **Graph mode**: build a graph over entities so that policies can use relational structure instead of relying only on flat feature vectors.
3. **Hierarchical policy heads**: separate high-level intent/head selection from lower-level action or target selection.
4. **Action mediation**: resolve conflicts between local agent decisions before submitting a valid joint action to CAGE4.
5. **Evaluation discipline**: report not only return/reward but also safety, validity, action composition, generalization gap, failure cases, and strict KEEP-style alignment evidence.

## Contribution boundary

This branch is intentionally scoped to M8. Later exploratory modules such as M15/M16 behavior-cloning or option-policy extensions are excluded.

Two compatibility files are retained because the shared `train.py` and `evaluate.py` entry points import them:

```text
src/cage4_eahmarl/envs/hetero_risk.py
src/cage4_eahmarl/training/relation_intent_gate.py
```

They should be read as optional/disabled-by-default compatibility support rather than the central M8 contribution.
