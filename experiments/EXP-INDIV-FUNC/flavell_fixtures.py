#!/usr/bin/env python3
"""
FLAVELL leakage fixtures (FLAVELL_DESIGN sec 6) — 4 synthetic worms with TEETH.
A real leak MUST trip; a corrupt held window MUST leave frozen TRAIN stats
bit-identical. Pure synthetic (no streaming). Run: python flavell_fixtures.py
Exit 0 iff all 4 pass.

Fixtures:
  1. POSITIVE  : individual-specific neural->behavior weights -> Delta_mismatch > 0
  2. NULL      : population-only (shared) weights            -> Delta_mismatch ~ 0
  3. SHUFFLE   : behavior phase-shuffled vs neural           -> R2_own <= shuffle band
  4. NORM-LEAK : full-recording normalization inflates R2_own vs train-only AND
                 corrupting the TEST window leaves frozen TRAIN artifacts bit-identical
"""
from __future__ import annotations
import sys, hashlib
import numpy as np
import flavell_harness as H

SEED = 20261122
NAMES = [f"N{i:03d}" for i in range(40)]      # synthetic shared NeuroPAL basis (40 neurons)
T = 1600
POS_CACHE = dict(point=None, ci=None)         # positive-fixture raw Delta (set before null runs)
POS_CORR = dict(point=None, ci=None)          # positive-fixture CORRECTED delta_corr


# ---------------------------------------------------------------------------
# SHARED latent-factor generative model (well-specified for the rank/RRR decoder,
# so under the NULL foreign decoders transfer CLEANLY and Delta_mismatch ~ 0;
# individuality lives ONLY in the latent->behavior weights `gamma`).
#   latent Z (T,K) AR(1)  ->  neurons X = Z @ LOADINGS + noise, shared scale/offset
#   behavior y = Z @ gamma + noise          (gamma shared=NULL / individual=POSITIVE)
# LOADINGS, scale, offset are SHARED across worms (= cross-worm neuron identity);
# only Z (dynamics) and the behavior-noise realization differ per worm.
# ---------------------------------------------------------------------------
K_LATENT = 6
_STATIC = np.random.default_rng(777)
_LOADINGS = _STATIC.standard_normal((K_LATENT, len(NAMES)))      # (K, N) shared
_SCALE = np.exp(_STATIC.standard_normal(len(NAMES)) * 0.5)
_OFFSET = _STATIC.standard_normal(len(NAMES)) * 2.0


def _ar_latent(rng, T, K, rho=0.9):
    z = np.zeros((T, K))
    e = rng.standard_normal((T, K))
    for t in range(1, T):
        z[t] = rho * z[t - 1] + np.sqrt(1 - rho ** 2) * e[t]
    return z


def make_worm_latent(rng, gamma, name_suffix="", neur_noise=0.25, beh_noise=0.35, lowconf_frac=0.1):
    """gamma: (K,) latent->behavior weights (shared=null / individual=positive)."""
    Z = _ar_latent(rng, T, K_LATENT)
    X = Z @ _LOADINGS + neur_noise * rng.standard_normal((T, len(NAMES)))
    X = X * _SCALE + _OFFSET
    vel = Z @ gamma
    vel = vel / (np.std(vel) + 1e-9) * 0.08
    vel = vel + rng.standard_normal(T) * beh_noise * 0.08
    labels = list(NAMES)
    k = max(1, int(lowconf_frac * len(labels)))
    for j in rng.choice(len(labels), size=k, replace=False):
        labels[j] = labels[j] + "?"
    return dict(signal=X, labels=labels, beh=dict(velocity=vel), asset_id="SYN" + name_suffix, path="")


def make_worm(rng, beta, name_suffix="", noise=0.4, lowconf_frac=0.1):
    """Legacy raw-linear generator (kept for the SHUFFLE/NORM-LEAK single-worm fixtures,
    which do not depend on cross-worm transfer)."""
    Z = _ar_latent(rng, T, K_LATENT)
    X = Z @ _LOADINGS + 0.25 * rng.standard_normal((T, len(NAMES)))
    X = X * _SCALE + _OFFSET
    Xz = (X - X.mean(0)) / (X.std(0) + 1e-9)
    vel = Xz @ beta
    vel = vel / (np.std(vel) + 1e-9) * 0.08
    vel = vel + rng.standard_normal(T) * noise * 0.08
    labels = list(NAMES)
    # sprinkle a few ?-confidence + empty labels to exercise the filter
    k = max(1, int(lowconf_frac * len(labels)))
    for j in rng.choice(len(labels), size=k, replace=False):
        labels[j] = labels[j] + "?"
    return dict(signal=X, labels=labels, beh=dict(velocity=vel), asset_id="SYN" + name_suffix, path="")


