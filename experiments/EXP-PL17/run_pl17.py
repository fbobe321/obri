r"""EXP-PL17 -- MECHANISM-DISCRIMINATION VALIDATION (in-silico recovery / power / FPR).

OBRI PRD plasticity track. Evidence level: ``synthetic_validation`` (METHOD validation).
e3_biological = not_evaluable. No external data. No human->fly transfer.
``torch.set_num_threads(1)``.

WHAT THIS IS (and is NOT)
-------------------------
OBRI holds two PREREGISTERED statistics that are meant to discriminate plasticity mechanisms
once the biological data arrive:

  * PL10 E1 -- receptor-knockout lobe-abolition. On an odor<->DA timing curve recorded in a
    DopR1 mutant and a DopR2 mutant (each vs WT), does a SINGLE knockout abolish exactly ONE
    lobe? Two-pathway predicts yes (DopR1-KO -> monophasic potentiation; DopR2-KO -> monophasic
    depression); the STDP single-kernel predicts NO single KO can null one lobe alone (the whole
    antisymmetric curve scales / flips / dies together).

  * PL16 primary -- partial Spearman corr rho(sign, axis | weight) on Davidson's paired
    per-bouton data. Conflation (sign IS the weight) predicts rho==0; decoupling (an independent
    axial sign field beyond the weight) predicts rho!=0.

Before asking anyone for the data, we must know the statistics THEMSELVES work: on LABELED
synthetic draws from a KNOWN generator, does each statistic RECOVER the true mechanism, with
what power, and -- critically -- what FALSE-POSITIVE rate (does a statistic ever say the wrong
mechanism)? A discriminator that always says "two-pathway" / "decouple" is useless. This file
is a pure method-validation: synthetic generators are LABELED; the statistics are applied
UNCHANGED (imported READ-ONLY from EXP-PL10 / EXP-PL16); nothing is re-tuned to pass.

STRICT. The STATISTICS are under test against known ground truth. NOT re-tuned. Decision
thresholds are fixed a priori (timing: two-sided alpha=0.05 per-lobe t-test; weight-sign:
PL16's preregistered tau = 0.975 quantile of the conflate null). Both truths are fed (honest
FPR, not just power). Failure regimes reported loudly. Frozen baselines + PL08/09/10/14/16
files reused READ-ONLY and untouched.

Run: .venv/bin/python experiments/EXP-PL17/run_pl17.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

try:
    import torch
    torch.set_num_threads(1)
except Exception:  # pragma: no cover
    pass

import scipy.stats as st

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(_HERE, "..", ".."))
for p in (ROOT,
          os.path.join(ROOT, "experiments", "EXP-PL10"),
          os.path.join(ROOT, "experiments", "EXP-PL16"),
          os.path.join(ROOT, "experiments", "EXP-PL07"),
          os.path.join(ROOT, "experiments", "EXP-PL14")):
    if p not in sys.path:
        sys.path.insert(0, p)

# READ-ONLY reuse of the two statistics under test (modules do not run on import).
import run_pl10 as P10                              # noqa: E402  timing model + lobe_stats (PL10)
import run_pl16 as P16                              # noqa: E402  partial_spearman + generators (PL16)
from projectv.circuits.plastic_synapse import PlasticityParams  # noqa: E402  READ-ONLY frozen params

RESULTS = os.path.join(_HERE, "results_pl17.json")
SEED = 0


# =============================================================================================
# AXIS 1 -- TIMING (PL10 E1 receptor-KO lobe-abolition discriminator)
# =============================================================================================
# Ground-truth timing curves from the KNOWN generators (PL10 model, read-only). The forward
# (potentiation) lobe lives at delays>0, the reverse (depression) lobe at delays<0.
DELAYS = list(range(-20, 21))
FWD_WINDOW = [d for d in DELAYS if 1 <= d <= 6]     # forward/potentiation lobe band (peak at +1)
REV_WINDOW = [d for d in DELAYS if -6 <= d <= -1]    # reverse/depression lobe band (peak at -1)


def _lobe_means(param):
    """True per-lobe window-mean magnitude of a generator's timing curve (the per-fly signal
    an experiment would estimate for each lobe)."""
    cv = dict(P10.curve(param, DELAYS))
    fwd = float(np.mean([cv[d] for d in FWD_WINDOW]))
    rev = float(np.mean([cv[d] for d in REV_WINDOW]))
    return fwd, rev


# The experimental triplet {WT, KO_A, KO_B} under each KNOWN truth.
#   STDP single kernel: ONE receptor. One mutant silences the whole kernel (flat), the OTHER
#     mutant is the irrelevant receptor -> curve UNCHANGED. Neither KO is monophasic.
#   Two-pathway: DopR1-KO -> forward-only (reverse/depression lobe abolished); DopR2-KO ->
#     reverse-only (forward/potentiation lobe abolished).
TIMING_TRUTH = {
    "STDP_single_kernel": {
        "WT":        _lobe_means(P10.stdp(1, 1)),
        "KO_A":      _lobe_means(P10.stdp(0, 0)),   # the real receptor -> whole kernel dies (flat)
        "KO_B":      _lobe_means(P10.stdp(1, 1)),   # the irrelevant receptor -> unchanged
    },
    "two_pathway": {
        "WT":        _lobe_means(P10.twopath(1, 1)),
        "KO_A":      _lobe_means(P10.twopath(1, 0)),  # DopR1-KO -> monophasic potentiation (fwd)
        "KO_B":      _lobe_means(P10.twopath(0, 1)),  # DopR2-KO -> monophasic depression (rev)
    },
}


def _classify_condition(fwd_true, rev_true, N, sigma, B, rng, alpha=0.05):
    """Simulate B experiments of a single condition: N flies, each fly reports a per-lobe
    magnitude = true window-mean + N(0, sigma) per-fly biological+measurement noise. A lobe is
    'alive' if a two-sided one-sample t-test (df=N-1) rejects 0 at ``alpha``. Returns boolean
    arrays (fwd_alive, rev_alive) of shape (B,). This IS PL10's E1 reading -- 'is the lobe
    present?' -- made statistical for finite N and noise; the detection rule is NOT tuned."""
    tcrit = st.t.ppf(1 - alpha / 2, N - 1)
    out = []
    for true_mean in (fwd_true, rev_true):
        y = true_mean + rng.normal(0.0, sigma, size=(B, N))
        m = y.mean(axis=1)
        sd = y.std(axis=1, ddof=1)
        se = sd / np.sqrt(N)
        se = np.where(se <= 0, 1e-12, se)
        t = m / se
        out.append(np.abs(t) > tcrit)
    return out[0], out[1]   # fwd_alive, rev_alive


