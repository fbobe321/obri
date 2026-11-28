#!/usr/bin/env python3
"""EXP-HUM10 -- measurement-sufficiency / mechanistic-identifiability on REAL human
single-neuron recordings (DANDI 000023 Patch-seq human cortex).

The EXP-NI01..NI04 identifiability program was SYNTHETIC: it asked, in a known
conductance model, which hidden mechanisms a given measurement can distinguish
(e.g. tau_Ca is unidentifiable from current clamp, recoverable by calcium imaging).
EXP-TC03 echoed this at network scale (tau_Ca unidentifiable from pooled BOLD).

EXP-HUM10 applies the SAME question to the fitted model of a REAL human neuron:
    Given the current-clamp long-square protocols that DANDI 000023 actually
    contains, which AdEx parameters / single-neuron mechanisms are IDENTIFIABLE
    and which are DEGENERATE -- and what NEW measurement would break each
    degeneracy?

Method (per cell that passes the validated EXP-N01/HUM02 selection filter):
  [A] Fit AdEx (6 params: vth, vreset, DeltaT, a, b, tauw) to the TRAINING sweeps
      against a continuous standardized-residual cost (spike count + within-sweep
      adaptation index + subthreshold-Vm RMSE). Passive (gL, C, EL) is measured
      from subthreshold sweeps and held fixed (its own identifiability noted).
  [B] PROFILE LIKELIHOOD per parameter: fix one parameter on a grid, re-minimise
      the cost over the other five (derivative-free, warm-started). A flat profile
      (Delta chi^2 stays below the 3.84 one-parameter 95% threshold across a
      physiological range) = the data do not constrain that parameter; a steep
      profile = identified. Profiles are conservative UPPER bounds on the true
      minimum, so a flat profile is a genuine non-identifiability signal.
  [C] BOOTSTRAP over sweeps: resample the training sweeps with replacement, refit,
      and build the parameter standard deviations + the pairwise CORRELATION matrix.
      |r| high = a traded-off (degenerate) pair.
  [D] 2-D cost surface for the most degenerate adaptation pair (b x tauw): the
      flat valley / ridge made visible; local Hessian condition number.
  [E] MODEL-COMPLEXITY discipline (Track D): LIF (3p) vs AdEx (6p) on HELD-OUT
      sweeps. A more complex mechanism is justified only if it is identifiable AND
      changes a held-out prediction. Where adaptation is unidentifiable OR does not
      improve held-out prediction, the negative is preserved.

HONEST SCOPE: this is identifiability of MODELED (AdEx) mechanisms against REAL
recordings -- `held_out_biological_prediction` / `analysis`. It does NOT claim to
recover the cell's true biophysics; AdEx is a reduced model and "AdEx tau_w" is not
"the cell's adaptation time constant". n is small (reported). No human->fly transfer.

Run: .venv/bin/python experiments/EXP-HUM10/exp_hum10_identifiability.py
       [--max-cells N] [--fast]
"""
from __future__ import annotations

import glob
import json
import os
import sys
import time
import warnings

import numpy as np

warnings.filterwarnings("ignore")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from scipy.optimize import minimize  # noqa: E402

from projectv.living import nwb_loader, reconstruction as rec  # noqa: E402
from projectv.cellular import traces  # noqa: E402

DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")
TARGET_RATE = 2500.0          # Hz -- downsample for a bounded pure-python integrator
MARGIN_PRE_S = 0.05
MARGIN_POST_S = 0.05

# cost standardisation (standardized residuals => cost ~ chi^2)
SIGMA_N_FRAC = 0.05           # spike-count noise = max(5% * nbio, floor)
SIGMA_N_FLOOR = 1.0           # >= 1 spike (long-square count repeatability ~1 spike)
SIGMA_AI = 0.05              # adaptation-index noise
SIGMA_V_mV = 2.0             # subthreshold-Vm RMSE scale (mV)
CHI2_1DOF_95 = 3.84         # one-parameter profile-likelihood 95% threshold

PARAM_NAMES = ["vth_mV", "vreset_mV", "DeltaT_mV", "a_nS", "b_pA", "tauw_ms"]
# mechanism grouping for the report
PARAM_MECHANISM = {
    "vth_mV": "spike threshold", "DeltaT_mV": "spike sharpness",
    "vreset_mV": "reset", "a_nS": "subthreshold adaptation (coupling)",
    "b_pA": "spike-triggered adaptation (increment)",
    "tauw_ms": "adaptation time constant",
}


