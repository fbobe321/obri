"""Tests for EXP-PL14 — alternative structural->functional (sign-source) mappings.

Asserts (1) the FROZEN baseline is UNCHANGED: candidate (a) reproduces the committed BV01 gradient
byte-close and the frozen params still pass assert_frozen; (2) the preregistered representability
logic holds: contact-derived sign-sources (a,b,c,d) CANNOT represent a monotone-negative gradient
zero-shot, the binary/uniform model is flat (not negative), and ONLY the decoupled axial model (e,
alpha>0) can; (3) the frozen rule module is not edited (candidate a == baseline_gain_weights).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-PL14"),
          os.path.join(ROOT, "experiments", "EXP-PL07"),
          os.path.join(ROOT, "experiments", "EXP-BV01")):
    if p not in sys.path:
        sys.path.insert(0, p)

import mappings as M  # noqa: E402
from projectv.circuits.plastic_synapse import baseline_gain_weights  # noqa: E402


def test_candidate_a_is_the_frozen_baseline():
    """(a) contact_count MUST be identical to the frozen baseline_gain_weights (no divergence)."""
    rng = np.random.default_rng(0)
    W = (rng.random((20, 3)) * (rng.random((20, 3)) > 0.5)).astype(float) * 7
    w0_a, b_a = M.map_contact_count(W)
    w0_f, b_f = baseline_gain_weights(W)
    assert np.allclose(w0_a, w0_f) and np.allclose(b_a, b_f)


def test_frozen_baseline_reproduced_and_results_present():
    """Run the experiment: it asserts (internally) that (a) reproduces the committed BV01 gradient
    and that assert_frozen passes; here we check the results JSON records the baseline unchanged."""
    import run_pl14
    out = run_pl14.main()
    fb = out["frozen_baseline"]
    assert fb["pl14_reproduces_committed_baseline"] is True
    assert np.allclose(out["per_mapping"]["a_contact_count"]["gradient"],
                       fb["bv01_committed_gradient"], atol=2e-4)
    assert abs(out["per_mapping"]["a_contact_count"]["slope"] - 0.03471) < 2e-4


def test_contact_derived_cannot_reduce_mismatch_zero_shot():
    """H0 (preregistered): no contact-/connectivity-derived sign-source removes the mismatch
    zero-shot (slope negative AND monotone-decreasing)."""
    import run_pl14
    out = run_pl14.main()
    assert out["headline_findings"][
        "any_contact_or_connectivity_derived_sign_source_reduces_mismatch_zero_shot"] is False
    # binary/uniform is FLAT, not negative -> cannot represent a negative gradient
    assert out["per_mapping"]["f_fewer_dof_binary"]["monotone_negative_representable"] is False


def test_decoupled_axial_can_represent_negative():
    """H1 (capacity): the DECOUPLED sign + independent axial ramp CAN represent the negative
    monotone gradient (alpha>0), at an added-DOF cost that is NOT biological validation."""
    import run_pl14
    out = run_pl14.main()
    assert out["headline_findings"]["decoupled_plus_axial_can_represent_negative_gradient"] is True
    assert out["headline_findings"]["representing_the_gradient_is_NOT_biological_support"] is True
    sweep = out["per_mapping"]["e_decoupled_sign"]["axial_ramp_sweep"]
    assert sweep["alpha=+0.50"]["slope"] < 0 and sweep["alpha=+0.50"]["monotone_decreasing"]
    assert sweep["alpha=+0.00"]["monotone_negative_representable"] is False  # uniform is flat
