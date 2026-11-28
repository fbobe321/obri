#!/usr/bin/env python3
"""
EXP-FLYIND30 -- SYNTHETIC-fixture proof that the R2 held-out pipeline is
leakage-safe and batch-robust BEFORE it ever touches the real behavioural labels.

Run (CPU, <=2 threads):
  OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 \
    .venv/bin/python -m pytest -q \
    experiments/EXP-FLYIND30/tests/test_r2_pipeline_synthetic.py

Fixtures (all must pass):
  (a) BATCH-ONLY   -> no individual effect under LODO  (THE confound/leakage test)
  (b) TRUE-INDIV   -> matched R2>0 and matched>mismatched under LODO
  (c) NULL         -> no false positive
  (d) LEAKAGE-TRAP -> train-fold-only recompute does NOT leak a self-planted signal
  (e) VERIF GATE   -> per-fold preproc == loader fly-average on ALL flies; differs
                      when a fly is held out (uses REAL FEATURES ONLY, never labels)

NONE of these call run_evaluation on the real behavioural labels. The real primary
held-out evaluation is director-only, post-freeze (pre-registration gate).
"""
import os, sys
import numpy as np
import pytest

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")

HERE = os.path.dirname(os.path.abspath(__file__))
EXP = os.path.dirname(HERE)
sys.path.insert(0, EXP)

import r2_pipeline as rp  # noqa: E402

BOOT = 10000  # pre-registered >=10k; fixed seed makes it deterministic


# ---------------------------------------------------------------------------
# synthetic recording-level generators (a fly = several recordings, one label)
# ---------------------------------------------------------------------------
def _emit(seed, kind, D=14, K=5, R=3, P=12,
          ind_scale=1.0, rec_noise=0.6, beta=3.0, batch_w=0.4, lab_noise=0.3):
    """Build per-RECORDING arrays. 'kind' selects the signal structure."""
    rng = np.random.default_rng(seed)
    w_ind = rng.normal(size=P); w_ind /= np.linalg.norm(w_ind)  # true indiv axis
    feats, labels, dates, flies = [], [], [], []
    for d in range(D):
        date_pat = rng.normal(size=P)          # random neural batch per date
        date_lab = rng.normal()                # random behaviour batch per date
        for k in range(K):
            fid = f"d{d:02d}_f{k:02d}"
            fly_ind = rng.normal(size=P) * ind_scale          # indiv neural dev
            fly_mean = date_pat + fly_ind
            ind_proj = float(fly_mean @ w_ind)                # indiv component
            if kind == "batch_only":
                lab = date_lab + rng.normal() * lab_noise     # NO indiv in label
            elif kind == "true_individual":
                lab = batch_w * date_lab + beta * ind_proj + rng.normal() * lab_noise
            elif kind == "null":
                lab = rng.normal()                            # label ~ nothing
            else:
                raise ValueError(kind)
            for r in range(R):
                feats.append(fly_mean + rng.normal(size=P) * rec_noise)
                labels.append(lab); dates.append(f"date{d:02d}"); flies.append(fid)
    return (np.array(feats), np.array(labels),
            np.array(dates, dtype=object), np.array(flies, dtype=object))


def _cfg(**kw):
    c = rp.default_config(n_boot=BOOT, seed=0)
    c.update(kw)
    return c


# ---------------------------------------------------------------------------
# (a) BATCH-ONLY: the leakage/confound test that must catch what broke v1
# ---------------------------------------------------------------------------
def test_a_batch_only_reports_no_individual_effect():
    feats, labels, dates, flies = _emit(1, "batch_only")
    res = rp.run_evaluation(feats, labels, dates, flies, _cfg(fold="lodo"))

    lo, hi = res["bootstrap"]["matched_r2_ci"]
    # (i) NO meaningful individual effect under LODO: either the CI includes 0 or
    #     the point estimate is below the pre-registered 0.03 bar.
    assert (lo <= 0.0) or (res["R2"]["matched"] < res["config"]["min_effect"]), \
        (res["R2"]["matched"], (lo, hi))
    # (ii) matched ~ within-date-mismatched: the paired delta CI must include 0.
    dlo, dhi = res["bootstrap"]["matched_minus_mismatched_ci"]
    assert dlo <= 0.0 <= dhi, (dlo, dhi)
    assert abs(res["R2"]["matched"] - res["R2"]["within_date_mismatched"]) < 0.1

    # sanity: the SECONDARY LOFO bound is batch-inflated (date-mean predicts), i.e.
    # the confound is really present -- LODO is what removes it.
    lofo = rp.run_evaluation(feats, labels, dates, flies,
                             _cfg(fold="lofo", n_boot=1))
    assert lofo["R2"]["date_mean"] > res["R2"]["date_mean"]


