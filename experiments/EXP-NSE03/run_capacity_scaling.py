"""EXP-NSE03 — Scaling associative-memory CAPACITY of the fly mushroom body by replication.

Tests scaling hypothesis H-S1 (PRD v2.0 Workstream G): does increasing the size of a
biologically-grounded learning circuit increase its MEMORY CAPACITY? We combine the validated
MB associative-learning circuit (EXP-FLY16: DAN-gated KC->MBON depression on the real
FlyWire/Shiu 630 connectome) with the connectome-scaling rules of EXP-NSE01/02 (REPLICATION
preserves the regime; proportional/Chung-Lu destroys it), and MEASURE how many distinct
odor->reward associations the circuit can store and still discriminate, as a function of scale.

HONESTY / FRAMING (PRD v2.0 §3, §16; evidence class = `exploratory_scaling`):
  * The connectome STRUCTURE is real/measured (which neurons are KC/MBON/DAN/PN and how they
    wire; FlyWire/Shiu 630). The learning DYNAMICS are the biologically-MOTIVATED MODEL from
    EXP-FLY16 (DAN-gated associative depression), NOT fit to any biological learning recording.
  * This measures STORAGE CAPACITY + INTERFERENCE under MATCHED task difficulty. Raw storage
    capacity is NOT intelligence, emergence, or a new capability. A bigger circuit that holds
    more associations is an expected capacity result, nothing more. Capability/emergence is
    NOT measured or claimed here.
  * Three SEPARATE questions are reported separately: (1) does it RUN at scale (feasibility),
    (2) does the memory stay STABLE (graded acquisition/forgetting), (3) does it hold MORE
    memories (capacity). These are distinct results.

THE CAPACITY TASK (reproducible, matched difficulty):
  Store N distinct odor->reward associations. Each CS+ odor (a sparse PN pattern -> real-PN->KC
  sparse KC code) is paired with a reward: a DAN channel that drives ONE shared MBON readout
  compartment M, depressing the active KCs' KC->MBON synapses (the memory trace = 1-g). After
  storing all N, we probe RETRIEVAL through the SAME shared readout M:
      signal_i  = fractional readout depression of stored CS+_i   (its learned memory)
      noise     = fractional readout depression of held-out, NON-stored CS- probes
                  (spurious depression inherited via KC-code overlap = INTERFERENCE)
      discrimination D(N) = mean_i(signal_i) - mean(noise)
  CAPACITY N* = largest N at which D(N) stays >= a FIXED criterion (matched across all scales).
  The INTERFERENCE curve is D vs N; FORGETTING is D after passive recovery of g.

  Reward design: the reward drives the targeted compartment UNIFORMLY (d_j = 1 for all MBON
  j in M). Under uniform compartmental dopamine the per-synapse gain g_ij depends only on the
  presynaptic KC i (not the MBON j), so the memory reduces EXACTLY to a per-KC gain g_i on the
  shared readout w_i = mean_{j in M} W0_KC->MBON[i, j]. We use this exact reduction (fast);
  it is the EXP-FLY16 rule (dg = -eta * r_KC * d * g; passive recovery dg=(1-g)/tau) restricted
  to the reinforced compartment, which is the only compartment written or read.

SCALING THE CIRCUIT (per EXP-NSE01/02: use REPLICATION, not proportional). We scale the KC
coding layer to K = k * n_kc (k in {1,2,5}) under conditions that isolate the KEY SUBTLETY —
pure replication of identical copies does NOT trivially multiply capacity:

  (A) identical          : k EXACT copies of the real PN->KC projection (EXP-NSE01
                           replicate(), inter_copy_frac=0 restricted to the MB sub-circuit) with
                           a fixed-FRACTION (5%) sparse code. The code is duplicated across
                           copies -> the SHARED readout sees perfectly correlated copies.
  (B) independent_frac   : k INDEPENDENT resamples of the real PN->KC bipartite structure (same
                           per-PN degree + weight statistics, independent edges), fixed-FRACTION
                           code (each copy picks its own 5%).
  (C) independent_count  : the SAME connectome-structured independent expansion, but with a
                           fixed-COUNT code (255 active KCs TOTAL regardless of K) -> the fixed
                           code spreads over a larger independent pool.
  (D) ideal_count        : an IDEALISED uniform sparse random projection into K dims (same mean
                           PN->KC in-degree, no structural hubs), fixed-COUNT code. This is the
                           theoretical reference for genuinely independent, uniformly-usable
                           coding space.

  The mechanistic mediator we measure in every condition is the mean pairwise KC-code OVERLAP
  (shared active KCs between odors) — the direct source of interference. Capacity tracks
  1/overlap, NOT the raw neuron count.

Run:  .venv/bin/python experiments/EXP-NSE03/run_capacity_scaling.py
"""
from __future__ import annotations

