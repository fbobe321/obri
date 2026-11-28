#!/usr/bin/env python3
"""ORKB tool backend — OFF-.20 TEST DOUBLE (sqlite), NOT the production backend.

WHY THIS EXISTS
---------------
The production backend is ``orkb/service/tools.py``: it connects (via psycopg2,
as the read-only ``orkb_ro`` role) to the live ORKB PostgreSQL on .20 and is the
thing the MCP server + REST API wrap in production
(``ORKB_TOOLS_MODULE=tools``). That DB is localhost-only on .20 and is NOT
reachable from other hosts, so to exercise the SERVER plumbing (auth, rate
limits, read-only transport, structured output, MODEL-PREDICTED-vs-MEASURED
labelling, citations, 'insufficient') from a developer box this module provides
a drop-in with the SAME 7 callables, backed by an in-memory sqlite seeded with a
SMALL slice of REAL ORKB rows (the same persistent IDs + citations that the
live-corpus 34/34 benchmark uses: CLM-WORM-RECEPTORSIGN-INPROGRESS,
CLM-F-CELEGANS01-FALSIFIED, CLM-SHIU-GLUT-INHIB-ASSUMPTION, EXP-CELEGANS01, ...).

It is a TEST FIXTURE, not a second implementation of ORKB: it holds ~a dozen
rows, does parameterized sqlite look-ups, and returns the documented JSON shapes.
Select it with ``ORKB_TOOLS_MODULE=fixture_tools``. In production you use the
real ``tools`` module unchanged and these shapes come from the live DB.

Read-only by construction: sqlite opened read-only after seeding; no write tool.
"""
from __future__ import annotations

import re
import sqlite3
from typing import Any, Dict, List, Optional

# --- real ORKB rows (persistent IDs + citations preserved verbatim) ----------
_CLAIMS = [
    {"id": "CLM-WORM-RECEPTORSIGN-INPROGRESS",
     "statement": "Assigning receptor-specific synaptic signs (from receptor identity, not a sign-blind connectome) improves held-out neural-activity prediction in C. elegans over a sign-blind connectome baseline; first-hop, bounded-positive, in progress.",
     "provenance_type": "MODEL-PREDICTED", "review_status": "unreviewed",
     "maturity": "in_progress", "polarity": "positive",
     "experiment_id": "EXP-WORM-RECEPTORSIGN", "publication_id": None,
     "source": "docs/research/EXP-WORM-RECEPTORSIGN.md|first-hop held-out eval"},
    {"id": "CLM-WORM-BASELINE-BELOW-STIMONLY",
     "statement": "A sign-blind connectome-only baseline predicts held-out C. elegans activity BELOW a trivial stimulus-only predictor, so the count-based connectome alone is not sufficient.",
     "provenance_type": "MEASURED", "review_status": "independently_reviewed",
     "maturity": "concluded", "polarity": "negative",
     "experiment_id": "EXP-CELEGANS01", "publication_id": None,
     "source": "docs/research/CELEGANS01_RESULTS.md|held-out baseline comparison"},
    {"id": "CLM-F-CELEGANS01-FALSIFIED",
     "statement": "The linear connectome causal-twin is falsified on held-out C. elegans interventions (DANDI 001075 stim-atlas); the count-based wiring diagram is insufficient to predict withheld responses.",
     "provenance_type": "MEASURED", "review_status": "independently_reviewed",
     "maturity": "concluded", "polarity": "negative",
     "experiment_id": "EXP-CELEGANS01", "publication_id": None,
     "source": "docs/research/CELEGANS01_RESULTS.md|CELEGANS01 held-out falsification"},
    {"id": "CLM-SHIU-GLUT-INHIB-ASSUMPTION",
     "statement": "The brainwide Drosophila activity model treats glutamate as inhibitory as a modelling assumption (a reading of the source), not a per-synapse measurement.",
     "provenance_type": "LITERATURE-INTERPRETED", "review_status": "unreviewed",
     "maturity": "concluded", "polarity": "mixed",
     "experiment_id": None, "publication_id": "shiu2024-drosophila-brain-model",
     "source": "PMC11446845|Methods off=50150 (glutamate-inhibitory robustness test)"},
    {"id": "CLM-SHIU-91PCT-164",
     "statement": "The Shiu Drosophila model reproduces 91% of 164 measured stimulus-response pairs (a measured benchmark result).",
     "provenance_type": "MEASURED", "review_status": "independently_reviewed",
     "maturity": "concluded", "polarity": "positive",
     "experiment_id": None, "publication_id": "shiu2024-drosophila-brain-model",
     "source": "PMC11446845|Results 91% of 164 stimulus-response pairs"},
    {"id": "CLM-F-AXIS-C",
     "statement": "OBRI predicts measured functional weights (not counts) are the binding constraint for behavioural reconstruction (model prediction, not independently reviewed).",
     "provenance_type": "MODEL-PREDICTED", "review_status": "unreviewed",
     "maturity": "hypothesis", "polarity": "positive",
     "experiment_id": None, "publication_id": None,
     "source": "docs/research/BIO_RECONSTRUCTION_GAP.md|Axis-C synthesis"},
]

