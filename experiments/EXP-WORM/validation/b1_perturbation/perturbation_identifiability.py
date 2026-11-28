"""EXP-WORM / B1-PERTURB-FEAS — perturbation-endpoint weight IDENTIFIABILITY study.

!!! SYNTHETIC design-validation (silencing arm is SIMULATION-ONLY — NOT in DANDI:001075,
    which is stimulation-only). NOT biological evidence. Launches no experiment, draws no
    biological conclusion. CPU-only. The frozen receptor-sign run (.22/.21, gpu/outputs/addprop/)
    is NOT touched. No data committed. !!!

THE QUESTION (owner B1-PERTURB-FEAS, addresses Q3 of B1_FEASIBILITY_REVIEW.md):
    Do connection-specific synaptic strengths become more IDENTIFIABLE / predictive when
    evaluated through a TARGETED CAUSAL PERTURBATION (stimulate A, silence intermediate B,
    read downstream C) than through GLOBAL PASSIVE activity?

B1-FEAS showed: for GLOBAL PASSIVE held-out amp-Spearman on this same graded recurrent forward
model, differences among plausible graded per-edge weights collapse to ~0.008 post-noise — i.e.
weights are NOT identifiable at the passive endpoint. The review's Q3 conjectured a targeted
perturbation endpoint (concentrated leverage on the A->B->C path + a WITHIN-INDIVIDUAL contrast
that cancels animal idiosyncrasy) could make the SAME weights identifiable. This script TESTS that.

ENDPOINT (reused from EXP-CAUSAL2HOP causal2hop_predict.py):
    f = dC / R  where  dC = resp_C(stim A) - resp_C(stim A, B silenced),  R = resp_C(stim A).
    f = fraction of C's A-evoked response abolished by silencing B. Silencing = zero B's row+col
    in chem AND gap (complete node removal), as in causal2hop.

MOTIFS (reused from relay_motifs_v4.json, EXP-CAUSAL2HOP PRIMARY set, N=27):
    selection rule = MODEL-INDEPENDENT primary gate: null_carried (|f_null|>0.5) AND feedforward
    in BOTH connectome masks (LDS + Cook, no reverse C->B), MEASURED |dF/F(A->C)|>=0.05, >=6
    animals. Highest-leverage structural relays. We take tier==PRIMARY verbatim.

MODELS (step 4 — saturating default + >=1 justified alternative):
    * saturating  : project graded model, mid-prior theta, sharp sigmoid kw=0.2 (SATURATING).
    * near_linear : kw=0.5 (top of prior) => release ~linear over operating range (LESS saturating).
                    Justification (review Q1): a less-saturating variant lets per-edge weight
                    heterogeneity propagate with less compression.
    * near_critical: high recurrent gain (low leak Gl, high gsyn/ggap) => near instability.
                    Justification (review Q1): "a model near instabilities/bifurcations could
                    AMPLIFY per-edge weight differences into larger response divergence."

PLAUSIBLE-WEIGHT ENSEMBLE: per-chem-edge lognormal multiplier exp(sigma*N(0,1)) on the count
    connectome (same device as B1-FEAS realistic_sizing). sigma in {0.5, 1.0} brackets the
    count->functional-weight conversion uncertainty (fold-spread 1.6x / 2.7x). Each draw = one
    "plausible worm." The spread of f across draws = how much plausible weights move the
    perturbation endpoint (the SIGNAL an experiment would try to resolve).

NOISE (step 5 — B1-FEAS calibrated, propagated to f by the delta method):
    sigma_w (readout) = 0.057 (median) / 0.089 (mean) dF/F; intra single-trial r=0.61; the
    silencing is a WITHIN-ANIMAL contrast (R and R_sil measured in the SAME prep), so the
    across-animal idiosyncrasy term CANCELS in dC. Delta method:
        Var(f) ~= (sigma_w^2 / (k * R^2)) * (2 + f^2)   (per animal, k trials/condition)
    pooled over N animals with a design-effect for between-animal f-variability (ICC, causal2hop).
    R = meas_AC is MEASURED/real per motif; f and its weight-spread are SIMULATION-ONLY.

CRUX (step 6): is the plausible-weight-induced spread of f SEPARABLE above the calibrated f-noise
    at a realistic experiment size (N animals x k trials)? Identifiability SNR = sigma_f^weights /
    SE_f^noise(N,k). Contrast with the PASSIVE endpoint (amplitude |R|) SNR in the same currency.

Run: external/venv-eworm/bin/python validation/b1_perturbation/perturbation_identifiability.py
     [--quick]
"""
from __future__ import annotations

