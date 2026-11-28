# HBCI00 — Program B Dataset Selection & Access Verification (M1)

**Date:** 2026-11-17 · **PRD:** v2.3 Program B (open human neural recording data) · **Agent:** OBRI Agent B (recon)
**Evidence class:** `data_characterization` — access verification + licensing + suitability recon. **NOT modeling, NOT a bulk download.**
**Discipline:** bounded metadata/manifest queries + ONE proven bounded sample fetch per download pipeline. No PII copied. No DUA bypassed. No redistribution.

> Milestone M1 gates all of Program A/B. This report qualifies the BrainGate lead, discovers and ACCESS-VERIFIES
> alternatives (DANDI / Zenodo / CRCNS), and proposes a flagship for NL02 (missing-channel reconstruction) and
> NL03 (session-to-session stability) with an honest evidence ceiling.

---

## TL;DR

- **BrainGate raw-vs-summary verdict (user's explicit caution): RESOLVED.** The Dryad set is **NOT merely
  electrode-performance statistics**. It contains **per-session processed neural recordings** — binned
  threshold-crossing features (6 thresholds, 10 ms bins) + mean spike waveforms (yield), and **spike-band
  power + threshold crossings + cursor/target/trial task data** (decoding) — for **every** included session.
  It is **real longitudinal per-session neural activity**, but as **processed/binned features, NOT raw
  broadband**. Do not overstate as "raw"; do not understate as "summary stats."
- **Recommended flagship: BrainGate Dryad** (`doi:10.5061/dryad.x0k6djj1h`, **CC0**, human, 729 multi-day
  decoding sessions + 2,289 yield sessions, 96/192 intracortical channels, task labels). Directly fits NL02 + NL03.
- **Scriptable companion / method-dev substrate: O'Doherty–Makin NHP reach** (Zenodo `10.5281/zenodo.583331`,
  **CC-BY**, fully open REST, ~140 MB/session, **calendar-dated** genuine multi-day same-monkey sessions).
- **DANDI download pipeline PROVEN** end-to-end (HTTP 206 + HDF5 magic bytes from S3, no auth).
- **Access ceiling = decoding / motor-state estimation. NOT memory, NOT mind upload.**

---

## 1. BrainGate (Dryad `doi:10.5061/dryad.x0k6djj1h`) — the lead, qualified

**Title:** *Data from: Performance of intracortical microelectrode arrays in people with implanted
brain-computer interfaces over a 20-year period* · **Version 6, published 2026-09-09** · **License: CC0-1.0.**
**Authors:** Hahn, Stein, BrainGate Consortium, Donoghue, Simeral, Hochberg, **Willett** (Stanford/Brown/MGH).
**Associated paper:** Hahn et al., *Long-term performance of intracortical microelectrode arrays in 14 BrainGate
clinical trial participants* (medRxiv 2025.07.02.25330310; accepted **Nature Medicine** 2026).

### What it actually contains (file list verified via public Dryad API, no auth)

| Group | Files | Size range | What's inside each `.mat` |
|---|---|---|---|
| **Decoding** | `decoding_T2,T3,T5,T6,T7,T8,T9,T10,T11.tar.gz` (9 participants) | 616 MB – **21.2 GB** | `participant_id`, `post_implant_day`, `bin_size`, `electrodes`, **`cursor_position` (n×2)**, **`target_position` (n×2)**, `blocks`, `trials` (movement-attempt 'go' periods), `neural` = **spike-band power `sbp` (µV²)** + threshold crossings `tx_3..tx_5_5`, shape `n_time_bins × n_electrodes` |
| **Yield** | `yield_A1,S1,S2,S3,T1,T2,T3,T5,T10,T11.tar.gz` (14 participants) | 9.5 MB – 1.44 GB | `participant_id`, `post_implant_day`, `bin_size (0.01s)`, `electrodes`, `firing_rates`, **`spike_waveforms` (mean snippets, 15 kHz)**, `neural` = threshold crossings `tx_3/tx_3_5/tx_4/tx_4_5/tx_5/tx_5_5` (counts/10 ms bin). *No behavior.* |
| Docs | `README.md` (20 KB) | — | scipy `loadmat(..., simplify_cells=True)` Python example |

- **Total: ~83 GB** across 20 files. **Channels:** up to 96/array, up to **192** dual-array. **Binning:** 10 ms.
- **Sessions:** **2,289 yield** (14 participants, 20 arrays) + **729 decoding** (9 participants, 14 arrays).
- **Genuinely multi-day, same subject: YES.** Indexed by `post_implant_day` (e.g. day 294 … day 2218),
  **up to ~7.6 years per participant**, 20 years across the cohort. (De-identified: post-implant day only,
  no calendar dates.)
- **Raw vs processed:** **processed/binned features only** — **no raw broadband voltage**; mean spike snippets only.

### Access verification (honest)
- **Metadata + full manifest:** ✅ VERIFIED via public Dryad API v2 (no auth).
- **Landing page:** ✅ published & publicly downloadable (CC0) since 2026-09-09; website offers per-file +
  "select up to 11 GB for zip" download.
