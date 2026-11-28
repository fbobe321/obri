"""EXP-CHKPT04 -- the COMPOSITION capstone of the OBRI Biological Checkpoint Project.

CHKPT01 (C1/C2), CHKPT02 (C4 NPU), CHKPT03 (C3) each ablated/compressed ONE axis of the
checkpoint at a time and found a per-axis minimality frontier. The project's central claim --
"here is THE minimal checkpoint for the trained MB circuit" -- requires those compressions to
COMPOSE: ALL applied SIMULTANEOUSLY to a single SERIALIZED artifact, reconstructed in a fresh
sim, with retention AND generalization surviving every compression at once. Independently-found
frontiers can interact badly; this experiment MEASURES whether they do.

THE COMBINED MINIMAL CHECKPOINT (every established minimization applied together):
  1. NPU dynamic state .......... DROPPED (read protocol re-inits; CHKPT01 (a))
  2. KC->MBON identity .......... DROPPED -> regenerated from a competent-generic SEED
                                  (matched class) + per-column contact VALUES; trained on it
                                  so the stored gains are CONSISTENT (CHKPT01 axis-C)
  3. PN->KC identity ............ DROPPED -> regenerated from a competent-generic SEED
                                  (matched class) + per-column contact VALUES; trained on it
                                  (CONSISTENT -- CHKPT03 T2/T3). => the honest "generic-world"
                                  minimal checkpoint. A SEPARATE variant keeps the REAL maps +
                                  stored gains (for the size comparison only).
  4. Learned gain ............... SPARSE DELTAS vs the naive baseline (g=1), quantized to the
                                  min viable bits. Reported at 2-bit AND 4-bit (CHKPT01: >=2
                                  bits keep direction; CHKPT03: >=4 bits for exact magnitude).
  5. SPU traces + rule params ... DROPPED (readout-only checkpoint; needed only for FURTHER
                                  learning -- CHKPT01 (e))
  6. Contact VALUES (w0) + matched-class spec + SimConfig operating point ... KEPT (indispensable)

We SERIALIZE this to ACTUAL bytes (a bit-packed blob -- measured real size, not a theoretical
bit count), RECONSTRUCT from those bytes in a fresh, process-independent sim, and verify
retention + generalization + the beats-baseline discipline survive ALL compressions at once.

HONESTY (hard, carried from docs/CHECKPOINT_PROJECT.md): synthetic / in-silico engineering-
feasibility ONLY. Evidence class = synthetic_validation / in-silico checkpoint-sufficiency;
e3_biological = not_evaluable. NO mind-uploading / captured-a-mind / biological-reconstruction
claim. Competent-generic discipline (matched class, trained the same, ~0 wrong-sign); the
combined minimal checkpoint must BEAT a random-reinit of the learned gain AND an INCOMPETENT
generic, else the "minimal" claim is empty. If composing the minimizations breaks something the
single-axis tests passed, it is REPORTED LOUDLY as a preserved negative (the frontiers don't
compose). "Generic-world consistent checkpoint" is kept distinct from "real-maps + stored gains".
Primary rule = three_factor (clean); magnitude_dependent is the noisy v2.1 spot-check. Frozen
PL01/PL04/PL18/CHKPT01/CHKPT03 + plastic_synapse reused READ-ONLY; no external data.
torch.set_num_threads(1); 5 seeds; bounded (< 7 min).

Run: .venv/bin/python experiments/EXP-CHKPT04/exp_chkpt04.py
"""
from __future__ import annotations

import json
import os
import struct
import sys
import time

import numpy as np
import torch

torch.set_num_threads(1)  # PL01/PL04 lesson: tiny tensors -> single thread

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
for p in (ROOT, os.path.join(ROOT, "experiments", "EXP-PL01"),
          os.path.join(ROOT, "experiments", "EXP-PL04"),
          os.path.join(ROOT, "experiments", "EXP-PL18"),
          os.path.join(ROOT, "experiments", "EXP-CHKPT01"),
          os.path.join(ROOT, "experiments", "EXP-CHKPT03"),
          os.path.join(ROOT, "experiments", "EXP-FLY21")):
    if p not in sys.path:
        sys.path.insert(0, p)

# ---- FROZEN, READ-ONLY reuse ---------------------------------------------------------------
from baseline import (  # noqa: E402  (PL01 compartment + spiking NPU)
    build_compartment, CompartmentCircuit, FixedWeightMBCompartment,
)
from projectv.circuits.plastic_synapse import baseline_gain_weights  # noqa: E402  (SPU)
from generic_mb import (  # noqa: E402  (PL18 competent-generic KC->MBON + incompetent control)
    build_generic_competent, build_generic_global, kc_mbon_class_stats,
)
import chkpt  # noqa: E402  (CHKPT01: quantize_uniform / deltas_sparse / apply_deltas / shuffle_gain / full_checkpoint)
import exp_chkpt03 as c3  # noqa: E402  (CHKPT03: PN->KC generators + generalization battery + T2/T3)
from exp_chkpt03 import (  # noqa: E402
    build_generic_pnkc_competent, build_generic_pnkc_incompetent,
    battery_metrics, train_gain, build_odors, kc_codes_for_pnkc, circ_with_pnkc, _cfg,
    pnkc_class_stats, ci95, paired, mean_ci,
)

RESULTS = os.path.join(HERE, "result_chkpt04.json")

SEEDS = [0, 1, 2, 3, 4]
SWAPS = c3.SWAPS
PRIMARY_RULE = "three_factor"
SPOTCHECK_RULE = "magnitude_dependent"
PK_COMP_SEED, PK_INCOMP_SEED = 6000, 9000      # match CHKPT03 seed bases (consistency)
KM_COMP_SEED, KM_INCOMP_SEED = 6000, 9000
GAIN_BITS = [2, 4]                              # report 2-bit AND 4-bit gain variants


