"""EXP-SNSR-02 — HOP-STRATIFIED beyond-first-hop held-out causal-response prediction.

This module EXTENDS the FROZEN EXP-SNSR-01 harness (`snsr01_twin.py`). It REUSES, unchanged,
the frozen functional-connectivity twin (`FunctionalConnectivityTwin` = the M2 propagation
twin of the ladder), the frozen amplitude-Spearman metric, the audited `MeasuredFunctional`
channel, the committed-split discipline, both leakage guards (structural multi-mode + audit),
the paired bootstrap, and the subject cluster bootstrap. It ADDS ONLY the new EXP-SNSR-02
pieces described in `EXP-SNSR-02_DESIGN.md`:

  1. Hop-distance stratification (BFS on the KNOWN Cook connectome; anatomy-only, leakage-safe).
  2. A capacity-pinned model LADDER: M0 stimulus-only, M1 first-hop-only (g, NO propagation),
     M2 = the FROZEN SNSR-01 propagation twin (reused UNCHANGED, not re-tuned), M3 explicit-2-hop.
  3. A DEEP-SCRAMBLE null ensemble (>=60 draws): freezes every scored stimulus's monosynaptic
     out-row, degree-preservingly swaps ONLY downstream/interior edges, refits g+propagation.
  4. Hop-stratified split-conformal predictive-uncertainty intervals (widths calibrated on
     TRAIN leave-one-identity-out g-imputed residuals ONLY; held never touches the widths).

ABSOLUTE SCOPE LIMIT (reused from SNSR-01, R2 discipline): `run_eval_v2` refuses source="real"
unless the director gate flag + token are explicitly set. The REAL >=2-hop held-out eval is NOT
run here; only synthetic/leakage fixtures are permitted in this build.

LEAKAGE INVARIANTS (extended from the four SNSR-01 constraints; enforced in code + fixtures):
  * Hop strata are defined from ANATOMY ONLY (Cook chem/gap). Held RESPONSES never define a
    stratum -> strata are bit-identical under held-response corruption.
  * M1 (first-hop-only) and the deep-scramble null go through the SAME structural
    (`assert_frozen_independent_of_held`) and audit (`assert_no_held_in_audit`) guards as M2.
  * Conformal interval widths q_{H,delta} are set on TRAIN LOO residuals ONLY -> corrupting a
    held response leaves the frozen widths bit-identical.
  * Stratified scoring is SCORING-SIDE SUBSETTING ONLY (the ">=2-hop subset" recomputes the
    frozen amp-Spearman over a response subset; it keeps audit ∩ held = ∅).

HONESTY (unchanged ceiling): PREDICTION, not reconstruction. [MEASURED] = connectome topology,
NeuroPAL identity, DF/F, stim identity, graph hop-distance (derived from measured anatomy).
[INFERRED] = functional edge weights/kernels, the polysynaptic contribution. A fitted
propagation model != recovered wiring, != single-synapse weights, != memory/identity. The
honest prior is that the advantage is a FIRST-HOP structure->function correction; this harness
is built to make a FALSE DEEP-POSITIVE HARDER, not easier.
"""
import collections
import pickle

import numpy as np

import snsr01_twin as T   # the FROZEN EXP-SNSR-01 harness (reused verbatim)

# ----- reuse frozen constants (pin DOF / eligibility to SNSR-01) -----
SEED = T.SEED
MIN_RESP_PER_STIM = T.MIN_RESP_PER_STIM        # 5, pinned to SNSR-01 / CELEGANS01
ALPHA_GRID = T.ALPHA_GRID                       # M2's frozen propagation-depth grid
N_NULL_ENSEMBLE = T.N_NULL_ENSEMBLE             # >=60 for the GO rule / real run

# M3's single extra coefficient (the +1 DOF, same budget as M2's alpha). FROZEN grid; includes
# 0.0 so M3 can HONESTLY collapse to the first-hop map when there is no 2-hop signal (no DOF
# search to rescue a positive). beta is selected by leave-one-TRAIN-identity-out, DEEP objective.
BETA_GRID = (0.0, 0.25, 0.5, 1.0)

# hop strata (anatomy-only labels)
FIRST = "FIRST"       # d(s,r) == 1 (monosynaptic / first hop)
DEEP = "DEEP"         # d(s,r) >= 2 (polysynaptic) -- the beyond-first-hop stratum
D2 = "D2"             # d(s,r) == 2 (secondary fine stratum)
D3PLUS = "D3PLUS"     # d(s,r) >= 3 (secondary fine stratum)
DISC = "DISC"         # d(s,r) == inf (disconnected; none occur on DANDI 001075)

# Director-gate sentinel: the REAL >=2-hop held-out eval is forbidden in this build.
_DIRECTOR_GATE_TOKEN_V2 = \
    "EXP-SNSR-02-REAL-RUN-APPROVED-AFTER-FREEZE-AND-INDEPENDENT-ADVERSARIAL-REVIEW"


