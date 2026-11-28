"""EXP-PL14 — ALTERNATIVE structural->functional mappings for the KC->MBON synapse.

OBRI PRD v2.2 Program E (P0) · EXP-PL14 · Evidence level: ``synthetic_validation``;
``retrospective-summary-comparison`` at best. e3_biological = not_evaluable. No human->fly
transfer. ``torch.set_num_threads(1)`` (set by the runner).

WHY THIS FILE EXISTS (the assumption under test — BV01/PL13 root cause)
----------------------------------------------------------------------
The FROZEN v2.1 rule (``plastic_synapse.py`` / ``unified_rule.py``, IMMUTABLE §11.2) derives
TWO functional quantities from ONE raw EM contact count, via ``baseline_gain_weights``:

    w0_ij     = col_normalise(contacts)        # the readout WEIGHT  (efficacy)
    bouton_ij = contacts / contacts.max()      # the presynaptic Ca/release SCALE that, through
                                               # ca = ca_gain*tau_ca*ca_ref*bouton and
                                               # s = tanh((theta-ca)/width), sets the plasticity SIGN

So contact-count sets BOTH efficacy AND plasticity-sign. BV01 (confirmed negative) + PL13
(conflation diagnosis) localized this as the reason the FROZEN rule's appetitive proximal->distal
gradient comes out POSITIVE / non-monotone (slope +0.035) where Stahl 2022 requires a NEGATIVE,
monotone-decreasing gradient: the per-compartment contact medians are NON-MONOTONE along the
gamma axis ([4,2,4,8,4], gamma4 strongest), and because the sign variable IS that same
non-monotone count, the gradient is pinned to a non-monotone shape.

WHAT A "MAPPING" IS HERE (and why we vary the SIGN-SOURCE, not w0)
-----------------------------------------------------------------
Each candidate is a function ``W_km -> (w0, sign_source)`` where ``sign_source`` is fed to the
FROZEN rule in the slot the frozen rule fills with ``bouton`` (the Ca/plasticity-sign scale).
The frozen rule is NOT edited: we only change the structural->functional MAP that feeds it.

Load-bearing fact (verified in the runner): the unified rule's Delta_g is DA-INSTRUCTED and
POST-INDEPENDENT, and w0 enters the gradient ONLY through the reachability mask (w0>0); it does
NOT scale Delta_g. Therefore the cross-compartment GRADIENT is governed by the SIGN-SOURCE, i.e.
by the contacts->Ca half of the conflation. Pure readout-WEIGHT (w0) reweightings were already
swept in PL13 Probe B (read-only); PL14 isolates the plasticity-sign half. We keep w0 anatomical
(col_normalise(contacts)) in every candidate so the ONLY thing that changes is the sign-source.

THE CANDIDATES (each a separate hypothesis about what sets the plasticity-sign scale)
------------------------------------------------------------------------------------
  (a) contact_count   -- FROZEN REFERENCE. sign = contacts/max. Sign COUPLED to the readout
                         weight (both are the same contact count). 0 added DOF.
  (b) cell_type       -- sign set by presynaptic KC CELL TYPE (one release scale per KC type),
                         not by the raw per-synapse contact count. A coarsening of contacts.
  (c) compartment     -- sign set by a per-COMPARTMENT anatomical scalar (compartment median
                         contact on a common scale); uniform within a compartment.
  (d) normalized_anat -- sign = a COMPRESSED anatomical transform of contacts (log1p / sqrt /
                         per-target normalise) -- tail-compression (PL13 Probe B motivation).
  (e) decoupled_sign  -- THE KEY ALTERNATIVE (PL13 pointed here): the plasticity-sign scale is an
                         INDEPENDENT axial variable, NOT derived from contacts at all. A 1-param
                         axial ramp (slope alpha) decouples contacts->Ca from contacts->w0.
  (f) fewer_dof_binary-- the FEWEST-assumption model: connectivity-only (binary) sign-source,
                         uniform where a contact exists. Zero contact-magnitude DOF.

STRICT (§7.1, §11.2): these are HYPOTHESES. Removing the Stahl mismatch by altering/adding DOF is
NOT biological validation; it is a model that STILL needs the per-bouton Davidson datum (paired
release/Ca-sign vs KC->MBON efficacy) to adjudicate whether weight and sign-magnitude are the same
quantity. We do NOT fit any sign-source to the Stahl numbers. NEW file; the frozen rule is reused
READ-ONLY and never edited.
"""
from __future__ import annotations