import json
import math
import os
import sys
import time
from collections import defaultdict

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
WORM = os.path.dirname(os.path.dirname(HERE))
EXPROOT = os.path.dirname(WORM)
GPU = os.path.join(WORM, "gpu")
sys.path.insert(0, GPU)
os.environ.setdefault("OMP_NUM_THREADS", "8")

RELAY = os.path.join(EXPROOT, "EXP-CAUSAL2HOP", "relay_motifs_v4.json")
COOK = os.path.join(GPU, "outputs", "cook_herm.npz")

# ---- B1-FEAS calibrated noise (from calibrate_noise.py on DANDI:001075, READ-ONLY) ----------
SIGMA_W_MEDIAN = 0.057     # within-(stim,resp,animal) readout SD, dF/F (median)
SIGMA_W_MEAN = 0.089       # mean (heavier-tailed)
RHO_INTRA_1 = 0.61         # intra-animal single-trial test-retest reliability
# ICC range measured (POWER.md 0.066 median / 0.216 mean; B1-FEAS two-level consistent). The
# WITHIN-INDIVIDUAL silencing contrast cancels the animal mean; ICC here governs only between-
# animal variability of the *fraction* f (how much f itself differs across animals).
ICC_F = 0.15               # mid estimate (causal2hop POWER.md used 0.15); swept in report
RHO_MOTIF = 0.3            # within-animal correlation of f across motifs (causal2hop DEFF)

# model variants: PARAMS = [Gl, gsyn_exc, gsyn_inh, ggap, Vth, kw]
MODELS = {
    "saturating":    [0.20, 0.80, 0.80, 0.30, 0.0, 0.20],
    "near_linear":   [0.20, 0.80, 0.80, 0.30, 0.0, 0.50],
    "near_critical": [0.08, 1.20, 1.20, 0.60, 0.0, 0.15],
}


def load_connectome():
    npz = np.load(COOK, allow_pickle=True)
    names = list(map(str, npz["names"]))
    chem = npz["chem"].astype(np.float32)
    gap = npz["gap"].astype(np.float32)
    sign = npz["sign"].astype(np.float32)
    idx = {n: i for i, n in enumerate(names)}
    return names, chem, gap, sign, idx


def load_primary_motifs(idx):
    d = json.load(open(RELAY))
    prim = [m for m in d["motifs"] if m["tier"] == "PRIMARY"]
    out = []
    for m in prim:
        if m["A"] in idx and m["B"] in idx and m["C"] in idx:
            out.append(dict(A=m["A"], B=m["B"], C=m["C"],
                            ai=idx[m["A"]], bi=idx[m["B"]], ci=idx[m["C"]],
                            meas_AC=float(m["meas_AC"]), n_animals=int(m["n_animals"]),
                            n_trials=int(m["n_trials"]), f_null=float(m["f_null"]),
                            f_twin=float(m["f_twin"]), f_LDS=float(m["f_LDS"]),
                            n_inter=int(m["n_inter"]), disinhibition=bool(m["disinhibition"])))
    return out, d["selection"]


def silence(mat, b):
    m = mat.copy(); m[b, :] = 0.0; m[:, b] = 0.0
    return m


def pick_offpath_D(motifs, chem, gap, idx, names):
    """For each motif choose a degree-matched OFF-PATH control neuron D (not A/B/C, not a common
    intermediate of A,C, degree closest to B). Structural control (causal2hop non-intermediate D)."""
    wired = (chem > 0) | (gap > 0)
    deg = wired.sum(1) + wired.sum(0)
    N = len(names)
    for m in motifs:
        ai, bi, ci = m["ai"], m["bi"], m["ci"]
        inter = set(np.nonzero(wired[ai])[0]) & set(np.nonzero(wired[:, ci])[0])
        banned = {ai, bi, ci} | inter
        # candidates: on neither the A-out nor C-in neighbourhood (truly off-path), degree-matched
        cand = [j for j in range(N) if j not in banned
                and not wired[ai, j] and not wired[j, ci]]
        if not cand:
            cand = [j for j in range(N) if j not in banned]
        cand.sort(key=lambda j: abs(deg[j] - deg[bi]))
        m["di"] = int(cand[0]); m["D"] = names[cand[0]]


