#!/usr/bin/env python3
"""
EXP-INDIV-FUNC-V3 -- FROZEN held-out-DAY re-identification analysis (Track D).

This is the ONE-SHOT execution of the pre-registered, FROZEN spec sealed at
commit 8830fde (experiments/EXP-INDIV-FUNC/V3_DECISION.md 'FROZEN 2026-11-22'
block, re-confirmed PASS in V3_RECONFIRM.md). NO method change / NO tuning /
NO re-run-to-improve-the-number. Reported SIGN-AGNOSTICALLY; the honest prior
is a NEGATIVE (expression/anatomy dominance, BIOREC-consistent).

Frozen elements mirrored EXACTLY from .research_data/indiv_func_power/power_sim_v3.py:
  * signature  : rank (Spearman) of the per-cell 8-familiar-image mean-response
                 vector  (_rank_rows: argsort-argsort, centre, L2-normalise)
  * residual   : position residualization on the PINNED quadratic design
                 Dx = [1, x, y, x^2, y^2, x*y]  (ROI-centroid x,y; NO kernel),
                 applied per-image-column across cells, BEFORE z-score+rank
  * z-score    : per-cell across the 8 images (zc)
  * metric     : balanced re-id accuracy (bal_acc) of day-A rank signatures vs
                 the SAME-DAY day-B panel of the same tracked cells; chance 0.5
  * proxy      : expression proxy = [ROI-area, baseline-F], z-scored columns,
                 negative squared-distance match (the legitimate competitor)
  * pos-comp   : centroid (x,y) nearest-match competitor (reported, degenerate
                 at ceiling because Allen tracks cells BY registered position)
  * primary Δ  : neural_rank bal_acc  -  expression-proxy bal_acc, per container
  * split      : held-out DAY -- earliest vs latest same-image_set familiar day
                 per container (primary); all C(days,2) pairs nested-bootstrapped
                 within the animal cluster (secondary)
  * bootstrap  : animal-cluster (resample unit = mouse), 10k, seed 20261122
  * MDE gate   : pre-registered <=0.05 (realized = bootstrap CI half-width)
  * N floor    : 40 a-priori; realized V1 N=95 (>=3 day); active-only N=100 arm
  * M1 diag    : anisotropic-drift alignment (stable signal must NOT be more
                 aligned with the position design than with held-out neural var)

DATA (open, AllenSDK visual-behavior-ophys, CC-BY): processed per-experiment
NWBs read by LAZY byte-range (remfile+h5py) -- dF/F traces, cell_specimen_table
(x,y centroid + image_mask->ROI area), corrected_fluorescence (baseline-F),
stimulus presentations. NO raw 2P movies. Cache + data gitignored in
.research_data/ ; never committed.

CPU/IO only, <=2 BLAS threads. Deterministic analysis stage.
"""
from __future__ import annotations
import os, sys, json, time, argparse, hashlib, traceback
from collections import defaultdict

# ---- deterministic / <=2 BLAS threads (keep CPU light; IO parallelism separate)
for _v in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS",
           "NUMEXPR_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
    os.environ.setdefault(_v, "2")
import numpy as np
from numpy.linalg import lstsq

SEED       = 20261122
RESP_WIN   = 0.5        # response window (s) after flash onset (fixed, not tuned)
N_BOOT     = 10000
N_FLOOR    = 40
BASELINE_N = 10000     # frames of corrected-F used for the baseline-F brightness
                       # scalar (contiguous head of session; stable expression
                       # proxy, read-efficient). Fixed a priori, not tuned.
BASE = "."
META = os.path.join(BASE, ".research_data/allen_vb2p_meta/ophys_experiment_table.csv")
CACHE = os.path.join(BASE, ".research_data/indiv_func_data")   # per-exp npz cache (gitignored)
OUT_JSON = os.path.join(BASE, "experiments/EXP-INDIV-FUNC/V3_HELDOUT_RESULT.json")
S3 = ("https://visual-behavior-ophys-data.s3.amazonaws.com/"
      "visual-behavior-ophys/behavior_ophys_experiments/"
      "behavior_ophys_experiment_{eid}.nwb")

# =========================================================================
# EXTRACTION STAGE (lazy remote read -> small cached npz per experiment)
# =========================================================================
def _decode(a):
    return np.array([x.decode() if isinstance(x, bytes) else str(x) for x in a[:]])

