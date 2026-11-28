"""EXP-CELEGANS01 — bounded-stream extraction of per-trial stim->response calcium
responses from DANDI 001075 segmentation NWBs (Randi/Leifer 2023).

NO bulk download: per file we stream (remfile + h5py partial reads) only the small
stim table, identity labels, the ROI->NeuroPAL map, and the GreenSignals trace table
(~10 MB/file). Raw ~4 TB imaging is NEVER fetched. Results are cached locally
(experiments/EXP-CELEGANS01/cache/, gitignored) as a small per-trial response table.

Calcium observation model (explicit; calcium != spikes): for each optogenetic stim of
an identified neuron, each identified response neuron's response = DF/F =
(mean fluorescence in a post-stim window - baseline F0) / F0, with onset = time to
half-peak within the response window. Across-animal pooling is BY IDENTITY (!= same
individual). Confidence threshold >=0.75 for both stim and response identity; unlabeled
/ low-confidence ROIs are DISCARDED, never imputed.
"""
import os, json, time, hashlib
import numpy as np
import requests, remfile, h5py

API = "https://api.dandiarchive.org/api"
DANDISET = "001075"
VERSION = "0.240930.1859"
CACHE = os.path.join(os.path.dirname(__file__), "cache")
os.makedirs(CACHE, exist_ok=True)

# Observation-model windows (seconds)
BASELINE_S = 10.0       # pre-stim baseline window for F0
RESP_S = 20.0           # post-stim-offset response window
MIN_BASE_SAMP = 3
MIN_RESP_SAMP = 3
CONF_THR = 0.75         # NeuroPAL id-confidence threshold (stim + response)


def list_segmentation_assets():
    r = requests.get(f"{API}/dandisets/{DANDISET}/versions/{VERSION}/assets/",
                     params={"page_size": 1000, "glob": "*desc-segmentation*"}, timeout=120)
    r.raise_for_status()
    res = r.json()["results"]
    assert r.json().get("next") is None, "pagination not handled"
    return sorted(res, key=lambda a: a["path"])


def _s3_url(asset_id):
    info = requests.get(f"{API}/dandisets/{DANDISET}/versions/{VERSION}/assets/{asset_id}/",
                        timeout=120).json()
    for u in info["contentUrl"]:
        if "s3" in u or "amazon" in u:
            return u
    return info["contentUrl"][0]


def _decode(arr):
    return np.array([x.decode() if isinstance(x, (bytes, bytearray)) else x for x in arr])


def extract_file(asset):
    """Stream one segmentation NWB; return list of per-trial response rows."""
    url = _s3_url(asset["asset_id"])
    f = h5py.File(remfile.File(url), "r")
    animal = asset["path"].split("/")[0]  # e.g. sub-16
    # --- stim table ---
    st = f["intervals/OptogeneticStimulusTable"]
    start = st["start_time"][:]
    stop = st["stop_time"][:]
    tgt = st["target_pumpprobe_id"][:]
    power = st["power"][:]
    # --- identity maps ---
    nps = f["processing/ophys/NeuroPALSegmentations/NeuroPALPlaneSegmentation"]
    labels = _decode(nps["labels"][:])
    conf = nps["labels_confidences"][:]
    ppps = f["processing/ophys/PumpProbeGreenSegmentations/PumpProbeGreenPlaneSegmentation"]
    npids = _decode(ppps["neuropal_ids"][:])   # per pump-probe ROI -> NeuroPAL index (str) or ''
    # --- traces ---
    bg = f["processing/ophys/GreenSignals/BaseGreenSignal"]
    data = bg["data"][:]            # (T, n_roi)
    ts = bg["timestamps"][:]        # (T,)
    T, nroi = data.shape

    def roi_identity(ppid):
        """pump-probe ROI index -> (label, confidence) or (None, None)."""
        if ppid is None or ppid < 0 or ppid >= len(npids):
            return None, None
        s = npids[int(ppid)]
        # neuropal_ids is a string index into the NeuroPAL segmentation, but some ROIs
        # carry non-integer tags (e.g. '' unmapped, 'merge' for merged ROIs) -> skip.
        if not (isinstance(s, str) and s.strip().isdigit()):
            return None, None
        idx = int(s)
        if idx < 0 or idx >= len(labels):
            return None, None
        lab = labels[idx]
        if lab == "":
            return None, None
        return lab, float(conf[idx])

    # Precompute response-ROI identities (columns of the trace matrix)
    resp_ids = {}
    for j in range(nroi):
        lab, cf = roi_identity(j)
        if lab is not None and cf >= CONF_THR:
            resp_ids[j] = lab

    rows = []
    for i in range(len(start)):
        if np.isnan(tgt[i]):
            continue
        ppid = int(tgt[i])
        slab, scf = roi_identity(ppid)
        if slab is None or scf < CONF_THR:
            continue
        t0, t1 = start[i], stop[i]
        base_mask = (ts >= t0 - BASELINE_S) & (ts < t0)
        resp_mask = (ts > t1) & (ts <= t1 + RESP_S)
        if base_mask.sum() < MIN_BASE_SAMP or resp_mask.sum() < MIN_RESP_SAMP:
            continue
        resp_ts = ts[resp_mask]
        for j, rlab in resp_ids.items():
            if j == ppid:
                continue  # exclude the directly stimulated neuron (photostim artifact)
            if rlab == slab:
                continue
            col = data[:, j]
            F0 = np.nanmean(col[base_mask])
            if not np.isfinite(F0) or F0 <= 0:
                continue
            post = col[resp_mask]
            if np.isfinite(post).sum() < MIN_RESP_SAMP:
                continue
            post_mean = np.nanmean(post)
            dff = (post_mean - F0) / F0
            # onset: time (from stim offset) to reach half of peak |DF/F| within window
            dff_series = (post - F0) / F0
            finite = np.isfinite(dff_series)
            onset = np.nan
            if finite.any():
                amp = dff_series[finite]
                tt = resp_ts[finite]
                peak_abs = np.nanmax(np.abs(amp))
                if peak_abs > 0:
                    cross = np.where(np.abs(amp) >= 0.5 * peak_abs)[0]
                    if len(cross):
                        onset = float(tt[cross[0]] - t1)
            rows.append((animal, slab, rlab, float(dff), float(onset),
                         int(base_mask.sum()), int(resp_mask.sum()), float(power[i])))
    f.close()
    return rows


