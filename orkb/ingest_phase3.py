#!/usr/bin/env python3
"""ORKB Phase-3 LOADER (stage B — runs on .20 against the live localhost `orkb` DB).

Loads orkb/phase3_manifest.json (produced by extract_phase3.py) idempotently:
  - content-hash dedup: a re-run adds 0 duplicate rows.
  - every claim gets a source_ref in the same txn (DB honesty invariant).
  - registry rows always WIN over on-disk stubs (stub inserts are ON CONFLICT DO NOTHING).
  - running/in-flight experiments keep verdict NULL; nothing preliminary is promoted.

Reuses the Phase-2 source_ref helper semantics. Also re-runs the Phase-2 spine (ingest.py) so a
single `python3 ingest.py && python3 ingest_phase3.py` is the full idempotent corpus load.

Env: ORKB_DSN (default host=localhost port=5440 dbname=orkb user=orkb),
     ORKB_MANIFEST (default ./phase3_manifest.json next to this file).
"""
from __future__ import annotations
import json, os, sys
from pathlib import Path

import psycopg2

HERE = Path(__file__).resolve().parent
DSN = os.environ.get("ORKB_DSN", "host=localhost port=5440 dbname=orkb user=orkb")
MANIFEST = Path(os.environ.get("ORKB_MANIFEST", HERE / "phase3_manifest.json"))

VALID_EVC = {"synthetic_validation", "held_out_biological_prediction",
             "cross_session_biological_generalization", "causal", "qualification"}
VALID_POL = {"positive", "negative", "mixed", "inconclusive", "unknown"}


def add_source(cur, owner_table, owner_id, path, locator=None, commit=None, chash=None):
    cur.execute(
        """INSERT INTO orkb.source_ref(owner_table,owner_id,path,locator,commit_hash,content_hash)
           SELECT %s,%s,%s,%s,%s,%s
           WHERE NOT EXISTS (SELECT 1 FROM orkb.source_ref
                             WHERE owner_table=%s AND owner_id=%s AND path=%s
                               AND coalesce(locator,'')=coalesce(%s,''))""",
        (owner_table, owner_id, path, locator, commit, chash,
         owner_table, owner_id, path, locator))
    return cur.rowcount


def exp_exists(cur, eid):
    if not eid:
        return False
    cur.execute("SELECT 1 FROM orkb.experiment WHERE id=%s", (eid,))
    return cur.fetchone() is not None


def ensure_experiment_stub(cur, eid, title=None, status="on_disk", source_dataset="ON_DISK",
                           source_path=None, commit=None, chash=None):
    """Insert a minimal experiment row iff absent (registry rows win). Returns True if row exists after."""
    if not eid:
        return False
    cur.execute(
        """INSERT INTO orkb.experiment(id,title,status,source_dataset,commit_hash,content_hash)
           VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO NOTHING""",
        (eid, (title or eid)[:500], status, source_dataset, commit, chash))
    if source_path:
        add_source(cur, "experiment", eid, source_path, commit=commit)
    return True


def load_experiment_stubs(cur, recs):
    n = 0
    for s in recs:
        before = cur.rowcount
        cur.execute(
            """INSERT INTO orkb.experiment(id,title,status,source_dataset,commit_hash,content_hash)
               VALUES(%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO NOTHING""",
            (s["id"], s["title"][:500], s["status"], s["source_dataset"],
             s.get("commit"), s.get("content_hash")))
        if cur.rowcount:
            n += 1
        add_source(cur, "experiment", s["id"], s["source_path"], commit=s.get("commit"))
    return n


def load_documents(cur, recs):
    n = 0
    for d in recs:
        exp = d.get("experiment_id") if exp_exists(cur, d.get("experiment_id")) else None
        cur.execute(
            """INSERT INTO orkb.document(id,path,title,doc_type,experiment_id,summary_text,source_dataset,commit_hash,content_hash)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT(id) DO UPDATE SET summary_text=EXCLUDED.summary_text, title=EXCLUDED.title,
                     experiment_id=EXCLUDED.experiment_id, content_hash=EXCLUDED.content_hash
               WHERE orkb.document.content_hash IS DISTINCT FROM EXCLUDED.content_hash
               RETURNING (xmax=0) AS inserted""",
            (d["id"], d["path"], d["title"], d["doc_type"], exp, d["summary_text"],
             d["source_dataset"], d.get("commit_hash"), d["content_hash"]))
        row = cur.fetchone()
        if row and row[0]:
            n += 1
        add_source(cur, "document", d["id"], d["path"], commit=d.get("commit_hash"), chash=d["content_hash"])
    return n


