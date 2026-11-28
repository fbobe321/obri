#!/usr/bin/env python3
"""ORKB OpenWorm / c302 / BAAIWorm primary-source ACCEPTANCE TESTS (Wave 6).

Runs the owner's 6 acceptance queries + the CONSUMES-vs-ASSUMES-vs-VALIDATES trace against the
live ORKB for the C. elegans MODEL/SIMULATION layer (c302, OpenWorm, BAAIWorm). Prints exactly
what an agent would retrieve, and asserts the honesty discipline (MODEL-PREDICTED / LITERATURE-
INTERPRETED only; NEVER MEASURED). Read-only; no writes.

Env ORKB_DSN (default host=localhost port=5440 dbname=orkb user=orkb).
"""
from __future__ import annotations
import os, sys, textwrap
import psycopg2

DSN = os.environ.get("ORKB_DSN", "host=localhost port=5440 dbname=orkb user=orkb")
C302 = "10.1098/rstb.2017.0379"
OW2014 = "10.3389/fncom.2014.00137"
OW2018 = "10.1098/rstb.2017.0382"
BAAI = "10.1038/s43588-024-00738-w"
PUBS = (C302, OW2014, OW2018, BAAI)


def hdr(t): print("\n" + "=" * 92 + f"\n{t}\n" + "=" * 92)
def w(s, n=100): return "\n      ".join(textwrap.wrap(str(s or ""), n)) or "(none)"


def srcs(cur, cid):
    cur.execute("""SELECT path,locator FROM orkb.source_ref
                   WHERE owner_table='claim' AND owner_id=%s ORDER BY path""", (cid,))
    return [f"{p}{(' :: '+loc[:70]) if loc else ''}" for p, loc in cur.fetchall()]


