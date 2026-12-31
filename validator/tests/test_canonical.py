# SPDX-License-Identifier: Apache-2.0
"""Tests for the A15 canonical JSON profile (ADR-0002)."""

from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from kelp_validator import (
    CanonicalizationError,
    canonical_bytes,
    canonical_text,
    validate_document,
)

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def load(name: str) -> dict:
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


def reverse_all_semantic_arrays(doc: dict) -> dict:
    changed = copy.deepcopy(doc)
    for section in (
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
    ):
        changed[section].reverse()
    for address in changed["addresses"]:
        address["expand"].reverse()
    for region in changed["regions"]:
        region["markers"].reverse()
    for observation in changed["observations"]:
        observation["hypotheses"].reverse()
        observation["checks"].reverse()
    for defect in changed["defects"]:
        defect["scope"].reverse()
    for claim in changed["claims"]:
        for key in ("basis", "src", "marks"):
            claim[key].reverse()
    for view in changed["views"]:
        view["addresses"].reverse()
        view["answer"].reverse()
        for address in view["addresses"]:
            address["marks"].reverse()
            address["enumerated"].reverse()
    for check in changed["checks"]:
        check["scope"].reverse()
    return changed


class CanonicalSemanticsTest(unittest.TestCase):
    def test_metadata_is_not_semantic(self) -> None:
        doc = load("valid_scan.json")
        changed = copy.deepcopy(doc)
        changed["metadata"] = {"domain": "something-else", "note": "changed"}
        self.assertEqual(canonical_bytes(doc), canonical_bytes(changed))

    def test_profile_absent_and_core_are_equivalent(self) -> None:
        doc = load("valid_scan.json")
        changed = copy.deepcopy(doc)
        changed.pop("profile", None)
        self.assertEqual(canonical_bytes(doc), canonical_bytes(changed))

    def test_array_order_is_not_semantic(self) -> None:
        doc = load("valid_scan.json")
        changed = reverse_all_semantic_arrays(doc)
        self.assertEqual(canonical_bytes(doc), canonical_bytes(changed))

    def test_canonicalization_is_idempotent(self) -> None:
        doc = load("valid_scan.json")
        first = canonical_bytes(doc)
        second = canonical_bytes(json.loads(first.decode("utf-8")))
        self.assertEqual(first, second)

    def test_canonical_text_is_valid_json(self) -> None:
        doc = load("valid_scan.json")
        parsed = json.loads(canonical_text(doc))
        self.assertEqual(parsed["kelp_version"], "0.1")

    def test_cost_is_semantic_in_the_current_profile(self) -> None:
        doc = load("valid_scan.json")
        changed = copy.deepcopy(doc)
        changed["views"][0]["cost"] += 1
        self.assertNotEqual(canonical_bytes(doc), canonical_bytes(changed))

    def test_unicode_is_not_implicitly_normalized(self) -> None:
        doc = load("valid_scan.json")
        composed = copy.deepcopy(doc)
        decomposed = copy.deepcopy(doc)
        composed["sources"][0]["description"] = "\u00e9"
        decomposed["sources"][0]["description"] = "e\u0301"
        self.assertNotEqual(canonical_bytes(composed), canonical_bytes(decomposed))

    def test_unknown_profile_is_rejected(self) -> None:
        doc = load("valid_scan.json")
        doc["profile"] = "other"
        with self.assertRaises(CanonicalizationError):
            canonical_bytes(doc)

    def test_float_is_rejected(self) -> None:
        doc = load("valid_scan.json")
        doc["views"][0]["budget"] = 50.5
        with self.assertRaises(CanonicalizationError):
            canonical_bytes(doc)

    def test_null_is_rejected(self) -> None:
        doc = load("valid_scan.json")
        doc["sources"][0]["description"] = None
        with self.assertRaises(CanonicalizationError):
            canonical_bytes(doc)

    def test_duplicate_id_is_rejected(self) -> None:
        doc = load("valid_scan.json")
        doc["regions"].append(copy.deepcopy(doc["regions"][0]))
        with self.assertRaises(CanonicalizationError):
            canonical_bytes(doc)

    def test_duplicate_set_element_is_rejected(self) -> None:
        doc = load("valid_scan.json")
        doc["regions"][0]["markers"].append(doc["regions"][0]["markers"][0])
        with self.assertRaises(CanonicalizationError):
            canonical_bytes(doc)

    def test_duplicate_nested_check_is_rejected(self) -> None:
        doc = load("valid_scan.json")
        doc["observations"][0]["checks"].append(
            copy.deepcopy(doc["observations"][0]["checks"][0])
        )
        with self.assertRaises(CanonicalizationError):
            canonical_bytes(doc)

    def test_canonicalization_does_not_change_validation(self) -> None:
        doc = load("valid_scan.json")
        self.assertTrue(validate_document(doc).valid)


class CoverageTest(unittest.TestCase):
    def test_a15_is_reported_as_implemented_in_wf6(self) -> None:
        report = validate_document(load("valid_scan.json"))
        self.assertIn("A15", report.coverage["implemented_axioms"])
        self.assertNotIn("A15", report.coverage["deferred"])
        self.assertIn("A15", report.coverage["wf"]["WF6"]["axioms"])


if __name__ == "__main__":
    unittest.main()
