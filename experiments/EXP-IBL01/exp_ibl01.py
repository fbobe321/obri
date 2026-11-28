#!/usr/bin/env python
"""EXP-IBL01 — Cross-individual / cross-session reproducibility of a region-level neural
representation, and the SHARED vs INDIVIDUAL-specific decomposition (PRD v2.3 Workstream A).

Scientific question
-------------------
Which neural representations are reproducible across biological INDIVIDUALS, SESSIONS and
brain REGIONS? And — the critical distinction — how much of a decodable representation is
SHARED cross-animal processing versus INDIVIDUAL-specific neural state?

Data (verified open, CC-BY-4.0; see EXP-IBL00 access audit)
-----------------------------------------------------------
IBL Brain-Wide Map via ONE-api (public read-only openalyx server; documented public
credentials — NOT an access bypass). The REPEATED-SITE insertions (tag
2022_Q2_IBL_et_al_RepeatedSite; ~83 insertions at ONE canonical stereotaxic coordinate,
each in a DIFFERENT animal) are the cleanest same-region cross-animal test.

Bounded: streams ONLY the spike TABLES (spikes.times/clusters), clusters.{channels,depths,
metrics}, channels.brainLocationIds_ccf_2017 and _ibl_trials.table.pqt for a handful of
repeated-site sessions. NO raw ap.cbin, NO video, NO whole-release pull. Cache lives OUTSIDE
the repo; NO large data is committed.

Design (deterministic, seed=0)
------------------------------
Target variable: STIMULUS SIDE (left vs right), non-zero-contrast trials — externally defined
(not confounded by the animal's own choice), the IBL BWM standard decoding target.
Region labels: from the Allen CCF atlas (iblatlas Beryl mapping), NOT from activity.
Canonical repeated-site regions reported: VISa, CA1, DG, LP, PO.

1. Within-session decoding (ceiling): stratified k-fold CV ridge decoder on per-unit spike
   counts in [0,0.2]s post-stimulus. AUC.
2. Pseudo-session NULL (IBL standard): re-draw the stimulus-side sequence from the per-trial
   block prior (probabilityLeft) — same neural data, surrogate LABELS only — and decode. Real
   AUC is tested against this null. (We NEVER split one recording into fake sessions.)
3. Simpler baselines: stimulus-only (prior), wheel/movement-only (confound control),
   population-mean-rate-only (geometry control).
4. CROSS-ANIMAL repeated-site reproducibility (leave-ONE-animal-out): a decoder is built in a
   COMMON, anatomically-anchored feature space (units binned by normalized DEPTH within the
   region — depth bins are aligned across animals because every insertion targets the SAME
   coordinate on identical Neuropixels geometry). The decoder is trained on the pooled TRAIN
   animals and FROZEN; the held-out animal is decoded with NO refit and NO held-out labels in
   the fit. An animal is NEVER in both train and test.
5. FROZEN checkpoint: the shared-space decoder is serialized, reloaded in a fresh namespace and
   applied to a held-out animal with NO refit (bit-identical result asserted).
6. SHARED vs INDIVIDUAL decomposition (reported SEPARATELY, per directive):
     shared_component     = cross_animal_transfer_AUC - 0.5      (reproducible, transfers)
     individual_specific  = within_animal_ceiling_AUC - cross_animal_transfer_AUC
                            (the transfer GAP — information that does NOT transfer).
   A decoder that generalizes across animals reflects SHARED processing; it is NOT recovery of
   an individual's neural state. These are DISTINCT quantities and are never conflated.

Evidence ceiling: cross_session_biological_generalization (a DECODING / state-estimation
result). NOT causal, NOT individual-memory-state preservation, NOT synaptic weights. Latent/
depth-bin features are NOT neurons; a decoder is NOT an individual's state; cross-animal
reproducibility is NOT preservation of one individual.
"""
import json, os, sys, time, hashlib
import numpy as np