def _timing_confusion(N, sigma, B, rng, alpha=0.05):
    """Full confusion check at one (N, sigma) cell: feed BOTH known truths, apply PL10's E1
    decision under two readings. Returns power (P(call two-pathway | two-pathway truth)) and
    FALSE-POSITIVE rate (P(call two-pathway | STDP truth)) for each reading."""
    res = {}
    for truth, triplet in TIMING_TRUTH.items():
        cond = {}
        for name, (fwd_t, rev_t) in triplet.items():
            fa, ra = _classify_condition(fwd_t, rev_t, N, sigma, B, rng, alpha)
            cond[name] = (fa, ra)
        # monophasic(KO) = exactly one lobe alive.
        def mono_fwd(c):  # forward lobe alive, reverse abolished
            fa, ra = c
            return fa & (~ra)
        def mono_rev(c):
            fa, ra = c
            return (~fa) & ra
        a_mf, a_mr = mono_fwd(cond["KO_A"]), mono_rev(cond["KO_A"])
        b_mf, b_mr = mono_fwd(cond["KO_B"]), mono_rev(cond["KO_B"])
        a_mono = a_mf | a_mr
        b_mono = b_mf | b_mr
        # Reading A (LENIENT): any single KO looks monophasic -> call two-pathway.
        call_tp_A = a_mono | b_mono
        # Reading B (STRICT, the true E1 structural signature): the two KOs abolish
        # COMPLEMENTARY lobes -- one KO forward-only AND the other KO reverse-only.
        call_tp_B = (a_mf & b_mr) | (a_mr & b_mf)
        res[truth] = {"call_two_pathway_lenient": float(call_tp_A.mean()),
                      "call_two_pathway_strict": float(call_tp_B.mean())}
    return {
        "power_lenient": round(res["two_pathway"]["call_two_pathway_lenient"], 4),
        "fpr_lenient":   round(res["STDP_single_kernel"]["call_two_pathway_lenient"], 4),
        "power_strict":  round(res["two_pathway"]["call_two_pathway_strict"], 4),
        "fpr_strict":    round(res["STDP_single_kernel"]["call_two_pathway_strict"], 4),
    }


