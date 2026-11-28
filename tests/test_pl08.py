"""Tests for EXP-PL08 — timing-dependent SIGN of plasticity (Handler 2019, summary-qualified).

Locks in the qualitative findings (no per-point fitting is asserted): which mechanism does /
does not reproduce Handler's timing->sign flip + the forward/reverse reversal across zero.
The candidate rule in ``projectv/circuits/plastic_synapse.py`` is used READ-ONLY.
"""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL08"))

from projectv.circuits.plastic_synapse import PlasticityParams, make_rule  # noqa: E402
import run_pl08 as pl08  # noqa: E402


DELAYS = list(range(-12, 13))


def test_magnitude_rule_has_no_timing_to_sign_mechanism():
    """magnitude_dependent: brief odor -> constant potentiation sign, ZERO on the reverse
    (DA->odor) side -> NO Handler reversal (the identified GAP)."""
    rule = make_rule("magnitude_dependent", *pl08._single_synapse(1.0), PlasticityParams(seed=0))
    curve = pl08.sweep(lambda d: pl08.run_delay(rule, d, odor_amp=1.0, odor_dur=1), DELAYS)
    s = pl08.summarize(curve)
    assert s["reverse_has_plasticity"] is False          # DA->odor gives nothing
    assert s["handler_reversal_across_zero"] is False     # no forward/reverse reversal
    assert s["forward_signs"] == ["+"]                    # magnitude-set, single sign


def test_magnitude_rule_sign_change_is_magnitude_artifact_not_reversal():
    """Even in the strong-odor regime where Ca decays through theta (a sign change across
    POSITIVE delay), it is still ZERO on the reverse side -> a Ca-magnitude artifact, NOT
    Handler's across-zero reversal."""
    rule = make_rule("magnitude_dependent", *pl08._single_synapse(1.0), PlasticityParams(seed=0))
    curve = pl08.sweep(lambda d: pl08.run_delay(rule, d, odor_amp=2.0, odor_dur=14), DELAYS)
    s = pl08.summarize(curve)
    assert s["n_sign_changes_across_delay"] >= 1          # ca-decay crosses theta
    assert s["reverse_has_plasticity"] is False           # still nothing on DA->odor side
    assert s["handler_reversal_across_zero"] is False


def test_stdp_reproduces_handler_reversal_across_zero():
    """STDP kernel (DA mapped to the instructive post channel): opposing signs forward vs
    reverse with a flip at delay~0 -> Handler's qualitative shape, emergent (not fit)."""
    rule = make_rule("stdp", *pl08._single_synapse(1.0), PlasticityParams(seed=0))
    curve = pl08.sweep(lambda d: pl08.run_delay(rule, d, post_from="da"), DELAYS)
    s = pl08.summarize(curve)
    assert s["handler_reversal_across_zero"] is True
    assert s["forward_signs"] != s["reverse_signs"]
    assert s["reverse_has_plasticity"] and s["forward_has_plasticity"]
    assert s["n_sign_changes_across_delay"] >= 1


def test_two_pathway_flips_sign_in_forward_window_but_not_across_zero():
    """Differential-kinetics DopR1/DopR2: EMERGENT sign flip within the forward (odor->DA)
    window, but ZERO on the reverse side (current eligibility machinery) -> PARTIAL."""
    tp = pl08.TwoPathway(*pl08._single_synapse(1.0), tau_dep=12.0, tau_pot=4.0,
                         eta_dep=0.20, eta_pot=0.25, seed=0)
    curve = pl08.sweep(lambda d: tp.run_delay(d), DELAYS)
    s = pl08.summarize(curve)
    assert s["sign_flips_with_delay"] is True             # emergent flip vs delay
    assert set(s["forward_signs"]) == {"+", "-"}          # both signs in forward window
    assert s["reverse_has_plasticity"] is False           # no across-zero reversal
    assert s["handler_reversal_across_zero"] is False


def test_candidate_module_untouched_single_synapse_sanity():
    """Sanity: the read-only rule reaches naive g=1 and DA-gated magnitude rule makes NO
    change with DA but no odor-eligibility (locality / DA-gating preserved)."""
    rule = make_rule("magnitude_dependent", *pl08._single_synapse(1.0), PlasticityParams(seed=0))
    rule.reset()
    assert np.allclose(rule.gain(), 1.0)
    # DA alone (no odor -> no eligibility) -> no change
    for _ in range(6):
        rule.step(np.array([0.0]), np.array([0.0]), np.array([1.0]))
    assert np.allclose(rule.gain(), 1.0)


if __name__ == "__main__":
    sys.exit(pytest.main([__file__, "-q"]))
