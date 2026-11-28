"""Numerical-consistency fixtures: the additive module sum equals the baseline's closed-form
gtot/I0; toggling a mechanism changes the trajectory; new modules stay bounded."""
import torch

import _bootstrap  # noqa: F401
from connectome_ns import ConnectomeNS

from contracts import ModuleConfig, StepContext
from modular_ns import ModularNS
from modules import LeakModule, ChemicalSynapseModule, GapJunctionModule
from conftest import NPZ


def _baseline_gtot_I0(core, V, Iext):
    """The exact expression from ConnectomeNS._exp_step."""
    p = core.p
    a = torch.sigmoid((V - p["Vth"]) / p["kw"])
    exc_in = a @ core.Wc_exc
    inh_in = a @ core.Wc_inh
    gtot = (p["Gl"] + p["gsyn"] * (exc_in + inh_in) + p["ggap"] * core.deg_g)
    I0 = (p["Gl"] * p["El"]
          + p["gsyn"] * (exc_in * p["Eexc"] + inh_in * p["Einh"])
          + p["ggap"] * (V @ core.Wg) + Iext)
    return gtot, I0


def test_module_sum_equals_closed_form_gtot_I0():
    core = ConnectomeNS(NPZ, B=2, device="cpu", seed=1)
    V = core.V.clone()
    Iext = torch.zeros(core.B, core.N)
    Iext[:, core.index(["AVBL", "AVBR"])] = 6.0
    ctx = StepContext(core=core, V=V, Iext=Iext, dt=0.01, t=0.0, step_count=0)
    g = None
    I = None
    for m in (LeakModule(), ChemicalSynapseModule(), GapJunctionModule()):
        c = m.conductance_current(ctx)
        g = c.g if g is None else g + c.g
        I = c.I if I is None else I + c.I
    I = I + Iext
    g_ref, I_ref = _baseline_gtot_I0(core, V, Iext)
    assert torch.equal(g + torch.zeros_like(V), g_ref), "conductance sum != baseline gtot"
    assert torch.equal(I, I_ref), "current sum != baseline I0"


def test_disabling_core_module_changes_trajectory():
    full = ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0)
    nochem = ModularNS(NPZ, config=ModuleConfig.baseline().with_(chemical=False),
                       B=1, device="cpu", seed=0)
    Iext = torch.zeros(1, full.N)
    Iext[:, full.index(["AVBL", "AVBR"])] = 6.0
    for _ in range(40):
        full.step(0.01, Iext)
        nochem.step(0.01, Iext)
    assert not torch.equal(full.V, nochem.V)


def test_new_modules_off_equals_baseline_and_on_changes():
    base = ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0)
    for name in ("extrasynaptic", "adaptive_state"):
        off = ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0)
        on = ModularNS(NPZ, config=ModuleConfig.baseline().with_(**{name: True}),
                       B=1, device="cpu", seed=0)
        Iext = torch.zeros(1, base.N)
        Iext[:, base.index(["AVBL", "AVBR"])] = 6.0
        base_run = ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0)
        for _ in range(60):
            off.step(0.01, Iext)
            on.step(0.01, Iext)
            base_run.step(0.01, Iext)
        # new module OFF must match a pure-baseline run bit-identically
        assert torch.equal(off.V, base_run.V), f"{name} OFF drifted from baseline"
        # new module ON must change the trajectory
        assert not torch.equal(off.V, on.V), f"{name} ON did not change trajectory"
        # conductance-based -> V stays finite and bounded by reversal range
        assert torch.isfinite(on.V).all()
        assert float(on.V.abs().max()) < 100.0


def test_adaptive_state_is_hyperpolarizing_over_tonic_drive():
    """With tonic excitation, enabling SFA should not blow up and should pull steady V DOWN
    relative to baseline (adaptation). Sign check only; not a biological claim."""
    base = ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0)
    adpt = ModularNS(NPZ, config=ModuleConfig.baseline().with_(adaptive_state=True),
                     B=1, device="cpu", seed=0)
    Iext = torch.zeros(1, base.N)
    Iext[:, base.index(["AVBL", "AVBR"])] = 6.0
    for _ in range(300):
        base.step(0.01, Iext)
        adpt.step(0.01, Iext)
    assert torch.isfinite(adpt.V).all()
    assert float(adpt.V.mean()) <= float(base.V.mean()) + 1e-4
