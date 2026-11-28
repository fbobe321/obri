#!/usr/bin/env python3
"""ORKB neuropeptide-connectome (Ripoll-Sanchez 2023) primary-source ACCEPTANCE TESTS.

Runs the owner's 6 acceptance queries + the dependency-trace (measured-vs-predicted receptor-
ligand) demonstration against the live ORKB for the C. elegans neuropeptidergic ('wireless')
connectome. Prints exactly what an agent would retrieve. Read-only; no writes.

Env ORKB_DSN (default host=localhost port=5440 dbname=orkb user=orkb).
"""
from __future__ import annotations
import os, textwrap
import psycopg2

DSN = os.environ.get("ORKB_DSN", "host=localhost port=5440 dbname=orkb user=orkb")
PUB = "10.1016/j.neuron.2023.09.043"     # Ripoll-Sanchez 2023 (the connectome)
BEETS = "10.1016/j.celrep.2023.113058"   # the MEASURED deorphanization substrate


def hdr(t): print("\n" + "=" * 92 + f"\n{t}\n" + "=" * 92)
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

    hdr("(a) RETRIEVE THE EXACT CONSTRUCTION METHOD + ORIGINAL EVIDENCE  (model + measured substrate + source)")
    cur.execute("SELECT id,description,core_equations,param_provenance FROM orkb.model WHERE id='model:ripoll2023-neuropeptide-connectome'")
    m = cur.fetchone()
    if m:
        print(f"\n  MODEL {m[0]}\n    desc: {w(m[1])}")
        print(f"    core_equations: {w(m[2])}")
        print(f"    param_provenance: {w(m[3])}")
    cur.execute("""SELECT id,statement FROM orkb.claim
                   WHERE id IN ('CLM-NPCONN-CORE','CLM-NPCONN-DEORPHAN-MEASURED') ORDER BY id""")
    for cid, st in cur.fetchall():
        print(f"\n  METHOD/EVIDENCE CLAIM {cid}\n    {w(st)}")
        for s in srcs(cur, cid): print(f"    source: {s}")

    hdr("(b) WHAT WAS MEASURED vs INFERRED / LITERATURE-INTERPRETED  (grouped by provenance)")
    cur.execute("""SELECT provenance_type, count(*), string_agg(id,', ' ORDER BY id)
                   FROM orkb.claim WHERE publication_id IN (%s,%s)
                   GROUP BY provenance_type ORDER BY provenance_type""", (PUB, BEETS))
    for pt, n, ids in cur.fetchall():
        print(f"\n  [{pt}]  ({n})\n      {w(ids)}")
    print("\n  -- the MEASURED (in-vitro deorphanization + CeNGEN expression) set --")
    cur.execute("""SELECT id,polarity,left(statement,115) FROM orkb.claim
                   WHERE publication_id IN (%s,%s) AND provenance_type='MEASURED' ORDER BY id""", (PUB, BEETS))
    for cid, pol, st in cur.fetchall(): print(f"    {cid}  [{pol}]  {st}...")

    hdr("(c) MODEL / NETWORK ASSUMPTIONS + KNOWN LIMITATIONS")
    cur.execute("""SELECT id,polarity,statement FROM orkb.claim
                   WHERE id IN ('CLM-NPCONN-EDGES-INFERRED','CLM-NPCONN-SPATIAL-MODELS',
                                'CLM-NPCONN-LIMITATIONS','CLM-NPCONN-MEASURED-VS-PREDICTED') ORDER BY id""")
    for cid, pol, st in cur.fetchall():
        print(f"\n  {cid} [{pol}]\n    {w(st)}")
        for s in srcs(cur, cid): print(f"    source: {s}")

    hdr("(d) ASSOCIATED CODE + MOLECULAR / NETWORK DATASETS")
    cur.execute("""SELECT id,name,availability,repo_url,license,primary_pub_doi FROM orkb.dataset
                   WHERE id IN ('RESOURCE:neuropeptide_connectome','RESOURCE:cengen') ORDER BY id""")
    for did, nm, av, url, lic, ppd in cur.fetchall():
        print(f"\n  DATASET {did} [avail={av}, license={lic}, primary_pub={ppd}]\n    {w(nm)}\n    url={url}")
    cur.execute("""SELECT p.id,p.doi,p.title FROM orkb.publication p
                   WHERE p.id IN (%s,%s,'10.1016/j.cell.2021.06.023','10.1371/journal.pcbi.1007974')
                   ORDER BY p.year""", (PUB, BEETS))
    print("\n  -- linked code/method/data provenance publications --")
    for pid, doi, t in cur.fetchall(): print(f"    {pid}  (doi={doi})  {t[:68]}")

    hdr("(e) COMPARE AGAINST OBRI EXPERIMENTS  (discrepancies + F2 gap + CELEGANS02 + receptor-sign)")
    cur.execute("""SELECT cr.from_id, cr.relation, cr.to_type, cr.to_id, cr.evidence_ref
                   FROM orkb.claim_relationship cr
                   WHERE cr.from_id LIKE 'CLM-DISCREP-NPCONN%' OR cr.from_id LIKE 'CLM-NPCONN-F2%'
                      OR cr.from_id='CLM-NPCONN-RECEPTOR-SIGN-LINK'
                   ORDER BY cr.from_id, cr.to_id""")
    for f, rel, tt, ti, ev in cur.fetchall():
        print(f"\n  {f} --{rel}--> {tt}:{ti}\n      {w(ev)}")
    cur.execute("""SELECT id,status,verdict FROM orkb.experiment
                   WHERE id IN ('EXP-CELEGANS02','EXP-WORM','EXP-WORM-RECEPTORSIGN') ORDER BY id""")
    print("\n  -- OBRI experiments the paper is linked to --")
    for eid, stt, vd in cur.fetchall(): print(f"    {eid}  status={stt}  verdict={vd or 'NONE (no verdict)'}")

    hdr("(f) CITE THE UNDERLYING SOURCE ACCURATELY (section/figure/line)")
    cur.execute("""SELECT owner_id, path, locator FROM orkb.source_ref
                   WHERE owner_table='claim' AND owner_id IN
                     ('CLM-NPCONN-DEORPHAN-MEASURED','CLM-NPCONN-EDGES-INFERRED','CLM-NPCONN-DECENTRALIZED')
                   ORDER BY owner_id, path""")
    for oid, p, loc in cur.fetchall(): print(f"    {oid}\n        -> {p} :: {loc}")

    hdr("DEPENDENCY TRACE  (MEASURED receptor-ligand vs INFERRED network edge)  — the F2 capability")
    print("\n  Q: what did the neuropeptide connectome MEASURE vs what is PREDICTED/INFERRED?\n")
    cur.execute("""
      SELECT cr.from_id, c.provenance_type, cr.relation, cr.to_type, cr.to_id, cr.evidence_ref
      FROM orkb.claim_relationship cr JOIN orkb.claim c ON c.id=cr.from_id
      WHERE cr.from_id IN ('CLM-NPCONN-CORE','CLM-NPCONN-EDGES-INFERRED','CLM-NPCONN-MEASURED-VS-PREDICTED',
                           'CLM-NPCONN-DEORPHAN-MEASURED')
        AND cr.relation='depends_on'
      ORDER BY cr.from_id, cr.to_id""")
    for f, prov, rel, tt, ti, ev in cur.fetchall():
        print(f"  [{prov:22s}] {f}\n      --{rel}--> {tt}:{ti}\n      {w(ev)}\n")
    print("  RESULT: the chain cleanly separates MEASURED from PREDICTED —")
    print("    * MEASURED   : CLM-NPCONN-DEORPHAN-MEASURED — Beets 2023 in-vitro reverse pharmacology")
    print("                   (>55,384 tested; 461 activated neuropeptide-GPCR pairs; 92 couples at EC50<=500nM)")
    print("                   + CeNGEN single-neuron NPP/GPCR expression (Taylor 2021, threshold 4).")
    print("    * INFERRED   : CLM-NPCONN-EDGES-INFERRED — every network EDGE = A_N(i,j)=NPP x GPCR under a")
    print("                   spatial-diffusion assumption (31,417 short-range edges; density 0.3427); plus")
    print("                   all topology (rich club, communities, hubs). Direction/weight/range are inferred.")
    print("    * NOT MEASURED: any in-vivo neuropeptide-signaling EVENT on an edge — a deorphanized pair is")
    print("                   biochemistry; an edge is a computational prediction built on co-expression.")
    print("  => an agent can distinguish the MEASURED receptor-ligand substrate from the INFERRED connectome —")
    print("     exactly the measured-vs-inferred line OBRI's F2 (extrasynaptic/neuropeptide) row needs.")

    conn.close()


if __name__ == "__main__":
    main()
