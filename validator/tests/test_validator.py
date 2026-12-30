# SPDX-License-Identifier: Apache-2.0
"""Unit tests for the KELP/JSON-0.1 validator MVP."""

from __future__ import annotations

import copy
import json
import unittest
from pathlib import Path

from kelp_validator import validate_document

ROOT = Path(__file__).resolve().parents[1]
EXAMPLES = ROOT / "examples"


def load(name: str) -> dict:
    return json.loads((EXAMPLES / name).read_text(encoding="utf-8"))


def codes(report) -> set[str]:
    return {diagnostic.code for diagnostic in report.diagnostics}


class ValidFixturesTest(unittest.TestCase):
    def test_scan_fixture_is_valid(self) -> None:
        report = validate_document(load("valid_scan.json"))
        self.assertTrue(report.valid, [d.as_dict() for d in report.diagnostics])

    def test_telemetry_fixture_is_valid(self) -> None:
        report = validate_document(load("valid_telemetry.json"))
        self.assertTrue(report.valid, [d.as_dict() for d in report.diagnostics])

    def test_scan_and_telemetry_use_the_same_check_surface(self) -> None:
        scan = validate_document(load("valid_scan.json"))
        telemetry = validate_document(load("valid_telemetry.json"))
        self.assertEqual(scan.coverage["profile"], "KELP/JSON-0.1")
        self.assertEqual(scan.coverage, telemetry.coverage)
        self.assertEqual(set(scan.coverage["wf"]), set(telemetry.coverage["wf"]))

    def test_invalid_marker_fixture_is_rejected(self) -> None:
        report = validate_document(load("invalid_marker.json"))
        self.assertFalse(report.valid)
        self.assertIn("WF5_MARKER", codes(report))


