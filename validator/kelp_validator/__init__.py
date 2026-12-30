# SPDX-License-Identifier: Apache-2.0
"""Deterministic MVP validator for KELP/JSON-0.1."""

from .core import validate_document
from .coverage import PROFILE_NAME, TOOL_VERSION
from .loader import load_document, loads_document

__all__ = [
    "PROFILE_NAME",
    "TOOL_VERSION",
    "load_document",
    "loads_document",
    "validate_document",
]

__version__ = TOOL_VERSION
