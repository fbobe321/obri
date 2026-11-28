"""Real assertions for EXP-CKPT-MIN01 (Minimum Sufficient Checkpoint of a synapse).

Two layers:
  (1) offline numeric safeguards of the primitives (no DB, no network): checkpoint reps C0..C4 serialize to
      strictly growing byte sizes and round-trip exactly; the variance-blind restoration (<C2) feeds the MEAN
      content while C2+ draws the correct per-trial release variance; the parameterized TM STP gain restored
      from the checkpoint dynamic state reproduces the continuation that a rest-state restore does not; a
      timing rule is amplitude-blind while the calcium rule reads content.
  (2) committed-result assertions on result_ckptmin01.json: C0-C4 serialized (growing sizes); PREDECLARED pass
      thresholds present; functional (fingerprint + continuation) and adaptive (fresh + mid-learning) fidelity
      computed with bootstrap CIs; restore-vs-reset controls present; smallest-passing-C identified PER family;
      the SYNSNN04 expectation tested straight (C0 mean-only and C1 +STP FAIL adaptive under Ca/release, C2
      passes; timing rules variance-independent); honesty labels incl. in-silico!=biological + family-
      conditional + negatives preserved.

Run: .venv/bin/python -m pytest tests/test_ckptmin01.py -q
"""
import os, json
import numpy as np
import importlib.util

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
EXP = os.path.join(ROOT, "experiments", "EXP-CKPT-MIN01", "exp_ckptmin01.py")
RESULT = os.path.join(ROOT, "experiments", "EXP-CKPT-MIN01", "result_ckptmin01.json")

spec = importlib.util.spec_from_file_location("exp_ckptmin01", EXP)
M = importlib.util.module_from_spec(spec)
spec.loader.exec_module(M)

with open(RESULT) as f:
    R = json.load(f)

REPS = ["C0", "C1", "C2", "C3", "C4"]


# ----------------------------- (1) offline numeric safeguards -----------------------------
def test_checkpoint_reps_serialize_growing_and_roundtrip():
    """Each rep C0..C4 is a strict superset; JSON round-trips exactly; byte size grows strictly."""
    full = dict(M.GT, u=0.6, x=0.3, c=1.2, t=150.0, rho=0.73, w=0.61)
    sizes, fields = [], []
    for r in REPS:
        blob, nbytes = M.serialize_checkpoint(r, full)             # asserts round-trip internally
        sizes.append(nbytes); fields.append(set(blob.keys()))
    assert sizes == sorted(sizes) and len(set(sizes)) == len(sizes), "byte sizes must grow strictly C0<..<C4"
    for i in range(len(REPS) - 1):
        assert fields[i] < fields[i + 1], "each rep must be a strict superset of the previous"
    # C0 has only mean strength; C2 adds release stats; C4 adds the learned plasticity state
    assert fields[0] == {"rep", "mean_strength"}
    assert {"n", "Pr"} <= fields[2] and not ({"n", "Pr"} & fields[1]), "release stats appear at C2, not C1"
    assert {"rho", "w"} <= fields[4] and not ({"rho", "w"} & fields[3]), "learned plasticity state appears at C4"


def test_variance_blind_below_C2_correct_variance_at_C2():
    """<C2 restoration feeds the deterministic MEAN content (variance-blind); C2+ draws correct variance."""
    pre = np.array([50.0, 70.0, 90.0, 110.0, 130.0])
    blind = np.array([M.rep_release_content("C1", pre, np.random.default_rng(s)) for s in range(400)])
    stoch = np.array([M.rep_release_content("C2", pre, np.random.default_rng(s)) for s in range(400)])
    # identical MEAN content (functionally equivalent), but C2 has real per-trial variance and C1 has none
    assert np.allclose(blind.var(axis=0), 0.0), "variance-blind reps must have ZERO per-trial variance"
    assert stoch.var(axis=0).mean() > 0.1, "C2 (release stats) must inject real per-trial variance"
    assert abs(blind.mean() - stoch.mean()) < 0.05 * blind.mean(), "means must match (degenerate for the mean)"


