"""EXP-WORM / ADD-MEASURED-PROPERTY — RUN DRIVER (candidate (b), SOLE PRIMARY).

Implements the frozen design protocol `ADD_MEASURED_PROPERTY_DESIGN.md` (v2, commit 4d38d4f)
EXACTLY. Does *not* re-derive any method: it reuses the committed engine
(`worm_infer.py`: Forward, ABC-SMC, held scorer, leakage guard, paired bootstrap) and the
director-audited `measured_constraint.py` adapter (SignedForward + the three attribution nulls).

WHAT IT DOES
------------
Fits, each at the FULL frozen ABC budget (40k round-0 + 4x20k refinement, keep 800), on the
committed EXP-SNSR-01/CELEGANS01 145-train split and scores the 29 HELD identities ONCE:
  * B  — connectome-only baseline   (worm_infer.Forward, presynaptic signB)
  * M  — connectome + receptor-sign (measured_constraint mode="receptor")
  * K flip-matched nulls  (mode="flip_matched", seed=k)   <- DECISIVE attribution null
  * K plain nulls         (mode="plain",        seed=k)
  * K degree-matched nulls(mode="degree_matched",seed=k)

Metrics (held, scored once, NEVER tuned):
  * PRIMARY (sign-blind): per-identity amplitude-Spearman `snsr01_twin.amp_spearman` (exact scipy)
  * SECONDARY S1 (sign-sensitive): signed-response Spearman (no abs), M vs B
  * SECONDARY S2 (sign-sensitive): per-edge d=1 sign-agreement via `snsr01_twin.meas_sign`, M vs B

Statistics (frozen):
  * Delta_1 = M_held - B_held, paired bootstrap 95% CI (2000 boot)
  * exact rank-based p = (#nulls >= Delta_1)/(K+1) vs EACH null (flip-matched is decisive)
  * report M_held vs stim-only 0.1291 (anti-hollow-win) and vs connectome-only 0.0889
  * GO = Delta_1>0 AND CI excludes 0 AND p<=0.05 vs flip-matched AND M-vs-stim-only reported.
    A NULL is a valid outcome. A GO is a consequential positive -> director routes to
    independent adversarial review (this driver does NOT self-promote).

LEAKAGE-SAFETY (binding): frozen table is the committed input; the leakage guard runs per
variant (train objective bit-identical under held-row corruption; train disjoint from held);
held responses enter ONLY final scoring; the held set is never tuned on.

RESUMABILITY (binding): deterministic (abc seed fixed; null placement seed = draw index). A
per-fit result JSON is written atomically after EVERY fit; completed fits are skipped on
restart, so the multi-day run survives session / process death. Two cooperative workers
(one per idle GPU, CUDA_VISIBLE_DEVICES=0 and =1) load-balance via atomic file claims.
A partial results JSON is rewritten after every fit; the final `addprop_result.json` is
written when all fits complete. All run artifacts live under a gitignored outputs path.

NOTE: `--smoke` runs a TINY under-budget pipeline check (B + M + 1 flip null, 1k draws / 1
round) to validate end-to-end wiring, checkpoint/resume and the stats structure. The smoke
Delta/p are PIPELINE VALIDATION ONLY — never a held GO; do not report or act on them.
"""
import argparse
import json
import os
import sys
import time
from datetime import datetime, timezone

import numpy as np

try:
    import torch
except Exception as e:  # pragma: no cover
    raise SystemExit(f"torch required: {e}")

from scipy.stats import spearmanr

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)

import worm_infer as WI
from worm_infer import Forward, PARAMS
from measured_constraint import MeasuredConstraint
import snsr01_twin as T
import snsr02_hopstrat as H2

# ---- frozen protocol constants (NOT CLI-tunable: the protocol must not be weakenable) -----
FROZEN = dict(rounds=5, n0=40000, nper=20000, keep=800)   # 40k round-0 + 4x20k refinement
SMOKE = dict(rounds=1, n0=1000, nper=1000, keep=50)        # pipeline check only (under-budget)
NBOOT = 2000
ABC_SEED = 0                        # fixed abc seed for ALL fits (frozen "identical schedule")
STIM_ONLY_BAR = 0.1291              # registered trivial baseline (anti-hollow-win)
CONNECTOME_BAR = 0.0889             # registered connectome-only edge-class bar
SNSR01_FIT_BAR = 0.1515             # SNSR-01 fit functional twin (reference ceiling; itself fit)
NULL_TYPES = ("flip_matched", "plain", "degree_matched")
STALE_SEC = 7200                    # a claim older than this (no result) is reclaimable (crash)
SIGN_THR = 0.10                     # meas_sign confidence threshold for S2


