"""EXP-BV01 — clean INGESTION INTERFACE for the Stahl et al. 2022 compartment-graded
ACh-release plasticity target.

The SAME scoring pipeline (run_bv01.py) runs on either of two sources, chosen at runtime:

  1. REAL DATA (preferred, auto-ingested): ``projectv/living/stahl_loader.py`` — owned by the
     parallel data agent. If that module is importable AND exposes a recognised entry point,
     we use it and inherit whatever fidelity it declares (expected ``"raw"``). We do NOT edit
     it; we only import it. Recognised entry points, tried in order:
         - ``load_stahl_target()``  -> dict/object
         - ``stahl_target()``       -> dict/object
         - ``StahlTarget()``        -> object with ``.as_dict()`` or attribute access
         - module-level ``TARGET``  -> dict
  2. FALLBACK (summary): the encoded, explicitly summary-level target in
     ``stahl_summary_target.json`` (digitized gradient + valence pattern, provenance attached).

A loaded target is NORMALISED to a common schema and VALIDATED, so the scorer never has to know
which source it came from. The only observable difference downstream is ``target["fidelity"]``
(``"raw"`` vs ``"summary"``) and ``target["source"]`` — which gate how strong a claim BV01 may
make (summary => ``held_out_biological_prediction (SUMMARY-LEVEL)`` at best; never raw-validated).

STRICT: this file imports ``stahl_loader`` read-only if present; it never creates or edits it.
"""
from __future__ import annotations

import json
import os
from typing import Any

_HERE = os.path.dirname(os.path.abspath(__file__))
SUMMARY_JSON = os.path.join(_HERE, "stahl_summary_target.json")

# Required keys for a normalised target (scorer contract).
_REQUIRED = ("compartments", "axis_pos", "appetitive")
_APPET_REQUIRED = ("release_change_sign",)


def _coerce(obj: Any) -> dict | None:
    """Turn a loader return value into a plain dict, or None if it cannot be coerced."""
    if obj is None:
        return None
    if isinstance(obj, dict):
        return dict(obj)
    # object with as_dict()
    as_dict = getattr(obj, "as_dict", None)
    if callable(as_dict):
        d = as_dict()
        return dict(d) if isinstance(d, dict) else None
    # object exposing the required attributes
    if all(hasattr(obj, k) for k in _REQUIRED):
        return {k: getattr(obj, k) for k in
                ("compartments", "axis_pos", "appetitive", "aversive", "fidelity",
                 "source", "N", "provenance", "uncertainty", "paper", "molecular")
                if hasattr(obj, k)}
    return None


def _try_real_loader() -> dict | None:
    """Import projectv.living.stahl_loader (if present) and extract a target. Read-only."""
    try:
        from projectv.living import stahl_loader  # type: ignore  # noqa: F401
    except Exception:
        return None
    for entry in ("load_stahl_target", "stahl_target"):
        fn = getattr(stahl_loader, entry, None)
        if callable(fn):
            try:
                d = _coerce(fn())
                if d is not None:
                    d.setdefault("source", f"stahl_loader.{entry}")
                    d.setdefault("fidelity", "raw")
                    return d
            except Exception:
                continue
    cls = getattr(stahl_loader, "StahlTarget", None)
    if cls is not None:
        try:
            d = _coerce(cls())
            if d is not None:
                d.setdefault("source", "stahl_loader.StahlTarget")
                d.setdefault("fidelity", "raw")
                return d
        except Exception:
            pass
    tgt = getattr(stahl_loader, "TARGET", None)
    d = _coerce(tgt)
    if d is not None:
        d.setdefault("source", "stahl_loader.TARGET")
        d.setdefault("fidelity", "raw")
        return d
    return None


def _load_summary() -> dict:
    with open(SUMMARY_JSON) as f:
        d = json.load(f)
    d.setdefault("source", "summary_encoded")
    d.setdefault("fidelity", "summary")
    return d


def _validate(target: dict) -> dict:
    """Validate against the scorer contract; raise with a clear message on violation."""
    missing = [k for k in _REQUIRED if k not in target]
    if missing:
        raise ValueError(f"Stahl target missing required keys {missing}; got {sorted(target)}")
    comps = list(target["compartments"])
    ap = target["appetitive"]
    for k in _APPET_REQUIRED:
        if k not in ap:
            raise ValueError(f"Stahl target.appetitive missing {k!r}")
    if len(ap["release_change_sign"]) != len(comps):
        raise ValueError("appetitive.release_change_sign length != n compartments")
    if len(target["axis_pos"]) != len(comps):
        raise ValueError("axis_pos length != n compartments")
    return target


def load_stahl_target(prefer: str = "auto") -> dict:
    """Return a NORMALISED, VALIDATED Stahl target.

    ``prefer``:
      * ``"auto"`` (default) — real ``stahl_loader`` if available, else encoded summary.
      * ``"summary"`` — force the encoded summary (used by tests to pin the fallback path).
      * ``"real"`` — require the real loader; raise if it is not available.
    """
    if prefer == "summary":
        return _validate(_load_summary())
    real = _try_real_loader()
    if prefer == "real":
        if real is None:
            raise RuntimeError("projectv.living.stahl_loader not available / no recognised entry "
                               "point; real Stahl data has not landed yet.")
        return _validate(real)
    return _validate(real if real is not None else _load_summary())


def target_banner(target: dict) -> str:
    """One-line provenance/fidelity banner for logs and the results JSON."""
    fid = target.get("fidelity", "?")
    src = target.get("source", "?")
    qual = ("RAW biological target (auto-ingested from stahl_loader)" if fid == "raw"
            else "SUMMARY-LEVEL encoded target (NOT raw-trace-validated)")
    return f"Stahl target: source={src} fidelity={fid} -> {qual}"


if __name__ == "__main__":
    t = load_stahl_target()
    print(target_banner(t))
    print(json.dumps({k: t[k] for k in ("compartments", "axis_pos") if k in t}, indent=2))
