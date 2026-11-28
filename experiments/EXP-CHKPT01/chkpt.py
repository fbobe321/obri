"""EXP-CHKPT01 -- the checkpoint -> reconstruct machinery for a TRAINED MB compartment.

This is a NEW module (OBRI Biological Checkpoint Project, EXP-CHKPT01). It does NOT edit any
PL0x/PL11/PL18 file: it is a READ-ONLY consumer of
  * EXP-PL01/baseline.py     -- the anatomically-grounded gamma1pedc compartment + the spiking
                                FixedWeightMBCompartment (NPU dynamics + its own checkpoint/restore),
  * projectv/circuits/plastic_synapse.py -- the SPU (per-synapse gain + local plasticity rule),
  * EXP-PL04/run_pl04.py     -- the odor-association LEARNING protocol (acquisition helpers),
  * EXP-PL18/generic_mb.py   -- the COMPETENT-GENERIC matched-class KC->MBON builder (axis-C).

SCOPE / HONESTY (carried from docs/CHECKPOINT_PROJECT.md, hard guardrails).
  This establishes, IN SILICO on a MODELLED circuit with known ground truth, that a serialized
  checkpoint can round-trip a trained circuit's LEARNED behaviour and that we can measure the
  MINIMUM checkpoint that still does so. Evidence class = synthetic_validation / in-silico
  checkpoint-sufficiency. It does NOT establish biological validity (that the NPU/SPU variables
  capture a REAL neuron/circuit); that is data-blocked and stated as an explicit gap. NO
  "mind uploading" / "captured a mind" / biological-reconstruction claim is made or implied.

THE FULL CHECKPOINT (what C1 serializes) =
  connectivity  : KC->MBON (+ PN->KC, needed to map UNSEEN odors to KC codes) + DAN->MBON valence
  NPU           : SimConfig params + the membrane/adaptation STATE (FixedWeightMBCompartment)
  SPU           : per-synapse gain g + plasticity-rule params + plastic-rule state (theta/width,
                  receptor_mod) + the FAST synapse-local traces (e/ca/a_pre/x_pre/y_post).

The reconstruction builds a SEPARATE, FRESH set of objects from the checkpoint dict ONLY.
"""
from __future__ import annotations

import os
import sys
from dataclasses import asdict

import numpy as np
import torch

torch.set_num_threads(1)  # PL01/PL04 lesson: tiny tensors -> single thread

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-PL01"),
          os.path.join(ROOT, "experiments", "EXP-PL04"),
          os.path.join(ROOT, "experiments", "EXP-PL18"),
          os.path.join(ROOT, "experiments", "EXP-FLY21")):
    if p not in sys.path:
        sys.path.insert(0, p)

from baseline import (  # noqa: E402  (READ-ONLY reuse: PL01 fixed-weight compartment + NPU)
    CompartmentCircuit, FixedWeightMBCompartment, SimConfig,
)
from projectv.circuits.plastic_synapse import (  # noqa: E402  (READ-ONLY reuse: SPU)
    PlasticityParams, baseline_gain_weights, make_rule,
)

G_NAIVE = 1.0   # naive per-synapse gain (plastic_synapse: reset() -> g = ones); the known baseline


# ============================================================================================
# FULL checkpoint  (C1)
# ============================================================================================
def full_checkpoint(circ: CompartmentCircuit, cfg: SimConfig,
                    sim: FixedWeightMBCompartment, rule, d: np.ndarray) -> dict:
    """Serialize the FULL checkpoint of a trained compartment into a plain dict of arrays.

    All three components are captured: connectivity, NPU (params + membrane/adaptation state via
    the PL01 sim.checkpoint()), and SPU (gain + rule params + plastic-rule state + fast traces)."""
    npu_state = {k: (v.clone() if torch.is_tensor(v) else v) for k, v in sim.checkpoint().items()}
    cp = {
        "format": "obri-chkpt01/full",
        # ---- connectivity ----
        "connectivity": {
            "W_PN_KC": np.asarray(circ.W_PN_KC, dtype=np.float64).copy(),
            "W_KC_MBON": np.asarray(circ.W_KC_MBON, dtype=np.float64).copy(),
            "W_DAN_MBON": np.asarray(circ.W_DAN_MBON, dtype=np.float64).copy(),
            "pn_ids": np.asarray(circ.pn_ids).copy(),
            "kc_ids": np.asarray(circ.kc_ids).copy(),
            "mbon_ids": np.asarray(circ.mbon_ids).copy(),
            "dan_ids": np.asarray(circ.dan_ids).copy(),
            "name": circ.name,
        },
        # ---- NPU ----
        "npu": {"cfg": asdict(cfg), "state": npu_state},
        # ---- SPU ----
        "spu": {
            "rule_name": rule.name,
            "params": asdict(rule.p),
            "g": rule.g.copy(),
            "w0": rule.w0.copy(),
            "bouton": rule.bouton.copy(),
            "receptor_mod": rule.receptor_mod.copy(),
            "theta": float(getattr(rule, "theta", np.nan)),
            "sign_width": float(getattr(rule, "sign_width", np.nan)),
            "traces": {"e": rule.e.copy(), "ca": rule.ca.copy(), "a_pre": rule.a_pre.copy(),
                       "x_pre": rule.x_pre.copy(), "y_post": rule.y_post.copy()},
        },
        # ---- the compartmental dopamine vector (derived from DAN->MBON valence) ----
        "da_vector": np.asarray(d, dtype=np.float64).copy(),
    }
    return cp


