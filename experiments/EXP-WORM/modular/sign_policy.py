"""EXP-WORM / WP-E hardening (ON-4) — species-bound, FAIL-CLOSED synaptic SignPolicy.

WHY THIS EXISTS
---------------
WP-E (`docs/ri/CROSS_SPECIES_COMPATIBILITY_MATRIX.md`, §2.1 / §4.4) found that OBRI's worm
baseline resolves synaptic sign by **presynaptic NT identity** (the `sign` (N,) vector the
core splits into `Wc_exc`/`Wc_inh`: "GABA -> inhibitory, else excitatory"). That is
*structurally the fly B0-SHIU assumption* (predicted presynaptic-NT fixed sign). The
biologically-correct worm policy is **receptor-grounded** (the POSTsynaptic receptor sets the
sign; CeNGEN expression -> Fenyves ionotropic-polarity rule), which in the live code is only an
opt-in override covering ~32.3% of edges — so the fly-shaped default is the *effective* default.

This module implements WP-E's recommended fix **in the modular layer only, for FUTURE model
configs**: make sign resolution a REQUIRED, species-bound, FAIL-CLOSED choice. A worm model
config must explicitly bind a `SignPolicy`; partial receptor coverage must RAISE or take an
EXPLICIT, logged fallback — it must NEVER silently fall back to the fly-style presynaptic default.

WHAT THIS IS NOT
----------------
* It does NOT touch the FROZEN GPU receptor-sign experiment (`gpu/worm_infer.py`,
  `measured_constraint.py`, `worm_addprop_run.py`, `gpu/outputs/addprop/`). Those are read-only.
  That experiment's B baseline DELIBERATELY uses the presynaptic-default sign as its
  connectome-only control; that is correct and unchanged.
* It makes NO biological-validity claim. `ReceptorGroundedSign` carries the *interface* and the
  *enforcement*; its demo coverage is a structural placeholder tagged `[INFERRED]`, NOT a
  measured CeNGEN/Fenyves receptor table (none is mounted in this CPU/no-data pass). When a real
  receptor table is available it is passed in via `from_edges(...)`.

The deliverable is the ABSTRACTION + the fail-closed enforcement + provenance/logging, mirroring
how the other modular mechanisms establish an interface rather than a validated mechanism.
"""
from __future__ import annotations

import logging
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import List, Optional

import torch

#: dedicated audit logger; the explicit-fallback path emits a WARNING here.
LOGGER = logging.getLogger("obri.exp-worm.sign_policy")

# --- provenance tags (preserved verbatim from WP-E §0 / §4.4) --------------- #
PROV_MEASURED = "[MEASURED]"
PROV_INFERRED_RECEPTOR = "[INFERRED-from-measured-expression]"
#: the fly-style assumption carries an explicit cross-species tag so it can never pass silently.
PROV_CROSS_SPECIES = "[INFERRED, cross-species-assumption]"


# --------------------------------------------------------------------------- #
# Fail-closed error taxonomy
# --------------------------------------------------------------------------- #
class SignPolicyError(Exception):
    """Base class for every sign-policy fail-closed refusal."""


class UnspecifiedSignPolicyError(SignPolicyError):
    """Raised when a worm model config is built with NO explicit SignPolicy bound.
    There is deliberately no cross-species default (WP-E §4.3 criterion 1)."""


class PartialSignCoverageError(SignPolicyError):
    """Raised when the bound (receptor-grounded) policy covers only part of the edges and NO
    explicit fallback was chosen — refusing to silently apply the fly-style presynaptic default
    to the uncovered edges."""


# --------------------------------------------------------------------------- #
# Resolution result (carries the audit trail)
# --------------------------------------------------------------------------- #
@dataclass
class SignResolution:
    """Outcome of resolving per-edge synaptic sign over a connectome.

      S            : (N,N) resolved sign in {-1, 0, +1}; 0 == still unresolved (only possible
                     before a fail-closed check completes).
      covered      : (N,N) bool — edges the PRIMARY policy resolved (excludes fallback fills).
      chem_mask    : (N,N) bool — where chemical edges actually exist (the denominator).
      coverage_fraction : covered chemical edges / total chemical edges, for the primary policy.
      provenance   : tags applied, primary first, any fallback appended.
      log          : human-readable audit of each decision (also emitted via LOGGER).
      fallback_used: True iff an explicit fallback filled uncovered edges.
      primary / fallback : the policy names involved.
    """

    S: torch.Tensor
    covered: torch.Tensor
    chem_mask: torch.Tensor
    coverage_fraction: float
    provenance: List[str] = field(default_factory=list)
    log: List[str] = field(default_factory=list)
    fallback_used: bool = False
    primary: str = ""
    fallback: Optional[str] = None

    @property
    def fully_resolved(self) -> bool:
        # every chemical edge has a nonzero sign
        return bool(((self.S != 0) | (~self.chem_mask)).all())

    def exc_inh_masks(self):
        """(exc, inh) float masks in the exact convention the core uses to split `chem`."""
        return (self.S > 0).to(self.S.dtype), (self.S < 0).to(self.S.dtype)


