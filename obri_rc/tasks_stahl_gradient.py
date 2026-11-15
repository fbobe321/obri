"""OBRI-RC reproduce-the-negative task: the Stahl 2022 appetitive gamma1->gamma5 gradient
(PRD v2.2 Track E / §9.2 Challenge 5; EXP-BM-STAHL-GRADIENT).

`OBRI-RC-STAHL-GRADIENT` packages the INDEPENDENTLY-CONFIRMED BV01 negative as a reproducible,
versioned, scored OBRI-RC task. Its headline result is a REAL MODEL FAILURE, honestly scored:

    The FROZEN OBRI unified plasticity rule FAILS to reproduce Stahl et al. 2022's appetitive
    proximal->distal ACh-release gradient zero-shot. Its slope comes out +0.0347 (positive,
    non-monotone) where Stahl requires a NEGATIVE, monotone-decreasing gradient. That failure --
    not a pass -- is the reproducible target of this challenge.

This is OBRI's integrity-first identity made into a benchmark: a public, scored challenge that
reproduces a validated NEGATIVE transparently, with a frozen baseline that stays broken. BV01 was
independently reviewed (docs/research/BV01_REVIEW.md: CONFIRMED -- the negative is real, not a bug
or a mis-digitized target; reproduces byte-for-byte; corroborated by PL07's independent path).

THE TASK (what a candidate predicts).
  Predict the Stahl appetitive per-compartment ACh-release plasticity gradient across the MB gamma
  lobe (gamma1 proximal -> gamma5 distal). A candidate submits its own per-compartment predicted
  plasticity gradient (a length-5 vector aligned to axis_pos 1..5). The target is SUMMARY-LEVEL
  (the Stahl Dryad deposit doi:10.5061/dryad.dfn2z353h is verified NON-PUBLIC), so every claim
  carries the summary-qualifier.

SCORING (three levels, never collapsed).
  * E1 Output      -- the scored quantity: gradient SLOPE SIGN + MONOTONICITY vs the Stahl target
                      (negative, monotone-decreasing). A predictor "reproduces Stahl's gradient"
                      iff slope_sign == -1 AND monotone_decreasing. Carries the P(slope<0) bootstrap
                      for the frozen reference (12 odor draws: P=0.00). Reference baselines:
                        - null (flat/zero gradient) -- the floor;
                        - the FROZEN OBRI rule -- FAILS (slope +0.0347), reproducing BV01 EXACTLY.
                          This is the reproducible NEGATIVE, not a pass;
                        - the PL14 decoupled-sign mapping (alpha=+0.25) -- CAN represent the
                          negative monotone gradient, but ONLY by adding an independent axial DOF
                          that is NOT fit to Stahl. Labeled CAPACITY-not-biological-support
                          (PL14 §7.1); explicitly NOT credited as validation.
  * E2 Functional  -- held-out AVERSIVE conditioning (a novel valence; a measurement NOT used to
                      derive the rule): the localized gamma2-gamma3 sign reversal. The frozen rule
                      FAILS here too (a GLOBAL sign flip, not a localized mid-axis reversal) --
                      the BV01 Q4 held-out negative, reproduced.
  * E3 Mechanistic -- `not_evaluable`. Summary-level target (Dryad NON-PUBLIC); no biological
                      mechanism is recovered, and the appetitive<->aversive SIGN is an ENCODED
                      input, not a recovered mechanism. Not scored 0 -- a genuine not_evaluable.

INTEGRITY.
  * Immutability (PRD §11.2): the frozen baseline is IMMUTABLE. The reference gradient / slope are
    carried VERBATIM from the committed BV01 result (experiments/EXP-BV01/results_bv01.json); the
    runner (experiments/EXP-BM-STAHL-GRADIENT/run_stahl_gradient.py) recomputes the frozen path
    LIVE and asserts slope == +0.03471, and this module's constants are asserted equal to the
    committed BV01 JSON by the test. BV01's outcome does NOT change and no frozen-rule file is edited.
  * Leakage (zero-shot): the Stahl target slope/norm (the SCORED quantity) is NEVER placed in the
    public task data -- a candidate predicts the gradient without being handed the answer, and no
    reference baseline is fit to Stahl (frozen params frozen; PL14 alpha NOT selected/fit). Verified
    by `leakage_check`.
  * Version manifest ships (TASK_VERSION + obri_rc.VERSION; emitted by the runner).

Honest scope, carried into every scorecard: this is a MODEL-FAILURE challenge. The headline is the
reproducible negative, NOT a pass. Summary-qualified; synthetic/summary != raw biological
reconstruction; no human->fly transfer.
"""
from __future__ import annotations

