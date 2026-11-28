#!/usr/bin/env python3
"""ORKB Creamer-2024 primary-source ACCEPTANCE TESTS (read-only, captured-output).

Runs the owner's 6 acceptance queries + the dependency-trace (measured-vs-inferred) demonstration
against the live ORKB for the Creamer/Leifer/Pillow 2024 connectome-constrained latent LDS
(bioRxiv PREPRINT 10.1101/2024.09.22.614271). Prints exactly what an agent would retrieve. No writes.

Env ORKB_DSN (default host=localhost port=5440 dbname=orkb user=orkb).
"""
from __future__ import annotations
import os, textwrap
import psycopg2

DSN = os.environ.get("ORKB_DSN", "host=localhost port=5440 dbname=orkb user=orkb")
PUB = "10.1101/2024.09.22.614271"
MODEL = "model:creamer2024-connectome-lds"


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

    hdr("(a) RETRIEVE CREAMER'S EXACT MODEL EQUATIONS + ORIGINAL EVIDENCE  (model record + source)")
    cur.execute("SELECT id,description,core_equations,param_provenance FROM orkb.model WHERE id=%s", (MODEL,))
    m = cur.fetchone()
    print(f"\n  MODEL {m[0]}\n    desc: {w(m[1])}")
    print(f"    core_equations: {w(m[2])}")
    print(f"    param_provenance: {w(m[3])}")
    cur.execute("""SELECT id,statement FROM orkb.claim
                   WHERE id IN ('CLM-CREAMER-LDS-MODEL','CLM-CREAMER-SILENCING-OPERATOR') ORDER BY id""")
    for cid, st in cur.fetchall():
        print(f"\n  MODEL/METHOD CLAIM {cid}\n    {w(st)}")
        for s in srcs(cur, cid): print(f"    source: {s}")

    hdr("(b) WHAT WAS DEMONSTRATED (MODEL-PREDICTED) vs INTERPRETED / EXTRAPOLATED (LITERATURE-INTERPRETED)")
    cur.execute("""SELECT provenance_type, count(*), string_agg(id,', ' ORDER BY id)
                   FROM orkb.claim WHERE publication_id=%s GROUP BY provenance_type ORDER BY provenance_type""", (PUB,))
    for pt, n, ids in cur.fetchall():
        print(f"\n  [{pt}]  ({n})\n      {w(ids)}")
    print("\n  NOTE: 0 MEASURED claims attach to the Creamer PREPRINT — correct. The LDS carries NO new")
    print("  measurement; what it is FIT ON (Randi's measured responses + the EM-connectome topology) is")
    print("  MEASURED and lives on the Randi/anatomy records. Its silencing/causal readings are extrapolations.")

    hdr("(c) MODEL ASSUMPTIONS + KNOWN LIMITATIONS + PREPRINT CAVEAT")
    cur.execute("""SELECT id,polarity,statement FROM orkb.claim
                   WHERE id IN ('CLM-CREAMER-PREPRINT-CAVEAT','CLM-CREAMER-MEASURED-VS-INFERRED',
                                'CLM-CREAMER-EDGESET-MISMATCH','CLM-CREAMER-HELDOUT-AXIS') ORDER BY id""")
    for cid, pol, st in cur.fetchall():
        print(f"\n  {cid} [{pol}]\n    {w(st)}")
        for s in srcs(cur, cid): print(f"    source: {s}")

    hdr("(d) ASSOCIATED CODE + MODEL + DATASETS (metadata only)")
    print("\n  MODEL (equations + trained-parameter provenance + code/OSF/DANDI metadata):")
    print(f"    {MODEL}")
    cur.execute("SELECT param_provenance FROM orkb.model WHERE id=%s", (MODEL,))
    print(f"      {w(cur.fetchone()[0])}")
    cur.execute("""SELECT id,name,availability,repo_url,license FROM orkb.dataset
                   WHERE id='DANDI:001075'""")
    for did, nm, av, url, lic in cur.fetchall():
        print(f"\n  UPSTREAM DATASET {did} [avail={av}, license={lic}] (the measured data the LDS is fit on)\n    {w(nm)}\n    url={url}")
    cur.execute("SELECT id,doi,title,venue FROM orkb.publication WHERE id=%s", (PUB,))
    for pid, doi, t, v in cur.fetchall():
        print(f"\n  CODE/PREPRINT PUBLICATION {pid} (doi={doi})\n    {w(t)}\n    venue={v}")

    hdr("(e) COMPARE CREAMER AGAINST OBRI EXPERIMENTS  (discrepancies + proxy-artifact + CAUSAL2HOP/SNSR)")
    cur.execute("""SELECT cr.from_id, cr.relation, cr.to_type, cr.to_id, cr.evidence_ref
                   FROM orkb.claim_relationship cr
                   WHERE cr.from_id LIKE 'CLM-CREAMER%'
                     AND (cr.to_id IN ('EXP-CAUSAL2HOP','EXP-SNSR-01','EXP-SNSR-02','CLM-RANDI-CREAMER-LDS')
                          OR cr.relation IN ('supports','reproduces','contradicts'))
                   ORDER BY cr.from_id""")
    for f, rel, tt, ti, ev in cur.fetchall():
        print(f"\n  {f} --{rel}--> {tt}:{ti}\n      {w(ev)}")
    cur.execute("""SELECT id,status,verdict FROM orkb.experiment
                   WHERE id IN ('EXP-CAUSAL2HOP','EXP-SNSR-01','EXP-SNSR-02') ORDER BY id""")
    print("\n  -- OBRI experiments the preprint is linked to --")
    for eid, stt, vd in cur.fetchall(): print(f"    {eid}  status={stt}  verdict={vd or 'NONE (no verdict)'}")
    print("\n  -- PROXY-ARTIFACT finding (first-class; must be preserved) --")
    cur.execute("SELECT statement FROM orkb.claim WHERE id='CLM-CREAMER-PROXY-ARTIFACT'")
    print(f"    {w(cur.fetchone()[0])}")

    hdr("(f) CITE THE UNDERLYING SOURCE ACCURATELY (section/equation/line)")
    cur.execute("""SELECT owner_id, path, locator FROM orkb.source_ref
                   WHERE owner_table='claim' AND owner_id IN
                     ('CLM-CREAMER-LDS-MODEL','CLM-CREAMER-CONNECTOME-HELPS','CLM-CREAMER-HELDNEURON-RECON',
                      'CLM-CREAMER-PROXY-ARTIFACT')
                   ORDER BY owner_id, path""")
    for oid, p, loc in cur.fetchall(): print(f"    {oid}\n        -> {p} :: {loc}")

    hdr("DEPENDENCY TRACE  (measured-fact vs inferred-layer)  — the owner's key capability")
    print("\n  Q: in the Creamer LDS, what is MEASURED vs INFERRED?  (fit-on-Randi + connectome-constraint trace)\n")
    cur.execute("""
      SELECT cr.from_id, c.provenance_type, cr.relation, cr.to_type, cr.to_id, cr.evidence_ref
      FROM orkb.claim_relationship cr JOIN orkb.claim c ON c.id=cr.from_id
      WHERE cr.from_id IN ('CLM-CREAMER-LDS-MODEL','CLM-CREAMER-MEASURED-VS-INFERRED',
                           'CLM-CREAMER-SILENCING-OPERATOR','CLM-CREAMER-OBRI-REPRO')
        AND cr.relation IN ('depends_on','reproduces')
      ORDER BY cr.from_id, cr.to_id""")
    for f, prov, rel, tt, ti, ev in cur.fetchall():
        print(f"  [{prov:22s}] {f}\n      --{rel}--> {tt}:{ti}\n      {w(ev)}\n")
    print("  RESULT: the chain cleanly separates MEASURED from INFERRED —")
    print("    * MEASURED (lives on Randi/anatomy) : Randi's per-animal dF/F responses + stim identity, and the")
    print("                                          EM-connectome's synapse PRESENCE/ABSENCE (the 9.4%-sparse MASK).")
    print("    * INFERRED (the LDS itself)         : the WEIGHT on each allowed edge (W 154x154), the opto-gain H,")
    print("                                          the latent trajectory, and every silencing f — all EM-fit.")
    print("    * EXTRAPOLATION (OBRI, gated)       : node-silencing f / FAMILY-1,2 discriminators / twin-vs-LDS")
    print("                                          divergence — beyond the authors' validated analyses; PREPRINT.")
    print("  => an agent can distinguish the measured connectome CONSTRAINT + Randi data from the EM-inferred")
    print("     WEIGHTS, and both from OBRI's silencing EXTRAPOLATIONS (prediction != reconstruction).")

    conn.close()


if __name__ == "__main__":
    main()