# --------------------------------------------------------------------------- #
# Helpers over the core's chemical matrix
# --------------------------------------------------------------------------- #
def reconstruct_chem(core) -> torch.Tensor:
    """Recover the raw (pre-sign-split) chemical count matrix from the core.

    The core built `Wc_exc = chem * exc[:,None]`, `Wc_inh = chem * inh[:,None]` with
    `exc + inh == 1` for every presynaptic neuron (no zero-sign rows). Hence
    `Wc_exc + Wc_inh == chem` **bit-identically** (each edge lives in exactly one mask)."""
    return core.Wc_exc + core.Wc_inh


def presynaptic_sign_vector(core) -> torch.Tensor:
    """Reconstruct the core's per-presynaptic-neuron sign (the fly-style [cross-species] default):
    neuron i is inhibitory iff its outgoing chemical row sits in `Wc_inh`."""
    inh_row = (core.Wc_inh.abs().sum(dim=1) > 0)
    sign = torch.where(inh_row, torch.full_like(core.Wc_inh[:, 0], -1.0),
                       torch.full_like(core.Wc_inh[:, 0], 1.0))
    return sign  # (N,)


# --------------------------------------------------------------------------- #
# SignPolicy interface — NO default implementation, species-bound
# --------------------------------------------------------------------------- #
class SignPolicy(ABC):
    """Species-bound synaptic-sign resolver. Subclasses MUST declare `species`, `name`,
    `provenance`, and implement `resolve(core) -> SignResolution`. There is intentionally NO
    base `resolve` and NO cross-species default (WP-E §4.4)."""

    species: str = ""
    name: str = ""
    provenance: str = ""

    @abstractmethod
    def resolve(self, core) -> SignResolution:
        ...

    def __repr__(self) -> str:  # pragma: no cover - cosmetic
        return f"{self.name}(species={self.species!r}, provenance={self.provenance!r})"


class FlyStyleNTFallback(SignPolicy):
    """The PRESYNAPTIC-NT fixed-sign rule (B0-SHIU), demoted from "worm baseline default" to an
    explicitly-labelled cross-species FALLBACK. species='fly'; tagged [cross-species-assumption].

    It resolves every chemical edge from the PREsynaptic neuron's sign, i.e. it reproduces the
    core's existing split exactly. On the worm it is biologically WRONG (worm sign is
    receptor/postsynaptic); it exists only so an uncovered-edge fallback is an *explicit, logged*
    choice, never a silent default. Using it on the worm always emits a WARNING."""

    species = "fly"
    name = "FlyStyleNTFallback"
    provenance = PROV_CROSS_SPECIES
    tag = "[cross-species-assumption]"

    def resolve(self, core) -> SignResolution:
        chem = reconstruct_chem(core)
        chem_mask = chem > 0
        presyn = presynaptic_sign_vector(core)             # (N,)
        S = presyn[:, None].expand_as(chem).clone()        # broadcast pre sign to every edge
        S = torch.where(chem_mask, S, torch.zeros_like(S))  # only over real edges
        covered = chem_mask.clone()
        frac = 1.0
        log = [f"{self.name}: presynaptic-NT sign applied to ALL {int(chem_mask.sum())} "
               f"chemical edges {self.tag} (fly assumption; WRONG for worm receptor sign)."]
        return SignResolution(S=S, covered=covered, chem_mask=chem_mask, coverage_fraction=frac,
                              provenance=[self.provenance], log=log, primary=self.name)


