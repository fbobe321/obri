# EXP-DATASCAN — Ranked Catalog of Genuinely-Accessible Real Datasets (Track A, 2026-11-22)

**Mandate (owner, RESTART_CAMPAIGN §Track A):** return a RANKED catalog of **genuinely-accessible** real
datasets (verified, not theoretical) that connect, *for the same individual animals*, **neural measurements to
independently-observed behavior** — targeting the fly prototype's five named missing measurements, and
PRIORITIZING datasets that (a) resolve the **R2 imaging-date BATCH confound** (many individuals per acquisition
batch + within-protocol behavioral retest, so individual identity separates from batch) or (b) test the
**MEASREQ regime channel** (plasticity-induction co-registered with single-synapse release variance).

**Verification discipline.** Each entry is tagged **VERIFIED-ACCESSIBLE** (I resolved an open download/API this
run, or it was director-spot-checked live in the prior gap-doc and I re-confirm the identifier here),
**PAPER-ONLY** (the measurement exists in a publication but no open data is posted), or **COLLABORATION-REQUIRED**.
Only metadata/manifests were fetched; **no data downloaded, nothing committed to `.research_data`.** License,
resolvable link, per-individual identity continuity, N, and the two prototype traps (batch confound;
expression/measurement-scale confound) are recorded per entry. Where I relied on the prior OBRI gap-doc's live
spot-check rather than re-resolving the byte stream this run, it is stated explicitly.

The five target measurement types (from `R2_HELDOUT_RESULT.md` / `MEASUREMENT_REQUIREMENT.md`):
1. **Repeated individual-level neural recordings + behavior** (test-retest of BOTH).
2. **Same-animal structural + functional** neural measurement.
3. **Synaptic physiology + plasticity induction (LTP/LTD)** with quantal/release readout.
4. **Direct neurotransmitter-release measurement.**
5. **Reliable behavioral test-retest.**

---

## Ranked catalog

Rank = fit to the owner's core want (*same-individual neural↔independently-observed behavior*, weighted toward
resolving the batch confound or the MEASREQ regime channel). "Trap risk" flags the two prototype failure modes.