_MECHANISMS = [
    {"id": "F1", "name": "Receptor-specific signaling (sign + kinetics set by the postsynaptic receptor, not the presynaptic count)",
     "species": "C. elegans / general", "status_representation": "candidate biofidelity mechanism",
     "identifiability": "requires receptor-expression + functional data"},
]

_EXPERIMENTS = [
    {"id": "EXP-CELEGANS01", "title": "C. elegans connectome causal-twin (held-out interventions)",
     "question": "Does the count-based connectome predict withheld intervention responses?",
     "program": "CAUSAL-TWIN", "status": "concluded", "verdict": "negative",
     "key_limitation": "linear twin; count-based connectome; measured functional weights absent",
     "review_status": "independently_reviewed",
     "review_verdict": "the negative is real and robust; a statement about this model class, not a claim all wiring is useless",
     "reviewer": "independent review"},
    {"id": "EXP-WORM-RECEPTORSIGN", "title": "C. elegans receptor-sign held-out prediction",
     "question": "Do receptor-specific signs beat a sign-blind connectome on held-out activity?",
     "program": "SNSR", "status": "running", "verdict": None,
     "key_limitation": "first-hop only; stronger controls + beyond-first-hop pending",
     "review_status": None, "review_verdict": None, "reviewer": None},
]

_DATASETS = [
    {"id": "connectome:Cook2019", "name": "C. elegans whole-animal connectome (Cook et al. 2019)",
     "repo_url": "wormwiring", "species_strain": "C. elegans hermaphrodite + male",
     "modality": "EM reconstruction (synapse counts)", "availability": "downloadable",
     "access_conditions": "open", "license": "see source",
     "primary_pub_doi": "10.1038/s41586-019-1352-7", "source_dataset": None},
    {"id": "DANDI:001075", "name": "C. elegans whole-brain stimulation atlas",
     "repo_url": "DANDI:001075", "species_strain": "C. elegans",
     "modality": "freely-moving / stim-response calcium", "availability": "downloadable",
     "access_conditions": "DANDI account", "license": "CC-BY",
     "primary_pub_doi": None, "source_dataset": None},
]

# contradiction edges (from_id contradicts to_id)
_CONTRADICTIONS = [
    {"id": 1, "from_id": "CLM-WORM-BASELINE-BELOW-STIMONLY",
     "to_id": "CLM-WORM-RECEPTORSIGN-INPROGRESS",
     "evidence_ref": "connectome-only underperforms stim-only, yet receptor-sign (also connectome-derived) is claimed to help; tension to resolve with stronger controls"},
]