import json
import os
import sys
import time

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)

from projectv.circuits.mushroom_body import (  # noqa: E402
    MBParams, extract_circuit, make_odor, _col_normalise,
)

RESULTS = os.path.join(os.path.dirname(__file__), "results_capacity_scaling.json")

# --- fixed task / model parameters (matched across all scales) ---
P = MBParams(kc_sparsity=0.05, eta=0.20, tau_recover=60.0)   # EXP-FLY16 learning rule params
N_ACTIVE_PN = 40            # active glomeruli per odor (EXP-FLY16)
BASE_KC_ACTIVE = 255        # fixed-COUNT sparse code size (= 5% of the real 5095 KCs)
T_TRIALS = 5                # CS+DAN pairings per association
CRITERION = 0.10            # fixed capacity criterion: stored vs non-stored discrimination
N_PROBE = 50                # held-out non-stored CS- probes for the interference / noise floor
SCALES = [1, 2, 5]
N_SEEDS = 5
N_GRID = [1, 3, 5, 8, 12, 20, 30, 50, 75, 100, 150, 200, 300, 400, 600, 800]
FORGET_DELAYS = [0, 15, 30, 60, 120, 240]


# ============================================================================================
# Circuit builders: each returns (W_proj (n_pn x K), w_read (K,), meta) for a given scale k.
# W_proj = normalised PN->KC projection; w_read = effective per-KC weight onto the shared
# readout compartment M (real-circuit statistics; 0 for KCs not innervating M).
# ============================================================================================
class Builders:
    def __init__(self, circ, mbon_idx):
        self.circ = circ
        self.n_pn = circ.n_pn
        self.n_kc = circ.n_kc
        # real normalised PN->KC projection and real per-KC readout weight onto compartment M
        self.W_real = _col_normalise(circ.W_PN_KC)                      # (n_pn, n_kc)
        W0 = _col_normalise(circ.W_KC_MBON)                            # (n_kc, n_mbon)
        self.w_real = W0[:, mbon_idx].mean(axis=1)                     # (n_kc,) real readout wt
        # real PN->KC edge list (for statistics-matched independent resampling)
        pre, post = np.nonzero(circ.W_PN_KC)
        self.edge_pre = pre
        self.edge_post = post
        self.edge_val = circ.W_PN_KC[pre, post].astype(np.float64)
        self.mean_indeg = max(1, int(round((circ.W_PN_KC > 0).sum() / self.n_kc)))

    def identical(self, k, seed):
        """(A) k exact copies of the real projection (NSE01 replicate, inter_copy_frac=0)."""
        W = np.tile(self.W_real, (1, k))                              # (n_pn, k*n_kc)
        w = np.tile(self.w_real, k)
        return W, w, {"independent": False, "note": "exact copies (duplicated code)"}

    def _resample_block(self, rng):
        """One INDEPENDENT PN->KC block: real per-PN out-degree + weight multiset preserved,
        KC endpoints independently reassigned (independent bipartite projection)."""
        post_s = rng.permutation(self.edge_post)
        Wc = np.zeros((self.n_pn, self.n_kc), dtype=np.float64)
        np.add.at(Wc, (self.edge_pre, post_s), self.edge_val)
        wc = rng.choice(self.w_real, size=self.n_kc, replace=True)    # bootstrap readout weights
        return _col_normalise(Wc), wc

    def independent(self, k, seed):
        """(B/C) k INDEPENDENT resamples of the real connectome projection structure."""
        rng = np.random.default_rng(seed)
        Ws, ws = [], []
        for _ in range(k):
            Wc, wc = self._resample_block(rng)
            Ws.append(Wc)
            ws.append(wc)
        return np.concatenate(Ws, axis=1), np.concatenate(ws), {"independent": True}

    def ideal(self, k, seed):
        """(D) idealised uniform sparse random projection into K dims (no structural hubs)."""
        rng = np.random.default_rng(seed)
        K = k * self.n_kc
        W = np.zeros((self.n_pn, K), dtype=np.float64)
        idx = rng.integers(0, self.n_pn, size=(K, self.mean_indeg))
        rows = idx.reshape(-1)
        cols = np.repeat(np.arange(K), self.mean_indeg)
        W[rows, cols] = rng.random(rows.size) + 0.5
        w = rng.choice(self.w_real, size=K, replace=True)
        return _col_normalise(W), w, {"independent": True, "uniform": True}


