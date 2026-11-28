#!/usr/bin/env python3
"""ORKB PRIMARY-SOURCE ingestion pipeline (paper-agnostic; first instance = Shiu et al. 2024).

Implements the owner's 10-step primary-source pipeline (docs/ORKB_PRIMARY_SOURCE_SHIU2024.md):
reads a hand-verified primary-source extraction JSON (seed/<paper>_primary_source.json) and
UPSERTs it into ORKB. Metadata + extracted facts ONLY (no bulk data, no copied paper).

Concurrency-safe against the live full-corpus ingestion (a277d60d):
  * every write is UPSERT-by-canonical-id, GATED on content_hash (enrich existing, never duplicate);
  * publications are ENRICHED across all stable fields (so e.g. a wrong DOI on an existing record is
    corrected), not just title;
  * relationships + source_refs are NOT-EXISTS-guarded (idempotent);
  * the DB's own honesty invariants (claim requires source_ref; reviewed requires a review row) hold.

Usage (on .20, with the ORKB venv):
    ORKB_PRIMARY_SRC=orkb/seed/shiu2024_primary_source.json python orkb/ingest_shiu2024.py

Env:
  ORKB_DSN          libpq DSN (default host=localhost port=5440 dbname=orkb user=orkb)
  ORKB_PRIMARY_SRC  path to the primary-source extraction JSON (default: the Shiu file next to this)
"""
from __future__ import annotations
import json, os, sys
from pathlib import Path

import psycopg2

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from ingest import content_hash, add_source  # reuse verbatim (content-hash + idempotent source_ref)

DSN = os.environ.get("ORKB_DSN", "host=localhost port=5440 dbname=orkb user=orkb")
SRC = Path(os.environ.get("ORKB_PRIMARY_SRC", HERE / "seed" / "shiu2024_primary_source.json"))

POLARITIES = ("positive", "negative", "mixed", "inconclusive", "unknown")


def upsert_publication(cur, rec):
    """Full-field ENRICH upsert (content-hash gated). Corrects stale fields (e.g. a wrong DOI)."""
    pid = rec["id"]
    doi = rec.get("doi")
    cur.execute(
        """INSERT INTO orkb.publication(id,type,doi,title,year,venue,license,source_api,retrieved_at,content_hash)
           VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
           ON CONFLICT(id) DO UPDATE SET
             type=EXCLUDED.type, doi=EXCLUDED.doi, title=EXCLUDED.title, year=EXCLUDED.year,
             venue=EXCLUDED.venue, license=EXCLUDED.license, source_api=EXCLUDED.source_api,
             retrieved_at=EXCLUDED.retrieved_at, content_hash=EXCLUDED.content_hash
           WHERE orkb.publication.content_hash IS DISTINCT FROM EXCLUDED.content_hash""",
        (pid, rec.get("type"), doi, rec.get("title") or "(untitled)",
         str(rec["year"]) if rec.get("year") is not None else None, rec.get("venue"),
         rec.get("license"), rec.get("source_api"), rec.get("retrieved_at"), content_hash(rec)),
    )
    for i, name in enumerate(rec.get("authors", []) or []):
        cur.execute("INSERT INTO orkb.author(name) VALUES(%s) ON CONFLICT(name) DO NOTHING", (name,))
        cur.execute("SELECT id FROM orkb.author WHERE name=%s", (name,))
        aid = cur.fetchone()[0]
        cur.execute("""INSERT INTO orkb.publication_author(publication_id,author_id,ord)
                       VALUES(%s,%s,%s) ON CONFLICT DO NOTHING""", (pid, aid, i))
    for cf in rec.get("citing_files", []) or []:
        add_source(cur, "publication", pid, cf, chash=content_hash(rec))


def upsert_dataset(cur, rec):
    cur.execute(
        """INSERT INTO orkb.dataset(id,name,repo_url,species_strain,modality,availability,access_conditions,license,primary_pub_doi,source_dataset,content_hash)
           VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
           ON CONFLICT(id) DO UPDATE SET
             name=EXCLUDED.name, repo_url=EXCLUDED.repo_url, species_strain=EXCLUDED.species_strain,
             modality=EXCLUDED.modality, availability=EXCLUDED.availability,
             access_conditions=EXCLUDED.access_conditions, license=EXCLUDED.license,
             primary_pub_doi=EXCLUDED.primary_pub_doi, content_hash=EXCLUDED.content_hash
           WHERE orkb.dataset.content_hash IS DISTINCT FROM EXCLUDED.content_hash""",
        (rec["id"], rec.get("name"), rec.get("repo_url"), rec.get("species_strain"),
         rec.get("modality"), rec.get("availability"), rec.get("access_conditions"),
         rec.get("license"), rec.get("primary_pub_doi"), rec["id"],
         rec.get("content_hash") or content_hash(rec)),
    )


