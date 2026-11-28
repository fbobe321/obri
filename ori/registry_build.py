"""Build the OBRI self-experiment registry (the scientific-memory SEED).

Parses OBRI's OWN work into structured, provenance-linked records and writes:
  - ori/registry/experiments.jsonl   (one record per scoreboard experiment)
  - ori/registry/findings.jsonl      (atomic established claims, linked to exp)

Source of truth = docs/SCOREBOARD.md (PRD v1.8 section 13 living record), plus
the experiments/EXP-*/result_*.json artifacts and docs/research/*_RESULTS.md.

Faithfulness rules (non-negotiable, per docs/PRD_ORI.md):
  * Evidence classes are NEVER upgraded beyond what the scoreboard states.
  * Negative / mixed results are first-class records, not failures to hide.
  * Every record carries the source file path(s) it was extracted from.
  * A claim MADE BY A PAPER is distinguished from a result REPRODUCED BY OBRI;
    the registry here records OBRI's OWN experiments only (findings.jsonl marks
    `obri_result: true`), external literature lives in literature.jsonl.

Run:  .venv/bin/python -m ori.registry_build
"""

from __future__ import annotations

import json
import os

from ori.provenance import EVIDENCE_CLASSES, VERDICTS, content_hash

HERE = os.path.dirname(os.path.abspath(__file__))
REG = os.path.join(HERE, "registry")
SB = "docs/SCOREBOARD.md"  # primary source for almost every row

# ---------------------------------------------------------------------------
# Dataset identifier catalogue (only datasets OBRI actually uses; names are
# descriptive, not fetched -- the authoritative metadata lives in
# literature.jsonl which resolves the DANDI/Zenodo/DOI records via real APIs).
# ---------------------------------------------------------------------------
DS = {
    "DANDI:001075": "C. elegans neural signal propagation atlas (Randi/Leifer 2023)",
    "DANDI:001425": "BraiDyn-BC mouse cued-lever-pull wide-field calcium",
    "DANDI:001850": "Human organoid MEA + GCaMP8s co-registered",
    "DANDI:001336": "Human organoid MEA stimulation",
    "DANDI:000727": "Fly whole-brain GCaMP6f volumetric calcium",
    "DANDI:000289": "Fly EPG heading / central-complex calcium (visual cue)",
    "DANDI:001869": "Fly loom-stimulus volumetric calcium",
    "DANDI:000402": "MICrONS mouse visual cortex functional (2P) NWB",
    "DANDI:000021": "Allen Visual Coding Neuropixels (Brain Observatory 1.1)",
    "DANDI:000022": "Allen Functional Connectivity Neuropixels",
    "DANDI:000055": "AJILE12 human intracranial ECoG + pose (multi-day)",
    "DANDI:000023": "Human Patch-seq single-neuron ephys",
    "DANDI:000129": "MC_RTT NHP motor cortex random-target reach",
    "Zenodo:19231045": "Fish1.5 larval-zebrafish CLEM (EM + calcium, same animal)",
    "Zenodo:583331": "O'Doherty-Makin NHP reach (96ch Utah, multi-day)",
    "Dryad:dryad.x0k6djj1h": "BrainGate human intracortical BCI (multi-session)",
    "CAVE:minnie65_public": "MICrONS EM connectome / coregistration (token-gated)",
    "CAVE:lichtman_zebrafish_hindbrain": "Fish1.5 full-volume connectome (auth-gated)",
    "connectome:Shiu630": "Shiu et al. FlyWire-630 whole-brain LIF reference model",
    "connectome:FlyWire783": "FlyWire 783 connectome annotations",
    "connectome:Cook2019": "Cook 2019 C. elegans hermaphrodite connectome",
    "synthetic": "In-silico ground-truth generator (no external data)",
    "summary:Yamada2024": "Yamada 2024 KC->MBON cAMP/cGMP summary scalars",
    "summary:Stahl2022": "Stahl 2022 gamma1->gamma5 GRAB-ACh gradient (summary)",
    "summary:Handler2019": "Handler 2019 timing->sign plasticity curve (summary)",
    "lit:BWSI05": "27-source preservation / information-loss literature review",
}


def E(id, title, question, datasets, method, metric, evidence_class, verdict,
      limitation, commit, sources, program, status):
    assert evidence_class in EVIDENCE_CLASSES, (id, evidence_class)
    assert verdict in VERDICTS, (id, verdict)
    rec = {
        "id": id,
        "title": title,
        "question": question,
        "datasets": [{"id": d, "name": DS.get(d, d)} for d in datasets],
        "method_summary": method,
        "primary_metric": metric,  # {name, value, ci?} or {name, value}
        "evidence_class": evidence_class,
        "verdict": verdict,
        "key_limitation": limitation,
        "commit": commit,
        "program": program,
        "status": status,
        "source_paths": [SB] + list(sources),
    }
    rec["content_hash"] = content_hash({k: rec[k] for k in rec if k != "content_hash"})
    return rec


# M() metric helpers
def M(name, value, ci=None):
    m = {"name": name, "value": value}
    if ci is not None:
        m["ci"] = ci
    return m


