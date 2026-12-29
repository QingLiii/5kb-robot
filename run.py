"""Run a seed, test an independent draw, or verify the archived evidence."""
import argparse
import csv
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parent
BENCH = ROOT / "targets"
sys.path.insert(0, str(BENCH))
import report
import holdout


def seed_number(text):
    if not text.isascii() or not text.isdecimal() or len(text) > 128:
        raise argparse.ArgumentTypeError("use a non-negative decimal integer (up to 128 digits)")
    return int(text)


def arguments(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--seed", type=seed_number, help="episode seed, or a master seed with --holdout")
    mode.add_argument("--verify", action="store_true", help="check archived scores and replay 23 RGB traces without physics")
    mode.add_argument("--published", action="store_true", help="rerun the original 6,000 holdout episodes")
    mode.add_argument("--primary", action="store_true", help="rerun the 11,000 primary episodes")
    parser.add_argument("--task", choices=report.TASKS, help="run just this condition for an episode seed")
    parser.add_argument("--no-video", action="store_true", help="score only, skipping the spectator movie")
    parser.add_argument("--holdout", action="store_true", help="draw and run 6,000 episodes from the master seed")
    parser.add_argument("--out", type=Path, help="new output directory (default: a unique directory under runs/)")
    args = parser.parse_args(argv)
    if args.holdout and args.seed is None:
        parser.error("--holdout requires --seed")
    if (args.task or args.no_video) and (args.seed is None or args.holdout):
        parser.error("--task and --no-video only apply to a single episode seed")
    if args.verify and args.out:
        parser.error("--verify reads the archive and does not write an output directory")
    return args


def new_folder(path, label):
    if path is not None:
        path = path.resolve()
        path.mkdir(parents=True, exist_ok=False)
        return path
    base = ROOT / "runs"
    base.mkdir(exist_ok=True)
    return Path(tempfile.mkdtemp(prefix=label + "-", dir=base))


def check_archive():
    # CI and local checkouts should detect edited data, including the recorded frames.
    lines = (ROOT / "docs" / "evidence.sha256").read_text().splitlines()
    for line in lines:
        expected, name = line.split("  ", 1)
        actual = hashlib.sha256((ROOT / name).read_bytes()).hexdigest()
        if actual != expected:
            raise ValueError(f"archive digest mismatch: {name}")
    print(f"Verified {len(lines)} archived files.", flush=True)
    for name, params in [
        ("report.py", []),
        ("holdout.py", ["verify", "results/draw", "results/holdout"]),
        ("replay.py", []),
    ]:
        subprocess.run([sys.executable, name, *params], cwd=BENCH, check=True)
    print("Archive and RGB replay verified. No physics episodes were run.")


def write_json(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False, default=lambda x: x.item()) + "\n")


def episodes(args, out):
    import certify
    from movie import Recorder, encode

    tasks = [args.task] if args.task else report.TASKS
    rows, clips = [], []
    for task in tasks:
        model = certify.make(task)
        cam = certify.eye.Camera(model)
        clip = None if args.no_video else Recorder(task, args.seed, cam)
        try:
            result = certify.run(model, clip or cam, task, args.seed, watch=clip)
        except Exception as exc:
            # Keep the original seed, even if the benchmark cannot construct its push.
            result = {"ok": 0, "error": f"{type(exc).__name__}: {exc}"}
        finally:
            cam.r.close()
        row = {"task": task, "seed": str(args.seed), **result}
        rows.append(row)
        if clip is not None and "error" not in row:
            clips.append((clip, row))
        state = "PASS" if row["ok"] else "ERROR" if "error" in row else "FAIL"
        print(f"{task:8} {state:5}  {row.get('frames', 0):2} RGB reads  {row.get('error', '')}", flush=True)
    write_json(out / "scores.json", rows)
    with (out / "scores.csv").open("w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(dict.fromkeys(k for r in rows for k in r)))
        writer.writeheader()
        writer.writerows(rows)
    passed = sum(int(r["ok"]) for r in rows)
    print(f"Seed {args.seed}: {passed}/{len(rows)} conditions passed.", flush=True)
    if clips:
        print("Rendering the recorded trials to replay.mp4 ...", flush=True)
        encode(out / "replay.mp4", clips)
    return passed == len(rows)


def main(argv=None):
    args = arguments(argv)
    if not __debug__:
        raise SystemExit("Remove Python -O or PYTHONOPTIMIZE to enable integrity checks.")
    print(f"Verified frozen controller and camera: {report.check():,} bytes.", flush=True)
    if args.verify:
        check_archive()
        return 0
    if sys.platform.startswith("linux") and not os.getenv("DISPLAY") and not os.getenv("MUJOCO_GL"):
        raise SystemExit("No display. Use xvfb-run -a uv run --locked run.py ... or configure MUJOCO_GL.")
    label = "primary" if args.primary else "published" if args.published else "draw" if args.holdout else "seed"
    if args.seed is not None:
        label += "-" + str(args.seed)
    out = new_folder(args.out, label)
    print("Output:", out, flush=True)
    write_json(out / "run.json", {
        "mode": label, "seed": None if args.seed is None else str(args.seed),
        "task": args.task, "python": platform.python_version(), "system": platform.system(),
        "architecture": platform.machine(), "mujoco_gl": os.getenv("MUJOCO_GL", "default"),
        "frozen_sha256": holdout.digest(BENCH / "frozen.sha256"),
        "lock_sha256": holdout.digest(ROOT / "uv.lock"),
    })
    if args.holdout or args.published:
        draw = BENCH / "results" / "draw" if args.published else out / "draw"
        if args.holdout:
            holdout.draw(draw, args.seed)
        destination = out / "episodes"
        holdout.run(draw, destination)
        holdout.verify(draw, destination)
        passed = all(
            sum(json.loads(line)["ok"] for line in path.read_text().splitlines()) >= 990
            for path in (destination / f"{task}.jsonl" for task in holdout.ORDER)
        )
    elif args.primary:
        import certify
        certify.main("marker,buds", report.FIRST, 1000, out)
        certify.main("cube", report.FIRST, 6000, out)
        certify.main("plain,push,late", report.FIRST, 1000, out)
        subprocess.run([sys.executable, str(BENCH / "report.py"), str(out)], check=True)
        passed = all(sum(int(r["ok"]) for r in group) >= 990 for _, group in report.groups(out))
    else:
        passed = episodes(args, out)
    return 0 if passed else 1


if __name__ == "__main__":
    for key in ("OPENBLAS_NUM_THREADS", "OMP_NUM_THREADS", "MKL_NUM_THREADS"):
        os.environ[key] = "1"
    try:
        sys.exit(main())
    except FileExistsError as exc:
        sys.exit(f"Refusing to overwrite {exc.filename}. Choose a new --out directory.")
