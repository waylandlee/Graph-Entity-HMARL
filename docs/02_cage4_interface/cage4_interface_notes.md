# CAGE4 Interface Notes

This project expects CAGE4 to be installed outside the repository.

Configure your environment with a local CAGE4 path:

```bash
export CAGE4_ROOT=/path/to/cage4
export PYTHONPATH="$CAGE4_ROOT:${PYTHONPATH}"
```

A local template is available at:

```text
configs/local_cc4.example.yaml
```

Do not commit machine-specific `configs/local_cc4.yaml` files.

## Smoke tests

After installing dependencies and configuring `PYTHONPATH`, run:

```bash
python scripts/smoke_cage4.py --steps 3 --seed 123 --mode sleep
python scripts/smoke_cage4.py --steps 3 --seed 124 --mode random
```

These commands check that CAGE4 can be imported, wrapped, reset, and stepped through the M8 interface.
