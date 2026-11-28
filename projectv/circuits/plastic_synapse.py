"""Interchangeable LOCAL plasticity rules for the KC->MBON synapses of the MB circuit.

This is a NEW module for OBRI PRD v2.1 / EXP-PL02. It does NOT edit
``mushroom_body.py`` — it consumes an ``MBCircuit`` (read-only, via
``extract_circuit``) and provides a family of INTERCHANGEABLE local learning rules
behind one interface, each a special case of the generic three-factor abstraction

        Delta_w_ij = eta * e_ij(t) * M_ij(t)                              (PRD v2.1 §6)

with synapse-local state only. There is NO global backprop through the network: every
update reads only quantities available at the synapse ij itself — the presynaptic
(KC_i) activity, the local postsynaptic/compartment signal (MBON_j activity and the
compartmental dopamine d_j derived from the REAL DAN->MBON wiring), and traces stored
on the synapse (eligibility, a presynaptic Ca proxy, a DA-receptor modulation factor).

THE FIVE RULES (all behind ``LocalPlasticityRule``):
  (a) FIXED       — no plasticity (eta effectively 0); the PL01-style baseline.
  (b) Hebbian     — Delta_g = eta * (pre_i * post_j); potentiation-only, NOT DA-gated
                    (demonstrates "reward != strengthen-all" is NOT satisfied by Hebb).
  (c) STDP        — timing-dependent; pre-before-post potentiates, post-before-pre
                    depresses (both signs, but set by TIMING, not presynaptic magnitude).
  (d) ThreeFactor — generic eligibility-trace rule gated by a global modulator
                    M = dopamine; depression-only (the EXP-FLY16 unidirectional form),
                    reproduced here as a local-step rule. One sign for a given DA sign.
  (e) MagnitudeDependent — the v2.1 BIOLOGICAL candidate. Three-factor whose SIGN is set
                    per-synapse by a LOCAL presynaptic-response (Ca) proxy: strongly
                    responding boutons DEPRESS, weakly responding boutons POTENTIATE
                    (Davidson 2023), with compartment/receptor-specific modulation hooks
                    (Stahl 2022 / Handler 2019). Soft weight bounds -> bidirectional,
                    bounded, stable. This is the sign-split that (b)-(d) CANNOT produce.

PLASTIC QUANTITY. Following EXP-FLY16 we learn a per-synapse GAIN ``g`` on the baseline
KC->MBON efficacy ``w0`` (naive g = 1). Efficacy is ``w = g * w0``. FLY16 restricted
g in [0,1] (depression only); here g in [g_min, g_max] with g_max > 1 so POTENTIATION
(g > 1) is representable — the concrete difference between the unidirectional rules and
the bidirectional candidate.

SAFEGUARD (§4.4 / §13) — OBSERVATION kept SEPARATE from PLASTICITY. The quantity you
would MEASURE (presynaptic Ca fluorescence, ACh-release proxy) is produced by a separate
``ObservationModel`` and is NEVER auto-equated to a synaptic-strength change. In the
magnitude-dependent rule the Ca proxy sets the *sign* of plasticity but a weight change
still requires the dopamine gate: odor-alone raises Ca yet changes NO weight. A rise in
observed Ca therefore does not imply a change in efficacy.

HONEST SCOPE (§6). PL02 demonstrates COMPUTATIONAL learning with biologically-motivated
LOCAL rules on the real connectome structure. It does NOT fit any rule to biological
data (that is PL03, gated on the data audit) and does NOT establish biological-mechanism
reconstruction. Evidence class = ``synthetic_validation``. All params are documented /
plausible defaults, stated in ``*_params`` and in docs/research/PL02_LOCAL_PLASTICITY.md.
"""
from __future__ import annotations

import abc
from dataclasses import dataclass, field

import numpy as np


# ============================================================================
# Baseline efficacy + per-synapse "bouton strength" (presynaptic-response scale)
# ============================================================================

