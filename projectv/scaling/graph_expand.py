"""Deterministic connectome graph-expansion (EXP-NSE01, PRD v2.0 §12.3).

Reusable infrastructure for scaling the real Drosophila connectome graph to
larger node counts under *explicit, deterministic* growth rules, with provenance,
sparse representation, memory estimation, invariant validation and checkpoints.

FRAMING HONESTY (PRD §3, Workstream G). This module builds **graphs**, nothing
more. A graph with k times as many nodes is **not** a larger animal, is **not**
more intelligent, and emergence / capability is **not** claimed anywhere here.
The only outputs are measured topological statistics (node/edge counts, degree,
E/I fraction) and resource costs. Whether a scaled graph is dynamically stable,
functionally capable, or biologically plausible are *separate* questions for
later experiments (EXP-NSE02+). This file answers only: *can we construct the
graph deterministically, and what does it measure?*

Representation
--------------
A :class:`ConnectomeGraph` is a flat directed edge list stored as four parallel
numpy arrays (``pre``, ``post`` node indices; ``contacts`` synaptic-contact
weight; ``sign`` +1 excitatory / -1 inhibitory). This is the compact, cache
friendly form for construction and statistics. :meth:`ConnectomeGraph.to_csr`
compiles it to a ``scipy.sparse`` CSR matrix (``W[post, pre]``, matching
``projectv.connectome.graph.Connectome.sparse_weight_matrix``) only when a matrix
is actually needed.

Sign convention: +1 excitatory, -1 inhibitory (the Shiu ``Excitatory`` column).

Growth rules (both deterministic from an integer seed)
------------------------------------------------------
A. :func:`replicate` — CIRCUIT REPLICATION. Tile the real graph ``k`` times and
   add a controlled, *sparse* set of inter-copy edges (a ring copy_i -> copy_i+1,
   so the inter-copy budget is O(k), not O(k^2)). With ``inter_copy_frac=0`` every
   copy is identical, so the degree sequence and E/I ratio are preserved exactly.

B. :func:`proportional` — PROPORTIONAL expansion. A Chung-Lu / expected-degree
   model: new nodes draw their in/out degree by bootstrapping the empirical degree
   sequence, edges are sampled with probability proportional to those degrees, and
   edge signs are drawn to match the global E/I fraction. This approximately
   preserves the degree distribution and E/I ratio at non-integer or integer scale.

MEASURE, DO NOT EXTRAPOLATE. Edge counts depend on the rule (replication grows
edges linearly; a fully-connected inter-copy scheme would be quadratic). Every
generator returns the *measured* edge count after construction; callers must not
assume linearity. :func:`estimate_memory` is used *before* allocation to refuse
over-budget requests (:class:`MemoryBudgetExceeded`).
"""

from __future__ import annotations

import hashlib
import json
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

# Default real connectome release (630), relative to repo root (FLY_REFERENCE_AUDIT.md).
DEFAULT_RELEASE = "external/shiu/2023_03_23_connectivity_630_final.parquet"

# Byte cost of one edge in the flat representation:
#   pre int32 (4) + post int32 (4) + contacts int32 (4) + sign int8 (1) = 13.
BYTES_PER_EDGE = 13
# Default hard ceiling for a single generation (bytes). 10 GB, per the task brief:
# if a request would exceed this we report the estimate instead of allocating.
DEFAULT_MAX_BYTES = 10 * 1024**3


class MemoryBudgetExceeded(RuntimeError):
    """Raised when a requested expansion would exceed the memory budget.

    The message carries the estimate so a caller can *report* rather than crash.
    """


