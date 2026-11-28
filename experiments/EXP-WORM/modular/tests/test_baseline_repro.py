"""THE COMPLETION GATE: modules-off (ModuleConfig.baseline()) reproduces the existing
validated ConnectomeNS behavior BIT-IDENTICALLY, and ModularNS drops into the body bridges
as a ConnectomeNS replacement without changing the motor read-out."""
import torch

import _bootstrap  # noqa: F401
from connectome_ns import ConnectomeNS
from bridge import NMJBridge, ProprioceptiveBridge

from contracts import ModuleConfig
from modular_ns import ModularNS
from conftest import NPZ, env_iext


def _run(ns, iexts, dt=0.01):
    Vs = []
    for I in iexts:
        ns.step(dt, I)
        Vs.append(ns.V.clone())
    return Vs


def test_baseline_bit_identical_to_connectome_ns():
    base = ConnectomeNS(NPZ, B=1, device="cpu", seed=0)
    mod = ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0)
    # identical seed => identical initial V
    assert torch.equal(base.V, mod.V), "initial state differs"
    # drive both with the SAME time-varying Iext stream
    stream_b = env_iext(base, torch)
    stream_m = env_iext(mod, torch)  # same seed => identical sequence
    N_STEPS = 200
    diffs = []
    for _ in range(N_STEPS):
        Ib = next(stream_b)
        Im = next(stream_m)
        assert torch.equal(Ib, Im), "Iext streams diverged (test bug)"
        base.step(0.01, Ib)
        mod.step(0.01, Im)
        diffs.append(float((base.V - mod.V).abs().max()))
    assert torch.equal(base.V, mod.V), f"NOT bit-identical; max|dV| per step={max(diffs):.3e}"
    assert max(diffs) == 0.0, f"bitwise drift detected: max per-step |dV|={max(diffs):.3e}"


def test_baseline_bit_identical_batched():
    base = ConnectomeNS(NPZ, B=4, device="cpu", seed=3)
    mod = ModularNS(NPZ, config=ModuleConfig.baseline(), B=4, device="cpu", seed=3)
    assert torch.equal(base.V, mod.V)
    sb, sm = env_iext(base, torch, seed=11), env_iext(mod, torch, seed=11)
    for _ in range(120):
        base.step(0.02, next(sb))
        mod.step(0.02, next(sm))
    assert torch.equal(base.V, mod.V)


def test_modular_ns_drops_into_bridges_identically():
    """ModularNS satisfies NeuronStateContract -> NMJBridge/ProprioceptiveBridge accept it,
    and produce the SAME motor drive as with ConnectomeNS at baseline."""
    base = ConnectomeNS(NPZ, B=1, device="cpu", seed=0)
    mod = ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0)
    nmj_b = NMJBridge(base, NPZ)
    nmj_m = NMJBridge(mod, NPZ)
    sb, sm = env_iext(base, torch), env_iext(mod, torch)
    for _ in range(50):
        a_b = base.step(0.01, next(sb))
        a_m = mod.step(0.01, next(sm))
        AD_b, AV_b = nmj_b.drive(a_b)
        AD_m, AV_m = nmj_m.drive(a_m)
        assert torch.equal(AD_b, AD_m) and torch.equal(AV_b, AV_m)
    # proprioceptive bridge binds to ModularNS without error
    prop = ProprioceptiveBridge(mod, n_seg=24)
    assert prop.ns is mod
    assert len(prop.db) > 0 and len(prop.vb) > 0


def _closed_loop_trajectory(ns, steps=120, dt=0.02):
    """Run the FULL validated closed loop (NMJ -> body -> proprioception) with the given NS,
    reproducing run_closed_loop's per-step composition. Returns the COM trajectory."""
    from body import WormBody
    body = WormBody(n_seg=24, B=1, device="cpu", seed=0)
    nmj = NMJBridge(ns, NPZ)
    prop = ProprioceptiveBridge(ns, n_seg=24)
    Ienv = torch.zeros(1, ns.N)
    for i in ns.index(["AVBL", "AVBR"]):
        Ienv[0, i] += 6.0
    coms = []
    for _ in range(steps):
        prop_I = prop.feedback(body)
        a = ns.step(dt, Ienv + prop_I)
        A_D, A_V = nmj.drive(a)
        body.set_muscle_activation(A_D, A_V)
        body.step(dt)
        coms.append(body.com().clone())
    return coms


def test_closed_loop_behaviour_bit_identical_modules_off():
    """COMPLETION GATE (behavioural): the full closed loop driven by ModularNS(baseline)
    produces a COM trajectory bit-identical to the one driven by the validated ConnectomeNS."""
    base = ConnectomeNS(NPZ, B=1, device="cpu", seed=0)
    mod = ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0)
    coms_b = _closed_loop_trajectory(base)
    coms_m = _closed_loop_trajectory(mod)
    assert len(coms_b) == len(coms_m)
    for k, (cb, cm) in enumerate(zip(coms_b, coms_m)):
        assert torch.equal(cb, cm), f"closed-loop COM diverged at step {k}"


def test_anatomical_only_differs_from_baseline():
    """Disabling the ELECTRICAL (gap) module must actually change the trajectory, proving the
    toggle is wired (B0 vs B1) — and that bit-identity above is a real constraint, not a no-op."""
    mod_full = ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0)
    mod_nogap = ModularNS(NPZ, config=ModuleConfig.anatomical_only(), B=1, device="cpu", seed=0)
    sf, sg = env_iext(mod_full, torch), env_iext(mod_nogap, torch)
    for _ in range(60):
        mod_full.step(0.01, next(sf))
        mod_nogap.step(0.01, next(sg))
    assert not torch.equal(mod_full.V, mod_nogap.V), "gap toggle had no effect"
