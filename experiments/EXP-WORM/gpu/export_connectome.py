"""EXP-WORM / C-GPU — export the REAL Cook 2019 hermaphrodite connectome to a
self-contained .npz so the batched simulator can run on GPU nodes that do NOT have
`cect` or the OBRI repo on their filesystem.

Reuses the committed EXP-CELEGANS01 loader (`celegans_connectome.load_cook`), which
reads Cook et al. 2019 (sex: Hermaphrodite) chemical + symmetric gap-junction sheets
via the `cect` ConnectomeToolbox. NOTHING is re-derived here.

Output (gitignored): experiments/EXP-WORM/gpu/outputs/cook_herm.npz
  names    (N,)  str   neuron names (sorted, name-indexed [pre, post])
  chem     (N,N) f32   chemical synapse counts  [pre, post]
  gap      (N,N) f32   symmetric gap-junction counts [i, j]
  sign     (N,)  f32   presynaptic sign: -1 GABAergic (inhibitory), +1 otherwise

This is the ONLY step that depends on cect / the OBRI venv. Everything downstream
(worm_batch_sim.py, benchmark.py) consumes the npz and needs only torch + numpy.
"""
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
CELEGANS01 = os.path.normpath(os.path.join(HERE, "..", "..", "EXP-CELEGANS01"))
OUT = os.path.join(HERE, "outputs", "cook_herm.npz")


def main():
    sys.path.insert(0, CELEGANS01)
    from celegans_connectome import load_cook, GABA  # committed, cect-backed

    names, chem, gap = load_cook()
    sign = np.array([-1.0 if nm in GABA else 1.0 for nm in names], dtype=np.float32)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    np.savez_compressed(
        OUT,
        names=np.array(names),
        chem=chem.astype(np.float32),
        gap=gap.astype(np.float32),
        sign=sign,
    )
    print(f"[export] N={len(names)} chem_edges={(chem>0).sum()} "
          f"gap_edges={(gap>0).sum()} GABA={(sign<0).sum()} -> {OUT}")


if __name__ == "__main__":
    main()
