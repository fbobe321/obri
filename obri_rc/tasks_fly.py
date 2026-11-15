"""OBRI-RC fly family (PRD v2.0 Workstream H, milestone M8, EXP-BM-FLY).

`OBRI-RC-FLY-STRUCT` wraps the validated Shiu fly-brain *sugarR* reproduction
(EXP-FLY02 `reproduce_sugar.py` + EXP-FLY03 `run_backend.py`) as a scored OBRI-RC task.

WHAT THIS TASK MEASURES — honest scope
--------------------------------------
This is a **REPRODUCTION / output benchmark**: "does an independently-run candidate fly
model, driven by the published activation protocol, REPRODUCE the published spike statistics
of the Shiu connectome LIF model?" It is **software reproducibility + a common baseline**, it
is **NOT biological reconstruction** (PRD §3). The reference is a *reproduced reference
simulation* (committed EXP-FLY02/FLY03 results), not a biological recording and not synthetic
hidden ground truth.

Three-level scoring is NEVER collapsed:
  * E1 output        — agreement with the reference reproduction:
                         (a) total spikes/trial within tolerance,
                         (b) the top-active neurons ARE the sugar set,
                         (c) the driven (sugar) neurons fire at ~150 Hz (the Poisson rate).
  * E2 functional    — **not_evaluable**. Reproducing a fixed published simulation tests no
                       genuinely novel condition / generalization. Predicting real fly
                       recordings is the separate FUNC family (depends on registration work,
                       out of scope here). NOT faked.
  * E3 mechanistic   — **not_evaluable**. No hidden mechanism is being recovered: the Shiu
                       model's parameters are public literature constants, and the real fly's
                       biophysics are unknown (not synthetic ground truth). No mechanistic
                       credit. NOT faked.

INTEGRITY of a reproduction task
--------------------------------
There are NO hidden synthetic parameters to leak (unlike the T0-T4 synthetic tasks): the
reference summary is PUBLIC by design — it is the documented target the candidate must
*independently reproduce*. Integrity here means the candidate must actually RUN a fly model
under the protocol (produce its own spike statistics), not echo the published numbers. The
baseline `ShiuFlyReconstructor` runs the actual Brian2 model; the `NullFlyReconstructor`
returns deliberately wrong statistics to show the task discriminates.

Keep the fly and human families clearly separate (PRD v2.0): this module is fly-only.
"""
from __future__ import annotations

import os

from obri_rc import scoring
from obri_rc.interface import Reconstructor
from obri_rc.task import Task

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
DEFAULT_SHIU_DIR = os.path.join(ROOT, "external", "shiu")

# 21 right-hemisphere sugar-sensing FlyWire IDs (from the Shiu example.ipynb sugarR
# experiment; identical set used by EXP-FLY02 reproduce_sugar.py and EXP-FLY03 run_backend.py).
NEU_SUGAR = [
    720575940624963786, 720575940630233916, 720575940637568838, 720575940638202345,
    720575940617000768, 720575940630797113, 720575940632889389, 720575940621754367,
    720575940621502051, 720575940640649691, 720575940639332736, 720575940616885538,
    720575940639198653, 720575940620900446, 720575940617937543, 720575940632425919,
    720575940633143833, 720575940612670570, 720575940628853239, 720575940629176663,
    720575940611875570,
]


def _rel_err(a: float, b: float) -> float:
    return abs(float(a) - float(b)) / (abs(float(b)) + 1e-12)


# --------------------------------------------------------------------------- candidates
class FlyReconstructor(Reconstructor):
    """Base for an OBRI-RC-FLY candidate. A candidate runs its OWN fly model under the
    activation protocol and returns spike statistics via `run_protocol`.

    `run_protocol(protocol) -> dict` is the fly-specific entry point. `predict` is implemented
    as a thin interface-compliance adapter (the Reconstructor ABC requires it) returning the
    three headline statistics as an array; the task itself calls `run_protocol`."""

    def fit(self, observations, metadata):
        # A reproduction candidate does not calibrate to the reference numbers (that would be
        # echoing, not reproducing). It only needs the protocol, which it reads in run_protocol.
        self._protocol = observations.get("protocol")

    def run_protocol(self, protocol: dict) -> dict:
        raise NotImplementedError

    def predict(self, stimulus, dt, perturbation=None):
        import numpy as np
        st = self.run_protocol(stimulus if isinstance(stimulus, dict) else self._protocol)
        return np.array([st["spikes_per_trial"], st["n_neurons_fired"], st["driven_rate_hz"]],
                        float)


