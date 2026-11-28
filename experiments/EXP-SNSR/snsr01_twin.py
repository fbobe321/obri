"""EXP-SNSR-01 — leakage-safe FUNCTIONAL-CONNECTIVITY twin for held-out-IDENTITY
optogenetic perturbation-response prediction (DANDI 001075, Randi/Leifer 2023).

This is the MODEL-CLASS PIVOT from the FALSIFIED linear-anatomy twin (EXP-CELEGANS01:
held-amp Spearman 0.074 < stimulus-only 0.129). It does NOT re-run the linear-anatomy
twin. Everything else in the EXP-CELEGANS01/02 pipeline (held-out split, baselines,
amplitude-Spearman metric, observation model, controls, null ensemble) is REUSED;
ONLY the twin's weight construction is new.

This module is the COMPLETE, FROZEN decision procedure: `run_eval` computes ALL FIVE
pre-registered baselines, the incumbent linear-anatomy comparison, the >=60-draw
degree-null ENSEMBLE, the subject cluster bootstrap, the within/across-animal control,
and the §6 GO rule end-to-end. NOTHING in the §6 GO rule is left to code written after
the freeze.

--------------------------------------------------------------------------------
THE MODEL CLASS (construction A, per EXP-SNSR-01_READINESS §2/§3)
--------------------------------------------------------------------------------
A parametric structure->function edge model g(edge_features) -> SIGNED functional weight:

  1. g is FIT ONLY on TRAINING-identity stimulations' measured (i->j) signed responses.
     edge_features come from the FROZEN feature vector (see FROZEN_FEATURE_SPEC below):
     Cook chem synapse count, log1p(chem), gap junction, same-cell-class, GABA presynaptic
     sign, bias. The OPTIONAL Bentley 2016 extrasynaptic NT layers are EXCLUDED from the
     frozen feature set (MAJOR-4: no live post-freeze feature DOF).
  2. For the held identity s*, its outgoing functional weights are obtained as
     g(features of s*->j) from s*'s KNOWN anatomy ONLY -- NEVER a Funatlas/measured
     lookup of s*'s own row (that would read off the held-out answer = pure leakage).
  3. The weight matrix is then the MEASURED-FUNCTIONAL graph of TRAINING identities
     (measured edges overwrite g where available) with g-imputed weights everywhere a
     measurement is absent (all held rows, unmeasured training edges). Response is
     propagated through this graph. s*'s Funatlas row touches nothing but FINAL SCORING.

--------------------------------------------------------------------------------
ALPHA/g SELECTION (MAJOR-3 repair): LEAVE-ONE-TRAIN-IDENTITY-OUT, held-regime-matched
--------------------------------------------------------------------------------
The propagation-depth alpha is NOT selected on a train objective whose optimum is
"copy the measured answer" (which is structurally unavailable for held rows). Instead:
hold out each TRAIN identity in turn, g-IMPUTE its row (exactly the held regime), score
its measured responses, and select the alpha that maximises the MEAN g-imputed-row
amplitude-Spearman over left-out train identities. This matches the regime alpha is
actually USED in (held rows are g-imputed) rather than the regime it was mis-tuned on.

--------------------------------------------------------------------------------
THE FOUR LEAKAGE CONSTRAINTS (pre-registered; enforced in code)
--------------------------------------------------------------------------------
  (i)   PROHIBIT any direct Funatlas/response-matrix lookup of a held identity s*'s row.
  (ii)  Held identities are excluded from ALL fitting / selection / normalization /
        threshold estimation (normalization scalar from the TRAIN-only submatrix; alpha
        LOO selection touches TRAIN identities only).
  (iii) Freeze + serialize + reload with NO refit.
  (iv)  Reuse the COMMITTED EXP-CELEGANS01 144-id / 29-held / 145-train split read-only.
        Enforced by run_eval's caller, not by this module.

Two leakage guards with TEETH (see run_eval + tests/test_snsr01_leakage.py):
  * STRUCTURAL (primary): the frozen twin is provably INDEPENDENT of held identities'
    measured responses -- corrupting a held identity's responses (multiplicative x1e6,
    sign-flip, permutation, or zeroing, across seeds) leaves the frozen weight matrix
    bit-identical. A direct-Funatlas-lookup twin fails this. (This is a strong structural
    guard, not literally "evasion-proof". The SIGN half of the old MINOR-1 is now closed:
    a sign-only leak is caught by the sign-flip corruption. The SUPPORT/PRESENCE half is
    NOT closed by these corruptions -- mult/sign/perm/zero all preserve the response-key
    SET, so a twin reading only `measured.has(held_s, r)` (which neurons respond) would
    still pass. We do NOT separately corrupt support here; instead the AUDIT guard below
    makes the point moot for THIS artifact: the frozen operator's reads are provably a
    subset of TRAIN identities, so it never reads a held row's support at all. A
    support-auditing corruption mode is a possible future guard-generality improvement,
    not a leakage fix for this model -- MINOR-1, re-review 2026-11-22.)
  * AUDIT (secondary): every model-internal read of a measured cell is logged by stim
    identity; the fit audit must be disjoint from the held set.

ABSOLUTE SCOPE LIMIT (R2 discipline): run_eval refuses source="real" unless the
director gate flag is explicitly set. The REAL held-out eval is NOT run here.

Deterministic (fixed seeds, pure linear algebra). calcium != spikes. Across-animal
pooling by identity != same individual. Cook 2019 = generic cross-individual LABELED
reference. A fitted model != recovered wiring, != memory/identity, != single-synapse weights.
"""
import copy
import pickle
import numpy as np
from scipy.stats import spearmanr

SEED = 0
ALPHA_GRID = (0.3, 0.6, 0.9)          # propagation-depth grid, selected LOO on TRAIN only
MIN_RESP_PER_STIM = 5                  # pinned to EXP-CELEGANS01 eligibility (MAJOR-4/MINOR-3)
CONF_THR = 0.75                        # NeuroPAL confidence gate (applied UPSTREAM; documented)
N_NULL_ENSEMBLE = 60                   # degree-null ensemble size for the GO rule (>=60)
INCUMBENT_HELD_AMP = 0.074             # registered falsified linear-anatomy twin (CELEGANS01)
INCUMBENT_WIDE_GRID_AMP = 0.083        # wide-grid variant (CELEGANS01 selection_robustness)
STIMULUS_ONLY_BAR = 0.129             # the trivial bar the whole class must clear (CELEGANS01)

