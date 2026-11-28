import numpy as np
import pytest

from projectv.connectome import generators
from projectv.models import available, get_model
from projectv.simulators import SimulationRuntime


def test_both_models_registered():
    assert {"lif", "rate"} <= set(available())


def test_unknown_model_raises():
    with pytest.raises(KeyError):
        get_model("spiking-transformer-9000")


@pytest.mark.parametrize("model_name", ["lif", "rate"])
def test_same_graph_runs_under_each_model(model_name):
    # FR-02 acceptance: same connectome, multiple models.
    c = generators.erdos_renyi(n=60, p=0.05, seed=0)
    rt = SimulationRuntime(c, get_model(model_name), seed=0)
    res = rt.run(50)
    assert res.spikes.shape == (50, 60)
    assert np.isfinite(res.spikes).all()


def test_lif_produces_spikes_with_drive():
    c = generators.erdos_renyi(n=40, p=0.1, seed=1)
    rt = SimulationRuntime(c, get_model("lif", v_thresh=0.5), seed=0)
    # constant external drive to every neuron
    res = rt.run(200, inputs=lambda t, out: np.full(40, 0.6))
    assert res.spikes.sum() > 0


def test_determinism_same_seed(model_name="lif"):
    c = generators.erdos_renyi(n=50, p=0.08, seed=2)
    h1 = SimulationRuntime(c, get_model(model_name), seed=9).run(120).content_hash()
    h2 = SimulationRuntime(c, get_model(model_name), seed=9).run(120).content_hash()
    assert h1 == h2


def test_different_seed_changes_rng_but_not_deterministic_lif():
    # LIF here has no stochastic state, so seed only affects init (all v_rest);
    # outputs should still match because dynamics are deterministic given drive.
    c = generators.erdos_renyi(n=30, p=0.1, seed=4)
    drive = lambda t, out: np.full(30, 0.3)
    a = SimulationRuntime(c, get_model("lif"), seed=1).run(60, inputs=drive)
    b = SimulationRuntime(c, get_model("lif"), seed=2).run(60, inputs=drive)
    assert np.allclose(a.spikes, b.spikes)


def test_sparse_backend_matches_dense():
    c = generators.erdos_renyi(n=70, p=0.06, seed=7)
    drive = lambda t, out: np.full(70, 0.2)
    dense = SimulationRuntime(c, get_model("rate"), seed=0,
                              matrix_backend="dense").run(80, inputs=drive)
    sparse = SimulationRuntime(c, get_model("rate"), seed=0,
                               matrix_backend="sparse").run(80, inputs=drive)
    assert np.allclose(dense.spikes, sparse.spikes, atol=1e-6)


def test_checkpoint_replay_reproduces_trajectory():
    # FR-05: run 100 steps; or run 40, checkpoint, run 60 -> identical.
    c = generators.erdos_renyi(n=50, p=0.08, seed=3)
    drive = lambda t, out: np.full(50, 0.25)

    full = SimulationRuntime(c, get_model("lif"), seed=5).run(100, inputs=drive)

    rt = SimulationRuntime(c, get_model("lif"), seed=5)
    rt.run(40, inputs=drive)
    cp = rt.checkpoint()
    # perturb then restore
    rt.run(10, inputs=lambda t, out: np.full(50, 5.0))
    rt.restore(cp)
    tail = rt.run(60, inputs=drive)

    assert np.allclose(full.spikes[40:], tail.spikes)


def test_firing_rates_shape():
    c = generators.erdos_renyi(n=25, p=0.1, seed=0)
    res = SimulationRuntime(c, get_model("lif"), seed=0).run(100)
    assert res.firing_rates().shape == (25,)
