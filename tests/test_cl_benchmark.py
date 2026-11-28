"""Unit tests for EXP-SHDBENCH01 CL v1 (leakage-safe class-incremental continual learning).

Covers the CL deliverable contract:
  - leakage-safe evaluation: the shared readout is masked ONLY to a set of classes (training
    progress), NEVER the per-sample task id; masked argmax is restricted to allowed columns,
  - the six CL metrics are computed correctly on a hand-built accuracy matrix (final accuracy,
    forgetting, backward transfer, forward transfer, sample-efficiency, learning stability),
  - the class-ordering / task-partition helpers are deterministic and disjoint,
  - CTRL (B0) is bit-exact same-device across repeats and MECH (B4) differs (paired alignment),
  - the runner never uses a per-sample task id at R-matrix eval time (source guard).

Offline/synthetic; no SHD download needed. Run:
  .venv/bin/python -m pytest tests/test_cl_benchmark.py -q
"""
import os
import inspect

import numpy as np
import pytest
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

from benchmark import run_cl_benchmark as CL
from benchmark import metrics as M


# --------------------------------------------------------------- ordering / partition helpers
def test_class_orderings_deterministic_and_valid():
    a = CL.class_orderings(3)
    b = CL.class_orderings(3)
    assert a == b                                   # deterministic
    assert a[0] == list(range(20))                  # ordering 0 = identity
    for o in a:
        assert sorted(o) == list(range(20))         # each a permutation of 0..19
    assert len({tuple(o) for o in a}) == 3          # distinct


def test_task_classes_partition_disjoint():
    tasks = CL.task_classes(list(range(20)), n_tasks=5, classes_per_task=4)
    assert len(tasks) == 5 and all(len(t) == 4 for t in tasks)
    flat = [c for t in tasks for c in t]
    assert sorted(flat) == list(range(20))          # disjoint cover
    # 10x2 also supported
    t2 = CL.task_classes(list(range(20)), n_tasks=10, classes_per_task=2)
    assert len(t2) == 10 and sorted(c for t in t2 for c in t) == list(range(20))


# --------------------------------------------------------------- leakage-safe masked eval
class _FixedLogits(torch.nn.Module):
    """A stub model returning preset logits (ignores the input) -> lets us test masking exactly."""
    def __init__(self, logits):
        super().__init__()
        self._logits = torch.tensor(logits, dtype=torch.float32)
        self._ptr = 0
    def eval(self):
        return self
    def forward(self, xb):
        n = xb.shape[0]
        out = self._logits[self._ptr:self._ptr + n]
        self._ptr += n
        return out


def test_masked_accuracy_restricts_argmax_to_allowed_classes():
    # sample 0 true label 1; global argmax is class 3 (not allowed) but allowed={0,1} -> picks 1 (correct)
    # sample 1 true label 0; allowed={0,1}; logits favor 0 -> correct
    logits = [[0.1, 0.9, 0.2, 5.0] + [0.0] * 16,     # global max col 3, allowed max col 1
              [0.8, 0.2, 0.0, 9.0] + [0.0] * 16]     # global max col 3, allowed max col 0
    X = np.zeros((2, 3, 700), dtype=np.uint8)
    y = np.array([1, 0])
    m = _FixedLogits(logits)
    acc = CL.masked_accuracy(m, X, y, allowed_classes={0, 1}, batch=2, device="cpu")
    assert acc == 1.0                                # masking to {0,1} recovers both

    # if the true classes are NOT in the allowed set, accuracy must be 0 (cannot leak via task id)
    m2 = _FixedLogits(logits)
    acc0 = CL.masked_accuracy(m2, X, y, allowed_classes={5, 6}, batch=2, device="cpu")
    assert acc0 == 0.0


def test_masked_accuracy_allowed_all_equals_plain_argmax():
    logits = [[0.1, 0.9, 0.2, 5.0] + [0.0] * 16]
    X = np.zeros((1, 2, 700), dtype=np.uint8)
    y = np.array([3])                                # global argmax is 3
    m = _FixedLogits(logits)
    assert CL.masked_accuracy(m, X, y, allowed_classes=set(range(20)), batch=1, device="cpu") == 1.0


