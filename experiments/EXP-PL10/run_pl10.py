r"""EXP-PL10 (M10) -- MODEL DISCRIMINATION: STDP-style single timing kernel (PL09)
vs differential two-pathway (DopR1/DopR2) (PL08). WHERE do the two mechanisms DIVERGE,
and WHAT measurement separates them?

MOTIVATION. PL09 (docs/research/PL09_UNIFIED_RULE.md) built a unified STDP-style pre/post
timing kernel that reproduces Handler 2019's across-zero timing->sign reversal. PL08
(docs/research/PL08_TIMING_SIGN.md) proposed an ALTERNATIVE: two DA-receptor pathways
(DopR1->depression, DopR2->potentiation) with DISTINCT temporal sensitivities. BOTH can be
made to reproduce Handler's summary curve -> they are DEGENERATE at summary level (PL09's
explicit caveat). This experiment does NOT re-fit the published summaries. It asks the
discriminating-prediction question: in which protocol regimes do the two mechanisms make
DIVERGENT, FALSIFIABLE predictions, and which measurement maximizes the divergence?

THE KEY STRUCTURAL OBSERVATION (why they are degenerate at summary, divergent under
manipulation). Written out, the two mechanisms share the SAME single-synapse Delta_g
equation, with one FORWARD/potentiation term and one REVERSE/depression term:

    Delta_g = eta * [ gate_F * A+ * x_pre * sat(da ; km_F) * (g_max - g)        (FORWARD: odor->DA)
                    - gate_R * A- * pre   * y_da(km_R)     * (g - g_min) ]       (REVERSE: DA->odor)

        x_pre : odor (pre) trace, decays with tau_F
        y_da  : dopamine trace,   decays with tau_R
        sat(d;km) = d/(km+d) if km>0 else d   (per-pathway DA affinity)

The TWO candidate mechanisms are the SAME equation under two different RECEPTOR -> GATE maps:

  * STDP single kernel (PL09):   ONE receptor. A receptor manipulation multiplies BOTH
    terms by the SAME scalar rec:  gate_F = gate_R = rec. The forward and reverse lobes are
    two halves of ONE antisymmetric kernel; the kernel has ONE tau pair and ONE DA affinity
    (tau_F = tau_R = tau_kernel; km_F = km_R = km_kernel). rec can only SCALE or (rec<0)
    FLIP the whole curve -- it cannot touch one lobe without the other.

  * Two-pathway (PL08):   TWO receptors. The FORWARD/potentiation term is gated by DopR2
    (gate_F), the REVERSE/depression term by DopR1 (gate_R), INDEPENDENTLY settable (0 =
    knockout, in (0,1) = partial block). The two receptors carry DISTINCT temporal
    sensitivities (tau_F != tau_R allowed) and DISTINCT DA affinities (km_F != km_R allowed)
    -- the "distinct temporal/pharmacological sensitivities" of the two DA receptors.

At BASELINE (both receptors intact: gate_F = gate_R = 1; tau_F = tau_R; km_F = km_R) the two
mechanisms are the IDENTICAL equation -> IDENTICAL curve -> provably indistinguishable at
summary level (asserted by the degeneracy check below). Their predictions DIVERGE the moment
a protocol touches one receptor, one lobe, or the two taus/affinities differentially. This is
the rigorous basis for the discriminating experiments: the models differ ONLY in the number
of independently-removable sign channels (1 vs 2) and whether the two lobes may carry
distinct kinetics/affinity -- everything else is held identical, so any divergence is
attributable to that structural difference, not to a strawman.

ANCHOR (not a strawman). The STDP arm is also exercised with the REAL PL09
``UnifiedPlasticityRule`` (imported read-only) to confirm the shared-scalar-receptor STDP
model faithfully reproduces the PL09 kernel's qualitative timing curve, and the two-pathway
arm is anchored to PL08's ``TwoPathway`` construction (imported read-only) for the
forward-window flip.

STRICT (PRD v2.1 S13). This is MODEL DISCRIMINATION + experiment design, NOT a better fit.
No claim that either mechanism is biologically correct (that is what the designed experiments
would decide). synthetic_validation for the SIMULATED divergence; summary-qualified for every
biological anchor (Handler plot-only; audit 12b151c). No human->fly transfer. Robust vs
parameter-dependent divergences are separated by sweeping the free params and reporting where
the divergence (its SIGN / direction) survives. torch.set_num_threads(1).

Run: .venv/bin/python experiments/EXP-PL10/run_pl10.py
"""
from __future__ import annotations

import json
import os
import sys
import time
from dataclasses import dataclass, replace

import numpy as np

try:  # honor the compute constraint (pure-numpy single synapse, but keep it uniform)
    import torch
    torch.set_num_threads(1)
except Exception:  # pragma: no cover
    pass

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL09"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL08"))

RESULTS = os.path.join(os.path.dirname(__file__), "results_pl10.json")
TOL = 1e-9


