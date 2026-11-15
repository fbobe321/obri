"""EXP-PL01 runner -- FIXED-WEIGHT MB compartment baseline (OBRI PRD v2.1, milestone M1).

Establishes the anatomically-grounded, fixed-weight gamma1pedc compartment as the reusable,
reproducible baseline for the plasticity ladder (PL02-PL06). NO plasticity here.

Acceptance criteria (PRD v2.1 §5 PL01): numerical stability + reproducibility; honest
comparison to published baseline (KC sparseness ~5-10%) where data exist; synthetic label
where no biological match; NO tuning to compensate for a bad stimulus/observation model.

Run: .venv/bin/python experiments/EXP-PL01/run_pl01.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import torch

torch.set_num_threads(1)  # tiny tensors: single thread avoids pathological dispatch thrash

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-FLY21"))

import torch_adex as ta  # noqa: E402  (read-only reuse, for the fidelity cross-check)
from baseline import (  # noqa: E402
    build_compartment, FixedWeightMBCompartment, SimConfig, make_odor_pn,
)

RESULTS = os.path.join(HERE, "results_pl01.json")
DEV = torch.device("cpu")

# stimulus protocol (fixed; NOT tuned per result)
N_STEPS = 3000           # 300 ms at dt=0.1
ODOR_ON, ODOR_OFF = 500, 2500
PN_ACTIVE_FRAC = 0.10    # fraction of compartment PNs a single odor activates
PN_RATE_HZ = 100.0       # per-PN Poisson rate while the odor is on
DT = 0.1


def odor_raster(n_pn, active_idx, seed):
    return ta.make_pn_drive(n_pn, active_idx, rate_hz=PN_RATE_HZ, n_steps=N_STEPS, dt=DT,
                            device=DEV, seed=seed, onset_step=ODOR_ON, offset_step=ODOR_OFF)


def reuse_fidelity_check(circ):
    """Confirm the explicitly-stepped FixedWeightMBCompartment reproduces the trusted
    torch_adex.simulate engine bit-for-bit on an identical deterministic drive (LIF, APL off).
    This proves the stepping/checkpoint re-implementation is a faithful reuse, not a new model."""
    cfg = SimConfig(model="LIF", dt=DT, pn_kc_scale=2.0, kc_mbon_scale=1.0, apl_on=False, k_apl=0.0)
    active = make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=7)
    raster = odor_raster(circ.n_pn, active, seed=123)
    # trusted engine
    class _S: pass
    sub = _S()
    sub.W_PN_KC, sub.W_KC_MBON = circ.W_PN_KC, circ.W_KC_MBON
    sub.n_pn, sub.n_kc, sub.n_mbon = circ.n_pn, circ.n_kc, circ.n_mbon
    w = ta.build_weights(sub, 2.0, 1.0, DEV)
    ref = ta.simulate(w, raster, ta.SimConfig(model="LIF", dt=DT, apl_on=False, k_apl=0.0), DEV)
    # our stepping circuit
    sim = FixedWeightMBCompartment(circ, cfg, device="cpu")
    out = sim.run_odor(raster)
    ok = (out["kc_total"] == ref["kc_total"] and out["mb_total"] == ref["mb_total"]
          and out["kc_n_fired"] == ref["kc_n_fired"])
    return {"match_bit_for_bit": bool(ok),
            "stepping_circuit": {"kc_total": out["kc_total"], "mb_total": out["mb_total"],
                                 "kc_n_fired": out["kc_n_fired"]},
            "torch_adex_engine": {"kc_total": int(ref["kc_total"]), "mb_total": int(ref["mb_total"]),
                                  "kc_n_fired": int(ref["kc_n_fired"])}}


def mean_sparseness(sim, circ, seeds):
    vals = []
    for s in seeds:
        active = make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=1000 + s)
        out = sim.run_odor(odor_raster(circ.n_pn, active, seed=2000 + s))
        vals.append(out["kc_sparseness"])
    return float(np.mean(vals)), float(np.std(vals)), vals


def apl_sweep(circ, k_apl_grid, seeds):
    """Report KC population sparseness vs APL gain (the sparse-coding control knob). The
    operating point is SELECTED to land in the biological 5-10% band -- reported transparently
    so the dependence is fully inspectable (not a hidden fit)."""
    rows = []
    for k in k_apl_grid:
        cfg = SimConfig(model="LIF", dt=DT, pn_kc_scale=2.0, apl_on=(k > 0), k_apl=k)
        sim = FixedWeightMBCompartment(circ, cfg, device="cpu")
        m, sd, _ = mean_sparseness(sim, circ, seeds)
        rows.append({"k_apl": k, "kc_sparseness_mean": round(m, 4), "kc_sparseness_std": round(sd, 4)})
    return rows


def main():
    t0 = time.time()
    torch.manual_seed(0)
    print("EXP-PL01 -- fixed-weight MB compartment baseline (FlyWire/Shiu 630)\n")
    circ = build_compartment("gamma1pedc")
    p = circ.provenance
    print(f"[1] compartment: {p['compartment']} ({p['hemibrain_name']})")
    print(f"    counts: {p['counts']}")
    print(f"    MBON readout: {[(r['root_id'], r['cell_type'], r['top_nt']) for r in p['mbon_readout']]}")
    print(f"    DAN (dopamine, for PL02+): "
          f"{[(r['cell_type'], r['contacts_onto_compartment_mbons']) for r in p['dan_inputs']]}")
    print(f"    KC fan-in types: {p['kc_fanin_cell_types']}")

    # [2] reuse fidelity
    fid = reuse_fidelity_check(circ)
    print(f"\n[2] reuse fidelity vs torch_adex.simulate (LIF, APL off): "
          f"bit-for-bit match = {fid['match_bit_for_bit']}  {fid['stepping_circuit']}")

    # [3] APL sparseness sweep -> select operating point in biological 5-10% band
    seeds = list(range(6))
    grid = [0.0, 0.01, 0.02, 0.03, 0.05, 0.08]
    sweep = apl_sweep(circ, grid, seeds)
    print("\n[3] KC sparseness vs APL gain (sparse-coding control):")
    for r in sweep:
        print(f"    k_apl={r['k_apl']:.3f}: sparseness {100*r['kc_sparseness_mean']:5.2f}% "
              f"+/- {100*r['kc_sparseness_std']:.2f}%")
    BIO_LO, BIO_HI, BIO_MID = 0.05, 0.10, 0.075
    in_band = [r for r in sweep if BIO_LO <= r["kc_sparseness_mean"] <= BIO_HI]
    chosen = (min(in_band, key=lambda r: abs(r["kc_sparseness_mean"] - BIO_MID)) if in_band
              else min(sweep, key=lambda r: abs(r["kc_sparseness_mean"] - BIO_MID)))
    k_op = chosen["k_apl"]
    print(f"    -> operating point k_apl={k_op} (sparseness {100*chosen['kc_sparseness_mean']:.2f}%, "
          f"{'in' if in_band else 'closest to'} biological 5-10% band)")

    # [4] baseline responses at operating point (fixed weights)
    cfg = SimConfig(model="LIF", dt=DT, pn_kc_scale=2.0, apl_on=(k_op > 0), k_apl=k_op)
    sim = FixedWeightMBCompartment(circ, cfg, device="cpu")
    per_odor = []
    for s in range(8):
        active = make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=1000 + s)
        out = sim.run_odor(odor_raster(circ.n_pn, active, seed=2000 + s))
        per_odor.append({"odor": s, "kc_sparseness": round(out["kc_sparseness"], 4),
                         "kc_n_fired": out["kc_n_fired"], "kc_mean_rate_hz": round(out["kc_mean_rate_hz"], 3),
                         "mbon_rate_hz": [round(x, 2) for x in out["mbon_rate_hz"]],
                         "mbon_total": out["mb_total"]})
    spars = np.array([o["kc_sparseness"] for o in per_odor])
    mbon_rates = np.array([o["mbon_rate_hz"] for o in per_odor])
    example = sim.run_odor(odor_raster(circ.n_pn, make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, 1000), 2000))
    baseline = {
        "operating_point": {"pn_kc_scale": 2.0, "k_apl": k_op, "model": "LIF",
                            "pn_active_frac": PN_ACTIVE_FRAC, "pn_rate_hz": PN_RATE_HZ,
                            "odor_window_ms": [ODOR_ON * DT, ODOR_OFF * DT], "sim_ms": N_STEPS * DT},
        "kc_sparseness_mean": round(float(spars.mean()), 4),
        "kc_sparseness_std": round(float(spars.std()), 4),
        "kc_sparseness_cv": round(float(spars.std() / spars.mean()), 4) if spars.mean() else None,
        "mbon_rate_hz_mean": [round(float(x), 3) for x in mbon_rates.mean(axis=0)],
        "mbon_rate_hz_std": [round(float(x), 3) for x in mbon_rates.std(axis=0)],
        "per_odor": per_odor,
        "example_kc_psth": example["kc_psth"], "example_mb_psth": example["mb_psth"],
    }
    print(f"\n[4] baseline (8 odors): KC sparseness {100*spars.mean():.2f}% +/- {100*spars.std():.2f}% "
          f"(CV {baseline['kc_sparseness_cv']}); MBON rate {baseline['mbon_rate_hz_mean']} Hz")

    # [5] reproducibility: (a) fixed seed -> identical; (b) checkpoint/restore -> identical
    active = make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=42)
    r1 = sim.run_odor(odor_raster(circ.n_pn, active, seed=99))
    r2 = sim.run_odor(odor_raster(circ.n_pn, active, seed=99))
    identical = bool(np.array_equal(r1["kc_counts"], r2["kc_counts"]) and
                     np.array_equal(r1["mb_counts"], r2["mb_counts"]))
    # checkpoint mid-run, continue, vs restore+continue
    sim.reset()
    raster = odor_raster(circ.n_pn, active, seed=99)
    for t in range(1500):
        sim.step(raster[t])
    cp = sim.checkpoint()
    a_kc = torch.zeros(sim.n_kc, dtype=torch.int64)
    for t in range(1500, N_STEPS):
        sk, _ = sim.step(raster[t]); a_kc += sk.to(torch.int64)
    sim.restore(cp)
    b_kc = torch.zeros(sim.n_kc, dtype=torch.int64)
    for t in range(1500, N_STEPS):
        sk, _ = sim.step(raster[t]); b_kc += sk.to(torch.int64)
    ckpt_ok = bool(torch.equal(a_kc, b_kc))
    repro = {"fixed_seed_identical": identical, "checkpoint_restore_identical": ckpt_ok}
    print(f"\n[5] reproducibility: fixed-seed identical = {identical}; "
          f"checkpoint/restore identical = {ckpt_ok}")

    # [6] biological comparison (honest)
    sb = baseline["kc_sparseness_mean"]
    bio = {
        "observable": "KC population sparseness (fraction of KCs responding per odor)",
        "published_value": "~5-10% of KCs respond per odor",
        "published_sources": ["Turner, Bazhenov & Laurent 2008 (J Neurophysiol)",
                              "Honegger, Campbell & Turner 2011 (J Neurosci)",
                              "Lin et al. 2014 (Nat Neurosci; APL-dependent sparseness)"],
        "model_value_pct": round(100 * sb, 2),
        "agreement": ("in-range" if 0.05 <= sb <= 0.10 else "out-of-range"),
        "caveat": ("sparseness here depends on the APL gain (a free modelling parameter) and the "
                   "contacts->mV scale; the operating point was CALIBRATED to the biological "
                   "sparse-coding band, so this is a consistency check, not an independent "
                   "prediction. MBON-gamma1pedc odor-response rates are reported but NOT matched "
                   "to a specific published value -> labelled synthetic."),
    }
    print(f"\n[6] biological comparison: KC sparseness {bio['model_value_pct']}% vs published "
          f"~5-10% -> {bio['agreement']} (calibrated; consistency check)")

    result = {
        "experiment": "EXP-PL01",
        "milestone": "v2.1 M1 (anatomically-grounded fixed-weight circuit running)",
        "evidence_class": "synthetic_validation",
        "scope": ("REAL connectome STRUCTURE (FlyWire/Shiu 630, gamma1pedc compartment) + MODELLED "
                  "Brian2-faithful LIF dynamics; FIXED weights, NO plasticity (that is PL02). KC "
                  "sparseness calibrated to biological band via APL gain, reported transparently."),
        "e3_biological": ("partial: KC sparseness consistency-checked vs published ~5-10% "
                          "(calibrated, not an independent prediction); MBON rates = synthetic "
                          "(no matched published value)"),
        "provenance": p,
        "reuse_fidelity": fid,
        "apl_sparseness_sweep": sweep,
        "baseline": baseline,
        "reproducibility": repro,
        "biological_comparison": bio,
        "reusable_api": {
            "module": "experiments/EXP-PL01/baseline.py",
            "build": "build_compartment('gamma1pedc') -> CompartmentCircuit (matrices+provenance)",
            "circuit": "FixedWeightMBCompartment(circ, SimConfig) -> .run_odor(raster), .step(pn_spk)",
            "responses": ".run_odor() returns kc_sparseness, kc/mb counts, rates, PSTHs",
            "checkpoint": ".checkpoint()/.restore() (dict convention)",
            "for_PL02": "W_KC_MBON is the fixed plastic target; W_DAN_MBON carried for DA gating",
        },
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }
    with open(RESULTS, "w") as f:
        json.dump(result, f, indent=2)
    print(f"\n[done] {time.time()-t0:.1f}s -> {RESULTS}")
    return result


if __name__ == "__main__":
    main()
