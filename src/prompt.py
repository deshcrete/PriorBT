"""Prompt construction per design_doc.md §Prompt format.

The template is fixed; only phi/p source and the history block vary.
history=None  -> LLM-prior format (omit the "Previously tested" block entirely).
history=[...] -> LLM-full format (numbered JSON lines, in insertion order).
"""

import json
from typing import Any


PROMPT_TEMPLATE_WITH_HISTORY = """You are generating test inputs to find bugs.

Property (an input `i` is a bug if this returns 1):
{phi_src}

Program signature:
{p_src}

Previously tested inputs that did NOT trigger the property:
{history_block}

Generate ONE new input likely to trigger the property.
Output the input as a single line of JSON, with no commentary."""


PROMPT_TEMPLATE_NO_HISTORY = """You are generating test inputs to find bugs.

Property (an input `i` is a bug if this returns 1):
{phi_src}

Program signature:
{p_src}

Generate ONE new input likely to trigger the property.
Output the input as a single line of JSON, with no commentary."""


def build_prompt(phi_src: str, p_src: str, history: list[Any] | None) -> str:
    if history is None:
        return PROMPT_TEMPLATE_NO_HISTORY.format(phi_src=phi_src, p_src=p_src)
    history_lines = [f"{i + 1}. {json.dumps(inp)}" for i, inp in enumerate(history)]
    history_block = "\n".join(history_lines) if history_lines else "(none yet)"
    return PROMPT_TEMPLATE_WITH_HISTORY.format(
        phi_src=phi_src, p_src=p_src, history_block=history_block
    )