def extract_one(eid):
    """Download (lazy byte-range) the minimal fields for one experiment; cache npz."""
    out = os.path.join(CACHE, f"exp_{eid}.npz")
    if os.path.exists(out):
        return ("cached", eid)
    import remfile, h5py
    url = S3.format(eid=eid)
    h = h5py.File(remfile.File(url), "r")
    oph = h["processing/ophys"]
    cst = oph["image_segmentation/cell_specimen_table"]
    dff = oph["dff/traces/data"][:]                 # (T,U)
    ts  = oph["dff/traces/timestamps"][:]           # (T,)
    rois = oph["dff/traces/rois"][:]                # (U,) row-indices into cst
    csid = cst["cell_specimen_id"][:][rois].astype(np.int64)
    x = cst["x"][:][rois].astype(float); y = cst["y"][:][rois].astype(float)
    valid = cst["valid_roi"][:][rois].astype(bool)
    area = cst["image_mask"][:].reshape(cst["image_mask"].shape[0], -1).sum(1)[rois].astype(float)
    cf = oph["corrected_fluorescence/traces/data"]
    nb = min(BASELINE_N, cf.shape[0])
    basef = np.median(cf[:nb], axis=0).astype(float)   # per-cell baseline brightness (expression proxy)
    # stimulus presentations with image_name
    key = [k for k in h["intervals"]
           if k.endswith("_presentations") and "image_name" in h["intervals"][k]][0]
    pres = h["intervals"][key]
    img = _decode(pres["image_name"]); st = pres["start_time"][:]; om = pres["omitted"][:] > 0.5
    keep = (~om) & (img != "omitted") & np.char.startswith(img.astype(str), "im")
    img = img[keep]; st = st[keep]
    imgs = sorted(set(img.tolist()))
    ia = np.searchsorted(ts, st); ib = np.searchsorted(ts, st + RESP_WIN)
    U = dff.shape[1]
    acc = {im: np.zeros(U) for im in imgs}; cnt = {im: 0 for im in imgs}
    for k in range(len(st)):
        a, b = ia[k], ib[k]; b = max(b, a + 1)
        acc[img[k]] += dff[a:b].mean(0); cnt[img[k]] += 1
    M = np.array([acc[im] / cnt[im] for im in imgs]).T          # (U, nImg) mean dF/F response
    os.makedirs(CACHE, exist_ok=True)
    np.savez(out, csid=csid, x=x, y=y, valid=valid, area=area, basef=basef,
             imgs=np.array(imgs), M=M, nflash=np.array([cnt[im] for im in imgs]))
    return ("ok", eid)

def stage_extract(manifest, workers=8):
    from concurrent.futures import ThreadPoolExecutor, as_completed
    todo = [e for e in manifest if not os.path.exists(os.path.join(CACHE, f"exp_{e}.npz"))]
    print(f"[extract] {len(manifest)} needed, {len(manifest)-len(todo)} cached, {len(todo)} to fetch",
          flush=True)
    ok = fail = 0; t0 = time.time()
    errors = {}
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(extract_one, e): e for e in todo}
        for i, fu in enumerate(as_completed(futs), 1):
            eid = futs[fu]
            try:
                fu.result(); ok += 1
            except Exception as ex2:
                fail += 1; errors[eid] = repr(ex2)[:200]
            if i % 25 == 0 or i == len(todo):
                dt = time.time() - t0
                print(f"[extract] {i}/{len(todo)} ok={ok} fail={fail} "
                      f"{dt:.0f}s ({i/max(dt,1):.2f}/s)", flush=True)
    if errors:
        print(f"[extract] {len(errors)} errors (first 5): "
              f"{dict(list(errors.items())[:5])}", flush=True)
    return errors

def load_exp(eid):
    d = np.load(os.path.join(CACHE, f"exp_{eid}.npz"), allow_pickle=True)
    return dict(csid=d["csid"], x=d["x"], y=d["y"], valid=d["valid"],
                area=d["area"], basef=d["basef"], imgs=list(d["imgs"]), M=d["M"],
                nflash=d["nflash"])

# =========================================================================
# FROZEN SIGNATURE / METRIC  (verbatim-equivalent to power_sim_v3.py)
# =========================================================================
def _norm(X):
    n = np.linalg.norm(X, axis=1, keepdims=True); n[n < 1e-12] = 1.0
    return X / n

