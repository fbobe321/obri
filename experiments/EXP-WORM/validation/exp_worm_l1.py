"""EXP-WORM-L1 — the cleared Level-1 circuit-participation benchmark, expressed as a WP-F
IMMUTABLE validation manifest + run plan.

This module makes EXP-WORM-L1 RUN-READY: it seals the design's pre-committed decision rule into
an `ExperimentManifest` (so it inherits the harness leakage / exactly-once / matched-null /
review-on-GO guards) and documents the real plan-builder contracts that the supervisor's launcher
wires to the frozen inputs. It DOES NOT run the real evaluation — the L1 RUN is gated on
completion of the frozen receptor-sign eval (see L1_RUN_READINESS.md).

Design source of truth (do NOT re-open at scoring time):
  * experiments/EXP-WORM/SHIU2024_PRIOR_ART_AND_L1_BENCHMARK.md  (v2, 8 review fixes closed)
  * experiments/EXP-WORM/EXP-WORM-L1_REVIEW.md                   (the review that cleared it)

The single PRIMARY decision rule (§4.2, review B1/B2/M1/M2/M3):
  metric      = per-SOURCE Average Precision (AP), averaged over held sources, FIRST-HOP (d=1)
  baseline    = TARGET-MARGINAL participation predictor (TRAIN per-target response rate)
  model (rung ii) = connectome reachability + receptor-grounded postsynaptic sign
  decisive null = receptor-SIGN shuffle (flip_matched; the control Shiu did NOT run)
  CI          = held-source paired bootstrap; GO iff Δ>0 AND CI excludes 0 AND p(vs decisive
                matched null) <= alpha, in the FIRST-HOP stratum.  A NULL is a valid outcome.

Everything heavy (loading the real DANDI:001075 cache, the Cook graph, the receptor-sign table,
computing the drive scores and APs) lives in the caller-supplied plan builders and is executed
ONLY by the gated launcher — never at import, never here. The `--dry-run` entry proves the
pipeline PLUMBING on a TINY SYNTHETIC slice and is loudly flagged synthetic / plumbing-only
(NOT a result, NOT biology).
"""
from __future__ import annotations

import hashlib
import os
from typing import Dict, List, Sequence, Tuple

import numpy as np

import _bootstrap  # noqa: F401  (puts gpu/fleet/modular on sys.path)
from manifest import (ComputeBudget, DecisionRule, Endpoint, ExperimentManifest, ModelArm,
                      NullSpec)
from harness import ArmPlan, FixedObservations, NullPlan, ValidationHarness

HERE = os.path.dirname(os.path.abspath(__file__))
EXP_WORM = os.path.normpath(os.path.join(HERE, ".."))

# --- frozen constants reused verbatim from the committed CELEGANS01/SNSR experiments --------- #
SIGN_THR_MEAS = 0.10      # |ΔF/F| participation threshold (exp_celegans01.py:28) — data-independent
CONF_THR = 0.75           # stim+response identity confidence (exp_celegans01.py:27)
MIN_CANDIDATES = 8        # drop per-source AP with < 8 candidates  (review m4)
MIN_POSITIVES = 2         # drop per-source AP with < 2 positives   (review m4)

# --- the frozen inputs L1 consumes (paths are committed assets; checksummed into the manifest) #
FROZEN_INPUTS = {
    "cook_herm":          os.path.join(EXP_WORM, "gpu", "outputs", "cook_herm.npz"),
    "receptor_sign":      os.path.join(EXP_WORM, "gpu", "receptor_sign_table.npz"),
    "receptor_sign_prov": os.path.join(EXP_WORM, "gpu", "receptor_sign_table.provenance.json"),
    "relay_motifs_v4":    os.path.join(EXP_WORM, "..", "EXP-CAUSAL2HOP", "relay_motifs_v4.json"),
    "frozen_twin":        os.path.join(EXP_WORM, "..", "EXP-CELEGANS01", "cache", "frozen_twin.pkl"),
}


