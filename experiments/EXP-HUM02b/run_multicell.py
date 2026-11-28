#!/usr/bin/env python3
"""EXP-HUM02b — generality of the adaptation (AdEx-over-LIF) advantage across cells.

EXP-HUM02 established, on ONE human cortical neuron (DANDI 000023 cell 676839274), that AdEx
beats LIF on a genuinely novel high-drive extrapolation condition (E2) while the two are
indistinguishable on in-range interpolation (E1). A single high-drive protocol on a single
cell does NOT establish that adaptation is *generally* more faithful than a non-adaptive
integrator. EXP-HUM02b tests whether that held-out advantage GENERALISES across MULTIPLE,
independently-recorded human neurons and their distinct long-square stimulation protocols.

Method (reuses the validated EXP-HUM02 machinery WITHOUT modification):
  * The scored task, its amplitude-disjoint train / E1-interpolation / E2-extrapolation split,
    the candidates (LIF, AdEx, resting-null), the passive measurement, the trace simulators,
    and the held-out leakage check all come from `obri_rc.tasks_human` / `projectv.*` by import.
  * `obri_rc.tasks_human.pick_cell` selects the single best cell in a data directory. To run
    the SAME task per-cell, we point it at a one-file directory (a symlink to one NWB) for each
    cell that passes the validated EXP-HUM02 selection filter (enough suprathreshold + sub-
    threshold sweeps, a sane measured passive). Cells that fail that filter (degenerate passive,
    no subthreshold sweeps, too little firing) are excluded for the SAME reasons EXP-HUM02
    excludes them, and reported.
  * We ADD an HH candidate (N2 conductance rung) that reuses `projectv.cellular.hh_neuron`
    (NEURON backend), fit with the SAME spike-count objective as LIF/AdEx. HH is a known-fragile
    rung (squid kinetics, high-Rin human cells near rheobase); where it fails to engage firing
    we record that honestly rather than hide it.

E3 stays not_evaluable for every cell and candidate: these are biological neurons whose true
biophysics is unknown. This is held-out biological PREDICTION, not mechanistic reconstruction.

Honest nulls / mixed results are the valuable scientific outcome: the claim "adaptation improves
fidelity" only holds if it survives multiple independent cells.

Run: .venv/bin/python experiments/EXP-HUM02b/run_multicell.py [--no-hh]
"""
from __future__ import annotations

import glob
import json
import os
import sys
import tempfile
import time
import warnings

warnings.filterwarnings("ignore")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import numpy as np  # noqa: E402

from obri_rc import VERSION, scoring  # noqa: E402
from obri_rc.interface import Reconstructor  # noqa: E402
from obri_rc.tasks_human import (  # noqa: E402
    AdExHumanReconstructor, HumanNeuronElectricalTask, LIFHumanReconstructor,
    RestingNullReconstructor, _passive_from)
from projectv.cellular import hh_neuron, traces  # noqa: E402
from scipy.optimize import least_squares  # noqa: E402

DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")


