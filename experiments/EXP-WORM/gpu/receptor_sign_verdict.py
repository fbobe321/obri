"""EXP-WORM / ADD-MEASURED-PROPERTY — RECEPTOR-SIGN VERDICT ANALYSIS (ON-10 pre-build).

READ-ONLY verdict computer for candidate (b), the SOLE PRIMARY. Given the COMPLETED 152 fits
written by the frozen run driver `worm_addprop_run.py` into `gpu/outputs/addprop/fits/*.json`,
this script re-aggregates them into the pre-registered GO / NO-GO decision:

  * Delta_1 = M_held - B_held, paired bootstrap 95% CI (2000 boot, seed 12345)
  * exact rank-based p = (#nulls >= Delta_1)/(K_done+1) vs flip_matched (DECISIVE), plain, degree
  * M_held reported vs stim-only 0.1291 (anti-hollow-win) and connectome-only 0.0889
  * secondary S1 (signed Spearman) + S2 (d=1 sign-agreement), reported not gated
  * GO  <=>  Delta_1 > 0  AND  CI excludes 0  AND  p(flip_matched) <= 0.05
             AND  M_held-vs-stim-only reported   (all four of GO rule (1)-(4) of the DESIGN)

Why a SEPARATE script (not just `worm_addprop_run.aggregate`)? The driver imports torch and runs
only on the GPU workers; this verdict pass is numpy-only and runs on `external/venv-eworm/bin/python`
(CPU). The aggregation math here is a VERBATIM mirror of `worm_addprop_run.aggregate` /
`worm_infer.paired_delta` (cited inline) so the verdict is bit-consistent with the pre-registered
rule — it does not re-derive any method.

HARD SAFETY INVARIANTS (binding, ON-10):
  * READ-ONLY on `gpu/outputs/addprop/`. This script opens fit JSONs for READING only and
    REFUSES to write anything whose resolved path is under the addprop store (assert at startup).
    Verdict + review markers go to `validation/outputs/` (gitignored, WP-F convention).
  * COMPLETENESS GATE: it emits GO/NO-GO ONLY when ALL expected fits are present
    (n_done == 2 + 3*K AND every null type has >= K completions). On an incomplete run it prints
    `PENDING -- NOT A VERDICT (n/152)` and draws NO conclusion. This is what keeps a partial run
    from ever producing a verdict.
  * `--selftest` exercises the full plumbing on a SYNTHETIC planted/flat fixture (labelled
    synthetic=True, written to a temp dir, NEVER touching addprop/). Its Delta/p are PLUMBING
    VALIDATION ONLY, never a held GO.

Two-verdict interpretation frame (owner's binding frame; restated in the emitted JSON):
  (V1) M beats the flip-matched matched-random-sign null  -> supports the VALUE of receptor biology
       (the real receptor-derived sign pattern carries held-out-predictive information).
  (V2) M still below the stimulus-only baseline 0.1291     -> a validated INCREMENTAL improvement,
       NOT a reconstruction of worm neural function.
  Receptor sign is [INFERRED] (CeNGEN expression x Fenyves rule), NOT [MEASURED] per edge. Keep honest.

Usage:
  external/venv-eworm/bin/python gpu/receptor_sign_verdict.py            # verdict on real fits (read-only)
  external/venv-eworm/bin/python gpu/receptor_sign_verdict.py --selftest # synthetic plumbing proof
"""
import argparse
import hashlib
import json
import os
import sys
import tempfile
from datetime import datetime, timezone

import numpy as np

# ---- frozen protocol constants: VERBATIM from worm_addprop_run.py (do NOT re-tune here) --------
NBOOT = 2000
DELTA1_SEED = 12345                 # worm_addprop_run.aggregate: paired_delta(..., seed=12345)
S1_SEED = 23456                     # worm_addprop_run.aggregate: signed paired_delta seed
STIM_ONLY_BAR = 0.1291              # registered trivial baseline (anti-hollow-win)
CONNECTOME_BAR = 0.0889             # registered connectome-only edge-class bar
SNSR01_FIT_BAR = 0.1515             # SNSR-01 fit twin reference ceiling (itself fit)
NULL_TYPES = ("flip_matched", "plain", "degree_matched")
DECISIVE_NULL = "flip_matched"
ALPHA = 0.05
DEFAULT_K = 50                      # frozen K>=50 (driver refuses K<50)

