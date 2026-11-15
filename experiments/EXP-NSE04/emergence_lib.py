#!/usr/bin/env python
"""EXP-NSE04 -- Emergent-dynamics-vs-matched-null library.

Does scaling / running a *connectome-constrained* network produce EMERGENT
dynamical signatures BEYOND what MATCHED NULL graphs of the same size produce?

This module provides, numpy/torch only (NO scipy, so it runs on a minimal CUDA GPU host):
  1. matched NULL graph generators at a given size, preserving increasing orders
     of structure while destroying higher-order wiring:
        (a) erdos_renyi      -- matched edge count only
        (b) config_degree    -- directed configuration model: exact in/out degree,
                                 E/I reassigned at the global fraction
        (c) config_degree_ei -- configuration model run SEPARATELY on E and I edges:
                                 exact per-node excitatory & inhibitory in/out degree
        (d) chung_lu         -- expected-degree model from the REAL degree sequence
     The REAL (sub)graph keeps its ACTUAL higher-order structure (motifs,
     reciprocity, modularity, convergent/divergent placement).
  2. a snowball (BFS) subgraph extractor, so matched nulls can be built at EACH
     size (emergence = real-vs-null gap at matched size, not real-vs-small).
  3. a TIME-RESOLVED LIF recorder (`simulate_record`) -- the validated EXP-FLY04b
     torch LIF equations/params, reused verbatim but recording population-activity
     time series (group-binned + neuron-sample) so we can compute dynamical
     signatures, not just total spike counts.
  4. biologically/dynamically meaningful SIGNATURES (not p-hacked): mean rate,
     dimensionality (participation ratio), intrinsic timescale, avalanche /
     branching-ratio criticality distance, assembly co-activation, and a
     localized-perturbation spatial-spread probe.

FRAMING HONESTY (PRD v2.0 Workstream G). This is EXPLORATORY scaling evidence on
SIMULATED dynamics over real wiring -- NOT biological validation, NOT a claim of
intelligence / consciousness / capability. "Emergent" here means, operationally and
only: a dynamical signature of the real connectome that lies OUTSIDE the bootstrap
distribution of matched null graphs that preserve its first/second-order structure.
We MEASURE the real-vs-null gap; we do not assume emergence.

Model params are identical to EXP-FLY04b/torch_lif.py (imported when available).
"""
from __future__ import annotations

import math

import numpy as np
import torch

# --- LIF params: import from the validated torch_lif if importable, else inline ---
try:  # pragma: no cover - import path depends on host
    import torch_lif as _TL

    V_0, V_RST, V_TH = _TL.V_0, _TL.V_RST, _TL.V_TH
    T_MBR, TAU, T_RFC, T_DLY = _TL.T_MBR, _TL.TAU, _TL.T_RFC, _TL.T_DLY
    W_SYN, F_POI, R_POI_HZ = _TL.W_SYN, _TL.F_POI, _TL.R_POI_HZ
    _PARAM_SOURCE = "torch_lif"
except Exception:  # identical constants to EXP-FLY04b/torch_lif.py default_params
    V_0 = V_RST = -52.0
    V_TH = -45.0
    T_MBR, TAU, T_RFC, T_DLY = 20.0, 5.0, 2.2, 1.8
    W_SYN, F_POI, R_POI_HZ = 0.275, 250, 150.0
    _PARAM_SOURCE = "inline"
W_POI = W_SYN * F_POI  # 68.75 mV per Poisson drive event


