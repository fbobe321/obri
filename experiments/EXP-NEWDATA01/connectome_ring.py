#!/usr/bin/env python3
"""EXP-NEWDATA01 - connectome-grounded ER->EPG ring-attractor subcircuit extraction.

Builds the fixed forward model from the FlyWire 783 connectome (external/shiu +
data/raw/flywire annotations). NO parameter is fit to the 000289 calcium.

Subcircuit (central-complex heading system):
  EPG   (47, ACh, excit)  - compass neurons imaged in the PB in 000289
  EPGt  (4,  ACh)         - EPG tile
  PEN   (42, ACh, excit)  - EB<->PB shift neurons (angular velocity integration)
  PEG   (20, ACh, excit)
  Delta7(42, Glu, inhib)  - ~8-glomerulus-periodic global inhibition (ring sharpening)
  ER    (278, GABA, inhib)- ring neurons: the VISUAL-CUE input pathway to the EB
  EL    (17, GABA)        - EB-LAL

The EPG recurrent coupling (via Delta7/PEN) defines a RING; we recover each EPG's
angular phase as a connectome embedding (leading complex eigvec of the symmetrized
recurrent coupling), with NO reference to calcium. This phase is the model's internal
compass coordinate. A scrambled-connectivity control (degree-preserved edge permutation)
destroys the ring and is the primary null.
"""
from __future__ import annotations
import os, json
import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
ANN = f"{ROOT}/data/raw/flywire/Supplemental_file1_neuron_annotations.tsv"
CONN = f"{ROOT}/external/shiu/Connectivity_783.parquet"

# excitatory (+1) / inhibitory (-1) by predicted NT for CX cell classes
NT_SIGN = {"acetylcholine": +1.0, "glutamate": -1.0, "gaba": -1.0,
           "serotonin": 0.0, "dopamine": 0.0, "octopamine": 0.0}

CX_TYPES = ["EPG", "EPGt", "PEN", "PEG", "Delta7", "ER", "EL"]


def load_subcircuit():
    df = pd.read_csv(ANN, sep="\t", low_memory=False)
    ct = df["cell_type"].astype(str)
    def match(t):
        if t == "ER":
            return df[ct.str.match(r"^ER", na=False)]
        if t == "PEN":
            return df[ct.str.match(r"^PEN", na=False)]
        return df[ct == t]
    members = {}
    for t in CX_TYPES:
        sub = match(t)
        members[t] = sub[["root_id", "cell_type", "side", "top_nt"]].copy()
    allsub = pd.concat(members.values(), ignore_index=True).drop_duplicates("root_id")
    allsub["sign"] = allsub["top_nt"].map(NT_SIGN).fillna(0.0)
    # group label (ER subtypes collapsed to ER)
    allsub["grp"] = allsub["cell_type"].apply(lambda c: "ER" if str(c).startswith("ER") else c)
    return allsub


def build_matrix(allsub, conn=None):
    """Signed weighted connectivity matrix W[post, pre] over the subcircuit neurons.

    W[i,j] = (#synapses pre j -> post i) * sign(pre j).  Rows=post, cols=pre.
    """
    ids = allsub["root_id"].to_numpy()
    idx = {r: i for i, r in enumerate(ids)}
    sign = allsub["sign"].to_numpy()
    n = len(ids)
    if conn is None:
        conn = pd.read_parquet(CONN)
    idset = set(ids.tolist())
    m = conn["Presynaptic_ID"].isin(idset) & conn["Postsynaptic_ID"].isin(idset)
    sub = conn[m]
    W = np.zeros((n, n))
    pre = sub["Presynaptic_ID"].map(idx).to_numpy()
    post = sub["Postsynaptic_ID"].map(idx).to_numpy()
    w = sub["Connectivity"].to_numpy().astype(float)
    for p, q, ww in zip(post, pre, w):
        W[p, q] += ww
    # apply presynaptic sign (Dale): column j scaled by sign of neuron j
    Wsigned = W * sign[None, :]
    return ids, idx, Wsigned, W, sign


