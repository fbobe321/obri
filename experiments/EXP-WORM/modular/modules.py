"""EXP-WORM / WP-B — concrete signaling modules.

Three CORE modules reproduce the existing validated ConnectomeNS term-for-term:
  LeakModule           -> Gl, Gl*El
  ChemicalSynapseModule-> gsyn*(exc_in+inh_in), gsyn*(exc_in*Eexc + inh_in*Einh)
  GapJunctionModule    -> ggap*deg_g, ggap*(V@Wg)
Accumulated in this order (leak, chemical, gap) then + Iext, the exponential-Euler step is
BIT-IDENTICAL to ConnectomeNS._exp_step (verified in tests/test_baseline_repro.py).

Two NEW modules (default OFF) demonstrate independent enable/disable WITHOUT disturbing the
baseline (they are never queried when disabled):
  ExtrasynapticModule  -> F2 tonic volume-transmission conductance (stateless)
  AdaptiveStateModule  -> F5 spike-frequency-adaptation-style internal state (stateful w)

RECEPTOR_KINETICS is a declared extension point that is intentionally NOT implemented here:
receptor time-course is the domain of the FROZEN GPU receptor-sign experiment and must not be
duplicated. Enabling it raises, loudly, rather than silently doing nothing.
"""
from __future__ import annotations

import torch

from contracts import (Contribution, ModuleConfig, SignalingKind, SignalingModule,
                       StepContext)
from param_provenance import MODULAR_PARAM_INVENTORY, warn_unprovenanced_enabled


# --------------------------------------------------------------------------- #
# CORE (baseline) modules — must match ConnectomeNS._exp_step exactly.
# --------------------------------------------------------------------------- #
class LeakModule(SignalingModule):
    kind = SignalingKind.LEAK
    baseline_core = True

    def __init__(self, enabled: bool = True):
        super().__init__("leak", enabled)

    def conductance_current(self, ctx: StepContext) -> Contribution:
        p = ctx.core.p
        # scalar floats, exactly as the baseline writes `Gl` and `Gl*El`.
        return Contribution(g=p["Gl"], I=p["Gl"] * p["El"])


class ChemicalSynapseModule(SignalingModule):
    """F1/F4 chemical synapses. Presynaptic sign (GABA->inhibitory) is pre-split into
    core.Wc_exc / core.Wc_inh at load time (the baseline's receptor-SIGN handling)."""

    kind = SignalingKind.CHEMICAL
    baseline_core = True

    def __init__(self, enabled: bool = True):
        super().__init__("chemical", enabled)

    def conductance_current(self, ctx: StepContext) -> Contribution:
        core, p = ctx.core, ctx.core.p
        a = ctx.activation()
        exc_in = a @ core.Wc_exc
        inh_in = a @ core.Wc_inh
        g = p["gsyn"] * (exc_in + inh_in)
        I = p["gsyn"] * (exc_in * p["Eexc"] + inh_in * p["Einh"])
        return Contribution(g=g, I=I)


class GapJunctionModule(SignalingModule):
    """F6 electrical gap junctions (symmetric). g = ggap*deg_g ; I = ggap*(V @ Wg)."""

    kind = SignalingKind.ELECTRICAL
    baseline_core = True

    def __init__(self, enabled: bool = True):
        super().__init__("gap_junction", enabled)

    def conductance_current(self, ctx: StepContext) -> Contribution:
        core, p = ctx.core, ctx.core.p
        g = p["ggap"] * core.deg_g
        I = p["ggap"] * (ctx.V @ core.Wg)
        return Contribution(g=g, I=I)


# --------------------------------------------------------------------------- #
# NEW modules — default OFF; contribute nothing unless explicitly enabled.
# --------------------------------------------------------------------------- #
class ExtrasynapticModule(SignalingModule):
    """F2 extrasynaptic / volume transmission (minimal, [INFERRED] prior, NOT fit).

    A pooled population activation drives a tonic conductance toward a modulatory reversal:
        pool = mean_j a_j          (whole-network scalar per batch)
        g = g_extra * pool  (broadcast to all neurons) ; I = g * E_extra
    Stateless. Purely illustrative of the extrasynaptic *interface*; makes no biological claim.
    """

    kind = SignalingKind.EXTRASYNAPTIC
    baseline_core = False
    #: provenance for every default (ON-9); g_extra/E_extra are [PLACEHOLDER], not fit.
    PARAM_SPECS = MODULAR_PARAM_INVENTORY["modules.py:ExtrasynapticModule"]

    def __init__(self, enabled: bool = False, g_extra: float = 0.02, E_extra: float = 0.0):
        super().__init__("extrasynaptic", enabled)
        self.g_extra = float(g_extra)
        self.E_extra = float(E_extra)
        if self.enabled:
            warn_unprovenanced_enabled(self)  # loud, never silent (ON-9); no-op when OFF

    def conductance_current(self, ctx: StepContext) -> Contribution:
        a = ctx.activation()                      # (B,N)
        pool = a.mean(dim=1, keepdim=True)         # (B,1)
        g = self.g_extra * pool.expand_as(a)       # (B,N)
        I = g * self.E_extra
        return Contribution(g=g, I=I)

    def state_dict(self) -> dict:
        return dict(g_extra=self.g_extra, E_extra=self.E_extra)

    def load_state(self, sd: dict) -> None:
        self.g_extra = float(sd["g_extra"])
        self.E_extra = float(sd["E_extra"])


