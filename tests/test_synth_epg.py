"""Smoke tests for EXP-SYNTH-EPG in-silico ground-truth EPG capability experiment.

SYNTHETIC only. Checks the generative chain is sound and the key qualitative claims hold on a
small, fast configuration (not the full bootstrap). Reuses the frozen pipeline + metric.
"""
import os, sys
import numpy as np

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "experiments", "EXP-SYNTH-EPG"))
sys.path.insert(0, os.path.join(_ROOT, "experiments", "EXP-NEWDATA02"))
sys.path.insert(0, os.path.join(_ROOT, "experiments", "EXP-NEWDATA01"))


def _con_true(con, seed=0, a_warp=0.5):
    import generative_fly as gf
    psi = gf.assign_true_er_rfs(con, "warp", a_warp, rng=np.random.default_rng(seed))
    ct = dict(con); ct["psi"] = psi
    return ct


def test_measured_readout_recovers_bump():
    """Clean synthetic calcium -> population-vector readout recovers the true bump phase."""
    import recurrent_model as rm, generative_fly as gf
    con = rm.build_connectome()
    ct = _con_true(con)
    fly = gf.make_fly(con, ct, seed=1, T=1500, compass="connectome", a_warp=0.5, noise=0.0)
    meas = np.angle(fly["cal_clean"] @ np.exp(1j * ct["epg_phase"]))
    d = np.angle(np.exp(1j * (meas - fly["theta_star"])))
    off = np.angle(np.mean(np.exp(1j * d)))
    mae = np.mean(np.abs(np.angle(np.exp(1j * (d - off))))) * 180 / np.pi
    assert mae < 10.0, f"clean readout should recover bump, got {mae:.1f} deg"


def test_plasticity_offset_forms_and_stabilizes():
    """Per-fly offset stabilizes within fly (drift decays) and scatters across flies."""
    import recurrent_model as rm, generative_fly as gf
    con = rm.build_connectome()
    alphas, early, late = [], [], []
    for sd in range(6):
        ct = _con_true(con, seed=sd)
        phi = gf.make_cue(1500, np.random.default_rng(10 + sd))
        a, offs, drift = gf.learn_offset(ct, phi, np.random.default_rng(10 + sd))
        alphas.append(a); early.append(np.mean(drift[:5])); late.append(np.mean(drift[-10:]))
    assert np.mean(late) < np.mean(early), "offset drift should decay (stabilization)"
    res = abs(np.mean(np.exp(1j * np.array(alphas))))
    assert res < 0.8, f"across-fly offset should scatter, resultant={res:.2f}"


def test_L0_capability_and_L3_collapse():
    """At L0 (true RFs + per-fly reg) the connectome beats raw cue; shared reg (L3) collapses it."""
    import recurrent_model as rm, run_recurrent as rr, generative_fly as gf
    con = rm.build_connectome()
    recs, raws, shared = [], [], []
    preds, meass, riches, poors = [], [], [], []
    for sd in range(5):
        ct = _con_true(con, seed=sd)
        fly = gf.make_fly(con, ct, seed=100 + sd, T=2500, compass="connectome", a_warp=0.5, noise=0.1)
        phi = fly["phi"]; meas = np.angle(fly["cal_noisy"] @ np.exp(1j * ct["epg_phase"]))
        _, _, _, poor, rich = rr.cue_kinematics(phi)
        pred = rm.run_recurrent(phi, ct, 0.3)
        recs.append(rr.scored_mae(pred, meas, rich, poor))
        raws.append(rr.scored_mae(np.where(np.isfinite(phi), phi, np.nan), meas, rich, poor))
        preds.append(pred); meass.append(meas); riches.append(rich); poors.append(poor)
    assert np.nanmean(recs) < np.nanmean(raws) - 15, "L0 connectome should beat raw cue clearly"
    # shared registration across scattered offsets -> collapse
    num = sum(np.sum(np.exp(1j * (m[r & np.isfinite(p)] - p[r & np.isfinite(p)])))
              for p, m, r in zip(preds, meass, riches))
    off = np.angle(num)
    sh = [rr.circ_mae(p[po & np.isfinite(p)] + off, m[po & np.isfinite(p)])
          for p, m, po in zip(preds, meass, poors)]
    assert np.nanmean(sh) > np.nanmean(recs) + 20, "shared-reg (L3) should collapse the connectome"


if __name__ == "__main__":
    test_measured_readout_recovers_bump()
    test_plasticity_offset_forms_and_stabilizes()
    test_L0_capability_and_L3_collapse()
    print("all EXP-SYNTH-EPG smoke tests passed")
