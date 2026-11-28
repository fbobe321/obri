"""EXP-CELEGANS02 — Does the Bentley 2016 EXTRASYNAPTIC (monoamine + neuropeptide)
connectome, added as a second structural prior, close the gap to the stimulus-only
baseline on held-out amplitude-rank? (CAUSAL-TWIN Flagship A follow-up to EXP-CELEGANS01.)

CELEGANS01 found the LINEAR synaptic connectome-propagation twin `P=(I-alphaA)^-1 - I`
is FALSIFIED as a causal twin (loses to stimulus-only on held-out amplitude-rank, n=29),
though it beats a degree-preserving synaptic null. Registered interpretation (and
Randi/Leifer 2023): the gap is dominated by extrasynaptic / neuromodulatory / intrinsic
signalling a synaptic wiring diagram omits. CELEGANS02 tests that directly by augmenting
the twin with the Bentley 2016 wireless (monoamine + neuropeptide) networks.

REUSE (apples-to-apples; no new split):
  - CELEGANS01's pooled cache `../EXP-CELEGANS01/cache/trials.npz` (read-only).
  - CELEGANS01's EXACT committed held-out identity set from result_celegans01.json
    (the same 29), same training complement, same seed=0. We do NOT redraw the split.
  - CELEGANS01's calcium observation model, primary metric (per-withheld-identity
    response-sign accuracy + amplitude Spearman), bootstrap CIs over held identities.

Augmented twin: A_total = A_syn(signed, w_gj) + w_ma*A_monoamine + w_np*A_neuropeptide.
Monoamine/neuropeptide layers are BINARY, EXPRESSION-PREDICTED, and (sign unmeasured)
treated as UNSIGNED positive modulatory magnitude. Fit (alpha, w_gj, w_ma, w_np) + sign
threshold on TRAINING pairs ONLY; FREEZE + serialize; reload with NO refit; predict held.

REGISTERED FALSIFICATION (stated BEFORE running):
  "extrasynaptic adds causal info" is supported ONLY if the augmented twin beats BOTH the
  synaptic-only twin AND the extrasynaptic-randomized-null ensemble (CI-separated) on
  held-out amplitude-rank. "closes the gap to stimulus-only" requires the augmented twin to
  reach/exceed stimulus-only (CI). If it does none of these, that is an informative
  NEGATIVE (extrasynaptic structure as currently mapped does not recover the missing causal
  variable either) — reported straight, exactly like CELEGANS01.

Deterministic. Bounded. calcium != spikes. Across-animal pooling != same individual.
Bentley 2016 = expression-predicted, LABELED prior; NOT measured connectivity/weights,
NOT recovered wiring, NOT memory/identity. Negatives preserved.

Usage:  .venv/bin/python experiments/EXP-CELEGANS02/exp_celegans02.py
        add --nulls N to change the extrasynaptic-null ensemble size (default 50).
"""
import os, sys, json, time, pickle
import numpy as np
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
C01 = os.path.join(os.path.dirname(HERE), "EXP-CELEGANS01")
sys.path.insert(0, HERE)
sys.path.insert(0, C01)
import celegans_connectome as cc            # from EXP-CELEGANS01 (read-only)
import exp_celegans01 as c01                 # from EXP-CELEGANS01 (read-only; run() guarded by __main__)
import celegans02_extrasyn as es

SEED = 0
MIN_RESP_PER_STIM = c01.MIN_RESP_PER_STIM    # 5 — same as CELEGANS01
RESULT = os.path.join(HERE, "result_celegans02.json")
CACHE = os.path.join(HERE, "cache")
FROZEN = os.path.join(CACHE, "frozen_augmented_twin.pkl")

# Grids: alpha + w_gj are CELEGANS01's EXACT grid (so w_ma=w_np=0 reproduces its twin);
# extrasynaptic layer weights are added on top.
ALPHA_GRID = [0.3, 0.5, 0.7, 0.85, 0.95]
WGJ_GRID = [0.0, 0.5, 1.0, 2.0]
WMA_GRID = [0.0, 0.5, 1.0, 2.0]
WNP_GRID = [0.0, 0.5, 1.0, 2.0]


