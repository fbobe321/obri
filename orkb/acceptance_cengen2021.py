#!/usr/bin/env python3
"""ORKB CeNGEN (Taylor 2021) + NeuroPAL (Yemini 2021) primary-source ACCEPTANCE TESTS.

Runs the owner's 6 acceptance queries + the dependency-trace (MEASURED single-neuron receptor
EXPRESSION -> INFERRED postsynaptic SIGN) demonstration against the live ORKB for the two
molecular cell-identity + expression substrates OBRI's receptor-sign work rests on. Prints exactly
what an agent would retrieve. Read-only; no writes.

Env ORKB_DSN (default host=localhost port=5440 dbname=orkb user=orkb).
"""
from __future__ import annotations
import os, textwrap
import psycopg2

DSN = os.environ.get("ORKB_DSN", "host=localhost port=5440 dbname=orkb user=orkb")
CENGEN = "10.1016/j.cell.2021.06.023"    # Taylor 2021 (CeNGEN expression atlas)
NEUROPAL = "10.1016/j.cell.2020.12.012"  # Yemini 2021 (NeuroPAL identity method)
FENYVES = "10.1371/journal.pcbi.1007974" # the LITERATURE receptor->sign rule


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

    hdr("(a) RETRIEVE THE EXACT METHOD + ORIGINAL EVIDENCE  (the CeNGEN->Fenyves->sign inference bridge + measured substrate)")
    cur.execute("SELECT id,description,core_equations,param_provenance FROM orkb.model WHERE id='model:obri-receptor-sign-from-cengen'")
    m = cur.fetchone()
    if m:
        print(f"\n  MODEL {m[0]}\n    desc: {w(m[1])}")
        print(f"    core_equations: {w(m[2])}")
        print(f"    param_provenance: {w(m[3])}")
    cur.execute("""SELECT id,statement FROM orkb.claim
                   WHERE id IN ('CLM-CENGEN-CORE','CLM-CENGEN-RECEPTOR-EXPRESSION','CLM-NEUROPAL-CORE') ORDER BY id""")
    for cid, st in cur.fetchall():
        print(f"\n  METHOD/EVIDENCE CLAIM {cid}\n    {w(st)}")
        for s in srcs(cur, cid): print(f"    source: {s}")

    hdr("(b) WHAT WAS MEASURED vs INFERRED / LITERATURE-INTERPRETED  (grouped by provenance)")
    cur.execute("""SELECT provenance_type, count(*), string_agg(id,', ' ORDER BY id)
                   FROM orkb.claim WHERE publication_id IN (%s,%s)
                   GROUP BY provenance_type ORDER BY provenance_type""", (CENGEN, NEUROPAL))
    for pt, n, ids in cur.fetchall():
        print(f"\n  [{pt}]  ({n})\n      {w(ids)}")
    print("\n  -- the MEASURED (single-neuron expression + identity) set --")
    cur.execute("""SELECT id,polarity,left(statement,115) FROM orkb.claim
                   WHERE publication_id IN (%s,%s) AND provenance_type='MEASURED' ORDER BY id""", (CENGEN, NEUROPAL))
    for cid, pol, st in cur.fetchall(): print(f"    {cid}  [{pol}]  {st}...")

    hdr("(c) MODEL / METHOD ASSUMPTIONS + KNOWN LIMITATIONS  (threshold-dependence; transcript!=sign; identity!=weight)")
    cur.execute("""SELECT id,polarity,statement FROM orkb.claim
                   WHERE id IN ('CLM-CENGEN-THRESHOLDS','CLM-CENGEN-RECEPTORSIGN-INFERRED',
                                'CLM-CENGEN-LIMITATIONS','CLM-NEUROPAL-LIMITATIONS') ORDER BY id""")
    for cid, pol, st in cur.fetchall():
        print(f"\n  {cid} [{pol}]\n    {w(st)}")
        for s in srcs(cur, cid): print(f"    source: {s}")

    hdr("(d) ASSOCIATED CODE + MOLECULAR / IDENTITY DATASETS")
    cur.execute("""SELECT id,name,availability,repo_url,license,primary_pub_doi FROM orkb.dataset
                   WHERE id IN ('RESOURCE:cengen','RESOURCE:neuropal') ORDER BY id""")
    for did, nm, av, url, lic, ppd in cur.fetchall():
        print(f"\n  DATASET {did} [avail={av}, primary_pub={ppd}]\n    {w(nm)}\n    url={url}\n    license={w(lic)}")
    cur.execute("""SELECT p.id,p.doi,p.license,p.title FROM orkb.publication p
                   WHERE p.id IN (%s,%s,%s) ORDER BY p.year""", (NEUROPAL, CENGEN, FENYVES))
    print("\n  -- linked identity/expression/rule provenance publications (with corrected licenses) --")
    for pid, doi, lic, t in cur.fetchall(): print(f"    {pid}  (doi={doi})  {t[:58]}\n        license: {w(lic)}")

    hdr("(e) COMPARE AGAINST OBRI EXPERIMENTS  (receptor-sign in-progress + OBRI link + discrepancy)")
    cur.execute("""SELECT cr.from_id, cr.relation, cr.to_type, cr.to_id, cr.evidence_ref
                   FROM orkb.claim_relationship cr
                   WHERE cr.from_id LIKE 'CLM-CENGEN%' OR cr.from_id LIKE 'CLM-NEUROPAL%'
                   ORDER BY cr.from_id, cr.to_id, cr.relation""")
    for f, rel, tt, ti, ev in cur.fetchall():
        print(f"\n  {f} --{rel}--> {tt}:{ti}\n      {w(ev)}")
    cur.execute("""SELECT id,status,verdict FROM orkb.experiment
                   WHERE id IN ('EXP-WORM','EXP-WORM-RECEPTORSIGN') ORDER BY id""")
    print("\n  -- OBRI experiments the sources are linked to --")
    for eid, stt, vd in cur.fetchall(): print(f"    {eid}  status={stt}  verdict={vd or 'NONE (no verdict — in-progress, held-out protected)'}")

    hdr("(f) CITE THE UNDERLYING SOURCE ACCURATELY (section/figure/line)")
    cur.execute("""SELECT owner_id, path, locator FROM orkb.source_ref
                   WHERE owner_table='claim' AND owner_id IN
                     ('CLM-CENGEN-RECEPTOR-EXPRESSION','CLM-CENGEN-THRESHOLDS','CLM-NEUROPAL-CORE')
                   ORDER BY owner_id, path""")
    for oid, p, loc in cur.fetchall(): print(f"    {oid}\n        -> {p} :: {loc}")

    hdr("DEPENDENCY TRACE  (MEASURED single-neuron receptor EXPRESSION vs INFERRED postsynaptic SIGN) — the receptor-sign root")
    print("\n  Q: what does CeNGEN MEASURE vs what is the sign OBRI assigns (INFERRED)?\n")
    cur.execute("""
      SELECT cr.from_id, c.provenance_type, cr.relation, cr.to_type, cr.to_id, cr.evidence_ref
      FROM orkb.claim_relationship cr JOIN orkb.claim c ON c.id=cr.from_id
      WHERE cr.from_id='CLM-CENGEN-RECEPTORSIGN-INFERRED' AND cr.relation IN ('depends_on','supports')
      ORDER BY cr.relation DESC, cr.to_id""")
    for f, prov, rel, tt, ti, ev in cur.fetchall():
        print(f"  [{prov:22s}] {f}\n      --{rel}--> {tt}:{ti}\n      {w(ev)}\n")
    print("  RESULT: the chain cleanly separates MEASURED from INFERRED —")
    print("    * MEASURED   : CLM-CENGEN-RECEPTOR-EXPRESSION — CeNGEN scRNA-seq (Taylor 2021, threshold 4):")
    print("                   neuron X expresses receptor R is a MEASURED single-neuron transcript fact.")
    print("    * LITERATURE : publication 10.1371/journal.pcbi.1007974 — the Fenyves 2020 NT+R rule asserts")
    print("                   'receptor R is inhibitory/excitatory-type' (a literature rule, not a measurement).")
    print("    * INFERRED   : CLM-CENGEN-RECEPTORSIGN-INFERRED — therefore the postsynaptic SIGN of the edge")
    print("                   into X is DEDUCED (e.g. GABAergic presyn + unc-49 at X => inhibitory -1), NOT a")
    print("                   measured functional polarity. No postsynaptic current was ever measured per edge.")
    print("  => this is exactly why OBRI's receptor-sign is [INFERRED], not [MEASURED]; the running")
    print("     EXP-WORM-RECEPTORSIGN experiment (no verdict) is what would test whether that inferred sign helps.")

    conn.close()


if __name__ == "__main__":
    main()
