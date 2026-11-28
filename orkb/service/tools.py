#!/usr/bin/env python3
"""ORKB read-only query tool layer (service foundation).

A small, dependency-light Python library that exposes the SIX read-only ORKB
tools + a token-budgeted research-context package. It is the shared foundation
that a later MCP server and REST API both wrap -- this module contains NO server
and exposes NO network endpoint.

Security / honesty contract (binding — see docs/ORKB_SERVICE_TOOLS.md):
  * Connects ONLY as the dedicated read-only role ``orkb_ro`` (SELECT-only on
    schema ``orkb``; no write, no DDL). Never as the ``orkb`` superuser.
  * The psycopg2 session is additionally pinned read-only
    (``set_session(readonly=True)``) and a statement_timeout caps every query.
  * EVERY query is parameterized (psycopg2 ``%s`` placeholders). There is NO
    arbitrary-SQL tool and NO string-built SQL. Free-text search goes through
    ``websearch_to_tsquery`` so user text can never become SQL or tsquery syntax.
  * Output is structured + machine-readable, carries PERSISTENT ids, and
    preserves ``provenance_type`` (evidence_status) / ``review_status`` /
    ``maturity`` / ``polarity``. It NEVER emits DB credentials or absolute
    filesystem paths (source_ref paths are repo-relative artifact citations).
  * MODEL-PREDICTED (unreviewed OBRI) is explicitly distinguished from MEASURED
    (published biological) via ``evidence_label`` / ``is_model_prediction``.
  * When nothing matches, the tools say ``evidence_status="insufficient"`` and
    return NO fabricated citation.

Connection string comes from env ``ORKB_RO_DSN`` (default:
``host=127.0.0.1 port=5440 dbname=orkb user=orkb_ro``). No secret is hardcoded;
localhost trust-auth / ~/.pgpass supplies any credential.
"""
from __future__ import annotations

import os
import re
from typing import Any, Dict, List, Optional

import psycopg2
import psycopg2.extras

# ---------------------------------------------------------------------------
# Connection (read-only role, read-only session, bounded)
# ---------------------------------------------------------------------------
DEFAULT_RO_DSN = "host=127.0.0.1 port=5440 dbname=orkb user=orkb_ro"
RO_DSN = os.environ.get("ORKB_RO_DSN", DEFAULT_RO_DSN)
STATEMENT_TIMEOUT_MS = int(os.environ.get("ORKB_STATEMENT_TIMEOUT_MS", "15000"))
HARD_ROW_CAP = 200  # upper bound on any single result set, regardless of caller limit

_PROVENANCE_VALUES = {
    "MEASURED", "INFERRED", "MODEL-PREDICTED", "LITERATURE-INTERPRETED", "SPECULATIVE",
}


def _connect():
    """Open a bounded, read-only connection as the orkb_ro role.

    Guards: the role itself has SELECT-only grants; we additionally pin the
    session read-only and set a statement timeout so a tool can never hold a
    write transaction or run away with a query.
    """
    conn = psycopg2.connect(RO_DSN)
    conn.set_session(readonly=True, autocommit=True)
    with conn.cursor() as cur:
        cur.execute("SET statement_timeout = %s", (STATEMENT_TIMEOUT_MS,))
        cur.execute("SET search_path = orkb, public")
    return conn


def _cur(conn):
    return conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)


def _clamp(limit: Optional[int], default: int) -> int:
    try:
        n = int(limit) if limit is not None else default
    except (TypeError, ValueError):
        n = default
    return max(1, min(n, HARD_ROW_CAP))


# ---------------------------------------------------------------------------
# Evidence-label helpers — the MODEL-PREDICTED vs MEASURED line
# ---------------------------------------------------------------------------
def evidence_label(provenance_type: Optional[str], review_status: Optional[str] = None) -> str:
    """Human-facing label that keeps unreviewed OBRI predictions distinct from
    published biological measurements."""
    pt = (provenance_type or "UNKNOWN").upper()
    if pt == "MEASURED":
        return "MEASURED (published/biological)"
    if pt == "MODEL-PREDICTED":
        if review_status == "independently_reviewed":
            return "MODEL-PREDICTED (OBRI, reviewed)"
        return "MODEL-PREDICTED (OBRI, UNREVIEWED)"
    if pt == "INFERRED":
        return "INFERRED (OBRI derivation)"
    if pt == "LITERATURE-INTERPRETED":
        return "LITERATURE-INTERPRETED (reading of a source)"
    if pt == "SPECULATIVE":
        return "SPECULATIVE (OBRI, not evidence)"
    return pt


