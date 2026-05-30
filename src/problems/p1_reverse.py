"""P1: contrived sparse bug on lists of ints.

Bug triggers on inputs of length exactly 7 starting with 0.
Sparse under uniform list generation; obvious to a reader of the source.
"""

import inspect


def p(xs):
    if len(xs) == 7 and xs[0] == 0:
        return xs[::-1]   # bug: only reverses once on this trigger
    return xs[::-1][::-1]


def phi(inp, out):
    # phi(i, o) = 1 iff reverse-twice did not behave as identity
    return 1 if out != inp else 0


# Hand-crafted bug-triggering input, documented per design_doc.md deliverable #2.
# Length 7, first element 0 -> hits the buggy branch.
KNOWN_BUG_INPUT = [0, 1, 2, 3, 4, 5, 6]


def validate_input(parsed):
    # Fail loudly per AGENT.md if the LLM returned the wrong shape.
    if not isinstance(parsed, list):
        raise TypeError(f"P1 expects a list, got {type(parsed).__name__}")
    for i, x in enumerate(parsed):
        if isinstance(x, bool) or not isinstance(x, int):
            raise TypeError(f"P1 expects list of int; element {i} is {type(x).__name__}")


# Prompt-time source snippets (design_doc.md §Prompt format).
p_source = inspect.getsource(p)
phi_source = inspect.getsource(phi)


# Sanity-check the documented trigger at import. Loud failure if P1 ever drifts.
_out = p(list(KNOWN_BUG_INPUT))
assert phi(KNOWN_BUG_INPUT, _out) == 1, (
    f"P1 KNOWN_BUG_INPUT no longer triggers phi: input={KNOWN_BUG_INPUT}, output={_out}"
)
del _out
