#!/usr/bin/env python3
"""
EXP-FLYIND30 -- R2 leakage-safe held-out analysis pipeline (FUNCTIONS ONLY).

Implements the FROZEN-CANDIDATE design in R2_PREREGISTRATION.md (v2) and the
must-fixes from R2_ADVERSARIAL_REVIEW.md (B1-B4, S1-S6). This module defines the
machinery; it DOES NOT run the real primary held-out evaluation. Per the owner's
pre-registration gate the real matched-model held-out R2 is director-only and
runs ONCE after a 2nd independent review + freeze. `run_evaluation` must never be
called on the real behavioural labels in this task -- it is validated on SYNTHETIC
fixtures only (tests/test_r2_pipeline_synthetic.py).

Design (per pre-reg S1-S4, B1-B3):
  * Inputs are per-RECORDING. A fly is the atomic fold unit; its label is one
    scalar replicated across its recordings. Preprocessing is fit on TRAIN
    recordings only; the held-out fly is re-aggregated from ITS raw recordings and
    pushed through the frozen train transform. The fly_table.csv feat_* columns
    (global cross-fly imputation) are never touched here.
  * PRIMARY split = leave-one-DATE-out (B2). Secondary bound = leave-one-fly-out.
  * Preprocessing (fit on train): fracIn filtering, per-feature train-mean
    imputation, standardization, optional PCA. NO failed-solenoid blanking is
    applied in the held-out path (M2, see R2_PIPELINE_REPORT.md): failed-solenoid
    odor entries are raw per-recording values passed through unchanged; only
    unsegmented-glomerulus NaNs are train-fold-mean imputed. Blanking is a global
    cross-fly heuristic incompatible with the train-fold-only mandate (B3).
  * Model: ridge (numpy closed form; sklearn not required), alpha by nested
    leave-one-DATE-out CV on TRAIN dates only.
  * Controls (S4,B1,S3): population-mean, within-date mismatched, date-mean,
    signal-quality-only.
  * Metric (S1): pooled R2 = 1 - sum((y-yhat)^2)/sum((y-ybar_train(f))^2); Pearson r.
  * Uncertainty (S2): cluster bootstrap resampling imaging-DATES, >=10k, fixed
    seed, with LOO-dedup (predictions are precomputed per held-out fly under folds
    where its whole date was held out, so a date drawn twice never sits in its own
    training fold).

Deterministic: every RNG is seeded. CPU-only, <=2 threads (set by the caller).
"""
from __future__ import annotations
import warnings
from collections import defaultdict, OrderedDict
import numpy as np


