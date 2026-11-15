# DRAFT — Data request re: Handler et al. 2019, *Cell*

> **STATUS: DRAFT ONLY — NOT SENT.** For the user to review, edit, and send. OBRI has no
> email/network capability and has sent nothing.

**To:** Dr. Annie Handler (first author) and Dr. Vanessa Ruta (Lead Contact, The Rockefeller
University; ruta@rockefeller.edu — per the paper's STAR Methods "Contact for Reagent and Resource
Sharing")
**Re:** Request for the raw timing-curve recordings underlying Handler et al. 2019, *Cell*
178(1):60–75.e19 — "Distinct Dopamine Receptor Pathways Underlie the Temporal Sensitivity of
Associative Learning."

Dear Dr. Handler and Dr. Ruta,

I lead the Open Brain Reconstruction Initiative (OBRI), a research effort building
connectome-constrained, biologically-grounded models of *Drosophila* mushroom-body plasticity,
validated against published measurements. A core aim is to determine which local rule actually
explains a given plasticity phenomenon, and to say clearly when competing mechanisms are
indistinguishable from the available data.

Your 2019 paper defines one of our key targets: the **sign of KC→MBON plasticity is set by the
odor–dopamine relative timing**, with forward (odor→DA) and reverse (DA→odor) pairings yielding
opposing potentiation/depression, and with DopR1 and DopR2 coupling to distinct pathways. Using
your reported results at the **summary level**, we reproduced this timing-dependent sign reversal
two different ways — with an STDP-style pre/post timing kernel, and (partially) with a
differential two-pathway (DopR1-fast / DopR2-slow eligibility) model. We want to be honest that
these are summary-level reproductions of the qualitative shape, **not** raw-trace validations.

This leaves an open question we cannot settle from published figures: **the STDP-style mechanism
and the differential two-pathway mechanism are indistinguishable at the summary level.** The
measurement that would decide between them is a **single-receptor-loss test**: if removing one
receptor **abolishes exactly one lobe** of the timing curve (DopR1 loss → monophasic potentiation;
DopR2 loss → monophasic depression, each losing the across-zero reversal), that is the two-pathway
mechanism; if removing a receptor instead **scales or flips the whole antisymmetric curve with both
lobes surviving together**, that is a single STDP-style kernel.

We would therefore be very grateful for the **raw plasticity-sign-vs-(odor→DA delay) recordings,
resolved per genotype**, specifically:

1. the per-delay imaging traces in a **DopR1 loss-of-function background** (e.g. *dumb* / *dDA1*,
   or DopR1 RNAi/knockdown), a **DopR2 loss-of-function background** (e.g. *Dop2R* mutant or
   knockdown), and **wild-type** — the same timing protocol in each, so the presence/absence of
   each lobe and the across-zero crossing can be compared directly;
2. where available, **fine delay sampling near zero** and recordings across **varied DAN
   optogenetic drive (intensity/duration)**, which would additionally tell us whether the
   sign-reversal crossing is fixed (one DA affinity) or migrates with DA amplitude (distinct
   DopR1/DopR2 affinities);
3. any **graded receptor manipulation** you have (a hypomorph allelic series or graded RNAi), even
   a two-point series, to test whether the forward:reverse amplitude ratio is invariant or shifts
   as one receptor is titrated.

Two notes from our own synthetic validation of this test, which shape what we would need: (i) we
will apply the **strict** criterion — calling "two-pathway" only if the two knockouts abolish
*complementary* lobes (one forward-only AND one reverse-only); a lenient "any single KO looks
monophasic" reading has an unacceptably high false-positive rate and we will not use it. (ii) The
**DopR2-loss (depression) arm is the binding constraint** — the surviving reverse-window signal is
the weakest, so adequate replication there matters most. With clean two-photon data (per-fly lobe
noise ≈0.01) **N ≈ 10–12 flies per genotype** reaches good power; noisier recordings would need
more, concentrated on the DopR2 condition.

Your Data/Code statement notes these are available on request to the Lead Contact, which prompts
this note. Such data would let us run a genuine held-out discrimination between the two timing
mechanisms rather than reproducing a summary shape. We would welcome any collaboration or
acknowledgment you feel is appropriate.

With thanks and respect,

[Name / affiliation]
Open Brain Reconstruction Initiative (OBRI)
