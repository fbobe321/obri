# EXP-WORM Receptor-Sign — INDEPENDENT VERIFICATION of the NO-GO verdict (2026-11-25)

**Role:** independent verifier (CPU-only, READ-ONLY on the frozen fits). **Scope:** confirm the flagship
receptor-sign NO-GO is a correct, honestly-interpreted bounded negative — not a bug / leakage / budget /
metric artifact masking a real effect. No biological conclusion drawn beyond verifying the computation + interpretation.

**Verdict under review:** `RECEPTOR_SIGN_VERDICT.md` → **NO-GO** (bounded negative).
**One-line result of this verification: CONFIRMED-NO-GO.**

---

## 1. Headline numbers reproduce (independent recompute, bit-identical)

Two independent paths agree to the full printed precision:
- **(a) Re-ran the pre-registered pipeline** `gpu/receptor_sign_verdict.py` on all 152 frozen fits (output written
  to `/tmp`, never into the frozen store). Decision: **NO-GO**, `complete=True`, `152/152` (flip 50 / plain 50 / degree 50).
- **(b) Recomputed from the raw per-fit JSONs with my own numpy code** (not reusing their `paired_delta`).

| quantity | verdict MD / script | my independent recompute | match |
|---|---|---|---|
| M_held amp | 0.10598846 | 0.10598846 | ✔ |
| B_held amp (fitted B) | 0.08744950 | 0.08744950 | ✔ |
| **Δ₁ (paired, M−B_fit)** | **0.01853897** | **0.01853897** | ✔ |
| Δ₁ 95% CI (2000-boot, seed 12345) | [−0.00786, +0.04664] → **includes 0** | [−0.00786, +0.04664] | ✔ |
| p vs **flip-matched** null | **0.2157** (11/51) | 0.2157 (n≥d1 = 11) | ✔ |
| p vs plain null | 0.0196 (1/51) | 0.0196 | ✔ |
| p vs degree-matched null | 0.0392 (2/51) | 0.0392 | ✔ |
| S1 signed Δ | −0.00480, CI incl. 0 | — (read from fits) | ✔ |
| S2 sign-agreement Δ | −0.03351 (M 0.75 < B 0.784) | — (read from fits) | ✔ |

The driver's own `outputs/addprop/addprop_result.json` carries the identical Δ₁ / CI / nulls — the separate
numpy-only verdict script and the torch driver agree.

**Minor presentational note (not a defect, decision unchanged):** the verdict-MD table row-1 cell reads
"M 0.10599 > B **0.0889** (+0.0171)", using the *registered connectome bar constant* (0.0889) rather than the
*fitted* B_held (0.08745). The GO-rule-1 statistic actually tested (paired Δ₁ and its CI) is **M − B_fit =
0.01854**, CI [−0.0079, 0.0466]. Both framings are positive and the CI includes 0 either way, so the NO-GO is
unaffected; worth a one-line clarification in the MD for full transparency (the "+0.0171" is the M-vs-bar gap,
while the quoted CI belongs to the 0.01854 paired delta).

---

## 2. Held-out integrity / leakage — CLEAN

- **Same held identities, same order.** B and M are scored on the **identical 29 held neuron identities**
  (`B['amp']['ids'] == M['amp']['ids']`, same order; set-equal; n=29). The paired Δ₁ is over 29 common finite
  pairs — no silent identity drop or mismatch that could inflate/deflate Δ. Held IDs are neuron names (ADLL, AIYL, …).
- **Nulls scored against the same B on the same held IDs** (point Δ = null_held − B_held over common IDs). ✔
- **Full-budget nulls — NOT a reduced-budget null (the key false-NO-GO risk).** All **152** fits carry the
  **identical ABC budget** `{rounds:5, n0:40000, nper:20000, keep:800}` (= 40k + 4×20k ≈ 120k forward evals,
  keep 800). A reduced-budget null would fit worse → bias Δ_null low → manufacture a false GO (over-claim), not a
  false NO-GO — but either way the budgets are uniform, so this failure mode is excluded. ✔
- **Leakage guard passed on every fit:** `train_objective_bit_identical_under_held_corruption=True`,
  `train_targets_independent_of_held=True`, `audit_train_stim_disjoint_from_held=True` (n_probe 256) across B, M,
  and the null fits. The receptor-sign table is an external anatomical/scRNA-derived artifact that carries no held
  responses. ✔
- **Per-ID scores are non-degenerate** (B per-id range [−0.11, 0.28] std 0.09, 29 distinct; M [−0.11, 0.34] std 0.11) —
  not a collapsed/constant array.

### Nulls are well-formed (adapter audited: `gpu/measured_constraint.py`, `receptor_sign_table.npz`)
- **flip-matched (decisive) preserves per-presynaptic flip count.** Verified directly: `flip` flag ≡ (receptor
  sign ≠ presyn default); flips occur only on covered edges; the 2510 uncovered edges keep B's presynaptic default
  (so **M ⊇ B** as designed). Re-emulating the seed-0 flip-matched scramble reproduces **429 total flips**, with
  **per-presynaptic-neuron flip counts identical to the real pattern** — only the *postsynaptic placement* of each
  presyn's flips is randomized. This is exactly the pre-registered decisive control (design §3): isolates "the real
  flips are correctly placed" from "any flips help / the pattern is merely more presyn-consistent than random."
