# SPDX-License-Identifier: Apache-2.0
"""Deterministic semantic checks wf1..wf8 for KELP/JSON-0.1."""

from __future__ import annotations

import json

from .canonical import CanonicalizationError, canonical_bytes
from .diagnostics import ValidationReport
from .structure import Index

# C5 in the anchor profile, instantiated for Val = 0..1000.
SEVERITY_CAP = {
    "info": 1000,
    "warn": 750,
    "blocking": 500,
    "fatal": 0,
}
SEVERITY_BLOCKS = {
    "info": False,
    "warn": False,
    "blocking": True,
    "fatal": True,
}


def _path(index: Index, object_id: str) -> str:
    return index.paths.get(object_id, "$")


def _is_proper_part(index: Index, child_id: str, parent_id: str) -> bool:
    if child_id == parent_id:
        return False
    current = index.region_parent.get(child_id)
    while current is not None:
        if current == parent_id:
            return True
        current = index.region_parent.get(current)
    return False


def _intersects(index: Index, scope: frozenset[str], src: frozenset[str]) -> bool:
    for scope_address in scope:
        scope_expand = index.address_expand.get(scope_address, frozenset())
        if not scope_expand:
            continue
        for src_address in src:
            if scope_expand & index.address_expand.get(src_address, frozenset()):
                return True
    return False


def _obs_star(index: Index, claim_id: str) -> set[str]:
    result: set[str] = set()
    seen: set[str] = set()
    stack = [claim_id]
    while stack:
        current = stack.pop()
        if current in seen:
            continue
        seen.add(current)
        if current in index.observations:
            result.add(current)
            continue
        if current in index.claims:
            for basis_id in index.claim_basis[current]:
                if basis_id in index.observations:
                    result.add(basis_id)
                elif basis_id in index.claims:
                    stack.append(basis_id)
    return result


class _CapCalculator:
    """Compute cap(o) and cap(c) under the reference definitions.

    A claim's cap is the least cap of its basis (0 for an empty basis).
    The formal axiom only requires an upper bound; the profile takes this
    canonical least value so a concrete document has one deterministic cap.
    """

    def __init__(self, index: Index, report: ValidationReport) -> None:
        self.index = index
        self.report = report
        self.memo: dict[str, int] = {}
        self.visiting: set[str] = set()
        self.cycles_reported: set[str] = set()

    def observation(self, observation_id: str) -> int:
        values = [1000]
        for hypothesis_id in self.index.obs_hypotheses[observation_id]:
            values.append(self.index.hypotheses[hypothesis_id]["cf"])
        for defect in self.index.defects.values():
            if defect["obs"] == observation_id:
                values.append(SEVERITY_CAP[defect["severity"]])
        return min(values)

    def claim(self, claim_id: str) -> int:
        if claim_id in self.memo:
            return self.memo[claim_id]
        if claim_id in self.visiting:
            if claim_id not in self.cycles_reported:
                self.cycles_reported.add(claim_id)
                self.report.add(
                    "WF4_BASIS_CYCLE",
                    f"claim {claim_id} is in a cycle of its basis",
                    check="WF4",
                    path=_path(self.index, claim_id),
                    axiom="A12",
                )
            return 0

        self.visiting.add(claim_id)
        basis = self.index.claim_basis[claim_id]
        if not basis:
            value = 0
        else:
            values: list[int] = []
            for basis_id in basis:
                if basis_id in self.index.observations:
                    values.append(self.observation(basis_id))
                elif basis_id in self.index.claims:
                    values.append(self.claim(basis_id))
                else:  # unreachable after structural validation
                    values.append(0)
            value = min(values) if values else 0
        self.visiting.remove(claim_id)
        self.memo[claim_id] = value
        return value


