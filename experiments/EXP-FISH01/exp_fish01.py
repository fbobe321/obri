#!/usr/bin/env python3
"""
EXP-FISH01 - Fish1.5 same-animal structure->function on the bounded 301-neuron
hindbrain evidence-accumulation circuit (PRD_CAUSAL_TWIN Flagship B).

Question: does REAL same-animal proofread CONNECTIVITY improve prediction of
WITHHELD biological RESPONSES beyond strong non-connectomic baselines?
Fish1.5 is OBSERVATIONAL -> held-out RESPONSES/neurons, NOT held-out causal
interventions (contrast Flagship A). State this everywhere.

Pipeline (all via BOUNDED HTTP range-reads of OPEN Zenodo 19231045 + the GitHub
identity table; NO bulk download of any file; NO CAVE/auth volume):
  STEP 0  REGISTRATION-RELIABILITY GATE (hard, first): per-cell functional-ROI
          -> EM-soma residual + match ambiguity + unambiguous-match fraction.
  STEP 1  (if gate passes) Gate-4 class x class connectivity reproduction, then
          the held-out-RESPONSE prediction test: real connectivity vs
          class-matched-null / weight-null / population-average baselines.

The gate is enforced: if it does not pass, the prediction test is recorded as
EXPLORATORY/gate-blocked (claim_accepted=False), never as an accepted claim.

Deterministic (seed 0). Writes result_fish01.json next to this file.
Intermediate bounded reads are cached under CACHE_DIR to make re-runs cheap; the
cache is NEVER committed (see data-manifests/fish15_zenodo19231045.yaml).

Run: .venv/bin/python experiments/EXP-FISH01/exp_fish01.py
"""
import os, re, io, json, time, struct, zlib, urllib.request
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.environ.get("FISH01_CACHE", "/tmp/fish01_cache")
os.makedirs(CACHE, exist_ok=True)
REC = "https://zenodo.org/api/records/19231045"
IDTABLE = ("https://raw.githubusercontent.com/jboulanger91/Zebrafish_CLEM/main/"
           "1.%20Downloading_neuronal_morphologies_and_metadata/all_reconstructed_neurons.csv")
STIMS = ["left_dots", "right_dots", "left_sine", "right_sine"]
# dt=0.5s, 160 samples (=80s); baseline window [10,20]s, stimulus ON ~20-60s.
WIN = slice(40, 120)              # 20-60 s response window
CENTROID_BUDGET_S = float(os.environ.get("FISH01_CENTROID_BUDGET_S", "90"))
RNG = np.random.default_rng(0)


# ---------------------------------------------------------------- bounded I/O
def _get(url, timeout=60):
    return urllib.request.urlopen(url, timeout=timeout).read()


def rng_read(url, a, b, tries=4):
    for _ in range(tries):
        try:
            req = urllib.request.Request(url, headers={"Range": f"bytes={a}-{b}"})
            return urllib.request.urlopen(req, timeout=60).read()
        except Exception:
            time.sleep(0.4)
    raise RuntimeError(f"range read failed {a}-{b}")


def zenodo_files():
    rec = json.loads(_get(REC))
    return {f["key"]: f["links"]["self"] for f in rec["files"]}, \
           {f["key"]: f["size"] for f in rec["files"]}


