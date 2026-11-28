"""Unit test for the selection-leakage FIREWALL (rev2 design-review FIX #1, HIGHEST).

Proves, in code, that non-oracle strategies (S1/S3/S4/S5/S6):
  (a) read ONLY a strict subset of the permitted arrays {priors, measured, TRAIN responses,
      anatomy} — asserted via the context's access log;
  (b) are structurally UNABLE to read theta* or TEST responses — any attempt raises
      FirewallViolation;
and that oracle strategies (S2) require an OracleSelectionContext and are hard-labeled
biologically_unavailable=True, while TEST responses are forbidden even to the oracle.

Run:  ${ENV_PREFIX}/bin/python test_firewall.py   (exit 0 = PASS)
"""
from __future__ import annotations
import sys
import torch

import sim_cpg
import measurement
import reconstruct
import strategies
from firewall import (build_context, FirewallViolation, SelectionContext,
                      OracleSelectionContext, PERMITTED_NONORACLE)

FAIL = []


def check(cond, msg):
    print(("  PASS " if cond else "  FAIL ") + msg)
    if not cond:
        FAIL.append(msg)


def _make_contexts(n_circuits=4, n_neurons=3, seed=1, noise="none"):
    template = sim_cpg.draw_cpg_params(n_circuits, n_neurons=n_neurons, seed=seed, device="cpu")
    extracted = measurement.extract_edges(template)
    names, edge_pairs = extracted["names"], extracted["edge_pairs"]
    priors = reconstruct.build_priors(extracted)
    prior_tmpl = reconstruct.edges_to_cpgparams(template, priors, names, edge_pairs)
    adjacency = (template.chem_mask + template.gap_mask > 0).float().cpu()
    E = edge_pairs.shape[0]
    empty = measurement.reveal_edges(extracted, torch.zeros(n_circuits, E, dtype=torch.bool),
                                     noise=noise, seed=seed)
    train_responses = {"V": sim_cpg.forward(template, T=300.0, record_stride_ms=2.0)["V"]}
    meta = {"n_neurons": n_neurons, "n_circuits": n_circuits, "noise": noise, "n_candidate_edges": E}

    def mk(oracle):
        tmpl = template if oracle else prior_tmpl
        ctx = build_context(extracted=extracted, measured=empty, priors=priors,
                            train_responses=train_responses, adjacency=adjacency,
                            meta=meta, oracle=oracle)
        ctx.get_structure()["template"] = tmpl
        ctx.accessed.discard("structure")   # the harness-side inject shouldn't count; reset log
        ctx.accessed.clear()
        return ctx

    return mk


def main():
    print("=" * 72)
    print("FIREWALL TEST — EXP-CIRCUIT-SUFFICIENCY (F2) rev2 FIX #1")
    print("=" * 72)
    mk = _make_contexts()

    # (1) each NON-ORACLE strategy reads only permitted arrays + never raises a violation
    print("\n[1] non-oracle strategies: inputs are a strict subset of permitted arrays")
    for s in sorted(strategies.NONORACLE_STRATEGIES):
        ctx = mk(oracle=False)
        try:
            out = strategies.REGISTRY[s](ctx, budget_frac=0.5, seed=0)
            raised = None
        except FirewallViolation as e:
            raised = e
        check(raised is None, f"{s}: completed without FirewallViolation")
        leaked = ctx.accessed - PERMITTED_NONORACLE
        check(len(leaked) == 0, f"{s}: accessed {sorted(ctx.accessed)} ⊆ permitted (leaked={sorted(leaked)})")
        check(out["biologically_unavailable"] is False, f"{s}: labeled biologically AVAILABLE")

    # (2) structural inability: theta* is absent; any read raises
    print("\n[2] non-oracle context structurally withholds theta* / TEST")
    ctx = mk(oracle=False)
    check(not hasattr(ctx, "_theta_star_edges"), "non-oracle context has no _theta_star_edges field")
    for attr in ("theta_star", "true_params", "test_responses"):
        try:
            getattr(ctx, attr); raised = False
        except FirewallViolation:
            raised = True
        except AttributeError:
            raised = False
        check(raised, f"attribute access ctx.{attr} raises FirewallViolation")

    # (3) a cheating strategy that reaches for theta*/TEST is blocked
    print("\n[3] a cheating strategy is blocked by the firewall")
    def cheat_theta(ctx, budget_frac, **kw):
        return ctx.get_theta_star()
    def cheat_test(ctx, budget_frac, **kw):
        return ctx.get_test_responses()
    for fn, nm in [(cheat_theta, "get_theta_star()"), (cheat_test, "get_test_responses()")]:
        ctx = mk(oracle=False)
        try:
            fn(ctx, 0.5); raised = False
        except FirewallViolation:
            raised = True
        check(raised, f"cheating via {nm} raises FirewallViolation")

    # (4) S2 oracle requires an OracleSelectionContext; non-oracle context blocks it
    print("\n[4] oracle strategy S2 requires theta* (oracle context) and is a labeled ceiling")
    ctx = mk(oracle=False)
    try:
        strategies.S2_oracle_strongest(ctx, 0.5); raised = False
    except FirewallViolation:
        raised = True
    check(raised, "S2 on a NON-oracle context raises FirewallViolation (cannot see theta*)")
    octx = mk(oracle=True)
    out = strategies.S2_oracle_strongest(octx, 0.5)
    check(out["biologically_unavailable"] is True, "S2 on oracle context: biologically_unavailable=True")
    check("theta_star" in octx.accessed, "S2 oracle actually accessed theta_star (as expected for a ceiling)")
    check(isinstance(octx, OracleSelectionContext), "oracle context is an OracleSelectionContext")

    # (5) TEST responses forbidden even to the oracle
    print("\n[5] TEST responses are forbidden to selection, oracle included")
    octx = mk(oracle=True)
    try:
        octx.get_test_responses(); raised = False
    except FirewallViolation:
        raised = True
    check(raised, "oracle get_test_responses() raises FirewallViolation")

    print("\n" + "=" * 72)
    if FAIL:
        print(f"FIREWALL TEST FAILED — {len(FAIL)} assertion(s) failed")
        for m in FAIL:
            print("   - " + m)
        print("=" * 72)
        sys.exit(1)
    print("FIREWALL TEST PASSED — selection firewall is code-enforced")
    print("=" * 72)


if __name__ == "__main__":
    main()