import os
import sys

import numpy as np

_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if _ROOT not in sys.path:
    sys.path.insert(0, _ROOT)

# READ-ONLY reuse of the frozen baseline's own normaliser, so w0 is IDENTICAL to the frozen path.
from projectv.circuits.plastic_synapse import _col_normalise, baseline_gain_weights  # noqa: E402


# ---------------------------------------------------------------------------------------------
# Helpers. A sign-source has the SAME shape as W_km, is 0 where there is no contact (so the rule's
# reachability/Ca stay 0 on absent synapses -- identical support to the frozen bouton), and is a
# non-negative Ca/release SCALE elsewhere. The frozen rule divides nothing by it; it only feeds
# ca = ca_gain*tau_ca*ca_ref*sign_source, so only the RELATIVE pattern (vs the derived theta/width)
# matters.
# ---------------------------------------------------------------------------------------------
def _support(W_km: np.ndarray) -> np.ndarray:
    return np.asarray(W_km, dtype=np.float64) > 0


def _percompartment_norm(x: np.ndarray) -> np.ndarray:
    """Normalise a non-negative array by its own max (the frozen ``baseline_gain_weights``
    convention for ``bouton``: contacts / per-compartment-max)."""
    x = np.asarray(x, dtype=np.float64)
    mx = x.max()
    return x / mx if mx > 0 else x


# ---------------------------------------------------------------------------------------------
# (a) FROZEN REFERENCE -- contact-count sign-source (== baseline_gain_weights bouton). IMMUTABLE
# reference: this must reproduce the committed BV01 gradient exactly (asserted in the runner/test).
# ---------------------------------------------------------------------------------------------
def map_contact_count(W_km, kc_types=None, axis_pos=None):
    w0, bouton = baseline_gain_weights(W_km)          # frozen path, verbatim
    return w0, bouton


# ---------------------------------------------------------------------------------------------
# (b) CELL-TYPE sign-source -- release scale set by presynaptic KC CELL TYPE. Hypothesis: boutons
# of a given KC type share a release capacity, so the sign-scale is a per-type constant (the mean
# contact over that type's synapses), NOT the raw per-synapse count. A coarsening of contacts.
# ---------------------------------------------------------------------------------------------
def map_cell_type(W_km, kc_types, axis_pos=None):
    W = np.asarray(W_km, dtype=np.float64)
    sup = _support(W)
    kc_types = np.asarray([str(t) for t in kc_types])
    typeval = np.zeros(W.shape[0], dtype=np.float64)
    for t in np.unique(kc_types):
        rows = np.where(kc_types == t)[0]
        vals = W[rows][sup[rows]]
        typeval[rows] = float(vals.mean()) if vals.size else 0.0
    sign = typeval[:, None] * sup                      # per-type constant, 0 off-support
    return _col_normalise(W), _percompartment_norm(sign)


# ---------------------------------------------------------------------------------------------
# (c) COMPARTMENT sign-source -- one anatomical scalar per compartment (its median nonzero
# contact), uniform within the compartment. ``global_ref`` puts all compartments on a common
# scale so the CROSS-compartment pattern is the compartment-level anatomy (set by the runner).
# ---------------------------------------------------------------------------------------------
def map_compartment(W_km, kc_types=None, axis_pos=None, global_ref: float = 1.0):
    W = np.asarray(W_km, dtype=np.float64)
    sup = _support(W)
    nz = W[sup]
    scalar = float(np.median(nz)) / global_ref if nz.size and global_ref > 0 else 0.0
    sign = scalar * sup
    return _col_normalise(W), sign


# ---------------------------------------------------------------------------------------------
# (d) NORMALIZED-ANATOMICAL sign-source -- a COMPRESSED transform of contacts. ``mode``:
# "log1p" (default), "sqrt", or "per_target" (column/MBON-normalised). Tail-compression is the
# PL13 Probe-B motivation (compressing the heavy contact tail partially recovered readout
# tracking); here we test whether it changes the GRADIENT sign.
# ---------------------------------------------------------------------------------------------
def map_normalized_anat(W_km, kc_types=None, axis_pos=None, mode: str = "log1p"):
    W = np.asarray(W_km, dtype=np.float64)
    sup = _support(W)
    if mode == "log1p":
        s = np.log1p(W)
    elif mode == "sqrt":
        s = np.sqrt(W)
    elif mode == "per_target":
        s = _col_normalise(W)                          # per-MBON-column normalised contacts
    else:
        raise ValueError(f"unknown normalized_anat mode {mode!r}")
    s = s * sup
    return _col_normalise(W), _percompartment_norm(s)


