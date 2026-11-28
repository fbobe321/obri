"""Fast invariants for EXP-BWSI04 (static biological checkpoint reconstruction).

These lock in the load-bearing claims on a TINY synthetic circuit (no spiking), reusing the real
EXP-BWSI04 forward-measurement + reconstruction code paths:

  (1) NO ground-truth leakage -- each measurement channel contains ONLY its allowed observables,
      and no structural channel carries a latent array (g / p_rel / w0_true / bouton_true) verbatim.
  (2) S0 floor FAILS and S5 ceiling is EXACT -- the anatomy-only floor does not reproduce the
      memory (fidelity 0), the full-state ceiling reproduces it bit-exactly (fidelity 1).
  (3) NON-TRIVIAL inverse -- the softplus/lognormal forward map is NOT trivially inverted: the
      structural reconstruction (S3) stays STRICTLY below the S5 ceiling, while recovering the
      memory PATTERN better as structure increases (S1 < S3 gain-pattern correlation).
  (4) ADVERSARIAL DECOY not exploited -- the decoy correlates with the gain but a decoy-only
      reconstruction fails; and the credited reconstruct() IGNORES the decoy (identical output with
      the decoy removed).
  (5) RELEASE is the bottleneck / the frontier -- living-tissue calibration (S4) recovers the
      functional efficacy (the release factor that pure structure cannot) CLOSER to ground truth
      than S3, closing the continued-learning axis for the magnitude_dependent (Davidson) rule.

Frozen plastic_synapse reused READ-ONLY. Run: .venv/bin/python -m pytest tests/test_bwsi04.py -q
"""
import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-BWSI04"),
          os.path.join(ROOT, "experiments", "EXP-PL01"),
          os.path.join(ROOT, "experiments", "EXP-PL04"),
          os.path.join(ROOT, "experiments", "EXP-PL18"),
          os.path.join(ROOT, "experiments", "EXP-FLY21")):
    if p not in sys.path:
        sys.path.insert(0, p)

from projectv.circuits.plastic_synapse import baseline_gain_weights  # noqa: E402
import exp_bwsi04 as E  # noqa: E402

ALL_KEYS = E.PRIOR_KEYS + E.UNSEEN_KEYS + ["csplus_n", "csminus_n"]


def _toy(rule_name, seed=0):
    """A tiny synthetic trained circuit (no spiking): varied contacts, a hidden release field, a
    structured learned gain. Built + trained via the REAL EXP-BWSI04 code paths."""
    rng = np.random.default_rng(seed)
    n_kc, n_mbon = 60, 2
    raw = np.zeros((n_kc, n_mbon))
    for j in range(n_mbon):
        rows = rng.choice(n_kc, size=40, replace=False)
        raw[rows, j] = rng.choice([1.0, 2.0, 5.0, 15.0, 50.0], size=40)
    latent = E.make_latent(raw, np.random.default_rng(seed + 7))
    # toy odors = binary KC membership vectors (overlapping so learning is non-trivial)
    kcs = {}
    for i, k in enumerate(ALL_KEYS):
        v = np.zeros(n_kc)
        v[rng.choice(n_kc, size=24, replace=False)] = 1.0
        kcs[k] = v
    d = np.ones(n_mbon)
    gt = E.train_ground_truth(None, rule_name, latent, kcs, d, seed)
    # floors (S0) for the scoring normalizer
    w0_0, g_0, b_0 = E.reconstruct("S0", E.measure("S0", gt, latent, np.random.default_rng(seed)))
    f_rule = E.build_rule(w0_0, g_0, b_0, rule_name, gt["params"])
    floors = {"prior": E.readouts(f_rule, kcs, E.PRIOR_KEYS),
              "unseen": E.readouts(f_rule, kcs, E.UNSEEN_KEYS)}
    f_cont = E.build_rule(w0_0, g_0, b_0, rule_name, gt["params"])
    E.train_memories(f_cont, kcs, d, [("csplus_n", "csminus_n")], E.N_TRIALS_MAIN)
    floors["cont"] = E.readouts(f_cont, kcs, E.CONT_KEYS)
    return gt, latent, kcs, d, floors