def _is_model_prediction(provenance_type: Optional[str]) -> bool:
    return (provenance_type or "").upper() == "MODEL-PREDICTED"


def _annotate_claim(row: Dict[str, Any]) -> Dict[str, Any]:
    """Attach the derived evidence label + prediction flag to a claim-shaped row."""
    pt = row.get("provenance_type")
    rs = row.get("review_status")
    row["evidence_status"] = pt  # directive's Axis-1 label, surfaced explicitly
    row["evidence_label"] = evidence_label(pt, rs)
    row["is_model_prediction"] = _is_model_prediction(pt)
    row["is_unreviewed_obri_prediction"] = (
        _is_model_prediction(pt) and rs != "independently_reviewed"
    )
    return row


def _source_refs(conn, owner_table: str, owner_id: str) -> List[Dict[str, Any]]:
    """Repo-relative artifact citations for an owner row (never filesystem-absolute)."""
    with _cur(conn) as cur:
        cur.execute(
            """SELECT path, locator, commit_hash, content_hash
                 FROM orkb.source_ref
                WHERE owner_table = %s AND owner_id = %s
                ORDER BY id""",
            (owner_table, owner_id),
        )
        return [dict(r) for r in cur.fetchall()]


def _approx_tokens(text: str) -> int:
    return len(text) // 4 + 1


def _or_terms(text: str) -> str:
    """Sanitized OR-of-terms tsquery string (alnum tokens only => injection-safe).

    ``websearch_to_tsquery`` ANDs every term (good for precise retrieval); for
    broad topic recall (contradictions / context package) we OR the terms. Only
    [a-z0-9] tokens survive, so user text can never become SQL or tsquery syntax.
    """
    toks = [t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(t) > 1]
    return " | ".join(dict.fromkeys(toks))


def _match_claim_ids_or(conn, topic: str, limit: int = 100) -> set:
    """Claim ids whose full text matches ANY term of the topic (OR recall)."""
    terms = _or_terms(topic)
    if not terms:
        return set()
    with _cur(conn) as cur:
        cur.execute(
            "SELECT id FROM orkb.claim WHERE tsv @@ to_tsquery('english', %s) LIMIT %s",
            (terms, limit),
        )
        return {r["id"] for r in cur.fetchall()}


# ---------------------------------------------------------------------------
# Tool 1 — search_research
# ---------------------------------------------------------------------------
_SEARCH_KINDS = ("claim", "experiment", "publication", "mechanism", "dataset", "document")


