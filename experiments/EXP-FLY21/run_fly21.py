"""EXP-FLY21 runner -- LIF vs AdEx in the real-connectome spiking MB circuit, across
MULTIPLE drive conditions.

Pipeline:
  1. Extract the MB PN->KC->MBON sub-circuit (real FlyWire/Shiu 630 connectivity).
  2. CALIBRATE the two synaptic/APL scales ONCE on the LIF model at medium drive to put
     KC coding in a biological sparse regime (~5-10% KCs active during an odor). These
     scales are then FROZEN and used IDENTICALLY for LIF and AdEx -- the only thing that
     changes between the two runs is the adaptation current.
  3. Run LIF and AdEx across drive conditions (low/med/high sustained, transient pulse,
     repeated pulses) x seeds; measure firing-rate adaptation, KC sparseness over time,
     MBON gain/accommodation, stability, and compute cost.
  4. Secondary robustness: re-run the sustained-drive sweep with APL feedback OFF.

Run: .venv/bin/python experiments/EXP-FLY21/run_fly21.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import torch

HERE = os.path.dirname(__file__)
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, HERE)

from projectv.circuits.mushroom_body import extract_circuit, make_odor  # noqa: E402
import torch_adex as ta  # noqa: E402

RESULTS = os.path.join(HERE, "results", "fly21_lif_vs_adex.json")
DEVICE = torch.device("cpu")
DTYPE = torch.float32


# ----------------------------------------------------------------------------- metrics
def window_steps(dt, t0_ms, t1_ms):
    return round(t0_ms / dt), round(t1_ms / dt)


def active_frac_in_window(res, kc_spk_per_step, w0, w1, n_kc):
    """Fraction of KCs that fired at least once in [w0,w1) steps (needs per-KC, so we use
    the per-step count as sparseness proxy: mean active KCs per ms / n_kc)."""
    seg = kc_spk_per_step[w0:w1]
    # mean simultaneously-active KCs per step, normalised by population
    return float(seg.mean()) / n_kc


def rate_in_window(per_step, w0, w1, dt):
    """Population spikes/sec summed over the layer within the window."""
    seg = per_step[w0:w1]
    dur_s = (w1 - w0) * dt * 1e-3
    return float(seg.sum()) / dur_s if dur_s > 0 else 0.0


def adaptation_index(early, late):
    """(early - late)/(early + late); + => adaptation (late < early)."""
    d = early + late
    return float((early - late) / d) if d > 0 else 0.0


# ----------------------------------------------------------------------------- protocols
def build_protocol(name, dt):
    """Return (n_steps, pulses, odor_window_ms, early_ms, late_ms) for a condition.

    odor_window = (on_ms, off_ms) of the (first/representative) odor presentation.
    early/late are sub-windows within the sustained odor for adaptation measurement."""
    pre = 80.0
    if name == "sustained":
        dur = 420.0
        on, off = pre, pre + dur
        total = off + 80.0
        pulses = [(round(on / dt), round(off / dt))]
        early = (on + 20.0, on + 120.0)     # first 100 ms of odor (after onset transient)
        late = (off - 100.0, off)            # last 100 ms of odor
        return round(total / dt), pulses, (on, off), early, late
    if name == "transient":
        dur = 50.0
        on, off = pre, pre + dur
        total = off + 150.0
        pulses = [(round(on / dt), round(off / dt))]
        early = (on, on + 25.0)
        late = (on + 25.0, off)
        return round(total / dt), pulses, (on, off), early, late
    if name == "repeated":
        # 5 pulses: 50 ms on / 100 ms off
        n_pulse, on_ms, off_ms = 5, 50.0, 100.0
        pulses, t = [], pre
        for _ in range(n_pulse):
            pulses.append((round(t / dt), round((t + on_ms) / dt)))
            t += on_ms + off_ms
        total = t + 100.0
        first = pulses[0]
        last = pulses[-1]
        early = (first[0] * dt, first[1] * dt)
        late = (last[0] * dt, last[1] * dt)
        return round(total / dt), pulses, (pre, pre + on_ms), early, late
    raise ValueError(name)


# ----------------------------------------------------------------------------- calibration
def calibrate(weights, circ, active_pn, dt):
    """Find (pn_kc_scale, k_apl) so LIF at med drive recruits a biological-sparse KC
    fraction during an odor (~5-15% of KCs fire at least once). Grid search; pick the
    combo whose KC recruitment is closest to target without runaway."""
    target_recruit = 0.10
    n_steps, pulses, (on, off), early, late = build_protocol("sustained", dt)
    pn = ta.make_pn_drive(weights.n_pn, active_pn, 100.0, n_steps, dt, DEVICE,
                          seed=0, pulses=pulses)
    best = None
    for pn_kc_scale in [0.4, 0.8, 1.4]:
        for k_apl in [0.01, 0.04]:
            w2 = ta.build_weights(circ, pn_kc_scale, 1.0, DEVICE, DTYPE)
            cfg = ta.SimConfig(model="LIF", dt=dt, apl_on=True, k_apl=k_apl,
                               pn_kc_scale=pn_kc_scale, kc_mbon_scale=1.0, seed=0)
            res = ta.simulate(w2, pn, cfg, DEVICE, DTYPE)
            recruit = res["kc_n_fired"] / weights.n_kc
            peak = float(res["kc_spk_per_step"][round(on/dt):round(off/dt)].max()) / weights.n_kc
            # target recruitment, penalise silence and runaway (peak > 40% simultaneous)
            score = abs(recruit - target_recruit) + (1.0 if recruit < 0.01 else 0.0) \
                + (1.0 if peak > 0.4 else 0.0)
            if best is None or score < best[0]:
                best = (score, pn_kc_scale, k_apl, peak, recruit, res["kc_total"])
    return best


# ----------------------------------------------------------------------------- one run
def run_condition(circ, weights_dummy, active_pn, dt, pn_kc_scale, k_apl,
                  kc_mbon_scale, name, model, apl_on, seeds):
    weights = ta.build_weights(circ, pn_kc_scale, kc_mbon_scale, DEVICE, DTYPE)
    # drive rate per condition
    rate = {"sustained_low": 50.0, "sustained_med": 100.0, "sustained_high": 200.0,
            "transient": 100.0, "repeated": 100.0}
    proto = "sustained" if name.startswith("sustained") else name
    n_steps, pulses, (on, off), early, late = build_protocol(proto, dt)
    r = rate[name]

    agg = {"kc_total": [], "mb_total": [], "kc_n_fired": [], "mb_n_fired": [],
           "kc_early_rate": [], "kc_late_rate": [], "mb_early_rate": [], "mb_late_rate": [],
           "kc_sparse_early": [], "kc_sparse_late": [], "wall_s": [], "w_final": []}
    psth_kc_acc, psth_mb_acc = [], []
    for sd in seeds:
        pn = ta.make_pn_drive(weights.n_pn, active_pn, r, n_steps, dt, DEVICE,
                              seed=sd, pulses=pulses)
        cfg = ta.SimConfig(model=model, dt=dt, apl_on=apl_on, k_apl=k_apl,
                           pn_kc_scale=pn_kc_scale, kc_mbon_scale=kc_mbon_scale, seed=sd)
        t0 = time.time()
        res = ta.simulate(weights, pn, cfg, DEVICE, DTYPE)
        wall = time.time() - t0
        e0, e1 = window_steps(dt, *early)
        l0, l1 = window_steps(dt, *late)
        agg["kc_total"].append(res["kc_total"])
        agg["mb_total"].append(res["mb_total"])
        agg["kc_n_fired"].append(res["kc_n_fired"])
        agg["mb_n_fired"].append(res["mb_n_fired"])
        agg["kc_early_rate"].append(rate_in_window(res["kc_spk_per_step"], e0, e1, dt))
        agg["kc_late_rate"].append(rate_in_window(res["kc_spk_per_step"], l0, l1, dt))
        agg["mb_early_rate"].append(rate_in_window(res["mb_spk_per_step"], e0, e1, dt))
        agg["mb_late_rate"].append(rate_in_window(res["mb_spk_per_step"], l0, l1, dt))
        agg["kc_sparse_early"].append(active_frac_in_window(res, res["kc_spk_per_step"], e0, e1, weights.n_kc))
        agg["kc_sparse_late"].append(active_frac_in_window(res, res["kc_spk_per_step"], l0, l1, weights.n_kc))
        agg["wall_s"].append(wall)
        agg["w_final"].append(res["w_kc_mean_final"])
        psth_kc_acc.append(res["kc_psth"])
        psth_mb_acc.append(res["mb_psth"])

    def m(k):
        return float(np.mean(agg[k]))
    kc_adapt = adaptation_index(m("kc_early_rate"), m("kc_late_rate"))
    mb_adapt = adaptation_index(m("mb_early_rate"), m("mb_late_rate"))
    return {
        "condition": name, "model": model, "apl_on": apl_on, "drive_hz": r,
        "n_seeds": len(seeds),
        "kc_total": m("kc_total"), "mb_total": m("mb_total"),
        "kc_n_fired": m("kc_n_fired"), "mb_n_fired": m("mb_n_fired"),
        "kc_early_rate_hz": m("kc_early_rate"), "kc_late_rate_hz": m("kc_late_rate"),
        "mb_early_rate_hz": m("mb_early_rate"), "mb_late_rate_hz": m("mb_late_rate"),
        "kc_adaptation_index": kc_adapt, "mb_adaptation_index": mb_adapt,
        "kc_sparse_early": m("kc_sparse_early"), "kc_sparse_late": m("kc_sparse_late"),
        "w_kc_mean_final_mv": m("w_final"),
        "wall_s": m("wall_s"),
        "kc_psth_mean": np.mean(psth_kc_acc, axis=0).round(2).tolist(),
        "mb_psth_mean": np.mean(psth_mb_acc, axis=0).round(2).tolist(),
    }


def pct_diff(adex, lif):
    return round(100.0 * (adex - lif) / lif, 1) if lif else None


def main():
    t_start = time.time()
    torch.manual_seed(0)
    print("EXP-FLY21 -- LIF vs AdEx in the real-connectome spiking MB circuit\n")
    circ = extract_circuit()
    print("[1] MB sub-circuit (real FlyWire/Shiu 630 structure):", circ.counts())

    dt = 0.25   # ms; << T_MBR(20), tau(5), tau_w(100) so integration stays stable; same
                # dt for LIF and AdEx so the mechanism contrast is unaffected by discretisation
    # fixed odor: ~40% of PNs active (one odor, shared across all conditions & models)
    rng = np.random.default_rng(7)
    # ~40% of PNs active per odor: the Shiu-630 MB has sparse KC->PN sampling (mean KC
    # in-degree ~3.8 PNs), so a broad odor is needed to put KCs into a firing regime where
    # the adaptation mechanism can act. Documented modelling choice (not a biological claim).
    n_active_pn = max(1, int(0.40 * circ.n_pn))
    active_pn = np.sort(rng.choice(circ.n_pn, size=n_active_pn, replace=False))
    print(f"    odor = {n_active_pn}/{circ.n_pn} PNs active")

    weights0 = ta.build_weights(circ, 1.0, 1.0, DEVICE, DTYPE)
    print("[2] Calibrating synaptic/APL scales on LIF (med drive, target ~10% KC recruited)...")
    score, pn_kc_scale, k_apl, peak, recruit, kct = calibrate(weights0, circ, active_pn, dt)
    kc_mbon_scale = 0.08   # fixed modest KC->MBON scale (MBONs integrate many KCs)
    print(f"    -> pn_kc_scale={pn_kc_scale}, k_apl={k_apl}  (peak KC active={peak:.3f}, "
          f"recruited={recruit:.4f}, kc_total={kct})")

    conditions = ["sustained_low", "sustained_med", "sustained_high", "transient", "repeated"]
    seeds = [0, 1]
    runs = {"LIF": {}, "AdEx": {}}
    print("\n[3] Running conditions (APL on) ...")
    for name in conditions:
        for model in ["LIF", "AdEx"]:
            res = run_condition(circ, weights0, active_pn, dt, pn_kc_scale, k_apl,
                                kc_mbon_scale, name, model, apl_on=True, seeds=seeds)
            runs[model][name] = res
            print(f"    {name:16s} {model:5s}: KC_tot={res['kc_total']:.0f} "
                  f"KC_rate e/l={res['kc_early_rate_hz']:.0f}/{res['kc_late_rate_hz']:.0f} "
                  f"KC_AI={res['kc_adaptation_index']:+.3f} | "
                  f"MBON_tot={res['mb_total']:.0f} MBON_AI={res['mb_adaptation_index']:+.3f} "
                  f"w={res['w_kc_mean_final_mv']:.2f}mV wall={res['wall_s']:.2f}s")

    # APL-off robustness (sustained sweep only)
    print("\n[4] Robustness: APL feedback OFF (sustained sweep) ...")
    runs_aploff = {"LIF": {}, "AdEx": {}}
    for name in ["sustained_low", "sustained_med", "sustained_high"]:
        for model in ["LIF", "AdEx"]:
            res = run_condition(circ, weights0, active_pn, dt, pn_kc_scale, 0.0,
                                kc_mbon_scale, name, model, apl_on=False, seeds=seeds)
            runs_aploff[model][name] = res
            print(f"    {name:16s} {model:5s}: KC_tot={res['kc_total']:.0f} "
                  f"KC_AI={res['kc_adaptation_index']:+.3f} MBON_tot={res['mb_total']:.0f}")

    # ---- comparison table ----
    comparison = {}
    for name in conditions:
        L, A = runs["LIF"][name], runs["AdEx"][name]
        comparison[name] = {
            "kc_total_LIF": round(L["kc_total"], 1), "kc_total_AdEx": round(A["kc_total"], 1),
            "kc_total_pct_change": pct_diff(A["kc_total"], L["kc_total"]),
            "mb_total_LIF": round(L["mb_total"], 1), "mb_total_AdEx": round(A["mb_total"], 1),
            "mb_total_pct_change": pct_diff(A["mb_total"], L["mb_total"]),
            "kc_late_rate_LIF": round(L["kc_late_rate_hz"], 1),
            "kc_late_rate_AdEx": round(A["kc_late_rate_hz"], 1),
            "kc_late_rate_pct_change": pct_diff(A["kc_late_rate_hz"], L["kc_late_rate_hz"]),
            "kc_AI_LIF": round(L["kc_adaptation_index"], 3),
            "kc_AI_AdEx": round(A["kc_adaptation_index"], 3),
            "mb_AI_LIF": round(L["mb_adaptation_index"], 3),
            "mb_AI_AdEx": round(A["mb_adaptation_index"], 3),
            "kc_sparse_late_LIF": round(L["kc_sparse_late"], 5),
            "kc_sparse_late_AdEx": round(A["kc_sparse_late"], 5),
            "kc_sparse_late_pct_change": pct_diff(A["kc_sparse_late"], L["kc_sparse_late"]),
        }

    # compute-cost summary
    lif_walls = [runs["LIF"][c]["wall_s"] for c in conditions]
    adex_walls = [runs["AdEx"][c]["wall_s"] for c in conditions]
    cost = {
        "mean_wall_s_LIF": round(float(np.mean(lif_walls)), 3),
        "mean_wall_s_AdEx": round(float(np.mean(adex_walls)), 3),
        "adex_overhead_pct": pct_diff(float(np.mean(adex_walls)), float(np.mean(lif_walls))),
        "n_kc": circ.n_kc, "n_mbon": circ.n_mbon, "dt_ms": dt,
    }

    out = {
        "experiment": "EXP-FLY21",
        "title": "LIF vs AdEx neuron-model swap in the real-connectome spiking MB circuit",
        "evidence_class": "synthetic_validation",
        "scope": ("Real connectome STRUCTURE (FlyWire/Shiu 630, PN->KC->MBON via "
                  "extract_circuit) with MODELLED point-neuron dynamics. The ONLY difference "
                  "between LIF and AdEx is a spike-frequency adaptation current w with "
                  "(a_sub,b,tau_w) carried over from the EXP-N02/EXP-D05b human-neuron AdEx "
                  "fit (a_nS=1.0,b_pA=40,tau_w=100ms), NOT re-fit here. Mechanism-substitution "
                  "study: measures whether the single-neuron adaptation mechanism changes "
                  "circuit dynamics and in which direction, across multiple drive conditions."),
        "caveat": ("This does NOT prove AdEx is more faithful in the fly. There is no fly "
                   "recording of this circuit's adaptation to validate against. e3_biological "
                   "= not_evaluable. A null result (AdEx~LIF) would be reported as such."),
        "adex_adaptation_params": {
            "source": "EXP-N02 / EXP-D05b human-neuron AdEx fit (reference cell 676839274)",
            "a_nS": ta.ADEX_A_NS, "b_pA": ta.ADEX_B_PA, "tau_w_ms": ta.ADEX_TAU_W_MS,
            "ref_gL_nS": round(ta.REF_GL_NS, 3), "ref_dynamic_range_mV": ta.REF_DR_MV,
            "transferred_to_circuit": {
                "a_sub_dimensionless": round(ta.A_SUB, 4),
                "b_frac_of_dynamic_range": round(ta.B_FRAC, 4),
                "b_v_mV": round(ta.B_V_NOMINAL, 3),
                "tau_w_ms": ta.TAU_W,
                "note": ("tau_w and a_sub transfer directly (a timescale and a conductance "
                         "ratio); b transferred as a per-spike fraction of each neuron's "
                         "spike-to-rest dynamic range (circuit DR=7mV).")},
        },
        "circuit_counts": circ.counts(),
        "n_pn_active": int(n_active_pn),
        "calibration": {"pn_kc_scale": pn_kc_scale, "k_apl": k_apl,
                        "kc_mbon_scale": kc_mbon_scale, "target_kc_recruit": 0.10,
                        "achieved_kc_recruit": round(recruit, 4),
                        "achieved_peak_simultaneous": round(peak, 4),
                        "note": "calibrated on LIF, frozen for AdEx"},
        "conditions_tested": conditions,
        "n_conditions": len(conditions),
        "runs_apl_on": runs,
        "runs_apl_off": runs_aploff,
        "comparison_apl_on": comparison,
        "compute_cost": cost,
        "runtime_s": round(time.time() - t_start, 2),
        "status": "completed",
    }
    os.makedirs(os.path.dirname(RESULTS), exist_ok=True)
    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2)
    print(f"\n[done] {time.time()-t_start:.1f}s -> {RESULTS}")
    def fmt(x):
        return f"{x:+}%" if x is not None else "n/a"
    print("\n[comparison: AdEx vs LIF, % change]")
    for name in conditions:
        c = comparison[name]
        print(f"  {name:16s}: KC_tot {fmt(c['kc_total_pct_change'])}  "
              f"KC_late_rate {fmt(c['kc_late_rate_pct_change'])}  "
              f"MBON_tot {fmt(c['mb_total_pct_change'])}  "
              f"KC_AI {c['kc_AI_LIF']}->{c['kc_AI_AdEx']}")
    print(f"\n[cost] LIF {cost['mean_wall_s_LIF']}s vs AdEx {cost['mean_wall_s_AdEx']}s "
          f"({fmt(cost['adex_overhead_pct'])})")
    return out


if __name__ == "__main__":
    main()