# ============================================================ 1. hop-distance BFS (anatomy-only)
def hop_distances(names, chem, gap):
    """Directed BFS shortest-path hop distance on the BINARIZED Cook graph. Chemical edges are
    directed pre->post (chem[i,j] > 0 => i->j); gap edges are symmetric (gap already symmetrized
    by the Cook loader). Returns an (n, n) float matrix `dist` with dist[s, r] = #hops from s to
    r, dist[s, s] = 0, and np.inf where r is unreachable from s.

    LEAKAGE-SAFE BY CONSTRUCTION: depends ONLY on (names, chem, gap) -- the KNOWN anatomy the
    experimenter has for held identities (CELEGANS01_REVIEW check 1). It NEVER reads a measured
    response, so hop strata are identical whether or not held responses are corrupted. The twin
    itself already uses this connectome, so stratification introduces NO new information."""
    chem = np.asarray(chem, float)
    gap = np.asarray(gap, float)
    n = len(names)
    succ = [set() for _ in range(n)]
    for i in range(n):
        for j in np.nonzero(chem[i] > 0)[0]:
            succ[i].add(int(j))
        for j in np.nonzero(gap[i] > 0)[0]:
            succ[i].add(int(j))                 # gap symmetric -> undirected reachability
    dist = np.full((n, n), np.inf)
    for s in range(n):
        dist[s, s] = 0.0
        dq = collections.deque([s])
        while dq:
            u = dq.popleft()
            for v in succ[u]:
                if np.isinf(dist[s, v]):
                    dist[s, v] = dist[s, u] + 1.0
                    dq.append(v)
    return dist


def stratum_of(dist, idx, s, r):
    """Coarse stratum label for a (stim, response) pair from anatomy only."""
    if s not in idx or r not in idx:
        return None
    d = dist[idx[s], idx[r]]
    if np.isinf(d):
        return DISC
    if d == 1:
        return FIRST
    if d >= 2:
        return DEEP
    return None            # d == 0 (same node; excluded anyway by r != s)


def _in_stratum(dist, idx, s, r, which):
    """Predicate: is (s,r) in stratum `which` ({FIRST, DEEP, D2, D3PLUS, DISC})?"""
    if s not in idx or r not in idx:
        return False
    d = dist[idx[s], idx[r]]
    if which == FIRST:
        return d == 1
    if which == DEEP:
        return (not np.isinf(d)) and d >= 2
    if which == D2:
        return d == 2
    if which == D3PLUS:
        return (not np.isinf(d)) and d >= 3
    if which == DISC:
        return bool(np.isinf(d))
    raise ValueError(f"unknown stratum {which!r}")


def hop_stratum_counts(dist, idx, measured, identities):
    """Diagnostic (anatomy + eligibility counts only -- NO fit, NO response VALUE read): per
    identity, the number of ELIGIBLE response neurons in each coarse stratum. Used only for
    power/feasibility reporting; never for selection."""
    out = {}
    for s in identities:
        resps = T._eligible_resps(measured, idx, s)
        c = {FIRST: 0, DEEP: 0, D2: 0, D3PLUS: 0, DISC: 0}
        for r in resps:
            for w in (FIRST, DEEP, D2, D3PLUS, DISC):
                if _in_stratum(dist, idx, s, r, w):
                    c[w] += 1
        out[s] = c
    return out


# ============================================================ 2. the model LADDER
class M1FirstHopOnly:
    """M1 -- FIRST-HOP-ONLY model (the shallow class the richer class must beat on DEEP).

    M1(s,r) = g(features(s->r)), the SAME frozen 6-coefficient structure->function edge map `g`
    as the twin (reused), applied DIRECTLY with NO propagation (the alpha->0 limit). For a
    >=2-hop pair chem = gap = 0, so M1 collapses to `same_class*c + gaba*c + bias` -- it has, BY
    CONSTRUCTION, ZERO polysynaptic routing information off the first hop. Capacity: 6 DOF (g),
    nested in and capacity-pinned to M2. Leakage-safe: `g` is fit on TRAIN only (audited)."""

    def __init__(self, names, chem, gap, gaba=None, extra_layers=None):
        self._twin = T.FunctionalConnectivityTwin(names, chem, gap, gaba, extra_layers)
        self.names = self._twin.names
        self.idx = self._twin.idx
        self.coef = None

    def fit(self, measured, train_ids, held_ids=()):
        # identical g least-squares as the twin -> M1.coef is bit-identical to M2.coef
        self.coef, *_ = self._twin._fit_g(measured, train_ids)
        return self

    def freeze_bytes(self):
        return pickle.dumps({"coef": self.coef})

    def P_frozen(self):
        """The g-imputed FIRST-HOP operator -- NO propagation."""
        return self._twin._impute_matrix(self.coef)

    def predict_raw(self, P, s, r):
        if s not in self.idx or r not in self.idx:
            return None
        return float(P[self.idx[s], self.idx[r]])