# ===========================================================================
# Snowball (BFS) subgraph: preserve LOCAL higher-order structure
# ===========================================================================
def snowball_subgraph(pre, post, contacts, sign, n_nodes, target_n, seed):
    """Induced subgraph on a BFS/snowball-sampled node set of size ~target_n.

    A random seed node is grown by breadth-first expansion along out- AND in-edges
    (undirected adjacency for growth) until target_n nodes are collected; the
    induced subgraph keeps ALL edges among them, preserving local motifs /
    reciprocity / community structure (unlike a random node sample, whose induced
    subgraph is near-empty). Returns remapped (pre,post,contacts,sign,n) arrays.
    """
    rng = np.random.default_rng(seed)
    if target_n >= n_nodes:
        return pre.copy(), post.copy(), contacts.copy(), sign.copy(), n_nodes, np.arange(n_nodes)
    # adjacency (CSR-like) for undirected growth, built with numpy only
    order_out = np.argsort(pre, kind="stable")
    out_sorted_pre = pre[order_out]
    out_nbr = post[order_out]
    out_ptr = np.searchsorted(out_sorted_pre, np.arange(n_nodes + 1))
    order_in = np.argsort(post, kind="stable")
    in_sorted_post = post[order_in]
    in_nbr = pre[order_in]
    in_ptr = np.searchsorted(in_sorted_post, np.arange(n_nodes + 1))

    start = int(rng.integers(0, n_nodes))
    visited = np.zeros(n_nodes, dtype=bool)
    visited[start] = True
    frontier = [start]
    collected = [start]
    while len(collected) < target_n and frontier:
        nxt = []
        rng.shuffle(frontier)
        for u in frontier:
            nbrs = np.concatenate([out_nbr[out_ptr[u]:out_ptr[u + 1]],
                                   in_nbr[in_ptr[u]:in_ptr[u + 1]]])
            if nbrs.size:
                nbrs = np.unique(nbrs)
                rng.shuffle(nbrs)
            for v in nbrs:
                if not visited[v]:
                    visited[v] = True
                    collected.append(int(v))
                    nxt.append(int(v))
                    if len(collected) >= target_n:
                        break
            if len(collected) >= target_n:
                break
        frontier = nxt
    nodes = np.array(sorted(collected), dtype=np.int64)
    remap = -np.ones(n_nodes, dtype=np.int64)
    remap[nodes] = np.arange(len(nodes))
    keep = (remap[pre] >= 0) & (remap[post] >= 0)
    spre = remap[pre[keep]].astype(np.int32)
    spost = remap[post[keep]].astype(np.int32)
    return (spre, spost, contacts[keep].astype(np.int32),
            sign[keep].astype(np.int8), len(nodes), nodes)


# ===========================================================================
# Simple-graph cleanup (self-loops + duplicate (pre,post) collapse)
# ===========================================================================
def _simplify(pre, post, contacts, sign, n):
    keep = pre != post
    pre, post, contacts, sign = pre[keep], post[keep], contacts[keep], sign[keep]
    key = pre.astype(np.int64) * n + post.astype(np.int64)
    _, first = np.unique(key, return_index=True)
    first.sort()
    return (pre[first].astype(np.int32), post[first].astype(np.int32),
            contacts[first].astype(np.int32), sign[first].astype(np.int8))


def _bootstrap_contacts(base_contacts, m, rng):
    return rng.choice(base_contacts, size=m).astype(np.int32)


# ===========================================================================
# NULL GENERATORS (matched to a given graph; numpy only)
# ===========================================================================
def null_erdos_renyi(pre, post, contacts, sign, n, seed):
    """(a) ER: matched directed edge count, uniform placement; E/I at global frac."""
    rng = np.random.default_rng(seed)
    m = len(pre)
    p_exc = float((sign > 0).mean())
    over = int(m * 1.15) + 16  # oversample to survive self-loop/dup removal
    npre = rng.integers(0, n, size=over, dtype=np.int64)
    npost = rng.integers(0, n, size=over, dtype=np.int64)
    c = _bootstrap_contacts(contacts, over, rng)
    s = np.where(rng.random(over) < p_exc, 1, -1).astype(np.int8)
    npre, npost, c, s = _simplify(npre.astype(np.int32), npost.astype(np.int32), c, s, n)
    if len(npre) > m:  # trim back to exact matched edge count
        npre, npost, c, s = npre[:m], npost[:m], c[:m], s[:m]
    return npre, npost, c, s, n