def parse_zip64_central_dir(zurl, size):
    """Return {member_name: (comp, csize, usize, local_header_off)} w/o download."""
    tail = rng_read(zurl, size - 65557, size - 1)
    z64 = tail.rfind(b"PK\x06\x06")
    cd_size = struct.unpack("<Q", tail[z64 + 40:z64 + 48])[0]
    cd_off = struct.unpack("<Q", tail[z64 + 48:z64 + 56])[0]
    cd = rng_read(zurl, cd_off, cd_off + cd_size - 1)
    ents, i = {}, 0
    while i < len(cd) - 4 and cd[i:i + 4] == b"PK\x01\x02":
        comp = struct.unpack("<H", cd[i + 10:i + 12])[0]
        csize = struct.unpack("<I", cd[i + 20:i + 24])[0]
        usize = struct.unpack("<I", cd[i + 24:i + 28])[0]
        nlen = struct.unpack("<H", cd[i + 28:i + 30])[0]
        elen = struct.unpack("<H", cd[i + 30:i + 32])[0]
        clen = struct.unpack("<H", cd[i + 32:i + 34])[0]
        lho = struct.unpack("<I", cd[i + 42:i + 46])[0]
        name = cd[i + 46:i + 46 + nlen].decode("utf-8", "replace")
        extra = cd[i + 46 + nlen:i + 46 + nlen + elen]
        if lho == 0xFFFFFFFF or csize == 0xFFFFFFFF or usize == 0xFFFFFFFF:
            j = 0
            while j < len(extra) - 4:
                hid, dsz = struct.unpack("<HH", extra[j:j + 4]); val = extra[j + 4:j + 4 + dsz]; k = 0
                if hid == 1:
                    if usize == 0xFFFFFFFF: usize = struct.unpack("<Q", val[k:k + 8])[0]; k += 8
                    if csize == 0xFFFFFFFF: csize = struct.unpack("<Q", val[k:k + 8])[0]; k += 8
                    if lho == 0xFFFFFFFF: lho = struct.unpack("<Q", val[k:k + 8])[0]; k += 8
                j += 4 + dsz
        ents[name] = (comp, csize, usize, lho)
        i += 46 + nlen + elen + clen
    return ents


def member_bytes(zurl, ent, maxc=None, inflate_to=1 << 22):
    comp, csize, usize, lho = ent
    lh = rng_read(zurl, lho, lho + 29)
    lnlen = struct.unpack("<H", lh[26:28])[0]; lelen = struct.unpack("<H", lh[28:30])[0]
    off = lho + 30 + lnlen + lelen
    nread = csize if maxc is None else min(csize, maxc)
    blob = rng_read(zurl, off, off + nread - 1)
    if comp == 8:
        if maxc is None:
            return zlib.decompress(blob, -15)
        return zlib.decompressobj(-15).decompress(blob, inflate_to)  # partial ok
    return blob[:nread]


# ------------------------------------------------------------ data extraction
def load_identity_table():
    p = os.path.join(CACHE, "arn.csv")
    if not os.path.exists(p):
        open(p, "wb").write(_get(IDTABLE))
    import csv
    return list(csv.DictReader(open(p)))


def _real(ents, suffix):
    return [k for k in ents if k.endswith(suffix)
            and not k.startswith("__MACOSX") and "/._" not in k]


def extract_cells(zurl, ents):
    """301 circuit cells: soma node + metadata (ids, functional_id, class labels)
    + presynaptic partner list, all from the SWC header (partial inflate)."""
    cache = os.path.join(CACHE, "cells.json")
    cells = json.load(open(cache)) if os.path.exists(cache) else {}
    swcs = _real(ents, ".swc")
    circuit = [re.search(r"clem_zfish1_(?:cell|axon)_(\d+)", k).group(1)
               for k in _real(ents, "presynapses_mapped.csv")]
    for cid in circuit:
        if cid in cells and cells[cid].get("soma"):
            continue
        cand = [k for k in swcs if f"_{cid}/" in k and k.rstrip().endswith(f"_{cid}.swc")] \
            or [k for k in swcs if cid in k]
        if not cand:
            cells[cid] = {"err": "noswc"}; continue
        txt = member_bytes(zurl, ents[sorted(cand, key=len)[0]], maxc=70000).decode("utf-8", "replace")
        lines = txt.splitlines()
        ml = next((l for l in lines if l.startswith("# Metadata:")), "")
        fid = re.search(r"'functional_id'\s*:\s*'([^']*)'", ml)
        fid = fid.group(1) if fid else None
        labs = re.search(r"'cell_type_labels'\s*:\s*\[([^\]]*)\]", ml)
        labs = [x.strip().strip("'\"") for x in labs.group(1).split(",")] if labs else []
        ids = {}
        for key in ["cell_name", "nucleus_id", "soma_id", "axon_id", "dendrites_id"]:
            mm = re.search(key + r"'\s*:\s*'?(\d+)", ml); ids[key] = mm.group(1) if mm else None
        pres = re.search(r"'presynapses'\s*:\s*(\[\[.*?\]\])\s*,\s*'postsynapses'", ml, re.S)
        presyn = [[int(a), int(b)] for a, b in re.findall(r"\[(\d+),\s*(\d+)\]", pres.group(1))] if pres else []
        node = next((l for l in lines if l.strip() and not l.startswith("#")), None)
        soma = None
        if node:
            p = node.split()
            if len(p) >= 7:
                soma = [float(p[2]), float(p[3]), float(p[4]), int(p[1])]
        cells[cid] = {"swc": sorted(cand, key=len)[0].split("/")[-1], "functional_id": fid,
                      "labels": labs, "ids": ids, "soma": soma,
                      "n_presyn": len(presyn), "presyn": presyn}
    json.dump(cells, open(cache, "w"))
    return cells


