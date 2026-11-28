"""OBRI Fleet WP-F — search BENCHMARK + scientific gates (GATES WP-G).

Validates the WP-E adaptive-search engine on biology-SHAPED KNOWN-ANSWER synthetics BEFORE any
real-data or GPU search. Nothing here runs biology; the forward model is a synthetic generator with
a planted ground truth, so recovery is checkable. Every result is SYNTHETIC-ONLY.

  synthetic       : planted "nervous-system" generator + forward sim + train/val/test splits.
  metrics         : parameter-recovery error, mechanism-selection accuracy, evals-to-target.
  baselines       : random / conventional (scipy) / grid / reduced-mechanism-ablation.
  identifiability : F2 — posterior widths, non-identifiability verdict, discriminating perturbations.
  leakage         : F4 — split discipline + held-out-independence guard.
  verdict         : F5 — the claim-ladder labels (optimization != ... != reconstruction).
  run_benchmark   : F1+F2+F4 driver, prints the report + the GO/NO-GO-to-scale verdict.
  test_benchmark  : the gate assertions (CPU, torch-free; pytest-collectible).

Honesty (binding): synthetic recovery / synthetic identifiability is NOT biological recovery,
identifiability, or reconstruction. WP-F passing authorizes building WP-G's machinery, NOT any
biological claim.
"""
__all__ = ["synthetic", "metrics", "baselines", "identifiability", "leakage", "verdict"]
__version__ = "0.1.0"