def _nf(x):
    """json-safe float: non-finite -> None (reloaded as nan)."""
    x = float(x)
    return x if np.isfinite(x) else None


def _arr(per):
    return np.array([np.nan if v is None else v for v in per], float)


def _nanmean(per):
    v = _arr(per)
    v = v[np.isfinite(v)]
    return float(v.mean()) if len(v) else float("nan")


def _signed_spearman(pred, meas):
    """Spearman of SIGNED predicted vs SIGNED measured (S1): drop the abs of amp_spearman."""
    pred = np.asarray(pred, float); meas = np.asarray(meas, float)
    if len(pred) < 3 or np.std(pred) < 1e-12 or np.std(meas) < 1e-12:
        return np.nan
    rho = spearmanr(pred, meas).correlation
    return float(rho) if rho is not None and np.isfinite(rho) else np.nan


# ======================================================================================
# Secondary held scorers (same leakage-safety as the primary: held enters only here)
# ======================================================================================
def score_signed(d, theta_row, fwd, identities):
    """S1: per-identity signed-response Spearman (no abs)."""
    measured, idx = d["measured"], d["idx"]
    sidx = [idx[s] for s in identities]
    R, _ = fwd.responses_batched(theta_row[None, :], sidx)
    R = R[0]
    per, scored = [], []
    for pos, s in enumerate(identities):
        resps = T._eligible_resps(measured, idx, s)
        if len(resps) < T.MIN_RESP_PER_STIM:
            continue
        ridx = np.array([idx[r] for r in resps], int)
        pred = R[pos, ridx]                                        # signed prediction
        meas = np.array([measured.raw(s, r) for r in resps], float)  # signed DF/F
        per.append(_signed_spearman(pred, meas)); scored.append(s)
    return per, scored


def score_s2(d, theta_row, fwd, identities, dist_mat):
    """S2: per-edge d=1 sign-agreement on held pairs with a confident measured sign."""
    measured, idx = d["measured"], d["idx"]
    sidx = [idx[s] for s in identities]
    R, _ = fwd.responses_batched(theta_row[None, :], sidx)
    R = R[0]
    agree = 0; tot = 0
    for pos, s in enumerate(identities):
        resps = T._eligible_resps(measured, idx, s)
        resps = [r for r in resps if H2._in_stratum(dist_mat, idx, s, r, H2.FIRST)]
        for r in resps:
            ms = T.meas_sign(measured.raw(s, r), SIGN_THR)
            if ms == 0:
                continue
            pv = R[pos, idx[r]]
            psg = 1 if pv > 0 else (-1 if pv < 0 else 0)
            if psg == 0:
                continue
            tot += 1; agree += int(psg == ms)
    return dict(agree_frac=(agree / tot if tot else float("nan")), n=int(tot), n_agree=int(agree))


