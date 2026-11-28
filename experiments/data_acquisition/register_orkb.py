#!/usr/bin/env python3
"""Durable ORKB dataset registration (run on the .20 network where ORKB :5432 is reachable).

The acquisition pipeline runs in an ephemeral cloud container that CANNOT reach ORKB
(localhost:5432 on .20). This script is committed so it reaches .20 via git pull, then
UPSERTs the acquired dataset SOURCE records into orkb.dataset + orkb.dataset_version.
Idempotent (ON CONFLICT). Registers dataset/source records only — NOT scientific claims.

Also enriches orkb.dataset_version with per-asset checksums read from catalog.json when present.
Usage:  ORKB_DSN="host=localhost port=5440 dbname=orkb user=orkb" python3 register_orkb.py
"""
import json, os, sys, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
DSN = os.environ.get("ORKB_DSN", "host=localhost port=5440 dbname=orkb user=orkb")


def content_hash(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True).encode()).hexdigest()


def _add_source(cur, owner_table, owner_id, path, locator=None, commit=None, chash=None):
    """Idempotent orkb.source_ref insert (mirrors orkb/ingest.py add_source)."""
    cur.execute(
        """INSERT INTO orkb.source_ref(owner_table,owner_id,path,locator,commit_hash,content_hash)
           SELECT %s,%s,%s,%s,%s,%s
           WHERE NOT EXISTS (SELECT 1 FROM orkb.source_ref
                             WHERE owner_table=%s AND owner_id=%s AND path=%s
                               AND coalesce(locator,'')=coalesce(%s,''))""",
        (owner_table, owner_id, path, locator, commit, chash,
         owner_table, owner_id, path, locator))


def upsert_claims(cur):
    """UPSERT the durable claims register into orkb.claim + orkb.source_ref.

    Mirrors orkb/ingest.py ingest_seed() claim logic. experiment_id is attached
    only if that experiment already exists in orkb.experiment (else NULL), exactly
    like ingest_findings(). Idempotent (ON CONFLICT + content_hash guard)."""
    cp = os.path.join(HERE, "claims_to_register.json")
    if not os.path.exists(cp):
        return 0
    claims = json.load(open(cp)).get("claims", [])
    n = 0
    for c in claims:
        exp = c.get("experiment_id")
        exp_ok = None
        if exp:
            cur.execute("SELECT 1 FROM orkb.experiment WHERE id=%s", (exp,))
            exp_ok = exp if cur.fetchone() else None
        cur.execute(
            """INSERT INTO orkb.claim(id,statement,experiment_id,provenance_type,evidence_class,review_status,maturity,polarity,content_hash)
               VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)
               ON CONFLICT(id) DO UPDATE SET statement=EXCLUDED.statement, experiment_id=EXCLUDED.experiment_id,
                 provenance_type=EXCLUDED.provenance_type, evidence_class=EXCLUDED.evidence_class,
                 review_status=EXCLUDED.review_status, maturity=EXCLUDED.maturity, polarity=EXCLUDED.polarity,
                 content_hash=EXCLUDED.content_hash
               WHERE orkb.claim.content_hash IS DISTINCT FROM EXCLUDED.content_hash""",
            (c["id"], c.get("statement"), exp_ok, c.get("provenance_type"), c.get("evidence_class"),
             c.get("review_status", "not_reviewed"), c.get("maturity", "preliminary"),
             c.get("polarity", "unknown"), content_hash(c)))
        for s in c.get("sources", []) or []:
            _add_source(cur, "claim", c["id"], s["path"], s.get("locator"), s.get("commit_hash"))
        n += 1
    return n


def main():
    payload = json.load(open(os.path.join(HERE, "datasets_to_register.json")))
    cat = {}
    cp = os.path.join(HERE, "catalog.json")
    if os.path.exists(cp):
        cat = json.load(open(cp)).get("acquired", {})
    try:
        import psycopg2
    except Exception:
        print("psycopg2 not available — run on the .20 ORKB host"); return 2
    conn = psycopg2.connect(DSN)
    n = 0
    nc = 0
    with conn:
        with conn.cursor() as cur:
            for x in payload["datasets"]:
                did = x["id"]
                cur.execute(
                    """INSERT INTO orkb.dataset(id,name,repo_url,species_strain,modality,availability,access_conditions,license,primary_pub_doi,source_dataset,content_hash)
                       VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                       ON CONFLICT(id) DO UPDATE SET name=EXCLUDED.name, availability=EXCLUDED.availability,
                         modality=EXCLUDED.modality, license=EXCLUDED.license, content_hash=EXCLUDED.content_hash
                       WHERE orkb.dataset.content_hash IS DISTINCT FROM EXCLUDED.content_hash""",
                    (did, x.get("name"), x.get("repo_url"), x.get("species_strain"), x.get("modality"),
                     x.get("availability"), x.get("access_conditions"), x.get("license"),
                     x.get("primary_pub_doi"), did, content_hash(x)))
                # dataset_version: aggregate checksum over this dataset's verified catalog assets
                assets = {k: v for k, v in cat.items() if k.startswith(did.split(':')[-1] + "/") and isinstance(v, dict) and v.get("verified")}
                agg = hashlib.sha256("".join(sorted(v.get("sha256", "") for v in assets.values())).encode()).hexdigest() if assets else None
                if agg:
                    cur.execute(
                        """INSERT INTO orkb.dataset_version(dataset_id,version,n_assets,size,checksum)
                           SELECT %s,%s,%s,%s,%s
                           WHERE NOT EXISTS (SELECT 1 FROM orkb.dataset_version WHERE dataset_id=%s AND checksum=%s)""",
                        (did, x.get("version"), str(len(assets)), x.get("size"), agg, did, agg))
                n += 1
            nc = upsert_claims(cur)
    print(f"ORKB registration OK: {n} dataset(s) + {nc} claim(s) UPSERTed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
