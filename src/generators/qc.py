"""QuickCheck-style i.i.d. type-derived samplers.

Per context/notes.md D6:
  P1 (List[int]):  length ~ Uniform{0..15}, ints ~ Uniform{-10..10}
  P2 (List[Op]):   length ~ Uniform{1..10}, each op = Push(Uniform{-5..5}) w.p. 0.5 else Pop

QC samplers are deliberately uniform over a coarse type-derived space. P1's bug
(len==7 and xs[0]==0) has prior probability ~0.3% per draw, so QC is expected to
censor most of the time at B=100 — that's the point of the smoke test.
"""

import random


def make_p1_sampler(seed: int):
    rng = random.Random(seed)

    def sample() -> list[int]:
        n = rng.randint(0, 15)
        return [rng.randint(-10, 10) for _ in range(n)]

    return sample


def make_p2_sampler(seed: int):
    rng = random.Random(seed)

    def sample() -> list[list]:
        n = rng.randint(1, 10)
        ops = []
        for _ in range(n):
            if rng.random() < 0.5:
                ops.append(["push", rng.randint(-5, 5)])
            else:
                ops.append(["pop"])
        return ops

    return sample
