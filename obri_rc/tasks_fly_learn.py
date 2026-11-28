"""OBRI-RC fly-learning family (PRD v2.0 Workstream H, milestone M8, EXP-BM-FLY-LEARN).

`OBRI-RC-FLY-LEARN` packages the validated fly mushroom-body associative-learning result
(EXP-FLY16, `projectv/circuits/mushroom_body.py`) as a scored OBRI-RC task: does a candidate's
circuit LEARN the odor-reward association like the FLY16 reference — acquire a CS+/CS-
discrimination, retain-and-forget it over rest, and keep it odor- and compartment-specific?

WHAT THIS TASK MEASURES — honest scope (PRD §3, §16)
----------------------------------------------------
HYBRID evidence = `synthetic_validation` with REAL connectome structure:
  * The connectome STRUCTURE is real / measured — which neurons are Kenyon cells (KC), MB
    output neurons (MBON), dopaminergic neurons (DAN) and projection neurons (PN), and how
    they wire, come from the FlyWire/Shiu 630 connectome (`mushroom_body.extract_circuit`).
  * The learning DYNAMICS are a biologically-MOTIVATED MODEL (canonical DAN-gated KC->MBON
    associative depression + slow recovery; Hige 2015, Cohn 2015, Aso 2014), NOT fit to any
    biological fly-learning recording. No real fly memory trace is reconstructed.
  * Therefore **E3-biological stays `not_evaluable`** (no biological fly-learning recording to
    validate a learning MECHANISM against). The internal weight-change trace IS scored against
    the reference MODEL (synthetic ground truth), kept clearly separate from biology.

Three-level scoring is NEVER collapsed:
  * E1 output      — reproduces the reference POST-TRAINING state: the CS+ / CS- MBON readouts
                     after training match the FLY16 reference within tolerance. (An
                     output-predictor that merely emits the expected post-state can pass E1 —
                     that is the point; see E2.)
  * E2 functional  — the LEARNING-SPECIFIC probe (the TC06 lesson). Scored BEFORE *and* AFTER
                     learning, on a genuinely NOVEL odor whose answer is NOT in the public
                     reference summary: (a) acquisition — CS+ readout must CHANGE from
                     before->after while the unpaired CS- does not (discrimination ratio);
                     (b) the retention / forgetting CURVE must match the reference's recovery
                     toward naive (requires real plastic dynamics); (c) specificity —
                     partial generalisation to a similar odor + CS- rejection. A NON-PLASTIC
                     output-predictor that emits the expected post-training discrimination but
                     cannot actually learn a NEW association FAILS all three (no before->after
                     change, flat retention, wrong novel magnitude).
  * E3 mechanistic — internal KC->MBON weight-change trace vs the reference MODEL (synthetic
                     ground truth: depression concentrated on CS+-active KCs, compartment
                     localisation). `not_evaluable` if the candidate exposes no trace. The
                     separate `biological` sub-key is ALWAYS `not_evaluable` (no biological
                     learning recording).

INTEGRITY (reproduction-style, like OBRI-RC-FLY-STRUCT)
------------------------------------------------------
There are no hidden *synthetic* instance parameters to leak: the model class and its
documented hyperparameters (eta, tau_recover, kc_sparsity) are PUBLIC by design (the candidate
must be able to build a learner). Integrity = the candidate must actually RUN a learning model
(produce its own before/after/retention), not echo the published numbers — which the NOVEL
probe enforces: the novel odor's reference answer is kept PRIVATE and is never exposed. The
`ReferenceMBLearner` baseline runs the real FLY16 model; `NonPlasticOutputPredictor` echoes
the expected post-state and so fails the functional/retention probe, showing the task
discriminates genuine learning.

Keep the fly and human families clearly separate (PRD v2.0): this module is fly-only.
"""
from __future__ import annotations

import numpy as np

from obri_rc import scoring
from obri_rc.interface import Reconstructor
from obri_rc.task import Task
from projectv.circuits.mushroom_body import (
    MBCircuit, MBModel, MBParams, extract_circuit, make_odor, similar_odor,
)

