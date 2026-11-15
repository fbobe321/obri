"""EXP-NI03 -- Conductance-level quantification of the VC discriminator.

Turns EXP-NI02's QUALITATIVE voltage-clamp claim into a MEASURED number. Builds
a minimal Hodgkin-Huxley point neuron with an explicit slow Na inactivation gate
`s` (the biophysically explicit "voltage-block" accommodation mechanism) and
compares it against the SAME model with `s` fixed = 1 ("no-slow" analog).

  1. VOLTAGE CLAMP: hold V at a series of commands (-65..-40 mV, >1 s) and record
     the total ionic current I(t). The slow-inactivation model shows a slow
     current RELAXATION (amplitude + tau); the no-slow model does not. We quantify
     discriminability d' = relaxation_amplitude / VC current noise, and recover
     tau_slow by exponential fit.
  2. CURRENT CLAMP control: step + ramp; count spikes slow vs no-slow and show
     they are HARD to tell apart (low d'), reproducing EXP-NI02 at the
     conductance level.
  3. Report the VC-vs-CC discriminability contrast.

PROVENANCE: reference_simulation / simulator_agreement -- NOT measured_biological.
There is no biological VC recording of this cell's slow inactivation; this
quantifies what a VC measurement WOULD distinguish in a conductance model, not
the real cell's mechanism. Run with .venv/bin/python.
"""

from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import conductance_neuron as cn  # noqa: E402

# Biological spike-count noise (EXP-NF03 identical-stimulus repeats, CV 0.014),
# the same floor EXP-NI01/NI02 used for current-clamp d'.
CV_COUNT = 0.014
# Realistic whole-cell voltage-clamp current noise (RMS, pA) at a few-kHz
# bandwidth. We report d' across a conservative range; 5 pA is the headline.
VC_NOISE_pA = (2.0, 5.0, 10.0)

DT_CC_MS = 0.01
DT_VC_MS = 0.02


def _step(amp_pA, dur_ms, onset_ms=100.0, tail_ms=50.0, dt=DT_CC_MS):
    n = int((dur_ms + onset_ms + tail_ms) / dt)
    i = np.zeros(n)
    i[int(onset_ms / dt):int((onset_ms + dur_ms) / dt)] = amp_pA
    return i


def _ramp(peak_pA, dur_ms, onset_ms=100.0, tail_ms=50.0, dt=DT_CC_MS):
    n = int((dur_ms + onset_ms + tail_ms) / dt)
    i = np.zeros(n)
    on, off = int(onset_ms / dt), int((onset_ms + dur_ms) / dt)
    i[on:off] = np.linspace(0.0, peak_pA, off - on)
    return i


def _dprime_counts(n_a, n_b):
    diff = abs(n_a - n_b)
    sigma = CV_COUNT * max((n_a + n_b) / 2.0, 1.0)
    return diff / sigma if sigma > 0 else 0.0


