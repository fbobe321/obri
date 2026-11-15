"""OBRI-RC human-organoid CALCIUM family (PRD v2.0 supplement, EXP-BM-HUMAN-CALCIUM).

`OBRI-RC-HUMAN-CALCIUM` packages the EXP-HUM08 result as a scored OBRI-RC benchmark that
asks a sharp question: **does a candidate recover the calcium-identifiable mechanism (the
effective optical calcium decay τ_Ca) from real human-organoid calcium, or does it only
match the electrical / firing summary?**

Grounding (why this task exists):
  * EXP-NI04 (synthetic): the intracellular-calcium decay τ_Ca is **UNIDENTIFIABLE from the
    electrical spike train** (it trades off with the SK conductance) but **recoverable from
    optical calcium**.
  * EXP-HUM08 (real, n=1 organoid): on DANDI 001850 Exp11 — the one human-organoid session
    with SIMULTANEOUS MEA electrical + GCaMP8s calcium of the same circuit on one clock —
    τ_Ca is flat/unidentifiable from the electrical recording yet becomes IDENTIFIED once
    calcium is observed: τ̂_Ca ≈ 1.06 s, CI95 [0.70, 1.50] s, consistent across leave-one-
    train-out folds (CV 0.10), carried by robust stim-locked calcium transients (SNR ~8).

The task PUBLISHES the organoid calcium observation (a stim-locked GCaMP8s dF/F trace on a
responsive ROI) + the drive (the electrical population-rate observable) + the forward-model
STRUCTURE (a causal GCaMP8s double-exponential kernel with τ_on fixed and τ_Ca free). The
PRIVATE reference is the identifiable kinetic parameter τ_Ca recovered in HUM08, **with its
uncertainty** (the CI, not a bare point).

Three levels, never collapsed:
  * E1 Output      — reproduce a HELD-OUT stim train's calcium fluorescence transient
                     (correlation / nRMSE against the observed dF/F).
  * E2 Functional  — predict the calcium response of a DIFFERENT held-out stim train
                     (a genuinely novel segment, not a repeat of E1).
  * E3 Mechanistic — recover τ_Ca within the HUM08 CI. THIS is the identifiability payload.
                     Credit is given **only because calcium makes τ_Ca identifiable**: a
                     candidate that reports no calcium-kinetic mechanism (e.g. an electrical-
                     only model) is `not_evaluable` at E3 — the modality gap NI04 predicts —
                     NOT scored 0.

HONEST SCOPE (carried into every scorecard):
  * This is a **biological** measurement, n=1 organoid session → **qualified**. Biological ≠
    synthetic ground truth. E3 credit here is **biological identifiability** credit (τ_Ca is
    *independently measured* from the calcium channel, PRD §5.3 T5), tied to the MEASURED
    identifiability — NOT to unknown connectivity, and NOT to a synthetic true parameter.
  * τ_Ca is the EFFECTIVE OPTICAL calcium decay (intrinsic Ca buffering convolved with the
    GCaMP8s indicator off-kinetics), not a bare intrinsic time constant.
  * Single-train held-out POINT prediction is weak (HUM08: R² ≤ 0, Pearson ~0.36); the
    discriminating E1/E2 metric is the transient-SHAPE correlation, and the decisive
    discriminator is E3 (τ_Ca recovery). No overclaiming from n=1.
  * Keep human and fly parameterizations separate (PRD v2.0): this module is human-only.

Integrity: the reference τ_Ca is a biological estimate kept private (with its CI); candidates
NEVER receive it and are NEVER initialized from it (verified by `leakage_check`). The held-out
trains' calcium/drive are never placed in the public training data.
"""
from __future__ import annotations

import os

import numpy as np

from obri_rc import scoring
from obri_rc.interface import Reconstructor
from obri_rc.task import Task

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_TRACE = os.path.join(ROOT, "experiments", "EXP-BM-HUMAN-CALCIUM", "prep_traces.npz")

