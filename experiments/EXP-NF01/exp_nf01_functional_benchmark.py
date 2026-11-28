#!/usr/bin/env python3
"""EXP-NF01 — biological neuron functional benchmark (PRD v1.4, Workstream A).

Central question: given a subset of a particular human neuron's recordings, how
accurately can we predict its response to PREVIOUSLY UNSEEN stimulation?

Three complementary held-out tests on ONE human neuron (676839274, DANDI 000023),
each interpreted against a BIOLOGICAL REPEATABILITY CEILING (PRD §4.4) estimated
from byte-identical repeated stimuli — so error is read against the cell's own
trial-to-trial variability, not in a vacuum:

  TEST A  In-range spiking + functional battery. Hold out long-square current
          levels; predict spike count, timing (Γ), fire/no-fire, f-I
          monotonicity and adaptation. Ceiling = Γ between repeated identical
          long-square levels.
  TEST B  Cross-protocol NOVEL stimulus (works). Train subthreshold; predict the
          naturalistic-noise voltage trajectory (C1NSD1/2 — a stimulus class the
          model never saw; subthreshold in this cell). Ceiling = RMSE between the
          two byte-identical noise repeats.
  TEST C  Out-of-range stress case (honest negative). Predict the RAMP protocol,
          whose current runs far beyond the fitted range. Reported as firing
          RATE (counts are dominated by runaway extrapolation). Ceiling = Γ
          between the two identical ramps.

Models: passive -> LIF -> AdEx (numpy reference ladder). HH with squid kinetics
was shown in EXP-N01/NEURON_ENGINE.md to mispredict without human channel
kinetics + trace-level fitting; not re-run here (no new hypothesis; PRD §4.2/4.4).

Reproducing a response is electrical/functional predictive fidelity under the
tested conditions, NOT cellular/biochemical equivalence (PRD §12).

Usage:  .venv/bin/python experiments/EXP-NF01/exp_nf01_functional_benchmark.py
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

# default cell 676839274; override with argv[1] (a DANDI 000023 filename) to test
# cross-cell robustness of the findings (PRD §11 autonomous continuation).
CELL_FILE = sys.argv[1] if len(sys.argv) > 1 else "sub-676839274_ses-677060197_icephys.nwb"
DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")
TARGET_RATE = 10000.0      # Hz — downsample for simulation


def classify(stim_name: str) -> str:
    s = stim_name.upper()
    if "NSD" in s:
        return "noise"
    if "RP25" in s or "RAMP" in s:
        return "ramp"
    if "LSFINEST" in s:
        return "longsq"
    if "SUBTHRESHOLD" in s:
        return "subthr"
    if "SSTRIPLE" in s:
        return "triple"
    if "SSFINEST" in s:
        return "shortsq"
    if "CHIRP" in s:
        return "chirp"
    return "other"


def downsample(sw):
    factor = max(1, int(round(sw.rate_hz / TARGET_RATE)))
    rate = sw.rate_hz / factor
    i = np.asarray(sw.i_pA[::factor], float)
    v = np.asarray(sw.v_mV[::factor], float)
    n = min(len(i), len(v))
    i, v = i[:n], v[:n]
    bio_idx = traces.spike_indices_from_v(v, rate)
    return {"i": i, "v": v, "rate": rate, "dt_s": 1.0 / rate,
            "onset_s": sw.onset_s, "amp": round(sw.amp_pA), "dur_s": sw.dur_s,
            "stim": sw.stim_name, "proto": classify(sw.stim_name),
            "bio_idx": bio_idx, "nbio": int(len(bio_idx))}


def med(rows, key):
    vals = [r[key] for r in rows if r[key] == r[key]]
    return round(float(np.median(vals)), 3) if vals else None


def main() -> int:
    cell = nwb_loader.load_cell(os.path.join(DATA_DIR, CELL_FILE))
    passive = rec.measure_passive(cell)
    EL, vr = passive.vrest_mV, passive.vrest_mV

    groups: dict[str, list] = {}
    for sw in cell.sweeps:
        groups.setdefault(classify(sw.stim_name), []).append(downsample(sw))

    longsq = sorted(groups.get("longsq", []), key=lambda s: s["amp"])
    subthr = groups.get("subthr", [])
    ramp = groups.get("ramp", [])
    noise = groups.get("noise", [])
    if len(longsq) < 5:
        print("cell lacks required long-square protocol"); return 1

    def lif_sim(x, s):
        return traces.simulate_lif_trace(s["i"], s["dt_s"], passive, x[0], x[1], x[2])[1]

    def adex_sim(x, s):
        return traces.simulate_adex_trace(s["i"], s["dt_s"], passive, *x)[1]

    # bounds for the derivative-free (differential-evolution) spike-count fit —
    # the integer-count objective has no usable gradient, so gradient methods
    # stall at the seed (see projectv/validation/fitting.py).
    LIF_B = list(zip([EL + 2, vr - 10, 0.5], [EL + 45, vr + 5, 20.0]))
    ADEX_B = list(zip([EL + 2, vr - 10, 0.5, 0.0, 0.0, 10.0],
                      [EL + 45, vr + 5, 8.0, 10.0, 400.0, 600.0]))

    def predict(kind, params, s):
        if kind == "passive":
            return traces.simulate_passive_trace(s["i"], s["dt_s"], passive), np.array([])
        if kind == "LIF":
            return traces.simulate_lif_trace(s["i"], s["dt_s"], passive, *params)
        return traces.simulate_adex_trace(s["i"], s["dt_s"], passive, *params)

    # =====================================================================
    # TEST A — held-out long-square amplitudes: spiking + functional battery
    # =====================================================================
    test_idx = list(range(1, len(longsq), 2))          # interleaved held-out
    cv_test = [longsq[i] for i in test_idx]
    cv_train = [longsq[i] for i in range(len(longsq)) if i not in test_idx]
    lif_cv = fit_spike_model(cv_train, lif_sim, LIF_B, maxiter=6, popsize=4)
    adex_cv = fit_spike_model(cv_train, adex_sim, ADEX_B, maxiter=6, popsize=4)
    cv_fitted = {"passive": None, "LIF": lif_cv, "AdEx": adex_cv}

    # biological repeatability ceiling from repeated identical long-square levels
    ls_by_amp: dict[int, list] = {}
    for s in longsq:
        ls_by_amp.setdefault(s["amp"], []).append(s)
    ls_rep = [v for v in ls_by_amp.values() if len(v) >= 2]
    gcs, cvs = [], []
    for reps in ls_rep:
        rc = fn.repeatability_ceiling([r["bio_idx"] for r in reps], reps[0]["rate"],
                                      onset_s=reps[0]["onset_s"])
        if rc:
            if rc["mean_pairwise_gamma"] == rc["mean_pairwise_gamma"]:
                gcs.append(rc["mean_pairwise_gamma"])
            if rc["count_cv"] == rc["count_cv"]:
                cvs.append(rc["count_cv"])
    ls_ceiling = {"n_repeated_levels": len(ls_rep),
                  "gamma": round(float(np.mean(gcs)), 3) if gcs else None,
                  "count_cv": round(float(np.mean(cvs)), 3) if cvs else None}

    testA = {}
    for kind, p in cv_fitted.items():
        rows, bio_fire, mod_fire = [], [], []
        amps, mod_rate, bio_rate, adapt_bio, adapt_mod = [], [], [], [], []
        for s in cv_test:
            _V, idx = predict(kind, p, s)
            rows.append({"amp": s["amp"], "nbio": s["nbio"], "nmodel": int(len(idx)),
                         "count_err": abs(int(len(idx)) - s["nbio"]),
                         "gamma": traces.gamma_coincidence(s["bio_idx"], idx, s["rate"])})
            bio_fire.append(s["nbio"] > 0); mod_fire.append(len(idx) > 0)
            amps.append(s["amp"])
            bio_rate.append(s["nbio"] / s["dur_s"]); mod_rate.append(len(idx) / s["dur_s"])
            ab = fn.isi_adaptation_index(s["bio_idx"] / s["rate"])
            am = fn.isi_adaptation_index(idx / s["rate"])
            if ab is not None:
                adapt_bio.append(ab)
            if am is not None:
                adapt_mod.append(am)
        testA[kind] = {
            "median_count_err": med(rows, "count_err"),
            "median_gamma": med(rows, "gamma"),
            "firing_decision": fn.firing_decision(bio_fire, mod_fire),
            "fi_monotonic_model": fn.fi_monotonicity(amps, mod_rate),
            "fi_monotonic_bio": fn.fi_monotonicity(amps, bio_rate),
            "median_adapt_bio": round(float(np.median(adapt_bio)), 3) if adapt_bio else None,
            "median_adapt_model": round(float(np.median(adapt_mod)), 3) if adapt_mod else None,
            "rows": rows,
        }
    tr_amp = [s["amp"] for s in cv_train]; tr_cnt = [s["nbio"] for s in cv_train]
    base_near = fn.baseline_nearest_amp(tr_amp, tr_cnt, [s["amp"] for s in cv_test])
    testA_baselines = {
        "nearest_amp_count_err": round(float(np.median(
            [abs(b - s["nbio"]) for b, s in zip(base_near, cv_test)])), 2),
        "no_spike_count_err": round(float(np.median([s["nbio"] for s in cv_test])), 2)}

    # =====================================================================
    # TEST B — held-out NATURALISTIC NOISE subthreshold voltage (cross-protocol)
    # =====================================================================
    testB = None
    if len(noise) >= 2:
        by_stim: dict[str, list] = {}
        for s in noise:
            by_stim.setdefault(s["stim"], []).append(s)
        rep_rmse = []
        for reps in by_stim.values():
            if len(reps) >= 2:
                n = min(len(r["v"]) for r in reps)
                vs = np.array([r["v"][:n] for r in reps])
                mean_v = vs.mean(axis=0)
                for r in reps:
                    rep_rmse.append(float(np.sqrt(np.mean((r["v"][:n] - mean_v) ** 2))))
        within_rmse = round(float(np.mean(rep_rmse)), 3) if rep_rmse else None
        model_rmse, flat_rmse, corrs = [], [], []
        for s in noise:
            V = traces.simulate_passive_trace(s["i"], s["dt_s"], passive)
            n = min(len(V), len(s["v"]))
            model_rmse.append(float(np.sqrt(np.mean((V[:n] - s["v"][:n]) ** 2))))
            flat_rmse.append(float(np.sqrt(np.mean((passive.vrest_mV - s["v"][:n]) ** 2))))
            if np.std(V[:n]) > 0 and np.std(s["v"][:n]) > 0:
                corrs.append(float(np.corrcoef(V[:n], s["v"][:n])[0, 1]))
        testB = {"passive_rmse_mV": round(float(np.median(model_rmse)), 3),
                 "flat_vrest_rmse_mV": round(float(np.median(flat_rmse)), 3),
                 "passive_vs_bio_corr": round(float(np.median(corrs)), 3) if corrs else None,
                 "within_cell_ceiling_rmse_mV": within_rmse,
                 "n_noise_sweeps": len(noise)}

    # =====================================================================
    # TEST C — RAMP out-of-range stress case (reuse the long-square fit; the ramp
    # is held out from training either way)
    # =====================================================================
    testC = None
    if ramp:
        full = cv_fitted
        train_max = max(s["amp"] for s in longsq)
        ramp_peak = float(max(np.max(s["i"]) for s in ramp))
        ramp_ceiling = fn.repeatability_ceiling(
            [s["bio_idx"] for s in ramp], ramp[0]["rate"],
            onset_s=ramp[0]["onset_s"]) if len(ramp) >= 2 else None
        per = {}
        for kind, p in full.items():
            rb, rm = [], []
            for s in ramp:
                _V, idx = predict(kind, p, s)
                rb.append(s["nbio"] / s["dur_s"]); rm.append(len(idx) / s["dur_s"])
            per[kind] = {"bio_rate_hz": round(float(np.mean(rb)), 2),
                         "model_rate_hz": round(float(np.mean(rm)), 2)}
        testC = {"train_max_pA": round(train_max), "ramp_peak_pA": round(ramp_peak),
                 "extrapolation_factor": round(ramp_peak / max(1, train_max), 1),
                 "per_model_rate": per,
                 "bio_timing_ceiling_gamma": round(ramp_ceiling["mean_pairwise_gamma"], 3) if ramp_ceiling else None,
                 "bio_count_cv": round(ramp_ceiling["count_cv"], 3) if ramp_ceiling else None}

    # ---- register + scorecard -------------------------------------------
    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title=f"EXP-NF01 functional benchmark ({cell.specimen})")
    with reg.run("EXP-NF01", title="Biological neuron functional benchmark (held-out protocols)",
                 seed=0, params={"specimen": cell.specimen, "species": cell.species,
                                 "dataset": "DANDI 000023", "sim_rate_hz": TARGET_RATE,
                                 "passive": {k: round(v, 2) for k, v in passive.__dict__.items()},
                                 "n_longsq": len(longsq), "n_ramp": len(ramp),
                                 "n_noise": len(noise), "n_subthr": len(subthr),
                                 "n_train_longsq": len(cv_train), "n_heldout_longsq": len(cv_test)}) as run:
        metrics = {
            "cell": cell.specimen,
            "testA_longsq_heldout": {"per_model": {k: {kk: vv for kk, vv in v.items() if kk != "rows"}
                                                   for k, v in testA.items()},
                                     "baselines": testA_baselines,
                                     "biological_ceiling": ls_ceiling,
                                     "rows": {k: v["rows"] for k, v in testA.items()}},
            "testB_noise_subthreshold": testB,
            "testC_ramp_stress": testC,
            "fitted_params": {"lif_cv": list(lif_cv), "adex_cv": list(adex_cv)},
        }
        reg.log_metrics(run, metrics)

        for kind in ("passive", "LIF", "AdEx"):
            t = testA[kind]
            card.record("scientific", f"longsq_heldout_{kind}",
                        f"count_err={t['median_count_err']} gamma={t['median_gamma']} "
                        f"fire_acc={t['firing_decision']['accuracy']:.2f}",
                        validated_against="biological_recording",
                        note=f"held-out long-square; bio timing ceiling gamma={ls_ceiling['gamma']}; "
                             f"adapt bio/model={t['median_adapt_bio']}/{t['median_adapt_model']}")
        if testB:
            card.record("scientific", "noise_subthreshold_passive",
                        f"passive_rmse={testB['passive_rmse_mV']}mV flat={testB['flat_vrest_rmse_mV']}mV "
                        f"corr={testB['passive_vs_bio_corr']}",
                        validated_against="biological_recording",
                        note=f"held-out naturalistic NOISE; within-cell ceiling "
                             f"{testB['within_cell_ceiling_rmse_mV']}mV")
        if testC:
            card.record("scientific", "ramp_extrapolation_stress",
                        f"bio {testC['per_model_rate']['AdEx']['bio_rate_hz']}Hz vs "
                        f"AdEx {testC['per_model_rate']['AdEx']['model_rate_hz']}Hz",
                        validated_against="biological_recording",
                        note=f"out-of-range: ramp peak {testC['ramp_peak_pA']}pA = "
                             f"{testC['extrapolation_factor']}x train max; simple models over-fire")
        p = reg.add_artifact(run, "exp_nf01.json")
        with open(p, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    # ---- report ---------------------------------------------------------
    print(f"\nRun {run.run_id}  status={run.status}")
    print(f"  cell {cell.specimen} ({cell.species}); passive Rin={passive.rin_Mohm:.0f}MΩ "
          f"tau={passive.tau_ms:.1f}ms vrest={passive.vrest_mV:.1f}mV")
    print(f"  TEST A train={len(cv_train)} long-square, held-out={len(cv_test)}")
    print(f"\n  TEST A — held-out long-square (spiking + functional):")
    print(f"    {'model':8} {'count_err':>9} {'gamma':>7} {'fire_acc':>8} {'adapt(bio/mod)':>16}")
    for kind in ("passive", "LIF", "AdEx"):
        t = testA[kind]
        print(f"    {kind:8} {str(t['median_count_err']):>9} {str(t['median_gamma']):>7} "
              f"{t['firing_decision']['accuracy']:>8.2f} "
              f"{str(t['median_adapt_bio'])+'/'+str(t['median_adapt_model']):>16}")
    print(f"    baselines: nearest-amp count_err={testA_baselines['nearest_amp_count_err']} "
          f"no-spike={testA_baselines['no_spike_count_err']}")
    print(f"    BIOLOGICAL ceiling (repeated levels): gamma={ls_ceiling['gamma']} "
          f"count_cv={ls_ceiling['count_cv']} ({ls_ceiling['n_repeated_levels']} levels)")
    if testB:
        print(f"\n  TEST B — held-out NOISE subthreshold voltage:")
        print(f"    passive RMSE={testB['passive_rmse_mV']}mV  flat-Vrest={testB['flat_vrest_rmse_mV']}mV  "
              f"corr={testB['passive_vs_bio_corr']}")
        print(f"    within-cell reproducibility ceiling RMSE={testB['within_cell_ceiling_rmse_mV']}mV")
    if testC:
        print(f"\n  TEST C — RAMP out-of-range stress (peak {testC['ramp_peak_pA']}pA = "
              f"{testC['extrapolation_factor']}x train max):")
        for kind in ("passive", "LIF", "AdEx"):
            r = testC['per_model_rate'][kind]
            print(f"    {kind:8} bio={r['bio_rate_hz']}Hz model={r['model_rate_hz']}Hz")
        print(f"    bio timing ceiling gamma={testC['bio_timing_ceiling_gamma']} "
              f"count_cv={testC['bio_count_cv']} (neuron itself irreproducible on long ramp)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
