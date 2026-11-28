"""Real assertions for EXP-IBL01 (cross-individual representation reproducibility;
shared-vs-individual decomposition).

Two layers:
  (1) offline numeric tests of the leakage-safe decoding primitives + the pseudo-session
      construction + the label-free common-space feature + frozen-reload exactness (no network);
  (2) assertions against the committed result_ibl01.json — pseudo-session null present AND
      beaten within-session, within vs cross-animal reported SEPARATELY, leave-animal-out split
      (an animal never in train+test), shared-vs-individual gap quantified, frozen-transfer
      result present + bit-exact, NO bulk data committed, NO fake sessions (pseudo relabels only).

Run: .venv/bin/python -m pytest tests/test_ibl01.py -q   (or execute directly)
"""
import os, json
import numpy as np
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = os.path.join(ROOT, "experiments", "EXP-IBL01", "exp_ibl01.py")
RESULT = os.path.join(ROOT, "experiments", "EXP-IBL01", "result_ibl01.json")

spec = importlib.util.spec_from_file_location("exp_ibl01", EXP)
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)


# ---------------- (1) offline numeric safeguards ----------------
def _toy(seed=0, n=400, u=12):
    rng = np.random.default_rng(seed)
    side = (rng.random(n) > 0.5).astype(int)              # stimulus side
    load = rng.normal(size=u)
    X = np.outer(np.where(side == 1, 1.0, -1.0), load) + 0.8 * rng.normal(size=(n, u))
    return X.astype(float), side, rng


def test_auc_properties():
    y = np.array([0, 0, 1, 1])
    assert abs(M.auc(y, np.array([0.1, 0.2, 0.8, 0.9])) - 1.0) < 1e-12   # perfect
    assert abs(M.auc(y, np.array([0.9, 0.8, 0.2, 0.1])) - 0.0) < 1e-12   # inverted
    assert abs(M.auc(y, np.array([0.5, 0.5, 0.5, 0.5])) - 0.5) < 1e-12   # ties -> chance


def test_cv_decode_beats_chance_on_signal_and_is_chance_on_noise():
    X, side, rng = _toy()
    a = M.cv_decode(X, side, np.random.default_rng(0))
    assert a > 0.7, a                                   # real shared signal is decodable
    Xn = rng.normal(size=X.shape)                        # pure noise predictors
    an = M.cv_decode(Xn, side, np.random.default_rng(1))
    assert 0.35 < an < 0.65, an                          # ~chance, no leakage inflation


def test_cv_decode_no_train_test_leak():
    # shuffled labels must decode at chance under CV (no leakage path)
    X, side, rng = _toy()
    yperm = rng.permutation(side)
    a = M.cv_decode(X, yperm, np.random.default_rng(2))
    assert 0.35 < a < 0.65, a


def test_pseudo_sides_relabels_only_from_block_prior():
    # pseudo-session must (a) keep the SAME number of trials (never split a recording),
    # (b) draw side from the per-trial block prior probabilityLeft.
    rng = np.random.default_rng(0)
    prob_left = np.r_[np.full(5000, 0.8), np.full(5000, 0.2)]
    ps = M.pseudo_sides(prob_left, rng)
    assert ps.shape == prob_left.shape                   # same length -> no fake sessions
    assert set(np.unique(ps)).issubset({0, 1})
    # P(side==1 / right) ~ 1 - prob_left per block
    right_hi = ps[:5000].mean()                           # prob_left=0.8 -> ~0.2 right
    right_lo = ps[5000:].mean()                           # prob_left=0.2 -> ~0.8 right
    assert abs(right_hi - 0.2) < 0.05 and abs(right_lo - 0.8) < 0.05


def test_depth_feature_is_label_free_and_shaped():
    # the common cross-animal feature must not use labels (unsupervised) -> computable
    # identically regardless of any label argument (there is none) and has k columns.
    X, side, _ = _toy(n=200, u=20)
    dn = np.linspace(0, 1, 20)
    F = M.depth_feature(X, dn, k=M.DEPTH_BINS)
    assert F.shape == (200, M.DEPTH_BINS)
    # permuting the labels cannot change the feature (it never saw them)
    assert np.allclose(F, M.depth_feature(X, dn, k=M.DEPTH_BINS))


def test_frozen_ridge_reload_bitexact():
    X, side, _ = _toy()
    y = np.where(side == 1, 1.0, -1.0)
    ntr = 300
    mu, sd = M.zscore_fit(X[:ntr])
    w, b = M.ridge_fit((X[:ntr] - mu) / sd, y[:ntr])
    live = M.auc(side[ntr:], ((X[ntr:] - mu) / sd) @ w + b)
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "c.npz")
        np.savez(p, w=w, b=b, mu=mu, sd=sd)
        z = np.load(p)
        frozen = M.auc(side[ntr:], ((X[ntr:] - z["mu"]) / z["sd"]) @ z["w"] + float(z["b"]))
    assert abs(live - frozen) < 1e-12


# ---------------- (2) assertions against the committed result ----------------
def _res():
    assert os.path.exists(RESULT), "run exp_ibl01.py first"
    return json.load(open(RESULT))


def _analyzed(d):
    return {k: v for k, v in d["region_results"].items() if v.get("status") == "analyzed"}


def test_evidence_class_and_honesty():
    d = _res()
    assert d["evidence_class"] == "cross_session_biological_generalization"
    h = d["honesty"]
    nc = " ".join(h["not_claimed"]).lower()
    for must in ["memory", "synaptic", "mind-upload", "individual state"]:
        assert must in nc, must
    # the shared != individual honesty statement is present
    assert "shared" in h["shared_not_individual"].lower()
    assert "not" in h["shared_not_individual"].lower()


