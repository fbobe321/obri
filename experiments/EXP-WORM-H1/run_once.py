#!/usr/bin/env python3
"""EXP-WORM-H1 — DECISIVE RUN-ONCE (post-freeze).

Executes the FROZEN pre-registration experiments/EXP-WORM-H1/DESIGN.md (v2-frozen,
commit 3661d62), cleared by DESIGN_REVIEW_v2.md (CLEAR-TO-BUILD) and the tau-swept
confirmatory power-sim (GO-TO-FREEZE, commit 981e0e7). This is the FIRST time the real
decisive Delta_mm (own-vs-mismatched-ANIMAL advantage on HELD-OUT responses) is computed
— now allowed post-freeze. Run ONCE. No design changes. Preserve whatever emerges.

CPU-only. Read-only on trials.npz / frozen_twin.pkl. Reuses the CELEGANS01/SNSR harness
(power_sim.load_coverage / build_predictors / spearman helpers) exactly as the power-sim.

Implements, per the frozen DESIGN:
  PRIMARY  N2 (individual-specificity): Delta_mm = per-swap (own B-model-on-B) minus
           (foreign A-model-on-B) amp-Spearman, scored on SHARED (stim,resp) held-out
           responders; leave-one-stimulated-identity-out; animal-clustered over the 61,
           swaps nested inside the animal cluster. Leakage-safe (own=B\\s, foreign=A\\s).
  SUPPORT  N1 (generic-anatomy low-rank null): Delta_pop = own minus N1 (reduced-rank
           anatomy-feature->amplitude regression, k in {1,2,3,5,8}, max-over-k strongest
           null), per held instance, animal-clustered. Conjunction: GO needs BOTH nulls.
  GATE A   per-animal within-animal label-shuffle (n=1000, one-sided alpha=0.05,
           BH-FDR q=0.05 across 61); exclude floored animals; report subset AND all-61.
           >21 of 61 excluded -> INCONCLUSIVE (power lost).
  GATE B   null-adequacy: N1 null and foreign null must each clear their own within-animal
           shuffle (BH-FDR within family); else that animal is INCONCLUSIVE for the contrast.
  Sec.5f   train-size covariate: partial-correlation / covariate-regression of per-swap
           advantage on (own_train_size - foreign_train_size); GO requires covariate-
           adjusted Delta_mm to survive > delta_equiv.
  Sec.6    decision rule: GO / BOUNDED-NEGATIVE-DECISIVE / INCONCLUSIVE, delta_equiv=0.0225.

Run:  python3 run_once.py       (writes RESULT.json ; gitignored data)
"""
from __future__ import annotations
import os, sys, json, time, importlib.util, pickle, collections
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CEL = os.path.join(ROOT, "experiments", "EXP-CELEGANS01")
TRIALS = os.path.join(CEL, "cache", "trials.npz")              # READ-ONLY
RESULT_JSON = os.path.join(HERE, "RESULT.json")                # gitignored (data)

# frozen pre-registered constants (DESIGN.md v2-frozen) ----------------------------------
SEED = 20261125
DELTA_EQUIV = 0.0225          # sec.6 equivalence margin (SNSR-01 first-hop +0.0225)
MIN_RESP = 5                  # eligible stim-id needs >=5 distinct responders
MIN_STIM = 11                 # usable animal needs >=11 eligible stim-ids (>=10 train + 1 held)
MIN_SCORE_RESP = 3            # need >=3 responders (with amplitude variance) to amp-Spearman
N_SHUFFLE = 1000              # GATE A/B within-animal label shuffle
ALPHA_PA = 0.05               # per-animal one-sided significance
BH_Q = 0.05                   # Benjamini-Hochberg FDR across the 61
N_BOOT = 5000                 # animal-clustered bootstrap
RANK_KS = [1, 2, 3, 5, 8]     # N1 reduced-rank grid (DESIGN sec.2)
GATE_A_MAX_EXCLUDE = 21       # >21 of 61 excluded -> INCONCLUSIVE (power lost)

# reuse the frozen harness ---------------------------------------------------------------
_spec = importlib.util.spec_from_file_location("ps", os.path.join(HERE, "power_sim.py"))
ps = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(ps)
spearman1 = ps.spearman1
spearman_rows = ps.spearman_rows


