"""EXP-WORM / A3 closed-loop — export the MEASURED connectome + the MEASURED
neuron->muscle (NMJ) map to a self-contained .npz, so the closed loop can run under
the torch venv (venv-eworm) without needing `cect` on the same interpreter.

This is the ONLY step that depends on `cect` (run under venv-c302). Everything
downstream (connectome_ns.py, body.py, bridge.py, run_closed_loop.py) consumes the
npz and needs only numpy + torch.

Source of truth:
  - neurons + chem + gap : Cook et al. 2019 (sex: Hermaphrodite), via the COMMITTED
    EXP-CELEGANS01 loader `celegans_connectome.load_cook` (cect Cook2019HermReader).
    IDENTICAL neuron ordering to the C-GPU track (gpu/export_connectome.py).
  - NMJ (neuron -> body-wall muscle) : cect reader.read_muscle_data(), chemical
    (Generic_CS) edges onto body-wall muscles MDL/MDR/MVL/MVR 01..24.

NOTHING is re-derived or tuned here. Body-wall muscles are reduced to a planar
dorsal/ventral x 24-row layout (L+R quadrants summed) for the 2-D body.

Output (gitignored): experiments/EXP-WORM/data/loop_data.npz
  names      (N,)      str   neuron names (sorted; row/col index of chem/gap/sign)
  chem       (N,N)     f32   chemical synapse counts [pre, post]
  gap        (N,N)     f32   symmetric gap-junction counts [i, j]
  sign       (N,)      f32   presyn sign: -1 GABAergic (inhibitory), +1 otherwise
  nmj_dorsal (N, 24)   f32   chem synapse counts neuron -> dorsal muscle row r (MD*)
  nmj_ventral(N, 24)   f32   chem synapse counts neuron -> ventral muscle row r (MV*)
  n_rows     int             number of muscle rows (24)
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CELEGANS01 = os.path.normpath(os.path.join(HERE, "..", "..", "EXP-CELEGANS01"))
OUT = os.path.normpath(os.path.join(HERE, "..", "data", "loop_data.npz"))
N_ROWS = 24  # body-wall muscle rows per quadrant (01..24)


def main():
    sys.path.insert(0, CELEGANS01)
    from celegans_connectome import load_cook, GABA  # committed, cect-backed

    names, chem, gap = load_cook()
    N = len(names)
    idx = {n: i for i, n in enumerate(names)}
    sign = np.array([-1.0 if nm in GABA else 1.0 for nm in names], dtype=np.float32)

    # --- measured NMJ map from cect ---------------------------------------- #
    from cect.readers.Cook2019HermReader import get_instance
    reader = get_instance()
    _pre, _post, mconns = reader.read_muscle_data()

    nmj_d = np.zeros((N, N_ROWS), dtype=np.float32)
    nmj_v = np.zeros((N, N_ROWS), dtype=np.float32)
    kept = 0
    for c in mconns:
        if c.synclass != "Generic_CS":
            continue  # chemical NMJ only (gap-junction NMJ excluded)
        m = c.post_cell
        if len(m) < 5 or m[:2] not in ("MD", "MV"):
            continue  # body-wall muscles only (skip pharyngeal pm*, etc.)
        pre = c.pre_cell
        if pre not in idx:
            continue
        try:
            row = int(m[-2:]) - 1  # 01..24 -> 0..23
        except ValueError:
            continue
        if row < 0 or row >= N_ROWS:
            continue
        if m[:2] == "MD":
            nmj_d[idx[pre], row] += c.number
        else:
            nmj_v[idx[pre], row] += c.number
        kept += 1

    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    np.savez_compressed(
        OUT,
        names=np.array(names),
        chem=chem.astype(np.float32),
        gap=gap.astype(np.float32),
        sign=sign,
        nmj_dorsal=nmj_d,
        nmj_ventral=nmj_v,
        n_rows=np.int64(N_ROWS),
    )
    mn_d = int((nmj_d.sum(axis=1) > 0).sum())
    mn_v = int((nmj_v.sum(axis=1) > 0).sum())
    print(f"[export] N={N} chem_edges={(chem>0).sum()} gap_edges={(gap>0).sum()} "
          f"GABA={(sign<0).sum()}")
    print(f"[export] NMJ chem edges kept={kept}  dorsal-innervating neurons={mn_d}  "
          f"ventral-innervating neurons={mn_v}  rows={N_ROWS}")
    print(f"[export] -> {OUT}")


if __name__ == "__main__":
    main()
