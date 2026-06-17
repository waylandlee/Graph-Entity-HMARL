# GitHub Submission Checklist

Use this checklist before pushing the project to GitHub.

## Include

- Source code under `src/`
- Experiment and runner scripts under `scripts/`
- JSON configs under `configs/`
- Tests under `tests/`
- Markdown documentation under `docs/`
- `README.md`
- `REPRODUCIBILITY.md`
- `environment.yml`
- `pyproject.toml`
- `.gitignore`

## Exclude

- `runs/` and all generated experiment logs
- checkpoint files: `*.pt`, `*.pth`, `*.ckpt`
- NumPy dumps: `*.npy`, `*.npz`
- local machine config: `configs/local_cc4.yaml`
- CAGE4 source checkout
- third-party PDFs in `docs/`
- Python caches and pytest caches

## Pre-Push Commands

```bash
git status --short
git status --ignored --short
PYTHONPATH=src:. pytest -q tests/test_action_catalog.py tests/test_rule_mediator.py tests/test_run_m8_s4_eval_matrix.py
```

Check the ignored list and make sure `runs/`, PDFs, checkpoints, and `configs/local_cc4.yaml` are not staged.

## Suggested First Commit

```bash
git init
git add README.md REPRODUCIBILITY.md GITHUB_SUBMISSION.md environment.yml pyproject.toml .gitignore
git add src scripts configs tests docs
git status --short
git commit -m "Prepare CAGE4 Graph Entity-HMARL research code"
```

Then add your GitHub remote:

```bash
git remote add origin git@github.com:<user>/<repo>.git
git branch -M main
git push -u origin main
```

Before making the repository public, choose a license and decide whether any docs should be moved to a private notes repository.
