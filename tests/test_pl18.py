"""Tests for EXP-PL18 — axis-C competent-generic null for MB plasticity.

Fast structural + competence checks (no full 16-seed sweep). Confirms:
  * the competent generic matches the real KC->MBON class statistics it must match;
  * the competent generic and the relabel-scramble are COMPETENT learners (correct-sign
    aversive acquisition), while the under-matched global-marginal generic is NOT;
  * cross-compartment interference is structurally zero for BOTH real and generic;
  * PART A's single-synapse confirmation holds.
"""
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
HERE = os.path.join(ROOT, "experiments", "EXP-PL18")
for p in (ROOT, HERE, os.path.join(ROOT, "experiments", "EXP-PL02"),
          os.path.join(ROOT, "experiments", "EXP-PL08")):
    if p not in sys.path:
        sys.path.insert(0, p)

from projectv.circuits.mushroom_body import (  # noqa: E402
    MBModel, MBParams, extract_circuit, make_odor,
)
from projectv.circuits.plastic_synapse import baseline_gain_weights  # noqa: E402
import generic_mb as gm  # noqa: E402
import run_pl18 as pl18  # noqa: E402


def _circ():
    return extract_circuit()


def test_competent_generic_matches_class_stats():
    circ = _circ()
    W = circ.W_KC_MBON
    real = gm.kc_mbon_class_stats(W)
    G = gm.build_generic_competent(W, seed=0)
    gen = gm.kc_mbon_class_stats(G)
    # convergence (per-MBON in-degree) matched EXACTLY, edges + density identical
    assert gen["n_edges"] == real["n_edges"]
    assert abs(gen["density"] - real["density"]) < 1e-12
    assert np.array_equal((G > 0).sum(0), (W > 0).sum(0))   # per-column in-degree exact
    # contact marginal close (drawn from per-column multisets)
    assert abs(gen["contact_mean_nonzero"] - real["contact_mean_nonzero"]) < 0.5


def test_builders_deterministic_in_seed():
    W = _circ().W_KC_MBON
    for build in (gm.build_generic_competent, gm.build_generic_global, gm.build_relabel_scramble):
        assert np.array_equal(build(W, 3), build(W, 3))
        assert not np.array_equal(build(W, 3), build(W, 4))


def test_relabel_scramble_preserves_per_column_multiset():
    W = _circ().W_KC_MBON
    S = gm.build_relabel_scramble(W, seed=1)
    for j in range(W.shape[1]):
        assert np.array_equal(np.sort(W[:, j]), np.sort(S[:, j]))  # only KC identity permuted


def test_competent_generic_is_a_competent_learner():
    """Competent generic + scramble learn correct (depressing) aversive acquisition; the
    under-matched global-marginal generic does NOT (it mis-signs on the atypical compartment)."""
    circ = _circ()
    helper = MBModel(circ, MBParams(seed=0))
    cols = pl18.COMPARTMENTS["gamma1pedc"]["cols"]
    rec = pl18.COMPARTMENTS["gamma1pedc"]["rec"]
    wrong = {"competent": 0, "global": 0, "scramble": 0}
    seed0 = {"competent": 6000, "global": 7000, "scramble": 8000}   # match run_pl18 offsets
    n = 10
    for s in range(n):
        kcp = helper.kc_code(make_odor(circ.n_pn, 40, seed=100 + s))
        kcm = helper.kc_code(make_odor(circ.n_pn, 40, seed=500 + s))
        kcn = helper.kc_code(make_odor(circ.n_pn, 40, seed=900 + s))
        for kind in wrong:
            (w0, bou), _ = gm.generic_gain_weights(circ.W_KC_MBON, seed=seed0[kind] + s, kind=kind)
            m = pl18.learn_specificity(w0, bou, kcp, kcm, kcn, cols, rec)
            wrong[kind] += int(m["csplus_pct"] > 0)
    # the under-matched global-marginal generic mis-signs MUCH more often (incompetent); the
    # competent generic and the scramble are competent learners (wrong-sign rare).
    assert wrong["global"] > wrong["competent"]
    assert wrong["global"] > wrong["scramble"]
    assert wrong["competent"] <= 2 and wrong["scramble"] <= 2


def test_cross_compartment_interference_zero_both():
    circ = _circ()
    helper = MBModel(circ, MBParams(seed=0))
    A = pl18.COMPARTMENTS["gamma1pedc"]; B = pl18.COMPARTMENTS["gamma3"]
    kc = helper.kc_code(make_odor(circ.n_pn, 40, seed=7))
    w0_r, bou_r = baseline_gain_weights(circ.W_KC_MBON)
    mr = pl18.cross_compartment_interference(w0_r, bou_r, kc, A["cols"], A["rec"], B["cols"])
    (w0_g, bou_g), _ = gm.generic_gain_weights(circ.W_KC_MBON, seed=11, kind="competent")
    mg = pl18.cross_compartment_interference(w0_g, bou_g, kc, A["cols"], A["rec"], B["cols"])
    assert mr["max_leak_onto_B"] == 0.0 and mg["max_leak_onto_B"] == 0.0   # architectural
    assert mr["max_change_in_A"] > 0 and mg["max_change_in_A"] > 0          # A did learn


def test_part_a_single_synapse_confirmed():
    A = pl18.part_a()
    assert A["confirmed_single_synapse_no_wiring"] is True
    assert A["evidence"]["PL03_synapse_shape"] == [1, 1]
    assert A["evidence"]["PL08_synapse_shape"] == [1, 1]
