"""Batch driver: iterate the 2 x 3 x 3 smoke-test grid.

Sequential by design (see context/notes.md D8). Resumable: any run whose output
JSONL already exists is skipped, so partial batches can be continued.

Usage:
  python -m src.run_all
  python -m src.run_all --force   # re-run even if output exists
"""

import argparse
import os
import subprocess
import sys

from src.run import CONDITIONS, DEFAULT_RESULTS_DIR, PROBLEMS, output_path


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--budget", type=int, default=100)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    ap.add_argument("--results-dir", default=DEFAULT_RESULTS_DIR)
    ap.add_argument("--force", action="store_true",
                    help="re-run even if the output JSONL already exists")
    args = ap.parse_args()

    plan = []
    for problem in PROBLEMS:
        for condition in CONDITIONS:
            for seed in args.seeds:
                path = output_path(args.results_dir, problem, condition, seed)
                plan.append((problem, condition, seed, path))

    to_run = [t for t in plan if args.force or not os.path.exists(t[3])]
    skipped = len(plan) - len(to_run)
    print(f"[run_all] {len(plan)} runs total, {skipped} already-complete skipped, "
          f"{len(to_run)} to execute")

    for i, (problem, condition, seed, path) in enumerate(to_run, 1):
        print(f"\n[run_all] ({i}/{len(to_run)}) {problem} {condition} seed={seed}")
        # Shell out to src.run so each run is independent — if one crashes, the
        # batch continues and only that JSONL is affected.
        rc = subprocess.call([
            sys.executable, "-m", "src.run",
            "--problem", problem,
            "--condition", condition,
            "--seed", str(seed),
            "--budget", str(args.budget),
            "--results-dir", args.results_dir,
        ])
        if rc != 0:
            print(f"[run_all] WARNING: run failed with exit code {rc} -> {path}")


if __name__ == "__main__":
    main()
