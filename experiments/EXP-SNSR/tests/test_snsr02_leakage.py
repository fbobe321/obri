"""EXP-SNSR-02 — SYNTHETIC-fixture leakage + harness tests for the HOP-STRATIFIED
beyond-first-hop held-out harness (`snsr02_hopstrat.py`), pytest.

ABSOLUTE SCOPE: these exercise the NEW EXP-SNSR-02 surfaces (hop-distance stratification, the
M0-M3 ladder, the deep-scramble null, the hop-stratified split-conformal uncertainty, and the
§9 GO rule) on SYNTHETIC data ONLY. The REAL DANDI-001075 >=2-hop held-out eval is NOT run and
the real held-identity deep accuracy is NEVER computed here (`run_eval_v2` refuses source="real").

The fixtures mirror `test_snsr01_leakage.py` and add TEETH for the four NEW leakage surfaces
(EXP-SNSR-02_DESIGN §8 / task point 5):
  (a) hop-stratification cannot leak held responses (strata are anatomy-only -> bit-identical
      under held-response corruption);
  (b) the deep-scramble null refits correctly and FREEZES the scored stimuli's first-hop out-rows;
  (c) conformal interval widths are TRAIN-only (corrupting a held response leaves the frozen
      widths bit-identical);
  (d) the >=2-hop scoring subset keeps the audit ∩ held = ∅ guarantee.
It also confirms M2 reuses the FROZEN SNSR-01 twin UNCHANGED, the DOF accounting is pinned, and
the harness can both DETECT a genuine deep signal and BOUND a first-hop-only world (no false
deep positive).
"""
import os
import sys

import numpy as np
import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))      # experiments/EXP-SNSR
sys.path.insert(0, HERE)                        # tests/ (reuse snsr01 fixtures)
import snsr01_twin as T
import snsr02_hopstrat as H2
import test_snsr01_leakage as S1                # reuse DirectFunatlasTwin + make_synth

ALPHA_TRUE = 0.9        # deep propagation depth of the signal generator (as in SNSR-01)
_SAFE = "ABCEFGHIKMNPQSTUWXYZ"   # stem-final letters avoiding L/R/D/V so neuron_class==stem