def wf1(index: Index, report: ValidationReport) -> None:
    """Coverage of every region and explicit partiality (A7, A9)."""

    for view_id, view in index.views.items():
        pin = view["pin"]
        regions = index.pin_regions.get(pin, frozenset())
        present = index.view_addresses[view_id]

        covered: set[str] = set()
        for address_id in present:
            covered.update(index.address_expand.get(address_id, frozenset()))
        for region_id in sorted(regions - covered):
            report.add(
                "WF1_COVERAGE",
                f"region {region_id} is not covered by any address present in view {view_id}",
                check="WF1",
                path=_path(index, view_id),
                axiom="A7",
            )

        for region_id in sorted(regions):
            region = index.regions[region_id]
            if region["status"] != "partial":
                continue
            found = False
            for child_id in regions:
                if not _is_proper_part(index, child_id, region_id):
                    continue
                child = index.regions[child_id]
                if child["status"] != "unreadable":
                    continue
                if child["addr"] in present:
                    found = True
                    break
            if not found:
                report.add(
                    "WF1_PARTIAL",
                    f"partial region {region_id} has no unreadable proper part whose address is present in view {view_id}",
                    check="WF1",
                    path=_path(index, view_id),
                    axiom="A9",
                )


def wf2(index: Index, report: ValidationReport) -> None:
    """Finite budget and the finite-profile individual-address rule (A6, A8)."""

    for view_id, view in index.views.items():
        cost = view["cost"]
        budget = view["budget"]
        if cost > budget:
            report.add(
                "WF2_BUDGET",
                f"view {view_id} declares cost {cost} greater than budget {budget}",
                check="WF2",
                path=_path(index, view_id),
                axiom="A6",
            )

    for region_id, region in index.regions.items():
        address_id = region["addr"]
        expansion = index.address_expand.get(address_id, frozenset())
        if expansion != frozenset({region_id}):
            report.add(
                "WF2_INDIVIDUAL_ADDRESS",
                f"addr({region_id}) must expand to exactly {{{region_id}}}; got {sorted(expansion)}",
                check="WF2",
                path=_path(index, region_id),
                axiom="A8",
            )


def _check_record(
    index: Index,
    report: ValidationReport,
    record_id: str,
    record: dict,
    *,
    expected_producer: str,
    expected_layer: str,
    label: str,
) -> None:
    producer = record["producer"]
    layer = record["layer"]
    source_path = _path(index, record_id)

    # A1: exactly one producer.  The enum already prevents both flags; the
    # explicit check makes the requirement visible in a diagnostic.
    if producer not in {"tool", "model"}:
        report.add(
            "WF3_PRODUCER",
            f"{label} {record_id} has no valid single producer",
            check="WF3",
            path=source_path,
            axiom="A1",
        )
        return

    # A2: producer -> layer domain.
    allowed_layers = {"0", "E"} if producer == "tool" else {"A"}
    if layer not in allowed_layers:
        report.add(
            "WF3_LAYER",
            f"{label} {record_id} has producer {producer!r} but layer {layer!r}",
            check="WF3",
            path=source_path,
            axiom="A2",
        )

    # C1: the sort-to-layer mapping chosen by this profile.
    if producer != expected_producer or layer != expected_layer:
        report.add(
            "WF3_SORT",
            f"{label} {record_id} must be produced by {expected_producer!r} in layer {expected_layer!r}",
            check="WF3",
            path=source_path,
            axiom="C1",
        )


def wf3(index: Index, report: ValidationReport) -> None:
    """Producer/layer separation (A1, A2) and the C1 sort profile."""

    for record_id, record in index.observations.items():
        _check_record(
            index,
            report,
            record_id,
            record,
            expected_producer="tool",
            expected_layer="0",
            label="observation",
        )
    for record_id, record in index.hypotheses.items():
        _check_record(
            index,
            report,
            record_id,
            record,
            expected_producer="tool",
            expected_layer="0",
            label="hypothesis",
        )
    for record_id, record in index.defects.items():
        _check_record(
            index,
            report,
            record_id,
            record,
            expected_producer="tool",
            expected_layer="E",
            label="defect",
        )
    for record_id, record in index.claims.items():
        _check_record(
            index,
            report,
            record_id,
            record,
            expected_producer="model",
            expected_layer="A",
            label="claim",
        )


