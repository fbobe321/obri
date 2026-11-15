# Changelog

All notable changes to OBRI. Format loosely follows Keep a Changelog; versions follow the
`CITATION.cff` software version. Dates are ISO-8601.

## [0.1.0] — proposed first public release (UNRELEASED; awaiting approval)

First public release candidate. **Nothing has been published.** This is the local candidate
for an initial open repository (single repo `obri`; see `docs/release/RELEASE_CANDIDATE.md`).

### Scientific scope at this release
- **Fly connectome reconstruction.** Reproduced the Shiu et al. *Drosophila* LIF connectome
  simulation (127,400 neurons / 14.69 M edges); sugar-pathway activation reproduced
  (~416 k spikes/30-trial vs paper >400 k); byte-identical across three backends. *reproduced
  reference* (FLY01/02/03).
- **Connectome dynamics & scaling.** Firing regime set by structure, not size; degree/E-I-matched
  nulls never ignite; the real connectome ignites conditionally on its captured recurrent core.
  *exploratory_scaling* (NSE02/NSE04).
- **Biologically-grounded plasticity (unified local rule).** A single local, dopamine-gated,
  three-factor rule on real mushroom-body wiring produces bidirectional magnitude-dependent
  plasticity and composes second-messenger (Yamada) and timing (Handler) axes without
  regression. *synthetic_validation* (PL01–PL13, FLY16).
- **Held-out biological prediction (summary-level).** Fit on Yamada 2024's cAMP/LTD arm, the
  rule predicts the held-out cGMP/LTP arm's paired-pulse-ratio direction (−25 %, inside the
  pre-registered band [−87 %, −12 %]). Sign is **encoded**, not predicted. *held_out_biological_prediction
  (SUMMARY-LEVEL)* (PL03).
- **Preserved negative — prominent.** The *frozen* unified rule **fails** to predict Stahl 2022
  zero-shot (wrong gradient sign, slope ≈ +0.035 vs required negative; P(slope<0)=0.00);
  **independently reviewed and confirmed**. The failure localizes a wrong modeling assumption
  (contacts→Ca ≡ contacts→w0). (BV01).
- **OBRI Reconstruction Challenge (OBRI-RC) v0.1.** Local evaluator, three-level scoring
  (output / functional / mechanistic) never collapsed; synthetic (T0/T1/T3), fly-structure,
  fly-learning, fly-plasticity, human-neuron, and human-calcium task families; leakage test.

### Added
- `experiments/EXP-REPRO-DEMO/` — self-contained, data-free reproducible demo (`run_demo.py`,
  `README.md`, `test_repro_demo.py`) showing *output equivalence ≠ internal equivalence* in
  under a minute on an ordinary CPU (numpy + scipy only).
- `docs/release/RELEASE_CANDIDATE.md`, `docs/release/RELEASE_MANIFEST.md`, this changelog.

### Changed
- `README.md` rewritten to reflect the **current** science (fly connectome + plasticity +
  OBRI-RC + honest findings including the BV01 negative and the summary-level / data-blocked
  limits). Retired the stale v1.x "Tracks A/B/C / brain-uploading / fMRI" framing to clearly
  marked earlier-exploratory context. Every claim traces to the scoreboard with its evidence
  level. The "What OBRI is not" disclaimer is kept and strengthened.
- `CONTRIBUTING.md` reoriented from the "neurons to cognition" framing to the current focus;
  scientific-integrity ground rules retained.
- `CITATION.cff` abstract/keywords updated to current science; `date-released` → 2026-11-14.
  `OWNER` repository placeholder retained (no real org/DOI invented).

### Security / data audit (summary; full findings in `RELEASE_CANDIDATE.md`)
- No secrets, API keys, or private keys in tracked files (CI secret-scan guard in place).
- No raw datasets committed (git-ignored); provenance-only manifests shipped.
- Internal machine details (internal LAN IPs, a GPU host name/model, absolute project and home
  directory paths, and one owner email) identified and routed to EXCLUDE or SANITIZE in the
  manifest; none ship in the published set. (Literal values are kept out of this public changelog.)
- Licensing: project Apache-2.0; dependencies permissive (numpy/scipy BSD, pyyaml MIT, torch
  BSD-style, pytest MIT); the Shiu reference model is MIT and is **not** bundled (git-ignored
  `external/`, obtained via `data-manifests/`).

### Known limitations
- All mechanistic (E3) biological results are `not_evaluable`; biological results are held-out
  *prediction*, often **summary-level**, because no raw data is publicly retrievable for the
  four target fly-plasticity papers.
- The OBRI-RC benchmark is a **local evaluator only** — there is no hosted blind leaderboard.
- The plasticity rule's valence **sign** is encoded via the receptor mechanism, not predicted.

[0.1.0]: https://github.com/fbobe321/obri/releases/tag/v0.1.0
