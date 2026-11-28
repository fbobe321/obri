"""OBRI-RC task definitions (PRD v1.8 §5).

A Task owns a HIDDEN reference system, exposes PUBLIC training observations, and evaluates a
candidate on withheld stimuli/perturbations at three levels (E1/E2/E3). Hidden reference
parameters are kept on private (underscore) attributes and are NEVER placed in the public
data dict (enforced by obri_rc.leakage).
"""
from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import replace

import numpy as np

from obri_rc import scoring
from projectv.generative import reconstruct as rc


class Task(ABC):
    task_id: str = "OBRI-RC-T?-???"
    tier: int = 0
    title: str = ""
    modality: str = ""
    scorable_levels: tuple = ("E1", "E2", "E3")

    @abstractmethod
    def public_training_data(self) -> tuple[dict, dict]:
        """Return (observations, metadata) the candidate may fit against. No hidden truth."""

    @abstractmethod
    def evaluate(self, candidate) -> dict:
        """Fit the candidate on public data, score on withheld conditions -> scorecard."""


class HiddenStateTask(Task):
    """T1: reconstruct a small recurrent network with a hidden calcium state from pooled,
    noisy, HRF-blurred BOLD. E1 = held-out-stimulus output; E2 = perturbation response;
    E3 = connectivity + calcium timescale (known synthetic truth)."""

    tier = 1
    title = "Hidden-state reconstruction from pooled fMRI-like BOLD"
    modality = "pooled BOLD (M<K channels), noisy, HRF-blurred"

    def __init__(self, task_id="OBRI-RC-T1-001", seed=0, K=4, noise=0.1,
                 pool=None, dt=10.0):
        self.task_id = task_id
        self.K = K; self.dt = dt; self.noise = noise
        self.pool = np.array([[0.6, 0.4, 0, 0], [0, 0, 0.5, 0.5]]) if pool is None else pool
        self._truth = rc.make_reference(K=K, seed=seed)                   # HIDDEN
        self._train_stim = rc.make_stimuli(K, dt, n_epoch=6, seed=seed + 1)
        self._test_stim = rc.make_stimuli(K, dt, n_epoch=4, seed=seed + 500)  # HELD-OUT

    def _bold(self, params, stim, noise=0.0, seed=0):
        E, _ = rc.simulate(params, stim, self.dt)
        return rc.to_bold(E, self.dt, tr=1.0, noise=noise, seed=seed, pool=self.pool)

    def public_training_data(self):
        obs = {"stimuli": self._train_stim,
               "bold": self._bold(self._truth, self._train_stim, noise=self.noise, seed=5),
               "dt": self.dt, "pool": self.pool}
        meta = {"task_id": self.task_id, "tier": self.tier, "modality": self.modality,
                "K_hint": self.K, "scorable_levels": self.scorable_levels,
                "mechanism_specs": {"W": "matrix", "tau_Ca": "scalar"}}
        return obs, meta

    def evaluate(self, candidate):
        obs, meta = self.public_training_data()
        candidate.fit(obs, meta)
        # E1 output: held-out STIMULUS
        true_test = self._bold(self._truth, self._test_stim, noise=0.0)
        pred_test = candidate.predict(self._test_stim, self.dt)
        e1 = scoring.score_signal(pred_test, true_test)
        # E2 functional: a perturbation (silence population 0's input gain)
        tp = replace(self._truth, gain=self._truth.gain.copy()); tp.gain[0] = 0.0
        true_pert = self._bold(tp, self._test_stim, noise=0.0)
        pred_pert = candidate.predict(self._test_stim, self.dt, perturbation="silence_pop0")
        e2 = scoring.score_signal(pred_pert, true_pert)
        # E3 mechanistic (synthetic truth known)
        e3 = scoring.score_mechanisms(candidate.report_mechanisms(),
                                      {"W": self._truth.W, "tau_Ca": self._truth.tau_Ca},
                                      meta["mechanism_specs"])
        # null context: predict train-mean BOLD
        null_pred = np.tile(obs["bold"].mean(0), (len(true_test), 1))
        null_e1 = scoring.score_signal(null_pred, true_test)["corr"]
        return scoring.profile(
            {**e1, "vs_null_corr": null_e1},
            e2, e3,
            extra={"task_id": self.task_id, "tier": self.tier,
                   "evidence": "synthetic_validation"})


class SanityTask(HiddenStateTask):
    """T0: near-full, low-noise observation -> reconstruction SHOULD recover the generator
    (identifiable). Verifies the evaluator differentiates (contrast with T1's pooled/noisy)."""
    tier = 0
    title = "Deterministic sanity: near-full observation, low noise"
    modality = "per-population observation (pool=identity), low noise"

    def __init__(self, task_id="OBRI-RC-T0-001", seed=0, K=4, dt=10.0):
        import numpy as _np
        super().__init__(task_id=task_id, seed=seed, K=K, noise=0.02,
                         pool=_np.eye(K), dt=dt)


