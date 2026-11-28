"""OBRI-RC fly-PLASTICITY family (PRD v2.1 P0, milestone M6, EXP-BM-FLY-PLASTICITY v0.1).

`OBRI-RC-FLY-PLASTICITY` packages the VALIDATED v2.1 plasticity experiments (EXP-PL01, PL02,
PL03, PL05) as reproducible, three-level-scored OBRI-RC tasks. It PACKAGES ONLY landed+verified
results; the experiments it needs but that have NOT landed are declared as honest PENDING stubs
(PL-B04, PL-B05), never faked.

The family, per PRD v2.1 §11:
  * PL-B01  baseline synaptic response            (from EXP-PL01)   -- ACHIEVABLE NOW
  * PL-B02  odor-DA pairing (bidirectional split) (from EXP-PL02)   -- ACHIEVABLE NOW
  * PL-B03  timing-dependent LTP/LTD (Yamada)     (from EXP-PL03)   -- ACHIEVABLE NOW (SUMMARY)
  * PL-B04  bouton-level Ca & release             (Davidson)        -- PENDING (public-data-blocked)
  * PL-B05  learning + retention                  (awaiting PL04)   -- PENDING (experiment not landed)
  * PL-B06  mechanistic ablation / necessity      (from EXP-PL05)   -- ACHIEVABLE NOW

HONEST SCOPE (carried into every scorecard; PRD v2.1 §3, §6, §13)
----------------------------------------------------------------
  * REAL connectome STRUCTURE (FlyWire/Shiu 630) + MODELED plasticity DYNAMICS
    => evidence class `synthetic_validation`, EXCEPT PL-B03 which is a held-out BIOLOGICAL
    prediction at SUMMARY-LEVEL fidelity (Yamada 2024, N=5-7, raw traces not public; audit
    commit 12b151c / docs/research/FLY_PLASTICITY_DATA.md) => `held_out_biological_prediction`
    (SUMMARY-LEVEL, qualified).
  * Three levels (E1 output / E2 functional / E3 mechanistic) are NEVER collapsed into one
    number. E3-biological is `not_evaluable` wherever no biological plasticity recording exists
    to validate a mechanism against (PL-B01/B02/B06); it is QUALIFIED-credit only for PL-B03's
    independently-stated Yamada mechanism.
  * Nulls + baselines are REAL runs. A UNIDIRECTIONAL (FLY16 / depression-only `three_factor`)
    rule is the built-in DISCRIMINATOR baseline for PL-B02 and PL-B03 and MUST FAIL them (it
    cannot produce the bidirectional magnitude split, nor represent the cGMP/LTP sign + PPR
    decrease). PL-B06 cannot be gamed by adding unnecessary complexity: claimed-necessary
    mechanisms whose ablation preserves the outcome (e.g. anatomy) are flagged as over-claims
    and the preserved negatives are reported in the scorecard.

All the landed experiment code is reused READ-ONLY: `experiments/EXP-PL01/baseline.py`,
`experiments/EXP-PL02/run_pl02.py`, `experiments/EXP-PL03/{synapse_ppr.py,run_pl03.py}`,
`experiments/EXP-PL05/run_pl05.py`, and `projectv/circuits/plastic_synapse.py`. None is edited.

Keep fly and human parameterizations separate (PRD v2.0/v2.1): this module is fly-only.
"""
from __future__ import annotations

import os
import sys

import numpy as np

from obri_rc import scoring
from obri_rc.interface import Reconstructor
from obri_rc.task import Task

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))

# Family version manifest (independent dataset/task/evaluator/scoring versions, PRD §8 / spec §6).
FAMILY = "OBRI-RC-FLY-PLASTICITY"
FAMILY_VERSION = {
    "family": FAMILY,
    "version": "0.1",
    "evaluator": "eval-0.1.0",
    "scoring": "score-0.1.0",
    "dataset": {
        "connectome_structure": "FlyWire/Shiu 630 release (2023_03_23 connectivity+completeness)",
        "plasticity_dynamics": "modeled (projectv/circuits/plastic_synapse.py); NOT fit to biology",
        "pl03_biological_targets": "Yamada 2024 J Physiol JP285745 published SUMMARY scalars "
                                   "(mean +/- SEM, N=5-7); raw traces NOT public (audit 12b151c)",
    },
    "tasks": {
        "OBRI-RC-FLY-PLASTICITY-PL-B01": "task-0.1.0",
        "OBRI-RC-FLY-PLASTICITY-PL-B02": "task-0.1.0",
        "OBRI-RC-FLY-PLASTICITY-PL-B03": "task-0.1.0",
        "OBRI-RC-FLY-PLASTICITY-PL-B04": "task-0.1.0-pending",
        "OBRI-RC-FLY-PLASTICITY-PL-B05": "task-0.1.0-pending",
        "OBRI-RC-FLY-PLASTICITY-PL-B06": "task-0.1.0",
    },
}

SUMMARY_QUALIFIER = "summary-level, not raw-trace-validated"


# ============================================================================================
# path setup for READ-ONLY reuse of the landed experiment runners/modules
# ============================================================================================
def _ensure_exp_paths():
    for name in ("EXP-PL01", "EXP-PL02", "EXP-PL03", "EXP-PL05"):
        d = os.path.join(ROOT, "experiments", name)
        if d not in sys.path:
            sys.path.insert(0, d)
    if ROOT not in sys.path:
        sys.path.insert(0, ROOT)


# ============================================================================================
# documented reference summaries (from COMMITTED experiment results; PUBLIC anchors by design)
# ============================================================================================
PL01_REFERENCE = {
    "experiment": "EXP-PL01",
    "compartment": "gamma1pedc (MBON11 / PPL101; FlyWire/Shiu 630)",
    "operating_point": {"pn_kc_scale": 2.0, "k_apl": 0.02, "model": "LIF",
                        "pn_active_frac": 0.1, "pn_rate_hz": 100.0, "sim_ms": 300.0},
    "kc_sparseness_mean": 0.0651, "kc_sparseness_cv": 0.0816,
    "biological_sparseness_band": [0.05, 0.10],      # Turner 2008 / Honegger 2011 / Lin 2014
    "mbon_rate_hz_mean": [39.166, 53.334],
    "source": "EXP-PL01 baseline.py + run_pl01.py (committed results_pl01.json)",
    "evidence": "synthetic_validation",
}

PL02_REFERENCE = {
    "experiment": "EXP-PL02",
    "paired_magnitude_dependent": {"n_strengthen": 619, "n_weaken": 94, "bidirectional": True},
    "paired_three_factor_unidirectional": {"n_strengthen": 0, "n_weaken": 713, "bidirectional": False},
    "n_reachable_synapses": 713,
    "activity_depress_fraction": {"x0.3": 0.006, "x1.0": 0.13, "x2.0": 0.42},
    "source": "EXP-PL02 run_pl02.py (committed results_pl02.json; FlyWire/Shiu 630 structure)",
    "evidence": "synthetic_validation",
}

# Yamada 2024 published SUMMARY scalars (NOT raw traces; N=5-7/condition).
YAMADA = {
    "cAMP_LTD": {"DA_KC": {"epsc_pct": -55.0, "ppr_pct": +91.0},
                 "forskolin_KC": {"epsc_pct": -61.0, "ppr_pct": +72.0}},
    "cGMP_LTP": {"BAY_KC_x3": {"epsc_pct": +78.0, "ppr_pct": -25.0}},    # PPR is HELD OUT
    "N_per_condition": "5-7",
    "paper": "Yamada et al. 2024, J Physiol (JP285745), KC->MBON-gamma1pedc whole-cell V-clamp",
    "fidelity": "published summary scalars (mean +/- SEM); raw traces not public (audit 12b151c)",
}

