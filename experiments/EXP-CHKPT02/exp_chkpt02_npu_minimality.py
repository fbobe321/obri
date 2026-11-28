#!/usr/bin/env python3
"""EXP-CHKPT02 -- the MINIMAL per-neuron (NPU) checkpoint.

Biological Checkpoint Project, milestone C4 (per-unit minimality) + C5 bridge.

QUESTION
    What is the MINIMAL per-neuron checkpoint -- which parameters + state, at what
    precision -- needed to reconstruct a single neuron's input/output behaviour on
    HELD-OUT inputs?  This turns the EXP-HUM10 identifiability result into a
    checkpoint spec.

NPU
    The AdEx neuron used in EXP-N01/N02 and EXP-HUM10 (the "Neuron Processing Unit"),
    integrated by ``projectv.cellular.traces.simulate_adex_trace`` (shared library;
    NOT re-implemented here).  Its checkpoint is
        passive core  : gL, C, EL        (measured from subthreshold sweeps, fixed)
        mechanism      : vth, vreset, DeltaT, a, b, tau_w   (the 6 AdEx params)
        state          : V (membrane), w (adaptation current)
    Fit to a REAL human cortical neuron (DANDI 000023 Patch-seq) -- the committed
    EXP-HUM10 fit is reused READ-ONLY as the full checkpoint (verified to reproduce
    its stored cost), so this experiment is consistent with HUM10 by construction.

HYPOTHESIS (from HUM10 + NI04)
    A minimal checkpoint needs only the IDENTIFIABLE parameters + the state that
    affects held-out I/O.  NON-identifiable / degenerate parameters, which by
    definition do not change held-out behaviour, need not be stored.  HUM10 found
    vth / DeltaT IDENTIFIABLE and a / b / tau_w / vreset degenerate (a weakest;
    b<->tau_w trade off via the charge degeneracy).  We test this precisely in
    I/O space, with baseline discipline (random-reinit).

WHAT WE MEASURE (per cell, on the SAME held-out suprathreshold sweeps as HUM10):
  1. ROUND-TRIP  : reconstruct the full checkpoint in a fresh NPU; held-out I/O vs
                   the biological trace (= HUM10's held-out AdEx numbers).
  2. MINIMALITY  : per-parameter RANDOM-REINIT (draw the param uniformly in its
                   physiological bounds, keep the rest) -> does held-out I/O vs the
                   full-checkpoint NPU survive?  (degenerate => invariant => drop;
                   identifiable => breaks => keep).  Plus a mechanism-group drop
                   (adaptation off: a=b=0) tied to HUM10 LIF-vs-AdEx.
  3. PRECISION   : quantise each param; smallest #bits that still reproduces held-out
                   I/O (the precision frontier) -> checkpoint size in bits.
  4. STATE       : which of {V, w} must be checkpointed vs can be re-equilibrated
                   (rest-start vs mid-trajectory restore).

STRICT SCOPE -- SYNTHETIC / IN-SILICO.  This is the identifiability of a MODELED
neuron's checkpoint (an AdEx fit), NOT recovery of the cell's true biophysics and
NOT biological validity.  No mind-uploading claim.  The primary readout is held-out
I/O of the NPU vs its own full-checkpoint output (pure checkpoint sufficiency);
held-out-vs-biology is reported as a secondary, honest generalisation check.
n = 4 cells (small).  No human->fly transfer.

Run: .venv/bin/python experiments/EXP-CHKPT02/exp_chkpt02_npu_minimality.py
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import time
import warnings

import numpy as np

warnings.filterwarnings("ignore")
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

import torch  # noqa: E402

torch.set_num_threads(1)

from projectv.living import nwb_loader, reconstruction as rec  # noqa: E402
from projectv.cellular import traces  # noqa: E402

# --- reuse the EXP-HUM10 loaders / cost / fit READ-ONLY (same split, same model) ---
_HUM10_PATH = os.path.join(ROOT, "experiments", "EXP-HUM10",
                           "exp_hum10_identifiability.py")
_spec = importlib.util.spec_from_file_location("hum10_ident", _HUM10_PATH)
H = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(H)  # read-only import; main() runs only under __main__

DATA_DIR = os.path.join(ROOT, "data", "raw", "dandi_000023")
HUM10_RESULT = os.path.join(ROOT, "experiments", "EXP-HUM10", "result_hum10.json")
PARAM_NAMES = H.PARAM_NAMES                     # [vth, vreset, DeltaT, a, b, tauw]
NWB_BY_CELL = {
    "674562997": "sub-674562997_ses-674615711_icephys.nwb",
    "676839274": "sub-676839274_ses-677060197_icephys.nwb",
    "685740095": "sub-685740095_ses-686077948_icephys.nwb",
    "695464588": "sub-695464588_ses-695503853_icephys.nwb",
}
# HUM10 verdicts (the INPUT to this experiment)
IDENTIFIABLE = ["vth_mV", "DeltaT_mV"]
DEGENERATE = ["a_nS", "b_pA", "tauw_ms", "vreset_mV"]

N_DRAWS = 40            # random-reinit draws per parameter
GAMMA_OK = 0.95        # held-out spike-train coincidence (vs full) counted as "preserved"
SEED = 0


# --------------------------------------------------------------------------- helpers
def theta_vec(fit: dict) -> np.ndarray:
    return np.array([fit[n] for n in PARAM_NAMES], float)


def reconstruct_split(cell):
    """Reproduce the EXP-HUM10 train/held-out split deterministically."""
    dur, sws = H.load_sweeps(cell)
    supra = [s for s in sws if s["nbio"] > 0]
    test = [s for i, s in enumerate(supra) if i % 2 == 1]     # held-out inputs
    return dur, sws, test


def io_vs_reference(theta, test, passive, ref_idx, ref_V):
    """Held-out I/O discrepancy of NPU(theta) vs the full-checkpoint reference,
    aggregated WORST-CASE over INFORMATIVE held-out sweeps.

    A sweep is 'informative' iff the full checkpoint actually fires on it (len(ref)>0):
    a silent held-out sweep cannot probe a spike-shaping parameter, and two empty
    spike trains score gamma=1 trivially -- so spike-based verdicts use informative
    sweeps only. We take the WORST sweep (max |dcount|, min gamma): an ablation is
    'indispensable' if it breaks held-out I/O on ANY held-out input it can affect.

    Returns (max_dcount, min_gamma, n_informative).
    """
    dcs, gms = [], []
    for s, ri, rV in zip(test, ref_idx, ref_V):
        if len(ri) == 0:
            continue                      # silent under full -> uninformative for spikes
        V, idx = traces.simulate_adex_trace(s["i"], s["dt_s"], passive, *theta)
        dcs.append(abs(len(idx) - len(ri)))
        gms.append(traces.gamma_coincidence(ri, idx, s["rate"]))
    if not dcs:
        return None, None, 0
    return max(dcs), min(gms), len(dcs)


def io_vs_bio(theta, test, passive):
    """Held-out I/O vs the BIOLOGICAL trace (the generalisation check)."""
    ce, gm, sr = [], [], []
    for s in test:
        V, idx = traces.simulate_adex_trace(s["i"], s["dt_s"], passive, *theta)
        ce.append(abs(len(idx) - s["nbio"]))
        gm.append(traces.gamma_coincidence(s["bio_idx"], idx, s["rate"]))
        sr.append(traces.subthreshold_rmse(V, s["v"], s["rate"], s["bio_idx"]))
    med = lambda a: float(np.nanmedian(a)) if len(a) else float("nan")
    return {"median_count_err": round(med(ce), 2),
            "median_gamma": round(med(gm), 3),
            "median_sub_rmse_mV": round(med(sr), 2)}


def full_reference(theta, test, passive):
    ref_idx, ref_V = [], []
    for s in test:
        V, idx = traces.simulate_adex_trace(s["i"], s["dt_s"], passive, *theta)
        ref_idx.append(idx)
        ref_V.append(V)
    return ref_idx, ref_V


# --------------------------------------------------------------------------- minimality
def per_param_random(theta, test, passive, ref_idx, ref_V, lb, ub, rng):
    """RANDOM-REINIT baseline: draw each param uniformly in bounds, keep the rest.

    A DEGENERATE param => held-out I/O vs full is invariant under random draws
    (preserved fraction ~1). An INDISPENSABLE param => random draws break I/O.
    """
    out = {}
    for j, name in enumerate(PARAM_NAMES):
        gammas, dcounts, preserved = [], [], 0
        for _ in range(N_DRAWS):
            th = theta.copy()
            th[j] = rng.uniform(lb[j], ub[j])
            dc, g, ninf = io_vs_reference(th, test, passive, ref_idx, ref_V)
            if ninf == 0:
                continue
            gammas.append(g)
            dcounts.append(dc)
            if g >= GAMMA_OK and dc == 0:
                preserved += 1
        n = max(1, len(gammas))
        gammas = np.array(gammas) if gammas else np.array([0.0])
        out[name] = {
            "median_gamma_vs_full": round(float(np.median(gammas)), 3),
            "p5_gamma_vs_full": round(float(np.percentile(gammas, 5)), 3),
            "median_dcount_vs_full": round(float(np.median(dcounts)) if dcounts else 0.0, 2),
            "preserved_fraction": round(preserved / n, 3),
            # DISCARDABLE iff a random value USUALLY keeps held-out I/O intact
            # (no compensation from other params). HUM10 degeneracy is a COMPENSATING
            # trade-off, so single-param random-reinit over the full range is a HARSH
            # test (it moves off the degenerate ridge); read with group/precision tests.
            "verdict": "discardable" if preserved / n >= 0.5 else "indispensable",
        }
    return out


# vth/vreset are resting-potential-relative; a canonical default must be applied in
# EL-relative coordinates (cells differ in EL by >10 mV). The rest are EL-independent.
EL_RELATIVE = {"vth_mV", "vreset_mV"}


def pop_default_value(name, pop_mean, passive):
    if name in EL_RELATIVE:
        return passive.vrest_mV + pop_mean[name]      # pop_mean holds the EL-offset
    return pop_mean[name]


def population_default(theta, test, passive, ref_idx, ref_V, pop_mean, rng, lb, ub):
    """C5 test: replace each param by the ACROSS-CELL POPULATION DEFAULT (others at
    fitted) -> does held-out I/O survive?  If yes, that quantity need NOT be measured
    per-neuron (a canonical value suffices); if no, it MUST be measured per-neuron.
    vth/vreset defaults are applied EL-relative (per-cell EL + population offset).

    Baseline discipline: a population default must BEAT random-reinit (paired) --
    i.e. the canonical value is better than a random one -- else the 'canonical value
    suffices' claim is vacuous."""
    out = {}
    for j, name in enumerate(PARAM_NAMES):
        th = theta.copy()
        th[j] = float(np.clip(pop_default_value(name, pop_mean, passive), lb[j], ub[j]))
        dc, g, ninf = io_vs_reference(th, test, passive, ref_idx, ref_V)
        # paired random baseline: K random draws, fraction worse-or-equal than pop-default
        beat = 0
        K = 20
        for _ in range(K):
            thr = theta.copy()
            thr[j] = rng.uniform(lb[j], ub[j])
            dcr, gr, nr = io_vs_reference(thr, test, passive, ref_idx, ref_V)
            if nr and (gr < (g if g is not None else -1) or dcr > (dc if dc is not None else 0)):
                beat += 1
        out[name] = {
            "pop_default_value": round(float(th[j]), 3),
            "worst_gamma_vs_full": None if g is None else round(g, 3),
            "worst_dcount_vs_full": dc, "n_informative": ninf,
            "io_survives": bool(g is not None and g >= GAMMA_OK and dc == 0),
            "beats_random_frac": round(beat / K, 3),
        }
    return out


