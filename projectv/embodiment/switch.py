"""Minimal neuron-controlled switch — a single reconstructed neuron drives an
observable binary output device (EXP-NF02).

The switch is an ENGINEERED readout of the neuron's electrical activity, not a
claim that switching is the neuron's biological function (PRD v1.4 §5.2). Its
only purpose is to make the reconstructed neuron's behaviour observable and to
compare it, under the *same* injected current, against the biological recording
(the comparison mode below). The neuron model is whatever EXP-NF01 reconstructed
— this module is model-agnostic: it takes a ``sim(i_pA, dt_s) -> (V, spike_idx)``
callable (e.g. a closure over ``traces.simulate_adex_trace`` with fitted params).

Three readout modes make the three PRD behaviours visible:
  * weak stimulation  -> no spike   -> switch stays OFF
  * strong stimulation -> action potential -> switch turns ON
  * repeated stimulation -> adaptation -> fewer ON events over time
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class SwitchTrace:
    t_s: np.ndarray
    v_mV: np.ndarray
    spike_idx: np.ndarray
    switch_on: np.ndarray        # bool per sample
    mode: str
    n_spikes: int
    on_fraction: float           # fraction of samples the switch is ON


class NeuronSwitch:
    """Turn a neuron's spikes into a binary output device.

    mode:
      * "momentary" — ON for ``pulse_ms`` after each spike (visibly tracks every
        action potential; adaptation shows as fewer pulses).
      * "latch"     — turns ON at the first spike and stays ON (a detector).
      * "threshold" — ON while the membrane is above ``v_on_mV`` (sub-AP
        depolarisation visible even when it does not reach firing threshold).
    """

    def __init__(self, sim, mode: str = "momentary", pulse_ms: float = 5.0,
                 v_on_mV: float = -40.0):
        if mode not in ("momentary", "latch", "threshold"):
            raise ValueError(f"unknown mode {mode!r}")
        self.sim = sim
        self.mode = mode
        self.pulse_ms = pulse_ms
        self.v_on_mV = v_on_mV

    def run(self, i_pA, dt_s: float) -> SwitchTrace:
        i_pA = np.asarray(i_pA, dtype=float)
        V, spike_idx = self.sim(i_pA, dt_s)
        V = np.asarray(V, dtype=float)
        spike_idx = np.asarray(spike_idx, dtype=int)
        n = len(V)
        on = np.zeros(n, dtype=bool)
        if self.mode == "momentary":
            width = max(1, int(round(self.pulse_ms / 1e3 / dt_s)))
            for s in spike_idx:
                on[s:min(n, s + width)] = True
        elif self.mode == "latch":
            if len(spike_idx):
                on[int(spike_idx[0]):] = True
        else:  # threshold
            on = V >= self.v_on_mV
        t_s = np.arange(n) * dt_s
        return SwitchTrace(t_s=t_s, v_mV=V, spike_idx=spike_idx, switch_on=on,
                           mode=self.mode, n_spikes=int(len(spike_idx)),
                           on_fraction=float(np.mean(on)) if n else 0.0)


def compare_to_biology(sim, bio_i_pA, bio_v_mV, dt_s: float, rate_hz: float,
                       mode: str = "momentary", pulse_ms: float = 5.0,
                       spike_thresh_mV: float = -10.0) -> dict:
    """Biological comparison mode (PRD §5.4): run the model on the cell's recorded
    current and align it with the recorded voltage.

    Returns the model switch trace, the biological switch trace (same readout
    applied to the *recorded* voltage's spikes), and a discrepancy summary. This
    makes the environment a scientific instrument, not an animation.
    """
    from projectv.cellular.traces import spike_indices_from_v

    bio_i_pA = np.asarray(bio_i_pA, dtype=float)
    bio_v_mV = np.asarray(bio_v_mV, dtype=float)

    model_sw = NeuronSwitch(sim, mode=mode, pulse_ms=pulse_ms).run(bio_i_pA, dt_s)

    # apply the SAME readout to the biological spikes (from recorded voltage)
    bio_spk = spike_indices_from_v(bio_v_mV, rate_hz, thresh_mV=spike_thresh_mV)
    bio_sw = NeuronSwitch(lambda i, dt: (bio_v_mV, bio_spk),
                          mode=mode, pulse_ms=pulse_ms).run(bio_i_pA, dt_s)

    n = min(len(model_sw.switch_on), len(bio_sw.switch_on))
    agree = float(np.mean(model_sw.switch_on[:n] == bio_sw.switch_on[:n])) if n else float("nan")
    return {
        "mode": mode,
        "model_n_spikes": model_sw.n_spikes,
        "bio_n_spikes": bio_sw.n_spikes,
        "switch_state_agreement": agree,
        "model_on_fraction": model_sw.on_fraction,
        "bio_on_fraction": bio_sw.on_fraction,
        "model_switch": model_sw,
        "bio_switch": bio_sw,
    }