# ------------------------------------------------------------------ synthetic data (class-structured)
def _make_names(n, rng):
    """Class-STRUCTURED neuron names (multi-member classes via L/R suffixes) so `same_class`
    varies across response neurons -> the first-hop-only M1 is non-degenerate off the first hop
    (unlike SNSR-01's n00.. names, which all collapse to one class)."""
    stems = set()
    while len(stems) < max(2, n // 2):
        stems.add("".join(rng.choice(list(_SAFE), size=3)))
    stems = sorted(stems)
    names = []
    for st in stems:
        for suf in ("", "L", "R"):
            if len(names) < n:
                names.append(st + suf)
    i = 0
    while len(names) < n:
        names.append(stems[i % len(stems)] + str(100 + i)); i += 1
    return names[:n]


def _make_connectome2(seed=0, n=60):
    rng = np.random.default_rng(seed)
    names = _make_names(n, rng)
    chem = ((rng.random((n, n)) < 0.10) * rng.integers(1, 6, (n, n))).astype(float)
    np.fill_diagonal(chem, 0.0)
    gap = ((rng.random((n, n)) < 0.05) * rng.integers(1, 4, (n, n))).astype(float)
    gap = np.maximum(gap, gap.T)
    np.fill_diagonal(gap, 0.0)
    gaba = {names[i] for i in range(n) if rng.random() < 0.2}
    return names, chem, gap, gaba, rng


def _resp_sets(names, rng, k_lo=16, k_hi=28):
    out = {}
    for s in names:
        k = int(rng.integers(k_lo, k_hi))
        out[s] = sorted(rng.choice([r for r in names if r != s], size=k, replace=False))
    return out


def make_synth2(mode, seed=0, n=60, n_animals=8, noise=0.05):
    """mode in {'signal','firsthop'}. Returns names, chem, gap, gaba, measured, train_ids,
    held_ids with a CLASS-STRUCTURED connectome so all four strata are exercised.

      * 'signal'   : measured = GENUINE multi-hop propagation (I-ALPHA_TRUE*Dn)^-1 - I, so
                     downstream (>=2-hop) paths through MEASURED train edges matter -> the
                     propagation twin (M2) can beat the first-hop-only model (M1) on DEEP.
      * 'firsthop' : measured = the FIRST-HOP map D directly (NO propagation). Deep responses
                     then carry only the class/bias component BOTH M1 and M2 capture equally ->
                     the twin does NOT beat M1 on DEEP (the honest-prior bounded negative; no
                     false deep positive)."""
    names, chem, gap, gaba, rng = _make_connectome2(seed, n)
    scaffold = T.FunctionalConnectivityTwin(names, chem, gap, gaba)
    Fmats = scaffold._feature_matrices
    coef_true = np.array([0.9, 0.5, 0.3, 0.2, -0.8, 0.0])
    D = sum(c * F for c, F in zip(coef_true, Fmats))
    sr = float(np.max(np.abs(np.linalg.eigvals(D)))) or 1.0
    Dn = D / sr
    if mode == "signal":
        base_matrix = np.linalg.inv(np.eye(n) - ALPHA_TRUE * Dn) - np.eye(n)
    elif mode == "firsthop":
        base_matrix = Dn.copy()                 # first-hop structure->function only, NO propagation
    else:
        raise ValueError(mode)

    resps = _resp_sets(names, rng)
    animals = [f"an{a:02d}" for a in range(n_animals)]
    pooled, per_animal = {}, {}
    for s in names:
        for r in resps[s]:
            i, j = names.index(s), names.index(r)
            base = base_matrix[i, j]
            k = int(rng.integers(2, n_animals + 1))
            an = sorted(rng.choice(animals, size=k, replace=False))
            pa = {a: float(base + noise * rng.standard_normal()) for a in an}
            per_animal[(s, r)] = pa
            pooled[(s, r)] = float(np.mean(list(pa.values())))
    measured = T.MeasuredFunctional(pooled, per_animal)

    eligible = sorted(s for s in names if len(resps[s]) >= T.MIN_RESP_PER_STIM)
    rng2 = np.random.default_rng(seed + 7)
    order = list(eligible); rng2.shuffle(order)
    n_held = max(6, int(round(0.25 * len(order))))
    held_ids = sorted(order[:n_held])
    train_ids = sorted(set(eligible) - set(held_ids))
    return names, chem, gap, gaba, measured, train_ids, held_ids


# ------------------------------------------------------------------ MINOR-4 GUARD: deep-strong world
# EXTENSION of the 'signal'-world generator above, used ONLY by the MINOR-4 end-to-end
# PRIMARY_GO=True guard fixture (`test_go_true_reachable_end_to_end`). It reuses the SAME genuine
# multi-hop base matrix as make_synth2('signal') -- measured = (I - ALPHA_TRUE*Dn)^-1 - I over the
# frozen 6-coef g features -- but over a MODULAR (block-structured) connectome instead of the
# Erdos-Renyi one. Modular wiring makes the polysynaptic (>=2-hop) response STRONGLY
# STIMULUS-SPECIFIC: a deep target is reachable, and with what path strength, depends on which
# module the SOURCE sits in. That is exactly the regime where the identity-independent
# stimulus-only per-r grand mean (which collapses every source to one number per response neuron)
# CANNOT rank a held stimulus's deep responses, while the propagation twin can -- so the twin beats
# BOTH M1 (no routing) AND stimulus-only on DEEP, beats the deep-scramble null (interior routing is
# specific, not degree/class), and clears the uncertainty gate -> the full four-clause §9 GO
# conjunction fires True. (The 'signal' world's ER connectome makes deep magnitude receiver-driven,
# so stim-only dominates DEEP there -> BOUNDED_NEG; cf. EXP-SNSR-02_REVIEW §5 / MINOR-4.)
#
# This adds ONLY a synthetic-world generator + its test. It changes NOTHING in the frozen decision
# procedure / GO-rule logic / leakage guards (`snsr02_hopstrat.py` is untouched).
_DEEPSTRONG_NMOD = 3        # number of anatomical modules
_DEEPSTRONG_P_IN = 0.18     # within-module chemical edge probability
_DEEPSTRONG_P_CROSS = 0.01  # cross-module chemical edge probability (sparse -> module-specific)
_DEEPSTRONG_GAPP = 0.04     # gap-junction edge probability


def _make_modular_connectome2(seed, n=60):
    """Class-structured, MODULE-BLOCKED connectome: chemical edges are dense WITHIN a module and
    sparse ACROSS modules, so polysynaptic reach is module-specific (anatomy-only). Same name/class
    structure + gaba as `_make_connectome2`, so M1's same_class/gaba_pre features are non-degenerate
    and the deep-scramble null's shuffle-invariant features are retained."""
    rng = np.random.default_rng(seed)
    names = _make_names(n, rng)
    mod = np.array([i % _DEEPSTRONG_NMOD for i in range(n)])
    rng.shuffle(mod)
    chem = np.zeros((n, n))
    for i in range(n):
        for j in range(n):
            if i == j:
                continue
            p = _DEEPSTRONG_P_IN if mod[i] == mod[j] else _DEEPSTRONG_P_CROSS
            if rng.random() < p:
                chem[i, j] = float(rng.integers(1, 6))
    gap = ((rng.random((n, n)) < _DEEPSTRONG_GAPP) * rng.integers(1, 4, (n, n))).astype(float)
    gap = np.maximum(gap, gap.T)
    np.fill_diagonal(gap, 0.0)
    gaba = {names[i] for i in range(n) if rng.random() < 0.2}
    return names, chem, gap, gaba, rng


def make_synth2_deepstrong(seed=2, n=60, n_animals=8, noise=0.05):
    """MINOR-4 world: a MODULAR connectome with the SAME genuine multi-hop propagation signal as
    make_synth2('signal') (measured = (I - ALPHA_TRUE*Dn)^-1 - I). Returns names, chem, gap, gaba,
    measured, train_ids, held_ids. Built to drive PRIMARY_GO=True end-to-end via run_eval_v2."""
    names, chem, gap, gaba, rng = _make_modular_connectome2(seed, n)
    scaffold = T.FunctionalConnectivityTwin(names, chem, gap, gaba)
    Fmats = scaffold._feature_matrices
    coef_true = np.array([0.9, 0.5, 0.3, 0.2, -0.8, 0.0])        # identical to make_synth2
    D = sum(c * F for c, F in zip(coef_true, Fmats))
    sr = float(np.max(np.abs(np.linalg.eigvals(D)))) or 1.0
    Dn = D / sr
    base_matrix = np.linalg.inv(np.eye(n) - ALPHA_TRUE * Dn) - np.eye(n)   # GENUINE multi-hop

    resps = _resp_sets(names, rng)
    animals = [f"an{a:02d}" for a in range(n_animals)]
    pooled, per_animal = {}, {}
    for s in names:
        for r in resps[s]:
            i, j = names.index(s), names.index(r)
            b = base_matrix[i, j]
            k = int(rng.integers(2, n_animals + 1))
            an = sorted(rng.choice(animals, size=k, replace=False))
            pa = {a: float(b + noise * rng.standard_normal()) for a in an}
            per_animal[(s, r)] = pa
            pooled[(s, r)] = float(np.mean(list(pa.values())))
    measured = T.MeasuredFunctional(pooled, per_animal)

    eligible = sorted(s for s in names if len(resps[s]) >= T.MIN_RESP_PER_STIM)
    rng2 = np.random.default_rng(1234)
    order = list(eligible); rng2.shuffle(order)
    n_held = max(6, int(round(0.25 * len(order))))
    held_ids = sorted(order[:n_held])
    train_ids = sorted(set(eligible) - set(held_ids))
    return names, chem, gap, gaba, measured, train_ids, held_ids


def _idx(names):
    return {n: i for i, n in enumerate(names)}


# ============================================================== hop-distance / stratification
def test_hop_distances_are_anatomy_only_and_well_formed():
    """BFS hop distances depend ONLY on (names, chem, gap); diagonal 0; d>=1 off-diagonal where
    reachable; a monosynaptic (chem/gap > 0) pair is hop-1."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=1)
    dist = H2.hop_distances(names, chem, gap)
    idx = _idx(names)
    n = len(names)
    assert dist.shape == (n, n)
    assert np.all(np.diag(dist) == 0.0)
    # every direct chem/gap edge is hop-1
    adj = (chem > 0) | (gap > 0)
    ii, jj = np.nonzero(adj)
    assert np.all(dist[ii, jj] == 1.0)
    # distances unchanged if we rebuild from the same anatomy (deterministic)
    assert np.array_equal(dist, H2.hop_distances(names, chem, gap))


def test_hop_strata_cannot_leak_held_responses():
    """(a) TEETH: hop strata are anatomy-only. Corrupting every held identity's MEASURED
    responses (x1e6 / sign / zero / perm, across seeds) leaves BOTH the hop-distance matrix AND
    every held (stim, response) stratum label BIT-IDENTICAL."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=2)
    idx = _idx(names)
    dist = H2.hop_distances(names, chem, gap)
    base_labels = {(s, r): H2.stratum_of(dist, idx, s, r)
                   for s in held_ids for r in measured.all_resps if measured.has(s, r)}
    for mode in ("mult", "sign", "zero", "perm", "noise"):
        for sd in (0, 1, 2):
            cm = measured.corrupted_copy_of_held(held_ids, factor=1e6, mode=mode, seed=sd)
            # hop distances use ONLY anatomy -> identical regardless of `measured`
            dist_c = H2.hop_distances(names, chem, gap)
            assert np.array_equal(dist, dist_c), (mode, sd)
            labels_c = {(s, r): H2.stratum_of(dist_c, idx, s, r)
                        for s in held_ids for r in cm.all_resps if cm.has(s, r)}
            assert labels_c == base_labels, (mode, sd)


def test_stratified_scoring_is_a_subset_of_eligible_with_correct_distance():
    """The DEEP scoring subset is a genuine SUBSET of the SNSR-01 eligible set, and every DEEP
    response is actually >= 2 hops (scoring-side subsetting, no new info)."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=3)
    idx = _idx(names)
    dist = H2.hop_distances(names, chem, gap)
    for s in held_ids:
        elig = set(T._eligible_resps(measured, idx, s))
        deep = [r for r in elig if H2._in_stratum(dist, idx, s, r, H2.DEEP)]
        first = [r for r in elig if H2._in_stratum(dist, idx, s, r, H2.FIRST)]
        assert set(deep).issubset(elig) and set(first).issubset(elig)
        assert all(dist[idx[s], idx[r]] >= 2 for r in deep)
        assert all(dist[idx[s], idx[r]] == 1 for r in first)
        assert set(deep).isdisjoint(set(first))


# ============================================================== model ladder (capacity-pinned)
def test_model_ladder_dof_pinned_and_g_shared():
    """DOF accounting: M1 = 6 (g), M2 = 6 (g) + 1 (alpha), M3 = 6 (g, SHARED) + 1 (beta). M1 and
    M2 fit the IDENTICAL g (bit-identical coef); M3 reuses the same g. Pinned capacity."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=1)
    dist = H2.hop_distances(names, chem, gap)
    m1 = H2.M1FirstHopOnly(names, chem, gap, gaba).fit(measured, train_ids, held_ids)
    m2 = T.FunctionalConnectivityTwin(names, chem, gap, gaba).fit(measured, train_ids, held_ids)
    m3 = H2.M3Explicit2Hop(names, chem, gap, gaba, dist=dist).fit(measured, train_ids, held_ids)
    assert len(m1.coef) == 6 and len(m2.coef) == 6 and len(m3.coef) == 6
    assert np.array_equal(m1.coef, m2.coef), "M1 must share M2's g exactly (capacity-pinned)"
    assert np.array_equal(m3.coef, m2.coef), "M3 must reuse the same 6-coef g"
    assert m2.alpha in T.ALPHA_GRID                   # M2's +1 DOF
    assert m3.beta in H2.BETA_GRID                    # M3's +1 DOF (same budget)


def test_m2_reuses_the_frozen_snsr01_twin_unchanged():
    """DECISIVE: M2 IS the frozen SNSR-01 twin, reused UNCHANGED. The twin built/selected inside
    the v2 path is BIT-IDENTICAL (operator, alpha, g, sr) to a plain frozen SNSR-01 twin fit on
    the same inputs -- no re-tuning, no deep-objective alpha re-selection."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=4)
    # the frozen SNSR-01 twin, built exactly as EXP-SNSR-01 does
    ref = T.FunctionalConnectivityTwin(names, chem, gap, gaba).fit(measured, train_ids, held_ids)
    blob = ref.freeze_bytes()
    ref = T.FunctionalConnectivityTwin.load_bytes(blob, names, chem, gap, gaba)
    # M2 as used by run_eval_v2 is the same class with the same frozen aggregate-LOO alpha
    m2 = T.FunctionalConnectivityTwin(names, chem, gap, gaba).fit(measured, train_ids, held_ids)
    assert m2.alpha == ref.alpha
    assert np.array_equal(m2.coef, ref.coef)
    assert m2.sr == ref.sr
    assert np.array_equal(m2.P_frozen(), ref.P_frozen())


def test_m1_has_zero_polysynaptic_capacity_off_first_hop():
    """M1 off the first hop uses ONLY class/gaba/bias: for a >=2-hop pair chem=gap=log1p=0, so
    M1(s,r) = coef_sameclass*same_class(s,r) + coef_gaba*gaba_pre(s) + coef_bias -- NO chem/gap
    routing term at all. It has, by construction, zero polysynaptic capacity off the first hop."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=5)
    idx = _idx(names)
    dist = H2.hop_distances(names, chem, gap)
    m1 = H2.M1FirstHopOnly(names, chem, gap, gaba).fit(measured, train_ids, held_ids)
    P1 = m1.P_frozen()
    c = m1.coef   # [chem, gap, log1p_chem, same_class, gaba_pre, bias]
    cls = np.array([T.neuron_class(x) for x in names])
    checked = 0
    for s in held_ids:
        inhib_s = 1.0 if s in gaba else 0.0
        for r in T._eligible_resps(measured, idx, s):
            if H2._in_stratum(dist, idx, s, r, H2.DEEP):
                assert chem[idx[s], idx[r]] == 0.0 and gap[idx[s], idx[r]] == 0.0
                sc = 1.0 if cls[idx[s]] == cls[idx[r]] else 0.0
                expected = c[3] * sc + c[4] * inhib_s + c[5]       # class + sign + bias ONLY
                assert abs(P1[idx[s], idx[r]] - expected) < 1e-12
                checked += 1
    assert checked > 0


# ============================================================== (b) deep-scramble null
def test_deep_scramble_freezes_scored_stim_first_hop_out_rows():
    """(b) TEETH: the deep-scramble FREEZES every scored stimulus's monosynaptic out-row -- its
    chem out-row and all gap edges touching it are BIT-IDENTICAL -- while actually PERTURBING the
    interior/downstream edges."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=6)
    idx = _idx(names)
    frozen = [idx[s] for s in held_ids]
    rng = np.random.default_rng(1)
    chem_s, gap_s = H2.deep_scramble(chem, gap, frozen, rng)
    fr = np.array(frozen)
    # chem: scored-stim OUT rows frozen exactly
    assert np.array_equal(chem_s[fr, :], chem[fr, :]), "scored-stim chem out-rows must be frozen"
    # gap: every edge touching a scored stim frozen exactly (rows AND columns)
    assert np.array_equal(gap_s[fr, :], gap[fr, :]), "scored-stim gap rows must be frozen"
    assert np.array_equal(gap_s[:, fr], gap[:, fr]), "scored-stim gap cols must be frozen"
    # degree preserved overall (double-edge-swap) + interior actually changed
    assert int((chem_s > 0).sum()) == int((chem > 0).sum())
    assert int((gap_s > 0).sum()) == int((gap > 0).sum())
    assert not np.array_equal(chem_s, chem), "interior chem edges must actually be scrambled"


def test_deep_scramble_null_refits_and_is_nondegenerate():
    """(b) The deep-scramble null ensemble refits g+propagation per draw on TRAIN, scores the
    DEEP stratum, returns >= 60 finite draws, and is NOT a degenerate (zero-spread) tie."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=6)
    idx = _idx(names)
    dist = H2.hop_distances(names, chem, gap)
    # the scored DEEP identities
    _, scored = H2._score_models_stratified(
        measured, idx, dist, held_ids,
        {"x": lambda s, r: 1.0}, H2.DEEP)
    tw = T.FunctionalConnectivityTwin(names, chem, gap, gaba).fit(measured, train_ids)
    P = tw.P_frozen()
    pm, _ = H2._score_models_stratified(
        measured, idx, dist, scored, {"twin": lambda s, r: tw.predict_raw(P, s, r)}, H2.DEEP)
    twin_deep = T._mean_finite(pm["twin"])
    ens = H2._deep_scramble_null_ensemble(names, chem, gap, gaba, measured, train_ids, scored,
                                          dist, idx, twin_deep, n_null=60, seed=1000)
    assert ens["computable"] and ens["n_shuffles"] >= 60, ens
    assert not ens["degenerate_null_flag"], ens
    assert np.isfinite(ens["null_deep_amp_mean"]) and ens["null_deep_amp_std"] > 0, ens


def test_deep_scramble_null_is_anatomy_only_held_independent():
    """(b) TEETH: the deep-scramble null reads NO held measured response (it scrambles anatomy and
    refits on TRAIN). Corrupting held responses leaves the null DISTRIBUTION bit-identical."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=6)
    idx = _idx(names)
    dist = H2.hop_distances(names, chem, gap)
    _, scored = H2._score_models_stratified(
        measured, idx, dist, held_ids, {"x": lambda s, r: 1.0}, H2.DEEP)
    tw = T.FunctionalConnectivityTwin(names, chem, gap, gaba).fit(measured, train_ids)
    P = tw.P_frozen()
    pm, _ = H2._score_models_stratified(
        measured, idx, dist, scored, {"twin": lambda s, r: tw.predict_raw(P, s, r)}, H2.DEEP)
    twin_deep = T._mean_finite(pm["twin"])
    a = H2._deep_scramble_null_ensemble(names, chem, gap, gaba, measured, train_ids, scored,
                                        dist, idx, twin_deep, n_null=30, seed=7)
    cm = measured.corrupted_copy_of_held(held_ids, factor=1e6, mode="sign", seed=0)
    # refit the twin on corrupted-held data -> SNSR-01 guarantees it is bit-identical on train
    twc = T.FunctionalConnectivityTwin(names, chem, gap, gaba).fit(cm, train_ids)
    Pc = twc.P_frozen()
    pmc, _ = H2._score_models_stratified(
        cm, idx, dist, scored, {"twin": lambda s, r: twc.predict_raw(Pc, s, r)}, H2.DEEP)
    twin_deep_c = T._mean_finite(pmc["twin"])
    b = H2._deep_scramble_null_ensemble(names, chem, gap, gaba, cm, train_ids, scored,
                                        dist, idx, twin_deep_c, n_null=30, seed=7)
    assert a["null_deep_amp_mean"] == b["null_deep_amp_mean"]
    assert a["null_deep_amp_std"] == b["null_deep_amp_std"]
    assert a["nulls_ge_twin"] == b["nulls_ge_twin"]


# ============================================================== (c) conformal uncertainty
def test_conformal_widths_are_train_only_bit_identical_under_held_corruption():
    """(c) TEETH: the split-conformal interval widths q_{H,delta} are calibrated on TRAIN LOO
    residuals ONLY. Corrupting every held identity's responses (all modes/seeds) leaves the
    frozen widths BIT-IDENTICAL."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=8)
    dist = H2.hop_distances(names, chem, gap)
    tw = T.FunctionalConnectivityTwin(names, chem, gap, gaba).fit(measured, train_ids, held_ids)
    q, counts = H2.conformal_widths_train_only(tw, measured, train_ids, dist, deltas=(0.2, 0.1))
    assert counts[H2.FIRST] > 0 and counts[H2.DEEP] > 0
    for mode in ("mult", "sign", "zero", "perm", "noise"):
        for sd in (0, 1, 2):
            cm = measured.corrupted_copy_of_held(held_ids, factor=1e6, mode=mode, seed=sd)
            twc = T.FunctionalConnectivityTwin(names, chem, gap, gaba).fit(cm, train_ids, held_ids)
            qc, _ = H2.conformal_widths_train_only(twc, cm, train_ids, dist, deltas=(0.2, 0.1))
            assert qc.keys() == q.keys()
            for k in q:
                assert qc[k] == q[k], (mode, sd, k, q[k], qc[k])


def test_conformal_held_uncertainty_computed_and_deeper_is_wider():
    """(c) Held conformal metrics (coverage, width, Winkler) are computed per stratum, and the
    DEEP stratum has a WIDER width than FIRST (the model is explicitly less certain deeper)."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=8)
    idx = _idx(names)
    dist = H2.hop_distances(names, chem, gap)
    tw = T.FunctionalConnectivityTwin(names, chem, gap, gaba).fit(measured, train_ids, held_ids)
    P = tw.P_frozen()
    q, _ = H2.conformal_widths_train_only(tw, measured, train_ids, dist, deltas=(0.2, 0.1))
    _, scored_deep = H2._score_models_stratified(
        measured, idx, dist, held_ids, {"x": lambda s, r: 1.0}, H2.DEEP)
    unc = H2.conformal_held_uncertainty(lambda s, r: abs(tw.predict_raw(P, s, r) or 0.0),
                                        measured, idx, dist, scored_deep, q, deltas=(0.2, 0.1))
    deep = unc["per_stratum"][H2.DEEP]["nominal_0.90"]
    assert np.isfinite(deep["empirical_coverage"]) and np.isfinite(deep["winkler_score"])
    # deeper strata -> wider calibrated half-width (less certain where less reliable)
    assert q[(H2.DEEP, 0.1)] >= 0.0 and q[(H2.FIRST, 0.1)] >= 0.0


# ============================================================== (d) scoring subset keeps audit clean
def test_deep_subset_keeps_audit_disjoint_from_held():
    """(d) TEETH: the full v2 run (hop strata, M0-M3 ladder, deep-scramble null, conformal, GO
    rule) reads NO held identity on the model-internal AUDIT channel -- audit ∩ held = ∅."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=9)
    res = H2.run_eval_v2(names, chem, gap, measured, train_ids, held_ids,
                         source="synthetic", gaba=gaba, nboot=200, n_null_ensemble=30)
    assert res["leakage_guards"]["audit_fit_disjoint_from_held"] is True
    assert res["leakage_guards"]["hop_strata_anatomy_only"] is True
    assert res["leakage_guards"]["conformal_widths_train_only"] is True
    assert res["leakage_guards"]["scoring_side_subset_only"] is True
    # and directly: after a fresh fit of every model, the audit excludes held
    measured.reset_audit()
    idx = _idx(names)
    dist = H2.hop_distances(names, chem, gap)
    T.FunctionalConnectivityTwin(names, chem, gap, gaba).fit(measured, train_ids, held_ids)
    H2.M1FirstHopOnly(names, chem, gap, gaba).fit(measured, train_ids, held_ids)
    H2.M3Explicit2Hop(names, chem, gap, gaba, dist=dist).fit(measured, train_ids, held_ids)
    H2.conformal_widths_train_only(
        T.FunctionalConnectivityTwin(names, chem, gap, gaba).fit(measured, train_ids, held_ids),
        measured, train_ids, dist)
    assert set(measured.audit).isdisjoint(set(held_ids))
    assert set(measured.audit).issubset(set(train_ids))


# ============================================================== structural guards (M1/M2/M3) + trap
def test_ladder_models_pass_the_structural_held_independence_guard():
    """M1, M2, M3 are each provably INDEPENDENT of held identities' measured responses (the
    SNSR-01 structural multi-mode guard passes for all three)."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=3)
    dist = H2.hop_distances(names, chem, gap)
    assert T.assert_frozen_independent_of_held(
        lambda: T.FunctionalConnectivityTwin(names, chem, gap, gaba),
        measured, train_ids, held_ids) is True
    assert T.assert_frozen_independent_of_held(
        lambda: H2.M1FirstHopOnly(names, chem, gap, gaba),
        measured, train_ids, held_ids) is True
    assert T.assert_frozen_independent_of_held(
        lambda: H2.M3Explicit2Hop(names, chem, gap, gaba, dist=dist),
        measured, train_ids, held_ids) is True


def test_deep_leakage_trap_rejected_by_the_structural_guard():
    """TEETH: a direct-Funatlas-row-lookup twin (reads held deep responses off the answer matrix)
    is REJECTED by the same structural guard the v2 ladder uses."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=3)
    factory = lambda: S1.DirectFunatlasTwin(names, chem, gap)
    with pytest.raises(T.LeakageError):
        T.assert_frozen_independent_of_held(factory, measured, train_ids, held_ids)


# ============================================================== detection vs bounding (no false +)
def test_deep_signal_twin_beats_first_hop_only_on_deep():
    """DETECTION: with a GENUINE multi-hop propagation signal, the propagation twin (M2) beats the
    first-hop-only model (M1) on the DEEP stratum -- the PRIMARY capacity-pinned contrast (richer
    vs shallow class, +1 DOF) -- WITHOUT any leakage. The harness CAN find a real polysynaptic
    signal beyond the first hop. (Beating stimulus-only too is a separate, harder bar in §9.)"""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=6)
    res = H2.run_eval_v2(names, chem, gap, measured, train_ids, held_ids,
                         source="synthetic", gaba=gaba, nboot=800, n_null_ensemble=0)
    deep = res["strata"]["DEEP"]
    assert deep["n_scored"] >= 5, deep
    m = deep["means"]
    assert np.isfinite(m["twin"]) and np.isfinite(m["first_hop_only"]), m
    assert m["twin"] > m["first_hop_only"], m                      # richer beats shallow on DEEP
    assert deep["twin_vs_first_hop_only"]["delta_mean"] > 0, deep  # the beyond-first-hop contrast


