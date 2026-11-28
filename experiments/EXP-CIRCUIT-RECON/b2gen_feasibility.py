"""
RECON-B2-GENERALIZE — feasibility / reliability-ceiling estimator (DATA-ONLY, model-free).

Mirrors EXP-NEURON-RECON/run_benchmark.pairwise_reliability EXACTLY (mean pairwise
inter-repeat gamma, Jolivet-Kistler Delta=3ms; bootstrap 95% CI on the ceiling;
per-cell MDE = 1.96*sd/sqrt(n_pairs); reliability-valid gate = CI lower bound > 0).

NO model, NO NEURON, NO fitting: this is the same data-reproducibility statistic the
B1/CONFIRM pipeline computes BEFORE any model score, so it is safe to run pre-freeze.
It quantifies, for each confirm-eligible cell, whether a WITHHELD protocol (Ramp;
secondary: Square-2s-Suprathreshold) supports a cross-protocol spike-timing endpoint.

Candidate endpoints measured per cell (from the identical-slope Ramp repeats):
  (E1) full-ramp spike-train gamma ceiling (Delta=3 ms) over the ramp-on window
  (E2) ramp rheobase = injected current at the FIRST spike  (mean / sd / cv across reps)
  (E3) early-window gamma ceiling over [t_first, t_first + W_s] (spiking is most regular early)

Reuses loader.Cell + adex.gamma_factor verbatim. CPU-light (no sim). seed=20261127.
usage: b2gen_feasibility.py            # all confirm-eligible cells
"""
import sys, json
sys.path.insert(0, "experiments/EXP-NEURON-RECON")
import numpy as np
from loader import Cell
import adex

SEED = 20261127
DELTA_MS = 3.0
EARLY_W_S = 5.0          # early-ramp window length for E3
STEP_THR_PA = 5.0        # current-on detection threshold
rng = np.random.default_rng(SEED)

AA_MAN = "experiments/EXP-NEURON-RECON/allactive/confirm_manifest.json"
OUT = "experiments/EXP-CIRCUIT-RECON/b2gen_feasibility.json"


def ramp_window(i_pA, dt_s):
    nz = np.nonzero(np.abs(i_pA) > STEP_THR_PA)[0]
    if nz.size < 2:
        return None
    return (float(nz[0] * dt_s), float(nz[-1] * dt_s))


def pairwise_ceiling(spike_trains_s, T_s):
    """mean pairwise inter-repeat gamma + bootstrap 95% CI + mde. EXACT B1 recipe."""
    gammas = []
    for i in range(len(spike_trains_s)):
        for j in range(i + 1, len(spike_trains_s)):
            g = adex.gamma_factor(spike_trains_s[i] * 1e3, spike_trains_s[j] * 1e3,
                                  T_s, DELTA_MS)
            if not np.isnan(g):
                gammas.append(g)
    gammas = np.array(gammas)
    if len(gammas) == 0:
        return {"ceiling": None, "ci": None, "sd": None, "n_pairs": 0, "mde": None,
                "per_pair": []}
    boot = [rng.choice(gammas, len(gammas), replace=True).mean() for _ in range(2000)]
    lo, hi = np.percentile(boot, [2.5, 97.5])
    sd = float(gammas.std(ddof=1)) if len(gammas) > 1 else 0.0
    return {"ceiling": round(float(gammas.mean()), 4),
            "ci": [round(float(lo), 4), round(float(hi), 4)],
            "sd": round(sd, 4), "n_pairs": int(len(gammas)),
            "mde": round(float(1.96 * sd / np.sqrt(len(gammas))), 4) if len(gammas) > 1 else None,
            "per_pair": [round(float(x), 3) for x in gammas]}


