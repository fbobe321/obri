#!/usr/bin/env python3
"""EXP-WORM-CHEMO risk-#4 gate: evoked-response SNR + reliability pre-check (CPU, LLM-free).

Before any structure-prediction experiment on DANDI:000981, verify that stimulus-locked
evoked responses are RELIABLE and STIMULUS-SPECIFIC (not buffer-dominated). If they are not,
EXP-WORM-CHEMO is NO-GO. Pure measurement/QC — no model, no prediction, no promotion.

Method (per animal, activity sampled ~1 Hz, stim timestamps in seconds):
  z = per-neuron z-scored trace. For each stimulus event at t: response_vec[neuron] =
  mean(z[t+2 : t+12]) - mean(z[t-10 : t-2]).  Reliability = mean pairwise Pearson r of the
  response vectors across the 3 repeats of the SAME stimulus. Controls: (a) cross-DIFFERENT-
  stimulus r (specificity null), (b) CTX buffer cross-repeat r (sham null).
GO if within-stimulus reliability clearly exceeds both nulls across animals.
"""
import h5py, glob, json, os, sys
import numpy as np
from itertools import combinations

DATA = "${OBRI_DATA_DIR}/dandi/000981"
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "snr_precheck.json")
BUF = {"CTX", "Control"}
PRE = (-10, -2); POST = (2, 12)
# known amphid chemosensory (first-hop) classes
SENSORY = {"ASEL","ASER","ASGL","ASGR","ASHL","ASHR","ASIL","ASIR","ASJL","ASJR","ASKL","ASKR",
           "ADFL","ADFR","ADLL","ADLR","AWAL","AWAR","AWBL","AWBR","AWCL","AWCR","AFDL","AFDR"}


def load(f):
    h = h5py.File(f, "r")
    ca = h["processing"]["CalciumActivity"]
    act = ca["ActivityTraces"]["activity"][()]            # (N, T)
    neur = [x.decode() if isinstance(x, bytes) else str(x) for x in ca["ActivityTraces"]["neuron"][()]]
    si = ca["StimulusInfo"]
    labels = [x.decode() if isinstance(x, bytes) else str(x) for x in si["data"][()]]
    times = si["timestamps"][()]
    h.close()
    return act, neur, labels, times


def resp_vectors(act, times_idx):
    """response vector per event; act is (N,T) z-scored."""
    N, T = act.shape
    vecs = []
    for t in times_idx:
        a, b = int(t + PRE[0]), int(t + PRE[1]); c, d = int(t + POST[0]), int(t + POST[1])
        if a < 0 or d >= T:
            vecs.append(None); continue
        vecs.append(act[:, c:d].mean(1) - act[:, a:b].mean(1))
    return vecs


def mean_pairwise_r(vecs):
    vs = [v for v in vecs if v is not None]
    if len(vs) < 2:
        return np.nan
    rs = [np.corrcoef(x, y)[0, 1] for x, y in combinations(vs, 2)]
    return float(np.nanmean(rs))


def main():
    files = []
    for sub in sorted(os.listdir(DATA)):
        g = glob.glob(os.path.join(DATA, sub, "*.nwb"))
        if g: files.append(g[0])
    # balanced sample: first 4 herm (h) + first 4 male (m)
    herm = [f for f in files if "-h" in os.path.basename(os.path.dirname(f))][:4]
    male = [f for f in files if "-m" in os.path.basename(os.path.dirname(f))][:4]
    sample = herm + male
    per_animal = []
    within_all, crossdiff_all, ctx_all = [], [], []
    sensory_hit = 0; sensory_tot = 0
    for f in sample:
        sub = os.path.basename(os.path.dirname(f))
        act, neur, labels, times = load(f)
        z = (act - act.mean(1, keepdims=True)) / (act.std(1, keepdims=True) + 1e-9)
        # group events by stimulus label
        by = {}
        for lab, t in zip(labels, times):
            by.setdefault(lab, []).append(t)
        # within-stimulus reliability (real stimuli, >=2 repeats)
        within = []
        stim_resp = {}
        for lab, ts in by.items():
            if lab in BUF:
                continue
            vecs = resp_vectors(z, ts)
            r = mean_pairwise_r(vecs)
            if not np.isnan(r):
                within.append(r)
            good = [v for v in vecs if v is not None]
            if good:
                stim_resp[lab] = np.mean(good, 0)
                # first-hop sanity: top-3 responders for this stimulus sensory?
                top = np.argsort(-np.abs(stim_resp[lab]))[:3]
                for i in top:
                    sensory_tot += 1
                    if neur[i] in SENSORY:
                        sensory_hit += 1
        # cross-different-stimulus specificity null
        labs = list(stim_resp.keys())
        crossdiff = [np.corrcoef(stim_resp[a], stim_resp[b])[0, 1] for a, b in combinations(labs, 2)] if len(labs) > 1 else []
        # CTX buffer sham null (split 63 CTX events into pseudo-repeats of 3)
        ctxv = resp_vectors(z, by.get("CTX", [])[:12])
        ctx_r = mean_pairwise_r(ctxv)
        wmean = float(np.nanmean(within)) if within else np.nan
        cdmean = float(np.nanmean(crossdiff)) if crossdiff else np.nan
        per_animal.append({"sub": sub, "n_neurons": len(neur), "n_stim": len(stim_resp),
                           "within_reliab": round(wmean, 3), "crossdiff_null": round(cdmean, 3),
                           "ctx_sham_null": round(ctx_r, 3) if not np.isnan(ctx_r) else None})
        if not np.isnan(wmean): within_all.append(wmean)
        if not np.isnan(cdmean): crossdiff_all.append(cdmean)
        if not np.isnan(ctx_r): ctx_all.append(ctx_r)
    summary = {
        "n_animals": len(sample),
        "within_stimulus_reliability_median": round(float(np.median(within_all)), 3) if within_all else None,
        "crossdiff_specificity_null_median": round(float(np.median(crossdiff_all)), 3) if crossdiff_all else None,
        "ctx_sham_null_median": round(float(np.median(ctx_all)), 3) if ctx_all else None,
        "first_hop_sensory_fraction_top3": round(sensory_hit / max(sensory_tot, 1), 3),
        "per_animal": per_animal,
    }
    # GO rule
    w = summary["within_stimulus_reliability_median"]; cd = summary["crossdiff_specificity_null_median"]; ctx = summary["ctx_sham_null_median"]
    go = (w is not None and w > 0.15 and (cd is None or w > cd + 0.05) and (ctx is None or w > ctx + 0.05))
    summary["verdict"] = "GO (evoked responses reliable + stimulus-specific above nulls)" if go else "NO-GO / WEAK (evoked responses not reliably above nulls)"
    json.dump(summary, open(OUT, "w"), indent=2)
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
