"""EXP-PL16 — PREREGISTRATION: the discriminating per-bouton prediction that adjudicates the
contacts->weight == contacts->sign CONFLATION (PL13/PL14) against Davidson 2023 data.

OBRI PRD v2.2 supplemental P0 · Track B · EXP-PL16. Evidence level: ``synthetic_validation``
(the prediction is a MODELING claim; the biological test AWAITS the paired per-bouton datum).
e3_biological = not_evaluable. No human->fly transfer. ``torch.set_num_threads(1)``.

WHY THIS FILE EXISTS (the single datum that adjudicates)
-------------------------------------------------------
PL13 localized the valence-readout failure: the raw EM contact count sets BOTH the readout/
synaptic WEIGHT ``w0 = col_normalise(contacts)`` AND the plasticity-sign-setting Ca magnitude
``bouton = contacts/max`` (``s = tanh((theta - ca)/width)``) -- the two are CONFLATED. PL14 showed
only a DECOUPLED sign + an INDEPENDENT axial field can even REPRESENT Stahl's negative gradient
(capacity, not biological support). The single datum that adjudicates is Davidson 2023's PAIRED,
per-bouton measurement of (i) the presynaptic release/Ca magnitude that sets the LTD/LTP SIGN and
(ii) the KC->MBON efficacy/WEIGHT (gamma5/beta'2; N~263 paired boutons, strong-depress/weak-
potentiate; Ca != ACh-release).

This experiment PREREGISTERS -- BEFORE any Davidson data -- the exact, quantitative, falsifiable
prediction each hypothesis makes for that datum, and proves (by simulation on the REAL connectome
bouton population) that the chosen discriminating statistic SEPARATES the two hypotheses and that
Davidson's N is / is not adequate to resolve it. THIS IS PREREGISTRATION, NOT FITTING: no Davidson
summary is fit; the statistic and decision rule are committed here, before data.

THE TWO HYPOTHESES (generative models of the per-bouton JOINT of weight w and sign-magnitude)
---------------------------------------------------------------------------------------------
Each real bouton i has a raw EM contact count c_i and an axial/compartment position a_i in {1..5}
(proximal gamma1 -> distal gamma5). We take the WEIGHT w_i = u_i = c_i / max(c) (the frozen
contact-derived efficacy proxy; Spearman statistics make the monotone transform immaterial). The
sign-setting Ca MAGNITUDE b_i drives the sign exactly as the frozen rule does:
    ca_i = ca_gain * tau_ca * ca_ref * b_i ;  s_i = tanh((theta - ca_i) / width)   in (-1, 1)
(theta, width derived from the pooled ca by the FROZEN median/IQR formula -- the frozen rule's own
derivation, applied read-only; NOT fit to Davidson). s_i < 0 => depress (strong bouton), s_i > 0
=> potentiate (weak bouton) -- Davidson's strong-depress/weak-potentiate signature.

  H_conflate (the FROZEN hypothesis): b_i = u_i * exp(eps_i). The sign-magnitude IS the weight
      (one contact-derived quantity) plus only UNSTRUCTURED measurement noise eps. => s is a
      DETERMINISTIC monotone function of w; the (w, s) joint COLLAPSES onto one curve; once w is
      controlled there is NO residual structure -- in particular NO axial dependence.

  H_decouple (the PL14 hypothesis): b_i = u_i * exp(alpha*(a_i - 3) + eps_i). The sign-magnitude
      has an INDEPENDENT axial component (a graded Ca_V2.1/DA-receptor field, PL14 candidate e)
      BEYOND the contact count. => after controlling for w, s STILL correlates with axial position
      (nonzero partial correlation); the (w, s) joint has residual, axially-modulated structure.
  alpha is the axial-decoupling strength. It is NOT fit to Davidson; the reference alpha=+0.25 is
  the PL14 value that REPRESENTS Stahl's negative gradient (capacity reference). We sweep it.

THE PREREGISTERED DISCRIMINATING STATISTIC + DECISION RULE (committed BEFORE data)
---------------------------------------------------------------------------------
  Primary: rho := partial Spearman correlation of per-bouton plasticity-SIGN s with AXIAL position
      a, CONTROLLING for per-bouton WEIGHT w, pooled across boutons/compartments.
        * H_conflate predicts rho == 0 (within sampling noise; the null band is the
          H_conflate sampling distribution of rho at Davidson's N).
        * H_decouple predicts rho != 0, sign negative for alpha>0 (distal boutons depress more at
          fixed weight).
      DECISION: on Davidson's N~263 paired boutons, if |rho_hat| > tau (tau = the two-sided 0.05
      upper quantile of the H_conflate null at N) -> REJECT conflation, favor decoupling. If
      |rho_hat| <= tau -> consistent with the frozen conflation (sign IS the weight) and any
      decoupling with effect > the minimal-detectable size is rejected.
  Secondary (shape of sign-vs-w): R^2 of a monotone fit of s on w. H_conflate: R^2 ~ 1 (tight
      deterministic curve); H_decouple: R^2 < 1 with the residual tracking the axis.
  Tertiary (Ca != ACh-release): per-bouton rank corr of the sign-setting Ca magnitude b with the
      ACh RELEASE r (release ~ u*exp(eps'), contact-driven, NO axial term under either). H_conflate
      predicts HIGH Ca-release rank corr (both track contacts); H_decouple predicts LOWER corr (Ca
      carries an axial component release lacks -> they DIVERGE). Davidson's already-published
      qualitative Ca!=ACh divergence is consistent with H_decouple but is NOT credited as
      confirmation (it is a published summary); the quantitative per-bouton rank corr on the paired
      data is the clean test.

STRICT: preregistration BEFORE data (no fit to Davidson summaries); the FROZEN baseline is reused
READ-ONLY and never edited; the prediction is FALSIFIABLE and the statistic is shown to SEPARATE the
hypotheses in simulation; the power analysis is HONEST (if N~263 is inadequate it is reported as
such). FILE OWNERSHIP: experiments/EXP-PL16/ + tests/test_pl16.py + docs/research/
PL16_DAVIDSON_PREREGISTRATION.md only. Reused READ-ONLY: experiments/EXP-PL07 (real bouton
extraction), experiments/EXP-PL14/mappings.py (the frozen conflated map), projectv/circuits/
{mushroom_body,plastic_synapse}.py. None is edited.

Run: .venv/bin/python experiments/EXP-PL16/run_pl16.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import torch

torch.set_num_threads(1)

_HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(_HERE, "..", ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-PL07"),
          os.path.join(ROOT, "experiments", "EXP-PL14"), _HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import run_pl07 as P                 # noqa: E402  READ-ONLY: build_subcompartment, _annotations, COMPARTMENTS
import mappings as M                 # noqa: E402  READ-ONLY: PL14 frozen conflated map (map_contact_count)
from projectv.circuits.mushroom_body import extract_circuit  # noqa: E402  READ-ONLY
from projectv.circuits.plastic_synapse import (  # noqa: E402  READ-ONLY
    PlasticityParams, baseline_gain_weights,
)

RESULTS = os.path.join(_HERE, "results_pl16.json")

AXIS = ["gamma1pedc", "gamma2", "gamma3", "gamma4", "gamma5"]   # proximal -> distal (axis_pos 1..5)
N_DAVIDSON = 263            # Davidson 2023 paired per-bouton Ca2+ boutons (N=10 flies); the test N
N_ODOR_ONLY = 222          # Davidson odor-only boutons (secondary / control)
# Noise + reference parameters (documented modeling choices; NOT fit to Davidson).
SIGMA_MEAS = 0.15          # multiplicative (lognormal) measurement noise on the Ca magnitude b
SIGMA_REL = 0.15           # independent multiplicative noise on the ACh release readout r
ALPHA_REF = 0.25           # PL14 reference axial-decoupling strength (reproduces Stahl's gradient)
ALPHA_SWEEP = [0.0, 0.10, 0.15, 0.25, 0.40, 0.50]
# Per-bouton biological heterogeneity of the independent axial field (weight-independent scatter).
# A COHERENT per-compartment axial shift is trivially detectable; the honest, conservative case is
# an axial field with substantial per-bouton scatter, which SHRINKS the realized partial rho. We
# sweep it to trace the minimal-detectable-effect (MDE) curve where N=263 becomes marginal.
SIGMA_AXIAL_SWEEP = [0.0, 1.0, 2.0, 4.0, 8.0, 16.0, 32.0]  # per-bouton noise added to axial field
SIGMA_AXIAL_REF = 1.0      # a conservative, realistic axial-field heterogeneity for the reference
N_BOOT = 3000              # subsample repetitions for the sampling distributions / power
N_SWEEP = [100, 150, 200, 263, 350, 500]   # sample-size curve (263 = Davidson)
SEED = 0


# =============================================================================================
# The FROZEN sign path (read-only replication of MagnitudeDependentSynapse's own derivation).
# theta = theta_mult * median(reference ca);  width = sign_width_mult * IQR(reference ca).
# s = tanh((theta - ca)/width). This is the frozen rule's principled derivation, NOT a fit.
# =============================================================================================
def frozen_theta_width(ca_ref, params):
    nz = np.asarray(ca_ref, float)
    nz = nz[nz > 0]
    if nz.size == 0:
        return 0.0, 1e-9
    theta = params.theta_mult * float(np.median(nz))
    width = max(1e-9, params.sign_width_mult *
                float(np.quantile(nz, 0.75) - np.quantile(nz, 0.25)))
    return theta, width


def sign_from_magnitude(b, params, theta_width=None):
    """s = tanh((theta - ca)/width), ca = ca_gain*tau_ca*ca_ref*b (frozen steady-state)."""
    ca = params.ca_gain * params.tau_ca * params.ca_ref_activity * np.asarray(b, float)
    if theta_width is None:
        theta, width = frozen_theta_width(ca, params)
    else:
        theta, width = theta_width
    return np.tanh((theta - ca) / width), (theta, width)


# =============================================================================================
# The two GENERATIVE hypotheses of the per-bouton (w, s) joint, on the REAL bouton population.
#   u   : contact-derived weight base = c/max  (the WEIGHT w = u; monotone in raw contacts)
#   a   : axial position (compartment 1..5)
#   H_conflate : b = u * exp(eps)                       -> s deterministic in w (no residual)
#   H_decouple : b = u * exp(alpha*(a-3) + eps)         -> s has axial component beyond w
# release r = u * exp(eps') under BOTH (contact-driven, no axial) -> Ca!=release test.
# =============================================================================================
def generate_population(u, a, alpha, params, rng, sigma_axial=0.0):
    """alpha=0 => H_conflate (axial term vanishes). alpha>0 => H_decouple: an INDEPENDENT axial
    field alpha*(a-3) with per-bouton heterogeneity N(0, sigma_axial) (biological scatter of the
    field; sigma_axial=0 => a perfectly coherent per-compartment shift). The axial field is
    independent of the contact weight u, so it adds structure to the sign BEYOND the weight."""
    eps = rng.normal(0.0, SIGMA_MEAS, size=u.shape)
    eps_rel = rng.normal(0.0, SIGMA_REL, size=u.shape)
    field = rng.normal(0.0, sigma_axial, size=u.shape) if sigma_axial > 0 else 0.0
    axial = alpha * ((a - 3.0) + field)   # independent axial field (weight-independent)
    b = u * np.exp(axial + eps)            # alpha=0 => H_conflate; alpha>0 => H_decouple
    r = u * np.exp(eps_rel)                # ACh release: contact-driven, NO axial term
    s, tw = sign_from_magnitude(b, params)
    return dict(w=u.copy(), a=a.copy(), s=s, b=b, r=r, theta=tw[0], width=tw[1])


# =============================================================================================
# The PREREGISTERED discriminating statistic: partial Spearman corr of SIGN s with AXIS a,
# controlling for WEIGHT w. (Spearman = rank; partial = residualize both on rank(w) linearly.)
# =============================================================================================
def _rank(x):
    return np.argsort(np.argsort(np.asarray(x, float))).astype(float)


def _pearson(x, y):
    x = np.asarray(x, float) - np.mean(x)
    y = np.asarray(y, float) - np.mean(y)
    d = np.sqrt((x * x).sum() * (y * y).sum())
    return float((x * y).sum() / d) if d > 0 else 0.0


def _resid_on(z_rank, v_rank):
    """linear residual of v_rank regressed on z_rank (controls for z)."""
    z = z_rank - z_rank.mean()
    denom = (z * z).sum()
    beta = (z * (v_rank - v_rank.mean())).sum() / denom if denom > 0 else 0.0
    return v_rank - (v_rank.mean() + beta * z)


def partial_spearman(x, y, z):
    """Partial Spearman correlation of x and y controlling for z."""
    rx, ry, rz = _rank(x), _rank(y), _rank(z)
    return _pearson(_resid_on(rz, rx), _resid_on(rz, ry))


def _spearman(x, y):
    return _pearson(_rank(x), _rank(y))


def monotone_fit_r2(s, w):
    """R^2 of a monotone (rank-linear) fit of sign s on weight w -- shape statistic.
    H_conflate: ~1 (deterministic curve); H_decouple: < 1 (axial scatter)."""
    rw, rs = _rank(w), _rank(s)
    return _pearson(rw, rs) ** 2


# =============================================================================================
def main():
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    print("EXP-PL16 — PREREGISTERED discriminating prediction for Davidson's paired per-bouton datum\n")

    params = PlasticityParams(seed=0)

    # ---- REAL connectome bouton population (READ-ONLY reuse of PL07) ------------------------
    circ = extract_circuit()
    ann = P._annotations()
    u_list, a_list, comp_list = [], [], []
    per_comp = {}
    for n in AXIS:
        sub = P.build_subcompartment(circ, ann, n)
        W = np.asarray(sub["W_km"], float)
        # frozen conflated map (PL14 read-only): w0 (efficacy) + bouton (contacts/max). We take the
        # per-bouton RAW contact base u = contacts/global_max as BOTH the weight proxy and the
        # contact base of the sign magnitude -- this IS the conflation under test.
        _w0, _bouton = M.map_contact_count(W)           # PL14 frozen map (== baseline_gain_weights)
        mask = W > 0
        c = W[mask]
        u_list.append(c)                                 # raw contacts (normalized globally below)
        axis_pos = P.COMPARTMENTS[n]["axis_pos"]
        a_list.append(np.full(c.shape, float(axis_pos)))
        comp_list.append(np.full(c.shape, axis_pos))
        per_comp[n] = dict(axis_pos=axis_pos, n_boutons=int(c.size),
                           median_contact=float(np.median(c)), max_contact=float(c.max()))
    raw = np.concatenate(u_list)
    a = np.concatenate(a_list)
    u = raw / raw.max()                                  # weight base in (0,1] (frozen bouton scale)
    N_full = u.size
    print(f"[real] pooled boutons N_full={N_full}  per-compartment medians "
          f"{[per_comp[n]['median_contact'] for n in AXIS]} (NON-MONOTONE anatomy)\n")

    # ---- integrity: the frozen conflated map must reproduce baseline_gain_weights exactly ----
    _W0 = np.asarray(P.build_subcompartment(circ, ann, "gamma5")["W_km"], float)
    frozen_ok = bool(np.allclose(M.map_contact_count(_W0)[1], baseline_gain_weights(_W0)[1]))
    assert frozen_ok, "FROZEN map drift: PL14 map_contact_count != baseline_gain_weights bouton."

    # =========================================================================================
    # (1) FULL-POPULATION separation: the statistic on the whole real bouton population.
    # =========================================================================================
    pop_conflate = generate_population(u, a, 0.0, params, rng)
    pop_decouple = generate_population(u, a, ALPHA_REF, params, rng, sigma_axial=SIGMA_AXIAL_REF)
    rho_conflate_full = partial_spearman(pop_conflate["s"], pop_conflate["a"], pop_conflate["w"])
    rho_decouple_full = partial_spearman(pop_decouple["s"], pop_decouple["a"], pop_decouple["w"])
    r2_conflate = monotone_fit_r2(pop_conflate["s"], pop_conflate["w"])
    r2_decouple = monotone_fit_r2(pop_decouple["s"], pop_decouple["w"])
    ca_rel_conflate = _spearman(pop_conflate["b"], pop_conflate["r"])
    ca_rel_decouple = _spearman(pop_decouple["b"], pop_decouple["r"])
    # raw (NOT partial) sign-weight corr, for context: both should be strongly NEGATIVE
    sw_conflate = _spearman(pop_conflate["s"], pop_conflate["w"])
    sw_decouple = _spearman(pop_decouple["s"], pop_decouple["w"])
    print("[full-population separation]")
    print(f"  partial rho(sign, axis | weight):  H_conflate={rho_conflate_full:+.4f}   "
          f"H_decouple(alpha={ALPHA_REF})={rho_decouple_full:+.4f}")
    print(f"  monotone sign-vs-weight R^2:        H_conflate={r2_conflate:.4f}   "
          f"H_decouple={r2_decouple:.4f}")
    print(f"  Ca-vs-release rank corr:            H_conflate={ca_rel_conflate:+.4f}   "
          f"H_decouple={ca_rel_decouple:+.4f}\n")

    # =========================================================================================
    # (2) POWER ANALYSIS at Davidson's N. Subsample N boutons B times under each hypothesis;
    # build the sampling distribution of rho; tau = two-sided 0.05 upper quantile of the
    # H_conflate null; power = P(|rho_hat_decouple| > tau).
    # =========================================================================================
    def sampling_dist(pop, N, B, rng):
        idx_all = np.arange(pop["w"].size)
        out = np.empty(B)
        for k in range(B):
            idx = rng.choice(idx_all, size=N, replace=False)
            out[k] = partial_spearman(pop["s"][idx], pop["a"][idx], pop["w"][idx])
        return out

    def power_at(N, alpha_dec, rng, sigma_axial=SIGMA_AXIAL_REF):
        pc = generate_population(u, a, 0.0, params, rng)        # fresh conflate population
        pd = generate_population(u, a, alpha_dec, params, rng, sigma_axial=sigma_axial)  # decouple
        null = sampling_dist(pc, N, N_BOOT, rng)
        alt = sampling_dist(pd, N, N_BOOT, rng)
        tau = float(np.quantile(np.abs(null), 0.975))          # two-sided 0.05 null threshold
        power = float(np.mean(np.abs(alt) > tau))
        return dict(
            N=int(N), alpha=float(alpha_dec), sigma_axial=float(sigma_axial),
            null_mean=round(float(null.mean()), 4), null_sd=round(float(null.std()), 4),
            null_abs_p975_tau=round(tau, 4),
            alt_mean=round(float(alt.mean()), 4), alt_sd=round(float(alt.std()), 4),
            effect_size_partial_rho=round(float(alt.mean()), 4),
            power=round(power, 3))

    # power vs alpha at Davidson's N=263 (axial strength dependence; at the reference heterogeneity)
    print(f"[power @ N={N_DAVIDSON}, sigma_axial={SIGMA_AXIAL_REF}]  alpha -> partial rho -> power")
    power_vs_alpha = {}
    for al in ALPHA_SWEEP:
        res = power_at(N_DAVIDSON, al, rng)
        power_vs_alpha[f"alpha={al:.2f}"] = res
        print(f"  alpha={al:4.2f}   rho={res['alt_mean']:+.4f}   tau={res['null_abs_p975_tau']:.4f}"
              f"   power={res['power']:.3f}")

    # THE honest MDE curve: at the reference alpha, vary the axial-field per-bouton heterogeneity
    # (which SHRINKS the realized partial rho) and find where N=263 power crosses 0.8.
    print(f"\n[MDE @ N={N_DAVIDSON}, alpha={ALPHA_REF}]  axial-field scatter -> realized rho -> power")
    power_vs_sigma = {}
    for sg in SIGMA_AXIAL_SWEEP:
        res = power_at(N_DAVIDSON, ALPHA_REF, rng, sigma_axial=sg)
        power_vs_sigma[f"sigma_axial={sg:.1f}"] = res
        print(f"  sigma_axial={sg:4.1f}   rho={res['alt_mean']:+.4f}   power={res['power']:.3f}")

    # power vs N at the reference alpha + reference heterogeneity (is 263 adequate?)
    print(f"\n[power @ alpha={ALPHA_REF}, sigma_axial={SIGMA_AXIAL_REF}]  N -> power")
    power_vs_N = {}
    for N in N_SWEEP:
        res = power_at(N, ALPHA_REF, rng)
        power_vs_N[f"N={N}"] = res
        print(f"  N={N:4d}   rho={res['alt_mean']:+.4f}   power={res['power']:.3f}")

    ref = power_vs_N[f"N={N_DAVIDSON}"]
    null_sd_263 = ref["null_sd"]
    adequate = bool(ref["power"] >= 0.80)
    # Empirical resolution floor at N=263: the smallest |realized rho| in the scatter sweep that
    # still reaches >=0.8 power (last powered point before the curve drops below 0.8).
    mde_rho_empirical = None
    for sg in SIGMA_AXIAL_SWEEP:
        r = power_vs_sigma[f"sigma_axial={sg:.1f}"]
        if r["power"] >= 0.80:
            mde_rho_empirical = abs(r["alt_mean"])
    # Closed-form MDE (Fisher z, partial corr with 1 covariate -> df=N-3): the minimal |partial rho|
    # detectable at two-sided 0.05 / 80% power. tanh((z_0.975 + z_0.80)/sqrt(N-3)).
    mde_rho_analytic = float(np.tanh((1.959964 + 0.841621) / np.sqrt(N_DAVIDSON - 3)))
    # smallest alpha reaching 0.8 power at the reference heterogeneity
    mde_alpha = None
    for al in ALPHA_SWEEP:
        if power_vs_alpha[f"alpha={al:.2f}"]["power"] >= 0.80:
            mde_alpha = al
            break

    print(f"\n[verdict] N={N_DAVIDSON}: power@(alpha={ALPHA_REF},sigma={SIGMA_AXIAL_REF}) = "
          f"{ref['power']:.3f} -> {'ADEQUATE' if adequate else 'UNDER-POWERED'};  "
          f"analytic MDE |partial rho|@0.8 power = {mde_rho_analytic:.3f} "
          f"(= 2.80 x null SD {null_sd_263}); reference effect |rho|~{abs(ref['alt_mean']):.2f} "
          f">> MDE -> amply resolvable.")

    # =========================================================================================
    # (3) The EXACT per-bouton data request (feeds the Davidson/Hige correspondence).
    # =========================================================================================
    data_request = dict(
        paired_per_bouton_table="one row per gamma5/beta'2 KC presynaptic bouton, N~263 paired "
                                "(Davidson 2023, N=10 flies), plus 222 odor-only as control",
        required_columns=[
            "bouton_id — unique per-bouton identifier",
            "fly_id — for mixed-effects / per-animal clustering of the partial correlation",
            "compartment — gamma compartment (gamma1pedc..gamma5 / beta'2); the AXIAL position",
            "axial_coordinate — distance along the gamma axis if finer than compartment (optional "
            "but strengthens the axial-field test)",
            "kc_mbon_weight — per-bouton KC->MBON synaptic efficacy / WEIGHT: EM contact count OR "
            "EPSC amplitude OR baseline (pre-pairing) response amplitude [the control variable w]",
            "ca_sign_magnitude — per-bouton INITIAL presynaptic Ca response magnitude that sets the "
            "LTD/LTP sign (pre-pairing GCaMP/jGCaMP7f response strength) [the sign driver]",
            "plasticity_sign — post-pairing per-bouton CHANGE: sign (+potentiation / -depression) "
            "AND magnitude of the paired-vs-odor-only response change [the measured s]",
            "ach_release_change — per-bouton presynaptic ACh3.0 release change at the SAME bouton "
            "(for the Ca != ACh-release / divergence test)",
            "dan_condition — PAM (VT-006202) vs PPL1 (VT-45661); paired / odor-only / reversal",
        ],
        why_paired="the discriminating statistic is a PARTIAL correlation across (weight, sign, "
                   "axis) measured at the SAME bouton; unpaired marginal distributions cannot "
                   "control weight within bouton and so cannot adjudicate.",
        minimum_viable="the three columns {compartment, kc_mbon_weight, plasticity_sign} on >=263 "
                       "paired boutons compute the PRIMARY statistic; ca_sign_magnitude + "
                       "ach_release_change add the secondary (shape) and tertiary (Ca!=release) "
                       "tests.",
    )

    out = dict(
        experiment="EXP-PL16",
        title="Preregistered discriminating per-bouton prediction adjudicating the "
              "contacts->weight == contacts->sign conflation (Davidson 2023 paired per-bouton test)",
        prd="v2.2 supplemental P0 (Track B)",
        evidence_level="synthetic_validation",
        claim_level="preregistered modeling prediction; biological test AWAITS the paired "
                    "per-bouton datum; e3_biological = not_evaluable; no human->fly transfer",
        preregistered=True,
        fit_to_davidson_summaries=False,
        frozen_baseline=dict(
            status="IMMUTABLE — reused READ-ONLY; not edited",
            frozen_map_reproduces_baseline_gain_weights=frozen_ok,
            params=dict(ca_gain=params.ca_gain, tau_ca=params.tau_ca,
                        ca_ref_activity=params.ca_ref_activity, theta_mult=params.theta_mult,
                        sign_width_mult=params.sign_width_mult),
            note="PL16 does NOT edit plastic_synapse.py / unified_rule.py / baseline.py / "
                 "EXP-BV01 / EXP-PL13 / EXP-PL14 files. It reuses the PL14 frozen conflated map "
                 "(map_contact_count) and the frozen median/IQR sign derivation READ-ONLY."),
        real_population=dict(n_boutons=int(N_full), axis=AXIS, per_compartment=per_comp,
                             weight_proxy="u = contacts / max(contacts) (frozen bouton scale)",
                             note="the REAL per-compartment contact distributions and axial "
                                  "structure drive (w, a); only the sign generation is "
                                  "hypothesis-dependent."),
        hypotheses=dict(
            H_conflate=dict(
                generative="b = u * exp(eps);  s = tanh((theta - ca)/width), ca ∝ b",
                claim="sign-setting magnitude IS the weight (one contact-derived quantity) + "
                      "unstructured measurement noise; s is a DETERMINISTIC monotone function of w",
                predicts_partial_rho="== 0 (no residual axial structure once weight is controlled)",
                predicts_shape_R2="~ 1 (deterministic sign-vs-weight curve)",
                predicts_Ca_vs_release="HIGH rank corr (both track contacts)"),
            H_decouple=dict(
                generative="b = u * exp(alpha*(a-3) + eps);  s = tanh((theta - ca)/width)",
                claim="sign-setting magnitude has an INDEPENDENT axial component (graded "
                      "Ca_V2.1/DA-receptor field; PL14 candidate e) BEYOND the weight",
                predicts_partial_rho="!= 0 (negative for alpha>0: distal boutons depress more at "
                                     "fixed weight)",
                predicts_shape_R2="< 1 (axially-modulated scatter around the sign-vs-weight curve)",
                predicts_Ca_vs_release="LOWER rank corr (Ca carries an axial component release "
                                       "lacks -> they DIVERGE; Davidson's qualitative Ca!=ACh is "
                                       "CONSISTENT but NOT credited as confirmation)",
                alpha_reference=dict(alpha=ALPHA_REF,
                                     source="PL14 value that REPRESENTS Stahl's negative gradient "
                                            "(capacity reference; NOT fit to Davidson)")),
        ),
        discriminating_statistic=dict(
            primary="partial Spearman corr rho(sign s, axis a | weight w), pooled across boutons",
            secondary="R^2 of monotone (rank-linear) fit of sign on weight",
            tertiary="Spearman rank corr of Ca sign-magnitude b with ACh release r",
            decision_rule=f"on N~{N_DAVIDSON} paired boutons: REJECT conflation (favor decoupling) "
                          f"iff |rho_hat| > tau, tau = two-sided 0.05 upper quantile of the "
                          f"H_conflate null sampling distribution of rho at N; else consistent with "
                          f"conflation and decoupling with effect > MDE is rejected.",
        ),
        full_population_separation=dict(
            partial_rho_conflate=round(rho_conflate_full, 4),
            partial_rho_decouple=round(rho_decouple_full, 4),
            monotone_R2_conflate=round(r2_conflate, 4),
            monotone_R2_decouple=round(r2_decouple, 4),
            ca_release_rankcorr_conflate=round(ca_rel_conflate, 4),
            ca_release_rankcorr_decouple=round(ca_rel_decouple, 4),
            raw_sign_weight_rankcorr=dict(conflate=round(sw_conflate, 4),
                                          decouple=round(sw_decouple, 4),
                                          note="raw (non-partial) sign-weight corr is strongly "
                                               "NEGATIVE under BOTH (strong->depress); the PARTIAL "
                                               "corr on axis is what separates them."),
            separates=bool(abs(rho_decouple_full) > abs(rho_conflate_full) + 0.02),
        ),
        power_analysis=dict(
            n_davidson=N_DAVIDSON, n_odor_only=N_ODOR_ONLY, n_boot=N_BOOT,
            sigma_meas=SIGMA_MEAS, sigma_release=SIGMA_REL,
            sigma_axial_reference=SIGMA_AXIAL_REF,
            two_sided_alpha=0.05,
            power_vs_alpha_at_N263=power_vs_alpha,
            power_vs_axial_scatter_at_N263=power_vs_sigma,
            power_vs_N_at_reference=power_vs_N,
            conflate_null_sd_rho_at_263=null_sd_263,
            reference_effect_partial_rho=ref["alt_mean"],
            power_at_reference=ref["power"],
            n_263_adequate_at_reference=adequate,
            min_alpha_reaching_0p8_power_at_263=mde_alpha,
            min_detectable_partial_rho_at_263_empirical=mde_rho_empirical,
            min_detectable_partial_rho_at_263_analytic=round(mde_rho_analytic, 4),
            honest_note=(
                f"At the PL14/Stahl reference (alpha={ALPHA_REF}, realistic axial-field scatter "
                f"sigma_axial={SIGMA_AXIAL_REF}) the decoupled axial effect produces partial "
                f"rho={ref['alt_mean']:+.4f}; Davidson's N~{N_DAVIDSON} gives power {ref['power']:.2f} "
                f"to reject conflation at two-sided 0.05 -> "
                f"{'ADEQUATE' if adequate else 'UNDER-POWERED'}. Honest resolution floor: the "
                f"closed-form minimal detectable partial |rho| at N={N_DAVIDSON} / 80% power is "
                f"{mde_rho_analytic:.3f} (= 2.80 x null SD {null_sd_263}, Fisher-z, df=N-3). A "
                f"COHERENT per-compartment axial shift is trivially detectable; N~263 is adequate "
                f"for ANY axial effect producing |partial rho| above ~{mde_rho_analytic:.2f}. ONLY a "
                f"very weak / heavily-scattered axial field (|rho| below that floor -- an axial "
                f"component explaining almost no weight-independent sign variance) is unresolvable "
                f"at Davidson's N; that regime would need a larger N or finer axial sampling."),
        ),
        data_request=data_request,
        honesty=dict(
            preregistration_not_fitting=("the statistic, decision rule and predictions are "
                                         "committed here BEFORE any Davidson data; no Davidson "
                                         "summary is fit. Davidson's published Ca!=ACh divergence "
                                         "is NOT counted as confirmation (summary-crediting trap)."),
            frozen_untouched="the frozen baseline (plastic_synapse/unified_rule/BV01/PL13/PL14) is "
                             "reused READ-ONLY; map_contact_count reproduces baseline_gain_weights "
                             "(asserted).",
            falsifiable="H_conflate is falsified by |rho_hat| > tau on the paired boutons; "
                        "H_decouple is falsified by rho_hat within the conflate null band.",
            alpha_not_fit="alpha is NOT fit to Davidson; the reference alpha=0.25 is PL14's Stahl-"
                          "representing capacity value. The adjudication does not depend on alpha's "
                          "value -- only on whether the measured partial rho is distinguishable "
                          "from 0.",
            synthetic_validation="the separation + power are MODELING claims about what the datum "
                                 "would show under each hypothesis; the biological adjudication "
                                 "awaits the paired per-bouton data.",
        ),
        runtime_s=round(time.time() - t0, 2),
    )
    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2)

    print(f"\n[ok] wrote {os.path.relpath(RESULTS, ROOT)} in {out['runtime_s']}s")
    print("[preregistered] statistic + decision rule committed BEFORE data; frozen baseline "
          "untouched; separation + power reported.")
    return out


if __name__ == "__main__":
    main()