def _col_normalise(W: np.ndarray) -> np.ndarray:
    """Scale each postsynaptic column so its total input sums to 1 (empty cols -> 0).

    Mirrors ``mushroom_body._col_normalise`` (we do NOT import a private symbol)."""
    W = np.asarray(W, dtype=np.float64)
    s = W.sum(axis=0, keepdims=True)
    s = np.where(s == 0, 1.0, s)
    return W / s


def baseline_gain_weights(W_kc_mbon: np.ndarray):
    """Return (w0, bouton_strength) for the KC->MBON matrix.

    * ``w0`` — column-normalised baseline efficacy (naive), the quantity FLY16 calls
      ``W0``; the plastic gain multiplies this.
    * ``bouton_strength`` — a per-synapse presynaptic-response SCALE in [0,1], derived
      from the RAW contact counts (which span orders of magnitude in the real
      connectome). It stands in for bouton size / release capacity: a KC->MBON contact
      with many synapses is a "strong" bouton. This is a presynaptic structural proxy,
      kept distinct from the (postsynaptic) efficacy gain. Normalised by the global max
      so it is scale-free and reproducible."""
    w0 = _col_normalise(W_kc_mbon)
    raw = np.asarray(W_kc_mbon, dtype=np.float64)
    mx = raw.max()
    bouton = raw / mx if mx > 0 else raw
    return w0, bouton


# ============================================================================
# Parameter blocks (documented / plausible defaults — NOT fit to biology)
# ============================================================================

@dataclass
class PlasticityParams:
    """Shared, documented defaults for the local rules (synthetic_validation)."""
    eta: float = 0.20            # learning rate per plasticity step (cf. FLY16 eta=0.20)
    g_min: float = 0.0           # lower gain bound (fully depressed)
    g_max: float = 2.0           # upper gain bound (>1 => potentiation representable)
    tau_elig: float = 8.0        # eligibility / presynaptic-activity trace decay (steps)
    tau_ca: float = 6.0          # presynaptic Ca-proxy decay (steps)
    ca_gain: float = 1.0         # Ca-proxy drive scale
    # magnitude-dependent sign crossover (Davidson: strong depress / weak potentiate).
    # The crossover theta and softness width are derived at init from the circuit's own
    # bouton-strength distribution (a reference steady-state Ca at ``ca_ref_activity``):
    #   theta = theta_mult * median(reference Ca over nonzero boutons)
    #   width = sign_width_mult * spread(reference Ca)
    # so the LTD/LTP boundary sits at the population's median presynaptic response
    # (documented modelling choice, NOT fit to data). theta_mult=1 => ~half/half split.
    ca_ref_activity: float = 1.0
    theta_mult: float = 1.0
    sign_width_mult: float = 0.8
    # STDP timing params
    stdp_A_plus: float = 0.20
    stdp_A_minus: float = 0.22   # slight LTD dominance (typical)
    tau_plus: float = 6.0
    tau_minus: float = 6.0
    seed: int = 0


# ============================================================================
# Interface
# ============================================================================