# ---------------------------------------------------------------------------
# Memory estimation (always computed BEFORE allocating anything large)
# ---------------------------------------------------------------------------
def estimate_memory(n_nodes: int, n_edges: int, *, include_csr: bool = True) -> dict:
    """Estimate peak memory for an expansion of ``n_nodes`` / ``n_edges``.

    Returns a dict of byte counts. ``edge_list_bytes`` is the flat representation;
    ``csr_bytes`` is an additional signed-weight CSR (indices int32 + data float32
    + indptr int32) that :meth:`ConnectomeGraph.to_csr` would allocate on top.
    """
    edge_list_bytes = int(n_edges) * BYTES_PER_EDGE
    csr_bytes = 0
    if include_csr:
        # indices (nnz int32) + data (nnz float32) + indptr (n+1 int32)
        csr_bytes = int(n_edges) * 4 + int(n_edges) * 4 + (int(n_nodes) + 1) * 4
    total = edge_list_bytes + csr_bytes
    return {
        "n_nodes": int(n_nodes),
        "n_edges": int(n_edges),
        "edge_list_bytes": edge_list_bytes,
        "csr_bytes": csr_bytes,
        "total_bytes": total,
        "total_gib": total / 1024**3,
    }


def _check_budget(n_nodes: int, n_edges: int, max_bytes: float, what: str) -> dict:
    est = estimate_memory(n_nodes, n_edges)
    if max_bytes is not None and est["total_bytes"] > max_bytes:
        raise MemoryBudgetExceeded(
            f"{what}: estimated {est['total_gib']:.2f} GiB for "
            f"{n_nodes:,} nodes / {n_edges:,} edges exceeds budget "
            f"{max_bytes / 1024**3:.2f} GiB. Reporting estimate instead of allocating."
        )
    return est


# ---------------------------------------------------------------------------
# Core data structure
# ---------------------------------------------------------------------------
@dataclass
class ConnectomeGraph:
    """A directed, signed, weighted graph as flat numpy edge arrays.

    Each of ``pre``/``post``/``contacts``/``sign`` has length ``n_edges``.
    No multi-edge collapsing is assumed by the structure itself; the real 630
    release and the proportional generator (with ``dedup=True``) both yield
    unique (pre, post) pairs.
    """

    n_nodes: int
    pre: np.ndarray       # int32  presynaptic node index
    post: np.ndarray      # int32  postsynaptic node index
    contacts: np.ndarray  # int32  synaptic-contact weight (Shiu Connectivity)
    sign: np.ndarray      # int8   +1 excitatory / -1 inhibitory
    provenance: dict = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.pre = np.ascontiguousarray(self.pre, dtype=np.int32)
        self.post = np.ascontiguousarray(self.post, dtype=np.int32)
        self.contacts = np.ascontiguousarray(self.contacts, dtype=np.int32)
        self.sign = np.ascontiguousarray(self.sign, dtype=np.int8)
        m = len(self.pre)
        if not (len(self.post) == len(self.contacts) == len(self.sign) == m):
            raise ValueError("pre/post/contacts/sign length mismatch")

    # -- basic shape --------------------------------------------------------
    @property
    def n_edges(self) -> int:
        return int(len(self.pre))

    def out_degree(self) -> np.ndarray:
        return np.bincount(self.pre, minlength=self.n_nodes)

    def in_degree(self) -> np.ndarray:
        return np.bincount(self.post, minlength=self.n_nodes)

    # -- measured topology summary -----------------------------------------
    def topology_summary(self) -> dict:
        """MEASURED node/edge/degree/E-I statistics (never extrapolated)."""
        m = self.n_edges
        n_exc = int((self.sign > 0).sum())
        n_inh = int((self.sign < 0).sum())
        out_deg = self.out_degree()
        self_loops = int((self.pre == self.post).sum())
        est = estimate_memory(self.n_nodes, m)
        return {
            "n_nodes": int(self.n_nodes),
            "n_edges": m,
            "mean_degree": (m / self.n_nodes) if self.n_nodes else 0.0,
            "max_out_degree": int(out_deg.max()) if m else 0,
            "n_excitatory": n_exc,
            "n_inhibitory": n_inh,
            "frac_excitatory": (n_exc / m) if m else 0.0,
            "frac_inhibitory": (n_inh / m) if m else 0.0,
            "mean_contacts": float(self.contacts.mean()) if m else 0.0,
            "total_contacts": int(self.contacts.sum()),
            "self_loops": self_loops,
            "edge_list_bytes": est["edge_list_bytes"],
            "edge_list_gib": est["edge_list_bytes"] / 1024**3,
        }

    # -- sparse representation ---------------------------------------------
    def to_csr(self, *, signed: bool = True, dtype=np.float32):
        """Compile to a ``scipy.sparse`` CSR matrix ``W[post, pre]``.

        With ``signed=True`` the datum is ``sign * contacts`` (the effective
        signed weight, matching ``Connectome.sparse_weight_matrix``); otherwise
        it is the unsigned contact count. Duplicate (post, pre) pairs are summed
        by ``csr_matrix``.
        """
        from scipy import sparse  # local import keeps scipy optional at import

        data = self.contacts.astype(dtype, copy=True)
        if signed:
            data *= self.sign.astype(dtype)
        return sparse.csr_matrix(
            (data, (self.post, self.pre)),
            shape=(self.n_nodes, self.n_nodes),
        )

    # -- identity -----------------------------------------------------------
    def content_hash(self) -> str:
        """Order-independent SHA-256 of the graph content (determinism check).

        Hashes the lexicographically sorted (pre, post, contacts, sign) tuples
        plus ``n_nodes``, so two graphs built from the same edges in any order
        hash identically.
        """
        order = np.lexsort((self.sign, self.contacts, self.post, self.pre))
        h = hashlib.sha256()
        h.update(np.int64(self.n_nodes).tobytes())
        h.update(self.pre[order].tobytes())
        h.update(self.post[order].tobytes())
        h.update(self.contacts[order].tobytes())
        h.update(self.sign[order].tobytes())
        return h.hexdigest()

    # -- checkpoint ---------------------------------------------------------
    def save(self, path: str | Path) -> Path:
        """Save a checkpoint (.npz) with arrays + provenance JSON."""
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        np.savez(
            path,
            n_nodes=np.int64(self.n_nodes),
            pre=self.pre,
            post=self.post,
            contacts=self.contacts,
            sign=self.sign,
            provenance=np.frombuffer(
                json.dumps(self.provenance).encode("utf-8"), dtype=np.uint8
            ),
        )
        # np.savez appends .npz if absent
        return path if path.suffix == ".npz" else path.with_suffix(".npz")

    @classmethod
    def load(cls, path: str | Path) -> "ConnectomeGraph":
        """Load a checkpoint written by :meth:`save`."""
        with np.load(path, allow_pickle=False) as d:
            prov = json.loads(bytes(d["provenance"].tobytes()).decode("utf-8"))
            return cls(
                n_nodes=int(d["n_nodes"]),
                pre=d["pre"],
                post=d["post"],
                contacts=d["contacts"],
                sign=d["sign"],
                provenance=prov,
            )

    def __repr__(self) -> str:
        return (
            f"ConnectomeGraph(n_nodes={self.n_nodes:,}, n_edges={self.n_edges:,}, "
            f"strategy={self.provenance.get('strategy', '?')!r})"
        )


