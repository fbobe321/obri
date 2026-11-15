#!/usr/bin/env python3
"""EXP-NEWDATA01 - held-out biological ACTIVITY prediction: does the FlyWire ER->EPG
connectome predict measured EPG bump phase from the labeled visual cue, above nulls?

Protocol (pre-committed, SPEC.md):
  * Forward model (FIXED, connectome-only, no calcium fit): theta_hat(t) = phase, over the
    connectome EPG ring embedding, of the ER->EPG cue-input landscape at cue azimuth phi(t).
    (Feedforward connectome model: zero dynamical free parameters. A recurrent ring-attractor
    variant is in forward_model.RingModel; the feedforward map is the primary, most-constrained
    predictor.)
  * Measured target: bump phase = angle of the k=2 spatial Fourier harmonic across the PB-midline
    ROIs (k=2 determined CUE-BLIND as the dominant spatial harmonic in every fly; the PB two-bump
    structure). Ordering-aware via the PB-midline ROI order; needs NO per-glomerulus label.
  * Held-out: LEAVE-ONE-FLY-OUT. The ONLY free quantities are a single global circular
    (offset, handedness) registering model phase to measured phase, calibrated on the OTHER flies
    and applied to the held-out fly. Granted equally to every null.
  * Nulls: (a) scrambled ER->EPG routing (degree-preserved; ER azimuth anchors psi_j FIXED from
    the real connectome); (b) scrambled ALL subcircuit edges; (c) shuffled cue; (d) drive-blind
    (train-mean constant phase). Reference: raw-cue passthrough (theta_hat = phi).
  * Bootstrap CIs across flies on per-fly held-out MAE and on paired (null - real) gaps.

Honest caveats (also in the doc): R2-R3 / different individual than the connectome (never R4);
visual->central-complex, NOT taste->SEZ and NOT mushroom-body plasticity; fixed forward model;
ER azimuth anchor = connectome target phase (topographic assumption; public data lacks ER RFs);
shortest sessions used (bounded compute). A NEGATIVE is a valid, preserved outcome.
"""
from __future__ import annotations
import os, sys, json, time
import numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import connectome_ring as cr
import forward_model as fm

RNG0 = 20
K_HARMONIC = 2          # cue-blind dominant PB-midline spatial harmonic (verified all flies)
KAPPA = 2.0             # ER tuning width (fixed a priori)
N_SEED = 20             # scramble/shuffle null seeds
N_BOOT = 2000


# ---------- measured bump phase ----------
def measured_phase(roi, k=K_HARMONIC):
    X = roi - np.nanmean(roi, 0)
    F = np.fft.rfft(np.nan_to_num(X), axis=1)
    kk = min(k, F.shape[1] - 1)
    return np.angle(F[:, kk]), np.abs(F[:, kk])


# ---------- forward model phase (feedforward connectome; vectorized over time) ----------
def model_phase(phi, W_er, psi, ez, kappa=KAPPA):
    v = np.isfinite(psi)
    fin = np.isfinite(phi)
    th = np.full(len(phi), np.nan)
    if not fin.any():
        return th
    pv = phi[fin]                                   # (Tf,)
    # ER cue-evoked activity: (Tf, n_er_valid)
    dphi = np.angle(np.exp(1j * (psi[v][None, :] - pv[:, None])))
    u = np.exp(kappa * np.cos(dphi)) / np.exp(kappa)
    drive = u @ W_er[:, v].T                         # (Tf, n_epg) input landscape over EPG ring
    z = drive @ ez                                   # (Tf,) complex population vector
    th[fin] = np.angle(z)
    return th


# ---------- registration + scoring ----------
def _circ_mae(a, b):
    return float(np.mean(np.abs(np.angle(np.exp(1j * (a - b))))) * 180 / np.pi)


def calibrate(th_train, meas_train):
    """Best (offset, sign) over pooled train pairs; gain fixed=1."""
    best = None
    for s in (1.0, -1.0):
        off = np.angle(np.mean(np.exp(1j * (meas_train - s * th_train))))
        e = _circ_mae(s * th_train + off, meas_train)
        if best is None or e < best[0]:
            best = (e, s, off)
    return best[1], best[2]


