"""Tests for EXP-PL17 -- mechanism-discrimination VALIDATION (recovery / power / FPR).

These assert the QUALITATIVE invariants of the two statistics on labeled synthetic ground
truth: the strict PL10 E1 reading is specific (low FPR) while the lenient reading carries a
structural FPR floor; the PL16 partial-corr recovers decoupling at Davidson's N with ~nominal
FPR; and the PL16 blind spot (noisy weight control inflates FPR) reproduces. Loose, seeded
bounds -- these test the VALIDATION conclusions, they do not re-tune anything.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "experiments", "EXP-PL17"))
import run_pl17 as X  # noqa: E402


def test_timing_strict_is_specific_lenient_has_fpr_floor():
    rng = np.random.default_rng(1)
    # clean cell: strict reading almost never calls STDP truth 'two-pathway'
    c = X._timing_confusion(20, 0.01, 1500, rng)
    assert c["fpr_strict"] < 0.03, c
    assert c["power_strict"] > 0.80, c
    # lenient reading inherits a ~10% structural FPR floor (flat STDP-KO -> one spurious lobe)
    c2 = X._timing_confusion(20, 0.005, 1500, rng)
    assert c2["fpr_lenient"] > 0.05, c2            # unusable as a discriminator
    assert c2["fpr_strict"] < c2["fpr_lenient"], c2


def test_timing_power_limited_by_weak_lobe():
    # the weak DopR2-KO reverse survivor (~0.0136) is well below the forward survivor (~0.038)
    weak = abs(X.TIMING_TRUTH["two_pathway"]["KO_B"][1])
    strong = abs(X.TIMING_TRUTH["two_pathway"]["KO_A"][0])
    assert weak < strong
    assert 0.01 < weak < 0.02
    # at high per-fly noise strict power collapses (detection floor), even though FPR stays low
    rng = np.random.default_rng(2)
    hard = X._timing_confusion(8, 0.05, 1500, rng)
    assert hard["power_strict"] < 0.20, hard
    assert hard["fpr_strict"] < 0.06, hard


def _small_pool():
    rng = np.random.default_rng(0)
    u, a = X._build_pool(400, rng)
    return u, a, rng


def test_weightsign_recovers_at_davidson_N_with_nominal_fpr():
    from projectv.circuits.plastic_synapse import PlasticityParams
    u, a, rng = _small_pool()
    params = PlasticityParams(seed=0)
    B = 800
    tau, _ = X._calibrate_tau(u, a, params, rng, 263, B, 1.0, sigma_w=0.0)
    conf = np.array([X._rho_draw(u, a, 0.0, params, rng, 1.0, 263) for _ in range(B)])
    dec = np.array([X._rho_draw(u, a, 0.25, params, rng, 1.0, 263) for _ in range(B)])
    fpr = float(np.mean(np.abs(conf) > tau))
    power = float(np.mean(np.abs(dec) > tau))
    assert fpr < 0.10, fpr          # ~nominal 0.05
    assert power > 0.95, power      # decoupling amply recovered at N=263


def test_weightsign_blind_spot_noisy_weight_inflates_fpr():
    from projectv.circuits.plastic_synapse import PlasticityParams
    u, a, rng = _small_pool()
    params = PlasticityParams(seed=0)
    B = 800
    tau, _ = X._calibrate_tau(u, a, params, rng, 263, B, 1.0, sigma_w=0.0)
    clean = np.array([X._rho_draw(u, a, 0.0, params, rng, 1.0, 263, sigma_w=0.0) for _ in range(B)])
    noisy = np.array([X._rho_draw(u, a, 0.0, params, rng, 1.0, 263, sigma_w=0.8) for _ in range(B)])
    fpr_clean = float(np.mean(np.abs(clean) > tau))
    fpr_noisy = float(np.mean(np.abs(noisy) > tau))
    assert fpr_clean < 0.10, fpr_clean
    assert fpr_noisy > 0.30, fpr_noisy            # noisy weight control mimics decoupling