class Fwd:
    def __init__(self, names, sign):
        self.names = names; self.sign = sign

    def responses(self, chem_field, gap_field, theta, stim_list):
        import worm_infer as WI
        f = WI.Forward(self.names, chem_field.astype(np.float32),
                       gap_field.astype(np.float32), self.sign, device="cpu")
        R, bad = f.responses_batched(np.array([theta], np.float32), list(stim_list))
        return R[0], bool(bad[0])          # (S,N), bad flag


def compute_f_for_field(fwd, chem_w, gap, theta, motifs, silence_key="bi"):
    """Given a weight field chem_w, compute per-motif passive R0[A,C] and perturbation
    f=(R0-Rsil)/R0 where Rsil silences node motif[silence_key]. Grouped by silencing target
    for efficiency. Returns (R0_AC array, f array) aligned to motifs."""
    import worm_infer as WI  # noqa
    # baseline: one forward over all unique A stim
    A_un = sorted(set(m["ai"] for m in motifs))
    a_pos = {a: i for i, a in enumerate(A_un)}
    R0full, bad0 = fwd.responses(chem_w, gap, theta, A_un)
    R0_AC = np.array([R0full[a_pos[m["ai"]], m["ci"]] for m in motifs], float)
    # silencing: group motifs by target node
    by_t = defaultdict(list)
    for mi, m in enumerate(motifs):
        by_t[m[silence_key]].append(mi)
    Rsil_AC = np.full(len(motifs), np.nan)
    for t, mis in by_t.items():
        stim_as = sorted(set(motifs[mi]["ai"] for mi in mis))
        sp = {a: i for i, a in enumerate(stim_as)}
        Rt, badt = fwd.responses(silence(chem_w, t), silence(gap, t), theta, stim_as)
        for mi in mis:
            Rsil_AC[mi] = Rt[sp[motifs[mi]["ai"]], motifs[mi]["ci"]]
    FLOOR = 1e-4
    f = np.where(np.abs(R0_AC) > FLOOR, (R0_AC - Rsil_AC) / R0_AC, np.nan)
    return R0_AC, f


def ensemble(fwd, chem, gap, theta, motifs, sigma, n_draws, seed0, shuffle=False, n_draws_D=6,
             tag=""):
    """Run the plausible-weight ensemble: n_draws lognormal per-edge fields. Returns
    dict with R0_AC (draws x motif), f_B (draws x motif), f_D (n_draws_D x motif control)."""
    emask = chem > 0
    ne = int(emask.sum())
    R0s, fBs, fDs = [], [], []
    for d in range(n_draws):
        if d % 4 == 0:
            print(f"    [{tag}] draw {d}/{n_draws}", flush=True)
        rng = np.random.default_rng(seed0 + 97 * d)
        mult = np.exp(sigma * rng.standard_normal(ne)).astype(np.float32)
        if shuffle:
            mult = rng.permutation(mult)         # matched marginal, scrambled topology
        Wedge = np.ones_like(chem); Wedge[emask] = mult
        chem_w = chem * Wedge
        R0_AC, fB = compute_f_for_field(fwd, chem_w, gap, theta, motifs, "bi")
        R0s.append(R0_AC); fBs.append(fB)
        if d < n_draws_D:                        # off-path D control on a subset (bounded)
            _, fD = compute_f_for_field(fwd, chem_w, gap, theta, motifs, "di")
            fDs.append(fD)
    return dict(R0=np.array(R0s), fB=np.array(fBs), fD=np.array(fDs))