EXPERIMENTS = [
    # ===================== CAUSAL-TWIN (P0, running) =====================
    E("EXP-CELEGANS01",
      "C. elegans causal twin: held-out stimulated-neuron-identity prediction",
      "Does a connectome-constrained reconstruction predict responses to WITHHELD "
      "stimulated-neuron identities, beating strong non-connectomic baselines?",
      ["DANDI:001075", "connectome:Cook2019"],
      "Signed calcium-propagation twin P=(I-alphaA)^-1 - I (GABAergic=inhibitory), "
      "fit on TRAINING only, frozen+reloaded no-refit; 29 withheld whole stim "
      "identities; paired-bootstrap vs stimulus-only / degree-null / empirical library.",
      M("amplitude Spearman (twin)", 0.074, [0.032, 0.113]),
      "causal", "negative",
      "Twin does NOT beat the stimulus-only baseline (-0.055 [-0.116,+0.006], CI incl 0) "
      "=> FALSIFIED as a causal twin; it only beats a degree-randomized null (+0.048 "
      "[0.015,0.085]). No behavioural/neuromodulatory state recorded; calcium != spikes; "
      "Cook = cross-individual generic. PENDING independent review.",
      "3d366cd", ["experiments/EXP-CELEGANS01/result_celegans01.json",
                  "docs/research/CELEGANS01_RESULTS.md"],
      "CAUSAL-TWIN", "done_pending_review"),

    E("EXP-CELEGANS00",
      "C. elegans causal-twin qualification (held-out-intervention feasibility)",
      "Is a held-out WHOLE-stimulated-neuron-identity causal test feasible on DANDI 001075?",
      ["DANDI:001075", "connectome:Cook2019"],
      "Access + scientific-gate qualification (no modeling); censused held-out "
      "intervention structure, identity labels, and connectome routes.",
      M("distinct named stimulated identities (1/5 sample)", 144),
      "qualification", "positive",
      "Gate PASSED, no hard blockers; ~1/3 stims have unlabeled target (discarded, "
      "not imputed). Data-characterization only, no modeling.",
      "de843c7", ["docs/research/CELEGANS00_QUAL.md"], "CAUSAL-TWIN", "done"),

    E("EXP-FISH00",
      "Fish1.5 structure-to-function qualification (same-animal zebrafish CLEM)",
      "Is a structure->function test runnable on Fish1.5, what is open vs auth-gated, "
      "and how reliable is the same-animal registration?",
      ["Zenodo:19231045", "CAVE:lichtman_zebrafish_hindbrain"],
      "Data characterization + access qualification (no modeling) on the bounded "
      "301-neuron circuit; registration-reliability gate defined as make-or-break.",
      M("runnable now on open data", "VALID (301-neuron circuit, gated on registration check)"),
      "qualification", "positive",
      "Synapses are PREDICTED (size != functional weight); calcium != spikes; "
      "OBSERVATIONAL (no perturbation) -> honest axis = held-out responses, NOT "
      "held-out interventions. Full volume needs admin-created CAVE account (owner).",
      "b5257a0", ["docs/research/FISH00_QUAL.md"], "CAUSAL-TWIN", "done"),

    # ===================== PRD v2.3 real biological data =====================
    E("EXP-ANAT00",
      "MICrONS access + same-neuron structure/function link (M1)",
      "What MICrONS data is accessible+licensed, and is functional activity linked to "
      "the SAME EM-reconstructed neurons?",
      ["DANDI:000402", "CAVE:minnie65_public"],
      "Bounded access probes; license verification; coregistration census.",
      M("coregistered neurons (functional<->EM)", "~14k-15k (CC-BY-4.0 verified)"),
      "qualification", "positive",
      "Same-synapse = NO (EM gives structure only, weight NOT measured). Full "
      "coregistration/synapse/digital-twin tables need a free CAVE token (owner action).",
      "a5ea991", ["docs/research/ANAT00_MICRONS_ACCESS.md"], "v2.3", "done"),

    E("EXP-ANAT01-ANAT02",
      "MICrONS anatomy->function (like-to-like rule; connectivity vs nulls)",
      "Does measured anatomy predict function in REAL cortex (like-to-like wiring; "
      "connectivity->activity vs competent nulls)?",
      ["DANDI:000402"],
      "Token-free tier: 200-pair coregistration + digital-twin readout embeddings; "
      "partial-Spearman like-to-like; anatomy-ridge vs brain-area baseline; nulls.",
      M("ANAT01 func-sim vs soma-dist Spearman", -0.206, [-0.260, -0.159]),
      "held_out_biological_prediction", "mixed",
      "Real biological connectivity test is DATA-BLOCKED without a CAVE token; "
      "ANAT02 anatomy advantage +0.026 CI incl 0 (preserved negative). Pipelines "
      "validated synthetically. ANAT01 pair-level p RETRACTED as pseudoreplicated "
      "(cluster-bootstrap CI [+0.014,+0.032] is the sole inference).",
      "68217f6", ["docs/research/ANAT01_ANAT02_RESULTS.md",
                  "docs/research/V23_REALDATA_REVIEW.md"], "v2.3", "done"),

    E("EXP-NL01-NL02-NL03",
      "Real-recording reconstruction: population decode, missing-channel, cross-day",
      "Can neural info be represented, missing channels reconstructed, and "
      "representations stay stable across sessions, on REAL NHP recordings?",
      ["Zenodo:583331"],
      "Macaque Indy 96ch Utah + cursor; 4 genuine multi-day sessions (bounded reads); "
      "sqrt-rate velocity decode; factor-analysis missing-channel; cross-day transfer.",
      M("NL02 missing-channel reconstruction R2", 0.184, [0.158, 0.210]),
      "cross_session_biological_generalization", "mixed",
      "Within-day decode strong (R2 0.48) and missing-channel beats floors, but "
      "week-apart naive transfer FAILS (R2 -0.315 on ONE week-apart session [review "
      "MAJOR]). Ceiling = DECODING / motor-state only, NOT memory; unit != neuron.",
      "3ffbdab", ["docs/research/NL01_NL02_NL03_RESULTS.md",
                  "docs/research/V23_REALDATA_REVIEW.md"], "v2.3", "done"),

    E("EXP-NL04",
      "Cross-day decoder checkpoint stabilization (frozen/align/calib/retrain)",
      "Can a decoder CHECKPOINT recover the NL03 cross-day transfer failure?",
      ["Zenodo:583331"],
      "Day-0 checkpoint {session-indep latent decoder + session-dep PCA subspace + "
      "uncertainty}; 4 transfer regimes, held-out new-day eval, bootstrap CIs.",
      M("week-apart small-recalibration R2 (76% of retrain ceiling)", 0.288),
      "cross_session_biological_generalization", "mixed",
      "Unsupervised alignment recovers ADJACENT days but FAILS week-apart (makes it "
      "worse); week-apart needs ~30s supervised recalibration of the latent MAP. "
      "Subject-independent transfer DATA-BLOCKED (single monkey). Decoding, not memory.",
      "b6ee7a5", ["docs/research/NL04_RESULTS.md"], "v2.3", "done"),

    E("EXP-HBCI00",
      "Human BCI dataset selection for missing-channel + session-stability (M1)",
      "Is there a REAL, accessible, licensed multi-session human BCI dataset for "
      "NL02 (missing-channel) + NL03 (session-stability)?",
      ["Dryad:dryad.x0k6djj1h", "Zenodo:583331", "DANDI:000129", "DANDI:000055"],
      "Access probes + license verification across Dryad/DANDI/Zenodo/CRCNS.",
      M("BrainGate decoding sessions / participants", "729 / 9 (CC0-1.0 verified)"),
      "qualification", "positive",
      "BrainGate is processed neural activity (not raw broadband), CC0, but scripted "
      "download hits a website-session gate (owner one-step fetch). MC_RTT access "
      "PROVEN end-to-end. Closed-loop features partly decoder-shaped (confound).",
      "b992f17", ["docs/research/HBCI00_DATASET_SELECTION.md"], "v2.3", "done"),

    E("EXP-NL-AUDIT",
      "Neuralink public-research audit (data usability + decoder methods)",
      "Is Neuralink's public data usable+licensed, is Datarepo useful, and what "
      "decoder methods transfer to OBRI?",
      ["Zenodo:583331"],
      "Audit only (no download, no bypass); license + artifact inspection; decoder "
      "literature survey (citations verified, numbers pending full-text).",
      M("Compression Challenge dataset usable?", "NO (single-channel WAV, identity stripped; no license)"),
      "qualification", "mixed",
      "Hard blocker correctly refused; OBRI already holds a superior authorized NHP "
      "substrate. Latent-alignment decoder family (NoMAD/Degenhart) directly targets "
      "NL03's week-apart negative -> motivated NL04. Decoder numbers PENDING.",
      "57d93d2", ["docs/research/NEURALINK_AUDIT.md"], "v2.3", "done"),

    E("EXP-AJILE12",
      "Human ECoG cross-session frozen movement-state decoder (M3 human)",
      "Does a FROZEN human-ECoG movement-state decoder checkpoint generalize "
      "ZERO-SHOT across days?",
      ["DANDI:000055"],
      "MOVE-vs-REST band-power (6 bands x 20ch, CAR), ridge/LDA; 3 subjects x 2 "
      "different-day sessions; zero-shot transfer + small unlabeled calibration.",
      M("cross-session frozen zero-shot AUC", 0.541),
      "cross_session_biological_generalization", "negative",
      "UNDERPOWERED: within-day baseline AUC 0.612 barely clears chance, so this is "
      "'no evidence FOR transfer', NOT 'transfer impossible' (N~40 events, 20ch, 3 "
      "subjects). Reviewed, verdict stands (0 blocker / 0 major).",
      "d330bef", ["docs/research/AJILE12_RESULTS.md",
                  "docs/research/AJILE12_REVIEW.md"], "v2.3", "done"),

    E("EXP-LEARN00",
      "Learning-state dataset qualification (across-learning structure) (M1)",
      "Does DANDI 001425 have GENUINE same-subject across-learning structure with "
      "separable confounds?",
      ["DANDI:001425"],
      "Access + data characterization; verified across-day resting probes + dual-"
      "wavelength isosbestic control; named the drift/bleaching confound axis.",
      M("mice with genuine across-learning structure", "25/25 (CC-BY-4.0 verified)"),
      "qualification", "positive",
      "Mesoscale region-level, observational, motor-skill (not declarative). Central "
      "threat: drift/bleaching runs along the SAME across-day axis as learning.",
      "6815eb7", ["docs/research/LEARN00_ACCESS.md"], "v2.3", "done"),

    E("EXP-LEARN01",
      "Learned-state checkpoint recovery from task-OFF resting-state",
      "Can a persistent per-subject learned-state checkpoint inferred ONLY from "
      "task-OFF resting-state activity predict withheld-later behavior?",
      ["DANDI:001425"],
      "25-subject gate + 12-subject modeling; resting-state 44-region dF/F latent; "
      "4-discriminator confound battery incl. UV-isosbestic + session-index decoy.",
      M("LOSO with-latent vs no-state baseline R2", -0.012, None),
      "held_out_biological_prediction", "negative",
      "RIGOROUS HONEST NEGATIVE: all 4 confound discriminators FAIL; latent HURTS vs "
      "no-state baseline and is indistinguishable from UV drift. Scope: 'not "
      "recoverable BY THIS DESIGN/TARGET', NOT 'learned-state does not persist'. Reviewed.",
      "9d2ab67", ["docs/research/LEARN01_RESULTS.md",
                  "docs/research/LEARN01_REVIEW.md"], "v2.3", "done"),

    E("EXP-LEARN02",
      "Stronger learning-state target gate (task-evoked maps)",
      "Does DANDI 001425 permit a BETTER learning-state target than LEARN01's weak "
      "day-success-rate (hard gate before compute)?",
      ["DANDI:001425"],
      "5-condition gate on single-trial task-evoked 44-region dF/F maps; signal / "
      "separation / learning-distinction / differs-from-LEARN01 / persistence.",
      M("gate (c) learning-distinction vs UV-drift control", "FAIL (blue |slope| 0.021 < UV 0.034)"),
      "qualification", "negative",
      "Clean STOP: step 2 not run, no learning claim manufactured. Signal + "
      "persistence PASS (subject-identifiability 6x chance, echoes IBL01) but the "
      "learning-specific across-day component is not separable from UV drift. Reviewed.",
      "fdfdf21", ["docs/research/LEARN02_RESULTS.md",
                  "docs/research/LEARN02_REVIEW.md"], "v2.3", "done"),

    E("EXP-IBL00",
      "IBL Brain-Wide Map access + same-animal repeated-recording verdict (M1)",
      "Is IBL BWM publicly accessible, are there SAME-ANIMAL repeated recordings, and "
      "what is the feasible checkpoint-stability experiment?",
      [],
      "Bounded ONE-api queries; trajectory inspection for 3 subjects; license verify.",
      M("same-neuron chronic tracking available?", "NO (acute, fresh insertion/day)"),
      "qualification", "positive",
      "Same-animal multi-session YES but same-NEURON chronic tracking NO (recordings "
      "acute) -> literal same-neuron checkpoint DATA-BLOCKED on IBL; feasible test is "
      "population/representation-level. CC-BY-4.0 verified.",
      "a145ced", ["docs/research/IBL00_ACCESS.md"], "v2.3", "done"),

    E("EXP-IBL01",
      "Region-representation stability: shared vs individual-specific",
      "Which neural representations are reproducible across individuals/sessions/"
      "regions, and how much is SHARED vs INDIVIDUAL-specific?",
      [],
      "IBL BWM repeated-site, 8 insertions at canonical coord; decode stimulus side; "
      "within-session vs leave-one-animal-out frozen transfer; pseudo-session null.",
      M("LP within-session AUC (PRIMARY)", 0.751, [0.68, 0.76]),
      "cross_session_biological_generalization", "mixed",
      "Sharp dissociation: the EFFECT reproduces across animals (100% of LP/PO beat "
      "null) but a FROZEN decoder does NOT transfer (LP 0.485, individual-gap +0.105 "
      "CI excludes 0). Reconstruction needs individual-specific measurement, not a "
      "shared representation. Reviewed, stands (qualified).",
      "36f8206", ["docs/research/IBL01_RESULTS.md",
                  "docs/research/IBL01_REVIEW.md"], "v2.3", "done"),

    E("EXP-ALLEN00",
      "Allen Neuropixels access + strongest feasible reconstruction (M1)",
      "What Allen Neuropixels data is accessible+licensed, and what is the strongest "
      "feasible neural-reconstruction experiment?",
      ["DANDI:000021", "DANDI:000022"],
      "Bounded NWB streaming (metadata + <=5-elem slices); license verify; design "
      "the held-out-stimulus + shared-vs-private-variance experiment.",
      M("datasets open/streamable", "both CC-BY-4.0 verified"),
      "qualification", "positive",
      "LONGITUDINAL DATA-BLOCKED (one session/subject) -> no cross-session claim. "
      "Missing-unit reconstruction != memory; latent dims != neurons.",
      "5dc3941", ["docs/research/ALLEN00_ACCESS.md"], "v2.3", "done"),

    E("EXP-ALLEN01",
      "Incomplete-population reconstruction (predict a neuron from its neighbours)",
      "Can an individual neuron's activity be predicted from an INCOMPLETE recording "
      "of the surrounding population?",
      ["DANDI:000021", "DANDI:000022"],
      "1 session, 55 QC-gated VIS units, 118 natural scenes; held-out-stimulus "
      "population ridge; held-out-trial Okun coupling; recovery-vs-observed-fraction.",
      M("held-out-trial incremental dR2 (pop beyond stimulus)", 0.146, [0.106, 0.239]),
      "held_out_biological_prediction", "positive",
      "First clear real-data positive; SAME-SESSION only (cross-session DATA-BLOCKED). "
      "A neuron's private trial-to-trial variance is physically unrecoverable (ceiling "
      "<1). Reconstructed unit != neuron/synapse. Reviewed, stands (reframed).",
      "94f21a4", ["docs/research/ALLEN01_RESULTS.md",
                  "docs/research/ALLEN01_REVIEW.md"], "v2.3", "done"),

    E("EXP-CHKPT-REAL",
      "Real-data checkpoint capstone (serialize/reload + identifiability)",
      "Can OBRI's checkpoint framework serialize/reload a REAL-DATA model with "
      "IDENTIFIABLE latent state + known required-calibration, and what does it contain?",
      ["DANDI:000021"],
      "Frozen ALLEN01 ridge decoder + BWSI-08 schema; bit-exact reload; 24-bootstrap "
      "identifiability; required-calibration curve; incomplete-observation degradation.",
      M("frozen-reload R2 (bit-exact vs committed ALLEN01)", 0.244972),
      "held_out_biological_prediction", "mixed",
      "Decode FUNCTION + PCA subspace identifiable, but individual ridge weights only "
      "up to a collinearity trade-off and PCA axes up to rotation. A decoder NEVER "
      "provides a biological synaptic weight -> the critical_measurement_gap stays "
      "OPEN. Checkpoint-sufficiency for a MODEL, not a reconstructed brain.",
      "763a6c3", ["docs/research/CHKPT_REAL_RESULTS.md"], "v2.3", "done"),

    # ===================== Generative / scalar-fMRI (GN) + synthetic (NI/TC) =====================
    E("EXP-GN04-GN05",
      "Does recurrent/operating-point dynamics beat linear on scalar fMRI?",
      "Do recurrent dynamics or operating-point coupling help predict scalar fMRI "
      "responses over a linear model?",
      [],
      "NSD betas subj01 trial-response; generative vs linear; held-out.",
      M("generative vs linear (% of ceiling)", "gen 37% vs linear 60% (GN04); static-gen ~= linear -0.01 (GN05)"),
      "held_out_biological_prediction", "negative",
      "Recurrence gives no help on scalar targets (both failed). Scalar readout is "
      "the limiting factor.",
      "", ["docs/research/GENERATIVE_FIT_RESULTS.md"], "generative", "done"),

    E("EXP-GN07",
      "Generative predicts narrative BOLD time-series (stimulus richness + recurrence)",
      "Does a generative model predict continuous narrative BOLD, and do richer "
      "acoustic features / recurrence help?",
      [],
      "Narratives pieman continuous fMRI; held-out RUN vs held-out STIM; envelope vs "
      "cochleogram features; recurrence sweep.",
      M("cochleogram vs envelope (% of ceiling, held-out RUN)", "44% vs 8%"),
      "held_out_biological_prediction", "mixed",
      "Stimulus richness MATTERS (GN07b confirmed) but recurrence does not generalize "
      "across STIMULUS (GN07c: held-out-STIM all <=0 -> honest null). Held-out-RUN "
      "overstates generalization -- use held-out stimulus.",
      "", ["docs/research/GENERATIVE_FIT_RESULTS.md"], "generative", "done"),

    E("EXP-NI04",
      "Is intracellular calcium tau identifiable, and from which measurement?",
      "Is intracellular Ca tau identifiable from current-clamp, and does optical "
      "calcium recover it?",
      ["synthetic"],
      "HH+Ca/SK neuron, current-clamp vs optical calcium; simulator-agreement metric.",
      M("tau_Ca identifiability", "unidentifiable from CC; recovered by optical Ca"),
      "synthetic_validation", "positive",
      "Simulator ground truth only (not biophysical validity). Seed result for the "
      "'which measurement recovers what' line (TC05, BWSI, CHKPT02).",
      "", ["docs/SCOREBOARD.md"], "synthetic", "done"),

    E("EXP-TC03-TC03b",
      "Can pooled fMRI recover the generator? (output vs internal equivalence)",
      "Can pooled BOLD recover a known generator's internal parameters, robustly "
      "across networks and held-out?",
      ["synthetic"],
      "4-pop + hidden Ca generator; pooled BOLD ladder; held-out + uncertainty across "
      "5 networks.",
      M("held-out output corr vs internal W recovery", "output 0.97+/-0.01; W 0.41+/-0.10; tau_Ca 45%+/-50% err"),
      "synthetic_validation", "mixed",
      "Output/functional equivalence != internal equivalence (robust). Synthetic.",
      "", ["docs/SCOREBOARD.md"], "synthetic", "done"),

    E("EXP-TC04",
      "Does a wrong model family fake stationary equivalence?",
      "Can a wrong model family fake output equivalence but miss the mechanism?",
      ["synthetic"],
      "Spiking+plasticity generator reconstructed with a neural-mass model; pooled "
      "BOLD; learning/perturbation probe.",
      M("wrong-family stationary output", "0.97 (generalizes) but fails learned pathway"),
      "synthetic_validation", "positive",
      "Behaviour != mechanism; exposed only by a learning/perturbation probe. Synthetic.",
      "", ["docs/SCOREBOARD.md"], "synthetic", "done"),

    E("EXP-TC05",
      "Which measurement recovers which mechanism?",
      "Which measurement channels recover which hidden mechanisms, and is more always "
      "better?",
      ["synthetic"],
      "4-pop + hidden Ca; BOLD + structural/calcium add-ons; per-mechanism recovery.",
      M("best pairing", "struct+Ca = 0.96; struct->W +0.42; Ca->tau +0.49"),
      "synthetic_validation", "positive",
      "Different measurements recover different mechanisms; struct+calcium is the "
      "high-value pairing; more isn't always better. Synthetic.",
      "", ["docs/SCOREBOARD.md"], "synthetic", "done"),

    E("EXP-TC06",
      "Does a blind reconstruction LEARN and REMEMBER?",
      "Does a blind reconstruction of a plastic network reproduce genuine "
      "learning+forgetting, not just stationary output?",
      ["synthetic"],
      "Plastic rate net (graded Hebbian+forgetting); pooled BOLD (+Ca); forgetting-"
      "curve correlation; mechanism-trajectory.",
      M("forgetting-curve corr (plastic vs non-plastic)", "+0.72 vs -0.94"),
      "synthetic_validation", "mixed",
      "Genuine learning transfers (M3 partial) but is directional not precise "
      "(eta, tau_forget within ~2x). Synthetic.",
      "", ["docs/SCOREBOARD.md"], "synthetic", "done"),
]

