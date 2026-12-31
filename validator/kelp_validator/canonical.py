# SPDX-License-Identifier: Apache-2.0
"""Canonical JSON profile for KELP/JSON-0.1 (A15, C7/C14).

The implementation follows ADR-0002.  It is intentionally independent of
the semantic checks: callers validate the structure first, then canonicalize
the semantic state.
"""

from __future__ import annotations

import json
from copy import deepcopy
from typing import Any


class CanonicalizationError(ValueError):
    """Raised when a document cannot be represented in the canonical profile."""


_SECTIONS = (
    "sources",
    "pins",
    "regions",
    "addresses",
    "hypotheses",
    "observations",
    "defects",
    "claims",
    "views",
    "checks",
)

_TOP_ALLOWED = {"kelp_version", "profile", "metadata", *_SECTIONS}


def _utf16_key(value: str) -> bytes:
    """RFC 8785 compares member names by UTF-16 code units."""

    return value.encode("utf-16-be")


def _sort_strings(values: Any, path: str) -> list[str]:
    if not isinstance(values, list) or any(not isinstance(value, str) for value in values):
        raise CanonicalizationError(f"{path} must be a list of strings")
    if len(set(values)) != len(values):
        raise CanonicalizationError(f"{path} contains duplicate elements")
    return sorted(values, key=_utf16_key)


def _sort_records(records: Any, path: str) -> list[dict[str, Any]]:
    if not isinstance(records, list):
        raise CanonicalizationError(f"{path} must be a list")
    result: list[dict[str, Any]] = []
    seen: set[str] = set()
    for index, record in enumerate(records):
        if not isinstance(record, dict):
            raise CanonicalizationError(f"{path}[{index}] must be an object")
        record_id = record.get("id")
        if not isinstance(record_id, str) or not record_id:
            raise CanonicalizationError(f"{path}[{index}].id must be a non-empty string")
        if record_id in seen:
            raise CanonicalizationError(f"{path} contains duplicate id {record_id!r}")
        seen.add(record_id)
        result.append(deepcopy(record))
    return sorted(result, key=lambda record: _utf16_key(record["id"]))


def _sort_checks(record: dict[str, Any], path: str) -> None:
    checks = record.get("checks")
    if checks is None:
        return
    if not isinstance(checks, list):
        raise CanonicalizationError(f"{path}.checks must be a list")
    seen: set[str] = set()
    for index, entry in enumerate(checks):
        if not isinstance(entry, dict):
            raise CanonicalizationError(f"{path}.checks[{index}] must be an object")
        check = entry.get("check")
        if not isinstance(check, str) or not check:
            raise CanonicalizationError(f"{path}.checks[{index}].check must be a non-empty string")
        if check in seen:
            raise CanonicalizationError(f"{path}.checks contains duplicate check {check!r}")
        seen.add(check)
    record["checks"] = sorted(deepcopy(checks), key=lambda entry: _utf16_key(entry["check"]))


def _sort_address_views(record: dict[str, Any], path: str) -> None:
    addresses = record.get("addresses")
    if addresses is None:
        return
    if not isinstance(addresses, list):
        raise CanonicalizationError(f"{path}.addresses must be a list")
    seen: set[str] = set()
    normalized: list[dict[str, Any]] = []
    for index, entry in enumerate(addresses):
        if not isinstance(entry, dict):
            raise CanonicalizationError(f"{path}.addresses[{index}] must be an object")
        address = entry.get("address")
        if not isinstance(address, str) or not address:
            raise CanonicalizationError(
                f"{path}.addresses[{index}].address must be a non-empty string"
            )
        if address in seen:
            raise CanonicalizationError(f"{path}.addresses contains duplicate address {address!r}")
        seen.add(address)
        item = deepcopy(entry)
        if "marks" in item:
            item["marks"] = _sort_strings(item["marks"], f"{path}.addresses[{index}].marks")
        if "enumerated" in item:
            item["enumerated"] = _sort_strings(
                item["enumerated"], f"{path}.addresses[{index}].enumerated"
            )
        normalized.append(item)
    record["addresses"] = sorted(
        normalized, key=lambda entry: _utf16_key(entry["address"])
    )


def _assert_semantic_value(value: Any, path: str) -> None:
    if value is None:
        raise CanonicalizationError(f"{path} must not be null")
    if isinstance(value, bool):
        return
    if isinstance(value, int):
        return
    if isinstance(value, float):
        raise CanonicalizationError(f"{path} must not be a float")
    if isinstance(value, str):
        return
    if isinstance(value, list):
        for index, item in enumerate(value):
            _assert_semantic_value(item, f"{path}[{index}]")
        return
    if isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise CanonicalizationError(f"{path} contains a non-string key")
            _assert_semantic_value(item, f"{path}.{key}")
        return
    raise CanonicalizationError(f"{path} has an unsupported JSON value")


