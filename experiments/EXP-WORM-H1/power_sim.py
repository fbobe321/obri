#!/usr/bin/env python3
"""EXP-WORM-H1 — tau-swept CONFIRMATORY POWER SIMULATION (first gated BUILD step).

Pre-registered by experiments/EXP-WORM-H1/DESIGN.md (v2-frozen) and cleared by
DESIGN_REVIEW_v2.md (CLEAR-TO-BUILD). This is a SELF-GATING abort step: it returns
GO-TO-FREEZE iff MDE(tau_max) < delta_equiv on the primary own-vs-null ADVANTAGE, else
NO-GO-TO-BUILD. CPU-only. Read-only on trials.npz. No real-response decisive scoring.

=========================  CRITICAL LEAKAGE RULE  =============================
This step MUST NOT compute or peek at the real decisive Delta_mm (own-vs-mismatched-
ANIMAL advantage scored on HELD-OUT responses) — that is the POST-FREEZE run-once.
What this script computes, all leakage-safe:
  * tau_hat  : the between-animal SD of the TRAIN-ONLY own-minus-N1 advantage
               (own-train-skill - generic-anatomy-null-train-skill), bias-corrected
               for within-animal sampling. Uses NO held-out responses, and the null is
               the GENERIC-anatomy N1 null, never a foreign animal. (DESIGN sec.4 route 1.)
  * s_a      : the within-animal sampling SE of a per-animal advantage ESTIMATE, from a
               SYNTHETIC noise simulation calibrated to the measured two-level noise
               (intra single-trial reliability rho=0.61) on the REAL coverage. Pure
               synthetic noise; no real held-out response value is ever scored.
No own-vs-foreign (N2) held-out contrast is ever evaluated. No Delta_mm number exists
anywhere in this file or its output.
==============================================================================

MDE(tau) = (z_0.975 + z_0.80) * sigma_between(tau) / sqrt(N_c)
         = 2.80 * sigma_between(tau) / sqrt(N_c)
sigma_between(tau) = sqrt(tau^2 + s_a^2)
GATE: MDE(tau_max) < delta_equiv (= +0.0225)  ->  GO-TO-FREEZE ; else NO-GO-TO-BUILD.

Run:  python3 power_sim.py          (writes POWER_SIM_RESULT.json ; gitignored data)
"""
from __future__ import annotations
import os, sys, json, time, importlib.util, pickle, collections
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
CEL = os.path.join(ROOT, "experiments", "EXP-CELEGANS01")
TRIALS = os.path.join(CEL, "cache", "trials.npz")              # READ-ONLY
FROZEN_TWIN = os.path.join(CEL, "cache", "frozen_twin.pkl")    # READ-ONLY (generic Cook connectome)
RESULT_JSON = os.path.join(HERE, "POWER_SIM_RESULT.json")      # gitignored

# ---- frozen pre-registered constants (DESIGN.md v2-frozen) ----
SEED = 20261125
DELTA_EQUIV = 0.0225          # sec.6 pre-registered equivalence margin (SNSR-01 first-hop +0.0225)
Z_SUM = 2.80                  # z_0.975 + z_0.80 (two-sided alpha=0.05, power 0.80)
RHO_INTRA = 0.61              # measured intra-animal single-trial reliability (B1_FEASIBILITY_STUDY)
MIN_RESP = 5                  # eligible stim-id needs >=5 distinct responders
MIN_STIM = 11                 # usable animal needs >=11 eligible stim-ids (>=10 train + 1 held)
# twin 3-scalar grid (frozen CELEGANS01 twin parameterization)
ALPHA_GRID = [0.3, 0.5, 0.7, 0.85, 0.95]
WGJ_GRID = [0.0, 0.5, 1.0, 2.0]
GABA = {"AVL", "DD1", "DD2", "DD3", "DD4", "DD5", "DD6", "DVB", "RIS",
        "RMED", "RMEL", "RMER", "RMEV", "VD1", "VD2", "VD3", "VD4", "VD5",
        "VD6", "VD7", "VD8", "VD9", "VD10", "VD11", "VD12", "VD13"}

_cc_spec = importlib.util.spec_from_file_location(
    "celegans_connectome", os.path.join(CEL, "celegans_connectome.py"))
cc = importlib.util.module_from_spec(_cc_spec)
_cc_spec.loader.exec_module(cc)


