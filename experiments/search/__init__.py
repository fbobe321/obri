"""OBRI Fleet WP-E — Adaptive biological-mechanism search ENGINE.

This package implements the staged adaptive optimization framework that WP-F (benchmark)
and WP-G (distributed campaign) consume. It CONSUMES the WP-D candidate-space contract
(`experiments/search/search_space.json`) and reduces every candidate to the modular layer's
`ModuleConfig` (bit-identical baseline preserved).

Honesty (baked into the API, per the Fleet PRD + WP-D):
  * optimization success  != predictive gain
  * synthetic recovery    != biological reconstruction / identifiability
  * simulated interaction synergy != biological necessity (label: COMPUTATIONAL)
This engine is NOT validated on biology. WP-F benchmarks the method on known-answer
synthetics BEFORE any real/GPU search; WP-G is gated on WP-F passing. No biological search
is run here, and no GPU is used — the toy objective in the tests is a synthetic function.

Modules
-------
space        : parse/validate search_space.json (searchable_now flags, L1/L2/L3 staging).
candidates   : space-filling (LHS) + alt-hypothesis seeds + ORKB-grounded priors.
bayes_opt    : TPE surrogate (mixed discrete/continuous + conditional) + EI acquisition.
halving      : successive-halving fidelity ladder + rank-correlation validity hook.
refine       : hierarchical L1->L2->L3 refinement with the L3 gate (never bypassed).
interactions : factorial / sensitivity search for the ranked mechanism interactions.
lineage      : content-hash ids, parent lineage, seeds, ModuleConfig reduction (serializable).
"""

__all__ = [
    "space",
    "candidates",
    "bayes_opt",
    "halving",
    "refine",
    "interactions",
    "lineage",
]

__version__ = "0.1.0"  # engine built; NOT yet validated on biology (WP-F pending)