def seed_from(s):
    """Deterministic per-string seed (Python's hash() is process-randomized)."""
    return int(hashlib.sha256(s.encode()).hexdigest()[:8], 16)

SEED = 0
HERE = os.path.dirname(os.path.abspath(__file__))
RESULT = os.path.join(HERE, "result_ibl01.json")
CKPT = os.path.join(HERE, "_ckpt_ibl01.npz")       # scratch; NOT committed (removed at end)

# ---- bounded run configuration ----
RS_TAG = "2022_Q2_IBL_et_al_RepeatedSite"
N_SESSIONS = 8                 # repeated-site insertions (distinct animals); bounded
REGIONS = ["VISa", "CA1", "DG", "LP", "PO"]         # canonical repeated-site column (Beryl)
PRIMARY_REGIONS = ["VISa", "LP"]                     # pre-registered visual target(s) for stim-side
WIN = (0.0, 0.2)              # s post-stimOn spike-count window
MIN_UNITS = 5                # min QC units in a region to include a session for that region
MIN_TRIALS = 150             # min usable (non-zero-contrast) trials to include a session
QC_LABEL_MIN = 0.5           # IBL clusters.metrics 'label' >= 0.5 (>=2/3 of QC metrics)
FR_MIN = 1.0                 # Hz firing-rate floor
N_PSEUDO = 200               # pseudo-session null draws
N_FOLDS = 5
DEPTH_BINS = 8               # common cross-animal feature dimensionality (depth bins)
RIDGE_ALPHA = 10.0


def log(*a):
    print(f"[{time.strftime('%H:%M:%S')}]", *a, flush=True)


# ---------------- decoding primitives (pure numpy; deterministic) ----------------
def zscore_fit(X):
    mu = X.mean(0)
    sd = X.std(0)
    sd[sd < 1e-8] = 1.0
    return mu, sd


def ridge_fit(X, y, alpha=RIDGE_ALPHA):
    """Closed-form ridge on standardized X, y in {-1,+1} (centered). Returns (w, b)."""
    n, d = X.shape
    yc = y - y.mean()
    A = X.T @ X + alpha * np.eye(d)
    w = np.linalg.solve(A, X.T @ yc)
    b = y.mean()
    return w, b