class M3Explicit2Hop:
    """M3 -- EXPLICIT 2-HOP model (the confirmatory richer class).

    M3(s,r) = g(s->r) + beta * sum_m g(s->m) * w_meas(m->r)  over TRAIN neurons m,

    where `g` is the SAME frozen 6-coefficient edge map (reused -> 6 shared DOF) and `w_meas` is
    the MEASURED functional weight of TRAIN identities m (audited, TRAIN-only). The single extra
    coefficient beta (the +1 DOF, same budget as M2's alpha) is selected by leave-one-TRAIN-
    identity-out against the DEEP-stratum objective (held never touches fit/selection). Exactly
    2-hop capacity, single interpretable coefficient. beta=0 collapses M3 to M1 (the honest null).
    Leakage-safe: g, w_meas and the beta-LOO objective read TRAIN identities only."""

    def __init__(self, names, chem, gap, gaba=None, dist=None, extra_layers=None):
        self._twin = T.FunctionalConnectivityTwin(names, chem, gap, gaba, extra_layers)
        self.names = self._twin.names
        self.idx = self._twin.idx
        self.dist = dist                      # anatomy-only hop distances (for the DEEP objective)
        self.coef = None
        self.beta = None
        self._G = None
        self._Wm = None
        self.beta_loo_scores = None

    def _measured_train_weights(self, measured, train_ids):
        """w_meas(m->r) for TRAIN identities m (audited, train-only). Rows for non-train m = 0,
        so the 2-hop sum runs over TRAIN interior neurons only."""
        n = len(self.names)
        Wm = np.zeros((n, n))
        for s, r, v in measured.items_for_stims(train_ids):     # AUDITED, train only
            if s in self.idx and r in self.idx:
                Wm[self.idx[s], self.idx[r]] = v
        return Wm

    def _select_beta_loo(self, measured, train_ids, dist):
        """Leave-one-TRAIN-identity-out, DEEP-stratum objective. For each train t: fit g on the
        OTHER train identities, g-impute t's row (t excluded from w_meas, exactly a held row),
        and score t's DEEP (d>=2) measured responses; pick the beta maximising the mean over t of
        the DEEP g-imputed-row amp-Spearman. Held identities NEVER enter."""
        train_ids = list(train_ids)
        scores = {b: [] for b in BETA_GRID}
        for t in train_ids:
            others = [x for x in train_ids if x != t]
            coef_t, *_ = self._twin._fit_g(measured, others)
            G_t = self._twin._impute_matrix(coef_t)
            Wm_t = self._measured_train_weights(measured, others)   # t's row stays g-imputed
            two_hop = G_t @ Wm_t
            ti = self.idx.get(t)
            if ti is None:
                continue
            rr, vv = [], []
            for r, v in measured.items_for_stim(t):                 # AUDITED, t is TRAIN
                ri = self.idx.get(r)
                if ri is None:
                    continue
                if _in_stratum(dist, self.idx, t, r, DEEP):
                    rr.append(ri); vv.append(v)
            if len(rr) < MIN_RESP_PER_STIM:
                continue
            rr = np.asarray(rr, int); vv = np.asarray(vv, float)
            for b in BETA_GRID:
                pred = G_t[ti, rr] + b * two_hop[ti, rr]
                rho = T.amp_spearman(pred, vv)
                if np.isfinite(rho):
                    scores[b].append(rho)
        mean = {b: (float(np.mean(v)) if v else -np.inf) for b, v in scores.items()}
        self.beta_loo_scores = mean
        return max(BETA_GRID, key=lambda b: mean[b])

    def fit(self, measured, train_ids, held_ids=()):
        if self.dist is None:
            raise ValueError("M3Explicit2Hop requires anatomy-only `dist` for the DEEP objective")
        self.coef, *_ = self._twin._fit_g(measured, train_ids)
        self._G = self._twin._impute_matrix(self.coef)
        self._Wm = self._measured_train_weights(measured, train_ids)
        self.beta = self._select_beta_loo(measured, train_ids, self.dist)
        return self

    def freeze_bytes(self):
        return pickle.dumps({"coef": self.coef, "beta": self.beta, "G": self._G, "Wm": self._Wm,
                             "beta_loo_scores": self.beta_loo_scores})

    def P_frozen(self):
        return self._G + self.beta * (self._G @ self._Wm)

    def predict_raw(self, P, s, r):
        if s not in self.idx or r not in self.idx:
            return None
        return float(P[self.idx[s], self.idx[r]])


# ============================================================ 3. deep-scramble null (interior-only)
def deep_scramble(chem, gap, frozen_idx, rng):
    """DEEP-SCRAMBLE of the anatomy backbone that FREEZES every scored stimulus's monosynaptic
    out-row and degree-preservingly swaps ONLY the downstream/interior edges (replaces the weak
    SNSR-01 degree-null for the DEEP claim -- MINOR-4).

    `frozen_idx` = indices of the SCORED STIMULUS identities. Their entire out-row is frozen:
      * chemical: every edge with pre-node in `frozen_idx` is kept EXACTLY (topology + weight);
      * gap (symmetric): every edge touching a frozen node is kept EXACTLY.
    => each scored stimulus's monosynaptic FAN-OUT (its first-hop feature inputs) is bit-identical,
    so first-hop predictions change only through the globally-refit g, never through scrambling
    its own edges. The complement (interior/downstream) edges are degree-preservingly double-edge-
    swapped and their weights permuted AMONG THEMSELVES, isolating SPECIFIC polysynaptic routing.

    Returns (chem_scrambled, gap_scrambled). Anatomy-only: reads NO measured response."""
    chem = np.asarray(chem, float)
    gap = np.asarray(gap, float)
    frozen = set(int(i) for i in frozen_idx)

    def _swap_directed(A):
        pre, post = np.nonzero(A)
        wvec = A[pre, post].astype(float).copy()
        edges = list(zip(pre.tolist(), post.tolist()))
        eset = set(edges)
        swap_pos = [k for k, (u, v) in enumerate(edges) if u not in frozen]
        m = len(swap_pos)
        if m >= 2:
            for _ in range(10 * m):
                a = swap_pos[int(rng.integers(m))]
                b = swap_pos[int(rng.integers(m))]
                if a == b:
                    continue
                u1, v1 = edges[a]; u2, v2 = edges[b]
                if u1 == u2 or v1 == v2 or u1 == v2 or u2 == v1:
                    continue
                if (u1, v2) in eset or (u2, v1) in eset:
                    continue
                eset.discard((u1, v1)); eset.discard((u2, v2))
                eset.add((u1, v2)); eset.add((u2, v1))
                edges[a] = (u1, v2); edges[b] = (u2, v1)
            sw = [wvec[k] for k in swap_pos]
            rng.shuffle(sw)                               # permute interior weights only
            for k, val in zip(swap_pos, sw):
                wvec[k] = val
        out = np.zeros_like(A)
        for (u, v), ww in zip(edges, wvec):
            out[u, v] = ww
        return out

    def _swap_sym(A):
        n = A.shape[0]
        iu = np.triu_indices(n, 1)
        pre, post = iu
        mask = A[pre, post] > 0
        wvec = A[pre, post][mask].astype(float).copy()
        edges = list(zip(pre[mask].tolist(), post[mask].tolist()))
        eset = set(edges)
        swap_pos = [k for k, (u, v) in enumerate(edges)
                    if u not in frozen and v not in frozen]
        m = len(swap_pos)
        if m >= 2:
            for _ in range(10 * m):
                a = swap_pos[int(rng.integers(m))]
                b = swap_pos[int(rng.integers(m))]
                if a == b:
                    continue
                u1, v1 = edges[a]; u2, v2 = edges[b]
                if len({u1, v1, u2, v2}) < 4:
                    continue
                ne1 = tuple(sorted((u1, v2))); ne2 = tuple(sorted((u2, v1)))
                if ne1 in eset or ne2 in eset:
                    continue
                eset.discard(tuple(sorted((u1, v1)))); eset.discard(tuple(sorted((u2, v2))))
                eset.add(ne1); eset.add(ne2)
                edges[a] = ne1; edges[b] = ne2
            sw = [wvec[k] for k in swap_pos]
            rng.shuffle(sw)
            for k, val in zip(swap_pos, sw):
                wvec[k] = val
        out = np.zeros_like(A)
        for (u, v), ww in zip(edges, wvec):
            out[u, v] = ww; out[v, u] = ww
        return out

    return _swap_directed(chem), _swap_sym(gap)


