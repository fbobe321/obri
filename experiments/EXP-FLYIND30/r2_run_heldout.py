#!/usr/bin/env python3
"""
EXP-FLYIND30 -- R2 held-out run DRIVER (the exact, frozen "run once").

This is the single committed artifact that fully determines the post-freeze
held-out evaluation (adversarial re-review M1). It leaves NO improvised glue to
the director: it loads the leakage-safe feature source, applies the FROZEN QC
exclusion, wires the FROZEN config, maps fly->fold-unit and imaging_date->group
key, and calls r2_pipeline.run_evaluation for PN (PRIMARY) and ORN (secondary).

  ABSOLUTE GATE (pre-registration, owner-enforced)
  ------------------------------------------------
  The real matched-model held-out R2 is DIRECTOR-ONLY and runs ONCE after freeze.
  Default invocation is a DRY-RUN on SYNTHETIC labels only: it asserts the glue
  works (QC counts 117 PN / 53 ORN, config wiring, output shapes, per-metric Ns)
  WITHOUT reading or passing the real behavioural labels to any model. The real
  behavioural-preference array is read ONLY inside the `--frozen-run` branch,
  which the DIRECTOR sets post-freeze. Running without `--frozen-run` cannot
  touch real behaviour.

Run (CPU, <=2 threads, deterministic):
  # dry-run (safe; default): verify the glue on synthetic labels
  OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=2 MKL_NUM_THREADS=2 \
    .venv/bin/python experiments/EXP-FLYIND30/r2_run_heldout.py

  # DIRECTOR ONLY, POST-FREEZE: the real held-out run (writes results/)
  ... r2_run_heldout.py --frozen-run
"""
from __future__ import annotations
import os, sys, json, argparse
from collections import OrderedDict
import numpy as np

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import r2_pipeline as rp          # noqa: E402
import data_loader as dl          # noqa: E402

# --------------------------------------------------------------------------- #
# FROZEN constants (pre-registration v2; do NOT edit without a new re-review).  #
# --------------------------------------------------------------------------- #
NPZ_PATH = os.path.join(dl.DERIVED_DIR, "recording_features.npz")

# QC rule (frozen, LABEL-FREE, per-fly own-missingness): drop a fly if >= 32 of
# its 65 features are missing in the fly's own recording aggregate (they would be
# cross-fly imputed). Verified to drop exactly 5 PN / 12 ORN.
QC_MISSING_THRESHOLD = 32
QC_N_FEATURES = 65
EXPECTED_POST_QC = {"PN": 117, "ORN": 53}
EXPECTED_QC_DROP = {"PN": 5, "ORN": 12}
# flies with a same-held-out-date partner (the within-date mismatched subset, m1).
EXPECTED_PARTNERED = {"PN": 111, "ORN": 51}

ARMS = ("PN", "ORN")               # PN = PRIMARY (can trigger a claim); ORN = 2ndary


def frozen_config():
    """The FROZEN pipeline config for the held-out run (pre-reg §3-§4)."""
    return rp.default_config(
        fold="lodo",               # PRIMARY = leave-one-DATE-out (B2)
        alphas=rp.DEFAULT_ALPHAS,  # ridge grid 1e-3..1e3
        nested_cv=True,            # alpha by nested LODO on TRAIN dates only
        standardize=True,
        pca=None,
        impute="train_column_mean",  # leakage-safe (NOT self_oracle)
        stats_fit="train",           # leakage-safe (NOT "all")
        n_boot=10000,              # date-cluster bootstrap, >=10k
        seed=0,
        min_effect=0.03,
    )


def assert_frozen_config(cfg):
    """Guard: the config matches the frozen pre-registered design, exactly."""
    assert cfg["fold"] == "lodo", cfg["fold"]
    assert tuple(cfg["alphas"]) == (1e-3, 1e-2, 1e-1, 1.0, 1e1, 1e2, 1e3), cfg["alphas"]
    assert cfg["nested_cv"] is True
    assert cfg["standardize"] is True and cfg["pca"] is None
    assert cfg["impute"] == "train_column_mean", cfg["impute"]
    assert cfg["stats_fit"] == "train", cfg["stats_fit"]
    assert cfg["n_boot"] == 10000 and cfg["seed"] == 0
    assert cfg["min_effect"] == 0.03


