"""Smoke tests for EXP-SYNTH-EPG2 routing-fidelity extraction.

SYNTHETIC / connectome-only. Guards the CORE, METRIC-FREE claims (no synthetic fly, no baseline,
no capability score) so they cannot silently regress:
  * the frozen (thr=0) ER->EPG extraction is compressed (anchor resultant ~0.635, cue->bump ~100deg);
  * a standard FlyWire reliability threshold restores a FULL 360deg compass and drops the channel
    distortion floor substantially;
  * the fix touches ONLY the ER->EPG channel (EPG ring embedding spans the full circle throughout).
"""
import os, sys
import numpy as np

_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(_ROOT, "experiments", "EXP-SYNTH-EPG2"))
sys.path.insert(0, os.path.join(_ROOT, "experiments", "EXP-NEWDATA02"))
sys.path.insert(0, os.path.join(_ROOT, "experiments", "EXP-NEWDATA01"))


def test_frozen_extraction_is_compressed():
    import faithful_extraction as fx
    con = fx.build_connectome(0)
    cov = fx.anchor_coverage(con)
    fl = fx.channel_distortion_floor(con)
    assert abs(cov["anchor_resultant"] - 0.635) < 0.03       # SYNTH-EPG's reported value
    assert fl["output_range_deg"] < 150                       # compressed: ~100deg of 360
    assert fl["channel_floor_deg"] > 45                       # cannot express a faithful compass


def test_threshold_restores_full_circle_compass():
    import faithful_extraction as fx
    con5 = fx.build_connectome(5)
    con10 = fx.build_connectome(10)
    f5 = fx.channel_distortion_floor(con5)
    f10 = fx.channel_distortion_floor(con10)
    # full-circle cue->bump coverage restored
    assert f5["output_range_deg"] > 300
    assert f10["output_range_deg"] > 300
    # channel distortion floor drops monotonically and substantially vs frozen
    f0 = fx.channel_distortion_floor(fx.build_connectome(0))["channel_floor_deg"]
    assert f10["channel_floor_deg"] < f5["channel_floor_deg"] < f0
    assert f10["channel_floor_deg"] < 25


def test_fix_is_isolated_to_er_epg_channel():
    """EPG ring embedding spans the full circle at every threshold (recurrence is NOT the source of
    compression); only the ER->EPG anchors change."""
    import faithful_extraction as fx
    for thr in (0, 5, 10):
        con = fx.build_connectome(thr)
        assert fx.anchor_coverage(con)["epg_phase_resultant"] < 0.2   # full-circle embedding
    # thresholding strictly removes edges from the SAME matrix (faithful, not re-wired)
    w0 = fx.build_connectome(0)["W_er"]
    w5 = fx.build_connectome(5)["W_er"]
    assert np.all((w5 == 0) | (w5 == w0))                              # only drops weak edges
    assert (w5 > 0).sum() < (w0 > 0).sum()