def _circ_from_cp(conn: dict) -> CompartmentCircuit:
    return CompartmentCircuit(
        name=conn["name"], pn_ids=conn["pn_ids"], kc_ids=conn["kc_ids"],
        mbon_ids=conn["mbon_ids"], dan_ids=conn["dan_ids"],
        W_PN_KC=conn["W_PN_KC"], W_KC_MBON=conn["W_KC_MBON"],
        W_DAN_MBON=conn["W_DAN_MBON"], provenance={"reconstructed_from": "chkpt01"})


def reconstruct(cp: dict):
    """Build a SEPARATE, FRESH (circ, sim, rule, d) from the checkpoint dict ONLY.

    Nothing from the original training objects is referenced. Returns objects that reproduce the
    learned readouts, retention and held-out generalization."""
    conn = cp["connectivity"]
    circ2 = _circ_from_cp(conn)
    cfg2 = SimConfig(**cp["npu"]["cfg"])
    sim2 = FixedWeightMBCompartment(circ2, cfg2, device="cpu")
    state = cp["npu"].get("state")
    if state is not None:
        sim2.restore({k: (v.clone() if torch.is_tensor(v) else v) for k, v in state.items()})
    else:
        sim2.reset()  # NPU dynamic state dropped -> re-init to rest (ablation (a))
    spu = cp["spu"]
    params = PlasticityParams(**spu["params"])
    rule2 = make_rule(spu["rule_name"], spu["w0"].copy(), spu["bouton"].copy(), params)
    rule2.g = spu["g"].copy()
    rule2.receptor_mod = spu["receptor_mod"].copy()
    if np.isfinite(spu.get("theta", np.nan)):
        rule2.theta = spu["theta"]
    if np.isfinite(spu.get("sign_width", np.nan)):
        rule2.sign_width = spu["sign_width"]
    tr = spu.get("traces")
    if tr is not None:
        rule2.e = tr["e"].copy(); rule2.ca = tr["ca"].copy(); rule2.a_pre = tr["a_pre"].copy()
        rule2.x_pre = tr["x_pre"].copy(); rule2.y_post = tr["y_post"].copy()
    d2 = np.asarray(cp["da_vector"], dtype=np.float64).copy()
    return circ2, sim2, rule2, d2


# ============================================================================================
# checkpoint SIZE accounting (bits / params)  -- for the minimality claims
# ============================================================================================
def _edge_identity_bits(W: np.ndarray) -> int:
    """Bits to store WHICH presyn connects to which postsyn (the connectome identity):
    n_edges * ceil(log2(n_pre)) (column index is tiny; folded in)."""
    W = np.asarray(W)
    n_pre, n_post = W.shape
    n_edges = int((W > 0).sum())
    return n_edges * int(np.ceil(np.log2(max(2, n_pre)))) + n_edges * int(np.ceil(np.log2(max(2, n_post))))


def _value_bits(n: int, bits_per: int = 64) -> int:
    return int(n) * int(bits_per)