class SemanticNegativeTest(unittest.TestCase):
    def test_missing_coverage(self) -> None:
        doc = load("valid_scan.json")
        for address in doc["addresses"]:
            if address["id"] == "a:all":
                address["expand"] = ["r:page5", "r:page5-hole"]
        for region in doc["regions"]:
            if region["id"] == "r:page5-text":
                region["status"] = "unreadable"
        doc["views"][0]["addresses"] = [
            entry for entry in doc["views"][0]["addresses"] if entry["address"] != "a:page5-text"
        ]
        report = validate_document(doc)
        self.assertIn("WF1_COVERAGE", codes(report))

    def test_partial_without_unreadable_part(self) -> None:
        doc = load("valid_scan.json")
        for region in doc["regions"]:
            if region["id"] == "r:page5-hole":
                region.pop("part_of", None)
        report = validate_document(doc)
        self.assertIn("WF1_PARTIAL", codes(report))

    def test_budget_exceeded(self) -> None:
        doc = load("valid_scan.json")
        doc["views"][0]["budget"] = 50
        report = validate_document(doc)
        self.assertIn("WF2_BUDGET", codes(report))

    def test_individual_address_must_be_singleton(self) -> None:
        doc = load("valid_scan.json")
        for address in doc["addresses"]:
            if address["id"] == "a:page5":
                address["expand"] = ["r:page5", "r:page5-hole"]
        report = validate_document(doc)
        self.assertIn("WF2_INDIVIDUAL_ADDRESS", codes(report))

    def test_claim_used_as_tool_record_is_rejected(self) -> None:
        doc = load("valid_scan.json")
        doc["claims"][0]["producer"] = "tool"
        doc["claims"][0]["layer"] = "0"
        report = validate_document(doc)
        self.assertIn("WF3_SORT", codes(report))

    def test_tool_record_in_model_layer_is_rejected(self) -> None:
        doc = load("valid_scan.json")
        doc["claims"][0]["producer"] = "tool"
        doc["claims"][0]["layer"] = "A"
        report = validate_document(doc)
        self.assertIn("WF3_LAYER", codes(report))

    def test_confidence_above_cap(self) -> None:
        doc = load("valid_scan.json")
        doc["claims"][0]["cf"] = 800
        report = validate_document(doc)
        self.assertIn("WF4_CF", codes(report))

    def test_empty_basis_cannot_have_positive_confidence(self) -> None:
        doc = load("valid_scan.json")
        doc["claims"][0]["basis"] = []
        doc["claims"][0]["cf"] = 700
        report = validate_document(doc)
        self.assertIn("WF4_EMPTY_BASIS", codes(report))

    def test_grounded_claim_requires_delivered_src(self) -> None:
        doc = load("valid_scan.json")
        for entry in doc["views"][0]["addresses"]:
            if entry["address"] == "a:all":
                entry["delivered"] = False
        report = validate_document(doc)
        self.assertIn("WF4_GROUNDED_DELIVERY", codes(report))

    def test_failed_check_needs_blocking_defect(self) -> None:
        doc = load("valid_scan.json")
        doc["observations"][0]["checks"][0]["result"] = "fail"
        report = validate_document(doc)
        self.assertIn("WF7_CHECK_FAIL_BLOCK", codes(report))

    def test_read_bytes_mismatch(self) -> None:
        doc = load("valid_scan.json")
        for entry in doc["views"][0]["addresses"]:
            if entry["address"] == "a:page5-text":
                entry["bytes"] = "WFhY"  # "XXX"
        report = validate_document(doc)
        self.assertIn("WF8_BYTES", codes(report))

    def test_read_bytes_missing(self) -> None:
        doc = load("valid_scan.json")
        for entry in doc["views"][0]["addresses"]:
            if entry["address"] == "a:page5-text":
                entry.pop("bytes", None)
        report = validate_document(doc)
        self.assertIn("WF8_MISSING_BYTES", codes(report))

    def test_marker_lost_in_answer(self) -> None:
        doc = load("valid_scan.json")
        doc["claims"][0]["marks"] = ["partial"]
        report = validate_document(doc)
        self.assertIn("WF5_MARKER_INHERITANCE", codes(report))

    def test_region_pin_must_match_observation_pin(self) -> None:
        doc = load("valid_scan.json")
        doc["pins"].append(
            {
                "id": "pin:scan-2",
                "source": "src:scan",
                "state": {"sha256": "1111111111111111111111111111111111111111111111111111111111111111"},
            }
        )
        for region in doc["regions"]:
            if region["id"] == "r:page5-text":
                region["pin"] = "pin:scan-2"
        report = validate_document(doc)
        self.assertIn("WF6_REGION_PIN", codes(report))

    def test_grounded_claim_is_blocked_by_blocking_defect(self) -> None:
        doc = load("valid_scan.json")
        doc["defects"][0]["severity"] = "blocking"
        doc["claims"][0]["cf"] = 500
        report = validate_document(doc)
        self.assertIn("WF4_GROUNDED_BLOCK", codes(report))

    def test_grounded_claim_cannot_depend_on_claim(self) -> None:
        doc = load("valid_scan.json")
        doc["claims"].append(
            {
                "id": "c:derived",
                "producer": "model",
                "layer": "A",
                "basis": ["c:summary"],
                "src": ["a:all"],
                "cf": 0,
                "status": "grounded",
                "marks": [],
                "view": "v:model",
            }
        )
        report = validate_document(doc)
        self.assertIn("WF4_GROUNDED_BASIS", codes(report))


class StructuralNegativeTest(unittest.TestCase):
    def test_missing_version_is_structural_error(self) -> None:
        doc = load("valid_scan.json")
        del doc["kelp_version"]
        report = validate_document(doc)
        self.assertFalse(report.valid)
        self.assertIn("SCHEMA_MISSING_FIELD", codes(report))

    def test_unknown_reference_is_structural_error(self) -> None:
        doc = load("valid_scan.json")
        doc["views"][0]["answer"] = ["c:missing"]
        report = validate_document(doc)
        self.assertFalse(report.valid)
        self.assertIn("SCHEMA_BAD_REF", codes(report))

    def test_schema_artifact_is_json(self) -> None:
        schema = json.loads((ROOT / "schema" / "kelp-0.1.schema.json").read_text(encoding="utf-8"))
        self.assertEqual(schema["$defs"]["kelp_document"]["properties"]["kelp_version"]["const"], "0.1")


if __name__ == "__main__":
    unittest.main()
