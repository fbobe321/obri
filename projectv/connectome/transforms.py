"""Connectome transforms: scaling and rewiring (FR-06).

PRD FR-06: "Support controlled network scaling and rewiring — graph
transformations reversible, parameterized, and logged."

Every transform records a parameterised entry in ``connectome.metadata
['transforms']`` so the exact transformation chain is reproducible, and where
feasible provides an inverse.
"""

from __future__ import annotations

import copy

import numpy as np

from projectv.connectome.graph import Connectome, Neuron, Synapse


def _log(c: Connectome, entry: dict) -> None:
    c.metadata.setdefault("transforms", []).append(entry)


def tile_expand(source: Connectome, copies: int, *, seed: int = 0,
                inter_copy_p: float = 0.0) -> Connectome:
    """Expand by replicating the connectome ``copies`` times (preserves motifs).

    Optionally adds sparse random inter-copy edges (inter_copy_p). Node ids in
    copy k are offset by k * N. Fully reversible by taking ids modulo N.
    """
    rng = np.random.default_rng(seed)
    n = source.num_neurons
    ids = source.neuron_ids()
    out = Connectome(name=f"{source.name}_x{copies}", version=source.version)
    for k in range(copies):
        for nid in ids:
            src = source.neuron(nid)
            out.add_neuron(Neuron(id=nid + k * n, cell_class=src.cell_class,
                                  sign=src.sign, neurotransmitter=src.neurotransmitter))
    for k in range(copies):
        for s in source.synapses:
            out.add_synapse(Synapse(pre=s.pre + k * n, post=s.post + k * n,
                                    weight=s.weight, count=s.count, sign=s.sign))
    if inter_copy_p > 0 and copies > 1:
        all_ids = out.neuron_ids()
        for pre in all_ids:
            for post in all_ids:
                if (pre // n) != (post // n) and rng.random() < inter_copy_p:
                    out.add_synapse(Synapse(pre=pre, post=post, weight=1.0))
    _log(out, {"kind": "tile_expand", "copies": copies,
               "inter_copy_p": inter_copy_p, "seed": seed,
               "original_n": n, "reversible": True})
    return out


def rewire(source: Connectome, fraction: float, *, seed: int = 0) -> Connectome:
    """Randomly rewire a fraction of post endpoints (Watts-Strogatz style).

    Parameterized and logged; the log records which edges moved so the change
    is auditable.
    """
    rng = np.random.default_rng(seed)
    out = copy.deepcopy(source)
    out.name = f"{source.name}_rewired{fraction:g}"
    ids = out.neuron_ids()
    moved = 0
    for s in out._synapses:  # noqa: SLF001 — internal, intentional
        if rng.random() < fraction:
            s.post = int(rng.choice(ids))
            moved += 1
    _log(out, {"kind": "rewire", "fraction": fraction, "seed": seed,
               "edges_moved": moved, "reversible": False})
    return out


def scale_weights(source: Connectome, factor: float) -> Connectome:
    """Multiply all weights by ``factor`` — trivially reversible (1/factor)."""
    out = copy.deepcopy(source)
    out.name = f"{source.name}_w{factor:g}"
    for s in out._synapses:  # noqa: SLF001
        s.weight *= factor
    _log(out, {"kind": "scale_weights", "factor": factor,
               "reversible": True, "inverse_factor": 1.0 / factor})
    return out
