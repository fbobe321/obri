"""DEFINITIVE F2 mismatch-benchmark (agent takeover, 2026-11-27).

Valid cfg (default FitConfig: T_fit=400, n_fit_steps=10, T_score=2500 -> GT oscillates).
seed=0 gives ~0.875 test-oscillating. Reports A over OSCILLATING GT only (the floor metric).

Q1 already settled separately: NO leak (mismatched S0 f0 est_in bit-identical to S4 f0).
Here:
  Q2  matched    S1 f=100  -> ceiling (expect ~1.0, inverse-crime upper bound)
  Q3  mismatched S1 f=100  -> clean capacity; A_over_osc_GT >= T_FLOOR(0.50) ?

NOT biological. Verification/benchmark only.
"""
import time, sys, torch
import harness, reconstruct
from reconstruct import FitConfig
t0 = time.time()
CFG = FitConfig()           # defaults: n_fit_steps=10, T_fit=400, T_score=2500
SEED = int(sys.argv[1]) if len(sys.argv) > 1 else 0
DEV = sys.argv[2] if len(sys.argv) > 2 else "cuda:0"
N_CIRC = 16

pc = harness.prepare_circuits(seed=SEED, n_circuits=N_CIRC, n_neurons=3,
                              regime="pyloric", device=DEV, cfg=CFG)
gt_osc = pc["true_read"]["oscillating"].bool()
print(f"[prep] {time.time()-t0:.1f}s  gt_test_osc={int(gt_osc.sum())}/{N_CIRC} "
      f"({float(gt_osc.float().mean()):.3f})", flush=True)

def cell(strategy, f, model):
    r = harness.run_cell(strategy=strategy, budget_frac=f, model=model,
                         seed=SEED, n_circuits=N_CIRC, cfg=CFG, device=DEV, precomp=pc)
    A = torch.tensor(r["per_circuit"]["A"])
    go = torch.tensor(r["per_circuit"]["gt_osc"]).bool()
    A_osc = float(A[go].mean()) if go.any() else float("nan")
    return r, A_osc, int(go.sum())

r2, a2, n2 = cell("S1", 1.0, "matched")
print(f"[Q2] matched    S1 f=100  A_mean={r2['A_mean']:.4f}  A_over_oscGT={a2:.4f} "
      f"(n_osc={n2})  ({time.time()-t0:.1f}s)", flush=True)

r3, a3, n3 = cell("S1", 1.0, "mismatched")
print(f"[Q3] mismatched S1 f=100  A_mean={r3['A_mean']:.4f}  A_over_oscGT={a3:.4f} "
      f"(n_osc={n3})  rc_gz={r3.get('rc_gz_scale')}, rc_drive={r3.get('rc_drive')}  "
      f"({time.time()-t0:.1f}s)", flush=True)
print(f"[VERDICT] matched_ceiling={a2:.3f}  mismatch_capacity={a3:.3f}  "
      f"FLOOR={reconstruct.T_FLOOR}  mismatch_PASSES_FLOOR={a3>=reconstruct.T_FLOOR}", flush=True)
print(f"[done] {time.time()-t0:.1f}s", flush=True)