# Window around each stim train (s): the analysis segment (matches EXP-HUM08).
PRE_S, POST_S = 2.0, 12.0
TAU_ON_S = 0.03          # GCaMP8s fast rise (s), fixed (public forward-model constant)
TAU_GRID_S = np.geomspace(0.1, 6.0, 60)   # public τ_Ca candidate range


# --------------------------------------------------------------------------- forward model
def causal_kernel(tau_ca: float, dt: float, tau_on: float = TAU_ON_S,
                  span: float = 8.0) -> np.ndarray:
    """Causal GCaMP8s double-exponential response kernel k(s)=exp(-s/τ_Ca)-exp(-s/τ_on),
    s≥0, sum-normalized. Identical form to the EXP-HUM08 forward model. τ_Ca governs the
    decay (the identifiable quantity); τ_on is the fixed fast rise."""
    n = max(2, int(np.ceil(span * tau_ca / dt)))
    t = np.arange(n) * dt
    k = np.exp(-t / tau_ca) - np.exp(-t / tau_on)
    k[k < 0] = 0.0
    s = k.sum()
    return k / s if s > 0 else k


def conv_drive(drive: np.ndarray, tau_ca: float, dt: float) -> np.ndarray:
    """Convolve the population drive with the τ_Ca kernel (causal, window-local)."""
    k = causal_kernel(tau_ca, dt)
    return np.convolve(np.asarray(drive, float), k)[:len(drive)]


def _linfit(x: np.ndarray, c: np.ndarray):
    """Closed-form calcium amplitude fit C ≈ b + g·x. Returns (b, g, pred)."""
    A = np.column_stack([np.ones_like(x), x])
    coef, *_ = np.linalg.lstsq(A, c, rcond=None)
    return float(coef[0]), float(coef[1]), coef[0] + coef[1] * x


# --------------------------------------------------------------------------- candidates
class NullCalciumReconstructor(Reconstructor):
    """Null predictor: the calcium sits at its training-mean level (no transient). The E1/E2
    floor for a held-out calcium trace — captures the resting dF/F but no stimulus dynamics."""
    name = "null-calcium"

    def fit(self, observations, metadata):
        self._level = float(np.mean([np.mean(t["calcium"]) for t in observations["trains"]]))

    def predict(self, stimulus, dt, perturbation=None):
        return np.full(len(stimulus), self._level, float)


class ElectricalOnlyReconstructor(Reconstructor):
    """ELECTRICAL-ONLY baseline (the modality-gap control). It recovers the firing / drive
    summary perfectly (the drive r(t) IS the electrical observable) and fits the calcium
    AMPLITUDE (g, b), but τ_Ca is absent from the electrical likelihood (NI04), so it CANNOT
    recover it — it must assume a generic indicator decay. It therefore reports NO calcium
    kinetic mechanism → E3 is `not_evaluable`. This is a model that matches the electrical
    summary yet, per NI04, earns no mechanistic calcium credit."""
    name = "electrical-only"

    def __init__(self, assumed_tau_ca_s: float = 0.3):
        # a generic, uninformed indicator decay — NOT recovered from calcium.
        self.assumed_tau_ca_s = assumed_tau_ca_s

    def fit(self, observations, metadata):
        xs, cs = [], []
        for t in observations["trains"]:
            xs.append(conv_drive(t["drive"], self.assumed_tau_ca_s, t["dt"]))
            cs.append(np.asarray(t["calcium"], float))
        x = np.concatenate(xs); c = np.concatenate(cs)
        self._b, self._g, _ = _linfit(x, c)

    def predict(self, stimulus, dt, perturbation=None):
        x = conv_drive(stimulus, self.assumed_tau_ca_s, dt)
        return self._b + self._g * x

    def report_mechanisms(self):
        # τ_Ca is not identifiable from the electrical observable (NI04) -> expose nothing.
        return None


