"""OBRI Reconstruction Challenge (OBRI-RC) — benchmark v0.1 (PRD v1.8).

A versioned, open benchmark that measures how much of a neural GENERATING SYSTEM can be
reconstructed from realistic measurements, scored on three independent levels (E1 output,
E2 functional, E3 mechanistic) — never collapsed into one deceptive number. Local evaluator
only in v0.1 (no hosted leaderboard); see docs/OBRI_RC_SPEC.md.

Participants implement obri_rc.interface.Reconstructor and are evaluated by obri_rc.runner.
Reference generators currently reuse projectv.generative (to be vendored for public release).
"""

VERSION = {
    "benchmark": "OBRI-RC-v0.1",
    "evaluator": "eval-0.1.0",
    "scoring": "score-0.1.0",
}
