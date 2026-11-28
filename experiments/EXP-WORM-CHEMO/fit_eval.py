#!/usr/bin/env python3
"""EXP-WORM-CHEMO fit + eval (CPU, LLM-free). Runs ONLY after independent script review.

Predicts DOWNSTREAM chemosensory evoked responses from the Cook2019-herm connectome driven by
the measured FIRST-HOP sensory responses, held out on herm test animals, vs 4 baselines.
Design rev2 (frozen): herm-only primary (test n=7); residualized co-primary metric; animal-level
bootstrap; downstream_core sensitivity. ALL fitting on herm-TRAIN only (leakage-enforced here).

`--check` : validate plumbing (load/propagate/predict shapes) WITHOUT computing test metrics.
(default) : full fit on train + eval on test + baselines + bootstrap -> results.json
"""
import sys, os, json, glob, argparse
import numpy as np, h5py
from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, "experiments/EXP-CELEGANS01")
from celegans_connectome import propagate, degree_preserving_shuffle  # noqa: E402

CONN = "experiments/EXP-WORM/gpu/outputs/cook_herm.npz"
DESIGN = os.path.join(HERE, "frozen_design.json")
D = "${OBRI_DATA_DIR}/dandi/000981"
PRE, POST = (-10, -2), (2, 12)
BUF = {"CTX", "Control"}
N_SHUF = 30
SEED = 20261126


def load_conn():
    z = np.load(CONN, allow_pickle=True)
    names = [str(x) for x in z["names"]]
    return names, {n: i for i, n in enumerate(names)}, z["chem"].astype(float), z["gap"].astype(float), z["sign"].astype(float)


def W_of(chem, gap, sign, w_gj):
    return sign[:, None] * chem + w_gj * gap


def animal_responses(sub, idx, n):
    """dict stim -> length-n vector (NaN for neurons absent in this animal), evoked z-scored,
    averaged over the 3 repeats. Only recorded neurons that map into the connectome get values."""
    f = glob.glob(os.path.join(D, sub, "*.nwb"))[0]
    h = h5py.File(f, "r"); ca = h["processing"]["CalciumActivity"]
    act = ca["ActivityTraces"]["activity"][()]
    neur = [x.decode() if isinstance(x, bytes) else str(x) for x in ca["ActivityTraces"]["neuron"][()]]
    si = ca["StimulusInfo"]
    labels = [x.decode() if isinstance(x, bytes) else str(x) for x in si["data"][()]]
    times = si["timestamps"][()]
    h.close()
    # dedup names (keep first), nan-safe z-score
    seen = {}; keep = []
    for i, nm in enumerate(neur):
        if nm not in seen and nm in idx:
            seen[nm] = i; keep.append(i)
    rows = np.array(keep); cols = [idx[neur[i]] for i in keep]
    z = act[rows]
    z = (z - np.nanmean(z, 1, keepdims=True)) / (np.nanstd(z, 1, keepdims=True) + 1e-9)
    T = z.shape[1]
    by = {}
    for lab, t in zip(labels, times):
        by.setdefault(lab, []).append(t)
    out = {}
    for lab, ts in by.items():
        if lab in BUF:
            continue
        vecs = []
        for t in ts:
            a, b = int(t + PRE[0]), int(t + PRE[1]); c, d = int(t + POST[0]), int(t + POST[1])
            if a < 0 or d >= T:
                continue
            vecs.append(np.nanmean(z[:, c:d], 1) - np.nanmean(z[:, a:b], 1))
        if not vecs:
            continue
        resp = np.nanmean(vecs, 0)                     # over recorded (deduped) neurons
        full = np.full(n, np.nan)
        full[np.array(cols)] = resp
        out[lab] = full
    return out


