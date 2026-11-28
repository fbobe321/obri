"""Fidelity metrics for the evaluation scorecard (PRD 11).

These quantify agreement between a *reconstructed / predicted* connectome or
simulation and a *reference* one. They are deliberately simple, well-defined,
and dependency-light so the numbers are auditable. None of them establishes
biological fidelity by itself — they are evidence at the Structure / Dynamics
levels of the PRD evidence ladder (3.1).
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from projectv.connectome.graph import Connectome


# -- structural metrics -----------------------------------------------------
def _edge_set(c: Connectome) -> set[tuple[int, int]]:
    return {(s.pre, s.post) for s in c.synapses}


@dataclass
class PrecisionRecall:
    precision: float
    recall: float
    f1: float
    true_positives: int
    false_positives: int
    false_negatives: int


def synapse_precision_recall(predicted: Connectome, reference: Connectome) -> PrecisionRecall:
    """Edge-level precision/recall of a predicted connectome vs. a reference.

    Used by V-015 (AI-assisted super-resolution): how many predicted synapses
    are real, and how many real synapses were recovered.
    """
    pred = _edge_set(predicted)
    ref = _edge_set(reference)
    tp = len(pred & ref)
    fp = len(pred - ref)
    fn = len(ref - pred)
    precision = tp / (tp + fp) if (tp + fp) else 0.0
    recall = tp / (tp + fn) if (tp + fn) else 0.0
    f1 = 2 * precision * recall / (precision + recall) if (precision + recall) else 0.0
    return PrecisionRecall(precision, recall, f1, tp, fp, fn)


def graph_edit_distance_approx(a: Connectome, b: Connectome) -> int:
    """Approximate graph-edit distance assuming a shared node id space.

    Counts edge insertions + deletions needed to turn ``a`` into ``b`` (edge
    substitutions are an insert+delete). Exact GED is NP-hard; with aligned
    node ids the edge-set symmetric difference is a tractable lower-bound-style
    proxy adequate for tracking reconstruction quality over time.
    """
    ea, eb = _edge_set(a), _edge_set(b)
    node_diff = len(set(a.neuron_ids()) ^ set(b.neuron_ids()))
    return len(ea ^ eb) + node_diff


def motif_counts(c: Connectome) -> dict[str, int]:
    """Count a few small directed motifs used to check wiring preservation.

    Returns reciprocal-edge count and a sampled estimate of feed-forward and
    reciprocal triangles. Exact triangle counting is O(N^3); we use the
    adjacency matrix for small graphs (the toy/subgraph regime of G0-G5).
    """
    ids = c.neuron_ids()
    index = {nid: i for i, nid in enumerate(ids)}
    n = len(ids)
    A = np.zeros((n, n), dtype=np.int64)
    for s in c.synapses:
        A[index[s.pre], index[s.post]] = 1
    reciprocal = int((A * A.T).sum() // 2)
    # feed-forward loops: i->j, j->k, i->k
    A2 = A @ A
    ffl = int((A2 * A).sum())
    # directed 3-cycles: trace(A^3)/3
    cycles = int(np.trace(A @ A @ A) // 3)
    return {"reciprocal_edges": reciprocal, "feed_forward_loops": ffl,
            "directed_3cycles": cycles}


def motif_preservation(predicted: Connectome, reference: Connectome) -> dict[str, float]:
    """Ratio of each motif count predicted/reference (1.0 == preserved)."""
    p = motif_counts(predicted)
    r = motif_counts(reference)
    out = {}
    for k in r:
        out[k] = (p[k] / r[k]) if r[k] else (1.0 if p[k] == 0 else float("inf"))
    return out


# -- dynamics metrics -------------------------------------------------------
def spike_rate_correlation(a: np.ndarray, b: np.ndarray) -> float:
    """Pearson correlation of per-neuron firing rates between two runs.

    ``a``, ``b`` are (steps, N) output arrays. A Dynamics-level agreement metric
    (PRD 3.1) — "simulated signals match recorded neural responses".
    """
    ra = a.mean(axis=0)
    rb = b.mean(axis=0)
    if ra.std() < 1e-12 or rb.std() < 1e-12:
        return 0.0
    return float(np.corrcoef(ra, rb)[0, 1])


def van_rossum_distance(a: np.ndarray, b: np.ndarray, tau: float = 10.0) -> float:
    """Van Rossum-style distance between two spike-train matrices (steps, N).

    Each train is convolved with an exponential kernel; the distance is the RMS
    difference of the filtered trains averaged over neurons. Lower is closer.
    """
    if a.shape != b.shape:
        raise ValueError("spike matrices must share shape")
    steps = a.shape[0]
    t = np.arange(steps)
    kernel = np.exp(-t / tau)
    fa = np.apply_along_axis(lambda x: np.convolve(x, kernel)[:steps], 0, a)
    fb = np.apply_along_axis(lambda x: np.convolve(x, kernel)[:steps], 0, b)
    return float(np.sqrt(((fa - fb) ** 2).mean()))