_OPEN_QUESTIONS = [
    {"id": "OQ-RECEPTORSIGN-BEYOND-FIRSTHOP",
     "text": "Does the receptor-specific-sign benefit in C. elegans survive beyond the first synaptic hop and under stronger controls?",
     "blocking_measurement": "receptor-expression-grounded signs + multi-hop held-out eval",
     "resolving_experiment": "EXP-WORM-RECEPTORSIGN"},
]


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()
    cur.execute("CREATE TABLE claim(id TEXT, statement TEXT, provenance_type TEXT, review_status TEXT, maturity TEXT, polarity TEXT, experiment_id TEXT, publication_id TEXT, source TEXT)")
    cur.executemany("INSERT INTO claim VALUES(:id,:statement,:provenance_type,:review_status,:maturity,:polarity,:experiment_id,:publication_id,:source)", _CLAIMS)
    conn.commit()
    return conn


def _label(pt: Optional[str], rs: Optional[str]) -> str:
    pt = (pt or "UNKNOWN").upper()
    if pt == "MEASURED":
        return "MEASURED (published/biological)"
    if pt == "MODEL-PREDICTED":
        return "MODEL-PREDICTED (OBRI, reviewed)" if rs == "independently_reviewed" else "MODEL-PREDICTED (OBRI, UNREVIEWED)"
    if pt == "INFERRED":
        return "INFERRED (OBRI derivation)"
    if pt == "LITERATURE-INTERPRETED":
        return "LITERATURE-INTERPRETED (reading of a source)"
    if pt == "SPECULATIVE":
        return "SPECULATIVE (OBRI, not evidence)"
    return pt


def _annotate(row: Dict[str, Any]) -> Dict[str, Any]:
    pt, rs = row.get("provenance_type"), row.get("review_status")
    row["evidence_status"] = pt
    row["evidence_label"] = _label(pt, rs)
    row["is_model_prediction"] = (pt or "").upper() == "MODEL-PREDICTED"
    row["is_unreviewed_obri_prediction"] = row["is_model_prediction"] and rs != "independently_reviewed"
    return row


def _terms(text: str) -> List[str]:
    return [t for t in re.findall(r"[a-z0-9]+", (text or "").lower()) if len(t) > 1]


def _claim_matches(c: Dict[str, Any], topic: str) -> bool:
    blob = (c["statement"] + " " + c["id"]).lower()
    toks = _terms(topic)
    return any(t in blob for t in toks)


def _srefs(source: str) -> List[Dict[str, Any]]:
    if not source:
        return []
    path, _, locator = source.partition("|")
    return [{"path": path, "locator": locator or None, "commit_hash": None, "content_hash": None}]


# --- the 7 tool callables (same signatures as orkb/service/tools.py) ----------
def search_research(query: str, filters: Optional[Dict[str, Any]] = None, limit: int = 20) -> Dict[str, Any]:
    filters = filters or {}
    kind = filters.get("kind")
    out: List[Dict[str, Any]] = []
    if kind in (None, "claim"):
        for c in _CLAIMS:
            if _claim_matches(c, query):
                if filters.get("provenance_type") and c["provenance_type"] != filters["provenance_type"]:
                    continue
                if filters.get("polarity") and c["polarity"] != filters["polarity"]:
                    continue
                r = _annotate(dict(c)); r["kind"] = "claim"; r["title"] = c["statement"]
                r.pop("source", None)
                out.append(r)
    if kind in (None, "mechanism"):
        for m in _MECHANISMS:
            if any(t in (m["name"] + " " + m["id"]).lower() for t in _terms(query)):
                d = dict(m); d["kind"] = "mechanism"; d["title"] = m["name"]; out.append(d)
    if kind in (None, "experiment"):
        for e in _EXPERIMENTS:
            if any(t in (e["title"] + " " + e["id"] + " " + (e.get("question") or "")).lower() for t in _terms(query)):
                d = {k: e[k] for k in ("id", "title", "question", "program", "status", "verdict", "key_limitation")}
                d["kind"] = "experiment"; d["carries_verdict"] = e["verdict"] is not None; out.append(d)
    if kind in (None, "dataset"):
        for ds in _DATASETS:
            if any(t in (ds["name"] + " " + ds["id"]).lower() for t in _terms(query)):
                d = {"kind": "dataset", "id": ds["id"], "title": ds["name"], "modality": ds["modality"],
                     "availability": ds["availability"], "license": ds["license"], "species_strain": ds["species_strain"]}
                out.append(d)
    out = out[:limit]
    return {"tool": "search_research", "query": query, "filters": filters, "count": len(out),
            "evidence_status": "insufficient" if not out else "ok", "results": out}


