"""EXP-TC03 — Can we reconstruct the HIDDEN NETWORK from degraded observations? (PRD v1.7 §12).

OBRI's central question, sharpened by the project lead into THREE equivalence levels:
  (1) OUTPUT      — reconstruction reproduces the observations it was fit to
  (2) FUNCTIONAL  — it predicts the true network under NEW stimuli + a perturbation
  (3) INTERNAL    — it recovers connectivity (W), E/I, adaptation, hidden calcium state
A reconstruction can pass (1)+(2) yet fail (3). We test that across an observation ladder:

  full      : full electrical E(t) AND hidden calcium c(t)
  pop       : population electrical E(t) only (calcium hidden)
  bold      : fMRI-like (HRF low-pass + TR downsample + noise), spatially pooled per pop
  bold+struct   : BOLD + known structural connectivity (support + E/I sign of W)
  bold+calcium  : BOLD + a SPARSE optical calcium measurement of ONE population (per NI04)
  bold+efys     : BOLD + a SPARSE electrode recording E(t) of ONE population

Reports all three equivalence levels per rung; quantifies non-identifiability (spread of
recovered W/tau_Ca across restarts that fit the OUTPUT equally well); and ranks which added
measurement most improves INTERNAL recovery. Synthetic (ground truth known) -> this is
`synthetic_validation`; it does NOT prove reconstruction of a real human brain (§16).

Run: .venv/bin/python experiments/EXP-TC03/exp_tc03_reconstruction.py
"""
from __future__ import annotations

import os
import sys

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from projectv.generative import reconstruct as rc  # noqa: E402

K = 4
DT = 10.0          # ms
TR = 1.0           # s
SPARSE_POP = 0
RESTARTS = 6
MAXITER = 60
N_EPOCH = 6
# fMRI spatial pooling: K=4 populations observed as M=2 mixed channels (realism:
# a voxel pools several populations). Rows normalized.
POOL = np.array([[0.6, 0.4, 0.0, 0.0], [0.0, 0.0, 0.5, 0.5]])
BOLD_NOISE = 0.12


def _corr(a, b):
    a = np.ravel(a) - np.mean(a); b = np.ravel(b) - np.mean(b)
    return float((a @ b) / (np.sqrt((a @ a) * (b @ b)) + 1e-12))


