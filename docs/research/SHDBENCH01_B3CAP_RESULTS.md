# SHDBENCH01 — B3-CAP: Hebbian STRUCTURE vs fast-weight CAPACITY (the capacity control)

**Owner-mandated capacity control for B3. ENGINEERING-UTILITY ONLY; no biological-fidelity claim; in-silico ≠ biological.**
Code: `benchmark/mechanisms.py::HebbianFastWeights(shuffle=True)` + `benchmark/run_mechanism_b3cap.py` · Result: `benchmark/result_shdbench01_b3cap.json` · Tests: `tests/test_shdbench01_b3cap.py` (12).

> **Doc finalized by the director** (the B3-CAP agent produced the full valid n=10 compute but was forced to hand back before writing this doc / committing; compute NOT re-run, verified bit-exact below). **This result decomposes B3 and directly answers the owner's capacity mandate.** **External adversarial review: STANDS-WITH-MODIFICATIONS (no BLOCKERs)** — the shuffled-Hebbian control is ruled **VALID** (fixed post-index permutation preserves norm/non-negativity/drift/cost/gradient exactly, destroys only the i–j association), B3-CAP seed-0 reproduced bit-exact, stats independently recomputed. "Structure HURTS" is trustworthy and well-controlled; "capacity HELPS" is real/statistically solid but its *label* is operational (see below). Modifications applied: softened the un-run compute-matched-B0 claim; added single-permutation/single-regime + operational-"capacity" caveats.

