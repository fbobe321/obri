#!/usr/bin/env python3
"""EXP-D05 — Human-neuron functional digital twin (Track D, FR-D05/D06).

Fits LIF and adaptive-exponential (AdEx) models to a SUBSET of each human
neuron's current-clamp f-I sweeps (DANDI 000023 Patch-seq) and predicts
held-out sweeps, versus a simple linear-f-I baseline. To avoid cherry-picking,
the experiment runs over ALL usable downloaded cells and reports the aggregate
(median held-out RMSE per model + win counts), not a single hand-picked cell.

Success criterion (PRD V1.1): held-out biological prediction beating simple
electrical baselines. Validation target is a LIVING human cell's recordings ->
scorecard `validated_against=biological_recording`. A good fit is functional
prediction, NOT recovery of the cell's channels or chemistry.

Usage:  .venv/bin/python experiments/living_brain/exp_d05_human_neuron_twin.py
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

from projectv.living import nwb_loader, reconstruction as rec  # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard  # noqa: E402

DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")


def clean_fi(cell):
    """Return (dur_s, [(amp_pA, rate_Hz)]) for the BEST long-square protocol.

    Human Patch-seq files contain several step protocols. We pick the duration
    bin with the best suprathreshold coverage (most firing amplitudes, then
    highest max rate) rather than the modal bin — the modal bin is usually
    dominated by subthreshold sweeps and misses the robustly-firing protocol.
    Duplicate amplitudes are averaged.
    """
    pos = [s for s in cell.long_square_sweeps(min_dur_s=0.5) if s.amp_pA > 0]
    if not pos:
        return None, []
    bins: dict[float, list] = {}
    for s in pos:
        bins.setdefault(round(s.dur_s, 1), []).append(s)
    best = None
    for dur, sws in bins.items():
        byamp: dict[int, list] = {}
        for s in sws:
            byamp.setdefault(round(s.amp_pA), []).append(
                len(s.spike_times_s()) / s.dur_s)
        fi = [(float(a), float(np.mean(rs))) for a, rs in sorted(byamp.items())]
        n_supra = sum(1 for a, r in fi if r > 0)
        max_r = max((r for a, r in fi), default=0.0)
        score = (n_supra, max_r)
        if best is None or score > best[0]:
            best = (score, dur, fi)
    return best[1], best[2]


def usable_cells(min_supra: int = 4):
    """Downloaded recordings whose best long-square protocol has enough
    suprathreshold points for a fit/held-out split. Yields (cell, dur, fi)."""
    for path in sorted(glob.glob(os.path.join(DATA_DIR, "*.nwb"))):
        try:
            cell = nwb_loader.load_cell(path)
        except Exception:
            continue
        dur, fi = clean_fi(cell)
        if dur is not None and sum(1 for a, r in fi if r > 0) >= min_supra:
            yield cell, dur, fi


def adaptation_index(spike_times: np.ndarray) -> float | None:
    if len(spike_times) < 3:
        return None
    isi = np.diff(spike_times)
    return float(np.mean((isi[1:] - isi[:-1]) / (isi[1:] + isi[:-1])))


def fit_eval_cell(cell, dur, fi) -> dict:
    """Fit LIF/AdEx/linear to a fit subset; return per-cell held-out metrics."""
    passive = rec.measure_passive(cell)
    supra_sorted = sorted((a, r) for a, r in fi if r > 0)
    test_idx = set(range(1, len(supra_sorted), 2))          # interleaved held-out
    fit_pts = [p for i, p in enumerate(supra_sorted) if i not in test_idx]
    test_pts = [p for i, p in enumerate(supra_sorted) if i in test_idx]
    sub_fit = [(a, 0.0) for a, r in fi if r == 0]           # subthreshold -> rheobase
    fit_amps = [a for a, r in fit_pts] + [a for a, r in sub_fit]
    fit_rates = [r for a, r in fit_pts] + [0.0 for _ in sub_fit]
    rheobase = supra_sorted[0][0]

    lif = rec.fit_lif(passive, fit_amps, fit_rates, dur_s=dur, rheobase_pA=rheobase)
    adex = rec.fit_adex(passive, fit_amps, fit_rates, dur_s=dur, rheobase_pA=rheobase)
    lin = rec.fit_linear(fit_amps, fit_rates)

    def rmse(predict):
        return float(np.sqrt(np.mean([(predict(a) - r) ** 2 for a, r in test_pts])))

    rmse_lif = rmse(lambda a: rec.rate_hz(rec.simulate_lif(
        a, passive, lif["vth_mV"], lif["vreset_mV"], lif["tref_ms"], dur_s=dur), dur))
    rmse_adex = rmse(lambda a: rec.rate_hz(rec.simulate_adex(
        a, passive, adex["vth_mV"], adex["vreset_mV"], adex["DeltaT_mV"],
        adex["a_nS"], adex["b_pA"], adex["tauw_ms"], dur_s=dur), dur))
    rmse_lin = rmse(lambda a: rec.predict_linear(lin, a))

    strong = [s for s in cell.long_square_sweeps()
              if abs(round(s.dur_s, 1) - dur) < 0.05 and s.amp_pA > 0]
    bio_adapt = None
    if strong:
        bio_adapt = adaptation_index(max(strong, key=lambda s: s.amp_pA).spike_times_s())

    return {"specimen": cell.specimen, "dur_s": dur,
            "passive": {k: round(v, 2) for k, v in passive.__dict__.items()},
            "n_fit": len(fit_pts), "n_heldout": len(test_pts),
            "heldout_amps": [a for a, r in test_pts],
            "rmse": {"linear": rmse_lin, "LIF": rmse_lif, "AdEx": rmse_adex},
            "best": min(("linear", rmse_lin), ("LIF", rmse_lif), ("AdEx", rmse_adex),
                        key=lambda x: x[1])[0],
            "bio_adaptation": bio_adapt, "fi": fi}


def main() -> int:
    cells = list(usable_cells(min_supra=4))
    if not cells:
        print("No usable cells (need >=4 suprathreshold long-square points)."); return 1

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "living_brain"))
    card = Scorecard(title="EXP-D05 human-neuron twin (aggregate over cells)")

    with reg.run("EXP-D05", title="Human-neuron functional twin: LIF/AdEx vs linear baseline",
                 seed=0, params={"dataset": "DANDI 000023", "n_cells": len(cells),
                                 "models": ["linear", "LIF", "AdEx"],
                                 "split": "interleaved held-out f-I"}) as run:
        per_cell = [fit_eval_cell(c, d, fi) for c, d, fi in cells]
        models = ["linear", "LIF", "AdEx"]
        med = {m: float(np.median([c["rmse"][m] for c in per_cell])) for m in models}
        wins = {m: sum(1 for c in per_cell if c["best"] == m) for m in models}
        bio_adapts = [c["bio_adaptation"] for c in per_cell if c["bio_adaptation"] is not None]
        median_bio_adapt = float(np.median(bio_adapts)) if bio_adapts else None
        best_overall = min(models, key=lambda m: med[m])

        metrics = {
            "n_cells": len(per_cell),
            "median_heldout_rmse_Hz": {m: round(med[m], 3) for m in models},
            "win_counts": wins,
            "median_biological_adaptation": round(median_bio_adapt, 3)
            if median_bio_adapt is not None else None,
            "finding": ("linear baseline NOT beaten by rate-only IF fits"
                        if best_overall == "linear"
                        else f"{best_overall} beats the linear baseline"),
        }
        reg.log_metrics(run, metrics)

        card.record("scientific", "held_out_behavior",
                    f"median RMSE linear={med['linear']:.2f} LIF={med['LIF']:.2f} AdEx={med['AdEx']:.2f} Hz",
                    validated_against="biological_recording",
                    note=f"held-out f-I over {len(per_cell)} human cells; best={best_overall}")
        card.record("learning_ai", "advantage_over_random_baseline",
                    round(med["linear"] - min(med["LIF"], med["AdEx"]), 3),
                    validated_against="biological_recording",
                    note="median held-out RMSE: linear minus best IF model "
                         "(negative => IF worse than trivial baseline)")
        card.record("scientific", "neural_response_agreement",
                    f"median biological adaptation={median_bio_adapt}",
                    validated_against="biological_recording",
                    note="within-sweep adaptation present in cells; LIF structurally 0")

        cmp_path = reg.add_artifact(run, "exp_d05.json")
        with open(cmp_path, "w") as fh:
            json.dump({"metrics": metrics, "per_cell": per_cell}, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  | {len(per_cell)} human cells")
    print(f"  median held-out f-I RMSE (Hz): "
          f"linear={med['linear']:.2f}  LIF={med['LIF']:.2f}  AdEx={med['AdEx']:.2f}")
    print(f"  win counts: {wins}")
    print(f"  median biological within-sweep adaptation: {median_bio_adapt}  (LIF structurally = 0)")
    print(f"  finding: {metrics['finding']}")
    for c in per_cell:
        print(f"    {c['specimen']}: lin={c['rmse']['linear']:.2f} "
              f"LIF={c['rmse']['LIF']:.2f} AdEx={c['rmse']['AdEx']:.2f} best={c['best']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