# --------------------------------------------------------------- fast vectorized spearman
def _rank(a, axis=-1):
    """Average-rank along axis (ties -> mean rank)."""
    order = np.argsort(a, axis=axis, kind="mergesort")
    ranks = np.empty_like(order, dtype=float)
    n = a.shape[axis]
    expand = np.arange(n)
    np.put_along_axis(ranks, order, np.broadcast_to(expand.astype(float), a.shape), axis=axis)
    # tie handling (approximate: amplitudes are near-continuous; ties rare)
    return ranks


def spearman_rows(X, Y):
    """Row-wise Spearman rho for two (B,m) arrays -> (B,) correlations."""
    rx = _rank(X, axis=1); ry = _rank(Y, axis=1)
    rx = rx - rx.mean(1, keepdims=True); ry = ry - ry.mean(1, keepdims=True)
    num = (rx * ry).sum(1)
    den = np.sqrt((rx**2).sum(1) * (ry**2).sum(1))
    out = np.full(num.shape, np.nan)
    ok = den > 0
    out[ok] = num[ok] / den[ok]
    return out


def spearman1(x, y):
    x = np.asarray(x, float); y = np.asarray(y, float)
    if x.size < 3 or np.std(x) < 1e-12 or np.std(y) < 1e-12:
        return np.nan
    return float(spearman_rows(x[None, :], y[None, :])[0])


# --------------------------------------------------------------- data (READ-ONLY)
def load_coverage():
    """Per-(animal,stim,resp) pooled mean dff + the pre-registered coverage grain.
    Returns qualifying-animal structures used by both tau_hat (real predictors) and the
    s_a noise sim (real responder-set sizes). NEVER computes own-vs-foreign."""
    d = np.load(TRIALS, allow_pickle=True)
    an = d["animals"].astype(str); st = d["stim"].astype(str)
    rs = d["resp"].astype(str); dff = d["dff"].astype(float)
    cell = collections.defaultdict(list)
    for a, s, r, v in zip(an, st, rs, dff):
        cell[(a, s, r)].append(v)
    mean = {k: float(np.mean(v)) for k, v in cell.items()}
    ntr = {k: len(v) for k, v in cell.items()}
    # readout noise diagnostics (within-cell trial SD, cells with >=2 trials)
    sds = [np.std(v, ddof=1) for v in cell.values() if len(v) >= 2]
    sigma_w_med = float(np.median(sds)); sigma_w_mean = float(np.mean(sds))
    frac_single = float(np.mean([t == 1 for t in ntr.values()]))
    # signal magnitude pool across Cook-named pairs (for the noise-sim truth distribution)
    twin = pickle.load(open(FROZEN_TWIN, "rb"))
    names = twin["names"]; cook = set(names)
    sig_pool = np.array([m for (a, s, r), m in mean.items() if s in cook and r in cook], float)
    # coverage grain: eligibility = stim-id with >=5 DISTINCT responders (any responder)
    by_an = collections.defaultdict(lambda: collections.defaultdict(set))
    by_an_cook = collections.defaultdict(lambda: collections.defaultdict(dict))
    for (a, s, r), m in mean.items():
        by_an[a][s].add(r)
        if s in cook and r in cook:
            by_an_cook[a][s][r] = m
    animals = []
    for a, sd in by_an.items():
        elig = sorted(s for s, R in sd.items() if len(R) >= MIN_RESP)
        if len(elig) < MIN_STIM:
            continue
        inst = []
        for s in elig:
            m_all = len(sd[s])                      # coverage-grain responder count
            cookresp = by_an_cook[a].get(s, {})     # Cook-scored responders (for twin/N1)
            inst.append(dict(stim=s, m_all=m_all,
                             cook_r=list(cookresp.keys()),
                             cook_y=np.array([cookresp[r] for r in cookresp], float)))
        animals.append(dict(animal=a, instances=inst, n_stim=len(elig)))
    return dict(animals=animals, names=names, twin=twin,
                sigma_w_med=sigma_w_med, sigma_w_mean=sigma_w_mean,
                frac_single=frac_single, sig_pool=sig_pool, mean=mean, cook=cook)