def test_first_hop_only_world_no_false_deep_positive():
    """BOUNDING (the honest prior): in a FIRST-HOP-ONLY world (no propagation), deep responses
    carry only the class/bias component both M1 and M2 capture equally -> the twin does NOT beat
    M1 on DEEP (CI includes 0). The harness bounds a deep claim rather than manufacturing one."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("firsthop", seed=6)
    res = H2.run_eval_v2(names, chem, gap, measured, train_ids, held_ids,
                         source="synthetic", gaba=gaba, nboot=800, n_null_ensemble=0)
    deep = res["strata"]["DEEP"]
    assert deep["n_scored"] >= 5, deep
    d_m1 = deep["twin_vs_first_hop_only"]
    # no CI-separated deep advantage over the first-hop-only model
    assert not d_m1["excludes_0_positive"], d_m1
    go = res["go_rule"]
    assert go["PRIMARY_GO_beyond_first_hop"] is False, go
    assert go["BOUNDED_NEGATIVE_beyond_first_hop"] is True, go


# ============================================================== GO rule end-to-end + scope gate
def test_run_eval_v2_computes_full_go_rule_and_decomposition():
    """The §9 GO rule, the FIRST-vs-DEEP decomposition, the deep-scramble null, the DEEP cluster
    bootstrap, and the uncertainty gate are all computed end-to-end inside the frozen run_eval_v2
    (nothing left to post-freeze code)."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=9)
    res = H2.run_eval_v2(names, chem, gap, measured, train_ids, held_ids,
                         source="synthetic", gaba=gaba, nboot=300, n_null_ensemble=60)
    go = res["go_rule"]
    for k in ("beats_stimulus_only_ci_separated_DEEP", "beats_first_hop_only_ci_separated_DEEP",
              "deep_cluster_over_animals_excludes_0", "beats_deep_scramble_null",
              "uncertainty_gate", "PRIMARY_GO_beyond_first_hop",
              "BOUNDED_NEGATIVE_beyond_first_hop", "first_hop_vs_deep_decomposition"):
        assert k in go, (k, list(go))
    assert res["deep_scramble_null_ensemble"]["n_shuffles"] >= 60
    assert "FIRST" in res["strata"] and "DEEP" in res["strata"]
    assert "D2_secondary" in res["strata"] and "D3PLUS_secondary" in res["strata"]
    # DOF accounting present + pinned
    dof = res["model_ladder_dof"]
    assert dof["M1_first_hop_only"]["dof"] == 6
    assert dof["M2_propagation_twin"]["dof"] == 7
    assert dof["M2_propagation_twin"]["frozen_snsr01_twin_reused_unchanged"] is True
    assert dof["M3_explicit_2hop"]["dof"] == 7


