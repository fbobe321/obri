"""WP-E — unit tests on TOY KNOWN-ANSWER objectives (synthetic functions, NOT biology).

These tests validate the OPTIMIZATION MACHINERY only. Passing here is synthetic recovery, which is
explicitly NOT biological identifiability or reconstruction (that is WP-F, on real endpoints with
controls). Each toy objective has a planted answer so the claim under test is checkable:

  * BO (TPE) beats random at a fixed budget on a smooth bowl;
  * successive halving promotes the true top-k, and the rank-validity hook detects a deceptive rung;
  * hierarchical refinement NEVER samples L3 before the gate opens (and M4 stays locked even after);
  * lineage ids are reproducible under a fixed seed and content-verify / round-trip;
  * interaction search recovers a known injected interaction.

Run: `python3 test_search_engine.py`  (also collectible by pytest).
"""
from __future__ import annotations

import os
import statistics
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import numpy as np

import bayes_opt
import candidates
import halving
import interactions
import lineage
import refine
import space
from space import GateEvidence

SS = space.load_search_space()


# --------------------------------------------------------------------------- #
# toy objectives (planted answers)
# --------------------------------------------------------------------------- #
def _norm(c, name, lo, hi):
    v = c.params.get(name, 0.5 * (lo + hi))
    return (float(v) - lo) / (hi - lo)


_BOWL_TARGETS = {
    "Gl": (0.05, 0.50, 0.70), "Vth": (-0.30, 0.30, 0.40), "kw": (0.05, 0.50, 0.30),
    "gsyn_exc": (0.0, 1.5, 0.60), "gsyn_inh": (0.0, 1.5, 0.35), "ggap": (0.0, 1.0, 0.20),
}


def bowl_objective(c) -> float:
    """Smooth unimodal bowl in the always-active continuous dims + categorical bonuses.
    Planted optimum ~0.8 (all targets hit, right categories). No strong interaction term."""
    s = 0.0
    for nm, (lo, hi, t) in _BOWL_TARGETS.items():
        s -= (_norm(c, nm, lo, hi) - t) ** 2
    s += 0.5 if c.sign_policy == "ReceptorGroundedSign(CeNGENxFenyves)" else 0.0
    s += 0.3 if c.params.get("weight_transform") == "log-count" else 0.0
    return s


def interaction_objective(c) -> float:
    """Planted STRONG interaction between gsyn_exc and gsyn_inh; weak main effects elsewhere."""
    a = _norm(c, "gsyn_exc", 0.0, 1.5) - 0.5
    b = _norm(c, "gsyn_inh", 0.0, 1.5) - 0.5
    d = _norm(c, "ggap", 0.0, 1.0) - 0.5
    return 4.0 * a * b + 0.15 * a + 0.15 * d  # the gsyn_exc x gsyn_inh cross term dominates


# --------------------------------------------------------------------------- #
# 1. engine consumes searchable_now + staging rule
# --------------------------------------------------------------------------- #
def test_space_consumes_searchable_now_and_staging():
    names = {p.name for p in SS.searchable_l2_params()}
    # ABSENT / un-ranged dims must never be exposed
    for absent in ("receptor_kinetics_tau_rise", "stp_U", "stp_tau_rec",
                   "plasticity_rule", "rectification"):
        assert absent not in names, f"ABSENT dim {absent} was exposed"
    # baseline reduction matches the modular contract literal
    assert SS.baseline_fields() == space.BASELINE_ENABLED_FIELDS
    # staging gate CLOSED by default for every L3 entry
    ev = GateEvidence()
    for fam in SS.initial_families():
        for l3 in fam.l3_gated:
            assert SS.staging.l3_unlocked(fam, l3, ev) is False
    print("ok  1. searchable_now + staging-rule consumed (ABSENT excluded, L3 closed by default)")


# --------------------------------------------------------------------------- #
# 2. candidate generation respects the contract
# --------------------------------------------------------------------------- #
def test_candidate_generation_respects_contract():
    pool = candidates.generate_initial(SS, n=40, seed=0)
    absent = {"receptor_kinetics_tau_rise", "receptor_kinetics_tau_decay", "stp_U",
              "stp_tau_rec", "stp_tau_fac", "plasticity_rule", "rectification"}
    l3names = {e.name for e in SS.l3_params()}
    for c in pool:
        assert not (absent & set(c.params)), "ABSENT dim leaked into a candidate"
        assert not (l3names & set(c.params)), "L3 dim leaked into L2 params"
        assert c.l3 == {}, "L3 block present without an open gate"
        # conditional space: inactive family dims absent
        if not c.structure["extrasynaptic"]:
            assert "g_extra" not in c.params
        if not c.structure["adaptive_state"]:
            assert "g_adapt" not in c.params
        # reserved flag never flipped on
        assert c.structure["receptor_kinetics"] is False
    # baseline prior seed reduces to baseline bit-identically
    assert any(c.reduces_to_baseline(SS.baseline_fields()) for c in pool)
    print(f"ok  2. candidate generation respects contract ({len(pool)} candidates, no leaks)")


