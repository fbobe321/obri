"""Unit tests for EXP-SHDBENCH01 (Biological SNN Benchmark, Phase A foundation).

Covers (PRD deliverable list):
  - loader shapes + deterministic binning,
  - surrogate-gradient numerics (fast-sigmoid),
  - mechanism toggle on/off is a strict no-op for B0 (IdentityMechanism),
  - a stochastic-release mechanism DOES change the forward pass (toggle is real),
  - data-hygiene assertion: NO dataset blobs are tracked by git under the repo,
  - manifest integrity (md5 verified, data not committed).

Most tests are offline/synthetic and need no download. The two that read SHD skip
cleanly if the gitignored data is absent (so CI without the download still passes).

Run: .venv/bin/python -m pytest tests/test_shdbench01.py -q
"""
import os
import json
import subprocess

import numpy as np
import pytest
import torch

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)

from benchmark import shd_data as D
from benchmark import snn_model as SM
from benchmark import mechanisms as MECH
from benchmark import metrics as MET

SHD_PRESENT = os.path.exists(os.path.join(D.DATA_DIR, "shd_train.h5"))


# --------------------------------------------------------------- deterministic binning
def test_bin_sample_shape_and_determinism():
    times = np.array([0.0, 0.005, 0.015, 0.999, 2.0])   # last two: edge + beyond-window
    units = np.array([0, 0, 3, 699, 50])
    a = D.bin_sample(times, units, T=100, n_channels=700, max_time=1.0, binarize=True)
    b = D.bin_sample(times, units, T=100, n_channels=700, max_time=1.0, binarize=True)
    assert a.shape == (100, 700)
    assert a.dtype == np.uint8
    assert np.array_equal(a, b)                          # deterministic
    # t=0 -> bin 0 ch 0 ; t=0.005 -> bin 0 ch 0 ; t=0.015 -> bin 1 ch 3
    assert a[0, 0] == 1 and a[1, 3] == 1
    # t=0.999 -> bin 99 ch 699 ; beyond-window t=2.0 clipped into last bin
    assert a[99, 699] == 1
    assert a.max() == 1                                   # binarized


def test_bin_counts_mode_saturates_nonbinary():
    times = np.array([0.001, 0.002, 0.003])              # all in bin 0
    units = np.array([5, 5, 5])
    c = D.bin_sample(times, units, T=100, n_channels=700, max_time=1.0, binarize=False)
    assert c[0, 5] == 3                                   # counts accumulate
    b = D.bin_sample(times, units, T=100, n_channels=700, max_time=1.0, binarize=True)
    assert b[0, 5] == 1                                   # binarized presence


def test_stratified_split_is_deterministic_and_disjoint():
    labels = np.array([0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2])
    tr1, va1 = D.stratified_val_split(labels, val_frac=0.25, seed=0)
    tr2, va2 = D.stratified_val_split(labels, val_frac=0.25, seed=0)
    assert np.array_equal(tr1, tr2) and np.array_equal(va1, va2)      # deterministic
    assert set(tr1).isdisjoint(set(va1))                              # disjoint
    assert len(tr1) + len(va1) == len(labels)                        # partition
    # every class represented in validation (stratified)
    assert set(labels[va1]) == {0, 1, 2}


# --------------------------------------------------------------- surrogate gradient
def test_surrogate_forward_is_heaviside():
    x = torch.tensor([-1.0, -0.001, 0.0, 0.001, 2.0])
    s = SM.spike_fn(x)
    assert torch.equal(s, torch.tensor([0.0, 0.0, 0.0, 1.0, 1.0]))


def test_surrogate_backward_is_fast_sigmoid():
    x = torch.tensor([0.0, 0.5, -0.5], requires_grad=True)
    s = SM.spike_fn(x)
    s.sum().backward()
    scale = SM.SurrGradSpike.scale
    expected = 1.0 / (scale * torch.abs(x.detach()) + 1.0) ** 2
    assert torch.allclose(x.grad, expected, atol=1e-6)
    # gradient is positive, finite, and peaks at threshold (x=0)
    assert x.grad[0] > x.grad[1] and x.grad[0] > x.grad[2]
    assert torch.isfinite(x.grad).all()


