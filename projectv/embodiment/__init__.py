"""Sensory/motor interfaces and virtual bodies (FR-04).

The embodiment layer is an explicit adapter between stimulus channels, afferent
neuron populations, efferent neuron populations, and a body model (PRD 5.1).
MuJoCo / FlyGym are deferred (PRD out-of-scope + section 13.4); a dependency-
free :class:`ToyBody` lets the closed loop be exercised and tested now.
"""

from projectv.embodiment.interface import (
    SensoryInterface,
    MotorInterface,
    Body,
    ToyBody,
    ClosedLoop,
    LoopTrace,
)

__all__ = [
    "SensoryInterface",
    "MotorInterface",
    "Body",
    "ToyBody",
    "ClosedLoop",
    "LoopTrace",
]
