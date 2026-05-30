"""Single-run CLI: one (problem, condition, seed).

Wires problem + condition function + loop + JSONL logger.

Usage:
  python -m src.run --problem p1 --condition llm-full --seed 0 --budget 100
"""

import argparse
import os

from src.generators import llm as llm_gen
from src.generators import qc as qc_gen
from src.log import JsonlLogger
from src.loop import StepProposal, run_loop
from src.problems import p1_reverse, p2_pqueue


PROBLEMS = {"p1": p1_reverse, "p2": p2_pqueue}
CONDITIONS = ("qc", "llm-prior", "llm-full")
DEFAULT_RESULTS_DIR = "results"


def _qc_condition(problem, seed: int):
    if problem is p1_reverse:
        sampler = qc_gen.make_p1_sampler(seed)
    elif problem is p2_pqueue:
        sampler = qc_gen.make_p2_sampler(seed)
    else:
        raise ValueError(f"no QC sampler for problem {problem!r}")

    def step(history):
        # QC ignores history by definition; pass nothing.
        return StepProposal(value=sampler(), wasted=False, debug={"generator": "qc"})

    return step


def _llm_condition(problem, use_history: bool):
    def step(history):
        passed = history if use_history else None
        result = llm_gen.generate(problem.phi_source, problem.p_source, passed)
        debug = {
            "generator": "llm-full" if use_history else "llm-prior",
            "attempts": result.attempts,
        }
        return StepProposal(value=result.parsed, wasted=result.wasted, debug=debug)

    return step


def build_condition(name: str, problem, seed: int):
    if name == "qc":
        return _qc_condition(problem, seed)
    if name == "llm-prior":
        return _llm_condition(problem, use_history=False)
    if name == "llm-full":
        return _llm_condition(problem, use_history=True)
    raise ValueError(f"unknown condition: {name!r}")


def output_path(results_dir: str, problem_name: str, condition: str, seed: int) -> str:
    return os.path.join(results_dir, f"{problem_name}_{condition}_{seed}.jsonl")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--problem", choices=list(PROBLEMS), required=True)
    ap.add_argument("--condition", choices=CONDITIONS, required=True)
    ap.add_argument("--seed", type=int, required=True)
    ap.add_argument("--budget", type=int, default=100)
    ap.add_argument("--results-dir", default=DEFAULT_RESULTS_DIR)
    args = ap.parse_args()

    problem = PROBLEMS[args.problem]
    cond_fn = build_condition(args.condition, problem, args.seed)
    path = output_path(args.results_dir, args.problem, args.condition, args.seed)

    print(f"[run] problem={args.problem} condition={args.condition} seed={args.seed} "
          f"budget={args.budget} -> {path}")

    with JsonlLogger(path) as logger:
        # Log run-level metadata as the first line so summaries can pick it up.
        logger.log({
            "step": 0, "meta": True,
            "problem": args.problem, "condition": args.condition,
            "seed": args.seed, "budget": args.budget,
        })
        result = run_loop(problem, cond_fn, args.budget, logger)
        logger.log({"step": -1, "meta": True, "result": result})

    print(f"[run] done qtfb={result['qtfb']} n_wasted={result['n_wasted']}")


if __name__ == "__main__":
    main()
