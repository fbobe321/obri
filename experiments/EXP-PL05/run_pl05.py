"""EXP-PL05 (M5) — MECHANISTIC FALSIFICATION by controlled ablation.

PRD v2.1 §9 (PL05) + §13 safeguards. We take the v2.1 candidate rule
(``magnitude_dependent`` / receptor-aware three-factor in
``projectv/circuits/plastic_synapse.py`` — reused READ-ONLY, NEVER edited) and ablate
one modeled mechanism at a time, then ask whether the KEY PL02/PL03 RESULTS deteriorate.

A complex model is superior ONLY if evidence shows a meaningful advantage (§9). So this is a
FALSIFICATION study: for every mechanism we report BOTH the ablations that break a result
(mechanism NECESSARY) AND the ablations that change nothing (mechanism NOT necessary for that
outcome) — we never hide a null, and a mechanism we'd expect to matter that does NOT is itself
the finding.

EVALUATION OUTCOMES (unchanged, measured on every ablation):
  O1  PL03 cross-arm PPR prediction / discriminator (Yamada 2024, SUMMARY-QUALIFIED):
        fit the depression (cAMP/LTD) arm, predict the held-out cGMP/LTP arm's SIGN
        (potentiation g>1) and PPR DIRECTION (decrease). Discriminator = reproduces LTD
        depression AND represents LTP potentiation AND PPR decreases.
  O2  Coincidence falsifier (Yamada): cyclase-alone (no KC) AND KC-alone (no cyclase) must
        BOTH leave the synapse flat. Breaks if either single factor drives plasticity.
  O3  PL02 bidirectional magnitude split (Davidson 2023): on the real MB circuit, paired
        odor+DA produces BOTH strong-depress and weak-potentiate (sign set by presyn
        magnitude); plus the odor->DA (change) vs DA->odor (no change) temporal asymmetry.

MECHANISMS ABLATED (§9):
  da_gating        remove dopamine-gating (modulator always-on)
  eligibility      remove the eligibility trace (instantaneous pre; no temporal bridging)
  ca_state         disable the local Ca-proxy state (freeze -> uniform sign)
  heterogeneity    disable magnitude-dependence / heterogeneity (uniform boutons)
  depression       disable the depression branch (s_neg = 0)
  potentiation     disable the potentiation branch (s_pos = 0)
  receptor         remove the compartment/receptor sign hook (rec forced +1)
  anatomy_shuffle  randomize the KC->MBON connectivity (anatomical control)

Implementation: ablations are applied via a READ-ONLY SUBCLASS of the candidate rule in THIS
file (the source module is not touched). SUMMARY-QUALIFIED: Yamada targets are published
scalar summaries (N=5-7; raw traces not public, audit 12b151c), not raw. No human->fly transfer.

Run: .venv/bin/python experiments/EXP-PL05/run_pl05.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import torch

torch.set_num_threads(1)  # PL01 convention: tiny tensors, single thread (no dispatch thrash)

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL02"))
sys.path.insert(0, os.path.join(ROOT, "experiments", "EXP-PL03"))

from projectv.circuits.plastic_synapse import (  # noqa: E402  (READ-ONLY reuse)
    MagnitudeDependentSynapse, PlasticityParams, baseline_gain_weights,
)
from synapse_ppr import ReleaseModel, fit_coupling_x  # noqa: E402  (READ-ONLY reuse)
from run_pl02 import build_inputs, run_protocol, classify  # noqa: E402  (READ-ONLY reuse)

RESULTS = os.path.join(os.path.dirname(__file__), "results_pl05.json")

# Yamada 2024 published summary scalars (SUMMARY-QUALIFIED; N=5-7; raw not public)
YAMADA = {
    "cAMP_LTD": {"DA_KC": {"epsc_pct": -55.0, "ppr_pct": +91.0},
                 "forskolin_KC": {"epsc_pct": -61.0, "ppr_pct": +72.0}},
    "cGMP_LTP": {"BAY_KC_x3": {"epsc_pct": +78.0, "ppr_pct": -25.0}},  # HELD OUT
}
REC_CAMP, REC_CGMP = -1.0, +1.0        # cAMP->depression pathway, cGMP->potentiation pathway
TOL = 1e-6


# ===========================================================================
# READ-ONLY SUBCLASS: the candidate rule with one or more mechanisms ablated.
# The source module plastic_synapse.py is NOT edited; we only re-express step().
# ===========================================================================
class AblatedMagnitude(MagnitudeDependentSynapse):
    """Candidate magnitude_dependent rule with per-mechanism ablation switches.

    Every switch defaults False (==> identical to the intact candidate; verified in tests).
    Setting a switch removes exactly ONE modeled mechanism so its necessity can be measured.
    """

    def __init__(self, w0, bouton_strength, params=None, *,
                 ablate_da_gating=False, ablate_eligibility=False, ablate_ca_state=False,
                 ablate_depression=False, ablate_potentiation=False, ablate_receptor=False):
        super().__init__(w0, bouton_strength, params)
        self.ablate_da_gating = ablate_da_gating
        self.ablate_eligibility = ablate_eligibility
        self.ablate_ca_state = ablate_ca_state
        self.ablate_depression = ablate_depression
        self.ablate_potentiation = ablate_potentiation
        self.ablate_receptor = ablate_receptor

    def step(self, pre, post, da, dt=1.0):
        pre, post = self._update_traces(pre, post, dt)
        d = np.asarray(da, dtype=np.float64)
        if self.ablate_da_gating:
            # modulator always-on: the DA third factor is present regardless of input da,
            # so a weight change no longer REQUIRES dopamine.
            d = np.ones(self.n_post, dtype=np.float64)
        if self.ablate_ca_state:
            # freeze the local Ca proxy -> the sign loses its magnitude dependence
            # (every synapse gets the same reference sign).
            s = np.tanh((self.theta - 0.0) / self.sign_width) * np.ones_like(self.ca)
        else:
            s = self.local_sign()
        s_pos = np.clip(s, 0.0, None)
        s_neg = np.clip(-s, 0.0, None)
        # --- Ablation acts on the RAW Davidson magnitude split (PRE-M), NOT on the effective
        # post-M branches. This is the mechanistically correct site: the "potentiation branch"
        # is the weak-bouton (s_pos) MACHINERY and the "depression branch" is the strong-bouton
        # (s_neg) MACHINERY -- an intrinsic presynaptic-magnitude property, decided BEFORE the
        # receptor sign flips the net DIRECTION. Zeroing the effective post-M branch (u_pos/u_neg)
        # would instead re-define the ablation by net sign, which under rec=-1 swaps which arm is
        # killed and WOULD change PL05's sign-based verdicts (e.g. it would make ablate_depression
        # zero the whole rec=-1 LTD drive -> break O1, flipping the "depression NOT necessary for
        # the Yamada LTD arm" negative finding). Keeping the ablation pre-M preserves every verdict
        # AND stays bit-identical to the old code for rec=+1. See the PL12 mirror note in
        # docs/research/PL05_ABLATION.md.
        if self.ablate_depression:
            s_neg = np.zeros_like(s_neg)
        if self.ablate_potentiation:
            s_pos = np.zeros_like(s_pos)
        s_eff = s_pos - s_neg                                 # (possibly ablated) magnitude split; == s if un-ablated
        elig = pre if self.ablate_eligibility else self.a_pre
        rec = np.ones(self.n_post, dtype=np.float64) if self.ablate_receptor else self.receptor_mod
        M = np.outer(elig, d * rec)
        # --- VALENCE-AWARE soft bound (PL12 mirror; projectv/circuits/plastic_synapse.py:336-363).
        # The soft bound follows the EFFECTIVE signed drive u = M * s_eff, so a net-potentiating
        # drive (u>0) self-limits toward g_max and a net-depressing one (u<0) toward g_min for BOTH
        # rec=+1 and rec=-1. For rec=+1 (M>=0): u_pos=M*s_pos, u_neg=M*s_neg -> bit-for-bit the old
        # bracket eta*M*(s_pos*(g_max-g) - s_neg*(g-g_min)). For rec=-1 the aversive arm now
        # soft-floors above g_min (graceful) instead of hard-pinning at the clip; the net Delta_g
        # SIGN is unchanged, so all ablation verdicts are preserved.
        u = M * s_eff
        u_pos = np.clip(u, 0.0, None)                         # net potentiation -> approach g_max
        u_neg = np.clip(-u, 0.0, None)                        # net depression  -> approach g_min
        dg = self.p.eta * (u_pos * (self.p.g_max - self.g) - u_neg * (self.g - self.p.g_min))
        self.g += dt * dg
        self._bounded()


ABLATIONS = {
    "intact":          {},
    "da_gating":       {"ablate_da_gating": True},
    "eligibility":     {"ablate_eligibility": True},
    "ca_state":        {"ablate_ca_state": True},
    "heterogeneity":   {"_uniform_bouton": True},          # handled via inputs, not step()
    "depression":      {"ablate_depression": True},
    "potentiation":    {"ablate_potentiation": True},
    "receptor":        {"ablate_receptor": True},
    "anatomy_shuffle": {"_shuffle_anatomy": True},          # handled via inputs, not step()
}
_INPUT_FLAGS = {"_uniform_bouton", "_shuffle_anatomy"}


def _step_kwargs(cfg):
    return {k: v for k, v in cfg.items() if k not in _INPUT_FLAGS}


# ===========================================================================
# O1 + O2 harness — single KC->MBON synapse (the Yamada / PL03 geometry)
# ===========================================================================
W0_1, B_1 = np.array([[1.0]]), np.array([[1.0]])


def _run_single(cfg, rec_sign, da, n=6, eta=0.2, theta_mult=1.5, pre=1.0):
    """Drive a single synapse through the (optionally ablated) candidate; return gain g."""
    p = PlasticityParams(seed=0, theta_mult=theta_mult, eta=eta)
    r = AblatedMagnitude(W0_1, B_1, p, **_step_kwargs(cfg))
    r.reset()
    r.set_receptor_mod([0], rec_sign)
    for _ in range(n):
        post = float((np.array([pre]) @ r.weights())[0])
        r.step(np.array([pre]), np.array([post]), np.array([da]))
    return float(r.g[0, 0])


def eval_pl03(cfg, x_ltd):
    """O1 discriminator + O2 coincidence for one ablation.

    LTD arm = cAMP pathway (rec=-1), LTP arm = cGMP pathway (rec=+1), same coincident drive.
    O1 holds iff: reproduces LTD depression (g<1) AND LTP potentiation (g>1) AND the
    LTD-calibrated release coupling forces a PPR DECREASE on the LTP arm (monotone: any g>1).
    """
    DA = 0.6
    g_ltd = _run_single(cfg, REC_CAMP, DA)
    g_ltp = _run_single(cfg, REC_CGMP, DA)
    reproduces_ltd = g_ltd < 1.0 - TOL
    represents_ltp = g_ltp > 1.0 + TOL
    # PPR direction on the LTP arm, using the LTD-only-calibrated coupling x (representative p0)
    p0 = float(np.clip((x_ltd + 0.98) / 2.0, x_ltd + 0.02, 0.98))
    rm = ReleaseModel(p0=p0, c=x_ltd / p0, p_cap=0.98)
    ppr_pct_ltp = rm.readout(g_ltp)["ppr_pct"] if represents_ltp else 0.0
    ppr_decrease = represents_ltp and ppr_pct_ltp < -TOL
    discriminator = bool(reproduces_ltd and represents_ltp and ppr_decrease)

    # O2 coincidence falsifier: BOTH single factors must leave the synapse flat.
    g_cyclase_alone = _run_single(cfg, REC_CGMP, da=DA, pre=0.0)   # cyclase present, NO KC
    g_kc_alone = _run_single(cfg, REC_CGMP, da=0.0, pre=1.0)       # KC present, NO cyclase
    cyclase_flat = abs(g_cyclase_alone - 1.0) < 1e-6
    kc_flat = abs(g_kc_alone - 1.0) < 1e-6
    coincidence_gated = bool(cyclase_flat and kc_flat)
    return {
        "g_LTD_cAMP": round(g_ltd, 4), "reproduces_LTD_depression": bool(reproduces_ltd),
        "g_LTP_cGMP": round(g_ltp, 4), "represents_LTP_potentiation": bool(represents_ltp),
        "LTP_ppr_pct_model": round(ppr_pct_ltp, 1), "predicts_LTP_PPR_decrease": bool(ppr_decrease),
        "O1_discriminator_holds": discriminator,
        "cyclase_alone_gain": round(g_cyclase_alone, 4), "cyclase_alone_flat": bool(cyclase_flat),
        "kc_alone_gain": round(g_kc_alone, 4), "kc_alone_flat": bool(kc_flat),
        "O2_coincidence_gated": coincidence_gated,
    }


# ===========================================================================
# O3 harness — real MB circuit: bidirectional magnitude split + temporal asymmetry
# ===========================================================================
def _make_circuit_rule(cfg, w0, bouton):
    p = PlasticityParams(seed=0)   # PL02 defaults (theta_mult=1.0 -> ~half/half split)
    return AblatedMagnitude(w0, bouton, p, **_step_kwargs(cfg))


def eval_pl02(cfg, base):
    """O3 on the real circuit: paired sign-split + magnitude monotonicity + temporal asymmetry.

    Honours the ablation's input-side variants: uniform boutons (heterogeneity) or a shuffled
    KC->MBON matrix (anatomy). Returns sign counts and the magnitude-split effect size.
    """
    w0, bouton, kc, d, touch, active_kc, targeted = base
    if cfg.get("_uniform_bouton"):
        bouton = np.where(bouton > 0, float(bouton[bouton > 0].mean()), 0.0)
    if cfg.get("_shuffle_anatomy"):
        # anatomical control: reassign each synapse's baseline efficacy AND bouton strength to
        # a RANDOM KC->MBON position (marginal distributions preserved, real wiring destroyed).
        rng = np.random.default_rng(12345)
        w0 = _shuffle_matched_bouton(w0, rng)
        bouton = _shuffle_matched_bouton(bouton, rng)

    protocols = {"paired": [("paired", 6)],
                 "odor_then_da": [("odor", 4), ("da", 4)],
                 "da_then_odor": [("da", 4), ("odor", 4)],
                 "odor_alone": [("odor", 6)]}
    rule = _make_circuit_rule(cfg, w0, bouton)
    dg = run_protocol(rule, kc, d, protocols["paired"])
    c = classify(dg, touch)

    # magnitude-split effect size: mean Dg in the weakest vs strongest Ca bin (paired)
    ca = rule.ca
    idx = np.where(touch)
    ca_t, dg_t = ca[idx], dg[idx]
    split = {"weak_bin_mean_dg": 0.0, "strong_bin_mean_dg": 0.0, "split_gap": 0.0,
             "frac_potentiate_weakbin": 0.0, "frac_depress_strongbin": 0.0}
    if ca_t.size >= 10:
        order = np.argsort(ca_t)
        ca_s, dg_s = ca_t[order], dg_t[order]
        k = max(1, ca_s.size // 8)
        weak_dg, strong_dg = dg_s[:k], dg_s[-k:]
        split = {
            "weak_bin_mean_dg": round(float(weak_dg.mean()), 6),
            "strong_bin_mean_dg": round(float(strong_dg.mean()), 6),
            "split_gap": round(float(weak_dg.mean() - strong_dg.mean()), 6),
            "frac_potentiate_weakbin": round(float((weak_dg > TOL).mean()), 3),
            "frac_depress_strongbin": round(float((strong_dg < -TOL).mean()), 3),
        }

    # temporal asymmetry: odor->DA should change, DA->odor should not; odor-alone gated by DA
    dg_od = run_protocol(rule, kc, d, protocols["odor_then_da"])
    dg_do = run_protocol(rule, kc, d, protocols["da_then_odor"])
    dg_oa = run_protocol(rule, kc, d, protocols["odor_alone"])
    n_od = int((np.abs(dg_od[touch]) > TOL).sum())
    n_do = int((np.abs(dg_do[touch]) > TOL).sum())
    n_oa = int((np.abs(dg_oa[touch]) > TOL).sum())

    return {
        "paired_n_strengthen": c["n_strengthen"], "paired_n_weaken": c["n_weaken"],
        "paired_bidirectional": bool(c["bidirectional"]),
        "mean_dg_up": c["mean_dg_up"], "mean_dg_down": c["mean_dg_down"],
        "magnitude_split": split,
        "odor_then_da_n_changed": n_od, "da_then_odor_n_changed": n_do,
        "odor_alone_n_changed": n_oa,
        "temporal_asymmetry_holds": bool(n_od > 0 and n_do == 0),
        "da_gating_holds": bool(n_oa == 0),
    }


def _shuffle_matched_bouton(bouton, rng):
    """Shuffle the per-synapse bouton strengths across positions (marginal preserved)."""
    out = bouton.copy()
    nz = np.where(out > 0)
    vals = out[nz].copy()
    rng.shuffle(vals)
    out[nz] = vals
    return out


# ===========================================================================
# main
# ===========================================================================
def main():
    t0 = time.time()
    print("EXP-PL05 (M5) — mechanistic falsification by ablation (SUMMARY-QUALIFIED on O1/O2)\n")

    # LTD-only release coupling x, calibrated on the published cAMP/LTD PPR increases paired
    # with the Yamada LTD EPSC gains (0.45, 0.39) — the PL03 fit/predict split; LTP never used.
    ppr_DA = 1.0 + YAMADA["cAMP_LTD"]["DA_KC"]["ppr_pct"] / 100.0
    ppr_FSK = 1.0 + YAMADA["cAMP_LTD"]["forskolin_KC"]["ppr_pct"] / 100.0
    # fit x on the published LTD EPSC gains (0.45, 0.39) <-> PPR increases (the PL03 calibration)
    x_ltd, rmse, _ = fit_coupling_x([(0.45, ppr_DA), (0.39, ppr_FSK)])
    print(f"LTD-arm release coupling x = {x_ltd:.4f} (RMSE {rmse:.4f}; calibrated on cAMP/LTD PPR only)\n")

    # shared circuit inputs for O3 (built ONCE, read-only)
    circ, w0, bouton, kc, d, targeted, d2, targeted2 = build_inputs(seed=0)
    plastic_mask = w0 > 0
    active_kc = kc > 0
    touch = np.zeros_like(w0, dtype=bool)
    touch[np.ix_(active_kc, targeted)] = True
    touch &= plastic_mask
    base = (w0, bouton, kc, d, touch, active_kc, targeted)

    rows = {}
    for name, cfg in ABLATIONS.items():
        o12 = eval_pl03(cfg, x_ltd)
        o3 = eval_pl02(cfg, base)
        rows[name] = {"O1_O2": o12, "O3": o3}

    intact = rows["intact"]
    # assemble per-mechanism necessity verdicts (compare each ablation to intact)
    verdict = {}
    for name in ABLATIONS:
        if name == "intact":
            continue
        a = rows[name]
        broke = []
        if intact["O1_O2"]["O1_discriminator_holds"] and not a["O1_O2"]["O1_discriminator_holds"]:
            broke.append("O1_PL03_discriminator")
        if intact["O1_O2"]["O2_coincidence_gated"] and not a["O1_O2"]["O2_coincidence_gated"]:
            broke.append("O2_coincidence")
        if intact["O3"]["paired_bidirectional"] and not a["O3"]["paired_bidirectional"]:
            broke.append("O3_bidirectional_split")
        if intact["O3"]["temporal_asymmetry_holds"] and not a["O3"]["temporal_asymmetry_holds"]:
            broke.append("O3_temporal_asymmetry")
        if intact["O3"]["da_gating_holds"] and not a["O3"]["da_gating_holds"]:
            broke.append("O3_da_gating(odor_alone)")
        verdict[name] = {"outcomes_broken": broke, "necessary": bool(broke)}

    result = {
        "experiment": "EXP-PL05",
        "milestone": "M5 — mechanistic falsification by controlled ablation",
        "prd": "v2.1 §9 (PL05) + §13",
        "evidence_level": "synthetic_validation (ablation on a modeled rule); the O1/O2 "
                          "BIOLOGICAL-prediction piece stays SUMMARY-QUALIFIED",
        "qualifier_biological": "summary-level, not raw-trace-validated (Yamada 2024 N=5-7; "
                                "raw traces not public, audit 12b151c)",
        "no_human_to_fly_transfer": True,
        "strict_note": "a complex model wins ONLY with demonstrated advantage; ablations that "
                       "change NOTHING are reported explicitly (not hidden) and are findings.",
        "outcomes": {
            "O1": "PL03 cross-arm PPR prediction / discriminator (held-out cGMP/LTP from cAMP/LTD fit)",
            "O2": "coincidence falsifier (cyclase-alone AND KC-alone must both be flat)",
            "O3": "PL02 bidirectional magnitude split + odor->DA vs DA->odor temporal asymmetry",
        },
        "ltd_coupling_x": round(x_ltd, 5),
        "per_ablation": rows,
        "necessity_verdict": verdict,
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }
    with open(RESULTS, "w") as f:
        json.dump(result, f, indent=2)

    # ---- console table -----------------------------------------------------
    print(f"{'ablation':16s} {'O1 disc':>8s} {'O2 coinc':>9s} {'O3 bidir':>9s} "
          f"{'O3 asym':>8s} {'O3 DAgate':>10s}  outcomes_broken")
    for name in ABLATIONS:
        r = rows[name]
        o1 = r["O1_O2"]["O1_discriminator_holds"]
        o2 = r["O1_O2"]["O2_coincidence_gated"]
        b = r["O3"]["paired_bidirectional"]
        asym = r["O3"]["temporal_asymmetry_holds"]
        dag = r["O3"]["da_gating_holds"]
        broke = "" if name == "intact" else ",".join(verdict[name]["outcomes_broken"]) or "(none)"
        print(f"{name:16s} {str(o1):>8s} {str(o2):>9s} {str(b):>9s} {str(asym):>8s} "
              f"{str(dag):>10s}  {broke}")
    print(f"\n[done] {time.time()-t0:.1f}s -> {RESULTS}")
    return result


if __name__ == "__main__":
    main()