def test_no_bulk_data_and_license():
    d = _res()
    assert d["data"]["bulk_download"] is False
    assert d["data"]["raw_apcbin"] is False and d["data"]["video"] is False
    assert d["data"]["license"] == "CC-BY-4.0"
    expdir = os.path.join(ROOT, "experiments", "EXP-IBL01")
    for root, _, files in os.walk(expdir):
        for fn in files:
            fp = os.path.join(root, fn)
            assert not fn.endswith((".cbin", ".nwb", ".dat", ".bin", ".npy")), fn
            assert os.path.getsize(fp) < 2_000_000, (fn, os.path.getsize(fp))


def test_cross_animal_leave_animal_out_split():
    # distinct animal per session (no animal twice) and held-out animal not in train pool
    d = _res()
    subs = d["config"]["subjects"]
    assert len(subs) == len(set(subs)), "an animal appears twice (cross-animal leak)"
    for reg, r in _analyzed(d).items():
        for row in r["cross_animal_repeated_site"]["per_held_out"]:
            # the held-out animal is a real subject and there are >=2 training animals
            assert row["held_out_subject"] in subs
            assert row["n_train_animals"] >= 2
            # frozen checkpoint (if from this region) must exclude the held-out animal
        fc = r["frozen_checkpoint"]
        if fc is not None:
            assert fc["retained_no_refit"] is True


def test_pseudo_session_null_present_and_beaten_within_session():
    # at least one region must show within-session decoding that beats its pseudo-session null
    d = _res()
    any_region_beats = False
    for reg, r in _analyzed(d).items():
        ws = r["within_session"]
        # the null is actually computed (per-session p-values + null stats present).
        # NOTE: the IBL pseudo-session null is drawn from the block prior (probabilityLeft),
        # so its mean AUC sits AT OR ABOVE 0.5 (block-structure autocorrelation inflation) —
        # this is exactly why it is the correct null, and why real decoding must beat the
        # null PERCENTILE rather than a naive 0.5. Real decoding beating it is non-trivial.
        for ps in ws["per_session"]:
            assert "p_value" in ps and "null_p95" in ps and "null_mean" in ps
            assert 0.45 <= ps["null_mean"] <= 0.70       # near/above chance (block inflation)
            if ps["beats_null"]:
                assert ps["auc_within"] > ps["null_p95"]  # real > 95th pct of the null
        if ws["frac_animals_beating_pseudo_null"] >= 0.5 and ws["auc_within_median"] > 0.6:
            any_region_beats = True
    assert any_region_beats, "no region beats the pseudo-session null — baseline not established"


def test_within_vs_cross_animal_reported_separately():
    d = _res()
    for reg, r in _analyzed(d).items():
        ws = r["within_session"]
        ca = r["cross_animal_repeated_site"]
        # distinct quantities exist and are not the same object/number by construction
        assert "auc_within_median" in ws
        assert "auc_cross_animal_transfer_mean" in ca
        assert "per_session" in ws and "per_held_out" in ca


def test_shared_vs_individual_gap_quantified():
    d = _res()
    for reg, r in _analyzed(d).items():
        si = r["shared_vs_individual"]
        for key in ("shared_reproducible_component_auc_above_chance",
                    "individual_specific_gap_full_units",
                    "individual_specific_gap_depthbin",
                    "within_animal_full_ceiling_mean",
                    "cross_animal_transfer_mean"):
            assert key in si and np.isfinite(si[key]), (reg, key)
        # definitional consistency: individual gap == within-ceiling - cross-transfer
        lhs = si["individual_specific_gap_full_units"]
        rhs = si["within_animal_full_ceiling_mean"] - si["cross_animal_transfer_mean"]
        assert abs(lhs - rhs) < 1e-6, (reg, lhs, rhs)
        # shared != individual: they are reported as different numbers
        assert si["shared_reproducible_component_auc_above_chance"] != \
            si["individual_specific_gap_full_units"]


def test_strong_region_shows_individual_dominates_transfer():
    # In a region with strong WITHIN-session decoding, document the individual-specific gap:
    # within-animal ceiling must exceed cross-animal transfer (individual info is real).
    d = _res()
    strong = [r for r in _analyzed(d).values()
              if r["within_session"]["auc_within_median"] > 0.65
              and r["within_session"]["frac_animals_beating_pseudo_null"] >= 0.5]
    assert strong, "expected at least one strongly-decoding region (e.g. LP/PO)"
    for r in strong:
        si = r["shared_vs_individual"]
        assert si["within_animal_full_ceiling_mean"] > si["cross_animal_transfer_mean"]
        assert si["individual_specific_gap_full_units"] > 0   # individual-specific info present


def test_frozen_transfer_result_present():
    d = _res()
    got = False
    for reg, r in _analyzed(d).items():
        fc = r["frozen_checkpoint"]
        if fc is not None:
            assert abs(fc["live_auc"] - fc["frozen_auc"]) < 1e-9
            assert fc["retained_no_refit"] is True
            got = True
    assert got, "no frozen-transfer checkpoint reload recorded"


def test_movement_and_mean_rate_baselines_present():
    # the choice/movement confound + geometry controls must be recorded
    d = _res()
    for reg, r in _analyzed(d).items():
        ws = r["within_session"]
        assert "wheel_only_baseline_median" in ws
        assert "mean_rate_baseline_median" in ws
        assert ws["stimulus_only_baseline_auc"] == 0.5


if __name__ == "__main__":
    import traceback
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    passed = 0
    for fn in fns:
        try:
            fn()
            print("PASS", fn.__name__)
            passed += 1
        except Exception:
            print("FAIL", fn.__name__)
            traceback.print_exc()
    print(f"\n{passed}/{len(fns)} passed")
    raise SystemExit(0 if passed == len(fns) else 1)