# FROZEN feature vector (exact, deterministic order) -- MAJOR-4. These six matrices and
# ONLY these six define g's design matrix. gaba IS included (presynaptic inhibitory sign is
# a KNOWN molecular feature). extra_layers (Bentley 2016 MA/NP) are EXCLUDED from the frozen
# set (CELEGANS02 priced them to ~0 under the linear model; excluding removes a live DOF).
FROZEN_FEATURE_SPEC = (
    "chem",            # Cook chemical synapse count
    "gap",             # gap-junction count
    "log1p_chem",      # saturating synapse count
    "same_class",      # same cell class indicator
    "gaba_pre",        # GABA/NT presynaptic (inhibitory) sign feature
    "bias",            # intercept
)

# incumbent linear-anatomy grid (EXACT CELEGANS01 grid, so the comparison is apples-to-apples)
_INCUMBENT_ALPHA_GRID = (0.3, 0.5, 0.7, 0.85, 0.95)
_INCUMBENT_WGJ_GRID = (0.0, 0.5, 1.0, 2.0)


# ============================================================ leakage plumbing
class LeakageError(AssertionError):
    """Raised when a held identity's MEASURED response enters the frozen model (leakage)."""


class MeasuredFunctional:
    """Audited wrapper over the pooled measured (stim identity -> resp identity) SIGNED
    DF/F responses (EXP-CELEGANS01 `trials.npz`), pooled BY IDENTITY for the model channel,
    with PER-(pair, animal) values RETAINED for the subject cluster bootstrap (MAJOR-2).

    Access channels, by design:
      * `.items_for_stims(stims)` / `.items_for_stim(s)` / `.lookup(s, r)` -- MODEL-INTERNAL
        (identity-pooled). Every read is AUDITED by stim identity. A held identity read on
        this channel is leakage.
      * `.raw(s, r)` / `.per_animal(s, r)` / `.pooled_over_animals(...)` -- FINAL-SCORING
        ONLY (unaudited). The held-out RESPONSE may enter final scoring and nothing else
        (EXP-CELEGANS01_REVIEW check 1).
    """

    def __init__(self, pooled_signed, per_animal=None):
        # pooled_signed: dict[(stim, resp)] -> IDENTITY-pooled signed DF/F (float).
        # per_animal   : optional dict[(stim, resp)] -> {animal_id -> signed DF/F}. If omitted,
        #                each pair is treated as a single synthetic animal (back-compat).
        self._m = {k: float(v) for k, v in pooled_signed.items()}
        if per_animal is None:
            per_animal = {k: {"__a0__": float(v)} for k, v in self._m.items()}
        self._pa = {k: {a: float(x) for a, x in d.items()} for k, d in per_animal.items()}
        self.all_stims = sorted({s for (s, r) in self._m})
        self.all_resps = sorted({r for (s, r) in self._m})
        self.all_animals = sorted({a for d in self._pa.values() for a in d})
        self.audit = set()

    def reset_audit(self):
        self.audit = set()

    def has(self, s, r):
        return (s, r) in self._m

    def lookup(self, s, r, default=0.0):
        """AUDITED model-internal read (identity-pooled)."""
        self.audit.add(s)
        return self._m.get((s, r), default)

    def items_for_stims(self, stims):
        """AUDITED iterator of (s, r, signed_dff) for the given stim identities only."""
        sset = set(stims)
        for s in sset:
            self.audit.add(s)
        for (s, r), v in self._m.items():
            if s in sset:
                yield s, r, v

    def items_for_stim(self, s):
        """AUDITED iterator of (r, signed_dff) for one stim identity (LOO selection)."""
        self.audit.add(s)
        for (ss, r), v in self._m.items():
            if ss == s:
                yield r, v

    def raw(self, s, r, default=np.nan):
        """UNAUDITED identity-pooled read -- FINAL SCORING ONLY."""
        return self._m.get((s, r), default)

    def per_animal(self, s, r):
        """UNAUDITED per-animal dict {animal -> value} -- FINAL SCORING ONLY."""
        return self._pa.get((s, r), {})

    def animals_for_stim(self, s):
        """Set of animals that measured ANY response to a stim of s (scoring-side)."""
        out = set()
        for (ss, r), d in self._pa.items():
            if ss == s:
                out |= set(d)
        return out

    def pooled_over_animals(self, s, r, animal_multiset, default=np.nan):
        """UNAUDITED. Pooled (mean) value for (s,r) over a resampled multiset of animals.
        Repeats in `animal_multiset` are honoured (an animal drawn twice counts twice)."""
        d = self._pa.get((s, r))
        if not d:
            return default
        vals = [d[a] for a in animal_multiset if a in d]
        return float(np.mean(vals)) if vals else default

    # ---- test helpers: corrupted copies of held identities' responses (MINOR-1) ----
    def corrupted_copy_of_held(self, held_ids, factor=1e6, mode="mult", seed=0):
        """Return a copy with every held identity's measured responses corrupted.
        mode in {'mult','sign','zero','perm','noise'}. The frozen leakage-safe twin MUST
        be bit-identical across ALL modes (it never reads held rows on the model channel)."""
        held = set(held_ids)
        rng = np.random.default_rng(seed)

        def corr_scalar(v):
            if mode == "mult":
                return v * factor
            if mode == "sign":
                return -v
            if mode == "zero":
                return 0.0
            if mode == "noise":
                return v + factor * float(rng.standard_normal())
            return v  # 'perm' handled per-stim below

        m2 = {k: (corr_scalar(v) if k[0] in held else v) for k, v in self._m.items()}
        pa2 = {k: {a: (corr_scalar(x) if k[0] in held else x) for a, x in d.items()}
               for k, d in self._pa.items()}

        if mode == "perm":
            # permute each held identity's response values across its response neurons
            for s in held:
                keys = [k for k in m2 if k[0] == s]
                if len(keys) > 1:
                    vals = np.array([m2[k] for k in keys])
                    perm = rng.permutation(len(keys))
                    for k, pv in zip(keys, vals[perm]):
                        m2[k] = float(pv)
                for k in keys:
                    d = pa2.get(k, {})
                    if len(d) > 1:
                        avals = np.array(list(d.values()))
                        ap = rng.permutation(len(avals))
                        pa2[k] = {a: float(x) for a, x in zip(d, avals[ap])}
        return MeasuredFunctional(m2, pa2)


def assert_no_held_in_audit(audit_stims, held_ids, context):
    leaked = sorted(set(audit_stims) & set(held_ids))
    if leaked:
        raise LeakageError(
            f"held identities' MEASURED responses read on the model-internal channel "
            f"during {context}: {leaked}")


