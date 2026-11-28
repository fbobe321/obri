#!/usr/bin/env python
"""EXP-SYNPHYS01 - Does MEASURED functional synaptic physiology explain synaptic
function beyond anatomical + molecular (cell-type) proxies?

Owner-authorized bounded experiment for OBRI (Flagship C, H1 test). See
docs/bio_reconstruction_gap/BIO_RECONSTRUCTION_GAP.md (H1) and EVIDENCE_functional_weights.md.

Scientific question (owner framing): can MEASURED functional synaptic physiology
explain synaptic FUNCTION better than ANATOMICAL + MOLECULAR (cell-type) proxies alone?
This separates STRUCTURE (who connects), FUNCTION (how strongly = measured PSP), and
(NOT addressable here) persistent individual state across time.

Data: Allen Institute Synaptic Physiology summary DB (CC-BY; Campagnola 2022 Science
10.1126/science.abj5861; Seeman 2018 eLife 10.7554/eLife.37349). Local gitignored
.research_data/synphys/synphys_r2.1_small.sqlite - NEVER committed, NEVER re-downloaded.

HONESTY (hard, owner-mandated):
  * The target `psp_amplitude` is the AGGREGATE paired-connection strength (possibly
    multi-contact). It is NOT an individual synapse's weight. "Measured connection
    property" != "synaptic weight". This is labeled throughout.
  * Mouse + human cortical SLICE, standardized conditions, connected-pair-sampled.
    A MECHANISM result, NOT whole-individual reconstruction, NOT memory/identity.
  * Persistent individual state across time is NOT addressable with this slice data.
  * Negatives are preserved as the finding. No overstatement.

Design (predeclared before running; see result JSON `design` block):
  Target (FUNCTION): y = log10(|psp_amplitude|), ~log-normal aggregate connection strength.
  Leakage-free: 5-fold CV grouped by experiment_id (no experiment in both train & test);
    all vocabularies / scalers / cell-type-pair means computed on TRAIN folds only.
  Models at equal footing on held-out log|psp|:
    B0 grand mean (train).
    B1 cell-type-pair mean (pre_cre_type x post_cre_type), train-computed  [published-style proxy].
    B2 ridge on ANATOMY+TYPE proxies (cre one-hot, synapse_type, distances, target_layer, depth).
    M1 = B2 + MEASURED physiology (STP: paired_pulse_ratio_50hz, stp_induction_50hz; latency).
    M1_psc_ref = B2 + log|psc_amplitude| : UPPER-REFERENCE only (psc ~ redundant measure of psp).
  Primary metric: held-out R^2 (+ Spearman) on pooled out-of-fold predictions, with
    EXPERIMENT-LEVEL bootstrap 95% CIs; residual variance beyond proxies reported.
  STRUCTURE companion: connection-probability model (has_synapse ~ cell-type-pair + distance)
    over all cre+distance pairs; held-out AUC (experiment-grouped) with bootstrap CI.
  Predeclared falsification/stopping:
    (a) "proxies largely suffice for function" if B1/B2 explain most variance and M1 adds
        nothing CI-separated;
    (b) "measured function carries substantial info beyond proxies" if a large residual
        remains AND/OR M1 beats B2 CI-separated.
    EITHER is a valid informative result. Stop if a trivial baseline explains everything.

Deterministic (SEED=0). Commits NO data.
"""
import json, os, sqlite3, time, hashlib
import numpy as np

try:
    from scipy.stats import spearmanr as _scipy_spearman
except Exception:  # pragma: no cover
    _scipy_spearman = None

SEED = 0
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
DB = os.path.join(ROOT, ".research_data", "synphys", "synphys_r2.1_small.sqlite")
RESULT = os.path.join(HERE, "result_synphys01.json")

N_FOLDS = 5
ALPHAS = [0.03, 0.1, 0.3, 1.0, 3.0, 10.0, 30.0, 100.0]
N_BOOT = 2000


def log(*a):
    print(f"[{time.strftime('%H:%M:%S')}]", *a, flush=True)


