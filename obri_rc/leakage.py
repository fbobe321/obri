"""OBRI-RC leakage detection (PRD v1.8 §7.3, §12 AC-09).

The canonical failure (TC03): reconstruction initialized from / informed by the hidden
truth. These checks verify a task's PUBLIC data does not expose hidden parameter VALUES.
"""
from __future__ import annotations

import numpy as np


def _blobs(d):
    out = []
    for v in d.values():
        if isinstance(v, np.ndarray):
            out.append(v)
        elif isinstance(v, dict):
            out.extend(_blobs(v))
    return out


def check_no_param_leakage(task) -> tuple[bool, str]:
    """Return (ok, reason). Fails if any hidden parameter array/scalar appears in the public
    training data or metadata. `task` must keep hidden truth on a private `_truth` attribute."""
    obs, meta = task.public_training_data()
    truth = getattr(task, "_truth", None)
    if truth is None:
        return True, "no private _truth to compare (task exposes no mechanisms)"
    hidden = {}
    for name in ("W", "W0", "gain", "g_SK", "tau_Ca", "eta", "tau_forget"):
        if hasattr(truth, name):
            hidden[name] = np.asarray(getattr(truth, name), float)
    public = _blobs(obs) + _blobs(meta)
    for name, val in hidden.items():
        for blob in public:
            if blob.shape == val.shape and np.allclose(blob, val, atol=1e-8):
                return False, f"hidden parameter '{name}' appears verbatim in public data"
    # scalars embedded directly in metadata values
    flat_meta = [v for v in meta.values() if isinstance(v, (int, float))]
    for name, val in hidden.items():
        if val.size == 1 and float(val) in flat_meta:
            return False, f"hidden scalar '{name}'={float(val)} exposed in metadata"
    return True, "no hidden parameters found in public data"
