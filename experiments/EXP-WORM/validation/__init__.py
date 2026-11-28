"""OBRI EXP-WORM / WP-F — Scientific Validation Infrastructure.

A thin, reusable, leakage-safe harness for testing individual biological mechanisms, built by
REUSING the existing OBRI pieces (WP-B modular config, WP-C comparison schema, the frozen
receptor-sign experiment's leakage/null/checksum conventions). See VALIDATION_HARNESS.md.

Synthetic fixtures are NOT biological evidence; every self-test run is flagged synthetic=True.
"""
from manifest import (ComputeBudget, DecisionRule, Endpoint, ExperimentManifest, ManifestError,
                      ModelArm, NullSpec, SealedError)
from harness import (ArmPlan, ExactlyOnceError, FixedObservations, HeldScorer, IntegrityError,
                     LeakageError, NullPlan, TrainView, ValidationHarness, paired_bootstrap_ci,
                     paired_delta)
from schema import ComputeComplexity, ValidationRecord

__all__ = [
    "ExperimentManifest", "ModelArm", "NullSpec", "Endpoint", "DecisionRule", "ComputeBudget",
    "ManifestError", "SealedError", "FixedObservations", "TrainView", "ValidationHarness",
    "ArmPlan", "NullPlan", "HeldScorer", "LeakageError", "ExactlyOnceError", "IntegrityError",
    "paired_delta", "paired_bootstrap_ci", "ValidationRecord", "ComputeComplexity",
]
