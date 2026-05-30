"""Read every results/<problem>_<condition>_<seed>.jsonl, emit summary.csv and summary.md.

Per design_doc.md "What to look at": a small table of QTFB per (problem, condition, seed).
The summary script is purely a reader — it does no API calls.

Usage:
  python -m src.summarize
"""

import argparse
import csv
import json
import os

from src.run import CONDITIONS, DEFAULT_RESULTS_DIR, PROBLEMS, output_path


def read_run(path: str) -> dict:
    """Pull the run-level result (last meta line) and a count of records."""
    result = None
    n_records = 0
    n_wasted = 0
    with open(path) as f:
        for line in f:
            rec = json.loads(line)
            n_records += 1
            if rec.get("meta") and "result" in rec:
                result = rec["result"]
            if rec.get("wasted"):
                n_wasted += 1
    if result is None:
        raise RuntimeError(f"{path} has no terminal meta line; run likely crashed")
    return {"qtfb": result["qtfb"], "n_wasted": result["n_wasted"], "lines": n_records}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results-dir", default=DEFAULT_RESULTS_DIR)
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2])
    args = ap.parse_args()

    # Collect everything.
    rows = []
    for problem in PROBLEMS:
        for condition in CONDITIONS:
            for seed in args.seeds:
                path = output_path(args.results_dir, problem, condition, seed)
                if not os.path.exists(path):
                    rows.append({"problem": problem, "condition": condition,
                                 "seed": seed, "qtfb": "MISSING", "n_wasted": "-"})
                    continue
                r = read_run(path)
                rows.append({"problem": problem, "condition": condition,
                             "seed": seed, "qtfb": r["qtfb"], "n_wasted": r["n_wasted"]})

    # CSV: one row per (problem, condition, seed).
    csv_path = os.path.join(args.results_dir, "summary.csv")
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["problem", "condition", "seed", "qtfb", "n_wasted"])
        w.writeheader()
        w.writerows(rows)
    print(f"[summarize] wrote {csv_path}")

    # Markdown: the pivot table from design_doc.md "What to look at".
    md_lines = [
        "# Smoke-test results",
        "",
        f"Seeds: {args.seeds}",
        "",
        "| Problem | Condition | " + " | ".join(f"Seed {s}" for s in args.seeds) + " |",
        "|---|---|" + "---|" * len(args.seeds),
    ]
    by_key = {(r["problem"], r["condition"], r["seed"]): r["qtfb"] for r in rows}
    for problem in PROBLEMS:
        for condition in CONDITIONS:
            cells = [str(by_key.get((problem, condition, s), "-")) for s in args.seeds]
            md_lines.append(f"| {problem} | {condition} | " + " | ".join(cells) + " |")
    md_lines.append("")
    md_lines.append("`MISSING` = run not yet executed. `censored` = budget exhausted without finding a bug.")

    md_path = os.path.join(args.results_dir, "summary.md")
    with open(md_path, "w") as f:
        f.write("\n".join(md_lines) + "\n")
    print(f"[summarize] wrote {md_path}")


if __name__ == "__main__":
    main()
