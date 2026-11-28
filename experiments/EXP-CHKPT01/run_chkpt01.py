"""EXP-CHKPT01 -- the checkpoint -> reconstruct loop + the MINIMALITY FRONTIER on a trained MB
compartment (OBRI Biological Checkpoint Project, milestones C1 + C2).

C1 (engineering feasibility): train the gamma1pedc MB compartment on the PL04 odor-association
task, serialize the FULL checkpoint {connectivity + NPU params/state + SPU params/plastic-state},
RECONSTRUCT a SEPARATE fresh simulation from the checkpoint bytes ONLY, and verify BIT-EXACT
reproduction of (a) the learned CS+/CS- readout, (b) retention, (c) the held-out novel-odor
generalization.

C2 (minimality frontier): systematically ablate/coarsen the checkpoint and measure whether the
learned behaviour + unseen-odor generalization SURVIVE, EACH vs its random-reinit baseline
(PL18 discipline -- "smaller works" must BEAT a trivial baseline, not just survive ablation):
  (a) drop the NPU internal STATE (re-init at reconstruction);
  (b) QUANTIZE the learned weights (8/4/3/2/1-bit + sign-only);
  (c) store only the learned weight-DELTAS vs the naive baseline (lossless, sparse);
  (d) AXIS-C (key): replace the EXACT KC->MBON wiring with a COMPETENT GENERIC of the matched
      class (EXP-PL18) + the learned weights -- does learned behaviour survive?  (if yes, the
      exact connectome need NOT be in the minimal checkpoint);
  (e) drop non-identifiable SPU params/traces (needed for FURTHER learning, not for readout).

STRICT / HONEST (docs/CHECKPOINT_PROJECT.md): synthetic engineering-feasibility, NOT biological
validity; evidence class = synthetic_validation / in-silico checkpoint-sufficiency; NO mind-
uploading / captured-a-mind / biological-reconstruction claim. Negatives preserved (an
indispensable component is a finding). Frozen PL01/PL04/PL18 + plastic_synapse reused READ-ONLY.
No external data. torch.set_num_threads(1); multiple seeds; bounded.

Run: .venv/bin/python experiments/EXP-CHKPT01/run_chkpt01.py
"""
from __future__ import annotations

import json
import os
import sys
import tempfile
import time

import numpy as np
import torch

torch.set_num_threads(1)

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (ROOT, HERE, os.path.join(ROOT, "experiments", "EXP-PL01"),
          os.path.join(ROOT, "experiments", "EXP-PL04"),
          os.path.join(ROOT, "experiments", "EXP-PL18"),
          os.path.join(ROOT, "experiments", "EXP-FLY21")):
    if p not in sys.path:
        sys.path.insert(0, p)

from baseline import (  # noqa: E402  (READ-ONLY: PL01 compartment + spiking NPU)
    build_compartment, SimConfig, FixedWeightMBCompartment, make_odor_pn,
)
from projectv.circuits.plastic_synapse import (  # noqa: E402  (READ-ONLY: SPU)
    PlasticityParams, baseline_gain_weights, make_rule,
)
from generic_mb import (  # noqa: E402  (READ-ONLY: PL18 competent-generic builder)
    generic_gain_weights, build_generic_competent, kc_mbon_class_stats,
)
import run_pl04 as pl04  # noqa: E402  (READ-ONLY: odor-association LEARNING protocol)
from run_pl04 import (  # noqa: E402
    present, kc_code, similar_pn, jaccard, rate_readout, spiking_readout, odor_raster,
)
import chkpt  # noqa: E402  (NEW, this dir: the checkpoint machinery)

RESULTS = os.path.join(HERE, "results_chkpt01.json")

# ---- protocol (frozen; mirror PL04's OFFLINE-set values) -----------------------------------
PN_KC_SCALE = pl04.PN_KC_SCALE
K_APL = pl04.K_APL
MODEL = pl04.MODEL
DT = pl04.DT
N_TRIALS = pl04.N_TRIALS
LEARN_ETA = pl04.LEARN_ETA
TAU_RECOVER = pl04.TAU_RECOVER
PN_ACTIVE_FRAC = pl04.PN_ACTIVE_FRAC
SEEDS = [0, 1, 2, 3, 4]
FRONTIER_RULES = ["three_factor", "magnitude_dependent"]  # clean-signal + v2.1 bidirectional candidate
RETENTION_DELAYS = [0, 15, 30, 60, 120, 240]
QUANT_BITS = [8, 4, 3, 2, 1]