def run_timing_axis(B=4000):
    rng = np.random.default_rng(SEED)
    # Reference per-lobe magnitudes (what the statistic must detect). The WEAK surviving lobe
    # (two-pathway DopR2-KO reverse ~ -0.014 window-mean) sets the detection floor.
    ref = {truth: {name: {"fwd": round(v[0], 5), "rev": round(v[1], 5)}
                   for name, v in trip.items()} for truth, trip in TIMING_TRUTH.items()}
    weak_lobe = abs(TIMING_TRUTH["two_pathway"]["KO_B"][1])    # reverse survivor of DopR2-KO
    strong_lobe = abs(TIMING_TRUTH["two_pathway"]["KO_A"][0])  # forward survivor of DopR1-KO

    N_SWEEP = [4, 6, 8, 12, 20, 40]
    SIGMA_SWEEP = [0.005, 0.01, 0.02, 0.03, 0.05, 0.08]
    grid = {}
    for N in N_SWEEP:
        for sg in SIGMA_SWEEP:
            cell = _timing_confusion(N, sg, B, rng)
            grid[f"N={N},sigma={sg}"] = cell

    # A plausible Handler-like operating point (clean imaging, ~8-10 flies/point).
    handler_like = _timing_confusion(8, 0.02, B, rng)
    handler_generous = _timing_confusion(12, 0.01, B, rng)

    return {
        "statistic": "PL10 E1 -- receptor-KO lobe abolition (does a single KO abolish exactly "
                     "one lobe?)",
        "decision_readings": {
            "lenient": "call two-pathway if ANY single KO looks monophasic",
            "strict": "call two-pathway ONLY if the two KOs abolish COMPLEMENTARY lobes (one "
                      "forward-only, one reverse-only) -- the actual E1 structural signature",
        },
        "detection_rule": "per lobe: two-sided one-sample t-test (df=N-1) at alpha=0.05 on N "
                          "flies' per-lobe window-mean; lobe 'alive' iff reject 0. NOT tuned.",
        "noise_model": "per-fly Gaussian noise sigma on each lobe's window-mean magnitude; N "
                       "flies per condition; windows fwd=delays[1..6], rev=delays[-6..-1].",
        "ground_truth_lobe_means": ref,
        "detection_floor": {
            "weak_surviving_lobe_DopR2KO_reverse": round(weak_lobe, 5),
            "strong_surviving_lobe_DopR1KO_forward": round(strong_lobe, 5),
            "note": "power is limited by the WEAK reverse survivor (DopR2-KO): detecting its "
                    f"~{weak_lobe:.3f} window-mean against sigma is the binding constraint.",
        },
        "grid_N_sigma": grid,
        "biologically_plausible_operating_points": {
            "handler_like_N8_sigma0.02": handler_like,
            "handler_generous_N12_sigma0.01": handler_generous,
        },
        "B_draws_per_cell": B,
    }


# =============================================================================================
# AXIS 2 -- WEIGHT-SIGN (PL16 partial-correlation rho(sign, axis | weight) discriminator)
# =============================================================================================
AXIS_MEDIANS = [4, 2, 4, 8, 4]   # real per-compartment contact medians (gamma1pedc..gamma5)
SIGMA_LOGC = 0.6                 # per-compartment lognormal contact scatter (shape only)


def _build_pool(n_per_comp, rng):
    """Synthetic but anatomy-faithful bouton pool: 5 compartments with the REAL non-monotone
    contact medians [4,2,4,8,4]; weight u=contacts/max, axis a in {1..5}. Mirrors the real
    PL16 population (verified: full-pool partial rho reproduces PL16's -0.03 / -0.69)."""
    us, as_ = [], []
    for i, m in enumerate(AXIS_MEDIANS):
        c = np.maximum(1.0, np.round(m * np.exp(rng.normal(0.0, SIGMA_LOGC, size=n_per_comp))))
        us.append(c)
        as_.append(np.full(c.shape, i + 1.0))
    raw = np.concatenate(us)
    a = np.concatenate(as_)
    u = raw / raw.max()
    return u, a