# --------------------------------------------------------------- twin P grid + N1 features
def build_predictors(cov):
    names = cov["names"]; twin = cov["twin"]
    chem = np.array(twin["chem"]); gap = np.array(twin["gap"])
    idx = {n: i for i, n in enumerate(names)}
    # 20 propagation operators (generic connectome; animal-independent) — precompute once
    Pgrid = {}
    for al in ALPHA_GRID:
        for wg in WGJ_GRID:
            W = cc.signed_weight(names, chem, gap, wg)
            Pgrid[(al, wg)] = cc.propagate(W, al)
    # generic-anatomy node features for the N1 null (Cook only; no per-animal calibration)
    sign = np.array([-1.0 if nm in GABA else 1.0 for nm in names])
    Wsig = sign[:, None] * chem + 1.0 * gap
    indeg = (chem > 0).sum(0) + (gap > 0).sum(0)
    outdeg = (chem > 0).sum(1) + (gap > 0).sum(1)
    syn_in = (chem + gap).sum(0)
    feat = dict(idx=idx, Wsig=Wsig, chem=chem, gap=gap,
                indeg=indeg, outdeg=outdeg, syn_in=syn_in)
    return Pgrid, feat


def n1_features(s, r, feat):
    """Generic-anatomy feature vector for (stim s -> responder r) from the Cook connectome
    only (DESIGN sec.2 N1 input: out-edge / sign / degree profile). No per-animal info."""
    idx = feat["idx"]
    i, j = idx[s], idx[r]
    return [feat["Wsig"][i, j], abs(feat["chem"][i, j]), feat["gap"][i, j],
            feat["outdeg"][i], feat["indeg"][j], np.log1p(feat["syn_in"][j])]


# --------------------------------------------------------------- tau_hat (leakage-safe, train-only)
def per_animal_train_advantage(cov, Pgrid, feat):
    """For each qualifying animal: own-train-skill (3-scalar twin, grid-fit on this
    animal's stims) MINUS N1-null-train-skill (generic-anatomy feature regression),
    per-stim amp-Spearman averaged. TRAIN-fold / in-sample only; NO held-out responses,
    NO foreign animal. Returns per-animal advantage and its within-animal per-stim SD."""
    rows = []
    pred_corr_samples = []   # for empirical rho_pp (twin vs N1 predictor geometry)
    for A in cov["animals"]:
        stims = [ins for ins in A["instances"] if len(ins["cook_r"]) >= 3]
        if len(stims) < 3:
            continue
        # pool train pairs (all this animal's Cook (s,r) with mean dff)
        pool = [(ins["stim"], r, y) for ins in stims
                for r, y in zip(ins["cook_r"], ins["cook_y"])]
        # ---- own twin: grid-search (alpha,w_gj) maximizing pooled amp-Spearman on train ----
        best, best_key = -2.0, None
        for key, P in Pgrid.items():
            i_s = [feat["idx"][s] for s, r, y in pool]
            i_r = [feat["idx"][r] for s, r, y in pool]
            pv = np.abs(P[i_s, i_r]); yv = np.abs([y for s, r, y in pool])
            rho = spearman1(pv, yv)
            if np.isfinite(rho) and rho > best:
                best, best_key = rho, key
        P = Pgrid[best_key]
        # ---- N1 null: generic-anatomy feature regression, fit on this animal's train ----
        X = np.array([n1_features(s, r, feat) for s, r, y in pool], float)
        y = np.abs([y for s, r, y in pool])
        Xd = np.column_stack([X, np.ones(len(X))])
        coef, *_ = np.linalg.lstsq(Xd, y, rcond=None)
        # ---- per-stim amp-Spearman for own and N1 ----
        own_sk, nul_sk = [], []
        for ins in stims:
            rr = ins["cook_r"]; yy = np.abs(ins["cook_y"])
            if len(rr) < 3 or np.std(yy) < 1e-12:
                continue
            i_s = feat["idx"][ins["stim"]]
            pv = np.abs([P[i_s, feat["idx"][r]] for r in rr])
            Xi = np.array([n1_features(ins["stim"], r, feat) for r in rr], float)
            nv = np.column_stack([Xi, np.ones(len(Xi))]) @ coef
            so = spearman1(pv, yy); sn = spearman1(np.abs(nv), yy)
            if np.isfinite(so):
                own_sk.append(so)
            if np.isfinite(sn):
                nul_sk.append(sn)
            cpp = spearman1(pv, np.abs(nv))     # twin-vs-N1 predictor geometry
            if np.isfinite(cpp):
                pred_corr_samples.append(cpp)
        if len(own_sk) < 3 or len(nul_sk) < 3:
            continue
        # per-stim paired advantage spread (align on stims with both defined)
        k = min(len(own_sk), len(nul_sk))
        adv_stim = np.array(own_sk[:k]) - np.array(nul_sk[:k])
        adv_mean = float(np.mean(own_sk) - np.mean(nul_sk))
        n_a = len(adv_stim)
        s_a_train_var = float(np.var(adv_stim, ddof=1)) / n_a if n_a > 1 else 0.0
        rows.append(dict(animal=A["animal"], own=float(np.mean(own_sk)),
                         nul=float(np.mean(nul_sk)), adv=adv_mean,
                         n_stim=n_a, s_a_train_var=s_a_train_var))
    adv = np.array([r["adv"] for r in rows])
    tau_raw_var = float(np.var(adv, ddof=1))
    mean_within = float(np.mean([r["s_a_train_var"] for r in rows]))
    tau2 = max(0.0, tau_raw_var - mean_within)       # bias-corrected
    tau_hat = float(np.sqrt(tau2))
    # bootstrap over animals -> upper-90% bound of tau_hat (tau_max)
    rng = np.random.default_rng(SEED)
    boots = []
    sv = np.array([r["s_a_train_var"] for r in rows])
    for _ in range(4000):
        ii = rng.integers(0, len(adv), len(adv))
        v = float(np.var(adv[ii], ddof=1)) - float(np.mean(sv[ii]))
        boots.append(np.sqrt(max(0.0, v)))
    tau_max = float(np.percentile(boots, 90))
    rho_pp = float(np.median(pred_corr_samples)) if pred_corr_samples else 0.0
    return dict(rows=rows, n_animals=len(rows), tau_raw_sd=float(np.sqrt(tau_raw_var)),
                mean_within_var=mean_within, tau_hat=tau_hat, tau_max=tau_max,
                tau_boot_lo=float(np.percentile(boots, 10)),
                rho_pp_emp=rho_pp, adv_mean=float(np.mean(adv)))


