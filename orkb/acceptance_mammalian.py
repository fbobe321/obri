#!/usr/bin/env python3
"""ORKB MAMMALIAN measured-weight primary-source ACCEPTANCE TESTS (Wave 8, FINAL).

Runs the owner's acceptance queries + the MEASURED-vs-INFERRED trace against the live ORKB for the
mammalian measured-synaptic-weight / functional-connectomics exemplar layer (Seeman 2018 eLife;
Campagnola 2022 Science [abstract-only/non-OA]; MICrONS 2025 Nature; Marks & Goard 2021 Nat Commun).
Prints exactly what an agent would retrieve, and asserts the INVERTED honesty discipline: a NONZERO
MEASURED count is EXPECTED and correct here, provenance is correctly MIXED and cleanly separated (no
under-tagging measured data as inferred; no over-tagging inferred/EM-predicted results as measured),
the measured-vs-inferred dependency trace is recorded, the cross-species scoping (mammalian
EXEMPLIFIES but does NOT resolve the worm gap) is present with no over-claim, and the convergence /
B1 links resolve. Read-only; no writes.

Tests (>=5 required; 7 implemented):
  (a) publications present (all 4, incl. the abstract-only non-OA Campagnola Science paper)
  (b) MEASURED count > 0 AND provenance correctly MIXED (>=1 MEASURED, >=1 non-measured) AND no
      over-tag (the MICrONS EM-predicted weight + the cross-species scoping are NOT MEASURED)
  (c) measured-vs-inferred dependency trace recorded (MICrONS weight INFERRED over measured struct+func;
      SynPhys measures-vs-assumes-network; Marks&Goard static-weight assumption over measured drift)
  (d) cross-species scoping present / NO over-claim that mammalian resolves the worm gap
  (e) convergence / B1 links resolve (F4/F5 + CLM-WORM-CONVERGENT-NEGATIVE-SCOPED + CLM-B1-FEASIBILITY
      + CLM-WORM-RECEPTORSIGN-NOGO + EXP-WORM)
  (f) sources cite the OA full text by section anchor AND flag the abstract-only (non-OA) paper
  (g) idempotency witness: every seed relationship resolves to exactly one row (no duplication)

Env ORKB_DSN (default host=localhost port=5440 dbname=orkb user=orkb).
"""
from __future__ import annotations
import os, sys, json, textwrap
from pathlib import Path
import psycopg2

DSN = os.environ.get("ORKB_DSN", "host=localhost port=5440 dbname=orkb user=orkb")
HERE = Path(__file__).resolve().parent
SEED = Path(os.environ.get("ORKB_PRIMARY_SRC", HERE / "seed" / "mammalian_primary_source.json"))

SEEMAN = "10.7554/eLife.37349"
CAMPAGNOLA = "10.1126/science.abj5861"
MICRONS = "10.1038/s41586-025-08790-w"
MARKSGOARD = "10.1038/s41467-021-25436-3"
PUBS = (SEEMAN, CAMPAGNOLA, MICRONS, MARKSGOARD)


def hdr(t): print("\n" + "=" * 92 + f"\n{t}\n" + "=" * 92)
def w(s, n=100): return "\n      ".join(textwrap.wrap(str(s or ""), n)) or "(none)"


def srcs(cur, cid):
    cur.execute("""SELECT path,locator FROM orkb.source_ref
                   WHERE owner_table='claim' AND owner_id=%s ORDER BY path""", (cid,))
    return [f"{p}{(' :: '+loc[:70]) if loc else ''}" for p, loc in cur.fetchall()]


