# SSC transfer — does B4's SHD benefit replicate on a harder task? (NEUTRAL)

**Scope.** Engineering-utility SCOPING transfer test. No biological-fidelity claim; in-silico ≠
biological. RELATIVE, PAIRED mechanism effect at a compute-limited operating point on a
STRATIFIED SSC subset. B4 = firing-rate homeostasis (per-unit adaptive threshold), regime
selected on the SSC **VALID** split only (→ `near_mod`); TEST touched once per seed. Run on
**.20 RTX 8000, `--device cuda`** (GPU results not bit-identical to CPU; same-device paired
MECH−CTRL stats are valid). Capacity-matched (B4 adds zero trainable params). Data never
committed (`.research_data/` gitignored).

## Question
B4's win is established on SHD (fixed-budget accuracy + −15–18% SynOps, asymptote gain at n=16).
Does that advantage **transfer** to Spiking Speech Commands (SSC) — a harder task (35 classes
vs SHD's 20, native speaker-disjoint splits)? This is the last of B4's funding-relevant triad
("does the effect generalize beyond the task it was found on?").

## Result (5 paired seeds, SSC TEST, capacity-matched)

| Arm | mean test acc | mean spike rate |
|---|---|---|
| MECH (B4, near_mod) | **0.2585** | 0.150 |
| CTRL (plain B0) | 0.2402 | 0.116 |

| Contrast | paired Δ | 95% t-CI | excludes 0 | reads |
|---|---|---|---|---|
| **B4 − CTRL** | **+0.0183** | **[−0.0107, +0.0473]** | ❌ | **NEUTRAL — no detectable transfer** |

**Efficiency:** B4 here runs at a **HIGHER** spike rate (0.150 vs 0.116) → **+29.0% SynOps**,
i.e. the efficiency direction is **REVERSED** vs SHD (where B4 *lowered* firing/SynOps). On this
SSC subset the `near_mod` set-point (r\*=0.18) sits *above* plain-B0's rate, so homeostasis pushes
firing UP, not down.

## Verdict (honest, deflationary)
**B4's SHD advantage does NOT transfer to SSC in this scoping run** — the accuracy delta is small
(+0.018) with a CI that includes 0 (NEUTRAL), and the hallmark SHD efficiency gain is not only
absent but reversed (+29% SynOps). This fails the "transfers beyond SHD" condition as stated.

**Caveats (why this is a scoping result, not a final refutation):**
- **Low absolute accuracy (~0.25 on 35 classes).** The compute-limited subset (200/class train)
  yields weak models; the comparison may be **underpowered** and operating far from the regime
  where SHD's gain appeared. A larger-subset / longer-budget replication could change the point
  estimate (direction is positive but not significant).
- **Regime selected on SSC VALID chose `near_mod`** — the same regime as SHD — but its set-point
  is mismatched to SSC's natural firing rate (hence the rate goes UP). A task-tuned r\* is the
  obvious DIAGNOSE follow-up: does an SSC-appropriate set-point recover a benefit AND the
  efficiency win? This connects to A2's finding that the *operating rate* is the leading driver —
  on SSC the selected set-point lands on the wrong side of B0's rate.

**Net picture after this result:** B4 is a **real, robust, efficient win ON SHD** (survives
compute-matching, raises the asymptote, helps continual learning) but its benefit is **task-
specific so far** — it did not replicate on the one harder task tested, and the mechanism remains
"a favorable firing-rate operating point" (A2), which here was mis-set for SSC. Honest status:
**B4 is not yet demonstrated to generalize.**

## Follow-ups (n=8 power + low-r\* DIAGNOSE) — verdict REFINED

Two follow-up runs on the reclaimed GPU cluster (device=cuda, 8 paired seeds each, capacity-matched):

| run | regime | paired Δ acc | 95% CI | excl 0 | rel SynOps | reads |
|---|---|---|---|---|---|---|
| **n=8 power** (.22) | near_mod (r\*=0.18, VALID-selected) | **+0.0135** | [0.0072, 0.0197] | ✅ | **+24.8%** | small but REAL accuracy gain (8/8 seeds +), efficiency REVERSED |
| **low-r\* DIAGNOSE** (.20) | low_mod (r\*=0.10, forced) | +0.0197 | [−0.0059, 0.0453] | ❌ | **+5.6%** | accuracy neutral; the efficiency penalty nearly vanishes but no efficiency WIN |

**Refined verdict (supersedes the n=5 "NEUTRAL"):** at n=8 the accuracy transfer is **small but statistically real** (+0.0135, CI excludes 0, *all 8 seeds positive* — the n=5 null was a high-variance single-GPU estimate). **But B4's hallmark SHD *efficiency* win does NOT transfer at any set-point tested:** near_mod costs +24.8% SynOps; forcing a down-regulating set-point (low_mod, r\*=0.10) cuts that to +5.6% but still never goes negative, and the accuracy gain then washes out (CI includes 0). So the DIAGNOSE answer is **not "wrong set-point"** — it's that **B4's benefit is substantially task-specific**: on SSC you get at most a tiny accuracy gain at roughly neutral efficiency, never SHD's accuracy+efficiency double win (SHD: +0.07 acc AND −15% SynOps). The generality gap stands, now quantified across set-points.

**Cross-hardware robustness (SHD, same wake):** a 10-seed B4-vs-B0 **replication on .21's RTX 4060 Ti** (`result_b4_repl_n10_cuda21.json`) reproduced the full SHD win on *different GPU hardware*: **+0.0723, CI [0.042, 0.103]**, with **lower firing (0.184 vs 0.215) AND lower SynOps (301k vs 352k, −14.5%)** — matching the committed CPU fixed-budget +0.0705. So the SHD B4 win is hardware-robust; the SSC shortfall is a genuine task difference, not a hardware/seed artifact.

## Reproduce
```
# on a CUDA node with SSC in .research_data/ssc/ (download_and_verify):
python -m benchmark.run_transfer_b4 --seeds 0 1 2 3 4 --threads 2 --device cuda
```
Runner `benchmark/run_transfer_b4.py`; result `benchmark/result_sscbench_transfer_b4.json`.
SSC acquired from zenkelab.org (CC BY 4.0), md5-verified; native speaker-disjoint splits.
