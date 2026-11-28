"""EXP-WORM / B-MUSCLE (Track B / A-locomotion -> M4) — GPU-batched parameter fit of
the A3 closed loop WITH ONE added mechanism: first-order muscle-activation dynamics.

WHY THIS EXPERIMENT EXISTS
--------------------------
`worm_crawl_fit.py` (B-LOCO) fit the D2 "3 P-gaps" (~11 fitted params incl. prop sign/phase)
of the A3 closed loop to real-worm locomotion kinematics and found **NO coordinated crawl**
(0 crawlers / 85,600 evals; a denser live-regime confirmatory search also found 0). Per
`D2_MISSING_MECHANISMS.md` (B7 / 2.7) the single EVIDENCE-JUSTIFIED body-side mechanism to
add next — and the ONLY one with a locomotion-specific primary citation — is **muscle
activation dynamics** (Boyle, Berri & Cohen 2012): a first-order neuromuscular low-pass
between neural motor drive and mechanical muscle force. A3's bridge maps motor-neuron output
to muscle activation INSTANTANEOUSLY; Boyle 2012 instead lets muscle force LAG neural output
with a time constant tau_muscle (~50-100 ms biological), converting fast / co-contracting
neural output into a smoother, phase-shifted mechanical wave.

THE ONE STRUCTURAL CHANGE (evidence-gated; nothing else added)
--------------------------------------------------------------
Insert, between the NMJ-weighted neural drive a_inf = (A_D,A_V) and the body's mechanical
muscle activation (M_D,M_V), a first-order ODE per muscle row:

        dM/dt = (a_inf(neural_drive) - M) / tau_muscle

integrated exactly over each dt with the same exponential-Euler style as the NS
(M <- a_inf + (M - a_inf)*exp(-dt/tau_muscle)). The body then bends under (M_D,M_V) instead
of (A_D,A_V). tau_muscle is a FITTED per-element parameter. Its lower bound (~0.005 norm-time,
dt/tau=2 -> ~86% tracking per step) is effectively INSTANTANEOUS and RECOVERS the B-LOCO
no-dynamics baseline exactly, so adding the mechanism strictly GENERALISES the previous search
(if a lag never helps, the fit returns to the no-dynamics limit and the negative is confirmed).

EVERYTHING ELSE IS IDENTICAL TO B-LOCO / A3 and is REUSED unchanged by import:
  * measured Cook-2019 connectome (chem counts + gap, GABA sign-split; N=302)   -> worm_crawl_fit.load_shared
  * NS exponential-Euler step with gsyn_exc/gsyn_inh split + ggap               -> worm_crawl_fit.ns_exp_step
  * DB/VB + DVA proprioceptive tiling, AP phase/sign/gain                        -> worm_crawl_fit.proprioceptive_Iext
  * the 24-seg viscoelastic WormBody (ks/kb/kappa_gain/drag)                     -> closedloop/body.py WormBody (unchanged)
  * the kinematics scoring, live-gate, crawl criterion, traveling-wave metric    -> worm_crawl_fit._kinematics (UNCHANGED)
The fitted params are the B-LOCO set + tau_muscle (~11 + 1 = 12, incl. prop_sign/phase).

OBJECTIVE = D1 real-worm locomotion kinematics (NEVER the locked M5 neural eval): a single
posterior-propagating traveling wave, body-waves ~1-1.5, dorsoventral ALTERNATION, net forward
translation; the dimensionless shape metrics are primary (Hz/mm-s are post-hoc time calibration).

HONESTY (binding): a crawling parameter set is M4 progress on BEHAVIOUR, NOT a validated
neural reconstruction (M5, separate locked sibling job; never fit here). Fitting behaviour
does NOT make the connectome parameters biologically correct. Carry the ENSEMBLE, not a point.

Deterministic (seeded), checkpointed (gitignored outputs/), bounded 3-stage budget (stated
termination; no unbounded sweep). GPU: one device, CUDA_VISIBLE_DEVICES=1.
"""
import argparse
import json
import os
import platform
import sys
import time
from datetime import datetime, timezone

import numpy as np

try:
    import torch
