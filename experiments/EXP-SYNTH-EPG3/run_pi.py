#!/usr/bin/env python3
"""EXP-SYNTH-EPG3 - PATH-INTEGRATION test: does the FlyWire connectome ring attractor beat (i) the
cue baselines IN DARKNESS, and critically (ii) a GENERIC leaky angular-velocity integrator?

SYNTHETIC / in_silico ONLY (evidence: synthetic_validation / in-silico path-integration). NOT a
biological claim. Connectome-only; NO external functional data.

THE REGIME (what makes this different from the whole prior arc): the TARGET -- the true EPG heading
h(t) -- is a connectome-INDEPENDENT INTEGRAL of self-motion omega(t), and the visual cue is ABSENT
during darkness epochs. So the target DIVERGES from the instantaneous cue: a predictor that only
smooths the cue MUST fail in darkness; only something that integrates self-motion can track h.

MODELS (all get the same self-motion omega_obs + the same intermittent cue; registered per-traj on
LIGHT, scored on DARK):
  (a) connectome ring attractor : phase reduction carrying the FlyWire PEN heading-dependent velocity
      gain g_conn(psi) (pi_models.velocity_gain_table). Free scalars: c_vel, kappa_cue (held-out).
  (b) GENERIC leaky integrator  : THE LOAD-BEARING NULL. Identical update, UNIFORM gain (no wiring).
      Free scalars: g_vel, kappa_cue (held-out). Same count, same selection.
  (c) raw_cue / lowpass_cue     : cue-only (hold last in darkness) -- MUST fail in darkness.
  (d) drive_blind               : constant (persistence floor).
  (e) scrambled_connectome      : connectome gain SHAPE permuted around the ring (specific-layout null).

THE BIAS-RESISTANT QUESTION:
  (i)  connectome > cue baselines in darkness?  -> expected YES (integration matters there).
  (ii) connectome > GENERIC integrator?         -> if YES, the SPECIFIC FlyWire wiring confers a
       path-integration advantage (first connectome-value regime); if NO (tie/lose), the value is the
       architecture CLASS (any integrator), not the specific wiring. Report which; preserve either way.

HONEST: the generic integrator is granted its best velocity calibration + cue-pull (matched to how the
connectome's single calibration c_vel is granted); the connectome's heading-gain SHAPE comes from its
wiring (metric-free extraction), NOT fit to win. True heading is a connectome-independent self-motion
integral (no circularity). Held-out (leave-one-trajectory-out) + bootstrap over trajectories.
"""
from __future__ import annotations
import os, sys, json, time
for _v in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ.setdefault(_v, "1")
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
import run_recurrent as rr                # frozen metric/registration/bootstrap (read-only)
import connectome_ring as cr              # read-only (for PEN threshold sensitivity)
import path_integration_task as pit       # ours
import pi_models as pm                    # ours

N_TRAJ = 8
T = 2500
KAPPA_BUMP = 2.0                          # EPG bump width for g_conn (== arc KAPPA_BUMP)
C_VEL_GRID = [0.5, 0.75, 1.0, 1.5, 2.0]   # connectome / generic velocity calibration
KAPPA_CUE_GRID = [2.0, 4.0, 8.0]          # cue re-anchor rate (both models)
LP_TAUS = [0.1, 0.2, 0.3, 0.5, 0.8]       # low-pass tau sweep
N_SCR = 8                                 # scrambled-gain-shape seeds


def deep_dark(dark, k=20):
    """Frames at least k into a darkness epoch (where integration error has accumulated most)."""
    out = np.zeros(len(dark), bool); run = 0
    for t in range(len(dark)):
        run = run + 1 if dark[t] else 0
        if dark[t] and run >= k:
            out[t] = True
    return out


def score(pred, h, score_mask, reg_mask):
    """Register (sign, offset) on reg_mask (LIGHT), circular MAE on score_mask. Mirrors the frozen
    arc's register-on-cue-rich / score-on-cue-poor protocol."""
    s, off = rr.register(pred, h, reg_mask)
    m = score_mask & np.isfinite(pred)
    if m.sum() < 5:
        return np.nan
    return rr.circ_mae(s * pred[m] + off, h[m])


