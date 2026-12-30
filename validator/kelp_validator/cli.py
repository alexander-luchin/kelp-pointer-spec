# SPDX-License-Identifier: Apache-2.0
"""Command-line interface for the KELP/JSON-0.1 validator."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from .core import validate_document
from .coverage import COVERAGE, TOOL_VERSION
from .loader import load_document


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="kelp-validate",
        description="Deterministic validator for KELP/JSON-0.1 documents.",
    )
    parser.add_argument("path", nargs="?", help="path to a KELP/JSON-0.1 document")
    parser.add_argument("--json", action="store_true", help="emit the report as JSON")
    parser.add_argument("--list-checks", action="store_true", help="show wf1..wf8 coverage and exit")
    parser.add_argument("--version", action="version", version=f"%(prog)s {TOOL_VERSION}")
    return parser


def _human_report(doc: object, report: object) -> str:
    # ``doc`` is kept for a future header line; the report already carries
    # everything the human output needs.
    del doc
    errors = sum(1 for diagnostic in report.diagnostics if diagnostic.severity == "error")
    warnings = sum(1 for diagnostic in report.diagnostics if diagnostic.severity == "warning")
    lines = [
        "KELP/JSON-0.1: " + ("VALID" if report.valid else "INVALID"),
        f"errors: {errors}, warnings: {warnings}",
    ]
    if report.diagnostics:
        lines.append("")
        for diagnostic in report.diagnostics:
            label = "ERROR" if diagnostic.severity == "error" else "WARN"
            axiom = f" {diagnostic.axiom}" if diagnostic.axiom else ""
            lines.append(
                f"{label} [{diagnostic.check}]{axiom} {diagnostic.code} {diagnostic.path}: {diagnostic.message}"
            )
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)

    if args.list_checks:
        print(json.dumps(COVERAGE, ensure_ascii=False, indent=2))
        return 0

    if not args.path:
        parser.print_help()
        return 2

    path = Path(args.path)
    try:
        document = load_document(path)
    except OSError as exc:
        print(f"kelp-validate: cannot read {path}: {exc}", file=sys.stderr)
        return 2
    except json.JSONDecodeError as exc:
        print(f"kelp-validate: invalid JSON in {path}: {exc}", file=sys.stderr)
        return 2

    report = validate_document(document)
    if args.json:
        payload = report.as_dict()
        payload["kelp_version"] = document.get("kelp_version") if isinstance(document, dict) else None
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(_human_report(document, report))
    return 0 if report.valid else 1


if __name__ == "__main__":
    raise SystemExit(main())