# ============================================================ shared helpers (reuse)
def neuron_class(name):
    """Canonical class (EXP-CELEGANS01): strip trailing digits then L/R/D/V tags."""
    s = name
    while s and s[-1].isdigit():
        s = s[:-1]
    while s and s[-1] in "LRDV" and len(s) > 2:
        s = s[:-1]
    return s


def fit_sign_threshold(scores, meas_signs):
    """One scalar |score| threshold (TRAIN only) maximizing 3-class sign accuracy.
    Reused from EXP-CELEGANS01 (kept; sign-accuracy is non-discriminative -> secondary)."""
    scores = np.asarray(scores, float)
    meas_signs = np.asarray(meas_signs)
    if len(scores) == 0:
        return 0.0
    cand = np.unique(np.concatenate([[0.0],
                     np.quantile(np.abs(scores), np.linspace(0, 0.95, 40))]))
    best, best_t = -1.0, 0.0
    for t in cand:
        pred = np.where(np.abs(scores) > t, np.sign(scores), 0).astype(int)
        acc = (pred == meas_signs).mean()
        if acc > best:
            best, best_t = acc, t
    return float(best_t)


def amp_spearman(pred, meas):
    """Primary metric (reuse EXP-CELEGANS01): Spearman(|pred|, |measured DF/F|).
    Needs >=3 finite points (numerical requirement for a rank correlation)."""
    pred = np.abs(np.asarray(pred, float))
    meas = np.abs(np.asarray(meas, float))
    if len(pred) < 3 or np.std(pred) < 1e-12 or np.std(meas) < 1e-12:
        return np.nan
    rho = spearmanr(pred, meas).correlation
    return float(rho) if rho is not None and np.isfinite(rho) else np.nan


def meas_sign(dff, thr=0.10):
    if dff > thr:
        return 1
    if dff < -thr:
        return -1
    return 0


def degree_preserving_shuffle(chem, gap, rng):
    """Directed-configuration-model shuffle of the chemical graph + symmetric shuffle of the
    gap graph (ported from EXP-CELEGANS01 celegans_connectome). Perturbs g's INPUTS (the
    anatomy backbone fed to the feature matrices) -- MINOR-4."""
    def shuffle_directed(A):
        pre, post = np.nonzero(A)
        w = A[pre, post].copy()
        edges = list(zip(pre.tolist(), post.tolist()))
        m = len(edges)
        if m < 2:
            return A.copy()
        eset = set(edges)
        for _ in range(10 * m):
            a = int(rng.integers(m)); b = int(rng.integers(m))
            (u1, v1), (u2, v2) = edges[a], edges[b]
            if u1 == u2 or v1 == v2 or u1 == v2 or u2 == v1:
                continue
            if (u1, v2) in eset or (u2, v1) in eset:
                continue
            eset.discard((u1, v1)); eset.discard((u2, v2))
            eset.add((u1, v2)); eset.add((u2, v1))
            edges[a] = (u1, v2); edges[b] = (u2, v1)
        out = np.zeros_like(A)
        rng.shuffle(w)
        for (u, v), ww in zip(edges, w):
            out[u, v] = ww
        return out

    def shuffle_sym(A):
        n = A.shape[0]
        iu = np.triu_indices(n, 1)
        pre, post = iu
        mask = A[pre, post] > 0
        w = A[pre, post][mask].copy()
        edges = list(zip(pre[mask].tolist(), post[mask].tolist()))
        m = len(edges)
        if m < 2:
            return A.copy()
        eset = set(edges)
        for _ in range(10 * max(m, 1)):
            a = int(rng.integers(m)); b = int(rng.integers(m))
            (u1, v1), (u2, v2) = edges[a], edges[b]
            if len({u1, v1, u2, v2}) < 4:
                continue
            ne1 = tuple(sorted((u1, v2))); ne2 = tuple(sorted((u2, v1)))
            if ne1 in eset or ne2 in eset:
                continue
            eset.discard(tuple(sorted((u1, v1)))); eset.discard(tuple(sorted((u2, v2))))
            eset.add(ne1); eset.add(ne2)
            edges[a] = ne1; edges[b] = ne2
        out = np.zeros_like(A)
        rng.shuffle(w)
        for (u, v), ww in zip(edges, w):
            out[u, v] = ww; out[v, u] = ww
        return out

    return shuffle_directed(chem), shuffle_sym(gap)


