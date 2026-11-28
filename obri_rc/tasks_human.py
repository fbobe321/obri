"""OBRI-RC human-neuron family (PRD v2.0 supplement, EXP-HUM02).

`OBRI-RC-HUMAN-NEURON-ELEC` wraps the EXISTING, validated single-human-neuron electrical
result (experiments/biological_neuron/exp_n01_n02.py) as a scored OBRI-RC benchmark task.

A candidate (obri_rc.interface.Reconstructor) is FIT on some current-injection sweeps of one
real human cortical neuron (DANDI 000023 Patch-seq) and must PREDICT the membrane-voltage
trace of HELD-OUT sweeps given only the injected-current waveform. Two levels are scored:

  * E1 output     — held-out voltage prediction (interpolation: held-out sweeps whose
                    amplitudes lie INSIDE the trained amplitude range). Metrics: voltage
                    correlation, nRMSE, subthreshold RMSE, spike-count error, Gamma
                    coincidence.
  * E2 functional — functional GENERALIZATION to a genuinely novel condition: the
                    highest-amplitude sweep(s), whose current is STRICTLY ABOVE every
                    training sweep (extrapolation). not_evaluable if no such sweep exists.

E3 mechanistic is **not_evaluable, always**. This is a BIOLOGICAL neuron: its true
biophysical parameters (channel densities, morphology, kinetics) are UNKNOWN — this is not
synthetic ground truth, so NO mechanistic-reconstruction credit is given. Reproducing a
held-out trace is `held-out biological prediction`, NOT mechanistic reconstruction (PRD §5.3,
T5 biological: E3 credit only for independently measured mechanisms).

The reference is a biological MEASUREMENT, not hidden synthetic parameters, so there are no
hidden reference params to leak; integrity here means the held-out sweeps are never used for
fitting (verified by `held_out_leakage_check`). Candidates never receive the held-out voltage.

Keep the fly and human parameterizations separate (PRD v2.0): this module is human-only.
"""
from __future__ import annotations

import glob
import os

import numpy as np
from scipy.optimize import least_squares

from obri_rc import scoring
from obri_rc.interface import Reconstructor
from obri_rc.task import Task
from projectv.cellular import traces
from projectv.living import nwb_loader, reconstruction as rec
from projectv.living.reconstruction import Passive

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")
TARGET_RATE = 10000.0     # Hz — downsample recordings to ~10 kHz for simulation

_CELL_CACHE: dict = {}


# --------------------------------------------------------------------------- loading
def _load_sweeps(cell, max_dur_s: float = 2.5):
    """Pick the best long-square protocol; return downsampled per-sweep traces.

    Adapted from experiments/biological_neuron/exp_n01_n02.load_sweeps so the benchmark
    task reuses the SAME loading path as the validated experiment."""
    pos = [s for s in cell.long_square_sweeps(min_dur_s=0.5)
           if 0.5 <= s.dur_s <= max_dur_s]
    if not pos:
        return None, []
    bins: dict[float, list] = {}
    for s in pos:
        bins.setdefault(round(s.dur_s, 1), []).append(s)
    dur = max(bins, key=lambda d: sum(len(s.spike_times_s()) > 0 for s in bins[d]))
    sws = sorted(bins[dur], key=lambda s: s.amp_pA)
    out = []
    for s in sws:
        factor = max(1, int(round(s.rate_hz / TARGET_RATE)))
        rate_ds = s.rate_hz / factor
        i_ds = np.asarray(s.i_pA[::factor], float)
        v_ds = np.asarray(s.v_mV[::factor], float)
        n = min(len(i_ds), len(v_ds))
        bio_idx = traces.spike_indices_from_v(v_ds[:n], rate_ds)
        out.append({"amp": round(s.amp_pA), "dt_s": 1.0 / rate_ds, "rate": rate_ds,
                    "i": i_ds[:n], "v": v_ds[:n], "nbio": int(len(bio_idx)),
                    "bio_idx": [int(x) for x in bio_idx]})
    return dur, out


