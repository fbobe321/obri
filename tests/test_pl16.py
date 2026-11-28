"""Tests for EXP-PL16 — preregistered discriminating per-bouton prediction (Davidson adjudication).

Asserts (1) the PREREGISTERED statistic SEPARATES the hypotheses: partial Spearman corr of sign
with axis, controlling for weight, is ~0 under H_conflate and strongly nonzero under H_decouple;
(2) the partial correlation genuinely CONTROLS for weight (a sign deterministic in weight gives ~0
partial corr on an independent axis); (3) the FROZEN baseline is untouched (PL14 map_contact_count
== baseline_gain_weights); (4) the power analysis is honest: N~263 is adequate for the reference
effect, and the analytic minimal-detectable partial rho matches the Fisher-z floor; it is
preregistered (not fitted).
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-PL16"),
          os.path.join(ROOT, "experiments", "EXP-PL14"),
          os.path.join(ROOT, "experiments", "EXP-PL07")):
    if p not in sys.path:
        sys.path.insert(0, p)

import run_pl16 as R  # noqa: E402
from projectv.circuits.plastic_synapse import PlasticityParams, baseline_gain_weights  # noqa: E402


def test_partial_spearman_controls_for_weight():
    """If the sign is a DETERMINISTIC monotone function of weight and the axis is INDEPENDENT of
    weight, the partial corr of sign with axis controlling for weight must be ~0 (H_conflate)."""
    rng = np.random.default_rng(1)
    w = rng.random(2000)
    s = -3.0 * w + 0.01 * rng.standard_normal(2000)   # sign deterministic (monotone) in weight
    a = rng.integers(1, 6, size=2000).astype(float)   # axis independent of weight
    rho = R.partial_spearman(s, a, w)
    assert abs(rho) < 0.08, f"partial corr should be ~0 when sign is weight-determined, got {rho}"


def test_partial_spearman_detects_independent_axis_component():
    """If the sign has an axial component BEYOND weight (H_decouple), the partial corr is nonzero."""
    rng = np.random.default_rng(2)
    w = rng.random(2000)
    a = rng.integers(1, 6, size=2000).astype(float)
    s = -3.0 * w - 1.5 * (a - 3.0) + 0.01 * rng.standard_normal(2000)
    rho = R.partial_spearman(s, a, w)
    assert rho < -0.3, f"partial corr should be strongly negative under decoupling, got {rho}"


def test_frozen_map_untouched():
    """The PL14 frozen conflated map used by PL16 is identical to baseline_gain_weights (no edit)."""
    rng = np.random.default_rng(3)
    import mappings as M
    W = (rng.random((30, 4)) * (rng.random((30, 4)) > 0.4)).astype(float) * 9
    assert np.allclose(M.map_contact_count(W)[1], baseline_gain_weights(W)[1])


def test_sign_is_frozen_tanh_form():
    """The sign path is the frozen s = tanh((theta - ca)/width); strong magnitude -> depress (<0),
    weak -> potentiate (>0)."""
    params = PlasticityParams(seed=0)
    b = np.array([0.02, 0.05, 0.1, 0.3, 0.6, 1.0])
    s, (theta, width) = R.sign_from_magnitude(b, params)
    assert s[0] > 0 and s[-1] < 0           # weak potentiates, strong depresses
    assert np.all(np.diff(s) <= 1e-9)        # monotone decreasing in magnitude
    assert width > 0


def test_generative_separation_on_real_population():
    """On the REAL connectome boutons, H_conflate gives ~0 partial rho and H_decouple gives a
    strongly nonzero partial rho -- the statistic separates them (the preregistered claim)."""
    import run_pl07 as P
    from projectv.circuits.mushroom_body import extract_circuit
    circ = extract_circuit(); ann = P._annotations()
    cs, axs = [], []
    for n in R.AXIS:
        W = np.asarray(P.build_subcompartment(circ, ann, n)["W_km"], float)
        c = W[W > 0]
        cs.append(c); axs.append(np.full(c.shape, float(P.COMPARTMENTS[n]["axis_pos"])))
    raw = np.concatenate(cs); a = np.concatenate(axs); u = raw / raw.max()
    params = PlasticityParams(seed=0); rng = np.random.default_rng(0)
    pc = R.generate_population(u, a, 0.0, params, rng)
    pd = R.generate_population(u, a, R.ALPHA_REF, params, rng, sigma_axial=R.SIGMA_AXIAL_REF)
    rho_c = R.partial_spearman(pc["s"], pc["a"], pc["w"])
    rho_d = R.partial_spearman(pd["s"], pd["a"], pd["w"])
    assert abs(rho_c) < 0.1, f"H_conflate partial rho should be ~0, got {rho_c}"
    assert rho_d < -0.3, f"H_decouple partial rho should be strongly negative, got {rho_d}"
    assert abs(rho_d) > abs(rho_c) + 0.2      # clear separation


def test_results_json_preregistered_and_powered():
    """End-to-end: the experiment is preregistered (not fitted), the frozen baseline is reproduced,
    the statistic separates, and N~263 is adequate for the reference effect with the analytic MDE
    matching the Fisher-z floor."""
    out = R.main()
    assert out["preregistered"] is True
    assert out["fit_to_davidson_summaries"] is False
    assert out["frozen_baseline"]["frozen_map_reproduces_baseline_gain_weights"] is True
    sep = out["full_population_separation"]
    assert sep["separates"] is True
    assert abs(sep["partial_rho_conflate"]) < 0.1
    assert sep["partial_rho_decouple"] < -0.3
    pw = out["power_analysis"]
    assert pw["n_263_adequate_at_reference"] is True
    # analytic MDE ~0.17 at N=263; reference effect far exceeds it
    assert 0.12 < pw["min_detectable_partial_rho_at_263_analytic"] < 0.22
    assert abs(pw["reference_effect_partial_rho"]) > 3 * pw["min_detectable_partial_rho_at_263_analytic"]
    # power curve must actually DROP below 0.8 for a sufficiently weak/scattered axial effect
    powers = [v["power"] for v in pw["power_vs_axial_scatter_at_N263"].values()]
    assert min(powers) < 0.8 and max(powers) >= 0.99