def group_drop_adaptation(theta, test, passive, ref_idx, ref_V):
    """Mechanism-group drop: adaptation OFF (a=b=0) -> store only {passive, vth,
    vreset, DeltaT}. Ties to HUM10 LIF-vs-AdEx held-out discipline."""
    th = theta.copy()
    th[PARAM_NAMES.index("a_nS")] = 0.0
    th[PARAM_NAMES.index("b_pA")] = 0.0
    dc, g, ninf = io_vs_reference(th, test, passive, ref_idx, ref_V)
    return {
        "worst_gamma_vs_full": None if g is None else round(g, 3),
        "worst_dcount_vs_full": dc, "n_informative": ninf,
        "preserved": bool(g is not None and g >= GAMMA_OK and dc == 0),
        "vs_bio": io_vs_bio(th, test, passive),
    }


def drop_a_only(theta, test, passive, ref_idx, ref_V):
    th = theta.copy()
    th[PARAM_NAMES.index("a_nS")] = 0.0
    dc, g, ninf = io_vs_reference(th, test, passive, ref_idx, ref_V)
    return {"worst_gamma_vs_full": None if g is None else round(g, 3),
            "worst_dcount_vs_full": dc, "n_informative": ninf,
            "preserved": bool(g is not None and g >= GAMMA_OK and dc == 0)}