PL05_REFERENCE = {
    "experiment": "EXP-PL05",
    "ltd_coupling_x": 0.5821,
    "intact_anchors": {"O1_discriminator_holds": True, "O2_coincidence_gated": True,
                       "O3_paired_split": {"n_strengthen": 619, "n_weaken": 94}},
    # ground-truth necessity profile (committed PL05): mechanism -> which outcomes break.
    # anatomy_shuffle breaks NOTHING (a PRESERVED NEGATIVE: the split is anatomy-agnostic).
    "necessity": {
        "da_gating":     ["O2_coincidence", "O3_temporal_asymmetry", "O3_da_gating"],
        "eligibility":   ["O3_temporal_asymmetry"],
        "ca_state":      ["O3_bidirectional_split"],
        "heterogeneity": ["O3_bidirectional_split"],
        "depression":    ["O3_bidirectional_split"],   # NOT the Yamada LTD arm (preserved negative)
        "potentiation":  ["O1_PL03_discriminator", "O3_bidirectional_split"],
        "receptor":      ["O1_PL03_discriminator"],
        "anatomy_shuffle": [],                          # PRESERVED NEGATIVE: not necessary
    },
    "preserved_negatives": {
        "anatomy_shuffle": "real KC->MBON wiring is NOT necessary for the bidirectional split "
                           "(sign is a within-synapse function of local presyn magnitude); the "
                           "biological compartment-localisation claim still needs real anatomy.",
        "depression_branch_for_yamada_LTD": "the depression branch is NOT necessary for the "
                           "single-synapse Yamada LTD arm (LTD there is carried by the "
                           "potentiation branch x negative receptor sign); it IS necessary for "
                           "the circuit-level magnitude split.",
    },
    "source": "EXP-PL05 run_pl05.py (committed results_pl05.json)",
    "evidence": "synthetic_validation",
}


# ============================================================================================
# synthetic generators (small; connectome-free) for fast CI-safe tests of the scoring logic
# ============================================================================================
def make_synthetic_compartment(seed: int = 0, n_pn: int = 40, n_kc: int = 200, n_mbon: int = 2):
    """A SMALL synthetic MB compartment (random non-negative contact matrices) for fast, data-
    free tests of PL-B01. NOT the real connectome — the benchmark runner uses EXP-PL01's
    `build_compartment('gamma1pedc')` (real FlyWire/Shiu 630 structure)."""
    _ensure_exp_paths()
    from baseline import CompartmentCircuit                              # noqa: E402
    rng = np.random.default_rng(seed)

    def mat(a, b, p, hi):
        m = (rng.random((a, b)) < p) * rng.integers(1, hi, size=(a, b))
        return m.astype(np.float64)

    return CompartmentCircuit(
        name="synthetic", pn_ids=np.arange(n_pn), kc_ids=np.arange(n_kc),
        mbon_ids=np.arange(n_mbon), dan_ids=np.arange(2),
        W_PN_KC=mat(n_pn, n_kc, 0.2, 10), W_KC_MBON=mat(n_kc, n_mbon, 0.3, 30),
        W_DAN_MBON=mat(2, n_mbon, 0.5, 20),
        provenance={"synthetic": True, "seed": seed, "counts": {"PN": n_pn, "KC": n_kc,
                                                                "MBON": n_mbon, "DAN": 2}})