def upsert_model(cur, rec):
    cur.execute(
        """INSERT INTO orkb.model(id,description,core_equations,param_provenance,content_hash)
           VALUES(%s,%s,%s,%s,%s)
           ON CONFLICT(id) DO UPDATE SET
             description=EXCLUDED.description, core_equations=EXCLUDED.core_equations,
             param_provenance=EXCLUDED.param_provenance, content_hash=EXCLUDED.content_hash
           WHERE orkb.model.content_hash IS DISTINCT FROM EXCLUDED.content_hash""",
        (rec["id"], rec.get("description"), rec.get("core_equations"),
         rec.get("param_provenance"), content_hash(rec)),
    )


def upsert_experiment(cur, e):
    verdict = e.get("verdict") if e.get("verdict") in POLARITIES else None
    cur.execute(
        """INSERT INTO orkb.experiment(id,title,question,hypothesis,method_summary,program,status,verdict,commit_hash,key_limitation,source_dataset,content_hash)
           VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
           ON CONFLICT(id) DO UPDATE SET
             title=EXCLUDED.title, status=EXCLUDED.status, verdict=EXCLUDED.verdict,
             key_limitation=EXCLUDED.key_limitation, content_hash=EXCLUDED.content_hash
           WHERE orkb.experiment.content_hash IS DISTINCT FROM EXCLUDED.content_hash""",
        (e["id"], e.get("title"), e.get("question"), e.get("hypothesis"), e.get("method_summary"),
         e.get("program"), e.get("status"), verdict, e.get("commit_hash"), e.get("key_limitation"),
         e.get("source_dataset"), content_hash(e)),
    )
    for s in e.get("sources", []):
        add_source(cur, "experiment", e["id"], s["path"], s.get("locator"), s.get("commit_hash"))


def upsert_review(cur, r):
    cur.execute(
        """INSERT INTO orkb.review(id,experiment_id,verdict,review_status,reviewer,artifact_path,content_hash)
           VALUES(%s,%s,%s,%s,%s,%s,%s)
           ON CONFLICT(id) DO UPDATE SET verdict=EXCLUDED.verdict, content_hash=EXCLUDED.content_hash""",
        (r["id"], r.get("experiment_id"), r.get("verdict"), r.get("review_status", "independently_reviewed"),
         r.get("reviewer"), r.get("artifact_path"), content_hash(r)),
    )
    if r.get("artifact_path"):
        add_source(cur, "review", r["id"], r["artifact_path"])


def upsert_claim(cur, c):
    # only attach experiment_id if that experiment exists (keep the registry spine intact)
    exp = c.get("experiment_id")
    exp_ok = None
    if exp:
        cur.execute("SELECT 1 FROM orkb.experiment WHERE id=%s", (exp,))
        exp_ok = exp if cur.fetchone() else None
    cur.execute(
        """INSERT INTO orkb.claim(id,statement,experiment_id,publication_id,provenance_type,evidence_class,review_status,maturity,polarity,content_hash)
           VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
           ON CONFLICT(id) DO UPDATE SET
             statement=EXCLUDED.statement, provenance_type=EXCLUDED.provenance_type,
             evidence_class=EXCLUDED.evidence_class, review_status=EXCLUDED.review_status,
             maturity=EXCLUDED.maturity, polarity=EXCLUDED.polarity, content_hash=EXCLUDED.content_hash
           WHERE orkb.claim.content_hash IS DISTINCT FROM EXCLUDED.content_hash""",
        (c["id"], c.get("statement"), exp_ok, c.get("publication_id"),
         c.get("provenance_type"), c.get("evidence_class"), c.get("review_status", "not_reviewed"),
         c.get("maturity", "preliminary"), c.get("polarity", "unknown"), content_hash(c)),
    )
    # source_ref FIRST so the deferred claim_requires_source invariant is satisfied at COMMIT
    for s in c.get("sources", []):
        add_source(cur, "claim", c["id"], s["path"], s.get("locator"), s.get("commit_hash"))


def upsert_relationship(cur, rel):
    cur.execute(
        """INSERT INTO orkb.claim_relationship(from_type,from_id,to_type,to_id,relation,evidence_ref)
           SELECT %s,%s,%s,%s,%s,%s
           WHERE NOT EXISTS (SELECT 1 FROM orkb.claim_relationship
                             WHERE from_id=%s AND to_id=%s AND relation=%s)""",
        (rel["from_type"], rel["from_id"], rel["to_type"], rel["to_id"], rel["relation"],
         rel.get("evidence_ref"), rel["from_id"], rel["to_id"], rel["relation"]),
    )


def main():
    doc = json.load(open(SRC))
    conn = psycopg2.connect(DSN)
    conn.autocommit = False
    report = {}
    try:
        with conn.cursor() as cur:
            for name, fn, key in [
                ("publications", upsert_publication, "publications"),
                ("datasets", upsert_dataset, "datasets"),
                ("models", upsert_model, "models"),
                ("experiments", upsert_experiment, "experiments"),
                ("reviews", upsert_review, "reviews"),
                ("claims", upsert_claim, "claims"),
                ("relationships", upsert_relationship, "relationships"),
            ]:
                recs = doc.get(key, []) or []
                for r in recs:
                    fn(cur, r)
                report[name] = len(recs)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print("PRIMARY-SOURCE INGEST OK:", json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
