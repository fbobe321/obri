"""WP-E / ON-4 hardening tests: species-bound, FAIL-CLOSED synaptic SignPolicy.

Proves:
  * fail-closed: an unspecified policy RAISES (no cross-species default);
  * partial receptor coverage with no fallback RAISES (never a silent fly-style default);
  * the explicit-fallback path is LOGGED and provenance-TAGGED [cross-species-assumption];
  * ReceptorGroundedSign actually changes which edges are inhibitory (it is a real policy);
  * FlyStyleNTFallback reproduces the core's existing split BIT-IDENTICALLY (it IS the
    presynaptic default), so the baseline reproduction gate is preserved;
  * the hardened `ModuleConfig.worm_model(...)` / `WormSignConfig` require a policy.

Does NOT touch the frozen GPU receptor-sign experiment.
"""
import logging

import pytest
import torch

import _bootstrap  # noqa: F401
from connectome_ns import ConnectomeNS

from contracts import ModuleConfig
from modular_ns import ModularNS
import sign_policy as sp
from sign_policy import (FlyStyleNTFallback, ReceptorGroundedSign, WormSignConfig,
                         UnspecifiedSignPolicyError, PartialSignCoverageError,
                         resolve_sign_fail_closed, reconstruct_chem,
                         PROV_CROSS_SPECIES, PROV_INFERRED_RECEPTOR)
from conftest import NPZ


# --------------------------------------------------------------------------- #
# Fail-closed: no policy at all
# --------------------------------------------------------------------------- #
def test_unspecified_policy_raises_fail_closed():
    core = ConnectomeNS(NPZ, B=1, device="cpu", seed=0)
    with pytest.raises(UnspecifiedSignPolicyError):
        resolve_sign_fail_closed(core, None)


def test_worm_model_config_requires_policy():
    with pytest.raises(UnspecifiedSignPolicyError):
        ModuleConfig.worm_model(sign_policy=None)
    with pytest.raises(UnspecifiedSignPolicyError):
        WormSignConfig(policy=None)
    # require_sign_policy() refuses a config with no binding
    with pytest.raises(UnspecifiedSignPolicyError):
        ModuleConfig.baseline().require_sign_policy()


# --------------------------------------------------------------------------- #
# Fail-closed: partial receptor coverage, no fallback
# --------------------------------------------------------------------------- #
def test_partial_receptor_coverage_without_fallback_raises():
    core = ConnectomeNS(NPZ, B=1, device="cpu", seed=0)
    rec = ReceptorGroundedSign.from_demo_coverage(core, fraction=0.323, seed=0)
    res_preview = rec.resolve(core)
    assert 0.0 < res_preview.coverage_fraction < 1.0  # genuinely partial
    with pytest.raises(PartialSignCoverageError):
        resolve_sign_fail_closed(core, rec, uncovered_fallback=None)


def test_receptor_coverage_fraction_is_about_documented():
    core = ConnectomeNS(NPZ, B=1, device="cpu", seed=0)
    rec = ReceptorGroundedSign.from_demo_coverage(core, fraction=0.323, seed=0)
    res = rec.resolve(core)
    # placeholder coverage lands at the documented ~32.3% of chemical edges
    assert abs(res.coverage_fraction - 0.323) < 0.01
    assert res.provenance == [PROV_INFERRED_RECEPTOR]


# --------------------------------------------------------------------------- #
# Explicit fallback: logged + tagged, never silent
# --------------------------------------------------------------------------- #
def test_explicit_fallback_is_logged_and_tagged():
    core = ConnectomeNS(NPZ, B=1, device="cpu", seed=0)
    rec = ReceptorGroundedSign.from_demo_coverage(core, fraction=0.323, seed=0)

    # capture the WARNING the explicit fallback must emit
    records = []

    class _Grab(logging.Handler):
        def emit(self, r):
            records.append(r)

    h = _Grab()
    sp.LOGGER.addHandler(h)
    sp.LOGGER.setLevel(logging.INFO)
    try:
        res = resolve_sign_fail_closed(core, rec, uncovered_fallback=FlyStyleNTFallback())
    finally:
        sp.LOGGER.removeHandler(h)

    assert res.fallback_used is True
    assert res.primary == "ReceptorGroundedSign" and res.fallback == "FlyStyleNTFallback"
    # the cross-species tag is carried in provenance
    assert PROV_CROSS_SPECIES in res.provenance
    assert PROV_INFERRED_RECEPTOR in res.provenance
    # a WARNING-level record naming the explicit fallback was emitted
    warnings = [r for r in records if r.levelno >= logging.WARNING]
    assert warnings, "explicit fallback did not emit a WARNING"
    assert any("EXPLICIT FALLBACK" in r.getMessage() for r in warnings)
    assert any("cross-species-assumption" in line for line in res.log)
    # fully resolved now (every chemical edge signed)
    assert res.fully_resolved