class NullFlyReconstructor(FlyReconstructor):
    """Trivial null: a model that does NOT reproduce the reference. Returns deliberately wrong
    statistics (far too few spikes, wrong driven rate, non-sugar top-active set) so the task
    is shown to discriminate a genuine reproduction from a non-reproduction."""
    name = "null-wrong-stats"

    def run_protocol(self, protocol: dict) -> dict:
        return {
            "spikes_per_trial": 500.0,          # ~28x too few vs ~13,875
            "total_spikes": 500.0,
            "n_run": 1,
            "n_neurons_fired": 40,              # vs ~394
            "driven_rate_hz": 12.0,             # vs ~150 Hz
            "top_active_ids": [1, 2, 3, 4, 5, 6, 7, 8, 9, 10],  # not sugar IDs
        }


class ShiuFlyReconstructor(FlyReconstructor):
    """Baseline candidate: runs the ACTUAL Shiu connectome LIF model (external/shiu, MIT, 630
    release) under the protocol via Brian2 and returns its spike statistics.

    Reuses EXP-FLY02/FLY03's execution path (create_model + poi + Network, serial, model
    rebuilt per trial, seed(seed_base+trial)). BOUNDED: 1-2 trials by default (~6 s/trial,
    ~3.3 GB) — this is the one real Brian2 run, kept bounded. NOT biological reconstruction:
    evidence is `reproduced reference simulation`."""
    name = "shiu-baseline"

    def __init__(self, n_run: int = 1, seed_base: int = 1000, shiu_dir: str | None = None,
                 codegen: str = "cython", top_n: int = 25):
        self.n_run = int(n_run)
        self.seed_base = int(seed_base)
        self.shiu_dir = os.path.abspath(shiu_dir or DEFAULT_SHIU_DIR)
        self.codegen = codegen
        self.top_n = int(top_n)

    def run_protocol(self, protocol: dict) -> dict:
        import sys
        import pandas as pd

        if not os.path.isdir(self.shiu_dir):
            raise RuntimeError(
                f"Shiu model not found at {self.shiu_dir} (git-ignored external/shiu, MIT). "
                "Clone github.com/philshiu/Drosophila_brain_model to run the baseline.")

        cwd = os.getcwd()
        if self.shiu_dir not in sys.path:
            sys.path.insert(0, self.shiu_dir)
        os.chdir(self.shiu_dir)                 # model.py uses relative data paths
        try:
            import brian2
            from brian2 import Hz, ms, Network, seed, prefs
            from model import default_params, create_model, poi

            if self.codegen in ("cython", "numpy"):
                prefs.codegen.target = self.codegen

            path_comp = os.path.join(self.shiu_dir, protocol["completeness_file"])
            path_con = os.path.join(self.shiu_dir, protocol["connectome_file"])
            df_comp = pd.read_csv(path_comp, index_col=0)
            flyid2i = {j: i for i, j in enumerate(df_comp.index)}
            i2flyid = {i: j for j, i in flyid2i.items()}
            exc = [flyid2i[n] for n in protocol["neu_exc"]]

            params = dict(default_params)
            params["r_poi"] = float(protocol["r_poi_hz"]) * Hz
            params["t_run"] = float(protocol["t_run_s"]) * 1000.0 * ms
            t_run_s = float(protocol["t_run_s"])

            total = 0
            counts: dict = {}                   # flywire id -> cumulative spike count
            per_trial = []
            for trial in range(self.n_run):
                seed(self.seed_base + trial)
                neu, syn, spk_mon = create_model(path_comp, path_con, params)
                poi_inp, neu = poi(neu, exc, [], params)
                net = Network(neu, syn, spk_mon, *poi_inp)
                net.run(params["t_run"])
                trains = {k: v for k, v in spk_mon.spike_trains().items() if len(v)}
                tot = int(sum(len(v) for v in trains.values()))
                total += tot
                for i, v in trains.items():
                    counts[i2flyid[i]] = counts.get(i2flyid[i], 0) + int(len(v))
                per_trial.append({"trial": trial, "total_spikes": tot, "n_fired": len(trains)})

            n_run = self.n_run
            spikes_per_trial = total / n_run
            # driven (sugar) neuron rate: cumulative sugar spikes / (n_run * t_run) per neuron
            sugar_rates = [counts[f] / (n_run * t_run_s) for f in protocol["neu_exc"]
                           if f in counts]
            driven_rate = float(sum(sugar_rates) / len(sugar_rates)) if sugar_rates else 0.0
            top = sorted(counts.items(), key=lambda kv: -kv[1])[:self.top_n]
            top_ids = [int(fid) for fid, _ in top]
            n_fired = int(round(sum(p["n_fired"] for p in per_trial) / n_run))  # mean per trial
            return {
                "spikes_per_trial": float(spikes_per_trial),
                "total_spikes": int(total),
                "n_run": n_run,
                "n_neurons_fired": n_fired,
                "n_neurons_fired_union": len(counts),
                "driven_rate_hz": driven_rate,
                "n_sugar_fired": len(sugar_rates),
                "top_active_ids": top_ids,
                "per_trial": per_trial,
                "brian2": brian2.__version__,
                "codegen": prefs.codegen.target,
            }
        finally:
            os.chdir(cwd)