def _config_pair(out_deg, in_deg, rng):
    """Directed configuration model: pair out-stubs with shuffled in-stubs."""
    out_stubs = np.repeat(np.arange(len(out_deg), dtype=np.int64), out_deg)
    in_stubs = np.repeat(np.arange(len(in_deg), dtype=np.int64), in_deg)
    # equalise stub counts (rounding of separate E/I splits can differ by a few)
    L = min(len(out_stubs), len(in_stubs))
    if len(out_stubs) != len(in_stubs):
        out_stubs = rng.permutation(out_stubs)[:L]
        in_stubs = rng.permutation(in_stubs)[:L]
    else:
        rng.shuffle(in_stubs)
    rng.shuffle(out_stubs)
    return out_stubs, in_stubs


def null_config_degree(pre, post, contacts, sign, n, seed):
    """(b) Directed configuration model: EXACT in/out degree; E/I reassigned."""
    rng = np.random.default_rng(seed)
    out_deg = np.bincount(pre, minlength=n)
    in_deg = np.bincount(post, minlength=n)
    o, i = _config_pair(out_deg, in_deg, rng)
    c = _bootstrap_contacts(contacts, len(o), rng)
    p_exc = float((sign > 0).mean())
    s = np.where(rng.random(len(o)) < p_exc, 1, -1).astype(np.int8)
    return _simplify(o.astype(np.int32), i.astype(np.int32), c, s, n) + (n,)


def null_config_degree_ei(pre, post, contacts, sign, n, seed):
    """(c) STRONGEST matched null: configuration model run separately on E and I
    edges -> preserves each node's excitatory AND inhibitory in/out degree exactly,
    destroying only higher-order placement. (degree + E/I preserving)."""
    rng = np.random.default_rng(seed)
    out_arrs, in_arrs, c_arrs, s_arrs = [], [], [], []
    for sgn in (1, -1):
        em = sign == sgn if sgn > 0 else sign < 0
        od = np.bincount(pre[em], minlength=n)
        idg = np.bincount(post[em], minlength=n)
        o, i = _config_pair(od, idg, rng)
        out_arrs.append(o)
        in_arrs.append(i)
        c_arrs.append(_bootstrap_contacts(contacts[em], len(o), rng))
        s_arrs.append(np.full(len(o), sgn, dtype=np.int8))
    o = np.concatenate(out_arrs)
    i = np.concatenate(in_arrs)
    c = np.concatenate(c_arrs)
    s = np.concatenate(s_arrs)
    return _simplify(o.astype(np.int32), i.astype(np.int32), c, s, n) + (n,)


def null_chung_lu(pre, post, contacts, sign, n, seed):
    """(d) Chung-Lu expected-degree model from the REAL per-node degree sequence.

    p(i->j) ∝ out_deg[i] * in_deg[j]; sample ~m edges, then simplify. Softer than
    the configuration model (degrees preserved in EXPECTATION, not exactly) but
    node-matched to the real degree sequence; preserves E/I at the global fraction.
    """
    rng = np.random.default_rng(seed)
    m = len(pre)
    out_deg = np.bincount(pre, minlength=n).astype(np.float64)
    in_deg = np.bincount(post, minlength=n).astype(np.float64)
    p_out = out_deg / out_deg.sum()
    p_in = in_deg / in_deg.sum()
    over = int(m * 1.12) + 16
    npre = rng.choice(n, size=over, p=p_out).astype(np.int32)
    npost = rng.choice(n, size=over, p=p_in).astype(np.int32)
    c = _bootstrap_contacts(contacts, over, rng)
    p_exc = float((sign > 0).mean())
    s = np.where(rng.random(over) < p_exc, 1, -1).astype(np.int8)
    npre, npost, c, s = _simplify(npre, npost, c, s, n)
    if len(npre) > m:
        npre, npost, c, s = npre[:m], npost[:m], c[:m], s[:m]
    return npre, npost, c, s, n


NULL_GENERATORS = {
    "erdos_renyi": null_erdos_renyi,
    "config_degree": null_config_degree,
    "config_degree_ei": null_config_degree_ei,
    "chung_lu": null_chung_lu,
}