class LocalPlasticityRule(abc.ABC):
    """One interchangeable LOCAL learning rule on the KC->MBON gain matrix.

    State is ALL synapse-local: ``g`` (efficacy gain), ``e`` (eligibility / biochemical
    trace), ``ca`` (presynaptic Ca proxy), plus per-pre and per-post timing traces for
    STDP, and a per-compartment DA-receptor modulation vector. One ``step`` consumes
    (pre, post, da) — a KC activity vector, an MBON activity vector, and a compartmental
    dopamine vector — and updates ``g`` using only local quantities. No network backprop.
    """

    name: str = "base"
    da_gated: bool = False       # does a weight change REQUIRE dopamine?
    bidirectional: bool = False  # can it produce BOTH potentiation and depression?

    def __init__(self, w0: np.ndarray, bouton_strength: np.ndarray,
                 params: PlasticityParams | None = None):
        self.w0 = np.asarray(w0, dtype=np.float64)
        self.bouton = np.asarray(bouton_strength, dtype=np.float64)
        self.p = params or PlasticityParams()
        self.shape = self.w0.shape
        self.n_pre, self.n_post = self.shape
        self.rng = np.random.default_rng(self.p.seed)
        # per-compartment DA-receptor modulation hook (Stahl/Handler): default +1
        # (uniform). A compartment set to -1 flips the sign of DA-driven plasticity
        # there (distinct DA receptors -> opposing plasticity). Never auto-set.
        self.receptor_mod = np.ones(self.n_post, dtype=np.float64)
        # reference presynaptic-response peak -> sets the magnitude sign crossover
        self._ref_peak = float(self.bouton.max()) if self.bouton.size else 1.0
        self.reset()

    # ---- state -----------------------------------------------------------
    def reset(self):
        """Reset efficacy to naive (g=1) and clear all synapse-local traces."""
        self.g = np.ones(self.shape, dtype=np.float64)
        self.e = np.zeros(self.shape, dtype=np.float64)          # eligibility trace
        self.ca = np.zeros(self.shape, dtype=np.float64)         # presyn Ca proxy
        self.a_pre = np.zeros(self.n_pre, dtype=np.float64)      # presyn activity trace
        self.x_pre = np.zeros(self.n_pre, dtype=np.float64)      # STDP pre trace
        self.y_post = np.zeros(self.n_post, dtype=np.float64)    # STDP post trace

    def weights(self) -> np.ndarray:
        """Current KC->MBON efficacy = gain * baseline (what the MBON readout uses)."""
        return self.g * self.w0

    def gain(self) -> np.ndarray:
        return self.g

    def state(self) -> dict:
        """Expose synapse-local state (efficacy, presyn activity, eligibility/biochem
        trace, local Ca proxy, DA-receptor modulation)."""
        return {
            "gain": self.g,
            "efficacy": self.weights(),
            "eligibility": self.e,
            "ca_proxy": self.ca,
            "presyn_activity": self.a_pre,
            "receptor_mod": self.receptor_mod,
        }

    def set_receptor_mod(self, mbon_idx, value: float):
        """Compartment/receptor-specific modulation hook (Stahl 2022 / Handler 2019):
        set the DA-plasticity modulation (e.g. -1 to flip sign) on a set of MBON
        compartments. Explicit only — never inferred from activity."""
        self.receptor_mod[np.asarray(mbon_idx, dtype=int)] = float(value)

    # ---- shared trace updates (LOCAL) ------------------------------------
    def _update_traces(self, pre, post, dt):
        p = self.p
        pre = np.asarray(pre, dtype=np.float64)
        post = np.asarray(post, dtype=np.float64)
        # presynaptic activity / eligibility (per-pre), decays slowly -> bridges odor->DA
        self.a_pre += dt * (-self.a_pre / p.tau_elig) + pre
        # presynaptic Ca proxy (per-synapse): driven by presyn activity * bouton strength
        self.ca += dt * (-self.ca / p.tau_ca) + p.ca_gain * np.outer(pre, np.ones(self.n_post)) * self.bouton
        # STDP timing traces
        self.x_pre += dt * (-self.x_pre / p.tau_plus) + pre
        self.y_post += dt * (-self.y_post / p.tau_minus) + post
        return pre, post

    def _bounded(self):
        np.clip(self.g, self.p.g_min, self.p.g_max, out=self.g)

    # ---- the rule --------------------------------------------------------
    @abc.abstractmethod
    def step(self, pre: np.ndarray, post: np.ndarray, da: np.ndarray, dt: float = 1.0):
        """One LOCAL plasticity step. ``da`` is the compartmental dopamine vector
        (per MBON), i.e. the global third-factor M restricted to each compartment."""
        raise NotImplementedError


