#!/usr/bin/env python3
"""ORKB harness integration — PRE-EXPERIMENT prior-art gate.

``prior_art_check(topic)`` is the **mandatory prior-art step** the autonomous
research harness calls BEFORE launching a consequential experiment. It returns a
single structured RESEARCH BRIEFING so the experiment-designer sees — with
citations, evidence_status and review_status — what OBRI already knows:

  * prior OBRI experiments on the topic (with their verdicts / limitations),
  * **KNOWN NEGATIVE FINDINGS** (surfaced first-class and prominently — the whole
    point is that a designer does not re-run a settled negative),
  * relevant prior-art publications (Shiu / Randi / Creamer / … once ingested),
  * available datasets + their measurement limitations / access walls,
  * contradictions (both sides preserved),
  * open questions,
  * the key evidence claims with their exact source_refs, and a dependency trace
    of the top claim back to its MEASURED primary source vs an INHERITED ASSUMPTION.

Design rules (binding):
  * **READ-ONLY.** This module never writes. It reuses the six proven read-only
    ORKB tools + the context package in ``orkb/service/tools.py`` (which connect
    ONLY as the ``orkb_ro`` role). It does NOT reimplement any query or open its
    own DB connection.
  * **Nothing invented / nothing promoted.** Evidence status, review status and
    the MODEL-PREDICTED-vs-MEASURED line come straight from the tools. When a
    section is empty the briefing says ``insufficient`` — no fabricated citation.

Import of the tool layer is resolved via ``ORKB_TOOLS_MODULE`` (default ``tools``)
with the service dir added to ``sys.path``; works both in-repo and when the
service + harness files are synced side-by-side onto .20.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, List

_HERE = Path(__file__).resolve().parent
# Make the proven read-only tool layer importable without reimplementing anything.
for _cand in (_HERE.parent / "service", _HERE, Path.cwd()):
    if _cand.is_dir() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

_TOOLS_MODULE = os.environ.get("ORKB_TOOLS_MODULE", "tools")
tools = __import__(_TOOLS_MODULE)  # the six read-only tools + get_research_context


def _neg(v: Any) -> bool:
    return (str(v or "")).strip().lower() == "negative"


def _dedup(seq: List[Dict[str, Any]], key: str = "id") -> List[Dict[str, Any]]:
    seen, out = set(), []
    for r in seq:
        k = r.get(key)
        if k is None:
            out.append(r)
            continue
        if k in seen:
            continue
        seen.add(k)
        out.append(r)
    return out


import re as _re

_STOP = {"to", "the", "a", "an", "of", "in", "on", "for", "and", "or", "with", "vs",
         "from", "by", "as", "at", "is", "are", "be", "its", "this", "that"}


def _variants(topic: str, max_variants: int = 16) -> List[str]:
    """Full phrase (precision) + salient bigrams + unigrams (recall).

    The AND-based tools (websearch_to_tsquery) miss a long natural-language topic,
    so the briefing queries them across these variants and merges the results.
    Only [a-z0-9] tokens survive, so nothing here can become SQL/tsquery syntax.
    """
    toks = [t for t in _re.findall(r"[a-z0-9]+", (topic or "").lower())
            if len(t) >= 3 and t not in _STOP]
    out: List[str] = [topic]
    for i in range(len(toks) - 1):
        out.append(f"{toks[i]} {toks[i + 1]}")      # adjacent bigrams
    out.extend(toks)                                 # unigrams
    seen, uniq = set(), []
    for v in out:
        if v and v not in seen:
            seen.add(v)
            uniq.append(v)
    return uniq[:max_variants]


def _agg(tool_fn, variants: List[str], result_key: str, id_key: str,
         cap: int, **kwargs) -> List[Dict[str, Any]]:
    """Run a read-only tool across the query variants and merge+dedup its results."""
    merged: List[Dict[str, Any]] = []
    for v in variants:
        res = tool_fn(v, **kwargs)
        merged.extend(res.get(result_key, []) or [])
    return _dedup(merged, id_key)[:cap]


def prior_art_check(topic: str, token_budget: int = 1800,
                    per_tool_limit: int = 20) -> Dict[str, Any]:
    """Aggregate the read-only ORKB tools into one pre-experiment research briefing.

    Returns a machine-readable dict whose ``human_summary`` is a short briefing a
    supervisor can paste into an experiment proposal. Never writes; never invents.
    """
    t = tools
    variants = _variants(topic)

    # AND-based retrieval tools miss a long phrase, so aggregate across variants
    # (reusing the tools; no query is reimplemented). OR-recall tools
    # (find_contradictions / get_research_context) are called once on the phrase.
    results = _agg(t.search_research, variants, "results", "id", per_tool_limit * 3,
                   limit=per_tool_limit)
    ev_claims_all = _agg(t.get_evidence, variants, "claims", "id", 15, limit=10)

    reviewed_conclusions = _dedup(
        [x for v in variants for x in (t.get_research_status(v, limit=per_tool_limit)
                                       .get("reviewed_conclusions", []) or [])], "id")
    # one combined status pass for the running / open-question sections
    status_runs, status_openq = [], []
    for v in variants:
        s = t.get_research_status(v, limit=per_tool_limit)
        status_runs.extend(s.get("running_no_verdict", []) or [])
        status_openq.extend(s.get("open_questions", []) or [])
    status = {
        "reviewed_conclusions": reviewed_conclusions,
        "running_no_verdict": _dedup(status_runs, "id"),
        "open_questions": _dedup(status_openq, "id"),
    }

    contradictions = t.find_contradictions(topic, limit=per_tool_limit)
    datasets = {"datasets": _agg(t.find_datasets, variants, "datasets", "id",
                                 per_tool_limit, limit=per_tool_limit)}
    context = t.get_research_context(topic, token_budget)

    evidence = {"claims": ev_claims_all}
    prior_experiments = [r for r in results if r.get("kind") == "experiment"]
    prior_art_pubs = [r for r in results if r.get("kind") == "publication"]
    mechanisms = [r for r in results if r.get("kind") == "mechanism"]

    # --- KNOWN NEGATIVES (first-class, aggregated from every angle) -----------
    known_negatives: List[Dict[str, Any]] = []
    for e in prior_experiments:
        if _neg(e.get("verdict")):
            known_negatives.append({
                "source": "experiment", "id": e.get("id"), "title": e.get("title"),
                "verdict": "negative", "review_status": None,
                "key_limitation": e.get("key_limitation"),
            })
    for rc in status.get("reviewed_conclusions", []) or []:
        if _neg(rc.get("verdict")):
            known_negatives.append({
                "source": "reviewed_experiment", "id": rc.get("id"), "title": rc.get("title"),
                "verdict": "negative", "review_status": "independently_reviewed",
                "review_verdict": rc.get("review_verdict"),
                "key_limitation": rc.get("key_limitation"),
            })
    for c in (evidence.get("claims", []) or []):
        if _neg(c.get("polarity")):
            known_negatives.append({
                "source": "claim", "id": c.get("id"), "statement": c.get("statement"),
                "verdict": "negative", "review_status": c.get("review_status"),
                "evidence_label": c.get("evidence_label"),
                "source_refs": [s.get("path") for s in (c.get("source_refs") or [])],
            })
    known_negatives = _dedup(known_negatives)

    # --- dependency trace of the single most-relevant claim -------------------
    key_claim_trace = None
    ev_claims = evidence.get("claims", []) or []
    if ev_claims:
        key_claim_trace = t.trace_claim(ev_claims[0]["id"])

    sections = {
        "prior_experiments": prior_experiments,
        "known_negatives": known_negatives,
        "reviewed_conclusions": status.get("reviewed_conclusions", []),
        "running_no_verdict": status.get("running_no_verdict", []),
        "prior_art_publications": prior_art_pubs,
        "mechanisms": mechanisms,
        "key_evidence_claims": ev_claims,
        "key_claim_dependency_trace": key_claim_trace,
        "datasets_and_limitations": datasets.get("datasets", []),
        "contradictions": contradictions.get("contradictions", []),
        "open_questions": status.get("open_questions", []),
        "context_package": context,
    }

    # citation inventory (distinct source artifacts this briefing rests on)
    cites = set()
    for c in ev_claims:
        for s in (c.get("source_refs") or []):
            if s.get("path"):
                cites.add(s["path"])
    for p in prior_art_pubs:
        if p.get("doi"):
            cites.add(p["doi"])
        elif p.get("id"):
            cites.add(p["id"])

    any_content = any([
        prior_experiments, known_negatives, status.get("reviewed_conclusions"),
        prior_art_pubs, datasets.get("datasets"), contradictions.get("contradictions"),
        status.get("open_questions"), ev_claims,
    ])

    briefing = {
        "tool": "prior_art_check",
        "topic": topic,
        "evidence_status": "ok" if any_content else "insufficient",
        "must_account_for_known_negatives": bool(known_negatives),
        "counts": {
            "prior_experiments": len(prior_experiments),
            "known_negatives": len(known_negatives),
            "reviewed_conclusions": len(status.get("reviewed_conclusions", []) or []),
            "running_no_verdict": len(status.get("running_no_verdict", []) or []),
            "prior_art_publications": len(prior_art_pubs),
            "datasets": len(datasets.get("datasets", []) or []),
            "contradictions": len(contradictions.get("contradictions", []) or []),
            "open_questions": len(status.get("open_questions", []) or []),
            "key_evidence_claims": len(ev_claims),
            "distinct_citations": len(cites),
        },
        "citations": sorted(cites),
        "sections": sections,
    }
    briefing["human_summary"] = _summarize(briefing)
    return briefing


def _summarize(b: Dict[str, Any]) -> str:
    c = b["counts"]
    topic = b["topic"]
    lines = [f"PRIOR-ART BRIEFING — \"{topic}\"  [evidence_status={b['evidence_status']}]"]
    if b["evidence_status"] == "insufficient":
        lines.append("  ORKB has no indexed evidence on this topic. No citation is invented. "
                     "Proceed as genuinely novel (and ingest results after review).")
        return "\n".join(lines)
    lines.append(
        f"  Prior OBRI experiments: {c['prior_experiments']} "
        f"(reviewed conclusions: {c['reviewed_conclusions']}, "
        f"running/no-verdict: {c['running_no_verdict']}). "
        f"Prior-art pubs: {c['prior_art_publications']}. "
        f"Datasets: {c['datasets']}. Contradictions: {c['contradictions']}. "
        f"Open questions: {c['open_questions']}. Citations: {c['distinct_citations']}.")
    if b["must_account_for_known_negatives"]:
        lines.append(f"  ** {c['known_negatives']} KNOWN NEGATIVE FINDING(S) — a consequential "
                     f"experiment here MUST account for these before proceeding: **")
        for n in b["sections"]["known_negatives"][:6]:
            who = n.get("id")
            rs = n.get("review_status") or "unreviewed"
            txt = n.get("title") or n.get("statement") or ""
            lines.append(f"     - [{who}] ({rs}) {str(txt)[:160]}")
    else:
        lines.append("  No known negative finding indexed for this topic.")
    if b["sections"]["datasets_and_limitations"]:
        lines.append("  Datasets + measurement walls:")
        for d in b["sections"]["datasets_and_limitations"][:5]:
            lim = d.get("measurement_limitations", {})
            lines.append(f"     - {d.get('id')}: avail={lim.get('availability')}, "
                         f"modality={lim.get('modality')}, access={lim.get('access_conditions')}")
    if b["sections"]["open_questions"]:
        lines.append("  Open questions:")
        for q in b["sections"]["open_questions"][:4]:
            lines.append(f"     - [{q.get('id')}] {str(q.get('text'))[:150]}")
    kt = b["sections"]["key_claim_dependency_trace"]
    if kt and kt.get("found"):
        reaches = kt.get("reaches_measured_source")
        lines.append(f"  Top-claim dependency trace: reaches_measured_source={reaches}; "
                     f"inherited_assumptions={len(kt.get('inherited_assumptions', []))}.")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# CLI — read-only. `python prior_art.py "<topic>"`  (add --json for full dict)
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import json

    argv = [a for a in sys.argv[1:] if a != "--json"]
    want_json = "--json" in sys.argv
    topic = argv[0] if argv else "gap junction contribution to held-out worm neural prediction"
    out = prior_art_check(topic)
    if want_json:
        print(json.dumps(out, indent=2, default=str))
    else:
        print(out["human_summary"])