def frozen_input_checksums() -> Tuple[Tuple[str, str], ...]:
    """sha256 of each frozen asset file. Pure input preparation (deterministic hash of files
    already on disk) — NOT an evaluation. Missing files are reported as 'MISSING' so a readiness
    check surfaces them rather than crashing the launcher."""
    out: List[Tuple[str, str]] = []
    for name, path in FROZEN_INPUTS.items():
        p = os.path.normpath(path)
        if not os.path.exists(p):
            out.append((name, "MISSING"))
            continue
        h = hashlib.sha256()
        with open(p, "rb") as f:
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
        out.append((name, h.hexdigest()))
    return tuple(out)


# --------------------------------------------------------------------------- #
# The immutable L1 manifest (the pre-committed contract)
# --------------------------------------------------------------------------- #
def build_l1_manifest(observations_checksum: str,
                      train_ids: Sequence[str],
                      held_ids: Sequence[str],
                      *,
                      synthetic: bool,
                      observations_name: str = "DANDI001075-stim-participation",
                      frozen_checks: Tuple[Tuple[str, str], ...] = (),
                      experiment_id: str = "EXP-WORM-L1") -> ExperimentManifest:
    """Seal the EXP-WORM-L1 manifest. Parametrised by the sealed-observations checksum + the
    committed identity split so the SAME contract seals against the real DANDI observations (at
    gated launch) or a synthetic slice (dry-run). `synthetic=True` loudly flags a plumbing run.

    Invariants enforced at seal (manifest.py): train/held disjoint + non-empty; endpoint scored on
    held; >=1 matched null and the DECISIVE null matched; equal free-param DOF between the compared
    arms (both 0 — rank-based, no fitted model-side threshold). Sealing an unsound design raises.
    """
    arms = (
        # BASELINE = the L1 analogue of stimulus_only_predictor that BEAT the model at L2:
        # rank each held source's candidates by TRAIN per-target participation rate (B1).
        ModelArm(name="target_marginal", role="baseline",
                 modules_on=("train_target_participation_rate",),
                 free_param_names=(),   # train-estimated marginal; no fitted model-side DOF
                 provenance="[MEASURED] TRAIN per-target participation marginal (snsr01 stim-only analogue)"),
        # MODEL = rung (ii): structural reachability + receptor-grounded POSTSYNAPTIC sign.
        ModelArm(name="reach_receptor_sign", role="model",
                 modules_on=("cook_reachability", "receptor_sign"),
                 free_param_names=(),   # threshold-free rank of the signed-drive score; no fitted DOF
                 provenance="[MEASURED topology]+[receptor-grounded sign, zero DANDI access] signed reachability drive"),
    )
    nulls = (
        # DECISIVE matched null: permute receptor-sign assignment preserving +/- ratio.
        NullSpec(name="sign_shuffle", kind="flip_matched", k=200,
                 description="permute receptor_sign_table signs, preserve +/- ratio (the control Shiu did NOT run)"),
        # corroborating matched nulls (necessity bar: real >> ALL THREE, each CI-separated).
        NullSpec(name="wiring_shuffle", kind="degree_matched", k=200,
                 description="degree-preserving directed-configuration-model shuffle of the Cook graph + symmetric gap shuffle"),
        NullSpec(name="proximity", kind="distance_matched", k=200,
                 description="distance-preserving / inter-neuron-proximity-matched null (controls the C. elegans spatial confound, review M4)"),
    )
    endpoint = Endpoint(
        metric="per_source_first_hop_AP",
        endpoint_type="participation_classification",
        direction="greater",
        scored_on="held",
        chance_level=None,   # AP chance = MEASURED prevalence, computed + reported at run (B2/m4), never 0.5
    )
    decision_rule = DecisionRule(
        model_arm="reach_receptor_sign",
        baseline_arm="target_marginal",
        decisive_null="sign_shuffle",
        alpha=0.05,
        require_ci_excludes_0=True,
        note=("PRIMARY GO (first-hop): model AP > target-marginal AP, held-source paired CI "
              "excludes 0, AND model beats the MATCHED sign-shuffle null (p<=0.05). Aggregate + "
              "deep (d>=2) strata reported but do NOT by themselves license a participation claim. "
              "A GO routes to INDEPENDENT ADVERSARIAL REVIEW; a NULL (first-hop-small / deep-null) "
              "is the null-leaning prior and a fully valid, publishable outcome."),
    )
    compute_budget = ComputeBudget(
        fit_method="rank-based signed reachability (CPU)",
        max_free_params_per_arm=0,   # rank-based, threshold-free: zero fitted DOF either arm
        device="cpu",
        notes="CPU-only; numpy. Must NOT contend with the frozen .22/.21 receptor-sign GPUs.",
    )
    return ExperimentManifest.build(
        experiment_id=experiment_id,
        protocol_version="exp-worm-l1/2",   # design doc v2, 8 review fixes
        synthetic=synthetic,
        arms=arms,
        observations_name=observations_name,
        observations_checksum=observations_checksum,
        train_ids=tuple(train_ids),
        held_ids=tuple(held_ids),
        nulls=nulls,
        endpoint=endpoint,
        decision_rule=decision_rule,
        compute_budget=compute_budget,
        frozen_input_checksums=frozen_checks,
        review_required_on="consequential_positive",
    )


