# OBRI Brain Dataset Atlas (Track D)

**Date:** 2026-11-11 · **PRD:** v1.6 Workstream D · **Status:** first inventory (planning; nothing new downloaded)

> Goal: identify datasets that give useful information about **individual** neural
> representations, **repeated** responses, **functional change**, and **dynamics** — not
> to maximize bytes. All figures below are **approximate / from memory and MUST be verified**
> against the dataset's own documentation before any download (PRD §7.4). Nothing here is
> acquired yet; `data/raw` is at **55/100 GB**.

## Ranked candidates (for OBRI's questions)

| rank | dataset | participants × depth | res (spatial / temporal) | why it matters for OBRI | access / license | status |
|---|---|---|---|---|---|---|
| 1 | **NSD** (Natural Scenes Dataset) | 8 subj × very deep (~30–40 sessions, ~10k images ×3) | 1.8 mm / 1.6 s (7T), single-trial betas | the MindEye substrate; deep **individual** vision sampling; repeats → data-sufficiency + individuality | **NSD agreement** (we have it); partial local | **have** subj01+02 subset + stimuli |
| 2 | **BOLD5000** | 4 subj × deep (~5k images) | 3T, event-related | second deep-vision set; cross-dataset generalization of representations | OpenNeuro / CC — verify | inventory |
| 3 | **THINGS-fMRI / THINGS-data** | 3 subj × very deep (~8.7k object images) | 3T | deep object-concept sampling; semantic representations | public (THINGS initiative) — verify | inventory |
| 4 | **Natural Scenes 7T "deep" / Algonauts** | few subj, naturalistic | 7T/3T | benchmark alignment; shared eval | challenge terms — verify | inventory |
| 5 | **Narratives** (OpenNeuro ds002345) | ~345 subj × short, spoken stories | 3T / ~1.5 s TR, **time-series** | **language** representations; **broad** population; true time-series (not just betas) → temporal modeling | OpenNeuro CC0 | inventory |
| 6 | **StudyForrest** | ~20 subj, movie + audio | 3T/7T, time-series | **naturalistic movie** dynamics; multimodal (audio-visual) | OpenNeuro — verify | inventory |
| 7 | **Human Connectome Project (HCP)** | ~1200 subj × broad (+ task/movie in HCP 7T) | 3T/7T | **broad** population; functional connectivity; individuality across many people | HCP DUA (restricted) | inventory (access form) |
| 8 | **Courtois NeuroMod** | ~6 subj × *extremely* deep (movies, >100 h) | 3T, time-series | the deepest individual sampling; ideal for within-person stability + dynamics | registered access — verify | inventory |
| 9 | **Simultaneous EEG–fMRI** (e.g. OpenNeuro NODDI / naturalistic EEG-fMRI) | varies | fMRI + EEG | **cross-modal** dynamics; temporal (EEG) + spatial (fMRI) | OpenNeuro — verify | inventory |
| 10 | **UK Biobank (imaging)** | ~50k × shallow | 3T, mostly resting/structural | huge population; weak for individual *representation* (shallow, limited task) | **application + fee** (restricted) | low priority (access-gated, shallow) |

## Deep vs broad (PRD §7.2)
- **Deep** (NSD, BOLD5000, THINGS, NeuroMod): the right class for **individualized
  reconstruction, within-person stability, and change-through-experience** — OBRI's core
  questions. **Prioritize these.**
- **Broad** (Narratives, HCP, UK Biobank): useful for **shared representations / population
  variation / cross-person alignment** (MindEye-style pretraining needs several subjects).
- Neither replaces the other; MindEye-style pretraining wants *several* subjects (broad-ish)
  then deep fine-tuning on one (deep).

## Modality coverage vs OBRI's "beyond vision" goals (B3)
- **Vision:** NSD, BOLD5000, THINGS (strong, available).
- **Language/semantic:** Narratives (broad, time-series) — top pick for the first non-vision step.
- **Naturalistic/temporal dynamics:** StudyForrest, NeuroMod, Narratives — needed because NSD
  betas are trial-estimates, **not** continuous time-series (PRD §6: don't treat betas as
  time-series).
- **Cross-modal (EEG+fMRI):** simultaneous EEG-fMRI sets — future, for temporal grounding.

## Acquisition discipline (PRD §7.4 — enforced)
Before any download: (1) verify license + access; (2) confirm budget headroom
(now 45 GB free under 100 GB); (3) take the **minimum subset** for the experiment; (4) check
it isn't already local; (5) record provenance + checksums in `data-manifests/`; (6) resumable
downloads. **Do not** bulk-archive.

## Immediate acquisition backlog (ranked)
1. **pscotti/mindeyev2 bounded HF subset** (one subject's prepared voxels + shared eval +
   CLIP targets) for MindEye Stage 2–4 — *estimate size first*; likely the next download.
2. **Narratives** small subset (a few subjects, one story) — first language/time-series probe (EXP-NR03).
3. **BOLD5000 or THINGS** one subject — cross-dataset vision generalization (future).
Everything else: inventory-only until a concrete experiment needs it.

## Collaboration prospectus (PRD §7.3 — DRAFT ONLY; no outreach sent)
Candidate groups (public-channel, for *future* authorized outreach): MedARC/Stability (MindEye
authors — already open), the NSD team (Kay/Naselaris/Allen 7T), THINGS initiative, Courtois
NeuroMod, and naturalistic-language fMRI labs. For each: a concrete scientific reason
(deep individual sampling / cross-modal / longitudinal) would be drafted. **No unsolicited
emails or data requests will be sent without explicit authorization** (PRD §7.3).
