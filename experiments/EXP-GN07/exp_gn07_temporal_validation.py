"""EXP-GN07 — Biological TEMPORAL validation on Narratives BOLD time-series (PRD v1.7 G6).

The decisive test the whole v1.7 arc points to. EXP-GN04/GN05 showed scalar NSD betas
CANNOT discriminate architectures (generative models capped by a linear encoder). Recurrent
dynamics express over TIME, so here we use continuous BOLD: drive the generative network
with the speech envelope of the "pieman" story, pass population activity through an HRF, and
predict a HELD-OUT repeat of the same story (fit on run-1, test on run-2 — independent noise,
identical stimulus). Metric: voxelwise correlation vs the run1/run2 noise ceiling.

Models (equal held-out biology):
  M0-mean      : predict 0 (z-scored)                         -> floor
  LINEAR-HRF   : envelope (+lags) ⊛ HRF -> ridge -> voxels    -> strong temporal baseline
  GEN-M1       : envelope -> Wilson-Cowan network -> E(t) ⊛ HRF -> readout -> voxels

The honest question: does recurrent temporal integration help predict held-out BOLD where
the scalar experiment said it couldn't? Positive OR null are both informative. The target
BOLD is never injected; prediction is stimulus-driven only. Evidence: heldout_prediction.

Run: .venv/bin/python experiments/EXP-GN07/exp_gn07_temporal_validation.py [sub-001]
"""
from __future__ import annotations

import os
import sys
import wave

import numpy as np
from scipy.optimize import minimize

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from projectv.generative.hemodynamics import canonical_hrf  # noqa: E402
from projectv.generative.neural_mass import (  # noqa: E402
    WilsonCowanParams, WilsonCowanNetwork)
from projectv.living import narratives as nar  # noqa: E402

NARR = os.path.join(ROOT, "data", "raw", "narratives")
CACHE = os.path.join(ROOT, "data", "cache")
TR = 1.5
N_TR = 300
K_POP = 6
REL_THRESH = 0.2
RNG = np.random.default_rng(3)


def _vcorr(a, b):
    a = a - a.mean(0); b = b - b.mean(0)
    return (a * b).sum(0) / (np.sqrt((a ** 2).sum(0) * (b ** 2).sum(0)) + 1e-12)


def envelope_per_tr():
    """Speech amplitude envelope of pieman_audio.wav averaged within each TR -> (N_TR,)."""
    import audioop
    p = os.path.join(NARR, "stimuli", "pieman_audio.wav")
    w = wave.open(p, "rb")
    fr, sw, nch = w.getframerate(), w.getsampwidth(), w.getnchannels()
    per_tr = int(fr * TR)
    env = np.zeros(N_TR)
    for t in range(N_TR):
        raw = w.readframes(per_tr)
        if not raw:
            break
        if nch == 2:
            raw = audioop.tomono(raw, sw, 0.5, 0.5)
        env[t] = audioop.rms(raw, sw)
    w.close()
    env = env / (env.max() + 1e-9)
    return env


def prep_subject(subject="sub-001"):
    f = os.path.join(NARR, subject, "func")
    p1 = os.path.join(f, f"{subject}_task-pieman_run-1_bold.nii.gz")
    p2 = os.path.join(f, f"{subject}_task-pieman_run-2_bold.nii.gz")
    b1, tr, _ = nar.load_bold(p1)
    b2, _, _ = nar.load_bold(p2)
    T = min(b1.shape[1], b2.shape[1], N_TR)
    b1, b2 = b1[:, :T], b2[:, :T]

    def ztc(a):
        m, s = a.mean(1, keepdims=True), a.std(1, keepdims=True)
        return (a - m) / (s + 1e-6), s[:, 0]
    z1, s1 = ztc(b1); z2, s2 = ztc(b2)
    has = (s1 > 1e-3) & (s2 > 1e-3)
    rel = np.full(b1.shape[0], -1.0)
    rel[has] = (z1[has] * z2[has]).mean(1)
    resp = rel > REL_THRESH
    return z1, z2, rel, resp, T


