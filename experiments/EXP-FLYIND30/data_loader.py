#!/usr/bin/env python3
"""
EXP-FLYIND30 -- Data loader for the de Bivort "odor loci of individuality"
dataset (eLife 90511, CC-BY-4.0).

SCOPE (STRICT): This module builds and documents the per-fly data table and the
raw per-recording rows for an individual-fly held-out prediction experiment.
It performs NO predictive modelling, NO neural->behaviour prediction, NO
cross-fly PCA/regression and NO held-out scoring. It only establishes what the
data contains so a pre-registration can be frozen.

----------------------------------------------------------------------------
WHAT THE DATA CONTAINS (verified against the shipped reduced files)
----------------------------------------------------------------------------
Two independent imaging arms, each a DISJOINT set of animals (different
genotypes -- PN=GH146>GCaMP, ORN=Orco>GCaMP). A "fly" is one animal.

  arm   genotype     folder (shipped)                      flies  recordings
  ----  -----------  ------------------------------------  -----  ----------
  PN    GH146-GAL4   ORNvsPN_analysis_ALLDATA/pn_alldata    122     409
  ORN   Orco-GAL4    ORNvsPN_analysis_ALLDATA/orn_alldata    65     208

Each recording lives in a folder named  <date>_fly<N>_<l|r>_<run>  and holds:
  * reprocessed_*_clusterResponses_Volumes[2].mat  -> grnResponse [13 odors x
    nClusters x 20 time frames]  (per-glomerulus calcium dF/F time course)
  * *_manualLabels.mat  -> clusterLabels {1 x nClusters}  (glomerulus name per
    cluster; the neural<->anatomy join key)
  * fly<N>_behavior.mat -> occ, preocc (scalars; + occ_zeroed/preocc_zeroed on
    some PN flies). ONE behaviour value per fly, replicated across that fly's
    recording folders (verified: zero within-fly variance).

----------------------------------------------------------------------------
FEATURE CONSTRUCTION (replicates plotRandomSubsetPNandORN.m exactly)
----------------------------------------------------------------------------
Per recording, for each cluster j (= one segmented glomerulus):
    baseline[odor] = nanmedian over frames 1:5 (MATLAB) = python idx 0:5
    gs[odor, j]    = max over odortimes 6:9 (MATLAB) = python idx [5,6,7,8]
                     of (grnResponse[odor, j, odortimes] - baseline[odor])
Cluster j is mapped to one of 39 published glomerulus names (publishedOR.
gh146glomerulusNames) by exact string match of its manual label; unmatched
glomeruli stay NaN. This yields responseTemp[39 gloms x 13 odors]; transposed
and flattened COLUMN-MAJOR (odor fastest within a glomerulus) -> a 507-vector
per recording (feature index = glom*13 + odor).

Aggregation to one vector per fly:
  1. Stack all recordings (columns). Tag each with its fly identity. Fly
     identity increments when (imaging_date OR fly-number token) changes, so
     BOTH hemispheres and BOTH runs of one animal share one identity. (Right
     lobe is tagged +1000 in MATLAB then folded back; here we keep lobe
     explicitly.)
  2. (PN only) blank hard-coded failed-solenoid odors [2,6,9,10,12] and MCH for
     181108, imputing from the complementary panel -- a verbatim port of the
     paper's heuristic (see _blank_failed_odors). This is cosmetic: it only
     touches a handful of odor entries.
  3. Keep glomerulus-odor rows finite in > fracIn of recordings
     (PN fracIn=0.40, ORN fracIn=0.25). PN additionally drops glomerulus 'D'.
     Both arms reduce to 5 glomeruli x 13 odors = 65 features.
  4. fly_feature = nanmean over all of that fly's recordings (both lobes, runs).
  5. Cross-fly per-feature mean imputation fills any remaining NaN.

VERIFICATION (see verify_against_published()):
  * ORN 65x65 fly-average reproduces orcoflyaverage.txt EXACTLY (max|diff|<5e-15).
  * PN  65x122 reproduces gh146flyaverage.txt at r=0.99980 (residual confined to
    the step-2 blank-imputation of failed-solenoid odors; fly ordering matches).

----------------------------------------------------------------------------
BEHAVIOUR (preference)
----------------------------------------------------------------------------
behavioral_preference = occ - preocc   (exactly as behaviorOcc in every analysis
script: plotRandomSubsetPNandORN.m, predictIndividualFromNeuralResponses.m,
PN_analysis/evaluate_allData.m). This is the OCT-MCH odortunnel occupancy of the
fly AFTER odor exposure minus its pre-exposure baseline occupancy. Units:
occupancy fraction difference, range ~[-1,1]. Sign convention as in the paper's
"OCT-MCH preference" axis: more negative = more MCH-preferring (dataset mean is
~ -0.17 PN / -0.20 ORN, i.e. mildly MCH-biased); more positive = more
OCT-preferring. Only ONE preference scalar exists per fly: there is NO
within-protocol test-retest in these files (see DATA_AUDIT.md section d).

Deterministic: no randomness is used anywhere in this loader.
"""
from __future__ import annotations
import os, csv
from collections import defaultdict
import numpy as np
import scipy.io as sio

