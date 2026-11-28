"""EXP-WORM / WP-B — ModularNS: a THIN modular wrapper over the validated ConnectomeNS.

ModularNS does NOT reimplement the nervous system. It OWNS a `ConnectomeNS` instance (the
validated foundation: connectome loading, sign split, matrices, params, seeded init) and
replaces only the per-step current/conductance assembly with an explicit, additive sum over
enabled `SignalingModule`s. The exponential-Euler integration itself is the baseline's.

Guarantee: with `ModuleConfig.baseline()` the accumulation is leak -> chemical -> gap -> Iext,
in that order, each term computed identically to ConnectomeNS._exp_step -> the produced V is
bit-identical to ConnectomeNS.step(method="exp"). Verified in tests.

ModularNS satisfies NeuronStateContract by delegation (V, N, B, names, name_index,
activations, index), so it drops into the existing body bridges unchanged.
"""
from __future__ import annotations

import torch

import _bootstrap  # noqa: F401  (puts ../closedloop on sys.path)
from connectome_ns import ConnectomeNS

from contracts import ModuleConfig, StepContext
from modules import build_modules


class ModularNS:
    def __init__(self, npz_path, config: ModuleConfig = None, params=None, B=1,
                 device="cpu", seed=0, dtype=torch.float32, core: ConnectomeNS = None,
                 sign_policy=None, sign_fallback=None):
        # reuse the validated foundation verbatim (compose, don't rewrite)
        self.core = core if core is not None else ConnectomeNS(
            npz_path, params=params, B=B, device=device, seed=seed, dtype=dtype)
        self.config = config if config is not None else ModuleConfig.baseline()

        # Species-bound synaptic SIGN binding (WP-E / ON-4 hardening).
        # Explicit constructor args override config fields. When NO policy is bound
        # (sign_policy is None) the core keeps its existing presynaptic-NT split UNTOUCHED ->
        # the frozen-reproduction baseline stays bit-identical. When a policy IS bound, sign is
        # resolved FAIL-CLOSED and the core's Wc_exc/Wc_inh are re-split accordingly.
        policy = sign_policy if sign_policy is not None else getattr(self.config, "sign_policy", None)
        fallback = sign_fallback if sign_fallback is not None else getattr(self.config, "sign_fallback", None)
        self.sign_resolution = None
        if policy is not None:
            from sign_policy import apply_sign_policy
            self.sign_resolution = apply_sign_policy(self.core, policy, uncovered_fallback=fallback)

        self.modules = build_modules(self.config)
        for m in self.modules:
            m.reset(self.core)

    # --- NeuronStateContract delegation --------------------------------- #
    @property
    def V(self):
        return self.core.V

    @V.setter
    def V(self, value):
        self.core.V = value

    @property
    def N(self):
        return self.core.N

    @property
    def B(self):
        return self.core.B

    @property
    def names(self):
        return self.core.names

    @property
    def name_index(self):
        return self.core.name_index

    @property
    def t(self):
        return self.core.t

    @property
    def step_count(self):
        return self.core.step_count

    def activations(self, V=None):
        return self.core.activations(V)

    def index(self, names):
        return self.core.index(names)

    # --- modular step --------------------------------------------------- #
    def enabled_modules(self):
        return [m for m in self.modules if m.enabled]

    def step(self, dt, Iext=None, method="exp"):
        """Advance by dt using the additive module sum. method must be 'exp' (the baseline
        default; the conductance form is what keeps V bounded and bit-identical)."""
        if method != "exp":
            raise ValueError("ModularNS supports method='exp' (baseline conductance form)")
        core = self.core
        if Iext is None:
            Iext = torch.zeros(core.B, core.N, device=core.device, dtype=core.dtype)
        V = core.V
        ctx = StepContext(core=core, V=V, Iext=Iext, dt=dt, t=core.t,
                          step_count=core.step_count)

        # accumulate g and I in strict registry order (leak, chemical, gap, [new...]).
        g_acc = None
        I_acc = None
        for m in self.modules:
            if not m.enabled:
                continue
            c = m.conductance_current(ctx)
            if c.g is not None:
                g_acc = c.g if g_acc is None else g_acc + c.g
            if c.I is not None:
                I_acc = c.I if I_acc is None else I_acc + c.I
        # external/sensory current enters LAST, exactly as in the baseline.
        I_acc = Iext if I_acc is None else I_acc + Iext
        if g_acc is None:
            g_acc = torch.zeros_like(V)

        p = core.p
        Veff = I_acc / (g_acc + 1e-9)
        decay = torch.exp(-(g_acc / p["C"]) * dt)
        V_next = Veff + (V - Veff) * decay

        # advance core state + any stateful modules
        core.V = V_next
        core.t += dt
        core.step_count += 1
        for m in self.modules:
            if m.enabled:
                m.post_step(ctx, V_next)
        return self.activations(V_next)
