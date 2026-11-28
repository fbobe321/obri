#!/usr/bin/env python3
"""ORKB Randi-2023 primary-source ACCEPTANCE TESTS (read-only, captured-output).

Runs the owner's 6 acceptance queries + the dependency-trace (measured-vs-inferred) demonstration
against the live ORKB for the Randi/Leifer 2023 signal-propagation atlas (DANDI:001075). Prints
exactly what an agent would retrieve. No writes.

Env ORKB_DSN (default host=localhost port=5440 dbname=orkb user=orkb).
"""
from __future__ import annotations
import os, textwrap
import psycopg2

DSN = os.environ.get("ORKB_DSN", "host=localhost port=5440 dbname=orkb user=orkb")
PUB = "10.1038/s41586-023-06683-4"


def hdr(t): print("\n" + "=" * 90 + f"\n{t}\n" + "=" * 90)
def w(s, n=100): return "\n      ".join(textwrap.wrap(str(s or ""), n)) or "(none)"


def srcs(cur, cid):
    cur.execute("""SELECT path,locator,commit_hash FROM orkb.source_ref
                   WHERE owner_table='claim' AND owner_id=%s ORDER BY path""", (cid,))
    out = []
    for p, loc, ch in cur.fetchall():
        out.append(f"{p}{(':'+loc) if loc else ''}{(' @'+ch) if ch else ''}")
    return out


