"""Connectome data model.

A :class:`Connectome` is a directed, weighted multigraph of neurons and
synapses with provenance. It is backend-agnostic: the simulation runtime
compiles it into (sparse) matrices, but the graph itself is plain Python +
numpy so it stays inspectable.

Design goals (PRD 5.1, FR-01, FR-06):
  * Deterministic, reproducible: same construction -> identical content hash.
  * Replaceable: neuron models, simulators, bodies all consume the same graph.
  * Provenance-carrying: each synapse records sign/probability/confidence and a
    version string so that measured vs. inferred wiring can be tracked.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field, asdict
from typing import Iterable, Iterator

import numpy as np


@dataclass(slots=True)
class Neuron:
    """A single modelled neuron / node in the connectome."""

    id: int
    cell_class: str = "unknown"
    position: tuple[float, float, float] = (0.0, 0.0, 0.0)
    neurotransmitter: str = "unknown"
    # Sign of this neuron's outgoing effect: +1 excitatory, -1 inhibitory, 0 unknown.
    # Dale's principle is assumed by default but may be overridden per-synapse.
    sign: int = 0
    confidence: float = 1.0
    attributes: dict = field(default_factory=dict)


@dataclass(slots=True)
class Synapse:
    """A directed connection pre -> post."""

    pre: int
    post: int
    weight: float = 1.0        # effective signed weight used by the runtime
    count: int = 1             # number of anatomical synaptic contacts
    sign: int = 0              # +1/-1/0; 0 => inherit from presynaptic neuron
    nt_probability: float = 1.0
    confidence: float = 1.0


class Connectome:
    """Directed weighted graph of neurons and synapses.

    Neurons are keyed by integer id; synapses are stored as a flat list and
    also indexed by presynaptic neuron for fast simulation compilation.
    """

    def __init__(self, name: str = "unnamed", version: str = "0"):
        self.name = name
        self.version = version
        self._neurons: dict[int, Neuron] = {}
        self._synapses: list[Synapse] = []
        self.metadata: dict = {}

    # -- construction -------------------------------------------------------
    def add_neuron(self, neuron: Neuron) -> Neuron:
        if neuron.id in self._neurons:
            raise ValueError(f"duplicate neuron id {neuron.id}")
        self._neurons[neuron.id] = neuron
        return neuron

    def add_synapse(self, synapse: Synapse) -> Synapse:
        if synapse.pre not in self._neurons:
            raise KeyError(f"presynaptic neuron {synapse.pre} not in connectome")
        if synapse.post not in self._neurons:
            raise KeyError(f"postsynaptic neuron {synapse.post} not in connectome")
        self._synapses.append(synapse)
        return synapse

    # -- accessors ----------------------------------------------------------
    @property
    def neurons(self) -> list[Neuron]:
        return list(self._neurons.values())

    @property
    def synapses(self) -> list[Synapse]:
        return list(self._synapses)

    @property
    def num_neurons(self) -> int:
        return len(self._neurons)

    @property
    def num_synapses(self) -> int:
        return len(self._synapses)

    def neuron(self, nid: int) -> Neuron:
        return self._neurons[nid]

    def neuron_ids(self) -> list[int]:
        """Sorted neuron ids — canonical row/column order for matrices."""
        return sorted(self._neurons)

    def __iter__(self) -> Iterator[Neuron]:
        return iter(self._neurons.values())

    def __contains__(self, nid: object) -> bool:
        return nid in self._neurons

    # -- statistics ---------------------------------------------------------
    def edge_statistics(self) -> dict:
        """Deterministic summary used in provenance manifests and FR-01 checks."""
        if not self._synapses:
            return {
                "num_neurons": self.num_neurons,
                "num_synapses": 0,
                "mean_out_degree": 0.0,
                "mean_weight": 0.0,
                "frac_inhibitory": 0.0,
            }
        weights = np.array([s.weight for s in self._synapses], dtype=np.float64)
        signs = np.array([self._effective_sign(s) for s in self._synapses])
        out_deg: dict[int, int] = {}
        for s in self._synapses:
            out_deg[s.pre] = out_deg.get(s.pre, 0) + 1
        return {
            "num_neurons": self.num_neurons,
            "num_synapses": self.num_synapses,
            "mean_out_degree": self.num_synapses / self.num_neurons,
            "max_out_degree": max(out_deg.values()),
            "mean_weight": float(weights.mean()),
            "frac_inhibitory": float((signs < 0).mean()),
            "frac_excitatory": float((signs > 0).mean()),
        }

    def _effective_sign(self, s: Synapse) -> int:
        if s.sign != 0:
            return s.sign
        pre_sign = self._neurons[s.pre].sign
        return pre_sign if pre_sign != 0 else 1

    # -- compilation to matrices -------------------------------------------
    def weight_matrix(self, dtype=np.float32) -> np.ndarray:
        """Dense signed weight matrix W where W[post, pre] drives post from pre.

        Multi-edges between the same pair are summed. Suitable for small / toy
        connectomes; the sparse variant is preferred for large graphs.
        """
        ids = self.neuron_ids()
        index = {nid: i for i, nid in enumerate(ids)}
        n = len(ids)
        W = np.zeros((n, n), dtype=dtype)
        for s in self._synapses:
            W[index[s.post], index[s.pre]] += self._effective_sign(s) * s.weight
        return W

    def sparse_weight_matrix(self):
        """CSR sparse signed weight matrix W[post, pre] (requires scipy)."""
        from scipy import sparse  # local import keeps scipy optional

        ids = self.neuron_ids()
        index = {nid: i for i, nid in enumerate(ids)}
        n = len(ids)
        rows, cols, data = [], [], []
        for s in self._synapses:
            rows.append(index[s.post])
            cols.append(index[s.pre])
            data.append(self._effective_sign(s) * s.weight)
        return sparse.csr_matrix(
            (np.asarray(data, dtype=np.float32), (rows, cols)), shape=(n, n)
        )

    # -- identity / reproducibility ----------------------------------------
    def content_hash(self) -> str:
        """Order-independent SHA-256 of the graph content (FR-01 determinism).

        Two connectomes built from the same neurons+synapses in any order hash
        identically, so replication can be asserted by hash equality.
        """
        h = hashlib.sha256()
        for nid in self.neuron_ids():
            nrec = self._neurons[nid]
            h.update(
                json.dumps(
                    [nid, nrec.cell_class, nrec.sign, nrec.neurotransmitter],
                    sort_keys=True,
                ).encode()
            )
        syn_keys = sorted(
            (s.pre, s.post, round(s.weight, 6), s.count, self._effective_sign(s))
            for s in self._synapses
        )
        for key in syn_keys:
            h.update(json.dumps(key).encode())
        return h.hexdigest()

    def provenance(self) -> dict:
        return {
            "name": self.name,
            "version": self.version,
            "content_hash": self.content_hash(),
            "statistics": self.edge_statistics(),
            "metadata": self.metadata,
        }

    def __repr__(self) -> str:
        return (
            f"Connectome(name={self.name!r}, version={self.version!r}, "
            f"neurons={self.num_neurons}, synapses={self.num_synapses})"
        )

    # -- bulk construction helper ------------------------------------------
    @classmethod
    def from_arrays(
        cls,
        n_neurons: int,
        edges: Iterable[tuple[int, int]],
        weights: Iterable[float] | None = None,
        signs: Iterable[int] | None = None,
        name: str = "from_arrays",
        version: str = "0",
    ) -> "Connectome":
        """Build from an edge list; neuron ids are 0..n_neurons-1."""
        c = cls(name=name, version=version)
        for i in range(n_neurons):
            c.add_neuron(Neuron(id=i))
        edges = list(edges)
        wlist = list(weights) if weights is not None else [1.0] * len(edges)
        slist = list(signs) if signs is not None else [0] * len(edges)
        for (pre, post), w, sg in zip(edges, wlist, slist):
            c.add_synapse(Synapse(pre=pre, post=post, weight=float(w), sign=int(sg)))
        return c