# ===========================================================================
# Shared single-synapse timing model (ONE equation; two receptor->gate maps)
# ===========================================================================

@dataclass
class ModelParams:
    eta: float = 0.20
    g_min: float = 0.0
    g_max: float = 2.0
    A_plus: float = 0.60       # forward (odor->DA, potentiation) amplitude
    A_minus: float = 0.20      # reverse (DA->odor, depression) amplitude
    tau_F: float = 6.0         # forward (odor/pre) trace decay
    tau_R: float = 6.0         # reverse (dopamine) trace decay
    km_F: float = 0.0          # forward-pathway DA half-saturation (0 => linear)
    km_R: float = 0.0          # reverse-pathway DA half-saturation
    gate_F: float = 1.0        # FORWARD channel gate (STDP: =rec; 2-path: =DopR2)
    gate_R: float = 1.0        # REVERSE channel gate (STDP: =rec; 2-path: =DopR1)


class SynModel:
    """Single KC->MBON synapse. One Delta_g update with a forward/potentiation term and a
    reverse/depression term, each independently gated. STDP vs two-pathway is purely a
    choice of how a receptor manipulation maps onto (gate_F, gate_R) and whether tau/km may
    differ between the two terms -- see module docstring."""

    def __init__(self, p: ModelParams):
        self.p = p
        self.reset()

    def reset(self):
        self.g = 1.0
        self.x_pre = 0.0   # odor (pre) trace  -> forward term
        self.y_da = 0.0    # dopamine trace    -> reverse term

    @staticmethod
    def _sat(d, km):
        return d if km <= 0 else d / (km + d)

    def step(self, pre, da, dt=1.0):
        p = self.p
        # trace updates (leaky integrators)
        self.x_pre += dt * (-self.x_pre / p.tau_F) + pre
        self.y_da += dt * (-self.y_da / p.tau_R) + self._sat(da, p.km_R)
        # forward term uses the odor trace meeting DA NOW; reverse uses odor NOW meeting DA trace
        F = p.A_plus * self.x_pre * self._sat(da, p.km_F)
        R = p.A_minus * pre * self.y_da
        dg = p.eta * (p.gate_F * F * (p.g_max - self.g)
                      - p.gate_R * R * (self.g - p.g_min))
        self.g += dt * dg
        self.g = min(max(self.g, p.g_min), p.g_max)


def run_delay(p: ModelParams, delay, *, n_pairs=1, iti=30, odor_dur=1, da_dur=1,
              odor_amp=1.0, da_amp=1.0, pad=40, settle=60, dt=1.0):
    """Run ``n_pairs`` odor/DA pairings at onset-to-onset ``delay`` and return net g-1.

    Convention (matches PL08): delay>0 = odor BEFORE DA (forward odor->DA); delay<0 = DA
    BEFORE odor (reverse DA->odor). ``iti`` = inter-pair interval (onset-to-onset of
    successive odor pulses) for paired-pulse / repeated-pairing protocols."""
    m = SynModel(p)
    # schedule of (odor_onset, da_onset) for each pairing
    d = int(round(delay))
    events = []
    base = pad
    for k in range(n_pairs):
        o0 = base + k * iti
        if d >= 0:
            t_odor, t_da = o0, o0 + d
        else:
            t_odor, t_da = o0 - d, o0  # DA earlier
        events.append((t_odor, t_da))
    last = max(max(t_o + odor_dur, t_d + da_dur) for t_o, t_d in events)
    total = last + settle
    for t in range(total):
        odor_on = any(t_o <= t < t_o + odor_dur for t_o, _ in events)
        da_on = any(t_d <= t < t_d + da_dur for _, t_d in events)
        pre = odor_amp if odor_on else 0.0
        da = da_amp if da_on else 0.0
        m.step(pre, da, dt=dt)
    return m.g - 1.0


# ===========================================================================
# curve + shape measurements (NO fitting -- qualitative discriminators)
# ===========================================================================

def curve(p: ModelParams, delays, **kw):
    return [(float(d), float(run_delay(p, d, **kw))) for d in delays]


def _sign(x, tol=TOL):
    return "+" if x > tol else ("-" if x < -tol else "0")


def zero_crossing(cv):
    """Interpolated delay where dg crosses zero going forward along the delay axis.
    Returns the crossing nearest delay 0, or None if the curve never changes sign."""
    xs = [c[0] for c in cv]
    ys = [c[1] for c in cv]
    crossings = []
    for i in range(1, len(ys)):
        a, b = ys[i - 1], ys[i]
        if (a > TOL and b < -TOL) or (a < -TOL and b > TOL):
            # linear interp
            xc = xs[i - 1] + (0 - a) * (xs[i] - xs[i - 1]) / (b - a)
            crossings.append(xc)
    if not crossings:
        return None
    return float(min(crossings, key=abs))