# ---- (a) FIXED -------------------------------------------------------------
class FixedSynapse(LocalPlasticityRule):
    """No plasticity (PL01-style baseline). Traces still evolve (observable) but g is
    frozen -> isolates everything downstream of the weight change."""
    name = "fixed"
    da_gated = False
    bidirectional = False

    def step(self, pre, post, da, dt=1.0):
        self._update_traces(pre, post, dt)
        # Delta_g = eta * e * M with eta = 0  -> no change.


# ---- (b) Hebbian -----------------------------------------------------------
class HebbianSynapse(LocalPlasticityRule):
    """Potentiation on pre*post coincidence; NOT dopamine-gated. Demonstrates that a
    pure Hebbian rule strengthens whenever pre & post co-fire — it does NOT respect
    'reward != strengthen-all' and cannot depress. Soft upper bound keeps it stable."""
    name = "hebbian"
    da_gated = False
    bidirectional = False

    def step(self, pre, post, da, dt=1.0):
        pre, post = self._update_traces(pre, post, dt)
        e = np.outer(self.a_pre, post)              # eligibility = pre-trace * post
        # soft upper bound -> stability (no runaway); potentiation only.
        dg = self.p.eta * e * (self.p.g_max - self.g)
        self.g += dt * dg
        self._bounded()


# ---- (c) STDP --------------------------------------------------------------
class STDPSynapse(LocalPlasticityRule):
    """Spike-timing-dependent plasticity (online trace form). Pre-before-post ->
    potentiation; post-before-pre -> depression. Produces BOTH signs, but the sign is
    set by relative TIMING, not by presynaptic response magnitude. Not DA-gated."""
    name = "stdp"
    da_gated = False
    bidirectional = True

    def step(self, pre, post, da, dt=1.0):
        pre, post = self._update_traces(pre, post, dt)
        p = self.p
        # LTP: presyn trace present when post fires; LTD: post trace present when pre fires
        ltp = p.stdp_A_plus * np.outer(self.x_pre, post)
        ltd = p.stdp_A_minus * np.outer(pre, self.y_post)
        dg = p.eta * (ltp * (p.g_max - self.g) - ltd * (self.g - p.g_min))
        self.g += dt * dg
        self._bounded()


# ---- (d) generic three-factor (unidirectional, FLY16-style) ----------------
class ThreeFactorSynapse(LocalPlasticityRule):
    """Generic eligibility-trace rule gated by a global modulator M = dopamine:

        Delta_g_ij = -eta * e_ij * d_j * g_ij          (associative DEPRESSION)

    with e_ij = presynaptic eligibility trace a_pre_i and d_j the compartmental DA
    (from the real DAN->MBON wiring). This is the EXP-FLY16 rule expressed as a local
    step: DA-GATED (no DA -> no change) but UNIDIRECTIONAL — every eligible synapse in a
    dopamine-bathed compartment depresses; it can never potentiate. Weight-dependent
    factor g_ij gives a soft floor at 0."""
    name = "three_factor"
    da_gated = True
    bidirectional = False

    def step(self, pre, post, da, dt=1.0):
        pre, post = self._update_traces(pre, post, dt)
        d = np.asarray(da, dtype=np.float64)                 # compartmental DA (per MBON)
        e = self.a_pre                                        # presynaptic eligibility
        M = d * self.receptor_mod                             # global modulator per compartment
        dg = -self.p.eta * np.outer(e, M) * self.g            # depression, soft floor via g
        self.g += dt * dg
        self._bounded()


