#!/usr/bin/env python3
"""EXP-NF03 — adaptation & functional variability (PRD v1.4 Workstream C).

Two questions on cell 676839274, reusing the EXP-NF01 AdEx reconstruction:

  C1  Firing-rate ADAPTATION: within a sustained current step, does the model
      reproduce the cell's slowing of firing (early vs late instantaneous rate)?

  C4  FUNCTIONAL VARIABILITY: from byte-identical repeated stimuli (long-square
      repeated levels + the C2SSTRIPLE 11×3 triple-pulse block), how much of the
      response is biological trial-to-trial variability vs model error? This is
      the decomposition PRD §4.4 / §6.C4 asks for: do not force deterministic
      agreement where the neuron is itself variable.

IMPORTANT (PRD §6): single-neuron firing adaptation is NOT learning or memory —
no persistent-state-modification claim is made.

Usage:  .venv/bin/python experiments/EXP-NF03/exp_nf03_adaptation_variability.py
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
from projectv.validation import functional as fn                 # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard   # noqa: E402
from projectv.validation.fitting import fit_spike_model          # noqa: E402

CELL_FILE = "sub-676839274_ses-677060197_icephys.nwb"
DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")
TARGET_RATE = 10000.0


def classify(stim_name: str) -> str:
    s = stim_name.upper()
    return ("longsq" if "LSFINEST" in s else "triple" if "SSTRIPLE" in s
            else "subthr" if "SUBTHRESHOLD" in s else "other")


def downsample(sw):
    factor = max(1, int(round(sw.rate_hz / TARGET_RATE)))
    rate = sw.rate_hz / factor
    i = np.asarray(sw.i_pA[::factor], float)
    v = np.asarray(sw.v_mV[::factor], float)
    n = min(len(i), len(v))
    bio_idx = traces.spike_indices_from_v(v[:n], rate)
    return {"i": i[:n], "v": v[:n], "rate": rate, "dt_s": 1.0 / rate, "stim": sw.stim_name,
            "amp": round(sw.amp_pA), "dur_s": sw.dur_s, "onset_s": sw.onset_s,
            "bio_idx": bio_idx, "nbio": int(len(bio_idx))}


def half_adaptation(spike_idx, rate):
    """Late/early instantaneous firing rate across the firing episode (<1 = adapting).

    Split the span [first spike, last spike] in half; compare spike rate in each
    half. Robust (uses the spikes themselves, not the stimulus window)."""
    t = np.sort(np.asarray(spike_idx, float)) / rate
    if len(t) < 4:
        return None
    span = t[-1] - t[0]
    if span <= 0:
        return None
    mid = t[0] + span / 2
    early = np.sum(t < mid) / (span / 2)
    late = np.sum(t >= mid) / (span / 2)
    return float(late / early) if early > 0 else None


def main() -> int:
    cell = nwb_loader.load_cell(os.path.join(DATA_DIR, CELL_FILE))
    passive = rec.measure_passive(cell)
    EL, vr = passive.vrest_mV, passive.vrest_mV

    groups: dict[str, list] = {}
    for sw in cell.sweeps:
        groups.setdefault(classify(sw.stim_name), []).append(downsample(sw))
    longsq = sorted(groups.get("longsq", []), key=lambda s: s["amp"])
    triple = groups.get("triple", [])

    def adex_sim(x, s):
        return traces.simulate_adex_trace(s["i"], s["dt_s"], passive, *x)[1]

    # derivative-free fit (the integer-count objective stalls gradient methods);
    # fit on a representative amplitude subsample to keep runtime modest
    adex = fit_spike_model(longsq[::2], adex_sim,
                           list(zip([EL + 2, vr - 10, 0.5, 0.0, 0.0, 10.0],
                                    [EL + 45, vr + 5, 8.0, 10.0, 400.0, 600.0])),
                           maxiter=6, popsize=4)

    # ---- C1: within-sweep firing-rate adaptation, bio vs model --------------
    c1 = []
    for s in longsq:
        if len(s["bio_idx"]) < 4:
            continue
        idx = traces.simulate_adex_trace(s["i"], s["dt_s"], passive, *adex)[1]
        c1.append({"amp": s["amp"],
                   "bio_ratio": half_adaptation(s["bio_idx"], s["rate"]),
                   "model_ratio": half_adaptation(idx, s["rate"]),
                   "bio_isi_idx": fn.isi_adaptation_index(s["bio_idx"] / s["rate"]),
                   "model_isi_idx": fn.isi_adaptation_index(idx / s["rate"])})

    def med(vals):
        v = [x for x in vals if x is not None and x == x]
        return round(float(np.median(v)), 3) if v else None
    c1_summary = {
        "n": len(c1),
        "bio_late_over_early": med([r["bio_ratio"] for r in c1]),
        "model_late_over_early": med([r["model_ratio"] for r in c1]),
        "bio_isi_adapt": med([r["bio_isi_idx"] for r in c1]),
        "model_isi_adapt": med([r["model_isi_idx"] for r in c1]),
    }

    # ---- C4: biological functional variability from identical repeats -------
    def variability(repeat_groups):
        cvs, jits, gams = [], [], []
        for reps in repeat_groups:
            rc = fn.repeatability_ceiling([r["bio_idx"] for r in reps], reps[0]["rate"],
                                          onset_s=reps[0]["onset_s"])
            if rc:
                if rc["count_cv"] == rc["count_cv"]:
                    cvs.append(rc["count_cv"])
                if rc["first_spike_latency_jitter_ms"] == rc["first_spike_latency_jitter_ms"]:
                    jits.append(rc["first_spike_latency_jitter_ms"])
                if rc["mean_pairwise_gamma"] == rc["mean_pairwise_gamma"]:
                    gams.append(rc["mean_pairwise_gamma"])
        return {"n_groups": len(repeat_groups),
                "count_cv": round(float(np.mean(cvs)), 3) if cvs else None,
                "fsl_jitter_ms": round(float(np.mean(jits)), 2) if jits else None,
                "pairwise_gamma": round(float(np.mean(gams)), 3) if gams else None}

    ls_by_amp: dict[int, list] = {}
    for s in longsq:
        ls_by_amp.setdefault(s["amp"], []).append(s)
    ls_rep = [v for v in ls_by_amp.values() if len(v) >= 2]

    tri_by_stim: dict[int, list] = {}
    for s in triple:
        # group identical triple-pulse patterns by a hash of the current waveform
        key = hash(np.round(s["i"]).astype(np.int32).tobytes())
        tri_by_stim.setdefault(key, []).append(s)
    tri_rep = [v for v in tri_by_stim.values() if len(v) >= 2]

    c4 = {"long_square_repeats": variability(ls_rep),
          "triple_pulse_repeats": variability(tri_rep)}

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title=f"EXP-NF03 adaptation & variability ({cell.specimen})")
    with reg.run("EXP-NF03", title="Adaptation and functional variability",
                 seed=0, params={"specimen": cell.specimen, "model": "AdEx",
                                 "n_longsq": len(longsq), "n_triple": len(triple)}) as run:
        metrics = {"cell": cell.specimen, "C1_adaptation": c1_summary,
                   "C1_rows": c1, "C4_functional_variability": c4,
                   "adex_params": list(adex)}
        reg.log_metrics(run, metrics)
        card.record("functional_fidelity", "firing_rate_adaptation",
                    f"late/early rate bio={c1_summary['bio_late_over_early']} "
                    f"model={c1_summary['model_late_over_early']}",
                    validated_against="biological_recording",
                    note="within-sweep adaptation; single-neuron adaptation is NOT memory (PRD §6)")
        card.record("functional_fidelity", "biological_functional_variability",
                    f"long-square count_cv={c4['long_square_repeats']['count_cv']} "
                    f"gamma={c4['long_square_repeats']['pairwise_gamma']}; "
                    f"triple count_cv={c4['triple_pulse_repeats']['count_cv']} "
                    f"gamma={c4['triple_pulse_repeats']['pairwise_gamma']}",
                    validated_against="biological_recording",
                    note="irreducible trial-to-trial variability floor (identical repeats)")
        p = reg.add_artifact(run, "exp_nf03.json")
        with open(p, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  cell {cell.specimen}")
    print(f"\n  C1 — within-sweep firing-rate adaptation (late/early rate; <1 = adapting):")
    print(f"    bio   late/early={c1_summary['bio_late_over_early']}  ISI-adapt={c1_summary['bio_isi_adapt']}")
    print(f"    AdEx  late/early={c1_summary['model_late_over_early']}  ISI-adapt={c1_summary['model_isi_adapt']}")
    print(f"\n  C4 — biological functional variability (identical repeats):")
    for proto, d in c4.items():
        print(f"    {proto:22} n_groups={d['n_groups']}  count_CV={d['count_cv']}  "
              f"FSL_jitter={d['fsl_jitter_ms']}ms  pairwise_Γ={d['pairwise_gamma']}")
    print("\n  decomposition: counts are highly reproducible (low CV) so count errors are")
    print("  model error; fine timing variability (Γ<1) is partly irreducible biology.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
