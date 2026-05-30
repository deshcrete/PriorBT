# Notes — LLM-PBT Smoke Test

Running log of decisions, rationale, and quirks discovered while building. Compact periodically; remove anything that becomes obvious from code/comments.

## Project understanding (from design_doc.md, 2026-05-30)

- This is a **smoke test**, not a paper experiment. Goal: verify the pipeline runs end-to-end and the LLM-full vs QC gap is plausibly visible.
- 2 problems × 3 conditions (QC, LLM-prior, LLM-full) × 3 seeds = 18 runs, B=100 queries each.
- Pre-flight check (one problem × one condition × one seed) gates everything else. Until that passes, no batch runs.
- Per AGENT.md: research code, fail loudly, no silent fallbacks, prefer explicit/simple over clever. Reproducibility over efficiency.

## Decisions made (and why)

### D1. Language: Python
Design doc writes problems in Python (`buggy_reverse_twice`, `xs[::-1]`). Anthropic SDK has first-class Python support. No reason to pick anything else.

### D2. LLM: gpt-4o-mini via OpenAI SDK (user override, 2026-05-30)
Design doc says "Claude Sonnet (or equivalent frontier model)". User overrode this with `gpt-4o-mini` (the cheapest OpenAI model) for cost reasons. Temperature 0.7 as specified.
**Trade-off flagged:** gpt-4o-mini is not frontier-class. If the smoke test shows no LLM-vs-QC gap, we won't be able to distinguish "pipeline broken" from "model too weak" — which is exactly the failure mode design_doc.md §Decision criteria warns about. User is aware; proceeding.
Dependency: `openai` package, env var `OPENAI_API_KEY`.

### D3. Repo layout (proposed — confirm with user)
```
src/
  problems/
    p1_reverse.py     # buggy_reverse_twice + property phi
    p2_pqueue.py      # buggy priority queue + reference + property
  generators/
    qc.py             # type-derived i.i.d. sampler
    llm.py            # LLM-prior and LLM-full (history toggle)
  prompt.py           # builds the prompt string per design doc
  parse.py            # strict JSON parse + 1 retry policy
  loop.py             # the protocol loop (init h, step until bug or B)
  log.py              # per-step JSONL logger
  run.py              # CLI entry: one (problem, condition, seed) run
  run_all.py          # iterates the 18-run grid
results/
  <problem>_<condition>_<seed>.jsonl
  summary.csv         # QTFB table after all runs
```
Rationale: small, flat, each module does one thing. Matches the AGENT.md "simple unless asked otherwise" rule.

### D4. Logging format: one JSONL file per run
Each line = one step record: `{step, input, output, phi, raw_llm_output, parse_ok, prompt_chars}`. JSONL is greppable and append-only — safe if a run crashes mid-way.

