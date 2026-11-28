#!/usr/bin/env python3
"""G-N2 — why does held-out spike timing fail? (diagnosis before mechanism)

EXP-N01/N02 found Γ≈0 (held-out spike-coincidence) for every model. Before
adding ion-channel/biochemical complexity, this experiment asks whether that
reflects inadequate FITTING, an inadequate MODEL, or BIOLOGICAL VARIABILITY —
exactly the distinction that decides whether to improve optimization or add
mechanism.

Three parts:
  A. Biological ceiling — repeated IDENTICAL suprathreshold sweeps of the same
     cell: bio-vs-bio Γ (the best any model could score) + spike-count CV.
  B. Metric sensitivity — recompute model held-out Γ across tolerance windows.
  C. Multi-objective refit — refit AdEx to spike count + first-spike latency +
     mean ISI (not count alone) and re-score held-out Γ.

Validation target: living human neurons (DANDI 000023), `biological_recording`.

Usage:  .venv/bin/python experiments/biological_neuron/gn2_spike_timing.py
"""

from __future__ import annotations

import glob
import json
import os
import sys
import warnings

import numpy as np

warnings.filterwarnings("ignore")
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.living import nwb_loader, reconstruction as rec   # noqa: E402
from projectv.cellular import traces                            # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard  # noqa: E402
from scipy.optimize import least_squares                        # noqa: E402

DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")
TARGET_RATE = 10000.0
WINDOWS = [2.0, 4.0, 8.0, 16.0]      # Γ coincidence tolerance windows (ms)


def downsample(s):
    factor = max(1, int(round(s.rate_hz / TARGET_RATE)))
    rate = s.rate_hz / factor
    i = np.asarray(s.i_pA[::factor], float)
    v = np.asarray(s.v_mV[::factor], float)
    n = min(len(i), len(v))
    return {"amp": round(s.amp_pA), "dur": round(s.dur_s, 1), "dt_s": 1 / rate,
            "rate": rate, "i": i[:n], "v": v[:n],
            "bio_idx": traces.spike_indices_from_v(v[:n], rate)}


def latency_isi(idx, rate):
    if len(idx) == 0:
        return None, None
    lat = idx[0] / rate * 1e3
    isi = float(np.mean(np.diff(idx)) / rate * 1e3) if len(idx) >= 2 else None
    return lat, isi


# -- Part A: biological reproducibility ceiling -----------------------------
def biological_ceiling():
    pairs = []            # (gammas-per-window, count_cv)
    for path in sorted(glob.glob(os.path.join(DATA_DIR, "*.nwb"))):
        try:
            cell = nwb_loader.load_cell(path)
        except Exception:
            continue
        groups: dict[tuple, list] = {}
        for s in cell.long_square_sweeps(min_dur_s=0.5):
            if len(s.spike_times_s()) >= 3:
                d = downsample(s)
                groups.setdefault((d["amp"], d["dur"]), []).append(d)
        for key, sws in groups.items():
            if len(sws) < 2:
                continue
            # all pairwise comparisons of repeated identical sweeps
            for a in range(len(sws)):
                for b in range(a + 1, len(sws)):
                    rate = sws[a]["rate"]
                    g = {w: traces.gamma_coincidence(sws[a]["bio_idx"], sws[b]["bio_idx"],
                                                     rate, window_ms=w) for w in WINDOWS}
                    counts = [len(sws[a]["bio_idx"]), len(sws[b]["bio_idx"])]
                    cv = float(np.std(counts) / (np.mean(counts) + 1e-9))
                    pairs.append({"cell": cell.specimen, "amp": key[0], "dur": key[1],
                                  "gamma": g, "count_cv": cv, "counts": counts})
    return pairs


