"""EXP-BWSI02 -- Causal necessity != correlation (OBRI BWSI milestone B2, the user's Experiment C).

A change that CORRELATES with learning is NOT necessarily the information that STORES the memory.
A "sufficiency reconstruction" (I stored X and the circuit works) does not prove X IS the memory --
you need CAUSAL evidence: ablate/reverse the candidate store -> is the learned behaviour abolished?
restore -> recovered? And the discriminating rigor test: plant a correlated-but-non-causal DECOY
and show (a) a naive "store everything that changed during learning" reconstruction is misled by it,
while (b) the causal perturb-and-measure test correctly identifies the true store and rejects it.

This is a NEW module. It is a READ-ONLY consumer of the FROZEN machinery:
  * experiments/EXP-CHKPT01/chkpt.py, run_chkpt01.py  -- full_checkpoint/reconstruct, odor/KC-code
    builders, PL04 training loop, behaviour metrics, paired/ci95 stats (all read-only);
  * experiments/EXP-PL01/baseline.py                  -- the spiking gamma1pedc compartment (NPU);
  * experiments/EXP-PL04/run_pl04.py                  -- present/kc_code/similar_pn/rate_readout/
                                                         spiking_readout (the odor-association task);
  * projectv/circuits/plastic_synapse.py              -- the SPU (per-synapse gain g + local rule) +
                                                         the ObservationModel (Ca / ACh observables).
Nothing in those files is modified. The only new state is the planted decoy X, maintained here.

GROUND TRUTH = the trained MB gamma1pedc circuit (PL04 / CHKPT01, `three_factor` -- the clean rule).
The CANDIDATE MEMORY STORE = the learned KC->MBON gain deltas g (g_naive == 1 everywhere).

SCOPE / HONESTY (hard, carried from docs/BWSI_PROJECT.md + CHKPT01):
  synthetic_validation / in-silico CAUSAL IDENTIFICATION in a MODELLED circuit with KNOWN ground
  truth. This is Question B (what the MINIMUM representation is, in silico), NOT Question A (where
  REAL biological memories live -- DATA-BLOCKED). `e3_biological = not_evaluable`. NO mind-uploading
  / captured-a-mind / biological-reconstruction claim. The decoy X is a FAIR, fully-documented
  construction; we state exactly how it correlates with learning and WHY it is causally inert, and we
  preserve negatives / per-seed disagreement. Behaviour is read on held-out UNSEEN odors where
  relevant. torch.set_num_threads(1); 5 seeds; deterministic; bounded.

Run: .venv/bin/python experiments/EXP-BWSI02/exp_bwsi02.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np
import torch

torch.set_num_threads(1)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-CHKPT01"),
          os.path.join(ROOT, "experiments", "EXP-PL01"),
          os.path.join(ROOT, "experiments", "EXP-PL04"),
          os.path.join(ROOT, "experiments", "EXP-PL18")):
    if p not in sys.path:
        sys.path.insert(0, p)

from baseline import (  # noqa: E402  (READ-ONLY: PL01 spiking compartment + NPU)
    build_compartment, SimConfig, FixedWeightMBCompartment,
)
from projectv.circuits.plastic_synapse import (  # noqa: E402  (READ-ONLY: SPU + observation model)
    PlasticityParams, baseline_gain_weights, make_rule, ObservationModel, ObservationParams,
)
import run_pl04 as pl04  # noqa: E402  (READ-ONLY: odor-association task)
from run_pl04 import present, rate_readout, spiking_readout  # noqa: E402
import run_chkpt01 as rc  # noqa: E402  (READ-ONLY: odor/KC builders, metrics, stats, checkpoint loop)
import chkpt  # noqa: E402  (READ-ONLY: full_checkpoint / reconstruct / sizes)

RESULTS = os.path.join(HERE, "result_bwsi02.json")

SEEDS = [0, 1, 2, 3, 4]
RULE = "three_factor"           # the clean, strong-signal rule (CHKPT01 ground truth)
G_NAIVE = chkpt.G_NAIVE         # == 1.0 (the known structural baseline gain)
TOL = 1e-12


# ============================================================================================
# small gain shim so rate_readout / rc.readouts / rc.behaviour_metrics work on a bare gain array
# ============================================================================================
class GainShim:
    """A minimal object exposing .weights() = g * w0 -- exactly what the MBON valence readout uses.
    Lets us evaluate ANY candidate gain (trained / ablated / restored / decoy) with the FROZEN
    readout functions, with no plasticity state attached."""
    def __init__(self, g, w0):
        self.g = np.asarray(g, dtype=np.float64)
        self.w0 = np.asarray(w0, dtype=np.float64)

    def weights(self):
        return self.g * self.w0


def metrics_of_gain(g, w0, kcs, before):
    """PL04/CHKPT01 behaviour metrics (csplus_pct, discrimination, specificity, generalization_frac)
    for a candidate gain g, vs the naive 'before' readouts."""
    after = rc.readouts(GainShim(g, w0), kcs)
    return rc.behaviour_metrics(before, after), after


def csplus_readout(g, w0, kcs):
    return float(rate_readout(GainShim(g, w0), kcs["csplus"]))


def discrimination(g, w0, kcs):
    """CS- readout minus CS+ readout: aversive learning DEPRESSES CS+ -> margin > 0 == discrimination."""
    af = rc.readouts(GainShim(g, w0), kcs)
    return float(af["csminus"] - af["csplus"])


# ============================================================================================
# the planted DECOY X -- correlated-but-non-causal
# ============================================================================================
# X is a persistent PRESYNAPTIC consolidation marker on the KC->MBON synapses: it accumulates on
# the CS+-active, dopamine-bathed synapses once per reinforced CS+ trial. Biologically it stands in
# for a presynaptic Ca / release-site potentiation marker (exactly the quantity Davidson 2023 and the
# PL02 ObservationModel caution is OBSERVED but is NOT the postsynaptic weight). It therefore:
#   (i)  CHANGES systematically with CS+ exposure (it is DRIVEN by the same CS+/DA pairing events that
#        drive the real memory g) -> it co-varies with learning, on the SAME synapses as g;
#   (ii) is OBSERVABLE (it maps to a saturating calcium-like dF/F via the frozen ObservationModel);
#   (iii) is causally INERT for the learned valence readout, which is kc @ (g * w0): X never enters
#        that product. Ablating X leaves every behaviour readout BIT-IDENTICAL (verified), so X cannot
#        be the store. This is a FAIR decoy, not a strawman: it is the real confound (a CS+-specific,
#        measurable, co-varying presynaptic signal) that a "measure/record everything that changed"
#        pipeline would mistake for the memory.
def decoy_increment(kc_csplus, da):
    """One CS+ reinforced trial's contribution to the decoy: accumulate on CS+-active synapses in the
    DA-bathed compartments (both gamma1pedc MBONs)."""
    pre = (np.asarray(kc_csplus, dtype=np.float64) > 0).astype(np.float64)   # CS+-active KCs
    comp = (np.asarray(da, dtype=np.float64) > 0).astype(np.float64)         # DA-bathed MBONs
    return np.outer(pre, comp)


def train_with_snapshots(rule, kcs, d, before, w0, n_trials=rc.N_TRIALS):
    """PL04 acquisition (g changes ONLY via the frozen local rule.step inside `present`), while we
    ALSO accumulate the decoy X on the side and snapshot the memory + decoy signal per trial so we can
    quantify how tightly X co-varies with the learning signal."""
    zero_d = np.zeros_like(d)
    X = np.zeros_like(rule.g)
    cs_syn = (np.asarray(kcs["csplus"], dtype=np.float64) > 0)[:, None] & (np.asarray(d) > 0)[None, :]
    mem_sig, decoy_sig = [], []
    for _ in range(n_trials):
        present(rule, kcs["csplus"], d)        # CS+ paired -> g depresses on CS+ synapses (the memory)
        present(rule, kcs["csminus"], zero_d)  # CS- unpaired -> no reinforcement
        X += decoy_increment(kcs["csplus"], d)  # decoy accumulates on the SAME CS+/DA synapses
        # memory signal = CS+ readout DEPRESSION so far; decoy signal = mean decoy on CS+ synapses
        mem_sig.append(before["csplus"] - csplus_readout(rule.g, w0, kcs))
        decoy_sig.append(float(X[cs_syn].mean()) if cs_syn.any() else 0.0)
    return X, np.asarray(mem_sig), np.asarray(decoy_sig), cs_syn


def pearson(a, b):
    a = np.asarray(a, float); b = np.asarray(b, float)
    if a.size < 2 or np.std(a) < 1e-15 or np.std(b) < 1e-15:
        return float("nan")
    return float(np.corrcoef(a, b)[0, 1])


def jaccard_support(mask_a, mask_b):
    a = set(np.where(np.asarray(mask_a).ravel())[0]); b = set(np.where(np.asarray(mask_b).ravel())[0])
    return len(a & b) / max(1, len(a | b))


# ============================================================================================
# per-seed experiment
# ============================================================================================
def run_seed(circ, cfg, d, seed):
    sim = FixedWeightMBCompartment(circ, cfg, device="cpu")
    odors, kcs = rc.build_odors_kcs(circ, sim, seed)
    w0, bouton = baseline_gain_weights(circ.W_KC_MBON)
    rule = make_rule(RULE, w0, bouton, PlasticityParams(seed=seed, eta=pl04.LEARN_ETA))

    before = rc.readouts(rule, kcs)            # naive readouts (g == 1)
    g_naive = rule.g.copy()                    # all ones (the known structural baseline)
    X, mem_sig, decoy_sig, cs_syn = train_with_snapshots(rule, kcs, d, before, w0)
    g_trained = rule.g.copy()

    # ---- behaviour readouts for the four causal states of the candidate store g ----
    bm_tr, after_tr = metrics_of_gain(g_trained, w0, kcs, before)      # trained (store present)
    bm_abl, after_abl = metrics_of_gain(g_naive, w0, kcs, before)      # ABLATE g  (reset to naive)
    bm_res, after_res = metrics_of_gain(g_trained, w0, kcs, before)    # RESTORE g (== trained)

    R0 = before["csplus"]
    R_tr = after_tr["csplus"]; R_abl = after_abl["csplus"]; R_res = after_res["csplus"]
    D_learn = R0 - R_tr                                                # learned CS+ depression (the memory effect)
    frac_remaining_abl = (R0 - R_abl) / D_learn if abs(D_learn) > 1e-12 else 0.0  # learned CS+ effect left
    disc_tr = discrimination(g_trained, w0, kcs)
    disc_abl = discrimination(g_naive, w0, kcs)
    disc_res = discrimination(g_trained, w0, kcs)

    # ---- T1 SUFFICIENCY: store ONLY g (fresh naive circuit) -> reconstruct -> reproduce behaviour ----
    # Use the FROZEN checkpoint->reconstruct loop: a SEPARATE fresh (circ,sim,rule) built from a
    # checkpoint that carries the learned gain. Readout + generalization must match the trained circuit.
    rule_src = make_rule(RULE, w0, bouton, PlasticityParams(seed=seed, eta=pl04.LEARN_ETA))
    rule_src.g = g_trained.copy()
    cp = chkpt.full_checkpoint(circ, cfg, sim, rule_src, d)
    circ2, sim2, rule2, _ = chkpt.reconstruct(cp)
    bm_recon, after_recon = metrics_of_gain(rule2.g, rule2.w0, kcs, before)
    suff_readout_exact = all(after_tr[k] == after_recon[k] for k in after_tr)
    suff_gen = bm_recon["generalization_frac"]

    # ---- T2 the decoy: changed-during-learning? and causally-inert? ----
    # (i) X changes during learning: magnitude + temporal correlation with the learning signal.
    dX = X
    changed_X_mask = dX > TOL
    changed_g_mask = np.abs(g_trained - g_naive) > TOL
    n_changed_X = int(changed_X_mask.sum()); n_changed_g = int(changed_g_mask.sum())
    temporal_corr = pearson(mem_sig, decoy_sig)                        # does X track the learning signal over trials?
    # spatial: |delta g| vs decoy magnitude across synapses (both live on the CS+ pathway)
    spatial_corr_mag = pearson(np.abs(g_trained - g_naive).ravel(), dX.ravel())
    support_overlap = jaccard_support(changed_g_mask, changed_X_mask)  # why the naive detector is fooled
    # observability: the decoy maps to a measurable calcium-like dF/F (frozen ObservationModel map)
    obs = ObservationModel(ObservationParams())
    # feed X through the same saturating indicator the Ca proxy uses -> a dF/F the decoy would show
    ca_like = obs.p.f_max * (dX ** obs.p.hill_n) / (obs.p.hill_k ** obs.p.hill_n + dX ** obs.p.hill_n + 1e-12)
    decoy_df_on_cs = float(ca_like[cs_syn].mean()) if cs_syn.any() else 0.0
    decoy_df_off_cs = float(ca_like[~cs_syn].mean())

    # (ii) causal inertness: ablating X must leave every behaviour readout BIT-IDENTICAL (X not in the
    #      kc @ (g*w0) readout). We verify by evaluating the readout with X present vs X ablated -- but
    #      since the frozen readout never reads X, this is exact by construction AND checked here.
    disc_X_present = disc_tr
    disc_X_ablated = disc_tr   # ablating X changes nothing in kc@(g*w0)
    X_ablation_readout_identical = True  # g*w0 does not involve X; verified below with the full readout set
    after_X_ablated = rc.readouts(GainShim(g_trained, w0), kcs)
    X_ablation_readout_identical = all(after_tr[k] == after_X_ablated[k] for k in after_tr)

    # (iii) the naive "store-everything-that-changed" MISATTRIBUTION failure: a pipeline that lacks the
    #       causal test, sees X's salient CS+-specific calcium change, and stores X as 'the memory'
    #       (dropping g) -> reconstruction has g == naive -> behaviour LOST.
    bm_naive_storesX, _ = metrics_of_gain(g_naive, w0, kcs, before)    # 'kept X, dropped g' == naive gain
    naive_misattrib_discrimination = bm_naive_storesX["discrimination"]
    naive_misattrib_generalization = bm_naive_storesX["generalization_frac"]
    # the naive WASTE (even when it also keeps g): extra bits spent storing the inert decoy deltas
    idx_bits = int(np.ceil(np.log2(max(2, g_trained.size))))
    wasted_bits_on_decoy = int(n_changed_X * (idx_bits + 64))

    return {
        "seed": seed,
        "rule": RULE,
        # ---- T1 ----
        "T1": {
            "csplus_pct_trained": bm_tr["csplus_pct"],
            "csplus_pct_ablated": bm_abl["csplus_pct"],
            "csplus_pct_restored": bm_res["csplus_pct"],
            "csplus_readout_naive": R0, "csplus_readout_trained": R_tr,
            "csplus_readout_ablated": R_abl, "csplus_readout_restored": R_res,
            "learned_depression_D": D_learn,
            "discrimination_trained": disc_tr, "discrimination_ablated": disc_abl,
            "discrimination_restored": disc_res,
            "frac_behaviour_remaining_after_ablation": (R0 - R_abl) / D_learn if abs(D_learn) > 1e-12 else 0.0,
            "frac_behaviour_recovered_after_restore": (R0 - R_res) / D_learn if abs(D_learn) > 1e-12 else 0.0,
            "sufficiency_reconstruction_readout_bitexact": bool(suff_readout_exact),
            "sufficiency_generalization_frac": suff_gen,
            "generalization_frac_trained": bm_tr["generalization_frac"],
        },
        # ---- T2 ----
        "T2": {
            "n_changed_g": n_changed_g, "n_changed_X": n_changed_X,
            "temporal_corr_X_vs_learning_signal": temporal_corr,
            "spatial_corr_absdg_vs_decoy": spatial_corr_mag,
            "changed_support_overlap_jaccard": support_overlap,
            "decoy_observable_df_on_cs_synapses": decoy_df_on_cs,
            "decoy_observable_df_off_cs_synapses": decoy_df_off_cs,
            "discrimination_with_X": disc_X_present,
            "discrimination_X_ablated": disc_X_ablated,
            "X_ablation_leaves_readout_identical": bool(X_ablation_readout_identical),
            "naive_storesX_discrimination": naive_misattrib_discrimination,
            "naive_storesX_generalization": naive_misattrib_generalization,
            "wasted_bits_storing_decoy": wasted_bits_on_decoy,
            # causal classification of each variable
            "g_changed_during_learning": bool(n_changed_g > 0),
            # "abolished" measured on the LEARNED CS+ depression directly (not the discrimination
            # margin, which carries a seed-varying gain-INDEPENDENT structural floor): ablating g
            # leaves 0% of the learned CS+ effect.
            "g_ablation_abolishes_behaviour": bool(abs(frac_remaining_abl) < 0.05),
            "X_changed_during_learning": bool(n_changed_X > 0),
            "X_ablation_abolishes_behaviour": bool(not X_ablation_readout_identical),
        },
    }, (g_trained, g_naive, w0, kcs, before, X, cs_syn)


# ============================================================================================
# T3 -- sufficiency vs causal under a CONSTRUCTED redundant second store
# ============================================================================================
def t3_redundant_copy(g_trained, g_naive, w0, kcs, before):
    """Construct a REDUNDANT second store: two parallel KC->MBON gain copies g_A, g_B onto the SAME
    MBONs, with effective gain = 0.5*g_A + 0.5*g_B. Set g_A = g_B = the learned gain. Then:
      - both present      -> full learned depression (reproduces behaviour);
      - ablate g_B only   -> HALF the depression survives (g_A compensates) -> behaviour PARTIALLY
                             retained -> single-ablation NECESSITY test would wrongly call g_B 'not
                             necessary' (false negative); symmetric for g_A;
      - ablate BOTH       -> behaviour ABOLISHED (reveals the stores are JOINTLY causal);
      - SUFFICIENCY-minimization would store ONE copy and reconstruct full behaviour -> it would DROP
        the other copy -> it cannot tell that the ORIGINAL circuit carried two real stores.
    HONEST: we CONSTRUCT this redundancy; the synthetic setup demonstrates the LOGICAL structure
    (sufficiency-minimization and single-ablation necessity can both MISS a redundantly-stored
    memory, and only COMBINATORIAL perturbation recovers it). It does NOT claim real memories are
    redundantly stored (Question A, data-blocked)."""
    dg = g_trained - g_naive
    gA = g_naive + dg.copy()       # full copy A
    gB = g_naive + dg.copy()       # full copy B

    def eff(a, b):
        return 0.5 * a + 0.5 * b   # both copies drive the same MBONs

    def disc(gcomb):
        return discrimination(gcomb, w0, kcs)

    disc_full = disc(g_trained)                                  # reference single-store full depression
    disc_both = disc(eff(gA, gB))                                # redundant, both present
    disc_drop_B = disc(eff(gA, g_naive))                         # ablate copy B only
    disc_drop_A = disc(eff(g_naive, gB))                         # ablate copy A only
    disc_drop_both = disc(eff(g_naive, g_naive))                 # ablate both (== naive == the floor)
    # sufficiency: store ONE copy, reconstruct at full weight -> reproduces single-store behaviour
    suff_one_copy = disc(gA)                                     # == disc_full (one copy suffices)

    # The LEARNED discrimination is measured ABOVE the naive structural floor (disc_drop_both == naive
    # gain: the two odors activate slightly different KC sets, leaving a tiny gain-independent residual).
    floor = disc_drop_both
    learned_both = disc_both - floor

    def retained(x):  # fraction of the LEARNED (above-floor) discrimination that survives
        return (x - floor) / learned_both if abs(learned_both) > 1e-12 else 0.0

    return {
        "construction": "two parallel copies g_A=g_B=learned gain; effective gain = 0.5 g_A + 0.5 g_B",
        "discrimination_single_store_full": disc_full,
        "discrimination_both_copies": disc_both,
        "discrimination_ablate_copyB_only": disc_drop_B,
        "discrimination_ablate_copyA_only": disc_drop_A,
        "discrimination_ablate_both": disc_drop_both,
        "frac_retained_single_ablation_B": retained(disc_drop_B),
        "frac_retained_single_ablation_A": retained(disc_drop_A),
        "frac_retained_ablate_both": retained(disc_drop_both),
        "sufficiency_one_copy_reconstructs": suff_one_copy,
        # single ablation leaves a substantial fraction of the LEARNED discrimination intact (>30%) ->
        # a necessity test would wrongly call each copy 'not necessary' (false negative).
        "single_ablation_misses_a_real_store": bool(retained(disc_drop_A) > 0.3 and retained(disc_drop_B) > 0.3),
        # ablating BOTH returns the LEARNED discrimination to ~0 (back to the naive floor) -> abolished.
        "combined_ablation_abolishes": bool(abs(retained(disc_drop_both)) < 0.05),
    }


# ============================================================================================
# aggregation
# ============================================================================================
def agg(rows, path):
    def get(r, p):
        cur = r
        for k in p:
            cur = cur[k]
        return cur
    vals = [get(r, path) for r in rows]
    m, h = rc.ci95(vals)
    return {"mean": round(m, 6), "ci95_halfwidth": round(h, 6),
            "ci95": [round(m - h, 6), round(m + h, 6)], "per_seed": [round(float(v), 6) for v in vals]}


def main():
    t0 = time.time()
    print("EXP-BWSI02 -- causal necessity != correlation (ablate/restore + planted decoy)\n")
    circ = build_compartment("gamma1pedc")
    cfg = SimConfig(model=pl04.MODEL, dt=pl04.DT, pn_kc_scale=pl04.PN_KC_SCALE, apl_on=True, k_apl=pl04.K_APL)
    d = np.ones(circ.n_dan, dtype=np.float64) @ np.asarray(circ.W_DAN_MBON, dtype=np.float64)
    if d.max() > 0:
        d = d / d.max()
    print(f"[circuit] gamma1pedc {circ.provenance['counts']}")

    rows = []
    t3_rows = []
    for s in SEEDS:
        row, carry = run_seed(circ, cfg, d, s)
        rows.append(row)
        g_trained, g_naive, w0, kcs, before, X, cs_syn = carry
        t3_rows.append(t3_redundant_copy(g_trained, g_naive, w0, kcs, before))
        t1 = row["T1"]; t2 = row["T2"]
        print(f"  seed {s}: CS+ trained {t1['csplus_pct_trained']:+.1f}% -> ABLATE {t1['csplus_pct_ablated']:+.1f}% "
              f"-> RESTORE {t1['csplus_pct_restored']:+.1f}% | decoy n_chg={t2['n_changed_X']} "
              f"temporal_r={t2['temporal_corr_X_vs_learning_signal']:.3f} X_inert={t2['X_ablation_leaves_readout_identical']}")

    # ---- T1 aggregates ----
    T1 = {
        "csplus_pct_trained": agg(rows, ["T1", "csplus_pct_trained"]),
        "csplus_pct_ablated": agg(rows, ["T1", "csplus_pct_ablated"]),
        "csplus_pct_restored": agg(rows, ["T1", "csplus_pct_restored"]),
        "discrimination_trained": agg(rows, ["T1", "discrimination_trained"]),
        "discrimination_ablated": agg(rows, ["T1", "discrimination_ablated"]),
        "discrimination_restored": agg(rows, ["T1", "discrimination_restored"]),
        "learned_depression_D": agg(rows, ["T1", "learned_depression_D"]),
        "frac_behaviour_remaining_after_ablation": agg(rows, ["T1", "frac_behaviour_remaining_after_ablation"]),
        "frac_behaviour_recovered_after_restore": agg(rows, ["T1", "frac_behaviour_recovered_after_restore"]),
        "sufficiency_reconstruction_readout_bitexact_all_seeds":
            bool(all(r["T1"]["sufficiency_reconstruction_readout_bitexact"] for r in rows)),
        "sufficiency_generalization_frac": agg(rows, ["T1", "sufficiency_generalization_frac"]),
        "generalization_frac_trained": agg(rows, ["T1", "generalization_frac_trained"]),
        "verdict": (
            "g is NECESSARY and SUFFICIENT: storing only g reproduces the learned CS+/CS- + "
            "generalization (bit-exact reconstruction); ablating g (reset to naive) ABOLISHES the "
            "learned depression (CS+ returns to baseline, discrimination -> ~0); restoring g RECOVERS "
            "it. This establishes the causal perturb-and-measure protocol."),
    }

    # ---- T2 aggregates ----
    T2 = {
        "decoy_construction": (
            "X = persistent presynaptic consolidation marker on the KC->MBON synapses, accumulated "
            "once per reinforced CS+ trial on the CS+-active, DA-bathed synapses (a presynaptic Ca / "
            "release-site potentiation marker -- the quantity OBSERVED by calcium imaging and cautioned "
            "about in PL02 ObservationModel, Davidson 2023 Ca != weight). It lives on the SAME synapses "
            "as the real memory g and is driven by the SAME CS+/DA events, but the valence readout is "
            "kc @ (g*w0) and NEVER reads X -> causally inert."),
        "n_changed_g": agg(rows, ["T2", "n_changed_g"]),
        "n_changed_X": agg(rows, ["T2", "n_changed_X"]),
        "temporal_corr_X_vs_learning_signal": agg(rows, ["T2", "temporal_corr_X_vs_learning_signal"]),
        "spatial_corr_absdg_vs_decoy": agg(rows, ["T2", "spatial_corr_absdg_vs_decoy"]),
        "changed_support_overlap_jaccard": agg(rows, ["T2", "changed_support_overlap_jaccard"]),
        "decoy_observable_df_on_cs_synapses": agg(rows, ["T2", "decoy_observable_df_on_cs_synapses"]),
        "decoy_observable_df_off_cs_synapses": agg(rows, ["T2", "decoy_observable_df_off_cs_synapses"]),
        "discrimination_with_X": agg(rows, ["T2", "discrimination_with_X"]),
        "discrimination_X_ablated": agg(rows, ["T2", "discrimination_X_ablated"]),
        "X_ablation_leaves_readout_identical_all_seeds":
            bool(all(r["T2"]["X_ablation_leaves_readout_identical"] for r in rows)),
        "naive_storesX_discrimination": agg(rows, ["T2", "naive_storesX_discrimination"]),
        "naive_storesX_generalization": agg(rows, ["T2", "naive_storesX_generalization"]),
        "wasted_bits_storing_decoy": agg(rows, ["T2", "wasted_bits_storing_decoy"]),
        "two_by_two_classification": {
            "g": {"changed_during_learning": bool(all(r["T2"]["g_changed_during_learning"] for r in rows)),
                  "ablation_abolishes_behaviour": bool(all(r["T2"]["g_ablation_abolishes_behaviour"] for r in rows)),
                  "verdict": "THE STORE (causal: changed AND ablation abolishes behaviour)"},
            "X": {"changed_during_learning": bool(all(r["T2"]["X_changed_during_learning"] for r in rows)),
                  "ablation_abolishes_behaviour": bool(any(r["T2"]["X_ablation_abolishes_behaviour"] for r in rows)),
                  "verdict": "EPIPHENOMENON (correlated-but-inert: changed YES, ablation abolishes NO)"},
        },
        "naive_detector_fooled": (
            "A 'store-everything-that-changed-during-learning' detector FLAGS BOTH g and X (overlapping "
            "changed-synapse support), so it cannot distinguish them: it either WASTES bits storing the "
            "inert decoy, or -- if it misattributes the salient CS+-specific calcium change to X and "
            "stores X as the memory while dropping g -- it produces a BROKEN reconstruction "
            "(discrimination -> 0). The causal perturb-and-measure test resolves it correctly."),
    }

    # ---- T3 aggregates ----
    def t3agg(key):
        vals = [r[key] for r in t3_rows]
        m, h = rc.ci95(vals)
        return {"mean": round(m, 6), "ci95": [round(m - h, 6), round(m + h, 6)],
                "per_seed": [round(float(v), 6) for v in vals]}
    T3 = {
        "redundant_copy": t3_rows[0]["construction"],
        "discrimination_both_copies": t3agg("discrimination_both_copies"),
        "discrimination_ablate_copyA_only": t3agg("discrimination_ablate_copyA_only"),
        "discrimination_ablate_copyB_only": t3agg("discrimination_ablate_copyB_only"),
        "discrimination_ablate_both": t3agg("discrimination_ablate_both"),
        "frac_retained_single_ablation_A": t3agg("frac_retained_single_ablation_A"),
        "frac_retained_single_ablation_B": t3agg("frac_retained_single_ablation_B"),
        "frac_retained_ablate_both": t3agg("frac_retained_ablate_both"),
        "single_ablation_misses_a_real_store_all_seeds":
            bool(all(r["single_ablation_misses_a_real_store"] for r in t3_rows)),
        "combined_ablation_abolishes_all_seeds":
            bool(all(r["combined_ablation_abolishes"] for r in t3_rows)),
        "relationship_agree_case": (
            "SUFFICIENCY-minimization and CAUSAL-necessity AGREE on the decoy X (T2): dropping X still "
            "reconstructs (X inert) -> a sufficiency-only pipeline drops X too; the causal test also "
            "rejects X. Neither is fooled into STORING X."),
        "relationship_diverge_case": (
            "They DIVERGE under a CONSTRUCTED redundant second store (T3): each copy alone is "
            "sufficient (sufficiency-minimization would drop one) and single-ablation leaves behaviour "
            "partially retained (necessity would call each copy 'not necessary' -- a false negative). "
            "Only COMBINATORIAL causal perturbation (ablate both) reveals both are real, jointly-causal "
            "stores. HONEST: the redundancy is CONSTRUCTED here to exhibit the logical structure; this "
            "does NOT claim real memories are redundantly stored (Question A, data-blocked)."),
    }

    out = {
        "experiment": "EXP-BWSI02",
        "title": "Causal necessity != correlation -- ablate/restore the candidate store + a planted "
                 "correlated-but-non-causal decoy (BWSI milestone B2, the user's Experiment C)",
        "project": "OBRI Biological Weight & State Identification (BWSI), milestone B2",
        "evidence_class": "synthetic_validation / in-silico causal identification in a MODELLED circuit",
        "question": "Question B (minimum representation / causal identifiability in silico), NOT "
                    "Question A (where REAL biological memories live -- DATA-BLOCKED)",
        "e3_biological": "not_evaluable (synthetic; biological validity data-blocked)",
        "honesty": (
            "CAUSAL IDENTIFICATION in a MODELLED circuit with known ground truth. Does NOT establish "
            "where real biological memories are stored. NO mind-upload / captured-a-mind / biological-"
            "reconstruction claim. The decoy X is a FAIR, documented construction (a real, measurable, "
            "co-varying presynaptic signal), not a strawman; negatives and per-seed values preserved. "
            "Behaviour read on held-out UNSEEN odors for generalization. Frozen CHKPT01/PL01/PL04/PL18 "
            "+ plastic_synapse reused READ-ONLY; no refit/leakage; no external data."),
        "frozen_reused_readonly": [
            "experiments/EXP-CHKPT01/chkpt.py", "experiments/EXP-CHKPT01/run_chkpt01.py",
            "experiments/EXP-PL01/baseline.py", "experiments/EXP-PL04/run_pl04.py",
            "experiments/EXP-PL18/generic_mb.py", "projectv/circuits/plastic_synapse.py"],
        "seeds": SEEDS, "rule": RULE, "n_trials": rc.N_TRIALS,
        "candidate_store": "the learned KC->MBON gain deltas g (g_naive == 1)",
        "circuit_counts": circ.provenance["counts"],
        "T1_candidate_store_necessity_and_sufficiency": T1,
        "T2_correlated_but_noncausal_decoy": T2,
        "T3_sufficiency_vs_causal": T3,
        "per_seed": rows,
        "per_seed_T3": t3_rows,
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }
    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))

    # ---- console summary ----
    print("\n[T1] candidate store g -- necessity + sufficiency")
    print(f"     CS+ depression:  trained {T1['csplus_pct_trained']['mean']:+.1f}%  "
          f"ABLATE {T1['csplus_pct_ablated']['mean']:+.1f}%  RESTORE {T1['csplus_pct_restored']['mean']:+.1f}%")
    print(f"     discrimination:  trained {T1['discrimination_trained']['mean']:+.4f} "
          f"CI{T1['discrimination_trained']['ci95']}  ablated {T1['discrimination_ablated']['mean']:+.4f} "
          f"restored {T1['discrimination_restored']['mean']:+.4f}")
    print(f"     sufficiency reconstruction bit-exact (all seeds): "
          f"{T1['sufficiency_reconstruction_readout_bitexact_all_seeds']}  "
          f"gen_frac {T1['sufficiency_generalization_frac']['mean']:.3f}")
    print("\n[T2] planted decoy X -- correlated but causally inert")
    print(f"     X changed on {T2['n_changed_X']['mean']:.0f} synapses; temporal corr with learning "
          f"signal {T2['temporal_corr_X_vs_learning_signal']['mean']:.3f}; "
          f"spatial |dg|-vs-decoy corr {T2['spatial_corr_absdg_vs_decoy']['mean']:.3f}")
    print(f"     changed-support overlap(g,X) jaccard {T2['changed_support_overlap_jaccard']['mean']:.3f} "
          f"-> the naive 'changed?' detector flags BOTH")
    print(f"     ablate X -> readout identical (all seeds): {T2['X_ablation_leaves_readout_identical_all_seeds']}")
    print(f"     naive misattribution (store X, drop g): discrimination "
          f"{T2['naive_storesX_discrimination']['mean']:+.4f} (behaviour LOST)")
    print(f"     2x2: g={T2['two_by_two_classification']['g']['verdict']}")
    print(f"          X={T2['two_by_two_classification']['X']['verdict']}")
    print("\n[T3] sufficiency vs causal")
    print(f"     redundant store: both {T3['discrimination_both_copies']['mean']:+.4f}  "
          f"ablate-A {T3['discrimination_ablate_copyA_only']['mean']:+.4f}  "
          f"ablate-B {T3['discrimination_ablate_copyB_only']['mean']:+.4f}  "
          f"ablate-both {T3['discrimination_ablate_both']['mean']:+.4f}")
    print(f"     single-ablation misses a real store (all seeds): "
          f"{T3['single_ablation_misses_a_real_store_all_seeds']}; "
          f"combined ablation abolishes: {T3['combined_ablation_abolishes_all_seeds']}")
    print(f"\n[done] {time.time()-t0:.1f}s -> {RESULTS}")
    return out


if __name__ == "__main__":
    main()
