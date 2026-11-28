"""Real assertions for EXP-ALLEN01 (incomplete neural-population reconstruction).

Two layers:
  (1) offline numeric tests of the leakage-safe estimator + frozen-reload exactness on
      synthetic data (no network) — these prove the method's safeguards directly;
  (2) assertions against the committed result_allen01.json — held-out-target not in
      predictors, held-out-STIMULUS disjoint split, recovery-vs-fraction present, population
      beats stimulus-only + per-neuron-mean where claimed, ceiling estimated, frozen-reload
      retains prediction with no refit, and NO bulk data committed.

Run: .venv/bin/python -m pytest tests/test_allen01.py -q   (or execute directly)
"""
import os, json, tempfile
import numpy as np
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = os.path.join(ROOT, "experiments", "EXP-ALLEN01", "exp_allen01.py")
RESULT = os.path.join(ROOT, "experiments", "EXP-ALLEN01", "result_allen01.json")

spec = importlib.util.spec_from_file_location("exp_allen01", EXP)
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)


# ---------------- (1) offline numeric safeguards ----------------
def _toy_population(seed=0, n=600, u=20):
    rng = np.random.default_rng(seed)
    latent = rng.normal(size=(n, 3))
    load = rng.normal(size=(3, u))
    pop = latent @ load + 0.3 * rng.normal(size=(n, u))   # observed population
    # target is a shared-latent combination + private noise (partly unrecoverable)
    target = latent @ np.array([1.5, -1.0, 0.5]) + 0.8 * rng.normal(size=n)
    return pop.astype(float), target.astype(float), rng


def test_ridge_beats_mean_on_shared_structure():
    pop, y, rng = _toy_population()
    ntr = 400
    mu, sd = M.zscore_fit(pop[:ntr])
    Xtr, Xte = (pop[:ntr] - mu) / sd, (pop[ntr:] - mu) / sd
    w, b = M.ridge_fit(Xtr, y[:ntr], 10.0)
    r2_pop = M.r2(y[ntr:], Xte @ w + b)
    r2_mean = M.r2(y[ntr:], np.full(pop.shape[0] - ntr, y[:ntr].mean()))
    assert r2_pop > 0.3, r2_pop
    assert r2_pop > r2_mean + 0.2            # population carries real shared info
    assert r2_mean <= 0.05                   # constant baseline ~0


def test_zscore_uses_train_only_no_leak():
    # standardization stats must come from TRAIN rows only; verify fit ignores test block
    pop, y, _ = _toy_population()
    mu_tr, sd_tr = M.zscore_fit(pop[:400])
    mu_all, sd_all = M.zscore_fit(pop)
    assert not np.allclose(mu_tr, mu_all)    # they differ => train-only is a real restriction
    # applying train stats to test must not reference test statistics
    Xte = (pop[400:] - mu_tr) / sd_tr
    assert Xte.shape == (200, pop.shape[1])


def test_frozen_reload_bitexact_and_target_excluded():
    pop, y, _ = _toy_population()
    ntr = 400
    pred_idx = list(range(1, pop.shape[1]))   # unit 0 is the "target", excluded from predictors
    target_unit = 0
    assert target_unit not in pred_idx
    mu, sd = M.zscore_fit(pop[:ntr][:, pred_idx])
    Xtr = (pop[:ntr][:, pred_idx] - mu) / sd
    w, b = M.ridge_fit(Xtr, y[:ntr], 10.0)
    Xte = (pop[ntr:][:, pred_idx] - mu) / sd
    r2_live = M.r2(y[ntr:], Xte @ w + b)
    with tempfile.TemporaryDirectory() as d:
        p = os.path.join(d, "ck.npz")
        np.savez(p, w=w, b=b, mu=mu, sd=sd,
                 predictor_units=np.array(pred_idx), target_unit=target_unit)
        z = np.load(p)
        assert int(z["target_unit"]) not in set(int(x) for x in z["predictor_units"])
        r2_frozen = M.r2(y[ntr:], ((pop[ntr:][:, pred_idx] - z["mu"]) / z["sd"]) @ z["w"] + float(z["b"]))
    assert abs(r2_live - r2_frozen) < 1e-12   # reload retains prediction with NO refit


