#!/usr/bin/env python3
"""ORKB Phase-2 ingestion — idempotent, content-hash-deduped, provenance-tagged.

Ingests a REPRESENTATIVE PILOT slice (not the whole corpus):
  - ORI structured registries (experiments / findings / literature)  [the canonical spine]
  - biofidelity F1-F8 mechanisms + the dataset registry                [structured entities]
  - a curated receptor-sign provenance slice (seed/receptor_sign_pilot.json)

Metadata + extracted facts ONLY. No bulk data. Every claim gets >=1 source_ref (DB-enforced).
Reuses ori/provenance.py content_hash verbatim (imported if available, else re-implemented).

Env:
  ORKB_DSN        libpq DSN (default: host=localhost port=5440 dbname=orkb user=orkb)
  ORKB_SOURCES    dir holding the pinned source snapshot (default: ./sources next to this file)
"""
from __future__ import annotations
import hashlib, json, os, sys
from pathlib import Path

import psycopg2
import psycopg2.extras

HERE = Path(__file__).resolve().parent
SOURCES = Path(os.environ.get("ORKB_SOURCES", HERE / "sources"))
DSN = os.environ.get("ORKB_DSN", "host=localhost port=5440 dbname=orkb user=orkb")


def content_hash(obj) -> str:
    pre = json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    return "sha256:" + hashlib.sha256(pre).hexdigest()[:16]


def _num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def load_jsonl(p: Path):
    with open(p) as f:
        return [json.loads(l) for l in f if l.strip()]


# --- evidence_class (ORI) -> provenance_type (directive's five) mapping -------------------
EVC_TO_PROV = {
    "synthetic_validation": "MODEL-PREDICTED",
    "held_out_biological_prediction": "MEASURED",
    "cross_session_biological_generalization": "MEASURED",
    "causal": "MEASURED",
    "qualification": "LITERATURE-INTERPRETED",
}
VALID_EVC = set(EVC_TO_PROV)


def add_source(cur, owner_table, owner_id, path, locator=None, commit=None, chash=None):
    cur.execute(
        """INSERT INTO orkb.source_ref(owner_table,owner_id,path,locator,commit_hash,content_hash)
           SELECT %s,%s,%s,%s,%s,%s
           WHERE NOT EXISTS (SELECT 1 FROM orkb.source_ref
                             WHERE owner_table=%s AND owner_id=%s AND path=%s
                               AND coalesce(locator,'')=coalesce(%s,''))""",
        (owner_table, owner_id, path, locator, commit, chash,
         owner_table, owner_id, path, locator),
    )


def upsert_publication(cur, rec):
    pid = rec["id"]
    doi = rec.get("doi") or (rec["id"] if rec.get("ref_type") == "doi" else None)
    cur.execute(
        """INSERT INTO orkb.publication(id,type,doi,title,year,venue,license,source_api,retrieved_at,content_hash)
           VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
           ON CONFLICT(id) DO UPDATE SET title=EXCLUDED.title, content_hash=EXCLUDED.content_hash
           WHERE orkb.publication.content_hash IS DISTINCT FROM EXCLUDED.content_hash""",
        (pid, rec.get("ref_type") or rec.get("type"), doi, rec.get("title") or "(untitled)",
         str(rec.get("year")) if rec.get("year") is not None else None, rec.get("venue"),
         rec.get("license"), rec.get("source_api"), rec.get("retrieved_at"), content_hash(rec)),
    )
    for i, name in enumerate(rec.get("authors", []) or []):
        cur.execute("INSERT INTO orkb.author(name) VALUES(%s) ON CONFLICT(name) DO NOTHING", (name,))
        cur.execute("SELECT id FROM orkb.author WHERE name=%s", (name,))
        aid = cur.fetchone()[0]
        cur.execute("""INSERT INTO orkb.publication_author(publication_id,author_id,ord)
                       VALUES(%s,%s,%s) ON CONFLICT DO NOTHING""", (pid, aid, i))
    for cf in rec.get("citing_files", []) or []:
        add_source(cur, "publication", pid, cf, chash=rec.get("content_hash"))


def ingest_literature(cur):
    recs = load_jsonl(SOURCES / "ori/registry/literature.jsonl")
    for r in recs:
        upsert_publication(cur, r)
    return len(recs)


