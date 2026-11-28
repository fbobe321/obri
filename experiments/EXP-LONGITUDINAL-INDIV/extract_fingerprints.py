#!/usr/bin/env python
"""EXP-LONGITUDINAL-INDIV: feasibility + fingerprint extraction.

DANDI:001868 sub-ICMS43 longitudinal 2P calcium during ICMS learning.
Extracts each tracked cell's binary ICMS-activation fingerprint (activation
across current_uA x stim_channel conditions) per session, aligns conditions
across sessions by (current_uA, stim_channel) label, and writes a feasibility
report + the usable fingerprint tensors.

Run with the env that has h5py+numpy:  .venv/bin/python
Raw data is gitignored; this script regenerates all derived artifacts.
"""
import h5py, numpy as np, glob, os, json, sys
from collections import Counter

DATA = "${OBRI_DATA_DIR}/dandi/001868/sub-ICMS43"
OUT  = os.path.join(os.path.dirname(__file__), "artifacts")
os.makedirs(OUT, exist_ok=True)


def load_session(fp):
    f = h5py.File(fp, "r")
    ps = f["processing"]["ophys"]["ImageSegmentation_ControlSurvey"]["PlaneSegmentation_ControlSurvey"]
    act = ps["activation"][:]                 # (n_roi, n_cond) uint8 binary
    src = ps["roi_id_source"][:].astype(int)  # cross-session tracking id
    sc = f["processing"]["ophys"]["stimulus_conditions"]
    cur = sc["current_uA"][:]
    ch = [c.decode() if isinstance(c, bytes) else str(c) for c in sc["stim_channel"][:]]
    labels = [(float(a), str(b)) for a, b in zip(cur, ch)]  # condition labels
    f.close()
    return act, src, labels


def main():
    files = sorted(glob.glob(os.path.join(DATA, "*_ophys.nwb")))
    ses_names = [os.path.basename(fp).split("ses-")[1].split("_")[0] for fp in files]
    data = {s: load_session(fp) for s, fp in zip(ses_names, files)}
    keys = sorted(data)

    report = {"dataset": "DANDI:001868 sub-ICMS43", "sessions": keys,
              "per_session": {}, "notes": []}

    # tracked cells across ALL sessions
    tracked = set.intersection(*[set(data[k][1].tolist()) for k in keys])
    tracked = sorted(tracked)
    report["n_tracked_all_sessions"] = len(tracked)

    for k in keys:
        act, src, labels = data[k]
        report["per_session"][k] = {
            "n_roi": int(act.shape[0]), "n_conditions": int(act.shape[1]),
            "binary": bool(set(np.unique(act).tolist()) <= {0, 1}),
            "channels": sorted({c for _, c in labels}, key=lambda x: int(x)),
            "currents": sorted({a for a, _ in labels}),
            "mean_activation_rate": float(act.mean()),
        }

    # condition drift: pairwise common (current,channel) counts
    condset = {k: set(data[k][2]) for k in keys}
    overlap = {k: {j: len(condset[k] & condset[j]) for j in keys} for k in keys}
    report["condition_overlap_matrix"] = overlap
    report["n_common_conditions_all8"] = len(set.intersection(*condset.values()))

    # ---- CLEAN BLOCK: contiguous sessions sharing all 28 conditions ----
    # identify the maximal early contiguous run with identical full condition set
    block = []
    base = condset[keys[0]]
    for k in keys:
        if condset[k] == base:
            block.append(k)
        else:
            break
    cond_block = sorted(set.intersection(*[condset[k] for k in block]))
    report["clean_block"] = {"sessions": block, "n_conditions": len(cond_block),
                             "conditions": [list(c) for c in cond_block]}

    def fp_matrix(sess, conds):
        act, src, labels = data[sess]
        idx = {int(s): i for i, s in enumerate(src)}
        col = [labels.index(c) for c in conds]
        return np.array([act[idx[c]][col] for c in tracked])

    B = np.stack([fp_matrix(s, cond_block) for s in block])  # (nses, 250, ncond)
    report["clean_block"]["active_conds_per_cell_per_session"] = B.sum(2).mean(1).round(3).tolist()
    report["clean_block"]["cells_ever_active"] = int((B.sum(0).sum(1) > 0).sum())
    uniq = []
    for i, s in enumerate(block):
        rows = [tuple(r) for r in B[i]]
        uniq.append({"session": s, "unique_fingerprints": len(set(rows)),
                     "nonzero_cells": int(sum(any(r) for r in rows)),
                     "all_zero_cells": rows.count(tuple([0] * len(cond_block)))})
    report["clean_block"]["distinctiveness"] = uniq

    # ---- reduced fingerprint across sessions 1-7 (drop last, zero-overlap) ----
    sess7 = keys[:7]
    cond7 = sorted(set.intersection(*[condset[k] for k in sess7]))
    report["reduced_sess7"] = {"sessions": sess7, "n_conditions": len(cond7),
                               "conditions": [list(c) for c in cond7]}
    if cond7:
        R = np.stack([fp_matrix(s, cond7) for s in sess7])
        report["reduced_sess7"]["active_conds_per_cell_per_session"] = R.sum(2).mean(1).round(3).tolist()
        np.save(os.path.join(OUT, "fp_reduced_sess7.npy"), R)

    report["notes"] = [
        "activation is BINARY (0/1): cell activated by ICMS condition or not; NOT graded dF/F.",
        "250 cells tracked across all 8 sessions via roi_id_source.",
        "STIM CHANNELS DRIFT across sessions: experimenters changed stimulated electrodes over the learning course.",
        "0 conditions common to all 8 sessions; first vs last session share ZERO conditions -> full 7-week fixed-condition fingerprint impossible.",
        "Clean usable window = contiguous early block with identical 28-condition set.",
        "Fingerprints are sparse (~2-3 active of 28) -> many cells share identical fingerprints (ties); low per-cell information ceiling; tie-aware scoring required.",
    ]

    np.save(os.path.join(OUT, "fp_clean_block.npy"), B)
    np.save(os.path.join(OUT, "tracked_ids.npy"), np.array(tracked))
    json.dump(report, open(os.path.join(OUT, "feasibility_report.json"), "w"), indent=2)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