def _rank_rows(X):
    r = np.argsort(np.argsort(X, axis=1), axis=1).astype(float)
    r = r - r.mean(1, keepdims=True)
    return _norm(r)

def bal_acc(S):
    U_ = S.shape[0]
    if U_ < 2: return float("nan")
    true = np.diag(S); off = S.copy(); np.fill_diagonal(off, np.nan)
    beaten = (true[:, None] > off); ties = (true[:, None] == off)
    with np.errstate(invalid="ignore"):
        frac = (np.nansum(beaten, 1) + 0.5 * np.nansum(ties, 1)) / (U_ - 1)
    return float(np.mean(frac))

def _resid_pos(M, x, y):
    """PINNED quadratic position residualization: Dx=[1,x,y,x^2,y^2,xy]; NO kernel."""
    Dx = np.c_[np.ones(len(x)), x, y, x**2, y**2, x * y]
    coef, _, _, _ = lstsq(Dx, M, rcond=None)
    return M - Dx @ coef

def _zc(X):
    mu = X.mean(1, keepdims=True); sd = X.std(1, keepdims=True); sd[sd < 1e-9] = 1.0
    return (X - mu) / sd

def _zcol(X):
    mu = X.mean(0); sd = X.std(0); sd[sd < 1e-9] = 1.0
    return (X - mu) / sd

def _neural_sig(M, x, y):
    return _rank_rows(_zc(_resid_pos(M, x, y)))

def analyze_pair(dA, dB, min_cells=2):
    """Held-out-day re-id for one (day-A, day-B) experiment pair of ONE container.
    Returns dict(neural, proxy, pos_comp, margin, U, m1_pos_align, m1_neu_align) or None."""
    iA = {int(c): k for k, c in enumerate(dA["csid"]) if dA["valid"][k] and c > 0}
    iB = {int(c): k for k, c in enumerate(dB["csid"]) if dB["valid"][k] and c > 0}
    shared_c = sorted(set(iA) & set(iB))
    imgs = sorted(set(dA["imgs"]) & set(dB["imgs"]))
    if len(shared_c) < min_cells or len(imgs) < 3:
        return None
    ea = [iA[c] for c in shared_c]; eb = [iB[c] for c in shared_c]
    jA = [dA["imgs"].index(im) for im in imgs]; jB = [dB["imgs"].index(im) for im in imgs]
    MA = dA["M"][np.ix_(ea, jA)]; MB = dB["M"][np.ix_(eb, jB)]
    xA, yA = dA["x"][ea], dA["y"][ea]; xB, yB = dB["x"][eb], dB["y"][eb]
    # drop cells with any non-finite response
    good = np.all(np.isfinite(MA), 1) & np.all(np.isfinite(MB), 1)
    if good.sum() < min_cells:
        return None
    MA, MB = MA[good], MB[good]; xA, yA, xB, yB = xA[good], yA[good], xB[good], yB[good]
    ea = list(np.array(ea)[good]); eb = list(np.array(eb)[good])
    SA = _neural_sig(MA, xA, yA); SB = _neural_sig(MB, xB, yB)
    neural = bal_acc(SA @ SB.T)
    # expression proxy
    PA = np.c_[dA["area"][ea], dA["basef"][ea]]; PB = np.c_[dB["area"][eb], dB["basef"][eb]]
    fin = np.all(np.isfinite(PA), 1) & np.all(np.isfinite(PB), 1)
    if fin.sum() >= min_cells:
        PAz, PBz = _zcol(PA[fin]), _zcol(PB[fin])
        Sp = -((PAz[:, None, :] - PBz[None, :, :]) ** 2).sum(-1)
        proxy = bal_acc(Sp)
    else:
        proxy = float("nan")
    # position competitor (degenerate, reported)
    XYa = np.c_[xA, yA]; XYb = np.c_[xB, yB]
    posd = -((XYa[:, None, :] - XYb[None, :, :]) ** 2).sum(-1)
    posc = bal_acc(posd)
    # M1 anisotropic-drift alignment diagnostic:
    #   stable component = elementwise mean of day-A & day-B neural signatures.
    #   compare its alignment with (a) the position design subspace vs
    #   (b) held-out neural variance (the across-day-consistent neural axes).
    stable = _norm((SA + SB) / 2.0)
    Dx = np.c_[np.ones(len(xA)), xA, yA, xA**2, yA**2, xA * yA]
    # fraction of stable-signal energy explained by the position design
    coefS, _, _, _ = lstsq(Dx, stable, rcond=None)
    fit = Dx @ coefS
    pos_align = float((fit**2).sum() / max((stable**2).sum(), 1e-12))
    # alignment of stable signal with held-out neural variance = mean cos(SA_i,SB_i)
    neu_align = float(np.mean(np.sum(SA * SB, 1)))
    margin = (neural - proxy) if np.isfinite(proxy) else float("nan")
    return dict(neural=neural, proxy=proxy, pos_comp=posc, margin=margin,
                U=int(len(ea)), m1_pos_align=pos_align, m1_neu_align=neu_align)

