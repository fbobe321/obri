"""NWB intracellular-electrophysiology loader + feature extraction (FR-D02/D03).

Reads a DANDI 000023 Patch-seq NWB file into a simple, inspectable in-memory
representation: a list of current-clamp sweeps, each pairing the injected
current stimulus with the recorded membrane voltage, plus per-sweep features
(resting potential, step amplitude, spike count, firing rate, input
resistance). This is the standardized "living neural observation" adapter for
intracellular recordings.

Everything returned is a MEASUREMENT of a biological cell; nothing here is a
model output.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np


@dataclass
class Sweep:
    sweep_id: int
    rate_hz: float
    v_mV: np.ndarray            # membrane potential
    i_pA: np.ndarray            # injected current (same length)
    onset_s: float
    dur_s: float
    amp_pA: float               # step amplitude (median of the on-step current)
    stim_name: str = ""         # stimulus-set / protocol name (stimulus_description)

    def spike_times_s(self, thresh_mV: float = -10.0,
                      refractory_ms: float = 1.0) -> np.ndarray:
        """Upward threshold crossings during (and shortly after) the step."""
        v = self.v_mV
        above = v >= thresh_mV
        # rising-edge crossings
        cross = np.nonzero((~above[:-1]) & (above[1:]))[0] + 1
        if len(cross) == 0:
            return np.array([])
        times = cross / self.rate_hz
        # enforce refractory period
        keep = [times[0]]
        for t in times[1:]:
            if t - keep[-1] >= refractory_ms / 1000.0:
                keep.append(t)
        return np.array(keep)

    def features(self) -> dict:
        v = self.v_mV
        n_pre = max(1, int(self.onset_s * self.rate_hz))
        vrest = float(np.median(v[:n_pre])) if n_pre < len(v) else float(np.median(v))
        st = self.spike_times_s()
        n_spikes = int(len(st))
        rate = n_spikes / self.dur_s if self.dur_s > 0 else 0.0
        # subthreshold steady-state deflection (last 20% of the step) for Rin
        on0 = int(self.onset_s * self.rate_hz)
        on1 = int((self.onset_s + self.dur_s) * self.rate_hz)
        vss = float(np.median(v[on0 + int(0.8 * (on1 - on0)):on1])) if on1 > on0 else vrest
        return {"amp_pA": self.amp_pA, "vrest_mV": vrest, "n_spikes": n_spikes,
                "rate_Hz": rate, "v_steadystate_mV": vss,
                "is_suprathreshold": n_spikes > 0}


@dataclass
class Cell:
    specimen: str
    sweeps: list[Sweep] = field(default_factory=list)
    species: str = ""
    age: str = ""

    def long_square_sweeps(self, min_dur_s: float = 0.3) -> list[Sweep]:
        """Sweeps that look like sustained current steps (f-I protocol)."""
        return sorted((s for s in self.sweeps if s.dur_s >= min_dur_s),
                      key=lambda s: s.amp_pA)

    def f_i_table(self, min_dur_s: float = 0.3) -> list[dict]:
        return [s.features() for s in self.long_square_sweeps(min_dur_s)]


def _sweep_num(name: str) -> int | None:
    m = re.search(r"(\d{3,})", name)
    return int(m.group(1)) if m else None


def load_cell(path: str, specimen: str = "") -> Cell:
    """Load a DANDI 000023 icephys NWB file into a Cell."""
    from pynwb import NWBHDF5IO
    from pynwb.icephys import CurrentClampSeries, CurrentClampStimulusSeries

    io = NWBHDF5IO(path, "r", load_namespaces=True)
    nwb = io.read()
    try:
        responses, stimuli = {}, {}
        for k, v in nwb.acquisition.items():
            if isinstance(v, CurrentClampSeries):
                n = _sweep_num(k)
                if n is not None:
                    responses[n] = v
        for k, v in nwb.stimulus.items():
            if isinstance(v, CurrentClampStimulusSeries):
                n = _sweep_num(k)
                if n is not None:
                    stimuli[n] = v

        sweeps: list[Sweep] = []
        for n, resp in responses.items():
            if n not in stimuli:
                continue
            stim = stimuli[n]
            rate = float(resp.rate)
            v = np.asarray(resp.data[:], dtype=np.float64)
            vconv = float(getattr(resp, "conversion", 1.0) or 1.0)
            v_mV = v * vconv * 1e3                      # volts -> mV
            i = np.asarray(stim.data[:], dtype=np.float64)
            iconv = float(getattr(stim, "conversion", 1.0) or 1.0)
            i_A = i * iconv                              # -> amperes
            i_pA = i_A * 1e12
            nz = np.nonzero(np.abs(i_pA) > 1.0)[0]       # >1 pA = "on"
            if len(nz) == 0:
                onset_s, dur_s, amp_pA = 0.0, 0.0, 0.0
            else:
                onset_s = nz[0] / rate
                dur_s = (nz[-1] - nz[0]) / rate
                amp_pA = float(np.median(i_pA[nz]))
            stim_name = str(getattr(stim, "stimulus_description", "") or "")
            sweeps.append(Sweep(sweep_id=n, rate_hz=rate, v_mV=v_mV, i_pA=i_pA,
                                onset_s=onset_s, dur_s=dur_s, amp_pA=amp_pA,
                                stim_name=stim_name))
        subj = nwb.subject
        return Cell(specimen=specimen or (subj.subject_id if subj else "unknown"),
                    sweeps=sorted(sweeps, key=lambda s: s.sweep_id),
                    species=str(getattr(subj, "species", "")) if subj else "",
                    age=str(getattr(subj, "age", "")) if subj else "")
    finally:
        io.close()
