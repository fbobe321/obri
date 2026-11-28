"""EXP-WORM / WP-F — IMMUTABLE experiment manifest for mechanism validation.

A manifest fully specifies ONE mechanism-validation experiment BEFORE it runs, so the
design cannot be edited to fit the result:

    experiment  =  model arms (modules on/off)
                 +  fixed observations (checksummed)
                 +  train / held-out split (disjoint, enforced)
                 +  matched nulls (>=1 matched control REQUIRED)
                 +  endpoint (metric + direction)
                 +  decision rule (pre-committed GO/NO-GO; decisive null must be MATCHED)
                 +  compute / complexity budget
                 +  review policy (consequential positive -> independent review)

Immutability + integrity reuse the frozen-experiment conventions directly: canonical JSON
and sha256 come from `fleet/fleetq.py` (the receptor-sign queue's content-addressing), so a
sealed manifest is content-addressed exactly like an accepted fit. Mutating a sealed manifest
raises; tampering is caught by `verify()` (recomputed checksum != stored checksum).

Design intent (PRD §13 + §17): the manifest makes three failure modes HARD TO COMMIT BY
CONSTRUCTION — (a) train/held bleed (split disjointness enforced at build), (b) model-selection
bias (held scored exactly-once downstream; the manifest fixes the single endpoint up front),
(c) matched-control absence (sealing is REFUSED unless the decisive null is a matched control).
Nothing here is biological evidence; a manifest is a contract, labelled synthetic where it is.
"""
from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional, Tuple

import _bootstrap  # noqa: F401  (puts gpu/fleet on sys.path)
from fleetq import sha256_bytes, _canon  # REUSE: do not reinvent checksums/canonical JSON

SCHEMA_ID = "obri.exp-worm.validation-manifest/1"

# A null is "matched" only if it preserves the nuisance structure it is meant to control for
# (marginal sign rate, per-presyn flip count, degree stratum, ...). A "plain" global shuffle is
# NOT a matched control and may not be the decisive null. This set mirrors the frozen
# receptor-sign experiment's attribution-null taxonomy (measured_constraint.py).
MATCHED_NULL_KINDS = frozenset({"flip_matched", "degree_matched", "stratum_matched",
                                "distance_matched", "custom_matched"})
UNMATCHED_NULL_KINDS = frozenset({"plain", "global_shuffle"})


class ManifestError(ValueError):
    """Raised when a manifest is internally inconsistent (would permit leakage / bias / a
    missing matched control). The point is to fail at design time, not at review time."""


class SealedError(RuntimeError):
    """Raised on any attempt to mutate a sealed (frozen) manifest."""


# --------------------------------------------------------------------------- #
# Manifest components (plain, dependency-light; tuples so a sealed manifest is hashable)
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ModelArm:
    """One comparison arm = a module-on/off configuration (WP-B ModuleConfig control surface).

    `modules_on` / `modules_off` are the explicit enable/disable sets. `free_param_names` is
    the arm's fitted degrees of freedom (recorded for model-COMPLEXITY accounting; two arms
    that differ only in a mechanism MUST declare equal free-param counts or the comparison is
    confounded by capacity)."""
    name: str
    role: str                       # "baseline" | "model" | "null-template"
    modules_on: Tuple[str, ...] = ()
    modules_off: Tuple[str, ...] = ()
    free_param_names: Tuple[str, ...] = ()
    provenance: str = ""            # [MEASURED]/[INFERRED]/[PREDICTED]/[SYNTHETIC] trail

    @property
    def n_free_params(self) -> int:
        return len(self.free_param_names)


@dataclass(frozen=True)
class NullSpec:
    """A matched-control (null) family. `matched` is derived from `kind` and cannot be spoofed:
    declaring a 'plain' null as matched=True is refused at seal time."""
    name: str
    kind: str                       # one of MATCHED_NULL_KINDS | UNMATCHED_NULL_KINDS
    k: int                          # number of null draws (power of the rank-based p)
    description: str = ""

    @property
    def matched(self) -> bool:
        return self.kind in MATCHED_NULL_KINDS


@dataclass(frozen=True)
class Endpoint:
    """The single pre-committed scoring endpoint. `scored_on` MUST be 'held' — a manifest
    whose endpoint is scored on train is refused (that is model selection, not validation)."""
    metric: str                     # "negative_subset_AP" | "amp_spearman" | ...
    endpoint_type: str              # "participation_classification" | "amplitude_correlation" | ...
    direction: str = "greater"      # "greater" => model is expected to EXCEED baseline
    scored_on: str = "held"
    chance_level: Optional[float] = None


@dataclass(frozen=True)
class DecisionRule:
    """Pre-committed GO rule. The decisive null MUST be a matched control."""
    model_arm: str
    baseline_arm: str
    decisive_null: str              # name of a NullSpec that MUST be matched
    alpha: float = 0.05
    require_ci_excludes_0: bool = True
    note: str = ("A GO is a consequential positive -> routes to INDEPENDENT ADVERSARIAL "
                 "REVIEW; the harness does NOT self-promote. A NULL is a valid outcome.")


@dataclass(frozen=True)
class ComputeBudget:
    """Declared compute/complexity envelope (recorded; the ledger checks arms stay within it)."""
    fit_method: str = "none"        # "rank-based (CPU)" | "ABC-SMC (GPU)" | ...
    max_free_params_per_arm: int = 0
    device: str = "cpu"
    notes: str = ""