def graph_summary(pre, post, contacts, sign, n):
    """Measured first/second-order topology (for matched-ness provenance)."""
    m = len(pre)
    od = np.bincount(pre, minlength=n)
    idg = np.bincount(post, minlength=n)
    # reciprocity: fraction of edges whose reverse also exists (higher-order)
    fwd = set(zip(pre.tolist(), post.tolist())) if m < 4_000_000 else None
    recip = None
    if fwd is not None:
        rev = sum(1 for (a, b) in fwd if (b, a) in fwd)
        recip = rev / m if m else 0.0
    return {
        "n_nodes": int(n), "n_edges": int(m),
        "mean_degree": float(m / n) if n else 0.0,
        "frac_excitatory": float((sign > 0).mean()) if m else 0.0,
        "out_deg_max": int(od.max()) if m else 0,
        "in_deg_max": int(idg.max()) if m else 0,
        "out_deg_std": float(od.std()), "in_deg_std": float(idg.std()),
        "reciprocity": recip,
    }


# ===========================================================================
# Build torch sparse propagation matrix A[post,pre] = sign*contacts*W_SYN
# ===========================================================================
def build_A(pre, post, contacts, sign, n, device, dtype=torch.float32):
    tpost = torch.from_numpy(post.astype(np.int64))
    tpre = torch.from_numpy(pre.astype(np.int64))
    w = (torch.from_numpy(sign.astype(np.float64))
         * torch.from_numpy(contacts.astype(np.float64))).to(dtype) * W_SYN
    A = (torch.sparse_coo_tensor(torch.stack([tpost, tpre]), w, size=(n, n))
         .coalesce().to_sparse_csr().to(device))
    return A


