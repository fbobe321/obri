"""EXP-WORM / ADD-MEASURED-PROPERTY — adapter validation (required before the gated run).

Demonstrates (not asserts) the three things the design requires of the MeasuredConstraint
adapter:
  1. batched == serial equivalence of SignedForward (float64 ~1e-12; float32 production path);
  2. M superset B: with the table set to B's presynaptic default everywhere, the adapter
     reproduces the connectome-only baseline BIT-IDENTICALLY (masks and forward output);
  3. the scramble nulls (plain / flip_matched / degree_matched) are well-formed and
     deterministic (correct marginals / per-presyn flip counts).

Pure-CPU, torch-only; reads ONLY the connectome + frozen sign table (no functional/held data).
"""
import os
import sys

import numpy as np
import pytest

torch = pytest.importorskip("torch")

GPU = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                   "experiments", "EXP-WORM", "gpu")
if GPU not in sys.path:
    sys.path.insert(0, GPU)

CONN = os.path.join(GPU, "outputs", "cook_herm.npz")
TABLE = os.path.join(GPU, "receptor_sign_table.npz")

pytestmark = pytest.mark.skipif(
    not (os.path.exists(CONN) and os.path.exists(TABLE)),
    reason="cook_herm.npz and/or receptor_sign_table.npz not present")


def _load_conn():
    z = np.load(CONN, allow_pickle=True)
    return ([str(n) for n in z["names"]], z["chem"].astype(np.float32),
            z["gap"].astype(np.float32), z["sign"].astype(np.float32))


def _rand_theta(P, seed=0):
    import worm_infer as W
    rng = np.random.default_rng(seed)
    cols = [rng.uniform(*W.PRIOR[k], P) for k in W.PARAMS]
    return np.column_stack(cols).astype(np.float32)


def _stim_indices(N, k=12, seed=1):
    rng = np.random.default_rng(seed)
    return sorted(rng.choice(N, size=k, replace=False).tolist())


# ------------------------------------------------------------------ equivalence
def _batched_vs_serial_maxdiff(fwd, theta, stim_idx):
    """max |serial responses() - batched responses_batched()| over all (param,stim,neuron)."""
    R_serial = fwd.responses(theta, stim_idx)            # (P,S,N) serial per-stim loop
    R_batched, _bad = fwd.responses_batched(theta, stim_idx)  # (P,S,N) one kernel
    return float(np.max(np.abs(R_serial.astype(np.float64) - R_batched.astype(np.float64))))


def test_batched_equals_serial_float64():
    from measured_constraint import MeasuredConstraint
    names, chem, gap, _signB = _load_conn()
    mc = MeasuredConstraint(TABLE)
    assert mc.names == names, "frozen table neuron ordering must match the connectome"
    fwd = mc.make_forward(chem, gap, mode="receptor", device="cpu", dtype=torch.float64)
    theta = _rand_theta(8, seed=3)
    stim = _stim_indices(len(names))
    d = _batched_vs_serial_maxdiff(fwd, theta, stim)
    assert d < 1e-12, f"float64 batched!=serial max_abs_diff={d:.2e}"


def test_batched_equals_serial_float32():
    from measured_constraint import MeasuredConstraint
    names, chem, gap, _signB = _load_conn()
    mc = MeasuredConstraint(TABLE)
    fwd = mc.make_forward(chem, gap, mode="receptor", device="cpu", dtype=torch.float32)
    d = _batched_vs_serial_maxdiff(fwd, _rand_theta(8, seed=4), _stim_indices(len(names)))
    assert d < 1e-5, f"float32 batched!=serial max_abs_diff={d:.2e}"