def _deep_scramble_null_ensemble(names, chem, gap, gaba, measured, train_ids, scored, dist,
                                 twin_idx, twin_deep_amp, n_null, seed):
    """>=60 deep-scramble draws; FULL g/propagation refit of the twin per draw; score the twin's
    DEEP-stratum amp-Spearman against the null DISTRIBUTION. Twin beats the deep-scramble null
    (0/>=60 >= twin on DEEP) => SPECIFIC polysynaptic wiring (not degree, not first-hop, not
    same_class) carries held deep signal. Retains the degenerate-spread flag + p_approx."""
    if n_null <= 0:
        return {"n_shuffles": 0, "computable": False,
                "note": "n_null=0 (set >=60 for the GO rule / real run)"}
    frozen_idx = [twin_idx[s] for s in scored if s in twin_idx]
    rng = np.random.default_rng(seed)
    null_amps = []
    for _ in range(n_null):
        chem_s, gap_s = deep_scramble(chem, gap, frozen_idx, rng)
        tw = T.FunctionalConnectivityTwin(names, chem_s, gap_s, gaba).fit(measured, train_ids)
        Pn = tw.P_frozen()
        rhos = []
        for s in scored:
            resps = [r for r in T._eligible_resps(measured, twin_idx, s)
                     if _in_stratum(dist, twin_idx, s, r, DEEP)]
            if len(resps) < MIN_RESP_PER_STIM:
                continue
            meas = np.array([measured.raw(s, r) for r in resps])
            pred = np.array([tw.predict_raw(Pn, s, r) or 0.0 for r in resps])
            rho = T.amp_spearman(pred, meas)
            if np.isfinite(rho):
                rhos.append(rho)
        null_amps.append(float(np.mean(rhos)) if rhos else np.nan)
    arr = np.array([a for a in null_amps if np.isfinite(a)])
    if len(arr) == 0:
        return {"n_shuffles": 0, "computable": False, "note": "no finite null draws"}
    n_ge = int((arr >= twin_deep_amp).sum()) if np.isfinite(twin_deep_amp) else len(arr)
    spread = float(np.std(arr))
    return {"n_shuffles": int(len(arr)),
            "shuffle": "DEEP-scramble: freeze scored-stim monosynaptic out-rows (chem rows + gap "
                       "edges touching a scored stim); degree-preserving double-edge-swap of the "
                       "interior/downstream edges only; full g/propagation refit on TRAIN per draw",
            "twin_deep_amp_spearman": twin_deep_amp,
            "null_deep_amp_max": float(np.max(arr)), "null_deep_amp_mean": float(np.mean(arr)),
            "null_deep_amp_std": spread,
            "nulls_ge_twin": n_ge, "p_approx": float((n_ge + 1) / (len(arr) + 1)),
            "twin_beats_deep_scramble_null": bool(np.isfinite(twin_deep_amp) and n_ge == 0),
            "degenerate_null_flag": bool(spread < 1e-9),
            "computable": True}


# ============================================================ 4. hop-stratified split-conformal
def conformal_widths_train_only(twin, measured, train_ids, dist, deltas=(0.2, 0.1)):
    """Split-conformal interval half-widths q_{H,delta} CALIBRATED ON TRAIN LOO g-imputed-row
    residuals ONLY (held never touches the widths). For each TRAIN identity t: fit g on the OTHER
    train identities, g-impute t's row (exactly the held regime), propagate at the twin's FROZEN
    alpha, and collect residuals e = |DF/F_meas| - |pred| for t's responses, STRATIFIED by hop
    distance. q_{H,delta} = the (1-delta) empirical quantile of |e| within stratum H.

    LEAKAGE-SAFE: reads TRAIN identities only (`items_for_stim(t)` for train t); the quantiles
    depend on no held response -> corrupting held leaves the widths bit-identical."""
    train_ids = list(train_ids)
    resid = {FIRST: [], DEEP: []}
    per_id_pred = {}            # diagnostic: per train id, (r, |pred|) -- NOT used for widths
    for t in train_ids:
        others = [x for x in train_ids if x != t]
        coef_t, *_ = twin._fit_g(measured, others)
        W_t = twin._assemble_W(coef_t, measured, others)       # t's row stays g-imputed
        sr_t = twin._train_sr(W_t, others)
        P_t = twin._propagate(W_t, twin.alpha, sr_t)           # FROZEN alpha (held regime)
        ti = twin.idx.get(t)
        if ti is None:
            continue
        for r, v in measured.items_for_stim(t):                # AUDITED, t is TRAIN
            ri = twin.idx.get(r)
            if ri is None:
                continue
            pred = float(P_t[ti, ri])
            st = stratum_of(dist, twin.idx, t, r)
            if st in resid:
                resid[st].append(abs(abs(v) - abs(pred)))
                per_id_pred.setdefault(t, []).append((r, abs(pred)))
    q = {}
    for H in (FIRST, DEEP):
        arr = np.asarray(resid[H], float)
        for d in deltas:
            q[(H, d)] = float(np.quantile(np.abs(arr), 1.0 - d)) if arr.size else np.nan
    return q, {H: len(resid[H]) for H in resid}