def _full_norm_features(worm, basis, cfg):
    """Build rank/z-normalized boxcar features over the FULL recording -- used ONLY to
    GENERATE behavior as a known linear function of the neural state in the decoder's
    own feature space (the honest way to test estimator bias/teeth, independent of the
    rank-vs-raw link-misspecification question which is the design's separate z/rank arm)."""
    X, _ = H.worm_feature_matrix(worm, basis, cfg["drop_lowconf"])
    col_mu = np.nanmean(X, axis=0); col_mu = np.where(np.isfinite(col_mu), col_mu, 0.0)
    Xb = H.causal_boxcar(np.where(np.isfinite(X), X, col_mu), cfg["lag_boxcar"])
    norm = H.fit_normalizer(Xb, cfg)
    return H.apply_normalizer(Xb, norm)


def inject_cohort_behavior(worms, cfg, wgen_list, beh_noise=0.35):
    """Set each worm's velocity = normfeat @ wgen + noise (scaled to C. elegans range).
    wgen_list shared across worms -> NULL (population-only); per-worm -> POSITIVE."""
    basis, _ = H.shared_basis(worms, cfg["inclusion_fraction"], cfg["drop_lowconf"])
    rng = np.random.default_rng(SEED + 99)
    for w, wgen in zip(worms, wgen_list):
        feat = _full_norm_features(w, basis, cfg)
        vel = feat @ wgen
        vel = vel / (np.std(vel) + 1e-9) * 0.08
        vel = vel + rng.standard_normal(len(vel)) * beh_noise * 0.08
        w["beh"]["velocity"] = vel
    return basis


def _run_three_mappings(worms, cfg):
    """SHARED-projection cohort (coherent I_{w'} transfer). Compute r2_own,
    r2_mismatch(all single swaps), and r2_pop (true LOWO population decoder fit on
    the pooled TRAIN of all OTHER worms in the shared frame). Returns per_worm records."""
    basis, _ = H.shared_basis(worms, cfg["inclusion_fraction"], cfg["drop_lowconf"])
    bundles, proj = H.prepare_cohort(worms, basis, cfg)
    per = []
    for i, bi in enumerate(bundles):
        r2o = H.r2_own(bi)
        swaps = [H.r2_apply(bundles[j]["model"], bi) for j in range(len(bundles)) if j != i]
        # LOWO population decoder: pool other worms' TRAIN (shared frame), one ridge fit
        Xpool = np.vstack([bundles[j]["Xtr"] for j in range(len(bundles)) if j != i])
        ypool = np.concatenate([bundles[j]["ytr"] for j in range(len(bundles)) if j != i])
        pop_model = H.fit_decoder(Xpool, ypool, cfg, proj=proj)
        r2pop = H.r2_apply(pop_model, bi)
        per.append(dict(r2_own=r2o, r2_mismatch=swaps, r2_pop=r2pop))
    return per, bundles, basis


def _blank_worms(n, seed):
    """Neural-only synthetic worms (behavior injected later in feature space)."""
    rng = np.random.default_rng(seed)
    ws = []
    for w in range(n):
        gamma = np.zeros(K_LATENT)
        ws.append(make_worm_latent(rng, gamma, name_suffix=f"W{w}"))
    return ws