# --------------------------------------------------------------------------- HH candidate (N2)
class HHHumanReconstructor(Reconstructor):
    """Hodgkin-Huxley conductance-based candidate (the N2 rung of the complexity ladder).

    Reuses projectv.cellular.hh_neuron.simulate_hh_trace (NEURON backend). Passive geometry is
    set from the measured passive core; the active Na/K densities (gnabar, gkbar) are the two
    fit parameters, calibrated to the spike COUNTS of the suprathreshold TRAINING sweeps — the
    SAME objective as the LIF/AdEx candidates. Mirrors the HH seeding/bounds of EXP-N01/N02
    (seed high and let the optimizer tune down, since a spike-count objective has no gradient
    while stuck at 0 spikes). No mechanisms exposed -> E3 not_evaluable (biology)."""
    name = "HH"

    def __init__(self, max_nfev: int = 40):
        self.max_nfev = max_nfev
        self.fit_ok = False
        self.fit_note = ""

    def fit(self, observations, metadata):
        self.passive = _passive_from(observations)
        train = [s for s in observations["train_sweeps"] if s["nbio"] > 0]
        self._train = train
        x0 = [0.6, 0.08]
        lb = [0.05, 0.01]
        ub = [2.0, 0.5]
        try:
            res = least_squares(self._resid, x0, bounds=(lb, ub),
                                max_nfev=self.max_nfev)
            self.params = res.x
            # record whether HH actually engages firing on the training set
            total_model = sum(len(self._sim(self.params, s["i"], s["dt_s"])[1])
                              for s in train)
            total_bio = sum(s["nbio"] for s in train)
            self.fit_ok = total_model > 0
            self.fit_note = (f"train model spikes={total_model} vs bio={total_bio}; "
                             f"gnabar={self.params[0]:.3f} gkbar={self.params[1]:.3f}")
        except Exception as exc:  # NEURON instability -> documented failure, not a crash
            self.params = np.array(x0)
            self.fit_ok = False
            self.fit_note = f"HH fit raised {type(exc).__name__}: {exc}"

    def _resid(self, x):
        return [len(self._sim(x, s["i"], s["dt_s"])[1]) - s["nbio"] for s in self._train]

    def _sim(self, x, i_pA, dt_s):
        return hh_neuron.simulate_hh_trace(np.asarray(i_pA, float), dt_s, self.passive,
                                           float(x[0]), float(x[1]))

    def predict(self, stimulus, dt, perturbation=None):
        return self._sim(self.params, np.asarray(stimulus, float), dt)[0]

    def report_mechanisms(self):
        return None


# --------------------------------------------------------------------------- per-cell driver
def _single_cell_task(nwb_path: str) -> HumanNeuronElectricalTask:
    """Construct the SAME EXP-HUM02 task but constrained to ONE cell, by pointing pick_cell at
    a one-file directory. Reuses tasks_human.py entirely (no edits)."""
    tmp = tempfile.mkdtemp(prefix="hum02b_cell_")
    link = os.path.join(tmp, os.path.basename(nwb_path))
    os.symlink(os.path.abspath(nwb_path), link)
    # HumanNeuronElectricalTask caches per data_dir in tasks_human._CELL_CACHE; distinct tmp
    # dirs keep cells independent.
    return HumanNeuronElectricalTask(data_dir=tmp)


def _level_metrics(level: dict) -> dict | None:
    """Pull the comparable scalar metrics from an E1/E2 aggregate dict, or None if n/a."""
    if not isinstance(level, dict) or scoring.NOT_EVALUABLE in level:
        return None
    return {"corr": level.get("corr"), "nrmse": level.get("nrmse"),
            "sub_rmse_mV": level.get("sub_rmse_mV"),
            "spike_count_mae": level.get("spike_count_mae"),
            "n_heldout": level.get("n_heldout"),
            "held_out_amps_pA": level.get("held_out_amps_pA")}


def run_cell(nwb_path: str, use_hh: bool = True) -> dict:
    task = _single_cell_task(nwb_path)
    ok, reason = task.held_out_leakage_check()

    candidates = [("resting-null", RestingNullReconstructor),
                  ("LIF", LIFHumanReconstructor),
                  ("AdEx", AdExHumanReconstructor)]
    if use_hh:
        candidates.append(("HH", HHHumanReconstructor))

    per_candidate = {}
    hh_meta = {}
    for cname, cfac in candidates:
        t0 = time.perf_counter()
        cand = cfac()
        card = task.evaluate(cand)
        dt = time.perf_counter() - t0
        per_candidate[cname] = {
            "E1": _level_metrics(card["E1_output"]),
            "E2": _level_metrics(card["E2_functional"]),
            "E3": "not_evaluable",
            "wall_s": round(dt, 2),
            "raw_E1": card["E1_output"], "raw_E2": card["E2_functional"]}
        if cname == "HH":
            hh_meta = {"fit_ok": cand.fit_ok, "fit_note": cand.fit_note}

    return {
        "cell": task._cell_id, "species": task._species,
        "step_dur_s": task._dur_s,
        "passive": {k: round(float(v), 3) for k, v in task._passive.__dict__.items()},
        "n_train_sweeps": len(task._train),
        "n_e1_sweeps": len(task._test),
        "n_e2_sweeps": len(task._extrap),
        "train_amps_pA": sorted(s["amp"] for s in task._train if s["nbio"] > 0),
        "e1_amps_pA": sorted(s["amp"] for s in task._test),
        "e2_amps_pA": sorted(s["amp"] for s in task._extrap),
        "train_max_amp_pA": task._train_max_amp,
        "leakage_check": {"passed": ok, "reason": reason},
        "hh_meta": hh_meta,
        "candidates": per_candidate}


