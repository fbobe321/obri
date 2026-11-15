#!/usr/bin/env python3
"""EXP-BM-FLY-ACTIVITY -- derive the tiny committed fixture the OBRI-RC-FLY-ACTIVITY
benchmark task reads.

This script does NOT re-run or modify EXP-NEWDATA01/02. It REUSES their harness read-only
(the FlyWire central-complex connectome extraction + the fixed forward/recurrent models) to
produce a *tiny* derived artifact `fly_activity_prep.npz` (a handful of (n_frames,) float16
phase vectors per fly, <1 MB) that is committed so the benchmark + its tests run OFFLINE,
with no bulk download and no dependence on the connectome being present at evaluation time.

Provenance of every number here (documented in fixture_manifest.json):
  * DANDI 000289 (Basnak/Wilson, CC-BY-4.0), EPG compass neurons imaged in the PB
    (GCaMP7f, 9.18 Hz) with co-recorded visual-cue azimuth. Streamed-only; the raw movie is
    never touched and nothing raw is committed. The per-fly ROI+cue slice is read from the
    bounded cache `/tmp/newdata01_cache.npz` built by EXP-NEWDATA01/stream_flies.py
    (3-5 HTTP range requests/session; NOT committed).
  * Measured bump phase theta(t) = angle of the k=2 spatial Fourier harmonic across the
    PB-midline ROIs (k fixed CUE-BLIND; EXP-NEWDATA01 run_prediction.measured_phase).
  * Connectome reference predictions ff(t) (NEWDATA01 feedforward), rec(t) (NEWDATA02
    recurrent, tau=0.8 s LOFO-selected), scr(t) (degree-preserved scrambled recurrence) --
    the FIXED, connectome-only forward models with NOTHING fit to the calcium.

What is committed (fly_activity_prep.npz, per selected fly, float16):
  <sub>__phi    cue azimuth phi(t)            (the only input a candidate ever sees)
  <sub>__theta  measured EPG bump phase theta(t)  (the private target; see leakage note)
  <sub>__ff     connectome feedforward prediction (NEWDATA01)      -- reference model
  <sub>__rec    connectome recurrent prediction  (NEWDATA02, tau=0.8) -- reference model
  <sub>__scr    scrambled-recurrence prediction  (connectivity null)  -- reference null

Run: .venv/bin/python experiments/EXP-BM-FLY-ACTIVITY/prep_fixture.py
"""
from __future__ import annotations

import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
E1 = os.path.join(ROOT, "experiments", "EXP-NEWDATA01")
E2 = os.path.join(ROOT, "experiments", "EXP-NEWDATA02")
CACHE = "/tmp/newdata01_cache.npz"
OUT = os.path.join(HERE, "fly_activity_prep.npz")
MANIFEST = os.path.join(HERE, "fixture_manifest.json")

N_FLIES = 8          # committed-slice size (keeps the fixture < 1 MB at float16)
RAW_SIG_MAX = 75.0   # signal-bearing threshold: within-fly raw-cue MAE < 75 deg (NEWDATA01)
TAU_S = 0.8          # LOFO-selected recurrent integration time constant (NEWDATA02)
SCRAMBLE_SEED = 0


def _imports():
    sys.path.insert(0, E2)
    sys.path.insert(0, E1)
    import recurrent_model as rm       # read-only (imports connectome_ring + forward_model)
    import run_prediction as rp         # read-only (measured_phase, within_fly_2fold)
    return rm, rp


def build():
    if not os.path.exists(CACHE):
        raise RuntimeError(
            f"ROI+cue cache not found: {CACHE}\n"
            f"run first (bounded streaming, nothing committed):\n"
            f"  .venv/bin/python experiments/EXP-NEWDATA01/stream_flies.py")
    rm, rp = _imports()
    z = np.load(CACHE)
    subs = sorted(set(k.split("__")[0] for k in z.keys()))
    con = rm.build_connectome()
    rng = np.random.default_rng(SCRAMBLE_SEED)
    Cscr = rm.scramble_C(con["Chat"], rng)

    def wf_mae(th, me):
        return rp.within_fly_2fold(th, me)[0]

    # signal-bearing selection (within-fly raw-cue MAE < 75 deg), deterministic order
    raw_mae = {}
    for s in subs:
        cue = z[f"{s}__cue"].astype(float)
        phi = np.where(np.isfinite(cue), cue, np.nan)
        theta, _ = rp.measured_phase(z[f"{s}__roi"].astype(float))
        raw_mae[s] = wf_mae(phi, theta)
    sig = sorted([s for s in subs if np.isfinite(raw_mae[s]) and raw_mae[s] < RAW_SIG_MAX])
    pick = sig[:N_FLIES]

    data = {}
    frames = {}
    for s in pick:
        cue = z[f"{s}__cue"].astype(float)
        phi = np.where(np.isfinite(cue), cue, np.nan)
        theta, _ = rp.measured_phase(z[f"{s}__roi"].astype(float))
        ff = rm.feedforward(phi, con)
        rec = rm.run_recurrent(phi, con, TAU_S)
        scr = rm.run_recurrent(phi, con, TAU_S, Chat=Cscr)
        for nm, arr in [("phi", phi), ("theta", theta), ("ff", ff),
                        ("rec", rec), ("scr", scr)]:
            data[f"{s}__{nm}"] = arr.astype(np.float16)
        frames[s] = int(len(phi))

    np.savez_compressed(OUT, **data)
    size_kb = os.path.getsize(OUT) / 1024.0

    manifest = {
        "artifact": os.path.basename(OUT),
        "size_kb": round(size_kb, 1),
        "dataset": "DANDI 000289 (Basnak/Wilson lab, EPG ring attractor; CC-BY-4.0); streamed only",
        "n_flies": len(pick),
        "flies": pick,
        "frames_per_fly": frames,
        "rate_hz": 9.18,
        "harmonic_k": 2,
        "selection": f"signal-bearing (within-fly raw-cue MAE < {RAW_SIG_MAX} deg), first {N_FLIES}",
        "dtype": "float16 (phase in radians; ~0.18 deg quantization, negligible vs ~60 deg MAE)",
        "arrays_per_fly": {
            "phi": "cue azimuth phi(t) -- the ONLY input a candidate sees",
            "theta": "measured EPG bump phase (k=2 PB-midline harmonic) -- PRIVATE target",
            "ff": "connectome FEEDFORWARD prediction (EXP-NEWDATA01; fixed, no calcium fit)",
            "rec": f"connectome RECURRENT prediction (EXP-NEWDATA02; tau={TAU_S}s LOFO)",
            "scr": "degree-preserved SCRAMBLED recurrence (connectivity null)",
        },
        "provenance_code": {
            "connectome": "experiments/EXP-NEWDATA01/connectome_ring.py (read-only reuse)",
            "forward_model": "experiments/EXP-NEWDATA01/forward_model.py (read-only reuse)",
            "recurrent_model": "experiments/EXP-NEWDATA02/recurrent_model.py (read-only reuse)",
            "measured_phase": "experiments/EXP-NEWDATA01/run_prediction.measured_phase",
        },
        "no_raw_committed": True,
        "tau_recurrent_s": TAU_S,
        "scramble_seed": SCRAMBLE_SEED,
    }
    with open(MANIFEST, "w") as fh:
        json.dump(manifest, fh, indent=2)
    print(f"[fixture] {OUT} ({size_kb:.0f} KB), {len(pick)} flies: {pick}")
    print(f"[manifest] {MANIFEST}")
    return manifest


if __name__ == "__main__":
    build()
