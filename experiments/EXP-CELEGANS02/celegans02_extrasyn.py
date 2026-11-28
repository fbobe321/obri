"""EXP-CELEGANS02 — Bentley et al. 2016 EXTRASYNAPTIC ("wireless") connectome loader +
degree-preserving directed shuffle, name-indexed onto the Cook 2019 cell list used by
EXP-CELEGANS01.

HONESTY (hard, carried from the PRD):
  The Bentley 2016 monoamine (aminergic) + neuropeptide networks are EXPRESSION-PREDICTED,
  NOT measured connectivity and NOT measured weights. An edge A->B means cell A expresses a
  biosynthetic enzyme/transporter for a monoamine (or a neuropeptide ligand) AND cell B
  expresses a cognate receptor — a gene-expression COEXPRESSION prediction of a plausible
  "wireless" signalling channel. The adjacency is BINARY and DIRECTED. This is a LABELED
  structural prior, not recovered wiring, not single-synapse weights, not measured anatomy.

Source: OpenWorm ConnectomeToolbox (`cect`, MIT) data files `edgelist_MA.csv` (monoamine)
and `edgelist_NP.csv` (neuropeptide), which `cect` derives from Bentley, Branicky, Yemini,
Bialek, Leifer, Hobert, ... Schafer (2016) "The Multilayer Connectome of Caenorhabditis
elegans", PLoS Comput Biol 12(12):e1005283, DOI 10.1371/journal.pcbi.1005283.
"""
import os
import numpy as np

# cect ships the Bentley 2016 edge lists as package data (same toolbox as Cook 2019).
import cect
_CECT_DATA = os.path.join(os.path.dirname(cect.__file__), "data")
MA_CSV = os.path.join(_CECT_DATA, "edgelist_MA.csv")
NP_CSV = os.path.join(_CECT_DATA, "edgelist_NP.csv")

BENTLEY_DOI = "10.1371/journal.pcbi.1005283"
CECT_SOURCE = "https://github.com/openworm/ConnectomeToolbox (cect, MIT): cect/data/edgelist_MA.csv, edgelist_NP.csv"


def _read_edgelist(path):
    """Return (edges, node_set, pre_set, post_set). Each row = pre,post,ligand/amine,receptor.
    Binary directed presence (expression-predicted)."""
    edges, nodes, pre, post = [], set(), set(), set()
    with open(path) as f:
        for line in f:
            row = line.strip().split(",")
            if len(row) < 2:
                continue
            a, b = row[0].strip(), row[1].strip()
            if not a or not b:
                continue
            edges.append((a, b))
            nodes.add(a); nodes.add(b); pre.add(a); post.add(b)
    return edges, nodes, pre, post


def load_bentley(names):
    """Name-index the Bentley 2016 monoamine + neuropeptide layers onto `names` (the Cook
    2019 cell list). Returns (MA, NP, meta): binary directed adjacency matrices [pre, post]
    and a coverage/provenance dict. Edges whose pre OR post is absent from `names` are
    dropped (reported in meta) — no imputation."""
    idx = {n: i for i, n in enumerate(names)}
    n = len(names)
    ma_edges, ma_nodes, ma_pre, ma_post = _read_edgelist(MA_CSV)
    np_edges, np_nodes, np_pre, np_post = _read_edgelist(NP_CSV)

    MA = np.zeros((n, n)); NP = np.zeros((n, n))
    ma_in = ma_out = 0
    for a, b in ma_edges:
        if a in idx and b in idx:
            MA[idx[a], idx[b]] = 1.0; ma_in += 1
        else:
            ma_out += 1
    np_in = np_out = 0
    for a, b in np_edges:
        if a in idx and b in idx:
            NP[idx[a], idx[b]] = 1.0; np_in += 1
        else:
            np_out += 1

    meta = {
        "source": CECT_SOURCE,
        "bentley_2016_doi": BENTLEY_DOI,
        "nature_of_prior": "EXPRESSION-PREDICTED wireless extrasynaptic connectome (receptor+ligand gene coexpression); BINARY directed; NOT measured connectivity, NOT measured weights",
        "monoamine": {
            "raw_edges": len(ma_edges),
            "nodes": len(ma_nodes),
            "edges_name_indexed_to_cook": ma_in,
            "edges_dropped_off_cook": ma_out,
            "nodes_in_cook": len(ma_nodes & set(names)),
            "amines": ["dopamine", "octopamine", "serotonin", "tyramine"],
        },
        "neuropeptide": {
            "raw_edges": len(np_edges),
            "nodes": len(np_nodes),
            "edges_name_indexed_to_cook": np_in,
            "edges_dropped_off_cook": np_out,
            "nodes_in_cook": len(np_nodes & set(names)),
        },
        "name_convention": "C. elegans canonical neuron names (NeuroPAL/Cook convention) — SAME as Cook 2019 & DANDI 001075",
        "_ma_pre": ma_pre, "_ma_post": ma_post, "_np_pre": np_pre, "_np_post": np_post,
    }
    return MA, NP, meta


def coverage_for_identities(meta, identities):
    """How many of `identities` appear in the Bentley layers (any role, and as presynaptic
    SOURCE — the direction that gives a stim neuron a first-order extrasynaptic output)."""
    ids = set(identities)
    ma_any = ids & (meta["_ma_pre"] | meta["_ma_post"])
    np_any = ids & (meta["_np_pre"] | meta["_np_post"])
    any_layer = ids & (meta["_ma_pre"] | meta["_ma_post"] | meta["_np_pre"] | meta["_np_post"])
    src = ids & (meta["_ma_pre"] | meta["_np_pre"])
    return {
        "n": len(ids),
        "in_monoamine_any_role": len(ma_any),
        "in_neuropeptide_any_role": len(np_any),
        "in_either_layer_any_role": len(any_layer),
        "as_extrasynaptic_source": len(src),
        "missing_from_both_layers": sorted(ids - any_layer),
    }


def degree_preserving_shuffle_directed(A, rng):
    """Directed binary degree-preserving double-edge swap (configuration-model null). Mirrors
    the discipline of EXP-CELEGANS01's synaptic null: preserves each node's in/out degree,
    randomizes which specific pairs are connected. Tests whether the SPECIFIC extrasynaptic
    wiring (not just degree) carries causal info."""
    pre, post = np.nonzero(A)
    edges = list(zip(pre.tolist(), post.tolist()))
    m = len(edges)
    if m < 2:
        return A.copy()
    eset = set(edges)
    for _ in range(10 * m):
        a = int(rng.integers(m)); b = int(rng.integers(m))
        (u1, v1), (u2, v2) = edges[a], edges[b]
        if u1 == u2 or v1 == v2:
            continue
        if u1 == v2 or u2 == v1:        # forbid self-loops
            continue
        if (u1, v2) in eset or (u2, v1) in eset:
            continue
        eset.discard((u1, v1)); eset.discard((u2, v2))
        eset.add((u1, v2)); eset.add((u2, v1))
        edges[a] = (u1, v2); edges[b] = (u2, v1)
    out = np.zeros_like(A)
    for (u, v) in edges:
        out[u, v] = 1.0
    return out