# Documented reference summary from COMMITTED EXP-FLY16 results (PUBLIC by design).
# Source: experiments/EXP-FLY16/results_mb_learning.json / docs/research/FLY_LEARNING.md.
FLY16_REFERENCE = {
    "experiment": "EXP-FLY16",
    "evidence_class": "synthetic_validation (real connectome STRUCTURE + modeled learning DYNAMICS)",
    "params": {"kc_sparsity": 0.05, "eta": 0.20, "tau_recover": 60.0, "n_train_trials": 20,
               "n_pn_active_per_odor": 40},
    "acquisition_pct": {"csplus": -35.93, "csminus": -1.25, "similar": -29.7},
    "discrimination_csplus_vs_csminus_ratio": 28.7,
    "generalisation_to_similar_frac": 0.827,
    "retention_delays": [0, 15, 30, 60, 120, 240],
    "retention_csplus_readout": [0.0225, 0.0253, 0.0275, 0.0305, 0.0334, 0.0348],
    "naive_csplus_readout": 0.0351,
    "compartment_localisation": ("CS+ readout drops in DAN-targeted MBONs (0.0351->0.0225) but "
                                 "is nearly unchanged in untargeted MBONs (0.0271->0.0264)"),
    "internal_memory_trace": {"n_synapses_depressed": 9945,
                              "depression_specificity": "depression only on CS+-active KCs "
                              "(inactive-KC synapses stay exactly at baseline)"},
    "source": "EXP-FLY16 run_mb_learning.py (committed results; FlyWire/Shiu 630 structure)",
    "evidence": "synthetic_validation",
}


# --------------------------------------------------------------------------- helpers
def make_synthetic_mb_circuit(seed: int = 0, n_pn: int = 60, n_kc: int = 200,
                              n_mbon: int = 8, n_dan: int = 12) -> MBCircuit:
    """A SMALL synthetic MB circuit (random non-negative contact matrices) for fast, data-free
    tests of the scoring/discrimination logic. NOT the real connectome — the experiment runner
    uses `mushroom_body.extract_circuit()` (real FlyWire/Shiu 630 structure)."""
    rng = np.random.default_rng(seed)

    def mat(a, b, p):
        m = (rng.random((a, b)) < p) * rng.random((a, b)).astype(np.float32) * 10.0
        return m.astype(np.float32)

    return MBCircuit(
        pn_ids=np.arange(n_pn, dtype="int64"), kc_ids=np.arange(n_kc, dtype="int64"),
        mbon_ids=np.arange(n_mbon, dtype="int64"), dan_ids=np.arange(n_dan, dtype="int64"),
        W_PN_KC=mat(n_pn, n_kc, 0.15), W_KC_MBON=mat(n_kc, n_mbon, 0.3),
        W_DAN_MBON=mat(n_dan, n_mbon, 0.3), W_DAN_KC=mat(n_dan, n_kc, 0.1),
        meta={"synthetic": True, "seed": seed})


def _run_experiment(model: MBModel, exp: dict) -> dict:
    """Run one learning experiment on an MBModel: probe BEFORE, train (CS+ paired with DAN,
    CS- unpaired), probe AFTER, then measure the retention/forgetting curve. Returns the
    before/after targeted-MBON readouts, the retention curve, and the trained weight trace.

    This is the SAME protocol as EXP-FLY16 run_mb_learning.py (the reference), so the reference
    learner reproduces FLY16 exactly, and any candidate is scored against it."""
    dan = np.asarray(exp["dan_pattern"], float)
    mbon_idx = model.dan_targeted_mbons(dan, frac=0.10)
    kc_plus = model.kc_code(np.asarray(exp["pn_csplus"], float))
    kc_minus = model.kc_code(np.asarray(exp["pn_csminus"], float))
    kc_sim = model.kc_code(np.asarray(exp["pn_similar"], float))

    def ro(kc):
        r = model.mbon_readout(kc)
        return float(r[mbon_idx].mean()) if len(mbon_idx) else float(r.mean())

    before = {"csplus": ro(kc_plus), "csminus": ro(kc_minus), "similar": ro(kc_sim)}
    for _ in range(int(exp["n_train_trials"])):
        model.train_trial(kc_plus, dan)                       # CS+ paired with reinforcement
        model.train_trial(kc_minus, np.zeros(model.circ.n_dan))  # CS- unpaired (no plasticity)
    after = {"csplus": ro(kc_plus), "csminus": ro(kc_minus), "similar": ro(kc_sim)}

    g_trained = model.g.copy()
    retention = []
    for d in exp["delays"]:
        model.g = g_trained.copy()
        if d > 0:
            model.rest(d)
        retention.append({"delay": int(d), "csplus_readout": ro(kc_plus)})
    model.g = g_trained
    return {"before": before, "after": after, "retention": retention,
            "_trace": {"dg": (1.0 - model.g), "mbon_idx": mbon_idx,
                       "kc_active": (kc_plus > 0)}}