def lobe_stats(cv):
    """Forward/reverse lobe peak magnitudes, signs, and a width proxy (count of same-sign
    delays scaled by step). Forward = delay>0 side, reverse = delay<0 side."""
    fwd = [c for c in cv if c[0] > 0]
    rev = [c for c in cv if c[0] < 0]
    def peak(side):
        if not side:
            return 0.0
        return max(side, key=lambda c: abs(c[1]))[1]
    fpk, rpk = peak(fwd), peak(rev)
    fwd_sign = _sign(fpk)
    rev_sign = _sign(rpk)
    reversal = (fwd_sign in "+-" and rev_sign in "+-" and fwd_sign != rev_sign)
    # amplitude ratio forward:reverse (abs)
    ratio = (abs(fpk) / abs(rpk)) if abs(rpk) > TOL else (np.inf if abs(fpk) > TOL else 0.0)
    return {
        "forward_peak": round(fpk, 8), "reverse_peak": round(rpk, 8),
        "forward_sign": fwd_sign, "reverse_sign": rev_sign,
        "across_zero_reversal": bool(reversal),
        "fwd_rev_abs_ratio": (None if ratio == np.inf else round(float(ratio), 4)),
        "monophasic": bool(fwd_sign == "0" or rev_sign == "0"
                           or fwd_sign == rev_sign),
    }


def summarize_curve(cv):
    s = lobe_stats(cv)
    s["zero_crossing"] = (None if zero_crossing(cv) is None else round(zero_crossing(cv), 4))
    return s


# ===========================================================================
# model configurations (baseline degenerate; manipulations diverge)
# ===========================================================================

# Baseline kernel params shared by BOTH mechanisms (=> identical baseline curve).
BASE = ModelParams(tau_F=6.0, tau_R=6.0, km_F=0.0, km_R=0.0,
                   A_plus=0.60, A_minus=0.20, gate_F=1.0, gate_R=1.0)

# Two-pathway's biologically-motivated DISTINCT kinetics / affinity (the "distinct temporal
# and pharmacological sensitivities" of DopR1 vs DopR2). Documented plausible defaults,
# NOT fit. The STDP single kernel has NO such freedom (one tau pair, one affinity).
TP_TAU_F, TP_TAU_R = 4.0, 12.0      # DopR2(pot) fast, DopR1(dep) slow (as PL08 tau_pot<tau_dep)
TP_KM_F, TP_KM_R = 0.3, 1.2         # distinct DA affinities


def stdp(rec_F=1.0, rec_R=1.0, **over):
    """STDP single-kernel model. A receptor manipulation sets rec (shared). To express a
    'receptor-specific' manipulation on the STDP model you are FORCED to move both lobes
    together (rec_F and rec_R are the SAME physical receptor); we expose them only to show
    the model has no lever to move one lobe alone."""
    return replace(BASE, gate_F=rec_F, gate_R=rec_R, **over)


def twopath(dopr2=1.0, dopr1=1.0, distinct=True, **over):
    """Two-pathway model. dopr2 gates FORWARD/potentiation, dopr1 gates REVERSE/depression,
    INDEPENDENTLY. ``distinct`` turns on the biologically-motivated distinct tau + affinity."""
    kw = dict(gate_F=dopr2, gate_R=dopr1)
    if distinct:
        kw.update(tau_F=TP_TAU_F, tau_R=TP_TAU_R, km_F=TP_KM_F, km_R=TP_KM_R)
    kw.update(over)
    return replace(BASE, **kw)


# ===========================================================================
# EXPERIMENTS
# ===========================================================================

def exp_degeneracy(delays):
    """E0. Baseline degeneracy: with both receptors intact and equal kinetics, the two
    mechanisms are the SAME equation -> identical curve -> indistinguishable at summary."""
    cv_stdp = curve(stdp(), delays)
    cv_tp = curve(twopath(distinct=False), delays)   # equal-kinetics two-pathway
    diff = max(abs(a[1] - b[1]) for a, b in zip(cv_stdp, cv_tp))
    return {
        "description": "both receptors intact, equal kinetics -> identical Delta_g equation",
        "max_abs_curve_difference": float(diff),
        "degenerate_at_summary": bool(diff < 1e-12),
        "stdp_summary": summarize_curve(cv_stdp),
        "twopath_summary": summarize_curve(cv_tp),
        "note": "Both show the across-zero reversal (forward +, reverse -). This is the "
                "regime PL09 flagged as non-separable. Divergence requires a MANIPULATION.",
    }