def predict_conn(resp, P, sens_idx, down_idx):
    """pred downstream = sensory_measured @ P[sens, down]; NaN sensory -> 0 contribution."""
    out = {}
    Psub = P[np.ix_(sens_idx, down_idx)]
    for stim, v in resp.items():
        s = v[sens_idx].copy(); s[~np.isfinite(s)] = 0.0
        out[stim] = s @ Psub
    return out


def stack(pred, meas, down_idx):
    """flatten (stim x downstream) pred/meas pairs, keep finite-measured entries."""
    ps, ms = [], []
    for stim in meas:
        if stim not in pred:
            continue
        p = pred[stim]; m = meas[stim][down_idx]
        ok = np.isfinite(m) & np.isfinite(p)
        ps.append(p[ok]); ms.append(m[ok])
    return (np.concatenate(ps), np.concatenate(ms)) if ps else (np.array([]), np.array([]))


def spear(a, b):
    if len(a) < 10 or np.std(a) < 1e-12 or np.std(b) < 1e-12:
        return np.nan
    return spearmanr(a, b).correlation


def train_stim_mean(responses, train_subs, n):
    """per-stim mean over train animals (nanmean), length-n."""
    sm = {}
    stims = set().union(*[set(responses[s]) for s in train_subs])
    for stim in stims:
        M = np.vstack([responses[s][stim] if stim in responses[s] else np.full(n, np.nan) for s in train_subs])
        sm[stim] = np.nanmean(M, 0)
    return sm