def test_dynamic_state_restore_reproduces_continuation():
    """Restoring the TM dynamic state (C3) reproduces the immediate continuation that a rest restore (C2) does not."""
    burnin = np.array([50.0, 70.0, 90.0, 110.0, 130.0, 150.0])
    _, x_bi, u_bi = M.stp_gain_seq(burnin, M.GT["U"], M.GT["tau_rec"], M.GT["tau_fac"])
    ckpt = dict(u=float(u_bi), x=float(x_bi), c=1.2, t=150.0)
    cont = 150.0 + 20.0 * np.arange(1, 7)
    gt = M.gt_mean_gain_trace(cont, ckpt_state=ckpt)
    # fidelity target is the MEAN (expected) response -> average the stochastic reps over seeds
    c3 = np.mean([M.rep_release_content("C3", cont, np.random.default_rng(s), ckpt_state=ckpt)
                  for s in range(3000)], axis=0)   # restores u,x
    c2 = np.mean([M.rep_release_content("C2", cont, np.random.default_rng(s), ckpt_state=ckpt)
                  for s in range(3000)], axis=0)   # ignores u,x (rest state)
    assert M.nrmse(c3, gt) < 0.1, "C3 (dynamic state) must reproduce the mean continuation"
    assert M.nrmse(c2, gt) > 5 * M.nrmse(c3, gt), "C2 (rest dynamic state) must MISS the continuation"


def test_calcium_reads_content_timing_is_blind():
    """Mechanistic basis of the adaptive split: calcium reads content variance; pair-STDP is amplitude-blind."""
    proto = M.make_protocol("train_LTP_dt+10_5Hz")
    lo = np.full(len(proto["pre"]), 0.3); hi = np.full(len(proto["pre"]), 2.0)
    assert abs(M.rule_pair_stdp(proto, lo, np.random.default_rng(0)) -
               M.rule_pair_stdp(proto, hi, np.random.default_rng(0))) < 1e-9
    assert abs(M.rule_calcium(proto, lo, np.random.default_rng(0), M.CA_HP) -
               M.rule_calcium(proto, hi, np.random.default_rng(0), M.CA_HP)) > 1e-3