# ---- Fly reconstruction program (FRP) + plasticity (PL) + scaling (NSE) ----
EXPERIMENTS += [
    E("EXP-FLY16",
      "Does the connectome MB circuit LEARN? (associative memory)",
      "Does the real MB sub-circuit acquire a DAN-gated associative memory?",
      ["connectome:Shiu630"],
      "Shiu-630 MB sub-circuit (real wiring); DAN-gated KC->MBON depression; CS+/CS-.",
      M("CS+ vs CS- discrimination", "28.7x (CS+ -35.9% vs CS- -1.2%)"),
      "synthetic_validation", "positive",
      "Real structure, MODELED learning; e3_biological not_evaluable. Unidirectional "
      "depression only (superseded by the bidirectional PL program).",
      "", ["docs/SCOREBOARD.md"], "FRP", "done"),

    E("EXP-PL02",
      "Local BIDIRECTIONAL plasticity on the real MB circuit",
      "Can a local 3-factor rule produce BOTH potentiation and depression on the real "
      "MB circuit (beyond FLY16's unidirectional depression)?",
      ["connectome:Shiu630"],
      "Magnitude-dependent 3-factor rule on 713 CS+/DA-reachable KC->MBON synapses; "
      "locality/no-backprop/DA-gating checks.",
      M("bidirectional split @ x1.0", "619 up / 94 down"),
      "synthetic_validation", "positive",
      "Computational learning with biologically-motivated rules; NOT fit to biology; "
      "e3_biological not_evaluable (that is PL03).",
      "8b8c6ef", ["docs/SCOREBOARD.md"], "FRP", "done"),

    E("EXP-PL03",
      "Held-out biological plasticity prediction (Yamada 2024 cAMP->cGMP)",
      "Does the frozen rule predict Yamada's held-out cGMP/LTP arm PPR direction?",
      ["summary:Yamada2024", "connectome:Shiu630"],
      "Fit rule+release-prob coupling ONLY on the cAMP/LTD arm, then predict held-out "
      "cGMP/LTP arm PPR direction (summary scalars, N=5-7).",
      M("held-out cGMP/LTP PPR (observed vs predicted band)", "-25% inside [-87,-12]%"),
      "held_out_biological_prediction", "mixed",
      "Genuinely predicted (non-circular) at SUMMARY level, but the arm SIGN is "
      "Yamada's mechanism ENCODED via a receptor hook, not predicted. N=5-7, no raw data.",
      "3603bd8", ["docs/SCOREBOARD.md"], "FRP", "done"),

    E("EXP-PL09",
      "Unified plasticity rule capturing both magnitude and timing axes",
      "Can ONE unified rule capture both second-messenger (Yamada) and timing "
      "(Handler) axes without regression?",
      ["summary:Yamada2024", "summary:Handler2019", "connectome:Shiu630"],
      "Unified magnitude+STDP-timing rule; Handler across-zero reversal + Yamada "
      "held-out PPR + Davidson split + regression battery.",
      M("axes compose cleanly", "True (Handler reversal + Yamada PPR -25% in band)"),
      "synthetic_validation", "positive",
      "Predicted = kernel reversal shape + Yamada PPR; ENCODED = valence sign + timing "
      "convention. Summary-level cannot discriminate this from PL08's two-pathway "
      "alternative (needs raw Handler data).",
      "4804e61", ["docs/SCOREBOARD.md"], "FRP", "done"),

    E("EXP-PL18",
      "Does real MB wiring beat a COMPETENT GENERIC matched-class model? (axis C)",
      "Does the REAL MB wiring beat a competent generic matched-class model on the "
      "wiring-using plasticity phenomena?",
      ["connectome:FlyWire783", "connectome:Shiu630"],
      "Real KC->MBON vs fresh random matched (per-MBON convergence + per-compartment "
      "contacts + real valence + same frozen rule); 16 seeds.",
      M("PL02 split-gap real vs competent", 0.014, [-0.020, 0.049]),
      "synthetic_validation", "negative",
      "AXIS-C SUPPORTS: competent generic TIES real wiring on all 3 wiring-using "
      "phenomena -> specific MB wiring adds NO functional value over matched class. A "
      "naive INCOMPETENT generic falsely beat the connectome -> the null MUST be competent.",
      "aba171a", ["docs/SCOREBOARD.md", "docs/research/META_WHAT_WIRING_BUYS.md"],
      "FRP", "done"),

    E("EXP-BV01",
      "Does the frozen unified rule predict Stahl 2022 zero-shot?",
      "Does the frozen unified plasticity rule predict the Stahl gamma1->gamma5 "
      "gradient zero-shot?",
      ["summary:Stahl2022", "connectome:Shiu630"],
      "Frozen PL09 rule (no refit), zero-shot on 7 Stahl questions; summary target.",
      M("spatial gradient slope (required NEGATIVE)", "+0.035, P(slope<0)=0.00 (FAIL)"),
      "held_out_biological_prediction", "negative",
      "PRESERVED NEGATIVE that localizes a wrong assumption: the same uncalibrated "
      "EM-contact count sets BOTH readout w0 and the Ca sign proxy; Shiu-630 boutons "
      "non-monotone along gamma. Independently reviewed + confirmed. Summary-level.",
      "c9214eb", ["docs/research/BV01_STAHL_VALIDATION.md",
                  "docs/research/BV01_REVIEW.md"], "FRP", "done"),

    E("EXP-NEWDATA01",
      "Does the FlyWire ER->EPG connectome predict held-out EPG calcium?",
      "Does the FlyWire ER->EPG connectome predict held-out EPG calcium from a visual "
      "cue (NEW data DANDI 000289)?",
      ["DANDI:000289", "connectome:FlyWire783"],
      "30 flies, leave-one-fly-out + within-fly held-out timepoints; fixed forward "
      "model (no dynamical free params).",
      M("within-fly MAE real vs scrambled-ER", "70.2 vs 77.7 (+7.4 [5.1,10.1])"),
      "held_out_biological_prediction", "mixed",
      "Routing carries real azimuth info above nulls BUT does NOT beat the trivial RAW "
      "CUE (58.1). Across-fly absolute-phase NEGATIVE is biologically ill-posed "
      "(plastic ER->EPG remaps per fly) -> within-fly is the correct ceiling.",
      "ad40e8d", ["docs/research/NEWDATA01_EPG_PREDICTION.md"], "FRP", "done"),

    E("EXP-NEWDATA02",
      "Does a recurrent connectome ring-attractor beat the raw cue?",
      "Does a RECURRENT connectome ring-attractor beat the raw cue on cue-poor epochs?",
      ["DANDI:000289", "connectome:FlyWire783"],
      "000289, 30 flies LOFO, cue-poor frames; single global tau swept, granted to all "
      "nulls.",
      M("recurrent connectome vs raw cue MAE", "84.2 vs 67.2 (-16.9 [-27.3,-6.6])"),
      "held_out_biological_prediction", "negative",
      "Recurrence adds nothing (ties feedforward + scrambled-recurrence). DRIVE-limited "
      "not recurrence-limited; the connectome cue->EPG encoder is noisier than the raw "
      "cue. Does NOT establish fundamental incapability (OPEN pending ER RFs).",
      "757e420", ["docs/research/NEWDATA02_RECURRENT_DYNAMICS.md"], "FRP", "done"),

    E("EXP-FLY12",
      "Does sensory-entry drive beat command-output + nulls?",
      "Does anatomically-correct SENSORY-ENTRY drive beat command-output drive and "
      "nulls (testing FLY11's 'wrong door')?",
      ["connectome:Shiu630"],
      "Shiu-630 + held-out SEZ membership (model never sees SEZ labels); gustatory vs "
      "olfactory dissociation; preregistered.",
      M("gustatory vs olfactory SEZ-enrichment", "+5.28 vs -0.62 (disjoint CIs)"),
      "held_out_biological_prediction", "positive",
      "Held-out ANATOMY (SEZ membership), NOT held-out ACTIVITY (no streamable "
      "taste/odor evoked-calcium exists). First axis-A support that specific wiring "
      "matters for routing.",
      "883115b", ["docs/research/FLY12_SENSORY_ENTRY.md"], "FRP", "done"),

    E("EXP-FLY08b",
      "Does anatomy improve held-out calcium prediction?",
      "Does anatomical registration improve held-out fly calcium prediction?",
      ["DANDI:000727", "connectome:Shiu630"],
      "Registered Shiu sugar-sim vs DANDI 000727 (streamed); fixed params, 0 free.",
      M("registered rho vs null", "-0.336 vs -0.312 (p=0.89)"),
      "held_out_biological_prediction", "negative",
      "HONEST NEGATIVE: condition MISMATCH (sim=feeding/ventral vs recording=walking/"
      "dorsal) is the bottleneck, not registration.",
      "", ["docs/research/FLY_CONDITION_MATCHED.md"], "FRP", "done"),

    E("EXP-FLY09",
      "Does behaviour-matched anatomy predict regional calcium?",
      "Does behaviour-matched (walk-rest) anatomy predict regional fly calcium?",
      ["DANDI:000727", "connectome:Shiu630"],
      "Shiu-630 descending+CX locomotor drive -> 000727 walk-vs-rest differential; "
      "pre-committed; anatomy-scrambled + degree nulls; positive control.",
      M("across-fly mean rho vs scrambled null", "-0.065 vs -0.164 (p=0.87)"),
      "held_out_biological_prediction", "negative",
      "HONEST NEGATIVE (independently verified); CX-only positive control (rho +0.142) "
      "proves the negative is real not broken. Observed walk-rest is diffuse global "
      "gain a feedforward LIF cannot produce.",
      "4c26a37", ["docs/research/FLY_BEHAVIOR_MATCHED.md"], "FRP", "done"),

    E("EXP-SYNTH-EPG3",
      "Does the connectome matter where INTEGRATION matters? (path integration)",
      "Does connectome ring-attractor wiring beat a generic leaky integrator in "
      "darkness (where integration matters)?",
      ["connectome:FlyWire783", "synthetic"],
      "Synthetic self-motion task (true heading = connectome-independent omega "
      "integral); faithful CX extraction; connectome vs generic leaky integrator.",
      M("generic integrator vs connectome error", "4.6deg vs 44.6deg (-40 [-49,-32])"),
      "synthetic_validation", "negative",
      "First regime where the connectome beats cue-tracking, BUT the GENERIC leaky "
      "integrator beats the connectome by -40deg -> the value is the integrator "
      "architecture CLASS, not the specific wiring (which adds geometric distortion). "
      "In-silico, NOT biological.",
      "a299f83", ["docs/research/SYNTH_EPG3_PATH_INTEGRATION.md"], "FRP", "done"),

    E("EXP-NSE04",
      "Does the real connectome produce emergent dynamics beyond matched nulls?",
      "Does the real connectome produce EMERGENT dynamics beyond degree+E/I-matched "
      "nulls?",
      ["connectome:FlyWire783", "connectome:Shiu630"],
      "FlyWire/Shiu-630 vs degree+E/I-preserving & Chung-Lu nulls; torch-LIF; "
      "702+432 runs, 2 seed-bases.",
      M("real rate vs strongest null (N=30000)", "6.4 vs 0.27 Hz (d=2.3, CI[4.0,8.0])"),
      "synthetic_validation", "mixed",
      "CONDITIONAL emergence: matched nulls NEVER ignite; real ignites conditionally "
      "(depends on captured recurrent core, not node count). Negatives preserved "
      "(no separation at N<=8000; full-connectome single-instance).",
      "e7f8012", ["docs/SCOREBOARD.md"], "NSE", "done"),

    E("EXP-NSE03",
      "Does a replicated MB circuit hold MORE memories?",
      "Does scaling (replicating) a MB circuit increase memory capacity?",
      ["connectome:Shiu630"],
      "FLY16 MB circuit + replication vs new independent sparse coding space.",
      M("capacity gain (pure replication)", "ZERO (1.00x); ideal-uniform 4.49x"),
      "synthetic_validation", "negative",
      "Capacity proportional to 1/(KC-code overlap), NOT neuron count. Pure "
      "replication gives zero gain. Exploratory scaling.",
      "", ["docs/SCOREBOARD.md"], "NSE", "done"),
]