def wf4(index: Index, report: ValidationReport) -> None:
    """Cap monotonicity and grounding on delivered observations (A12, A13)."""

    caps = _CapCalculator(index, report)
    for claim_id, claim in index.claims.items():
        basis = index.claim_basis[claim_id]
        cap = caps.claim(claim_id)
        if not basis:
            if claim["cf"] > 0:
                report.add(
                    "WF4_EMPTY_BASIS",
                    f"claim {claim_id} has an empty basis and cf {claim['cf']} > 0",
                    check="WF4",
                    path=_path(index, claim_id),
                    axiom="A12",
                )
        elif claim["cf"] > cap:
            report.add(
                "WF4_CF",
                f"claim {claim_id} has cf {claim['cf']} greater than cap {cap}",
                check="WF4",
                path=_path(index, claim_id),
                axiom="A12",
            )

    for claim_id, claim in index.claims.items():
        if claim["status"] != "grounded":
            continue
        plan = index.claim_basis[claim_id]
        src = index.claim_src[claim_id]
        if not plan:
            report.add(
                "WF4_GROUNDED_BASIS",
                f"grounded claim {claim_id} must have a non-empty basis",
                check="WF4",
                path=_path(index, claim_id),
                axiom="A13",
            )
        elif any(record_id not in index.observations for record_id in plan):
            report.add(
                "WF4_GROUNDED_BASIS",
                f"grounded claim {claim_id} must have observations as its direct basis",
                check="WF4",
                path=_path(index, claim_id),
                axiom="A13",
            )
        if not src:
            report.add(
                "WF4_GROUNDED_SRC",
                f"grounded claim {claim_id} must have a non-empty src",
                check="WF4",
                path=_path(index, claim_id),
                axiom="A13",
            )

        view_id = claim["view"]
        if view_id in index.view_addresses:
            for address_id in src:
                entry = index.view_addresses[view_id].get(address_id)
                if entry is None or not entry["delivered"]:
                    report.add(
                        "WF4_GROUNDED_DELIVERY",
                        f"grounded claim {claim_id} has src address {address_id} not delivered in view {view_id}",
                        check="WF4",
                        path=_path(index, claim_id),
                        axiom="A13",
                    )

        observations = _obs_star(index, claim_id)
        for defect_id, defect in index.defects.items():
            if defect["obs"] not in observations:
                continue
            if not SEVERITY_BLOCKS[defect["severity"]]:
                continue
            if _intersects(index, index.defect_scope[defect_id], src):
                report.add(
                    "WF4_GROUNDED_BLOCK",
                    f"grounded claim {claim_id} is blocked by defect {defect_id}",
                    check="WF4",
                    path=_path(index, claim_id),
                    axiom="A13",
                )


def wf5(index: Index, report: ValidationReport) -> None:
    """Marker inheritance and non-reduction (A11, A10)."""

    for view_id in index.views:
        present = index.view_addresses[view_id]
        view_marks: set[str] = set()
        for entry in present.values():
            view_marks.update(entry["marks"])

        answer = index.view_answer[view_id]
        if answer:
            answer_marks: set[str] = set()
            for claim_id in answer:
                answer_marks.update(index.claim_marks[claim_id])
            for mark in sorted(view_marks - answer_marks):
                report.add(
                    "WF5_MARKER_INHERITANCE",
                    f"marker {mark} is present in view {view_id} but absent from its answer",
                    check="WF5",
                    path=_path(index, view_id),
                    axiom="A11",
                )

        for address_id, entry in present.items():
            expansion = index.address_expand.get(address_id, frozenset())
            if len(expansion) <= 1:
                continue
            for mark in entry["marks"]:
                if all(mark in index.region_markers[region] for region in expansion):
                    continue
                if mark in entry["enumerated"]:
                    continue
                subset = frozenset(
                    region for region in expansion if mark in index.region_markers[region]
                )
                marker_aggregate_present = any(
                    index.address_expand.get(candidate, frozenset()) == subset
                    and mark in candidate_entry["marks"]
                    for candidate, candidate_entry in present.items()
                )
                if not marker_aggregate_present:
                    report.add(
                        "WF5_MARKER",
                        f"marker {mark} on aggregate {address_id} in view {view_id} is neither uniform, enumerated, nor backed by a present marker aggregate",
                        check="WF5",
                        path=_path(index, view_id),
                        axiom="A10",
                    )


