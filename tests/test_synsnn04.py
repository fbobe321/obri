"""Real assertions for EXP-SYNSNN04 (Adaptive-Fidelity Divergence Test).

Two layers:
  (1) offline numeric safeguards of the primitives (no DB, no network): the degenerate configs share an
      identical MEAN content but have MONOTONICALLY DIFFERENT per-trial VARIANCE; the shared TM short-term
      plasticity gain is config-independent; a pure-timing STDP rule is amplitude-blind (identical output for
      different content) while the calcium rule is content/variance-sensitive.
  (2) committed-result assertions on result_synsnn04.json: baseline FUNCTIONAL equivalence of the configs
      (Dim 1); matched-state NOISE-FLOOR control present; >=3 plasticity families; held-out protocol tested;
      divergence-vs-noise-floor computed WITH UNCERTAINTY (bootstrap CIs); hidden-param-vs-modeling-choice
      analysis present; honesty labels incl. in-silico!=biological + no-divergence!=irrelevant + Neuralink=hypothesis.

Run: .venv/bin/python -m pytest tests/test_synsnn04.py -q
"""
import os, json
import numpy as np
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = os.path.join(ROOT, "experiments", "EXP-SYNSNN04", "exp_synsnn04.py")
RESULT = os.path.join(ROOT, "experiments", "EXP-SYNSNN04", "result_synsnn04.json")

spec = importlib.util.spec_from_file_location("exp_synsnn04", EXP)
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)

with open(RESULT) as f:
    R = json.load(f)


# ----------------------------- (1) offline numeric safeguards -----------------------------
def test_configs_share_mean_but_differ_in_variance():
    """Degeneracy by construction: identical n*Pr*q (mean) but monotonically different content variance."""
    stats = M.config_stats()
    products = [s["n_Pr_product"] for s in stats]
    assert np.allclose(products, products[0], rtol=1e-9), "n*Pr product must be identical (equal mean)"
    qs = [s["q"] for s in stats]
    assert np.allclose(qs, qs[0]), "quantal size q identical -> identical mean amplitude n*Pr*q"
    vs = [s["var_content"] for s in stats]
    assert vs == sorted(vs), "content variance must increase monotonically across the n/Pr factorization"
    assert vs[-1] > 2.5 * vs[0], "high-n(Poisson) vs low-n(sub-Poisson) variance must differ substantially"


def test_shared_STP_gain_is_config_independent():
    """The Tsodyks-Markram short-term plasticity gain is shared -> STP fingerprint identical across configs."""
    pre = np.array([0.0, 20.0, 40.0, 60.0, 80.0])
    g1 = M.stp_gain_sequence(pre)
    g2 = M.stp_gain_sequence(pre)
    assert np.allclose(g1, g2)
    assert g1[1] < g1[0], "depression: later pulses have lower gain (a real STP fingerprint)"


def test_empirical_mean_equal_variance_differs():
    """Monte-Carlo: two extreme configs give equal mean content but different variance at matched gain."""
    gains = M.stp_gain_sequence(np.array([50.0]))
    means, vars = [], []
    for (_, n, pr) in [M.CONFIGS[0], M.CONFIGS[-1]]:
        rng = np.random.default_rng(1)
        c = np.array([M.draw_release(n, pr, gains, rng)[1][0] for _ in range(8000)])
        means.append(c.mean()); vars.append(c.var())
    assert abs(means[0] - means[1]) < 0.05 * means[0], "means must match within MC noise"
    assert vars[1] > 1.3 * vars[0], "high-n config must have larger per-trial variance"


def test_pair_stdp_is_amplitude_blind_calcium_is_not():
    """Pure-timing pair-STDP ignores content; the calcium rule reads it (mechanistic basis of divergence)."""
    proto = M.make_protocol("train_LTP_dt+10_5Hz")
    rng = np.random.default_rng(0)
    low = np.full(len(proto["pre"]), 0.3)     # low, uniform content
    high = np.full(len(proto["pre"]), 2.0)    # high, uniform content
    w_lo = M.rule_pair_stdp(proto, low, rng)
    w_hi = M.rule_pair_stdp(proto, high, rng)
    assert abs(w_lo - w_hi) < 1e-9, "pair-STDP must be amplitude/content-blind under clamped post"
    r_lo = M.rule_calcium(proto, low, np.random.default_rng(0))
    r_hi = M.rule_calcium(proto, high, np.random.default_rng(0))
    assert abs(r_lo - r_hi) > 1e-3, "calcium rule output must depend on content (release-sensitive)"


# ----------------------------- (2) committed-result assertions -----------------------------
def test_dim1_baseline_functional_equivalence():
    d1 = R["fidelity_dim1_functional_equivalence"]
    assert d1["mean_equivalent_within_MC_noise"] is True
    assert d1["STP_matched_within_tolerance"] is True
    # the HIDDEN difference (per-trial CV) must actually differ across configs
    cvs = list(d1["HIDDEN_difference_variance_cv"].values())
    assert max(cvs) > min(cvs) * 1.2, "configs must be genuinely degenerate-but-different (variance differs)"


