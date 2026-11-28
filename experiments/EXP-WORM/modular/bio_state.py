"""EXP-WORM / WP-B — persistent biological-state representation + serialization.

A `BioState` captures everything needed to RESUME a ModularNS bit-identically:
  * the module configuration (which mechanisms are enabled),
  * the core membrane state (V, t, step, seed, params, names),
  * each stateful module's OWN state (e.g. the adaptive integrator w).

It is a plain nested dict (torch tensors on CPU), saved via torch.save. We deliberately keep
it self-describing (schema + names) so a reload can verify it matches the connectome it is
applied to. This is the serialization contract behind L5/L6 (checkpoint & resume); it does
NOT serialize the body (that is body.state_dict(), composed separately by the closed loop).
"""
from __future__ import annotations

import torch

from contracts import ModuleConfig

SCHEMA = "obri.exp-worm.modular.biostate/1"


def capture(ns) -> dict:
    """Snapshot a ModularNS into a serializable BioState dict."""
    core = ns.core
    return dict(
        schema=SCHEMA,
        config=ns.config.enabled_fields(),
        core=dict(V=core.V.detach().cpu(), t=float(core.t), step=int(core.step_count),
                  seed=int(core.seed), params=dict(core.p), names=list(core.names)),
        modules={m.name: dict(kind=m.kind.value, enabled=bool(m.enabled),
                              state=m.state_dict())
                 for m in ns.modules},
    )


def save(ns, path) -> str:
    torch.save(capture(ns), path)
    return path


def config_from(state: dict) -> ModuleConfig:
    return ModuleConfig(**state["config"])


def restore(ns, state: dict, strict: bool = True) -> None:
    """Load a BioState into an existing ModularNS (must share connectome names + config)."""
    if strict:
        if state.get("schema") != SCHEMA:
            raise ValueError(f"schema mismatch: {state.get('schema')!r} != {SCHEMA!r}")
        if list(state["core"]["names"]) != list(ns.core.names):
            raise ValueError("connectome name/order mismatch; refusing to load")
        if state["config"] != ns.config.enabled_fields():
            raise ValueError(f"config mismatch: {state['config']} != {ns.config.enabled_fields()}")
    core = ns.core
    core.V = state["core"]["V"].to(core.device).to(core.dtype)
    core.t = float(state["core"]["t"])
    core.step_count = int(state["core"]["step"])
    for m in ns.modules:
        ms = state["modules"].get(m.name)
        if ms is not None and ms["state"]:
            m.load_state(ms["state"])


def load_into(ns, path, strict: bool = True) -> None:
    restore(ns, torch.load(path, weights_only=False), strict=strict)