class LearningTask(Task):
    """T3: learning & memory. Reconstruct a plastic network from pooled BOLD of TRAINING
    learning experiences; test acquisition+forgetting on a NOVEL experience. E2 = forgetting-
    curve match (the learning-specific observable); E3 = learning-rule (eta, tau_forget)."""
    tier = 3
    title = "Learning & memory reconstruction (acquisition, retention, forgetting)"
    modality = "pooled BOLD (learned target isolated), learning experiences"

    def __init__(self, task_id="OBRI-RC-T3-001", seed=0, dt=10.0, noise=0.06):
        from projectv.generative.plastic import make_learning_reference
        self.task_id = task_id; self.dt = dt; self.noise = noise
        self.pool = np.array([[1.0, 0.0, 0.0], [0.0, 0.0, 1.0]])   # ch0=pop0, ch1=pop2 (learned)
        self.learn_pair = (0, 2)
        self._truth = make_learning_reference()                    # HIDDEN
        self._train = [self._protocol(3000, 2000), self._protocol(1500, 2000)]
        self._novel = self._protocol(4000, 5000)
        self._delays = [500, 2000, 5000, 9000, 14000]

    def _block(self, amp, ms):
        return np.tile(np.array(amp, float), (int(ms / self.dt), 1))

    def _protocol(self, learn_ms, rest_ms, amp=1.2):
        la = np.zeros(3); la[list(self.learn_pair)] = amp
        pa = np.zeros(3); pa[self.learn_pair[0]] = amp
        return np.concatenate([self._block(np.zeros(3), 500), self._block(la, learn_ms),
                               self._block(np.zeros(3), rest_ms), self._block(pa, 1500)])

    def _bold(self, params, stim, noise=0.0, seed=0):
        from projectv.generative.plastic import simulate_plastic
        E = simulate_plastic(params, stim, self.dt, record_M=False)["E"]
        return rc.to_bold(E, self.dt, tr=1.0, noise=noise, seed=seed, pool=self.pool)

    def _ch1_curve(self, predict_fn):
        """Learned-channel (ch1) probe-EVOKED response vs rest delay. Baseline-subtracted
        against a matched NO-LEARNING control protocol, so HRF carryover from the learning
        phase is removed and only the learned (and forgetting) probe response remains."""
        curve = []
        for d in self._delays:
            learned = predict_fn(self._protocol(4000, d))           # learn then probe
            control = predict_fn(self._control_protocol(4000, d))   # no learning, same timing
            curve.append(float(learned[-2:, 1].mean() - control[-2:, 1].mean()))
        return np.array(curve)

    def _control_protocol(self, learn_ms, rest_ms, amp=1.2):
        """Same timing as _protocol but learning phase drives ONLY pop2 (no 0-2 co-activation),
        so no pop0->pop2 association forms -> isolates the learned effect by subtraction."""
        la = np.zeros(3); la[self.learn_pair[1]] = amp             # drive post pop only
        pa = np.zeros(3); pa[self.learn_pair[0]] = amp
        return np.concatenate([self._block(np.zeros(3), 500), self._block(la, learn_ms),
                               self._block(np.zeros(3), rest_ms), self._block(pa, 1500)])

    def public_training_data(self):
        obs = {"protocols": self._train,
               "bolds": [self._bold(self._truth, st, noise=self.noise, seed=5)
                         for st in self._train],
               "dt": self.dt, "pool": self.pool}
        meta = {"task_id": self.task_id, "tier": self.tier, "modality": self.modality,
                "model_class": "all-excitatory rate net, graded Hebbian plasticity",
                "scorable_levels": ("E1", "E2", "E3"),
                "mechanism_specs": {"eta": "scalar", "tau_forget": "scalar"}}
        return obs, meta

    def evaluate(self, candidate):
        obs, meta = self.public_training_data()
        candidate.fit(obs, meta)
        # E1: held-out NOVEL experience output
        true_novel = self._bold(self._truth, self._novel, noise=0.0)
        pred_novel = candidate.predict(self._novel, self.dt)
        e1 = scoring.score_signal(pred_novel, true_novel)
        # E2 functional: acquisition+forgetting CURVE match (learning-specific)
        ref_curve = self._ch1_curve(lambda st: self._bold(self._truth, st, noise=0.0))
        cand_curve = self._ch1_curve(lambda st: candidate.predict(st, self.dt))
        e2 = {"forgetting_curve_corr": scoring.corr(cand_curve, ref_curve),
              "forgetting_curve_mae": float(np.abs(cand_curve - ref_curve).mean()),
              "ref_curve": [float(x) for x in ref_curve],
              "cand_curve": [float(x) for x in cand_curve]}
        # E3: learning-rule recovery (synthetic truth)
        e3 = scoring.score_mechanisms(candidate.report_mechanisms(),
                                      {"eta": self._truth.eta, "tau_forget": self._truth.tau_forget},
                                      meta["mechanism_specs"])
        return scoring.profile(e1, e2, e3,
                               extra={"task_id": self.task_id, "tier": self.tier,
                                      "evidence": "synthetic_validation"})