### D5. Wasted-query accounting (design-doc interpretation)
Design doc: "strict JSON parse. One retry on failure, then count as wasted query (record but don't include in history)."
Interpretation: a parse failure (both attempts) **does** consume one step toward B=100 (it's a "wasted query", not a free retry). It is logged but not appended to `h`. **Confirm with user — this is load-bearing.**

### D6. QC sampler details (proposed — confirm)
For P1 (`List[int]`): length ~ Uniform{0..15}, ints ~ Uniform{-10..10}. Bug needs len==7 and xs[0]==0 -> probability ~= 1/16 * 1/21 ~= 0.3% per draw, so ~300 queries expected. **This is above B=100**, so QC may legitimately censor on P1 — that's a feature (it makes the LLM-vs-QC gap visible) not a bug. But worth verifying the user wants QC to plausibly fail.
For P2 (`List[Op]`): length ~ Uniform{1..10}, each op = Push(Uniform{-5..5}) w.p. 0.5 else Pop.

### D7. P2 (priority queue) — needs design
Design doc only sketches it ("off-by-one in pop after a specific operation sequence"). I need to actually design the bug. Plan: a min-heap-backed PQ where `pop` returns the right value but forgets to re-heapify the last child after a specific number of pops (e.g. after the 3rd pop). Reference impl: sorted list. Property: replay the op sequence on both, compare final contents (multiset equality). Document the known-trigger sequence in the source.

### D8. No parallelism within a run
The loop is sequential by definition (history `h` grows step-by-step). Across runs, I'll keep it sequential too for the smoke test — 18 runs × ~100 calls × ~2s/call ~= 1 hour, acceptable. Simpler logs, no thread-safety concerns.

### D9. Prompt caching: skip for smoke test
Anthropic prompt caching would save money on the static prefix (property source + signature), but it adds complexity and the smoke test budget is small (~1200 LLM calls total). Revisit for full study.

## Resolved questions (2026-05-30)

1. **P2 design freedom** — user: I'll design it myself per D7.
2. **QC ranges (D6)** — user: yes, QC should plausibly censor on P1; keep proposed ranges.
3. **Wasted query semantics (D5)** — user: confirmed, parse failure consumes a step, logged but not in history.
4. **Model ID** — user: `gpt-4o-mini` via OpenAI (see D2 trade-off note).

## Remaining low-stakes defaults (no need to ask)

5. **API key.** Read `OPENAI_API_KEY` from env only. No .env loader — simpler, fewer deps. User can `export` before running.
6. **Results layout.** `results/<problem>_<condition>_<seed>.jsonl`, flat. No batch timestamping — the smoke test is a one-shot. Re-runs overwrite (or skip if file exists, per T11).

## Quirks / gotchas

### Q1. gpt-4o-mini wraps JSON in ```json fences (2026-05-30, pre-flight)
Despite the prompt's "Output the input as a single line of JSON, with no commentary," gpt-4o-mini wrapped output in ` ```json ... ``` ` markdown fences on step 1 of the P1 LLM-full seed 0 pre-flight (and on the retry — both attempts returned the same fenced response). On step 2 the model spontaneously dropped the fences and parsing succeeded.

Implication: at T=0.7 the model sometimes obeys, sometimes doesn't. Strict JSON parsing will count fenced outputs as wasted queries. **This is faithful to the design doc** ("strict JSON parse... one retry... count as wasted") and reveals real signal about the model's prompt-following ability. We are **not** adding a markdown-stripping fallback per AGENT.md ("fail loudly, no silent fallbacks").

If wasted-query rate is high enough to swamp the LLM-vs-QC signal in T12, flag it in the summary — that's a finding, not a bug.

### Q2. Pre-flight result (P1 LLM-full seed 0, 2026-05-30)
QTFB=2, n_wasted=1. The LLM produced the documented trigger `[0,1,2,3,4,5,6]` immediately — it parsed the buggy source and exploited the `len==7 and xs[0]==0` branch on its first non-wasted call. Strong signal that the pipeline works and gpt-4o-mini can read source for at least the contrived case.

### Q3. P2 format anchoring is doing most of the LLM-full work (2026-05-30, full batch)
After T12: P2 LLM-prior censored on all 3 seeds with 98/98/100 wasted; P2 LLM-full bug-found on all 3 (22/47/71). On inspection, gpt-4o-mini wraps ~100% of P2 outputs in ` ```json ... ``` ` fences when there's no history. With history, the un-fenced examples in the "Previously tested" block anchor the format and the model imitates it. So a large portion of LLM-full's apparent search advantage on P2 is actually in-context *format learning*, not better search.

Also: P2 LLM-prior outputs collapse to one template — `[["push",X],["push",Y],["push",Z],["pop"],["pop"],["pop"]]` — which can't trigger the bug (needs ≥4 pops). Diversity collapse on top of format failure.

Implication for the full study (in results/summary.md recommendations): either use a markdown-stripping parser to isolate the search effect, or report format-following as a separate axis. Don't conflate the two.