# --------------------------------------------------------------------------- aggregation
# Lower-is-better metrics (prediction error); corr is higher-is-better.
LOWER_BETTER = ("nrmse", "sub_rmse_mV", "spike_count_mae")


def _bootstrap_ci(vals, n_boot=5000, seed=0):
    v = np.asarray([x for x in vals if x is not None and np.isfinite(x)], float)
    if len(v) == 0:
        return {"n": 0, "mean": None, "std": None, "ci95": [None, None]}
    rng = np.random.default_rng(seed)
    boot = [rng.choice(v, len(v), replace=True).mean() for _ in range(n_boot)]
    return {"n": int(len(v)), "mean": float(v.mean()), "std": float(v.std()),
            "ci95": [float(np.percentile(boot, 2.5)), float(np.percentile(boot, 97.5))]}


# per-metric "tie" tolerances (absolute); within tolerance => a tie, not a win/loss.
TIE_TOL = {"nrmse": 0.02, "sub_rmse_mV": 0.3, "spike_count_mae": 0.5, "corr": 0.02}


def _winner(adex_v, lif_v, metric):
    """Return +1 if AdEx better, -1 if LIF better, 0 tie (or missing)."""
    if adex_v is None or lif_v is None or not (np.isfinite(adex_v) and np.isfinite(lif_v)):
        return None
    tol = TIE_TOL.get(metric, 0.0)
    diff = adex_v - lif_v
    if abs(diff) <= tol:
        return 0
    if metric in LOWER_BETTER:
        return 1 if diff < 0 else -1
    return 1 if diff > 0 else -1          # corr: higher better


def aggregate(cells: list[dict]) -> dict:
    """Across-cell AdEx-vs-LIF comparison for E1 and E2, per metric, with uncertainty."""
    out = {}
    metrics = ("nrmse", "sub_rmse_mV", "spike_count_mae", "corr")
    for cond in ("E1", "E2"):
        cond_block = {}
        for m in metrics:
            adex_vals, lif_vals, hh_vals, adv  = [], [], [], []
            tally = {"adex_win": 0, "tie": 0, "lif_win": 0, "n": 0}
            per_cell = []
            for c in cells:
                a = c["candidates"].get("AdEx", {}).get(cond)
                l = c["candidates"].get("LIF", {}).get(cond)
                h = c["candidates"].get("HH", {}).get(cond) if "HH" in c["candidates"] else None
                av = a.get(m) if a else None
                lv = l.get(m) if l else None
                hv = h.get(m) if h else None
                adex_vals.append(av); lif_vals.append(lv); hh_vals.append(hv)
                w = _winner(av, lv, m)
                # AdEx advantage = improvement over LIF (sign so that +ve = AdEx better)
                if av is not None and lv is not None and np.isfinite(av) and np.isfinite(lv):
                    adv_val = (lv - av) if m in LOWER_BETTER else (av - lv)
                    adv.append(adv_val)
                else:
                    adv_val = None
                if w is not None:
                    tally["n"] += 1
                    tally["adex_win" if w > 0 else ("lif_win" if w < 0 else "tie")] += 1
                per_cell.append({"cell": c["cell"], "adex": av, "lif": lv, "hh": hv,
                                 "winner": {1: "AdEx", 0: "tie", -1: "LIF"}.get(w),
                                 "adex_advantage": adv_val})
            cond_block[m] = {
                "adex_mean": _bootstrap_ci(adex_vals), "lif_mean": _bootstrap_ci(lif_vals),
                "hh_mean": _bootstrap_ci(hh_vals),
                "adex_advantage_over_lif": _bootstrap_ci(adv),
                "tally": tally, "per_cell": per_cell}
        out[cond] = cond_block
    return out