def search_research(query: str, filters: Optional[Dict[str, Any]] = None,
                    limit: int = 20) -> Dict[str, Any]:
    """Full-text search papers/experiments/methods/results/claims/datasets/notes.

    ``filters`` (all optional, all parameterized): ``kind`` (one of
    claim/experiment/publication/mechanism/dataset/document), ``provenance_type``,
    ``polarity``, ``review_status``.
    """
    filters = filters or {}
    limit = _clamp(limit, 20)
    kind = filters.get("kind")
    kinds = [kind] if kind in _SEARCH_KINDS else list(_SEARCH_KINDS)
    results: List[Dict[str, Any]] = []
    conn = _connect()
    try:
        with _cur(conn) as cur:
            if "claim" in kinds:
                sql = """SELECT 'claim' AS kind, id, statement AS title, provenance_type,
                                review_status, maturity, polarity, experiment_id, publication_id,
                                ts_rank(tsv, websearch_to_tsquery('english', %s)) AS rank
                           FROM orkb.claim
                          WHERE tsv @@ websearch_to_tsquery('english', %s)"""
                params: List[Any] = [query, query]
                if filters.get("provenance_type") in _PROVENANCE_VALUES:
                    sql += " AND provenance_type = %s"; params.append(filters["provenance_type"])
                if filters.get("polarity"):
                    sql += " AND polarity = %s"; params.append(filters["polarity"])
                if filters.get("review_status"):
                    sql += " AND review_status = %s"; params.append(filters["review_status"])
                sql += " ORDER BY rank DESC LIMIT %s"; params.append(limit)
                cur.execute(sql, params)
                for r in cur.fetchall():
                    results.append(_annotate_claim(dict(r)))
            if "experiment" in kinds:
                cur.execute(
                    """SELECT 'experiment' AS kind, id, title, question, program, status,
                              verdict, key_limitation,
                              ts_rank(tsv, websearch_to_tsquery('english', %s)) AS rank
                         FROM orkb.experiment
                        WHERE tsv @@ websearch_to_tsquery('english', %s)
                        ORDER BY rank DESC LIMIT %s""",
                    (query, query, limit),
                )
                for r in cur.fetchall():
                    d = dict(r)
                    d["carries_verdict"] = d.get("verdict") is not None
                    results.append(d)
            if "publication" in kinds:
                cur.execute(
                    """SELECT 'publication' AS kind, id, title, year, venue, doi, license,
                              ts_rank(tsv, websearch_to_tsquery('english', %s)) AS rank
                         FROM orkb.publication
                        WHERE tsv @@ websearch_to_tsquery('english', %s)
                        ORDER BY rank DESC LIMIT %s""",
                    (query, query, limit),
                )
                results.extend(dict(r) for r in cur.fetchall())
            if "mechanism" in kinds:
                cur.execute(
                    """SELECT 'mechanism' AS kind, id, name AS title, species,
                              status_representation, identifiability,
                              ts_rank(tsv, websearch_to_tsquery('english', %s)) AS rank
                         FROM orkb.mechanism
                        WHERE tsv @@ websearch_to_tsquery('english', %s)
                        ORDER BY rank DESC LIMIT %s""",
                    (query, query, limit),
                )
                results.extend(dict(r) for r in cur.fetchall())
            if "dataset" in kinds:
                cur.execute(
                    """SELECT 'dataset' AS kind, id, name AS title, modality, availability,
                              license, species_strain,
                              ts_rank(tsv, websearch_to_tsquery('english', %s)) AS rank
                         FROM orkb.dataset
                        WHERE tsv @@ websearch_to_tsquery('english', %s)
                        ORDER BY rank DESC LIMIT %s""",
                    (query, query, limit),
                )
                results.extend(dict(r) for r in cur.fetchall())
            if "document" in kinds:
                cur.execute(
                    """SELECT 'document' AS kind, id, title, doc_type, experiment_id,
                              ts_rank(tsv, websearch_to_tsquery('english', %s)) AS rank
                         FROM orkb.document
                        WHERE tsv @@ websearch_to_tsquery('english', %s)
                        ORDER BY rank DESC LIMIT %s""",
                    (query, query, limit),
                )
                results.extend(dict(r) for r in cur.fetchall())
    finally:
        conn.close()
    results.sort(key=lambda r: float(r.get("rank") or 0.0), reverse=True)
    results = results[:limit]
    return {
        "tool": "search_research",
        "query": query,
        "filters": filters,
        "count": len(results),
        "evidence_status": "insufficient" if not results else "ok",
        "results": results,
    }


# ---------------------------------------------------------------------------
# Tool 2 — get_evidence
# ---------------------------------------------------------------------------
def get_evidence(claim_or_topic: str, limit: int = 10) -> Dict[str, Any]:
    """Claims matching a topic (or an exact claim id) with their exact source_refs
    + evidence status. Says 'insufficient' and fabricates nothing when empty."""
    limit = _clamp(limit, 10)
    conn = _connect()
    try:
        with _cur(conn) as cur:
            # exact id first, then full-text
            cur.execute(
                """SELECT c.id, c.statement, c.provenance_type, c.evidence_class,
                          c.review_status, c.maturity, c.polarity, c.experiment_id,
                          c.publication_id, c.superseded_by,
                          CASE WHEN lower(c.id)=lower(%s) THEN 1.0
                               ELSE ts_rank(c.tsv, websearch_to_tsquery('english', %s)) END AS rank
                     FROM orkb.claim c
                    WHERE lower(c.id)=lower(%s)
                       OR c.tsv @@ websearch_to_tsquery('english', %s)
                    ORDER BY rank DESC
                    LIMIT %s""",
                (claim_or_topic, claim_or_topic, claim_or_topic, claim_or_topic, limit),
            )
            claims = [dict(r) for r in cur.fetchall()]
            for c in claims:
                _annotate_claim(c)
                c["source_refs"] = _source_refs(conn, "claim", c["id"])
    finally:
        conn.close()
    if not claims:
        return {
            "tool": "get_evidence",
            "query": claim_or_topic,
            "count": 0,
            "evidence_status": "insufficient",
            "note": "No claim in ORKB matches this topic. No citation is invented.",
            "claims": [],
        }
    return {
        "tool": "get_evidence",
        "query": claim_or_topic,
        "count": len(claims),
        "evidence_status": "ok",
        "claims": claims,
    }


