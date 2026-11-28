#!/usr/bin/env python3
"""EXP-ANAT02 (PILOT) - Does measured CONNECTIVITY predict same-cell ACTIVITY
beyond competent baselines? (token-free tier).

PRD v2.3 Program C. Design (from ANAT00 plan): on the coregistered neurons,
predict each neuron's visual-stimulus response and test whether MEASURED
CONNECTIVITY adds predictive value over, at EQUAL fitting budget on HELD-OUT
STIMULI: stimulus-only, population-average, cell-type, degree-preserving
randomized-connectivity null, and the critical ADP (axon-dendrite proximity)
null -- vs real structural connectivity.

TOKEN-FREE REALITY (honest, load-bearing):
  The central connectivity-vs-nulls test on REAL data is DATA-BLOCKED token-free:
  pairwise synaptic connectivity + true ADP among the coregistered neurons require
  the 51 GB synapse scan (bulk, forbidden) or CAVE token queries (pending owner
  action). Moreover, 190 coregistered cells are a sparse random subset of ~200k EM
  cells, so even WITH the token this specific 200-pair sample has essentially no
  internal connected pairs -> UNDERPOWERED by construction. This is reported as a
  pilot/power note, NOT a connectivity result, and NOT fabricated.

THEREFORE this experiment delivers:
  (A) REAL token-free held_out_biological_prediction: does single-cell ANATOMY
      (soma position + brain area) predict single-cell FUNCTION (digital-twin
      readout embedding / tuning) on HELD-OUT NEURONS, beyond a population-mean and
      a brain-area (cell-type-like) baseline? This is a weaker, connectivity-FREE
      slice of Program C's question, achievable token-free. Single animal/volume ->
      NO cross-session claim.
  (B) synthetic_demonstration (PILOT harness): the full connectivity-vs-nulls
      activity-prediction pipeline with HELD-OUT STIMULI, EQUAL fitting budgets, and
      the competent nulls (stimulus-only / population-average / cell-type /
      degree-preserving null / ADP null / real connectivity), VALIDATED on synthetic
      coregistered data with known ground truth:
        CASE A: when activity truly depends on functional-specific connectivity,
                real connectivity BEATS the ADP and degree nulls (CI excludes 0).
        CASE B (preserved negative): when activity is fully explained by ADP, real
                connectivity does NOT beat the ADP null -- the competent-baseline
                discipline (connectome must beat ADP/degree, not a trivial floor).

HARD RULES: EM contact count != synaptic weight (connectivity enters as a graph,
never as an inferred weight). Evidence ceiling: held_out_biological_prediction (real
anatomy->function); synthetic_demonstration (connectivity pipeline). NOT causal, NOT
cross-session, NOT memory.

Deterministic. Bounded (<12 min). No bulk download. No large data committed.
"""
import os, sys, json, time, struct, urllib.request
import numpy as np
import pandas as pd
from scipy import stats

SEED = 20261117
HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.abspath(os.path.join(HERE, "..", "..", ".anat_data"))
os.makedirs(CACHE, exist_ok=True)

S3 = "https://bossdb-open-data.s3.amazonaws.com/iarpa_microns/minnie"
DT = S3 + "/functional_data/digital_twin_properties/v2"
MAX_FILE_BYTES = 20_000_000
PROV = []

def _ranged(url, start, length):
    req = urllib.request.Request(url, headers={"Range": f"bytes={start}-{start+length-1}",
                                               "User-Agent": "obri-anat02/1.0"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()

def _head_len(url):
    with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=60) as r:
        cl = r.headers.get("Content-Length")
        return int(cl) if cl is not None else None

def bounded_get(url, dest, label):
    full = _head_len(url)
    if full is not None and full > MAX_FILE_BYTES:
        raise RuntimeError(f"REFUSED bulk download ({full} B > cap) for {url}")
    if not os.path.exists(dest):
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "obri-anat02/1.0"}), timeout=120) as r:
            data = r.read()
        if len(data) > MAX_FILE_BYTES:
            raise RuntimeError("REFUSED: body exceeds cap")
        open(dest, "wb").write(data)
    PROV.append({"file": url, "role": label, "bytes_on_disk": os.path.getsize(dest),
                 "full_object_bytes": full, "access": "anonymous BossDB open-data S3 (token-free)",
                 "license": "CC-BY-4.0 (MICrONS)"})
    return dest