def pick_cell(data_dir: str = DEFAULT_DATA_DIR):
    """Pick a stable human cell with a sane passive fit and the most suprathreshold sweeps.

    Same selection criteria as exp_n01_n02.pick_cell (valid passive Rin/tau, enough firing
    and subthreshold sweeps). Cached per data_dir so repeated Task construction is cheap."""
    if data_dir in _CELL_CACHE:
        return _CELL_CACHE[data_dir]
    best = None
    best_score = None
    for path in sorted(glob.glob(os.path.join(data_dir, "*.nwb"))):
        try:
            cell = nwb_loader.load_cell(path)
        except Exception:
            continue
        dur, sws = _load_sweeps(cell)
        if not sws:
            continue
        n_supra = sum(1 for s in sws if s["nbio"] > 0)
        max_spikes = max((s["nbio"] for s in sws), default=0)
        n_sub = sum(1 for s in cell.long_square_sweeps()
                    if s.amp_pA < 0 and len(s.spike_times_s()) == 0)
        if n_supra < 4 or max_spikes < 5 or n_sub < 2:
            continue
        p = rec.measure_passive(cell)
        if not (10.0 <= p.rin_Mohm <= 2000.0 and 3.0 <= p.tau_ms <= 150.0):
            continue
        score = (max_spikes, n_supra)
        if best_score is None or score > best_score:
            best_score = score
            best = (cell, sws, dur, p)
    _CELL_CACHE[data_dir] = best
    return best


# --------------------------------------------------------------------------- candidates
def _passive_from(obs) -> Passive:
    return Passive(**obs["passive"])


class RestingNullReconstructor(Reconstructor):
    """Null output predictor: the membrane sits at rest (no spikes). The floor E1/E2 for a
    held-out VOLTAGE trace — it captures the resting level but no stimulus-driven dynamics."""
    name = "resting-null"

    def fit(self, observations, metadata):
        self._vrest = float(observations["passive"]["vrest_mV"])

    def predict(self, stimulus, dt, perturbation=None):
        return np.full(len(stimulus), self._vrest, float)


class LIFHumanReconstructor(Reconstructor):
    """LIF (leaky integrate-and-fire) candidate. Passive core (gL, C, EL) is MEASURED from the
    cell's subthreshold training sweeps; spiking params (vth, vreset, tref) are fit to the
    spike counts of the suprathreshold TRAINING sweeps (same objective as exp_n01_n02)."""
    name = "LIF"

    def __init__(self, max_nfev: int = 50):
        self.max_nfev = max_nfev

    def fit(self, observations, metadata):
        self.passive = _passive_from(observations)
        train = [s for s in observations["train_sweeps"] if s["nbio"] > 0]
        EL = self.passive.vrest_mV
        x0 = [EL + 20, EL, 3.0]
        lb = [EL + 2, EL - 10, 0.5]
        ub = [EL + 45, EL + 5, 20.0]

        def resid(x):
            return [len(self._sim(x, s["i"], s["dt_s"])[1]) - s["nbio"] for s in train]

        self.params = least_squares(resid, x0, bounds=(lb, ub),
                                    max_nfev=self.max_nfev).x

    def _sim(self, x, i_pA, dt_s):
        return traces.simulate_lif_trace(i_pA, dt_s, self.passive, x[0], x[1], x[2])

    def predict(self, stimulus, dt, perturbation=None):
        return self._sim(self.params, np.asarray(stimulus, float), dt)[0]

    def report_mechanisms(self):
        # Biological cell: fitted phenomenological params are NOT the neuron's true
        # biophysics, so we expose NO mechanisms (E3 -> not_evaluable).
        return None


class AdExHumanReconstructor(Reconstructor):
    """AdEx (adaptive exponential I&F) candidate. Passive core measured; the six spiking +
    adaptation params (vth, vreset, DeltaT, a, b, tauw) fit to training spike counts."""
    name = "AdEx"

    def __init__(self, max_nfev: int = 50):
        self.max_nfev = max_nfev

    def fit(self, observations, metadata):
        self.passive = _passive_from(observations)
        train = [s for s in observations["train_sweeps"] if s["nbio"] > 0]
        EL = self.passive.vrest_mV
        x0 = [EL + 20, EL, 2.0, 1.0, 40.0, 100.0]
        lb = [EL + 2, EL - 10, 0.5, 0.0, 0.0, 10.0]
        ub = [EL + 45, EL + 5, 8.0, 10.0, 400.0, 600.0]

        def resid(x):
            return [len(self._sim(x, s["i"], s["dt_s"])[1]) - s["nbio"] for s in train]

        self.params = least_squares(resid, x0, bounds=(lb, ub),
                                    max_nfev=self.max_nfev).x

    def _sim(self, x, i_pA, dt_s):
        return traces.simulate_adex_trace(i_pA, dt_s, self.passive,
                                          x[0], x[1], x[2], x[3], x[4], x[5])

    def predict(self, stimulus, dt, perturbation=None):
        return self._sim(self.params, np.asarray(stimulus, float), dt)[0]

    def report_mechanisms(self):
        return None