| # | Dataset | Modality / track | N (individuals / batch) | License | VERIFIED? | Resolvable link | Why it fits / which track | Batch & expression trap risk |
|---|---|---|---|---|---|---|---|---|
| 1 | **Allen Visual Behavior — 2P** | 2P GCaMP6 + go/no-go change-detection task; same cells across days (`cell_specimen_id`) | **107 mice**, 703 sessions, 326 FOVs, 50,476 neurons | Allen Institute Terms of Use (open, free research reuse; **not** a CC license) | **VERIFIED-ACCESSIBLE** (AllenSDK; S3 HTTP 200 in prior gap-doc spot-check) | portal.brain-map.org/explore/circuits/visual-behavior-2p (AllenSDK `VisualBehaviorOphysProjectCache`) | **Tracks 1 & 5.** The single best open set for same-individual NEURAL test-retest + a *learned* behavior; same neurons re-imaged across 3–11 daily sessions. **Neural test-retest is exactly what separates stable individual identity from session/batch.** | **LOW batch risk**: 107 individuals, longitudinal same-cell tracking lets individual vs session be modeled directly. Expression risk: moderate (GCaMP/ROI scale present but repeated-measure design lets it be regressed). "Behavior" = task performance, not a stable trait like odor preference. |
| 2 | **IBL Brain-Wide Map** | Neuropixels ephys + standardized visual decision task + video/DLC behavior | **139 mice**, 459 sessions, 12 labs, 699 insertions | **CC-BY-4.0** | **VERIFIED-ACCESSIBLE** (ONE-API; AWS Open Data Registry `ibl-brain-wide-map`) | registry.opendata.aws/ibl-brain-wide-map ; `ONE-api` python | **Tracks 1 & 5.** Gold standard for **behavioral test-retest across many individuals** (identical task, 12 labs, repeated sessions/mouse). Already OBRI-used (IBL01: individual gap +0.105; frozen decoder fails across time → individual info real but non-transferable). | **LOW batch risk** (139 mice, cross-lab replication *is* the batch control). Ephys not imaging → **no GCaMP expression-scale confound**. Caveat: spikes ≠ synaptic weights; whole-brain sparse per mouse. |
| 3 | **Flavell C. elegans brain-wide + behavior** (DANDI **000776**) | Whole-brain GCaMP (NeuroPAL IDs) + simultaneous behavior, freely-moving | **38 worms** (1 NWB each) | **CC-BY-4.0** | **VERIFIED-ACCESSIBLE** (resolved this run; `dandi:OpenAccess`, 38 assets) | dandiarchive.org/dandiset/000776 | **Tracks 1 & 5, closest in SCALE to the fly prototype.** Same-individual whole-circuit neural + concurrent behavior, identified neurons, small nervous system. | **LOW-MED batch risk** (38 individuals, within-animal). Spontaneous behavior (no learned-task retest), no structure, no synaptic release. |
| 4 | **de Bivort odor-variability** (fly PROTOTYPE incumbent) | 2P GCaMP ORN+PN (15 glomeruli) + odor-preference assay; 24h behavioral retest | PN **≈122**, ORN **≈65** imaged; **141 flies** behavioral 24h test-retest | **Not stated on host page** (reuse condition = UNRESOLVED; also on Zenodo) | **VERIFIED-ACCESSIBLE** (lab.debivort.org/odor-variability; .mat/.zip/.csv/.rds resolve) | lab.debivort.org/odor-variability | **Tracks 1,5 — the incumbent.** The only same-individual *fly* neural+behavior set; has genuine behavioral test-retest (141 flies × 2 days). | **HIGH — this is the set that HIT BOTH TRAPS.** Imaging-date batch (~3 flies/date, MDE≈0.10) + fingerprint ~85–92% explained by ROI-size/baseline-F expression proxies (`EXPRESSION_CONTROL.md`). License unstated = a reuse flag to clear before any reuse. |
| 5 | **Allen Synaptic Physiology** (`aisynphys`) | Multipatch PSP amplitude + short-term plasticity + CV, identified cortical pairs | **745 pairs** (mouse+human slice) | **CC-BY** (Seeman 2018 eLife; Campagnola 2022 Science) | **VERIFIED-ACCESSIBLE** (`synphys_r2.1_small.sqlite` HTTP 206, 176 MB — prior gap-doc spot-check) | api.brain-map.org → `synphys_r2.1_small.sqlite` (AllenSDK `aisynphys`) | **Track 3 (physiology) + 4.** The measured PSP *is* the functional weight; OBRI's SYNPHYS01/MMCOMBO01 anchor. | N/A (not individual-behavior). **No plasticity induction, no quantal `n` factorization** → does NOT supply the MEASREQ regime channel. Cortical slice, not whole circuit, no behavior. |
| 6 | **Dürst 2022 Schaffer-collateral iGluSnFR** (Zenodo 6997651/6997652) | Optical iGluSnFR glutamate release + within-synapse Ca-sweep (Pr-lever) | **27 boutons** (6997651); source data (6997652) | **CC-BY-4.0** | **VERIFIED-ACCESSIBLE** (resolved this run; CC-BY, directly downloadable) | zenodo.org/records/6997651 ; /6997652 | **Track 4 (direct NT release).** OBRI's DURST01/MMCOMBO01 real-optical anchor; release variance + Pr-lever. | N/A. **Baseline only — NO LTP/LTD induction** (the MEASREQ regime half is absent). |
| 7 | **Rossi et al. cerebellar parallel-fiber iGluSnFR** (Zenodo **21554049**) | Optical iGluSnFR single-bouton glutamate release + short-term plasticity | **347 boutons** (65 multi-condition), 427 recordings | **CC-BY-4.0** | **VERIFIED-ACCESSIBLE** (resolved this run; 41 MB `release.zip`, direct DL) | zenodo.org/records/21554049 | **Track 4 (direct NT release) + STP**, NEW. Larger-N companion to Dürst; bouton-to-bouton release diversity + STP across 20/50 Hz, 1.5–4 mM Ca. | N/A. **No LTP/LTD induction, no behavior.** A second release-variance anchor, not the regime channel. |
| 8 | **MICrONS cubic-mm** (func DANDI **000402** + struct BossDB) | 2P calcium (passive vision) + EM connectome, SAME mouse, co-registered | ~75,000 functional neurons; **15,439** EM-matched; 1 primary animal | func **CC-BY** (DANDI); EM via MICrONS/BossDB terms | **VERIFIED-ACCESSIBLE** (micronsexplorer.org/cortical-mm3; bossdb.org/project/microns-minnie; DANDI 000402) | dandiarchive.org/dandiset/000402 ; bossdb.org/project/microns-minnie | **Track 2 (structure+function, same animal).** The premier open structure↔function co-registration. | N/A (n≈1 animal; not behavior). **Weight stays EM-PREDICTED — it *tests*, does not *fill*, the H1 weight gap.** Passive vision, not a behavioral trait. |
| 9 | **Marks & Goard 2021** (Dryad 10.25349/D9M606) | 2P V1 same cells across **5–7 weeks** + passive visual stimuli | same-cell chronic tracking (~14.5 GB) | **CC0** | **VERIFIED-ACCESSIBLE** (Dryad live — prior gap-doc spot-check) | datadryad.org → doi:10.25349/D9M606 | **Track 1 (neural test-retest), best for persistence/drift decomposition.** CC0 + scriptable. | **LOW batch risk** (chronic same-cell). **Weak behavior pairing** — passive vision, no task, no behavioral retest. |
| 10 | **GRAB-DA / dLight neuromodulator DANDI sets** (000351 + 001552/001084/001038/000971) | Fiber-photometry / imaging dopamine (and 5-HT) biosensor + behavior | multiple mice per set | **CC-BY-4.0** | **VERIFIED-ACCESSIBLE** (000351 live — prior gap-doc spot-check; others listed OPEN) | dandiarchive.org/dandiset/000351 | **Partial track 4 (neuromodulator STATE) + behavior.** Addresses gap-doc H2. | Bulk/regional photometry = neuromodulator *state*, **not per-synapse signed weight** (the CELEGANS02 quantity). Behavior present but state≠release-at-synapse. |
| 11 | **UnitMatch chronic Neuropixels** (van Beest 2024) | Same-unit electrophysiological matching across chronic sessions (up to 235 d) | demo datasets; method | **CC-BY** (code/demo) | **VERIFIED-ACCESSIBLE** (prior gap-doc spot-check; Nat Methods 10.1038/s41592-024-02440-1) | github UnitMatch + demo data | **Track 1 tooling (same-unit identity across time)** — enables neural test-retest on ephys. | Method/demo, not a behavior-paired reuse corpus per se. |
| 12 | **DANDI 000037 (Allen OpenScope "Credit Assignment")** | 2P soma + apical dendrite over multiple days, awake | **13 mice** | **CC-BY-4.0** | **VERIFIED-ACCESSIBLE** (resolved this run; `dandi:OpenAccess`) | dandiarchive.org/dandiset/000037 | Track 1 secondary (multi-day same-cell). | Only 13 animals; stimulus-consistency paradigm, not a strong learned trait-behavior. |
| 13 | **C. elegans whole-brain corpus** (DANDI 001075 stim-atlas; 000981 chemosensory; 001623; 000776) | NeuroPAL + GCaMP (some + stimulation / behavior) | 001075: 223 assets; 000981: 47; 001623: 95 | **CC-BY-4.0** (DANDI OpenAccess) | **VERIFIED-ACCESSIBLE** (12 C. elegans dandisets listed OPEN this run) | dandiarchive.org (IDs above) | **Small-nervous-system structure/function/stimulation** (001075 = OBRI CELEGANS01–03 source). | Mostly stimulation/spontaneous, not trait-behavior test-retest; no synaptic release. |