# --------------------------------------------------------------------------- #
# FlyStyleNTFallback reproduces the core split bit-identically (baseline preserved)
# --------------------------------------------------------------------------- #
def test_fly_fallback_reproduces_core_split_bit_identically():
    core = ConnectomeNS(NPZ, B=1, device="cpu", seed=0)
    exc0, inh0 = core.Wc_exc.clone(), core.Wc_inh.clone()
    res = sp.apply_sign_policy(core, FlyStyleNTFallback())
    assert res.coverage_fraction == 1.0 and not res.fallback_used
    assert torch.equal(core.Wc_exc, exc0), "fly fallback changed Wc_exc (should reproduce)"
    assert torch.equal(core.Wc_inh, inh0), "fly fallback changed Wc_inh (should reproduce)"


def test_modularns_with_fly_fallback_is_bit_identical_to_baseline():
    """A ModularNS explicitly bound to FlyStyleNTFallback must step bit-identically to the
    untouched baseline ModularNS (the fly rule IS the core's presynaptic default)."""
    base = ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0)
    fly = ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0,
                    sign_policy=FlyStyleNTFallback())
    assert torch.equal(base.V, fly.V)
    Iext = torch.zeros(1, base.N)
    Iext[:, base.index(["AVBL", "AVBR"])] = 6.0
    for _ in range(120):
        base.step(0.01, Iext)
        fly.step(0.01, Iext)
    assert torch.equal(base.V, fly.V), "fly-fallback ModularNS drifted from baseline"


# --------------------------------------------------------------------------- #
# ReceptorGroundedSign is a REAL policy: it changes the sign split + trajectory
# --------------------------------------------------------------------------- #
def test_receptor_grounded_changes_split_and_trajectory():
    core_ref = ConnectomeNS(NPZ, B=1, device="cpu", seed=0)
    inh0 = core_ref.Wc_inh.clone()
    rec = ReceptorGroundedSign.from_demo_coverage(core_ref, fraction=0.323, seed=1)

    ns_fly = ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0,
                       sign_policy=FlyStyleNTFallback())
    ns_rec = ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0,
                       sign_policy=rec, sign_fallback=FlyStyleNTFallback())
    # the receptor-grounded (postsynaptic) split differs from the fly presynaptic split
    assert not torch.equal(ns_rec.core.Wc_inh, inh0), "receptor policy left split unchanged"
    assert ns_rec.sign_resolution.fallback_used is True
    Iext = torch.zeros(1, ns_fly.N)
    Iext[:, ns_fly.index(["AVBL", "AVBR"])] = 6.0
    for _ in range(80):
        ns_fly.step(0.01, Iext)
        ns_rec.step(0.01, Iext)
    assert not torch.equal(ns_fly.V, ns_rec.V), "receptor policy did not change the trajectory"
    assert torch.isfinite(ns_rec.V).all()


def test_worm_model_config_end_to_end_resolves():
    """A hardened worm_model config carries the policy through ModularNS and resolves fail-closed."""
    core = ConnectomeNS(NPZ, B=1, device="cpu", seed=0)
    rec = ReceptorGroundedSign.from_demo_coverage(core, fraction=0.323, seed=0)
    cfg = ModuleConfig.worm_model(sign_policy=rec, sign_fallback=FlyStyleNTFallback())
    ns = ModularNS(NPZ, config=cfg, B=1, device="cpu", seed=0)
    assert ns.sign_resolution is not None and ns.sign_resolution.fully_resolved
    # and without the fallback it would fail closed
    core2 = ConnectomeNS(NPZ, B=1, device="cpu", seed=0)
    rec2 = ReceptorGroundedSign.from_demo_coverage(core2, fraction=0.323, seed=0)
    with pytest.raises(PartialSignCoverageError):
        ModularNS(NPZ, config=ModuleConfig.worm_model(sign_policy=rec2), B=1, device="cpu", seed=0)


def test_reconstruct_chem_matches_core():
    """Sanity: Wc_exc + Wc_inh reconstructs the raw chem matrix bit-identically (the invariant the
    re-split relies on)."""
    core = ConnectomeNS(NPZ, B=1, device="cpu", seed=0)
    chem = reconstruct_chem(core)
    # every edge lives in exactly one mask -> reconstructed chem is nonneg and matches both masks
    assert torch.equal(chem * (core.Wc_exc > 0).float(), core.Wc_exc)
    assert torch.equal(chem * (core.Wc_inh > 0).float(), core.Wc_inh)