class AdaptiveStateModule(SignalingModule):
    """F5 internal/adaptive state (spike-frequency-adaptation-style). STATEFUL.

        w_i'    = (a_i - w_i) / tau_w        (slow activity integrator, per neuron)
        g_i     = g_adapt * w_i              (adaptation conductance)
        I_i     = g_adapt * w_i * E_adapt    (hyperpolarizing reversal E_adapt < 0)

    Persistent state `w` (B,N) is serialized via state_dict/load_state. [INFERRED] prior,
    NOT fit to any recording; this establishes the adaptive-state INTERFACE + serialization,
    not a validated adaptation mechanism.
    """

    kind = SignalingKind.INTRINSIC_ADAPTIVE
    baseline_core = False
    #: provenance for every default (ON-9). E_adapt=-30.0 is [PLACEHOLDER] AND silently
    #: convention-coupled to the core's ±30 reversal scale (frozen arm uses ±1) — the exact
    #: cross-arm nonuniformity WP-A flagged; recorded here so a future config cannot inherit
    #: it blindly.
    PARAM_SPECS = MODULAR_PARAM_INVENTORY["modules.py:AdaptiveStateModule"]

    def __init__(self, enabled: bool = False, g_adapt: float = 0.05,
                 E_adapt: float = -30.0, tau_w: float = 5.0):
        super().__init__("adaptive_state", enabled)
        self.g_adapt = float(g_adapt)
        self.E_adapt = float(E_adapt)
        self.tau_w = float(tau_w)
        self.w = None  # (B,N), set by reset()
        if self.enabled:
            warn_unprovenanced_enabled(self)  # loud, never silent (ON-9); no-op when OFF

    def reset(self, core) -> None:
        self.w = torch.zeros(core.B, core.N, device=core.device, dtype=core.dtype)

    def _ensure(self, ctx: StepContext) -> torch.Tensor:
        if self.w is None:
            self.reset(ctx.core)
        return self.w

    def conductance_current(self, ctx: StepContext) -> Contribution:
        w = self._ensure(ctx)
        g = self.g_adapt * w
        I = g * self.E_adapt
        return Contribution(g=g, I=I)

    def post_step(self, ctx: StepContext, V_next: torch.Tensor) -> None:
        w = self._ensure(ctx)
        a = ctx.activation()                               # activation of pre-step V
        self.w = w + ctx.dt * (a - w) / self.tau_w

    def state_dict(self) -> dict:
        return dict(g_adapt=self.g_adapt, E_adapt=self.E_adapt, tau_w=self.tau_w,
                    w=None if self.w is None else self.w.detach().cpu())

    def load_state(self, sd: dict) -> None:
        self.g_adapt = float(sd["g_adapt"])
        self.E_adapt = float(sd["E_adapt"])
        self.tau_w = float(sd["tau_w"])
        self.w = None if sd["w"] is None else sd["w"].clone()


# --------------------------------------------------------------------------- #
# Registry: config field -> module factory. Order = accumulation order.
# CORE modules first (leak, chemical, gap) so the baseline sum matches _exp_step.
# --------------------------------------------------------------------------- #
def _receptor_not_implemented(enabled: bool):
    if enabled:
        raise NotImplementedError(
            "receptor_kinetics is a declared extension point, intentionally NOT implemented "
            "in WP-B: receptor time-course belongs to the FROZEN GPU receptor-sign experiment "
            "and must not be duplicated. (Receptor SIGN is already carried by the chemical "
            "module.) Implement in a dedicated module before enabling.")
    return None


#: (config_attr, factory) in strict accumulation order.
MODULE_REGISTRY = [
    ("leak", lambda en: LeakModule(enabled=en)),
    ("chemical", lambda en: ChemicalSynapseModule(enabled=en)),
    ("gap_junction", lambda en: GapJunctionModule(enabled=en)),
    ("receptor_kinetics", _receptor_not_implemented),   # reserved; raises if enabled
    ("extrasynaptic", lambda en: ExtrasynapticModule(enabled=en)),
    ("adaptive_state", lambda en: AdaptiveStateModule(enabled=en)),
]


def build_modules(config: ModuleConfig):
    """Instantiate the enabled-flag-driven module list, in accumulation order.

    Every registry entry is instantiated (so its `enabled` flag reflects the config); the
    integrator queries only enabled ones. Reserved/unimplemented entries that are disabled
    are skipped entirely; enabling one raises loudly.
    """
    flags = config.enabled_fields()
    modules = []
    for attr, factory in MODULE_REGISTRY:
        enabled = bool(flags[attr])
        m = factory(enabled)
        if m is None:
            continue  # reserved, not enabled
        modules.append(m)
    return modules