# --------------------------------------------------------------------------- #
# Feature source + FROZEN QC                                                    #
# --------------------------------------------------------------------------- #
def load_arm_features(arm, npz):
    """Return (features, fly_index, imaging_date) from the leakage-safe npz.

    NO labels are read here -- the behavioural-preference array is deliberately
    NOT returned, so QC / fold wiring cannot touch real behaviour."""
    return (np.asarray(npz[f"{arm}_features"], dtype=float),
            np.asarray(npz[f"{arm}_fly_index"]),
            np.asarray(npz[f"{arm}_imaging_date"], dtype=object))


def apply_qc(features, fly_index):
    """FROZEN QC: drop flies with >= QC_MISSING_THRESHOLD of QC_N_FEATURES missing
    in their OWN recording aggregate (label-free, per-fly own-missingness).

    Returns (keep_rec_mask, kept_flies, dropped) where keep_rec_mask selects all
    recordings of the kept flies. `dropped` = list of (fly, n_missing)."""
    order = list(OrderedDict.fromkeys(fly_index.tolist()))
    kept_flies, dropped = [], []
    for fi in order:
        sub = features[fly_index == fi]
        with np.errstate(all="ignore"):
            agg = rp._nanmean(sub, axis=0)
        n_missing = int(np.sum(~np.isfinite(agg)))
        if n_missing >= QC_MISSING_THRESHOLD:
            dropped.append((fi, n_missing))
        else:
            kept_flies.append(fi)
    keep_set = set(kept_flies)
    keep_rec_mask = np.array([fi in keep_set for fi in fly_index], dtype=bool)
    return keep_rec_mask, kept_flies, dropped


def prepare_arm(arm, npz):
    """Load + QC one arm; return the wired, label-free inputs + QC diagnostics."""
    features, fly_index, dates = load_arm_features(arm, npz)
    assert features.shape[1] == QC_N_FEATURES, features.shape
    keep, kept_flies, dropped = apply_qc(features, fly_index)

    f_keep = features[keep]
    idx_keep = fly_index[keep]
    date_keep = dates[keep]

    # m6: invoke the cross-date consistency safeguard (fly_id embeds date, but make
    # the check explicit rather than a dead function).
    rp._fly_to_date([str(x) for x in idx_keep], date_keep.tolist())

    # QC assertions (freeze-critical): exact counts.
    n_post = len(kept_flies)
    assert n_post == EXPECTED_POST_QC[arm], (arm, n_post, EXPECTED_POST_QC[arm])
    assert len(dropped) == EXPECTED_QC_DROP[arm], (arm, len(dropped))

    # partnered subset (m1): flies sharing an imaging date post-QC.
    fdate = {}
    for fi, d in zip(idx_keep, date_keep):
        fdate.setdefault(fi, d)
    from collections import Counter
    dcnt = Counter(fdate.values())
    partnered = sum(1 for fi in kept_flies if dcnt[fdate[fi]] >= 2)
    assert partnered == EXPECTED_PARTNERED[arm], (arm, partnered)

    return dict(features=f_keep, fly_index=idx_keep, dates=date_keep,
                kept_flies=kept_flies, dropped=dropped, n_post_qc=n_post,
                partnered=partnered)


def _synthetic_labels(fly_index, seed):
    """Per-RECORDING SYNTHETIC labels (one scalar/fly, replicated). Used for the
    DRY-RUN glue check -- NEVER the real behaviour."""
    rng = np.random.default_rng(seed)
    order = list(OrderedDict.fromkeys(fly_index.tolist()))
    fly_lab = {fi: float(rng.normal()) for fi in order}
    return np.array([fly_lab[fi] for fi in fly_index], dtype=float)