# ------------------------------------------------------------------ numeric core
def r2(y_true, y_pred):
    y_true = np.asarray(y_true, float); y_pred = np.asarray(y_pred, float)
    ss_res = float(np.sum((y_true - y_pred) ** 2))
    ss_tot = float(np.sum((y_true - np.mean(y_true)) ** 2))
    return 1.0 - ss_res / ss_tot if ss_tot > 0 else 0.0


def spearman(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    if _scipy_spearman is not None:
        return float(_scipy_spearman(a, b).statistic)
    # rank + pearson fallback
    ra = np.argsort(np.argsort(a)).astype(float)
    rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean(); rb -= rb.mean()
    d = np.sqrt((ra ** 2).sum() * (rb ** 2).sum())
    return float((ra * rb).sum() / d) if d > 0 else 0.0


def ridge_fit(X, y, alpha):
    """Closed-form ridge with un-penalized intercept. X: (n,d). Returns (w, b)."""
    X = np.asarray(X, float); y = np.asarray(y, float)
    mu = X.mean(axis=0); Xc = X - mu
    d = Xc.shape[1]
    A = Xc.T @ Xc + alpha * np.eye(d)
    w = np.linalg.solve(A, Xc.T @ (y - y.mean()))
    b = float(y.mean() - mu @ w)
    return w, b


def ridge_predict(X, w, b):
    return np.asarray(X, float) @ w + b


def logistic_fit(X, y, l2=1.0, iters=400, lr=0.5):
    """L2-regularized logistic regression via full-batch gradient descent (numpy).
    Intercept un-penalized. X assumed already standardized. Deterministic."""
    X = np.asarray(X, float); y = np.asarray(y, float)
    n, d = X.shape
    w = np.zeros(d); b = 0.0
    for _ in range(iters):
        z = X @ w + b
        p = 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))
        g = p - y
        gw = X.T @ g / n + l2 * w / n
        gb = float(g.mean())
        w -= lr * gw; b -= lr * gb
    return w, b


def logistic_predict_proba(X, w, b):
    z = np.asarray(X, float) @ w + b
    return 1.0 / (1.0 + np.exp(-np.clip(z, -30, 30)))


def auc(y_true, scores):
    """ROC AUC via Mann-Whitney U (rank method), ties averaged."""
    y_true = np.asarray(y_true); scores = np.asarray(scores, float)
    pos = scores[y_true == 1]; neg = scores[y_true == 0]
    n1, n0 = len(pos), len(neg)
    if n1 == 0 or n0 == 0:
        return float("nan")
    order = np.argsort(scores)
    ranks = np.empty(len(scores), float)
    s_sorted = scores[order]
    i = 0
    r = 1
    while i < len(s_sorted):
        j = i
        while j + 1 < len(s_sorted) and s_sorted[j + 1] == s_sorted[i]:
            j += 1
        avg = (r + (r + (j - i))) / 2.0
        ranks[order[i:j + 1]] = avg
        r += (j - i + 1); i = j + 1
    sum_pos = ranks[y_true == 1].sum()
    return float((sum_pos - n1 * (n1 + 1) / 2.0) / (n1 * n0))


def grouped_kfold(groups, k, seed=0):
    """Assign each unique group to one of k folds. Returns list of (train_idx, test_idx).
    Guarantees no group appears in both train and test of any fold."""
    groups = np.asarray(groups)
    uniq = np.unique(groups)
    rng = np.random.default_rng(seed)
    perm = rng.permutation(len(uniq))
    fold_of_group = {uniq[perm[i]]: i % k for i in range(len(uniq))}
    gfold = np.array([fold_of_group[g] for g in groups])
    folds = []
    for f in range(k):
        test = np.where(gfold == f)[0]
        train = np.where(gfold != f)[0]
        folds.append((train, test))
    return folds