except Exception as e:  # pragma: no cover
    raise SystemExit(f"torch required: {e}")

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
# REUSE B-LOCO primitives unchanged (the whole point: ONE change, everything else identical).
import worm_crawl_fit as cf  # noqa: E402
from worm_crawl_fit import (  # noqa: E402
    FIXED_BODY, FIXED_NS, TARGET, PROP_PHASE_RANGE,
    load_shared, ns_exp_step, proprioceptive_Iext, _kinematics, WormBody,
)

DEF_NPZ = cf.DEF_NPZ
OUTDIR = os.path.join(HERE, "outputs")

# The B-LOCO parameter box + the ONE new fitted parameter: tau_muscle.
#   tau_muscle lower bound ~0.005 (norm-time): dt/tau=2 -> near-instantaneous, RECOVERS the
#   B-LOCO no-dynamics baseline; upper bound 10.0: a strong low-pass (~several undulation
#   periods of lag). Fitted; biological 50-100 ms enters only in the post-hoc time calibration.
MUSCLE_BOX = dict(cf.PARAM_BOX)
MUSCLE_BOX["tau_muscle"] = (0.005, 10.0)
KEYS = list(MUSCLE_BOX.keys()) + ["prop_sign", "prop_phase"]


# ------------------------------------------------------------------------- #
# Sampling (box-generic; mirrors worm_crawl_fit.sample_uniform/sample_around but over
# MUSCLE_BOX so tau_muscle is sampled/refined like any other fitted parameter).
# ------------------------------------------------------------------------- #
def sample_uniform(B, device, seed, box=None):
    # cf.sample_uniform iterates box.items() then appends prop_sign/prop_phase -> reuse directly.
    return cf.sample_uniform(B, device, seed, box=box or MUSCLE_BOX)


def sample_around(centers, B_each, device, seed, frac=0.15, box=None):
    """Local Gaussian refinement around center rows, clipped to box. Box-generic copy of
    worm_crawl_fit.sample_around (which hard-codes PARAM_BOX) so tau_muscle is refined too."""
    box = box or MUSCLE_BOX
    g = torch.Generator(device="cpu").manual_seed(int(seed))
    M = centers["Gl"].shape[0]
    P = {}
    for k, (lo, hi) in box.items():
        c = centers[k].detach().cpu().reshape(M, 1)
        sd = frac * (hi - lo)
        noise = torch.randn(M, B_each, generator=g) * sd
        vals = (c + noise).clamp(lo, hi)
        P[k] = vals.reshape(-1, 1).to(device=device, dtype=torch.float32)
    cs = centers["prop_sign"].detach().cpu().reshape(M, 1).expand(M, B_each).clone()
    flip = torch.rand(M, B_each, generator=g) < 0.15
    cs[flip] = -cs[flip]
    P["prop_sign"] = cs.reshape(-1, 1).to(device=device, dtype=torch.float32)
    lo, hi = PROP_PHASE_RANGE
    cph = centers["prop_phase"].detach().cpu().reshape(M, 1)
    ph = (cph + torch.randn(M, B_each, generator=g) * (frac * (hi - lo))).clamp(lo, hi)
    P["prop_phase"] = ph.reshape(-1, 1).to(device=device, dtype=torch.float32)
    return P


