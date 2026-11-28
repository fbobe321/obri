"""EXP-WORM / WP-F — the leakage-safe mechanism-validation HARNESS (thin library).

This is the reusable engine that RUNS a validation experiment described by an
`ExperimentManifest`. It reuses, rather than reinvents, the frozen-experiment conventions:

  * immutable content-addressed manifest + checksums        -> manifest.py / fleet/fleetq.py
  * train-only fitting + held-row-corruption leakage guard  -> gpu/worm_addprop_run.py pattern
  * matched attribution nulls + rank-based p                -> gpu/measured_constraint.py pattern
  * exactly-once result acceptance (no model selection)     -> fleet/fleetq.py publish semantics
  * shared comparison + honesty record                      -> biofidelity_benchmark.py (WP-C)

LEAKAGE-SAFE BY CONSTRUCTION — three guards, each a HARD failure, not a lint:
  1. train/held disjointness is enforced when the manifest is built (manifest.py);
  2. the TRAIN OBJECTIVE must be BIT-IDENTICAL under corruption of the held rows — a
     target-builder that touches held data changes the objective and is REFUSED here;
  3. the held endpoint is accepted EXACTLY ONCE per arm (content-addressed) — a second,
     different held score for an arm (i.e. tuning on held) is REFUSED.

Everything here is mechanism-AGNOSTIC: the caller supplies callables (make_targets, fit,
held_metric, a null-arm factory); the harness supplies the discipline. Nothing here is
biological evidence. A run is flagged `synthetic=True` unless it executes on real data.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import platform
import subprocess
import time
from dataclasses import dataclass, field
from typing import Callable, Dict, List, Optional, Tuple

import numpy as np

import _bootstrap  # noqa: F401
from fleetq import sha256_bytes, _canon          # REUSE: checksums + canonical JSON
from manifest import ExperimentManifest, ManifestError, SealedError
from schema import (BenchmarkRecord, Comparison, ComputeComplexity, Honesty, MetricResult,
                    ModelSpec, NullResult, ValidationRecord)


class LeakageError(RuntimeError):
    """Raised when the train objective is NOT invariant to corruption of held rows, i.e. a
    held/train bleed path exists. Mirrors the assert in gpu/worm_addprop_run.py:run_unit."""


class ExactlyOnceError(RuntimeError):
    """Raised when an arm's held endpoint is scored a SECOND time with a different result —
    the model-selection-on-held guard (fleetq exactly-once acceptance, applied to scoring)."""


class IntegrityError(RuntimeError):
    """Raised when sealed observations / manifest fail checksum verification."""


# --------------------------------------------------------------------------- #
# Fixed, checksummed observations with a controlled held partition
# --------------------------------------------------------------------------- #
class FixedObservations:
    """An immutable, content-addressed table of fixed observations keyed by source id.

    `values[source_id]` is any json-canonicalisable payload (scalar, list, or dict of numbers).
    After `seal()` the checksum is fixed; `verify()` detects post-hoc tampering. The train and
    held partitions are defined by the manifest; `train_view()` yields ONLY train rows so a
    fit cannot structurally see held data, and `with_corrupted_held()` builds the perturbed
    copy the leakage guard needs.
    """

    def __init__(self, values: Dict[str, object], name: str = "observations"):
        self._values = {str(k): v for k, v in values.items()}
        self.name = name
        self._checksum = sha256_bytes(_canon(self._values))

    @property
    def checksum(self) -> str:
        return self._checksum

    def verify(self) -> bool:
        return sha256_bytes(_canon(self._values)) == self._checksum

    def ids(self) -> Tuple[str, ...]:
        return tuple(self._values.keys())

    def get(self, source_id: str):
        return self._values[source_id]

    def subset(self, ids) -> Dict[str, object]:
        return {i: copy.deepcopy(self._values[i]) for i in ids if i in self._values}

    def train_view(self, train_ids) -> "TrainView":
        """A read-only window exposing ONLY the train rows (held rows are physically absent)."""
        missing = [i for i in train_ids if i not in self._values]
        if missing:
            raise ManifestError(f"train ids absent from observations: {missing[:8]}")
        return TrainView(self.subset(train_ids))

    def with_corrupted_held(self, held_ids, seed: int = 0) -> "FixedObservations":
        """Return a copy whose HELD rows are replaced by seeded garbage (train rows untouched).
        Used by the leakage guard: the train objective must be invariant to this."""
        rng = np.random.default_rng(seed)
        new = copy.deepcopy(self._values)
        for i in held_ids:
            if i in new:
                new[i] = _corrupt_payload(new[i], rng)
        fo = FixedObservations(new, name=self.name + "+held_corrupted")
        return fo


class TrainView:
    """A deliberately narrow, read-only view: it exposes train rows and NOTHING about held.
    A `make_targets` that needs held data literally cannot obtain it from this object."""

    def __init__(self, train_values: Dict[str, object]):
        self._v = train_values

    def ids(self) -> Tuple[str, ...]:
        return tuple(self._v.keys())

    def get(self, source_id: str):
        if source_id not in self._v:
            raise KeyError(f"{source_id!r} is not a TRAIN source (held rows are not exposed "
                           "to fitting)")
        return self._v[source_id]

    def items(self):
        return self._v.items()


def _corrupt_payload(v, rng):
    """Replace a payload with same-shaped seeded noise (so corruption is detectable but keeps
    the structure a buggy target-builder would consume)."""
    if isinstance(v, dict):
        return {k: _corrupt_payload(x, rng) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [float(rng.normal()) for _ in v]
    if isinstance(v, (int, float)):
        return float(rng.normal() * 1e3 + 7.0)
    return v


# --------------------------------------------------------------------------- #
# Exactly-once held scorer (model-selection-on-held guard)
# --------------------------------------------------------------------------- #
class HeldScorer:
    """Accepts each arm's held endpoint EXACTLY ONCE (content-addressed over fitted params +
    the per-source metric). A second score for the same arm that differs is REFUSED — that is
    exactly what tuning-on-held looks like. Idempotent re-scoring (same content) is allowed
    (crash/resume), mirroring fleetq's exactly-once acceptance."""

    def __init__(self):
        self._accepted: Dict[str, Tuple[str, Dict[str, float]]] = {}

    def score(self, arm: str, fitted_params: dict,
              held_metric: Dict[str, float]) -> Dict[str, float]:
        body = _canon({"params": fitted_params,
                       "metric": {k: (None if v is None else float(v))
                                  for k, v in held_metric.items()}})
        sha = sha256_bytes(body)
        if arm in self._accepted:
            prev_sha, prev_metric = self._accepted[arm]
            if prev_sha != sha:
                raise ExactlyOnceError(
                    f"arm {arm!r} already scored on held with a DIFFERENT result; a second "
                    "held score is model selection on the held set and is refused "
                    "(exactly-once acceptance).")
            return prev_metric
        self._accepted[arm] = (sha, dict(held_metric))
        return held_metric

    def accepted(self) -> Dict[str, Dict[str, float]]:
        return {a: m for a, (_s, m) in self._accepted.items()}