class ReceptorGroundedSign(SignPolicy):
    """The worm-CORRECT policy: POSTsynaptic receptor determines sign (CeNGEN expression ->
    Fenyves ionotropic-polarity rule). species='worm'. Coverage is PARTIAL — the receptor table
    does not cover every edge (WP-E / biofidelity F1: ~32.3%). Uncovered edges are left
    UNRESOLVED (S=0); the fail-closed resolver then raises unless an explicit fallback is bound.

    Construct from a real receptor table via `from_edges(covered_mask, sign_matrix)`. For this
    CPU/no-data hardening pass, `from_demo_coverage` builds a deterministic structural placeholder
    at the documented coverage fraction; its covered-edge signs depend on the POSTsynaptic neuron
    (receptor side), structurally distinguishing it from the presynaptic fly rule. It is tagged
    [INFERRED] and makes no measured claim."""

    species = "worm"
    name = "ReceptorGroundedSign"
    provenance = PROV_INFERRED_RECEPTOR

    def __init__(self, covered_mask: torch.Tensor, sign_matrix: torch.Tensor,
                 source: str = "explicit-receptor-table"):
        self._covered = covered_mask.bool()
        self._S = sign_matrix
        self.source = source

    # --- constructors ------------------------------------------------------ #
    @classmethod
    def from_edges(cls, covered_mask, sign_matrix, source="receptor-table") -> "ReceptorGroundedSign":
        """From an explicit per-edge receptor-determined sign (the real-data path)."""
        return cls(torch.as_tensor(covered_mask).bool(),
                   torch.as_tensor(sign_matrix).float(), source=source)

    @classmethod
    def from_demo_coverage(cls, core, fraction: float = 0.323, seed: int = 0) -> "ReceptorGroundedSign":
        """Deterministic structural placeholder covering `fraction` of chemical edges.

        [INFERRED] — NOT a measured receptor table. Covered-edge sign is determined by the
        POSTsynaptic neuron index (receptor side), so it is structurally postsynaptic (unlike the
        presynaptic fly rule) without claiming any specific receptor polarity."""
        chem = reconstruct_chem(core)
        chem_mask = chem > 0
        N = chem.shape[0]
        g = torch.Generator().manual_seed(int(seed))
        draw = torch.rand(N, N, generator=g)
        # cover a deterministic `fraction` of the real chemical edges (threshold on the draw)
        edge_vals = draw[chem_mask]
        if edge_vals.numel() == 0:  # pragma: no cover - defensive
            covered = chem_mask.clone()
        else:
            k = max(1, int(round(float(fraction) * edge_vals.numel())))
            thresh = torch.kthvalue(edge_vals, k).values
            covered = chem_mask & (draw <= thresh)
        # postsynaptic-determined sign over the covered edges: +1/-1 by postsyn (column) index
        post_sign = torch.where((torch.arange(N) % 3) == 0,
                                torch.full((N,), -1.0), torch.full((N,), 1.0))  # (N,) by postsyn
        S = post_sign[None, :].expand(N, N).clone()
        S = torch.where(covered, S, torch.zeros_like(S))
        return cls(covered, S, source=f"demo-coverage(fraction={fraction},seed={seed})")

    def resolve(self, core) -> SignResolution:
        chem = reconstruct_chem(core)
        chem_mask = chem > 0
        covered = self._covered & chem_mask
        S = torch.where(covered, self._S.to(chem.dtype), torch.zeros_like(chem))
        n_chem = int(chem_mask.sum())
        n_cov = int(covered.sum())
        frac = (n_cov / n_chem) if n_chem else 1.0
        log = [f"{self.name}: receptor-grounded (postsynaptic) sign resolved on {n_cov}/{n_chem} "
               f"chemical edges ({frac:.1%}) from {self.source} {self.provenance}; "
               f"{n_chem - n_cov} edges UNRESOLVED (require an explicit fallback or a raise)."]
        return SignResolution(S=S, covered=covered, chem_mask=chem_mask, coverage_fraction=frac,
                              provenance=[self.provenance], log=log, primary=self.name)