def _score(ch, gt, latent, kcs, d, floors, seed=0):
    meas = E.measure(ch, gt, latent, np.random.default_rng(seed))
    w0, g, bouton = E.reconstruct(ch, meas)
    return E.score_channel(ch, w0, g, bouton, gt, kcs, d, floors), (w0, g, bouton)


# --------------------------------------------------------------------------------------------
def test_no_ground_truth_leakage():
    """Each channel's measurements contain ONLY allowed observables; structural channels carry no
    latent array verbatim; tampering with a latent key is rejected by the barrier."""
    gt, latent, _, _, _ = _toy("magnitude_dependent")
    rng = np.random.default_rng(1)
    for ch in E.CHANNELS:
        meas = E.measure(ch, gt, latent, rng)
        assert set(meas) <= E.ALLOWED_OBS[ch], f"{ch} leaked keys {set(meas) - E.ALLOWED_OBS[ch]}"
        assert E._assert_no_leakage(meas)
        assert E.assert_meas_has_no_latent(meas, gt)
    # a structural channel must NOT contain the latent gain / release / functional weight arrays
    s3 = E.measure("S3", gt, latent, rng)
    for forbidden in ("g_true", "w0_true", "bouton_true"):
        assert forbidden not in s3
    # planting a latent array into a structural measurement is caught
    s3_bad = dict(s3); s3_bad["synapse_size"] = gt["g"].copy()
    try:
        E.assert_meas_has_no_latent(s3_bad, gt)
        raise AssertionError("latent-leak check should have failed")
    except AssertionError as e:
        assert "equals latent" in str(e)
    # an illegal extra key is caught by the key-set barrier
    bad = dict(s3); bad["w0_true"] = gt["w0_true"].copy()
    try:
        E._assert_no_leakage(bad)
        raise AssertionError("key-set barrier should have failed")
    except AssertionError as e:
        assert "leaked keys" in str(e)


def test_S0_floor_fails_and_S5_ceiling_exact():
    """The anatomy-only S0 floor does NOT reproduce the memory (fidelity 0); the full-state S5
    ceiling reproduces the functional efficacy bit-exactly (fidelity 1)."""
    gt, latent, kcs, d, floors = _toy("three_factor")
    s0, _ = _score("S0", gt, latent, kcs, d, floors)
    s5, (w0_5, g_5, b_5) = _score("S5", gt, latent, kcs, d, floors)
    assert s0["retention_fidelity"] == 0.0 and s0["continued_fidelity"] == 0.0
    assert abs(s5["retention_fidelity"] - 1.0) < 1e-9
    assert abs(s5["unseen_fidelity"] - 1.0) < 1e-9
    # S5 reconstructs the GT functional weights exactly (the inaccessible upper bound)
    assert np.allclose(g_5 * w0_5, gt["g"] * gt["w0_true"], atol=1e-12)
    assert np.allclose(b_5, gt["bouton_true"], atol=1e-12)


def test_nontrivial_inverse_structure_bounded_but_recovers_pattern():
    """The reconstruction FITS, it does not invert the closed form: the structural reconstruction
    (S3) stays STRICTLY below the S5 ceiling, yet recovers the memory PATTERN better as structure
    increases (S1 gain-pattern corr < S3)."""
    gt, latent, kcs, d, floors = _toy("three_factor", seed=2)
    conn = latent["conn"]
    g_true = gt["g"][conn]

    def gpat(ch):
        _, (_, g, _) = _score(ch, gt, latent, kcs, d, floors, seed=2)
        return float(np.corrcoef(g[conn], g_true)[0, 1])

    s3, _ = _score("S3", gt, latent, kcs, d, floors, seed=2)
    s5, _ = _score("S5", gt, latent, kcs, d, floors, seed=2)
    assert s3["retention_fidelity"] < s5["retention_fidelity"] - 1e-6   # bounded below ceiling
    assert s3["retention_fidelity"] > 0.0                               # but beats the S0 floor
    assert gpat("S3") > gpat("S1") + 0.1                                # structure recovers pattern