# ===========================================================================
# TIME-RESOLVED LIF recorder (exact EXP-FLY04b dynamics + population recording)
# ===========================================================================
def simulate_record(A, n, driven_idx, device, *, dt=0.1, t_run_ms=2000.0, seed=0,
                    dtype=torch.float32, drive_rate_hz=R_POI_HZ, bin_ms=5.0,
                    n_groups=64, n_sample=512, block_refrac_input=True,
                    force_spike_idx=None, group_id=None, sample_idx=None):
    """One trial of the validated LIF, recording population activity time series.

    Dynamics mirror EXP-FLY04b/torch_lif.simulate verbatim (exact exponential
    integration; Brian2-faithful refractory-input discard; delay ring buffer;
    driven neurons have refractory period 0). Additions, pure *recording*:
      - pop_count[t]        : total spikes at each dt step (criticality/avalanches)
      - group_act[g, b]     : spikes per random group g per bin b (dimensionality)
      - sample_act[k, b]    : spikes per sampled neuron k per bin b (fine PR)
      - counts[i]           : total spikes per neuron (mean rate / perturbation)
    `force_spike_idx` forces those neurons to spike at t=0 (localized-perturbation
    probe); with drive_rate_hz=0 and a localized force set this measures spread.
    """
    gen = torch.Generator(device=device)
    gen.manual_seed(seed)
    a, b = 1.0 / T_MBR, 1.0 / TAU
    Ev, Eg = math.exp(-a * dt), math.exp(-b * dt)
    coef = a * (Eg - Ev) / (a - b)
    v_drive = V_0 * (1.0 - Ev)
    n_delay = max(1, round(T_DLY / dt))
    n_rfc = round(T_RFC / dt)
    n_steps = round(t_run_ms / dt)
    bin_steps = max(1, round(bin_ms / dt))
    n_bins = n_steps // bin_steps

    v = torch.full((n,), V_0, device=device, dtype=dtype)
    g = torch.zeros(n, device=device, dtype=dtype)
    ref = torch.zeros(n, device=device, dtype=torch.int32)
    counts = torch.zeros(n, device=device, dtype=torch.int64)
    n_rfc_vec = torch.full((n,), n_rfc, device=device, dtype=torch.int32)

    drv = torch.as_tensor(driven_idx, dtype=torch.long, device=device)
    n_rfc_vec[drv] = 0  # driven neurons: refractory 0 (sugar-like)
    lam = drive_rate_hz * 1e-3 * dt
    lam_t = torch.full((len(drv),), lam, device=device, dtype=dtype) if len(drv) else None

    ring = torch.zeros((n_delay, n), device=device, dtype=dtype)

    # recording buffers
    pop_count = torch.zeros(n_steps, device=device, dtype=torch.float32)
    if group_id is None:
        gg = np.random.default_rng(12345).integers(0, n_groups, size=n)
        group_id = torch.as_tensor(gg, dtype=torch.long, device=device)
    else:
        group_id = torch.as_tensor(group_id, dtype=torch.long, device=device)
    if sample_idx is None:
        ns = min(n_sample, n)
        sample_idx = torch.as_tensor(
            np.random.default_rng(999).choice(n, size=ns, replace=False),
            dtype=torch.long, device=device)
    else:
        sample_idx = torch.as_tensor(sample_idx, dtype=torch.long, device=device)
    group_act = torch.zeros((n_groups, n_bins), device=device, dtype=torch.float32)
    sample_act = torch.zeros((len(sample_idx), n_bins), device=device, dtype=torch.float32)
    gbuf = torch.zeros(n_groups, device=device, dtype=torch.float32)
    sbuf = torch.zeros(len(sample_idx), device=device, dtype=torch.float32)

    force0 = None
    if force_spike_idx is not None and len(force_spike_idx):
        force0 = torch.as_tensor(force_spike_idx, dtype=torch.long, device=device)

    for t in range(n_steps):
        ref = torch.clamp(ref - 1, min=0)
        active = ref == 0
        v = torch.where(active, v * Ev + v_drive + coef * g, v)
        g = torch.where(active, g * Eg, g)
        spk = (v > V_TH) & active
        if t == 0 and force0 is not None:
            spk[force0] = True  # localized perturbation: force seed spikes at t=0
        slot = t % n_delay
        delayed = ring[slot]
        if bool(delayed.any()):
            dg = torch.mv(A, delayed)
            if block_refrac_input:
                dg = dg * active.to(dtype)
            g = g + dg
        if lam_t is not None and drive_rate_hz > 0:
            v[drv] += W_POI * torch.poisson(lam_t, generator=gen)
        ring[slot] = spk.to(dtype)
        counts += spk.to(torch.int64)
        v = torch.where(spk, torch.full_like(v, V_RST), v)
        g = torch.where(spk, torch.zeros_like(g), g)
        ref = torch.where(spk, n_rfc_vec, ref)

        spk_f = spk.to(torch.float32)
        pop_count[t] = spk_f.sum()
        if n_bins:
            gbuf.index_add_(0, group_id, spk_f)
            sbuf += spk_f[sample_idx]
            if (t + 1) % bin_steps == 0:
                bidx = (t + 1) // bin_steps - 1
                if bidx < n_bins:
                    group_act[:, bidx] = gbuf
                    sample_act[:, bidx] = sbuf
                gbuf.zero_()
                sbuf.zero_()

    if device.type == "cuda":
        torch.cuda.synchronize()
    return {
        "counts": counts.cpu().numpy(),
        "pop_count": pop_count.cpu().numpy(),
        "group_act": group_act.cpu().numpy(),
        "sample_act": sample_act.cpu().numpy(),
        "n_steps": n_steps, "bin_steps": bin_steps, "n_bins": n_bins,
        "n_rfc": n_rfc, "dt_ms": dt,
    }


