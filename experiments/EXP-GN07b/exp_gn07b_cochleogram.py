"""EXP-GN07b — Richer ACOUSTIC stimulus model for Narratives temporal prediction (PRD v1.7 §2).

EXP-GN07 found the single broadband envelope predicts held-out narrative BOLD at only ~10%
of the noise ceiling -> stimulus-limited. Before any recurrence claim, we must establish a
stronger stimulus-driven signal with CONTROLLED baselines (project lead, Priority 2). Here
we add a tonotopic **cochleogram** (multi-band spectral envelope) — richer than broadband
loudness, needs NO transcript — and compare, on held-out run-2 (fit run-1):

  M0-mean           -> floor
  ENVELOPE (GN07)   -> broadband loudness ⊛ HRF
  COCHLEOGRAM       -> F log-spaced frequency-band envelopes ⊛ HRF

Honest note on lexical/semantic features (the likely real driver of narrative BOLD): the
word-level forced alignments (Gentle align.json) are NOT in the public OpenNeuro/GitHub
release of Narratives — they live on the authors' internal cluster. So lexical/semantic
modeling is DATA-BLOCKED here and is not fabricated; this experiment reports how far a
purely acoustic model gets.

Run: .venv/bin/python experiments/EXP-GN07b/exp_gn07b_cochleogram.py [sub-001]
"""
from __future__ import annotations

import importlib.util
import os
import sys
import wave

import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, ROOT)
from projectv.generative.hemodynamics import canonical_hrf  # noqa: E402

_spec = importlib.util.spec_from_file_location(
    "gn07", os.path.join(ROOT, "experiments", "EXP-GN07", "exp_gn07_temporal_validation.py"))
gn07 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(gn07)

NARR = os.path.join(ROOT, "data", "raw", "narratives")
CACHE = os.path.join(ROOT, "data", "cache")
TR = 1.5
N_TR = 300
N_BANDS = 12


def cochleogram_per_tr(n_bands=N_BANDS):
    """Per-TR energy in F log-spaced frequency bands (speech range) -> (N_TR, F)."""
    import audioop
    p = os.path.join(NARR, "stimuli", "pieman_audio.wav")
    w = wave.open(p, "rb")
    fr, sw, nch = w.getframerate(), w.getsampwidth(), w.getnchannels()
    per_tr = int(fr * TR)
    edges = np.logspace(np.log10(100), np.log10(8000), n_bands + 1)
    coch = np.zeros((N_TR, n_bands))
    for t in range(N_TR):
        raw = w.readframes(per_tr)
        if not raw:
            break
        if nch == 2:
            raw = audioop.tomono(raw, sw, 0.5, 0.5)
        x = np.frombuffer(raw, dtype=np.int16).astype(np.float64)
        if len(x) < 16:
            continue
        X = np.abs(np.fft.rfft(x * np.hanning(len(x))))
        freqs = np.fft.rfftfreq(len(x), 1.0 / fr)
        for b in range(n_bands):
            m = (freqs >= edges[b]) & (freqs < edges[b + 1])
            coch[t, b] = np.sqrt((X[m] ** 2).mean()) if m.any() else 0.0
    w.close()
    coch = np.log1p(coch)                                   # loudness compression
    return coch


def main():
    subject = sys.argv[1] if len(sys.argv) > 1 else "sub-001"
    os.makedirs(CACHE, exist_ok=True)
    cc = os.path.join(CACHE, "pieman_cochleogram.npy")
    coch = np.load(cc) if os.path.exists(cc) else cochleogram_per_tr()
    if not os.path.exists(cc):
        np.save(cc, coch)
    env = np.load(os.path.join(CACHE, "pieman_env.npy")) if os.path.exists(
        os.path.join(CACHE, "pieman_env.npy")) else gn07.envelope_per_tr()

    z1, z2, rel, resp, T = gn07.prep_subject(subject)
    rv = np.where(resp)[0]
    Y1, Y2 = z1[rv].T, z2[rv].T
    ceil = rel[rv]
    valid = ceil > gn07.REL_THRESH
    hrf = canonical_hrf(tr=TR, duration=24.0)

    def zc(x):
        return (x - x.mean(0)) / (x.std(0) + 1e-9)

    def hrf_design(feat):                                  # feat: (T,) or (T,F)
        feat = np.atleast_2d(feat.T).T if feat.ndim == 1 else feat
        cols = []
        for j in range(feat.shape[1]):
            fh = np.convolve(feat[:, j], hrf, mode="full")[:T]
            cols.append(zc(fh))
        return np.concatenate([np.stack(cols, 1), np.ones((T, 1))], 1)

    def ridge(X, Y, lam):
        return np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ Y)

    def evalfeat(feat, lam):
        X = hrf_design(feat[:T])
        W = ridge(X, Y1, lam)
        pred = X @ W
        return gn07._vcorr(pred, Y2)[valid].mean()

    print(f"EXP-GN07b — {subject}: {T} TRs, {valid.sum()} responsive voxels, "
          f"ceiling {ceil[valid].mean():.3f}\n")
    r_env = evalfeat(env, 5.0)
    r_coch = evalfeat(coch, 20.0)
    ceilm = ceil[valid].mean()
    print(f"  M0-mean            r = 0.000")
    print(f"  ENVELOPE (GN07)    r = {r_env:.3f}  ({r_env/ceilm*100:.0f}% of ceiling)")
    print(f"  COCHLEOGRAM ({N_BANDS}b) r = {r_coch:.3f}  ({r_coch/ceilm*100:.0f}% of ceiling)")
    gain = r_coch - r_env
    print(f"\n[result] multi-band cochleogram vs broadband envelope: {gain:+.3f} "
          f"({'richer acoustic features help' if gain > 0.01 else 'no acoustic gain'})")
    if r_coch < 0.4 * ceilm:
        print("  Even the richer acoustic model stays well below ceiling -> the reliable "
              "narrative signal is substantially NON-acoustic (lexical/semantic), which is "
              "data-blocked here (no public word alignments). Acoustic features alone cannot "
              "close the gap; the recurrence question remains stimulus-limited until "
              "linguistic features are available.")
    print("  NOTE: heldout_prediction of BOLD, not reconstructed cognition (§16).")
    print("status=completed")


if __name__ == "__main__":
    main()
