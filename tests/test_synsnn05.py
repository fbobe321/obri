"""Real assertions for EXP-SYNSNN05 (Homeostasis + prolonged-learning robustness of the SYNSNN04 divergence).

Two layers:
  (1) offline numeric safeguards of the NEW primitives (no DB, no network): the prolonged learner carries
      synaptic state across epochs via the additive SYNSNN04 initial-state override; the homeostatic
      set-point (operating point) is config-INDEPENDENT; the homeostasis controller reads only the scalar
      efficacy (config-blind); feeding the config-independent EXPECTED content removes the variance channel.
  (2) committed-result assertions on result_synsnn05.json: baseline FUNCTIONAL equivalence (Dim 1);
      matched-state NOISE-FLOOR control present everywhere; homeostasis present (>=2 biological families,
      Crossref-verified) WITH a with/without comparison; effect size reported via z + bootstrap CIs (NOT
      just the seed-dependent x-floor ratio); hidden-parameter-vs-artifact check (scales with release
      variance; collapses under config-independent expected content); honesty labels.

Run: .venv/bin/python -m pytest tests/test_synsnn05.py -q
"""
import os, json
import numpy as np
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = os.path.join(ROOT, "experiments", "EXP-SYNSNN05", "exp_synsnn05.py")
RESULT = os.path.join(ROOT, "experiments", "EXP-SYNSNN05", "result_synsnn05.json")

spec = importlib.util.spec_from_file_location("exp_synsnn05", EXP)
E = importlib.util.module_from_spec(spec)
spec.loader.exec_module(E)
M = E.M  # reused SYNSNN04 module

with open(RESULT) as f:
    R = json.load(f)

TP = "train_LTP_dt+10_5Hz"
CA = "calcium_GraupnerBrunel2012"
REL = "release_dep_CostaFroemke2015"


# ----------------------------- (1) offline numeric safeguards -----------------------------
def test_reuses_synsnn04_machinery():
    """SYNSNN05 must REUSE the SYNSNN04 degenerate configs + release + plasticity rules (not rebuild)."""
    assert E.CONFIGS is M.CONFIGS, "configs must be the SYNSNN04 configs"
    assert E.RULES is M.RULES, "plasticity rules must be the SYNSNN04 rules"
    stats = M.config_stats()
    vs = [s["var_content"] for s in stats]
    assert vs == sorted(vs) and vs[-1] > 2.5 * vs[0], "degenerate configs: monotone, differing release variance"


def test_state_is_carried_across_epochs():
    """The additive initial-state override lets efficacy be CARRIED across epochs (prolonged learning)."""
    proto = M.make_protocol(TP)
    rng = np.random.default_rng(0)
    content = np.full(len(proto["pre"]), 1.0)
    w1 = M.rule_release_dep(proto, content, rng, {"w0": 0.5})
    w2 = M.rule_release_dep(proto, content, rng, {"w0": w1})   # carry: start from w1
    w_fresh = M.rule_release_dep(proto, content, rng, {"w0": 0.5})
    assert abs(w1 - w_fresh) < 1e-12, "default-preserving: w0=0.5 reproduces the baseline"
    assert abs(w2 - w1) > 0, "carrying state across a second epoch changes the weight (learning accumulates)"
    # calcium carries the bistable efficacy rho
    r1 = M.rule_calcium(proto, content, np.random.default_rng(0), {"rho0": 0.5})
    r2 = M.rule_calcium(proto, content, np.random.default_rng(0), {"rho0": r1})
    assert abs(r2 - r1) > 0, "calcium efficacy rho must carry across epochs"


def test_operating_point_is_config_independent():
    """The homeostatic set-point (operating point under EXPECTED release) must NOT depend on n/Pr."""
    proto = M.make_protocol(TP)
    op = E.operating_point(proto, CA, M.rule_calcium, 10)
    assert 0.0 <= op <= 1.0
    # deterministic expected content is identical across configs -> feeding it yields identical efficacy
    gains = M.stp_gain_sequence(proto["pre"])
    outs = []
    for (_, n, pr) in [M.CONFIGS[0], M.CONFIGS[-1]]:
        s = E.INIT
        for _ in range(10):
            s = M.rule_calcium(proto, gains, None, {"rho0": s})
        outs.append(s)
    assert abs(outs[0] - outs[1]) < 1e-12, "operating point is config-independent (homeostasis cannot encode n/Pr)"
    assert abs(outs[0] - op) < 1e-12