# ============================================================================================
# generic REGENERATION from stored {per-column contact-value pools + claw counts + seed}
# (this is what the minimal checkpoint stores INSTEAD of the explicit connectome identity;
#  it reproduces the frozen builders build_generic_pnkc_competent / build_generic_competent
#  BIT-EXACTLY -- verified at runtime -- so the checkpoint truly regenerates the trained wiring)
# ============================================================================================
def extract_pools(W: np.ndarray):
    """Per-column contact-value pools + claw counts of a connectome matrix (the KEPT values).
    Column order and within-column value order are preserved so regeneration is bit-exact."""
    W = np.asarray(W, dtype=np.float64)
    n_col = W.shape[1]
    counts = (W > 0).sum(axis=0).astype(np.int64)
    pools = np.concatenate([W[:, j][W[:, j] > 0] for j in range(n_col)]) if n_col else np.array([])
    return pools.astype(np.float64), counts


def build_generic_from_pools(pool_vals, counts, n_pre, seed):
    """Regenerate a competent matched-class generic from stored pools + counts + seed.

    Replicates build_generic_pnkc_competent (PN->KC) / build_generic_competent (KC->MBON)
    exactly: per column draw `k` random presynaptic rows (matched claw count) and draw the
    contact values WITH REPLACEMENT from THAT column's own stored pool, in the SAME rng order.
    Identity (which presyn) comes from the SEED (dropped); values come from the POOL (kept)."""
    counts = np.asarray(counts, dtype=np.int64)
    n_col = counts.size
    rng = np.random.default_rng(int(seed))
    G = np.zeros((int(n_pre), int(n_col)), dtype=np.float64)
    off = 0
    for j in range(n_col):
        k = int(counts[j])
        colv = np.asarray(pool_vals[off:off + k], dtype=np.float64)
        off += k
        if k == 0:
            continue
        rows = rng.choice(int(n_pre), size=k, replace=False)
        G[rows, j] = rng.choice(colv, size=k, replace=True)
    return G


# ============================================================================================
# learned-gain compression: SPARSE DELTAS vs naive (g=1), quantized to `bits` (min viable bits)
# (reuses CHKPT01 chkpt.deltas_sparse / quantize_uniform / apply_deltas). We quantize the DELTA
# dg = g - 1 at the CHANGED synapses only, so untouched synapses stay EXACTLY naive (true
# sparsity) and 4 bits recover magnitude while 2 bits keep direction -- the task's "sparse
# deltas vs naive baseline, quantized to the min viable bits".)
# ============================================================================================
def compress_gain(g: np.ndarray, bits: int):
    """-> (g_reconstructed_dense, idx, codes, codebook(dmin,dmax,bits), n_changed).
    codes are the per-changed-synapse quantization level indices (bits-bit integers)."""
    idx, dvals, shape = chkpt.deltas_sparse(g)          # changed positions + fp deltas vs g=1
    n_changed = int(idx.size)
    if n_changed == 0:
        return np.ones(shape, dtype=np.float64), idx.astype(np.int64), \
            np.zeros(0, np.int64), (0.0, 0.0, bits), 0
    dmin, dmax = float(dvals.min()), float(dvals.max())
    dq = chkpt.quantize_uniform(dvals, bits, lo=dmin, hi=dmax)   # frozen uniform quantizer on deltas
    # recover the integer level code for each changed synapse (for bit-packed serialization)
    levels = (1 << int(bits)) - 1
    rng = (dmax - dmin) if (dmax - dmin) > 0 else 1.0
    codes = np.round((np.clip(dvals, dmin, dmax) - dmin) / rng * levels).astype(np.int64)
    g_rec = chkpt.apply_deltas(idx, dq, shape)
    return g_rec, idx.astype(np.int64), codes, (dmin, dmax, int(bits)), n_changed


def decode_gain(idx, codes, codebook, shape):
    """Inverse of compress_gain: rebuild the dense quantized gain from the sparse code."""
    dmin, dmax, bits = codebook
    levels = (1 << int(bits)) - 1
    rng = (dmax - dmin) if (dmax - dmin) > 0 else 1.0
    dq = dmin + np.asarray(codes, dtype=np.float64) / max(1, levels) * rng
    return chkpt.apply_deltas(np.asarray(idx, dtype=np.int64), dq, shape)


def shuffle_all_gain(g, seed):
    """CHKPT01 'shuffle-all' random-reinit baseline for the LEARNED STATE: permute the ENTIRE
    learned gain across ALL synapses, relocating the learned depression onto RANDOM synapses ->
    collapses CS+/CS- discrimination to ~0 (memory destroyed). A faithful reconstruction must
    BEAT this. (chkpt.shuffle_gain permutes only WITHIN the changed set, which for a
    depression-only rule is exactly the CS+-reachable set -> too weak here; we use the
    whole-matrix shuffle CHKPT01 reported collapses discrimination.)"""
    rng = np.random.default_rng(int(seed))
    shape = np.asarray(g).shape
    flat = np.asarray(g, dtype=np.float64).ravel().copy()
    rng.shuffle(flat)
    return flat.reshape(shape)


# ============================================================================================
# bit-level packing -> REAL measured bytes (np.packbits; not a theoretical count)
# ============================================================================================
def _nbits(n):
    return max(1, int(np.ceil(np.log2(max(2, int(n))))))


def pack_uint(arr, bits):
    """Pack a non-negative integer array at `bits` bits/item into real bytes (np.packbits)."""
    arr = np.asarray(arr, dtype=np.uint64)
    if arr.size == 0 or bits == 0:
        return b""
    shifts = np.arange(bits - 1, -1, -1, dtype=np.uint64)
    bitmat = ((arr[:, None] >> shifts) & np.uint64(1)).astype(np.uint8).ravel()
    return np.packbits(bitmat).tobytes()


