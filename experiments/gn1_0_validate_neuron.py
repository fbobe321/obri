#!/usr/bin/env python3
"""G-N1.0 — baseline human-neuron model + biological validation.

Fits a reduced single-compartment model's PASSIVE properties (Vrest, Rin, τ) to
the measured values of Allen human neuron 508279351, then PREDICTS its
suprathreshold behaviour (rheobase, f-I slope, spike-frequency adaptation) with
no further tuning — a subthreshold→suprathreshold generalization test.

The comparison target is a LIVING human cell's measurements, so the scorecard
metrics here are tagged ``validated_against=biological_recording`` — unlike the
Track-A Shiu reproduction, which was reproduction of a *simulation*.

Expected (and scientifically useful) outcome: passive fit is excellent; the
generic-HH spiking predictions are poor — quantifying exactly which mechanisms
G-N1.2 must add (human channel kinetics; an adaptation current).

Usage:  .venv/bin/python experiments/gn1_0_validate_neuron.py
"""

from __future__ import annotations

import json
import os
import sys

import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.cellular.single_cell import SomaModel, fit_passive, f_i_curve  # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard  # noqa: E402

SPECIMEN = 508279351


def _rel_err(model, bio) -> float:
    if bio in (None, 0) or model is None:
        return float("nan")
    return abs(model - bio) / abs(bio)


def main() -> int:
    data_path = os.path.join(ROOT, "cell_data", "allen", str(SPECIMEN),
                             "ephys_features.json")
    with open(data_path) as fh:
        meta = json.load(fh)
    feats = {k: v["value"] for k, v in meta["ephys_features"].items()}
    split = meta["validation_split"]

    bio_vrest = feats["resting_potential_mV"]
    bio_rin = feats["input_resistance_Mohm"]
    bio_tau = feats["membrane_tau_ms"]

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results"))
    card = Scorecard(title=f"G-N1.0 baseline human neuron (Allen {SPECIMEN})")

    with reg.run("GN1.0", title="Baseline human-neuron passive fit + spiking prediction",
                 seed=0, params={"specimen": SPECIMEN, "model": "single-compartment HH",
                                 "fit": split["fit"], "held_out": split["held_out"]}) as run:
        # --- FIT: passive (subthreshold) ---
        pf = fit_passive(rin_Mohm=bio_rin, tau_ms=bio_tau, vrest_mV=bio_vrest)
        model = SomaModel(pf)
        m_vrest = model.resting_potential()
        m_rin = model.input_resistance()

        # --- PREDICT: suprathreshold f-I ---
        amps = list(range(0, 751, 50))
        fi = f_i_curve(model, amps, dur_ms=1000.0)

        # --- compare ---
        fit_cmp = {
            "resting_potential_mV": {"bio": bio_vrest, "model": round(m_vrest, 2),
                                     "rel_err": round(_rel_err(m_vrest, bio_vrest), 4)},
            "input_resistance_Mohm": {"bio": round(bio_rin, 1), "model": round(m_rin, 1),
                                      "rel_err": round(_rel_err(m_rin, bio_rin), 4)},
            "membrane_tau_ms": {"bio": round(bio_tau, 1), "model": round(bio_tau, 1),
                                "rel_err": 0.0, "note": "set analytically"},
        }
        held_cmp = {
            "rheobase_pA": {"bio": feats["rheobase_pA"], "model": fi["rheobase_pA"],
                            "rel_err": round(_rel_err(fi["rheobase_pA"], feats["rheobase_pA"]), 4)},
            "f_i_slope_Hz_per_pA": {"bio": round(feats["f_i_slope_Hz_per_pA"], 4),
                                    "model": round(fi["f_i_slope_Hz_per_pA"], 4) if fi["f_i_slope_Hz_per_pA"] else None,
                                    "rel_err": round(_rel_err(fi["f_i_slope_Hz_per_pA"], feats["f_i_slope_Hz_per_pA"]), 4)},
            "adaptation_index": {"bio": round(feats["adaptation_index"], 4),
                                 "model": round(fi["adaptation_index"], 4) if fi["adaptation_index"] is not None else None,
                                 "rel_err": round(_rel_err(fi["adaptation_index"], feats["adaptation_index"]), 4)},
        }

        reg.log_metrics(run, {"fit": fit_cmp, "held_out": held_cmp,
                              "model_diam_um": round(pf.diam_um, 1),
                              "fi_curve": fi["rows"]})

        # --- scorecard: validated against a LIVING cell ---
        for name, c in fit_cmp.items():
            card.record("scientific", f"fit::{name}_rel_err", c["rel_err"],
                        validated_against="biological_recording",
                        note=f"bio={c['bio']} model={c['model']} (passive fit)")
        for name, c in held_cmp.items():
            card.record("scientific", f"heldout::{name}_rel_err", c["rel_err"],
                        validated_against="biological_recording",
                        note=f"bio={c['bio']} model={c['model']} (predicted, untuned)")
        # Human-reconstruction category: note the morphology is real/measured
        card.record("human_reconstruction", "patch_coverage",
                    f"1 cell, {meta['morphology']['n_points']} SWC points",
                    validated_against="biological_recording",
                    note="single individually-identified human neuron")

        card_path = reg.add_artifact(run, "scorecard.md")
        card.save(card_path)
        cmp_path = reg.add_artifact(run, "validation.json")
        with open(cmp_path, "w") as fh:
            json.dump({"specimen": SPECIMEN, "fit": fit_cmp, "held_out": held_cmp,
                       "fi_curve": fi["rows"], "model": pf.__dict__}, fh, indent=2)

    print(f"\nRun {run.run_id}  status={run.status}")
    print("\n  FIT (passive, subthreshold):")
    for k, c in fit_cmp.items():
        print(f"    {k:24s} bio={c['bio']!s:>8}  model={c['model']!s:>8}  rel_err={c['rel_err']}")
    print("\n  HELD-OUT (spiking, suprathreshold — predicted, untuned):")
    for k, c in held_cmp.items():
        print(f"    {k:24s} bio={c['bio']!s:>8}  model={c['model']!s:>8}  rel_err={c['rel_err']}")
    print(f"\n  scorecard -> {os.path.relpath(card_path, ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
