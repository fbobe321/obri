"""EXP-CELEGANS03-H5 — the H5 "models-too-simple" control for the biological
reconstruction gap analysis (BIO_RECONSTRUCTION_GAP.md §2/§5).

QUESTION. CELEGANS01 falsified a LINEAR connectome-propagation causal twin on held-out
stimulated-neuron identities (it lost to a stimulus-only baseline; amp-Spearman 0.074 vs
0.129). CELEGANS01/02 are explicitly scoped to the LINEAR model class. H5 asks: is that
failure a MODELS-TOO-SIMPLE artifact, or a genuine measurement/structure gap? i.e. does a
RICHER model class (nonlinear / saturating / multi-order, regularized) let the connectome
STRUCTURE beat the stimulus-only baseline where the linear model could not — on the SAME
data, SAME leakage-free held-out-intervention protocol, SAME baselines?

DESIGN (matched, leakage-free, capacity-controlled):
  * Same held-out-stimulated-IDENTITY protocol + same Cook-named response scoring +
    same amp-Spearman decisive metric as CELEGANS01. K-fold over identities (every
    eligible>=2-animal identity scored once held-out) for power; plus an exact
    reproduction on CELEGANS01's committed 29-identity split.
  * Baselines reproduced: stimulus_only (per-resp training mean) and the EXACT CELEGANS01
    linear ConnectomeTwin.
  * Richer models (regularized MLP, torch; weight decay + dropout + inner-validation early
    stopping; capacity reported + swept):
      - mlp_conn      : MLP on CONNECTOME-STRUCTURE features only (multi-order linear
                        propagation + direct/2-hop/3-hop + gap + NONLINEAR tanh saturating
                        propagation + node degree). NO functional/target feature.
      - mlp_stim      : MLP on target-responsiveness feature only (nonlinear transform of
                        stimulus_only) — controls for flexibility itself.
      - mlp_conn_stim : MLP on connectome + target-responsiveness.
  * DECISIVE verdicts (bootstrap CIs over held identities, paired):
      V1 (primary H5): does mlp_conn CI-beat stimulus_only on held-out amp-Spearman?
      V2 (isolate connectome): does mlp_conn_stim CI-beat mlp_stim? (connectome adds over
         target-responsiveness within a matched flexible model)
      V3: does mlp_conn CI-beat the LINEAR twin? (capacity extracts more from structure)
    YES on V1 -> H5 SUPPORTED (failure was partly model simplicity).
    NO -> H5 REFUTED as the explanation -> strengthens the real measurement/structure gap.

HONESTY. In-silico engineering-capacity test; NOT biological validity. A fitted model is
NOT recovered wiring / weights / memory. Cook 2019 = generic cross-individual reference
(labeled substitution). Calcium != spikes. A more flexible model that merely overfits is
not "better": all models compared at the identical held-out protocol; train-vs-held gap +
capacity sweep reported. Negatives preserved.

Usage: ../../.venv/bin/python exp_celegans03_h5.py   (OMP/MKL/OPENBLAS/NUMEXPR=2)
"""
import os, sys, json, time
import numpy as np

os.environ.setdefault("OMP_NUM_THREADS", "2")
os.environ.setdefault("MKL_NUM_THREADS", "2")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "2")
os.environ.setdefault("NUMEXPR_NUM_THREADS", "2")

import torch                                    # noqa: E402
torch.set_num_threads(2)
from scipy.stats import spearmanr              # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import features as F                            # noqa: E402

EXP01 = os.path.join(os.path.dirname(HERE), "EXP-CELEGANS01")
sys.path.insert(0, EXP01)
from exp_celegans01 import ConnectomeTwin, fit_sign_threshold  # noqa: E402  (exact linear twin)
import celegans_connectome as cc               # noqa: E402

SEED = 0
K_FOLDS = 5
RESULT = os.path.join(HERE, "result_celegans03_h5.json")


