#!/usr/bin/env python3
"""ORKB harness — provenance-accurate scientific dependency-graph traversal.

WHY THIS EXISTS (a real retrieval weakness found in the 2026-11-25 eval):
``tools.trace_claim`` classifies every dependency step MEASURED-vs-INHERITED by
substring-matching the *free-text* ``evidence_ref`` prose of the edge. That prose
routinely contains the word "measured" for narrative reasons, so an INFERRED
claim gets mislabelled a MEASURED endpoint. Concretely, on the receptor-sign
chain ``trace_claim`` reports:

    CLM-CENGEN-RECEPTORSIGN-INFERRED            -> dependency_kind=MEASURED  (WRONG)
    reaches_measured_source=True, inherited_assumptions=[]   (MISLEADING)

even though ``CLM-CENGEN-RECEPTORSIGN-INFERRED`` has ``provenance_type=INFERRED``
and the whole scientific point is that the edge sign is an *inherited inference*
(CeNGEN expression [MEASURED] x Fenyves rule [LITERATURE] -> sign [INFERRED]).

``walk_dependencies(claim_id)`` fixes this by labelling every node by the node's
OWN ``provenance_type`` (read from the ``claim`` row, or 'MEASURED' for a primary
``publication``), never by edge prose. It then reports, honestly:

  * ``measured_primary_sources``  — nodes whose provenance is MEASURED or a
    primary publication (the real empirical floor of the chain),
  * ``inferred_steps``           — nodes with provenance INFERRED / LITERATURE-
    INTERPRETED (an assumption/derivation the claim INHERITS, not a measurement),
  * ``model_predicted_steps``    — unreviewed OBRI predictions in the chain,
  * ``rests_on_inferred_step``   — True if ANY inferred hop sits between the root
    and its measured floor (i.e. the conclusion is NOT a pure measurement chain),
  * ``provenance_floor``         — the weakest provenance the chain rests on.

READ-ONLY. Reuses the proven ``orkb_ro`` tool layer connection; it issues only
SELECTs through the same ``tools._connect()`` the six tools use. Writes nothing.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path
from typing import Any, Dict, List, Optional

_HERE = Path(__file__).resolve().parent
for _cand in (_HERE.parent / "service", _HERE, Path.cwd()):
    if _cand.is_dir() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

_TOOLS_MODULE = os.environ.get("ORKB_TOOLS_MODULE", "tools")
tools = __import__(_TOOLS_MODULE)

# Provenance ranked weakest -> strongest for a "floor" computation.
_MEASURED = {"MEASURED"}
_INFERRED = {"INFERRED", "LITERATURE-INTERPRETED"}
_MODEL = {"MODEL-PREDICTED", "SPECULATIVE"}


def _node_provenance(conn, ntype: str, nid: str) -> Dict[str, Any]:
    """Resolve a node's REAL provenance from its own row (never from edge prose)."""
    with tools._cur(conn) as cur:
        if ntype == "claim":
            cur.execute(
                "SELECT id, statement, provenance_type, review_status, polarity "
                "FROM orkb.claim WHERE id=%s", (nid,))
            r = cur.fetchone()
            if r:
                pt = (r["provenance_type"] or "UNKNOWN").upper()
                return {"type": "claim", "id": nid, "statement": r["statement"],
                        "provenance_type": pt, "review_status": r["review_status"],
                        "polarity": r["polarity"],
                        "class": ("measured" if pt in _MEASURED else
                                  "inferred" if pt in _INFERRED else
                                  "model_predicted" if pt in _MODEL else "unknown")}
        elif ntype == "publication":
            cur.execute("SELECT id, title, doi, year FROM orkb.publication WHERE id=%s", (nid,))
            r = cur.fetchone()
            if r:
                return {"type": "publication", "id": nid, "statement": r["title"],
                        "doi": r["doi"], "provenance_type": "MEASURED",
                        "class": "measured"}
        elif ntype == "experiment":
            cur.execute("SELECT id, title, verdict FROM orkb.experiment WHERE id=%s", (nid,))
            r = cur.fetchone()
            if r:
                return {"type": "experiment", "id": nid, "statement": r["title"],
                        "verdict": r["verdict"], "provenance_type": "EXPERIMENT",
                        "class": "experiment"}
        elif ntype == "dataset":
            cur.execute("SELECT id, name, availability FROM orkb.dataset WHERE id=%s", (nid,))
            r = cur.fetchone()
            if r:
                return {"type": "dataset", "id": nid, "statement": r["name"],
                        "availability": r["availability"], "provenance_type": "MEASURED",
                        "class": "measured"}
    return {"type": ntype, "id": nid, "provenance_type": "UNKNOWN", "class": "unknown"}


