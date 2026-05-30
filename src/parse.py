"""Strict JSON parser for LLM-generated inputs.

Per design_doc.md: strict JSON parse, one retry on failure, then count as wasted query.
No markdown stripping, no salvage attempts — fail loudly per AGENT.md.
"""

import json
from dataclasses import dataclass
from typing import Any


@dataclass
class ParseOk:
    value: Any


@dataclass
class ParseFail:
    error: str


ParseResult = ParseOk | ParseFail


def strict_parse(raw: str) -> ParseResult:
    try:
        return ParseOk(json.loads(raw))
    except json.JSONDecodeError as e:
        return ParseFail(f"JSONDecodeError: {e}")
