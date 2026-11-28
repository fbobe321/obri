"""Self-tests for the B1 identifiability study (SYNTHETIC design-validation; NOT biology).

Checks that (a) the planted worlds + four-run factorial execute through the leakage-safe harness,
(b) the observable classifier recovers H-weights and H-more in the favourable regime, and
(c) the documented confusion holds: the observable (delta-only) classifier mistakes H-model for
H-weights, while the ceiling-referenced variant recovers H-model. These pin the study's headline
so a regression in the harness or the world generators is caught."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "b1_identifiability")))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..")))

import worlds as W            # noqa: E402
import study                  # noqa: E402
import rescue                 # noqa: E402


FAV = dict(noise=0.15, signal=1.0, n_sources=60, kappa=2.0)


def test_classifier_truth_table():
    assert W.classify(dict(A=True, B=False, AB=True, SYN=False)) == "H-weights"
    assert W.classify(dict(A=True, B=True, AB=True, SYN=True)) == "H-more"
    assert W.classify(dict(A=False, B=False, AB=False, SYN=False)) == "H-model"


def test_factorial_runs_through_harness_and_recovers_hweights():
    pred, go, deltas, abss, meta = study.run_world("H-weights", seed=0, k=20, **FAV)
    assert go["A"] and not go["SYN"], (go, deltas)     # weights help, no synergy
    assert pred == "H-weights", (pred, go)


def test_recovers_hmore_with_synergy():
    pred, go, deltas, abss, meta = study.run_world("H-more", seed=1, k=20, **FAV)
    assert go["AB"] and go["SYN"], (go, deltas)        # combination adds complementary info
    assert pred == "H-more", (pred, go)


def test_hmodel_confounds_with_hweights_under_observable_classifier():
    # the documented NEGATIVE: true weights beat their shuffle even through the unmodellable
    # structural term, so the delta-only classifier reads H-model as H-weights ...
    pred, go, deltas, abss, meta = study.run_world("H-model", seed=0, k=20, **FAV)
    assert pred == "H-weights", (pred, go)
    # ... and the +AB arm does NOT actually close the gap (abs held corr stays well below ceiling)
    assert abss["AB"] < 0.8, abss["AB"]
    # the ceiling-referenced variant (which needs a ceiling assumption) does recover H-model
    assert study.classify_ceiling(go, abss, tau=0.8) == "H-model", (go, abss)


# --------------------------------------------------------------------------- #
# ON-6 extensions: H-observation world + the three H-model rescue fixes
# --------------------------------------------------------------------------- #
def test_h_observation_is_reliable_but_not_weight_predictable():
    # the readout integrates the signal away: test-retest reliability stays HIGH (the signal is
    # real and reproducible) while one-hop weight-prediction of the observable drops well below it.
    import numpy as np
    w = W.make_world("H-observation", seed=0, obs_integration=6, n_repeats=2, **FAV)
    ceil = np.mean([W._corr(w.Y_rep[s][0], w.Y_rep[s][1]) for s in w.held_ids])
    M = w.A_anat * w.W_meas
    wp = np.mean([W._corr(M @ w.X[s], w.Y[s]) for s in w.held_ids])
    assert ceil > 0.9, ceil                 # reliable observable
    assert wp < 0.75 * ceil, (wp, ceil)     # but the weight signal is integrated away


def test_observable_classifier_cannot_identify_h_observation():
    # the matched-control factorial is BLIND to the readout limit: it never outputs a "nothing
    # closes the gap" / H-model verdict for H-observation -- it reads "a property helps".
    r = rescue.run_world4("H-observation", seed=0, k=20, obs_integration=6, **FAV)
    v = rescue.classify_observable(r["go"])
    assert v in ("H-weights", "H-more"), v


def test_fix_a_noise_ceiling_reopens_the_gap_for_hmodel_and_hobservation():
    # fix (a): with the MEASURED ceiling, neither H-model nor H-observation reaches "gap closed",
    # so both leave the H-weights bucket (rescued) -- but into ONE merged gap-open bucket.
    rm = rescue.run_world4("H-model", seed=0, k=20, **FAV)
    ro = rescue.run_world4("H-observation", seed=0, k=20, obs_integration=6, **FAV)
    vm = rescue.classify_fix_a(rm["go"], rm["absAB"], rm["c_star"])
    vo = rescue.classify_fix_a(ro["go"], ro["absAB"], ro["c_star"])
    assert vm.startswith("gap-open") and vo.startswith("gap-open"), (vm, vo)


def test_fix_b_expansion_separates_hmodel_from_hobservation():
    # fix (b): the model-class-expansion arm CLOSES the gap for H-model (structural, recoverable)
    # but NOT for H-observation (the readout limit is outside any per-condition model) -> the two
    # are finally distinguished.
    rm = rescue.run_world4("H-model", seed=0, k=20, **FAV)
    ro = rescue.run_world4("H-observation", seed=0, k=20, obs_integration=6, **FAV)
    assert rescue.classify_fix_b(rm["go"], rm["absAB"], rm["c_star"], rm["exp_corr"]) == "H-model"
    assert rescue.classify_fix_b(ro["go"], ro["absAB"], ro["c_star"],
                                 ro["exp_corr"]) == "H-observation"


def test_fix_c_withholds_underpowered_null_but_not_structural_confound():
    # fix (c): gating the observable's H-model NULL on pre-registered power turns an underpowered
    # false-null into 'inconclusive'; it leaves a confident 'helps' (the structural confound) alone.
    assert rescue.classify_fix_c("H-model", adequately_powered=False) == "inconclusive(underpowered)"
    assert rescue.classify_fix_c("H-model", adequately_powered=True) == "H-model"
    assert rescue.classify_fix_c("H-weights", adequately_powered=False) == "H-weights"