def test_calcium_integrator_restores_learned_efficacy():
    """A mid-learning checkpoint: restoring rho (C4) reproduces the uninterrupted trajectory; resetting it does not."""
    proto = M.make_protocol("train_LTP_dt+10_5Hz")
    content = M.rep_release_content("C4", proto["pre"], np.random.default_rng(1))
    t_split = float(proto["pre"][len(proto["pre"]) // 2])
    rho_full, _, rec = M.calcium_integrate(proto["pre"], proto["post"], content, M.CA_HP,
                                           record_t=t_split, tmax=proto["tmax"])
    c_mid, rho_mid = rec
    rho_c4, _, _ = M.calcium_integrate(proto["pre"], proto["post"], content, M.CA_HP,
                                       init_c=c_mid, init_rho=rho_mid, start_t=t_split, tmax=proto["tmax"])
    rho_c3, _, _ = M.calcium_integrate(proto["pre"], proto["post"], content, M.CA_HP,
                                       init_c=c_mid, init_rho=M.GB["rho0"], start_t=t_split, tmax=proto["tmax"])
    assert abs(rho_c4 - rho_full) < 1e-3, "restoring the learned efficacy (C4) reproduces the trajectory"
    assert abs(rho_c3 - rho_full) > 50 * abs(rho_c4 - rho_full), "resetting rho (C3) loses the learning"


# ----------------------------- (2) committed-result assertions -----------------------------
def test_reps_serialized_with_growing_sizes():
    cs = R["checkpoint_serialization"]
    sizes = [cs["byte_sizes"][r] for r in REPS]
    assert sizes == sorted(sizes) and len(set(sizes)) == 5, "committed byte sizes must grow strictly C0..C4"
    assert cs["round_trip_exact"] is True


def test_predeclared_thresholds_present_and_frozen():
    t = R["predeclared_thresholds"]
    assert t["PASS_FRAC"] == 0.80 and "FROZEN" in t
    assert "recovery_definition" in t and t["adaptive_baseline"].startswith("C1")
    assert "degeneracy_guard" in t


def test_functional_fidelity_with_CIs_and_resets():
    ff = R["functional_fidelity"]
    for nm, reset, smallest in [("fingerprint_from_rest", "C0", "C1"),
                                ("immediate_continuation_from_checkpoint", "C2", "C3")]:
        c = ff[nm]
        assert c["reset_control"] == reset, "each functional criterion must declare its restore-vs-reset control"
        for r in REPS:
            assert len(c["per_rep"][r]["recovery_CI"]) == 2, "recovery must carry a bootstrap CI"
        assert c["smallest_passing"] == smallest
    # release statistics give NO functional-mean gain (n,Pr degenerate for the mean) -- a preserved NEGATIVE
    assert ff["release_stats_give_no_functional_gain"] is True
    # fingerprint: C0 fails, C1 passes
    fp = ff["fingerprint_from_rest"]["per_rep"]
    assert fp["C0"]["passes"] is False and fp["C1"]["passes"] is True
    # continuation: C1/C2 (rest dynamic state) fail, C3 passes
    ct = ff["immediate_continuation_from_checkpoint"]["per_rep"]
    assert ct["C2"]["passes"] is False and ct["C3"]["passes"] is True


def test_adaptive_fidelity_family_conditional_with_CIs():
    """The SYNSNN04 expectation, tested straight: under Ca/release rules C0 (mean-only) and C1 (+STP) FAIL
    adaptive fidelity while C2 (+release stats) passes; under timing rules learning is variance-independent."""
    af = R["adaptive_fidelity_fresh"]
    fams = set(af.keys())
    assert len(fams) >= 3, "must test >=3 plasticity-rule families"
    ca_rel = [f for f in fams if af[f]["kind"] == "ca_release"]
    timing = [f for f in fams if af[f]["kind"] == "timing"]
    assert ca_rel and timing, "both Ca/release AND timing families required"
    for proto in ["heldout_LTD", "train_LTP"]:
        for f in ca_rel:
            blk = af[f][proto]
            for r in REPS:
                assert len(blk["per_rep"][r]["recovery_CI"]) == 2, "adaptive recovery must carry CIs"
            assert blk["per_rep"]["C0"]["passes"] is False, f"{f}: C0 (mean-only) must FAIL adaptive"
            assert blk["per_rep"]["C1"]["passes"] is False, f"{f}: C1 (+STP) must FAIL adaptive (omits variance)"
            assert blk["per_rep"]["C2"]["passes"] is True, f"{f}: C2 (+release stats) must PASS adaptive"
            assert blk["smallest_passing"] == "C2"
            assert blk["state_independent_variance_blind_suffices"] is False
        for f in timing:
            blk = af[f][proto]
            assert blk["state_independent_variance_blind_suffices"] is True, "timing learning is variance-independent"
            assert blk["smallest_passing"] == "C0"


def test_adaptive_midlearning_requires_C4():
    m = R["adaptive_fidelity_midlearning_continuation"]
    e = m["err_vs_uninterrupted"]
    assert e["C4_with_learned_rho"] < 0.05 * e["C3_dyn_only_rho_reset"], "learned efficacy (C4) must be required"
    assert m["C4_required"] is True


def test_smallest_sufficient_checkpoint_per_family():
    mn = R["minimum_sufficient_checkpoint_per_family"]
    assert len(mn) >= 3, "minimum must be reported PER family"
    for f, v in mn.items():
        assert v["minimum_sufficient_checkpoint"] in REPS
        if v["family_kind"] == "timing":
            assert v["minimum_sufficient_checkpoint"] == "C1", "timing minimum = C1 (functional binds)"
        else:
            assert v["minimum_sufficient_checkpoint"] == "C2", "Ca/release minimum = C2 (release variance needed)"
    hl = R["headline"]
    assert hl["minimum_is_family_conditional"] is True
    assert all(hl["under_ca_release_mean_only_C0_fails_adaptive"].values())
    assert all(hl["under_ca_release_plus_STP_C1_fails_adaptive"].values())
    assert all(hl["under_ca_release_plus_release_stats_C2_passes_adaptive"].values())


def test_honesty_labels_required():
    h = " ".join(R["honesty"]).lower()
    assert "in-silico" in h and "biological" in h, "must state in-silico != biological"
    assert "not universal" in h or "family-conditional" in h, "minimum must be scoped (not universal)"
    assert "negative" in h, "preserved negatives must be labeled"
    assert "predeclared" in h and "frozen" in h, "frozen predeclared thresholds must be stated"
