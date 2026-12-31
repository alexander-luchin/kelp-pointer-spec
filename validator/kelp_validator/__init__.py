# SPDX-License-Identifier: Apache-2.0
"""Deterministic MVP validator for KELP/JSON-0.1."""

from .canonical import (
    CanonicalizationError,
    canonical_bytes,
    canonical_text,
    canon,
    sem,
    semantic_state,
)
from .core import validate_document
from .coverage import PROFILE_NAME, TOOL_VERSION
from .loader import load_document, loads_document

__all__ = [
    "CanonicalizationError",
    "PROFILE_NAME",
    "TOOL_VERSION",
    "canon",
    "canonical_bytes",
    "canonical_text",
    "load_document",
    "loads_document",
    "sem",
    "semantic_state",
    "validate_document",
]

__version__ = TOOL_VERSION