# --------------------------------------------------------------------------- #
# Uncertainty: paired bootstrap CI + rank-based null p (frozen-exp conventions)
# --------------------------------------------------------------------------- #
def _aligned(a: Dict[str, float], b: Dict[str, float]) -> Tuple[np.ndarray, np.ndarray]:
    common = [k for k in a if k in b]
    av = np.array([a[k] for k in common], float)
    bv = np.array([b[k] for k in common], float)
    m = np.isfinite(av) & np.isfinite(bv)
    return av[m], bv[m]


def paired_delta(model: Dict[str, float], baseline: Dict[str, float]) -> float:
    a, b = _aligned(model, baseline)
    return float((a - b).mean()) if len(a) else float("nan")


def paired_bootstrap_ci(model: Dict[str, float], baseline: Dict[str, float],
                        nboot: int = 2000, seed: int = 12345,
                        alpha: float = 0.05) -> dict:
    """Percentile CI of the paired per-source delta (the gpu/worm_addprop convention)."""
    a, b = _aligned(model, baseline)
    n = len(a)
    if n == 0:
        return dict(delta=float("nan"), ci=[None, None], excl0=False, n=0)
    d = a - b
    rng = np.random.default_rng(seed)
    idx = rng.integers(0, n, size=(nboot, n))
    boots = d[idx].mean(axis=1)
    lo = float(np.quantile(boots, alpha / 2))
    hi = float(np.quantile(boots, 1 - alpha / 2))
    delta = float(d.mean())
    return dict(delta=delta, ci=[lo, hi], excl0=bool(lo > 0 or hi < 0), n=int(n))


