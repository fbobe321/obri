r"""EXP-BWSI06B -- RELEASE-SIGNATURE RECOVERABILITY: in-silico power pre-test.

OBRI / BWSI Phase II (P0). Evidence level: ``synthetic_validation`` (METHOD validation).
e3_biological = not_evaluable. No external data. NO biological effect size is asserted as
known -- every effect size swept here is ASSUMED and flagged. No mind-upload claim.

WHAT THIS IS (and is NOT)
-------------------------
BWSI-06 asked whether a synapse's prior LIVING release probability (``Pr``) can be predicted
from molecular/structural signatures measured AFTER preservation (active-zone protein
stoichiometry, docked-vesicle count, Ca_v channel number/coupling, AZ area/cleft geometry --
Part A catalogue). The release arm was previously framed as a *designed null*. The director's
scope-correction (BWSI08 schema, 2026-11-17) reframes it as the PRIMARY RECOVERABILITY
HYPOTHESIS: real Pr MIGHT carry a recoverable signature; this is OPEN, not proven either way.

Before anyone measures a single synapse, we must know the recovery STATISTIC itself works. This
file is a pure method-validation, mirroring PL17's discipline:

  * We define the recovery statistic a real experiment would use (Part B design): a multivariate
    regression of withheld living Pr on preserved candidate signatures, evaluated on DISJOINT
    train/test synapses, controlling for the postsynaptic factor (the structurally-recoverable
    receptor-count side, BWSI-05 S11), and scored by held-out partial Spearman rho(pred, Pr |
    postsynaptic) -- required to beat a population-average baseline and an anatomy-only baseline.

  * We PRE-TEST it on LABELED synthetic synapses where a KNOWN subset of signatures carries
    Pr-information at an ASSUMED true partial effect size ``a``, corrupted by measurement noise
    ``sigma`` and preservation degradation (fraction ``f`` of signature variance survives). We
    feed BOTH truths (planted signature vs pure null) and report POWER and FALSE-POSITIVE rate,
    with the detection threshold calibrated UNDER THE NULL (nominal one-sided FPR = 0.05).

The statistic is NOT re-tuned to pass. The generators are LABELED. The question answered is
"IF real Pr has a signature of strength ``a`` with measurement noise ``sigma`` surviving
preservation at fraction ``f``, could this design detect it, and at what N?" -- NOT whether real
release IS or is NOT recoverable (that is biology, and DATA-BLOCKED).

Run: .venv/bin/python experiments/EXP-BWSI06B/exp_bwsi06b_power.py   (deterministic, <6 min)
"""
from __future__ import annotations

import json
import os
import time

import numpy as np

try:  # keep thread count pinned for determinism/reproducibility, like PL17
    import torch
    torch.set_num_threads(1)
except Exception:  # pragma: no cover
    pass

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(_HERE, "..", ".."))
RESULT = os.path.join(_HERE, "result_bwsi06b_power.json")
SEED = 20261117

# ---- fixed reference regime (all ASSUMED, flagged) ------------------------------------------
K_SIG = 6            # candidate signatures measured post-preservation (e.g. AZ area, RIM,
                     # Munc13-1, Ca_v2 count, docked-vesicle count, RIM-BP)
M_PLANTED = 3        # of which this many actually carry Pr-information (the rest are decoys that
                     # track synapse SIZE / the postsynaptic factor but NOT Pr)
RHO_PQ = 0.3         # ASSUMED anatomical covariation between Pr and the postsynaptic factor
                     # (big synapses tend to be big on both sides) -- the confound the partial
                     # correlation must remove. FLAGGED ASSUMPTION.
B_CROSS = 0.4        # ASSUMED cross-loading of signatures on the postsynaptic factor (e.g. AZ
                     # area scales with synapse size, not only Pr). FLAGGED ASSUMPTION.


