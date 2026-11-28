"""Functional-behaviour validation battery for reconstructed neurons (EXP-NF01).

Given a biological cell's held-out sweeps and a model's predicted spikes for the
*same* injected current, this module scores FUNCTIONAL behaviour — not only
waveform error:

  * does the neuron fire when the biological neuron fires? (fire/no-fire)
  * does firing increase with stimulus strength? (f-I monotonicity)
  * does it adapt within a sweep? (spike-frequency adaptation)
  * how do spike count / timing / first-spike latency compare?

and — crucially — it estimates a **biological repeatability ceiling** from
repeated recordings of the SAME stimulus. A deterministic model cannot beat the
cell's own trial-to-trial reproducibility, so held-out error must be read
against that ceiling (PRD v1.4 §4.4): a model whose error ≈ the biological
ceiling is as good as the data allows; one far above it is genuinely wrong.

Nothing here fits parameters — it only scores predictions. Biological values are
MEASUREMENTS; model values are predictions under the tested conditions. Matching
them is electrical/functional predictive fidelity, NOT cellular equivalence.
"""

from __future__ import annotations

import numpy as np

from projectv.cellular.traces import gamma_coincidence


# -- per-sweep spike descriptors -------------------------------------------
def first_spike_latency_s(spike_times_s, onset_s: float = 0.0):
    """Time from stimulus onset to the first spike at/after onset, or None."""
    st = np.sort(np.asarray(spike_times_s, dtype=float))
    after = st[st >= onset_s]
    return float(after[0] - onset_s) if len(after) else None


def isi_adaptation_index(spike_times_s):
    """(ISI_last - ISI_first)/(ISI_last + ISI_first); >0 = adapting (slowing).

    Needs >=3 spikes (>=2 ISIs). Complements reconstruction.adaptation_index
    (mean successive change); this end-to-end form is robust to a single
    irregular ISI and matches how adaptation is usually reported.
    """
    st = np.sort(np.asarray(spike_times_s, dtype=float))
    if len(st) < 3:
        return None
    isi = np.diff(st)
    a, b = float(isi[0]), float(isi[-1])
    denom = a + b
    return float((b - a) / denom) if denom > 0 else None


# -- functional battery -----------------------------------------------------
def firing_decision(bio_fires, model_fires) -> dict:
    """Fire/no-fire agreement over a set of sweeps (PRD §4.3 'whether it fires')."""
    bio = np.asarray(bio_fires, dtype=bool)
    mod = np.asarray(model_fires, dtype=bool)
    n = int(len(bio))
    tp = int(np.sum(bio & mod)); tn = int(np.sum(~bio & ~mod))
    fp = int(np.sum(~bio & mod)); fn = int(np.sum(bio & ~mod))
    return {"n": n, "accuracy": (tp + tn) / n if n else float("nan"),
            "tp": tp, "tn": tn, "fp": fp, "fn": fn}


def fi_monotonicity(amps_pA, rates_hz) -> dict | None:
    """Does firing rate rise with stimulus amplitude? (Spearman + monotone frac)."""
    a = np.asarray(amps_pA, dtype=float)
    r = np.asarray(rates_hz, dtype=float)
    if len(a) < 3:
        return None

    # Spearman rank correlation (order-invariant), no scipy dependency
    def _rank(x):
        tmp = np.argsort(x, kind="mergesort")
        ranks = np.empty(len(x), dtype=float)
        ranks[tmp] = np.arange(len(x), dtype=float)
        return ranks
    ra, rr = _rank(a), _rank(r)
    rho = float("nan") if np.std(ra) == 0 or np.std(rr) == 0 \
        else float(np.corrcoef(ra, rr)[0, 1])
    # fraction of non-decreasing steps once sorted by amplitude
    r_by_amp = r[np.argsort(a)]
    diffs = np.diff(r_by_amp)
    return {"spearman": rho,
            "frac_nondecreasing": float(np.mean(diffs >= -1e-9)) if len(diffs) else float("nan"),
            "n": int(len(a))}


# -- biological repeatability ceiling (PRD §4.4) ---------------------------
def repeatability_ceiling(repeat_spike_idx, rate_hz: float,
                          window_ms: float = 4.0, onset_s: float = 0.0) -> dict | None:
    """Estimate how reproducible the BIOLOGICAL cell is across repeated sweeps.

    `repeat_spike_idx`: list of spike-index arrays, one per repeated recording of
    the SAME stimulus. Returns the mean pairwise spike-coincidence Γ (the ceiling
    a deterministic model could reach), spike-count coefficient of variation, and
    first-spike-latency jitter (ms). None if fewer than 2 repeats.
    """
    idxs = [np.asarray(x, dtype=float) for x in repeat_spike_idx]
    if len(idxs) < 2:
        return None
    gammas = []
    for i in range(len(idxs)):
        for j in range(i + 1, len(idxs)):
            g = gamma_coincidence(idxs[i], idxs[j], rate_hz, window_ms=window_ms)
            if g == g:  # not nan
                gammas.append(g)
    counts = np.array([len(x) for x in idxs], dtype=float)
    lat = []
    for x in idxs:
        fsl = first_spike_latency_s(x / rate_hz, onset_s=onset_s)
        if fsl is not None:
            lat.append(fsl)
    return {
        "n_repeats": len(idxs),
        "mean_pairwise_gamma": float(np.mean(gammas)) if gammas else float("nan"),
        "count_mean": float(np.mean(counts)),
        "count_cv": float(np.std(counts) / np.mean(counts)) if np.mean(counts) > 0 else float("nan"),
        "first_spike_latency_jitter_ms": float(np.std(lat) * 1e3) if len(lat) >= 2 else float("nan"),
    }


# -- simple baselines (PRD §4.3 'include simple baselines') -----------------
def baseline_no_spike(amps_pA):
    """Predict zero spikes for every sweep (null functional baseline)."""
    return [0 for _ in amps_pA]


def baseline_nearest_amp(train_amps_pA, train_counts, test_amps_pA):
    """Predict each test sweep's count from the nearest training amplitude.

    A memorization baseline: no dynamics, just 'the cell fired N spikes at the
    closest current I saw in training'. A mechanistic model must beat this to
    claim it captured input-dependent behaviour rather than a lookup table.
    """
    ta = np.asarray(train_amps_pA, dtype=float)
    tc = np.asarray(train_counts, dtype=float)
    out = []
    for a in test_amps_pA:
        out.append(float(tc[int(np.argmin(np.abs(ta - a)))]))
    return out