import json
import os

import numpy as np

from obri_rc import scoring
from obri_rc.interface import Reconstructor
from obri_rc.task import Task

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
EXP_DIR = os.path.join(ROOT, "experiments", "EXP-BM-STAHL-GRADIENT")
BV01_RESULTS = os.path.join(ROOT, "experiments", "EXP-BV01", "results_bv01.json")
BV01_SUMMARY_TARGET = os.path.join(ROOT, "experiments", "EXP-BV01", "stahl_summary_target.json")

TASK_VERSION = "task-stahl-gradient-0.1.0"
DATASET_VERSION = "stahl2022-summary-encoded-bv01-stahl-target-1 (Dryad doi:10.5061/dryad.dfn2z353h NON-PUBLIC)"

# compartment axis, proximal (pedunculus) -> distal (tip); gamma1 == gamma1pedc in the circuit.
COMPARTMENTS = ["gamma1", "gamma2", "gamma3", "gamma4", "gamma5"]
AXIS_POS = [1, 2, 3, 4, 5]
TOL = 1e-6

# --------------------------------------------------------------------------------------------
# STAHL SUMMARY TARGET -- the LOAD-BEARING content (sign pattern / geometry), carried READ-ONLY
# from the committed experiments/EXP-BV01/stahl_summary_target.json (digitized published summary;
# raw Dryad deposit NON-PUBLIC). The magnitudes carry WIDE uncertainty; the slope sign + the
# localized reversal are the defensible content. This is the SCORED answer -- it is NOT exposed to
# the candidate (see public_training_data / leakage_check).
# --------------------------------------------------------------------------------------------
STAHL_TARGET = {
    "paper": "Stahl et al. 2022, eLife 11:e76712 (PMC8956283); GRAB-ACh CS+:CS- release ratio per MB gamma compartment",
    "fidelity": "summary",
    "source": "summary_encoded (experiments/EXP-BV01/stahl_summary_target.json)",
    "compartments": COMPARTMENTS,
    "axis_pos": AXIS_POS,
    "appetitive": {
        "release_change_sign": [1, 1, 0, -1, -1],
        "release_change_norm": [1.0, 0.5, 0.0, -0.5, -1.0],
        "slope_sign": -1,
        "monotone_decreasing_prox_to_distal": True,
    },
    "aversive": {
        "release_change_sign": [1, -1, -1, -1, -1],
        "reversal_region": ["gamma2", "gamma3"],
    },
    "N": {"appetitive_flies": 27, "aversive_flies": 27, "perturbation_flies": 12},
}

# --------------------------------------------------------------------------------------------
# FROZEN OBRI RULE reference -- carried VERBATIM from committed experiments/EXP-BV01/results_bv01.json
# (zero-shot, no refit). THIS IS THE REPRODUCIBLE NEGATIVE: slope +0.03471 (positive, non-monotone)
# where Stahl requires a negative monotone gradient. The runner asserts the live frozen path still
# produces these; the test asserts these equal the committed BV01 JSON. IMMUTABLE (PRD §11.2).
# --------------------------------------------------------------------------------------------
FROZEN_OBRI_GRADIENT = [0.45413, 0.32079, 0.39119, 0.53112, 0.52251]   # BV01 Q2 model_mean_dg
FROZEN_OBRI_SLOPE = 0.03471                                            # BV01 Q3 model_slope
FROZEN_OBRI_SLOPE_CI95 = [0.02396, 0.05402]                           # BV01 Q3 bootstrap (12 odor draws)
FROZEN_OBRI_P_SLOPE_NEG = 0.0                                          # BV01 Q3 P(slope<0)
FROZEN_OBRI_APPETITIVE_SIGN = [1, 1, 1, 1, 1]                         # BV01 Q1 model_sign
FROZEN_OBRI_AVERSIVE_SIGN = [-1, -1, -1, -1, -1]                      # BV01 Q4 model_aversive_sign
BOUTON_MEDIAN_BY_AXIS = [4.0, 2.0, 4.0, 8.0, 4.0]                     # BV01 non-monotone Shiu-630 medians