# --------------------------------------------------------------- full per-animal Cook map
def load_full_cook_map(qualifying_animals, cook):
    """Per-(animal,stim,resp) pooled-mean dff over ALL Cook-named pairs for the qualifying
    animals (read-only). Needed for N2 shared-responder overlap even where a stim is not
    'eligible' (>=5 responders) for the foreign animal."""
    d = np.load(TRIALS, allow_pickle=True)
    an = d["animals"].astype(str); st = d["stim"].astype(str)
    rs = d["resp"].astype(str); dff = d["dff"].astype(float)
    qa = set(qualifying_animals)
    cell = collections.defaultdict(list)
    for a, s, r, v in zip(an, st, rs, dff):
        if a in qa and s in cook and r in cook:
            cell[(a, s, r)].append(v)
    # per (animal,stim) -> {resp: mean dff}
    amap = collections.defaultdict(dict)
    for (a, s, r), vals in cell.items():
        amap[(a, s)][r] = float(np.mean(vals))
    return amap


# --------------------------------------------------------------- per-animal LOO twin fit
def fit_key_pool(pool, Pgrid, feat):
    """Grid-select (alpha,w_gj) maximizing pooled amp-Spearman on `pool` [(s,r,y)].
    Returns the best key, or None if unfittable."""
    if len(pool) < 3:
        return None
    i_s = [feat["idx"][s] for s, r, y in pool]
    i_r = [feat["idx"][r] for s, r, y in pool]
    yv = np.abs(np.array([y for s, r, y in pool], float))
    best, bk = -2.0, None
    for key, P in Pgrid.items():
        pv = np.abs(P[i_s, i_r])
        rho = spearman1(pv, yv)
        if np.isfinite(rho) and rho > best:
            best, bk = rho, key
    return bk


def precompute_loo_keys(cov, Pgrid, feat):
    """loo_key[(animal, held_stim)] = grid key of the twin fit on that animal's TRAIN stims
    (all its Cook pairs EXCLUDING the held stim). Also full_key[animal] = fit on all stims
    (used as the foreign donor's calibration when it has no held-stim constraint... but for
    symmetry we always use the leave-held-stim-out fit — DESIGN sec.3 'that animal's
    remaining stimulated identities')."""
    loo_key = {}
    per_animal_pairs = {}
    for A in cov["animals"]:
        a = A["animal"]
        # pooled Cook pairs grouped by stim
        by_stim = {}
        for ins in A["instances"]:
            by_stim[ins["stim"]] = [(ins["stim"], r, y)
                                    for r, y in zip(ins["cook_r"], ins["cook_y"])]
        per_animal_pairs[a] = by_stim
        allstims = list(by_stim)
        for held in allstims:
            pool = [p for s in allstims if s != held for p in by_stim[s]]
            loo_key[(a, held)] = fit_key_pool(pool, Pgrid, feat)
    return loo_key, per_animal_pairs


# --------------------------------------------------------------- N1 reduced-rank null
def n1_feature_matrix(stim, resp_list, feat):
    return np.array([ps.n1_features(stim, r, feat) for r in resp_list], float)


def fit_n1(train_rows, feat):
    """Reduced-rank anatomy-feature->amplitude regressions for k in RANK_KS.
    train_rows: list of (stim, [resp], [|y|]). Standardize features on train, truncated-SVD
    to rank k, least-squares map to amplitude. Returns per-k (mean, scale, Vk, beta)."""
    Xs, ys = [], []
    for s, rr, yy in train_rows:
        X = n1_feature_matrix(s, rr, feat)
        Xs.append(X); ys.append(np.abs(np.asarray(yy, float)))
    X = np.vstack(Xs); y = np.concatenate(ys)
    mu = X.mean(0); sd = X.std(0); sd[sd < 1e-12] = 1.0
    Xz = (X - mu) / sd
    U, S, Vt = np.linalg.svd(Xz, full_matrices=False)
    models = {}
    dmax = Vt.shape[0]
    for k in RANK_KS:
        kk = min(k, dmax)
        Vk = Vt[:kk].T                       # (d, kk)
        Z = Xz @ Vk                          # (n, kk)
        Zd = np.column_stack([Z, np.ones(len(Z))])
        beta, *_ = np.linalg.lstsq(Zd, y, rcond=None)
        models[k] = (mu, sd, Vk, beta)
    return models


def n1_predict(models, k, stim, resp_list, feat):
    mu, sd, Vk, beta = models[k]
    X = n1_feature_matrix(stim, resp_list, feat)
    Xz = (X - mu) / sd
    Z = Xz @ Vk
    Zd = np.column_stack([Z, np.ones(len(Z))])
    return Zd @ beta