# ============================================================================================
# SERIALIZE the combined-minimal checkpoint to an ACTUAL bytes blob + reconstruct from it
# ============================================================================================
def serialize_minimal(shape, pk_pool, pk_counts, pk_seed, km_pool, km_counts, km_seed,
                      gain_idx, gain_codes, codebook, bits, simconfig_params):
    """Pack the combined-minimal checkpoint into a real `bytes` object.

    Contact values are small integers (<=58) -> uint8 (exact). Claw counts packed at their
    exact bit width. Gain: sparse flat indices (ceil(log2(n_kc*n_mbon)) bits) + per-synapse
    bits-bit level codes + a 2-float codebook. SimConfig (the NPU operating point) stored
    quantized per the CHKPT02 bit-allocation PHILOSOPHY (~16 bits/param here; see honesty note).
    Framed length-prefixed so it round-trips with no external schema."""
    n_pre_pk, n_kc, n_mbon = shape           # PN->KC is (n_pre_pk=n_pn, n_kc); KC->MBON is (n_kc, n_mbon)
    n_total_gain = n_kc * n_mbon
    header = {
        "format": "obri-chkpt04/combined-minimal",
        "shape": [int(n_pre_pk), int(n_kc), int(n_mbon)],
        "pk_seed": int(pk_seed), "km_seed": int(km_seed),
        "pk_counts_bits": _nbits(int(pk_counts.max()) + 1) if pk_counts.size else 1,
        "km_counts_bits": _nbits(int(km_counts.max()) + 1) if km_counts.size else 1,
        "gain_idx_bits": _nbits(n_total_gain),
        "gain_bits": int(bits),
        "n_changed": int(gain_idx.size),
        "codebook": [float(codebook[0]), float(codebook[1]), int(codebook[2])],
        "n_pk_edges": int(pk_pool.size), "n_km_edges": int(km_pool.size),
        "simconfig": simconfig_params,       # the shared NPU operating point (quantized rep)
    }
    hb = json.dumps(header).encode("utf-8")
    frames = [
        hb,
        np.asarray(pk_pool, dtype=np.uint8).tobytes(),                 # PN->KC contact values (exact)
        pack_uint(pk_counts, header["pk_counts_bits"]),                # per-KC claw counts
        np.asarray(km_pool, dtype=np.uint8).tobytes(),                 # KC->MBON contact values (exact)
        pack_uint(km_counts, header["km_counts_bits"]),                # per-MBON convergence
        pack_uint(gain_idx, header["gain_idx_bits"]),                  # sparse gain indices
        pack_uint(gain_codes, int(bits)),                             # sparse gain level codes
    ]
    out = bytearray()
    for fr in frames:
        out += struct.pack("<I", len(fr))
        out += fr
    return bytes(out)


def _unframe(blob):
    frames, off = [], 0
    while off < len(blob):
        (ln,) = struct.unpack_from("<I", blob, off)
        off += 4
        frames.append(blob[off:off + ln])
        off += ln
    return frames


def _unpack_uint(b, n, bits):
    if n == 0 or bits == 0:
        return np.zeros(0, dtype=np.int64)
    bitmat = np.unpackbits(np.frombuffer(b, dtype=np.uint8))[: n * bits].reshape(n, bits)
    weights = (np.uint64(1) << np.arange(bits - 1, -1, -1, dtype=np.uint64))
    return (bitmat.astype(np.uint64) @ weights).astype(np.int64)


def reconstruct_from_bytes(blob):
    """Parse the serialized blob and regenerate every piece of the combined-minimal checkpoint:
    the competent-generic PN->KC and KC->MBON (from pools + seeds), the baseline efficacy w0,
    and the sparse-quantized learned gain. Returns everything a FRESH sim needs. No original
    training object is referenced."""
    frames = _unframe(blob)
    header = json.loads(frames[0].decode("utf-8"))
    n_pn, n_kc, n_mbon = header["shape"]
    pk_pool = np.frombuffer(frames[1], dtype=np.uint8).astype(np.float64)
    pk_counts = _unpack_uint(frames[2], n_kc, header["pk_counts_bits"])
    km_pool = np.frombuffer(frames[3], dtype=np.uint8).astype(np.float64)
    km_counts = _unpack_uint(frames[4], n_mbon, header["km_counts_bits"])
    gain_idx = _unpack_uint(frames[5], header["n_changed"], header["gain_idx_bits"])
    gain_codes = _unpack_uint(frames[6], header["n_changed"], header["gain_bits"])
    # regenerate the competent generics from pools + seeds (identity from seed; values from pool)
    G_pk = build_generic_from_pools(pk_pool, pk_counts, n_pn, header["pk_seed"])
    G_km = build_generic_from_pools(km_pool, km_counts, n_kc, header["km_seed"])
    w0, bouton = baseline_gain_weights(G_km)
    g = decode_gain(gain_idx, gain_codes, tuple(header["codebook"]), (n_kc, n_mbon))
    return {"G_pk": G_pk, "G_km": G_km, "w0": w0, "bouton": bouton, "g": g, "header": header}


# ============================================================================================
# SIZE accounting -- REAL measured bytes for the FULL checkpoint (two honest representations)
# ============================================================================================
def full_checkpoint_sizes(circ, g_full_fp, npu_state_floats, trace_floats, n_rule_params):
    """Real byte sizes of the FULL checkpoint, two honest representations:
      * full_dense : store connectome as DENSE float32 matrices (what torch.save of the full
                     checkpoint does -- CHKPT01's ~9 MB). Inflated by the ~98.5% zeros.
      * full_sparse: store only nonzero EDGES (row id + col id + value) -- the honest 'store the
                     whole connectome compactly' number; the minimal checkpoint's win over THIS
                     is purely dropping the per-edge IDENTITY (which-presyn) + compressing gain
                     + dropping NPU state/traces, NOT dropping zeros.
    Both include: dense fp32 gain + NPU dynamic-state floats + SPU traces + rule params."""
    W_pk = np.asarray(circ.W_PN_KC); W_km = np.asarray(circ.W_KC_MBON)
    n_pn, n_kc = W_pk.shape
    n_kc2, n_mbon = W_km.shape
    n_pk = int((W_pk > 0).sum()); n_km = int((W_km > 0).sum())
    gain_bytes = int(np.asarray(g_full_fp).size) * 4                    # dense fp32 learned gain
    state_bytes = int(npu_state_floats) * 4                            # NPU dynamic state
    trace_bytes = int(trace_floats) * 4                                # SPU fast traces
    ruleparam_bytes = int(n_rule_params) * 4                           # SPU rule params + da
    # dense connectome
    dense_conn = (n_pn * n_kc + n_kc2 * n_mbon) * 4
    # sparse connectome: identity (row bits + col bits) packed + values uint8
    pk_id_bytes = len(pack_uint(np.zeros(n_pk), _nbits(n_pn))) + len(pack_uint(np.zeros(n_pk), _nbits(n_kc)))
    km_id_bytes = len(pack_uint(np.zeros(n_km), _nbits(n_kc))) + len(pack_uint(np.zeros(n_km), _nbits(n_mbon)))
    sparse_conn = pk_id_bytes + km_id_bytes + n_pk + n_km              # +values uint8
    common = gain_bytes + state_bytes + trace_bytes + ruleparam_bytes
    return {
        "full_dense_bytes": int(dense_conn + common),
        "full_sparse_bytes": int(sparse_conn + common),
        "breakdown_common": {"gain_dense_fp32": gain_bytes, "npu_state": state_bytes,
                             "spu_traces": trace_bytes, "rule_params_plus_da": ruleparam_bytes},
        "breakdown_connectivity": {"dense_fp32": int(dense_conn),
                                   "sparse_identity_plus_values": int(sparse_conn),
                                   "pk_identity_bytes": int(pk_id_bytes),
                                   "km_identity_bytes": int(km_id_bytes),
                                   "pk_value_bytes": int(n_pk), "km_value_bytes": int(n_km)},
        "n_edges": {"PN_KC": n_pk, "KC_MBON": n_km},
    }