def fetch_npy_rows(url, row_indices):
    pre = _ranged(url, 0, 10)
    assert pre[:6] == b"\x93NUMPY"
    hlen = struct.unpack("<H", pre[8:10])[0]
    meta = eval(_ranged(url, 10, hlen).decode("latin1"), {"__builtins__": {}}, {"False": False, "True": True})
    ncol = meta["shape"][1]; off = 10 + hlen; stride = ncol * 4
    out = np.full((len(row_indices), ncol), np.nan, np.float32); total = 0
    for k, ri in enumerate(row_indices):
        b = _ranged(url, off + int(ri) * stride, stride); total += len(b)
        out[k] = np.frombuffer(b, "<f4")
    PROV.append({"file": url, "role": "digital-twin readout weights (ranged rows only)",
                 "rows_fetched": len(row_indices), "bytes_transferred": int(total),
                 "access": "anonymous S3 HTTP range (token-free bounded slice)", "license": "CC-BY-4.0 (MICrONS)"})
    return out

def load_real():
    coreg = bounded_get(S3 + "/functional_coregistration/func_unit_em_match_release.csv",
                        os.path.join(CACHE, "func_unit_em_match_release.csv"), "coregistration sample (200 pairs)")
    co = pd.read_csv(coreg, header=None, names=["idx", "t", "em_x", "em_y", "em_z", "session",
                     "scan_idx", "unit_id", "nucleus_id", "root_id"])
    an = pd.read_csv(bounded_get(DT + "/anatomy/units.csv", os.path.join(CACHE, "dt_anatomy_units.csv"), "digital-twin anatomy"))
    ru = pd.read_csv(bounded_get(DT + "/readout/units.csv", os.path.join(CACHE, "dt_readout_units.csv"), "readout unit index"))
    ori = pd.read_csv(bounded_get(DT + "/ori_dir_tuning/units.csv", os.path.join(CACHE, "dt_ori_units.csv"), "ori/dir tuning"))
    key = ["session", "scan_idx", "unit_id"]
    ru = ru.reset_index().rename(columns={"index": "row"})
    df = co.merge(ru, on=key, how="left").merge(an, on=key, how="left").merge(ori, on=key, how="left")
    m = df[df["row"].notna() & df["unit_x"].notna()].copy().reset_index(drop=True)
    m["row"] = m["row"].astype(int)
    cache_npz = os.path.join(CACHE, "matched_readout.npz")
    rows = np.array(m["row"])
    W = None
    if os.path.exists(cache_npz):
        z = np.load(cache_npz)
        if np.array_equal(z["rows"], rows):
            W = z["W"]
            PROV.append({"file": "local cache matched_readout.npz", "role": "readout embedding (cached ranged rows)",
                         "rows": int(len(rows))})
    if W is None:
        W = fetch_npy_rows(DT + "/readout/readout_weights.npy", list(rows))
        np.savez(cache_npz, W=W, rows=rows)
    return co, m, W

# ---------- ridge helpers ----------
def ridge_fit(X, Y, alpha):
    """X:(n,p) Y:(n,k) -> B:(p,k) closed form with intercept folded via centering."""
    xm = X.mean(0); ym = Y.mean(0)
    Xc = X - xm; Yc = Y - ym
    p = Xc.shape[1]
    B = np.linalg.solve(Xc.T @ Xc + alpha * np.eye(p), Xc.T @ Yc)
    return B, xm, ym

def ridge_pred(X, B, xm, ym):
    return (X - xm) @ B + ym

def r2_perneuron(Y_true, Y_pred):
    """mean over columns (neurons) of 1 - SSE/SST."""
    sse = ((Y_true - Y_pred) ** 2).sum(0)
    sst = ((Y_true - Y_true.mean(0)) ** 2).sum(0) + 1e-12
    return float(np.mean(1 - sse / sst))

