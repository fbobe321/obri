#!/usr/bin/env python3
"""EXP-ANAT01 - Reproduce the MICrONS like-to-like wiring rule (token-free tier).

PRD v2.3 Program C (anatomy-to-function). Target published result:
  Ding et al. 2025, Nature, doi:10.1038/s41586-025-08840-3 -- functionally/feature
  similar neurons form MORE / LARGER synapses, CONTROLLING for axon-dendrite
  proximity (ADP).

MANDATE: use ONLY token-free, verified-accessible, CC-BY-4.0 MICrONS data (no CAVE
token). Stream/slice only the justified subset; NO bulk downloads.

WHAT IS AND IS NOT ACHIEVABLE TOKEN-FREE (honest, load-bearing):
  * Functional feature similarity per coregistered neuron: ACHIEVABLE token-free.
    The digital-twin readout-weight embedding (512-d/unit) is public on BossDB
    open-data S3; we fetch only the ~190 justified rows via ranged .npy reads.
  * Pairwise SYNAPSE count / cleft size between the coregistered neurons:
    DATA-BLOCKED token-free. Requires either the 51 GB synapse-graph CSV scan
    (= a bulk download, forbidden here) or targeted CAVE synapse queries (free
    token, a pending owner action). It is NOT fabricated.
  * True ADP (axon-dendrite skeleton proximity / contact area): DATA-BLOCKED
    token-free (needs skeletons/contacts). We use a SOMA-SOMA distance PROXY and
    label it as such; it is NOT the paper's ADP control.

THEREFORE this experiment delivers:
  (A) REAL token-free retrospective_biological_fit: the functional-similarity vs
      soma-distance structure among 190 coregistered neurons (the proximity
      confound axis the wiring rule must be controlled against), plus like-to-like
      at the areal level, plus a REAL partial-correlation (functional similarity vs
      shared-area identity CONTROLLING soma distance) that exercises the exact
      ADP-control estimator on real data.
  (B) synthetic_demonstration: the full like-to-like + ADP-control synapse estimator
      (partial correlation of functional similarity vs synaptic weight controlling
      ADP, with bootstrap CIs) VALIDATED on a synthetic connectome with known
      ground truth -- recovers a positive rule when present, and the ADP control
      correctly NULLS to ~0 when connectivity is pure-proximity (wrong-model /
      preserved-negative test). Ready to run on real synapses the instant the CAVE
      token arrives.

HARD RULE enforced throughout: EM contact count != synaptic weight. Contacts and
functional weight are kept as DISTINCT variables; we never infer exact synaptic
weight from EM contact counts.

Evidence ceiling: retrospective_biological_fit (real part); synthetic_demonstration
(pipeline validation). NOT held-out, NOT causal, NOT cross-session, NOT memory.

Deterministic. Bounded (<12 min, egress < a few MB). No large data committed.
"""
import os, sys, json, time, struct, urllib.request, hashlib
import numpy as np
import pandas as pd
from scipy import stats

SEED = 20261117
rng = np.random.default_rng(SEED)

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.abspath(os.path.join(HERE, "..", "..", ".anat_data"))  # NOT committed
os.makedirs(CACHE, exist_ok=True)

S3 = "https://bossdb-open-data.s3.amazonaws.com/iarpa_microns/minnie"
DT = S3 + "/functional_data/digital_twin_properties/v2"
MAX_FILE_BYTES = 20_000_000          # hard cap: refuse any bulk file (no-bulk-download guard)
MAX_RANGED_ROWS = 2_000              # hard cap on justified ranged .npy rows

PROV = []  # provenance records (PRD section 9): every file touched

def _head_len(url):
    req = urllib.request.Request(url, method="HEAD")
    with urllib.request.urlopen(req, timeout=60) as r:
        cl = r.headers.get("Content-Length")
        return int(cl) if cl is not None else None