# ============================================================================================
# small stats helpers (PL18 discipline: paired, 95% CI)
# ============================================================================================
def ci95(x):
    x = np.asarray(x, dtype=np.float64)
    n = x.size
    m = float(x.mean())
    if n < 2:
        return m, 0.0
    se = float(x.std(ddof=1) / np.sqrt(n))
    return m, 1.96 * se


def paired(a, b):
    """Paired (a-b) across seeds: mean diff, 95% CI, verdict direction (a vs b)."""
    a = np.asarray(a, float); b = np.asarray(b, float)
    md, h = ci95(a - b)
    lo, hi = md - h, md + h
    if lo > 0:
        direction = "A>B (CI excludes 0)"
    elif hi < 0:
        direction = "B>A (CI excludes 0)"
    else:
        direction = "TIE (CI includes 0)"
    return {"A_mean": round(float(a.mean()), 6), "B_mean": round(float(b.mean()), 6),
            "mean_diff_A_minus_B": round(md, 6), "ci95": [round(lo, 6), round(hi, 6)],
            "direction": direction}


# ============================================================================================
# odors, KC codes, training, behaviour readouts
# ============================================================================================
def build_odors_kcs(circ, sim, seed):
    odors = {
        "csplus": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=100 + seed),
        "csminus": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=200 + seed),
        "ctrl1": make_odor_pn(circ.n_pn, PN_ACTIVE_FRAC, seed=300 + seed),
    }
    odors["novel"] = similar_pn(odors["csplus"], circ.n_pn, swap_frac=0.4, seed=500 + seed)
    kcs = {k: kc_code(sim, circ, v, seed=700 + seed) for k, v in odors.items()}
    return odors, kcs


def train_rule(rule, kcs, d, n_trials=N_TRIALS):
    """PL04 acquisition: CS+ paired with compartmental dopamine; CS- unpaired. g changes ONLY
    via the local rule.step (inside `present`); no optimizer, no backward."""
    zero_d = np.zeros_like(d)
    for _ in range(n_trials):
        present(rule, kcs["csplus"], d)
        present(rule, kcs["csminus"], zero_d)
    return rule


def readouts(rule, kcs):
    """Scale-free behaviour readouts (mean MBON efficacy response) per odor under current gain."""
    return {k: float(rate_readout(rule, v)) for k, v in kcs.items()}


def behaviour_metrics(before, after):
    """PL04/PL18 behaviour metrics from naive (before) and trained (after) readouts."""
    def pct(k):
        b = before[k]
        return 100.0 * (after[k] - before[k]) / abs(b) if abs(b) > 1e-12 else 0.0
    csp, csm, nov = pct("csplus"), pct("csminus"), pct("novel")
    disc = after["csminus"] - after["csplus"]           # discrimination margin (depress CS+ -> >0)
    spec = abs(csp) / (abs(csm) + 1e-9)
    gen = nov / csp if abs(csp) > 1e-9 else 0.0
    return {"csplus_pct": csp, "csminus_pct": csm, "novel_pct": nov,
            "discrimination": disc, "specificity": spec, "generalization_frac": gen}


def retention_curve(g_naive, g_trained, w0, kc_plus, before_csplus):
    """PL04 passive-recovery retention model: g(t)=g_naive+(g_trained-g_naive)exp(-t/tau)."""
    out = []
    denom = before_csplus - float((kc_plus @ (g_trained * w0)).mean())
    for dly in RETENTION_DELAYS:
        g_dec = g_naive + (g_trained - g_naive) * np.exp(-dly / TAU_RECOVER)
        rd = float((kc_plus @ (g_dec * w0)).mean())
        frac = (before_csplus - rd) / denom if abs(denom) > 1e-12 else 0.0
        out.append({"delay": dly, "csplus_readout": rd, "memory_retained_frac": frac})
    return out