# =============================================================================================
# Fast rank / partial-Spearman helpers (no scipy dependency on the hot path)
# =============================================================================================
def _rankdata(x: np.ndarray) -> np.ndarray:
    """Average-rank of x (ties -> mean rank). Vectorized."""
    order = np.argsort(x, kind="mergesort")
    ranks = np.empty_like(order, dtype=float)
    ranks[order] = np.arange(1, x.size + 1, dtype=float)
    # resolve ties to average rank
    _, inv, counts = np.unique(x, return_inverse=True, return_counts=True)
    csum = np.cumsum(counts)
    start = csum - counts
    avg = (start + csum + 1) / 2.0  # average rank within each tie group (1-based)
    return avg[inv]


def _resid_on(a: np.ndarray, z: np.ndarray) -> np.ndarray:
    """Residual of a after linear regression on z (with intercept)."""
    Z = np.column_stack([np.ones_like(z), z])
    beta, *_ = np.linalg.lstsq(Z, a, rcond=None)
    return a - Z @ beta


def partial_spearman(x: np.ndarray, y: np.ndarray, z: np.ndarray) -> float:
    """Partial Spearman rho(x, y | z): Pearson corr of rank-residuals of x and y after removing
    the (linear-in-rank) effect of z. Controls for the postsynaptic factor z."""
    rx, ry, rz = _rankdata(x), _rankdata(y), _rankdata(z)
    ex, ey = _resid_on(rx, rz), _resid_on(ry, rz)
    sx, sy = ex.std(), ey.std()
    if sx <= 1e-12 or sy <= 1e-12:
        return 0.0
    return float(np.mean((ex - ex.mean()) * (ey - ey.mean())) / (sx * sy))


# =============================================================================================
# LABELED synthetic generator (release-signature recovery)
# =============================================================================================
def make_dataset(rng, N, a, sigma, f, m, K=K_SIG, rho_pq=RHO_PQ, b_cross=B_CROSS):
    """Generate N synapses with a KNOWN labeling.

    Latent truth per synapse:
      * ``zPr``  -- standardized TRUE living release probability (the withheld quantity).
      * ``q``    -- the postsynaptic factor (receptor count / quantal size), structurally
                    recoverable per BWSI-05 S11; correlated with zPr at ``rho_pq`` (anatomy).

    Candidate signatures (columns of ``sigs``), each a PRESERVED measurement:
      * the first ``m`` are PLANTED: partial loading ``a`` on zPr (beyond q) + cross-loading
        ``b_cross`` on q. So corr(signature, Pr | q) ~ ``a`` BEFORE degradation.
      * the remaining K-m are DECOYS: load only on q (synapse size), zero Pr information.

    Preservation + measurement model (applied to every signature, standardized to unit variance
    first): observed = sqrt(f)*signal + sqrt(1-f)*preservation_noise + N(0, sigma).
    => fraction ``f`` of each signature's variance SURVIVES preservation; the effective partial
    correlation with Pr attenuates to ~ a*sqrt(f)/sqrt(1+sigma^2).

    Returns (zPr, q, sigs). ``a`` and all of {rho_pq, b_cross, sigma, f} are ASSUMPTIONS.
    """
    q = rng.standard_normal(N)
    zPr = rho_pq * q + np.sqrt(max(1e-9, 1.0 - rho_pq ** 2)) * rng.standard_normal(N)
    sigs = np.empty((N, K))
    for j in range(K):
        if j < m:
            # variance budget so Var(raw)=1 with cov(zPr,q)=rho_pq
            resid_var = 1.0 - a ** 2 - b_cross ** 2 - 2.0 * a * b_cross * rho_pq
            resid_sd = np.sqrt(max(1e-6, resid_var))
            raw = a * zPr + b_cross * q + resid_sd * rng.standard_normal(N)
        else:
            resid_sd = np.sqrt(max(1e-6, 1.0 - b_cross ** 2))
            raw = b_cross * q + resid_sd * rng.standard_normal(N)  # decoy: no Pr info
        raw = (raw - raw.mean()) / (raw.std() + 1e-12)
        obs = np.sqrt(f) * raw + np.sqrt(max(0.0, 1.0 - f)) * rng.standard_normal(N)
        obs = obs + sigma * rng.standard_normal(N)
        sigs[:, j] = obs
    return zPr, q, sigs