# ---------------------------------------------------------------------------
# Tool 3 — trace_claim
# ---------------------------------------------------------------------------
# Provenance → dependency-step classification. Each step is labelled by the
# TARGET NODE's OWN provenance (the claim/publication/dataset row), NEVER by
# substring-matching the free-text ``evidence_ref`` prose. The previous
# implementation matched ``"MEASURED" in evidence_ref`` and so reported an
# INFERRED node (e.g. CLM-CENGEN-RECEPTORSIGN-INFERRED, whose prose reads
# "measured-expression -> INFERRED-sign") as a MEASURED endpoint — a confident
# WRONG provenance, the single most dangerous failure for a provenance KB.
# The ONLY edge-prose signal still honoured is an explicit, curated
# ``INHERITED-ASSUMPTION`` marker, and it can only make a step MORE cautious
# (push it to INHERITED-ASSUMPTION) — it can never promote anything to MEASURED.
_MEASURED_PROV = {"MEASURED"}
_INHERITED_PROV = {"INFERRED", "LITERATURE-INTERPRETED"}
_MODEL_PROV = {"MODEL-PREDICTED", "SPECULATIVE"}


def _classify_step(evidence_ref: Optional[str], to_type: str,
                   to_provenance: Optional[str]) -> str:
    """Classify a (non-``supersedes``) dependency step by the TARGET NODE's own
    provenance. Returns MEASURED / INHERITED-ASSUMPTION / MODEL-PREDICTED /
    EXPERIMENT / DERIVED. ``supersedes`` edges are history and never reach here.
    """
    prov = (to_provenance or "").upper()
    # Explicit, curated inherited-assumption marker (a deliberate tag, not
    # narrative prose). Only ever makes the step more cautious.
    if "INHERITED-ASSUMPTION" in (evidence_ref or "").upper():
        return "INHERITED-ASSUMPTION"
    if to_type in ("publication", "dataset"):
        return "MEASURED"  # a primary published / measured source
    if prov in _MEASURED_PROV:
        return "MEASURED"
    if prov in _INHERITED_PROV:
        return "INHERITED-ASSUMPTION"  # an inference/reading the claim INHERITS
    if prov in _MODEL_PROV:
        return "MODEL-PREDICTED"  # an unreviewed derivation, not a measurement
    if to_type == "experiment":
        return "EXPERIMENT"
    return "DERIVED"