# =========================================================================
# ARM BUILDERS (from frozen metadata logic)
# =========================================================================
def _container_groups(df):
    import pandas as pd  # noqa
    groups = {}
    for (c, iset), sub in df.groupby(["ophys_container_id", "image_set"]):
        days = {}
        for d, r in sub.groupby("date"):
            days[d] = r.ophys_experiment_id.tolist()
        groups[(c, iset)] = (sub.mouse_id.iloc[0], sorted(days.items()))
    return groups

def _exp_or_none(ids):
    """Load the single experiment for a (container,date); if multiscope gave >1
    rows for a date in this container return the first that has a cache."""
    for e in ids:
        p = os.path.join(CACHE, f"exp_{e}.npz")
        if os.path.exists(p):
            try:
                return load_exp(e)
            except Exception:
                continue
    return None

def arm_primary_earliest_latest(groups, min_days):
    """Per qualifying container: earliest vs latest same-image_set familiar day.
    Returns per-mouse list of per-container margin records."""
    by_mouse = defaultdict(list)
    for (c, iset), (mouse, days) in groups.items():
        if len(days) < min_days:
            continue
        dA = _exp_or_none(days[0][1]); dB = _exp_or_none(days[-1][1])
        if dA is None or dB is None:
            continue
        r = analyze_pair(dA, dB)
        if r is not None and np.isfinite(r["margin"]):
            by_mouse[int(mouse)].append(r)
    return by_mouse

def arm_allpairs_nested(groups, min_days):
    """Secondary: all C(days,2) same-image_set pairs; pair nested inside animal."""
    by_mouse = defaultdict(list)  # mouse -> list of per-container lists of pair-records
    for (c, iset), (mouse, days) in groups.items():
        if len(days) < min_days:
            continue
        exps = [_exp_or_none(ids) for _, ids in days]
        prs = []
        for i in range(len(exps)):
            for j in range(i + 1, len(exps)):
                if exps[i] is None or exps[j] is None:
                    continue
                r = analyze_pair(exps[i], exps[j])
                if r is not None and np.isfinite(r["margin"]):
                    prs.append(r)
        if prs:
            by_mouse[int(mouse)].append(prs)
    return by_mouse

# =========================================================================
# ANIMAL-CLUSTER BOOTSTRAP
# =========================================================================
def _mouse_value(recs, field):
    return float(np.mean([r[field] for r in recs]))

def cluster_bootstrap(by_mouse, field, n_boot=N_BOOT, seed=SEED):
    mice = sorted(by_mouse)
    if len(mice) == 0:
        return dict(point=float("nan"), ci=[float("nan"), float("nan")], N=0,
                    sigma_A=float("nan"), half_width=float("nan"))
    vals = {m: _mouse_value(by_mouse[m], field) for m in mice}
    point = float(np.mean([vals[m] for m in mice]))
    rng = np.random.default_rng(seed)
    N = len(mice); arr = np.array([vals[m] for m in mice])
    boots = np.empty(n_boot)
    for b in range(n_boot):
        boots[b] = arr[rng.integers(0, N, N)].mean()
    lo, hi = np.percentile(boots, [2.5, 97.5])
    return dict(point=point, ci=[float(lo), float(hi)], N=N,
                sigma_A=float(arr.std(ddof=1)), half_width=float((hi - lo) / 2))

