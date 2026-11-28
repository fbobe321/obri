"""Tests for EXP-PL07 compartment/receptor generalization.

Guards the honest findings — the POSITIVE (a single global rule + sign hook generalizes the
appetitive↔aversive split across compartments without per-compartment refitting) AND the
NEGATIVE (the cross-compartment Stahl gradient does NOT emerge from the real connectome
without refitting). Negatives must not be silently broken (PRD v2.1 §13).
"""
import os
import sys

import numpy as np
import torch

torch.set_num_threads(1)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL07"))

import run_pl07 as P  # noqa: E402
from projectv.circuits.mushroom_body import (  # noqa: E402
    MBModel, MBParams, extract_circuit, make_odor,
)
from projectv.circuits.plastic_synapse import PlasticityParams, baseline_gain_weights  # noqa: E402


def _setup():
    circ = extract_circuit()
    ann = P._annotations()
    subs = {n: P.build_subcompartment(circ, ann, n) for n in P.COMPARTMENTS}
    helper = MBModel(circ, MBParams(seed=0))
    kc = helper.kc_code(make_odor(circ.n_pn, 40, seed=1))
    params = PlasticityParams(seed=0)
    pooled = np.concatenate([baseline_gain_weights(s["W_km"])[1].ravel() for s in subs.values()])
    pooled = pooled[pooled > 0]
    ref = params.ca_gain * params.tau_ca * params.ca_ref_activity * pooled
    th = params.theta_mult * float(np.median(ref))
    wd = max(1e-9, params.sign_width_mult * float(np.quantile(ref, .75) - np.quantile(ref, .25)))
    return circ, subs, kc, params, (th, wd)


def test_dan_identity_matches_literature_valence():
    """Every compartment's valence must be DETERMINED from the real connectome DAN identity
    (PAM vs PPL1), and must agree with the literature valence — NOT assumed."""
    circ = extract_circuit()
    ann = P._annotations()
    for n in P.COMPARTMENTS:
        sub = P.build_subcompartment(circ, ann, n)
        d = sub["prov"]["connectome_dan_identity"]
        assert d["determined_valence"] in ("appetitive", "aversive")
        assert d["agrees_with_literature"], f"{n}: {d}"
    # Davidson's γ5 (MBON01) must resolve as PAM/appetitive
    g5 = P.build_subcompartment(circ, ann, "gamma5")
    assert g5["valence"] == "appetitive"
    assert g5["prov"]["connectome_dan_identity"]["PAM_contacts"] > 0


def test_global_rule_generalizes_sign_without_refit():
    """ONE global param set + the encoded sign hook yields OPPOSITE net sign in appetitive vs
    aversive compartments (the sign itself is encoded; the test is that no per-compartment
    param refit is needed and the per-compartment-θ run agrees qualitatively)."""
    circ, subs, kc, params, theta = _setup()
    glob, perc = {}, {}
    for n, s in subs.items():
        glob[n] = P.run_compartment(s, kc, params, theta, None, 8)
        perc[n] = P.run_compartment(s, kc, params, None, None, 8)
    for n, s in subs.items():
        want = "potentiation" if s["valence"] == "appetitive" else "depression"
        assert glob[n]["net_sign"] == want, (n, glob[n])
        # per-compartment θ must NOT flip the sign (robust to θ derivation -> no refit needed)
        assert perc[n]["net_sign"] == glob[n]["net_sign"], (n, perc[n], glob[n])


def test_stahl_gradient_does_not_emerge_negative_preserved():
    """NEGATIVE finding (must be preserved): under UNIFORM appetitive conditioning the net
    plasticity does NOT grade monotonically proximal→distal as Stahl reports — the Shiu-630
    bouton distribution is non-monotonic along the γ axis, so the geometry is NOT reproduced
    without per-compartment refitting."""
    circ, subs, kc, params, theta = _setup()
    axis = sorted(subs, key=lambda x: P.COMPARTMENTS[x]["axis_pos"])
    ys = np.array([P.run_compartment(subs[n], kc, params, theta, None, 8,
                                     sign_override=+1.0)["mean_dg"] for n in axis])
    monotone_decreasing = all(ys[i] >= ys[i + 1] - 1e-9 for i in range(len(ys) - 1))
    assert not monotone_decreasing  # Stahl shape (potentiation proximal -> depression distal) NOT reproduced