# --------------------------------------------------------------- s_a (synthetic noise sim)
def _sigma_e_for_reliability(sig_pool, rho_intra, rng):
    """Calibrate readout-noise SD (signed space) so that single-trial test-retest
    reliability of the amplitude == rho_intra, on magnitudes drawn from the real pool."""
    base = np.abs(sig_pool)
    base = base[base > 0]
    sd_sig = float(np.std(sig_pool))
    # analytic start: reliability = var(g)/(var(g)+sigma_e^2) in signed space
    sigma_e = sd_sig * np.sqrt((1 - rho_intra) / rho_intra)
    return float(sigma_e), sd_sig


def sim_sigma_pair(m, sig_pool, sigma_e, rho_skill, rho_pp, B, rng):
    """Synthetic per-instance paired-difference SD of (skill_own - skill_null) for a
    responder-set of size m, under measured single-trial noise. H0: own and null have
    EQUAL true skill rho_skill; mutual predictor correlation rho_pp. No real responses."""
    pool = np.abs(sig_pool); pool = pool[pool > 0]
    # true signed signal and single-trial measured amplitude
    a_true = pool[rng.integers(0, len(pool), size=(B, m))]
    g = a_true * rng.choice([-1.0, 1.0], size=(B, m))
    meas_amp = np.abs(g + rng.normal(0, sigma_e, size=(B, m)))
    # amplitude-rank latent the predictors partially track
    z = _rank(a_true, axis=1); z = (z - z.mean(1, keepdims=True)) / (z.std(1, keepdims=True) + 1e-12)
    u = rng.normal(size=(B, m))                      # shared non-signal (anatomy both see)
    vo = rng.normal(size=(B, m)); vn = rng.normal(size=(B, m))
    resid_o = np.sqrt(rho_pp) * u + np.sqrt(1 - rho_pp) * vo
    resid_n = np.sqrt(rho_pp) * u + np.sqrt(1 - rho_pp) * vn
    own = rho_skill * z + np.sqrt(1 - rho_skill**2) * resid_o
    nul = rho_skill * z + np.sqrt(1 - rho_skill**2) * resid_n
    adv = spearman_rows(np.abs(own), meas_amp) - spearman_rows(np.abs(nul), meas_amp)
    adv = adv[np.isfinite(adv)]
    return float(np.std(adv, ddof=1))


