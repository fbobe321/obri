#!/usr/bin/env python3
"""EXP-NEWDATA02 - RECURRENCE vs raw cue on held-out CUE-POOR epochs (pre-registered; SPEC.md).

Breakthrough test: does the connectome recurrent ring attractor beat the RAW CUE on cue-poor
epochs (fast rotation / jumps) -- where the instantaneous cue structurally mispredicts the
dynamically-filtered bump -- AND beat feedforward-only, scrambled-recurrence, drive-blind, and a
generic low-pass-cue (connectome-specificity)? Single global free quantity = tau (swept, LOFO).

Pre-committed (SPEC.md): cue-poor/cue-rich masks from cue kinematics only (EPG-blind); per-fly
(sign,offset) registration from cue-RICH, tested on disjoint cue-POOR; tau selected LOFO; bootstrap
across flies. Nothing fit to calcium. A negative is a valid, preserved outcome.
"""
from __future__ import annotations
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import recurrent_model as rm

RATE = 9.18
V_HI = 1.5          # fast threshold (rad/s)  [primary; sweep reported]
V_LO = 0.5          # cue-rich threshold
JUMP_DEG = 30.0     # single-frame teleport
W_JUMP = 5          # post-jump window frames
MIN_POOR = 30
MIN_RICH = 50
TAUS = [0.1, 0.2, 0.3, 0.5, 0.8]      # tau sweep (s); feedforward = tau->0
N_SEED = 6                             # scrambled-recurrence seeds
N_BOOT = 2000
FRAME_CAP = 6000                       # bound compute on long sessions
CACHE = "/tmp/newdata01_cache.npz"


def measured_phase(roi, k=2):
    X = roi - np.nanmean(roi, 0)
    F = np.fft.rfft(np.nan_to_num(X), axis=1)
    kk = min(k, F.shape[1] - 1)
    return np.angle(F[:, kk])


def cue_kinematics(phi):
    d = np.abs(np.angle(np.exp(1j * np.diff(phi))))
    v = np.concatenate([[0.0], d]) * RATE          # rad/s, v[t]=|phi[t]-phi[t-1]|*RATE
    jump_onset = np.where(np.concatenate([[False], d > np.deg2rad(JUMP_DEG)]))[0]
    pj = np.zeros(len(phi), bool)
    for on in jump_onset:
        pj[on:min(on + W_JUMP, len(phi))] = True
    fast = v > V_HI
    poor = fast | pj
    rich = (v < V_LO) & (~pj)
    return v, fast, pj, poor, rich


def circ_mae(a, b):
    return float(np.mean(np.abs(np.angle(np.exp(1j * (a - b))))) * 180 / np.pi)


def register(pred, meas, mask):
    """best (sign, offset) aligning pred->meas on mask (calibrated on cue-RICH)."""
    best = None
    for s in (1.0, -1.0):
        m = mask & np.isfinite(pred) & np.isfinite(meas)
        if m.sum() < 10:
            return 1.0, 0.0
        off = np.angle(np.mean(np.exp(1j * (meas[m] - s * pred[m]))))
        e = circ_mae(s * pred[m] + off, meas[m])
        if best is None or e < best[0]:
            best = (e, s, off)
    return best[1], best[2]


def scored_mae(pred, meas, rich, poor):
    """register on rich, score circular MAE on poor."""
    s, off = register(pred, meas, rich)
    m = poor & np.isfinite(pred) & np.isfinite(meas)
    if m.sum() < 5:
        return np.nan
    return circ_mae(s * pred[m] + off, meas[m])