# ---- Checkpoint project (CHKPT) ----
EXPERIMENTS += [
    E("EXP-CHKPT01",
      "Minimal checkpoint of a trained MB circuit's learned behaviour",
      "Can a checkpoint round-trip a trained MB circuit's learned behaviour, and what "
      "is the MINIMAL checkpoint?",
      ["connectome:Shiu630", "synthetic"],
      "MB g1pedc circuit; 2 rules, 5 seeds; full -> ablated checkpoints; bit-exact "
      "reconstruction in a separate sim; axis-C competent-generic test.",
      M("full-checkpoint reconstruction (bit-exact)", "max abs diff 0.0 (all rules x seeds)"),
      "synthetic_validation", "positive",
      "The exact KC->MBON connectome IDENTITY is DISCARDABLE (competent generic + "
      "learned weights TIES real); minimal = {matched-class spec + generic seed + "
      "learned state}. In-silico checkpoint-sufficiency, NOT biological validity. "
      "Axis-C NOT clean for the noisy magnitude_dependent rule (preserved negative).",
      "b742866", ["docs/CHECKPOINT_PROJECT.md"], "CHECKPOINT", "done"),

    E("EXP-CHKPT02",
      "Minimal per-neuron (NPU) checkpoint from the HUM10 identifiability map",
      "Do HUM10-degenerate per-neuron params compress, and how much must be measured "
      "per cell?",
      ["DANDI:000023", "synthetic"],
      "AdEx NPU fit to 4 human cells (frozen HUM10 fit); no-refit restore; held-out "
      "I/O vs full checkpoint.",
      M("minimal NPU checkpoint size", "~40-46 bits vs ~384 (~9x smaller)"),
      "synthetic_validation", "mixed",
      "CORRECTED NEGATIVE: dropping degenerate params BREAKS held-out I/O (degeneracy "
      "is a JOINT-REFIT property, NOT a deletion licence) -> identifiability buys a "
      "PRECISION rule, not deletion. In-silico identifiability of a MODELED neuron.",
      "6f67c98", ["docs/SCOREBOARD.md"], "CHECKPOINT", "done"),

    E("EXP-CHKPT03",
      "Does the minimal-checkpoint reconstruction GENERALIZE to unseen inputs?",
      "Does the minimal-checkpoint reconstruction generalize to unseen inputs, and "
      "which aspect of PN->KC must a checkpoint encode?",
      ["connectome:Shiu630", "synthetic"],
      "MB g1pedc, 5 seeds; novel-odor overlap battery; 3 tests (generalization / "
      "PN->KC consistency / axis-C).",
      M("unseen-odor generalization (Spearman)", 0.99),
      "synthetic_validation", "positive",
      "Reconstruction generalizes overlap-graded (not replay); a MISMATCHED PN->KC at "
      "restore BREAKS retention -> store a CONSISTENT PN->KC (matrix or seed); exact "
      "identity DISCARDABLE (axis-C holds at input stage too). Clean for three_factor "
      "only. In-silico.",
      "5aa57f6", ["docs/SCOREBOARD.md"], "CHECKPOINT", "done"),

    E("EXP-CHKPT04",
      "Composition capstone: do the per-axis minimizations compose into one blob?",
      "Do the per-axis minimizations COMPOSE into one serialized minimal checkpoint "
      "that preserves retention + generalization?",
      ["connectome:Shiu630", "synthetic"],
      "MB g1pedc, 5 seeds; all compressions applied at once; serialized to real "
      "bit-packed bytes; reconstructed in a fresh sim.",
      M("combined minimal checkpoint size", "24,449 B (~11x smaller than compact, ~183x vs dense)"),
      "synthetic_validation", "positive",
      "Composition CLEAN for the three_factor rule (retention + generalization tie "
      "full, no harmful interaction, beats baselines). Does NOT compose for the noisy "
      "magnitude_dependent rule (preserved negative). In-silico.",
      "c8e8023", ["docs/SCOREBOARD.md"], "CHECKPOINT", "done"),

    E("EXP-CHKPT05",
      "Biological measurement spec (the bridge to biological validity)",
      "What would a wet lab need to MEASURE in a real cell/circuit to populate a valid "
      "checkpoint?",
      [],
      "Synthesis of CHKPT01-04 into a prioritized measurement list with precision "
      "targets; no new experiment.",
      M("output", "prioritized MUST/NEED-NOT measurement spec with bit precisions"),
      "qualification", "mixed",
      "Specifies which MODEL quantities a recording must pin; does NOT establish the "
      "real cell IS an AdEx. Two load-bearing risks named: EM-contacts != functional "
      "weight; degeneracy need-not-measure is input-class-relative. Data-blocked by design.",
      "", ["docs/research/CHKPT05_BIOLOGICAL_MEASUREMENT_SPEC.md"],
      "CHECKPOINT", "done"),
]

