#!/usr/bin/env python3
"""ORKB harness integration — POST-REVIEW result ingest hook.

``ingest_reviewed_result(experiment)`` is the hook the harness calls AFTER an
OBRI experiment PASSES independent review, to fold its reviewed claims/results
back into ORKB so the next ``prior_art_check`` sees them.

It does NOT reimplement ingestion. It reuses the proven primary-source ingester
``orkb/ingest_shiu2024.py`` VERBATIM (the same module Shiu/Randi/Creamer ran
through): content-hash-gated UPSERT, NOT-EXISTS-guarded source_refs/relationships,
full honesty-invariant order (source_ref before claim). That gives idempotency
and non-destructiveness for free. This module only adds the **review gate** in
front of it.

Evidence discipline (binding — the gate refuses, writing NOTHING, unless all hold):
  * The payload describes an EXPERIMENT result (>=1 experiment).
  * At least one **independently_reviewed** review is present — the hook is
    post-review ONLY (read-only until review passes).
  * No experiment carries a verdict without an independently_reviewed review
    (running experiments carry NO verdict — never promote a preliminary result).
  * Every claim marked ``independently_reviewed`` maps to a reviewed experiment
    in the payload (also DB-enforced by the honesty invariant).
  * Every claim carries a ``provenance_type`` and >=1 source (provenance read
    from the source; every claim traces to an artifact).
  * Nothing is promoted beyond its stated evidence status — provenance_type /
    review_status / maturity / polarity are written exactly as given, and the
    content-hash UPSERT never duplicates or destroys an existing row.

``experiment`` may be a dict (the primary-source extraction schema) or a path to
such a JSON file. ``dry_run=True`` validates + reports the plan and writes nothing.
"""
from __future__ import annotations

import contextlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Union

_HERE = Path(__file__).resolve().parent
# The proven ingester + its helpers live in orkb/ (one dir up in-repo, or beside
# these files when synced onto .20). Make both importable without reimplementing.
for _cand in (_HERE.parent, _HERE):
    if _cand.is_dir() and str(_cand) not in sys.path:
        sys.path.insert(0, str(_cand))

_REVIEWED = "independently_reviewed"


def _load(experiment: Union[str, Path, Dict[str, Any]]) -> Dict[str, Any]:
    if isinstance(experiment, (str, Path)) and os.path.exists(str(experiment)):
        with open(experiment) as f:
            return json.load(f)
    if isinstance(experiment, dict):
        return experiment
    raise ValueError("experiment must be a dict or a path to a primary-source JSON file")


def review_gate(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Pure, side-effect-free validation. Returns {ok, errors, warnings, ...}."""
    errors: List[str] = []
    warnings: List[str] = []
    exps = payload.get("experiments") or []
    reviews = payload.get("reviews") or []
    claims = payload.get("claims") or []

    reviewed_exp_ids = {
        r.get("experiment_id") for r in reviews
        if (r.get("review_status", _REVIEWED) == _REVIEWED) and r.get("experiment_id")
    }

    if not exps:
        errors.append("no experiment in payload; this hook ingests post-review EXPERIMENT results "
                      "(use the primary-source ingesters for pure literature).")
    if not any(r.get("review_status", _REVIEWED) == _REVIEWED for r in reviews):
        errors.append("no independently_reviewed review present; the ingest hook is POST-REVIEW only "
                      "(read-only until an independent review passes).")

    for e in exps:
        v = e.get("verdict")
        if v not in (None, "", "null") and e.get("id") not in reviewed_exp_ids:
            errors.append(f"experiment {e.get('id')} carries verdict '{v}' with no independently_reviewed "
                          f"review — that would promote a preliminary result. Refused.")

    for c in claims:
        cid = c.get("id")
        if c.get("review_status") == _REVIEWED and c.get("experiment_id") not in reviewed_exp_ids:
            errors.append(f"claim {cid} marked independently_reviewed but its experiment has no review "
                          f"in the payload (the DB honesty invariant would also reject this).")
        if not c.get("provenance_type"):
            errors.append(f"claim {cid} has no provenance_type (evidence status must be read from source).")
        if not c.get("sources"):
            errors.append(f"claim {cid} has no source_ref (every claim must trace to an artifact).")
        if c.get("maturity") == "reviewed" and c.get("experiment_id") not in reviewed_exp_ids \
                and c.get("review_status") != _REVIEWED:
            warnings.append(f"claim {cid} maturity='reviewed' but not tied to a reviewed experiment; "
                            f"left at its stated review_status (not promoted).")

    return {
        "ok": not errors,
        "errors": errors,
        "warnings": warnings,
        "n_experiments": len(exps),
        "n_reviews": len(reviews),
        "n_claims": len(claims),
        "reviewed_experiment_ids": sorted(x for x in reviewed_exp_ids if x),
    }


def ingest_reviewed_result(experiment: Union[str, Path, Dict[str, Any]],
                           dsn: str | None = None,
                           dry_run: bool = False) -> Dict[str, Any]:
    """Gate + (if it passes and not dry_run) ingest via the proven ingester.

    Returns a structured report. Writes NOTHING unless the gate passes and
    ``dry_run`` is False.
    """
    payload = _load(experiment)
    gate = review_gate(payload)
    base = {
        "tool": "ingest_reviewed_result",
        "gate": gate,
        "ingester": "orkb/ingest_shiu2024.py (reused verbatim: content-hash UPSERT, idempotent)",
    }

    if not gate["ok"]:
        return {**base, "status": "refused", "wrote": False,
                "note": "Review gate failed — NOTHING written. The hook stays read-only until an "
                        "independent review passes."}

    if dry_run:
        return {**base, "status": "validated_dry_run", "wrote": False,
                "note": "Gate passed; dry_run=True so nothing was written. Re-run with dry_run=False "
                        "(as role 'orkb') on .20 to ingest."}

    # Reuse the proven primary-source ingester VERBATIM by pointing its main() at
    # a temp file holding this validated payload (exactly the ingest_randi2023.py
    # pattern). No queries are reimplemented here.
    if dsn:
        os.environ["ORKB_DSN"] = dsn
    import ingest_shiu2024 as prov  # imported after sys.path + env are set

    tf = tempfile.NamedTemporaryFile("w", suffix=".json", delete=False)
    try:
        json.dump(payload, tf)
        tf.flush()
        tf.close()
        prov.SRC = Path(tf.name)
        if dsn:
            prov.DSN = dsn
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            prov.main()
        report = buf.getvalue().strip()
    finally:
        with contextlib.suppress(OSError):
            os.unlink(tf.name)

    return {**base, "status": "ingested", "wrote": True, "ingest_report": report,
            "note": "Reviewed result ingested through the proven content-hash UPSERT: idempotent "
                    "(re-run is a no-op), non-destructive, no duplicate rows."}


# ---------------------------------------------------------------------------
# CLI. By default DRY-RUN (no write). Pass --write to actually ingest (role orkb).
#   python ingest_reviewed.py <payload.json> [--write] [--dsn "host=... user=orkb"]
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    args = sys.argv[1:]
    write = "--write" in args
    args = [a for a in args if a != "--write"]
    dsn = None
    if "--dsn" in args:
        i = args.index("--dsn")
        dsn = args[i + 1]
        del args[i:i + 2]
    if not args:
        print("usage: ingest_reviewed.py <payload.json> [--write] [--dsn DSN]")
        sys.exit(2)
    out = ingest_reviewed_result(args[0], dsn=dsn, dry_run=not write)
    print(json.dumps(out, indent=2, default=str))
