"""Light spike-train data augmentation for SHD — TRAIN minibatches ONLY.

Per Cramer et al. 2020 (The Heidelberg Spiking Data Sets, IEEE TNNLS), the single
largest lever on recurrent-SNN SHD *test* accuracy is cheap input augmentation
(their recurrent net goes ~71% -> ~83% with augmentation). The SHD test set is a
held-out set of *different speakers*, so the train->test gap is a generalization
gap; a training-time regularizer that perturbs the input in label-preserving ways
is the standard fix.

This module provides ONE clearly-named function, `augment_batch`, plus a small
config. It is a STRICT no-op when disabled (returns the *same* tensor object), and
it is NEVER applied to the validation or test path (the evaluate() code path takes
no augmentation argument). It operates on an already-binned float batch (B, T, C),
so it works for both binary and count binning.

Three cheap, vectorized perturbations (each individually switchable):
  (a) temporal jitter  — shift each sample along the time axis by a small random
      integer number of bins in [-jitter_bins, +jitter_bins], zero-filled (no wrap).
  (b) channel dropout  — independently drop (zero) each input channel per sample
      with probability `channel_drop_prob` (silences random cochlear channels).
  (c) additive noise   — insert random "noise spikes" with probability `noise_prob`
      per (sample, time, channel); clamped to 1 under binary binning.

Engineering-utility regularizer only. No biological-fidelity claim.
"""
from dataclasses import dataclass

import torch


@dataclass
class AugmentConfig:
    """Augmentation knobs. `enabled=False` OR all-zero magnitudes => strict no-op."""
    enabled: bool = False
    jitter_bins: int = 0          # +/- time-bin shift (temporal jitter)
    channel_drop_prob: float = 0.0  # per-sample per-channel drop probability
    noise_prob: float = 0.0       # per-(sample,time,channel) additive-spike probability
    binarize: bool = True         # clamp additive noise to 1 under binary binning

    def is_noop(self):
        return (not self.enabled) or (
            self.jitter_bins <= 0
            and self.channel_drop_prob <= 0.0
            and self.noise_prob <= 0.0
        )

    def to_dict(self):
        return {
            "enabled": bool(self.enabled),
            "jitter_bins": int(self.jitter_bins),
            "channel_drop_prob": float(self.channel_drop_prob),
            "noise_prob": float(self.noise_prob),
            "binarize": bool(self.binarize),
        }


def _time_jitter(x, jitter_bins, g):
    """Shift each sample along time (dim=1) by a random int in [-j, +j], zero-filled."""
    B, T, _ = x.shape
    shifts = torch.randint(-jitter_bins, jitter_bins + 1, (B,), generator=g)
    if int((shifts != 0).sum()) == 0:
        return x
    out = torch.zeros_like(x)
    for s_val in torch.unique(shifts):
        s = int(s_val)
        mask = shifts == s_val
        sub = x[mask]
        if s == 0:
            out[mask] = sub
        elif s > 0:                       # shift later in time (pad front with zeros)
            shifted = torch.zeros_like(sub)
            shifted[:, s:] = sub[:, : T - s]
            out[mask] = shifted
        else:                             # s < 0: shift earlier (pad tail with zeros)
            shifted = torch.zeros_like(sub)
            shifted[:, :s] = sub[:, -s:]
            out[mask] = shifted
    return out


def augment_batch(x, cfg, g):
    """Augment a TRAIN minibatch `x` (B, T, C) float tensor. STRICT no-op when disabled.

    `g` is a torch.Generator for determinism. Returns the SAME object unchanged when
    `cfg` is None or a no-op, so callers can rely on identity for the disabled path.
    NEVER call this on validation/test data.
    """
    if cfg is None or cfg.is_noop():
        return x
    out = x
    if cfg.jitter_bins and cfg.jitter_bins > 0:
        out = _time_jitter(out, int(cfg.jitter_bins), g)
    if cfg.channel_drop_prob and cfg.channel_drop_prob > 0.0:
        B, _, C = out.shape
        keep = (torch.rand(B, 1, C, generator=g) >= cfg.channel_drop_prob).to(out.dtype)
        out = out * keep                   # broadcast over time
    if cfg.noise_prob and cfg.noise_prob > 0.0:
        noise = (torch.rand(out.shape, generator=g) < cfg.noise_prob).to(out.dtype)
        out = out + noise
        if cfg.binarize:
            out = out.clamp_(max=1.0)
    return out