# --------------------------------------------------------------- scoring primitives
def amp_spearman(pred, meas):
    pred = np.abs(np.asarray(pred, float)); meas = np.abs(np.asarray(meas, float))
    if pred.size < MIN_SCORE_RESP or np.std(pred) < 1e-12 or np.std(meas) < 1e-12:
        return np.nan
    return spearman1(pred, meas)


# --------------------------------------------------------------- build per-animal records
def build_records(cov, Pgrid, feat, loo_key, per_animal_pairs, full_cook):
    """Per animal: scorable held-stim instances with own-model LOO predictions, N1 null
    predictions (max-over-k strongest null), and N2 swaps vs every valid foreign animal."""
    idx = feat["idx"]
    P_by_key = Pgrid
    qa = [A["animal"] for A in cov["animals"]]
    # per-animal eligible stim set + train size (number of eligible stims excluding held)
    elig_stims = {A["animal"]: [ins["stim"] for ins in A["instances"]] for A in cov["animals"]}

    records = {}
    for A in cov["animals"]:
        b = A["animal"]
        inst_recs = []
        for ins in A["instances"]:
            s = ins["stim"]
            rr = list(ins["cook_r"]); yy = np.array(ins["cook_y"], float)
            # scorable?
            if len(rr) < MIN_SCORE_RESP or np.std(np.abs(yy)) < 1e-12:
                continue
            kb = loo_key.get((b, s))
            if kb is None:
                continue
            Pb = P_by_key[kb]
            own_pred = np.array([Pb[idx[s], idx[r]] for r in rr], float)
            own_sk = amp_spearman(own_pred, yy)
            if not np.isfinite(own_sk):
                continue
            inst_recs.append(dict(stim=s, resp=rr, meas=yy,
                                  own_pred=own_pred, own_sk=own_sk,
                                  own_train_size=len(elig_stims[b]) - 1))
        if not inst_recs:
            continue
        # ---- N1 null: fit reduced-rank on this animal's TRAIN (leave-one-stim-out) ----
        for rec in inst_recs:
            held = rec["stim"]
            train_rows = [(ins["stim"], list(ins["cook_r"]), np.array(ins["cook_y"], float))
                          for ins in A["instances"]
                          if ins["stim"] != held and len(ins["cook_r"]) >= 1]
            try:
                models = fit_n1(train_rows, feat)
            except Exception:
                rec["n1_sk"] = np.nan; rec["n1_pred_byk"] = None
                continue
            # strongest null: max-over-k amp-Spearman on the held responders
            sks = {}
            preds = {}
            for k in RANK_KS:
                p = n1_predict(models, k, held, rec["resp"], feat)
                sks[k] = amp_spearman(p, rec["meas"])
                preds[k] = p
            finite = {k: v for k, v in sks.items() if np.isfinite(v)}
            if finite:
                kbest = max(finite, key=finite.get)       # strongest null (max-over-k, primary)
                rec["n1_sk"] = finite[kbest]
                rec["n1_kbest"] = kbest
            else:
                rec["n1_sk"] = np.nan
            rec["n1_pred_byk"] = preds
            # secondary (transparency): k selected by max TRAIN pooled skill (leakage-safe CV)
            tr_sk = {}
            for k in RANK_KS:
                tp, tm = [], []
                for s_, rr_, yy_ in train_rows:
                    if len(rr_) < MIN_SCORE_RESP:
                        continue
                    tp.append(np.abs(n1_predict(models, k, s_, rr_, feat)))
                    tm.append(np.abs(yy_))
                if tp:
                    tr_sk[k] = amp_spearman(np.concatenate(tp), np.concatenate(tm))
            tr_fin = {k: v for k, v in tr_sk.items() if np.isfinite(v)}
            if tr_fin and finite:
                k_cv = max(tr_fin, key=tr_fin.get)
                rec["n1_sk_traincv"] = sks.get(k_cv, np.nan)
            else:
                rec["n1_sk_traincv"] = np.nan
        records[b] = dict(animal=b, instances=inst_recs)

    # ---- N2 swaps: for each held stim in B, every foreign A sharing (stim,resp) ----
    for b, rb in records.items():
        for rec in rb["instances"]:
            s = rec["stim"]; rr = rec["resp"]; yy = rec["meas"]
            swaps = []
            for A in cov["animals"]:
                a = A["animal"]
                if a == b:
                    continue
                amp_a = full_cook.get((a, s))
                if not amp_a:
                    continue
                shared = [r for r in rr if r in amp_a]
                if len(shared) < MIN_SCORE_RESP:
                    continue
                meas_shared = np.array([yy[rr.index(r)] for r in shared], float)
                if np.std(np.abs(meas_shared)) < 1e-12:
                    continue
                # own on shared set (B's LOO model)
                kb = loo_key.get((b, s))
                Pb = Pgrid[kb]
                own_pred = np.array([Pb[feat["idx"][s], feat["idx"][r]] for r in shared], float)
                own_sk = amp_spearman(own_pred, meas_shared)
                # foreign model A, leave-held-stim-out fit (DESIGN sec.3 'remaining')
                ka = loo_key.get((a, s))
                if ka is None:
                    # A did not have s as an eligible held-out target -> fit on all A's stims
                    ka = loo_key.get((a, None))
                    if ka is None:
                        # build A full fit on the fly
                        pool = [p for st, prs in per_animal_pairs[a].items() for p in prs]
                        ka = fit_key_pool(pool, Pgrid, feat)
                        loo_key[(a, None)] = ka
                if ka is None:
                    continue
                Pa = Pgrid[ka]
                for_pred = np.array([Pa[feat["idx"][s], feat["idx"][r]] for r in shared], float)
                for_sk = amp_spearman(for_pred, meas_shared)
                if not (np.isfinite(own_sk) and np.isfinite(for_sk)):
                    continue
                a_train_loo = len(per_animal_pairs[a]) - (1 if s in per_animal_pairs[a] else 0)
                swaps.append(dict(foreign=a, shared=shared,
                                  own_sk=float(own_sk), for_sk=float(for_sk),
                                  delta=float(own_sk - for_sk),
                                  own_train=rec["own_train_size"],
                                  for_train=a_train_loo))
            rec["swaps"] = swaps
    return records