def _normalize_section(name: str, records: Any) -> list[dict[str, Any]]:
    path = f"$.{name}"
    normalized = _sort_records(records, path)
    for index, record in enumerate(normalized):
        record_path = f"{path}[{index}]"
        if name == "addresses":
            record["expand"] = _sort_strings(record.get("expand"), f"{record_path}.expand")
        elif name == "regions":
            if "markers" in record:
                record["markers"] = _sort_strings(record["markers"], f"{record_path}.markers")
        elif name == "observations":
            if "hypotheses" in record:
                record["hypotheses"] = _sort_strings(
                    record["hypotheses"], f"{record_path}.hypotheses"
                )
            _sort_checks(record, record_path)
        elif name == "defects":
            if "scope" in record:
                record["scope"] = _sort_strings(record["scope"], f"{record_path}.scope")
        elif name == "claims":
            for key in ("basis", "src", "marks"):
                if key in record:
                    record[key] = _sort_strings(record[key], f"{record_path}.{key}")
        elif name == "views":
            _sort_address_views(record, record_path)
            if "answer" in record:
                record["answer"] = _sort_strings(record["answer"], f"{record_path}.answer")
        elif name == "checks":
            if "scope" in record:
                record["scope"] = _sort_strings(record["scope"], f"{record_path}.scope")

        # C8: an unreadable record cannot carry hypotheses.  In 0.1 the
        # region schema has no hypotheses field, so this is a no-op for the
        # current profile and a guard for future profiles.
        if record.get("status") == "unreadable" and "hypotheses" in record:
            hypotheses = record["hypotheses"]
            if not isinstance(hypotheses, list) or hypotheses:
                raise CanonicalizationError(
                    f"{record_path}: unreadable records must not carry hypotheses"
                )

        _assert_semantic_value(record, record_path)

    return normalized


def semantic_state(document: Any) -> dict[str, Any]:
    """Return the normalized semantic value represented by a valid document."""

    if not isinstance(document, dict):
        raise CanonicalizationError("document must be a JSON object")
    unknown = set(document) - _TOP_ALLOWED
    if unknown:
        raise CanonicalizationError(f"unknown top-level fields: {sorted(unknown)}")
    if not isinstance(document.get("kelp_version"), str):
        raise CanonicalizationError("kelp_version must be a string")
    profile = document.get("profile")
    if profile not in (None, "core"):
        raise CanonicalizationError("only the core profile is canonicalizable")

    # F1: metadata and profile are not part of the semantic state.
    state: dict[str, Any] = {"kelp_version": document["kelp_version"]}

    global_ids: set[str] = set()
    for name in _SECTIONS:
        records = _normalize_section(name, document.get(name))
        for record in records:
            record_id = record["id"]
            if record_id in global_ids:
                raise CanonicalizationError(f"duplicate global id {record_id!r}")
            global_ids.add(record_id)
        state[name] = records

    _assert_semantic_value(state, "$")
    return state


def _jcs(value: Any) -> str:
    if value is None:
        raise CanonicalizationError("null is not part of the canonical profile")
    if isinstance(value, bool):
        return "true" if value else "false"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        raise CanonicalizationError("floating-point numbers are forbidden by C7")
    if isinstance(value, str):
        return json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    if isinstance(value, list):
        return "[" + ",".join(_jcs(item) for item in value) + "]"
    if isinstance(value, dict):
        keys = sorted(value, key=_utf16_key)
        members = (
            json.dumps(key, ensure_ascii=False) + ":" + _jcs(value[key]) for key in keys
        )
        return "{" + ",".join(members) + "}"
    raise CanonicalizationError(f"unsupported canonical value: {type(value).__name__}")


def canonical_text(document: Any) -> str:
    """Serialize a document with RFC 8785-style JCS."""

    return _jcs(semantic_state(document))


def canonical_bytes(document: Any) -> bytes:
    """Return canonical UTF-8 bytes without BOM."""

    return canonical_text(document).encode("utf-8")


def sem(document: Any) -> dict[str, Any]:
    """Profile-level semantic value used by A15."""

    return semantic_state(document)


def canon(document: Any) -> bytes:
    """Profile-level canonical bytes used by A15."""

    return canonical_bytes(document)
