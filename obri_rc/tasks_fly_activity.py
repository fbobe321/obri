"""OBRI-RC fly held-out ACTIVITY-prediction family (PRD v2.2 Track E; EXP-BM-FLY-ACTIVITY).

`OBRI-RC-FLY-ACTIVITY` packages the hard-won NEWDATA01/NEWDATA02 methodological lesson as a
reproducible, versioned OBRI-RC task:

    A reconstruction of a neural generating system must beat the TRIVIAL baselines
    (the raw cue, a low-pass of the cue) -- not merely connectivity-scrambled nulls.

The task: predict held-out EPG compass-bump phase theta(t) from the visual cue azimuth
phi(t) on DANDI 000289 (Wilson lab; CC-BY-4.0; streamed only), within-fly leave-out. It is
an HONEST OPEN / UNSOLVED challenge: OBRI's current connectome models (the EXP-NEWDATA01
feedforward map and the EXP-NEWDATA02 recurrent ring attractor, both derived from the FlyWire
central-complex connectome with ZERO parameters fit to the calcium) clear the connectivity-
scrambled and drive-blind nulls but do NOT beat the raw cue or a generic low-pass of the cue.
The task encodes that failure as a scoring RULE, so "beats the connectivity null" can never be
sold as success. (BV01 precedent: a benchmark may honestly encode a negative result.)

The baseline LADDER, in order of stringency (held-out MAE, lower is better):
    drive-blind  <  connectivity-scrambled  <  RAW-CUE  <  LOW-PASS-CUE
A candidate earns `held_out_biological_prediction` credit ONLY if it beats the RAW-CUE AND the
LOW-PASS baselines (paired across flies, bootstrap CI excluding 0) -- not just the scrambled
null. This is the NEWDATA01/02 lesson made into a scoring rule.

Three levels, never collapsed:
  * E1 Output      -- held-out bump-phase MAE vs the full baseline ladder (within-fly 2-fold:
                      a global offset+handedness calibrated on train frames, granted IDENTICALLY
                      to every predictor; scored on disjoint held-out frames).
  * E2 Functional  -- cue-poor epochs (fast cue rotation / jumps), where instantaneous cue
                      mispredicts the bump and DYNAMICS matter. A generic low-pass beats the
                      instantaneous raw cue here (the real, pre-registered dynamics effect) --
                      but the connectome recurrence does not (NEWDATA02).
  * E3 Mechanistic -- `not_evaluable`. No biological mechanism is recovered: the bump<->cue
                      offset is set anew each session by PLASTIC ER->EPG synapses (Fisher et al.
                      2019), so connectivity/mechanism is NOT identifiable from this observable.
                      Not scored 0 -- it is a genuine not_evaluable.

ACROSS-FLY variant: declared BIOLOGICALLY ILL-POSED (a documented not_evaluable, NOT a hidden
failure). The public PB-midline ROI frame is not co-registered across flies AND the bump<->cue
offset is per-fly plastic (verified from the authors' own analysis code, CX_DATA_DISCOVERY.md),
so a fixed connectome map cannot predict absolute cue-azimuth->bump-phase across individuals
even with perfect registration. The within-fly test is the correct ceiling.

HONEST SCOPE (carried into every scorecard):
  * CURRENTLY UNSOLVED by OBRI's connectome models -- an open challenge, NOT a passing result.
  * Diagnosed reason (NEWDATA02): DRIVE-LIMITED -- the connectome ER->EPG routing is a
    ~15-17 deg noisier cue encoder than the raw cue (the topographic ER-anchor assumption;
    the public data lack ER visual receptive fields). Recurrence cannot recover a drive-limited
    signal; scrambled recurrence ties the real connectome -> ring topology adds no predictive
    value here. A win could be manufactured only by fitting the ER->azimuth map to the calcium,
    which was declined (circuitry-not-params).
  * R2-R3 cell-class, DIFFERENT individual than the connectome (never R4). Visual -> central
    complex, NOT mushroom-body plasticity. Stream-only; no raw committed.

Integrity: the candidate sees ONLY the cue phi(t). The measured bump phase theta(t) -- both the
train-calibration frames and the held-out frames -- is PRIVATE; only a single global
(offset, sign) is fit, on train frames, by the evaluator, identically for every predictor. The
connectome reference predictions ff/rec/scr are precomputed FIXED forward-model outputs (no
calcium fit) and carry no measured phase. Verified by `leakage_check`.
"""
from __future__ import annotations

