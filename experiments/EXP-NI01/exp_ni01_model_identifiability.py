#!/usr/bin/env python3
"""EXP-NI01 — do the recordings contain enough information to DISTINGUISH models?

The priority has shifted from adding mechanisms to asking which biological
MEASUREMENTS are necessary to identify a faithful model (PRD v1.4; the
mind-uploading-relevant question). Two complementary analyses on human cell
676839274:

PART A — forward model divergence (no fitting; the information map). Two models
can only be distinguished by a protocol on which their predictions DIVERGE above
the biological measurement noise. For each competing model pair and each protocol
(long-square steps vs ramp), we compute a discriminability index
d' = RMS(count_M1 - count_M2) / sigma_bio, where sigma_bio is the measured
biological spike-count noise (CV 0.014 from identical-stimulus repeats, EXP-NF03).
d' >> 1 means the protocol carries the information to tell the two models apart;
d' ~ 0 means it does NOT, regardless of how many trials are collected.

PART B — synthetic-ground-truth recovery (steps only). Generate noisy synthetic
responses from a known generator, fit competing models, and ask whether the
held-out error identifies the generator — a direct test of whether the step
protocol's information suffices to recover the right model at the measured noise.

Accommodation-on models (AdEx+adaptive-threshold, AdEx+voltage-block) reuse the
REAL fitted parameters that predicted the ramp in V-046 / V-047 (loaded from the
registry), so the divergence reflects fitted, ramp-explaining mechanisms — not
illustrative guesses.

Usage:  .venv/bin/python experiments/EXP-NI01/exp_ni01_model_identifiability.py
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

from projectv.living import nwb_loader, reconstruction as rec    # noqa: E402
from projectv.cellular import traces                             # noqa: E402
from projectv.validation.fitting import fit_spike_model          # noqa: E402
from projectv.experiments import ExperimentRegistry, Scorecard   # noqa: E402

CELL_FILE = "sub-676839274_ses-677060197_icephys.nwb"
DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")
RUNS = os.path.join(ROOT, "results", "biological_neuron", "runs")
BIO_COUNT_CV = 0.014                 # measured long-square count CV (EXP-NF03)
RNG = np.random.default_rng(0)


def classify(stim_name: str) -> str:
    s = stim_name.upper()
    return ("ramp" if ("RP25" in s or "RAMP" in s) else "longsq" if "LSFINEST" in s else "other")


def downsample(sw, target_rate=10000.0):
    factor = max(1, int(round(sw.rate_hz / target_rate)))
    rate = sw.rate_hz / factor
    i = np.asarray(sw.i_pA[::factor], float); v = np.asarray(sw.v_mV[::factor], float)
    n = min(len(i), len(v))
    return {"i": i[:n], "v": v[:n], "rate": rate, "dt_s": 1.0 / rate, "amp": round(sw.amp_pA),
            "nbio": int(len(traces.spike_indices_from_v(v[:n], rate)))}


def load_latest(prefix, field):
    runs = sorted(glob.glob(os.path.join(RUNS, prefix + "*")))
    for d in reversed(runs):
        for fn in glob.glob(os.path.join(d, "*.json")):
            try:
                j = json.load(open(fn))
            except Exception:
                continue
            if field in j:
                return j[field]
    return None


def main() -> int:
    cell = nwb_loader.load_cell(os.path.join(DATA_DIR, CELL_FILE))
    passive = rec.measure_passive(cell)
    EL, vr = passive.vrest_mV, passive.vrest_mV
    g: dict[str, list] = {}
    for sw in cell.sweeps:
        g.setdefault(classify(sw.stim_name), []).append(sw)
    steps = sorted((downsample(s) for s in g.get("longsq", [])), key=lambda s: s["amp"])
    ramp = [downsample(s) for s in g.get("ramp", [])]
    if len(steps) < 5 or not ramp:
        print("cell lacks protocols"); return 1

    def lif_idx(x, s):
        return traces.simulate_lif_trace(s["i"], s["dt_s"], passive, *x)[1]

    def adex_idx(x, s):
        return traces.simulate_adex_trace(s["i"], s["dt_s"], passive, *x)[1]

    def adexat_idx(x, s):
        return traces.simulate_adex_at_trace(s["i"], s["dt_s"], passive, *x)[1]

    def block_idx(x, s):
        return traces.simulate_adex_block_trace(s["i"], s["dt_s"], passive, *x)[1]

    LIF_B = list(zip([EL + 2, vr - 10, 0.5], [EL + 45, vr + 5, 20.0]))
    ADEX_B = list(zip([EL + 2, vr - 10, 0.5, 0.0, 0.0, 10.0], [EL + 45, vr + 5, 8.0, 10.0, 400.0, 600.0]))

    lif_p = fit_spike_model(steps, lif_idx, LIF_B, maxiter=6, popsize=4)
    adex_p = fit_spike_model(steps, adex_idx, ADEX_B, maxiter=6, popsize=4)
    at_p = load_latest("V-046_", "fitted_params")      # ramp-explaining adaptive threshold (8p)
    blk_p = load_latest("V-047_", "fitted_block")      # ramp-explaining voltage block (9p)

    models = {"LIF": (lif_idx, lif_p), "AdEx": (adex_idx, adex_p)}
    if at_p and len(at_p) == 8:
        models["AdEx+threshold"] = (adexat_idx, [float(x) for x in at_p])
    if blk_p and len(blk_p) == 9:
        models["AdEx+block"] = (block_idx, [float(x) for x in blk_p])

    # ---- PART A: forward divergence d' per (pair, protocol) --------------
    def counts(idx_fn, p, sweeps):
        return np.array([len(idx_fn(p, s)) for s in sweeps], float)

    protocols = {"steps": steps, "ramp": ramp}
    model_counts = {proto: {m: counts(f, p, sw) for m, (f, p) in models.items()}
                    for proto, sw in protocols.items()}

    def dprime(c1, c2):
        diff = c1 - c2
        sigma = np.maximum(BIO_COUNT_CV * 0.5 * (np.abs(c1) + np.abs(c2)), 0.5)  # >=0.5 spike floor
        return float(np.sqrt(np.mean((diff / sigma) ** 2)))

    pairs = [("LIF", "AdEx"), ("AdEx", "AdEx+threshold"), ("AdEx", "AdEx+block"),
             ("AdEx+threshold", "AdEx+block")]
    divergence = {}
    for a, b in pairs:
        if a in models and b in models:
            divergence[f"{a}|{b}"] = {proto: round(dprime(model_counts[proto][a], model_counts[proto][b]), 2)
                                      for proto in protocols}

    # ---- PART B: synthetic recovery on STEPS (can steps identify the model?) ----
    # generate noisy synthetic step counts from a generator, fit candidates, held-out error
    test_idx = list(range(1, len(steps), 2))
    strain = [steps[i] for i in range(len(steps)) if i not in test_idx]
    stest = [steps[i] for i in test_idx]

    def synth(gen_fn, gen_p, sweeps):
        out = []
        for s in sweeps:
            c = len(gen_fn(gen_p, s))
            noisy = max(0, int(round(c + RNG.normal(0, max(BIO_COUNT_CV * c, 0.5)))))
            d = dict(s); d["nbio"] = noisy
            out.append(d)
        return out

    recovery = {}
    for gen_name in ("LIF", "AdEx"):
        gen_f, gen_p = models[gen_name]
        gtr, gte = synth(gen_f, gen_p, strain), synth(gen_f, gen_p, stest)
        row = {}
        for cand in ("LIF", "AdEx"):
            cf = lif_idx if cand == "LIF" else adex_idx
            cb = LIF_B if cand == "LIF" else ADEX_B
            fp = fit_spike_model(gtr, cf, cb, maxiter=6, popsize=4)
            err = float(np.median([abs(len(cf(fp, s)) - s["nbio"]) for s in gte]))
            row[cand] = round(err, 2)
        row["recovered_correct"] = bool(row[gen_name] <= min(row[c] for c in ("LIF", "AdEx")) + 0.5)
        recovery[f"generator={gen_name}"] = row

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title=f"EXP-NI01 model identifiability ({cell.specimen})")
    with reg.run("EXP-NI01", title="Do recordings contain enough information to distinguish models?",
                 seed=0, params={"specimen": cell.specimen, "models": list(models),
                                 "bio_count_cv": BIO_COUNT_CV}) as run:
        metrics = {"cell": cell.specimen,
                   "partA_forward_divergence_dprime": divergence,
                   "partB_synthetic_recovery_steps": recovery,
                   "interpretation": {
                       "dprime_gg_1_means": "protocol CAN distinguish the pair (info present)",
                       "dprime_near_0_means": "protocol CANNOT distinguish the pair at any trial count"}}
        reg.log_metrics(run, metrics)
        for pair, dd in divergence.items():
            card.record("functional_fidelity", f"identifiability[{pair}]",
                        f"d' steps={dd.get('steps')} ramp={dd.get('ramp')}",
                        validated_against="biological_recording",
                        note="forward divergence vs biological count noise; d'>>1 = distinguishable")
        p = reg.add_artifact(run, "exp_ni01.json")
        with open(p, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  cell {cell.specimen}")
    print(f"\n  PART A — discriminability d' (RMS count difference / biological noise):")
    print(f"    {'model pair':34} {'steps':>7} {'ramp':>7}   (d'>>1: distinguishable; ~0: NOT)")
    for pair, dd in divergence.items():
        print(f"    {pair:34} {dd.get('steps'):>7} {dd.get('ramp'):>7}")
    print(f"\n  PART B — synthetic model recovery from STEPS (noise CV {BIO_COUNT_CV}):")
    for gen, row in recovery.items():
        print(f"    {gen:16} held-out err  LIF={row['LIF']}  AdEx={row['AdEx']}  "
              f"-> recovered_correct={row['recovered_correct']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