def _rho_draw(u, a, alpha, params, rng, sigma_axial, N, sigma_w=0.0):
    """One labeled synthetic Davidson-like draw: subsample N boutons, generate per-bouton signs
    under the LABELED truth (alpha=0 conflate / alpha>0 decouple), apply PL16's partial Spearman
    rho(sign, axis | weight). sigma_w>0 => the WEIGHT is measured with multiplicative error
    (controls for a NOISY weight -- a realistic confound stress test)."""
    idx = rng.choice(u.size, size=N, replace=False)
    pop = P16.generate_population(u[idx], a[idx], alpha, params, rng, sigma_axial=sigma_axial)
    w_ctrl = pop["w"]
    if sigma_w > 0:
        w_ctrl = pop["w"] * np.exp(rng.normal(0.0, sigma_w, size=pop["w"].shape))
    return P16.partial_spearman(pop["s"], pop["a"], w_ctrl)


def _calibrate_tau(u, a, params, rng, N, B, sigma_axial, sigma_w=0.0):
    """PL16's preregistered threshold: tau = 0.975 quantile of |rho| under the CONFLATE null at
    N (so nominal two-sided FPR = 0.05 by construction when calibration matches reality)."""
    null = np.array([_rho_draw(u, a, 0.0, params, rng, sigma_axial, N, sigma_w) for _ in range(B)])
    return float(np.quantile(np.abs(null), 0.975)), null


def run_weightsign_axis(B=2000):
    rng = np.random.default_rng(SEED)
    params = PlasticityParams(seed=0)
    u, a = _build_pool(700, rng)   # pool ~3500 boutons; subsample to Davidson-like N

    ALPHA_REF = 0.25               # PL14/Stahl reference decoupling strength (NOT fit)
    SIGMA_AXIAL_REF = 1.0
    N_DAVIDSON = 263

    # Calibrate tau once under the preregistered (clean-weight) conflate null at N=263.
    tau, null263 = _calibrate_tau(u, a, params, rng, N_DAVIDSON, B, SIGMA_AXIAL_REF, sigma_w=0.0)

    def confusion(N, alpha_dec, sigma_axial, sigma_w, tau_use, B):
        """Labeled confusion at a cell: FPR = P(|rho|>tau | conflate truth); power = P(|rho|>tau
        | decouple truth)."""
        conf = np.array([_rho_draw(u, a, 0.0, params, rng, sigma_axial, N, sigma_w)
                         for _ in range(B)])
        dec = np.array([_rho_draw(u, a, alpha_dec, params, rng, sigma_axial, N, sigma_w)
                        for _ in range(B)])
        return {
            "fpr": round(float(np.mean(np.abs(conf) > tau_use)), 4),
            "power": round(float(np.mean(np.abs(dec) > tau_use)), 4),
            "conflate_rho_mean": round(float(conf.mean()), 4),
            "conflate_rho_sd": round(float(conf.std()), 4),
            "decouple_rho_mean": round(float(dec.mean()), 4),
        }

    # (1) RECOVERY + confusion vs N (reference alpha, reference axial scatter, clean weight).
    conf_vs_N = {}
    for N in [100, 150, 200, 263, 350, 500]:
        tau_N, _ = _calibrate_tau(u, a, params, rng, N, B, SIGMA_AXIAL_REF, sigma_w=0.0)
        c = confusion(N, ALPHA_REF, SIGMA_AXIAL_REF, 0.0, tau_N, B)
        c["tau"] = round(tau_N, 4)
        conf_vs_N[f"N={N}"] = c

    # (2) POWER vs axial-field scatter at N=263 (the MDE / blind-spot regime: a heavily
    # scattered axial field shrinks the realized rho). tau recalibrated per scatter level.
    conf_vs_sigma_axial = {}
    for sg in [0.0, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0]:
        tau_sg, _ = _calibrate_tau(u, a, params, rng, N_DAVIDSON, B, sg, sigma_w=0.0)
        c = confusion(N_DAVIDSON, ALPHA_REF, sg, 0.0, tau_sg, B)
        c["tau"] = round(tau_sg, 4)
        conf_vs_sigma_axial[f"sigma_axial={sg}"] = c

    # (3) BLIND-SPOT STRESS TEST: the control weight is measured with error. Under conflation
    # sign is deterministic in the TRUE weight; controlling for a NOISY weight leaves residual
    # true-weight structure, and because weight is axis-correlated (anatomy), that residual can
    # leak into the partial correlation -> SPURIOUS rho under conflation == FPR inflation. We
    # apply the CLEAN-weight tau (what a preregistration assuming clean weights would use).
    conf_weight_noise = {}
    for sw in [0.0, 0.1, 0.2, 0.4, 0.8]:
        c = confusion(N_DAVIDSON, ALPHA_REF, SIGMA_AXIAL_REF, sw, tau, B)
        conf_weight_noise[f"sigma_w={sw}"] = c

    # (4) THRESHOLD-TRANSFER STRESS: tau calibrated at the assumed measurement noise
    # (sigma_meas=0.15, baked into PL16.generate_population); if the TRUE conflate population is
    # noisier, does the fixed tau still hold FPR at 0.05? generate_population's sigma_meas is
    # fixed inside PL16, so we proxy 'more null dispersion' via axial scatter mismatch: calibrate
    # tau at sigma_axial=1.0 but test a conflate null at the SAME alpha=0 (axial term vanishes at
    # alpha=0, so conflate is invariant to sigma_axial) -> documents that the conflate null is
    # stable. The weight-noise test (3) is the substantive threshold-transfer failure.
    conf_at_ref = confusion(N_DAVIDSON, ALPHA_REF, SIGMA_AXIAL_REF, 0.0, tau, B)

    return {
        "statistic": "PL16 primary -- partial Spearman rho(sign, axis | weight)",
        "decision_rule": "reject conflation (favor decoupling) iff |rho_hat| > tau; tau = 0.975 "
                         "quantile of |rho| under the conflate null at N (preregistered). "
                         "Nominal two-sided FPR = 0.05 by construction when calibration matches.",
        "generators": "LABELED: conflate = b=u*exp(eps) (alpha=0); decouple = b=u*exp(alpha*(a-3)"
                      "+field+eps). PL16 generate_population + partial_spearman, read-only.",
        "pool": {"n_boutons": int(u.size), "axis_medians": AXIS_MEDIANS,
                 "note": "anatomy-faithful synthetic pool; reproduces PL16 full-pool separation."},
        "reference": {"alpha_decouple": ALPHA_REF, "sigma_axial": SIGMA_AXIAL_REF,
                      "n_davidson": N_DAVIDSON, "tau_at_263_cleanweight": round(tau, 4),
                      "conflate_null_sd_at_263": round(float(null263.std()), 4)},
        "confusion_vs_N": conf_vs_N,
        "confusion_vs_axial_scatter_at_263": conf_vs_sigma_axial,
        "BLIND_SPOT_weight_measured_with_error_at_263": {
            "description": "conflate truth + control weight measured with multiplicative error "
                           "sigma_w, scored against the CLEAN-weight tau. FPR inflation here = "
                           "the partial-corr test is confounded when the weight proxy is noisy "
                           "and axis-correlated.",
            "cells": conf_weight_noise,
        },
        "reference_cell_confusion": conf_at_ref,
        "B_draws_per_label_per_cell": B,
    }