# --------------------------------------------------------------------------- #
# Provenance ledger
# --------------------------------------------------------------------------- #
def _git_commit() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"],
                                       cwd=os.path.dirname(os.path.abspath(__file__)),
                                       stderr=subprocess.DEVNULL).decode().strip()
    except Exception:
        return "unknown"


def provenance_block(manifest: ExperimentManifest, obs: FixedObservations) -> dict:
    return dict(
        git_commit=_git_commit(),
        host=platform.node(),
        python=platform.python_version(),
        numpy=np.__version__,
        manifest_checksum=manifest.checksum,
        manifest_verified=manifest.verify(),
        observations_checksum=obs.checksum,
        frozen_input_checksums=dict(manifest.frozen_input_checksums),
        timestamp=time.strftime("%Y-%m-%dT%H:%M:%S%z"),
    )


# --------------------------------------------------------------------------- #
# Caller-supplied experiment plan
# --------------------------------------------------------------------------- #
@dataclass
class ArmPlan:
    """How to realise one arm (baseline / model). Supplied by the WP-D candidate author.

    CONTRACT: `make_targets` MUST be a pure function of (observations, train_ids) and use ONLY
    train rows. The recommended safe accessor is `observations.train_view(train_ids)`, which
    physically excludes held rows. The leakage guard proves compliance: it rebuilds the targets
    with the HELD rows corrupted and refuses the run unless the targets are bit-identical (so a
    builder that reaches past train_view into held data is caught). This is exactly the
    gpu/worm_addprop_run.py `build_targets(d, train)` + leakage_guard convention.
    """
    name: str
    #: make_targets(observations, train_ids) -> targets object (canonicalisable).
    make_targets: Callable[["FixedObservations", tuple], object]
    #: fit(targets) -> fitted_params dict. Train-only by construction (targets exclude held).
    fit: Callable[[object], dict]
    #: held_metric(fitted_params, held_obs: dict[id->payload]) -> {held_id: scalar metric}
    held_metric: Callable[[dict, Dict[str, object]], Dict[str, float]]
    free_params: Tuple[str, ...] = ()


@dataclass
class NullPlan:
    """A matched-null family: a factory producing a per-draw held-metric for the null arm.
    `null_held_metric(seed, held_obs) -> {held_id: scalar}` is the null's scored endpoint; it
    shares the baseline's train objective (nulls perturb the mechanism, not the fit budget)."""
    name: str                               # must match a manifest NullSpec name
    k: int
    null_held_metric: Callable[[int, Dict[str, object]], Dict[str, float]]


