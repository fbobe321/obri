#!/usr/bin/env python3
"""Measurement-budget sweep driver for EXP-CIRCUIT-SUFFICIENCY (F2).

Three entry points:
  run-cell    execute ONE design-matrix cell and write its result JSON (the fleet-job body).
  emit-jobs   write one fleet_runner job spec per cell into <store>/queued/  -- DOES NOT LAUNCH
              (the consequential pilot/sweep awaits an independent SCRIPT review of this harness).
  smoke       tiny end-to-end CPU pass (pipeline validation, NOT the scientific pilot):
              strategies {S1,S4} x f {0,20,100}% x {matched,mismatched}, Mode-FIT small budget;
              checks A(f) monotonicity, the mismatch-capacity floor at f=100, and fit-budget parity.

SYNTHETIC / NOT BIOLOGICAL. No consequential run is launched here.
"""
from __future__ import annotations
import argparse, dataclasses, json, os, sys, time, uuid
import torch

import harness
from reconstruct import FitConfig, T_FLOOR, A_STAR_ABS

FLEET_PY = "${ENV_PREFIX}/bin/python"
HERE = os.path.dirname(os.path.abspath(__file__))

# ---- configs -------------------------------------------------------------
# PILOT config (ARCH-CPG coarse) — the real values used by emit-jobs. Mode-FIT budget is
# IDENTICAL across all strategies (rev2 FIX #5).
PILOT_CFG = dict(n_fit_steps=40, lr=0.04, T_fit=600.0, dt_fit=0.05,
                 T_score=3000.0, dt_score=0.05, record_stride_ms=1.0)
# SMOKE config — deliberately tiny; proves the pipeline runs (<~5 min CPU).
SMOKE_CFG = dict(n_fit_steps=5, lr=0.05, T_fit=120.0, dt_fit=0.05,
                 T_score=1200.0, dt_score=0.05, record_stride_ms=1.0)
# MINI config — reduced-cost first pilot: T_score=3000 (exercises oscillation for H3) but a
# cheaper fit (shorter window, fewer steps) so the gate questions are answerable in a few GPU-h.
MINI_CFG = dict(n_fit_steps=15, lr=0.045, T_fit=250.0, dt_fit=0.05,
                T_score=3000.0, dt_score=0.05, record_stride_ms=1.0)
CFGS = {"pilot": PILOT_CFG, "smoke": SMOKE_CFG, "mini": MINI_CFG}


def _fitcfg(d, mode="FIT"):
    return FitConfig(mode=mode, **d)


# ---- run one cell --------------------------------------------------------
def cmd_run_cell(a):
    cfg = _fitcfg(CFGS[a.cfg], mode=a.mode)
    t0 = time.time()
    res = harness.run_cell(arch=a.arch, strategy=a.strategy, budget_frac=a.f, model=a.model,
                           mode=a.mode, noise=a.noise, seed=a.seed, n_circuits=a.circuits,
                           n_neurons=a.neurons, cfg=cfg, device=a.device)
    res["wall_seconds"] = round(time.time() - t0, 1)
    out = a.out or os.path.join(os.environ.get("JOB_CHECKPOINT_DIR", "."),
                                f"cell_{a.strategy}_f{int(a.f*100)}_{a.model}_s{a.seed}.json")
    os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
    with open(out, "w") as f:
        json.dump(res, f, indent=1)
    print(f"[run-cell] {a.strategy} f={a.f} {a.model} A={res['A_mean']:.3f} "
          f"param_err={res['param_rel_err_mean']:.2f} {res['wall_seconds']}s -> {out}")
    return res