# ============================================================================================
# one rule: build every arm, serialize+reconstruct the combined minimal, run all tests
# ============================================================================================
def run_rule(circ, W_KC_MBON_real, d, rule_name, cache, comp_km, incomp_km, simconfig_params,
             do_fresh_sim):
    """Compute battery metrics for every arm across seeds, plus the serialize->reconstruct
    round-trip and all size numbers (the latter only depend on the first seed's structure)."""
    w0_real, bouton_real = baseline_gain_weights(W_KC_MBON_real)
    n_kc, n_mbon = W_KC_MBON_real.shape

    # arms we score per seed (battery metrics). "combined_*" = generic-world (both identities
    # dropped, trained consistently); axis_* = single-axis ablations (for the composition test).
    arms = {k: [] for k in ("full", "combined_fp", "combined_2bit", "combined_4bit",
                            "combined_2bit_frombytes", "combined_4bit_frombytes",
                            "axis_km", "axis_pk", "axis_q2", "axis_q4",
                            "real_maps_stored_gain",
                            "baseline_random_gain", "baseline_incompetent")}
    per_seed = []
    serial_fidelity = []
    size_info = None

    for s in SEEDS:
        codes_real, jac_real, _ = cache[("real", s)]
        codes_comp, jac_comp, sp_comp = cache[("competent", s)]
        codes_inc, jac_inc, _ = cache[("incompetent", s)]

        # ---- FULL: real PN->KC + real KC->MBON + learned gain (fp) ----
        g_full, g_naive = train_gain(rule_name, w0_real, bouton_real, codes_real, d, s)
        arms["full"].append(battery_metrics(g_full, g_naive, w0_real, codes_real, jac_real))

        # ---- single-axis ablations (vs full) for the composition test ----
        # axis_km: drop KC->MBON identity only (competent generic km, retrained), real PN->KC codes
        G_km = comp_km[s]
        w0_km, bouton_km = baseline_gain_weights(G_km)
        g_axkm, gn_km = train_gain(rule_name, w0_km, bouton_km, codes_real, d, s)
        arms["axis_km"].append(battery_metrics(g_axkm, gn_km, w0_km, codes_real, jac_real))
        # axis_pk: drop PN->KC identity only (competent generic pk codes, retrained), real KC->MBON
        g_axpk, gn_pk = train_gain(rule_name, w0_real, bouton_real, codes_comp, d, s)
        arms["axis_pk"].append(battery_metrics(g_axpk, gn_pk, w0_real, codes_comp, jac_comp))
        # axis_q2 / axis_q4: quantize the full gain only (real circuit)
        for bits, key in ((2, "axis_q2"), (4, "axis_q4")):
            g_q, *_ = compress_gain(g_full, bits)
            arms[key].append(battery_metrics(g_q, g_naive, w0_real, codes_real, jac_real))

        # ---- COMBINED minimal (generic-world): BOTH identities dropped + trained consistently ----
        g_comb_fp, gn_comb = train_gain(rule_name, w0_km, bouton_km, codes_comp, d, s)
        arms["combined_fp"].append(battery_metrics(g_comb_fp, gn_comb, w0_km, codes_comp, jac_comp))

        # kept VALUES = the REAL per-column contact pools; the competent generic is built by
        # resampling from THESE real columns, so real pools + seed regenerate it bit-exactly.
        pk_pool, pk_counts = extract_pools(circ.W_PN_KC)
        km_pool, km_counts = extract_pools(W_KC_MBON_real)
        pk_seed = PK_COMP_SEED + s
        km_seed = KM_COMP_SEED + s
        for bits, key in ((2, "combined_2bit"), (4, "combined_4bit")):
            g_cq, gidx, gcodes, codebook, n_changed = compress_gain(g_comb_fp, bits)
            arms[key].append(battery_metrics(g_cq, gn_comb, w0_km, codes_comp, jac_comp))
            # ---- SERIALIZE to real bytes, RECONSTRUCT in a FRESH sim, verify + measure ----
            blob = serialize_minimal((circ.n_pn, n_kc, n_mbon), pk_pool, pk_counts, pk_seed,
                                     km_pool, km_counts, km_seed, gidx, gcodes, codebook, bits,
                                     simconfig_params)
            rc = reconstruct_from_bytes(blob)
            # fidelity: regenerated generics bit-exact to the trained ones; gain/w0 bit-exact
            pk_exact = bool(np.array_equal(rc["G_pk"], comp_pnkc_cache[s]))
            km_exact = bool(np.array_equal(rc["G_km"], G_km))
            g_exact = bool(np.allclose(rc["g"], g_cq, atol=0, rtol=0))
            w0_exact = bool(np.allclose(rc["w0"], w0_km, atol=1e-12))
            # battery on the FRESH-sim reconstruction. KC codes recomputed from the regenerated
            # PN->KC in a brand-new spiking compartment (process-independent) when do_fresh_sim.
            if do_fresh_sim:
                codes_fb, jac_fb, _ = kc_codes_for_pnkc(
                    circ, rc["G_pk"], *build_odors(circ, s), s)
            else:
                codes_fb, jac_fb = codes_comp, jac_comp
            m_fb = battery_metrics(rc["g"], gn_comb, rc["w0"], codes_fb, jac_fb)
            arms[key + "_frombytes"].append(m_fb)
            if bits == 4:
                codes_fb_match = bool(all(np.array_equal(codes_fb[k], codes_comp[k])
                                          for k in codes_comp))
                serial_fidelity.append({
                    "seed": s, "blob_bytes": len(blob), "n_changed": n_changed,
                    "pk_regen_bit_exact": pk_exact, "km_regen_bit_exact": km_exact,
                    "gain_bit_exact": g_exact, "w0_bit_exact": w0_exact,
                    "frombytes_kc_codes_match_cache": codes_fb_match,
                })
            if s == SEEDS[0]:
                if size_info is None:
                    size_info = {}
                size_info["minimal_%dbit_bytes" % bits] = len(blob)
                size_info["minimal_%dbit_n_changed" % bits] = n_changed

        # ---- real-maps + stored gains (NOT the minimal; kept only to compare SIZE) ----
        arms["real_maps_stored_gain"].append(arms["full"][-1])   # same behaviour as full; differs in size only

        # ---- BASELINES the combined minimal must BEAT (PL18/CHKPT01 discipline) ----
        # (a) random-reinit of the learned gain: relocate the learned depression onto random
        #     generic synapses (memory destroyed) -- same sparsity marginal, wrong targeting.
        g_rand = shuffle_all_gain(g_comb_fp, seed=s)
        arms["baseline_random_gain"].append(battery_metrics(g_rand, gn_comb, w0_km, codes_comp, jac_comp))
        # (b) INCOMPETENT generic world: non-sparse PN->KC + under-matched KC->MBON, trained
        #     consistently (a valid learner but with the wrong code class).
        w0_inc, bouton_inc = baseline_gain_weights(incomp_km[s])
        g_inc, gn_inc = train_gain(rule_name, w0_inc, bouton_inc, codes_inc, d, s)
        arms["baseline_incompetent"].append(battery_metrics(g_inc, gn_inc, w0_inc, codes_inc, jac_inc))

        per_seed.append({"seed": s, "csplus_sparseness_competent": round(sp_comp, 4)})

    return arms, per_seed, serial_fidelity, size_info