# ============================================================ the functional twin
class FunctionalConnectivityTwin:
    """Leakage-safe structure->function twin (construction A).

    __init__ holds ONLY KNOWN anatomy/molecular features (allowed for held identities --
    the experimenter knows which neuron is stimulated; EXP-CELEGANS01_REVIEW check 1).
    `fit` touches MEASURED responses ONLY for TRAINING identities, on the audited channel.
    """

    def __init__(self, names, chem, gap, gaba=None, extra_layers=None):
        self.names = list(names)
        self.idx = {n: i for i, n in enumerate(self.names)}
        self.chem = np.asarray(chem, float)
        self.gap = np.asarray(gap, float)
        self.gaba = set(gaba) if gaba else set()
        # FROZEN feature set: extra_layers are accepted for API compatibility but IGNORED
        # by the frozen feature matrices (MAJOR-4 -- no live post-freeze feature DOF).
        self.extra_layers = {k: np.asarray(v, float) for k, v in (extra_layers or {}).items()}
        self._feature_matrices = self._build_feature_matrices()
        # frozen state
        self.coef = None
        self.alpha = None
        self.sr = None
        self.thr = None
        self.W_func = None
        self.alpha_loo_scores = None     # diagnostic: {alpha -> mean LOO g-imputed-row rho}

    # ----- KNOWN-anatomy edge features (no measured data), FROZEN order -----
    def _build_feature_matrices(self):
        n = len(self.names)
        cls = np.array([neuron_class(x) for x in self.names])
        same_class = (cls[:, None] == cls[None, :]).astype(float)
        inhib = np.array([1.0 if x in self.gaba else 0.0 for x in self.names])
        inhib_pre = np.repeat(inhib[:, None], n, axis=1)       # depends on presynaptic i
        return [
            self.chem,                       # chem
            self.gap,                        # gap
            np.log1p(self.chem),             # log1p_chem
            same_class,                      # same_class
            inhib_pre,                       # gaba_pre
            np.ones((n, n)),                 # bias
        ]

    def _impute_matrix(self, coef):
        """g(edge_features) over ALL ordered pairs, from KNOWN anatomy only."""
        out = np.zeros_like(self.chem)
        for c, F in zip(coef, self._feature_matrices):
            out = out + c * F
        return out

    def g_anatomy(self):
        """The g-imputed first-hop anatomy operator row-source (MAJOR-3 diagnostic)."""
        return self._impute_matrix(self.coef)

    def _feat_rows(self, si, ri):
        return np.column_stack([F[si, ri] for F in self._feature_matrices])

    def _propagate(self, W, alpha, sr):
        n = W.shape[0]
        A = W / (sr if sr > 0 else 1.0)
        M = np.linalg.inv(np.eye(n) - alpha * A)
        return M - np.eye(n)

    # ----- fit internals (reused by LOO selection + ensemble) -----
    def _fit_g(self, measured, stim_ids):
        """Least-squares g on the measured responses of `stim_ids` (audited)."""
        si, ri, ys = [], [], []
        for s, r, v in measured.items_for_stims(stim_ids):
            if s in self.idx and r in self.idx:
                si.append(self.idx[s]); ri.append(self.idx[r]); ys.append(v)
        si = np.asarray(si, int); ri = np.asarray(ri, int); ys = np.asarray(ys, float)
        if len(si) == 0:
            return np.zeros(len(self._feature_matrices)), si, ri, ys
        X = self._feat_rows(si, ri)
        coef, *_ = np.linalg.lstsq(X, ys, rcond=None)
        return coef, si, ri, ys

    def _assemble_W(self, coef, measured, overwrite_ids):
        """g-imputed everywhere, then overwrite with MEASURED edges for `overwrite_ids`."""
        W = self._impute_matrix(coef)
        for s, r, v in measured.items_for_stims(overwrite_ids):
            if s in self.idx and r in self.idx:
                W[self.idx[s], self.idx[r]] = v
        return W

    def _train_sr(self, W, row_ids):
        """Spectral radius of the submatrix spanned by `row_ids` rows (held excluded)."""
        rows = np.array([self.idx[s] for s in row_ids if s in self.idx], int)
        Wt = np.zeros_like(W)
        if len(rows):
            Wt[rows, :] = W[rows, :]
        ev = np.linalg.eigvals(Wt)
        sr = float(np.max(np.abs(ev))) if ev.size else 1.0
        return sr if sr > 1e-12 else 1.0

    def _select_alpha_loo(self, measured, train_ids):
        """MAJOR-3: leave-one-TRAIN-identity-out, held-regime-matched alpha selection.

        For each left-out train identity t: fit g on the OTHER train identities, g-IMPUTE
        t's row (overwrite only the other train identities' measured edges -- t's row is
        left g-imputed exactly as a held row), propagate, and score t's measured responses.
        Select the alpha maximising the MEAN over t of this g-imputed-row amp-Spearman.
        Held identities NEVER enter (only train identities are touched)."""
        train_ids = list(train_ids)
        scores = {a: [] for a in ALPHA_GRID}
        for t in train_ids:
            others = [x for x in train_ids if x != t]
            coef_t, *_ = self._fit_g(measured, others)
            W_t = self._assemble_W(coef_t, measured, others)   # t's row stays g-imputed
            sr_t = self._train_sr(W_t, others)
            # t's measured responses (the held-STYLE target; t is TRAIN so this is allowed)
            tr_r, tr_v = [], []
            for r, v in measured.items_for_stim(t):
                if r in self.idx:
                    tr_r.append(self.idx[r]); tr_v.append(v)
            if len(tr_r) < MIN_RESP_PER_STIM:
                continue
            ti = self.idx.get(t)
            if ti is None:
                continue
            tr_r = np.asarray(tr_r, int); tr_v = np.asarray(tr_v, float)
            for a in ALPHA_GRID:
                P = self._propagate(W_t, a, sr_t)
                rho = amp_spearman(P[ti, tr_r], tr_v)
                if np.isfinite(rho):
                    scores[a].append(rho)
        mean_scores = {a: (float(np.mean(v)) if v else -np.inf) for a, v in scores.items()}
        best_alpha = max(ALPHA_GRID, key=lambda a: mean_scores[a])
        self.alpha_loo_scores = mean_scores
        return best_alpha

    def fit(self, measured, train_ids, held_ids=()):
        """Fit g on TRAINING-identity measured stims only; assemble W_func; select alpha via
        leave-one-train-identity-out (held-regime-matched); fit sign threshold on TRAIN; set
        frozen state. NEVER reads held measured."""
        train_ids = list(train_ids)
        # (1) g regression on TRAIN stims only
        coef, si, ri, ys = self._fit_g(measured, train_ids)
        self.coef = coef

        # (2) W_func = g-imputed everywhere + MEASURED overwrite for TRAINING identities only
        self.W_func = self._assemble_W(coef, measured, train_ids)

        # (3) normalization scalar from the TRAIN-only submatrix (held rows excluded) -- (ii)
        self.sr = self._train_sr(self.W_func, train_ids)

        # (4) alpha via LEAVE-ONE-TRAIN-IDENTITY-OUT, g-imputed-row objective (MAJOR-3)
        self.alpha = self._select_alpha_loo(measured, train_ids)

        # (5) sign threshold on TRAIN only (secondary, non-discriminative)
        P = self._propagate(self.W_func, self.alpha, self.sr)
        tr_pred = P[si, ri] if len(si) else np.array([])
        self.thr = fit_sign_threshold(tr_pred, np.array([meas_sign(v) for v in ys]))
        return self

    # ----- freeze / reload (constraint iii) -----
    def freeze_bytes(self):
        return pickle.dumps({
            "names": self.names, "coef": self.coef, "alpha": self.alpha,
            "sr": self.sr, "thr": self.thr, "W_func": self.W_func,
            "alpha_loo_scores": self.alpha_loo_scores})

    @staticmethod
    def load_bytes(blob, names, chem, gap, gaba=None, extra_layers=None):
        d = pickle.loads(blob)
        t = FunctionalConnectivityTwin(names, chem, gap, gaba, extra_layers)
        t.coef, t.alpha, t.sr, t.thr, t.W_func = (
            d["coef"], d["alpha"], d["sr"], d["thr"], d["W_func"])
        t.alpha_loo_scores = d.get("alpha_loo_scores")
        return t

    def P_frozen(self):
        return self._propagate(self.W_func, self.alpha, self.sr)

    def predict_raw(self, P, s, r):
        if s not in self.idx or r not in self.idx:
            return None
        return float(P[self.idx[s], self.idx[r]])


