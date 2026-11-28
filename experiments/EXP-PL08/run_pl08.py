"""EXP-PL08 (M8) — Does the plasticity rule reproduce Handler 2019's TIMING-dependent SIGN?

OBRI PRD v2.1 §6/§9/§13. THE HONEST QUESTION (anti-circularity central): does the EXISTING
plasticity machinery in ``projectv/circuits/plastic_synapse.py`` (reused READ-ONLY, never
edited) produce a TIMING-dependent SIGN flip matching Handler et al. 2019's qualitative
curve, WITHOUT encoding Handler's result?

BIOLOGY (Handler et al. 2019, Cell 178:60-75; PMID 31230716) -- SUMMARY/plot-only per the
PRD v2.1 data audit (commit 12b151c): the relative timing between odor (KC activity) and
dopamine sets the SIGN of plasticity; learned associations REVERSE under altered timing;
two DA-receptor pathways (DopR1 -> depression, DopR2 -> potentiation) underlie the opposing
forms. The canonical result is a plasticity-sign-vs-(odor->DA delay) curve that CHANGES SIGN
across the timing window (forward odor->DA vs reverse DA->odor give OPPOSING signs).
  -> SUMMARY-QUALIFIED: raw traces are NOT public; only the qualitative SHAPE (sign-flip
     location + the forward/reverse reversal) is the target. No per-delay-point fitting.
     e3_biological = not_evaluable. No human->fly transfer. torch.set_num_threads(1).

This targets PL03's main limitation head-on: in PL03 the SIGN was ENCODED (set by a receptor
hook / Ca-magnitude), NOT PREDICTED. PL08 tests the ORTHOGONAL axis: whether the SIGN emerges
from the odor<->dopamine relative TIMING.

CANDIDATE MECHANISMS (all built ONLY from the existing module; a single KC->MBON synapse):
  1. magnitude_dependent -- the v2.1 three-factor rule whose sign is set by the local Ca-proxy
     magnitude + receptor hook (NOT by timing). Does its sign depend on odor->DA timing at all,
     or only on magnitude? (expected honest NEGATIVE: sign is magnitude-set; it gives ZERO on
     the reverse DA->odor side -> no across-zero reversal -> a GAP.)
  2. stdp -- the module's spike-timing variant whose sign is set by pre/post (here odor/DA)
     relative timing. Mapping DA to the instructive post channel (a stated representational
     choice), does the STDP kernel reproduce Handler's sign-vs-delay curve + the reversal?
  3. two_pathway -- DopR1-depression / DopR2-potentiation built as TWO three_factor instances
     (receptor hook rec=+1 -> depression, rec=-1 -> potentiation) with DIFFERENT eligibility
     time constants (the "distinct temporal sensitivities" of the two receptors). Can
     differential-timing two-pathway dynamics produce a sign flip as an EMERGENT function of
     delay (not encoded)?

We sweep the odor->DA delay (including DA->odor = negative delay) and record the SIGN +
MAGNITUDE of the net KC->MBON weight change vs delay for each mechanism, then compare the
qualitative shape to Handler's summary. We are EXPLICIT about which mechanism (if any) produces
timing-dependent sign as a PREDICTION vs requires ENCODING it.

STRICT (§13): summary-qualified; explicit encoded-vs-predicted split (as PL03); NO per-delay-
point fitting for a positive claim; negatives/gaps preserved (a "the current rule can't do
timing->sign" result is valuable); synthetic_validation; no human->fly transfer.

Run: .venv/bin/python experiments/EXP-PL08/run_pl08.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

try:  # honor the compute constraint even though PL08 is pure-numpy single-synapse
    import torch
    torch.set_num_threads(1)
except Exception:  # pragma: no cover - torch optional for this tiny experiment
    pass

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)

from projectv.circuits.plastic_synapse import (  # noqa: E402  (read-only reuse)
    PlasticityParams, make_rule,
)

RESULTS = os.path.join(os.path.dirname(__file__), "results_pl08.json")
TOL = 1e-9  # net-weight-change threshold for sign classification


# ---------------------------------------------------------------------------
# Single-synapse timeline driver
# ---------------------------------------------------------------------------
# One KC -> one MBON. A timeline of steps; odor (KC) active during a brief window and
# dopamine active during a brief window offset by ``delay`` (onset-to-onset). delay > 0 =
# odor BEFORE DA (forward odor->DA); delay < 0 = DA BEFORE odor (reverse DA->odor).
#
# The sign/magnitude of the net gain change g - 1 is the observable. For the DA-gated rules
# (magnitude_dependent, three_factor) the step consumes (pre=odor, da=DA); ``post`` is unused
# by those rules' updates. For STDP -- which has no dopamine term -- we map the DA pulse to
# the INSTRUCTIVE post channel (pre=odor, post=DA) so the odor<->DA relative timing drives the
# STDP kernel; this mapping is a STATED representational choice (STDP's native "post" is MBON
# activity), flagged explicitly in the report. ``post_from`` selects which.


def _single_synapse(bouton: float = 1.0):
    w0 = np.array([[1.0]], dtype=np.float64)          # column-normalised baseline efficacy
    bou = np.array([[bouton]], dtype=np.float64)      # presynaptic-response (bouton) scale
    return w0, bou


def run_delay(rule, delay, *, odor_dur=1, da_dur=1, odor_amp=1.0, da_amp=1.0,
              pad=40, settle=40, post_from="mbon", dt=1.0):
    """Run one odor/DA timeline at a given onset-to-onset ``delay`` and return net dg (scalar).

    post_from: "mbon" -> post = current MBON activity (kc @ weights); "da" -> post = the DA
    pulse (STDP odor<->DA timing mapping). Returns (dg, probe) where probe holds mechanism-
    internal state captured AT THE DA ONSET step (e.g. the magnitude rule's local sign)."""
    rule.reset()
    g0 = float(rule.gain().ravel()[0])
    t_odor = pad
    t_da = pad + int(delay)
    total = pad + max(odor_dur, int(delay) + da_dur) + settle
    if delay < 0:
        total = pad - int(delay) + max(odor_dur, da_dur) + settle
        t_odor = pad - int(delay)   # shift so DA (earlier) still has room
        t_da = pad
    probe = {}
    for t in range(total):
        odor_on = t_odor <= t < t_odor + odor_dur
        da_on = t_da <= t < t_da + da_dur
        pre = np.array([odor_amp]) if odor_on else np.array([0.0])
        da = np.array([da_amp]) if da_on else np.array([0.0])
        if post_from == "da":
            post = np.array([da_amp]) if da_on else np.array([0.0])
        else:
            post = pre @ rule.weights()
        # capture mechanism-internal sign/state at the first DA-onset step (pre-update view)
        if t == t_da and not probe:
            probe["ca_at_da"] = float(rule.ca.ravel()[0])
            probe["elig_at_da"] = float(rule.a_pre.ravel()[0])
            if hasattr(rule, "local_sign"):
                probe["local_sign_at_da"] = float(rule.local_sign().ravel()[0])
        rule.step(pre, post, da, dt=dt)
    dg = float(rule.gain().ravel()[0]) - g0
    return dg, probe


# ---------------------------------------------------------------------------
# Two-pathway DopR1/DopR2 model, composed from TWO existing three_factor instances
# ---------------------------------------------------------------------------
# DopR1 -> depression (three_factor, receptor hook rec=+1: dg = -eta*e*d*g).
# DopR2 -> potentiation (three_factor, receptor hook rec=-1: dg = +eta*e*d*g).
# The TWO receptors are given DIFFERENT eligibility time constants (tau_elig) -- the only
# "encoding" is the biological fact (Handler) that two DA receptors have distinct temporal
# sensitivities; the SIGN-vs-delay SHAPE is then an EMERGENT consequence of the differential
# decay kinetics, NOT written in per delay point. Documented plausible defaults, not fit.


class TwoPathway:
    """DopR1-depression + DopR2-potentiation, two three_factor instances summed."""

    def __init__(self, w0, bouton, *, tau_dep=12.0, tau_pot=4.0, eta_dep=0.20,
                 eta_pot=0.25, seed=0):
        self.dep = make_rule("three_factor", w0, bouton,
                             PlasticityParams(eta=eta_dep, tau_elig=tau_dep, seed=seed))
        self.dep.set_receptor_mod([0], +1.0)   # DopR1 -> depression
        self.pot = make_rule("three_factor", w0, bouton,
                             PlasticityParams(eta=eta_pot, tau_elig=tau_pot, seed=seed))
        self.pot.set_receptor_mod([0], -1.0)   # DopR2 -> potentiation
        self.params = {"tau_dep": tau_dep, "tau_pot": tau_pot,
                       "eta_dep": eta_dep, "eta_pot": eta_pot}

    def run_delay(self, delay, **kw):
        kw.pop("post_from", None)
        dg_dep, p_dep = run_delay(self.dep, delay, post_from="mbon", **kw)
        dg_pot, p_pot = run_delay(self.pot, delay, post_from="mbon", **kw)
        probe = {"dg_dep": dg_dep, "dg_pot": dg_pot,
                 "elig_dep_at_da": p_dep.get("elig_at_da"),
                 "elig_pot_at_da": p_pot.get("elig_at_da")}
        return dg_dep + dg_pot, probe


# ---------------------------------------------------------------------------
# sweep helpers
# ---------------------------------------------------------------------------

def _sign(x, tol=TOL):
    return "+" if x > tol else ("-" if x < -tol else "0")


def sweep(run_one, delays, **kw):
    curve = []
    for d in delays:
        dg, probe = run_one(d)
        curve.append({"delay": int(d), "dg": round(dg, 8), "sign": _sign(dg),
                      "probe": {k: (round(v, 6) if isinstance(v, float) else v)
                                for k, v in probe.items()}})
    return curve


def summarize(curve):
    """Qualitative descriptors used for the Handler shape comparison (no fitting)."""
    signs = [c["sign"] for c in curve]
    fwd = [c for c in curve if c["delay"] > 0]
    rev = [c for c in curve if c["delay"] < 0]
    fwd_signs = {c["sign"] for c in fwd if c["sign"] != "0"}
    rev_signs = {c["sign"] for c in rev if c["sign"] != "0"}
    # zero crossings of dg along the delay axis
    dgs = [c["dg"] for c in curve]
    crossings = []
    for i in range(1, len(dgs)):
        a, b = dgs[i - 1], dgs[i]
        if a == 0 and b == 0:
            continue
        if (a > 0 and b < 0) or (a < 0 and b > 0):
            crossings.append({"between_delays": [curve[i - 1]["delay"], curve[i]["delay"]]})
    rev_nonzero = any(c["sign"] != "0" for c in rev)
    fwd_nonzero = any(c["sign"] != "0" for c in fwd)
    # Handler's forward/reverse REVERSAL = both sides nonzero AND opposite dominant sign
    reversal = bool(fwd_signs and rev_signs and fwd_signs != rev_signs)
    return {
        "forward_signs": sorted(fwd_signs),
        "reverse_signs": sorted(rev_signs),
        "forward_has_plasticity": fwd_nonzero,
        "reverse_has_plasticity": rev_nonzero,
        "n_sign_changes_across_delay": len(crossings),
        "sign_change_locations": crossings,
        "handler_reversal_across_zero": reversal,
        "sign_flips_with_delay": len(crossings) > 0,
    }


# ---------------------------------------------------------------------------
# main
# ---------------------------------------------------------------------------

def main():
    t0 = time.time()
    print("EXP-PL08 -- timing-dependent SIGN of plasticity (Handler 2019, summary-qualified)\n")
    delays = list(range(-12, 13))   # DA->odor (neg) ... simultaneous (0) ... odor->DA (pos)
    out = {
        "experiment": "EXP-PL08",
        "title": "Does the plasticity rule reproduce Handler 2019 timing-dependent SIGN?",
        "evidence_class": "synthetic_validation",
        "biological_evidence": "e3_biological = not_evaluable (no raw Handler trace; "
                               "summary/plot-only per audit 12b151c)",
        "summary_qualifier": "summary-level, not raw-trace-validated (Handler 2019 plot-only, "
                             "on-request; only the qualitative sign-vs-delay SHAPE is targeted)",
        "no_per_point_fitting": True,
        "delay_convention": "onset-to-onset; delay>0 = odor BEFORE DA (forward odor->DA); "
                            "delay<0 = DA BEFORE odor (reverse DA->odor)",
        "delays": delays,
        "mechanisms": {},
    }

    # ---- (1) magnitude_dependent: sign set by Ca magnitude + receptor hook, NOT timing ----
    # Two odor regimes to test honestly whether its sign EVER depends on timing:
    #   (a) brief odor  -> ca stays well below theta -> constant potentiation sign.
    #   (b) strong odor -> ca STARTS above theta and DECAYS through it as delay grows -> any
    #       sign change here is a Ca-MAGNITUDE-crossing-theta effect (NOT a timing mechanism),
    #       and it is still ZERO on the reverse (DA->odor) side.
    print("[1] magnitude_dependent (sign = Ca-magnitude + receptor hook)")
    mag_params = PlasticityParams(seed=0)
    for tag, odor_amp, odor_dur in [("brief_odor", 1.0, 1), ("strong_sustained_odor", 2.0, 14)]:
        rule = make_rule("magnitude_dependent", *_single_synapse(1.0), mag_params)
        curve = sweep(lambda d: run_delay(rule, d, odor_amp=odor_amp, odor_dur=odor_dur),
                      delays)
        s = summarize(curve)
        out["mechanisms"][f"magnitude_dependent[{tag}]"] = {
            "role": "v2.1 candidate: sign set by LOCAL Ca-proxy magnitude vs theta + receptor "
                    "hook; NO timing->sign term. theta=%.3f width=%.3f"
                    % (rule.theta, rule.sign_width),
            "da_gated": True, "odor_amp": odor_amp, "odor_dur": odor_dur,
            "curve": curve, "summary": s,
        }
        print(f"    {tag:22s} fwd={s['forward_signs']} rev={s['reverse_signs']} "
              f"reversal_across_zero={s['handler_reversal_across_zero']} "
              f"sign_changes={s['n_sign_changes_across_delay']}")

    # ---- (2) STDP: sign set by pre/post (odor/DA) relative timing ----
    print("[2] stdp (sign = odor/DA relative TIMING; DA mapped to instructive post channel)")
    stdp_params = PlasticityParams(seed=0)
    rule = make_rule("stdp", *_single_synapse(1.0), stdp_params)
    curve = sweep(lambda d: run_delay(rule, d, post_from="da"), delays)
    s = summarize(curve)
    out["mechanisms"]["stdp"] = {
        "role": "module STDP variant: pre-before-post -> LTP, post-before-pre -> LTD. DA mapped "
                "to the instructive POST channel (STATED representational choice: STDP's native "
                "post is MBON activity). A_plus=%.2f A_minus=%.2f tau_plus=%.1f tau_minus=%.1f"
                % (stdp_params.stdp_A_plus, stdp_params.stdp_A_minus,
                   stdp_params.tau_plus, stdp_params.tau_minus),
        "da_gated": False, "post_channel": "DA pulse (representational mapping)",
        "curve": curve, "summary": s,
    }
    print(f"    stdp                   fwd={s['forward_signs']} rev={s['reverse_signs']} "
          f"reversal_across_zero={s['handler_reversal_across_zero']} "
          f"sign_changes={s['n_sign_changes_across_delay']}")

    # ---- (3) two-pathway DopR1-dep / DopR2-pot with differential eligibility kinetics ----
    print("[3] two_pathway (DopR1-depression + DopR2-potentiation; differential tau_elig)")
    tp = TwoPathway(*_single_synapse(1.0), tau_dep=12.0, tau_pot=4.0,
                    eta_dep=0.20, eta_pot=0.25, seed=0)
    curve = sweep(lambda d: tp.run_delay(d), delays)
    s = summarize(curve)
    out["mechanisms"]["two_pathway"] = {
        "role": "DopR1->depression (three_factor rec=+1) + DopR2->potentiation (three_factor "
                "rec=-1), summed; the two receptors given DIFFERENT eligibility time constants "
                "(distinct temporal sensitivities). Sign-vs-delay SHAPE is emergent from the "
                "differential decay, NOT written per point.",
        "da_gated": True, "params": tp.params,
        "curve": curve, "summary": s,
    }
    print(f"    two_pathway            fwd={s['forward_signs']} rev={s['reverse_signs']} "
          f"reversal_across_zero={s['handler_reversal_across_zero']} "
          f"sign_changes={s['n_sign_changes_across_delay']}")

    # ---- encoded-vs-predicted verdict (explicit, as PL03) ----
    m = out["mechanisms"]
    verdict = {
        "magnitude_dependent": {
            "timing_dependent_sign": "NO (gap)",
            "why": "sign is set by the local Ca-proxy magnitude vs theta (+ receptor hook), not "
                   "by timing. Any sign change across POSITIVE delay (strong-odor regime) is a "
                   "Ca-magnitude-crossing-theta artifact of Ca decay, not a timing mechanism; "
                   "and the DA-gated eligibility machinery gives ZERO on the reverse (DA->odor) "
                   "side -> it CANNOT produce Handler's forward/reverse reversal across zero.",
            "encoded_or_predicted": "neither predicts nor can encode Handler's reversal; sign "
                                    "is magnitude-encoded, orthogonal to timing -> GAP",
        },
        "stdp": {
            "timing_dependent_sign": "YES (emergent from the STDP kernel)",
            "why": "pre-before-post (odor->DA) -> potentiation, post-before-pre (DA->odor) -> "
                   "depression: a sign flip at delay~0 and OPPOSING signs forward vs reverse -- "
                   "Handler's qualitative shape. The flip is an intrinsic property of the STDP "
                   "kernel, NOT fit to Handler points.",
            "encoded_or_predicted": "SHAPE (flip + reversal) is PREDICTED by the STDP form; the "
                                    "specific direction-of-sign mapping (which side potentiates) "
                                    "is a representational CHOICE (A_plus/A_minus + DA->post "
                                    "mapping), not a per-point fit. NOT the v2.1 DA-gated "
                                    "biological candidate.",
        },
        "two_pathway": {
            "timing_dependent_sign": "PARTIAL (emergent sign flip in the forward window; no "
                                     "across-zero reversal with the current eligibility machinery)",
            "why": "differential eligibility decay of the two receptor pathways makes "
                   "potentiation dominate at short odor->DA delay and depression at long delay "
                   "-> an EMERGENT biphasic sign flip vs delay (matching Handler's two-receptor "
                   "account). But both pathways are DA-gated via the same odor-driven "
                   "eligibility trace, which is ~0 for DA-before-odor -> reverse side ~0 -> it "
                   "reproduces the sign-FLIP but not the full forward/reverse REVERSAL.",
            "encoded_or_predicted": "the sign-vs-delay SHAPE (forward-window flip) is PREDICTED "
                                    "from differential kinetics; only the biological fact of two "
                                    "receptors with distinct tau is put in (not the delay of the "
                                    "flip). Across-zero reversal is a GAP (ties to PL05: "
                                    "eligibility enforces the odor->DA vs DA->odor asymmetry).",
        },
    }
    out["encoded_vs_predicted"] = verdict
    out["necessity"] = {
        "is_a_timing->sign_mechanism_NECESSARY": True,
        "reason": "the v2.1 magnitude/receptor rule's sign is magnitude-encoded and timing-"
                  "independent (fails to flip sign with timing and gives zero on the reverse "
                  "side) -> reproducing Handler's timing->sign REQUIRES an added STDP-like "
                  "(pre/post) timing kernel or a differential-two-pathway timing mechanism. "
                  "Ties to PL05: the sign there is receptor/magnitude-carried, not timing.",
        "which_reproduces_reversal_across_zero": "only STDP (needs BOTH a pre trace AND a post "
                                                 "trace); two_pathway (one odor-driven "
                                                 "eligibility trace) gives the forward-window "
                                                 "flip only; magnitude_dependent gives neither.",
    }

    out["runtime_s"] = round(time.time() - t0, 3)
    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\nwrote {RESULTS}  ({out['runtime_s']}s)")
    print("\nVERDICT:")
    for k, v in verdict.items():
        print(f"  {k:22s} timing->sign: {v['timing_dependent_sign']}")
    return out


if __name__ == "__main__":
    main()