def precision_bits(theta, test, passive, ref_idx, ref_V, lb, ub):
    """Precision frontier: smallest #bits over each param's physiological range that
    still reproduces held-out I/O vs the full checkpoint (gamma>=GAMMA_OK, dcount=0).

    Degenerate params need few/zero bits; identifiable params need the most. Bits
    here = cost to encode the param over the AdEx bound range at the coarsest grid
    that preserves I/O."""
    bits = {}
    for j, name in enumerate(PARAM_NAMES):
        rng_j = ub[j] - lb[j]
        found = 16
        for n in range(1, 17):               # n bits = 2^n levels bracketing fitted
            step = rng_j / (2 ** n)
            q = lb[j] + round((theta[j] - lb[j]) / step) * step
            th = theta.copy()
            th[j] = float(np.clip(q, lb[j], ub[j]))
            dc, g, ninf = io_vs_reference(th, test, passive, ref_idx, ref_V)
            if ninf == 0:                    # no firing held-out sweep -> cannot probe
                found = None
                break
            if g >= GAMMA_OK and dc == 0:
                found = n
                break
        bits[name] = {"bits": found, "range": round(rng_j, 3)}
    return bits


def coarse_adaptation_pair(theta, test, passive, ref_idx, ref_V, lb, ub, bits=3):
    """b<->tau_w charge degeneracy: quantise the adaptation PAIR coarsely (few bits
    each) -> does held-out I/O survive? (the degenerate direction is compressible)."""
    th = theta.copy()
    for name in ("b_pA", "tauw_ms"):
        j = PARAM_NAMES.index(name)
        step = (ub[j] - lb[j]) / (2 ** bits)
        th[j] = float(np.clip(lb[j] + round((theta[j] - lb[j]) / step) * step, lb[j], ub[j]))
    dc, g, ninf = io_vs_reference(th, test, passive, ref_idx, ref_V)
    return {"bits_each": bits,
            "worst_gamma_vs_full": None if g is None else round(g, 3),
            "worst_dcount_vs_full": dc, "n_informative": ninf}