# ------------------------------------------------------------------ data loading
CLEAN_SQL = """
SELECT p.experiment_id, pre.cre_type, post.cre_type, s.synapse_type,
       p.distance, p.lateral_distance, p.vertical_distance,
       pre.target_layer, post.target_layer, pre.depth, post.depth,
       s.psp_amplitude, s.psc_amplitude, s.latency,
       d.paired_pulse_ratio_50hz, d.stp_induction_50hz
FROM synapse s
JOIN pair p   ON s.pair_id = p.id
JOIN cell pre  ON p.pre_cell_id  = pre.id
JOIN cell post ON p.post_cell_id = post.id
LEFT JOIN dynamics d ON d.pair_id = p.id
WHERE s.psp_amplitude IS NOT NULL
  AND pre.cre_type IS NOT NULL AND post.cre_type IS NOT NULL
  AND p.distance IS NOT NULL
"""

STRUCT_SQL = """
SELECT p.experiment_id, pre.cre_type, post.cre_type, p.distance, p.has_synapse
FROM pair p
JOIN cell pre  ON p.pre_cell_id  = pre.id
JOIN cell post ON p.post_cell_id = post.id
WHERE pre.cre_type IS NOT NULL AND post.cre_type IS NOT NULL
  AND p.distance IS NOT NULL
"""


def load_clean(con):
    rows = con.execute(CLEAN_SQL).fetchall()
    cols = ["experiment_id", "pre_cre", "post_cre", "synapse_type", "distance",
            "lateral", "vertical", "pre_layer", "post_layer", "pre_depth", "post_depth",
            "psp", "psc", "latency", "ppr50", "stp_ind50"]
    data = {c: [] for c in cols}
    for row in rows:
        for c, v in zip(cols, row):
            data[c].append(v)
    return data


def suitability_counts(con):
    c = con.cursor()
    def one(q):
        return c.execute(q).fetchone()[0]
    counts = {
        "pair_total": one("SELECT COUNT(*) FROM pair"),
        "synapse_total": one("SELECT COUNT(*) FROM synapse"),
        "synapse_psp_nonnull": one("SELECT COUNT(*) FROM synapse WHERE psp_amplitude IS NOT NULL"),
        "dynamics_total": one("SELECT COUNT(*) FROM dynamics"),
        "cre_type_subclasses": one("SELECT COUNT(DISTINCT cre_type) FROM cell WHERE cre_type IS NOT NULL"),
        "clean_analysis_set": one(
            "SELECT COUNT(*) FROM synapse s JOIN pair p ON s.pair_id=p.id "
            "JOIN cell pre ON p.pre_cell_id=pre.id JOIN cell post ON p.post_cell_id=post.id "
            "WHERE s.psp_amplitude IS NOT NULL AND pre.cre_type IS NOT NULL "
            "AND post.cre_type IS NOT NULL AND p.distance IS NOT NULL"),
        "clean_experiments": one(
            "SELECT COUNT(DISTINCT p.experiment_id) FROM synapse s JOIN pair p ON s.pair_id=p.id "
            "JOIN cell pre ON p.pre_cell_id=pre.id JOIN cell post ON p.post_cell_id=post.id "
            "WHERE s.psp_amplitude IS NOT NULL AND pre.cre_type IS NOT NULL "
            "AND post.cre_type IS NOT NULL AND p.distance IS NOT NULL"),
        "experiments_all_synapses": one(
            "SELECT COUNT(DISTINCT p.experiment_id) FROM synapse s JOIN pair p ON s.pair_id=p.id"),
    }
    return counts


