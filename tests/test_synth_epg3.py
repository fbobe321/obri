#!/usr/bin/env python3
"""EXP-SYNTH-EPG3 path-integration sanity tests (synthetic / in-silico; no external data).

Guards the load-bearing properties:
  1. The true heading is a connectome-INDEPENDENT self-motion integral (circularity firewall).
  2. The cue is absent in darkness, so a cue-only predictor FAILS in darkness (near chance).
  3. The connectome PEN wiring is a COHERENT integrator (correct rotation direction) but with a
     HEADING-DEPENDENT gain the generic uniform integrator lacks.
  4. The generic integrator is code-identical to the connectome one except the velocity-gain shape.
"""
import os, sys
import numpy as np

_HERE = os.path.dirname(os.path.abspath(__file__))
_ROOT = os.path.dirname(_HERE)
sys.path.insert(0, os.path.join(_ROOT, "experiments", "EXP-SYNTH-EPG3"))
import path_integration_task as pit
import pi_models as pm


def test_true_heading_is_pure_omega_integral():
    tr = pit.make_trajectory(0, T=1500)
    h_expected = np.angle(np.exp(1j * np.cumsum(tr["omega_true"] * pit.DT)))
    assert np.allclose(np.angle(np.exp(1j * (tr["h"] - h_expected))), 0.0, atol=1e-9)


def test_cue_absent_in_darkness():
    tr = pit.make_trajectory(1, T=1500)
    assert np.all(np.isnan(tr["cue"][tr["dark"]]))
    assert np.all(np.isfinite(tr["cue"][tr["light"]]))


def test_cue_baseline_fails_in_darkness():
    tr = pit.make_trajectory(2, T=2000)
    pred = pm.raw_cue(tr["cue"])
    d = tr["dark"] & np.isfinite(pred)
    mae = np.rad2deg(np.mean(np.abs(np.angle(np.exp(1j * (pred[d] - tr["h"][d]))))))
    assert mae > 45.0, f"hold-last cue should fail in darkness, got {mae:.1f} deg"


def test_pen_gain_coherent_but_nonuniform():
    con = pm.get_connectome(); pen = pm.extract_pen_operator()
    psis, g_raw, g_shape = pm.velocity_gain_table(pen, con)
    assert (g_raw > 0).mean() > 0.9, "PEN wiring should rotate coherently (one direction)"
    assert g_shape.std() > 0.2, "connectome gain should be heading-dependent (not uniform)"


def test_generic_is_uniform_gain_connectome():
    tr = pit.make_trajectory(3, T=1200)
    a = pm.generic_integrator(tr["cue"], tr["omega_obs"], tr["light"], 1.0, 4.0)
    b = pm.connectome_integrator(tr["cue"], tr["omega_obs"], tr["light"], pm.uniform_gain_fn, 1.0, 4.0)
    fin = np.isfinite(a) & np.isfinite(b)
    assert np.allclose(a[fin], b[fin], atol=1e-9)


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn(); print("ok", name)
    print("all passed")
