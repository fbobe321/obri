# OBRI — Biological Measurement-Design Feasibility Assessment (2026-11-19)

**Owner directive:** identify the smallest practical combination of ORTHOGONAL biological measurements that can
distinguish synaptic mechanisms left degenerate by mean-response AND variance-only analysis. Prioritize
orthogonal measurements/interventions over more MPFA refinements. Evaluate for parameter / functional / adaptive
fidelity, feasibility, uncertainty calibration. Separate DEMONSTRATED from PROPOSED; identify existing datasets.
Return the highest-value feasible experiment + GO/MODIFY/NO-GO before substantial compute. **Bounded assessment —
no heavy compute launched.**

## The transition (why this matters)
OBRI moves from "can we build a model of a synapse?" to **"what must we MEASURE from a living brain to
reconstruct a system that continues BEHAVING and LEARNING like that particular brain?"** The SYNPHYS01→SYNSNN03
arc showed we can reproduce and checkpoint synaptic *behavior*, but recovering the true internal *parameters*
from feasible measurements is degenerate and the variance route is fragile/overconfident. So the question is no
longer modeling — it is measurement design.

## The three fidelities (the central framework)
| Fidelity | Question | What the arc shows |
|---|---|---|
| **Parameter** | Did we recover the ACTUAL biological parameters (n, Pr, taus, …)? | HARD: n×Pr degenerate (SYNSNN01); variance-recovery fragile/overconfident under realistic departures (SYNSNN03). |
| **Functional** | Does the reconstruction BEHAVE like the original across relevant conditions? | Achievable WITHOUT parameter fidelity — degenerate configs are functionally equivalent by construction at baseline. |
| **Adaptive** | Does it keep LEARNING / changing like the original? | **OPEN and pivotal:** plasticity rules depend on the hidden params (release dynamics, Ca, Pr), so configs identical *initially* may DIVERGE during learning — adaptive fidelity may require parameter fidelity where functional fidelity does not. |

**The crux for Project V / nondestructive mind uploading:** we may not need exact microscopic parameter recovery
*if* functionally-equivalent models stay equivalent under stimulation, plasticity, and learning. But if different
hidden parameters produce identical initial behavior yet **diverge during learning**, then faithful reconstruction
of *that particular brain* requires measuring whatever governs that divergence — even though it is invisible in
initial function. **This is the first thing to establish.**

## Measurement-design matrix (orthogonal measurements vs mean+variance)
The key change the owner mandates: test COMBINATIONS of INDEPENDENT measurements, not more statistics from one
recording. Each orthogonal measurement pins different physics; the right *combination* can break what any one
cannot. [External DEMONSTRATED-vs-PROPOSED + accessible-dataset column pending the verified evidence search →
`MEASUREMENT_DESIGN_EVIDENCE.md`.]

| Measurement / intervention | Independent parameter it pins | Orthogonal to | In Allen SynPhys? |
|---|---|---|---|
| Mean STP (amplitude, PPR) | product n·Pr·q only | — | yes (50 Hz summary) — **degenerate** |
| Trial-to-trial variance / MPFA (single condition) | n, Pr (fragile; SYNSNN03) | mean | yes (`variability_*`) — **fragile** |
| **MPFA across [Ca²⁺]/Pr states (variance-mean parabola)** | n vs Pr separated (within-synapse) | single-condition variance | **partial — [Ca²⁺] varies only BETWEEN synapses (1.3 vs 2 mM), not within**; within-synapse Ca sweep NOT in this tier |
| **Multiple stimulation frequencies / recovery intervals** | depression/facilitation time constants | single-frequency STP | **NO — multi-freq metadata empty in summary tier** (full tier/raw only) |
| **Direct optical quantal analysis (iGluSnFR / single-vesicle)** | Pr and release-site number DIRECTLY (model-independent) | all electrical | **NO — different technique/dataset** |
| **Pharmacological dissection** (e.g. MK-801 use-dependence, desensitization) | Pr / component isolation | variance | **NO — only ACSF [Ca]/[Mg] present** |
| **Direct presynaptic ephys / Ca imaging** (calyx-style) | release machinery directly | all postsynaptic | **NO — accessible only in special preparations** |

**Reading of the matrix (honest), with the verified evidence (`MEASUREMENT_DESIGN_EVIDENCE.md`, 088f163; 25 DOIs
+ datasets verified; director re-verified the load-bearing ones):**
- **Direct optical quantal analysis (iGluSnFR) — DEMONSTRATED + ACCESSIBLE and the key lever.** It observes
  glutamate release *directly* → Pr + release-site number via a channel that does **not** rely on the
  binomial-variance inference, giving MORE-INDEPENDENT information about release. **CORRECTION (owner, carried to
  the Dürst experiment): optical quantal analysis is NOT automatically immune to measurement noise, detection
  thresholds, or model assumptions** — iGluSnFR has its own sensor kinetics, saturation, SNR, and spot-detection
  limits, and quantifying release from fluorescence still involves modeling choices. It reduces dependence on the
  *electrical* binomial-variance assumptions that failed in SYNSNN03; it does not eliminate assumptions. Open dataset: **Dürst 2022, *Nat Commun* (`10.1038/s41467-022-33565-6`); Zenodo
  `10.5281/zenodo.6997651`, CC-BY-4.0** — which pairs **optical quantal analysis + a [Ca²⁺] sweep (1 vs 4 mM) on
  the SAME imaged Schaffer-collateral synapses** (orthogonal classes #1 and #2 co-registered — the closest open
  match to the ideal). **Caveat: figure-level Source Data (xlsx/pdf), not raw imaging** → supports *re-analysis*
  of the published quantal/Ca results, not reconstruction from raw.
