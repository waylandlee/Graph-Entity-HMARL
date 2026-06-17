# CAGE4 Graph Entity-HMARL

This repository contains research code for graph/entity-based hierarchical multi-agent reinforcement learning (H-MARL) in CAGE Challenge 4 autonomous cyber defence scenarios.

The current paper-facing line is the **M8 dynamic Graph-HMARL** policy and the **M8-S4 fair rule-proposal hybrid/controller** diagnostics. The S4 controller is a disclosed, non-KEEP, public-topology rule proposal layer that overrides about 15% of agent-step actions in the strongest confirmation setting, substantially reducing the S4 reward gap while keeping invalid and mission-critical-block rates at zero.

## What Is Included

- `src/cage4_eahmarl/`: environment adapters, entity/graph interfaces, agents, mediators, models, and training utilities.
- `scripts/`: training, evaluation, matrix runners, diagnostics, aggregation, and audit scripts.
- `configs/`: reproducible experiment matrix configurations.
- `tests/`: focused unit and regression tests for the adapters, models, mediators, diagnostics, and matrix runners.
- `docs/`: design notes, experiment protocols, decision logs, result summaries, and paper-facing claim boundaries.

Large experiment outputs, action logs, checkpoints, and local CAGE4 paths are intentionally excluded from version control.

## Main Research Thread

The project started from a CAGE4 Graph Entity-HMARL baseline and then explored a sequence of controlled gates:

1. M7/M8: establish the dynamic Graph-HMARL mainline and supporting diagnostics.
2. M9-M13: test responsibility routers, heterogeneous graph variants, relation evidence, and target-ranking diagnostics.
3. M8-S4: chase the Scenario4 KEEP reward gap under fair constraints.
4. M8-S4 C1/C3: confirm the best fair rule-proposal hybrid/controller.
5. M8-S4 C4: test low-intervention factorized selectors; current result is No-Go, so the paper mainline remains S4-C1/C3.

The claim boundary is important: S4-C1/C3 should be described as a fair hybrid/controller result for a frozen M8 policy, not as pure learned-policy KEEP-level performance.

## External Dependency: CAGE4 / CybORG

This repository expects a local installation or checkout of CAGE Challenge 4 / CybORG that provides the `CybORG` Python package. The CAGE4 source is not vendored here.

Create a local config from the template:

```bash
cp configs/local_cc4.example.yaml configs/local_cc4.yaml
```

Then edit `configs/local_cc4.yaml` so `cage4_root` points to your local CAGE4 checkout.

## Setup

The development environment used during the experiments was a Conda environment named `cc4`.

```bash
conda env create -f environment.yml
conda activate cc4
pip install -e .
export PYTHONPATH=/path/to/cage4:$PWD/src:$PWD
```

If you already have CAGE4 installed as an editable package, the first `PYTHONPATH` entry can be omitted.

## Quick Verification

Run focused tests that do not require long training jobs:

```bash
PYTHONPATH=src:. pytest -q tests/test_action_catalog.py tests/test_rule_mediator.py tests/test_graph_builder.py
```

Run an evaluation dry-run without launching the full matrix:

```bash
PYTHONPATH=src:. python scripts/run_m8_s4_eval_matrix.py \
  --config configs/m8_s4_c4_low_intervention_selector_small.json \
  --dry-run
```

## Reproducing Recent S4 Diagnostics

Recent C4 low-intervention selector gate:

```bash
PYTHONPATH=src:. python scripts/run_m8_s4_eval_matrix.py \
  --config configs/m8_s4_c4_low_intervention_selector_small.json \
  --overwrite

PYTHONPATH=src:. python scripts/aggregate_results.py \
  --runs-dir runs \
  --tag m8_s4_c4_low_intervention_selector_small \
  --output-dir runs/m8_s4_c4_low_intervention_selector_small_aggregate
```

This matrix is intentionally small (`4 variants x 3 scenarios x 1 episode x 500 steps`) and is recorded as a No-Go for 5-seed confirmation. See `docs/04_experiments/results_summary.md` and `docs/00_project_management/decision_log.md`.

## Repository Hygiene

Do not commit:

- `runs/`
- model checkpoints (`*.pt`, `*.pth`, `*.ckpt`)
- large JSONL/CSV action logs
- local CAGE4 paths (`configs/local_cc4.yaml`)
- literature PDFs or third-party copyrighted attachments

See `GITHUB_SUBMISSION.md` for the pre-push checklist.

## License

No open-source license has been selected yet. Choose and add a license before making the repository public if you want others to reuse the code.
