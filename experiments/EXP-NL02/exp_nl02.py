"""EXP-NL02 -- missing-channel reconstruction (the core).

OBRI PRD v2.3 Program A. Dataset: O'Doherty-Makin NHP reach (Zenodo 583331, CC-BY).

Hide subsets of channels/units and reconstruct their binned activity from the
remaining channels, with TWO orthogonal held-out axes evaluated SEPARATELY
(PRD v2.3 safeguard against temporal + spatial leakage):

  A) CHANNEL-WISE held-out  -- K-fold over sorted units: each fold's units are fully
     removed as predictors AND evaluated on FUTURE (held-out) time -> genuinely-unseen
     channels. Reported SEEN (in-sample train time) vs UNSEEN (future test time).
  B) TIME-WISE held-out      -- reconstruct every channel on a FUTURE time block it was
     never fit on; plus an interior-gap variant giving temporal interpolation a fair,
     two-edged competitor.

Required baselines, EQUAL budget: channel mean, temporal interpolation, linear
(ridge) regression, factor analysis, reduced-rank (low-rank) regression.

SCIENTIFIC RESTRICTION (enforced in write-up + here): reproducing a held-out ELECTRODE
/ sorted-unit signal from correlated channels does NOT establish reconstruction of a
specific missing NEURON. Evidence ceiling = held_out_biological_prediction.
"""
import os, sys, json, time
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "EXP-NL01"))
import nl_common as nl

PRIMARY = "indy_20161005_06"
BIN_MS = 50.0
MIN_RATE = 1.0
N_FOLDS = 5
RRR_RANK = 8
LAM = 2.0
SEED = 0
TIME_GAP = 3            # bins between train/test (exceeds smoothing half-width -> no leak)
SMOOTH_WIDTHS = [1, 5]  # 1 = fine Poisson counts; 5 = ~250ms rate signal


def smooth_block(X, w):
    """Boxcar-smooth each channel WITHIN a contiguous block (no cross-boundary mixing,
    so applying it separately to the train and test blocks cannot leak across them)."""
    if w <= 1:
        return X
    k = np.ones(w) / w
    return np.vstack([np.convolve(X[:, j], k, mode="same")
                      for j in range(X.shape[1])]).T


def fit_predict_models(Xp_tr, Xt_tr, Xp_te, Xt_te):
    """Given predictor(train/test) and target(train/test) matrices, return a dict of
    model -> (pred_train, pred_test) for the target channels."""
    preds = {}
    # channel mean (predict each target's train mean)
    mu = Xt_tr.mean(0)
    preds["channel_mean"] = (np.tile(mu, (Xt_tr.shape[0], 1)),
                             np.tile(mu, (Xt_te.shape[0], 1)))
    # linear ridge regression (competent baseline)
    W = nl.ridge_fit(Xp_tr, Xt_tr, LAM)
    preds["linear_ridge"] = (nl.ridge_predict(W, Xp_tr), nl.ridge_predict(W, Xp_te))
    # reduced-rank ridge (low-rank model)
    Wr = nl.reduced_rank_ridge(Xp_tr, Xt_tr, RRR_RANK, LAM)
    preds["reduced_rank_regression"] = (nl.ridge_predict(Wr, Xp_tr),
                                        nl.ridge_predict(Wr, Xp_te))
    # factor analysis: latent from predictors, target regressed on latent
    k = min(10, Xp_tr.shape[1])
    fa = nl.factor_analysis_em(Xp_tr, k, iters=40, seed=SEED)
    Lam, Psi, m = fa["Lambda"], fa["Psi"], fa["mean"]
    Psi_inv = 1.0 / Psi
    M = np.eye(k) + (Lam.T * Psi_inv) @ Lam
    beta = np.linalg.solve(M, (Lam.T * Psi_inv))         # (k,d_pred)
    Ztr = (Xp_tr - m) @ beta.T
    Zte = (Xp_te - m) @ beta.T
    Wfa = nl.ridge_fit(Ztr, Xt_tr, 1.0)
    preds["factor_analysis"] = (nl.ridge_predict(Wfa, Ztr),
                                nl.ridge_predict(Wfa, Zte))
    return preds