# ------------------------------------------------------------------ feature encoder
class Encoder:
    """Fit on TRAIN rows only: one-hot vocabularies, numeric impute means, scaler."""
    def __init__(self):
        self.pre_vocab = []; self.post_vocab = []
        self.pre_layer_vocab = []; self.post_layer_vocab = []
        self.syn_vocab = []
        self.num_mean = {}; self.num_std = {}
        self.grand_y = 0.0
        self.pair_mean = {}

    def fit(self, d, idx, y):
        def vocab(key, i):
            return sorted(set(d[key][j] for j in i))
        self.pre_vocab = vocab("pre_cre", idx)
        self.post_vocab = vocab("post_cre", idx)
        self.pre_layer_vocab = vocab("pre_layer", idx)
        self.post_layer_vocab = vocab("post_layer", idx)
        self.syn_vocab = vocab("synapse_type", idx)
        # numeric impute means (train-only) over non-null values
        for key in ["distance", "lateral", "vertical", "pre_depth", "post_depth",
                    "ppr50", "stp_ind50", "latency", "log_abs_psc"]:
            vals = [self._raw_num(d, key, j) for j in idx]
            vals = [v for v in vals if v is not None and not (isinstance(v, float) and np.isnan(v))]
            self.num_mean[key] = float(np.mean(vals)) if vals else 0.0
            self.num_std[key] = float(np.std(vals)) if vals and np.std(vals) > 0 else 1.0
        self.grand_y = float(np.mean(y))
        # cell-type-pair mean (B1), train only
        agg = {}
        for j, yy in zip(idx, y):
            k = (d["pre_cre"][j], d["post_cre"][j])
            agg.setdefault(k, []).append(yy)
        self.pair_mean = {k: float(np.mean(v)) for k, v in agg.items()}
        return self

    @staticmethod
    def _raw_num(d, key, j):
        if key == "log_abs_psc":
            v = d["psc"][j]
            if v is None:
                return None
            av = abs(float(v))
            return float(np.log10(av)) if av > 0 else None
        return d[key][j]

    def _num_feat(self, d, key, j):
        """standardized value + missingness indicator (train mean imputes missing)."""
        v = self._raw_num(d, key, j)
        miss = 1.0 if (v is None or (isinstance(v, float) and np.isnan(v))) else 0.0
        if miss:
            v = self.num_mean[key]
        z = (float(v) - self.num_mean[key]) / self.num_std[key]
        return z, miss

    def _onehot(self, vocab, val):
        vec = [0.0] * len(vocab)
        if val in vocab:
            vec[vocab.index(val)] = 1.0
        return vec

    def design(self, d, idx, mode):
        """mode in {'proxy','m1','m1_psc'}. Returns ndarray (len(idx), D)."""
        X = []
        for j in idx:
            feat = []
            feat += self._onehot(self.pre_vocab, d["pre_cre"][j])
            feat += self._onehot(self.post_vocab, d["post_cre"][j])
            feat += self._onehot(self.syn_vocab, d["synapse_type"][j])
            feat += self._onehot(self.pre_layer_vocab, d["pre_layer"][j])
            feat += self._onehot(self.post_layer_vocab, d["post_layer"][j])
            for key in ["distance", "lateral", "vertical", "pre_depth", "post_depth"]:
                z, m = self._num_feat(d, key, j); feat += [z, m]
            if mode in ("m1", "m1_psc"):
                if mode == "m1":
                    for key in ["ppr50", "stp_ind50", "latency"]:
                        z, m = self._num_feat(d, key, j); feat += [z, m]
                else:  # m1_psc upper-reference
                    z, m = self._num_feat(d, "log_abs_psc", j); feat += [z, m]
            X.append(feat)
        return np.asarray(X, float)

    def b1_predict(self, d, idx):
        return np.array([self.pair_mean.get((d["pre_cre"][j], d["post_cre"][j]), self.grand_y)
                         for j in idx])


# ------------------------------------------------------------------ alpha selection
def select_alpha(d, enc, train_idx, y_train, mode, groups_train, seed):
    """Inner 3-fold grouped CV on TRAIN to pick ridge alpha (train-only, no test peek)."""
    inner = grouped_kfold(groups_train, 3, seed=seed + 1)
    best_a, best_r2 = ALPHAS[0], -1e9
    for a in ALPHAS:
        scores = []
        for itr, ite in inner:
            ienc = Encoder().fit(d, train_idx[itr], y_train[itr])
            Xtr = ienc.design(d, train_idx[itr], mode)
            Xte = ienc.design(d, train_idx[ite], mode)
            w, b = ridge_fit(Xtr, y_train[itr], a)
            scores.append(r2(y_train[ite], ridge_predict(Xte, w, b)))
        m = float(np.mean(scores))
        if m > best_r2:
            best_r2, best_a = m, a
    return best_a