def _split(N, rng, frac_train=0.6):
    idx = rng.permutation(N)
    k = int(round(frac_train * N))
    return idx[:k], idx[k:]


def recovery_statistic(zPr, q, sigs, rng, cols=None):
    """The recovery statistic a real experiment would compute (Part B design).

    Fit OLS of withheld living zPr on [selected preserved signatures + postsynaptic factor q]
    on a TRAIN split; predict on a DISJOINT TEST split; score with held-out partial Spearman
    rho(pred, zPr | q). ``cols=None`` uses ALL signatures (full model). Controlling for q in BOTH
    the regression and the partial correlation enforces "beyond the postsynaptic factor".
    Returns the held-out partial rho (one-sided statistic; we test rho>0)."""
    N = zPr.size
    tr, te = _split(N, rng)
    S = sigs if cols is None else sigs[:, cols]
    Xtr = np.column_stack([np.ones(tr.size), S[tr], q[tr]])
    Xte = np.column_stack([np.ones(te.size), S[te], q[te]])
    beta, *_ = np.linalg.lstsq(Xtr, zPr[tr], rcond=None)
    pred = Xte @ beta
    return partial_spearman(pred, zPr[te], q[te])


def anatomy_only_statistic(zPr, q, sigs, rng):
    """Anatomy-only baseline: predict Pr from the single anatomical signature (AZ area = column
    0) + postsynaptic factor, same held-out partial-rho scoring. The full model must beat this."""
    return recovery_statistic(zPr, q, sigs, rng, cols=[0])


# =============================================================================================
# POWER / FPR at one (N, a, sigma, f) cell  -- null-calibrated threshold (PL17 discipline)
# =============================================================================================
def cell_power(rng, N, a, sigma, f, m=M_PLANTED, B=300):
    """Feed BOTH truths. Calibrate detection threshold tau = 0.95 quantile of the statistic under
    the NULL (m=0: no signature carries Pr info) -> nominal one-sided FPR 0.05. Then:
      power = P(stat > tau | planted truth, m signatures carry Pr info)
      fpr   = P(stat > tau | an INDEPENDENT null block)   (realized calibration check)
    Also reports the full-model advantage over the anatomy-only baseline under the planted truth.
    """
    # 1. NULL calibration block (m=0): signatures carry no Pr info beyond the q confound.
    null_stats = np.array([
        recovery_statistic(*make_dataset(rng, N, a, sigma, f, m=0), rng=rng)
        for _ in range(B)])
    tau = float(np.quantile(null_stats, 0.95))

    # 2. PLANTED block: m signatures carry Pr info at assumed partial effect a.
    plant_full = np.empty(B)
    plant_anat = np.empty(B)
    for i in range(B):
        zPr, q, sigs = make_dataset(rng, N, a, sigma, f, m=m)
        plant_full[i] = recovery_statistic(zPr, q, sigs, rng)
        plant_anat[i] = anatomy_only_statistic(zPr, q, sigs, rng)
    power = float(np.mean(plant_full > tau))

    # 3. INDEPENDENT null block -> realized FPR (should land near nominal 0.05).
    null_chk = np.array([
        recovery_statistic(*make_dataset(rng, N, a, sigma, f, m=0), rng=rng)
        for _ in range(B)])
    fpr = float(np.mean(null_chk > tau))

    eff_corr = a * np.sqrt(f) / np.sqrt(1.0 + sigma ** 2)  # attenuated partial corr(sig, Pr|q)
    return {
        "power": round(power, 4),
        "fpr": round(fpr, 4),
        "tau": round(tau, 4),
        "planted_stat_median": round(float(np.median(plant_full)), 4),
        "null_stat_median": round(float(np.median(null_stats)), 4),
        "full_beats_anatomy_frac": round(float(np.mean(plant_full > plant_anat)), 4),
        "assumed_partial_effect_a": a,
        "effective_partial_corr_after_preservation": round(float(eff_corr), 4),
    }


