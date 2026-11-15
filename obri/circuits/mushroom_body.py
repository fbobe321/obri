"""Mushroom-body (MB) associative-learning circuit, extracted from the real fly connectome.

The MB is the fly's associative-memory center. This module (a) IDENTIFIES the MB neurons in
the FlyWire/Shiu 630 connectome by cell class and extracts the MB sub-circuit connectivity,
and (b) provides a tractable vectorised RATE model with DOPAMINE-GATED KC->MBON plasticity
(associative depression + slow recovery/forgetting).

HONESTY / SCOPE (OBRI PRD v2.0 §3, §16):
  * The connectome STRUCTURE (which neurons are KC/MBON/DAN/PN and how they wire) is REAL /
    measured (FlyWire proofread connectome, Shiu 630 release).
  * The learning DYNAMICS (the dopamine-gated depression rule, timescales) are a
    biologically-MOTIVATED MODEL, not fit to any biological learning recording. There is no
    fly-learning electrophysiology reconstructed here. Evidence class = `synthetic_validation`
    with real connectome structure, NOT biological-learning validation. We do NOT claim to
    have reconstructed a real fly's memory.

Biology modelled (canonical MB associative learning; Hige 2015, Cohn 2015, Aso 2014):
    PN (odor) -> KC (sparse odor code) -> MBON (drives approach/avoid)
    DAN carries reward/punishment and GATES plasticity at KC->MBON synapses.
    Rule: coincident KC activity + DAN signal DEPRESSES that KC->MBON synapse
          (associative depression) -> changes the MBON readout for that odor.
          A slow recovery timescale gives retention + forgetting.

Units: dimensionless rate activity in [0,1]; plastic gain g in [0,1] (1 = naive, 0 = fully
depressed). Time in abstract "training trials" for acquisition and in recovery-time units for
retention (the forgetting timescale is a free model parameter, reported as such).
"""
from __future__ import annotations

import os
from dataclasses import dataclass, field

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
ANNOT_TSV = os.path.join(ROOT, "data", "raw", "flywire",
                         "Supplemental_file1_neuron_annotations.tsv")
SHIU = os.path.join(ROOT, "external", "shiu")
COMP_CSV = os.path.join(SHIU, "2023_03_23_completeness_630_final.csv")
CON_PARQUET = os.path.join(SHIU, "2023_03_23_connectivity_630_final.parquet")
CACHE = os.path.join(ROOT, "results", "fly", "mb_circuit_630.npz")  # gitignored

# FlyWire cell_class labels for the MB components (verified present in Shiu 630).
MB_CLASSES = {"PN": "ALPN", "KC": "Kenyon_Cell", "MBON": "MBON", "DAN": "DAN"}


@dataclass
class MBCircuit:
    """The MB sub-circuit: neuron id lists per population + sparse contact-count matrices.

    Matrices are dense float arrays of per-pair synaptic-contact counts (Shiu `Connectivity`),
    oriented presynaptic (rows) -> postsynaptic (cols)."""
    pn_ids: np.ndarray
    kc_ids: np.ndarray
    mbon_ids: np.ndarray
    dan_ids: np.ndarray
    W_PN_KC: np.ndarray     # (n_pn, n_kc)
    W_KC_MBON: np.ndarray   # (n_kc, n_mbon)  -- the plastic associative synapses
    W_DAN_MBON: np.ndarray  # (n_dan, n_mbon) -- defines compartmental dopamine at each MBON
    W_DAN_KC: np.ndarray    # (n_dan, n_kc)
    mbon_type: np.ndarray = field(default=None)   # optional cell_type strings
    meta: dict = field(default_factory=dict)

    @property
    def n_pn(self):  return len(self.pn_ids)
    @property
    def n_kc(self):  return len(self.kc_ids)
    @property
    def n_mbon(self):  return len(self.mbon_ids)
    @property
    def n_dan(self):  return len(self.dan_ids)

    def counts(self):
        return {"PN": self.n_pn, "KC": self.n_kc, "MBON": self.n_mbon, "DAN": self.n_dan,
                "edges_PN_KC": int((self.W_PN_KC > 0).sum()),
                "edges_KC_MBON": int((self.W_KC_MBON > 0).sum()),
                "edges_DAN_MBON": int((self.W_DAN_MBON > 0).sum()),
                "edges_DAN_KC": int((self.W_DAN_KC > 0).sum())}