# ------------------------------------------------------------------------- #
# Simulate one GPU batch -- IDENTICAL to worm_crawl_fit.simulate_batch EXCEPT the single
# inserted muscle-activation ODE (the 4 lines flagged "MUSCLE ODE" below).
# ------------------------------------------------------------------------- #
def simulate_batch(P, S, duration=40.0, dt=0.01, seed=0, n_rec=120, warm_frac=0.5):
    device, dtype = S["device"], S["dtype"]
    N = S["N"]
    B = P["Gl"].shape[0]
    n_seg = S["n_seg"]
    steps = int(round(duration / dt))
    rec_every = max(1, steps // n_rec)

    g = torch.Generator(device="cpu").manual_seed(int(seed))
    V = (0.1 * torch.randn(1, N, generator=g)).to(device=device, dtype=dtype).expand(B, N).clone()

    body = WormBody(n_seg=n_seg, B=B, device=device, dtype=dtype,
                    L0=FIXED_BODY["L0"], ks=FIXED_BODY["ks"], kb=FIXED_BODY["kb"],
                    kappa_gain=FIXED_BODY["kappa_gain"],
                    C_par=FIXED_BODY["C_par"], C_perp=FIXED_BODY["C_perp"], seed=seed)

    Ienv = torch.zeros(B, N, device=device, dtype=dtype)
    Ienv.index_add_(1, S["env_idx"], P["env_amp"].expand(B, S["env_idx"].numel()))

    # ---- MUSCLE ODE state: mechanical muscle activation (B, n_rows), starts relaxed (0) ----
    n_rows = S["nmj_d"].shape[1]
    M_D = torch.zeros(B, n_rows, device=device, dtype=dtype)
    M_V = torch.zeros(B, n_rows, device=device, dtype=dtype)
    # exact first-order decay factor per element: exp(-dt / tau_muscle), (B,1). tau>0 by box.
    tau = P["tau_muscle"].clamp(min=1e-4)
    alpha = torch.exp(-dt / tau)                              # (B,1)

    rec_curv, rec_dmv, rec_com, rec_amean, rec_sat = [], [], [], [], []
    for s in range(steps):
        prop_I = proprioceptive_Iext(body, P, S)
        V, a = ns_exp_step(V, P, S, Ienv + prop_I, dt)
        A_D = ((a @ S["nmj_d"]) / S["norm_d"]).clamp(0, 1)   # a_inf: neural-drive target (B, n_rows)
        A_V = ((a @ S["nmj_v"]) / S["norm_v"]).clamp(0, 1)
        # ---- MUSCLE ODE: dM/dt = (a_inf - M)/tau_muscle, exact exponential step (Boyle 2012) --
        M_D = A_D + (M_D - A_D) * alpha
        M_V = A_V + (M_V - A_V) * alpha
        # body bends under the LAGGED mechanical activation (M_D,M_V), not the raw neural (A_D,A_V)
        body.set_muscle_activation(M_D, M_V)
        body.step(dt)
        if s % rec_every == 0 or s == steps - 1:
            with torch.no_grad():
                rec_curv.append(body.curvature().detach())
                rec_dmv.append((M_D - M_V).mean(dim=1).detach())     # drive amplitude = mechanical
                rec_com.append(body.com().detach())
                rec_amean.append(a.mean(dim=1).detach())
                rec_sat.append((a > 0.95).to(dtype).mean(dim=1).detach())

    curv = torch.stack(rec_curv, dim=0)
    dmv = torch.stack(rec_dmv, dim=0)
    com = torch.stack(rec_com, dim=0)
    amean = torch.stack(rec_amean, dim=0)
    sat = torch.stack(rec_sat, dim=0)
    T = curv.shape[0]
    w = int(T * warm_frac)
    # REUSE the B-LOCO kinematics/scoring/live-gate/crawl criterion UNCHANGED.
    return _kinematics(curv[w:], dmv[w:], com[w:], amean[w:], sat[w:], S, duration, warm_frac)


# ------------------------------------------------------------------------- #
# Correctness: batched == serial, now including the muscle ODE.
# ------------------------------------------------------------------------- #
def correctness_check(S, device, duration=8.0, dt=0.01, seed=0, B=4):
    P = sample_uniform(B, device, seed)
    batched = simulate_batch(P, S, duration=duration, dt=dt, seed=seed, n_rec=40)
    cont = 0.0
    disc = 0.0
    for b in range(B):
        p1 = {k: v[b:b + 1] for k, v in P.items()}
        one = simulate_batch(p1, S, duration=duration, dt=dt, seed=seed, n_rec=40)
        for key in ("net_bl", "fwd_bl", "curv_rms_late", "dmv_amp", "act_mean", "sat_frac"):
            cont = max(cont, abs(float(batched[key][b]) - float(one[key][0])))
        disc = max(disc, abs(float(batched["body_waves"][b]) - float(one["body_waves"][0])))
    return cont, disc


def tau_limit_check(S, device, duration=8.0, dt=0.01, seed=0, B=4):
    """Sanity: tau_muscle -> very small reproduces the NO-dynamics (instantaneous) limit, i.e.
    this experiment strictly generalises B-LOCO. Compares the muscle sim at tiny tau against a
    reference instantaneous run (M := a_inf every step) on the SAME sampled params."""
    P = sample_uniform(B, device, seed)
    Pfast = {k: v.clone() for k, v in P.items()}
    Pfast["tau_muscle"] = torch.full_like(Pfast["tau_muscle"], 1e-4)  # dt/tau=100 -> instantaneous
    lagged = simulate_batch(Pfast, S, duration=duration, dt=dt, seed=seed, n_rec=40)
    # reference: temporarily monkeypatch body activation = raw neural (tau->0) via cf.simulate_batch
    inst = cf.simulate_batch(P, S, duration=duration, dt=dt, seed=seed, n_rec=40)
    d = 0.0
    for key in ("net_bl", "fwd_bl", "curv_rms_late", "dmv_amp", "act_mean", "sat_frac"):
        d = max(d, abs(float(lagged[key][0]) - float(inst[key][0])))
    return d


# ------------------------------------------------------------------------- #
# Bounded staged search (mirrors worm_crawl_fit.run_search; MUSCLE_BOX + tau_muscle).
# ------------------------------------------------------------------------- #
METRIC_NAMES = ["net_bl", "fwd_bl", "body_waves", "wavelength_bl", "curv_rms_late",
                "dmv_amp", "sat_frac", "act_mean", "undul_freq", "stride_bl",
                "tw_lag", "tw_cons", "crawl", "score"]


def _stack_params(P):
    return KEYS, np.concatenate([P[k].detach().cpu().numpy() for k in KEYS], axis=1)


def _params_from_rows(rows, device):
    return {k: torch.as_tensor(rows[:, j:j + 1], dtype=torch.float32, device=device)
            for j, k in enumerate(KEYS)}


def run_search(args):
    device = args.device
    if device == "cuda" and not torch.cuda.is_available():
        raise SystemExit("--device cuda requested but torch.cuda.is_available() is False")
    os.makedirs(OUTDIR, exist_ok=True)
    S = load_shared(args.npz, device)

    t_start = time.perf_counter()
    all_rows = []

    def eval_set(P, stage, seed):
        B = P["Gl"].shape[0]
        chunk = args.chunk
        kd, rows = _stack_params(P)
        metrics = {m: np.empty(B, dtype=np.float32) for m in METRIC_NAMES}
        for i in range(0, B, chunk):
            Pc = {k: v[i:i + chunk] for k, v in P.items()}
            res = simulate_batch(Pc, S, duration=args.duration, dt=args.dt,
                                 seed=seed, n_rec=args.n_rec)
            for m in METRIC_NAMES:
                metrics[m][i:i + res[m].shape[0]] = res[m]
            if device == "cuda":
                torch.cuda.synchronize()
            print(f"  [stage {stage}] {i + Pc['Gl'].shape[0]}/{B} "
                  f"crawlers_so_far={int(metrics['crawl'][:i + chunk].sum())} "
                  f"best_score={np.nanmax(metrics['score'][:i + chunk]):.3f}", flush=True)
            np.savez(os.path.join(OUTDIR, f"musclefit_stage{stage}_partial.npz"),
                     keys=np.array(kd), rows=rows[:i + chunk],
                     **{m: metrics[m][:i + chunk] for m in METRIC_NAMES})
        block = np.concatenate([rows, np.stack([metrics[m] for m in METRIC_NAMES], axis=1)],
                               axis=1)
        return block, metrics

    # ---- Stage A: uniform over the box (optionally narrowed to the live regime) ----
    box = dict(MUSCLE_BOX)
    if getattr(args, "live_regime", False):
        box["Vth"] = (8.0, 20.0)
        box["kw"] = (1.0, 4.5)
        box["env_amp"] = (1.0, 12.0)
        box["prop_gain"] = (1.0, 15.0)
        # tau_muscle kept FULL range -- the live regime narrows only the B-LOCO desaturation
        # levers; whether muscle lag helps is exactly what we are testing, so do not pre-narrow it.
    PA = sample_uniform(args.n_stage_a, device, seed=args.seed, box=box)
    blockA, mA = eval_set(PA, "A", seed=args.seed)
    all_rows.append(blockA)

    def top_centers(block, metrics, Mtop):
        sc = metrics["score"].copy()
        cr = metrics["crawl"]
        order = np.lexsort((sc, cr))[::-1]
        sel = order[:Mtop]
        return _params_from_rows(block[sel, :len(KEYS)], device), sel

    # ---- Stage B: refine around top crawlers (or top-by-score if none crawl) ----
    cB, _ = top_centers(blockA, mA, args.topk)
    PB = sample_around(cB, args.b_each, device, seed=args.seed + 1, frac=0.15)
    blockB, mB = eval_set(PB, "B", seed=args.seed)
    all_rows.append(blockB)

    # ---- Stage C: tighter refine around best-so-far ----
    allblock = np.concatenate(all_rows, axis=0)
    allmetrics = {m: allblock[:, len(KEYS) + i] for i, m in enumerate(METRIC_NAMES)}
    cC, _ = top_centers(allblock, allmetrics, args.topk)
    PC = sample_around(cC, args.b_each, device, seed=args.seed + 2, frac=0.06)
    blockC, mC = eval_set(PC, "C", seed=args.seed)
    all_rows.append(blockC)

    wall = time.perf_counter() - t_start
    allblock = np.concatenate(all_rows, axis=0)
    allmetrics = {m: allblock[:, len(KEYS) + i] for i, m in enumerate(METRIC_NAMES)}
    total = allblock.shape[0]
    crawl_mask = allmetrics["crawl"] > 0.5
    n_crawl = int(crawl_mask.sum())

    order = np.argsort(allmetrics["score"])[::-1]
    best_i = int(order[0])

    def row_report(i):
        d = {k: float(allblock[i, j]) for j, k in enumerate(KEYS)}
        d_m = {m: float(allblock[i, len(KEYS) + j]) for j, m in enumerate(METRIC_NAMES)}
        return dict(params=d, kinematics=d_m)

    ensemble_idx = np.where(crawl_mask)[0]
    ens_order = ensemble_idx[np.argsort(allmetrics["score"][ensemble_idx])[::-1]] \
        if n_crawl else np.array([], dtype=int)

    def summ_stat(name, idx):
        v = allmetrics[name][idx]
        return dict(mean=float(np.mean(v)), std=float(np.std(v)),
                    min=float(np.min(v)), max=float(np.max(v))) if v.size else None

    ensemble_summary = None
    param_spread = None
    if n_crawl:
        ensemble_summary = {m: summ_stat(m, ensemble_idx)
                            for m in ["fwd_bl", "net_bl", "body_waves", "wavelength_bl",
                                      "tw_lag", "tw_cons", "dmv_amp", "sat_frac",
                                      "undul_freq", "stride_bl"]}
        param_spread = {k: dict(mean=float(np.mean(allblock[ensemble_idx, j])),
                                std=float(np.std(allblock[ensemble_idx, j])),
                                min=float(np.min(allblock[ensemble_idx, j])),
                                max=float(np.max(allblock[ensemble_idx, j])))
                        for j, k in enumerate(KEYS)}

    # census helpers (for the honest-negative path): best wave coherence anywhere + tau corr
    tw = allmetrics["tw_cons"]
    tau_col = KEYS.index("tau_muscle")
    tau_vals = allblock[:, tau_col]
    live_proxy = (allmetrics["act_mean"] > 0.02) & (allmetrics["act_mean"] < 0.98) \
        & (allmetrics["sat_frac"] < 0.6) & (allmetrics["curv_rms_late"] > 0.08)
    n_live = int(live_proxy.sum())
    with np.errstate(invalid="ignore"):
        tau_tw_corr = float(np.corrcoef(tau_vals, tw)[0, 1]) if total > 2 else float("nan")

    report = dict(
        schema="obri.exp-worm.bmuscle.musclefit/1",
        experiment="EXP-WORM/B-MUSCLE",
        timestamp=datetime.now(timezone.utc).isoformat(),
        host=platform.node(), device=device,
        device_name=(torch.cuda.get_device_name(0) if device == "cuda" else "cpu"),
        torch=torch.__version__,
        connectome=dict(source="Cook2019_Herm", N=S["N"], chem_edges=S["chem_edges"],
                        gap_edges=S["gap_edges"], gaba=S["gaba"],
                        model="A3 closed loop (REUSED) + D2 gsyn_inh split + "
                              "FIRST-ORDER MUSCLE-ACTIVATION ODE (Boyle 2012); params fit per-element"),
        the_one_change="muscle-activation ODE dM/dt=(a_inf-M)/tau_muscle inserted between "
                       "NMJ neural drive and body; tau_muscle fitted. Everything else == B-LOCO.",
        objective="D1 real-worm locomotion kinematics (NEVER the locked M5 neural eval)",
        targets=TARGET,
        search=dict(param_box={k: list(v) for k, v in box.items()},
                    live_regime=bool(getattr(args, "live_regime", False)),
                    prop_phase_range=list(PROP_PHASE_RANGE),
                    n_stage_a=args.n_stage_a, topk=args.topk, b_each=args.b_each,
                    total_evaluations=total, duration=args.duration, dt=args.dt,
                    seed=args.seed, termination="fixed 3-stage budget (A uniform, B/C refine)"),
        timing=dict(wall_s=wall, evals_per_s=total / wall),
        census=dict(n_live=n_live, live_fraction=n_live / total,
                    max_tw_cons=float(np.nanmax(tw)),
                    tau_muscle_tw_cons_corr=tau_tw_corr,
                    note="max_tw_cons>0.5 required for a coordinated wave; "
                         "tau_muscle_tw_cons_corr tests whether muscle lag increases wave coherence"),
        result=dict(n_crawlers=n_crawl, crawl_fraction=n_crawl / total,
                    best=row_report(best_i),
                    ensemble_size=n_crawl,
                    ensemble_kinematics_summary=ensemble_summary,
                    ensemble_param_spread=param_spread,
                    verdict=("CRAWL FOUND (M4 behaviour progress; NOT neural reconstruction)"
                             if n_crawl else
                             "NO CRAWL (honest deeper negative: muscle dynamics insufficient)")),
    )
    np.savez(os.path.join(OUTDIR, "musclefit_all.npz"),
             keys=np.array(KEYS), block=allblock, metric_names=np.array(METRIC_NAMES))
    if n_crawl:
        np.savez(os.path.join(OUTDIR, "musclefit_ensemble.npz"),
                 keys=np.array(KEYS), rows=allblock[ens_order, :len(KEYS)],
                 **{m: allblock[ens_order, len(KEYS) + j] for j, m in enumerate(METRIC_NAMES)})
    with open(os.path.join(OUTDIR, "musclefit_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print(json.dumps(report["result"]["verdict"], indent=2))
    print(json.dumps(dict(census=report["census"],
                          best_kinematics=report["result"]["best"]["kinematics"]), indent=2))
    print(f"[musclefit] total_evals={total} crawlers={n_crawl} wall={wall:.1f}s "
          f"-> {OUTDIR}/musclefit_report.json")
    return report


def build_argparser():
    p = argparse.ArgumentParser(description="EXP-WORM B-MUSCLE GPU crawl fit (+muscle ODE)")
    p.add_argument("--npz", default=DEF_NPZ)
    p.add_argument("--device", choices=["cpu", "cuda"], default="cuda")
    p.add_argument("--duration", type=float, default=40.0)
    p.add_argument("--dt", type=float, default=0.01)
    p.add_argument("--n-rec", type=int, default=120, dest="n_rec")
    p.add_argument("--seed", type=int, default=0)
    p.add_argument("--chunk", type=int, default=4096)
    p.add_argument("--n-stage-a", type=int, default=20000, dest="n_stage_a")
    p.add_argument("--topk", type=int, default=48)
    p.add_argument("--b-each", type=int, default=160, dest="b_each")
    p.add_argument("--correctness", action="store_true")
    p.add_argument("--tau-limit", action="store_true", dest="tau_limit")
    p.add_argument("--live-regime", action="store_true", dest="live_regime")
    return p


if __name__ == "__main__":
    args = build_argparser().parse_args()
    if args.correctness or args.tau_limit:
        dev = args.device if (args.device == "cpu" or torch.cuda.is_available()) else "cpu"
        S = load_shared(args.npz, dev)
        out = dict(device=dev, N=S["N"])
        if args.correctness:
            cont, disc = correctness_check(S, dev, seed=args.seed)
            out.update(continuous_max_abs_diff=cont, bodywaves_abs_diff=disc,
                       correctness_pass=bool(cont < 5e-3))
        if args.tau_limit:
            out.update(tau0_vs_instantaneous_max_abs_diff=tau_limit_check(S, dev, seed=args.seed))
        print(json.dumps(out))
    else:
        run_search(args)