def resid_metric(pred, meas, pred_sm, meas_sm, down_idx):
    """Spearman of (pred - pred_stimmean) vs (meas - meas_stimmean), pooled stim x downstream."""
    ps, ms = [], []
    for stim in meas:
        if stim not in pred or stim not in pred_sm or stim not in meas_sm:
            continue
        p = pred[stim] - pred_sm[stim]
        m = (meas[stim] - meas_sm[stim])[down_idx]
        ok = np.isfinite(m) & np.isfinite(p)
        ps.append(p[ok]); ms.append(m[ok])
    if not ps:
        return np.nan
    return spear(np.concatenate(ps), np.concatenate(ms))


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--check", action="store_true"); args = ap.parse_args()
    names, idx, chem, gap, sign = load_conn()
    n = len(names)
    dz = json.load(open(DESIGN))
    sens = [idx[x] for x in dz["partition"]["first_hop_sensory"] if x in idx]
    down_full = [idx[x] for x in dz["partition"]["downstream_scored"] if x in idx]
    down_core = [idx[x] for x in dz["partition"]["downstream_core_sensitivity"] if x in idx]
    h_tr, h_te = dz["split"]["train"]["herm"], dz["split"]["test"]["herm"]
    m_te = dz["split"]["test"]["male"]
    sens_idx = np.array(sens)

    if args.check:
        resp = animal_responses(h_tr[0], idx, n)
        P = propagate(W_of(chem, gap, sign, 0.5), 0.3)
        pred = predict_conn(resp, P, sens_idx, np.array(down_full))
        print(f"CHECK ok: stims={list(resp)[:4]} n_stim={len(resp)} P={P.shape} "
              f"pred_stim0_len={len(next(iter(pred.values())))} sens={len(sens)} down={len(down_full)}/{len(down_core)}")
        return

    # precompute responses
    allsubs = h_tr + h_te + m_te
    responses = {s: animal_responses(s, idx, n) for s in allsubs}
    meas_sm = train_stim_mean(responses, h_tr, n)      # measured train stim-mean (herm-train)

    def eval_set(pred_fn, subs, down_idx):
        """returns per-animal (raw, resid); pred_fn(sub)->dict stim->pred over down_idx."""
        # connectome/sensory pred train stim-mean for residualization
        pred_tr = {s: pred_fn(s) for s in h_tr}
        stims = set().union(*[set(p) for p in pred_tr.values()])
        pred_sm = {st: np.nanmean(np.vstack([pred_tr[s][st] for s in h_tr if st in pred_tr[s]]), 0) for st in stims}
        raws, resids = [], []
        for s in subs:
            pr = pred_fn(s); me = responses[s]
            a, b = stack(pr, me, down_idx)
            raws.append(spear(a, b))
            resids.append(resid_metric(pr, me, pred_sm, {st: meas_sm[st] for st in meas_sm}, down_idx))
        return np.array(raws), np.array(resids)

    # --- fit alpha,w_gj on herm-TRAIN maximizing residualized train metric ---
    best, grid = None, []
    for alpha in [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8]:
        for w_gj in [0.0, 0.25, 0.5, 1.0, 2.0]:
            P = propagate(W_of(chem, gap, sign, w_gj), alpha)
            fn = lambda s, P=P: predict_conn(responses[s], P, sens_idx, np.array(down_full))
            _, resids = eval_set(fn, h_tr, np.array(down_full))
            score = float(np.nanmean(resids)); grid.append((alpha, w_gj, round(score, 4)))
            if best is None or score > best[2]:
                best = (alpha, w_gj, score)
    alpha, w_gj, _ = best
    Pbest = propagate(W_of(chem, gap, sign, w_gj), alpha)

    def conn_pred(s, P=Pbest, di=None):
        return predict_conn(responses[s], P, sens_idx, np.array(di))

    results = {"fit": {"alpha": alpha, "w_gj": w_gj, "train_resid": best[2]}, "grid_top": sorted(grid, key=lambda x: -x[2])[:5]}

    for tag, down_idx in [("downstream_full", np.array(down_full)), ("downstream_core", np.array(down_core))]:
        # connectome
        craw, cres = eval_set(lambda s, di=down_idx: conn_pred(s, di=di), h_te, down_idx)
        # baseline 1: stim-identity mean (measured train stim-mean)
        def sm_pred(s, di=down_idx):
            return {st: meas_sm[st][di] for st in responses[s] if st in meas_sm}
        sraw, sres = eval_set(sm_pred, h_te, down_idx)
        # baseline 2: sensory-only ridge (fit on train) — COLUMN-WISE masked so unmeasured
        # downstream targets are omitted per-neuron (not zeroed), a fair strong baseline.
        Xtr, Yrows = [], []
        for s in h_tr:
            for st, v in responses[s].items():
                x = v[sens_idx].copy(); x[~np.isfinite(x)] = 0.0
                Xtr.append(x); Yrows.append(v[down_idx])
        Xtr, Yrows = np.array(Xtr), np.array(Yrows)   # Yrows (S, n_down) with NaN
        lam = 1.0; B = np.zeros((Xtr.shape[1], Yrows.shape[1]))
        for j in range(Yrows.shape[1]):
            mj = np.isfinite(Yrows[:, j])
            if mj.sum() < 5:
                continue
            Xj = Xtr[mj]; yj = Yrows[mj, j]
            B[:, j] = np.linalg.solve(Xj.T @ Xj + lam * np.eye(Xj.shape[1]), Xj.T @ yj)
        def ridge_pred(s, di=down_idx):
            out = {}
            for st, v in responses[s].items():
                x = v[sens_idx].copy(); x[~np.isfinite(x)] = 0.0
                out[st] = x @ B
            return out
        rraw, rres = eval_set(ridge_pred, h_te, down_idx)
        # baseline 4 (rank-1 / low-rank "Flavell-trap" guard): connectome propagation collapsed
        # to its leading mode (rank-1 SVD of the sensory->downstream submatrix), SAME inputs +
        # train-fit alpha/w_gj. Tests whether full wiring beats its dominant low-rank component.
        Psub_best = Pbest[np.ix_(sens_idx, down_idx)]
        U1, S1, Vt1 = np.linalg.svd(Psub_best, full_matrices=False)
        Psub1 = np.outer(U1[:, 0] * S1[0], Vt1[0])
        def rank1_pred(s, P1=Psub1):
            out = {}
            for st, v in responses[s].items():
                x = v[sens_idx].copy(); x[~np.isfinite(x)] = 0.0
                out[st] = x @ P1
            return out
        k1raw, k1res = eval_set(rank1_pred, h_te, down_idx)
        # baseline 3: matched-random (degree-preserving), same alpha,w_gj
        rng = np.random.default_rng(SEED)
        shuf_res = []
        for _ in range(N_SHUF):
            sc, sg = degree_preserving_shuffle(chem, gap, rng)
            Ps = propagate(W_of(sc, sg, sign, w_gj), alpha)
            _, rs = eval_set(lambda s, P=Ps, di=down_idx: predict_conn(responses[s], P, sens_idx, di), h_te, down_idx)
            shuf_res.append(float(np.nanmean(rs)))
        shuf_res = np.array(shuf_res)
        # bootstrap over test animals for connectome resid
        rngb = np.random.default_rng(SEED + 1)
        boot = [np.nanmean(cres[rngb.integers(0, len(cres), len(cres))]) for _ in range(2000)]
        results[tag] = {
            "n_test": len(h_te),
            "connectome_raw_median": round(float(np.nanmedian(craw)), 4),
            "connectome_resid_mean": round(float(np.nanmean(cres)), 4),
            "connectome_resid_ci95": [round(float(np.percentile(boot, 2.5)), 4), round(float(np.percentile(boot, 97.5)), 4)],
            "baseline_stimmean_resid_mean": round(float(np.nanmean(sres)), 4),
            "baseline_sensory_only_resid_mean": round(float(np.nanmean(rres)), 4),
            "matched_random_resid_mean": round(float(np.nanmean(shuf_res)), 4),
            "matched_random_resid_p95": round(float(np.percentile(shuf_res, 95)), 4),
            "rank1_global_resid_mean": round(float(np.nanmean(k1res)), 4),
            "connectome_vs_sensoryonly_delta": round(float(np.nanmean(cres) - np.nanmean(rres)), 4),
            "beats_matched_random": bool(np.nanmean(cres) > np.percentile(shuf_res, 95)),
            "beats_sensory_only": bool(np.nanmean(cres) > np.nanmean(rres)),
            "beats_rank1_global": bool(np.nanmean(cres) > np.nanmean(k1res)),
            "raw_metric_connectome_vs_stimmean": [round(float(np.nanmedian(craw)), 4), round(float(np.nanmedian(sraw)), 4)],
        }
    # male secondary (exploratory, raw+resid only, full downstream)
    mraw, mres = eval_set(lambda s: conn_pred(s, di=np.array(down_full)), m_te, np.array(down_full))
    results["male_secondary_exploratory"] = {"n": len(m_te), "connectome_resid_mean": round(float(np.nanmean(mres)), 4)}

    # verdict (primary = downstream_full herm; GO requires beating all on resid + sensitivity survives)
    f = results["downstream_full"]; c = results["downstream_core"]
    ci_lo = f["connectome_resid_ci95"][0]
    # stim-mean baseline residual is structurally ~0/NaN by construction (pred==meas_sm);
    # "beating" it == having positive residual skill, captured by ci_lo>0 (animal-bootstrap CI).
    go = (f["beats_matched_random"] and f["beats_sensory_only"] and f["beats_rank1_global"]
          and ci_lo > 0
          and c["beats_matched_random"] and c["beats_sensory_only"] and c["beats_rank1_global"])
    results["verdict"] = ("GO: connectome beats all baselines on residualized metric (CI>0) + survives core sensitivity -> CONSEQUENTIAL POSITIVE, send to independent result review"
                          if go else
                          "BOUNDED-NEGATIVE / NO-BEAT: connectome does not clearly beat baselines on the residualized metric -> preserve, strengthens measurement-limited finding, routes to B1")
    json.dump(results, open(os.path.join(HERE, "results.json"), "w"), indent=2)
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