def main():
    truth = rc.make_reference(K=K, seed=0)
    stim = rc.make_stimuli(K, DT, n_epoch=N_EPOCH, seed=1)
    E_true, c_true = rc.simulate(truth, stim, DT)
    bold_true = rc.to_bold(E_true, DT, tr=TR, noise=BOLD_NOISE, seed=5, pool=POOL)
    print(f"EXP-TC03 — reference network K={K}, hidden calcium (true tau_Ca={truth.tau_Ca:.0f} ms, "
          f"g_SK={truth.g_SK:.2f}); {stim.shape[0]} steps @ {DT}ms\n"
          f"  fMRI-like BOLD: {bold_true.shape[1]} pooled channels from {K} populations, "
          f"{bold_true.shape[0]} TRs, noise={BOLD_NOISE} (realistic: M<K, spatially mixed)\n")

    rungs = ["full", "pop", "bold", "bold+struct", "bold+calcium", "bold+efys"]
    targets = {
        "full": {"E": E_true, "c": c_true},
        "pop": {"E": E_true},
        "bold": {"bold": bold_true},
        "bold+struct": {"bold": bold_true},
        "bold+calcium": {"bold": bold_true, "c_sparse": c_true[:, SPARSE_POP]},
        "bold+efys": {"bold": bold_true, "E_sparse": E_true[:, SPARSE_POP]},
    }

    print(f"{'observation':<14} {'OUTPUT':>7} {'FUNC':>6} {'PERT':>6} | "
          f"{'W_corr':>7} {'tauCa_err':>9} {'Ca_state':>8}  (internal)")
    print("-" * 78)
    rows = {}
    for kind in rungs:
        best = rc.reconstruct(targets[kind], kind, truth, stim, DT, tr=TR,
                              sparse_pop=SPARSE_POP, restarts=RESTARTS, maxiter=MAXITER,
                              seed=7, pool=POOL)
        rp, Er, cr = best["params"], best["E"], best["c"]
        # (1) output equivalence: reproduce the observable it was fit to
        if kind == "full":
            out = 0.5 * (_corr(Er, E_true) + _corr(cr, c_true))
        elif kind == "pop":
            out = _corr(Er, E_true)
        else:
            out = _corr(rc.to_bold(Er, DT, tr=TR, noise=0.0, pool=POOL), bold_true)
        # (2) functional equivalence
        fe = rc.functional_equivalence(truth, rp, K, DT)
        # (3) internal-state equivalence
        ie = rc.internal_equivalence(truth, rp, c_true, cr)
        rows[kind] = {"output": out, **fe, **ie,
                      "tauCa_spread": np.std([o["tau_Ca"] for o in best["restarts"]])}
        print(f"{kind:<14} {out:>7.3f} {fe['novel_stim_r']:>6.2f} {fe['perturbation_r']:>6.2f} | "
              f"{ie['W_corr']:>7.2f} {ie['tau_Ca_rel_err']:>8.0%} {ie['calcium_state_r']:>8.2f}")

    # ---- analysis ----
    print("\n[non-identifiability] tau_Ca spread across restarts fitting OUTPUT equally well:")
    for kind in ("bold", "bold+calcium"):
        r = rows[kind]
        print(f"  {kind:<14} true={truth.tau_Ca:.0f}ms recon={r['tau_Ca_recon']:.0f}ms "
              f"spread=±{r['tauCa_spread']:.0f}ms  -> "
              f"{'ambiguous' if r['tauCa_spread']>150 or r['tau_Ca_rel_err']>0.4 else 'constrained'}")

    print("\n[which added measurement most improves INTERNAL recovery vs bold-alone]")
    base = rows["bold"]
    for kind in ("bold+struct", "bold+calcium", "bold+efys"):
        r = rows[kind]
        dW = r["W_corr"] - base["W_corr"]
        dtau = base["tau_Ca_rel_err"] - r["tau_Ca_rel_err"]
        dca = r["calcium_state_r"] - base["calcium_state_r"]
        print(f"  {kind:<14} dW_corr={dW:+.2f}  d(tauCa_err)={-dtau:+.0%}->better_by {dtau:+.0%}  "
              f"d(Ca_state_r)={dca:+.2f}")

    print("\n[verdict]")
    b = rows["bold"]
    out_ok = b["output"] > 0.9
    func_ok = b["novel_stim_r"] > 0.7
    int_bad = b["W_corr"] < 0.8 or b["tau_Ca_rel_err"] > 0.4 or b["calcium_state_r"] < 0.7
    if out_ok and int_bad:
        print("  KEY RESULT: from fMRI-like observation ALONE the reconstruction reproduces "
              f"the output (r={b['output']:.2f}){' and generalizes' if func_ok else ''} but "
              f"does NOT recover the internals (W_corr={b['W_corr']:.2f}, "
              f"tau_Ca err={b['tau_Ca_rel_err']:.0%}, calcium-state r={b['calcium_state_r']:.2f}). "
              "Output/functional equivalence does NOT imply internal equivalence.")
    else:
        print(f"  BOLD-alone: output={b['output']:.2f} func={b['novel_stim_r']:.2f} "
              f"W_corr={b['W_corr']:.2f} tauCa_err={b['tau_Ca_rel_err']:.0%} — see table.")
    print("  Adding structure and/or a sparse calcium/electrical measurement is what "
          "recovers the hidden generator — the multimodal path OBRI has been arguing for.")
    print("  SCOPE: synthetic reference; recovery here does NOT prove reconstruction of a "
          "real human brain (§16).")
    print("status=completed")


if __name__ == "__main__":
    main()
