#!/usr/bin/env python3
"""ORKB Shiu-2024 primary-source ACCEPTANCE TESTS (read-only, captured-output).

Runs the owner's 6 acceptance queries + the dependency-trace (measured-vs-inherited) demonstration
against the live ORKB. Prints exactly what an agent would retrieve. No writes.

Env ORKB_DSN (default host=localhost port=5440 dbname=orkb user=orkb).
"""
from __future__ import annotations
import os, textwrap
import psycopg2

DSN = os.environ.get("ORKB_DSN", "host=localhost port=5440 dbname=orkb user=orkb")
PUB = "shiu2024-drosophila-brain-model"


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

    hdr("(a) RETRIEVE SHIU'S EXACT RELEVANT METHODS + ORIGINAL EVIDENCE  (model + equations + source)")
    cur.execute("SELECT id,description,core_equations,param_provenance FROM orkb.model WHERE id='model:shiu2024-lif-brian2'")
    m = cur.fetchone()
    print(f"\n  MODEL {m[0]}\n    desc: {w(m[1])}")
    print(f"    core_equations: {w(m[2])}")
    print(f"    param_provenance: {w(m[3])}")
    cur.execute("""SELECT id,statement FROM orkb.claim
                   WHERE id IN ('CLM-SHIU-SINGLE-WSYN','CLM-SHIU-SIGN-PREDICTED-NT') ORDER BY id""")
    for cid, st in cur.fetchall():
        print(f"\n  METHOD CLAIM {cid}\n    {w(st)}")
        for s in srcs(cur, cid): print(f"    source: {s}")

    hdr("(b) WHAT WAS EXPERIMENTALLY DEMONSTRATED (MEASURED) vs INFERRED / MODEL-PREDICTED / INHERITED")
    cur.execute("""SELECT provenance_type, count(*), string_agg(id,', ' ORDER BY id)
                   FROM orkb.claim WHERE publication_id=%s GROUP BY provenance_type ORDER BY provenance_type""", (PUB,))
    for pt, n, ids in cur.fetchall():
        print(f"\n  [{pt}]  ({n})\n      {w(ids)}")
    print("\n  -- the DEMONSTRATED (MEASURED, validated by opto/calcium/behaviour) set --")
    cur.execute("""SELECT id,polarity,left(statement,110) FROM orkb.claim
                   WHERE publication_id=%s AND provenance_type='MEASURED' ORDER BY id""", (PUB,))
    for cid, pol, st in cur.fetchall(): print(f"    {cid}  [{pol}]  {st}...")

    hdr("(c) MODEL ASSUMPTIONS + KNOWN LIMITATIONS")
    cur.execute("""SELECT id,polarity,statement FROM orkb.claim
                   WHERE id IN ('CLM-SHIU-BASAL-ZERO-BREAKS-INHIB','CLM-SHIU-LIMITATIONS',
                                'CLM-SHIU-GLUT-INHIB-ASSUMPTION','CLM-SHIU-L1-NOT-L2') ORDER BY id""")
    for cid, pol, st in cur.fetchall():
        print(f"\n  {cid} [{pol}]\n    {w(st)}")
        for s in srcs(cur, cid): print(f"    source: {s}")

    hdr("(d) ASSOCIATED CODE + BIOLOGICAL DATASETS")
    cur.execute("""SELECT id,name,availability,repo_url,content_hash FROM orkb.dataset
                   WHERE primary_pub_doi=(SELECT doi FROM orkb.publication WHERE id=%s) ORDER BY id""", (PUB,))
    for did, nm, av, url, ch in cur.fetchall():
        print(f"\n  DATASET {did} [avail={av}]\n    {w(nm)}\n    url={url}  hash={ch}")
    cur.execute("""SELECT p.id,p.doi,p.title FROM orkb.publication p
                   WHERE p.id IN ('10.1016/j.cell.2024.03.016','10.1073/pnas.1220560110',
                                  '10.7554/eLife.47314','10.1038/s41592-021-01330-0','10.17617/3.czodiw')
                   ORDER BY p.year""")
    print("\n  -- linked code/method/data provenance publications --")
    for pid, doi, t in cur.fetchall(): print(f"    {pid}  (doi={doi})  {t[:70]}")

    hdr("(e) COMPARE SHIU'S FINDINGS AGAINST OBRI EXPERIMENTS  (discrepancies + reproduction)")
    cur.execute("""SELECT cr.from_id, cr.relation, cr.to_type, cr.to_id, cr.evidence_ref
                   FROM orkb.claim_relationship cr
                   WHERE cr.from_id LIKE 'CLM-DISCREP%' OR cr.from_id='CLM-SHIU-OBRI-REPRO'
                      OR cr.to_id IN ('EXP-WORM-RECEPTORSIGN','EXP-CELEGANS01','EXP-WORM-WPC-SHIUREPRO')
                   ORDER BY cr.from_id""")
    for f, rel, tt, ti, ev in cur.fetchall():
        print(f"\n  {f} --{rel}--> {tt}:{ti}\n      {w(ev)}")
    cur.execute("SELECT id,status,verdict FROM orkb.experiment WHERE id IN ('EXP-WORM-WPC-SHIUREPRO','EXP-WORM-RECEPTORSIGN','EXP-CELEGANS01') ORDER BY id")
    print("\n  -- OBRI experiments the paper is linked to --")
    for eid, stt, vd in cur.fetchall(): print(f"    {eid}  status={stt}  verdict={vd or 'NONE (no verdict)'}")

    hdr("(f) CITE THE UNDERLYING SOURCE ACCURATELY (page/section/figure/table)")
    cur.execute("""SELECT owner_id, path, locator FROM orkb.source_ref
                   WHERE owner_table='claim' AND owner_id IN
                     ('CLM-SHIU-91PCT-164','CLM-SHIU-SHUFFLE-CONNECTOME','CLM-SHIU-GLUT-INHIB-ASSUMPTION')
                   ORDER BY owner_id, path""")
    for oid, p, loc in cur.fetchall(): print(f"    {oid}\n        -> {p} :: {loc}")

    hdr("DEPENDENCY TRACE  (measured-fact vs inherited-assumption)  — the owner's key capability")
    print("\n  Q: trace Shiu's per-edge SIGN backward to its underlying measurement.\n")
    cur.execute("""
      SELECT cr.from_id, c.provenance_type, cr.relation, cr.to_type, cr.to_id, cr.evidence_ref
      FROM orkb.claim_relationship cr JOIN orkb.claim c ON c.id=cr.from_id
      WHERE cr.from_id IN ('CLM-SHIU-SIGN-PREDICTED-NT','CLM-SHIU-GLUT-INHIB-ASSUMPTION','CLM-SHIU-CORE-RESULT')
        AND cr.relation='depends_on'
      ORDER BY cr.from_id, cr.to_id""")
    for f, prov, rel, tt, ti, ev in cur.fetchall():
        print(f"  [{prov:22s}] {f}\n      --{rel}--> {tt}:{ti}\n      {w(ev)}\n")
    print("  RESULT: the chain bottoms out at TWO different evidentiary kinds —")
    print("    * MODEL-PREDICTED : Eckstein 2024 EM NT-classifier (per-synapse NT identity is PREDICTED).")
    print("    * MEASURED        : Liu & Wilson 2013 measured glutamate-inhibition in the Drosophila")
    print("                        OLFACTORY system — which Shiu INHERITS and GENERALIZES brainwide as")
    print("                        an assumption ('not feasible to predict per-connection brainwide').")
    print("  => an agent can distinguish what Shiu MEASURED from what Shiu INHERITED AS ASSUMPTION.")

    conn.close()


if __name__ == "__main__":
    main()