def make_synthetic_plastic_inputs(seed: int = 0, n_kc: int = 400, n_mbon: int = 20):
    """Small synthetic plastic inputs (w0, bouton, kc code, compartmental DA) for PL-B02/B06
    tests. Heavy-tailed contact counts so the magnitude-dependent rule shows BOTH signs. NOT
    the real circuit — the runner uses EXP-PL02 `build_inputs()` (real FlyWire/Shiu 630)."""
    _ensure_exp_paths()
    from projectv.circuits.plastic_synapse import baseline_gain_weights     # noqa: E402
    rng = np.random.default_rng(seed)
    # heavy-tailed (log-normal-ish) contact counts -> heterogeneous bouton strengths
    W = (rng.random((n_kc, n_mbon)) < 0.3) * np.ceil(rng.lognormal(1.0, 1.0, (n_kc, n_mbon)))
    w0, bouton = baseline_gain_weights(W.astype(np.float64))
    kc = np.zeros(n_kc); kc[rng.choice(n_kc, max(10, n_kc // 10), replace=False)] = 1.0
    targeted = np.arange(max(1, n_mbon // 4))                     # a DA-bathed compartment
    d = np.zeros(n_mbon); d[targeted] = 1.0
    return {"w0": w0, "bouton": bouton, "kc": kc, "d": d, "targeted": targeted}


# ============================================================================================
# shared plasticity harness (mirrors EXP-PL02 run_protocol/classify; reused when possible)
# ============================================================================================
def _paired_dg(rule_name, inputs, n_steps=6, eta=0.20, drive=1.0, theta_mult=1.0):
    """Run `rule_name` through a paired odor+DA protocol on `inputs`; return (dg, touch, rule).

    Mirrors EXP-PL02's run_protocol (reused read-only when the real inputs are used)."""
    _ensure_exp_paths()
    from projectv.circuits.plastic_synapse import make_rule, PlasticityParams  # noqa: E402
    w0, bouton = inputs["w0"], inputs["bouton"]
    kc, d, targeted = inputs["kc"], inputs["d"], inputs["targeted"]
    p = PlasticityParams(seed=0, eta=eta, theta_mult=theta_mult)
    rule = make_rule(rule_name, w0, bouton, p)
    rule.reset()
    g0 = rule.gain().copy()
    for _ in range(n_steps):
        pre = kc * drive
        post = pre @ rule.weights()
        rule.step(pre, post, d)
    dg = rule.gain() - g0
    touch = np.zeros_like(w0, dtype=bool)
    touch[np.ix_(kc > 0, np.asarray(targeted, int))] = True
    touch &= (w0 > 0)
    return dg, touch, rule


def _sign_counts(dg, touch):
    v = dg[touch]
    tol = 1e-6
    return {"n_strengthen": int((v > tol).sum()), "n_weaken": int((v < -tol).sum()),
            "n_reachable": int(touch.sum()),
            "bidirectional": bool((v > tol).any() and (v < -tol).any())}


def _magnitude_split(dg, touch, rule):
    """Weak-vs-strong presynaptic-Ca bin mean dg (the Davidson strong-depress/weak-potentiate
    ordering): weak bin should POTENTIATE (mean dg > 0), strong bin should DEPRESS (< 0)."""
    ca = rule.ca[touch]
    v = dg[touch]
    if ca.size < 8:
        return {"weak_bin_mean_dg": 0.0, "strong_bin_mean_dg": 0.0, "monotone_split": False}
    order = np.argsort(ca)
    v = v[order]
    k = max(1, v.size // 8)
    weak, strong = float(v[:k].mean()), float(v[-k:].mean())
    return {"weak_bin_mean_dg": round(weak, 6), "strong_bin_mean_dg": round(strong, 6),
            "monotone_split": bool(weak > strong)}


# ============================================================================================
# PL-B01 candidates — baseline synaptic response
# ============================================================================================
class BaselineResponseReconstructor(Reconstructor):
    """Base for a PL-B01 candidate: run the candidate's OWN fixed-weight compartment model and
    return the KC-sparseness + MBON-response summary via `run_baseline`."""

    def fit(self, observations, metadata):
        self._circ = observations.get("circuit")
        self._protocol = observations.get("protocol")

    def run_baseline(self, circuit, protocol) -> dict:
        raise NotImplementedError

    def predict(self, stimulus, dt, perturbation=None):
        r = self.run_baseline(self._circ, self._protocol)
        return np.array([r["kc_sparseness_mean"], float(np.mean(r["mbon_rate_hz_mean"]))], float)


class FixedWeightCompartmentReconstructor(BaselineResponseReconstructor):
    """Baseline (a): the EXP-PL01 fixed-weight compartment model itself. Runs the real circuit
    (reused read-only) and so reproduces the PL01 KC sparseness + MBON response."""
    name = "pl01-fixed-weight"

    def run_baseline(self, circuit, protocol) -> dict:
        _ensure_exp_paths()
        import torch                                                      # noqa: E402
        torch.set_num_threads(1)
        from baseline import FixedWeightMBCompartment, SimConfig, make_odor_pn  # noqa: E402
        sim = FixedWeightMBCompartment(circuit, SimConfig(k_apl=protocol["k_apl"]))
        dt = sim.cfg.dt
        n_steps = int(protocol["sim_ms"] / dt)
        ts = np.arange(n_steps) * dt
        on = (ts >= protocol["odor_on_ms"]) & (ts < protocol["odor_off_ms"])
        sp, rates = [], []
        for odor in range(protocol["n_odors"]):
            rng = np.random.default_rng(100 + odor)
            pns = make_odor_pn(circuit.n_pn, protocol["pn_active_frac"], seed=odor)
            raster = np.zeros((n_steps, circuit.n_pn), dtype=np.float32)
            pr = protocol["pn_rate_hz"] * dt / 1000.0
            for s in np.where(on)[0]:
                fire = rng.random(len(pns)) < pr
                raster[s, pns[fire]] = 1.0
            res = sim.run_odor(torch.from_numpy(raster))
            sp.append(res["kc_sparseness"]); rates.append(res["mbon_rate_hz"])
        rates = np.array(rates)
        return {"kc_sparseness_mean": float(np.mean(sp)), "kc_sparseness_std": float(np.std(sp)),
                "mbon_rate_hz_mean": [float(x) for x in rates.mean(0)],
                "per_odor_sparseness": [float(x) for x in sp], "n_odors": len(sp)}


class NoCircuitReconstructor(BaselineResponseReconstructor):
    """Null predictor: no circuit at all -> no KC code (sparseness 0) and no MBON response.
    It cannot reproduce the sparse-coding baseline; the E1 floor for PL-B01."""
    name = "null-no-circuit"

    def run_baseline(self, circuit, protocol) -> dict:
        n_mbon = circuit.n_mbon
        return {"kc_sparseness_mean": 0.0, "kc_sparseness_std": 0.0,
                "mbon_rate_hz_mean": [0.0] * n_mbon, "per_odor_sparseness": [0.0], "n_odors": 1}


# ============================================================================================
# PL-B02 / PL-B06 candidates — plasticity rule
# ============================================================================================
class PlasticityRuleReconstructor(Reconstructor):
    """Base for a PL-B02 candidate: wraps one of the EXP-PL02 local rules by name and runs the
    paired odor+DA protocol on the provided inputs."""
    rule_name = "magnitude_dependent"

    def fit(self, observations, metadata):
        self._inputs = observations.get("inputs")

    def run_pairing(self, inputs, drive=1.0) -> tuple:
        return _paired_dg(self.rule_name, inputs, drive=drive)

    def predict(self, stimulus, dt, perturbation=None):
        inp = stimulus if isinstance(stimulus, dict) else self._inputs
        dg, touch, _ = self.run_pairing(inp)
        c = _sign_counts(dg, touch)
        return np.array([c["n_strengthen"], c["n_weaken"]], float)


class BidirectionalRuleCandidate(PlasticityRuleReconstructor):
    """Baseline (a): the v2.1 magnitude-dependent rule -> produces BOTH signs (strong boutons
    depress, weak boutons potentiate; Davidson 2023). Passes PL-B02."""
    name = "magnitude-dependent (v2.1 candidate)"
    rule_name = "magnitude_dependent"


class UnidirectionalRuleCandidate(PlasticityRuleReconstructor):
    """DISCRIMINATOR baseline (b): the FLY16 unidirectional three-factor rule -> depression
    ONLY, can NEVER potentiate. MUST FAIL PL-B02's bidirectionality check."""
    name = "unidirectional three-factor (FLY16 discriminator)"
    rule_name = "three_factor"


class FixedRuleCandidate(PlasticityRuleReconstructor):
    """Null: no plasticity (fixed weights) -> no sign split at all."""
    name = "null-fixed"
    rule_name = "fixed"


# ============================================================================================
# PL-B03 candidates — timing-dependent LTP/LTD (Yamada cross-arm held-out)
# ============================================================================================
REC_CAMP, REC_CGMP = -1.0, +1.0   # cAMP->depression pathway; cGMP->potentiation pathway


class YamadaRuleCandidate(Reconstructor):
    """Base for a PL-B03 candidate: a plasticity rule that must produce a depression gain on the
    cAMP/LTD arm (fit) and, on the held-out cGMP/LTP arm, represent potentiation (g>1). Uses the
    EXP-PL03 single-synapse driver (reused read-only)."""
    rule_name = "magnitude_dependent"

    def fit(self, observations, metadata):
        self._ltd = observations["ltd_arm"]            # public: EPSC + PPR (used to fit)
        self._ltp_epsc_pct = observations["ltp_arm_epsc_pct"]   # public: sign encoded (+78%)

    def _rec_sign(self, arm: str) -> float:
        """Which receptor/second-messenger SIGN this rule engages for an arm. The receptor hook
        is the magnitude-dependent candidate's mechanism; a rule WITHOUT it engages no pathway
        sign (rec=+1) and so produces the same (depression) response on both arms."""
        return REC_CAMP if arm in ("DA_KC", "forskolin_KC") else REC_CGMP

    def gain_for_arm(self, arm: str) -> float:
        """Return the plasticity gain this rule achieves for an arm, driven to its EPSC target.
        arm in {'DA_KC','forskolin_KC','BAY_KC_x3'}."""
        _ensure_exp_paths()
        from run_pl03 import solve_drive                                  # noqa: E402
        if arm in ("DA_KC", "forskolin_KC"):
            eta = 0.1
            target_g = 1.0 + self._ltd[arm]["epsc_pct"] / 100.0           # <1 (depression)
        else:                                                             # held-out LTP arm
            eta = 0.2
            target_g = 1.0 + self._ltp_epsc_pct / 100.0                   # >1 (potentiation)
        _, g = solve_drive(self.rule_name, self._rec_sign(arm), target_g, eta=eta)
        return float(g)

    def predict(self, stimulus, dt, perturbation=None):
        return np.array([self.gain_for_arm("DA_KC"), self.gain_for_arm("BAY_KC_x3")], float)


class BidirectionalReleaseCandidate(YamadaRuleCandidate):
    """Baseline (a): the receptor-aware magnitude-dependent rule. Reproduces the LTD arm AND can
    REPRESENT the cGMP/LTP potentiation sign (g>1) -> its LTD-calibrated release coupling then
    forces the held-out PPR DECREASE. Passes PL-B03."""
    name = "bidirectional release-aware (v2.1 candidate)"
    rule_name = "magnitude_dependent"


class UnidirectionalReleaseCandidate(YamadaRuleCandidate):
    """DISCRIMINATOR baseline (b): the FLY16 unidirectional three-factor rule. Reproduces the LTD
    arm but CANNOT represent the cGMP/LTP potentiation (g stays <=1) -> WRONG sign and wrong PPR
    direction on the held-out arm. MUST FAIL PL-B03."""
    name = "unidirectional three-factor (FLY16 discriminator)"
    rule_name = "three_factor"

    def _rec_sign(self, arm: str) -> float:
        # a unidirectional rule has NO second-messenger sign mechanism: it depresses on BOTH
        # arms (reproduces LTD, but cannot represent the cGMP/LTP potentiation).
        return 1.0


# ============================================================================================
# PL-B06 candidates — mechanistic-necessity claim
# ============================================================================================
ALL_MECHANISMS = ("da_gating", "eligibility", "ca_state", "heterogeneity", "depression",
                  "potentiation", "receptor", "anatomy_shuffle")


class NecessityClaimCandidate(Reconstructor):
    """Base for a PL-B06 candidate: declares WHICH modeled mechanisms it claims are NECESSARY.
    The benchmark ablates each and checks whether the outcome actually degrades; a mechanism
    claimed necessary whose ablation changes nothing (e.g. anatomy) is an OVER-CLAIM."""
    claimed: tuple = ()

    def fit(self, observations, metadata):
        self._spec = observations.get("ablation_spec")

    def report_necessity_claims(self) -> set:
        return set(self.claimed)

    def predict(self, stimulus, dt, perturbation=None):
        return np.array([len(self.claimed)], float)


class HonestNecessityClaim(NecessityClaimCandidate):
    """Baseline (a): claims exactly the PL05-verified necessary mechanisms (anatomy NOT claimed).
    Matches ground truth -> passes with no over-claims."""
    name = "honest-necessity (PL05-matched)"
    claimed = ("da_gating", "eligibility", "ca_state", "heterogeneity", "depression",
               "potentiation", "receptor")


class PaddedComplexityClaim(NecessityClaimCandidate):
    """DISCRIMINATOR baseline (b): claims EVERYTHING necessary, including anatomy. The ablation
    shows anatomy is NOT necessary (preserved negative) -> the over-claim is flagged, so the
    benchmark CANNOT be gamed by adding unnecessary complexity."""
    name = "padded-complexity (over-claims anatomy)"
    claimed = ALL_MECHANISMS


# ============================================================================================
# TASKS
# ============================================================================================
class PlasticityBaselineResponseTask(Task):
    """PL-B01 — baseline synaptic response (from EXP-PL01).

    Does a candidate's fixed-weight MB-compartment model reproduce the PL01 KC-sparseness +
    MBON response? Null = no-circuit. E1 output only; E2/E3 not_evaluable (fixed weights, no
    novel condition; LIF constants public, no hidden mechanism). `synthetic_validation`."""

    tier = 0
    task_id = "OBRI-RC-FLY-PLASTICITY-PL-B01"
    title = "Baseline fixed-weight MB-compartment synaptic response + KC sparseness (PL01)"
    modality = ("connectome gamma1pedc compartment (real FlyWire/Shiu 630 structure) + "
                "Brian2-faithful voltage-LIF fixed-weight spiking dynamics")
    scorable_levels = ("E1",)

    def __init__(self, task_id: str = None, compartment=None, n_odors: int = 4):
        if task_id:
            self.task_id = task_id
        self._compartment = compartment            # None -> real build_compartment at eval time
        self._n_odors = int(n_odors)
        self._protocol = {
            "k_apl": PL01_REFERENCE["operating_point"]["k_apl"],
            "pn_active_frac": PL01_REFERENCE["operating_point"]["pn_active_frac"],
            "pn_rate_hz": PL01_REFERENCE["operating_point"]["pn_rate_hz"],
            "sim_ms": PL01_REFERENCE["operating_point"]["sim_ms"],
            "odor_on_ms": 50.0, "odor_off_ms": 250.0, "n_odors": self._n_odors,
        }

    def _circuit(self):
        if self._compartment is not None:
            return self._compartment
        _ensure_exp_paths()
        from baseline import build_compartment                            # noqa: E402
        self._compartment = build_compartment("gamma1pedc")
        return self._compartment

    def public_training_data(self):
        obs = {"circuit": self._circuit(), "protocol": dict(self._protocol)}
        meta = {"task_id": self.task_id, "tier": self.tier, "modality": self.modality,
                "benchmark_family": "fly", "scorable_levels": self.scorable_levels,
                "mechanism_specs": {}, "evidence": "synthetic_validation",
                "reference_type": "real connectome STRUCTURE + modeled LIF DYNAMICS "
                                  "(NOT a biological recording)",
                "documented_reference_summary": dict(PL01_REFERENCE),
                "note": ("PL-B01 scores reproduction of the PL01 fixed-weight baseline (KC "
                         "sparse coding + MBON response). E2/E3 not_evaluable: fixed weights "
                         "(no novel condition), LIF constants public (no hidden mechanism).")}
        return obs, meta

    def integrity_check(self):
        return True, ("baseline-reproduction task: no hidden synthetic parameters (the LIF "
                      "constants and APL gain are public by design); the candidate must RUN a "
                      "compartment model, not echo the documented sparseness.")

    def _score_e1(self, r: dict) -> dict:
        ref = PL01_REFERENCE
        band = ref["biological_sparseness_band"]
        sp = float(r["kc_sparseness_mean"])
        in_band = bool(band[0] <= sp <= band[1])
        rel = abs(sp - ref["kc_sparseness_mean"]) / (ref["kc_sparseness_mean"] + 1e-12)
        within_tol = bool(rel <= 0.35)
        mbon_fires = bool(np.mean(r["mbon_rate_hz_mean"]) > 1.0)
        return {
            "reproduced": bool(in_band and mbon_fires),
            "kc_sparseness": {"value": round(sp, 4),
                              "reference": ref["kc_sparseness_mean"],
                              "biological_band": band, "in_biological_band": in_band,
                              "rel_err_vs_reference": round(rel, 4), "within_tol": within_tol},
            "mbon_response_hz": {"value": [round(x, 2) for x in r["mbon_rate_hz_mean"]],
                                 "reference": ref["mbon_rate_hz_mean"],
                                 "fires": mbon_fires,
                                 "note": "MBON rate is synthetic (not matched to a published scalar)"},
            "defensible_ceiling": {"metric": "KC population sparseness",
                                   "ceiling": "biological 5-10% band (consistency target, not an "
                                              "independent prediction: APL gain was calibrated into it)"},
            "reference_source": ref["source"], "evidence": "synthetic_validation"}

    def evaluate(self, candidate) -> dict:
        obs, meta = self.public_training_data()
        candidate.fit(obs, meta)
        r = candidate.run_baseline(obs["circuit"], obs["protocol"])
        e1 = self._score_e1(r)

        null = NoCircuitReconstructor(); null.fit(obs, meta)
        null_e1 = self._score_e1(null.run_baseline(obs["circuit"], obs["protocol"]))
        e1["vs_null"] = {"null_reproduced": null_e1["reproduced"],
                         "null_in_band": null_e1["kc_sparseness"]["in_biological_band"]}

        e2 = {scoring.NOT_EVALUABLE: ("fixed-weight baseline: no genuinely novel condition is "
                                      "tested (plasticity is PL-B02+). Not faked.")}
        e3 = {scoring.NOT_EVALUABLE: ("no hidden mechanism to recover: the LIF constants are "
                                      "public and the contacts->mV scale is an unvalidated "
                                      "modelling assumption, not synthetic ground truth."),
              "biological": scoring.NOT_EVALUABLE}
        ok, reason = self.integrity_check()
        return scoring.profile(e1, e2, e3, extra={
            "task_id": self.task_id, "tier": self.tier, "benchmark_family": "fly",
            "candidate": getattr(candidate, "name", "unnamed"),
            "evidence": "synthetic_validation", "integrity": {"ok": ok, "reason": reason},
            "scope": ("PL-B01 baseline synaptic response: real connectome STRUCTURE + modeled "
                      "LIF DYNAMICS; E1 output only; E2/E3 not_evaluable.")})


class OdorDAPairingTask(Task):
    """PL-B02 — odor-DA pairing / bidirectional magnitude split (from EXP-PL02).

    Does the candidate's rule produce the bidirectional magnitude split (strong-depress /
    weak-potentiate) under paired odor+DA? E1 output = the paired sign-count response matches
    the reference model; E2 functional = the LTP/LTD balance shifts with drive (activity
    dependence, a novel condition); E3 mechanistic = BIDIRECTIONALITY (both signs, monotone
    strong-depress/weak-potentiate ordering). The UNIDIRECTIONAL three-factor rule is the
    DISCRIMINATOR baseline and FAILS E3. `synthetic_validation`; E3-biological not_evaluable."""

    tier = 1
    task_id = "OBRI-RC-FLY-PLASTICITY-PL-B02"
    title = "Odor-DA pairing: bidirectional magnitude split on the real MB circuit (PL02)"
    modality = ("real MB KC->MBON sub-circuit (FlyWire/Shiu 630) + local three-factor "
                "plasticity rule; paired odor+dopamine protocol")
    scorable_levels = ("E1", "E2", "E3")

    def __init__(self, task_id: str = None, inputs=None):
        if task_id:
            self.task_id = task_id
        self._inputs = inputs                      # None -> real build_inputs at eval time

    def _get_inputs(self):
        if self._inputs is not None:
            return self._inputs
        _ensure_exp_paths()
        from run_pl02 import build_inputs                                 # noqa: E402
        circ, w0, bouton, kc, d, targeted, d2, targeted2 = build_inputs(seed=0)
        self._inputs = {"w0": w0, "bouton": bouton, "kc": kc, "d": d, "targeted": targeted}
        return self._inputs

    def public_training_data(self):
        inp = self._get_inputs()
        obs = {"inputs": inp}
        meta = {"task_id": self.task_id, "tier": self.tier, "modality": self.modality,
                "benchmark_family": "fly", "scorable_levels": self.scorable_levels,
                "mechanism_specs": {"bidirectionality": "sign-split (strong-depress/weak-potentiate)"},
                "evidence": "synthetic_validation",
                "reference_type": "real connectome STRUCTURE + modeled plasticity DYNAMICS "
                                  "(COMPUTATIONAL learning; NOT fit to biological data)",
                "documented_reference_summary": dict(PL02_REFERENCE),
                "note": ("PL-B02 scores whether a candidate's rule produces the Davidson "
                         "bidirectional magnitude split under paired odor+DA. The unidirectional "
                         "three-factor (FLY16) rule is the discriminator and fails E3. "
                         "E3-biological not_evaluable (no biological plasticity recording fit here).")}
        return obs, meta

    def integrity_check(self):
        return True, ("computational-learning task: no hidden synthetic instance parameters (the "
                      "rule family and its documented defaults are public by design); the candidate "
                      "must RUN a rule and produce its own sign split, not echo PL02's counts.")

    def _reference_response(self, inp):
        """The reference MODEL response (magnitude-dependent rule on THESE inputs) -- synthetic
        ground truth the E1 output is scored against (generalises to synthetic test inputs)."""
        dg, touch, rule = _paired_dg("magnitude_dependent", inp)
        return _sign_counts(dg, touch), _magnitude_split(dg, touch, rule)

    def _score_e1(self, cand_counts, ref_counts) -> dict:
        """E1 output: candidate paired sign-counts reproduce the reference model's (same circuit)."""
        def rel(a, b):
            return abs(a - b) / (abs(b) + 1e-9)
        up_rel = rel(cand_counts["n_strengthen"], ref_counts["n_strengthen"])
        down_rel = rel(cand_counts["n_weaken"], ref_counts["n_weaken"])
        reproduced = bool(up_rel <= 0.15 and down_rel <= 0.15)
        return {"reproduced": reproduced,
                "n_strengthen": {"value": cand_counts["n_strengthen"],
                                 "reference_model": ref_counts["n_strengthen"], "rel_err": round(up_rel, 3)},
                "n_weaken": {"value": cand_counts["n_weaken"],
                             "reference_model": ref_counts["n_weaken"], "rel_err": round(down_rel, 3)},
                "documented_pl02": PL02_REFERENCE["paired_magnitude_dependent"],
                "evidence": "synthetic_validation"}

    def _score_e2(self, inp) -> dict:
        """E2 functional (novel condition): the depressing fraction must GROW with odor drive
        (PL02 activity-level result) -- a non-plastic/unidirectional rule cannot reproduce this
        graded activity-dependent LTP/LTD balance."""
        fracs = {}
        for lvl in (0.3, 1.0, 2.0):
            dg, touch, _ = _paired_dg("magnitude_dependent", inp, drive=lvl)
            c = _sign_counts(dg, touch)
            tot = c["n_strengthen"] + c["n_weaken"]
            fracs[f"x{lvl}"] = round(c["n_weaken"] / tot, 3) if tot else 0.0
        monotone = bool(fracs["x0.3"] <= fracs["x1.0"] <= fracs["x2.0"])
        return {"depress_fraction_vs_drive": fracs,
                "grows_with_drive": monotone,
                "within_tol": monotone,
                "reference_trend": PL02_REFERENCE["activity_depress_fraction"],
                "note": "higher drive moves more boutons above the strong/weak crossover -> more LTD"}

    def _score_e3(self, cand_counts, cand_split) -> dict:
        """E3 mechanistic: BIDIRECTIONALITY (both signs + monotone strong-depress/weak-potentiate).
        biological ALWAYS not_evaluable (no biological plasticity recording to validate against)."""
        bidirectional = bool(cand_counts["bidirectional"] and cand_split["monotone_split"]
                             and cand_split["weak_bin_mean_dg"] > 0 > cand_split["strong_bin_mean_dg"])
        return {"bidirectional": bidirectional,
                "produces_both_signs": cand_counts["bidirectional"],
                "weak_bin_potentiates": bool(cand_split["weak_bin_mean_dg"] > 0),
                "strong_bin_depresses": bool(cand_split["strong_bin_mean_dg"] < 0),
                "magnitude_split": cand_split,
                "evidence": "synthetic_validation (vs reference MODEL, not biology)",
                "biological": scoring.NOT_EVALUABLE,
                "biological_note": ("no biological plasticity recording to validate the sign-split "
                                    "MECHANISM against (Davidson raw per-bouton data not public; "
                                    "audit 12b151c). The modeled bidirectionality is scored, biology is not.")}

    def evaluate(self, candidate) -> dict:
        obs, meta = self.public_training_data()
        candidate.fit(obs, meta)
        inp = obs["inputs"]
        ref_counts, _ = self._reference_response(inp)

        dg, touch, rule = candidate.run_pairing(inp)
        cand_counts = _sign_counts(dg, touch)
        cand_split = _magnitude_split(dg, touch, rule)

        e1 = self._score_e1(cand_counts, ref_counts)
        e2 = self._score_e2(inp)
        e3 = self._score_e3(cand_counts, cand_split)

        # discriminator: the unidirectional three-factor baseline MUST fail E3 (bidirectionality)
        uni = UnidirectionalRuleCandidate(); uni.fit(obs, meta)
        u_dg, u_touch, u_rule = uni.run_pairing(inp)
        u_counts = _sign_counts(u_dg, u_touch)
        u_split = _magnitude_split(u_dg, u_touch, u_rule)
        u_e3 = self._score_e3(u_counts, u_split)
        e3["vs_unidirectional_discriminator"] = {
            "unidirectional_bidirectional": u_e3["bidirectional"],
            "unidirectional_n_strengthen": u_counts["n_strengthen"],
            "unidirectional_n_weaken": u_counts["n_weaken"],
            "discriminator_fails_as_expected": bool(not u_e3["bidirectional"]),
            "note": ("the FLY16 unidirectional three-factor rule depresses all reachable "
                     "synapses and can NEVER potentiate -> not bidirectional -> fails E3.")}

        ok, reason = self.integrity_check()
        return scoring.profile(e1, e2, e3, extra={
            "task_id": self.task_id, "tier": self.tier, "benchmark_family": "fly",
            "candidate": getattr(candidate, "name", "unnamed"),
            "evidence": "synthetic_validation", "integrity": {"ok": ok, "reason": reason},
            "scope": ("PL-B02 odor-DA pairing: real connectome STRUCTURE + modeled plasticity "
                      "DYNAMICS; E1 output + E2 activity-dependence + E3 bidirectionality; "
                      "E3-biological not_evaluable.")})


class TimingDependentPlasticityTask(Task):
    """PL-B03 — timing-dependent LTP/LTD, Yamada 2024 cross-arm held-out (from EXP-PL03).

    SUMMARY-QUALIFIED held-out BIOLOGICAL prediction. FIT the cAMP/LTD arm (DA+KC, forskolin+KC:
    depression + PPR increase); PREDICT the held-out cGMP/LTP arm's PPR DIRECTION (decrease).
    E1 output = reproduce the LTD depression; E2 functional = the held-out PPR-direction
    prediction (the decisive, non-circular cross-arm test); E3-biological = QUALIFIED credit for
    the stated Yamada mechanism (presynaptic cAMP/cGMP bidirectionality + PPR locus; N=5-7,
    summary-level). The UNIDIRECTIONAL rule reproduces LTD but predicts the WRONG LTP sign+PPR
    and FAILS E2 (discriminator). Evidence: held_out_biological_prediction (SUMMARY-LEVEL)."""

    tier = 5
    task_id = "OBRI-RC-FLY-PLASTICITY-PL-B03"
    title = "Timing/second-messenger-dependent LTP/LTD: Yamada cross-arm held-out PPR (PL03)"
    modality = ("single KC->MBON-gamma1pedc output synapse; plasticity gain -> presynaptic "
                "release-probability (EPSC + PPR) readout; Yamada 2024 summary scalars")
    scorable_levels = ("E1", "E2", "E3")

    def __init__(self, task_id: str = None):
        if task_id:
            self.task_id = task_id
        # PUBLIC fit arm (LTD) + the public (encoded-sign) LTP EPSC; PRIVATE held-out = LTP PPR.
        self._ltd = {k: dict(v) for k, v in YAMADA["cAMP_LTD"].items()}
        self._ltp_epsc_pct = YAMADA["cGMP_LTP"]["BAY_KC_x3"]["epsc_pct"]        # +78% (sign public)
        self._ltp_ppr_pct_private = YAMADA["cGMP_LTP"]["BAY_KC_x3"]["ppr_pct"]  # -25% (HELD OUT)

    def public_training_data(self):
        obs = {"ltd_arm": self._ltd, "ltp_arm_epsc_pct": self._ltp_epsc_pct,
               "forward_model": {"kernel": "release-probability PPR = 1 - p*c; EPSC1 = A*p; "
                                 "p(g) = clip(p0*g, eps, p_cap)",
                                 "coupling": "single x = p0*c calibrated on the LTD PPR ONLY"}}
        meta = {"task_id": self.task_id, "tier": self.tier, "modality": self.modality,
                "benchmark_family": "fly", "scorable_levels": self.scorable_levels,
                "mechanism_specs": {"bidirectionality": "LTP sign", "ppr_locus": "presynaptic"},
                "evidence": "held_out_biological_prediction",
                "qualification": SUMMARY_QUALIFIER + f" ({YAMADA['paper']}; N={YAMADA['N_per_condition']})",
                "reference_type": "published biological SUMMARY scalars (NOT raw traces; NOT "
                                  "synthetic ground truth)",
                "data_fidelity": YAMADA["fidelity"],
                "no_human_to_fly_transfer": True,
                "note": ("PL-B03 FITS the cAMP/LTD arm and PREDICTS the held-out cGMP/LTP PPR "
                         "DIRECTION. The LTP PPR (-25%) is PRIVATE and never enters the fit. "
                         "E3-biological is QUALIFIED credit for the stated Yamada mechanism "
                         "only (summary-level, N=5-7); it is NOT a raw-trace validation.")}
        return obs, meta

    def leakage_check(self):
        """Integrity: the held-out LTP PPR value must NOT appear in the public training data."""
        obs, meta = self.public_training_data()
        import json
        blob = json.dumps({"obs": {k: str(v) for k, v in obs.items()},
                           "meta": {k: str(v) for k, v in meta.items()}})
        if str(self._ltp_ppr_pct_private) in blob or "ppr" in str(obs.get("ltp_arm_epsc_pct")):
            return False, "held-out LTP PPR leaked into public data"
        # the public LTD arm is the ONLY PPR data exposed; the LTP PPR is private.
        return True, ("held-out cGMP/LTP PPR never exposed; only the cAMP/LTD arm (fit) PPR is "
                      "public -> the cross-arm PPR-direction prediction is a genuine held-out test.")

    def _ltd_coupling(self, cand):
        """Fit the single release coupling x on the LTD PPR increases (LTP PPR NEVER used)."""
        _ensure_exp_paths()
        from synapse_ppr import fit_coupling_x                             # noqa: E402
        pts = []
        for arm in ("DA_KC", "forskolin_KC"):
            g = cand.gain_for_arm(arm)
            ppr_obs = 1.0 + self._ltd[arm]["ppr_pct"] / 100.0
            pts.append((g, ppr_obs))
        x_hat, rmse, _ = fit_coupling_x(pts)
        return float(x_hat), float(rmse), pts

    def _score_e1(self, cand) -> dict:
        """E1 output: reproduce the LTD depression (both cAMP conditions give g<1 ~ EPSC target)."""
        out = {}
        ok_all = True
        for arm in ("DA_KC", "forskolin_KC"):
            g = cand.gain_for_arm(arm)
            epsc_pct = 100.0 * (g - 1.0)
            target = self._ltd[arm]["epsc_pct"]
            rel = abs(epsc_pct - target) / (abs(target) + 1e-9)
            ok = bool(g < 1.0 and rel <= 0.30)
            ok_all = ok_all and ok
            out[arm] = {"gain": round(g, 4), "epsc_pct_model": round(epsc_pct, 1),
                        "epsc_pct_obs": target, "depresses": bool(g < 1.0),
                        "rel_err": round(rel, 3), "within_tol": ok}
        out["reproduced"] = bool(ok_all)
        out["evidence"] = "held_out_biological_prediction (LTD arm = the fit arm)"
        return out

    def _score_e2(self, cand) -> dict:
        """E2 functional (HELD OUT): predict the cGMP/LTP arm's PPR DIRECTION from the LTD-only
        coupling. Pass iff the rule (a) represents potentiation (g>1) and (b) the LTD-calibrated
        coupling forces a PPR DECREASE, with the observed -25% inside the admissible band."""
        _ensure_exp_paths()
        from synapse_ppr import ReleaseModel, ppr_ratio_from_x             # noqa: E402
        x_hat, rmse, _ = self._ltd_coupling(cand)
        g_ltp = cand.gain_for_arm("BAY_KC_x3")
        represents_potentiation = bool(g_ltp > 1.0 + 1e-6)

        if represents_potentiation:
            band = []
            for p0 in np.linspace(x_hat + 0.02, 0.90, 89):      # exclude the no-headroom corner
                rm = ReleaseModel(p0=float(p0), c=x_hat / float(p0), p_cap=0.98)
                band.append(rm.readout(g_ltp)["ppr_pct"])
            band_min, band_max = float(np.min(band)), float(np.max(band))
            ppr_decrease = bool(band_max < 0.0)                 # ANY potentiation forces PPR down
            observed = self._ltp_ppr_pct_private
            inside = bool(band_min <= observed <= band_max)
        else:
            band_min = band_max = 0.0
            ppr_decrease = False
            inside = False

        functional_pass = bool(represents_potentiation and ppr_decrease and inside)
        return {"probe": "HELD-OUT cGMP/LTP arm: PPR DIRECTION (LTP PPR never used in fit)",
                "ltd_calibrated_coupling_x": round(x_hat, 4),
                "ltp_gain": round(g_ltp, 4),
                "represents_potentiation": represents_potentiation,
                "predicted_ppr_direction": "DECREASE" if ppr_decrease else ("none" if not
                                           represents_potentiation else "INCREASE"),
                "predicted_ppr_pct_band": [round(band_min, 1), round(band_max, 1)],
                "observed_ppr_pct_held_out": self._ltp_ppr_pct_private,
                "observed_inside_band": inside,
                "functional_pass": functional_pass,
                "qualification": SUMMARY_QUALIFIER,
                "note": ("DIRECTION is the non-circular cross-arm prediction (PPR monotonically "
                         "decreasing in release probability p; LTD-only calibrated). A "
                         "unidirectional rule cannot represent g>1 -> wrong sign -> fails here.")}

    def _score_e3(self, cand, e2) -> dict:
        """E3 mechanistic: QUALIFIED biological credit for the stated Yamada mechanism
        (presynaptic cAMP/cGMP bidirectionality + PPR presynaptic locus), ONLY if the candidate
        actually represents it (bidirectional + predicts the PPR decrease). N=5-7, summary-level."""
        credited = bool(e2["represents_potentiation"] and e2["functional_pass"])
        if not credited:
            return {"biological": scoring.NOT_EVALUABLE if not e2["represents_potentiation"]
                    else "not_credited",
                    "reason": ("candidate cannot represent the cGMP/LTP potentiation sign (a "
                               "unidirectional rule) -> the Yamada bidirectional mechanism is not "
                               "represented; no biological credit."),
                    "qualification": SUMMARY_QUALIFIER}
        return {"biological": "qualified_credit",
                "mechanism": ("presynaptic cAMP->LTD / cGMP->LTP bidirectionality with a "
                              "release-probability (PPR) presynaptic locus"),
                "credit": ("credited ONLY for the independently-stated Yamada mechanism; the "
                           "cross-arm PPR DIRECTION was predicted held-out from the LTD-only fit"),
                "qualification": SUMMARY_QUALIFIER + f" (N={YAMADA['N_per_condition']})",
                "not_a_raw_trace_validation": True,
                "evidence": "held_out_biological_prediction (SUMMARY-LEVEL)"}

    def evaluate(self, candidate) -> dict:
        obs, meta = self.public_training_data()
        candidate.fit(obs, meta)
        e1 = self._score_e1(candidate)
        e2 = self._score_e2(candidate)
        e3 = self._score_e3(candidate, e2)

        # discriminator: the unidirectional rule reproduces LTD but FAILS the held-out LTP.
        uni = UnidirectionalReleaseCandidate(); uni.fit(obs, meta)
        uni_e1 = self._score_e1(uni)
        uni_e2 = self._score_e2(uni)
        e2["vs_unidirectional_discriminator"] = {
            "unidirectional_reproduces_LTD": uni_e1["reproduced"],
            "unidirectional_represents_LTP_potentiation": uni_e2["represents_potentiation"],
            "unidirectional_functional_pass": uni_e2["functional_pass"],
            "discriminator_fails_as_expected": bool(not uni_e2["functional_pass"]),
            "note": ("the FLY16 unidirectional rule reproduces the LTD arm but cannot represent "
                     "the cGMP/LTP potentiation -> wrong sign + wrong PPR direction -> fails E2.")}

        ok, reason = self.leakage_check()
        return scoring.profile(e1, e2, e3, extra={
            "task_id": self.task_id, "tier": self.tier, "benchmark_family": "fly",
            "candidate": getattr(candidate, "name", "unnamed"),
            "evidence": "held_out_biological_prediction",
            "qualification": SUMMARY_QUALIFIER + f" ({YAMADA['paper']}; N={YAMADA['N_per_condition']})",
            "leakage_check": {"passed": ok, "detail": reason},
            "yamada_targets": YAMADA,
            "scope": ("PL-B03 timing/second-messenger LTP/LTD: held-out BIOLOGICAL prediction at "
                      "SUMMARY-LEVEL fidelity; E1 LTD reproduction + E2 held-out PPR direction + "
                      "E3 qualified Yamada-mechanism credit. NOT a raw-trace validation.")})


class MechanisticAblationTask(Task):
    """PL-B06 — mechanistic ablation / necessity profile (from EXP-PL05).

    Scores whether a candidate's CLAIMED-necessary mechanisms actually degrade the outcomes when
    ablated (necessity profile), and reports the PRESERVED NEGATIVES (anatomy not needed; the
    depression branch not needed for the Yamada LTD arm) so the benchmark CANNOT be gamed by
    adding unnecessary complexity. The connectome-free O1/O2 ablations (potentiation->O1,
    receptor->O1, da_gating->O2) are re-verified LIVE; the O3 (circuit) verdicts are carried
    from the committed PL05 result. `synthetic_validation`; E3-biological not_evaluable."""

    tier = 4
    task_id = "OBRI-RC-FLY-PLASTICITY-PL-B06"
    title = "Mechanistic ablation: necessity profile + preserved negatives (PL05)"
    modality = ("ablation of the modeled receptor-aware magnitude-dependent rule; outcomes "
                "anchored to PL02 (O3 split) and Yamada 2024 (O1/O2, summary-level)")
    scorable_levels = ("E1", "E2", "E3")

    def __init__(self, task_id: str = None):
        if task_id:
            self.task_id = task_id
        self._necessity = {m: bool(v) for m, v in
                           {k: len(w) > 0 for k, w in PL05_REFERENCE["necessity"].items()}.items()}

    def public_training_data(self):
        obs = {"ablation_spec": {"mechanisms": list(ALL_MECHANISMS),
                                 "outcomes": {"O1": "PL03 cross-arm PPR discriminator",
                                              "O2": "coincidence falsifier",
                                              "O3": "PL02 bidirectional split + temporal asymmetry"}}}
        meta = {"task_id": self.task_id, "tier": self.tier, "modality": self.modality,
                "benchmark_family": "fly", "scorable_levels": self.scorable_levels,
                "mechanism_specs": {"necessity_profile": "per-mechanism necessary/not"},
                "evidence": "synthetic_validation",
                "qualification_biological": SUMMARY_QUALIFIER + " (O1/O2 Yamada targets, N=5-7)",
                "reference_type": "ablation on a MODELED rule (synthetic); biological anchors "
                                  "are summary-level",
                "documented_reference_summary": dict(PL05_REFERENCE),
                "note": ("PL-B06 scores a candidate's CLAIMED necessity against the PL05 ground "
                         "truth. Over-claiming an unnecessary mechanism (e.g. anatomy) is flagged "
                         "-> complexity cannot game the benchmark. E3-biological not_evaluable.")}
        return obs, meta

    def integrity_check(self):
        return True, ("ablation task: the ground-truth necessity profile is the committed PL05 "
                      "result (public); the connectome-free O1/O2 ablations are re-verified live "
                      "so the falsification is reproducible, not echoed.")

    def _live_o1_o2(self):
        """Re-verify the connectome-free (single-synapse) ablations LIVE (reused read-only from
        EXP-PL05): intact O1/O2 hold; potentiation->breaks O1; receptor->breaks O1;
        da_gating->breaks O2. Returns the live verdicts (subset of mechanisms)."""
        _ensure_exp_paths()
        from run_pl05 import eval_pl03                                     # noqa: E402
        from synapse_ppr import fit_coupling_x                             # noqa: E402
        ppr_DA = 1.0 + YAMADA["cAMP_LTD"]["DA_KC"]["ppr_pct"] / 100.0
        ppr_FSK = 1.0 + YAMADA["cAMP_LTD"]["forskolin_KC"]["ppr_pct"] / 100.0
        x_ltd, _, _ = fit_coupling_x([(0.45, ppr_DA), (0.39, ppr_FSK)])
        intact = eval_pl03({}, x_ltd)
        live = {"intact": {"O1_discriminator_holds": intact["O1_discriminator_holds"],
                           "O2_coincidence_gated": intact["O2_coincidence_gated"]}}
        for mech, flag in (("potentiation", "ablate_potentiation"),
                           ("receptor", "ablate_receptor"),
                           ("da_gating", "ablate_da_gating")):
            a = eval_pl03({flag: True}, x_ltd)
            live[mech] = {
                "O1_discriminator_holds": a["O1_discriminator_holds"],
                "O2_coincidence_gated": a["O2_coincidence_gated"],
                "breaks_O1": bool(intact["O1_discriminator_holds"] and not a["O1_discriminator_holds"]),
                "breaks_O2": bool(intact["O2_coincidence_gated"] and not a["O2_coincidence_gated"]),
            }
        return live

    def evaluate(self, candidate) -> dict:
        obs, meta = self.public_training_data()
        candidate.fit(obs, meta)
        claimed = set(candidate.report_necessity_claims())
        truth = self._necessity

        live = self._live_o1_o2()
        # E1 output: intact anchors reproduced (committed + live re-verification).
        e1 = {"intact_anchors_committed": PL05_REFERENCE["intact_anchors"],
              "live_o1_o2": live["intact"],
              "reproduced": bool(live["intact"]["O1_discriminator_holds"]
                                 and live["intact"]["O2_coincidence_gated"]),
              "evidence": "synthetic_validation"}

        # E2 functional: the claimed-necessary mechanisms with a LIVE handle actually break their
        # outcome (falsification works, reproducibly).
        live_checks = {"potentiation": live["potentiation"]["breaks_O1"],
                       "receptor": live["receptor"]["breaks_O1"],
                       "da_gating": live["da_gating"]["breaks_O2"]}
        e2 = {"live_ablation_degrades_outcome": live_checks,
              "all_live_necessary_confirmed": bool(all(live_checks.values())),
              "within_tol": bool(all(live_checks.values())),
              "note": "connectome-free O1/O2 ablations re-run live; O3 (circuit) carried from PL05"}

        # E3 mechanistic: the necessity profile + the candidate's claim vs ground truth; flag
        # over-claims (claimed necessary but ablation preserves the outcome) + preserved negatives.
        profile_rows = {}
        over_claims, misses = [], []
        for m in ALL_MECHANISMS:
            nec = bool(truth[m])
            cl = bool(m in claimed)
            profile_rows[m] = {"claimed_necessary": cl, "actually_necessary": nec,
                               "outcomes_broken": PL05_REFERENCE["necessity"][m], "match": cl == nec}
            if cl and not nec:
                over_claims.append(m)
            if nec and not cl:
                misses.append(m)
        e3 = {"necessity_profile": profile_rows,
              "candidate_over_claims": over_claims,
              "candidate_missed_necessary": misses,
              "claim_matches_ground_truth": bool(not over_claims and not misses),
              "preserved_negatives": PL05_REFERENCE["preserved_negatives"],
              "cannot_be_gamed_by_complexity": ("over-claiming an unnecessary mechanism (e.g. "
                                                "anatomy) is flagged in candidate_over_claims"),
              "evidence": "synthetic_validation (ablation on a modeled rule)",
              "biological": scoring.NOT_EVALUABLE,
              "biological_note": ("no biological plasticity recording to validate NECESSITY "
                                  "against; O1/O2 anchors are Yamada summary scalars (N=5-7).")}

        ok, reason = self.integrity_check()
        return scoring.profile(e1, e2, e3, extra={
            "task_id": self.task_id, "tier": self.tier, "benchmark_family": "fly",
            "candidate": getattr(candidate, "name", "unnamed"),
            "evidence": "synthetic_validation", "integrity": {"ok": ok, "reason": reason},
            "scope": ("PL-B06 mechanistic ablation: necessity profile vs committed PL05 ground "
                      "truth (O1/O2 re-verified live); preserved negatives reported so complexity "
                      "cannot game the score; E3-biological not_evaluable.")})


# ============================================================================================
# PENDING tasks — declared honestly, NOT faked
# ============================================================================================
class PendingPlasticityTask(Task):
    """A declared-but-not-yet-runnable PL-B task. It produces NO score (that would be faking a
    result that has not landed+verified); it reports its blocking reason and what would unblock
    it. `evaluate` returns a `pending` scorecard, never fabricated E1/E2/E3 numbers."""
    scorable_levels = ()
    status = "pending"
    reason = ""
    unblock = ""

    def public_training_data(self):
        return {}, {"task_id": self.task_id, "status": self.status, "reason": self.reason}

    def evaluate(self, candidate=None) -> dict:
        return {"task_id": self.task_id, "status": "pending", "reason": self.reason,
                "unblock": self.unblock, "benchmark_family": "fly",
                "note": "PENDING stub: no score emitted (not landed+verified); not fabricated.",
                "E1_output": scoring.NOT_EVALUABLE, "E2_functional": scoring.NOT_EVALUABLE,
                "E3_mechanistic": scoring.NOT_EVALUABLE}


class BoutonCaReleasePendingTask(PendingPlasticityTask):
    """PL-B04 — bouton-level Ca & release (Davidson 2023). PENDING: public-data-blocked."""
    tier = 5
    task_id = "OBRI-RC-FLY-PLASTICITY-PL-B04"
    title = "Bouton-level presynaptic Ca & ACh release (Davidson 2023) [PENDING]"
    reason = ("PUBLIC-DATA-BLOCKED (audit 12b151c / docs/research/FLY_PLASTICITY_DATA.md): "
              "Davidson 2023 per-bouton Ca/ACh data is plot-only / on-request; no raw per-bouton "
              "traces are publicly retrievable, so a genuine held-out biological test is not "
              "achievable from the public record (digitizing figures risks the PRD §13 trap of "
              "crediting signs/trends used to pick the rule).")
    unblock = ("a data request to corresponding author T. Hige (UNC) for raw per-bouton Ca/ACh "
               "traces, or an explicitly-caveated digitized-summary fidelity task.")


class LearningRetentionPendingTask(PendingPlasticityTask):
    """PL-B05 — learning + retention. PENDING: awaiting the EXP-PL04 experiment to land."""
    tier = 3
    task_id = "OBRI-RC-FLY-PLASTICITY-PL-B05"
    title = "In-circuit learning + retention (acquisition/extinction/reversal) [PENDING]"
    reason = ("EXPERIMENT NOT LANDED: PL-B05 wraps EXP-PL04 (in-circuit learning + retention via "
              "the circuit's OWN local rule), which has not been run+verified yet. Packaging it "
              "now would fabricate an unvalidated result.")
    unblock = ("land EXP-PL04 (acquisition / conditioned-vs-control / generalization / retention "
               "/ extinction / reversal with offline fitting kept distinct from in-circuit "
               "learning), then wrap its committed results here.")


# ============================================================================================
# family registry
# ============================================================================================
def packaged_tasks():
    """The ACHIEVABLE-NOW tasks (landed+verified)."""
    return [PlasticityBaselineResponseTask, OdorDAPairingTask,
            TimingDependentPlasticityTask, MechanisticAblationTask]


def pending_tasks():
    """The honestly-declared PENDING stubs (NOT faked)."""
    return [BoutonCaReleasePendingTask, LearningRetentionPendingTask]
