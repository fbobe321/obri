#!/usr/bin/env python3
"""ORKB harness — concise, source-grounded RESEARCH BRIEFING for agents.

``research_briefing(topic)`` gives an agent a SHORT, citation-grounded answer to
"what does OBRI already know about X?" — the fast front-door an experiment
designer or supervisor calls before spending compute. It builds directly on the
read-only ``prior_art_check`` (which aggregates the six proven ``orkb_ro`` tools)
and adds three things the raw prior-art dump does not:

  1. a BOTTOM-LINE verdict line (settled-negative / contested / open / novel),
  2. a provenance-accurate dependency note on the single most-relevant claim
     (via ``dependency_graph.walk_dependencies`` — labels nodes by their OWN
     provenance_type, so an INFERRED hop is never reported as a measurement),
  3. a strict honesty contract: EVERY non-empty finding carries a citation, and
     an off-corpus topic returns ``evidence_status="insufficient"`` with the
     explicit words "insufficient evidence" and NO invented citation.

The output is deliberately small (a handful of lines + a machine-readable dict);
a token budget caps the embedded context package. READ-ONLY; writes nothing;
promotes nothing beyond its stated evidence status.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

_HERE = Path(__file__).resolve().parent
for _cand in (_HERE, _HERE.parent / "service", Path.cwd()):
    if _cand.is_dir() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

import prior_art  # read-only aggregator over the six tools
import dependency_graph  # provenance-accurate traversal


def _verdict(sections: Dict[str, Any]) -> str:
    """One-line bottom line, derived ONLY from indexed evidence."""
    neg = sections.get("known_negatives") or []
    contra = sections.get("contradictions") or []
    reviewed_neg = [n for n in neg if (n.get("review_status") == "independently_reviewed")]
    if reviewed_neg:
        return ("SETTLED NEGATIVE on this topic — an independently reviewed negative "
                "finding exists. Re-running the same test is a DUPLICATE; a new "
                "experiment must change the measurement/claim to add value.")
    if neg and contra:
        return ("CONTESTED — negative findings AND unresolved contradictions are "
                "indexed. Account for both sides before proceeding.")
    if neg:
        return ("NEGATIVE EVIDENCE present (not yet independently reviewed). Account "
                "for it; do not assume a positive result.")
    if contra:
        return "CONTESTED — contradictory claims are indexed; both sides preserved."
    return "OPEN — evidence indexed but no settled negative/contradiction found."


def research_briefing(topic: str, token_budget: int = 1200,
                      max_findings: int = 5) -> Dict[str, Any]:
    """Return a concise, source-cited briefing dict for ``topic`` (read-only)."""
    pa = prior_art.prior_art_check(topic, token_budget=token_budget)
    sections = pa["sections"]
    status = pa["evidence_status"]

    if status == "insufficient":
        return {
            "tool": "research_briefing",
            "topic": topic,
            "evidence_status": "insufficient",
            "bottom_line": "insufficient evidence",
            "briefing": (f'ORKB has insufficient evidence on "{topic}". No citation is '
                         f"invented. Treat as genuinely novel; ingest results only after "
                         f"independent review."),
            "citations": [],
            "findings": [],
            "known_negatives": [],
            "contradictions": [],
            "dependency_note": None,
        }

    # Top evidence findings — each MUST carry a citation (drop any that cannot).
    findings: List[Dict[str, Any]] = []
    for c in (sections.get("key_evidence_claims") or []):
        refs = [s.get("path") for s in (c.get("source_refs") or []) if s.get("path")]
        if not refs:
            continue  # honesty: a finding with no source is not surfaced as evidence
        findings.append({
            "id": c.get("id"),
            "statement": (c.get("statement") or "")[:240],
            "evidence_label": c.get("evidence_label"),
            "polarity": c.get("polarity"),
            "review_status": c.get("review_status"),
            "citations": refs[:3],
        })
        if len(findings) >= max_findings:
            break

    known_neg = [{
        "id": n.get("id"),
        "text": (n.get("title") or n.get("statement") or "")[:200],
        "review_status": n.get("review_status") or "unreviewed",
        "citations": n.get("source_refs") or [],
    } for n in (sections.get("known_negatives") or [])[:max_findings]]

    contradictions = [{
        "from": con["from"].get("id"), "to": con["to"].get("id"),
        "note": (con.get("evidence_ref") or "")[:160],
    } for con in (sections.get("contradictions") or [])[:max_findings]]

    # Provenance-accurate dependency note on the single most relevant claim.
    dep_note = None
    top_claims = sections.get("key_evidence_claims") or []
    if top_claims:
        try:
            wd = dependency_graph.walk_dependencies(top_claims[0]["id"])
            if wd.get("found"):
                dep_note = {
                    "root": wd["claim_id"],
                    "provenance_floor": wd.get("provenance_floor"),
                    "rests_on_inferred_step": wd.get("rests_on_inferred_step"),
                    "measured_primary_sources": [n["id"] for n in wd.get("measured_primary_sources", [])][:6],
                    "inferred_steps": [n["id"] for n in wd.get("inferred_steps", [])],
                    "summary": wd.get("honest_summary"),
                }
        except Exception:  # noqa: BLE001 — a trace failure must not break the briefing
            dep_note = None

    bottom = _verdict({"known_negatives": sections.get("known_negatives"),
                       "contradictions": sections.get("contradictions")})

    return {
        "tool": "research_briefing",
        "topic": topic,
        "evidence_status": "ok",
        "bottom_line": bottom,
        "counts": pa["counts"],
        "citations": pa["citations"],
        "findings": findings,
        "known_negatives": known_neg,
        "contradictions": contradictions,
        "dependency_note": dep_note,
        "briefing": _render(topic, bottom, findings, known_neg, contradictions, dep_note, pa["citations"]),
    }


def _render(topic, bottom, findings, known_neg, contradictions, dep_note, citations) -> str:
    L = [f'RESEARCH BRIEFING — "{topic}"', f"  BOTTOM LINE: {bottom}"]
    if known_neg:
        L.append("  KNOWN NEGATIVES (do not re-derive):")
        for n in known_neg:
            cite = (n["citations"][0] if n["citations"] else "no-cite")
            L.append(f"    - [{n['id']}] ({n['review_status']}) {n['text']}  <{cite}>")
    if contradictions:
        L.append("  CONTRADICTIONS (both sides kept):")
        for c in contradictions:
            L.append(f"    - {c['from']} <-> {c['to']}: {c['note']}")
    if findings:
        L.append("  KEY EVIDENCE (cited):")
        for f in findings:
            L.append(f"    - [{f['id']}] {f['evidence_label']}: {f['statement']}  <{f['citations'][0]}>")
    if dep_note:
        L.append(f"  PROVENANCE: {dep_note['summary']}")
    L.append(f"  {len(citations)} distinct source artifact(s) underpin this briefing.")
    return "\n".join(L)


if __name__ == "__main__":
    import json
    argv = [a for a in sys.argv[1:] if a != "--json"]
    want_json = "--json" in sys.argv
    topic = argv[0] if argv else "does receptor sign improve held-out C. elegans prediction"
    out = research_briefing(topic)
    print(json.dumps(out, indent=2, default=str) if want_json else out["briefing"])