# ---- (e) magnitude-dependent three-factor (v2.1 BIOLOGICAL candidate) ------
class MagnitudeDependentSynapse(LocalPlasticityRule):
    """Three-factor with MAGNITUDE-DEPENDENT SIGN (Davidson 2023): a LOCAL presynaptic
    response (Ca proxy) decides whether dopamine DEPRESSES or POTENTIATES the synapse.

        s_ij   = tanh((theta - ca_ij) / width)     in (-1, 1)
                   ca_ij HIGH  (strong bouton) -> s<0 -> DEPRESSION
                   ca_ij LOW   (weak   bouton) -> s>0 -> POTENTIATION
        u_ij   = e_ij * d_j * rec_j * s_ij          (the EFFECTIVE signed drive)
        Delta_g_ij = eta * [ u+ * (g_max - g) - u- * (g - g_min) ]     (u+=max(u,0), u-=max(-u,0))

    where e_ij = presynaptic eligibility, d_j = compartmental dopamine, rec_j = the
    compartment/receptor modulation hook (Stahl/Handler; distinct DA receptors can flip
    the sign). The soft bound attaches to the EFFECTIVE sign of the drive u (PL12 fix): a
    net-depressing update self-limits toward g_min and a net-potentiating one toward g_max
    REGARDLESS of rec, so an aversive rec=-1 compartment no longer hard-pins at the clip
    (the pre-fix bracket multiplied rec into s+/-(...) and inverted the bound -- PL11 S3).
    The soft bounds make it BIDIRECTIONAL and bounded in [g_min, g_max] with no runaway;
    the [g_min,g_max] clip is a never-binding safety net. DA-GATED: no dopamine -> no weight
    change, even though the Ca proxy rises on odor alone (observation kept separate from
    plasticity, §4.4).

    The crossover ``theta`` is theta_frac of the reference peak presynaptic response
    (set at init from the bouton-strength distribution) — a documented, scale-free,
    plausible default, NOT fit to biological data."""
    name = "magnitude_dependent"
    da_gated = True
    bidirectional = True

    def __init__(self, w0, bouton_strength, params=None):
        super().__init__(w0, bouton_strength, params)
        p = self.p
        # reference steady-state Ca per synapse at a representative active presyn rate:
        #   ca_ss = ca_gain * tau_ca * a_ref * bouton   (Euler steady state of the proxy)
        nz = self.bouton[self.bouton > 0]
        ref = p.ca_gain * p.tau_ca * p.ca_ref_activity * (nz if nz.size else np.array([1.0]))
        self.theta = p.theta_mult * float(np.median(ref))
        spread = float(np.quantile(ref, 0.75) - np.quantile(ref, 0.25)) if ref.size > 1 else float(np.median(ref))
        self.sign_width = max(1e-9, p.sign_width_mult * spread)

    def local_sign(self) -> np.ndarray:
        """Per-synapse plasticity SIGN from the local presynaptic Ca proxy (in (-1,1))."""
        return np.tanh((self.theta - self.ca) / self.sign_width)

    def step(self, pre, post, da, dt=1.0):
        pre, post = self._update_traces(pre, post, dt)
        d = np.asarray(da, dtype=np.float64)
        s = self.local_sign()                                 # (n_pre, n_post): magnitude split
        M = np.outer(self.a_pre, d * self.receptor_mod)       # eligibility * compartmental DA * receptor sign
        # --- VALENCE-AWARE soft bound (PL12 fix; docs/research/PL12_STABILITY_FIX.md) ----------
        # The EFFECTIVE signed drive per synapse is  u = M * s  (magnitude split s, carried by the
        # eligibility*DA*receptor product M). A net-POTENTIATING drive (u>0) must self-limit toward
        # g_max; a net-DEPRESSING drive (u<0) toward g_min -- for BOTH rec=+1 and rec=-1. We
        # therefore attach the bound factor to the EFFECTIVE sign of the drive, not to the raw
        # s_pos/s_neg split.
        #
        # Previously the bracket  s_pos*(g_max-g) - s_neg*(g-g_min)  was multiplied by M, so a
        # negative receptor sign (aversive, rec=-1) INVERTED the whole bracket: the depression
        # drive then multiplied (g_max-g), which does NOT vanish near g_min -> no effective floor
        # -> aversive compartments HARD-PIN at the [g_min,g_max] clip (PL11 S3 regression). The
        # clip, not the soft bound, was doing the stabilising. This fix makes the soft bound the
        # binding constraint again for aversive too; the clip becomes a never-binding safety net.
        #
        # ONLY the bound-approach is changed. The sign logic, the Davidson magnitude split
        # (local_sign), DA-gating, eligibility and the receptor hook are all UNCHANGED, and the net
        # per-synapse DIRECTION of Delta_g is identical to before. For rec=+1 (and any non-negative
        # effective drive) M>=0 so u_pos==M*s_pos and u_neg==M*s_neg -> bit-for-bit the old form.
        u = M * s
        u_pos = np.clip(u, 0.0, None)                         # net potentiation -> approach g_max
        u_neg = np.clip(-u, 0.0, None)                        # net depression  -> approach g_min
        dg = self.p.eta * (u_pos * (self.p.g_max - self.g) - u_neg * (self.g - self.p.g_min))
        self.g += dt * dg
        self._bounded()


