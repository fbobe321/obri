"""Selection-leakage FIREWALL for EXP-CIRCUIT-SUFFICIENCY (F2).

Harness build — implements rev2 design-review FIX #1 (HIGHEST priority).

THE PROBLEM this guards against: a "smart" selection strategy (S1/S3/S4/S5/S6) that
silently reads the ground-truth parameters theta* or the held-out TEST responses would
manufacture the entire H2/H3 result — it would "know" which edges matter because it
already saw the answer. REVIEW_RESPONSE.md fix #1 makes this a CODE-ENFORCED boundary,
not a convention.

Design (a real API boundary, not a comment):
  * A non-oracle strategy is handed a `SelectionContext` that ONLY exposes
        {priors, already-measured edge values, TRAIN-condition responses, anatomy/structure}.
    theta* and TEST responses are NOT stored on it. Touching them raises FirewallViolation.
  * Oracle strategies (S2 oracle-strongest, S4-oracle upper bound) get an
        `OracleSelectionContext` that additionally exposes theta*, and is HARD-LABELED
        `biologically_unavailable = True`. These are ceilings, never usable methods.
  * TEST responses are forbidden to EVERY selection context (oracle included) — selection
    may never see the held-out conditions it will be scored on.

Every permitted accessor records its name in `ctx.accessed`, so `test_firewall.py` can
assert each non-oracle strategy's input set is a strict subset of the permitted arrays.
"""
from __future__ import annotations
from typing import Dict, List, Optional, Set
import torch


class FirewallViolation(Exception):
    """Raised when a selection strategy reaches for data it is not permitted to see."""


# The ONLY things a non-oracle selection strategy may read.
PERMITTED_NONORACLE: Set[str] = {
    "priors",            # type-conditional prior parameter means (a connectome+atlas gives these)
    "measured",          # already-measured edge values (+noise), NaN where unmeasured
    "measured_mask",     # which edges have been measured so far
    "train_responses",   # functional responses under TRAIN conditions (observable)
    "structure",         # anatomy: which edges exist, edge index map, adjacency, N
    "param_names",       # channel names
    "meta",              # B, E, noise level, candidate edge count (bookkeeping)
}
# Names that NO non-oracle context will ever vend. Accessing them is a hard error.
FORBIDDEN: Set[str] = {
    "theta_star", "theta", "true_params", "true_values",
    "test_responses", "test", "oracle_sensitivity", "true_sensitivity",
}


class SelectionContext:
    """Permitted-only view handed to NON-oracle strategies (S1/S3/S4/S5/S6).

    theta* is NOT a field of this object — it is structurally absent, so a strategy
    *cannot* read it. The forbidden accessors below exist only to turn an attempted
    read into a loud FirewallViolation instead of a silent AttributeError.
    """

    biologically_unavailable: bool = False  # non-oracle: a usable method

    def __init__(self, *, priors: torch.Tensor, measured: torch.Tensor,
                 measured_mask: torch.Tensor, train_responses: Dict,
                 structure: Dict, param_names: List[str], meta: Dict):
        # permitted payload (prefixed so only the accessor methods expose them)
        self._priors = priors
        self._measured = measured
        self._measured_mask = measured_mask
        self._train_responses = train_responses
        self._structure = structure
        self._param_names = list(param_names)
        self._meta = dict(meta)
        self.accessed: Set[str] = set()

    # ----- permitted accessors (each records access for the firewall test) -----
    def get_priors(self) -> torch.Tensor:
        self.accessed.add("priors"); return self._priors

    def get_measured(self) -> torch.Tensor:
        self.accessed.add("measured"); return self._measured

    def get_measured_mask(self) -> torch.Tensor:
        self.accessed.add("measured_mask"); return self._measured_mask

    def get_train_responses(self) -> Dict:
        self.accessed.add("train_responses"); return self._train_responses

    def get_structure(self) -> Dict:
        self.accessed.add("structure"); return self._structure

    def get_param_names(self) -> List[str]:
        self.accessed.add("param_names"); return list(self._param_names)

    def get_meta(self) -> Dict:
        self.accessed.add("meta"); return dict(self._meta)

    # ----- forbidden accessors (method form: loud failure) -----
    def get_theta_star(self):
        raise FirewallViolation(
            "FIREWALL: a non-oracle strategy tried to read theta* (true parameters). "
            "Only S2/S4-oracle (biologically_unavailable) may see theta*.")

    def get_test_responses(self):
        raise FirewallViolation(
            "FIREWALL: selection may NEVER read TEST responses (the held-out conditions "
            "it is scored on) — not even oracle strategies.")

    # ----- attribute-form tripwire: ctx.theta_star / ctx.test etc. -----
    def __getattr__(self, name: str):
        # __getattr__ only fires when normal lookup fails, i.e. the attribute is absent.
        if name in FORBIDDEN:
            raise FirewallViolation(
                f"FIREWALL: attribute {name!r} is not available to this selection context. "
                f"theta*/TEST are structurally withheld from selection.")
        raise AttributeError(name)


class OracleSelectionContext(SelectionContext):
    """Context for S2 / S4-oracle ONLY. Exposes theta* but is a labeled CEILING.

    `biologically_unavailable = True` marks every result from these strategies as a
    non-usable upper bound (DESIGN.md section 8). TEST responses remain forbidden even here.
    """

    biologically_unavailable: bool = True

    def __init__(self, *, theta_star_edges: torch.Tensor, **kw):
        super().__init__(**kw)
        self._theta_star_edges = theta_star_edges  # [B,E,P] true edge params

    def get_theta_star(self) -> torch.Tensor:
        self.accessed.add("theta_star"); return self._theta_star_edges

    def __getattr__(self, name: str):
        # oracle may hold theta_star, but TEST is still forbidden to everyone.
        if name in {"test_responses", "test"}:
            raise FirewallViolation(
                "FIREWALL: TEST responses are forbidden to selection, oracle included.")
        return super().__getattr__(name)


def build_context(*, extracted: Dict, measured: Dict, priors: torch.Tensor,
                  train_responses: Dict, adjacency: torch.Tensor,
                  meta: Dict, oracle: bool = False) -> SelectionContext:
    """Assemble the permitted-only view (or the labeled-oracle view).

    extracted        : measurement.extract_edges output (names, values theta*, exists, edge_pairs)
    measured          : measurement.reveal_edges output (measured [B,E,P], revealed_mask [B,E])
    priors            : [B,E,P] type-conditional prior means (NO theta* here)
    train_responses   : observable functional data under TRAIN conditions
    adjacency         : [B,N,N] existence adjacency (anatomy)
    oracle            : if True, also expose theta* (labeled biologically_unavailable)
    """
    structure = {
        "exists": extracted["exists"],         # [B,E] bool
        "edge_pairs": extracted["edge_pairs"],  # [E,2] (post,pre)
        "adjacency": adjacency,                 # [B,N,N]
        "n_neurons": meta["n_neurons"],
    }
    common = dict(priors=priors, measured=measured["measured"],
                  measured_mask=measured["revealed_mask"],
                  train_responses=train_responses, structure=structure,
                  param_names=extracted["names"], meta=meta)
    if oracle:
        return OracleSelectionContext(theta_star_edges=extracted["values"], **common)
    return SelectionContext(**common)
