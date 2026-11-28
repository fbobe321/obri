#!/usr/bin/env python3
"""EXP-NF02 — minimal neuron-controlled switch (PRD v1.4, Workstream B).

A single reconstructed neuron (the SAME model EXP-NF01 fits for cell 676839274,
not a separate toy neuron) drives an observable binary output device. The switch
is an ENGINEERED readout of the neuron's electrical activity, not a claim that
switching is its biological function (PRD §5.2). Purpose: make the reconstructed
neuron's behaviour observable, and compare it against the biological recording
under the SAME injected current (comparison mode, PRD §5.4).

Demonstrated with the cell's OWN recorded currents:
  * weak stimulation   -> membrane depolarises, no AP      -> switch stays OFF
  * strong stimulation -> action potentials                -> switch turns ON
  * sustained strong   -> spike-frequency adaptation        -> ON pulses thin out
  * biological compare -> model switch vs switch driven by the RECORDED voltage

Output is a text/ASCII readout (no browser needed; PRD §5.3) plus a JSON artifact,
both reproducible from the documented cell + sweep ids.

Usage:  .venv/bin/python experiments/EXP-NF02/exp_nf02_neuron_switch.py
"""

from __future__ import annotations

import json
import os
import sys
import warnings

import numpy as np

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.living import nwb_loader, reconstruction as rec    # noqa: E402
from projectv.cellular import traces                             # noqa: E402
from projectv.embodiment.switch import NeuronSwitch, compare_to_biology  # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard   # noqa: E402
from scipy.optimize import least_squares                         # noqa: E402

CELL_FILE = "sub-676839274_ses-677060197_icephys.nwb"
DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")
TARGET_RATE = 10000.0


def classify(stim_name: str) -> str:
    s = stim_name.upper()
    return ("longsq" if "LSFINEST" in s else "subthr" if "SUBTHRESHOLD" in s else "other")


def downsample(sw):
    factor = max(1, int(round(sw.rate_hz / TARGET_RATE)))
    rate = sw.rate_hz / factor
    i = np.asarray(sw.i_pA[::factor], float)
    v = np.asarray(sw.v_mV[::factor], float)
    n = min(len(i), len(v))
    return {"i": i[:n], "v": v[:n], "rate": rate, "dt_s": 1.0 / rate,
            "amp": round(sw.amp_pA), "dur_s": sw.dur_s,
            "bio_idx": traces.spike_indices_from_v(v[:n], rate)}


def ascii_timeline(switch_on, cols=72) -> str:
    """Coarse-bin a boolean switch trace into an ON/OFF bar."""
    a = np.asarray(switch_on, dtype=float)
    if len(a) == 0:
        return ""
    edges = np.linspace(0, len(a), cols + 1).astype(int)
    # mark any bin that contains an ON sample -> a spike raster of the switch
    cells = ["#" if a[edges[k]:edges[k + 1]].max() > 0 else "." for k in range(cols)]
    return "".join(cells)