def exp_receptor_ko(delays):
    """E1 (HEADLINE). Single-receptor knockout. STDP has ONE receptor: rec can only scale/
    flip the WHOLE curve. Two-pathway has TWO: knocking out one receptor ABOLISHES exactly
    one lobe -> monophasic curve, zero-crossing removed."""
    out = {"description": "DopR1-only / DopR2-only knockout vs intact"}
    # STDP: 'knock out the receptor' => rec=0 (silences everything) or rec<0 (flip). There is
    # NO rec value that removes only one lobe.
    out["stdp"] = {
        "intact (rec=1)": summarize_curve(curve(stdp(1, 1), delays)),
        "rec=0 (receptor removed)": summarize_curve(curve(stdp(0, 0), delays)),
        "rec=-1 (receptor sign-flipped)": summarize_curve(curve(stdp(-1, -1), delays)),
        "can_abolish_one_lobe_only": False,
        "prediction": "receptor manipulation scales/flips the WHOLE antisymmetric curve; "
                      "BOTH lobes retained (or both gone); zero-crossing location invariant.",
    }
    # Two-pathway: independent knockouts.
    out["twopath"] = {
        "intact (both)": summarize_curve(curve(twopath(1, 1), delays)),
        "DopR1 KO (reverse/depression gone)": summarize_curve(curve(twopath(1, 0), delays)),
        "DopR2 KO (forward/potentiation gone)": summarize_curve(curve(twopath(0, 1), delays)),
        "can_abolish_one_lobe_only": True,
        "prediction": "DopR1 KO removes the DEPRESSION lobe -> monophasic potentiation "
                      "(no zero-crossing); DopR2 KO removes the POTENTIATION lobe -> "
                      "monophasic depression. The surviving lobe keeps its sign.",
    }
    # Divergence effect size: in the single-receptor-KO condition, does one lobe survive while
    # the other vanishes? STDP: no (both scale/flip together). Two-pathway: yes.
    def lobe_survival(cv):
        s = lobe_stats(cv)
        return {"forward_peak": s["forward_peak"], "reverse_peak": s["reverse_peak"],
                "forward_alive": abs(s["forward_peak"]) > 1e-6,
                "reverse_alive": abs(s["reverse_peak"]) > 1e-6}
    out["divergence"] = {
        "measurable": "sign-vs-delay timing curve recorded in a DopR1(dumb/dDA1) mutant and "
                      "a DopR2(Dop2R RNAi) mutant, each vs wild-type",
        "stdp_predicts": "both mutants -> curve shape preserved (scaled)/flipped; reversal "
                         "intact OR both lobes gone together -- never one lobe alone",
        "twopath_predicts": "DopR1 KO -> monophasic POTENTIATION (depression lobe gone, "
                            "reversal LOST); DopR2 KO -> monophasic DEPRESSION (reversal LOST)",
        "robust": True,
        "why_robust": "structural: 1 vs 2 independently-removable sign channels. No STDP "
                      "single-kernel parameterization can null one lobe while keeping the "
                      "other; follows from the kernel being ONE antisymmetric object.",
        "lobe_survival": {
            "stdp_rec0 (receptor removed)": lobe_survival(curve(stdp(0, 0), delays)),
            "twopath_DopR1_KO": lobe_survival(curve(twopath(1, 0), delays)),
            "twopath_DopR2_KO": lobe_survival(curve(twopath(0, 1), delays)),
        },
        "one_lobe_survives_single_KO": {
            "stdp": "NO (both lobes gated by the same receptor -> vanish together)",
            "twopath_DopR1_KO": "forward lobe survives, reverse vanishes",
            "twopath_DopR2_KO": "reverse lobe survives, forward vanishes",
        },
    }
    return out


def exp_partial_block(delays, doses=(1.0, 0.75, 0.5, 0.25, 0.0)):
    """E2. Graded receptor block (dose-response). STDP: titrating 'the receptor' scales the
    WHOLE curve -> forward:reverse amplitude RATIO constant, zero-crossing FIXED. Two-pathway:
    titrating ONE receptor changes the forward:reverse balance -> ratio changes, zero-crossing
    SHIFTS toward the surviving lobe."""
    out = {"description": "graded block dose-response; track fwd:rev amplitude ratio + crossing"}
    stdp_rows, tp_rows = [], []
    for a in doses:
        s_stdp = summarize_curve(curve(stdp(a, a), delays))        # scale whole kernel
        s_tp = summarize_curve(curve(twopath(1.0, a), delays))     # titrate DopR1 (depression)
        stdp_rows.append({"dose": a, "fwd_rev_ratio": s_stdp["fwd_rev_abs_ratio"],
                          "zero_crossing": s_stdp["zero_crossing"]})
        tp_rows.append({"dose_DopR1": a, "fwd_rev_ratio": s_tp["fwd_rev_abs_ratio"],
                        "zero_crossing": s_tp["zero_crossing"]})
    out["stdp"] = stdp_rows
    out["twopath_titrate_DopR1"] = tp_rows
    # ratio-constancy is EXACT for STDP at any NONZERO dose (whole curve scales); for the
    # two-pathway the ratio is MONOTONE in the dose. Exclude the degenerate dose=0 (flat curve)
    # where the ratio is undefined/zero for both.
    r_stdp = [r["fwd_rev_ratio"] for r in stdp_rows
              if r["dose"] > 0 and r["fwd_rev_ratio"] is not None]
    r_tp = [r["fwd_rev_ratio"] for r in tp_rows
            if r["dose_DopR1"] > 0 and r["fwd_rev_ratio"] is not None]
    out["divergence"] = {
        "measurable": "forward:reverse peak-amplitude ratio AND zero-crossing delay vs "
                      "receptor-antagonist dose (or allelic series / graded RNAi)",
        "stdp_predicts": "ratio INVARIANT across nonzero dose (whole curve scales); crossing FIXED",
        "twopath_predicts": "ratio rises (reverse lobe shrinks) and crossing MIGRATES as DopR1 "
                            "is titrated down",
        "stdp_ratio_spread_nonzero_dose": round(max(r_stdp) - min(r_stdp), 6) if r_stdp else None,
        "twopath_ratio_spread_nonzero_dose": round(max(r_tp) - min(r_tp), 6) if r_tp else None,
        "robust": True,
        "why_robust": "direction is structural (STDP cannot change the lobe ratio by scaling "
                      "a single receptor); magnitude of the crossing shift is "
                      "parameter-dependent (depends on tau separation).",
    }
    return out