def checkpoint_sizes(cp: dict) -> dict:
    """Analytic bit/param budget of a checkpoint, broken down by component.

    Connectivity = edge-identity bits + contact-value bits; NPU state = dynamic-state floats;
    SPU = learned-gain floats (dense) + rule params + traces. (Analytic, representation-level;
    not a particular on-disk codec.)"""
    conn = cp["connectivity"]
    Wkm = np.asarray(conn["W_KC_MBON"]); Wpk = np.asarray(conn["W_PN_KC"])
    n_edges_km = int((Wkm > 0).sum()); n_edges_pk = int((Wpk > 0).sum())
    km_id = _edge_identity_bits(Wkm); pk_id = _edge_identity_bits(Wpk)
    km_val = _value_bits(n_edges_km); pk_val = _value_bits(n_edges_pk)
    npu_state = cp["npu"].get("state") or {}
    npu_state_floats = int(sum(int(np.asarray(v.cpu() if torch.is_tensor(v) else v).size)
                               for k, v in npu_state.items() if k != "step_idx"))
    spu = cp["spu"]
    g = np.asarray(spu["g"])
    gain_floats = int(g.size)
    trace_floats = int(sum(np.asarray(v).size for v in spu.get("traces", {}).values()))
    out = {
        "connectivity_bits": {
            "KC_MBON_identity": km_id, "KC_MBON_values": km_val,
            "PN_KC_identity": pk_id, "PN_KC_values": pk_val,
            "n_edges_KC_MBON": n_edges_km, "n_edges_PN_KC": n_edges_pk,
            "total": km_id + km_val + pk_id + pk_val,
        },
        "npu_state_bits": _value_bits(npu_state_floats),
        "spu_bits": {
            "gain_dense": _value_bits(gain_floats),
            "rule_params": _value_bits(len(spu.get("params", {}))),
            "traces": _value_bits(trace_floats),
            "n_gain": gain_floats,
        },
    }
    out["total_bits"] = (out["connectivity_bits"]["total"] + out["npu_state_bits"]
                         + out["spu_bits"]["gain_dense"] + out["spu_bits"]["rule_params"]
                         + out["spu_bits"]["traces"])
    return out


# ============================================================================================
# gain transforms for the MINIMALITY frontier (C2)
# ============================================================================================
def quantize_uniform(g: np.ndarray, bits: int, lo: float = 0.0, hi: float = 2.0) -> np.ndarray:
    """Uniform mid-rise quantization of the learned gain into 2**bits levels over [lo,hi]."""
    if bits >= 32:
        return g.copy()
    levels = (1 << int(bits)) - 1
    if levels < 1:
        levels = 1
    q = np.round((np.clip(g, lo, hi) - lo) / (hi - lo) * levels)
    return lo + q / levels * (hi - lo)


def sign_only_quantize(g: np.ndarray, g_naive: float = G_NAIVE, tol: float = 1e-9) -> np.ndarray:
    """Store only the SIGN of each synapse's learned change (up / none / down), snapped to the
    mean up-magnitude and mean down-magnitude (ternary code: ~log2(3) bits/synapse + 2 floats)."""
    dg = g - g_naive
    up, dn = dg > tol, dg < -tol
    gq = np.full_like(g, g_naive)
    if up.any():
        gq[up] = g_naive + float(dg[up].mean())
    if dn.any():
        gq[dn] = g_naive + float(dg[dn].mean())
    return gq


def deltas_sparse(g: np.ndarray, g_naive: float = G_NAIVE, tol: float = 1e-12):
    """LOSSLESS learned-weight DELTAS vs the known naive baseline (g_naive uniform constant):
    returns (indices, values) of changed synapses. Reconstruction: g = g_naive everywhere, then
    scatter the stored deltas -> bit-identical to full g, but only n_changed values stored."""
    dg = (g - g_naive).ravel()
    idx = np.where(np.abs(dg) > tol)[0]
    return idx, dg[idx], g.shape


def apply_deltas(idx, vals, shape, g_naive: float = G_NAIVE) -> np.ndarray:
    g = np.full(int(np.prod(shape)), g_naive, dtype=np.float64)
    g[idx] = g_naive + vals
    return g.reshape(shape)


# ---- random-reinit BASELINES (PL18 discipline: a dropped/coarsened component only counts as
# ---- discardable if the reconstruction still BEATS these trivial baselines) ----
def shuffle_gain(g: np.ndarray, g_naive: float = G_NAIVE, tol: float = 1e-9,
                 seed: int = 0) -> np.ndarray:
    """Random-reinit baseline for the LEARNED WEIGHTS: keep the exact multiset of learned gains
    but permute WHICH synapse holds which (destroys the learned KC->MBON targeting; preserves the
    gain marginal). A faithful reconstruction must beat this."""
    rng = np.random.default_rng(seed)
    gq = g.copy().ravel()
    changed = np.where(np.abs(gq - g_naive) > tol)[0]
    perm = rng.permutation(changed.size)
    gq[changed] = gq[changed][perm]
    return gq.reshape(g.shape)


def random_gain(g: np.ndarray, g_naive: float = G_NAIVE, lo: float = 0.0, hi: float = 2.0,
                tol: float = 1e-9, seed: int = 0) -> np.ndarray:
    """Random-reinit baseline: replace each LEARNED synapse's gain with a uniform random value in
    [lo,hi] (keeps which synapses are 'touched', randomizes the learned values)."""
    rng = np.random.default_rng(seed)
    gq = g.copy().ravel()
    changed = np.where(np.abs(gq - g_naive) > tol)[0]
    gq[changed] = rng.uniform(lo, hi, size=changed.size)
    return gq.reshape(g.shape)