def _nanmean(a, axis=None):
    """nanmean that returns NaN (not a warning) for all-NaN slices."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", RuntimeWarning)
        return np.nanmean(a, axis=axis)


# Pre-registered ridge grid (nested-CV search space; S-section / pre-reg sec.3).
DEFAULT_ALPHAS = (1e-3, 1e-2, 1e-1, 1.0, 1e1, 1e2, 1e3)

# Pre-registered nuisance covariates for the signal-quality-only baseline (S3).
QUALITY_COLS = ("n_recordings", "frac_features_missing", "mean_rec_finite_count")


def default_config(**overrides):
    """Return the frozen default pipeline config; override keys as needed."""
    cfg = dict(
        fold="lodo",               # "lodo" (PRIMARY) | "lofo" (secondary bound)
        fracin=0.0,                # keep feature if finite in > fracin of TRAIN recs
        standardize=True,
        pca=None,                  # int n_components, or None
        alphas=DEFAULT_ALPHAS,
        nested_cv=True,            # choose alpha by nested LODO on train dates
        impute="train_column_mean",# "train_column_mean" (correct) | "self_oracle" (LEAK, tests only)
        stats_fit="train",         # "train" (correct) | "all" (LEAK demo, tests only)
        n_boot=10000,
        seed=0,
        min_effect=0.03,           # pre-registered minimum meaningful R2
    )
    cfg.update(overrides)
    return cfg


# ---------------------------------------------------------------------------
# numpy ridge (standardized X; intercept via y-centering, not penalized)
# ---------------------------------------------------------------------------
def ridge_fit(X, y, alpha):
    n, p = X.shape
    b = float(np.mean(y))
    yc = y - b
    A = X.T @ X + alpha * np.eye(p)
    w = np.linalg.solve(A, X.T @ yc)
    return w, b


def ridge_predict(X, w, b):
    return X @ w + b


# ---------------------------------------------------------------------------
# Fold iterators (group by imaging_date / fly_id)
# ---------------------------------------------------------------------------
def _fly_to_date(fly_ids, dates):
    """Map each fly -> its (unique) imaging date."""
    m = {}
    for f, d in zip(fly_ids, dates):
        if f in m and m[f] != d:
            raise ValueError(f"fly {f} spans dates {m[f]} and {d}")
        m[f] = d
    return m


def leave_one_date_out(dates, fly_ids):
    """PRIMARY split. Yield (train_idx, test_idx, held_out_date). A held-out date's
    flies have NO date-mates in training (removes the batch cheat, B2)."""
    dates = np.asarray(dates, dtype=object)
    uniq = list(OrderedDict.fromkeys(dates.tolist()))
    for d in uniq:
        test = np.where(dates == d)[0]
        train = np.where(dates != d)[0]
        if len(train) == 0 or len(test) == 0:
            continue
        yield train, test, d


def leave_one_fly_out(fly_ids):
    """SECONDARY (optimistic, batch-inflated) bound. Yield (train_idx,test_idx,fly)."""
    fly_ids = np.asarray(fly_ids, dtype=object)
    uniq = list(OrderedDict.fromkeys(fly_ids.tolist()))
    for f in uniq:
        test = np.where(fly_ids == f)[0]
        train = np.where(fly_ids != f)[0]
        if len(train) == 0 or len(test) == 0:
            continue
        yield train, test, f


# ---------------------------------------------------------------------------
# Per-fold preprocessing -- FIT ON TRAIN RECORDINGS ONLY (B3)
# ---------------------------------------------------------------------------
def _aggregate_fly(features_rec, fly_index_rec):
    """Fly-level nanmean over a fly's recordings. Returns (agg[n_fly,P], order)."""
    by = defaultdict(list)
    for i, fi in enumerate(fly_index_rec):
        by[fi].append(i)
    order = list(OrderedDict.fromkeys(fly_index_rec.tolist()))
    agg = np.full((len(order), features_rec.shape[1]), np.nan)
    for k, fi in enumerate(order):
        agg[k] = _nanmean(features_rec[by[fi]], axis=0)
    return agg, order


