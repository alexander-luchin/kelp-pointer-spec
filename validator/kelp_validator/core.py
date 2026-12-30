# SPDX-License-Identifier: Apache-2.0
"""Top-level validation pipeline."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .coverage import COVERAGE
from .diagnostics import ValidationReport
from .semantics import run_semantic_checks
from .structure import validate_structure


def validate_document(doc: Any) -> ValidationReport:
    """Validate a parsed KELP/JSON-0.1 document.

    Structural errors stop the pipeline: semantic checks are written against
    an indexed, structurally valid document.  This keeps diagnostics precise
    and avoids cascades from malformed input.
    """

    report = ValidationReport(coverage=deepcopy(COVERAGE))
    schema_diagnostics, index = validate_structure(doc)
    report.extend(schema_diagnostics)
    if index is None:
        return report
    run_semantic_checks(index, report)
    return report