# ======================================================================================
# One fit: build fwd, leakage-guard, ABC (full frozen budget), score held ONCE
# ======================================================================================
def run_unit(unit, ctx):
    d, chem, gap, mc, targets, dist_mat, held = (
        ctx["d"], ctx["chem"], ctx["gap"], ctx["mc"], ctx["targets"],
        ctx["dist_mat"], ctx["held"])
    bud, device, chunk, ckdir = ctx["bud"], ctx["device"], ctx["chunk"], ctx["ckdir"]
    log = ctx["log"]
    t0 = time.time()
    mode, seed = unit["mode"], unit["seed"]

    if mode == "baseline":
        fwd = Forward(d["names"], chem, gap, d["sign"], device=device)
    else:
        fwd = mc.make_forward(chem, gap, mode=mode, seed=seed, device=device,
                              dtype=torch.float32)

    guard = WI.leakage_guard(fwd, d, targets, seed=ABC_SEED)
    assert guard["train_objective_bit_identical_under_held_corruption"], \
        f"LEAKAGE GUARD FAILED for {unit['id']}"
    assert guard["audit_train_stim_disjoint_from_held"], f"train/held overlap for {unit['id']}"

    ckpt = os.path.join(ckdir, unit["id"] + ".npz")
    pop, dists, scores, history, _ = WI.run_abc(
        fwd, d, targets, rounds=bud["rounds"], n0=bud["n0"], nper=bud["nper"],
        keep=bud["keep"], chunk=chunk, seed=ABC_SEED, ckpt=ckpt,
        log=lambda *a, **k: log(f"  [{unit['id']}]", *a))
    theta_mean = pop.mean(0).astype(np.float32)

    # ---- held scoring: ONCE, leakage-safe ----
    amp_per, amp_ids = WI.score_identities(d, theta_mean, fwd, held)
    s1_per, s1_ids = score_signed(d, theta_mean, fwd, held)
    s2 = score_s2(d, theta_mean, fwd, held, dist_mat)

    rec = dict(
        id=unit["id"], mode=mode, seed=seed,
        theta_mean={k: float(theta_mean[i]) for i, k in enumerate(PARAMS)},
        best_train_score=float(np.nanmax(scores)),
        abc=dict(bud), abc_seed=ABC_SEED,
        leakage_guard=guard,
        amp=dict(per=[_nf(x) for x in amp_per], ids=amp_ids, mean=_nf(_nanmean(amp_per)),
                 n=len(amp_ids)),
        signed=dict(per=[_nf(x) for x in s1_per], ids=s1_ids, mean=_nf(_nanmean(s1_per))),
        s2=s2,
        host=os.uname().nodename,
        device_name=(torch.cuda.get_device_name(0) if device == "cuda" else "cpu"),
        wall_s=time.time() - t0,
        timestamp=datetime.now(timezone.utc).isoformat(),
    )
    _atomic_json(ctx["fitpath"](unit["id"]), rec)
    log(f"[done] {unit['id']} held_amp={rec['amp']['mean']} "
        f"train_best={rec['best_train_score']:.4f} wall={rec['wall_s']:.0f}s")
    return rec


# ======================================================================================
# Aggregation -> partial / final result JSON
# ======================================================================================
def _paired_point_delta(aper, aids, bper, bids):
    am = {s: v for s, v in zip(aids, aper)}; bm = {s: v for s, v in zip(bids, bper)}
    common = [s for s in aids if s in bm]
    a = np.array([am[s] for s in common], float); b = np.array([bm[s] for s in common], float)
    m = np.isfinite(a) & np.isfinite(b)
    return float((a[m] - b[m]).mean()) if m.sum() else float("nan")


