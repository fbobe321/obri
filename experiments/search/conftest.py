"""Put the search package dir on sys.path so the modules' bare intra-package imports
(`import space`, `from lineage import Candidate`, ...) resolve under any pytest invocation dir."""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
if HERE not in sys.path:
    sys.path.insert(0, HERE)
