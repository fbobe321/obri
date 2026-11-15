#!/usr/bin/env python3
"""EXP-BM-HUMAN-CALCIUM -- derive the small, committed calcium observation that the
OBRI-RC-HUMAN-CALCIUM benchmark task reads.

This script does NOT re-stream or re-fit HUM08. It REUSES the EXP-HUM08 extraction +
pre-processing pipeline (ROI dF/F, stim-locked population drive) to produce a *tiny*
derived artifact `prep_traces.npz` (a handful of (n_frames,) vectors, ~tens of KB) that
is committed so the benchmark + its tests run OFFLINE, with no bulk download and no
dependence on HUM08's large, gitignored `extracted_traces.npz`.

Provenance of every number here: DANDI 001850 Exp11 (ses-20260216T154348), the single
human-organoid session with SIMULTANEOUS MEA electrical + GCaMP8s calcium on one clock
(see experiments/EXP-HUM08/results.json). If HUM08's cache is absent this will stream it
(bounded HTTP range requests, no bulk download) via the HUM08 extractor; normally the
cache is present and we only run the cheap offline pre-processing.

Run: .venv/bin/python experiments/EXP-BM-HUMAN-CALCIUM/prep_traces.py
"""
from __future__ import annotations

import importlib.util
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
HUM08_DIR = os.path.join(ROOT, "experiments", "EXP-HUM08")
HUM08_PY = os.path.join(HUM08_DIR, "exp_hum08_ca_identifiability.py")
OUT = os.path.join(HERE, "prep_traces.npz")


def _load_hum08():
    """Import the EXP-HUM08 experiment module (reuse its extractor + model)."""
    spec = importlib.util.spec_from_file_location("exp_hum08", HUM08_PY)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def build():
    hum08 = _load_hum08()
    D = hum08.extract()                       # loads HUM08 cache, or streams if absent
    cal_t = D["cal_t"]
    sm = D["sm"]
    stim = D["stim_times"]
    dt = float(np.median(np.diff(cal_t)))

    # population stim-locked drive r(t) (the ELECTRICAL observable, on the calcium grid)
    r, blanks, _ = hum08.build_drive(D, cal_t)
    # stim-responsive ROI dF/F (the CALCIUM observable) + field-mean ROI (robustness)
    F_resp, _, roi_frac = hum08.response_map_trace(sm, cal_t, stim)
    F_full = sm.reshape(len(cal_t), -1).mean(1)
    C_resp = hum08.detrend_dff(F_resp, dt)
    C_full = hum08.detrend_dff(F_full, dt)

    # reference identifiable parameter (HUM08 calcium fit) -- carried for the scorecard
    res = json.load(open(os.path.join(HUM08_DIR, "results.json")))
    B = res["B_electrical_plus_calcium"]

    np.savez(
        OUT,
        cal_t=cal_t.astype(np.float32), drive=r.astype(np.float32),
        C_resp=C_resp.astype(np.float32), C_full=C_full.astype(np.float32),
        stim_times=np.asarray(stim, np.float64), dt=np.array([dt], np.float64),
        blanks=np.asarray(blanks, np.float64),
        tau_on_s=np.array([hum08.TAU_ON], np.float64),
        tau_grid=np.asarray(hum08.TAU_GRID, np.float64),
        tauCa_hat_s=np.array([B["tauCa_hat_s_responsiveROI"]], np.float64),
        tauCa_ci_lo_s=np.array([B["tauCa_CI95_s"][0]], np.float64),
        tauCa_ci_hi_s=np.array([B["tauCa_CI95_s"][1]], np.float64),
    )
    kb = os.path.getsize(OUT) / 1024.0
    print(f"wrote {OUT}  ({kb:.1f} KB)  frames={len(cal_t)} dt={dt:.4f}s "
          f"roi_frac={roi_frac:.3f} tauCa_hat={B['tauCa_hat_s_responsiveROI']}s "
          f"CI={B['tauCa_CI95_s']}s")
    return OUT


if __name__ == "__main__":
    build()