import os

import numpy as np

from obri_rc import scoring
from obri_rc.interface import Reconstructor
from obri_rc.task import Task

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_FIXTURE = os.path.join(ROOT, "experiments", "EXP-BM-FLY-ACTIVITY", "fly_activity_prep.npz")

RATE_HZ = 9.18               # 000289 imaging rate
HARMONIC_K = 2               # cue-blind dominant PB-midline spatial harmonic (NEWDATA01)
TAU_LOWPASS_S = 0.8          # LOFO-selected integration/low-pass time constant (NEWDATA02)
V_HI_RAD_S = 1.5             # cue-poor: |cue angular velocity| above this (fast rotation)
V_LO_RAD_S = 0.5             # cue-rich (registration) threshold, disjoint from cue-poor
JUMP_RAD = np.deg2rad(30.0)  # post-jump teleport threshold (per frame)
JUMP_WIN = 5                 # frames flagged cue-poor after a jump
N_BOOT = 2000
MIN_FINITE = 20              # minimum finite paired frames for a within-fly fold
MIN_TEST = 5                 # minimum held-out frames scored in a fold (cue-poor can be sparse)


# --------------------------------------------------------------------------- circular helpers
def _wrap(a):
    return np.angle(np.exp(1j * np.asarray(a, float)))


def circ_mae_deg(a, b):
    return float(np.mean(np.abs(_wrap(np.asarray(a, float) - np.asarray(b, float)))) * 180.0 / np.pi)