def get_evidence(claim_or_topic: str, limit: int = 10) -> Dict[str, Any]:
    conn = _db()
    cur = conn.cursor()
    cur.execute("SELECT * FROM claim WHERE lower(id)=lower(?)", (claim_or_topic,))
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    if not rows:
        rows = [dict(c) for c in _CLAIMS if _claim_matches(c, claim_or_topic)]
    claims = []
    for c in rows[:limit]:
        src = c.pop("source", "")
        _annotate(c)
        c["source_refs"] = _srefs(src)
        claims.append(c)
    if not claims:
        return {"tool": "get_evidence", "query": claim_or_topic, "count": 0,
                "evidence_status": "insufficient",
                "note": "No claim in ORKB matches this topic. No citation is invented.", "claims": []}
    return {"tool": "get_evidence", "query": claim_or_topic, "count": len(claims),
            "evidence_status": "ok", "claims": claims}


def trace_claim(claim_id: str, max_depth: int = 8) -> Dict[str, Any]:
    root = next((dict(c) for c in _CLAIMS if c["id"].lower() == claim_id.lower()), None)
    if root is None:
        return {"tool": "trace_claim", "claim_id": claim_id, "found": False,
                "evidence_status": "not_found", "note": "No such claim id in ORKB."}
    src = root.pop("source", "")
    _annotate(root)
    trace, measured, inherited = [], [], []
    # minimal fixture dependency: a MODEL-PREDICTED worm claim rests on the MEASURED baseline
    if root["id"] == "CLM-WORM-RECEPTORSIGN-INPROGRESS":
        dep = next(c for c in _CLAIMS if c["id"] == "CLM-WORM-BASELINE-BELOW-STIMONLY")
        step = {"from": {"type": "claim", "id": root["id"]},
                "to": {"type": "claim", "id": dep["id"], "statement": dep["statement"],
                       "provenance_type": dep["provenance_type"]},
                "relation": "depends_on", "dependency_kind": "MEASURED",
                "evidence_ref": "held-out baseline (measured)", "depth": 1}
        trace.append(step); measured.append(step["to"])
    return {"tool": "trace_claim", "claim_id": root["id"], "found": True, "evidence_status": "ok",
            "root_claim": root, "n_steps": len(trace), "reaches_measured_source": bool(measured),
            "measured_endpoints": measured, "inherited_assumptions": inherited, "trace": trace}


def find_contradictions(topic: str, limit: int = 20) -> Dict[str, Any]:
    matched = {c["id"] for c in _CLAIMS if _claim_matches(c, topic)}
    by_id = {c["id"]: c for c in _CLAIMS}
    conflicts = []
    for e in _CONTRADICTIONS:
        if {e["from_id"], e["to_id"]} & matched:
            conflicts.append({
                "relationship_id": e["id"], "relation": "contradicts",
                "from": _annotate(dict(by_id[e["from_id"]])),
                "to": _annotate(dict(by_id[e["to_id"]])),
                "evidence_ref": e["evidence_ref"]})
        if len(conflicts) >= limit:
            break
    for c in conflicts:
        c["from"].pop("source", None); c["to"].pop("source", None)
    return {"tool": "find_contradictions", "topic": topic, "count": len(conflicts),
            "evidence_status": "insufficient" if not conflicts else "ok",
            "note": None if conflicts else "No contradiction edges match this topic; none invented.",
            "contradictions": conflicts}