def lofo(per_fly_model, per_fly_meas, per_fly_w=None):
    """Leave-one-fly-out held-out MAE per fly, shared (offset,sign) from the others."""
    subs = list(per_fly_model.keys())
    out = {}
    for held in subs:
        th_tr = np.concatenate([per_fly_model[s] for s in subs if s != held])
        me_tr = np.concatenate([per_fly_meas[s] for s in subs if s != held])
        m = np.isfinite(th_tr) & np.isfinite(me_tr)
        s, off = calibrate(th_tr[m], me_tr[m])
        th, me = per_fly_model[held], per_fly_meas[held]
        mm = np.isfinite(th) & np.isfinite(me)
        if per_fly_w is None:
            out[held] = _circ_mae(s * th[mm] + off, me[mm])
        else:
            w = per_fly_w[held][mm]
            err = np.abs(np.angle(np.exp(1j * (s * th[mm] + off - me[mm])))) * 180 / np.pi
            out[held] = float(np.sum(w * err) / (w.sum() + 1e-9))
    return out


def boot_ci(vals, n=N_BOOT, seed=0):
    rng = np.random.default_rng(seed)
    v = np.asarray(vals); idx = np.arange(len(v))
    bs = [np.mean(v[rng.choice(idx, len(v), replace=True)]) for _ in range(n)]
    return float(np.mean(v)), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def boot_paired(diff, n=N_BOOT, seed=0):
    rng = np.random.default_rng(seed)
    d = np.asarray(diff); idx = np.arange(len(d))
    bs = [np.mean(d[rng.choice(idx, len(d), replace=True)]) for _ in range(n)]
    return float(np.mean(d)), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def circ_corr(a, b):
    """Jammalamadaka circular correlation coefficient."""
    am = np.angle(np.mean(np.exp(1j * a))); bm = np.angle(np.mean(np.exp(1j * b)))
    sa = np.sin(a - am); sb = np.sin(b - bm)
    return float(np.sum(sa * sb) / (np.sqrt(np.sum(sa**2) * np.sum(sb**2)) + 1e-12))


def within_fly_2fold(th, me):
    """Per-fly held-out-TIMEPOINTS score with per-fly (offset,sign) absorbing the
    unregistered PB-midline frame. Calibrate on odd timepoints -> test on even, and
    vice-versa; return aligned held-out MAE (deg) and circular correlation."""
    m = np.isfinite(th) & np.isfinite(me)
    idx = np.where(m)[0]
    if len(idx) < 20:
        return np.nan, np.nan
    folds = [(idx[0::2], idx[1::2]), (idx[1::2], idx[0::2])]
    maes, preds, meass = [], [], []
    for tr, te in folds:
        s, off = calibrate(th[tr], me[tr])
        maes.append(_circ_mae(s * th[te] + off, me[te]))
        preds.append(s * th[te] + off); meass.append(me[te])
    return float(np.mean(maes)), circ_corr(np.concatenate(preds), np.concatenate(meass))


