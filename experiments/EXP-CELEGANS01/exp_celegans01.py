"""EXP-CELEGANS01 — C. elegans held-out-INTERVENTION causal twin (DANDI 001075,
Randi/Leifer 2023). CAUSAL-TWIN Flagship A.

The real causal test: fit a biologically-constrained, connectome-constrained propagation
model on optogenetic stims of SOME identified neurons; FREEZE + serialize; predict the
biological calcium responses to stims of WITHHELD neuron IDENTITIES never seen in
training / selection / normalization. Score vs 5 non-connectomic baselines at equal
budget, and vs a degree-preserving connectivity-randomized null.

Deterministic. Bounded. Calcium != spikes (observation model). Across-animal pooling !=
same individual. Cook 2019 = labeled cross-individual substitution. A fitted model is NOT
recovered wiring and NOT memory/identity. Negatives are reported straight.

Usage:  python exp_celegans01.py            # full run (uses/creates cache)
        python exp_celegans01.py --fast     # skip re-extraction, cache must exist
"""
import os, sys, json, time, hashlib, pickle
import numpy as np
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import celegans_extract as ext
import celegans_connectome as cc

SEED = 0
CONF_THR = 0.75
SIGN_THR_MEAS = 0.10      # |DF/F| physiological threshold for excite/inhibit vs none
HOLDOUT_FRAC = 0.20
MIN_RESP_PER_STIM = 5     # response neurons needed to score a withheld identity
MIN_ANIMALS_HOLDOUT = 2   # prefer holding out identities estimable in >=2 animals
RESULT = os.path.join(HERE, "result_celegans01.json")
FROZEN = os.path.join(HERE, "cache", "frozen_twin.pkl")


# ----------------------------------------------------------------------------- data
def load_pooled():
    """Return pooled intervention dataset: dict[(stim,resp)] -> {dff_mean, sign, n_trials,
    n_animals, onset_med} and per-identity metadata."""
    npz = os.path.join(HERE, "cache", "trials.npz")
    if not os.path.exists(npz):
        ext.build_cache()
    d = np.load(npz, allow_pickle=True)
    stim, resp, dff = d["stim"], d["resp"], d["dff"]
    animals, onset = d["animals"], d["onset"]
    pooled = {}
    agg = {}
    for i in range(len(stim)):
        k = (str(stim[i]), str(resp[i]))
        agg.setdefault(k, {"dff": [], "an": set(), "on": []})
        agg[k]["dff"].append(dff[i]); agg[k]["an"].add(str(animals[i]))
        if np.isfinite(onset[i]):
            agg[k]["on"].append(onset[i])
    for k, v in agg.items():
        arr = np.array(v["dff"])
        m = float(np.nanmean(arr))
        pooled[k] = {"dff": m, "n_trials": len(arr), "n_animals": len(v["an"]),
                     "onset": float(np.nanmedian(v["on"])) if v["on"] else np.nan}
    return pooled


def meas_sign(dff):
    if dff > SIGN_THR_MEAS:
        return 1
    if dff < -SIGN_THR_MEAS:
        return -1
    return 0


# ------------------------------------------------------------------- shared helpers
def neuron_class(name):
    """Canonical class: strip trailing L/R/D/V dorsoventral/lateral tags and digits."""
    s = name
    while s and s[-1].isdigit():
        s = s[:-1]
    while s and s[-1] in "LRDV" and len(s) > 2:
        s = s[:-1]
    return s


def fit_sign_threshold(scores, meas_signs):
    """One scalar decision threshold on |score| (fit on TRAINING only) that maximizes
    3-class sign accuracy; predicted sign = sign(score) if |score|>thr else 0."""
    scores = np.asarray(scores); meas_signs = np.asarray(meas_signs)
    cand = np.unique(np.concatenate([[0.0], np.quantile(np.abs(scores),
                      np.linspace(0, 0.95, 40))]))
    best, best_t = -1, 0.0
    for t in cand:
        pred = np.where(np.abs(scores) > t, np.sign(scores), 0).astype(int)
        acc = (pred == meas_signs).mean()
        if acc > best:
            best, best_t = acc, t
    return float(best_t)