def _winkler_score(lo, hi, y, delta):
    """Interval (Winkler) score for a (1-delta) interval [lo, hi] and observation y. A narrow-
    but-missing (overconfident) interval is penalised: width + (2/delta) * overshoot."""
    w = hi - lo
    if y < lo:
        return w + (2.0 / delta) * (lo - y)
    if y > hi:
        return w + (2.0 / delta) * (y - hi)
    return w


def conformal_held_uncertainty(predict_abs, measured, idx, dist, scored, q, deltas=(0.2, 0.1)):
    """Apply the TRAIN-only conformal widths to the HELD predictions. `predict_abs(s,r)` returns
    |pred| for the model (frozen operator). For each held (s,r) the interval is |pred| +/- q_{H,d}
    with H the (anatomy-only) stratum. Reports empirical coverage, sharpness, and the Winkler
    score, OVERALL and PER STRATUM. Held measured responses are read ONLY on the FINAL-SCORING
    channel (`measured.raw`); the widths q came from TRAIN only."""
    rows = []
    for s in scored:
        for r in T._eligible_resps(measured, idx, s):
            st = stratum_of(dist, idx, s, r)
            if st not in (FIRST, DEEP):
                continue
            y = abs(measured.raw(s, r))
            if not np.isfinite(y):
                continue
            rows.append((st, abs(predict_abs(s, r)), y))
    out = {"nominal_deltas": list(deltas), "per_stratum": {}, "overall": {}}
    strata_rows = {FIRST: [x for x in rows if x[0] == FIRST],
                   DEEP: [x for x in rows if x[0] == DEEP],
                   "ALL": rows}
    for key, rws in strata_rows.items():
        out_key = out["per_stratum"] if key in (FIRST, DEEP) else out["overall"]
        entry = {}
        for d in deltas:
            covered, widths, winks = [], [], []
            for st, p, y in rws:
                H = st if key == "ALL" else key
                qv = q.get((H, d), np.nan)
                if not np.isfinite(qv):
                    continue
                lo, hi = p - qv, p + qv
                covered.append(1.0 if (lo <= y <= hi) else 0.0)
                widths.append(2.0 * qv)
                winks.append(_winkler_score(lo, hi, y, d))
            nominal = 1.0 - d
            entry[f"nominal_{nominal:.2f}"] = {
                "n": len(covered),
                "empirical_coverage": float(np.mean(covered)) if covered else np.nan,
                "coverage_error": (float(abs(np.mean(covered) - nominal))
                                   if covered else np.nan),
                "mean_width": float(np.mean(widths)) if widths else np.nan,
                "winkler_score": float(np.mean(winks)) if winks else np.nan,
            }
        out_key[key] = entry
    return out


# ============================================================ stratified scoring + bootstraps
def _score_models_stratified(measured, idx, dist, held_ids, models, which):
    """Per-held-identity amplitude-Spearman for each model, over the stratum-`which` ELIGIBLE
    responses only (require >= MIN_RESP_PER_STIM WITHIN the stratum). SCORING-SIDE SUBSETTING:
    reuses the frozen `_eligible_resps` + `amp_spearman`; applies the anatomy-only stratum filter
    to the response set only. Held responses are read on the FINAL-SCORING channel (`measured.raw`)."""
    per_model = {m: [] for m in models}
    scored = []
    for s in held_ids:
        resps = [r for r in T._eligible_resps(measured, idx, s)
                 if _in_stratum(dist, idx, s, r, which)]
        if len(resps) < MIN_RESP_PER_STIM:
            continue
        meas = np.array([measured.raw(s, r) for r in resps])
        scored.append(s)
        for name, fn in models.items():
            pred = np.array([(fn(s, r) if fn(s, r) is not None else 0.0) for r in resps])
            per_model[name].append(T.amp_spearman(pred, meas))
    return per_model, scored


def _deep_cluster_bootstrap(measured, idx, dist, twin, P, stim_only, scored, nboot, seed):
    """Subject (animal) cluster bootstrap of the DEEP-stratum mean paired (twin - stim-only)
    held-amp. Resamples ANIMALS with replacement, re-pools each held identity's DEEP responses
    over the resampled multiset, re-scores the FROZEN model -> scoring-side only, leakage-safe.
    Mirrors the frozen `_subject_cluster_bootstrap`, subset to the DEEP stratum."""
    animals = list(measured.all_animals)
    if len(animals) < 2 or nboot <= 0:
        return {"n_animals": len(animals), "computable": len(animals) >= 2,
                "twin_minus_stim_mean": np.nan, "ci": [np.nan, np.nan],
                "excludes_0_positive": False}
    rng = np.random.default_rng(seed)
    draws = []
    for _ in range(nboot):
        boot = [animals[i] for i in rng.integers(0, len(animals), size=len(animals))]
        diffs = []
        for s in scored:
            resps = [r for r in T._eligible_resps(measured, idx, s)
                     if _in_stratum(dist, idx, s, r, DEEP)]
            meas, pt, ps = [], [], []
            for r in resps:
                mv = measured.pooled_over_animals(s, r, boot)
                if np.isfinite(mv):
                    meas.append(mv)
                    pt.append(twin.predict_raw(P, s, r) or 0.0)
                    ps.append(stim_only(s, r))
            if len(meas) >= MIN_RESP_PER_STIM:
                rt = T.amp_spearman(pt, meas); rs = T.amp_spearman(ps, meas)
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