**— MEASREQ TRACK 3 REGIME CHANNEL (plasticity induction + single-synapse release): NO VERIFIED OPEN DATASET —**

| — | iGluSnFR-before/after-LTP optical quantal studies (Dürst/Oertner line; *Mol. Brain* 2020 `10.1186/s13041-020-00572-x`; *iScience* 2020; Enoki/Fine 2009 presynaptic-LTP) | Optical glutamate release Pr **before AND after LTP** on the same synapse | per-paper (10s–100s synapses) | per-journal (papers CC-BY; **data not posted**) | **PAPER-ONLY** | — (no Zenodo/Dryad/figshare data located) | **This is the ONE technique that co-registers plasticity induction with single-synapse release** — exactly the MEASREQ "regime half." | **The named open-data blocker.** The measurement exists in print; the *data* is not openly archived. → draft collaboration text below. |
| — | "Sensory experience drives glutamate spillover, presynaptic LTP" (bioRxiv 2026 `2026.08.22.746422`) | in-vivo presynaptic-LTP + glutamate imaging | — | — | **PAPER-ONLY (pre-print, very recent)** | biorxiv.org/content/10.1101/2026.08.22.746422 | Newest presynaptic-LTP + imaging candidate; closest to an *in-vivo* regime measurement. | Data availability unconfirmed; collaboration/monitor candidate. |

---

## TOP 3 shortlist (best meet the owner's explicit want — same-individual neural↔behavior) + exact access path