def _acq_pct(before: dict, after: dict, key: str) -> float:
    a = before[key]
    return 100.0 * (after[key] - a) / a if a else 0.0


# --------------------------------------------------------------------------- candidates
class MBLearningReconstructor(Reconstructor):
    """Base for an OBRI-RC-FLY-LEARN candidate. A candidate runs its OWN MB learning model on
    the provided circuit + protocol and returns, per experiment, the before/after targeted-MBON
    readouts and the retention curve, via `run_learning`.

    `predict` is a thin interface-compliance adapter (the Reconstructor ABC requires it): it
    returns the headline post-training CS+/CS- discrimination of the reference experiment."""

    def fit(self, observations, metadata):
        self._circuit = observations.get("circuit")
        self._protocol = observations.get("protocol")

    def run_learning(self, protocol: dict) -> dict:
        """Return {exp_name: {"before":{...}, "after":{...}, "retention":[...]}}."""
        raise NotImplementedError

    def report_memory_trace(self) -> dict | None:
        """Optional internal KC->MBON weight-change trace for E3 (reference experiment).
        Return {"dg": (n_kc,n_mbon) array, "mbon_idx": array, "kc_active": bool array} or None."""
        return None

    def predict(self, stimulus, dt, perturbation=None):
        proto = stimulus if isinstance(stimulus, dict) else self._protocol
        res = self.run_learning(proto)
        ref = res["reference"]["after"]
        return np.array([ref["csplus"], ref["csminus"]], float)


class ReferenceMBLearner(MBLearningReconstructor):
    """Baseline (a): the FLY16 REFERENCE model itself — the validated dopamine-gated KC->MBON
    depression learner (`projectv.circuits.mushroom_body.MBModel`). Genuinely learns, so it
    reproduces the reference acquisition, retention and specificity -> passes E1 and E2 and
    exposes a real E3 weight-change trace."""
    name = "fly16-reference-learner"

    def run_learning(self, protocol: dict) -> dict:
        circ = protocol.get("circuit", self._circuit)
        p = protocol["model_hint"]
        out = {}
        self._traces = {}
        for exp_name, exp in protocol["experiments"].items():
            model = MBModel(circ, MBParams(kc_sparsity=p["kc_sparsity"], eta=p["eta"],
                                           tau_recover=p["tau_recover"], seed=0))
            r = _run_experiment(model, exp)
            self._traces[exp_name] = r.pop("_trace")
            out[exp_name] = r
        return out

    def report_memory_trace(self) -> dict | None:
        return getattr(self, "_traces", {}).get("reference")