# ----------------------------------------------------------------------------- scoring
def score_identity(pred_scores, meas_dff, thr):
    """(sign_accuracy, amplitude_spearman) for one withheld identity. IDENTICAL to
    CELEGANS01.score_identity."""
    pred_scores = np.asarray(pred_scores, float)
    meas_dff = np.asarray(meas_dff, float)
    pred_sign = np.where(np.abs(pred_scores) > thr, np.sign(pred_scores), 0).astype(int)
    meas_s = np.array([F.meas_sign(x) for x in meas_dff])
    sign_acc = float((pred_sign == meas_s).mean())
    if np.std(np.abs(pred_scores)) < 1e-12 or np.std(np.abs(meas_dff)) < 1e-12:
        rho = np.nan
    else:
        rho = spearmanr(np.abs(pred_scores), np.abs(meas_dff)).correlation
    return sign_acc, (float(rho) if rho is not None and np.isfinite(rho) else np.nan)


def boot_ci(vals, rng, nboot=2000):
    vals = np.array([v for v in vals if np.isfinite(v)])
    if len(vals) == 0:
        return (np.nan, np.nan, np.nan)
    idx = rng.integers(0, len(vals), size=(nboot, len(vals)))
    bs = vals[idx].mean(1)
    return float(vals.mean()), float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))


def paired_diff(a_vals, b_vals, rng, nboot=5000):
    va, vb = np.array(a_vals), np.array(b_vals)
    m = np.isfinite(va) & np.isfinite(vb)
    va, vb = va[m], vb[m]
    d = va - vb
    if len(d) == 0:
        return None
    idx = rng.integers(0, len(d), size=(nboot, len(d)))
    bs = d[idx].mean(1)
    return {"delta_mean": float(d.mean()),
            "ci": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))],
            "n_paired": int(len(d)), "beats": bool(np.percentile(bs, 2.5) > 0)}


# --------------------------------------------------------------------------------- MLP
class MLP(torch.nn.Module):
    def __init__(self, d_in, hidden, p_drop=0.1):
        super().__init__()
        layers, prev = [], d_in
        for h in hidden:
            layers += [torch.nn.Linear(prev, h), torch.nn.ReLU(), torch.nn.Dropout(p_drop)]
            prev = h
        layers += [torch.nn.Linear(prev, 1)]
        self.net = torch.nn.Sequential(*layers)

    def forward(self, x):
        return self.net(x).squeeze(-1)

    def n_params(self):
        return int(sum(p.numel() for p in self.parameters()))


def train_mlp(Xtr, ytr, Xva, yva, hidden, seed, wd=1e-3, p_drop=0.1,
              max_epochs=400, patience=30, lr=3e-3):
    """Regularized MLP with inner-validation early stopping. Deterministic."""
    torch.manual_seed(seed)
    np.random.seed(seed)
    model = MLP(Xtr.shape[1], hidden, p_drop)
    opt = torch.optim.Adam(model.parameters(), lr=lr, weight_decay=wd)
    lossf = torch.nn.MSELoss()
    Xtr_t = torch.tensor(Xtr, dtype=torch.float32)
    ytr_t = torch.tensor(ytr, dtype=torch.float32)
    Xva_t = torch.tensor(Xva, dtype=torch.float32)
    yva_t = torch.tensor(yva, dtype=torch.float32)
    n = Xtr.shape[0]
    bs = min(2048, n)
    g = torch.Generator().manual_seed(seed)
    best_va, best_state, bad = np.inf, None, 0
    for ep in range(max_epochs):
        model.train()
        perm = torch.randperm(n, generator=g)
        for i in range(0, n, bs):
            b = perm[i:i + bs]
            opt.zero_grad()
            loss = lossf(model(Xtr_t[b]), ytr_t[b])
            loss.backward(); opt.step()
        model.eval()
        with torch.no_grad():
            va = float(lossf(model(Xva_t), yva_t))
        if va < best_va - 1e-5:
            best_va, best_state, bad = va, {k: v.clone() for k, v in model.state_dict().items()}, 0
        else:
            bad += 1
            if bad >= patience:
                break
    if best_state is not None:
        model.load_state_dict(best_state)
    model.eval()
    return model


def mlp_predict(model, X):
    with torch.no_grad():
        return model(torch.tensor(X, dtype=torch.float32)).numpy()