# ---------------------------------------------------------------------------------------------
# (e) DECOUPLED-SIGN sign-source -- THE KEY ALTERNATIVE. The plasticity-sign scale is an
# INDEPENDENT axial variable, NOT derived from the contact count. A one-parameter axial ramp:
#       scale(axis_pos) = 1 + alpha * (axis_pos - 3)
# alpha>0 => distal compartments carry a HIGHER Ca/sign scale (more depression distally) => a
# NEGATIVE proximal->distal gradient becomes representable; alpha<0 => positive; alpha=0 =>
# uniform (flat). The ramp is clipped to stay positive. This DECOUPLES contacts->Ca from
# contacts->w0 (w0 stays anatomical). alpha is a FREE added DOF -- NOT fit to Stahl; we sweep it.
# ---------------------------------------------------------------------------------------------
def map_decoupled_sign(W_km, kc_types=None, axis_pos=1, alpha: float = 0.0):
    W = np.asarray(W_km, dtype=np.float64)
    sup = _support(W)
    scale = max(1e-3, 1.0 + alpha * (float(axis_pos) - 3.0))
    sign = scale * sup                                 # independent of contact magnitude
    return _col_normalise(W), sign


# ---------------------------------------------------------------------------------------------
# (f) FEWER-DOF BINARY sign-source -- the FEWEST-assumption model: connectivity ONLY. The
# sign-scale is 1 wherever a KC->MBON contact exists, else 0 (no contact-magnitude information at
# all). Zero contact-magnitude DOF. Uniform within AND across compartments by construction.
# ---------------------------------------------------------------------------------------------
def map_fewer_dof_binary(W_km, kc_types=None, axis_pos=None):
    W = np.asarray(W_km, dtype=np.float64)
    sup = _support(W)
    return _col_normalise(W), sup.astype(np.float64)


# Registry of the SEPARATELY-evaluated candidates (sign-source hypotheses). (e) is parametrised by
# alpha and (d) by mode, so they are instantiated with partials in the runner.
MAPPINGS = {
    "a_contact_count": map_contact_count,
    "b_cell_type": map_cell_type,
    "c_compartment": map_compartment,
    "d_normalized_anat": map_normalized_anat,
    "e_decoupled_sign": map_decoupled_sign,
    "f_fewer_dof_binary": map_fewer_dof_binary,
}

# DOF / assumption bookkeeping (for the honest comparison; NOT a validation score).
MAPPING_META = {
    "a_contact_count": dict(
        added_dof=0, sign_source="raw per-synapse EM contact count (== readout weight source)",
        sign_decoupled_from_w0=False,
        assumption="contact count sets BOTH efficacy AND plasticity-sign (the conflation)"),
    "b_cell_type": dict(
        added_dof="~#KC types", sign_source="per-KC-cell-type mean contact",
        sign_decoupled_from_w0=False,
        assumption="release scale set by presynaptic cell type, not per-synapse contact"),
    "c_compartment": dict(
        added_dof="1 scalar / compartment (anatomical, not free)",
        sign_source="per-compartment median contact (common scale)",
        sign_decoupled_from_w0=False,
        assumption="release scale is a compartment-level anatomical constant"),
    "d_normalized_anat": dict(
        added_dof=0, sign_source="compressed transform of contacts (log1p/sqrt/per-target)",
        sign_decoupled_from_w0=False,
        assumption="release scale is a monotone COMPRESSION of contact count"),
    "e_decoupled_sign": dict(
        added_dof="1 free axial-slope param (alpha), swept; NOT fit",
        sign_source="INDEPENDENT axial field (not contacts)",
        sign_decoupled_from_w0=True,
        assumption="plasticity-sign scale is an axial variable independent of contacts "
                   "(e.g. a graded Ca_V2.1 / DA-receptor field) -- an ADDED hypothesis"),
    "f_fewer_dof_binary": dict(
        added_dof=-1, sign_source="binary connectivity (contact present/absent)",
        sign_decoupled_from_w0=True,
        assumption="no contact-magnitude information used at all (fewest assumptions)"),
}