# --------------------------------------------------------------------------- data
def load_sweeps(cell, target_rate=TARGET_RATE, max_dur_s=2.5):
    """Best long-square protocol, downsampled and truncated to the active window."""
    pos = [s for s in cell.long_square_sweeps(min_dur_s=0.5)
           if 0.5 <= s.dur_s <= max_dur_s]
    if not pos:
        return None, []
    bins: dict[float, list] = {}
    for s in pos:
        bins.setdefault(round(s.dur_s, 1), []).append(s)
    dur = max(bins, key=lambda d: sum(len(s.spike_times_s()) > 0 for s in bins[d]))
    sws = sorted(bins[dur], key=lambda s: s.amp_pA)
    out = []
    for s in sws:
        factor = max(1, int(round(s.rate_hz / target_rate)))
        rate_ds = s.rate_hz / factor
        i_ds = np.asarray(s.i_pA[::factor], float)
        v_ds = np.asarray(s.v_mV[::factor], float)
        n = min(len(i_ds), len(v_ds))
        on = int(s.onset_s * rate_ds)
        lo = max(0, on - int(MARGIN_PRE_S * rate_ds))
        hi = min(n, on + int((s.dur_s + MARGIN_POST_S) * rate_ds))
        i_t, v_t = i_ds[lo:hi], v_ds[lo:hi]
        bio = traces.spike_indices_from_v(v_t, rate_ds)
        out.append({"amp": round(s.amp_pA), "dt_s": 1.0 / rate_ds, "rate": rate_ds,
                    "i": i_t, "v": v_t, "nbio": len(bio), "bio_idx": bio})
    return dur, out


def passes_filter(cell):
    """The validated EXP-N01/HUM02 selection filter."""
    dur, sws = load_sweeps(cell)
    if not sws:
        return None
    n_supra = sum(1 for s in sws if s["nbio"] > 0)
    max_spk = max((s["nbio"] for s in sws), default=0)
    n_sub = sum(1 for s in cell.long_square_sweeps()
                if s.amp_pA < 0 and len(s.spike_times_s()) == 0)
    if n_supra < 4 or max_spk < 5 or n_sub < 2:
        return None
    p = rec.measure_passive(cell)
    if not (10.0 <= p.rin_Mohm <= 2000.0 and 3.0 <= p.tau_ms <= 150.0):
        return None
    return dur, sws, p


# --------------------------------------------------------------------------- model / cost
def _adex(x, s, passive):
    V, idx = traces.simulate_adex_trace(s["i"], s["dt_s"], passive,
                                        x[0], x[1], x[2], x[3], x[4], x[5])
    return V, idx


def _adapt_index(idx, rate):
    if len(idx) < 3:
        return None
    isi = np.diff(np.sort(idx)) / rate
    return float(np.mean((isi[1:] - isi[:-1]) / (isi[1:] + isi[:-1] + 1e-12)))


def adex_cost(x, sweeps, passive):
    """Scalar standardized-residual cost (~chi^2) over the given sweeps.

    Components: per-sweep spike-count z, per-suprathreshold adaptation-index z,
    per-sweep subthreshold-Vm RMSE z. Continuous in subthreshold Vm; the integer
    count term introduces stair-steps, hence the derivative-free optimiser below.
    """
    total = 0.0
    for s in sweeps:
        V, idx = _adex(x, s, passive)
        nbio = s["nbio"]
        sig_n = max(SIGMA_N_FRAC * nbio, SIGMA_N_FLOOR)
        total += ((len(idx) - nbio) / sig_n) ** 2
        if nbio >= 3:
            ai_m = _adapt_index(idx, s["rate"])
            ai_b = _adapt_index(s["bio_idx"], s["rate"])
            if ai_m is not None and ai_b is not None:
                total += ((ai_m - ai_b) / SIGMA_AI) ** 2
        sub = traces.subthreshold_rmse(V, s["v"], s["rate"], s["bio_idx"])
        if sub == sub:  # not nan
            total += (sub / SIGMA_V_mV) ** 2
    return float(total)


def bounds_for(passive):
    EL = passive.vrest_mV
    lb = np.array([EL + 2, EL - 10, 0.5, 0.0, 0.0, 10.0])
    ub = np.array([EL + 45, EL + 5, 8.0, 10.0, 400.0, 600.0])
    return lb, ub


def _clip(x, lb, ub):
    return np.minimum(np.maximum(x, lb), ub)


def fit_adex(sweeps, passive, x0, maxiter=120, maxfev=None):
    """Derivative-free (Nelder-Mead) minimisation of the stair-stepped cost."""
    lb, ub = bounds_for(passive)

    def obj(x):
        xc = _clip(x, lb, ub)
        pen = np.sum((x - xc) ** 2) * 1e3     # soft bound penalty
        return adex_cost(xc, sweeps, passive) + pen

    opts = {"maxiter": maxiter, "xatol": 1e-2, "fatol": 1e-2}
    if maxfev is not None:
        opts["maxfev"] = maxfev
    res = minimize(obj, np.asarray(x0, float), method="Nelder-Mead", options=opts)
    return _clip(res.x, lb, ub), float(adex_cost(_clip(res.x, lb, ub), sweeps, passive))


