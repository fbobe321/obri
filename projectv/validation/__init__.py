"""Validation utilities for reconstructed biological neurons (PRD v1.4).

`functional` scores FUNCTIONAL behaviour of a reconstructed neuron against
biological recordings and estimates a biological repeatability ceiling from
repeated recordings — so held-out prediction error can be interpreted relative
to the cell's own trial-to-trial variability (PRD v1.4 §4.4), not in a vacuum.
"""

from projectv.validation import functional  # noqa: F401
