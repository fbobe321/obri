"""Real assertions on the EXP-CHKPT04 results (the COMPOSITION capstone: THE combined minimal
checkpoint -- all compressions applied simultaneously, serialized to bytes, reconstructed).

These check the saved result_chkpt04.json (produced by experiments/EXP-CHKPT04/exp_chkpt04.py).
Run the experiment first; these tests do NOT recompute (keeps CI bounded) -- they assert the
scientific claims hold in the committed result, including the COMPOSITION, BEATS-BASELINE and
BYTE-SIZE checks.
"""
import json
import os

import pytest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, ".."))
RESULT = os.path.join(ROOT, "experiments", "EXP-CHKPT04", "result_chkpt04.json")


@pytest.fixture(scope="module")
def res():
    if not os.path.exists(RESULT):
        pytest.skip("run experiments/EXP-CHKPT04/exp_chkpt04.py first")
    with open(RESULT) as f:
        return json.load(f)


@pytest.fixture(scope="module")
def prim(res):
    return res["results_by_rule"][res["primary_rule"]]


def test_scope_and_honesty(res):
    assert res["status"] == "completed"
    assert res["evidence_class"].startswith("synthetic_validation")
    assert "not_evaluable" in res["e3_biological"]
    assert res["no_external_data"] is True
    assert res["no_human_to_fly_transfer"] is True
    blob = json.dumps(res).lower()
    assert "mind upload" not in blob and "captured a mind" not in blob


def test_from_pools_regenerator_is_bit_exact(res):
    # the minimal checkpoint stores per-column contact-value pools + a seed INSTEAD of the explicit
    # connectome identity; the regenerator must reproduce the frozen builders bit-exactly, else the
    # "regenerate from a seed" claim is empty.
    assert res["from_pools_regenerator_bit_exact"] is True


def test_serialize_reconstruct_from_bytes_roundtrip(prim):
    fid = prim["serialization_fidelity"]
    assert len(fid) >= 5                       # one per seed
    # the combined minimal was serialized to ACTUAL bytes and reconstructed in a FRESH sim:
    # the regenerated PN->KC and KC->MBON are bit-exact, the sparse-quantized gain + w0 are exact,
    # and KC codes recomputed in the fresh spiking sim match the training-world codes.
    assert all(f["pk_regen_bit_exact"] for f in fid)
    assert all(f["km_regen_bit_exact"] for f in fid)
    assert all(f["gain_bit_exact"] for f in fid)
    assert all(f["w0_bit_exact"] for f in fid)
    assert all(f["frombytes_kc_codes_match_cache"] for f in fid)
    assert all(f["blob_bytes"] > 0 for f in fid)


def test_retention_survives_all_compressions(prim):
    r = prim["retention"]
    # the full checkpoint learned a clear aversive CS+ depression
    assert r["full_csplus_pct"]["mean"] < -20.0
    # the combined-minimal (generic-world, both identities dropped, trained consistent, sparse
    # 4-bit gain) retains a clear CS+ depression too
    assert r["combined_4bit_csplus_pct"]["mean"] < -20.0
    # reconstructing FROM BYTES changes nothing vs the in-memory combined checkpoint
    assert r["frombytes_vs_preserialization"]["direction"].startswith("TIE")
    # and the combined-4bit retention ties the full checkpoint (composition preserves retention)
    assert r["combined_4bit_vs_full"]["direction"].startswith("TIE")


def test_generalization_survives_from_bytes(prim):
    g = prim["generalization"]
    # the reconstructed-from-bytes circuit GENERALIZES to unseen odors (overlap-graded, not a replay)
    assert g["combined_4bit_frombytes_overlap_graded"] is True
    assert g["combined_4bit_frombytes_spearman"]["mean"] > 0.8
    assert g["combined_4bit_frombytes_mean_gen_frac"]["mean"] > 0.1
    # and its generalization gradient ties the full checkpoint's
    assert g["frombytes_slope_vs_full"]["direction"].startswith("TIE")
    assert g["frombytes_gen_frac_vs_full"]["direction"].startswith("TIE")


def test_composition_is_clean_no_harmful_interaction(prim):
    c = prim["composition"]
    # the KEY test: the combined-minimal gap vs full is NOT materially larger than the worst
    # single-axis gap -> the independently-found per-axis frontiers COMPOSE (no super-additive
    # harmful interaction) on retention + generalization.
    assert c["overall_clean_composition"] is True
    for m in ("csplus_pct", "specificity", "mean_gen_frac", "gradient_slope"):
        assert c[m]["harmful_interaction"] is False
        assert c[m]["composes_cleanly"] is True


def test_beats_required_baselines(prim):
    b = prim["baselines"]
    # the minimal claim is empty unless the combined checkpoint BEATS a random-reinit of the
    # learned gain (memory destroyed) AND an incompetent generic -- CHKPT01/PL18 discipline.
    assert b["beats_random_gain"] is True
    assert b["beats_incompetent"] is True
    assert b["combined_vs_incompetent"]["specificity"]["direction"].startswith("A>B")
    # three_factor is depression-only -> ~0 wrong-sign CS+ acquisition everywhere
    assert b["wrong_sign_ok"] is True
    assert b["wrong_sign_csplus_of_5"]["combined_4bit"] == 0


def test_byte_size_accounting_and_compression(res):
    s = res["size_accounting_bytes"]
    min4 = s["minimal_4bit_bytes"]
    # real measured bytes, strictly ordered: minimal < full_sparse < full_dense
    assert min4 > 0
    assert min4 < s["full_sparse_bytes"]
    assert s["full_sparse_bytes"] < s["full_dense_bytes"]
    # a real (not theoretical) compression win over BOTH full representations
    assert s["compression_ratio_4bit_vs_full_sparse"] > 1.5
    assert s["compression_ratio_4bit_vs_full_dense"] > 10.0
    # the breakdown attributes the connectivity win to dropping per-edge IDENTITY bits
    bc = s["breakdown_connectivity"]
    assert bc["pk_identity_bytes"] > 0 and bc["km_identity_bytes"] > 0


def test_spotcheck_rule_reported(res):
    # the noisy v2.1 rule is run and reported (negatives preserved), not hidden
    spot = res["results_by_rule"][res["spotcheck_rule"]]
    assert "composition" in spot and "retention" in spot and "baselines" in spot