HERE = os.path.dirname(os.path.abspath(__file__))                      # .../EXP-WORM/gpu
EXP_WORM = os.path.dirname(HERE)                                       # .../EXP-WORM
DEFAULT_FITS = os.path.join(HERE, "outputs", "addprop", "fits")        # the FROZEN store (READ-ONLY)
ADDPROP_ROOT = os.path.realpath(os.path.join(HERE, "outputs", "addprop"))
DEFAULT_OUTDIR = os.path.join(EXP_WORM, "validation", "outputs", "receptor_sign_verdict")
REVIEW_DIR = os.path.join(EXP_WORM, "validation", "outputs", "review_requests")  # WP-F convention


# ======================================================================================
# content-addressing helpers (mirror gpu/fleet/fleetq.py sha256_bytes/_canon + WP-F review hook)
# ======================================================================================
def _canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"),
                      default=lambda o: None).encode()


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def _atomic_write(path, data_bytes):
    _assert_not_in_frozen_store(path)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(data_bytes)
    os.replace(tmp, path)


def _assert_not_in_frozen_store(path):
    """HARD GUARD: refuse to write anything under the frozen addprop store."""
    rp = os.path.realpath(path)
    if rp == ADDPROP_ROOT or rp.startswith(ADDPROP_ROOT + os.sep):
        raise SystemExit(f"REFUSING to write inside the frozen READ-ONLY store: {rp}")


# ======================================================================================
# frozen aggregation math — VERBATIM from worm_infer.paired_delta / worm_addprop_run
# ======================================================================================
def paired_delta(model_per, base_per, scored_model, scored_base, nboot=NBOOT, seed=0):
    """VERBATIM copy of worm_infer.paired_delta (numpy-only; bit-identical bootstrap)."""
    mm = {s: v for s, v in zip(scored_model, model_per)}
    bb = {s: v for s, v in zip(scored_base, base_per)}
    common = [s for s in scored_model if s in bb]
    a = np.array([mm[s] for s in common]); b = np.array([bb[s] for s in common])
    m = np.isfinite(a) & np.isfinite(b); a, b = a[m], b[m]
    d = a - b
    rng = np.random.default_rng(seed)
    if len(d) == 0:
        return dict(n=0, model=float("nan"), base=float("nan"), delta=float("nan"),
                    ci=[float("nan"), float("nan")], excl0=False)
    bi = rng.integers(0, len(d), size=(nboot, len(d)))
    bs = d[bi].mean(1)
    lo, hi = float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))
    return dict(n=int(len(d)), model=float(a.mean()), base=float(b.mean()),
                delta=float(d.mean()), ci=[lo, hi], excl0=bool(lo > 0 or hi < 0))


def _point_delta(aper, aids, bper, bids):
    """VERBATIM copy of worm_addprop_run._paired_point_delta (null point estimate, no bootstrap)."""
    am = {s: v for s, v in zip(aids, aper)}; bm = {s: v for s, v in zip(bids, bper)}
    common = [s for s in aids if s in bm]
    a = np.array([am[s] for s in common], float); b = np.array([bm[s] for s in common], float)
    m = np.isfinite(a) & np.isfinite(b)
    return float((a[m] - b[m]).mean()) if m.sum() else float("nan")


def _arr(per):
    return np.array([np.nan if v is None else v for v in per], float)


# ======================================================================================
# worklist / fit loading (READ-ONLY)
# ======================================================================================
def build_worklist(K):
    """Mirror worm_addprop_run.build_worklist (non-smoke)."""
    wl = [dict(id="B", mode="baseline", seed=0), dict(id="M", mode="receptor", seed=0)]
    for k in range(K):
        for nt in NULL_TYPES:
            wl.append(dict(id=f"{nt}_{k:03d}", mode=nt, seed=k))
    return wl


