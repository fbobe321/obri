# OBRI / Project V — VISUAL PACK (index)

Presentation-quality visuals that make the whole program state intelligible at a glance.
Built 2026-11-28, grounded only in the committed record. Mermaid diagrams render inline in
GitHub / VS Code; data figures are PNG. Regenerate the PNGs with
`python make_figures.py`.

**Central message:** the deliverable is a **reproducible, agent-native research platform**
(clone → read one entry doc → discover tools → retrieve an evidence-backed claim → reproduce
a small experiment); the scientific results below — a bounded within-dataset positive, several
preserved negatives, and a generality claim the platform tested and then *downgraded itself* —
are **evidence of that rigor, not a headline breakthrough**.

**Read-me-first:** [`BRIEFING.md`](BRIEFING.md) — the one-page plain-English program state.

---

### FIG 1 — Project map / research funnel  ·  [`FIG1_project_map.md`](FIG1_project_map.md)
**Shows:** the mission and its five branches (worm structure→function, SynPhys measured
physiology, R2 individual-specificity, single-neuron biophysics, CPG connectome), every leaf
color-coded by reviewed outcome (green confirmed, yellow bounded, red negative, gray held/future).
**One takeaway:** reconstruction works where *measured functional parameters* exist and fails
where only *anatomy / type priors* exist — identity is in the functional geometry, not the
intrinsic excitability.

### FIG 2 — What have we learned?  ·  [`FIG2_what_learned.png`](FIG2_what_learned.png)
**Shows:** two columns — *what appears true* (stable functional fingerprints exist; cell type
explains ~2/3 of ephys variance; trial/state noise isn't the residual; richer model class
reconstructs TYPE; measured efficacy enables reconstruction) vs *not yet shown* (an individual
mind; identity from biophysics = NEGATIVE; worm per-edge efficacy = MISSING; cross-dataset
generality = TESTED, NOT established (rate-carried on 001431); connectome-alone = NEGATIVE).
**One takeaway:** a real individual-specific signal has been found and reviewed, but only as
tuning-geometry *persistence* **within one dataset** — it did **not** generalize across
datasets — far short of reconstructing an individual.

### FIG 3 — Dataset landscape matrix  ·  [`FIG3_dataset_matrix.png`](FIG3_dataset_matrix.png)
**Shows:** 11 datasets × 9 properties (longitudinal, tracked-cells, graded, causal, tuning,
behavior-linked, open, acquired, high-priority); ✓ = yes, ~ = partial, blank = gap.
**One takeaway:** the two sparsest columns — longitudinal same-animal tracking and causal
perturbation — are the measurement walls; 001676 carries the confirmed within-dataset R2 line
(001431 was the cross-dataset R2 test — tested, did not generalize, rate-carried) and SynPhys
the measured-efficacy line, while the worm per-edge efficacy gap stays unfilled.

### FIG 4 — The campaign arc / timeline  ·  [`FIG4_timeline.png`](FIG4_timeline.png)
**Shows:** nine milestones in order (worm/receptor negatives → SynPhys recovery → reliability
lesson → B1 negative → B1b bounded-confirmed → B1c negative → R2 confirmed within-dataset →
cross-dataset R2 (001431) tested → NOT confirmed (rate-carried)), under a three-phase storyline band.
**One takeaway:** the evidence moved from "connectome maybe enough" → "not enough" → "identity
may live in stable functional geometry" — a signal that is real within-dataset but did not
generalize across datasets.

### FIG 5 — Where does individual identity seem to live?  ·  [`FIG5_identity_layers.png`](FIG5_identity_layers.png)
**Shows:** three stacked layers — functional tuning geometry (STRONG, CONFIRMED R2),
intrinsic biophysics (WEAK, NEGATIVE B1/B1c), and mind/identity/consciousness (NOT TESTED).
**One takeaway:** this is a bounded *scientific* conclusion about where a signal is and isn't
found — explicitly not a philosophical or consciousness claim.

### FIG 6 — The frontier / next-decision chart  ·  [`FIG6_frontier.png`](FIG6_frontier.png)
**Shows:** four buckets — now feasible (harden within-dataset R2, ORKB staging), feasible with
more compute (~300–400 CPU-hr identifiability leg), blocked by missing data (worm per-edge
efficacy, worm longitudinal), owner-gated (outreach, .20 upsert, publication) — plus a banner
recording cross-dataset R2 (001431) as TESTED → did NOT generalize (rate-carried).
**One takeaway:** the next steps are sorted by what unblocks them — compute, data, or an owner
decision — so nothing stalls the whole program while any track is runnable.

---

**Guardrails honored in every figure:** R2 = identity *persistence* (necessary condition),
within-dataset (001676) **only** — not reconstruction / identity / consciousness.
Cross-dataset generality (001431, ephys/V1) was **tested and NOT confirmed** (rate-carried);
blanket "general" is not supported. B1b = model-class & protocol-specific. Negatives preserved
as negatives. No overclaim.

**Files:** `FIG1_project_map.md`, `FIG2_what_learned.png`, `FIG3_dataset_matrix.png`,
`FIG4_timeline.png`, `FIG5_identity_layers.png`, `FIG6_frontier.png`, `make_figures.py`,
`BRIEFING.md`, `INDEX.md`.