def test_matched_state_noise_floor_control_present():
    for rname, pblocks in R["fidelity_dim2_divergence"].items():
        for pk, blk in pblocks.items():
            assert "noise_floor" in blk and "noise_floor_CI" in blk, "matched-state floor must be reported"
            assert blk["divergence_cross"] >= 0 and blk["noise_floor"] >= 0


def test_at_least_three_plasticity_families_cited_and_verified():
    rules = set(R["fidelity_dim2_divergence"].keys())
    assert len(rules) >= 3, "need >=3 plasticity-rule families"
    cites = R["plasticity_rules_cited"]
    families = {c["family"] for c in cites}
    assert any("calcium" in f for f in families), "the calcium-based family (key mechanism) must be present"
    # every cited rule carries a DOI and a verification flag
    for c in cites:
        assert c.get("doi"), "each plasticity citation must carry a DOI"
        assert c.get("verified") == "OpenAlex", "each citation must be flagged OpenAlex-verified"


def test_held_out_protocol_tested():
    protos = set()
    for pblocks in R["fidelity_dim2_divergence"].values():
        protos.update(pblocks.keys())
    train = {p for p in protos if p.startswith("train")}
    held = {p for p in protos if p.startswith("heldout")}
    assert train and len(held) >= 2, "must test a training protocol AND >=2 held-out protocols"


def test_divergence_vs_floor_with_uncertainty():
    """Divergence computed with CIs; and the headline contrast holds: Ca/release rules exceed the floor on
    the training protocol while pure-timing rules sit AT the floor (uncertainty-quantified)."""
    dv = R["fidelity_dim2_divergence"]
    # uncertainty present everywhere
    for pblocks in dv.values():
        for blk in pblocks.values():
            assert len(blk["divergence_cross_CI"]) == 2 and len(blk["noise_floor_CI"]) == 2
    tp = "train_LTP_dt+10_5Hz"
    assert dv["calcium_GraupnerBrunel2012"][tp]["exceeds_floor"] is True
    assert dv["release_dep_CostaFroemke2015"][tp]["exceeds_floor"] is True
    assert dv["pair_stdp_BiPoo1998"][tp]["exceeds_floor"] is False
    assert dv["triplet_PfisterGerstner2006"][tp]["exceeds_floor"] is False
    # Ca-sensitive divergence must be clearly above floor (ratio well > 1)
    assert dv["calcium_GraupnerBrunel2012"][tp]["ratio_cross_over_floor"] > 2.0


def test_heldout_generalization_present():
    dv = R["fidelity_dim2_divergence"]
    held = [p for p in dv["calcium_GraupnerBrunel2012"] if p.startswith("heldout")]
    # divergence must GENERALIZE: at least one Ca-sensitive rule exceeds the floor on at least one held-out
    gen = any(dv[r][p]["exceeds_floor"] for r in ("calcium_GraupnerBrunel2012", "release_dep_CostaFroemke2015")
              for p in held)
    assert gen, "divergence must generalize beyond the training protocol to >=1 held-out protocol"


def test_hidden_param_vs_modeling_choice_analysis_present():
    mc = R["hidden_param_vs_modeling_choice"]
    assert "scaling_with_n_over_Pr" in mc and "calcium_hyperparameter_sweep" in mc
    assert "timing_rule_hyperparameter_sweep" in mc
    assert "modeling_choice_probe_content_gated_post" in mc
    sc = mc["scaling_with_n_over_Pr"]
    # divergence SCALES with the hidden parameter for the Ca/release-sensitive rules, NOT for timing rules
    assert sc["calcium_GraupnerBrunel2012"]["scales_with_hidden_param"] is True
    assert sc["release_dep_CostaFroemke2015"]["scales_with_hidden_param"] is True
    assert sc["pair_stdp_BiPoo1998"]["scales_with_hidden_param"] is False
    assert sc["triplet_PfisterGerstner2006"]["scales_with_hidden_param"] is False
    # timing rules stay at the floor across their whole hyperparameter sweep
    assert mc["timing_rule_stays_at_floor_fraction"] == 1.0
    assert "verdict" in mc


def test_three_fidelity_comparison_present():
    tf = R["three_fidelity_comparison"]
    assert "dim1_functional" in tf and "dim2_adaptive_PIVOTAL" in tf and "dim3_parameter" in tf
    assert "pivotal_cell_answer" in tf and len(tf["pivotal_cell_answer"]) > 20


def test_decision_gate_reading_present_not_acted():
    g = R["decision_gate_READING_only"]
    assert "reading" in g and "do_not_act" in g
    assert "diverges_robustly_and_scales" in g


def test_honesty_labels_required_three():
    h = " ".join(R["honesty"]).lower()
    assert "in-silico" in h and "biological" in h, "must state in-silico != biological"
    assert "irrelevant" in h, "must state no-divergence != parameters-irrelevant"
    assert "neuralink" in h and "hypothesis" in h, "Neuralink must be labeled a (secondary) hypothesis"
    # the no-divergence-conditionality must be explicit
    assert "tested" in h, "equivalence must be scoped to the tested rules/conditions"
