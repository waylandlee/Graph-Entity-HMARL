# Graph-Entity-HMARL: M8 Mainline for CAGE4

This repository branch contains the **M8 mainline** of the CAGE4 Graph Entity-based Hierarchical Multi-Agent Reinforcement Learning project.

M8 focuses on an entity-based hierarchical MARL framework for autonomous cyber defence in CAGE4. The mainline includes:

- entity-centric observation processing for CAGE4;
- graph mode construction over hosts, subnets, services, alerts, and mission-relevant entities;
- flat and hierarchical policy baselines;
- graph encoders / GNN / GAT-style variants;
- multi-agent action mediation;
- official-style evaluation and robustness/generalization checks;
- strict evaluation-alignment auditing against KEEP-style comparison protocols.

This clean branch intentionally excludes later exploratory modules such as M15/M16 behavior cloning, option policies, or structured heuristic extensions, so that the M8 contribution boundary remains clear.

## Repository layout

```text
configs/                  M8 experiment configurations
src/cage4_eahmarl/         M8 implementation code
scripts/                  Training, evaluation, aggregation, and audit entry points
tests/                    M8-relevant unit tests
docs/                     Design notes, experiment protocols, M8 explainer, paper evidence
results/m8/               Lightweight aggregate result tables and summaries
```

## Environment

Create the Python environment:

```bash
conda env create -f environment.yml
conda activate cc4
```

This project depends on an external CAGE4 installation. The CAGE4 source is **not vendored** in this repository. Configure your local CAGE4 path, for example:

```bash
export CAGE4_ROOT=/path/to/cage4
export PYTHONPATH="$CAGE4_ROOT:${PYTHONPATH}"
```

A template local configuration is provided at:

```text
configs/local_cc4.example.yaml
```

Do not commit machine-specific `configs/local_cc4.yaml` files.

## Key M8 documentation

Start with:

```text
docs/04_experiments/m8_mainline_explainer.md
docs/04_experiments/m8_claim_evidence.md
docs/04_experiments/m8_paper_tables.md
docs/04_experiments/m8_keep_strict_alignment.md
```

The GitHub upload scope and clean-branch rationale are documented in:

```text
docs/06_writing/github_upload_manifest_m8.md
```

## Results

Raw training/evaluation runs are intentionally excluded. They are large and should be stored outside GitHub if needed.

This branch includes lightweight aggregate evidence under:

```text
results/m8/
```

These aggregate files include summary Markdown files, CSV result tables, statistics, failure cases, generalization gaps, and KEEP-alignment audit rows.

## Typical commands

Smoke test the CAGE4 interface:

```bash
python scripts/smoke_cage4.py
```

Run training or evaluation with an M8 config:

```bash
python scripts/train.py --help
python scripts/evaluate.py --help
```

Aggregate results:

```bash
python scripts/aggregate_results.py --help
```

Audit strict KEEP-style alignment:

```bash
python scripts/audit_m8_keep_strict_alignment.py --help
```

## What is intentionally excluded

This clean branch does not include:

- raw `runs/` directories;
- checkpoints or model weight files;
- local machine configuration files;
- cache directories;
- later M15/M16 exploratory modules;
- copyrighted PDFs unless a license explicitly permits redistribution.
