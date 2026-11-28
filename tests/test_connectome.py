import numpy as np
import pytest

from projectv.connectome import generators, transforms
from projectv.connectome.graph import Connectome, Neuron, Synapse


def test_build_and_statistics():
    c = Connectome("t", "1")
    for i in range(3):
        c.add_neuron(Neuron(id=i, sign=1 if i < 2 else -1))
    c.add_synapse(Synapse(pre=0, post=1, weight=2.0))
    c.add_synapse(Synapse(pre=2, post=1, weight=1.0))  # inhibitory via neuron sign
    assert c.num_neurons == 3
    assert c.num_synapses == 2
    stats = c.edge_statistics()
    assert stats["num_synapses"] == 2
    assert stats["frac_inhibitory"] == pytest.approx(0.5)


def test_add_synapse_requires_existing_neurons():
    c = Connectome()
    c.add_neuron(Neuron(id=0))
    with pytest.raises(KeyError):
        c.add_synapse(Synapse(pre=0, post=99))


def test_content_hash_order_independent():
    c1 = Connectome()
    c2 = Connectome()
    for i in range(4):
        c1.add_neuron(Neuron(id=i))
        c2.add_neuron(Neuron(id=i))
    edges = [(0, 1), (1, 2), (2, 3)]
    for e in edges:
        c1.add_synapse(Synapse(pre=e[0], post=e[1]))
    for e in reversed(edges):
        c2.add_synapse(Synapse(pre=e[0], post=e[1]))
    assert c1.content_hash() == c2.content_hash()


def test_weight_matrix_sign_from_neuron():
    c = Connectome.from_arrays(2, [(0, 1)], weights=[3.0])
    c.neuron(0).sign = -1  # presynaptic inhibitory
    W = c.weight_matrix()
    assert W[1, 0] == -3.0  # W[post, pre]


def test_sparse_matches_dense():
    c = generators.erdos_renyi(n=40, p=0.1, seed=3)
    dense = c.weight_matrix(dtype=np.float32)
    sparse = c.sparse_weight_matrix().toarray()
    assert np.allclose(dense, sparse)


def test_erdos_renyi_reproducible():
    a = generators.erdos_renyi(n=50, p=0.1, seed=11)
    b = generators.erdos_renyi(n=50, p=0.1, seed=11)
    assert a.content_hash() == b.content_hash()


def test_degree_preserving_shuffle_keeps_out_degree():
    src = generators.erdos_renyi(n=30, p=0.2, seed=5)
    shuf = generators.degree_preserving_shuffle(src, seed=1)
    assert shuf.num_synapses == src.num_synapses

    def out_degrees(c):
        d = {}
        for s in c.synapses:
            d[s.pre] = d.get(s.pre, 0) + 1
        return d

    assert out_degrees(src) == out_degrees(shuf)


def test_tile_expand_preserves_motifs_and_is_reversible():
    src = generators.ring_lattice(n=10, k=4, seed=0)
    expanded = transforms.tile_expand(src, copies=3)
    assert expanded.num_neurons == 30
    assert expanded.num_synapses == 3 * src.num_synapses
    # ids reversible by mod N
    assert all((nid % 10) in src for nid in expanded.neuron_ids())
    assert expanded.metadata["transforms"][-1]["reversible"] is True


def test_scale_weights_reversible():
    src = generators.erdos_renyi(n=20, p=0.1, seed=2)
    scaled = transforms.scale_weights(src, 2.0)
    back = transforms.scale_weights(scaled, 0.5)
    assert np.allclose(
        sorted(s.weight for s in back.synapses),
        sorted(s.weight for s in src.synapses),
    )
