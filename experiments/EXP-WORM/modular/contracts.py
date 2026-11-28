"""EXP-WORM / WP-B Modular Simulator Architecture — CONTRACTS.

This module defines the thin, explicit interfaces that let each biological mechanism
be enabled / disabled / tested independently, WITHOUT rewriting the validated digital-worm
foundation (`experiments/EXP-WORM/closedloop/`). Nothing here runs biology; it only fixes
the shapes and the composition rule.

Design rule (from OBRI_PRD_BIOFIDELITY, B0-B7): a module must not silently change other
mechanisms, capacity, dataset, or eval rules. Here that is enforced structurally:

  * The membrane integrator is a single exponential-Euler step driven by a TOTAL
    conductance `g` and a TOTAL input current `I`. Every signaling mechanism is a module
    that ADDITIVELY contributes (g_k, I_k). The core dynamics
        V_next = Veff + (V - Veff) * exp(-(g/C) dt),   Veff = I / (g + eps)
    are mechanism-agnostic.
  * A disabled module contributes nothing (it is simply absent from the accumulation),
    so turning everything new OFF reproduces the baseline conductance/current sum
    term-for-term, in the same order -> bit-identical with the existing ConnectomeNS.

Contracts defined:
  NeuronStateContract   — what a neuron-state object must expose (V, N, names, activations).
  Contribution          — a module's (conductance, current) pair, each (B,N) or None.
  StepContext           — read-only view handed to a module at each step.
  SignalingKind         — chemical / electrical / intrinsic / extrasynaptic / leak taxonomy.
  SignalingModule       — ABC every mechanism implements.
  ModuleConfig          — the enable/disable control surface (+ baseline()/factorial()).
  MotorReadoutPort,
  SensoryInputPort      — neural<->body I/O contracts.
"""
from __future__ import annotations

import enum
from dataclasses import dataclass, field, replace
from typing import Dict, List, Optional, Protocol, runtime_checkable

import torch


# --------------------------------------------------------------------------- #
# Neuron-state contract
# --------------------------------------------------------------------------- #
@runtime_checkable
class NeuronStateContract(Protocol):
    """The common neuron-state surface. The validated `ConnectomeNS` already satisfies
    this; `ModularNS` delegates to it, so either can drop into the body bridges unchanged.

      V           : (B, N) membrane state tensor (normalized units, rest ~ 0)
      N           : int, number of neurons
      B           : int, batch size
      names       : list[str], row/col order of the connectome
      name_index  : dict[str, int]
    """

    V: torch.Tensor
    N: int
    B: int
    names: List[str]
    name_index: Dict[str, int]

    def activations(self, V: Optional[torch.Tensor] = None) -> torch.Tensor:
        """Graded output in [0,1], shape (B, N)."""
        ...

    def index(self, names: List[str]) -> List[int]:
        """Row indices for neuron names (unknown names dropped)."""
        ...


# --------------------------------------------------------------------------- #
# Signaling contract (synapse / channel state contribution)
# --------------------------------------------------------------------------- #
class SignalingKind(enum.Enum):
    LEAK = "leak"                       # passive membrane (core; always on)
    CHEMICAL = "chemical"               # F1/F4 chemical synapses (sign-split)
    ELECTRICAL = "electrical"           # F6 gap junctions
    RECEPTOR_KINETICS = "receptor"      # F1 receptor time-course (new)
    EXTRASYNAPTIC = "extrasynaptic"     # F2 volume transmission / neuropeptide (new)
    INTRINSIC_ADAPTIVE = "adaptive"     # F5 adaptation / internal state (new)


@dataclass
class Contribution:
    """A module's additive contribution to the membrane ODE for this step.

    g : (B,N) conductance added to the total conductance, or None (= 0).
    I : (B,N) current   added to the total input current, or None (= 0).

    Sign convention matches the exponential-Euler conductance form
        C dV/dt = I_total - g_total * V
    i.e. a conductance to reversal E contributes g=g0, I=g0*E.
    """

    g: Optional[torch.Tensor] = None
    I: Optional[torch.Tensor] = None


@dataclass
class StepContext:
    """Read-only per-step view passed to every module. `core` is the validated
    ConnectomeNS instance (holds Wc_exc, Wc_inh, Wg, deg_g, params p)."""

    core: object            # ConnectomeNS
    V: torch.Tensor         # (B,N) membrane state at the start of the step
    Iext: torch.Tensor      # (B,N) external/sensory current (the input port)
    dt: float
    t: float
    step_count: int

    def activation(self) -> torch.Tensor:
        """Presynaptic graded activation a = sigmoid((V - Vth)/kw), computed EXACTLY as
        the baseline does (shared helper, so modules cannot drift from the foundation)."""
        p = self.core.p
        return torch.sigmoid((self.V - p["Vth"]) / p["kw"])


class SignalingModule:
    """Base class for an independently toggleable biological mechanism.

    Contract:
      * name / kind / enabled are introspectable.
      * `conductance_current(ctx)` returns a Contribution (None parts == zero). It must be
        a pure function of ctx + the module's own persistent state.
      * `post_step(ctx, V_next)` updates any internal state AFTER the membrane advances
        (default: no-op). State-bearing modules (adaptation) override it + state_dict().
      * `reset(core)` (re)initialises internal state for a given core (shape from core.B/N).
      * state_dict()/load_state() serialize ONLY this module's own state.
    A disabled module is never queried, so disabling it cannot change any other mechanism.
    """

    kind: SignalingKind = SignalingKind.LEAK
    #: if True, this mechanism is part of the existing validated baseline (not a NEW module)
    baseline_core: bool = False

    def __init__(self, name: str, enabled: bool = True):
        self.name = name
        self.enabled = bool(enabled)

    def reset(self, core) -> None:  # noqa: D401
        """Initialise internal state for `core`. Default: stateless."""

    def conductance_current(self, ctx: StepContext) -> Contribution:
        raise NotImplementedError

    def post_step(self, ctx: StepContext, V_next: torch.Tensor) -> None:
        """Update internal state after the membrane step. Default: stateless no-op."""

    # --- serialization of the module's OWN state (empty for stateless modules) --- #
    def state_dict(self) -> dict:
        return {}

    def load_state(self, sd: dict) -> None:
        return None