# --------------------------------------------------------------------------- task
class FlyStructReproductionTask(Task):
    """OBRI-RC-FLY-STRUCT — reproduce the published Shiu *sugarR* activation statistics.

    PUBLIC data = the activation protocol (21 right-hemisphere sugar FlyWire IDs, 150 Hz
    Poisson, 1 s trials, pinned 630 connectome release + counting convention) + a documented
    reference summary (from committed EXP-FLY02/FLY03 results). A candidate runs its OWN fly
    model under the protocol and returns spike statistics; the task scores E1 = agreement with
    the reference reproduction. E2/E3 are not_evaluable (see module docstring).

    This is software reproduction, NOT biological reconstruction. Evidence:
    `reproduced reference simulation`."""

    tier = 0                                   # reproduction / software-equivalence (not a
    # synthetic-recovery tier); kept distinct from the human biological family (tier 5).
    task_id = "OBRI-RC-FLY-STRUCT-001"
    title = "Reproduce the Shiu connectome fly-brain sugarR activation statistics"
    modality = "connectome LIF spiking model (Brian2): Poisson activation -> spike statistics"
    scorable_levels = ("E1",)                  # E2/E3 intentionally not_evaluable

    def __init__(self, task_id: str = "OBRI-RC-FLY-STRUCT-001"):
        self.task_id = task_id
        # Pinned activation protocol (PUBLIC). Connectome version + counting convention pinned.
        self._protocol = {
            "experiment": "sugarR activation",
            "neu_exc": list(NEU_SUGAR),
            "n_activated": len(NEU_SUGAR),
            "hemisphere": "right",
            "r_poi_hz": 150.0,
            "f_poi": 250,
            "t_run_s": 1.0,
            "w_syn_mV": 0.275,
            # --- connectome version pin (PRD §4.1, §21.A) ---
            "connectome_release": "630",
            "connectome_file": "2023_03_23_connectivity_630_final.parquet",
            "completeness_file": "2023_03_23_completeness_630_final.csv",
            "n_neurons": 127400,
            "n_weighted_edges": 14687178,
            "n_synaptic_contacts": 52793639,
            # --- counting convention pin ---
            "counting_convention": (
                "weighted edges = unique connected pairs (parquet rows); per-pair synaptic "
                "contacts (Connectivity) are collapsed into ONE weighted Brian2 synapse "
                "(weight proportional to contacts x w_syn), so simulator 'synapses' != "
                "anatomical contacts (FLY_REFERENCE_AUDIT §3)"),
            "model_source": "github.com/philshiu/Drosophila_brain_model (MIT); external/shiu",
        }
        # Documented reference summary from COMMITTED EXP-FLY02 / EXP-FLY03 results.
        self._reference = {
            "spikes_per_trial": 13875.0,       # EXP-FLY02 (~13,875/trial); EXP-FLY03 ~13,839
            "spikes_tol_frac": 0.12,
            "spikes_observed_range": [13479, 14145],   # EXP-FLY03 per-trial min..max
            "driven_rate_hz": 150.0,           # sugar neurons fire at ~the Poisson drive rate
            "rate_tol_frac": 0.10,
            "n_neurons_fired": 394,            # EXP-FLY02 (~394 distinct); EXP-FLY03 362..388
            "n_fired_tol_frac": 0.15,
            "top_active_are_sugar": True,      # top-10 most active are all sugar neurons
            "top_n_for_sugar": 25,             # 21/21 sugar neurons within the top ~25
            "sugar_in_topN_min_frac": 0.90,
            "source": ("EXP-FLY02 reproduce_sugar.py + EXP-FLY03 run_backend.py "
                       "(committed results; 630 release)"),
            "evidence": "reproduced reference simulation",
        }

    # -- public interface ----------------------------------------------------
    def public_training_data(self):
        obs = {"protocol": dict(self._protocol)}
        meta = {
            "task_id": self.task_id, "tier": self.tier, "modality": self.modality,
            "scorable_levels": self.scorable_levels,
            "mechanism_specs": {},             # none: E3 not_evaluable for a reproduction task
            "benchmark_family": "fly",
            "reference_type": "reproduced reference simulation (NOT biological, NOT synthetic truth)",
            "evidence": "reproduced reference simulation",
            # The reference target is PUBLIC by design (a reproduction benchmark hides nothing;
            # the candidate must INDEPENDENTLY reproduce it by running a model).
            "documented_reference_summary": dict(self._reference),
            "note": ("STRUCT = software reproducibility of a published simulation, NOT "
                     "biological reconstruction. Predicting real fly recordings is the "
                     "separate FUNC family (out of scope here)."),
        }
        return obs, meta

    def integrity_check(self) -> tuple[bool, str]:
        """A reproduction task has no hidden synthetic parameters to leak; the reference is
        public by design. Integrity = the candidate must RUN a model, not echo the numbers.
        This always passes (documented), analogous to the biological task's held_out check."""
        return True, ("reproduction task: no hidden parameters (reference summary is public "
                      "by design; candidate must independently reproduce by running a model)")

    # -- scoring -------------------------------------------------------------
    def _score_e1(self, stats: dict) -> dict:
        ref = self._reference
        sugar = set(NEU_SUGAR)

        spikes = float(stats.get("spikes_per_trial", 0.0))
        spikes_rel = _rel_err(spikes, ref["spikes_per_trial"])
        spikes_ok = spikes_rel <= ref["spikes_tol_frac"]

        rate = float(stats.get("driven_rate_hz", 0.0))
        rate_rel = _rel_err(rate, ref["driven_rate_hz"])
        rate_ok = rate_rel <= ref["rate_tol_frac"]

        top_ids = [int(x) for x in stats.get("top_active_ids", [])]
        top10 = top_ids[:10]
        top10_sugar_frac = (sum(i in sugar for i in top10) / len(top10)) if top10 else 0.0
        top10_all_sugar = (len(top10) >= 10) and (top10_sugar_frac >= 0.999)
        topN = set(top_ids[:ref["top_n_for_sugar"]])
        sugar_in_topN_frac = sum(1 for s in sugar if s in topN) / len(sugar)
        top_ok = top10_all_sugar and (sugar_in_topN_frac >= ref["sugar_in_topN_min_frac"])

        n_fired = int(stats.get("n_neurons_fired", 0))
        n_fired_rel = _rel_err(n_fired, ref["n_neurons_fired"])

        reproduced = bool(spikes_ok and rate_ok and top_ok)
        return {
            "reproduced": reproduced,
            "total_spikes_per_trial": {
                "value": spikes, "reference": ref["spikes_per_trial"],
                "reference_observed_range": ref["spikes_observed_range"],
                "rel_err": spikes_rel, "tol_frac": ref["spikes_tol_frac"],
                "within_tol": bool(spikes_ok)},
            "driven_neuron_rate_hz": {
                "value": rate, "reference": ref["driven_rate_hz"],
                "rel_err": rate_rel, "tol_frac": ref["rate_tol_frac"],
                "within_tol": bool(rate_ok)},
            "top_active_identity": {
                "top10_sugar_frac": top10_sugar_frac, "top10_all_sugar": bool(top10_all_sugar),
                f"sugar_in_top{ref['top_n_for_sugar']}_frac": sugar_in_topN_frac,
                "reference": "top-10 most active ARE the sugar set; 21/21 sugar in top-25",
                "within_tol": bool(top_ok)},
            "n_neurons_fired": {                # secondary (not a reproduction gate)
                "value": n_fired, "reference": ref["n_neurons_fired"], "rel_err": n_fired_rel},
            "reference_source": ref["source"],
            "evidence": "reproduced reference simulation",
        }

    def evaluate(self, candidate) -> dict:
        obs, meta = self.public_training_data()
        candidate.fit(obs, meta)
        stats = candidate.run_protocol(obs["protocol"])
        e1 = self._score_e1(stats)

        # null context: the trivial wrong-stats candidate on the SAME protocol.
        null = NullFlyReconstructor(); null.fit(obs, meta)
        null_e1 = self._score_e1(null.run_protocol(obs["protocol"]))
        e1["vs_null"] = {"null_reproduced": null_e1["reproduced"],
                         "null_spikes_within_tol": null_e1["total_spikes_per_trial"]["within_tol"],
                         "null_top10_all_sugar": null_e1["top_active_identity"]["top10_all_sugar"]}

        e2 = {scoring.NOT_EVALUABLE: (
            "reproduction/output task: no genuinely novel condition or generalization is "
            "tested. Predicting real fly recordings is the separate FUNC family (depends on "
            "registration work, out of scope).")}
        e3 = {scoring.NOT_EVALUABLE: (
            "software reproduction of a published simulation: no hidden mechanism is recovered "
            "(Shiu parameters are public literature constants; the real fly's biophysics are "
            "unknown — not synthetic ground truth). No mechanistic credit.")}

        return scoring.profile(
            e1, e2, e3,
            extra={"task_id": self.task_id, "tier": self.tier,
                   "benchmark_family": "fly",
                   "candidate": getattr(candidate, "name", "unnamed"),
                   "candidate_stats": {k: v for k, v in stats.items() if k != "per_trial"},
                   "evidence": "reproduced reference simulation",
                   "scope": ("STRUCT reproduction = software reproducibility of the published "
                             "Shiu simulation, NOT biological reconstruction; E2/E3 "
                             "not_evaluable")})