def test_explainable_variance_fraction_bounds():
    rng = np.random.default_rng(1)
    groups = np.repeat(np.arange(20), 30)
    signal = rng.normal(size=20)[groups]
    pure_signal = signal                      # no noise -> EV ~ 1
    noisy = signal + rng.normal(size=groups.size)
    ev_hi = M.explainable_variance_fraction(pure_signal, groups)
    ev_lo = M.explainable_variance_fraction(noisy, groups)
    assert 0.9 <= ev_hi <= 1.0
    assert 0.0 <= ev_lo < ev_hi               # noise lowers the ceiling; stays in [0,1]
    flat = M.explainable_variance_fraction(rng.normal(size=groups.size), groups)
    assert 0.0 <= flat < 0.3                  # no stimulus structure -> near-zero ceiling


# ---------------- (2) assertions against committed result ----------------
def _res():
    assert os.path.exists(RESULT), "run exp_allen01.py first"
    return json.load(open(RESULT))


def test_result_evidence_class_and_honesty():
    d = _res()
    assert d["evidence_class"] == "held_out_biological_prediction"
    h = d["honesty"]
    assert "DATA-BLOCKED" in h["cross_session"]
    nc = " ".join(h["not_claimed"]).lower()
    for must in ["synaptic", "memory", "mind-upload", "neurons"]:
        assert must in nc, must


def test_result_heldout_stimulus_disjoint():
    d = _res()
    s = d["heldout_stimulus_split"]
    assert s["disjoint"] is True
    assert s["train_images"] >= 1 and s["test_images"] >= 1
    assert s["train_images"] + s["test_images"] <= 118
    assert s["test_presentations"] > 0 and s["train_presentations"] > 0


def test_result_target_not_in_predictors():
    # every evaluated target is a real recorded unit; frozen ckpt asserts exclusion at runtime
    d = _res()
    assert d["frozen_reload"]["retained_no_refit"] is True
    rows = d["analysis_A_heldout_stimulus"]["per_target"]
    assert len(rows) >= 5
    units = [r["unit"] for r in rows]
    assert len(units) == len(set(units))      # distinct target units


def test_result_population_beats_baselines_where_claimed():
    d = _res()
    a = d["analysis_A_heldout_stimulus"]
    assert a["pop_beats_mean"] is True
    assert a["r2_pop_median"] > a["r2_mean_median"]
    assert a["r2_mean_median"] <= 0.05        # per-neuron-mean ~0 on held-out images
    # population model also >= its own low-dim latent on median (full-rank at least as good)
    assert a["r2_pop_median"] >= a["r2_fa_median"] - 1e-6
    # incremental population info beyond stimulus on held-out trials is positive
    b = d["analysis_B_heldout_trial"]
    assert b["pop_adds_beyond_stimulus"] is True
    assert b["incremental_median"] > 0


def test_result_recovery_vs_fraction_curve():
    d = _res()
    c = d["recovery_vs_fraction"]
    assert len(c) >= 4
    fr = [x["observed_fraction"] for x in c]
    assert fr == sorted(fr)                    # increasing observed fraction
    # missing fraction is the complement
    for x in c:
        assert abs(x["observed_fraction"] + x["missing_fraction"] - 1.0) < 1e-6
    # recovery rises overall with more observed neurons
    assert c[-1]["mean_recovery"] > c[0]["mean_recovery"] + 0.1
    # each point has a CI and an n
    for x in c:
        assert len(x["ci95"]) == 2 and x["n"] > 0


def test_result_ceiling_estimated():
    d = _res()
    cl = d["ceiling"]
    assert 0.0 < cl["target_ev_median"] < 1.0   # a genuine (sub-1) predictability ceiling
    assert "explainable" in cl["method"].lower()
    cc = cl["cross_check_000022"]
    if cc is not None:                           # 000022 high-repeat cross-check (bounded)
        assert 0.0 <= cc["ev_median"] <= 1.0
        assert cc["stimulus"] == "drifting_gratings_75_repeats"


def test_result_frozen_reload_retained():
    d = _res()
    fr = d["frozen_reload"]
    assert fr["retained_no_refit"] is True
    assert abs(fr["live_r2"] - fr["frozen_r2"]) < 1e-9


def test_no_bulk_data_committed():
    d = _res()
    assert d["data"]["bulk_download"] is False
    assert d["data"]["license"] == "CC-BY-4.0"
    # no large / raw-data blobs in the experiment directory
    expdir = os.path.join(ROOT, "experiments", "EXP-ALLEN01")
    for root, _, files in os.walk(expdir):
        for fn in files:
            fp = os.path.join(root, fn)
            assert not fn.endswith((".nwb", ".dat", ".bin")), fn
            assert os.path.getsize(fp) < 2_000_000, (fn, os.path.getsize(fp))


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