def load_fits(fitdir, worklist):
    """READ-ONLY: load every completed per-fit JSON that parses."""
    fits = {}
    for u in worklist:
        fp = os.path.join(fitdir, u["id"] + ".json")
        if not os.path.exists(fp):
            continue
        try:
            with open(fp) as f:
                fits[u["id"]] = json.load(f)
        except Exception:
            pass
    return fits


# ======================================================================================
# the verdict: mirror worm_addprop_run.aggregate, plus a STRICT completeness gate
# ======================================================================================
def compute_verdict(fits, worklist, K):
    has = lambda i: i in fits
    expected_total = len(worklist)                         # 2 + 3*K == 152 at K=50
    n_done = sum(1 for u in worklist if has(u["id"]))
    progress = {nt: sum(1 for u in worklist if u["mode"] == nt and has(u["id"]))
                for nt in NULL_TYPES}

    out = dict(
        schema="obri.exp-worm.receptor-sign.verdict/1",
        analysis="EXP-WORM/ADD-MEASURED-PROPERTY candidate (b) — receptor-sign verdict (ON-10 prebuild)",
        timestamp=datetime.now(timezone.utc).isoformat(),
        K=K, NBOOT=NBOOT, delta1_seed=DELTA1_SEED, alpha=ALPHA, decisive_null=DECISIVE_NULL,
        n_fits_expected=expected_total, n_fits_done=n_done, progress=progress,
        reference_bars=dict(stimulus_only=STIM_ONLY_BAR, connectome_only=CONNECTOME_BAR,
                            snsr01_fit=SNSR01_FIT_BAR),
        two_verdict_frame=dict(
            V1_supports_receptor_biology="M beats the flip-matched matched-random-sign null (p<=0.05)",
            V2_not_a_reconstruction="M still below the stimulus-only baseline 0.1291 => incremental, not reconstruction",
            honesty="Receptor sign is [INFERRED] (CeNGEN expression x Fenyves rule), NOT [MEASURED] per edge."),
    )

    # ---- COMPLETENESS GATE: no verdict from a partial run ----
    complete = (n_done == expected_total
                and has("B") and has("M")
                and all(progress[nt] >= K for nt in NULL_TYPES))
    out["complete"] = bool(complete)
    if not complete:
        out["is_verdict"] = False
        out["decision"] = "PENDING"
        out["message"] = (f"NOT A VERDICT — run incomplete ({n_done}/{expected_total} fits; "
                          f"flip={progress['flip_matched']} plain={progress['plain']} "
                          f"degree={progress['degree_matched']}; need >= {K} each). "
                          "ON-10 draws NO conclusion from a partial run.")
        return out

    # ---- all fits present: compute the pre-registered statistics ----
    B, M = fits["B"], fits["M"]
    bper, bids = _arr(B["amp"]["per"]), B["amp"]["ids"]
    mper, mids = _arr(M["amp"]["per"]), M["amp"]["ids"]
    d1 = paired_delta(list(mper), list(bper), mids, bids, nboot=NBOOT, seed=DELTA1_SEED)
    out["B_held_amp"] = B["amp"]["mean"]
    out["M_held_amp"] = M["amp"]["mean"]
    out["delta1_M_minus_B"] = d1

    nulls = {}
    for nt in NULL_TYPES:
        deltas = []
        for u in worklist:
            if u["mode"] != nt or not has(u["id"]):
                continue
            nrec = fits[u["id"]]
            nper, nids = _arr(nrec["amp"]["per"]), nrec["amp"]["ids"]
            deltas.append(_point_delta(list(nper), nids, list(bper), bids))
        dv = np.array([x for x in deltas if np.isfinite(x)], float)
        n_nt = len(deltas)
        ge = int(np.sum(dv >= d1["delta"])) if np.isfinite(d1["delta"]) else None
        p = (ge / (n_nt + 1)) if (ge is not None and n_nt > 0) else None
        nulls[nt] = dict(n_completed=n_nt,
                         delta_mean=float(np.mean(dv)) if len(dv) else None,
                         delta_min=float(np.min(dv)) if len(dv) else None,
                         delta_max=float(np.max(dv)) if len(dv) else None,
                         n_ge_delta1=ge, p_value=p)
    out["nulls"] = nulls
    p_flip = nulls[DECISIVE_NULL]["p_value"]

    # secondary S1 (signed) + S2 (sign-agreement) — reported, NOT gated
    out["secondary_S1_signed"] = paired_delta(
        list(_arr(M["signed"]["per"])), list(_arr(B["signed"]["per"])),
        M["signed"]["ids"], B["signed"]["ids"], nboot=NBOOT, seed=S1_SEED)
    out["secondary_S2_sign_agreement"] = dict(
        M=M["s2"], B=B["s2"],
        delta_frac=((M["s2"]["agree_frac"] - B["s2"]["agree_frac"])
                    if (np.isfinite(M["s2"]["agree_frac"]) and np.isfinite(B["s2"]["agree_frac"]))
                    else None))

    # anti-hollow-win framing (GO rule (3))
    mh = M["amp"]["mean"]
    if mh is None:
        frame = "M_held unscored"
    elif mh >= STIM_ONLY_BAR:
        frame = "clears trivial stimulus-only baseline (genuine functional win if GO)"
    elif mh > CONNECTOME_BAR:
        frame = ("partially closes the connectome-only shortfall, STILL BELOW the trivial "
                 "stimulus-only baseline 0.1291 (never a clean functional-win headline)")
    else:
        frame = "at or below the connectome-only bar 0.0889"
    out["M_vs_bars"] = dict(M_held=mh, stim_only=STIM_ONLY_BAR, connectome_only=CONNECTOME_BAR,
                            framing=frame)

    # GO rule (frozen): all four must hold; decisive null = flip_matched
    go = bool(d1["delta"] > 0 and d1["excl0"] and p_flip is not None and p_flip <= ALPHA)
    out["is_verdict"] = True
    out["decision"] = "GO" if go else "NO-GO"
    out["criteria"] = dict(
        rule1_delta_gt_0=bool(d1["delta"] > 0),
        rule1_ci_excludes_0=bool(d1["excl0"]),
        rule2_p_flip_matched=p_flip,
        rule2_p_flip_le_0p05=(bool(p_flip <= ALPHA) if p_flip is not None else None),
        rule3_M_vs_stim_only_reported=True,
        rule4_sign_sensitive_secondary_reported=True)
    # interpret which of the two verdicts applies, given M is (historically) below stim-only
    out["interpretation"] = _interpret(out)
    out["note"] = ("A GO is a CONSEQUENTIAL POSITIVE -> independent adversarial review is MANDATORY "
                   "before any promotion (see RECEPTOR_SIGN_VERDICT_PLAN.md checklist). This script "
                   "does NOT self-promote; it only fires the review-request marker.")
    out["requires_independent_review"] = bool(go)
    return out


