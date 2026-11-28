"""OBRI-RC baseline reconstructors (PRD v1.8 §9.4, §12 AC-04).

NullReconstructor: the trivial floor (predict the training-mean observable).
OBRIReconstructor: the reference method — blind reconstruction of the model-class via
projectv.generative.reconstruct. Neither reads the task's hidden parameters/state.
"""
from __future__ import annotations

from dataclasses import replace

import numpy as np

from obri_rc.interface import Reconstructor
from projectv.generative import reconstruct as rc


def _n_tr(stim, dt, tr=1.0):
    step = int(round(tr / (dt / 1000.0)))
    return len(np.arange(len(stim))[::step])


class NullReconstructor(Reconstructor):
    name = "null-mean"

    def fit(self, observations, metadata):
        self.dt = observations["dt"]
        self.pool = observations["pool"]
        self._mean = np.asarray(observations["bold"]).mean(0)

    def predict(self, stimulus, dt, perturbation=None):
        return np.tile(self._mean, (_n_tr(stimulus, dt), 1))


class OBRIReconstructor(Reconstructor):
    """Blind reconstruction baseline. Builds its OWN model-class template (public model
    constants only) and fits parameters to the observed BOLD — never the hidden truth."""
    name = "obri-reconstruct"

    def __init__(self, restarts=4, maxiter=60, extras=""):
        self.restarts = restarts; self.maxiter = maxiter
        self.extras = extras                       # e.g. "" or "struct"/"calcium" combos

    def fit(self, observations, metadata):
        self.dt = observations["dt"]
        self.pool = observations["pool"]
        self.stim = observations["stimuli"]
        K = metadata["K_hint"]                     # permitted structural assumption (size), not a param
        self._template = rc.make_reference(K, seed=999)   # template W is overwritten by blind init
        kind = "bold" + ("+" + self.extras if self.extras else "")
        target = {"bold": observations["bold"]}
        if "calcium" in kind and "c_sparse" in observations:
            target["c_sparse"] = observations["c_sparse"]
        if "efys" in kind and "E_sparse" in observations:
            target["E_sparse"] = observations["E_sparse"]
        best = rc.reconstruct(target, kind, self._template, self.stim, self.dt, tr=1.0,
                              pool=self.pool, restarts=self.restarts, maxiter=self.maxiter,
                              seed=7)
        self._params = best["params"]

    def _apply(self, perturbation):
        p = self._params
        if perturbation == "silence_pop0":
            p = replace(p, gain=p.gain.copy()); p.gain = p.gain.copy(); p.gain[0] = 0.0
        return p

    def predict(self, stimulus, dt, perturbation=None):
        p = self._apply(perturbation)
        E, _ = rc.simulate(p, stimulus, dt)
        return rc.to_bold(E, dt, tr=1.0, noise=0.0, pool=self.pool)

    def report_mechanisms(self):
        return {"W": self._params.W, "tau_Ca": self._params.tau_Ca}


class PlasticReconstructor(Reconstructor):
    """Learning-capable candidate (OBRI-RC T3). Fits plastic params (incl. the learning rule
    eta, tau_forget) blind. With plastic=False it is the non-plastic OUTPUT-PREDICTOR control.
    Assumes the declared model class (transfer shape, weight ceiling, E/I layout) — not the
    hidden instance params."""
    def __init__(self, plastic=True, restarts=3, maxiter=50):
        self.plastic = plastic; self.restarts = restarts; self.maxiter = maxiter
        self.name = "plastic-reconstruct" if plastic else "nonplastic-predictor"

    def fit(self, observations, metadata):
        from projectv.generative.plastic import PlasticParams, reconstruct_plastic
        self.dt = observations["dt"]; self.pool = observations["pool"]
        # generic template = declared model class constants only (W0/gain/rule are fitted)
        template = PlasticParams(W0=np.zeros((3, 3)), gain=np.ones(3), g_SK=1.0, tau_Ca=500.0,
                                 eta=0.006, tau_forget=3000.0,
                                 is_exc=np.array([True, True, True]), theta=0.5, w_max=0.7)
        self._params = reconstruct_plastic(
            observations["bolds"], observations["protocols"], self.pool, self.dt, template,
            plastic=self.plastic, restarts=self.restarts, maxiter=self.maxiter)

    def predict(self, stimulus, dt, perturbation=None):
        from projectv.generative.plastic import simulate_plastic
        from projectv.generative.reconstruct import to_bold
        E = simulate_plastic(self._params, stimulus, dt, record_M=False)["E"]
        return to_bold(E, dt, tr=1.0, noise=0.0, pool=self.pool)

    def report_mechanisms(self):
        if not self.plastic:
            return {"eta": 0.0, "tau_forget": None}
        return {"eta": self._params.eta, "tau_forget": self._params.tau_forget}
