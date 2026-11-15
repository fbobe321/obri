"""Vectorized recurrent spiking population network (OBRI PRD v1.7, model M2).

A balanced excitatory/inhibitory network of leaky integrate-and-fire neurons with
exponential current synapses, sparse recurrent connectivity obeying Dale's law, and
neurons grouped into interacting POPULATIONS (each mapped to a brain region/sub-ROI).
Spikes arise from network dynamics, not playback. External stimulus drive is explicit;
the network also runs autonomously (spontaneous activity) when drive is absent.

Why not circuits.Network? That module is an object-per-synapse reference used for
fine-grained Track-A circuits; it does not scale to ~10^3 neurons. This vectorized LIF
is the PRD §6.2 "appropriately simplified reference model" for population scale, with
richer Track-A neurons substitutable later (PRD §11.1). Units: ms, mV; synaptic and
external inputs enter in mV (current-based, scaled by membrane resistance implicitly).

Numerical fidelity (PRD §6.6): forward Euler; stable for dt <= ~0.5 ms with these
constants. The only state clamp is the refractory hold of V at reset — not a hidden
stabilizer. Reproducible under a fixed seed; dt-convergence checked in EXP-GN02.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass
class SpikingParams:
    tau_m: float = 20.0      # ms  membrane time constant
    EL: float = -65.0        # mV  resting / leak reversal
    Vth: float = -50.0       # mV  spike threshold
    Vreset: float = -65.0    # mV  reset
    t_ref: float = 2.0       # ms  absolute refractory period
    tau_E: float = 5.0       # ms  excitatory synaptic decay
    tau_I: float = 10.0      # ms  inhibitory synaptic decay


def build_ei_network(n_exc: int, n_inh: int, n_pop: int, *, p_conn: float = 0.1,
                     J: float = 0.2, g: float = 5.0, p_inter: float = 0.02,
                     seed: int = 0):
    """Build a sparse E/I weight matrix with `n_pop` populations (Dale's law).

    Returns (W, pop_ids, is_exc) where W[i,j] is the signed weight from presynaptic j
    onto postsynaptic i (exc > 0, inh < 0), pop_ids assigns each neuron a population,
    is_exc marks excitatory neurons. Within-population connection prob is `p_conn`;
    between-population prob is `p_inter` (sparser long-range). Inhibition is scaled by
    `g` (g>1 => inhibition-dominated, the stable balanced regime).
    """
    rng = np.random.default_rng(seed)
    N = n_exc + n_inh
    is_exc = np.zeros(N, dtype=bool)
    is_exc[:n_exc] = True
    # assign neurons to populations (contiguous blocks, E and I interleaved per pop)
    pop_ids = np.zeros(N, dtype=int)
    e_split = np.array_split(np.arange(n_exc), n_pop)
    i_split = np.array_split(np.arange(n_exc, N), n_pop)
    for pid in range(n_pop):
        pop_ids[e_split[pid]] = pid
        pop_ids[i_split[pid]] = pid
    # connection probability matrix: same-pop dense-ish, cross-pop sparse
    same = pop_ids[:, None] == pop_ids[None, :]
    prob = np.where(same, p_conn, p_inter)
    np.fill_diagonal(prob, 0.0)                       # no self-connections
    conn = rng.random((N, N)) < prob
    W = np.zeros((N, N), dtype=np.float32)
    # excitatory presyn columns -> +J ; inhibitory presyn columns -> -g*J
    W[:, is_exc] = conn[:, is_exc] * J
    W[:, ~is_exc] = conn[:, ~is_exc] * (-g * J)
    return W, pop_ids, is_exc


class SpikingPopulationNetwork:
    """Recurrent LIF E/I network with population-level readouts and checkpointing."""

    def __init__(self, W: np.ndarray, pop_ids: np.ndarray, is_exc: np.ndarray,
                 params: SpikingParams | None = None, seed: int = 0):
        self.N = W.shape[0]
        self.WE = np.where(W > 0, W, 0.0).astype(np.float32)   # exc contributions
        self.WI = np.where(W < 0, -W, 0.0).astype(np.float32)  # inh magnitudes
        self.pop_ids = np.asarray(pop_ids)
        self.is_exc = np.asarray(is_exc, bool)
        self.n_pop = int(self.pop_ids.max()) + 1
        self.p = params or SpikingParams()
        self.rng = np.random.default_rng(seed)
        # population membership matrix for fast readouts: (n_pop, N)
        self._P = np.zeros((self.n_pop, self.N), dtype=np.float32)
        self._P[self.pop_ids, np.arange(self.N)] = 1.0
        self._pop_size = self._P.sum(1)
        self.reset()

    def reset(self, v_jitter: float = 5.0):
        p = self.p
        self.V = p.EL + self.rng.normal(0, v_jitter, self.N).astype(np.float32)
        self.gE = np.zeros(self.N, dtype=np.float32)
        self.gI = np.zeros(self.N, dtype=np.float32)
        self.ref = np.zeros(self.N, dtype=np.float32)   # remaining refractory (ms)
        self.t_ms = 0.0

    def step(self, dt_ms: float, I_ext=None, noise: float = 0.0):
        """Advance one timestep; returns a boolean spike vector (length N)."""
        p = self.p
        # synaptic current decays
        self.gE *= np.exp(-dt_ms / p.tau_E)
        self.gI *= np.exp(-dt_ms / p.tau_I)
        I_syn = self.gE - self.gI
        I = I_syn.copy()
        if I_ext is not None:
            I = I + np.asarray(I_ext, dtype=np.float32)
        if noise:
            I = I + self.rng.normal(0, noise, self.N).astype(np.float32)
        # membrane update (clamped during refractory)
        active = self.ref <= 0.0
        dV = (-(self.V - p.EL) + I) * (dt_ms / p.tau_m)
        self.V = np.where(active, self.V + dV, p.Vreset).astype(np.float32)
        self.ref = np.maximum(self.ref - dt_ms, 0.0)
        # spikes
        spiked = active & (self.V >= p.Vth)
        if spiked.any():
            self.V[spiked] = p.Vreset
            self.ref[spiked] = p.t_ref
            # deliver spikes to synaptic conductances (Dale: exc add to gE, inh to gI)
            s = spiked.astype(np.float32)
            self.gE += self.WE @ s
            self.gI += self.WI @ s
        self.t_ms += dt_ms
        return spiked

    def population_readout(self):
        """Current per-population (mean firing drive proxy, mean synaptic activity).

        Returns dict with synaptic_activity (mean |gE|+|gI| per population) — the LFP-
        like proxy that feeds the hemodynamic model — and membrane mean. Spike rate is
        accumulated over a window by run()."""
        syn = (self.gE + self.gI)                      # both nonneg magnitudes
        pop_syn = (self._P @ syn) / self._pop_size
        return {"synaptic_activity": pop_syn}

    def run(self, dur_ms: float, dt_ms: float, drive_fn=None, noise: float = 0.0,
            rate_bin_ms: float = 10.0):
        """Integrate for dur_ms. drive_fn(t_ms) -> per-neuron current (length N) or
        None. Records per-population firing rate (Hz) in rate_bin_ms bins and mean
        per-population synaptic activity. Returns dict of time-series arrays."""
        nsteps = int(round(dur_ms / dt_ms))
        bin_steps = max(1, int(round(rate_bin_ms / dt_ms)))
        n_bins = int(np.ceil(nsteps / bin_steps))
        spike_counts = np.zeros((n_bins, self.n_pop))
        syn_sum = np.zeros((n_bins, self.n_pop))
        bin_fill = np.zeros(n_bins)
        total_spikes = 0
        for k in range(nsteps):
            drive = drive_fn(self.t_ms) if drive_fn else None
            spiked = self.step(dt_ms, drive, noise=noise)
            b = k // bin_steps
            spike_counts[b] += self._P @ spiked.astype(np.float32)
            syn_sum[b] += self.population_readout()["synaptic_activity"]
            bin_fill[b] += 1
            total_spikes += int(spiked.sum())
        # firing rate Hz = spikes / (pop_size * bin_seconds)
        bin_s = bin_fill * dt_ms / 1000.0
        rate = spike_counts / (self._pop_size[None, :] * bin_s[:, None] + 1e-12)
        syn = syn_sum / (bin_fill[:, None] + 1e-12)
        t = (np.arange(n_bins) + 1) * rate_bin_ms
        mean_rate = total_spikes / (self.N * dur_ms / 1000.0)
        return {"t_ms": t, "rate_hz": rate, "syn_activity": syn,
                "mean_rate_hz": mean_rate}

    def checkpoint(self) -> dict:
        return {"V": self.V.copy(), "gE": self.gE.copy(), "gI": self.gI.copy(),
                "ref": self.ref.copy(), "t_ms": self.t_ms}

    def restore(self, cp: dict):
        self.V = cp["V"].copy()
        self.gE = cp["gE"].copy()
        self.gI = cp["gI"].copy()
        self.ref = cp["ref"].copy()
        self.t_ms = float(cp["t_ms"])