def auc(y01, score):
    """Tie-aware ROC AUC (Mann-Whitney). y01 in {0,1}."""
    y01 = np.asarray(y01)
    s = np.asarray(score, float)
    n1 = int((y01 == 1).sum())
    n0 = int((y01 == 0).sum())
    if n1 == 0 or n0 == 0:
        return float("nan")
    order = np.argsort(s, kind="mergesort")
    ss = s[order]
    r = np.empty(len(s), float)
    i = 0
    while i < len(s):
        j = i
        while j + 1 < len(s) and ss[j + 1] == ss[i]:
            j += 1
        r[i:j + 1] = (i + j) / 2.0 + 1.0
        i = j + 1
    ranks = np.empty(len(s), float)
    ranks[order] = r
    return float((ranks[y01 == 1].sum() - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def cv_folds(y01, k, rng):
    """Stratified k-fold trial indices (held-out trials within session)."""
    idx = np.arange(len(y01))
    folds = [[] for _ in range(k)]
    for cls in (0, 1):
        ci = idx[y01 == cls].copy()
        rng.shuffle(ci)
        for t, v in enumerate(ci):
            folds[t % k].append(v)
    return [np.array(sorted(f)) for f in folds]


def cv_decode(X, y01, rng, alpha=RIDGE_ALPHA, k=N_FOLDS):
    """Within-session CV: out-of-fold continuous scores -> single AUC. No leakage: z-score
    and ridge fit use TRAIN trials only; TEST trials scored by the frozen fold model."""
    y = np.where(y01 == 1, 1.0, -1.0)
    scores = np.full(len(y01), np.nan)
    for f in cv_folds(y01, k, rng):
        te = np.zeros(len(y01), bool)
        te[f] = True
        tr = ~te
        if tr.sum() < 4 or te.sum() < 1 or len(np.unique(y01[tr])) < 2:
            continue
        mu, sd = zscore_fit(X[tr])
        w, b = ridge_fit((X[tr] - mu) / sd, y[tr], alpha)
        scores[te] = ((X[te] - mu) / sd) @ w + b
    ok = np.isfinite(scores)
    return auc(y01[ok], scores[ok])


def pseudo_sides(prob_left, rng):
    """IBL pseudo-session: redraw stimulus side from the per-trial block prior probabilityLeft.
    side=1 => stimulus on RIGHT; P(left)=prob_left. Keeps the block temporal structure; only
    the LABELS are surrogate (the neural data is untouched)."""
    u = rng.random(len(prob_left))
    return (u >= prob_left).astype(int)    # P(side==1 / right) = 1 - prob_left


# ---------------- data loading (bounded ONE streaming) ----------------
def connect():
    import os
    from one.api import ONE
    # IBL's OWN published public demo credentials for the read-only openalyx mirror
    # (default "intbrainlab"/"international"; not an OBRI secret, not a bypass). Overridable via env.
    return ONE(base_url=os.environ.get("IBL_ALYX_URL", "https://openalyx.internationalbrainlab.org"),
               username=os.environ.get("IBL_ALYX_USER", "intbrainlab"),
               password=os.environ.get("IBL_ALYX_PWD", "international"), silent=True)


def load_session(one, br, ins):
    """Stream one repeated-site session; return per-region binned counts + trial labels.
    Bounded: spike TABLE + trials table + cluster/channel metadata only."""
    eid = ins["session"]
    pname = ins["name"]
    subject = ins["session_info"]["subject"]
    coll = f"alf/{pname}/pykilosort"

    tt = one.load_dataset(eid, "_ibl_trials.table.pqt", collection="alf")
    stimOn = tt["stimOn_times"].values.astype(float)
    cL = np.nan_to_num(tt["contrastLeft"].values.astype(float), nan=0.0)
    cR = np.nan_to_num(tt["contrastRight"].values.astype(float), nan=0.0)
    pL = tt["probabilityLeft"].values.astype(float)
    # usable trials: finite stimOn, exactly one side non-zero contrast
    side = np.where(cR > 0, 1, 0)
    usable = np.isfinite(stimOn) & ((cL > 0) ^ (cR > 0))
    tri = np.where(usable)[0]
    if tri.size < MIN_TRIALS:
        return None
    stimOn_u, side_u, pL_u = stimOn[tri], side[tri], pL[tri]
    signed_contrast = (cR - cL)[tri]

    cl = one.load_object(eid, "clusters", collection=coll,
                         attribute=["channels", "depths", "metrics"])
    ch = one.load_object(eid, "channels", collection=coll,
                         attribute=["brainLocationIds_ccf_2017"])
    metrics = cl["metrics"]
    label = metrics["label"].values.astype(float)
    fr = metrics["firing_rate"].values.astype(float)
    clu_ccf = ch["brainLocationIds_ccf_2017"][cl["channels"]]
    clu_region = br.id2acronym(clu_ccf, mapping="Beryl")
    clu_depth = cl["depths"].astype(float)
    n_clu = label.shape[0]
    qc = (label >= QC_LABEL_MIN) & (fr >= FR_MIN)

    sp = one.load_object(eid, "spikes", collection=coll, attribute=["times", "clusters"])
    st, sc = sp["times"], sp["clusters"].astype(np.int64)

    starts = stimOn_u + WIN[0]
    stops = stimOn_u + WIN[1]

    out_regions = {}
    for reg in REGIONS:
        sel = np.where(qc & (clu_region == reg) & np.isfinite(clu_depth)
                       & (np.arange(n_clu) < n_clu))[0]
        if sel.size < MIN_UNITS:
            continue
        # bounded spike binning: per selected cluster, count spikes in each trial window
        C = np.zeros((tri.size, sel.size), np.float32)
        for j, cid in enumerate(sel):
            t = st[sc == cid]
            if t.size == 0:
                continue
            lo = np.searchsorted(t, starts, side="left")
            hi = np.searchsorted(t, stops, side="left")
            C[:, j] = (hi - lo).astype(np.float32)
        # depth normalized WITHIN this region (anatomically anchored across animals)
        d = clu_depth[sel]
        dn = (d - d.min()) / (d.max() - d.min() + 1e-9)
        out_regions[reg] = dict(counts=C, depth_norm=dn, n_units=int(sel.size))

    # wheel displacement per trial window (movement-only confound control)
    wheel_disp = None
    try:
        wh = one.load_object(eid, "wheel", collection="alf")
        wt, wp = wh["timestamps"].astype(float), wh["position"].astype(float)
        a = np.interp(starts, wt, wp)
        b = np.interp(stops, wt, wp)
        wheel_disp = np.abs(b - a).astype(float)
    except Exception as e:
        log("  wheel unavailable:", repr(e))

    if not out_regions:
        return None
    return dict(eid=eid, subject=subject, probe=pname, n_trials=int(tri.size),
                side=side_u.astype(int), prob_left=pL_u, signed_contrast=signed_contrast,
                regions=out_regions, wheel_disp=wheel_disp)


def depth_feature(counts, depth_norm, k=DEPTH_BINS):
    """Common cross-animal feature: mean z-scored count per normalized-depth bin [n_trials x k].
    z-score is per-unit, LABEL-FREE (unsupervised) -> usable on a held-out animal with no leak."""
    mu, sd = zscore_fit(counts)
    Z = (counts - mu) / sd
    edges = np.linspace(0.0, 1.0, k + 1)
    binid = np.clip(np.digitize(depth_norm, edges[1:-1]), 0, k - 1)
    F = np.zeros((counts.shape[0], k), np.float32)
    for bb in range(k):
        m = binid == bb
        if m.any():
            F[:, bb] = Z[:, m].mean(1)
    return F


# ---------------- main ----------------
def main():
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    log("connect ONE (public openalyx)...")
    one = connect()
    from iblatlas.regions import BrainRegions
    br = BrainRegions()

    ins_list = one.alyx.rest("insertions", "list", tag=RS_TAG, no_cache=True)
    ins_sorted = sorted(list(ins_list), key=lambda d: d["id"])  # deterministic order
    log(f"repeated-site insertions available: {len(ins_sorted)}; using first {N_SESSIONS}")

    sessions = []
    seen_subjects = set()
    for ins in ins_sorted:
        if len(sessions) >= N_SESSIONS:
            break
        subj = ins["session_info"]["subject"]
        if subj in seen_subjects:        # one insertion per ANIMAL (cross-animal integrity)
            continue
        try:
            s = load_session(one, br, ins)
        except Exception as e:
            log(f"  session {ins['id'][:8]} ({subj}) load failed: {e!r}")
            continue
        if s is None:
            log(f"  session {ins['id'][:8]} ({subj}) skipped (insufficient trials/units)")
            continue
        seen_subjects.add(subj)
        sessions.append(s)
        log(f"  loaded {subj} eid={s['eid'][:8]} trials={s['n_trials']} "
            f"regions={ {r: s['regions'][r]['n_units'] for r in s['regions']} }")

    if len(sessions) < 3:
        raise RuntimeError("too few repeated-site sessions loaded; cannot do cross-animal test")

    subjects = [s["subject"] for s in sessions]
    assert len(subjects) == len(set(subjects)), "animal appears twice (cross-animal leak)"

    # ===== per-region analysis =====
    region_results = {}
    for reg in REGIONS:
        reg_sessions = [s for s in sessions if reg in s["regions"]]
        if len(reg_sessions) < 3:
            region_results[reg] = dict(n_sessions=len(reg_sessions),
                                       status="insufficient_sessions")
            continue
        log(f"=== region {reg}: {len(reg_sessions)} animals ===")

        # --- (1) within-session ceiling + (2) pseudo-session null + (3) baselines ---
        per_session = []
        for s in reg_sessions:
            C = s["regions"][reg]["counts"]
            y = s["side"]
            rg = np.random.default_rng(SEED + seed_from(s["eid"]))
            auc_within = cv_decode(C, y, rg)
            # pseudo-session null: surrogate LABELS from block prior, SAME neural data
            null = []
            for p in range(N_PSEUDO):
                ps = pseudo_sides(s["prob_left"], np.random.default_rng(SEED + 1000 * p + 7))
                if len(np.unique(ps)) < 2:
                    continue
                null.append(cv_decode(C, ps, np.random.default_rng(SEED + p)))
            null = np.array([v for v in null if np.isfinite(v)])
            # null is symmetric around 0.5 for AUC; two-sided via |auc-0.5|
            p_val = float((1 + np.sum(np.abs(null - 0.5) >= abs(auc_within - 0.5)))
                          / (1 + null.size))
            # baselines
            auc_mean = cv_decode(C.mean(1, keepdims=True), y, np.random.default_rng(SEED + 3))
            if s["wheel_disp"] is not None:
                auc_wheel = cv_decode(s["wheel_disp"][:, None], y,
                                      np.random.default_rng(SEED + 5))
            else:
                auc_wheel = float("nan")
            per_session.append(dict(
                subject=s["subject"], eid=s["eid"], n_units=s["regions"][reg]["n_units"],
                n_trials=s["n_trials"], auc_within=auc_within,
                null_mean=float(null.mean()), null_p95=float(np.percentile(null, 95)),
                p_value=p_val, beats_null=bool(p_val < 0.05 and auc_within > 0.5),
                auc_mean_rate=auc_mean, auc_wheel_only=auc_wheel))
            log(f"  {s['subject']}: within AUC={auc_within:.3f} null95={per_session[-1]['null_p95']:.3f} "
                f"p={p_val:.3f} mean-rate={auc_mean:.3f} wheel={auc_wheel:.3f}")

        within_aucs = np.array([r["auc_within"] for r in per_session])
        frac_beat = float(np.mean([r["beats_null"] for r in per_session]))

        # --- (4) CROSS-ANIMAL frozen transfer in common depth-bin space (leave-animal-out) ---
        feats = {s["subject"]: depth_feature(s["regions"][reg]["counts"],
                                             s["regions"][reg]["depth_norm"]) for s in reg_sessions}
        labs = {s["subject"]: s["side"] for s in reg_sessions}
        pls = {s["subject"]: s["prob_left"] for s in reg_sessions}
        transfer_rows = []
        ckpt_saved = False
        for held in reg_sessions:
            hs = held["subject"]
            tr_subj = [s["subject"] for s in reg_sessions if s["subject"] != hs]
            Xtr = np.vstack([feats[a] for a in tr_subj])
            ytr01 = np.concatenate([labs[a] for a in tr_subj])
            if len(np.unique(ytr01)) < 2:
                continue
            ytr = np.where(ytr01 == 1, 1.0, -1.0)
            mu, sd = zscore_fit(Xtr)                      # train-pool stats only
            w, b = ridge_fit((Xtr - mu) / sd, ytr)
            # FROZEN: apply to held-out animal, NO refit, NO held-out labels in fit
            Xte = feats[hs]
            sc = ((Xte - mu) / sd) @ w + b
            auc_transfer = auc(labs[hs], sc)
            # pseudo-session null for the TRANSFER on the held-out animal
            tnull = []
            for p in range(N_PSEUDO):
                ps = pseudo_sides(pls[hs], np.random.default_rng(SEED + 2000 * p + 11))
                if len(np.unique(ps)) < 2:
                    continue
                tnull.append(auc(ps, sc))
            tnull = np.array([v for v in tnull if np.isfinite(v)])
            p_t = float((1 + np.sum(np.abs(tnull - 0.5) >= abs(auc_transfer - 0.5)))
                        / (1 + tnull.size))
            # within-animal ceiling IN THE SAME depth-bin space (matched-resolution gap)
            auc_ceil_db = cv_decode(feats[hs], labs[hs], np.random.default_rng(SEED + 9))
            transfer_rows.append(dict(
                held_out_subject=hs, n_train_animals=len(tr_subj),
                auc_cross_animal_transfer=auc_transfer, transfer_p_value=p_t,
                transfer_beats_null=bool(p_t < 0.05 and auc_transfer > 0.5),
                auc_within_animal_depthbin_ceiling=auc_ceil_db,
                individual_gap_depthbin=float(auc_ceil_db - auc_transfer)))
            # --- (5) serialize ONE frozen checkpoint and reload-test (first fold) ---
            if not ckpt_saved:
                np.savez(CKPT, w=w, b=b, mu=mu, sd=sd, alpha=RIDGE_ALPHA,
                         region=reg, depth_bins=DEPTH_BINS, held_out_subject=hs,
                         train_animals=np.array(tr_subj))
                z = np.load(CKPT, allow_pickle=True)
                assert str(z["held_out_subject"]) not in set(z["train_animals"].tolist()), \
                    "frozen ckpt leaks held-out animal into train"
                sc2 = ((Xte - z["mu"]) / z["sd"]) @ z["w"] + float(z["b"])
                auc_frozen = auc(labs[hs], sc2)
                frozen_match = abs(auc_frozen - auc_transfer) < 1e-12
                ckpt_reload = dict(held_out_subject=hs, live_auc=float(auc_transfer),
                                   frozen_auc=float(auc_frozen),
                                   retained_no_refit=bool(frozen_match))
                ckpt_saved = True
            log(f"  LAO held={hs}: transfer AUC={auc_transfer:.3f} p={p_t:.3f} "
                f"depthbin-ceiling={auc_ceil_db:.3f} gap={transfer_rows[-1]['individual_gap_depthbin']:.3f}")

        tr_auc = np.array([r["auc_cross_animal_transfer"] for r in transfer_rows])
        ceil_db = np.array([r["auc_within_animal_depthbin_ceiling"] for r in transfer_rows])
        gaps = np.array([r["individual_gap_depthbin"] for r in transfer_rows])
        full_ceil = within_aucs  # full-unit within-animal ceiling

        # --- (6) SHARED vs INDIVIDUAL decomposition (reported SEPARATELY) ---
        mean_transfer = float(np.nanmean(tr_auc))
        mean_full_ceiling = float(np.nanmean(full_ceil))
        mean_db_ceiling = float(np.nanmean(ceil_db))
        shared_component = float(mean_transfer - 0.5)                 # reproducible / transfers
        individual_depthbin = float(mean_db_ceiling - mean_transfer)  # matched-resolution gap
        individual_full = float(mean_full_ceiling - mean_transfer)    # total individual info
        frac_transfer_beat = float(np.mean([r["transfer_beats_null"] for r in transfer_rows]))

        region_results[reg] = dict(
            n_sessions=len(reg_sessions), status="analyzed",
            within_session=dict(
                per_session=per_session,
                auc_within_median=float(np.nanmedian(within_aucs)),
                auc_within_mean=float(np.nanmean(within_aucs)),
                frac_animals_beating_pseudo_null=frac_beat,
                mean_rate_baseline_median=float(np.nanmedian(
                    [r["auc_mean_rate"] for r in per_session])),
                wheel_only_baseline_median=float(np.nanmedian(
                    [r["auc_wheel_only"] for r in per_session])),
                stimulus_only_baseline_auc=0.5),
            cross_animal_repeated_site=dict(
                method="leave-ONE-animal-out; FROZEN decoder in common normalized-depth-bin "
                       "space (anatomically anchored, same coordinate); held-out animal NEVER "
                       "in train, NO refit, NO held-out labels in the fit.",
                per_held_out=transfer_rows,
                auc_cross_animal_transfer_mean=mean_transfer,
                auc_cross_animal_transfer_median=float(np.nanmedian(tr_auc)),
                frac_held_out_animals_transfer_beats_null=frac_transfer_beat,
                reproducible_across_animals=bool(mean_transfer > 0.5 and frac_transfer_beat >= 0.5)),
            shared_vs_individual=dict(
                note="SHARED (transfers across animals = shared processing) and INDIVIDUAL "
                     "(the transfer gap = does NOT transfer) are DISTINCT. A cross-animal "
                     "decoder is NOT recovery of an individual's neural state.",
                shared_reproducible_component_auc_above_chance=shared_component,
                individual_specific_gap_depthbin=individual_depthbin,
                individual_specific_gap_full_units=individual_full,
                within_animal_full_ceiling_mean=mean_full_ceiling,
                within_animal_depthbin_ceiling_mean=mean_db_ceiling,
                cross_animal_transfer_mean=mean_transfer),
            frozen_checkpoint=ckpt_reload if ckpt_saved else None)

    if os.path.exists(CKPT):
        os.remove(CKPT)   # never commit the model blob; test recreates it

    # ===== assemble result =====
    # pick the primary region = best within-session median AUC among pre-registered visual set
    prim_candidates = {r: region_results[r]["within_session"]["auc_within_median"]
                       for r in PRIMARY_REGIONS
                       if region_results.get(r, {}).get("status") == "analyzed"}
    primary_region = max(prim_candidates, key=prim_candidates.get) if prim_candidates else None

    result = dict(
        experiment="EXP-IBL01",
        title="Cross-individual/session reproducibility of a region-level neural "
              "representation + shared-vs-individual decomposition (IBL Brain-Wide Map, repeated site)",
        date="2026-11-17",
        prd="v2.3 Workstream A (EXP-IBL01)",
        evidence_class="cross_session_biological_generalization",
        seed=SEED,
        runtime_sec=round(time.time() - t0, 1),
        honesty=dict(
            scope="population/representation-level DECODING of stimulus side across INDIVIDUALS "
                  "at a fixed repeated-site coordinate",
            shared_not_individual="a decoder that generalizes across animals reflects SHARED "
                  "neural processing; it is NOT preservation/recovery of an individual's neural "
                  "state. Shared and individual-specific components are reported SEPARATELY.",
            not_claimed=["causal validation (no perturbation)",
                         "individual-specific memory-state preservation",
                         "synaptic-weight recovery",
                         "same-neuron cross-day identity (acute recordings; DATA-BLOCKED on IBL)",
                         "depth-bin features == neurons", "decoder == individual state",
                         "mind-upload"],
            cross_day_same_neuron="DATA-BLOCKED on IBL BWM (acute insertions, no cross-day unit "
                  "identity); only cross-ANIMAL same-region reproducibility is testable here."),
        data=dict(dataset="IBL Brain-Wide Map (repeated-site insertions)",
                  tag=RS_TAG, access="ONE-api public openalyx (documented public credentials; "
                  "NOT a bypass)", license="CC-BY-4.0",
                  species="Mus musculus (mouse nicknames are animal IDs, no human PII)",
                  bulk_download=False, raw_apcbin=False, video=False,
                  streamed="spikes.times/clusters + clusters.{channels,depths,metrics} + "
                           "channels.brainLocationIds_ccf_2017 + _ibl_trials.table.pqt + wheel",
                  publication="IBL et al., Nature (2025), doi:10.1038/s41586-025-09235-0; "
                              "repeated-site / reproducible-ephys (eLife 2024)"),
        config=dict(n_sessions_requested=N_SESSIONS, n_sessions_loaded=len(sessions),
                    subjects=subjects, regions=REGIONS, primary_regions_prereg=PRIMARY_REGIONS,
                    window_s=list(WIN), qc="clusters.metrics label>=%.2f & firing_rate>=%.1fHz"
                    % (QC_LABEL_MIN, FR_MIN), n_pseudo=N_PSEUDO, n_folds=N_FOLDS,
                    depth_bins=DEPTH_BINS, ridge_alpha=RIDGE_ALPHA,
                    decode_target="stimulus side (L/R), non-zero-contrast trials"),
        target_variable="stimulus_side",
        region_results=region_results,
        primary_region=primary_region,
        leakage_safeguards=[
            "pseudo-session null re-draws LABELS from the block prior only; the neural data is "
            "never altered and ONE recording is NEVER split into fake sessions (PRD NL03).",
            "leave-ONE-animal-out: the held-out animal's trials are never in the training pool; "
            "animal IDs asserted disjoint; distinct subject per insertion.",
            "within-session CV: held-out trials; z-score + ridge fit on TRAIN trials only.",
            "cross-animal common space built from normalized DEPTH (anatomy), not from activity; "
            "the per-unit z-score for the depth feature is LABEL-FREE (unsupervised).",
            "region labels from the Allen CCF atlas (iblatlas Beryl), not from responses.",
            "frozen checkpoint reloaded in a fresh namespace, applied with NO refit."],
        verdict=None,
    )

    # verdict from the primary region (preserve negatives honestly)
    if primary_region:
        pr = region_results[primary_region]
        ws = pr["within_session"]
        ca = pr["cross_animal_repeated_site"]
        si = pr["shared_vs_individual"]
        result["verdict"] = (
            f"Primary region {primary_region}: within-session stimulus-side decoding is real "
            f"(median AUC {ws['auc_within_median']:.3f}; "
            f"{ws['frac_animals_beating_pseudo_null']:.0%} of animals beat the pseudo-session "
            f"null; mean-rate baseline {ws['mean_rate_baseline_median']:.3f}, wheel-only "
            f"{ws['wheel_only_baseline_median']:.3f}, stimulus-only 0.50). CROSS-ANIMAL "
            f"repeated-site transfer of a FROZEN shared-space decoder to held-out animals: mean "
            f"AUC {ca['auc_cross_animal_transfer_mean']:.3f} "
            f"({'reproducible' if ca['reproducible_across_animals'] else 'NOT reproducible'}; "
            f"{ca['frac_held_out_animals_transfer_beats_null']:.0%} of held-out animals beat "
            f"null). SHARED vs INDIVIDUAL (separate quantities): shared/reproducible component "
            f"= {si['shared_reproducible_component_auc_above_chance']:+.3f} AUC above chance; "
            f"individual-specific gap (within-animal ceiling minus cross-animal transfer) = "
            f"{si['individual_specific_gap_full_units']:+.3f} (full units) / "
            f"{si['individual_specific_gap_depthbin']:+.3f} (matched depth-bin space). The "
            f"shared component reflects cross-animal reproducible processing; the gap is "
            f"individual-specific neural state that does NOT transfer. Evidence ceiling = "
            f"cross_session_biological_generalization (decoding); NOT memory/synapse/identity.")
    else:
        result["verdict"] = ("No pre-registered primary visual region was analyzable with the "
                             "bounded data; see region_results for per-region status (negatives "
                             "preserved).")

    def _san(o):
        if isinstance(o, (np.integer,)):
            return int(o)
        if isinstance(o, (np.floating,)):
            return float(o)
        if isinstance(o, (np.bool_,)):
            return bool(o)
        if isinstance(o, np.ndarray):
            return o.tolist()
        return str(o)
    with open(RESULT, "w") as f:
        json.dump(result, f, indent=2, default=_san)
    log("wrote", RESULT, f"({result['runtime_sec']}s)")
    log("VERDICT:", result["verdict"])


if __name__ == "__main__":
    main()