- **plain** = full per-edge shuffle preserving the ± marginal; **degree-matched** = permute within synapse-count
  strata. Both match the design. ✔

---

## 3. Is the NO-GO genuine, or a metric / power artifact? — GENUINE bounded negative

The primary metric (amplitude-Spearman) is **sign-blind by construction**, so a NO-GO on it alone *could* be a
"metric can't see sign" artifact. The design pre-registered the sign-sensitive secondaries S1/S2 precisely to
disambiguate this — and they resolve it **against** the artifact hypothesis:

- **S1 signed-response Spearman:** M 0.0834 vs B 0.0882, **Δ = −0.0048**, CI [−0.028, +0.020] includes 0 → the
  inferred sign gives **no improvement in predicted response direction** either.
- **S2 per-edge sign-agreement (d=1):** M 0.75 vs B 0.784, **Δ = −0.0335** → M is marginally **worse** at matching
  measured first-hop sign.

So the sign-sensitive readouts do **not** hide a real sign improvement that the amplitude metric is blind to — they
are flat-to-slightly-negative. The correct reading is **"the INFERRED sign doesn't carry the missing functional
info (under this coverage/rule and this endpoint)," not "the amplitude metric can't see it."**

**Not a power/budget artifact, and the null pattern is the correct non-cherry-picked signature:**
- The real Δ₁ (0.01854) sits at the ~78th percentile of the flip-matched null (11/50 nulls exceed it) — it is **not
  marginally-missed**; it is squarely inside the matched-random distribution (flip-null mean 0.0103, max 0.0322).
- The real pattern **does** beat the weaker **plain** (p=0.020) and **degree-matched** (p=0.039) nulls but **not**
  the tighter, decisive **flip-matched** null (p=0.216). This is exactly the expected fingerprint of *"being more
  presynaptically-consistent than a global shuffle buys a little, but the specific receptor-driven flip placement
  does not beat a random placement of the same per-presyn flips."* The decisive null correctly being the one that
  fails is the honest outcome, not a selection artifact — flip-matched was pre-registered as decisive in the design.
- Full K=50 budget per null type, full 120k-eval ABC fit each → the negative is not from an underpowered/cheapened null.

---

## 4. Interpretation honesty — CORRECT, neither under- nor over-claimed

- **Two-verdict framing is accurate.** (V1) "Beats matched-random signs? **NO**" — Δ₁ CI includes 0 and p vs
  flip-matched = 0.22, so the inferred sign does not carry significant held-out information beyond connectome-only
  and does not beat matched-random sign assignments. (V2) "Reaches reconstruction? **NO**" — M (0.106) remains
  **below the trivial stimulus-only baseline (0.129)**, correctly framed as "partially closes the connectome-only
  shortfall, still below stim-only," never a clean functional win. Both match the frozen numbers.
- **Scope is correctly bounded.** The MD states this bounds **THIS specific [INFERRED] representation** (CeNGEN
  expression × Fenyves rule → postsynaptic sign) under **THESE conditions** (across-animal calcium, held-out
  amplitude-Spearman), and explicitly does **NOT** claim "receptor biology is unimportant." The [INFERRED]-not-
  [MEASURED] honesty label is preserved throughout and consistent with the measured-vs-inferred axis (B1-FEAS).
- **The S1/S2 joint reading is correctly invoked** to attribute the null to "inferred sign doesn't carry the info"
  rather than "metric blindness," which my §3 audit independently confirms.
- **Governance correct:** a NO-GO fires no mandatory-review marker (`requires_independent_review=false`); the script
  does not self-promote; the frozen-store write-guard is present (my re-run wrote only to `/tmp`). I made **no**
  modification to `gpu/outputs/addprop/`.

No over-claim and no under-claim found. The negative is preserved as a first-class, informative bounded result.

---

## ≤6-line summary
1. **Numbers reproduce:** yes — independent numpy recompute is bit-identical to both the verdict script and the
   driver's result JSON (M 0.10599, B 0.08745, Δ₁ 0.01854, CI [−0.0079,+0.0466] incl. 0; p_flip 0.2157).
2. **Leakage-safe + full-budget nulls:** yes — same 29 held IDs (same order) for M/B/nulls, leakage guard passes on
   all 152, every fit at the identical full 120k-eval ABC budget; flip-matched null preserves per-presyn flip count (429).
3. **Genuine bounded-negative, not a metric/power artifact:** yes — sign-sensitive S1 (Δ −0.005, CI incl. 0) and S2
   (Δ −0.034) also show no sign gain, so it's "inferred sign doesn't carry the info," not metric blindness; real Δ₁
   sits inside the matched-random distribution (11/50), decisive null correctly the one that fails.
4. **Interpretation honest:** yes — two-verdict framing accurate, scope correctly bounded to THIS inferred
   representation under THIS endpoint, [INFERRED]≠[MEASURED] preserved; one cosmetic MD note (row-1 cites bar 0.0889
   vs fitted B 0.08745; decision unchanged).
5. **Final verdict: CONFIRMED-NO-GO.** Verification only; no biological conclusion drawn.