def bounded_get(url, dest, label):
    """Download a small token-free static table. REFUSE if it exceeds MAX_FILE_BYTES
    (structural no-bulk-download guard). Cache locally; never commit."""
    full = _head_len(url)
    if full is not None and full > MAX_FILE_BYTES:
        raise RuntimeError(f"REFUSED bulk download ({full} B > cap) for {url}")
    if not os.path.exists(dest):
        req = urllib.request.Request(url, headers={"User-Agent": "obri-anat01/1.0"})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
        if len(data) > MAX_FILE_BYTES:
            raise RuntimeError(f"REFUSED: body {len(data)} B exceeds cap for {url}")
        with open(dest, "wb") as f:
            f.write(data)
    b = os.path.getsize(dest)
    PROV.append({"file": url, "role": label, "bytes_on_disk": b, "full_object_bytes": full,
                 "access": "anonymous BossDB open-data S3 (token-free)", "license": "CC-BY-4.0 (MICrONS)"})
    return dest

def fetch_npy_rows(url, row_indices):
    """Fetch only specified rows from a 2-D <f4 .npy via HTTP range requests.
    Bounded slice -- NEVER downloads the whole object (the readout matrix is 213 MB;
    we transfer < ~0.4 MB)."""
    row_indices = list(row_indices)
    if len(row_indices) > MAX_RANGED_ROWS:
        raise RuntimeError("too many ranged rows requested")
    pre = _ranged(url, 0, 10)
    assert pre[:6] == b"\x93NUMPY", "not a .npy"
    hlen = struct.unpack("<H", pre[8:10])[0]
    header = _ranged(url, 10, hlen).decode("latin1")
    meta = eval(header, {"__builtins__": {}}, {"False": False, "True": True})
    shape = meta["shape"]
    assert meta["descr"] == "<f4" and not meta["fortran_order"]
    ncol = shape[1]
    data_off = 10 + hlen
    stride = ncol * 4
    total = 0
    out = np.full((len(row_indices), ncol), np.nan, dtype=np.float32)
    for k, ri in enumerate(row_indices):
        if ri is None or ri < 0 or ri >= shape[0]:
            continue
        b = _ranged(url, data_off + ri * stride, stride)
        total += len(b)
        out[k] = np.frombuffer(b, dtype="<f4")
    PROV.append({"file": url, "role": "digital-twin readout weights (ranged rows only)",
                 "rows_fetched": int(sum(1 for r in row_indices if r is not None)),
                 "bytes_transferred": int(total), "full_object_bytes": None,
                 "access": "anonymous S3 HTTP range (token-free, bounded slice)", "license": "CC-BY-4.0 (MICrONS)"})
    return out