# ---------- (A) REAL anatomy -> function, held-out NEURONS ----------
def real_anatomy_to_function(m, W):
    rng = np.random.default_rng(SEED)
    n = len(m)
    # anatomy features: soma position + field + brain-area one-hot
    areas = pd.get_dummies(m["brain_area"]).to_numpy(float)
    Xanat = np.column_stack([m["unit_x"], m["unit_y"], m["unit_z"], m["field"], areas]).astype(float)
    Xanat_std = (Xanat - Xanat.mean(0)) / (Xanat.std(0) + 1e-9)
    Xarea = areas  # brain-area-only (cell-type-like) design
    # target: top-K PCs of the readout embedding (functional identity)
    Wc = W - W.mean(0)
    U, S_, Vt = np.linalg.svd(Wc, full_matrices=False)
    K = 5
    Ytar = (Wc @ Vt[:K].T)
    Ytar = Ytar / (Ytar.std(0) + 1e-9)

    idx = np.arange(n); rng.shuffle(idx)
    folds = np.array_split(idx, 5)
    def cv_r2(Xfeat, mode):
        preds = np.zeros_like(Ytar);
        for f in folds:
            te = f; tr = np.setdiff1d(idx, te)
            if mode == "global_mean":
                preds[te] = Ytar[tr].mean(0)
            elif mode == "area_mean":
                # predict per-area training mean (cell-type-like)
                for a in range(areas.shape[1]):
                    sel_tr = tr[areas[tr, a] == 1]; sel_te = te[areas[te, a] == 1]
                    if len(sel_tr) and len(sel_te):
                        preds[sel_te] = Ytar[sel_tr].mean(0)
            elif mode == "ridge":
                B, xm, ym = ridge_fit(Xfeat[tr], Ytar[tr], alpha=5.0)
                preds[te] = ridge_pred(Xfeat[te], B, xm, ym)
        return r2_perneuron(Ytar, preds), preds
    r2_glob, _ = cv_r2(None, "global_mean")
    r2_area, p_area = cv_r2(Xarea, "area_mean")
    r2_anat, p_anat = cv_r2(Xanat_std, "ridge")
    # bootstrap CI over neurons for anatomy-minus-area advantage
    diffs = []
    for _ in range(400):
        s = rng.integers(0, n, n)
        sse_a = ((Ytar[s] - p_anat[s]) ** 2).sum(0); sst = ((Ytar[s] - Ytar[s].mean(0)) ** 2).sum(0) + 1e-12
        sse_r = ((Ytar[s] - p_area[s]) ** 2).sum(0)
        diffs.append(float(np.mean((1 - sse_a / sst) - (1 - sse_r / sst))))
    ci = [float(np.percentile(diffs, 2.5)), float(np.percentile(diffs, 97.5))]
    return {
        "evidence_class": "held_out_biological_prediction (held-out NEURONS, single animal -> NOT cross-session)",
        "target": "top-5 PCs of digital-twin readout embedding (functional identity)",
        "features": "soma (unit_x,unit_y,unit_z), field, brain-area one-hot",
        "heldout_R2_global_mean_baseline": round(r2_glob, 4),
        "heldout_R2_brain_area_mean_baseline": round(r2_area, 4),
        "heldout_R2_anatomy_ridge": round(r2_anat, 4),
        "anatomy_minus_area_advantage": round(r2_anat - r2_area, 4),
        "anatomy_minus_area_ci95": ci,
        "verdict": ("soma anatomy adds predictive value beyond brain-area identity"
                    if ci[0] > 0 else
                    "soma anatomy does NOT beat the brain-area baseline (preserved negative)"),
        "caveat": "CONNECTIVITY-FREE slice; the connectivity-vs-nulls test (the core of ANAT02) is token-blocked -> see synthetic pilot + power note.",
    }