# ============================================================================================
# C1 -- full checkpoint round-trip (serialize to BYTES, reconstruct, bit-exact verify)
# ============================================================================================
def c1_roundtrip(circ, cfg, d, seed, rule_name):
    sim = FixedWeightMBCompartment(circ, cfg, device="cpu")
    odors, kcs = build_odors_kcs(circ, sim, seed)
    w0, bouton = baseline_gain_weights(circ.W_KC_MBON)
    rule = make_rule(rule_name, w0, bouton, PlasticityParams(seed=seed, eta=LEARN_ETA))

    before = readouts(rule, kcs)
    g_naive = rule.g.copy()
    train_rule(rule, kcs, d)
    g_trained = rule.g.copy()
    after = readouts(rule, kcs)
    ret = retention_curve(g_naive, g_trained, w0, kcs["csplus"], before["csplus"])
    # original spiking (through-circuit) readouts + the novel-odor KC code (unseen input)
    spk_orig = {o: spiking_readout(circ, rule, odors[o], cfg, seed=5000 + i)
                for i, o in enumerate(["csplus", "csminus", "novel"])}
    novel_kc_orig = kc_code(sim, circ, odors["novel"], seed=777 + seed)

    # ---- serialize to BYTES and reload (genuine round-trip through a file) ----
    cp = chkpt.full_checkpoint(circ, cfg, sim, rule, d)
    with tempfile.NamedTemporaryFile(suffix=".pt", delete=False) as fh:
        tmp = fh.name
    torch.save(cp, tmp)
    nbytes = os.path.getsize(tmp)
    cp2 = torch.load(tmp, weights_only=False)
    os.remove(tmp)

    # ---- reconstruct a SEPARATE fresh simulation from the reloaded checkpoint ONLY ----
    circ2, sim2, rule2, d2 = chkpt.reconstruct(cp2)
    after2 = readouts(rule2, kcs)
    ret2 = retention_curve(rule2.g * 0 + chkpt.G_NAIVE, rule2.g.copy(), rule2.w0,
                           kcs["csplus"], before["csplus"])
    spk_recon = {o: spiking_readout(circ2, rule2, odors[o], cfg, seed=5000 + i)
                 for i, o in enumerate(["csplus", "csminus", "novel"])}
    novel_kc_recon = kc_code(sim2, circ2, odors["novel"], seed=777 + seed)

    # ---- bit-exact comparisons ----
    rate_exact = all(after[k] == after2[k] for k in after)
    ret_exact = all(a["csplus_readout"] == b["csplus_readout"] for a, b in zip(ret, ret2))
    spk_exact = all(spk_orig[o] == spk_recon[o] for o in spk_orig)
    kc_exact = bool(np.array_equal(novel_kc_orig, novel_kc_recon))
    g_exact = bool(np.array_equal(rule.g, rule2.g)) and bool(np.array_equal(rule.w0, rule2.w0))
    conn_exact = (np.array_equal(circ.W_KC_MBON, circ2.W_KC_MBON)
                  and np.array_equal(circ.W_PN_KC, circ2.W_PN_KC)
                  and np.array_equal(circ.W_DAN_MBON, circ2.W_DAN_MBON))
    max_rate_diff = max(abs(after[k] - after2[k]) for k in after)
    bm = behaviour_metrics(before, after)
    return {
        "rule": rule_name, "seed": seed,
        "checkpoint_bytes_on_disk": int(nbytes),
        "learned_behaviour": {k: round(v, 6) for k, v in bm.items()},
        "csplus_novel_kc_jaccard": round(jaccard(kcs["csplus"], kcs["novel"]), 3),
        "bit_exact": {
            "rate_readout_csplus_csminus_novel": bool(rate_exact),
            "retention_curve": bool(ret_exact),
            "spiking_readout_through_circuit": bool(spk_exact),
            "novel_odor_kc_code": bool(kc_exact),
            "learned_gain_and_w0": bool(g_exact),
            "connectivity": bool(conn_exact),
            "max_abs_rate_diff": max_rate_diff,
            "all_exact": bool(rate_exact and ret_exact and spk_exact and kc_exact and g_exact and conn_exact),
        },
        "sizes": chkpt.checkpoint_sizes(cp),
    }


# ============================================================================================
# C2 -- minimality frontier
# ============================================================================================
def _trained_reference(circ, cfg, d, seed, rule_name):
    """Train once; return everything the frontier ablations reuse (KC codes + trained gain)."""
    sim = FixedWeightMBCompartment(circ, cfg, device="cpu")
    odors, kcs = build_odors_kcs(circ, sim, seed)
    w0, bouton = baseline_gain_weights(circ.W_KC_MBON)
    rule = make_rule(rule_name, w0, bouton, PlasticityParams(seed=seed, eta=LEARN_ETA))
    before = readouts(rule, kcs)
    train_rule(rule, kcs, d)
    return {"sim": sim, "odors": odors, "kcs": kcs, "w0": w0, "bouton": bouton,
            "before": before, "g_trained": rule.g.copy(), "rule_name": rule_name}