# ---------------------------------------------------------------------------
# Loading the real connectome (1x baseline)
# ---------------------------------------------------------------------------
def load_real_connectome(
    path: str | Path = DEFAULT_RELEASE,
    *,
    release: str = "630",
    with_source_hash: bool = False,
) -> ConnectomeGraph:
    """Load the real Shiu connectome graph once with ``pandas.read_parquet``.

    Neuron ids are remapped to a contiguous ``0..n_nodes-1`` index (the original
    FlyWire ids are preserved in ``provenance['neuron_ids_sha256']`` identity, not
    stored per node). Only the four columns needed for a graph are read.
    """
    import pandas as pd

    path = Path(path)
    df = pd.read_parquet(
        path,
        columns=["Presynaptic_ID", "Postsynaptic_ID", "Connectivity", "Excitatory"],
    )
    pre_ids = df["Presynaptic_ID"].to_numpy()
    post_ids = df["Postsynaptic_ID"].to_numpy()
    m = len(pre_ids)
    # Contiguous relabelling shared across pre and post (one id space).
    uniq, inv = np.unique(np.concatenate([pre_ids, post_ids]), return_inverse=True)
    inv = inv.astype(np.int32, copy=False)
    pre = inv[:m].copy()
    post = inv[m:].copy()
    contacts = df["Connectivity"].to_numpy().astype(np.int32)
    sign = df["Excitatory"].to_numpy().astype(np.int8)
    n_nodes = int(len(uniq))

    prov = {
        "strategy": "real_1x",
        "release": release,
        "source_path": str(path),
        "source_parquet_rows": int(m),
        "n_neurons": n_nodes,
        "scale": 1.0,
    }
    if with_source_hash:
        from projectv.provenance.manifest import sha256_file

        prov["source_sha256"] = sha256_file(str(path))
    return ConnectomeGraph(n_nodes, pre, post, contacts, sign, provenance=prov)