# --------------------------------------------------------------- the six CL metrics on a known R
def test_cl_metrics_hand_computed():
    # K=3 lower-triangular retention matrix; upper super-diagonal holds pre-exposure (FWT).
    #        j=0    j=1    j=2
    # i=0 [ 0.90 | 0.20 |  -  ]   R[0,1]=0.20 = task1 zero-shot after task0 (pre-exposure)
    # i=1 [ 0.70 | 0.80 | 0.10 ]  R[1,2]=0.10 = task2 zero-shot after task1
    # i=2 [ 0.60 | 0.50 | 0.75 ]
    R = np.array([[0.90, 0.20, 0.00],
                  [0.70, 0.80, 0.10],
                  [0.60, 0.50, 0.75]])
    R_random = [0.05, 0.05, 0.05]                    # random-init zero-shot per task
    out = M.continual_learning_metrics(R, R_random=R_random)
    # final accuracy = mean last row = (0.60+0.50+0.75)/3
    assert out["final_accuracy"] == pytest.approx((0.60 + 0.50 + 0.75) / 3)
    # forgetting over j=0,1 using POST-exposure rows (i>=j): best0=max(.90,.70,.60)=.90 final .60 -> .30
    #                                                        best1=max(.80,.50)=.80 final .50 -> .30
    assert out["forgetting"] == pytest.approx((0.30 + 0.30) / 2)
    # backward transfer over j=0,1: (R[2,0]-R[0,0]) + (R[2,1]-R[1,1]) = (.60-.90)+(.50-.80)
    assert out["backward_transfer"] == pytest.approx(((0.60 - 0.90) + (0.50 - 0.80)) / 2)
    # forward transfer over j=1,2: (R[0,1]-R_random[1]) + (R[1,2]-R_random[2]) = (.20-.05)+(.10-.05)
    assert out["forward_transfer"] == pytest.approx(((0.20 - 0.05) + (0.10 - 0.05)) / 2)
    # stability: across-task final-acc std of the last row
    assert out["learning_stability"]["across_task_final_acc_std"] == pytest.approx(
        float(np.std([0.60, 0.50, 0.75])))


def test_forgetting_ignores_pre_exposure_rows():
    # pre-exposure R[0,1] is HIGH (0.99); it must NOT count as task-1 "best ever" (only i>=1 rows do)
    R = np.array([[0.90, 0.99, 0.00],
                  [0.70, 0.40, 0.00],
                  [0.60, 0.30, 0.50]])
    out = M.continual_learning_metrics(R)
    # task1 best over i>=1 = max(0.40, 0.30)=0.40, final 0.30 -> forgetting 0.10 (NOT 0.99-0.30)
    f1 = 0.40 - 0.30
    f0 = 0.90 - 0.60
    assert out["forgetting"] == pytest.approx((f0 + f1) / 2)


def test_sample_efficiency_examples_to_target():
    # one task, curve rises; best acc 0.80, target_frac 0.8 -> threshold 0.64; first point >=0.64 is at 300 ex
    curves = [[{"examples": 100, "acc": 0.30},
               {"examples": 200, "acc": 0.50},
               {"examples": 300, "acc": 0.70},
               {"examples": 400, "acc": 0.80}]]
    R = np.array([[0.8]])
    out = M.continual_learning_metrics(R, within_task_curves=curves, target_frac=0.8)
    se = out["sample_efficiency"]
    assert se["per_task_examples_to_target"] == [300.0]
    assert se["mean_examples_to_target"] == pytest.approx(300.0)


def test_missing_inputs_return_none_not_fake():
    R = np.array([[0.9, 0.0], [0.5, 0.6]])
    out = M.continual_learning_metrics(R)              # no R_random, no curves
    assert out["forward_transfer"] is None
    assert out["sample_efficiency"] is None