def _ranged(url, start, length):
    req = urllib.request.Request(url, headers={"Range": f"bytes={start}-{start+length-1}",
                                               "User-Agent": "obri-anat01/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()

# ---------- statistics helpers ----------
def _rank(a):
    return stats.rankdata(a)

def spearman(x, y):
    x, y = np.asarray(x, float), np.asarray(y, float)
    return float(stats.spearmanr(x, y).correlation)

def partial_corr_rank(x, y, z):
    """Rank-based (Spearman) partial correlation of x,y controlling z."""
    rx, ry, rz = _rank(x), _rank(y), _rank(z)
    def pear(a, b):
        return float(np.corrcoef(a, b)[0, 1])
    rxy, rxz, ryz = pear(rx, ry), pear(rx, rz), pear(ry, rz)
    denom = np.sqrt(max(1e-12, (1 - rxz**2) * (1 - ryz**2)))
    return (rxy - rxz * ryz) / denom

def pairwise(values_by_neuron, func):
    """Return per-pair arrays given per-neuron feature; func(i,j)->scalar."""
    n = len(values_by_neuron)
    out = []
    idx = []
    for i in range(n):
        for j in range(i + 1, n):
            out.append(func(i, j))
            idx.append((i, j))
    return np.array(out), idx

# ---------- load REAL token-free data ----------
def load_real():
    coreg = bounded_get(S3 + "/functional_coregistration/func_unit_em_match_release.csv",
                        os.path.join(CACHE, "func_unit_em_match_release.csv"), "coregistration sample (200 pairs)")
    co = pd.read_csv(coreg, header=None,
                     names=["idx", "t", "em_x", "em_y", "em_z", "session", "scan_idx",
                            "unit_id", "nucleus_id", "root_id"])
    assert co["root_id"].astype(str).str.startswith("86469").all(), "root_id sanity"
    an = pd.read_csv(bounded_get(DT + "/anatomy/units.csv", os.path.join(CACHE, "dt_anatomy_units.csv"),
                                 "digital-twin anatomy (soma coords, brain area)"))
    ru = pd.read_csv(bounded_get(DT + "/readout/units.csv", os.path.join(CACHE, "dt_readout_units.csv"),
                                 "digital-twin readout unit index"))
    ori = pd.read_csv(bounded_get(DT + "/ori_dir_tuning/units.csv", os.path.join(CACHE, "dt_ori_units.csv"),
                                  "digital-twin orientation/direction tuning"))
    perf = pd.read_csv(bounded_get(DT + "/performance/units.csv", os.path.join(CACHE, "dt_perf_units.csv"),
                                   "digital-twin model performance (cc_norm)"))
    key = ["session", "scan_idx", "unit_id"]
    ru = ru.reset_index().rename(columns={"index": "row"})
    df = (co.merge(ru, on=key, how="left")
            .merge(an, on=key, how="left")
            .merge(ori, on=key, how="left")
            .merge(perf, on=key, how="left"))
    matched = df[df["row"].notna() & df["unit_x"].notna()].copy().reset_index(drop=True)
    matched["row"] = matched["row"].astype(int)
    # ranged fetch of the 512-d readout embedding for ONLY the matched units
    W = fetch_npy_rows(DT + "/readout/readout_weights.npy", list(matched["row"]))
    return co, df, matched, W

def cosine_sim(a, b):
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))

def analyze_real(matched, W):
    n = len(matched)
    pos = matched[["unit_x", "unit_y", "unit_z"]].to_numpy(float)
    area = matched["brain_area"].to_numpy()
    # functional similarity (cosine of readout embedding) and soma distance per pair
    fsim, idx = pairwise(range(n), lambda i, j: cosine_sim(W[i], W[j]))
    dist, _ = pairwise(range(n), lambda i, j: float(np.linalg.norm(pos[i] - pos[j])))
    same_area, _ = pairwise(range(n), lambda i, j: 1.0 if area[i] == area[j] else 0.0)

    # R1: like-to-like in SPACE -- functional similarity vs soma distance
    r1 = spearman(fsim, dist)
    # R2: within-area vs cross-area functional similarity
    within = fsim[same_area == 1.0]
    cross = fsim[same_area == 0.0]
    r2_diff = float(within.mean() - cross.mean())
    # R3: REAL partial correlation -- functional similarity vs shared-area identity
    #     CONTROLLING soma distance (exercises the ADP-control estimator on real data;
    #     shared-area is a STRUCTURAL-IDENTITY proxy, NOT synaptic connectivity).
    r3_raw = spearman(fsim, same_area)
    r3_partial = partial_corr_rank(fsim, same_area, dist)

    # cluster bootstrap over NEURONS (respects pair dependence)
    def boot_stat(sel):
        Ws = W[sel]; ps = pos[sel]; ar = area[sel]
        fs, _ = pairwise(range(len(sel)), lambda i, j: cosine_sim(Ws[i], Ws[j]))
        ds, _ = pairwise(range(len(sel)), lambda i, j: float(np.linalg.norm(ps[i] - ps[j])))
        sa, _ = pairwise(range(len(sel)), lambda i, j: 1.0 if ar[i] == ar[j] else 0.0)
        # drop degenerate zero-distance pairs from duplicate resampling
        m = ds > 0
        fs, ds, sa = fs[m], ds[m], sa[m]
        if sa.sum() < 3 or (1 - sa).sum() < 3:
            return None
        return (spearman(fs, ds),
                float(fs[sa == 1].mean() - fs[sa == 0].mean()),
                partial_corr_rank(fs, sa, ds))
    B = 500
    b1, b2, b3 = [], [], []
    for _ in range(B):
        sel = rng.integers(0, n, size=n)
        st = boot_stat(sel)
        if st is None:
            continue
        b1.append(st[0]); b2.append(st[1]); b3.append(st[2])
    def ci(a):
        a = np.array(a)
        return [float(np.percentile(a, 2.5)), float(np.percentile(a, 97.5))]
    return {
        "n_coregistered_matched": int(n),
        "n_pairs": int(len(fsim)),
        "R1_funcsim_vs_somadist_spearman": {"estimate": r1, "ci95": ci(b1),
            "interpretation": "negative => functionally similar neurons sit closer (the proximity confound the wiring rule must control for)"},
        "R2_within_minus_cross_area_funcsim": {"estimate": r2_diff, "ci95": ci(b2),
            "mann_whitney_p": float(stats.mannwhitneyu(within, cross, alternative="greater").pvalue)},
        "R3_funcsim_vs_sharedarea_controlling_somadist": {
            "raw_spearman": r3_raw, "partial_controlling_distance": r3_partial, "ci95_partial": ci(b3),
            "note": "shared-area is a STRUCTURAL-IDENTITY proxy, NOT synaptic connectivity; demonstrates the ADP-control estimator on real token-free data"},
    }

