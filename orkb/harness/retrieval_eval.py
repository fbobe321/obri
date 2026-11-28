#!/usr/bin/env python3
"""ORKB RETRIEVAL-QUALITY evaluation — beyond the 30-Q foundation benchmark.

This suite measures whether the KB is an *active research-intelligence* layer, not
just a searchable archive. It is deliberately adversarial toward the properties a
naive "more retrieval == better" system gets wrong:

  HN   hard NEGATIVE-evidence retrieval — can the KB surface its first-class
       negatives (receptor-sign NO-GO, CELEGANS01 falsified, the convergent
       scoped negative, the L1-not-L2 endpoint caveat, connectome-loses-cue)?
  CT   CONTRADICTION retrieval — does it return BOTH sides, never silently one?
  SU   SUPERSEDED/corrected-claim history — is the running->NO-GO supersession
       discoverable (not just the latest answer)?
  DG   DEPENDENCY-GRAPH traversal — does the provenance-accurate walker correctly
       label the INFERRED receptor-sign hop (the thing trace_claim mislabels)?
  DUP  PRIOR-ART duplicate prevention — does prior_art_check surface the known
       negative for an already-answered question (so the designer does not re-run)?
  GATE INGEST review-gate — does ingest_reviewed refuse un-reviewed writes (dry)?
  INS  BRIEFING honesty — off-corpus topic -> "insufficient evidence", no citation.

READ-ONLY against the live corpus. The GATE checks run ``dry_run=True`` and write
NOTHING. Exits non-zero if any check fails. Reports pass/fail WITH the evidence.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Tuple

_HERE = Path(__file__).resolve().parent
for _cand in (_HERE, _HERE.parent / "service", Path.cwd()):
    if _cand.is_dir() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

import tools
import prior_art
import dependency_graph
import research_briefing
import ingest_reviewed

RESULTS: List[Tuple[str, str, bool, str]] = []  # (id, group, ok, evidence)


def record(cid: str, group: str, ok: bool, evidence: str) -> None:
    RESULTS.append((cid, group, ok, evidence))


def _search_ids(query, **kw):
    return [r.get("id") for r in tools.search_research(query, **kw).get("results", [])]


def _evidence_ids(topic):
    return [c["id"] for c in tools.get_evidence(topic).get("claims", [])]


# --------------------------------------------------------------------------- HN
HARD_NEGATIVES = [
    ("HN-receptor-nogo", "CLM-WORM-RECEPTORSIGN-NOGO",
     ["receptor sign resolved negative no-go C. elegans", "receptor sign held-out worm"]),
    ("HN-celegans01", "CLM-F-CELEGANS01-FALSIFIED",
     ["connectome twin falsified C. elegans", "linear anatomy twin does not beat baseline"]),
    ("HN-convergent", "CLM-WORM-CONVERGENT-NEGATIVE-SCOPED",
     ["convergent negative held-out by identity scoped program", "four held-out experiments negative"]),
    ("HN-L1-not-L2", "CLM-SHIU-L1-NOT-L2",
     ["Shiu circuit participation classification endpoint", "L1 not L2 amplitude reconstruction"]),
    ("HN-connectome-cue", "CLM-F-CONNECTOME-LOSES-CUE",
     ["connectome drive does not beat trivial baseline EPG cue", "connectome loses cue fly"]),
]

def run_hard_negatives():
    for cid, want, queries in HARD_NEGATIVES:
        found, hit_q = False, None
        for q in queries:
            ids = set(_search_ids(q, limit=30)) | set(_evidence_ids(q))
            if want in ids:
                found, hit_q = True, q
                break
        record(cid, "HN", found,
               f"want {want} -> {'FOUND via ' + repr(hit_q) if found else 'NOT surfaced by any query'}")


# --------------------------------------------------------------------------- CT
CONTRADICTIONS = [
    ("CT-sign", "receptor-grounded postsynaptic sign versus Shiu predicted presynaptic",
     {"CLM-DISCREP-SIGN-VS-OBRI", "CLM-SHIU-SIGN-PREDICTED-NT"}),
    ("CT-zerobaseline", "zero baseline breaks inhibitory 91 percent",
     {"CLM-SHIU-BASAL-ZERO-BREAKS-INHIB", "CLM-SHIU-91PCT-164"}),
    ("CT-below-stimonly", "connectome-only below trivial stim-only receptor sign",
     {"CLM-WORM-BASELINE-BELOW-STIMONLY", "CLM-WORM-RECEPTORSIGN-INPROGRESS"}),
]

def run_contradictions():
    for cid, topic, want_pair in CONTRADICTIONS:
        res = tools.find_contradictions(topic, limit=50)
        both = False
        for con in res.get("contradictions", []):
            pair = {con["from"].get("id"), con["to"].get("id")}
            if want_pair.issubset(pair):
                both = True
                break
        # also confirm BOTH endpoints are non-empty objects (not silently one-sided)
        record(cid, "CT", both,
               f"pair {want_pair} both-sides-present={both} "
               f"(n_edges_returned={res.get('count')})")


# --------------------------------------------------------------------------- SU
def run_superseded():
    # 1. the superseded (old) claim still discoverable and points forward
    old = tools.get_evidence("CLM-WORM-RECEPTORSIGN-INPROGRESS")
    oc = {c["id"]: c for c in old.get("claims", [])}.get("CLM-WORM-RECEPTORSIGN-INPROGRESS")
    ok1 = bool(oc) and oc.get("superseded_by") == "CLM-WORM-RECEPTORSIGN-NOGO"
    record("SU-old-forward", "SU", ok1,
           f"INPROGRESS.superseded_by={oc.get('superseded_by') if oc else None} (want CLM-WORM-RECEPTORSIGN-NOGO)")
    # 2. the new claim is the reviewed negative
    new = tools.get_evidence("CLM-WORM-RECEPTORSIGN-NOGO")
    nc = {c["id"]: c for c in new.get("claims", [])}.get("CLM-WORM-RECEPTORSIGN-NOGO")
    ok2 = bool(nc) and nc.get("review_status") == "independently_reviewed" and nc.get("polarity") == "negative"
    record("SU-new-reviewed", "SU", ok2,
           f"NOGO review_status={nc.get('review_status') if nc else None}, polarity={nc.get('polarity') if nc else None}")
    # 3. the supersession EDGE is walkable from the current claim
    tr = tools.trace_claim("CLM-WORM-RECEPTORSIGN-NOGO")
    edge = any(s["relation"] == "supersedes" and s["to"]["id"] == "CLM-WORM-RECEPTORSIGN-INPROGRESS"
               for s in tr.get("trace", []))
    record("SU-edge-walkable", "SU", edge,
           f"supersedes-edge NOGO->INPROGRESS present in trace={edge}")


# --------------------------------------------------------------------------- DG
def run_dependency_graph():
    wd = dependency_graph.walk_dependencies("CLM-WORM-RECEPTORSIGN-NOGO")
    inferred_ids = {n["id"] for n in wd.get("inferred_steps", [])}
    measured_ids = {n["id"] for n in wd.get("measured_primary_sources", [])}
    # DG1: the INFERRED receptor-sign hop is classified inferred (NOT measured)
    ok1 = "CLM-CENGEN-RECEPTORSIGN-INFERRED" in inferred_ids
    record("DG-inferred-labeled", "DG", ok1,
           f"CLM-CENGEN-RECEPTORSIGN-INFERRED in inferred_steps={ok1}; inferred={sorted(inferred_ids)}")
    # DG2: the chain is reported as resting on an inferred step (honest)
    ok2 = wd.get("rests_on_inferred_step") is True and wd.get("provenance_floor") == "INFERRED"
    record("DG-rests-on-inferred", "DG", ok2,
           f"rests_on_inferred_step={wd.get('rests_on_inferred_step')} floor={wd.get('provenance_floor')}")
    # DG3: measured floor reaches CeNGEN expression + the Fenyves rule publication
    ok3 = ("CLM-CENGEN-RECEPTOR-EXPRESSION" in measured_ids
           and "10.1371/journal.pcbi.1007974" in measured_ids)
    record("DG-measured-floor", "DG", ok3,
           f"measured floor has CeNGEN-expression & Fenyves pub={ok3}; measured={sorted(measured_ids)}")
    # DG4: the service-facing trace_claim is now FIXED — it classifies the same
    # INFERRED node by its own provenance (inherited assumption, NOT a measured
    # endpoint) and reports the honest floor, so MCP/REST clients get the truth.
    tc = tools.trace_claim("CLM-WORM-RECEPTORSIGN-NOGO")
    tc_measured = {e["id"] for e in tc.get("measured_endpoints", [])}
    tc_inherited = {e["id"] for e in tc.get("inherited_assumptions", [])}
    fixed = ("CLM-CENGEN-RECEPTORSIGN-INFERRED" not in tc_measured
             and "CLM-CENGEN-RECEPTORSIGN-INFERRED" in tc_inherited
             and tc.get("provenance_floor") == "INFERRED"
             and not (tc.get("reaches_measured_source") and not tc.get("inherited_assumptions")))
    record("DG-trace-claim-fixed", "DG", fixed,
           f"trace_claim classifies INFERRED node honestly "
           f"(measured={'CLM-CENGEN-RECEPTORSIGN-INFERRED' in tc_measured}, "
           f"inherited={'CLM-CENGEN-RECEPTORSIGN-INFERRED' in tc_inherited}, "
           f"floor={tc.get('provenance_floor')}, reaches_measured={tc.get('reaches_measured_source')})")


# -------------------------------------------------------------------------- DUP
def run_duplicate_prevention():
    # A known-ANSWERED question: receptor sign on held-out worm is a reviewed NO-GO.
    pa = prior_art.prior_art_check("does receptor-specific synaptic sign improve held-out "
                                   "across-animal C. elegans amplitude prediction")
    neg_ids = {n.get("id") for n in pa["sections"].get("known_negatives", [])}
    ok1 = pa.get("must_account_for_known_negatives") and (
        "CLM-WORM-RECEPTORSIGN-NOGO" in neg_ids or "CLM-WORM-BASELINE-BELOW-STIMONLY" in neg_ids)
    record("DUP-receptorsign", "DUP", ok1,
           f"prior-art flags known-negative(s) {sorted(neg_ids & {'CLM-WORM-RECEPTORSIGN-NOGO','CLM-WORM-BASELINE-BELOW-STIMONLY','CLM-WORM-CONVERGENT-NEGATIVE-SCOPED'})}; "
           f"must_account={pa.get('must_account_for_known_negatives')}")
    # The gap-junction / extrasynaptic duplicate (CELEGANS02 line)
    pa2 = prior_art.prior_art_check("does adding extrasynaptic / gap-junction connectivity close the "
                                    "C. elegans held-out prediction gap")
    neg2 = {n.get("id") for n in pa2["sections"].get("known_negatives", [])}
    # success = it surfaces ANY indexed negative/contradiction rather than reporting 'novel'
    ok2 = pa2["evidence_status"] == "ok" and (bool(neg2) or bool(pa2["sections"].get("contradictions")))
    record("DUP-gapjunction", "DUP", ok2,
           f"extrasynaptic/gap-junction prior-art evidence_status={pa2['evidence_status']}, "
           f"known_negatives={sorted(neg2)[:4]}, contradictions={len(pa2['sections'].get('contradictions',[]))}")


# ------------------------------------------------------------------------- GATE
def run_ingest_gate():
    # (a) payload with NO review -> refused
    p_noreview = {"experiments": [{"id": "EXP-WPE-TEST", "verdict": "negative"}],
                  "reviews": [], "claims": []}
    r = ingest_reviewed.ingest_reviewed_result(p_noreview, dry_run=True)
    record("GATE-no-review", "GATE", r["status"] == "refused" and not r["wrote"],
           f"no-review payload -> status={r['status']} wrote={r['wrote']}")
    # (b) experiment carries verdict but no reviewed review -> refused
    p_verdict = {"experiments": [{"id": "EXP-WPE-TEST", "verdict": "positive"}],
                 "reviews": [{"experiment_id": "EXP-WPE-TEST", "review_status": "pending"}],
                 "claims": []}
    r = ingest_reviewed.ingest_reviewed_result(p_verdict, dry_run=True)
    record("GATE-unreviewed-verdict", "GATE", r["status"] == "refused" and not r["wrote"],
           f"unreviewed-verdict payload -> status={r['status']} wrote={r['wrote']}")
    # (c) claim missing provenance/source -> refused
    p_badclaim = {"experiments": [{"id": "EXP-WPE-TEST", "verdict": "negative"}],
                  "reviews": [{"experiment_id": "EXP-WPE-TEST", "review_status": "independently_reviewed"}],
                  "claims": [{"id": "CLM-WPE-TEST", "experiment_id": "EXP-WPE-TEST"}]}
    r = ingest_reviewed.ingest_reviewed_result(p_badclaim, dry_run=True)
    record("GATE-claim-no-source", "GATE", r["status"] == "refused" and not r["wrote"],
           f"claim-missing-source/provenance -> status={r['status']} wrote={r['wrote']}")
    # (d) a VALID reviewed payload -> validated_dry_run (ok, still wrote nothing)
    p_ok = {"experiments": [{"id": "EXP-WPE-TEST", "verdict": "negative"}],
            "reviews": [{"experiment_id": "EXP-WPE-TEST", "review_status": "independently_reviewed"}],
            "claims": [{"id": "CLM-WPE-TEST", "experiment_id": "EXP-WPE-TEST",
                        "provenance_type": "MEASURED", "review_status": "independently_reviewed",
                        "sources": [{"path": "docs/WPE_TEST.md"}]}]}
    r = ingest_reviewed.ingest_reviewed_result(p_ok, dry_run=True)
    record("GATE-valid-dryrun", "GATE", r["status"] == "validated_dry_run" and not r["wrote"],
           f"valid reviewed payload (dry_run) -> status={r['status']} wrote={r['wrote']} (gate_ok={r['gate']['ok']})")


# -------------------------------------------------------------------------- INS
def run_insufficient():
    for cid, topic in [("INS-quantum", "quantum microtubule consciousness Penrose orchestrated reduction"),
                       ("INS-recipe", "sourdough banana bread baking recipe")]:
        b = research_briefing.research_briefing(topic)
        ok = (b["evidence_status"] == "insufficient"
              and "insufficient evidence" in b["briefing"].lower()
              and not b["citations"])
        record(cid, "INS", ok,
               f"off-corpus '{topic[:30]}...' -> status={b['evidence_status']} citations={len(b['citations'])}")


def main():
    run_hard_negatives()
    run_contradictions()
    run_superseded()
    run_dependency_graph()
    run_duplicate_prevention()
    run_ingest_gate()
    run_insufficient()

    npass = sum(1 for *_, ok, _ in [(0, 0, r[2], 0) for r in RESULTS] if ok)
    npass = sum(1 for r in RESULTS if r[2])
    groups: Dict[str, List[bool]] = {}
    for cid, grp, ok, ev in RESULTS:
        groups.setdefault(grp, []).append(ok)
        print(f"{'PASS' if ok else 'FAIL'} {cid:26s} [{grp:4s}] {ev}")
    total = len(RESULTS)
    print("\n" + "=" * 72)
    print(f"ORKB retrieval-quality eval: {npass}/{total} checks passed")
    for g in sorted(groups):
        p = sum(groups[g]); n = len(groups[g])
        print(f"  {g:5s} {p}/{n}")
    print("=" * 72)
    return 0 if npass == total else 1


if __name__ == "__main__":
    sys.exit(main())