# ---- BWSI (biological weight & state identification) ----
EXPERIMENTS += [
    E("EXP-BWSI01",
      "Measurement-channel sufficiency ladder + activation vs stored memory",
      "Which measurement channel first recovers the learned memory from OBSERVABLES "
      "only, and does the memory live in activation or silent-persistent state?",
      ["connectome:Shiu630", "synthetic"],
      "Trained MB g1pedc; information barrier (inference sees only a channel's "
      "observables + naive w0); L1..L5 channel ladder.",
      M("lowest sufficient channel", "L2 = spikes + the KC code (spikes alone insufficient)"),
      "synthetic_validation", "positive",
      "The memory lives in the SILENT-PERSISTENT synaptic state (keep g/hide activation "
      "-> retained; keep activation/hide g -> lost). Measurement-channel analogue of "
      "NI04. In-silico checkpoint-&-measurement sufficiency.",
      "af318be", ["docs/BWSI_PROJECT.md"], "BWSI", "done"),

    E("EXP-BWSI02",
      "Causal necessity vs correlation (is the correlated change the store?)",
      "Is a change that CORRELATES with learning the thing that STORES the memory?",
      ["connectome:Shiu630", "synthetic"],
      "Trained MB g1pedc, three_factor; planted maximally-correlated decoy X; "
      "ablate/restore perturbation; redundant 2-copy store control.",
      M("decoy X spatial corr with memory / causal effect", "0.9999 corr / ablation INERT"),
      "causal", "positive",
      "Causal perturb-and-measure is the adjudicator: ablating the learned gain g "
      "abolishes behaviour (necessity+sufficiency); the correlated decoy is causally "
      "INERT; a 'store-everything-that-changed' detector is fooled. In-silico causal "
      "identification in a MODELLED circuit (not where real memories live).",
      "d8745c1", ["docs/BWSI_PROJECT.md"], "BWSI", "done"),

    E("EXP-BWSI03",
      "Synaptic weight decomposition: is one scalar weight sufficient?",
      "Is ONE scalar effective weight sufficient, or are separate pre/post components "
      "needed for a prior response vs continued learning?",
      ["connectome:Shiu630", "synthetic"],
      "Real FlyWire g1pedc; model ladder W0->W5; 2 prior memories + 1 new; 4 (then 10) "
      "seeds; per-level key-set leakage barrier.",
      M("W1 scalar vs W2 pre/post continued-learning fidelity", "0.855 (W1, CI<0.90) vs 1.0 (W2)"),
      "synthetic_validation", "mixed",
      "The W1->W2 gap IS the result: a single scalar is NOT robustly sufficient; the "
      "pre/post decomposition (W2) is the threshold. Richer (W3-W5) buys nothing. "
      "In-silico (Question B sufficiency), not biological validity.",
      "352ec48", ["docs/SCOREBOARD.md"], "BWSI", "done"),

    E("EXP-BWSI04",
      "Static preserved-tissue reconstruction (FLAGSHIP)",
      "Can measurements RESEMBLING preserved tissue recover a circuit's hidden learned "
      "state well enough to reconstruct its memories?",
      ["connectome:Shiu630", "synthetic"],
      "2 circuits x 5 seeds x 2 rules; S0 anatomy -> S5 full-state ceiling; non-trivial "
      "inverse; adversarial decoy; release-variance sweep.",
      M("structure-only behavioural fidelity (plateau)", "<0.90 on any accessible channel"),
      "synthetic_validation", "negative",
      "Static STRUCTURE recovers the memory PATTERN but NOT its functional MAGNITUDE; "
      "the presynaptic RELEASE factor is the bottleneck. The one S4 'win' EVAPORATES "
      "under realistic release variance. Demonstrates the SIMULATED measurement process "
      "only -- does NOT establish real tissue lacks a signature (OPEN = BWSI-06).",
      "1b3db3d", ["docs/research/BWSI04_STATIC_RECONSTRUCTION.md",
                  "docs/research/BWSI_PHASE2_INDEPENDENT_REVIEW.md"], "BWSI", "done"),

    E("EXP-BWSI05",
      "Preservation & information loss (literature synthesis)",
      "Which memory-relevant brain-state variables survive tissue preservation, and is "
      "it structure or functional information that is preserved?",
      ["lit:BWSI05"],
      "Focused literature review, 27 sources (all DOIs Crossref-verified); evidence "
      "matrix state-var x method x capability.",
      M("functional synaptic weight recoverable from preserved tissue?", "NOT demonstrated by ANY method"),
      "qualification", "negative",
      "Structural preservation != functional-information preservation (empirical "
      "finding). 'NOT demonstrated in the literature' != 'no recoverable signature "
      "EXISTS' (candidate release signatures UNTESTED = BWSI-06). External synthesis, "
      "NOT an OBRI result.",
      "33f07a2", ["docs/research/BWSI05_PRESERVATION_MATRIX.md",
                  "experiments/EXP-BWSI05/preservation_sources.json"], "BWSI", "done"),

    E("EXP-BWSI06B",
      "Release-signature recoverability (catalogue + powered feasibility)",
      "What candidate molecular/structural signatures of release probability exist, and "
      "could a living->preserved experiment detect one IF it exists?",
      ["lit:BWSI05", "synthetic"],
      "Part A literature catalogue (12 Crossref-verified DOIs); Part B in-silico power "
      "pre-test of the recovery statistic (assumed effect sizes, flagged).",
      M("feasible N (assumed partial effect a>=0.3, survival f>=0.5)", "~100-300 per prep"),
      "qualification", "mixed",
      "The release null is UNTESTED, not proven; top Pr signatures are in the "
      "preservation-RETAINED count/area class. Feasibility numbers are an OPTIMISTIC "
      "ceiling (co-measurement not demonstrated; latent size confound) per review #2. "
      "Whether real biology is feasible or hopeless is DATA-BLOCKED.",
      "e5d1bda", ["docs/research/BWSI06B_RELEASE_SIGNATURE_RECOVERY.md",
                  "docs/research/BWSI06B_REVIEW.md"], "BWSI", "done"),

    E("EXP-BWSI07",
      "Storage vs processing state (persistent memory vs temporary computation)",
      "Which variables are PERSISTENT memory-bearing parameters vs TEMPORARY "
      "computational state?",
      ["connectome:Shiu630", "synthetic"],
      "Trained g1pedc (2 prior memories); A-F intervention matrix; restore / continue / "
      "recovery-after-transient axes; 5 seeds.",
      M("decisive split", "learned gain g does NOT self-recover (dev 0.13-0.165); temporary state does"),
      "synthetic_validation", "positive",
      "The recovery asymmetry is the decisive marker. Persistent = learned gain g + the "
      "connectivity that LOCALIZES it. Temporary (self-recovers) = NPU electrical state, "
      "STP traces/Ca, excitability/operating point. In-silico; not generalized to real "
      "memories.",
      "b9ba8d3", ["docs/SCOREBOARD.md"], "BWSI", "done"),

    E("EXP-BWSI08",
      "Candidate biological checkpoint schema (capstone)",
      "Integrate BWSI-01..07 into a versioned, machine-readable candidate biological "
      "checkpoint schema with provenance + uncertainty + evidence classes.",
      [],
      "Synthesis/specification; every field tagged {in_silico / literature / "
      "data_blocked}; no new experiment.",
      M("critical_measurement_gap", "the presynaptic RELEASE factor / functional weight"),
      "qualification", "mixed",
      "A hypothesis-structuring artifact; NO synthetic field promoted to a mandatory "
      "biological requirement without biological evidence (none exists -> all "
      "biological validity data_blocked).",
      "", ["docs/BWSI08_CHECKPOINT_SCHEMA.md"], "BWSI", "done"),
]