# ------------------------------------------------------------------ FUNCTION analysis
def run_function(d):
    psp = np.array([abs(float(v)) for v in d["psp"]], float)
    keep = np.where(psp > 0)[0]              # drop exact-zero amplitudes (log undefined)
    n_dropped_zero = len(psp) - len(keep)
    y_all = np.log10(psp[keep])
    groups = np.array([d["experiment_id"][j] for j in keep])
    idx_all = np.array(keep)

    folds = grouped_kfold(groups, N_FOLDS, seed=SEED)
    # leakage self-check
    for tr, te in folds:
        assert set(groups[tr]).isdisjoint(set(groups[te])), "experiment leaked across split"

    models = ["B0", "B1", "B2", "M1", "M1_psc_ref"]
    oof = {m: np.full(len(idx_all), np.nan) for m in models}
    chosen_alpha = {m: [] for m in ("B2", "M1", "M1_psc_ref")}

    for fold_i, (tr, te) in enumerate(folds):
        tr_idx = idx_all[tr]; te_idx = idx_all[te]
        y_tr = y_all[tr]
        enc = Encoder().fit(d, tr_idx, y_tr)
        # B0
        oof["B0"][te] = enc.grand_y
        # B1
        oof["B1"][te] = enc.b1_predict(d, te_idx)
        # ridge models
        gtr = groups[tr]
        for m, mode in [("B2", "proxy"), ("M1", "m1"), ("M1_psc_ref", "m1_psc")]:
            a = select_alpha(d, enc, tr_idx, y_tr, mode, gtr, seed=SEED + fold_i)
            chosen_alpha[m].append(a)
            Xtr = enc.design(d, tr_idx, mode)
            Xte = enc.design(d, te_idx, mode)
            w, b = ridge_fit(Xtr, y_tr, a)
            oof[m][te] = ridge_predict(Xte, w, b)

    # pooled held-out metrics
    results = {}
    for m in models:
        results[m] = {"r2": r2(y_all, oof[m]), "spearman": spearman(y_all, oof[m])}

    # experiment-level bootstrap CIs (resample experiments with replacement)
    uniq_exp = np.unique(groups)
    rng = np.random.default_rng(SEED)
    exp_to_rows = {e: np.where(groups == e)[0] for e in uniq_exp}
    boot = {m: [] for m in models}
    boot_sp = {m: [] for m in models}
    boot_diff = {"M1_minus_B2": [], "M1_minus_B1": [], "M1_psc_minus_B2": []}
    boot_diff_sp = {"M1_minus_B2": [], "M1_minus_B1": []}
    for _ in range(N_BOOT):
        samp = rng.choice(uniq_exp, size=len(uniq_exp), replace=True)
        rows = np.concatenate([exp_to_rows[e] for e in samp])
        yb = y_all[rows]
        r2b = {}; spb = {}
        for m in models:
            r2b[m] = r2(yb, oof[m][rows])
            spb[m] = spearman(yb, oof[m][rows])
            boot[m].append(r2b[m]); boot_sp[m].append(spb[m])
        boot_diff["M1_minus_B2"].append(r2b["M1"] - r2b["B2"])
        boot_diff["M1_minus_B1"].append(r2b["M1"] - r2b["B1"])
        boot_diff["M1_psc_minus_B2"].append(r2b["M1_psc_ref"] - r2b["B2"])
        boot_diff_sp["M1_minus_B2"].append(spb["M1"] - spb["B2"])
        boot_diff_sp["M1_minus_B1"].append(spb["M1"] - spb["B1"])

    def ci(arr):
        a = np.asarray(arr, float)
        return [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]

    for m in models:
        results[m]["r2_ci95"] = ci(boot[m])
        results[m]["spearman_ci95"] = ci(boot_sp[m])
    diff_ci = {k: {"mean": float(np.mean(v)), "ci95": ci(v),
                   "ci_excludes_zero": bool(np.percentile(v, 2.5) > 0 or np.percentile(v, 97.5) < 0)}
               for k, v in boot_diff.items()}
    diff_ci_sp = {k: {"mean": float(np.mean(v)), "ci95": ci(v),
                      "ci_excludes_zero": bool(np.percentile(v, 2.5) > 0 or np.percentile(v, 97.5) < 0)}
                  for k, v in boot_diff_sp.items()}

    # residual variance beyond proxies (held-out)
    var_y = float(np.var(y_all))
    resid_B2 = var_y * (1.0 - results["B2"]["r2"])
    resid_B1 = var_y * (1.0 - results["B1"]["r2"])
    return {
        "n_modeled": int(len(idx_all)),
        "n_dropped_zero_amp": int(n_dropped_zero),
        "n_experiments": int(len(uniq_exp)),
        "target": "log10(abs(psp_amplitude))",
        "var_logpsp": var_y,
        "models": results,
        "measured_vs_proxy": diff_ci,
        "measured_vs_proxy_spearman": diff_ci_sp,
        "residual_variance_beyond_proxies": {
            "note": "held-out residual var of log10|psp| not explained by the proxy baseline "
                    "= the (upper bound on the) irreducible measured-function component at this grouping.",
            "B2_residual_var": resid_B2,
            "B2_residual_frac": float(1.0 - results["B2"]["r2"]),
            "B1_residual_var": resid_B1,
            "B1_residual_frac": float(1.0 - results["B1"]["r2"]),
            "M1_additional_frac_explained_over_B2": float(results["M1"]["r2"] - results["B2"]["r2"]),
        },
        "chosen_alpha_per_fold": chosen_alpha,
    }


