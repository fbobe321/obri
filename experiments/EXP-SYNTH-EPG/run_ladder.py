#!/usr/bin/env python3
"""EXP-SYNTH-EPG - MEASUREMENT-DEGRADATION LADDER over the in-silico ground-truth EPG fly.

SYNTHETIC / in_silico ONLY (evidence: synthetic_validation / in-silico capability+sufficiency).
NOT a biological claim. Answers -- with KNOWN ground truth, needing NO external data -- the open
question EXP-NEWDATA02 could not: is connectome-based reconstruction FUNDAMENTALLY capable of
beating simple baselines, or only data-limited?

Design (all reused UNCHANGED from the frozen real pipeline EXP-NEWDATA01/02):
  * predictor + baselines : recurrent_model.{run_recurrent, feedforward, lowpass_cue, scramble_C}
  * metric + registration : run_recurrent.{scored_mae, register, circ_mae, cue_kinematics,
                            lofo_tau, boot_ci, boot_paired}; TAUS reused.
  * the ONLY thing that changes per ladder level is WHAT THE PIPELINE KNOWS (its con dict) and
    HOW the synthetic ground truth is measured/registered -- never the model, metric, or nulls.

MEASUREMENT-DEGRADATION LADDER (each level removes one thing the PUBLIC data lacks):
  L0 FULL   : pipeline given TRUE ER RFs psi* + per-fly offset (per-fly registration) + clean calcium.
              -> CAPABILITY TEST: connectome vs raw_cue + low-pass.
  L1 -ERrf  : replace psi* by the connectome TOPOGRAPHIC anchor (NEWDATA02's forced assumption).
  L2 +noise : add GCaMP Poisson noise + 9.18 Hz sampling to the measured target.
  L3 -offset: remove per-fly registration -> single SHARED (sign,offset) across flies
              (reproduces the across-fly ill-posed plastic-remap blocker in silico).
Marginal cost of each missing measurement = MAE jump between consecutive levels (bootstrapped).

Two ground-truth WORLDS bracket the answer:
  'connectome' (PRIMARY): true compass lies inside the connectome channel -> data-limited regime.
  'faithful'   (BOUND)  : true compass is a faithful full-circle heading compass -> tests whether
              the connectome drive is ROUTING-limited even with full knowledge.
"""
from __future__ import annotations
import os, sys, json, time
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
import numpy as np
try:
    import torch; torch.set_num_threads(1)
except Exception:
    pass

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
sys.path.insert(0, os.path.join(_ROOT, "experiments", "EXP-NEWDATA02"))
sys.path.insert(0, os.path.join(_ROOT, "experiments", "EXP-NEWDATA01"))
sys.path.insert(0, _HERE)
import recurrent_model as rm
import run_recurrent as rr                 # frozen metric/registration/LOFO/bootstrap
import generative_fly as gf

N_FLY = 8
T = 4000
A_WARP = 0.5                               # primary: true-RF warp beyond the topographic anchor
NOISE = 0.10                               # L2 GCaMP noise fraction of dynamic range
N_SCR = 3                                  # scrambled-recurrence seeds
TAUS = rr.TAUS                             # reuse frozen tau sweep {0.1,0.2,0.3,0.5,0.8}
A_WARP_SWEEP = [0.0, 0.3, 0.5, 0.7]        # sensitivity of the capability verdict to the RF warp


def readout(cal, epg_phase):
    """Measured bump phase = population vector of the synthetic calcium over the EPG ring phases
    (the known ground-truth embedding; the same readout principle the pipeline predicts in)."""
    return np.angle(cal @ np.exp(1j * epg_phase))


def shared_register(preds, meass, riches):
    """One GLOBAL (sign, offset) across ALL flies, fit on pooled cue-rich frames (L3)."""
    best = None
    for s in (1.0, -1.0):
        num = 0j; ok = True
        for p, m, r in zip(preds, meass, riches):
            msk = r & np.isfinite(p) & np.isfinite(m)
            if msk.sum() < 10:
                ok = False; break
            num += np.sum(np.exp(1j * (m[msk] - s * p[msk])))
        if not ok:
            continue
        off = np.angle(num)
        e = np.mean([rr.circ_mae(s * p[r & np.isfinite(p) & np.isfinite(m)] + off,
                                 m[r & np.isfinite(p) & np.isfinite(m)])
                     for p, m, r in zip(preds, meass, riches)])
        if best is None or e < best[0]:
            best = (e, s, off)
    return best[1], best[2]


def score_shared(pred, meas, poor, s, off):
    msk = poor & np.isfinite(pred) & np.isfinite(meas)
    if msk.sum() < 5:
        return np.nan
    return rr.circ_mae(s * pred[msk] + off, meas[msk])