def run():
    p = cn.HHParams()
    vr = cn.resting_potential(p)
    print("=" * 74)
    print("EXP-NI03  conductance-based VC discriminator  [reference_simulation]")
    print("=" * 74)
    print(f"model: leak + fast Na(m^3 h s) + K(n^4);  slow Na inactivation gate s")
    print(f"       gNa={p.gNa_nS} gK={p.gK_nS} gL={p.gL_nS} nS, C={p.C_pF} pF, "
          f"rest={vr:.1f} mV")
    print(f"       s_inf half={p.v_half_s_mV} mV, k={p.k_s_mV} mV, "
          f"tau_s={p.tau_s_ms} ms")

    # ----- 1. VOLTAGE CLAMP -------------------------------------------------
    print("\n[1] VOLTAGE CLAMP  (hold 2.5 s; record total ionic current I(t))")
    print("    cmd(mV)  amp_slow(pA)  tau_slow(ms)  amp_noslow(pA)   d'(2/5/10 pA noise)")
    vc_rows = []
    for cmd in (-65, -60, -55, -50, -45, -40):
        r = cn.vc_slow_relaxation(cmd, p, dur_ms=2500.0, dt_ms=DT_VC_MS)
        dps = [abs(r["amp_pA"]) / s for s in VC_NOISE_pA]
        vc_rows.append((cmd, r))
        print(f"    {cmd:>5}   {r['amp_pA']:10.1f}    {r['tau_ms']:8.1f}    "
              f"{r['amp_noslow_pA']:10.2f}    "
              f"{dps[0]:6.0f} /{dps[1]:5.0f} /{dps[2]:5.0f}")
    # headline VC command: a depolarised subthreshold hold the cell cannot reach
    # in CC without firing.
    cmd_hl = -50
    r_hl = dict(vc_rows)[cmd_hl]
    vc_dprime = abs(r_hl["amp_pA"]) / 5.0

    # ----- 2. CURRENT CLAMP control ----------------------------------------
    print("\n[2] CURRENT CLAMP control  (step + ramp; spike-count d', CV=0.014)")
    print("    I(pA)  n_slow  n_noslow   d'      s_end(slow)")
    cc_dps = []
    for amp in (300, 400, 500, 600, 800, 1000, 1200, 1400):
        _, sp, st = cn.simulate_current_clamp(_step(amp, 500.0), DT_CC_MS, p,
                                              slow=True, v_init_mV=vr)
        _, spn, _ = cn.simulate_current_clamp(_step(amp, 500.0), DT_CC_MS, p,
                                              slow=False, v_init_mV=vr)
        d = _dprime_counts(len(sp), len(spn))
        cc_dps.append(d)
        print(f"    {amp:>4}   {len(sp):4d}    {len(spn):4d}    {d:5.2f}    "
              f"{st[-1]:.3f}")
    # ramp
    _, sp, st = cn.simulate_current_clamp(_ramp(1500.0, 1000.0), DT_CC_MS, p,
                                          slow=True, v_init_mV=vr)
    _, spn, _ = cn.simulate_current_clamp(_ramp(1500.0, 1000.0), DT_CC_MS, p,
                                          slow=False, v_init_mV=vr)
    d_ramp = _dprime_counts(len(sp), len(spn))
    cc_dps.append(d_ramp)
    print(f"    ramp0-1500/1s  n_slow={len(sp)} n_noslow={len(spn)} "
          f"d'={d_ramp:.2f}  s_end={st[-1]:.3f}")
    cc_rms = float(np.sqrt(np.mean(np.square(cc_dps))))

    # ----- 3. CONTRAST ------------------------------------------------------
    print("\n[3] VC-vs-CC DISCRIMINABILITY CONTRAST")
    print(f"    CC  spike-count d' (RMS over step+ramp)     = {cc_rms:5.2f}  "
          f"(at the biological noise floor; cf. EXP-NI02 ~2)")
    print(f"    VC  current d' at {cmd_hl} mV hold (noise 5 pA) = {vc_dprime:5.0f}  "
          f"(amp {r_hl['amp_pA']:.0f} pA, tau_slow {r_hl['tau_ms']:.0f} ms)")
    print(f"    VC/CC ratio = {vc_dprime / max(cc_rms, 1e-9):.0f}x")
    print("\n    conclusion: VC quantitatively resolves the mechanism (a slow "
          "current\n    relaxation, amplitude + tau_slow) that current clamp "
          "cannot -- CC firing\n    has deep AHPs so the membrane never dwells "
          "depolarised-without-firing,\n    leaving s near-maximal (s_end~0.8-0.9) "
          "and spike counts near-identical.\n    [simulator_agreement, not "
          "measured_biological: no biological VC of this cell]")
    return {"cc_rms_dprime": cc_rms, "vc_dprime_hl": vc_dprime,
            "vc_amp_hl_pA": r_hl["amp_pA"], "vc_tau_hl_ms": r_hl["tau_ms"]}


if __name__ == "__main__":
    run()