# -- Parts B/C: model held-out Γ vs tolerance, count-fit vs multi-objective --
def pick_cell_with_repeats():
    """Cell with >=4 suprathreshold + >=2 subthreshold + robust firing."""
    best, best_score = None, None
    for path in sorted(glob.glob(os.path.join(DATA_DIR, "*.nwb"))):
        try:
            cell = nwb_loader.load_cell(path)
        except Exception:
            continue
        sub = [s for s in cell.long_square_sweeps() if s.amp_pA < 0
               and len(s.spike_times_s()) == 0]
        supra = [s for s in cell.long_square_sweeps(min_dur_s=0.5)
                 if s.amp_pA > 0 and len(s.spike_times_s()) > 0]
        if len(sub) < 2 or len(supra) < 4:
            continue
        maxsp = max(len(s.spike_times_s()) for s in supra)
        if maxsp < 5:
            continue
        p = rec.measure_passive(cell)
        if not (10 <= p.rin_Mohm <= 2000 and 3 <= p.tau_ms <= 150):
            continue
        if best_score is None or maxsp > best_score:
            best_score = maxsp
            best = (cell, p)
    return best


def main() -> int:
    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title="G-N2 spike-timing diagnosis")

    # ---- Part A ----
    pairs = biological_ceiling()
    ceiling = {}
    if pairs:
        for w in WINDOWS:
            ceiling[w] = float(np.median([p["gamma"][w] for p in pairs]))
    med_cv = float(np.median([p["count_cv"] for p in pairs])) if pairs else None

    # ---- Parts B/C ----
    picked = pick_cell_with_repeats()
    model_block = {}
    if picked is not None:
        cell, passive = picked
        # dominant long-square protocol
        pos = [downsample(s) for s in cell.long_square_sweeps(min_dur_s=0.5)
               if s.amp_pA > 0]
        durs = {}
        for d in pos:
            durs.setdefault(d["dur"], []).append(d)
        dom = max(durs, key=lambda k: sum(len(x["bio_idx"]) > 0 for x in durs[k]))
        sweeps = sorted(durs[dom], key=lambda d: d["amp"])
        supra = [d for d in sweeps if len(d["bio_idx"]) > 0]
        sub = [d for d in sweeps if len(d["bio_idx"]) == 0]
        train = sub + [d for i, d in enumerate(supra) if i % 2 == 0]
        test = [d for i, d in enumerate(supra) if i % 2 == 1]
        EL = passive.vrest_mV
        rheo = supra[0]["amp"]
        vth0 = float(np.clip(EL + rheo / passive.gL_nS, EL + 2, EL + 44))

        def adex_spikes(x, d):
            return traces.simulate_adex_trace(d["i"], d["dt_s"], passive, *x)[1]

        def resid_count(x):
            return [len(adex_spikes(x, d)) - len(d["bio_idx"]) for d in train]

        def resid_multi(x):
            r = []
            for d in train:
                m = adex_spikes(x, d)
                r.append(len(m) - len(d["bio_idx"]))
                blat, bisi = latency_isi(d["bio_idx"], d["rate"])
                mlat, misi = latency_isi(m, d["rate"])
                # latency + ISI residuals in ms, down-weighted to balance units
                if blat is not None:
                    r.append(0.1 * ((mlat - blat) if mlat is not None else 100.0))
                if bisi is not None:
                    r.append(0.1 * ((misi - bisi) if misi is not None else 100.0))
            return r

        x0 = [vth0, EL, 2.0, 1.0, 40.0, 100.0]
        lb = [EL + 2, EL - 10, 0.5, 0.0, 0.0, 10.0]
        ub = [EL + 45, EL + 5, 8.0, 10.0, 400.0, 600.0]
        fit_count = least_squares(resid_count, x0, bounds=(lb, ub), max_nfev=120).x
        fit_multi = least_squares(resid_multi, x0, bounds=(lb, ub), max_nfev=200).x

        def heldout_gamma(params):
            out = {}
            for w in WINDOWS:
                gs = []
                for d in test:
                    m = traces.simulate_adex_trace(d["i"], d["dt_s"], passive, *params)[1]
                    gs.append(traces.gamma_coincidence(d["bio_idx"], m, d["rate"], window_ms=w))
                out[w] = float(np.median(gs))
            return out

        model_block = {
            "cell": cell.specimen, "n_train": len(train), "n_heldout": len(test),
            "adex_count_fit_gamma": heldout_gamma(fit_count),
            "adex_multiobj_gamma": heldout_gamma(fit_multi),
        }

    # ---- synthesize the diagnosis ----
    diagnosis = []
    if ceiling:
        c4 = ceiling.get(4.0, 0.0)
        diagnosis.append(f"biological ceiling Γ@4ms={c4:.2f} (median over "
                         f"{len(pairs)} repeated-sweep pairs); spike-count CV={med_cv:.2f}")
        if c4 < 0.5:
            diagnosis.append("the cell's OWN spikes are only moderately reproducible "
                             "across identical stimuli -> part of Γ≈0 is biological/metric, "
                             "not pure model failure")
    if model_block:
        mc = model_block["adex_count_fit_gamma"].get(4.0, 0.0)
        mm = model_block["adex_multiobj_gamma"].get(4.0, 0.0)
        diagnosis.append(f"AdEx held-out Γ@4ms: count-fit={mc:.2f}, multi-objective={mm:.2f}")
        if ceiling:
            diagnosis.append(f"model Γ as fraction of biological ceiling@4ms: "
                             f"{(mm / ceiling[4.0]):.0%}" if ceiling.get(4.0) else "n/a")

    with reg.run("GN2", title="Spike-timing diagnosis: fitting vs model vs biology",
                 seed=0, params={"windows_ms": WINDOWS, "dataset": "DANDI 000023"}) as run:
        metrics = {"biological_ceiling_gamma": ceiling,
                   "biological_count_cv": med_cv,
                   "n_repeated_sweep_pairs": len(pairs),
                   "model": model_block, "diagnosis": diagnosis}
        reg.log_metrics(run, metrics)
        if ceiling:
            card.record("scientific", "neural_response_agreement",
                        f"bio ceiling Γ@4ms={ceiling.get(4.0):.2f}",
                        validated_against="biological_recording",
                        note=f"repeated identical stimuli, {len(pairs)} pairs; count CV={med_cv:.2f}")
        if model_block:
            card.record("scientific", "held_out_behavior",
                        f"AdEx Γ@4ms count={model_block['adex_count_fit_gamma'].get(4.0):.2f} "
                        f"multi={model_block['adex_multiobj_gamma'].get(4.0):.2f}",
                        validated_against="biological_recording",
                        note="held-out spike coincidence; count-fit vs multi-objective fit")
        p = reg.add_artifact(run, "gn2.json")
        with open(p, "w") as fh:
            json.dump({"metrics": metrics, "pairs_sample": pairs[:10]}, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}")
    print("\n  Part A — biological reproducibility ceiling (repeated identical sweeps):")
    if pairs:
        for w in WINDOWS:
            print(f"    Γ@{w:>4}ms = {ceiling[w]:.3f}")
        print(f"    spike-count CV across repeats = {med_cv:.3f}  ({len(pairs)} pairs)")
    else:
        print("    (no repeated identical suprathreshold sweeps found)")
    if model_block:
        print(f"\n  Parts B/C — AdEx held-out Γ (cell {model_block['cell']}, "
              f"{model_block['n_heldout']} held-out sweeps):")
        print(f"    {'window':>8} {'count-fit':>10} {'multi-obj':>10}")
        for w in WINDOWS:
            print(f"    {w:>6}ms {model_block['adex_count_fit_gamma'][w]:>10.3f} "
                  f"{model_block['adex_multiobj_gamma'][w]:>10.3f}")
    print("\n  Diagnosis:")
    for d in diagnosis:
        print(f"    - {d}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