# -------------------------- noise propagation (delta method) --------------------------------
def se_f_noise(R, f, sigma_w, k, N_animals, icc=ICC_F):
    """SE on the pooled mean f over N animals, k trials/condition. Within-animal measurement:
    Var(f) = (sigma_w^2/(k R^2))(2+f^2) (dC idiosyncrasy cancels within animal). Between-animal
    f-variability: sd ~ sqrt(icc)*|f| (ICC on the fraction). Pool over N (independent animals)."""
    R = max(abs(R), 1e-3)
    var_meas = (sigma_w ** 2 / (k * R ** 2)) * (2.0 + f ** 2)
    var_bio = icc * (f ** 2)
    return math.sqrt((var_meas + var_bio) / max(N_animals, 1))


def se_amp_noise_across(R, sigma_w, k, N_animals, icc=ICC_F):
    """PASSIVE endpoint: SE on the pooled mean amplitude |R| over N animals (across-animal
    regime — the B1-FEAS pooled-prediction regime). Between-animal idiosyncrasy does NOT cancel
    (no within-individual contrast). Var(amp) = sigma_w^2/k + icc*R^2 (animal idiosyncrasy)."""
    var_meas = sigma_w ** 2 / k
    var_bio = icc * (R ** 2)
    return math.sqrt((var_meas + var_bio) / max(N_animals, 1))