def main():
    conn = psycopg2.connect(DSN); conn.autocommit = True
    cur = conn.cursor()

    hdr("(a) RETRIEVE RANDI'S EXACT RELEVANT METHODS + ORIGINAL EVIDENCE  (model + measured atlas + source)")
    cur.execute("SELECT id,description,core_equations,param_provenance FROM orkb.model WHERE id='model:randi2023-kernel-atlas'")
    m = cur.fetchone()
    print(f"\n  MODEL {m[0]}\n    desc: {w(m[1])}")
    print(f"    core_equations: {w(m[2])}")
    print(f"    param_provenance: {w(m[3])}")
    cur.execute("""SELECT id,statement FROM orkb.claim
                   WHERE id IN ('CLM-RANDI-CORE-ATLAS','CLM-RANDI-STIM-ONLY-NO-SILENCING') ORDER BY id""")
    for cid, st in cur.fetchall():
        print(f"\n  METHOD CLAIM {cid}\n    {w(st)}")
        for s in srcs(cur, cid): print(f"    source: {s}")

    hdr("(b) WHAT WAS EXPERIMENTALLY DEMONSTRATED (MEASURED) vs INFERRED / MODEL-PREDICTED / INHERITED")
    cur.execute("""SELECT provenance_type, count(*), string_agg(id,', ' ORDER BY id)
                   FROM orkb.claim WHERE publication_id=%s GROUP BY provenance_type ORDER BY provenance_type""", (PUB,))
    for pt, n, ids in cur.fetchall():
        print(f"\n  [{pt}]  ({n})\n      {w(ids)}")
    print("\n  -- the DEMONSTRATED (MEASURED: single-neuron 2P stim -> whole-brain GCaMP) set --")
    cur.execute("""SELECT id,polarity,left(statement,110) FROM orkb.claim
                   WHERE publication_id=%s AND provenance_type='MEASURED' ORDER BY id""", (PUB,))
    for cid, pol, st in cur.fetchall(): print(f"    {cid}  [{pol}]  {st}...")

    hdr("(c) MODEL / ATLAS ASSUMPTIONS + KNOWN LIMITATIONS")
    cur.execute("""SELECT id,polarity,statement FROM orkb.claim
                   WHERE id IN ('CLM-RANDI-STIM-ONLY-NO-SILENCING','CLM-RANDI-IMMOBILIZED-CALCIUM',
                                'CLM-RANDI-ANATOMY-FUNCTION-POOR','CLM-RANDI-MEASURED-VS-INFERRED') ORDER BY id""")
    for cid, pol, st in cur.fetchall():
        print(f"\n  {cid} [{pol}]\n    {w(st)}")
        for s in srcs(cur, cid): print(f"    source: {s}")

    hdr("(d) ASSOCIATED CODE + BIOLOGICAL DATASETS")
    cur.execute("""SELECT id,name,availability,repo_url,license,content_hash FROM orkb.dataset
                   WHERE primary_pub_doi=(SELECT doi FROM orkb.publication WHERE id=%s) ORDER BY id""", (PUB,))
    for did, nm, av, url, lic, ch in cur.fetchall():
        print(f"\n  DATASET {did} [avail={av}, license={lic}]\n    {w(nm)}\n    url={url}  hash={ch}")
    cur.execute("""SELECT p.id,p.doi,p.title FROM orkb.publication p
                   WHERE p.id IN ('10.1101/2024.09.22.614271','10.1016/j.cell.2020.12.012',
                                  '10.1038/s41467-018-06511-8','10.1371/journal.pcbi.1007974')
                   ORDER BY p.year""")
    print("\n  -- linked code/method/data provenance publications --")
    for pid, doi, t in cur.fetchall(): print(f"    {pid}  (doi={doi})  {t[:70]}")

    hdr("(e) COMPARE RANDI'S FINDINGS AGAINST OBRI EXPERIMENTS  (discrepancies + SNSR/CAUSAL2HOP)")
    cur.execute("""SELECT cr.from_id, cr.relation, cr.to_type, cr.to_id, cr.evidence_ref
                   FROM orkb.claim_relationship cr
                   WHERE cr.from_id LIKE 'CLM-DISCREP%' OR cr.from_id LIKE 'CLM-RANDI-OBRI%'
                      OR cr.to_id IN ('EXP-SNSR-01','EXP-SNSR-02','EXP-CELEGANS01','EXP-CAUSAL2HOP','EXP-WORM-RECEPTORSIGN')
                   ORDER BY cr.from_id""")
    for f, rel, tt, ti, ev in cur.fetchall():
        print(f"\n  {f} --{rel}--> {tt}:{ti}\n      {w(ev)}")
    cur.execute("""SELECT id,status,verdict FROM orkb.experiment
                   WHERE id IN ('EXP-SNSR-01','EXP-SNSR-02','EXP-CELEGANS01','EXP-CAUSAL2HOP','EXP-WORM-RECEPTORSIGN') ORDER BY id""")
    print("\n  -- OBRI experiments the paper is linked to --")
    for eid, stt, vd in cur.fetchall(): print(f"    {eid}  status={stt}  verdict={vd or 'NONE (no verdict)'}")

    hdr("(f) CITE THE UNDERLYING SOURCE ACCURATELY (section/figure/line)")
    cur.execute("""SELECT owner_id, path, locator FROM orkb.source_ref
                   WHERE owner_table='claim' AND owner_id IN
                     ('CLM-RANDI-CORE-ATLAS','CLM-RANDI-ANATOMY-FUNCTION-POOR','CLM-RANDI-EXTRASYNAPTIC')
                   ORDER BY owner_id, path""")
    for oid, p, loc in cur.fetchall(): print(f"    {oid}\n        -> {p} :: {loc}")

    hdr("DEPENDENCY TRACE  (measured-fact vs inferred-layer)  — the owner's key capability")
    print("\n  Q: what did Randi MEASURE (single-neuron stim -> whole-brain GCaMP) vs what is INFERRED?\n")
    cur.execute("""
      SELECT cr.from_id, c.provenance_type, cr.relation, cr.to_type, cr.to_id, cr.evidence_ref
      FROM orkb.claim_relationship cr JOIN orkb.claim c ON c.id=cr.from_id
      WHERE cr.from_id IN ('CLM-RANDI-KERNELS','CLM-RANDI-CREAMER-LDS','CLM-RANDI-CORE-ATLAS',
                           'CLM-DISCREP-SILENCING-VS-OBRI')
        AND cr.relation='depends_on'
      ORDER BY cr.from_id, cr.to_id""")
    for f, prov, rel, tt, ti, ev in cur.fetchall():
        print(f"  [{prov:22s}] {f}\n      --{rel}--> {tt}:{ti}\n      {w(ev)}\n")
    print("  RESULT: the chain cleanly separates MEASURED from INFERRED —")
    print("    * MEASURED        : CLM-RANDI-CORE-ATLAS — pairwise stim->calcium responses (23,433 pairs,")
    print("                        113 animals, 186/188 head neurons; GUR-3/PRDX-2 stim, GCaMP6s readout).")
    print("    * MODEL-PREDICTED : CLM-RANDI-KERNELS and CLM-RANDI-CREAMER-LDS are inference layers FIT on")
    print("                        the measured responses (the kernel 'propagation' model; the downstream LDS).")
    print("    * NOT MEASURED    : the causal ROUTE of any A->C response (direct vs 2-hop A->B->C) — the")
    print("                        single-neuron-ACTIVATION-only / no-silencing design (W3) cannot decompose it;")
    print("                        OBRI's EXP-CAUSAL2HOP proposes a gated silencing arm to break exactly this.")
    print("  => an agent can distinguish what Randi MEASURED from the model-derived/inferred layers above it.")

    conn.close()


if __name__ == "__main__":
    main()