def _interpret(out):
    """Map the numeric decision onto the owner's binding two-verdict frame."""
    if out["decision"] != "GO":
        return ("NO-GO: the real receptor-derived sign pattern does not beat the flip-matched "
                "null on held-out amplitude-Spearman (or CI includes 0). A null is a VALID, "
                "informative bounded-negative — read jointly with S1/S2 to separate "
                "'metric can't see sign' from 'inferred sign doesn't carry the missing info'.")
    mh = out["M_vs_bars"]["M_held"]
    v1 = "V1 HOLDS: M beats matched-random signs => the receptor-derived sign pattern has value."
    if mh is not None and mh < STIM_ONLY_BAR:
        v2 = ("V2 HOLDS: M (%.4f) is still BELOW the stimulus-only baseline 0.1291 => a VALIDATED "
              "INCREMENTAL improvement, NOT a reconstruction of worm neural function." % mh)
    else:
        v2 = ("M (%.4f) clears the stimulus-only baseline 0.1291 => beyond the trivial baseline, "
              "but STILL not a full reconstruction (behaviour != neural reconstruction; INFERRED "
              "sign != biological validity). Flag for the reviewer." % (mh if mh is not None else float('nan')))
    return v1 + " " + v2 + " Receptor sign is [INFERRED], not [MEASURED] per edge."


