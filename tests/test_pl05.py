"""Tests for EXP-PL05 mechanistic-falsification ablations.

Guards the two things the ablation study depends on:
  (1) the un-ablated subclass is BIT-IDENTICAL to the intact candidate rule (so any measured
      deterioration is attributable to the ablation alone, not to re-implementation drift);
  (2) the necessity verdicts are stable / honest — including the NEGATIVE findings
      (ablations that break nothing), which §9/§13 require us not to hide.
"""
import os
import sys

import numpy as np
import torch

torch.set_num_threads(1)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL05"))

from projectv.circuits.plastic_synapse import (  # noqa: E402
    MagnitudeDependentSynapse, PlasticityParams,
)
import run_pl05 as P  # noqa: E402


def _drive(rule, rec, da, n=6, pre=1.0):
    rule.reset()
    rule.set_receptor_mod([0], rec)
    for _ in range(n):
        post = float((np.array([pre]) @ rule.weights())[0])
        rule.step(np.array([pre]), np.array([post]), np.array([da]))
    return float(rule.g[0, 0])


def test_unablated_subclass_matches_intact_candidate():
    """No ablation flags -> the subclass reproduces MagnitudeDependentSynapse BIT-FOR-BIT.

    PL12 made the base candidate's soft-bound bracket VALENCE-AWARE (the soft bound follows the
    EFFECTIVE signed drive u=M*s, so an aversive rec=-1 depression self-limits toward g_min
    instead of hard-pinning at the clip). EXP-PL05's ``AblatedMagnitude`` now MIRRORS that exact
    fix (docs/research/PL05_ABLATION.md "PL12 bound-fix mirror"): the ablation still acts on the
    RAW magnitude split (s_pos/s_neg, pre-M) so the sign-based necessity verdicts are preserved,
    but the un-ablated subclass carries the identical valence-aware bound. The two are therefore
    bit-identical again at rec=-1 as well as rec=+1 -- the strict drift guard this test was
    written for is fully restored (it was relaxed only while run_pl05.py lagged the fix)."""
    p = PlasticityParams(seed=0, theta_mult=1.5, eta=0.2)
    # rec=+1 AND rec=-1: the PL12-fixed base and the PL12-mirrored ablated copy are bit-identical.
    for rec, da in [(1.0, 0.6), (1.0, 0.0), (1.0, 0.3), (-1.0, 0.6), (-1.0, 0.3), (-1.0, 0.0)]:
        ref = _drive(MagnitudeDependentSynapse(P.W0_1, P.B_1, p), rec, da)
        abl = _drive(P.AblatedMagnitude(P.W0_1, P.B_1, p), rec, da)
        assert abs(ref - abl) < 1e-12, (rec, da, ref, abl)
    # And the rec=-1 aversive arm now soft-floors ABOVE the hard clip in BOTH (graceful, no pin).
    ref = _drive(MagnitudeDependentSynapse(P.W0_1, P.B_1, p), -1.0, 0.6)
    assert p.g_min + 1e-6 < ref < 1.0                       # depresses, but self-limits above g_min


def test_intact_reproduces_key_results():
    """Intact candidate: O1 discriminator + O2 coincidence + O3 bidirectional split all hold."""
    x = 0.5821
    o = P.eval_pl03({}, x)
    assert o["O1_discriminator_holds"] and o["O2_coincidence_gated"]
    assert o["reproduces_LTD_depression"] and o["represents_LTP_potentiation"]
    assert o["predicts_LTP_PPR_decrease"]


def test_necessity_and_negative_findings():
    """Each mechanism's ablation breaks (or does NOT break) the expected outcomes."""
    x = 0.5821
    circ, w0, bouton, kc, d, targeted, d2, targeted2 = P.build_inputs(seed=0)
    plastic = w0 > 0
    touch = np.zeros_like(w0, dtype=bool)
    touch[np.ix_(kc > 0, targeted)] = True
    touch &= plastic
    base = (w0, bouton, kc, d, touch, kc > 0, targeted)

    def o12(name):
        return P.eval_pl03(P.ABLATIONS[name], x)

    def o3(name):
        return P.eval_pl02(P.ABLATIONS[name], base)

    # --- NECESSARY mechanisms ---
    assert not o12("potentiation")["O1_discriminator_holds"]      # potentiation branch necessary for O1
    assert not o12("receptor")["reproduces_LTD_depression"]       # receptor hook necessary for cAMP sign
    assert not o12("da_gating")["O2_coincidence_gated"]           # DA-gating necessary for coincidence
    assert not o3("eligibility")["temporal_asymmetry_holds"]      # eligibility necessary for odor->DA asym
    assert not o3("ca_state")["paired_bidirectional"]             # Ca state necessary for the split
    assert not o3("heterogeneity")["paired_bidirectional"]        # heterogeneity necessary for the split
    assert not o3("depression")["paired_bidirectional"]           # depression branch necessary for the split

    # --- NEGATIVE findings (NOT necessary for a given outcome; must be reported, not hidden) ---
    assert o12("ca_state")["O1_discriminator_holds"]              # Ca state NOT needed for Yamada O1
    assert o12("heterogeneity")["O1_discriminator_holds"]         # heterogeneity NOT needed for O1
    assert o12("depression")["O1_discriminator_holds"]            # depression branch NOT needed for LTD in O1
    assert o12("eligibility")["O2_coincidence_gated"]             # eligibility NOT needed for instantaneous coincidence
    assert o3("receptor")["paired_bidirectional"]                 # receptor hook NOT needed for the split
    assert o3("anatomy_shuffle")["paired_bidirectional"]          # the magnitude split is anatomy-agnostic
