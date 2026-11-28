#!/usr/bin/env python3
"""ORKB Phase-2 capability demo — the three owner-required retrieval capabilities,
with real queries and captured output.

  (a) exact keyword / identifier search   — by DOI, neuron name, experiment-id
  (b) citation retrieval / claim->evidence + claim->experiment navigation
  (c) contradiction / superseded discovery (provenance graph)

Read-only. Env ORKB_DSN (default host=localhost port=5440 dbname=orkb user=orkb).
"""
from __future__ import annotations
import os, textwrap
import psycopg2

DSN = os.environ.get("ORKB_DSN", "host=localhost port=5440 dbname=orkb user=orkb")


def hdr(t): print("\n" + "=" * 78 + f"\n{t}\n" + "=" * 78)
def wrap(s, w=96): return "\n    ".join(textwrap.wrap(str(s or ""), w)) or "(none)"


def main():
    conn = psycopg2.connect(DSN); conn.autocommit = True
    cur = conn.cursor()

    hdr("(a) EXACT KEYWORD / IDENTIFIER SEARCH")

    print("\n-- a1. exact DOI lookup: 10.1038/s41586-023-06683-4")
    cur.execute("SELECT id,title,year FROM orkb.publication WHERE lower(doi)=lower(%s)",
                ("10.1038/s41586-023-06683-4",))
    for r in cur.fetchall(): print("   PUB", r[0], "|", r[2], "|", r[1][:70])

    print("\n-- a2. exact experiment-id lookup: EXP-WORM-RECEPTORSIGN")
    cur.execute("SELECT id,status,verdict FROM orkb.experiment WHERE lower(id)=lower(%s)",
                ("EXP-WORM-RECEPTORSIGN",))
    for r in cur.fetchall(): print("   EXP", r[0], "| status=", r[1], "| verdict=", r[2])

    print("\n-- a3. full-text keyword search 'receptor sign' across claims (tsvector/GIN)")
    cur.execute("""SELECT id, ts_rank(tsv, q) AS rank, left(statement,80)
                   FROM orkb.claim, to_tsquery('english','receptor & sign') q
                   WHERE tsv @@ q ORDER BY rank DESC LIMIT 5""")
    for r in cur.fetchall(): print(f"   {r[0]:34s} rank={r[1]:.3f}  {r[2]}")

    print("\n-- a4. identifier search: dataset DANDI:001075")
    cur.execute("SELECT id,name,availability FROM orkb.dataset WHERE lower(id)=lower(%s)", ("DANDI:001075",))
    for r in cur.fetchall(): print("   DS ", r[0], "| avail=", r[2], "|", (r[1] or "")[:55])

    hdr("(b) CITATION RETRIEVAL — claim -> evidence + claim -> experiment navigation")
    print("\nQuestion: 'what evidence that receptor-specific signs improve predictions?'")
    cur.execute("""
      SELECT c.id, c.statement, c.provenance_type, c.evidence_class, c.review_status, c.maturity, c.polarity,
             c.experiment_id, e.status, e.verdict
      FROM orkb.claim c LEFT JOIN orkb.experiment e ON e.id=c.experiment_id
      WHERE c.tsv @@ to_tsquery('english','receptor | sign | stim')
         OR c.experiment_id='EXP-WORM-RECEPTORSIGN'
      ORDER BY c.id""")
    rows = cur.fetchall()
    for r in rows:
        cid, stmt, prov, evc, rev, mat, pol, exp, estatus, everdict = r
        print(f"\n  CLAIM {cid}")
        print(f"    statement: {wrap(stmt)}")
        print(f"    evidence_status={prov}  evidence_class={evc}  polarity={pol}")
        print(f"    review_status={rev}  maturity={mat}")
        if exp:
            print(f"    -> experiment {exp} [status={estatus}, verdict={everdict or 'NONE (no verdict drawn)'}]")
        cur.execute("""SELECT path, locator, commit_hash FROM orkb.source_ref
                       WHERE owner_table='claim' AND owner_id=%s""", (cid,))
        for sp in cur.fetchall():
            loc = f":{sp[1]}" if sp[1] else ""
            commit = f" @{sp[2]}" if sp[2] else ""
            print(f"    provenance: {sp[0]}{loc}{commit}")

    print("\n  -- citing publications for the receptor-sign line --")
    cur.execute("""SELECT p.id,p.title,p.doi FROM orkb.claim c JOIN orkb.publication p ON p.id=c.publication_id
                   WHERE c.id='CLM-SHIU-PRIORART'""")
    for r in cur.fetchall(): print(f"    Shiu 2024 prior art -> {r[0]} (doi={r[2]}) {r[1][:50]}")

    hdr("(c) CONTRADICTION / SUPERSEDED DISCOVERY (provenance graph)")
    print("\nEdges that qualify the receptor-sign claim (contradicts / depends_on / supports):")
    cur.execute("""SELECT from_id, relation, to_type, to_id, evidence_ref
                   FROM orkb.claim_relationship
                   WHERE to_id IN ('CLM-WORM-RECEPTORSIGN-INPROGRESS','EXP-WORM-RECEPTORSIGN')
                      OR from_id='CLM-WORM-RECEPTORSIGN-INPROGRESS'
                   ORDER BY relation""")
    for r in cur.fetchall():
        print(f"   {r[0]} --{r[1]}--> {r[2]}:{r[3]}")
        print(f"       because: {wrap(r[4], 88)}")

    print("\n  Honest summary for the owner question:")
    print("   The receptor-sign claim is IN-PROGRESS (no verdict); it is flanked by two")
    print("   CONTRADICTS edges (sign-blind metric; connectome baseline below trivial stim-only),")
    print("   one SUPPORTS edge (Shiu 2024 prior art) and a DEPENDS_ON on the C. elegans held-out split.")

    hdr("ROW COUNTS (integrity snapshot)")
    for t in ("publication", "author", "dataset", "mechanism", "experiment", "measurement",
              "claim", "review", "source_ref", "claim_relationship"):
        cur.execute(f"SELECT count(*) FROM orkb.{t}")
        print(f"   {t:22s} {cur.fetchone()[0]}")
    conn.close()


if __name__ == "__main__":
    main()