FROZEN_ROOT_CAUSE = (
    "contacts->w0 == contacts->Ca CONFLATION (BV01/PL13): baseline_gain_weights derives BOTH the "
    "readout weight w0 = col_normalise(contacts) AND the plasticity-sign Ca scale bouton = "
    "contacts/max from the SAME raw EM contact count. The per-compartment Shiu-630 bouton medians "
    "are NON-MONOTONE along the gamma axis ([4,2,4,8,4], gamma4 strongest), so the sign variable "
    "inherits that non-monotone anatomy and the appetitive gradient cannot come out negative "
    "monotone zero-shot -- for any theta."
)

# --------------------------------------------------------------------------------------------
# PL14 DECOUPLED-SIGN reference (alpha=+0.25) -- carried VERBATIM from EXP-PL14. CAN represent the
# negative monotone gradient, but ONLY by decoupling contacts->Ca from contacts->w0 and ADDING an
# independent axial ramp (alpha NOT fit to Stahl). CAPACITY-not-biological-support (PL14 §7.1):
# it is NOT credited as validation.
# --------------------------------------------------------------------------------------------
PL14_DECOUPLED_GRADIENT = [0.5412, 0.51384, 0.45761, 0.38942, 0.24476]  # PL14 decoupled alpha=+0.25
PL14_DECOUPLED_SLOPE = -0.07173
PL14_DECOUPLED_ALPHA = 0.25


# --------------------------------------------------------------------------------------- helpers
def _slope(xs, ys):
    xs, ys = np.asarray(xs, float), np.asarray(ys, float)
    if len(xs) < 2 or np.allclose(ys, ys[0]):
        return 0.0
    return float(np.polyfit(xs, ys, 1)[0])


def _sign(x, tol=TOL):
    return 1 if x > tol else (-1 if x < -tol else 0)


def _monotone_decreasing(g):
    g = np.asarray(g, float)
    return bool(all(g[i] >= g[i + 1] - 1e-9 for i in range(len(g) - 1)))