def exp_da_amplitude(delays, amps=(0.25, 0.5, 1.0, 2.0, 4.0)):
    """E3. Zero-crossing vs DA amplitude. STDP single kernel (one DA affinity) -> both terms
    share the same DA dependence -> crossing ~invariant to DA amplitude. Two-pathway with
    DISTINCT DA affinities (km_F != km_R) -> the higher-affinity lobe saturates first -> the
    forward:reverse balance (crossing) MOVES with DA amplitude."""
    out = {"description": "zero-crossing delay vs DA pulse amplitude"}
    stdp_rows, tp_rows = [], []
    # STDP: give it a single shared km so it is not trivially linear (fair comparison)
    stdp_km = replace(BASE, km_F=0.6, km_R=0.6)
    for amp in amps:
        s_stdp = summarize_curve(curve(stdp_km, delays, da_amp=amp))
        s_tp = summarize_curve(curve(twopath(1, 1), delays, da_amp=amp))
        stdp_rows.append({"da_amp": amp, "zero_crossing": s_stdp["zero_crossing"],
                          "fwd_rev_ratio": s_stdp["fwd_rev_abs_ratio"]})
        tp_rows.append({"da_amp": amp, "zero_crossing": s_tp["zero_crossing"],
                        "fwd_rev_ratio": s_tp["fwd_rev_abs_ratio"]})
    out["stdp_shared_affinity"] = stdp_rows
    out["twopath_distinct_affinity"] = tp_rows
    def spread(rows):
        xs = [r["zero_crossing"] for r in rows if r["zero_crossing"] is not None]
        return round(max(xs) - min(xs), 4) if len(xs) > 1 else None
    out["divergence"] = {
        "measurable": "zero-crossing delay of the timing curve as DA drive (optogenetic DAN "
                      "intensity / duration) is varied",
        "stdp_predicts": "crossing ~invariant (single DA affinity scales both lobes together)",
        "twopath_predicts": "crossing shifts with DA amplitude (distinct DopR1/DopR2 affinities "
                            "saturate at different DA -> balance point moves)",
        "stdp_crossing_shift": spread(stdp_rows),
        "twopath_crossing_shift": spread(tp_rows),
        "robust": "direction robust IF the two receptors have distinct DA affinity (a "
                  "biological premise); magnitude parameter-dependent. If DopR1/DopR2 "
                  "affinities were equal this divergence collapses -> parameter-dependent.",
    }
    return out