class NonPlasticOutputPredictor(MBLearningReconstructor):
    """Baseline (b): a NON-PLASTIC OUTPUT-PREDICTOR. It emits the expected POST-TRAINING
    CS+/CS- discrimination (memorised from the public reference summary) for EVERY probe —
    before and after, at every retention delay, for every odor — but it CANNOT actually learn a
    NEW association. So its before==after (no acquisition change), its retention curve is FLAT
    (no forgetting dynamics), and on a NOVEL odor it still emits the reference magnitudes. It
    therefore passes E1 (output) but FAILS the E2 functional/retention probe — demonstrating
    the task distinguishes genuine learning from output-prediction (the TC06 lesson)."""
    name = "nonplastic-output-predictor"

    def run_learning(self, protocol: dict) -> dict:
        ref = FLY16_REFERENCE
        # The fixed post-training state it always emits (the "expected" learned output).
        post = {"csplus": ref["retention_csplus_readout"][0],      # depressed CS+
                "csminus": ref["naive_csplus_readout"] * 0.0 + 0.0266,  # ~baseline CS-
                "similar": ref["retention_csplus_readout"][0] * 1.1}
        out = {}
        for exp_name, exp in protocol["experiments"].items():
            # before == after (static; it cannot represent the naive, un-learned state) and the
            # retention curve is flat (it has no plastic state that recovers over rest).
            out[exp_name] = {
                "before": dict(post),
                "after": dict(post),
                "retention": [{"delay": int(d), "csplus_readout": post["csplus"]}
                              for d in exp["delays"]],
            }
        return out

    def report_memory_trace(self) -> dict | None:
        return None                                            # no weights -> E3 not_evaluable


