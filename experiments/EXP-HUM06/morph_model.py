"""Morphology-CONSTRAINED single-cell model for EXP-HUM06 (NEURON backend).

The cell's OWN reconstructed morphology (Allen SWC) is loaded into NEURON as a
full multicompartment geometry. **The morphology is a MEASURED structural
constraint, not a free parameter:** every compartment's length, diameter and
branch topology comes from the reconstruction, which fixes the total membrane
area, the capacitance (at the biophysical cm = 1 uF/cm^2) and the dendritic
current sink. Only a small set of biophysical DENSITIES is fit:

  * ``g_pas``  — uniform passive leak conductance (S/cm^2); sets input resistance
                 GIVEN the measured area. Fit to the cell's subthreshold sweeps.
  * ``gnabar`` / ``gkbar`` — Hodgkin-Huxley Na / K maximal conductances in the
                 spike-initiating zone (soma + axon). Fit to training spike counts.

e_pas is the measured resting potential; cm is fixed at the biophysical 1.0 so
the membrane time constant is a *prediction* of (measured area x measured Rin),
not a fit knob. HH kinetics are the classic squid formulation at 6.3 C (same
honest limitation as projectv/cellular/hh_neuron.py: human channel kinetics are
INFERRED, not these — this rung tests whether MEASURED MORPHOLOGY + conductance
based modelling predicts the cell's held-out ephys better than a morphology-free
point model, NOT that squid kinetics are correct).

One instance == one cell. Instantiate per process (NEURON section namespace is
global); the EXP-HUM06 runner fans cells out to subprocesses.
"""
from __future__ import annotations

import numpy as np

SPIKE_THRESH_mV = -10.0