# --------------------------------------------------------------------------- #
# Per-source first-hop Average Precision (numpy-only; no sklearn in venv-eworm)
# --------------------------------------------------------------------------- #
def average_precision(y_true: np.ndarray, scores: np.ndarray) -> float:
    """AP = area under the precision-recall curve via the step-sum sum_k (R_k - R_{k-1}) P_k,
    ranking candidates by descending score (ties broken by stable order). Matches sklearn's
    average_precision_score convention. Returns nan if there are no positives."""
    y_true = np.asarray(y_true, float)
    scores = np.asarray(scores, float)
    P = float(y_true.sum())
    if P <= 0 or len(y_true) == 0:
        return float("nan")
    order = np.argsort(-scores, kind="stable")
    yt = y_true[order]
    tp = np.cumsum(yt)
    fp = np.cumsum(1.0 - yt)
    precision = tp / np.maximum(tp + fp, 1e-12)
    recall = tp / P
    rec_prev = np.concatenate(([0.0], recall[:-1]))
    return float(np.sum((recall - rec_prev) * precision))


# --------------------------------------------------------------------------- #
# REAL run — plan-builder CONTRACTS (documented; wired + executed ONLY by the gated launcher)
# --------------------------------------------------------------------------- #
# The supervisor's launcher (see L1_RUN_READINESS.md) supplies these four callables. They are
# specified here so the contract is frozen with the manifest; they are intentionally NOT
# implemented against the real data in this module (the RUN is gated). Each held payload is the
# per-source candidate table: {candidate_neuron: {"dff": float, "hop": int, "dist": float}}.
#
#   baseline target_marginal:
#     make_targets(obs, train_ids) -> {target_neuron: train_participation_rate}
#       pure fn of TRAIN rows (obs.train_view) — per-target rate of |ΔF/F|>0.10 over train sources.
#       Reads NO held row -> leakage guard (run on this baseline builder) passes by construction.
#     fit(targets) -> targets                      (no fitted DOF)
#     held_metric(params, held_obs) -> {source: first_hop_AP}
#       label(A->r)=1 iff |measured ΔF/F|>0.10; candidates = recorded Cook-named != A (the honest
#       denominator incl. true non-responders, NOT the >=5-response positive-heavy set, review B2);
#       rank first-hop (d=1) candidates by target_marginal[r]; per-source AP; drop <8 cand / <2 pos.
#
#   model reach_receptor_sign:
#     make_targets(obs, train_ids) -> signed-reachability DRIVE from the frozen Cook graph +
#       receptor_sign_table ONLY (independent of all observations) -> trivially leakage-safe.
#     fit(targets) -> targets                      (no fitted DOF)
#     held_metric(params, held_obs) -> {source: first_hop_AP}  (same labels/denominator; rank by drive)
#
#   nulls (each shares the baseline train objective; perturb the MECHANISM, not the fit budget):
#     sign_shuffle (DECISIVE, flip_matched): permute receptor_sign_table signs, preserve +/- ratio.
#     wiring_shuffle (degree_matched): degree-preserving config-model shuffle of Cook + gap shuffle.
#     proximity (distance_matched): distance-preserving / proximity-matched drive.
#
# rung (iii) of the exploratory ladder (§4.2 d(iii)) = the ALREADY-FROZEN SNSR-01 twin
# (cache/frozen_twin.pkl), identical 145/29 split, NOT refit, scored on held once — a SECONDARY
# arm, never the primary GO.


