"""Contract-surface tests: enable/disable controls, config helpers, the neuron-state
contract, and the reserved receptor-kinetics guard."""
import pytest
import torch

import _bootstrap  # noqa: F401
from connectome_ns import ConnectomeNS

from contracts import (Contribution, ModuleConfig, NeuronStateContract, SignalingKind,
                       StepContext)
from modules import build_modules, AdaptiveStateModule
from modular_ns import ModularNS
from conftest import NPZ


def test_config_baseline_and_describe():
    c = ModuleConfig.baseline()
    assert c.is_baseline()
    f = c.enabled_fields()
    assert f["leak"] and f["chemical"] and f["gap_junction"]
    assert not f["receptor_kinetics"] and not f["extrasynaptic"] and not f["adaptive_state"]
    assert "ON=" in c.describe() and "OFF=" in c.describe()
    assert not ModuleConfig.anatomical_only().is_baseline()


def test_with_produces_independent_copy():
    base = ModuleConfig.baseline()
    variant = base.with_(adaptive_state=True)
    assert variant.adaptive_state and not base.adaptive_state  # base unchanged


def test_build_modules_order_and_enabled_flags():
    mods = build_modules(ModuleConfig.baseline())
    names = [m.name for m in mods]
    # core accumulation order preserved; receptor reserved+disabled is skipped
    assert names == ["leak", "chemical", "gap_junction", "extrasynaptic", "adaptive_state"]
    on = {m.name for m in mods if m.enabled}
    assert on == {"leak", "chemical", "gap_junction"}


def test_receptor_kinetics_guard_raises_when_enabled():
    with pytest.raises(NotImplementedError):
        build_modules(ModuleConfig.baseline().with_(receptor_kinetics=True))


def test_modular_ns_satisfies_neuron_state_contract():
    mod = ModularNS(NPZ, B=1, device="cpu", seed=0)
    assert isinstance(mod, NeuronStateContract)
    assert mod.N == mod.core.N and mod.B == 1
    a = mod.activations()
    assert a.shape == (1, mod.N)
    assert float(a.min()) >= 0.0 and float(a.max()) <= 1.0
    assert mod.index(["AVBL", "AVBR"]) == mod.core.index(["AVBL", "AVBR"])


def test_contribution_and_kinds_present():
    c = Contribution()
    assert c.g is None and c.I is None
    kinds = {k for k in SignalingKind}
    assert {SignalingKind.LEAK, SignalingKind.CHEMICAL, SignalingKind.ELECTRICAL,
            SignalingKind.INTRINSIC_ADAPTIVE, SignalingKind.EXTRASYNAPTIC} <= kinds


def test_disabled_module_is_never_queried():
    """A disabled module raising in conductance_current must not affect a step (it is skipped)."""
    mod = ModularNS(NPZ, config=ModuleConfig.baseline().with_(adaptive_state=True),
                    B=1, device="cpu", seed=0)
    adpt = [m for m in mod.modules if isinstance(m, AdaptiveStateModule)][0]
    adpt.enabled = False  # disable at runtime

    def boom(ctx):
        raise AssertionError("disabled module was queried")
    adpt.conductance_current = boom
    mod.step(0.01, torch.zeros(1, mod.N))  # must not raise