# --------------------------------------------------------------------------- #
# 3. BO (TPE) beats random at fixed budget
# --------------------------------------------------------------------------- #
def test_bo_beats_random():
    budget, seeds = 60, range(8)

    def run_tpe(seed):
        init = candidates.generate_initial(SS, n=10, seed=seed)
        _, best, _ = bayes_opt.optimize(bowl_objective, SS, budget=budget, seed=seed,
                                        n_startup=12, initial=init)
        return best

    def run_random(seed):
        best = -1e9
        for i in range(budget):
            c = candidates.sample_random(SS, 1, seed=seed * 1000 + i)[0]
            best = max(best, bowl_objective(c))
        return best

    tpe = [run_tpe(s) for s in seeds]
    rnd = [run_random(s) for s in seeds]
    wins = sum(a > b for a, b in zip(tpe, rnd))
    assert statistics.mean(tpe) > statistics.mean(rnd), (statistics.mean(tpe), statistics.mean(rnd))
    assert wins >= 6, f"TPE won only {wins}/8"
    print(f"ok  3. BO beats random: TPE mean={statistics.mean(tpe):.3f} > "
          f"random mean={statistics.mean(rnd):.3f} (wins {wins}/8)")


# --------------------------------------------------------------------------- #
# 4. successive halving promotes true top-k + rank-validity hook works
# --------------------------------------------------------------------------- #
def _hidden_quality(items):
    # deterministic, well-separated qualities
    return {it: float(i) for i, it in enumerate(items)}


def _noisy_eval_factory(quality, deceptive=False):
    sd = {0: 1.2, 1: 0.6, 2: 0.2, 3: 0.0}

    def evaluate(item, rung):
        q = quality[item]
        base = -q if (deceptive and rung.level == 0) else q
        if sd[rung.level] == 0.0:
            return base
        seed = (hash((item, rung.level)) & 0xFFFFFFFF)
        n = np.random.default_rng(seed).normal(0.0, sd[rung.level])
        return base + n

    return evaluate


def test_successive_halving_promotes_top_k():
    items = [f"m{i}" for i in range(16)]
    quality = _hidden_quality(items)
    true_top3 = set(sorted(items, key=lambda it: quality[it], reverse=True)[:3])

    ev = _noisy_eval_factory(quality, deceptive=False)
    res = halving.successive_halving(items, ev, validity_guard=True, min_rank_corr=0.3,
                                     rng=np.random.default_rng(0))
    # the true best survives to the end; top-3 survive the cheap screen
    assert quality[res.survivors[0]] == 15.0, res.survivors
    screened = set(res.rungs[1].evaluated)
    assert true_top3 <= screened, true_top3 - screened
    # unbiased cheap rung is a VALID ranker
    assert res.validity["cheap_screen"] > 0.5, res.validity
    assert not any("cheap_screen" in w for w in res.warnings)

    # a DECEPTIVE cheap rung is flagged by the rank-validity hook
    ev_bad = _noisy_eval_factory(quality, deceptive=True)
    corr_bad = halving.check_rank_validity(items, ev_bad, halving.default_ladder()[0],
                                           halving.default_ladder()[-1])
    assert corr_bad < 0.0, corr_bad
    res_bad = halving.successive_halving(items, ev_bad, validity_guard=True, min_rank_corr=0.3,
                                         rng=np.random.default_rng(0))
    assert any("cheap_screen" in w for w in res_bad.warnings), res_bad.warnings
    print(f"ok  4. halving promotes true top-k (best survives); rank-validity hook: "
          f"valid corr={res.validity['cheap_screen']:.2f}, deceptive corr={corr_bad:.2f} flagged")


# --------------------------------------------------------------------------- #
# 5. hierarchical refinement respects the L3 gate
# --------------------------------------------------------------------------- #
def test_l3_gate_respected():
    m1 = SS.families["M1"]
    m4 = SS.families["M4"]

    # default: gate CLOSED -> no L3 for anyone
    ev0 = GateEvidence()
    assert refine.l3_candidates(m1, ev0, SS) == []
    assert refine.l3_candidates(m4, ev0, SS) == []

    # full evidence: M1 per-edge sign unlocks (INFERRED receptor table exists);
    # M4 per-edge efficacy STAYS LOCKED (worm-data-blocked), even with all gates passed.
    ev1 = GateEvidence(identifiable_heldout=True, predictive_value_vs_control=True)
    m1_plans = refine.l3_candidates(m1, ev1, SS)
    m4_plans = refine.l3_candidates(m4, ev1, SS)
    assert [p.entry for p in m1_plans] == ["per_edge_sign"], m1_plans
    assert m4_plans == [], "M4 per-edge efficacy must stay locked (worm-blocked)"

    # expand_l3 is the ONLY path to L3 content; closed gate yields nothing
    parent = candidates.generate_initial(SS, n=1, seed=1)[0]
    assert refine.expand_l3(parent, m4, ev1, SS) == []
    opened = refine.expand_l3(parent, m1, ev1, SS)
    assert len(opened) == 1 and "per_edge_sign" in opened[0].l3
    assert "COMPUTATIONAL" in opened[0].l3["per_edge_sign"]["label"]

    # the full staged driver with default evidence produces ZERO L3 and a DIVERSE L1 frontier
    report = refine.hierarchical_search(bowl_objective, SS, l1_top_k=3, l2_budget=16, seed=0)
    assert report.l3_unlocked == {}, report.l3_unlocked
    # structurally-different families kept in contention (both gap-on and gap-off present, etc.)
    gap_states = {st["gap_junction"] for st in report.l1.frontier}
    assert gap_states == {True, False}, "L1 frontier collapsed a structural family"
    print("ok  5. L3 gate respected (closed by default; M1 opens on evidence, M4 stays "
          "worm-locked); L1 frontier keeps diverse families")