def main() -> int:
    cell = nwb_loader.load_cell(os.path.join(DATA_DIR, CELL_FILE))
    passive = rec.measure_passive(cell)
    EL, vr = passive.vrest_mV, passive.vrest_mV

    ls = sorted((downsample(s) for s in cell.sweeps if classify(s.stim_name) == "longsq"),
                key=lambda s: s["amp"])

    # fit AdEx on the long-square ladder (same model class as EXP-NF01)
    def adex_sim(x, s):
        return traces.simulate_adex_trace(s["i"], s["dt_s"], passive, *x)[1]

    def resid(x):
        return [len(adex_sim(x, s)) - len(s["bio_idx"]) for s in ls]
    adex = least_squares(resid, [EL + 20, vr, 2.0, 1.0, 40.0, 100.0],
                         bounds=([EL + 2, vr - 10, 0.5, 0.0, 0.0, 10.0],
                                 [EL + 45, vr + 5, 8.0, 10.0, 400.0, 600.0]),
                         max_nfev=80).x
    sim = lambda i, dt: traces.simulate_adex_trace(i, dt, passive, *adex)

    # pick weak (subthreshold, fewest spikes) and strong (most spikes) sweeps
    weak = min(ls, key=lambda s: len(s["bio_idx"]))
    strong = max(ls, key=lambda s: len(s["bio_idx"]))

    demos = {}
    for label, s in (("weak", weak), ("strong", strong)):
        sw = NeuronSwitch(sim, mode="momentary", pulse_ms=6.0).run(s["i"], s["dt_s"])
        demos[label] = {"amp_pA": s["amp"], "model_spikes": sw.n_spikes,
                        "bio_spikes": int(len(s["bio_idx"])),
                        "switch_on_fraction": round(sw.on_fraction, 3),
                        "timeline": ascii_timeline(sw.switch_on)}

    # adaptation: ON-pulse intervals should widen over a sustained strong sweep
    sw_strong = NeuronSwitch(sim, mode="momentary", pulse_ms=6.0).run(strong["i"], strong["dt_s"])
    si = sw_strong.spike_idx
    adapt = None
    if len(si) >= 3:
        isis = np.diff(si) / strong["rate"] * 1e3     # ms
        adapt = {"first_isi_ms": round(float(isis[0]), 1),
                 "last_isi_ms": round(float(isis[-1]), 1),
                 "widened": bool(isis[-1] > isis[0])}

    # biological comparison mode on a mid suprathreshold sweep
    supra = [s for s in ls if len(s["bio_idx"]) >= 3]
    comp = None
    if supra:
        s = supra[len(supra) // 2]
        c = compare_to_biology(sim, s["i"], s["v"], s["dt_s"], s["rate"],
                               mode="momentary", pulse_ms=6.0)
        comp = {"amp_pA": s["amp"], "model_spikes": c["model_n_spikes"],
                "bio_spikes": c["bio_n_spikes"],
                "switch_state_agreement": round(c["switch_state_agreement"], 3),
                "model_timeline": ascii_timeline(c["model_switch"].switch_on),
                "bio_timeline": ascii_timeline(c["bio_switch"].switch_on)}

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title=f"EXP-NF02 neuron-controlled switch ({cell.specimen})")
    with reg.run("EXP-NF02", title="Minimal neuron-controlled switch (observable device)",
                 seed=0, params={"specimen": cell.specimen, "model": "AdEx",
                                 "readout": "momentary 6ms", "dataset": "DANDI 000023"}) as run:
        metrics = {"cell": cell.specimen, "demos": demos, "adaptation": adapt,
                   "biological_comparison": comp, "adex_params": list(adex)}
        reg.log_metrics(run, metrics)
        card.record("embodiment", "weak_vs_strong_switch",
                    f"weak({demos['weak']['amp_pA']}pA)->on={demos['weak']['switch_on_fraction']} "
                    f"strong({demos['strong']['amp_pA']}pA)->on={demos['strong']['switch_on_fraction']}",
                    note="engineered readout of ACTUAL simulated activity (not a biological function)")
        if comp:
            card.record("functional_fidelity", "biological_comparison_mode",
                        f"switch-state agreement={comp['switch_state_agreement']} "
                        f"(model {comp['model_spikes']} vs bio {comp['bio_spikes']} spikes)",
                        validated_against="biological_recording")
        # human-readable observable readout artifact
        txt = reg.add_artifact(run, "switch_readout.txt")
        with open(txt, "w") as fh:
            fh.write(f"NEURON-CONTROLLED SWITCH — cell {cell.specimen} (AdEx reconstruction)\n")
            fh.write("switch = momentary 6 ms pulse per action potential\n\n")
            for label in ("weak", "strong"):
                d = demos[label]
                fh.write(f"[{label:6}] I={d['amp_pA']:>5} pA  model APs={d['model_spikes']:>3}  "
                         f"bio APs={d['bio_spikes']:>3}\n  SWITCH |{d['timeline']}|\n\n")
            if comp:
                fh.write(f"BIOLOGICAL COMPARISON  I={comp['amp_pA']} pA  "
                         f"agreement={comp['switch_state_agreement']}\n")
                fh.write(f"  model  |{comp['model_timeline']}|\n")
                fh.write(f"  biology|{comp['bio_timeline']}|\n")
        p = reg.add_artifact(run, "exp_nf02.json")
        with open(p, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  cell {cell.specimen}")
    print("  NEURON-CONTROLLED SWITCH (momentary 6 ms pulse per AP):")
    for label in ("weak", "strong"):
        d = demos[label]
        print(f"   [{label:6}] I={d['amp_pA']:>5}pA  model APs={d['model_spikes']:>3} "
              f"bio APs={d['bio_spikes']:>3}  on_frac={d['switch_on_fraction']}")
        print(f"     |{d['timeline']}|")
    if adapt:
        print(f"  adaptation: ISI {adapt['first_isi_ms']}ms -> {adapt['last_isi_ms']}ms "
              f"(widened={adapt['widened']})")
    if comp:
        print(f"  BIOLOGICAL COMPARISON I={comp['amp_pA']}pA agreement={comp['switch_state_agreement']} "
              f"(model {comp['model_spikes']} vs bio {comp['bio_spikes']} APs)")
        print(f"    model  |{comp['model_timeline']}|")
        print(f"    biology|{comp['bio_timeline']}|")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