# ---------------------------------------------------------------------------
# (b) TRUE-INDIVIDUAL: a real within-date individual signal is recovered
# ---------------------------------------------------------------------------
def test_b_true_individual_signal_detected():
    feats, labels, dates, flies = _emit(2, "true_individual")
    res = rp.run_evaluation(feats, labels, dates, flies, _cfg(fold="lodo"))

    lo, hi = res["bootstrap"]["matched_r2_ci"]
    assert res["R2"]["matched"] > res["config"]["min_effect"], res["R2"]
    assert lo > 0.0, (lo, hi)                       # matched R2 CI excludes 0
    # matched beats within-date mismatched (individual specificity, B1)
    assert res["R2"]["matched"] > res["R2"]["within_date_mismatched"]
    dlo, dhi = res["bootstrap"]["matched_minus_mismatched_ci"]
    assert dlo > 0.0, (dlo, dhi)                    # paired delta CI excludes 0
    # and beats the required baselines (population-mean / date-mean / quality)
    for base in ("population_mean", "date_mean", "signal_quality"):
        assert res["R2"]["matched"] > res["R2"][base], (base, res["R2"])


# ---------------------------------------------------------------------------
# (c) NULL: random labels -> no false positive
# ---------------------------------------------------------------------------
def test_c_null_no_false_positive():
    feats, labels, dates, flies = _emit(3, "null")
    res = rp.run_evaluation(feats, labels, dates, flies, _cfg(fold="lodo"))
    lo, hi = res["bootstrap"]["matched_r2_ci"]
    assert (lo <= 0.0) or (res["R2"]["matched"] < res["config"]["min_effect"]), \
        (res["R2"]["matched"], (lo, hi))
    dlo, dhi = res["bootstrap"]["matched_minus_mismatched_ci"]
    assert dlo <= 0.0 <= dhi, (dlo, dhi)


# ---------------------------------------------------------------------------
# (f) NEAR-THRESHOLD BOUNDARY (m4): a weak true individual effect tuned so matched
#     R2 lands near the pre-registered 0.03 bar, with ~14 dates (the regime the
#     real PN decision sits in). Confirms the CI / min_effect machinery behaves at
#     the boundary: the point estimate can clear 0.03 while the date-cluster
#     bootstrap CI still includes 0, so contrast (i) correctly does NOT fire on a
#     marginal, under-powered effect (point>bar is necessary but not sufficient).
# ---------------------------------------------------------------------------
def test_f_near_threshold_boundary_behaves():
    # weak effect (beta=0.3) + high label noise -> matched R2 ~0.03-0.06.
    feats, labels, dates, flies = _emit(7, "true_individual",
                                        beta=0.3, lab_noise=1.0)
    res = rp.run_evaluation(feats, labels, dates, flies, _cfg(fold="lodo"))
    m = res["R2"]["matched"]
    lo, hi = res["bootstrap"]["matched_r2_ci"]
    # (1) the fixture really sits near the 0.03 decision bar.
    assert 0.02 <= m <= 0.08, m
    # (2) the CI machinery is well-formed: finite and brackets the point estimate.
    assert np.isfinite(lo) and np.isfinite(hi) and lo < m < hi, (lo, m, hi)
    # (3) marginal + under-powered: point can exceed 0.03 yet the CI includes 0, so
    #     the GO contrast (i) (CI excludes 0 AND point>=0.03) correctly does NOT
    #     fire. This is the boundary behaviour the real PN arm must respect.
    go_contrast_i = (lo > 0.0) and (m >= res["config"]["min_effect"])
    assert not go_contrast_i, (lo, m)
    assert lo <= 0.0, lo  # CI includes 0 at this power