def boot_ci(vals, n=N_BOOT, seed=0):
    rng = np.random.default_rng(seed)
    v = np.asarray([x for x in vals if np.isfinite(x)])
    idx = np.arange(len(v))
    bs = [np.mean(v[rng.choice(idx, len(v), replace=True)]) for _ in range(n)]
    return float(np.mean(v)), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def boot_paired(diff, n=N_BOOT, seed=0):
    rng = np.random.default_rng(seed)
    d = np.asarray([x for x in diff if np.isfinite(x)])
    idx = np.arange(len(d))
    bs = [np.mean(d[rng.choice(idx, len(d), replace=True)]) for _ in range(n)]
    return float(np.mean(d)), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def lofo_tau(per_fly_tau_mae, flies):
    """per_fly_tau_mae[fly][tau_idx] -> MAE. Return held-out MAE per fly with tau chosen on
    the OTHER flies, and the chosen tau index per held fly."""
    out = {}; chosen = {}
    for h in flies:
        train = [f for f in flies if f != h]
        means = [np.nanmean([per_fly_tau_mae[f][ti] for f in train]) for ti in range(len(TAUS))]
        ti = int(np.nanargmin(means))
        out[h] = per_fly_tau_mae[h][ti]; chosen[h] = TAUS[ti]
    return out, chosen