# ============================================================================================
# KC sparse code + capacity simulation (exact EXP-FLY16 rule, uniform-compartment reduction)
# ============================================================================================
def kc_code(W_proj, pn, k_active):
    """Sparse KC code: k-winners-take-all on the PN->KC drive (EXP-FLY16 kc_code, variable k)."""
    drive = pn @ W_proj
    k_active = min(k_active, drive.size)
    thr = np.partition(drive, -k_active)[-k_active]
    r = np.where(drive >= thr, drive, 0.0)
    mx = r.max()
    return r / mx if mx > 0 else r


def mean_overlap(codes, cap=60):
    """Mean pairwise shared-active-KC count among odor codes (the interference mediator)."""
    acts = [np.flatnonzero(c > 0) for c in codes[:cap]]
    if len(acts) < 2:
        return 0.0
    sets = [set(a.tolist()) for a in acts]
    tot = cnt = 0
    for i in range(len(sets)):
        for j in range(i + 1, len(sets)):
            tot += len(sets[i] & sets[j])
            cnt += 1
    return tot / cnt if cnt else 0.0


def simulate(W_proj, w_read, k_active, seed):
    """Run the capacity task: returns per-N discrimination curve + overlap + forgetting.

    Memory = per-KC gain g (uniform-compartment reduction of KC->MBON depression). Readout of
    an odor = sum_i kc_i * w_read_i * g_i. Train: g_i <- clip(g_i - eta * kc_i * g_i) (d=1)."""
    rng = np.random.default_rng(seed)
    K = W_proj.shape[1]
    maxN = max(N_GRID)
    # distinct CS+ (to store) and held-out CS- probes (never stored), disjoint odor seeds
    cs_seeds = rng.integers(1, 10**6, size=maxN)
    pr_seeds = rng.integers(10**6, 2 * 10**6, size=N_PROBE)
    cs = [kc_code(W_proj, make_odor(W_proj.shape[0], N_ACTIVE_PN, int(s)), k_active)
          for s in cs_seeds]
    pr = [kc_code(W_proj, make_odor(W_proj.shape[0], N_ACTIVE_PN, int(s)), k_active)
          for s in pr_seeds]

    def readout(g, c):
        return float((c * w_read * g).sum())

    g = np.ones(K)
    naive_cs = np.array([readout(g, c) for c in cs])
    naive_pr = np.array([readout(g, c) for c in pr])
    naive_cs[naive_cs == 0] = 1e-12
    naive_pr[naive_pr == 0] = 1e-12

    curve = []
    g_at = {}                      # store g snapshots at the grid for forgetting probes
    done = 0
    for N in N_GRID:
        for c in cs[done:N]:
            for _ in range(T_TRIALS):
                g = np.clip(g - P.eta * c * g, 0.0, 1.0)
        done = N
        tr_cs = np.array([readout(g, c) for c in cs[:N]])
        tr_pr = np.array([readout(g, c) for c in pr])
        sig = float(((naive_cs[:N] - tr_cs) / naive_cs[:N]).mean())
        noise = float(((naive_pr - tr_pr) / naive_pr).mean())
        curve.append({"N": N, "signal": round(sig, 4), "noise": round(noise, 4),
                      "discrim": round(sig - noise, 4),
                      "overlap_kc": round(mean_overlap(cs[:N]), 2)})
        g_at[N] = g.copy()

    # capacity N*: finest N where discrim >= criterion (linear interpolation at the crossing)
    nstar = _nstar(curve)

    # forgetting: at the capacity N (or nearest grid point), recover g and re-probe discrimination
    N_f = min(N_GRID, key=lambda n: abs(n - max(1, int(round(nstar)))))
    g_f0 = g_at[N_f]
    forget = []
    for d in FORGET_DELAYS:
        gf = g_f0.copy()
        for _ in range(int(d)):
            gf += (1.0 - gf) / P.tau_recover
        gf = np.clip(gf, 0.0, 1.0)
        tr_cs = np.array([readout(gf, c) for c in cs[:N_f]])
        tr_pr = np.array([readout(gf, c) for c in pr])
        sig = float(((naive_cs[:N_f] - tr_cs) / naive_cs[:N_f]).mean())
        noise = float(((naive_pr - tr_pr) / naive_pr).mean())
        forget.append({"delay": d, "discrim": round(sig - noise, 4)})

    return {"curve": curve, "nstar": nstar, "forget_at_N": N_f, "forget": forget,
            "k_active": int(k_active), "K": int(K)}