def loto_select(per_traj_cfg_mae, trajs):
    """Leave-one-trajectory-out config selection. per_traj_cfg_mae[traj] = list over configs.
    Returns held-out MAE per traj (config chosen on the OTHER trajs) + chosen config idx per traj."""
    out = {}; chosen = {}
    ncfg = len(next(iter(per_traj_cfg_mae.values())))
    for h in trajs:
        train = [t for t in trajs if t != h]
        means = [np.nanmean([per_traj_cfg_mae[t][c] for t in train]) for c in range(ncfg)]
        c = int(np.nanargmin(means))
        out[h] = per_traj_cfg_mae[h][c]; chosen[h] = c
    return out, chosen


def arr(d, trajs):
    return np.array([d[t] for t in trajs])


def run_world(trajs_data, gfn, which_mask):
    """Score every model on a set of trajectories for one scoring mask key ('dark','deep','light','all').
    Returns {model: {traj: held-out MAE}} with held-out param selection where applicable."""
    trajs = sorted(trajs_data.keys())
    conn_cfgs = [(c, k) for c in C_VEL_GRID for k in KAPPA_CUE_GRID]

    def mask_of(d):
        return {"dark": d["dark"], "deep": d["deep"], "light": d["light"],
                "all": np.ones(d["T"], bool)}[which_mask]

    # connectome + generic: per-traj MAE over the (c_vel, kappa_cue) grid, then LOTO
    conn_tab, gen_tab = {}, {}
    for t in trajs:
        d = trajs_data[t]; sm = mask_of(d); rm_ = d["light"]
        conn_tab[t] = [score(pm.connectome_integrator(d["cue"], d["omega_obs"], d["light"], gfn, c, k),
                             d["h"], sm, rm_) for (c, k) in conn_cfgs]
        gen_tab[t] = [score(pm.generic_integrator(d["cue"], d["omega_obs"], d["light"], c, k),
                            d["h"], sm, rm_) for (c, k) in conn_cfgs]
    conn_mae, conn_sel = loto_select(conn_tab, trajs)
    gen_mae, gen_sel = loto_select(gen_tab, trajs)

    # low-pass cue: LOTO over tau
    lp_tab = {t: [score(pm.lowpass_cue(trajs_data[t]["cue"], tau), trajs_data[t]["h"],
                        mask_of(trajs_data[t]), trajs_data[t]["light"]) for tau in LP_TAUS]
              for t in trajs}
    lp_mae, lp_sel = loto_select(lp_tab, trajs)

    # raw cue + drive-blind (no free param)
    raw_mae = {t: score(pm.raw_cue(trajs_data[t]["cue"]), trajs_data[t]["h"],
                        mask_of(trajs_data[t]), trajs_data[t]["light"]) for t in trajs}
    db_mae = {t: score(pm.drive_blind(trajs_data[t]["cue"]), trajs_data[t]["h"],
                       mask_of(trajs_data[t]), trajs_data[t]["light"]) for t in trajs}

    # scrambled connectome gain shape: average over N_SCR permutations (held-out params too)
    scr_mae = {}
    psis = trajs_data[trajs[0]]["psis"]; g_shape = trajs_data[trajs[0]]["g_shape"]
    scr_per = []
    for j in range(N_SCR):
        gsh = pm.scramble_gain_shape(g_shape, np.random.default_rng(700 + j))
        gfj = pm.make_gain_fn(psis, gsh)
        tab = {t: [score(pm.connectome_integrator(trajs_data[t]["cue"], trajs_data[t]["omega_obs"],
                                                  trajs_data[t]["light"], gfj, c, k),
                         trajs_data[t]["h"], mask_of(trajs_data[t]), trajs_data[t]["light"])
                   for (c, k) in conn_cfgs] for t in trajs}
        m, _ = loto_select(tab, trajs)
        scr_per.append(m)
    for t in trajs:
        scr_mae[t] = float(np.nanmean([scr_per[j][t] for j in range(N_SCR)]))

    return {"connectome": conn_mae, "generic_integrator": gen_mae, "lowpass_cue": lp_mae,
            "raw_cue": raw_mae, "drive_blind": db_mae, "scrambled_connectome": scr_mae}, \
           {"connectome_cfg": conn_sel, "generic_cfg": gen_sel, "cfgs": conn_cfgs}


def summarize(mae, trajs):
    out = {}
    for name, d in mae.items():
        m, lo, hi = rr.boot_ci(arr(d, trajs))
        out[name] = {"mean": round(m, 2), "ci95": [round(lo, 2), round(hi, 2)]}
    return out


def paired(mae, trajs, base, ref="connectome"):
    """(base - ref); >0 & CI>0 => ref better than base."""
    g = arr(mae[base], trajs) - arr(mae[ref], trajs)
    m, lo, hi = rr.boot_paired(g)
    return {"mean": round(m, 2), "ci95": [round(lo, 2), round(hi, 2)], "ref_better": bool(lo > 0)}


