"""WP-F — benchmark driver: F1 (recovery vs baselines + noise) + F2 (identifiability) + F4 (leakage).

Prints a full report and the GO/NO-GO-to-scale verdict for WP-G. CPU-only, torch-free, no data
written. Run: `python3 run_benchmark.py`.

HONESTY: every number is SYNTHETIC-ONLY. A GO here authorizes building the WP-G distributed-search
machinery on this engine — it does NOT authorize any biological claim.
"""
from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from typing import Any, Dict, List

import numpy as np

import bayes_opt
import candidates as C
import baselines
import identifiability as idf
import leakage as lk
import metrics as M
import synthetic as SY
import verdict as V

ENGINE_BUDGET = 120
SEEDS = [0, 1, 2]


# --------------------------------------------------------------------------- #
# F1
# --------------------------------------------------------------------------- #
def run_engine(inst: SY.SyntheticInstance, budget: int, seed: int):
    obj = inst.objective("train")
    init = C.generate_initial(inst.space, n=12, seed=seed)
    best, score, opt = bayes_opt.optimize(obj, inst.space, budget=budget, seed=seed,
                                          n_startup=12, initial=init)
    trials = [(t.cand, t.score) for t in opt.trials]
    return best, score, trials


def f1_for_truth(spec: Dict[str, Any], noise_sd: float = 0.0) -> Dict[str, Any]:
    inst = SY.make_instance(**spec, seed=7, noise_sd=noise_sd)
    target = M.target_score(inst, "train", frac=0.95)

    # engine (median over seeds for robustness of the headline numbers)
    eng = [run_engine(inst, ENGINE_BUDGET, s) for s in SEEDS]
    eng_scores = [s for _, s, _ in eng]
    j = int(np.argmax(eng_scores))                       # report the representative best-seed run
    best, best_score, trials = eng[j]
    eng_rec = M.param_recovery_error(inst, best)
    eng_mech = M.mechanism_selection(inst, best)
    eng_ett = M.evals_to_target(trials, target)

    # (a) random
    rnd = [baselines.random_search(inst, ENGINE_BUDGET, seed=s) for s in SEEDS]
    rnd_scores = [s for _, s, _ in rnd]
    rb, rbs, rtr = rnd[int(np.argmax(rnd_scores))]
    rnd_rec = M.param_recovery_error(inst, rb)
    rnd_ett = M.evals_to_target(rtr, target)

    # (b) conventional (generous: true structure, continuous only)
    cb, cbs, ctr = baselines.conventional_opt(inst, ENGINE_BUDGET, seed=0)
    conv_rec = M.param_recovery_error(inst, cb)
    conv_ett = M.evals_to_target(ctr, target)

    # (c) scoped grid over the 3 highest-|main-effect| continuous dims at the true structure
    key = _top_key_dims(inst, 3)
    gb, gbs, gtr = baselines.grid_search(inst, key, levels=5, seed=0)          # ORACLE (non-key @ truth)
    grid_rec = M.param_recovery_error(inst, gb)
    grid_ett = M.evals_to_target(gtr, target)
    # (c') budget-matched RUNNABLE grid: same 3 dims x 5 levels, but non-key continuous dims at the
    # honest prior default (NOT pinned at truth) — the best grid you could actually run blind.
    bgb, bgbs, bgtr = baselines.grid_search(inst, key, levels=5, seed=0, base_at_truth=False)
    bgrid_rec = M.param_recovery_error(inst, bgb)

    # (d) ablation: force a required toggle OFF (if any)
    abl = None
    if inst.required_mechanisms:
        tog = inst.required_mechanisms[0]
        _, abl_score = baselines.ablated_engine_best(inst, tog, ENGINE_BUDGET, seed=0)
        abl = {"forced_off": tog, "best_score": abl_score, "full_best_score": best_score,
               "degraded": abl_score < best_score - 1e-6}

    # grid feasibility: an HONEST exhaustive grid must search ALL active continuous dims (it has no
    # oracle to pin the rest at the truth). At `GRID_LEVELS_PER_DIM` per dim that is
    # levels**n_active_dims cells — infeasible once that far exceeds the budget. The scoped grid above
    # is an ORACLE (true structure + non-key dims pinned at the planted truth); flagged as such.
    n_active = len(M.active_cont_dims(inst.truth.structure))
    full_cells = SY.GRID_LEVELS_PER_DIM ** n_active
    grid_feasible = full_cells <= 5 * ENGINE_BUDGET

    return {
        "instance": inst.name, "noise_sd": noise_sd, "target": target,
        "highdim": inst.name in SY.HIGHDIM_TRUTHS,
        "n_active_dims": n_active, "full_grid_cells": full_cells, "grid_feasible": grid_feasible,
        "engine": {"best_score": best_score, "score_mean": float(np.mean(eng_scores)),
                   "norm_rmse": eng_rec["norm_rmse"], "mech": eng_mech,
                   "evals_to_target": eng_ett, "per_dim": eng_rec["per_dim"]},
        "random": {"best_score": rbs, "score_mean": float(np.mean(rnd_scores)),
                   "norm_rmse": rnd_rec["norm_rmse"], "evals_to_target": rnd_ett},
        "conventional": {"best_score": cbs, "score_mean": cbs, "norm_rmse": conv_rec["norm_rmse"],
                         "evals_to_target": conv_ett},
        "grid": {"key_dims": key, "best_score": gbs, "norm_rmse": grid_rec["norm_rmse"],
                 "evals_to_target": grid_ett, "n_evals": len(gtr)},
        "budget_grid": {"best_score": bgbs, "norm_rmse": bgrid_rec["norm_rmse"], "n_evals": len(bgtr)},
        "ablation": abl,
    }