def nested_bootstrap(by_mouse_nested, field, n_boot=N_BOOT, seed=SEED):
    """Animal-cluster with nested pair level: resample mice, then resample that
    mouse's pairs (within each of its containers), average."""
    mice = sorted(by_mouse_nested)
    if len(mice) == 0:
        return dict(point=float("nan"), ci=[float("nan"), float("nan")], N=0,
                    sigma_A=float("nan"), half_width=float("nan"))
    # point: mouse value = mean over containers of mean over pairs
    def mouse_point(conts):
        return float(np.mean([np.mean([r[field] for r in prs]) for prs in conts]))
    point = float(np.mean([mouse_point(by_mouse_nested[m]) for m in mice]))
    rng = np.random.default_rng(seed)
    N = len(mice)
    # precompute per-mouse flattened container pair arrays
    packed = {m: [np.array([r[field] for r in prs]) for prs in by_mouse_nested[m]] for m in mice}
    boots = np.empty(n_boot)
    for b in range(n_boot):
        ms = [mice[i] for i in rng.integers(0, N, N)]
        mv = []
        for m in ms:
            conts = packed[m]
            cvals = []
            for prs in conts:
                k = len(prs)
                cvals.append(prs[rng.integers(0, k, k)].mean())
            mv.append(np.mean(cvals))
        boots[b] = np.mean(mv)
    lo, hi = np.percentile(boots, [2.5, 97.5])
    arr = np.array([mouse_point(by_mouse_nested[m]) for m in mice])
    return dict(point=point, ci=[float(lo), float(hi)], N=N,
                sigma_A=float(arr.std(ddof=1)), half_width=float((hi - lo) / 2))

def delta_from_arm(by_mouse):
    """GO-rule objects for an earliest/latest arm."""
    mice = sorted(by_mouse)
    out = {}
    out["N_mice"] = len(mice)
    out["n_containers"] = int(sum(len(v) for v in by_mouse.values()))
    out["n_cells_total"] = int(sum(r["U"] for v in by_mouse.values() for r in v))
    out["neural"]  = cluster_bootstrap(by_mouse, "neural")
    out["proxy"]   = cluster_bootstrap(by_mouse, "proxy")
    out["pos_comp"] = cluster_bootstrap(by_mouse, "pos_comp")
    out["margin"]  = cluster_bootstrap(by_mouse, "margin")
    # M1 diagnostic (per-mouse means)
    out["m1_pos_align"] = cluster_bootstrap(by_mouse, "m1_pos_align")
    out["m1_neu_align"] = cluster_bootstrap(by_mouse, "m1_neu_align")
    # GO rule evaluation (sign-agnostic reporting)
    neu_ci = out["neural"]["ci"]; mar_ci = out["margin"]["ci"]
    out["GO_neural_excludes_chance"] = bool(neu_ci[0] > 0.5)
    out["GO_margin_ci_excludes_0_positive"] = bool(mar_ci[0] > 0.0)
    out["margin_ci_excludes_0_either"] = bool(mar_ci[0] > 0.0 or mar_ci[1] < 0.0)
    # M1 passes if stable neural alignment >= position-design alignment of stable signal
    out["M1_pass"] = bool(out["m1_neu_align"]["point"] >= out["m1_pos_align"]["point"])
    out["MDE_realized_half_width"] = out["margin"]["half_width"]
    out["MDE_le_0p05"] = bool(out["margin"]["half_width"] <= 0.05)
    out["N_floor_met"] = bool(len(mice) >= N_FLOOR)
    out["VERDICT"] = ("GO_POSITIVE" if (out["GO_neural_excludes_chance"]
                      and out["GO_margin_ci_excludes_0_positive"] and out["M1_pass"])
                      else "NULL_NEGATIVE")
    return out