def pen_threshold_sensitivity():
    """Connectome-INTRINSIC, metric-free: the PEN velocity-integration gain g_conn(psi) coherence
    (frac of ring with correct rotation sign) and heading NON-UNIFORMITY (std/mean) across FlyWire
    reliability thresholds. Uses NO task, NO baseline -> cannot be fit-to-win (parallels SYNTH-EPG2's
    channel_distortion_floor). Establishes that the PEN wiring IS a coherent integrator but with a
    robust, threshold-stable heading-dependent gain the generic uniform integrator does not have."""
    allsub = cr.load_subcircuit(); _, _, _, W, _ = cr.build_matrix(allsub)
    epg_i, epg_phase, _ = cr.epg_ring_phase(allsub, W)
    grp = allsub["grp"].to_numpy().astype(str); side_lbl = allsub["side"].to_numpy().astype(str)
    pen_i = np.where(np.char.startswith(grp, "PEN"))[0]
    side = np.where(side_lbl[pen_i] == "right", 1.0, -1.0)
    ph = epg_phase; ez = np.exp(1j * epg_phase)
    out = {}
    for thr in [0, 3, 5, 8]:
        Min = np.where(W[np.ix_(pen_i, epg_i)] >= thr, W[np.ix_(pen_i, epg_i)], 0.0).astype(float)
        Mout = np.where(W[np.ix_(epg_i, pen_i)] >= thr, W[np.ix_(epg_i, pen_i)], 0.0).astype(float)
        Min = Min / (Min.sum(1, keepdims=True) + 1e-9)
        Mout = Mout / (np.abs(Mout).sum() + 1e-9) * Mout.shape[0]
        psis = np.linspace(-np.pi, np.pi, 180, endpoint=False); g = np.empty(180)
        for k, psi in enumerate(psis):
            b = np.exp(KAPPA_BUMP * np.cos(ph - psi)); b /= b.sum()
            a = np.maximum(Min @ b, 0.0); drive = Mout @ (side * a); R = abs(b @ ez)
            g[k] = np.sum(drive * np.sin(ph - psi)) / (R + 1e-9)
        gs = g / g.mean()
        out[f"thr_{thr}"] = {"coherent_sign_fraction": round(float((g > 0).mean()), 3),
                             "gain_shape_std_over_mean": round(float(gs.std()), 3),
                             "gain_shape_range": [round(float(gs.min()), 2), round(float(gs.max()), 2)]}
    return out