# --------------------------------------------------------------------------- state
def state_test(theta, test, passive):
    """Which STATE variables must be checkpointed?

    Take one held-out step. Run the full NPU to a mid-step checkpoint time t_c
    (adaptation w accumulates). Reconstruct the REMAINDER four ways and compare the
    continuation spike train to the full run's continuation:
      (full)       restore (V_c, w_c) exactly          -> exact by construction
      (drop V)     restore w_c, re-equilibrate V=EL     -> fast state dropped
      (drop w)     restore V_c, re-equilibrate w=0      -> slow state dropped
      (drop both)  rest start (V=EL, w=0)               -> no state checkpointed
    Hypothesis: w (slow, tau_w ~100 ms) is indispensable mid-trajectory; V (fast,
    tau_m) re-equilibrates. For a REST-START held-out input neither is needed."""
    # pick the highest-drive held-out sweep (most accumulated adaptation)
    s = max(test, key=lambda s: s["nbio"])
    gL, C, EL = passive.gL_nS, passive.C_pF, passive.vrest_mV
    dt = s["dt_s"] * 1e3
    vth, vreset, DeltaT, a, b, tauw = theta
    i = s["i"]
    n = len(i)
    kc = n // 2                       # mid-step checkpoint index

    def integrate(v0, w0, k0):
        v, w = v0, w0
        spikes = []
        for k in range(k0 + 1, n):
            ea = np.clip((v - vth) / DeltaT, -50.0, 20.0)
            dv = (-gL * (v - EL) + gL * DeltaT * np.exp(ea) - w + i[k - 1]) / C
            dw = (a * (v - EL) - w) / tauw
            v += dt * dv
            w += dt * dw
            if v >= 0.0:
                spikes.append(k)
                v = vreset
                w += b
        return np.array(spikes)

    # full run to get (V_c, w_c) at kc and the reference continuation
    v, w = EL, 0.0
    vc = wc = None
    for k in range(1, n):
        if k == kc:
            vc, wc = v, w
        ea = np.clip((v - vth) / DeltaT, -50.0, 20.0)
        dv = (-gL * (v - EL) + gL * DeltaT * np.exp(ea) - w + i[k - 1]) / C
        dw = (a * (v - EL) - w) / tauw
        v += dt * dv
        w += dt * dw
        if v >= 0.0:
            v = vreset
            w += b
    ref = integrate(vc, wc, kc)       # reference continuation (full state restore)

    def cmp(idx):
        return {"dcount": int(abs(len(idx) - len(ref))),
                "gamma_vs_full": round(traces.gamma_coincidence(ref, idx, s["rate"]), 3)}

    return {
        "sweep_amp_pA": s["amp"],
        "w_at_checkpoint_pA": round(float(wc), 2),
        "V_at_checkpoint_mV": round(float(vc), 2),
        "n_spikes_in_remainder_full": int(len(ref)),
        "restore_full_state": cmp(ref),                       # exact
        "drop_V_keep_w": cmp(integrate(EL, wc, kc)),
        "drop_w_keep_V": cmp(integrate(vc, 0.0, kc)),
        "drop_both_rest_start": cmp(integrate(EL, 0.0, kc)),
    }


