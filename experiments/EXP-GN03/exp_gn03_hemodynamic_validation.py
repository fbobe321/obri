"""EXP-GN03 — Neural->BOLD observation-model validation (PRD v1.7 G3, AC-3).

Validates the hemodynamic observation model against SYNTHETIC references with known
inputs (so this is `synthetic_validation`, not a biological claim):

  1. Impulse/boxcar -> Balloon-Windkessel BOLD has the right shape: delayed positive
     peak at ~4-6 s, post-stimulus undershoot, return to baseline.
  2. Approximate linearity at low drive (BOLD scales with input) and saturation at high.
  3. End-to-end: drive the Wilson-Cowan network (M1), take regional E(t) as the neural
     source, produce region-specific BOLD that follows region-specific drive.
  4. IDENTIFIABILITY caution (PRD §7.5): a change in neural drive gain and a change in
     the hemodynamic V0 gain produce near-identical BOLD amplitude -> the observation
     model can mask neural-model error. We quantify and report this confound.

Run: .venv/bin/python experiments/EXP-GN03/exp_gn03_hemodynamic_validation.py
"""
from __future__ import annotations

import os
import sys

import numpy as np

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..")))
from projectv.generative.hemodynamics import (  # noqa: E402
    BalloonParams, balloon_windkessel)
from projectv.generative.neural_mass import WilsonCowanNetwork  # noqa: E402


def _peak_time(bold, dt):
    return bold.argmax() * dt


def main():
    print("EXP-GN03 — neural->BOLD observation model validation (synthetic)\n")
    dt = 0.02  # s

    # (1) boxcar response shape
    n = int(40 / dt)
    z = np.zeros(n)
    z[int(2 / dt):int(6 / dt)] = 1.0
    bold = balloon_windkessel(z, dt)
    pk = _peak_time(bold, dt)
    undershoot = bold[int(12 / dt):].min()
    print(f"[1] boxcar(2-6 s): peak {bold.max():.2f}% at {pk:.1f}s, "
          f"undershoot {undershoot:.2f}%, end {bold[-1]:.3f}% "
          f"-> {'PASS' if 3 < pk < 9 and undershoot < 0 else 'CHECK'}")

    # (2) linearity at low amplitude, saturation at high
    amps = [0.05, 0.1, 1.0, 2.0, 4.0]
    peaks = []
    for a in amps:
        b = balloon_windkessel(a * z, dt)
        peaks.append(b.max())
    ratio_low = peaks[1] / peaks[0]            # 0.1/0.05 -> ~2 if linear (small drive)
    ratio_high = peaks[4] / peaks[3]           # 4.0/2.0 -> <2 if saturating
    print(f"[2] amplitude->peak: {[f'{p:.2f}' for p in peaks]}")
    print(f"    low-amp doubling ratio = {ratio_low:.2f} (~2 = linear); "
          f"high-amp ratio = {ratio_high:.2f} (<2 = saturating) "
          f"-> {'PASS' if ratio_low > 1.6 and ratio_high < ratio_low else 'CHECK'}")

    # (3) end-to-end M1 -> BOLD, region-specific
    C = np.array([[0, 0.0], [0.0, 0]])         # two isolated regions
    net = WilsonCowanNetwork(2, coupling=C, seed=0)

    def drive(t):                              # region 0 stimulated 1-3 s, region 1 off
        return np.array([8.0, 0.0]) if 1000 <= t < 3000 else np.array([0.0, 0.0])

    out = net.run(20000.0, 0.5, drive_E_fn=drive)   # 20 s at 0.5 ms
    E = out["E"]                               # (steps, 2)
    # downsample E to the BOLD dt (0.5 ms -> 20 ms): average within bins
    step_ms = 0.5
    bin_n = int(round((dt * 1000) / step_ms))
    m = (E.shape[0] // bin_n) * bin_n
    Eb = E[:m].reshape(-1, bin_n, 2).mean(1)   # (bold_steps, 2)
    bold0 = balloon_windkessel(Eb[:, 0], dt)
    bold1 = balloon_windkessel(Eb[:, 1], dt)
    print(f"[3] M1->BOLD: region0(driven) peak {bold0.max():.2f}% at "
          f"{_peak_time(bold0, dt):.1f}s ; region1(silent) peak {bold1.max():.3f}% "
          f"-> {'PASS' if bold0.max() > 10 * max(bold1.max(), 1e-6) else 'CHECK'}")

    # (4) identifiability confound: neural gain vs hemodynamic gain
    base = balloon_windkessel(Eb[:, 0], dt, BalloonParams())
    neural_up = balloon_windkessel(1.3 * Eb[:, 0], dt, BalloonParams())  # +30% neural
    hemo_up = balloon_windkessel(Eb[:, 0], dt, BalloonParams(V0=0.02 * 1.3))  # +30% V0
    d_neural = neural_up.max() - base.max()
    d_hemo = hemo_up.max() - base.max()
    print(f"[4] identifiability (PRD §7.5): +30% neural drive -> peak {neural_up.max():.2f}% "
          f"(+{d_neural:.2f}); +30% hemodynamic V0 -> peak {hemo_up.max():.2f}% "
          f"(+{d_hemo:.2f})")
    print(f"    => neural-model gain and observation-model gain are PARTIALLY "
          f"CONFOUNDED at the BOLD level; amplitude alone cannot separate them. "
          f"Mitigation: constrain hemodynamic params, calibrate separately, use "
          f"response SHAPE/timing + multiple conditions, not just amplitude.")

    print("\nstatus=completed")


if __name__ == "__main__":
    main()