class MorphologyConstrainedModel:
    def __init__(self, swc_path: str, vrest_mV: float, target_rate_hz: float = 10000.0,
                 celsius: float = 6.3, cm_uF_cm2: float = 1.0):
        from neuron import h
        h.load_file("stdrun.hoc")
        h.load_file("import3d.hoc")
        self.h = h
        self.rate = target_rate_hz
        self.dt_ms = 1000.0 / target_rate_hz
        self.e_pas = vrest_mV
        h.celsius = celsius

        rd = h.Import3d_SWC_read()
        rd.input(swc_path)
        gui = h.Import3d_GUI(rd, 0)
        gui.instantiate(None)
        self._gui = gui                       # keep a ref alive
        self.allsec = list(h.allsec())
        self.soma = next(s for s in self.allsec if s.name().startswith("soma"))
        # spike-initiating zone: soma + axon (AIS/axon is where APs start). The
        # dendritic tree stays a purely passive load — morphology shapes the sink.
        self.active = [self.soma] + [s for s in self.allsec
                                     if s.name().startswith("axon")]
        self.total_area_um2 = float(sum(seg.area() for sec in self.allsec for seg in sec))
        self.n_sections = len(self.allsec)
        self.n_active = len(self.active)

        for sec in self.allsec:
            sec.insert("pas")
            sec.cm = cm_uF_cm2
        for sec in self.active:
            sec.insert("hh")
            sec.gl_hh = 0.0                   # leak handled by pas

        # reusable IClamp + recorders at the soma
        self._ic = h.IClamp(self.soma(0.5))
        self._ic.delay = 0.0
        self._ic.dur = 1e9
        self._vrec = h.Vector(); self._vrec.record(self.soma(0.5)._ref_v)
        self._apc = h.APCount(self.soma(0.5)); self._apc.thresh = SPIKE_THRESH_mV
        self._sp = h.Vector(); self._apc.record(self._sp)

    # -- parameters --------------------------------------------------------
    def set_params(self, g_pas: float, gnabar: float, gkbar: float):
        for sec in self.allsec:
            for seg in sec:
                seg.pas.g = g_pas
                seg.pas.e = self.e_pas
        for sec in self.active:
            sec.gnabar_hh = gnabar
            sec.gkbar_hh = gkbar

    # -- current playback --------------------------------------------------
    @staticmethod
    def crop_downsample(sweep, target_rate_hz, pre_s=0.1, post_s=0.1):
        """Downsample a Sweep to target rate and crop to the step window."""
        factor = max(1, int(round(sweep.rate_hz / target_rate_hz)))
        r = sweep.rate_hz / factor
        i = np.asarray(sweep.i_pA[::factor], float)
        v = np.asarray(sweep.v_mV[::factor], float)
        a = max(0, int((sweep.onset_s - pre_s) * r))
        b = min(len(i), int((sweep.onset_s + sweep.dur_s + post_s) * r))
        return i[a:b], v[a:b], r

    def simulate(self, sweep, g_pas, gnabar, gkbar):
        """Play the sweep's recorded current; return (V_mV, spike_idx, v_bio, rate)."""
        h = self.h
        i_ds, v_bio, r = self.crop_downsample(sweep, self.rate)
        n = len(i_ds)
        tvec = h.Vector(np.arange(n) * self.dt_ms)
        ivec = h.Vector(np.asarray(i_ds, float) / 1e3)      # pA -> nA
        ivec.play(self._ic._ref_amp, tvec, 1)
        self.set_params(g_pas, gnabar, gkbar)
        h.dt = self.dt_ms
        h.finitialize(self.e_pas)
        h.continuerun((n - 1) * self.dt_ms)
        V = np.asarray(self._vrec.to_python())[:n]
        if len(V) < n:
            V = np.concatenate([V, np.full(n - len(V), self.e_pas)])
        spike_idx = (np.asarray(self._sp.to_python()) / self.dt_ms).astype(int)
        ivec.play_remove()
        return V, spike_idx, v_bio, r

    # -- fitting -----------------------------------------------------------
    def fit_g_pas(self, subthreshold_sweeps, gnabar=0.0, gkbar=0.0):
        """Fit uniform g_pas so model subthreshold steady-state ΔV matches data.

        Area is MEASURED (from the SWC); only Rm (=1/g_pas) is free. Uses the
        hyperpolarizing sweeps (no active currents engaged). Returns g_pas S/cm^2.
        """
        from scipy.optimize import least_squares
        # measured steady-state deflections (last 20% of the step)
        targets = []
        for s in subthreshold_sweeps:
            f = s.features()
            targets.append(f["v_steadystate_mV"] - f["vrest_mV"])
        targets = np.array(targets)

        def model_defl(log_g):
            g = float(np.exp(log_g[0]))
            out = []
            for s in subthreshold_sweeps:
                V, _, _, r = self.simulate(s, g, gnabar, gkbar)
                on = int(0.1 * r)                     # step starts ~pre_s in
                # steady state = median of last 20% before step end
                nstep = int(s.dur_s * r)
                seg = V[on + int(0.8 * nstep): on + nstep]
                base = np.median(V[:on]) if on > 0 else V[0]
                out.append((np.median(seg) if len(seg) else V[-1]) - base)
            return np.array(out)

        def resid(log_g):
            return model_defl(log_g) - targets

        res = least_squares(resid, [np.log(5e-5)],
                            bounds=([np.log(1e-6)], [np.log(1e-3)]), max_nfev=25)
        return float(np.exp(res.x[0]))

    def fit_spiking(self, g_pas, train_supra, gna_grid, gk_grid, refine=True):
        """Grid-search (gnabar,gkbar) to match training spike counts, then refine.

        The squid-HH f-I on a real-morphology cell is steep/near-all-or-none, so a
        coarse grid seeds a robust minimum before a short local refinement.
        """
        targets = np.array([len(s.spike_times_s()) for s in train_supra])

        def cost(gna, gk):
            errs = []
            for s in train_supra:
                _, idx, _, _ = self.simulate(s, g_pas, gna, gk)
                errs.append(len(idx))
            return float(np.sum(np.abs(np.array(errs) - targets))), np.array(errs)

        best = None
        for gna in gna_grid:
            for gk in gk_grid:
                c, counts = cost(gna, gk)
                if best is None or c < best[0]:
                    best = (c, gna, gk, counts)
        c0, gna0, gk0, _ = best
        if refine and c0 > 0:
            # local refinement around the grid optimum (coordinate descent)
            step_na, step_k = 0.5, 0.5
            cur = (c0, gna0, gk0)
            for _ in range(3):
                improved = False
                for dna in (1 - step_na, 1 + step_na):
                    gna = max(0.02, cur[1] * dna)
                    c, _ = cost(gna, cur[2])
                    if c < cur[0]:
                        cur = (c, gna, cur[2]); improved = True
                for dk in (1 - step_k, 1 + step_k):
                    gk = max(0.005, cur[2] * dk)
                    c, _ = cost(cur[1], gk)
                    if c < cur[0]:
                        cur = (c, cur[1], gk); improved = True
                step_na *= 0.5; step_k *= 0.5
                if not improved:
                    break
            c0, gna0, gk0 = cur
        return {"g_pas_S_cm2": g_pas, "gnabar": gna0, "gkbar": gk0,
                "train_count_err": c0}