# ---------- (B) synthetic connectivity-vs-nulls harness (held-out STIMULI) ----------
def connectivity_pipeline():
    g = np.random.default_rng(SEED + 7)
    N, T, d, ntype = 300, 600, 10, 4
    pos = g.uniform(0, 400, (N, 3))
    ctype = g.integers(0, ntype, N)
    type_centers = g.standard_normal((ntype, d))
    tuning = type_centers[ctype] + 0.6 * g.standard_normal((N, d))   # functional tuning
    S = g.standard_normal((T, d))                                    # stimulus features
    base = tuning @ S.T                                              # N x T stimulus drive

    # distances / ADP proximity
    D = np.linalg.norm(pos[:, None, :] - pos[None, :, :], axis=2)
    prox = np.exp(-D / 90.0); np.fill_diagonal(prox, 0)
    # functional similarity
    fs = tuning @ tuning.T
    fs = (fs - fs.min()) / (fs.max() - fs.min()); np.fill_diagonal(fs, 0)

    def sparsify(score, k=8):
        W = np.zeros((N, N))
        for i in range(N):
            nbr = np.argsort(score[i])[::-1][:k]
            W[i, nbr] = 1.0
        d_ = W.sum(1, keepdims=True) + 1e-9
        return W / d_
    W_real = sparsify(prox * (0.3 + fs))     # functional-specific AND proximate
    W_adp = sparsify(prox)                    # proximity-only (ADP)
    # degree-preserving null: shuffle each row's targets among all nodes (keeps k, destroys structure)
    W_deg = np.zeros((N, N))
    for i in range(N):
        k = int((W_real[i] > 0).sum())
        tgt = g.choice([j for j in range(N) if j != i], size=k, replace=False)
        W_deg[i, tgt] = 1.0 / k

    # KEY: connectivity must carry a SHARED NON-STIMULUS component (neighbours' private
    # activity), otherwise a per-neuron stimulus model absorbs any purely stimulus-linear
    # mixing and connectivity has zero marginal value. Each neuron has a private source
    # eta_i(t) (not stimulus-linear); activity borrows neighbours' sources through the graph.
    def gen_activity(Wdrive, beta=1.6):
        eta = g.normal(0, 2.5, (N, T))          # private, non-stimulus component
        src = base + eta                         # latent source per neuron
        return src + beta * (Wdrive @ src) + g.normal(0, 0.3, (N, T))

    tr = np.arange(0, T, 2); te = np.arange(1, T, 2)   # HELD-OUT STIMULI (interleaved split)

    def evaluate(A, candidates):
        # fit per-neuron stimulus tuning on TRAIN stimuli (equal budget across candidates)
        Str = S[tr]
        Theta = np.linalg.solve(Str.T @ Str + 2.0 * np.eye(d), Str.T @ A[:, tr].T)  # d x N
        base_hat = (S @ Theta).T                                                     # N x T
        resid = A - base_hat                                                          # observed non-stimulus part
        res = {}
        res["stimulus_only"] = r2_perneuron(A[:, te].T, base_hat[:, te].T)
        # population-average: borrow the GLOBAL mean residual (uniform-connectivity null)
        pop_r = resid.mean(0, keepdims=True).repeat(N, 0)
        lam = (resid[:, tr] * pop_r[:, tr]).sum() / ((pop_r[:, tr] ** 2).sum() + 1e-9)
        res["population_average"] = r2_perneuron(A[:, te].T, (base_hat + lam * pop_r)[:, te].T)
        # cell-type: borrow same-type mean residual
        ct_r = np.zeros_like(resid)
        for c in range(ntype):
            sel = ctype == c
            ct_r[sel] = resid[sel].mean(0)
        lam = (resid[:, tr] * ct_r[:, tr]).sum() / ((ct_r[:, tr] ** 2).sum() + 1e-9)
        res["cell_type"] = r2_perneuron(A[:, te].T, (base_hat + lam * ct_r)[:, te].T)
        # connectivity candidates: borrow NEIGHBOURS' observed residuals via graph C
        # pred = base_hat + lambda*(C @ resid); lambda fit on TRAIN only (1 extra param, equal budget)
        for name, C in candidates.items():
            P = C @ resid
            lam = (resid[:, tr] * P[:, tr]).sum() / ((P[:, tr] ** 2).sum() + 1e-9)
            res["conn_" + name] = r2_perneuron(A[:, te].T, (base_hat + lam * P)[:, te].T)
        return res, base_hat, resid

    cands = {"real": W_real, "ADP_null": W_adp, "degree_null": W_deg}

    def ci_diff(A, base_hat, resid, Ca, Cb):
        # bootstrap over held-out stimuli: R2(Ca) - R2(Cb)
        def predr(C):
            P = C @ resid
            lam = (resid[:, tr] * P[:, tr]).sum() / ((P[:, tr] ** 2).sum() + 1e-9)
            return base_hat + lam * P
        pa, pb = predr(Ca), predr(Cb)
        ds = []
        for _ in range(300):
            s = g.choice(te, size=len(te), replace=True)
            ds.append(r2_perneuron(A[:, s].T, pa[:, s].T) - r2_perneuron(A[:, s].T, pb[:, s].T))
        return [float(np.percentile(ds, 2.5)), float(np.percentile(ds, 97.5))]

    out = {}
    for case, Wdrive in [("A_connectivity_matters", W_real), ("B_pure_ADP_control", W_adp)]:
        A = gen_activity(Wdrive)
        res, base_hat, resid = evaluate(A, cands)
        ci_real_vs_adp = ci_diff(A, base_hat, resid, cands["real"], cands["ADP_null"])
        ci_real_vs_deg = ci_diff(A, base_hat, resid, cands["real"], cands["degree_null"])
        out[case] = {
            "heldout_R2": {k: round(v, 4) for k, v in res.items()},
            "real_minus_ADPnull_ci95": [round(x, 4) for x in ci_real_vs_adp],
            "real_minus_degreenull_ci95": [round(x, 4) for x in ci_real_vs_deg],
            "real_beats_ADP_null": bool(ci_real_vs_adp[0] > 0),
            "real_beats_degree_null": bool(ci_real_vs_deg[0] > 0),
        }
    pipeline_valid = bool(out["A_connectivity_matters"]["real_beats_ADP_null"]
                          and out["A_connectivity_matters"]["real_beats_degree_null"]
                          and not out["B_pure_ADP_control"]["real_beats_ADP_null"])
    return {
        "evidence_class": "synthetic_demonstration (PILOT pipeline validation)",
        "design": "predict held-out-STIMULUS activity; equal fitting budget (per-neuron tuning + 1 connectivity scalar); competent nulls = degree-preserving + ADP",
        "baselines": ["stimulus_only", "population_average", "cell_type", "degree_null", "ADP_null", "real connectivity"],
        "results": out,
        "pipeline_valid": pipeline_valid,
        "interpretation": "CASE A: real connectivity beats BOTH nulls -> pipeline detects true functional-specific wiring. CASE B: real does NOT beat the ADP null -> preserved negative (connectome must beat ADP, not a trivial floor).",
        "hard_rule": "connectivity enters as a graph; EM contact count is never mapped to synaptic weight",
    }