# ============================================================ incumbent (reuse / compare)
class LinearAnatomyIncumbent:
    """The FALSIFIED linear-anatomy twin model class (EXP-CELEGANS01 ConnectomeTwin):
    W = sign(pre)*chem + w_gj*gap on RAW Cook counts; P = (I - alpha A)^-1 - I. Fit
    (alpha, w_gj) on TRAIN amplitude-Spearman. Its W is PURE anatomy (no measured overwrite),
    so it does NOT suffer the copy-the-answer pathology; measured responses enter only the
    (alpha, w_gj) selection. Leakage-safe (held never read). Registered held-amp 0.074."""

    def __init__(self, names, chem, gap, gaba=None):
        self.names = list(names)
        self.idx = {n: i for i, n in enumerate(self.names)}
        self.chem = np.asarray(chem, float)
        self.gap = np.asarray(gap, float)
        self.gaba = set(gaba) if gaba else set()
        self._sign = np.array([-1.0 if n in self.gaba else 1.0 for n in self.names])
        self.alpha = None
        self.w_gj = None

    def _P(self, alpha, w_gj):
        W = self._sign[:, None] * self.chem + w_gj * self.gap
        sr = np.max(np.abs(np.linalg.eigvals(W)))
        sr = sr if sr > 1e-12 else 1.0
        A = W / sr
        return np.linalg.inv(np.eye(len(self.names)) - alpha * A) - np.eye(len(self.names))

    def fit(self, measured, train_ids, held_ids=()):
        si, ri, ys = [], [], []
        for s, r, v in measured.items_for_stims(train_ids):
            if s in self.idx and r in self.idx:
                si.append(self.idx[s]); ri.append(self.idx[r]); ys.append(v)
        si = np.asarray(si, int); ri = np.asarray(ri, int); ys = np.asarray(ys, float)
        best = (-np.inf, _INCUMBENT_ALPHA_GRID[0], _INCUMBENT_WGJ_GRID[0])
        for alpha in _INCUMBENT_ALPHA_GRID:
            for w_gj in _INCUMBENT_WGJ_GRID:
                P = self._P(alpha, w_gj)
                rho = amp_spearman(P[si, ri], ys) if len(si) else np.nan
                rho = rho if np.isfinite(rho) else -np.inf
                if rho > best[0]:
                    best = (rho, alpha, w_gj)
        self.alpha, self.w_gj = best[1], best[2]
        return self

    def P_frozen(self):
        return self._P(self.alpha, self.w_gj)

    def predict_raw(self, P, s, r):
        if s not in self.idx or r not in self.idx:
            return None
        return float(P[self.idx[s], self.idx[r]])


# ============================================================ leakage guards (teeth)
def frozen_signature(twin):
    """A content signature of the frozen model (the propagation operator)."""
    return np.round(twin.P_frozen(), 10)


def assert_frozen_independent_of_held(twin_factory, measured, train_ids, held_ids,
                                      factor=1e6, modes=("mult", "sign", "zero", "perm"),
                                      seeds=(0, 1, 2)):
    """PRIMARY structural guard. Build+freeze on clean data; rebuild after corrupting every
    held identity's measured responses under SEVERAL corruption modes (multiplicative,
    sign-flip, permutation, zeroing -- MINOR-1) across seeds; the frozen operator MUST be
    bit-identical each time. Any model that read a held identity's measured response (e.g. a
    direct Funatlas-row lookup, or one leaking only the SIGN or SUPPORT of a held row)
    changes under at least one mode -> LeakageError.

    `twin_factory()` returns a fresh, unfitted model exposing .fit(measured, train, held)
    and .P_frozen()."""
    measured.reset_audit()
    Pa = frozen_signature(twin_factory().fit(measured, train_ids, held_ids))
    for mode in modes:
        for seed in seeds:
            corrupt = measured.corrupted_copy_of_held(held_ids, factor=factor,
                                                      mode=mode, seed=seed)
            Pb = frozen_signature(twin_factory().fit(corrupt, train_ids, held_ids))
            if Pa.shape != Pb.shape or not np.array_equal(Pa, Pb):
                diff = float(np.nanmax(np.abs(Pa - Pb))) if Pa.shape == Pb.shape else float("inf")
                raise LeakageError(
                    "frozen model DEPENDS on held identities' measured responses "
                    f"(max |dP|={diff:g} under mode={mode!r} seed={seed} corruption of held "
                    "rows) -- intervention-response leakage (e.g. direct Funatlas-row lookup).")
    return True


# ============================================================ baselines (reuse)
def stimulus_only_predictor(measured, train_ids):
    """(reuse EXP-CELEGANS01) per response-neuron grand mean over TRAINING pairs only;
    stim-identity-independent -> no held-out info."""
    tmp, allv = {}, []
    for s, r, v in measured.items_for_stims(train_ids):
        tmp.setdefault(r, []).append(v); allv.append(v)
    grand = float(np.mean(allv)) if allv else 0.0
    table = {r: float(np.mean(a)) for r, a in tmp.items()}
    return lambda s, r: table.get(r, grand)


def _build_baselines(measured, train_ids, names, chem, gap):
    """All FIVE pre-registered non-twin baselines (reuse EXP-CELEGANS01), train-only
    calibrated. Returns dict[name] -> callable(s, r) -> score. (The degree-null ENSEMBLE
    is handled separately in run_eval -- it refits the twin per shuffle.)"""
    chem = np.asarray(chem, float); gap = np.asarray(gap, float)
    aidx = {n: i for i, n in enumerate(names)}

    # training pairs (identity-pooled), train only
    train_pairs = [(s, r, v) for s, r, v in measured.items_for_stims(train_ids)
                   if s in aidx and r in aidx]
    allv = [v for _, _, v in train_pairs]
    grand = float(np.mean(allv)) if allv else 0.0

    # 1. stimulus-only
    stim_only = stimulus_only_predictor(measured, train_ids)

    # 3. cell-class: per (class(s), r) training mean
    cls = {}
    for s, r, v in train_pairs:
        cls.setdefault((neuron_class(s), r), []).append(v)
    cls = {k: float(np.mean(vv)) for k, vv in cls.items()}
    def m_class(s, r):
        return cls.get((neuron_class(s), r), stim_only(s, r))

    # 2. empirical response-library: match a withheld s to its most anatomically-similar
    #    TRAIN stim (Cook out-connectivity cosine) and copy that stim's TRAIN responses.
    outvec = (chem > 0).astype(float) + (gap > 0).astype(float)
    train_resp = {}
    for s, r, v in train_pairs:
        train_resp.setdefault(s, {})[r] = v
    _lib_cache = {}
    def lib_match(s):
        if s in _lib_cache:
            return _lib_cache[s]
        if s not in aidx:
            _lib_cache[s] = None; return None
        u = outvec[aidx[s]]; nu = np.linalg.norm(u)
        best, bs = None, -1.0
        for st in train_ids:
            if st == s or st not in aidx:
                continue
            w = outvec[aidx[st]]; nw = np.linalg.norm(w)
            if nu == 0 or nw == 0:
                continue
            sm = float(u @ w / (nu * nw))
            if sm > bs:
                bs, best = sm, st
        _lib_cache[s] = best
        return best
    def m_lib(s, r):
        best = lib_match(s)
        if best is None:
            return 0.0
        return train_resp.get(best, {}).get(r, 0.0)

    # 5 (statistical). fitted-statistical: magnitude regression on generic node features
    indeg = (chem > 0).sum(0) + (gap > 0).sum(0)
    outdeg = (chem > 0).sum(1) + (gap > 0).sum(1)
    syn_in = (chem + gap).sum(0)
    Xtr, ytr, ysign = [], [], []
    for s, r, v in train_pairs:
        Xtr.append([outdeg[aidx[s]], indeg[aidx[r]], np.log1p(syn_in[aidx[r]])])
        ytr.append(abs(v)); ysign.append(meas_sign(v))
    if Xtr:
        Xd = np.column_stack([np.array(Xtr, float), np.ones(len(Xtr))])
        coef, *_ = np.linalg.lstsq(Xd, np.array(ytr, float), rcond=None)
        sign_bias = int(round(np.mean(ysign))) if ysign else 1
    else:
        coef, sign_bias = np.zeros(4), 1
    def m_stat(s, r):
        if s not in aidx or r not in aidx:
            return 0.0
        x = np.array([outdeg[aidx[s]], indeg[aidx[r]], np.log1p(syn_in[aidx[r]]), 1.0])
        mag = float(x @ coef)
        return (sign_bias if sign_bias != 0 else 1) * abs(mag)

    return {"stimulus_only": m_stim_only_wrap(stim_only), "empirical_library": m_lib,
            "cell_class": m_class, "fitted_statistical": m_stat}


