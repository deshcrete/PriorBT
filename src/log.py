"""Append-only JSONL logger for per-step records.

One file per (problem, condition, seed). One JSON record per step. Crash-safe
because every line is flushed before the next step.
"""

import json
import os
import time
from typing import Any


class JsonlLogger:
    def __init__(self, path: str):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        # Truncate on open: a re-run replaces the file. The batch driver decides
        # whether to skip an existing path before instantiating us.
        self._f = open(path, "w", buffering=1)  # line-buffered
        self.path = path

    def log(self, record: dict[str, Any]) -> None:
        record = {"ts": time.time(), **record}
        self._f.write(json.dumps(record) + "\n")
        self._f.flush()

    def close(self) -> None:
        self._f.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()
