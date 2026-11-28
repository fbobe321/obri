#!/usr/bin/env python
"""EXP-LONGITUDINAL-INDIV/001676 tuning-fingerprint extraction (CORRECTED).

FEASIBILITY CORRECTION (documented in PREREG_001676.md amendment): the NWB
`processing/ophys/tuning_curves.tuning_values` field is DEGENERATE — identical
across all ROIs within a session (it is the HD occupancy, sums to 1), and
`HD_bin` is just the 120 bin-centre angles. So the precomputed field is NOT a
per-cell fingerprint. We instead COMPUTE each ROI's HD tuning curve from the raw
graded signals that ARE per-cell: bin `DfOverF/ROI_dFF` by the animal's
continuous `acquisition/head-direction` into 120 bins (mean dF/F per bin, light
circular smoothing). Identity = CellReg cohort-1 (465 global x 20 sessions).

Light CPU / numpy. Run with .venv/bin/python. Raw data gitignored.
"""
import h5py, numpy as np, glob, os, json

DATA = "${OBRI_DATA_DIR}/dandi/001676"
A = os.path.join(os.path.dirname(__file__), "artifacts676")
os.makedirs(A, exist_ok=True)
NB = 120
SMOOTH_SIGMA = 1.5  # bins; light circular gaussian smoothing of tuning curve
ang = np.linspace(0, 2 * np.pi, NB, endpoint=False)


def circ_smooth(tc):
    # circular gaussian smoothing
    x = np.arange(NB)
    k = np.exp(-0.5 * (np.minimum(np.abs(x - NB // 2), NB - np.abs(x - NB // 2)) / SMOOTH_SIGMA) ** 2)
    k /= k.sum()
    return np.real(np.fft.ifft(np.fft.fft(tc) * np.fft.fft(np.roll(k, -NB // 2))))


def session_tuning(fp):
    f = h5py.File(fp, "r")
    dff = f["processing"]["ophys"]["DfOverF"]["ROI_dFF"]
    D = dff["data"][:]            # (T, ncell) graded dF/F
    Dt = dff["timestamps"][:]
    roi_ids = dff["rois"][:]      # local roi id per column (ElementIdentifiers index)
    pseg_id = f["processing"]["ophys"]["ImageSegmentation"]["PlaneSegmentation"]["id"][:]
    hd = f["acquisition"]["head-direction"]
    H = hd["data"][:]; Ht = hd["timestamps"][:]
    f.close()
    # nearest HD sample for each dF/F frame
    idx = np.clip(np.searchsorted(Ht, Dt), 0, len(Ht) - 1)
    hd_at = H[idx]
    good = ~np.isnan(hd_at)
    bins = np.clip(np.floor(hd_at / (2 * np.pi) * NB).astype(int), 0, NB - 1)
    ncell = D.shape[1]
    TC = np.zeros((ncell, NB))
    occ = np.zeros(NB)
    for b in range(NB):
        m = good & (bins == b)
        occ[b] = m.sum()
        if m.sum() > 0:
            TC[:, b] = D[m].mean(0)
    TC = np.array([circ_smooth(TC[i]) for i in range(ncell)])
    # local roi id for each dF/F column: PlaneSegmentation id indexed by rois
    local_id = pseg_id[roi_ids]
    return TC, local_id, occ


def main():
    files = sorted(glob.glob(os.path.join(DATA, "*.nwb")))
    # cohort-1 = first 20 files with (465,20) CellReg
    coh = []
    for fp in files:
        f = h5py.File(fp, "r"); s = f["scratch"]["Cell registration"].shape; f.close()
        if s == (465, 20):
            coh.append(fp)
    coh = coh[:20]
    f = h5py.File(coh[0], "r")
    C = f["scratch"]["Cell registration"][:]
    scores = f["scratch"]["Cell registration scores"][:]
    f.close()

    T = np.full((465, 20, NB), np.nan)
    REL = np.full((465, 20), np.nan)
    PD = np.full((465, 20), np.nan)
    invalid = 0
    for j, fp in enumerate(coh):
        TC, local_id, occ = session_tuning(fp)
        lid2row = {int(l): i for i, l in enumerate(local_id)}
        for g in range(465):
            L = C[g, j]
            if L < 0:
                continue
            if int(L) not in lid2row:
                invalid += 1
                continue
            tc = TC[lid2row[int(L)]]
            T[g, j] = tc
            w = tc - tc.min()
            if w.sum() > 0:
                w = w / w.sum()
                REL[g, j] = np.hypot((w * np.cos(ang)).sum(), (w * np.sin(ang)).sum())
                PD[g, j] = ang[int(np.argmax(tc))]
    present = ~np.isnan(T[:, :, 0])
    pres = present.sum(1)
    rr = REL[~np.isnan(REL)]
    meta = {"cohort_files": [os.path.basename(x) for x in coh], "n_global": 465, "n_sessions": 20,
            "NB": NB, "smooth_sigma": SMOOTH_SIGMA, "invalid_lookups": int(invalid),
            "fingerprint": "computed per-cell HD tuning = mean ROI_dFF binned by head-direction (120 bins), light circular smoothing",
            "presence": {"ge5": int((pres >= 5).sum()), "ge10": int((pres >= 10).sum()), "ge15": int((pres >= 15).sum())},
            "reliability_MVL": {"median": float(np.median(rr)), "frac_gt_0.2": float((rr > 0.2).mean()),
                                 "frac_gt_0.3": float((rr > 0.3).mean())}}
    np.save(os.path.join(A, "tuning_tensor.npy"), T)
    np.save(os.path.join(A, "reliability.npy"), REL)
    np.save(os.path.join(A, "pref_dir.npy"), PD)
    np.save(os.path.join(A, "reg_scores.npy"), scores)
    json.dump(meta, open(os.path.join(A, "extract_meta.json"), "w"), indent=2)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
