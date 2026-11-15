<!-- DRAFT ONLY — NOT SENT. Prepared by the OBRI harness for the maintainer to review, fill the
     sender/recipient placeholders, and send. No message has been or will be sent automatically. -->

# DRAFT — Data request: ER (ring neuron) visual receptive fields / tuning

**Recipient (CONFIRM before sending):** the corresponding author for the central-complex ER→EPG
visual-tuning work. Two coherent options — please pick/confirm:
- **Dr. Rachel I. Wilson** (Harvard Medical School) — lab of the DANDI:000289 EPG dataset and of
  Fisher, Lu, D'Alessandro & Wilson 2019 (*Nature*, "Sensorimotor experience remaps visual input to
  a heading-direction network"). Most directly relevant, since our analysis builds on 000289.
- **Dr. Vivek Jayaraman** (HHMI Janelia) — Seelig & Jayaraman 2013/2015 (ER/E-PG visual tuning and
  the ring-attractor compass), for broader ER receptive-field characterization.

**Status of the data (verified):** no public deposit of ER single-cell visual receptive fields exists
on DANDI/Zenodo/figshare/OSF (verified by our data-discovery audit); these recordings are, at present,
request-only.

---

Dear Dr. [Wilson / Jayaraman],

We are writing from **OBRI (the Open Brain Reconstruction Initiative)**, an open, reproducible
computational-neuroscience project that tests whether connectome-constrained models can predict
independently measured neural activity — and that publishes its negative results as openly as its
positive ones.

Using your publicly released whole-brain EPG calcium dataset (**DANDI:000289**, CC-BY), we built a
connectome-grounded model of the ER→EPG "compass" circuit (FlyWire wiring) and asked whether it
predicts held-out EPG bump activity from the visual cue. Two honest findings motivate this request:

1. **Across animals, the absolute cue→heading mapping is not predictable from a fixed connectome** —
   consistent with your own result that this mapping is *learned* and remapped per fly
   (Fisher et al. 2019). We treat this as settled biology, not a modeling gap.
2. **Within an animal, our connectome model is currently *drive-limited*:** it does not beat a simple
   baseline (the raw visual-cue azimuth) at predicting EPG activity, and we traced the reason to our
   having to *assume* the ER neurons' visual tuning (a topographic anchor) rather than use measured
   receptive fields. Recurrence does not recover a drive that is mis-specified at the input.

**Specific request.** To test whether measured ER tuning closes that gap, we would be grateful for
access to **per-cell ER (ring neuron) visual receptive fields / tuning curves** — the azimuthal (and,
where available, elevation/feature) tuning of identified ER neurons under controlled visual
stimulation — in whatever processed form you are comfortable sharing (tuning curves or the underlying
calcium responses with the stimulus trace). Even a modest number of characterized cells would let us
replace the topographic assumption with biology and re-run the held-out prediction.

**Why it matters, and what we offer in return.** This is the single measurement that would let us
distinguish *"the connectome approach fails"* from *"our input model was wrong"* — a distinction we are
careful to preserve. Our analysis code, the connectome model, and the evaluation (including the
public benchmark that documents the current negative result) are open and reproducible; we would
share all of it, cite your work and data appropriately, and are glad to coordinate on terms,
embargo, or co-analysis as you prefer.

With appreciation for making 000289 openly available,

[Your name]
[Affiliation / role — OBRI]
[Contact email — pending mailbox setup]
[Project: https://openbrainri.org (not yet public) / repository link once public]

---

**Maintainer checklist before sending:** confirm recipient (Wilson vs Jayaraman) + current email;
fill sender name/affiliation/contact; verify the Fisher et al. 2019 and Seelig & Jayaraman citation
strings; attach or link the OBRI benchmark/repo once public.
