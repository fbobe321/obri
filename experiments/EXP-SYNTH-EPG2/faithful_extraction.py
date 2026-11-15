#!/usr/bin/env python3
"""EXP-SYNTH-EPG2 - a MORE FAITHFUL extraction of the central-complex ER->EPG ring-attractor
channel from FlyWire, to test whether SYNTH-EPG's COMPRESSED-channel finding (anchor circular
resultant 0.635, static cue->bump range ~100 deg of a 360 deg compass) is a REAL limit of the
connectome or an EXTRACTION ARTIFACT.

=============================  WHAT THIS IS / IS NOT  =============================
Connectome-only. NO external functional data. The only thing that changes vs the frozen
EXP-NEWDATA01/02 extraction is HOW the ER->EPG drive channel is read out of the SAME FlyWire
edges -- the generator, baselines and metric (EXP-SYNTH-EPG) are reused UNCHANGED.

Evidence label for anything built on this module: `synthetic_validation` / `in-silico`.
NOT a biological claim.

------------------------------  THE DIAGNOSIS  -----------------------------------
The compression in the frozen extraction is attributed (see run_fidelity.py diagnostics):
  * NOT incomplete recurrence: the EPG ring-phase embedding already spans the FULL circle
    (phase resultant ~0.06, range ~340 deg). The recurrent EPG<->PEN<->PEG<->Delta7 loop is fine.
  * NOT an azimuth coverage GAP: the ER anchors span ~329 deg; they are not missing a sector.
  * PRIMARILY a READOUT/EXTRACTION ARTIFACT: the frozen anchor psi_j is a synapse-count-weighted
    CIRCULAR MEAN of the EPG phases each ER targets, computed over ALL synapses INCLUDING the
    1-4 synapse edges at the FlyWire false-positive floor. Each ER's RAW projection is diffuse
    (median per-ER target resultant ~0.16; a median ER "targets" 37 of 51 EPG) because the weak
    edges smear it across the whole ring. The circular MEAN of a near-uniform projection collapses
    toward the global synapse centroid (~phase 0), compressing the anchors (resultant 0.635) and
    the cue->bump map to ~100 deg.
  * A RESIDUAL GENUINE component: even at the best reliability threshold the channel retains a
    modest (~15 deg) intrinsic distortion -- a real, bounded property of the FlyWire wiring.

------------------------------  THE FAITHFUL FIX  --------------------------------
Apply the STANDARD FlyWire synapse-reliability threshold to the ER->EPG edges before reading out
the drive channel. Connections below ~5 synapses are at the proofreading false-positive floor and
are conventionally NOT treated as reliable pathways (Dorkenwald et al. 2024 FlyWire; Schlegel et al.
2024; CX connectomics e.g. Hulse et al. 2021 use a weight threshold). This is a BIOLOGY/CONNECTOME-
justified choice made a priori, NOT fit to the capability score -- the compass coverage and the
channel distortion floor (both connectome-intrinsic, metric-free) improve monotonically with the
threshold, and the capability verdict is reported at several thresholds (it does not flip at any).

We change ONLY the ER->EPG drive channel (W_er + anchors psi). The EPG ring phase embedding and the
recurrent EPG<->EPG coupling Chat are reused IDENTICALLY from the frozen build (they are not the
source of the compression) -- isolating the fix to the exact channel SYNTH-EPG flagged.
"""
from __future__ import annotations
import os, sys
os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("OPENBLAS_NUM_THREADS", "1")
os.environ.setdefault("MKL_NUM_THREADS", "1")
import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(os.path.dirname(_HERE))
sys.path.insert(0, os.path.join(_ROOT, "experiments", "EXP-NEWDATA02"))
sys.path.insert(0, os.path.join(_ROOT, "experiments", "EXP-NEWDATA01"))
sys.path.insert(0, _ROOT)
import connectome_ring as cr          # read-only: FlyWire subcircuit + ring embedding + coupling

# Standard FlyWire reliability threshold (synapse count) for calling an ER->EPG connection real.
# 5 = conventional; we also report 3 (permissive) and 8/10 (strong) as a sensitivity band.
THR_PRIMARY = 5

_BASE = None


def _base():
    """Load the FlyWire subcircuit ONCE (read-only) and cache the quantities that do NOT change
    under the ER->EPG threshold: the EPG ring embedding, the effective recurrent coupling, and the
    raw (unsigned) ER->EPG synapse-count matrix W_er_full."""
    global _BASE
    if _BASE is None:
        allsub = cr.load_subcircuit()
        ids, idx, Wsigned, W, sign = cr.build_matrix(allsub)
        epg_i, epg_phase, ringscore = cr.epg_ring_phase(allsub, W)
        grp = allsub["grp"].to_numpy()
        er_i = np.where(grp == "ER")[0]
        C_epg = cr.effective_epg_coupling(allsub, W, sign, epg_i)
        _BASE = dict(epg_phase=epg_phase, ringscore=float(ringscore),
                     C_epg=C_epg, W_er_full=W[np.ix_(epg_i, er_i)],
                     n_epg=int(len(epg_i)), n_er=int(len(er_i)),
                     allsub=allsub, er_i=er_i, W=W)
    return _BASE