# ===========================================================================
# DYNAMICAL SIGNATURES (from a recording)
# ===========================================================================
def _participation_ratio(X):
    """PR = (sum lambda)^2 / sum(lambda^2) of the covariance of X (vars x samples).

    Dimensionality of population activity: 1 == one dominant mode, up to n_vars for
    isotropic. Computed on z-scored variables so it reflects correlation structure.
    """
    X = np.asarray(X, dtype=np.float64)
    if X.shape[1] < 3 or X.shape[0] < 2:
        return float("nan")
    sd = X.std(axis=1, keepdims=True)
    keep = sd[:, 0] > 0
    if keep.sum() < 2:
        return float("nan")
    Xz = (X[keep] - X[keep].mean(axis=1, keepdims=True)) / sd[keep]
    C = np.cov(Xz)
    ev = np.linalg.eigvalsh(C)
    ev = ev[ev > 1e-12]
    if ev.size == 0:
        return float("nan")
    return float((ev.sum() ** 2) / (ev ** 2).sum())


def _intrinsic_timescale_ms(sig, bin_ms, max_lag_bins=40):
    """Integrated autocorrelation time of a binned population-rate signal (ms).

    Operates on the binned population activity (smoother than per-dt counts); the
    area under the normalised ACF up to the first zero crossing is a single
    intrinsic-timescale summary (longer = slower / more temporally structured)."""
    x = np.asarray(sig, dtype=np.float64)
    x = x - x.mean()
    if x.std() == 0 or len(x) < 5:
        return float("nan")
    max_lag = min(max_lag_bins, len(x) - 1)
    denom = np.dot(x, x)
    tau = 0.0
    for k in range(1, max_lag + 1):
        c = np.dot(x[:len(x) - k], x[k:]) / denom
        if c <= 0:
            break
        tau += c
    return float(tau * bin_ms)


def _gini(x):
    """Gini concentration of a non-negative vector (0 = uniform, ->1 = concentrated)."""
    x = np.sort(np.asarray(x, dtype=np.float64))
    n = len(x)
    s = x.sum()
    if n == 0 or s == 0:
        return float("nan")
    return float((2.0 * np.arange(1, n + 1) - n - 1).dot(x) / (n * s))


def _avalanche_stats(pop_count, dt_ms, bin_ms=2.0):
    """Branching ratio, criticality distance, and avalanche-size spread.

    Spikes are re-binned at bin_ms; avalanches are maximal runs of non-empty bins.
    - branching_ratio sigma: slope of A(t+1) ~ A(t) within avalanches (criticality
      at sigma ~ 1).  criticality_distance = |sigma - 1|.
    - size distribution: mean, cv, and log-log tail slope (power-law-ish at crit).
    """
    x = np.asarray(pop_count, dtype=np.float64)
    bs = max(1, round(bin_ms / dt_ms))
    nb = len(x) // bs
    if nb < 10:
        return {"branching_ratio": float("nan"), "criticality_distance": float("nan"),
                "n_avalanches": 0, "aval_size_mean": float("nan"),
                "aval_size_cv": float("nan"), "aval_tail_slope": float("nan")}
    a = x[:nb * bs].reshape(nb, bs).sum(axis=1)
    active = a > 0
    # branching ratio from successive active bins
    pairs_prev, pairs_next = [], []
    sizes = []
    i = 0
    while i < nb:
        if active[i]:
            j = i
            s = 0.0
            while j < nb and active[j]:
                s += a[j]
                if j + 1 < nb and active[j + 1]:
                    pairs_prev.append(a[j])
                    pairs_next.append(a[j + 1])
                j += 1
            sizes.append(s)
            i = j
        else:
            i += 1
    sigma = float("nan")
    if len(pairs_prev) >= 5:
        pp = np.array(pairs_prev)
        pn = np.array(pairs_next)
        if pp.std() > 0:
            sigma = float(np.cov(pp, pn)[0, 1] / np.var(pp))
    sizes = np.array(sizes) if sizes else np.array([])
    tail = float("nan")
    if sizes.size >= 20:
        s_sorted = np.sort(sizes)
        ccdf = 1.0 - np.arange(len(s_sorted)) / len(s_sorted)
        m = (s_sorted > 0) & (ccdf > 0)
        if m.sum() >= 10:
            tail = float(np.polyfit(np.log(s_sorted[m]), np.log(ccdf[m]), 1)[0])
    return {
        "branching_ratio": sigma,
        "criticality_distance": abs(sigma - 1.0) if sigma == sigma else float("nan"),
        "n_avalanches": int(sizes.size),
        "aval_size_mean": float(sizes.mean()) if sizes.size else float("nan"),
        "aval_size_cv": float(sizes.std() / sizes.mean()) if sizes.size and sizes.mean() > 0 else float("nan"),
        "aval_tail_slope": tail,
    }