def wf6(index: Index, report: ValidationReport) -> None:
    """Pin binding (A3) and canonical-form consistency (A15)."""

    for region_id, region in index.regions.items():
        observation = index.observations[region["obs"]]
        if region["pin"] != observation["pin"]:
            report.add(
                "WF6_REGION_PIN",
                f"region {region_id} pin {region['pin']} differs from its observation pin {observation['pin']}",
                check="WF6",
                path=_path(index, region_id),
                axiom="A3",
            )

    # A15 is a universal property of sem/canon.  At the document level this
    # check verifies that canonicalization is defined and idempotent; the
    # semantic equivalence property itself is covered by the canonical tests.
    try:
        first = canonical_bytes(index.doc)
        second = canonical_bytes(json.loads(first.decode("utf-8")))
    except (CanonicalizationError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        report.add(
            "WF6_CANON",
            f"canonicalization failed: {exc}",
            check="WF6",
            path="$",
            axiom="A15",
        )
    else:
        if first != second:
            report.add(
                "WF6_CANON",
                "canonicalization is not idempotent",
                check="WF6",
                path="$",
                axiom="A15",
            )


def wf7(index: Index, report: ValidationReport) -> None:
    """A failed deterministic check must produce a blocking defect (A14)."""

    for observation_id, results in index.obs_checks.items():
        for check_id, result in results:
            if result != "fail":
                continue
            scope_k = index.check_scope[check_id]
            found = False
            for defect_id, defect in index.defects.items():
                if defect["obs"] != observation_id:
                    continue
                if not SEVERITY_BLOCKS[defect["severity"]]:
                    continue
                if scope_k <= index.defect_scope[defect_id]:
                    found = True
                    break
            if not found:
                report.add(
                    "WF7_CHECK_FAIL_BLOCK",
                    f"observation {observation_id} failed check {check_id} without a blocking defect covering its scope",
                    check="WF7",
                    path=_path(index, observation_id),
                    axiom="A14",
                )


def wf8(index: Index, report: ValidationReport) -> None:
    """Read regions must match source bytes (A16)."""

    for view_id, view in index.views.items():
        pin = view["pin"]
        present = index.view_addresses[view_id]
        for region_id in index.pin_regions.get(pin, frozenset()):
            region = index.regions[region_id]
            if region["status"] != "read":
                continue
            address_id = region["addr"]
            if address_id not in present:
                report.add(
                    "WF8_MISSING_BYTES",
                    f"read region {region_id} has no present individual address {address_id} in view {view_id}",
                    check="WF8",
                    path=_path(index, view_id),
                    axiom="A16",
                )
                continue
            entry = present[address_id]
            if "bytes" not in entry:
                report.add(
                    "WF8_MISSING_BYTES",
                    f"read region {region_id} has no bytes for address {address_id} in view {view_id}",
                    check="WF8",
                    path=_path(index, view_id),
                    axiom="A16",
                )
                continue
            if index.view_bytes[view_id][address_id] != index.source_bytes[region_id]:
                report.add(
                    "WF8_BYTES",
                    f"read region {region_id} bytes do not match source bytes in view {view_id}",
                    check="WF8",
                    path=_path(index, view_id),
                    axiom="A16",
                )


def run_semantic_checks(index: Index, report: ValidationReport) -> None:
    """Run all wf1..wf8 checks in a stable order."""

    for check in (wf1, wf2, wf3, wf4, wf5, wf6, wf7, wf8):
        check(index, report)