# ------------------------------------------------------------------ M superset B
def test_default_table_reproduces_B_bit_identical():
    """Adapter with sign table == B's presynaptic default must reproduce Forward bit-for-bit."""
    from worm_infer import Forward
    from measured_constraint import MeasuredConstraint, SignedForward
    names, chem, gap, signB = _load_conn()
    mc = MeasuredConstraint(TABLE)

    base = Forward(names, chem, gap, signB, device="cpu")                 # row-mask baseline
    adapt = SignedForward(names, chem, gap, mc.sign_matrix(mode="default"),
                          device="cpu", dtype=torch.float32)
    # 1) masks bit-identical
    assert torch.equal(base.Wc_exc, adapt.Wc_exc)
    assert torch.equal(base.Wc_inh, adapt.Wc_inh)
    assert torch.equal(base.Wg, adapt.Wg)
    # 2) forward output bit-identical
    theta = _rand_theta(6, seed=5)
    stim = _stim_indices(len(names))
    Rb, _ = base.responses_batched(theta, stim)
    Ra, _ = adapt.responses_batched(theta, stim)
    assert np.array_equal(Rb, Ra), "default-table adapter diverges from B"


def test_receptor_table_actually_differs_from_B():
    """Sanity: the real receptor table must differ from B (otherwise there is no new info)."""
    from measured_constraint import MeasuredConstraint
    mc = MeasuredConstraint(TABLE)
    assert not np.array_equal(mc.edge_signs("receptor"), mc.edge_signs("default"))
    assert int(mc.flip.sum()) > 0
    # the flipped edges are exactly where receptor sign != presyn default
    recomputed = (mc.sign != mc.default_edge_sign)
    assert np.array_equal(recomputed, mc.flip)


# ------------------------------------------------------------------ nulls
def test_plain_null_preserves_marginal():
    from measured_constraint import MeasuredConstraint
    mc = MeasuredConstraint(TABLE)
    real = mc.edge_signs("receptor")
    for seed in (0, 1, 7):
        sc = mc.edge_signs("plain", seed=seed)
        assert sorted(sc.tolist()) == sorted(real.tolist()), "plain must preserve +/- marginal"


def test_flip_matched_preserves_per_presyn_flip_count():
    from measured_constraint import MeasuredConstraint
    mc = MeasuredConstraint(TABLE)
    sc = mc.edge_signs("flip_matched", seed=2)
    default = mc.default_edge_sign
    # same number of flips overall AND per presynaptic neuron; non-flips keep presyn default
    assert int((sc != default).sum()) == int(mc.flip.sum())
    for p in np.unique(mc.pre):
        m = mc.pre == p
        assert int((sc[m] != default[m]).sum()) == int(mc.flip[m].sum())
        # every deviation is away from the presyn default (to its opposite)
        dev = m & (sc != default)
        assert np.all(sc[dev] == -mc.signB[p])


def test_degree_matched_preserves_marginal():
    from measured_constraint import MeasuredConstraint
    mc = MeasuredConstraint(TABLE)
    real = mc.edge_signs("receptor")
    sc = mc.edge_signs("degree_matched", seed=5)
    assert sorted(sc.tolist()) == sorted(real.tolist())


def test_nulls_are_deterministic_and_seed_sensitive():
    from measured_constraint import MeasuredConstraint
    mc = MeasuredConstraint(TABLE)
    for mode in ("plain", "flip_matched", "degree_matched"):
        a = mc.edge_signs(mode, seed=11)
        a2 = mc.edge_signs(mode, seed=11)
        b = mc.edge_signs(mode, seed=12)
        assert np.array_equal(a, a2), f"{mode} not deterministic for fixed seed"
        assert not np.array_equal(a, b), f"{mode} not seed-sensitive"


if __name__ == "__main__":
    # Standalone report (also runnable under pytest).
    from measured_constraint import MeasuredConstraint
    names, chem, gap, signB = _load_conn()
    mc = MeasuredConstraint(TABLE)
    stim = _stim_indices(len(names))
    f64 = mc.make_forward(chem, gap, mode="receptor", device="cpu", dtype=torch.float64)
    f32 = mc.make_forward(chem, gap, mode="receptor", device="cpu", dtype=torch.float32)
    d64 = _batched_vs_serial_maxdiff(f64, _rand_theta(8, 3), stim)
    d32 = _batched_vs_serial_maxdiff(f32, _rand_theta(8, 4), stim)
    import json
    print(json.dumps(dict(
        summary=mc.summary(),
        batched_vs_serial_max_abs_diff_float64=d64,
        batched_vs_serial_max_abs_diff_float32=d32,
    ), indent=2))