def estimate_s_a(cov, rho_pp_emp, B=4000):
    """Pooled within-animal sampling SE s_a of the per-animal advantage, from the noise
    sim on the REAL per-animal instance sizes. Reports conservative/headline/optimistic
    over the predictor-similarity rho_pp and a skill grid."""
    rng = np.random.default_rng(SEED + 7)
    sigma_e, sd_sig = _sigma_e_for_reliability(cov["sig_pool"], RHO_INTRA, rng)
    # representative responder-set sizes (coverage grain) and per-animal instance counts
    m_vals = sorted({ins["m_all"] for A in cov["animals"] for ins in A["instances"]})
    m_grid = np.unique(np.clip(np.array(m_vals), 5, 200))
    rho_pp_cases = {"conservative_indep": 0.0,
                    "headline_emp": float(np.clip(rho_pp_emp, 0.0, 0.95)),
                    "optimistic_high": 0.6}
    skill_grid = [0.20, 0.35, 0.50]
    out = {}
    for label, rpp in rho_pp_cases.items():
        # sigma_pair(m) averaged over the skill grid (near-H0; weakly skill-dependent)
        sp_of_m = {}
        for m in m_grid:
            vals = [sim_sigma_pair(int(m), cov["sig_pool"], sigma_e, rs, rpp, B, rng)
                    for rs in skill_grid]
            sp_of_m[int(m)] = float(np.mean(vals))
        # per-animal s_a = sigma_pair(mean m) / sqrt(n_instances); pool across animals
        s_a_sq = []
        for A in cov["animals"]:
            ms = [ins["m_all"] for ins in A["instances"]]
            n_a = len(ms)
            sp = np.mean([sp_of_m[int(np.clip(m, 5, 200))] for m in ms])
            s_a_sq.append((sp / np.sqrt(n_a))**2)
        out[label] = dict(rho_pp=rpp, s_a=float(np.sqrt(np.mean(s_a_sq))),
                          sigma_pair_at_median_m=float(sp_of_m[int(np.median(list(sp_of_m)))]),
                          sigma_pair_min=float(min(sp_of_m.values())),
                          sigma_pair_max=float(max(sp_of_m.values())))
    return dict(sigma_e=sigma_e, signal_sd=sd_sig, skill_grid=skill_grid, cases=out)


# --------------------------------------------------------------- MDE + gate
def mde(sigma_between, n_c):
    return Z_SUM * sigma_between / np.sqrt(n_c)