def extract_dff(zurl, ents):
    """97 per-cell dynamics.hdf5 (~41KB each): mean dF/F per stimulus."""
    import h5py
    cache = os.path.join(CACHE, "dff.json")
    out = json.load(open(cache)) if os.path.exists(cache) else {}
    dyn = {re.search(r"clem_zfish1_cell_(\d+)", k).group(1): k
           for k in _real(ents, "_dynamics.hdf5") if "cell_" in k}
    for cid, nm in dyn.items():
        if cid in out:
            continue
        try:
            hf = h5py.File(io.BytesIO(member_bytes(zurl, ents[nm])), "r")["dF_F"]
            out[cid] = {("mean_" + s): np.array(hf["mean_" + s]).tolist() for s in STIMS}
        except Exception as e:
            out[cid] = {"err": str(e)}
    json.dump(out, open(cache, "w"))
    return out


def extract_centroids(func_url, fids, budget_s):
    """ANTs-registered functional centroids by DIRECT path neuron_<fid> (no group
    enumeration - the 15,017-group root cannot be listed under a bounded budget).
    Scattered 4-float reads are ~15-30s each -> collect a time-boxed SUBSAMPLE."""
    import fsspec, h5py
    cache = os.path.join(CACHE, "func_centroids.jsonl")
    have = {}
    if os.path.exists(cache):
        for l in open(cache):
            j = json.loads(l)
            if "reg" in j:
                have[j["fid"]] = j
    if have:
        return list(have.values())
    fs = fsspec.filesystem("blockcache", target_protocol="http",
                           block_size=8 * 1024 * 1024,
                           cache_storage=os.path.join(CACHE, "h5blocks"))
    h = h5py.File(fs.open(func_url), "r")
    deadline = time.time() + budget_s
    out, fo = [], open(cache, "a")
    for fid in sorted(fids):
        if time.time() > deadline:
            break
        try:
            g = h[f"neuron_{fid}"]
            rec = {"fid": fid,
                   "reg": np.array(g["unit_centroid_ants_registered"]).tolist(),
                   "raw": np.array(g["unit_centroid"]).tolist()}
            out.append(rec); fo.write(json.dumps(rec) + "\n"); fo.flush()
        except Exception:
            pass
    fo.close()
    return out


# ------------------------------------------------------------------- analyses
def umeyama(X, Y):
    """Least-squares similarity (scale,rot,trans) mapping X->Y."""
    mx, my = X.mean(0), Y.mean(0); Xc, Yc = X - mx, Y - my
    U, D, Vt = np.linalg.svd(Yc.T @ Xc / len(X)); R = U @ Vt
    if np.linalg.det(R) < 0:
        U[:, -1] *= -1; R = U @ Vt
    c = np.trace(np.diag(D)) / ((Xc ** 2).sum() / len(X))
    return c, R, my - c * R @ mx


