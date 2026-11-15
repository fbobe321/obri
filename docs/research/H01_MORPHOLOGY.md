# EXP-HUM04 — H01 human cortex morphology subset (structural priors)

**Date:** 2026-11-12 · **Track:** human cortical / structural-biology · **Compute:** light
(~42 MB download + parse, ~30 s on `.venv`) · **Status:** done (bounded subset).

**Honesty up front.** H01 (structure) and OBRI's functional recordings (DANDI 000023 ephys,
001336 organoid MEA, Allen MTG) are **different specimens**. This yields **population-level
priors only**, never same-circuit validation. It gives **morphology + per-node cell-class
labels**, **NOT connectivity** — the synapse graph needs BigQuery (deferred, out of scope).

---

## 1. What was acquired

Public GCS bucket `h01-release`, prefix
`h01-scripts-supplementary-files/prune_a_batch_of_skeletons_ig_parallel/20200916c3_skeletons_6class_plus_myelin/`.
Listed via the GCS JSON API; the thousands of `*.zip` objects are spatial **batches** of
segment skeletons (~0–430 MB each). Bounded subset downloaded to the gitignored
`data/raw/h01_skeletons/` (provenance + sha256 in `data-manifests/h01_skeletons_subset.json`):

| zip | size | role |
|---|---|---|
| `1038.zip` | 0.5 MB | tiny sample (format discovery) |
| `1037.zip` | 20.4 MB | small real batch |
| `1051.zip` | 21.0 MB | small real batch |

Raw EM (1.4 PB) was **not** touched.

## 2. Skeleton format (discovered by inspection)

- One **SWC** file per segment, named `<segment_id>.0.swc`. A 20 MB zip holds ~70k SWC files
  (many are tiny fragments — glia bits, myelin pieces, short neurite stubs).
- SWC columns: `n  type  x  y  z  radius  parent`. No header comments.
- The **`type` column encodes the H01 node-level cell-class label**, not the standard anatomy
  code in isolation:
  - `class  = type % 1000` → the **"6 classes"** (0..5),
  - `myelin = (type ≥ 1000)` → the **"+ myelin"** flag (1000..1005 mirror 0..5),
  - `type == -1` → **unlabeled** node (~78% of nodes are unlabeled tracing nodes).
- **Coordinates are in H01 segmentation voxel units.** The physical nm scale is **not** applied
  here (needs H01 volume metadata not fetched); `radius` values are quantized placeholders
  (16/32/64…), unreliable for soma detection. All metrics below are in **raw units**;
  proportional and topological priors are **scale-invariant** and transfer regardless.

## 3. Results — bounded subset (n = 142,274 skeletons; 1,680,408 nodes)

**Node labeling mix:** 22.1% of nodes carry a 6-class label (370,839 labeled); 3.6% of all
nodes are myelinated (59,795).

**Cell-class distribution (labeled nodes):**

| class | nodes | % of labeled | skeletons w/ class | dominant-class skeletons | within-class myelin-rate |
|---|---|---|---|---|---|
| 0 | 236,164 | **63.7%** | 101,720 | 98,325 | 16.9% |
| 1 | 68,956 | **18.6%** | 32,508 | 25,853 | 7.0% |
| 2 | 55,159 | **14.9%** | 17,096 | 14,865 | **26.4%** |
| 3 | 1,764 | 0.5% | 365 | 168 | 21.7% |
| 4 | 8,707 | 2.35% | 4,536 | 2,935 | 0.9% |
| 5 | 89 | 0.02% | 62 | 21 | 3.4% |

**Interpreting the 6 classes (hypothesis — the exact legend needs the H01 classifier metadata,
not fetched).** Myelin attaches to axons, so the within-class myelin-rate discriminates:
classes **0, 2, 3** carry essentially all the myelin (16.9 / 26.4 / 21.7%) and class 2 produces
the extremely branchy large arbors (top skeleton: 15,188 nodes, 1,872 branch points) → these are
**axon-like**. Classes **4** (0.9% myelin) and **1** (7%) are **dendrite/soma-like**
(dendrites are unmyelinated). This matches a standard SWC-style scheme
(0≈axon/neurite-bulk, 2≈axon arbor, 4≈apical dendrite, 1≈dendrite/soma) but is **not asserted**
as ground truth. For priors, the load-bearing, legend-independent facts are: **~64% of labeled
cable is one dominant myelinated-axon-bearing neurite class, ~1/3 is dendrite/soma-like, and
myelinated cable is a small (3.6%) but real fraction.**

**Morphology (raw units).** The full population is dominated by tiny fragments
(median 8 nodes). Restricting to a **neuron-scale subset (≥50 nodes, n = 2,216)** gives
reconstructed-arbor priors:

| metric (raw units) | p5 | p25 | median | p75 | p95 | max |
|---|---|---|---|---|---|---|
| cable length | 391 | 500 | **610** | 851 | 2,125 | 137,473 |
| branch points | 0 | 2 | **6** | 14 | 32 | 1,872 |
| endpoints | — | — | ~7 | — | — | 1,885 |
| bbox diagonal | 104 | 227 | **373** | 530 | 944 | 7,061 |

Endpoints ≈ branch points + 1 per arbor (as expected for trees). The distribution is heavy-tailed:
a few fully-reconstructed neurons (10³–10⁴ nodes) over a large mass of modest fragments.

Full machine-readable stats: `experiments/EXP-HUM04/h01_morphology_stats.json`.

## 4. Structural priors this gives OBRI's synthetic human neurons

1. **Cell-class / compartment proportions** for a human-cortex neurite population: a dominant
   (~64%) partially-myelinated axon-type class, ~1/3 dendrite+soma-type cable, and a small
   myelinated fraction (~3.6% of all nodes). Useful as a **population composition prior** when
   assembling synthetic N4 populations or sanity-checking generated class mixes.
2. **Morphological scale & topology** for an **N4 compartmental** model: the neuron-scale subset
   fixes realistic ranges for **branch-point count** (median ~6, heavy tail to 10²–10³ for full
   arbors), **endpoint count**, **cable length** and **spatial extent** (bbox diagonal), all in
   scale-invariant proportional form (and in raw units pending nm calibration). This bounds the
   compartment/segment budget and branching complexity a human compartmental model should span.
3. **Myelination prior:** myelin is confined to specific (axonal) classes at a low overall rate —
   a structural flag for where saltatory/conduction-delay modeling applies.

## 5. What it does NOT give (honest limits)

- **No connectivity.** Morphology ≠ synapse graph. Degree, synapse density, and circuit motifs
  require the H01 BigQuery connectivity tables (deferred, out of scope).
- **Different specimen.** H01 is not the source of OBRI's functional recordings → these are
  **population priors**, never same-circuit structure↔function validation (PRD §5; no
  mechanistic-reconstruction credit).
- **Physical scale uncalibrated.** Coordinates are in segmentation voxel units; absolute µm cable
  length / soma size need H01 volume metadata before any µm-level claim. Proportional/topological
  priors are unaffected.
- **Class legend unverified.** The 6-class ↔ anatomical-name mapping is a data-driven hypothesis
  (from myelination + branchiness signatures), not the H01 published legend.
- **Fragment-dominated.** Most segments are small partial skeletons; whole-neuron priors come
  only from the ≥50-node subset (n = 2,216 here), which is itself a bounded sample of 3 batches.