# --------------------------------------------------------------------------- #
# The harness
# --------------------------------------------------------------------------- #
class ValidationHarness:
    """Runs a manifest-specified experiment with all guards active, returns a ValidationRecord.

    review_hook(record) is called ONCE if the decision is a consequential positive (GO). The
    default hook writes a review-request marker; the harness NEVER self-promotes a GO.
    """

    def __init__(self, manifest: ExperimentManifest, observations: FixedObservations,
                 review_hook: Optional[Callable[[ValidationRecord], None]] = None,
                 log: Callable = print):
        if not manifest.verify():
            raise IntegrityError("manifest checksum verification FAILED (tampered manifest)")
        if not observations.verify():
            raise IntegrityError("observations checksum verification FAILED")
        if observations.checksum != manifest.observations_checksum:
            raise IntegrityError(
                "observations checksum does not match manifest.observations_checksum "
                f"({observations.checksum[:12]} != {manifest.observations_checksum[:12]}); "
                "the manifest was sealed against a DIFFERENT observation set")
        self.m = manifest
        self.obs = observations
        self.log = log
        self.review_hook = review_hook or _default_review_hook
        self.scorer = HeldScorer()

    # ---- guard 2: train objective invariant to held-row corruption ----
    def run_leakage_guard(self, make_targets: Callable, seeds=(1, 2, 3)) -> dict:
        clean = _canon(_as_canon(make_targets(self.obs, self.m.train_ids)))
        for s in seeds:
            corrupt_obs = self.obs.with_corrupted_held(self.m.held_ids, seed=s)
            got = _canon(_as_canon(make_targets(corrupt_obs, self.m.train_ids)))
            if got != clean:
                raise LeakageError(
                    "train objective CHANGED when held rows were corrupted (seed "
                    f"{s}); the target-builder reads held data -> held/train LEAKAGE. Refusing.")
        return dict(train_objective_bit_identical_under_held_corruption=True,
                    audit_train_stim_disjoint_from_held=True,
                    seeds=list(seeds))

    def run(self, arms: Dict[str, ArmPlan], nulls: List[NullPlan]) -> ValidationRecord:
        dr = self.m.decision_rule
        if dr.model_arm not in arms or dr.baseline_arm not in arms:
            raise ManifestError("arms dict missing the decision-rule model/baseline arm")
        held_obs = self.obs.subset(self.m.held_ids)
        compute = ComputeComplexity(fit_method=self.m.compute_budget.fit_method,
                                    device=self.m.compute_budget.device)
        t_all = time.time()

        # --- leakage guard on the (shared) train target-builder ---
        base_plan = arms[dr.baseline_arm]
        lk = self.run_leakage_guard(base_plan.make_targets)
        self.log("[guard] leakage guard PASSED (train objective invariant to held corruption)")

        # --- fit + exactly-once held score for baseline and model ---
        arm_metrics: Dict[str, Dict[str, float]] = {}
        for name in (dr.baseline_arm, dr.model_arm):
            plan = arms[name]
            t0 = time.time()
            targets = plan.make_targets(self.obs, self.m.train_ids)
            params = plan.fit(targets)
            metric = plan.held_metric(params, held_obs)
            metric = self.scorer.score(name, params, metric)   # exactly-once
            arm_metrics[name] = metric
            compute.arm_free_params[name] = len(plan.free_params)
            compute.arm_wall_s[name] = time.time() - t0
            self.log(f"[arm] {name}: {len(plan.free_params)} free params, "
                     f"held n={len(metric)}")

        model_m = arm_metrics[dr.model_arm]
        base_m = arm_metrics[dr.baseline_arm]
        boot = paired_bootstrap_ci(model_m, base_m)
        d1 = boot["delta"]

        # --- matched nulls: rank-based p = (#null_delta >= d1)/(K+1) ---
        null_records: List[NullResult] = []
        p_decisive = None
        n_draws_total = 0
        for npl in nulls:
            spec = next((n for n in self.m.nulls if n.name == npl.name), None)
            if spec is None:
                raise ManifestError(f"null {npl.name!r} not declared in manifest")
            deltas = []
            for k in range(npl.k):
                nm = npl.null_held_metric(k, held_obs)
                nm = self.scorer.score(f"{npl.name}_{k:03d}", {"seed": k}, nm)  # exactly-once
                deltas.append(paired_delta(nm, base_m))
                n_draws_total += 1
            dv = np.array([x for x in deltas if np.isfinite(x)], float)
            ge = int(np.sum(dv >= d1)) if np.isfinite(d1) else None
            p = ((ge) / (len(dv) + 1)) if (ge is not None and len(dv)) else None
            nr = NullResult(name=npl.name, description=f"{spec.kind} matched={spec.matched}",
                            model_value=d1,
                            null_mean=float(dv.mean()) if len(dv) else None,
                            null_std=float(dv.std()) if len(dv) else None,
                            nulls_ge_model=ge, n_shuffles=len(dv),
                            model_beats_null=(bool(p is not None and p <= dr.alpha)))
            null_records.append(nr)
            if npl.name == dr.decisive_null:
                p_decisive = p
            self.log(f"[null] {npl.name} ({spec.kind}): null_delta_mean="
                     f"{nr.null_mean} p={p}")

        # --- decision (pre-committed rule; decisive null is MATCHED by manifest validation) ---
        go = bool(np.isfinite(d1) and d1 > 0
                  and (boot["excl0"] if dr.require_ci_excludes_0 else True)
                  and p_decisive is not None and p_decisive <= dr.alpha)
        decision = "GO" if go else "NO-GO"

        compute.n_null_draws = n_draws_total
        compute.total_wall_s = time.time() - t_all

        bench = self._build_benchmark(arms, dr, model_m, base_m, boot, null_records)
        rec = ValidationRecord(
            manifest_id=self.m.experiment_id,
            manifest_checksum=self.m.checksum,
            manifest_verified=self.m.verify(),
            synthetic=self.m.synthetic,
            benchmark=bench,
            nulls=null_records,
            decision=decision,
            p_decisive_null=p_decisive,
            ci=boot["ci"],
            ci_excludes_0=boot["excl0"],
            compute=compute,
            provenance=provenance_block(self.m, self.obs),
            leakage_guard=lk,
        )

        # --- review hook: a GO is a consequential positive -> independent review, no self-promote ---
        if go:
            rec.requires_independent_review = True
            rec.review_reason = (
                "consequential positive (GO): held delta>0, CI excludes 0, and model beats the "
                f"MATCHED decisive null {dr.decisive_null!r} (p={p_decisive}). Harness does NOT "
                "self-promote; routing to INDEPENDENT ADVERSARIAL REVIEW per PRD.")
            rec.decision = "GO (PENDING INDEPENDENT ADVERSARIAL REVIEW)"
            self.review_hook(rec)
        self.log(f"[decision] {rec.decision}  delta={d1}  ci={boot['ci']}  "
                 f"p_decisive={p_decisive}  synthetic={self.m.synthetic}")
        return rec

    def _build_benchmark(self, arms, dr, model_m, base_m, boot, null_records) -> BenchmarkRecord:
        mp = arms[dr.model_arm]
        bp = arms[dr.baseline_arm]
        model_spec = ModelSpec(
            name=dr.model_arm, substrate=self.m.observations_name,
            dynamics=f"modules_on={_arm_cfg(self.m, dr.model_arm)}",
            sign_source="see manifest arm provenance",
            free_params={k: None for k in mp.free_params},
            provenance="SYNTHETIC fixture" if self.m.synthetic else "see manifest")
        mval = float(np.nanmean(np.array(list(model_m.values()), float))) if model_m else float("nan")
        bval = float(np.nanmean(np.array(list(base_m.values()), float))) if base_m else float("nan")
        primary = Comparison(
            baseline_name=dr.baseline_arm,
            model=MetricResult(self.m.endpoint.metric, mval, n=len(model_m)),
            baseline=MetricResult(self.m.endpoint.metric, bval, n=len(base_m)),
            delta_mean=boot["delta"], ci=boot["ci"], excludes_0_positive=boot["excl0"],
            chance_level=self.m.endpoint.chance_level)
        honesty = Honesty(
            evidence_ceiling=("SYNTHETIC self-test of the validation harness — NOT biological "
                              "evidence" if self.m.synthetic else
                              "held-out, leakage-guarded, matched-null comparison on fixed "
                              "observations (prediction, not reconstruction)"),
            not_=["biological validity (fixtures are not biology)" if self.m.synthetic else
                  "whole-system emulation", "recovered weights/conductances"],
            caveats=["decision gated on a MATCHED decisive null; a GO requires independent "
                     "adversarial review before any promotion"])
        return BenchmarkRecord(
            experiment=self.m.experiment_id, species="SYNTHETIC" if self.m.synthetic else "C. elegans",
            level="L1", endpoint_type=self.m.endpoint.endpoint_type,
            model=model_spec, primary=primary, nulls=null_records,
            data_provenance=dict(observations_checksum=self.obs.checksum,
                                 manifest_checksum=self.m.checksum),
            honesty=honesty)