def _nstar(curve):
    """Largest N with discrim >= CRITERION, linearly interpolated between grid points."""
    prev = None
    for row in curve:
        if row["discrim"] < CRITERION:
            if prev is None:
                return 0.0
            # interpolate between prev (>=crit) and this (<crit)
            n0, d0 = prev["N"], prev["discrim"]
            n1, d1 = row["N"], row["discrim"]
            if d0 == d1:
                return float(n0)
            frac = (d0 - CRITERION) / (d0 - d1)
            return round(n0 + frac * (n1 - n0), 1)
        prev = row
    return float(curve[-1]["N"])      # never dropped below criterion within the grid


# ============================================================================================
def run_condition(builders, name, build_fn, policy, k, seeds):
    """Run one (condition, scale) across seeds; aggregate discrimination curve + N* with std."""
    per_seed = []
    t0 = time.time()
    for s in seeds:
        W, w, meta = build_fn(k, seed=1000 + s)
        K = W.shape[1]
        k_active = BASE_KC_ACTIVE if policy == "count" else max(1, int(P.kc_sparsity * K))
        per_seed.append(simulate(W, w, k_active, seed=s))
    wall = time.time() - t0

    # aggregate across seeds
    curves = [r["curve"] for r in per_seed]
    agg_curve = []
    for i, N in enumerate(N_GRID):
        ds = [c[i]["discrim"] for c in curves]
        ov = [c[i]["overlap_kc"] for c in curves]
        agg_curve.append({"N": N,
                          "discrim_mean": round(float(np.mean(ds)), 4),
                          "discrim_std": round(float(np.std(ds)), 4),
                          "overlap_kc": round(float(np.mean(ov)), 2)})
    nstars = [r["nstar"] for r in per_seed]
    # forgetting averaged across seeds (aligned on delay)
    fdelays = FORGET_DELAYS
    fmean = [round(float(np.mean([r["forget"][j]["discrim"] for r in per_seed])), 4)
             for j in range(len(fdelays))]
    return {
        "condition": name,
        "policy": policy,
        "k": k,
        "K": per_seed[0]["K"],
        "k_active_per_odor": per_seed[0]["k_active"],
        "n_active_total_note": ("fixed COUNT (same code size at every scale)" if policy == "count"
                                else "fixed FRACTION (code grows with the pool)"),
        "nstar_mean": round(float(np.mean(nstars)), 1),
        "nstar_std": round(float(np.std(nstars)), 1),
        "nstars": nstars,
        "overlap_kc_small_N": agg_curve[4]["overlap_kc"],   # overlap at N=12 (pre-saturation)
        "discrim_curve": agg_curve,
        "forget_at_N": per_seed[0]["forget_at_N"],
        "forget_delays": fdelays,
        "forget_discrim_mean": fmean,
        "wall_s": round(wall, 2),
        "wall_s_per_seed": round(wall / len(seeds), 3),
    }