# ------------------------------------------------------------------ fold feature builder
def target_feats(train_pairs, resp_list):
    """Per-resp training mean (signed, abs) DF/F — the stimulus_only signal. Computed on
    TRAINING pairs only (leakage-free by held-stim-identity design)."""
    sgn, ab = {}, {}
    for s, r, dff in train_pairs:
        sgn.setdefault(r, []).append(dff); ab.setdefault(r, []).append(abs(dff))
    grand_s = float(np.mean([d for _, _, d in train_pairs]))
    grand_a = float(np.mean([abs(d) for _, _, d in train_pairs]))
    mean_s = {r: float(np.mean(v)) for r, v in sgn.items()}
    mean_a = {r: float(np.mean(v)) for r, v in ab.items()}
    feats = np.array([[mean_s.get(r, grand_s), mean_a.get(r, grand_a)] for r in resp_list],
                     dtype=np.float32)
    return feats, mean_s, grand_s


def standardize(Xtr, *others):
    mu = Xtr.mean(0); sd = Xtr.std(0); sd[sd < 1e-8] = 1.0
    out = [(Xtr - mu) / sd] + [(O - mu) / sd for O in others]
    return out


# ----------------------------------------------------------------------- main pipeline
def run():
    t0 = time.time()
    rng = np.random.default_rng(SEED)

    pooled = F.load_pooled()
    names, chem, gap = cc.load_cook()
    cook_set = set(names)
    eligible, eligible_2an, cook_resps = F.eligibility(pooled, cook_set)

    # universe of pairs (Cook-named responses of eligible stim identities)
    pairs = [(s, r, pooled[(s, r)]["dff"]) for s in eligible for (r, v) in cook_resps(s)]
    feat_fn, feat_names = F.build_structure_features(names, chem, gap)
    Xstruct_all = {(s, r): feat_fn(s, r) for s, r, _ in pairs}

    # ---- K-fold over held-out stimulated IDENTITIES (power); score each identity once ---
    pool = sorted(eligible_2an)
    rng.shuffle(pool)
    folds = [pool[i::K_FOLDS] for i in range(K_FOLDS)]

    # per-identity held-out amp-Spearman + sign-acc, pooled across folds
    MODELS = ["stimulus_only", "linear_twin", "mlp_stim", "mlp_conn", "mlp_conn_stim"]
    per_id = {m: {"amp": {}, "sign": {}} for m in MODELS}
    train_held_gap = {m: [] for m in ["mlp_conn", "mlp_conn_stim", "mlp_stim"]}
    capacity = {}

    for fi, held in enumerate(folds):
        held = [s for s in held if len(cook_resps(s)) >= F.MIN_RESP_PER_STIM]
        train_ids = sorted(set(eligible) - set(held))
        train_pairs = [(s, r, pooled[(s, r)]["dff"]) for s in train_ids for (r, _) in cook_resps(s)]

        # --- baselines: stimulus_only + exact CELEGANS01 linear twin ---
        _, mean_s_full, grand_s = target_feats(train_pairs, [])
        def m_stim(s, r):
            return mean_s_full.get(r, grand_s)
        twin = ConnectomeTwin(names, chem, gap).fit(train_pairs)
        Ptw = twin.P_frozen()
        def m_twin(s, r):
            v = twin.predict_raw(Ptw, s, r)
            return 0.0 if v is None else v

        # sign thresholds fit on TRAIN (sign-acc reporting only; amp is threshold-free)
        def train_thr(fn):
            sc = np.array([fn(s, r) for s, r, _ in train_pairs])
            sg = np.array([F.meas_sign(d) for _, _, d in train_pairs])
            return fit_sign_threshold(sc, sg)
        thr_stim, thr_twin = train_thr(m_stim), twin.thr

        # --- MLP feature matrices ---
        tr_keys = [(s, r) for s, r, _ in train_pairs]
        ytr = np.array([d for _, _, d in train_pairs], dtype=np.float32)
        Xc_tr = np.stack([Xstruct_all[k] for k in tr_keys])
        Xt_tr, mean_s_tr, grand_s_tr = target_feats(train_pairs,
                                                    [r for _, r in tr_keys])
        # inner validation split by IDENTITY (leakage-free), for early stopping
        inner_rng = np.random.default_rng(SEED + 100 + fi)
        tperm = list(train_ids); inner_rng.shuffle(tperm)
        n_val = max(1, int(round(0.15 * len(tperm))))
        val_ids = set(tperm[:n_val])
        is_val = np.array([s in val_ids for s, _ in tr_keys])
        ys = (ytr - ytr[~is_val].mean()) / (ytr[~is_val].std() + 1e-8)

        def fit_variant(Xtr_feat, hidden, seed):
            mu = Xtr_feat[~is_val].mean(0); sd = Xtr_feat[~is_val].std(0); sd[sd < 1e-8] = 1.0
            Xn = (Xtr_feat - mu) / sd
            model = train_mlp(Xn[~is_val], ys[~is_val], Xn[is_val], ys[is_val], hidden, seed)
            return model, mu, sd

        variants = {
            "mlp_conn": Xc_tr,
            "mlp_stim": Xt_tr,
            "mlp_conn_stim": np.concatenate([Xc_tr, Xt_tr], axis=1),
        }
        fitted = {}
        mlp_thr = {}
        sg_tr = np.array([F.meas_sign(d) for _, _, d in train_pairs])
        for vname, Xv in variants.items():
            model, mu, sd = fit_variant(Xv, hidden=[24], seed=SEED + fi)
            fitted[vname] = (model, mu, sd)
            capacity.setdefault(vname, {"hidden": [24], "n_params": model.n_params(),
                                        "d_in": int(Xv.shape[1])})
            # train-set predictions: overfitting diagnostic + fit sign threshold on TRAIN
            tr_pred = mlp_predict(model, (Xv - mu) / sd)
            mlp_thr[vname] = fit_sign_threshold(tr_pred, sg_tr)
            if np.std(np.abs(tr_pred)) > 1e-9:
                tr_amp = spearmanr(np.abs(tr_pred), np.abs(ytr)).correlation
                train_held_gap[vname].append(float(tr_amp if tr_amp is not None else np.nan))

        def mlp_score(vname, s, r_list):
            model, mu, sd = fitted[vname]
            if vname == "mlp_conn":
                X = np.stack([Xstruct_all[(s, r)] for r in r_list])
            elif vname == "mlp_stim":
                X = _target_matrix(train_pairs, r_list)
            else:
                Xc = np.stack([Xstruct_all[(s, r)] for r in r_list])
                Xt = _target_matrix(train_pairs, r_list)
                X = np.concatenate([Xc, Xt], axis=1)
            return mlp_predict(model, (X - mu) / sd)

        # --- score held identities ---
        for s in held:
            rs = cook_resps(s)
            if len(rs) < F.MIN_RESP_PER_STIM:
                continue
            r_list = [r for r, _ in rs]
            meas = np.array([v["dff"] for _, v in rs])
            preds = {
                "stimulus_only": (np.array([m_stim(s, r) for r in r_list]), thr_stim),
                "linear_twin": (np.array([m_twin(s, r) for r in r_list]), thr_twin),
                "mlp_stim": (mlp_score("mlp_stim", s, r_list), mlp_thr["mlp_stim"]),
                "mlp_conn": (mlp_score("mlp_conn", s, r_list), mlp_thr["mlp_conn"]),
                "mlp_conn_stim": (mlp_score("mlp_conn_stim", s, r_list), mlp_thr["mlp_conn_stim"]),
            }
            for m, (p, thr) in preds.items():
                sa, rho = score_identity(p, meas, thr)
                per_id[m]["amp"][s] = rho
                per_id[m]["sign"][s] = sa

    # --------------------------------- capacity sweep for mlp_conn (overfitting control) --
    sweep = capacity_sweep(pooled, names, chem, gap, eligible, eligible_2an, cook_resps,
                           Xstruct_all, folds, rng)

    # ---------------------------------------------- aggregate held-out scores + decisive --
    scored_ids = sorted(set().union(*[set(per_id[m]["amp"].keys()) for m in MODELS]))
    rng2 = np.random.default_rng(SEED + 7)
    summary = {}
    for m in MODELS:
        amp = [per_id[m]["amp"].get(s, np.nan) for s in scored_ids]
        sgn = [per_id[m]["sign"].get(s, np.nan) for s in scored_ids]
        am, al, au = boot_ci(amp, rng2)
        sm, sl, su = boot_ci(sgn, rng2)
        summary[m] = {"amp_spearman_mean": am, "amp_spearman_ci": [al, au],
                      "sign_acc_mean": sm, "sign_acc_ci": [sl, su],
                      "n_scored": int(np.isfinite(amp).sum())}

    def amp_list(m):
        return [per_id[m]["amp"].get(s, np.nan) for s in scored_ids]

    decisive = {
        "V1_mlp_conn_vs_stimulus_only": paired_diff(amp_list("mlp_conn"), amp_list("stimulus_only"), rng2),
        "V2_mlp_conn_stim_vs_mlp_stim": paired_diff(amp_list("mlp_conn_stim"), amp_list("mlp_stim"), rng2),
        "V3_mlp_conn_vs_linear_twin": paired_diff(amp_list("mlp_conn"), amp_list("linear_twin"), rng2),
        "aux_mlp_conn_stim_vs_stimulus_only": paired_diff(amp_list("mlp_conn_stim"), amp_list("stimulus_only"), rng2),
        "aux_linear_twin_vs_stimulus_only": paired_diff(amp_list("linear_twin"), amp_list("stimulus_only"), rng2),
    }

    # ------------------------------------------- exact CELEGANS01 single-split reproduction
    repro = reproduce_celegans01(pooled, names, chem, gap, cook_resps, eligible)

    V1 = decisive["V1_mlp_conn_vs_stimulus_only"]
    V2 = decisive["V2_mlp_conn_stim_vs_mlp_stim"]
    h5_supported = bool(V1 and V1["beats"])
    connectome_adds_flex = bool(V2 and V2["beats"])

    result = {
        "experiment": "EXP-CELEGANS03-H5",
        "title": "H5 control: nonlinear/richer-model class on the SAME C. elegans held-out interventions",
        "date": "2026-11-21",
        "program": "PROGRAM F (biological reconstruction mission) — BIO_RECONSTRUCTION_GAP H5",
        "depends_on": "EXP-CELEGANS01 cache (trials.npz + Cook2019); NO re-download",
        "seed": SEED, "k_folds": K_FOLDS, "runtime_sec": round(time.time() - t0, 1),
        "question": ("Is CELEGANS01's linear-twin failure a MODELS-TOO-SIMPLE artifact (H5) "
                     "or a real measurement/structure gap? Does a richer (nonlinear, "
                     "regularized) connectome model beat stimulus_only on held-out "
                     "interventions where the linear twin could not?"),
        "protocol": {
            "unit": "whole stimulated-neuron IDENTITY (never in training/selection/scaling)",
            "cv": f"{K_FOLDS}-fold over eligible>=2-animal identities; each scored once held-out",
            "decisive_metric": "amplitude Spearman(|pred|,|meas DF/F|) per held identity (CELEGANS01-identical)",
            "baselines": "stimulus_only + EXACT CELEGANS01 linear ConnectomeTwin",
            "leakage_guards": ["held identities excluded from training",
                               "held identities excluded from feature scaling + thresholds",
                               "target-responsiveness feature computed from TRAIN pairs only",
                               "connectome-structure features are functional-data-free",
                               "inner early-stopping split is by identity within TRAIN"],
        },
        "dataset_stats": {
            "n_eligible_identities": len(eligible),
            "n_eligible_ge2_animals": len(eligible_2an),
            "n_identities_scored_heldout": len(scored_ids),
            "n_pairs_universe": len(pairs),
        },
        "structure_features": feat_names,
        "capacity": capacity,
        "capacity_sweep_mlp_conn": sweep,
        "overfitting_diagnostic": {
            m: {"train_amp_spearman_mean": float(np.nanmean(v)) if v else None,
                "held_amp_spearman_mean": summary[m]["amp_spearman_mean"]}
            for m, v in train_held_gap.items()},
        "scores_heldout": summary,
        "decisive_comparisons": decisive,
        "celegans01_reproduction": repro,
        "verdicts": {
            "h5_supported__richer_connectome_beats_stimulus_only": h5_supported,
            "connectome_adds_over_target_responsiveness_in_flexible_model": connectome_adds_flex,
            "capacity_helps_connectome_beat_linear_twin": bool(decisive["V3_mlp_conn_vs_linear_twin"]
                                                               and decisive["V3_mlp_conn_vs_linear_twin"]["beats"]),
            "interpretation": None,
        },
        "honesty": {
            "evidence_class": "in_silico_model_capacity_control (NOT biological validity)",
            "not": ["recovered wiring/weights", "memory/identity", "biological reconstruction claim",
                    "parameter recovery"],
            "caveats": ["Cook 2019 = generic cross-individual reference (labeled substitution)",
                        "calcium != spikes", "across-animal pooling != same individual",
                        "amp-Spearman is RANK only; a flexible model that merely overfits is not better "
                        "— compared at matched held-out protocol with train-vs-held gap + capacity sweep",
                        "H5 scoped to richer model class ON THE SAME DATA; refuting H5 strengthens but does "
                        "not prove the measurement-gap explanation"],
        },
    }
    so = summary["stimulus_only"]; mc = summary["mlp_conn"]; lt = summary["linear_twin"]
    mcs = summary["mlp_conn_stim"]; ms = summary["mlp_stim"]
    result["verdicts"]["interpretation"] = (
        f"Held-out amp-Spearman (n={len(scored_ids)} identities): stimulus_only "
        f"{so['amp_spearman_mean']:.3f} CI{[round(x,3) for x in so['amp_spearman_ci']]}; "
        f"linear_twin {lt['amp_spearman_mean']:.3f}; mlp_conn {mc['amp_spearman_mean']:.3f} "
        f"CI{[round(x,3) for x in mc['amp_spearman_ci']]}; mlp_conn_stim {mcs['amp_spearman_mean']:.3f}; "
        f"mlp_stim {ms['amp_spearman_mean']:.3f}. "
        f"V1 mlp_conn-vs-stimulus_only beats={h5_supported} (Δ={V1['delta_mean']:.3f} CI{[round(x,3) for x in V1['ci']]}); "
        f"V2 mlp_conn_stim-vs-mlp_stim beats={connectome_adds_flex}. "
        f"H5 {'SUPPORTED' if h5_supported else 'REFUTED'}: richer model "
        f"{'DOES' if h5_supported else 'does NOT'} let connectome structure beat stimulus_only.")

    with open(RESULT, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps({"scores_heldout": summary, "decisive": decisive,
                      "verdicts": result["verdicts"], "reproduction": repro,
                      "capacity_sweep": sweep}, indent=2))
    print("runtime_sec", result["runtime_sec"])
    return result


