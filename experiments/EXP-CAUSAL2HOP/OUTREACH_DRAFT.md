# Causal Two-Hop — Outreach Draft for OWNER REVIEW

> # ⛔ DRAFT — DO-NOT-SEND — OWNER-APPROVAL-REQUIRED ⛔
> OBRI has composed this at the owner's explicit request (OBRI Director Decision 2026-11-23, "Transition to
> Biological Collaboration"). **No external communication is authorized until the owner approves the specific
> message AND recipient.** OBRI has no send capability and has contacted no one. The owner reviews, edits, confirms
> the recipient, and sends (or declines) — this file is a draft for that review only.

**Backing artifacts (all committed, reproducible):** `PROPOSAL_v4.md` (27 pre-registered model-independent motifs),
`FINAL_REVIEW.md` (independent pre-outreach review = PREDICTIONS SURVIVE-WITH-CORRECTIONS, corrections applied),
`CREAMER_LDS_PREDICTIONS.md`, `COLLABORATION_PACKAGE_DRAFT.md §7` (the finalized request),
`docs/ri/B1_DISCRIMINATING_MEASUREMENT_VERIFICATION.md` (feasibility).

---

## 1. Recipient information (owner to CONFIRM before any send)
- **Lab:** the whole-brain single-neuron optogenetics + GCaMP + NeuroPAL C. elegans platform — **Andrew Leifer lab (Princeton)**; the demonstrated capability is Randi, Sharma, Dvali & Leifer, *Nature* 2023 (10.1038/s41586-023-06683-4; data DANDI:001075).
- **⚠️ Owner must independently confirm:** the correct current recipient (PI vs lead author Francesco Randi), current affiliations/email, and that contact is appropriate. OBRI provides only the public method lineage; inclusion implies no relationship or endorsement. No email address is recorded here.

## 2. THE EXACT DRAFT MESSAGE (for owner review/editing — not sent)

> **Subject:** A pre-registered causal experiment to discriminate competing models of *C. elegans* signal propagation
>
> Dear Dr. Leifer,
>
> I'm writing to propose a specific, pre-registered experiment that your whole-brain optogenetic platform appears
> uniquely positioned to perform — and to be transparent up front about exactly what it would, and would not,
> resolve.
>
> **The problem.** We have built several independently-grounded computational models of the same *C. elegans*
> signal-propagation circuitry: a functional-connectivity "twin" fit to and held-out-validated on your whole-brain
> stimulation atlas (Randi et al. 2023 / DANDI:001075), alongside connectome-constrained dynamical models (a
> faithfully reproduced Creamer-style latent linear dynamical system, and a parameter-free structural path
> operator). On the stratum that matters most for reconstruction — polysynaptic, two-or-more-hop responses — these
> models make qualitatively different predictions, yet every existing open measurement is consistent with all of
> them. The public data cannot separate them because it contains single-neuron stimulation but no silencing of the
> intermediate neuron: a measured A→C response cannot be decomposed into a direct/diffuse effect versus propagation
> through the wired path A→B→C.
>
> **What we have shown, and its limits.** Our functional twin reproducibly beats a stimulus-only baseline on
> held-out neuron identities, but the advantage is concentrated at the first synaptic hop and does not demonstrably
> extend to polysynaptic propagation. We reproduce the published connectome-constrained models accurately — but
> accurate reproduction is not biological correctness, and on most relay motifs our twin and the dynamical model in
> fact agree. In short, we have competing, defensible models and, with existing data, no way to tell which better
> reflects the biology. We are explicitly **not** claiming a whole-brain reconstruction or emulation; if anything we
> have mapped precisely where our models are underdetermined by the available measurements.
>
> **What we propose.** A targeted causal two-hop dissection: while stimulating neuron A, selectively silence the
> connectome-wired intermediate B and read the response at C, across 27 pre-registered connectome-relay motifs. A
> large silencing effect would falsify the first-hop-only twin and support connectome propagation; a null result
> would fail to falsify it — either outcome is informative. We bring the pre-registration, the per-motif predictions
> from each model, a power analysis (≈8–10 animals × ≈6 motifs suffices), and an analysis pipeline ready to run as
> soon as data exist. The single capability this adds to your demonstrated rig is targeted single-neuron
> *inhibitory* silencing; to avoid the chloride-reversal sign ambiguity we would suggest a K⁺-selective
> channelrhodopsin (WiChR/KCR), gated behind a short silencing-efficacy-and-sign pilot.
>
> We are not asking for data or for funding. We are proposing a concrete experiment, bringing the models and the
> analysis, and asking whether testing these competing predictions is of interest to you. I would gladly share the
> full pre-registration and prediction set for your scrutiny.
>
> With appreciation for your work,
> [OWNER NAME / Project V]

## 3. Experimental summary (one paragraph, for the owner / an attachment)
Silence the connectome-wired intermediate **B** (single-neuron K⁺-selective inhibitory opsin, e.g. WiChR/KCR) while
2-photon-stimulating **A**, and read **C** via whole-brain GCaMP + NeuroPAL identity, across **27 pre-registered
model-independent relay motifs** (A→B→C wired, A→C not monosynaptic). Four interleaved within-animal conditions per
motif (stim A / stim A + silence B / silence B only / sham), **≈8–10 animals**, with a **hard pre-condition**: a
silencing-efficacy + sign pilot (B's own GCaMP must drop; sign confirmed). Endpoint = fractional silencing effect
f = ΔC/R, sign-aware, animal-clustered. **f≈1 falsifies the first-hop-only twin; f≈0 fails to falsify.** OBRI
supplies the frozen pre-registration, four-model predictions + code, power/MDE, and the analysis pipeline.

## 4. Honesty guardrails — what the message does NOT claim (verified against the text)
- ❌ Does not claim whole-brain emulation, reconstruction, or "faithful digital worm."
- ❌ Does not claim the models are correct — states they are competing + underdetermined, and that reproduction ≠ correctness.
- ❌ Does not oversell the discrimination — states it is a twin-FALSIFICATION test, that twin & LDS largely agree, and that a null is a valid outcome.
- ❌ Does not request data or funding — proposes a concrete experiment and offers OBRI's models + analysis.
- ✅ Discloses the first-hop-only limitation, the preprint status of the dynamical models (named in the full package), and the silencing-integration/pilot risk.
- ✅ Leads with the scientific problem; recipient confirmation left to the owner.

## 5. Coordination note (B1 + Track G = one effort)
Per the owner directive, Track G (this concrete proposal) and B1 (the measurement-acquisition program) are a
**single coordinated effort**: the causal two-hop dissection **is** the minimal B1 acquisition that distinguishes the
competing reconstructions. There is one outreach, not two. B1's broader target (co-registered measured
synaptic+extrasynaptic strengths) remains a longer-horizon owner-gated item, not part of this first request.