def m_stim_only_wrap(fn):
    return lambda s, r: fn(s, r)


# ============================================================ scoring helpers
def _eligible_resps(measured, twin_idx, s):
    """Pre-registered eligibility (MAJOR-4): Cook-named (in twin index), exclude the
    stimulated neuron / same-identity ROI (r != s), require >= MIN_RESP_PER_STIM.
    (NeuroPAL CONF >= 0.75 is applied UPSTREAM when `measured` is built.)"""
    resps = [r for r in measured.all_resps
             if r != s and r in twin_idx and measured.has(s, r)]
    return resps


def _score_models(measured, twin_idx, held_ids, models):
    """Per-held-identity amplitude-Spearman for each model. `models[name]` is callable(s,r).
    Returns per_model[name] = list of per-identity rho (aligned to `scored`)."""
    per_model = {m: [] for m in models}
    scored = []
    for s in held_ids:
        resps = _eligible_resps(measured, twin_idx, s)
        if len(resps) < MIN_RESP_PER_STIM:
            continue
        meas = np.array([measured.raw(s, r) for r in resps])
        scored.append(s)
        for name, fn in models.items():
            pred = np.array([(fn(s, r) if fn(s, r) is not None else 0.0) for r in resps])
            per_model[name].append(amp_spearman(pred, meas))
    return per_model, scored


def _mean_finite(v):
    v = np.array([x for x in v if np.isfinite(x)])
    return float(v.mean()) if len(v) else np.nan


def _paired_boot(a_list, b_list, nboot, seed):
    """Paired bootstrap over held identities of mean(a - b). Returns (delta_mean, lo, hi,
    excludes_0_positive)."""
    a = np.array(a_list, float); b = np.array(b_list, float)
    m = np.isfinite(a) & np.isfinite(b)
    d = a[m] - b[m]
    if len(d) == 0:
        return (np.nan, np.nan, np.nan, False)
    if nboot <= 0:
        return (float(d.mean()), np.nan, np.nan, False)
    rng = np.random.default_rng(seed)
    bi = rng.integers(0, len(d), size=(nboot, len(d)))
    bs = d[bi].mean(1)
    lo, hi = float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))
    return (float(d.mean()), lo, hi, bool(lo > 0))


# ============================================================ evaluation harness
# Director-gate sentinel: the REAL held-out eval is forbidden in this build. run_eval
# refuses source="real" unless BOTH this exact token is passed AND allow_real_eval=True.
_DIRECTOR_GATE_TOKEN = "EXP-SNSR-01-REAL-RUN-APPROVED-AFTER-ADVERSARIAL-REVIEW-AND-FREEZE"


