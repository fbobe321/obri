"""Tests for the connectome graph-expansion infrastructure (EXP-NSE01).

These use a small synthetic base graph so they run fast and need no parquet.
They check determinism, invariant preservation, sparse/CSR compilation, memory
estimation + budget enforcement, and checkpoint round-trips.
"""

import numpy as np
import pytest

from obri.scaling import graph_expand as gx
from obri.scaling.graph_expand import (
    ConnectomeGraph,
    MemoryBudgetExceeded,
    estimate_memory,
    proportional,
    replicate,
    validate_proportional,
    validate_replication,
)


def _toy_base(seed: int = 0, n: int = 200, m: int = 2000) -> ConnectomeGraph:
    """A small random directed signed graph standing in for the real connectome."""
    rng = np.random.default_rng(seed)
    pre = rng.integers(0, n, size=m)
    post = rng.integers(0, n, size=m)
    keep = pre != post
    pre, post = pre[keep], post[keep]
    contacts = rng.integers(1, 10, size=len(pre))
    # ~60% excitatory, like the 630 release.
    sign = np.where(rng.random(len(pre)) < 0.6, 1, -1)
    return ConnectomeGraph(n, pre, post, contacts, sign,
                           provenance={"strategy": "toy", "release": "toy"})


# -- structure & summary ----------------------------------------------------
def test_topology_summary_counts():
    base = _toy_base()
    s = base.topology_summary()
    assert s["n_nodes"] == 200
    assert s["n_edges"] == base.n_edges
    assert s["self_loops"] == 0
    assert abs(s["frac_excitatory"] + s["frac_inhibitory"] - 1.0) < 1e-9
    assert s["mean_degree"] == pytest.approx(base.n_edges / 200)


def test_to_csr_signed_matches_edges():
    base = _toy_base()
    W = base.to_csr(signed=True)
    assert W.shape == (200, 200)
    # Sum of signed weights equals sum(sign*contacts) over edges (unique pairs here
    # may collide; csr sums them, so compare against the same aggregation).
    expected = float((base.sign.astype(np.float32) * base.contacts).sum())
    assert W.sum() == pytest.approx(expected, rel=1e-5)


# -- determinism ------------------------------------------------------------
def test_replicate_deterministic():
    base = _toy_base()
    a = replicate(base, 3, seed=42, inter_copy_frac=0.01)
    b = replicate(base, 3, seed=42, inter_copy_frac=0.01)
    assert a.content_hash() == b.content_hash()


def test_proportional_deterministic():
    base = _toy_base()
    a = proportional(base, 2.0, seed=7)
    b = proportional(base, 2.0, seed=7)
    assert a.content_hash() == b.content_hash()


def test_proportional_different_seed_differs():
    base = _toy_base()
    a = proportional(base, 2.0, seed=1)
    b = proportional(base, 2.0, seed=2)
    assert a.content_hash() != b.content_hash()


# -- Strategy A invariants --------------------------------------------------
def test_replicate_no_inter_preserves_everything():
    base = _toy_base()
    rep = replicate(base, 4, seed=0, inter_copy_frac=0.0)
    assert rep.n_nodes == 4 * base.n_nodes
    assert rep.n_edges == 4 * base.n_edges
    v = validate_replication(base, rep, 4)
    assert v["node_count"]
    assert v["intra_edge_count"]
    assert v["degree_preserved_each_copy"]
    assert v["ei_preserved"]
    assert v["all_passed"]
    # E/I fraction EXACTLY preserved when no inter-copy edges.
    assert v["ei_fraction_rep"] == pytest.approx(v["ei_fraction_base"], abs=1e-12)


def test_replicate_linear_edge_growth_measured():
    base = _toy_base()
    rep = replicate(base, 5, seed=0, inter_copy_frac=0.01)
    inter = int(round(0.01 * base.n_edges)) * 5
    assert rep.n_edges == 5 * base.n_edges + inter
    # degree still preserved per copy despite inter-copy edges (intra untouched)
    v = validate_replication(base, rep, 5)
    assert v["degree_preserved_each_copy"]


# -- Strategy B invariants --------------------------------------------------
@pytest.mark.parametrize("scale", [2.0, 5.0])
def test_proportional_preserves_mean_degree_and_ei(scale):
    base = _toy_base(n=500, m=8000)
    g = proportional(base, scale, seed=3)
    v = validate_proportional(base, g, scale)
    assert v["node_count"]
    assert v["mean_degree_preserved"], v["mean_degree_rel_error"]
    assert v["ei_preserved"], v["ei_abs_error"]
    assert v["all_passed"]


def test_proportional_no_self_loops_and_unique():
    base = _toy_base()
    g = proportional(base, 3.0, seed=11, dedup=True, remove_self_loops=True)
    assert int((g.pre == g.post).sum()) == 0
    key = g.pre.astype(np.int64) * g.n_nodes + g.post
    assert len(np.unique(key)) == g.n_edges


# -- memory estimation & budget --------------------------------------------
def test_estimate_memory_scales_with_edges():
    e1 = estimate_memory(1000, 10_000)
    e2 = estimate_memory(1000, 20_000)
    assert e2["edge_list_bytes"] == 2 * e1["edge_list_bytes"]
    assert e1["edge_list_bytes"] == 10_000 * gx.BYTES_PER_EDGE


def test_budget_exceeded_reports_not_allocates():
    base = _toy_base()
    # A tiny budget forces a refusal before allocation.
    with pytest.raises(MemoryBudgetExceeded) as ei:
        replicate(base, 10, seed=0, inter_copy_frac=0.0, max_bytes=1)
    assert "exceeds budget" in str(ei.value)
    with pytest.raises(MemoryBudgetExceeded):
        proportional(base, 100.0, seed=0, max_bytes=1)


# -- checkpoint -------------------------------------------------------------
def test_checkpoint_roundtrip(tmp_path):
    base = _toy_base()
    g = proportional(base, 2.0, seed=5)
    p = g.save(tmp_path / "ckpt.npz")
    loaded = ConnectomeGraph.load(p)
    assert loaded.n_nodes == g.n_nodes
    assert loaded.content_hash() == g.content_hash()
    assert loaded.provenance["strategy"] == "proportional"


def test_content_hash_order_independent():
    base = _toy_base()
    perm = np.random.default_rng(0).permutation(base.n_edges)
    shuffled = ConnectomeGraph(
        base.n_nodes, base.pre[perm], base.post[perm],
        base.contacts[perm], base.sign[perm],
    )
    assert shuffled.content_hash() == base.content_hash()