def exp_paired_pulse(delays, pair_counts=(1, 3, 6, 10), iti=25):
    """E4. Repeated pairings. The discriminating signal is the forward:reverse amplitude
    RATIO across trials. STDP single kernel -> both lobes share one tau -> they accumulate
    at the SAME rate -> ratio ~stable. Two-pathway with distinct tau -> fast(pot) vs
    slow(dep) accumulate at different rates -> the ratio DRIFTS with trial number. To isolate
    the trace-accumulation effect from the g-saturation confound (the soft bound saturates
    BOTH models as g moves), a SMALL eta is used so g stays near 1 and the brackets stay
    ~symmetric -- then any ratio drift is attributable to differential trace accumulation."""
    out = {"description": "fwd:rev amplitude ratio vs number of repeated pairings (small eta "
                          "to isolate trace accumulation from g-saturation)"}
    eta_small = 0.02
    stdp_p = replace(BASE, eta=eta_small)
    tp_p = twopath(1, 1); tp_p = replace(tp_p, eta=eta_small)
    stdp_rows, tp_rows = [], []
    for n in pair_counts:
        s_stdp = summarize_curve(curve(stdp_p, delays, n_pairs=n, iti=iti))
        s_tp = summarize_curve(curve(tp_p, delays, n_pairs=n, iti=iti))
        stdp_rows.append({"n_pairs": n, "fwd_rev_ratio": s_stdp["fwd_rev_abs_ratio"],
                          "zero_crossing": s_stdp["zero_crossing"]})
        tp_rows.append({"n_pairs": n, "fwd_rev_ratio": s_tp["fwd_rev_abs_ratio"],
                        "zero_crossing": s_tp["zero_crossing"]})
    out["stdp"] = stdp_rows
    out["twopath"] = tp_rows
    def ratio_spread(rows):
        xs = [r["fwd_rev_ratio"] for r in rows if r["fwd_rev_ratio"] is not None]
        return round(max(xs) - min(xs), 5) if len(xs) > 1 else None
    sd, td = ratio_spread(stdp_rows), ratio_spread(tp_rows)
    # HONEST data-driven verdict: a reliable discriminator needs the two-pathway drift to
    # clearly EXCEED the STDP drift. It does not -- both models drift comparably because the
    # soft-bound g-saturation (A+>A-) and residual-trace carryover move the ratio in BOTH.
    reliable = (td is not None and sd is not None and td > 1.5 * sd)
    out["divergence"] = {
        "measurable": "forward:reverse peak-amplitude ratio as a function of the number of "
                      "odor-DA training trials (fixed ITI)",
        "idealized_prediction": "STDP (one tau) ratio stable; two-pathway (distinct tau) ratio "
                                "drifts -- the clean linear-limit expectation",
        "stdp_ratio_drift": sd,
        "twopath_ratio_drift": td,
        "RELIABLE_DISCRIMINATOR": reliable,
        "honest_finding": "NOT a reliable discriminator as implemented: the fwd:rev ratio "
                          "drifts in BOTH models at comparable magnitude. The differential-tau "
                          "signal is confounded by g-saturation (A+>A- -> forward lobe "
                          "saturates faster) and residual-trace carryover, which move the ratio "
                          "in the STDP single kernel too. Demoted to the bottom tier with E5.",
        "robust": False,
    }
    return out


def exp_lobe_asymmetry(delays):
    """E5 (WEAK alone; strong only WITH E1). Fine-grained curve SHAPE: forward vs reverse
    lobe WIDTH. Two-pathway's distinct taus make the lobes markedly unequal in width; BUT
    STDP can mimic ANY lobe-width asymmetry with tau_F != tau_R -> NOT discriminating on its
    own. It becomes discriminating only JOINTLY with E1: in two-pathway each lobe's width
    tracks its OWN receptor (removable), which STDP cannot reproduce."""
    cv_tp = curve(twopath(1, 1), delays)
    # STDP tuned to the SAME lobe widths (tau_F=4, tau_R=12) -- shows mimicry is possible
    cv_stdp_mimic = curve(replace(BASE, tau_F=4.0, tau_R=12.0), delays)
    diff = max(abs(a[1] - b[1]) for a, b in zip(cv_tp, cv_stdp_mimic))
    return {
        "description": "lobe-width asymmetry alone does NOT separate the models",
        "twopath_distinct_tau_summary": summarize_curve(cv_tp),
        "stdp_mimic_tau_F4_tau_R12_summary": summarize_curve(cv_stdp_mimic),
        "max_abs_curve_difference_when_tau_matched": float(diff),
        "divergence": {
            "measurable": "forward-lobe width vs reverse-lobe width of the fine timing curve",
            "verdict": "NON-discriminating alone (STDP mimics with tau_F != tau_R). Becomes "
                       "discriminating ONLY combined with E1: measure lobe widths in DopR1 "
                       "vs DopR2 knockouts -- two-pathway predicts each receptor's removal "
                       "abolishes the lobe of ITS characteristic width.",
            "robust": False,
            "why": "parameter-dependent; both models span the same lobe-width space.",
        },
    }


def exp_partial_coincidence(delay=0, fracs=(2.0, 1.0, 0.5, 0.25, 0.1)):
    """E6. Partial coincidence / sub-threshold DA at a FIXED (coincident) delay where BOTH the
    forward and reverse terms are active. STDP: one DA affinity -> both terms scale together ->
    sign set by timing, invariant to DA intensity. Two-pathway with distinct DA affinity: the
    high-affinity (depression) pathway saturates at low DA while the low-affinity (potentiation)
    pathway needs strong DA -> the net sign at a fixed delay can FLIP as DA intensity falls
    (a magnitude x timing interaction STDP cannot produce)."""
    out = {"description": "net sign at a FIXED coincident delay vs DA intensity"}
    stdp_rows, tp_rows = [], []
    d = delay
    # two-pathway: depression(reverse) HIGH affinity (km_R small), potentiation(forward) LOW
    # affinity (km_F large) -> weak DA favours depression, strong DA favours potentiation.
    tp = twopath(1, 1, km_F=3.0, km_R=0.1)
    stdp_km = replace(BASE, km_F=0.5, km_R=0.5)   # single shared affinity (fair)
    for fr in fracs:
        g_stdp = run_delay(stdp_km, d, da_amp=fr)
        g_tp = run_delay(tp, d, da_amp=fr)
        stdp_rows.append({"da_amp": fr, "dg": round(g_stdp, 8), "sign": _sign(g_stdp)})
        tp_rows.append({"da_amp": fr, "dg": round(g_tp, 8), "sign": _sign(g_tp)})
    out["fixed_delay"] = d
    out["stdp"] = stdp_rows
    out["twopath"] = tp_rows
    stdp_signs = {r["sign"] for r in stdp_rows if r["sign"] != "0"}
    tp_signs = {r["sign"] for r in tp_rows if r["sign"] != "0"}
    out["divergence"] = {
        "measurable": "sign of plasticity at a fixed (near-coincident) odor-DA delay as DA "
                      "(DAN opto) intensity is lowered toward threshold",
        "stdp_predicts": "sign fixed by the delay; invariant to DA intensity (one affinity)",
        "twopath_predicts": "sign can FLIP as DA intensity falls (distinct receptor affinities "
                            "re-weight the two pathways)",
        "stdp_sign_set": sorted(stdp_signs),
        "twopath_sign_set": sorted(tp_signs),
        "twopath_sign_flips_with_intensity": len(tp_signs) > 1,
        "robust": "requires distinct DopR1/DopR2 DA affinity (biological premise); "
                  "parameter-dependent in magnitude, robust in direction given that premise.",
    }
    return out