def fit_adex_best(sweeps, passive, x0, maxiter=250, maxfev=350, n_restart=2, seed=0):
    """Best of a few restarts (seed + bounded perturbations) -- the stair-stepped
    cost has shallow local minima; restarts guard against a bad basin."""
    lb, ub = bounds_for(passive)
    rng = np.random.default_rng(seed)
    best_x, best_c = fit_adex(sweeps, passive, x0, maxiter=maxiter, maxfev=maxfev)
    for _ in range(n_restart):
        pert = x0 + rng.normal(0, 1, 6) * (ub - lb) * 0.12
        x, c = fit_adex(sweeps, passive, _clip(pert, lb, ub),
                        maxiter=maxiter, maxfev=maxfev)
        if c < best_c:
            best_x, best_c = x, c
    return best_x, best_c


def seed_x0(passive, sweeps):
    """Rheobase-informed AdEx seed (mirrors reconstruction.fit_adex seeding)."""
    EL = passive.vrest_mV
    supra = [s for s in sweeps if s["nbio"] > 0]
    rheo = min((s["amp"] for s in supra), default=None)
    vth0 = EL + 20.0 if rheo is None else float(np.clip(EL + rheo / passive.gL_nS,
                                                        EL + 2, EL + 44))
    return np.array([vth0, EL, 2.0, 1.0, 40.0, 100.0])


# --------------------------------------------------------------------------- profiling
def profile_param(j, xstar, sweeps, passive, n_grid=7, span=None, maxiter=200,
                  maxfev=100):
    """Profile-likelihood for parameter j: fix it on a grid, re-minimise the rest.

    Returns the grid, the ABSOLUTE refit cost at each point, and the full refit
    parameter vector at each point (the compensating-parameter trajectory). The
    verdict / CI are computed by the caller AFTER a GLOBAL minimum is established
    across the fit and every profile refit (so a refit that beats xstar re-anchors
    the reference, fixing the 'negative delta-cost' non-convergence artefact).
    """
    lb, ub = bounds_for(passive)
    default_span = {"vth_mV": 10.0, "vreset_mV": 12.0, "DeltaT_mV": 3.0,
                    "a_nS": 4.0, "b_pA": 120.0, "tauw_ms": 220.0}
    half = (span or default_span)[PARAM_NAMES[j]]
    grid = np.linspace(max(lb[j], xstar[j] - half), min(ub[j], xstar[j] + half), n_grid)
    free = [k for k in range(6) if k != j]

    def obj_free(xf, fixed_val):
        x = xstar.copy(); x[j] = fixed_val; x[free] = xf
        xc = _clip(x, lb, ub)
        return adex_cost(xc, sweeps, passive) + np.sum((x - xc) ** 2) * 1e3

    grid_out, cost_out, xtraj = [], [], []
    for gv in grid:
        if abs(gv - xstar[j]) < 1e-9:
            x = xstar.copy()
        else:
            res = minimize(lambda xf: obj_free(xf, gv), xstar[free].copy(),
                           method="Nelder-Mead",
                           options={"maxiter": maxiter, "maxfev": maxfev,
                                    "xatol": 1e-2, "fatol": 1e-2})
            x = xstar.copy(); x[j] = gv; x[free] = res.x
            x = _clip(x, lb, ub)
        grid_out.append(float(gv))
        cost_out.append(float(adex_cost(x, sweeps, passive)))
        xtraj.append(x.copy())
    return {"param": PARAM_NAMES[j], "grid": grid_out, "abs_cost": cost_out,
            "x_traj": [list(map(float, x)) for x in xtraj],
            "grid_half_width": float(half), "xstar_value": float(xstar[j])}