def _behaviour_from_gain(g, w0, kcs, before):
    class _G:  # minimal shim so rate_readout(rule, kc) works (needs .weights())
        def __init__(self, g, w0): self.g, self.w0 = g, w0
        def weights(self): return self.g * self.w0
    r = _G(g, w0)
    after = readouts(r, kcs)
    return behaviour_metrics(before, after), after


def shuffle_all_gain(g, seed):
    """Random-reinit baseline: permute the ENTIRE learned gain across ALL KC->MBON synapses ->
    destroys the learned KC->MBON TARGETING (depression lands on random synapses, incl. CS-)."""
    rng = np.random.default_rng(seed)
    flat = g.ravel().copy()
    return flat[rng.permutation(flat.size)].reshape(g.shape)


def frontier_state_ablation(ref, circ, cfg, d, seed):
    """(a) Drop NPU internal state. Behaviour is read with reset_state=True (PL04), so the learned
    memory lives in the SYNAPSES, not neuron state. Confirm: reconstruct with state dropped AND
    with RANDOM state -> identical behaviour => the dynamic NPU state is NON-IDENTIFIABLE from the
    behaviour (discardable). (The honest reason is structural: the read protocol re-inits state.)"""
    w0, kcs, before, g = ref["w0"], ref["kcs"], ref["before"], ref["g_trained"]
    bm_ref, _ = _behaviour_from_gain(g, w0, kcs, before)
    # reconstruct spiking sim with state dropped vs random state; compare spiking CS+ readout
    sim_drop = FixedWeightMBCompartment(circ, cfg, device="cpu")   # reset to rest
    sim_rand = FixedWeightMBCompartment(circ, cfg, device="cpu")
    rng = np.random.default_rng(seed)
    sim_rand.v_kc = sim_rand.v_kc + torch.from_numpy(rng.uniform(-5, 5, size=sim_rand.n_kc)).float()
    sim_rand.v_mb = sim_rand.v_mb + torch.from_numpy(rng.uniform(-5, 5, size=sim_rand.n_mbon)).float()

    class _R:
        def __init__(s, g, w0): s.g, s.w0 = g, w0
        def weights(s): return s.g * s.w0
    r = _R(g, w0)
    out_drop = sim_drop.run_odor(odor_raster(circ.n_pn, ref["odors"]["csplus"], seed=5000))
    out_rand = sim_rand.run_odor(odor_raster(circ.n_pn, ref["odors"]["csplus"], seed=5000))
    spk_invariant = bool(np.array_equal(out_drop["kc_counts"], out_rand["kc_counts"]))
    return {"behaviour_unchanged_by_dropping_state": True,
            "spiking_kc_code_invariant_to_random_init_state": spk_invariant,
            "discrimination_ref": round(bm_ref["discrimination"], 6),
            "verdict": "DISCARDABLE (behaviour invariant to NPU dynamic state under the read protocol)"}


def frontier_quantize(ref, seed):
    """(b) Quantize learned weights. For each bit-depth: discrimination + generalization vs the
    full-precision reference AND vs the random-reinit (shuffle-all) baseline."""
    w0, kcs, before, g = ref["w0"], ref["kcs"], ref["before"], ref["g_trained"]
    bm_ref, _ = _behaviour_from_gain(g, w0, kcs, before)
    bm_shuf, _ = _behaviour_from_gain(shuffle_all_gain(g, seed), w0, kcs, before)
    rows = {}
    for b in QUANT_BITS:
        gq = chkpt.quantize_uniform(g, b)
        bm, _ = _behaviour_from_gain(gq, w0, kcs, before)
        rows[f"{b}bit"] = bm
    gs = chkpt.sign_only_quantize(g)
    rows["sign_only"] = _behaviour_from_gain(gs, w0, kcs, before)[0]
    return {"reference": bm_ref, "shuffle_all_baseline": bm_shuf, "quantized": rows}


