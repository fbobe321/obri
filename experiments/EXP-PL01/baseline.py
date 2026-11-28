"""EXP-PL01 -- FIXED-WEIGHT mushroom-body compartment baseline (OBRI PRD v2.1, M1).

This module exposes a biologically-grounded MB compartment as a reusable, FIXED-WEIGHT
spiking circuit. It is the honest baseline on which the plasticity experiments PL02-PL06
build: NO synaptic plasticity lives here (that is EXP-PL02's shared plastic-synapse module).

WHAT IS REAL vs MODELLED (PRD v2.1 honesty; §13 safeguards)
  * REAL / measured STRUCTURE: the neuron identities (FlyWire root_ids), cell types, the
    KC->MBON / PN->KC / DAN->MBON connectivity and per-pair EM contact counts come from the
    FlyWire proofread connectome, Shiu 630 release, via
    projectv.circuits.mushroom_body.extract_circuit (used READ-ONLY, never edited here).
  * MODELLED DYNAMICS: the point-neuron membrane dynamics are a model. We reuse the project's
    Brian2-faithful VOLTAGE-based LIF formulation (EXP-FLY04b/torch_lif.py) and its AdEx
    adaptation extension (EXP-FLY21/torch_adex.py) READ-ONLY -- the exact same constants and
    update equations are re-implemented here in an explicitly-stepped, checkpointable circuit
    (the same re-implementation pattern FLY21 itself used on FLY04b). A reuse-fidelity check in
    run_pl01.py confirms this stepping circuit reproduces torch_adex.simulate bit-for-bit on a
    deterministic drive.
  * APL sparse-coding inhibition is a MODELLED global-feedback term (k_apl), the same one in
    torch_adex: the extracted MB subcircuit does not include the APL neuron explicitly, so
    APL's biological role (enforcing sparse KC coding; Lin 2014, Amin 2020) is represented as a
    subtractive global inhibition on KC synaptic drive. Its gain is a FREE modelling parameter,
    calibrated to the biological sparse-coding regime -- NOT fit to any plasticity measurement.

MODELLING-ASSUMPTION CAVEAT (§13 -- stated, not assumed away):
    We do NOT assume EM synaptic-contact counts equal functional synaptic strengths. Contact
    count is an anatomical proxy for connection strength only; true efficacy depends on
    receptor density, release probability, electrotonic distance, and neurotransmitter, none of
    which the connectome measures. Here contact counts set relative synaptic weights up to a
    single global scale (pn_kc_scale, kc_mbon_scale); this is a modelling assumption with the
    caveat that the quantitative mapping contacts->millivolts is unvalidated for this circuit.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field

import numpy as np
import torch

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

# --- reuse the REAL connectome extraction (read-only) ---
from projectv.circuits.mushroom_body import (  # noqa: E402
    extract_circuit, COMP_CSV, ANNOT_TSV,
)
# --- reuse the Brian2-faithful LIF/AdEx constants (read-only) ---
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-FLY21"))
import torch_adex as ta  # noqa: E402  (V_0, V_TH, T_MBR, ... and AdEx adaptation params)


# ============================================================================================
# Compartment specifications (anatomically-grounded, by FlyWire cell_type)
# ============================================================================================
# A compartment is a KC->MBON->DAN functional unit of the MB lobe. We select it by MBON
# cell_type; the KC fan-in and the compartment's dopaminergic innervation (DAN fan-in) are then
# read directly from the real connectivity. gamma1pedc is the single best-characterised MB
# compartment (Hige 2015 whole-cell MBON-gamma1pedc recordings; Aso 2014; Perisse 2016).
COMPARTMENTS = {
    "gamma1pedc": {
        "mbon_cell_types": ["MBON11"],          # MBON-gamma1pedc>a/b (aka MVP2), GABAergic
        "canonical_dan": "PPL101",              # PPL1-gamma1pedc (MB-MP1), the aversive DAN
        "hemibrain_name": "MBON-gamma1pedc>alpha/beta",
        "lobe": "gamma lobe, pedunculus-proximal (gamma1) compartment",
        "literature": "Hige 2015 (Neuron); Aso 2014 (eLife); Perisse 2016 (Neuron)",
    },
}


@dataclass
class CompartmentCircuit:
    """A connected PN->KC->MBON(+DAN) subcircuit for one MB compartment, with provenance.

    Matrices are per-pair EM contact counts (Shiu `Connectivity`), presyn (rows) -> postsyn
    (cols). DAN->MBON is carried for PL02+ (defines compartmental dopamine); it is NOT used in
    the fixed-weight PL01 response path."""
    name: str
    pn_ids: np.ndarray
    kc_ids: np.ndarray
    mbon_ids: np.ndarray
    dan_ids: np.ndarray
    W_PN_KC: np.ndarray       # (n_pn, n_kc)
    W_KC_MBON: np.ndarray     # (n_kc, n_mbon)  -- fixed in PL01
    W_DAN_MBON: np.ndarray    # (n_dan, n_mbon) -- for PL02+ (compartmental dopamine)
    provenance: dict = field(default_factory=dict)

    @property
    def n_pn(self): return len(self.pn_ids)
    @property
    def n_kc(self): return len(self.kc_ids)
    @property
    def n_mbon(self): return len(self.mbon_ids)
    @property
    def n_dan(self): return len(self.dan_ids)


def _annotations():
    """Read FlyWire annotations restricted to the Shiu 630 set (READ-ONLY provenance lookup)."""
    import pandas as pd
    comp = pd.read_csv(COMP_CSV)
    shiu = set(comp[comp.columns[0]].astype("int64"))
    cols = ["root_id", "cell_class", "cell_sub_class", "cell_type", "hemibrain_type",
            "top_nt", "top_nt_conf", "side", "status"]
    ann = pd.read_csv(ANNOT_TSV, sep="\t", usecols=cols, low_memory=False)
    ann["root_id"] = pd.to_numeric(ann["root_id"], errors="coerce")
    ann = ann.dropna(subset=["root_id"]).copy()
    ann["root_id"] = ann["root_id"].astype("int64")
    return ann[ann["root_id"].isin(shiu)].drop_duplicates("root_id").set_index("root_id")


def build_compartment(name: str = "gamma1pedc", dan_contact_floor: int = 20) -> CompartmentCircuit:
    """Extract one anatomically-grounded MB compartment subcircuit + full provenance.

    MBONs are selected by cell_type (the compartment readout). KCs = all KCs presynaptic to
    those MBONs. PNs = all PNs presynaptic to those KCs. DANs = those innervating these MBONs
    above `dan_contact_floor` contacts (the compartment's dopaminergic teachers; for PL02+).
    """
    if name not in COMPARTMENTS:
        raise ValueError(f"unknown compartment {name!r}; have {list(COMPARTMENTS)}")
    spec = COMPARTMENTS[name]
    circ = extract_circuit()                           # REAL connectome (read-only, cached)
    mtype = np.array([str(x) for x in circ.mbon_type])
    mbon_sel = np.where(np.isin(mtype, spec["mbon_cell_types"]))[0]
    if len(mbon_sel) == 0:
        raise RuntimeError(f"no MBONs of type {spec['mbon_cell_types']} found")
    kc_sel = np.where((circ.W_KC_MBON[:, mbon_sel] > 0).any(axis=1))[0]
    pn_sel = np.where((circ.W_PN_KC[:, kc_sel] > 0).any(axis=1))[0]
    dsum = circ.W_DAN_MBON[:, mbon_sel].sum(axis=1)
    dan_sel = np.where(dsum >= dan_contact_floor)[0]

    ann = _annotations()

    def rows(ids):
        sub = ann.reindex(ids)
        return [{"root_id": int(r), "cell_type": str(sub.loc[r, "cell_type"]),
                 "cell_sub_class": str(sub.loc[r, "cell_sub_class"]),
                 "hemibrain_type": str(sub.loc[r, "hemibrain_type"]),
                 "side": str(sub.loc[r, "side"]), "top_nt": str(sub.loc[r, "top_nt"]),
                 "top_nt_conf": (None if np.isnan(sub.loc[r, "top_nt_conf"])
                                 else round(float(sub.loc[r, "top_nt_conf"]), 3)),
                 "status": str(sub.loc[r, "status"])} for r in ids]

    def composition(ids, key):
        import collections
        return dict(collections.Counter(ann.reindex(ids)[key].astype(str)).most_common())

    W_KM = circ.W_KC_MBON[np.ix_(kc_sel, mbon_sel)]
    dan_rows = sorted(rows(circ.dan_ids[dan_sel]),
                      key=lambda r: -int(dsum[np.where(circ.dan_ids == r["root_id"])[0][0]]))
    for r in dan_rows:
        di = np.where(circ.dan_ids == r["root_id"])[0][0]
        r["contacts_onto_compartment_mbons"] = int(dsum[di])

    provenance = {
        "compartment": name,
        "hemibrain_name": spec["hemibrain_name"],
        "lobe": spec["lobe"],
        "literature": spec["literature"],
        "graph_version": "FlyWire proofread connectome, Shiu 2024 '630' release "
                         "(2023_03_23 connectivity+completeness 630 final)",
        "source_files": {"annotations": os.path.relpath(ANNOT_TSV, ROOT),
                         "completeness": os.path.relpath(COMP_CSV, ROOT)},
        "mbon_readout": rows(circ.mbon_ids[mbon_sel]),
        "dan_inputs": dan_rows,
        "kc_fanin_cell_types": composition(circ.kc_ids[kc_sel], "cell_type"),
        "pn_fanin_cell_sub_class": composition(circ.pn_ids[pn_sel], "cell_sub_class"),
        "counts": {"PN": int(len(pn_sel)), "KC": int(len(kc_sel)),
                   "MBON": int(len(mbon_sel)), "DAN": int(len(dan_sel)),
                   "edges_PN_KC": int((circ.W_PN_KC[np.ix_(pn_sel, kc_sel)] > 0).sum()),
                   "edges_KC_MBON": int((W_KM > 0).sum()),
                   "edges_DAN_MBON": int((circ.W_DAN_MBON[np.ix_(dan_sel, mbon_sel)] > 0).sum())},
        "kc_mbon_contact_stats": {
            "max": int(W_KM.max()), "median_nonzero": int(np.median(W_KM[W_KM > 0])),
            "mean_nonzero": round(float(W_KM[W_KM > 0].mean()), 2)},
        "annotation_confidence_note": (
            "NT labels are FlyWire ML predictions with per-neuron confidence (top_nt_conf). "
            "MBON11 GABA and PPL101 dopamine predictions are high-confidence and match the "
            "literature. KC NT predictions in this release are UNRELIABLE (KCs are known "
            "cholinergic but are frequently mispredicted); we rely on KC cell_type identity, "
            "not the NT predictor, for KCs."),
        "contact_count_caveat": (
            "EM synaptic-contact counts are used as an anatomical proxy for connection strength "
            "up to a single global scale; we do NOT assume contact count == functional synaptic "
            "strength (receptor density, release probability, electrotonic distance unmeasured)."),
    }
    return CompartmentCircuit(
        name=name, pn_ids=circ.pn_ids[pn_sel], kc_ids=circ.kc_ids[kc_sel],
        mbon_ids=circ.mbon_ids[mbon_sel], dan_ids=circ.dan_ids[dan_sel],
        W_PN_KC=circ.W_PN_KC[np.ix_(pn_sel, kc_sel)], W_KC_MBON=W_KM,
        W_DAN_MBON=circ.W_DAN_MBON[np.ix_(dan_sel, mbon_sel)], provenance=provenance)


# ============================================================================================
# Fixed-weight spiking circuit (explicit state, spike timing, synaptic propagation, checkpoint)
# ============================================================================================
@dataclass
class SimConfig:
    model: str = "LIF"             # "LIF" or "AdEx" (adaptation from torch_adex, read-only)
    dt: float = 0.1               # ms
    pn_kc_scale: float = 2.0      # mV per PN->KC contact (global scale; see contact caveat)
    kc_mbon_scale: float = 1.0    # mV per KC->MBON contact
    apl_on: bool = True           # APL global feedback inhibition (sparse coding)
    k_apl: float = 0.03           # APL gain (FREE param; calibrated to biological sparseness)
    tau_apl: float = 10.0         # ms
    # AdEx adaptation (only used when model=="AdEx"); defaults carried from torch_adex
    a_sub: float = ta.A_SUB
    b_v: float = ta.B_V_NOMINAL
    tau_w: float = ta.TAU_W


class FixedWeightMBCompartment:
    """Explicitly-stepped, FIXED-WEIGHT spiking PN->KC->MBON compartment circuit.

    State (explicit, per the project's checkpoint/restore dict convention): membrane v, synaptic
    conductance g, adaptation w and refractory counter ref for the KC and MBON layers, plus the
    APL integrator and the step counter. Weights are FIXED (no plasticity -- that is PL02).

    The update equations are the Brian2-faithful voltage LIF of EXP-FLY04b/torch_lif.py with the
    optional AdEx adaptation of EXP-FLY21/torch_adex.py, re-implemented here as an explicit step
    so the circuit is checkpointable. run_pl01.py verifies this reproduces torch_adex.simulate
    bit-for-bit on a deterministic drive (reuse fidelity)."""

    def __init__(self, circ: CompartmentCircuit, cfg: SimConfig = None,
                 device: str = "cpu", dtype=torch.float32):
        self.circ = circ
        self.cfg = cfg or SimConfig()
        self.device = torch.device(device)
        self.dtype = dtype
        c = self.cfg
        self.W_pn_kc = torch.from_numpy(np.asarray(circ.W_PN_KC)).to(dtype) * c.pn_kc_scale
        self.W_kc_mbon = torch.from_numpy(np.asarray(circ.W_KC_MBON)).to(dtype) * c.kc_mbon_scale
        self.W_pn_kc = self.W_pn_kc.to(self.device)
        self.W_kc_mbon = self.W_kc_mbon.to(self.device)
        self.n_kc, self.n_mbon, self.n_pn = circ.n_kc, circ.n_mbon, circ.n_pn
        # integration constants (identical scheme to torch_lif / torch_adex)
        dt = c.dt
        a, b = 1.0 / ta.T_MBR, 1.0 / ta.TAU
        self._Ev = np.exp(-a * dt)
        self._Eg = np.exp(-b * dt)
        self._coef = a * (self._Eg - self._Ev) / (a - b)
        self._v_drive = ta.V_0 * (1.0 - self._Ev)
        self._one_m_Ev = 1.0 - self._Ev
        self._adex = c.model == "AdEx"
        self._Ew = np.exp(-dt / c.tau_w) if self._adex else 0.0
        self._one_m_Ew = 1.0 - self._Ew
        self._E_apl = np.exp(-dt / c.tau_apl)
        self._n_rfc = round(ta.T_RFC / dt)
        self.reset()

    # -- explicit neuronal state --------------------------------------------------------------
    def reset(self):
        d, dt_ = self.device, self.dtype
        self.v_kc = torch.full((self.n_kc,), ta.V_0, device=d, dtype=dt_)
        self.g_kc = torch.zeros(self.n_kc, device=d, dtype=dt_)
        self.w_kc = torch.zeros(self.n_kc, device=d, dtype=dt_)
        self.ref_kc = torch.zeros(self.n_kc, device=d, dtype=torch.int32)
        self.v_mb = torch.full((self.n_mbon,), ta.V_0, device=d, dtype=dt_)
        self.g_mb = torch.zeros(self.n_mbon, device=d, dtype=dt_)
        self.w_mb = torch.zeros(self.n_mbon, device=d, dtype=dt_)
        self.ref_mb = torch.zeros(self.n_mbon, device=d, dtype=torch.int32)
        self.apl = torch.zeros((), device=d, dtype=dt_)
        self.step_idx = 0

    def _step_layer(self, v, g, w, ref):
        ref = torch.clamp(ref - 1, min=0)
        active = ref == 0
        v_new = v * self._Ev + self._v_drive + self._coef * g
        if self._adex:
            v_new = v_new - w * self._one_m_Ev
        v = torch.where(active, v_new, v)
        g = torch.where(active, g * self._Eg, g)
        if self._adex:
            w = w * self._Ew + self.cfg.a_sub * (v - ta.V_0) * self._one_m_Ew
        spk = (v > ta.V_TH) & active
        return v, g, w, ref, spk, active

    def step(self, pn_spk: torch.Tensor):
        """Advance one dt. `pn_spk`: float/bool [n_pn] PN spikes this step. Returns (spk_kc, spk_mb)."""
        self.v_kc, self.g_kc, self.w_kc, self.ref_kc, spk_kc, act_kc = \
            self._step_layer(self.v_kc, self.g_kc, self.w_kc, self.ref_kc)
        self.v_mb, self.g_mb, self.w_mb, self.ref_mb, spk_mb, act_mb = \
            self._step_layer(self.v_mb, self.g_mb, self.w_mb, self.ref_mb)
        # synaptic propagation (1-step feed-forward delay; refractory input blocked, Brian2-faithful)
        dg_kc = torch.mv(self.W_pn_kc.t(), pn_spk.to(self.dtype)) * act_kc.to(self.dtype)
        self.g_kc = self.g_kc + dg_kc
        if spk_kc.any():
            dg_mb = torch.mv(self.W_kc_mbon.t(), spk_kc.to(self.dtype)) * act_mb.to(self.dtype)
            self.g_mb = self.g_mb + dg_mb
        if self.cfg.apl_on and self.cfg.k_apl > 0.0:
            self.apl = self.apl * self._E_apl + spk_kc.to(self.dtype).sum()
            self.g_kc = self.g_kc - self.cfg.k_apl * self.apl
        # resets
        self.v_kc = torch.where(spk_kc, torch.full_like(self.v_kc, ta.V_RST), self.v_kc)
        self.v_mb = torch.where(spk_mb, torch.full_like(self.v_mb, ta.V_RST), self.v_mb)
        self.g_kc = torch.where(spk_kc, torch.zeros_like(self.g_kc), self.g_kc)
        self.g_mb = torch.where(spk_mb, torch.zeros_like(self.g_mb), self.g_mb)
        if self._adex:
            self.w_kc = torch.where(spk_kc, self.w_kc + self.cfg.b_v, self.w_kc)
            self.w_mb = torch.where(spk_mb, self.w_mb + self.cfg.b_v, self.w_mb)
        self.ref_kc = torch.where(spk_kc, torch.full_like(self.ref_kc, self._n_rfc), self.ref_kc)
        self.ref_mb = torch.where(spk_mb, torch.full_like(self.ref_mb, self._n_rfc), self.ref_mb)
        self.step_idx += 1
        return spk_kc, spk_mb

    # -- reusable response API (what PL02+ builds on) -----------------------------------------
    def run_odor(self, pn_raster: torch.Tensor, psth_bin_ms: float = 10.0,
                 reset_state: bool = True) -> dict:
        """Drive the circuit with a PN spike raster [n_steps, n_pn] and read KC/MBON responses.

        Returns per-neuron spike counts, population sparseness, firing rates and PSTHs. The
        circuit weights are FIXED; this is the naive (pre-learning) response."""
        if reset_state:
            self.reset()
        n_steps = pn_raster.shape[0]
        pr = pn_raster.to(self.dtype).to(self.device)
        kc_counts = torch.zeros(self.n_kc, device=self.device, dtype=torch.int64)
        mb_counts = torch.zeros(self.n_mbon, device=self.device, dtype=torch.int64)
        kc_per_step = torch.zeros(n_steps, dtype=torch.int32)
        mb_per_step = torch.zeros(n_steps, dtype=torch.int32)
        for t in range(n_steps):
            spk_kc, spk_mb = self.step(pr[t])
            kc_counts += spk_kc.to(torch.int64)
            mb_counts += spk_mb.to(torch.int64)
            kc_per_step[t] = int(spk_kc.sum())
            mb_per_step[t] = int(spk_mb.sum())
        dur_s = n_steps * self.cfg.dt / 1000.0
        bin_steps = max(1, round(psth_bin_ms / self.cfg.dt))
        n_bins = n_steps // bin_steps

        def psth(x):
            return x[: n_bins * bin_steps].reshape(n_bins, bin_steps).sum(dim=1).numpy()

        kc_np = kc_counts.cpu().numpy()
        mb_np = mb_counts.cpu().numpy()
        return {
            "kc_counts": kc_np, "mb_counts": mb_np,
            "kc_n_fired": int((kc_np > 0).sum()), "mb_n_fired": int((mb_np > 0).sum()),
            "kc_sparseness": float((kc_np > 0).mean()),        # fraction of KCs that fired
            "kc_total": int(kc_np.sum()), "mb_total": int(mb_np.sum()),
            "kc_mean_rate_hz": float(kc_np.mean() / dur_s) if dur_s > 0 else 0.0,
            "mbon_rate_hz": [float(x / dur_s) for x in mb_np] if dur_s > 0 else [0.0] * self.n_mbon,
            "kc_psth": psth(kc_per_step).tolist(), "mb_psth": psth(mb_per_step).tolist(),
            "n_steps": n_steps, "dt": self.cfg.dt,
        }

    # -- checkpoint / restore (project dict convention: see projectv/generative/spiking.py) ---
    def checkpoint(self) -> dict:
        return {"v_kc": self.v_kc.clone(), "g_kc": self.g_kc.clone(), "w_kc": self.w_kc.clone(),
                "ref_kc": self.ref_kc.clone(), "v_mb": self.v_mb.clone(), "g_mb": self.g_mb.clone(),
                "w_mb": self.w_mb.clone(), "ref_mb": self.ref_mb.clone(),
                "apl": self.apl.clone(), "step_idx": self.step_idx}

    def restore(self, cp: dict):
        self.v_kc = cp["v_kc"].clone(); self.g_kc = cp["g_kc"].clone(); self.w_kc = cp["w_kc"].clone()
        self.ref_kc = cp["ref_kc"].clone(); self.v_mb = cp["v_mb"].clone(); self.g_mb = cp["g_mb"].clone()
        self.w_mb = cp["w_mb"].clone(); self.ref_mb = cp["ref_mb"].clone()
        self.apl = cp["apl"].clone(); self.step_idx = int(cp["step_idx"])


def make_odor_pn(n_pn: int, active_frac: float, seed: int) -> np.ndarray:
    """Indices of the PNs activated by one 'odor' (sparse subset of input channels)."""
    rng = np.random.default_rng(seed)
    k = max(1, int(round(active_frac * n_pn)))
    return np.sort(rng.choice(n_pn, size=min(k, n_pn), replace=False))
