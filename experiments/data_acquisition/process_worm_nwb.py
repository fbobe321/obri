#!/usr/bin/env python3
"""FIXED-PROTOCOL processor for DANDI:001075 desc-segmentation worm NWBs.

INFRA job (GPU_QUEUE_POLICY.md class 3 / PRD C3+C5). Extracts standardized derived
reconstruction data from a single 001075 ophys+ogen NWB into a compact .npz + QC json.

What it extracts (NO modality conversion; provenance preserved):
  * neural activity traces  -> processing/ophys/{Interpolated,Base}{Green,Red}Signal.data
    (T x N), with per-trace timestamps and ROI table_region. Green & Red are the two
    optical channels of the pump-probe recording; a ratiometric green/red is also stored
    for convenience but the raw channels are the source of truth.
  * stimulus / perturbation events -> intervals/OptogeneticStimulusTable
    (start_time, stop_time, power, stimulus_site, targets, target_pumpprobe_id).
  * neuron identities (if present) -> PumpProbe segmentation neuropal_ids (per trace
    column) + NeuroPAL labels/confidences.
  * timestamps + QC: n_neurons, n_timepoints, sampling (median dt / Hz), n_stim_events,
    NaN fraction, duration.

Provenance (source path, sha256, dandiset, object ids) is written into the npz + QC.
Usage: process_worm_nwb.py <nwb_path> <out_dir>
"""
import hashlib, json, os, sys
import numpy as np
import h5py

DANDISET = "001075"
# Preferred neural-activity traces, in priority order (first present wins as "primary").
GREEN = "processing/ophys/GreenSignals/InterpolatedGreenSignal"
RED = "processing/ophys/RedSignals/InterpolatedRedSignal"
GREEN_BASE = "processing/ophys/GreenSignals/BaseGreenSignal"
RED_BASE = "processing/ophys/RedSignals/BaseRedSignal"
STIM = "intervals/OptogeneticStimulusTable"
PP_SEG = "processing/ophys/PumpProbeGreenSegmentations/PumpProbeGreenPlaneSegmentation"
NP_SEG = "processing/ophys/NeuroPALSegmentations/NeuroPALPlaneSegmentation"


def _sha256(path, cap=256 * 1024 * 1024):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        read = 0
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk); read += len(chunk)
            if read >= cap:
                break
    return h.hexdigest()


def _get(f, key):
    return f[key] if key in f else None


def _decode(arr):
    out = []
    for x in np.asarray(arr).ravel():
        out.append(x.decode() if isinstance(x, bytes) else str(x))
    return out


def main():
    if len(sys.argv) != 3:
        print("usage: process_worm_nwb.py <nwb_path> <out_dir>"); return 1
    nwb_path, out_dir = sys.argv[1], sys.argv[2]
    os.makedirs(out_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(nwb_path))[0]
    sub = os.path.basename(os.path.dirname(nwb_path))

    npz = {}
    qc = {"source_path": os.path.abspath(nwb_path), "dandiset": DANDISET,
          "subject_dir": sub, "stem": stem, "sha256_head256mb": _sha256(nwb_path)}

    with h5py.File(nwb_path, "r") as f:
        qc["identifier"] = f["identifier"][()].decode() if "identifier" in f else None
        # ---- neural activity traces (the two optical channels) ----
        primary = None
        for name, key in [("green", GREEN), ("red", RED),
                          ("green_base", GREEN_BASE), ("red_base", RED_BASE)]:
            g = _get(f, key)
            if g is None or "data" not in g:
                continue
            data = np.asarray(g["data"][()], dtype=np.float64)
            npz[f"trace_{name}"] = data
            if "timestamps" in g:
                ts = np.asarray(g["timestamps"][()], dtype=np.float64)
                npz[f"timestamps_{name}"] = ts
            if "table_region" in g:
                npz[f"roi_region_{name}"] = np.asarray(g["table_region"][()])
            if primary is None:
                primary = name
        if primary is None:
            raise SystemExit(f"NO neural traces found in {nwb_path} (processing/ophys)")

        prim = npz[f"trace_{primary}"]
        T, N = prim.shape
        ts = npz.get(f"timestamps_{primary}")
        # ratiometric green/red (only if both present & aligned) — convenience, not source
        if "trace_green" in npz and "trace_red" in npz and \
                npz["trace_green"].shape == npz["trace_red"].shape:
            with np.errstate(divide="ignore", invalid="ignore"):
                npz["ratio_green_over_red"] = npz["trace_green"] / npz["trace_red"]

        # ---- stimulus / optogenetic perturbation events ----
        n_stim = 0
        st = _get(f, STIM)
        if st is not None:
            for col in ["start_time", "stop_time", "power", "stimulus_site",
                        "stimulus_pattern", "targets", "target_pumpprobe_id", "id"]:
                if col in st:
                    arr = st[col][()]
                    if arr.dtype == object or arr.dtype.kind in ("S", "U"):
                        npz[f"stim_{col}"] = np.array(_decode(arr), dtype=object)
                    else:
                        npz[f"stim_{col}"] = np.asarray(arr)
            if "start_time" in st:
                n_stim = int(np.asarray(st["start_time"][()]).shape[0])

        # ---- neuron identities ----
        pp = _get(f, PP_SEG)
        if pp is not None and "neuropal_ids" in pp:
            npz["neuron_ids"] = np.array(_decode(pp["neuropal_ids"][()]), dtype=object)
        if pp is not None and "centroids" in pp:
            npz["neuron_centroids"] = np.asarray(pp["centroids"][()])
        npseg = _get(f, NP_SEG)
        if npseg is not None and "labels" in npseg:
            npz["neuropal_labels"] = np.array(_decode(npseg["labels"][()]), dtype=object)
            if "labels_confidences" in npseg:
                npz["neuropal_label_conf"] = np.asarray(npseg["labels_confidences"][()])

        # ---- QC ----
        dt = float(np.median(np.diff(ts))) if ts is not None and len(ts) > 1 else None
        nanfrac = float(np.isnan(prim).mean())
        dur = float(ts[-1] - ts[0]) if ts is not None and len(ts) > 1 else None
        qc.update({
            "primary_trace": primary,
            "n_neurons": int(N),
            "n_timepoints": int(T),
            "sampling_dt_s": dt,
            "sampling_hz": (1.0 / dt) if dt else None,
            "n_stim_events": n_stim,
            "nan_fraction_primary": nanfrac,
            "duration_s": dur,
            "n_identified_neurons": int(np.sum([x not in ("", "nan", "None")
                                                for x in npz["neuron_ids"]]))
                if "neuron_ids" in npz else None,
            "traces_present": [k for k in npz if k.startswith("trace_")],
        })

    npz["_provenance"] = json.dumps(qc)
    out_npz = os.path.join(out_dir, stem + ".npz")
    out_qc = os.path.join(out_dir, stem + ".qc.json")
    np.savez_compressed(out_npz, **npz)
    with open(out_qc, "w") as fh:
        json.dump(qc, fh, indent=1)
    print(f"[ok] {stem}: N={qc['n_neurons']} T={qc['n_timepoints']} "
          f"stim={qc['n_stim_events']} dt={qc['sampling_dt_s']} nan={qc['nan_fraction_primary']:.4f} "
          f"-> {out_npz}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