**The owner's want splits into two things no single open dataset satisfies together** (same-individual
neural↔behavior AND co-registered synaptic release/plasticity). The top 3 maximize the *first and primary* want —
same-individual neural↔independently-observed behavior with enough individuals/retest to beat the batch confound —
because that is the stated primary mission (RESTART §"two outcomes", #2).

### 1. Allen Visual Behavior — 2P  **(best overall for the primary want)**
- **Why #1:** 107 mice, a genuinely *learned* go/no-go task, and — decisively — the **same neurons tracked across
  3–11 days** via `cell_specimen_id`. That longitudinal same-cell design is the structural answer to the R2 batch
  confound: with neural test-retest you can model the *persistent individual component vs the session/batch
  component* directly (the decomposition R2 lacked), rather than relying on ≥N flies/date. 107 individuals also
  means the individual-vs-batch contrast is adequately powered (R2's fatal flaw was ~3 flies/date, MDE≈0.10).
- **Exact access path:**
  ```
  pip install allensdk
  from allensdk.brain_observatory.behavior.behavior_project_cache import VisualBehaviorOphysProjectCache
  cache = VisualBehaviorOphysProjectCache.from_s3_cache(cache_dir="<path>")
  ophys_experiments = cache.get_ophys_experiment_table()   # 326 FOVs
  cells = cache.get_ophys_cells_table()                    # cell_specimen_id across sessions
  ```
  (anonymous S3; AllenSDK handles the manifest). License = **Allen Institute Terms of Use** — free for research,
  cite the Allen Institute; not a standard CC license (flag to owner, but no reuse blocker for internal analysis).
- **Honest caveat:** "behavior" is task performance, not a stable innate trait like fly odor preference; and this
  is mouse cortex, not a whole small nervous system. It answers the *batch-confound methodology* want, not the
  synaptic-release/plasticity want.

### 2. IBL Brain-Wide Map  **(best for behavioral test-retest across many individuals; already OBRI-anchored)**
- **Why #2:** 139 mice, one standardized decision task, 12 labs — the strongest open **behavioral reliability /
  test-retest** structure in existence, and ephys avoids the GCaMP expression-scale confound entirely. OBRI's IBL01
  already showed the individual signal is real (+0.105) but non-transferable across time — so this set is proven to
  carry the individual↔behavior signal the mission needs, with a known, honest limit.
- **Exact access path:**
  ```
  pip install ONE-api iblatlas
  from one.api import ONE
  one = ONE(base_url='https://openalyx.internationalbrainlab.org', ...)  # public instance
  sessions = one.search(task_protocol='biasedChoiceWorld')
  ```
  Also mirrored on AWS Open Data Registry (`ibl-brain-wide-map`). License **CC-BY-4.0**.
- **Honest caveat:** spikes ≠ synaptic weights; sparse coverage per mouse; not imaging (no same-synapse read).

### 3. Flavell C. elegans brain-wide + behavior (DANDI 000776)  **(closest in SCALE to the fly prototype)**
- **Why #3:** same-individual **whole-circuit** neural + simultaneous behavior in a **small nervous system** with
  *identified* neurons (NeuroPAL) — the organism class where whole-brain reconstruction is actually tractable and
  the one most transferable from the fly-prototype design. 38 individuals, CC-BY-4.0, fully open.
- **Exact access path:**
  ```
  pip install dandi
  dandi download https://dandiarchive.org/dandiset/000776     # 38 NWB files, OpenAccess
  ```
  Neural `GCaMP images` + `BehavioralTimeSeries` are co-registered per NWB file (same worm).
- **Honest caveat:** spontaneous (not learned-task) behavior, **no behavioral test-retest**, no structure, no
  synaptic release — it gives same-individual neural↔behavior at circuit scale but not the batch-retest design nor
  the MEASREQ channel.

---

## DRAFT collaboration-request text — **DO NOT SEND (owner approval required for any external contact)**

These target the two measurements with **no open data**: (T3) plasticity-induction co-registered with
single-synapse release variance (the MEASREQ regime channel), and a sponsored same-individual neural+behavior
fly study with enough flies/batch + behavioral retest to beat the R2 confound. Text is a *draft only*.

### Draft A — Oertner / Dürst lab (presynaptic-LTP optical quantal; MEASREQ regime half)
> Subject: Data-reuse inquiry — iGluSnFR release probability before/after LTP induction (single-synapse)
>
> Dear Prof. Oertner and colleagues,
> We are a (private, non-publishing) computational group studying the *minimum measurement* needed to reconstruct
> a synapse's future learning trajectory, building directly on your Dürst 2022 Schaffer-collateral iGluSnFR
> dataset (which we use under CC-BY). Our analyses converge on one measurement gap we cannot fill from open data:
> a **single-synapse readout of how an induced long-term change (LTP/LTD) in release depends on that synapse's
> per-trial release variance** — i.e. optical quantal Pr measured *before and after* induction on the *same*
> bouton. Your presynaptic-LTP optical-quantal work is the one technique that captures this. Would you consider
> sharing the per-bouton pre/post release-probability time series (and, if available, the Ca-sweep calibration)
> for reuse? We would honor any license/embargo and add no identifying burden. We are happy to share our
> analysis protocol first.

### Draft B — Dittman / Vevea line (*Mol. Brain* 2020 iGluSnFR + LTP)
> Subject: Reuse of single-synapse glutamate-release data before/after LTP induction
>
> [Same body as Draft A, substituting the *Molecular Brain* 2020 "optical monitoring of glutamate release …
> changes following LTP induction" dataset; request per-synapse ΔF/F0 and release-probability pre/post HFS.]

### Draft C — de Bivort lab (sponsored same-individual fly neural+behavior, batch-confound-resolving)
> Subject: Sponsored extension of the odor-variability paradigm — more flies/imaging-batch + behavioral retest
>
> Dear Prof. de Bivort and colleagues,
> Your odor-variability dataset is the only same-individual fly neural+behavior resource we know of, and we have
> re-analyzed it carefully. Under a batch-controlled (leave-one-imaging-date-out) test, the individual
> neural→preference signal is an underpowered near-miss: with a median of ~3 flies/imaging date, individual
> identity cannot be separated from imaging-date batch, and ~85–92% of the individual "fingerprint" is explained
> by ROI-size / baseline-F expression proxies. A decisive study would need (a) **many more flies per imaging
> batch** (to power the within-date individual contrast), (b) **within-protocol behavioral test-retest** (a real
> reliability ceiling), and ideally (c) a per-individual physiological/synaptic variable co-registered with
> behavior. Would you be open to discussing a sponsored acquisition designed around these three requirements?
> (License/clarification: your hosted files carry no stated reuse license — we would also welcome a CC
> designation so the existing data can be reused cleanly.)

---

## HONEST BOTTOM LINE (the key finding, which sharpens the sponsored-study ask)

**No single open dataset fully satisfies the owner's want, and the two prototype-critical gaps are genuinely
open-data-blocked:**

1. **The MEASREQ Track-3 regime channel does not exist in open data.** No archive co-registers **plasticity
   induction (LTP/LTD) with single-synapse release variance on the same synapse.** The technique is published
   (Oertner/Dürst, *Mol. Brain* 2020, Enoki 2009, bioRxiv 2026) but the data is **PAPER-ONLY** → Draft A/B.
   Dürst (6997651) and Rossi (21554049) give release variance *without* induction; Allen SynPhys gives STP
   *without* quantal LTP. This is a clean, honest named blocker — the sharpened collaboration ask, not a reuse.

2. **For the primary want (same-individual neural↔behavior that BEATS the batch confound) in the FLY, nothing
   qualifies.** The only same-individual fly neural+behavior set (de Bivort) is *exactly* the batch- and
   expression-confounded one the prototype already exhausted. → Draft C sponsored-study ask.

3. **The want IS partially satisfiable if the owner accepts changing organism and "behavior" definition.** Three
   VERIFIED-ACCESSIBLE sets carry same-individual neural↔behavior with enough individuals/retest to *structurally*
   beat the batch confound — **Allen Visual Behavior 2P** (neural test-retest + learned task, 107 mice),
   **IBL** (behavioral test-retest, 139 mice, CC-BY), **Flavell worm** (circuit-scale same-individual, CC-BY) —
   but each trades away part of the want (mouse cortex not whole circuit; task-performance not a stable trait; no
   co-registered synaptic release). None supplies the synaptic-release/plasticity half simultaneously.

**Net:** the gap is not "we haven't found the dataset" — it is that **the single dataset the mission needs
(same-individual, whole-small-circuit neural + stable trait behavior + co-registered synaptic release/plasticity
with induction) is not posted anywhere open.** That absence is the finding, and it is precisely the sponsored /
collaboration acquisition the owner should scope (Drafts A–C).

---

*Prepared for owner review. No external contact made. No data downloaded beyond metadata/manifests; nothing
committed to `.research_data`. Links verified this run or re-confirmed against prior director spot-checks as noted
per entry.*

```
git add experiments/EXP-DATASCAN/DATASET_CATALOG.md
```