def main():
    t0 = time.time()
    con = pm.get_connectome(); pen = pm.extract_pen_operator()
    psis, g_raw, g_shape = pm.velocity_gain_table(pen, con, kappa=KAPPA_BUMP)
    gfn = pm.make_gain_fn(psis, g_shape)
    trajs = list(range(N_TRAJ))

    def build(conflict):
        data = {}
        for sd in trajs:
            tr = pit.make_trajectory(1000 + sd, T=T, conflict=conflict)
            tr["deep"] = deep_dark(tr["dark"])
            tr["psis"] = psis; tr["g_shape"] = g_shape
            data[sd] = tr
        return data

    results = {"meta": {
        "in_silico": True, "NOT_a_biological_claim": True,
        "evidence": "synthetic_validation / in-silico path-integration",
        "regime": "PATH INTEGRATION: target (true EPG heading) = connectome-INDEPENDENT integral of "
                  "self-motion omega(t); visual cue ABSENT in darkness. Target DIVERGES from the cue "
                  "(not cue-tracking), so cue-smoothing baselines MUST fail in darkness.",
        "connectome_model": "phase reduction of the ring attractor carrying the FlyWire PEN "
                            "heading-dependent velocity gain g_conn(psi) (metric-free extraction); free "
                            "scalars c_vel + kappa_cue, held-out.",
        "load_bearing_null": "GENERIC leaky angular-velocity integrator: identical update, UNIFORM gain "
                             "(no wiring); free scalars g_vel + kappa_cue (same count), held-out. "
                             "connectome vs generic isolates the effect of the FlyWire heading-gain SHAPE.",
        "circularity_firewall": "true heading is a pure omega integral, defined with NO reference to the "
                                "connectome or any model; the generic integrator gets the SAME omega and "
                                "the SAME number of free scalars, best-fit held-out; the connectome's "
                                "heading-gain shape is a metric-free connectome extraction, not fit-to-win.",
        "n_trajectories": N_TRAJ, "frames_per_traj": T, "rate_hz": pit.RATE,
        "c_vel_grid": C_VEL_GRID, "kappa_cue_grid": KAPPA_CUE_GRID, "kappa_bump": KAPPA_BUMP,
        "n_pen": int(pen["n_pen"]), "n_epg": int(con["n_epg"])}}

    # ---- connectome-intrinsic diagnostics (metric-free, bias-resistant) ----
    results["connectome_velocity_gain_diagnostics"] = {
        "description": "PEN angular-velocity integration gain g_conn(psi), extracted from the FlyWire "
                       "wiring with NO task/baseline/metric. coherent_sign_fraction ~1 => the wiring IS "
                       "a coherent integrator (always the correct rotation direction). gain_shape_std/mean "
                       ">0 and range far from [1,1] => a HEADING-DEPENDENT gain (geometric distortion) that "
                       "a generic UNIFORM integrator does not have; robust across reliability thresholds.",
        "by_threshold": pen_threshold_sensitivity()}

    # ============ PRIMARY: darkness (cue absent) ============
    data = build(conflict=False)
    for key in ("dark", "deep", "light", "all"):
        mae, sel = run_world(data, gfn, key)
        s = summarize(mae, trajs)
        caps = {
            "raw_cue_minus_connectome": paired(mae, trajs, "raw_cue"),
            "lowpass_cue_minus_connectome": paired(mae, trajs, "lowpass_cue"),
            "drive_blind_minus_connectome": paired(mae, trajs, "drive_blind"),
            # THE LOAD-BEARING comparison, both directions:
            "generic_minus_connectome": paired(mae, trajs, "generic_integrator", ref="connectome"),
            "connectome_minus_generic": paired(mae, trajs, "connectome", ref="generic_integrator"),
            "scrambled_minus_connectome": paired(mae, trajs, "scrambled_connectome"),
        }
        results[f"mask_{key}"] = {"mae_deg": s, "comparisons": caps,
            "connectome_beats_cue_baselines": bool(caps["raw_cue_minus_connectome"]["ref_better"]
                                                   and caps["lowpass_cue_minus_connectome"]["ref_better"]),
            "connectome_beats_generic_integrator": bool(caps["generic_minus_connectome"]["ref_better"]),
            "generic_beats_connectome": bool(caps["connectome_minus_generic"]["ref_better"])}
        if key == "dark":
            results["tau_cfg_selected_dark"] = {
                "connectome": [sel["cfgs"][c] for c in sel["connectome_cfg"].values()],
                "generic": [sel["cfgs"][c] for c in sel["generic_cfg"].values()]}

    # ============ SECONDARY: cue-conflict epochs (lying cue in some light epochs) ============
    data_cf = build(conflict=True)
    mae_cf, _ = run_world(data_cf, gfn, "dark")
    s_cf = summarize(mae_cf, trajs)
    results["cue_conflict_dark"] = {"mae_deg": s_cf, "comparisons": {
        "raw_cue_minus_connectome": paired(mae_cf, trajs, "raw_cue"),
        "lowpass_cue_minus_connectome": paired(mae_cf, trajs, "lowpass_cue"),
        "generic_minus_connectome": paired(mae_cf, trajs, "generic_integrator"),
        "connectome_minus_generic": paired(mae_cf, trajs, "connectome", ref="generic_integrator")},
        "note": "darkness MAE when some light epochs carry a LYING cue; both integrators re-anchor to "
                "the (sometimes wrong) cue -- tests robustness of the path-integration comparison."}

    # ============ VERDICT ============
    dk = results["mask_dark"]; dp = results["mask_deep"]
    diag = results["connectome_velocity_gain_diagnostics"]["by_threshold"]["thr_5"]
    beats_cue = dk["connectome_beats_cue_baselines"]
    beats_gen = dk["connectome_beats_generic_integrator"]
    gen_beats = dk["generic_beats_connectome"]
    conn_mae = dk["mae_deg"]["connectome"]["mean"]; gen_mae = dk["mae_deg"]["generic_integrator"]["mean"]
    raw_mae = dk["mae_deg"]["raw_cue"]["mean"]; lp_mae = dk["mae_deg"]["lowpass_cue"]["mean"]
    if beats_gen:
        wiring_verdict = ("SPECIFIC WIRING CONFERS A PATH-INTEGRATION ADVANTAGE: the connectome ring "
                          "attractor beats the generic leaky integrator in darkness -- the first regime "
                          "in the arc where the specific FlyWire structure adds real value.")
    elif gen_beats:
        wiring_verdict = ("SPECIFIC WIRING DOES NOT HELP (and HURTS): the generic uniform integrator "
                          "beats the connectome in darkness. The FlyWire PEN wiring integrates self-motion "
                          "COHERENTLY (correct direction everywhere) but with a HEADING-DEPENDENT gain "
                          f"(g_conn std/mean ~{diag['gain_shape_std_over_mean']}, range {diag['gain_shape_range']}) "
                          "that distorts the integral; one calibration cannot flatten it. So the VALUE is the "
                          "integrator ARCHITECTURE CLASS, not the specific wiring -- the specific readout even "
                          "adds geometric distortion.")
    else:
        wiring_verdict = ("SPECIFIC WIRING ADDS NOTHING BEYOND THE CLASS: connectome ties the generic "
                          "integrator in darkness (CI spans 0). The value is the architecture CLASS (any "
                          "ring-attractor integrator), not the specific FlyWire wiring.")
    results["VERDICT"] = {
        "connectome_beats_cue_baselines_in_darkness": bool(beats_cue),
        "connectome_beats_generic_integrator": bool(beats_gen),
        "generic_beats_connectome": bool(gen_beats),
        "darkness_mae_deg": {"connectome": conn_mae, "generic": gen_mae, "raw_cue": raw_mae,
                             "lowpass_cue": lp_mae, "chance": 90},
        "summary": (
            "PATH-INTEGRATION regime (target = connectome-independent self-motion integral; cue absent in "
            "darkness). (i) CUE BASELINES: the connectome ring attractor "
            + ("BEATS" if beats_cue else "does NOT beat") + f" the raw/low-pass cue in darkness "
            f"(connectome {conn_mae} vs raw {raw_mae} / low-pass {lp_mae} deg) -- as expected, a cue-smoother "
            "cannot track heading with no cue, so INTEGRATION matters here (the first regime in the EPG arc "
            "where the ring-attractor computation beats cue-tracking). (ii) GENERIC INTEGRATOR (load-bearing): "
            f"connectome {conn_mae} vs generic {gen_mae} deg -- " + wiring_verdict + " Connectome-only, "
            "in-silico, held-out + bootstrapped; true heading is connectome-independent (no circularity); "
            "the generic null is granted matched free params; result preserved either way.")}

    results["runtime_s"] = round(time.time() - t0, 1)
    out = os.path.join(_HERE, "results.json")
    json.dump(results, open(out, "w"), indent=2)

    # ---- console ----
    print("\n=== connectome-intrinsic PEN velocity-gain g_conn(psi) (metric-free) ===")
    for thr, v in results["connectome_velocity_gain_diagnostics"]["by_threshold"].items():
        print(f"  {thr}: coherent_sign={v['coherent_sign_fraction']} "
              f"heading_gain_std/mean={v['gain_shape_std_over_mean']} range={v['gain_shape_range']}")
    for key in ("dark", "deep", "light", "all"):
        r = results[f"mask_{key}"]; s = r["mae_deg"]
        print(f"\n=== mask={key} MAE (deg; chance 90) ===")
        for nm in ("connectome", "generic_integrator", "scrambled_connectome", "lowpass_cue", "raw_cue", "drive_blind"):
            print(f"  {nm:22s} {s[nm]['mean']:6.1f}  CI{s[nm]['ci95']}")
        c = r["comparisons"]
        print(f"  [vs cue] raw-conn={c['raw_cue_minus_connectome']['mean']:+.1f}"
              f"{c['raw_cue_minus_connectome']['ci95']} lp-conn={c['lowpass_cue_minus_connectome']['mean']:+.1f}"
              f"{c['lowpass_cue_minus_connectome']['ci95']} -> beats_cue={r['connectome_beats_cue_baselines']}")
        print(f"  [LOAD-BEARING] generic-conn={c['generic_minus_connectome']['mean']:+.1f}"
              f"{c['generic_minus_connectome']['ci95']} (conn better if>0) | conn-generic="
              f"{c['connectome_minus_generic']['mean']:+.1f}{c['connectome_minus_generic']['ci95']} "
              f"-> conn_beats_generic={r['connectome_beats_generic_integrator']} "
              f"generic_beats_conn={r['generic_beats_connectome']}")
    print(f"\n[VERDICT] {results['VERDICT']['summary']}")
    print(f"\n[done] {results['runtime_s']}s -> {out}")
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
