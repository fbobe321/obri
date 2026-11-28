"""EXP-WORM / B-NEURAL-INFERENCE — GPU-batched simulation-based inference (SBI) of
edge-CLASS functional parameters for the graded-potential C. elegans model, framed as an
IDENTIFIABILITY study against the REAL DANDI:001075 (Randi/Leifer) optogenetic
stim -> whole-brain response atlas.

WHAT THIS IS (and is NOT)
-------------------------
This is NOT "fit a worm and declare victory". It asks: conditioned on the Cook 2019
connectome as a FIXED structural prior, which low-dimensional EDGE-CLASS functional
parameters does the interventional data CONSTRAIN, and which stay DEGENERATE? The GPU
batch turns "fit one model" into "map the posterior + its degeneracies".

Reuses (no re-derivation):
  * experiments/EXP-WORM/gpu/worm_batch_sim.py  -- verified batched graded 302-neuron sim
    (device-agnostic, batched==serial to ~1e-6). Here we use the SAME dynamics but with a
    PER-ELEMENT external-stim vector (one stimulated neuron per forward) and split the single
    gsyn into per-NT-class excitatory/inhibitory conductance scales (the edge-class params).
  * experiments/EXP-SNSR/snsr01_twin.py  -- MeasuredFunctional wrapper, amp_spearman metric,
    eligible-response rule, stimulus_only baseline, the committed 144/29-held/145-train
    IDENTITY split and the structural leakage guard.
  * experiments/EXP-SNSR/snsr02_hopstrat.py -- directed-BFS hop distances for FIRST (d==1)
    vs DEEP (d>=2) stratification (the "beyond-first-hop" question).

INFERRED EDGE-CLASS PARAMETERS (6; deliberately low-dim so identifiability is interpretable)
  Gl        leak conductance  -> membrane time-constant tau = C/Gl
  gsyn_exc  chemical conductance scale on NON-GABA (excitatory) presynaptic class
  gsyn_inh  chemical conductance scale on GABA (inhibitory) presynaptic class
  ggap      gap-junction (electrical) conductance scale
  Vth       graded-release half-activation threshold
  kw        graded-release slope
(The Cook/cect connectome only separates GABA vs non-GABA presynaptic identity, so the
NT-class split is exc-vs-inh; a finer ACh/Glu split would need NT annotation this loader
does not carry -- flagged, not faked.)

METHOD: GPU-batched ABC (population / SMC-style neighborhood refinement). The forward model
is a cheap simulator; the summary distance is 1 - (mean per-TRAIN-identity amplitude-Spearman
of predicted vs measured responses). Prior -> round0 rejection -> neighborhood-refined rounds.
Posterior = accepted theta ensemble (uncertainty carried). SNPE was NOT used: the `sbi`
package is not in the node env; ABC-SMC is the design's named fallback and is robust here.

LEAKAGE-SAFE (binding owner rule): the fit distance reads MEASURED responses for TRAIN stim
identities ONLY. HELD identities' measured responses enter ONLY final scoring. A structural
guard proves the TRAIN objective is bit-identical when every held-as-stim row is corrupted.

HONESTY: a fast batched sim is engineering capability, NOT biological validation. The
connectome is a generic cross-individual reference; params are nominal normalized units. A
degenerate / bounded-negative identifiability result is VALID and expected. A held-out fit
that beats the EXP-SNSR-01 first-hop bar would be a CONSEQUENTIAL POSITIVE -> flag for
independent adversarial review; do NOT self-promote.

Outputs (gitignored): outputs/worm_infer_posterior.json + per-round checkpoints.
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

import numpy as np

try:
    import torch
except Exception as e:  # pragma: no cover
    raise SystemExit(f"torch required: {e}")

HERE = os.path.dirname(os.path.abspath(__file__))
WORM = os.path.dirname(HERE)
EXPROOT = os.path.dirname(WORM)
SNSR = os.path.join(EXPROOT, "EXP-SNSR")
CEL01 = os.path.join(EXPROOT, "EXP-CELEGANS01")
for p in (SNSR, CEL01):
    if p not in sys.path:
        sys.path.insert(0, p)

import snsr01_twin as T          # MeasuredFunctional, amp_spearman, eligibility, stim-only
import snsr02_hopstrat as H2     # hop_distances, _in_stratum, FIRST/DEEP

# ---- edge-class parameters: name -> (lo, hi) uniform prior -----------------------------
PARAMS = ["Gl", "gsyn_exc", "gsyn_inh", "ggap", "Vth", "kw"]
PRIOR = {
    "Gl":       (0.05, 0.50),
    "gsyn_exc": (0.00, 1.50),
    "gsyn_inh": (0.00, 1.50),
    "ggap":     (0.00, 1.00),
    "Vth":      (-0.30, 0.30),
    "kw":       (0.05, 0.50),
}
FIXED = dict(C=1.0, El=0.0, Eexc=1.0, Einh=-1.0)
STIM_AMP = 0.5
STEPS = 300
DT = 0.5
TAIL_FRAC = 0.4


# ======================================================================================
# Data (mirror run_snsr01_real.py EXACTLY; no new external data, on-disk cache only)
# ======================================================================================
def load_data():
    npz = np.load(os.path.join(HERE, "outputs", "cook_herm.npz"), allow_pickle=True)
    names = list(map(str, npz["names"]))
    chem = npz["chem"].astype(np.float32)
    gap = npz["gap"].astype(np.float32)
    sign = npz["sign"].astype(np.float32)          # -1 GABA, +1 otherwise
    idx = {n: i for i, n in enumerate(names)}

    z = np.load(os.path.join(CEL01, "cache", "trials.npz"), allow_pickle=True)
    stim, resp, dff, animals = z["stim"], z["resp"], z["dff"], z["animals"]
    agg, agg_pa = {}, {}
    for i in range(len(stim)):
        k = (str(stim[i]), str(resp[i])); a = str(animals[i]); v = float(dff[i])
        agg.setdefault(k, []).append(v)
        agg_pa.setdefault(k, {}).setdefault(a, []).append(v)
    pooled = {k: float(np.nanmean(v)) for k, v in agg.items()}
    per_animal = {k: {a: float(np.nanmean(vl)) for a, vl in d.items()} for k, d in agg_pa.items()}
    measured = T.MeasuredFunctional(pooled, per_animal)

    held = sorted(json.load(open(os.path.join(CEL01, "result_celegans01.json")))
                  ["holdout"]["held_identities"])
    cook = set(names); MIN = T.MIN_RESP_PER_STIM
    pair_keys = set(agg); stim_ids = sorted({s for (s, r) in pair_keys})
    cr = {}
    for (s, r) in pair_keys:
        if r in cook:
            cr.setdefault(s, 0); cr[s] += 1
    eligible = [s for s in stim_ids if s in cook and cr.get(s, 0) >= MIN]
    train = sorted(set(eligible) - set(held))
    assert set(held).issubset(eligible) and set(held).isdisjoint(train)
    return dict(names=names, chem=chem, gap=gap, sign=sign, idx=idx,
                measured=measured, held=held, train=train, eligible=eligible)


# ======================================================================================
# Forward model (GPU-batched graded sim; per-element stim; split exc/inh conductance)
# ======================================================================================
class Forward:
    def __init__(self, names, chem, gap, sign, device="cuda"):
        self.device = device
        self.N = len(names)
        chem_t = torch.as_tensor(chem, dtype=torch.float32, device=device)
        gap_t = torch.as_tensor(gap, dtype=torch.float32, device=device)
        sgn = torch.as_tensor(sign, dtype=torch.float32, device=device)
        chem_scale = float(chem_t.sum(0).max().clamp(min=1.0))      # max incoming count
        chem_n = chem_t / chem_scale
        exc = (sgn > 0).float()[:, None]; inh = (sgn < 0).float()[:, None]
        self.Wc_exc = chem_n * exc
        self.Wc_inh = chem_n * inh
        gap_scale = float(gap_t.sum(1).max().clamp(min=1.0))
        self.Wg = gap_t / gap_scale
        self.deg_g = self.Wg.sum(1)
        self.chem_scale = chem_scale; self.gap_scale = gap_scale

    def _settle(self, P, Iext, steps=STEPS, dt=DT, tail_frac=TAIL_FRAC):
        """P: dict of (B,1) param tensors. Iext: (B,N). Returns tail-mean V (B,N)."""
        N = self.N; B = Iext.shape[0]
        Eexc, Einh, El, C = FIXED["Eexc"], FIXED["Einh"], FIXED["El"], FIXED["C"]
        Gl, ge, gi, gg = P["Gl"], P["gsyn_exc"], P["gsyn_inh"], P["ggap"]
        Vth, kw = P["Vth"], P["kw"]
        V = torch.zeros(B, N, device=self.device)
        acc = torch.zeros(B, N, device=self.device); accn = 0
        tail = int(steps * (1.0 - tail_frac))

        def deriv(V):
            a = torch.sigmoid((V - Vth) / kw)
            Isyn = ge * ((a @ self.Wc_exc) * (Eexc - V)) + gi * ((a @ self.Wc_inh) * (Einh - V))
            Igap = gg * ((V @ self.Wg) - V * self.deg_g)
            return (-Gl * (V - El) + Isyn + Igap + Iext) / C

        for t in range(steps):
            k1 = deriv(V); k2 = deriv(V + dt * k1); V = V + 0.5 * dt * (k1 + k2)
            if t >= tail:
                acc = acc + V; accn += 1
        Vm = acc / max(accn, 1)
        return Vm, V

    def responses(self, theta, stim_indices, chunk_stim=True):
        """Predict response matrix for P param draws x len(stim_indices) stim neurons.

        theta: (P, n_params) numpy/tensor in PARAMS order. stim_indices: list[int].
        Returns R_pred (P, S, N) float32 numpy: tail-mean V under stim(s) minus baseline.
        """
        dev = self.device
        theta = torch.as_tensor(np.asarray(theta, np.float32), device=dev)
        P = theta.shape[0]; S = len(stim_indices); N = self.N
        pd = {k: theta[:, i:i + 1] for i, k in enumerate(PARAMS)}
        # baseline (no stim), once per param
        Vbase, _ = self._settle(pd, torch.zeros(P, N, device=dev))        # (P,N)
        R = np.empty((P, S, N), np.float32)
        sidx = torch.as_tensor(stim_indices, device=dev)
        # stack all stim conditions into one batch per param-chunk to saturate the GPU
        for s_i in range(S):
            Iext = torch.zeros(P, N, device=dev)
            Iext[:, int(stim_indices[s_i])] = STIM_AMP
            Vm, Vf = self._settle(pd, Iext)
            resp = (Vm - Vbase)
            resp = torch.nan_to_num(resp, nan=0.0, posinf=0.0, neginf=0.0)
            R[:, s_i, :] = resp.detach().cpu().numpy()
        return R

    def responses_batched(self, theta, stim_indices):
        """Memory-heavier but faster: all (param x stim) in ONE kernel. Returns (P,S,N)."""
        dev = self.device
        theta = torch.as_tensor(np.asarray(theta, np.float32), device=dev)
        P = theta.shape[0]; S = len(stim_indices); N = self.N
        pd = {k: theta[:, i:i + 1] for i, k in enumerate(PARAMS)}
        Vbase, _ = self._settle(pd, torch.zeros(P, N, device=dev))        # (P,N)
        # expand params across stim; build per-row one-hot Iext
        pe = {k: v.repeat_interleave(S, dim=0) for k, v in pd.items()}    # (P*S,1)
        sidx = torch.as_tensor(list(stim_indices), device=dev).repeat(P)  # (P*S,)
        Iext = torch.zeros(P * S, N, device=dev)
        Iext[torch.arange(P * S, device=dev), sidx] = STIM_AMP
        Vm, Vf = self._settle(pe, Iext)                                   # (P*S,N)
        Vm = Vm.view(P, S, N)
        R = (Vm - Vbase[:, None, :])
        R = torch.nan_to_num(R, nan=0.0, posinf=0.0, neginf=0.0)
        bad = (~torch.isfinite(Vf)).view(P, S, N).any(dim=(1, 2))        # (P,) invalid draws
        return R.detach().cpu().numpy(), bad.detach().cpu().numpy()


# ======================================================================================
# Objective: per-identity amplitude-Spearman (TRAIN only for fitting) -> distance
# ======================================================================================
def build_targets(d, identities):
    """For each stim identity, the eligible response indices + ABS measured amplitudes +
    their ranks (for fast Spearman). Reuses snsr01 eligibility EXACTLY."""
    measured, idx = d["measured"], d["idx"]
    out = []
    for s in identities:
        resps = T._eligible_resps(measured, idx, s)
        if len(resps) < T.MIN_RESP_PER_STIM:
            continue
        ridx = np.array([idx[r] for r in resps], int)
        meas = np.array([abs(measured.raw(s, r)) for r in resps], float)
        out.append(dict(s=s, sidx=idx[s], ridx=ridx, meas_abs=meas))
    return out


def _rankdata_avg(a):
    """Average ranks (ties) along last axis, numpy (matches scipy spearman tie handling)."""
    a = np.asarray(a, float)
    order = a.argsort(axis=-1, kind="mergesort")
    ranks = np.empty_like(order, float)
    ar = np.arange(a.shape[-1])
    # ordinal ranks
    np.put_along_axis(ranks, order, np.broadcast_to(ar, a.shape).astype(float), axis=-1)
    # resolve ties to average rank
    s = np.take_along_axis(a, order, axis=-1)
    out = ranks.copy()
    # iterate groups of equal values per row (vectorized-ish)
    flat_a = s.reshape(-1, a.shape[-1])
    flat_o = order.reshape(-1, a.shape[-1])
    flat_r = out.reshape(-1, a.shape[-1])
    for i in range(flat_a.shape[0]):
        row = flat_a[i]
        j = 0; n = len(row)
        while j < n:
            k = j
            while k + 1 < n and row[k + 1] == row[j]:
                k += 1
            if k > j:
                avg = (j + k) / 2.0
                flat_r[i, flat_o[i, j:k + 1]] = avg
            j = k + 1
    return out


def spearman_batch(pred_abs_PR, meas_ranks_R, meas_std_R):
    """Spearman(|pred|, |meas|) for P param rows vs a fixed response set of length R.
    pred_abs_PR: (P,R). meas_ranks_R: (R,) average ranks. Returns (P,) correlation.

    Uses VECTORIZED ORDINAL ranks for the predicted values (double-argsort) -- this is the
    ABC-objective fast path; predicted responses are continuous floats so ties are
    vanishingly rare and ordinal==average ranks in practice. Measured ranks are precomputed
    once with exact average-rank handling (_prep_targets). The FINAL held-out score uses the
    exact scipy amp_spearman (snsr01_twin.amp_spearman), so the reported numbers are exact."""
    P, R = pred_abs_PR.shape
    if R < 3:
        return np.full(P, np.nan)
    pr = pred_abs_PR.argsort(axis=1, kind="mergesort").argsort(axis=1).astype(float)  # (P,R)
    pr_c = pr - pr.mean(axis=1, keepdims=True)
    mr_c = meas_ranks_R - meas_ranks_R.mean()
    num = (pr_c * mr_c).sum(axis=1)
    den = np.sqrt((pr_c ** 2).sum(axis=1)) * meas_std_R
    with np.errstate(invalid="ignore", divide="ignore"):
        rho = num / den
    return rho


def train_distance(R_pred, bad, targets):
    """R_pred: (P,S,N) over the SAME stim-index ordering as targets' positions. Returns
    distance (P,) = 1 - mean_over_identities(per-id amp-Spearman). Non-finite -> 2.0."""
    P = R_pred.shape[0]
    acc = np.zeros(P); cnt = np.zeros(P)
    for pos, tg in enumerate(targets):
        pa = np.abs(R_pred[:, pos, :][:, tg["ridx"]])    # (P, R)
        mr = tg["_mr"]; ms = tg["_ms"]
        rho = spearman_batch(pa, mr, ms)
        ok = np.isfinite(rho)
        acc[ok] += rho[ok]; cnt[ok] += 1
    score = np.where(cnt > 0, acc / np.maximum(cnt, 1), np.nan)
    dist = 1.0 - score
    dist[~np.isfinite(dist)] = 2.0
    dist[bad] = 2.0
    return dist, score


def _prep_targets(targets):
    for tg in targets:
        mr = _rankdata_avg(tg["meas_abs"][None, :])[0]
        tg["_mr"] = mr
        tg["_ms"] = float(np.sqrt(((mr - mr.mean()) ** 2).sum()))
    return targets


# ======================================================================================
# ABC-SMC (population / neighborhood-refined rejection)
# ======================================================================================
def sample_prior(n, rng):
    cols = [rng.uniform(PRIOR[k][0], PRIOR[k][1], n) for k in PARAMS]
    return np.column_stack(cols).astype(np.float32)


def _clip_prior(theta):
    for i, k in enumerate(PARAMS):
        lo, hi = PRIOR[k]
        theta[:, i] = np.clip(theta[:, i], lo, hi)
    return theta


def run_abc(fwd, d, targets, rounds=4, n0=20000, nper=15000, keep=600,
            chunk=1024, seed=0, ckpt=None, log=print):
    rng = np.random.default_rng(seed)
    train_sidx = [tg["sidx"] for tg in targets]
    pri_std = np.array([(PRIOR[k][1] - PRIOR[k][0]) for k in PARAMS]) / np.sqrt(12.0)

    def eval_theta(theta):
        dists = np.empty(len(theta)); scores = np.empty(len(theta))
        for i in range(0, len(theta), chunk):
            th = theta[i:i + chunk]
            R, bad = fwd.responses_batched(th, train_sidx)
            dd, ss = train_distance(R, bad, targets)
            dists[i:i + chunk] = dd; scores[i:i + chunk] = ss
        return dists, scores

    pop = sample_prior(n0, rng)
    t0 = time.time()
    dists, scores = eval_theta(pop)
    order = np.argsort(dists)[:keep]
    pop, dists, scores = pop[order], dists[order], scores[order]
    log(f"[abc] round0 n={n0} eval {time.time()-t0:.0f}s  "
        f"best_dist={dists[0]:.4f} (score={scores[0]:.4f})  "
        f"accept_thr={dists[-1]:.4f}  acc_mean_score={np.nanmean(scores):.4f}", flush=True)
    history = [dict(round=0, n=n0, best_dist=float(dists[0]), best_score=float(scores[0]),
                    accept_thr=float(dists[-1]))]
    if ckpt:
        _save_ckpt(ckpt, 0, pop, dists, scores, history)

    for r in range(1, rounds):
        cov = np.cov(pop.T) + 1e-6 * np.eye(len(PARAMS))
        try:
            L = np.linalg.cholesky(2.0 * cov)
        except np.linalg.LinAlgError:
            L = np.diag(np.sqrt(2.0) * pop.std(0) + 1e-6)
        base = pop[rng.integers(0, len(pop), nper)]
        pert = base + (rng.standard_normal((nper, len(PARAMS))) @ L.T).astype(np.float32)
        pert = _clip_prior(pert.astype(np.float32))
        dd, ss = eval_theta(pert)
        merged = np.vstack([pop, pert]); md = np.concatenate([dists, dd])
        msc = np.concatenate([scores, ss])
        order = np.argsort(md)[:keep]
        pop, dists, scores = merged[order], md[order], msc[order]
        log(f"[abc] round{r} n={nper} best_dist={dists[0]:.4f} (score={scores[0]:.4f}) "
            f"accept_thr={dists[-1]:.4f} acc_mean_score={np.nanmean(scores):.4f} "
            f"elapsed={time.time()-t0:.0f}s", flush=True)
        history.append(dict(round=r, n=nper, best_dist=float(dists[0]),
                            best_score=float(scores[0]), accept_thr=float(dists[-1])))
        if ckpt:
            _save_ckpt(ckpt, r, pop, dists, scores, history)
    return pop, dists, scores, history, pri_std


def _save_ckpt(path, r, pop, dists, scores, history):
    np.savez(path, round=r, pop=pop, dists=dists, scores=scores,
             history=json.dumps(history))


# ======================================================================================
# Posterior summary: constrained vs degenerate
# ======================================================================================
def summarize_posterior(pop, pri_std):
    post = {}
    for i, k in enumerate(PARAMS):
        col = pop[:, i]
        lo, hi = PRIOR[k]
        pstd = float(col.std())
        ratio = pstd / (pri_std[i] + 1e-12)
        q = np.percentile(col, [2.5, 25, 50, 75, 97.5])
        # fraction of prior range the 95% CI spans
        span = (q[4] - q[0]) / (hi - lo)
        post[k] = dict(mean=float(col.mean()), std=pstd, prior_std=float(pri_std[i]),
                       std_ratio=float(ratio), median=float(q[2]),
                       ci95=[float(q[0]), float(q[4])], iqr=[float(q[1]), float(q[3])],
                       prior=[lo, hi], ci95_frac_of_prior=float(span),
                       verdict=("CONSTRAINED" if ratio < 0.55 else
                                "PARTIAL" if ratio < 0.8 else "DEGENERATE"))
    # pairwise correlations (degeneracy / trade-off structure)
    C = np.corrcoef(pop.T)
    corr = {}
    for i in range(len(PARAMS)):
        for j in range(i + 1, len(PARAMS)):
            corr[f"{PARAMS[i]}~{PARAMS[j]}"] = float(C[i, j])
    return post, corr


# ======================================================================================
# Held-out scoring (leakage-safe) + hop stratification + baselines
# ======================================================================================
def amp_spearman_scipy(pred, meas):
    return T.amp_spearman(pred, meas)


def score_identities(d, theta_row, fwd, identities, dist_mat=None, stratum=None):
    """Score ONE theta on the given identities (model) with scipy amp_spearman per id,
    restricted to a hop stratum if given. Returns list of per-id rho + the scored ids."""
    measured, idx = d["measured"], d["idx"]
    sidx = [idx[s] for s in identities]
    R, bad = fwd.responses_batched(theta_row[None, :], sidx)     # (1,S,N)
    R = R[0]
    per, scored = [], []
    for pos, s in enumerate(identities):
        resps = T._eligible_resps(measured, idx, s)
        if stratum is not None:
            resps = [r for r in resps if H2._in_stratum(dist_mat, idx, s, r, stratum)]
        if len(resps) < T.MIN_RESP_PER_STIM:
            continue
        ridx = np.array([idx[r] for r in resps], int)
        pred = np.abs(R[pos, ridx])
        meas = np.array([measured.raw(s, r) for r in resps], float)
        per.append(amp_spearman_scipy(pred, meas)); scored.append(s)
    return per, scored


def stim_only_scores(d, identities, dist_mat=None, stratum=None):
    """stimulus-only baseline (reuse snsr01), per held id, optionally hop-restricted."""
    measured, idx = d["measured"], d["idx"]
    fn = T.stimulus_only_predictor(measured, d["train"])
    per, scored = [], []
    for s in identities:
        resps = T._eligible_resps(measured, idx, s)
        if stratum is not None:
            resps = [r for r in resps if H2._in_stratum(dist_mat, idx, s, r, stratum)]
        if len(resps) < T.MIN_RESP_PER_STIM:
            continue
        pred = np.array([fn(s, r) for r in resps], float)
        meas = np.array([measured.raw(s, r) for r in resps], float)
        per.append(amp_spearman_scipy(pred, meas)); scored.append(s)
    return per, scored


def paired_delta(model_per, base_per, scored_model, scored_base, nboot=2000, seed=0):
    """Align on common scored ids, paired bootstrap of mean(model-base)."""
    mm = {s: v for s, v in zip(scored_model, model_per)}
    bb = {s: v for s, v in zip(scored_base, base_per)}
    common = [s for s in scored_model if s in bb]
    a = np.array([mm[s] for s in common]); b = np.array([bb[s] for s in common])
    m = np.isfinite(a) & np.isfinite(b); a, b = a[m], b[m]
    d = a - b
    rng = np.random.default_rng(seed)
    if len(d) == 0:
        return dict(n=0, model=np.nan, base=np.nan, delta=np.nan, ci=[np.nan, np.nan],
                    excl0=False)
    bi = rng.integers(0, len(d), size=(nboot, len(d)))
    bs = d[bi].mean(1)
    lo, hi = float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))
    return dict(n=int(len(d)), model=float(a.mean()), base=float(b.mean()),
                delta=float(d.mean()), ci=[lo, hi], excl0=bool(lo > 0 or hi < 0))


# ======================================================================================
# Leakage guard (structural): TRAIN objective bit-identical under held-row corruption
# ======================================================================================
def leakage_guard(fwd, d, targets, n=256, seed=0):
    rng = np.random.default_rng(seed)
    theta = sample_prior(n, rng)
    train_sidx = [tg["sidx"] for tg in targets]
    R, bad = fwd.responses_batched(theta, train_sidx)
    dist_clean, _ = train_distance(R, bad, targets)
    # corrupt EVERY held-as-stim row, rebuild targets, recompute distance
    corrupt = d["measured"].corrupted_copy_of_held(d["held"], factor=1e6, mode="mult", seed=0)
    d2 = dict(d); d2["measured"] = corrupt
    tg2 = _prep_targets(build_targets(d2, d["train"]))
    # must be same identity set & same target vectors
    same_struct = (len(tg2) == len(targets) and
                   all(np.array_equal(a["ridx"], b["ridx"]) and
                       np.allclose(a["meas_abs"], b["meas_abs"])
                       for a, b in zip(targets, tg2)))
    dist_corr, _ = train_distance(R, bad, tg2)
    bit_identical = bool(np.array_equal(np.nan_to_num(dist_clean), np.nan_to_num(dist_corr)))
    # audit: train stim ids disjoint from held
    audit_disjoint = set(d["train"]).isdisjoint(set(d["held"]))
    return dict(train_objective_bit_identical_under_held_corruption=bit_identical,
                train_targets_independent_of_held=same_struct,
                audit_train_stim_disjoint_from_held=audit_disjoint,
                n_probe=n)


# ======================================================================================
# Driver
# ======================================================================================
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--rounds", type=int, default=4)
    ap.add_argument("--n0", type=int, default=20000)
    ap.add_argument("--nper", type=int, default=15000)
    ap.add_argument("--keep", type=int, default=600)
    ap.add_argument("--chunk", type=int, default=1024)
    ap.add_argument("--ensemble", type=int, default=200, help="posterior draws for held-score CI")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--out", default=os.path.join(HERE, "outputs", "worm_infer_posterior.json"))
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()

    if args.device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("cuda requested but not available")
    log = lambda *a, **k: print(*a, **k)
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    ckpt = os.path.join(os.path.dirname(args.out), "worm_infer_ckpt.npz")

    t_all = time.time()
    d = load_data()
    fwd = Forward(d["names"], d["chem"], d["gap"], d["sign"], device=args.device)
    targets = _prep_targets(build_targets(d, d["train"]))
    log(f"[data] train_ids={len(d['train'])} held_ids={len(d['held'])} "
        f"train_targets={len(targets)} device={args.device} "
        f"gpu={torch.cuda.get_device_name(0) if args.device=='cuda' else 'cpu'}", flush=True)

    guard = leakage_guard(fwd, d, targets, seed=args.seed)
    log(f"[leakage] {guard}", flush=True)
    assert guard["train_objective_bit_identical_under_held_corruption"], "LEAKAGE GUARD FAILED"
    assert guard["audit_train_stim_disjoint_from_held"]

    if args.smoke:
        args.rounds, args.n0, args.nper, args.keep, args.ensemble = 2, 512, 512, 100, 20

    pop, dists, scores, history, pri_std = run_abc(
        fwd, d, targets, rounds=args.rounds, n0=args.n0, nper=args.nper,
        keep=args.keep, chunk=args.chunk, seed=args.seed, ckpt=ckpt, log=log)

    post, corr = summarize_posterior(pop, pri_std)
    log("[posterior] " + json.dumps({k: (post[k]["verdict"], round(post[k]["std_ratio"], 2))
                                     for k in PARAMS}), flush=True)

    # ---- held-out scoring (leakage-safe): MAP + posterior-mean + ensemble ----
    dist_mat = H2.hop_distances(d["names"], d["chem"], d["gap"])
    theta_map = pop[int(np.argmin(dists))]
    theta_mean = pop.mean(0).astype(np.float32)

    # PRIMARY point estimate = posterior MEAN theta (robust; MAP can sit in a degenerate
    # gsyn/ggap corner). MAP reported as secondary.
    held = d["held"]
    base_all, base_ids = stim_only_scores(d, held)
    mean_all, mean_ids = score_identities(d, theta_mean, fwd, held)
    map_all, map_ids = score_identities(d, theta_map, fwd, held)

    cmp_mean = paired_delta(mean_all, base_all, mean_ids, base_ids, seed=args.seed + 1)
    cmp_map = paired_delta(map_all, base_all, map_ids, base_ids, seed=args.seed)

    # hop strata (FIRST vs DEEP) for the PRIMARY posterior-mean theta
    first_model, first_ids = score_identities(d, theta_mean, fwd, held, dist_mat, H2.FIRST)
    first_base, first_bids = stim_only_scores(d, held, dist_mat, H2.FIRST)
    deep_model, deep_ids = score_identities(d, theta_mean, fwd, held, dist_mat, H2.DEEP)
    deep_base, deep_bids = stim_only_scores(d, held, dist_mat, H2.DEEP)
    cmp_first = paired_delta(first_model, first_base, first_ids, first_bids, seed=args.seed + 2)
    cmp_deep = paired_delta(deep_model, deep_base, deep_ids, deep_bids, seed=args.seed + 3)

    # ---- ensemble held-score distribution (uncertainty on the held metric) ----
    rng = np.random.default_rng(args.seed + 99)
    ens_idx = rng.choice(len(pop), size=min(args.ensemble, len(pop)), replace=False)
    ens_scores = []
    for ei in ens_idx:
        per, ids = score_identities(d, pop[ei], fwd, held)
        v = np.array(per, float); ens_scores.append(float(np.nanmean(v)))
    ens_scores = np.array(ens_scores)
    ens_q = np.percentile(ens_scores, [2.5, 50, 97.5])

    out = dict(
        schema="obri.exp-worm.b-neural-inference/1",
        experiment="EXP-WORM/B-NEURAL-INFERENCE",
        timestamp=datetime.now(timezone.utc).isoformat(),
        host=os.uname().nodename,
        device=args.device,
        device_name=(torch.cuda.get_device_name(0) if args.device == "cuda" else "cpu"),
        torch=torch.__version__,
        data=dict(dataset="DANDI:001075", connectome="Cook2019_Herm", N=d["chem"].shape[0],
                  n_train_ids=len(d["train"]), n_held_ids=len(d["held"]),
                  split="committed EXP-CELEGANS01 144/29-held/145-train IDENTITY split"),
        method=dict(kind="GPU-batched ABC (SMC/neighborhood-refined rejection)",
                    params=PARAMS, prior=PRIOR, rounds=args.rounds, n0=args.n0, nper=args.nper,
                    keep=args.keep, forward=dict(steps=STEPS, dt=DT, stim_amp=STIM_AMP,
                    tail_frac=TAIL_FRAC, fixed=FIXED), note="SNPE not used (no sbi pkg); ABC per design"),
        leakage_guard=guard,
        abc_history=history,
        posterior=post, posterior_correlations=corr,
        posterior_best_train_score=float(np.nanmax(scores)),
        theta_map={k: float(theta_map[i]) for i, k in enumerate(PARAMS)},
        theta_mean={k: float(theta_mean[i]) for i, k in enumerate(PARAMS)},
        heldout=dict(
            n_held_scored=len(mean_ids),
            primary_estimator="posterior_mean_theta",
            stimulus_only_amp_spearman=float(np.nanmean(base_all)),
            posterior_mean_amp_spearman=float(np.nanmean(mean_all)),
            map_amp_spearman=(float(np.nanmean(map_all))
                              if np.isfinite(np.nanmean(map_all)) else None),
            ensemble_amp_spearman_median=float(ens_q[1]),
            ensemble_amp_spearman_ci95=[float(ens_q[0]), float(ens_q[2])],
            mean_vs_stimonly=cmp_mean, map_vs_stimonly=cmp_map,
            reference_bars=dict(stimulus_only_registered=0.129,
                                snsr01_twin_registered=0.1515,
                                snsr01_delta_registered=0.0225),
        ),
        beyond_first_hop=dict(
            FIRST=cmp_first, DEEP=cmp_deep,
            deep_degenerate=bool((not cmp_deep["excl0"])),
        ),
        honesty="Batched sim = engineering capability, NOT biological validation. "
                "Nominal normalized params on a generic reference connectome. A degenerate / "
                "bounded result is valid and expected.",
        wall_s=time.time() - t_all,
    )
    with open(args.out, "w") as f:
        json.dump(out, f, indent=2,
                  default=lambda o: None if isinstance(o, float) and not np.isfinite(o) else o)
    log(json.dumps(out, indent=2, default=str))
    log(f"[done] wall={out['wall_s']:.0f}s -> {args.out}", flush=True)


if __name__ == "__main__":
    main()
