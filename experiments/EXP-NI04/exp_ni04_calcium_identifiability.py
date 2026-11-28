#!/usr/bin/env python3
"""EXP-NI04 -- is an INTRACELLULAR CALCIUM state (and its time constant tau_Ca)
identifiable from the observable current-clamp spike train?

Extends the EXP-NI identifiability program (NI01/NI02: two accommodation
mechanisms indistinguishable under current clamp; NI03: voltage clamp resolves a
slow-Na gate current clamp cannot) to a PERSISTENT INTRACELLULAR HIDDEN STATE: a
minimal calcium variable Ca (per-spike increment, decay tau_Ca) driving the SK /
medium-AHP current I_SK = g_SK*(Ca/(Ca+K_d))*(V-EK) -- the canonical spike-
frequency-adaptation mechanism. Built on the EXP-NI03 conductance model
(``ca_sk_neuron.py``; g_SK=0 reduces to EXP-NI03 exactly).

Three questions, answered quantitatively and honestly:

  [1] FORWARD   -- does Ca/SK produce spike-frequency adaptation (lengthening
                   ISIs) on a sustained step?  Adaptation index vs g_SK, tau_Ca.
  [2] IDENTIFIABILITY (core) -- from the observable spike train:
        (A) is tau_Ca identifiable, net of the g_SK nuisance? (refit g_SK at
            each candidate tau_Ca; residual forward-divergence d').
        (B) can CC spiking DISTINGUISH SK-mediated (Ca) adaptation from
            slow-Na-inactivation accommodation (the EXP-NI03 `s` gate)?
            (best slow-Na cross-fit residual d').
      d' = RMS((obs_A - obs_B)/sigma_bio) over spike counts + ISIs, sigma_bio at
      the measured biological count noise CV=0.014 (EXP-NF03), as in EXP-NI01/02.
  [3] MEASUREMENT -- which measurement identifies the Ca state if CC cannot:
        an AHP voltage-clamp tail protocol (invasive) or Ca imaging
        (non-destructive). Reports the AHP-VC tail d' and recovered tau.

PROVENANCE: simulator_agreement / reference_simulation -- NOT measured_biological.
No biological recording of this cell's Ca dynamics exists; this quantifies what a
measurement WOULD distinguish in a conductance model. Adaptation is a short-lived
dynamical state, NOT memory. Run with .venv/bin/python.
"""

from __future__ import annotations

import json
import os
import sys
import warnings

import numpy as np

warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
for pth in (HERE, os.path.join(ROOT, "experiments", "EXP-NI03"), ROOT):
    if pth not in sys.path:
        sys.path.insert(0, pth)

import ca_sk_neuron as ck            # noqa: E402
import conductance_neuron as cn      # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard   # noqa: E402

BIO_COUNT_CV = 0.014                 # measured long-square count noise (EXP-NF03)
VC_NOISE_pA = 5.0                    # whole-cell VC current noise (headline)
DT = 0.01
STEP_AMP = 700.0                     # headline sustained step (pA)
STEP_DUR = 1500.0                    # ms (long enough to express tau_Ca)

# reference Ca/SK cell: strong-but-repetitive SFA
REF = dict(g_SK_nS=30.0, tau_Ca_ms=500.0, delta_Ca_uM=0.05, K_d_uM=0.5)


def step_wave(amp, dur=STEP_DUR, onset=100.0, tail=50.0, dt=DT):
    n = int((dur + onset + tail) / dt)
    i = np.zeros(n)
    i[int(onset / dt):int((onset + dur) / dt)] = amp
    return i


def spikes_ca(p, amp=STEP_AMP, slow=False, vr=None):
    vr = cn.resting_potential(cn.HHParams()) if vr is None else vr
    _, sp, _, _, _ = ck.simulate_current_clamp_ca(step_wave(amp), DT, p, slow=slow, v_init_mV=vr)
    return sp


NBINS = 6                               # 250 ms bins over the 1.5 s step


def binned_counts(sp, dt=DT, onset=100.0, dur=STEP_DUR, nbins=NBINS):
    """Spike counts in equal time bins across the sustained step -- a FIXED-length
    observable (robust to differing total counts) that encodes BOTH the firing
    rate and the adaptation TIME-COURSE (early bins high, late bins low when the
    cell adapts). This is the quantity a refit must reproduce."""
    t = sp.astype(float) * dt
    edges = onset + np.linspace(0.0, dur, nbins + 1)
    c, _ = np.histogram(t, bins=edges)
    return c.astype(float)