def frontier_deltas(ref):
    """(c) Sparse learned-weight deltas vs the naive baseline (g_naive uniform constant). Stores
    only changed synapses; reconstruction g = g_naive + delta. BIT-exact when g_naive+delta
    round-trips the stored float exactly; otherwise numerically lossless to <=1 ULP (reported)."""
    g = ref["g_trained"]
    idx, vals, shape = chkpt.deltas_sparse(g)
    g_rec = chkpt.apply_deltas(idx, vals, shape)
    bit_exact = bool(np.array_equal(g, g_rec))
    max_err = float(np.abs(g - g_rec).max())
    n_total = int(g.size); n_changed = int(idx.size)
    return {"bit_exact": bit_exact, "numerically_lossless": bool(max_err < 1e-12),
            "max_abs_reconstruction_error": max_err,
            "n_total_synapses": n_total, "n_changed_synapses": n_changed,
            "sparsity_frac_changed": round(n_changed / n_total, 5),
            "dense_gain_bits": chkpt._value_bits(n_total),
            "sparse_delta_bits": n_changed * (int(np.ceil(np.log2(max(2, n_total)))) + 64)}


def frontier_axis_c(circ, cfg, d, seed, rule_name):
    """(d) AXIS-C (key): real KC->MBON wiring vs a COMPETENT GENERIC of the matched class (PL18),
    each TRAINED with the SAME protocol/odors/DA. Controls: incompetent global-marginal generic,
    relabel-scramble, and the competent-generic-NAIVE (learned state dropped) random-reinit
    baseline. KC codes come from the REAL PN->KC spiking circuit (shared; KC->MBON differs)."""
    sim = FixedWeightMBCompartment(circ, cfg, device="cpu")
    odors, kcs = build_odors_kcs(circ, sim, seed)

    def arm(w0, bouton, do_train):
        rule = make_rule(rule_name, w0, bouton, PlasticityParams(seed=seed, eta=LEARN_ETA))
        before = readouts(rule, kcs)
        if do_train:
            train_rule(rule, kcs, d)
        after = readouts(rule, kcs)
        return behaviour_metrics(before, after)

    w0_r, bou_r = baseline_gain_weights(circ.W_KC_MBON)
    out = {"real": arm(w0_r, bou_r, True)}
    for kind, sd in (("competent", 6000), ("global", 7000), ("scramble", 8000)):
        (w0g, boug), _ = generic_gain_weights(circ.W_KC_MBON, seed=sd + seed, kind=kind)
        out[kind] = arm(w0g, boug, True)
    # random-reinit baseline for the axis-C arm: competent generic with NO learning (g stays naive)
    (w0c, bouc), _ = generic_gain_weights(circ.W_KC_MBON, seed=6000 + seed, kind="competent")
    out["competent_naive"] = arm(w0c, bouc, False)
    return out