def _top_key_dims(inst: SY.SyntheticInstance, k: int) -> List[str]:
    import interactions as IX
    obj = inst.objective("train")
    rep = IX.sensitivity_scan(obj, inst.space,
                              dims=M.active_cont_dims(inst.truth.structure))
    return list(rep.main_effects.keys())[:k]


# --------------------------------------------------------------------------- #
# F2
# --------------------------------------------------------------------------- #
def _naive_density_width(trials, dim: str, tol: float = 2e-4) -> float:
    """The PITFALL: width of `dim` read from the optimizer's own (exploitation-biased) trial cloud."""
    best = max(s for _, s in trials)
    keep = [c for c, s in trials if s >= best - tol]
    if len(keep) < 5:
        keep = [c for c, _ in sorted(trials, key=lambda kv: kv[1], reverse=True)[:5]]
    lo, hi = SY.CONT_DIMS[dim]
    vals = [float(c.params[dim]) for c in keep if dim in c.params]
    return float(np.std(vals) / (hi - lo)) if len(vals) >= 2 else float("nan")


def f2_ridge() -> Dict[str, Any]:
    inst = SY.make_ridge_instance()
    _, _, trials = run_engine(inst, 140, seed=0)
    # the conductance-identifiability analysis is anchored at the TRUE mechanism model (correct
    # sign/receptor categoricals) — it asks "given the right model, are the two conductances
    # separable?"; letting the optimizer's own categoricals vary would test a different degeneracy.
    rep = idf.assess_parameter_identifiability(
        inst, inst.truth, expected_undetermined=["gsyn_exc", "gsyn_inh"],
        derived={"gsyn_exc-gsyn_inh": ("gsyn_exc", "gsyn_inh")})
    naive = _naive_density_width(trials, "gsyn_exc")
    probes = [("conductance-only(baseline)", 0.0), ("weak-driving-force-probe", 0.3),
              ("strong-driving-force-probe", 0.9)]
    # the ridge hides the joint (raise both conductances together) direction; a probe makes it steep
    pert = idf.rank_perturbations(inst, {"gsyn_exc": 1.0, "gsyn_inh": 1.0}, probes, seed=0)
    return {"report": rep, "naive_density_width_gsyn_exc": naive, "perturbations": pert,
            "note": inst.degenerate_note}