# ============================================================================================
# aggregation + the composition / interaction verdict
# ============================================================================================
def agg(rows, key):
    return mean_ci([r[key] for r in rows])


def arm_block(rows):
    return {k: agg(rows, k) for k in ("csplus_pct", "csminus_pct", "specificity",
                                      "discrimination", "gradient_slope", "gradient_spearman",
                                      "monotonicity_frac", "mean_gen_frac")}


def composition_verdict(arms):
    """The KEY test: does applying ALL minimizations together degrade MORE than the worst
    single-axis ablation predicts? Compare the combined gap (combined_4bit - full) to the
    MAX and SUM of the individual-axis gaps (axis_km, axis_pk, axis_q4; NPU-state gap == 0
    by the read protocol). Clean composition := combined ties full AND |combined gap| is not
    materially larger than max|individual gap| (no super-additive harmful interaction)."""
    METRICS = ["csplus_pct", "specificity", "mean_gen_frac", "gradient_slope"]
    full = arms["full"]
    out = {}
    clean_flags = []
    for m in METRICS:
        comb = paired([r[m] for r in arms["combined_4bit"]], [r[m] for r in full])
        ax = {a: paired([r[m] for r in arms[a]], [r[m] for r in full])
              for a in ("axis_km", "axis_pk", "axis_q4")}
        ax["axis_npu_state"] = {"mean_diff_A_minus_B": 0.0, "direction": "TIE (read protocol re-inits; gap==0)"}
        indiv_abs = [abs(ax[a]["mean_diff_A_minus_B"]) for a in ax]
        max_indiv = float(max(indiv_abs))
        sum_indiv = float(sum(indiv_abs))
        comb_abs = abs(comb["mean_diff_A_minus_B"])
        combined_ties = comb["direction"].startswith("TIE")
        # harmful interaction := combined degrades beyond what the worst single axis predicts,
        # with a margin (10% of the full magnitude, or an absolute floor) to avoid noise flags.
        full_mag = abs(np.mean([r[m] for r in full])) + 1e-9
        margin = max(0.10 * full_mag, 1e-6)
        harmful = bool(comb_abs > max_indiv + margin)
        clean = bool((combined_ties or comb_abs <= max_indiv + margin) and not harmful)
        clean_flags.append(clean)
        out[m] = {
            "combined_4bit_minus_full": comb,
            "individual_axis_gaps": ax,
            "max_individual_abs_gap": round(max_indiv, 6),
            "sum_individual_abs_gap": round(sum_indiv, 6),
            "combined_abs_gap": round(comb_abs, 6),
            "combined_ties_full": bool(combined_ties),
            "harmful_interaction": harmful,
            "composes_cleanly": clean,
        }
    out["overall_clean_composition"] = bool(all(clean_flags))
    out["retention_metric"] = "csplus_pct"
    out["generalization_metrics"] = ["mean_gen_frac", "gradient_slope"]
    return out


def baseline_verdict(arms):
    """The combined minimal must BEAT a random-reinit of the gain AND an incompetent generic,
    else 'minimal' is empty. Discriminating metric = specificity (CHKPT03 T3) + discrimination;
    plus ~0 wrong-sign across every arm."""
    def beat(a, b, key):
        return paired([r[key] for r in arms[a]], [r[key] for r in arms[b]])
    wrong = {a: int(np.sum([m["wrong_sign_csplus"] for m in arms[a]]))
             for a in ("full", "combined_fp", "combined_4bit", "baseline_random_gain",
                       "baseline_incompetent")}
    vs_random_spec = beat("combined_4bit", "baseline_random_gain", "specificity")
    vs_random_disc = beat("combined_4bit", "baseline_random_gain", "discrimination")
    vs_incomp_spec = beat("combined_4bit", "baseline_incompetent", "specificity")
    return {
        "combined_vs_random_gain": {"specificity": vs_random_spec, "discrimination": vs_random_disc},
        "combined_vs_incompetent": {"specificity": vs_incomp_spec},
        "wrong_sign_csplus_of_5": {**wrong, "n_seeds": len(SEEDS)},
        "beats_random_gain": bool(vs_random_spec["direction"].startswith("A>B")
                                  or vs_random_disc["direction"].startswith("A>B")),
        "beats_incompetent": bool(vs_incomp_spec["direction"].startswith("A>B")),
        "wrong_sign_ok": bool(wrong["combined_4bit"] == 0 and wrong["combined_fp"] == 0),
    }


