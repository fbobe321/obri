"""Unit tests for EXP-SHDBENCH01 B4-CONFIRM (robustness replication of the B4 positive).

Covers the B4-CONFIRM deliverable contract:
  - Study B (to-convergence) refit uses the SPEAKER-DISJOINT VAL for early-stop ONLY -- the
    TEST split is never a training/early-stop monitor (no leakage); exactly one TEST load
    (the final eval);
  - Study A (more seeds) reuse is BIT-EXACT: the runner pulls committed seeds 0-4 from the
    committed B4 result and a live GUARD asserts the reproduced seed matches to full precision;
    determinism is checked here directly (same seed/config -> identical TEST output, for both
    the CTRL (B0) and the MECH (B4) arm) so the n>=10 reuse is sound;
  - CTRL is bit-for-bit (homeostasis=None is a strict B0 no-op; two CTRL runs identical);
  - the frozen near_mod regime is used WITHOUT re-selection (no regime sweep / selection path
    in the confirm runner).

Offline/synthetic; no SHD download needed. Run:
  .venv/bin/python -m pytest tests/test_shdbench01_b4confirm.py -q
"""
import os
import inspect

import numpy as np
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

from benchmark import snn_model as SM
from benchmark import mechanisms as MECH
from benchmark import run_mechanism_b4confirm as RUN
from benchmark.train import train_one, evaluate
from benchmark.augment import AugmentConfig


# --------------------------------------------------------- frozen regime, NO re-selection
def test_frozen_regime_is_near_mod_not_reselected():
    """The confirm runner must FREEZE near_mod (r*=0.18, beta=0.10, tau=20) and never
    re-select: no regime sweep / selection function in the runner source."""
    assert RUN.FROZEN_REGIME == "near_mod"
    assert MECH.HOMEO_REGIMES["near_mod"] == {"r_star": 0.18, "beta": 0.1, "tau": 20.0}
    src = inspect.getsource(RUN)
    assert "select_regime" not in src, "confirm runner must NOT re-select a regime"
    assert "DEFAULT_REGIMES" not in src, "confirm runner must NOT sweep regimes"


# --------------------------------------------------------- no TEST leakage (Study B early-stop)
def test_runner_loads_test_only_for_final_eval():
    """Exactly one load_binned('test') in the whole runner (the final eval)."""
    src = inspect.getsource(RUN)
    assert src.count('load_binned("test"') == 1, "exactly one TEST load (final eval) expected"


def test_convergence_arm_early_stops_on_val_not_test():
    """Study B's convergence function trains with the (Xval, yval) monitor and the ONLY TEST
    use is the post-training evaluate(); the TEST tensors are never passed to train_one."""
    sel = inspect.getsource(RUN.convergence_refit_and_test)
    # train_one receives the speaker-disjoint TRAIN split + VAL monitor (early-stop on val):
    assert "train_one(Xtr_red, ytr_red, Xval, yval" in sel, \
        "convergence refit must train on the disjoint train split with the disjoint val monitor"
    assert "patience=patience" in sel, "convergence refit must early-stop (patience) on the val"
    # TEST is only consumed by _finalize_run -> evaluate(); it is NEVER a train_one monitor arg.
    train_call = sel.split("train_one(", 1)[1].split(")", 1)[0]
    assert "Xte" not in train_call and "yte" not in train_call, \
        "TEST must not be a training/early-stop monitor in the convergence arm"


def test_studyA_frozen_arm_has_no_val_monitor():
    """Study A's fixed-budget refit must train with NO val monitor (train_one(..., None, None))
    for the full fixed epoch budget -- the original frozen protocol."""
    sa = inspect.getsource(RUN.frozen_refit_and_test)
    assert "train_one(Xtr_full, ytr_full, None, None" in sa, \
        "fixed-budget refit must pass no val monitor (fixed epoch budget, all train)"
    assert "patience=10**9" in sa, "fixed-budget refit must effectively disable early stopping"


# --------------------------------------------------------- bit-exact reuse / determinism
def _tiny_arrays(n=12, T=6, C=700, seed=0):
    rng = np.random.default_rng(seed)
    X = (rng.random((n, T, C)) > 0.9).astype(np.uint8)
    y = rng.integers(0, 20, size=n)
    return X, y


def test_ctrl_is_bit_for_bit_deterministic():
    """CTRL (homeostasis=None): two runs with the same seed/config give IDENTICAL TEST output
    -> the committed CTRL seeds can be reused bit-for-bit."""
    Xtr, ytr = _tiny_arrays(seed=1)
    Xte, yte = _tiny_arrays(n=8, seed=2)
    aug = AugmentConfig(enabled=True, binarize=True, jitter_bins=2, channel_drop_prob=0.10,
                        noise_prob=0.00)
    kw = dict(arch="recurrent", n_hidden=16, seed=0, epochs=2, batch=8, lr=2e-3,
              patience=10**9, max_minutes=5.0, ckpt_dir=None, n_threads=1, augment=aug,
              surr_scale=5.0, homeostasis=None)
    r1 = train_one(Xtr, ytr, None, None, **kw); a1, _ = evaluate(r1.pop("_model"), Xte, yte, batch=8)
    r2 = train_one(Xtr, ytr, None, None, **kw); a2, _ = evaluate(r2.pop("_model"), Xte, yte, batch=8)
    assert a1 == a2, f"CTRL not bit-for-bit deterministic: {a1} != {a2}"


def test_mech_b4_is_bit_for_bit_deterministic():
    """MECH (frozen near_mod B4): two runs with the same seed/config give IDENTICAL TEST
    output -> the committed MECH seeds can be reused bit-for-bit (B4 is deterministic)."""
    Xtr, ytr = _tiny_arrays(seed=3)
    Xte, yte = _tiny_arrays(n=8, seed=4)
    aug = AugmentConfig(enabled=True, binarize=True, jitter_bins=2, channel_drop_prob=0.10,
                        noise_prob=0.00)
    def _run():
        homeo = RUN._make_homeostasis()
        r = train_one(Xtr, ytr, None, None, arch="recurrent", n_hidden=16, seed=0, epochs=2,
                      batch=8, lr=2e-3, patience=10**9, max_minutes=5.0, ckpt_dir=None,
                      n_threads=1, augment=aug, surr_scale=5.0, homeostasis=homeo)
        return evaluate(r.pop("_model"), Xte, yte, batch=8)[0]
    assert _run() == _run(), "MECH (B4) not bit-for-bit deterministic across identical runs"


def test_make_homeostasis_uses_frozen_params():
    """The MECH seam built by the confirm runner carries exactly the frozen near_mod params."""
    h = RUN._make_homeostasis()
    assert h.enabled is True
    assert abs(h.r_star - 0.18) < 1e-12 and abs(h.beta - 0.10) < 1e-12 and abs(h.tau - 20.0) < 1e-12


def test_committed_b4_reference_matches_result_file():
    """The literal bit-exact reference in the runner must match the committed B4 result file
    (guards against the reference drifting from the artifact the guard asserts against)."""
    import json
    with open(RUN.B4_RESULT) as f:
        b4 = json.load(f)
    mech = [r["test_acc"] for r in b4["mech_frozen_runs"]]
    ctrl = [r["test_acc"] for r in b4["ctrl_frozen_runs"]]
    assert mech[:5] == RUN.B4_MECH_PER_SEED, "runner MECH reference drifted from committed B4"
    assert ctrl[:5] == RUN.B4_CTRL_PER_SEED, "runner CTRL reference drifted from committed B4"
    assert b4["regime_selection_on_sd_val"]["selected_regime"] == RUN.FROZEN_REGIME