def _mb_neuron_ids():
    """Return {pop: sorted int64 id array} for PN/KC/MBON/DAN restricted to the Shiu 630 set,
    plus a mbon cell_type map. Requires the FlyWire annotation TSV + Shiu completeness csv."""
    import pandas as pd
    comp = pd.read_csv(COMP_CSV)
    shiu_ids = set(comp[comp.columns[0]].astype("int64"))
    cols = ["root_id", "cell_class", "cell_type"]
    ann = pd.read_csv(ANNOT_TSV, sep="\t", usecols=cols, low_memory=False)
    ann["root_id"] = pd.to_numeric(ann["root_id"], errors="coerce")
    ann = ann.dropna(subset=["root_id"]).copy()
    ann["root_id"] = ann["root_id"].astype("int64")
    ann = ann[ann["root_id"].isin(shiu_ids)].drop_duplicates("root_id")
    out, types = {}, {}
    for pop, cls in MB_CLASSES.items():
        sub = ann[ann["cell_class"] == cls].sort_values("root_id")
        out[pop] = sub["root_id"].to_numpy(dtype="int64")
        if pop == "MBON":
            types["MBON"] = sub["cell_type"].astype(str).to_numpy()
    return out, types


def extract_circuit(use_cache=True, save_cache=True) -> MBCircuit:
    """Identify MB neurons in the connectome and extract the MB sub-circuit matrices.

    Caches to results/fly/ (gitignored). Needs the annotation TSV + Shiu parquet on disk."""
    if use_cache and os.path.exists(CACHE):
        z = np.load(CACHE, allow_pickle=True)
        return MBCircuit(
            pn_ids=z["pn_ids"], kc_ids=z["kc_ids"], mbon_ids=z["mbon_ids"], dan_ids=z["dan_ids"],
            W_PN_KC=z["W_PN_KC"], W_KC_MBON=z["W_KC_MBON"], W_DAN_MBON=z["W_DAN_MBON"],
            W_DAN_KC=z["W_DAN_KC"], mbon_type=z["mbon_type"], meta=z["meta"].item())

    import pandas as pd
    ids, types = _mb_neuron_ids()
    pn, kc, mbon, dan = ids["PN"], ids["KC"], ids["MBON"], ids["DAN"]
    idx = {"PN": {v: i for i, v in enumerate(pn)}, "KC": {v: i for i, v in enumerate(kc)},
           "MBON": {v: i for i, v in enumerate(mbon)}, "DAN": {v: i for i, v in enumerate(dan)}}
    allset = {"PN": set(pn), "KC": set(kc), "MBON": set(mbon), "DAN": set(dan)}
    con = pd.read_parquet(CON_PARQUET,
                          columns=["Presynaptic_ID", "Postsynaptic_ID", "Connectivity"])

    def mat(pre, post):
        m = (con["Presynaptic_ID"].isin(allset[pre]) &
             con["Postsynaptic_ID"].isin(allset[post]))
        sub = con[m]
        W = np.zeros((len(ids[pre]), len(ids[post])), dtype=np.float32)
        pi = sub["Presynaptic_ID"].map(idx[pre]).to_numpy()
        qi = sub["Postsynaptic_ID"].map(idx[post]).to_numpy()
        W[pi, qi] = sub["Connectivity"].to_numpy(dtype=np.float32)
        return W

    circ = MBCircuit(
        pn_ids=pn, kc_ids=kc, mbon_ids=mbon, dan_ids=dan,
        W_PN_KC=mat("PN", "KC"), W_KC_MBON=mat("KC", "MBON"),
        W_DAN_MBON=mat("DAN", "MBON"), W_DAN_KC=mat("DAN", "KC"),
        mbon_type=types.get("MBON"),
        meta={"release": "630", "source": "FlyWire/Shiu 2024", "classes": MB_CLASSES})
    if save_cache:
        os.makedirs(os.path.dirname(CACHE), exist_ok=True)
        np.savez_compressed(
            CACHE, pn_ids=pn, kc_ids=kc, mbon_ids=mbon, dan_ids=dan,
            W_PN_KC=circ.W_PN_KC, W_KC_MBON=circ.W_KC_MBON, W_DAN_MBON=circ.W_DAN_MBON,
            W_DAN_KC=circ.W_DAN_KC, mbon_type=np.array(circ.mbon_type, dtype=object),
            meta=np.array(circ.meta, dtype=object))
    return circ


# --------------------------------------------------------------------------------------------
# Rate model with dopamine-gated KC->MBON plasticity
# --------------------------------------------------------------------------------------------

@dataclass
class MBParams:
    kc_sparsity: float = 0.05     # fraction of KCs active per odor (k-winners-take-all)
    eta: float = 0.35             # associative-depression learning rate (per training trial)
    tau_recover: float = 60.0     # recovery/forgetting timescale (recovery-time units)
    kc_input_gain: float = 1.0
    seed: int = 0


