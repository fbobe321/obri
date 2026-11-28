"""Metrics for the SHD SNN benchmark.

Phase A USES: classification accuracy + bootstrap/normal CIs, across-seed headline
CI. Phase B/C DESIGN (defined here, computed later): the six continual-learning
metrics and the hardware-measurement accounting the Foundation Report specifies.
Defining them here keeps one source of truth for the gated campaign.
"""
import numpy as np


# ---------------------------------------------------------------- accuracy + CI
def accuracy(logits, labels):
    logits = np.asarray(logits)
    labels = np.asarray(labels)
    return float((logits.argmax(axis=1) == labels).mean())


def wilson_ci(acc, n, z=1.96):
    """Wilson score interval for a proportion (accuracy on n test items)."""
    if n == 0:
        return (0.0, 0.0)
    denom = 1 + z * z / n
    center = (acc + z * z / (2 * n)) / denom
    half = z * np.sqrt(acc * (1 - acc) / n + z * z / (4 * n * n)) / denom
    return (float(center - half), float(center + half))


# two-sided 95% Student-t critical values by degrees of freedom (n-1).
# For the small seed counts here (n=3 -> df=2, t=4.303) a normal z=1.96 interval
# is far too NARROW and must NOT be used to claim CI separation (adversarial-review
# MAJOR). Use the t interval; and expose per-seed min/max so a nonparametric
# ordering argument (do ALL seeds of A exceed ALL seeds of B?) is available.
_T95 = {1: 12.706, 2: 4.303, 3: 3.182, 4: 2.776, 5: 2.571, 6: 2.447, 7: 2.365,
        8: 2.306, 9: 2.262, 10: 2.228, 11: 2.201, 12: 2.179, 13: 2.160, 14: 2.145,
        15: 2.131, 16: 2.120, 17: 2.110, 18: 2.101, 19: 2.093, 20: 2.086,
        25: 2.060, 30: 2.042, 40: 2.021, 60: 2.000, 120: 1.980}


def t95(df):
    """Two-sided 95% Student-t critical value for `df` degrees of freedom."""
    if df <= 0:
        return float("inf")
    if df in _T95:
        return _T95[df]
    for k in sorted(_T95):          # conservative: nearest tabulated df >= df
        if k >= df:
            return _T95[k]
    return 1.96                      # df > 120 -> normal limit


def across_seed_ci(accs, method="t"):
    """Mean +/- 95% CI across seeds (headline accuracy).

    method="t" (default, CORRECT for small n) uses the Student-t critical value;
    method="normal" keeps the old z=1.96 (documented as too narrow for n<30).
    Also returns per_seed_min/max for the nonparametric ordering check.
    """
    a = np.asarray(accs, dtype=float)
    n = len(a)
    mean = float(a.mean())
    sd = float(a.std(ddof=1)) if n > 1 else 0.0
    se = sd / np.sqrt(n) if n > 0 else 0.0
    crit = t95(n - 1) if method == "t" else 1.96
    half = crit * se if np.isfinite(crit) else float("nan")
    return {
        "mean": mean,
        "std": sd,
        "sem": float(se),
        "ci_method": method,
        "ci95_crit": float(crit),
        "ci95": [float(mean - half), float(mean + half)],
        "n_seeds": int(n),
        "per_seed": [float(x) for x in a],
        "per_seed_min": float(a.min()) if n else None,
        "per_seed_max": float(a.max()) if n else None,
    }


def paired_diff_ci(a, b, method="t", n_boot=10000, seed=0):
    """95% CI on the PAIRED per-seed difference d_i = a_i - b_i (arm A vs arm B).

    a, b are equal-length sequences aligned BY SEED (seed k -> a[k], b[k] share model
    init / data order / augmentation, differing only in the mechanism). Pairing removes
    the across-seed variance, so this is the correct test for "does the mechanism help".

      method="t"         : Student-t interval on the paired differences (correct for small n).
      method="bootstrap" : percentile bootstrap over the paired differences (seeded).

    `excludes_zero` is the decision rule: the mechanism helps (if mean>0) or hurts
    (if mean<0) ONLY when the CI excludes 0; otherwise the paired effect is neutral.
    """
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    assert a.shape == b.shape and a.ndim == 1 and len(a) >= 1, "paired arms must be aligned 1-D"
    d = a - b
    n = len(d)
    mean = float(d.mean())
    sd = float(d.std(ddof=1)) if n > 1 else 0.0
    se = sd / np.sqrt(n) if n > 0 else 0.0
    crit = None
    if method == "bootstrap":
        rng = np.random.default_rng(seed)
        boots = d[rng.integers(0, n, size=(n_boot, n))].mean(axis=1)
        lo, hi = float(np.percentile(boots, 2.5)), float(np.percentile(boots, 97.5))
    else:
        crit = t95(n - 1)
        half = crit * se if np.isfinite(crit) else float("nan")
        lo, hi = mean - half, mean + half
    return {
        "arm_a": [float(x) for x in a],
        "arm_b": [float(x) for x in b],
        "paired_diffs": [float(x) for x in d],
        "mean_diff": mean,
        "sd_diff": sd,
        "sem_diff": float(se),
        "method": method,
        "t_crit": (float(crit) if crit is not None else None),
        "n_boot": (int(n_boot) if method == "bootstrap" else None),
        "ci95": [float(lo), float(hi)],
        "n_pairs": int(n),
        "excludes_zero": bool(lo > 0.0 or hi < 0.0),
        "direction": ("helps" if (mean > 0 and (lo > 0.0 or hi < 0.0)) else
                      "hurts" if (mean < 0 and (lo > 0.0 or hi < 0.0)) else "neutral"),
    }


