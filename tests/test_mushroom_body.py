"""Tests for the mushroom-body associative-learning circuit (EXP-FLY16).

Structure tests require the FlyWire annotation TSV + Shiu parquet (gitignored, acquired by
EXP-FLY07/FLY02); they skip automatically if the data is absent. The MODEL tests use a small
synthetic circuit and always run — they check the dopamine-gated depression rule's core
properties: associativity (DAN required), odor specificity, compartment localization, and
forgetting. Honesty: the learning dynamics are a biologically-motivated model, not validated
against any biological fly-learning recording.
"""
import os

import numpy as np
import pytest

from projectv.circuits.mushroom_body import (
    ANNOT_TSV, CON_PARQUET, MBCircuit, MBModel, MBParams, extract_circuit,
    make_odor, similar_odor,
)

HAVE_DATA = os.path.exists(ANNOT_TSV) and os.path.exists(CON_PARQUET)


def _toy_circuit(n_pn=20, n_kc=200, n_mbon=6, n_dan=8, seed=0):
    """Small synthetic MB circuit with the same interfaces as the connectome extract."""
    rng = np.random.default_rng(seed)
    W_pn_kc = (rng.random((n_pn, n_kc)) < 0.2) * rng.random((n_pn, n_kc))
    W_kc_mbon = (rng.random((n_kc, n_mbon)) < 0.3) * rng.random((n_kc, n_mbon))
    # DANs 0..n_dan//2 target MBONs 0..n_mbon//2 (a compartment); others target the rest.
    W_dan_mbon = np.zeros((n_dan, n_mbon))
    half_d, half_m = n_dan // 2, n_mbon // 2
    W_dan_mbon[:half_d, :half_m] = rng.random((half_d, half_m)) + 0.5
    W_dan_mbon[half_d:, half_m:] = rng.random((n_dan - half_d, n_mbon - half_m)) + 0.5
    return MBCircuit(
        pn_ids=np.arange(n_pn), kc_ids=np.arange(n_kc), mbon_ids=np.arange(n_mbon),
        dan_ids=np.arange(n_dan), W_PN_KC=W_pn_kc.astype(np.float32),
        W_KC_MBON=W_kc_mbon.astype(np.float32), W_DAN_MBON=W_dan_mbon.astype(np.float32),
        W_DAN_KC=np.zeros((n_dan, n_kc), np.float32))


def test_kc_code_is_sparse():
    circ = _toy_circuit()
    m = MBModel(circ, MBParams(kc_sparsity=0.05, seed=1))
    odor = make_odor(circ.n_pn, 6, seed=1)
    kc = m.kc_code(odor)
    frac = (kc > 0).mean()
    assert 0.0 < frac <= 0.08                      # k-WTA enforces sparse code
    assert kc.max() <= 1.0 + 1e-9


def test_associative_requires_dan():
    """CS presented WITHOUT a DAN signal must NOT change KC->MBON weights (non-associative)."""
    circ = _toy_circuit()
    m = MBModel(circ, MBParams(eta=0.3, seed=2))
    kc = m.kc_code(make_odor(circ.n_pn, 6, seed=2))
    g0 = m.g.copy()
    m.train_trial(kc, np.zeros(circ.n_dan))        # no reinforcement
    assert np.allclose(m.g, g0)                    # nothing learned without DAN
    m.train_trial(kc, np.ones(circ.n_dan))         # with reinforcement
    assert m.g.min() < g0.min()                    # depression occurred


def test_acquisition_depresses_cs_plus_readout():
    circ = _toy_circuit()
    m = MBModel(circ, MBParams(eta=0.3, seed=3))
    kc = m.kc_code(make_odor(circ.n_pn, 6, seed=3))
    before = m.mbon_readout(kc).sum()
    for _ in range(10):
        m.train_trial(kc, np.ones(circ.n_dan))
    after = m.mbon_readout(kc).sum()
    assert after < before                           # associative depression lowers readout


def test_specificity_cs_plus_vs_cs_minus():
    """CS+ readout must change much more than an unpaired CS- after training."""
    circ = _toy_circuit(seed=4)
    m = MBModel(circ, MBParams(eta=0.3, kc_sparsity=0.05, seed=4))
    kc_plus = m.kc_code(make_odor(circ.n_pn, 5, seed=10))
    kc_minus = m.kc_code(make_odor(circ.n_pn, 5, seed=11))
    b_plus, b_minus = m.mbon_readout(kc_plus).sum(), m.mbon_readout(kc_minus).sum()
    for _ in range(10):
        m.train_trial(kc_plus, np.ones(circ.n_dan))
    d_plus = abs(m.mbon_readout(kc_plus).sum() - b_plus) / (b_plus + 1e-9)
    d_minus = abs(m.mbon_readout(kc_minus).sum() - b_minus) / (b_minus + 1e-9)
    assert d_plus > 3 * d_minus                     # associative + odor-specific


def test_depression_only_on_active_kc_synapses():
    """The memory trace lives on CS+-active KC synapses; silent KCs stay at baseline."""
    circ = _toy_circuit(seed=5)
    m = MBModel(circ, MBParams(eta=0.3, seed=5))
    kc = m.kc_code(make_odor(circ.n_pn, 6, seed=5))
    for _ in range(10):
        m.train_trial(kc, np.ones(circ.n_dan))
    dg = 1.0 - m.g
    active = kc > 0
    assert dg[~active].max() == 0.0                 # inactive KCs never depressed
    assert dg[active].max() > 0.0


def test_forgetting_recovers_toward_baseline():
    circ = _toy_circuit(seed=6)
    m = MBModel(circ, MBParams(eta=0.3, tau_recover=20.0, seed=6))
    kc = m.kc_code(make_odor(circ.n_pn, 6, seed=6))
    for _ in range(10):
        m.train_trial(kc, np.ones(circ.n_dan))
    trained = m.mbon_readout(kc).sum()
    m.rest(200.0)
    recovered = m.mbon_readout(kc).sum()
    assert recovered > trained                      # readout recovers (forgetting)
    assert m.g.max() <= 1.0 + 1e-9


def test_similar_odor_overlaps_more_than_random():
    circ = _toy_circuit(seed=7)
    m = MBModel(circ, MBParams(kc_sparsity=0.05, seed=7))
    base = make_odor(circ.n_pn, 6, seed=20)
    sim = similar_odor(base, swap_frac=0.3, seed=21)
    rand = make_odor(circ.n_pn, 6, seed=22)

    def jac(a, b):
        sa, sb = set(np.where(m.kc_code(a) > 0)[0]), set(np.where(m.kc_code(b) > 0)[0])
        return len(sa & sb) / max(1, len(sa | sb))
    assert jac(base, sim) >= jac(base, rand)        # similar odor shares more KC code


@pytest.mark.skipif(not HAVE_DATA, reason="FlyWire TSV + Shiu parquet not present")
def test_connectome_extract_has_mb_populations():
    circ = extract_circuit()
    c = circ.counts()
    # real MB population scale (FlyWire/Shiu 630)
    assert c["KC"] > 4000 and c["MBON"] > 50 and c["DAN"] > 200 and c["PN"] > 400
    assert c["edges_KC_MBON"] > 10000                # the plastic associative synapses exist
    assert c["edges_DAN_MBON"] > 100