class FoldPreprocessor:
    """Leakage-safe preprocessing fit on TRAIN recordings only, then applied to a
    held-out fly re-aggregated from ITS raw recordings."""

    def __init__(self, config):
        self.cfg = config

    def fit(self, train_features_rec, train_fly_index_rec):
        cfg = self.cfg
        # fracIn filtering on TRAIN RECORDINGS (which 65->kept features)
        finite_frac = np.mean(np.isfinite(train_features_rec), axis=0)
        self.keep_ = finite_frac > cfg["fracin"]
        if not np.any(self.keep_):
            self.keep_ = np.ones(train_features_rec.shape[1], bool)

        agg, _ = _aggregate_fly(train_features_rec, train_fly_index_rec)
        agg = agg[:, self.keep_]

        # per-feature train-mean imputation
        self.impute_mean_ = _nanmean(agg, axis=0)
        self.impute_mean_ = np.where(np.isfinite(self.impute_mean_),
                                     self.impute_mean_, 0.0)
        agg = self._impute(agg)

        # standardization (fit on train flies)
        if cfg["standardize"]:
            self.mu_ = agg.mean(axis=0)
            sd = agg.std(axis=0)
            sd[sd == 0] = 1.0
            self.sd_ = sd
            agg = (agg - self.mu_) / self.sd_
        else:
            self.mu_ = np.zeros(agg.shape[1])
            self.sd_ = np.ones(agg.shape[1])

        # optional PCA (fit on train flies)
        self.pca_ = None
        if cfg["pca"]:
            Xc = agg - agg.mean(axis=0)
            U, S, Vt = np.linalg.svd(Xc, full_matrices=False)
            k = int(min(cfg["pca"], Vt.shape[0]))
            self.pca_mean_ = agg.mean(axis=0)
            self.pca_ = Vt[:k]
        self.fitted_train_agg_ = agg
        return self

    def _impute(self, agg):
        return np.where(np.isfinite(agg), agg, self.impute_mean_[None, :])

    def transform_fly(self, fly_features_rec, self_oracle_value=None):
        """Re-aggregate ONE held-out fly from its raw recordings and push through the
        frozen TRAIN transform."""
        cfg = self.cfg
        agg = np.full((1, fly_features_rec.shape[1]), np.nan)
        agg[0] = _nanmean(fly_features_rec, axis=0)
        agg = agg[:, self.keep_]

        if cfg["impute"] == "self_oracle":
            # LEAK (tests only): fill missing with the held-out fly's OWN planted
            # value -- proves the correct train path does NOT do this.
            fill = (self.impute_mean_ if self_oracle_value is None
                    else np.full(agg.shape[1], float(self_oracle_value)))
            agg = np.where(np.isfinite(agg), agg, fill[None, :])
        else:
            agg = self._impute(agg)

        agg = (agg - self.mu_) / self.sd_
        if self.pca_ is not None:
            agg = (agg - self.pca_mean_) @ self.pca_.T
        return agg[0]


# ---------------------------------------------------------------------------
# alpha selection: nested leave-one-DATE-out CV on TRAIN dates only
# ---------------------------------------------------------------------------
def _choose_alpha(train_features_rec, train_fly_index_rec, train_dates_rec,
                  train_labels_fly, train_order, config):
    if not config["nested_cv"] or len(config["alphas"]) == 1:
        return config["alphas"][0]
    # fly-level label lookup + each fly's recording indices / date
    fly_recs = defaultdict(list)
    fly_date = {}
    for i, fi in enumerate(train_fly_index_rec):
        fly_recs[fi].append(i)
        fly_date[fi] = train_dates_rec[i]
    label_of = {fi: train_labels_fly[k] for k, fi in enumerate(train_order)}
    inner_dates = list(OrderedDict.fromkeys(train_dates_rec.tolist()))
    if len(inner_dates) < 3:
        return 1.0  # too few dates to nest; use middle of the grid

    sse = {a: 0.0 for a in config["alphas"]}
    for d in inner_dates:
        inner_test_rec = np.where(train_dates_rec == d)[0]
        inner_train_rec = np.where(train_dates_rec != d)[0]
        test_flies = [fi for fi in train_order if fly_date[fi] == d]
        train_flies = [fi for fi in train_order if fly_date[fi] != d]
        if not test_flies or not train_flies:
            continue
        pp = FoldPreprocessor(config).fit(
            train_features_rec[inner_train_rec],
            train_fly_index_rec[inner_train_rec])
        Xtr = np.array([pp.transform_fly(train_features_rec[fly_recs[fi]])
                        for fi in train_flies])
        ytr = np.array([label_of[fi] for fi in train_flies])
        Xte = np.array([pp.transform_fly(train_features_rec[fly_recs[fi]])
                        for fi in test_flies])
        yte = np.array([label_of[fi] for fi in test_flies])
        for a in config["alphas"]:
            w, b = ridge_fit(Xtr, ytr, a)
            pred = ridge_predict(Xte, w, b)
            sse[a] += float(np.sum((yte - pred) ** 2))
    return min(sse, key=sse.get)