# --------------------------------------------------------------- GATE A/B shuffle machinery
def within_animal_shuffle_p(rec_instances, pred_key, rng):
    """Per-animal one-sided shuffle p for a model whose per-instance prediction is stored
    under `pred_key`. Observed = mean over instances of amp-Spearman(pred, meas). Null =
    within-instance permutation of measured amplitudes (preserves responder-set size and
    the animal's amplitude marginal), 1000 perms. Returns (observed, p_a)."""
    pairs = []
    for r in rec_instances:
        if r.get(pred_key) is None:
            continue
        pred = np.abs(np.asarray(r[pred_key], float))
        meas = np.abs(np.asarray(r["meas"], float))
        if np.isfinite(amp_spearman(pred, meas)):
            pairs.append((pred, meas))
    return batch_shuffle_p(pairs, rng)


def batch_shuffle_p(pairs, rng, nperm=N_SHUFFLE):
    """Vectorized one-sided within-instance shuffle test over a list of (pred, meas) pairs.
    Observed = mean over pairs of amp-Spearman(pred, meas). Null = within-pair permutation
    of meas (preserves each pair's size and amplitude multiset), nperm perms batched via
    spearman_rows. Returns (observed, p_a)."""
    good = [(np.abs(np.asarray(p, float)), np.abs(np.asarray(m, float))) for p, m in pairs]
    good = [(p, m) for p, m in good
            if p.size >= MIN_SCORE_RESP and np.std(p) > 1e-12 and np.std(m) > 1e-12]
    if not good:
        return np.nan, 1.0
    obs = float(np.mean([spearman1(p, m) for p, m in good]))
    null_sum = np.zeros(nperm)
    for p, m in good:
        mm = p.size
        # (nperm, mm) permuted meas
        perm = np.argsort(rng.random((nperm, mm)), axis=1)
        meas_perm = m[perm]
        pred_tile = np.broadcast_to(p, (nperm, mm))
        rhos = spearman_rows(pred_tile, meas_perm)
        rhos = np.where(np.isfinite(rhos), rhos, 0.0)
        null_sum += rhos
    null_mean = null_sum / len(good)
    ge = int(np.sum(null_mean >= obs))
    p_a = (1 + ge) / (1 + nperm)
    return float(obs), float(p_a)



def bh_reject(pvals, q=BH_Q):
    """Benjamini-Hochberg: return boolean reject array at FDR q."""
    p = np.asarray(pvals, float)
    n = len(p)
    order = np.argsort(p)
    thresh = q * (np.arange(1, n + 1)) / n
    passed = p[order] <= thresh
    reject = np.zeros(n, bool)
    if passed.any():
        kmax = np.max(np.where(passed)[0])
        reject[order[:kmax + 1]] = True
    return reject


