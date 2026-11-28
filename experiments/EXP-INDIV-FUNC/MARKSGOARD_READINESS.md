# EXP-INDIV-FUNC — MARKSGOARD_READINESS (Track D, 2026-11-22)

**What this is.** The one remaining data-readiness verification named by
`PILOT_AND_READINESS.md`: settle gate **E1** (shared stimulus basis ≥ ~40 distinct
conditions) for the **Marks & Goard 2021** CC0 fallback, so the `EXP-INDIV-FUNC/DESIGN.md`
mission run can be declared GO / NEEDS-MODIFICATION / DATA-BLOCKED. **CPU only, no GPU, no
escalation, metadata/structure only** — the 14.5 GB archive was **NOT** downloaded (total pull
this session ≈ 0.2 MB, far under the few-hundred-MB cap). Verification used three authoritative,
converging public sources:

1. **Dryad API** record + file manifest (`doi:10.25349/D9M606`, CC0). Cached (gitignored):
   `.research_data/marksgoard_meta/{mg_dataset.json,mg_files.json}`.
2. **The authors' own analysis code** (related-software link in the Dryad record):
   `github.com/ucsb-goard-lab/Representational-Drift-Project` — the stimulus processors and
   tuning code state the exact condition counts.
3. **The open-access paper methods** (Nat Commun 2021, `PMC8397766`, `10.1038/s41467-021-25436-3`)
   — the stimulus battery verbatim.

---

## TL;DR VERDICT