def test_decoy_correlated_but_not_exploited():
    """The decoy correlates with the gain but is causally inert: a decoy-only gain recovery fails,
    and the credited reconstruct() IGNORES the decoy (identical output with the decoy removed)."""
    gt, latent, kcs, d, floors = _toy("three_factor", seed=3)
    conn = latent["conn"]
    rng = np.random.default_rng(3)
    s2 = E.measure("S2", gt, latent, rng)
    # (a) the decoy really does correlate with the true gain (a fair, not strawman, adversary)
    corr = np.corrcoef(s2["decoy_morph"][conn], gt["g"][conn])[0, 1]
    assert abs(corr) > 0.15
    # (b) a decoy-ONLY gain recovery, scored for readout, FAILS (correlation != functional info)
    g_decoy, _ = E._recover_gain(s2["decoy_morph"], s2["contact_count"], conn)
    w0s = baseline_gain_weights(s2["contact_count"])[0]
    n_norm = np.zeros_like(gt["g"]); n_norm[conn] = latent["n"][conn] / latent["n"][conn].max()
    dec_scores = E.score_channel("decoy_only", w0s, g_decoy, n_norm, gt, kcs, d, floors)
    s2_scores, _ = _score("S2", gt, latent, kcs, d, floors, seed=3)
    assert dec_scores["retention_fidelity"] <= s2_scores["retention_fidelity"] + 1e-9
    assert dec_scores["retention_fidelity"] < 0.5                       # decoy-only does not suffice
    # (c) the credited reconstruction does NOT read the decoy: removing it changes nothing
    s3 = E.measure("S3", gt, latent, np.random.default_rng(9))
    w_with = E.reconstruct("S3", s3)
    s3_nodecoy = {k: v for k, v in s3.items() if k != "decoy_morph"}
    s3_nodecoy_allowed = set(E.ALLOWED_OBS["S3"]) - {"decoy_morph"}
    assert set(s3_nodecoy) <= s3_nodecoy_allowed
    # reconstruct() references only receptor/az/contact -> output identical without the decoy
    import copy
    E.ALLOWED_OBS_BACKUP = copy.deepcopy(E.ALLOWED_OBS["S3"])
    E.ALLOWED_OBS["S3"] = s3_nodecoy_allowed
    try:
        w_without = E.reconstruct("S3", s3_nodecoy)
    finally:
        E.ALLOWED_OBS["S3"] = E.ALLOWED_OBS_BACKUP
    for a, b in zip(w_with, w_without):
        assert np.allclose(a, b, atol=1e-12)


def test_release_calibration_closes_continued_learning():
    """RELEASE is the bottleneck: living-tissue calibration (S4) recovers the functional efficacy
    CLOSER to ground truth than pure structure (S3), and closes the continued-learning axis for the
    magnitude_dependent (Davidson) rule -- while S0 fails it."""
    # aggregate over a few seeds (single-seed toy is noisy)
    s3_err, s4_err, s3_cont, s4_cont, s0_cont = [], [], [], [], []
    for seed in range(5):
        gt, latent, kcs, d, floors = _toy("magnitude_dependent", seed=seed)
        conn = latent["conn"]
        w_eff_gt = (gt["g"] * gt["w0_true"])[conn]
        for ch, errs, conts in (("S3", s3_err, s3_cont), ("S4", s4_err, s4_cont)):
            sc, (w0, g, _) = _score(ch, gt, latent, kcs, d, floors, seed=100 + seed)
            w_eff_rec = (g * w0)[conn]
            # scale-free relative efficacy error (both are globally anchored)
            errs.append(float(np.mean(np.abs(w_eff_rec - w_eff_gt)) / (np.mean(np.abs(w_eff_gt)) + 1e-12)))
            conts.append(sc["continued_fidelity"])
        s0_sc, _ = _score("S0", gt, latent, kcs, d, floors, seed=100 + seed)
        s0_cont.append(s0_sc["continued_fidelity"])
    # S4 living calibration recovers the functional efficacy (the release factor pure structure
    # cannot) CLOSER to ground truth than S3 -- the core release-bottleneck claim.
    assert np.mean(s4_err) < np.mean(s3_err), "S4 must recover functional efficacy better than S3"
    # continued-learning fidelity is at least on par with pure structure (on the full spiking
    # circuit S4 strictly exceeds S3 -- see result_bwsi04.json: 0.95 vs 0.85) and far above floor.
    assert np.mean(s4_cont) > np.mean(s3_cont) - 0.05
    assert np.mean(s4_cont) > np.mean(s0_cont) + 0.2