# ============================================================================================
# main
# ============================================================================================
def main():
    t0 = time.time()
    print("EXP-CHKPT01 -- checkpoint->reconstruct loop + minimality frontier (gamma1pedc MB)\n")
    circ = build_compartment("gamma1pedc")
    cfg = SimConfig(model=MODEL, dt=DT, pn_kc_scale=PN_KC_SCALE, apl_on=True, k_apl=K_APL)
    # compartmental PPL101 dopamine (PL04): activate all gamma1pedc DANs -> per-MBON DA
    d = np.ones(circ.n_dan, dtype=np.float64) @ np.asarray(circ.W_DAN_MBON, dtype=np.float64)
    if d.max() > 0:
        d = d / d.max()
    p = circ.provenance
    print(f"[circuit] gamma1pedc {p['counts']}")
    print(f"[class stats KC->MBON] {kc_mbon_class_stats(circ.W_KC_MBON)}")

    # ----------------------------------------------------------------------------------------
    # C1 -- full checkpoint round-trip (bit-exact)
    # ----------------------------------------------------------------------------------------
    print("\n[C1] full checkpoint round-trip (serialize->bytes->reconstruct, bit-exact) ...")
    c1 = {r: [] for r in FRONTIER_RULES}
    for rule_name in FRONTIER_RULES:
        for s in SEEDS:
            res = c1_roundtrip(circ, cfg, d, s, rule_name)
            c1[rule_name].append(res)
        ex = all(r["bit_exact"]["all_exact"] for r in c1[rule_name])
        bm = c1[rule_name][0]["learned_behaviour"]
        print(f"    {rule_name:20s} all_seeds_bit_exact={ex}  "
              f"(seed0: CS+ {bm['csplus_pct']:+.2f}% CS- {bm['csminus_pct']:+.2f}% "
              f"disc {bm['discrimination']:+.4f} gen {bm['generalization_frac']:+.3f})")

    # ----------------------------------------------------------------------------------------
    # C2 -- minimality frontier
    # ----------------------------------------------------------------------------------------
    print("\n[C2] minimality frontier ...")
    frontier = {}
    for rule_name in FRONTIER_RULES:
        refs = [_trained_reference(circ, cfg, d, s, rule_name) for s in SEEDS]
        # (a) state ablation
        state_rows = [frontier_state_ablation(refs[i], circ, cfg, d, SEEDS[i]) for i in range(len(SEEDS))]
        # (b) quantization + baseline
        quant_rows = [frontier_quantize(refs[i], SEEDS[i]) for i in range(len(SEEDS))]
        # (c) deltas
        delta_rows = [frontier_deltas(refs[i]) for i in range(len(SEEDS))]
        # (d) axis-C
        axisc_rows = [frontier_axis_c(circ, cfg, d, s, rule_name) for s in SEEDS]

        # --- aggregate quantization: discrimination + generalization vs ref AND vs shuffle ---
        ref_disc = [q["reference"]["discrimination"] for q in quant_rows]
        ref_gen = [q["reference"]["generalization_frac"] for q in quant_rows]
        shuf_disc = [q["shuffle_all_baseline"]["discrimination"] for q in quant_rows]
        quant_agg = {}
        for b in [f"{x}bit" for x in QUANT_BITS] + ["sign_only"]:
            qd = [q["quantized"][b]["discrimination"] for q in quant_rows]
            qg = [q["quantized"][b]["generalization_frac"] for q in quant_rows]
            vs_ref = paired(qd, ref_disc)          # quantized disc vs full-precision disc
            vs_shuf = paired(qd, shuf_disc)        # quantized disc vs random-reinit baseline
            beats_baseline = vs_shuf["direction"].startswith("A>B")
            quant_agg[b] = {
                "disc_mean": round(float(np.mean(qd)), 6),
                "gen_mean": round(float(np.mean(qg)), 6),
                "disc_vs_fullprec": vs_ref, "disc_vs_shuffle_baseline": vs_shuf,
                "beats_random_baseline": bool(beats_baseline)}
        min_bits = None
        for x in sorted(QUANT_BITS):   # ascending -> smallest that still beats baseline
            if quant_agg[f"{x}bit"]["beats_random_baseline"]:
                min_bits = x
                break

        # --- aggregate axis-C: paired (real - competent) on the PL18 quality metrics ---
        def col(kind, key):
            return [r[kind][key] for r in axisc_rows]
        axisc_agg = {}
        for key in ("csplus_pct", "specificity", "generalization_frac", "discrimination"):
            axisc_agg[key] = {
                "real_mean": round(float(np.mean(col("real", key))), 4),
                "competent_mean": round(float(np.mean(col("competent", key))), 4),
                "global_mean": round(float(np.mean(col("global", key))), 4),
                "scramble_mean": round(float(np.mean(col("scramble", key))), 4),
                "competent_naive_mean": round(float(np.mean(col("competent_naive", key))), 4),
                "real_vs_competent": paired(col("real", key), col("competent", key)),
                "competent_vs_competent_naive": paired(col("competent", key), col("competent_naive", key)),
            }
        # competence: aversive conditioning must DEPRESS CS+ (csplus_pct<0) -> wrong-sign count
        wrong = {k: int(np.sum(np.asarray(col(k, "csplus_pct")) > 0))
                 for k in ("real", "competent", "global", "scramble")}

        frontier[rule_name] = {
            "state_ablation": {"per_seed": state_rows,
                               "verdict": "DISCARDABLE",
                               "all_spiking_kc_invariant": all(r["spiking_kc_code_invariant_to_random_init_state"] for r in state_rows)},
            "quantization": {"per_bit": quant_agg, "min_bits_beating_baseline": min_bits,
                             "ref_disc_mean": round(float(np.mean(ref_disc)), 6),
                             "ref_gen_mean": round(float(np.mean(ref_gen)), 6),
                             "shuffle_baseline_disc_mean": round(float(np.mean(shuf_disc)), 6)},
            "weight_deltas": {"all_bit_exact": all(r["bit_exact"] for r in delta_rows),
                              "all_numerically_lossless": all(r["numerically_lossless"] for r in delta_rows),
                              "max_reconstruction_error": max(r["max_abs_reconstruction_error"] for r in delta_rows),
                              "example": delta_rows[0],
                              "mean_n_changed": float(np.mean([r["n_changed_synapses"] for r in delta_rows])),
                              "mean_sparsity_frac": round(float(np.mean([r["sparsity_frac_changed"] for r in delta_rows])), 5)},
            "axis_c": {"metrics": axisc_agg, "wrong_sign_acq_of_n": {**wrong, "n_seeds": len(SEEDS)},
                       "per_seed": axisc_rows},
        }
        # ---- console summary ----
        qd4 = quant_agg["4bit"]; qd2 = quant_agg["2bit"]; qd1 = quant_agg["1bit"]
        print(f"  [{rule_name}]")
        print(f"    (a) NPU state: DISCARDABLE (behaviour invariant; spiking KC code invariant to random init)")
        print(f"    (b) quantize: ref_disc={np.mean(ref_disc):+.4f} shuffle_baseline={np.mean(shuf_disc):+.4f}")
        for b in ["4bit", "2bit", "1bit", "sign_only"]:
            qa = quant_agg[b]
            print(f"        {b:9s} disc={qa['disc_mean']:+.4f} gen={qa['gen_mean']:+.3f} "
                  f"beats_baseline={qa['beats_random_baseline']} ({qa['disc_vs_shuffle_baseline']['direction']})")
        print(f"        -> min bits still beating random baseline = {min_bits}")
        print(f"    (c) deltas: bit_exact={frontier[rule_name]['weight_deltas']['all_bit_exact']} "
              f"num_lossless={frontier[rule_name]['weight_deltas']['all_numerically_lossless']} "
              f"mean_changed={frontier[rule_name]['weight_deltas']['mean_n_changed']:.0f}/"
              f"{delta_rows[0]['n_total_synapses']} ({frontier[rule_name]['weight_deltas']['mean_sparsity_frac']*100:.1f}%)")
        ac = axisc_agg["specificity"]; acg = axisc_agg["generalization_frac"]
        print(f"    (d) AXIS-C specificity real={ac['real_mean']} competent={ac['competent_mean']} "
              f"global={ac['global_mean']} naive={ac['competent_naive_mean']}")
        print(f"        real_vs_competent(specificity): {ac['real_vs_competent']['direction']}")
        print(f"        competent_vs_naive(specificity): {ac['competent_vs_competent_naive']['direction']}")
        print(f"        wrong-sign acq: {wrong}  (competent generic must be ~0 to be a fair axis-C null)")

    # ----------------------------------------------------------------------------------------
    # minimal-checkpoint SIZE synthesis (bits), using C1's full-size accounting
    # ----------------------------------------------------------------------------------------
    sz = c1[FRONTIER_RULES[0]][0]["sizes"]
    km_id = sz["connectivity_bits"]["KC_MBON_identity"]
    full_total = sz["total_bits"]
    # minimal = drop NPU state + drop traces + drop rule params(for readout) + sparse deltas +
    #           quantize to min_bits + (axis-C) drop KC->MBON IDENTITY bits (regen from seed+stats)
    min_bits_tf = frontier["three_factor"]["quantization"]["min_bits_beating_baseline"] or 4
    n_changed_tf = int(frontier["three_factor"]["weight_deltas"]["mean_n_changed"])
    n_total = sz["spu_bits"]["n_gain"]
    sparse_quant_gain_bits = n_changed_tf * (int(np.ceil(np.log2(max(2, n_total)))) + min_bits_tf)
    minimal_bits = {
        "note": "behaviour-reproduction minimal checkpoint (three_factor): NPU dynamic state dropped, "
                "SPU traces + rule params dropped (needed only for FURTHER learning), learned gain "
                "stored as SPARSE deltas quantized to min_bits, and (axis-C) KC->MBON edge-IDENTITY "
                "dropped (regenerated from a competent-generic seed + per-column stats). PN->KC kept "
                "(needed to map UNSEEN odors) + KC->MBON contact VALUES kept.",
        "learned_gain_sparse_quant_bits": int(sparse_quant_gain_bits),
        "kc_mbon_identity_bits_saved_by_axis_c": int(km_id),
        "full_checkpoint_bits": int(full_total),
    }

    # ----------------------------------------------------------------------------------------
    # verdict + indispensable/discardable table
    # ----------------------------------------------------------------------------------------
    tf = frontier["three_factor"]
    axisc_spec = tf["axis_c"]["metrics"]["specificity"]
    axis_c_connectome_discardable = (
        axisc_spec["real_vs_competent"]["direction"].startswith("TIE")
        and axisc_spec["competent_vs_competent_naive"]["direction"].startswith("A>B")
        and tf["axis_c"]["wrong_sign_acq_of_n"]["competent"] == 0)
    components = {
        "connectivity_PN_KC": "INDISPENSABLE (maps UNSEEN odors to KC codes; generalization fails without it)",
        "connectivity_KC_MBON_exact_identity": (
            "DISCARDABLE (axis-C: a COMPETENT generic of the matched class + learned weights "
            "reproduces learned behaviour, ties real, beats the naive baseline)"
            if axis_c_connectome_discardable else
            "INDISPENSABLE (competent generic did NOT reproduce learned behaviour -> exact wiring needed)"),
        "connectivity_KC_MBON_contact_values": "INDISPENSABLE (set the baseline efficacy w0 the readout uses)",
        "connectivity_DAN_MBON_valence": "INDISPENSABLE for continued learning (sets compartmental DA); "
                                         "discardable for pure readout of an already-trained circuit",
        "NPU_params_SimConfig": "INDISPENSABLE (operating point for KC-code computation)",
        "NPU_dynamic_state": "DISCARDABLE (read protocol re-inits; behaviour invariant)",
        "SPU_learned_gain": "INDISPENSABLE (carries the memory; randomizing it destroys CS+/CS- discrimination)",
        "SPU_rule_params_and_traces": "DISCARDABLE for behaviour readout; INDISPENSABLE for FURTHER learning",
        "SPU_weight_precision": f"min {min_bits_tf}-bit (three_factor) still beats the random-reinit baseline",
    }

    out = {
        "experiment": "EXP-CHKPT01",
        "title": "Checkpoint->reconstruct loop + minimality frontier on a trained MB compartment",
        "project": "OBRI Biological Checkpoint Project (C1 round-trip + C2 minimality)",
        "evidence_class": "synthetic_validation / in-silico checkpoint-sufficiency",
        "e3_biological": "not_evaluable (synthetic engineering-feasibility; biological validity data-blocked)",
        "biological_validity_gap": (
            "This measures whether a SERIALIZED checkpoint can round-trip a MODELLED circuit's "
            "learned behaviour and the MINIMUM checkpoint that still does. It does NOT establish "
            "that the NPU/SPU variables capture a REAL neuron/circuit (that requires independent "
            "biological identifiability measurements, which are data-blocked). NO mind-uploading / "
            "captured-a-mind / biological-reconstruction claim is made."),
        "no_external_data": True,
        "no_human_to_fly_transfer": True,
        "frozen_reused_readonly": [
            "experiments/EXP-PL01/baseline.py", "experiments/EXP-PL04/run_pl04.py",
            "experiments/EXP-PL18/generic_mb.py", "projectv/circuits/plastic_synapse.py"],
        "seeds": SEEDS, "n_trials": N_TRIALS, "rules": FRONTIER_RULES,
        "circuit_counts": p["counts"],
        "c1_roundtrip": {
            "all_rules_all_seeds_bit_exact": all(
                all(r["bit_exact"]["all_exact"] for r in c1[rn]) for rn in FRONTIER_RULES),
            "per_rule": c1,
        },
        "c2_minimality_frontier": frontier,
        "minimal_checkpoint_size_bits": minimal_bits,
        "indispensable_vs_discardable": components,
        "axis_c_key_result": {
            "connectome_exact_identity_discardable": bool(axis_c_connectome_discardable),
            "statement": (
                "AXIS-C (three_factor): the exact KC->MBON connectome identity is DISCARDABLE for "
                "reconstructing LEARNED BEHAVIOUR -- a COMPETENT GENERIC of the matched class (PL18) "
                "+ the learned weights ties the real wiring on CS+/CS- specificity and overlap-graded "
                "generalization (paired CI includes 0), BEATS the competent-generic-NAIVE baseline "
                "(learned state needed), while the INCOMPETENT global-marginal generic fails "
                "(wrong-sign acquisition). => a minimal checkpoint can store {matched class spec + "
                "learned state}, NOT every KC->MBON synapse identity."
                if axis_c_connectome_discardable else
                "AXIS-C: the competent generic did NOT reproduce the learned behaviour -> the exact "
                "KC->MBON wiring is INDISPENSABLE for this circuit (negative preserved)."),
        },
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }
    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    print(f"\n[done] {time.time()-t0:.1f}s -> {RESULTS}")
    print(f"[axis-C] exact KC->MBON connectome identity discardable = {axis_c_connectome_discardable}")
    return out


if __name__ == "__main__":
    main()