# --------------------------------------------------------------------------- task
class FlyLearningTask(Task):
    """OBRI-RC-FLY-LEARN — does a candidate's circuit LEARN the odor-reward association like
    the FLY16 reference?

    PUBLIC data = the MB circuit (real connectome sub-circuit) + the training protocol (CS+
    paired with dopamine, CS- unpaired) + the documented EXP-FLY16 reference summary. The
    candidate runs its OWN MB learning model and returns post-training CS+/CS- discrimination,
    the retention/forgetting curve and specificity. Scored E1 (output) / E2 (functional,
    learning-specific) / E3 (internal weight trace), never collapsed. Evidence:
    `synthetic_validation` (real STRUCTURE, modeled learning DYNAMICS); E3-biological
    not_evaluable."""

    tier = 3                                   # learning & memory (PRD §5.2 T3)
    task_id = "OBRI-RC-FLY-LEARN-001"
    title = "Learn the fly mushroom-body odor-reward association (acquisition/retention/specificity)"
    modality = ("connectome MB sub-circuit (real FlyWire/Shiu 630 structure) + dopamine-gated "
                "KC->MBON associative-depression learning model")
    scorable_levels = ("E1", "E2", "E3")       # E3-biological intentionally not_evaluable

    def __init__(self, task_id: str = "OBRI-RC-FLY-LEARN-001", circuit: MBCircuit | None = None,
                 n_pn_active: int = 40):
        self.task_id = task_id
        self._circ = circuit if circuit is not None else extract_circuit()
        self._params = dict(FLY16_REFERENCE["params"])
        self._n_active = int(n_pn_active)
        n_pn, n_dan = self._circ.n_pn, self._circ.n_dan
        n_on = max(1, int(0.10 * n_dan))
        dan = np.zeros(n_dan); dan[:n_on] = 1.0

        def odor(seed):
            return make_odor(n_pn, self._n_active, seed=seed)

        base = {"dan_pattern": dan, "n_train_trials": self._params["n_train_trials"],
                "delays": list(FLY16_REFERENCE["retention_delays"])}
        # REFERENCE experiment = the exact EXP-FLY16 odors (documented; PUBLIC answer).
        self._experiments = {
            "reference": {**base, "pn_csplus": odor(1), "pn_csminus": odor(2),
                          "pn_similar": similar_odor(odor(1), 0.4, seed=3)},
            # NOVEL experiment = a different association. PUBLIC inputs, PRIVATE answer (not in
            # the documented summary) -> enforces genuine learning (the TC06 novel-probe lesson).
            "novel": {**base, "pn_csplus": odor(101), "pn_csminus": odor(102),
                      "pn_similar": similar_odor(odor(101), 0.4, seed=103)},
        }
        # Reference-MODEL answers (synthetic ground truth), computed once, kept PRIVATE.
        self._ref = {}
        self._ref_trace = {}
        for name, exp in self._experiments.items():
            model = MBModel(self._circ, MBParams(kc_sparsity=self._params["kc_sparsity"],
                                                 eta=self._params["eta"],
                                                 tau_recover=self._params["tau_recover"], seed=0))
            r = _run_experiment(model, exp)
            self._ref_trace[name] = r.pop("_trace")
            self._ref[name] = r

    # -- public interface ----------------------------------------------------
    def public_training_data(self):
        obs = {"circuit": self._circ, "protocol": self._protocol()}
        meta = {
            "task_id": self.task_id, "tier": self.tier, "modality": self.modality,
            "scorable_levels": self.scorable_levels,
            "mechanism_specs": {"dg": "matrix"},       # internal weight trace (synthetic truth)
            "benchmark_family": "fly",
            "reference_type": ("real connectome STRUCTURE + modeled learning DYNAMICS "
                               "(NOT a biological fly-learning recording)"),
            "evidence": "synthetic_validation",
            "documented_reference_summary": dict(FLY16_REFERENCE),
            "note": ("FLY-LEARN scores whether a candidate's circuit LEARNS like FLY16. The "
                     "connectome structure is real; the learning dynamics are a model. "
                     "E3-biological is not_evaluable (no biological fly-learning recording)."),
        }
        return obs, meta

    def _protocol(self) -> dict:
        """PUBLIC protocol: the circuit counts, documented model hyperparameters, and BOTH
        experiments' odor/DAN specs (inputs only — the reference ANSWERS are private)."""
        return {
            "circuit": self._circ,
            "model_hint": {"kc_sparsity": self._params["kc_sparsity"],
                           "eta": self._params["eta"],
                           "tau_recover": self._params["tau_recover"],
                           "rule": ("dopamine-gated associative depression: "
                                    "dg_ij = -eta*r_KC_i*d_j*g_ij; recovery (1-g)/tau_recover")},
            "experiments": {name: {k: v for k, v in exp.items()}
                            for name, exp in self._experiments.items()},
            "circuit_counts": self._circ.counts(),
        }

    def integrity_check(self) -> tuple[bool, str]:
        """Learning-reproduction task: no hidden SYNTHETIC instance parameters (the model class
        and its hyperparameters are public by design). Integrity = the candidate must genuinely
        LEARN (produce its own before/after/retention), not echo the published numbers — which
        the NOVEL probe (private answer) enforces."""
        # The novel experiment's reference answer must NOT appear in the public protocol.
        obs, _ = self.public_training_data()
        proto_str = str(obs["protocol"]["experiments"]["novel"])
        leaked = str(self._ref["novel"]["after"]["csplus"]) in proto_str
        if leaked:
            return False, "novel reference answer leaked into public protocol"
        return True, ("learning-reproduction task: no hidden synthetic parameters (model class "
                      "public by design); novel-odor answer kept private so the candidate must "
                      "genuinely learn, not echo")

    # -- scoring -------------------------------------------------------------
    def _score_e1(self, cand: dict) -> dict:
        """E1 output: candidate's POST-TRAINING CS+/CS- readouts (reference experiment) match
        the reference model within tolerance. An output-predictor emitting the expected
        post-state passes E1 (by design — the discriminator is E2)."""
        ref = self._ref["reference"]["after"]
        c = cand["reference"]["after"]
        tol = 0.20
        out = {}
        ok_all = True
        for key in ("csplus", "csminus"):
            rel = abs(c[key] - ref[key]) / (abs(ref[key]) + 1e-12)
            ok = rel <= tol
            ok_all = ok_all and ok
            out[f"{key}_post"] = {"value": float(c[key]), "reference": float(ref[key]),
                                  "rel_err": float(rel), "tol_frac": tol, "within_tol": bool(ok)}
        # post-state discrimination index (CS+ lower than CS- after training)
        disc = (c["csminus"] - c["csplus"]) / (abs(c["csminus"]) + 1e-12)
        ref_disc = (ref["csminus"] - ref["csplus"]) / (abs(ref["csminus"]) + 1e-12)
        out["post_discrimination_index"] = {"value": float(disc), "reference": float(ref_disc)}
        out["reproduced"] = bool(ok_all)
        out["reference_source"] = FLY16_REFERENCE["source"]
        out["evidence"] = "synthetic_validation"
        return out

    def _score_e2(self, cand: dict) -> dict:
        """E2 functional: the LEARNING-specific probe on the NOVEL odor (private answer).
        Scored before AND after learning. A non-plastic output-predictor fails every part."""
        ref = self._ref["novel"]
        c = cand["novel"]
        rb, ra = ref["before"], ref["after"]
        cb, ca = c["before"], c["after"]

        # (a) acquisition: CS+ must CHANGE before->after like the reference; CS- stays put.
        ref_cs_plus_pct = _acq_pct(rb, ra, "csplus")
        ref_cs_minus_pct = _acq_pct(rb, ra, "csminus")
        cand_cs_plus_pct = _acq_pct(cb, ca, "csplus")
        cand_cs_minus_pct = _acq_pct(cb, ca, "csminus")
        ref_ratio = abs(ref_cs_plus_pct) / (abs(ref_cs_minus_pct) + 1e-9)
        cand_ratio = abs(cand_cs_plus_pct) / (abs(cand_cs_minus_pct) + 1e-9)
        # genuine acquisition: a real CS+ drop (at least a third of the reference's), a small
        # CS- change, and a discrimination ratio in the reference ballpark.
        acq_ok = (cand_cs_plus_pct <= 0.5 * ref_cs_plus_pct and
                  abs(cand_cs_minus_pct) <= max(10.0, 3 * abs(ref_cs_minus_pct)) and
                  cand_ratio >= 0.3 * ref_ratio)

        # (b) retention / forgetting CURVE: must match the reference's recovery toward naive.
        ref_curve = np.array([x["csplus_readout"] for x in ref["retention"]], float)
        cand_curve = np.array([x["csplus_readout"] for x in c["retention"]], float)
        has_dynamics = bool(cand_curve.std() > 1e-6)
        ret_corr = scoring.corr(cand_curve, ref_curve) if has_dynamics else 0.0
        ret_mae = float(np.abs(cand_curve - ref_curve).mean())
        ret_ok = has_dynamics and ret_corr >= 0.8

        # (c) specificity: partial generalisation to a similar odor + CS- rejection.
        cand_sim_pct = _acq_pct(cb, ca, "similar")
        gen_frac = (cand_sim_pct / cand_cs_plus_pct) if cand_cs_plus_pct else 0.0
        spec_ok = (0.2 <= gen_frac <= 1.3 and abs(cand_cs_minus_pct) <= 0.5 * abs(cand_cs_plus_pct + 1e-9))

        functional_pass = bool(acq_ok and ret_ok and spec_ok)
        return {
            "probe": "NOVEL odor (answer not in public summary); scored before AND after learning",
            "acquisition": {
                "csplus_change_pct": float(cand_cs_plus_pct),
                "csminus_change_pct": float(cand_cs_minus_pct),
                "reference_csplus_change_pct": float(ref_cs_plus_pct),
                "reference_csminus_change_pct": float(ref_cs_minus_pct),
                "discrimination_ratio": float(cand_ratio),
                "reference_discrimination_ratio": float(ref_ratio),
                "within_tol": bool(acq_ok)},
            "retention_curve": {
                "corr": float(ret_corr), "mae": ret_mae,
                "has_forgetting_dynamics": has_dynamics,
                "cand_curve": [float(x) for x in cand_curve],
                "ref_curve": [float(x) for x in ref_curve],
                "within_tol": bool(ret_ok)},
            "specificity": {
                "generalisation_to_similar_frac": float(gen_frac),
                "csminus_rejected": bool(abs(cand_cs_minus_pct) <=
                                         0.5 * abs(cand_cs_plus_pct + 1e-9)),
                "within_tol": bool(spec_ok)},
            "functional_pass": functional_pass,
            "note": ("A non-plastic output-predictor emits a static post-state: no before->after "
                     "change, flat retention, wrong novel magnitude -> fails here (TC06 lesson)."),
        }

    def _score_e3(self, candidate) -> dict:
        """E3 mechanistic: internal KC->MBON weight-change trace vs the reference MODEL
        (synthetic ground truth). `biological` is ALWAYS not_evaluable."""
        bio = ("biological learning MECHANISM: not_evaluable — no biological fly-learning "
               "recording to validate against (the measured part is connectome STRUCTURE; the "
               "learning DYNAMICS are a model)")
        reported = candidate.report_memory_trace() if hasattr(candidate, "report_memory_trace") else None
        if reported is None or "dg" not in reported:
            return {"internal_weight_trace": {scoring.NOT_EVALUABLE:
                    "candidate exposes no KC->MBON weight-change trace"},
                    "biological": scoring.NOT_EVALUABLE, "biological_note": bio}
        ref_trace = self._ref_trace["reference"]
        dg_c = np.asarray(reported["dg"], float)
        dg_r = np.asarray(ref_trace["dg"], float)
        kc_active = np.asarray(ref_trace["kc_active"], bool)
        mbon_idx = ref_trace["mbon_idx"]
        trace_corr = scoring.corr(dg_c, dg_r) if dg_c.shape == dg_r.shape else float("nan")
        # depression localised on CS+-active KCs (within the targeted compartment)?
        dep = dg_c[:, mbon_idx] if len(mbon_idx) else dg_c
        mean_active = float(dep[kc_active].mean()) if kc_active.any() else 0.0
        mean_other = float(dep[~kc_active].mean()) if (~kc_active).any() else 0.0
        spec_ratio = ("inf (other-KC depression ~0)" if mean_other < 1e-9
                      else round(mean_active / mean_other, 1))
        return {
            "internal_weight_trace": {
                "dg_trace_corr_vs_reference_model": float(trace_corr),
                "n_synapses_depressed": int((dg_c > 1e-3).sum()),
                "reference_n_synapses_depressed": int((dg_r > 1e-3).sum()),
                "mean_depression_csplus_kc": round(mean_active, 5),
                "mean_depression_other_kc": round(mean_other, 5),
                "depression_specificity_ratio": spec_ratio,
                "evidence": "synthetic_validation (vs reference MODEL, not biology)"},
            "biological": scoring.NOT_EVALUABLE, "biological_note": bio}

    def evaluate(self, candidate) -> dict:
        obs, meta = self.public_training_data()
        candidate.fit(obs, meta)
        cand = candidate.run_learning(obs["protocol"])

        e1 = self._score_e1(cand)
        e2 = self._score_e2(cand)
        e3 = self._score_e3(candidate)

        # null/discrimination context: the non-plastic output-predictor on the SAME task.
        null = NonPlasticOutputPredictor(); null.fit(obs, meta)
        null_cand = null.run_learning(obs["protocol"])
        null_e1 = self._score_e1(null_cand)
        null_e2 = self._score_e2(null_cand)
        e2["vs_output_predictor"] = {
            "output_predictor_passes_E1_output": null_e1["reproduced"],
            "output_predictor_passes_E2_functional": null_e2["functional_pass"],
            "task_distinguishes_genuine_learning": bool(
                not null_e2["functional_pass"]),
            "note": ("the output-predictor can pass E1 (emits the expected post-state) but "
                     "fails E2 (cannot learn a NEW association) -> the task discriminates"),
        }

        return scoring.profile(
            e1, e2, e3,
            extra={"task_id": self.task_id, "tier": self.tier, "benchmark_family": "fly",
                   "candidate": getattr(candidate, "name", "unnamed"),
                   "evidence": "synthetic_validation",
                   "scope": ("FLY-LEARN: real connectome STRUCTURE + modeled learning DYNAMICS; "
                             "E1 output + E2 functional (learning-specific) + E3 internal trace "
                             "vs the reference MODEL; E3-biological not_evaluable (no biological "
                             "fly-learning recording)")})