class CalciumFitReconstructor(Reconstructor):
    """CALCIUM-FITTING candidate. Profiles τ_Ca over the public grid by minimizing the
    calcium prediction SSE on the TRAINING trains (the EXP-HUM08 method, with g>0 so calcium
    rises with rate), then fits the amplitude (g, b). Because it uses the calcium channel it
    RECOVERS τ_Ca and reports it → earns E3 credit when it lands within the HUM08 CI."""
    name = "calcium-fit"

    def fit(self, observations, metadata):
        self._grid = np.asarray(observations["forward_model"]["tau_grid_s"], float)
        trains = observations["trains"]
        xs = {tau: [] for tau in self._grid}
        cs = []
        for t in trains:
            c = np.asarray(t["calcium"], float); cs.append(c)
            for tau in self._grid:
                xs[tau].append(conv_drive(t["drive"], tau, t["dt"]))
        c_all = np.concatenate(cs)
        best_tau, best_sse = None, np.inf
        for tau in self._grid:
            x = np.concatenate(xs[tau])
            b, g, pred = _linfit(x, c_all)
            sse = (float(np.sum((c_all - pred) ** 2)) if g > 0
                   else float(np.sum((c_all - c_all.mean()) ** 2)))   # calcium must rise with rate
            if sse < best_sse:
                best_sse, best_tau, self._b, self._g = sse, float(tau), b, g
        self._tau_ca = best_tau

    def predict(self, stimulus, dt, perturbation=None):
        x = conv_drive(stimulus, self._tau_ca, dt)
        return self._b + self._g * x

    def report_mechanisms(self):
        return {"tau_Ca": self._tau_ca}


# --------------------------------------------------------------------------- E3 scoring
def score_tau_ca(reported: dict | None, hat_s: float, ci_lo_s: float, ci_hi_s: float) -> dict:
    """E3 mechanistic recovery of the calcium-identifiable τ_Ca, against the HUM08 estimate +
    its uncertainty (CI). `not_evaluable` (never 0/1) if the candidate exposes no τ_Ca — the
    NI04 modality gap: τ_Ca is not identifiable from the electrical observable."""
    if reported is None or "tau_Ca" not in reported or reported["tau_Ca"] is None:
        return {scoring.NOT_EVALUABLE:
                ("candidate reports no calcium-kinetic mechanism; τ_Ca is UNIDENTIFIABLE from "
                 "the electrical observable (NI04) — not scored 0, this is the modality gap")}
    v = float(np.ravel(reported["tau_Ca"])[0])
    within = bool(ci_lo_s <= v <= ci_hi_s)
    return {"tau_Ca_s": round(v, 4),
            "hum08_point_s": hat_s, "hum08_ci95_s": [ci_lo_s, ci_hi_s],
            "within_hum08_ci": within,
            "rel_err_vs_point": round(abs(v - hat_s) / (abs(hat_s) + 1e-12), 4),
            "credit": ("recovers the calcium-identifiable τ_Ca within the HUM08 CI" if within
                       else "reports a τ_Ca outside the HUM08 CI"),
            "_scope": ("BIOLOGICAL identifiability credit (τ_Ca independently measured from the "
                       "calcium channel, HUM08 n=1 organoid) — NOT synthetic ground truth, NOT "
                       "tied to unknown connectivity; qualified by the HUM08 uncertainty")}


# --------------------------------------------------------------------------- task
def _window_rows(cal_t, drive, calcium, dt, stim_s):
    m = (cal_t >= stim_s - PRE_S) & (cal_t <= stim_s + POST_S)
    return {"stim_s": float(stim_s), "t": cal_t[m].astype(float), "dt": float(dt),
            "drive": drive[m].astype(float), "calcium": calcium[m].astype(float)}


def _score_window(candidate, win) -> dict:
    pred = np.asarray(candidate.predict(win["drive"], win["dt"]), float)
    obs = np.asarray(win["calcium"], float)
    n = min(len(pred), len(obs))
    return {"stim_s": win["stim_s"], "n": int(n),
            "corr": scoring.corr(pred[:n], obs[:n]),
            "nrmse": scoring.nrmse(pred[:n], obs[:n])}