def main():
    conn = psycopg2.connect(DSN); conn.autocommit = True
    cur = conn.cursor()
    passes = []

    hdr("(a) RETRIEVE THE EXACT METHOD + ORIGINAL EVIDENCE  (each model captured with its assumptions)")
    cur.execute("SELECT id,description,param_provenance FROM orkb.model WHERE id IN ('model:c302','model:openworm','model:baaiworm') ORDER BY id")
    ms = cur.fetchall()
    for mid, desc, pp in ms:
        print(f"\n  MODEL {mid}\n    desc: {w(desc)}\n    param_provenance: {w(pp)}")
    passes.append(("a", len(ms) == 3))

    hdr("(b) WHAT IS MODEL-PREDICTED vs LITERATURE-INTERPRETED  (grouped by provenance — MUST be NO 'MEASURED')")
    cur.execute("""SELECT provenance_type, count(*), string_agg(id,', ' ORDER BY id)
                   FROM orkb.claim WHERE publication_id IN %s
                   GROUP BY provenance_type ORDER BY provenance_type""", (PUBS,))
    rows = cur.fetchall()
    provs = {}
    for pt, n, ids in rows:
        provs[pt] = n
        print(f"\n  [{pt}]  ({n})\n      {w(ids)}")
    no_measured = "MEASURED" not in provs
    has_both = provs.get("MODEL-PREDICTED", 0) >= 1 and provs.get("LITERATURE-INTERPRETED", 0) >= 1
    print(f"\n  honesty check: no MEASURED claim among the model layer? {no_measured};  "
          f"both MODEL-PREDICTED and LITERATURE-INTERPRETED present? {has_both}")
    passes.append(("b", no_measured and has_both))

    hdr("(c) MODEL / METHOD ASSUMPTIONS + KNOWN LIMITATIONS  (consumes-vs-assumes; non-identifiability)")
    cur.execute("""SELECT id,polarity,statement FROM orkb.claim
                   WHERE id IN ('CLM-C302-ASSUMES-DYNAMICS-SIGN','CLM-OPENWORM-ASSUMES-GAPS',
                                'CLM-BAAIWORM-ASSUMES-OPTIMIZES','CLM-BAAIWORM-NONIDENTIFIABILITY',
                                'CLM-C302-LIMITATIONS') ORDER BY id""")
    rows = cur.fetchall()
    for cid, pol, st in rows:
        print(f"\n  {cid} [{pol}]\n    {w(st)}")
        for s in srcs(cur, cid): print(f"    source: {s}")
    passes.append(("c", len(rows) == 5))

    hdr("(d) ASSOCIATED CODE + MODEL RESOURCES  (simulation software, METADATA only — not measured data)")
    cur.execute("""SELECT id,name,availability,repo_url,license,primary_pub_doi FROM orkb.dataset
                   WHERE id IN ('RESOURCE:c302','RESOURCE:openworm','RESOURCE:baaiworm') ORDER BY id""")
    rows = cur.fetchall()
    for did, nm, av, url, lic, ppd in rows:
        print(f"\n  RESOURCE {did} [avail={av}, primary_pub={ppd}]\n    {w(nm)}\n    repo={url}\n    license={w(lic)}")
    cur.execute("SELECT id,doi,year,license FROM orkb.publication WHERE id IN %s ORDER BY year", (PUBS,))
    print("\n  -- the four open-access primary publications --")
    for pid, doi, yr, lic in cur.fetchall(): print(f"    {pid}  ({yr})  license={lic[:48]}")
    passes.append(("d", len(rows) == 3))

    hdr("(e) COMPARE AGAINST OBRI  (biofidelity F3/F7 + EXP-WORM + receptor-sign NO-GO convergence)")
    cur.execute("""SELECT cr.from_id, cr.relation, cr.to_type, cr.to_id, cr.evidence_ref
                   FROM orkb.claim_relationship cr
                   WHERE cr.from_id LIKE 'CLM-C302%' OR cr.from_id LIKE 'CLM-OPENWORM%' OR cr.from_id LIKE 'CLM-BAAIWORM%'
                   ORDER BY cr.from_id, cr.to_id, cr.relation""")
    edges = cur.fetchall()
    obri_targets = set()
    for f, rel, tt, ti, ev in edges:
        if tt in ("mechanism", "experiment") or ti in ("CLM-WORM-RECEPTORSIGN-NOGO",):
            obri_targets.add(ti)
            print(f"\n  {f} --{rel}--> {tt}:{ti}\n      {w(ev)}")
    print("\n  -- OBRI records the model layer is linked to --")
    cur.execute("SELECT id,name,status_representation FROM orkb.mechanism WHERE id IN ('F1','F3','F4','F7') ORDER BY id")
    for mid, nm, sr in cur.fetchall(): print(f"    mechanism {mid}: {nm[:60]} [{sr}]")
    cur.execute("SELECT id,status,verdict FROM orkb.experiment WHERE id='EXP-WORM'")
    for eid, stt, vd in cur.fetchall(): print(f"    experiment {eid}: status={stt} verdict={vd}")
    cur.execute("SELECT id,provenance_type,polarity,review_status FROM orkb.claim WHERE id='CLM-WORM-RECEPTORSIGN-NOGO'")
    for cid, pt, pol, rs in cur.fetchall(): print(f"    convergence target {cid}: {pt} {pol} ({rs})")
    passes.append(("e", {"F3", "F7"} <= obri_targets and "CLM-WORM-RECEPTORSIGN-NOGO" in obri_targets))

    hdr("(f) CITE THE UNDERLYING SOURCE ACCURATELY (section anchors into the open-access full text)")
    cur.execute("""SELECT owner_id, path, locator FROM orkb.source_ref
                   WHERE owner_table='claim' AND owner_id IN
                     ('CLM-C302-CONSUMES-WIRING','CLM-BAAIWORM-ASSUMES-OPTIMIZES','CLM-BAAIWORM-NONIDENTIFIABILITY')
                   ORDER BY owner_id, path""")
    rows = cur.fetchall()
    for oid, p, loc in rows: print(f"    {oid}\n        -> {p} :: {loc[:95]}")
    passes.append(("f", len(rows) >= 3))

    hdr("CONSUMES vs ASSUMES vs VALIDATES TRACE  (the key ask) — worked example: BAAIWorm")
    print("""
  CONSUMES (MEASURED substrate, read as input):
    - all-302-neuron morphologies; connectome + synapse-level structure (Cook/Witvliet EM);
      14 ion-channel classes; sparse single-neuron patch-clamp; neurite distance distributions.
      (CLM-BAAIWORM-CONSUMES -> dataset RESOURCE:connectome_witvliet2021; same wiring axis OBRI consumes)
  ASSUMES / OPTIMIZES (model-set, NON-IDENTIFIABLE — NOT measured):
    - only 5 representative neurons (AWC/AIY/AVA/RIM/VD5) patch-clamp-fit, then params COPIED to
      functional-group members; connection placement randomly sampled; synapse POLARITIES + WEIGHTS
      set by gradient descent to fit a target; neuromuscular coupling a linear reservoir readout.
      (CLM-BAAIWORM-ASSUMES-OPTIMIZES -> mechanisms F3 realistic-dynamics + F4 functional-weights)
  VALIDATES (qualitatively; the authors' own caveat):
    - reproduces closed-loop forward locomotion + perturbation effects, BUT 'this validation primarily
      confirms the effectiveness of our optimization algorithm rather than implying importance of the
      optimized parameters ... just one of the possible solutions'. (CLM-BAAIWORM-NONIDENTIFIABILITY)
  => The model CONSUMES the same measured wiring OBRI consumes, but ASSUMES/optimizes exactly the
     dynamics/signs/weights OBRI treats as the binding gap, and VALIDATES only qualitatively — so it is
     MODEL-PREDICTED / LITERATURE-INTERPRETED, never MEASURED ground truth for the dynamics layer. This
     CONVERGES with the EXP-WORM receptor-sign NO-GO and OBRI's digital-worm conclusion.
""")

    hdr("ACCEPTANCE SUMMARY")
    allok = True
    for name, ok in passes:
        print(f"  ({name}) {'PASS' if ok else 'FAIL'}")
        allok = allok and ok
    print(f"\n  => {'ALL 6 ACCEPTANCE TESTS PASS' if allok else 'SOME TESTS FAILED'}")
    conn.close()
    sys.exit(0 if allok else 1)


if __name__ == "__main__":
    main()