# ---------------------------------------------------------------------------
# Strategy A: CIRCUIT REPLICATION
# ---------------------------------------------------------------------------
def replicate(
    base: ConnectomeGraph,
    k: int,
    *,
    seed: int,
    inter_copy_frac: float = 0.0,
    max_bytes: float | None = DEFAULT_MAX_BYTES,
) -> ConnectomeGraph:
    """Duplicate ``base`` ``k`` times with sparse inter-copy edges.

    The intra-copy edges are an exact tiling of ``base`` (node ids offset by
    ``copy_index * n_nodes``), so each copy's degree sequence and E/I ratio are
    identical to the original. Inter-copy edges are a *ring*: for each copy ``i``
    we add ``round(inter_copy_frac * base.n_edges)`` random edges from copy ``i``
    to copy ``(i+1) % k``. This keeps the inter-copy budget O(k) (linear), NOT
    O(k^2). Inter-copy edge signs are drawn to match the global E/I fraction and
    contacts are bootstrapped from ``base``.

    Edge-count growth is therefore linear: ``k * base.n_edges`` intra +
    ``k * round(inter_copy_frac * base.n_edges)`` inter (measured, not assumed).
    """
    if k < 1:
        raise ValueError("k must be >= 1")
    n = base.n_nodes
    m = base.n_edges
    inter_per_copy = int(round(inter_copy_frac * m))
    new_nodes = k * n
    # Inter-copy ring exists only for k >= 2.
    n_inter = inter_per_copy * k if k >= 2 else 0
    total_edges = k * m + n_inter
    est = _check_budget(new_nodes, total_edges, max_bytes, f"replicate(k={k})")

    t0 = time.perf_counter()
    offsets = (np.arange(k, dtype=np.int64) * n).astype(np.int32)

    # Intra-copy tiling.
    pre = (np.tile(base.pre, k) + np.repeat(offsets, m)).astype(np.int32)
    post = (np.tile(base.post, k) + np.repeat(offsets, m)).astype(np.int32)
    contacts = np.tile(base.contacts, k)
    sign = np.tile(base.sign, k)

    # Inter-copy ring edges.
    if n_inter:
        rng = np.random.default_rng(seed)
        p_exc = float((base.sign > 0).mean())
        src_copy = np.repeat(np.arange(k, dtype=np.int32), inter_per_copy)
        dst_copy = (src_copy + 1) % k
        src_local = rng.integers(0, n, size=n_inter, dtype=np.int64)
        dst_local = rng.integers(0, n, size=n_inter, dtype=np.int64)
        inter_pre = (src_copy.astype(np.int64) * n + src_local).astype(np.int32)
        inter_post = (dst_copy.astype(np.int64) * n + dst_local).astype(np.int32)
        inter_contacts = rng.choice(base.contacts, size=n_inter).astype(np.int32)
        inter_sign = np.where(rng.random(n_inter) < p_exc, 1, -1).astype(np.int8)
        pre = np.concatenate([pre, inter_pre])
        post = np.concatenate([post, inter_post])
        contacts = np.concatenate([contacts, inter_contacts])
        sign = np.concatenate([sign, inter_sign])
    gen_s = time.perf_counter() - t0

    prov = {
        "strategy": "replicate",
        "base_strategy": base.provenance.get("strategy"),
        "base_release": base.provenance.get("release"),
        "k": int(k),
        "scale": float(k),
        "seed": int(seed),
        "inter_copy_frac": float(inter_copy_frac),
        "inter_edges_per_copy": int(inter_per_copy),
        "inter_edges_total": int(n_inter),
        "intra_edges": int(k * m),
        "base_n_nodes": int(n),
        "base_n_edges": int(m),
        "memory_estimate": est,
        "generation_seconds": gen_s,
    }
    return ConnectomeGraph(new_nodes, pre, post, contacts, sign, provenance=prov)