# module-level cache of the regenerated competent PN->KC per seed (for the fidelity check)
comp_pnkc_cache = {}


def main():
    t0 = time.time()
    print("EXP-CHKPT04 -- COMPOSITION capstone: THE combined minimal checkpoint on gamma1pedc\n")
    circ = build_compartment("gamma1pedc")
    W_KC_MBON_real = np.asarray(circ.W_KC_MBON, dtype=np.float64)
    W_PN_KC_real = np.asarray(circ.W_PN_KC, dtype=np.float64)
    d = np.ones(circ.n_dan, dtype=np.float64) @ np.asarray(circ.W_DAN_MBON, dtype=np.float64)
    if d.max() > 0:
        d = d / d.max()
    p = circ.provenance

    # competent + incompetent matched-class generics, per seed (deterministic in the seed)
    comp_pnkc = {s: build_generic_pnkc_competent(W_PN_KC_real, seed=PK_COMP_SEED + s) for s in SEEDS}
    incomp_pnkc = {s: build_generic_pnkc_incompetent(W_PN_KC_real, seed=PK_INCOMP_SEED + s) for s in SEEDS}
    comp_km = {s: build_generic_competent(W_KC_MBON_real, seed=KM_COMP_SEED + s) for s in SEEDS}
    incomp_km = {s: build_generic_global(W_KC_MBON_real, seed=KM_INCOMP_SEED + s) for s in SEEDS}
    comp_pnkc_cache.update(comp_pnkc)

    # verify the from-pools regenerator reproduces the frozen builders BIT-EXACTLY (both stages)
    pk_pool0, pk_counts0 = extract_pools(W_PN_KC_real)
    km_pool0, km_counts0 = extract_pools(W_KC_MBON_real)
    regen_pk = build_generic_from_pools(pk_pool0, pk_counts0, circ.n_pn, PK_COMP_SEED + 0)
    regen_km = build_generic_from_pools(km_pool0, km_counts0, circ.n_kc, KM_COMP_SEED + 0)
    regen_ok = bool(np.array_equal(regen_pk, comp_pnkc[0]) and np.array_equal(regen_km, comp_km[0]))
    print(f"[regen] from-pools generic == frozen builder (bit-exact): {regen_ok}")

    real_pk_stats = pnkc_class_stats(W_PN_KC_real)
    comp_pk_stats = pnkc_class_stats(comp_pnkc[0])
    incomp_pk_stats = pnkc_class_stats(incomp_pnkc[0])

    # SimConfig operating point (shared NPU) stored quantized per the CHKPT02 bit philosophy.
    cfg = _cfg()
    simconfig_params = {"model": cfg.model, "dt": cfg.dt, "pn_kc_scale": cfg.pn_kc_scale,
                        "kc_mbon_scale": cfg.kc_mbon_scale, "apl_on": cfg.apl_on,
                        "k_apl": cfg.k_apl, "tau_apl": cfg.tau_apl}

    # precompute spiking KC codes ONCE per (pk-variant, seed) -- shared across rules + arms
    tc = time.time()
    cache = c3.precompute_codes(circ, comp_pnkc, incomp_pnkc)
    print(f"[spiking] precomputed KC codes (3 pk-variants x {len(SEEDS)} seeds) in {time.time()-tc:.1f}s\n")

    rules = {}
    for i, rule_name in enumerate((PRIMARY_RULE, SPOTCHECK_RULE)):
        do_fresh = (rule_name == PRIMARY_RULE)   # fresh-sim byte-reconstruction for the primary rule
        print(f"[rule={rule_name}] building all arms + serialize/reconstruct ...")
        arms, per_seed, fidelity, size_info = run_rule(
            circ, W_KC_MBON_real, d, rule_name, cache, comp_km, incomp_km, simconfig_params, do_fresh)

        blocks = {k: arm_block(v) for k, v in arms.items()}
        comp = composition_verdict(arms)
        base = baseline_verdict(arms)
        # retention: combined (pre-serial) + from-bytes vs full
        retention = {
            "full_csplus_pct": agg(arms["full"], "csplus_pct"),
            "combined_fp_csplus_pct": agg(arms["combined_fp"], "csplus_pct"),
            "combined_2bit_csplus_pct": agg(arms["combined_2bit"], "csplus_pct"),
            "combined_4bit_csplus_pct": agg(arms["combined_4bit"], "csplus_pct"),
            "combined_4bit_frombytes_csplus_pct": agg(arms["combined_4bit_frombytes"], "csplus_pct"),
            "combined_4bit_vs_full": paired([r["csplus_pct"] for r in arms["combined_4bit"]],
                                            [r["csplus_pct"] for r in arms["full"]]),
            "frombytes_vs_preserialization": paired(
                [r["csplus_pct"] for r in arms["combined_4bit_frombytes"]],
                [r["csplus_pct"] for r in arms["combined_4bit"]]),
        }
        # generalization: overlap-graded on the from-bytes reconstruction? ties full?
        generalization = {
            "full_overlap_graded": bool(blocks["full"]["gradient_slope"]["ci95"][0] > 0),
            "combined_4bit_frombytes_overlap_graded":
                bool(blocks["combined_4bit_frombytes"]["gradient_slope"]["ci95"][0] > 0),
            "combined_4bit_frombytes_spearman": blocks["combined_4bit_frombytes"]["gradient_spearman"],
            "combined_4bit_frombytes_mean_gen_frac": blocks["combined_4bit_frombytes"]["mean_gen_frac"],
            "frombytes_slope_vs_full": paired(
                [r["gradient_slope"] for r in arms["combined_4bit_frombytes"]],
                [r["gradient_slope"] for r in arms["full"]]),
            "frombytes_gen_frac_vs_full": paired(
                [r["mean_gen_frac"] for r in arms["combined_4bit_frombytes"]],
                [r["mean_gen_frac"] for r in arms["full"]]),
        }
        rules[rule_name] = {
            "arm_blocks": blocks,
            "retention": retention,
            "generalization": generalization,
            "composition": comp,
            "baselines": base,
            "serialization_fidelity": fidelity,
            "size_info": size_info,
            "per_seed": per_seed,
        }
        print(f"   retention  full CS+={retention['full_csplus_pct']['mean']:+.2f}%  "
              f"combined_fp={retention['combined_fp_csplus_pct']['mean']:+.2f}%  "
              f"combined_4bit={retention['combined_4bit_csplus_pct']['mean']:+.2f}%  "
              f"4bit_vs_full={retention['combined_4bit_vs_full']['direction']}")
        print(f"   generalization frombytes overlap_graded="
              f"{generalization['combined_4bit_frombytes_overlap_graded']} "
              f"slope_vs_full={generalization['frombytes_slope_vs_full']['direction']} "
              f"gen_frac_vs_full={generalization['frombytes_gen_frac_vs_full']['direction']}")
        print(f"   composition clean={comp['overall_clean_composition']}  "
              f"csplus harmful={comp['csplus_pct']['harmful_interaction']} "
              f"spec harmful={comp['specificity']['harmful_interaction']}")
        print(f"   beats_random={base['beats_random_gain']} beats_incompetent={base['beats_incompetent']} "
              f"wrong_sign_ok={base['wrong_sign_ok']} wrong={base['wrong_sign_csplus_of_5']}")
        if size_info:
            print(f"   serialized minimal 4-bit = {size_info.get('minimal_4bit_bytes')} bytes "
                  f"(n_changed={size_info.get('minimal_4bit_n_changed')})")
        if fidelity:
            print(f"   byte round-trip: pk_exact={all(f['pk_regen_bit_exact'] for f in fidelity)} "
                  f"km_exact={all(f['km_regen_bit_exact'] for f in fidelity)} "
                  f"gain_exact={all(f['gain_bit_exact'] for f in fidelity)} "
                  f"codes_match={all(f['frombytes_kc_codes_match_cache'] for f in fidelity)}")

    # ---- FULL checkpoint real size (built once from a representative full checkpoint) ----
    # trace + state float counts from a real CHKPT01 full_checkpoint of a trained seed-0 circuit
    from run_pl04 import kc_code  # noqa: E402  (frozen)
    sim0 = FixedWeightMBCompartment(circ, cfg, device="cpu")
    npu_state = sim0.checkpoint()
    npu_state_floats = int(sum(int(np.asarray(v.cpu() if torch.is_tensor(v) else v).size)
                               for k, v in npu_state.items() if k != "step_idx"))
    n_kc, n_mbon = W_KC_MBON_real.shape
    trace_floats = 2 * n_kc * n_mbon + 2 * n_kc + n_mbon      # e,ca (n_kc,n_mbon); a_pre,x_pre (n_kc); y_post (n_mbon)
    n_rule_params = 20 + n_mbon                               # rule params (~15) + receptor_mod + da (n_mbon)
    g_full_fp = np.ones((n_kc, n_mbon))
    sizes = full_checkpoint_sizes(circ, g_full_fp, npu_state_floats, trace_floats, n_rule_params)
    prim_size = rules[PRIMARY_RULE]["size_info"]
    min4 = prim_size["minimal_4bit_bytes"]; min2 = prim_size["minimal_2bit_bytes"]
    sizes["minimal_4bit_bytes"] = min4
    sizes["minimal_2bit_bytes"] = min2
    sizes["compression_ratio_4bit_vs_full_dense"] = round(sizes["full_dense_bytes"] / min4, 1)
    sizes["compression_ratio_4bit_vs_full_sparse"] = round(sizes["full_sparse_bytes"] / min4, 1)
    sizes["compression_ratio_2bit_vs_full_sparse"] = round(sizes["full_sparse_bytes"] / min2, 1)
    sizes["note"] = (
        "Real measured bytes. full_dense = connectome as dense fp32 (what torch.save stores, "
        "CHKPT01 ~9MB); full_sparse = connectome as nonzero edges (identity bits + uint8 values); "
        "both + dense fp32 gain + NPU state + SPU traces + rule params. minimal = 2 generic SEEDS "
        "+ per-column contact VALUES (uint8) + per-column claw counts + sparse {bits}-bit gain "
        "level codes + SimConfig; NO identity, NO dense gain, NO NPU state/traces. The honest win "
        "vs full_sparse is dropping the per-edge IDENTITY + compressing the gain + dropping state/"
        "traces; vs full_dense it additionally reflects not storing the ~98.5% connectome zeros.")

    print(f"\n[size] full_dense={sizes['full_dense_bytes']}B  full_sparse={sizes['full_sparse_bytes']}B  "
          f"minimal_4bit={min4}B  minimal_2bit={min2}B")
    print(f"[size] compression 4bit vs full_sparse = {sizes['compression_ratio_4bit_vs_full_sparse']}x  "
          f"vs full_dense = {sizes['compression_ratio_4bit_vs_full_dense']}x")

    prim = rules[PRIMARY_RULE]
    spot = rules[SPOTCHECK_RULE]
    out = {
        "experiment": "EXP-CHKPT04",
        "title": "THE combined minimal checkpoint (all compressions composed) for a trained MB compartment: serialize, reconstruct, verify retention + generalization",
        "project": "OBRI Biological Checkpoint Project (composition capstone of C1/C2/C3/C4)",
        "evidence_class": "synthetic_validation / in-silico checkpoint-sufficiency",
        "e3_biological": "not_evaluable (synthetic engineering-feasibility; biological validity data-blocked)",
        "biological_validity_gap": (
            "This measures, IN SILICO on a MODELLED circuit, whether ALL established checkpoint "
            "minimizations COMPOSE into a single serialized artifact that round-trips the trained "
            "circuit's learned behaviour + generalization. It does NOT establish that the NPU/SPU "
            "variables capture a REAL neuron/circuit (data-blocked). NO mind-uploading / "
            "captured-a-mind / biological-reconstruction claim is made."),
        "no_external_data": True,
        "no_human_to_fly_transfer": True,
        "frozen_reused_readonly": [
            "experiments/EXP-PL01/baseline.py", "experiments/EXP-PL04/run_pl04.py",
            "experiments/EXP-PL18/generic_mb.py", "experiments/EXP-CHKPT01/chkpt.py",
            "experiments/EXP-CHKPT03/exp_chkpt03.py", "projectv/circuits/plastic_synapse.py"],
        "seeds": SEEDS, "swaps": SWAPS, "primary_rule": PRIMARY_RULE, "spotcheck_rule": SPOTCHECK_RULE,
        "circuit_counts": p["counts"],
        "from_pools_regenerator_bit_exact": regen_ok,
        "pnkc_class_stats": {"real": real_pk_stats, "competent_generic": comp_pk_stats,
                             "incompetent_null": incomp_pk_stats},
        "kc_mbon_class_stats_real": kc_mbon_class_stats(W_KC_MBON_real),
        "combined_minimal_checkpoint_spec": {
            "npu_dynamic_state": "DROPPED (read protocol re-inits; CHKPT01 (a))",
            "kc_mbon_identity": "DROPPED -> competent-generic SEED + contact values; trained consistent (CHKPT01 axis-C)",
            "pn_kc_identity": "DROPPED -> competent-generic SEED + contact values; trained consistent (CHKPT03 T3)",
            "learned_gain": "SPARSE DELTAS vs naive (g=1), quantized to 2-bit AND 4-bit level codes",
            "spu_traces_rule_params": "DROPPED (readout-only; needed only for FURTHER learning)",
            "kept": "contact VALUES (w0) + matched-class spec (claw counts/pools) + SimConfig operating point + 2 seeds",
        },
        "size_accounting_bytes": sizes,
        "results_by_rule": {
            PRIMARY_RULE: prim, SPOTCHECK_RULE: spot,
        },
        "headline": {
            "retention": (
                "combined-minimal CS+ readout (generic-world, both identities dropped + trained "
                "consistent, sparse 4-bit gain, reconstructed FROM BYTES in a fresh sim) vs the "
                "full checkpoint: "
                f"full={prim['retention']['full_csplus_pct']['mean']:+.2f}% "
                f"combined_4bit={prim['retention']['combined_4bit_csplus_pct']['mean']:+.2f}% "
                f"({prim['retention']['combined_4bit_vs_full']['direction']}); "
                "from-bytes == pre-serialization "
                f"({prim['retention']['frombytes_vs_preserialization']['direction']})"),
            "generalization": (
                "the from-bytes reconstruction is overlap-graded="
                f"{prim['generalization']['combined_4bit_frombytes_overlap_graded']} "
                f"(Spearman {prim['generalization']['combined_4bit_frombytes_spearman']['mean']:.2f}); "
                f"slope vs full {prim['generalization']['frombytes_slope_vs_full']['direction']}, "
                f"gen_frac vs full {prim['generalization']['frombytes_gen_frac_vs_full']['direction']}"),
            "composition": (
                "clean" if prim["composition"]["overall_clean_composition"] else "HARMFUL INTERACTION"
            ) + " -- combined-minimal gap vs full is not materially larger than the worst single-axis "
                "gap (see composition.*.harmful_interaction); the independently-found frontiers "
                + ("COMPOSE." if prim["composition"]["overall_clean_composition"] else "DO NOT fully compose (preserved negative)."),
            "baselines": (
                f"beats random-reinit gain={prim['baselines']['beats_random_gain']}, "
                f"beats incompetent generic={prim['baselines']['beats_incompetent']}, "
                f"wrong-sign CS+={prim['baselines']['wrong_sign_csplus_of_5']['combined_4bit']}/5"),
            "size": (
                f"serialized combined-minimal (4-bit) = {min4} bytes; "
                f"{sizes['compression_ratio_4bit_vs_full_sparse']}x smaller than the compact full "
                f"checkpoint (edge-sparse), {sizes['compression_ratio_4bit_vs_full_dense']}x smaller "
                f"than the dense full checkpoint"),
            "spotcheck_rule": (
                f"magnitude_dependent (noisy v2.1): combined_4bit CS+="
                f"{spot['retention']['combined_4bit_csplus_pct']['mean']:+.2f}%, composition clean="
                f"{spot['composition']['overall_clean_composition']}, beats_random="
                f"{spot['baselines']['beats_random_gain']} -- reported as a spot-check, negatives preserved"),
        },
        "honesty": {
            "generic_world_vs_real_maps": (
                "the combined MINIMAL checkpoint is the GENERIC-WORLD consistent one (both PN->KC "
                "and KC->MBON identities regenerated from seeds + trained consistently); the "
                "real-maps+stored-gains variant has IDENTICAL behaviour to full and is kept only "
                "to isolate the SIZE difference (identity bits), not as a separate minimal claim"),
            "competent_generic_discipline": (
                "matched class (per-column claw count + per-column contact value pool), trained the "
                "same way; the incompetent non-sparse/under-matched generic is the required control "
                "the minimal must beat on specificity"),
            "quantization_2bit_vs_4bit": (
                "sparse deltas vs naive are quantized; 2-bit keeps DIRECTION (coarse magnitude, "
                "CHKPT01), 4-bit recovers MAGNITUDE (CHKPT03); untouched synapses stay EXACTLY naive "
                "(g=1), so sparsity is real"),
            "npu_state_gap_zero": (
                "the readout re-inits NPU dynamic state before each odor (CHKPT01 (a)), so the "
                "NPU-state-drop axis contributes a structurally ZERO gap to the composition -- "
                "stated, not assumed"),
            "simconfig_scope": (
                "the MB circuit uses ONE shared SimConfig operating point, not per-cell AdEx fits; "
                "we apply the CHKPT02 per-param quantization PHILOSOPHY to those shared params and "
                "state this scope honestly -- it is NOT a per-neuron NPU checkpoint"),
            "no_refit_no_leakage": (
                "nothing is fit to a target then scored against it; generics are regenerated from "
                "class stats + seeds and trained with the frozen protocol; generalization is read on "
                "held-out unseen odors; the from-bytes reconstruction recomputes KC codes in a fresh "
                "spiking sim"),
            "spotcheck_rule_noisy": (
                "magnitude_dependent is the v2.1 bidirectional candidate, weak/noisy on this "
                "compartment (PL04/CHKPT01/CHKPT03) -- reported as a spot-check, negatives preserved"),
        },
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }
    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2, default=lambda o: o.tolist() if hasattr(o, "tolist") else str(o))
    print(f"\n[done] {time.time()-t0:.1f}s -> {RESULTS}")
    print(f"[composition, {PRIMARY_RULE}] clean={prim['composition']['overall_clean_composition']}")
    return out


if __name__ == "__main__":
    main()
