"""
OBRI biofidelity benchmark — common circuit-participation comparison schema + adapters.

Purpose
-------
WP-C deliverable (PRD docs/OBRI_PRD_BIOFIDELITY_2026-11-25.md, baseline family B0-SHIU).
One *shared* record format so a published-model reproduction (Shiu et al. 2024, fly)
and OBRI's own worm Level-1 participation benchmark (EXP-WORM-L1, design in
SHIU2024_PRIOR_ART_AND_L1_BENCHMARK.md) can be stored, diffed and reviewed under the
SAME schema. Nothing here invents biology; every record carries explicit provenance,
the mechanism rung it represents, and an honesty block.

This module is intentionally dependency-light: the schema (dataclasses + to_dict) has NO
third-party imports. The Shiu adapter needs pandas/numpy only to read spike parquets.

Design notes
------------
* The schema mirrors conventions already used in EXP-SNSR / EXP-CELEGANS result JSON
  (metric, baseline, paired delta + CI, null ensembles, honesty.{evidence_ceiling,not,
  caveats}) so a reviewer reads fly and worm records the same way.
* Level L1 = circuit PARTICIPATION classification (who fires above threshold), NOT L2
  amplitude correlation and NOT L3 emulation. The schema records `level` and
  `endpoint_type` explicitly to keep that distinction un-collapsible.
* Sign provenance is a first-class field because the fly uses PREDICTED presynaptic NT
  (zero-baseline) while the worm MUST use receptor-grounded postsynaptic sign (owner
  BINDING constraint, §6 of the prior-art doc). The schema makes transplanting the fly
  scheme into the worm visibly wrong rather than silent.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional
import json


# --------------------------------------------------------------------------- #
# Common comparison schema (shared fly <-> worm)
# --------------------------------------------------------------------------- #
SCHEMA_ID = "obri.biofidelity-benchmark/1"


@dataclass
class ModelSpec:
    """How the predictor was built — the mechanism rung and its provenance."""
    name: str                       # e.g. "B0-SHIU-LIF" or "worm-reach+receptor-sign"
    substrate: str                  # connectome + materialization version
    dynamics: str                   # "LIF (single global gain)" / "signed reachability" ...
    sign_source: str                # "predicted-presynaptic-NT (Eckstein)" vs "receptor-grounded-postsynaptic (CeNGEN+Fenyves)"
    free_params: dict = field(default_factory=dict)   # e.g. {"w_syn_mV": 0.275}
    omissions: list = field(default_factory=list)     # acknowledged missing mechanisms
    provenance: str = ""            # [MEASURED]/[INFERRED]/[PREDICTED-NT] trail


@dataclass
class MetricResult:
    name: str                       # "MN9_firing_rate_Hz" | "per_source_first_hop_AP" ...
    value: float
    std: Optional[float] = None
    n: Optional[int] = None         # trials / held sources
    unit: str = ""
    note: str = ""


@dataclass
class Comparison:
    """A model value vs a named baseline, with a paired delta + CI when available."""
    baseline_name: str              # "target-marginal participation" | "reference model output" ...
    model: MetricResult = None
    baseline: MetricResult = None
    delta_mean: Optional[float] = None
    ci: Optional[list] = None       # [lo, hi]
    excludes_0_positive: Optional[bool] = None
    chance_level: Optional[float] = None   # for AP: prevalence, NOT 0.5


@dataclass
class NullResult:
    name: str                       # "shuffled-wiring" | "shuffled-sign" | "distance/proximity"
    description: str = ""
    model_value: Optional[float] = None
    null_mean: Optional[float] = None
    null_std: Optional[float] = None
    nulls_ge_model: Optional[int] = None
    n_shuffles: Optional[int] = None
    model_beats_null: Optional[bool] = None


@dataclass
class Honesty:
    evidence_ceiling: str
    not_: list = field(default_factory=list)     # claims this result does NOT license
    caveats: list = field(default_factory=list)


@dataclass
class BenchmarkRecord:
    experiment: str
    species: str                    # "D. melanogaster" | "C. elegans"
    level: str                      # "L1" (participation) | "L2" (amplitude) | "L3" (emulation)
    endpoint_type: str              # "participation_classification" | "amplitude_correlation"
    model: ModelSpec = None
    primary: Comparison = None      # the single primary decision comparison
    secondary: list = field(default_factory=list)   # list[Comparison] (exploratory rungs)
    nulls: list = field(default_factory=list)       # list[NullResult]
    data_provenance: dict = field(default_factory=dict)
    honesty: Honesty = None
    schema: str = SCHEMA_ID

    def to_dict(self) -> dict:
        d = asdict(self)
        # dataclass field `not_` -> report as `not`
        if d.get("honesty") and "not_" in d["honesty"]:
            d["honesty"]["not"] = d["honesty"].pop("not_")
        return d

    def to_json(self, path: str) -> None:
        with open(path, "w") as f:
            json.dump(self.to_dict(), f, indent=2)


# --------------------------------------------------------------------------- #
# Shiu (fly) adapter
# --------------------------------------------------------------------------- #
# Canonical bounded example: sugar GRN -> MN9 feeding circuit.
NEU_SUGAR = [
    720575940624963786, 720575940630233916, 720575940637568838, 720575940638202345,
    720575940617000768, 720575940630797113, 720575940632889389, 720575940621754367,
    720575940621502051, 720575940640649691, 720575940639332736, 720575940616885538,
    720575940639198653, 720575940620900446, 720575940617937543, 720575940632425919,
    720575940633143833, 720575940612670570, 720575940628853239, 720575940629176663,
    720575940611875570,
]
MN9_FLYWIRE_ID = 720575940660219265


def spike_parquet_to_rates(path: str, t_run_s: float = 1.0):
    """Load a Shiu-model spike parquet -> (per-neuron mean rate Hz, n_run).

    Reproduces utils.get_rate's reduction: rate per neuron = spikes/trial/t_run,
    averaged over trials (missing trials count as 0 Hz).
    """
    import pandas as pd
    import numpy as np

    df = pd.read_parquet(path)
    n_run = int(df["trial"].nunique())
    counts = df.groupby(["flywire_id", "trial"]).size()
    # sum over present trials, divide by n_run (absent trials = 0) and t_run
    rate = counts.groupby("flywire_id").sum() / (n_run * t_run_s)
    return rate, n_run


def mn9_readout(path: str, t_run_s: float = 1.0):
    """Mean +/- std of MN9 firing rate across trials from a spike parquet."""
    import pandas as pd
    import numpy as np

    df = pd.read_parquet(path)
    n_run = int(df["trial"].nunique())
    sub = df[df["flywire_id"] == MN9_FLYWIRE_ID]
    r = np.zeros(n_run)
    for t, g in sub.groupby("trial"):
        r[int(t)] = len(g) / t_run_s
    return float(r.mean()), float(r.std()), n_run


def participation_set(path: str, thr_hz: float = 0.0, t_run_s: float = 1.0):
    """Shiu forward endpoint: set of neurons that PARTICIPATE (fire > thr_hz).

    thr_hz=0.0 reproduces the paper's "fires > 0 Hz = participant" rule.
    Returns (set_of_flywire_ids, per_neuron_rate_series).
    """
    rate, _ = spike_parquet_to_rates(path, t_run_s)
    participants = set(rate.index[rate > thr_hz].tolist())
    return participants, rate


def shiu_fly_record(repro_mn9, ref_mn9, model_spec: ModelSpec,
                    data_provenance: dict) -> BenchmarkRecord:
    """Build a BenchmarkRecord for the fly feeding-circuit reproduction.

    `repro_mn9` / `ref_mn9` are (mean, std, n) tuples from mn9_readout.
    Primary comparison = OBRI reproduction vs the authors' committed reference output.
    """
    rm, rs, rn = repro_mn9
    fm, fs, fn = ref_mn9
    delta = rm - fm
    model = MetricResult("MN9_firing_rate_Hz", rm, rs, rn, "Hz", "OBRI reproduction")
    baseline = MetricResult("MN9_firing_rate_Hz", fm, fs, fn, "Hz",
                            "authors' committed reference output")
    primary = Comparison(
        baseline_name="authors' committed reference output (results/example)",
        model=model, baseline=baseline, delta_mean=delta,
    )
    honesty = Honesty(
        evidence_ceiling=("independent re-execution of the published B0-SHIU LIF model on "
                          "the authors' own FlyWire v630 data reproduces the reported MN9 "
                          "feeding-circuit readout within trial-to-trial variability"),
        not_=["whole-brain emulation", "neural-activity (amplitude/time-course) accuracy",
              "validation of the model against biology (this verifies code+data reproducibility,"
              " not biological correctness)"],
        caveats=["single global free parameter w_syn=0.275 mV tuned on this very feeding readout",
                 "predicted (not measured) NT sign; zero basal firing breaks inhibitory predictions",
                 "stochastic Poisson drive -> run-to-run variation; compare means +/- std"],
    )
    return BenchmarkRecord(
        experiment="EXP-WORM/SHIU-REPRO (fly feeding circuit)",
        species="D. melanogaster",
        level="L1",
        endpoint_type="participation_classification",
        model=model_spec,
        primary=primary,
        data_provenance=data_provenance,
        honesty=honesty,
    )