# ----------------------------------------------------------------------------
# Paths (data stays gitignored under .research_data)
# ----------------------------------------------------------------------------
EXTRACT_ROOT = (
    ".research_data/odor_individuality/extracted/"
    "odor-loci-of-individuality/OLOI_experiments"
)
PN_HOME  = os.path.join(EXTRACT_ROOT, "ORNvsPN_analysis_ALLDATA", "pn_alldata")
ORN_HOME = os.path.join(EXTRACT_ROOT, "ORNvsPN_analysis_ALLDATA", "orn_alldata")
REDUCED  = os.path.join(EXTRACT_ROOT, "r2_latent_inference", "data")
DERIVED_DIR = ".research_data/odor_individuality/derived"

# 39 published glomerulus names, in the order used by the MATLAB join.
GH146_GLOM_NAMES = [
    "D","DA1","DA2","DA4l","DC1","DC2","DC3","DL1","DL3","DL4","DL5","DM1","DM2",
    "DM3","DM4","DM5","DM6","DP1m","VA1d","VA1v","VA2","VA3","VA4","VA5","VA6",
    "VA7l","VC1","VC2","VL2a","VL2p","VM1","VM2","VM3","VM4","VM7d","VM7v","VL1",
    "VA7m","DA3",
]
ODOR_NAMES = [
    "air","3-octanol","1-hexanol","ethyl lactate","citronella","2-heptanone",
    "1-pentanol","ethanol","geranyl acetate","hexyl acetate",
    "4-methylcyclohexanol(MCH)","pentyl acetate","1-butanol",
]
N_ODORS = 13
ODOR_TIMES = [5, 6, 7, 8]      # MATLAB odortimes 6:9 -> python 0-based
BASELINE_FRAMES = slice(0, 5)  # MATLAB 1:5 -> python 0:5

ARM_FRACIN = {"PN": 0.40, "ORN": 0.25}
ARM_REMOVE_D = {"PN": True, "ORN": False}
ARM_BLANK = {"PN": True, "ORN": False}

# FROZEN canonical 5 glomeruli kept for BOTH arms (pre-reg §1; m2). These are the
# glomeruli the paper's fracIn coverage selection yields; hard-coding them by NAME
# (label-free, identical for PN and ORN -- verified in verify_canonical_gloms())
# removes even the appearance of a data-dependent column selection per fold.
CANONICAL_GLOMS = ("DC2", "DL5", "DM1", "DM2", "DM3")