def ingest_experiments(cur):
    recs = load_jsonl(SOURCES / "ori/registry/experiments.jsonl")
    for r in recs:
        eid = r["id"]
        verdict = r.get("verdict") if r.get("verdict") in ("positive", "negative", "mixed", "inconclusive", "unknown") else None
        cur.execute(
            """INSERT INTO orkb.experiment(id,title,question,hypothesis,method_summary,program,status,verdict,commit_hash,key_limitation,source_dataset,content_hash)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT(id) DO UPDATE SET content_hash=EXCLUDED.content_hash, status=EXCLUDED.status, verdict=EXCLUDED.verdict
               WHERE orkb.experiment.content_hash IS DISTINCT FROM EXCLUDED.content_hash""",
            (eid, r.get("title"), r.get("question"), r.get("hypothesis"), r.get("method_summary"),
             r.get("program"), r.get("status"), verdict, r.get("commit"), r.get("key_limitation"),
             ";".join(d.get("id", "") for d in r.get("datasets", []) or []), r.get("content_hash") or content_hash(r)),
        )
        for sp in r.get("source_paths", []) or []:
            add_source(cur, "experiment", eid, sp, commit=r.get("commit"), chash=r.get("content_hash"))
        # datasets referenced
        for d in r.get("datasets", []) or []:
            cur.execute("""INSERT INTO orkb.dataset(id,name) VALUES(%s,%s)
                           ON CONFLICT(id) DO NOTHING""", (d["id"], d.get("name", d["id"])))
        # primary metric -> measurement
        pm = r.get("primary_metric")
        if pm:
            ci = pm.get("ci") or [None, None]
            # idempotency guard: measurement has no natural unique key, so dedup on
            # (experiment_id, metric_name) — a re-run adds 0 duplicate rows.
            cur.execute("""INSERT INTO orkb.measurement(experiment_id,metric_name,value,ci_low,ci_high,baseline)
                           SELECT %s,%s,%s,%s,%s,%s
                           WHERE NOT EXISTS (SELECT 1 FROM orkb.measurement
                                             WHERE experiment_id=%s AND metric_name=%s)""",
                        (eid, pm.get("name"), _num(pm.get("value")), _num(ci[0]), _num(ci[1]),
                         None if _num(pm.get("value")) is not None else str(pm.get("value")),
                         eid, pm.get("name")))
    return len(recs)


def ingest_findings(cur):
    recs = load_jsonl(SOURCES / "ori/registry/findings.jsonl")
    n = 0
    for r in recs:
        evc = r.get("evidence_class") if r.get("evidence_class") in VALID_EVC else None
        prov = EVC_TO_PROV.get(evc, "INFERRED")
        cid = "CLM-" + r["id"]
        exp = r.get("experiment_id")
        # only attach experiment_id if that experiment exists (registry spine)
        cur.execute("SELECT 1 FROM orkb.experiment WHERE id=%s", (exp,)) if exp else None
        exp_ok = exp if (exp and cur.fetchone()) else None
        cur.execute(
            """INSERT INTO orkb.claim(id,statement,experiment_id,provenance_type,evidence_class,review_status,maturity,polarity,content_hash)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT(id) DO UPDATE SET content_hash=EXCLUDED.content_hash
               WHERE orkb.claim.content_hash IS DISTINCT FROM EXCLUDED.content_hash""",
            (cid, r.get("claim"), exp_ok, prov, evc, "not_reviewed", "preliminary",
             r.get("polarity", "unknown"), r.get("content_hash") or content_hash(r)),
        )
        for sp in r.get("source_paths", []) or []:
            add_source(cur, "claim", cid, sp, chash=r.get("content_hash"))
        n += 1
    return n


def ingest_mechanisms(cur):
    p = SOURCES / "docs/ri/biofidelity_registry.json"
    if not p.exists():
        return 0
    d = json.load(open(p))
    mechs = d.get("mechanisms", [])
    for m in mechs:
        mid = m["id"]
        cur.execute(
            """INSERT INTO orkb.mechanism(id,name,species,status_representation,current_representation,parameter_provenance,identifiability,prediction_affected,content_hash)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT(id) DO UPDATE SET content_hash=EXCLUDED.content_hash
               WHERE orkb.mechanism.content_hash IS DISTINCT FROM EXCLUDED.content_hash""",
            (mid, m.get("name"), m.get("species", "C. elegans"), m.get("status_representation"),
             m.get("current_representation"), m.get("parameter_provenance"), m.get("identifiability"),
             m.get("prediction_affected"), content_hash(m)),
        )
        for cr in m.get("code_refs", []) or []:
            add_source(cur, "mechanism", mid, cr)
        for lit in m.get("literature", []) or []:
            add_source(cur, "mechanism", mid, "biofidelity_registry.json", locator=lit[:120])
    return len(mechs)


