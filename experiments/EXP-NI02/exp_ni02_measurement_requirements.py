#!/usr/bin/env python3
"""EXP-NI02 — measurement-to-mechanism identifiability framework (PRD v1.4).

EXP-NI01 found that two different accommodation mechanisms — AdEx + spike-triggered
adaptive threshold (V-046) and AdEx + subthreshold voltage-dependent inactivation
(V-047) — both explain the held-out ramp yet are observationally near-identical on
steps and ramps (d' ~ 1-2). The upload-relevant question is therefore NOT "which
model fits best" but: **what additional measurement would reveal which mechanism is
actually present?**

This experiment SEARCHES candidate stimulation protocols for the one that MAXIMISES
the predicted divergence between the two indistinguishable models, ranks them by
discriminatory power, and emits a measurement-requirements map annotated with
measurement type, existing-data support, and feasibility (invasive vs prospective
non-destructive).

Key mechanistic lever: the adaptive threshold is driven by SPIKES; the voltage
block is driven by SUBTHRESHOLD VOLTAGE. So a protocol that depolarises WITHOUT
spiking (a subthreshold conditioning prestep) and then probes excitability with a
test pulse should separate them — the block inactivates, the threshold does not.

SAFEGUARD (critical): a protocol on which the SIMULATED models diverge is a
HYPOTHESIS for a discriminating experiment — it is NOT biologically validated until
ACTUAL recordings confirm the distinction. This script predicts discriminatory
power; it does not establish which mechanism the real neuron uses.

Forward simulations only (no fitting) — loads the fitted V-046/V-047 parameters.

Usage:  .venv/bin/python experiments/EXP-NI02/exp_ni02_measurement_requirements.py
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
from projectv.experiments import ExperimentRegistry, Scorecard   # noqa: E402

CELL_FILE = "sub-676839274_ses-677060197_icephys.nwb"
DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")
RUNS = os.path.join(ROOT, "results", "biological_neuron", "runs")
DT = 1e-4                             # 10 kHz
BIO_COUNT_CV = 0.014


def load_latest(prefix, field):
    for d in reversed(sorted(glob.glob(os.path.join(RUNS, prefix + "*")))):
        for fn in glob.glob(os.path.join(d, "*.json")):
            try:
                j = json.load(open(fn))
            except Exception:
                continue
            if field in j:
                return [float(x) for x in j[field]]
    return None


def count(sim, i_pA, lo=None, hi=None):
    """Spike count over the whole sweep, or within [lo,hi] sample window."""
    _V, idx = sim(i_pA, DT)
    if lo is None:
        return int(len(idx))
    return int(np.sum((idx >= lo) & (idx < hi)))


def dprime(ca, cb):
    sigma = max(BIO_COUNT_CV * 0.5 * (abs(ca) + abs(cb)), 0.5)
    return abs(ca - cb) / sigma


def seg(dur_s, amp):
    return np.full(int(round(dur_s / DT)), float(amp))


def main() -> int:
    cell = nwb_loader.load_cell(os.path.join(DATA_DIR, CELL_FILE))
    passive = rec.measure_passive(cell)
    at_p = load_latest("V-046_", "fitted_params")       # AdEx + adaptive threshold (8p)
    blk_p = load_latest("V-047_", "fitted_block")       # AdEx + voltage block (9p)
    if not (at_p and len(at_p) == 8 and blk_p and len(blk_p) == 9):
        print("missing fitted accommodation params (run V-046 and V-047 first)"); return 1

    def sim_at(i_pA, dt):
        return traces.simulate_adex_at_trace(i_pA, dt, passive, *at_p)

    def sim_blk(i_pA, dt):
        return traces.simulate_adex_block_trace(i_pA, dt, passive, *blk_p)

    # estimate rheobase from the two models (lowest 100ms-step amp that fires)
    rheo = None
    for amp in range(40, 400, 20):
        i = seg(0.4, amp)
        if count(sim_at, i) > 0 or count(sim_blk, i) > 0:
            rheo = amp; break
    rheo = rheo or 120

    results = []

    # ---- Family 1: standard current steps (baseline) --------------------
    best = {"dprime": -1}
    for amp in range(rheo, rheo + 220, 20):
        i = seg(1.0, amp)
        dp = dprime(count(sim_at, i), count(sim_blk, i))
        if dp > best["dprime"]:
            best = {"dprime": round(dp, 2), "amp_pA": amp}
    results.append({"protocol": "current_step_fI", "measurement": "current-clamp",
                    "param_search": best, **best})

    # ---- Family 2: variable-rate ramps ----------------------------------
    best = {"dprime": -1}
    for dur in (0.3, 0.6, 1.2, 2.4):
        n = int(dur / DT); i = np.linspace(0, 4 * rheo, n)
        dp = dprime(count(sim_at, i), count(sim_blk, i))
        if dp > best["dprime"]:
            best = {"dprime": round(dp, 2), "ramp_dur_s": dur, "peak_pA": 4 * rheo}
    results.append({"protocol": "variable_rate_ramp", "measurement": "current-clamp",
                    "param_search": best, **best})

    # ---- Family 3: SUBTHRESHOLD conditioning + test pulse ---------------
    # a long prestep below rheobase (no spikes) then a suprathreshold test step.
    # spike-triggered adaptive threshold: unaffected (no spikes in conditioning).
    # voltage-dependent block: inactivates during the subthreshold depolarisation.
    best = {"dprime": -1}
    test_amp = rheo + 120
    # fine scan just BELOW rheobase (to sit above the block's v_half without
    # spiking), with LONG conditioning (tau_block ~1.2 s is slow)
    for cond_amp in range(max(20, rheo - 90), rheo, 4):
        for cond_dur in (1.0, 2.0):
            cond = seg(cond_dur, cond_amp)
            test = seg(0.4, test_amp)
            i = np.concatenate([cond, test])
            lo = len(cond)                              # test window start
            # require conditioning to be genuinely subthreshold for both
            c_cond = max(count(sim_at, i, 0, lo), count(sim_blk, i, 0, lo))
            if c_cond > 0:
                continue
            ca = count(sim_at, i, lo, len(i))
            cb = count(sim_blk, i, lo, len(i))
            dp = dprime(ca, cb)
            if dp > best["dprime"]:
                best = {"dprime": round(dp, 2), "cond_amp_pA": cond_amp,
                        "cond_dur_s": cond_dur, "test_amp_pA": test_amp,
                        "test_count_threshold_model": ca, "test_count_block_model": cb}
    results.append({"protocol": "subthreshold_conditioning_test", "measurement": "current-clamp",
                    "param_search": best, **best})

    # ---- Family 4: recovery intervals (step, gap, test) -----------------
    best = {"dprime": -1}
    for gap in (0.05, 0.15, 0.4, 1.0):
        i = np.concatenate([seg(0.4, rheo + 120), seg(gap, 0), seg(0.4, rheo + 120)])
        lo = int((0.4 + gap) / DT)
        dp = dprime(count(sim_at, i, lo, len(i)), count(sim_blk, i, lo, len(i)))
        if dp > best["dprime"]:
            best = {"dprime": round(dp, 2), "gap_s": gap}
    results.append({"protocol": "recovery_interval", "measurement": "current-clamp",
                    "param_search": best, **best})

    # ---- Family 5: VOLTAGE-CLAMP conditioning + CC test pulse ------------
    # VC can HOLD V above the block's v_half WITHOUT firing (the clamp suppresses
    # the regenerative spike), directly engaging the voltage-dependent inactivation.
    # The spike-triggered adaptive threshold has no subthreshold-voltage signature,
    # so under VC conditioning it is unchanged. This is the principled discriminator
    # that current clamp cannot achieve (CC never dwells at v_half without firing).
    v_half, k_blk, tau_blk = blk_p[6], blk_p[7], blk_p[8]
    dtm = DT * 1e3
    test = seg(0.4, rheo + 120)
    ca_test = count(sim_at, test)                       # threshold model: VC leaves it unchanged
    best = {"dprime": -1}
    for v_cmd in (-54, -52, -50, -48, -46):
        for T in (1.0, 2.0):
            av = 1.0
            for _ in range(int(T / DT)):
                a_inf = 1.0 / (1.0 + np.exp(np.clip((v_cmd - v_half) / k_blk, -50.0, 50.0)))
                av += dtm * (a_inf - av) / tau_blk
            cb = int(len(traces.simulate_adex_block_trace(test, DT, passive, *blk_p, 0.0, av)[1]))
            dp = dprime(ca_test, cb)
            if dp > best["dprime"]:
                best = {"dprime": round(dp, 2), "clamp_mV": v_cmd, "clamp_dur_s": T,
                        "av_after_clamp": round(av, 2), "test_count_threshold_model": ca_test,
                        "test_count_block_model": cb}
    results.append({"protocol": "voltage_clamp_conditioning_test",
                    "measurement": "voltage-clamp conditioning + current-clamp test",
                    "param_search": best, **best})

    # rank by discriminatory power
    results.sort(key=lambda r: r["dprime"], reverse=True)

    # ---- feasibility + existing-data annotations ------------------------
    existing = {"current_step_fI": "yes (long-square in DANDI 000023)",
                "variable_rate_ramp": "partial (one ramp slope in DANDI 000023; not a slope series)",
                "subthreshold_conditioning_test": "NO (not in DANDI 000023; needs a new protocol)",
                "recovery_interval": "partial (triple-pulse exists; not this exact protocol)",
                "voltage_clamp_conditioning_test": "NO (needs VC conditioning; VC sweeps in DANDI are QC only)"}
    feasibility = {
        "current_step_fI": {"invasive_now": "routine (patch clamp)", "non_destructive": "no current method"},
        "variable_rate_ramp": {"invasive_now": "routine (patch clamp)", "non_destructive": "no current method"},
        "subthreshold_conditioning_test": {"invasive_now": "routine (patch clamp)",
                                           "non_destructive": "no current method; subthreshold Vm control needed"},
        "recovery_interval": {"invasive_now": "routine (patch clamp)", "non_destructive": "no current method"},
        "voltage_clamp_conditioning_test": {"invasive_now": "voltage clamp (patch); routine in slice",
                                            "non_destructive": "NO method; requires clamping single-cell Vm"}}
    for r in results:
        r["existing_data_support"] = existing.get(r["protocol"], "unknown")
        r["feasibility"] = feasibility.get(r["protocol"], {})

    reg = ExperimentRegistry(root=os.path.join(ROOT, "results", "biological_neuron"))
    card = Scorecard(title=f"EXP-NI02 measurement requirements ({cell.specimen})")
    with reg.run("EXP-NI02", title="Measurement-to-mechanism identifiability: discriminating-protocol search",
                 seed=0, params={"specimen": cell.specimen, "rheobase_est_pA": rheo,
                                 "pair": "AdEx+adaptive-threshold (V-046) vs AdEx+voltage-block (V-047)"}) as run:
        metrics = {"cell": cell.specimen, "rheobase_est_pA": rheo,
                   "indistinguishable_pair": "AdEx+adaptive-threshold vs AdEx+voltage-block",
                   "ranked_protocols": results,
                   "safeguard": "simulated divergence is a HYPOTHESIS; biological validation needs actual recordings"}
        reg.log_metrics(run, metrics)
        for r in results:
            card.record("functional_fidelity", f"discriminate[{r['protocol']}]",
                        f"d'={r['dprime']} ({r['measurement']})",
                        validated_against="reference_simulation",
                        note=f"existing_data={r['existing_data_support']}; "
                             f"non_destructive={r['feasibility'].get('non_destructive')}")
        p = reg.add_artifact(run, "exp_ni02.json")
        with open(p, "w") as fh:
            json.dump(metrics, fh, indent=2, default=str)
        card.save(reg.add_artifact(run, "scorecard.md"))

    print(f"\nRun {run.run_id}  status={run.status}  cell {cell.specimen}  rheobase~{rheo}pA")
    print(f"  Discriminating AdEx+threshold (V-046) vs AdEx+block (V-047) — ranked by d':")
    print(f"    {'protocol':32} {'d-prime':>8}  existing data / non-destructive")
    for r in results:
        print(f"    {r['protocol']:32} {r['dprime']:>8}  {r['existing_data_support']}"
              f"  | ND: {r['feasibility'].get('non_destructive')}")
    top = results[0]
    print(f"\n  BEST discriminator: {top['protocol']} (d'={top['dprime']}) — {top.get('param_search')}")
    print(f"  SAFEGUARD: this is a predicted hypothesis; biological validation needs real recordings.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
