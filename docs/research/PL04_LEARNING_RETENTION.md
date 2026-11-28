# EXP-PL04 — Learning + retention in the gamma1pedc MB compartment via the circuit's OWN local rule

**Date:** 2026-11-13 · **PRD:** v2.1 §6 (PL04) · **Milestone:** M4 ·
**Evidence:** `synthetic_validation` with real connectome structure
(MODELLED learning on real structure — NOT validated against a biological learning recording)

> **PL04 question.** Does a connectome-constrained circuit **acquire AND retain** an odor
> association through its **OWN local plasticity rule** — with **NO whole-network backprop per
> experience**? PL04's value-add over EXP-FLY16 (which showed acquisition/retention/forgetting
> with the **unidirectional** depression-only rule) is to do it with the v2.1 **bidirectional,
> magnitude-dependent** rule (Davidson 2023), to add **reversal / extinction / generalization**,
> and to keep the **no-backprop** guarantee and the **offline-inference vs in-circuit-learning**
> distinction (§8) explicit.

## Honesty / scope (§13)
- **STRUCTURE is real/measured:** the gamma1pedc compartment (PN 263, KC 4032, MBON 2 ×
  *MBON11-γ1pedc*/MVP2, GABAergic; DAN 2 × *PPL1-γ1pedc*/PPL101, the aversive DAN) is extracted
  from the FlyWire/Shiu 630 connectome via `build_compartment("gamma1pedc")` (EXP-PL01, reused
  **read-only**). Compartmental dopamine comes from the **real** DAN→MBON wiring.
- **DYNAMICS are a biologically-motivated MODEL**, **not fit to any biological learning
  recording.** The local rule is the PL02 `MagnitudeDependentSynapse` (reused read-only). This is
  **modelled learning on real structure** → `e3_biological = not_evaluable` (no biological fly-
  learning trace to validate against). **No human→fly parameter transfer.**
- Dopamine is a **gating** third factor, **not** universal positive reward; **reward does NOT
  strengthen every synapse** (the bidirectional rule depresses some and potentiates others under
  the *same* dopamine). Negatives + cross-seed 95% CIs preserved (3 seeds).

## 1. Learning mechanism = the circuit's own LOCAL rule (no backprop)
Plastic quantity: a per-synapse **gain** `g` on the baseline KC→MBON efficacy `w0`
(`efficacy = g·w0`, naive `g=1`, `g∈[0,2]`). Learning is the PL02 bidirectional rule
`Δg_ij = η·a_pre_i·d_j·rec_j·[s⁺(g_max−g) − s⁻(g−g_min)]`, sign `s` set per-synapse by a **local**
presynaptic-response (Ca) proxy (strong bouton → depress, weak → potentiate). Every update is an
outer product of **synapse-local** vectors — there is no global error signal.

**Protocol.** Each odor presentation = `ODOR_STEPS=6` odor-only steps (build the local
eligibility + Ca proxy; DA-gated rules make **no** change here) then `PAIR_STEPS=1` reinforced
step (DA on). This **odor→DA** order is the one PL02 showed produces plasticity (eligibility
bridges odor to the later dopamine). The fast within-presentation traces are **cleared between
odor presentations** (gain `g` untouched) so one odor's eligibility cannot bleed into another
odor's dopamine window — essential for locality. `CS+` paired with compartmental PPL101
dopamine; `CS−` unpaired (DA=0). 12 trials. KC codes are the sparse spiking codes from the PL01
compartment through the real PN→KC wiring (binary membership; KC→MBON plasticity is feed-forward
so the KC code does not change during learning, computed once per odor).

**No-backprop verification — PASS on all 3 seeds** (`no_backprop_verification`):
locality (silencing one KC leaves its **entire** synapse row at baseline; max change on any
CS+-inactive KC = **0.0**); DA-gating (CS+-alone changes nothing); the plasticity state is pure
numpy (no autograd graph); the spiking circuit runs inference-only (`requires_grad=False`). The
gain `g` changes **only** via `rule.step` — no optimizer, no `backward()`.

## 2. Offline inference vs in-circuit learning (§8 — kept SEPARATE)
| OFFLINE-inferred / calibrated (set ONCE, frozen) | IN-CIRCUIT learning (the running rule) |
|---|---|
| APL gain `k_apl=0.02`, `pn_kc_scale=2.0` — calibrated in **PL01** to the biological KC-sparseness band | per-synapse gain `g`, updated by local activity + dopamine |
| plasticity `τ`/`θ` defaults; shared per-step `η=0.02` (graded regime; reported, not fit to data) | `g` changes **only** through `rule.step` |
| retention `τ_recover=60` (a *separate* consolidation model, §4) | — |