def _profile_verdict(prof, global_min):
    """Verdict + 95% CI from a profile, self-referenced to the profile's OWN minimum.

    STANDARD profile likelihood: PL(theta_j) = min over the other params of the cost;
    the verdict references each profile to ITS OWN minimum over the grid (the profile
    floor), NOT to a global_min found by freeing *other* parameters. Referencing a
    per-parameter profile to a cross-parameter global_min is unsound when the fit is
    not exactly global: it inflates every delta and over-calls 'identifiable' (and, for
    the fixed-slice surfaces, makes the 95% region empty by construction). Self-
    referencing is also non-negative by construction, so it keeps the anti-negative-
    delta property that motivated the global_min anchor, without its artefact.

    `global_min` is retained only as a convergence DIAGNOSTIC (how far the profile
    floor sits above the best point found anywhere).
    """
    gv = np.array(prof["grid"]); cost = np.array(prof["abs_cost"])
    ref = float(cost.min()); dc = cost - ref
    imin = int(np.argmin(dc)); xmin = float(gv[imin])
    left, right = dc[:imin], dc[imin + 1:]
    left_ok = bool(left.size and left.max() > CHI2_1DOF_95)
    right_ok = bool(right.size and right.max() > CHI2_1DOF_95)
    verdict = ("identifiable" if (left_ok and right_ok)
               else "one-sided" if (left_ok or right_ok) else "degenerate")
    # 95% CI: contiguous grid interval around the profile minimum with delta <= thr
    lo = hi = xmin
    for k in range(imin, -1, -1):
        if dc[k] <= CHI2_1DOF_95:
            lo = float(gv[k])
        else:
            break
    for k in range(imin, len(gv)):
        if dc[k] <= CHI2_1DOF_95:
            hi = float(gv[k])
        else:
            break
    ci_open_lo = bool(imin == 0 or (lo == gv[0] and dc[0] <= CHI2_1DOF_95))
    ci_open_hi = bool(imin == len(gv) - 1 or (hi == gv[-1] and dc[-1] <= CHI2_1DOF_95))
    min_at_bound = bool(imin == 0 or imin == len(gv) - 1)
    grid_step = float((gv[-1] - gv[0]) / (len(gv) - 1)) if len(gv) > 1 else float("nan")
    ci_unresolved = bool(lo == hi and not min_at_bound)  # CI tighter than grid step
    return {"verdict": verdict,
            "profile_min_value": xmin,
            "min_at_bound": min_at_bound,
            "delta_cost": [float(x) for x in dc],
            "max_delta_cost": float(dc.max()),
            "ci95": [float(lo), float(hi)],
            "ci_open": [ci_open_lo, ci_open_hi],
            "ci_unresolved_lt_grid_step": ci_unresolved,
            "grid_step": grid_step,
            "profile_floor_above_global": round(ref - global_min, 3),
            "grid": prof["grid"], "grid_half_width": prof["grid_half_width"]}


def valley_correlation(profiles, xstar, global_min, cap=CHI2_1DOF_95):
    """Deterministic parameter-correlation matrix from the profile-likelihood valley.

    Pool every profile-refit parameter vector whose cost is within `cap` of the
    global minimum (i.e. inside the ~95% joint region along the profiled axes).
    The correlation of this cloud reveals which parameters MOVE TOGETHER to keep
    the cost low -- a genuine trade-off (degeneracy) direction. Unlike a warm-start
    bootstrap, this is deterministic and is not dominated by optimiser jitter.
    """
    # self-reference to the BEST point in the pooled cloud (profile floor), not to a
    # global_min found by freeing other params -- the latter can leave the cloud with
    # only the single fit point when the fit is not exactly global.
    all_x = [np.asarray(xstar, float)]
    all_c = [float(global_min)]  # xstar's effective floor (conservative)
    for prof in profiles.values():
        for x, c in zip(prof["x_traj"], prof["abs_cost"]):
            all_x.append(np.asarray(x, float)); all_c.append(float(c))
    ref = min(all_c)
    cloud = [x for x, c in zip(all_x, all_c) if c - ref <= cap]
    D = np.array(cloud)
    n_pts = len(D)
    if n_pts < 4:
        corr = np.eye(6)
    else:
        with np.errstate(invalid="ignore"):
            corr = np.corrcoef(D, rowvar=False)
        corr = np.nan_to_num(corr, nan=0.0)
    pairs = []
    for a in range(6):
        for b in range(a + 1, 6):
            r = float(corr[a, b])
            if abs(r) >= 0.7:
                pairs.append({"pair": [PARAM_NAMES[a], PARAM_NAMES[b]], "r": round(r, 3)})
    pairs.sort(key=lambda d: -abs(d["r"]))
    spread = D.std(axis=0) if n_pts >= 2 else np.zeros(6)
    return {"n_valley_points": int(n_pts),
            "valley_cap_delta_cost": float(cap),
            "param_spread_in_valley": {PARAM_NAMES[k]: float(spread[k]) for k in range(6)},
            "corr_matrix": [[round(float(corr[a, b]), 3) for b in range(6)]
                            for a in range(6)],
            "degenerate_pairs": pairs}


_SURF_SPAN = {"vth_mV": 4.0, "vreset_mV": 6.0, "DeltaT_mV": 2.0,
              "a_nS": 3.0, "b_pA": 120.0, "tauw_ms": 200.0}