def registration_gate(cells, centroids):
    from scipy.spatial import cKDTree
    soma_all = np.array([c["soma"][:3] for c in cells.values() if c.get("soma")])
    fid2soma = {int(c["functional_id"]): np.array(c["soma"][:3])
                for c in cells.values()
                if (c.get("functional_id") or "").isdigit() and c.get("soma")}
    pairs = [(e["fid"], np.array(e["reg"][:3])) for e in centroids if e["fid"] in fid2soma]
    P = np.array([p[1] for p in pairs]); Q = np.array([fid2soma[p[0]] for p in pairs])
    c, R, t = umeyama(P, Q)                       # align frames (surrogate for ANTs warp)
    Pa = (c * (R @ P.T)).T + t
    tree = cKDTree(soma_all)
    res, nearest_ok, unamb, rows = [], 0, 0, []
    for k, (fid, _) in enumerate(pairs):
        assigned = fid2soma[fid]; d_assigned = float(np.linalg.norm(Pa[k] - assigned))
        dd, ii = tree.query(Pa[k], k=3)
        ai = int(np.argmin(np.linalg.norm(soma_all - assigned, axis=1)))
        nc = int(ii[0] == ai); nearest_ok += nc
        d_other = dd[1] if ii[0] == ai else dd[0]
        uh = int(nc and d_assigned < 0.5 * d_other); unamb += uh
        res.append(d_assigned); rows.append([fid, round(d_assigned, 2), round(float(d_other), 2), bool(nc), bool(uh)])
    res = np.array(res)
    nn = tree.query(soma_all, k=2)[0][:, 1]
    n = len(res)
    frac = unamb / n if n else 0.0
    passed = (n >= 20) and (frac >= 0.6)          # "solid majority unambiguous"
    return {
        "n_centroids_measured": n, "scale": float(c),
        "aligned_residual_um_median": float(np.median(res)) if n else None,
        "aligned_residual_um": [round(float(x), 3) for x in res],
        "inter_soma_NN_spacing_um_median": float(np.median(nn)),
        "residual_over_spacing": float(np.median(res) / np.median(nn)) if n else None,
        "nearest_equals_assigned": f"{nearest_ok}/{n}",
        "unambiguous_fraction_strict": frac,
        "unambiguous_criterion": "assigned soma spatially-nearest AND residual < 0.5 x next-soma distance",
        "per_cell": rows,
        "gate_passed": bool(passed),
        "verdict": ("PASS" if passed else
                    "BORDERLINE/UNDER-IDENTIFIED - residual ~ inter-soma spacing and/or "
                    "subsample < 20; single-cell structure->function NOT independently "
                    "verifiable-as-unambiguous within the bounded budget -> prediction "
                    "test is EXPLORATORY/gate-blocked, not an accepted claim."),
    }


def id_lookup(cells):
    m = {}
    for cid, c in cells.items():
        for v in (c.get("ids") or {}).values():
            if v:
                m[v] = cid
        m[cid] = cid
    return m


def directed_counts(cells):
    from collections import defaultdict
    id2cid = id_lookup(cells); C = defaultdict(int)
    for cid, c in cells.items():
        for p, _sz in c.get("presyn", []):
            t = id2cid.get(str(p))
            if t and t != cid:
                C[(cid, t)] += 1
    return C