# ============================================================ GO rule (§9)
def _apply_go_rule_v2(deep, first, aggregate, deep_cluster, null, uncertainty):
    """§9 decision rule, end-to-end. `deep`/`first` carry the per-stratum paired deltas + CIs
    (twin vs M0 stimulus-only, twin vs M1 first-hop-only). All inputs are computed above."""
    d_stim = deep["twin_vs_stimulus_only"]
    d_m1 = deep["twin_vs_first_hop_only"]
    beats_stim_ci = bool(d_stim["excludes_0_positive"])
    beats_m1_ci = bool(d_m1["excludes_0_positive"])
    cluster_ci = bool(deep_cluster.get("excludes_0_positive"))
    beats_null = (bool(null.get("twin_beats_deep_scramble_null"))
                  if null.get("computable") else None)

    # uncertainty gate: deep empirical coverage within +/-0.10 of nominal (not grossly
    # overconfident) AND twin Interval Score <= stim-only at matched coverage.
    unc_gate = _uncertainty_gate(uncertainty)

    primary_go = bool(beats_stim_ci and cluster_ci and beats_m1_ci
                      and (beats_null is True) and unc_gate["pass"])
    # BOUNDED-NEGATIVE (the honest-prior expected outcome): deep advantage over stim-only OR over
    # M1 is not CI-separated.
    bounded_negative = bool((not beats_stim_ci) or (not beats_m1_ci))
    # PARTIAL: beats stim-only on DEEP (CI-separated) but NOT M1 (ambiguous; de-rated).
    partial = bool(beats_stim_ci and not beats_m1_ci)

    return {
        "deep_twin_vs_stimulus_only": d_stim,
        "deep_twin_vs_first_hop_only": d_m1,
        "deep_cluster_over_animals_excludes_0": cluster_ci,
        "beats_deep_scramble_null": beats_null,
        "uncertainty_gate": unc_gate,
        "beats_stimulus_only_ci_separated_DEEP": beats_stim_ci,
        "beats_first_hop_only_ci_separated_DEEP": beats_m1_ci,
        "PRIMARY_GO_beyond_first_hop": primary_go,
        "BOUNDED_NEGATIVE_beyond_first_hop": bounded_negative,
        "PARTIAL_deep_vs_stim_not_vs_M1": partial,
        "first_hop_vs_deep_decomposition": {
            "delta_first_twin_vs_stim": first["twin_vs_stimulus_only"],
            "delta_deep_twin_vs_stim": d_stim,
            "aggregate_delta_twin_vs_stim": aggregate},
        "rule": "PRIMARY GO iff (Delta_DEEP[stim-only] > 0 with held-id CI AND cluster-over-"
                "animals CI both excluding 0) AND (Delta_DEEP[M1 first-hop-only] > 0, held-id CI "
                "excludes 0) AND twin beats the >=60-draw DEEP-scramble null (0/>=60) AND the "
                "uncertainty gate passes. BOUNDED-NEGATIVE (honest-prior expected, publishable) "
                "iff Delta_DEEP[stim-only] OR Delta_DEEP[M1] CI includes 0. PARTIAL iff beats "
                "stim-only on DEEP but not M1. Decision on amplitude-Spearman; sign non-decisive. "
                "No post-hoc stratum/model/null/grid change after freeze.",
    }


def _uncertainty_gate(uncertainty):
    """Deep-stratum empirical coverage within +/-0.10 of nominal AND twin Interval (Winkler)
    score <= stimulus-only at matched coverage (checked at the tightest nominal available)."""
    try:
        tw = uncertainty["twin"]["per_stratum"][DEEP]
        so = uncertainty["stimulus_only"]["per_stratum"][DEEP]
    except (KeyError, TypeError):
        return {"pass": False, "computable": False, "note": "deep uncertainty not computable"}
    cov_ok, score_ok, detail = True, True, {}
    for key in tw:
        t = tw[key]; s = so.get(key, {})
        ce = t.get("coverage_error")
        cov_here = bool(np.isfinite(ce) and ce <= 0.10)
        tw_w = t.get("winkler_score"); so_w = s.get("winkler_score")
        score_here = bool(np.isfinite(tw_w) and np.isfinite(so_w) and tw_w <= so_w)
        cov_ok = cov_ok and cov_here
        score_ok = score_ok and score_here
        detail[key] = {"coverage_error": ce, "coverage_ok": cov_here,
                       "twin_winkler": tw_w, "stim_winkler": so_w, "winkler_ok": score_here}
    return {"pass": bool(cov_ok and score_ok), "computable": True,
            "deep_coverage_ok": cov_ok, "deep_winkler_ok": score_ok, "detail": detail}


