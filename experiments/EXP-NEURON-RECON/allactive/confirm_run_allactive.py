"""
CONFIRM all-active runner (ONE cell per process, fresh NEURON) for the NEW
confirmation cells. Reuses run_allactive.run_cell VERBATIM (same NEURON build,
dt=0.025ms, clipped [9,21]s window, gamma metric, per-cell checkpoint in ./ckpt).
Reads predict_Noise2 sweeps from confirm_manifest.json.

usage: confirm_run_allactive.py <cid>
"""
import sys, os, json
sys.path.insert(0, "experiments/EXP-NEURON-RECON")
import numpy as np
from run_allactive import run_cell

HERE = "experiments/EXP-NEURON-RECON"
AA = f"{HERE}/allactive"


def main():
    if len(sys.argv) < 2:
        print("usage: confirm_run_allactive.py <cid>"); sys.exit(1)
    cid = sys.argv[1]
    man = json.load(open(f"{AA}/confirm_manifest.json"))
    sws = man["cells"][cid]["splitC"]["predict_Noise2"]
    _, out = run_cell(cid, sws)
    gs = [p["gamma_allactive"] for p in out["per_sweep"] if p["gamma_allactive"] is not None]
    print(f"DONE {cid}: nseg={out['nseg']} mean_gamma_AA="
          f"{np.mean(gs) if gs else float('nan'):.3f} ({out['cell_wall_s']}s)", flush=True)


if __name__ == "__main__":
    main()