def _verdict(agg: dict, n_cells: int) -> dict:
    """Headline read: does the AdEx advantage generalise, per condition x key metric?"""
    verdicts = {}
    for cond in ("E1", "E2"):
        for m in ("nrmse", "spike_count_mae"):
            t = agg[cond][m]["tally"]
            ci = agg[cond][m]["adex_advantage_over_lif"]["ci95"]
            mean = agg[cond][m]["adex_advantage_over_lif"]["mean"]
            if t["n"] == 0:
                verdict = "no_evaluable_cells"
            elif t["adex_win"] == t["n"]:
                verdict = "AdEx wins on ALL cells"
            elif t["adex_win"] > t["lif_win"] and t["lif_win"] == 0:
                verdict = "AdEx wins or ties (never loses)"
            elif t["adex_win"] > t["lif_win"]:
                verdict = "AdEx wins on most cells (mixed)"
            elif t["adex_win"] == t["lif_win"]:
                verdict = "split / no consistent winner"
            else:
                verdict = "LIF wins on most cells"
            ci_excludes_zero = (ci[0] is not None and ci[1] is not None
                                and (ci[0] > 0 or ci[1] < 0))
            verdicts[f"{cond}_{m}"] = {
                "verdict": verdict, "tally": t,
                "mean_adex_advantage": mean, "ci95": ci,
                "ci_excludes_zero": bool(ci_excludes_zero)}
    return verdicts