def _spearman(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    if np.allclose(a, a[0]) or np.allclose(b, b[0]):
        return 0.0
    ra = np.argsort(np.argsort(a)).astype(float)
    rb = np.argsort(np.argsort(b)).astype(float)
    ra -= ra.mean(); rb -= rb.mean()
    d = np.sqrt((ra * ra).sum() * (rb * rb).sum())
    return float((ra * rb).sum() / d) if d > 0 else 0.0


def _localized_reversal(app_sign, avr_sign, reversal_region):
    """True iff the aversive signs differ from the appetitive signs ONLY inside the reversal
    region (a localized mid-axis reversal), not a global sign flip. Mirrors BV01 Q4."""
    rev_idx = [COMPARTMENTS.index(c) for c in reversal_region if c in COMPARTMENTS]
    if not rev_idx:
        return False
    return bool(all((avr_sign[i] != app_sign[i]) == (i in rev_idx) for i in range(len(COMPARTMENTS))))


def _grade_gradient(grad, target):
    """E1 grade of a predicted appetitive gradient against the Stahl summary target."""
    grad = [float(x) for x in grad]
    slope = _slope(AXIS_POS, grad)
    mono = _monotone_decreasing(grad)
    slope_sign = _sign(slope)
    tgt = target["appetitive"]
    reproduces = bool(slope_sign == tgt["slope_sign"] and mono)
    return {
        "gradient": [round(x, 5) for x in grad],
        "slope": round(slope, 5),
        "slope_sign": slope_sign,
        "monotone_decreasing": mono,
        "spearman_vs_target_norm": round(_spearman(grad, tgt["release_change_norm"]), 3),
        "reproduces_stahl_negative_gradient": reproduces,
    }


# --------------------------------------------------------------------------------------- candidates
class NullGradientReconstructor(Reconstructor):
    """The floor: a flat (zero) gradient -- no cross-compartment structure. Fails (slope 0)."""
    name = "null-flat-gradient"

    def fit(self, observations, metadata):
        pass

    def predict(self, stimulus, dt, perturbation=None):
        return np.zeros(len(np.asarray(stimulus)), float)


class FrozenOBRIReconstructor(Reconstructor):
    """The FROZEN OBRI unified rule (BV01, zero-shot). THE REPRODUCIBLE NEGATIVE: it FAILS to
    reproduce Stahl's negative monotone gradient (slope +0.0347). Returns the committed BV01
    gradient; for perturbation='aversive' it returns the BV01 aversive sign pattern (a global
    flip -- the held-out E2 negative). Submitting this is the honest baseline, NOT a pass."""
    name = "frozen-obri-rule (BV01, zero-shot)"

    def fit(self, observations, metadata):
        pass

    def predict(self, stimulus, dt, perturbation=None):
        if perturbation == "aversive":
            return np.asarray(FROZEN_OBRI_AVERSIVE_SIGN, float)
        return np.asarray(FROZEN_OBRI_GRADIENT, float)


class PL14DecoupledReconstructor(Reconstructor):
    """The PL14 decoupled-sign mapping (alpha=+0.25). CAN represent Stahl's negative monotone
    gradient -- but ONLY by adding an independent axial DOF that is NOT fit to Stahl. This is a
    CAPACITY demonstration (PL14 §7.1), explicitly NOT biological validation. Carried as a labeled
    contrast so 'representable' can never be sold as biological support."""
    name = "pl14-decoupled-sign alpha=+0.25 [CAPACITY, not bio-support]"

    def fit(self, observations, metadata):
        pass

    def predict(self, stimulus, dt, perturbation=None):
        if perturbation == "aversive":
            return None  # out of PL14 scope; E2 for this candidate is not_evaluated
        return np.asarray(PL14_DECOUPLED_GRADIENT, float)


# --------------------------------------------------------------------------------------------- task
class StahlGradientTask(Task):
    """OBRI-RC-STAHL-GRADIENT -- reproduce the independently-confirmed BV01 NEGATIVE as a scored,
    versioned OBRI-RC task. Tier 5 (biological). The headline result is a REAL MODEL FAILURE: the
    frozen OBRI rule does NOT reproduce Stahl 2022's appetitive gamma1->gamma5 gradient (slope
    +0.0347, reproducing BV01 exactly). Summary-qualified; three levels never collapsed; the PL14
    decoupled map is shown as capacity-not-biological-support, NOT credited as validation.
    """

    tier = 5
    title = ("Reproduce the confirmed BV01 negative: the FROZEN OBRI rule FAILS Stahl 2022's "
             "appetitive gamma1->gamma5 ACh-release gradient (summary-level) -- a MODEL-FAILURE challenge")
    modality = ("per-compartment appetitive plasticity gradient across the MB gamma lobe "
                "(gamma1 proximal -> gamma5 distal), scored on slope sign + monotonicity vs the "
                "Stahl SUMMARY target (GRAB-ACh CS+:CS- release ratio)")
    scorable_levels = ("E1", "E2", "E3")

    def __init__(self, task_id="OBRI-RC-STAHL-GRADIENT-001"):
        self.task_id = task_id
        self._target = STAHL_TARGET  # PRIVATE scored answer; never placed in public data

    # -- public interface ----------------------------------------------------
    def public_training_data(self):
        """Public = the task DESCRIPTION + the compartment axis only. The Stahl target gradient
        (slope sign / norm -- the SCORED quantity) is NEVER exposed: a candidate predicts the
        gradient WITHOUT being handed the answer (zero-shot)."""
        obs = {"compartments": list(COMPARTMENTS), "axis_pos": list(AXIS_POS),
               "task": ("predict the per-compartment APPETITIVE ACh-release plasticity gradient "
                        "(a length-5 vector aligned to axis_pos 1..5, proximal gamma1 -> distal "
                        "gamma5). Optionally predict the AVERSIVE gradient via "
                        "predict(axis_pos, dt, perturbation='aversive') for the E2 held-out test."),
               "bouton_median_by_axis": list(BOUTON_MEDIAN_BY_AXIS)}
        meta = {"task_id": self.task_id, "tier": self.tier, "modality": self.modality,
                "scorable_levels": self.scorable_levels, "mechanism_specs": {},
                "reference_type": "measured biological summary (Stahl 2022 ACh-release gradient)",
                "evidence": "held_out_biological_prediction (SUMMARY-LEVEL)",
                "dataset": DATASET_VERSION,
                "scoring_rule": ("reproduce Stahl's gradient iff slope_sign==-1 AND "
                                 "monotone_decreasing (prox->distal)"),
                "status": ("MODEL-FAILURE CHALLENGE -- the FROZEN OBRI rule FAILS (slope +0.0347); "
                           "that reproducible NEGATIVE is the target, NOT a pass"),
                "summary_qualifier": (
                    "Stahl 2022 Dryad deposit (doi:10.5061/dryad.dfn2z353h) verified NON-PUBLIC; "
                    "target is an ENCODED SUMMARY (sign pattern / geometry is load-bearing; "
                    "magnitudes carry wide uncertainty). summary != raw; no human->fly transfer.")}
        return obs, meta

    def leakage_check(self):
        """Integrity (zero-shot, no fitting). The published QUALITATIVE target (negative,
        monotone-decreasing) legitimately IS the scoring rule and may be stated publicly. What
        must NOT happen: (1) the ENCODED per-compartment target VECTOR (the digitized answer a
        candidate could copy) is handed to the candidate; (2) any reference baseline GRADIENT is
        handed in to echo. No reference baseline is fit to Stahl (frozen rule params frozen -- see
        the runner's assert_frozen; PL14 axial alpha swept, NOT selected/fit)."""
        obs, meta = self.public_training_data()
        payload = json.dumps({"obs": obs, "meta": meta})
        tgt = self._target
        for field, vec in (("appetitive.release_change_norm", tgt["appetitive"]["release_change_norm"]),
                           ("appetitive.release_change_sign", tgt["appetitive"]["release_change_sign"]),
                           ("aversive.release_change_sign", tgt["aversive"]["release_change_sign"])):
            if json.dumps(vec) in payload:
                return False, (f"encoded target vector {field}={vec} leaked into public data "
                               "(a candidate could copy the digitized answer)")
        for name, vec in (("frozen_obri", FROZEN_OBRI_GRADIENT), ("pl14_decoupled", PL14_DECOUPLED_GRADIENT)):
            if json.dumps([round(x, 5) for x in vec]) in payload:
                return False, f"{name} reference gradient leaked into public data"
        return True, ("the published qualitative target (negative, monotone-decreasing) is stated "
                      "as the scoring rule, but the ENCODED per-compartment target vector (the "
                      "digitized answer) is NEVER handed to the candidate; no reference baseline is "
                      "fit to Stahl (frozen rule params frozen; PL14 axial alpha swept, NOT fit) -- "
                      "zero-shot")

    # -- scoring -------------------------------------------------------------
    def _frozen_reference_e1(self):
        """The FROZEN OBRI rule E1 row -- THE REPRODUCIBLE NEGATIVE (carried verbatim from BV01)."""
        row = _grade_gradient(FROZEN_OBRI_GRADIENT, self._target)
        row.update({
            "reproduces_bv01_committed_negative": True,
            "bv01_committed_slope": FROZEN_OBRI_SLOPE,
            "slope_bootstrap_ci95": FROZEN_OBRI_SLOPE_CI95,
            "p_slope_negative": FROZEN_OBRI_P_SLOPE_NEG,
            "why_it_fails": FROZEN_ROOT_CAUSE,
            "status": ("MODEL FAILURE -- this is the reproducible NEGATIVE target, NOT a pass. The "
                       "frozen rule's slope is POSITIVE / non-monotone where Stahl requires a "
                       "NEGATIVE monotone gradient; bootstrap over 12 odor draws P(slope<0)=0.00."),
            "immutable": "PRD §11.2 -- frozen baseline; BV01's outcome does not change",
        })
        return row

    def _pl14_reference_e1(self):
        """The PL14 decoupled-sign E1 row -- CAN represent the gradient, but CAPACITY-only."""
        row = _grade_gradient(PL14_DECOUPLED_GRADIENT, self._target)
        row.update({
            "alpha": PL14_DECOUPLED_ALPHA,
            "capacity_not_biological_support": True,
            "credited_as_validation": False,
            "note": ("Represents Stahl's negative monotone gradient ONLY by DECOUPLING contacts->Ca "
                     "from contacts->w0 and ADDING an independent axial ramp (alpha=+0.25, NOT fit "
                     "to Stahl). Per PL14 §7.1 this is a CAPACITY demonstration, explicitly NOT "
                     "biological validation -- it still needs the Davidson per-bouton datum to "
                     "adjudicate. Shown as a labeled contrast; NOT credited as a pass."),
        })
        return row

    def _candidate_e2(self, candidate):
        """E2 held-out: does the candidate reproduce the AVERSIVE localized gamma2-gamma3 reversal?"""
        try:
            avr = candidate.predict(np.asarray(AXIS_POS, float), 1.0, perturbation="aversive")
        except TypeError:
            avr = None
        if avr is None:
            return {"candidate": "not_provided (candidate submitted no aversive prediction)"}
        avr = np.asarray(avr, float)
        app = candidate.predict(np.asarray(AXIS_POS, float), 1.0)
        app_sign = [_sign(x) for x in np.asarray(app, float)]
        avr_sign = [_sign(x) for x in avr]
        return {
            "candidate_appetitive_sign": app_sign,
            "candidate_aversive_sign": avr_sign,
            "produces_localized_reversal": _localized_reversal(
                app_sign, avr_sign, self._target["aversive"]["reversal_region"]),
        }

    def evaluate(self, candidate) -> dict:
        obs, meta = self.public_training_data()
        candidate.fit(obs, meta)

        # --- the submitted candidate (predicts the gradient zero-shot, no target handed in) ---
        cand_grad = candidate.predict(np.asarray(AXIS_POS, float), 1.0)
        cand_e1 = _grade_gradient(cand_grad, self._target)

        # --- E1: scored quantity + the reference baselines (null / frozen FAIL / PL14 capacity) ---
        null_e1 = _grade_gradient(np.zeros(len(AXIS_POS)), self._target)
        e1 = {
            "scored_quantity": ("appetitive gamma1->gamma5 plasticity gradient: SLOPE SIGN + "
                                "MONOTONICITY vs the Stahl SUMMARY target (negative, "
                                "monotone-decreasing)"),
            "stahl_target": {
                "slope_sign": self._target["appetitive"]["slope_sign"],
                "monotone_decreasing": self._target["appetitive"]["monotone_decreasing_prox_to_distal"],
                "fidelity": self._target["fidelity"],
                "note": ("sign pattern / geometry is load-bearing; magnitudes carry wide "
                         "uncertainty (summary-level). The target is the SCORED answer -- not "
                         "exposed to the candidate (zero-shot)."),
            },
            "candidate": cand_e1,
            "reference_baselines": {
                "null_flat_gradient": null_e1,
                "frozen_obri_rule": self._frozen_reference_e1(),
                "pl14_decoupled_sign": self._pl14_reference_e1(),
            },
            "decision_rule": ("a predictor reproduces Stahl's gradient IFF slope_sign == -1 AND "
                              "monotone_decreasing (prox->distal)"),
            "headline": (
                "MODEL-FAILURE challenge: the FROZEN OBRI rule FAILS -- slope +0.0347 (positive, "
                "non-monotone) where Stahl requires a NEGATIVE monotone gradient, reproducing BV01 "
                "EXACTLY (P(slope<0)=0.00). That reproducible NEGATIVE is the target, NOT a pass. "
                "The PL14 decoupled map CAN represent the gradient but only as capacity (added "
                "axial DOF, NOT fit) -- NOT biological validation."),
        }

        # --- E2 functional: held-out aversive localized reversal (the BV01 Q4 negative) ---
        frozen_app = FROZEN_OBRI_APPETITIVE_SIGN
        frozen_avr = FROZEN_OBRI_AVERSIVE_SIGN
        e2 = {
            "condition": ("held-out AVERSIVE conditioning (novel valence; a measurement NOT used to "
                          "derive the rule): the Stahl localized gamma2-gamma3 sign reversal"),
            "target_aversive_sign": self._target["aversive"]["release_change_sign"],
            "reversal_region": self._target["aversive"]["reversal_region"],
            "reference_baselines": {
                "frozen_obri_rule": {
                    "appetitive_sign": frozen_app, "aversive_sign": frozen_avr,
                    "produces_localized_reversal": _localized_reversal(
                        frozen_app, frozen_avr, self._target["aversive"]["reversal_region"]),
                    "note": ("HELD-OUT NEGATIVE (BV01 Q4, reproduced): uniform aversive conditioning "
                             "GLOBALLY flips the sign in every compartment (encoded rec=-1), it does "
                             "NOT produce a localized mid-axis reversal -- same root cause as E1."),
                },
                "pl14_decoupled_sign": {scoring.NOT_EVALUABLE:
                                        "aversive localized reversal is out of PL14 scope (appetitive-only)"},
            },
            "candidate": self._candidate_e2(candidate),
        }

        # --- E3 mechanistic: not_evaluable (summary-level; sign is ENCODED, not recovered) ---
        e3 = {scoring.NOT_EVALUABLE:
              ("summary-level target (Stahl Dryad deposit NON-PUBLIC); no biological mechanism is "
               "recovered. The appetitive<->aversive SIGN is an ENCODED input (receptor hook), not "
               "a recovered mechanism. e3_biological = not_evaluable, NOT 0.")}

        ok, leak = self.leakage_check()
        return scoring.profile(
            e1, e2, e3,
            extra={"task_id": self.task_id, "tier": self.tier,
                   "task_version": TASK_VERSION, "dataset_version": DATASET_VERSION,
                   "candidate": getattr(candidate, "name", "unnamed"),
                   "evidence": "held_out_biological_prediction (SUMMARY-LEVEL)",
                   "status": ("MODEL-FAILURE CHALLENGE -- the FROZEN OBRI rule reproduces the "
                              "independently-confirmed BV01 negative (slope +0.0347); the headline "
                              "is the reproducible failure, NOT a pass"),
                   "frozen_baseline_fails_and_reproduces_bv01": True,
                   "frozen_baseline_committed_slope": FROZEN_OBRI_SLOPE,
                   "frozen_baseline_immutable": "PRD §11.2 -- reused READ-ONLY; BV01 outcome unchanged",
                   "root_cause": FROZEN_ROOT_CAUSE,
                   "encoded_vs_predicted": {
                       "encoded_biological_input": ["appetitive<->aversive SIGN per compartment "
                                                    "(receptor hook) -- NOT credited"],
                       "genuinely_tested": ["cross-compartment GEOMETRY within one valence (the "
                                            "gradient slope/monotonicity); the aversive gamma2-"
                                            "gamma3 reversal LOCATION (E2)"],
                   },
                   "pl14_contrast": ("the PL14 decoupled-sign map CAN represent the negative monotone "
                                     "gradient, but only by adding an independent axial DOF (NOT fit "
                                     "to Stahl) -- CAPACITY, not biological support (PL14 §7.1); NOT "
                                     "credited as validation"),
                   "summary_qualifier": (
                       "Stahl 2022 Dryad deposit NON-PUBLIC; target is an ENCODED SUMMARY (sign "
                       "pattern / geometry load-bearing; magnitudes wide uncertainty). summary != "
                       "raw biological reconstruction; no human->fly transfer."),
                   "independent_review": ("BV01 independently reviewed (docs/research/BV01_REVIEW.md): "
                                          "CONFIRMED -- the negative is real, reproduces byte-for-byte, "
                                          "corroborated by PL07's independent path"),
                   "version_manifest": {"benchmark": None, "task": TASK_VERSION,
                                        "dataset": DATASET_VERSION,
                                        "note": "full manifest emitted by the runner"},
                   "leakage_check": {"passed": ok, "detail": leak},
                   "scope": ("a reproduce-the-negative MODEL-FAILURE challenge; honest open "
                             "integrity-first benchmark, NOT a passing OBRI result")})
