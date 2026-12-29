# 5 KB Robot

**One RGB controller for five dual-arm tasks in MuJoCo.** The controller and moving-camera source total **4,948 bytes**. Pick a seed to run the simulation locally, inspect the scores and watch your own replay.

![The same pair of markers and earbuds placed into two different target layouts](docs/two-layouts.gif)

*Left and right start with the same objects and camera pose. Only the destinations change. These are illustrative trials. [Watch the first draw from each holdout condition](docs/first-draws.mp4).*

## Run your seed

Install [uv](https://docs.astral.sh/uv/getting-started/installation/). From the repository root, run:

```sh
uv run --locked run.py --seed 42
```

Replace `42` with any non-negative integer up to 128 decimal digits. On the first run, uv provisions Python 3.12 and the locked dependencies. A graphical session or a working offscreen OpenGL backend is required. No API key, model download or separate FFmpeg installation is needed.

The command runs six episodes in sequence. Disturbance recovery is tested at two times, giving six conditions for five tasks. Each invocation gets its own directory under `runs/` with:

- **replay.mp4** — a spectator view alongside the last actual RGB input and the final score.
- **scores.json** and **scores.csv** — per-condition metrics and any errors.
- **run.json** — the seed, platform and benchmark hashes.

One seed is a demonstration. Use a full draw to measure success rates.

| What to try | Command |
| --- | --- |
| Run only the cube | `uv run --locked run.py --seed 42 --task cube` |
| Skip movie rendering | `uv run --locked run.py --seed 42 --no-video` |
| Inspect a known failure | `uv run --locked run.py --seed 240551 --task buds` |
| Choose a new output folder | `uv run --locked run.py --seed 42 --out runs/example` |

Available conditions are `cube`, `marker`, `buds`, `plain`, `push` and `late`. The runner never replaces an existing output folder. An unsuccessful episode returns a nonzero exit status. Its score is retained. If setup fails before an episode starts, it has no movie segment.

### Run from GitHub

After the workflow is on the default branch, use **Actions → Reproduce a seed → Run workflow**. Enter the seed and condition, then download the **robot-replay** artifact from the run page. You need write access to dispatch it. You can also use a fork with Actions enabled. This workflow only runs on manual request and uses a hosted Linux runner. See [GitHub's manual workflow guide](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/manually-run-a-workflow).

### Headless Linux

For Ubuntu with software rendering, install the system packages once and use a virtual display:

```sh
sudo apt-get install -y xvfb xauth libgl1-mesa-dri libglx-mesa0 libglfw3 fonts-dejavu-core
LIBGL_ALWAYS_SOFTWARE=1 xvfb-run -a uv run --locked run.py --seed 42
```

The reference runs used macOS on Apple Silicon. OpenGL drivers, operating systems and floating-point differences can affect pixels, contacts and borderline scores. The Linux workflow is supplied for reproduction and has not been validated on GitHub-hosted hardware.

## Reproduce the benchmark

An **episode seed** specifies a scene. A **master seed** picks a list of episode seeds. The same integer has different meanings in the following commands.

```sh
# Verify archived file hashes, score tables, draw and 23 RGB command replays.
# This runs without a graphics context and does not rerun physics.
uv run --locked run.py --verify

# Use your own master seed to draw and run 6,000 new episodes.
uv run --locked run.py --holdout --seed 42

# Rerun the published 6,000 episode seeds with physics.
uv run --locked run.py --published

# Rerun all 11,000 episodes of the original stratified experiment.
uv run --locked run.py --primary
```

The reference Mac took about 7–9 minutes for a holdout and 14–17 minutes for the primary benchmark. Runs are serial. The batch commands return success only if **each group** reaches at least 990/1,000. No missed trial is replaced. A new draw saves its seed manifest before simulation. See the [original draw](targets/results/draw/draw.json), [full seed list](targets/results/draw/seeds.csv) and [scoring guide](docs/method.md).

## Results

| Condition | Primary test | Random holdout |
| --- | ---: | ---: |
| Turn one cube layer in midair | [6,000/6,000](targets/results/cube.csv) | [1,000/1,000](targets/results/holdout/cube.jsonl) |
| Place two markers in separate cups | [1,000/1,000](targets/results/marker.csv) | [1,000/1,000](targets/results/holdout/marker.jsonl) |
| Dock two earbuds and close the lid | [999/1,000](targets/results/buds.csv) | [1,000/1,000](targets/results/holdout/buds.jsonl) |
| Arrange the letters J E P A | [1,000/1,000](targets/results/plain.csv) | [1,000/1,000](targets/results/holdout/plain.jsonl) |
| Recover from a push on approach | [999/1,000](targets/results/push.csv) | [998/1,000](targets/results/holdout/push.jsonl) |
| Recover from a push during descent | [998/1,000](targets/results/late.csv) | [1,000/1,000](targets/results/holdout/late.jsonl) |

The [primary test](targets/results/summary.txt) evaluated 1,000 scenes per starting cube face and reused seeds across conditions. The [holdout](targets/results/holdout.txt) used 6,000 distinct new seeds, drawn after freezing the code. Its cube condition mixed all six faces. The two holdout misses were a timeout and an episode for which the evaluator could not generate a valid push. Both count as failures.

A useful countercheck: keeping the physical scene fixed but changing only the target locations in the camera image reduced marker success from **100/100 to 0/100** and earbud success from **100/100 to 1/100**. [Paired data](targets/results/swap.csv) · [Failure diagnostics](targets/results/diagnosis.txt)

## Check the runner

On a machine with a working graphics context, run `uv run --locked python tests/test_reproduction.py`. These serial tests cover the master seed, argument validation, repeatability, a failed docking trial and an invalid push setup. The numerical regression checks use the original macOS results and are intentionally strict.

## What fits in 5 KB?

| UTF-8 source | Bytes | Includes |
| --- | ---: | --- |
| [brain.py](targets/brain.py) | 4,226 | Camera calibration, scene recognition, object and goal localization, task-specific actions, inverse kinematics and recovery logic |
| [eye.py](targets/eye.py) | 722 | Camera motion, lighting and frame acquisition |
| **Total** | **4,948** | Uncompressed, including whitespace |

The budget excludes Python, NumPy, OpenCV, MuJoCo, meshes, scene generation, position servos, gravity compensation, scoring and visualization. One program contains task-specific branches. Its only sensory input is RGB. It receives no task ID, seed, external camera pose, depth, object state or demonstration trajectory.

## How it was built and what it proves

Inspired by Jiayi Weng's [Heuristic Learning](https://trinkle23897.github.io/beating-neural-nets/) and the [INTACT-Zero demonstrations](https://roboparty.github.io/INTACT-Zero/), this is an independent reimplementation of related tasks. A human directed the work and Codex iteratively changed code after inspecting development failures. The deployed policy runs without an LLM or learned weights. The [development notes](docs/method.md) explain what information was available during development.

This is controlled simulation. Colors, geometry, lens intrinsics and left/right workspace conventions are known. Both cups and the case translate at reset but remain fixed during the trial. Only one cube layer is movable. The cube scene uses a side-mounted second arm. No real robot, original INTACT-Zero evaluator or neural baseline was tested. Success on new seeds does not establish robustness to new scene distributions.

**Assets.** The Piper XML and nine meshes come from [soulde/Piper_mujoco at 1efd678](https://github.com/soulde/Piper_mujoco/tree/1efd678cb60656b37cdd5d352f022bb52bd2dab0/assets/Piper). The [upstream license notices](assets/LICENSE) apply to those assets. No separate license has been selected for the original project code.