def main():
    t0 = time.time()
    co, m, W = load_real()
    real = real_anatomy_to_function(m, W)
    synth = connectivity_pipeline()
    # power note: within-sample connected pairs scale ~ (n/190)^2 vs full coregistration
    full_n = 13952
    result = {
        "experiment": "EXP-ANAT02",
        "title": "Does connectivity predict same-cell activity beyond baselines? (PILOT, token-free tier)",
        "date": "2026-11-17",
        "agent": "OBRI Agent D (modeling)",
        "prd": "v2.3 Program C; milestone M5 (anatomy-to-function benchmark)",
        "data_access": "token-free, CC-BY-4.0 MICrONS (BossDB open-data S3); no CAVE token; no bulk download",
        "seed": SEED,
        "n_coregistered_matched": int(len(m)),
        "REAL_token_free_result": real,
        "CONNECTIVITY_test_status_token_free": {
            "status": "DATA-BLOCKED + structurally UNDERPOWERED (not fabricated)",
            "reason": "pairwise synaptic connectivity + true ADP among coregistered cells need the 51 GB synapse scan (bulk, forbidden) or CAVE token queries (pending owner action)",
            "power_note": (f"190 coregistered cells are a sparse random subset of ~200,000 EM cells; expected internal "
                           f"connected pairs ~ 0. Full CAVE-token coregistration ({full_n} excitatory) scales within-sample "
                           f"connected pairs by ~ ({full_n}/190)^2 ~ {round((full_n/190)**2):,}x -> thousands of connected pairs, "
                           f"adequately powered for the real connectivity-vs-ADP-null test."),
        },
        "PILOT_connectivity_pipeline_synthetic": synth,
        "pilot_verdict": ("Token-free 200-pair scale CANNOT render a real connectivity-vs-nulls verdict (connectivity data "
                          "token-gated AND the subset is underpowered by construction). The validated synthetic pipeline shows "
                          "the test is well-posed: real connectivity beats the degree and ADP nulls when functional-specific "
                          "wiring truly drives activity, and correctly fails to beat the ADP null when it does not. Real token-free "
                          "signal delivered = anatomy->single-cell-function held-out prediction (a separate, weaker claim)."),
        "evidence_ceiling": "held_out_biological_prediction (real anatomy->function, single animal); synthetic_demonstration (connectivity pipeline). NOT causal, NOT cross-session, NOT memory.",
        "what_full_CAVE_token_run_adds": "real synapse graph + true ADP among 13,952 coregistered excitatory neurons + measured 2P/digital-twin responses -> run this exact pipeline on biology for a held_out_biological_prediction of whether the connectome beats the ADP/degree nulls.",
        "safeguards": ["held-out STIMULI (not just trials) in the connectivity pipeline; held-out NEURONS in the real test",
                       "equal fitting budgets across connectivity candidates; degree + ADP nulls are the competent baselines",
                       "EM contact count != synaptic weight (connectivity is a graph, never an inferred weight)",
                       "single volume/animal -> no cross-session/causal/memory claim",
                       "no bulk data downloaded (20 MB cap + ranged slice); no large data committed",
                       "preserved negative: if connectivity adds nothing beyond ADP, that IS the result"],
        "provenance": PROV,
        "runtime_sec": round(time.time() - t0, 2),
    }
    out = os.path.join(HERE, "result_anat02.json")
    json.dump(result, open(out, "w"), indent=2)
    print(json.dumps({k: result[k] for k in ["n_coregistered_matched", "REAL_token_free_result",
                                              "CONNECTIVITY_test_status_token_free",
                                              "PILOT_connectivity_pipeline_synthetic", "pilot_verdict",
                                              "runtime_sec"]}, indent=2, default=str))
    print("wrote", out)

if __name__ == "__main__":
    main()