def gate4_matrix(cells, C):
    func = {cid: ((c.get("labels") or ["", "", ""])[0]) for cid, c in cells.items()}
    ei = {cid: ((c.get("labels") or ["", "", ""])[1] if len(c.get("labels") or []) > 1 else "") for cid, c in cells.items()}
    proj = {cid: ((c.get("labels") or ["", "", ""])[2] if len(c.get("labels") or []) > 2 else "") for cid, c in cells.items()}
    classes = ["motion_integrator", "slow_motion_integrator", "motion_onset", "off-response"]
    mat = np.zeros((4, 4))
    for (i, j), n in C.items():
        if func.get(i) in classes and func.get(j) in classes:
            mat[classes.index(func[i]), classes.index(func[j])] += n
    g = lambda pred: sum(n for (i, j), n in C.items() if pred(i, j))
    return {
        "directed_in_circuit_edges": len(C), "total_synapses_on_edges": sum(C.values()),
        "classes": classes, "class_x_class_count": mat.astype(int).tolist(),
        "into_MI_excitatory": g(lambda i, j: func.get(j) == "motion_integrator" and ei.get(i) == "excitatory"),
        "into_MI_inhibitory": g(lambda i, j: func.get(j) == "motion_integrator" and ei.get(i) == "inhibitory"),
        "inhibitory_contralateral": g(lambda i, j: ei.get(i) == "inhibitory" and proj.get(i) == "contralateral"),
        "inhibitory_ipsilateral": g(lambda i, j: ei.get(i) == "inhibitory" and proj.get(i) == "ipsilateral"),
        "recurrent_excitation_MI_MI": g(lambda i, j: func.get(i) == "motion_integrator"
                                        and func.get(j) == "motion_integrator" and ei.get(i) == "excitatory"),
    }


def prediction_test(cells, dff, C):
    """Leave-one-neuron-out: predict a held-out imaged neuron's 4-stim amplitude
    vector from its IMAGED presynaptic partners (synapse-count weighted). Held-out
    neuron never used in its own prediction; window fixed a priori; no trained
    global params. Baselines at equal budget: population-average, class-matched
    null (inputs replaced by same-class imaged cells), weight-shuffle null."""
    from collections import defaultdict
    amp = {}
    for cid in dff:
        if "mean_left_dots" not in dff.get(cid, {}) or cid not in cells:
            continue
        v = np.array([np.nanmean(np.array(dff[cid]["mean_" + s])[WIN]) for s in STIMS])
        if np.all(np.isfinite(v)):
            amp[cid] = v
    imaged = list(amp)
    imset = set(imaged)
    inputs = defaultdict(list)
    for (i, j), w in C.items():
        if i in imset and j in imset:
            inputs[j].append((i, w))
    testable = [j for j in imaged if inputs[j]]
    cls = lambda cid: (cells[cid].get("labels") or ["", "", ""])[0]
    by_class = defaultdict(list)
    for cid in imaged:
        by_class[cls(cid)].append(cid)

    def predict(j, edges):
        num, den = np.zeros(4), 0.0
        for i, w in edges:
            num += w * amp[i]; den += w
        return num / den if den > 0 else None

    def pooled_r(edge_fn):
        P, M = [], []
        for j in testable:
            pr = predict(j, edge_fn(j))
            if pr is not None:
                P.append(pr); M.append(amp[j])
        P, M = np.array(P), np.array(M)
        return np.corrcoef(P.ravel(), M.ravel())[0, 1], P, M

    r_real, P, M = pooled_r(lambda j: inputs[j])
    # bootstrap CI over neurons
    idx = np.arange(len(P)); boot = []
    for _ in range(2000):
        s = RNG.choice(idx, len(idx), replace=True)
        boot.append(np.corrcoef(P[s].ravel(), M[s].ravel())[0, 1])
    ci = np.percentile(boot, [2.5, 97.5])
    # population-average baseline
    Pp = np.array([np.mean([amp[i] for i in imaged if i != j], axis=0) for j in testable])
    Mp = np.array([amp[j] for j in testable])
    r_pop = np.corrcoef(Pp.ravel(), Mp.ravel())[0, 1]
    # class-matched null
    def cm(j):
        out = []
        for i, w in inputs[j]:
            pool = [x for x in by_class[cls(i)] if x != j]
            if pool:
                out.append((RNG.choice(pool), w))
        return out
    cmnull = np.array([pooled_r(cm)[0] for _ in range(300)])
    # weight-shuffle null
    def wsh(j):
        ins = inputs[j]; ws = [w for _, w in ins]; RNG.shuffle(ws)
        return [(i, ws[k]) for k, (i, _) in enumerate(ins)]
    wnull = np.array([pooled_r(wsh)[0] for _ in range(300)])
    return {
        "n_imaged": len(imaged), "n_testable_with_imaged_input": len(testable),
        "metric": "pooled Pearson r across (neuron x stimulus), bootstrap 95% CI over neurons",
        "real_connectivity_r": float(r_real), "real_ci": [float(ci[0]), float(ci[1])],
        "population_average_r": float(r_pop),
        "class_matched_null_r_median": float(np.median(cmnull)),
        "class_matched_null_95ci": [float(np.percentile(cmnull, 2.5)), float(np.percentile(cmnull, 97.5))],
        "weight_shuffle_null_r_median": float(np.median(wnull)),
        "p_class_null_ge_real": float(np.mean(cmnull >= r_real)),
        "beats_baselines": bool(r_real > np.percentile(cmnull, 97.5) and r_real > r_pop),
    }


