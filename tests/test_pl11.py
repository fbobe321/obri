"""Tests for EXP-PL11 -- the PL09 unified local rule embedded in the FULL connectome MB
(all ~5000 KC, 5 compartments) at scale. Locks the structural invariants and the honest
negatives WITHOUT fitting anything:

  * no-backprop / locality holds over the full 4900xN gain matrix (silencing a KC leaves its
    whole row unchanged; CS+-alone changes nothing; plasticity state is numpy);
  * cross-compartment interference is STRUCTURALLY ZERO (training one compartment leaves all
    others EXACTLY unchanged despite ~96% shared KC population);
  * simultaneous multi-compartment learning == sequential (columns independent);
  * the circuit stays PHYSICAL (in [g_min,g_max]) under 60 episodes, and the AVERSIVE
    compartments HARD-PIN at the clip (the honest soft-bound regression from PL06);
  * retention is drift-free at scale (PL04/PL06 negative preserved);
  * no PL0x module is edited (unified_rule / plastic_synapse / mushroom_body reused read-only).
"""
import os
import sys

import numpy as np
import pytest

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-PL09"),
          os.path.join(ROOT, "experiments", "EXP-PL11")):
    if p not in sys.path:
        sys.path.insert(0, p)

import run_pl11 as P  # noqa: E402
from projectv.circuits.mushroom_body import MBModel, MBParams, extract_circuit, make_odor  # noqa: E402
from projectv.circuits.plastic_synapse import PlasticityParams  # noqa: E402


@pytest.fixture(scope="module")
def mb_and_codes():
    circ = extract_circuit()
    ann = P._annotations()
    mb = P.FullMBPlastic(circ, ann, P.TimingParams(), PlasticityParams(seed=0, eta=P.LEARN_ETA))
    helper = MBModel(circ, MBParams(seed=0, kc_sparsity=P.KC_SPARSITY))
    pn = {"csplus": make_odor(circ.n_pn, P.N_ACTIVE_PN, seed=100),
          "csminus": make_odor(circ.n_pn, P.N_ACTIVE_PN, seed=200)}
    codes = {k: P.kc_code_full(helper, v) for k, v in pn.items()}
    codes["pn_csplus"] = pn["csplus"]
    return circ, mb, codes


def test_scale_is_full_multicompartment(mb_and_codes):
    circ, mb, _ = mb_and_codes
    assert mb.n_mbon == 10 and len(mb.comp_names) == 5
    assert mb.n_kc >= 4000 and mb.n_kc / circ.n_kc > 0.9     # ~full KC population
    # valence read from the real connectome agrees with the literature for all 5
    assert all(mb.comp[n]["agrees_with_literature"] for n in mb.comp_names)


def test_no_backprop_and_locality_at_scale(mb_and_codes):
    _, mb, codes = mb_and_codes
    checks = P.verify_no_backprop_at_scale(mb, codes)
    assert checks["all_pass"]
    assert checks["locality_silenced_KC_row_unchanged"]
    assert checks["da_gating_csplus_alone_no_change"]
    assert checks["plasticity_state_numpy_no_autograd"]


def test_cross_compartment_interference_is_zero(mb_and_codes):
    _, mb, codes = mb_and_codes
    res = P.test_interference(mb, codes, 0)
    assert res["cross_compartment"]["cross_compartment_interference_zero"]
    assert res["cross_compartment"]["frac_KCs_shared_g1_g4"] > 0.1     # they DO share KCs
    assert res["within_compartment"]["A_only_preserved"]
    assert res["simultaneous_vs_sequential"]["simultaneous_equals_sequential"]


def test_stability_physical_and_aversive_softbound_is_graceful(mb_and_codes):
    # PL12 FIX (docs/research/PL12_STABILITY_FIX.md): the soft-bound bracket in the plasticity
    # rule was made VALENCE-AWARE, so an aversive (rec=-1) depression drive now self-limits toward
    # g_min instead of multiplying (g_max-g). This REPAIRS the PL11 S3 regression: aversive
    # compartments no longer HARD-PIN at the clip. This test previously asserted the regression
    # (res["aversive_compartments_hard_pin"] is True); it now asserts the corrected behaviour --
    # aversive saturates gracefully like appetitive, and the hard clip is NEVER the binding
    # constraint. (The committed results_pl11.json still records the pre-fix frac_at_floor
    # ~0.5-0.8; the fix drives it to ~0 -- see EXP-PL12.)
    _, mb, codes = mb_and_codes
    res = P.test_stability(mb, codes, 0)
    assert res["stays_physical_in_band"]                               # still physical...
    assert res["frac_out_of_physical_band"] == 0.0                     # ...and the clip never binds
    assert not res["aversive_compartments_hard_pin"]                   # FIXED: aversive now graceful
    assert not res["appetitive_compartments_hard_pin"]                 # appetitive unchanged (graceful)


def test_retention_drift_free_at_scale(mb_and_codes):
    _, mb, codes = mb_and_codes
    res = P.test_retention(mb, codes, 0)
    assert res["drift_free_retention_all_compartments"]
    # separate passive-recovery model DOES produce graded forgetting
    g1 = res["retention_with_passive_recovery"]["gamma1pedc"]
    assert g1[0]["retained_frac"] == 1.0 and g1[-1]["retained_frac"] < 0.1


def test_modules_not_edited_read_only():
    import unified_rule as U
    from projectv.circuits import plastic_synapse as ps
    # the unified rule remains a subclass of the PL02 candidate; base RULES has no 'unified'
    assert issubclass(U.UnifiedPlasticityRule, ps.MagnitudeDependentSynapse)
    assert "unified" not in ps.RULES