class HumanOrganoidCalciumTask(Task):
    """OBRI-RC-HUMAN-CALCIUM — recover the calcium-identifiable τ_Ca from REAL human-organoid
    calcium (DANDI 001850 Exp11), grounded in EXP-HUM08.

    Tier 5 (biological). Public: a stim-locked GCaMP8s dF/F trace (responsive ROI) + the
    electrical population drive + the forward-model structure, for the TRAINING stim trains.
    E1 = held-out train calcium reproduction; E2 = a different held-out train (novel segment);
    E3 = τ_Ca recovery within the HUM08 CI (the identifiability payload — credit only because
    calcium makes τ_Ca identifiable; electrical-only ⇒ not_evaluable, per NI04). Qualified n=1.
    """

    tier = 5
    title = ("Recover the calcium-identifiable τ_Ca from a single human cortical organoid's "
             "optical calcium (DANDI 001850 Exp11)")
    modality = ("optical GCaMP8s calcium dF/F (responsive ROI) driven by the MEA population "
                "rate; forward model = causal double-exp kernel, τ_on fixed, τ_Ca free")
    scorable_levels = ("E1", "E2", "E3")

    def __init__(self, task_id: str = "OBRI-RC-HUMAN-CALCIUM-001",
                 trace_path: str = DEFAULT_TRACE,
                 train_idx=(0, 1), e1_idx: int = 2, e2_idx: int = 3):
        self.task_id = task_id
        if not os.path.exists(trace_path):
            raise RuntimeError(
                f"derived calcium trace not found: {trace_path}\n"
                f"run: experiments/EXP-BM-HUMAN-CALCIUM/prep_traces.py (reuses the HUM08 "
                f"extraction; streams bounded slices only if the HUM08 cache is absent).")
        z = np.load(trace_path)
        self._cal_t = z["cal_t"].astype(float)
        self._drive = z["drive"].astype(float)
        self._calcium = z["C_resp"].astype(float)       # responsive-ROI dF/F (the payload ROI)
        self._stim = z["stim_times"].astype(float)
        self._dt = float(z["dt"][0])
        self._tau_on_s = float(z["tau_on_s"][0])
        self._tau_grid = z["tau_grid"].astype(float)
        # PRIVATE reference: the identifiable τ_Ca recovered in HUM08, WITH its uncertainty.
        self._tauCa_hat_s = float(z["tauCa_hat_s"][0])
        self._tauCa_ci_lo_s = float(z["tauCa_ci_lo_s"][0])
        self._tauCa_ci_hi_s = float(z["tauCa_ci_hi_s"][0])

        n = len(self._stim)
        self._train_idx = [i for i in train_idx if i < n]
        self._e1_idx = e1_idx if e1_idx < n else None
        self._e2_idx = e2_idx if e2_idx < n else None
        self._dataset = "DANDI 001850 Exp11 (ses-20260216T154348), human cortical organoid"

    def _win(self, idx):
        return _window_rows(self._cal_t, self._drive, self._calcium, self._dt, self._stim[idx])

    # -- public interface ----------------------------------------------------
    def public_training_data(self):
        obs = {"trains": [self._win(i) for i in self._train_idx],
               "forward_model": {"tau_on_s": self._tau_on_s, "tau_grid_s": self._tau_grid,
                                 "kernel": "causal GCaMP8s double-exp: exp(-s/tau_Ca)-exp(-s/tau_on)"},
               "dt": self._dt}
        meta = {"task_id": self.task_id, "tier": self.tier, "modality": self.modality,
                "scorable_levels": self.scorable_levels,
                "mechanism_specs": {"tau_Ca": "scalar"},
                "identifiability": {"tau_Ca": {"identifiable_from": "optical_calcium",
                                               "not_evaluable_from": "electrical (NI04)"}},
                "reference_type": "biological_identifiable_parameter (HUM08 calcium fit, with CI)",
                "evidence": "held_out_biological_prediction",
                "dataset": self._dataset,
                "qualification": "n=1 organoid session; biological != synthetic ground truth",
                "note": ("E3 credit is for recovering τ_Ca within the HUM08 CI, and ONLY because "
                         "calcium makes τ_Ca identifiable (electrical-only ⇒ not_evaluable). "
                         "Candidates NEVER receive τ_Ca or its CI.")}
        return obs, meta

    def leakage_check(self) -> tuple[bool, str]:
        """Integrity: (1) the private τ_Ca / its CI never appear in public data (no init from
        truth); (2) held-out trains' calcium & drive are disjoint from the training trains."""
        obs, meta = self.public_training_data()
        # (1) no reference parameter leaks into public obs/meta
        import json
        blob = json.dumps({"obs_keys": list(obs.keys()), "meta": {k: str(v) for k, v in meta.items()}})
        for name, val in (("tauCa_hat", self._tauCa_hat_s), ("ci_lo", self._tauCa_ci_lo_s),
                          ("ci_hi", self._tauCa_ci_hi_s)):
            if f"{val:.4f}" in blob or f"{round(val,3)}" in blob:
                return False, f"private reference {name}={val} appears in public data"
        # (2) held-out windows disjoint from training windows
        train = [self._win(i) for i in self._train_idx]
        held = [self._win(i) for i in (self._e1_idx, self._e2_idx) if i is not None]
        for h in held:
            for tr in train:
                if (h["calcium"].shape == tr["calcium"].shape
                        and np.allclose(h["calcium"], tr["calcium"], atol=1e-9)):
                    return False, f"held-out train @ {h['stim_s']}s duplicates a training train"
        return True, "no reference-parameter leakage; held-out trains disjoint from training"

    # -- evaluation ----------------------------------------------------------
    def evaluate(self, candidate) -> dict:
        obs, meta = self.public_training_data()
        candidate.fit(obs, meta)

        null = NullCalciumReconstructor(); null.fit(obs, meta)

        # E1 output: reproduce a held-out train's calcium transient.
        if self._e1_idx is not None:
            w = self._win(self._e1_idx)
            e1 = _score_window(candidate, w)
            e1["condition"] = "held-out stim train (calcium reproduction)"
            nl = _score_window(null, w)
            e1["vs_null"] = {"null_corr": nl["corr"], "null_nrmse": nl["nrmse"]}
        else:
            e1 = {scoring.NOT_EVALUABLE: "no held-out train available for E1"}

        # E2 functional: a DIFFERENT held-out train = a genuinely novel segment (not a repeat).
        if self._e2_idx is not None:
            w = self._win(self._e2_idx)
            e2 = _score_window(candidate, w)
            e2["condition"] = "a different held-out stim train (novel segment, not an E1 repeat)"
            nl = _score_window(null, w)
            e2["vs_null"] = {"null_corr": nl["corr"], "null_nrmse": nl["nrmse"]}
        else:
            e2 = {scoring.NOT_EVALUABLE: "no second held-out train available for E2"}

        # E3 mechanistic: τ_Ca recovery within the HUM08 CI (identifiability payload).
        e3 = score_tau_ca(candidate.report_mechanisms(),
                          self._tauCa_hat_s, self._tauCa_ci_lo_s, self._tauCa_ci_hi_s)

        ok, leak = self.leakage_check()
        return scoring.profile(
            e1, e2, e3,
            extra={"task_id": self.task_id, "tier": self.tier,
                   "candidate": getattr(candidate, "name", "unnamed"),
                   "dataset": self._dataset,
                   "n_train_trains": len(self._train_idx),
                   "evidence": "held_out_biological_prediction",
                   "qualification": "n=1 organoid session; biological != synthetic ground truth",
                   "leakage_check": {"passed": ok, "detail": leak},
                   "scope": ("held-out biological calcium prediction (E1/E2) + biological "
                             "identifiability of τ_Ca (E3, qualified n=1); NOT synthetic "
                             "reconstruction and NOT connectivity recovery")})
