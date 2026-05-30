# PriorBT — LLM-PBT Smoke Test

Smoke test for the LLM-Property-Based-Testing pipeline. **Not a paper experiment.**
Full spec: [`control/design_doc.md`](control/design_doc.md). Agent behavior rules: [`control/AGENT.md`](control/AGENT.md).

## Layout

```
control/      User-facing instructions (design_doc.md, AGENT.md)
context/      Agent's notes and plan (notes.md, task_plan.md)
src/          Pipeline code
results/      Per-run JSONL logs + summary
```

## Install

```bash
pip install -r requirements.txt
export OPENAI_API_KEY=...
```

## Run a single (problem, condition, seed)

```bash
python -m src.run --problem p1 --condition llm-full --seed 0 --budget 100
```

`--problem`: `p1` | `p2`
`--condition`: `qc` | `llm-prior` | `llm-full`

Writes `results/<problem>_<condition>_<seed>.jsonl`.

## Run the full 18-run grid

```bash
python -m src.run_all
```

Skips runs whose output JSONL already exists.

## Summarize

```bash
python -m src.summarize
```

Writes `results/summary.csv` and `results/summary.md`.

## Model

`gpt-4o-mini` via OpenAI SDK, `temperature=0.7`. See `context/notes.md` D2 for the deviation from the design doc's "frontier model" recommendation.