def main():
    t0 = time.time()
    con = rm.build_connectome()
    d = np.load(CACHE)
    subs = sorted(set(k.split("__")[0] for k in d.files))

    data = {}
    for s in subs:
        roi = d[f"{s}__roi"][:FRAME_CAP]; phi = d[f"{s}__cue"][:FRAME_CAP]
        meas = measured_phase(roi)
        v, fast, pj, poor, rich = cue_kinematics(phi)
        if poor.sum() >= MIN_POOR and rich.sum() >= MIN_RICH:
            data[s] = dict(phi=phi, meas=meas, v=v, fast=fast, pj=pj, poor=poor, rich=rich)
    flies = sorted(data.keys())
    print(f"[data] {len(flies)}/{len(subs)} flies qualify "
          f"(>= {MIN_POOR} cue-poor & {MIN_RICH} cue-rich frames)")
    poorN = [int(data[s]["poor"].sum()) for s in flies]
    print(f"[data] cue-poor frames/fly: median {int(np.median(poorN))} "
          f"min {min(poorN)} max {max(poorN)}")

    # ---- predictions per fly ----
    # tau-independent
    pred_raw = {s: np.where(np.isfinite(data[s]["phi"]), data[s]["phi"], np.nan) for s in flies}
    pred_ff = {s: rm.feedforward(data[s]["phi"], con) for s in flies}
    # tau-dependent: real recurrent, lowpass, scrambled(seeds)
    scr_Chats = [rm.scramble_C(con["Chat"], np.random.default_rng(1000 + k)) for k in range(N_SEED)]
    pred_rec = {s: {} for s in flies}
    pred_lp = {s: {} for s in flies}
    pred_scr = {s: {} for s in flies}
    for si, s in enumerate(flies):
        phi = data[s]["phi"]
        for ti, tau in enumerate(TAUS):
            pred_rec[s][ti] = rm.run_recurrent(phi, con, tau)
            pred_lp[s][ti] = rm.lowpass_cue(phi, tau)
            pred_scr[s][ti] = [rm.run_recurrent(phi, con, tau, Chat=C) for C in scr_Chats]
        print(f"  [{si+1}/{len(flies)}] {s} simulated ({time.time()-t0:.0f}s)")
        sys.stdout.flush()

    # ---- per-fly MAE tables ----
    def mae_table_tau(predfn):
        return {s: [predfn(s, ti) for ti in range(len(TAUS))] for s in flies}

    rec_tab = mae_table_tau(lambda s, ti: scored_mae(
        pred_rec[s][ti], data[s]["meas"], data[s]["rich"], data[s]["poor"]))
    lp_tab = mae_table_tau(lambda s, ti: scored_mae(
        pred_lp[s][ti], data[s]["meas"], data[s]["rich"], data[s]["poor"]))
    scr_tab = mae_table_tau(lambda s, ti: float(np.nanmean([scored_mae(
        p, data[s]["meas"], data[s]["rich"], data[s]["poor"]) for p in pred_scr[s][ti]])))

    rec_mae, rec_tau = lofo_tau(rec_tab, flies)
    lp_mae, lp_tau = lofo_tau(lp_tab, flies)
    scr_mae, scr_tau = lofo_tau(scr_tab, flies)

    raw_mae = {s: scored_mae(pred_raw[s], data[s]["meas"], data[s]["rich"], data[s]["poor"]) for s in flies}
    ff_mae = {s: scored_mae(pred_ff[s], data[s]["meas"], data[s]["rich"], data[s]["poor"]) for s in flies}
    db_mae = {}
    for s in flies:
        meas = data[s]["meas"]; rich = data[s]["rich"]; poor = data[s]["poor"]
        c = np.angle(np.mean(np.exp(1j * meas[rich & np.isfinite(meas)])))
        m = poor & np.isfinite(meas)
        db_mae[s] = circ_mae(np.full(m.sum(), c), meas[m])

    variants = {"real_recurrent": rec_mae, "raw_cue": raw_mae, "feedforward_only": ff_mae,
                "scrambled_recurrence": scr_mae, "lowpass_cue": lp_mae, "drive_blind": db_mae}

    def arr(dic): return np.array([dic[s] for s in flies])
    results = {"n_flies": len(flies), "flies": flies, "ring_uniformity": con["ringscore"],
               "connectome": {k: con[k] for k in ("n_epg", "n_er", "er_anchored")},
               "params_fixed": {"g_rec": rm.G_REC, "g_er": rm.G_ER, "b_tonic": rm.B_TONIC,
                                "A_norm": rm.A_NORM, "kappa": rm.KAPPA, "dt_sub": rm.DT_SUB},
               "tau_sweep_s": TAUS, "V_HI": V_HI, "V_LO": V_LO,
               "cue_poor_frames_per_fly": {"median": int(np.median(poorN)),
                                           "min": min(poorN), "max": max(poorN)},
               "summary_mae_deg": {}, "paired_vs_real": {}, "tau_selected": {}}
    for name, dic in variants.items():
        m, lo, hi = boot_ci(arr(dic))
        results["summary_mae_deg"][name] = {"mean": round(m, 2), "ci95": [round(lo, 2), round(hi, 2)]}
    for name in ("real_recurrent", "scrambled_recurrence", "lowpass_cue"):
        sel = {"real_recurrent": rec_tau, "scrambled_recurrence": scr_tau, "lowpass_cue": lp_tau}[name]
        vals = list(sel.values())
        results["tau_selected"][name] = {"median": float(np.median(vals)),
                                         "values": [round(x, 3) for x in vals]}
    # paired gaps: (null - real); >0 & CI>0 => real better
    realv = arr(rec_mae)
    for name in ("raw_cue", "feedforward_only", "scrambled_recurrence", "lowpass_cue", "drive_blind"):
        g = arr(variants[name]) - realv
        m, lo, hi = boot_paired(g)
        results["paired_vs_real"][f"{name}_minus_real"] = {
            "mean": round(m, 2), "ci95": [round(lo, 2), round(hi, 2)], "real_better": bool(lo > 0)}

    # ---- the breakthrough comparison stated plainly ----
    g = arr(raw_mae) - realv
    m, lo, hi = boot_paired(g)
    results["BREAKTHROUGH_raw_minus_real"] = {
        "mean": round(m, 2), "ci95": [round(lo, 2), round(hi, 2)],
        "recurrent_beats_raw_cue_on_cue_poor": bool(lo > 0)}

    # ================= dynamics signatures =================
    # (1) empirical cue->bump lag on cue-poor frames (registered measured vs cue shifted by L)
    lags = []; lagbenefit = []
    for s in flies:
        meas = data[s]["meas"]; phi = data[s]["phi"]; rich = data[s]["rich"]; poor = data[s]["poor"]
        sg, off = register(meas, phi, rich)        # align measured to cue on rich
        mr = np.angle(np.exp(1j * (sg * meas + off)))
        idx = np.where(poor)[0]
        base = circ_mae(mr[idx], phi[idx])
        errs = []
        for L in range(0, 9):
            ii = idx[idx >= L]
            errs.append(circ_mae(mr[ii], phi[ii - L]))
        L = int(np.argmin(errs))
        lags.append(L); lagbenefit.append(base - errs[L])
    results["dynamics_lag"] = {
        "median_lag_frames": float(np.median(lags)),
        "median_lag_ms": round(float(np.median(lags)) / RATE * 1000, 0),
        "mean_lag_benefit_deg": round(float(np.mean(lagbenefit)), 2),
        "interpretation": "measured bump LAGS the instantaneous cue on cue-poor frames; "
                          "lag>0 and benefit>0 => dynamics (inertia/indicator) matter there."}

    # (2) velocity-lag: regress wrapped(registered_measured - cue) on signed cue velocity
    slopes = []
    for s in flies:
        meas = data[s]["meas"]; phi = data[s]["phi"]; rich = data[s]["rich"]; poor = data[s]["poor"]
        sg, off = register(meas, phi, rich)
        mr = np.angle(np.exp(1j * (sg * meas + off)))
        dsig = np.concatenate([[0.0], np.angle(np.exp(1j * np.diff(phi)))]) * RATE  # signed vel
        resid = np.angle(np.exp(1j * (mr - phi)))
        m = poor & np.isfinite(resid)
        if m.sum() > 20 and np.std(dsig[m]) > 1e-6:
            b = np.polyfit(dsig[m], resid[m], 1)[0]
            slopes.append(b)
    results["dynamics_velocity_lag_slope_s"] = {
        "mean": round(float(np.mean(slopes)), 4),
        "note": "slope of (measured_bump - cue) vs cue angular velocity; sign = -lag(s); "
                "nonzero => bump phase lags cue proportional to speed (ring-attractor inertia)."}

    results["runtime_s"] = round(time.time() - t0, 1)
    out = os.path.join(os.path.dirname(__file__), "results.json")
    json.dump(results, open(out, "w"), indent=2)

    print("\n=== cue-poor held-out MAE (deg; lower=better; chance 90) ===")
    for name in variants:
        r = results["summary_mae_deg"][name]
        print(f"  {name:22s} {r['mean']:5.1f}  CI95[{r['ci95'][0]:.1f},{r['ci95'][1]:.1f}]")
    print("\n=== paired gaps (null - real_recurrent; >0 CI>0 => recurrence better) ===")
    for k, g in results["paired_vs_real"].items():
        print(f"  {k:34s} {g['mean']:+5.1f} CI95[{g['ci95'][0]:+.1f},{g['ci95'][1]:+.1f}]"
              f"  {'REAL-BETTER' if g['real_better'] else ''}")
    b = results["BREAKTHROUGH_raw_minus_real"]
    print(f"\n[BREAKTHROUGH] raw_cue - real_recurrent = {b['mean']:+.1f} "
          f"CI95[{b['ci95'][0]:+.1f},{b['ci95'][1]:+.1f}] -> recurrent beats raw cue on "
          f"cue-poor: {b['recurrent_beats_raw_cue_on_cue_poor']}")
    dl = results["dynamics_lag"]
    print(f"[dynamics] bump lag {dl['median_lag_frames']:.0f}f ({dl['median_lag_ms']:.0f}ms); "
          f"lag benefit {dl['mean_lag_benefit_deg']:.1f} deg; "
          f"vel-lag slope {results['dynamics_velocity_lag_slope_s']['mean']:+.3f} s")
    print(f"[tau] selected median: real={results['tau_selected']['real_recurrent']['median']}  "
          f"lowpass={results['tau_selected']['lowpass_cue']['median']}")
    print(f"\n[done] {results['runtime_s']}s -> {out}")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