# --------------------------------------------------------------------------- #
# The sealed, content-addressed manifest
# --------------------------------------------------------------------------- #
@dataclass(frozen=True)
class ExperimentManifest:
    """IMMUTABLE once built. Construct via `ExperimentManifest.build(...)`, which validates
    every invariant and refuses to seal an unsound design. The `checksum` is the sha256 of the
    canonical content (fleetq convention); `verify()` re-derives it to catch tampering."""
    experiment_id: str
    protocol_version: str
    synthetic: bool                 # True => this manifest is a self-test / fixture, NOT biology
    arms: Tuple[ModelArm, ...]
    observations_name: str          # logical name of the fixed observation set
    observations_checksum: str      # sha256 of the sealed FixedObservations
    train_ids: Tuple[str, ...]
    held_ids: Tuple[str, ...]
    nulls: Tuple[NullSpec, ...]
    endpoint: Endpoint
    decision_rule: DecisionRule
    compute_budget: ComputeBudget
    frozen_input_checksums: Tuple[Tuple[str, str], ...] = ()   # (logical_name, sha256) pairs
    review_required_on: str = "consequential_positive"
    schema: str = SCHEMA_ID
    checksum: str = ""              # filled by build(); excluded from the hashed payload

    # ---- construction / validation ----
    @staticmethod
    def build(**kw) -> "ExperimentManifest":
        # normalise list -> tuple so the frozen dataclass is hashable + canonical
        for key in ("arms", "train_ids", "held_ids", "nulls", "frozen_input_checksums"):
            if key in kw and kw[key] is not None:
                kw[key] = tuple(kw[key])
        kw.setdefault("frozen_input_checksums", ())
        kw["frozen_input_checksums"] = tuple(tuple(p) for p in kw["frozen_input_checksums"])
        kw["checksum"] = ""
        m = ExperimentManifest(**kw)
        m._validate()
        # content-address it (checksum excluded from its own payload)
        chk = sha256_bytes(m._payload_bytes())
        object.__setattr__(m, "checksum", chk)
        return m

    def _validate(self) -> None:
        if not self.arms:
            raise ManifestError("at least one model arm required")
        names = [a.name for a in self.arms]
        if len(names) != len(set(names)):
            raise ManifestError("duplicate arm names")
        # (a) LEAKAGE: train / held MUST be disjoint and both non-empty.
        tr, he = set(self.train_ids), set(self.held_ids)
        if not tr or not he:
            raise ManifestError("train_ids and held_ids must both be non-empty")
        overlap = tr & he
        if overlap:
            raise ManifestError(f"train/held LEAKAGE: overlapping ids {sorted(overlap)[:8]}")
        # (b) MODEL SELECTION: endpoint must be scored on held, not train.
        if self.endpoint.scored_on != "held":
            raise ManifestError(
                f"endpoint.scored_on={self.endpoint.scored_on!r}; must be 'held' "
                "(scoring the decision endpoint on train is model selection, not validation)")
        # (c) MATCHED CONTROL: >=1 matched null, and the decisive null must be matched + present.
        null_by_name = {n.name: n for n in self.nulls}
        if len(null_by_name) != len(self.nulls):
            raise ManifestError("duplicate null names")
        if not any(n.matched for n in self.nulls):
            raise ManifestError("no MATCHED null declared; a matched control is mandatory "
                                f"(matched kinds: {sorted(MATCHED_NULL_KINDS)})")
        dr = self.decision_rule
        if dr.decisive_null not in null_by_name:
            raise ManifestError(f"decisive_null {dr.decisive_null!r} is not a declared null")
        if not null_by_name[dr.decisive_null].matched:
            raise ManifestError(
                f"decisive_null {dr.decisive_null!r} has kind "
                f"{null_by_name[dr.decisive_null].kind!r} which is NOT a matched control; "
                "a GO cannot hinge on an unmatched (e.g. 'plain') shuffle")
        if dr.model_arm not in names or dr.baseline_arm not in names:
            raise ManifestError("decision_rule model/baseline arm not among declared arms")
        if dr.model_arm == dr.baseline_arm:
            raise ManifestError("decision_rule model and baseline arms are identical")
        # (d) CAPACITY confound: the compared arms must not differ in fitted DOF.
        a_model = next(a for a in self.arms if a.name == dr.model_arm)
        a_base = next(a for a in self.arms if a.name == dr.baseline_arm)
        if a_model.n_free_params != a_base.n_free_params:
            raise ManifestError(
                f"capacity confound: model arm has {a_model.n_free_params} free params, "
                f"baseline {a_base.n_free_params}; a mechanism comparison must hold DOF equal")
        cap = self.compute_budget.max_free_params_per_arm
        if cap and any(a.n_free_params > cap for a in self.arms):
            raise ManifestError("an arm exceeds compute_budget.max_free_params_per_arm")

    # ---- content addressing ----
    def _payload(self) -> dict:
        d = asdict(self)
        d.pop("checksum", None)     # the checksum is OVER the rest, so exclude itself
        return d

    def _payload_bytes(self) -> bytes:
        return _canon(self._payload())

    def verify(self) -> bool:
        """Recompute the checksum from current content; False if the manifest was tampered
        with (e.g. a nested field forced via object.__setattr__). `frozen=True` already blocks
        ordinary attribute writes (raises dataclasses.FrozenInstanceError); this catches the
        determined bypass."""
        return sha256_bytes(self._payload_bytes()) == self.checksum

    def to_dict(self) -> dict:
        d = asdict(self)
        d["_matched_nulls"] = [n.name for n in self.nulls if n.matched]
        return d