# ---- emit fleet jobs (NOT launched) --------------------------------------
def cmd_emit_jobs(a):
    store = a.store
    qdir = os.path.join(store, "queued"); os.makedirs(qdir, exist_ok=True)
    ckroot = os.path.join(store, "results"); os.makedirs(ckroot, exist_ok=True)
    fs = [float(x) for x in a.fracs.split(",")]
    strats = a.strategies.split(",")
    models = a.models.split(",")
    noises = a.noises.split(",")
    seeds = [int(x) for x in a.seeds.split(",")]
    n = 0
    for seed in seeds:
        for strat in strats:
            for model in models:
                for noise in noises:
                    for f in fs:
                        jid = f"circsuff_{a.arch}_{strat}_f{int(f*100)}_{model}_{noise}_s{seed}_{uuid.uuid4().hex[:6]}"
                        out = os.path.join(ckroot, jid + ".json")
                        cmd = [FLEET_PY, os.path.join(HERE, "budget_sweep.py"), "run-cell",
                               "--arch", a.arch, "--strategy", strat, "--f", str(f),
                               "--model", model, "--mode", a.mode, "--noise", noise,
                               "--seed", str(seed), "--circuits", str(a.circuits),
                               "--neurons", str(a.neurons), "--cfg", a.cfg,
                               "--device", a.device, "--out", out]
                        spec = {"job_id": jid, "workload_type": "circsuff_cell",
                                "node": a.node, "cmd": cmd, "cwd": HERE,
                                "checkpoint_dir": os.path.join(ckroot, jid),
                                "result_glob": out, "max_seconds": a.max_seconds}
                        with open(os.path.join(qdir, jid + ".json"), "w") as fjson:
                            json.dump(spec, fjson, indent=1)
                        n += 1
    print(f"[emit-jobs] wrote {n} job specs into {qdir} (NOT launched).")
    print(f"  grid: arch={a.arch} strategies={strats} fracs={fs} models={models} "
          f"noises={noises} seeds={seeds} circuits={a.circuits}")
    print("  To RUN the pilot later (after independent harness script review):")
    print(f"    {FLEET_PY} experiments/EXP-WORM/gpu/fleet/fleet_runner.py "
          f"--store {store} --once")
    return n