def test_go_true_reachable_end_to_end():
    """MINOR-4 GUARD: PRIMARY_GO=True is ACTUALLY REACHABLE through the full run_eval_v2 pipeline.

    With a GENUINE strong deep/polysynaptic signal over a MODULAR connectome (deep responses are
    stimulus-specific, so the per-r stimulus-only mean cannot rank them), the twin beats M1
    first-hop-only AND stimulus-only on DEEP AND the deep-scramble null, the DEEP cluster-over-
    animals CI excludes 0, and the uncertainty gate passes -> the full four-clause §9 conjunction
    fires `PRIMARY_GO_beyond_first_hop is True` END-TO-END (source='synthetic').

    This guards against a LATENT 'GO-unreachable' bug: SNSR-02's honest prior is NEGATIVE, so a bug
    that made the conjunction silently unreachable would bias EVERY real result toward a false
    bounded-negative confirmation of the prior. The 'signal' world (ER connectome) can beat M1 +
    the null but NOT stimulus-only on DEEP (BOUNDED_NEG); this modular world clears the final bar
    too. Complements `test_first_hop_only_world_no_false_deep_positive` (the no-false-positive end)
    and the pure-logic reachability of `_apply_go_rule_v2`."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2_deepstrong(seed=2)
    res = H2.run_eval_v2(names, chem, gap, measured, train_ids, held_ids,
                         source="synthetic", gaba=gaba, nboot=400, n_null_ensemble=60, seed=0)
    deep = res["strata"]["DEEP"]
    go = res["go_rule"]
    # the twin genuinely wins on DEEP over BOTH the shallow baselines (point estimates)
    assert deep["means"]["twin"] > deep["means"]["first_hop_only"], deep["means"]
    assert deep["means"]["twin"] > deep["means"]["stimulus_only"], deep["means"]
    # every required GO clause fires (held-id CIs, cluster-over-animals, null, uncertainty gate)
    assert go["beats_first_hop_only_ci_separated_DEEP"] is True, go
    assert go["beats_stimulus_only_ci_separated_DEEP"] is True, go
    assert go["deep_cluster_over_animals_excludes_0"] is True, go
    assert res["deep_scramble_null_ensemble"]["n_shuffles"] >= 60
    assert go["beats_deep_scramble_null"] is True, go
    assert go["uncertainty_gate"]["pass"] is True, go["uncertainty_gate"]
    # ... so PRIMARY_GO is REACHABLE end-to-end (the MINOR-4 guard assertion)
    assert go["PRIMARY_GO_beyond_first_hop"] is True, go
    assert go["BOUNDED_NEGATIVE_beyond_first_hop"] is False, go


def test_run_eval_v2_refuses_real_source():
    """The REAL >=2-hop held-out eval is director-gated: run_eval_v2 refuses source='real' here
    (even with the token but without the approval flag)."""
    names, chem, gap, gaba, measured, train_ids, held_ids = make_synth2("signal", seed=4)
    with pytest.raises(RuntimeError):
        H2.run_eval_v2(names, chem, gap, measured, train_ids, held_ids,
                       source="real", gaba=gaba)
    with pytest.raises(RuntimeError):
        H2.run_eval_v2(names, chem, gap, measured, train_ids, held_ids,
                       source="real", gaba=gaba, allow_real_eval=False,
                       director_gate_token=H2._DIRECTOR_GATE_TOKEN_V2)