# ---------------------------------------------------------------------------
# pooled metrics (S1)
# ---------------------------------------------------------------------------
def pooled_r2(y, yhat, ybar_train):
    y, yhat, ybar_train = map(np.asarray, (y, yhat, ybar_train))
    ok = np.isfinite(y) & np.isfinite(yhat) & np.isfinite(ybar_train)
    num = np.sum((y[ok] - yhat[ok]) ** 2)
    den = np.sum((y[ok] - ybar_train[ok]) ** 2)
    return float("nan") if den == 0 else 1.0 - num / den


def pearson_r(y, yhat):
    y, yhat = np.asarray(y), np.asarray(yhat)
    ok = np.isfinite(y) & np.isfinite(yhat)
    if ok.sum() < 2 or np.std(y[ok]) == 0 or np.std(yhat[ok]) == 0:
        return float("nan")
    return float(np.corrcoef(y[ok], yhat[ok])[0, 1])


# ---------------------------------------------------------------------------
# cluster bootstrap resampling imaging-DATES (S2)
# ---------------------------------------------------------------------------
def cluster_bootstrap_r2(per_fly, n_boot, seed):
    """Resample imaging-DATES with replacement; recompute pooled R2 of the matched
    model and the matched-minus-within-date-mismatched paired delta.

    per_fly: dict of equal-length arrays keyed by fly, with 'date','y','yhat',
    'ybar_train','yhat_mismatch'. LOO-dedup is intrinsic: yhat/ybar come from the
    real held-out folds (whole date held out), so a date drawn twice never enters
    its own training fold."""
    rng = np.random.default_rng(seed)
    dates = np.asarray(per_fly["date"], dtype=object)
    uniq = list(OrderedDict.fromkeys(dates.tolist()))
    by_date = {d: np.where(dates == d)[0] for d in uniq}
    y = np.asarray(per_fly["y"]); yhat = np.asarray(per_fly["yhat"])
    ybar = np.asarray(per_fly["ybar_train"])
    ymis = np.asarray(per_fly["yhat_mismatch"])

    r2s = np.empty(n_boot)
    deltas = np.empty(n_boot)
    nd = len(uniq)
    for b in range(n_boot):
        pick = rng.integers(0, nd, size=nd)
        idx = np.concatenate([by_date[uniq[p]] for p in pick])
        r2s[b] = pooled_r2(y[idx], yhat[idx], ybar[idx])
        mok = np.isfinite(ymis[idx])
        if mok.sum() >= 1:
            se_m = (y[idx][mok] - yhat[idx][mok]) ** 2
            se_x = (y[idx][mok] - ymis[idx][mok]) ** 2
            den = np.sum((y[idx][mok] - ybar[idx][mok]) ** 2)
            deltas[b] = (np.sum(se_x) - np.sum(se_m)) / den if den > 0 else np.nan
        else:
            deltas[b] = np.nan
    def ci(a):
        a = a[np.isfinite(a)]
        if a.size == 0:
            return (float("nan"), float("nan"))
        return (float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5)))
    return dict(matched_r2_ci=ci(r2s), matched_minus_mismatched_ci=ci(deltas),
                n_boot=n_boot, seed=seed)


# ---------------------------------------------------------------------------
# signal-quality nuisance covariates (S3)
# ---------------------------------------------------------------------------
def _quality_covariates(features_rec, fly_index_rec, order):
    """Per-fly nuisance covariates: n_recordings, frac_features_missing (in the
    raw fly aggregate), mean per-recording finite-feature count."""
    by = defaultdict(list)
    for i, fi in enumerate(fly_index_rec):
        by[fi].append(i)
    Q = np.zeros((len(order), 3))
    for k, fi in enumerate(order):
        recs = features_rec[by[fi]]
        agg = _nanmean(recs, axis=0)
        Q[k, 0] = len(by[fi])
        Q[k, 1] = np.mean(~np.isfinite(agg))
        Q[k, 2] = np.mean(np.sum(np.isfinite(recs), axis=1))
    return Q


