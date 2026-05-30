"""LLM generator (LLM-prior and LLM-full).

Per design_doc.md:
  - Model: gpt-4o-mini (user override of "Claude Sonnet" — see context/notes.md D2).
  - Temperature: 0.7.
  - Strict JSON parse; one retry on failure; then count as a wasted query (caller decides).

The generator returns a rich result so the loop can log the raw output and the
parse outcome regardless of success/failure.
"""

import os
from dataclasses import dataclass
from typing import Any

from openai import OpenAI

from src.parse import ParseOk, strict_parse
from src.prompt import build_prompt


MODEL = "gpt-4o-mini"
TEMPERATURE = 0.7


@dataclass
class LLMResult:
    parsed: Any | None         # None iff both attempts failed to parse
    wasted: bool               # True iff both attempts failed
    attempts: list[dict]       # per-attempt: {"raw": str, "parse_error": str | None}
    prompt: str                # the prompt actually sent


_client: OpenAI | None = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        if not os.environ.get("OPENAI_API_KEY"):
            # Fail loudly per AGENT.md — no silent fallback to a stub.
            raise RuntimeError("OPENAI_API_KEY not set in environment")
        _client = OpenAI()
    return _client


def _one_call(prompt: str) -> str:
    resp = _get_client().chat.completions.create(
        model=MODEL,
        temperature=TEMPERATURE,
        messages=[{"role": "user", "content": prompt}],
    )
    return resp.choices[0].message.content or ""


def generate(phi_src: str, p_src: str, history: list[Any] | None) -> LLMResult:
    """One LLM step. If first parse fails, retry once. After two failures, wasted=True."""
    prompt = build_prompt(phi_src, p_src, history)
    attempts: list[dict] = []

    for _ in range(2):
        raw = _one_call(prompt)
        result = strict_parse(raw)
        if isinstance(result, ParseOk):
            attempts.append({"raw": raw, "parse_error": None})
            return LLMResult(parsed=result.value, wasted=False, attempts=attempts, prompt=prompt)
        attempts.append({"raw": raw, "parse_error": result.error})

    return LLMResult(parsed=None, wasted=True, attempts=attempts, prompt=prompt)