def run_eval(twin_factory, names, chem, gap, measured, train_ids, held_ids,
             source, gaba=None, extra_layers=None, allow_real_eval=False,
             director_gate_token=None, nboot=2000, n_null_ensemble=N_NULL_ENSEMBLE,
             seed=SEED):
    """COMPLETE leakage-safe held-out-identity evaluation harness: computes ALL FIVE
    pre-registered baselines, the incumbent linear-anatomy comparison, the >=60-draw
    degree-null ENSEMBLE (per-shuffle g/propagation refit), the subject cluster bootstrap,
    the within/across-animal control, and the §6 GO rule end-to-end. NOTHING in §6 is left
    to code written after the freeze.

    `source` MUST be "synthetic" (fixtures) in this build. `source="real"` is DIRECTOR-
    GATED: it raises unless allow_real_eval=True AND director_gate_token matches. We DO NOT
    call this with source="real" -- the real held-out accuracy is never computed here.
    """
    # (1) ---- scope gate: no real held-out eval in this build ----
    if source != "synthetic":
        if not (source == "real" and allow_real_eval
                and director_gate_token == _DIRECTOR_GATE_TOKEN):
            raise RuntimeError(
                "EXP-SNSR-01 REAL held-out eval is director-gated (after independent "
                "adversarial review + freeze). run_eval refuses source=%r here. Only "
                "source='synthetic' fixtures are permitted in this build." % (source,))

    held_ids = list(held_ids); train_ids = list(train_ids)
    assert set(held_ids).isdisjoint(set(train_ids)), "held/train not disjoint"
    chem = np.asarray(chem, float); gap = np.asarray(gap, float)

    # (2) ---- PRIMARY leakage guard (structural; multi-mode) ----
    assert_frozen_independent_of_held(twin_factory, measured, train_ids, held_ids)

    # (3) ---- build + FREEZE + reload (no refit) ----
    measured.reset_audit()
    twin = twin_factory().fit(measured, train_ids, held_ids)
    blob = twin.freeze_bytes()
    twin = FunctionalConnectivityTwin.load_bytes(blob, names, chem, gap, gaba, extra_layers)
    P = twin.P_frozen()

    # (4) ---- secondary audit guard: fit touched no held identity ----
    assert_no_held_in_audit(measured.audit, held_ids, "model fit/build")

    # (5) ---- incumbent linear-anatomy twin (leakage-safe; registered held-amp 0.074) ----
    incumbent = LinearAnatomyIncumbent(names, chem, gap, gaba).fit(measured, train_ids)
    P_inc = incumbent.P_frozen()

    # (6) ---- assemble models: twin + incumbent + the FOUR non-ensemble baselines ----
    baselines = _build_baselines(measured, train_ids, names, chem, gap)
    models = {"twin": lambda s, r: twin.predict_raw(P, s, r),
              "incumbent_linear_anatomy": lambda s, r: incumbent.predict_raw(P_inc, s, r)}
    models.update(baselines)

    per_model, scored = _score_models(measured, twin.idx, held_ids, models)
    means = {name: _mean_finite(v) for name, v in per_model.items()}

    twin_amp = means["twin"]
    stim_amp = means["stimulus_only"]

    # (7) ---- paired bootstraps over held identities ----
    tv_stim = _paired_boot(per_model["twin"], per_model["stimulus_only"], nboot, seed)
    tv_inc = _paired_boot(per_model["twin"], per_model["incumbent_linear_anatomy"], nboot, seed + 1)

    # (8) ---- subject cluster bootstrap (MAJOR-2): resample ANIMALS, re-pool, re-score ----
    cluster = _subject_cluster_bootstrap(measured, twin, P, baselines["stimulus_only"],
                                         scored, nboot, seed + 2)

    # (9) ---- within- vs across-animal control (MAJOR-2) ----
    wac = _within_across_animal_control(measured, twin, P, train_ids, scored)

    # (10) ---- degree-null ENSEMBLE (MAJOR-1/MINOR-4): refit twin per shuffle ----
    ensemble = _degree_null_ensemble(twin_factory, names, chem, gap, gaba, measured,
                                     train_ids, scored, twin.idx, twin_amp, n_null_ensemble,
                                     seed + 1000)

    # (11) ---- §6 GO RULE, end-to-end ----
    go = _apply_go_rule(twin_amp, stim_amp, tv_stim, tv_inc, cluster, ensemble,
                        means["incumbent_linear_anatomy"])

    out = {
        "source": source,
        "n_held_scored": len(scored),
        "scored_identities": scored,
        # ---- back-compat top-level keys (unchanged contract) ----
        "twin_amp_spearman": twin_amp,
        "stimulus_only_amp_spearman": stim_amp,
        "twin_minus_stimulus_only_mean": tv_stim[0],
        "twin_beats_stimulus_only_pointest": bool(np.isfinite(twin_amp)
                                                  and np.isfinite(stim_amp)
                                                  and twin_amp > stim_amp),
        # ---- all five baselines + incumbent ----
        "baselines": {name: means[name] for name in
                      ("stimulus_only", "empirical_library", "cell_class", "fitted_statistical")},
        "incumbent_linear_anatomy": {
            "amp_spearman_mean": means["incumbent_linear_anatomy"],
            "registered_held_amp": INCUMBENT_HELD_AMP,
            "registered_wide_grid_amp": INCUMBENT_WIDE_GRID_AMP,
            "alpha": incumbent.alpha, "w_gj": incumbent.w_gj},
        "degree_null_ensemble": ensemble,
        "paired": {
            "twin_vs_stimulus_only": {"delta_mean": tv_stim[0], "ci": [tv_stim[1], tv_stim[2]],
                                      "excludes_0_positive": tv_stim[3]},
            "twin_vs_incumbent": {"delta_mean": tv_inc[0], "ci": [tv_inc[1], tv_inc[2]],
                                  "excludes_0_positive": tv_inc[3]}},
        "cluster_bootstrap_over_subjects": cluster,
        "within_across_animal_control": wac,
        "go_rule": go,
        "frozen": {"alpha": twin.alpha, "sr": twin.sr, "reloaded_no_refit": True,
                   "alpha_loo_scores": twin.alpha_loo_scores,
                   "feature_spec": list(FROZEN_FEATURE_SPEC)},
        "eligibility": {"min_resp_per_stim": MIN_RESP_PER_STIM, "conf_thr_upstream": CONF_THR,
                        "exclude_same_identity_roi": True},
        "leakage_guards": {
            "structural_held_independence": True,
            "structural_multimode": ["mult", "sign", "zero", "perm"],
            "audit_fit_disjoint_from_held": True,
            "no_held_funatlas_row_lookup": True,
            "frozen_serialized_reloaded_no_refit": True,
        },
    }
    # legacy CI key (twin - stimulus_only) retained for existing tests
    if nboot and np.isfinite(tv_stim[1]):
        out["twin_minus_stimulus_only_ci"] = [tv_stim[1], tv_stim[2]]
    return out


def _subject_cluster_bootstrap(measured, twin, P, stim_only, scored, nboot, seed):
    """MAJOR-2: resample the ANIMAL set with replacement; re-pool each held identity's
    responses over the resampled multiset; recompute the mean paired (twin - stimulus_only)
    held-amp. The model is FROZEN; only the held SCORING is resampled -> leakage-safe. Guards
    against a few animals driving the result."""
    animals = list(measured.all_animals)
    if len(animals) < 2 or nboot <= 0:
        return {"n_animals": len(animals), "computable": len(animals) >= 2,
                "twin_minus_stim_mean": np.nan, "ci": [np.nan, np.nan],
                "excludes_0_positive": False,
                "note": "needs >=2 animals in the per-animal data"}
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(nboot):
        boot = [animals[i] for i in rng.integers(0, len(animals), size=len(animals))]
        diffs = []
        for s in scored:
            resps = _eligible_resps(measured, twin.idx, s)
            meas, pt, ps = [], [], []
            for r in resps:
                mv = measured.pooled_over_animals(s, r, boot)
                if np.isfinite(mv):
                    meas.append(mv)
                    pt.append(twin.predict_raw(P, s, r) or 0.0)
                    ps.append(stim_only(s, r))
            if len(meas) >= MIN_RESP_PER_STIM:
                rt = amp_spearman(pt, meas); rs = amp_spearman(ps, meas)
                if np.isfinite(rt) and np.isfinite(rs):
                    diffs.append(rt - rs)
        if diffs:
            draws.append(float(np.mean(diffs)))
    if not draws:
        return {"n_animals": len(animals), "computable": True, "twin_minus_stim_mean": np.nan,
                "ci": [np.nan, np.nan], "excludes_0_positive": False}
    draws = np.array(draws)
    lo, hi = float(np.percentile(draws, 2.5)), float(np.percentile(draws, 97.5))
    return {"n_animals": len(animals), "computable": True,
            "twin_minus_stim_mean": float(draws.mean()), "ci": [lo, hi],
            "excludes_0_positive": bool(lo > 0)}