RULES = {
    "fixed": FixedSynapse,
    "hebbian": HebbianSynapse,
    "stdp": STDPSynapse,
    "three_factor": ThreeFactorSynapse,
    "magnitude_dependent": MagnitudeDependentSynapse,
}


def make_rule(name: str, w0, bouton_strength, params: PlasticityParams | None = None):
    """Factory: build one of the five interchangeable rules by name."""
    if name not in RULES:
        raise KeyError(f"unknown rule {name!r}; choose from {sorted(RULES)}")
    return RULES[name](w0, bouton_strength, params)


# ============================================================================
# OBSERVATION model — SEPARATE from plasticity (PRD §4.4 safeguard)
# ============================================================================

@dataclass
class ObservationParams:
    """Indicator / readout params for the observation model (documented defaults)."""
    hill_k: float = 0.5          # half-saturation of the (GCaMP-like) Ca indicator
    hill_n: float = 1.5          # cooperativity
    f_max: float = 1.0           # max dF/F
    noise_sd: float = 0.0        # optional measurement noise (0 = noiseless)
    ach_release_k: float = 0.5   # ACh-release saturation
    seed: int = 0


class ObservationModel:
    """What you would MEASURE — kept strictly separate from the plasticity state.

    * ``ca_fluorescence`` maps the synapse-local Ca PROXY through a saturating indicator
      nonlinearity (+ optional noise) to a dF/F-like signal. This is an OBSERVATION of a
      presynaptic variable; it is NOT the synaptic weight and must never be equated to a
      weight change. (A synapse can show a large Ca signal with zero weight change — see
      ``demonstrate_ca_is_not_weight`` in the PL02 runner.)
    * ``ach_release`` is a presynaptic transmitter-release proxy (Davidson measured ACh
      release separately from Ca) — a saturating function of presyn activity * bouton.
    * ``efficacy_readout`` is the thing that DOES reflect the weight (postsynaptic drive).
      It is offered so the separation Ca-vs-ACh-vs-efficacy is explicit, never implicit.
    """

    def __init__(self, params: ObservationParams | None = None):
        self.p = params or ObservationParams()
        self.rng = np.random.default_rng(self.p.seed)

    def ca_fluorescence(self, rule: LocalPlasticityRule) -> np.ndarray:
        ca = rule.ca
        p = self.p
        f = p.f_max * (ca ** p.hill_n) / (p.hill_k ** p.hill_n + ca ** p.hill_n + 1e-12)
        if p.noise_sd > 0:
            f = f + self.rng.normal(0.0, p.noise_sd, size=f.shape)
        return f

    def ach_release(self, rule: LocalPlasticityRule, pre: np.ndarray) -> np.ndarray:
        drive = np.outer(np.asarray(pre, dtype=np.float64), np.ones(rule.n_post)) * rule.bouton
        return drive / (self.p.ach_release_k + drive)

    def efficacy_readout(self, rule: LocalPlasticityRule, kc: np.ndarray) -> np.ndarray:
        """MBON response under the CURRENT learned efficacy (this DOES reflect weights)."""
        return np.asarray(kc, dtype=np.float64) @ rule.weights()