def score_identity(pred_scores, meas_dff, thr):
    """Return (sign_accuracy, amplitude_spearman) for one withheld identity."""
    pred_scores = np.asarray(pred_scores, float)
    meas_dff = np.asarray(meas_dff, float)
    pred_sign = np.where(np.abs(pred_scores) > thr, np.sign(pred_scores), 0).astype(int)
    meas_s = np.array([meas_sign(x) for x in meas_dff])
    sign_acc = float((pred_sign == meas_s).mean())
    if np.std(np.abs(pred_scores)) < 1e-12 or np.std(np.abs(meas_dff)) < 1e-12:
        rho = np.nan
    else:
        rho = spearmanr(np.abs(pred_scores), np.abs(meas_dff)).correlation
    return sign_acc, (float(rho) if rho is not None and np.isfinite(rho) else np.nan)


# ------------------------------------------------------------------------- the twin
class ConnectomeTwin:
    """Connectome-constrained calcium-propagation model. Fit (alpha, w_gj) + sign
    threshold on TRAINING interventions only; freeze; serialize."""
    def __init__(self, names, chem, gap):
        self.names = names
        self.idx = {n: i for i, n in enumerate(names)}
        self.chem = chem
        self.gap = gap
        self.alpha = None
        self.w_gj = None
        self.thr = None

    def _P(self, alpha, w_gj):
        W = cc.signed_weight(self.names, self.chem, self.gap, w_gj)
        return cc.propagate(W, alpha)

    def predict_raw(self, P, s, r):
        if s not in self.idx or r not in self.idx:
            return None
        return float(P[self.idx[s], self.idx[r]])

    def fit(self, train_pairs):
        """train_pairs: list of (s, r, dff). Grid-search alpha,w_gj to maximize training
        (sign_acc + amp_spearman)/2 pooled over training pairs."""
        best = (-1e9, None)
        for alpha in [0.3, 0.5, 0.7, 0.85, 0.95]:
            for w_gj in [0.0, 0.5, 1.0, 2.0]:
                P = self._P(alpha, w_gj)
                sc, dv, sg = [], [], []
                for s, r, dff in train_pairs:
                    v = self.predict_raw(P, s, r)
                    if v is None:
                        continue
                    sc.append(v); dv.append(dff); sg.append(meas_sign(dff))
                if len(sc) < 20:
                    continue
                sc = np.array(sc); dv = np.array(dv); sg = np.array(sg)
                thr = fit_sign_threshold(sc, sg)
                pred = np.where(np.abs(sc) > thr, np.sign(sc), 0).astype(int)
                acc = (pred == sg).mean()
                rho = spearmanr(np.abs(sc), np.abs(dv)).correlation
                rho = rho if (rho is not None and np.isfinite(rho)) else 0.0
                obj = 0.5 * acc + 0.5 * rho
                if obj > best[0]:
                    best = (obj, (alpha, w_gj, thr))
        self.alpha, self.w_gj, self.thr = best[1]
        return self

    def freeze(self, path):
        with open(path, "wb") as f:
            pickle.dump({"names": self.names, "chem": self.chem, "gap": self.gap,
                         "alpha": self.alpha, "w_gj": self.w_gj, "thr": self.thr}, f)

    @staticmethod
    def load(path):
        with open(path, "rb") as f:
            d = pickle.load(f)
        t = ConnectomeTwin(d["names"], d["chem"], d["gap"])
        t.alpha, t.w_gj, t.thr = d["alpha"], d["w_gj"], d["thr"]
        return t

    def P_frozen(self):
        return self._P(self.alpha, self.w_gj)