def fixture_positive(cfg):
    worms = _blank_worms(8, SEED + 1)
    basis, _ = H.shared_basis(worms, cfg["inclusion_fraction"], cfg["drop_lowconf"])
    P = len(basis)
    rng = np.random.default_rng(SEED + 11)
    wgen_list = [rng.standard_normal(P) for _ in worms]      # INDIVIDUAL-SPECIFIC feature->behavior map
    inject_cohort_behavior(worms, cfg, wgen_list)
    per, bundles, _ = _run_three_mappings(worms, cfg)
    boot = H.cluster_bootstrap_delta(per, n_boot=2000, seed=cfg["seed"])
    d = boot["delta_mismatch"]
    POS_CACHE["point"], POS_CACHE["ci"] = d["point"], d["ci"]
    # V2 corrected estimand: delta_corr = Delta_real - Delta_surrogate(geometry-matched)
    cds = H.cohort_delta_real_surrogate(bundles, cfg)
    bc = H.cluster_bootstrap_corrected(cds["delta_corr"], n_boot=2000, seed=cfg["seed"])
    POS_CORR["point"], POS_CORR["ci"] = bc["point"], bc["ci"]
    # TEETH: an individual-specific map MUST produce a positive, CI-separated raw
    # Delta_mismatch AND survive the geometry correction (delta_corr > 0.05, CI>0):
    # i.e. the shared-map surrogate does NOT explain away true individual FUNCTION.
    ok = (d["point"] > 0.05) and (d["ci"][0] > 0.0) and (bc["point"] > 0.05) and (bc["ci"][0] > 0.0)
    return ok, dict(delta_mismatch=d, delta_corr=dict(point=bc["point"], ci=bc["ci"]),
                    delta_surrogate_mean=float(np.mean(cds["delta_sur"])),
                    r2_own_mean=float(np.mean([p["r2_own"] for p in per])),
                    r2_mis_mean=float(np.mean([np.mean(p["r2_mismatch"]) for p in per])))


def fixture_null(cfg):
    worms = _blank_worms(8, SEED + 2)
    basis, _ = H.shared_basis(worms, cfg["inclusion_fraction"], cfg["drop_lowconf"])
    P = len(basis)
    rng = np.random.default_rng(SEED + 22)
    wgen = rng.standard_normal(P)                            # SAME feature->behavior map for every worm
    inject_cohort_behavior(worms, cfg, [wgen] * len(worms))
    per, bundles, _ = _run_three_mappings(worms, cfg)
    boot = H.cluster_bootstrap_delta(per, n_boot=2000, seed=cfg["seed"])
    d = boot["delta_mismatch"]
    # V2 geometry-matched surrogate + corrected estimand. Under a genuinely SHARED map
    # the corrected estimand must (a) strictly REDUCE the raw geometry floor and (b) sit
    # far below a true individual-FUNCTION map (positive fixture's delta_corr).
    cds = H.cohort_delta_real_surrogate(bundles, cfg)
    bc = H.cluster_bootstrap_corrected(cds["delta_corr"], n_boot=2000, seed=cfg["seed"])
    pos_point, pos_ci = POS_CACHE["point"], POS_CACHE["ci"]
    pos_corr_ci = POS_CORR["ci"]
    # TEETH (honest): under a SHARED (population-only) behavior map the estimator must
    # NOT manufacture FUNCTION-level individuality. Raw Delta_mismatch stays bounded and
    # CI-separated below the positive map; the geometry correction STRICTLY reduces it
    # (delta_corr < raw Delta) and delta_corr stays CI-separated far below the positive
    # fixture's delta_corr. (On this WELL-SPECIFIED synthetic geometry the surrogate
    # cancels most of the floor; on the REAL worms the floor is far more severe and the
    # surrogate cannot reproduce it -- that gap is the V2 power-sim CONFOUNDED finding.)
    ok = ((d["point"] < 0.10) and (d["ci"][1] < pos_ci[0]) and
          (bc["point"] < d["point"]) and (bc["ci"][1] < pos_corr_ci[0]))
    return ok, dict(delta_mismatch=d, delta_corr=dict(point=bc["point"], ci=bc["ci"]),
                    delta_surrogate_mean=float(np.mean(cds["delta_sur"])),
                    raw_minus_corrected=float(d["point"] - bc["point"]),
                    positive_ref=dict(point=pos_point, ci=pos_ci),
                    positive_corr_ref=dict(point=POS_CORR["point"], ci=pos_corr_ci),
                    r2_own_mean=float(np.mean([p["r2_own"] for p in per])),
                    r2_mis_mean=float(np.mean([np.mean(p["r2_mismatch"]) for p in per])))