The circuit learns **through its own local rule**, not through an offline optimizer. The offline
step only sets biologically-plausible initial parameters.

## 3. Results — acquisition, specificity, generalization (mean ± 95% CI, 3 seeds)
Readout = mean **MBON-γ1pedc** response (`g·w0`); confirmed through-circuit with a **spiking**
readout (rebuild the compartment with the learned gain, re-run the odor raster). The `fixed`
(no-plasticity) rule shows **exactly 0** change on every measure → a correct-stationary model is
cleanly separable from a learning one (score before **and** after).

| rule | CS+ Δ (rate) | CS+ Δ (spiking) | CS− Δ | novel Δ | CS+/CS− spec. | gen. frac | sign-split (↑/↓) |
|---|---:|---:|---:|---:|---:|---:|---|
| **fixed** | 0% | 0% | 0% | 0% | — | — | 0/0 |
| **three_factor** (uni) | **−70.5 ± 0.1%** | −50.9 ± 4.9% | −9.1 ± 6.6% | −37 ± 13% | 9.7× | 0.52 | **0 / 565** (depression-only) |
| **magnitude_dependent** (bi) | **−7.3 ± 4.7%** | −8.3 ± 4.5% | −1.7 ± 1.1% | partial* | 6.4× | 0.28* | **465 / 100** (bidirectional) |

- **Acquisition:** both rules acquire a CS+ depression — the MBON-γ1pedc output **falls**, the
  correct direction for aversive (PPL101) conditioning at this compartment (reducing MVP2 output
  disinhibits approach). The spiking through-circuit readout confirms the direction and
  magnitude, so the effect is not an artefact of the rate approximation.
- **Specificity:** CS+ changes ≫ CS− (unpaired). The CS− change is small and **overlap-driven**
  (largest at seed 1, where CS+/CS− KC Jaccard = 0.135) — an honest, structure-dependent
  generalization, not a plasticity leak (inactive-KC change = 0).
- **Generalization (held-out):** a **novel** odor (never trained) overlapping CS+ in KC space
  (Jaccard ≈ 0.28–0.44) inherits part of the CS+ change, **in proportion to KC-code overlap** —
  as in the fly. *For the bidirectional rule the *net readout* change is small and self-limiting,
  so the readout-level generalization fraction is noisy across seeds (one seed flips sign); the
  **weight-level** trace is clean and CS+-localized.*
- **Memory trace = the KC→MBON weight change**, confined to CS+-active KCs onto the γ1pedc MBONs
  (change on all other KCs = exactly 0). **Reward ≠ strengthen-all:** under the *same* PPL101
  dopamine the bidirectional rule **depresses ~100** (strong boutons) and **potentiates ~465**
  (weak boutons) — the Davidson sign-split, which the unidirectional rule cannot produce.

## 4. Retention / forgetting
The local rule has **no intrinsic decay term** → with no further input the memory is held
**indefinitely** (`retention_no_decay_local_rule`: 100% retained at every delay — an honest
negative; the rule as written does not spontaneously forget). A graded forgetting curve requires
a **separate** passive-recovery/consolidation model `g(t)=g_naive+(g_trained−g_naive)·e^(−t/τ)`
(same form FLY16 used; `τ_recover=60` a free offline param, **not** part of the local rule). With
it, CS+ memory retained = **100 → 78 → 61 → 37 → 14 → 2%** over delays 0–240 — a graded
forgetting curve. Both are reported so the distinction (emergent vs added mechanism) is explicit.

## 5. Extinction & reversal
- **Extinction (CS+ unpaired after acquisition): does NOT occur — honest negative.** CS+-alone
  drives **0%** readout change (`max_abs_gain_change = 0`) for the DA-gated rules. Fly extinction
  is an **active** process driven by a reward-omission / opposing DAN (Felsenberg 2018); the
  extracted γ1pedc inputs contain only PPL101 (aversive), so a single-compartment DA-gated rule
  has no opposing teaching signal and cannot extinguish by CS-exposure alone. This is a concrete,
  falsifiable statement about what the circuit *as extracted* can and cannot do.
- **Reversal (contingencies swapped — CS− now paired, CS+ now unpaired):** the circuit **writes a
  new association onto the CS− KCs** (three_factor CS− −70%, magnitude CS− −4.3%), while the CS+
  memory is **frozen** by the DA-gate (now unpaired → no change, same limitation as extinction;
  behavioural CS+ weakening would need the passive-decay model or an opposing DAN). Ties to
  Handler 2019 contingency reversal: the circuit re-learns the new contingency but does not
  spontaneously unlearn the old one without a decay/opposition mechanism.