def er_anchor(W_er, epg_phase):
    """Synapse-weighted circular-mean EPG-ring phase each ER targets (SAME formula as the frozen
    forward_model.er_azimuth_anchor) -- applied to the (possibly thresholded) ER->EPG matrix."""
    ez = np.exp(1j * epg_phase)
    psi = np.full(W_er.shape[1], np.nan)
    for j in range(W_er.shape[1]):
        wj = W_er[:, j]
        if wj.sum() > 0:
            psi[j] = np.angle(np.sum(wj * ez))
    return psi


def build_connectome(thr=THR_PRIMARY):
    """Return the SAME dict shape as EXP-NEWDATA02.recurrent_model.build_connectome(), but with a
    FAITHFUL ER->EPG drive channel: edges below `thr` synapses (the FlyWire reliability floor) are
    dropped before the anchor read-out. EPG ring phase + recurrent Chat are the frozen ones.

    thr=0 reproduces the frozen (compressed) extraction exactly."""
    b = _base()
    Wt = np.where(b["W_er_full"] >= thr, b["W_er_full"], 0.0)
    epg_phase = b["epg_phase"]
    psi = er_anchor(Wt, epg_phase)
    C_epg = b["C_epg"]
    Chat = C_epg / (np.abs(C_epg).max() + 1e-9)
    return dict(epg_phase=epg_phase, ez=np.exp(1j * epg_phase), C_epg=C_epg, Chat=Chat,
                W_er=Wt, psi=psi, ringscore=b["ringscore"],
                n_epg=b["n_epg"], n_er=b["n_er"],
                er_anchored=int(np.isfinite(psi).sum()), threshold=int(thr))


# ----------------------------------------------------------------------------------------
# Connectome-intrinsic, METRIC-FREE expressivity diagnostics (do NOT touch the capability score).
# ----------------------------------------------------------------------------------------
def _circ_mae_deg(a, b):
    return float(np.rad2deg(np.mean(np.abs(np.angle(np.exp(1j * (a - b)))))))


def channel_distortion_floor(con, n=181):
    """How faithfully can this ER->EPG channel express a FULL-CIRCLE compass? Sweep a cue phi over
    the whole circle, push it through the frozen feedforward connectome map, then take the BEST
    global rotation+handedness alignment to the identity compass phi and report the residual
    circular MAE (deg). This is a connectome-intrinsic measure: it uses NO synthetic fly, NO
    baseline, NO capability metric -- so improving it cannot be 'fitting to win'. Lower = the
    channel can express a faithful full-circle compass; ~90 deg = cannot."""
    import recurrent_model as rm
    phi = np.linspace(-np.pi, np.pi, n, endpoint=False)
    th = rm.feedforward(phi, con)
    g = np.isfinite(th)
    best = 1e9
    for s in (1.0, -1.0):
        off = np.angle(np.mean(np.exp(1j * (phi[g] - s * th[g]))))
        best = min(best, _circ_mae_deg(s * th[g] + off, phi[g]))
    # output coverage of the circle (resultant: 0 = full circle, 1 = frozen to a point)
    out_res = float(abs(np.mean(np.exp(1j * th[g]))))
    out_range = float(np.rad2deg(np.ptp(np.unwrap(th[g]))))
    return dict(channel_floor_deg=round(best, 2), output_resultant=round(out_res, 3),
                output_range_deg=round(out_range, 1))


def anchor_coverage(con):
    """Angular coverage of the ER->EPG drive: anchor circular resultant (SYNTH-EPG's 0.635 metric),
    and per-ER projection sharpness (how localized each ER's EPG target is)."""
    b = _base()
    Wt = con["W_er"]
    ez = con["ez"]
    anc = con["psi"][np.isfinite(con["psi"])]
    sharp = []
    for j in range(Wt.shape[1]):
        wj = Wt[:, j]
        if wj.sum() > 0:
            sharp.append(abs(np.sum(wj * ez)) / wj.sum())
    sharp = np.array(sharp)
    return dict(anchor_resultant=round(float(abs(np.mean(np.exp(1j * anc)))), 3),
                anchor_range_deg=round(float(np.rad2deg(np.ptp(np.sort(anc)))), 1),
                per_ER_sharpness_median=round(float(np.median(sharp)), 3),
                n_ER_anchored=int(con["er_anchored"]),
                epg_phase_resultant=round(float(abs(np.mean(np.exp(1j * con["epg_phase"])))), 3))


if __name__ == "__main__":
    for thr in [0, 3, 5, 8, 10]:
        con = build_connectome(thr)
        cov = anchor_coverage(con)
        fl = channel_distortion_floor(con)
        print(f"thr={thr:3d} anchor_res={cov['anchor_resultant']:.3f} "
              f"sharp={cov['per_ER_sharpness_median']:.3f} n_er={cov['n_ER_anchored']:3d} | "
              f"cue->bump range={fl['output_range_deg']:6.1f} floor={fl['channel_floor_deg']:5.1f}deg "
              f"(epg_phase_res={cov['epg_phase_resultant']:.3f})")