# --------------------------------------------------------------- mechanism toggle (B0 no-op)
def test_identity_mechanism_strict_noop_tensor():
    pre = torch.rand(4, 16)
    m = MECH.IdentityMechanism(enabled=True)
    m.reset_state(4, 16, pre.device)
    assert m.apply(pre) is pre                            # strict: same object
    m.enabled = False
    assert m.apply(pre) is pre


def test_b0_toggle_is_bit_exact_noop_in_forward():
    """Toggling IdentityMechanism on/off leaves the SNN forward pass bit-for-bit identical."""
    x = torch.rand(3, 20, 700)
    for arch in ("recurrent", "feedforward"):
        m_on = SM.build_model(arch=arch, n_hidden=32, seed=1,
                              mechanism=MECH.IdentityMechanism(enabled=True))
        m_off = SM.build_model(arch=arch, n_hidden=32, seed=1,
                               mechanism=MECH.IdentityMechanism(enabled=False))
        # identical params (same seed) -> identical outputs; mechanism is a no-op either way
        with torch.no_grad():
            out_on = m_on(x)
            out_off = m_off(x)
        assert torch.equal(out_on, out_off)


def test_stochastic_release_stub_actually_changes_forward():
    """The mechanism toggle is REAL: a stochastic-release stub changes the forward pass,
    while its disabled state is a no-op. (Smoke test only; stub is never trained.)"""
    x = (torch.rand(2, 10, 700) < 0.1).float()
    base = SM.build_model(arch="recurrent", n_hidden=32, seed=2,
                          mechanism=MECH.IdentityMechanism())
    stub_on = SM.build_model(arch="recurrent", n_hidden=32, seed=2,
                             mechanism=MECH.StochasticReleaseStub(p=0.3, seed=0, enabled=True))
    stub_off = SM.build_model(arch="recurrent", n_hidden=32, seed=2,
                              mechanism=MECH.StochasticReleaseStub(p=0.3, seed=0, enabled=False))
    with torch.no_grad():
        o_base, o_on, o_off = base(x), stub_on(x), stub_off(x)
    assert torch.equal(o_base, o_off)                     # disabled stub == identity
    assert not torch.equal(o_base, o_on)                  # enabled stub changes output


def test_recurrent_synapse_seam_is_live():
    """The mechanism seam covers the RECURRENT projection, not just the input one
    (adversarial-review MAJOR 2). A stub on mechanism_rec must change the forward
    pass; an identity mechanism_rec must be a bit-exact no-op."""
    x = (torch.rand(2, 12, 700) < 0.1).float()
    base = SM.build_model(arch="recurrent", n_hidden=32, seed=3)   # identity in+rec
    rec_identity = SM.build_model(arch="recurrent", n_hidden=32, seed=3,
                                  mechanism_rec=MECH.IdentityMechanism(enabled=True))
    rec_stub = SM.build_model(arch="recurrent", n_hidden=32, seed=3,
                              mechanism_rec=MECH.StochasticReleaseStub(p=0.3, seed=0, enabled=True))
    with torch.no_grad():
        o_base, o_id, o_stub = base(x), rec_identity(x), rec_stub(x)
    assert torch.equal(o_base, o_id)          # identity on recurrent synapses == no-op
    assert not torch.equal(o_base, o_stub)    # a live recurrent mechanism changes output


def test_stochastic_stub_apply_gates_spikes():
    stub = MECH.StochasticReleaseStub(p=0.0, seed=0, enabled=True)
    pre = torch.ones(4, 8)
    stub.reset_state(4, 8, pre.device)
    assert torch.equal(stub.apply(pre), torch.zeros(4, 8))   # p=0 -> all gated
    stub2 = MECH.StochasticReleaseStub(p=1.0, seed=0, enabled=True)
    stub2.reset_state(4, 8, pre.device)
    assert torch.equal(stub2.apply(pre), pre)                # p=1 -> pass-through


def test_mechanism_specs_cover_b0_to_b5():
    specs = MECH.mechanism_specs()
    for k in ["B0_identity", "B1_probabilistic_release", "B2_short_term_plasticity",
              "B3_long_term_plasticity", "B4_homeostasis", "B5_combined"]:
        assert k in specs and "adapter" in specs[k] and "reuse" in specs[k]
    assert "IMPLEMENTED" in specs["B0_identity"]["status"]
    # B1 (EXP-SHDBENCH01 B1), B2 (EXP-SHDBENCH01 B2), B3 (EXP-SHDBENCH01 B3) and B4
    # (EXP-SHDBENCH01 B4) were promoted from design to real mechanisms; B5 remains gated.
    assert "IMPLEMENTED" in specs["B1_probabilistic_release"]["status"]
    assert "IMPLEMENTED" in specs["B2_short_term_plasticity"]["status"]
    assert "IMPLEMENTED" in specs["B3_long_term_plasticity"]["status"]
    assert "IMPLEMENTED" in specs["B4_homeostasis"]["status"]
    assert all("DESIGN ONLY" in specs[k]["status"] for k in ["B5_combined"])


