"""Real assertions for EXP-CHKPT-REAL (OBRI checkpoint framework on a REAL-DATA model).

Two layers (both OFFLINE — no network, bounded):
  (1) numeric tests of the new identifiability metrics (subspace overlap, axis-match stability,
      effective rank, pairwise-correlation) on controlled synthetic bases — they prove the metrics
      actually detect "identifiable up to a transformation" (rotation / collinearity);
  (2) assertions against the committed result_chkpt_real.json: serialize/reload bit-exact + matches
      the committed ALLEN01 frozen reload, identifiability stability metrics present + internally
      consistent (function + subspace identifiable; individual weights/axes only up to a
      transformation), the REQUIRED-CALIBRATION curve, the incomplete-observation degradation
      (monotone + cross-checked vs ALLEN01), the model-params-!=-synaptic honesty, and NO bulk data.

Run: .venv/bin/python -m pytest tests/test_chkpt_real.py -q   (or execute directly)
"""
import os, json
import numpy as np
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = os.path.join(ROOT, "experiments", "EXP-CHKPT-REAL", "exp_chkpt_real.py")
RESULT = os.path.join(ROOT, "experiments", "EXP-CHKPT-REAL", "result_chkpt_real.json")

spec = importlib.util.spec_from_file_location("exp_chkpt_real", EXP)
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)   # imports the FROZEN ALLEN01 helpers internally; no network at import


# ---------------- (1) offline numeric safeguards for the identifiability metrics ----------------
def _orthobasis(seed, d, k):
    rng = np.random.default_rng(seed)
    A = rng.normal(size=(d, k))
    Q, _ = np.linalg.qr(A)
    return Q[:, :k].T            # [k x d] orthonormal rows


def test_subspace_overlap_identical_and_orthogonal():
    V = _orthobasis(0, 20, 5)
    assert abs(E.subspace_overlap(V, V) - 1.0) < 1e-9          # identical span -> 1
    # a disjoint span from the complementary directions -> ~0 overlap
    Vfull = _orthobasis(0, 20, 20)
    V1, V2 = Vfull[:5], Vfull[10:15]
    assert E.subspace_overlap(V1, V2) < 1e-6


def test_rotation_detected_subspace_stable_axes_not():
    # rotate a basis WITHIN its own span: the SUBSPACE is unchanged (overlap ~1) but the individual
    # AXES move, so axis_match_stability drops below the subspace overlap -> "up to rotation".
    V = _orthobasis(1, 30, 6)
    rng = np.random.default_rng(2)
    R, _ = np.linalg.qr(rng.normal(size=(6, 6)))               # random rotation in the 6-dim span
    Vrot = R @ V
    ov = E.subspace_overlap(V, Vrot)
    ax = E.axis_match_stability(V, Vrot)
    assert ov > 0.999                                           # span preserved
    assert ax < ov - 0.05                                       # individual axes NOT preserved


def test_effective_rank_collinearity():
    rng = np.random.default_rng(3)
    Xiid = rng.normal(size=(500, 10))                           # ~full rank
    eff_full, cond_full = E.effective_rank(Xiid)
    assert eff_full > 8.0
    base = rng.normal(size=(500, 1))
    Xcol = base @ rng.normal(size=(1, 10)) + 0.01 * rng.normal(size=(500, 10))  # near rank-1
    eff_col, cond_col = E.effective_rank(Xcol)
    assert eff_col < 3.0                                        # collinearity collapses effective rank
    assert cond_col > cond_full


def test_mean_pairwise_corr_bounds():
    base = np.linspace(0, 1, 50)
    stable = np.array([base + 1e-6 * np.random.default_rng(i).normal(size=50) for i in range(5)])
    assert E.mean_pairwise_corr(stable) > 0.99                 # near-identical rows -> ~1
    rnd = np.random.default_rng(0).normal(size=(5, 50))
    assert abs(E.mean_pairwise_corr(rnd)) < 0.5                # unrelated rows -> ~0


# ---------------- (2) assertions against the committed result ----------------
def _res():
    assert os.path.exists(RESULT), "run exp_chkpt_real.py first"
    return json.load(open(RESULT))


def test_result_evidence_and_honesty_model_params_not_synaptic():
    d = _res()
    h = d["honesty"]
    assert "NOT biological synaptic" in h["model_params_are_not_synaptic"]
    assert "No synaptic-weight inference" in h["model_params_are_not_synaptic"]
    assert "NOT a reconstructed biological brain" in h["model_params_are_not_synaptic"]
    assert h["latent_dims_are_not_neurons"] is True
    assert h["decoder_is_not_individual_state"] is True
    assert "DATA-BLOCKED" in h["cross_session"]
    assert "mind-upload" in h["evidence_ceiling"]
    assert d["built_on"]["bulk_download"] is False
    assert d["built_on"]["serialized_blob_committed"] is False


def test_result_serialize_reload_bitexact_matches_allen01():
    d = _res()
    s = d["serialize_reload"]
    assert s["reload_bitexact"] is True
    assert abs(s["live_r2"] - s["frozen_r2"]) < 1e-12            # no-refit reload is exact
    assert s["matches_committed_allen01"] is True
    assert abs(s["live_r2"] - s["committed_allen01_r2"]) < 1e-6  # reconfirms the ALLEN01 checkpoint
    assert s["serialized_blob_committed"] is False