# ---- helpers used above (target feature matrix for held/test rows, leakage-free) ------
def _target_matrix(train_pairs, r_list):
    sgn, ab = {}, {}
    for s, r, dff in train_pairs:
        sgn.setdefault(r, []).append(dff); ab.setdefault(r, []).append(abs(dff))
    gs = float(np.mean([d for _, _, d in train_pairs]))
    ga = float(np.mean([abs(d) for _, _, d in train_pairs]))
    ms = {r: float(np.mean(v)) for r, v in sgn.items()}
    ma = {r: float(np.mean(v)) for r, v in ab.items()}
    return np.array([[ms.get(r, gs), ma.get(r, ga)] for r in r_list], dtype=np.float32)


def capacity_sweep(pooled, names, chem, gap, eligible, eligible_2an, cook_resps,
                   Xstruct_all, folds, rng):
    """Held-out amp-Spearman for mlp_conn at hidden in {8,24,64} — shows the H5 result is
    not a knife-edge / pure-overfit artifact. Uses the same folds + protocol."""
    out = {}
    for hidden in ([8], [24], [64]):
        per = {}
        for fi, held in enumerate(folds):
            held = [s for s in held if len(cook_resps(s)) >= F.MIN_RESP_PER_STIM]
            train_ids = sorted(set(eligible) - set(held))
            train_pairs = [(s, r, pooled[(s, r)]["dff"]) for s in train_ids
                           for (r, _) in cook_resps(s)]
            tr_keys = [(s, r) for s, r, _ in train_pairs]
            ytr = np.array([d for _, _, d in train_pairs], dtype=np.float32)
            Xc = np.stack([Xstruct_all[k] for k in tr_keys])
            ir = np.random.default_rng(SEED + 100 + fi)
            tperm = list(train_ids); ir.shuffle(tperm)
            n_val = max(1, int(round(0.15 * len(tperm))))
            val_ids = set(tperm[:n_val])
            is_val = np.array([s in val_ids for s, _ in tr_keys])
            mu = Xc[~is_val].mean(0); sd = Xc[~is_val].std(0); sd[sd < 1e-8] = 1.0
            Xn = (Xc - mu) / sd
            ys = (ytr - ytr[~is_val].mean()) / (ytr[~is_val].std() + 1e-8)
            model = train_mlp(Xn[~is_val], ys[~is_val], Xn[is_val], ys[is_val],
                              hidden, SEED + fi)
            for s in held:
                rs = cook_resps(s)
                if len(rs) < F.MIN_RESP_PER_STIM:
                    continue
                r_list = [r for r, _ in rs]
                meas = np.array([v["dff"] for _, v in rs])
                X = (np.stack([Xstruct_all[(s, r)] for r in r_list]) - mu) / sd
                p = mlp_predict(model, X)
                _, rho = score_identity(p, meas, 0.0)
                per[s] = rho
        vals = [v for v in per.values() if np.isfinite(v)]
        m, l, u = boot_ci(vals, np.random.default_rng(SEED + 9))
        out[f"hidden_{hidden[0]}"] = {"amp_spearman_mean": m, "amp_spearman_ci": [l, u],
                                      "n_params": MLP(Xstruct_all[next(iter(Xstruct_all))].shape[0],
                                                      hidden).n_params(),
                                      "n_scored": len(vals)}
    return out


