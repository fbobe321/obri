"""EXP-WORM / WP-B hardening (ON-9) — explicit, provenance-tagged modular parameters.

WHY THIS EXISTS
---------------
ON-4 fixed ONE latent cross-species contamination in the modular layer: synaptic SIGN
silently inherited the fly-style presynaptic-NT default. It was fixed with a fail-closed,
species-bound `SignPolicy` (`sign_policy.py`). ON-9 audits the rest of the modular arms for
the SAME shape of risk — a *silent, unprovenanced, possibly cross-species* numeric default
that a FUTURE model config would inherit without ever choosing it.

The audit (`MODULAR_CONTAMINATION_AUDIT.md`) found the remaining silent defaults all live in
the two NEW, default-OFF placeholder modules:
  * `ExtrasynapticModule`  : g_extra=0.02, E_extra=0.0        (F2 volume transmission)
  * `AdaptiveStateModule`  : g_adapt=0.05, E_adapt=-30.0, tau_w=5.0  (F5 adaptive state)
None is fit to any recording; each is a bare constructor default. `E_adapt=-30.0` further
*silently couples* to the core's ±30 reversal convention (`connectome_ns.DEFAULT_PARAMS`),
which differs from the frozen receptor-sign arm's ±1 convention — the exact cross-arm
nonuniformity WP-A flagged. A future config that enabled F5 would inherit `-30.0` with no
record that it is an unmeasured placeholder tied to one reversal scale.

WHAT THIS MODULE DOES (mirrors sign_policy.py)
----------------------------------------------
1. `ParamSpec` — a parameter's value + CLASSIFICATION (MEASURED / INFERRED / ASSUMED /
   PLACEHOLDER) + provenance tag + source + whether it is a silent default and whether it is
   coupled to a convention/species. This makes every modular parameter self-describing.
2. `MODULAR_PARAM_INVENTORY` — the machine-readable backing of the audit: every parameter in
   the modular arms, classified. (Tests assert it stays in sync with the code.)
3. `warn_unprovenanced_enabled(module)` — when a PLACEHOLDER module is *enabled*, emit a loud
   WARNING naming each silent default (never silent — the ON-4 principle). Baseline leaves
   these modules OFF, so nothing is logged there and the reproduction gate is untouched.
4. `require_all_provenanced(modules)` — an OPT-IN, fail-closed guard for FUTURE model configs
   (exactly like `ModuleConfig.require_sign_policy()`): raises if any ENABLED module still
   carries an un-acknowledged PLACEHOLDER parameter. The frozen `baseline()` is NOT passed
   through it, so existing behaviour is unchanged.

WHAT THIS IS NOT
----------------
It changes NO numeric value and NO default-OFF behaviour, so the 29-test baseline stays
bit-identical. It invents no provenance: placeholders are labelled PLACEHOLDER honestly.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Dict, List, Optional

LOGGER = logging.getLogger("obri.exp-worm.param_provenance")

# --- classification vocabulary (aligned with BIOLOGICAL_FIDELITY_MATRIX wording) --- #
MEASURED = "MEASURED"        # sourced from measured data / the validated foundation
INFERRED = "INFERRED"        # derived from measured data via an explicit rule
ASSUMED = "ASSUMED"          # a defensible nominal prior, not fit, but documented
PLACEHOLDER = "PLACEHOLDER"  # an illustrative magic number; makes no biological claim

# --- provenance tags (mirror sign_policy.PROV_*) ---------------------------- #
PROV_FROM_CORE = "[MEASURED/INHERITED-from-validated-core]"
PROV_INFERRED = "[INFERRED]"
PROV_ASSUMED = "[ASSUMED-nominal-prior]"
PROV_PLACEHOLDER = "[PLACEHOLDER, not-fit]"
#: carried by any value tied to a specific reversal/species convention (cross-arm risk).
PROV_CONVENTION_COUPLED = "[convention-coupled: ±30 reversal scale]"


class ParamProvenanceError(Exception):
    """Fail-closed refusal: an enabled module carries an un-acknowledged PLACEHOLDER param."""


@dataclass
class ParamSpec:
    """Self-describing record for one modular parameter.

      name            : the parameter name as it appears in code.
      value           : its default value.
      classification  : MEASURED / INFERRED / ASSUMED / PLACEHOLDER.
      provenance      : a PROV_* tag string.
      source          : where the value comes from (free text; honest, may be 'arbitrary').
      silent_default  : True iff it is a bare constructor/registry default (no explicit choice).
      convention      : non-empty iff the value is tied to a reversal/species convention.
    """

    name: str
    value: object
    classification: str
    provenance: str
    source: str = ""
    silent_default: bool = True
    convention: str = ""

    @property
    def is_risk(self) -> bool:
        """A contamination risk of the sign-default shape: a silent default that is either a
        PLACEHOLDER or tied to a convention/species (so a future config inherits it blindly)."""
        return bool(self.silent_default and
                    (self.classification == PLACEHOLDER or self.convention))

    def describe(self) -> str:
        conv = f" {self.convention}" if self.convention else ""
        flag = " <== SILENT-DEFAULT RISK" if self.is_risk else ""
        return (f"{self.name}={self.value!r} [{self.classification}] {self.provenance}"
                f" (source: {self.source or 'n/a'}){conv}{flag}")


# --------------------------------------------------------------------------- #
# The audit inventory — every parameter/default in the modular arms.
# Keyed by "<file>:<owner>". Core params are INHERITED from the validated foundation
# (connectome_ns.DEFAULT_PARAMS) and are therefore not NEW modular defaults.
# --------------------------------------------------------------------------- #
MODULAR_PARAM_INVENTORY: Dict[str, List[ParamSpec]] = {
    # core params are read from core.p (the validated foundation), never re-defaulted here.
    "modules.py:LeakModule": [
        ParamSpec("Gl", "core.p['Gl']", MEASURED, PROV_FROM_CORE,
                  "connectome_ns.DEFAULT_PARAMS (inherited, not re-defaulted)", silent_default=False),
        ParamSpec("El", "core.p['El']", MEASURED, PROV_FROM_CORE,
                  "connectome_ns.DEFAULT_PARAMS", silent_default=False),
    ],
    "modules.py:ChemicalSynapseModule": [
        ParamSpec("gsyn", "core.p['gsyn']", MEASURED, PROV_FROM_CORE,
                  "connectome_ns.DEFAULT_PARAMS", silent_default=False),
        ParamSpec("Eexc", "core.p['Eexc']", MEASURED, PROV_FROM_CORE,
                  "connectome_ns.DEFAULT_PARAMS (+30, ±30 convention)", silent_default=False),
        ParamSpec("Einh", "core.p['Einh']", MEASURED, PROV_FROM_CORE,
                  "connectome_ns.DEFAULT_PARAMS (-30, ±30 convention)", silent_default=False),
        ParamSpec("sign-split", "core.Wc_exc/Wc_inh", INFERRED, "[see sign_policy.py]",
                  "ON-4 SignPolicy (fail-closed, species-bound)", silent_default=False),
    ],
    "modules.py:GapJunctionModule": [
        ParamSpec("ggap", "core.p['ggap']", MEASURED, PROV_FROM_CORE,
                  "connectome_ns.DEFAULT_PARAMS", silent_default=False),
    ],
    "modules.py:ExtrasynapticModule": [
        ParamSpec("g_extra", 0.02, PLACEHOLDER, PROV_PLACEHOLDER,
                  "illustrative magic number; module is default-OFF"),
        ParamSpec("E_extra", 0.0, PLACEHOLDER, PROV_PLACEHOLDER,
                  "modulatory reversal set to rest; not fit"),
    ],
    "modules.py:AdaptiveStateModule": [
        ParamSpec("g_adapt", 0.05, PLACEHOLDER, PROV_PLACEHOLDER,
                  "SFA conductance scale; not fit"),
        ParamSpec("E_adapt", -30.0, PLACEHOLDER,
                  f"{PROV_PLACEHOLDER} {PROV_CONVENTION_COUPLED}",
                  "hyperpolarizing reversal; silently equals core Einh=-30 (±30 scale)",
                  convention="±30 reversal scale (connectome_ns); frozen arm uses ±1"),
        ParamSpec("tau_w", 5.0, PLACEHOLDER, PROV_PLACEHOLDER,
                  "adaptation time constant; not fit"),
    ],
    "modular_ns.py:ModularNS.step": [
        ParamSpec("eps", 1e-9, MEASURED, PROV_FROM_CORE,
                  "matches connectome_ns._exp_step '1e-9' bit-identically (verified)",
                  silent_default=False),
        ParamSpec("method", "exp", ASSUMED, PROV_ASSUMED,
                  "only 'exp' supported; raises otherwise (explicit)", silent_default=False),
    ],
    "sign_policy.py:ReceptorGroundedSign.from_demo_coverage": [
        ParamSpec("fraction", 0.323, INFERRED, PROV_INFERRED,
                  "documented receptor coverage (biofidelity F1); demo placeholder table",
                  silent_default=False),
    ],
}


def inventory_specs() -> List[ParamSpec]:
    specs: List[ParamSpec] = []
    for v in MODULAR_PARAM_INVENTORY.values():
        specs.extend(v)
    return specs


def risk_specs() -> List[ParamSpec]:
    """Every silent-default contamination risk (PLACEHOLDER or convention-coupled)."""
    return [s for s in inventory_specs() if s.is_risk]


# --------------------------------------------------------------------------- #
# Loud-on-enable + opt-in fail-closed guard (the ON-4 pattern)
# --------------------------------------------------------------------------- #
def warn_unprovenanced_enabled(module) -> None:
    """Emit a WARNING naming each PLACEHOLDER default when a placeholder module is ENABLED.

    Called from the module constructor only when `enabled` is True, so the default-OFF
    baseline logs nothing and stays bit-identical."""
    specs = getattr(module, "PARAM_SPECS", None)
    if not specs:
        return
    risky = [s for s in specs if s.is_risk]
    if not risky:
        return
    LOGGER.warning(
        "ENABLED placeholder module %r uses %d un-fit default(s): %s. These are "
        "[PLACEHOLDER] priors, not measured/fit; a future model config must set them "
        "explicitly (see MODULAR_CONTAMINATION_AUDIT.md).",
        getattr(module, "name", type(module).__name__), len(risky),
        "; ".join(s.describe() for s in risky))


def require_all_provenanced(modules, *, acknowledge: Optional[set] = None) -> None:
    """OPT-IN fail-closed guard for FUTURE model configs (mirrors require_sign_policy()).

    Raises `ParamProvenanceError` if any ENABLED module still carries a PLACEHOLDER/
    convention-coupled silent default that the caller has not explicitly acknowledged.
    `acknowledge` is a set of "<module.name>.<param>" strings the caller has reviewed/overridden.
    The frozen `baseline()` path never calls this, so existing behaviour is unchanged."""
    acknowledge = acknowledge or set()
    offending = []
    for m in modules:
        if not getattr(m, "enabled", False):
            continue
        for s in getattr(m, "PARAM_SPECS", []):
            key = f"{getattr(m, 'name', type(m).__name__)}.{s.name}"
            if s.is_risk and key not in acknowledge:
                offending.append(key)
    if offending:
        raise ParamProvenanceError(
            "Enabled module(s) carry un-acknowledged PLACEHOLDER/convention-coupled defaults: "
            f"{sorted(offending)}. A worm model config must set these explicitly or pass them "
            "in `acknowledge=...` after review (ON-9). There is no silent default.")
