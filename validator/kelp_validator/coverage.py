# SPDX-License-Identifier: Apache-2.0
"""Declared scope of the first KELP validator MVP."""

from __future__ import annotations

TOOL_VERSION = "0.1.0"
PROFILE_NAME = "KELP/JSON-0.1"

# wf1..wf8 mirror Req1..Req8 from article-01.1 and gather the corresponding
# axioms from anchor.md.  The mapping is intentionally explicit: later
# milestones may split a check without silently changing its meaning.
WF_CHECKS: dict[str, dict[str, object]] = {
    "WF1": {
        "title": "Coverage and partiality",
        "requirements": ["Req1"],
        "axioms": ["A7", "A9"],
    },
    "WF2": {
        "title": "Budget and addressability",
        "requirements": ["Req2"],
        "axioms": ["A6", "A8"],
        "note": "A8 is checked only in the finite-profile sense: an individual address exists for every region.",
    },
    "WF3": {
        "title": "Producer and layer separation",
        "requirements": ["Req3"],
        "axioms": ["A1", "A2"],
        "conventions": ["C1"],
    },
    "WF4": {
        "title": "Cap and grounding",
        "requirements": ["Req4"],
        "axioms": ["A12", "A13"],
    },
    "WF5": {
        "title": "Marker inheritance and non-reduction",
        "requirements": ["Req5"],
        "axioms": ["A10", "A11"],
    },
    "WF6": {
        "title": "Pins, reproducibility and canonical form",
        "requirements": ["Req6"],
        "axioms": ["A3", "A15"],
        "note": "A4 and A5 are deferred; A15 is checked through WF6_CANON (defined and idempotent canonicalization).",
    },
    "WF7": {
        "title": "Deterministic checks and blocking defects",
        "requirements": ["Req7"],
        "axioms": ["A14"],
    },
    "WF8": {
        "title": "Integrity of read content",
        "requirements": ["Req8"],
        "axioms": ["A16"],
    },
}

COVERAGE: dict[str, object] = {
    "profile": PROFILE_NAME,
    "validator": TOOL_VERSION,
    "status": "MVP",
    "wf": WF_CHECKS,
    "implemented_axioms": [
        "A1",
        "A2",
        "A3",
        "A6",
        "A7",
        "A9",
        "A10",
        "A11",
        "A12",
        "A13",
        "A14",
        "A15",
        "A16",
    ],
    "partial": {
        "A6": "declared cost is compared with budget; token cost is not recomputed in 0.1",
        "A8": "individual address per region; universal aggregate closure is not exhaustively checked",
    },
    "deferred": {
        "A4": "version history / immutability",
        "A5": "same(r,r') claims across pins",
    },
    "conventions": {
        "C1": "sort-to-layer/profile mapping is enforced in WF3",
        "C5": "severity -> (cap, blocks) mapping is used; fatal -> unreadable consistency is deferred",
        "C7": "canonical JSON profile from ADR-0002 is implemented in canonical.py",
        "C14": "factorization F1-F7 from ADR-0002 is implemented in canonical.py",
    },
    "meta": {
        "M1": "tested with scan and telemetry fixtures; core code has no domain branches",
        "M2": "all checks are deterministic and require no model call",
    },
}
