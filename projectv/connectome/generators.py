"""Synthetic connectome generators.

These provide the *control* graphs the PRD repeatedly demands as baselines
(sections 2.2, 8.3, 11): random graphs, degree-preserving shuffles, and simple
structured motifs to compare against biological connectomes at matched size.

All generators take an explicit ``seed`` so results are reproducible (FR-08).
"""

from __future__ import annotations

import numpy as np

from projectv.connectome.graph import Connectome, Neuron, Synapse


def _signed_population(c: Connectome, n: int, frac_inhibitory: float, rng) -> None:
    n_inh = int(round(n * frac_inhibitory))
    signs = np.array([-1] * n_inh + [1] * (n - n_inh))
    rng.shuffle(signs)
    for i in range(n):
        c.add_neuron(Neuron(id=i, sign=int(signs[i]),
                            cell_class="inhibitory" if signs[i] < 0 else "excitatory"))


def erdos_renyi(
    n: int,
    p: float,
    *,
    frac_inhibitory: float = 0.2,
    weight: float = 1.0,
    seed: int = 0,
    name: str = "erdos_renyi",
) -> Connectome:
    """Random directed graph: each ordered pair connects with probability p."""
    rng = np.random.default_rng(seed)
    c = Connectome(name=name, version=f"seed{seed}")
    _signed_population(c, n, frac_inhibitory, rng)
    mask = rng.random((n, n)) < p
    np.fill_diagonal(mask, False)
    pre, post = np.nonzero(mask.T)  # mask[post, pre] convention
    for a, b in zip(pre, post):
        c.add_synapse(Synapse(pre=int(a), post=int(b), weight=weight))
    c.metadata["generator"] = {"kind": "erdos_renyi", "n": n, "p": p, "seed": seed}
    return c


def ring_lattice(
    n: int,
    k: int = 4,
    *,
    weight: float = 1.0,
    seed: int = 0,
    name: str = "ring_lattice",
) -> Connectome:
    """Structured control: each neuron connects to its k nearest ring neighbours."""
    rng = np.random.default_rng(seed)
    c = Connectome(name=name, version=f"seed{seed}")
    _signed_population(c, n, 0.2, rng)
    half = k // 2
    for i in range(n):
        for d in range(1, half + 1):
            for j in ((i + d) % n, (i - d) % n):
                c.add_synapse(Synapse(pre=i, post=j, weight=weight))
    c.metadata["generator"] = {"kind": "ring_lattice", "n": n, "k": k, "seed": seed}
    return c


def degree_preserving_shuffle(source: Connectome, *, seed: int = 0) -> Connectome:
    """Rewire a connectome's edges while preserving each neuron's out/in degree.

    This is the canonical null model for "is the wiring doing anything the
    degree sequence alone does not?" (PRD 8.3). Neuron attributes are copied;
    only the edge endpoints are permuted.
    """
    rng = np.random.default_rng(seed)
    c = Connectome(name=f"{source.name}_shuffled", version=f"seed{seed}")
    for nrec in source.neurons:
        c.add_neuron(Neuron(id=nrec.id, cell_class=nrec.cell_class,
                            sign=nrec.sign, neurotransmitter=nrec.neurotransmitter))
    pres = np.array([s.pre for s in source.synapses])
    posts = np.array([s.post for s in source.synapses])
    weights = np.array([s.weight for s in source.synapses])
    # Permute post endpoints (preserves out-degree exactly, in-degree in distribution).
    perm = rng.permutation(len(posts))
    for pre, post, w in zip(pres, posts[perm], weights):
        c.add_synapse(Synapse(pre=int(pre), post=int(post), weight=float(w)))
    c.metadata["generator"] = {"kind": "degree_preserving_shuffle",
                               "source": source.name, "seed": seed}
    return c