- **Multi-frequency STP — DEMONSTRATED + ACCESSIBLE at scale** (Allen SynPhys, full tier) but only partially
  orthogonal (shares the postsynaptic recording's noise with the variance estimate).
- **MK-801 use-dependent block (#4)** and **presynaptic patch/capacitance (#5, calyx gold-standard)** are
  DEMONSTRATED but **TECHNIQUE-ONLY (no reusable open data)**; #5 is giant-synapse-restricted (anchor, not scalable).
- **Honest gaps:** DANDI has ~zero single-synapse quantal/presynaptic data; every accessible dataset is mammalian
  **slice**, none a whole nervous system, none behaviour-paired; no open dataset pairs the two *most* independent
  channels (direct optical + presynaptic-patch truth) on the same synapses.
- **Directly-relevant theory (verified):** Gontier & Pfister 2020, *Identifiability of a Binomial Synapse*
  (`10.3389/fncom.2020.558477`) — OBRI's SYNSNN01–03 identifiability/degeneracy findings are consistent with and
  extend this established result.

**Conclusion:** a genuinely identifying measurement set requires a **MORE-INDEPENDENT release channel (optical
quantal analysis), not just more electrical statistics** — while recognizing optical measurement carries its own
noise/threshold/model assumptions (to be characterized, not assumed away). One open CC-BY dataset (Dürst 2022)
already co-registers optical quantal + Ca-sweep on the same synapses (re-analysis grade).

## Candidate highest-value experiments (ranked, feasibility-gated)
1. **(RECOMMEND — GO candidate) ADAPTIVE-FIDELITY DIVERGENCE TEST (in-silico, bounded, NO new data).** Take the
   degenerate synaptic configs (same initial functional behavior, different hidden n×Pr — from SYNSNN02/03),
   apply biologically-grounded PLASTICITY (release/Ca-dependent short- + long-term rules), and test whether they
   DIVERGE under learning. Establishes the pivotal three-fidelity question: does functional equivalence imply
   adaptive equivalence? Outcomes both valuable: (a) DIVERGE → functional ≠ adaptive fidelity → parameter
   recovery matters → identify WHICH measurement predicts divergence (feeds measurement design); (b) STAY
   EQUIVALENT → exact microscopic recovery may be unnecessary for functional emulation (profound for Project V).
   **Must carry SYNSNN03's lesson:** test across SEVERAL published plasticity rules (divergence must not be an
   artifact of one rule) and report calibration/uncertainty, with adversarial review on model-dependence.
2. **(MODIFY — now well-specified) Direct-channel combination-identifiability analysis.** In-silico: does adding
   a **direct optical-quantal Pr channel** (model-independent, immune to MPFA's failure modes) to mean+variance
   genuinely identify n/Pr with CALIBRATED CIs under the realistic departures where variance-alone was
   confidently wrong (SYNSNN03)? Grounded by the **Dürst 2022 CC-BY re-analysis dataset** (optical quantal +
   Ca-sweep, same synapses) for a bounded empirical check. This is the concrete answer to "smallest combination
   of orthogonal measurements" — but it is contingent on #1 showing the degeneracy MATTERS (if functional ≡
   adaptive fidelity, breaking the degeneracy is unnecessary).
3. **(NO-GO for now) More single-condition MPFA refinement** — diminishing returns per owner; SYNSNN03 closed it.

## GO / MODIFY / NO-GO (FINAL — evidence integrated)
- **GO — Adaptive-Fidelity Divergence Test (#1).** Highest-value feasible experiment. **Required measurements:
  NONE new** (reuses the degenerate-config machinery + published plasticity rules). Bounded, in-silico. It is the
  LOGICALLY PRIOR question: it establishes *whether the n×Pr degeneracy even matters* for keeping a reconstruction
  learning like the original — if degenerate configs do NOT diverge under learning, breaking the degeneracy (and
  much of the measurement-design effort) is unnecessary; if they DO, parameter fidelity becomes essential and we
  learn which measurement predicts the divergence. Carry SYNSNN03's lesson: test across SEVERAL published
  plasticity rules + report calibration + adversarial review on model-dependence. Clean both-yes on the dual
  criterion.
- **MODIFY — Direct-channel combination-identifiability (#2), CONTINGENT on #1.** Run only if #1 shows the
  degeneracy matters. Required measurement: a **direct optical-quantal Pr channel** (the one lever immune to
  SYNSNN03's failures); grounding dataset = **Dürst 2022 Zenodo CC-BY (re-analysis grade)**. Well-specified now.
- **NO-GO — more single-condition MPFA/variance refinement.** Diminishing returns; SYNSNN03 closed it.

**Highest-value feasible experiment = #1 (adaptive-fidelity divergence), measurements required = none new.**

_Honesty: all candidates are in-silico identifiability/behavior studies, not claims about real synapses. Neuralink
relevance (which record/stimulate protocols expose hidden parameters) stays a SECONDARY criterion + hypothesis.
No publication/outreach without owner approval._