# ---- smoke ---------------------------------------------------------------
def cmd_smoke(a):
    torch.manual_seed(0)
    dev = a.device or "cpu"
    cfg = _fitcfg(SMOKE_CFG, mode="FIT")
    seeds = [0]
    fracs = [0.0, 0.20, 1.0]
    strats = ["S1", "S4"]
    models = ["matched", "mismatched"]
    print("=" * 72)
    print("EXP-CIRCUIT-SUFFICIENCY (F2) HARNESS SMOKE  [SYNTHETIC; pipeline test, NOT the pilot]")
    print("=" * 72)
    print(f"device={dev}  circuits={a.circuits}  cfg={SMOKE_CFG}")
    results = {}
    t_all = time.time()
    for seed in seeds:
        pc = harness.prepare_circuits(seed=seed, n_circuits=a.circuits, n_neurons=3,
                                      device=dev, cfg=cfg)
        osc = pc["true_read"]["oscillating"].float().mean().item()
        print(f"\nseed {seed}: GT oscillating frac={osc:.2f}  edges/circuit="
              f"{int(pc['extracted']['exists'][0].sum())}")
        for model in models:
            for strat in strats:
                for f in fracs:
                    t0 = time.time()
                    r = harness.run_cell(arch="ARCH-CPG", strategy=strat, budget_frac=f,
                                         model=model, mode="FIT", noise="none", seed=seed,
                                         n_circuits=a.circuits, n_neurons=3, cfg=cfg,
                                         device=dev, precomp=pc)
                    results[(model, strat, f)] = r
                    print(f"  {model:10s} {strat} f={f:4.2f}  A={r['A_mean']:.3f}  "
                          f"paramErr={r['param_rel_err_mean']:.2f}  meas={r['n_measured_mean']:.1f}  "
                          f"fit_steps={r['n_fit_steps']}  sel_sims={r['n_selection_sims']}  "
                          f"{time.time()-t0:.1f}s")

    # ---- checks ----
    print("\n" + "-" * 72)
    print("CHECKS")
    # A(f) monotone-ish (matched, per strategy): A(100) >= A(0)
    for strat in strats:
        a0 = results[("matched", strat, 0.0)]["A_mean"]
        a100 = results[("matched", strat, 1.0)]["A_mean"]
        print(f"  [monotone] matched {strat}: A(0)={a0:.3f} -> A(100)={a100:.3f}  "
              f"{'OK' if a100 >= a0 - 1e-6 else 'NOT-monotone (flag)'}")
    # rev2 FIX #2 mismatch-capacity floor at f=100
    for strat in strats:
        am = results[("mismatched", strat, 1.0)]["A_mean"]
        amatch = results[("matched", strat, 1.0)]["A_mean"]
        sev = am / (amatch + 1e-9)
        ok = am >= T_FLOOR
        print(f"  [capacity-floor FIX#2] mismatched {strat} A(f=100)={am:.3f} "
              f"(floor T={T_FLOOR}) -> {'REACHES floor' if ok else 'BELOW floor => UNINTERPRETABLE for H3'}; "
              f"severity A_mis/A_match={sev:.2f}")
    # rev2 FIX #5 fit-budget parity: identical n_fit_steps across all strategies
    steps = {k: v["n_fit_steps"] for k, v in results.items()}
    parity = len(set(steps.values())) == 1
    print(f"  [fit-budget parity FIX#5] n_fit_steps across all cells = {sorted(set(steps.values()))}  "
          f"-> {'EQUAL (parity holds)' if parity else 'UNEQUAL (BUG)'}")
    # Mode-FIT compute measured
    fit_sims = sum(v["n_fit_sims"] for v in results.values())
    print(f"  [compute] total Mode-FIT fwd/bwd sims this smoke = {fit_sims}; "
          f"per-cell n_fit_sims = {results[('matched','S1',0.2)]['n_fit_sims']}")
    print(f"\n  total smoke wall = {time.time()-t_all:.1f}s")

    # dump results
    outdir = os.environ.get("JOB_CHECKPOINT_DIR", HERE)
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, "smoke_results.json")
    with open(out, "w") as f:
        json.dump({f"{k[0]}|{k[1]}|{k[2]}": v for k, v in results.items()}, f, indent=1)
    print(f"  results -> {out}")
    print("=" * 72)
    print("HARNESS SMOKE COMPLETE (pipeline ran; firewall tested separately in test_firewall.py)")
    print("=" * 72)
    if not parity:
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    sub = ap.add_subparsers(dest="cmd", required=True)

    rc = sub.add_parser("run-cell")
    rc.add_argument("--arch", default="ARCH-CPG")
    rc.add_argument("--strategy", default="S1")
    rc.add_argument("--f", type=float, default=0.2)
    rc.add_argument("--model", default="matched", choices=["matched", "mismatched"])
    rc.add_argument("--mode", default="FIT", choices=["FIT", "IMPUTE"])
    rc.add_argument("--noise", default="none")
    rc.add_argument("--seed", type=int, default=0)
    rc.add_argument("--circuits", type=int, default=20)
    rc.add_argument("--neurons", type=int, default=3)
    rc.add_argument("--cfg", default="pilot", choices=["pilot", "smoke", "mini"])
    rc.add_argument("--device", default=None)
    rc.add_argument("--out", default=None)
    rc.set_defaults(fn=cmd_run_cell)

    ej = sub.add_parser("emit-jobs")
    ej.add_argument("--store", required=True)
    ej.add_argument("--arch", default="ARCH-CPG")
    ej.add_argument("--fracs", default="0,0.05,0.20,0.60,1.0")
    ej.add_argument("--strategies", default="S0,S1,S2,S4")
    ej.add_argument("--models", default="matched,mismatched")
    ej.add_argument("--noises", default="none")
    ej.add_argument("--seeds", default="0")
    ej.add_argument("--circuits", type=int, default=20)
    ej.add_argument("--neurons", type=int, default=3)
    ej.add_argument("--mode", default="FIT")
    ej.add_argument("--node", default=None)
    ej.add_argument("--device", default="cuda")
    ej.add_argument("--cfg", default="pilot", choices=["pilot", "smoke", "mini"])
    ej.add_argument("--max_seconds", type=int, default=5400)
    ej.set_defaults(fn=cmd_emit_jobs)

    sm = sub.add_parser("smoke")
    sm.add_argument("--circuits", type=int, default=6)
    sm.add_argument("--device", default="cpu")
    sm.set_defaults(fn=cmd_smoke)

    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