# --------------------------------------------------------------- CTRL bit-exact; MECH differs
def _tiny_data(n_per_class=6, classes=(0, 1, 2, 3), T=6, C=700, seed=0):
    rng = np.random.default_rng(seed)
    Xs, ys = [], []
    for c in classes:
        x = (rng.random((n_per_class, T, C)) > 0.92).astype(np.uint8)
        Xs.append(x); ys.append(np.full(n_per_class, c))
    return np.concatenate(Xs), np.concatenate(ys)


def _run_tiny(arm, seed, replay=0):
    Xtr, ytr = _tiny_data(n_per_class=8, seed=1)
    Xte, yte = _tiny_data(n_per_class=4, seed=2)
    tasks = CL.task_classes(list(range(20)), n_tasks=2, classes_per_task=2)  # [[0,1],[2,3]]
    return CL.run_sequence(
        arm, ordering=list(range(20)), seed=seed, Xtr_full=Xtr, ytr_full=ytr,
        Xte=Xte, yte=yte, tasks=tasks, task_epochs=1, batch=16, lr=2e-3,
        replay_budget=replay, max_minutes_task=1.0, threads=1, n_hidden=8,
        surr_scale=5.0, binarize=True, device="cpu", log=lambda *a, **k: None)


def test_ctrl_bit_exact_same_device_across_repeats():
    """Two B0 (CTRL) runs, same seed/device -> identical R-matrix (no extra RNG; reproducible)."""
    a = _run_tiny("CTRL", seed=0)
    b = _run_tiny("CTRL", seed=0)
    assert np.array_equal(np.asarray(a["R"]), np.asarray(b["R"]))


def test_mech_capacity_matched_to_ctrl():
    """The B4 (MECH) arm adds ZERO trainable params vs the conventional B0 (CTRL) arm."""
    mech = _run_tiny("MECH", seed=0)
    ctrl = _run_tiny("CTRL", seed=0)
    assert mech["n_params"] == ctrl["n_params"]            # capacity-matched by construction


def test_b4_near_mod_seam_is_active_changes_forward():
    """The regime the CL MECH arm uses (near_mod) is a REAL seam: with it ON the recurrent
    forward differs from B0 on a dense batch (authoritative, discretization-independent signal;
    the coarse tiny-R-matrix can coincide, the continuous forward does not)."""
    from benchmark import snn_model as SM
    from benchmark.mechanisms import Homeostasis, HOMEO_REGIMES
    x = (torch.rand(3, 60, 700) > 0.6).float()            # dense enough that hidden units fire
    b0 = SM.build_model(arch="recurrent", n_hidden=64, seed=5)
    b4 = SM.build_model(arch="recurrent", n_hidden=64, seed=5,
                        homeostasis=Homeostasis(enabled=True, **HOMEO_REGIMES[CL.B4_REGIME]))
    b0.train(); b4.train()
    assert not torch.equal(b0(x), b4(x))                  # near_mod homeostasis changes the forward


# --------------------------------------------------------------- source guard: no task-id leakage
def test_eval_uses_seen_progress_not_per_sample_taskid():
    """The R-matrix eval mask is the SEEN-so-far class set (training progress), not a per-sample
    task id. Guard the code against regressing to task-IL (which would trivialize forgetting)."""
    src = inspect.getsource(CL.run_sequence)
    # R-matrix fill masks each column eval to `seen` (the progress set), identical for all samples
    assert "masked_accuracy(model, Xtej, ytej, seen" in src
    # masked_accuracy takes a class SET, never a per-sample task label
    sig = inspect.signature(CL.masked_accuracy)
    assert "allowed_classes" in sig.parameters
    assert "task_id" not in sig.parameters and "task_ids" not in sig.parameters


def test_metrics_multiobjective_not_collapsed():
    """The metrics dict exposes each axis separately (no single collapsed CL score)."""
    R = np.array([[0.9, 0.0], [0.5, 0.6]])
    out = M.continual_learning_metrics(R)
    for k in ("final_accuracy", "forgetting", "backward_transfer", "forward_transfer",
              "sample_efficiency", "learning_stability"):
        assert k in out
    assert "score" not in out and "combined" not in out
