"""ON-9 hardening tests: modular parameters are provenance-tagged, placeholder modules warn
loudly when enabled, and an OPT-IN fail-closed guard refuses un-acknowledged placeholders.

Proves (mirroring the ON-4 sign-policy tests):
  * every silent-default risk is enumerated in the audit inventory and flagged;
  * E_adapt=-30.0 is recorded as PLACEHOLDER *and* convention-coupled (the ±30 cross-arm risk);
  * enabling a placeholder module emits a WARNING naming the un-fit defaults (never silent);
  * the default-OFF baseline modules emit NOTHING (reproduction gate untouched);
  * require_all_provenanced() fails closed on enabled placeholders, and passes once acknowledged;
  * the inventory stays in sync with the actual module constructor defaults.
"""
import logging

import _bootstrap  # noqa: F401
from connectome_ns import ConnectomeNS

from contracts import ModuleConfig
from modular_ns import ModularNS
from modules import ExtrasynapticModule, AdaptiveStateModule
import param_provenance as pp
from param_provenance import (ParamProvenanceError, require_all_provenanced, risk_specs,
                              inventory_specs, PLACEHOLDER)
from conftest import NPZ


def test_inventory_enumerates_the_known_silent_defaults():
    names = {s.name for s in risk_specs()}
    # the five placeholder magic numbers in the two new modules
    assert {"g_extra", "E_extra", "g_adapt", "E_adapt", "tau_w"} <= names


def test_e_adapt_is_flagged_placeholder_and_convention_coupled():
    specs = {s.name: s for s in pp.MODULAR_PARAM_INVENTORY["modules.py:AdaptiveStateModule"]}
    e = specs["E_adapt"]
    assert e.classification == PLACEHOLDER
    assert e.convention, "E_adapt=-30 must be recorded as convention-coupled (±30 scale)"
    assert e.is_risk


def test_core_inherited_params_are_not_silent_defaults():
    # Gl/Eexc/Einh/ggap come from the validated core; they must NOT be flagged as new risks.
    for key in ("modules.py:LeakModule", "modules.py:ChemicalSynapseModule",
                "modules.py:GapJunctionModule"):
        for s in pp.MODULAR_PARAM_INVENTORY[key]:
            assert not s.silent_default
            assert not s.is_risk


def _grab_warnings(fn):
    records = []

    class _Grab(logging.Handler):
        def emit(self, r):
            records.append(r)

    h = _Grab()
    pp.LOGGER.addHandler(h)
    pp.LOGGER.setLevel(logging.INFO)
    try:
        fn()
    finally:
        pp.LOGGER.removeHandler(h)
    return records


def test_enabling_placeholder_module_warns_loudly():
    recs = _grab_warnings(lambda: AdaptiveStateModule(enabled=True))
    warnings = [r for r in recs if r.levelno >= logging.WARNING]
    assert warnings, "enabling a placeholder module did not WARN"
    assert any("E_adapt" in r.getMessage() for r in warnings)


def test_disabled_placeholder_module_is_silent():
    recs = _grab_warnings(lambda: (ExtrasynapticModule(enabled=False),
                                   AdaptiveStateModule(enabled=False)))
    assert not [r for r in recs if r.levelno >= logging.WARNING], \
        "default-OFF module warned (would break the reproduction gate's silence)"


def test_baseline_modularns_emits_no_provenance_warning():
    # baseline builds the placeholder modules DISABLED -> no ON-9 warning at all.
    recs = _grab_warnings(
        lambda: ModularNS(NPZ, config=ModuleConfig.baseline(), B=1, device="cpu", seed=0))
    assert not [r for r in recs if r.levelno >= logging.WARNING]


def test_require_all_provenanced_fails_closed_then_passes_when_acknowledged():
    mods = [AdaptiveStateModule(enabled=True)]
    try:
        require_all_provenanced(mods)
        raised = False
    except ParamProvenanceError:
        raised = True
    assert raised, "require_all_provenanced should fail closed on an enabled placeholder"
    # acknowledging every risk key lets a reviewed future config proceed
    ack = {f"adaptive_state.{s.name}" for s in AdaptiveStateModule.PARAM_SPECS if s.is_risk}
    require_all_provenanced(mods, acknowledge=ack)  # must not raise


def test_require_all_provenanced_ignores_disabled_modules():
    require_all_provenanced([AdaptiveStateModule(enabled=False),
                             ExtrasynapticModule(enabled=False)])  # no enabled risk -> no raise


def test_inventory_matches_actual_constructor_defaults():
    # the audit must not drift from the code: inventory values == constructor defaults.
    ext = ExtrasynapticModule()
    adp = AdaptiveStateModule()
    inv = {s.name: s.value for s in inventory_specs() if isinstance(s.value, (int, float))}
    assert inv["g_extra"] == ext.g_extra and inv["E_extra"] == ext.E_extra
    assert inv["g_adapt"] == adp.g_adapt and inv["E_adapt"] == adp.E_adapt
    assert inv["tau_w"] == adp.tau_w
