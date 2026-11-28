"""Path bootstrap so the modular package can import the VALIDATED closed-loop
foundation (`connectome_ns`, `body`, `bridge`) without copying or rewriting it.

The foundation lives in ../closedloop and imports its siblings by bare module name
(e.g. `from connectome_ns import ConnectomeNS`). We therefore put ../closedloop on
sys.path exactly once. This file imports NOTHING heavy and has no side effects beyond
extending sys.path.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
CLOSEDLOOP = os.path.normpath(os.path.join(HERE, "..", "closedloop"))
DATA_NPZ = os.path.normpath(os.path.join(HERE, "..", "data", "loop_data.npz"))

if CLOSEDLOOP not in sys.path:
    sys.path.insert(0, CLOSEDLOOP)