# --------------------------------------------------------------------------- #
# Enable / disable control surface
# --------------------------------------------------------------------------- #
@dataclass
class ModuleConfig:
    """Explicit enable/disable controls for each mechanism.

    `baseline()` is the ONLY configuration that must reproduce the existing validated
    ConnectomeNS behavior bit-identically: leak + chemical(sign-split) + gap ON, every NEW
    mechanism OFF. Toggling fields supports factorial / nested-ablation comparisons (B0-B7).
    """

    # --- existing validated mechanisms (the baseline core) --- #
    leak: bool = True
    chemical: bool = True
    gap_junction: bool = True
    # --- NEW mechanisms (default OFF so baseline is preserved) --- #
    receptor_kinetics: bool = False
    extrasynaptic: bool = False
    adaptive_state: bool = False
    # --- species-bound synaptic-sign binding (WP-E / ON-4 hardening) --- #
    # `sign_policy is None` is ONLY valid for the frozen-reproduction baseline (it keeps the
    # core's existing presynaptic-NT split untouched -> bit-identical). FUTURE worm model configs
    # must bind an explicit species-correct SignPolicy; use `worm_model(...)` / `require_sign_policy()`.
    sign_policy: Optional["SignPolicy"] = None          # noqa: F821 (string annotation)
    sign_fallback: Optional["SignPolicy"] = None        # noqa: F821

    def enabled_fields(self) -> Dict[str, bool]:
        return dict(leak=self.leak, chemical=self.chemical, gap_junction=self.gap_junction,
                    receptor_kinetics=self.receptor_kinetics,
                    extrasynaptic=self.extrasynaptic, adaptive_state=self.adaptive_state)

    @classmethod
    def baseline(cls) -> "ModuleConfig":
        """Exactly the mechanisms in the current ConnectomeNS. The reproduction gate."""
        return cls()

    @classmethod
    def anatomical_only(cls) -> "ModuleConfig":
        """B0-like: drop gap junctions (electrical) to isolate the chemical graph."""
        return cls(gap_junction=False)

    @classmethod
    def worm_model(cls, sign_policy, sign_fallback=None, **flags) -> "ModuleConfig":
        """HARDENED constructor for FUTURE worm model configs (WP-E ON-4): binding a
        species-correct `sign_policy` is REQUIRED. Passing `None` fails closed rather than
        silently inheriting the fly-style presynaptic-NT default."""
        from sign_policy import UnspecifiedSignPolicyError  # local import avoids a cycle
        if sign_policy is None:
            raise UnspecifiedSignPolicyError(
                "ModuleConfig.worm_model requires an explicit sign_policy (e.g. "
                "ReceptorGroundedSign); there is no cross-species default. (WP-E §4.3/§4.4)")
        return cls(sign_policy=sign_policy, sign_fallback=sign_fallback, **flags)

    def require_sign_policy(self) -> "ModuleConfig":
        """Fail-closed guard for future model configs: raise unless an explicit SignPolicy is
        bound. (The frozen-reproduction `baseline()` intentionally leaves it None and is NOT
        passed through this guard.)"""
        from sign_policy import UnspecifiedSignPolicyError
        if self.sign_policy is None:
            raise UnspecifiedSignPolicyError(
                "This worm model config has no SignPolicy bound. Bind one explicitly "
                "(ModuleConfig.worm_model(...)); the loader refuses the fly-style default.")
        return self

    def with_(self, **changes) -> "ModuleConfig":
        """Return a copy with specific flags overridden (for factorial sweeps)."""
        return replace(self, **changes)

    def describe(self) -> str:
        on = [k for k, v in self.enabled_fields().items() if v]
        off = [k for k, v in self.enabled_fields().items() if not v]
        return f"ON={on} OFF={off}"

    def is_baseline(self) -> bool:
        return self.enabled_fields() == ModuleConfig.baseline().enabled_fields()


# --------------------------------------------------------------------------- #
# Neural <-> body I/O contracts
# --------------------------------------------------------------------------- #
@runtime_checkable
class MotorReadoutPort(Protocol):
    """Reads graded neural activations -> per-segment dorsal/ventral muscle drive.
    Satisfied by closedloop.bridge.NMJBridge."""

    def drive(self, activations: torch.Tensor):  # -> (A_D, A_V), each (B, n_rows) in [0,1]
        ...


@runtime_checkable
class SensoryInputPort(Protocol):
    """Reads body kinematics -> external current back into named neurons.
    Satisfied by closedloop.bridge.ProprioceptiveBridge."""

    def feedback(self, body) -> torch.Tensor:  # -> (B, N) Iext
        ...


@dataclass
class IOCompatibilityReport:
    neurons_match: bool
    muscle_rows_match: bool
    motor_port_bound: bool
    sensory_port_bound: bool
    details: dict = field(default_factory=dict)

    @property
    def ok(self) -> bool:
        return (self.neurons_match and self.muscle_rows_match
                and self.motor_port_bound and self.sensory_port_bound)