# =========================================================================
# MAIN
# =========================================================================
def build_manifest():
    import pandas as pd
    e = pd.read_csv(META); e["date"] = pd.to_datetime(e["date_of_acquisition"]).dt.date
    fam = e[e.experience_level == "Familiar"]
    visp = fam[fam.targeted_structure == "VISp"]
    act = fam[fam.passive == False]
    gv = _container_groups(visp); ga = _container_groups(act)
    # Prioritized extraction order so each container's primary pair (earliest+
    # latest) downloads together and becomes analyzable ASAP, VISp primary/
    # secondary before active-only extras. (Order affects download only; the
    # analyze arms are rebuilt from gv/ga independent of this order.)
    order = []
    seen = set()
    def _emit(ids):
        for e in ids:
            if e not in seen:
                seen.add(e); order.append(e)
    # 1) VISp >=3d: earliest+latest pair, container by container
    for (c, iset), (m, days) in gv.items():
        if len(days) >= 3:
            _emit(days[0][1]); _emit(days[-1][1])
    # 2) VISp >=3d: the middle days (secondary all-pairs)
    for (c, iset), (m, days) in gv.items():
        if len(days) >= 3:
            for _, ids in days[1:-1]:
                _emit(ids)
    # 3) active-only >=2d extras (earliest+latest) not already pulled
    for (c, iset), (m, days) in ga.items():
        if len(days) >= 2:
            _emit(days[0][1]); _emit(days[-1][1])
    return order, gv, ga

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["extract", "analyze", "all"], default="all")
    ap.add_argument("--workers", type=int, default=8)
    a = ap.parse_args()
    manifest, gv, ga = build_manifest()
    print(f"[manifest] {len(manifest)} experiments needed", flush=True)
    if a.stage in ("extract", "all"):
        stage_extract(manifest, workers=a.workers)
    if a.stage in ("analyze", "all"):
        n_cached = sum(os.path.exists(os.path.join(CACHE, f"exp_{e}.npz")) for e in manifest)
        print(f"[analyze] {n_cached}/{len(manifest)} experiments cached", flush=True)
        res = {"seed": SEED, "resp_win_s": RESP_WIN, "n_boot": N_BOOT,
               "n_experiments_cached": int(n_cached), "n_experiments_needed": len(manifest),
               "frozen_commit": "8830fde", "note":
               "FROZEN EXP-INDIV-FUNC-V3 held-out-DAY re-id; run once; sign-agnostic."}
        # PRIMARY arm: VISp >=3 familiar days, earliest vs latest
        prim = arm_primary_earliest_latest(gv, min_days=3)
        res["arm_primary_VISp_ge3day_earliest_vs_latest"] = delta_from_arm(prim)
        # SECONDARY arm: VISp >=3 familiar days, all-pairs nested bootstrap
        nested = arm_allpairs_nested(gv, min_days=3)
        sec = {"N_mice": len(nested),
               "n_containers": int(sum(len(v) for v in nested.values())),
               "margin": nested_bootstrap(nested, "margin"),
               "neural": nested_bootstrap(nested, "neural"),
               "proxy":  nested_bootstrap(nested, "proxy")}
        sec["MDE_le_0p05"] = bool(sec["margin"]["half_width"] <= 0.05)
        sec["margin_ci_excludes_0_positive"] = bool(sec["margin"]["ci"][0] > 0.0)
        res["arm_secondary_VISp_ge3day_allpairs_nested"] = sec
        # ACTIVE-ONLY arm: all-areas active familiar, >=2 days, earliest vs latest
        act_arm = arm_primary_earliest_latest(ga, min_days=2)
        res["arm_active_only_allareas_ge2day"] = delta_from_arm(act_arm)
        os.makedirs(os.path.dirname(OUT_JSON), exist_ok=True)
        with open(OUT_JSON, "w") as f:
            json.dump(res, f, indent=2, default=float)
        print("[analyze] wrote", OUT_JSON, flush=True)
        # concise console summary
        for k in ("arm_primary_VISp_ge3day_earliest_vs_latest",
                  "arm_active_only_allareas_ge2day"):
            o = res[k]
            print(f"\n== {k} ==  N={o['N_mice']} containers={o['n_containers']} cells={o['n_cells_total']}")
            print(f"  neural={o['neural']['point']:.3f} CI{o['neural']['ci']}  "
                  f"proxy={o['proxy']['point']:.3f} CI{o['proxy']['ci']}")
            print(f"  pos_comp={o['pos_comp']['point']:.3f}  "
                  f"margin Δ={o['margin']['point']:+.3f} CI{o['margin']['ci']} "
                  f"halfwidth={o['margin']['half_width']:.3f}")
            print(f"  M1 neu_align={o['m1_neu_align']['point']:.3f} "
                  f"pos_align={o['m1_pos_align']['point']:.3f} pass={o['M1_pass']}")
            print(f"  VERDICT={o['VERDICT']}  MDE<=0.05:{o['MDE_le_0p05']} "
                  f"N_floor_met:{o['N_floor_met']}")
        s = json.dumps(res, sort_keys=True, default=float)
        print("\n[hash]", hashlib.sha256(s.encode()).hexdigest()[:16], flush=True)

if __name__ == "__main__":
    main()
