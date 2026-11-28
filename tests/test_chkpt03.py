"""Real assertions on the EXP-CHKPT03 results (C3 generalization + measured PN->KC indispensability).

These check the saved result_chkpt03.json (produced by experiments/EXP-CHKPT03/exp_chkpt03.py).
Run the experiment first; these tests do NOT recompute (keeps CI bounded) -- they assert the
scientific claims hold in the committed result.
"""
import json
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
RESULT = os.path.join(ROOT, "experiments", "EXP-CHKPT03", "result_chkpt03.json")


@pytest.fixture(scope="module")
def res():
    if not os.path.exists(RESULT):
        pytest.skip("run experiments/EXP-CHKPT03/exp_chkpt03.py first")
    with open(RESULT) as f:
        return json.load(f)


def test_scope_and_honesty(res):
    assert res["status"] == "completed"
    assert res["evidence_class"].startswith("synthetic_validation")
    assert "not_evaluable" in res["e3_biological"]
    assert res["no_external_data"] is True
    assert res["no_human_to_fly_transfer"] is True
    # no overclaiming language anywhere in the headline
    blob = json.dumps(res).lower()
    assert "mind upload" not in blob and "captured a mind" not in blob


def test_pnkc_generics_matched_class(res):
    st = res["pnkc_class_stats"]
    real, comp, inc = st["real"], st["competent_generic"], st["incompetent_null"]
    # competent generic matches the real class: same claw count + (near) same density/sparsity
    assert comp["kc_indegree_median"] == real["kc_indegree_median"]
    assert abs(comp["density"] - real["density"]) < 0.2 * real["density"]
    # incompetent null is NON-SPARSE / wrong claw count (clearly different)
    assert inc["density"] > 3 * real["density"]
    assert inc["kc_indegree_median"] > 3 * real["kc_indegree_median"]


def test_T1_minimal_reconstruction_generalizes_and_matches_full(res):
    t1 = res["results_by_rule"][res["primary_rule"]]["T1_generalization_battery"]
    # positive C3 claim: full + BOTH minimal reconstructions are overlap-graded (slope CI > 0)
    assert t1["overlap_graded_full"] is True
    assert t1["overlap_graded_minimal_fp"] is True
    assert t1["overlap_graded_minimal_2bit"] is True
    # the minimal reconstructions GENERALIZE (rank-correlation of response vs overlap is high:
    # it tracks CS+ overlap on UNSEEN odors, i.e. generalizes, not replays)
    assert t1["minimal_fp"]["gradient_spearman"]["mean"] > 0.8
    assert t1["minimal_2bit"]["gradient_spearman"]["mean"] > 0.8
    assert t1["minimal_fp"]["mean_gen_frac"]["mean"] > 0.1
    # dropping the KC->MBON identity (minimal_fp, retrained, full precision) does NOT harm the
    # generalization gradient -> it TIES the full checkpoint (paired CI includes 0)
    assert t1["minimal_fp_vs_full"]["gradient_slope"]["direction"].startswith("TIE")
    assert t1["minimal_fp_vs_full"]["mean_gen_frac"]["direction"].startswith("TIE")


def test_T2_mismatched_pnkc_breaks_the_checkpoint(res):
    t2 = res["results_by_rule"][res["primary_rule"]]["T2_pnkc_consistency"]
    # consistent reconstruction retains a clear CS+ depression (aversive -> negative pct)
    assert t2["consistent_csplus_pct"]["mean"] < -20.0
    # a MISMATCHED (but internally-valid) PN->KC collapses CS+ retention toward chance
    assert t2["mismatch_breaks_retention"] is True
    assert abs(t2["csplus_retention_frac"]["mean"]) < 0.3
    # the mismatch CS+ change is much smaller in magnitude than the consistent one
    assert abs(t2["mismatch_csplus_pct"]["mean"]) < 0.5 * abs(t2["consistent_csplus_pct"]["mean"])


def test_T3_competence_gate_and_axis_c_call(res):
    t3 = res["results_by_rule"][res["primary_rule"]]["T3_pnkc_axis_c"]
    # the competent generic must be a FAIR null: ~0 wrong-sign + beats the incompetent on specificity
    assert t3["wrong_sign_acq_of_n"]["competent"] == 0
    assert t3["competent_generic_passed_competence_gate"] is True
    assert t3["competent_vs_incompetent"]["specificity"]["direction"].startswith("A>B")
    # both real and competent arms genuinely generalize (positive gradient slope mean)
    assert t3["arms"]["real"]["gradient_slope"]["mean"] > 0
    assert t3["arms"]["competent"]["gradient_slope"]["mean"] > 0
    # a definite axis-C call was recorded (tie or counter, not left undecided)
    assert t3["axis_c_call"]
    assert (t3["axis_c_generalization_tie"] or t3["axis_c_real_beats_competent"]
            or t3["axis_c_call"].startswith("MIXED"))


def test_pnkc_indispensability_status(res):
    upd = res["pn_kc_indispensability_updated"]
    # CONSISTENCY is indispensable (measured in T2) regardless of the identity call
    assert upd["consistency"].startswith("INDISPENSABLE")
    # the headline carries the explicit T2/T3 distinction
    assert "CONSISTENT" in res["headline"]["T2_consistency"]