def ingest_datasets(cur):
    p = SOURCES / "docs/ri/DATASET_REGISTRY.json"
    if not p.exists():
        return 0
    d = json.load(open(p))
    ds = d.get("datasets", [])
    for x in ds:
        did = x.get("id") or x.get("identifier")
        cur.execute(
            """INSERT INTO orkb.dataset(id,name,repo_url,species_strain,modality,availability,access_conditions,license,primary_pub_doi,source_dataset,content_hash)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT(id) DO UPDATE SET name=EXCLUDED.name, availability=EXCLUDED.availability, content_hash=EXCLUDED.content_hash
               WHERE orkb.dataset.content_hash IS DISTINCT FROM EXCLUDED.content_hash""",
            (did, x.get("name"), x.get("repo_url"), x.get("species") or x.get("species_strain"),
             x.get("recording_modality_resolution") or x.get("modality"), x.get("availability"),
             x.get("access_conditions"), x.get("license"), x.get("primary_publication_doi"),
             did, content_hash(x)),
        )
    return len(ds)


def ingest_seed(cur):
    seed = json.load(open(HERE / "seed" / "receptor_sign_pilot.json"))
    counts = {"experiments": 0, "reviews": 0, "publications": 0, "claims": 0, "relationships": 0}

    for e in seed.get("experiments", []):
        cur.execute(
            """INSERT INTO orkb.experiment(id,title,question,hypothesis,method_summary,program,status,verdict,commit_hash,key_limitation,source_dataset,content_hash)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT(id) DO UPDATE SET content_hash=EXCLUDED.content_hash, status=EXCLUDED.status
               WHERE orkb.experiment.content_hash IS DISTINCT FROM EXCLUDED.content_hash""",
            (e["id"], e.get("title"), e.get("question"), e.get("hypothesis"), e.get("method_summary"),
             e.get("program"), e.get("status"), e.get("verdict"), e.get("commit_hash"),
             e.get("key_limitation"), e.get("source_dataset"), content_hash(e)),
        )
        for s in e.get("sources", []):
            add_source(cur, "experiment", e["id"], s["path"], s.get("locator"), s.get("commit_hash"))
        counts["experiments"] += 1

    for r in seed.get("reviews", []):
        cur.execute(
            """INSERT INTO orkb.review(id,experiment_id,verdict,review_status,reviewer,artifact_path,content_hash)
               VALUES(%s,%s,%s,%s,%s,%s,%s) ON CONFLICT(id) DO UPDATE SET verdict=EXCLUDED.verdict""",
            (r["id"], r.get("experiment_id"), r.get("verdict"), r.get("review_status", "independently_reviewed"),
             r.get("reviewer"), r.get("artifact_path"), content_hash(r)),
        )
        if r.get("artifact_path"):
            add_source(cur, "review", r["id"], r["artifact_path"])
        counts["reviews"] += 1

    for p in seed.get("publications", []):
        upsert_publication(cur, p)
        if not (p.get("citing_files")):
            add_source(cur, "publication", p["id"], "seed/receptor_sign_pilot.json", locator="curated prior-art record")
        counts["publications"] += 1

    for c in seed.get("claims", []):
        cur.execute(
            """INSERT INTO orkb.claim(id,statement,experiment_id,publication_id,provenance_type,evidence_class,review_status,maturity,polarity,content_hash)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT(id) DO UPDATE SET content_hash=EXCLUDED.content_hash
               WHERE orkb.claim.content_hash IS DISTINCT FROM EXCLUDED.content_hash""",
            (c["id"], c.get("statement"), c.get("experiment_id"), c.get("publication_id"),
             c.get("provenance_type"), c.get("evidence_class"), c.get("review_status", "not_reviewed"),
             c.get("maturity", "preliminary"), c.get("polarity", "unknown"), content_hash(c)),
        )
        for s in c.get("sources", []):
            add_source(cur, "claim", c["id"], s["path"], s.get("locator"), s.get("commit_hash"))
        counts["claims"] += 1

    for rel in seed.get("relationships", []):
        cur.execute(
            """INSERT INTO orkb.claim_relationship(from_type,from_id,to_type,to_id,relation,evidence_ref)
               SELECT %s,%s,%s,%s,%s,%s
               WHERE NOT EXISTS (SELECT 1 FROM orkb.claim_relationship
                                 WHERE from_id=%s AND to_id=%s AND relation=%s)""",
            (rel["from_type"], rel["from_id"], rel["to_type"], rel["to_id"], rel["relation"], rel.get("evidence_ref"),
             rel["from_id"], rel["to_id"], rel["relation"]),
        )
        counts["relationships"] += 1
    return counts


def main():
    conn = psycopg2.connect(DSN)
    conn.autocommit = False
    report = {}
    try:
        with conn.cursor() as cur:
            report["publications"] = ingest_literature(cur)
            report["experiments"] = ingest_experiments(cur)
            report["datasets"] = ingest_datasets(cur)
            report["mechanisms"] = ingest_mechanisms(cur)
            report["findings->claims"] = ingest_findings(cur)
            report["seed"] = ingest_seed(cur)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()
    print("INGEST OK:", json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