# =============================================================================================
def main():
    t0 = time.time()
    print("EXP-PL17 -- mechanism-discrimination VALIDATION (recovery / power / FPR)\n")

    timing = run_timing_axis(B=4000)
    print("[TIMING / PL10 E1]  Handler-like (N=8, sigma=0.02):",
          timing["biologically_plausible_operating_points"]["handler_like_N8_sigma0.02"])

    weight = run_weightsign_axis(B=2000)
    print("[WEIGHT-SIGN / PL16]  reference N=263:", weight["reference_cell_confusion"])
    print("[WEIGHT-SIGN / PL16]  BLIND-SPOT weight noise:",
          {k: v["fpr"] for k, v in
           weight["BLIND_SPOT_weight_measured_with_error_at_263"]["cells"].items()})

    out = {
        "experiment": "EXP-PL17",
        "title": "In-silico recovery / power / false-positive validation of the two "
                 "preregistered mechanism-discrimination statistics (PL10 E1 receptor-KO; "
                 "PL16 partial-correlation) on LABELED synthetic ground truth",
        "evidence_level": "synthetic_validation (method validation)",
        "claim_guard": "The STATISTICS are under test, not re-tuned. Synthetic generators are "
                       "LABELED. Both truths fed (honest FPR). No external data; no human->fly "
                       "transfer; e3_biological = not_evaluable.",
        "reused_read_only": ["experiments/EXP-PL10/run_pl10.py",
                             "experiments/EXP-PL16/run_pl16.py",
                             "projectv/circuits/plastic_synapse.py (PlasticityParams)"],
        "timing_axis_PL10_E1": timing,
        "weight_sign_axis_PL16_partialcorr": weight,
    }
    out["runtime_s"] = round(time.time() - t0, 2)
    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nwrote {os.path.relpath(RESULTS, ROOT)}  ({out['runtime_s']}s)")
    return out


if __name__ == "__main__":
    main()