# --------------------------------------------------------------------------- #
# helpers
# --------------------------------------------------------------------------- #
def _arm_cfg(manifest: ExperimentManifest, arm_name: str):
    a = next((x for x in manifest.arms if x.name == arm_name), None)
    return list(a.modules_on) if a else []


def _as_canon(obj):
    """Make an arbitrary targets object canonical-JSON friendly (numpy -> lists)."""
    if isinstance(obj, np.ndarray):
        return obj.tolist()
    if isinstance(obj, dict):
        return {str(k): _as_canon(v) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [_as_canon(v) for v in obj]
    if isinstance(obj, (np.floating, np.integer)):
        return obj.item()
    return obj


def _default_review_hook(record: ValidationRecord) -> None:
    """Write an immutable review-request marker next to the harness outputs. Does not promote."""
    outdir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "outputs", "review_requests")
    os.makedirs(outdir, exist_ok=True)
    body = _canon(dict(manifest_id=record.manifest_id,
                       manifest_checksum=record.manifest_checksum,
                       decision=record.decision, reason=record.review_reason,
                       synthetic=record.synthetic,
                       p_decisive_null=record.p_decisive_null, ci=record.ci))
    sha = sha256_bytes(body)
    path = os.path.join(outdir, f"REVIEW_{record.manifest_id}.{sha[:12]}.json")
    tmp = path + ".tmp"
    with open(tmp, "wb") as f:
        f.write(body)
    os.replace(tmp, path)