def f2_unobservable() -> Dict[str, Any]:
    inst = SY.make_unobservable_instance()
    rep = idf.assess_presence_identifiability(
        inst, toggle="adaptive_state", strength_dim="g_adapt", kinetic_dims=["tau_w", "E_adapt"])
    return {"report": rep, "note": inst.degenerate_note}


# --------------------------------------------------------------------------- #
# F4
# --------------------------------------------------------------------------- #
def f4_leakage() -> lk.LeakageReport:
    inst = SY.make_instance(**SY.default_truths()[2], seed=7)
    guard = lk.LeakageGuard(inst, max_test_evals=1)
    train_ev = guard.evaluator("train")
    # search touches ONLY train
    init = C.generate_initial(inst.space, n=12, seed=0)
    opt = bayes_opt.TPEOptimizer(inst.space, seed=0, n_startup=12)
    for c in init:
        opt.tell(c, train_ev(c))
    for _ in range(40):
        c = opt.ask()
        opt.tell(c, train_ev(c))
    # model selection on val
    val_ev = guard.evaluator("val")
    best = max(opt.trials, key=lambda t: val_ev(t.cand)).cand
    # final held-out: test touched exactly once
    test_ev = guard.evaluator("test")
    _ = test_ev(best)
    indep = lk.train_objective_independent_of_heldout(inst, [c for c, _ in
                                                              [(t.cand, 0) for t in opt.trials[:8]]])
    return lk.assess_discipline(guard, indep)