class MBModel:
    """Vectorised MB rate model on the extracted connectome sub-circuit.

    State: `g` (n_kc x n_mbon) plastic gain on KC->MBON, init 1.0 (naive). Associative
    depression drives g down where KC activity and compartmental DAN coincide; `rest()`
    recovers g toward 1 (forgetting).
    """

    def __init__(self, circ: MBCircuit, params: MBParams = None):
        self.circ = circ
        self.p = params or MBParams()
        # Normalise connectivity to O(1) rate currents (contact counts span orders of mag).
        self.W_pn_kc = _col_normalise(circ.W_PN_KC)          # each KC integrates PN input ~O(1)
        self.W0 = _col_normalise(circ.W_KC_MBON)             # baseline KC->MBON (naive)
        self.dan_mbon = _col_normalise(circ.W_DAN_MBON)      # compartmental DAN weighting
        self.g = np.ones_like(self.W0)                        # plastic gain, 1 = naive
        self.rng = np.random.default_rng(self.p.seed)

    # ---- odor -> KC sparse code (uses real PN->KC wiring) ----
    def kc_code(self, pn_pattern: np.ndarray) -> np.ndarray:
        """Sparse KC activity for a PN activation pattern. k-winners-take-all models the
        APL-feedback sparseness that gives KCs their decorrelated odor code."""
        drive = self.p.kc_input_gain * (pn_pattern @ self.W_pn_kc)   # (n_kc,)
        k = max(1, int(self.p.kc_sparsity * self.circ.n_kc))
        thr = np.partition(drive, -k)[-k]
        r = np.where(drive >= thr, drive, 0.0)
        mx = r.max()
        return r / mx if mx > 0 else r

    # ---- MBON readout (no plasticity): the targeted learned-pathway probe ----
    def mbon_readout(self, kc: np.ndarray) -> np.ndarray:
        """MBON response vector for a KC code under the CURRENT learned weights (W0 * g)."""
        return kc @ (self.W0 * self.g)

    # ---- dopamine-gated associative depression (one CS+DAN pairing / training trial) ----
    def train_trial(self, kc: np.ndarray, dan_pattern: np.ndarray):
        """Pair a KC code with a DAN reinforcement pattern -> depress coincident KC->MBON.

        d_j = compartmental dopamine at MBON j (from real DAN->MBON wiring).
        Delta g_ij = -eta * r_KC_i * d_j * g_ij   (coincidence-gated, soft-bounded at 0)."""
        d = dan_pattern @ self.dan_mbon                      # (n_mbon,) compartmental DA
        if d.max() > 0:
            d = d / d.max()
        depress = self.p.eta * np.outer(kc, d) * self.g      # only where KC active & DA present
        self.g = np.clip(self.g - depress, 0.0, 1.0)

    # ---- retention / forgetting: recover g toward naive over rest time ----
    def rest(self, duration: float, dt: float = 1.0):
        """Passive recovery of depressed synapses toward baseline (forgetting the memory)."""
        n = max(1, int(duration / dt))
        for _ in range(n):
            self.g += dt * (1.0 - self.g) / self.p.tau_recover
        self.g = np.clip(self.g, 0.0, 1.0)

    def reset(self):
        self.g = np.ones_like(self.W0)

    # ---- convenience ----
    def dan_targeted_mbons(self, dan_pattern: np.ndarray, frac: float = 0.0):
        """Indices of MBONs that receive dopamine from the given DAN pattern (compartment
        the memory is written to); `frac` = min fraction of max DA to count as targeted."""
        d = dan_pattern @ self.dan_mbon
        return np.where(d > frac * d.max())[0] if d.max() > 0 else np.array([], dtype=int)


def _col_normalise(W):
    """Scale each postsynaptic column so its total input sums to 1 (0 columns left at 0)."""
    W = W.astype(np.float64)
    s = W.sum(axis=0, keepdims=True)
    s[s == 0] = 1.0
    return W / s


def make_odor(n_pn: int, n_active: int, seed: int) -> np.ndarray:
    """A binary PN activation pattern for one 'odor' (sparse subset of glomeruli active)."""
    rng = np.random.default_rng(seed)
    v = np.zeros(n_pn)
    v[rng.choice(n_pn, size=min(n_active, n_pn), replace=False)] = 1.0
    return v


def similar_odor(base: np.ndarray, swap_frac: float, seed: int) -> np.ndarray:
    """An odor similar to `base`: move a fraction of active PNs to new glomeruli (overlap in
    the KC code -> tests specificity / generalisation)."""
    rng = np.random.default_rng(seed)
    v = base.copy()
    active = np.where(v > 0)[0]
    inactive = np.where(v == 0)[0]
    n_swap = int(swap_frac * len(active))
    if n_swap > 0 and len(inactive) >= n_swap:
        drop = rng.choice(active, size=n_swap, replace=False)
        add = rng.choice(inactive, size=n_swap, replace=False)
        v[drop] = 0.0
        v[add] = 1.0
    return v