# ------------------------------------------------------------------ STRUCTURE analysis
def run_structure(con):
    rows = con.execute(STRUCT_SQL).fetchall()
    exp = np.array([r[0] for r in rows])
    pre = [r[1] for r in rows]; post = [r[2] for r in rows]
    dist = np.array([float(r[3]) for r in rows], float)
    yhs = np.array([1 if r[4] else 0 for r in rows], int)

    folds = grouped_kfold(exp, N_FOLDS, seed=SEED)
    for tr, te in folds:
        assert set(exp[tr]).isdisjoint(set(exp[te])), "experiment leaked (structure)"

    oof = np.full(len(rows), np.nan)
    oof_dist = np.full(len(rows), np.nan)   # distance-only reference
    oof_cp = np.full(len(rows), np.nan)     # crepair-prob-only reference
    for tr, te in folds:
        # train cell-type-pair connection probability (smoothed) + grand rate
        grand = float(yhs[tr].mean())
        agg = {}
        for j in tr:
            k = (pre[j], post[j]); agg.setdefault(k, [0, 0])
            agg[k][0] += yhs[j]; agg[k][1] += 1
        cp = {k: (v[0] + grand * 5.0) / (v[1] + 5.0) for k, v in agg.items()}  # Laplace-ish smoothing
        cp_tr = np.array([cp.get((pre[j], post[j]), grand) for j in tr])
        cp_te = np.array([cp.get((pre[j], post[j]), grand) for j in te])
        # standardize features on train
        d_mu, d_sd = dist[tr].mean(), (dist[tr].std() or 1.0)
        cp_logit_tr = np.log(np.clip(cp_tr, 1e-4, 1 - 1e-4) / (1 - np.clip(cp_tr, 1e-4, 1 - 1e-4)))
        cp_logit_te = np.log(np.clip(cp_te, 1e-4, 1 - 1e-4) / (1 - np.clip(cp_te, 1e-4, 1 - 1e-4)))
        cl_mu, cl_sd = cp_logit_tr.mean(), (cp_logit_tr.std() or 1.0)
        Xtr = np.column_stack([(dist[tr] - d_mu) / d_sd, (cp_logit_tr - cl_mu) / cl_sd])
        Xte = np.column_stack([(dist[te] - d_mu) / d_sd, (cp_logit_te - cl_mu) / cl_sd])
        w, b = logistic_fit(Xtr, yhs[tr], l2=1.0, iters=600, lr=0.5)
        oof[te] = logistic_predict_proba(Xte, w, b)
        oof_dist[te] = -(dist[te])               # nearer => more likely (monotone score)
        oof_cp[te] = cp_te

    full_auc = auc(yhs, oof)
    dist_auc = auc(yhs, oof_dist)
    cp_auc = auc(yhs, oof_cp)

    # experiment-level bootstrap CI for full model AUC
    uniq = np.unique(exp)
    exp_rows = {e: np.where(exp == e)[0] for e in uniq}
    rng = np.random.default_rng(SEED)
    boot = []
    for _ in range(N_BOOT // 2):
        samp = rng.choice(uniq, size=len(uniq), replace=True)
        r = np.concatenate([exp_rows[e] for e in samp])
        boot.append(auc(yhs[r], oof[r]))
    ci = [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]
    return {
        "n_pairs": int(len(rows)),
        "n_connected": int(yhs.sum()),
        "base_connection_rate": float(yhs.mean()),
        "n_experiments": int(len(uniq)),
        "model": "logistic(has_synapse ~ cell_type_pair_connprob + distance), experiment-grouped 5-fold",
        "auc": full_auc,
        "auc_ci95": ci,
        "auc_distance_only": dist_auc,
        "auc_celltypepair_only": cp_auc,
    }


# ------------------------------------------------------------------ main
def main():
    assert os.path.exists(DB), f"DB not found: {DB}"
    with open(DB, "rb") as f:
        head = f.read(16)
    assert head[:15] == b"SQLite format 3", "not a SQLite DB"
    con = sqlite3.connect(DB)

    t0 = time.time()
    counts = suitability_counts(con)
    log("suitability counts reproduced:", counts)

    d = load_clean(con)
    log("loaded clean set rows:", len(d["psp"]))

    log("running FUNCTION analysis (leakage-free experiment-grouped 5-fold CV)...")
    func = run_function(d)
    for m, r in func["models"].items():
        log(f"  {m}: R2={r['r2']:.4f} CI={r['r2_ci95']} rho={r['spearman']:.4f}")
    log("  M1 - B2 diff:", func["measured_vs_proxy"]["M1_minus_B2"])

    log("running STRUCTURE analysis (connection probability, experiment-grouped 5-fold)...")
    struct = run_structure(con)
    log(f"  connection-prob AUC={struct['auc']:.4f} CI={struct['auc_ci95']}")

    out = {
        "experiment": "EXP-SYNPHYS01",
        "title": "Measured functional synaptic physiology vs anatomical+molecular proxies "
                 "for explaining synaptic FUNCTION (Allen Synaptic Physiology)",
        "seed": SEED,
        "runtime_sec": round(time.time() - t0, 1),
        "data": {
            "source": "Allen Institute Synaptic Physiology, synphys_r2.1_small.sqlite",
            "license": "CC-BY; Allen Institute Terms of Use (citation required)",
            "citations": [
                "Campagnola et al. 2022, Science, 10.1126/science.abj5861",
                "Seeman et al. 2018, eLife, 10.7554/eLife.37349",
            ],
            "local_path_gitignored": ".research_data/synphys/synphys_r2.1_small.sqlite",
            "committed_to_git": False,
        },
        "suitability_counts": counts,
        "design": {
            "question": "Does MEASURED functional synaptic physiology explain synaptic FUNCTION "
                        "better than ANATOMICAL + MOLECULAR (cell-type) proxies alone?",
            "target_FUNCTION": "log10(|psp_amplitude|); AGGREGATE paired-connection strength "
                               "(possibly multi-contact) - NOT an individual synapse weight.",
            "leakage_control": "5-fold CV grouped by experiment_id; vocab/scaler/pair-means on TRAIN only.",
            "models": {
                "B0": "grand mean (train)",
                "B1": "cell-type-pair mean (pre_cre x post_cre), train-computed [published-style proxy]",
                "B2": "ridge on anatomy+type proxies (cre one-hot, synapse_type, distances, target_layer, depth)",
                "M1": "B2 + MEASURED physiology (paired_pulse_ratio_50hz, stp_induction_50hz, latency)",
                "M1_psc_ref": "B2 + log10|psc_amplitude| : UPPER-REFERENCE (psc ~ redundant measure of psp)",
            },
            "primary_metric": "held-out R2 (+ Spearman) on pooled OOF preds; experiment-level bootstrap 95% CI",
            "falsification": {
                "a_proxies_suffice": "B1/B2 explain most variance AND M1 adds nothing CI-separated",
                "b_measured_adds": "large residual remains AND/OR M1 beats B2 CI-separated",
            },
        },
        "FUNCTION": func,
        "STRUCTURE": struct,
        "NOT_ADDRESSABLE": [
            "Persistent individual state across time: this is a cortical-slice, connected-pair "
            "snapshot under standardized conditions; it cannot speak to whether an individual's "
            "synaptic state persists or is recoverable across time.",
            "Whole-individual reconstruction / memory / identity: out of scope - a mechanism result only.",
            "Single-synapse weight: psp_amplitude is the aggregate paired-connection strength.",
        ],
    }
    out["verdict"] = _verdict(func, struct)
    with open(RESULT, "w") as f:
        json.dump(out, f, indent=2)
    log("wrote", RESULT)
    log("VERDICT:", out["verdict"]["summary"])
    return out


def _verdict(func, struct):
    b1 = func["models"]["B1"]["r2"]; b2 = func["models"]["B2"]["r2"]
    m1 = func["models"]["M1"]["r2"]
    best_proxy = max(b1, b2)
    sep_r2 = func["measured_vs_proxy"]["M1_minus_B2"]["ci_excludes_zero"]
    r2_gain = (m1 - b2) > 0
    sep_sp = func["measured_vs_proxy_spearman"]["M1_minus_B2"]["ci_excludes_zero"]
    sp_gain = func["measured_vs_proxy_spearman"]["M1_minus_B2"]["mean"] > 0
    # residual beyond the BEST proxy (cell-type-pair mean B1 is the strongest proxy here)
    resid = round(1.0 - best_proxy, 4)
    parts = []
    # prong (b): large residual remains?
    if best_proxy < 0.5:
        parts.append(f"A LARGE residual remains: the strongest cell-type/anatomy proxy explains "
                     f"only ~{best_proxy:.1%} of held-out log|psp| variance, so ~{resid:.0%} of "
                     f"connection-strength variation is NOT captured by proxies (falsification prong b).")
    else:
        parts.append(f"Proxies explain most of held-out log|psp| variance (~{best_proxy:.1%}).")
    # measured-physiology comparison
    if sep_r2 and r2_gain:
        parts.append("Measured STP/latency improves held-out R^2 over proxies, CI-separated.")
    elif sep_sp and sp_gain:
        parts.append("Measured STP/latency improves held-out RANK (Spearman) prediction over proxies, "
                     "CI-separated, though the R^2 (magnitude) gain is not CI-separated.")
    else:
        parts.append("Measured STP/latency does NOT beat proxies in a CI-separated way "
                     "(a rigorous negative for added functional info beyond proxies on this target).")
    return {
        "summary": " ".join(parts),
        "best_proxy_explains_frac_of_function": round(best_proxy, 4),
        "cell_type_pair_mean_B1_frac": round(b1, 4),
        "proxy_ridge_B2_frac": round(b2, 4),
        "residual_function_frac_beyond_best_proxy": resid,
        "measured_beats_proxies_R2_CI_separated": bool(sep_r2 and r2_gain),
        "measured_beats_proxies_Spearman_CI_separated": bool(sep_sp and sp_gain),
        "structure_connection_prob_auc": round(struct["auc"], 4),
        "interpretation": (
            "STRUCTURE (who connects): cell-type-pair + distance predict connection probability "
            f"at AUC={struct['auc']:.3f} - proxies capture structure moderately well. "
            f"FUNCTION (how strong): the strongest cell-type/anatomy proxy explains only "
            f"~{best_proxy:.1%} of held-out log|psp| variance; a residual of ~{resid:.0%} remains. "
            "Measured connection property != synaptic weight; slice mechanism result, not "
            "whole-individual reconstruction; persistent individual state across time NOT addressable."
        ),
    }


if __name__ == "__main__":
    main()