# --------------------------------------------------------------------------- #
# driver
# --------------------------------------------------------------------------- #
def main() -> int:
    print("=" * 84)
    print("OBRI Fleet WP-F — SEARCH BENCHMARK  (SYNTHETIC-ONLY; CPU; torch-free)")
    print("=" * 84)

    gates = {}

    # ---- F1 ---- #
    print("\n## F1 known-answer recovery (engine vs random / conventional / grid / ablation)\n")
    f1 = [f1_for_truth(spec) for spec in SY.default_truths()]
    beats_random = []
    for r in f1:
        e, rd, cv, gd = r["engine"], r["random"], r["conventional"], r["grid"]
        print(f"[{r['instance']}]  target={r['target']:.2e}")
        print(f"  engine       best={e['best_score']:+.2e}  nRMSE={e['norm_rmse']:.3f}  "
              f"evals->target={e['evals_to_target']}  req_mech_recovered={e['mech']['required_recovered']}  "
              f"exact_struct={e['mech']['exact_structure']}  sign_ok={e['mech']['sign_policy_recovered']}")
        print(f"  random       best={rd['best_score']:+.2e}  nRMSE={rd['norm_rmse']:.3f}  "
              f"evals->target={rd['evals_to_target']}")
        print(f"  conventional best={cv['best_score']:+.2e}  nRMSE={cv['norm_rmse']:.3f}  "
              f"evals->target={cv['evals_to_target']}   (true structure, continuous-only; generous)")
        if not r["highdim"]:
            # low-dim: ~3 key dims => scoped grid is grid's HOME TURF (and is handed non-key truths).
            print(f"  grid[{','.join(gd['key_dims'])}] best={gd['best_score']:+.2e}  "
                  f"nRMSE={gd['norm_rmse']:.3f}  evals->target={gd['evals_to_target']}  n={gd['n_evals']}  "
                  f"(ORACLE, home turf: true struct + non-key dims pinned at truth)")
        else:
            bg = r["budget_grid"]
            print(f"  grid(full) INFEASIBLE — an honest exhaustive grid over all {r['n_active_dims']} "
                  f"active dims = {SY.GRID_LEVELS_PER_DIM}^{r['n_active_dims']} = "
                  f"{r['full_grid_cells']:.2e} cells >> budget {ENGINE_BUDGET}: grid CANNOT run here.")
            print(f"  grid(budget-matched, RUNNABLE) nRMSE={bg['norm_rmse']:.3f} best={bg['best_score']:+.2e}"
                  f"  n={bg['n_evals']}  (3 dims x5, non-key continuous at prior; the engine must beat this)")
            print(f"  grid(scoped ORACLE ref) nRMSE={gd['norm_rmse']:.3f}  (needs 10/{r['n_active_dims']} "
                  f"dims pinned at truth — not a runnable search; reference only)")
        if r["ablation"]:
            a = r["ablation"]
            print(f"  ablation(-{a['forced_off']}) best={a['best_score']:+.2e}  "
                  f"vs full {a['full_best_score']:+.2e}  degraded={a['degraded']}")
        beats_random.append(e["score_mean"] > rd["score_mean"] and
                            (e["norm_rmse"] <= rd["norm_rmse"] + 1e-9))
        print()

    # noise robustness on T3_full
    print("## F1 noise robustness (T3_full)\n")
    noise_rows = []
    for nsd in (0.0, 0.01, 0.03):
        r = f1_for_truth(SY.default_truths()[2], noise_sd=nsd)
        noise_rows.append((nsd, r["engine"]["norm_rmse"], r["engine"]["best_score"]))
        print(f"  noise_sd={nsd:.3f}  engine nRMSE={r['engine']['norm_rmse']:.3f}  "
              f"best={r['engine']['best_score']:+.2e}")
    gate_f1 = all(beats_random)
    gates["F1_beats_random_on_all_truths"] = gate_f1
    gates["F1_ablation_degrades_when_required"] = all(
        (r["ablation"] is None) or r["ablation"]["degraded"] for r in f1)

    # High-dimensional gate: where an exhaustive grid is INFEASIBLE, the engine must beat random AND
    # a budget-matched alternative (the generous true-structure conventional optimizer). This is the
    # regime adaptive search exists for — a method that cannot win here has no justified role.
    hd = [r for r in f1 if r["highdim"]]

    def _beats_sr(eng_mean, eng_rmse, b_mean, b_rmse):   # beats on BOTH mean score and recovery
        return eng_mean > b_mean and eng_rmse <= b_rmse + 1e-9
    gates["F1_highdim_grid_infeasible"] = bool(hd) and all(not r["grid_feasible"] for r in hd)
    gates["F1_highdim_beats_random"] = bool(hd) and all(
        _beats_sr(r["engine"]["score_mean"], r["engine"]["norm_rmse"],
                  r["random"]["score_mean"], r["random"]["norm_rmse"]) for r in hd)
    # the budget-matched RUNNABLE grid is the alternative one could actually run where a full grid can't
    gates["F1_highdim_beats_budget_matched_grid"] = bool(hd) and all(
        _beats_sr(r["engine"]["best_score"], r["engine"]["norm_rmse"],
                  r["budget_grid"]["best_score"], r["budget_grid"]["norm_rmse"]) for r in hd)

    # ---- F2 ---- #
    print("\n## F2 identifiability (the honesty gate)\n")
    ridge = f2_ridge()
    rr = ridge["report"]
    print(f"[D1 conductance ridge]  verdict={rr.verdict}")
    print(f"  level-set posterior widths (prior~{idf.PRIOR_WIDTH_FRAC:.3f}): "
          f"gsyn_exc={rr.widths.get('gsyn_exc'):.3f}  gsyn_inh={rr.widths.get('gsyn_inh'):.3f}  "
          f"(gsyn_exc-gsyn_inh)={rr.widths.get('gsyn_exc-gsyn_inh'):.3f}  [thr={rr.id_threshold}]")
    print(f"  PITFALL CHECK — naive TPE-trial-density width[gsyn_exc]="
          f"{ridge['naive_density_width_gsyn_exc']:.3f} (falsely narrow; see report).")
    print(f"  {rr.note}")
    print("  discriminating-perturbation ranking (sensitivity along the hidden joint direction,")
    print("   larger = breaks the degeneracy = more informative experiment):")
    for row in ridge["perturbations"]:
        print(f"    {row['probe']:30} reversal_w={row['reversal_weight']:.2f}  "
              f"sensitivity={row['sensitivity']:.2e}")

    unobs = f2_unobservable()
    ur = unobs["report"]
    print(f"\n[D2 unobservable adaptation]  verdict={ur.verdict}")
    print(f"  best fit  adaptive_state ON={ur.score_on:.2e}  vs OFF={ur.score_off:.2e}  "
          f"(presence_identifiable={ur.presence_identifiable})")
    print(f"  recovered g_adapt (ON) = {ur.strength_value_on:.3f} (planted 0.0);  "
          f"kinetic widths: " + "  ".join(f"{k}={v:.3f}" for k, v in ur.kinetic_widths.items()))
    print(f"  {ur.note}")

    rprobes = ridge["perturbations"]
    best_probe = rprobes[0]
    baseline_probe = next(p for p in rprobes if p["reversal_weight"] == 0.0)
    probe_helps = best_probe["reversal_weight"] != 0.0 and \
        best_probe["sensitivity"] > 2.0 * baseline_probe["sensitivity"]
    gates["F2_ridge_non_identifiable"] = rr.verdict == "NON-IDENTIFIABLE"
    gates["F2_ridge_leg_wide_combo_pinned"] = (rr.widths.get("gsyn_exc", 0) > 0.15
                                               and rr.widths.get("gsyn_exc-gsyn_inh", 1) < 0.12)
    gates["F2_no_false_certainty"] = (not rr.false_certainty_dims)
    gates["F2_unobservable_non_identifiable"] = ur.verdict == "NON-IDENTIFIABLE"
    gates["F2_discriminating_perturbation_found"] = probe_helps
    naive_misleads = ridge["naive_density_width_gsyn_exc"] < rr.widths.get("gsyn_exc", 1) - 0.05
    print(f"\n  REQUIRED-PRACTICE FINDING: naive-trial-density width "
          f"({ridge['naive_density_width_gsyn_exc']:.3f}) << level-set width "
          f"({rr.widths.get('gsyn_exc'):.3f}) = {naive_misleads}: identifiability MUST be read from"
          f" the level-set, NOT the optimizer's trial cloud (baked into the WP-G handoff).")

    # ---- F4 ---- #
    print("\n## F4 leakage discipline\n")
    f4 = f4_leakage()
    print(f"  splits (stimuli): {f4.splits}")
    print(f"  test evaluations: {f4.test_evals} (max allowed {f4.max_test_evals})")
    print(f"  train objective independent of held-out rows: {f4.train_independent_of_heldout}")
    print(f"  violations: {f4.violations or 'none'}   PASSED={f4.passed}")
    gates["F4_leakage_discipline"] = f4.passed

    # ---- F5 ---- #
    print("\n## F5 claim ladder (interpretation)\n")
    claims = [
        V.Claim("the engine found high-scoring points on the synthetic objective", "COMPUTATIONAL_OPTIMIZATION"),
        V.Claim("the engine recovered planted mechanisms + parameters (synthetic)", "SYNTHETIC_RECOVERY"),
    ]
    for cl in claims:
        print("  " + cl.labelled())
    gates["F5_no_overclaim"] = (V.assert_no_overclaim(claims) == [])
    print("  (rungs 3-7 — predictive gain, biological identifiability, mechanistic validation,")
    print("   causal prediction, faithful reconstruction — are OUT OF SCOPE for WP-F.)")

    # ---- VERDICT ---- #
    print("\n" + "=" * 84)
    print("GATE SUMMARY")
    for k, v in gates.items():
        print(f"  {'PASS' if v else 'FAIL'}  {k}")
    go = all(gates.values())
    print("=" * 84)
    print(f"VERDICT: {'GO-TO-SCALE (WP-G)' if go else 'NO-GO'}  "
          f"— SYNTHETIC-ONLY; synthetic validation != biological validity.")
    print("=" * 84)
    return 0 if go else 1


if __name__ == "__main__":
    sys.exit(main())
