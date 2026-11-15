# DRAFT — Data request to Dr. Toshihide Hige (Davidson, Kaushik & Hige 2023, *eNeuro*)

> **STATUS: DRAFT ONLY — NOT SENT.** For the user to review, edit, and send. OBRI has no
> email/network capability and has sent nothing.

**To:** Dr. Toshihide Hige, Department of Biology, University of North Carolina at Chapel Hill
(corresponding author)
**Re:** Request for per-bouton source recordings underlying Davidson, Kaushik & Hige 2023, *eNeuro*
10(10), ENEURO.0275-23.2023 — "Dopamine-Dependent Plasticity Is Heterogeneously Expressed by
Presynaptic Calcium Activity across Individual Boutons of the Drosophila Mushroom Body."

Dear Dr. Hige,

I lead the Open Brain Reconstruction Initiative (OBRI), a research effort building
connectome-constrained, biologically-grounded models of *Drosophila* mushroom-body plasticity.
We hold our local plasticity rules to published measurements and test whether a single rule can
predict results it was never fit to; we report where models fail as carefully as where they
succeed.

Your 2023 paper is central to our work. Using your reported results, we reproduced the
signature bouton-level split at the **summary level** — a population in which initially
strong-responding boutons depress while weak-responding boutons potentiate after odor–DAN
pairing — and we represent the Ca²⁺-vs-ACh-release divergence as a separate observation step.
We want to be candid that this is a **summary-level** match (read from your published figures),
**not** a validation against raw traces.

To upgrade it to a genuine held-out test, the single most valuable object would be a
**per-bouton table that pairs, for each individual γ5 (and β′2) bouton, three quantities**:

1. the **baseline / initial response amplitude** (the pre-pairing response strength you use to
   partition strong- vs weak-responding boutons — the candidate "synaptic weight");
2. the **ACh-release (ACh3.0) magnitude** for that same bouton (the actual synaptic output); and
3. the **signed plasticity outcome** (post-pairing Ca²⁺ and, where measured, release change).

Ideally these as the **per-bouton, per-condition time series** (paired, odor-only, reversal, and
genetic-control conditions; N≈263 paired / 222 odor-only boutons), i.e. the raw data underlying
Figs. 5–6 and Extended Data Figs. 5-1/6-1. Your Data Availability statement notes that all data
will be shared on reasonable request, which is what prompts this note.

One measurement-precision note (from our own synthetic validation of the adjudicating statistic):
our test controls for the per-bouton weight, so **the weight (quantity 1) must be measured
accurately** — a noisy weight estimate that is correlated with axial position can, in our
simulations, spuriously mimic the "decoupled" outcome (the false-positive rate roughly doubles at
~20% weight-measurement error and the test breaks down beyond ~40%). If a weight-uncertainty
estimate can accompany the values, we can re-calibrate the test accordingly; otherwise the most
accurate available baseline-response measure is what we would need.

The specific question this would settle for us is whether the **sign-setting magnitude and the
synaptic weight are the same quantity**: does the variable that decides a bouton's
depression-vs-potentiation co-vary, bouton by bouton, with its release-weight — or does the sign
track presynaptic Ca²⁺ while release (ACh) diverges, so that the two are distinct quantities? Your
paper's central finding that Ca²⁺ ≠ ACh release makes this resolvable only at the **single-bouton**
level — a population scatter read from the figures cannot establish it, and using such a trend as
a target risks merely crediting a pattern we may have used to pick the rule. With the per-bouton
paired data we could instead test whether our rule predicts the *individual* bouton split.

We would welcome any form of collaboration or co-authorship you feel appropriate, and would
acknowledge your contribution explicitly.

With thanks and respect for the work,

[Name / affiliation]
Open Brain Reconstruction Initiative (OBRI)
