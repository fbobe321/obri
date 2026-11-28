"""BioState serialization: a captured state resumes bit-identically, including stateful
module internals (the adaptive integrator w); strict mismatches are rejected."""
import os
import tempfile

import pytest
import torch

import _bootstrap  # noqa: F401

from contracts import ModuleConfig
from modular_ns import ModularNS
import bio_state
from conftest import NPZ


def _drive(ns, n, amp=6.0, dt=0.01):
    Iext = torch.zeros(ns.B, ns.N)
    Iext[:, ns.index(["AVBL", "AVBR"])] = amp
    for _ in range(n):
        ns.step(dt, Iext)
    return Iext


def test_biostate_roundtrip_resumes_bit_identically_baseline():
    ns = ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0)
    Iext = _drive(ns, 50)
    state = bio_state.capture(ns)
    assert state["schema"] == bio_state.SCHEMA

    # continue the original for a reference future trajectory
    ref = []
    for _ in range(30):
        ns.step(0.01, Iext)
        ref.append(ns.V.clone())

    # fresh NS, restore, continue -> must match reference exactly
    ns2 = ModularNS(NPZ, config=bio_state.config_from(state), B=1, device="cpu", seed=0)
    bio_state.restore(ns2, state)
    for k in range(30):
        ns2.step(0.01, Iext)
        assert torch.equal(ns2.V, ref[k]), f"resume diverged at step {k}"


def test_biostate_roundtrip_preserves_adaptive_module_state():
    cfg = ModuleConfig.baseline().with_(adaptive_state=True)
    ns = ModularNS(NPZ, config=cfg, B=1, device="cpu", seed=0)
    Iext = _drive(ns, 80)
    # adaptive integrator w must be nonzero by now
    adpt = [m for m in ns.modules if m.name == "adaptive_state"][0]
    assert adpt.w is not None and float(adpt.w.abs().sum()) > 0

    with tempfile.TemporaryDirectory() as d:
        path = os.path.join(d, "bio.pt")
        w_saved = adpt.w.clone()          # snapshot of internal state at save time
        bio_state.save(ns, path)
        ref = []
        for _ in range(40):
            ns.step(0.01, Iext)
            ref.append(ns.V.clone())

        ns2 = ModularNS(NPZ, config=cfg, B=1, device="cpu", seed=0)
        bio_state.load_into(ns2, path)
        adpt2 = [m for m in ns2.modules if m.name == "adaptive_state"][0]
        # restored internal state matches the save-time snapshot exactly
        assert torch.equal(adpt2.w, w_saved), "adaptive w not restored exactly"
        for k in range(40):
            ns2.step(0.01, Iext)
            assert torch.equal(ns2.V, ref[k]), f"adaptive resume diverged at step {k}"


def test_biostate_strict_rejects_config_mismatch():
    ns = ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0)
    state = bio_state.capture(ns)
    ns_other = ModularNS(NPZ, config=ModuleConfig.baseline().with_(adaptive_state=True),
                         B=1, device="cpu", seed=0)
    with pytest.raises(ValueError):
        bio_state.restore(ns_other, state, strict=True)
