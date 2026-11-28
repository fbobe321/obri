"""
INDIV all-active individual-specificity runner — ONE process per DONOR.

Tests whether the SHIPPED all-active model carries INDIVIDUAL spike-timing
information beyond cell type, under the mandatory B1 operating-point match.

Shared-waveform fact (verified, corr=1.00000 across all 28 all-active cells incl
preroll): every cell's Noise-2 stimulus is the SAME pink-noise waveform, scaled
only by a cell-specific (rheobase) amplitude. Therefore driving a donor's all-
active model with RECIPIENT R's stimulus at gain g == driving the donor with the
common waveform at epoch-amplitude (s_R * g), where s_R = epoch std of R's clip.
We carry the common shape with the DONOR's own clip (identical shape) rescaled to
the target epoch-amplitude A_eff. This lets ONE amplitude-response map per donor
serve every recipient it is a within-type donor for (cache across recipients).

For each recipient R in the donor's cre group (R != donor):
  RAW    : A_eff = s_R  (g=1; donor driven by R's literal stimulus)
  MATCHED: bisect A_eff in [0.2*s_R, 8.0*s_R] so donor fires R's DATA count Nd
           (B1 operating-point/excitability control). tol |Nm-Nd|<=max(2,0.10 Nd).
Score donor spike train vs R's real Noise-2 data spikes (full rate), same gamma
(Delta=3ms), same epoch [10,21]s as the own-model all-active ckpts. CPU only,
NEURON 9.0.2, dt=0.025ms. Per-donor checkpoint (resumable).

usage: indiv_donor_run.py <donor_cid>
"""
import sys, os, json, time
sys.path.insert(0, "experiments/EXP-NEURON-RECON")
import numpy as np
from loader import Cell
import adex
from run_allactive import (build_model, detect_spikes_ms, data_spikes_epoch,
                           EPOCH, PREROLL_S, SIM_DT_MS, DELTA_MS, SPK_THR, REFR_MS)

HERE = "experiments/EXP-NEURON-RECON"
AA = f"{HERE}/allactive"
OUTDIR = f"{AA}/indiv"
os.makedirs(OUTDIR, exist_ok=True)

GAIN_LO, GAIN_HI = 0.2, 8.0          # bracket on recipient-stimulus gain g (A_eff=s_R*g)
N_GRID = 16                          # donor-global geometric A_eff grid points
MAX_REFINE = 7                       # rising-limb bisection refine steps per recipient
GAIN_RESOLVE = 1e-4                  # stop when A_eff bracket width < this
MATCH_TOL = lambda Nd: max(2, 0.10 * Nd)
# NOTE: all-active spike count is NON-MONOTONE in input gain (depolarization block
# at high drive -> count rises then falls). The naive monotone bisection would grab
# the depol-blocked descending limb. We instead match Nd on the RISING (physiological,
# non-blocked) limb = the recipient's operating point. See INDIV_PREREG.md amendment.


def donor_shape(cid, sw):
    """Donor's own clip over [9,21]s (nA) + hz + epoch-std. Carries the common
    waveform shape (identical across cells up to amplitude)."""
    nwb = Cell(cid).nwb
    swd = nwb.get_sweep(int(sw))
    hz = float(swd["sampling_rate"])
    stim_nA = np.asarray(swd["stimulus"], dtype=np.float64) * 1.0e9
    t0 = EPOCH[0] - PREROLL_S
    k0, k1 = int(round(t0 * hz)), int(round(EPOCH[1] * hz))
    clip = stim_nA[k0:k1]
    n_epoch0 = int(round((EPOCH[0] - t0) * hz))
    s_epoch = float(clip[n_epoch0:].std())
    return clip, hz, s_epoch