# --------------------------------------------------------------------- main pipeline
def run():
    t0 = time.time()
    rng = np.random.default_rng(SEED)
    pooled = load_pooled()

    names, chem, gap = cc.load_cook()
    cook_set = set(names)

    # stim identities with >=1 resolvable response; restrict to Cook-named for modeling
    stim_ids = sorted({s for (s, r) in pooled})
    stim_meta = {}
    for s in stim_ids:
        rs = [(r, pooled[(s, r)]) for (ss, r) in pooled if ss == s]
        n_an = max((v["n_animals"] for r, v in rs), default=0)
        stim_meta[s] = {"n_resp": len(rs), "n_animals_max": n_an,
                        "in_cook": s in cook_set}

    # eligible stim identities for the held-out test: in Cook, enough Cook response
    # neurons, estimable (prefer >=2 animals)
    def cook_resps(s):
        return [(r, pooled[(s, r)]) for (ss, r) in pooled
                if ss == s and r in cook_set]

    eligible = [s for s in stim_ids if s in cook_set
                and len(cook_resps(s)) >= MIN_RESP_PER_STIM]
    eligible_2an = [s for s in eligible if stim_meta[s]["n_animals_max"] >= MIN_ANIMALS_HOLDOUT]

    # ------- GATE-4: signal-propagation atlas reproduction (anatomy vs function) ------
    # functional connectivity = |pooled DF/F| for observed Cook-named pairs;
    # anatomical = Cook direct synapse count (chem+gap). Spearman over observed pairs.
    W_anat = chem + gap
    aidx = {n: i for i, n in enumerate(names)}
    fun, ana, direct_present = [], [], []
    for (s, r), v in pooled.items():
        if s in aidx and r in aidx:
            fun.append(abs(v["dff"]))
            ana.append(W_anat[aidx[s], aidx[r]])
    fun = np.array(fun); ana = np.array(ana)
    atlas_rho = spearmanr(ana, fun).correlation
    # does a direct anatomical connection raise the chance of a functional response?
    has_syn = ana > 0
    frac_resp_conn = float((fun[has_syn] > SIGN_THR_MEAS).mean()) if has_syn.any() else np.nan
    frac_resp_unconn = float((fun[~has_syn] > SIGN_THR_MEAS).mean()) if (~has_syn).any() else np.nan
    atlas = {
        "n_pooled_pairs": int(len(pooled)),
        "n_cook_pairs": int(len(fun)),
        "anatomy_function_spearman": float(atlas_rho),
        "frac_responding_when_anat_connected": frac_resp_conn,
        "frac_responding_when_not_anat_connected": frac_resp_unconn,
        "median_abs_dff": float(np.median(np.abs([v["dff"] for v in pooled.values()]))),
        "dff_p90_abs": float(np.quantile(np.abs([v["dff"] for v in pooled.values()]), 0.9)),
        "reproduces_randi_weak_anatomy": bool(0.0 < atlas_rho < 0.5
                                              and frac_resp_conn > frac_resp_unconn),
    }

    # --------------------------- held-out IDENTITY split (whole identities) ----------
    pool_for_holdout = sorted(eligible_2an) if len(eligible_2an) >= 10 else sorted(eligible)
    rng.shuffle(pool_for_holdout)
    n_hold = max(1, int(round(HOLDOUT_FRAC * len(pool_for_holdout))))
    held = sorted(pool_for_holdout[:n_hold])
    train_ids = sorted(set(eligible) - set(held))

    # TRAINING pairs (Cook-named), never touching held identities
    train_pairs = [(s, r, pooled[(s, r)]["dff"])
                   for s in train_ids for (r, v) in cook_resps(s)]

    # ------------------------------ fit + FREEZE the twin ----------------------------
    twin = ConnectomeTwin(names, chem, gap).fit(train_pairs)
    twin.freeze(FROZEN)
    twin_reloaded = ConnectomeTwin.load(FROZEN)          # serialize + reload, NO refit
    P = twin_reloaded.P_frozen()

    # randomized null: degree-preserving shuffle, same pipeline, params refit on TRAIN
    rng_null = np.random.default_rng(SEED + 1)
    chem_s, gap_s = cc.degree_preserving_shuffle(chem, gap, rng_null)
    null = ConnectomeTwin(names, chem_s, gap_s).fit(train_pairs)
    P_null = null.P_frozen()

    # ---------------------------- non-connectomic baselines --------------------------
    # (iii) stimulus-only: per response-neuron grand mean over TRAINING
    stimonly = {}
    tmp = {}
    for s, r, dff in train_pairs:
        tmp.setdefault(r, []).append(dff)
    for r, a in tmp.items():
        stimonly[r] = float(np.mean(a))
    # (ii) cell-class: per (class(s), r) training mean
    cls = {}
    for s, r, dff in train_pairs:
        cls.setdefault((neuron_class(s), r), []).append(dff)
    cls = {k: float(np.mean(v)) for k, v in cls.items()}
    grand = float(np.mean([d for _, _, d in train_pairs]))
    # (iv) empirical response-library: match withheld s to most similar TRAIN stim by
    # Cook out-connectivity cosine (anatomical similarity, no held-out functional data)
    outvec = (chem > 0).astype(float) + (gap > 0).astype(float)
    def sim_profile(a, b):
        if a not in aidx or b not in aidx:
            return -1
        u, w = outvec[aidx[a]], outvec[aidx[b]]
        nu, nw = np.linalg.norm(u), np.linalg.norm(w)
        if nu == 0 or nw == 0:
            return -1
        return float(u @ w / (nu * nw))
    train_resp = {s: {r: pooled[(s, r)]["dff"] for (r, v) in cook_resps(s)} for s in train_ids}
    # precompute most-similar OTHER training stim per candidate query (exclude self so
    # calibration matches the held-out regime where the query identity is absent)
    _lib_match = {}
    def lib_match(s):
        if s in _lib_match:
            return _lib_match[s]
        best, bs = None, -1
        for st in train_ids:
            if st == s:
                continue
            sm = sim_profile(s, st)
            if sm > bs:
                bs, best = sm, st
        _lib_match[s] = best
        return best
    # (v) fitted statistical: regress |dff| on generic node features (no specific wiring)
    indeg = (chem > 0).sum(0) + (gap > 0).sum(0)
    outdeg = (chem > 0).sum(1) + (gap > 0).sum(1)
    syn_in = (chem + gap).sum(0)
    Xtr, ytr, ytr_sign = [], [], []
    for s, r, dff in train_pairs:
        Xtr.append([outdeg[aidx[s]], indeg[aidx[r]], np.log1p(syn_in[aidx[r]])])
        ytr.append(abs(dff)); ytr_sign.append(meas_sign(dff))
    Xtr = np.array(Xtr); ytr = np.array(ytr)
    Xd = np.column_stack([Xtr, np.ones(len(Xtr))])
    coef, *_ = np.linalg.lstsq(Xd, ytr, rcond=None)      # magnitude regression
    stat_sign_bias = int(round(np.mean(ytr_sign)))       # near chance; honest

    # calibrate baseline sign thresholds on TRAINING (one scalar each, no leakage)
    def train_scores(model):
        sc, sg = [], []
        for s, r, dff in train_pairs:
            v = model(s, r)
            if v is None:
                continue
            sc.append(v); sg.append(meas_sign(dff))
        return np.array(sc), np.array(sg)

    def m_stimonly(s, r):
        return stimonly.get(r, grand)
    def m_class(s, r):
        return cls.get((neuron_class(s), r), stimonly.get(r, grand))
    def m_lib(s, r):
        best = lib_match(s)
        if best is None:
            return 0.0
        return train_resp[best].get(r, 0.0)
    def m_stat(s, r):
        if s not in aidx or r not in aidx:
            return 0.0
        x = np.array([outdeg[aidx[s]], indeg[aidx[r]], np.log1p(syn_in[aidx[r]]), 1.0])
        mag = float(x @ coef)
        return (stat_sign_bias if stat_sign_bias != 0 else 1) * abs(mag)
    def m_twin(s, r):
        return twin_reloaded.predict_raw(P, s, r)
    def m_null(s, r):
        return null.predict_raw(P_null, s, r)

    models = {"twin": m_twin, "randomized_null": m_null, "empirical_library": m_lib,
              "stimulus_only": m_stimonly, "cell_class": m_class, "fitted_statistical": m_stat}
    thresholds = {}
    for name, mdl in models.items():
        sc, sg = train_scores(mdl)
        thresholds[name] = fit_sign_threshold(sc, sg) if len(sc) > 10 else 0.0
    thresholds["twin"] = twin_reloaded.thr   # twin uses its own frozen threshold

    # ------------------------------ score held-out identities ------------------------
    per_model = {m: {"sign": [], "rho": [], "ids": []} for m in models}
    scored_ids = []
    for s in held:
        rs = cook_resps(s)
        if len(rs) < MIN_RESP_PER_STIM:
            continue
        resp_names = [r for r, v in rs]
        meas = np.array([v["dff"] for r, v in rs])
        scored_ids.append(s)
        for name, mdl in models.items():
            pred = np.array([(mdl(s, r) if mdl(s, r) is not None else 0.0) for r in resp_names])
            sa, rho = score_identity(pred, meas, thresholds[name])
            per_model[name]["sign"].append(sa)
            per_model[name]["rho"].append(rho)
            per_model[name]["ids"].append(s)

    # bootstrap CIs over withheld identities
    def boot_ci(vals, nboot=2000):
        vals = np.array([v for v in vals if np.isfinite(v)])
        if len(vals) == 0:
            return (np.nan, np.nan, np.nan)
        idx = rng.integers(0, len(vals), size=(nboot, len(vals)))
        bs = vals[idx].mean(1)
        return float(vals.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))

    summary = {}
    for name in models:
        sm, sl, su = boot_ci(per_model[name]["sign"])
        rm, rl, ru = boot_ci(per_model[name]["rho"])
        summary[name] = {"sign_acc_mean": sm, "sign_acc_ci": [sl, su],
                         "amp_spearman_mean": rm, "amp_spearman_ci": [rl, ru],
                         "n_scored": int(np.isfinite(per_model[name]["rho"]).sum())}

    # paired decisive comparisons (bootstrap on per-identity differences)
    def paired_diff(a, b, key):
        va = np.array(per_model[a][key]); vb = np.array(per_model[b][key])
        m = np.isfinite(va) & np.isfinite(vb)
        va, vb = va[m], vb[m]
        d = va - vb
        if len(d) == 0:
            return None
        idx = rng.integers(0, len(d), size=(5000, len(d)))
        bs = d[idx].mean(1)
        return {"delta_mean": float(d.mean()), "ci": [float(np.percentile(bs, 2.5)),
                float(np.percentile(bs, 97.5))], "beats": bool(np.percentile(bs, 2.5) > 0)}

    decisive = {
        "twin_vs_empirical_library_sign": paired_diff("twin", "empirical_library", "sign"),
        "twin_vs_empirical_library_amp": paired_diff("twin", "empirical_library", "rho"),
        "twin_vs_stimulus_only_sign": paired_diff("twin", "stimulus_only", "sign"),
        "twin_vs_stimulus_only_amp": paired_diff("twin", "stimulus_only", "rho"),
        "twin_vs_randomized_null_sign": paired_diff("twin", "randomized_null", "sign"),
        "twin_vs_randomized_null_amp": paired_diff("twin", "randomized_null", "rho"),
    }

    # falsification verdicts (registered)
    def beats(cmp):
        return bool(cmp and cmp["beats"])
    beats_lib = beats(decisive["twin_vs_empirical_library_sign"]) or \
                beats(decisive["twin_vs_empirical_library_amp"])
    beats_stim = beats(decisive["twin_vs_stimulus_only_sign"]) or \
                 beats(decisive["twin_vs_stimulus_only_amp"])
    connectome_adds = beats(decisive["twin_vs_randomized_null_sign"]) or \
                      beats(decisive["twin_vs_randomized_null_amp"])

    result = {
        "experiment": "EXP-CELEGANS01",
        "title": "C. elegans held-out-intervention causal twin (DANDI 001075, Randi/Leifer 2023)",
        "date": "2026-11-18",
        "prd": "docs/PRD_CAUSAL_TWIN.md (Flagship A)",
        "qualification": "experiments/EXP-CELEGANS00/celegans_qual.json",
        "evidence_class": "held_out_causal_biological_prediction",
        "seed": SEED,
        "runtime_sec": round(time.time() - t0, 1),
        "honesty": {
            "evidence_ceiling": "held-out CAUSAL biological prediction of calcium responses to stims of WITHHELD neuron identities",
            "not": ["mind-upload", "memory/identity recovery", "single-synapse-weight recovery",
                    "recovered biological wiring (a fitted model != biological wiring)"],
            "caveats": ["calcium != spikes (GCaMP observation model; fine timing blurred)",
                        "across-animal pooling by identity != same individual",
                        "Cook 2019 = generic cross-individual reference connectome (LABELED substitution)",
                        "stim may co-activate neighbors", "no behavioral/neuromodulatory state recorded"],
        },
        "data": {"dandiset": ext.DANDISET, "version": ext.VERSION, "license": "CC-BY-4.0",
                 "pii": "none (worm)", "access": "bounded remfile/h5py partial reads; NO bulk download; raw ~4TB imaging never fetched",
                 "n_segmentation_files_used": None},
        "observation_model": {"metric": "DF/F = (post-stim-offset mean F - pre-stim baseline F0)/F0",
                              "baseline_s": ext.BASELINE_S, "response_s": ext.RESP_S,
                              "confidence_threshold": CONF_THR, "sign_thr_dff": SIGN_THR_MEAS,
                              "onset": "time to half-peak |DF/F| within response window (calcium-limited, secondary)"},
        "dataset_stats": {
            "n_pooled_identity_pairs": int(len(pooled)),
            "n_distinct_stim_identities": int(len(stim_ids)),
            "n_stim_identities_in_cook": int(sum(1 for s in stim_ids if s in cook_set)),
            "n_eligible_stim_identities": int(len(eligible)),
            "n_eligible_ge2_animals": int(len(eligible_2an)),
        },
        "gate4_atlas_reproduction": atlas,
        "holdout": {"unit": "whole stimulated-neuron IDENTITY",
                    "frac": HOLDOUT_FRAC, "n_train_identities": len(train_ids),
                    "n_held_identities": len(held), "held_identities": held,
                    "n_scored": len(scored_ids), "scored_identities": scored_ids,
                    "min_resp_per_stim": MIN_RESP_PER_STIM},
        "frozen_model": {"alpha": twin.alpha, "w_gj": twin.w_gj, "sign_threshold": twin.thr,
                         "serialized": os.path.relpath(FROZEN, HERE),
                         "reloaded_no_refit": True,
                         "frozen_bytes": os.path.getsize(FROZEN)},
        "scores": summary,
        "decisive_comparisons": decisive,
        "verdicts": {
            "twin_beats_empirical_library": beats_lib,
            "twin_beats_stimulus_only": beats_stim,
            "connectome_adds_predictive_info_over_randomized_null": connectome_adds,
            "falsified_as_causal_twin": bool(not (beats_lib and beats_stim)),
            "interpretation": None,
        },
        "leakage_guards": {
            "held_identities_excluded_from_training": True,
            "held_identities_excluded_from_model_selection": True,
            "held_identities_excluded_from_normalization_and_thresholds": True,
            "frozen_serialized_and_reloaded_no_refit": True,
            "no_bulk_data_committed": True,
        },
    }
    # count distinct files actually used
    prov_p = os.path.join(HERE, "cache", "provenance.json")
    if os.path.exists(prov_p):
        with open(prov_p) as f:
            prov = json.load(f)
        result["data"]["n_segmentation_files_used"] = sum(1 for x in prov["files"] if x["n_rows"] > 0)

    # interpretation string (report the result straight, incl. negatives)
    tw = summary["twin"]; lib = summary["empirical_library"]; so = summary["stimulus_only"]
    result["verdicts"]["interpretation"] = (
        f"Twin amp-Spearman={tw['amp_spearman_mean']:.3f} CI{tw['amp_spearman_ci']}, "
        f"sign-acc={tw['sign_acc_mean']:.3f}. Empirical-library amp={lib['amp_spearman_mean']:.3f}, "
        f"stimulus-only amp={so['amp_spearman_mean']:.3f}. "
        f"connectome_adds_info={connectome_adds}, beats_library={beats_lib}, beats_stimulus_only={beats_stim}."
    )

    with open(RESULT, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps({k: result[k] for k in ["gate4_atlas_reproduction", "scores",
          "decisive_comparisons", "verdicts", "holdout"]}, indent=2))
    print("runtime_sec", result["runtime_sec"])
    return result


if __name__ == "__main__":
    run()
