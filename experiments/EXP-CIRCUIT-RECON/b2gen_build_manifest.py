"""
RECON-B2-GENERALIZE — frozen manifest builder.

Composes the pre-registration manifest from TWO already-committed sources (no new
model scoring): the CONFIRMED all-active manifest (cells, long-square fit splits,
cre lines, reliability) and the DATA-ONLY ramp feasibility statistic
(b2gen_feasibility.json). Emits b2gen_manifest.json with:
  - frozen cell list + per-cell cross-protocol (Ramp) splits (fit = long-square;
    test = withheld Ramp; neither model is ever fit to the Ramp)
  - per-cell ramp EXCITABILITY reliability (rheobase mean / sd / cv / per-cell MDE)
  - per-cell ramp TIMING reliability ceiling + CI (the reliability-valid gate)
  - eligibility tiers (ramp_usable; excitability_primary; timing_reliable_subset)
  - the frozen endpoint definitions, seeds, and decision rule

The AdEx-LS baseline params and the all-active models are REUSED VERBATIM from the
confirmed experiment (allactive/ckpt_ls_control/*_lsfit.json and the shipped Allen
all-active fits) — B2 adds NO refit. Only new sims are the all-active + AdEx-LS
forward runs on the withheld Ramp stimulus (heavy all-active NEURON work deferred).
seed=20261127.
"""
import json

NR = "experiments/EXP-NEURON-RECON"
AA = f"{NR}/allactive"
HERE = "experiments/EXP-CIRCUIT-RECON"
SEED = 20261127

confirm = json.load(open(f"{AA}/confirm_manifest.json"))
feas = json.load(open(f"{HERE}/b2gen_feasibility.json"))

# load ramp sweep numbers directly from the feasibility pass is not stored; re-derive
# from the NWB index would need the venv — instead store the ramp sweeps the feasibility
# used by reading them back through the per-cell protocol inventory we already cached.
proto = json.load(open(f"{HERE}/b2gen_protocol_inventory.json"))  # {cid: {protocol: count}}

cells = {}
for cid in confirm["confirm_eligible_cells"]:
    cm = confirm["cells"][cid]
    fe = feas["cells"][cid]
    ramp = fe.get("ramp") or {}
    e1 = ramp.get("E1_full_gamma") or {}
    e2 = ramp.get("E2_rheobase_pa") or {}
    e3 = ramp.get("E3_early_gamma") or {}
    n_spk = ramp.get("n_spiking_rep", 0)
    n_rep = ramp.get("n_rep", 0)
    ramp_usable = bool(n_rep >= 2 and n_spk >= 2)
    rheo_defined = bool(e2 and e2.get("sd") is not None)
    # per-cell excitability MDE on the ramp rheobase scalar: 1.96 * sd / sqrt(n)
    rheo_mde = None
    if rheo_defined and e2.get("n"):
        rheo_mde = round(1.96 * e2["sd"] / (e2["n"] ** 0.5), 2)
    timing_reliable = bool(e1.get("ci") and e1["ci"][0] > 0)  # CI_lo>0 gate (B1 recipe)
    cells[cid] = {
        "cre": cm["cre"], "layer": cm["layer"], "htr3a": cm["htr3a"],
        "fit_long_square": {  # REUSED verbatim from confirm splitA (model fit domain)
            "passive_fit_LS_neg": cm["passive_fit_LS_neg"],
            "fit_LS": cm["splitA"]["fit_LS"], "fit_amps": cm["splitA"]["fit_amps"],
            "ls_rheobase_pa": cm["splitA"]["rheobase_pa"],
        },
        "test_ramp": {  # WITHHELD protocol (neither model ever fit here)
            "n_ramp_rep": n_rep, "n_spiking_rep": n_spk,
            "ramp_count_in_nwb": proto.get(cid, {}).get("Ramp"),
        },
        "ramp_excitability_reliability": {  # PRIMARY endpoint floor (model-free)
            "rheobase_pa_mean": e2.get("mean"), "rheobase_pa_sd": e2.get("sd"),
            "rheobase_cv": e2.get("cv"), "rheobase_n_rep": e2.get("n"),
            "rheobase_vals_pa": e2.get("vals"), "rheobase_mde_pa": rheo_mde,
            "ramp_vs_step_rheobase_shift_pa": (
                round(e2["mean"] - cm["splitA"]["rheobase_pa"], 1)
                if (e2.get("mean") is not None and cm["splitA"].get("rheobase_pa")) else None),
        },
        "ramp_timing_reliability": {  # SECONDARY (reliability-gated) ceiling
            "full_gamma_ceiling": e1.get("ceiling"), "full_gamma_ci": e1.get("ci"),
            "full_gamma_mde": e1.get("mde"), "n_pairs": e1.get("n_pairs"),
            "early_gamma_ceiling": e3.get("ceiling"), "early_gamma_ci": e3.get("ci"),
        },
        "within_type_donors_held": cm["within_type_donors_held"],
        "eligibility": {
            "ramp_usable": ramp_usable,
            "excitability_primary": bool(ramp_usable and rheo_defined),
            "timing_reliable": bool(ramp_usable and timing_reliable),
        },
    }