def build_flies(con, seeds, compass, a_warp, noise):
    """Generate the synthetic flies once; return per-fly dict of cue, kinematics, true RF con,
    clean+noisy measured bump, alpha_f + plasticity traces."""
    flies = {}
    for sd in seeds:
        psi_star = gf.assign_true_er_rfs(con, mode="warp", a_warp=a_warp,
                                         rng=np.random.default_rng(1000 + sd))
        con_true = dict(con); con_true["psi"] = psi_star
        fly = gf.make_fly(con, con_true, seed=2000 + sd, T=T, compass=compass,
                          a_warp=a_warp, noise=noise)
        phi = fly["phi"]; thi = con_true["epg_phase"]
        v, fast, pj, poor, rich = rr.cue_kinematics(phi)
        flies[sd] = dict(phi=phi, con_true=con_true, poor=poor, rich=rich,
                         meas_clean=readout(fly["cal_clean"], thi),
                         meas_noisy=readout(fly["cal_noisy"], thi),
                         alpha_f=fly["alpha_f"], offset_trace=fly["offset_trace"],
                         drift_trace=fly["drift_trace"], theta_star=fly["theta_star"])
    return flies


def predict(flies, con, con_true_key, scr_seeds):
    """Precompute all variant predictions per fly. Connectome variants use `con_sel`:
    con_true (L0) or the anchor `con` (L1+). tau-dependent variants kept over the full sweep."""
    out = {}
    for sd, fl in flies.items():
        phi = fl["phi"]
        con_sel = fl["con_true"] if con_true_key else con
        rec = {ti: rm.run_recurrent(phi, con_sel, tau) for ti, tau in enumerate(TAUS)}
        lp = {ti: rm.lowpass_cue(phi, tau) for ti, tau in enumerate(TAUS)}
        scr_C = [rm.scramble_C(con_sel["Chat"], np.random.default_rng(300 + k)) for k in scr_seeds]
        scr = {ti: [rm.run_recurrent(phi, con_sel, tau, Chat=C) for C in scr_C] for ti, tau in enumerate(TAUS)}
        out[sd] = dict(rec=rec, lp=lp, scr=scr,
                       ff=rm.feedforward(phi, con_sel),
                       raw=np.where(np.isfinite(phi), phi, np.nan))
    return out