# --------------------------------------------------------------------------- task
def _score_sweep(candidate, s) -> dict:
    V = np.asarray(candidate.predict(s["i"], s["dt_s"]), float)
    bio_idx = np.asarray(s["bio_idx"], int)
    model_idx = traces.spike_indices_from_v(V, s["rate"])
    return {"amp_pA": s["amp"], "nbio": s["nbio"], "nmodel": int(len(model_idx)),
            "corr": scoring.corr(V, s["v"]),
            "nrmse": scoring.nrmse(V, s["v"]),
            "sub_rmse_mV": traces.subthreshold_rmse(V, s["v"], s["rate"], bio_idx),
            "gamma": traces.gamma_coincidence(bio_idx, model_idx, s["rate"]),
            "spike_count_err": int(abs(len(model_idx) - s["nbio"]))}


def _aggregate_rows(rows, condition: str) -> dict:
    def med(key):
        vals = [r[key] for r in rows if r[key] == r[key]]     # drop nan
        return float(np.median(vals)) if vals else float("nan")
    return {"corr": med("corr"), "nrmse": med("nrmse"),
            "sub_rmse_mV": med("sub_rmse_mV"), "gamma": med("gamma"),
            "spike_count_mae": float(np.mean([r["spike_count_err"] for r in rows])),
            "n_heldout": len(rows),
            "held_out_amps_pA": [r["amp_pA"] for r in rows],
            "condition": condition, "per_sweep": rows}