def load_scoreboard_claims(cur, recs):
    n = 0
    for c in recs:
        exp = c.get("maybe_experiment_id") if exp_exists(cur, c.get("maybe_experiment_id")) else None
        evc = c.get("evidence_class") if c.get("evidence_class") in VALID_EVC else None
        pol = c.get("polarity") if c.get("polarity") in VALID_POL else "unknown"
        cur.execute(
            """INSERT INTO orkb.claim(id,statement,experiment_id,provenance_type,evidence_class,review_status,maturity,polarity,content_hash)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT(id) DO UPDATE SET content_hash=EXCLUDED.content_hash, statement=EXCLUDED.statement
               WHERE orkb.claim.content_hash IS DISTINCT FROM EXCLUDED.content_hash
               RETURNING (xmax=0) AS inserted""",
            (c["id"], c["statement"], exp, c["provenance_type"], evc,
             c.get("review_status", "not_reviewed"), c.get("maturity", "preliminary"),
             pol, c["content_hash"]))
        row = cur.fetchone()
        if row and row[0]:
            n += 1
        src = c["source"]
        add_source(cur, "claim", c["id"], src["path"], src.get("locator"), src.get("commit"), c["content_hash"])
    return n


def load_reviews(cur, recs):
    n = 0
    for r in recs:
        exp = r.get("experiment_id")
        if exp and not exp_exists(cur, exp):
            # create a stub so the review links + the experiment is queryable
            ensure_experiment_stub(cur, exp, status="on_disk", source_dataset="REVIEW_DERIVED",
                                   commit=r.get("commit"))
        exp = exp if exp_exists(cur, exp) else None
        before = cur.rowcount
        cur.execute(
            """INSERT INTO orkb.review(id,experiment_id,verdict,review_status,reviewer,artifact_path,content_hash)
               VALUES(%s,%s,%s,'independently_reviewed',%s,%s,%s)
               ON CONFLICT(id) DO UPDATE SET verdict=EXCLUDED.verdict, content_hash=EXCLUDED.content_hash
               WHERE orkb.review.content_hash IS DISTINCT FROM EXCLUDED.content_hash
               RETURNING (xmax=0) AS inserted""",
            (r["id"], exp, r["verdict"], r.get("reviewer"), r["artifact_path"], r.get("content_hash")))
        row = cur.fetchone()
        if row and row[0]:
            n += 1
        add_source(cur, "review", r["id"], r["artifact_path"], commit=r.get("commit"))
    return n


def load_measurements(cur, recs):
    n_meas = n_src = 0
    for m in recs:
        exp = m.get("experiment_id")
        if not exp:
            continue
        if not exp_exists(cur, exp):
            ensure_experiment_stub(cur, exp, status="result_derived", source_dataset="RESULT_JSON",
                                   source_path=m.get("source_path"), commit=m.get("commit"))
        if m["metric_name"] == "__source_file__":
            # record the result file as provenance on its experiment (+ verdict as locator)
            if add_source(cur, "experiment", exp, m["source_path"],
                          locator=("verdict=" + m["baseline"]) if m.get("baseline") else None,
                          commit=m.get("commit")):
                n_src += 1
            continue
        # real metric — dedup on (experiment_id, metric_name, source_path)
        cur.execute(
            """INSERT INTO orkb.measurement(experiment_id,metric_name,value,baseline)
               SELECT %s,%s,%s,%s
               WHERE NOT EXISTS (SELECT 1 FROM orkb.measurement
                   WHERE experiment_id=%s AND metric_name=%s
                     AND value IS NOT DISTINCT FROM %s)""",
            (exp, m["metric_name"], m.get("value"), m.get("baseline"),
             exp, m["metric_name"], m.get("value")))
        if cur.rowcount:
            n_meas += 1
    return n_meas, n_src


def main():
    manifest = json.load(open(MANIFEST))
    conn = psycopg2.connect(DSN)
    conn.autocommit = False
    report = {}
    try:
        with conn.cursor() as cur:
            report["experiment_stubs_new"] = load_experiment_stubs(cur, manifest["experiment_stubs"])
            report["documents_new"] = load_documents(cur, manifest["documents"])
            report["scoreboard_claims_new"] = load_scoreboard_claims(cur, manifest["scoreboard_claims"])
            report["reviews_new"] = load_reviews(cur, manifest["reviews"])
            mm, ms = load_measurements(cur, manifest["measurements"])
            report["measurements_new"] = mm
            report["result_source_refs_new"] = ms
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print("INGEST-PHASE3 OK:", json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
