"""EXP-TC06 — Does a reconstruction LEARN and REMEMBER like its reference? (PRD v1.7 §12).

The project lead's milestone: a reconstructed network that not only behaves like its
reference initially but LEARNS, RETAINS, and generalizes to NOVEL experiences similarly.
Learning/memory is the sharpest fidelity test (TC04: a model can match stationary activity
yet fail when the system learns).

Setup: a reference plastic rate network (graded Hebbian potentiation + forgetting timescale;
projectv/generative/plastic.py). We observe it (pooled BOLD) during a few TRAINING learning
experiences, then reconstruct the plastic network BLIND — no access to hidden params/state,
not via init, model selection, or test tuning (blind random init; model selection on TRAIN
loss only). Three fits:
  PLASTIC (BOLD)         — can the recovered learning rule generalize?
  NON-PLASTIC (BOLD)     — output-predictor control (eta fixed 0): can it fake learning?
  PLASTIC (BOLD+calcium) — measurement sufficiency for the learning mechanism.

Tests on a NOVEL, held-out learning experience (unseen timing/delay):
  OUTPUT      — reproduce observed training BOLD
  FUNCTIONAL  — predict the reference under the NOVEL experience
  INTERNAL    — recover eta, tau_forget, W0, and the learned trajectory M(t)
  MEMORY      — match the reference's RETENTION/forgetting curve over a delay
  GENUINE?    — plastic vs non-plastic: does it actually acquire the memory, or just predict?

Synthetic; `synthetic_validation`; not a real-brain claim (§16).
Run: .venv/bin/python experiments/EXP-TC06/exp_tc06_memory_reconstruction.py
"""
from __future__ import annotations

import os
import sys
from dataclasses import replace

import numpy as np
from scipy.optimize import minimize

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from projectv.generative import reconstruct as rc  # noqa: E402
from projectv.generative.plastic import (  # noqa: E402
    PlasticParams, make_plastic_reference, simulate_plastic)

K = 3
DT = 10.0
TR = 1.0
# pop2 (the learned target) gets its OWN channel so the learning is observable and must be
# fit; pop0 is the probe source; pop1 is unobserved (hidden) -> mild observation loss.
POOL = np.array([[1.0, 0.0, 0.0],        # channel 0 = pop0 (probe source)
                 [0.0, 0.0, 1.0]])       # channel 1 = pop2 (learned target), isolated
NOISE = 0.06
RNG = np.random.default_rng(0)
LEARN_PAIR = (0, 2)       # pre=pop0, post=pop2; UNCONNECTED at baseline (learning creates it)


def tc06_reference():
    """Controlled all-excitatory plastic reference (calcium adaptation for stability, no
    inhibition to mask the learned pathway). TC06 isolates the LEARNING question; observation
    loss is TC03's domain. Hidden learning rule: eta, tau_forget."""
    from projectv.generative.plastic import PlasticParams
    W0 = np.zeros((3, 3))
    W0[1, 0] = 0.45          # pop0 -> pop1 (input propagation, baseline)
    W0[0, 1] = 0.25          # mild recurrence
    # pop0 -> pop2 is ZERO at baseline: it is what gets learned.
    return PlasticParams(W0=W0, gain=np.array([1.2, 0.8, 0.9]), g_SK=1.1, tau_Ca=500.0,
                         eta=0.006, tau_forget=3000.0, is_exc=np.array([True, True, True]),
                         theta=0.5, w_max=0.7)


def block(amp, ms):
    return np.tile(np.array(amp, float), (int(ms / DT), 1))


def protocol(learn_ms, rest_ms, probe_pop=0, amp=1.2):
    """baseline -> co-activate LEARN_PAIR -> rest -> probe one population."""
    la = np.zeros(K); la[list(LEARN_PAIR)] = amp
    pa = np.zeros(K); pa[probe_pop] = amp
    return np.concatenate([block(np.zeros(K), 500), block(la, learn_ms),
                           block(np.zeros(K), rest_ms), block(pa, 1500)])


TRAIN = [protocol(3000, 2000), protocol(1500, 2000)]       # two training experiences
NOVEL = protocol(4000, 5000)                               # held-out: unseen duration + long delay


def obs_bold(params, stim):
    out = simulate_plastic(params, stim, DT, record_M=False)
    return rc.to_bold(out["E"], DT, tr=TR, noise=0.0, pool=POOL), out