def run():
    t0 = time.time()
    print("[1/4] loading coverage (read-only trials.npz) ...")
    cov = load_coverage()
    n_c = len(cov["animals"])
    tot_inst = sum(A["n_stim"] for A in cov["animals"])
    resp_med = int(np.median([ins["m_all"] for A in cov["animals"] for ins in A["instances"]]))
    print(f"      qualifying animals N_c={n_c}  instances={tot_inst}  responders/instance median={resp_med}")

    print("[2/4] building twin P grid + N1 anatomy features ...")
    Pgrid, feat = build_predictors(cov)

    print("[3/4] tau_hat: leakage-safe TRAIN-ONLY own-minus-N1 advantage heterogeneity ...")
    tau = per_animal_train_advantage(cov, Pgrid, feat)
    print(f"      tau_raw_sd={tau['tau_raw_sd']:.4f}  bias(mean within var)={tau['mean_within_var']:.5f}"
          f"  -> tau_hat={tau['tau_hat']:.4f}  tau_max(90%)={tau['tau_max']:.4f}  rho_pp_emp={tau['rho_pp_emp']:.3f}")

    print("[4/4] s_a: synthetic two-level noise sim on real coverage (no held-out scoring) ...")
    sa = estimate_s_a(cov, tau["rho_pp_emp"])
    s_a_head = sa["cases"]["headline_emp"]["s_a"]
    s_a_cons = sa["cases"]["conservative_indep"]["s_a"]
    print(f"      s_a headline(rho_pp={sa['cases']['headline_emp']['rho_pp']:.2f})={s_a_head:.4f}"
          f"   conservative(indep)={s_a_cons:.4f}")

    # ---- MDE(tau) sweep anchored to the own-vs-null ADVANTAGE, N_c clustered ----
    tau_max = tau["tau_max"]
    tau_sweep = sorted(set(np.round(np.concatenate([
        np.linspace(0, max(0.12, tau_max * 1.2), 13),
        [tau["tau_hat"], tau_max, 0.05, 0.10]]), 4)))
    def sweep(s_a, nc):
        return [dict(tau=float(t), sigma_between=float(np.sqrt(t**2 + s_a**2)),
                     mde=float(mde(np.sqrt(t**2 + s_a**2), nc)),
                     pass_gate=bool(mde(np.sqrt(t**2 + s_a**2), nc) < DELTA_EQUIV))
                for t in tau_sweep]
    table_head = sweep(s_a_head, n_c)
    table_cons = sweep(s_a_cons, n_c)
    # N_c sensitivity (GATE A may shrink N_c below 61)
    nc_sens = {str(nc): dict(
        mde_at_tau_max=float(mde(np.sqrt(tau_max**2 + s_a_head**2), nc)),
        pass_gate=bool(mde(np.sqrt(tau_max**2 + s_a_head**2), nc) < DELTA_EQUIV))
        for nc in [61, 55, 50, 45, 40]}

    mde_tau_max_head = float(mde(np.sqrt(tau_max**2 + s_a_head**2), n_c))
    mde_tau_max_cons = float(mde(np.sqrt(tau_max**2 + s_a_cons**2), n_c))
    go = mde_tau_max_head < DELTA_EQUIV
    verdict = "GO-TO-FREEZE" if go else "NO-GO-TO-BUILD"

    result = dict(
        experiment="EXP-WORM-H1", step="tau-swept confirmatory power-sim (first gated BUILD step)",
        design="experiments/EXP-WORM-H1/DESIGN.md (v2-frozen)",
        date="2026-11-25", seed=SEED, runtime_sec=round(time.time() - t0, 1),
        leakage_safe=dict(
            computed_real_delta_mm=False,
            note="tau_hat from TRAIN-ONLY own-vs-N1(generic anatomy) advantage; s_a from synthetic "
                 "noise sim; no own-vs-foreign (N2) held-out contrast evaluated anywhere."),
        coverage=dict(N_c=n_c, instances=tot_inst, responders_per_instance_median=resp_med),
        noise_calibration=dict(sigma_w_median=cov["sigma_w_med"], sigma_w_mean=cov["sigma_w_mean"],
                               frac_single_trial=cov["frac_single"], rho_intra=RHO_INTRA,
                               sigma_e_signed=sa["sigma_e"], signal_sd=sa["signal_sd"]),
        tau_estimate=tau, s_a_estimate=sa,
        constants=dict(delta_equiv=DELTA_EQUIV, z_sum=Z_SUM, mde_factor_at_Nc=round(Z_SUM/np.sqrt(n_c), 4)),
        headline=dict(tau_hat=tau["tau_hat"], tau_max=tau_max,
                      s_a=s_a_head, s_a_conservative=s_a_cons,
                      sigma_between_at_tau_max=float(np.sqrt(tau_max**2 + s_a_head**2)),
                      MDE_at_tau_max=mde_tau_max_head,
                      MDE_at_tau_max_conservative=mde_tau_max_cons,
                      delta_equiv=DELTA_EQUIV, verdict=verdict),
        mde_sweep_headline=table_head, mde_sweep_conservative=table_cons,
        Nc_sensitivity=nc_sens,
    )
    with open(RESULT_JSON, "w") as f:
        json.dump(result, f, indent=2, default=float)

    # ---- console summary ----
    print("\n" + "=" * 74)
    print("EXP-WORM-H1 tau-swept confirmatory power-sim — VERDICT")
    print("=" * 74)
    print(f"  N_c (qualifying animals)      = {n_c}")
    print(f"  tau_hat                       = {tau['tau_hat']:.4f}")
    print(f"  tau_max (upper-90%)           = {tau_max:.4f}")
    print(f"  s_a (headline, rho_pp={sa['cases']['headline_emp']['rho_pp']:.2f})      = {s_a_head:.4f}")
    print(f"  s_a (conservative, indep)     = {s_a_cons:.4f}")
    print(f"  sigma_between(tau_max)        = {np.sqrt(tau_max**2 + s_a_head**2):.4f}")
    print(f"  MDE(tau_max)        [headline]= {mde_tau_max_head:.4f}")
    print(f"  MDE(tau_max)    [conservative]= {mde_tau_max_cons:.4f}")
    print(f"  delta_equiv                   = {DELTA_EQUIV}")
    print(f"  GATE: MDE(tau_max) < delta_equiv ?  {mde_tau_max_head:.4f} < {DELTA_EQUIV} = {go}")
    print(f"  >>> VERDICT: {verdict}")
    print("=" * 74)
    print("  tau      sigma_btw   MDE(headline)  pass")
    for row in table_head:
        print(f"  {row['tau']:.4f}   {row['sigma_between']:.4f}      {row['mde']:.4f}       {row['pass_gate']}")
    print(f"\n  wrote {RESULT_JSON}  ({result['runtime_sec']}s)")
    print("  LEAKAGE-SAFE: real Delta_mm was NOT computed or peeked.")
    return result


if __name__ == "__main__":
    run()