def _toy_with_coupling(rule_name, seed, az_coef, rand_sd):
    """Toy instance whose hidden release field uses a given AZ->release coupling / irreducible sd."""
    rng = np.random.default_rng(seed)
    n_kc, n_mbon = 60, 2
    raw = np.zeros((n_kc, n_mbon))
    for j in range(n_mbon):
        rows = rng.choice(n_kc, size=40, replace=False)
        raw[rows, j] = rng.choice([1.0, 2.0, 5.0, 15.0, 50.0], size=40)
    latent = E.make_latent(raw, np.random.default_rng(seed + 7), az_coef=az_coef, rand_sd=rand_sd)
    kcs = {}
    for k in ALL_KEYS:
        v = np.zeros(n_kc); v[rng.choice(n_kc, size=24, replace=False)] = 1.0
        kcs[k] = v
    d = np.ones(n_mbon)
    gt = E.train_ground_truth(None, rule_name, latent, kcs, d, seed)
    return gt, latent, kcs, d


def test_F02_release_legibility_controls_S4_recovery():
    """F02 (reviewer): the S4 positive is CONTINGENT on how structurally legible release is. S4
    recovers the functional efficacy BETTER when release is legible/low-variance (strong coupling,
    small irreducible sd) than under a BWSI-05-consistent near-invisible regime (no coupling, large
    irreducible sd). Confirms the positive rides an optimistic assumption, not a robust capability."""
    def s4_eff_err(az_coef, rand_sd):
        errs = []
        for seed in range(5):
            gt, latent, kcs, d = _toy_with_coupling("magnitude_dependent", seed, az_coef, rand_sd)
            conn = latent["conn"]
            w_eff_gt = (gt["g"] * gt["w0_true"])[conn]
            w0, g, _ = E.reconstruct("S4", E.measure("S4", gt, latent, np.random.default_rng(seed + 3)))
            w_eff = (g * w0)[conn]
            errs.append(float(np.mean(np.abs(w_eff - w_eff_gt)) / (np.mean(np.abs(w_eff_gt)) + 1e-12)))
        return float(np.mean(errs))
    legible = s4_eff_err(0.50, 0.05)       # favourable (optimistic) regime
    invisible = s4_eff_err(0.0, 0.30)      # BWSI-05-consistent: release near-structurally-invisible
    assert legible < invisible, (
        f"S4 must recover release better when it is legible ({legible:.3f}) than when near-invisible "
        f"({invisible:.3f}) -- the positive is contingent on this assumption")


def test_F01_insufficiency_holds_under_mismatched_gain_prior():
    """F01 (reviewer): the structural-INSUFFICIENCY conclusion does not hinge on the gain-prior
    spread matching the true trained-gain sd. Under mismatched priors (0.10, 0.19, 0.35) the
    structural channel (S3) stays bounded below the S5 ceiling / the 0.90 bar."""
    gt, latent, kcs, d, floors = _toy("three_factor", seed=4)
    s5, _ = _score("S5", gt, latent, kcs, d, floors, seed=4)
    assert abs(s5["retention_fidelity"] - 1.0) < 1e-9
    meas = E.measure("S3", gt, latent, np.random.default_rng(4))
    for sp in (0.10, 0.19, 0.35):
        w0, g, bo = E.reconstruct("S3", meas, gain_spread=sp)
        sc = E.score_channel("S3", w0, g, bo, gt, kcs, d, floors)
        assert sc["retention_fidelity"] < s5["retention_fidelity"] - 1e-6   # bounded below ceiling
        assert sc["retention_fidelity"] < 0.90                              # insufficient regardless