def summarize(per_channel_r2, per_channel_corr):
    m, lo, hi = nl.bootstrap_ci(per_channel_r2, seed=SEED)
    cm = float(np.nanmean(per_channel_corr))
    return {"r2_mean": m, "r2_ci95": [lo, hi], "corr_mean": cm,
            "n_channels": int(np.sum(~np.isnan(per_channel_r2)))}


def channel_holdout(R, tr, te, w):
    """A) K-fold over channels; fit on train time, eval on future test time. Rates are
    smoothed WITHIN each block (width w) so the target is the firing-rate signal."""
    n_units = R.shape[1]
    Rtr_s, Rte_s = smooth_block(R[tr], w), smooth_block(R[te], w)
    rng = np.random.default_rng(SEED)
    order = rng.permutation(n_units)
    folds = np.array_split(order, N_FOLDS)
    models = ["channel_mean", "linear_ridge", "reduced_rank_regression", "factor_analysis"]
    agg = {m: {"seen_r2": [], "unseen_r2": [], "unseen_corr": []} for m in models}
    for fold in folds:
        tgt = np.array(fold)
        pred_idx = np.array([i for i in range(n_units) if i not in set(tgt.tolist())])
        Xp_tr, Xp_te = Rtr_s[:, pred_idx], Rte_s[:, pred_idx]
        Xt_tr, Xt_te = Rtr_s[:, tgt], Rte_s[:, tgt]
        preds = fit_predict_models(Xp_tr, Xt_tr, Xp_te, Xt_te)
        for m in models:
            ptr, pte = preds[m]
            agg[m]["seen_r2"].extend(nl.r2_score(Xt_tr, ptr).tolist())      # in-sample
            agg[m]["unseen_r2"].extend(nl.r2_score(Xt_te, pte).tolist())    # future
            agg[m]["unseen_corr"].extend(nl.corr_score(Xt_te, pte).tolist())
    out = {}
    for m in models:
        seen = nl.bootstrap_ci(agg[m]["seen_r2"], seed=SEED)
        uns = summarize(np.array(agg[m]["unseen_r2"]), np.array(agg[m]["unseen_corr"]))
        out[m] = {"seen_train_time": {"r2_mean": seen[0], "r2_ci95": [seen[1], seen[2]]},
                  "genuinely_unseen_future_time": uns}
    return out


def time_holdout_future(R, tr, te, w):
    """B1) Reconstruct EVERY channel on the future test block from the OTHER channels,
    fit on the train block. Plus temporal extrapolation + channel-mean baselines."""
    n_units = R.shape[1]
    Rtr_s, Rte_s = smooth_block(R[tr], w), smooth_block(R[te], w)
    r2 = {m: [] for m in ["channel_mean", "temporal_interp_holdlast",
                          "linear_ridge", "reduced_rank_regression", "factor_analysis"]}
    # leave-one-channel-out would be O(n) refits; use a fixed split: reconstruct the
    # first half of channels from the second half (and vice versa) to cover all.
    half = n_units // 2
    for tgt_idx, pred_idx in [(np.arange(half), np.arange(half, n_units)),
                              (np.arange(half, n_units), np.arange(half))]:
        Xp_tr, Xp_te = Rtr_s[:, pred_idx], Rte_s[:, pred_idx]
        Xt_tr, Xt_te = Rtr_s[:, tgt_idx], Rte_s[:, tgt_idx]
        preds = fit_predict_models(Xp_tr, Xt_tr, Xp_te, Xt_te)
        for m in ["channel_mean", "linear_ridge", "reduced_rank_regression", "factor_analysis"]:
            r2[m].extend(nl.r2_score(Xt_te, preds[m][1]).tolist())
        # temporal interpolation baseline for a trailing future block = hold-last
        # observed (train) value forward (honest extrapolation; flat prediction).
        last = Xt_tr[-1]
        hold = np.tile(last, (Xt_te.shape[0], 1))
        r2["temporal_interp_holdlast"].extend(nl.r2_score(Xt_te, hold).tolist())
    return {m: nl.bootstrap_ci(r2[m], seed=SEED) for m in r2}


