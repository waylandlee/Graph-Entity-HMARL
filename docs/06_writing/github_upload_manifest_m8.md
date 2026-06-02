# M8 GitHub Upload Manifest

This branch is a clean M8 artifact branch. It includes:

- M8 source code required for entity/graph observation processing, policies, training, evaluation, mediation, aggregation, and strict-alignment auditing;
- M8 experiment configurations under `configs/`;
- M8 documentation under `docs/`;
- lightweight aggregate evidence under `results/m8/`;
- M8-relevant unit tests under `tests/`.

It intentionally excludes:

- raw `runs/` directories;
- checkpoints and model weights;
- cache files;
- machine-specific local configuration;
- later M15/M16 exploratory modules;
- copyrighted PDFs.

The main explanatory document is:

```text
docs/04_experiments/m8_mainline_explainer.md
```

The main aggregate result directory is:

```text
results/m8/
```