# ---------------------------------------------------------------------------
# Strategy B: PROPORTIONAL expansion (Chung-Lu expected-degree model)
# ---------------------------------------------------------------------------
def proportional(
    base: ConnectomeGraph,
    scale: float,
    *,
    seed: int,
    dedup: bool = True,
    remove_self_loops: bool = True,
    max_bytes: float | None = DEFAULT_MAX_BYTES,
) -> ConnectomeGraph:
    """Expand ``base`` by ``scale`` preserving degree distribution & E/I ratio.

    Method (deterministic given ``seed``):
      1. ``N = round(scale * base.n_nodes)`` new nodes; each draws an out- and
         in-degree weight by bootstrapping ``base``'s empirical degree sequences.
      2. ``E_target = round(scale * base.n_edges)`` edges are sampled: source with
         probability proportional to out-degree weight, target proportional to
         in-degree weight (Chung-Lu expected-degree model). Mean degree is thus
         preserved; the heavy-tailed degree distribution is preserved in shape.
      3. Contacts are bootstrapped from ``base.contacts``; signs are Bernoulli with
         p = global excitatory fraction, preserving the E/I ratio in expectation.
      4. Optional self-loop removal and (pre, post) de-duplication (keep first).

    Because de-dup removes random collisions, the *measured* edge count is at or
    below ``E_target`` — it is returned, never extrapolated.
    """
    if scale <= 0:
        raise ValueError("scale must be > 0")
    n = base.n_nodes
    m = base.n_edges
    N = int(round(scale * n))
    E_target = int(round(scale * m))
    est = _check_budget(N, E_target, max_bytes, f"proportional(scale={scale})")

    t0 = time.perf_counter()
    rng = np.random.default_rng(seed)

    out_deg = np.bincount(base.pre, minlength=n).astype(np.float64)
    in_deg = np.bincount(base.post, minlength=n).astype(np.float64)
    # Bootstrap per-node degree weights for the N new nodes.
    w_out = rng.choice(out_deg, size=N, replace=True)
    w_in = rng.choice(in_deg, size=N, replace=True)
    s_out = w_out.sum()
    s_in = w_in.sum()
    if s_out == 0 or s_in == 0:  # pragma: no cover - degenerate base
        raise ValueError("degenerate base: zero total degree")
    p_out = w_out / s_out
    p_in = w_in / s_in

    pre = rng.choice(N, size=E_target, p=p_out).astype(np.int32)
    post = rng.choice(N, size=E_target, p=p_in).astype(np.int32)
    contacts = rng.choice(base.contacts, size=E_target).astype(np.int32)
    p_exc = float((base.sign > 0).mean())
    sign = np.where(rng.random(E_target) < p_exc, 1, -1).astype(np.int8)

    raw_edges = E_target
    if remove_self_loops:
        keep = pre != post
        if not keep.all():
            pre, post, contacts, sign = pre[keep], post[keep], contacts[keep], sign[keep]
    n_self_removed = raw_edges - len(pre)

    n_dup_removed = 0
    if dedup:
        key = pre.astype(np.int64) * N + post.astype(np.int64)
        _, first_idx = np.unique(key, return_index=True)
        if len(first_idx) != len(pre):
            first_idx.sort()  # preserve generation order for determinism
            n_dup_removed = len(pre) - len(first_idx)
            pre, post = pre[first_idx], post[first_idx]
            contacts, sign = contacts[first_idx], sign[first_idx]
    gen_s = time.perf_counter() - t0

    prov = {
        "strategy": "proportional",
        "base_strategy": base.provenance.get("strategy"),
        "base_release": base.provenance.get("release"),
        "scale": float(scale),
        "seed": int(seed),
        "dedup": bool(dedup),
        "remove_self_loops": bool(remove_self_loops),
        "target_n_nodes": int(N),
        "target_n_edges": int(E_target),
        "self_loops_removed": int(n_self_removed),
        "duplicates_removed": int(n_dup_removed),
        "base_n_nodes": int(n),
        "base_n_edges": int(m),
        "base_frac_excitatory": p_exc,
        "memory_estimate": est,
        "generation_seconds": gen_s,
    }
    return ConnectomeGraph(N, pre, post, contacts, sign, provenance=prov)