# ---------- synthetic validation of the SYNAPSE like-to-like estimator ----------
def like_to_like_estimator(func_sim, syn_weight, adp):
    """The deliverable estimator for the real CAVE-token run: partial (rank)
    correlation of functional similarity vs SYNAPTIC WEIGHT controlling ADP.
    NOTE: syn_weight and func_sim are DISTINCT inputs; EM contact count is never
    mapped to synaptic weight here."""
    raw = spearman(func_sim, syn_weight)
    partial = partial_corr_rank(func_sim, syn_weight, adp)
    return raw, partial

def synth_validation():
    g = np.random.default_rng(SEED + 1)
    N = 220
    emb = g.standard_normal((N, 8))                     # functional embedding
    posn = g.uniform(0, 400, size=(N, 3))               # soma positions
    # enumerate pairs
    pairs = [(i, j) for i in range(N) for j in range(i + 1, N)]
    fs = np.array([cosine_sim(emb[i], emb[j]) for i, j in pairs])
    adp = np.array([np.linalg.norm(posn[i] - posn[j]) for i, j in pairs])   # proximity (small=close)
    prox = 1.0 / (1.0 + adp / 100.0)                    # closeness in [0,1]

    def run(case):
        if case == "like_to_like":   # synapses depend on BOTH proximity AND functional similarity
            lam = 3.0 * prox + 1.6 * (fs - fs.mean()) + g.normal(0, 0.15, len(pairs))
        elif case == "adp_only":     # synapses depend ONLY on proximity (no functional specificity)
            lam = 3.0 * prox + g.normal(0, 0.15, len(pairs))
        lam = np.clip(lam, 0, None)
        syn_contacts = g.poisson(lam)                   # EM CONTACT COUNT (distinct from weight)
        syn_weight = syn_contacts + g.normal(0, 0.5, len(pairs))  # a *separate* structural weight proxy
        raw, partial = like_to_like_estimator(fs, syn_weight, adp)
        # bootstrap CI over pairs (synthetic; real run uses neuron cluster bootstrap)
        bs = []
        for _ in range(400):
            s = g.integers(0, len(pairs), len(pairs))
            bs.append(partial_corr_rank(fs[s], syn_weight[s], adp[s]))
        return {"raw_spearman_funcsim_syn": float(raw),
                "partial_controlling_ADP": float(partial),
                "ci95_partial": [float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))]}

    a = run("like_to_like")
    b = run("adp_only")
    a["detects_like_to_like_beyond_ADP"] = bool(a["ci95_partial"][0] > 0)
    b["correctly_nulls_when_pure_ADP"] = bool(b["ci95_partial"][0] <= 0 <= b["ci95_partial"][1])
    return {
        "estimator": "partial Spearman(functional_similarity, synaptic_weight | ADP) with bootstrap CI",
        "hard_rule_enforced": "EM contact count and synaptic weight are DISTINCT variables; contacts never mapped to exact weight",
        "case_like_to_like_present": a,
        "case_pure_ADP_control": b,
        "pipeline_valid": bool(a["detects_like_to_like_beyond_ADP"] and b["correctly_nulls_when_pure_ADP"]),
    }