# --------------------------------------------------------------------------- #
# SYNTHETIC dry-run — PLUMBING ONLY (NOT a result, NOT biology)
# --------------------------------------------------------------------------- #
def _synthetic_slice(seed: int = 0, n_src: int = 24, n_held: int = 6, n_cand: int = 24):
    """A tiny planted participation world with the SAME shape as real L1: per source, a candidate
    table with a measured ΔF/F, a hop distance, and a physical distance. First-hop candidates carry
    a planted per-source coupling to a per-candidate 'drive' so the reach+sign model beats the
    (source-independent) target-marginal — enough to exercise the AP + 3-null + decision + review
    PLUMBING (n_cand//2 >= MIN_CANDIDATES first-hop candidates per source). SYNTHETIC."""
    rng = np.random.default_rng(seed)
    src_ids = [f"SYNSRC{i:03d}" for i in range(n_src)]
    cand_ids = [f"CAND{j:03d}" for j in range(n_cand)]
    # per-candidate latent participation propensity + a model 'drive' that tracks it (first hop).
    propensity = rng.uniform(-0.4, 0.4, size=n_cand)
    drive = propensity + 0.15 * rng.standard_normal(n_cand)      # model signed-reachability proxy
    values: Dict[str, object] = {}
    for s in src_ids:
        table = {}
        # a per-SOURCE participation pattern the drive tracks but the target-marginal cannot (it is
        # source-independent) -> model AP > target-marginal AP, exercising a GO path.
        src_gain = float(rng.uniform(0.6, 1.0))
        for j, c in enumerate(cand_ids):
            hop = 1 if j < n_cand // 2 else 2                    # half first-hop, half deep
            base = src_gain * propensity[j] if hop == 1 else 0.0  # deep stratum near-null (prior)
            dff = float(base + 0.10 * rng.standard_normal())     # measured ΔF/F
            table[c] = {"dff": dff, "hop": hop, "dist": float(rng.uniform(1.0, 5.0)),
                        "_drive": float(drive[j])}               # carried for the synthetic model arm
        values[s] = table
    held = tuple(src_ids[-n_held:])
    train = tuple(src_ids[:-n_held])
    return values, train, held, drive


def _label(dff: float) -> int:
    return 1 if abs(float(dff)) > SIGN_THR_MEAS else 0


def _first_hop_ap_from_scores(held_obs, score_of):
    """Per-source first-hop AP: label=|ΔF/F|>0.10; rank first-hop candidates by score_of(cand_payload);
    drop per-source with <8 candidates or <2 positives (review m4)."""
    out: Dict[str, float] = {}
    for sid, table in held_obs.items():
        cands = [(c, p) for c, p in table.items() if int(p["hop"]) == 1]
        if len(cands) < MIN_CANDIDATES:
            continue
        y = np.array([_label(p["dff"]) for _, p in cands], float)
        if y.sum() < MIN_POSITIVES:
            continue
        s = np.array([score_of(p) for _, p in cands], float)
        ap = average_precision(y, s)
        if np.isfinite(ap):
            out[sid] = ap
    return out