def main():
    t0 = time.time()
    # ---- connectome (fixed) ----
    allsub = cr.load_subcircuit()
    ids, idx, Wsigned, W, sign = cr.build_matrix(allsub)
    epg_i, epg_phase, ringscore = cr.epg_ring_phase(allsub, W)
    grp = allsub["grp"].to_numpy(); er_i = np.where(grp == "ER")[0]
    W_er = W[np.ix_(epg_i, er_i)]
    psi = fm.er_azimuth_anchor(W, epg_i, epg_phase, er_i)
    ez = np.exp(1j * epg_phase)

    # ---- connectome STRUCTURAL validation (unfitted; sanity that the ring is real) ----
    C_epg = cr.effective_epg_coupling(allsub, W, sign, epg_i)
    dphi = np.angle(np.exp(1j * (epg_phase[:, None] - epg_phase[None, :])))
    local = float(np.mean(C_epg[np.abs(dphi) < np.pi / 8]))
    distal = float(np.mean(C_epg[np.abs(dphi) > 7 * np.pi / 8]))
    # feedforward cue-tracking of the real vs scrambled ER routing (ramp cue, no data)
    ramp = np.linspace(0, 6 * np.pi, 300) % (2 * np.pi)
    th_r = model_phase(ramp, W_er, psi, ez)
    def _trk(th):
        return min(_circ_mae(s * th + np.angle(np.mean(np.exp(1j * (ramp - s * th)))), ramp)
                   for s in (1.0, -1.0))
    trk_real = _trk(th_r)
    trk_scr = []
    for seed in range(N_SEED):
        Wer_s = fm.degree_preserved_permute(W_er, np.random.default_rng(seed))
        trk_scr.append(_trk(model_phase(ramp, Wer_s, psi, ez)))
    struct = {"mexhat_local_coupling": local, "mexhat_distal_coupling": distal,
              "mexhat_is_ring": bool(local > 0 and distal < 0),
              "feedforward_track_real_mae_deg": round(trk_real, 1),
              "feedforward_track_scrambled_mae_deg": [round(float(np.mean(trk_scr)), 1),
                                                      round(float(np.std(trk_scr)), 1)]}

    # ---- data ----
    d = np.load("/tmp/newdata01_cache.npz")
    subs = sorted(set(k.split("__")[0] for k in d.files))
    meas = {}; measamp = {}; cues = {}
    for s in subs:
        roi = d[f"{s}__roi"]; cue = d[f"{s}__cue"]
        mp, ma = measured_phase(roi)
        meas[s] = mp; measamp[s] = ma; cues[s] = cue
    print(f"[data] {len(subs)} flies; EPG ring uniformity score {ringscore:.3f}")

    # ---- model phases per fly ----
    real = {s: model_phase(cues[s], W_er, psi, ez) for s in subs}
    rawcue = {s: np.where(np.isfinite(cues[s]), cues[s], np.nan) for s in subs}

    def scramble_set(kind):
        res = {s: [] for s in subs}
        for seed in range(N_SEED):
            rng = np.random.default_rng(1000 + seed)
            if kind == "er":
                Wer_s = fm.degree_preserved_permute(W_er, rng)
                for s in subs:
                    res[s].append(model_phase(cues[s], Wer_s, psi, ez))
            elif kind == "cue":
                for s in subs:
                    c = cues[s].copy(); fin = np.where(np.isfinite(c))[0]
                    c[fin] = c[rng.permutation(fin)]
                    res[s].append(model_phase(c, W_er, psi, ez))
        return res

    print("[run] real + scramble-ER + shuffled-cue ...")
    scr_er = scramble_set("er")
    scr_cue = scramble_set("cue")

    # ---- LOFO scoring ----
    def score_variant(per_fly):
        return lofo(per_fly, meas)

    real_mae = score_variant(real)
    rawcue_mae = score_variant(rawcue)
    # null: average per-fly MAE across seeds
    def avg_seed_mae(seed_dict):
        per = {s: [] for s in subs}
        for seed in range(N_SEED):
            pf = {s: seed_dict[s][seed] for s in subs}
            mae = lofo(pf, meas)
            for s in subs: per[s].append(mae[s])
        return {s: float(np.mean(per[s])) for s in subs}, per
    scrER_mae, scrER_all = avg_seed_mae(scr_er)
    scrCUE_mae, scrCUE_all = avg_seed_mae(scr_cue)
    # drive-blind: predict train-mean phase (constant) per held-out fly
    db = {}
    for held in subs:
        me_tr = np.concatenate([meas[s] for s in subs if s != held])
        c = np.angle(np.mean(np.exp(1j * me_tr[np.isfinite(me_tr)])))
        mm = np.isfinite(meas[held])
        db[held] = _circ_mae(np.full(mm.sum(), c), meas[held][mm])

    subs_l = list(subs)
    def arr(dic): return np.array([dic[s] for s in subs_l])
    real_v, scrER_v, scrCUE_v, db_v, raw_v = (arr(real_mae), arr(scrER_mae),
                                              arr(scrCUE_mae), arr(db), arr(rawcue_mae))

    results = {
        "n_flies": len(subs), "flies": subs_l,
        "harmonic_k": K_HARMONIC, "ring_uniformity_score": float(ringscore),
        "connectome": {"n_epg": int(len(epg_i)), "n_er": int(len(er_i)),
                       "er_anchored": int(np.isfinite(psi).sum())},
        "structural_validation": struct,
        "per_fly_mae_deg": {
            "real_connectome": real_mae, "scrambled_ER": scrER_mae,
            "shuffled_cue": scrCUE_mae, "drive_blind": db, "raw_cue_reference": rawcue_mae},
        "summary_mae_deg": {}, "paired_gaps_deg": {}, "chance_deg": 90.0,
    }
    for name, v in [("real_connectome", real_v), ("scrambled_ER", scrER_v),
                    ("shuffled_cue", scrCUE_v), ("drive_blind", db_v),
                    ("raw_cue_reference", raw_v)]:
        m, lo, hi = boot_ci(v)
        results["summary_mae_deg"][name] = {"mean": m, "ci95": [lo, hi]}
    for name, v in [("scrambled_ER", scrER_v), ("shuffled_cue", scrCUE_v),
                    ("drive_blind", db_v)]:
        m, lo, hi = boot_paired(v - real_v)   # null - real; >0 and CI>0 => real better
        results["paired_gaps_deg"][f"{name}_minus_real"] = {
            "mean": m, "ci95": [lo, hi], "real_better": bool(lo > 0)}
    # raw-cue vs real (is connectome routing better/worse than trivial passthrough?)
    m, lo, hi = boot_paired(raw_v - real_v)
    results["paired_gaps_deg"]["raw_cue_minus_real"] = {"mean": m, "ci95": [lo, hi]}

    # ---- cross-fly frame registration diagnostic (the blocker) ----
    foffs, fsigns = [], []
    for s in subs:
        mm = np.isfinite(cues[s]) & np.isfinite(meas[s])
        sg, off = calibrate(cues[s][mm], meas[s][mm])
        foffs.append(off); fsigns.append(sg)
    results["cross_fly_frame"] = {
        "per_fly_offset_resultant_len": float(abs(np.mean(np.exp(1j * np.array(foffs))))),
        "note": ("per-fly cue->measured offsets are ~uniform (resultant ~0) and handedness "
                 "splits => the public PB-midline ROI frame is NOT co-registered across flies; "
                 "a strict across-fly absolute-phase leave-one-fly-out test is data-blocked."),
        "handedness_split": {str(int(x)): int((np.array(fsigns) == x).sum()) for x in set(fsigns)},
    }

    # ---- WITHIN-FLY held-out-timepoints (isolates connectome routing from the frame blocker) ----
    def within_variant(per_fly):
        mae, cc = {}, {}
        for s in subs:
            m, c = within_fly_2fold(per_fly[s], meas[s])
            mae[s] = m; cc[s] = c
        return mae, cc
    wf = {}
    wf["real_connectome"] = within_variant(real)
    wf["raw_cue_reference"] = within_variant(rawcue)
    # scramble nulls: mean over seeds per fly
    def within_null(seed_dict):
        per_mae = {s: [] for s in subs}; per_cc = {s: [] for s in subs}
        for seed in range(N_SEED):
            for s in subs:
                m, c = within_fly_2fold(seed_dict[s][seed], meas[s])
                per_mae[s].append(m); per_cc[s].append(c)
        return ({s: float(np.nanmean(per_mae[s])) for s in subs},
                {s: float(np.nanmean(per_cc[s])) for s in subs})
    wf["scrambled_ER"] = within_null(scr_er)
    wf["shuffled_cue"] = within_null(scr_cue)

    results["within_fly"] = {"mae_deg": {}, "circ_corr": {}, "paired_gaps": {}}
    def warr(name, which):
        return np.array([wf[name][which][s] for s in subs_l])
    for name in ["real_connectome", "raw_cue_reference", "scrambled_ER", "shuffled_cue"]:
        mv = warr(name, 0); cv = warr(name, 1)
        m, lo, hi = boot_ci(mv); cm, clo, chi = boot_ci(cv)
        results["within_fly"]["mae_deg"][name] = {"mean": m, "ci95": [lo, hi]}
        results["within_fly"]["circ_corr"][name] = {"mean": cm, "ci95": [clo, chi]}
    for name in ["scrambled_ER", "shuffled_cue"]:
        g = warr(name, 0) - warr("real_connectome", 0)
        m, lo, hi = boot_paired(g)
        results["within_fly"]["paired_gaps"][f"{name}_minus_real_mae"] = {
            "mean": m, "ci95": [lo, hi], "real_better": bool(lo > 0)}
    g = warr("raw_cue_reference", 0) - warr("real_connectome", 0)
    m, lo, hi = boot_paired(g)
    results["within_fly"]["paired_gaps"]["raw_cue_minus_real_mae"] = {"mean": m, "ci95": [lo, hi]}

    # ---- robustness: signal-bearing flies only (within-fly raw-cue MAE < 75 deg) ----
    rawmae = warr("raw_cue_reference", 0)
    keep = [i for i in range(len(subs_l)) if rawmae[i] < 75.0]
    if len(keep) >= 6:
        real_k = warr("real_connectome", 0)[keep]
        scr_k = warr("scrambled_ER", 0)[keep]
        gE = scr_k - real_k
        m, lo, hi = boot_paired(gE)
        results["within_fly"]["signal_bearing_subset"] = {
            "n_flies": len(keep),
            "flies": [subs_l[i] for i in keep],
            "real_mae_mean": float(np.mean(real_k)),
            "scrambled_ER_mae_mean": float(np.mean(scr_k)),
            "scrambled_minus_real_mae": {"mean": m, "ci95": [lo, hi], "real_better": bool(lo > 0)},
        }

    results["runtime_s"] = round(time.time() - t0, 1)
    out = os.path.join(os.path.dirname(__file__), "results.json")
    json.dump(results, open(out, "w"), indent=2)

    print("\n=== held-out MAE (deg; chance 90; lower=better) ===")
    for name in ["real_connectome", "scrambled_ER", "shuffled_cue", "drive_blind", "raw_cue_reference"]:
        s = results["summary_mae_deg"][name]
        print(f"  {name:22s} {s['mean']:5.1f}  CI95[{s['ci95'][0]:.1f},{s['ci95'][1]:.1f}]")
    print("\n=== paired gaps (null - real; >0 CI-excluding-0 => real connectome better) ===")
    for k, g in results["paired_gaps_deg"].items():
        print(f"  {k:28s} {g['mean']:+5.1f}  CI95[{g['ci95'][0]:+.1f},{g['ci95'][1]:+.1f}]"
              f"  {'REAL-BETTER' if g.get('real_better') else ''}")
    print(f"\n[cross-fly frame] per-fly offset resultant = "
          f"{results['cross_fly_frame']['per_fly_offset_resultant_len']:.3f} "
          f"(~0 => ROI frame unregistered across flies => across-fly absolute test data-blocked)")
    print("\n=== WITHIN-FLY held-out-timepoints (per-fly frame; isolates connectome routing) ===")
    print("  variant                 MAE(deg)            circ_corr")
    for name in ["real_connectome", "raw_cue_reference", "scrambled_ER", "shuffled_cue"]:
        mm = results["within_fly"]["mae_deg"][name]; cc = results["within_fly"]["circ_corr"][name]
        print(f"  {name:22s} {mm['mean']:5.1f} [{mm['ci95'][0]:.1f},{mm['ci95'][1]:.1f}]   "
              f"{cc['mean']:+.3f} [{cc['ci95'][0]:+.3f},{cc['ci95'][1]:+.3f}]")
    print("  paired MAE gaps (null - real; >0 CI>0 => real connectome better):")
    for k, g in results["within_fly"]["paired_gaps"].items():
        print(f"    {k:30s} {g['mean']:+5.1f} [{g['ci95'][0]:+.1f},{g['ci95'][1]:+.1f}]"
              f"  {'REAL-BETTER' if g.get('real_better') else ''}")
    if "signal_bearing_subset" in results["within_fly"]:
        sb = results["within_fly"]["signal_bearing_subset"]
        g = sb["scrambled_minus_real_mae"]
        print(f"\n[robustness] signal-bearing flies (raw-cue MAE<75), n={sb['n_flies']}: "
              f"real {sb['real_mae_mean']:.1f} vs scrambled-ER {sb['scrambled_ER_mae_mean']:.1f}; "
              f"gap {g['mean']:+.1f} [{g['ci95'][0]:+.1f},{g['ci95'][1]:+.1f}] "
              f"{'REAL-BETTER' if g['real_better'] else ''}")
    print(f"\n[done] {results['runtime_s']}s -> {out}")
    sys.stdout.flush(); os._exit(0)


if __name__ == "__main__":
    main()