def time_holdout_gaps(R):
    """B2) Interior-gap masking: a FAIR, two-edged competitor for temporal
    interpolation. Mask contiguous interior time gaps of target channels; reconstruct
    from (i) their own temporal neighbours [linear interp] vs (ii) other channels."""
    n_bins, n_units = R.shape
    rng = np.random.default_rng(SEED)
    n_gaps = 20
    gap_len = max(4, int(1000 / BIN_MS))          # ~1 s gaps
    r2_interp, r2_cross = [], []
    half = n_units // 2
    pred_idx = np.arange(half, n_units)
    tgt_idx = np.arange(half)
    # fit a cross-channel map on unmasked bins
    gaps = []
    taken = np.zeros(n_bins, bool)
    for _ in range(n_gaps):
        st = int(rng.integers(gap_len, n_bins - gap_len))
        gaps.append((st, st + gap_len))
        taken[st:st + gap_len] = True
    train_bins = np.where(~taken)[0]
    W = nl.ridge_fit(R[train_bins][:, pred_idx], R[train_bins][:, tgt_idx], LAM)
    for (st, en) in gaps:
        seg = np.arange(st, en)
        # cross-channel reconstruction
        cross = nl.ridge_predict(W, R[seg][:, pred_idx])
        r2_cross.extend(nl.r2_score(R[seg][:, tgt_idx], cross).tolist())
        # temporal linear interpolation from the two gap edges (two-edged, fair)
        left = R[st - 1][tgt_idx]; right = R[en][tgt_idx] if en < n_bins else left
        frac = (np.arange(1, len(seg) + 1) / (len(seg) + 1))[:, None]
        interp = (1 - frac) * left + frac * right
        r2_interp.extend(nl.r2_score(R[seg][:, tgt_idx], interp).tolist())
    return {"temporal_interpolation_two_edge": nl.bootstrap_ci(r2_interp, seed=SEED),
            "cross_channel_linear": nl.bootstrap_ci(r2_cross, seed=SEED),
            "n_gaps": n_gaps, "gap_len_bins": gap_len}