def walk_dependencies(claim_id: str, max_depth: int = 12) -> Dict[str, Any]:
    """Provenance-accurate BFS over depends_on/supersedes edges from a claim."""
    conn = tools._connect()
    try:
        root = _node_provenance(conn, "claim", claim_id)
        if root.get("provenance_type") == "UNKNOWN" and root.get("type") == "claim" \
                and "statement" not in root:
            # claim_id not found as a claim
            with tools._cur(conn) as cur:
                cur.execute("SELECT 1 FROM orkb.claim WHERE lower(id)=lower(%s)", (claim_id,))
                if cur.fetchone() is None:
                    return {"tool": "walk_dependencies", "claim_id": claim_id,
                            "found": False, "evidence_status": "not_found",
                            "note": "No such claim id in ORKB."}

        steps: List[Dict[str, Any]] = []
        measured: List[Dict[str, Any]] = []
        inferred: List[Dict[str, Any]] = []
        model: List[Dict[str, Any]] = []
        visited = {("claim", root["id"])}
        frontier = [("claim", root["id"], 0)]
        with tools._cur(conn) as cur:
            while frontier:
                ftype, fid, depth = frontier.pop(0)
                if depth >= max_depth:
                    continue
                cur.execute(
                    """SELECT to_type, to_id, relation, evidence_ref
                         FROM orkb.claim_relationship
                        WHERE from_type=%s AND from_id=%s
                          AND relation IN ('depends_on','supersedes')
                          AND superseded_by IS NULL
                        ORDER BY id""",
                    (ftype, fid))
                edges = [dict(r) for r in cur.fetchall()]
                for e in edges:
                    node = _node_provenance(conn, e["to_type"], e["to_id"])
                    # A 'supersedes' edge is HISTORY (this claim REPLACES that one), not
                    # an evidential dependency: the superseded claim must NOT count toward
                    # the provenance floor, nor be descended into. Record it, flag it, move on.
                    is_history = (e["relation"] == "supersedes")
                    step = {
                        "from": {"type": ftype, "id": fid},
                        "to": {"type": node["type"], "id": node["id"],
                               "statement": node.get("statement")},
                        "relation": e["relation"],
                        # PROVENANCE comes from the node, NOT the edge prose:
                        "node_provenance": node.get("provenance_type"),
                        "node_class": ("superseded_history" if is_history else node.get("class")),
                        "edge_note": e["evidence_ref"],
                        "depth": depth + 1,
                    }
                    steps.append(step)
                    if is_history:
                        continue  # do not classify or traverse a superseded (replaced) claim
                    cls = node.get("class")
                    if cls == "measured":
                        measured.append(node)
                    elif cls == "inferred":
                        inferred.append(node)
                    elif cls == "model_predicted":
                        model.append(node)
                    key = (e["to_type"], e["to_id"])
                    if key not in visited:
                        visited.add(key)
                        frontier.append((e["to_type"], e["to_id"], depth + 1))
    finally:
        conn.close()

    # provenance floor = weakest link the conclusion rests on
    classes = {s["node_class"] for s in steps}
    if "model_predicted" in classes:
        floor = "MODEL-PREDICTED"
    elif "inferred" in classes:
        floor = "INFERRED"
    elif "measured" in classes:
        floor = "MEASURED"
    else:
        floor = root.get("provenance_type", "UNKNOWN")

    return {
        "tool": "walk_dependencies",
        "claim_id": root["id"],
        "found": True,
        "evidence_status": "ok",
        "root": root,
        "n_steps": len(steps),
        "reaches_measured_source": bool(measured),
        "rests_on_inferred_step": bool(inferred),
        "provenance_floor": floor,
        "measured_primary_sources": _uniq(measured),
        "inferred_steps": _uniq(inferred),
        "model_predicted_steps": _uniq(model),
        "trace": steps,
        "honest_summary": _summary(root, measured, inferred, model, floor),
    }


def _uniq(nodes: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    seen, out = set(), []
    for n in nodes:
        if n["id"] in seen:
            continue
        seen.add(n["id"])
        out.append(n)
    return out


def _summary(root, measured, inferred, model, floor) -> str:
    rid = root["id"]
    parts = [f"{rid} [{root.get('provenance_type')}] rests on provenance floor = {floor}."]
    if inferred:
        parts.append("INHERITED INFERENCE(S) in the chain (NOT measurements): "
                     + ", ".join(f"{n['id']}[{n['provenance_type']}]" for n in _uniq(inferred)) + ".")
    if measured:
        parts.append("Measured primary source(s): "
                     + ", ".join(n["id"] for n in _uniq(measured)[:6]) + ".")
    if model:
        parts.append("Unreviewed model-predicted step(s): "
                     + ", ".join(n["id"] for n in _uniq(model)) + ".")
    if inferred and measured:
        parts.append("=> The conclusion is NOT a pure measurement chain: it passes through an "
                     "inferred/literature step, so it is only as strong as that inference.")
    return " ".join(parts)


if __name__ == "__main__":
    import json
    cid = sys.argv[1] if len(sys.argv) > 1 else "CLM-WORM-RECEPTORSIGN-NOGO"
    want_json = "--json" in sys.argv
    out = walk_dependencies(cid)
    if want_json:
        print(json.dumps(out, indent=2, default=str))
    else:
        print(out.get("honest_summary") or out.get("note"))