def analyze_protocol(cell, sweeps, early=True):
    """Return reliability dict for a set of identical repeats of one protocol."""
    reps = []
    for sw in sweeps:
        s = cell.load_sweep(int(sw), decimate=1)
        win = ramp_window(s["i_pA"], s["dt_s"])
        if win is None:
            continue
        t_on, t_off = win
        sp = s["spk_t_s"]
        sp_in = sp[(sp >= t_on) & (sp <= t_off)]
        # current at first spike (rheobase), using full-rate I
        i_at_first = None
        if sp_in.size:
            k = int(round(sp_in[0] / s["dt_s"]))
            k = min(k, s["i_pA"].size - 1)
            i_at_first = float(s["i_pA"][k])
        reps.append({"sw": int(sw), "t_on": t_on, "t_off": t_off,
                     "dur_s": t_off - t_on, "nspk": int(sp_in.size),
                     "spk_rel": sp_in - t_on, "t_first_rel": (float(sp_in[0] - t_on)
                                                              if sp_in.size else None),
                     "i_at_first": i_at_first})
    spiking = [r for r in reps if r["nspk"] > 0]
    out = {"n_rep": len(reps), "n_spiking_rep": len(spiking),
           "dur_s": round(reps[0]["dur_s"], 2) if reps else None}
    # E1 full-train ceiling (need >=2 spiking reps with a common window)
    if len(spiking) >= 2:
        T = min(r["dur_s"] for r in spiking)
        trains = [r["spk_rel"][r["spk_rel"] < T] for r in spiking]
        out["E1_full_gamma"] = pairwise_ceiling(trains, T)
        # E2 ramp rheobase (current at first spike)
        ifs = np.array([r["i_at_first"] for r in spiking if r["i_at_first"] is not None])
        if ifs.size >= 2:
            out["E2_rheobase_pa"] = {"mean": round(float(ifs.mean()), 1),
                                     "sd": round(float(ifs.std(ddof=1)), 1),
                                     "cv": round(float(ifs.std(ddof=1) / ifs.mean()), 4),
                                     "n": int(ifs.size),
                                     "vals": [round(float(x), 1) for x in ifs]}
        # E3 early-window ceiling
        if early:
            t0 = max(r["t_first_rel"] for r in spiking)   # align after all have started
            Tw = EARLY_W_S
            etrains = []
            for r in spiking:
                m = (r["spk_rel"] >= t0) & (r["spk_rel"] < t0 + Tw)
                etrains.append(r["spk_rel"][m] - t0)
            if sum(len(e) for e in etrains) > 0:
                out["E3_early_gamma"] = pairwise_ceiling(etrains, Tw)
                out["E3_window_s"] = [round(t0, 3), round(t0 + Tw, 3)]
    return out


def main():
    man = json.load(open(AA_MAN))
    cells = man["confirm_eligible_cells"]
    res = {"meta": {"seed": SEED, "delta_ms": DELTA_MS, "early_w_s": EARLY_W_S,
                    "recipe": "mean pairwise inter-repeat gamma; bootstrap 95% CI; "
                    "mde=1.96*sd/sqrt(n_pairs); gate CI_lo>0 (EXACT B1/CONFIRM recipe)",
                    "note": "DATA-ONLY model-free reproducibility statistic, pre-freeze safe"},
           "cells": {}}
    for cid in cells:
        c = Cell(cid)
        htr = man["cells"][cid]["htr3a"]
        cre = man["cells"][cid]["cre"]
        ramp_sws = [r["sweep"] for r in c.sweeps_of("Ramp")]
        sq2s_sws = [r["sweep"] for r in c.sweeps_of("Square - 2s Suprathreshold")]
        entry = {"cre": cre, "htr3a": htr,
                 "ramp": analyze_protocol(c, ramp_sws, early=True) if ramp_sws else None,
                 "sq2s": analyze_protocol(c, sq2s_sws, early=False) if sq2s_sws else None}
        res["cells"][cid] = entry
        r = entry["ramp"] or {}
        e1 = r.get("E1_full_gamma") or {}
        e3 = r.get("E3_early_gamma") or {}
        e2 = r.get("E2_rheobase_pa") or {}
        print(f"{cid} {str(cre)[:11]:11} htr3a={int(htr)} | ramp reps={r.get('n_rep')} "
              f"spk={r.get('n_spiking_rep')} | E1 ceil={e1.get('ceiling')} CI={e1.get('ci')} "
              f"mde={e1.get('mde')} | E3 ceil={e3.get('ceiling')} CI={e3.get('ci')} "
              f"| E2 rheo={e2.get('mean')}±{e2.get('sd')}pA cv={e2.get('cv')}", flush=True)
    json.dump(res, open(OUT, "w"), indent=2, default=float)

    # ---- summary: how many cells pass the reliability-valid gate (CI_lo>0) per endpoint
    def gate(cid, path):
        d = res["cells"][cid].get("ramp") or {}
        d = d.get(path) or {}
        ci = d.get("ci")
        return bool(ci and ci[0] > 0)
    e1_ok = [c for c in cells if gate(c, "E1_full_gamma")]
    e3_ok = [c for c in cells if gate(c, "E3_early_gamma")]
    e2_ok = [c for c in cells if (res["cells"][c].get("ramp") or {}).get("E2_rheobase_pa")
             and (res["cells"][c]["ramp"]["E2_rheobase_pa"]["cv"] < 0.10)]
    nonh = lambda L: [c for c in L if not res["cells"][c]["htr3a"]]
    print("\n=== GATE SUMMARY (reliability-valid, CI_lo>0) ===")
    print(f"E1 full-ramp gamma : {len(e1_ok)}/19 pass ({len(nonh(e1_ok))} non-Htr3a)")
    print(f"E3 early-ramp gamma: {len(e3_ok)}/19 pass ({len(nonh(e3_ok))} non-Htr3a)")
    print(f"E2 rheobase cv<0.10: {len(e2_ok)}/19 pass ({len(nonh(e2_ok))} non-Htr3a)")
    res["gate_summary"] = {"E1_full_gamma_valid": e1_ok, "E3_early_gamma_valid": e3_ok,
                           "E2_rheobase_cv_lt_0.10": e2_ok}
    json.dump(res, open(OUT, "w"), indent=2, default=float)
    print(f"\nWROTE {OUT}")


if __name__ == "__main__":
    main()