def trace_claim(claim_id: str, max_depth: int = 8) -> Dict[str, Any]:
    """Follow depends_on / supersedes edges from a claim to its primary
    measurements, labelling each step by the TARGET NODE's own provenance
    (MEASURED vs INHERITED-ASSUMPTION vs MODEL-PREDICTED).

    Honesty contract: ``reaches_measured_source`` is True ONLY when the chain
    reaches a genuine measured primary source AND no INFERRED/LITERATURE-
    INTERPRETED hop sits in it; ``inherited_assumptions`` lists the inferred /
    literature / curated-assumption hops the conclusion inherits; and
    ``provenance_floor`` reports the weakest link the conclusion rests on. A
    ``supersedes`` edge is treated as HISTORY: it is recorded (and remains
    walkable) but does NOT count toward the provenance floor and is not
    descended into (the superseded claim is replaced, not a dependency)."""
    conn = _connect()
    try:
        with _cur(conn) as cur:
            cur.execute(
                """SELECT id, statement, provenance_type, review_status, maturity, polarity
                     FROM orkb.claim WHERE lower(id)=lower(%s)""",
                (claim_id,),
            )
            root = cur.fetchone()
            if root is None:
                return {
                    "tool": "trace_claim",
                    "claim_id": claim_id,
                    "found": False,
                    "evidence_status": "not_found",
                    "note": "No such claim id in ORKB.",
                }
            root = _annotate_claim(dict(root))
            steps: List[Dict[str, Any]] = []
            measured_endpoints: List[Dict[str, Any]] = []
            inherited_assumptions: List[Dict[str, Any]] = []
            model_predicted_steps: List[Dict[str, Any]] = []
            rests_on_inferred_step = False
            visited = {("claim", root["id"])}
            frontier = [("claim", root["id"], 0)]
            while frontier:
                ftype, fid, depth = frontier.pop(0)
                if depth >= max_depth:
                    continue
                cur.execute(
                    """SELECT from_type, from_id, to_type, to_id, relation, evidence_ref
                         FROM orkb.claim_relationship
                        WHERE from_type=%s AND from_id=%s
                          AND relation IN ('depends_on','supersedes')
                          AND superseded_by IS NULL
                        ORDER BY id""",
                    (ftype, fid),
                )
                edges = [dict(r) for r in cur.fetchall()]
                for e in edges:
                    to_prov = None
                    to_stmt = None
                    if e["to_type"] == "claim":
                        cur.execute(
                            "SELECT statement, provenance_type FROM orkb.claim WHERE id=%s",
                            (e["to_id"],),
                        )
                        tr = cur.fetchone()
                        if tr:
                            to_stmt = tr["statement"]
                            to_prov = tr["provenance_type"]
                    elif e["to_type"] == "publication":
                        cur.execute("SELECT title FROM orkb.publication WHERE id=%s", (e["to_id"],))
                        tr = cur.fetchone()
                        to_stmt = tr["title"] if tr else None
                    elif e["to_type"] == "experiment":
                        cur.execute(
                            "SELECT title, verdict FROM orkb.experiment WHERE id=%s", (e["to_id"],))
                        tr = cur.fetchone()
                        to_stmt = tr["title"] if tr else None
                    # A 'supersedes' edge is HISTORY (this claim REPLACES that one),
                    # NOT an evidential dependency: record it (it stays walkable) but
                    # do not classify it, count it toward the floor, or descend into it.
                    is_history = (e["relation"] == "supersedes")
                    kind = ("SUPERSEDED-HISTORY" if is_history
                            else _classify_step(e["evidence_ref"], e["to_type"], to_prov))
                    step = {
                        "from": {"type": e["from_type"], "id": e["from_id"]},
                        "to": {"type": e["to_type"], "id": e["to_id"],
                               "statement": to_stmt, "provenance_type": to_prov},
                        "relation": e["relation"],
                        "dependency_kind": kind,
                        "evidence_ref": e["evidence_ref"],
                        "depth": depth + 1,
                    }
                    steps.append(step)
                    if is_history:
                        continue  # do not classify or traverse a superseded claim
                    # rests_on_inferred_step keys off the NODE's own provenance
                    # (INFERRED / LITERATURE-INTERPRETED), independent of edge prose.
                    if (to_prov or "").upper() in _INHERITED_PROV:
                        rests_on_inferred_step = True
                    if kind == "MEASURED":
                        measured_endpoints.append(step["to"])
                    elif kind == "INHERITED-ASSUMPTION":
                        inherited_assumptions.append(step["to"])
                    elif kind == "MODEL-PREDICTED":
                        model_predicted_steps.append(step["to"])
                    key = (e["to_type"], e["to_id"])
                    if key not in visited:
                        visited.add(key)
                        frontier.append((e["to_type"], e["to_id"], depth + 1))
    finally:
        conn.close()

    measured_endpoints = _uniq_nodes(measured_endpoints)
    inherited_assumptions = _uniq_nodes(inherited_assumptions)
    model_predicted_steps = _uniq_nodes(model_predicted_steps)
    # Provenance floor = weakest link the conclusion rests on.
    if model_predicted_steps:
        provenance_floor = "MODEL-PREDICTED"
    elif rests_on_inferred_step:
        provenance_floor = "INFERRED"
    elif measured_endpoints:
        provenance_floor = "MEASURED"
    else:
        provenance_floor = root.get("provenance_type") or "UNKNOWN"
    # Honest reach: a genuine measured source AND no inferred/literature hop above it.
    reaches_measured = bool(measured_endpoints) and not rests_on_inferred_step
    return {
        "tool": "trace_claim",
        "claim_id": root["id"],
        "found": True,
        "evidence_status": "ok",
        "root_claim": root,
        "n_steps": len(steps),
        "reaches_measured_source": reaches_measured,
        "rests_on_inferred_step": rests_on_inferred_step,
        "provenance_floor": provenance_floor,
        "measured_endpoints": measured_endpoints,
        "inherited_assumptions": inherited_assumptions,
        "model_predicted_steps": model_predicted_steps,
        "honest_summary": _trace_summary(root, measured_endpoints, inherited_assumptions,
                                          model_predicted_steps, provenance_floor,
                                          rests_on_inferred_step),
        "trace": steps,
    }