# ----------------------------------------------------------------- augmented twin
class AugmentedTwin:
    """Connectome-constrained calcium-propagation twin with an added EXPRESSION-PREDICTED
    extrasynaptic (monoamine + neuropeptide) structural prior. Vectorised grid fit on
    TRAINING pairs only; freeze; serialise. Setting w_ma=w_np=0 reduces EXACTLY to the
    CELEGANS01 synaptic-only twin (same alpha/w_gj grid), enabling an apples-to-apples
    'does extrasynaptic ADD?' test within one run."""

    def __init__(self, names, chem, gap, MA, NP):
        self.names = names
        self.idx = {n: i for i, n in enumerate(names)}
        self.chem = chem; self.gap = gap
        self.MA = MA; self.NP = NP
        self.alpha = self.w_gj = self.w_ma = self.w_np = self.thr = None

    def _P(self, alpha, w_gj, w_ma, w_np):
        W = cc.signed_weight(self.names, self.chem, self.gap, w_gj) \
            + w_ma * self.MA + w_np * self.NP
        return cc.propagate(W, alpha)

    def fit(self, si, ri, dff, msign, restrict_synaptic_only=False):
        """si, ri: int index arrays (stim, resp) into names for TRAINING pairs; dff, msign:
        measured amplitude + 3-class sign. Grid-search to maximise training
        (sign_acc + amp_spearman)/2 — IDENTICAL objective to CELEGANS01."""
        wma_grid = [0.0] if restrict_synaptic_only else WMA_GRID
        wnp_grid = [0.0] if restrict_synaptic_only else WNP_GRID
        best = (-1e9, None)
        adff = np.abs(dff)
        for alpha in ALPHA_GRID:
            for w_gj in WGJ_GRID:
                for w_ma in wma_grid:
                    for w_np in wnp_grid:
                        P = self._P(alpha, w_gj, w_ma, w_np)
                        sc = P[si, ri]
                        thr = c01.fit_sign_threshold(sc, msign)
                        pred = np.where(np.abs(sc) > thr, np.sign(sc), 0).astype(int)
                        acc = float((pred == msign).mean())
                        rho = spearmanr(np.abs(sc), adff).correlation
                        rho = rho if (rho is not None and np.isfinite(rho)) else 0.0
                        obj = 0.5 * acc + 0.5 * rho
                        if obj > best[0]:
                            best = (obj, (alpha, w_gj, w_ma, w_np, thr))
        self.alpha, self.w_gj, self.w_ma, self.w_np, self.thr = best[1]
        return self

    def predict_raw(self, P, s, r):
        if s not in self.idx or r not in self.idx:
            return None
        return float(P[self.idx[s], self.idx[r]])

    def P_frozen(self):
        return self._P(self.alpha, self.w_gj, self.w_ma, self.w_np)

    def freeze(self, path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            pickle.dump({"names": self.names, "chem": self.chem, "gap": self.gap,
                         "MA": self.MA, "NP": self.NP, "alpha": self.alpha,
                         "w_gj": self.w_gj, "w_ma": self.w_ma, "w_np": self.w_np,
                         "thr": self.thr}, f)

    @staticmethod
    def load(path):
        with open(path, "rb") as f:
            d = pickle.load(f)
        t = AugmentedTwin(d["names"], d["chem"], d["gap"], d["MA"], d["NP"])
        t.alpha, t.w_gj, t.w_ma, t.w_np, t.thr = \
            d["alpha"], d["w_gj"], d["w_ma"], d["w_np"], d["thr"]
        return t


# --------------------------------------------------------------------------- run
def run(n_nulls=50):
    t0 = time.time()
    rng = np.random.default_rng(SEED)

    # ---- reuse CELEGANS01 pooled cache (read-only) + exact committed held split ----
    c01_result = json.load(open(os.path.join(C01, "result_celegans01.json")))
    held = sorted(c01_result["holdout"]["held_identities"])
    held_set = set(held)
    pooled = c01.load_pooled()                      # reads ../EXP-CELEGANS01/cache/trials.npz
    names, chem, gap = cc.load_cook()
    cook_set = set(names)

    def cook_resps(s):
        return [(r, pooled[(s, r)]) for (ss, r) in pooled if ss == s and r in cook_set]

    stim_ids = sorted({s for (s, r) in pooled})
    eligible = [s for s in stim_ids if s in cook_set and len(cook_resps(s)) >= MIN_RESP_PER_STIM]
    train_ids = sorted(set(eligible) - held_set)    # EXACT complement of the committed held set

    # hard leakage gate: held must be a subset of eligible, and disjoint from train
    assert held_set.issubset(set(eligible)), "committed held identity not eligible under reused cache"
    assert held_set.isdisjoint(set(train_ids)), "held leaked into training identities"

    # ---- Bentley 2016 extrasynaptic layers, name-indexed onto Cook `names` ----
    MA, NP, es_meta = es.load_bentley(names)
    cov_held = es.coverage_for_identities(es_meta, held)
    cov_train = es.coverage_for_identities(es_meta, train_ids)

    # ---- training pairs (Cook-named), never touching held identities ----
    train_pairs = [(s, r, pooled[(s, r)]["dff"])
                   for s in train_ids for (r, v) in cook_resps(s)]
    idx = {n: i for i, n in enumerate(names)}
    si = np.array([idx[s] for s, r, d in train_pairs])
    ri = np.array([idx[r] for s, r, d in train_pairs])
    dff_tr = np.array([d for s, r, d in train_pairs])
    msign_tr = np.array([c01.meas_sign(d) for d in dff_tr])

    # ---- fit + FREEZE the augmented twin (serialize + reload, NO refit) ----
    aug = AugmentedTwin(names, chem, gap, MA, NP).fit(si, ri, dff_tr, msign_tr)
    aug.freeze(FROZEN)
    aug = AugmentedTwin.load(FROZEN)                # reload with no refit
    P_aug = aug.P_frozen()

    # ---- synaptic-only twin (w_ma=w_np=0): reproduces CELEGANS01's twin, same grid ----
    syn = AugmentedTwin(names, chem, gap, MA, NP).fit(si, ri, dff_tr, msign_tr,
                                                      restrict_synaptic_only=True)
    P_syn = syn.P_frozen()

    # ---- synaptic degree-null (kept as in CELEGANS01) ----
    rng_sn = np.random.default_rng(SEED + 1)
    chem_s, gap_s = cc.degree_preserving_shuffle(chem, gap, rng_sn)
    synnull = AugmentedTwin(names, chem_s, gap_s, MA, NP).fit(si, ri, dff_tr, msign_tr,
                                                              restrict_synaptic_only=True)
    P_synnull = synnull.P_frozen()

    # ---- stimulus-only baseline (per response-neuron grand mean over TRAINING) ----
    tmp = {}
    for s, r, d in train_pairs:
        tmp.setdefault(r, []).append(d)
    stimonly = {r: float(np.mean(a)) for r, a in tmp.items()}
    grand = float(np.mean(dff_tr))

    # ---- scoring on held identities ----
    def m_aug(s, r):  return aug.predict_raw(P_aug, s, r)
    def m_syn(s, r):  return syn.predict_raw(P_syn, s, r)
    def m_synnull(s, r): return synnull.predict_raw(P_synnull, s, r)
    def m_stim(s, r): return stimonly.get(r, grand)

    models = {"augmented_twin": m_aug, "synaptic_only_twin": m_syn,
              "stimulus_only": m_stim, "synaptic_degree_null": m_synnull}

    # calibrate each baseline's sign threshold on TRAINING only (no leakage)
    def train_sign_thr(mdl):
        sc = []
        for j in range(len(train_pairs)):
            s, r, d = train_pairs[j]
            v = mdl(s, r)
            sc.append(v if v is not None else 0.0)
        return c01.fit_sign_threshold(np.array(sc), msign_tr)
    thresholds = {name: train_sign_thr(mdl) for name, mdl in models.items()}
    thresholds["augmented_twin"] = aug.thr
    thresholds["synaptic_only_twin"] = syn.thr
    thresholds["synaptic_degree_null"] = synnull.thr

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
            sa, rho = c01.score_identity(pred, meas, thresholds[name])
            per_model[name]["sign"].append(sa)
            per_model[name]["rho"].append(rho)
            per_model[name]["ids"].append(s)

    def boot_ci(vals, nboot=2000):
        vals = np.array([v for v in vals if np.isfinite(v)])
        if len(vals) == 0:
            return (np.nan, np.nan, np.nan)
        bi = rng.integers(0, len(vals), size=(nboot, len(vals)))
        bs = vals[bi].mean(1)
        return float(vals.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))

    summary = {}
    for name in models:
        sm, sl, su = boot_ci(per_model[name]["sign"])
        rm, rl, ru = boot_ci(per_model[name]["rho"])
        summary[name] = {"sign_acc_mean": sm, "sign_acc_ci": [sl, su],
                         "amp_spearman_mean": rm, "amp_spearman_ci": [rl, ru],
                         "n_scored": int(np.isfinite(per_model[name]["rho"]).sum())}

    # ---- paired decisive comparisons (bootstrap over per-identity differences) ----
    def paired_diff(a, b, key):
        va = np.array(per_model[a][key]); vb = np.array(per_model[b][key])
        m = np.isfinite(va) & np.isfinite(vb)
        va, vb = va[m], vb[m]
        d = va - vb
        if len(d) == 0:
            return None
        bi = rng.integers(0, len(d), size=(5000, len(d)))
        bs = d[bi].mean(1)
        return {"delta_mean": float(d.mean()),
                "ci": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
                "beats": bool(np.percentile(bs, 2.5) > 0)}

    decisive = {
        "augmented_vs_synaptic_only_amp": paired_diff("augmented_twin", "synaptic_only_twin", "rho"),
        "augmented_vs_synaptic_only_sign": paired_diff("augmented_twin", "synaptic_only_twin", "sign"),
        "augmented_vs_stimulus_only_amp": paired_diff("augmented_twin", "stimulus_only", "rho"),
        "augmented_vs_stimulus_only_sign": paired_diff("augmented_twin", "stimulus_only", "sign"),
        "augmented_vs_synaptic_degree_null_amp": paired_diff("augmented_twin", "synaptic_degree_null", "rho"),
    }

    # ---- extrasynaptic-randomized NULL ENSEMBLE (>=50 degree-preserving shuffles of the
    #      monoamine+neuropeptide layers; synaptic backbone fixed; full refit each draw) ----
    aug_amp = summary["augmented_twin"]["amp_spearman_mean"]
    null_amps = []
    rng_es = np.random.default_rng(SEED + 1000)
    for k in range(n_nulls):
        MA_s = es.degree_preserving_shuffle_directed(MA, rng_es)
        NP_s = es.degree_preserving_shuffle_directed(NP, rng_es)
        tw = AugmentedTwin(names, chem, gap, MA_s, NP_s).fit(si, ri, dff_tr, msign_tr)
        P = tw.P_frozen()
        rhos = []
        for s in scored_ids:
            rs = cook_resps(s)
            pred = np.array([tw.predict_raw(P, s, r) or 0.0 for r, v in rs])
            meas = np.array([v["dff"] for r, v in rs])
            _, rho = c01.score_identity(pred, meas, tw.thr)
            if np.isfinite(rho):
                rhos.append(rho)
        null_amps.append(float(np.mean(rhos)) if rhos else np.nan)
    null_amps = np.array([a for a in null_amps if np.isfinite(a)])
    n_ge = int((null_amps >= aug_amp).sum())
    p_ens = (n_ge + 1) / (len(null_amps) + 1)
    null_ensemble = {
        "n_shuffles": int(len(null_amps)),
        "shuffle": "degree-preserving directed double-edge swap of BOTH monoamine & neuropeptide layers; synaptic backbone fixed; full (alpha,w_gj,w_ma,w_np,thr) refit on TRAIN each draw",
        "augmented_amp_spearman": aug_amp,
        "null_amp_max": float(np.max(null_amps)) if len(null_amps) else None,
        "null_amp_mean": float(np.mean(null_amps)) if len(null_amps) else None,
        "nulls_ge_augmented": n_ge,
        "p_approx": float(p_ens),
        "extrasynaptic_beats_null_ensemble": bool(n_ge == 0),
    }

    # ---- registered falsification verdicts (applied straight) ----
    def beats(cmp):
        return bool(cmp and cmp["beats"])
    adds_over_synaptic = beats(decisive["augmented_vs_synaptic_only_amp"])
    beats_null_ensemble = null_ensemble["extrasynaptic_beats_null_ensemble"]
    extrasyn_adds_info = bool(adds_over_synaptic and beats_null_ensemble)
    # "closes the gap": augmented genuinely reaches/exceeds stimulus-only. This is judged on the
    # PAIRED decisive difference (point estimate / beats), NOT on marginal-CI overlap -- CI overlap
    # with a point estimate far below stim-only (0.074 << 0.129) is NOT "reaching" the baseline.
    augmented_loses_to_stim = bool(
        decisive["augmented_vs_stimulus_only_amp"]["ci"][1] < 0)  # upper CI of (aug-stim) < 0
    reaches_stim = bool(decisive["augmented_vs_stimulus_only_amp"]["delta_mean"] >= 0
                        or beats(decisive["augmented_vs_stimulus_only_amp"]))
    closes_gap = bool(not augmented_loses_to_stim and reaches_stim)

    result = {
        "experiment": "EXP-CELEGANS02",
        "title": "C. elegans extrasynaptic-augmented causal twin — does the Bentley 2016 wireless (monoamine+neuropeptide) connectome close the gap to stimulus-only on held-out amplitude-rank?",
        "date": "2026-11-18",
        "prd": "docs/PRD_CAUSAL_TWIN.md (Flagship A follow-up)",
        "parent_experiment": "EXP-CELEGANS01",
        "evidence_class": "held_out_causal_biological_prediction",
        "seed": SEED,
        "runtime_sec": round(time.time() - t0, 1),
        "reuse": {
            "pooled_cache": "experiments/EXP-CELEGANS01/cache/trials.npz (READ-ONLY)",
            "held_split": "EXACT committed held_identities from result_celegans01.json (not redrawn)",
            "n_held_identities": len(held), "held_identities": held,
            "n_train_identities": len(train_ids),
            "held_train_disjoint": bool(held_set.isdisjoint(set(train_ids))),
            "same_metric_and_observation_model_as_celegans01": True,
        },
        "extrasynaptic_prior": es_meta_public(es_meta),
        "extrasynaptic_coverage": {"held": cov_held, "train": cov_train},
        "frozen_model": {
            "alpha": aug.alpha, "w_gj": aug.w_gj, "w_ma": aug.w_ma, "w_np": aug.w_np,
            "sign_threshold": aug.thr,
            "serialized": os.path.relpath(FROZEN, HERE),
            "reloaded_no_refit": True, "frozen_bytes": os.path.getsize(FROZEN),
            "synaptic_only_twin": {"alpha": syn.alpha, "w_gj": syn.w_gj,
                                   "w_ma": syn.w_ma, "w_np": syn.w_np},
        },
        "scores": summary,
        "decisive_comparisons": decisive,
        "extrasynaptic_null_ensemble": null_ensemble,
        "holdout": {"unit": "whole stimulated-neuron IDENTITY", "n_held_identities": len(held),
                    "n_scored": len(scored_ids), "scored_identities": scored_ids,
                    "min_resp_per_stim": MIN_RESP_PER_STIM},
        "verdicts": {
            "augmented_beats_synaptic_only_amp": adds_over_synaptic,
            "augmented_beats_extrasynaptic_null_ensemble": beats_null_ensemble,
            "extrasynaptic_adds_causal_info": extrasyn_adds_info,
            "augmented_reaches_or_exceeds_stimulus_only": reaches_stim,
            "augmented_loses_to_stimulus_only_ci_separated": augmented_loses_to_stim,
            "closes_gap_to_stimulus_only": closes_gap,
            "interpretation": None,
        },
        "honesty": {
            "evidence_ceiling": "held-out CAUSAL biological prediction of calcium responses to stims of WITHHELD neuron identities",
            "extrasynaptic_prior_is": "EXPRESSION-PREDICTED wireless connectome (Bentley 2016; receptor+ligand gene coexpression) — a LABELED structural prior, NOT measured connectivity, NOT measured weights, NOT recovered wiring",
            "extrasynaptic_signs": "monoamine/neuropeptide signs are NOT measured; treated as UNSIGNED positive modulatory magnitude (honest default)",
            "not": ["mind-upload", "memory/identity recovery", "single-synapse-weight recovery",
                    "recovered biological wiring (a fitted model != biological wiring)"],
            "caveats": ["calcium != spikes (GCaMP observation model; fine timing blurred)",
                        "across-animal pooling by identity != same individual",
                        "Cook 2019 + Bentley 2016 = generic cross-individual references (LABELED substitution)",
                        "Bentley 2016 is expression-predicted, not measured connectivity",
                        "small-sample power: decisive test on n=29 withheld identities"],
        },
        "leakage_guards": {
            "held_identities_excluded_from_training": True,
            "held_identities_excluded_from_layer_weight_selection": True,
            "held_identities_excluded_from_normalization_and_thresholds": True,
            "frozen_serialized_and_reloaded_no_refit": True,
            "reused_committed_split_not_redrawn": True,
            "no_bulk_data_committed": True,
            "extrasynaptic_expression_predicted_not_measured": True,
        },
    }

    tw = summary["augmented_twin"]; syn_s = summary["synaptic_only_twin"]; so = summary["stimulus_only"]
    result["verdicts"]["interpretation"] = (
        f"Augmented (syn+extrasynaptic) twin amp-Spearman={tw['amp_spearman_mean']:.3f} "
        f"CI{[round(x,3) for x in tw['amp_spearman_ci']]} (n={summary['augmented_twin']['n_scored']}). "
        f"Synaptic-only twin amp={syn_s['amp_spearman_mean']:.3f}; stimulus-only amp={so['amp_spearman_mean']:.3f}. "
        f"adds_over_synaptic={adds_over_synaptic}, beats_extrasyn_null_ensemble={beats_null_ensemble} "
        f"(nulls>=aug={null_ensemble['nulls_ge_augmented']}/{null_ensemble['n_shuffles']}, p~{p_ens:.3f}); "
        f"extrasynaptic_adds_causal_info={extrasyn_adds_info}; closes_gap_to_stimulus_only={closes_gap}."
    )

    with open(RESULT, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps({k: result[k] for k in ["reuse", "extrasynaptic_coverage", "scores",
          "decisive_comparisons", "extrasynaptic_null_ensemble", "verdicts"]}, indent=2))
    print("runtime_sec", result["runtime_sec"])
    return result


def es_meta_public(meta):
    """Drop the private name-set helpers before serialising."""
    return {k: v for k, v in meta.items() if not k.startswith("_")}


if __name__ == "__main__":
    nn = 50
    if "--nulls" in sys.argv:
        nn = int(sys.argv[sys.argv.index("--nulls") + 1])
    run(n_nulls=nn)
