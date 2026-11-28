"""WP-F — synthetic KNOWN-ANSWER "nervous-system" generator (F1/F2 ground truth).

We plant a ground-truth mechanism set (L1 structure) + L2 parameters, generate synthetic
"observations" from a biology-SHAPED forward model, and ask the WP-E engine to recover which
mechanisms are present + their parameters FROM THE OBSERVATIONS ALONE. Because we planted the
answer, recovery is checkable.

                    ┌──────────────────────────── HONESTY (binding) ───────────────────────────┐
                    │ This is a SYNTHETIC generator — not the worm and not the torch modular sim │
                    │ (torch is absent on this CPU box). It is biology-SHAPED: mechanism families │
                    │ map 1:1 to the WP-D L1 toggles; each L2 dim enters with the role the schema  │
                    │ ascribes to it. Recovering a planted parameter here is SYNTHETIC RECOVERY —  │
                    │ it does NOT establish biological parameter recovery, identifiability of the  │
                    │ real circuit, or reconstruction. Every result is labelled SYNTHETIC-ONLY.    │
                    └──────────────────────────────────────────────────────────────────────────────┘

Forward model (pure numpy, CPU, torch-free, deterministic)
----------------------------------------------------------
Each mechanism family contributes FEATURES (gated by its L1 toggle). A fixed, well-conditioned,
TALL mixing matrix B (D_obs = S·N rows >> D_feat columns) maps the feature vector to observations
through a mild output nonlinearity:

    obs = out_nl( gain · (B · feature(structure, sign_policy, params) + b0) )

Because B is tall and well-conditioned and the nonlinearity is mild, the inverse problem is
OVERDETERMINED and (for the F1 truths) IDENTIFIABLE and smooth — so recovery is a meaningful target
and a competent optimizer can climb to it, while the optimum is a small target in 8–13 dims so random
search needs luck. Mechanism GATING makes structure matter (a feature block is zero unless its toggle
is ON). The exc/inh conductances enter only through the chemical block, which is the knob we use to
build the F2 degeneracies:

  * conductance ridge  — `tie_exc_inh` collapses the chemical block to (gsyn_exc − gsyn_inh) only, so
                         the two conductances are non-identifiable unless a driving-force probe
                         (`reversal_weight` > 0, distinct Eexc/Einh coefficients) separates them.
  * unobservable mech. — the adaptation kinetic features are scaled by g_adapt, so at g_adapt≈0 the
                         mechanism (presence + kinetics) leaves no trace.

pooling_regime / baseline-metric are real-data EVALUATION-regime axes with no synthetic ground truth,
so they do not enter the forward model (reported as "no synthetic analog — not scored").
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional, Tuple

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from lineage import Candidate                       # noqa: E402
from space import SearchSpace, load_search_space    # noqa: E402

# the continuous L2 dims and the (lo, hi) the schema gives them — the recovery target set.
# Membrane capacitance C is excluded: it has no effect here (a pure steady-state gain, unobservable).
CONT_DIMS: Dict[str, Tuple[float, float]] = {
    "Gl": (0.05, 0.5), "Vth": (-0.3, 0.3), "kw": (0.05, 0.5),
    "Eexc": (1.0, 30.0), "Einh": (-70.0, -1.0),
    "gsyn_exc": (0.0, 1.5), "gsyn_inh": (0.0, 1.5),
    "ggap": (0.0, 1.0),
    "g_extra": (0.0, 0.1), "E_extra": (-30.0, 30.0),
    "g_adapt": (0.0, 0.2), "E_adapt": (-30.0, 0.0), "tau_w": (1.0, 50.0),
}
DIM_TOGGLE: Dict[str, Optional[str]] = {
    "ggap": "gap_junction", "g_extra": "extrasynaptic", "E_extra": "extrasynaptic",
    "g_adapt": "adaptive_state", "E_adapt": "adaptive_state", "tau_w": "adaptive_state",
}
# fixed feature-vector layout (length D_FEAT). Inactive-family slots are zero (gating).
FEATURE_NAMES = (
    "chem_net", "chem_net_sq", "chem_prod",          # chemical block (sign/weight-policy scaled)
    "rev_exc", "rev_inh",                            # driving-force block (reversal_weight scaled)
    "Gl", "Vth", "kw",                              # core
    "gap_lin", "gap_sq",                            # gap block (gated)
    "extra_g", "extra_E",                          # extrasynaptic block (gated)
    "adapt_g", "adapt_tau", "adapt_E",             # adaptation block (gated; kinetics scaled by strength)
    "bias",
)
D_FEAT = len(FEATURE_NAMES)

# Each categorical leaves a DISTINCT, individually-identifiable functional signature. (The earlier
# model used a single scalar product chem = sp*wt*thr, which made sign_policy, weight_transform and
# cengen_threshold MUTUALLY NON-IDENTIFIABLE — different combinations with the same product fit
# equally well, so maximizing the objective could not recover the planted categoricals and the
# continuous params absorbed the mismatch. That is why the WP-F NO-GO reported sign_ok=False and
# why score and param-recovery were misaligned.)
#   * sign_policy       -> per-policy EXC/INH balance (ae, ai): distinct ratios, so with gse and gsi
#                          both present the policy is identifiable (CeNGEN kept symmetric so the F2
#                          ridge's (gse-gsi) degeneracy is preserved exactly).
#   * weight_transform  -> distinct LINEAR vs QUADRATIC count-map weights (wl, wq): identifiable via
#                          the linear/quadratic ratio, not a uniform gain.
#   * cengen_threshold  -> scales the exc*inh CROSS term only: identifiable via that term.
SP_EXC = {"ReceptorGroundedSign(CeNGENxFenyves)": 1.0,
          "ReceptorGroundedSign+FlyStyleNTFallback(explicit)": 1.0,
          "presynaptic-NT(baseline control)": 0.65}
SP_INH = {"ReceptorGroundedSign(CeNGENxFenyves)": 1.0,
          "ReceptorGroundedSign+FlyStyleNTFallback(explicit)": 0.55,
          "presynaptic-NT(baseline control)": 1.0}
WT_LIN = {"linear-count(baseline)": 1.0, "tanh-scaled(BAAIWorm-style)": 0.85, "log-count": 0.70}
WT_QUAD = {"linear-count(baseline)": 1.0, "tanh-scaled(BAAIWorm-style)": 1.25, "log-count": 1.50}


def _norm(v: float, lo: float, hi: float) -> float:
    return (float(v) - lo) / (hi - lo)


# --------------------------------------------------------------------------- #
# a fixed synthetic circuit instance + a planted ground truth
# --------------------------------------------------------------------------- #
@dataclass
class SyntheticInstance:
    name: str
    N: int
    S: int
    B: np.ndarray                       # (S*N, D_FEAT) fixed, well-conditioned, tall mixing matrix
    b0: np.ndarray                      # (S*N,) fixed offset
    truth: Candidate
    required_mechanisms: Tuple[str, ...]
    obs_clean: np.ndarray = field(default=None)
    noise_sd: float = 0.0
    obs: np.ndarray = field(default=None)
    splits: Dict[str, np.ndarray] = field(default_factory=dict)   # stimulus-index splits
    space: SearchSpace = None
    reversal_weight: float = 0.0        # driving-force feature weight; 0 => exc/inh not separable
    tie_exc_inh: bool = False           # ridge mode: chemical block uses (gse-gsi) only
    gain: float = 0.9                   # output-nonlinearity gain (mild => near-identifiable)
    degenerate_note: str = ""

    # ---- forward model ---------------------------------------------------- #
    def _full_params(self, cand: Candidate) -> Dict[str, Any]:
        vals: Dict[str, Any] = {}
        for p in self.space.searchable_l2_params():
            vals[p.name] = p.default
        for ax in self.space.control_axes():
            vals[ax.name] = ax.default
        vals.update(cand.params)
        vals["sign_policy"] = cand.sign_policy
        return vals

    def _features(self, cand: Candidate) -> np.ndarray:
        p = self._full_params(cand)
        st = cand.structure
        f = np.zeros(D_FEAT)

        gse = _norm(p["gsyn_exc"], 0.0, 1.5)
        gsi = _norm(p["gsyn_inh"], 0.0, 1.5)
        ae = SP_EXC.get(cand.sign_policy, 0.65)                     # sign_policy exc/inh balance
        ai = SP_INH.get(cand.sign_policy, 1.0)
        wl = WT_LIN.get(p.get("weight_transform"), 1.0)            # weight_transform linear weight
        wq = WT_QUAD.get(p.get("weight_transform"), 1.0)          # weight_transform quadratic weight
        thr = 0.7 + 0.1 * float(p.get("cengen_threshold", 4))      # ordinal 1..4 -> 0.8..1.1 (cross term)
        if self.tie_exc_inh:
            net = ae * gse - ai * gsi                               # CeNGEN symmetric => (gse-gsi) ridge
            f[0] = wl * net
            f[1] = wq * net * net
            f[2] = 0.0
        else:
            e = ae * gse
            i = ai * gsi
            f[0] = wl * (e + i)
            f[1] = wq * (e * e + i * i)
            f[2] = thr * (e * i)
        # driving-force block (separates exc/inh when reversal_weight>0; distinct Eexc/Einh coeffs)
        f[3] = self.reversal_weight * gse * _norm(p["Eexc"], 1.0, 30.0)
        f[4] = self.reversal_weight * gsi * _norm(p["Einh"], -70.0, -1.0)
        # core
        f[5] = _norm(p["Gl"], 0.05, 0.5)
        f[6] = _norm(p["Vth"], -0.3, 0.3)
        f[7] = _norm(p["kw"], 0.05, 0.5)
        # gap (gated)
        if st.get("gap_junction", False):
            g = _norm(p["ggap"], 0.0, 1.0)
            f[8] = g; f[9] = g * g
        # extrasynaptic (gated), pooled by diffusion_model
        if st.get("extrasynaptic", False):
            pool = {"short-range": 0.85, "mid-range": 1.0, "long-range": 1.15}.get(
                p.get("diffusion_model", "mid-range"), 1.0)
            f[10] = pool * _norm(p["g_extra"], 0.0, 0.1)
            f[11] = pool * _norm(p["E_extra"], -30.0, 30.0)
        # adaptation (gated); kinetics scaled by strength => invisible at g_adapt≈0
        if st.get("adaptive_state", False):
            gad = _norm(p["g_adapt"], 0.0, 0.2)
            f[12] = gad
            f[13] = gad * _norm(p["tau_w"], 1.0, 50.0)
            f[14] = gad * _norm(p["E_adapt"], -30.0, 0.0)
        f[15] = 1.0
        # cell-class split: a small global identifiable modifier
        if p.get("cell_class_split", "uniform(1 set)").startswith("coarse"):
            f = f * 1.12
        return f

    def forward(self, cand: Candidate) -> np.ndarray:
        f = self._features(cand)
        z = self.gain * (self.B @ f + self.b0)
        if self._full_params(cand).get("observation_model") == "calibrated-GCaMP-forward-model":
            y = np.tanh(z); y = y / (1.0 + 0.5 * np.abs(y))        # saturating GCaMP forward model
        else:
            y = np.tanh(z)                                         # raw dF/F
        return y

    # ---- objectives (train / val / test on DISJOINT stimulus splits) ------ #
    def _masked_mse(self, obs_cand: np.ndarray, which: str) -> float:
        cols = self.splits[which]
        O = self.obs.reshape(self.S, self.N)
        C = obs_cand.reshape(self.S, self.N)
        d = C[cols] - O[cols]
        return float(np.mean(d * d))

    def objective(self, which: str = "train") -> Callable[[Candidate], float]:
        """MAXIMIZING objective: -MSE on the given split (max = 0 at a perfect fit)."""
        def obj(cand: Candidate) -> float:
            return -self._masked_mse(self.forward(cand), which)
        return obj

    def with_perturbation(self, reversal_weight: float, name_suffix: str) -> "SyntheticInstance":
        """Copy observing the SAME planted truth under a driving-force probe of the given strength."""
        import copy
        inst = copy.copy(self)
        inst.name = f"{self.name}+{name_suffix}"
        inst.reversal_weight = reversal_weight
        inst.obs_clean = inst.forward(self.truth)
        inst.obs = inst.obs_clean
        return inst


# --------------------------------------------------------------------------- #
# builders
# --------------------------------------------------------------------------- #
def _mixing_matrix(rng: np.random.Generator, d_obs: int) -> Tuple[np.ndarray, np.ndarray]:
    B = rng.normal(0.0, 1.0, size=(d_obs, D_FEAT))
    B /= np.linalg.norm(B, axis=0, keepdims=True)      # column-normalize => well-conditioned
    b0 = rng.normal(0.0, 0.3, size=d_obs)
    return B, b0


def _splits(rng: np.random.Generator, S: int, frac=(0.5, 0.25, 0.25)) -> Dict[str, np.ndarray]:
    idx = rng.permutation(S)
    a = int(round(frac[0] * S)); b = a + int(round(frac[1] * S))
    return {"train": np.sort(idx[:a]), "val": np.sort(idx[a:b]), "test": np.sort(idx[b:])}


def make_instance(name: str, *, structure: Dict[str, bool], sign_policy: str,
                  cont: Dict[str, float], cat: Optional[Dict[str, Any]] = None,
                  N: int = 10, S: int = 40, seed: int = 0, noise_sd: float = 0.0,
                  space: Optional[SearchSpace] = None, tie_exc_inh: bool = False,
                  reversal_weight: float = 0.0, gain: float = 0.9,
                  degenerate_note: str = "") -> SyntheticInstance:
    """Plant a ground truth (structure + params) and generate its observations."""
    space = space or load_search_space()
    rng = np.random.default_rng(seed)
    B, b0 = _mixing_matrix(rng, N * S)

    from candidates import active_families
    fams = active_families(structure)
    params = dict(cat or {})
    for nm, v in cont.items():
        tog = DIM_TOGGLE.get(nm)
        if tog is None or structure.get(tog, False):
            params[nm] = v
    truth = Candidate(structure=dict(structure), sign_policy=sign_policy, params=params,
                      active_families=fams, seed=seed, origin="planted_truth")
    strength_of = {"gap_junction": "ggap", "extrasynaptic": "g_extra", "adaptive_state": "g_adapt"}
    required = tuple(t for t in ("gap_junction", "extrasynaptic", "adaptive_state")
                     if structure.get(t, False) and abs(float(cont.get(strength_of[t], 0.0))) > 1e-6)

    inst = SyntheticInstance(name=name, N=N, S=S, B=B, b0=b0, truth=truth,
                             required_mechanisms=required, noise_sd=noise_sd,
                             splits=_splits(rng, S), space=space, reversal_weight=reversal_weight,
                             tie_exc_inh=tie_exc_inh, gain=gain, degenerate_note=degenerate_note)
    inst.obs_clean = inst.forward(truth)
    noise = rng.normal(0.0, noise_sd, size=inst.obs_clean.shape) if noise_sd > 0 else 0.0
    inst.obs = inst.obs_clean + noise
    return inst


def default_truths() -> List[Dict[str, Any]]:
    """A panel of planted ground truths spanning mechanism sets (F1). reversal_weight=0.6 so the
    reversal potentials are identifiable in the F1 truths (distinct from the F2 ridge, rw=0)."""
    base = dict(structure={"leak": True, "chemical": True, "gap_junction": True,
                           "receptor_kinetics": False, "extrasynaptic": False,
                           "adaptive_state": False},
                sign_policy="ReceptorGroundedSign(CeNGENxFenyves)",
                cont=dict(Gl=0.30, Vth=0.10, kw=0.20, Eexc=22.0, Einh=-45.0,
                          gsyn_exc=0.95, gsyn_inh=0.40, ggap=0.55),
                cat={"weight_transform": "log-count", "cell_class_split": "uniform(1 set)",
                     "observation_model": "raw-dF/F(baseline)"})
    t2 = {"structure": {**base["structure"], "gap_junction": False},
          "sign_policy": "presynaptic-NT(baseline control)",
          "cont": dict(Gl=0.12, Vth=-0.05, kw=0.40, Eexc=10.0, Einh=-20.0,
                       gsyn_exc=0.50, gsyn_inh=0.90),
          "cat": {"weight_transform": "linear-count(baseline)",
                  "cell_class_split": "coarse(B-type/D-type/command/regenerative-minority)",
                  "observation_model": "calibrated-GCaMP-forward-model"}}
    t3 = {"structure": {**base["structure"], "gap_junction": True,
                        "extrasynaptic": True, "adaptive_state": True},
          "sign_policy": "ReceptorGroundedSign(CeNGENxFenyves)",
          "cont": dict(Gl=0.25, Vth=0.00, kw=0.30, Eexc=28.0, Einh=-60.0,
                       gsyn_exc=0.70, gsyn_inh=0.60, ggap=0.35,
                       g_extra=0.07, E_extra=15.0, g_adapt=0.12, E_adapt=-20.0, tau_w=30.0),
          "cat": {"weight_transform": "tanh-scaled(BAAIWorm-style)",
                  "cell_class_split": "uniform(1 set)",
                  "observation_model": "raw-dF/F(baseline)"}}
    # T4: HIGH-DIMENSIONAL / conditional — every optional family ON (M1-M6 all active => the full
    # 13 continuous L2 dims) with non-default categoricals across every identifiable axis. This is
    # the regime adaptive search EXISTS for: an exhaustive grid over all 13 active dims is INFEASIBLE
    # (5**13 ~ 1.2e9 evals >> any budget), so grid cannot run without an oracle that pins most dims
    # at the truth. The engine must beat random AND a budget-matched alternative here.
    t4 = {"structure": {"leak": True, "chemical": True, "gap_junction": True,
                        "receptor_kinetics": False, "extrasynaptic": True, "adaptive_state": True},
          "sign_policy": "ReceptorGroundedSign+FlyStyleNTFallback(explicit)",
          "cont": dict(Gl=0.40, Vth=-0.12, kw=0.15, Eexc=12.0, Einh=-52.0,
                       gsyn_exc=1.15, gsyn_inh=0.85, ggap=0.70,
                       g_extra=0.04, E_extra=-18.0, g_adapt=0.16, E_adapt=-8.0, tau_w=42.0),
          "cat": {"weight_transform": "tanh-scaled(BAAIWorm-style)",
                  "cell_class_split": "coarse(B-type/D-type/command/regenerative-minority)",
                  "observation_model": "calibrated-GCaMP-forward-model",
                  "diffusion_model": "long-range", "cengen_threshold": 2}}
    common = dict(reversal_weight=0.6)
    return [{"name": "T1_gap_on", **base, **common},
            {"name": "T2_gap_off", **t2, **common},
            {"name": "T3_full", **t3, **common},
            {"name": "T4_highdim", **t4, **common}]


#: Truths where an exhaustive grid over all active continuous dims is INFEASIBLE (adaptive search's
#: home turf). Detected by name so the benchmark reports grid-infeasibility + a budget-matched gate.
HIGHDIM_TRUTHS = ("T4_highdim",)
GRID_LEVELS_PER_DIM = 5   # the per-dim resolution an honest exhaustive grid would need


# --------------------------------------------------------------------------- #
# F2 degenerate / non-identifiable instances
# --------------------------------------------------------------------------- #
def make_ridge_instance(seed: int = 3, space: Optional[SearchSpace] = None) -> SyntheticInstance:
    """CONDUCTANCE RIDGE: the chemical block uses (gsyn_exc − gsyn_inh) only and there is no
    driving-force probe (reversal_weight=0), so gsyn_exc and gsyn_inh are individually
    NON-IDENTIFIABLE — only their difference is determined. A probe (with_perturbation) breaks it."""
    st = {"leak": True, "chemical": True, "gap_junction": False, "receptor_kinetics": False,
          "extrasynaptic": False, "adaptive_state": False}
    return make_instance(
        "D1_conductance_ridge", structure=st, sign_policy="ReceptorGroundedSign(CeNGENxFenyves)",
        cont=dict(Gl=0.20, Vth=0.0, kw=0.25, Eexc=28.0, Einh=-56.0, gsyn_exc=0.75, gsyn_inh=0.45),
        cat={"weight_transform": "linear-count(baseline)", "cell_class_split": "uniform(1 set)",
             "observation_model": "raw-dF/F(baseline)"},
        seed=seed, tie_exc_inh=True, reversal_weight=0.0, space=space,
        degenerate_note="gsyn_exc, gsyn_inh individually undetermined; only their difference is.")


def make_unobservable_instance(seed: int = 4, space: Optional[SearchSpace] = None
                               ) -> SyntheticInstance:
    """UNOBSERVABLE MECHANISM: adaptive_state planted ON but at ZERO strength (g_adapt=0), so its
    presence AND its kinetic params (E_adapt, tau_w) leave no trace — presence is non-identifiable
    and the kinetics are completely undetermined."""
    st = {"leak": True, "chemical": True, "gap_junction": True, "receptor_kinetics": False,
          "extrasynaptic": False, "adaptive_state": True}
    return make_instance(
        "D2_unobservable_adaptation", structure=st,
        sign_policy="ReceptorGroundedSign(CeNGENxFenyves)",
        cont=dict(Gl=0.22, Vth=0.05, kw=0.30, Eexc=20.0, Einh=-40.0,
                  gsyn_exc=0.80, gsyn_inh=0.50, ggap=0.40,
                  g_adapt=0.0, E_adapt=-15.0, tau_w=25.0),
        cat={"weight_transform": "log-count", "cell_class_split": "uniform(1 set)",
             "observation_model": "raw-dF/F(baseline)"},
        seed=seed, reversal_weight=0.6, space=space,
        degenerate_note="adaptive_state ON at zero strength: presence + E_adapt/tau_w undetermined.")