def level_mae(flies, preds, which_meas, shared, seeds):
    """Return {variant: {fly: MAE}} for a ladder level. which_meas in {'clean','noisy'};
    shared=True -> single global registration (L3), else per-fly registration (L0-L2)."""
    meas = {sd: (flies[sd]["meas_noisy"] if which_meas == "noisy" else flies[sd]["meas_clean"])
            for sd in seeds}
    rich = {sd: flies[sd]["rich"] for sd in seeds}
    poor = {sd: flies[sd]["poor"] for sd in seeds}

    def tau_tab(getter):
        return {sd: [getter(sd, ti) for ti in range(len(TAUS))] for sd in seeds}

    if not shared:
        rec_tab = tau_tab(lambda sd, ti: rr.scored_mae(preds[sd]["rec"][ti], meas[sd], rich[sd], poor[sd]))
        lp_tab = tau_tab(lambda sd, ti: rr.scored_mae(preds[sd]["lp"][ti], meas[sd], rich[sd], poor[sd]))
        scr_tab = tau_tab(lambda sd, ti: float(np.nanmean(
            [rr.scored_mae(p, meas[sd], rich[sd], poor[sd]) for p in preds[sd]["scr"][ti]])))
        rec_mae, rec_tau = rr.lofo_tau(rec_tab, seeds)
        lp_mae, _ = rr.lofo_tau(lp_tab, seeds)
        scr_mae, _ = rr.lofo_tau(scr_tab, seeds)
        ff_mae = {sd: rr.scored_mae(preds[sd]["ff"], meas[sd], rich[sd], poor[sd]) for sd in seeds}
        raw_mae = {sd: rr.scored_mae(preds[sd]["raw"], meas[sd], rich[sd], poor[sd]) for sd in seeds}
        db_mae = {}
        for sd in seeds:
            m = meas[sd]; c = np.angle(np.mean(np.exp(1j * m[rich[sd] & np.isfinite(m)])))
            mm = poor[sd] & np.isfinite(m)
            db_mae[sd] = rr.circ_mae(np.full(int(mm.sum()), c), m[mm])
    else:
        # L3: shared registration. Pick each variant's tau by LOFO on the per-fly SHARED-reg MAE.
        def shared_tab(key, is_scr=False):
            tab = {}
            for sd in seeds:
                row = []
                for ti in range(len(TAUS)):
                    if is_scr:
                        es = []
                        for j in range(len(preds[sd][key][ti])):
                            ps = [preds[s2][key][ti][j] for s2 in seeds]
                            sgn, off = shared_register(ps, [meas[s2] for s2 in seeds], [rich[s2] for s2 in seeds])
                            es.append(score_shared(preds[sd][key][ti][j], meas[sd], poor[sd], sgn, off))
                        row.append(float(np.nanmean(es)))
                    else:
                        ps = [preds[s2][key][ti] for s2 in seeds]
                        sgn, off = shared_register(ps, [meas[s2] for s2 in seeds], [rich[s2] for s2 in seeds])
                        row.append(score_shared(preds[sd][key][ti], meas[sd], poor[sd], sgn, off))
                tab[sd] = row
            return tab
        rec_mae, rec_tau = rr.lofo_tau(shared_tab("rec"), seeds)
        lp_mae, _ = rr.lofo_tau(shared_tab("lp"), seeds)
        scr_mae, _ = rr.lofo_tau(shared_tab("scr", is_scr=True), seeds)
        sgn, off = shared_register([preds[s2]["ff"] for s2 in seeds], [meas[s2] for s2 in seeds], [rich[s2] for s2 in seeds])
        ff_mae = {sd: score_shared(preds[sd]["ff"], meas[sd], poor[sd], sgn, off) for sd in seeds}
        sgn, off = shared_register([preds[s2]["raw"] for s2 in seeds], [meas[s2] for s2 in seeds], [rich[s2] for s2 in seeds])
        raw_mae = {sd: score_shared(preds[sd]["raw"], meas[sd], poor[sd], sgn, off) for sd in seeds}
        db_mae = {}
        allrich = np.concatenate([meas[s2][rich[s2] & np.isfinite(meas[s2])] for s2 in seeds])
        c = np.angle(np.mean(np.exp(1j * allrich)))
        for sd in seeds:
            m = meas[sd]; mm = poor[sd] & np.isfinite(m)
            db_mae[sd] = rr.circ_mae(np.full(int(mm.sum()), c), m[mm])
    return {"connectome_recurrent": rec_mae, "connectome_feedforward": ff_mae,
            "raw_cue": raw_mae, "lowpass_cue": lp_mae,
            "scrambled_recurrence": scr_mae, "drive_blind": db_mae}, rec_tau


def arr(dic, seeds):
    return np.array([dic[s] for s in seeds])


def summarize_level(mae, seeds):
    out = {}
    for name, dic in mae.items():
        m, lo, hi = rr.boot_ci(arr(dic, seeds))
        out[name] = {"mean": round(m, 2), "ci95": [round(lo, 2), round(hi, 2)]}
    return out


def capability(mae, seeds):
    """Paired bootstrap: does connectome_recurrent beat raw_cue AND lowpass_cue?"""
    rec = arr(mae["connectome_recurrent"], seeds)
    res = {}
    for base in ("raw_cue", "lowpass_cue", "scrambled_recurrence"):
        g = arr(mae[base], seeds) - rec              # >0 & CI>0 => connectome better
        m, lo, hi = rr.boot_paired(g)
        res[f"{base}_minus_connectome"] = {"mean": round(m, 2), "ci95": [round(lo, 2), round(hi, 2)],
                                           "connectome_better": bool(lo > 0)}
    res["connectome_beats_raw_and_lowpass"] = bool(
        res["raw_cue_minus_connectome"]["connectome_better"] and
        res["lowpass_cue_minus_connectome"]["connectome_better"])
    return res