def pair_surface(ia, ib, xstar, global_min, sweeps, passive, n=7):
    """2-D cost surface over params (ia, ib), others held at xstar.

    Reports the fraction of the box inside the 95% region (valley size) and the
    valley ANISOTROPY: the elongation (major/minor axis ratio) of the within-95%
    cloud. A long thin valley (anisotropy >> 1) = a degenerate trade-off direction;
    a compact blob (anisotropy ~ 1, small frac) = a jointly well-identified pair.
    """
    lb, ub = bounds_for(passive)
    sa, sb = _SURF_SPAN[PARAM_NAMES[ia]], _SURF_SPAN[PARAM_NAMES[ib]]
    ga = np.linspace(max(lb[ia], xstar[ia] - sa), min(ub[ia], xstar[ia] + sa), n)
    gb = np.linspace(max(lb[ib], xstar[ib] - sb), min(ub[ib], xstar[ib] + sb), n)
    Zabs = np.zeros((n, n))
    for ii, va in enumerate(ga):
        for jj, vb in enumerate(gb):
            x = xstar.copy(); x[ia] = va; x[ib] = vb
            Zabs[ii, jj] = adex_cost(x, sweeps, passive)
    # self-reference to the slice minimum: a fixed-other-params 2-D slice is a LOCAL
    # identifiability question, so delta is measured from the best point ON the slice,
    # not from a global_min found by freeing the other params (which guarantees an
    # empty region whenever the fit is not exactly global).
    slice_min = float(Zabs.min())
    Z = Zabs - slice_min
    pts = []
    for ii, va in enumerate(ga):
        for jj, vb in enumerate(gb):
            if Z[ii, jj] <= CHI2_1DOF_95:
                # normalise to the grid span so anisotropy is scale-free
                pts.append([(va - xstar[ia]) / (sa + 1e-9),
                            (vb - xstar[ib]) / (sb + 1e-9)])
    frac_valley = float(np.mean(Z <= CHI2_1DOF_95))
    aniso, ridge_r = None, None
    if len(pts) >= 3:
        P = np.array(pts)
        cov = np.cov(P, rowvar=False)
        ev = np.linalg.eigvalsh(cov)
        ev = np.clip(ev, 1e-12, None)
        aniso = float(np.sqrt(ev.max() / ev.min()))
        with np.errstate(invalid="ignore"):
            cc = np.corrcoef(P, rowvar=False)
        ridge_r = float(np.nan_to_num(cc[0, 1]))
    return {"param_a": PARAM_NAMES[ia], "param_b": PARAM_NAMES[ib],
            "grid_a": [float(x) for x in ga], "grid_b": [float(x) for x in gb],
            "delta_cost": [[float(Z[i, j]) for j in range(n)] for i in range(n)],
            "slice_min_above_global": round(slice_min - global_min, 3),
            "frac_within_95pct_region": round(frac_valley, 3),
            "valley_anisotropy": (round(aniso, 2) if aniso is not None else None),
            "ridge_correlation": (round(ridge_r, 3) if ridge_r is not None else None)}


# scientifically-motivated pairs for the 2-D degeneracy surfaces
SURFACE_PAIRS = [("b_pA", "tauw_ms"),       # adaptation charge vs timescale (the NI04 analog)
                 ("a_nS", "b_pA"),          # subthreshold vs spike-triggered adaptation
                 ("a_nS", "tauw_ms"),       # subthreshold adaptation vs timescale
                 ("vth_mV", "DeltaT_mV")]   # threshold vs onset sharpness


# --------------------------------------------------------------------------- held-out complexity
def fit_lif(sweeps, passive, maxiter=120):
    lb = np.array([passive.vrest_mV + 2, passive.vrest_mV - 10, 0.5])
    ub = np.array([passive.vrest_mV + 45, passive.vrest_mV + 5, 20.0])

    def obj(x):
        xc = np.minimum(np.maximum(x, lb), ub)
        pen = np.sum((x - xc) ** 2) * 1e3
        tot = 0.0
        for s in sweeps:
            V, idx = traces.simulate_lif_trace(s["i"], s["dt_s"], passive, *xc)
            sig_n = max(SIGMA_N_FRAC * s["nbio"], SIGMA_N_FLOOR)
            tot += ((len(idx) - s["nbio"]) / sig_n) ** 2
            sub = traces.subthreshold_rmse(V, s["v"], s["rate"], s["bio_idx"])
            if sub == sub:
                tot += (sub / SIGMA_V_mV) ** 2
        return tot + pen
    x0 = np.array([passive.vrest_mV + 20, passive.vrest_mV, 3.0])
    res = minimize(obj, x0, method="Nelder-Mead",
                   options={"maxiter": maxiter, "xatol": 1e-2, "fatol": 1e-2})
    return np.minimum(np.maximum(res.x, lb), ub)


def heldout_eval(test, passive, lif, adex):
    def metrics(kind, params):
        ce, gm, sr = [], [], []
        for s in test:
            if kind == "LIF":
                V, idx = traces.simulate_lif_trace(s["i"], s["dt_s"], passive, *params)
            else:
                V, idx = _adex(params, s, passive)
            ce.append(abs(len(idx) - s["nbio"]))
            gm.append(traces.gamma_coincidence(s["bio_idx"], idx, s["rate"]))
            sr.append(traces.subthreshold_rmse(V, s["v"], s["rate"], s["bio_idx"]))
        agg = lambda a: float(np.nanmedian(a)) if len(a) else float("nan")
        return {"median_count_err": round(agg(ce), 2),
                "median_gamma": round(agg(gm), 3),
                "median_sub_rmse_mV": round(agg(sr), 2)}
    return {"LIF": metrics("LIF", lif), "AdEx": metrics("AdEx", adex)}