def reproduce_celegans01(pooled, names, chem, gap, cook_resps, eligible):
    """Reproduce CELEGANS01's committed single 29-identity split: confirm stimulus_only and
    the linear twin amp-Spearman match the committed numbers (harness validity)."""
    rpath = os.path.join(EXP01, "result_celegans01.json")
    with open(rpath) as f:
        c1 = json.load(f)
    held = c1["holdout"]["held_identities"]
    train_ids = sorted(set(eligible) - set(held))
    train_pairs = [(s, r, pooled[(s, r)]["dff"]) for s in train_ids for (r, _) in cook_resps(s)]
    # stimulus_only
    sgn = {}
    for s, r, dff in train_pairs:
        sgn.setdefault(r, []).append(dff)
    grand = float(np.mean([d for _, _, d in train_pairs]))
    ms = {r: float(np.mean(v)) for r, v in sgn.items()}
    twin = ConnectomeTwin(names, chem, gap).fit(train_pairs)
    Ptw = twin.P_frozen()
    amps_so, amps_tw = [], []
    for s in held:
        rs = cook_resps(s)
        if len(rs) < F.MIN_RESP_PER_STIM:
            continue
        r_list = [r for r, _ in rs]
        meas = np.array([v["dff"] for _, v in rs])
        pso = np.array([ms.get(r, grand) for r in r_list])
        ptw = np.array([(twin.predict_raw(Ptw, s, r) or 0.0) for r in r_list])
        _, rso = score_identity(pso, meas, 0.0)
        _, rtw = score_identity(ptw, meas, 0.0)
        amps_so.append(rso); amps_tw.append(rtw)
    c1_scores = c1["scores"]
    return {
        "committed_stimulus_only_amp": c1_scores["stimulus_only"]["amp_spearman_mean"],
        "reproduced_stimulus_only_amp": float(np.nanmean(amps_so)),
        "committed_twin_amp": c1_scores["twin"]["amp_spearman_mean"],
        "reproduced_linear_twin_amp": float(np.nanmean(amps_tw)),
        "n_held_scored": int(np.isfinite(amps_so).sum()),
        "note": "harness validity check; small residual from pooling n_trials weighting is expected",
    }


if __name__ == "__main__":
    run()