elig_exc = [c for c in cells if cells[c]["eligibility"]["excitability_primary"]]
elig_exc_nonh = [c for c in elig_exc if not cells[c]["htr3a"]]
elig_time = [c for c in cells if cells[c]["eligibility"]["timing_reliable"]]
elig_time_nonh = [c for c in elig_time if not cells[c]["htr3a"]]

# ---- frozen shift-magnitude strata for the non-Htr3a primary (review §2/§3/§6.1) ----
SHIFT_STRONG_PA = 20.0   # |ramp-step rheobase shift| >= 20 pA => accommodation-strong
def _shift(cid):
    return cells[cid]["ramp_excitability_reliability"]["ramp_vs_step_rheobase_shift_pa"]
accom_strong = [c for c in elig_exc_nonh if _shift(c) is not None and abs(_shift(c)) >= SHIFT_STRONG_PA]
accom_weak = [c for c in elig_exc_nonh if c not in accom_strong]
# two dominant-shift cells carrying the static-step gate (opposite signs)
dominant_shift_cells = sorted(elig_exc_nonh, key=lambda c: -abs(_shift(c) or 0))[:2]

man = {
    "experiment": "RECON-B2-GENERALIZE",
    "generated": "2026-11-28",
    "builds_on": {
        "claim": "CLM-NEURON-ALLACTIVE-RECON-CONFIRMED (model-class, not individual)",
        "confirm_commit": "9001986",
        "confirm_prereg_commit": "67fd348",
        "summary": "all-active multi-compartment model CLASS out-reconstructs reduced "
                   "AdEx on held-out frozen-noise spike timing (non-Htr3a +0.152 "
                   "CI[+0.061,+0.263]); MODEL-CLASS/morphology fidelity, NOT individual.",
    },
    "freeze": {
        "original_freeze_commit": "8b15032",
        "review_commit": "b03e3da",
        "refreeze": "this commit (v2) — applies B2GEN_DESIGN_REVIEW GO-WITH-QUALIFICATION "
            "conditions 1-5; blocker resolved (ramp NOT in all-active training); "
            "scoring specs + decision-rule robustness added; timing arm moved off "
            "critical path. Re-frozen BEFORE any ramp model score (still none in tree).",
    },
    "all_active_provenance": {   # ---- BLOCKER (review §1) RESOLVED: outcome (a) ----
        "question": "Did the Allen all-active optimization (template 491455321) use RAMP "
            "(or ramp-to-rheobase) features in its training objective? If yes, the ramp "
            "is withheld only for the AdEx-LS and the primary all-active-vs-AdEx contrast "
            "is confounded at the scored observable (ramp rheobase).",
        "verdict": "RESOLVED — outcome (a): ramp features were NOT used in the all-active "
            "training objective. The ramp is genuinely WITHHELD for BOTH model classes. "
            "The asymmetry-free (fit-on-steps, test-on-ramp) primary contrast is FAIR.",
        "evidence": [
            "REPO (per-cell, all 19): the shipped Allen all-active fit.json records "
            "`fitting.sweeps` = LONG SQUARE sweeps ONLY (e.g. 321707905->[45] LS 330pA; "
            "474267418->[40,28,37,38,39] all LS 30pA). No Ramp / Short Square / "
            "ramp-to-rheobase sweep appears in any cell's fit record.",
            "PUBLISHED METHODOLOGY (Nandi et al. 2022, Cell Reports, 'Single-neuron models "
            "linking electrophysiology, morphology, and transcriptomics'; PMC9793758 — the "
            "All-active Workflow that standardizes/extends Gouwens et al. 2018 Nat Commun "
            "9:710): all-active models are trained on features from a 1-s DC LONG-SQUARE "
            "current step at multiple amplitudes (subthreshold + rheobase/suprathreshold "
            "spiking). Quote: 'To validate each all-active model, we evaluated it on novel "
            "(i.e., not included in the training/optimization) current stimuli (noise "
            "stimuli).' RAMP and NOISE are explicitly HELD OUT from the optimization.",
            "CONSISTENCY: this is the same held-out status that made the CONFIRMED "
            "noise-timing result fair (noise was never in the all-active objective); the "
            "ramp has identical held-out status for the all-active.",
        ],
        "consequence": "Primary endpoint stays the ASYMMETRIC-BUT-FAIR all-active-vs-AdEx-LS "
            "contrast (both trained on long-square only; neither ever sees the ramp). No "
            "re-scope to the symmetric own-vs-donor arm is required. The standing caveat is "
            "recorded: the all-active is Allen's long-square-feature fit, not refit to these "
            "cells (model-class/morphology fidelity, NOT individual specificity).",
        "residual_caveat": "fit.json's `fitting.sweeps` is the pipeline's representative/"
            "fit_style sweep record, not a complete objective dump; the published All-active "
            "Workflow spec (long-square-only training; ramp+noise held out) is the primary "
            "evidence, with the fit.json long-square-only record fully consistent with it.",
    },
    "scientific_question": "Do the reconstructed all-active neuron models (NEVER re-fit) "
        "predict biological responses on a FULLY WITHHELD protocol class (slow Ramp) "
        "better than the reduced AdEx-LS, i.e. does model-class reconstruction GENERALIZE "
        "out-of-protocol; and does any generalization separate model-class from "
        "individual-specific structure (own vs same-type donor, operating-point-matched)?",
    "frozen_constants": {
        "seed": SEED, "gamma_delta_ms": 3.0,
        "sim_dt_ms_allactive": 0.025, "preroll_s": 1.0,
        "spike_detection_threshold_mV": -20.0, "spike_refractory_ms": 2.0,
        "fit_domain": "LONG-SQUARE only (passive on hyperpol steps + spiking Gamma fit "
            "on rheobase->moderate steps) — IDENTICAL to CONFIRM Option-A fit_ls_adex; "
            "all-active = shipped Allen long-square-feature fit. NEITHER model is ever "
            "fit to Ramp. Models REUSED VERBATIM (allactive/ckpt_ls_control + shipped AA).",
        "test_domain": "WITHHELD Ramp protocol (identical-slope repeats; 0->~800 pA over "
            "~33 s, 24 pA/s). Ramp never enters any fit.",
        "reliability_recipe": "EXACT B1/CONFIRM model-free recipe — inter-repeat pairwise "
            "gamma ceiling (Delta=3ms, CI_lo>0 gate) for timing; per-repeat SD of the "
            "current-at-first-spike for the excitability/rheobase scalar.",
    },
    "endpoints": {
        "PRIMARY_excitability": {
            "name": "Ramp dynamic-rheobase prediction error",
            "observable": "I* = injected current (pA) at the FIRST ramp spike "
                "(= ramp rheobase). Observed I*_obs = mean over ramp repeats (reliability "
                "SD known). Model I*_model = current at first spike of the model's ramp sim.",
            "per_cell_stat": "err_model = |I*_model - I*_obs| (pA).",
            "primary_contrast": "Delta_err = err(AdEx-LS) - err(all-active); positive => "
                "all-active generalizes better. Subgroup = non-Htr3a excitability_primary; "
                "mean Delta_err with cell-grouped bootstrap 95% CI (10k, seed 20261127).",
            "simple_baseline": "static-step-rheobase: predict I*_ramp = long-square step "
                "rheobase (NO accommodation). A model BEATS this only by capturing the "
                "ramp-vs-step accommodation shift (observed shift pre-computed per cell).",
            "mandatory_gate": "The all-active MUST ALSO beat the static-step-rheobase simple "
                "baseline CI-separated. This gate (review §2) is what makes the primary a "
                "MODEL-CLASS dynamic-accommodation-generalization test rather than a bare "
                "excitability/absolute-rheobase re-measure. Without it the Delta_err contrast "
                "is largely a static-excitability property (B1 lesson).",
            "scope_statement": "A model-class DYNAMIC-ACCOMMODATION generalization test — NOT "
                "a generic 'reconstruction' test and NOT an individual-specific claim.",
            "floor": "per-cell rheobase MDE = 1.96*SD/sqrt(n_rep); |Delta_err| below the "
                "cell's MDE is within biological noise.",
        },
        "SECONDARY_individual_vs_class": {
            "name": "own vs same-type donor all-active, ramp rheobase",
            "test": "Does the cell's OWN all-active predict its ramp rheobase better than "
                "a same-cre-line DONOR all-active? Pre-registered expectation (from the "
                "CONFIRMED model-class, not-individual result): own ~= donor (type-level).",
            "note": "This arm is SYMMETRIC (both are same-pipeline all-active fits) and so is "
                "unaffected by any fit-asymmetry concern; it is the fallback primary had the "
                "blocker resolved to outcome (b). Blocker resolved (a), so it stays secondary.",
        },
        "OFF_CRITICAL_PATH_timing": {
            "name": "operating-point-matched ramp spike-timing gamma (CLAIM-FREE)",
            "status": "MOVED OFF THE CRITICAL PATH (review §4). The only defensible timing "
                "finding — 'cross-protocol fine spike timing is not reliably testable in this "
                "data' — is ALREADY established MODEL-FREE by the feasibility pass (3/19 "
                "reliability-valid; data self-ceiling only 0.06-0.15). A 3-cell model "
                "comparison inside a [0,~0.12] band is uninformative.",
            "run_policy": "Do NOT dispatch as part of the primary ramp-sim batch. Run ONLY "
                "if cores are free AND the primary sims are done; it bears NO claim, not even "
                "directional. Removing it cuts ~1/3 of the deferred all-active ramp-sim load.",
            "scope": f"timing_reliable subset only (n={len(elig_time)}; non-Htr3a "
                f"n={len(elig_time_nonh)}).",
            "mandatory_control_if_run": "OPERATING-POINT (spike-COUNT) MATCH carried forward "
                "from EXP-NEURON-RECON CONTROL_RESULT: on the slow ramp spike COUNT varies "
                "88-120 across identical repeats, so raw Gamma conflates rate with timing. "
                "If run: (i) count-match each model to the data count by bisection on input "
                "gain (B1 recipe) with match-quality gate 'matched iff |Nm-Nd| <= max(2, "
                "0.10*Nd)'; (ii) because the DATA count itself varies across repeats, the "
                "frozen match target = per-repeat match then average (fallback: match to the "
                "median-count repeat); (iii) ALSO report the rate-robust count-conditioned "
                "coincidence index; (iv) NO timing statement for any unmatched sweep.",
        },
    },
    "scoring_specs": {   # ---- review §5 (frozen BEFORE scoring; avoid forking paths) ----
        "identical_extraction": "I*_model is extracted by the EXACT SAME ramp_window + "
            "current-at-first-spike function used for I*_obs in b2gen_feasibility.py; spike "
            "detection (-20 mV upward crossing, 2 ms refractory) is IDENTICAL across "
            "all-active, AdEx-LS, and data. The new ramp-windowed runner REUSES that function "
            "(imports it), it does not re-implement it.",
        "model_non_spiking_rule": "Ramp max ~800 pA and all observed rheobases are 47-371 pA, "
            "so every model SHOULD spike. Frozen rule if a model emits no first spike within "
            "the ramp-on window: set I*_model = ramp max current at window end (cap), which "
            "scores as a large (but finite) err; flag the cell as model_non_spiking=true and "
            "report the count separately. No silent drop.",
        "per_model_step_vs_ramp_diagnostic": "For EACH model (all-active, AdEx-LS) also "
            "simulate its LONG-SQUARE (STEP) rheobase and report it beside its simulated RAMP "
            "rheobase. This decomposes err/Delta_err into (i) an absolute-rheobase-CALIBRATION "
            "component (simulated-step vs observed-step) and (ii) a genuine ramp-vs-step "
            "ACCOMMODATION component (simulated ramp-step shift vs observed ramp-step shift) — "
            "directly answering review §2 (dynamic generalization vs excitability re-measure). "
            "One extra long-square sim per model (small vs the ramp sims).",
    },
    "baselines": {
        "passive_floor": "RC passive (no spikes) — trivial null (predicts no ramp spiking).",
        "static_step_rheobase": "simple baseline: ramp rheobase = long-square step rheobase.",
        "AdEx_LS": "strong baseline: reduced single-compartment AdEx fit on long-square "
            "(CONFIRM Option-A params, reused verbatim) — the point-neuron contrast.",
        "donor_all_active": "same-cre-line held donor all-active (individual-vs-class).",
    },
    "decision_rule": {
        "primary_subgroup": "non-Htr3a excitability_primary cells",
        "n_primary": len(elig_exc_nonh),
        "GENERALIZES": "n>=5 AND mean Delta_err>0 AND cell-bootstrap 95% CI lower bound>0 "
            "AND >=ceil(0.7n) cells individually positive AND the all-active also beats the "
            "static-step-rheobase simple baseline (CI-separated) AND leave-one-out robustness "
            "to dropping EACH of the two dominant-shift cells INDEPENDENTLY (review §6.1): "
            f"{dominant_shift_cells} — the Delta_err CI AND the static-step-beat must each "
            "stay separated>0 with either one removed. A positive that rests on a single cell "
            "does NOT qualify.",
        "shift_stratified_readout": {   # review §6.1 — report, not gate
            "threshold_pa": SHIFT_STRONG_PA,
            "accommodation_strong_cells": accom_strong,
            "accommodation_weak_cells": accom_weak,
            "spec": "Report Delta_err AND the static-step comparison SEPARATELY for "
                "accommodation-strong (|ramp-step shift|>=20 pA) vs weak cells. The "
                "generalization signal must live in the strong-shift stratum; a signal that "
                "appears only in weak-shift cells is an absolute-rheobase-calibration artifact, "
                "not accommodation generalization.",
        },
        "DOES_NOT_GENERALIZE": "n>=5 but CI includes 0 / mean<=0, OR the static-step-beat or "
            "either dominant-cell leave-one-out fails. HONEST READING (review §6.2 — BOTH "
            "must be stated, a negative is ambiguous between them): (1) the all-active "
            "model-class advantage is PROTOCOL-SPECIFIC (demonstrated on frozen-noise timing, "
            "not transferring to the slow-ramp accommodation regime); AND (2) SELECTION "
            "caveat — the ramp-usable non-Htr3a pool (9) is the CONFIRM non-Htr3a pool (11) "
            "MINUS the two Pvalb cells that most carried the confirmed noise result "
            "(330080937 dGamma +0.599; 333785935 +0.315), excluded data-only for emitting 0 "
            "ramp spikes, so a negative is ALSO consistent with 'the two highest-signal cells "
            "are simply absent from the ramp-usable set.' Do NOT over-attribute a negative to "
            "protocol-specificity alone.",
        "UNDERPOWERED": "n<5 (or realized after bootstrap that near-zero-shift cells dilute "
            "to UNDERPOWERED): report exact n, point estimate, CI; no claim. NOTE the design "
            "is LOW POWER for the 7/9-positive clause — ~2 of 9 cells have |shift|<=MDE and "
            "contribute Delta_err ~= 0 +/- noise (review §3); a true-but-small all-active "
            "advantage can land DOES_NOT_GENERALIZE or UNDERPOWERED (acceptable preserved "
            "negative).",
        "note": "A positive, a null, and a negative are all valid pre-registered outcomes. "
            "No ORKB/strong claim is registered by this file. A negative is itself a "
            "publishable SCOPING of the CONFIRM claim (model-class advantage not yet shown to "
            "transfer to a slow-ramp accommodation regime), consistent with preserve-negatives.",
    },
    "eligibility_tiers": {
        "ramp_usable": [c for c in cells if cells[c]["eligibility"]["ramp_usable"]],
        "excitability_primary": elig_exc,
        "excitability_primary_non_htr3a": elig_exc_nonh,
        "accommodation_strong_non_htr3a": accom_strong,   # |shift|>=20 pA (signal stratum)
        "accommodation_weak_non_htr3a": accom_weak,
        "dominant_shift_cells_leave_one_out": dominant_shift_cells,
        "timing_reliable_OFF_CRITICAL_PATH": elig_time,
        "timing_reliable_non_htr3a": elig_time_nonh,
        "ramp_unusable": [c for c in cells if not cells[c]["eligibility"]["ramp_usable"]],
        "ramp_unusable_reasons": {
            "330080937": "Pvalb — 0 ramp spikes (also a top-signal CONFIRM noise cell)",
            "333785935": "Pvalb — 0 ramp spikes (also a top-signal CONFIRM noise cell)",
            "478107198": "Htr3a — only 1 ramp sweep (no reliability pair)",
        },
    },
    "cells": cells,
}

OUT = f"{HERE}/b2gen_manifest.json"
json.dump(man, open(OUT, "w"), indent=2, default=float)
print(f"WROTE {OUT}")
print(f"ramp_usable={len(man['eligibility_tiers']['ramp_usable'])}  "
      f"excitability_primary={len(elig_exc)} (non-Htr3a={len(elig_exc_nonh)})  "
      f"timing_reliable={len(elig_time)} (non-Htr3a={len(elig_time_nonh)})")
print("ramp_unusable:", man['eligibility_tiers']['ramp_unusable'])
print("primary non-Htr3a cells:", elig_exc_nonh)