def build_cache(limit=None, verbose=True):
    """Stream all segmentation files -> cached per-trial response table (npz)."""
    assets = list_segmentation_assets()
    if limit:
        assets = assets[:limit]
    manifest_path = os.path.join(CACHE, "trials.npz")
    prov = {"dandiset": DANDISET, "version": VERSION, "n_files": len(assets),
            "baseline_s": BASELINE_S, "resp_s": RESP_S, "conf_thr": CONF_THR,
            "files": []}
    all_rows = []
    t_start = time.time()
    for k, a in enumerate(assets):
        fcache = os.path.join(CACHE, f"f_{a['path'].split('/')[0]}.json")
        if os.path.exists(fcache):
            with open(fcache) as fh:
                rows = json.load(fh)
        else:
            for attempt in range(3):
                try:
                    rows = extract_file(a)
                    break
                except Exception as e:
                    if attempt == 2:
                        if verbose:
                            print(f"  [skip] {a['path']}: {e}")
                        rows = []
                    else:
                        time.sleep(2)
            with open(fcache, "w") as fh:
                json.dump(rows, fh)
        prov["files"].append({"path": a["path"], "size": a["size"], "n_rows": len(rows)})
        all_rows.extend(rows)
        if verbose and (k % 10 == 0 or k == len(assets) - 1):
            print(f"  [{k+1}/{len(assets)}] {a['path'].split('/')[0]} "
                  f"rows={len(rows)} total={len(all_rows)} t={time.time()-t_start:.0f}s")
    # Save compact arrays
    animals = np.array([r[0] for r in all_rows])
    stim = np.array([r[1] for r in all_rows])
    resp = np.array([r[2] for r in all_rows])
    dff = np.array([r[3] for r in all_rows], dtype=float)
    onset = np.array([r[4] for r in all_rows], dtype=float)
    power = np.array([r[7] for r in all_rows], dtype=float)
    np.savez(manifest_path, animals=animals, stim=stim, resp=resp, dff=dff,
             onset=onset, power=power)
    with open(os.path.join(CACHE, "provenance.json"), "w") as fh:
        json.dump(prov, fh, indent=2)
    if verbose:
        print(f"CACHE DONE: {len(all_rows)} trial-response rows, "
              f"{len(np.unique(stim))} stim identities, t={time.time()-t_start:.0f}s")
    return manifest_path


if __name__ == "__main__":
    import sys
    lim = int(sys.argv[1]) if len(sys.argv) > 1 else None
    build_cache(limit=lim)
