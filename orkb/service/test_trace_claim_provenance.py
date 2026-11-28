#!/usr/bin/env python3
"""Regression test — trace_claim provenance honesty (service tool).

Guards the bug WP-E found (docs/ORKB_RETRIEVAL_EVALUATION_2026-11-25.md §3): the
service-facing ``trace_claim`` classified each dependency step MEASURED-vs-
INHERITED by substring-matching the free-text ``evidence_ref`` prose, which
mislabelled the INFERRED receptor-sign hop (CLM-CENGEN-RECEPTORSIGN-INFERRED,
whose own provenance_type is INFERRED) as a MEASURED endpoint and reported
``reaches_measured_source=True`` with ``inherited_assumptions=[]`` for what is
actually an inferred conclusion. For a provenance-honesty KB this confident-WRONG
provenance is the most dangerous failure.

These checks assert the corrected behaviour on the LIVE ``.20`` corpus (role
``orkb_ro``, read-only), and confirm the fix did not over-correct a genuinely
measured-grounded claim. Also confirms ``orkb_ro`` still cannot write.

Run (on .20):
  cd orkb/service && ORKB_RO_DSN="host=127.0.0.1 port=5440 dbname=orkb user=orkb_ro" \
      python test_trace_claim_provenance.py
"""
from __future__ import annotations

import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tools  # noqa: E402

RECEPTORSIGN = "CLM-WORM-RECEPTORSIGN-NOGO"
INFERRED_HOP = "CLM-CENGEN-RECEPTORSIGN-INFERRED"
GLUT_INHIB = "CLM-SHIU-GLUT-INHIB-ASSUMPTION"
GLUT_MEASURED_DOI = "10.1073/pnas.1220560110"


def test_receptorsign_chain_is_honestly_inferred():
    """The receptor-sign chain must report floor=INFERRED and must NOT claim a
    measured source with an empty inherited-assumptions list."""
    tr = tools.trace_claim(RECEPTORSIGN)
    assert tr["found"] is True, tr
    inferred_ids = {n["id"] for n in tr["inherited_assumptions"]}
    measured_ids = {n["id"] for n in tr["measured_endpoints"]}

    # 1. the INFERRED hop is classified an inherited assumption, NEVER a measured endpoint
    assert INFERRED_HOP in inferred_ids, (
        f"{INFERRED_HOP} should be an inherited assumption; inherited={sorted(inferred_ids)}")
    assert INFERRED_HOP not in measured_ids, (
        f"{INFERRED_HOP} (INFERRED provenance) must NOT be a measured endpoint; "
        f"measured={sorted(measured_ids)}")

    # 2. the provenance floor is honestly INFERRED (not MEASURED)
    assert tr["provenance_floor"] == "INFERRED", (
        f"floor={tr['provenance_floor']} (want INFERRED)")
    assert tr["rests_on_inferred_step"] is True, tr

    # 3. the dangerous combination is gone: never "reaches measured" with no inherited note
    assert not (tr["reaches_measured_source"] and not tr["inherited_assumptions"]), (
        "DANGEROUS: reaches_measured_source=True with empty inherited_assumptions")
    # per the honesty contract, an inferred hop above the measurements => NOT reaches-measured
    assert tr["reaches_measured_source"] is False, (
        f"reaches_measured_source={tr['reaches_measured_source']} (want False: an inferred "
        "hop sits above the measurements)")


def test_supersedes_edge_is_history_not_a_dependency():
    """The supersedes edge stays walkable in the trace but is not descended into
    nor counted toward the floor."""
    tr = tools.trace_claim(RECEPTORSIGN)
    sup = [s for s in tr["trace"] if s["relation"] == "supersedes"]
    assert sup, "supersedes edge should still be present (walkable) in the trace"
    assert all(s["dependency_kind"] == "SUPERSEDED-HISTORY" for s in sup), sup
    # the superseded in-progress claim must not be laundered into a measured endpoint
    measured_ids = {n["id"] for n in tr["measured_endpoints"]}
    assert "CLM-WORM-RECEPTORSIGN-INPROGRESS" not in measured_ids, tr


def test_fix_did_not_over_correct_a_measured_claim():
    """Positive control: a claim that genuinely rests directly on a MEASURED
    publication (no inferred hop) still reports reaches_measured_source=True."""
    tr = tools.trace_claim(GLUT_INHIB)
    assert tr["found"] is True, tr
    measured_ids = {n["id"] for n in tr["measured_endpoints"]}
    assert GLUT_MEASURED_DOI in measured_ids, (
        f"{GLUT_INHIB} should reach measured source {GLUT_MEASURED_DOI}; "
        f"measured={sorted(measured_ids)}")
    assert tr["reaches_measured_source"] is True, (
        f"reaches_measured_source={tr['reaches_measured_source']} (want True: a direct "
        "measured publication with no inferred hop)")


def test_orkb_ro_remains_read_only():
    """The tool's role must still be unable to write."""
    conn = tools._connect()
    try:
        with conn.cursor() as cur:
            try:
                cur.execute(
                    "INSERT INTO orkb.claim (id, statement) VALUES "
                    "('CLM-REGRESSION-TEST-SHOULD-FAIL', 'must be rejected')")
                raise AssertionError("orkb_ro was able to INSERT — READ-ONLY CONTRACT BROKEN")
            except Exception as e:  # noqa: BLE001
                msg = str(e).lower()
                assert "permission denied" in msg or "read-only" in msg, (
                    f"write rejected but not for the expected reason: {e!r}")
    finally:
        conn.close()


_TESTS = [
    test_receptorsign_chain_is_honestly_inferred,
    test_supersedes_edge_is_history_not_a_dependency,
    test_fix_did_not_over_correct_a_measured_claim,
    test_orkb_ro_remains_read_only,
]


def main() -> int:
    npass = 0
    for t in _TESTS:
        try:
            t()
            npass += 1
            print(f"PASS {t.__name__}")
        except AssertionError as e:
            print(f"FAIL {t.__name__}: {e}")
        except Exception as e:  # noqa: BLE001
            print(f"ERROR {t.__name__}: {e!r}")
    print("=" * 60)
    print(f"trace_claim provenance regression: {npass}/{len(_TESTS)} passed")
    return 0 if npass == len(_TESTS) else 1


if __name__ == "__main__":
    sys.exit(main())