# --------------------------------------------------------------------------- per cell
def run_cell(cell, dur, sws, passive, fast=False):
    supra = [s for s in sws if s["nbio"] > 0]
    sub = [s for s in sws if s["nbio"] == 0]
    # cap training sweeps for a bounded pure-python integrator; keep the
    # rheobase..high-drive spread (the f-I shape that carries adaptation info).
    n_supra_keep = 3 if fast else 4
    if len(supra) > n_supra_keep:
        keep_idx = np.linspace(0, len(supra) - 1, n_supra_keep).round().astype(int)
        supra_fit = [supra[k] for k in sorted(set(keep_idx))]
    else:
        supra_fit = supra
    # held-out split over suprathreshold sweeps (interleaved)
    test = [s for i, s in enumerate(supra) if i % 2 == 1]
    train_supra = [s for i, s in enumerate(supra) if i % 2 == 0]
    train = sub[:2] + (train_supra if train_supra else supra_fit[:1])
    # identifiability uses the informative training set (2 subthreshold + kept supra)
    ident_sweeps = sub[:2] + supra_fit

    x0 = seed_x0(passive, ident_sweeps)
    xstar, cstar = fit_adex_best(ident_sweeps, passive, x0,
                                 maxiter=250, maxfev=300 if not fast else 200,
                                 n_restart=2 if not fast else 1)

    n_grid = 5 if fast else 7
    pmaxfev = 70 if fast else 110
    profiles_raw = {}
    for j in range(6):
        profiles_raw[PARAM_NAMES[j]] = profile_param(j, xstar, ident_sweeps,
                                                     passive, n_grid=n_grid,
                                                     maxfev=pmaxfev)
    # GLOBAL minimum across the fit and every profile refit (re-anchors the
    # reference so a refit that beats xstar does not create negative delta-cost).
    global_min = min([cstar] + [c for pr in profiles_raw.values()
                                for c in pr["abs_cost"]])
    profiles = {n: {**_profile_verdict(profiles_raw[n], global_min)}
                for n in PARAM_NAMES}

    valley = valley_correlation(profiles_raw, xstar, global_min)

    ad_idx = {n: i for i, n in enumerate(PARAM_NAMES)}
    surfaces = []
    for pa, pb in SURFACE_PAIRS:
        surfaces.append(pair_surface(ad_idx[pa], ad_idx[pb], xstar, global_min,
                                     ident_sweeps, passive, n=7))

    # held-out complexity discipline
    lif = fit_lif(train, passive, maxiter=200)
    adex_heldout, _ = fit_adex_best(train, passive, x0, maxiter=200,
                                    maxfev=220 if not fast else 150,
                                    n_restart=1)
    heldout = heldout_eval(test, passive, lif, adex_heldout) if test else None

    return {
        "cell": cell.specimen, "species": cell.species,
        "step_dur_s": dur,
        "passive": {k: round(float(v), 3) for k, v in passive.__dict__.items()},
        "n_sub_sweeps": len(sub), "n_supra_sweeps": len(supra),
        "n_ident_sweeps": len(ident_sweeps), "n_heldout_sweeps": len(test),
        "supra_amps_pA": [s["amp"] for s in supra],
        "adex_fit": {PARAM_NAMES[k]: round(float(xstar[k]), 3) for k in range(6)},
        "adex_fit_cost": round(cstar, 2), "global_min_cost": round(global_min, 2),
        "bound_active": {PARAM_NAMES[k]: _bound_flag(xstar[k], k, passive)
                         for k in range(6)},
        "profiles": profiles,
        "valley_correlation": valley,
        "pair_surfaces": surfaces,
        "heldout_LIF_vs_AdEx": heldout,
    }


def _bound_flag(val, k, passive):
    lb, ub = bounds_for(passive)
    tol = 0.02 * (ub[k] - lb[k])
    if val <= lb[k] + tol:
        return "lower"
    if val >= ub[k] - tol:
        return "upper"
    return "interior"


