# Project V / OBRI
## 30-day neural reconstruction prototype

**Version 1.0 · November 21, 2026 · Owner: Frank Bobe III**

### Objective

Demonstrate whether sparse neural recordings from an individual fruit fly improve predictions of that fly's held-out odor choices. Produce a result someone else can rerun, a short demo grounded in the result, and enough evidence to decide whether to pursue a sponsored human-recording study.

Project V's long-term aim is non-destructive whole-brain emulation. This sprint tests one prerequisite: whether measurements from an individual recover behaviorally useful information beyond what a model can infer from the stimulus and population alone. The prototype takes priority over the pitch deck.

### Scope and constraints

- Use existing public recordings and the Project V harness. No wet lab, new animal recordings, or dependency on Neuralink data during the sprint.
- Work within current harness subscriptions and available local hardware. Run data audits and baselines on CPU. Use verified available GPUs for experiments that need them. Leave any in-flight SSC work on .20 undisturbed.
- Reuse the experiment registry, provenance manifests, and result reporting. Keep one primary dataset and one primary endpoint. Run independent tasks concurrently where the harness and hardware permit.
- Treat the previously discussed fly dataset as an unverified candidate. The experiment requires same-individual neural and behavioral measurements and a meaningful held-out unit. A population-level association alone cannot support the individual claim.

### Requirements

| ID | Requirement | Acceptance evidence |
|---|---|---|
| R1 | Verify dataset eligibility by Day 3, with one focused fallback search through Day 5. | Record source, license, version, checksums, fly IDs, neural–behavior linkage, acquisition order, sessions, conditions, and usable counts. Inspect the actual files. Document exclusions and whether recordings precede the choices to be predicted. |
| R2 | Freeze the evaluation before scoring held-out outcomes. | Commit a split manifest, primary endpoint, baseline definitions, recording budgets, minimum meaningful effect, and analysis plan. Keep held-out choice labels out of feature construction, normalization, model selection, and tuning. Split by session or independent trial block as supported. Keep adjacent or duplicated observations together. |
| R3 | Measure what the individual's recordings add. | Compare matched neural inputs against stimulus/population predictions and mismatched-fly inputs under the same held-out conditions. Match swaps on odor, protocol, and recording budget where feasible. Use the same test observations for paired comparisons. |
| R4 | Measure what the proposed model adds. | Compare against a strong regularized decoder using the same permitted inputs and tuning access. Fit the decoder first. Evaluate a compact dynamical model if the recordings support temporal modeling. Report any difference in input coverage or training budget. |
| R5 | Test reduced recording budgets. | Freeze a measurable budget axis, such as channels or recording duration. Evaluate full input and at least two reduced budgets using fixed masks or windows and repeated draws. Report per-fly outcomes, uncertainty, runtime, and GPU-hours where applicable. |
| R6 | Make the result reproducible and inspectable. | Supply a pinned commit, environment, acquisition and evaluation commands, machine-readable results, and one main figure. Verify the commands from a clean checkout. Package a 60–90 second visualization if results can support it. |

### Evaluation and decision

Use mean held-out log loss for trial-level binary choices when supported. If the files contain independent block-level choice counts, freeze a count-aware score and narrow the claim to block-level preference before fitting. Aggregate paired differences by fly and quantify uncertainty at the fly level. Report the number of independent flies and blocks alongside the scores. Very small samples support exploratory findings only.

- **Individual signal.** Call the individual-specific result positive only if matched measurements beat both the population and mismatched controls by the prespecified meaningful margin at the primary reduced budget, with uncertainty supporting the improvement. Keep the full score table and report mixed outcomes.
- **Model advantage.** Claim a Project V modeling advantage only if the model beats the strong decoder at equal budget or reaches a prespecified performance level using materially fewer measurements. If the decoder wins, keep the individual-signal result and pitch the next study around what the decoder and budget curve actually showed.
- **Data gate failure.** If no dataset qualifies by Day 5, document the missing identifiers, pairings, or independent outcomes. Deliver a blind synthetic recovery demo and a precise request for existing paired recordings. Label synthetic and exploratory results wherever shown.
- **Demo.** If the data support it, show two virtual flies under the same odor conditions with different predicted choice probabilities. Display held-out observations and scores alongside the replay. Describe the result as behavioral prediction from recordings. Evidence for learning transfer would require known learning histories and appropriate learning controls.

### Execution

| When | Deliverable |
|---|---|
| Days 1–5 | Public-data eligibility report, evaluation manifest, and a first runnable baseline on development data. Start the harness with file inspection and split validation. |
| Days 6–12 | Working matched, mismatched, and population controls. Reproduce the published association on development data where the inputs permit. |
| Days 13–22 | Finish model and budget sweeps on development data. Freeze the candidate and run the held-out evaluation once. Investigate implementation faults without tuning against the held-out results. |
| Days 23–30 | Run clean reproduction, finalize figure and demo, and write the evidence brief and proposed next experiment. Record a go, exploratory, or data-blocked decision. |

### Sponsored research proposal

**Target:** A 12-month Neuralink-sponsored Project V program at approximately **$500,000**, led full-time by Frank from Panama City, Florida. Planning allocation: **$250,000 guaranteed annual salary, $200,000 separately funded compute and research tooling, and $50,000 for benefits, overhead, and contingency.** Validate the last line during negotiation. Travel stays under 25%. Written funding, remote-work terms, and usable data access are conditions for going full-time.

**Data:** Request approved remote access to a fit-for-purpose subset of Neuralink's referenced 50,000-hour recording corpus inside Neuralink's environment. Access remains a proposal. The first experiment requires sessions linked across time for the same participants, usable task labels or calibration targets, and an agreed decoder benchmark. Seek broader approved access if the pilot shows value and additional coverage can answer a defined question.

**First 90 days:** Test whether subject-specific modeling reduces calibration needed on later sessions at a fixed decoding performance target. Compare with Neuralink's agreed baseline on the same sessions and calibration budgets. Set the target and success margin together before evaluation. Report decoding performance, calibration time or labeled sample count, and compute cost. Structure the 90-day review as a scientific milestone within the proposed annual commitment.

**Pitch:** Lead with the demo and held-out scorecard. Follow with the 90-day test, the data access it needs, what the annual budget buys, and the decision the pilot enables. Use the actual fly outcome to support the ask.

---

## Harness operating notes (director annotations, not part of owner PRD)

- **Prototype-first.** The 30-day individual-fly prototype is the priority deliverable; the Neuralink pitch deck is built *from* its evidence and is prepared only — **no Neuralink outreach/contact without explicit owner approval** (standing constraint).
- **Alignment.** This prototype is the concrete test of the Program-F biological-reconstruction-gap thesis (does individual measurement add behaviorally-useful information beyond stimulus + population?). It supersedes B1–B5 SNN benchmark work as the primary focus; let in-flight benchmark jobs finish, do not start new ones that compete for the gating effort.
- **Honesty gates (per feedback_obri_reconstruction_rigor):** no "proved" on synthetic; held-out output + uncertainty; the mismatched-fly (wrong-individual) control is the key test; in-silico ≠ biological; population-level association alone cannot support the individual claim.
- **Hard gate.** R1 is a genuine gate: if no dataset with same-individual paired neural+behavioral odor-choice measurements and a meaningful held-out unit qualifies by Day 5, pivot to the labeled synthetic-recovery demo + a precise paired-recording request. Do not stretch a population-level dataset into an individual claim.