- **Scripted REST download:** ⚠️ **BLOCKED** — `GET /api/v2/files/{id}/download` → **HTTP 401** ("must have
  current bearer token"); `/downloads/file_stream/{id}` → **HTTP 403** (ELB). This is a **download-mechanism
  gate (website session/zip flow), NOT a DUA or licensing gate** — the data is CC0 and open to everyone. A
  scripted pull needs the Dryad website download flow / download client to mint a session token.
- **Verdict: ACCESSIBLE (CC0, open).** Bounded programmatic acquisition needs the Dryad session flow.

### Bounded acquisition plan (NOT the 83 GB whole)
1. `yield_T3.tar.gz` (61 MB) or `yield_S2.tar.gz` (9.5 MB) → validate the `.mat` schema.
2. `decoding_T3.tar.gz` (**616 MB**, smallest decoding archive) → first NL02/NL03 run.

---

## 2. Verified alternatives (DANDI / Zenodo) + the gated archive (CRCNS)

| Rank | Dataset | Species | Multi-day same-subject | License | Access verified | Size |
|---|---|---|---|---|---|---|
| 1 | **BrainGate Dryad** (flagship) | human | ✅ 729 decoding + 2289 yield | **CC0** | manifest ✅ / scripted ⚠️ website-gated | 83 GB |
| 2 | **O'Doherty–Makin NHP reach** (Zenodo 583331) | macaque | ✅ **calendar-dated** (indy_2016…/2017…) | CC-BY | ✅ open REST, 47 files, ~140 MB each | 24 GB |
| 3 | **AJILE12** (DANDI:000055) | **human** | ✅ sub-01/02/03 × multiple `ses-*` | CC-BY | ✅ DANDI S3 pipeline proven | 846 GB |
| 4 | **MC_RTT** (DANDI:000129) | macaque | ✗ single session | CC-BY | ✅ **PROVEN** (206 + HDF5) | 51 MB |
| 5 | **MC_Maze** (DANDI:000070, Churchland) | macaque | ✗ pop-dynamics bench | CC-BY | ✅ DANDI pipeline | 53 GB |
| — | **CRCNS** | mostly animal | varies | per-set + **DUA** | ⛔ free account + DUA — **not accessed** | — |

**DANDI access PROVEN end-to-end:** a range `GET` of a MC_RTT asset followed the DANDI API → presigned
`dandiarchive.s3.amazonaws.com` URL and returned **HTTP 206 Partial Content** with valid HDF5 magic bytes
(`\x89HDF\r\n\x1a\n`), **no auth**. OBRI can retrieve DANDI/Zenodo data programmatically today.

**AJILE12 (best human alternative):** 12 subjects, naturalistic human **ECoG + pose**, verified
multi-session-per-subject (sub-01 ses-5/ses-7; sub-02 ses-3/4/5/6; sub-03 ses-3/4). **Very large**
(~10–16 GB/session) → bounded/streamed subset only; naturalistic → weak task labels.

**O'Doherty–Makin (best scriptable multi-day):** raw broadband + sorted spikes, M1(±S1) Utah arrays, 96/192 ch,
continuous self-paced reaching with kinematics; **47 calendar-dated same-monkey sessions**, ~140 MB each →
ideal immediately-scriptable NL02/NL03 substrate.

**CRCNS:** recorded as a **gate** (free registration + signed Data Use Terms). **Not bypassed, not accessed.**
No single standout human multi-day intracortical-BCI set there that beats BrainGate; revisit only if an approved
design needs a specific CRCNS set (owner obtains account + accepts DUA).

---

## 3. Flagship recommendation for NL02 / NL03

**Primary flagship: BrainGate Dryad.** Human-first (Program B mandate), **CC0** (no DUA), genuinely multi-day
same-subject, task-labeled, 96/192 intracortical channels.
- **NL02 (missing-channel reconstruction) — STRONG.** Within a decoding session, hold out a subset of
  electrodes and reconstruct their binned `tx`/`sbp` features from the rest; real cross-day channel loss /
  declining yield (documented in the yield set) gives an authentic missing-channel regime.
  *Honesty:* reconstructing a missing **electrode channel** ≠ reconstructing a missing **neuron/synapse**.
- **NL03 (session-to-session stability) — STRONG.** 729 decoding sessions across the **same identified
  participants** over up to 7.6 years = genuine multi-day sessions for stability / decoder-transfer.
  **Safeguard:** use the provided session files as-is; **never fabricate sessions by splitting one recording.**

**Scriptable companion: O'Doherty–Makin NHP (Zenodo).** Because BrainGate's per-file download is
website-session-gated and its decoding archives are large, build and validate the NL02/NL03 pipeline on the
fully-open, ~140 MB/session, calendar-dated NHP set first, then run the human flagship once one small BrainGate
archive is pulled via the website flow. (Cross-species replication is a plus, not a substitute — Program B is
human-first.)

**Evidence ceiling (never collapsed):** `held_out_biological_prediction` → `cross_session_biological_generalization`
— **decoding / motor-state estimation of movement intention (cursor kinematics)**. This is **NOT** memory,
personality, or `individual_specific_memory_state_preservation`, and implies **no mind-upload claim**.

**Known confounds to carry into M2+:** closed-loop cursor control means neural features are partly shaped by
the online decoder (confound for pure-representation claims); processed binned features only (no broadband);
de-identified post-implant-day index (no calendar spacing within BrainGate); small clinical-trial N with
non-stationary electrode yield.

---

## 4. Access blockers (for director audit)

1. **BrainGate Dryad** — scripted REST download 401/403; use the Dryad **website** per-file/zip flow (CC0, open,
   no account). *Not a DUA.* Fetch ONE small archive (`yield_T3` 61 MB, then `decoding_T3` 616 MB).
2. **AJILE12 (DANDI:000055)** — open but ~10–16 GB/session; stream/partial-read a bounded subset.
3. **CRCNS** — free account + DUA; not accessed in this recon.

## 5. Safeguards applied
Genuine multi-session only (no split-into-fake-sessions); channel-reconstruction ≠ neuron/synapse;
decoding ≠ memory; no PII copied into artifacts; no DUA bypassed; CC0/CC-BY terms respected; bounded
samples only (no bulk download). All access outcomes recorded verbatim, including the 401/403 blocker.

**Machine-readable provenance + access-verification results:** `experiments/EXP-HBCI00/dataset_candidates.json`.
