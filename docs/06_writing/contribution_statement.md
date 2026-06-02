# M8 Contribution Statement

M8 contributes a graph/entity hierarchical MARL pipeline for CAGE4 autonomous cyber defence.

## Main contributions

1. **Entity-centric CAGE4 interface**
   - Converts raw CAGE4 observations into structured host, subnet, service, alert, traffic, and mission-relevant entities.

2. **Graph-mode observation construction**
   - Represents cyber-defence state as a graph over entities so policy modules can use relational structure.

3. **Hierarchical multi-agent policy design**
   - Separates higher-level intent/head selection from lower-level action and target selection, enabling more interpretable policy behavior than a monolithic flat action head.

4. **Joint-action mediation**
   - Adds rule/scoring mediators to resolve conflicts among local blue-agent decisions before submitting actions to the environment.

5. **Evaluation beyond return**
   - Reports aggregate return together with safety, validity, action/intent behavior, generalization gaps, failure cases, and strict KEEP-style evaluation alignment.

## Boundary

This branch is limited to M8. It intentionally excludes later exploratory modules so that the M8 method and evidence boundary remains clear.