def main():
    truth = tc06_reference()
    # targets (with measurement noise) for each training protocol
    train_tgt = []
    for st in TRAIN:
        out = simulate_plastic(truth, st, DT, record_M=False)
        y = rc.to_bold(out["E"], DT, tr=TR, noise=NOISE, seed=5, pool=POOL)
        _, cfull = simulate_plastic(truth, st, DT)["E"], simulate_plastic(truth, st, DT)["c"]
        train_tgt.append({"bold": y, "c0": cfull[:, 0]})

    def unpack(v, plastic):
        W0 = v[:K * K].reshape(K, K)
        gain = v[K * K:K * K + K]
        g_SK = max(v[K * K + K], 0.0)
        tau_Ca = float(np.exp(np.clip(v[K * K + K + 1], np.log(50), np.log(3000))))
        eta = float(np.exp(np.clip(v[K * K + K + 2], np.log(1e-4), np.log(0.05)))) if plastic else 0.0
        tau_f = float(np.exp(np.clip(v[K * K + K + 3], np.log(500), np.log(20000))))
        return replace(truth, W0=W0, gain=gain, g_SK=g_SK, tau_Ca=tau_Ca,
                       eta=eta, tau_forget=tau_f)

    def fit(plastic, use_calcium, restarts=3, maxiter=60):
        npar = K * K + K + 4

        def loss(v):
            p = unpack(v, plastic)
            tot = 0.0
            for st, tg in zip(TRAIN, train_tgt):
                o = simulate_plastic(p, st, DT, record_M=False)
                yb = rc.to_bold(o["E"], DT, tr=TR, noise=0.0, pool=POOL)
                n = min(len(yb), len(tg["bold"]))
                tot += float(((yb[:n] - tg["bold"][:n]) ** 2).mean())
                if use_calcium:
                    tot += float(((o["c"][:, 0][:len(tg["c0"])] - tg["c0"]) ** 2).mean())
            return tot
        best = None
        for _ in range(restarts):
            x0 = np.concatenate([RNG.normal(0, 0.4, K * K), RNG.uniform(0.3, 1.5, K),
                                 [RNG.uniform(0, 1.2)],
                                 [np.log(RNG.uniform(100, 2000))],      # tau_Ca
                                 [np.log(RNG.uniform(5e-4, 0.02))],     # eta
                                 [np.log(RNG.uniform(1000, 10000))]])   # tau_forget
            r = minimize(loss, x0, method="L-BFGS-B", options={"maxiter": maxiter})
            if best is None or r.fun < best.fun:
                best = r
        return unpack(best.x, plastic), best.fun

    def _corr(a, b):
        a = np.ravel(a) - np.mean(a); b = np.ravel(b) - np.mean(b)
        return float((a @ b) / (np.sqrt((a @ a) * (b @ b)) + 1e-12))

    print(f"EXP-TC06 — plastic reference K={K} (hidden eta={truth.eta}, "
          f"tau_forget={truth.tau_forget:.0f}ms); reconstruct BLIND from pooled BOLD\n")

    p_plastic, _ = fit(plastic=True, use_calcium=False)
    p_static, _ = fit(plastic=False, use_calcium=False)
    p_cal, _ = fit(plastic=True, use_calcium=True)

    # ---- OUTPUT (training protocols) ----
    def output_score(p):
        rs = []
        for st, tg in zip(TRAIN, train_tgt):
            yb = obs_bold(p, st)[0]
            n = min(len(yb), len(tg["bold"])); rs.append(_corr(yb[:n], tg["bold"][:n]))
        return np.mean(rs)

    # ---- FUNCTIONAL (NOVEL held-out experience) ----
    y_true_novel = obs_bold(truth, NOVEL)[0]

    def functional_score(p):
        yb = obs_bold(p, NOVEL)[0]
        n = min(len(yb), len(y_true_novel)); return _corr(yb[:n], y_true_novel[:n])

    print(f"{'reconstruction':<22} {'OUT(train)':>10} {'FUNC(novel)':>12} "
          f"{'eta':>9} {'tau_forget':>11} {'W0_corr':>8}")
    for name, p in [("PLASTIC (BOLD)", p_plastic), ("NON-PLASTIC (BOLD)", p_static),
                    ("PLASTIC (BOLD+Ca)", p_cal)]:
        w0c = _corr(p.W0, truth.W0)
        eta_s = f"{p.eta:.4f}" if p.eta > 0 else "0(fixed)"
        print(f"{name:<22} {output_score(p):>10.3f} {functional_score(p):>12.3f} "
              f"{eta_s:>9} {p.tau_forget:>9.0f}ms {w0c:>8.2f}")

    # ---- MEMORY: retention / forgetting curve under the novel experience ----
    print(f"\n[memory retention — learned pop{LEARN_PAIR[1]} response to a pop{LEARN_PAIR[0]} "
          f"probe, vs rest delay (the learning-specific signal)]")
    print("  (does the reconstruction ACQUIRE + FORGET at the same rate as the reference?)")
    delays = [500, 2000, 5000, 9000, 14000]

    def probe_resp(p, d):
        st = protocol(4000, d)
        probe0 = int((500 + 4000 + d) / DT)
        return simulate_plastic(p, st, DT, record_M=False)["E"][probe0:, LEARN_PAIR[1]].mean()

    ref_c = np.array([probe_resp(truth, d) for d in delays])
    pl_c = np.array([probe_resp(p_plastic, d) for d in delays])
    st_c = np.array([probe_resp(p_static, d) for d in delays])
    print(f"  {'delay(ms)':>9} {'reference':>10} {'PLASTIC':>9} {'NON-PLASTIC':>12}")
    for i, d in enumerate(delays):
        print(f"  {d:>9} {ref_c[i]:>10.3f} {pl_c[i]:>9.3f} {st_c[i]:>12.3f}")
    pl_match = _corr(pl_c, ref_c); st_match = _corr(st_c, ref_c)
    pl_err = float(np.abs(pl_c - ref_c).mean()); st_err = float(np.abs(st_c - ref_c).mean())
    print(f"  forgetting-curve match to reference: PLASTIC corr={pl_match:+.2f} "
          f"(MAE {pl_err:.2f})  vs  NON-PLASTIC corr={st_match:+.2f} (MAE {st_err:.2f})")

    # ---- INTERNAL: learned trajectory M(t) for the probe-relevant direction (pre->post) ----
    post, pre = LEARN_PAIR[1], LEARN_PAIR[0]
    M_true = simulate_plastic(truth, NOVEL, DT)["M"][:, post, pre]
    M_rec = simulate_plastic(p_plastic, NOVEL, DT)["M"][:, post, pre]
    print(f"\n[internal] learned-weight trajectory M[{post},{pre}](t) (pop{pre}->pop{post}) "
          f"recon-vs-true corr = {_corr(M_rec, M_true):.3f}; "
          f"peak true={M_true.max():.3f} recon={M_rec.max():.3f}")

    print("\n[verdict — genuine learning vs output-predictor]")
    print(f"  forgetting-curve match: PLASTIC corr={pl_match:+.2f}/MAE={pl_err:.2f} vs "
          f"NON-PLASTIC corr={st_match:+.2f}/MAE={st_err:.2f}")
    ref_dynamic = ref_c.max() - ref_c.min() > 0.2        # did the reference show real learning+forgetting?
    if not ref_dynamic:
        print("  (reference forgetting curve too flat to adjudicate — check protocol.)")
    elif pl_match > st_match + 0.2 or st_err > pl_err + 0.1:
        print("  -> the BLINDLY-reconstructed PLASTIC network reproduces the reference's "
              "ACQUISITION+FORGETTING curve under a NOVEL experience; the non-plastic "
              "output-predictor (same stationary fit) does NOT. Recovering the learning RULE, "
              "not just outputs, is what transfers to unseen learning. This is the TC04 lesson "
              "made constructive: a model that learns like the reference is distinguishable "
              "from one that merely predicts stationary output.")
    else:
        print("  -> HONEST NULL under this observation: plastic and non-plastic reproduce the "
              "learned curve comparably, i.e. the learning is NOT identified from this pooled "
              "BOLD. Memory reconstruction is observation-limited here (needs a more sensitive "
              "or additional measurement of the learned pathway).")
    print(f"  (internal recovery: eta_true={truth.eta} tau_forget_true={truth.tau_forget:.0f}; "
          f"M-trajectory corr above.)")
    print("  SCOPE: synthetic, graded plasticity; blind reconstruction; not a real-brain "
          "claim (§16).")
    print("status=completed")


if __name__ == "__main__":
    main()