def dprime_obs(spA, spB, dt=DT, cv=BIO_COUNT_CV):
    """Forward-divergence d' between two spike trains over the FIXED-dimension
    binned-count observable (per-bin spike counts + total count), each component
    vs its biological noise sigma = cv*value (>= a 0.5-spike floor). d'>>1: CC can
    tell them apart; d'~O(1): at the noise floor, not distinguishable. Because the
    observable is fixed-dimension, a candidate that truly matches the reference
    drives the residual toward 0 -- so a residual that STAYS large is a genuine
    identifiability signal, not an artefact of differing train lengths."""
    cA, cB = binned_counts(spA, dt), binned_counts(spB, dt)
    nA, nB = cA.sum(), cB.sum()
    comps = list((cA - cB) / np.maximum(cv * 0.5 * (cA + cB), 0.5))
    comps.append((nA - nB) / max(cv * 0.5 * (nA + nB), 0.5))
    return float(np.sqrt(np.mean(np.square(comps))))


def main() -> int:
    base = cn.HHParams()
    vr = cn.resting_potential(base)
    pref = ck.CaSKParams(**REF)
    pno = ck.CaSKParams(g_SK_nS=0.0)        # no-Ca analog (== EXP-NI03, slow off)

    print("=" * 76)
    print("EXP-NI04  intracellular Ca/SK identifiability   [simulator_agreement]")
    print("=" * 76)
    print(f"model: EXP-NI03 conductance neuron + Ca (per-spike +{REF['delta_Ca_uM']} uM,"
          f" decay tau_Ca) + I_SK=g_SK*(Ca/(Ca+K_d))*(V-EK)")
    print(f"       ref cell g_SK={REF['g_SK_nS']} nS, tau_Ca={REF['tau_Ca_ms']} ms, "
          f"K_d={REF['K_d_uM']} uM;  rest={vr:.1f} mV;  no-Ca analog g_SK=0")

    # ---- [1] FORWARD: adaptation index vs g_SK, tau_Ca ---------------------
    print("\n[1] FORWARD  spike-frequency adaptation on a sustained "
          f"{STEP_AMP:.0f} pA / {STEP_DUR/1000:.1f} s step")
    print("    (adaptation index AI=(ISIn-ISI1)/(ISIn+ISI1); >0 = ISIs lengthen)")
    print("    g_SK  tau_Ca   N   ISI1   ISIn    AI")
    fwd = {}
    for g in (0.0, 10.0, 20.0, 40.0, 80.0):
        for tau in (500.0,):
            p = ck.CaSKParams(g_SK_nS=g, tau_Ca_ms=tau,
                              delta_Ca_uM=REF["delta_Ca_uM"], K_d_uM=REF["K_d_uM"])
            sp = spikes_ca(p, vr=vr)
            isi = ck.isis_ms(sp, DT)
            ai = ck.adaptation_index(sp, DT)
            fwd[f"g{g:.0f}_tau{tau:.0f}"] = {"N": len(sp), "AI": round(ai, 3)}
            print(f"    {g:4.0f}  {tau:5.0f}  {len(sp):3d}  "
                  f"{(isi[0] if len(isi) else 0):5.1f}  {(isi[-1] if len(isi) else 0):5.1f}  "
                  f"{ai:+.3f}")
    print("    --- tau_Ca sweep at g_SK=40 ---")
    for tau in (100.0, 250.0, 500.0, 1000.0, 2000.0):
        p = ck.CaSKParams(g_SK_nS=40.0, tau_Ca_ms=tau,
                          delta_Ca_uM=REF["delta_Ca_uM"], K_d_uM=REF["K_d_uM"])
        sp = spikes_ca(p, vr=vr)
        isi = ck.isis_ms(sp, DT)
        ai = ck.adaptation_index(sp, DT)
        fwd[f"g40_tau{tau:.0f}"] = {"N": len(sp), "AI": round(ai, 3)}
        print(f"    {40:4.0f}  {tau:5.0f}  {len(sp):3d}  "
              f"{(isi[0] if len(isi) else 0):5.1f}  {(isi[-1] if len(isi) else 0):5.1f}  "
              f"{ai:+.3f}")

    # reference observable (the "data") and the no-Ca contrast
    sp_ref = spikes_ca(pref, vr=vr)
    sp_noca = spikes_ca(pno, vr=vr)
    d_fwd = dprime_obs(sp_ref, sp_noca)
    print(f"\n    forward divergence SK(ref g_SK={REF['g_SK_nS']:.0f},tau500) vs "
          f"no-Ca(g0): d'={d_fwd:.1f}  (N {len(sp_ref)} vs {len(sp_noca)}) -> "
          f"Ca/SK adaptation is plainly present in CC")

    # ---- [2A] is tau_Ca identifiable, net of the g_SK nuisance? ------------
    print("\n[2A] tau_Ca IDENTIFIABILITY from CC  (refit g_SK at each candidate "
          "tau_Ca; residual d')")
    print("     tau_Ca   best_g_SK   residual_d'(vs ref ISIs/count)")
    g_grid = (12.0, 16.0, 20.0, 24.0, 27.0, 30.0, 33.0, 37.0, 42.0, 50.0, 60.0, 75.0)
    idA = {}
    for tau in (100.0, 250.0, 500.0, 1000.0, 2000.0):
        best_d, best_g = None, None
        for g in g_grid:
            p = ck.CaSKParams(g_SK_nS=g, tau_Ca_ms=tau,
                              delta_Ca_uM=REF["delta_Ca_uM"], K_d_uM=REF["K_d_uM"])
            d = dprime_obs(spikes_ca(p, vr=vr), sp_ref)
            if best_d is None or d < best_d:
                best_d, best_g = d, g
        idA[f"tau{tau:.0f}"] = {"best_g_SK": best_g, "residual_dprime": round(best_d, 2)}
        flag = "  <- ref" if tau == 500.0 else ""
        print(f"     {tau:6.0f}   {best_g:7.0f}     {best_d:8.2f}{flag}")
    # identifiability = how much residual d' rises as tau_Ca departs from truth,
    # AFTER the best g_SK has absorbed the magnitude. Min over wrong-tau residuals.
    wrong = [v["residual_dprime"] for k, v in idA.items() if k != "tau500"]
    min_wrong = min(wrong)
    print(f"     -> smallest residual among WRONG tau_Ca = {min_wrong:.2f} "
          f"(ref tau_Ca residual = {idA['tau500']['residual_dprime']:.2f})")
    tau_identifiable = min_wrong > 3.0

    # ---- [2B] SK (Ca) vs slow-Na accommodation: distinguishable in CC? -----
    # Give the competing slow-Na accommodation model (the EXP-NI03 `s` gate, no
    # Ca) the best possible chance to MIMIC the SK adaptation: search tau_s and
    # the inactivation half-voltage over a wide range (k_s fixed at 4 mV, the
    # value at the verified interior optimum). The residual at the best fit is the
    # honest separability.
    print("\n[2B] SK-Ca vs slow-Na accommodation (EXP-NI03 `s` gate): CC cross-fit")
    print("     best slow-Na model fit to the SK reference spike train (k_s=4 mV)")
    print("     v_half_s   best_tau_s   d'(slowNa vs SK ref)")
    V_GRID = (-64.0, -60.0, -56.0, -52.0)
    TS_GRID = (200.0, 400.0, 800.0, 1500.0)
    idB = {}
    best = None
    for vhs in V_GRID:
        for tau_s in TS_GRID:
            # pure slow-Na accommodation: g_SK=0, slow gate on
            p = ck.CaSKParams(g_SK_nS=0.0, tau_s_ms=tau_s, v_half_s_mV=vhs, k_s_mV=4.0)
            d = dprime_obs(spikes_ca(p, slow=True, vr=vr), sp_ref)
            idB[f"vh{vhs:.0f}_taus{tau_s:.0f}"] = round(d, 2)
            if best is None or d < best[0]:
                best = (d, tau_s, vhs)
    for vhs in V_GRID:
        row = {ts: idB[f"vh{vhs:.0f}_taus{ts:.0f}"] for ts in TS_GRID}
        bts = min(row, key=row.get)
        print(f"     {vhs:7.0f}   {bts:8.0f}     {row[bts]:6.2f}")
    print(f"     -> BEST slow-Na cross-fit d' = {best[0]:.2f} "
          f"(tau_s={best[1]:.0f}, v_half_s={best[2]:.0f}); forward Ca-vs-noCa d'={d_fwd:.1f} "
          f"for scale")
    # distinguishable only if the best competing-mechanism fit stays clearly above
    # the noise floor (>3). Report the margin honestly -- this is WEAK if best~3-5.
    sk_vs_slowna_distinguishable = best[0] > 3.0
    sk_vs_slowna_margin = ("weak" if best[0] < 6.0 else "clear") if sk_vs_slowna_distinguishable else "none"

    # ---- [3] which measurement identifies the Ca state --------------------
    print("\n[3] MEASUREMENT that identifies the Ca state (AHP-VC tail vs Ca imaging)")
    ahp = ck.ahp_vc_tail(pref, cond_i_pA=600.0, cond_ms=500.0, hold_ms=2500.0,
                         v_hold_mV=-60.0, dt_ms=DT)
    ahp_dprime = abs(ahp["amp_pA"]) / VC_NOISE_pA
    print(f"     AHP voltage-clamp tail: amp={ahp['amp_pA']:.1f} pA, "
          f"tau_fit={ahp['tau_fit_ms']:.0f} ms (true tau_Ca={ahp['tau_Ca_true_ms']:.0f}), "
          f"d'={ahp_dprime:.0f} at {VC_NOISE_pA:.0f} pA noise  [INVASIVE]")
    print(f"     Ca imaging: directly observes Ca(t) decay = tau_Ca "
          f"({REF['tau_Ca_ms']:.0f} ms) at the source  [NON-DESTRUCTIVE / optical]")

    # ---- verdicts ----------------------------------------------------------
    print("\n" + "-" * 76)
    print("VERDICTS")
    print(f"  (1) FORWARD: Ca/SK produces spike-frequency adaptation (AI up to "
          f"~{max(v['AI'] for v in fwd.values()):+.2f}); ISIs lengthen with g_SK "
          f"and tau_Ca. Forward d' vs no-Ca = {d_fwd:.0f} (clearly present in CC).")
    expl_2A = ("a long step's ISI-adaptation TIMESCALE pins tau_Ca even after "
               "refitting g_SK (residual stays above the noise floor)"
               if tau_identifiable else
               "a WRONG tau_Ca is reproduced within the biological noise floor "
               "by simply refitting g_SK -- the Ca time constant trades off with "
               "the SK conductance and is NOT recoverable from CC spiking alone")
    print(f"  (2A) tau_Ca from CC: {'IDENTIFIABLE' if tau_identifiable else 'NOT identifiable'} "
          f"-- smallest wrong-tau residual d'={min_wrong:.1f} (noise-floor "
          f"threshold 3); {expl_2A}.")
    verdict_2B = ("NOT distinguishable" if not sk_vs_slowna_distinguishable
                  else f"{sk_vs_slowna_margin.upper()}LY distinguishable")
    expl_2B = ("a membrane slow-Na gate CAN mimic the SK ISI pattern within the "
               "noise floor => CC cannot attribute adaptation to the INTRACELLULAR "
               "Ca mechanism specifically" if not sk_vs_slowna_distinguishable else
               f"the best slow-Na fit cannot match the SK ISI-adaptation SHAPE "
               f"(SK plateaus to a flat adapted rate; slow-Na does not), but the "
               f"margin is {sk_vs_slowna_margin} -- well below the forward Ca-vs-noCa "
               f"signal (d'={d_fwd:.0f}) and the AHP/imaging discriminators, so CC "
               f"only weakly constrains the mechanism")
    print(f"  (2B) SK-Ca vs slow-Na: {verdict_2B} in CC -- best slow-Na cross-fit "
          f"d'={best[0]:.1f} ({sk_vs_slowna_margin} margin vs threshold 3); {expl_2B}.")
    print(f"  (3) MEASUREMENT: the Ca STATE is read out either INVASIVELY by an "
          f"AHP voltage-clamp tail current (d'={ahp_dprime:.0f}, recovers tau_Ca) "
          f"or NON-DESTRUCTIVELY by Ca imaging (directly observes tau_Ca). Unlike "
          f"EXP-NI02's slow-Na state, an intracellular Ca state admits a "
          f"non-destructive OPTICAL discriminator.")

    metrics = {
        "model": "EXP-NI03 conductance + Ca(per-spike increment, tau_Ca) + I_SK=g_SK*(Ca/(Ca+Kd))*(V-EK)",
        "reference_cell": REF,
        "evidence_level": "simulator_agreement",
        "forward_adaptation": fwd,
        "forward_dprime_SK_vs_noCa": round(d_fwd, 2),
        "tauCa_identifiability_refit_gSK": idA,
        "tauCa_min_wrong_residual_dprime": round(min_wrong, 2),
        "tauCa_identifiable_from_CC": bool(tau_identifiable),
        "SK_vs_slowNa_crossfit_dprime_grid": idB,
        "SK_vs_slowNa_best_dprime": round(best[0], 2),
        "SK_vs_slowNa_best_params": {"tau_s_ms": best[1], "v_half_s_mV": best[2], "k_s_mV": 4.0},
        "SK_vs_slowNa_distinguishable_in_CC": bool(sk_vs_slowna_distinguishable),
        "SK_vs_slowNa_separation_margin": sk_vs_slowna_margin,
        "ahp_vc_tail": {"amp_pA": round(ahp["amp_pA"], 2),
                        "tau_fit_ms": round(ahp["tau_fit_ms"], 1),
                        "tau_Ca_true_ms": ahp["tau_Ca_true_ms"],
                        "dprime_at_5pA": round(ahp_dprime, 1)},
        "measurement_conclusion": {
            "cc_spiking": (("constrains the adaptation timescale; " if tau_identifiable else
                            "does NOT identify tau_Ca (it trades off with g_SK); ")
                           + (f"{sk_vs_slowna_margin}ly separates the Ca mechanism from slow-Na (best d'={best[0]:.1f})"
                              if sk_vs_slowna_distinguishable else
                              "cannot separate the Ca mechanism from slow-Na")),
            "ahp_vc_tail": "invasive; recovers tau_Ca from the SK tail current",
            "ca_imaging": "non-destructive/optical; directly observes the Ca hidden state (tau_Ca)"},
        "interpretation": {
            "dprime_gg_1": "CC can distinguish (information present)",
            "dprime_near_noisefloor": "CC cannot distinguish at any trial count"},
    }

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="EXP-NI04 intracellular Ca/SK identifiability")
    with reg.run("EXP-NI04", title="Is an intracellular Ca state identifiable from the CC spike train?",
                 seed=0, params={"reference_cell": REF, "bio_count_cv": BIO_COUNT_CV,
                                 "evidence_level": "simulator_agreement"}) as run:
        reg.log_metrics(run, metrics)
        card.record("functional_fidelity", "forward_SFA_dprime_SK_vs_noCa",
                    f"{d_fwd:.1f}", validated_against="reference_simulation",
                    note="Ca/SK spike-frequency adaptation is present in current clamp")
        card.record("functional_fidelity", "tauCa_identifiable_from_CC",
                    f"{tau_identifiable} (min wrong-tau residual d'={min_wrong:.1f}, thr=3)",
                    validated_against="reference_simulation",
                    note=("refit g_SK at each candidate tau_Ca; "
                          + ("residual stays above the noise floor -> tau_Ca constrained by the ISI-adaptation timescale"
                             if tau_identifiable else
                             "a wrong tau_Ca is matched within the noise floor by refitting g_SK -> tau_Ca trades off with g_SK, not identifiable from CC")))
        card.record("functional_fidelity", "SK_vs_slowNa_distinguishable_CC",
                    f"{sk_vs_slowna_distinguishable} ({sk_vs_slowna_margin} margin; best slow-Na cross-fit d'={best[0]:.1f}, thr=3)",
                    validated_against="reference_simulation",
                    note="can CC attribute adaptation to the intracellular Ca mechanism vs a membrane slow-Na gate; weak margin => CC only weakly constrains the mechanism")
        card.record("electrical_fidelity", "ca_state_discriminator",
                    f"AHP-VC tail d'={ahp_dprime:.0f} (invasive) | Ca imaging (non-destructive)",
                    validated_against="reference_simulation",
                    note="the intracellular Ca state admits a non-destructive optical readout, unlike EXP-NI02's slow-Na state")
        p = reg.add_artifact(run, "exp_ni04.json")
        with open(p, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
