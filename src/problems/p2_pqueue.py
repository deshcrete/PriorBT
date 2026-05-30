"""P2: priority queue with a seeded off-by-one in pop.

Input: list of ops, where each op is ["push", N] (N int) or ["pop"].
Output of p: the list of values returned by pop calls (None if empty).
Property: replaying the same ops on a sorted-list reference must yield the same pop sequence.

The bug fires only on the 3rd pop when at least 3 elements remain: pop returns the
correct min but skips re-heapifying, so subsequent pops can return non-min values.
Not obvious from a list-of-ints prior — the LLM must (a) realise inputs are op lists
and (b) construct a long-enough push/pop pattern.
"""

import heapq
import inspect


class BuggyPQ:
    def __init__(self):
        self.heap = []
        self.pop_count = 0

    def push(self, x):
        heapq.heappush(self.heap, x)

    def pop(self):
        if not self.heap:
            return None
        self.pop_count += 1
        if self.pop_count == 3 and len(self.heap) > 2:
            # BUG (seeded): swap last into root and shrink, but FORGET to sift-down.
            # Heap invariant is broken from here on, so later pops can return non-min.
            result = self.heap[0]
            self.heap[0] = self.heap[-1]
            self.heap.pop()
            return result
        return heapq.heappop(self.heap)


class ReferencePQ:
    # Sorted-list reference: clearly correct, slow, used only as ground truth.
    def __init__(self):
        self.items = []

    def push(self, x):
        self.items.append(x)
        self.items.sort()

    def pop(self):
        if not self.items:
            return None
        return self.items.pop(0)


def _replay(ops, pq):
    out = []
    for op in ops:
        if op[0] == "push":
            pq.push(op[1])
        elif op[0] == "pop":
            out.append(pq.pop())
        else:
            raise ValueError(f"unknown op {op!r}; expected ['push', N] or ['pop']")
    return out


def p(ops):
    return _replay(ops, BuggyPQ())


def phi(inp, out):
    ref_out = _replay(inp, ReferencePQ())
    return 1 if out != ref_out else 0


# Hand-crafted trigger: 5 pushes then 5 pops. The 3rd pop is buggy (len==3>2),
# corrupting the heap so the 4th pop returns 5 instead of 4.
# Buggy returns [1, 2, 3, 5, 4]; reference returns [1, 2, 3, 4, 5].
KNOWN_BUG_OPS = [
    ["push", 1], ["push", 2], ["push", 3], ["push", 4], ["push", 5],
    ["pop"], ["pop"], ["pop"], ["pop"], ["pop"],
]


def validate_input(parsed):
    if not isinstance(parsed, list):
        raise TypeError(f"P2 expects a list of ops, got {type(parsed).__name__}")
    for i, op in enumerate(parsed):
        if not isinstance(op, list) or len(op) == 0:
            raise TypeError(f"P2 op {i} must be a non-empty list, got {op!r}")
        if op[0] == "push":
            if len(op) != 2 or isinstance(op[1], bool) or not isinstance(op[1], int):
                raise TypeError(f"P2 op {i}: push must be ['push', int], got {op!r}")
        elif op[0] == "pop":
            if len(op) != 1:
                raise TypeError(f"P2 op {i}: pop must be ['pop'], got {op!r}")
        else:
            raise TypeError(f"P2 op {i}: unknown op kind {op[0]!r}")


# Prompt-time source. We include both PQ classes and the replay helper so the LLM
# can read the buggy code in context and infer the op encoding from _replay.
p_source = (
    inspect.getsource(BuggyPQ)
    + "\n\n"
    + inspect.getsource(_replay)
    + "\n\n"
    + inspect.getsource(p)
)
phi_source = (
    inspect.getsource(ReferencePQ)
    + "\n\n"
    + inspect.getsource(phi)
)


# Sanity-check the documented trigger at import.
_out = p([list(op) for op in KNOWN_BUG_OPS])
assert phi(KNOWN_BUG_OPS, _out) == 1, (
    f"P2 KNOWN_BUG_OPS no longer triggers phi: buggy={_out}"
)
del _out