# ----------------------------------------------------------------------------
# Folder-name parsing (verbatim logic from the MATLAB scripts)
# ----------------------------------------------------------------------------
def parse_folder_name(name: str):
    """Return (imaging_date, flynum_token, hemisphere, run) for a recording folder.

    hemisphere is 'r'/'l'; run is the trailing '1'/'2'. imaging_date is chars
    1:6 (or 8:13 when the name is prefixed with 'H...'). flynum_token is the
    raw string between 'fly' and the next underscore, zero-padding preserved.
    """
    hemisphere = "r" if name[-3] == "r" else "l"
    run = name[-1]
    date = name[7:13] if name[0] == "H" else name[0:6]
    us = [i for i, c in enumerate(name) if c == "_"]
    flynum = name[us[0] + 4 : us[1]]  # skip 'fly'
    return date, flynum, hemisphere, run


def _load_recording(folder: str):
    """Load grnResponse, clusterLabels, occ, preocc from a recording folder.

    Uses scipy.io.loadmat (v5). h5py fallback is attempted for any v7.3 file.
    """
    gr = labels = occ = preocc = occ_z = None
    has_zeroed = False
    for fn in sorted(os.listdir(folder)):
        if fn.startswith("."):
            continue
        p = os.path.join(folder, fn)
        try:
            m = sio.loadmat(p)
        except NotImplementedError:   # MATLAB v7.3 -> HDF5
            import h5py
            m = {}
            with h5py.File(p, "r") as h:
                for k in h.keys():
                    m[k] = np.array(h[k])
        if "grnResponse" in m:
            gr = np.asarray(m["grnResponse"], dtype=float)
        if "clusterLabels" in m:
            cl = m["clusterLabels"]
            labels = [str(x[0]) if len(np.ravel(x)) else "" for x in cl.ravel()]
        if "occ" in m:
            occ = float(np.ravel(m["occ"])[0])
            preocc = float(np.ravel(m["preocc"])[0])
            has_zeroed = "occ_zeroed" in m
    return gr, labels, occ, preocc, has_zeroed


def _recording_feature(gr: np.ndarray, labels) -> np.ndarray:
    """507-vector (glom*13 + odor) for one recording; unmatched gloms -> NaN."""
    n_clusters = gr.shape[1]
    gs = np.full((N_ODORS, n_clusters), np.nan)
    for j in range(n_clusters):
        base = np.nanmedian(gr[:, j, BASELINE_FRAMES], axis=1)
        gs[:, j] = np.max(gr[:, j, ODOR_TIMES] - base[:, None], axis=1)
    response_temp = np.full((len(GH146_GLOM_NAMES), N_ODORS), np.nan)
    for j, lab in enumerate(labels):
        for k, g in enumerate(GH146_GLOM_NAMES):
            if lab == g:
                response_temp[k, :] = gs[:, j]
                break
    return response_temp.T.flatten(order="F")  # column-major -> glom*13 + odor


# ----------------------------------------------------------------------------
# Per-recording table
# ----------------------------------------------------------------------------
def load_recordings(arm: str):
    """Return a list of per-recording dict rows (BEFORE fly-level aggregation).

    Keys: arm, folder, fly_id, imaging_date, flynum_token, hemisphere, run,
    fly_index (1-based, MATLAB flyNum order), occ, preocc, behavioral_preference,
    has_zeroed_keys, n_clusters, n_gloms_matched, feature (507-vector).
    """
    home = PN_HOME if arm == "PN" else ORN_HOME
    folders = sorted(
        d for d in os.listdir(home)
        if os.path.isdir(os.path.join(home, d)) and not d.startswith(".")
    )
    rows = []
    fly_index = 0
    old_date = old_fly = None
    for name in folders:
        date, flynum, hemi, run = parse_folder_name(name)
        if date != old_date or flynum != old_fly:
            fly_index += 1
        gr, labels, occ, preocc, has_zeroed = _load_recording(os.path.join(home, name))
        feat = _recording_feature(gr, labels)
        rows.append(dict(
            arm=arm, folder=name,
            fly_id=f"{arm}_{date}_fly{flynum}",
            imaging_date=date, flynum_token=flynum,
            hemisphere=hemi, run=run, fly_index=fly_index,
            occ=occ, preocc=preocc,
            behavioral_preference=(occ - preocc) if occ is not None else np.nan,
            has_zeroed_keys=has_zeroed,
            n_clusters=int(gr.shape[1]),
            n_gloms_matched=int(np.sum(np.isfinite(feat[::N_ODORS]))),
            feature=feat,
        ))
        old_date, old_fly = date, flynum
    return rows