def test_result_identifiability_present_and_consistent():
    d = _res()
    idn = d["identifiability"]
    for key in ("ridge_weight_stability_median", "prediction_stability_median",
                "pca_subspace_overlap_median", "pca_axis_match_stability_median",
                "predictor_effective_rank_median"):
        assert key in idn and np.isfinite(idn[key])
    # the DECODE FUNCTION and the PCA SUBSPACE are identifiable (stable across refits)
    assert idn["prediction_stability_median"] > 0.90
    assert idn["pca_subspace_overlap_median"] > 0.80
    # the individual parameters are identifiable only up to a transformation:
    #  - individual weights LESS identifiable than the prediction function (collinearity trade-off)
    assert idn["ridge_weight_stability_median"] < idn["prediction_stability_median"]
    #  - individual latent AXES less identifiable than the subspace (rotation ambiguity)
    assert idn["pca_axis_match_stability_median"] < idn["pca_subspace_overlap_median"]
    #  - collinearity is real: effective predictor rank is strictly below the predictor count
    assert idn["predictor_effective_rank_median"] < idn["n_predictors_median"]
    v = idn["verdicts"]
    assert v["predictions_identifiable"] is True
    assert v["latent_subspace_identifiable"] is True
    assert v["weights_less_identifiable_than_predictions"] is True
    assert v["latent_axes_identifiable_only_up_to_rotation"] is True
    # verdict booleans must be consistent with the underlying medians
    assert v["weights_less_identifiable_than_predictions"] == (
        idn["ridge_weight_stability_median"] < idn["prediction_stability_median"] - 0.02)
    assert len(idn["per_target"]) >= 5


def test_result_required_calibration_curve():
    d = _res()
    rc = d["required_calibration"]
    c = rc["curve"]
    assert len(c) >= 4
    ns = [x["n_calibration_presentations"] for x in c]
    assert ns == sorted(ns)                                     # increasing calibration data
    # fidelity rises with calibration data: small-n << full; full point is the reference (==1.0)
    assert c[0]["fraction_of_full_fidelity"] < 0.5
    assert abs(c[-1]["fraction_of_full_fidelity"] - 1.0) < 1e-9
    assert c[-1]["median_test_r2"] > c[0]["median_test_r2"] + 0.1
    # a concrete REQUIRED-CALIBRATION amount is reported and is within the measured range
    n90 = rc["n_presentations_for_90pct_full_fidelity"]
    assert 0 < n90 <= rc["n_train_total"]


def test_result_incomplete_observation_degradation():
    d = _res()
    io = d["incomplete_observation_degradation"]
    c = io["curve"]
    assert len(c) >= 3
    fr = [x["observed_fraction"] for x in c]
    assert fr == sorted(fr)
    for x in c:
        assert abs(x["observed_fraction"] + x["missing_fraction"] - 1.0) < 1e-6
    assert io["monotone_degradation"] is True
    # more missing population -> lower fidelity
    assert c[-1]["mean_recovery"] > c[0]["mean_recovery"] + 0.1
    # cross-check against the committed ALLEN01 recovery-vs-fraction full-population point
    cc = io["crosscheck_vs_committed_allen01"]
    assert cc["abs_diff"] < 0.05


def test_result_schema_mapping_honest_gaps():
    d = _res()
    sm = d["schema_mapping"]
    isc = sm["individual_specific_checkpoint"]
    # the synaptic-parameter field must demand a biological measurement a decoder cannot give
    fsp = isc["functional_synaptic_parameters"]
    assert "RELEASE" in fsp["required_biological_measurement"]
    assert "data_blocked" in fsp["required_biological_measurement"]
    assert "NOT release" in fsp["status"] or "NOT" in fsp["status"]
    # the latent field must say the subspace is identifiable but the axes only up to rotation
    lat = isc["latent_state"]
    assert "ROTATION" in lat["status"].upper()
    assert "NOT neurons" in lat["status"]
    # what stays unidentifiable/data-blocked must include biological synaptic weight + cross-session
    blocked = " ".join(sm["what_stays_UNIDENTIFIABLE_or_DATA_BLOCKED"]).lower()
    assert "synaptic weight" in blocked and "release" in blocked
    assert "cross-session" in blocked
    # preserved negatives are recorded
    assert len(d["preserved_negatives"]) >= 4


def test_no_bulk_data_committed():
    d = _res()
    assert d["built_on"]["bulk_download"] is False
    assert d["built_on"]["serialized_blob_committed"] is False
    expdir = os.path.join(ROOT, "experiments", "EXP-CHKPT-REAL")
    for root, _, files in os.walk(expdir):
        for fn in files:
            fp = os.path.join(root, fn)
            assert not fn.endswith((".nwb", ".dat", ".bin", ".npz", ".npy")), fn
            assert os.path.getsize(fp) < 2_000_000, (fn, os.path.getsize(fp))


if __name__ == "__main__":
    import traceback
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_") and callable(v)]
    passed = 0
    for fn in fns:
        try:
            fn(); print("PASS", fn.__name__); passed += 1
        except Exception:
            print("FAIL", fn.__name__); traceback.print_exc()
    print(f"\n{passed}/{len(fns)} passed")
    raise SystemExit(0 if passed == len(fns) else 1)