def epg_ring_phase(allsub, W_unsigned):
    """Recover EPG angular phase from recurrent coupling (connectome-only).

    Effective EPG<->EPG coupling via the inhibitory Delta7 ring + direct:
    C = EPG-EPG direct + EPG->Delta7->EPG (sign-aware). The ring attractor's
    angular coordinate is the argument of the leading complex eigenvector of the
    symmetric part. This uses ONLY connectome edges.
    """
    grp = allsub["grp"].to_numpy()
    sign = allsub["sign"].to_numpy()
    epg_mask = np.isin(grp, ["EPG", "EPGt"])
    d7_mask = grp == "Delta7"
    pen_mask = grp == "PEN"
    epg_i = np.where(epg_mask)[0]
    # effective coupling through one inhibitory interneuron population (Delta7)
    # C_eff[a,b] = sum_k Wsigned[a,k]*Wsigned[k,b] over k in Delta7  (EPG a <- D7 k <- EPG b)
    def signed(W):
        return W * sign[None, :]
    Ws = signed(W_unsigned)
    inter = np.where(d7_mask | pen_mask)[0]
    C = Ws[np.ix_(epg_i, inter)] @ Ws[np.ix_(inter, epg_i)]
    C = C + Ws[np.ix_(epg_i, epg_i)]  # + direct EPG-EPG
    Csym = 0.5 * (C + C.T)
    # leading non-trivial eigenvectors -> 2D circular embedding
    vals, vecs = np.linalg.eigh(Csym)
    order = np.argsort(vals)[::-1]
    # the ring's two Fourier modes are the top-2 eigenvectors after removing the
    # uniform mode; take the pair giving the most uniform angular coverage
    cand = order[:6]
    best = None
    for a_i in range(len(cand)):
        for b_i in range(a_i + 1, len(cand)):
            u = vecs[:, cand[a_i]]; v = vecs[:, cand[b_i]]
            ang = np.arctan2(v, u)
            # uniformity of angular coverage: 1 - resultant length (want spread ~ ring)
            R = np.abs(np.mean(np.exp(1j * ang)))
            # also want roughly equal radius
            rad = np.hypot(u, v)
            score = (1 - R) * (rad.min() / (rad.max() + 1e-9))
            if best is None or score > best[0]:
                best = (score, cand[a_i], cand[b_i], ang)
    phase = best[3]
    return epg_i, phase, best[0]


def effective_epg_coupling(allsub, W_unsigned, sign, epg_i):
    """Connectome-derived effective EPG<->EPG coupling via all CX interneurons + direct.

    C[a,b] = (Ws[epg, inter] @ Ws[inter, epg])[a,b] + Ws[epg,epg][a,b], Ws = W*sign (Dale).
    Emerges as a Mexican-hat (local excitation via PEN/PEG, distal inhibition via Delta7).
    """
    grp = allsub["grp"].to_numpy()
    Ws = W_unsigned * sign[None, :]
    inter = np.where(np.isin(grp, ["PEN_a(PEN1)", "PEN_b(PEN2)", "Delta7", "PEG", "EL"]))[0]
    C = Ws[np.ix_(epg_i, inter)] @ Ws[np.ix_(inter, epg_i)] + Ws[np.ix_(epg_i, epg_i)]
    return C


if __name__ == "__main__":
    allsub = load_subcircuit()
    print("[subcircuit] group counts:", allsub["grp"].value_counts().to_dict())
    print("[subcircuit] total neurons:", len(allsub))
    ids, idx, Wsigned, W, sign = build_matrix(allsub)
    nz = (W > 0).sum()
    print(f"[matrix] {W.shape} nonzero edges={nz} total-synapses={W.sum():.0f}")
    # ER -> EPG connectivity (the visual input route)
    grp = allsub["grp"].to_numpy()
    er = np.where(grp == "ER")[0]; epg = np.where(np.isin(grp, ["EPG", "EPGt"]))[0]
    er_epg = W[np.ix_(epg, er)]
    print(f"[ER->EPG] nonzero {int((er_epg>0).sum())} edges, "
          f"{int((er_epg.sum(0)>0).sum())}/{len(er)} ER neurons target EPG, "
          f"{int((er_epg.sum(1)>0).sum())}/{len(epg)} EPG receive ER")
    epg_i, phase, score = epg_ring_phase(allsub, W)
    print(f"[ring] EPG ring embedding uniformity-score={score:.3f} (n_epg={len(epg_i)})")
    # is the phase ordering a clean ring? check nearest-neighbor coupling peaks on-diagonal
    oo = np.argsort(phase)
    print("[ring] EPG phases sorted (deg):",
          np.round(np.sort(phase) * 180 / np.pi).astype(int).tolist())