def main(quick=False):
    t0 = time.time()
    import torch
    torch.set_num_threads(int(os.environ.get("OMP_NUM_THREADS", "8")))
    import worm_infer as WI
    WI.STEPS = 120 if quick else 150
    names, chem, gap, sign, idx = load_connectome()
    motifs, selrule = load_primary_motifs(idx)
    pick_offpath_D(motifs, chem, gap, idx, names)
    fwd = Fwd(names, sign)
    n_draws = 10 if quick else 16
    sigmas = [1.0] if quick else [0.5, 1.0]
    print(f"[B1-PERTURB-FEAS] {len(motifs)} PRIMARY motifs, STEPS={WI.STEPS}, "
          f"n_draws={n_draws}, sigmas={sigmas}, models={list(MODELS)}", flush=True)

    out = {"synthetic": True, "silencing_arm": "SIMULATION-ONLY (not in DANDI:001075)",
           "n_motifs": len(motifs), "selection_rule": selrule,
           "noise": dict(sigma_w_median=SIGMA_W_MEDIAN, sigma_w_mean=SIGMA_W_MEAN,
                         rho_intra_1=RHO_INTRA_1, icc_f=ICC_F),
           "models": MODELS, "sigmas": sigmas, "n_draws": n_draws,
           "motif_list": [dict(A=m["A"], B=m["B"], C=m["C"], D=m["D"], meas_AC=m["meas_AC"],
                               n_animals=m["n_animals"], n_trials=m["n_trials"],
                               f_null=m["f_null"], f_twin=m["f_twin"]) for m in motifs],
           "results": {}}

    # realistic experiment sizes to evaluate the CRUX at
    EXP_SIZES = [dict(name="MVE_N10_k8", N=10, k=8),
                 dict(name="mid_N15_k8", N=15, k=8),
                 dict(name="expanded_N20_k16", N=20, k=16)]

    for model_name, theta in MODELS.items():
        # alternatives only at sigma=1.0 to stay bounded; default across both sigmas
        model_sigmas = sigmas if model_name == "saturating" else [sigmas[-1]]
        for sigma in model_sigmas:
            tag = f"{model_name}_sig{sigma}"
            t1 = time.time()
            ens = ensemble(fwd, chem, gap, theta, motifs, sigma, n_draws, seed0=1000, tag=tag)
            # matched-shuffle null only for the default model (bounded)
            shuf = None
            if model_name == "saturating" and sigma == sigmas[-1]:
                shuf = ensemble(fwd, chem, gap, theta, motifs, sigma, n_draws,
                                seed0=5000, shuffle=True, tag=tag + "_shuf")
            R0 = ens["R0"]; fB = ens["fB"]; fD = ens["fD"]      # (draws, motif)
            # per-motif plausible-weight spread (signal) at each endpoint
            f_mean = np.nanmean(fB, axis=0)
            f_sd_w = np.nanstd(fB, axis=0)                       # spread of f across weights
            fD_mean = np.nanmean(fD, axis=0)
            fD_sd_w = np.nanstd(fD, axis=0)
            amp_mean = np.nanmean(np.abs(R0), axis=0)
            amp_sd_w = np.nanstd(np.abs(R0), axis=0)             # spread of passive amp across weights

            per_motif = []
            for mi, m in enumerate(motifs):
                R = m["meas_AC"]                                 # MEASURED/real amplitude anchor
                fm = float(f_mean[mi]); fsdw = float(f_sd_w[mi])
                row = dict(A=m["A"], B=m["B"], C=m["C"], meas_AC=R,
                           f_mean=fm, f_sd_weights=fsdw,
                           fD_mean=float(fD_mean[mi]), fD_sd_weights=float(fD_sd_w[mi]),
                           amp_mean=float(amp_mean[mi]), amp_sd_weights=float(amp_sd_w[mi]),
                           n_animals=m["n_animals"])
                for sz in EXP_SIZES:
                    sw = SIGMA_W_MEDIAN
                    se_f = se_f_noise(R, abs(fm), sw, sz["k"], sz["N"])
                    se_a = se_amp_noise_across(R, sw, sz["k"], sz["N"])
                    # identifiability SNR = plausible-weight spread / measurement SE
                    row[f"snr_pert_{sz['name']}"] = fsdw / se_f if se_f > 0 else np.nan
                    row[f"snr_pass_{sz['name']}"] = (float(amp_sd_w[mi]) / se_a
                                                     if se_a > 0 else np.nan)
                    row[f"se_f_{sz['name']}"] = se_f
                per_motif.append(row)

            # aggregate CRUX summary
            summ = dict(tag=tag, model=model_name, sigma=sigma,
                        f_median=float(np.nanmedian(f_mean)),
                        f_iqr=[float(np.nanpercentile(f_mean, 25)),
                               float(np.nanpercentile(f_mean, 75))],
                        f_sd_weights_median=float(np.nanmedian(f_sd_w)),
                        fD_median=float(np.nanmedian(fD_mean)),
                        fD_sd_weights_median=float(np.nanmedian(fD_sd_w)),
                        amp_sd_weights_median=float(np.nanmedian(amp_sd_w)))
            for sz in EXP_SIZES:
                snr_p = np.array([r[f"snr_pert_{sz['name']}"] for r in per_motif], float)
                snr_a = np.array([r[f"snr_pass_{sz['name']}"] for r in per_motif], float)
                summ[f"pert_snr_median_{sz['name']}"] = float(np.nanmedian(snr_p))
                summ[f"pass_snr_median_{sz['name']}"] = float(np.nanmedian(snr_a))
                summ[f"n_identifiable_pert_{sz['name']}"] = int(np.nansum(snr_p >= 1.0))
                summ[f"n_identifiable_pass_{sz['name']}"] = int(np.nansum(snr_a >= 1.0))
            if shuf is not None:
                fS = shuf["fB"]
                summ["shuffle_f_median"] = float(np.nanmedian(np.nanmean(fS, axis=0)))
                summ["shuffle_f_sd_weights_median"] = float(np.nanmedian(np.nanstd(fS, axis=0)))
            out["results"][tag] = dict(summary=summ, per_motif=per_motif)
            print(f"  {tag:24s} f_med={summ['f_median']:+.3f} "
                  f"fD_med={summ['fD_median']:+.3f} "
                  f"pert_snr(mid)={summ['pert_snr_median_mid_N15_k8']:.2f} "
                  f"pass_snr(mid)={summ['pass_snr_median_mid_N15_k8']:.2f} "
                  f"id_pert/id_pass={summ['n_identifiable_pert_mid_N15_k8']}/"
                  f"{summ['n_identifiable_pass_mid_N15_k8']} [{time.time()-t1:.0f}s]", flush=True)

    outdir = os.path.join(HERE, "outputs"); os.makedirs(outdir, exist_ok=True)
    path = os.path.join(outdir, "perturbation_identifiability.json")
    json.dump(out, open(path, "w"), indent=1, sort_keys=False)
    print(f"\nwall={time.time()-t0:.0f}s  wrote {path} (gitignored; md carries numbers)")
    return out


if __name__ == "__main__":
    main(quick="--quick" in sys.argv)
