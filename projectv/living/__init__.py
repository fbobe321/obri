"""Track D — living neural observation & functional reconstruction.

Tooling to acquire real recordings of living neural activity (DANDI, NSD,
OpenNeuro, Allen Brain Observatory), align them with known stimuli, and build
predictive models tested against held-out biological measurements.

Honesty rule (PRD V1.1 §7): successful reconstruction of a measurement (e.g. an
fMRI beta or a voltage trace) is improved signal estimation / functional
prediction — NOT recovery of underlying neurons, chemical state, or memories.
Scorecard metrics here use validated_against=biological_recording.
"""

from projectv.living import dandi, nwb_loader

__all__ = ["dandi", "nwb_loader"]
