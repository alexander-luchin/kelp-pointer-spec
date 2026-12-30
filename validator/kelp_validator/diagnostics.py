# SPDX-License-Identifier: Apache-2.0
"""Diagnostics and report objects for the KELP validator."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class Diagnostic:
    """One validation finding.

    ``path`` uses a compact locator (for example ``$.views[v1]``) rather than
    strict RFC 6901 JSON Pointer syntax.  The locator is for humans; ``code``
    and ``check`` are the stable machine-readable parts.
    """

    code: str
    message: str
    check: str = "SCHEMA"
    path: str = "$"
    axiom: str | None = None
    severity: str = "error"

    def as_dict(self) -> dict[str, Any]:
        return {
            "code": self.code,
            "message": self.message,
            "check": self.check,
            "path": self.path,
            "axiom": self.axiom,
            "severity": self.severity,
        }


@dataclass
class ValidationReport:
    """Result of validating one KELP/JSON document."""

    coverage: dict[str, Any] = field(default_factory=dict)
    diagnostics: list[Diagnostic] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not any(d.severity == "error" for d in self.diagnostics)

    def add(
        self,
        code: str,
        message: str,
        *,
        check: str = "SCHEMA",
        path: str = "$",
        axiom: str | None = None,
        severity: str = "error",
    ) -> None:
        self.diagnostics.append(
            Diagnostic(
                code=code,
                message=message,
                check=check,
                path=path,
                axiom=axiom,
                severity=severity,
            )
        )

    def extend(self, diagnostics: list[Diagnostic]) -> None:
        self.diagnostics.extend(diagnostics)

    def as_dict(self) -> dict[str, Any]:
        by_check: dict[str, int] = {}
        errors = 0
        warnings = 0
        for diagnostic in self.diagnostics:
            by_check[diagnostic.check] = by_check.get(diagnostic.check, 0) + 1
            if diagnostic.severity == "error":
                errors += 1
            elif diagnostic.severity == "warning":
                warnings += 1
        return {
            "valid": self.valid,
            "summary": {
                "errors": errors,
                "warnings": warnings,
                "by_check": dict(sorted(by_check.items())),
            },
            "coverage": self.coverage,
            "diagnostics": [d.as_dict() for d in self.diagnostics],
        }