# --------------------------------------------------------------- animal-clustered bootstrap
def cluster_bootstrap(per_animal_values, rng, n_boot=N_BOOT):
    """per_animal_values: list of 1-D arrays (nested swaps/instances per animal). Point =
    mean over animals of the per-animal mean. CI = cluster bootstrap (resample animals,
    nested resample within)."""
    arrs = [np.asarray(v, float) for v in per_animal_values if len(v) > 0]
    if not arrs:
        return dict(point=np.nan, lo=np.nan, hi=np.nan, n=0)
    per_an_mean = np.array([a.mean() for a in arrs])
    point = float(per_an_mean.mean())
    na = len(arrs)
    boots = np.empty(n_boot)
    for b in range(n_boot):
        ii = rng.integers(0, na, na)
        vals = np.empty(na)
        for t, i in enumerate(ii):
            a = arrs[i]
            jj = rng.integers(0, len(a), len(a))
            vals[t] = a[jj].mean()
        boots[b] = vals.mean()
    return dict(point=point, lo=float(np.percentile(boots, 2.5)),
                hi=float(np.percentile(boots, 97.5)), n=na)


# =================================================================== main
def run():
    t0 = time.time()
    print("[1/6] load coverage (read-only trials.npz) ...")
    cov = ps.load_coverage()
    n_all = len(cov["animals"])
    cook = cov["cook"]
    qa_names = [A["animal"] for A in cov["animals"]]
    full_cook = load_full_cook_map(qa_names, cook)
    tot_inst = sum(A["n_stim"] for A in cov["animals"])
    print(f"      qualifying animals={n_all}  eligible instances={tot_inst}")

    print("[2/6] build twin P-grid + N1 anatomy features ...")
    Pgrid, feat = ps.build_predictors(cov)

    print("[3/6] precompute per-animal leave-one-stim-out twin fits ...")
    loo_key, per_animal_pairs = precompute_loo_keys(cov, Pgrid, feat)

    print("[4/6] build per-animal records (own/N1/N2) ...")
    records = build_records(cov, Pgrid, feat, loo_key, per_animal_pairs, full_cook)
    print(f"      animals with scorable instances={len(records)}")

    # ---- GATE A: own-model per-animal trainability shuffle ----
    print("[5/6] GATE A/B within-animal shuffle (n=1000) ...")
    gateA = {}
    for ai, (b, rb) in enumerate(sorted(records.items())):
        rng = np.random.default_rng(SEED + ai)
        obs, p = within_animal_shuffle_p(rb["instances"], "own_pred", rng)
        gateA[b] = dict(obs=obs, p=p, n_inst=len(rb["instances"]))
    bnames = sorted(gateA)
    pA = [gateA[b]["p"] for b in bnames]
    rejA = bh_reject(pA)
    for b, r in zip(bnames, rejA):
        gateA[b]["pass"] = bool(r)
    qualifying = [b for b in bnames if gateA[b]["pass"]]
    n_excluded = len(bnames) - len(qualifying)
    print(f"      GATE A: {len(qualifying)}/{len(bnames)} pass (excluded {n_excluded})")

    # ---- GATE B: N1 null-adequacy (within N1 family) ----
    gateB_n1 = {}
    for ai, (b, rb) in enumerate(sorted(records.items())):
        rng = np.random.default_rng(SEED + 100000 + ai)
        # N1 strongest-null prediction per instance = the max-over-k prediction; store it
        for rec in rb["instances"]:
            kb = rec.get("n1_kbest")
            if rec.get("n1_pred_byk") and kb is not None:
                rec["n1_pred"] = np.asarray(rec["n1_pred_byk"][kb], float)
            else:
                rec["n1_pred"] = None
        obs, p = within_animal_shuffle_p(rb["instances"], "n1_pred", rng)
        gateB_n1[b] = dict(obs=obs, p=p)
    pB1 = [gateB_n1[b]["p"] for b in bnames]
    rejB1 = bh_reject(pB1)
    for b, r in zip(bnames, rejB1):
        gateB_n1[b]["pass"] = bool(r)

    # ---- GATE B: N2 foreign null-adequacy (within N2-foreign family) ----
    # foreign per-animal observed skill = mean over swaps of for_sk; shuffle permutes the
    # shared measured amplitudes per swap and recomputes foreign amp-Spearman.
    gateB_n2 = {}
    idx = feat["idx"]
    for ai, (b, rb) in enumerate(sorted(records.items())):
        rng = np.random.default_rng(SEED + 200000 + ai)
        swaps_all = []
        for rec in rb["instances"]:
            s = rec["stim"]
            for sw in rec.get("swaps", []):
                ka = loo_key.get((sw["foreign"], s)) or loo_key.get((sw["foreign"], None))
                Pa = Pgrid[ka]
                fp = np.array([Pa[idx[s], idx[r]] for r in sw["shared"]], float)
                mv = np.array([rec["meas"][rec["resp"].index(r)] for r in sw["shared"]], float)
                swaps_all.append((fp, mv))
        if not swaps_all:
            gateB_n2[b] = dict(obs=np.nan, p=1.0, pass_=False, n_swaps=0)
            continue
        obs, p = batch_shuffle_p(swaps_all, rng)
        gateB_n2[b] = dict(obs=float(obs), p=float(p), n_swaps=len(swaps_all))
    pB2 = [gateB_n2[b]["p"] for b in bnames]
    rejB2 = bh_reject(pB2)
    for b, r in zip(bnames, rejB2):
        gateB_n2[b]["pass_"] = bool(r)

    # ---- assemble Delta_mm (N2 primary) and Delta_pop (N1 supporting) ----
    print("[6/6] aggregate Delta_mm / Delta_pop + decision rule ...")
    rng = np.random.default_rng(SEED + 777)

    def animal_delta_mm(bset, require_B=True):
        vals = []
        used = []
        for b in bset:
            rb = records[b]
            if require_B and not gateB_n2[b].get("pass_", False):
                continue
            sw_deltas = [sw["delta"] for rec in rb["instances"] for sw in rec.get("swaps", [])]
            if sw_deltas:
                vals.append(np.array(sw_deltas, float)); used.append(b)
        return vals, used

    def animal_delta_pop(bset, require_B=True):
        vals = []; used = []
        for b in bset:
            rb = records[b]
            if require_B and not gateB_n1[b].get("pass", False):
                continue
            d = [rec["own_sk"] - rec["n1_sk"] for rec in rb["instances"]
                 if np.isfinite(rec.get("n1_sk", np.nan))]
            if d:
                vals.append(np.array(d, float)); used.append(b)
        return vals, used

    # primary: GATE-A-qualifying AND GATE-B-N2-adequate
    mm_q_vals, mm_q_used = animal_delta_mm(qualifying, require_B=True)
    mm_q = cluster_bootstrap(mm_q_vals, np.random.default_rng(SEED + 1))
    # all-61 (GATE-A ignored, GATE-B-N2 ignored) robustness
    mm_all_vals, mm_all_used = animal_delta_mm(bnames, require_B=False)
    mm_all = cluster_bootstrap(mm_all_vals, np.random.default_rng(SEED + 2))
    # GATE-A-qualifying but GATE-B ignored (subset-vs-all sign/sig agreement uses this + all)
    mm_qA_vals, mm_qA_used = animal_delta_mm(qualifying, require_B=False)
    mm_qA = cluster_bootstrap(mm_qA_vals, np.random.default_rng(SEED + 3))

    pop_q_vals, pop_q_used = animal_delta_pop(qualifying, require_B=True)
    pop_q = cluster_bootstrap(pop_q_vals, np.random.default_rng(SEED + 4))
    pop_all_vals, pop_all_used = animal_delta_pop(bnames, require_B=False)
    pop_all = cluster_bootstrap(pop_all_vals, np.random.default_rng(SEED + 5))

    # secondary Delta_pop with train-CV-selected k (leakage-safe CV reading of N1)
    def animal_delta_pop_cv(bset):
        vals = []
        for b in bset:
            d = [rec["own_sk"] - rec["n1_sk_traincv"] for rec in records[b]["instances"]
                 if np.isfinite(rec.get("n1_sk_traincv", np.nan))]
            if d:
                vals.append(np.array(d, float))
        return vals
    pop_cv_q = cluster_bootstrap(animal_delta_pop_cv(qualifying), np.random.default_rng(SEED + 44))

    # ---- sec.5f train-size covariate on the PRIMARY N2 arm ----
    # pool all swaps on the primary set; partial-corr of delta with (own_train - for_train),
    # and covariate-adjusted animal-clustered Delta_mm (residual + slope*mean-diff... we
    # report the intercept-style adjusted mean = mean(delta) - slope*mean(dsize)).
    sw_delta, sw_dsize, sw_animal = [], [], []
    for b in mm_q_used:
        for rec in records[b]["instances"]:
            for sw in rec.get("swaps", []):
                sw_delta.append(sw["delta"])
                sw_dsize.append(sw["own_train"] - sw["for_train"])
                sw_animal.append(b)
    sw_delta = np.array(sw_delta, float); sw_dsize = np.array(sw_dsize, float)
    cov_report = dict(n_swaps=int(len(sw_delta)))
    if len(sw_delta) > 3 and np.std(sw_dsize) > 1e-9:
        # partial correlation (delta ~ dsize)
        pr = float(np.corrcoef(sw_delta, sw_dsize)[0, 1])
        # OLS slope
        A_ = np.column_stack([sw_dsize, np.ones(len(sw_dsize))])
        beta, *_ = np.linalg.lstsq(A_, sw_delta, rcond=None)
        slope, intercept = float(beta[0]), float(beta[1])
        resid = sw_delta - (slope * sw_dsize)      # remove train-size component
        # covariate-adjusted per-animal Delta_mm (residual, animal-clustered)
        adj_vals = []
        for b in mm_q_used:
            rv = [resid[i] for i in range(len(sw_animal)) if sw_animal[i] == b]
            if rv:
                adj_vals.append(np.array(rv, float))
        adj = cluster_bootstrap(adj_vals, np.random.default_rng(SEED + 6))
        cov_report.update(partial_corr=pr, ols_slope=slope, ols_intercept=intercept,
                          adjusted_delta_mm=adj)
    else:
        cov_report.update(partial_corr=None, note="insufficient train-size variance")

    # ============================= DECISION RULE (frozen sec.6) =============================
    verdict = "INCONCLUSIVE"
    licenses = ""
    reasons = []

    # power-loss gate
    if n_excluded > GATE_A_MAX_EXCLUDE:
        verdict = "INCONCLUSIVE"
        reasons.append(f"GATE A excluded {n_excluded} > {GATE_A_MAX_EXCLUDE} of 61 -> power lost")

    # subset-vs-all-61 agreement (sign + significance) on Delta_mm
    def sig_sign(ci):
        if not np.isfinite(ci["lo"]) or not np.isfinite(ci["hi"]):
            return 0
        if ci["lo"] > 0:
            return 1
        if ci["hi"] < 0:
            return -1
        return 0
    agree = (sig_sign(mm_qA) == sig_sign(mm_all))

    mm = mm_q  # primary decisive statistic (GATE-A + GATE-B-N2 gated)
    pop = pop_q
    n1_beats = bool(np.isfinite(pop["lo"]) and pop["lo"] > 0)   # own beats N1 (Delta_pop CI>0)
    mm_lo, mm_hi = mm["lo"], mm["hi"]

    if n_excluded <= GATE_A_MAX_EXCLUDE:
        cov_adj = cov_report.get("adjusted_delta_mm")
        cov_survives = bool(cov_adj and np.isfinite(cov_adj["lo"]) and cov_adj["lo"] > DELTA_EQUIV) \
            if cov_adj else None
        if np.isfinite(mm_lo) and mm_lo > DELTA_EQUIV and n1_beats and agree and cov_survives:
            verdict = "GO"
            licenses = ("Individual-specificity detected: across-animal pooling (S1) was a binding "
                        "limiter. REFRAMES (not overturns) the scoped convergent negative. Does NOT "
                        "license individual-wiring reconstruction (connectome stays generic). REQUIRES "
                        "INDEPENDENT ADVERSARIAL REVIEW before any promotion.")
        elif np.isfinite(mm_hi) and mm_hi < DELTA_EQUIV and agree:
            verdict = "BOUNDED-NEGATIVE-DECISIVE"
            licenses = ("S1 across-animal pooling is NOT the sole binding constraint. Routes forward to "
                        "H3/A2 calcium re-scoring (exclude S2 next), NOT to MMB/B1. S2-confounded per "
                        "the frozen asymmetry; connectome stays generic.")
        else:
            verdict = "INCONCLUSIVE"
            if not agree:
                reasons.append("subset-vs-all-61 sign/significance disagree")
            if not (np.isfinite(mm_hi) and mm_hi < DELTA_EQUIV) and not (np.isfinite(mm_lo) and mm_lo > DELTA_EQUIV):
                reasons.append("Delta_mm CI straddles delta_equiv (neither GO nor bounded-negative)")
            licenses = "Training-limited / underpowered: report the bound, retire the endpoint, fork stays open."

    result = dict(
        experiment="EXP-WORM-H1", step="DECISIVE RUN-ONCE (post-freeze)",
        design="experiments/EXP-WORM-H1/DESIGN.md (v2-frozen, 3661d62)",
        date="2026-11-25", seed=SEED, runtime_sec=round(time.time() - t0, 1),
        delta_equiv=DELTA_EQUIV,
        coverage=dict(qualifying_animals=n_all, eligible_instances=tot_inst,
                      animals_with_scorable=len(records)),
        gate_A=dict(n_pass=len(qualifying), n_excluded=n_excluded, max_exclude=GATE_A_MAX_EXCLUDE,
                    power_lost=bool(n_excluded > GATE_A_MAX_EXCLUDE),
                    per_animal={b: gateA[b] for b in bnames}),
        gate_B_n1=dict(n_pass=int(sum(gateB_n1[b]["pass"] for b in bnames)),
                       per_animal={b: gateB_n1[b] for b in bnames}),
        gate_B_n2=dict(n_pass=int(sum(gateB_n2[b].get("pass_", False) for b in bnames)),
                       per_animal={b: gateB_n2[b] for b in bnames}),
        delta_mm_primary=dict(gated_GATEA_and_GATEBn2=mm_q, n_animals=mm_q["n"],
                              used_animals=mm_q_used),
        delta_mm_robustness=dict(all61=mm_all, gateA_only=mm_qA,
                                 subset_vs_all_agree=bool(agree),
                                 all61_sign=sig_sign(mm_all), gateA_sign=sig_sign(mm_qA)),
        delta_pop_supporting=dict(gated=pop_q, all61=pop_all, own_beats_N1=n1_beats,
                                  traincv_k_gated=pop_cv_q,
                                  n1_reading="primary=max-over-k strongest null; secondary=train-CV k"),
        train_size_covariate=cov_report,
        verdict=verdict, verdict_reasons=reasons, licenses=licenses,
    )
    with open(RESULT_JSON, "w") as f:
        json.dump(result, f, indent=2, default=float)

    # ---- console summary ----
    print("\n" + "=" * 76)
    print("EXP-WORM-H1 DECISIVE RUN-ONCE — VERDICT")
    print("=" * 76)
    print(f"  delta_equiv                     = {DELTA_EQUIV}")
    print(f"  GATE A pass                     = {len(qualifying)}/61  (excluded {n_excluded})")
    print(f"  GATE B-N1 pass                  = {result['gate_B_n1']['n_pass']}/61")
    print(f"  GATE B-N2 pass                  = {result['gate_B_n2']['n_pass']}/61")
    print(f"  PRIMARY Delta_mm (gated)        = {mm_q['point']:+.4f}  CI[{mm_q['lo']:+.4f},{mm_q['hi']:+.4f}]  (n={mm_q['n']} animals)")
    print(f"  Delta_mm all-61                 = {mm_all['point']:+.4f}  CI[{mm_all['lo']:+.4f},{mm_all['hi']:+.4f}]")
    print(f"  Delta_mm GATE-A-only            = {mm_qA['point']:+.4f}  CI[{mm_qA['lo']:+.4f},{mm_qA['hi']:+.4f}]")
    print(f"  subset-vs-all-61 agree          = {agree}")
    print(f"  SUPPORT Delta_pop (own-N1,maxk) = {pop_q['point']:+.4f}  CI[{pop_q['lo']:+.4f},{pop_q['hi']:+.4f}]  own_beats_N1={n1_beats}")
    print(f"  Delta_pop (own-N1, train-CV k)  = {pop_cv_q['point']:+.4f}  CI[{pop_cv_q['lo']:+.4f},{pop_cv_q['hi']:+.4f}]")
    ca = cov_report.get("adjusted_delta_mm")
    if ca:
        print(f"  covariate-adjusted Delta_mm     = {ca['point']:+.4f}  CI[{ca['lo']:+.4f},{ca['hi']:+.4f}]  partial_corr={cov_report['partial_corr']:+.3f}")
    print(f"  >>> VERDICT: {verdict}")
    if reasons:
        print("      reasons:", "; ".join(reasons))
    print("      licenses:", licenses)
    print(f"  wrote {RESULT_JSON}  ({result['runtime_sec']}s)")
    return result


if __name__ == "__main__":
    run()