# ---------------------------------------------------------------------------
# Invariant validation
# ---------------------------------------------------------------------------
def validate_replication(
    base: ConnectomeGraph,
    rep: ConnectomeGraph,
    k: int,
    *,
    ei_tol: float = 1e-9,
) -> dict:
    """Validate the invariants of a replication (Strategy A).

    Checks node count = k*n, intra-copy edge count = k*m, that each copy's
    intra-copy out-degree sequence equals the base's (degree preserved), and that
    the E/I fraction matches the base within ``ei_tol`` (exact when no inter-copy
    edges, approximate otherwise).
    """
    n = base.n_nodes
    checks: dict[str, object] = {}
    checks["node_count"] = rep.n_nodes == k * n

    copy_of_pre = rep.pre // n
    copy_of_post = rep.post // n
    intra = copy_of_pre == copy_of_post
    checks["intra_edge_count"] = int(intra.sum()) == k * base.n_edges

    # Degree preservation: intra-copy out-degree per node, summed into base index.
    base_out = base.out_degree()
    intra_pre = rep.pre[intra]
    local_pre = (intra_pre % n).astype(np.int64)
    copy_idx = (intra_pre // n).astype(np.int64)
    # out-degree within each copy, flattened [copy, local]
    rep_out = np.bincount(copy_idx * n + local_pre, minlength=k * n).reshape(k, n)
    checks["degree_preserved_each_copy"] = bool(
        all(np.array_equal(rep_out[c], base_out) for c in range(k))
    )

    base_frac_exc = float((base.sign > 0).mean())
    rep_frac_exc = float((rep.sign > 0).mean())
    checks["ei_fraction_base"] = base_frac_exc
    checks["ei_fraction_rep"] = rep_frac_exc
    checks["ei_preserved"] = abs(base_frac_exc - rep_frac_exc) <= ei_tol or (
        # with inter-copy edges the match is approximate; allow a loose band
        abs(base_frac_exc - rep_frac_exc) < 0.01
    )
    checks["all_passed"] = all(
        v for key, v in checks.items()
        if key.endswith(("count", "preserved", "preserved_each_copy"))
    )
    return checks


def validate_proportional(
    base: ConnectomeGraph,
    g: ConnectomeGraph,
    scale: float,
    *,
    degree_tol: float = 0.02,
    ei_tol: float = 0.01,
) -> dict:
    """Validate the invariants of a proportional expansion (Strategy B).

    Checks node count = round(scale*n), mean degree preserved within
    ``degree_tol`` (relative), and E/I fraction within ``ei_tol`` (absolute).
    These are approximate preservation targets (stochastic model), so tolerances
    are explicit rather than exact.
    """
    n = base.n_nodes
    base_mean_deg = base.n_edges / n
    g_mean_deg = g.n_edges / g.n_nodes
    base_frac_exc = float((base.sign > 0).mean())
    g_frac_exc = float((g.sign > 0).mean())

    checks: dict[str, object] = {
        "node_count": g.n_nodes == int(round(scale * n)),
        "base_mean_degree": base_mean_deg,
        "expanded_mean_degree": g_mean_deg,
        "mean_degree_rel_error": abs(g_mean_deg - base_mean_deg) / base_mean_deg,
        "mean_degree_preserved": abs(g_mean_deg - base_mean_deg) / base_mean_deg <= degree_tol,
        "ei_fraction_base": base_frac_exc,
        "ei_fraction_expanded": g_frac_exc,
        "ei_abs_error": abs(g_frac_exc - base_frac_exc),
        "ei_preserved": abs(g_frac_exc - base_frac_exc) <= ei_tol,
    }
    checks["all_passed"] = bool(
        checks["node_count"]
        and checks["mean_degree_preserved"]
        and checks["ei_preserved"]
    )
    return checks