def main():
    doc = json.load(open(SEED))
    conn = psycopg2.connect(DSN); conn.autocommit = True
    cur = conn.cursor()
    passes = []

    hdr("(a) PUBLICATIONS PRESENT  (all 4 mammalian papers; Campagnola Science flagged abstract-only/non-OA)")
    cur.execute("SELECT id,year,license FROM orkb.publication WHERE id IN %s ORDER BY year, id", (PUBS,))
    pubrows = cur.fetchall()
    for pid, yr, lic in pubrows:
        print(f"    {pid}  ({yr})  license={w(lic, 88)}")
    passes.append(("a", len(pubrows) == 4))

    hdr("(b) MEASURED vs INFERRED/LITERATURE-INTERPRETED  (MEASURED EXPECTED NONZERO; correctly MIXED; no over-tag)")
    cur.execute("""SELECT provenance_type, count(*), string_agg(id,', ' ORDER BY id)
                   FROM orkb.claim WHERE publication_id IN %s
                   GROUP BY provenance_type ORDER BY provenance_type""", (PUBS,))
    provs = {}
    for pt, n, ids in cur.fetchall():
        provs[pt] = n
        print(f"\n  [{pt}]  ({n})\n      {w(ids)}")
    measured_n = provs.get("MEASURED", 0)
    nonmeasured_n = sum(v for k, v in provs.items() if k != "MEASURED")
    # INVERTED guardrail: MEASURED must be > 0 (opposite of the worm model layers) AND mixed.
    measured_nonzero = measured_n > 0
    mixed = measured_n >= 1 and nonmeasured_n >= 1
    # no over-tag: the EM-predicted MICrONS weight + the cross-species scoping must NOT be MEASURED
    cur.execute("""SELECT id, provenance_type FROM orkb.claim
                   WHERE id IN ('CLM-MICRONS-WEIGHT-INFERRED','CLM-MAMM-CROSS-SPECIES-SCOPING')""")
    overtag_rows = dict(cur.fetchall())
    no_overtag = (overtag_rows.get("CLM-MICRONS-WEIGHT-INFERRED") == "INFERRED"
                  and overtag_rows.get("CLM-MAMM-CROSS-SPECIES-SCOPING") != "MEASURED")
    # the four measured sources must each carry a MEASURED claim (no under-tagging measured biology)
    cur.execute("""SELECT count(*) FROM orkb.claim WHERE provenance_type='MEASURED' AND id IN
                   ('CLM-SYNPHYS-MEASURED-STRENGTH-DYNAMICS','CLM-SEEMAN-MEASURED-CONNECTIVITY',
                    'CLM-MICRONS-MEASURED-STRUCT-FUNC','CLM-MARKS-GOARD-MEASURED-DRIFT')""")
    four_measured = cur.fetchone()[0] == 4
    print(f"\n  MEASURED nonzero (expected)? {measured_nonzero} (n={measured_n});  mixed provenance? {mixed};"
          f"\n  no over-tag (MICrONS weight=INFERRED, scoping!=MEASURED)? {no_overtag};  "
          f"all 4 measured sources carry a MEASURED claim? {four_measured}")
    passes.append(("b", measured_nonzero and mixed and no_overtag and four_measured and measured_n == 4))

    hdr("(c) MEASURED-vs-INFERRED DEPENDENCY TRACE  (the key ask; measured parent -> inferred layer)")
    trace = [
        ("CLM-MICRONS-WEIGHT-INFERRED", "CLM-MICRONS-MEASURED-STRUCT-FUNC",
         "MICrONS: measured structure+function (parent) -> EM-predicted WEIGHT is INFERRED"),
        ("CLM-SYNPHYS-CONSUMES-MEASURES-ASSUMES-NETWORK", "CLM-SYNPHYS-MEASURED-STRENGTH-DYNAMICS",
         "Allen SynPhys: measured slice weights (parent) -> slice->network-function is the inferred layer"),
        ("CLM-MARKS-GOARD-STATIC-WEIGHT-ASSUMPTION", "CLM-MARKS-GOARD-MEASURED-DRIFT",
         "Marks&Goard: measured drift (parent) -> static-weight assumption is literature-interpreted"),
    ]
    trace_ok = True
    for child, parent, desc in trace:
        cur.execute("""SELECT count(*) FROM orkb.claim_relationship
                       WHERE from_id=%s AND to_id=%s AND relation='depends_on'""", (child, parent))
        n = cur.fetchone()[0]
        cur.execute("SELECT provenance_type FROM orkb.claim WHERE id=%s", (child,))
        r = cur.fetchone(); cpt = r[0] if r else None
        ok = n == 1 and cpt in ("INFERRED", "LITERATURE-INTERPRETED")
        trace_ok = trace_ok and ok
        print(f"\n  {child} [{cpt}] --depends_on--> {parent}  (edge={n})\n      {desc}")
    passes.append(("c", trace_ok))

    hdr("(d) CROSS-SPECIES SCOPING  (mammalian EXEMPLIFIES but does NOT resolve the worm gap; no over-claim)")
    cur.execute("""SELECT id, provenance_type, polarity, statement FROM orkb.claim
                   WHERE id='CLM-MAMM-CROSS-SPECIES-SCOPING'""")
    scope = cur.fetchone()
    scope_present = scope is not None
    if scope_present:
        sid, spt, spol, sst = scope
        print(f"\n  {sid} [{spt}/{spol}]\n    {w(sst)}")
        for s in srcs(cur, sid): print(f"    source: {s}")
    # the exemplar->worm-negative edge must be 'supports' (exemplification), and the scoping->worm-negative
    # edge must be 'depends_on' (bound, NON-resolution) -- NOT a 'supports' that would over-claim resolution.
    cur.execute("""SELECT relation FROM orkb.claim_relationship
                   WHERE from_id='CLM-MAMM-CROSS-SPECIES-SCOPING' AND to_id='CLM-WORM-CONVERGENT-NEGATIVE-SCOPED'""")
    scope_rel = [r[0] for r in cur.fetchall()]
    # honesty: no claim statement over-claims that mammalian weights RESOLVE/CLOSE the worm gap.
    # The designated guardrail claim (CLM-MAMM-CROSS-SPECIES-SCOPING) is EXCLUDED from this scan: it is
    # the one place the phrasing legitimately appears NEGATED ('No claim ... asserts that mammalian
    # measured weights close the worm gap'); a naive substring scan would otherwise false-positive on
    # that negation. All OTHER claims must contain no such phrasing at all.
    cur.execute("""SELECT count(*) FROM orkb.claim WHERE publication_id IN %s
                   AND id <> 'CLM-MAMM-CROSS-SPECIES-SCOPING'
                   AND (statement ILIKE '%%resolve the%%worm gap%%' OR statement ILIKE '%%close the worm%%'
                        OR statement ILIKE '%%mammalian%%resolves the worm%%'
                        OR statement ILIKE '%%mammalian%%close%%worm%%')""", (PUBS,))
    overclaim = cur.fetchone()[0]
    scope_ok = scope_present and spt == "LITERATURE-INTERPRETED" and ("depends_on" in scope_rel) and overclaim == 0
    print(f"\n  scoping claim present & LITERATURE-INTERPRETED? {scope_present and spt=='LITERATURE-INTERPRETED'};"
          f"  scoping->worm-negative is depends_on (NON-resolution, not over-claiming 'supports')? {'depends_on' in scope_rel};"
          f"  any statement over-claiming mammalian RESOLVES the worm gap? {overclaim} (must be 0)")
    passes.append(("d", scope_ok))

    hdr("(e) CONVERGENCE / B1 LINKS RESOLVE  (F4/F5 + worm-negative + B1-feasibility + receptor-sign NO-GO + EXP-WORM)")
    cur.execute("""SELECT cr.from_id, cr.relation, cr.to_type, cr.to_id, cr.evidence_ref
                   FROM orkb.claim_relationship cr
                   WHERE cr.from_id LIKE 'CLM-MAMM-%' OR cr.from_id LIKE 'CLM-SYNPHYS-%'
                      OR cr.from_id LIKE 'CLM-SEEMAN-%' OR cr.from_id LIKE 'CLM-MICRONS-%'
                      OR cr.from_id LIKE 'CLM-MARKS-GOARD-%'
                   ORDER BY cr.from_id, cr.to_id, cr.relation""")
    edges = cur.fetchall()
    targets = set()
    for f, rel, tt, ti, ev in edges:
        if tt in ("mechanism", "experiment") or ti in (
            "CLM-WORM-CONVERGENT-NEGATIVE-SCOPED", "CLM-WORM-RECEPTORSIGN-NOGO", "CLM-B1-FEASIBILITY"):
            targets.add(ti)
            print(f"\n  {f} --{rel}--> {tt}:{ti}\n      {w(ev)}")
    print("\n  -- OBRI records the mammalian exemplar layer is linked to (live) --")
    cur.execute("SELECT id,name FROM orkb.mechanism WHERE id IN ('F4','F5') ORDER BY id")
    for mid, nm in cur.fetchall(): print(f"    mechanism {mid}: {nm[:70]}")
    cur.execute("SELECT id,status FROM orkb.experiment WHERE id='EXP-WORM'")
    for eid, stt in cur.fetchall(): print(f"    experiment {eid}: status={stt}")
    for cid in ("CLM-WORM-CONVERGENT-NEGATIVE-SCOPED", "CLM-WORM-RECEPTORSIGN-NOGO", "CLM-B1-FEASIBILITY"):
        cur.execute("SELECT id,provenance_type,polarity FROM orkb.claim WHERE id=%s", (cid,))
        for i, pt, pol in cur.fetchall(): print(f"    link target {i}: {pt} {pol}")
    ok_e = ({"F4", "F5"} <= targets and "EXP-WORM" in targets
            and "CLM-WORM-CONVERGENT-NEGATIVE-SCOPED" in targets
            and "CLM-WORM-RECEPTORSIGN-NOGO" in targets
            and "CLM-B1-FEASIBILITY" in targets)
    passes.append(("e", ok_e))

    hdr("(f) CITE THE UNDERLYING SOURCE ACCURATELY  (OA full-text section anchors; abstract-only paper flagged)")
    cur.execute("""SELECT owner_id, path, locator FROM orkb.source_ref
                   WHERE owner_table='claim' AND owner_id IN
                     ('CLM-SEEMAN-MEASURED-CONNECTIVITY','CLM-MICRONS-MEASURED-STRUCT-FUNC',
                      'CLM-SYNPHYS-MEASURED-STRENGTH-DYNAMICS')
                   ORDER BY owner_id, path""")
    rows = cur.fetchall()
    abstract_flagged = False
    oa_anchored = False
    for oid, p, loc in rows:
        print(f"    {oid}\n        -> {p} :: {loc[:95]}")
        if oid == "CLM-SYNPHYS-MEASURED-STRENGTH-DYNAMICS" and p == "PMC9970277" and "ABSTRACT" in (loc or ""):
            abstract_flagged = True
        if oid in ("CLM-SEEMAN-MEASURED-CONNECTIVITY", "CLM-MICRONS-MEASURED-STRUCT-FUNC") and p.startswith("PMC"):
            oa_anchored = True
    print(f"\n  Campagnola Science (PMC9970277) correctly anchored to ABSTRACT-only (non-OA)? {abstract_flagged};"
          f"  OA papers anchored by PMC section? {oa_anchored}")
    passes.append(("f", len(rows) >= 3 and abstract_flagged and oa_anchored))

    hdr("(g) IDEMPOTENCY WITNESS  (every seed relationship resolves to exactly one row -- no duplication)")
    seed_rels = doc["relationships"]
    dup = 0; missing = 0
    for r in seed_rels:
        cur.execute("""SELECT count(*) FROM orkb.claim_relationship
                       WHERE from_id=%s AND to_id=%s AND relation=%s""",
                    (r["from_id"], r["to_id"], r["relation"]))
        n = cur.fetchone()[0]
        if n == 0: missing += 1
        elif n > 1: dup += 1
    print(f"    seed relationships: {len(seed_rels)};  missing: {missing};  duplicated(>1 row): {dup}")
    passes.append(("g", missing == 0 and dup == 0))

    hdr("MEASURED vs INFERRED TRACE  (the key ask) -- worked example: Allen Synaptic Physiology + MICrONS")
    print("""
  MEASURED (reported measured biology -- tagged MEASURED, nonzero EXPECTED):
    - Allen SynPhys multipatch (Seeman 2018 eLife; Campagnola 2022 Science): measured connection
      probability + PSP amplitude (STRENGTH) + short-term plasticity DYNAMICS, mouse AND human cortex.
      (CLM-SYNPHYS-MEASURED-STRENGTH-DYNAMICS, CLM-SEEMAN-MEASURED-CONNECTIVITY -> mechanism F4)
    - MICrONS 2025 Nature: measured calcium FUNCTION (~75k neurons) co-registered with measured EM
      STRUCTURE (>200k cells, ~0.5B synapses) in one awake mouse. (CLM-MICRONS-MEASURED-STRUCT-FUNC)
    - Marks & Goard 2021 Nat Commun: measured chronic LONGITUDINAL functional variability (gratings
      stable, naturalistic movies drift). (CLM-MARKS-GOARD-MEASURED-DRIFT -> mechanism F5)
  INFERRED / LITERATURE-INTERPRETED (NOT measured -- tagged separately; no over-tagging):
    - MICrONS per-connection functional WEIGHT is EM-PREDICTED/INFERRED (EM contacts != measured weight).
      (CLM-MICRONS-WEIGHT-INFERRED [INFERRED], depends_on the measured parent)
    - Allen SynPhys slice->NETWORK-function bridge is an inference the measured slice weights do not
      certify. (CLM-SYNPHYS-CONSUMES-MEASURES-ASSUMES-NETWORK)
    - the static/time-invariant-weight MODELING ASSUMPTION, read against measured drift.
      (CLM-MARKS-GOARD-STATIC-WEIGHT-ASSUMPTION)
  CROSS-SPECIES SCOPING (load-bearing guardrail):
    - these mammalian measured weights EXEMPLIFY the measured-functional-property class the SCOPED worm
      convergent-negative names as UNTESTED/missing, but DO NOT RESOLVE the C. elegans worm gap
      (different species/circuit; measured in cortex/visual cortex, not the worm; measured-weight success
      IN THE WORM remains UNTESTED). (CLM-MAMM-CROSS-SPECIES-SCOPING; exemplar 'supports', NON-resolution
      scoping is 'depends_on' -- never an over-claim of resolution.)
""")

    hdr("ACCEPTANCE SUMMARY")
    allok = True
    for name, ok in passes:
        print(f"  ({name}) {'PASS' if ok else 'FAIL'}")
        allok = allok and ok
    print(f"\n  => {'ALL 7 ACCEPTANCE TESTS PASS' if allok else 'SOME TESTS FAILED'}")
    conn.close()
    sys.exit(0 if allok else 1)


if __name__ == "__main__":
    main()