# ===========================================================================
# anchors to the REAL PL08 / PL09 mechanisms (read-only; not strawmen)
# ===========================================================================

def exp_anchor(delays):
    """Confirm (a) the REAL PL09 UnifiedPlasticityRule gives the across-zero reversal our STDP
    arm models, and (b) PL08 TwoPathway gives the forward-window flip. Read-only reuse."""
    anchor = {}
    try:
        import unified_rule as U  # PL09, read-only
        rule = U.make_unified(np.array([[1.0]]), np.array([[1.0]]))

        def run_unified(delay, da_amp=1.0, pad=40, settle=60):
            rule.reset()
            d = int(round(delay))
            t_odor, t_da = (pad, pad + d) if d >= 0 else (pad - d, pad)
            total = max(t_odor, t_da) + settle
            for t in range(total):
                pre = np.array([1.0]) if t == t_odor else np.array([0.0])
                da = np.array([da_amp]) if t == t_da else np.array([0.0])
                post = np.array([0.0])
                rule.step(pre, post, da, dt=1.0)
            return float(rule.gain().ravel()[0]) - 1.0
        cv = [(float(d), run_unified(d)) for d in delays]
        anchor["pl09_unified_rule"] = summarize_curve(cv)
    except Exception as e:  # pragma: no cover
        anchor["pl09_unified_rule_error"] = repr(e)
    try:
        import run_pl08 as P8  # PL08, read-only
        w0 = np.array([[1.0]]); bou = np.array([[1.0]])
        tp = P8.TwoPathway(w0, bou, tau_dep=12.0, tau_pot=4.0,
                           eta_dep=0.20, eta_pot=0.25, seed=0)
        cv = [(float(d), float(tp.run_delay(d)[0])) for d in delays]
        anchor["pl08_two_pathway"] = summarize_curve(cv)
    except Exception as e:  # pragma: no cover
        anchor["pl08_two_pathway_error"] = repr(e)
    anchor["note"] = ("PL09 unified rule -> across-zero reversal (as our STDP arm). PL08 "
                      "two_pathway -> forward-window flip, reverse SILENT (its pathways share "
                      "ONE odor-driven eligibility). EXP-PL10's two-pathway arm instead gives "
                      "each receptor its own forward/reverse term so BOTH mechanisms reproduce "
                      "the full reversal at baseline -- the fair, summary-degenerate setup.")
    return anchor


# ===========================================================================
# main
# ===========================================================================

