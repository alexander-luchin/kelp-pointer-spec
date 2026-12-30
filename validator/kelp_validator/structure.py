# SPDX-License-Identifier: Apache-2.0
"""Structural validation and indexing for KELP/JSON-0.1."""

from __future__ import annotations

import base64
import binascii
from dataclasses import dataclass
from typing import Any

from .diagnostics import Diagnostic

TOP_REQUIRED = (
    "kelp_version",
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
TOP_ALLOWED = set(TOP_REQUIRED) | {"profile", "metadata"}

SECTION_KEYS = (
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

PRODUCERS = {"tool", "model"}
LAYERS = {"0", "E", "A"}
STATUSES = {"read", "partial", "unreadable"}
CLAIM_STATUSES = {"grounded", "derived", "ungrounded"}
SEVERITIES = {"info", "warn", "blocking", "fatal"}
CHECK_RESULTS = {"pass", "fail"}


@dataclass
class Index:
    """Maps and derived sets used by the semantic checks."""

    doc: dict[str, Any]
    sources: dict[str, dict[str, Any]]
    pins: dict[str, dict[str, Any]]
    regions: dict[str, dict[str, Any]]
    addresses: dict[str, dict[str, Any]]
    hypotheses: dict[str, dict[str, Any]]
    observations: dict[str, dict[str, Any]]
    defects: dict[str, dict[str, Any]]
    claims: dict[str, dict[str, Any]]
    views: dict[str, dict[str, Any]]
    checks: dict[str, dict[str, Any]]
    paths: dict[str, str]
    address_expand: dict[str, frozenset[str]]
    region_markers: dict[str, frozenset[str]]
    region_parent: dict[str, str | None]
    pin_regions: dict[str, frozenset[str]]
    view_addresses: dict[str, dict[str, dict[str, Any]]]
    view_answer: dict[str, frozenset[str]]
    view_bytes: dict[str, dict[str, bytes]]
    obs_hypotheses: dict[str, frozenset[str]]
    obs_checks: dict[str, tuple[tuple[str, str], ...]]
    claim_basis: dict[str, frozenset[str]]
    claim_src: dict[str, frozenset[str]]
    claim_marks: dict[str, frozenset[str]]
    defect_scope: dict[str, frozenset[str]]
    check_scope: dict[str, frozenset[str]]
    source_bytes: dict[str, bytes]


def _err(
    diags: list[Diagnostic],
    code: str,
    path: str,
    message: str,
) -> None:
    diags.append(Diagnostic(code=code, message=message, check="SCHEMA", path=path))


def _check_keys(
    obj: dict[str, Any],
    required: tuple[str, ...],
    allowed: set[str],
    path: str,
    diags: list[Diagnostic],
) -> None:
    for key in required:
        if key not in obj:
            _err(diags, "SCHEMA_MISSING_FIELD", f"{path}.{key}", f"missing required field {key!r}")
    for key in obj:
        if key not in allowed:
            _err(diags, "SCHEMA_UNKNOWN_FIELD", f"{path}.{key}", f"unknown field {key!r}")


def _get_str(
    obj: dict[str, Any],
    key: str,
    path: str,
    diags: list[Diagnostic],
    *,
    nonempty: bool = False,
) -> str | None:
    if key not in obj:
        return None
    value = obj[key]
    if not isinstance(value, str):
        _err(diags, "SCHEMA_TYPE", f"{path}.{key}", f"{key!r} must be a string")
        return None
    if nonempty and not value:
        _err(diags, "SCHEMA_VALUE", f"{path}.{key}", f"{key!r} must not be empty")
        return None
    return value


def _get_int(
    obj: dict[str, Any],
    key: str,
    path: str,
    diags: list[Diagnostic],
    *,
    minimum: int | None = None,
    maximum: int | None = None,
) -> int | None:
    if key not in obj:
        return None
    value = obj[key]
    if isinstance(value, bool) or not isinstance(value, int):
        _err(diags, "SCHEMA_TYPE", f"{path}.{key}", f"{key!r} must be an integer")
        return None
    if minimum is not None and value < minimum:
        _err(diags, "SCHEMA_RANGE", f"{path}.{key}", f"{key!r} must be >= {minimum}")
        return None
    if maximum is not None and value > maximum:
        _err(diags, "SCHEMA_RANGE", f"{path}.{key}", f"{key!r} must be <= {maximum}")
        return None
    return value


def _get_bool(
    obj: dict[str, Any],
    key: str,
    path: str,
    diags: list[Diagnostic],
) -> bool | None:
    if key not in obj:
        return None
    value = obj[key]
    if not isinstance(value, bool):
        _err(diags, "SCHEMA_TYPE", f"{path}.{key}", f"{key!r} must be a boolean")
        return None
    return value


def _get_enum(
    obj: dict[str, Any],
    key: str,
    allowed: set[str],
    path: str,
    diags: list[Diagnostic],
) -> str | None:
    value = _get_str(obj, key, path, diags, nonempty=True)
    if value is not None and value not in allowed:
        _err(
            diags,
            "SCHEMA_ENUM",
            f"{path}.{key}",
            f"{key!r} must be one of {sorted(allowed)}",
        )
        return None
    return value


def _get_dict(
    obj: dict[str, Any],
    key: str,
    path: str,
    diags: list[Diagnostic],
) -> dict[str, Any] | None:
    if key not in obj:
        return None
    value = obj[key]
    if not isinstance(value, dict):
        _err(diags, "SCHEMA_TYPE", f"{path}.{key}", f"{key!r} must be an object")
        return None
    return value


def _get_list(
    obj: dict[str, Any],
    key: str,
    path: str,
    diags: list[Diagnostic],
) -> list[Any] | None:
    if key not in obj:
        return None
    value = obj[key]
    if not isinstance(value, list):
        _err(diags, "SCHEMA_TYPE", f"{path}.{key}", f"{key!r} must be an array")
        return None
    return value


def _get_str_list(
    obj: dict[str, Any],
    key: str,
    path: str,
    diags: list[Diagnostic],
    *,
    unique: bool = True,
) -> list[str]:
    values = _get_list(obj, key, path, diags)
    if values is None:
        return []
    result: list[str] = []
    seen: set[str] = set()
    for position, value in enumerate(values):
        item_path = f"{path}.{key}[{position}]"
        if not isinstance(value, str):
            _err(diags, "SCHEMA_TYPE", item_path, "array item must be a string")
            continue
        if unique and value in seen:
            _err(diags, "SCHEMA_DUPLICATE_ITEM", item_path, f"duplicate item {value!r}")
            continue
        seen.add(value)
        result.append(value)
    return result


def _decode_b64(values: dict[str, Any], key: str, path: str, diags: list[Diagnostic]) -> bytes | None:
    value = values.get(key)
    if not isinstance(value, str):
        return None
    try:
        return base64.b64decode(value, validate=True)
    except (ValueError, binascii.Error):
        _err(diags, "SCHEMA_BAD_BASE64", f"{path}.{key}", "value is not valid base64")
        return None


def _register(
    seen: dict[str, str],
    paths: dict[str, str],
    obj_id: str | None,
    section: str,
    path: str,
    diags: list[Diagnostic],
) -> bool:
    if obj_id is None:
        return False
    if obj_id in seen:
        _err(
            diags,
            "SCHEMA_DUPLICATE_ID",
            f"{path}.id",
            f"id {obj_id!r} is already used in {seen[obj_id]}",
        )
        return False
    seen[obj_id] = section
    paths[obj_id] = path
    return True


def validate_structure(doc: Any) -> tuple[list[Diagnostic], Index | None]:
    """Validate shape, types, uniqueness and references.

    Semantic checks are run only after this function returns an ``Index``.
    The function intentionally stops at schema errors so later checks never
    have to defend against malformed objects.
    """

    diags: list[Diagnostic] = []
    if not isinstance(doc, dict):
        _err(diags, "SCHEMA_TOP_LEVEL", "$", "document must be a JSON object")
        return diags, None

    _check_keys(doc, TOP_REQUIRED, TOP_ALLOWED, "$", diags)
    version = _get_str(doc, "kelp_version", "$", diags, nonempty=True)
    if version is not None and version != "0.1":
        _err(diags, "SCHEMA_VERSION", "$.kelp_version", "kelp_version must be '0.1'")
    profile = _get_str(doc, "profile", "$", diags)
    if profile is not None and profile != "core":
        _err(diags, "SCHEMA_PROFILE", "$.profile", "profile must be 'core'")
    metadata = _get_dict(doc, "metadata", "$", diags)
    _ = metadata

    sections: dict[str, list[Any]] = {}
    for section in SECTION_KEYS:
        values = _get_list(doc, section, "$", diags)
        sections[section] = values or []

    seen: dict[str, str] = {}
    paths: dict[str, str] = {}
    index = Index(
        doc=doc,
        sources={},
        pins={},
        regions={},
        addresses={},
        hypotheses={},
        observations={},
        defects={},
        claims={},
        views={},
        checks={},
        paths=paths,
        address_expand={},
        region_markers={},
        region_parent={},
        pin_regions={},
        view_addresses={},
        view_answer={},
        view_bytes={},
        obs_hypotheses={},
        obs_checks={},
        claim_basis={},
        claim_src={},
        claim_marks={},
        defect_scope={},
        check_scope={},
        source_bytes={},
    )

    # sources
    for position, obj in enumerate(sections["sources"]):
        path = f"$.sources[{position}]"
        if not isinstance(obj, dict):
            _err(diags, "SCHEMA_TYPE", path, "source must be an object")
            continue
        _check_keys(obj, ("id",), {"id", "description"}, path, diags)
        obj_id = _get_str(obj, "id", path, diags, nonempty=True)
        _get_str(obj, "description", path, diags)
        if _register(seen, paths, obj_id, "sources", path, diags):
            assert obj_id is not None
            index.sources[obj_id] = obj

    # pins
    for position, obj in enumerate(sections["pins"]):
        path = f"$.pins[{position}]"
        if not isinstance(obj, dict):
            _err(diags, "SCHEMA_TYPE", path, "pin must be an object")
            continue
        _check_keys(obj, ("id", "source", "state"), {"id", "source", "state"}, path, diags)
        obj_id = _get_str(obj, "id", path, diags, nonempty=True)
        _get_str(obj, "source", path, diags, nonempty=True)
        _get_dict(obj, "state", path, diags)
        if _register(seen, paths, obj_id, "pins", path, diags):
            assert obj_id is not None
            index.pins[obj_id] = obj

    # regions
    for position, obj in enumerate(sections["regions"]):
        path = f"$.regions[{position}]"
        if not isinstance(obj, dict):
            _err(diags, "SCHEMA_TYPE", path, "region must be an object")
            continue
        _check_keys(
            obj,
            ("id", "pin", "obs", "addr", "status", "source_bytes", "markers"),
            {"id", "pin", "obs", "addr", "status", "source_bytes", "markers", "part_of"},
            path,
            diags,
        )
        obj_id = _get_str(obj, "id", path, diags, nonempty=True)
        _get_str(obj, "pin", path, diags, nonempty=True)
        _get_str(obj, "obs", path, diags, nonempty=True)
        _get_str(obj, "addr", path, diags, nonempty=True)
        _get_enum(obj, "status", STATUSES, path, diags)
        _get_str(obj, "source_bytes", path, diags, nonempty=False)
        _get_str_list(obj, "markers", path, diags)
        _get_str(obj, "part_of", path, diags, nonempty=True)
        _decode_b64(obj, "source_bytes", path, diags)
        if _register(seen, paths, obj_id, "regions", path, diags):
            assert obj_id is not None
            index.regions[obj_id] = obj

    # addresses
    for position, obj in enumerate(sections["addresses"]):
        path = f"$.addresses[{position}]"
        if not isinstance(obj, dict):
            _err(diags, "SCHEMA_TYPE", path, "address must be an object")
            continue
        _check_keys(obj, ("id", "expand"), {"id", "expand"}, path, diags)
        obj_id = _get_str(obj, "id", path, diags, nonempty=True)
        _get_str_list(obj, "expand", path, diags)
        if _register(seen, paths, obj_id, "addresses", path, diags):
            assert obj_id is not None
            index.addresses[obj_id] = obj

    # hypotheses
    for position, obj in enumerate(sections["hypotheses"]):
        path = f"$.hypotheses[{position}]"
        if not isinstance(obj, dict):
            _err(diags, "SCHEMA_TYPE", path, "hypothesis must be an object")
            continue
        _check_keys(obj, ("id", "cf", "producer", "layer"), {"id", "cf", "producer", "layer"}, path, diags)
        obj_id = _get_str(obj, "id", path, diags, nonempty=True)
        _get_int(obj, "cf", path, diags, minimum=0, maximum=1000)
        _get_enum(obj, "producer", PRODUCERS, path, diags)
        _get_enum(obj, "layer", LAYERS, path, diags)
        if _register(seen, paths, obj_id, "hypotheses", path, diags):
            assert obj_id is not None
            index.hypotheses[obj_id] = obj

    # observations
    for position, obj in enumerate(sections["observations"]):
        path = f"$.observations[{position}]"
        if not isinstance(obj, dict):
            _err(diags, "SCHEMA_TYPE", path, "observation must be an object")
            continue
        _check_keys(
            obj,
            ("id", "pin", "producer", "layer", "hypotheses", "checks"),
            {"id", "pin", "producer", "layer", "hypotheses", "checks"},
            path,
            diags,
        )
        obj_id = _get_str(obj, "id", path, diags, nonempty=True)
        _get_str(obj, "pin", path, diags, nonempty=True)
        _get_enum(obj, "producer", PRODUCERS, path, diags)
        _get_enum(obj, "layer", LAYERS, path, diags)
        _get_str_list(obj, "hypotheses", path, diags)
        checks = _get_list(obj, "checks", path, diags)
        if checks is not None:
            used_checks: set[str] = set()
            for check_position, check in enumerate(checks):
                check_path = f"{path}.checks[{check_position}]"
                if not isinstance(check, dict):
                    _err(diags, "SCHEMA_TYPE", check_path, "check result must be an object")
                    continue
                _check_keys(check, ("check", "result"), {"check", "result"}, check_path, diags)
                check_id = _get_str(check, "check", check_path, diags, nonempty=True)
                _get_enum(check, "result", CHECK_RESULTS, check_path, diags)
                if check_id is not None:
                    if check_id in used_checks:
                        _err(
                            diags,
                            "SCHEMA_DUPLICATE_ITEM",
                            f"{check_path}.check",
                            f"duplicate check result for {check_id!r}",
                        )
                    used_checks.add(check_id)
        if _register(seen, paths, obj_id, "observations", path, diags):
            assert obj_id is not None
            index.observations[obj_id] = obj

    # defects
    for position, obj in enumerate(sections["defects"]):
        path = f"$.defects[{position}]"
        if not isinstance(obj, dict):
            _err(diags, "SCHEMA_TYPE", path, "defect must be an object")
            continue
        _check_keys(
            obj,
            ("id", "obs", "severity", "scope", "producer", "layer"),
            {"id", "obs", "severity", "scope", "producer", "layer"},
            path,
            diags,
        )
        obj_id = _get_str(obj, "id", path, diags, nonempty=True)
        _get_str(obj, "obs", path, diags, nonempty=True)
        _get_enum(obj, "severity", SEVERITIES, path, diags)
        _get_str_list(obj, "scope", path, diags)
        _get_enum(obj, "producer", PRODUCERS, path, diags)
        _get_enum(obj, "layer", LAYERS, path, diags)
        if _register(seen, paths, obj_id, "defects", path, diags):
            assert obj_id is not None
            index.defects[obj_id] = obj

    # claims
    for position, obj in enumerate(sections["claims"]):
        path = f"$.claims[{position}]"
        if not isinstance(obj, dict):
            _err(diags, "SCHEMA_TYPE", path, "claim must be an object")
            continue
        _check_keys(
            obj,
            ("id", "producer", "layer", "basis", "src", "cf", "status", "marks", "view"),
            {"id", "producer", "layer", "basis", "src", "cf", "status", "marks", "view"},
            path,
            diags,
        )
        obj_id = _get_str(obj, "id", path, diags, nonempty=True)
        _get_enum(obj, "producer", PRODUCERS, path, diags)
        _get_enum(obj, "layer", LAYERS, path, diags)
        _get_str_list(obj, "basis", path, diags)
        _get_str_list(obj, "src", path, diags)
        _get_int(obj, "cf", path, diags, minimum=0, maximum=1000)
        _get_enum(obj, "status", CLAIM_STATUSES, path, diags)
        _get_str_list(obj, "marks", path, diags)
        _get_str(obj, "view", path, diags, nonempty=True)
        if _register(seen, paths, obj_id, "claims", path, diags):
            assert obj_id is not None
            index.claims[obj_id] = obj

    # views
    for position, obj in enumerate(sections["views"]):
        path = f"$.views[{position}]"
        if not isinstance(obj, dict):
            _err(diags, "SCHEMA_TYPE", path, "view must be an object")
            continue
        _check_keys(
            obj,
            ("id", "pin", "budget", "cost", "addresses", "answer"),
            {"id", "pin", "budget", "cost", "addresses", "answer"},
            path,
            diags,
        )
        obj_id = _get_str(obj, "id", path, diags, nonempty=True)
        _get_str(obj, "pin", path, diags, nonempty=True)
        _get_int(obj, "budget", path, diags, minimum=0)
        _get_int(obj, "cost", path, diags, minimum=0)
        _get_str_list(obj, "answer", path, diags)
        addresses = _get_list(obj, "addresses", path, diags)
        if addresses is not None:
            used_addresses: set[str] = set()
            for address_position, entry in enumerate(addresses):
                entry_path = f"{path}.addresses[{address_position}]"
                if not isinstance(entry, dict):
                    _err(diags, "SCHEMA_TYPE", entry_path, "view address entry must be an object")
                    continue
                _check_keys(
                    entry,
                    ("address", "delivered", "marks", "enumerated"),
                    {"address", "delivered", "marks", "enumerated", "bytes"},
                    entry_path,
                    diags,
                )
                address_id = _get_str(entry, "address", entry_path, diags, nonempty=True)
                _get_bool(entry, "delivered", entry_path, diags)
                _get_str_list(entry, "marks", entry_path, diags)
                _get_str_list(entry, "enumerated", entry_path, diags)
                _get_str(entry, "bytes", entry_path, diags, nonempty=False)
                _decode_b64(entry, "bytes", entry_path, diags)
                if address_id is not None:
                    if address_id in used_addresses:
                        _err(
                            diags,
                            "SCHEMA_DUPLICATE_ITEM",
                            f"{entry_path}.address",
                            f"duplicate view address {address_id!r}",
                        )
                    used_addresses.add(address_id)
        if _register(seen, paths, obj_id, "views", path, diags):
            assert obj_id is not None
            index.views[obj_id] = obj

    # checks
    for position, obj in enumerate(sections["checks"]):
        path = f"$.checks[{position}]"
        if not isinstance(obj, dict):
            _err(diags, "SCHEMA_TYPE", path, "check must be an object")
            continue
        _check_keys(obj, ("id", "scope"), {"id", "scope"}, path, diags)
        obj_id = _get_str(obj, "id", path, diags, nonempty=True)
        _get_str_list(obj, "scope", path, diags)
        if _register(seen, paths, obj_id, "checks", path, diags):
            assert obj_id is not None
            index.checks[obj_id] = obj

    if diags:
        return diags, None

    # References are checked only after all objects have valid ids.
    for pin_id, pin in index.pins.items():
        if pin["source"] not in index.sources:
            _err(diags, "SCHEMA_BAD_REF", f"{paths[pin_id]}.source", f"unknown source {pin['source']!r}")

    for region_id, region in index.regions.items():
        if region["pin"] not in index.pins:
            _err(diags, "SCHEMA_BAD_REF", f"{paths[region_id]}.pin", f"unknown pin {region['pin']!r}")
        if region["obs"] not in index.observations:
            _err(diags, "SCHEMA_BAD_REF", f"{paths[region_id]}.obs", f"unknown observation {region['obs']!r}")
        if region["addr"] not in index.addresses:
            _err(diags, "SCHEMA_BAD_REF", f"{paths[region_id]}.addr", f"unknown address {region['addr']!r}")
        if "part_of" in region and region["part_of"] not in index.regions:
            _err(diags, "SCHEMA_BAD_REF", f"{paths[region_id]}.part_of", f"unknown region {region['part_of']!r}")

    for address_id, address in index.addresses.items():
        for position, region_id in enumerate(address["expand"]):
            if region_id not in index.regions:
                _err(
                    diags,
                    "SCHEMA_BAD_REF",
                    f"{paths[address_id]}.expand[{position}]",
                    f"unknown region {region_id!r}",
                )

    for obs_id, obs in index.observations.items():
        if obs["pin"] not in index.pins:
            _err(diags, "SCHEMA_BAD_REF", f"{paths[obs_id]}.pin", f"unknown pin {obs['pin']!r}")
        for position, hypothesis_id in enumerate(obs["hypotheses"]):
            if hypothesis_id not in index.hypotheses:
                _err(
                    diags,
                    "SCHEMA_BAD_REF",
                    f"{paths[obs_id]}.hypotheses[{position}]",
                    f"unknown hypothesis {hypothesis_id!r}",
                )
        for position, check in enumerate(obs["checks"]):
            if check["check"] not in index.checks:
                _err(
                    diags,
                    "SCHEMA_BAD_REF",
                    f"{paths[obs_id]}.checks[{position}].check",
                    f"unknown check {check['check']!r}",
                )

    for defect_id, defect in index.defects.items():
        if defect["obs"] not in index.observations:
            _err(diags, "SCHEMA_BAD_REF", f"{paths[defect_id]}.obs", f"unknown observation {defect['obs']!r}")
        for position, address_id in enumerate(defect["scope"]):
            if address_id not in index.addresses:
                _err(
                    diags,
                    "SCHEMA_BAD_REF",
                    f"{paths[defect_id]}.scope[{position}]",
                    f"unknown address {address_id!r}",
                )

    for claim_id, claim in index.claims.items():
        for position, record_id in enumerate(claim["basis"]):
            if record_id not in index.observations and record_id not in index.claims:
                _err(
                    diags,
                    "SCHEMA_BAD_REF",
                    f"{paths[claim_id]}.basis[{position}]",
                    f"unknown observation or claim {record_id!r}",
                )
        for position, address_id in enumerate(claim["src"]):
            if address_id not in index.addresses:
                _err(
                    diags,
                    "SCHEMA_BAD_REF",
                    f"{paths[claim_id]}.src[{position}]",
                    f"unknown address {address_id!r}",
                )
        if claim["view"] not in index.views:
            _err(diags, "SCHEMA_BAD_REF", f"{paths[claim_id]}.view", f"unknown view {claim['view']!r}")

    for view_id, view in index.views.items():
        if view["pin"] not in index.pins:
            _err(diags, "SCHEMA_BAD_REF", f"{paths[view_id]}.pin", f"unknown pin {view['pin']!r}")
        for position, entry in enumerate(view["addresses"]):
            if entry["address"] not in index.addresses:
                _err(
                    diags,
                    "SCHEMA_BAD_REF",
                    f"{paths[view_id]}.addresses[{position}].address",
                    f"unknown address {entry['address']!r}",
                )
        for position, claim_id in enumerate(view["answer"]):
            if claim_id not in index.claims:
                _err(
                    diags,
                    "SCHEMA_BAD_REF",
                    f"{paths[view_id]}.answer[{position}]",
                    f"unknown claim {claim_id!r}",
                )

    for check_id, check in index.checks.items():
        for position, address_id in enumerate(check["scope"]):
            if address_id not in index.addresses:
                _err(
                    diags,
                    "SCHEMA_BAD_REF",
                    f"{paths[check_id]}.scope[{position}]",
                    f"unknown address {address_id!r}",
                )

    # part_of must be acyclic: r' cannot be a proper part of itself.
    for region_id, region in index.regions.items():
        seen_chain: set[str] = set()
        current: str | None = region_id
        while current is not None:
            if current in seen_chain:
                _err(
                    diags,
                    "SCHEMA_CYCLE",
                    f"{paths[region_id]}.part_of",
                    f"part_of cycle involving {current!r}",
                )
                break
            seen_chain.add(current)
            current = index.regions[current].get("part_of")

    if diags:
        return diags, None

    # Derived index views.
    index.paths = paths
    index.address_expand = {
        address_id: frozenset(address["expand"]) for address_id, address in index.addresses.items()
    }
    index.region_markers = {
        region_id: frozenset(region["markers"]) for region_id, region in index.regions.items()
    }
    index.region_parent = {
        region_id: region.get("part_of") for region_id, region in index.regions.items()
    }
    pin_regions: dict[str, set[str]] = {}
    for region_id, region in index.regions.items():
        pin_regions.setdefault(region["pin"], set()).add(region_id)
    index.pin_regions = {pin_id: frozenset(region_ids) for pin_id, region_ids in pin_regions.items()}
    index.view_addresses = {
        view_id: {entry["address"]: entry for entry in view["addresses"]}
        for view_id, view in index.views.items()
    }
    index.view_answer = {view_id: frozenset(view["answer"]) for view_id, view in index.views.items()}
    index.view_bytes = {
        view_id: {
            entry["address"]: base64.b64decode(entry["bytes"])
            for entry in view["addresses"]
            if "bytes" in entry
        }
        for view_id, view in index.views.items()
    }
    index.obs_hypotheses = {
        obs_id: frozenset(obs["hypotheses"]) for obs_id, obs in index.observations.items()
    }
    index.obs_checks = {
        obs_id: tuple((entry["check"], entry["result"]) for entry in obs["checks"])
        for obs_id, obs in index.observations.items()
    }
    index.claim_basis = {
        claim_id: frozenset(claim["basis"]) for claim_id, claim in index.claims.items()
    }
    index.claim_src = {claim_id: frozenset(claim["src"]) for claim_id, claim in index.claims.items()}
    index.claim_marks = {
        claim_id: frozenset(claim["marks"]) for claim_id, claim in index.claims.items()
    }
    index.defect_scope = {
        defect_id: frozenset(defect["scope"]) for defect_id, defect in index.defects.items()
    }
    index.check_scope = {
        check_id: frozenset(check["scope"]) for check_id, check in index.checks.items()
    }
    index.source_bytes = {
        region_id: base64.b64decode(region["source_bytes"])
        for region_id, region in index.regions.items()
    }
    return [], index