def aggregate(fits, worklist, K, bud, smoke):
    has = lambda i: i in fits
    out = dict(
        schema="obri.exp-worm.add-measured-property.candidate-b/1",
        experiment="EXP-WORM/ADD-MEASURED-PROPERTY (candidate (b), sole primary)",
        timestamp=datetime.now(timezone.utc).isoformat(),
        smoke=smoke, K=K, abc_budget=bud, abc_seed=ABC_SEED,
        n_fits_total=len(worklist), n_fits_done=len(fits),
        progress={nt: sum(1 for u in worklist
                          if u["mode"] == nt and has(u["id"])) for nt in NULL_TYPES},
        reference_bars=dict(stimulus_only=STIM_ONLY_BAR, connectome_only=CONNECTOME_BAR,
                            snsr01_fit=SNSR01_FIT_BAR),
    )
    if not (has("B") and has("M")):
        out["status"] = "awaiting B and M fits"
        return out

    B, M = fits["B"], fits["M"]
    bper = [None if v is None else v for v in B["amp"]["per"]]; bids = B["amp"]["ids"]
    bper = _arr(bper)
    mper = _arr(M["amp"]["per"]); mids = M["amp"]["ids"]

    d1 = WI.paired_delta(list(mper), list(bper), mids, bids, nboot=NBOOT, seed=12345)
    out["B_held_amp"] = B["amp"]["mean"]
    out["M_held_amp"] = M["amp"]["mean"]
    out["delta1_M_minus_B"] = d1

    # nulls: rank-based p = (#nulls >= Delta_1) / (K_completed + 1), per null type
    nulls = {}
    for nt in NULL_TYPES:
        deltas = []
        for u in worklist:
            if u["mode"] != nt or not has(u["id"]):
                continue
            nrec = fits[u["id"]]
            nper = _arr(nrec["amp"]["per"]); nids = nrec["amp"]["ids"]
            deltas.append(_paired_point_delta(list(nper), nids, list(bper), bids))
        dv = np.array([x for x in deltas if np.isfinite(x)], float)
        n_done = len(deltas)
        ge = int(np.sum(dv >= d1["delta"])) if np.isfinite(d1["delta"]) else None
        p = (ge / (n_done + 1)) if (ge is not None and n_done > 0) else None
        nulls[nt] = dict(
            n_completed=n_done,
            delta_mean=float(np.mean(dv)) if len(dv) else None,
            delta_min=float(np.min(dv)) if len(dv) else None,
            delta_max=float(np.max(dv)) if len(dv) else None,
            n_ge_delta1=ge, p_value=p)
    out["nulls"] = nulls
    p_flip = nulls["flip_matched"]["p_value"]

    # SECONDARY S1 (signed) + S2 (sign-agreement), M vs B
    out["secondary_S1_signed"] = WI.paired_delta(
        list(_arr(M["signed"]["per"])), list(_arr(B["signed"]["per"])),
        M["signed"]["ids"], B["signed"]["ids"], nboot=NBOOT, seed=23456)
    out["secondary_S2_sign_agreement"] = dict(
        M=M["s2"], B=B["s2"],
        delta_frac=((M["s2"]["agree_frac"] - B["s2"]["agree_frac"])
                    if (np.isfinite(M["s2"]["agree_frac"]) and np.isfinite(B["s2"]["agree_frac"]))
                    else None))

    # anti-hollow-win framing: M_held vs stim-only 0.1291 / connectome 0.0889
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

    # GO rule (frozen): all must hold. Decisive null = flip_matched.
    all_nulls_done = all(nulls[nt]["n_completed"] >= K for nt in NULL_TYPES)
    go = bool(d1["delta"] > 0 and d1["excl0"] and p_flip is not None and p_flip <= 0.05)
    out["GO"] = dict(
        decision=("GO" if (go and all_nulls_done) else ("NO-GO" if all_nulls_done else "PENDING")),
        complete=all_nulls_done,
        criteria=dict(
            delta_gt_0=bool(d1["delta"] > 0),
            ci_excludes_0=bool(d1["excl0"]),
            p_flip_matched_le_0p05=(bool(p_flip <= 0.05) if p_flip is not None else None),
            p_flip_matched=p_flip,
            M_vs_stim_only_reported=True),
        note=("A GO is a consequential positive -> director routes to INDEPENDENT ADVERSARIAL "
              "REVIEW; this driver does not self-promote. A NULL is a valid outcome."),
    )
    if smoke:
        out["GO"]["decision"] = "SMOKE (pipeline validation only; Delta/p NOT a held GO)"
    out["honesty"] = ("Primary metric is SIGN-BLIND; read a primary null jointly with S1/S2. "
                      "Receptor sign is INFERRED (CeNGEN x Fenyves), not per-edge measured.")
    return out


# ======================================================================================
# file helpers / claim-based 2-worker coordination
# ======================================================================================
def _atomic_json(path, obj):
    tmp = path + ".tmp"
    with open(tmp, "w") as f:
        json.dump(obj, f, indent=2,
                  default=lambda o: None if isinstance(o, float) and not np.isfinite(o) else o)
    os.replace(tmp, path)


