# Neuron Mechanism Inventory — a single human cortical neuron

**Document type:** Scientific reference / structured synthesis · **Track:** B (Cellular fidelity) · **Supports:** G-N1 (Mechanistically Faithful Human Neuron)
**Created:** 2026-11-05 · **Author:** OBRI (Project V) (drafted with Claude Opus 4.8)
**Status:** working reference, not a validated result. No simulations were run to produce this document.

---

## 0. Purpose and how to read this

This is an inventory of the biological mechanisms that make a single human cortical
neuron behave the way it does, mapped against two questions the G-N1 spec forces us
to keep separate:

1. **How well is the mechanism understood — in *human* neurons specifically?**
   Most mechanistic neuroscience is rodent (mouse/rat) or non-mammalian (squid axon,
   *Aplysia*). Where only cross-species data exist, the human-specific certainty is
   **downgraded**, exactly as the G-N1 risk register demands ("Cross-species priors
   smuggled in as human fact → tagged `inferred`, never `measured`").
2. **Is the mechanism *necessary to simulate explicitly* yet?** Per the G-N1
   **complexity-ladder principle** (§2.3, §8): add a mechanism only when a *held-out
   biological prediction failure* demands it. Everything else is abstracted or lumped
   until proven necessary.

### Two vocabularies, used deliberately

**Classification of understanding** (this document's own three-tier scale, applied to
*human* neurons):

- **Experimentally established** — mechanism exists, is quantified, and human-specific
  parameters are directly measured or robustly transferable.
- **Partially characterized** — mechanism is qualitatively understood and quantified in
  rodent, but human parameters are sparse, indirect, or contested.
- **Insufficiently understood** — either the mechanism's quantitative role is genuinely
  open, or human data are effectively absent and the rodent→human transfer is unsafe.

**Evidence provenance** (the project's `uncertainty/ledger.py` vocabulary — what *kind of
knowing* backs a parameter we would feed a model):

| Ledger level | Meaning here |
|---|---|
| `MEASURED` | Directly observed in a human neuron (patch-clamp, human-tissue imaging) |
| `INFERRED` | Predicted from data by a model, OR transferred from rodent / published kinetics (ModelDB, Channelpedia). **Cross-species priors live here.** |
| `SIMULATED` | Produced by our own model dynamics |
| `HYPOTHETICAL` | Placeholder / assumed; no observation or model behind it |

The honest default for almost every *human* channel kinetic is `INFERRED`, because the
kinetics come from rodent or expression-system recordings. Human patch-clamp gives us
`MEASURED` **emergent** properties (Rin, τ_m, AP waveform, f–I) far more readily than
`MEASURED` **microscopic** parameters (per-channel densities, gating rates).

### "Necessary to simulate explicitly?" — the ladder legend

- **Core (G-N1.2 electrical)** — plausibly required for correct spiking from day one.
- **Lump/abstract** — fold into a reduced term (a conductance, a time constant, a scalar
  pool) until a held-out failure forces explicit treatment.
- **Defer (sub-gate)** — out of scope for the electrical core; belongs to G-N1.3
  (chemistry), G-N1.4 (plasticity), or G-N1.5 (maintenance).

---

## 1. Membrane & passive properties (L1)

Functional role: set the substrate on which everything electrical happens — how charge
spreads, how fast the membrane responds, how dendrites compartmentalize signals.

| Mechanism | Functional role (1 line) | Human classification | Typical modeling approach + tooling | Necessary to simulate explicitly? |
|---|---|---|---|---|
| Specific membrane capacitance (Cm) | Charge storage per area; sets τ_m | Experimentally established. Human cortical Cm long assumed ~1 µF/cm²; **contested** — some human-dendrite work argued lower, later studies (Beaulieu-Laroche 2018/2021) favor ~1 and attribute compartmentalization to size/channel density | Passive compartment parameter in NEURON/Arbor; fit per cell | **Core.** Non-negotiable. |
| Leak / resting conductance (g_leak, E_leak) | Sets resting potential and input resistance | Partially characterized in human (Rin measured; underlying leak channels — K2P, etc. — inferred) | Passive `pas` mechanism; fit to Rin/τ_m | **Core.** |
| Axial resistivity (Ra) | Intracellular current spread along cable | Partially characterized; rarely measured directly in human, fit/transferred | Cable equation parameter (NEURON) | **Core** (fit, low confidence OK). |
| Dendritic/axonal morphology (cable geometry) | Determines passive attenuation, compartmentalization, integration | Experimentally established structurally (human SWC reconstructions exist; NeuroMorpho, Allen). **Human-specific finding:** longer dendrites + lower channel density → *stronger* electrical compartmentalization than rodent | Multicompartment cable model from SWC; NEURON/Arbor/NeuroML2 | **Core.** Human morphology is a genuine human→rodent difference that affects function. |
| Myelin / nodal geometry (axon) | Saltatory conduction, conduction delay | Partially characterized in human | Explicit nodes/internodes, or lumped delay | **Lump** (delay) for a single cell; explicit only if axonal timing is a held-out target. |

Note: input resistance, membrane time constant, and sag are the **G-N1.1 exit metrics** —
they are `MEASURED` in human via Allen patch-clamp and are the first held-out targets.

---

## 2. Ion channels — voltage-gated dynamics (L2)

Functional role: generate and shape the action potential, set excitability, control
dendritic nonlinearities and rhythmic/adaptive behavior.

General evidence note: channel *existence and gating* is experimentally established
across mammals, but almost all **kinetic parameters** we would use are `INFERRED` for
human (from rodent, or from heterologous expression). Human patch-clamp constrains the
**emergent** behavior (AP shape, f–I, adaptation), which is what we actually fit/validate.

| Channel family | Functional role | Human classification | Modeling approach + tooling | Necessary to simulate explicitly? |
|---|---|---|---|---|
| **Na_v (transient, e.g. NaTa)** | AP upstroke | Partially characterized (kinetics rodent/expression; human AP waveform MEASURED) | Hodgkin-Huxley (HH) gates in NEURON; NeuroML/LEMS | **Core.** No AP without it. |
| **Na_v persistent (Nap)** | Subthreshold boost, persistent current, bistability | Partially characterized | HH in NEURON | **Core or near-core** — small but shapes threshold/subthreshold; include early. |
| **K_v delayed-rectifier (e.g. Kv3 / SKv3_1)** | AP repolarization; fast spiking | Partially characterized; Kv3 critical for fast-spiking interneurons | HH in NEURON | **Core.** |
| **K_v A-type (Kv4 / K_Tst, I_A)** | Transient K+, delays firing, dendritic signal control | Partially characterized | HH (inactivating) in NEURON | **Core for dendrites**, else lump early. |
| **K_v M-type (Kv7/KCNQ, I_M / "Im")** | Muscarinic-sensitive, spike-frequency **adaptation**, excitability control | Partially characterized | HH in NEURON (Hay "Im") | **Core** — adaptation is an explicit G-N1.2 held-out target. |
| **K_v slow/persistent (K_Pst)** | Slow repolarization component | Partially characterized | HH in NEURON | Include with K set. |
| **Ca_v high-voltage (HVA, L/N/P/Q)** | Ca influx, dendritic Ca spikes, triggers chemistry | Partially characterized (human dendritic Ca spikes MEASURED; per-subtype densities inferred) | HH + Ca accumulation in NEURON | **Core if dendritic Ca spikes are targeted;** otherwise defer to L3 coupling. |
| **Ca_v low-voltage (LVA / T-type, Ca_LVAst)** | Low-threshold Ca, burst/rebound, dendritic "hot zone" | Partially characterized | HH in NEURON | Core for L5 apical dendrite behavior; lump otherwise. |
| **HCN / I_h (Ih)** | Sag, resonance, dendritic normalization, resting V_m | Partially characterized → **human-specific result exists**: reduced dendritic HCN density vs rodent (Beaulieu-Laroche; human L5 resonance work). Sag is MEASURED in human | HH (single activation gate) in NEURON | **Core.** Sag is a G-N1.1/1.2 metric and is human-distinct. |
| **Ca-activated K — SK (SK_E2)** | Medium afterhyperpolarization, Ca-dependent adaptation | Partially characterized; couples to intracellular Ca | HH gated by [Ca] in NEURON | **Core-ish** — it is the bridge from Ca (L3) to adaptation; include as soon as adaptation fails without it. |
| **Ca-activated K — BK** | Fast AHP, AP repolarization (Ca+V dependent) | Partially characterized | HH (Ca+V) in NEURON | **Lump into K repolarization** until AP afterpotential is a held-out failure. |
| **Leak / K2P background** | Resting potential, input resistance | Partially characterized (see §1) | Passive conductance | **Core** (as leak). |

Grounding note: the widely used reference channel set is **Hay et al. 2011** (L5b
pyramidal, rat): NaTa_t, Nap_Et2, K_Pst, K_Tst, SKv3_1, SK_E2, Ca_HVA, Ca_LVAst, Im, Ih
+ CaDynamics_E2, with distance-dependent Ih and a distal Ca "hot zone". Treat these as an
`INFERRED` human prior (rat origin), optimizable with **BluePyOpt** against Allen human
sweeps — never as `MEASURED` human kinetics.

---

## 3. Action potential generation & axonal propagation (L2)

Functional role: convert graded input into the all-or-none spike and transmit it to the
synapse; set spike timing, threshold, backpropagation, and conduction delay.

| Mechanism | Functional role | Human classification | Modeling approach + tooling | Necessary to simulate explicitly? |
|---|---|---|---|---|
| AP initiation at axon initial segment (AIS) | Spike threshold & timing; high Na_v density zone | Partially characterized (AIS geometry/Na_v density human-inferred; AP onset MEASURED) | Dedicated AIS compartment, high g_Na, in NEURON | **Core** if threshold/timing is a target; else lump AIS into soma initially. |
| Backpropagating AP (bAP) | Carries spike into dendrites; plasticity coincidence signal | Partially characterized; human bAP MEASURED but attenuates more (compartmentalization) | Emergent from channel distribution in multicompartment model | **Core** once plasticity (L4) matters; emerges from channels + morphology. |
| Dendritic Ca spikes / plateau potentials | Nonlinear dendritic integration; coincidence detection | Partially characterized; human dendritic Ca spikes & NMDA spikes MEASURED, *less excitable* than rat | Ca_v + NMDA in dendritic compartments, NEURON | **Defer/selective** — include when dendritic nonlinearity is a held-out target. |
| Axonal propagation & conduction delay | Spike transmission, timing between cells | Partially characterized in human | Explicit axon cable, or lumped conduction delay | **Lump (delay)** for single-cell gates. |
| Spike-frequency adaptation | Firing rate decays under sustained drive | Experimentally established as a phenomenon; **MEASURED in human f–I** — a direct G-N1.2 exit metric | Emergent from I_M, SK, Na_v slow inactivation | **Core** (as emergent behavior to reproduce, via the channels above). |

---

## 4. Neurotransmitter synthesis, packaging & release (L3)

Functional role: convert a presynaptic spike into a quantal, Ca-triggered chemical signal.

| Mechanism | Functional role | Human classification | Modeling approach + tooling | Necessary to simulate explicitly? |
|---|---|---|---|---|
| Glutamate synthesis / glutamate-glutamine cycle | Supplies excitatory transmitter | Partially characterized in human (biochemistry conserved; human-tissue quantitation sparse) | Lumped source term, or COPASI kinetics for the cycle | **Lump.** Treat transmitter as available; explicit metabolism only at L5. |
| GABA synthesis (GAD65/67) | Supplies inhibitory transmitter | Partially characterized | Lumped source term | **Lump.** |
| Vesicular loading (VGLUT / VGAT) | Packages transmitter into quantal vesicles | Partially characterized | Fixed quantal size assumption | **Lump** (quantal size as parameter). |
| Presynaptic Ca_v microdomain | Ca entry that triggers release | Partially characterized (rodent-dominated; nanodomain geometry inferred) | Deterministic Ca influx, or STEPS stochastic in nanodomain | **Lump → explicit at L3** when release probability / short-term dynamics fail. |
| Ca-triggered exocytosis (SNARE, synaptotagmin) | Converts Ca to vesicle fusion; sets release probability (Pr) | Partially characterized; **release machinery well studied biochemically (mostly non-human/rodent)**; human Pr indirectly inferred | Ca-dependent release model (e.g. allosteric/Hill), or stochastic vesicle pool | **Defer to L3.** Represent synapse as a conductance with a release probability initially. |
| Short-term plasticity (facilitation/depression, vesicle pools) | Dynamic Pr over a spike train | Partially characterized; **Tsodyks-Markram** standard; human STP data growing but sparse | Tsodyks-Markram phenomenological model | **Defer**, but it is a leading candidate for the first chemistry addition if spike-train transmission fails. |

Honesty flag: in the project ledger, `neurotransmitter` is **observation-sensitive** —
it may only be tagged `MEASURED` with a source. For a human single-neuron model, transmitter
identity is `INFERRED` from cell type unless a human recording/annotation backs it.

---

## 5. Receptors & postsynaptic currents (L3)

Functional role: convert released transmitter into postsynaptic current and Ca signal —
the input side of integration and the trigger for plasticity.

| Receptor | Functional role | Human classification | Modeling approach + tooling | Necessary to simulate explicitly? |
|---|---|---|---|---|
| AMPA | Fast excitatory current | Experimentally established mechanism; human kinetics largely inferred | Dual-exponential conductance (NEURON `Exp2Syn`) or kinetic scheme | **Core-for-synapse** (first postsynaptic current). |
| NMDA (+ Mg²⁺ block, Ca²⁺ permeability) | Voltage-dependent current; **coincidence detector; major synaptic Ca source → plasticity trigger** | Partially characterized; Mg-block & Ca-permeability established cross-species; human NMDA-spike behavior MEASURED | Voltage-dependent Mg-block conductance + fractional Ca current; NEURON | **Core-to-L3 bridge.** The Ca through NMDA is the primary plasticity signal — this is the single most load-bearing receptor for L4. |
| GABA-A | Fast inhibition (Cl⁻) | Experimentally established mechanism; human kinetics inferred | Exp2Syn with E_Cl reversal | **Core-for-synapse** (inhibition). |
| GABA-B (metabotropic) | Slow inhibition via G-protein/K channels | Partially characterized | Kinetic/second-messenger model, or lumped slow conductance | **Defer** unless slow IPSP matters. |
| mGluR (metabotropic glutamate) | Modulatory, IP3→Ca release, plasticity bias | Insufficiently understood quantitatively in human; roles diverse | Pathway kinetics (COPASI/BioNetGen) coupling to IP3/Ca | **Defer (L3/L4).** |

---

## 6. Intracellular Ca²⁺ handling (L3)

Functional role: Ca²⁺ is the master second messenger. Its *amplitude and time course in
microdomains* is what plasticity and many K channels read. Getting Ca right is the crux of
L3 and the prerequisite for L4.

| Mechanism | Functional role | Human classification | Modeling approach + tooling | Necessary to simulate explicitly? |
|---|---|---|---|---|
| Ca²⁺ influx (via Ca_v, NMDA) | Primary Ca source | Partially characterized (fluxes inferred; human Ca transients imaged) | Coupled to §2/§5 conductances | **Core-to-L3.** |
| Ca²⁺ buffering (calbindin, parvalbumin, calmodulin) | Shapes free-Ca transient; fast/slow buffers | Partially characterized; buffer identities/concentrations human-sparse, cell-type dependent | Buffered diffusion (NEURON RxD) or STEPS; lumped buffer in simple models | **Lump → explicit.** Start with a single effective buffer + decay; refine when Ca transients fail. |
| ER / IP3 receptor stores | Intracellular Ca release, regenerative Ca waves | Insufficiently understood in human (IP3R dynamics mostly non-human; human functional role debated) | Reaction-diffusion (STEPS/NEURON RxD); De Young-Keizer / Li-Rinzel IP3R kinetics | **Defer (L3+).** Backlog-relevant to V-021 (organelle significance). |
| Ryanodine receptor / CICR | Ca-induced Ca release | Insufficiently understood in human neurons specifically | Reaction-diffusion kinetics | **Defer (L3+).** V-021. |
| PMCA / NCX (plasma-membrane extrusion) | Removes Ca to restore baseline | Partially characterized (pump kinetics inferred) | Pump flux term (Michaelis-Menten) in RxD/STEPS | **Lump** into Ca decay initially; explicit if recovery kinetics fail. |
| SERCA (ER uptake) | Refills ER store | Partially characterized | MM pump term | **Defer with ER.** |
| Mitochondrial Ca uptake (MCU) | Buffers large Ca loads; couples Ca↔energy | Insufficiently understood functionally in human neurons | RxD/STEPS flux; couples to §9/§10 | **Defer (L3/L5).** V-021. |

Grounding note: the Hay reference uses a **lumped `CaDynamics_E2`** (single pool: influx
scaling + decay + fixed buffering). That is the complexity-ladder default — one effective
Ca pool — and is the right starting abstraction before any ER/RyR/mito machinery.

---

## 7. Intracellular signaling cascades (L3→L4)

Functional role: decode the Ca signal (and neuromodulators) into enzymatic activity that
sets synaptic weight change and modulates channels.

| Cascade | Functional role | Human classification | Modeling approach + tooling | Necessary to simulate explicitly? |
|---|---|---|---|---|
| CaMKII | High-Ca / LTP decoder; bistable "memory switch" candidate | Partially characterized mechanism (rich rodent/biochemical models); human quantitation sparse | ODE/mass-action kinetics (COPASI, BioNetGen); MOOSE | **Abstract first.** Collapse into a Ca-based plasticity rule (§8); explicit kinetics only if the rule fails to predict. |
| Calcineurin (PP2B) | Low-Ca / LTD decoder (phosphatase) | Partially characterized | COPASI/BioNetGen; MOOSE | **Abstract first** (the depression arm of the Ca rule). |
| PKA | Modulatory; cAMP pathway; gates plasticity, channel modulation | Partially characterized | Pathway kinetics (COPASI) | **Defer.** |
| PKC | Modulatory plasticity/excitability | Partially characterized | Pathway kinetics | **Defer.** |

Key judgment: the whole CaMKII/calcineurin network is, at the first gate, *implicitly
captured* by a calcium-control plasticity model (§8). Explicit pathway simulation (MOOSE /
COPASI / BioNetGen) is a later refinement justified only by held-out plasticity-prediction
failure — a direct application of the complexity ladder.

---

## 8. Synaptic plasticity (L4)

Functional role: activity-dependent change in synaptic strength — the substrate of
learning and the headline reason Track B exists beyond Track A's static weights.

| Mechanism / model | Functional role | Human classification | Modeling approach + tooling | Necessary to simulate explicitly? |
|---|---|---|---|---|
| Hebbian LTP / LTD | Strengthen/weaken on correlated activity | Partially characterized in human — **human synaptic plasticity data are scarce**; most LTP/LTD mechanism is rodent/hippocampal | Phenomenological weight update | **Defer to L4.** |
| STDP (spike-timing-dependent) | Weight change as function of pre/post timing | Partially characterized; **human STDP data very limited** — this is a known gap | Pair-based / triplet (Pfister-Gerstner) rules | **Defer to L4;** the STDP timing curve is the G-N1.4 held-out target. |
| **Calcium-control model (Graupner-Brunel 2012)** | Unifies STDP + rate + pattern dependence via a single Ca trace crossing θ_d / θ_p thresholds | Model well validated against **rodent** data; human application would be `INFERRED` | ODE on Ca trace + efficacy ρ with bistable dynamics; couples to §6 Ca | **Preferred first plasticity mechanism** when L4 opens — it rides on the Ca signal already built in L3, honoring the ladder (no explicit CaMKII needed initially). |
| Calcium-control (neocortex-tuned, Chindemi et al. 2022) | Calcium-based LTP/LTD fit to neocortical data | Rodent/neocortex; `INFERRED` for human | As above (Blue Brain lineage) | Alternative / successor to Graupner-Brunel for cortex. |
| Homeostatic / synaptic scaling | Multiplicative normalization keeping firing in range over hours/days | Insufficiently understood in human (slow, hard to measure; human data minimal) | Slow scalar scaling term; links to L5 | **Defer (L4/L5).** Important for *long-term stability* ("adaptation over time") but late on the ladder. |
| Metaplasticity (BCM sliding threshold) | History-dependent plasticity threshold | Insufficiently understood in human | Sliding-threshold term | **Defer.** |

Judgment: the complexity-ladder-correct path is **Ca-based plasticity (Graupner-Brunel),
reading the L3 Ca signal**, before any explicit signaling-cascade (§7) simulation.

---

## 9. Metabolism & energetics (L5)

Functional role: supply ATP for the ion pumps that make repeated spiking possible, and
constrain sustainable firing — the mechanism by which "adaptation over time" can be
energy-limited.

| Mechanism | Functional role | Human classification | Modeling approach + tooling | Necessary to simulate explicitly? |
|---|---|---|---|---|
| Na⁺/K⁺-ATPase pump load | Restores ion gradients after spikes; dominant ATP sink | Partially characterized (energy budgets — Attwell-Laughlin lineage — are mostly rodent/theoretical; human scaling inferred) | Pump current coupled to [Na]/[K]; ATP cost per ion | **Lump → explicit at L5.** A pump *current* belongs in L2 for gradient restoration; the *ATP accounting* is L5. |
| ATP budget / supply-demand | Caps sustainable activity | Partially characterized (theoretical budgets; little direct human) | Constraint model coupled to L2-L4 | **Defer (L5).** |
| Glucose / lactate (ANLS) | Substrate supply; astrocyte coupling | Insufficiently understood / contested (astrocyte-neuron lactate shuttle debated; human in vivo sparse) | Metabolic flux / compartment model | **Defer (L5);** requires glia, beyond a single neuron. |
| Oxidative phosphorylation (mito ATP) | Bulk ATP production | Partially characterized biochemically; neuron-specific human quantitation sparse | Mitochondrial ODE models; couples to §10 | **Defer (L5).** V-021. |

Grounding note: classic per-spike / housekeeping ATP budgets (ion pumping as the largest
term) are **rodent-derived theoretical estimates** — strong priors, but `INFERRED` for human.

---

## 10. Organelles & cellular maintenance (L5) — backlog V-021

Functional role (framing V-021, "functional significance of intracellular organelles"):
beyond housekeeping, do organelles *materially shape electrophysiology/plasticity on
timescales a model must represent* — or can they be omitted from a functional emulation?

| Organelle / process | Candidate functional significance | Human classification | Modeling approach + tooling | Necessary to simulate explicitly? |
|---|---|---|---|---|
| Mitochondria | ATP supply (§9) **and** Ca buffering (§6) + localization at synapses/AIS | Insufficiently understood *as a functional electrophysiological element* in human | Coupled Ca + ATP pools (STEPS/MOOSE/RxD) | **Defer (L5).** Strongest V-021 candidate for genuine functional significance (Ca + energy coupling). |
| Endoplasmic reticulum | Intracellular Ca store / Ca waves (§6); "neuron within a neuron" hypothesis | Insufficiently understood in human | Reaction-diffusion store (STEPS/RxD) | **Defer (L3/L5).** V-021. |
| Ribosomes / local protein synthesis | Supplies channels/receptors; **dendritic local translation implicated in late-LTP** | Insufficiently understood quantitatively in human | Slow production/turnover ODE feeding channel densities | **Defer (L5).** Couples to late-phase plasticity. |
| Protein turnover / degradation (UPS) | Receptor/channel removal; sets effective densities over time | Insufficiently understood in human | Turnover rate terms | **Defer (L5).** |
| Axonal transport | Delivers mito/vesicles/channels to distal sites | Insufficiently understood as a *dynamical* model element | Usually omitted / quasi-static | **Defer / likely omit** for a functional single-neuron emulation unless a distal-supply failure appears. |
| Autophagy | Quality control, organelle recycling | Insufficiently understood functionally for emulation | Omitted | **Likely omit** at emulation timescales. |

**V-021 working answer:** For the G-N1.2 electrical core, organelles are safely
**omitted** (or folded into a single Ca pool). Their defensible first functional claims are
**(1)** mitochondria/ER as Ca-handling elements (L3) and **(2)** mitochondria as the ATP
constraint on sustained firing (L5). Everything else (transport, autophagy, bulk protein
turnover) stays omitted until a *specific* held-out prediction failure — ideally a
long-timescale adaptation or metabolic-perturbation experiment — demands it. This is the
complexity ladder applied verbatim to V-021: organelles earn explicit representation only by
improving held-out biological prediction.

---

## 11. Cross-cutting honesty summary — where human data are scarce

| Theme | Human data status |
|---|---|
| Passive properties (Rin, τ_m, sag), AP waveform, f–I, adaptation | **MEASURED** in human (Allen patch-clamp, dendritic patch work). Strongest footing. |
| Human-specific *differences* | MEASURED/robust: stronger dendritic compartmentalization; reduced dendritic HCN density; less-excitable-but-present dendritic Ca & NMDA spikes (Beaulieu-Laroche, Gidon, Kalmbach). |
| Channel *kinetics & densities* | **INFERRED** (rodent/expression/Hay priors). Human microscopic parameters rarely measured directly. |
| Transmitter release, short-term plasticity, Pr | INFERRED; human slice data growing but sparse. |
| Intracellular Ca microdomains, ER/RyR/mito Ca | **Insufficiently understood** in human. |
| Signaling cascades (CaMKII etc.) quantitation | INFERRED from rodent/biochemistry; human-sparse. |
| **Synaptic plasticity (STDP, LTP/LTD) in human** | **Scarce — a major gap.** Mostly rodent hippocampus/neocortex; human induction data very limited. This is the riskiest cross-species transfer. |
| Energetics / metabolism | INFERRED theoretical budgets, rodent-derived. |

The recurring pattern: human neurons give us **emergent electrophysiology** (fittable,
validatable) far more readily than **microscopic mechanism**. The model should therefore fit
*microscopic* parameters (channel densities, pump rates, plasticity constants) to
*emergent* human measurements, logging those parameters as `INFERRED`/`SIMULATED`, never
`MEASURED`.

---

## 12. Minimal mechanistically-sufficient neuron — working hypothesis

Applying the complexity ladder: start with the smallest mechanism set that can plausibly
reproduce human emergent electrophysiology on held-out current injections, and add nothing
until a held-out failure forces it.

### G-N1.2 — the electrical core (include explicitly now)

- **L1:** multicompartment morphology from a human SWC; Cm, g_leak/E_leak, Ra fit to
  Rin/τ_m/sag (G-N1.1).
- **Channels (L2):** Na_v transient (+ small persistent Na); K_v delayed-rectifier (Kv3);
  K_v A-type; **K_v M-type (I_M)** for adaptation; **HCN/I_h** for sag/resonance (human-distinct);
  leak. Dendritic/AIS distributions as needed.
- **Ca coupling, minimal:** HVA (and LVA if targeting dendritic Ca) **Ca_v + one lumped Ca
  pool (Hay `CaDynamics_E2` style) + SK** — included only because **SK-mediated,
  Ca-dependent adaptation** is a plausible contributor to the G-N1.2 adaptation metric. If
  adaptation is reproduced by I_M + Na_v slow inactivation alone, the Ca pool + SK can be
  dropped back out. (This is the one judgment call where a sliver of "chemistry" may be
  needed in the electrical gate.)
- Parameters fit with **BluePyOpt** against Allen human sweeps in **NEURON/Arbor**;
  channels declared in **NeuroML2/LEMS**. All kinetics logged `INFERRED` (human emergent
  targets `MEASURED`).

### Defer to later sub-gates

- **G-N1.3 (chemistry):** explicit synapses (AMPA, **NMDA with Mg block + Ca permeability**,
  GABA-A), transmitter release with a release probability, richer Ca handling (explicit
  buffers, then ER/mito if needed) — NEURON RxD / STEPS.
- **G-N1.4 (plasticity):** **Graupner-Brunel calcium-control plasticity** riding the L3 Ca
  signal; STDP/frequency curves as held-out targets. Explicit CaMKII/calcineurin kinetics
  (MOOSE/COPASI) only if the Ca rule under-predicts.
- **G-N1.5 (maintenance):** Na/K-ATPase ATP accounting, mitochondrial Ca+energy coupling,
  homeostatic scaling, local protein turnover — introduced to explain long-timescale
  adaptation / metabolic-perturbation experiments (and to resolve V-021).

### Rationale (one paragraph)

The G-N1 success test is *held-out biological prediction*, not biological completeness, and
the risk register flags mechanism bloat and overfitting as primary failure modes. The cheapest
model that can be *falsified* against Allen human f–I / AP / adaptation data is an HH
multicompartment cell with a modest channel set dominated by Na_v, the K_v families, and the
human-distinct I_h — plus, provisionally, a single lumped Ca pool and SK because Ca-dependent
adaptation may be load-bearing for the one explicitly time-dependent G-N1.2 metric. Everything
chemical, plastic, and metabolic is deferred to its own sub-gate, each added **only** when a
held-out prediction the electrical core cannot make is put on the table. Crucially, we never
promote a cross-species prior to `MEASURED`: the human footing is the *emergent* behavior we
fit to and validate against, while the microscopic parameters that produce it remain honestly
`INFERRED` until a human measurement earns the upgrade.

---

## Sources (grounding, not a literature review)

- Hay et al. 2011, "Models of Neocortical Layer 5b Pyramidal Cells…" — [PLoS Comput Biol](https://journals.plos.org/ploscompbiol/article/file?id=10.1371%2Fjournal.pcbi.1002107&type=printable)
- Graupner & Brunel 2012, calcium-based plasticity model — [PNAS correction / PMC](https://pmc.ncbi.nlm.nih.gov/articles/PMC3535633/)
- Chindemi et al. 2022, calcium-based plasticity for neocortical LTP/LTD — [Nat Commun](https://www.nature.com/articles/s41467-022-30214-w)
- Beaulieu-Laroche et al. 2018, enhanced dendritic compartmentalization in human cortical neurons — [Cell](https://www.cell.com/cell/fulltext/S0092-8674(18)31106-1)
- Beaulieu-Laroche et al. 2021, signature morpho-electric/dendritic properties of human L5 pyramidal neurons — [Neuron](https://www.cell.com/neuron/fulltext/S0896-6273(21)00627-9)
- "Are Human Dendrites Different?" review — [PMC](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC7903140/)
- Human L5 HCN/I_h spiking-frequency preference — [eNeuro 2023](https://www.eneuro.org/content/10/8/ENEURO.0215-23.2023)
- Datasets/tooling referenced in G-N1 spec: Allen Cell Types Database, NeuroMorpho.org, ModelDB, Channelpedia, EBRAINS; tooling NEURON, Arbor, NeuroML2/LEMS, STEPS, MOOSE, COPASI, BioNetGen, BluePyOpt, Human Neocortical Neurosolver.