def _syn_target_marginal_make_targets(obs: FixedObservations, train_ids):
    """Train-ONLY per-candidate participation rate (uses obs.train_view -> held rows hidden)."""
    tv = obs.train_view(train_ids)
    acc: Dict[str, List[float]] = {}
    for sid, table in tv.items():
        for c, p in table.items():
            acc.setdefault(c, []).append(float(_label(p["dff"])))
    return {c: float(np.mean(v)) for c, v in acc.items()}


def build_dry_run():
    """Build (manifest, obs, arms, nulls) for the SYNTHETIC plumbing run. Mirrors the real L1
    contract: target-marginal baseline vs reach+sign model, 3 matched nulls (decisive sign_shuffle),
    per-source first-hop AP endpoint, pre-committed decision rule."""
    values, train, held, drive = _synthetic_slice()
    obs = FixedObservations(values, name="SYNTHETIC-L1-participation-slice")

    def tm_held_metric(params, held_obs):          # baseline: rank by train target-marginal
        marg = params
        return _first_hop_ap_from_scores(held_obs, lambda p: marg.get("_const", 0.0) or 0.0)

    # baseline scores each candidate by its TRAIN marginal (looked up by candidate id).
    def tm_held_metric_real(params, held_obs):
        marg = params
        out = {}
        for sid, table in held_obs.items():
            cands = [(c, p) for c, p in table.items() if int(p["hop"]) == 1]
            if len(cands) < MIN_CANDIDATES:
                continue
            y = np.array([_label(p["dff"]) for _, p in cands], float)
            if y.sum() < MIN_POSITIVES:
                continue
            s = np.array([marg.get(c, 0.0) for c, _ in cands], float)
            ap = average_precision(y, s)
            if np.isfinite(ap):
                out[sid] = ap
        return out

    def model_make_targets(obs_, train_ids):       # model drive = structural, observation-free
        # pure function of the (synthetic) connectome proxy carried in payloads; reads NO ΔF/F.
        return {"kind": "signed_reachability_drive"}

    def model_held_metric(params, held_obs):
        return _first_hop_ap_from_scores(held_obs, lambda p: p["_drive"])

    def sign_shuffle_null(seed, held_obs):         # decisive flip_matched: permute the sign of drive
        rng = np.random.default_rng(seed + 10_000)
        signs = rng.choice([-1.0, 1.0], size=1)[0]
        flip = rng.permutation(np.array([1.0, -1.0] * 64))  # marginal-preserving sign flips
        k = {"i": 0}
        def score(p):
            k["i"] += 1
            return p["_drive"] * flip[k["i"] % len(flip)] * signs
        return _first_hop_ap_from_scores(held_obs, score)

    def wiring_shuffle_null(seed, held_obs):       # degree_matched: shuffle drive across candidates
        rng = np.random.default_rng(seed + 20_000)
        def score(p):
            return p["_drive"] + rng.standard_normal()      # degree-preserving destroys targeting
        return _first_hop_ap_from_scores(held_obs, score)

    def proximity_null(seed, held_obs):            # distance_matched: rank by proximity, not wiring
        def score(p):
            return -float(p["dist"])
        return _first_hop_ap_from_scores(held_obs, score)

    arms = {
        "target_marginal": ArmPlan(
            name="target_marginal", make_targets=_syn_target_marginal_make_targets,
            fit=lambda t: t, held_metric=tm_held_metric_real, free_params=()),
        "reach_receptor_sign": ArmPlan(
            name="reach_receptor_sign", make_targets=model_make_targets,
            fit=lambda t: t, held_metric=model_held_metric, free_params=()),
    }
    nulls = [
        NullPlan(name="sign_shuffle", k=60, null_held_metric=sign_shuffle_null),
        NullPlan(name="wiring_shuffle", k=60, null_held_metric=wiring_shuffle_null),
        NullPlan(name="proximity", k=60, null_held_metric=proximity_null),
    ]
    manifest = build_l1_manifest(
        observations_checksum=obs.checksum, train_ids=train, held_ids=held,
        synthetic=True, observations_name=obs.name,
        frozen_checks=frozen_input_checksums(),
        experiment_id="EXP-WORM-L1-DRYRUN-SYNTHETIC")
    return manifest, obs, arms, nulls