# ============================================================ run_eval_v2 (frozen decision proc.)
def run_eval_v2(names, chem, gap, measured, train_ids, held_ids, source, gaba=None,
                extra_layers=None, allow_real_eval=False, director_gate_token=None,
                nboot=2000, n_null_ensemble=N_NULL_ENSEMBLE, deltas=(0.2, 0.1), seed=SEED):
    """COMPLETE leakage-safe HOP-STRATIFIED held-out evaluation: BFS hop strata, the M0-M3
    ladder, FIRST vs DEEP decomposition, the DEEP-scramble null ensemble, the subject cluster
    bootstrap on DEEP, hop-stratified split-conformal uncertainty, and the §9 GO rule -- all
    frozen here, nothing left to post-freeze code.

    `source` MUST be "synthetic" (fixtures) in this build. source="real" is DIRECTOR-GATED: it
    raises unless allow_real_eval=True AND director_gate_token matches. The real >=2-hop held-out
    accuracy is NEVER computed here."""
    # (1) ---- scope gate: NO real decisive eval in this build ----
    if source != "synthetic":
        if not (source == "real" and allow_real_eval
                and director_gate_token == _DIRECTOR_GATE_TOKEN_V2):
            raise RuntimeError(
                "EXP-SNSR-02 REAL >=2-hop held-out eval is director-gated (after freeze + "
                "independent adversarial review). run_eval_v2 refuses source=%r here. Only "
                "source='synthetic' fixtures are permitted in this build." % (source,))

    held_ids = list(held_ids); train_ids = list(train_ids)
    assert set(held_ids).isdisjoint(set(train_ids)), "held/train not disjoint"
    chem = np.asarray(chem, float); gap = np.asarray(gap, float)

    # (2) ---- anatomy-only hop strata (leakage-safe; NEVER reads a measured response) ----
    dist = hop_distances(names, chem, gap)

    # (3) ---- PRIMARY structural leakage guards (multi-mode) for M2, M1, and M3 ----
    twin_factory = lambda: T.FunctionalConnectivityTwin(names, chem, gap, gaba, extra_layers)
    m1_factory = lambda: M1FirstHopOnly(names, chem, gap, gaba, extra_layers)
    m3_factory = lambda: M3Explicit2Hop(names, chem, gap, gaba, dist=dist, extra_layers=extra_layers)
    T.assert_frozen_independent_of_held(twin_factory, measured, train_ids, held_ids)
    T.assert_frozen_independent_of_held(m1_factory, measured, train_ids, held_ids)
    T.assert_frozen_independent_of_held(m3_factory, measured, train_ids, held_ids)

    # (4) ---- build + FREEZE + reload (no refit) for M2 (the frozen twin, UNCHANGED) ----
    measured.reset_audit()
    twin = twin_factory().fit(measured, train_ids, held_ids)
    blob = twin.freeze_bytes()
    twin = T.FunctionalConnectivityTwin.load_bytes(blob, names, chem, gap, gaba, extra_layers)
    P = twin.P_frozen()

    # (5) ---- build M1 (shares M2's g) + M3 (shared g + beta), both frozen ----
    m1 = m1_factory().fit(measured, train_ids, held_ids)
    P1 = m1.P_frozen()
    m3 = m3_factory().fit(measured, train_ids, held_ids)
    P3 = m3.P_frozen()

    # (6) ---- secondary audit guard: NO held identity read on the model-internal channel ----
    T.assert_no_held_in_audit(measured.audit, held_ids,
                              "model fit/build (M1 first-hop, M2 twin, M3 2-hop, conformal/LOO)")

    # (7) ---- ladder predictors ----
    stim_only = T.stimulus_only_predictor(measured, train_ids)
    models = {"twin": lambda s, r: twin.predict_raw(P, s, r),            # M2
              "first_hop_only": lambda s, r: m1.predict_raw(P1, s, r),   # M1
              "explicit_2hop": lambda s, r: m3.predict_raw(P3, s, r),    # M3
              "stimulus_only": lambda s, r: stim_only(s, r)}             # M0

    # (8) ---- hop-stratified scoring (FIRST, DEEP, + fine D2/D3PLUS secondary) + aggregate ----
    def _deltas_for(which, nb, sd):
        pm, sc = _score_models_stratified(measured, twin.idx, dist, held_ids, models, which)
        means = {m: T._mean_finite(v) for m, v in pm.items()}
        tv_stim = T._paired_boot(pm["twin"], pm["stimulus_only"], nb, sd)
        tv_m1 = T._paired_boot(pm["twin"], pm["first_hop_only"], nb, sd + 1)
        tv_m3 = T._paired_boot(pm["explicit_2hop"], pm["first_hop_only"], nb, sd + 2)
        pack = lambda t: {"delta_mean": t[0], "ci": [t[1], t[2]], "excludes_0_positive": t[3]}
        return {"n_scored": len(sc), "scored_identities": sc, "means": means,
                "twin_vs_stimulus_only": pack(tv_stim),
                "twin_vs_first_hop_only": pack(tv_m1),
                "explicit_2hop_vs_first_hop_only": pack(tv_m3)}, pm

    deep, deep_pm = _deltas_for(DEEP, nboot, seed)
    first, _ = _deltas_for(FIRST, nboot, seed + 10)
    d2, _ = _deltas_for(D2, nboot, seed + 20)
    d3, _ = _deltas_for(D3PLUS, nboot, seed + 30)

    # aggregate (all eligible resps, SNSR-01 regime) twin - stim-only, for the decomposition
    pm_all, sc_all = T._score_models(measured, twin.idx, held_ids, models)
    agg = T._paired_boot(pm_all["twin"], pm_all["stimulus_only"], nboot, seed + 40)
    aggregate = {"n_scored": len(sc_all), "delta_mean": agg[0], "ci": [agg[1], agg[2]],
                 "excludes_0_positive": agg[3],
                 "twin_amp_mean": T._mean_finite(pm_all["twin"]),
                 "stimulus_only_amp_mean": T._mean_finite(pm_all["stimulus_only"])}

    twin_deep_amp = deep["means"]["twin"]

    # (9) ---- DEEP subject cluster bootstrap (animals) ----
    deep_cluster = _deep_cluster_bootstrap(measured, twin.idx, dist, twin, P, stim_only,
                                           deep["scored_identities"], nboot, seed + 2)

    # (10) ---- DEEP-scramble null ensemble (>=60) ----
    null = _deep_scramble_null_ensemble(names, chem, gap, gaba, measured, train_ids,
                                        deep["scored_identities"], dist, twin.idx, twin_deep_amp,
                                        n_null_ensemble, seed + 1000)

    # (11) ---- hop-stratified split-conformal uncertainty (TRAIN-only widths) ----
    q, cal_counts = conformal_widths_train_only(twin, measured, train_ids, dist, deltas)
    # stimulus-only uncertainty baseline: conformal widths from its OWN train LOO residuals.
    q_stim, _ = _stim_only_conformal_widths(measured, train_ids, dist, twin.idx, deltas)
    unc = {"calibration_counts_train": cal_counts,
           "widths_q": {f"{H}|{d}": q[(H, d)] for (H, d) in q},
           "twin": conformal_held_uncertainty(
               lambda s, r: abs(twin.predict_raw(P, s, r) or 0.0),
               measured, twin.idx, dist, sorted(set(deep["scored_identities"]) | set(first["scored_identities"])),
               q, deltas),
           "stimulus_only": conformal_held_uncertainty(
               lambda s, r: abs(stim_only(s, r)),
               measured, twin.idx, dist, sorted(set(deep["scored_identities"]) | set(first["scored_identities"])),
               q_stim, deltas)}

    # (12) ---- §9 GO rule ----
    go = _apply_go_rule_v2(deep, first, aggregate, deep_cluster, null, unc)

    return {
        "source": source,
        "strata": {"FIRST": first, "DEEP": deep, "D2_secondary": d2, "D3PLUS_secondary": d3},
        "aggregate_all_resps": aggregate,
        "deep_cluster_over_animals": deep_cluster,
        "deep_scramble_null_ensemble": null,
        "uncertainty": unc,
        "go_rule": go,
        "model_ladder_dof": {
            "M0_stimulus_only": {"dof": 0, "polysynaptic_capacity": "none",
                                 "note": "identity-independent per-r train grand mean"},
            "M1_first_hop_only": {"dof": 6, "polysynaptic_capacity": "none",
                                  "note": "g(features(s->r)), NO propagation; collapses to "
                                          "class/bias off the first hop"},
            "M2_propagation_twin": {"dof": 7, "g_dof": 6, "extra_dof": 1,
                                    "extra_param": f"alpha in {ALPHA_GRID}",
                                    "polysynaptic_capacity": "all-orders multi-hop",
                                    "frozen_snsr01_twin_reused_unchanged": True,
                                    "alpha": twin.alpha, "alpha_loo_scores": twin.alpha_loo_scores},
            "M3_explicit_2hop": {"dof": 7, "g_dof_shared_with_M1_M2": 6, "extra_dof": 1,
                                 "extra_param": f"beta in {BETA_GRID}",
                                 "polysynaptic_capacity": "exactly 2-hop",
                                 "beta": m3.beta, "beta_loo_scores": m3.beta_loo_scores,
                                 "beta_objective": "leave-one-TRAIN-identity-out, DEEP stratum"},
            "primary_contrast": "M2 vs M1 on DEEP (richer vs shallow, exactly +1 DOF alpha)",
        },
        "frozen": {"alpha": twin.alpha, "beta": m3.beta, "sr": twin.sr, "reloaded_no_refit": True,
                   "feature_spec": list(T.FROZEN_FEATURE_SPEC)},
        "eligibility": {"min_resp_per_stim": MIN_RESP_PER_STIM, "conf_thr_upstream": T.CONF_THR,
                        "exclude_same_identity_roi": True,
                        "stratum_min_resp": "MIN_RESP_PER_STIM WITHIN the stratum"},
        "leakage_guards": {
            "hop_strata_anatomy_only": True,
            "structural_held_independence_M1_M2_M3": True,
            "structural_multimode": ["mult", "sign", "zero", "perm"],
            "audit_fit_disjoint_from_held": True,
            "conformal_widths_train_only": True,
            "deep_scramble_freezes_first_hop_out_rows": True,
            "scoring_side_subset_only": True,
            "no_held_funatlas_row_lookup": True,
            "frozen_serialized_reloaded_no_refit": True,
        },
    }