# ---------------------------------------------------------------- CL metrics (DESIGN)
def cl_metric_definitions():
    """The six required continual-learning metrics (PRD). Computed in Phase B/C.

    Evaluated on an accuracy matrix R[i, j] = test accuracy on task j after
    training through task i (i, j in 0..K-1), lower-triangular filled.
    """
    return {
        "final_accuracy": "mean_j R[K-1, j]  — average test accuracy over all tasks "
                          "after the full task sequence.",
        "forgetting": "mean_j ( max_i<=K-1 R[i, j] - R[K-1, j] )  — average drop from a "
                      "task's best-ever accuracy to its final accuracy (lower is better).",
        "forward_transfer": "mean_j ( R[j-1, j] - R_random[j] )  — accuracy on task j "
                            "BEFORE training on it, relative to a random/naive baseline "
                            "(zero-shot benefit from earlier tasks).",
        "sample_efficiency": "area under the (samples-seen -> accuracy) curve per task, "
                             "or #samples to reach a target accuracy; normalized across "
                             "methods on the SAME budget.",
        "adaptation_speed": "gradient steps (or wall-clock) for a new task to reach a "
                            "target fraction of its final accuracy.",
        "learning_stability": "variance of per-task accuracy across the sequence / across "
                              "seeds; and drift of earlier tasks during later training.",
        "_leakage_safety": "task identity must NOT be provided at inference (single shared "
                           "readout over all seen classes, class-incremental); any task-id "
                           "input would leak and invalidate forgetting/transfer.",
        "_capacity_control": "a capacity-matched control (same params/compute, mechanism "
                            "OFF) is required so a gain is not attributable to extra "
                            "parameters or compute rather than the mechanism.",
    }


def accuracy_matrix_metrics(R, R_random=None):
    """Compute final_accuracy, forgetting, (optional) forward_transfer from matrix R.

    R: (K, K) numpy array, R[i, j] = acc on task j after training through task i.
    Only the Phase A-testable subset (final acc, forgetting, FT if baseline given).
    """
    R = np.asarray(R, dtype=float)
    K = R.shape[0]
    final_acc = float(np.mean(R[K - 1, :]))
    forgetting = float(np.mean([np.max(R[:, j]) - R[K - 1, j] for j in range(K)]))
    out = {"final_accuracy": final_acc, "forgetting": forgetting, "K": K}
    if R_random is not None:
        R_random = np.asarray(R_random, dtype=float)
        ft = float(np.mean([R[j - 1, j] - R_random[j] for j in range(1, K)]))
        out["forward_transfer"] = ft
    return out