def fixture_shuffle(cfg):
    rng = np.random.default_rng(SEED + 3)
    beta = rng.standard_normal(len(NAMES))
    worm = make_worm(rng, beta, name_suffix="Sh", noise=0.3)
    # phase-shuffle behavior vs neural (destroy coupling) BEFORE fitting
    worm["beh"]["velocity"] = np.roll(worm["beh"]["velocity"], T // 2)
    rng2 = np.random.default_rng(SEED + 33)
    worm["beh"]["velocity"] = rng2.permutation(worm["beh"]["velocity"])
    basis, _ = H.shared_basis([worm], 0.0, cfg["drop_lowconf"])
    b = H.prepare_worm(worm, basis, cfg)
    r2o = H.r2_own(b)
    band95, band_mean = H.phase_shuffle_null(b, n_shuf=300, seed=SEED)
    # TEETH: with coupling destroyed, R2_own must NOT exceed the shuffle 95% band
    ok = r2o <= band95 + 1e-9
    return ok, dict(r2_own=float(r2o), shuffle_band95=float(band95), shuffle_mean=float(band_mean))


def _digest(obj):
    return hashlib.sha256(np.ascontiguousarray(obj, dtype=np.float64).tobytes()).hexdigest()


def fixture_norm_leak(cfg):
    rng = np.random.default_rng(SEED + 4)
    beta = rng.standard_normal(len(NAMES))
    worm = make_worm(rng, beta, name_suffix="NL", noise=0.3)
    basis, _ = H.shared_basis([worm], 0.0, cfg["drop_lowconf"])
    X, _ = H.worm_feature_matrix(worm, basis, cfg["drop_lowconf"])
    vel = worm["beh"]["velocity"]
    tr, te = H.time_split(T, cfg)
    Xb = H.causal_boxcar(np.where(np.isfinite(X), X, 0.0), cfg["lag_boxcar"])

    # (a) CORRECT pipeline: normalizer fit on TRAIN rows only
    norm_train = H.fit_normalizer(Xb[tr], cfg)
    Xn_train = H.apply_normalizer(Xb, norm_train)
    bn = H.fit_behavior_norm(vel[tr]); yz = H.apply_behavior_norm(vel, bn)
    m_ok = H.fit_decoder(Xn_train[tr], yz[tr], cfg)
    r2_clean = H.pooled_r2(yz[te], H.predict(m_ok, Xn_train[te]), 0.0)

    # (b) LEAKY pipeline: normalizer fit on the FULL recording (train+test)
    norm_full = H.fit_normalizer(Xb, cfg)
    Xn_full = H.apply_normalizer(Xb, norm_full)
    m_leak = H.fit_decoder(Xn_full[tr], yz[tr], cfg)
    r2_leak = H.pooled_r2(yz[te], H.predict(m_leak, Xn_full[te]), 0.0)

    # TEETH-1: the known leak channel is REAL -> leaky R2 strictly inflated
    teeth_inflation = r2_leak > r2_clean + 1e-6

    # TEETH-2: frozen TRAIN artifacts bit-identical when the TEST window is CORRUPTED.
    worm_corrupt = dict(worm)
    sig2 = worm["signal"].copy()
    sig2[te] = sig2[te] + 1e6 * rng.standard_normal(sig2[te].shape)   # destroy TEST window
    worm_corrupt["signal"] = sig2
    Xc, _ = H.worm_feature_matrix(worm_corrupt, basis, cfg["drop_lowconf"])
    Xbc = H.causal_boxcar(np.where(np.isfinite(Xc), Xc, 0.0), cfg["lag_boxcar"])
    norm_train_c = H.fit_normalizer(Xbc[tr], cfg)
    # train-window ECDF sorted arrays must be byte-identical before/after corruption
    kind, stats = norm_train; kindc, statsc = norm_train_c
    dig_a = "".join(_digest(s) for s in stats) if kind == "rank" else _digest(stats[0]) + _digest(stats[1])
    dig_b = "".join(_digest(s) for s in statsc) if kindc == "rank" else _digest(statsc[0]) + _digest(statsc[1])
    teeth_frozen = (dig_a == dig_b)

    ok = teeth_inflation and teeth_frozen
    return ok, dict(r2_clean=float(r2_clean), r2_leak=float(r2_leak),
                    inflation=float(r2_leak - r2_clean),
                    teeth_inflation=bool(teeth_inflation), teeth_frozen_bit_identical=bool(teeth_frozen))


def _pop_digest(bundles, cfg):
    """Digest the geometry-matched surrogate's TRAIN-only construction: the pooled
    population decoder params (xmu, V, zsd, w, ymu) + each worm's surrogate TRAIN target.
    If the held-out TEST window never touches the surrogate null, this is invariant to
    any TEST corruption."""
    proj = bundles[0].get("proj")
    Xpool = np.vstack([b["Xtr"] for b in bundles])
    ypool = np.concatenate([b["ytr"] for b in bundles])
    pop = H.fit_decoder(Xpool, ypool, cfg, proj=proj)
    parts = [pop["xmu"], pop["V"], pop["zsd"], pop["w"], np.array([pop["ymu"]])]
    for b in bundles:
        parts.append(H.predict(pop, b["Xtr"]))                 # surrogate TRAIN target
        parts.append(b["ytr"] - H.predict(pop, b["Xtr"]))      # TRAIN residual (noise source)
    return "".join(_digest(p) for p in parts)


def fixture_surrogate_leak(cfg):
    """Leakage fixture for the V2 GEOMETRY-MATCHED SHARED-MAP SURROGATE NULL.
    The surrogate null band must be leakage-safe: the held-out TEST window (neural AND
    behavior) must NEVER enter its construction (pooled TRAIN decoder + TRAIN-residual
    noise). TEETH: massively corrupting every worm's TEST window leaves the surrogate's
    entire TRAIN-only construction BYTE-IDENTICAL."""
    worms = _blank_worms(6, SEED + 5)
    basis, _ = H.shared_basis(worms, cfg["inclusion_fraction"], cfg["drop_lowconf"])
    rng = np.random.default_rng(SEED + 55)
    wgen = rng.standard_normal(len(basis))
    inject_cohort_behavior(worms, cfg, [wgen] * len(worms))
    bundles, _ = H.prepare_cohort(worms, basis, cfg)
    dig_before = _pop_digest(bundles, cfg)

    # Corrupt the held-out TEST window of every worm: neural signal AND behavior.
    tr, te = H.time_split(T, cfg)
    worms_c = []
    for w in worms:
        wc = dict(w); sig = w["signal"].copy()
        sig[te] = sig[te] + 1e6 * rng.standard_normal(sig[te].shape)
        beh = dict(w["beh"]); v = beh["velocity"].copy()
        v[te] = v[te] + 1e6 * rng.standard_normal(v[te].shape)
        beh["velocity"] = v; wc["signal"] = sig; wc["beh"] = beh
        worms_c.append(wc)
    bundles_c, _ = H.prepare_cohort(worms_c, basis, cfg)
    dig_after = _pop_digest(bundles_c, cfg)

    # Also confirm the corruption is REAL (TEST features actually changed) -> teeth bite.
    te_changed = not np.allclose(bundles[0]["Xte"], bundles_c[0]["Xte"])
    ok = (dig_before == dig_after) and te_changed
    return ok, dict(surrogate_train_construction_bit_identical=bool(dig_before == dig_after),
                    test_window_actually_corrupted=bool(te_changed))


def main():
    cfg = H.default_config()
    results = {}
    passed = 0
    checks = [("positive", fixture_positive), ("null", fixture_null),
              ("shuffle", fixture_shuffle), ("normalization_leak", fixture_norm_leak),
              ("surrogate_leak", fixture_surrogate_leak)]
    for name, fn in checks:
        ok, info = fn(cfg)
        results[name] = dict(pass_=bool(ok), **info)
        passed += int(ok)
        print(f"[{'PASS' if ok else 'FAIL'}] {name}: {info}")
    total = len(checks)
    print(f"\nFIXTURES: {passed}/{total} passed")
    import json, os
    out = os.path.join(H.HERE, "flavell_fixtures_result.json")
    with open(out, "w") as f:
        json.dump(dict(passed=passed, total=total, results=results, seed=SEED), f, indent=2, default=float)
    print("wrote", out)
    sys.exit(0 if passed == total else 1)


if __name__ == "__main__":
    main()