# ---------------------------------------------------------------------------
# main evaluation (returns the full result dict). DO NOT call on real labels.
# ---------------------------------------------------------------------------
def run_evaluation(features, labels, dates, fly_ids, config=None,
                   self_oracle=None):
    """Held-out evaluation over PRIMARY leave-one-DATE-out (or secondary LOFO).

    features : (n_rec, P) per-RECORDING raw vectors (NaN allowed; leakage-safe src)
    labels   : (n_rec,)   per-fly scalar replicated across its recordings
    dates    : (n_rec,)   imaging_date group key
    fly_ids  : (n_rec,)   atomic fold unit
    config   : see default_config(); self_oracle : optional per-fly leak planter
               (fly_id -> value) used ONLY by the leakage-trap fixture.

    Returns the full result dict: per-fly predictions for the matched model and all
    controls, pooled R2 + Pearson r, and date-cluster bootstrap CIs. **Never call
    this on the real behavioural labels in the pipeline-build task.**
    """
    cfg = default_config() if config is None else config
    features = np.asarray(features, dtype=float)
    labels = np.asarray(labels, dtype=float)
    dates = np.asarray(dates, dtype=object)
    fly_ids = np.asarray(fly_ids, dtype=object)

    fly_recs = defaultdict(list)
    for i, f in enumerate(fly_ids):
        fly_recs[f].append(i)
    fly_recs = {f: np.asarray(ix) for f, ix in fly_recs.items()}
    fly_label = {f: labels[ix[0]] for f, ix in fly_recs.items()}
    fly_date = {f: dates[ix[0]] for f, ix in fly_recs.items()}

    folds = (leave_one_date_out(dates, fly_ids) if cfg["fold"] == "lodo"
             else leave_one_fly_out(fly_ids))

    rec = defaultdict(list)  # accumulators keyed by name -> per held-out fly

    for train_idx, test_idx, _held in folds:
        tr_feat = features[train_idx]
        tr_flyidx = fly_ids[train_idx]
        tr_dates = dates[train_idx]
        train_order = list(OrderedDict.fromkeys(tr_flyidx.tolist()))
        y_train = np.array([fly_label[f] for f in train_order])
        ybar_train = float(np.mean(y_train))

        # preprocessing (optionally LEAK: fit stats on all = train+test)
        fit_idx = (np.concatenate([train_idx, test_idx])
                   if cfg["stats_fit"] == "all" else train_idx)
        pp = FoldPreprocessor(cfg).fit(features[fit_idx], fly_ids[fit_idx])

        # NOTE: in the correct path self_oracle is None (train-column imputation).
        # In the leakage-trap fixture (impute='self_oracle') the self-referential
        # fill is applied uniformly to every sample incl. train flies -- which is
        # exactly what makes the leak learnable, and what the correct path refuses.
        Xtr = np.array([pp.transform_fly(
            features[fly_recs[f]],
            self_oracle_value=None if self_oracle is None else self_oracle.get(f))
            for f in train_order])
        alpha = _choose_alpha(tr_feat, tr_flyidx, tr_dates, y_train,
                              train_order, cfg)
        w, b = ridge_fit(Xtr, y_train, alpha)

        # signal-quality-only baseline (ridge on nuisance covariates)
        Qtr = _quality_covariates(tr_feat, tr_flyidx, train_order)
        qmu, qsd = Qtr.mean(0), Qtr.std(0); qsd[qsd == 0] = 1.0
        Qtr_z = (Qtr - qmu) / qsd
        wq, bq = ridge_fit(Qtr_z, y_train, 1.0)

        # date-mean baseline: leave-it-out mean of TRAIN flies sharing the date
        test_flies = list(OrderedDict.fromkeys(fly_ids[test_idx].tolist()))
        for f in test_flies:
            Xf = pp.transform_fly(
                features[fly_recs[f]],
                self_oracle_value=None if self_oracle is None
                else self_oracle.get(f))
            yhat = float(ridge_predict(Xf[None, :], w, b)[0])

            # within-date mismatched (B1): same held-out-date OTHER flies' features
            same_date = [g for g in test_flies if g != f
                         and fly_date[g] == fly_date[f]]
            if same_date:
                preds = [float(ridge_predict(
                    pp.transform_fly(features[fly_recs[g]])[None, :], w, b)[0])
                    for g in same_date]
                yhat_mis = float(np.mean(preds))
            else:
                yhat_mis = np.nan

            # date-mean baseline
            dmates = [fly_label[g] for g in train_order
                      if fly_date[g] == fly_date[f]]
            yhat_date = float(np.mean(dmates)) if dmates else ybar_train

            Qf = (_quality_covariates(features[fly_recs[f]],
                                      fly_ids[fly_recs[f]], [f]) - qmu) / qsd
            yhat_q = float(ridge_predict(Qf, wq, bq)[0])

            rec["fly"].append(f)
            rec["date"].append(fly_date[f])
            rec["y"].append(fly_label[f])
            rec["yhat"].append(yhat)
            rec["ybar_train"].append(ybar_train)
            rec["yhat_mismatch"].append(yhat_mis)
            rec["yhat_popmean"].append(ybar_train)
            rec["yhat_datemean"].append(yhat_date)
            rec["yhat_quality"].append(yhat_q)
            rec["alpha"].append(alpha)

    per_fly = {k: np.array(v, dtype=object if k in ("fly", "date") else float)
               for k, v in rec.items()}

    y = per_fly["y"]; ybar = per_fly["ybar_train"]
    R2 = dict(
        matched=pooled_r2(y, per_fly["yhat"], ybar),
        population_mean=pooled_r2(y, per_fly["yhat_popmean"], ybar),
        within_date_mismatched=pooled_r2(y, per_fly["yhat_mismatch"], ybar),
        date_mean=pooled_r2(y, per_fly["yhat_datemean"], ybar),
        signal_quality=pooled_r2(y, per_fly["yhat_quality"], ybar),
    )

    # m1: report matched R2 ALSO on the partnered subset (flies with a same-held-
    # out-date partner), so the headline matched-vs-within-date-mismatched point
    # estimates are like-for-like (the mismatched metric is only defined on that
    # subset). The paired-bootstrap DECISION in cluster_bootstrap_r2 already uses
    # matched pairs; this only de-confounds the two reported POINT estimates + Ns.
    ymis = per_fly["yhat_mismatch"]
    partnered = np.isfinite(y) & np.isfinite(ymis) & np.isfinite(ybar)
    R2["matched_partnered"] = pooled_r2(
        y[partnered], per_fly["yhat"][partnered], ybar[partnered])
    n_per_metric = dict(
        matched=int((np.isfinite(y) & np.isfinite(per_fly["yhat"])
                     & np.isfinite(ybar)).sum()),
        matched_partnered=int(partnered.sum()),
        within_date_mismatched=int(partnered.sum()),
        population_mean=int((np.isfinite(y) & np.isfinite(ybar)).sum()),
        date_mean=int((np.isfinite(y) & np.isfinite(per_fly["yhat_datemean"])
                       & np.isfinite(ybar)).sum()),
        signal_quality=int((np.isfinite(y) & np.isfinite(per_fly["yhat_quality"])
                            & np.isfinite(ybar)).sum()),
    )

    boot = cluster_bootstrap_r2(per_fly, cfg["n_boot"], cfg["seed"])

    return dict(
        config=cfg,
        fold=cfg["fold"],
        n_flies=len(y),
        n_dates=len(set(per_fly["date"].tolist())),
        per_fly=per_fly,
        R2=R2,
        n_per_metric=n_per_metric,
        pearson_r=dict(matched=pearson_r(y, per_fly["yhat"])),
        bootstrap=boot,
    )