# ======================================================================================
# independent-review hook (reuse WP-F content-addressed review-request convention)
# ======================================================================================
def fire_review_hook(verdict, review_dir=REVIEW_DIR):
    """On a GO, write an immutable content-addressed review-request marker (does NOT promote).

    Mirrors validation/harness.py::_default_review_hook — a GO never self-promotes; it is routed
    to the mandatory independent adversarial review (checklist in RECEPTOR_SIGN_VERDICT_PLAN.md).
    """
    body = _canon(dict(
        analysis=verdict["analysis"],
        decision=verdict["decision"],
        delta1=verdict.get("delta1_M_minus_B", {}).get("delta"),
        ci=verdict.get("delta1_M_minus_B", {}).get("ci"),
        p_flip_matched=verdict.get("nulls", {}).get(DECISIVE_NULL, {}).get("p_value"),
        M_held=verdict.get("M_vs_bars", {}).get("M_held"),
        interpretation=verdict.get("interpretation"),
        requires="independent adversarial review per RECEPTOR_SIGN_VERDICT_PLAN.md checklist",
        synthetic=verdict.get("synthetic", False),
        timestamp=verdict["timestamp"]))
    sha = sha256_bytes(body)
    path = os.path.join(review_dir, f"REVIEW_receptor_sign.{sha[:12]}.json")
    _atomic_write(path, body)
    return path


# ======================================================================================
# SYNTHETIC plumbing self-test (NOT a verdict; never touches the frozen store)
# ======================================================================================
def _mk_fit(fid, mode, per, ids, signed_per=None, s2=None):
    signed_per = signed_per if signed_per is not None else [0.0] * len(ids)
    s2 = s2 if s2 is not None else dict(agree_frac=0.75, n=100, n_agree=75)
    return dict(id=fid, mode=mode,
                amp=dict(per=per, ids=ids, mean=float(np.nanmean(_arr(per))), n=len(ids)),
                signed=dict(per=signed_per, ids=ids, mean=float(np.nanmean(_arr(signed_per)))),
                s2=s2)


def _write_synthetic_run(root, K, planted):
    """Write a tiny synthetic 2+3K fit set to a temp dir (labelled synthetic). Returns fitdir."""
    fitdir = os.path.join(root, "fits")
    os.makedirs(fitdir, exist_ok=True)
    rng = np.random.default_rng(0)
    ids = [f"id{i:02d}" for i in range(29)]
    base = np.full(29, 0.05)                                 # flat baseline
    if planted:
        model = base + 0.03                                  # constant +0.03 => CI excludes 0
        null_sd = 0.005                                      # nulls ~0, well below +0.03 => p_flip=0
        s2_model = dict(agree_frac=0.82, n=100, n_agree=82)
    else:
        model = base + 0.02 * rng.standard_normal(29)        # mean ~0, real spread => CI incl 0
        null_sd = 0.02                                       # nulls straddle delta1 => p_flip >> 0.05
        s2_model = dict(agree_frac=0.75, n=100, n_agree=75)
    fits = [_mk_fit("B", "baseline", list(base), ids),
            _mk_fit("M", "receptor", list(model), ids, s2=s2_model)]
    for k in range(K):
        for nt in NULL_TYPES:
            np_per = list(base + null_sd * rng.standard_normal(29))   # real per-draw null variance
            fits.append(_mk_fit(f"{nt}_{k:03d}", nt, np_per, ids))
    for rec in fits:
        with open(os.path.join(fitdir, rec["id"] + ".json"), "w") as f:
            json.dump(rec, f)
    return fitdir