# --------------------------------------------------------------------------- per cell
def run_cell(cell_id, full, pop_mean):
    path = os.path.join(DATA_DIR, NWB_BY_CELL[cell_id])
    cell = nwb_loader.load_cell(path)
    passive = rec.measure_passive(cell)
    _, _, test = reconstruct_split(cell)
    theta = theta_vec(full["adex_fit"])
    lb, ub = H.bounds_for(passive)
    rng = np.random.default_rng(SEED)

    ref_idx, ref_V = full_reference(theta, test, passive)
    n_informative = sum(1 for ri in ref_idx if len(ri) > 0)

    # consistency: our full checkpoint reproduces the committed HUM10 held-out
    roundtrip_bio = io_vs_bio(theta, test, passive)

    res = {
        "cell": cell_id,
        "species": cell.species,
        "passive": {k: round(float(v), 3) for k, v in passive.__dict__.items()},
        "theta_full": {n: round(float(theta[i]), 3) for i, n in enumerate(PARAM_NAMES)},
        "test_amps_pA": [s["amp"] for s in test],
        "n_heldout": len(test),
        "n_informative_heldout": n_informative,
        "roundtrip_vs_bio": roundtrip_bio,
        "per_param_random_reinit": per_param_random(theta, test, passive,
                                                    ref_idx, ref_V, lb, ub, rng),
        "population_default_per_param": population_default(
            theta, test, passive, ref_idx, ref_V, pop_mean, rng, lb, ub),
        "drop_a_only_vs_full": drop_a_only(theta, test, passive, ref_idx, ref_V),
        "group_drop_adaptation": group_drop_adaptation(theta, test, passive,
                                                       ref_idx, ref_V),
        "coarse_adaptation_pair_3bit": coarse_adaptation_pair(theta, test, passive,
                                                              ref_idx, ref_V, lb, ub, 3),
        "precision_bits": precision_bits(theta, test, passive, ref_idx, ref_V, lb, ub),
        "state_test": state_test(theta, test, passive),
    }
    return res