# --------------------------------------------------------------------------- #
# Runs                                                                          #
# --------------------------------------------------------------------------- #
def dry_run():
    """Default, SAFE: verify the glue on SYNTHETIC labels. No real behaviour."""
    assert os.path.exists(NPZ_PATH), (
        f"missing {NPZ_PATH}; regenerate with data_loader.py first")
    npz = np.load(NPZ_PATH, allow_pickle=True)
    cfg = frozen_config()
    assert_frozen_config(cfg)
    print("[dry-run] frozen config OK:", {k: cfg[k] for k in
          ("fold", "n_boot", "seed", "min_effect", "impute", "stats_fit")})
    for arm in ARMS:
        a = prepare_arm(arm, npz)
        print(f"[dry-run] {arm}: post-QC flies={a['n_post_qc']} "
              f"(dropped {len(a['dropped'])}: {a['dropped']}) "
              f"partnered={a['partnered']} recordings={len(a['features'])} "
              f"dates={len(set(a['dates'].tolist()))}")
        # SYNTHETIC labels only -- exercises the full run_evaluation glue.
        syn = _synthetic_labels(a["fly_index"], seed=12345)
        res = rp.run_evaluation(a["features"], syn, a["dates"], a["fly_index"], cfg)
        # glue assertions: all metrics present + per-metric Ns wired correctly.
        for key in ("matched", "matched_partnered", "within_date_mismatched",
                    "population_mean", "date_mean", "signal_quality"):
            assert key in res["R2"], key
        assert res["n_per_metric"]["matched"] == a["n_post_qc"], res["n_per_metric"]
        assert res["n_per_metric"]["within_date_mismatched"] == a["partnered"]
        assert res["n_per_metric"]["matched_partnered"] == a["partnered"]
        assert res["bootstrap"]["n_boot"] == 10000 and res["bootstrap"]["seed"] == 0
        lo, hi = res["bootstrap"]["matched_r2_ci"]
        assert np.isfinite(lo) and np.isfinite(hi)
        print(f"[dry-run] {arm}: glue OK (synthetic matched R2={res['R2']['matched']:+.4f}, "
              f"N matched={res['n_per_metric']['matched']}, "
              f"N mismatch/partnered={res['n_per_metric']['within_date_mismatched']})")
    print("[dry-run] PASS -- glue fully determined; real held-out run NOT executed.")


def frozen_run(out_dir):
    """DIRECTOR ONLY, POST-FREEZE: the real held-out evaluation. Reads the real
    behavioural labels (the ONLY place they enter a model) and writes results/."""
    npz = np.load(NPZ_PATH, allow_pickle=True)
    cfg = frozen_config()
    assert_frozen_config(cfg)
    os.makedirs(out_dir, exist_ok=True)
    summary = {}
    for arm in ARMS:                    # PN first (PRIMARY), then ORN (secondary)
        a = prepare_arm(arm, npz)
        keep = np.isin(np.asarray(npz[f"{arm}_fly_index"]),
                       np.array(a["kept_flies"]))
        labels = np.asarray(npz[f"{arm}_behavioral_preference"],
                            dtype=float)[keep]       # <-- real behaviour, here only
        res = rp.run_evaluation(a["features"], labels, a["dates"],
                                a["fly_index"], cfg)
        summary[arm] = dict(
            is_primary=(arm == "PN"),
            n_post_qc=a["n_post_qc"], partnered=a["partnered"],
            dropped=a["dropped"], R2=res["R2"], n_per_metric=res["n_per_metric"],
            pearson_r=res["pearson_r"], bootstrap=res["bootstrap"])
        np.savez(os.path.join(out_dir, f"heldout_{arm}_per_fly.npz"),
                 **{k: v for k, v in res["per_fly"].items()})
    with open(os.path.join(out_dir, "heldout_summary.json"), "w") as f:
        json.dump(summary, f, indent=2, default=str)
    print(f"[frozen-run] wrote results to {out_dir}")


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--frozen-run", action="store_true",
                    help="DIRECTOR ONLY, POST-FREEZE: run the REAL held-out eval "
                         "on real behavioural labels (default = synthetic dry-run).")
    ap.add_argument("--out", default=os.path.join(HERE, "results", "r2_heldout"),
                    help="output dir for --frozen-run results")
    args = ap.parse_args()
    if args.frozen_run:
        print("[WARNING] --frozen-run: executing the REAL held-out evaluation on "
              "real behavioural labels. This is valid ONLY post-freeze.")
        frozen_run(args.out)
    else:
        dry_run()


if __name__ == "__main__":
    main()