class HumanNeuronElectricalTask(Task):
    """OBRI-RC-HUMAN-NEURON-ELEC — held-out voltage prediction on ONE real human neuron.

    Tier 5 (biological). E1 = held-out voltage prediction (interpolation). E2 = functional
    generalization to higher-than-trained drive (extrapolation). E3 = not_evaluable (biology,
    true parameters unknown). This is held-out biological PREDICTION, not mechanistic
    reconstruction."""

    tier = 5
    title = "Held-out voltage prediction on a single human cortical neuron (DANDI 000023)"
    modality = "intracellular current-clamp: injected current -> membrane voltage trace"
    scorable_levels = ("E1", "E2")       # E3 intentionally absent: biology, not synthetic truth

    def __init__(self, task_id: str = "OBRI-RC-HUMAN-NEURON-ELEC-001",
                 data_dir: str = DEFAULT_DATA_DIR):
        self.task_id = task_id
        picked = pick_cell(data_dir)
        if picked is None:
            raise RuntimeError(f"no usable human cell in {data_dir}")
        cell, sweeps, dur, passive = picked
        self._cell_id = cell.specimen
        self._species = cell.species
        self._dur_s = float(dur)
        self._passive = passive
        self._dataset = "DANDI 000023 (human Patch-seq, Allen Institute)"

        # NO synthetic hidden truth exists for a biological cell; the reference is the
        # measured held-out voltage, kept private and NEVER placed in public training data.
        # Split by AMPLITUDE so train / E1 / E2 are amplitude-disjoint (no same-stimulus
        # repeats): the candidate is never fit on a held-out sweep's current or voltage.
        sub = [s for s in sweeps if s["nbio"] == 0]
        supra = sorted([s for s in sweeps if s["nbio"] > 0], key=lambda s: s["amp"])
        amps = sorted({s["amp"] for s in supra})
        extrap_amp = amps[-1]
        inner = amps[:-1]                                     # amplitudes available to train/E1
        if len(inner) >= 3:
            # lowest & highest inner amps -> train (bracket the range); strictly interior
            # amps -> E1 held-out => genuine INTERPOLATION at never-trained amplitudes.
            train_amps = {inner[0], inner[-1]}
            test_amps = set(inner[1:-1])
        elif len(inner) == 2:
            train_amps, test_amps = {inner[0]}, {inner[1]}
        else:
            train_amps, test_amps = set(inner), set()
        # E2 extrapolation set = the single highest amplitude: strictly ABOVE every training
        # amplitude -> a genuinely novel drive condition.
        self._extrap = [s for s in supra if s["amp"] == extrap_amp]
        self._train = sub + [s for s in supra if s["amp"] in train_amps]
        self._test = [s for s in supra if s["amp"] in test_amps]   # HELD-OUT (private)
        self._train_max_amp = max((s["amp"] for s in self._train if s["nbio"] > 0),
                                  default=0)

    # -- public interface ----------------------------------------------------
    def public_training_data(self):
        obs = {"train_sweeps": [self._public_sweep(s) for s in self._train],
               "passive": {"rin_Mohm": self._passive.rin_Mohm,
                           "tau_ms": self._passive.tau_ms,
                           "vrest_mV": self._passive.vrest_mV},
               "dt_s": self._train[0]["dt_s"]}
        meta = {"task_id": self.task_id, "tier": self.tier, "modality": self.modality,
                "scorable_levels": self.scorable_levels,
                "mechanism_specs": {},            # none: E3 not_evaluable for biology
                "reference_type": "biological_measurement (not synthetic ground truth)",
                "evidence": "biological_recording",
                "cell": self._cell_id, "species": self._species, "dataset": self._dataset,
                "step_dur_s": self._dur_s, "sim_rate_hz": TARGET_RATE,
                "note": ("Held-out biological prediction. E3 mechanistic is not_evaluable: "
                         "this neuron's true biophysical parameters are unknown.")}
        return obs, meta

    @staticmethod
    def _public_sweep(s) -> dict:
        """Training sweep as exposed publicly (current, voltage, timing, spike indices)."""
        return {"amp_pA": s["amp"], "dt_s": s["dt_s"], "rate": s["rate"],
                "i": s["i"], "v": s["v"], "nbio": s["nbio"], "bio_idx": list(s["bio_idx"])}

    def held_out_leakage_check(self) -> tuple[bool, str]:
        """Integrity: no held-out sweep's current/voltage may appear in public training data.

        (For a biological task there are no hidden synthetic parameters to leak; the only
        leakage risk is fitting on the held-out traces themselves.)"""
        obs, _ = self.public_training_data()
        pub = []
        for s in obs["train_sweeps"]:
            pub.append(np.asarray(s["i"], float))
            pub.append(np.asarray(s["v"], float))
        for s in (self._test + self._extrap):
            for key in ("i", "v"):
                held = np.asarray(s[key], float)
                for blob in pub:
                    if blob.shape == held.shape and np.allclose(blob, held, atol=1e-9):
                        return False, f"held-out sweep (amp={s['amp']}pA) '{key}' appears in training data"
        return True, "held-out sweeps are disjoint from training data"

    # -- evaluation ----------------------------------------------------------
    def evaluate(self, candidate) -> dict:
        obs, meta = self.public_training_data()
        candidate.fit(obs, meta)

        # E1 output: held-out voltage prediction (interpolation within trained range).
        e1_rows = [_score_sweep(candidate, s) for s in self._test]
        e1 = _aggregate_rows(
            e1_rows, "interpolation: held-out sweeps within trained amplitude range")
        # null context (resting-potential predictor) on the SAME held-out sweeps.
        null = RestingNullReconstructor(); null.fit(obs, meta)
        null_rows = [_score_sweep(null, s) for s in self._test]
        e1["vs_null"] = {"null_corr": _aggregate_rows(null_rows, "null")["corr"],
                         "null_nrmse": _aggregate_rows(null_rows, "null")["nrmse"],
                         "null_spike_count_mae": _aggregate_rows(null_rows, "null")["spike_count_mae"]}

        # E2 functional: generalization to the highest-amplitude (extrapolation) sweeps.
        if self._extrap and self._extrap[0]["amp"] > self._train_max_amp:
            e2_rows = [_score_sweep(candidate, s) for s in self._extrap]
            e2 = _aggregate_rows(
                e2_rows, "extrapolation: held-out drive ABOVE every training amplitude")
            e2["train_max_amp_pA"] = self._train_max_amp
        else:
            e2 = {scoring.NOT_EVALUABLE:
                  "no held-out sweep above the training amplitude range (no extrapolation condition)"}

        # E3 mechanistic: NEVER evaluable for a biological neuron (true params unknown).
        e3 = {scoring.NOT_EVALUABLE:
              ("biological neuron: true biophysical parameters (channels, morphology, "
               "kinetics) are unknown — NOT synthetic ground truth, so no mechanistic credit")}

        return scoring.profile(
            e1, e2, e3,
            extra={"task_id": self.task_id, "tier": self.tier,
                   "candidate": getattr(candidate, "name", "unnamed"),
                   "cell": self._cell_id, "species": self._species, "dataset": self._dataset,
                   "n_train_sweeps": len(self._train), "n_heldout_sweeps": len(self._test),
                   "evidence": "biological_recording",
                   "scope": ("held-out biological prediction (electrical), NOT mechanistic "
                             "reconstruction; E3 not_evaluable")})