def _coactivation(group_act):
    """Assembly co-activation: mean |pairwise correlation| among group activities,
    and the top eigenvalue fraction of the group correlation matrix (assembly
    dominance). Higher = more structured co-activation beyond independence."""
    X = np.asarray(group_act, dtype=np.float64)
    sd = X.std(axis=1)
    keep = sd > 0
    if keep.sum() < 3:
        return {"mean_abs_corr": float("nan"), "top_eig_frac": float("nan")}
    Xz = (X[keep] - X[keep].mean(axis=1, keepdims=True)) / sd[keep][:, None]
    R = np.corrcoef(Xz)
    off = R[~np.eye(R.shape[0], dtype=bool)]
    ev = np.linalg.eigvalsh(R)
    return {"mean_abs_corr": float(np.abs(off).mean()),
            "top_eig_frac": float(ev.max() / ev.sum()) if ev.sum() > 0 else float("nan")}


def signatures(rec, n_nodes, t_run_ms, driven_idx=None):
    """All dynamical signatures from one recording.

    If ``driven_idx`` is given, recruitment / spatial-spread metrics are computed on
    the NON-DRIVEN (downstream) population only -- isolating recurrent propagation
    from the identical external drive (localized-perturbation spread)."""
    counts = rec["counts"]
    t_sec = t_run_ms / 1000.0
    total = int(counts.sum())
    bin_ms = rec["bin_steps"] * rec["dt_ms"]
    pop_binned = rec["group_act"].sum(axis=0)  # population activity per bin
    out = {
        "mean_rate_hz": float(total / n_nodes / t_sec),
        "frac_fired": float((counts > 0).mean()),
        "total_spikes": total,
        "pr_groups": _participation_ratio(rec["group_act"]),
        "pr_sample": _participation_ratio(rec["sample_act"]),
        "intrinsic_timescale_ms": _intrinsic_timescale_ms(pop_binned, bin_ms),
    }
    out.update(_avalanche_stats(rec["pop_count"], rec["dt_ms"]))
    out.update(_coactivation(rec["group_act"]))
    if driven_idx is not None:
        mask = np.zeros(n_nodes, dtype=bool)
        mask[np.asarray(driven_idx, dtype=np.int64)] = True
        nd = ~mask
        nd_counts = counts[nd]
        nnd = int(nd.sum())
        out.update({
            "nd_frac_fired": float((nd_counts > 0).mean()) if nnd else float("nan"),
            "nd_mean_rate_hz": float(nd_counts.sum() / nnd / t_sec) if nnd else float("nan"),
            "nd_reached": int((nd_counts > 0).sum()),
            # spatial concentration of downstream recruitment: convergent (real) vs
            # scattered (null). Gini over non-driven neurons that fired at all.
            "nd_concentration_gini": _gini(nd_counts),
            "nd_frac_in_top1pct": float(
                np.sort(nd_counts)[::-1][:max(1, nnd // 100)].sum() / nd_counts.sum())
            if nd_counts.sum() > 0 else float("nan"),
        })
    return out


def local_cluster_seed(pre, post, n, k, seed):
    """A small CONNECTED seed cluster (mini-snowball) for a localized perturbation.

    Grows a BFS ball of ~k nodes from a random start along out/in edges, so the
    perturbation is spatially/structurally LOCAL (not a scatter of random nodes)."""
    spre, spost, _, _, kn, nodes = snowball_subgraph(
        pre, post, np.ones(len(pre), np.int32), np.ones(len(pre), np.int8), n, k, seed)
    return nodes.astype(np.int64)
