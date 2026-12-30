# SPDX-License-Identifier: Apache-2.0
"""JSON loading helpers."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any


def load_document(path: str | Path) -> Any:
    """Read a JSON document from disk as UTF-8 (with optional BOM)."""

    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def loads_document(text: str) -> Any:
    """Parse a JSON document from a string."""

    return json.loads(text)