def circ_corr(a, b):
    """Jammalamadaka circular correlation coefficient (offset-invariant)."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    am = np.angle(np.mean(np.exp(1j * a))); bm = np.angle(np.mean(np.exp(1j * b)))
    sa = np.sin(a - am); sb = np.sin(b - bm)
    return float(np.sum(sa * sb) / (np.sqrt(np.sum(sa ** 2) * np.sum(sb ** 2)) + 1e-12))


def calibrate(pred_train, meas_train):
    """Best global (offset, sign) over pooled train frames; gain fixed = 1. The ONLY free
    quantities, granted identically to every predictor (NEWDATA01 §3b / forward_model)."""
    best = None
    for s in (1.0, -1.0):
        off = np.angle(np.mean(np.exp(1j * (meas_train - s * pred_train))))
        e = circ_mae_deg(s * pred_train + off, meas_train)
        if best is None or e < best[0]:
            best = (e, s, off)
    return best[1], best[2]


def lowpass_cue(phi, tau_s=TAU_LOWPASS_S, rate=RATE_HZ):
    """Circular exponential low-pass of the cue (generic smoothing; NO connectome).
    tau<=0 -> raw cue. a = 1 - exp(-dt/tau), dt = 1/rate (NEWDATA02 lowpass_cue)."""
    phi = np.asarray(phi, float)
    if tau_s is None or tau_s <= 0:
        return np.where(np.isfinite(phi), phi, np.nan)
    a = 1.0 - np.exp(-(1.0 / rate) / float(tau_s))
    z = None
    out = np.full(len(phi), np.nan)
    for t in range(len(phi)):
        if np.isfinite(phi[t]):
            e = np.exp(1j * phi[t])
            z = e if z is None else (1 - a) * z + a * e
        if z is not None:
            out[t] = np.angle(z)
    return out


def cue_velocity(phi, rate=RATE_HZ):
    """Instantaneous |d phi / dt| (rad/s), circularly, NaN-safe (EPG-blind kinematics)."""
    phi = np.asarray(phi, float)
    v = np.full(len(phi), np.nan)
    d = _wrap(np.diff(phi)) * rate
    v[1:] = np.abs(d)
    return v


def cue_poor_mask(phi, rate=RATE_HZ):
    """Pre-committed EPG-blind cue-poor frames (NEWDATA02): FAST (|v|>V_HI) union post-JUMP
    (JUMP_WIN frames after a >JUMP_RAD/frame teleport)."""
    phi = np.asarray(phi, float)
    v = cue_velocity(phi, rate)
    mask = np.nan_to_num(v, nan=0.0) > V_HI_RAD_S
    jumps = np.where(np.abs(_wrap(np.diff(phi))) > JUMP_RAD)[0]
    for j in jumps:
        mask[j + 1:min(len(mask), j + 1 + JUMP_WIN)] = True
    return mask


def within_fly_2fold(pred, meas, test_mask=None):
    """Per-fly held-out score with a per-fly global (offset, sign) absorbing the unregistered
    PB-midline frame. Calibrate on odd frames -> test even, and vice versa; average. Returns
    (held-out MAE deg, circular corr, n_scored). Optional `test_mask` restricts the SCORED
    (held-out) frames (e.g. cue-poor), while calibration still uses all train frames."""
    pred = np.asarray(pred, float); meas = np.asarray(meas, float)
    m = np.isfinite(pred) & np.isfinite(meas)
    idx = np.where(m)[0]
    if len(idx) < MIN_FINITE:
        return np.nan, np.nan, 0
    folds = [(idx[0::2], idx[1::2]), (idx[1::2], idx[0::2])]
    maes, P, M = [], [], []
    for tr, te in folds:
        if test_mask is not None:
            te = te[test_mask[te]]
        if len(te) < MIN_TEST:
            continue
        s, off = calibrate(pred[tr], meas[tr])
        aligned = s * pred[te] + off
        maes.append(circ_mae_deg(aligned, meas[te]))
        P.append(aligned); M.append(meas[te])
    if not maes:
        return np.nan, np.nan, 0
    return (float(np.mean(maes)), circ_corr(np.concatenate(P), np.concatenate(M)),
            int(sum(len(p) for p in P)))


def _boot_mean_ci(vals, n=N_BOOT, seed=0):
    v = np.asarray([x for x in vals if np.isfinite(x)], float)
    if len(v) == 0:
        return {"n": 0, "mean": None, "ci95": None}
    rng = np.random.default_rng(seed)
    bs = [v[rng.integers(0, len(v), len(v))].mean() for _ in range(n)]
    return {"n": int(len(v)), "mean": round(float(v.mean()), 2),
            "ci95": [round(float(np.percentile(bs, 2.5)), 2),
                     round(float(np.percentile(bs, 97.5)), 2)]}


def _boot_paired_gap(base, cand, n=N_BOOT, seed=0):
    """Paired per-fly MAE gap (baseline - candidate); gap>0 => candidate better. `beats` is
    True only if the whole 95% bootstrap CI excludes 0 on the candidate-better side."""
    b = np.asarray(base, float); c = np.asarray(cand, float)
    m = np.isfinite(b) & np.isfinite(c)
    d = b[m] - c[m]
    if len(d) == 0:
        return {"n": 0, "mean": None, "ci95": None, "candidate_better": None}
    rng = np.random.default_rng(seed)
    bs = [d[rng.integers(0, len(d), len(d))].mean() for _ in range(n)]
    lo, hi = float(np.percentile(bs, 2.5)), float(np.percentile(bs, 97.5))
    return {"n": int(len(d)), "mean": round(float(d.mean()), 2),
            "ci95": [round(lo, 2), round(hi, 2)],
            "candidate_better": bool(lo > 0.0)}


# --------------------------------------------------------------------------- candidates
class NullActivityReconstructor(Reconstructor):
    """Drive-blind floor: a constant bump phase (no cue dependence). The bottom ladder rung."""
    name = "drive-blind-null"

    def fit(self, observations, metadata):
        pass

    def predict(self, stimulus, dt, perturbation=None):
        return np.zeros(len(np.asarray(stimulus)), float)


class RawCueReconstructor(Reconstructor):
    """TRIVIAL baseline #1: the raw (instantaneous) cue as the bump-phase prediction. The
    thing a connectome reconstruction MUST beat. Reproduces only the instantaneous cue->bump
    transform (what a feedforward map already contains)."""
    name = "raw-cue"

    def fit(self, observations, metadata):
        pass

    def predict(self, stimulus, dt, perturbation=None):
        phi = np.asarray(stimulus, float)
        return np.where(np.isfinite(phi), phi, np.nan)


class LowpassCueReconstructor(Reconstructor):
    """TRIVIAL baseline #2: a generic circular low-pass of the cue (inertia / indicator
    kinetics; NO connectome). On cue-poor epochs it beats the instantaneous raw cue -- the
    real dynamics effect. A connectome model must beat THIS too, not just the raw cue."""

    def __init__(self, tau_s=TAU_LOWPASS_S):
        self.tau_s = tau_s
        self.name = "low-pass-cue"

    def fit(self, observations, metadata):
        self.rate = metadata.get("rate_hz", RATE_HZ)

    def predict(self, stimulus, dt, perturbation=None):
        return lowpass_cue(stimulus, self.tau_s, getattr(self, "rate", RATE_HZ))


# --------------------------------------------------------------------------- task
class FlyActivityPredictionTask(Task):
    """OBRI-RC-FLY-ACTIVITY -- held-out EPG bump-phase prediction from the visual cue
    (DANDI 000289), scored against the trivial-baseline LADDER. An honest OPEN / UNSOLVED
    challenge: OBRI's connectome models currently FAIL to beat the raw cue and the low-pass.

    Tier 5 (biological). Public: per-fly cue phi(t) + train/held-out frame masks + the
    forward-model note. Private: measured bump phase theta(t) (train-calibration AND held-out
    frames) + the connectome reference predictions. E1 = held-out MAE vs the ladder; E2 =
    cue-poor epochs (dynamics); E3 = not_evaluable (no mechanism recovered). Across-fly =
    not_evaluable (biologically ill-posed). Qualified; CURRENTLY UNSOLVED.
    """

    tier = 5
    title = ("Held-out EPG compass-bump phase prediction from the visual cue, scored against "
             "the trivial-baseline ladder (DANDI 000289) -- an OPEN / UNSOLVED challenge")
    modality = ("visual-cue azimuth phi(t) -> measured EPG bump phase (k=2 PB-midline spatial "
                "harmonic), within-fly held-out (per-fly global offset+handedness only)")
    scorable_levels = ("E1", "E2", "E3")

    # frozen full-cohort reference ladders (EXP-NEWDATA01/02 results.json; bootstrap over the
    # full fly cohort). Carried verbatim for the authoritative CIs; the committed slice (n<=8)
    # is a self-contained DEMONSTRATION that reproduces the same ordering.
    REFERENCE_FULL_COHORT = {
        "within_fly_all_frames (EXP-NEWDATA01, n=30)": {
            "real_connectome_feedforward_mae_deg": [70.2, [66.1, 74.0]],
            "raw_cue_mae_deg": [58.1, [50.3, 65.0]],
            "scrambled_ER_mae_deg": [77.7, [74.4, 80.5]],
            "connectome_beats_raw_cue": False,
            "paired_raw_minus_real_mae_deg": [-12.2, [-17.4, -7.5]],
        },
        "cue_poor_epochs (EXP-NEWDATA02, n=14)": {
            "real_recurrent_mae_deg": [84.2, [78.2, 90.6]],
            "feedforward_only_mae_deg": [84.3, [79.5, 89.8]],
            "scrambled_recurrence_mae_deg": [84.9, [79.5, 90.9]],
            "raw_cue_mae_deg": [67.2, [56.9, 76.8]],
            "lowpass_cue_mae_deg": [60.4, [48.3, 71.7]],
            "drive_blind_mae_deg": [89.6, [82.7, 96.2]],
            "connectome_beats_raw_cue": False,
            "connectome_beats_lowpass": False,
            "paired_raw_minus_real_mae_deg": [-16.9, [-27.3, -6.6]],
            "paired_lowpass_minus_real_mae_deg": [-23.8, [-35.3, -11.9]],
        },
    }

    def __init__(self, task_id="OBRI-RC-FLY-ACTIVITY-001", fixture_path=DEFAULT_FIXTURE):
        self.task_id = task_id
        if not os.path.exists(fixture_path):
            raise RuntimeError(
                f"derived fixture not found: {fixture_path}\n"
                f"run: experiments/EXP-BM-FLY-ACTIVITY/prep_fixture.py "
                f"(reuses the EXP-NEWDATA01 ROI+cue cache; streams bounded slices only if absent).")
        z = np.load(fixture_path)
        self._subs = sorted(set(k.split("__")[0] for k in z.keys()))
        self._phi = {s: z[f"{s}__phi"].astype(float) for s in self._subs}
        self._theta = {s: z[f"{s}__theta"].astype(float) for s in self._subs}       # PRIVATE
        self._ff = {s: z[f"{s}__ff"].astype(float) for s in self._subs}             # reference
        self._rec = {s: z[f"{s}__rec"].astype(float) for s in self._subs}           # reference
        self._scr = {s: z[f"{s}__scr"].astype(float) for s in self._subs}           # null
        self._dataset = ("DANDI 000289 (Basnak/Wilson lab, EPG ring attractor; CC-BY-4.0); "
                         f"streamed only; committed slice n={len(self._subs)} signal-bearing flies")

    # -- public interface ----------------------------------------------------
    def public_training_data(self):
        """Public = per-fly cue only (+ frame masks + forward-model note). The measured bump
        phase theta(t) is NEVER exposed -- only a single global (offset, sign) is fit, on train
        frames, by the EVALUATOR, identically for every predictor (no per-sample answer leaks)."""
        obs = {"flies": {s: {"cue": self._phi[s].copy()} for s in self._subs},
               "rate_hz": RATE_HZ, "harmonic_k": HARMONIC_K,
               "forward_model": {
                   "target": "EPG bump phase = angle of the k=2 PB-midline spatial Fourier harmonic",
                   "registration": ("a single global circular offset + handedness, calibrated on "
                                    "train frames by the evaluator, granted identically to all"),
                   "note": "candidate sees ONLY the cue; it predicts phase up to the global offset/sign"}}
        meta = {"task_id": self.task_id, "tier": self.tier, "modality": self.modality,
                "scorable_levels": self.scorable_levels, "rate_hz": RATE_HZ,
                "mechanism_specs": {}, "reference_type": "measured biological activity (bump phase)",
                "evidence": "held_out_biological_prediction",
                "dataset": self._dataset,
                "scoring_rule": ("beat the TRIVIAL baselines (raw-cue AND low-pass), not just the "
                                 "connectivity-scrambled null, to earn held_out_biological_prediction"),
                "status": "OPEN / UNSOLVED by OBRI connectome models (honest open challenge)",
                "qualification": ("within-fly held-out; biological != synthetic ground truth; R2-R3 "
                                  "cell-class, different individual than the connectome"),
                "across_fly": "declared not_evaluable (biologically ill-posed; per-fly plastic offset)"}
        return obs, meta

    def leakage_check(self):
        """Integrity: (1) the private measured bump phase theta(t) -- train or held-out -- never
        appears in the public payload (no cue-answer leakage into the drive); (2) the connectome
        reference drive (ff) carries no measured phase (ff != theta); (3) a candidate receives
        only the cue (public obs exposes no 'theta'/'bump' key)."""
        obs, meta = self.public_training_data()
        for s, d in obs["flies"].items():
            if set(d.keys()) != {"cue"}:
                return False, f"public fly {s} exposes keys beyond the cue: {set(d.keys())}"
            if not np.allclose(np.nan_to_num(d["cue"]), np.nan_to_num(self._phi[s]), atol=1e-6):
                return False, f"public cue for {s} altered"
            # measured theta must not appear verbatim anywhere in the public fly payload
            for v in d.values():
                if (np.asarray(v).shape == self._theta[s].shape
                        and np.allclose(np.nan_to_num(v), np.nan_to_num(self._theta[s]), atol=1e-3)):
                    return False, f"measured bump phase for {s} leaked into public data"
        # the connectome drive is a FIXED forward-model output, not the measured answer
        for s in self._subs:
            m = np.isfinite(self._ff[s]) & np.isfinite(self._theta[s])
            if m.sum() > MIN_FINITE and circ_mae_deg(self._ff[s][m], self._theta[s][m]) < 5.0:
                return False, f"connectome drive for {s} suspiciously equals the measured phase"
        import json
        if "theta" in json.dumps({k: str(v) for k, v in meta.items()}).lower():
            return False, "metadata references the measured bump phase"
        return True, ("no measured-phase leakage into public data; candidate sees only the cue; "
                      "global (offset,sign) fit on train frames by the evaluator for all predictors")

    # -- scoring -------------------------------------------------------------
    def _score_predictor(self, pred_of_fly):
        """Score a predictor across flies: per-fly within-fly held-out MAE + circ corr (all
        frames) and the cue-poor-epoch MAE. `pred_of_fly(sub) -> phase array` aligned to the
        fly's frames. Returns per-fly values + bootstrap aggregates."""
        mae, cc, maep = {}, {}, {}
        for s in self._subs:
            pred = np.asarray(pred_of_fly(s), float)
            meas = self._theta[s]
            m, c, _ = within_fly_2fold(pred, meas)
            mp, _, _ = within_fly_2fold(pred, meas, test_mask=cue_poor_mask(self._phi[s]))
            mae[s], cc[s], maep[s] = m, c, mp
        return {"per_fly_mae_deg": {k: (round(v, 2) if np.isfinite(v) else None) for k, v in mae.items()},
                "all_frames": _boot_mean_ci(list(mae.values())),
                "circ_corr_mean": round(float(np.nanmean(list(cc.values()))), 3),
                "cue_poor": _boot_mean_ci(list(maep.values())),
                "_mae_vec": mae, "_maep_vec": maep}

    def evaluate(self, candidate) -> dict:
        obs, meta = self.public_training_data()
        candidate.fit(obs, meta)

        # --- the baseline LADDER (lowest rung -> highest bar), scored uniformly ---
        ladder_predictors = {
            "drive_blind": lambda s: np.zeros_like(self._phi[s]),
            "connectivity_scrambled": lambda s: self._scr[s],
            "connectome_feedforward": lambda s: self._ff[s],      # EXP-NEWDATA01 reference model
            "connectome_recurrent": lambda s: self._rec[s],       # EXP-NEWDATA02 reference model
            "raw_cue": lambda s: np.where(np.isfinite(self._phi[s]), self._phi[s], np.nan),
            "lowpass_cue": lambda s: lowpass_cue(self._phi[s]),
        }
        ladder = {name: self._score_predictor(fn) for name, fn in ladder_predictors.items()}

        # --- the submitted candidate (sees only the cue) ---
        cand = self._score_predictor(lambda s: candidate.predict(self._phi[s], 1.0 / RATE_HZ))

        # --- decision rule: beat raw-cue AND low-pass (paired, CI excludes 0) ---
        raw_gap = _boot_paired_gap([ladder["raw_cue"]["_mae_vec"][s] for s in self._subs],
                                   [cand["_mae_vec"][s] for s in self._subs])
        lp_gap = _boot_paired_gap([ladder["lowpass_cue"]["_mae_vec"][s] for s in self._subs],
                                  [cand["_mae_vec"][s] for s in self._subs])
        scr_gap = _boot_paired_gap([ladder["connectivity_scrambled"]["_mae_vec"][s] for s in self._subs],
                                   [cand["_mae_vec"][s] for s in self._subs])
        candidate_passes = bool(raw_gap["candidate_better"] and lp_gap["candidate_better"])

        # does the connectome reference clear the bar? (the headline open-challenge verdict)
        def _ref_beats(ref_name):
            rvec = [ladder[ref_name]["_mae_vec"][s] for s in self._subs]
            vs_raw = _boot_paired_gap([ladder["raw_cue"]["_mae_vec"][s] for s in self._subs], rvec)
            vs_lp = _boot_paired_gap([ladder["lowpass_cue"]["_mae_vec"][s] for s in self._subs], rvec)
            return bool(vs_raw["candidate_better"] and vs_lp["candidate_better"])
        connectome_solved = _ref_beats("connectome_feedforward") or _ref_beats("connectome_recurrent")

        def _ladder_row(name):
            d = ladder[name]
            return {"all_frames_mae_deg": d["all_frames"], "cue_poor_mae_deg": d["cue_poor"],
                    "circ_corr_mean": d["circ_corr_mean"]}

        e1 = {
            "candidate_mae_deg": cand["all_frames"],
            "candidate_circ_corr_mean": cand["circ_corr_mean"],
            "baseline_ladder": {name: _ladder_row(name) for name in ladder_predictors},
            "decision_rule": "candidate must beat raw-cue AND low-pass (paired bootstrap CI excludes 0)",
            "candidate_vs_raw_cue": raw_gap,
            "candidate_vs_lowpass": lp_gap,
            "candidate_vs_scrambled": scr_gap,
            "candidate_earns_held_out_biological_prediction": candidate_passes,
            "note": ("beating the connectivity-scrambled null alone is NOT sufficient -- the "
                     "NEWDATA01/02 lesson encoded as a rule"),
        }

        e2 = {
            "condition": "cue-poor epochs (|cue velocity|>1.5 rad/s or post-jump) -- where dynamics matter",
            "candidate_mae_deg": cand["cue_poor"],
            "raw_cue_mae_deg": ladder["raw_cue"]["cue_poor"],
            "lowpass_cue_mae_deg": ladder["lowpass_cue"]["cue_poor"],
            "connectome_recurrent_mae_deg": ladder["connectome_recurrent"]["cue_poor"],
            "note": ("a generic low-pass beats the instantaneous raw cue here (the real dynamics "
                     "effect, NEWDATA02); the connectome recurrence does not -- the predictive "
                     "dynamics are generic inertia/indicator kinetics, NOT the ring attractor"),
        }

        e3 = {scoring.NOT_EVALUABLE:
              ("no biological mechanism is recovered from this observable. The bump<->cue offset "
               "is set anew each session by PLASTIC ER->EPG synapses (Fisher et al. 2019), so "
               "connectivity/mechanism is NOT identifiable here -- a genuine not_evaluable, not 0.")}

        across_fly = {scoring.NOT_EVALUABLE:
                      ("BIOLOGICALLY ILL-POSED. The public PB-midline ROI frame is not co-registered "
                       "across flies AND the bump<->cue offset is per-fly plastic (verified from the "
                       "authors' analysis code, CX_DATA_DISCOVERY.md), so a fixed connectome map "
                       "cannot predict absolute cue-azimuth->bump-phase across individuals even with "
                       "perfect registration. Documented not_evaluable, NOT a hidden failure; the "
                       "within-fly test is the correct ceiling.")}

        ok, leak = self.leakage_check()
        return scoring.profile(
            e1, e2, e3,
            extra={"task_id": self.task_id, "tier": self.tier,
                   "candidate": getattr(candidate, "name", "unnamed"),
                   "dataset": self._dataset, "n_flies": len(self._subs),
                   "evidence": "held_out_biological_prediction",
                   "status": ("OPEN / UNSOLVED -- OBRI's connectome models (feedforward NEWDATA01, "
                              "recurrent NEWDATA02) do NOT beat the raw-cue/low-pass baselines"),
                   "connectome_beats_trivial_baselines": connectome_solved,
                   "diagnosed_reason": ("DRIVE-LIMITED: the connectome ER->EPG routing is a ~15-17 deg "
                                        "noisier cue encoder than the raw cue (topographic ER-anchor "
                                        "assumption; needs ER visual receptive fields). Recurrence "
                                        "cannot recover a drive-limited signal; scrambled ties real."),
                   "across_fly_variant": across_fly,
                   "reference_results_full_cohort": self.REFERENCE_FULL_COHORT,
                   "qualification": ("within-fly held-out; biological != synthetic ground truth; "
                                     "R2-R3 cell-class, different individual than the connectome; "
                                     "visual->central complex, not MB plasticity; stream-only"),
                   "leakage_check": {"passed": ok, "detail": leak},
                   "scope": ("held-out biological ACTIVITY prediction with the correct beat-the-"
                             "trivial-baseline discipline; an honest OPEN challenge, NOT a passing "
                             "OBRI result and NOT connectivity recovery")})
