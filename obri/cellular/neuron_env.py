"""NEURON environment verification (G-N1.0 exit criterion).

Two smoke tests establish that the environment supports what G-N1 needs:

  * ``verify_electrical`` — a single-compartment Hodgkin-Huxley soma driven by a
    current clamp produces action potentials, and the run is **reproducible**
    (identical spike times on re-run). This is the L1/L2 electrical substrate.

  * ``verify_rxd`` — a NEURON RxD reaction-diffusion species undergoing
    first-order decay matches the analytic solution within tolerance. This is
    the L3 intracellular-chemistry substrate.

Both return plain dicts (no NEURON objects leak out) so results serialise into
the experiment registry.
"""

from __future__ import annotations

import numpy as np


def verify_electrical(i_amp: float = 0.5, dt: float = 0.025,
                      tstop: float = 100.0) -> dict:
    """Drive an HH soma with a current step; assert spikes + reproducibility.

    Parameters are in NEURON's default units (nA, ms). Returns a dict with the
    spike count, spike times, and a reproducibility flag.
    """
    from neuron import h

    def _run() -> np.ndarray:
        h.load_file("stdrun.hoc")
        soma = h.Section(name="soma")
        soma.L = soma.diam = 20.0        # microns
        soma.insert("hh")
        iclamp = h.IClamp(soma(0.5))
        iclamp.delay = 10.0
        iclamp.dur = tstop - 20.0
        iclamp.amp = i_amp
        apc = h.APCount(soma(0.5))
        apc.thresh = 0.0
        spikes = h.Vector()
        apc.record(spikes)
        h.dt = dt
        h.finitialize(-65.0)
        h.continuerun(tstop)
        return np.array(spikes.to_python())

    s1 = _run()
    s2 = _run()
    reproducible = bool(np.array_equal(s1, s2))
    return {
        "backend": "NEURON hh single-compartment",
        "i_amp_nA": i_amp,
        "spike_count": int(len(s1)),
        "first_spike_ms": float(s1[0]) if len(s1) else None,
        "mean_isi_ms": float(np.diff(s1).mean()) if len(s1) > 1 else None,
        "reproducible": reproducible,
        "passed": bool(len(s1) > 0 and reproducible),
    }


def verify_rxd(k_decay: float = 0.1, c0: float = 1.0,
               dt: float = 0.025, tstop: float = 50.0) -> dict:
    """First-order decay of an RxD species vs. the analytic c0*exp(-k t).

    Verifies the reaction-diffusion engine integrates intracellular chemistry
    correctly and reproducibly. Returns max relative error vs. analytic.
    """
    from neuron import h, rxd

    h.load_file("stdrun.hoc")
    soma = h.Section(name="soma_rxd")
    soma.L = soma.diam = 10.0
    soma.nseg = 1

    cyt = rxd.Region([soma], name="cyt")
    # neutral messenger species — isolates reaction-diffusion from ion bookkeeping
    msg = rxd.Species(cyt, name="msg", initial=c0, d=0.0)
    # first-order decay: d[msg]/dt = -k_decay * [msg].
    # NOTE: the Rate MUST be held in a live reference — if garbage-collected,
    # RxD silently drops the reaction and the species never changes.
    decay_rate = rxd.Rate(msg, -k_decay * msg)
    assert decay_rate is not None  # keep the reference alive + document why

    t_vec = h.Vector()
    c_vec = h.Vector()
    t_vec.record(h._ref_t)
    c_vec.record(msg.nodes[0]._ref_value)  # record the RxD node directly

    h.dt = dt
    h.finitialize(-65.0)
    h.continuerun(tstop)

    t = np.array(t_vec.to_python())
    c = np.array(c_vec.to_python())
    analytic = c0 * np.exp(-k_decay * t)
    # avoid div-by-zero at the long tail; compare where analytic is meaningful
    mask = analytic > 1e-3
    rel_err = float(np.max(np.abs(c[mask] - analytic[mask]) / analytic[mask]))
    return {
        "backend": "NEURON RxD reaction-diffusion (first-order decay)",
        "k_decay_per_ms": k_decay,
        "max_relative_error": rel_err,
        "final_conc": float(c[-1]),
        "final_analytic": float(analytic[-1]),
        "passed": bool(rel_err < 0.02),
    }


def environment_report() -> dict:
    """Full G-N1.0 environment check: versions + both smoke tests."""
    import neuron
    from neuron import h

    elec = verify_electrical()
    chem = verify_rxd()
    return {
        "neuron_version": h.nrnversion(),
        "neuron_module": neuron.__version__ if hasattr(neuron, "__version__") else "n/a",
        "numpy_version": np.__version__,
        "electrical": elec,
        "reaction_diffusion": chem,
        "all_passed": bool(elec["passed"] and chem["passed"]),
    }