# ---- Human cortical reconstruction (HUM) ----
EXPERIMENTS += [
    E("EXP-HUM02-HUM02b",
      "Which single-neuron mechanism generalizes on real human neurons?",
      "Does AdEx adaptation generalize better than LIF on real human Patch-seq neurons "
      "(in-range vs out-of-distribution)?",
      ["DANDI:000023"],
      "Real human Patch-seq cells; LIF/AdEx/HH ladder; E1 interpolation vs E2 "
      "extrapolation; spike-count + voltage nRMSE.",
      M("E2 out-of-distribution spike-count MAE (AdEx vs LIF)", "3.5 vs 26.5"),
      "held_out_biological_prediction", "positive",
      "AdEx>LIF advantage is REAL but out-of-distribution-only, not blanket; E1 "
      "in-range no advantage; HH unstable. E3 not_evaluable.",
      "", ["docs/SCOREBOARD.md"], "HUM", "done"),

    E("EXP-HUM06",
      "Does measured morphology beat morphology-free AdEx (same cell)?",
      "Does measured single-cell morphology beat a morphology-free AdEx on the SAME "
      "human cell?",
      ["DANDI:000023"],
      "Allen 2 human cells (same-cell SWC + ephys); subthreshold + spiking.",
      M("morphology advantage", "NONE (subthreshold TIE; AdEx-adaptation wins spiking)"),
      "held_out_biological_prediction", "negative",
      "Morphology validated (recon capacitance ~ measured) but the limitation is "
      "channel KINETICS, not geometry. Complexity not adopted (HUM discipline).",
      "", ["docs/SCOREBOARD.md"], "HUM", "done"),

    E("EXP-HUM08",
      "NI04 on a real human organoid: does tau_Ca need calcium?",
      "On a real human organoid, does recovering tau_Ca require the calcium channel "
      "(real-data NI04)?",
      ["DANDI:001850"],
      "DANDI 001850 Exp11 (MEA + GCaMP8s, streamed); stim-locked calcium; held-out "
      "trains.",
      M("tau_Ca from calcium (held-out CV)", "~1.06s, CV 0.10"),
      "held_out_biological_prediction", "mixed",
      "Echoes NI04 (calcium constrains a slow state) but n=1, electrical-flat partly by "
      "construction, held-out point prediction weak (r 0.36); effective-optical not "
      "intrinsic tau_Ca.",
      "", ["docs/SCOREBOARD.md"], "HUM", "done"),

    E("EXP-HUM10",
      "Which human single-neuron mechanisms are IDENTIFIABLE from recordings?",
      "Which human single-neuron mechanisms are identifiable from the available "
      "Patch-seq long-square recordings?",
      ["DANDI:000023"],
      "4 cells, AdEx/LIF ladder; profile-likelihood + 2D surface ridges.",
      M("identifiable params", "vth (3/4), DeltaT (2/4); a/b/tau_w/vreset degenerate"),
      "synthetic_validation", "mixed",
      "Each degeneracy maps to a concrete disambiguating measurement (NI04 pattern), "
      "NONE of which are in the 000023 long-square set = the measurement gap. "
      "Identifiability of MODELED mechanisms vs real recordings, not true biophysics; "
      "n=4.",
      "75a1a91", ["docs/SCOREBOARD.md"], "HUM", "done"),

    E("EXP-HUM03",
      "Human organoid stimulation dose-response",
      "Does a human organoid MEA show a graded neural dose-response to stimulation?",
      ["DANDI:001336"],
      "DANDI 001336 organoid MEA; stim 10-60uA; artifact-rejection window analysis.",
      M("post-artifact firing", "0.00-0.22 Hz <= pre-stim null (no neural signal)"),
      "held_out_biological_prediction", "negative",
      "HONEST NULL confirmed by artifact rejection: peak RAILS flat (amplifier "
      "artifact, not graded); threshold = railing onset, not neural response.",
      "", ["docs/SCOREBOARD.md"], "HUM", "done"),
]