# ---------------------------------------------------------------------------
# (d) LEAKAGE-TRAP: a signal planted ONLY in each fly's own imputation. The
#     correct train-fold recompute must NOT leak it (matched R2 unaffected); a
#     deliberately self-referential recompute DOES recover it (trap has teeth).
# ---------------------------------------------------------------------------
def test_d_leakage_trap_train_fold_does_not_leak():
    # base = NULL labels; feature 0 is ALWAYS missing so the imputation channel is
    # the only way to populate it.
    feats, labels, dates, flies = _emit(4, "null")
    feats = feats.copy()
    feats[:, 0] = np.nan
    # plant: each fly's OWN label, available only to a self-referential imputation.
    self_oracle = {f: labels[flies == f][0] for f in set(flies.tolist())}

    # fracin=-1 keeps the always-missing planted feature (so the imputation channel
    # is actually exercised rather than dropped by coverage filtering).
    correct = rp.run_evaluation(
        feats, labels, dates, flies,
        _cfg(fold="lodo", fracin=-1.0, impute="train_column_mean",
             nested_cv=False, alphas=(1e-3,)), self_oracle=self_oracle)
    leaky = rp.run_evaluation(
        feats, labels, dates, flies,
        _cfg(fold="lodo", fracin=-1.0, impute="self_oracle",
             nested_cv=False, alphas=(1e-3,)), self_oracle=self_oracle)

    # correct path: the planted self-signal does not leak -> still ~null.
    clo, chi = correct["bootstrap"]["matched_r2_ci"]
    assert (clo <= 0.0) or (correct["R2"]["matched"] < 0.03), correct["R2"]
    # leaky path recovers the planted label -> large R2 (proves the trap fires).
    assert leaky["R2"]["matched"] > 0.5, leaky["R2"]
    assert leaky["R2"]["matched"] - correct["R2"]["matched"] > 0.4


# ---------------------------------------------------------------------------
# core leakage-safety unit property: the TRAIN fit cannot see the held-out fly
# ---------------------------------------------------------------------------
def test_train_fit_independent_of_heldout_fly():
    feats, labels, dates, flies = _emit(5, "true_individual")
    cfg = _cfg(fold="lodo")
    # pick a fold: hold out the first date
    d0 = dates[0]
    train_idx = np.where(dates != d0)[0]
    test_idx = np.where(dates == d0)[0]

    pp1 = rp.FoldPreprocessor(cfg).fit(feats[train_idx], flies[train_idx])
    feats2 = feats.copy()
    feats2[test_idx] += 1e6                       # corrupt the held-out fly wildly
    pp2 = rp.FoldPreprocessor(cfg).fit(feats2[train_idx], flies[train_idx])

    assert np.allclose(pp1.impute_mean_, pp2.impute_mean_)
    assert np.allclose(pp1.mu_, pp2.mu_) and np.allclose(pp1.sd_, pp2.sd_)
    assert np.array_equal(pp1.keep_, pp2.keep_)
    assert np.allclose(pp1.fitted_train_agg_, pp2.fitted_train_agg_)


# ---------------------------------------------------------------------------
# (e) VERIFICATION GATE -- REAL FEATURES ONLY (no labels, no neural->behaviour)
# ---------------------------------------------------------------------------
def _loader():
    import data_loader as dl
    return dl


def _unblanked_flyaverage(dl, arm):
    """Direct reference built from the ACTUAL eval source (blank=False): per-fly
    nanmean of the raw 65-vectors + cross-fly per-feature mean imputation.
    Returns (ref[65 x n_fly], fly_recs, flyidx). Independent of FoldPreprocessor."""
    import warnings
    from collections import OrderedDict
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        d = dl.recording_features_65(arm, blank=False)   # the real eval source
    feats = d["features"]; flyidx = d["fly_index"]
    order = list(OrderedDict.fromkeys(flyidx.tolist()))
    fa = np.full((len(order), feats.shape[1]), np.nan)
    fly_recs = {}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for k, fi in enumerate(order):
            fly_recs.setdefault(fi, [])
            fa[k] = np.nanmean(feats[flyidx == fi], axis=0)
        for i, fi in enumerate(flyidx):
            fly_recs[fi].append(i)
        for c in range(fa.shape[1]):                     # cross-fly mean impute
            m = np.isnan(fa[:, c])
            fa[m, c] = np.nanmean(fa[:, c])
    return fa.T, fly_recs, flyidx, feats, order


