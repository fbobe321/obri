"""OBRI-RC three-level scoring (PRD v1.8 §6).

E1 output / E2 functional / E3 mechanistic are scored SEPARATELY and never collapsed into
one deceptive number. Unsupported dimensions are 'not_evaluable' (never 0 or 1). Metrics come
with null/baseline context and, when aggregated across references/seeds, uncertainty.
"""
from __future__ import annotations

import numpy as np

NOT_EVALUABLE = "not_evaluable"


def corr(a, b):
    a = np.ravel(a).astype(float); b = np.ravel(b).astype(float)
    a = a - a.mean(); b = b - b.mean()
    d = np.sqrt((a @ a) * (b @ b))
    return float(a @ b / d) if d > 1e-12 else 0.0


def nrmse(pred, true):
    pred = np.ravel(pred).astype(float); true = np.ravel(true).astype(float)
    n = min(len(pred), len(true))
    rmse = np.sqrt(np.mean((pred[:n] - true[:n]) ** 2))
    scale = np.std(true[:n]) + 1e-12
    return float(rmse / scale)


def score_signal(pred, true):
    """E1/E2 signal agreement. For multi-channel (T,C) signals, correlation is computed
    PER CHANNEL and averaged, so a constant-per-channel predictor (e.g. the null) cannot
    earn credit from between-channel mean offsets — only genuine temporal prediction scores.
    """
    pred = np.asarray(pred, float); true = np.asarray(true, float)
    n = min(len(pred), len(true))
    pred, true = pred[:n], true[:n]
    if pred.ndim == 2 and pred.shape[1] > 1:
        cs = [corr(pred[:, c], true[:, c]) for c in range(pred.shape[1])]
        return {"corr": float(np.mean(cs)), "corr_per_channel": [float(c) for c in cs],
                "nrmse": nrmse(pred, true)}
    return {"corr": corr(pred, true), "nrmse": nrmse(pred, true)}


def score_mechanisms(reported: dict | None, truth: dict, specs: dict):
    """E3 mechanistic recovery. `specs` maps mechanism name -> kind ('matrix'|'scalar').
    Returns per-mechanism scores, or not_evaluable if the candidate reported nothing."""
    if reported is None:
        return {NOT_EVALUABLE: "candidate reported no mechanisms"}
    out = {}
    for name, kind in specs.items():
        if name not in reported or name not in truth:
            out[name] = NOT_EVALUABLE
            continue
        r = np.asarray(reported[name], float); t = np.asarray(truth[name], float)
        if kind == "matrix":
            out[name] = {"corr": corr(r, t),
                         "rel_err": float(np.linalg.norm(r - t) / (np.linalg.norm(t) + 1e-12))}
        else:  # scalar (e.g. a time constant); score relative error
            rv = float(np.ravel(r)[0]); tv = float(np.ravel(t)[0])
            out[name] = {"value": rv, "true": tv,
                         "rel_err": abs(rv - tv) / (abs(tv) + 1e-12)}
    return out


def normalize(score, null, best=None):
    """Context a raw metric against a null predictor (and optional ceiling/best baseline).
    Returns a fraction-of-achievable in [<=1], or raw if no ceiling. Does NOT hide the raw."""
    if best is not None and (best - null) > 1e-9:
        return {"raw": score, "null": null, "ceiling": best,
                "frac_of_achievable": (score - null) / (best - null)}
    return {"raw": score, "null": null}


def aggregate(values):
    """Uncertainty across independent references/seeds: mean, std, bootstrap 95% CI."""
    v = np.asarray(values, float)
    v = v[np.isfinite(v)]
    if len(v) == 0:
        return {"n": 0, "mean": None}
    rng = np.random.default_rng(0)
    boot = [rng.choice(v, len(v), replace=True).mean() for _ in range(2000)]
    return {"n": int(len(v)), "mean": float(v.mean()), "std": float(v.std()),
            "ci95": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]}


def profile(e1, e2, e3, extra=None):
    """Assemble a multidimensional scorecard profile (NO single global score). PRD §6.2."""
    card = {"E1_output": e1, "E2_functional": e2, "E3_mechanistic": e3}
    if extra:
        card.update(extra)
    card["_note"] = ("Multidimensional profile; no single composite. Mechanistic credit only "
                     "where reference mechanisms are known. Synthetic != real biology.")
    return card