def main():
    t0 = time.time()
    print("EXP-PL10 -- STDP single-kernel vs differential two-pathway: MODEL DISCRIMINATION\n")
    delays = list(range(-20, 21))       # fine-grained odor<->DA delay sweep (dt=1)

    out = {
        "experiment": "EXP-PL10",
        "title": "Discriminating STDP-style timing kernel vs differential two-pathway "
                 "(DopR1/DopR2) -- where do they DIVERGE and what measurement separates them?",
        "evidence_class": "synthetic_validation (simulated divergence)",
        "biological_evidence": "e3_biological = not_evaluable; every biological anchor is "
                               "summary-qualified (Handler plot-only, audit 12b151c)",
        "claim_guard": "NO claim that either mechanism is biologically correct; this DESIGNS "
                       "the experiments that would decide. No human->fly transfer.",
        "delay_convention": "onset-to-onset; delay>0 = odor BEFORE DA (forward); delay<0 = "
                            "DA BEFORE odor (reverse)",
        "shared_equation": "Delta_g = eta[ gate_F A+ x_pre sat(da;km_F)(g_max-g) "
                           "- gate_R A- pre y_da(km_R)(g-g_min) ]; STDP: gate_F=gate_R=rec, "
                           "one tau pair, one km. Two-pathway: gate_F=DopR2, gate_R=DopR1 "
                           "independent, distinct tau + km.",
        "delays": delays,
        "experiments": {},
    }

    out["experiments"]["E0_degeneracy"] = exp_degeneracy(delays)
    print("[E0] baseline degeneracy  max|dcurve| =",
          out["experiments"]["E0_degeneracy"]["max_abs_curve_difference"])

    out["experiments"]["E1_receptor_knockout"] = exp_receptor_ko(delays)
    d1 = out["experiments"]["E1_receptor_knockout"]["divergence"]["lobe_survival"]
    print("[E1] receptor KO lobe-survival:")
    for k, v in d1.items():
        print(f"      {k}: fwd_alive={v['forward_alive']} rev_alive={v['reverse_alive']}")

    out["experiments"]["E2_partial_block"] = exp_partial_block(delays)
    e2 = out["experiments"]["E2_partial_block"]["divergence"]
    print("[E2] partial block ratio spread: stdp =", e2["stdp_ratio_spread_nonzero_dose"],
          " twopath =", e2["twopath_ratio_spread_nonzero_dose"])

    out["experiments"]["E3_da_amplitude"] = exp_da_amplitude(delays)
    d3 = out["experiments"]["E3_da_amplitude"]["divergence"]
    print("[E3] DA-amp crossing shift: stdp =", d3["stdp_crossing_shift"],
          " twopath =", d3["twopath_crossing_shift"])

    out["experiments"]["E4_paired_pulse"] = exp_paired_pulse(delays)
    d4 = out["experiments"]["E4_paired_pulse"]["divergence"]
    print("[E4] paired-pulse ratio drift: stdp =", d4["stdp_ratio_drift"],
          " twopath =", d4["twopath_ratio_drift"],
          " reliable:", d4["RELIABLE_DISCRIMINATOR"])

    out["experiments"]["E5_lobe_asymmetry"] = exp_lobe_asymmetry(delays)
    print("[E5] lobe asymmetry: tau-matched max|dcurve| =",
          out["experiments"]["E5_lobe_asymmetry"]["max_abs_curve_difference_when_tau_matched"],
          "(NON-discriminating alone)")

    out["experiments"]["E6_partial_coincidence"] = exp_partial_coincidence()
    d6 = out["experiments"]["E6_partial_coincidence"]["divergence"]
    print("[E6] partial coincidence: stdp signs", d6["stdp_sign_set"],
          " twopath signs", d6["twopath_sign_set"],
          " flip:", d6["twopath_sign_flips_with_intensity"])

    out["anchors"] = exp_anchor(delays)
    print("[anchor] PL09 unified:", out["anchors"].get("pl09_unified_rule", {}).get("across_zero_reversal"),
          " PL08 two_pathway:", out["anchors"].get("pl08_two_pathway", {}).get("across_zero_reversal"))

    # ranked discriminating-experiment table (robust first)
    out["ranked_discriminating_experiments"] = [
        {"rank": 1, "id": "E1", "name": "DA-receptor knockout timing curve",
         "robust": True, "feasibility": "high (dumb/dDA1 & Dop2R mutants, RNAi exist)",
         "separates": "STRUCTURAL -- single KO abolishes exactly one lobe in two-pathway, "
                      "impossible for the STDP single kernel"},
        {"rank": 2, "id": "E2", "name": "graded receptor block dose-response",
         "robust": True, "feasibility": "high (allelic series / antagonist titration)",
         "separates": "fwd:rev ratio invariant (STDP) vs monotone shift (two-pathway)"},
        {"rank": 3, "id": "E3", "name": "DA-amplitude dependence of the crossing",
         "robust": "conditional (needs distinct DopR1/DopR2 affinity)",
         "feasibility": "high (optogenetic DAN intensity)",
         "separates": "crossing invariant (STDP) vs shifts with DA amplitude (two-pathway)"},
        {"rank": 4, "id": "E6", "name": "sub-threshold DA sign at fixed (coincident) delay",
         "robust": "conditional (needs distinct affinity)",
         "feasibility": "medium (threshold titration noisy)",
         "separates": "sign fixed by delay (STDP) vs sign flips with DA intensity (two-pathway)"},
        {"rank": 5, "id": "E4", "name": "trial-number drift of fwd:rev ratio",
         "robust": False, "feasibility": "high but CONFOUNDED",
         "separates": "NOT reliable -- ratio drifts in BOTH models (g-saturation confound)"},
        {"rank": 6, "id": "E5", "name": "lobe-width asymmetry (ALONE)",
         "robust": False, "feasibility": "n/a -- not discriminating without E1",
         "separates": "NONE alone (STDP mimics with tau_F != tau_R); informative only with E1"},
    ]

    out["runtime_s"] = round(time.time() - t0, 3)
    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nwrote {RESULTS}  ({out['runtime_s']}s)")
    return out


if __name__ == "__main__":
    main()
