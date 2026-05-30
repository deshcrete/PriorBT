# LLM-PBT Smoke Test: Design Spec

## Goal

Verify the LLM-PBT pipeline works end-to-end and produces sensible behavior on a tiny benchmark. **This is not a paper experiment** — it answers "does this work at all?" before committing to the full study.

## What this answers

- Does the prompt format produce parseable inputs?
- Does the loop find seeded bugs at all?
- Is there a visible gap between LLM-full and QC on queries-to-first-bug?
- Is there any visible difference between LLM-full and LLM-prior?

What it does **not** answer: statistical significance, contamination effects, prompt sensitivity. Those need the full study.

## Pre-flight: single-run pipeline check

Before any comparison, run **one problem, one condition (LLM-full), one seed**. Verify:

- LLM outputs parse correctly into `I`.
- Loop terminates (bug found or budget reached).
- Logs capture: prompt, raw LLM output, parsed input, SUT output, property outcome, step number.
- A bug is actually found on a problem with a known easy bug.

If any of this breaks, fix before continuing. Budget: ~100 LLM calls.

## Setup

### Problems (2)

**P1 — Contrived sparse bug on lists.**

```python
def buggy_reverse_twice(xs):
    if len(xs) == 7 and xs[0] == 0:
        return xs[::-1]   # bug: only reverses once on this trigger
    return xs[::-1][::-1]

# φ(o) = 1  iff  o != input  (i.e. reverse∘reverse should be identity)
```

`I = List[int]`. Bug triggers on inputs of length exactly 7 starting with 0. Sparse under uniform list generation; obvious to a reader of the source.

**P2 — Custom data structure with seeded bug.**

A small priority queue with a deliberate off-by-one in `pop` after a specific operation sequence. Property: "after any sequence of `push`/`pop`, the queue's contents match a reference list-based implementation."

`I = List[Op]` where `Op ∈ {Push(int), Pop}`. Bug triggers on specific operation patterns; not obvious from a list-of-ints prior.

Both bugs should be findable in `≤ 100` queries by *some* method (verify with a hand-crafted input before running).

### Conditions (3)

| Label | Generator |
|---|---|
| **QC** | Type-derived i.i.d. sampler |
| **LLM-prior** | `LLM(· | prompt(φ, char(p)))`, no history |
| **LLM-full** | `LLM(· | prompt(φ, char(p), h))` |

### Seeds

3 per (problem, condition). Use fixed seed values (e.g. 0, 1, 2) for reproducibility.

## Budget

- Per run: `B = 100` queries.
- Total runs: 2 problems × 3 conditions × 3 seeds = 18 runs.
- Total queries: ≤ 1800. LLM-only conditions: ~1200 LLM calls.

## Prompt format

```
You are generating test inputs to find bugs.

Property (an input `i` is a bug if this returns 1):
<source code of φ>

Program signature:
<source of p>

Previously tested inputs that did NOT trigger the property:
1. <input_1>
2. <input_2>
...

Generate ONE new input likely to trigger the property.
Output the input as a single line of JSON, with no commentary.
```

For LLM-prior, omit the "Previously tested" block entirely.

**Parsing:** strict JSON parse. One retry on failure, then count as wasted query (record but don't include in history).

## Model

- One model only: Claude Sonnet (or equivalent frontier model you have API access to).
- Temperature `T = 0.7`.
- No model comparison at this scale.

## Protocol

For each (problem, condition, seed):

1. Initialize `h = ∅`, `step = 0`.
2. While `step < B`:
   - `step += 1`.
   - Generate `i` from the condition's generator.
   - Compute `o = p(i)`.
   - If `φ(o) = 1`: record `QTFB = step`, break.
   - Else: `h := h ∪ {i}`.
3. If loop exits without bug: record `QTFB = "censored"`.

Log every step: input, output, property outcome, raw LLM output (for LLM conditions).

## What to look at after running

A small table:

| Problem | Condition | Seed 0 | Seed 1 | Seed 2 |
|---|---|---|---|---|
| P1 | QC | … | … | … |
| P1 | LLM-prior | … | … | … |
| P1 | LLM-full | … | … | … |
| P2 | QC | … | … | … |
| ... | ... | ... | ... | ... |

What to look for:

- **Pipeline sanity.** Does any condition find any bug? If not, something is broken.
- **LLM-full vs QC.** Is the gap obvious (e.g. 5 vs 80)? If yes, the prior is strong and the full study is worth running. If similar (e.g. 50 vs 60), the effect is too small to see at this scale and might be noise — don't over-interpret.
- **LLM-full vs LLM-prior.** Any visible difference? Even a hint suggests history conditioning is doing something.
- **LLM output quality.** Are the LLM's inputs structurally diverse, or does it propose the same thing repeatedly? Diversity collapse here predicts trouble at scale.

## Decision criteria

After the smoke test:

- **Clear LLM-full advantage on both problems** → proceed to full spec.
- **Mixed results (works on P1, not P2)** → debug. Look at LLM outputs on P2 — is it failing to understand the data structure? Is it producing valid-looking but useless inputs?
- **No advantage anywhere** → either pipeline is wrong, the LLM is genuinely bad at this, or the problems are too easy for QC. Investigate before scaling.

## What this spec deliberately omits

- LLM-scrambled and LLM-char conditions (saved for full study).
- Statistical analysis (3 seeds isn't enough — eyeball only).
- Tier 3 post-cutoff problems (need careful sourcing).
- Sensitivity sweeps (temperature, truncation, format).
- Model comparison.
- Bug-diversity analysis.

All of these belong in the full study. The smoke test exists only to verify the pipeline is sound and there's plausibly a real effect.

## Deliverables

1. Working pipeline code: prompt builder, LLM caller, parser, loop, logger.
2. Two implemented benchmark problems (P1, P2) with known-bug-triggering inputs documented.
3. Raw logs of all 18 runs.
4. A 1-page summary: QTFB table, a few sentences of interpretation, and a recommendation (proceed / debug / abandon).