@pytest.mark.parametrize("arm", ["ORN", "PN"])
def test_e_preproc_reproduces_loader_flyaverage_on_all_flies(arm):
    dl = _loader()
    if not os.path.isdir(dl.PN_HOME):
        pytest.skip("real extracted data not present")
    import warnings
    # M2: the held-out EVAL PATH uses blank=False (NO failed-solenoid blanking;
    # failed-solenoid odor entries are present-but-corrupt, not NaN -- blanking is
    # a global cross-fly heuristic incompatible with the train-fold-only mandate).
    # Validate the ACTUAL eval path: blank=False per-recording 65-vectors.
    ref, fly_recs, flyidx, feats, order = _unblanked_flyaverage(dl, arm)

    cfg = rp.default_config(fracin=-1.0, standardize=False, pca=None)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pp = rp.FoldPreprocessor(cfg).fit(feats, flyidx)

    # (i) FoldPreprocessor on ALL flies reproduces the direct un-blanked reference
    #     (same eval source) -> aggregation + train-mean imputation math is correct.
    maxd = 0.0
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        for col, fi in enumerate(order):
            v = pp.transform_fly(feats[np.array(fly_recs[fi])])
            maxd = max(maxd, float(np.nanmax(np.abs(v - ref[:, col]))))
    assert maxd < 1e-9, f"{arm} max|diff|={maxd:g} (eval path != un-blanked ref)"

    # (i-ext) ORN: blanking is a NO-OP for ORN, so the eval path must ALSO equal the
    #     published-verified loader fly-average -> anchors the eval features to the
    #     published data (an external cross-check the un-blanked ref cannot give).
    if arm == "ORN":
        recs = dl.load_recordings(arm)
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            fa, _, _, _ = dl.fly_average(arm, recs)
        assert np.nanmax(np.abs(ref - fa)) < 1e-9, \
            f"ORN eval path != loader.fly_average (published anchor)"

    fa = ref  # downstream block uses fa.shape[1] = n_fly

    # (ii) differs when a fly is held out -> folds are real. Standardization params
    # depend on train membership, so the held-out fly's transformed vector changes;
    # the train-fold imputation mean also moves. (NOTE: a fly's *imputed* values are
    # correctly invariant to its own inclusion -- nanmean ignores its own NaNs -- so
    # fold-realness is demonstrated through the train-dependent standardization.)
    cfg_std = rp.default_config(fracin=-1.0, standardize=True, pca=None)
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        target = int(np.argmax([  # a fly that contributes to train stats
            np.sum(np.isfinite(np.nanmean(feats[np.array(fly_recs[fi])], axis=0)))
            for fi in range(1, fa.shape[1] + 1)])) + 1
    hold = np.array(fly_recs[target])
    keep = np.array([i for i in range(len(feats)) if i not in set(hold.tolist())])
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        pp_all = rp.FoldPreprocessor(cfg_std).fit(feats, flyidx)
        pp_loo = rp.FoldPreprocessor(cfg_std).fit(feats[keep], flyidx[keep])
        v_all = pp_all.transform_fly(feats[hold])
        v_loo = pp_loo.transform_fly(feats[hold])
    assert np.nanmax(np.abs(v_all - v_loo)) > 1e-8, \
        f"{arm}: held-out fly vector unchanged -> fold not real"
    # train standardization + imputation stats must also move when the fly is removed
    assert not np.allclose(pp_all.mu_, pp_loo.mu_)
    assert not np.allclose(pp.impute_mean_, pp_loo.impute_mean_)


# ---------------------------------------------------------------------------
# guard: this file must never run run_evaluation on real behavioural labels
# ---------------------------------------------------------------------------
def test_z_no_real_label_evaluation_in_this_file():
    with open(os.path.abspath(__file__)) as fh:
        src = fh.read()
    # Every run_evaluation call in this file is fed synthetic `labels` from _emit().
    # The real behavioural-preference array (the loader/npz label field) is never
    # read or passed to the pipeline. Guard: the real label identifier
    # 'behavioral' + '_preference' must not appear anywhere in this test file.
    assert ("behavioral" + "_preference") not in src