def test_homeostasis_is_config_blind_and_present():
    """Homeostasis reads only the scalar efficacy; modes include the two biological families + 'off'."""
    assert "off" in E.MODES and E.MODES["off"]["beta"] == 0.0
    assert "scaling_slow_Turrigiano" in E.MODES and "fastrate_ZenkeGerstner" in E.MODES
    assert E.MODES["scaling_slow_Turrigiano"]["beta"] > 0 and E.MODES["fastrate_ZenkeGerstner"]["beta"] > 0
    # config-blindness: with homeostasis OFF, two configs fed the SAME deterministic content give identical
    # efficacy -> the controller never sees n/Pr (it only ever sees the scalar efficacy / set-point).
    proto = M.make_protocol(TP)
    op = E.operating_point(proto, CA, M.rule_calcium, 5)
    a = E.learn_prolonged(2, 0.75, proto, CA, M.rule_calcium, 1, "scaling_slow_Turrigiano", 5, op,
                          content_mode="deterministic_mean")
    b = E.learn_prolonged(150, 0.01, proto, CA, M.rule_calcium, 1, "scaling_slow_Turrigiano", 5, op,
                          content_mode="deterministic_mean")
    assert abs(a - b) < 1e-12, "under config-independent content, homeostasis treats all configs identically"


def test_deterministic_content_removes_variance_channel():
    """Feeding EXPECTED content (config-independent) must erase the cross-config efficacy difference."""
    proto = M.make_protocol(TP)
    op = E.operating_point(proto, CA, M.rule_calcium, 5)
    det = [E.learn_prolonged(n, pr, proto, CA, M.rule_calcium, 7, "off", 5, op, content_mode="deterministic_mean")
           for (_, n, pr) in M.CONFIGS]
    assert np.std(det, ddof=1) < 1e-9, "deterministic expected content -> no hidden variance -> no divergence"


# ----------------------------- (2) committed-result assertions -----------------------------
def test_dim1_baseline_functional_equivalence():
    d1 = R["fidelity_dim1_functional_equivalence"]
    assert d1["mean_equivalent_within_MC_noise"] is True
    assert d1["STP_matched_within_tolerance"] is True
    cvs = list(d1["HIDDEN_difference_variance_cv"].values())
    assert max(cvs) > min(cvs) * 1.2, "configs genuinely degenerate-but-different (release variance differs)"


def test_matched_state_noise_floor_control_present_everywhere():
    for rname, modeb in R["prolonged_divergence_by_mode"].items():
        for mode, pb in modeb.items():
            for pk, blk in pb.items():
                assert "noise_floor" in blk and "noise_floor_CI" in blk, "matched-state floor must be reported"
                assert blk["divergence_cross"] >= 0 and blk["noise_floor"] >= 0
                assert len(blk["noise_floor_CI"]) == 2


def test_prolonged_learning_is_many_more_epochs():
    assert R["prolonged_epochs"] >= 10 and R["prolonged_epochs"] > R["synsnn04_epochs_equivalent"]
    assert R["longer_horizon_epochs"] >= R["prolonged_epochs"]
    # horizon trajectory present, spanning E=1 (~SYNSNN04) to the longest horizon
    tr = R["calcium_horizon_trajectory"]
    assert tr["epochs"][0] == 1 and tr["epochs"][-1] >= 20


def test_homeostasis_present_with_verified_citations():
    cites = R["homeostasis_rules_cited"]
    assert len(cites) >= 2
    for c in cites:
        assert c.get("doi"), "each homeostasis citation must carry a DOI"
        assert c.get("verified") == "Crossref", "each homeostasis citation must be flagged Crossref-verified"
    fams = " ".join(c["family"] for c in cites).lower()
    assert "scaling" in fams and "rate" in fams, "both synaptic scaling and a rate-detector form must be cited"
    hd = R["homeostasis_design"]
    assert hd["config_blind"] is True and hd["set_point_is_config_independent"] is True


def test_with_vs_without_homeostasis_comparison_present():
    """A with/without comparison must exist, keyed on the robust calcium rule, reporting the restore flag."""
    w = R["with_vs_without_homeostasis"]
    assert "per_rule_train" in w
    comp = w["per_rule_train"][CA]
    assert "off" in comp and "scaling_slow_Turrigiano" in comp and "fastrate_ZenkeGerstner" in comp
    for mode in ("scaling_slow_Turrigiano", "fastrate_ZenkeGerstner"):
        assert "homeostasis_restores_equivalence" in comp[mode]
        assert "divergence_retained_fraction" in comp[mode]
    assert "biological_homeostasis_restored_equivalence" in R["verdict"]