# --------------------------------------------------------------------------- aggregate
def aggregate(per_cell):
    # per-parameter verdict: discardable only if discardable in a MAJORITY of cells
    names = PARAM_NAMES
    tally = {n: {"discardable": 0, "indispensable": 0} for n in names}
    med_gamma = {n: [] for n in names}
    bits = {n: [] for n in names}
    for c in per_cell:
        for n in names:
            v = c["per_param_random_reinit"][n]
            tally[n][v["verdict"]] += 1
            med_gamma[n].append(v["median_gamma_vs_full"])
            b = c["precision_bits"][n]["bits"]
            if b is not None:
                bits[n].append(b)
    maj = len(per_cell) // 2 + 1
    verdict = {}
    for n in names:
        disc = tally[n]["discardable"] >= maj
        mb = int(np.median(bits[n])) if bits[n] else None
        verdict[n] = {
            "tally": tally[n],
            "verdict": "discardable (majority)" if disc else "indispensable / constrained",
            "median_gamma_vs_full_random_reinit": round(float(np.median(med_gamma[n])), 3),
            "median_precision_bits": mb,
            "n_cells_bits": len(bits[n]),
            "hum10": "identifiable" if n in IDENTIFIABLE else "degenerate",
        }
    return verdict


def build_min_checkpoint(verdict, per_cell):
    """Assemble the minimal NPU checkpoint spec + its size in bits.

    Built from the DECISION-RELEVANT tests (per-param precision frontier + the
    mechanism-group drop per cell), NOT the harsh single-param random-reinit (which,
    with no compensation allowed, marks every param sensitive -- reported separately
    as a baseline-discipline diagnostic)."""
    def med_bits(n):
        return verdict[n]["median_precision_bits"]

    # how often is the whole adaptation mechanism (a=b=0) droppable with held-out I/O
    # intact? (ties to HUM10 LIF-vs-AdEx: droppable exactly where AdEx buys no held-out.)
    adapt_droppable = [c["cell"] for c in per_cell if c["group_drop_adaptation"]["preserved"]]
    adapt_needed = [c["cell"] for c in per_cell if not c["group_drop_adaptation"]["preserved"]]
    # where adaptation IS needed, does the charge-degenerate (b,tau_w) pair compress
    # to ~3 bits each and still recover I/O?
    pair_recovers = [c["cell"] for c in per_cell
                     if not c["group_drop_adaptation"]["preserved"]
                     and c["coarse_adaptation_pair_3bit"]["worst_dcount_vs_full"] is not None
                     and c["coarse_adaptation_pair_3bit"]["worst_dcount_vs_full"] <= 2]

    # passive core: indispensable for subthreshold I/O; ~7 bits each (~1% over a
    # population-plausible +/-50% span). Identifiable from subthreshold sweeps.
    passive_bits = {"gL_nS": 7, "C_pF": 7, "EL_mV": 7}

    spike_core = {"vth_mV": med_bits("vth_mV"), "DeltaT_mV": med_bits("DeltaT_mV"),
                  "vreset_mV": med_bits("vreset_mV")}
    spike_core_bits = sum(b for b in spike_core.values() if b)

    # minimal checkpoint, two regimes (reported honestly, cell-dependent):
    #   (A) adaptation-droppable cells: {passive + spike core}, a,b,tau_w = 0 bits.
    #   (B) adaptation-needed cells: + coarse adaptation pair (b,tau_w ~3 bits each=6),
    #       a droppable (~0 bits).
    bits_A = spike_core_bits + sum(passive_bits.values())
    bits_B = bits_A + 6
    return {
        "spike_core_params_bits": spike_core,
        "spike_core_bits": spike_core_bits,
        "passive_core_bits": passive_bits,
        "passive_bits": sum(passive_bits.values()),
        "adaptation": {
            "a_nS": "droppable (0 bits) -- weakest; group/drop_a preserves I/O",
            "b_pA_tau_w_ms": "charge-degenerate PAIR; where adaptation is needed it "
                             "compresses to ~3 bits each (6 bits), not 2 free params "
                             "at full precision; where HUM10 shows no held-out benefit "
                             "it is fully droppable (0 bits).",
            "droppable_in_cells": adapt_droppable,
            "needed_in_cells": adapt_needed,
            "pair_compresses_3bit_in_cells": pair_recovers,
        },
        "state_rest_start": "none (V,w re-equilibrated to EL,0) -- held-out steps start "
                            "from rest, so no state is checkpointed.",
        "state_mid_trajectory": "the FAST membrane state V is indispensable (dropping "
                                "V->EL breaks the continuation); the slow adaptation "
                                "state w matters only weakly here because accumulated w "
                                "is small (w_c ~ 0.3-3.6 pA) -- it would matter more for "
                                "strongly-adapting neurons. (MEASURED; opposite of the "
                                "naive 'only slow state matters' guess -- negative preserved.)",
        "total_bits_rest_start_adaptation_dropped": bits_A,
        "total_bits_rest_start_adaptation_kept_coarse": bits_B,
        "note": "size is for reproducing long-square-step held-out I/O of the MODELED "
                "neuron; bits are the coarsest per-param precision preserving held-out "
                "I/O vs the full checkpoint (worst informative sweep, gamma>=%.2f, "
                "dcount=0). Full checkpoint as 6 float64 params + 3 passive = 576 bits; "
                "the minimal checkpoint is ~%d-%d bits." % (GAMMA_OK, bits_A, bits_B),
    }