# --------------------------------------------------------------- metrics
def test_accuracy_matrix_metrics():
    R = np.array([[0.9, 0.0], [0.6, 0.8]])    # task0 forgotten 0.9->0.6, task1 learned to 0.8
    out = MET.accuracy_matrix_metrics(R, R_random=np.array([0.5, 0.5]))
    assert abs(out["final_accuracy"] - 0.7) < 1e-9        # mean(0.6, 0.8)
    assert abs(out["forgetting"] - 0.15) < 1e-9           # mean((0.9-0.6),(0.8-0.8))
    assert "forward_transfer" in out


def test_across_seed_ci_and_wilson():
    ci = MET.across_seed_ci([0.70, 0.72, 0.68])
    assert abs(ci["mean"] - 0.70) < 1e-9 and ci["n_seeds"] == 3
    lo, hi = MET.wilson_ci(0.71, 2264)
    assert 0.0 < lo < 0.71 < hi < 1.0


def test_hardware_accounting_separates_channels_no_energy_claim():
    hw = MET.hardware_accounting_spec()
    assert hw["c_measured_electrical_energy"]["available_here"] is False
    assert hw["d_estimated_theoretical_neuromorphic_energy"]["available_here"] == "estimate_only"
    assert hw["a_simulated_op_counts"]["available_here"] is True


# --------------------------------------------------------------- DATA HYGIENE (hard rule)
def test_no_dataset_blobs_tracked_by_git():
    """OBRI rule (scoped to THIS benchmark): .research_data/ is git-EMPTY and NO
    dataset blobs live under benchmark/. (Pre-existing artifacts elsewhere in the
    repo are out of scope for the SHD benchmark's hygiene gate.)"""
    out = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True)
    tracked = out.stdout.splitlines()
    # (1) .research_data/ must be entirely untracked (git ls-files .research_data/ empty)
    research = [f for f in tracked if f.startswith(".research_data/")]
    assert research == [], f".research_data tracked (must be empty): {research}"
    # (2) no dataset blob under the benchmark dir
    bad_ext = (".h5", ".h5.gz", ".hdf5", ".npy", ".npz")
    bench_blobs = [f for f in tracked
                   if f.startswith("benchmark/") and f.lower().endswith(bad_ext)]
    assert bench_blobs == [], f"dataset blobs tracked under benchmark/: {bench_blobs}"


def test_manifest_present_verified_and_not_committing_data():
    mpath = os.path.join(ROOT, "benchmark", "shdbench_manifest.json")
    assert os.path.exists(mpath)
    m = json.load(open(mpath))
    assert m["committed_to_git"] is False
    assert m["license"] == "CC BY 4.0"
    for split in ("train", "test"):
        assert m["provenance"]["files"][split]["gz_md5_verified"] is True
        assert len(m["provenance"]["files"][split]["gz_md5"]) == 32


# --------------------------------------------------------------- SHD-dependent (skip if absent)
@pytest.mark.skipif(not SHD_PRESENT, reason="SHD not downloaded (gitignored)")
def test_loader_shapes_from_real_shd():
    X, y = D.load_binned("test")
    assert X.shape == (2264, 100, 700)
    assert X.dtype == np.uint8 and X.max() <= 1
    assert y.shape == (2264,) and set(np.unique(y)) <= set(range(20))


@pytest.mark.skipif(not SHD_PRESENT, reason="SHD not downloaded (gitignored)")
def test_model_runs_on_real_batch():
    X, y = D.load_binned("test")
    xb = torch.from_numpy(X[:8]).float()
    model = SM.build_model(arch="recurrent", n_hidden=32, seed=0)
    out = model(xb)
    assert out.shape == (8, 20) and torch.isfinite(out).all()
    assert 0.0 <= model.last_spike_rate <= 1.0