## 6. Bidirectional vs unidirectional contrast — honest verdict at THIS compartment
Both rules reproduce the **qualitative** hallmarks (acquisition, CS+≫CS− specificity, overlap-
graded generalization, localized trace, re-learning under reversal). The **meaningful
differences** are:
1. **Sign structure (decisive):** unidirectional depresses **all** CS+ synapses; the
   bidirectional rule produces **both** signs under the *same* dopamine (Davidson strong-depress /
   weak-potentiate) — only the bidirectional rule satisfies "reward ≠ strengthen-all" at the
   synapse level.
2. **Net readout magnitude & stability:** depression-only yields a **large, near-saturating** net
   drop (−70%, tight across seeds); the bidirectional rule is **self-limiting** — potentiation of
   weak boutons partly offsets depression of strong ones → a **small, graded** net change
   (−7%). At the γ1pedc readout, **depression-only is "sufficient" to produce a strong, robust
   conditioned signal**, whereas the bidirectional rule's net effect is smaller and noisier.
3. **Honest upshot:** the bidirectional rule changes the **synaptic-level** behavior meaningfully
   (and is the one consistent with the Davidson bouton dissociation), but at this single aversive
   compartment it does **not** give a cleaner *behavioural readout* than depression-only — if
   anything the net conditioned signal is weaker. Which rule is biologically correct is **not**
   decided here (that needs PL03 held-out bouton-level data); PL04 shows both are *computationally*
   capable of learning+retention on the real structure.

## 7. §16 status report
1. **Biological experiment** — aversive odor conditioning at MB compartment γ1pedc (PPL101 →
   MBON-γ1pedc/MVP2); rule forms motivated by Davidson 2023 / Stahl 2022 / Handler 2019. 2. **Raw
   vs summaries** — **neither**; nothing is fit to biological data here (fitting is PL03). 3.
   **Neurons/synapses** — KC/MBON/DAN/PN of γ1pedc in FlyWire/Shiu 630; plastic sites = the 4214
   KC→MBON contacts. 4. **Local rule** — magnitude-dependent bidirectional three-factor
   (`Δg=η·e·M` family), contrasted with unidirectional three-factor + fixed. 5. **↑/↓/unchanged**
   — CS+-active KCs onto γ1pedc MBONs change (bi: ~465↑ weak boutons, ~100↓ strong boutons; uni:
   ~565↓ all); every other synapse **exactly unchanged**. 6. **Unseen conditions** — generalizes
   to a **held-out** novel odor in proportion to KC overlap; predicting *biological* unseen
   conditions is PL03. 7. **Retains?** — yes, indefinitely with no decay (honest negative: no
   intrinsic forgetting); graded forgetting only under a separate recovery model. 8. **Necessary
   vs uncertain** — dopamine-gating is necessary (verified); bidirectionality is *representable
   and biologically motivated* but **not shown necessary** for behavioural learning at γ1pedc
   (depression-only suffices) — PL05 ablations. 9. **vs simpler algorithms** — the `fixed`
   (stationary) and unidirectional (FLY16) rules are run as explicit baselines. 10. **Falsifier**
   — PL03: if Davidson strong-depress/weak-potentiate does **not** hold in held-out bouton-level
   data, the bidirectional rule is falsified; and if depression-only matches the biological
   conditioned-response as well as the bidirectional rule, bidirectionality is not required at
   this compartment.

## Reproduce
```bash
.venv/bin/python experiments/EXP-PL04/run_pl04.py
.venv/bin/python -m pytest tests/test_pl04.py -q
```
Runner: `experiments/EXP-PL04/run_pl04.py` · results: `experiments/EXP-PL04/results_pl04.json` ·
tests: `tests/test_pl04.py`. Reuses (read-only) `experiments/EXP-PL01/baseline.py`,
`projectv/circuits/plastic_synapse.py`, `experiments/EXP-FLY21/torch_adex.py`. Runtime ≈ 91 s on
CPU (`torch.set_num_threads(1)`), 3 seeds.

*\*Numbers with ± are mean ± 95% CI across 3 seeds; see `results_pl04.json` `cross_seed_summary`
and `per_seed`. The bidirectional generalization fraction is reported per-seed (0.75, −0.53,
0.61) rather than as a mean because the small net readout change makes it noisy — the per-seed
negatives are preserved, not averaged away.*