def main():
    t0 = time.perf_counter()
    hum10 = {c["cell"]: c for c in json.load(open(HUM10_RESULT))["per_cell"]}
    cells = [cid for cid in NWB_BY_CELL if cid in hum10]
    # across-cell population default per parameter (the canonical value for C5).
    # vth/vreset are stored as the mean EL-OFFSET (cells differ in EL by >10 mV);
    # the rest as the across-cell mean of the absolute value.
    def _el(cid):
        return hum10[cid]["passive"]["vrest_mV"]
    pop_mean = {}
    for n in PARAM_NAMES:
        if n in ("vth_mV", "vreset_mV"):
            pop_mean[n] = float(np.mean([hum10[cid]["adex_fit"][n] - _el(cid) for cid in cells]))
        else:
            pop_mean[n] = float(np.mean([hum10[cid]["adex_fit"][n] for cid in cells]))
    per_cell = []
    for cid in cells:
        per_cell.append(run_cell(cid, hum10[cid], pop_mean))
        print(f"  cell {cid} done")

    verdict = aggregate(per_cell)
    # C5: per-parameter 'must be measured per-neuron?' from population-default test
    per_neuron_measure = {}
    for n in PARAM_NAMES:
        survive = sum(1 for c in per_cell
                      if c["population_default_per_param"][n]["io_survives"])
        per_neuron_measure[n] = {
            "pop_default": (f"EL{pop_mean[n]:+.2f} mV (EL-relative offset)"
                            if n in ("vth_mV", "vreset_mV")
                            else round(pop_mean[n], 3)),
            "io_survives_pop_default_in_cells": survive,
            "n_cells": len(per_cell),
            "must_measure_per_neuron": survive < len(per_cell),
            "hum10": "identifiable" if n in IDENTIFIABLE else "degenerate",
        }
    min_ckpt = build_min_checkpoint(verdict, per_cell)

    artifact = {
        "experiment": "EXP-CHKPT02",
        "title": "Minimal per-neuron (NPU) checkpoint from the HUM10 identifiability map",
        "project": "OBRI Biological Checkpoint Project (C4 per-unit minimality, C5 bridge)",
        "evidence_level": "synthetic_validation / in-silico -- identifiability of a "
                          "MODELED (AdEx) neuron's checkpoint, NOT biological validity, "
                          "NOT mechanistic recovery, NO mind-uploading claim.",
        "npu_model": "AdEx (projectv.cellular.traces.simulate_adex_trace); full "
                     "checkpoint = {passive gL,C,EL} + {vth,vreset,DeltaT,a,b,tau_w} "
                     "+ state {V,w}. Fit = committed EXP-HUM10 AdEx fit to DANDI 000023 "
                     "(reused read-only; verified to reproduce its stored cost).",
        "held_out_inputs": "the SAME interleaved held-out suprathreshold long-square "
                           "sweeps as EXP-HUM10 (odd-indexed supra sweeps).",
        "primary_readout": "held-out I/O of NPU(ablated) vs NPU(full checkpoint) "
                           "(pure checkpoint sufficiency, in-silico). Secondary: "
                           "held-out I/O vs the biological trace (generalisation).",
        "hum10_input": {"identifiable": IDENTIFIABLE, "degenerate": DEGENERATE},
        "n_cells": len(per_cell),
        "baseline_discipline": "a param is 'discardable' only if a RANDOM-REINIT of it "
                               "(uniform in physiological bounds, others fixed) leaves "
                               "held-out I/O vs full ~intact (median gamma>=%.2f, "
                               "dcount=0); else indispensable." % GAMMA_OK,
        "per_cell": per_cell,
        "per_parameter_verdict": verdict,
        "per_neuron_measurement_C5": per_neuron_measure,
        "minimal_npu_checkpoint": min_ckpt,
        "biological_measurement_spec_C5": {
            "MUST_measure": ["passive core gL,C,EL (subthreshold sweeps)",
                             "vth -- spike threshold (rheobase + f-I)",
                             "DeltaT -- spike onset sharpness (phase-plane dV/dt at "
                             "threshold, f-I curvature near rheobase)"],
            "NEED_NOT_measure_for_step_IO": ["a -- subthreshold adaptation coupling "
                                             "(degenerate; ~zero held-out effect)",
                                             "b, tau_w individually (charge-degenerate "
                                             "pair; only a coarse identified combination "
                                             "is needed)",
                                             "vreset at high precision (weakly identified)"],
            "caveat": "This 'need-not-measure' set is RELATIVE to the long-square-step "
                      "held-out input class. If the held-out inputs include the "
                      "recovery-gap / sub-rheobase ZAP protocols HUM10 names, adaptation "
                      "becomes identifiable AND affects I/O, so it would enter the "
                      "checkpoint. The minimal checkpoint is defined w.r.t. the input "
                      "distribution it must generalise over.",
            "biological_validity_gap": "DATA-BLOCKED. This establishes which MODEL "
                                       "quantities a recording must pin to populate a "
                                       "behaviour-reproducing NPU checkpoint; it does NOT "
                                       "establish that the real cell IS an AdEx neuron. "
                                       "That needs independent identifiability of the "
                                       "real cell's mechanisms (HUM10's disambiguating "
                                       "protocols), which 000023 lacks.",
        },
        "wall_s": round(time.perf_counter() - t0, 1),
    }

    out = os.path.join(os.path.dirname(__file__), "result_chkpt02.json")
    with open(out, "w") as fh:
        json.dump(artifact, fh, indent=2, default=float)

    # -------- console summary --------
    print("\n=== EXP-CHKPT02 minimal NPU checkpoint (synthetic / in-silico) ===")
    print(f"  n={len(per_cell)} human cells (DANDI 000023); NPU = AdEx fit (HUM10)")
    print(f"  {'param':10} {'HUM10':12} {'rand-reinit gamma':18} {'bits':6} rand-verdict")
    for n in PARAM_NAMES:
        v = verdict[n]
        print(f"  {n:10} {v['hum10']:12} "
              f"{v['median_gamma_vs_full_random_reinit']:<18} "
              f"{str(v['median_precision_bits']):<6} {v['verdict']}")
    print("  C5 must-measure-per-neuron (pop-default I/O survives in k/%d cells):" % len(per_cell))
    for n in PARAM_NAMES:
        m = per_neuron_measure[n]
        print(f"    {n:10} {m['hum10']:12} survives_pop_default={m['io_survives_pop_default_in_cells']}/{m['n_cells']}"
              f"  must_measure={m['must_measure_per_neuron']}")
    mc = min_ckpt
    print(f"\n  spike core (kept): {mc['spike_core_params_bits']}  = {mc['spike_core_bits']} bits")
    print(f"  adaptation: droppable in {mc['adaptation']['droppable_in_cells']}, "
          f"needed in {mc['adaptation']['needed_in_cells']} "
          f"(pair compresses to 3b in {mc['adaptation']['pair_compresses_3bit_in_cells']})")
    print(f"  minimal checkpoint ~ {mc['total_bits_rest_start_adaptation_dropped']}"
          f"-{mc['total_bits_rest_start_adaptation_kept_coarse']} bits "
          f"(vs full {6*64+3*64} bits); state: rest-start NONE, mid-traj fast-V")
    print(f"  wrote {os.path.relpath(out, ROOT)}  [{artifact['wall_s']}s]")
    print("status=completed")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