# --------------------------------------------------------------------------- #
# 6. lineage reproducibility + integrity
# --------------------------------------------------------------------------- #
def test_lineage_reproducible(tmp_path=None):
    a = candidates.generate_initial(SS, n=24, seed=7)
    b = candidates.generate_initial(SS, n=24, seed=7)
    assert [c.id for c in a] == [c.id for c in b], "ids not reproducible under fixed seed"
    assert [c.parent_id for c in a] == [c.parent_id for c in b]
    assert all(c.verify() for c in a), "a content hash failed to verify"
    # a different seed yields a different design
    d = candidates.generate_initial(SS, n=24, seed=8)
    assert [c.id for c in a] != [c.id for c in d]
    # child lineage records parent + preserves root
    child = a[0].child(origin="refine", params={**a[0].params})
    assert child.parent_id == a[0].id and child.root_id == a[0].root_id
    assert child.generation == a[0].generation + 1
    # JSON round-trip
    import tempfile
    path = os.path.join(tempfile.gettempdir(), "wpE_lineage_test.json")
    lineage.save_candidates(a, path)
    r = lineage.load_candidates(path)
    assert [c.id for c in r] == [c.id for c in a] and all(c.verify() for c in r)
    print(f"ok  6. lineage reproducible under seed + content-verifies + JSON round-trips "
          f"({len(a)} candidates)")


# --------------------------------------------------------------------------- #
# 7. interaction search recovers an injected interaction
# --------------------------------------------------------------------------- #
def test_interaction_recovered():
    pairs = [
        ("gsyn_exc", "gsyn_inh"),   # the PLANTED strong interaction
        ("gsyn_exc", "ggap"),
        ("Gl", "kw"),
        ("gsyn_exc", "pooling_regime"),
    ]
    ranked = interactions.rank_interactions(interaction_objective, pairs, SS)
    top = ranked[0]
    assert {top.dim_a, top.dim_b} == {"gsyn_exc", "gsyn_inh"}, (top.dim_a, top.dim_b)
    assert top.abs_effect > 3.0, top.abs_effect           # the planted 4*a*b contrast
    # the planted interaction dominates the non-interacting pairs
    assert top.abs_effect > 5 * ranked[1].abs_effect, (top.abs_effect, ranked[1].abs_effect)
    assert "COMPUTATIONAL" in top.label
    # and the WP-D concrete pairs all resolve to real dims (engine consumes the ranked set)
    wpd = interactions.rank_interactions(interaction_objective, interactions.wpd_interaction_pairs(), SS)
    assert len(wpd) == len(interactions.wpd_interaction_pairs())
    print(f"ok  7. interaction recovered: top={top.dim_a} x {top.dim_b} "
          f"|effect|={top.abs_effect:.2f} (next={ranked[1].abs_effect:.2f}), labelled COMPUTATIONAL")


# --------------------------------------------------------------------------- #
# optional: live modular-layer baseline cross-check (only where torch is importable)
# --------------------------------------------------------------------------- #
def test_baseline_matches_modular_contract_if_torch():
    here = os.path.dirname(os.path.abspath(__file__))
    sys.path.insert(0, os.path.normpath(os.path.join(here, "..", "EXP-WORM", "modular")))
    try:
        from contracts import ModuleConfig  # noqa
    except Exception as e:  # torch absent in this CPU env — contract is checked via the literal
        print(f"skip  (modular cross-check): {type(e).__name__} (torch absent; literal used)")
        return
    assert space.BASELINE_ENABLED_FIELDS == ModuleConfig.baseline().enabled_fields()
    print("ok  (modular cross-check): BASELINE_ENABLED_FIELDS == ModuleConfig.baseline()")


ALL_TESTS = [
    test_space_consumes_searchable_now_and_staging,
    test_candidate_generation_respects_contract,
    test_bo_beats_random,
    test_successive_halving_promotes_top_k,
    test_l3_gate_respected,
    test_lineage_reproducible,
    test_interaction_recovered,
    test_baseline_matches_modular_contract_if_torch,
]


if __name__ == "__main__":
    failed = 0
    for t in ALL_TESTS:
        try:
            t()
        except AssertionError as e:
            failed += 1
            print(f"FAIL {t.__name__}: {e}")
        except Exception as e:  # noqa
            failed += 1
            print(f"ERROR {t.__name__}: {type(e).__name__}: {e}")
    print("=" * 72)
    print(f"{len(ALL_TESTS) - failed}/{len(ALL_TESTS)} passed")
    sys.exit(1 if failed else 0)