def main():
    t0 = time.time()
    print("EXP-NSE03 — scaling MB associative-memory CAPACITY by replication\n")
    circ = extract_circuit()
    print("[1] MB circuit (real FlyWire/Shiu 630 structure):", circ.counts())

    # shared readout compartment M: a reward DAN channel -> targeted MBON compartment,
    # driven UNIFORMLY (the EXP-FLY16 reinforcement convention: ~10% of DANs -> a compartment)
    dan = np.zeros(circ.n_dan)
    dan[: max(1, int(0.10 * circ.n_dan))] = 1.0
    dan_mbon = _col_normalise(circ.W_DAN_MBON)
    d = dan @ dan_mbon
    mbon_idx = np.where(d > 0.10 * d.max())[0] if d.max() > 0 else np.arange(circ.n_mbon)
    print(f"    shared readout compartment M: {len(mbon_idx)}/{circ.n_mbon} MBONs "
          f"(reward drives M uniformly -> exact per-KC gain reduction)")

    builders = Builders(circ, mbon_idx)
    seeds = list(range(N_SEEDS))

    # condition set: (name, build_fn, sparsity policy)
    conditions = [
        ("A_identical",        builders.identical,    "fraction"),  # pure replication control
        ("B_independent_frac", builders.independent,  "fraction"),  # indep copies, code grows
        ("C_independent_count",builders.independent,  "count"),     # indep, fixed small code
        ("D_ideal_count",      builders.ideal,        "count"),     # uniform indep reference
    ]

    results = []
    for name, fn, policy in conditions:
        print(f"\n[2] condition {name} (policy={policy})")
        for k in SCALES:
            r = run_condition(builders, name, fn, policy, k, seeds)
            results.append(r)
            print(f"    k={k} K={r['K']:>6} active/odor={r['k_active_per_odor']:>5} "
                  f"overlapKC(N=12)={r['overlap_kc_small_N']:>5} "
                  f"N*={r['nstar_mean']:>6}±{r['nstar_std']:<5} ({r['wall_s']}s)")

    # scaling summary: N* vs k per condition (the headline relationship)
    summary = {}
    for name, _, _ in conditions:
        rows = [r for r in results if r["condition"] == name]
        rows.sort(key=lambda r: r["k"])
        base = rows[0]["nstar_mean"]
        summary[name] = {
            "nstar_by_k": {r["k"]: r["nstar_mean"] for r in rows},
            "nstar_std_by_k": {r["k"]: r["nstar_std"] for r in rows},
            "capacity_gain_5x_over_1x": round(rows[-1]["nstar_mean"] / base, 2) if base else None,
            "overlap_by_k": {r["k"]: r["overlap_kc_small_N"] for r in rows},
            "K_by_k": {r["k"]: r["K"] for r in rows},
        }

    out = {
        "experiment": "EXP-NSE03",
        "title": "Scaling associative-memory capacity of the fly mushroom body by replication",
        "evidence_class": "exploratory_scaling",
        "scope": ("real connectome STRUCTURE (FlyWire/Shiu 630) + biologically-motivated "
                  "EXP-FLY16 learning MODEL, scaled by EXP-NSE01/02 replication. Measures "
                  "storage capacity + interference under MATCHED task difficulty. Capacity is "
                  "NOT intelligence/emergence/capability; no biological memory reconstructed."),
        "hypothesis": "H-S1: does increasing circuit size increase memory capacity?",
        "capacity_task": {
            "definition": ("store N odor->reward associations via DAN-gated KC->MBON depression "
                           "into ONE shared readout compartment; discrimination D(N) = "
                           "mean stored-CS+ fractional depression - mean non-stored-CS- "
                           "spurious depression (interference); capacity N* = largest N with "
                           "D(N) >= criterion (matched across scales)"),
            "criterion": CRITERION,
            "T_pairings_per_assoc": T_TRIALS,
            "n_probe": N_PROBE,
            "n_seeds": N_SEEDS,
            "base_kc_active": BASE_KC_ACTIVE,
            "params": {"eta": P.eta, "kc_sparsity_fraction": P.kc_sparsity,
                       "tau_recover": P.tau_recover, "n_active_pn": N_ACTIVE_PN},
        },
        "conditions_legend": {
            "A_identical": "k EXACT copies (NSE01 replicate, inter_copy_frac=0); fixed-fraction",
            "B_independent_frac": "k independent connectome-structured projections; fixed-fraction",
            "C_independent_count": "k independent connectome projections; fixed-COUNT (255) code",
            "D_ideal_count": "idealised uniform independent projection; fixed-COUNT (255) code",
        },
        "circuit_counts": circ.counts(),
        "shared_readout_mbons": int(len(mbon_idx)),
        "scaling_summary": summary,
        "results": results,
        "runtime_s": round(time.time() - t0, 2),
        "status": "completed",
    }
    with open(RESULTS, "w") as f:
        json.dump(out, f, indent=2)

    print("\n[3] SCALING SUMMARY — capacity N* vs scale k (mean over seeds):")
    for name in summary:
        s = summary[name]
        bits = "  ".join(f"{k}x:{s['nstar_by_k'][k]}" for k in SCALES)
        print(f"    {name:22s} N*[{bits}]  gain(5x/1x)={s['capacity_gain_5x_over_1x']}  "
              f"overlapKC[{'/'.join(str(s['overlap_by_k'][k]) for k in SCALES)}]")
    print(f"\n[done] {time.time()-t0:.1f}s  ->  {RESULTS}")
    return out


if __name__ == "__main__":
    main()
