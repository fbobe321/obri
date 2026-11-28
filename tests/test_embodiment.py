import numpy as np

from projectv.connectome import generators
from projectv.embodiment import ClosedLoop, MotorInterface, SensoryInterface, ToyBody
from projectv.models import get_model
from projectv.simulators import SimulationRuntime


def test_toy_body_greedy_controller_reaches_target():
    body = ToyBody(target=(1.0, 0.0), max_speed=0.05, start=(0.0, 0.0))
    s = body.reset()
    for _ in range(100):
        s = body.step(s * 0.05)
    assert body.state["distance_to_target"] < 0.05


def test_closed_loop_runs_and_alters_body():
    # FR-04: sensor events -> neural state; neural output -> body movement.
    c = generators.erdos_renyi(n=40, p=0.08, seed=0)
    rt = SimulationRuntime(c, get_model("rate", gain=1.5), seed=0)
    ids = c.neuron_ids()
    sensory = SensoryInterface(ids[:2], encoder=lambda s: s, gain=2.0)
    motor = MotorInterface(ids[-2:], decoder=lambda m: m, gain=0.05)
    body = ToyBody(start=(0.0, 0.0))
    loop = ClosedLoop(rt, body, sensory, motor)
    trace = loop.rollout(steps=50, brain_substeps=2)
    assert trace.steps == 50
    assert trace.sensors.shape == (50, 2)
    # body actually moved from the origin
    assert not np.allclose(trace.positions[0], trace.positions[-1])


def test_closed_loop_reproducible():
    def make():
        c = generators.erdos_renyi(n=32, p=0.1, seed=1, name="cx")
        rt = SimulationRuntime(c, get_model("rate"), seed=1)
        ids = c.neuron_ids()
        return ClosedLoop(
            rt, ToyBody(start=(0.0, 0.0)),
            SensoryInterface(ids[:2], encoder=lambda s: s, gain=2.0),
            MotorInterface(ids[-2:], decoder=lambda m: m, gain=0.05),
        )

    t1 = make().rollout(steps=40, brain_substeps=2)
    t2 = make().rollout(steps=40, brain_substeps=2)
    assert np.allclose(t1.positions, t2.positions)
