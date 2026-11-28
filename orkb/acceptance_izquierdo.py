#!/usr/bin/env python3
"""ORKB Izquierdo-Beer neuromechanical primary-source ACCEPTANCE TESTS (Wave 7).

Runs the owner's acceptance queries + the CONSUMES-vs-ASSUMES-vs-VALIDATES trace against the live
ORKB for the C. elegans embodied-MODEL layer (Izquierdo & Beer 2013 klinotaxis; Izquierdo & Beer
2018 head-to-tail; Olivares, Izquierdo & Beer 2018 + 2021 forward-locomotion / VNC CPG). Prints
exactly what an agent would retrieve, and asserts the honesty discipline (MODEL-PREDICTED /
LITERATURE-INTERPRETED only; NEVER MEASURED). Read-only; no writes.

Tests:
  (a) publications present (all 4, incl. the abstract-only non-OA head-to-tail paper)
  (b) claims present with correct provenance -- 0 MEASURED leakage, both provenance types present
  (c) consumes-vs-assumes recorded (the assumes/non-identifiability claims + their sources)
  (d) model resources present (metadata-only simulation software)
  (e) convergence links resolve (F3/F7 + EXP-WORM + receptor-sign NO-GO + SCOPED convergent-negative)
  (f) sources cite the open-access full text by section anchor (and flag the abstract-only paper)
  (g) idempotency witness: every seed relationship resolves to exactly one row (no duplication)

Env ORKB_DSN (default host=localhost port=5440 dbname=orkb user=orkb).
"""
from __future__ import annotations
import os, sys, json, textwrap
from pathlib import Path
import psycopg2

DSN = os.environ.get("ORKB_DSN", "host=localhost port=5440 dbname=orkb user=orkb")
HERE = Path(__file__).resolve().parent
SEED = Path(os.environ.get("ORKB_PRIMARY_SRC", HERE / "seed" / "izquierdo_primary_source.json"))