FINDINGS = [
    # id, claim, exp_id, evidence_class, verdict-ish polarity, source_paths, obri_result
    ("F-CELEGANS01-FALSIFIED",
     "The connectome-twin is FALSIFIED for C. elegans: it does NOT beat a trivial "
     "stimulus-only predictor on held-out stimulated-neuron-identity responses.",
     "EXP-CELEGANS01", "causal", "negative",
     ["docs/research/CELEGANS01_RESULTS.md",
      "experiments/EXP-CELEGANS01/result_celegans01.json"]),
    ("F-CELEGANS01-MARGINAL",
     "The specific C. elegans wiring adds MARGINAL info over a degree-preserving null "
     "(+0.048 [0.015,0.085]) -- the connectome-adds-info sub-claim is NOT falsified.",
     "EXP-CELEGANS01", "causal", "mixed",
     ["docs/research/CELEGANS01_RESULTS.md"]),
    ("F-CELEGANS01-GATE4",
     "OBRI reproduced Randi/Leifer 2023's anatomy-weakly-predicts-function result "
     "(anatomy<->function Spearman 0.039; connected pairs respond more, 0.257 vs 0.205).",
     "EXP-CELEGANS01", "causal", "positive",
     ["docs/research/CELEGANS01_RESULTS.md"]),
    ("F-FISH-OPEN-ACCESS",
     "Fish1.5 EM connectivity + same-animal calcium is OPENLY accessible for the "
     "bounded 301-neuron circuit (synapses PREDICTED, size != functional weight); "
     "full-volume connectome is auth-gated.",
     "EXP-FISH00", "qualification", "positive",
     ["docs/research/FISH00_QUAL.md"]),
    ("F-OUTPUT-NEQ-INTERNAL",
     "Output/functional equivalence does NOT imply internal equivalence: pooled fMRI "
     "gives near-perfect held-out output (0.97) yet weak internal recovery (W 0.41). "
     "[SYNTHETIC]",
     "EXP-TC03-TC03b", "synthetic_validation", "positive", ["docs/SCOREBOARD.md"]),
    ("F-WRONG-FAMILY",
     "A wrong model family fakes stationary output equivalence but misses mechanisms; "
     "exposed only by a learning/perturbation probe. [SYNTHETIC]",
     "EXP-TC04", "synthetic_validation", "positive", ["docs/SCOREBOARD.md"]),
    ("F-STRUCT-CA-PAIR",
     "Different measurements recover different mechanisms; structure+calcium is the "
     "high-value pairing; more isn't always better. [SYNTHETIC]",
     "EXP-TC05", "synthetic_validation", "positive", ["docs/SCOREBOARD.md"]),
    ("F-HELDOUT-RUN-OVERSTATES",
     "Held-out-RUN overstates generalization on continuous fMRI; recurrence fails "
     "under held-out STIMULUS (GN07c). Use held-out stimulus. [BIOLOGICAL]",
     "EXP-GN07", "held_out_biological_prediction", "negative",
     ["docs/research/GENERATIVE_FIT_RESULTS.md"]),
    ("F-TAUCA-CALCIUM",
     "tau_Ca is unidentifiable from current-clamp but recoverable from optical "
     "calcium (NI04 direction; echoed in real organoid HUM08). [SIMULATOR/n=1]",
     "EXP-NI04", "synthetic_validation", "positive", ["docs/SCOREBOARD.md"]),
    ("F-AXIS-C",
     "Across OBRI's fly tests, a COMPETENT GENERIC of the matched class ties the real "
     "specific wiring (axis C: 8 supports, 0 counters) -- 'beats scramble' != "
     "'predicts activity'. The null must be COMPETENT. [SYNTHETIC-HEAVY HYPOTHESIS]",
     "EXP-PL18", "synthetic_validation", "mixed",
     ["docs/research/META_WHAT_WIRING_BUYS.md"]),
    ("F-CONNECTOME-LOSES-CUE",
     "On real fly EPG data, connectome-drive models do NOT beat a trivial raw-cue / "
     "low-pass-cue baseline (lose by ~17-21deg); this is a failure of the tested "
     "approach, not proof of fundamental incapability. [BIOLOGICAL]",
     "EXP-NEWDATA02", "held_out_biological_prediction", "negative",
     ["docs/research/NEWDATA02_RECURRENT_DYNAMICS.md"]),
    ("F-SENSORY-ENTRY",
     "Anatomically-correct sensory-ENTRY drive beats command-output drive and nulls "
     "(gustatory +5.28 vs olfactory -0.62) -- held-out ANATOMY, not activity. [BIOLOGICAL-ANATOMY]",
     "EXP-FLY12", "held_out_biological_prediction", "positive",
     ["docs/research/FLY12_SENSORY_ENTRY.md"]),
    ("F-MEMORY-SILENT-STATE",
     "The learned memory lives in the silent-persistent synaptic state, not current "
     "activation; the lowest sufficient measurement channel is spikes + the KC code. "
     "[SYNTHETIC/in-silico]",
     "EXP-BWSI01", "synthetic_validation", "positive", ["docs/BWSI_PROJECT.md"]),
    ("F-CORRELATION-NEQ-STORAGE",
     "Correlation with learning != storage: a decoy co-varying with the memory (corr "
     "0.9999) can be causally inert; only ablate/restore distinguishes store from "
     "epiphenomenon. [SYNTHETIC/in-silico causal]",
     "EXP-BWSI02", "causal", "positive", ["docs/BWSI_PROJECT.md"]),
    ("F-STRUCTURE-INSUFFICIENT",
     "From static preserved-tissue-like structure you recover the memory PATTERN but "
     "not its functional MAGNITUDE; the presynaptic release factor is the bottleneck "
     "and is NOT closed by living calibration under realistic variance. [SYNTHETIC]",
     "EXP-BWSI04", "synthetic_validation", "negative",
     ["docs/research/BWSI04_STATIC_RECONSTRUCTION.md"]),
    ("F-PRESERVATION-GAP",
     "No reviewed study recovers a synapse's functional weight from preserved tissue "
     "and validates it against that synapse's prior living function (literature; not "
     "an OBRI result). The absence is itself a finding; signatures UNTESTED not disproven.",
     "EXP-BWSI05", "qualification", "negative",
     ["docs/research/BWSI05_PRESERVATION_MATRIX.md"]),
    ("F-SCALAR-WEIGHT-INSUFFICIENT",
     "One scalar synaptic weight is not robustly sufficient; the pre/post "
     "decomposition (W2) is the minimum across readout type and plasticity rule. "
     "[SYNTHETIC/in-silico]",
     "EXP-BWSI03", "synthetic_validation", "mixed", ["docs/SCOREBOARD.md"]),
    ("F-IDENTITY-DISCARDABLE",
     "The exact synapse-by-synapse wiring IDENTITY is NOT part of the minimal "
     "checkpoint at either the KC->MBON or PN->KC stage; a competent generic of the "
     "matched class + learned state reconstructs learned behaviour. [SYNTHETIC/in-silico]",
     "EXP-CHKPT01", "synthetic_validation", "positive", ["docs/CHECKPOINT_PROJECT.md"]),
    ("F-CHECKPOINT-COMPOSES",
     "The per-axis checkpoint minimizations COMPOSE into one 24.4 KB serialized blob "
     "(~11x smaller than compact, ~183x vs dense) for the clean three_factor rule; "
     "they do NOT compose for the noisy magnitude_dependent rule. [SYNTHETIC/in-silico]",
     "EXP-CHKPT04", "synthetic_validation", "mixed", ["docs/SCOREBOARD.md"]),
    ("F-ALLEN01-POSITIVE",
     "A neuron's activity carries population information BEYOND the stimulus, "
     "recoverable from an incomplete population (held-out-trial dR2 +0.146 "
     "[0.106,0.239]); same-session only. [BIOLOGICAL]",
     "EXP-ALLEN01", "held_out_biological_prediction", "positive",
     ["docs/research/ALLEN01_RESULTS.md"]),
    ("F-CROSS-DAY-FAILS",
     "A frozen population decoder does NOT transfer across days/animals (NL03 "
     "week-apart R2 -0.315; IBL01 cross-animal at/below chance); the representation is "
     "present but its implementation is individual-and-recording-specific. [BIOLOGICAL]",
     "EXP-IBL01", "cross_session_biological_generalization", "negative",
     ["docs/research/IBL01_RESULTS.md", "docs/research/NL01_NL02_NL03_RESULTS.md"]),
    ("F-CROSS-DAY-RECOVERABLE",
     "The cross-day drift is in the latent MAP, not the output: unsupervised alignment "
     "fixes adjacent days, and ~30s of supervised recalibration recovers 76% of the "
     "retrain ceiling week-apart. [BIOLOGICAL]",
     "EXP-NL04", "cross_session_biological_generalization", "mixed",
     ["docs/research/NL04_RESULTS.md"]),
    ("F-SUBJECT-IDENTITY",
     "A persistent, subject-SPECIFIC representation is recoverable across sessions "
     "(LEARN02 subject-identifiability 6x chance; IBL01 individual-gap CI excludes 0) "
     "-- but this is identity/decoding, NOT a stored memory. [BIOLOGICAL]",
     "EXP-IBL01", "cross_session_biological_generalization", "mixed",
     ["docs/research/IBL01_RESULTS.md", "docs/research/LEARN02_RESULTS.md"]),
    ("F-LEARNED-STATE-DRIFT-CONFOUND",
     "A learned-state latent inferred from mesoscale resting-state dF/F is "
     "indistinguishable from UV-isosbestic drift and HURTS prediction vs a no-state "
     "baseline (LEARN01/LEARN02); 'not recoverable by this design', not 'does not "
     "persist'. [BIOLOGICAL]",
     "EXP-LEARN01", "held_out_biological_prediction", "negative",
     ["docs/research/LEARN01_RESULTS.md", "docs/research/LEARN02_RESULTS.md"]),
    ("F-DECODER-NOT-SYNAPSE",
     "A decoder checkpoint can be serialized bit-exact and its function/subspace are "
     "identifiable, but it NEVER provides a biological synaptic weight -- the "
     "critical_measurement_gap stays open. [BIOLOGICAL/MODEL]",
     "EXP-CHKPT-REAL", "held_out_biological_prediction", "mixed",
     ["docs/research/CHKPT_REAL_RESULTS.md"]),
    ("F-NO-HUMAN-BRAIN",
     "No OBRI result demonstrates reconstruction of a real human brain. All E3 "
     "(mechanistic) results are synthetic; biological results are held-out PREDICTION "
     "or cross-session DECODING, never mechanistic validation or memory/identity.",
     "EXP-CHKPT-REAL", "qualification", "mixed", ["docs/SCOREBOARD.md"]),
    ("F-EMERGENCE-CONDITIONAL",
     "Firing regime is set by connectome STRUCTURE not size; degree+E/I-matched nulls "
     "never ignite, and the real connectome ignites only CONDITIONALLY on a captured "
     "recurrent core. [SYNTHETIC scaling]",
     "EXP-NSE04", "synthetic_validation", "mixed", ["docs/SCOREBOARD.md"]),
]


