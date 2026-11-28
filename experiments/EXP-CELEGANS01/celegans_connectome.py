"""EXP-CELEGANS01 — Cook 2019 hermaphrodite connectome (name-indexed) loaded via the
`cect` ConnectomeToolbox reader, plus a calcium-propagation operator and a
degree-preserving randomized null.

HONESTY: Cook 2019 is a GENERIC cross-individual reference connectome (different animals
than DANDI 001075). Its use as the structural prior is an explicit, LABELED substitution,
tested against the degree-preserving randomized null. A fitted propagation model is NOT
recovered biological wiring and NOT single-synapse weights.
"""
import numpy as np

# Canonical GABAergic (inhibitory) neurons (cect celegans db dump; textbook 26).
# Presynaptic GABA -> inhibitory sign; all other chemical presynapses -> excitatory.
GABA = {"AVL", "DD1", "DD2", "DD3", "DD4", "DD5", "DD6", "DVB", "RIS",
        "RMED", "RMEL", "RMER", "RMEV", "VD1", "VD2", "VD3", "VD4", "VD5",
        "VD6", "VD7", "VD8", "VD9", "VD10", "VD11", "VD12", "VD13"}


def load_cook():
    """Return (names, chem, gap): name list, chemical (directed) and gap (symmetric)
    synapse-count matrices, indexed [pre, post]."""
    from cect.readers.Cook2019HermReader import get_instance
    reader = get_instance()
    cells, conns = reader.read_data()
    names = sorted(cells)
    idx = {n: i for i, n in enumerate(names)}
    n = len(names)
    chem = np.zeros((n, n))
    gap = np.zeros((n, n))
    for c in conns:
        if c.pre_cell not in idx or c.post_cell not in idx:
            continue
        i, j = idx[c.pre_cell], idx[c.post_cell]
        if c.synclass == "Generic_GJ":
            gap[i, j] += c.number
        else:
            chem[i, j] += c.number
    # symmetrize gap junctions (electrical, bidirectional)
    gap = np.maximum(gap, gap.T)
    return names, chem, gap


def signed_weight(names, chem, gap, w_gj):
    """Signed combined weight W[pre,post] = sign(pre)*chem + w_gj*gap."""
    sign = np.array([-1.0 if nm in GABA else 1.0 for nm in names])
    W = sign[:, None] * chem + w_gj * gap
    return W


def propagate(W, alpha):
    """Linear calcium-propagation operator. Response of r to stim of s = P[s, r].
    P = (I - alpha*A)^{-1} - I, A = W normalized by its spectral radius so the series
    converges. Carries sign from W (excitatory/inhibitory). alpha in (0,1)."""
    n = W.shape[0]
    sr = np.max(np.abs(np.linalg.eigvals(W)))
    if sr <= 0:
        sr = 1.0
    A = W / sr
    M = np.linalg.inv(np.eye(n) - alpha * A)
    P = M - np.eye(n)
    return P


def degree_preserving_shuffle(chem, gap, rng):
    """Directed-configuration-model shuffle preserving (binarized) in/out degree of the
    chemical graph and the degree of the gap graph; synapse counts are reassigned by
    permuting edge weights. Tests whether connectome-SPECIFIC wiring (not just degree)
    carries causal info."""
    def shuffle_directed(A):
        n = A.shape[0]
        # edge list with weights
        pre, post = np.nonzero(A)
        w = A[pre, post].copy()
        # degree-preserving double-edge swap on the directed edge set
        edges = list(zip(pre.tolist(), post.tolist()))
        m = len(edges)
        eset = set(edges)
        for _ in range(10 * m):
            a = rng.integers(m); b = rng.integers(m)
            (u1, v1), (u2, v2) = edges[a], edges[b]
            if u1 == u2 or v1 == v2:
                continue
            if u1 == v2 or u2 == v1:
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
        eset = set(edges)
        for _ in range(10 * max(m, 1)):
            a = rng.integers(m); b = rng.integers(m)
            (u1, v1), (u2, v2) = edges[a], edges[b]
            s = {u1, v1, u2, v2}
            if len(s) < 4:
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