def build_worklist(K, smoke):
    wl = [dict(id="B", mode="baseline", seed=0), dict(id="M", mode="receptor", seed=0)]
    if smoke:
        wl.append(dict(id="flip_matched_000", mode="flip_matched", seed=0))
        return wl
    for k in range(K):                       # interleave null types so partial p's fill evenly
        for nt in NULL_TYPES:
            wl.append(dict(id=f"{nt}_{k:03d}", mode=nt, seed=k))
    return wl


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--device", default="cuda")
    ap.add_argument("--k", type=int, default=50, help="nulls per type (frozen K>=50)")
    ap.add_argument("--chunk", type=int, default=1024)
    ap.add_argument("--smoke", action="store_true",
                    help="tiny under-budget pipeline check (NOT a held GO)")
    ap.add_argument("--outdir", default=None)
    args = ap.parse_args()

    smoke = bool(args.smoke)
    if not smoke and args.k < 50:
        raise SystemExit(f"frozen protocol requires K>=50 (got {args.k}); refusing to weaken")
    bud = dict(SMOKE if smoke else FROZEN)
    K = 1 if smoke else args.k

    if args.device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("cuda requested but not available")
    outdir = args.outdir or os.path.join(
        HERE, "outputs", "addprop_smoke" if smoke else "addprop")
    fitdir = os.path.join(outdir, "fits")
    ckdir = os.path.join(outdir, "ckpt")
    claimdir = os.path.join(outdir, "claims")
    for p in (outdir, fitdir, ckdir, claimdir):
        os.makedirs(p, exist_ok=True)

    tag = f"{os.uname().nodename}:{os.environ.get('CUDA_VISIBLE_DEVICES','?')}:{os.getpid()}"
    def log(*a):
        print(f"[{datetime.now().strftime('%H:%M:%S')}][{tag}]", *a, flush=True)

    fitpath = lambda i: os.path.join(fitdir, i + ".json")
    claimpath = lambda i: os.path.join(claimdir, i + ".claim")

    def is_done(i):
        fp = fitpath(i)
        if not os.path.exists(fp):
            return False
        try:
            json.load(open(fp)); return True
        except Exception:
            return False

    def try_claim(i):
        p = claimpath(i)
        try:
            fd = os.open(p, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
            os.write(fd, f"{tag} {time.time()}\n".encode()); os.close(fd)
            return True
        except FileExistsError:
            try:
                if time.time() - os.path.getmtime(p) > STALE_SEC:
                    os.remove(p)                       # reclaim crashed worker's unit
                    return try_claim(i)
            except FileNotFoundError:
                return try_claim(i)
            return False

    def load_fits():
        f = {}
        for u in worklist:
            if is_done(u["id"]):
                try:
                    f[u["id"]] = json.load(open(fitpath(u["id"])))
                except Exception:
                    pass
        return f

    worklist = build_worklist(K, smoke)
    log(f"ADD-MEASURED-PROPERTY run driver | smoke={smoke} K={K} budget={bud} "
        f"units={len(worklist)} outdir={outdir}")
    log(f"device={args.device} gpu={torch.cuda.get_device_name(0) if args.device=='cuda' else 'cpu'}")

    # ---- shared, variant-independent setup (load once) ----
    d = WI.load_data()
    chem, gap = d["chem"], d["gap"]
    mc = MeasuredConstraint()
    assert list(mc.names) == list(d["names"]), "receptor table / connectome name order mismatch"
    targets = WI._prep_targets(WI.build_targets(d, d["train"]))
    dist_mat = H2.hop_distances(d["names"], chem, gap)
    held = d["held"]
    log(f"[data] train_ids={len(d['train'])} held_ids={len(held)} train_targets={len(targets)} "
        f"receptor_flips={int(mc.flip.sum())}/{mc.n_edge} ({100*mc.flip.sum()/mc.n_edge:.2f}%)")

    ctx = dict(d=d, chem=chem, gap=gap, mc=mc, targets=targets, dist_mat=dist_mat, held=held,
               bud=bud, device=args.device, chunk=args.chunk, ckdir=ckdir,
               fitpath=fitpath, log=log)

    partial_path = os.path.join(outdir, "partial_result.json")
    final_path = os.path.join(outdir, "addprop_result.json")

    def write_partial(final=False):
        agg = aggregate(load_fits(), worklist, K, bud, smoke)
        _atomic_json(partial_path, agg)
        if final:
            _atomic_json(final_path, agg)
        return agg

    # ---- cooperative work loop (resumable; 2 workers load-balance via claims) ----
    idle_rounds = 0
    while True:
        pending = [u for u in worklist if not is_done(u["id"])]
        if not pending:
            break
        did = False
        for u in pending:
            if is_done(u["id"]):
                continue
            if not try_claim(u["id"]):
                continue
            try:
                run_unit(u, ctx)
            finally:
                try:
                    os.remove(claimpath(u["id"]))
                except FileNotFoundError:
                    pass
            write_partial()
            did = True
            break                      # rescan from top (keeps B/M priority, refreshes state)
        if not did:
            idle_rounds += 1
            if idle_rounds == 1:
                log("all pending units claimed by peer worker; waiting ...")
            time.sleep(30)
        else:
            idle_rounds = 0

    agg = write_partial(final=True)
    log(f"[ALL DONE] fits={agg['n_fits_done']}/{agg['n_fits_total']} "
        f"GO={agg.get('GO',{}).get('decision')} -> {final_path}")
    log(f"  B_held={agg.get('B_held_amp')} M_held={agg.get('M_held_amp')} "
        f"delta1={agg.get('delta1_M_minus_B',{}).get('delta')} "
        f"p_flip={agg.get('nulls',{}).get('flip_matched',{}).get('p_value')}")


if __name__ == "__main__":
    main()
