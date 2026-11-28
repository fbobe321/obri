"""Make the modular package importable by bare module name under pytest AND the
zero-dependency runner, and expose the shared npz path + a per-step Iext generator."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MODULAR = os.path.normpath(os.path.join(HERE, ".."))
if MODULAR not in sys.path:
    sys.path.insert(0, MODULAR)

import _bootstrap  # noqa: E402,F401  (puts ../closedloop on sys.path, sets DATA_NPZ)

NPZ = _bootstrap.DATA_NPZ


def env_iext(ns, torch, seed=7, amp=6.0):
    """A deterministic, time-VARYING Iext stream: tonic env drive into AVBL/AVBR plus a
    small seeded per-step perturbation, so the bit-identity test exercises nonzero,
    changing external current (not just the zero-input trajectory)."""
    g = torch.Generator().manual_seed(seed)
    idx = ns.index(["AVBL", "AVBR"])

    def gen():
        while True:
            I = 0.05 * torch.randn(ns.B, ns.N, generator=g)
            for i in idx:
                I[:, i] += amp
            yield I
    return gen()