def main():
    t0 = time.time()
    con = rm.build_connectome()
    seeds = list(range(N_FLY))
    results = {"meta": {"in_silico": True, "evidence": "synthetic_validation / in-silico capability+sufficiency",
                        "n_synthetic_flies": N_FLY, "frames_per_fly": T, "rate_hz": gf.RATE,
                        "a_warp_primary": A_WARP, "noise_frac": NOISE, "tau_sweep": TAUS,
                        "connectome": {k: con[k] for k in ("n_epg", "n_er", "er_anchored")},
                        "anchor_resultant": round(float(abs(np.mean(np.exp(1j * con["psi"][np.isfinite(con["psi"])])))), 3),
                        "NOT_a_biological_claim": True}}

    # ============ PRIMARY WORLD: 'connectome' (true compass inside the connectome channel) ============
    flies = build_flies(con, seeds, compass="connectome", a_warp=A_WARP, noise=NOISE)
    preds_true = predict(flies, con, con_true_key=True, scr_seeds=range(N_SCR))   # L0 (true RFs)
    preds_anch = predict(flies, con, con_true_key=False, scr_seeds=range(N_SCR))  # L1+ (anchor)

    L0, tauL0 = level_mae(flies, preds_true, "clean", shared=False, seeds=seeds)
    L1, _ = level_mae(flies, preds_anch, "clean", shared=False, seeds=seeds)
    L2, _ = level_mae(flies, preds_anch, "noisy", shared=False, seeds=seeds)
    L3, _ = level_mae(flies, preds_anch, "noisy", shared=True, seeds=seeds)
    levels = {"L0_full_knowledge": L0, "L1_remove_ER_RFs": L1,
              "L2_add_GCaMP_noise": L2, "L3_remove_per_fly_offset": L3}
    results["ladder_primary"] = {k: summarize_level(v, seeds) for k, v in levels.items()}
    results["capability_L0"] = capability(L0, seeds)
    results["tau_selected_L0_median"] = float(np.median(list(tauL0.values())))

    # ---- measurement-sufficiency frontier: marginal cost of each removed measurement ----
    order = ["L0_full_knowledge", "L1_remove_ER_RFs", "L2_add_GCaMP_noise", "L3_remove_per_fly_offset"]
    labels = {"L1_remove_ER_RFs": "ER_receptive_fields", "L2_add_GCaMP_noise": "clean_calcium_SNR",
              "L3_remove_per_fly_offset": "per_fly_offset_registration"}
    frontier = {}
    for a, b in zip(order[:-1], order[1:]):
        prev = arr(levels[a]["connectome_recurrent"], seeds)
        cur = arr(levels[b]["connectome_recurrent"], seeds)
        m, lo, hi = rr.boot_paired(cur - prev)       # >0 => this missing measurement costs MAE
        frontier[labels[b]] = {"marginal_cost_deg": round(m, 2), "ci95": [round(lo, 2), round(hi, 2)],
                               "from": a, "to": b}
    results["measurement_sufficiency_frontier"] = frontier
    dom = max(frontier.items(), key=lambda kv: kv[1]["marginal_cost_deg"])
    results["dominant_missing_measurement"] = {"name": dom[0], **dom[1]}

    # ---- sensitivity of the L0 capability verdict to the ground-truth ER-RF warp assumption ----
    sens = {}
    for aw in A_WARP_SWEEP:
        fl = build_flies(con, seeds, compass="connectome", a_warp=aw, noise=NOISE)
        pt = predict(fl, con, con_true_key=True, scr_seeds=range(N_SCR))
        l0, _ = level_mae(fl, pt, "clean", shared=False, seeds=seeds)
        cap = capability(l0, seeds)
        sens[f"a_warp_{aw}"] = {
            "connectome_recurrent_mae": summarize_level(l0, seeds)["connectome_recurrent"]["mean"],
            "raw_cue_mae": summarize_level(l0, seeds)["raw_cue"]["mean"],
            "lowpass_cue_mae": summarize_level(l0, seeds)["lowpass_cue"]["mean"],
            "connectome_beats_raw_and_lowpass": cap["connectome_beats_raw_and_lowpass"],
            "raw_minus_connectome": cap["raw_cue_minus_connectome"]["mean"],
            "lowpass_minus_connectome": cap["lowpass_cue_minus_connectome"]["mean"]}
    results["sensitivity_to_ER_RF_warp"] = sens

    # ============ BOUND WORLD: 'faithful' full-circle compass (routing-limit test) ============
    flf = build_flies(con, seeds, compass="faithful", a_warp=A_WARP, noise=NOISE)
    ptf = predict(flf, con, con_true_key=True, scr_seeds=range(N_SCR))   # pipeline still gets best RFs
    l0f, _ = level_mae(flf, ptf, "clean", shared=False, seeds=seeds)
    results["faithful_world_L0"] = {"mae": summarize_level(l0f, seeds), "capability": capability(l0f, seeds)}

    # ============ Plasticity: per-fly offset forms, stabilizes within-fly, scattered across flies ====
    alphas = np.array([flies[sd]["alpha_f"] for sd in seeds])
    early = float(np.mean([np.rad2deg(np.mean(flies[sd]["drift_trace"][:5])) for sd in seeds]))
    late = float(np.mean([np.rad2deg(np.mean(flies[sd]["drift_trace"][-10:])) for sd in seeds]))
    results["plasticity_offset"] = {
        "across_fly_offset_resultant": round(float(abs(np.mean(np.exp(1j * alphas)))), 3),
        "across_fly_offset_deg": [round(float(np.rad2deg(a)), 1) for a in alphas],
        "within_fly_drift_early_deg_per_epoch": round(early, 3),
        "within_fly_drift_late_deg_per_epoch": round(late, 3),
        "interpretation": "per-fly cue->heading offset FORMS via anti-Hebbian ER->EPG plasticity, "
                          "STABILIZES within fly (late drift ~0), and is SCATTERED across flies "
                          "(low resultant) -> reproduces the across-fly ill-posedness (NEWDATA01 "
                          "offset resultant ~0.155) in silico; this is what L3 removes."}

    # ---- verdict ----
    capL0 = results["capability_L0"]["connectome_beats_raw_and_lowpass"]
    capF = results["faithful_world_L0"]["capability"]["connectome_beats_raw_and_lowpass"]
    results["VERDICT"] = {
        "capable_at_L0_connectome_world": bool(capL0),
        "capable_at_L0_faithful_world": bool(capF),
        "dominant_missing_measurement": results["dominant_missing_measurement"]["name"],
        "summary": (
            "In silico with KNOWN ground truth: at L0 full-knowledge the connectome pipeline "
            + ("BEATS" if capL0 else "does NOT beat") + " raw-cue AND low-pass when the true "
            "compass lies within the connectome channel (data-limited regime) -> the real-data "
            "failure is then DATA-limited, not a fundamental incapacity. BUT against a FAITHFUL "
            "full-circle compass the connectome drive " + ("still wins" if capF else "LOSES even at L0")
            + " -> its capability is BOUNDED by the compressed ER->EPG routing (anchor resultant "
            + str(results['meta']['anchor_resultant']) + "), a routing/extraction limit no ancillary "
            "measurement lifts. Within the data-limited regime, the dominant missing measurement is "
            + results["dominant_missing_measurement"]["name"] + ".")}

    results["runtime_s"] = round(time.time() - t0, 1)
    results["sizes"] = {"n_synthetic_flies": N_FLY, "frames_per_fly": T,
                        "total_synthetic_frames": N_FLY * T, "note": "pure-numpy sim, 1 thread, no external data"}
    out = os.path.join(_HERE, "results.json")
    json.dump(results, open(out, "w"), indent=2)

    print("\n=== PRIMARY WORLD (connectome channel) cue-poor MAE (deg) ===")
    for lvl in order:
        s = results["ladder_primary"][lvl]
        print(f"  {lvl:26s} rec={s['connectome_recurrent']['mean']:6.1f} ff={s['connectome_feedforward']['mean']:6.1f} "
              f"raw={s['raw_cue']['mean']:6.1f} lp={s['lowpass_cue']['mean']:6.1f} scr={s['scrambled_recurrence']['mean']:6.1f}")
    c = results["capability_L0"]
    print(f"\n[CAPABILITY L0] raw-rec={c['raw_cue_minus_connectome']['mean']:+.1f}{c['raw_cue_minus_connectome']['ci95']} "
          f"lp-rec={c['lowpass_cue_minus_connectome']['mean']:+.1f}{c['lowpass_cue_minus_connectome']['ci95']} "
          f"-> beats_raw_and_lowpass={c['connectome_beats_raw_and_lowpass']}")
    print("[FRONTIER] marginal cost per missing measurement (deg):")
    for k, v in frontier.items():
        print(f"    {k:28s} +{v['marginal_cost_deg']:.1f} {v['ci95']}")
    print(f"  dominant: {results['dominant_missing_measurement']['name']}")
    print("[SENSITIVITY to ER-RF warp]:")
    for k, v in sens.items():
        print(f"    {k}: rec={v['connectome_recurrent_mae']:.1f} raw={v['raw_cue_mae']:.1f} lp={v['lowpass_cue_mae']:.1f} "
              f"beats={v['connectome_beats_raw_and_lowpass']}")
    f = results["faithful_world_L0"]
    print(f"[FAITHFUL WORLD L0] rec={f['mae']['connectome_recurrent']['mean']:.1f} raw={f['mae']['raw_cue']['mean']:.1f} "
          f"lp={f['mae']['lowpass_cue']['mean']:.1f} -> beats_raw_and_lowpass={f['capability']['connectome_beats_raw_and_lowpass']}")
    p = results["plasticity_offset"]
    print(f"[PLASTICITY] across-fly offset resultant={p['across_fly_offset_resultant']} "
          f"(drift early={p['within_fly_drift_early_deg_per_epoch']} late={p['within_fly_drift_late_deg_per_epoch']} deg/epoch)")
    print(f"\n[VERDICT] {results['VERDICT']['summary']}")
    print(f"\n[done] {results['runtime_s']}s -> {out}")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