def test_effect_size_via_z_and_CI_not_just_ratio():
    """Every divergence block must report divergence_cross + bootstrap CI + z (SYNSNN03/04 lesson). The KEY
    survival read is the HELD-OUT LTD protocol: the prolonged calcium divergence strictly separates from the
    matched-state floor there (bootstrap-CI separation + large z), not merely a big ratio."""
    for modeb in R["prolonged_divergence_by_mode"].values():
        for pb in modeb.values():
            for blk in pb.values():
                assert len(blk["divergence_cross_CI"]) == 2
                assert "z_vs_floor" in blk
    LTD = "heldout_LTD_dt-10_5Hz"
    ca_ltd = R["prolonged_divergence_by_mode"][CA]["off"][LTD]
    assert ca_ltd["exceeds_floor"] is True, "calcium divergence must survive prolonged learning (held-out LTD, off)"
    assert ca_ltd["z_vs_floor"] > 3.0, "effect reported as a z-separation from the matched-state floor"
    assert ca_ltd["divergence_cross_CI"][0] > ca_ltd["noise_floor_CI"][1], "bootstrap-CI separation from the floor"


def test_calcium_divergence_survives_biological_homeostasis():
    """Core result: biologically-motivated homeostasis does NOT restore equivalence; the prolonged divergence
    survives on the held-out LTD protocol under BOTH biological homeostasis modes (strict CI separation)."""
    v = R["verdict"]
    assert v["divergence_survives_prolonged_and_homeostasis_on_heldout_LTD"] is True
    hv = v["heldout_LTD_exceeds_floor_by_mode"]
    assert hv["off"] is True and hv["scaling_slow_Turrigiano"] is True and hv["fastrate_ZenkeGerstner"] is True
    assert v["variance_channel_survives_homeostasis"] is True
    assert v["biological_homeostasis_restored_equivalence"] is False, \
        "biological homeostasis must NOT restore equivalence (if it did, that negative would be reported here)"
    # with/without comparison present and keyed on held-out survival
    w = R["with_vs_without_homeostasis"]
    assert w["calcium_divergence_survives_heldout_under_both_biological_modes"] is True
    assert w["homeostasis_restored_equivalence_on_heldout"] is False


def test_hidden_param_vs_artifact_check():
    hp = R["hidden_param_vs_artifact"]
    # (a) scales with the hidden release variance for calcium, under off AND BOTH biological homeostasis modes
    sv = hp["scaling_with_variance_by_mode"][CA]
    assert sv["off"]["scales_with_hidden_param"] is True
    assert sv["scaling_slow_Turrigiano"]["scales_with_hidden_param"] is True
    assert sv["fastrate_ZenkeGerstner"]["scales_with_hidden_param"] is True
    assert hp["variance_scaling_persists_under_both_biological_homeostasis_modes"] is True
    # (b) deterministic-content probe: variance channel removed -> divergence collapses (hidden-param, not artifact)
    probe = hp["deterministic_mean_content_probe"]
    assert probe["off"]["variance_channel_confirmed"] is True, \
        "feeding config-independent expected content must collapse the divergence (hidden-param-driven, not artifact)"
    assert probe["off"]["deterministic_mean_divergence_cross"] < 1e-6, "deterministic content -> ~0 spread"


def test_strength_sweep_present_with_stability_mapping():
    sw = R["homeostasis_strength_sweep"]
    assert len(sw["sweep"]) >= 5
    betas = [s["beta"] for s in sw["sweep"]]
    assert 0.0 in betas and max(betas) >= 3.0, "sweep must span off -> strong homeostasis"
    for s in sw["sweep"]:
        assert "divergence_cross" in s and "noise_floor" in s and "z_vs_floor" in s


def test_honesty_labels_required():
    h = " ".join(R["honesty"]).lower()
    assert "in-silico" in h and "biological" in h, "must state in-silico != biological"
    assert "conditional" in h, "claims must be scoped as conditional on tested rules/conditions"
    assert "negative" in h, "a homeostasis-restores-equivalence negative must be labeled valuable"
    assert "neuralink" in h and "hypothesis" in h, "Neuralink must be a (secondary) hypothesis"
    assert "noise floor" in h and ("z" in h or "ci" in h), "effect size via z/CI vs matched-state floor stated"