def build_findings():
    out = []
    exp_ids = {e["id"] for e in EXPERIMENTS}
    for fid, claim, exp_id, ecls, polarity, sources in FINDINGS:
        assert exp_id in exp_ids, f"finding {fid} links to unknown experiment {exp_id}"
        assert ecls in EVIDENCE_CLASSES, (fid, ecls)
        assert polarity in VERDICTS, (fid, polarity)
        rec = {
            "id": fid,
            "claim": claim,
            "experiment_id": exp_id,
            "evidence_class": ecls,
            "polarity": polarity,
            "obri_result": not claim.strip().lower().startswith("no reviewed study")
                           and "literature" not in claim.lower().split(";")[0]
                           and fid != "F-PRESERVATION-GAP",
            "source_paths": [SB] + list(sources),
        }
        rec["content_hash"] = content_hash({k: rec[k] for k in rec if k != "content_hash"})
        out.append(rec)
    return out


def write_jsonl(path, records):
    with open(path, "w") as f:
        for r in records:
            f.write(json.dumps(r, ensure_ascii=True) + "\n")


def main():
    os.makedirs(REG, exist_ok=True)
    # Guard against duplicate ids.
    ids = [e["id"] for e in EXPERIMENTS]
    assert len(ids) == len(set(ids)), "duplicate experiment ids"
    findings = build_findings()
    fids = [f["id"] for f in findings]
    assert len(fids) == len(set(fids)), "duplicate finding ids"
    write_jsonl(os.path.join(REG, "experiments.jsonl"), EXPERIMENTS)
    write_jsonl(os.path.join(REG, "findings.jsonl"), findings)
    print(f"wrote {len(EXPERIMENTS)} experiments, {len(findings)} findings")


if __name__ == "__main__":
    main()