# =============================================================================================
def main(B=300):
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    print("EXP-BWSI06B -- release-signature recovery: in-silico POWER pre-test "
          "(ASSUMED effect sizes; method validation only)\n")

    # Reference operating point (all ASSUMED / flagged):
    REF = dict(a=0.3, sigma=0.3, f=0.6)   # moderate signature, moderate noise, 60% survival

    # --- (1) POWER SURFACE over (assumed true partial effect a, N) at reference sigma,f --------
    A_SWEEP = [0.1, 0.2, 0.3, 0.5, 0.7]
    N_SWEEP = [50, 100, 200, 400, 800]
    surface_a_N = {}
    for a in A_SWEEP:
        for N in N_SWEEP:
            surface_a_N[f"a={a},N={N}"] = cell_power(rng, N, a, REF["sigma"], REF["f"], B=B)
    print("[a x N surface] a=0.3,N=200:", surface_a_N["a=0.3,N=200"]["power"],
          "| a=0.5,N=200:", surface_a_N["a=0.5,N=200"]["power"],
          "| a=0.1,N=800:", surface_a_N["a=0.1,N=800"]["power"])

    # --- (2) POWER vs preservation-survival fraction f (the recoverability axis) --------------
    F_SWEEP = [0.1, 0.25, 0.5, 0.75, 1.0]
    vs_f = {f"f={f}": cell_power(rng, 200, REF["a"], REF["sigma"], f, B=B) for f in F_SWEEP}
    print("[vs preservation-survival f @ a=0.3,N=200] "
          + ", ".join(f"{k}:{v['power']}" for k, v in vs_f.items()))

    # --- (3) POWER vs measurement noise sigma -------------------------------------------------
    SIG_SWEEP = [0.1, 0.3, 0.6, 1.0, 1.5]
    vs_sigma = {f"sigma={s}": cell_power(rng, 200, REF["a"], s, REF["f"], B=B) for s in SIG_SWEEP}
    print("[vs measurement noise sigma @ a=0.3,N=200,f=0.6] "
          + ", ".join(f"{k}:{v['power']}" for k, v in vs_sigma.items()))

    # --- (4) "minimum N for 80% power" per assumed effect, at reference sigma,f ---------------
    def min_N_for_power(a, target=0.8, Ns=(50, 100, 150, 200, 300, 400, 600, 800, 1200)):
        for N in Ns:
            c = cell_power(rng, N, a, REF["sigma"], REF["f"], B=B)
            if c["power"] >= target:
                return {"min_N": N, "power_at_min_N": c["power"], "fpr": c["fpr"]}
        return {"min_N": None, "note": f"not reached by N={Ns[-1]} (hopeless at ref sigma,f)",
                "power_at_max_N": c["power"]}
    min_N = {f"a={a}": min_N_for_power(a) for a in [0.1, 0.2, 0.3, 0.5, 0.7]}
    print("[min N for 80% power @ ref]",
          {k: v.get("min_N") for k, v in min_N.items()})

    # --- feasibility verdict --------------------------------------------------------------------
    feasible = [k for k, v in surface_a_N.items() if v["power"] >= 0.8]
    hopeless = [k for k, v in surface_a_N.items() if v["power"] < 0.2]

    out = {
        "experiment": "EXP-BWSI06B",
        "title": "Release-signature recoverability: in-silico power pre-test of the "
                 "preserved-signature -> living-Pr recovery statistic on LABELED synthetic data",
        "evidence_level": "synthetic_validation (method validation)",
        "e3_biological": "not_evaluable",
        "question_A_status": "data_blocked",
        "claim_guard": "Frames the OPEN question. Proves NEITHER that real release probability IS "
                       "recoverable NOR that it is NOT. ALL effect sizes (a, rho_pq, b_cross, "
                       "sigma, f) are ASSUMED and flagged -- no biological effect size is asserted "
                       "as known. The statistic is under test, NOT re-tuned. Both truths fed "
                       "(honest FPR). No external data; no mind-upload claim.",
        "recovery_statistic": {
            "design": "Multivariate OLS of withheld living Pr on preserved candidate signatures + "
                      "postsynaptic factor q, fit on a TRAIN split, scored on a DISJOINT TEST "
                      "split by held-out partial Spearman rho(pred, Pr | q). Must beat a "
                      "population-average baseline (rho=0) and an anatomy-only baseline (AZ area + "
                      "q only). Mirrors PL17/PL16/HUM10 method-validation discipline.",
            "decision_rule": "reject the null (signatures carry no recoverable Pr info) iff the "
                             "held-out statistic exceeds tau = 0.95 quantile of the statistic "
                             "under the NULL (m=0). Nominal one-sided FPR = 0.05 by construction.",
            "leakage_guards": "disjoint train/test synapses; postsynaptic factor controlled in "
                              "both regression and scoring; tau calibrated on independent null "
                              "draws; decoy signatures (track size, not Pr) included.",
        },
        "assumptions_FLAGGED": {
            "a_partial_effect": "ASSUMED signature<->Pr partial correlation (beyond postsynaptic "
                                "factor), BEFORE preservation. The real value is UNKNOWN -- it is "
                                "exactly what BWSI-06 would measure.",
            "f_preservation_survival": "ASSUMED fraction of signature variance surviving "
                                       "fixation/cryo. Anchored to BWSI-05's finding that identity/"
                                       "count survive (high f) but transient release state does not "
                                       "(low f); the true f per signature is UNKNOWN.",
            "sigma_measurement_noise": "ASSUMED per-signature measurement noise (SDS-FRL / array "
                                       "tomography / cryo-EM imprecision).",
            "rho_pq_and_b_cross": "ASSUMED anatomical covariation of Pr with the postsynaptic "
                                  "factor and signature size-loading; the confound the partial "
                                  "correlation removes.",
            "m_planted / K": f"{M_PLANTED} of {K_SIG} candidate signatures carry Pr info; the rest "
                             "are size-tracking decoys. ASSUMED structure.",
        },
        "reference_operating_point": REF,
        "power_surface_assumed_effect_x_N": surface_a_N,
        "power_vs_preservation_survival_f": vs_f,
        "power_vs_measurement_noise_sigma": vs_sigma,
        "min_N_for_80pct_power_at_reference": min_N,
        "feasibility_verdict": {
            "feasible_cells_power_ge_0.8": feasible,
            "hopeless_cells_power_lt_0.2": hopeless,
            "reading": "Detection is feasible when the ASSUMED pre-preservation signature partial "
                       "effect a and the preservation-survival fraction f are large enough that "
                       "the attenuated effective partial correlation a*sqrt(f)/sqrt(1+sigma^2) "
                       "stays well above the null at the achievable synapse count N. It is "
                       "hopeless (power ~ FPR) when a is weak AND/OR f is small (the release signal "
                       "is scrubbed by preservation) -- which is precisely the biological unknown "
                       "BWSI-06 must resolve. Whether REAL Pr sits in the feasible or hopeless "
                       "regime is DATA-BLOCKED.",
        },
        "B_draws_per_cell": B,
        "seed": SEED,
    }
    out["runtime_s"] = round(time.time() - t0, 2)
    with open(RESULT, "w") as fh:
        json.dump(out, fh, indent=2)
    print(f"\nwrote {os.path.relpath(RESULT, ROOT)}  ({out['runtime_s']}s)")
    return out


if __name__ == "__main__":
    main()