KLINO = "10.1371/journal.pcbi.1002890"
HEADTOTAIL = "10.1098/rstb.2017.0374"
OLIV2018 = "10.1162/netn_a_00036"
OLIV2021 = "10.3389/fncom.2021.572339"
PUBS = (KLINO, HEADTOTAIL, OLIV2018, OLIV2021)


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

    hdr("(a) PUBLICATIONS PRESENT  (all 4 Izquierdo-Beer papers; head-to-tail flagged abstract-only/non-OA)")
    cur.execute("SELECT id,year,license FROM orkb.publication WHERE id IN %s ORDER BY year, id", (PUBS,))
    pubrows = cur.fetchall()
    for pid, yr, lic in pubrows:
        print(f"    {pid}  ({yr})  license={w(lic, 88)}")
    passes.append(("a", len(pubrows) == 4))

    hdr("(b) WHAT IS MODEL-PREDICTED vs LITERATURE-INTERPRETED  (MUST be NO 'MEASURED')")
    cur.execute("""SELECT provenance_type, count(*), string_agg(id,', ' ORDER BY id)
                   FROM orkb.claim WHERE publication_id IN %s
                   GROUP BY provenance_type ORDER BY provenance_type""", (PUBS,))
    provs = {}
    for pt, n, ids in cur.fetchall():
        provs[pt] = n
        print(f"\n  [{pt}]  ({n})\n      {w(ids)}")
    no_measured = "MEASURED" not in provs
    has_both = provs.get("MODEL-PREDICTED", 0) >= 1 and provs.get("LITERATURE-INTERPRETED", 0) >= 1
    print(f"\n  honesty check: no MEASURED claim among the model layer? {no_measured};  "
          f"both MODEL-PREDICTED and LITERATURE-INTERPRETED present? {has_both}")
    passes.append(("b", no_measured and has_both and sum(provs.values()) == 13))

    hdr("(c) CONSUMES-vs-ASSUMES + NON-IDENTIFIABILITY  (the key ask; with source anchors)")
    cur.execute("""SELECT id,polarity,statement FROM orkb.claim
                   WHERE id IN ('CLM-IZQ-KLINOTAXIS-ASSUMES-EVOLVED','CLM-IZQ-KLINOTAXIS-NONIDENTIFIABILITY',
                                'CLM-OLIVARES-ASSUMES-EVOLVED','CLM-OLIVARES-NONIDENTIFIABILITY',
                                'CLM-IZQ-KLINOTAXIS-CONSUMES-WIRING','CLM-OLIVARES-CONSUMES-ANATOMY')
                   ORDER BY id""")
    rows = cur.fetchall()
    for cid, pol, st in rows:
        print(f"\n  {cid} [{pol}]\n    {w(st)}")
        for s in srcs(cur, cid): print(f"    source: {s}")
    passes.append(("c", len(rows) == 6))

    hdr("(d) MODEL RESOURCES  (evolved simulation software, METADATA only -- not measured data)")
    cur.execute("""SELECT id,name,availability,primary_pub_doi FROM orkb.dataset
                   WHERE id IN ('RESOURCE:izquierdo_klinotaxis_model','RESOURCE:izquierdo_locomotion_model') ORDER BY id""")
    dsrows = cur.fetchall()
    for did, nm, av, ppd in dsrows:
        print(f"\n  RESOURCE {did} [avail={av}, primary_pub={ppd}]\n    {w(nm)}")
    cur.execute("SELECT id,description FROM orkb.model WHERE id IN ('model:izquierdo-klinotaxis','model:izquierdo-locomotion') ORDER BY id")
    mrows = cur.fetchall()
    print("\n  -- captured models --")
    for mid, desc in mrows: print(f"    {mid}: {w(desc, 94)}")
    passes.append(("d", len(dsrows) == 2 and len(mrows) == 2))

    hdr("(e) COMPARE AGAINST OBRI  (biofidelity F1/F3/F4/F7 + EXP-WORM + receptor-sign NO-GO + SCOPED convergent-negative)")
    cur.execute("""SELECT cr.from_id, cr.relation, cr.to_type, cr.to_id, cr.evidence_ref
                   FROM orkb.claim_relationship cr
                   WHERE cr.from_id LIKE 'CLM-IZQ-%' OR cr.from_id LIKE 'CLM-OLIVARES-%' OR cr.from_id LIKE 'CLM-IZQUIERDO-%'
                   ORDER BY cr.from_id, cr.to_id, cr.relation""")
    edges = cur.fetchall()
    obri_targets = set()
    for f, rel, tt, ti, ev in edges:
        if tt in ("mechanism", "experiment") or ti in ("CLM-WORM-RECEPTORSIGN-NOGO", "CLM-WORM-CONVERGENT-NEGATIVE-SCOPED"):
            obri_targets.add(ti)
            print(f"\n  {f} --{rel}--> {tt}:{ti}\n      {w(ev)}")
    print("\n  -- OBRI records the model layer is linked to --")
    cur.execute("SELECT id,name,status_representation FROM orkb.mechanism WHERE id IN ('F1','F3','F4','F7') ORDER BY id")
    for mid, nm, sr in cur.fetchall(): print(f"    mechanism {mid}: {nm[:60]} [{sr}]")
    cur.execute("SELECT id,status,verdict FROM orkb.experiment WHERE id='EXP-WORM'")
    for eid, stt, vd in cur.fetchall(): print(f"    experiment {eid}: status={stt} verdict={vd}")
    for cid in ("CLM-WORM-RECEPTORSIGN-NOGO", "CLM-WORM-CONVERGENT-NEGATIVE-SCOPED"):
        cur.execute("SELECT id,provenance_type,polarity FROM orkb.claim WHERE id=%s", (cid,))
        for i, pt, pol in cur.fetchall(): print(f"    convergence target {i}: {pt} {pol}")
    ok_e = ({"F1", "F3", "F4", "F7"} <= obri_targets and "EXP-WORM" in obri_targets
            and "CLM-WORM-RECEPTORSIGN-NOGO" in obri_targets
            and "CLM-WORM-CONVERGENT-NEGATIVE-SCOPED" in obri_targets)
    passes.append(("e", ok_e))

    hdr("(f) CITE THE UNDERLYING SOURCE ACCURATELY  (OA full-text section anchors; abstract-only paper flagged)")
    cur.execute("""SELECT owner_id, path, locator FROM orkb.source_ref
                   WHERE owner_table='claim' AND owner_id IN
                     ('CLM-IZQ-KLINOTAXIS-CONSUMES-WIRING','CLM-OLIVARES-ASSUMES-EVOLVED','CLM-IZQ-LOCOMOTION-MODEL')
                   ORDER BY owner_id, path""")
    rows = cur.fetchall()
    abstract_flagged = False
    for oid, p, loc in rows:
        print(f"    {oid}\n        -> {p} :: {loc[:95]}")
        if oid == "CLM-IZQ-LOCOMOTION-MODEL" and p == "PMC6158225" and "ABSTRACT" in (loc or ""):
            abstract_flagged = True
    print(f"\n  head-to-tail (PMC6158225) correctly anchored to ABSTRACT-only (non-OA)? {abstract_flagged}")
    passes.append(("f", len(rows) >= 3 and abstract_flagged))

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

    hdr("CONSUMES vs ASSUMES vs VALIDATES TRACE  (the key ask) -- worked example: Izquierdo & Beer klinotaxis (2013)")
    print("""
  CONSUMES (MEASURED substrate, read as input):
    - the C. elegans connectome TOPOLOGY -- the minimal klinotaxis circuit (ASE -> AIY/AIZ -> SMB/SMD)
      is extracted by a breadth-first search of the connectome; 'the model is constrained to known
      neuroanatomy'. (CLM-IZQ-KLINOTAXIS-CONSUMES-WIRING -> dataset connectome:Cook2019; same wiring OBRI consumes)
  ASSUMES / OPTIMIZES (model-set, NON-IDENTIFIABLE -- NOT measured):
    - 'The strength and polarity of the connections are still unknown' -- signs + weights taken from
      the best EVOLVED network; per-neuron time-constants/biases evolved; electrical-synapse nature unknown.
      (CLM-IZQ-KLINOTAXIS-ASSUMES-EVOLVED -> mechanisms F1 sign + F3 dynamics + F4 weights)
  VALIDATES (qualitatively; emergent, not fit):
    - the evolved ensemble reproduces the sinusoidal turning-bias relationships of real worms as an
      'emergent property ... not explicitly [selected] for'; framed as a 'semi-automated hypothesis
      generator', NOT a held-out neural prediction. (CLM-IZQ-KLINOTAXIS-VALIDATES)
  NON-IDENTIFIABILITY (authors' own words):
    - 'The result of evolutionary optimization is not a unique model, but rather an ensemble of possible
      models ... the underconstrained nature of optimization' (2013); 'a massively under-constrained
      problem' (Olivares 2021). (CLM-IZQ-KLINOTAXIS-NONIDENTIFIABILITY / CLM-OLIVARES-NONIDENTIFIABILITY)
  => The models CONSUME the same measured wiring OBRI consumes, but ASSUME/evolve exactly the
     signs/weights/dynamics OBRI treats as the binding gap, and VALIDATE only qualitatively -- so they are
     MODEL-PREDICTED / LITERATURE-INTERPRETED, never MEASURED ground truth. This CONVERGES with the EXP-WORM
     receptor-sign NO-GO, the SCOPED worm convergent-negative, and OBRI's digital-worm conclusion.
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
