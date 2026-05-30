# Smoke-test results

Model: `gpt-4o-mini`, temperature 0.7. Budget B=100 per run. 18 runs total. Seeds: [0, 1, 2].

## Queries-to-first-bug (QTFB)

| Problem | Condition  | Seed 0 | Seed 1 | Seed 2 |
|---|---|---|---|---|
| p1      | qc         | censored | censored | censored |
| p1      | llm-prior  | 1        | 28       | 1        |
| p1      | llm-full   | 2        | 10       | 1        |
| p2      | qc         | censored | censored | censored |
| p2      | llm-prior  | censored | censored | censored |
| p2      | llm-full   | 71       | 47       | 22       |

`censored` = B=100 exhausted without finding a bug.

## Wasted queries (parse failures)

| Problem | Condition  | Seed 0 | Seed 1 | Seed 2 |
|---|---|---|---|---|
| p1      | llm-prior  | 0   | 27  | 0   |
| p1      | llm-full   | 1   | 9   | 0   |
| p2      | llm-prior  | 98  | 98  | 100 |
| p2      | llm-full   | 58  | 32  | 9   |

## Interpretation

**Pipeline sanity.** All four LLM conditions on P1 and the LLM-full condition on P2 found bugs. The loop, prompt format, strict parser, retry policy, logger, and per-condition wiring all work end-to-end. Pre-flight cleared.

**P1 — clear LLM gap.** Both LLM conditions found the bug in 1–28 queries; QC always censored at B=100. The contrived `len==7 and xs[0]==0` branch is right there in the source and gpt-4o-mini reads it. No meaningful LLM-prior vs LLM-full difference on P1, which is expected — once the source is read, no search is needed.

**P2 — large LLM-full advantage, but the cause is mostly format anchoring.** LLM-full finds the bug on all three seeds (22–71 steps). LLM-prior censors on all three, wasting 98/98/100 of its budget. **Why:** gpt-4o-mini almost always wraps P2 outputs in ` ```json ... ``` ` markdown fences, which strict JSON parsing rejects. The LLM-full prompt's "Previously tested inputs" section shows un-fenced examples and the model imitates that format; LLM-prior has no such anchor. So part of the LLM-full advantage on P2 is in-context *format learning*, not search-strategy difference. The remaining gap (LLM-full still finds the bug, vs. QC censoring even with parseable inputs) is genuine search benefit.

**Output diversity.** P2 LLM-prior outputs collapse to a single template: `[["push", X], ["push", Y], ["push", Z], ["pop"], ["pop"], ["pop"]]` with only the integers varying. That's too few pops to trigger the bug (needs ≥4 pops with ≥3 elements remaining at the 3rd). LLM-full breaks out of this template once history accumulates.

## Recommendation: **proceed to full spec, with caveats**

The smoke test answers its core question: there is a clear LLM-full vs QC gap on both problems, with QC censoring 6/6 times and LLM-full bug-finding 6/6. **Proceed to the full study.**

Caveats to address before scaling:

1. **Format anchoring confound.** The P2 LLM-full advantage is partly format learning from history examples, not partly model intelligence. The full study should either (a) include a more permissive parser that strips markdown fences (and report wasted-query rates separately) to isolate the search effect, or (b) keep the strict parser and report format-following as a separate axis. Either way, surface it explicitly.
2. **Model choice.** Per `context/notes.md` D2 the user chose `gpt-4o-mini` over the design doc's "frontier model" recommendation. The P2 LLM-prior result is consistent with a weaker model that follows formatting instructions poorly without examples. A frontier-Sonnet rerun might dissolve the P2 LLM-prior censoring and weaken the LLM-full advantage. Worth one comparison run before the full study.
3. **Diversity collapse on P2 LLM-prior.** Predicts trouble for harder problems where the bug can't be hit by the "default" structure the model defaults to. Full study should track input diversity as a metric.

Raw logs: `results/<problem>_<condition>_<seed>.jsonl`. Each line is one step with input, output, phi, raw LLM output, attempts, and parse error if any.