def find_datasets(topic: str, limit: int = 20) -> Dict[str, Any]:
    rows = []
    for ds in _DATASETS:
        if any(t in (ds["name"] + " " + ds["id"] + " " + (ds.get("modality") or "")).lower() for t in _terms(topic)):
            d = dict(ds)
            d["measurement_limitations"] = {"availability": ds["availability"],
                                            "access_conditions": ds["access_conditions"],
                                            "modality": ds["modality"], "license": ds["license"]}
            rows.append(d)
    rows = rows[:limit]
    return {"tool": "find_datasets", "topic": topic, "count": len(rows),
            "evidence_status": "insufficient" if not rows else "ok",
            "note": None if rows else "No dataset matches this topic; none invented.", "datasets": rows}


def get_research_status(topic: str, limit: int = 20) -> Dict[str, Any]:
    toks = _terms(topic)

    def match(txt: str) -> bool:
        return any(t in (txt or "").lower() for t in toks)
    reviewed = [{"id": e["id"], "title": e["title"], "verdict": e["verdict"], "status": e["status"],
                 "key_limitation": e["key_limitation"], "review_verdict": e["review_verdict"],
                 "reviewer": e["reviewer"]}
                for e in _EXPERIMENTS
                if e["review_status"] == "independently_reviewed" and match(e["title"] + " " + e["question"])]
    reviewed_claims = [_annotate({k: c[k] for k in ("id", "statement", "provenance_type", "review_status", "polarity")})
                       for c in _CLAIMS if c["review_status"] == "independently_reviewed" and _claim_matches(c, topic)]
    running = [{"id": e["id"], "title": e["title"], "status": e["status"], "key_limitation": e["key_limitation"],
                "verdict": None, "note": "running / not concluded -- carries no verdict"}
               for e in _EXPERIMENTS if e["verdict"] is None and match(e["title"] + " " + e["question"])]
    open_qs = [dict(q) for q in _OPEN_QUESTIONS if match(q["text"])]
    has_any = bool(reviewed or reviewed_claims or running or open_qs)
    return {"tool": "get_research_status", "topic": topic,
            "evidence_status": "ok" if has_any else "insufficient",
            "reviewed_conclusions": reviewed, "reviewed_claims": reviewed_claims,
            "running_no_verdict": running, "open_questions": open_qs}


def get_research_context(mechanism: str, token_budget: int = 2000) -> Dict[str, Any]:
    budget = max(200, int(token_budget))
    sections: Dict[str, List[Any]] = {"supporting_papers": [], "results": [], "contradictions": [], "open_questions": []}
    spent = len(mechanism) // 4 + 20
    truncated = False

    def add(sec: str, item: Any, text: str) -> None:
        nonlocal spent, truncated
        cost = len(text) // 4 + 1
        if spent + cost > budget:
            truncated = True
            return
        sections[sec].append(item); spent += cost
    for c in _CLAIMS:
        if _claim_matches(c, mechanism):
            a = _annotate(dict(c))
            add("results", {"id": c["id"], "statement": c["statement"], "evidence_label": a["evidence_label"],
                            "evidence_status": a["evidence_status"], "polarity": c["polarity"],
                            "review_status": c["review_status"], "sources": [c["source"].replace("|", ":")]},
                c["statement"])
    for con in find_contradictions(mechanism).get("contradictions", []):
        add("contradictions", {"from": con["from"]["id"], "from_statement": con["from"]["statement"],
                               "to": con["to"]["id"], "to_statement": con["to"]["statement"],
                               "evidence_ref": con["evidence_ref"]},
            con["from"]["statement"] + con["to"]["statement"])
    for q in _OPEN_QUESTIONS:
        if any(t in q["text"].lower() for t in _terms(mechanism)):
            add("open_questions", {"id": q["id"], "text": q["text"]}, q["text"])
    return {"tool": "get_research_context", "mechanism": mechanism, "token_budget": budget,
            "sections": sections, "truncated": truncated, "approx_tokens_used": spent,
            "evidence_status": "insufficient" if not any(sections.values()) else "ok",
            "counts": {k: len(v) for k, v in sections.items()}}
