"""Tests for EXP-BV01 — the reusable Stahl biological-validation pipeline.

Guards the integrity properties that make the result trustworthy AND preserves the honest
NEGATIVE (the frozen rule does NOT reproduce Stahl's proximal->distal spatial gradient zero-shot,
PRD v2.1 §13 — negatives must not be silently broken):

  * the headline is ZERO-SHOT: the unified-rule params are asserted UNCHANGED (no refit);
  * the target INGESTION interface falls back to the labelled summary and auto-ingests a real
    stahl_loader when present (same scoring on either), and is always summary/raw-flagged;
  * the appetitive<->aversive SIGN is ENCODED, the GEOMETRY is the genuine test;
  * Q3 gradient is a preserved NEGATIVE; Q7 stability is a PASS under both valences.
"""
import os
import sys

import numpy as np
import torch

torch.set_num_threads(1)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-PL07"),
          os.path.join(ROOT, "experiments", "EXP-PL09"),
          os.path.join(ROOT, "experiments", "EXP-BV01")):
    if p not in sys.path:
        sys.path.insert(0, p)

import run_bv01 as B  # noqa: E402
import stahl_target as ST  # noqa: E402


# ---- target ingestion interface -------------------------------------------------------
def test_summary_fallback_loads_and_validates():
    """With no real loader, load_stahl_target falls back to the labelled SUMMARY target and it
    satisfies the scorer contract."""
    t = ST.load_stahl_target(prefer="summary")
    assert t["fidelity"] == "summary"
    assert t["source"] == "summary_encoded"
    assert list(t["compartments"]) and len(t["axis_pos"]) == len(t["compartments"])
    assert len(t["appetitive"]["release_change_sign"]) == len(t["compartments"])
    # the summary must be explicitly flagged non-raw everywhere a claim is made
    assert "SUMMARY" in ST.target_banner(t).upper()
    assert t["provenance"]["raw_data_status"].startswith("NON-PUBLIC")


def test_auto_ingest_prefers_real_loader(monkeypatch):
    """If projectv.living.stahl_loader exposes a recognised entry point, the SAME interface uses
    it (fidelity inherited), proving the pipeline auto-ingests real Stahl data when it lands."""
    fake = {
        "compartments": ["gamma1", "gamma2", "gamma3", "gamma4", "gamma5"],
        "axis_pos": [1, 2, 3, 4, 5],
        "appetitive": {"release_change_sign": [1, 1, 0, -1, -1], "slope_sign": -1},
    }
    import types
    mod = types.ModuleType("projectv.living.stahl_loader")
    mod.load_stahl_target = lambda: fake  # type: ignore
    monkeypatch.setitem(sys.modules, "projectv.living.stahl_loader", mod)
    t = ST.load_stahl_target(prefer="auto")
    assert t["source"] == "stahl_loader.load_stahl_target"
    assert t["fidelity"] == "raw"  # defaulted for a real loader
    assert list(t["compartments"]) == fake["compartments"]


# ---- integrity: zero-shot / frozen ----------------------------------------------------
def test_frozen_params_asserted_unchanged():
    """The headline must use the committed unified-rule params (no refit). assert_frozen() is the
    guard; drift (a refit) must raise."""
    prov = B.assert_frozen()
    assert prov["asserted_unchanged"]
    assert prov["plasticity"]["eta"] == 0.20 and prov["timing"]["A_plus"] == 0.60


# ---- the scientific result ------------------------------------------------------------
def _run():
    return B.main()


def test_gradient_negative_is_preserved():
    """PRESERVED NEGATIVE (§13): under uniform appetitive conditioning the frozen rule's
    proximal->distal slope is NON-negative / non-monotone, i.e. it does NOT reproduce Stahl's
    required NEGATIVE monotone gradient. This must not be silently 'fixed'."""
    out = _run()
    q3 = out["zero_shot_questions"]["q3_gradient"]
    assert q3["verdict"] == "FAIL"
    assert not q3["slope_sign_matches"]            # model slope sign != Stahl's negative
    assert not q3["model_monotone_decreasing"]     # not the Stahl shape
    assert q3["model_slope_negative_fraction"] <= 0.5  # bootstrap: rarely/never negative


def test_held_out_aversive_reversal_not_reproduced():
    """HELD-OUT NEGATIVE: the aversive gamma2-gamma3 LOCALIZED reversal (never scored in
    PL01-PL12) is not reproduced — uniform aversive globally flips the sign, no localized reversal."""
    out = _run()
    q4 = out["zero_shot_questions"]["q4_held_out"]
    assert q4["verdict"] == "FAIL"
    assert not q4["model_produces_localized_reversal"]


def test_stability_passes_both_valences():
    """Q7 PASS: finite, bounded, low-clip under BOTH appetitive and aversive (PL12 soft-bound)."""
    out = _run()
    q7 = out["zero_shot_questions"]["q7_stability"]
    assert q7["verdict"] == "PASS"
    assert q7["graceful_both_valences"]
    for val in ("appetitive", "aversive"):
        assert q7[val]["all_finite"]
        assert q7[val]["max_abs_g"] <= 2.0 + 1e-9
        assert q7[val]["max_clip_frac"] < 0.5


def test_readout_constraint_is_documented_and_unresolved():
    """§4 / PL11: the Stahl summary cannot resolve the efficacy-vs-release readout, and the
    missing measurement is documented."""
    out = _run()
    r = out["readout_constraint_pl11"]
    assert r["can_summary_resolve_readout"] is False
    assert "release" in r["stahl_measures"].lower()
    assert "efficacy" in r["model_plastic_variable"].lower()
    assert r["missing_measurement"]


def test_sign_is_encoded_geometry_is_predicted():
    """Anti-circularity: the appetitive<->aversive sign is declared ENCODED (not credited); the
    cross-compartment geometry is the genuinely predicted content."""
    out = _run()
    ev = out["encoded_vs_predicted"]
    assert any("SIGN" in x for x in ev["encoded_biological_input"])
    assert any("GEOMETRY" in x or "gradient" in x for x in ev["genuinely_predicted"])
    assert out["biological_claim_level"].startswith("held_out_biological_prediction (SUMMARY-LEVEL)")


def test_does_not_beat_simpler_on_gradient_honest():
    """Q5 honesty: the frozen rule does NOT beat the simpler baselines on the Stahl gradient
    (all miss the monotone negative slope) — reported as TIE_ALL_FAIL, not inflated to a win."""
    out = _run()
    q5 = out["zero_shot_questions"]["q5_vs_simpler"]
    assert q5["verdict"] in ("TIE_ALL_FAIL", "PASS")
    assert not q5["any_simpler_reproduces_gradient"]
    assert not q5["frozen_reproduces_gradient"]