def main() -> int:
    use_hh = "--no-hh" not in sys.argv
    nwbs = sorted(glob.glob(os.path.join(DATA_DIR, "*.nwb")))
    print(f"EXP-HUM02b multi-cell generality — benchmark {VERSION['benchmark']}")
    print(f"data: {DATA_DIR}  ({len(nwbs)} NWB files)  HH={'on' if use_hh else 'off'}\n")

    cells, skipped = [], []
    for path in nwbs:
        base = os.path.basename(path)
        try:
            res = run_cell(path, use_hh=use_hh)
        except RuntimeError as exc:
            skipped.append({"file": base, "reason": str(exc)})
            print(f"  SKIP {base}: {exc}")
            continue
        except Exception as exc:  # pragma: no cover
            skipped.append({"file": base, "reason": f"{type(exc).__name__}: {exc}"})
            print(f"  SKIP {base}: {type(exc).__name__}: {exc}")
            continue
        cells.append(res)
        a = res["candidates"]["AdEx"]; l = res["candidates"]["LIF"]
        print(f"  cell {res['cell']}: train={res['train_amps_pA']} "
              f"E1={res['e1_amps_pA']} E2={res['e2_amps_pA']} leak_ok={res['leakage_check']['passed']}")
        for cond in ("E1", "E2"):
            la, ll = l[cond], a[cond]
            if la and ll:
                print(f"      {cond}: LIF nrmse={la['nrmse']:.3f} spkMAE={la['spike_count_mae']:.2f} | "
                      f"AdEx nrmse={ll['nrmse']:.3f} spkMAE={ll['spike_count_mae']:.2f}")
        if use_hh and res["hh_meta"]:
            print(f"      HH: fit_ok={res['hh_meta']['fit_ok']} ({res['hh_meta']['fit_note']})")

    clean = [c for c in cells if c["leakage_check"]["passed"]]
    flagged = [c["cell"] for c in cells if not c["leakage_check"]["passed"]]
    agg = aggregate(cells) if cells else {}
    verdict = _verdict(agg, len(cells)) if cells else {}
    # Sensitivity: re-aggregate over only the leak-clean cells. The flagged cell's overlap is
    # STIMULUS-CURRENT only (a repeated rheobase-adjacent amplitude recorded twice: once firing
    # -> held-out, once not -> training); the held-out VOLTAGE never leaks, and an input-only
    # overlap is identical for LIF and AdEx, so the AdEx-vs-LIF contrast is unaffected. We still
    # report the clean-only aggregate so no conclusion hinges on the flagged cell.
    agg_clean = aggregate(clean) if clean else {}
    verdict_clean = _verdict(agg_clean, len(clean)) if clean else {}

    artifact = {
        "benchmark_version": VERSION,
        "experiment": "EXP-HUM02b",
        "question": ("Does the EXP-HUM02 AdEx-over-LIF held-out advantage GENERALISE across "
                     "multiple independently-recorded human neurons and stimulation protocols?"),
        "dataset": "DANDI 000023 (human Patch-seq, Allen Institute)",
        "n_cells_used": len(cells),
        "cells_used": [c["cell"] for c in cells],
        "selection": ("validated EXP-HUM02 pick_cell filter: >=4 suprathreshold + >=2 "
                      "subthreshold sweeps, max spike count >=5, measured passive "
                      "10<=Rin<=2000 MOhm and 3<=tau<=150 ms"),
        "skipped": skipped,
        "scope": ("Held-out biological PREDICTION (electrical). E3 mechanistic is "
                  "not_evaluable for every cell/candidate (biological; true biophysics "
                  "unknown). NOT mechanistic reconstruction."),
        "leak_flagged_cells": flagged,
        "leak_note": ("Flagged cells have a STIMULUS-CURRENT-only overlap between a held-out "
                      "sweep and a training sweep (a repeated rheobase-adjacent amplitude "
                      "recorded twice: once suprathreshold -> held-out, once subthreshold -> "
                      "training). Held-out VOLTAGE never leaks, and an input-only overlap is "
                      "symmetric across candidates, so the AdEx-vs-LIF contrast is unaffected. "
                      "A leak-clean sensitivity aggregate is reported alongside the full one."),
        "per_cell": cells,
        "aggregate_adex_vs_lif": agg,
        "verdict": verdict,
        "n_cells_leak_clean": len(clean),
        "cells_leak_clean": [c["cell"] for c in clean],
        "aggregate_adex_vs_lif_leak_clean": agg_clean,
        "verdict_leak_clean": verdict_clean}

    out = os.path.join(os.path.dirname(__file__), "result_multicell.json")
    with open(out, "w") as fh:
        json.dump(artifact, fh, indent=2, default=float)

    def _print_verdict(title, vd, n):
        print(f"\n=== {title} (AdEx vs LIF across {n} cells) ===")
        for key, v in vd.items():
            ci = v["ci95"]
            ci_s = (f"[{ci[0]:+.3f}, {ci[1]:+.3f}]" if ci[0] is not None else "[n/a]")
            print(f"  {key:22} {v['verdict']:28} "
                  f"tally(adex/tie/lif)={v['tally']['adex_win']}/{v['tally']['tie']}/{v['tally']['lif_win']} "
                  f"mean_adv={v['mean_adex_advantage'] if v['mean_adex_advantage'] is None else round(v['mean_adex_advantage'],3)} "
                  f"CI95={ci_s} ci_excl_0={v['ci_excludes_zero']}")

    _print_verdict("FULL AGGREGATE", verdict, len(cells))
    if flagged:
        print(f"\n(leak-flagged cells, stimulus-current overlap only: {flagged})")
        _print_verdict("LEAK-CLEAN SENSITIVITY", verdict_clean, len(clean))
    print(f"\nwrote {os.path.relpath(out, ROOT)}")
    print("status=completed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