def _uniq_nodes(nodes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen, out = set(), []
    for n in nodes:
        if n["id"] in seen:
            continue
        seen.add(n["id"])
        out.append(n)
    return out


def _trace_summary(root, measured, inherited, model, floor, rests_on_inferred) -> str:
    parts = [f"{root['id']} [{root.get('provenance_type')}] rests on provenance floor = {floor}."]
    if inherited:
        parts.append("INHERITED ASSUMPTION(S) in the chain (NOT measurements): "
                     + ", ".join(f"{n['id']}[{n.get('provenance_type') or n.get('type')}]"
                                 for n in inherited) + ".")
    if model:
        parts.append("Unreviewed model-predicted step(s): "
                     + ", ".join(n["id"] for n in model) + ".")
    if measured:
        parts.append("Measured primary source(s): "
                     + ", ".join(n["id"] for n in measured[:6]) + ".")
    if rests_on_inferred:
        parts.append("=> NOT a pure measurement chain: it passes through an inferred/literature "
                     "step, so the conclusion is only as strong as that inference.")
    return " ".join(parts)


# ---------------------------------------------------------------------------
# Tool 4 — find_contradictions
# ---------------------------------------------------------------------------
def find_contradictions(topic: str, limit: int = 20) -> Dict[str, Any]:
    """Conflicting experiments/interpretations for a topic via the
    claim_relationship 'contradicts' edges. Both sides preserved."""
    limit = _clamp(limit, 20)
    conn = _connect()
    try:
        matched = _match_claim_ids_or(conn, topic)
        with _cur(conn) as cur:
            cur.execute(
                """SELECT id, from_type, from_id, to_type, to_id, relation, evidence_ref
                     FROM orkb.claim_relationship
                    WHERE relation='contradicts' AND superseded_by IS NULL
                    ORDER BY id""",
            )
            edges = [dict(r) for r in cur.fetchall()]

            def _side(ttype: str, tid: str) -> Dict[str, Any]:
                if ttype == "claim":
                    cur.execute(
                        """SELECT id, statement, provenance_type, review_status, maturity, polarity
                             FROM orkb.claim WHERE id=%s""", (tid,))
                    r = cur.fetchone()
                    return _annotate_claim(dict(r)) if r else {"id": tid, "type": ttype}
                if ttype == "experiment":
                    cur.execute("SELECT id, title, verdict FROM orkb.experiment WHERE id=%s", (tid,))
                    r = cur.fetchone()
                    return dict(r) if r else {"id": tid, "type": ttype}
                cur.execute("SELECT id, title FROM orkb.publication WHERE id=%s", (tid,))
                r = cur.fetchone()
                return dict(r) if r else {"id": tid, "type": ttype}

            conflicts = []
            for e in edges:
                # Keep an edge only if an endpoint claim matched the topic. If NOTHING
                # matched the topic, return no contradictions (insufficient) rather than
                # dumping every edge in the DB for an unrelated query.
                endpoints = {e["from_id"], e["to_id"]}
                if not (endpoints & matched):
                    continue
                conflicts.append({
                    "relationship_id": e["id"],
                    "relation": "contradicts",
                    "from": _side(e["from_type"], e["from_id"]),
                    "to": _side(e["to_type"], e["to_id"]),
                    "evidence_ref": e["evidence_ref"],
                })
                if len(conflicts) >= limit:
                    break
    finally:
        conn.close()
    return {
        "tool": "find_contradictions",
        "topic": topic,
        "count": len(conflicts),
        "evidence_status": "insufficient" if not conflicts else "ok",
        "note": None if conflicts else "No contradiction edges match this topic; none invented.",
        "contradictions": conflicts,
    }


# ---------------------------------------------------------------------------
# Tool 5 — find_datasets
# ---------------------------------------------------------------------------
def find_datasets(topic: str, limit: int = 20) -> Dict[str, Any]:
    """Datasets relevant to a topic + their measurement limitations."""
    limit = _clamp(limit, 20)
    conn = _connect()
    try:
        with _cur(conn) as cur:
            cur.execute(
                """SELECT id, name, repo_url, species_strain, modality, availability,
                          access_conditions, license, primary_pub_doi, source_dataset,
                          ts_rank(tsv, websearch_to_tsquery('english', %s)) AS rank
                     FROM orkb.dataset
                    WHERE tsv @@ websearch_to_tsquery('english', %s)
                       OR lower(id)=lower(%s)
                    ORDER BY rank DESC
                    LIMIT %s""",
                (topic, topic, topic, limit),
            )
            rows = []
            for r in cur.fetchall():
                d = dict(r)
                d["measurement_limitations"] = {
                    "availability": d.get("availability"),
                    "access_conditions": d.get("access_conditions"),
                    "modality": d.get("modality"),
                    "license": d.get("license"),
                }
                rows.append(d)
    finally:
        conn.close()
    return {
        "tool": "find_datasets",
        "topic": topic,
        "count": len(rows),
        "evidence_status": "insufficient" if not rows else "ok",
        "note": None if rows else "No dataset matches this topic; none invented.",
        "datasets": rows,
    }


# ---------------------------------------------------------------------------
# Tool 6 — get_research_status
# ---------------------------------------------------------------------------
def get_research_status(topic: str, limit: int = 20) -> Dict[str, Any]:
    """Reviewed conclusions + open questions for a topic. Running experiments
    (NULL verdict) are surfaced separately and carry NO verdict."""
    limit = _clamp(limit, 20)
    conn = _connect()
    try:
        with _cur(conn) as cur:
            # reviewed conclusions: experiments matching topic that have an independent review
            cur.execute(
                """SELECT e.id, e.title, e.verdict, e.status, e.key_limitation,
                          r.verdict AS review_verdict, r.reviewer
                     FROM orkb.experiment e
                     JOIN orkb.review r ON r.experiment_id = e.id
                          AND r.review_status='independently_reviewed'
                    WHERE e.tsv @@ websearch_to_tsquery('english', %s)
                    ORDER BY e.id LIMIT %s""",
                (topic, limit),
            )
            reviewed = [dict(r) for r in cur.fetchall()]
            # reviewed claims (independently_reviewed) matching the topic
            cur.execute(
                """SELECT id, statement, provenance_type, review_status, polarity
                     FROM orkb.claim
                    WHERE review_status='independently_reviewed'
                      AND tsv @@ websearch_to_tsquery('english', %s)
                    ORDER BY id LIMIT %s""",
                (topic, limit),
            )
            reviewed_claims = [_annotate_claim(dict(r)) for r in cur.fetchall()]
            # running / no-verdict experiments
            cur.execute(
                """SELECT id, title, status, key_limitation
                     FROM orkb.experiment
                    WHERE verdict IS NULL
                      AND tsv @@ websearch_to_tsquery('english', %s)
                    ORDER BY id LIMIT %s""",
                (topic, limit),
            )
            running = [dict(r) for r in cur.fetchall()]
            for r in running:
                r["verdict"] = None
                r["note"] = "running / not concluded -- carries no verdict"
            # open questions: explicit table + unknown-polarity scoreboard claims (phrased as Qs)
            cur.execute(
                """SELECT id, text, blocking_measurement, resolving_experiment
                     FROM orkb.open_question
                    WHERE to_tsvector('english', coalesce(text,''))
                          @@ websearch_to_tsquery('english', %s)
                    ORDER BY id LIMIT %s""",
                (topic, limit),
            )
            open_qs = [dict(r) for r in cur.fetchall()]
            cur.execute(
                """SELECT id, statement, provenance_type, review_status
                     FROM orkb.claim
                    WHERE polarity='unknown'
                      AND tsv @@ websearch_to_tsquery('english', %s)
                    ORDER BY id LIMIT %s""",
                (topic, limit),
            )
            for r in cur.fetchall():
                open_qs.append({
                    "id": r["id"],
                    "text": r["statement"],
                    "evidence_status": r["provenance_type"],
                    "review_status": r["review_status"],
                    "source": "open-question claim (unknown polarity)",
                })
    finally:
        conn.close()
    has_any = bool(reviewed or reviewed_claims or running or open_qs)
    return {
        "tool": "get_research_status",
        "topic": topic,
        "evidence_status": "ok" if has_any else "insufficient",
        "reviewed_conclusions": reviewed,
        "reviewed_claims": reviewed_claims,
        "running_no_verdict": running,
        "open_questions": open_qs,
    }


# ---------------------------------------------------------------------------
# Capability — get_research_context (token-budgeted package)
# ---------------------------------------------------------------------------
def get_research_context(mechanism: str, token_budget: int = 2000) -> Dict[str, Any]:
    """'Everything OBRI knows about X' within a token budget: supporting papers +
    results + contradictions + open questions, truncated to the budget."""
    try:
        token_budget = max(200, int(token_budget))
    except (TypeError, ValueError):
        token_budget = 2000

    package: Dict[str, Any] = {
        "tool": "get_research_context",
        "mechanism": mechanism,
        "token_budget": token_budget,
        "sections": {},
        "truncated": False,
    }
    spent = _approx_tokens(mechanism) + 20
    sections: Dict[str, List[Any]] = {
        "supporting_papers": [],
        "results": [],
        "contradictions": [],
        "open_questions": [],
    }

    def _add(section: str, item: Any, text_for_cost: str) -> bool:
        nonlocal spent
        cost = _approx_tokens(text_for_cost)
        if spent + cost > token_budget:
            package["truncated"] = True
            return False
        sections[section].append(item)
        spent += cost
        return True

    # Pull the raw material. Results/papers/open-questions use OR-recall (breadth
    # for 'everything OBRI knows about X'); contradictions reuse the tool (also OR).
    contra = find_contradictions(mechanism, limit=20)
    terms = _or_terms(mechanism)
    results_c: List[Any] = []
    papers_c: List[Any] = []
    openq_c: List[Any] = []
    if terms:
        conn = _connect()
        try:
            with _cur(conn) as cur:
                cur.execute(
                    """SELECT id, statement, provenance_type, review_status, polarity, publication_id
                         FROM orkb.claim
                        WHERE tsv @@ to_tsquery('english', %s)
                        ORDER BY ts_rank(tsv, to_tsquery('english', %s)) DESC
                        LIMIT 40""",
                    (terms, terms),
                )
                claims = [dict(r) for r in cur.fetchall()]
                pub_ids = set()
                for c in claims:
                    _annotate_claim(c)
                    srefs = _source_refs(conn, "claim", c["id"])
                    item = {
                        "id": c["id"], "statement": c["statement"],
                        "evidence_label": c["evidence_label"], "evidence_status": c["evidence_status"],
                        "polarity": c["polarity"], "review_status": c["review_status"],
                        "sources": [s["path"] + (":" + s["locator"] if s.get("locator") else "")
                                    for s in srefs],
                    }
                    results_c.append((item, c["statement"]))
                    if c.get("publication_id"):
                        pub_ids.add(c["publication_id"])
                    if c["polarity"] == "unknown":
                        openq_c.append(({"id": c["id"], "text": c["statement"]}, c["statement"]))
                if pub_ids:
                    cur.execute(
                        "SELECT id, title, year, venue, doi FROM orkb.publication WHERE id = ANY(%s)",
                        (list(pub_ids),),
                    )
                    papers_c = [(dict(r), (r["title"] or "") + (r["id"] or "")) for r in cur.fetchall()]
        finally:
            conn.close()

    contra_c = [(
        {"from": con["from"].get("id"), "from_statement": con["from"].get("statement"),
         "to": con["to"].get("id"), "to_statement": con["to"].get("statement"),
         "evidence_ref": con["evidence_ref"]},
        (con["from"].get("statement") or "") + (con["to"].get("statement") or ""),
    ) for con in contra.get("contradictions", [])]

    # Round-robin across sections so the budget buys BREADTH (papers + results +
    # contradictions + open questions), not just a wall of one section.
    queues = {
        "results": list(results_c),
        "contradictions": list(contra_c),
        "supporting_papers": list(papers_c),
        "open_questions": list(openq_c),
    }
    order = ["results", "contradictions", "supporting_papers", "open_questions"]
    progressing = True
    while progressing:
        progressing = False
        for sec in order:
            if queues[sec]:
                item, cost_text = queues[sec][0]
                if _add(sec, item, cost_text):
                    queues[sec].pop(0)
                    progressing = True
                # if it didn't fit, leave it; a smaller item from another section may
        if any(queues[s] for s in order) and not progressing:
            break

    package["sections"] = sections
    package["approx_tokens_used"] = spent
    package["evidence_status"] = (
        "insufficient" if not any(sections.values()) else "ok"
    )
    package["counts"] = {k: len(v) for k, v in sections.items()}
    return package


# ---------------------------------------------------------------------------
# Tiny CLI demo (read-only)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import json
    import sys

    demo = sys.argv[1] if len(sys.argv) > 1 else "search_research"
    arg = sys.argv[2] if len(sys.argv) > 2 else "receptor sign"
    fn = {
        "search_research": lambda: search_research(arg),
        "get_evidence": lambda: get_evidence(arg),
        "trace_claim": lambda: trace_claim(arg),
        "find_contradictions": lambda: find_contradictions(arg),
        "find_datasets": lambda: find_datasets(arg),
        "get_research_status": lambda: get_research_status(arg),
        "get_research_context": lambda: get_research_context(arg, 1500),
    }.get(demo)
    if fn is None:
        print("unknown tool:", demo); sys.exit(2)
    print(json.dumps(fn(), indent=2, default=str))
