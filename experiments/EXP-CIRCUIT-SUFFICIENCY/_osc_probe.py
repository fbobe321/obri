"""Cheap oscillation probe: what fraction of GT circuits oscillate, spontaneously
(TRAIN, no drive) vs on the TEST perturbation, across seeds and sim length?
Uses ONLY the fast true simulator (forward-Euler). NOT biological. (agent, 2026-11-27)"""
import time, torch
import sim_cpg, harness
t0 = time.time()
DEV = "cuda:0"

def osc_frac(template, drive, T):
    tr = sim_cpg.forward(template, drive=drive, T=T, dt=0.05,
                         record_stride_ms=1.0, seed=harness.SEED_TEST)
    r = sim_cpg.readouts(tr)
    return float(r["oscillating"].float().mean()), r

for seed in [0, 1, 2]:
    tmpl = sim_cpg.draw_cpg_params(16, n_neurons=3, seed=seed, regime="pyloric", device=DEV)
    dtest = harness._test_drive(tmpl)
    for T in [1500.0, 2500.0]:
        f_spont, _ = osc_frac(tmpl, None, T)
        f_test, r = osc_frac(tmpl, dtest, T)
        per = r["network_period_ms"]
        print(f"seed={seed} T={T:.0f}  spont_osc={f_spont:.3f}  test_osc={f_test:.3f}  "
              f"median_period={float(per[torch.isfinite(per)].median()) if torch.isfinite(per).any() else float('nan'):.0f}ms  "
              f"({time.time()-t0:.1f}s)")
print(f"[done] {time.time()-t0:.1f}s")