def continual_learning_metrics(R, R_random=None, within_task_curves=None,
                               seed_final_accuracies=None, target_frac=0.8):
    """The SIX required CL metrics (PRD / Foundation Report §5) from an accuracy matrix.

    R: (K, K) accuracy matrix, R[i, j] = TEST accuracy on task j AFTER training through
       task i (lower-triangular meaningful; R[i, j] for j > i is pre-exposure accuracy on
       a not-yet-trained task, used for forward transfer). Leakage-safe: each R[i, j] is
       evaluated with the SHARED readout masked ONLY to the classes seen through task i
       (never the per-sample task id).

    Standard class-incremental definitions (Lopez-Paz & Ranzato 2017 GEM; Chaudhry 2018):
      1. final_accuracy    : mean_j R[K-1, j]                         (higher better)
      2. forgetting        : mean_{j<K-1} ( max_{i<=K-1} R[i,j] - R[K-1,j] )  (lower better)
      3. backward_transfer : mean_{j<K-1} ( R[K-1,j] - R[j,j] )       (>=0 good; <0 = forgetting)
      4. forward_transfer  : mean_{j>=1} ( R[j-1,j] - R_random[j] )   (zero-shot benefit; needs
                             R_random, the random-init per-task accuracy b_j)
      5. sample_efficiency : mean over tasks of #train-examples within a task to reach
                             `target_frac` of that task's own best within-task accuracy
                             (lower = more sample-efficient). Requires within_task_curves.
      6. learning_stability: spread of per-task FINAL accuracy across the sequence
                             (std_j R[K-1,j]) AND, if seed_final_accuracies given, the
                             across-seed std of final_accuracy (lower = more stable).

    Any metric whose inputs are absent is returned as None (honest), never faked.
    """
    R = np.asarray(R, dtype=float)
    K = R.shape[0]
    final_acc = float(np.mean(R[K - 1, :]))
    # forgetting / BWT over the first K-1 tasks (the last task has no forgetting opportunity).
    # max is taken over POST-exposure rows (i >= j) only, so pre-exposure entries R[i<j, j]
    # (stored for forward transfer with the not-yet-trained task's outputs available) never
    # contaminate a task's "best-ever" accuracy.
    if K > 1:
        forgetting = float(np.mean([np.max(R[j:, j]) - R[K - 1, j] for j in range(K - 1)]))
        bwt = float(np.mean([R[K - 1, j] - R[j, j] for j in range(K - 1)]))
    else:
        forgetting, bwt = 0.0, 0.0

    fwt = None
    if R_random is not None and K > 1:
        R_random = np.asarray(R_random, dtype=float)
        fwt = float(np.mean([R[j - 1, j] - R_random[j] for j in range(1, K)]))

    sample_eff = None
    if within_task_curves is not None:
        # within_task_curves[t] = list of {"examples": int, "acc": float} measured on task t's
        # OWN held-out-from-train eval, in training order. Examples to reach target_frac*best.
        per_task_ex = []
        for curve in within_task_curves:
            if not curve:
                continue
            accs = [p["acc"] for p in curve]
            best = max(accs) if accs else 0.0
            thr = target_frac * best
            hit = next((p["examples"] for p in curve if p["acc"] >= thr), curve[-1]["examples"])
            per_task_ex.append(float(hit))
        sample_eff = {
            "target_frac_of_task_best": float(target_frac),
            "per_task_examples_to_target": per_task_ex,
            "mean_examples_to_target": float(np.mean(per_task_ex)) if per_task_ex else None,
        }

    stability = {
        "per_task_final_acc": [float(R[K - 1, j]) for j in range(K)],
        "across_task_final_acc_std": float(np.std(R[K - 1, :], ddof=0)),
    }
    if seed_final_accuracies is not None and len(seed_final_accuracies) > 1:
        sfa = np.asarray(seed_final_accuracies, dtype=float)
        stability["across_seed_final_acc_std"] = float(sfa.std(ddof=1))
        stability["across_seed_final_acc_mean"] = float(sfa.mean())

    return {
        "K": int(K),
        "final_accuracy": final_acc,
        "forgetting": forgetting,
        "backward_transfer": bwt,
        "forward_transfer": fwt,
        "sample_efficiency": sample_eff,
        "learning_stability": stability,
        "_note": "class-incremental, leakage-safe (shared readout masked only to classes "
                 "seen-so-far, never per-sample task id). Multi-objective: report acc, "
                 "forgetting/BWT, FWT, sample-eff, stability SEPARATELY (no single score).",
    }


# ---------------------------------------------------------------- hardware accounting (DESIGN)
def hardware_accounting_spec():
    """Four SEPARATE channels; no energy claim without a measured value / labeled estimate."""
    return {
        "a_simulated_op_counts": {
            "what": "synaptic operations (SynOps) and neuron updates, counted from the "
                    "spike tensors: SynOps ~ sum of presynaptic spikes * fan-out per layer.",
            "available_here": True,
            "note": "A proxy for neuromorphic work; NOT energy. Fewer spikes -> fewer SynOps.",
        },
        "b_wall_clock": {
            "what": "measured training/inference wall-clock on this 4-core CPU.",
            "available_here": True,
            "note": "Implementation- and hardware-specific; not a neuromorphic energy number.",
        },
        "c_measured_electrical_energy": {
            "what": "measured joules (e.g. RAPL / external meter).",
            "available_here": False,
            "note": "NO GPU/neuromorphic hardware and no calibrated power meter here. "
                    "State as unavailable; make NO measured-energy claim.",
        },
        "d_estimated_theoretical_neuromorphic_energy": {
            "what": "SynOps * (J/SynOp) using a CLEARLY LABELED literature energy-per-op "
                    "constant for a named neuromorphic chip.",
            "available_here": "estimate_only",
            "note": "An ESTIMATE, explicitly labeled; depends on the assumed constant and "
                    "does not reflect this CPU. On CPU, fewer spikes != less CPU energy.",
        },
    }


def synops(spike_rate, n_pre, n_post, T, batch=1):
    """Crude SynOps estimate for one dense layer over a sequence.

    spike_rate = mean fraction of presynaptic units active per step.
    SynOps = (spikes emitted) * fan_out = spike_rate * n_pre * T * batch * n_post.
    """
    return float(spike_rate * n_pre * T * batch * n_post)
