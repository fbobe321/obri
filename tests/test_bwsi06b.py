"""Tests for EXP-BWSI06B -- release-signature recovery power pre-test (method validation).

Assert the QUALITATIVE invariants of the recovery statistic on LABELED synthetic ground truth:
it DETECTS a planted Pr-signature with high power in a strong regime, REJECTS a null (FPR near
the nominal 0.05 it is calibrated to), the FPR is calibrated, power is monotone in the ways it
must be (up in N and preservation-survival f, down in measurement noise sigma), and a weak /
heavily-degraded signature is correctly HOPELESS (power collapses to the FPR floor). Loose,
seeded bounds -- these test the VALIDATION conclusions; nothing is re-tuned.
"""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "experiments", "EXP-BWSI06B"))
import exp_bwsi06b_power as X  # noqa: E402


def test_partial_spearman_removes_confound():
    # y driven ONLY by z (confound); after controlling for z, partial rho(x,y|z) ~ 0 even though
    # x and y are both correlated with z. A plain correlation would be spuriously high.
    rng = np.random.default_rng(0)
    z = rng.standard_normal(4000)
    x = z + 0.3 * rng.standard_normal(4000)
    y = z + 0.3 * rng.standard_normal(4000)
    assert abs(X.partial_spearman(x, y, z)) < 0.1
    # genuine partial signal survives the control
    sig = rng.standard_normal(4000)
    x2 = z + sig + 0.2 * rng.standard_normal(4000)
    y2 = z + sig + 0.2 * rng.standard_normal(4000)
    assert X.partial_spearman(x2, y2, z) > 0.5


def test_detects_planted_signature_strong_regime():
    # strong assumed effect, large N, high survival, low noise -> high power, low FPR
    rng = np.random.default_rng(1)
    c = X.cell_power(rng, N=400, a=0.5, sigma=0.3, f=0.75, B=200)
    assert c["power"] > 0.9, c
    assert c["fpr"] < 0.12, c
    assert c["planted_stat_median"] > c["null_stat_median"] + 0.1, c


def test_rejects_null_fpr_calibrated():
    # realized FPR must sit near the nominal 0.05 the threshold is calibrated to (finite-B band).
    rng = np.random.default_rng(2)
    for (N, a, sigma, f) in [(200, 0.3, 0.3, 0.6), (100, 0.5, 0.6, 0.5)]:
        c = X.cell_power(rng, N, a, sigma, f, B=250)
        assert 0.0 <= c["fpr"] <= 0.13, (N, a, sigma, f, c)
    # the null statistic itself is centred at ~0 (no Pr info beyond the controlled confound)
    assert abs(c["null_stat_median"]) < 0.08, c


def test_hopeless_regime_collapses_to_floor():
    # weak assumed effect -> power indistinguishable from the FPR floor (cannot detect)
    rng = np.random.default_rng(3)
    c = X.cell_power(rng, N=100, a=0.1, sigma=0.3, f=0.6, B=250)
    assert c["power"] < 0.25, c
    assert c["power"] < c["fpr"] + 0.15, c
    # preservation scrubs the signal: same effect but tiny survival fraction is also hopeless
    c2 = X.cell_power(rng, N=200, a=0.3, sigma=0.3, f=0.1, B=250)
    assert c2["power"] < 0.35, c2


def test_power_monotone_in_N_and_f_and_noise():
    rng = np.random.default_rng(4)
    p_smallN = X.cell_power(rng, N=50, a=0.3, sigma=0.3, f=0.6, B=250)["power"]
    p_bigN = X.cell_power(rng, N=400, a=0.3, sigma=0.3, f=0.6, B=250)["power"]
    assert p_bigN > p_smallN + 0.15, (p_smallN, p_bigN)

    p_lowf = X.cell_power(rng, N=200, a=0.3, sigma=0.3, f=0.25, B=250)["power"]
    p_highf = X.cell_power(rng, N=200, a=0.3, sigma=0.3, f=0.9, B=250)["power"]
    assert p_highf > p_lowf + 0.15, (p_lowf, p_highf)

    p_lownoise = X.cell_power(rng, N=200, a=0.3, sigma=0.2, f=0.6, B=250)["power"]
    p_highnoise = X.cell_power(rng, N=200, a=0.3, sigma=1.5, f=0.6, B=250)["power"]
    assert p_lownoise > p_highnoise + 0.15, (p_lownoise, p_highnoise)


def test_effective_correlation_attenuation_formula():
    # the reported effective partial corr must match a*sqrt(f)/sqrt(1+sigma^2)
    rng = np.random.default_rng(5)
    c = X.cell_power(rng, N=100, a=0.5, sigma=0.3, f=0.5, B=50)
    expected = 0.5 * np.sqrt(0.5) / np.sqrt(1 + 0.3 ** 2)
    assert abs(c["effective_partial_corr_after_preservation"] - expected) < 1e-3, c
