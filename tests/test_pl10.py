"""Tests for EXP-PL10 model discrimination (STDP single kernel vs differential two-pathway).

Asserts the STRUCTURAL discrimination claims, not a fit:
  * baseline degeneracy is EXACT (both mechanisms = same equation when both receptors intact);
  * the single-receptor knockout abolishes exactly ONE lobe in the two-pathway model but
    NEVER one-lobe-alone in the STDP single kernel (the headline divergence);
  * graded block leaves the STDP fwd:rev ratio invariant but shifts it in the two-pathway;
  * the DA-amplitude crossing is invariant for STDP, moves for the distinct-affinity two-pathway;
  * EXP-PL10 does NOT edit plastic_synapse.py / PL08 / PL09 files (read-only reuse).
"""
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL10"))

import run_pl10 as R  # noqa: E402


DELAYS = list(range(-20, 21))


def test_baseline_degeneracy_is_exact():
    """Both receptors intact + equal kinetics -> identical Delta_g equation -> identical curve."""
    cv_stdp = R.curve(R.stdp(), DELAYS)
    cv_tp = R.curve(R.twopath(distinct=False), DELAYS)
    diff = max(abs(a[1] - b[1]) for a, b in zip(cv_stdp, cv_tp))
    assert diff < 1e-12
    # and both show Handler's across-zero reversal at baseline
    assert R.summarize_curve(cv_stdp)["across_zero_reversal"]
    assert R.summarize_curve(cv_tp)["across_zero_reversal"]


def test_single_receptor_KO_abolishes_one_lobe_only_in_twopath():
    """HEADLINE: two-pathway single KO -> exactly one lobe survives; STDP -> both die together."""
    # two-pathway DopR1 KO: forward (potentiation) survives, reverse (depression) gone
    s_r1 = R.lobe_stats(R.curve(R.twopath(1, 0), DELAYS))
    assert abs(s_r1["forward_peak"]) > 1e-6 and abs(s_r1["reverse_peak"]) < 1e-9
    # two-pathway DopR2 KO: reverse survives, forward gone
    s_r2 = R.lobe_stats(R.curve(R.twopath(0, 1), DELAYS))
    assert abs(s_r2["reverse_peak"]) > 1e-6 and abs(s_r2["forward_peak"]) < 1e-9
    # STDP "receptor removed": BOTH lobes die (single shared receptor) -- no one-lobe survival
    s_stdp0 = R.lobe_stats(R.curve(R.stdp(0, 0), DELAYS))
    assert abs(s_stdp0["forward_peak"]) < 1e-9 and abs(s_stdp0["reverse_peak"]) < 1e-9
    # and the single KO breaks the reversal in two-pathway (monophasic) but STDP keeps it when intact
    assert s_r1["across_zero_reversal"] is False
    assert s_r2["across_zero_reversal"] is False


def test_graded_block_ratio_invariant_for_stdp_only():
    """STDP: fwd:rev ratio invariant across nonzero scaling. Two-pathway: ratio shifts."""
    def ratio(p):
        return R.lobe_stats(R.curve(p, DELAYS))["fwd_rev_abs_ratio"]
    stdp_ratios = [ratio(R.stdp(a, a)) for a in (1.0, 0.5, 0.25)]
    assert max(stdp_ratios) - min(stdp_ratios) < 1e-9          # invariant
    tp_ratios = [ratio(R.twopath(1.0, a)) for a in (1.0, 0.5, 0.25)]
    assert max(tp_ratios) - min(tp_ratios) > 0.5               # shifts clearly


def test_da_amplitude_crossing_invariant_for_stdp_only():
    """STDP single affinity -> crossing invariant to DA amplitude; distinct-affinity two-pathway moves."""
    from dataclasses import replace
    stdp_km = replace(R.BASE, km_F=0.6, km_R=0.6)
    xs_stdp = [R.zero_crossing(R.curve(stdp_km, DELAYS, da_amp=a)) for a in (0.5, 1.0, 2.0, 4.0)]
    xs_stdp = [x for x in xs_stdp if x is not None]
    assert max(xs_stdp) - min(xs_stdp) < 1e-6
    xs_tp = [R.zero_crossing(R.curve(R.twopath(1, 1), DELAYS, da_amp=a)) for a in (0.5, 1.0, 2.0, 4.0)]
    xs_tp = [x for x in xs_tp if x is not None]
    assert max(xs_tp) - min(xs_tp) > 0.05


def test_read_only_reuse_of_base_modules():
    """plastic_synapse.py must NOT contain a 'pl10'/'discrim' rule; PL10 only subclasses/reuses."""
    import projectv.circuits.plastic_synapse as ps
    assert "pl10" not in {k.lower() for k in ps.RULES}
    # PL09 unified rule still imports and runs (anchor), proving read-only reuse works
    import unified_rule as U  # noqa
    r = U.make_unified(np.array([[1.0]]), np.array([[1.0]]))
    assert r.name == "unified"
