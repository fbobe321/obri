import numpy as np

from projectv.connectome import generators
from projectv.connectome.graph import Connectome, Synapse
from projectv.eval import (
    graph_edit_distance_approx,
    motif_counts,
    motif_preservation,
    spike_rate_correlation,
    synapse_precision_recall,
    van_rossum_distance,
)


def _two_graphs():
    ref = Connectome.from_arrays(4, [(0, 1), (1, 2), (2, 3)])
    pred = Connectome.from_arrays(4, [(0, 1), (1, 2), (2, 0)])  # one wrong edge
    return pred, ref


def test_precision_recall():
    pred, ref = _two_graphs()
    pr = synapse_precision_recall(pred, ref)
    assert pr.true_positives == 2
    assert pr.false_positives == 1   # (2,0)
    assert pr.false_negatives == 1   # (2,3)
    assert 0 < pr.f1 < 1


def test_perfect_match_precision_recall():
    ref = generators.erdos_renyi(n=20, p=0.2, seed=0)
    pr = synapse_precision_recall(ref, ref)
    assert pr.precision == 1.0 and pr.recall == 1.0 and pr.f1 == 1.0


def test_graph_edit_distance_symmetric_diff():
    pred, ref = _two_graphs()
    # edge sets differ by 2 (one extra, one missing)
    assert graph_edit_distance_approx(pred, ref) == 2


def test_motif_counts_reciprocal():
    c = Connectome.from_arrays(2, [(0, 1), (1, 0)])
    counts = motif_counts(c)
    assert counts["reciprocal_edges"] == 1


def test_motif_preservation_identity():
    ref = generators.ring_lattice(n=12, k=4, seed=0)
    ratios = motif_preservation(ref, ref)
    assert all(abs(v - 1.0) < 1e-9 for v in ratios.values())


def test_spike_rate_correlation_identical_is_one():
    rng = np.random.default_rng(0)
    a = (rng.random((100, 10)) < 0.1).astype(float)
    assert spike_rate_correlation(a, a) == 1.0


def test_van_rossum_zero_for_identical():
    rng = np.random.default_rng(1)
    a = (rng.random((50, 5)) < 0.1).astype(float)
    assert van_rossum_distance(a, a) == 0.0
    b = (rng.random((50, 5)) < 0.1).astype(float)
    assert van_rossum_distance(a, b) > 0.0