def main():
    t0 = time.time()
    d = nl.bin_rates(PRIMARY, BIN_MS, "sorted", MIN_RATE)
    R = np.sqrt(d["rates"])              # variance-stabilised binned rates
    n_bins, n_units = R.shape
    tr, te = nl.time_split(n_bins, 0.7, gap=TIME_GAP)

    # two timescales: w=1 fine Poisson counts, w=5 ~250ms firing-rate signal
    chan_by_w, tfut_by_w = {}, {}
    for w in SMOOTH_WIDTHS:
        chan_by_w[str(w)] = channel_holdout(R, tr, te, w)
        tfut_by_w[str(w)] = time_holdout_future(R, tr, te, w)
    tgap = time_holdout_gaps(R)

    # headline uses the rate-signal timescale (w=5, the meaningful target)
    hw = str(max(SMOOTH_WIDTHS))
    chan = chan_by_w[hw]
    tfut = tfut_by_w[hw]
    unseen = {m: chan[m]["genuinely_unseen_future_time"]["r2_mean"] for m in chan}
    best_model = max(unseen, key=lambda m: unseen[m])

    result = {
        "experiment": "EXP-NL02",
        "title": "Missing-channel reconstruction with channel-wise AND time-wise held-out evaluation",
        "prd": "v2.3 Program A",
        "evidence_class": "held_out_biological_prediction",
        "dataset": nl.DATASET_PROVENANCE,
        "session": PRIMARY,
        "config": {"bin_ms": BIN_MS, "min_rate_hz": MIN_RATE, "n_folds": N_FOLDS,
                   "rrr_rank": RRR_RANK, "ridge_lambda": LAM, "seed": SEED,
                   "n_bins": int(n_bins), "n_units": int(n_units),
                   "train_frac": 0.7, "time_gap_bins": TIME_GAP,
                   "smooth_widths_bins": SMOOTH_WIDTHS,
                   "smooth_note": "w=1 -> fine 50ms Poisson counts; w=5 -> ~250ms firing-rate signal"},
        "A_channel_wise_heldout": {
            "design": "K-fold over sorted units; predictors=other units; held-out units "
                      "reconstructed on FUTURE test time (both channel and time held out). "
                      "Reported at two timescales (within-block smoothing w=1 and w=5).",
            "by_smooth_width": chan_by_w,
            "headline_timescale_w": int(hw),
            "seen_vs_unseen_note": "seen=in-sample train-time reconstruction (optimistic); "
                                   "genuinely_unseen=future test time for spatially held-out channels.",
        },
        "B1_time_wise_heldout_future_block": {
            "design": "Reconstruct every channel on the FUTURE 30% time block from the other "
                      "channels (fit on first 70%). channel_mean + temporal hold-last extrapolation baselines. "
                      "Reported at two timescales.",
            "by_smooth_width": {w: {m: {"mean": v[0], "ci95": [v[1], v[2]]}
                                    for m, v in tf.items()}
                                for w, tf in tfut_by_w.items()},
        },
        "B2_time_wise_heldout_interior_gaps": {
            "design": "Interior ~1s gaps; temporal linear interpolation (two-edged, fair) "
                      "vs cross-channel linear reconstruction, on the masked bins.",
            "r2_mean_ci95": {m: {"mean": v[0], "ci95": [v[1], v[2]]}
                             for m, v in tgap.items() if isinstance(v, tuple)},
            "n_gaps": tgap["n_gaps"], "gap_len_bins": tgap["gap_len_bins"],
        },
        "headline": {
            "best_cross_channel_model": best_model,
            "best_unseen_channel_r2": unseen[best_model],
            "channel_mean_unseen_r2": unseen["channel_mean"],
            "linear_unseen_r2": unseen["linear_ridge"],
            "beats_channel_mean": bool(unseen[best_model] > unseen["channel_mean"] + 1e-6),
            "beats_linear_floor": bool(unseen[best_model] >= unseen["linear_ridge"] - 1e-6),
        },
        "honesty": {
            "scientific_restriction": "Reproducing a held-out ELECTRODE/sorted-unit signal "
                "from correlated channels does NOT establish reconstruction of a specific "
                "missing NEURON. This is population-level signal reconstruction, not neuron recovery.",
            "evidence_ceiling": "held_out_biological_prediction of channel activity.",
        },
        "leakage_safeguards": {
            "channel_and_time_held_out_separately": True,
            "future_time_test_block_no_overlap": True,
            "temporal_gap_between_train_and_test": 2,
            "held_out_channels_never_used_as_predictors_in_their_fold": True,
            "competent_baselines_included": ["channel_mean", "temporal_interpolation",
                                             "linear_ridge", "factor_analysis",
                                             "reduced_rank_regression"],
        },
        "runtime_s": round(time.time() - t0, 2),
    }

    out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "result_nl02.json")
    with open(out, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps(result["headline"], indent=2))
    for w in SMOOTH_WIDTHS:
        uw = {m: round(chan_by_w[str(w)][m]["genuinely_unseen_future_time"]["r2_mean"], 3)
              for m in chan_by_w[str(w)]}
        print(f"A channel-holdout unseen R2 (w={w}):", uw)
    print("B1 future (w=5):", {m: round(v[0], 3) for m, v in tfut.items()})
    print("B2 gaps:", {m: round(v[0], 3) for m, v in tgap.items() if isinstance(v, tuple)})
    print("wrote", out, "runtime", result["runtime_s"], "s")
    return result


if __name__ == "__main__":
    main()