# ----------------------------------------------------------------------------
# Fly-average feature matrix (replicates the MATLAB fly-average pipeline)
# ----------------------------------------------------------------------------
def _blank_failed_odors(R: np.ndarray) -> np.ndarray:
    """Verbatim port of the PN failed-solenoid blanking (hard-coded cols 1:88)."""
    R = R.copy()
    odors_to_remove = [2, 6, 9, 10, 12]            # 1-based odor indices
    blank_thresh = [0.3, 100, 100, 0.3, 0.3]
    for oi, odor in enumerate(odors_to_remove):
        rows = R[odor - 1 :: N_ODORS, :]
        p75 = np.nanpercentile(rows, 75, axis=0)
        to_blank = np.where(p75 <= blank_thresh[oi])[0]
        for j in range(R.shape[0] // N_ODORS):
            ridx = j * N_ODORS + (odor - 1)
            finite_first = np.where(np.isfinite(R[ridx, 0:88]))[0]
            tofill = np.intersect1d(to_blank, finite_first)
            mv = np.nanmean(R[ridx, 88:])
            if np.isfinite(mv):
                R[ridx, tofill] = mv
    # remove MCH for flies imaged 181108 (odor index 11 -> 0-based 10, cols 89:100)
    for j in range(R.shape[0] // N_ODORS):
        ridx = j * N_ODORS + 10
        tofill = np.where(np.isfinite(R[ridx, 88:100]))[0] + 88
        rest = np.concatenate([R[ridx, 0:89], R[ridx, 100:]])
        if np.isfinite(np.nanmean(rest)):
            R[ridx, tofill] = np.nanmean(rest)
    return R


def fly_average(arm: str, rows):
    """Return (features[65 x n_fly], fly_index_order, kept_feature_names).

    Reproduces plotRandomSubsetPNandORN.m: blanking (PN), fracIn row filtering,
    'D' removal (PN), per-fly nanmean over all recordings, cross-fly per-feature
    mean imputation.
    """
    R = np.array([r["feature"] for r in rows]).T          # (507, n_rec)
    tags = [r["fly_index"] for r in rows]
    n_fly = max(tags)

    feat_names = [f"{g}|{ODOR_NAMES[o]}"
                  for g in GH146_GLOM_NAMES for o in range(N_ODORS)]  # len 507

    if ARM_BLANK[arm]:
        R = _blank_failed_odors(R)

    num_finite = np.sum(np.isfinite(R), axis=1)
    keep = num_finite / R.shape[1] > ARM_FRACIN[arm]
    R = R[keep, :]
    feat_names = [n for n, k in zip(feat_names, keep) if k]

    if ARM_REMOVE_D[arm]:
        R = R[N_ODORS:, :]                                # drop glomerulus 'D'
        feat_names = feat_names[N_ODORS:]

    by_fly = defaultdict(list)
    for ci, t in enumerate(tags):
        by_fly[t].append(ci)
    fa = np.full((R.shape[0], n_fly), np.nan)
    for i in range(1, n_fly + 1):
        fa[:, i - 1] = np.nanmean(R[:, by_fly[i]], axis=1)

    # n of the kept 65 features each fly lacked (filled by cross-fly mean below)
    n_imputed = np.sum(np.isnan(fa), axis=0)              # per fly, over kept rows
    for r in range(fa.shape[0]):                          # cross-fly mean fill
        mask = np.isnan(fa[r, :])
        fa[r, mask] = np.nanmean(fa[r, :])
    return fa, list(range(1, n_fly + 1)), feat_names, n_imputed


# ----------------------------------------------------------------------------
# Per-fly table
# ----------------------------------------------------------------------------
def build_fly_table(arm: str):
    """Return (fly_rows, feat_names, recording_rows) for one arm."""
    recs = load_recordings(arm)
    fa, order, feat_names, n_imputed = fly_average(arm, recs)

    by_fly = defaultdict(list)
    for r in recs:
        by_fly[r["fly_index"]].append(r)

    fly_rows = []
    for col, idx in enumerate(order):
        rs = by_fly[idx]
        r0 = rs[0]
        hemis = sorted({r["hemisphere"] for r in rs})
        runs = sorted({(r["hemisphere"], r["run"]) for r in rs})
        prefs = {round(r["behavioral_preference"], 9) for r in rs
                 if np.isfinite(r["behavioral_preference"])}
        feat = fa[:, col]
        fly_rows.append(dict(
            fly_id=r0["fly_id"], arm=arm,
            imaging_date=r0["imaging_date"], flynum_token=r0["flynum_token"],
            fly_index=idx,
            n_recordings=len(rs),
            n_left=sum(1 for r in rs if r["hemisphere"] == "l"),
            n_right=sum(1 for r in rs if r["hemisphere"] == "r"),
            hemispheres="".join(hemis),
            both_hemispheres=(hemis == ["l", "r"]),
            n_runs=len(runs),
            recording_folders=";".join(r["folder"] for r in rs),
            occ=r0["occ"], preocc=r0["preocc"],
            behavioral_preference=r0["behavioral_preference"],
            behavior_consistent_across_recordings=(len(prefs) <= 1),
            has_zeroed_behavior_keys=r0["has_zeroed_keys"],
            neural_feature_dim=int(feat.shape[0]),
            n_gloms_matched_any=int(max(r["n_gloms_matched"] for r in rs)),
            n_features_imputed_crossfly=int(n_imputed[col]),
            frac_features_missing=round(float(n_imputed[col]) / feat.shape[0], 4),
            features=feat,
        ))
    return fly_rows, feat_names, recs


def write_tables(out_dir: str = DERIVED_DIR):
    """Write fly_table.csv and recording_table.csv (both gitignored)."""
    os.makedirs(out_dir, exist_ok=True)
    all_fly, all_rec = [], []
    feat_names_by_arm = {}
    for arm in ("PN", "ORN"):
        fly_rows, feat_names, recs = build_fly_table(arm)
        feat_names_by_arm[arm] = feat_names
        all_fly.extend(fly_rows)
        all_rec.extend(recs)

    # fly table: metadata + 65 feature columns (feat_00..feat_64).
    meta_cols = [
        "fly_id","arm","imaging_date","flynum_token","fly_index","n_recordings",
        "n_left","n_right","hemispheres","both_hemispheres","n_runs",
        "occ","preocc","behavioral_preference",
        "behavior_consistent_across_recordings","has_zeroed_behavior_keys",
        "neural_feature_dim","n_gloms_matched_any","n_features_imputed_crossfly",
        "frac_features_missing","recording_folders",
    ]
    nfeat = len(all_fly[0]["features"])
    feat_cols = [f"feat_{i:02d}" for i in range(nfeat)]
    fly_csv = os.path.join(out_dir, "fly_table.csv")
    with open(fly_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(meta_cols + feat_cols)
        for r in all_fly:
            w.writerow([r[c] for c in meta_cols] + [f"{v:.8g}" for v in r["features"]])

    # per-recording table (no 507-vector dumped; keep it lean + the join keys)
    rec_csv = os.path.join(out_dir, "recording_table.csv")
    rec_cols = ["arm","folder","fly_id","imaging_date","flynum_token","hemisphere",
                "run","fly_index","occ","preocc","behavioral_preference",
                "has_zeroed_keys","n_clusters","n_gloms_matched"]
    with open(rec_csv, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(rec_cols)
        for r in all_rec:
            w.writerow([r[c] for c in rec_cols])

    # feature-order sidecars (which 65 glom|odor each feat_NN is, per arm)
    for arm in ("PN", "ORN"):
        with open(os.path.join(out_dir, f"feature_order_{arm}.csv"), "w", newline="") as f:
            w = csv.writer(f); w.writerow(["feat_index", "glomerulus|odor"])
            for i, n in enumerate(feat_names_by_arm[arm]):
                w.writerow([f"feat_{i:02d}", n])
    return fly_csv, rec_csv, feat_names_by_arm


# ----------------------------------------------------------------------------
# Verification against the shipped reduced fly-average files
# ----------------------------------------------------------------------------
def canonical_feature_names(arm: str):
    """Return the frozen 65 'glom|odor' names (m2: HARD-CODED, not coverage-derived).

    The 65 kept columns are the FROZEN canonical 5 glomeruli (DC2, DL5, DM1, DM2,
    DM3 -- identical for PN and ORN) x the 13 odors, in glom-major order. This is a
    structural/anatomical choice fixed by the pre-registration (§1); it is NOT a
    leakage-sensitive per-fold fit and no longer re-runs fracIn coverage selection,
    removing even the appearance of a data-dependent column choice. The leakage-safe
    store selects these columns from each raw 507-vector BY NAME.
    `verify_canonical_gloms()` confirms this hard-coded set equals what the paper's
    coverage selection yields for both arms.
    """
    return [f"{g}|{ODOR_NAMES[o]}"
            for g in CANONICAL_GLOMS for o in range(N_ODORS)]


def _coverage_feature_names(arm: str):
    """The (legacy) coverage-derived 65 names: fly_average() on ALL recordings.
    Retained only as the reference for verify_canonical_gloms()."""
    recs = load_recordings(arm)
    _, _, names, _ = fly_average(arm, recs)
    return names


def verify_canonical_gloms():
    """Confirm the hard-coded CANONICAL_GLOMS selection (m2) matches the paper's
    fracIn coverage selection for BOTH arms (same names, same order)."""
    out = {}
    for arm in ("PN", "ORN"):
        hard = canonical_feature_names(arm)
        cov = _coverage_feature_names(arm)
        out[arm] = dict(match=(hard == cov), n_hard=len(hard), n_cov=len(cov),
                        gloms=sorted({n.split("|")[0] for n in cov}))
    return out


def recording_features_65(arm: str, blank: bool = False):
    """Per-RECORDING raw 65-vectors (leakage-safe feature source).

    Returns dict with per-recording arrays aligned to the recording order:
      features        (n_rec, 65) float -- raw peak dF/F, NaN where a glomerulus
                       was not segmented in that recording. When blank=False
                       (the stored leakage-safe source) NO failed-solenoid fill
                       and NO cross-fly imputation are applied -- NaN is preserved.
                       When blank=True the loader's verified _blank_failed_odors
                       is applied at the 507 level first (used ONLY by the
                       verification gate to reproduce the loader's fly-average).
      fly_index       (n_rec,) int   -- atomic fold unit (all recs of one animal)
      fly_id          (n_rec,) str
      imaging_date    (n_rec,) str   -- the leave-one-DATE-out group key
      hemisphere, run (n_rec,) str
      behavioral_preference (n_rec,) float -- occ-preocc, per fly (replicated)
      n_gloms_matched (n_rec,) int
      feat_names      list[str] length 65

    Cross-fly mean imputation is BANNED here by design: this is the raw source the
    per-fold pipeline re-aggregates and imputes from TRAIN recordings only.
    """
    recs = load_recordings(arm)
    names = canonical_feature_names(arm)
    full_names = [f"{g}|{ODOR_NAMES[o]}"
                  for g in GH146_GLOM_NAMES for o in range(N_ODORS)]
    idx = [full_names.index(n) for n in names]  # 65 column indices into the 507

    R = np.array([r["feature"] for r in recs]).T            # (507, n_rec)
    if blank and ARM_BLANK[arm]:
        R = _blank_failed_odors(R)
    sel = R[idx, :].T                                        # (n_rec, 65)

    return dict(
        features=sel,
        fly_index=np.array([r["fly_index"] for r in recs], dtype=int),
        fly_id=np.array([r["fly_id"] for r in recs], dtype=object),
        imaging_date=np.array([r["imaging_date"] for r in recs], dtype=object),
        hemisphere=np.array([r["hemisphere"] for r in recs], dtype=object),
        run=np.array([r["run"] for r in recs], dtype=object),
        behavioral_preference=np.array(
            [r["behavioral_preference"] for r in recs], dtype=float),
        n_gloms_matched=np.array([r["n_gloms_matched"] for r in recs], dtype=int),
        feat_names=names,
    )


def write_recording_features_npz(out_dir: str = DERIVED_DIR):
    """Write derived/recording_features.npz (gitignored): raw per-recording 65-dim
    vectors for both arms, NaN preserved, NO blanking / NO cross-fly imputation.

    This is the leakage-safe feature source for EXP-FLYIND30 R2. The fly_table.csv
    feat_* columns are BANNED for the held-out test (they bake in global cross-fly
    imputation + cross-recording solenoid-blank fill = test->train leakage).
    """
    os.makedirs(out_dir, exist_ok=True)
    payload = {}
    for arm in ("PN", "ORN"):
        d = recording_features_65(arm, blank=False)
        payload[f"{arm}_features"] = d["features"]
        payload[f"{arm}_fly_index"] = d["fly_index"]
        payload[f"{arm}_fly_id"] = d["fly_id"]
        payload[f"{arm}_imaging_date"] = d["imaging_date"]
        payload[f"{arm}_hemisphere"] = d["hemisphere"]
        payload[f"{arm}_run"] = d["run"]
        payload[f"{arm}_behavioral_preference"] = d["behavioral_preference"]
        payload[f"{arm}_n_gloms_matched"] = d["n_gloms_matched"]
        payload[f"{arm}_feat_names"] = np.array(d["feat_names"], dtype=object)
    payload["_note"] = np.array(
        "raw per-recording 65-dim peak dF/F; NaN preserved; NO blanking fill; "
        "NO cross-fly imputation. Leakage-safe source for EXP-FLYIND30 R2.",
        dtype=object)
    out = os.path.join(out_dir, "recording_features.npz")
    np.savez(out, **payload)
    return out


def verify_against_published():
    out = {}
    for arm, ref_file in (("PN", "gh146flyaverage.txt"), ("ORN", "orcoflyaverage.txt")):
        recs = load_recordings(arm)
        fa, _, _, _ = fly_average(arm, recs)
        ref = np.loadtxt(os.path.join(REDUCED, ref_file), delimiter=",")
        m = min(fa.shape[1], ref.shape[1])
        diff = np.abs(fa[:, :m] - ref[:, :m])
        out[arm] = dict(
            shape=fa.shape, ref_shape=ref.shape,
            max_abs_diff=float(np.nanmax(diff)),
            mean_abs_diff=float(np.nanmean(diff)),
            corr=float(np.corrcoef(fa[:, :m].ravel(), ref[:, :m].ravel())[0, 1]),
        )
    return out


if __name__ == "__main__":
    fly_csv, rec_csv, _ = write_tables()
    print("wrote:", fly_csv)
    print("wrote:", rec_csv)
    npz = write_recording_features_npz()
    print("wrote:", npz)
    for arm, g in verify_canonical_gloms().items():
        print(f"[canonical-gloms {arm}] hard-coded==coverage: {g['match']} "
              f"(n={g['n_hard']}, gloms={g['gloms']})")
    for arm, v in verify_against_published().items():
        print(f"[verify {arm}] shape={v['shape']} vs {v['ref_shape']} "
              f"max|d|={v['max_abs_diff']:.3g} mean|d|={v['mean_abs_diff']:.3g} "
              f"corr={v['corr']:.6f}")