## Why this experiment
B3 (detached Hebbian fast-weights) was **accuracy-neutral** vs a control matched only on **trainable parameters**. But the fast-weight matrix `A` (128×128, dynamic) is extra **representational capacity** that param-matching does NOT control (owner's mandate). The control: **shuffled-Hebbian** — identical fast-weight dynamics / η / λ / magnitude / SynOp cost, but the Hebbian outer product uses a **FIXED deterministic permutation** of the postsynaptic index, so the pre–post association is **meaningless**. A permutation is orthogonal → it preserves `A`'s Frobenius norm *exactly*, its non-negativity, the excitatory drift, the bmm cost, and the gradient pathway — and destroys **only** the meaningful structure. So `B3 − B3-CAP` isolates **Hebbian STRUCTURE**, and `B3-CAP − CTRL` isolates **fast-weight CAPACITY**.

## Protocol
Three-way at the frozen weak_fast regime (η=0.005, λ=0.9; NO re-selection), augmentation held constant, speaker-disjoint-val protocol. **n=10 paired seeds** per arm (B3 & CTRL: 5 committed + 5 new; B3-CAP: 10 fresh). Fixed permutation computed once per sequence from a local generator → no per-step RNG → bit-exact pairing (verified: B3 seed-0 & CTRL seed-0 recomputed == committed, bit-exact). Capacity matched on trainable params (all 108,544).

## Result — the "neutral" B3 decomposes into two opposing effects
| arm | mean TEST (n=10) | spike rate | SynOps/sample |
|---|---|---|---|
| **B3** (Hebbian) | 0.5635 | 0.509 | 834k |
| **B3-CAP** (shuffled / random structure) | **0.6068** | 0.499 | 818k |
| **CTRL** (B0) | 0.5598 | 0.214 | 350k |

| decomposition | paired delta | t-CI / bootstrap | excludes 0? | reading |
|---|---|---|---|---|
| **STRUCTURE** = B3 − B3-CAP | **−0.0434** | t [−0.078, −0.009]; boot [−0.073, −0.016] | **YES (neg)** | the Hebbian **structure HURTS** |
| **CAPACITY** = B3-CAP − CTRL | **+0.0470** | t [+0.014, +0.080] | **YES (pos)** | fast-weight **capacity HELPS (raw accuracy)** |

**The key finding:** B3's apparent *neutrality* (B3 ≈ CTRL, +0.004) is a **CANCELLATION** — a **helpful fast-weight capacity (+0.047)** offset by a **harmful Hebbian structure (−0.043)**. **Trainable-parameter matching was insufficient; the capacity control was essential** and revealed what the raw comparison hid. This vindicates the owner's mandate exactly.

## But "capacity helps" is a BAD engineering trade (accuracy-per-SynOp)
B3-CAP's +0.047 raw-accuracy gain comes at **~2.3× the inference spike cost** (818k vs 350k SynOps, spike rate 0.499 vs 0.214; plus an uncounted 128×128 bmm/step). **Accuracy-per-MSynOp: B3-CAP 0.742 vs CTRL 1.599 → CTRL is 2.16× more accuracy-efficient.** So on this spiking/neuromorphic benchmark the fast-weight capacity is **accuracy-positive but efficiency-negative**. Whether a plain wider/longer-trained net at matched SynOps would *dominate* B3-CAP is **plausible but UNTESTED** (external-review MAJOR: the **compute/SynOp-matched B0** is a DEFERRED control — do not claim "capacity ≈ just more compute" until it is run). The claim that *stands now* is only the narrow one: capacity helps raw accuracy but is a ~2.16× worse SynOp trade.

> **What "CAPACITY" means here (external-review MINOR, operational definition):** `B3-CAP − CTRL = +0.047` is the effect of adding a same-magnitude, non-negative, dynamic recurrent fast-weight current with the meaningful association SCRAMBLED. That bundles (i) representational capacity, (ii) the ~2.3× excitatory spike-rate inflation, and (iii) a possibly-*beneficial fixed random projection* (a reservoir-like effect). The decomposition does NOT separate these — a **magnitude-matched non-Hebbian random-current arm** (deferred) is needed to cleanly earn the word "capacity." So read `B3-CAP − CTRL` as "structure-free dynamic recurrent current helps raw accuracy," not strictly "capacity per se."

## What this says about the central question (fixed vs adaptive)
- **FIXED mechanisms (B1, B2): HURT accuracy** (−0.031, −0.089).
- **ADAPTIVE B3 (Hebbian fast-weights): accuracy-NEUTRAL** = (capacity helps) + (structure hurts), and **inference-cost-negative**.
- The **meaningful Hebbian associative structure is actively harmful** here; the benefit came from *undifferentiated dynamic capacity*, not from biologically-motivated structure. A sobering signal for "adaptive bio-structure helps": at this scale/task, the *structure* did not.

## Honest scope / limitations
Engineering-utility ONLY; in-silico ≠ biological. RELATIVE deltas at a **compute-limited operating point** (~0.56 absolute, 4-core CPU) — valid for the **tested conditions** (this capacity/budget/seam/regime, fixed η/λ), NOT universal. **Single realization (external-review MINOR):** the −0.043 / +0.047 *magnitudes* rest on ONE permutation seed (perm_seed=0) and ONE frozen regime (weak_fast η=0.005, λ=0.9). The **sign/existence** of the structure effect is robust (norm-preserved under any permutation), but the magnitudes are permutation- and regime-specific; a stronger/longer-memory regime or other permutations are untested. **Per-seed spike rates** of B3 vs B3-CAP are matched **on average** (0.509 vs 0.499) and `A`'s norm is matched **exactly** per step, but individual seeds vary (e.g. B3-CAP s4 0.288 vs s9 0.656) — inherent to scrambling. **Deferred controls** (external-review: run before any stronger claim): a **compute/SynOp-matched B0** (tests "capacity ≈ just more compute?") and a **magnitude-matched non-Hebbian random-current** arm (cleanly earns "capacity" vs random-projection vs activity-bias). n=10 (min detectable paired effect ≈ ±0.025; both effects clear it). **Review verdict: STANDS-WITH-MODIFICATIONS** (applied here). No memory/identity/biological-fidelity claim.

## Reproduce
```
.venv/bin/python -m benchmark.run_mechanism_b3cap --new_seeds 5 6 7 8 9 --cap_seeds 0 1 2 3 4 5 6 7 8 9 --verify_reuse 1
.venv/bin/python -m pytest tests/test_shdbench01_b3cap.py -q
```
Data read from gitignored `.research_data/shd/`; never committed.