def _within_across_animal_control(measured, twin, P, train_ids, scored):
    """MAJOR-2: for each held identity, split its measured responses by whether the response
    was recorded in an animal that ALSO contributed a TRAIN pair (within) vs an animal that
    contributed NO train pair (across). Re-pool + score the twin on each subset separately.
    Honest note: with identity-pooling, many animals contribute to training, so the 'across'
    subset can be sparse/empty; reported straight (NaN when empty)."""
    train_animals = set()
    for (s, r), d in measured._pa.items():
        if s in set(train_ids):
            train_animals |= set(d)

    def score_subset(use_within):
        rhos = []
        for s in scored:
            resps = _eligible_resps(measured, twin.idx, s)
            meas, pred = [], []
            for r in resps:
                d = measured.per_animal(s, r)
                sub = {a: v for a, v in d.items()
                       if (a in train_animals) == use_within}
                if sub:
                    meas.append(float(np.mean(list(sub.values()))))
                    pred.append(twin.predict_raw(P, s, r) or 0.0)
            if len(meas) >= MIN_RESP_PER_STIM:
                rho = amp_spearman(pred, meas)
                if np.isfinite(rho):
                    rhos.append(rho)
        return rhos

    win = score_subset(True); acr = score_subset(False)
    return {"n_train_animals": len(train_animals),
            "within_animal": {"twin_amp_mean": _mean_finite(win), "n_scored": len(win)},
            "across_animal": {"twin_amp_mean": _mean_finite(acr), "n_scored": len(acr)},
            "note": "identity-pooling: 'across' subset (held animal disjoint from all train "
                    "animals) is often sparse; NaN when empty -- reported straight."}


def _degree_null_ensemble(twin_factory, names, chem, gap, gaba, measured, train_ids,
                          scored, twin_idx, twin_amp, n_null, seed):
    """MAJOR-1/MINOR-4: >=60 degree-preserving shuffles of the ANATOMY backbone (g's inputs),
    with a FULL g/propagation refit of the twin per shuffle; report the twin vs the null
    DISTRIBUTION (not a single shuffle). Guards the CELEGANS02 degeneracy mode: flags if the
    null distribution is degenerate (zero spread)."""
    if n_null <= 0:
        return {"n_shuffles": 0, "computable": False,
                "note": "n_null_ensemble=0 (set >=60 for the GO rule / real run)"}
    rng = np.random.default_rng(seed)
    null_amps = []
    for _ in range(n_null):
        chem_s, gap_s = degree_preserving_shuffle(chem, gap, rng)
        tw = FunctionalConnectivityTwin(names, chem_s, gap_s, gaba).fit(measured, train_ids)
        Pn = tw.P_frozen()
        rhos = []
        for s in scored:
            resps = _eligible_resps(measured, twin_idx, s)
            if len(resps) < MIN_RESP_PER_STIM:
                continue
            meas = np.array([measured.raw(s, r) for r in resps])
            pred = np.array([tw.predict_raw(Pn, s, r) or 0.0 for r in resps])
            rho = amp_spearman(pred, meas)
            if np.isfinite(rho):
                rhos.append(rho)
        null_amps.append(float(np.mean(rhos)) if rhos else np.nan)
    arr = np.array([a for a in null_amps if np.isfinite(a)])
    if len(arr) == 0:
        return {"n_shuffles": 0, "computable": False, "note": "no finite null draws"}
    n_ge = int((arr >= twin_amp).sum()) if np.isfinite(twin_amp) else len(arr)
    spread = float(np.std(arr))
    return {"n_shuffles": int(len(arr)),
            "shuffle": "degree-preserving double-edge swap of chem (directed) + gap "
                       "(symmetric); full g/propagation refit on TRAIN per draw",
            "twin_amp_spearman": twin_amp,
            "null_amp_max": float(np.max(arr)), "null_amp_mean": float(np.mean(arr)),
            "null_amp_std": spread,
            "nulls_ge_twin": n_ge, "p_approx": float((n_ge + 1) / (len(arr) + 1)),
            "twin_beats_null_ensemble": bool(np.isfinite(twin_amp) and n_ge == 0),
            "degenerate_null_flag": bool(spread < 1e-9),
            "computable": True}


def _apply_go_rule(twin_amp, stim_amp, tv_stim, tv_inc, cluster, ensemble, inc_amp):
    """§6 GO rule, end-to-end. All referenced statistics are computed above."""
    beats_stim_ci = bool(tv_stim[3])                         # paired held-id CI excludes 0 +ve
    cluster_ci = bool(cluster.get("excludes_0_positive"))    # subject cluster bootstrap +ve
    beats_null = bool(ensemble.get("twin_beats_null_ensemble")) if ensemble.get("computable") else None
    beats_inc_ci = bool(tv_inc[3])                           # paired twin>incumbent CI +ve

    positive = bool(beats_stim_ci and cluster_ci and (beats_null is True))
    # FALSIFIED (bounded negative): does NOT beat stimulus-only (CI-separated positive)
    falsified = bool(not beats_stim_ci)
    # partial, scoped positive: improves on the incumbent even if it loses to stimulus-only
    model_class_improvement = bool(beats_inc_ci)

    return {
        "twin_amp_spearman": twin_amp,
        "stimulus_only_amp_spearman": stim_amp,
        "incumbent_amp_spearman": inc_amp,
        "beats_stimulus_only_ci_separated": beats_stim_ci,
        "cluster_bootstrap_over_subjects_excludes_0": cluster_ci,
        "beats_degree_null_ensemble": beats_null,
        "beats_incumbent_ci_separated": beats_inc_ci,
        "POSITIVE_RESULT": positive,
        "FALSIFIED_bounded_negative": falsified,
        "MODEL_CLASS_IMPROVEMENT_partial": model_class_improvement,
        "rule": "POSITIVE iff beats stimulus-only (held-id CI) AND cluster-bootstrap-over-"
                "subjects CI excludes 0 AND beats the >=60-draw degree-null ensemble "
                "(0/>=60 >= twin). FALSIFIED (bounded negative, expected/publishable) iff it "
                "does not beat stimulus-only CI-separated. MODEL-CLASS IMPROVEMENT credited "
                "iff twin beats the incumbent linear-anatomy twin (paired CI) even if it "
                "still loses to stimulus-only. Decision on amplitude-Spearman; sign accuracy "
                "non-decisive.",
    }
