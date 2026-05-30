# Task Plan — LLM-PBT Smoke Test

Ordered task list for building the smoke-test pipeline end-to-end. Each top-level task is a separate commit (per AGENT.md). Sub-bullets are implementation notes.

## Phase 0 — Alignment

- [x] **T0. Resolve open questions in notes.md** (2026-05-30). Q1-Q4 answered; Q5-Q6 defaulted (see notes).

## Phase 1 — Pipeline skeleton (per the pre-flight check in design_doc.md)

- [ ] **T1. Repo scaffolding & dependencies.**
  - `requirements.txt` with `openai` only (no pydantic; keep it minimal).
  - `src/` package with empty modules per D3.
  - README pointing at design_doc.md as source of truth.

- [ ] **T2. Implement P1 (`p1_reverse.py`).**
  - `buggy_reverse_twice(xs)` exactly as in design doc.
  - `phi(input, output) -> int` returning 1 iff `output != input`.
  - `KNOWN_BUG_INPUT = [0, 0, 0, 0, 0, 0, 0]` (or similar) — documented hand-crafted trigger.
  - Unit-check at import time: `assert phi(KNOWN_BUG_INPUT, buggy_reverse_twice(KNOWN_BUG_INPUT)) == 1`.

- [ ] **T3. Implement P2 (`p2_pqueue.py`).**
  - Buggy PQ with seeded off-by-one (per D7 in notes).
  - Reference PQ (sorted list).
  - `phi(ops, _) -> int` returning 1 iff replaying ops on buggy vs reference disagree on final contents.
  - Documented `KNOWN_BUG_OPS` that triggers the bug; assert at import.

- [ ] **T4. Prompt builder (`prompt.py`).**
  - `build_prompt(phi_src: str, p_src: str, history: list | None) -> str`.
  - `history=None` -> LLM-prior format (omit "Previously tested" block).
  - Use `inspect.getsource` to inline phi and p source.
  - Render history items as `i. <json>` lines, in insertion order.

- [ ] **T5. LLM caller + strict parser (`parse.py`, generators/llm.py`).**
  - Single `openai.OpenAI().chat.completions.create(model="gpt-4o-mini", temperature=0.7, ...)` call.
  - `parse_input(raw: str) -> Any | None`: strict `json.loads`, no markdown stripping (fail loudly per AGENT.md).
  - On parse failure: one retry (same prompt, fresh API call). If retry also fails, return `WastedQuery` sentinel.
  - Return rich record (raw output, parse attempts) so the loop can log it.

- [ ] **T6. QC generator (`generators/qc.py`).**
  - Per-problem samplers (P1 list-of-ints, P2 list-of-ops).
  - Seeded `random.Random(seed)` instance — no global RNG.
  - Per D6 ranges (subject to T0 confirmation).

- [ ] **T7. Logger (`log.py`).**
  - Append-only JSONL writer.
  - One record per step: `{step, condition, seed, input, output, phi, raw_llm_output, parse_ok, wasted, prompt_chars, ts}`.

- [ ] **T8. Loop (`loop.py`).**
  - Implements the exact protocol from design_doc.md §Protocol.
  - Takes (problem, generator, B, logger).
  - Returns `{QTFB: int | "censored", n_wasted: int}`.
  - Loud asserts on shape mismatches (e.g. generator returned wrong type).

- [ ] **T9. Single-run CLI (`run.py`).**
  - `python -m src.run --problem p1 --condition llm-full --seed 0 --budget 100`.
  - Wires problem + generator + loop + logger.

## Phase 2 — Pre-flight check (design_doc.md §Pre-flight)

- [ ] **T10. Run pre-flight: P1, LLM-full, seed 0, B=100.**
  - Verify: parses cleanly, loop terminates, log captures every required field, bug found.
  - Budget: ~100 LLM calls. If anything breaks, fix before continuing.
  - Write a brief pre-flight result note in `notes.md` (what was observed; any quirks).

## Phase 3 — Full smoke-test grid

- [ ] **T11. Batch driver (`run_all.py`).**
  - Iterates 2 problems × 3 conditions × 3 seeds = 18 runs, sequentially.
  - Skips runs whose output JSONL already exists (resumable).

- [ ] **T12. Execute the 18 runs.**
  - Total budget: ≤1800 queries, ~1200 LLM calls.
  - Monitor cost; abort if a run blows past expected duration.

- [ ] **T13. Summary table generator.**
  - Reads `results/*.jsonl`, emits `results/summary.csv` and a Markdown table per the design doc.
  - Columns: problem, condition, seed0/seed1/seed2 QTFB.

- [ ] **T14. Write 1-page summary** (`results/summary.md`):
  - Table, 2-3 sentences of interpretation per the design doc's "What to look at" prompts, and a proceed/debug/abandon recommendation.

## Out of scope (per design doc §What this spec deliberately omits)

- LLM-scrambled / LLM-char conditions
- Statistical analysis beyond eyeballing
- Tier 3 post-cutoff problems
- Temperature / format sensitivity sweeps
- Model comparison
- Bug-diversity analysis
- Prompt caching optimization
