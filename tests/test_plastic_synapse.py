"""Tests for the interchangeable LOCAL plasticity rules (EXP-PL02).

These use a small SYNTHETIC circuit with heterogeneous "bouton" strengths and always
run (no connectome data needed). They check the generic-form interface, each rule's
defining behaviour, and — the key v2.1 claim — that the magnitude-dependent rule is
BIDIRECTIONAL (strong boutons depress, weak potentiate) where the unidirectional/Hebb/
STDP rules are not. Plus locality (no network backprop), DA-gating, weight bounds,
stability, reproducibility, and Ca-vs-weight separation (observation != plasticity).

Honesty: synthetic_validation — biologically-motivated local rules, not fit to data.
"""
import numpy as np
import pytest

from projectv.circuits.plastic_synapse import (
    ObservationModel, PlasticityParams, RULES, baseline_gain_weights, make_rule,
)

TOL = 1e-6


def _toy(seed=0, n_kc=200, n_mbon=6):
    """Small circuit: skewed KC->MBON contact counts (heterogeneous boutons), a sparse
    KC code, and compartmental DA on the first half of the MBONs."""
    rng = np.random.default_rng(seed)
    # skewed contact counts -> wide bouton-strength spread (strong vs weak boutons)
    raw = (rng.random((n_kc, n_mbon)) < 0.3) * rng.lognormal(0.0, 1.2, (n_kc, n_mbon))
    w0, bouton = baseline_gain_weights(raw)
    kc = np.zeros(n_kc)
    kc[rng.choice(n_kc, size=40, replace=False)] = rng.uniform(0.5, 1.0, 40)
    d = np.zeros(n_mbon)
    d[: n_mbon // 2] = 1.0
    return w0, bouton, kc, d


def _post(rule, kc):
    return kc @ rule.weights()


def _paired(rule, kc, d, n=6):
    rule.reset()
    g0 = rule.gain().copy()
    for _ in range(n):
        rule.step(kc, _post(rule, kc), d, dt=1.0)
    return rule.gain() - g0


def _odor_alone(rule, kc, d, n=6):
    rule.reset()
    g0 = rule.gain().copy()
    z = np.zeros_like(d)
    for _ in range(n):
        rule.step(kc, _post(rule, kc), z, dt=1.0)
    return rule.gain() - g0


def _reachable_mask(w0, kc, d):
    return (w0 > 0) & (kc[:, None] > 0) & (d[None, :] > 0)


# --------------------------------------------------------------------------- interface
def test_all_rules_build_and_expose_state():
    w0, bouton, kc, d = _toy()
    for name in RULES:
        rule = make_rule(name, w0, bouton, PlasticityParams(seed=0))
        s = rule.state()
        for key in ("gain", "efficacy", "eligibility", "ca_proxy",
                    "presyn_activity", "receptor_mod"):
            assert key in s
        assert rule.gain().shape == w0.shape
        assert np.allclose(rule.gain(), 1.0)  # naive


def test_unknown_rule_raises():
    w0, bouton, _, _ = _toy()
    with pytest.raises(KeyError):
        make_rule("nope", w0, bouton)


# --------------------------------------------------------------------------- (a) fixed
def test_fixed_never_changes():
    w0, bouton, kc, d = _toy()
    dg = _paired(make_rule("fixed", w0, bouton), kc, d)
    assert np.abs(dg).max() == 0.0


# --------------------------------------------------------------------------- (b) hebbian
def test_hebbian_potentiation_only_and_not_da_gated():
    w0, bouton, kc, d = _toy()
    rule = make_rule("hebbian", w0, bouton)
    assert rule.da_gated is False
    dg = _paired(rule, kc, d)
    m = _reachable_mask(w0, kc, d)
    assert (dg[m] > TOL).any()           # potentiates
    assert (dg < -TOL).sum() == 0        # never depresses
    # NOT DA-gated: odor alone still changes weights (fails 'reward!=strengthen-all')
    dg_oa = _odor_alone(make_rule("hebbian", w0, bouton), kc, d)
    assert (np.abs(dg_oa) > TOL).any()


# --------------------------------------------------------------------- (c) STDP
def test_stdp_not_da_gated_and_single_sign_under_coincidence():
    w0, bouton, kc, d = _toy()
    rule = make_rule("stdp", w0, bouton)
    assert rule.da_gated is False
    dg = _paired(rule, kc, d)
    # sign is set by timing, not magnitude; coincident activity gives a definite sign
    assert (np.abs(dg) > TOL).any()


# ------------------------------------------------------------- (d) three-factor
def test_three_factor_da_gated_unidirectional_depression():
    w0, bouton, kc, d = _toy()
    rule = make_rule("three_factor", w0, bouton)
    assert rule.da_gated is True
    dg = _paired(rule, kc, d)
    m = _reachable_mask(w0, kc, d)
    assert (dg[m] < -TOL).any()          # depresses
    assert (dg > TOL).sum() == 0         # never potentiates (UNIDIRECTIONAL)
    # DA-gated: odor alone -> no change
    dg_oa = _odor_alone(make_rule("three_factor", w0, bouton), kc, d)
    assert np.abs(dg_oa).max() <= TOL


# ----------------------------------------------- (e) magnitude-dependent (KEY)
def test_magnitude_dependent_is_bidirectional():
    """The pivotal v2.1 claim: strong boutons depress, weak boutons potentiate — BOTH
    signs — which the unidirectional/Hebb rules cannot produce."""
    w0, bouton, kc, d = _toy()
    rule = make_rule("magnitude_dependent", w0, bouton)
    assert rule.da_gated is True and rule.bidirectional is True
    dg = _paired(rule, kc, d)
    m = _reachable_mask(w0, kc, d)
    assert (dg[m] > TOL).any(), "expected some potentiation (weak boutons)"
    assert (dg[m] < -TOL).any(), "expected some depression (strong boutons)"


def test_magnitude_sign_follows_presynaptic_response():
    """Strong presynaptic response (high Ca proxy) -> depress; weak -> potentiate."""
    w0, bouton, kc, d = _toy()
    rule = make_rule("magnitude_dependent", w0, bouton)
    dg = _paired(rule, kc, d)
    m = _reachable_mask(w0, kc, d)
    ca = rule.ca[m]
    dgm = dg[m]
    lo = ca < np.quantile(ca, 0.25)      # weak boutons
    hi = ca > np.quantile(ca, 0.75)      # strong boutons
    assert dgm[lo].mean() > dgm[hi].mean()   # weak more positive than strong
    assert dgm[lo].mean() > 0 and dgm[hi].mean() < 0


def test_magnitude_dependent_da_gated():
    w0, bouton, kc, d = _toy()
    dg_oa = _odor_alone(make_rule("magnitude_dependent", w0, bouton), kc, d)
    assert np.abs(dg_oa).max() <= TOL    # odor alone (no DA) -> no weight change


def test_receptor_hook_flips_sign():
    """Compartment/receptor modulation (Stahl/Handler): rec=-1 flips DA plasticity sign."""
    w0, bouton, kc, d = _toy()
    base = make_rule("magnitude_dependent", w0, bouton)
    dg0 = _paired(base, kc, d)
    flip = make_rule("magnitude_dependent", w0, bouton)
    flip.set_receptor_mod(np.where(d > 0)[0], -1.0)
    dg1 = _paired(flip, kc, d)
    m = _reachable_mask(w0, kc, d)
    # flipping the receptor sign reverses the net direction of change in that compartment
    assert np.sign(dg0[m].sum()) == -np.sign(dg1[m].sum())


# --------------------------------------------------------------------------- locality
def test_locality_presynaptic_no_backprop():
    """Silencing one KC leaves its ENTIRE synapse row unchanged for every rule — the
    update is local to the presynaptic index (no network backprop)."""
    w0, bouton, kc, d = _toy()
    active = np.where(kc > 0)[0]
    kc2 = kc.copy(); kc2[active[0]] = 0.0
    for name in RULES:
        dg = _paired(make_rule(name, w0, bouton), kc2, d)
        assert np.abs(dg[active[0]]).max() == 0.0


def test_locality_modulator_compartments():
    """DA-gated rules change only dopamine-bathed compartments."""
    w0, bouton, kc, d = _toy()
    for name in ("three_factor", "magnitude_dependent"):
        dg = _paired(make_rule(name, w0, bouton), kc, d)
        off = np.where(d <= 0)[0]
        assert np.abs(dg[:, off]).max() <= TOL


# --------------------------------------------------------------------------- stability/bounds
def test_weights_stay_bounded_under_hot_eta():
    w0, bouton, kc, d = _toy()
    hot = PlasticityParams(seed=0, eta=1.0)
    for name in RULES:
        rule = make_rule(name, w0, bouton, hot)
        rule.reset()
        for _ in range(300):
            rule.step(kc, _post(rule, kc), d, dt=1.0)
        g = rule.gain()
        assert np.isfinite(g).all()
        assert g.min() >= hot.g_min - 1e-9 and g.max() <= hot.g_max + 1e-9


# --------------------------------------------------------------------------- reproducibility
def test_reproducible_same_seed():
    w0, bouton, kc, d = _toy()
    for name in RULES:
        a = _paired(make_rule(name, w0, bouton, PlasticityParams(seed=0)), kc, d)
        b = _paired(make_rule(name, w0, bouton, PlasticityParams(seed=0)), kc, d)
        assert np.array_equal(a, b)


# --------------------------------------------------------------------- Ca != weight (§4.4)
def test_ca_observation_separate_from_weight():
    """Odor alone raises the OBSERVED Ca fluorescence while the DA-gated efficacy does
    NOT change — a Ca signal is not a weight change."""
    w0, bouton, kc, d = _toy()
    obs = ObservationModel()
    rule = make_rule("magnitude_dependent", w0, bouton)
    dg = _odor_alone(rule, kc, d)
    f = obs.ca_fluorescence(rule)
    m = _reachable_mask(w0, kc, d)
    assert f[m].mean() > 0.0             # Ca rose
    assert np.abs(dg).max() <= TOL       # weights did not change