def main():
    donor = sys.argv[1]
    ck = f"{OUTDIR}/{donor}.json"
    if os.path.exists(ck):
        print(f"SKIP {donor} (ckpt exists)"); return
    t_cell = time.time()
    man = json.load(open(f"{AA}/indiv_manifest.json"))
    cells = man["cells"]
    coarse = cells[donor]["coarse"]
    # recipients this donor serves = eligible same-group cells, != donor
    recips = [r for r in man["eligible_recipients"]
              if cells[r]["coarse"] == coarse and r != donor]

    utils, v_init, nseg = build_model(donor)
    h = utils.h
    clip, hz, s_donor = donor_shape(donor, cells[donor]["pred"][0])
    stim_dt_ms = 1.0e3 / hz
    t0 = EPOCH[0] - PREROLL_S

    # persistent IClamp + recorder; play a scaled copy of the shape per amplitude
    stim = h.IClamp(h.soma[0](0.5)); stim.amp = 0.0; stim.delay = 0.0; stim.dur = 1e12
    rec_v = h.Vector(); rec_v.record(h.soma[0](0.5)._ref_v)
    h.dt = SIM_DT_MS
    base = clip / s_donor                              # unit-epoch-std shape (nA)

    cache = {}                                          # round(A_eff,6) -> (count, train_ms)
    n_sims = [0]

    def sim_at(A_eff):
        key = round(float(A_eff), 6)
        if key in cache:
            return cache[key]
        played = base * A_eff
        vec = h.Vector(played)
        vec.play(stim._ref_amp, stim_dt_ms)
        h.tstop = (len(played) - 1) * stim_dt_ms
        h.finitialize(v_init)
        h.run()
        v = np.asarray(rec_v)
        spk = detect_spikes_ms(v, SIM_DT_MS) + t0 * 1e3           # absolute ms
        lo, hi = EPOCH[0] * 1e3, EPOCH[1] * 1e3
        tr = spk[(spk >= lo) & (spk < hi)] - lo
        vec.play_remove(); del vec
        n_sims[0] += 1
        cache[key] = (int(len(tr)), tr)
        return cache[key]

    # ---- donor-global amplitude-response curve (shared across all recipients) ----
    s_list = [cells[R]["s_R"] for R in recips]
    A_lo_g, A_hi_g = GAIN_LO * min(s_list), GAIN_HI * max(s_list)
    grid = sorted(set(np.geomspace(A_lo_g, A_hi_g, N_GRID).tolist()
                      + [cells[R]["s_R"] for R in recips]))  # include each raw point
    for a in grid:
        sim_at(a)
    peak_count = max(cache[round(a, 6)][0] for a in grid)
    print(f"  {donor} global curve: {N_GRID}+ pts A_eff[{A_lo_g:.4f},{A_hi_g:.4f}] "
          f"peak_count={peak_count} (depol-block check)", flush=True)

    def match_gain(s_R, Nd):
        """Match Nd on the RISING (non-depol-blocked) limb of the donor's count-vs-
        A_eff curve, within A_eff in [GAIN_LO*s_R, GAIN_HI*s_R]. Returns
        (A_eff, gain, count, train, flag, new_sims)."""
        n0 = n_sims[0]
        tol = MATCH_TOL(Nd)
        a_lo, a_hi = GAIN_LO * s_R, GAIN_HI * s_R
        # evaluated A_eff points within this recipient's bracket (ensure endpoints)
        for a in (a_lo, a_hi):
            sim_at(a)
        pts = sorted(a for a in cache if a_lo - 1e-9 <= a <= a_hi + 1e-9)
        counts = [cache[round(a, 6)][0] for a in pts]
        pk = int(np.argmax(counts))                      # peak index -> rising limb = [0..pk]
        # rising-limb crossing of Nd
        best = None
        if counts[pk] < Nd:                              # cannot reach Nd even at peak drive
            a = pts[pk]; c, m = cache[round(a, 6)]
            return a, a / s_R, c, m, "undershoot_at_peak", n_sims[0] - n0
        if counts[0] >= Nd:                              # overshoots already at min gain
            a = pts[0]; c, m = cache[round(a, 6)]
            flag = "matched" if abs(c - Nd) <= tol else "overshoot_at_min"
            return a, a / s_R, c, m, flag, n_sims[0] - n0
        # find adjacent rising pair bracketing Nd: counts[i] < Nd <= counts[i+1], i<pk
        i = 0
        for j in range(pk):
            if counts[j] < Nd <= counts[j + 1]:
                i = j
        g1, g2 = pts[i], pts[i + 1]
        # bisect on rising limb (monotone there) to tolerance
        for _ in range(MAX_REFINE):
            c1 = cache[round(g1, 6)][0]; c2 = cache[round(g2, 6)][0]
            for g, c in [(g1, c1), (g2, c2)]:
                m = cache[round(g, 6)][1]
                if best is None or abs(c - Nd) < abs(best[2] - Nd) or \
                   (abs(c - Nd) == abs(best[2] - Nd) and abs(g / s_R - 1) < abs(best[1] - 1)):
                    best = (g, g / s_R, c, m)
            if best is not None and abs(best[2] - Nd) <= tol:
                break
            if (g2 - g1) <= GAIN_RESOLVE:
                break
            gm = 0.5 * (g1 + g2); cm, mm = sim_at(gm)
            if best is None or abs(cm - Nd) < abs(best[2] - Nd):
                best = (gm, gm / s_R, cm, mm)
            if cm < Nd:
                g1 = gm
            else:
                g2 = gm
        flag = "matched" if abs(best[2] - Nd) <= tol else "residual_mismatch"
        return best[0], best[1], best[2], best[3], flag, n_sims[0] - n0

    served = {}
    for R in recips:
        s_R = cells[R]["s_R"]
        Nd = int(round(cells[R]["Nd_mean"]))
        pred = cells[R]["pred"]
        data = {sw: data_spikes_epoch(R, sw) for sw in pred}
        T = EPOCH[1] - EPOCH[0]
        # RAW (g=1)
        c_raw, tr_raw = sim_at(s_R)
        g_raw = {sw: round(float(adex.gamma_factor(data[sw], tr_raw, T, DELTA_MS)), 4)
                 for sw in pred}
        # MATCHED
        a_m, gain_m, c_m, tr_m, flag, nev = match_gain(s_R, Nd)
        g_m = {sw: round(float(adex.gamma_factor(data[sw], tr_m, T, DELTA_MS)), 4)
               for sw in pred}
        served[R] = {
            "s_R": s_R, "Nd": Nd,
            "raw": {"A_eff": round(s_R, 6), "gain": 1.0, "count": c_raw,
                    "gamma_per_sweep": g_raw,
                    "gamma_mean": round(float(np.mean(list(g_raw.values()))), 4)},
            "matched": {"A_eff": round(float(a_m), 6), "gain": round(float(gain_m), 4),
                        "count": c_m, "flag": flag, "new_sims": nev,
                        "gamma_per_sweep": g_m,
                        "gamma_mean": round(float(np.mean(list(g_m.values()))), 4)},
        }
        print(f"  {donor}->{R} {coarse} Nd={Nd} raw(c={c_raw},g={served[R]['raw']['gamma_mean']}) "
              f"matched(c={c_m},gain={gain_m:.2f},{flag},g={served[R]['matched']['gamma_mean']})",
              flush=True)

    curve = [{"A_eff": round(a, 6), "count": cache[round(a, 6)][0]} for a in grid]
    out = {"donor": donor, "coarse": coarse, "nseg": nseg, "s_donor": round(s_donor, 5),
           "n_unique_sims": n_sims[0], "peak_count": peak_count,
           "global_curve": curve, "served": served,
           "wall_s": round(time.time() - t_cell, 1)}
    json.dump(out, open(ck, "w"), indent=2, default=float)
    print(f"DONE {donor}: served={len(served)} unique_sims={n_sims[0]} ({out['wall_s']}s)", flush=True)


if __name__ == "__main__":
    main()