def selftest():
    print("=== RECEPTOR-SIGN VERDICT — SYNTHETIC PLUMBING SELF-TEST (NOT A VERDICT) ===")
    K = 5                                                    # tiny K for speed (plumbing only)
    ok = True
    with tempfile.TemporaryDirectory() as root:
        wl = build_worklist(K)
        # (1) planted-signal fixture -> expect GO
        fd = _write_synthetic_run(os.path.join(root, "planted"), K, planted=True)
        v = compute_verdict(load_fits(fd, wl), wl, K)
        v["synthetic"] = True
        print(f"[planted] complete={v['complete']} decision={v['decision']} "
              f"delta={v['delta1_M_minus_B']['delta']:.4f} excl0={v['delta1_M_minus_B']['excl0']} "
              f"p_flip={v['nulls']['flip_matched']['p_value']:.3f}")
        assert v["decision"] == "GO", "planted fixture should be GO"
        rp = fire_review_hook(v, review_dir=os.path.join(root, "review"))
        assert os.path.exists(rp), "review marker should be written on GO"
        print(f"[planted] review-request marker written (synthetic): {os.path.basename(rp)}")
        # (2) no-signal fixture -> expect NO-GO, no review marker
        fd2 = _write_synthetic_run(os.path.join(root, "flat"), K, planted=False)
        v2 = compute_verdict(load_fits(fd2, wl), wl, K)
        print(f"[flat]    complete={v2['complete']} decision={v2['decision']} "
              f"delta={v2['delta1_M_minus_B']['delta']:+.4f} excl0={v2['delta1_M_minus_B']['excl0']}")
        assert v2["decision"] == "NO-GO", "flat fixture should be NO-GO"
        # (3) incomplete fixture -> expect PENDING (completeness gate)
        wl_big = build_worklist(DEFAULT_K)                   # expects 152; only 2+3*5 present
        v3 = compute_verdict(load_fits(fd, wl_big), wl_big, DEFAULT_K)
        print(f"[partial] complete={v3['complete']} decision={v3['decision']} "
              f"is_verdict={v3['is_verdict']} ({v3['n_fits_done']}/{v3['n_fits_expected']})")
        assert v3["decision"] == "PENDING" and v3["is_verdict"] is False, \
            "incomplete run must gate to PENDING (no verdict)"
    print("=== SELF-TEST PASSED (plumbing only; synthetic; NO held verdict computed) ===")
    return ok


# ======================================================================================
# CLI
# ======================================================================================
def main():
    ap = argparse.ArgumentParser(description="EXP-WORM receptor-sign verdict (READ-ONLY, CPU-only)")
    ap.add_argument("--fits", default=DEFAULT_FITS,
                    help="per-fit JSON dir (default: the frozen addprop store, READ-ONLY)")
    ap.add_argument("--k", type=int, default=DEFAULT_K, help="nulls per type (frozen K>=50)")
    ap.add_argument("--out", default=None, help="verdict JSON out path (NEVER under addprop/)")
    ap.add_argument("--selftest", action="store_true",
                    help="synthetic plumbing proof (NOT a verdict; never touches addprop/)")
    ap.add_argument("--emit-review", action="store_true",
                    help="on a GO, write the independent-review-request marker (WP-F convention)")
    args = ap.parse_args()

    if args.selftest:
        selftest()
        return

    wl = build_worklist(args.k)
    fits = load_fits(args.fits, wl)                          # READ-ONLY
    verdict = compute_verdict(fits, wl, args.k)
    verdict["fits_dir"] = os.path.realpath(args.fits)
    verdict["synthetic"] = False

    out_path = args.out or os.path.join(DEFAULT_OUTDIR,
                                        f"verdict_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    _atomic_write(out_path, _canon(verdict))                 # guarded: refuses addprop/ paths

    print(json.dumps(verdict, indent=2, default=lambda o: None))
    print(f"\n[verdict written] {out_path}")

    if verdict.get("decision") == "GO" and verdict.get("is_verdict"):
        if args.emit_review:
            rp = fire_review_hook(verdict)
            print(f"[GO -> independent review requested] {rp}")
            print("NOTE: GO is a consequential positive. Do NOT promote until the adversarial-review "
                  "checklist in RECEPTOR_SIGN_VERDICT_PLAN.md is satisfied by an independent reviewer.")
        else:
            print("[GO] re-run with --emit-review to fire the independent-review-request marker.")
    elif not verdict.get("is_verdict"):
        print(f"[PENDING] {verdict.get('message','')}")


if __name__ == "__main__":
    main()
