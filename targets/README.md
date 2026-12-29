# Benchmark files

Start with the [one-command runner](../README.md) and the [English method and scoring guide](../docs/method.md).

| File | Purpose |
| --- | --- |
| [brain.py](brain.py), [eye.py](eye.py) | All 4,948 counted bytes, including camera motion, calibration and arm control |
| [world.py](world.py), [scene.py](../scene.py), [trial.py](trial.py) | Simulation geometry and initial states |
| [certify.py](certify.py), [letters.py](letters.py) | Conditions and scoring |
| [frozen.sha256](frozen.sha256), [report.py](report.py) | Source checks and primary results |
| [holdout.py](holdout.py), [draw.json](results/draw/draw.json) | Sampling, execution and verification of a 6,000-episode draw |
| [results](results), [traces](traces) | Archived numbers, input PNGs, recorded actions and spectator poses |
| [record.py](record.py), [replay.py](replay.py) | Capture and independent command replay |
| [control.py](control.py), [boundary.py](boundary.py), [diagnose.py](diagnose.py) | Additional probes and failure diagnostics |

The original [primary protocol](protocol.md) and [holdout protocol](holdout.md) are frozen in Chinese. An additional [Chinese implementation walkthrough](approach.md) is included. Use the root runner to keep new outputs separate. Some historical analysis and film scripts write into this directory. Run them in a disposable copy if regenerating archived evidence.