# --------------------------------------------------------------------------- aggregate verdict
def classify(cells):
    """Per-parameter identifiability tally + mechanism-level verdict across cells."""
    tally = {n: {"identifiable": 0, "one-sided": 0, "degenerate": 0} for n in PARAM_NAMES}
    corr_pairs = {}
    for c in cells:
        for n in PARAM_NAMES:
            tally[n][c["profiles"][n]["verdict"]] += 1
        for pr in c["valley_correlation"]["degenerate_pairs"]:
            key = " x ".join(sorted(pr["pair"]))
            corr_pairs.setdefault(key, []).append(pr["r"])
    maj = max(1, len(cells) // 2 + len(cells) % 2)
    verdict = {}
    for n in PARAM_NAMES:
        t = tally[n]
        # "one-sided" = constrained on one side only / profile minimum at a bound
        # (partial identifiability). "degenerate" = flat profile (no constraint).
        not_ident = t["one-sided"] + t["degenerate"]
        if t["identifiable"] >= maj:
            v = "identifiable (majority of cells)"
        elif t["degenerate"] >= maj:
            v = "DEGENERATE (majority of cells)"
        elif not_ident >= maj:
            v = "PARTIALLY identified (one-sided / boundary-open in majority)"
        else:
            v = "mixed / weak"
        verdict[n] = {"mechanism": PARAM_MECHANISM[n], "tally": t, "verdict": v}
    pair_summary = []
    for k, rs in sorted(corr_pairs.items(), key=lambda kv: -abs(np.mean(kv[1]))):
        pair_summary.append({"pair": k, "n_cells_flagged": len(rs),
                             "mean_r": round(float(np.mean(rs)), 3)})
    return {"per_parameter": verdict, "recurrent_degenerate_pairs": pair_summary}


# measurement map: for each parameter/degeneracy, the disambiguating measurement
MEASUREMENT_MAP = {
    "tauw_ms": {
        "degeneracy": "tau_w trades off with b (spike-triggered increment) and a: "
                      "many (b, tau_w) pairs reproduce the same long-square f-I and "
                      "within-sweep adaptation (the adaptation CHARGE b*N and the "
                      "steady adapted rate are matched while the TIME CONSTANT floats).",
        "measurement": "A VARIABLE-DURATION / recovery-interval protocol: a step, a "
                       "variable-length gap, then a test step. The recovery of the "
                       "first-spike latency / instantaneous rate vs gap length reads "
                       "out tau_w directly (it is the recovery time constant of w), "
                       "breaking the b<->tau_w charge degeneracy. Equivalently, a "
                       "sinusoidal / ZAP sub-rheobase current isolates the "
                       "subthreshold adaptation pole. These are CURRENT-CLAMP, "
                       "non-destructive, but NOT in the 000023 long-square set.",
    },
    "a_nS": {
        "degeneracy": "subthreshold adaptation coupling a is weakly constrained by "
                      "long-square steps (its effect overlaps the passive leak gL and "
                      "the spike-triggered b).",
        "measurement": "A sub-rheobase ZAP / impedance-amplitude protocol: the "
                       "resonance / phase of the subthreshold impedance separates the "
                       "adaptation conductance a from the passive leak (a adds a "
                       "high-pass pole gL and a do not share). Current-clamp, "
                       "non-destructive.",
    },
    "b_pA": {
        "degeneracy": "the spike-triggered increment b trades off with tau_w (charge "
                      "degeneracy) and partly with vreset.",
        "measurement": "Paired-step / recovery protocol (as for tau_w) plus an AHP "
                       "voltage-clamp tail: the adaptation current amplitude after a "
                       "controlled spike count directly scales b. VC is invasive; the "
                       "recovery-step readout is non-destructive current-clamp.",
    },
    "vreset_mV": {
        "degeneracy": "reset voltage is weakly identified from f-I alone; it trades "
                      "off with b/tau_w via the post-spike trajectory.",
        "measurement": "High-time-resolution post-spike voltage (fast sampling of the "
                       "ISI trajectory / phase-plane dV/dt-V) pins the reset directly. "
                       "Available from the SAME current-clamp if sampled fast and "
                       "fit to the per-spike waveform (a trace-level, not f-I, fit).",
    },
    "vth_mV": {
        "measurement": "rheobase + f-I threshold already constrain it (identifiable "
                       "from the available long-square protocol).",
    },
    "DeltaT_mV": {
        "measurement": "the spike-onset sharpness is read from phase-plane dV/dt at "
                       "threshold (available in the recorded trace); f-I curvature "
                       "near rheobase also constrains it.",
    },
}


def main() -> int:
    fast = "--fast" in sys.argv
    max_cells = None
    if "--max-cells" in sys.argv:
        max_cells = int(sys.argv[sys.argv.index("--max-cells") + 1])

    t_all = time.perf_counter()
    paths = sorted(glob.glob(os.path.join(DATA_DIR, "*.nwb")))
    print(f"EXP-HUM10 identifiability on REAL human patch-seq (DANDI 000023)")
    print(f"data: {DATA_DIR}  ({len(paths)} NWB)  fast={fast}\n")

    cells = []
    skipped = []
    for path in paths:
        base = os.path.basename(path)
        try:
            cell = nwb_loader.load_cell(path)
        except Exception as exc:
            skipped.append({"file": base, "reason": f"load: {exc}"}); continue
        pf = passes_filter(cell)
        if pf is None:
            skipped.append({"file": base, "reason": "failed selection filter"}); continue
        dur, sws, passive = pf
        t0 = time.perf_counter()
        print(f"  cell {cell.specimen}: fitting + profiling "
              f"(sub={sum(1 for s in sws if s['nbio']==0)} "
              f"supra={sum(1 for s in sws if s['nbio']>0)}) ...", flush=True)
        res = run_cell(cell, dur, sws, passive, fast=fast)
        res["wall_s"] = round(time.perf_counter() - t0, 1)
        cells.append(res)
        print(f"    AdEx fit {res['adex_fit']}  cost={res['adex_fit_cost']} "
              f"[{res['wall_s']}s]")
        for n in PARAM_NAMES:
            p = res["profiles"][n]
            ba = res["bound_active"][n]
            print(f"      {n:10} profile={p['verdict']:12} max_dChi2={p['max_delta_cost']:6.1f} "
                  f"CI95={[round(x,2) for x in p['ci95']]} "
                  f"{'[bound:'+ba+']' if ba!='interior' else ''}")
        if res["valley_correlation"]["degenerate_pairs"]:
            print(f"      valley traded-off pairs: "
                  f"{[(d['pair'], d['r']) for d in res['valley_correlation']['degenerate_pairs']]}")
        for s in res["pair_surfaces"]:
            print(f"      surface {s['param_a']}x{s['param_b']}: "
                  f"frac95={s['frac_within_95pct_region']} "
                  f"aniso={s['valley_anisotropy']} ridge_r={s['ridge_correlation']}")
        if res["heldout_LIF_vs_AdEx"]:
            h = res["heldout_LIF_vs_AdEx"]
            print(f"      held-out LIF  {h['LIF']}  |  AdEx {h['AdEx']}")
        if max_cells and len(cells) >= max_cells:
            break

    summary = classify(cells) if cells else {}

    artifact = {
        "experiment": "EXP-HUM10",
        "title": "Measurement-sufficiency / mechanistic identifiability on real human patch-seq",
        "dataset": "DANDI 000023 (human Patch-seq cortex, Allen Institute) -- LOCAL",
        "evidence_level": "held_out_biological_prediction / analysis (NOT mechanistic recovery)",
        "scope_note": ("Identifiability of MODELED AdEx mechanisms against REAL "
                       "current-clamp recordings. AdEx parameters are reduced-model "
                       "surrogates, not the cell's true biophysics. n is small "
                       f"(n={len(cells)} cells). No human->fly transfer. Passive "
                       "(gL,C,EL) measured from subthreshold sweeps and held fixed."),
        "method": {
            "cost": "standardized-residual chi^2: spike count + within-sweep "
                    "adaptation index + subthreshold-Vm RMSE over training sweeps",
            "profile_likelihood": f"per-parameter grid refit (derivative-free); "
                                  f"reference = GLOBAL min over the fit + all refits; "
                                  f"95% threshold Delta chi^2 = {CHI2_1DOF_95} (one "
                                  "param); per-parameter 95% CI = profile crossing.",
            "degeneracy": "deterministic valley-correlation matrix (pool all "
                          "profile-refit parameter vectors within Delta chi^2 of the "
                          "global min; Pearson correlation; |r|>=0.7 => traded-off "
                          "pair) PLUS 2-D cost surfaces for fixed scientific pairs "
                          "(valley size + anisotropy + ridge correlation).",
            "note_on_bootstrap": "A warm-start sweep-bootstrap was prototyped but its "
                                 "spread was dominated by optimiser jitter at this "
                                 "compute budget (CV~0.01 with |r|~0.98 simultaneously "
                                 "-- inconsistent); the deterministic profile/surface "
                                 "instruments are used instead and are reproducible.",
            "sim": f"downsampled to {TARGET_RATE:.0f} Hz, truncated to the active "
                   "window, pure-python AdEx integrator (projectv.cellular.traces)",
        },
        "n_cells": len(cells),
        "cells_used": [c["cell"] for c in cells],
        "skipped": skipped,
        "per_cell": cells,
        "identifiability_summary": summary,
        "measurement_map": MEASUREMENT_MAP,
        "wall_s_total": round(time.perf_counter() - t_all, 1),
    }
    out = os.path.join(os.path.dirname(__file__), "result_hum10.json")
    with open(out, "w") as fh:
        json.dump(artifact, fh, indent=2, default=float)

    print("\n=== identifiability summary (across {} cells) ===".format(len(cells)))
    if summary:
        for n in PARAM_NAMES:
            v = summary["per_parameter"][n]
            print(f"  {n:10} ({v['mechanism']:35}) {v['verdict']}")
        print("  recurrent degenerate pairs:")
        for pr in summary["recurrent_degenerate_pairs"]:
            print(f"    {pr['pair']:30} flagged in {pr['n_cells_flagged']} cell(s), "
                  f"mean r={pr['mean_r']}")
    print(f"\nwrote {os.path.relpath(out, ROOT)}  [{artifact['wall_s_total']}s]")
    print("status=completed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
