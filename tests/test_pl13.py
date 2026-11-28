"""Guard tests for the EXP-PL13 valence-readout DIAGNOSIS (not a biological claim).

These lock the diagnostic conclusions so a later rule/baseline edit cannot silently change
them without notice:
  * the valence-correct direction EXISTS in the circuit (the weak-bouton pool carries it) --
    the failure is that the w0-weighted readout is dominated by the strong boutons;
  * flattening the readout weight toward UNIFORM (= the gain-space metric) recovers valence-
    tracking in strictly MORE compartment-seed cases than the baseline w0 readout;
  * the baseline w0 readout does NOT track valence in all compartments (the preserved negative).

Read-only reuse of the PL11 scale circuit; small CPU; torch.set_num_threads(1).
"""
import os
import sys

import torch

torch.set_num_threads(1)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL13"))

import probe_pl13 as P  # noqa: E402
from run_pl11 import FullMBPlastic, kc_code_full, N_ACTIVE_PN  # noqa: E402
from projectv.circuits.mushroom_body import (  # noqa: E402
    MBModel, MBParams, extract_circuit, make_odor, similar_odor,
)
from projectv.circuits.plastic_synapse import PlasticityParams  # noqa: E402
from unified_rule import TimingParams  # noqa: E402


def _build(seed=0):
    circ = extract_circuit()
    ann = P._annotations()
    mb = FullMBPlastic(circ, ann, TimingParams(), PlasticityParams(seed=seed, eta=P.LEARN_ETA))
    helper = MBModel(circ, MBParams(seed=seed, kc_sparsity=0.05))
    pn = {"csplus": make_odor(circ.n_pn, N_ACTIVE_PN, seed=100 + seed),
          "csminus": make_odor(circ.n_pn, N_ACTIVE_PN, seed=200 + seed)}
    pn["novel"] = similar_odor(pn["csplus"], swap_frac=0.4, seed=500 + seed)
    codes = {k: kc_code_full(helper, v) for k, v in pn.items()}
    return mb, codes


def test_weak_bouton_pool_carries_valence_sign():
    """The valence-correct readout direction EXISTS -- it is carried by the many low-w0
    (weak) boutons; the readout fails only because the strong high-w0 boutons dominate."""
    mb, codes = _build(seed=0)
    A = P.probe_A(mb, codes)
    for name, d in A.items():
        assert d["weak_pool_sign_matches_valence"], (name, d)


def test_uniform_readout_recovers_more_than_baseline_w0():
    """Flattening the readout weight toward uniform (= the gain-space metric) recovers
    valence-tracking in strictly more compartments than the baseline w0 readout."""
    mb, codes = _build(seed=0)
    B = P.probe_B(mb, codes)
    base = B["by_weighting"]["w0_baseline"]["n_compartments_tracking_valence"]
    uni = B["by_weighting"]["uniform"]["n_compartments_tracking_valence"]
    assert uni > base, (base, uni)


def test_baseline_w0_readout_fails_valence_negative_preserved():
    """Preserved negative: the baseline w0 readout does NOT track valence in every
    compartment (the PL11 failure the diagnosis explains)."""
    mb, codes = _build(seed=0)
    B = P.probe_B(mb, codes)
    assert not B["by_weighting"]["w0_baseline"]["all_track_valence"]