def main():
    t0 = time.time()
    co, df, matched, W = load_real()
    real = analyze_real(matched, W)
    synth = synth_validation()
    result = {
        "experiment": "EXP-ANAT01",
        "title": "Reproduce the MICrONS like-to-like wiring rule (token-free tier)",
        "date": "2026-11-17",
        "agent": "OBRI Agent D (modeling)",
        "prd": "v2.3 Program C; milestone M2 (published-baseline reproduction)",
        "published_target": {"paper": "Ding et al. 2025, Nature",
                              "doi": "10.1038/s41586-025-08840-3",
                              "claim": "feature-similar neurons form more/larger synapses, controlling for axon-dendrite proximity (ADP)"},
        "data_access": "token-free, CC-BY-4.0 MICrONS (BossDB open-data S3); no CAVE token; no bulk download",
        "seed": SEED,
        "coregistration": {"total_release_rows": int(len(co)),
                           "matched_to_digital_twin_units": int(len(matched)),
                           "unmatched": int(len(co) - len(matched)),
                           "match_note": "join on (session,scan_idx,unit_id); 10/200 units absent from the digital-twin v2 export"},
        "REAL_token_free_result": {
            "evidence_class": "retrospective_biological_fit",
            "what_it_is": "functional-similarity structure of coregistered neurons vs soma proximity and areal identity (the proximity/ADP confound axis of the wiring rule)",
            **real},
        "SYNAPSE_rule_status_token_free": {
            "status": "DATA-BLOCKED (not fabricated)",
            "reason": "pairwise synapse count/cleft-size between the coregistered neurons needs the 51 GB synapse-graph scan (a bulk download, forbidden) or targeted CAVE synapse queries (free token, pending owner action)",
            "true_ADP_status": "DATA-BLOCKED token-free (needs skeleton/contact geometry); soma-soma distance used as a labeled PROXY only"},
        "PIPELINE_validation_synthetic": {
            "evidence_class": "synthetic_demonstration",
            "purpose": "validate the like-to-like + ADP-control synapse estimator and the ADP control's correctness before the real token run",
            **synth},
        "evidence_ceiling": "retrospective_biological_fit (real); synthetic_demonstration (pipeline). NOT held-out, NOT causal, NOT cross-session, NOT memory.",
        "what_full_CAVE_token_run_adds": "coregistration_manual_v4 (13,952 excitatory) + CAVE synapse table + digital_twin_properties_bcm_coreg_v4 -> real pairwise synapse weight + (with skeletons) true ADP -> run like_to_like_estimator on biology for a true retrospective_biological_fit of the published rule.",
        "safeguards": ["EM contact count != synaptic weight (enforced)",
                       "single volume / single animal -> no cross-session / causal / memory claim",
                       "no bulk data downloaded (20 MB file cap + ranged .npy slice); no large data committed"],
        "provenance": PROV,
        "runtime_sec": round(time.time() - t0, 2),
    }
    out = os.path.join(HERE, "result_anat01.json")
    with open(out, "w") as f:
        json.dump(result, f, indent=2)
    print(json.dumps({k: result[k] for k in ["coregistration", "REAL_token_free_result",
                                              "SYNAPSE_rule_status_token_free",
                                              "PIPELINE_validation_synthetic", "runtime_sec"]}, indent=2))
    print("wrote", out)

if __name__ == "__main__":
    main()
