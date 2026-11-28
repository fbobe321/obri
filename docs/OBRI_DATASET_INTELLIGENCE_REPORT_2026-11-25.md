# OBRI Dataset-Intelligence Report — Ranked (2026-11-25)

Owner directive (parallel dataset discovery + verification). 4 agents, read-only, small samples only, dedup-first, no account/login/bulk-download. Frozen receptor-sign run + B1 untouched. Per-source docs: `experiments/EXP-WORM/datasets/P{1,2,3,4}_*.md`.

## Ranked shortlist
| Rank | Source | Class | New? | Access | Best use |
|---|---|---|---|---|---|
| **1** | **Dryad copper-boundary** (Baskoylu & Flavell, 10.5061/dryad.w9ghx3g4v; 20 worms, ~200 MB, CC0) | **PARTIAL** | **genuinely NEW** | **BLOCKED** (Anubis anti-bot PoW wall + token-gated API — not bypassed) | **EXP-WORM-CU01** — the single recommended experiment (below) |
| 2 | DANDI 000981 chemosensory, both sexes (47 subj, 82 GB) | DUPLICATE / PARTIAL | dataset dup; generalization substrate net-new | reachable (streamed traces) | cross-sex response-model *generalization* — but gated by a **sex≡recording-batch confound** |
| 3 | DANDI 000776 Atanas/Flavell (38 worms, 1 TB) | DUPLICATE | dataset dup; new **F5 state** estimand | reachable (processed streamable) | EXP-WORM-STATE01 (within-individual neural-*state* sufficiency; caps at state-modulation, not plasticity/causal) |
| 4 | Simeon harmonized HF (~900 worms) | DUPLICATE-dominant | only Dag/Lin/Venkatachalam2024 new | reachable | scoped cross-lab **robustness** replication of SNSR-01 (confirmatory, not new mechanism) |
| 5 | NeuroSC developmental connectomes (Witvliet) | DUPLICATE (connectivity) / PARTIAL | contactome + 3D morphology new | partly BLOCKED (JS-gated) | structure-only prior/robustness resource; no new experiment |
| — | Leifer optogenetics (IEEE DataPort t6b0-bc36) | BLOCKED | NEW source | **BLOCKED** (free IEEE account/login required) | behavioral causal-sensorimotor benchmark (weak fit: no silencing, no neural readout) |

## ⭐ Single recommended executable experiment — EXP-WORM-CU01
**First real freely-moving aversive-navigation validation of the embodied digital worm** (beyond the stim-only / immobilized DANDI:001075 OBRI has relied on). On the copper-boundary data (genuinely new, CC0):
- **Task:** leave-one-worm-out (20 folds) **held-out** prediction of (a) the copper-boundary **reversal** (probability + latency) and (b) command/sensory **neural response** (AVA/RIM, ASH/ADL), from a **biologically-constrained sim driven ONLY by the worm's observable boundary-relative copper exposure** — no held-out neural traces as input.
- **Leakage-safety:** mismatched-worm control + trajectory-only null + NeuroPAL-only neural scoring; freeze + independent design review before any run (OBRI discipline).
- **Honest scope:** observational (NOT a silencing/intervention dataset); GCaMP calcium (not spikes); validates embodied sensorimotor prediction, NOT synaptic reconstruction.
- **Why it's the pick:** it's the only genuinely-new, high-value, *directly-mission-relevant* (embodied worm) item; it needs no owner-gated measured weights and no silencing; it tests whole-worm sensorimotor function — exactly the endpoint class the owner flagged as under-explored.

## Status: no READY source — the top item is BLOCKED on access, not science
The copper-boundary data is public-domain (CC0) but every download route is gated by an **Anubis proof-of-work anti-bot wall** (web) / a **bearer-token API** (programmatic). **CONFIRMED ACCESS-BLOCKED after a legitimate-route investigation** [843c6ab, no bypass]: Dryad API 401 bearer-token (control test — an old CC0 dataset returns the identical 401 → Dryad-wide token wall, NOT an embargo); preprint names only the Dryad DOI; Flavell lab page = Dryad-only; DataCite = no mirror (Dryad is the sole copy). No account-less, non-bypassing automated route exists. **To unblock (owner action, your choice):** cleanest = open the Dryad page in a browser, click Download (browser solves the PoW = *intended* flow), grab the smallest file `2023-03-30-01-cudata.h5` (~10 MB, file id 4707115) into a scratch path for read-only `h5py` inspection → promotes P1 PARTIAL→READY. Or:
1. Download **one ~10 MB `*-cudata.h5`** from the Dryad page in a browser and drop it on the fleet for read-only `h5py` inspection (cheapest; lets us verify the schema + run a 1-worm plumbing test), OR
2. Provide a Dryad API bearer token, OR
3. Authorize a JS-capable fetch (Playmwright/Chromium is available here) to solve the PoW — only if you're comfortable with that; I did not do it unprompted.

## Escalations (owner-gated access only — no science blocker)
- **Copper-boundary (rank 1):** unblock per above → then freeze + review → EXP-WORM-CU01.
- **Leifer optogenetics:** requires a free IEEE account/login (barred by the no-account rule) → owner-side login could export the CC-BY tar if you want the behavioral benchmark.

## Cross-cutting findings (carry into ORKB + registry)
- **Held-out contamination risk (P4):** the Simeon harmonized bundle *contains OBRI's held-out SNSR/CAUSAL-TWIN eval set* (Leifer2023 = DANDI:001075) + the Flavell set, resampled + relabeled. **ORKB ingestion (Phase 3) and any harmonized-data use MUST ingest by source-dataset tag and HARD-EXCLUDE Leifer2023 & Flavell2023 from dev/training splits; keep raw DANDI as the sole held-out truth.** Use only Dag/Lin/Venkatachalam2024 as fresh.
- **Dedup discipline worked:** 000776, 000981, and the connectome bundles were caught as DUPLICATEs before any re-work; the "no strictly-novel open-data mechanism" verdict is reconfirmed. The reframe holds: *particular designs on particular datasets* were exhausted — new **endpoints** (embodied sensorimotor CU01, internal-state STATE01, cross-lab robustness) are not.
- **Shared-pipeline watch-item:** copper-boundary and 000776 share the Atanas-2023 pipeline + Flavell lab — keep on the same side of any split and confirm no animal overlap before co-use.