def _stim_only_conformal_widths(measured, train_ids, dist, idx, deltas=(0.2, 0.1)):
    """Conformal widths for the stimulus-only uncertainty BASELINE, from its OWN train LOO
    residuals, stratified by hop distance. For each left-out TRAIN identity t: recompute the
    per-response-neuron grand mean on the OTHER train identities, predict t's responses, and
    collect |DF/F_meas| - |pred| residuals. TRAIN-only; held never enters."""
    train_ids = list(train_ids)
    resid = {FIRST: [], DEEP: []}
    for t in train_ids:
        others = [x for x in train_ids if x != t]
        stim_only_t = T.stimulus_only_predictor(measured, others)   # per-r mean on OTHER train
        for r, v in measured.items_for_stim(t):                     # AUDITED, t is TRAIN
            if r not in idx:
                continue
            pred = stim_only_t(t, r)
            st = stratum_of(dist, idx, t, r)
            if st in resid:
                resid[st].append(abs(abs(v) - abs(pred)))
    q = {}
    for H in (FIRST, DEEP):
        arr = np.asarray(resid[H], float)
        for d in deltas:
            q[(H, d)] = float(np.quantile(np.abs(arr), 1.0 - d)) if arr.size else np.nan
    return q, {H: len(resid[H]) for H in resid}