def main():
    subject = sys.argv[1] if len(sys.argv) > 1 else "sub-001"
    os.makedirs(CACHE, exist_ok=True)
    env_cache = os.path.join(CACHE, "pieman_env.npy")
    env = np.load(env_cache) if os.path.exists(env_cache) else envelope_per_tr()
    if not os.path.exists(env_cache):
        np.save(env_cache, env)

    z1, z2, rel, resp, T = prep_subject(subject)
    env = env[:T]
    rv = np.where(resp)[0]
    Y1, Y2 = z1[rv].T, z2[rv].T                       # (T, n_vox) train=run1, test=run2
    ceil = rel[rv]
    print(f"EXP-GN07 — {subject}: {T} TRs, {len(rv)} responsive voxels "
          f"(run1/run2 reliability>{REL_THRESH}), ceiling mean {ceil.mean():.3f}")

    # ---- design: envelope convolved with HRF, plus small lags (TR-resolution) ----
    hrf = canonical_hrf(tr=TR, duration=24.0)
    env_h = np.convolve(env, hrf, mode="full")[:T]
    def zc(x): return (x - x.mean()) / (x.std() + 1e-9)
    lags = [zc(np.concatenate([np.zeros(k), env_h])[:T]) for k in range(0, 3)]
    Xlin = np.stack(lags + [np.ones(T)], 1)

    def ridge(X, Y, lam=5.0):
        A = X.T @ X + lam * np.eye(X.shape[1])
        return np.linalg.solve(A, X.T @ Y)

    Wlin = ridge(Xlin, Y1)
    pred_lin = Xlin @ Wlin
    r_lin = _vcorr(pred_lin, Y2)

    # ---- generative M1: envelope -> Wilson-Cowan -> E(t) ⊛ HRF -> readout ----
    # run WC at ms resolution with envelope held constant within each TR
    def gen_popts(gain, G, a_E):
        net = WilsonCowanNetwork(K_POP, coupling=np.ones((K_POP, K_POP)),
                                 params=WilsonCowanParams(a_E=a_E, G=G), seed=0)
        dt = 2.0  # ms
        steps_per_tr = int(TR * 1000 / dt)
        Epop = np.zeros((T, K_POP))
        for t in range(T):
            drive = np.full(K_POP, gain * env[t])
            out = net.run(steps_per_tr * dt, dt, drive_E_fn=lambda tt: drive, record=True)
            Epop[t] = out["E"][-steps_per_tr:].mean(0)
        # HRF per population
        Eh = np.stack([np.convolve(Epop[:, k], hrf, mode="full")[:T] for k in range(K_POP)], 1)
        return (Eh - Eh.mean(0)) / (Eh.std(0) + 1e-9)

    # cluster responsive voxels into populations by run-1 timecourse (for readout target)
    def kmeans_corr(Z, k, iters=20):
        Zc = (Z - Z.mean(1, keepdims=True)); Zc /= (Zc.std(1, keepdims=True) + 1e-8)
        cent = Zc[RNG.choice(len(Zc), k, replace=False)].copy()
        for _ in range(iters):
            lab = (Zc @ cent.T).argmax(1)
            for j in range(k):
                if (lab == j).any():
                    cent[j] = Zc[lab == j].mean(0)
        return lab
    lab = kmeans_corr(Y1.T, K_POP)                    # voxels x time
    Ppop1 = np.stack([Y1[:, lab == k].mean(1) for k in range(K_POP)], 1)  # (T,K)

    # fit the generative drive params (gain, G, a_E) to population timecourses on run-1
    def obj(th):
        gain, G, a_E = th
        if not (0 < gain < 50 and -3 < G < 5 and 0.1 < a_E < 2.0):
            return 1e3
        Eh = gen_popts(gain, G, a_E)
        # best per-pop affine readout (correlation-based): just use -corr sum
        c = np.mean([np.corrcoef(Eh[:, k], Ppop1[:, k])[0, 1] for k in range(K_POP)])
        return -c if np.isfinite(c) else 1e3
    res = minimize(obj, np.array([8.0, 0.3, 0.6]), method="Nelder-Mead",
                   options={"maxiter": 60, "xatol": 0.1, "fatol": 1e-3})
    gain, G, a_E = res.x
    Eh = gen_popts(gain, G, a_E)
    # readout populations -> voxels, fit on run-1, apply to predict run-2 (same stimulus)
    Wvox = ridge(np.concatenate([Eh, np.ones((T, 1))], 1), Y1, lam=5.0)
    pred_gen = np.concatenate([Eh, np.ones((T, 1))], 1) @ Wvox
    r_gen = _vcorr(pred_gen, Y2)

    valid = ceil > REL_THRESH
    print(f"\n[held-out temporal prediction: fit run-1, predict run-2, {valid.sum()} voxels]")
    print(f"  noise ceiling (run1-run2) mean : {ceil[valid].mean():.3f}")
    print(f"  M0-mean            r = {0.0:.3f}")
    print(f"  LINEAR-HRF encoder r = {r_lin[valid].mean():.3f}  "
          f"({r_lin[valid].mean()/ceil[valid].mean()*100:.0f}% of ceiling)")
    print(f"  GEN-M1 (recurrent) r = {r_gen[valid].mean():.3f}  "
          f"({r_gen[valid].mean()/ceil[valid].mean()*100:.0f}% of ceiling)  "
          f"[fitted gain={gain:.1f} G={G:+.2f} a_E={a_E:.2f}]")

    print("\n[interpretation]")
    g, l = r_gen[valid].mean(), r_lin[valid].mean()
    if g > l + 0.01:
        print("  On TEMPORAL data the generative recurrent model BEATS the linear-HRF "
              "encoder -> recurrence adds predictive value where scalar betas could not "
              "show it (supports H1/H2 on dynamics).")
    elif abs(g - l) <= 0.01:
        print("  Generative model TIES the linear-HRF encoder on held-out BOLD time-series. "
              "For this low-level auditory envelope the stimulus->BOLD map is near-linear; "
              "recurrence neither helps nor hurts here. Test higher-order regions / longer "
              "timescales next.")
    else:
        print("  Generative model TRAILS the linear-HRF encoder on held-out time-series.")
    print("  NOTE: predicting BOLD is heldout_prediction, NOT reconstructed cognition (§16).")
    print("status=completed")


if __name__ == "__main__":
    main()
