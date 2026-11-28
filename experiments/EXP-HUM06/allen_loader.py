"""Allen Cell Types Database ephys loader (NWB-v1 / HDF5) for EXP-HUM06.

The Allen IVSCC ephys files are the *old* NWB-1.0 layout (HDF5 groups under
``acquisition/timeseries`` and ``stimulus/presentation``), which pynwb does not
read. This tiny adapter reads them directly with h5py and returns the SAME
:class:`projectv.living.nwb_loader.Cell` / ``Sweep`` objects the rest of OBRI's
cellular stack already consumes (``measure_passive``, ``traces``, the f-I logic
in EXP-N01/N02). Only the ``Long Square`` 1-second current-step protocol is
exposed (the f-I protocol EXP-N01/N02 and EXP-HUM02 use).

Everything returned is a MEASUREMENT of a biological human cell.
"""
from __future__ import annotations

import os
import sys

import h5py
import numpy as np

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from projectv.living.nwb_loader import Cell, Sweep  # noqa: E402


def _decode(x):
    if isinstance(x, bytes):
        return x.decode(errors="replace")
    return str(x)


def load_allen_cell(path: str, specimen: str = "",
                    stim_substr: str = "Long Square") -> Cell:
    """Load an Allen NWB-v1 ephys file; expose the Long Square f-I sweeps.

    Step onset/duration/amplitude are detected from the injected-current
    waveform (the Allen 'Long Square' is a ~1 s step inside a longer recording),
    mirroring :func:`projectv.living.nwb_loader.load_cell`.
    """
    f = h5py.File(path, "r")
    try:
        acq = f["acquisition"]["timeseries"]
        stim_grp = f["stimulus"]["presentation"]
        sweeps: list[Sweep] = []
        for key in acq:
            resp = acq[key]
            nm = _decode(resp["aibs_stimulus_name"][()])
            if stim_substr not in nm:
                continue
            if key not in stim_grp:
                continue
            stim = stim_grp[key]
            rate = float(resp["starting_time"].attrs["rate"])
            # NOTE: Allen NWB-v1 stores response/stimulus in SI base units
            # (Volts, Amps) directly; the `conversion` attribute (0.001 / 1e-12)
            # is a known spurious export quirk and must NOT be applied — the raw
            # arrays already carry the real values (e.g. a 130 pA step = 1.3e-10
            # in the stimulus array; a -73 mV rest = -0.073 in the response).
            vdata = np.asarray(resp["data"][:], dtype=np.float64)
            v_mV = vdata * 1e3                         # Volts -> mV
            idata = np.asarray(stim["data"][:], dtype=np.float64)
            i_pA = idata * 1e12                        # Amps -> pA
            n = min(len(v_mV), len(i_pA))
            v_mV, i_pA = v_mV[:n], i_pA[:n]
            nz = np.nonzero(np.abs(i_pA) > 1.0)[0]
            if len(nz) == 0:
                onset_s, dur_s, amp_pA = 0.0, 0.0, 0.0
            else:
                onset_s = nz[0] / rate
                dur_s = (nz[-1] - nz[0]) / rate
                amp_pA = float(np.median(i_pA[nz]))
            try:
                num = int("".join(ch for ch in key if ch.isdigit()))
            except ValueError:
                num = len(sweeps)
            sweeps.append(Sweep(sweep_id=num, rate_hz=rate, v_mV=v_mV, i_pA=i_pA,
                                onset_s=onset_s, dur_s=dur_s, amp_pA=amp_pA,
                                stim_name=nm))
        g = f.get("general", {})
        subj = g.get("subject", {}) if g else {}
        species = _decode(subj["species"][()]) if subj and "species" in subj else ""
        age = _decode(subj["age"][()]) if subj and "age" in subj else ""
        spec = specimen
        if not spec and g and "aibs_specimen_id" in g:
            spec = _decode(g["aibs_specimen_id"][()])
        return Cell(specimen=spec or "unknown",
                    sweeps=sorted(sweeps, key=lambda s: s.amp_pA),
                    species=species, age=age)
    finally:
        f.close()


if __name__ == "__main__":
    import glob
    for p in sorted(glob.glob(os.path.join(ROOT, "data/raw/allen_celltypes/*_ephys.nwb"))):
        c = load_allen_cell(p)
        ls = c.long_square_sweeps(min_dur_s=0.5)
        supra = sum(1 for s in ls if len(s.spike_times_s()) > 0)
        print(os.path.basename(p), c.species, c.age,
              "| long-square:", len(ls), "suprathreshold:", supra)