def main(argv=None):
    import argparse
    ap = argparse.ArgumentParser(description="EXP-WORM-L1 manifest + SYNTHETIC plumbing dry-run")
    ap.add_argument("--dry-run", action="store_true",
                    help="run the SYNTHETIC plumbing-only pipeline (NOT the real L1 evaluation)")
    ap.add_argument("--seal-only", action="store_true",
                    help="build+verify the synthetic-checksum manifest and print it; no run")
    args = ap.parse_args(argv)

    if args.seal_only or not args.dry_run:
        # Seal against a placeholder checksum to prove the manifest VALIDATES (readiness check).
        m = build_l1_manifest(observations_checksum="0" * 64,
                              train_ids=tuple(f"t{i}" for i in range(145)),
                              held_ids=tuple(f"h{i}" for i in range(29)),
                              synthetic=True, frozen_checks=frozen_input_checksums())
        print("[seal] manifest sealed + verified:", m.verify())
        print("[seal] checksum:", m.checksum)
        print("[seal] decisive null matched:",
              next(n.matched for n in m.nulls if n.name == m.decision_rule.decisive_null))
        print("[seal] frozen inputs:")
        for name, chk in m.frozen_input_checksums:
            print(f"        {name:20s} {chk[:16]}{'  <-- MISSING' if chk == 'MISSING' else ''}")
        if not args.dry_run:
            return 0

    print("\n" + "=" * 72)
    print("EXP-WORM-L1 DRY-RUN  ***SYNTHETIC / PLUMBING-ONLY — NOT A RESULT, NOT BIOLOGY***")
    print("=" * 72)
    manifest, obs, arms, nulls = build_dry_run()
    fired = []
    rec = ValidationHarness(manifest, obs,
                            review_hook=lambda r: fired.append(r)).run(arms, nulls)
    print("-" * 72)
    print("synthetic           :", rec.synthetic, "(True => plumbing fixture, NOT biology)")
    print("manifest_verified   :", rec.manifest_verified)
    print("leakage_guard       :", rec.leakage_guard.get(
        "train_objective_bit_identical_under_held_corruption"))
    print("endpoint            :", manifest.endpoint.metric,
          "| held sources scored:", rec.benchmark.primary.model.n,
          "| free params/arm:", rec.compute.arm_free_params)
    print("primary delta (AP)  :", rec.benchmark.primary.delta_mean, "ci", rec.ci,
          "excl0", rec.ci_excludes_0)
    for nr in rec.nulls:
        print(f"null {nr.name:16s}: {nr.description}  null_mean="
              f"{nr.null_mean}  p={_fmt(nr)}")
    print("p_decisive_null     :", rec.p_decisive_null, "(vs MATCHED sign_shuffle)")
    print("DECISION            :", rec.decision)
    print("review hook fired   :", len(fired), "(GO routes to independent review; NO self-promote)")
    print("=" * 72)
    print("PLUMBING VERDICT: pipeline executes end-to-end (manifest seal -> leakage guard ->")
    print("train-only fit -> exactly-once held AP -> 3 matched nulls -> paired CI -> decision ->")
    print("review routing). This is SYNTHETIC; it is NOT the EXP-WORM-L1 result.")
    return 0


def _fmt(nr):
    if nr.n_shuffles and nr.nulls_ge_model is not None:
        return (nr.nulls_ge_model) / (nr.n_shuffles + 1)
    return None


if __name__ == "__main__":
    raise SystemExit(main())