# --------------------------------------------------------------------------- #
# The FAIL-CLOSED resolver — the heart of the hardening
# --------------------------------------------------------------------------- #
def resolve_sign_fail_closed(core, policy: Optional[SignPolicy], *,
                             uncovered_fallback: Optional[SignPolicy] = None) -> SignResolution:
    """Resolve per-edge synaptic sign, FAIL-CLOSED (WP-E §4.3 / §4.4).

    Rules:
      1. `policy is None`           -> UnspecifiedSignPolicyError (no cross-species default).
      2. policy fully covers edges  -> return its resolution.
      3. policy covers PARTIALLY and no fallback -> PartialSignCoverageError (never silent).
      4. partial + EXPLICIT fallback -> fill uncovered edges from the fallback, LOG it loudly,
         append the fallback's provenance tag, set fallback_used=True.
    """
    if policy is None:
        raise UnspecifiedSignPolicyError(
            "No SignPolicy bound. A worm model config MUST explicitly bind a species-correct "
            "SignPolicy (ReceptorGroundedSign); there is no cross-species default and the loader "
            "refuses to silently inherit the fly-style presynaptic-NT sign. (WP-E §4.3/§4.4)")

    res = policy.resolve(core)
    for line in res.log:
        LOGGER.info(line)

    if res.fully_resolved:
        return res

    n_chem = int(res.chem_mask.sum())
    n_uncov = n_chem - int(res.covered.sum())
    if uncovered_fallback is None:
        raise PartialSignCoverageError(
            f"{policy.name} ({policy.species}) covers {res.coverage_fraction:.1%} of chemical "
            f"edges; {n_uncov} edges UNRESOLVED and NO explicit fallback bound. Refusing to "
            f"silently apply a presynaptic-NT (fly-style) default to them. To proceed you must "
            f"EXPLICITLY bind a fallback (e.g. FlyStyleNTFallback), which will be logged and "
            f"provenance-tagged {PROV_CROSS_SPECIES}. (WP-E §2.1/§4.4)")

    # explicit fallback chosen -> fill uncovered edges, loudly.
    fb = uncovered_fallback.resolve(core)
    uncovered = res.chem_mask & (~res.covered)
    S = torch.where(uncovered, fb.S, res.S)
    tag = getattr(uncovered_fallback, "tag", uncovered_fallback.provenance)
    warn = (f"EXPLICIT FALLBACK: {uncovered_fallback.name} ({uncovered_fallback.species}) applied "
            f"to {n_uncov} uncovered edge(s) {tag}. This is a cross-species assumption on the "
            f"worm, chosen explicitly and recorded — NOT a silent default.")
    LOGGER.warning(warn)
    log = list(res.log) + list(fb.log) + [warn]
    provenance = list(res.provenance) + list(fb.provenance)
    return SignResolution(S=S, covered=res.covered, chem_mask=res.chem_mask,
                          coverage_fraction=res.coverage_fraction, provenance=provenance,
                          log=log, fallback_used=True, primary=policy.name,
                          fallback=uncovered_fallback.name)


def apply_sign_policy(core, policy: Optional[SignPolicy], *,
                      uncovered_fallback: Optional[SignPolicy] = None) -> SignResolution:
    """Resolve sign fail-closed, then RE-SPLIT the core's chemical matrix (`Wc_exc`/`Wc_inh`) by
    the resolved per-edge sign. The exponential-Euler integrator is untouched; only which edges
    are excitatory vs inhibitory changes. Returns the SignResolution (audit trail).

    Note: with `FlyStyleNTFallback` as the sole/primary policy this reproduces the core's existing
    split bit-identically (it IS the presynaptic default), which the tests assert."""
    res = resolve_sign_fail_closed(core, policy, uncovered_fallback=uncovered_fallback)
    chem = reconstruct_chem(core)
    exc, inh = res.exc_inh_masks()
    core.Wc_exc = chem * exc
    core.Wc_inh = chem * inh
    return res


# --------------------------------------------------------------------------- #
# Hardened model-config binding — makes the policy a REQUIRED field
# --------------------------------------------------------------------------- #
@dataclass
class WormSignConfig:
    """Explicit, species-bound sign binding for a worm model config. `policy` is REQUIRED; a
    `None` policy raises at construction (fail-closed). `uncovered_fallback` must be set
    EXPLICITLY to permit a cross-species fill of receptor-uncovered edges."""

    policy: Optional[SignPolicy]
    uncovered_fallback: Optional[SignPolicy] = None

    def __post_init__(self):
        if self.policy is None:
            raise UnspecifiedSignPolicyError(
                "WormSignConfig requires an explicit SignPolicy (no cross-species default).")
        if self.policy.species != "worm":
            LOGGER.warning("WormSignConfig bound a non-worm primary policy: %s (species=%s)",
                           self.policy.name, self.policy.species)

    def resolve(self, core) -> SignResolution:
        return resolve_sign_fail_closed(core, self.policy,
                                        uncovered_fallback=self.uncovered_fallback)

    def apply(self, core) -> SignResolution:
        return apply_sign_policy(core, self.policy, uncovered_fallback=self.uncovered_fallback)
