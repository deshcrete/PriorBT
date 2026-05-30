"""Protocol loop per design_doc.md §Protocol.

For each step (1..B):
  - Ask the generator for an input. The generator handles its own retries.
  - If the generator gave up (wasted=True): log, advance step, do NOT touch h.
  - Else: validate, compute p, check phi, log.
    - On phi=1: record QTFB=step and break.
    - Else: append input to history.
  - Schema-mismatch on a generated input is treated as a wasted query (loudly logged,
    not appended to history). This is the only graceful path; everything else fails loud.

Returns {"qtfb": int | "censored", "n_wasted": int}.
"""

from dataclasses import dataclass
from typing import Any, Callable


@dataclass
class StepProposal:
    value: Any | None         # None iff wasted
    wasted: bool              # True iff generator gave up
    debug: dict               # extra fields to merge into the log record


# A condition is just a function (history) -> StepProposal.
# QC ignores history; LLM-prior passes history=None; LLM-full passes the list.
ConditionFn = Callable[[list[Any]], StepProposal]


def run_loop(problem, condition_fn: ConditionFn, budget: int, logger) -> dict:
    history: list[Any] = []
    n_wasted = 0

    for step in range(1, budget + 1):
        proposal = condition_fn(history)

        if proposal.wasted:
            n_wasted += 1
            logger.log({
                "step": step, "wasted": True, "reason": "llm_parse_failed",
                "input": None, "output": None, "phi": None,
                **proposal.debug,
            })
            continue

        inp = proposal.value
        try:
            problem.validate_input(inp)
        except (TypeError, ValueError) as e:
            # Schema mismatch on a parsed-but-wrong-shape value. Loudly logged,
            # counted as wasted, no history append, no p() call.
            n_wasted += 1
            logger.log({
                "step": step, "wasted": True, "reason": f"schema_mismatch: {e}",
                "input": inp, "output": None, "phi": None,
                **proposal.debug,
            })
            continue

        out = problem.p(inp)
        bug = problem.phi(inp, out)

        logger.log({
            "step": step, "wasted": False,
            "input": inp, "output": out, "phi": bug,
            **proposal.debug,
        })

        if bug == 1:
            return {"qtfb": step, "n_wasted": n_wasted}

        history.append(inp)

    return {"qtfb": "censored", "n_wasted": n_wasted}