def main():
    urls, sizes = zenodo_files()
    zurl = urls["traced_axons_neurons.zip"]
    ents_cache = os.path.join(CACHE, "zipents.json")
    if os.path.exists(ents_cache):
        ents = json.load(open(ents_cache))
    else:
        ents = parse_zip64_central_dir(zurl, sizes["traced_axons_neurons.zip"])
        json.dump(ents, open(ents_cache, "w"))

    rows = load_identity_table()
    fids = [int(r["functional_id"]) for r in rows if r["functional_id"].strip().isdigit()]
    cells = extract_cells(zurl, ents)
    dff = extract_dff(zurl, ents)
    centroids = extract_centroids(urls["clem_zfish1_functional_data.h5"], fids, CENTROID_BUDGET_S)

    gate = registration_gate(cells, centroids)
    C = directed_counts(cells)
    g4 = gate4_matrix(cells, C)                 # registration-independent reproduction
    pred = prediction_test(cells, dff, C)
    pred["status"] = "ACCEPTED" if gate["gate_passed"] else "EXPLORATORY_GATE_BLOCKED"
    pred["claim_accepted"] = bool(gate["gate_passed"])

    result = {
        "experiment": "EXP-FISH01", "prd": "PRD_CAUSAL_TWIN Flagship B",
        "design_axis": "HELD-OUT RESPONSES/neurons (OBSERVATIONAL) - NOT held-out causal interventions",
        "counts": {"identity_rows": len(rows), "matched_imaged": 97,
                   "em_somata": sum(1 for c in cells.values() if c.get("soma")),
                   "dff_cells": sum(1 for v in dff.values() if "mean_left_dots" in v),
                   "functional_centroids_read": gate["n_centroids_measured"]},
        "STEP0_registration_gate": gate,
        "STEP1_gate4_reproduction": g4,
        "STEP1_prediction_test": pred,
        "honesty": {
            "evidence_ceiling": "held_out_biological_prediction (same-animal); NOT reached if gate-blocked",
            "not": "NOT causal (observational); NOT memory/identity; NOT synaptic-weight recovery "
                   "(synapses PREDICTED, size!=weight); NOT mind-upload; calcium!=spikes; fit!=function",
            "same_animal": "clem_zfish1; class-matched shuffle is the LABELED generic comparison; "
                           "no generic connectome substituted as real",
            "different_fish": "independent whole-brain EM (biorxiv 2025.06.12.659365) is a DIFFERENT fish",
        },
        "provenance": {"zenodo": "10.5281/zenodo.19231045", "license": "CC-BY-4.0",
                       "no_bulk_download": True, "no_large_data_committed": True,
                       "cave_auth_volume_used": False, "no_pii": "fish"},
    }
    out = os.path.join(HERE, "result_fish01.json")
    json.dump(result, open(out, "w"), indent=2)
    print("gate_passed:", gate["gate_passed"], "| unambiguous_frac:", gate["unambiguous_fraction_strict"])
    print("prediction:", pred["status"], "real r=%.3f" % pred["real_connectivity_r"],
          "class-null median=%.3f" % pred["class_matched_null_r_median"])
    print("wrote", out)


if __name__ == "__main__":
    main()