| Gate | Verdict | Evidence |
|---|---|---|
| **E1 — ≥ ~40 distinct, independent stimulus conditions** | **FAIL (the blocker).** | Standardized stimulus vocabulary shared by all mice = **12 drifting-grating orientations** (0–330° in 30° steps) **+ one 30 s continuous naturalistic movie**. 12 ≪ 40, and the movie is a single continuous clip (collinear frames), not ≥40 independent conditions. |
| **Across-day / same-cell tracking** | **PASS.** | Same V1 cells registered & "unambiguously tracked across sessions"; 7 ± 1-day intervals, 5–7 weeks, up to **7 sessions**; stable quality-rated IDs. ≥3 sessions trivially met. |
| **Same-day neighbor null (unit-level single-swap panel)** | **PASS (adequate).** | Chronic single-animal fields with hundreds of segmented ROIs/field/session (13 fields/12 mice main cohort; ~600–740 orientation-tuned neurons pooled across 9–13 fields/session → tens-to-~100+ responsive units per field). Populates the DESIGN §3b unit-level same-day-neighbor panel. |
| **Expression proxies (ROI area + baseline-F)** | **PASS.** | Pipeline `B_DefineROI.m` → somatic ROI masks (→ area); `C_ExtractDFF.m` → DFF (→ baseline-F offset); per-ROI quality in `RoiINFO.mat`. Exactly the EXPRESSION_CONTROL covariates. |
| **License (CC0) + reuse** | **PASS (license).** | Dryad `license = https://spdx.org/licenses/CC0-1.0.html`, `visibility = public`. |
| **Actual file accessibility (resolvable programmatic download)** | **PARTIAL CONCERN.** | Metadata fully public. But the data is a **single 14.5 GB `Main_experiments.zip`** (no per-file manifest), and the Dryad `/download` endpoint now returns **HTTP 401 (bearer token required)**; the public `file_stream` route returns **403**. No anonymous programmatic sample pull (unlike Allen's anonymous S3); retrieval needs the Dryad web UI / an authenticated token, and is **all-or-nothing (14.5 GB)**. |

### MISSION DECISION: **DATA-BLOCKED on E1 — Marks & Goard is NOT a clean GO for the DESIGN as written.**

Marks & Goard **fixes every gap that sank Allen VB 2P except the one that mattered**: it supplies
genuine across-day same-cell test–retest over weeks, a same-day neighbor null, extractable
expression proxies, and CC0 — but it **fails the same single load-bearing gate, E1**, for a
structural reason. **Do not force an underpowered/collinear ≥40 split out of movie frames — that
repeats the R2 failure the ≥40 threshold exists to prevent.**

---

## E1 — the decisive evidence (the stimulus battery)

**Drifting gratings (PDG).** From `helper functions/OrientationTuning_stab.m`:
`numOri = 12; numRep = 8;`. From the paper methods, verbatim: *"For PDG stimulation, 12
full-contrast sine-wave gratings (spatial frequency: 0.05 cycles/deg; temporal frequency: 2 Hz)
were presented full-field, ranging from 0° to 330° from vertical in 30° increments. We presented
8 repeats…"* → **12 distinct grating conditions.**

**Naturalistic movie (MOV).** Paper: *"…followed by repeated presentations of a **30 s continuous
naturalistic movie** (MOV)."* The processor (`NatMov_Processor.m` / `ResponseProcessor.m`) stores
the response as `[reps × frames × cells × sessions]` — a **single continuous clip** scored
frame-by-frame, not a bank of discrete stimuli.

**Scrambled-movie control.** Only a subset `n = 2` mice: *"3 versions of the MOV stimulus: 100%
phase scrambled, 50% phase scrambled, and 0% phase scrambled… 20 repeats each."* → **3 conditions,
2 mice** — does not help.

**Receptive-field mapping.** *"swept in the four cardinal directions"* → **4 conditions** (and a
different stimulus class). Does not help.

### Why E1 fails and why there is **no valid path to ≥40 independent conditions**
- **Gratings = 12 < 40**, and orientation is a **1-D circular variable with smooth tuning**:
  adjacent orientations are correlated, so the 12 conditions carry **far fewer than 12 independent
  dimensions**. A held-out split (≈8 train / 4 held-out orientations) yields a trivial ~4×4
  held-out RDM — the **anti-expression-scale clincher (DESIGN §3a.3), the single load-bearing move,
  would be grossly underpowered.**
- **The movie cannot manufacture ≥40 independent conditions.** It is **one continuous 30 s clip**;
  its frames/segments are **temporally autocorrelated** (natural-movie statistics), so a
  train/held-out split over frames is **collinear, not independent** — precisely the kind of split
  R2 was faulted for. Worse, the movie representation is **the very thing that drifts across days**
  (the paper's central finding), so a movie "signature" is **non-stationary across the exact
  across-day test–retest axis** the DESIGN relies on — it violates the "persists across days"
  requirement for that stimulus class. Gratings are the stable-across-days class, but there are only 12.

**Net: the maximum clean, cross-animal-shared, day-stable, independent stimulus vocabulary = 12
(gratings). 12 ≪ ~40, with no honest route to ≥40.** E1 fails.

---

## The other gates (all PASS / adequate) — for the record

- **Across-day same-cell (PASS):** chronic 2P, cells co-registered across all recording days,
  quality-rated 3–5 as "unambiguously tracked across sessions"; 7 ± 1-day intervals over 5–7 weeks,
  up to 7 sessions; per-session tuned-neuron counts 740/710/694/670/701/659/596 (sessions 1–7).
  Stable IDs via registration. The genuine neural test–retest the fly set lacked and Allen VB had.
- **Same-day neighbor null (adequate):** chronic single-animal fields (13 fields / 12 mice main
  cohort; + n=4 prism "layers" mice, + n=2 scrambled mice). Hundreds of segmented ROIs per field per
  session → the DESIGN's **primary §3b unit-level same-day-neighbor** panel is populated (this is the
  design-compatible null for a single-animal chronic set, not the cross-animal variant).
- **Expression proxies (PASS):** ROI masks → area; DFF → baseline-F; `RoiINFO.mat` per-ROI quality.
- **License (PASS):** CC0-1.0, public.
- **File accessibility (PARTIAL):** one 14.5 GB zip; Dryad `/download` = 401 (token), `file_stream`
  = 403. Metadata resolves; bulk bytes do not pull anonymously and cannot be sub-sampled per-file.

---

## Is there a better candidate?

**Both pre-identified fallbacks now fail E1 for the same reason** (Allen VB 2P: 8 natural images;
Marks & Goard: 12 gratings + 1 movie). This exposes a **real structural tension in open chronic-2P
data**: datasets with a **rich independent stimulus bank (≥40 conditions)** and datasets with
**chronic same-cell across-day tracking** rarely co-occur.

- **Allen Brain Observatory — Visual Coding 2P** has a large stimulus set (118 distinct natural
  scenes + natural movies + drifting/static gratings across many orientations × SF × phase → easily
  ≥40 independent conditions), **but is not chronic same-cell across-day** (each experiment is a
  session; cross-session cell matching is limited) → fails the across-day gate, which is the whole
  point here. **Not a drop-in.**
- **Stringer/Pachitariu large natural-image sets** (thousands of images) satisfy ≥40 easily but are
  **not chronic across weeks** → fail across-day.
- A clean GO needs a **chronic 2P dataset pairing same-cell across-day tracking with a
  ≥40-distinct-static-image (or ≥40 independent discrete-stimulus) bank** presented identically each
  session. **None is verified in-hand.** (Unverified leads for a future search, not endorsed here:
  chronic natural-scene-bank 2P sets from Allen's newer OpenScope campaigns or similar; each would
  need its own E1/across-day verification before any freeze.)

---

## RECOMMENDATION

1. **Do NOT freeze+run the DESIGN on Marks & Goard as written** — E1-blocked; and do **not** amend
   E1 down to 12 gratings or to movie-frame "conditions": the first is underpowered (circular,
   collinear, ~4×4 held-out RDM), the second is collinear **and** non-stationary across the
   test–retest axis. Either is a direct repeat of the R2 underpowered/collinear near-miss.
2. **The blocker is specifically the stimulus-basis gate E1** — identical conclusion to Allen VB 2P,
   different mechanism. Across-day, same-day-null, expression-proxy, and license gates all pass on
   Marks & Goard.
3. **Forward path = a candidate search for a chronic-2P + ≥40-independent-condition dataset** (see
   above), OR a principled **DESIGN revision** that replaces the discrete-held-out-stimulus clincher
   with a method valid for a **12-grating / continuous-movie** basis **and** powered — but that is a
   design change requiring its own pre-registration + adversarial review, not a quiet E1 amendment.
4. If a GO candidate is later verified, the next gate is **independent adversarial review of
   DESIGN.md, then freeze + run-once** (project standing policy for consequential positives).

**Crisp status:** E1 condition count = **12** (gratings) + **1** continuous 30 s movie. **12 ≪ ~40;
movie frames are collinear & drift-unstable.** → **Marks & Goard = DATA-BLOCKED on E1 (NO-GO for the
mission run as written).** All other gates pass. No 14.5 GB download, no GPU, no escalation was
needed to settle this.

---

### Honest boundaries
- This is a **metadata/code/paper structural verification**, not an executed analysis: per-value ROI
  area / baseline-F extraction and any re-identification would require the gated 14.5 GB download,
  which was **not** performed (and is unnecessary given the E1 NO-GO).
- E1 counts are from the authors' own tuning code (`numOri = 12`) and the paper methods (verbatim);
  these are authoritative for the stimulus design.
- Across-day / same-day-null / proxy PASS verdicts are **structural eligibility facts**, not a power
  analysis of a realized N (which only matters once a GO dataset clears E1).

```
git add experiments/EXP-INDIV-FUNC/MARKSGOARD_READINESS.md
```
*(Dryad metadata cache `.research_data/marksgoard_meta/*` stays gitignored. The 14.5 GB
`Main_experiments.zip` was NOT downloaded.)*
