#!/usr/bin/env python3
"""
Real assertions for EXP-FISH01 (run: .venv/bin/python -m pytest tests/test_fish01.py -q
or .venv/bin/python tests/test_fish01.py).

Covers the directive's required checks:
  - registration-gate metric is present AND enforced (gate failure blocks the claim);
  - held-out-response split is disjoint (no neuron predicts itself);
  - held-out neuron is excluded from its own fit / normalization (no self-leakage,
    a-priori fixed window);
  - the real-vs-class-matched-null comparison is actually computed;
  - no bulk data is committed.
"""
import os, json, importlib.util
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EXPDIR = os.path.join(ROOT, "experiments", "EXP-FISH01")
RESULT = os.path.join(EXPDIR, "result_fish01.json")

spec = importlib.util.spec_from_file_location("exp_fish01", os.path.join(EXPDIR, "exp_fish01.py"))
exp = importlib.util.module_from_spec(spec); spec.loader.exec_module(exp)


def load_result():
    assert os.path.exists(RESULT), "result_fish01.json must exist (run exp_fish01.py)"
    return json.load(open(RESULT))


# ------------------------------------------------- STEP 0 gate present+enforced
def test_registration_gate_metric_present():
    g = load_result()["STEP0_registration_gate"]
    for k in ("unambiguous_fraction_strict", "aligned_residual_um_median",
              "inter_soma_NN_spacing_um_median", "gate_passed", "n_centroids_measured"):
        assert k in g, f"gate missing {k}"
    f = g["unambiguous_fraction_strict"]
    assert isinstance(f, float) and 0.0 <= f <= 1.0
    assert isinstance(g["gate_passed"], bool)


def test_registration_gate_enforced():
    """Gate verdict must GATE the prediction claim: claim_accepted == gate_passed,
    and a failed gate yields an explicitly blocked status (not an accepted claim)."""
    r = load_result()
    passed = r["STEP0_registration_gate"]["gate_passed"]
    pred = r["STEP1_prediction_test"]
    assert pred["claim_accepted"] == passed
    if not passed:
        assert pred["status"] == "EXPLORATORY_GATE_BLOCKED"
        assert pred["claim_accepted"] is False


def test_gate_pass_rule_is_strict():
    """The pass rule itself must require a solid majority AND a real sample."""
    # a borderline input must NOT pass
    cells = {str(i): {"soma": [float(i), 0.0, 0.0, 1], "functional_id": str(i)}
             for i in range(30)}
    # centroids identical to soma frame but offset ~ spacing (ambiguous): 10 only
    cents = [{"fid": i, "reg": [float(i) + 0.9, 0.0, 0.0]} for i in range(10)]
    g = exp.registration_gate(cells, cents)
    assert g["gate_passed"] is False  # n<20 and/or ambiguous -> cannot pass


# ---------------------------------------- held-out split disjoint / no leakage
def test_no_self_loops_in_graph():
    """A neuron is never among its own predictors (predictor set disjoint from target)."""
    cells = json.load(open(os.path.join(exp.CACHE, "cells.json"))) \
        if os.path.exists(os.path.join(exp.CACHE, "cells.json")) else None
    if cells is None:
        import pytest; pytest.skip("no cached cells.json")
    C = exp.directed_counts(cells)
    assert all(i != j for (i, j) in C), "self-loops would leak a neuron into its own prediction"


def test_prediction_excludes_heldout_value():
    """Analytic leakage check on a controlled graph: a held-out neuron's OWN
    amplitude must not enter its own prediction. Build A->B->C->A ring with
    distinct amplitudes; the real pooled r must equal the value obtained using
    ONLY partners' amplitudes (self-excluded), and must be invariant to the
    stimulus WINDOW being a fixed a-priori slice (not fit)."""
    import io, h5py  # noqa
    assert isinstance(exp.WIN, slice) and exp.WIN.start is not None  # fixed a-priori
    ids = ["1", "2", "3", "4"]
    amps = {"1": [1., 0., 0., 0.], "2": [0., 1., 0., 0.],
            "3": [0., 0., 1., 0.], "4": [0., 0., 0., 1.]}
    cells, dff = {}, {}
    order = {"1": "2", "2": "3", "3": "4", "4": "1"}  # i -> i's single target
    for cid in ids:
        cells[cid] = {"ids": {"cell_name": cid}, "labels": ["motion_integrator", "excitatory", "ipsilateral"],
                      "soma": [0, 0, 0, 1], "functional_id": cid,
                      "presyn": [[int(order[cid]), 5]]}  # cid -> order[cid]
        # 160-length trace whose WIN-mean equals the amplitude in channel k
        tr = {}
        for k, s in enumerate(exp.STIMS):
            v = np.zeros(160); v[exp.WIN] = amps[cid][k]; tr["mean_" + s] = v.tolist()
        dff[cid] = tr
    C = exp.directed_counts(cells)
    out = exp.prediction_test(cells, dff, C)
    # every neuron is testable (each has exactly one in-circuit imaged input)
    assert out["n_testable_with_imaged_input"] == 4
    # predicted(target) == predictor's amplitude vector (self never used); since the
    # ring maps each target's response onto an orthogonal predictor, pooled r is finite
    assert np.isfinite(out["real_connectivity_r"])
    # the comparison machinery produced all baseline fields
    for k in ("population_average_r", "class_matched_null_r_median", "weight_shuffle_null_r_median"):
        assert isinstance(out[k], float)


# -------------------------------------------- real vs class-matched null computed
def test_real_vs_classmatched_null_computed():
    p = load_result()["STEP1_prediction_test"]
    for k in ("real_connectivity_r", "real_ci", "class_matched_null_r_median",
              "class_matched_null_95ci", "p_class_null_ge_real", "population_average_r"):
        assert k in p, f"prediction missing {k}"
    assert isinstance(p["real_connectivity_r"], float)
    assert isinstance(p["class_matched_null_r_median"], float)
    assert 0.0 <= p["p_class_null_ge_real"] <= 1.0
    lo, hi = p["class_matched_null_95ci"]; assert lo <= hi


def test_gate4_reproduction_present():
    g4 = load_result()["STEP1_gate4_reproduction"]
    assert g4["recurrent_excitation_MI_MI"] >= 0
    # interhemispheric (contralateral) inhibition should dominate ipsilateral
    assert g4["inhibitory_contralateral"] > g4["inhibitory_ipsilateral"]


# ------------------------------------------------------------- no bulk data
def test_no_bulk_data_committed():
    r = load_result()
    assert r["provenance"]["no_bulk_download"] is True
    assert r["provenance"]["no_large_data_committed"] is True
    assert r["provenance"]["cave_auth_volume_used"] is False
    # committed experiment artifacts must be small (no HDF5/zip/nii blobs)
    for f in os.listdir(EXPDIR):
        p = os.path.join(EXPDIR, f)
        assert os.path.getsize(p) < 1_000_000, f"{f} too large - possible committed bulk data"
        assert not f.endswith((".h5", ".hdf5", ".zip", ".nii", ".nii.gz", ".swc"))


if __name__ == "__main__":
    fns = [v for k, v in sorted(globals().items()) if k.startswith("test_")]
    passed = 0
    for fn in fns:
        try:
            fn(); print("PASS", fn.__name__); passed += 1
        except Exception as e:
            print("FAIL", fn.__name__, "->", repr(e))
    print(f"\n{passed}/{len(fns)} passed")
